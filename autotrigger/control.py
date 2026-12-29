# -*- coding: utf-8 -*-
"""本机命令行控制服务（默认关闭；设置里开启后监听 127.0.0.1 + 令牌）。

协议：每行一个 JSON 请求 {"token": "...", "cmd": "...", "args": {...}}，
响应一行 JSON。CLI 见 autotrigger/cli.py。

安全与约束：
- ★只绑 127.0.0.1，绝不监听局域网；令牌写在 control.json。
- ★不直接碰 Tk / .NET / WebView：命令只调用 Api 的方法（它们本就供后台线程使用）。
- 只做「查看 / 运行控制 / 临时单次介入」，不做项目结构增删改。
"""
from __future__ import annotations

import json
import os
import secrets
import socketserver
import threading
import time

from .apidesc import describe_spec

_SERVER = None
_THREAD = None
_TOKEN = None


def _control_paths(app_dir: str):
    paths = []
    try:
        base = os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "AutoTrigger")
        paths.append(os.path.join(base, "control.json"))
    except Exception:
        pass
    try:
        paths.append(os.path.join(app_dir, "control.json"))
    except Exception:
        pass
    return paths


def _write_control(port: int, token: str, app_dir: str):
    data = {"port": int(port), "token": token, "pid": os.getpid(),
            "started": int(time.time())}
    for p in _control_paths(app_dir):
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception:
            pass


def _remove_control(app_dir: str, token):
    for p in _control_paths(app_dir):
        try:
            if not os.path.isfile(p):
                continue
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            if d.get("token") == token:
                os.remove(p)
        except Exception:
            pass


def _status(api) -> dict:
    return {
        "pid": os.getpid(),
        "project": api.project.name if api.project else "",
        "folder": api.project_folder,
        "running": api.executor is not None,
        "interval_running": api._interval_thread is not None,
        "batch_running": api._batch_thread is not None,
        "loop_running": api._loop_thread is not None,
        "paused": api._pause.is_set(),
        "overrides": len(api._overrides),
    }


def _pick(args, *keys, default=None):
    """取第一个非空参数键（兼容 wire 的 flow_id 与 CLI 风格的 flow/--flow）。"""
    if not isinstance(args, dict):
        return default
    for k in keys:
        v = args.get(k)
        if v is not None and v != "":
            return v
    return default


def _dispatch(api, cmd: str, args: dict) -> dict:
    cmd = (cmd or "").strip().lower()
    if cmd == "status":
        return {"ok": True, "data": _status(api)}
    if cmd == "describe":
        return {"ok": True, "spec": describe_spec()}
    if cmd == "projects":
        return {"ok": True, "folders": api.list_projects(),
                "names": api.project_names()}
    if cmd == "flows":
        if not api.project:
            return {"ok": False, "error": "无活动项目"}
        return {"ok": True, "project": api.project.name,
                "folder": api.project_folder,
                "flows": [{"id": f.id, "name": f.name, "steps": len(f.steps)}
                          for f in api.project.flows]}
    if cmd == "nodes":
        if not api.project:
            return {"ok": False, "error": "无活动项目"}
        fid = str(_pick(args, "flow_id", "flow", "--flow", default="") or "")
        refs = None
        if fid:
            f = next((x for x in api.project.flows if x.id == fid), None)
            if not f:
                return {"ok": False, "error": "功能不存在"}
            refs = {s.node_id for s in f.steps if s.kind == "node"}
        out = []
        for n in api.project.nodes:
            if refs is None and n.in_library is False:
                continue   # 不指定功能时只看节点库
            if refs is not None and n.id not in refs:
                continue
            out.append({"id": n.id, "name": n.name, "type": n.type,
                        "vk": n.vk, "mods": list(getattr(n, "mods", []) or []),
                        "repeat_count": n.repeat_count,
                        "in_library": n.in_library})
        return {"ok": True, "nodes": out}
    if cmd == "run":
        return api.run_flow(_pick(args, "flow_id", "flow", "--flow", default=""))
    if cmd == "stop":
        return api.stop_run()
    if cmd == "pause":
        return api.pause_run()
    if cmd == "resume":
        return api.resume_run()
    if cmd == "interval_start":
        return api.start_interval_run(
            _pick(args, "flow_id", "flow", "--flow", default=""),
            _pick(args, "mode", "--mode", default="end"),
            _pick(args, "seconds", "--seconds", default=600),
            _pick(args, "jitter", "--jitter", default=0),
            _pick(args, "rounds", "--rounds", default=0))
    if cmd == "interval_stop":
        api.stop_interval_run()
        return {"ok": True}
    if cmd == "stealth":
        return api.stealth_start()
    if cmd == "override":
        extra_ms = _pick(args, "extra_wait_ms", "extra-wait-ms", default=None)
        if extra_ms is None:
            # 原始 wire 若按 CLI 习惯传“分钟”，也兼容
            try:
                extra_ms = int(round(float(_pick(
                    args, "extra_wait_min", "extra-wait-min", "--extra-wait-min",
                    default=0)) * 60000))
            except (TypeError, ValueError):
                extra_ms = 0
        return api.queue_override(
            _pick(args, "flow_id", "flow", "--flow", default=""),
            _pick(args, "node_id", "node", "--node", default=""),
            _pick(args, "add_repeat", "add-repeat", "--add-repeat", default=0),
            extra_ms,
            _pick(args, "rounds", "--rounds", default=1))
    if cmd == "override_list":
        return api.list_overrides()
    if cmd == "override_clear":
        return api.clear_overrides(
            _pick(args, "flow_id", "flow", "--flow", default=""))
    if cmd == "log":
        return api.log_tail(_pick(args, "n", "--n", default=50))
    return {"ok": False, "error": f"未知命令: {cmd}"}


class _Handler(socketserver.StreamRequestHandler):
    def handle(self):
        api = self.server.api
        try:
            raw = self.rfile.readline(65536)
        except Exception:
            return
        if not raw:
            return
        try:
            req = json.loads(raw.decode("utf-8", "ignore"))
        except Exception:
            self._reply({"ok": False, "error": "bad json"})
            return
        if not isinstance(req, dict) or req.get("token") != self.server.token:
            self._reply({"ok": False, "error": "bad token"})
            return
        try:
            resp = _dispatch(api, req.get("cmd", ""), req.get("args") or {})
        except Exception as e:
            resp = {"ok": False, "error": str(e)}
        self._reply(resp)

    def _reply(self, obj):
        try:
            self.wfile.write((json.dumps(obj, ensure_ascii=False) + "\n")
                             .encode("utf-8"))
            self.wfile.flush()
        except Exception:
            pass


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = False
    daemon_threads = True


def start(api, app_dir: str):
    """启动控制服务（幂等）。返回 {"ok", "port"}。"""
    global _SERVER, _THREAD, _TOKEN
    if _SERVER is not None:
        return {"ok": True, "already": True,
                "port": _SERVER.server_address[1]}
    token = secrets.token_hex(16)
    srv = _Server(("127.0.0.1", 0), _Handler)
    srv.api = api
    srv.token = token
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever,
                         name="AutoTrigger-Control", daemon=True)
    t.start()
    _SERVER, _THREAD, _TOKEN = srv, t, token
    _write_control(port, token, app_dir)
    try:
        api._event("log", message=f"⚙ 命令行控制已开启（127.0.0.1:{port}）")
    except Exception:
        pass
    return {"ok": True, "port": port}


def stop(app_dir: str = ""):
    """停止控制服务并删除 control.json。"""
    global _SERVER, _THREAD, _TOKEN
    srv, token = _SERVER, _TOKEN
    _SERVER = _THREAD = _TOKEN = None
    if srv is not None:
        try:
            srv.shutdown()
            srv.server_close()
        except Exception:
            pass
    if app_dir and token:
        _remove_control(app_dir, token)
    return {"ok": True}


def running() -> bool:
    return _SERVER is not None
