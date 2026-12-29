# -*- coding: utf-8 -*-
"""AutoTrigger 命令行客户端（纯标准库，无第三方依赖）。

用法（需 AutoTrigger 正在运行，并在「设置」里勾选“允许命令行控制”）：
    python -m autotrigger.cli status
    python -m autotrigger.cli flows
    python -m autotrigger.cli nodes --flow <flowId>
    python -m autotrigger.cli run <flowId>
    python -m autotrigger.cli stop | pause | resume
    python -m autotrigger.cli interval-start <flowId> --seconds 600 --jitter 30 --rounds 0
    python -m autotrigger.cli interval-stop
    python -m autotrigger.cli override --flow <flowId> --node <nodeId> \
        --add-repeat 10 --extra-wait-min 5 --rounds 1
    python -m autotrigger.cli override-list | override-clear
    python -m autotrigger.cli log --n 50
加 --json 输出机器可读 JSON；用 --app-dir 指定程序目录（含 control.json）。
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys

from . import __version__
from .apidesc import describe_spec

DEFAULT_TIMEOUT = 15.0

EPILOG = """\
典型用法（AutoTrigger.exe 需在运行，且设置里已开启「允许外部程序控制」）：
  AutoTriggerCLI.exe describe            # 输出完整接口规范（无需程序运行）
  AutoTriggerCLI.exe status --json
  AutoTriggerCLI.exe flows
  AutoTriggerCLI.exe nodes --flow <flowId>
  AutoTriggerCLI.exe override --flow <flowId> --node <nodeId> \\
      --add-repeat 10 --extra-wait-min 10 --rounds 1

override 语义：只在下一轮生效、不修改保存的流程；add-repeat 增加该节点
的重复点击次数，extra-wait-min 增加该轮的间隔等待；多次会叠加，改前先
override-clear。run 会停掉正在跑的间隔；用 status 轮询是否结束。
"""


def _candidate_paths(app_dir: str):
    paths = []
    if app_dir:
        paths.append(os.path.join(app_dir, "control.json"))
    env = os.environ.get("AUTOTRIGGER_APP_DIR")
    if env:
        paths.append(os.path.join(env, "control.json"))
    la = os.environ.get("LOCALAPPDATA")
    if la:
        paths.append(os.path.join(la, "AutoTrigger", "control.json"))
    paths.append(os.path.join(os.getcwd(), "control.json"))
    try:
        paths.append(os.path.join(os.path.dirname(sys.executable), "control.json"))
    except Exception:
        pass
    return paths


def _load_control(app_dir: str):
    for p in _candidate_paths(app_dir):
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            if d.get("port") and d.get("token"):
                return d
        except Exception:
            continue
    raise SystemExit(
        "找不到 control.json。请确认：①AutoTrigger 正在运行；"
        "②在「设置」里勾选了“允许命令行控制”；或传 --app-dir <程序目录>。")


def _send(info: dict, cmd: str, args: dict, timeout: float = DEFAULT_TIMEOUT):
    req = {"token": info["token"], "cmd": cmd, "args": args or {}}
    try:
        with socket.create_connection(("127.0.0.1", int(info["port"])),
                                      timeout=timeout) as s:
            s.sendall((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = s.recv(65536)
                if not chunk:
                    break
                buf += chunk
    except ConnectionError as e:
        raise SystemExit(f"连不上 AutoTrigger 控制口（可能已退出）：{e}")
    except socket.timeout:
        raise SystemExit("AutoTrigger 控制口响应超时")
    except OSError as e:
        raise SystemExit(f"连接失败：{e}")
    try:
        return json.loads(buf.decode("utf-8", "ignore") or "{}")
    except Exception:
        raise SystemExit("控制口返回了无法解析的内容")


def _print(resp: dict, as_json: bool):
    if as_json:
        # ASCII 转义：控制台代码页（GBK/UTF-8）不同也能被任意 JSON 解析器正确还原
        print(json.dumps(resp, ensure_ascii=True, indent=2))
        return
    if not resp.get("ok"):
        print("失败：" + str(resp.get("error", "未知错误")))
        return
    data = resp.get("data")
    if data:
        print(f"项目：{data.get('project') or '（未选择）'}  文件夹：{data.get('folder') or '-'}")
        print(f"运行中：{data.get('running')}  间隔：{data.get('interval_running')}  "
              f"批量：{data.get('batch_running')}  循环：{data.get('loop_running')}  "
              f"暂停：{data.get('paused')}  待处理介入：{data.get('overrides')}")
        return
    if "folders" in resp:
        names = resp.get("names") or {}
        for f in resp["folders"]:
            print(f"{f}\t{names.get(f, '')}")
        return
    if "flows" in resp:
        print(f"项目：{resp.get('project')}（{resp.get('folder')}）")
        for f in resp["flows"]:
            print(f"{f['id']}\t{f['name']}\t{f['steps']} 步")
        return
    if "nodes" in resp:
        for n in resp["nodes"]:
            extra = ""
            if n.get("type") == "key_press":
                extra = f" vk={n.get('vk')} mods={n.get('mods')}"
            print(f"{n['id']}\t{n['type']}\t{n['name']}"
                  f"\trepeat={n.get('repeat_count')}{extra}")
        return
    if "items" in resp:
        for o in resp["items"]:
            print(f"{o.get('id')}  flow={o.get('flow_id')} node={o.get('node_id')} "
                  f"+{o.get('add_repeat')} 次  额外等待={o.get('extra_wait_ms')}ms  "
                  f"剩余轮数={o.get('rounds')}")
        if not resp["items"]:
            print("（没有待处理的临时介入）")
        return
    if "lines" in resp:
        for ln in resp["lines"]:
            print(ln)
        return
    print(json.dumps(resp, ensure_ascii=False))


def build_parser():
    # 全局参数也挂到每个子命令上（SUPPRESS 默认，不覆盖根上的值）：
    # 这样 `status --json` 和 `--json status` 都能用。
    sub_common = argparse.ArgumentParser(add_help=False)
    sub_common.add_argument("--json", action="store_true",
                            default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    sub_common.add_argument("--app-dir", default=argparse.SUPPRESS,
                            help=argparse.SUPPRESS)

    p = argparse.ArgumentParser(
        prog="AutoTriggerCLI",
        description="AutoTrigger 命令行控制（仅本机 127.0.0.1 + 令牌）",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--json", action="store_true",
                   help="输出 JSON（可放在子命令前或后）")
    p.add_argument("--app-dir", default="",
                   help="AutoTrigger 程序目录（含 control.json；可放在子命令前或后）")
    p.add_argument("--version", action="version", version="AutoTriggerCLI " + __version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, **kw):
        return sub.add_parser(name, parents=[sub_common], **kw)

    add("describe", help="输出完整接口规范（无需 AutoTrigger 运行）")
    add("status", help="运行状态")
    add("projects", help="项目列表")
    add("flows", help="当前项目的功能列表")

    pn = add("nodes", help="节点列表（默认只列节点库）")
    pn.add_argument("--flow", default="", help="只列该功能引用的节点")

    pr = add("run", help="运行某个功能（会停掉正在跑的间隔）")
    pr.add_argument("flow_id")

    add("stop", help="停止")
    add("pause", help="暂停")
    add("resume", help="继续")
    add("stealth", help="开启摸鱼遮罩")

    pi = add("interval-start", help="开始间隔运行（立即跑一轮，然后等待）")
    pi.add_argument("flow_id")
    pi.add_argument("--mode", choices=["start", "end"], default="end")
    pi.add_argument("--seconds", type=int, default=600)
    pi.add_argument("--jitter", type=int, default=0)
    pi.add_argument("--rounds", type=int, default=0, help="0=无限")

    add("interval-stop", help="停止间隔运行")

    po = add("override", help="临时介入：给下一轮加重复点击/等待（不改存档）")
    po.add_argument("--flow", required=True)
    po.add_argument("--node", required=True)
    po.add_argument("--add-repeat", type=int, default=0)
    po.add_argument("--extra-wait-min", type=float, default=0.0)
    po.add_argument("--rounds", type=int, default=1)

    add("override-list", help="查看待处理介入")
    pc = add("override-clear", help="清空待处理介入")
    pc.add_argument("--flow", default="")

    pl = add("log", help="最近日志")
    pl.add_argument("--n", type=int, default=50)
    return p


def main(argv=None):
    # 终端里保留系统代码页（中文 Windows 的 GBK 能正常显示）；
    # 被 AI/脚本用管道捕获时统一 UTF-8，避免乱码。JSON 输出另行 ASCII 转义。
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream and not stream.isatty():
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = build_parser().parse_args(argv)
    if args.cmd == "describe":
        # 静态规范：不读取 control.json，也不需要 AutoTrigger 运行。
        # ensure_ascii=True：任何控制台/管道都能安全解析（中文以 \uXXXX 表示）。
        print(json.dumps(describe_spec(), ensure_ascii=True, indent=2))
        return 0
    info = _load_control(args.app_dir)

    cmd = args.cmd
    payload = {}
    if cmd == "nodes":
        payload = {"flow_id": args.flow}
    elif cmd == "run":
        payload = {"flow_id": args.flow_id}
    elif cmd == "interval-start":
        payload = {"flow_id": args.flow_id, "mode": args.mode,
                   "seconds": args.seconds, "jitter": args.jitter,
                   "rounds": args.rounds}
    elif cmd == "override":
        payload = {"flow_id": args.flow, "node_id": args.node,
                   "add_repeat": args.add_repeat,
                   "extra_wait_ms": int(round(args.extra_wait_min * 60000)),
                   "rounds": args.rounds}
    elif cmd == "override-clear":
        payload = {"flow_id": args.flow}
    elif cmd == "log":
        payload = {"n": args.n}

    wire_cmd = cmd.replace("-", "_")
    resp = _send(info, wire_cmd, payload)
    _print(resp, args.json)
    return 0 if resp.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
