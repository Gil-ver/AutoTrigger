# -*- coding: utf-8 -*-
"""pywebview 桥接层：Python 逻辑 <-> 前端 HTML/JS。

- 复用 models / storage / executor / picker / winutils，不依赖 Qt。
- 前端通过 window.pywebview.api.* 调用；后端事件(运行进度/日志/间隔/批量)只放入
  queue.Queue，由前端定时 poll_events() 在 UI 线程拉取——后台线程绝不调用
  evaluate_js（pythonnet3 下后台重入 WebView2 会触发 0x80000003 致命错误）。
"""
from __future__ import annotations

import base64
import collections
import ctypes
import json
import os
import queue
import random
import time
import threading
from typing import Optional, Tuple

import webview

from . import app_paths
from . import storage
from . import version
from . import winutils
from . import picker
from . import recorder
from . import tkhost
from .executor import Executor
from .models import Project, Node, Flow, new_id

WEB_DIR = app_paths.web_dir()


# ------------------------------------------------------------------
# 固定画布 + 整体缩放（界面自适应）
#
# 设计基准：CSS 视口恒为 1280 × 820（web/ 前端就按这个尺寸排版，永不改变）。
#   窗口物理尺寸 = 1280×820 × 2 × userScale          （只由屏幕物理分辨率/手选档位决定）
#   WebView2.ZoomFactor = 2 × userScale / 系统DPI比例 （把系统 DPI 完整抵消掉）
# 于是元素物理尺寸 = CSS px × 2 × userScale，与系统 DPI 无关：
# 200% 屏与 100% 屏上，同一档位的观感完全一致（档位与阈值见 storage.ui_scale_*）。
# auto 档另看屏高与 DPI：物理高 >2550（5K+）或「>1800 且 DPI≥175%」→ 1 倍。
#
# 实测（本机 3072×1920 @200%）：phys 1792×1148 + Zoom 0.7 → dpr 1.4，
#   innerWidth×innerHeight 恒为 1280×820 —— ZoomFactor 与 dpr 相乘，视口不随档位变。
# ------------------------------------------------------------------

def ui_scale_mode() -> str:
    """当前设置的界面比例（未设置/非法 → auto）。"""
    try:
        v = storage.normalize_ui_scale(storage.load_settings().get("ui_scale"))
        return v or storage.UI_SCALE_AUTO
    except Exception:
        return storage.UI_SCALE_AUTO


def system_dpi_scale() -> float:
    """系统 DPI 比例（200% → 2.0）；取不到按 1.0。

    ★窗口创建前进程还没声明 DPI 感知（pywebview 到 start() 才声明），这时
    GetDpiForSystem / GetDeviceCaps 都会被系统虚拟化成 96，所以优先读注册表
    HKCU\\Control Panel\\Desktop\\WindowMetrics\\AppliedDPI（不受虚拟化影响）。
    """
    # 1) 进程已感知 DPI（窗口已建或有 form 句柄时）→ 直接问系统
    try:
        import ctypes
        dpi = int(ctypes.windll.user32.GetDpiForSystem())
        if dpi > 96:
            return dpi / 96.0
    except Exception:
        pass
    # 2) 注册表（本会话生效的 DPI，未被虚拟化）
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Control Panel\Desktop\WindowMetrics") as k:
            val = int(winreg.QueryValueEx(k, "AppliedDPI")[0])
            if val > 0:
                return val / 96.0
    except Exception:
        pass
    # 3) 兜底：GDI（感知进程里才是真实值）
    try:
        import ctypes
        hdc = ctypes.windll.user32.GetDC(0)
        try:
            dpi = int(ctypes.windll.gdi32.GetDeviceCaps(hdc, 88))   # LOGPIXELSX
        finally:
            ctypes.windll.user32.ReleaseDC(0, hdc)
        return (dpi / 96.0) if dpi > 0 else 1.0
    except Exception:
        return 1.0


def ui_geometry_for(form) -> Tuple[str, int, int, float]:
    """按当前设置算出 (档位, 窗口物理宽, 窗口物理高, ZoomFactor)。

    form._scale 是 pywebview 内部的 GetDpiForWindow/96（物理/逻辑比例），
    从任意线程读取都安全（纯 Win32 调用，不碰控件状态）。
    """
    try:
        dpi = float(form._scale) or 1.0
    except Exception:
        dpi = system_dpi_scale()
    try:
        phys_h = winutils.screen_size()[1]
    except Exception:
        phys_h = 1080
    return storage.ui_geometry(ui_scale_mode(), dpi, phys_h)


def apply_ui_geometry(form) -> Optional[tuple]:
    """把当前档位的几何应用到窗口（★必须在拥有窗口的 UI(STA) 线程调用）。

    Form.Size / MinimumSize / MaximumSize 都是【物理】像素 —— pywebview 只在
    创建窗口那一刻把逻辑值 ×scale 转成物理（winforms.py:208-212），之后全按物理。
    frameless 下 Size == ClientSize == Bounds，所以直接改 Size 即可。
    返回 (档位, 宽, 高, 缩放) 便于调用方回报；失败返回 None。
    """
    try:
        from System.Drawing import Size
        try:
            # 关掉 WinForms 的 DPI 自动缩放：尺寸完全由我们按物理像素掌控，
            # 否则跨屏 / 系统 DPI 变化时 Form 会被再缩放一次，尺寸就不受控了。
            # （AutoScaleMode.None 的 "None" 在 Python 里是关键字，只能用 getattr 取）
            from System.Windows.Forms import AutoScaleMode
            form.AutoScaleMode = getattr(AutoScaleMode, "None")
        except Exception:
            pass
        mode, w, h, zoom = ui_geometry_for(form)
        # 先解锁再改尺寸：否则旧的 MinimumSize/MaximumSize 会把新尺寸夹回去
        form.MinimumSize = Size(0, 0)
        form.MaximumSize = Size(0, 0)
        form.Size = Size(w, h)
        form.MinimumSize = Size(w, h)
        form.MaximumSize = Size(w, h)
        form.MaximizeBox = False       # 无边框下也彻底封死 Win+↑
        try:
            form.webview.ZoomFactor = float(zoom)   # WebView2 原生控件：整体缩放
        except Exception:
            pass
        _center_form(form, w, h)
        return mode, w, h, zoom
    except Exception:
        return None


def _center_form(form, w: int, h: int):
    """把窗口摆到所在屏幕的工作区中央；该档位放不下时贴左上（不跑出可见区）。"""
    try:
        from System.Drawing import Point
        from System.Windows.Forms import Screen
        wa = Screen.FromHandle(form.Handle).WorkingArea
        x = int(wa.X) + max(0, (int(wa.Width) - int(w)) // 2)
        y = int(wa.Y) + max(0, (int(wa.Height) - int(h)) // 2)
        form.Location = Point(x, y)
    except Exception:
        pass


class Api:
    # 只向 pywebview 暴露这些公开方法；否则 get_functions 会递归枚举
    # self.window / self.project 等对象属性，进而走进 .NET WebView2 原生
    # COM 对象图，触发跨线程访问错误与无限递归导致崩溃。
    def __dir__(self):
        return [
            "win_minimize", "win_close",
            "win_drag_begin", "win_hide", "app_quit",
            "list_projects", "load_project", "project_names", "create_project", "rename_project", "save_project",
            "get_images",
            "delete_project", "reorder_projects", "duplicate_project",
            "export_project", "export_projects", "import_project", "merge_projects",
            "pick_any", "record", "capture_region",
            "run_flow", "run_flow_from", "stop_run", "start_hotkeys",
            "pause_run", "resume_run", "toggle_run_pause",
            "start_interval_run", "stop_interval_run", "run_batch", "start_loop_run",
            "stealth_start", "preview_node",
            "get_settings", "save_setting",
            "get_version_info",
            "get_ui_state", "save_ui_state", "save_flow_interval",
            "poll_events", "gc_status",
        ]

    def __init__(self):
        self.window: Optional[webview.Window] = None
        self.project: Optional[Project] = None
        self.project_folder: str = ""
        self.executor: Optional[Executor] = None
        self._hotkey_started = False
        # 暂停/继续：与所有 Executor 共享同一个 Event（跨轮次/跨功能保持）
        self._pause = threading.Event()
        # 运行生命周期：串行化 start/stop，并用「代次」隔离旧线程的收尾副作用
        # （旧线程的 finally 若发现代次已变，就不再发结束事件/注销热键/清引用，
        #   避免「旧运行的 interval_stopped 把新运行的界面关掉、脚本却还在跑」）
        self._run_lock = threading.Lock()
        self._run_seq = 0
        # 热键服务（autotrigger.hotkeys：独立线程 + 手写隐藏窗口 + 纯 ctypes）
        self._hk: Optional[object] = None
        # 间隔循环运行
        self._interval_thread: Optional[threading.Thread] = None
        self._interval_stop = threading.Event()
        # 批量运行（勾选的多个功能，顺序/随机各跑一次）
        self._batch_thread: Optional[threading.Thread] = None
        self._batch_stop = threading.Event()
        # 循环运行（勾选的多个功能，按轮数/时间循环）
        self._loop_thread: Optional[threading.Thread] = None
        self._loop_stop = threading.Event()
        # 摸鱼模式（全屏半透明遮罩）
        self._stealth_thread: Optional[threading.Thread] = None
        # 后端 -> 前端事件队列：后台线程只入队（纯 Python，不碰 .NET UI），
        # 由前端定时 poll_events 拉取，避免后台线程 evaluate_js 触发 CLR 致命错误
        self._events: "queue.Queue[dict]" = queue.Queue()
        # 日志环形缓冲（供 CLI 查看最近日志；前端日志面板仍是独立的）
        self._log_ring = collections.deque(maxlen=500)
        # 命令行“临时单次介入”覆盖队列（轮次边界消费，不改存档）
        self._overrides: list = []
        # 截图 dataURL 缓存：键含文件 mtime/size，重截图/换项目自动失效
        self._img_cache: dict = {}

    # ---------------- 窗口控制（无边框标题栏 + 托盘） ----------------

    def _form(self):
        """取 pywebview 底层 WinForms Form（拿不到返回 None）。"""
        try:
            from webview.platforms.winforms import BrowserView
            return BrowserView.instances.get("master")
        except Exception:
            return None

    def apply_ui_scale(self, mode: str = ""):
        """应用界面比例（切档免重启）：改窗口物理尺寸 + WebView2 缩放。

        设置弹窗与托盘菜单都走这里；写 settings.json 由调用方负责。
        mode 为空则用当前设置。返回 {"ok": True, "ui_scale": {mode,width,height}}。
        """
        form = self._form()
        if form is None:
            return {"ok": False, "error": "窗口未就绪"}
        if mode:
            norm = storage.normalize_ui_scale(mode)
            if norm is None:
                return {"ok": False, "error": "界面比例取值非法"}
        else:
            norm = ui_scale_mode()
        try:
            from System import Action
            form.BeginInvoke(Action(lambda: apply_ui_geometry(form)))
        except Exception as e:
            return {"ok": False, "error": str(e)}
        # 尺寸只由档位决定（与 DPI 无关），可直接回报给前端做提示。
        # mode 保留【设置值】（可能是 "auto"），scale 才是解析后的实际档位 ——
        # 分段控件的高亮必须跟设置值走，否则用户点「自动」会亮到具体档位上。
        try:
            phys_h = winutils.screen_size()[1]
        except Exception:
            phys_h = 1080
        s, w, h, _zoom = storage.ui_geometry(norm, system_dpi_scale(), phys_h)
        return {"ok": True,
                "ui_scale": {"mode": norm, "scale": s, "width": w, "height": h}}

    def win_minimize(self):
        if self.window:
            self.window.minimize()

    def win_drag_begin(self):
        """标题栏拖拽：向主窗口发原生 WM_NCLBUTTONDOWN(HTCAPTION) 移动窗口。

        窗口已锁定固定尺寸（resizable=False + 最大/最小尺寸相同），不会最大化，
        这里仅用于拖动位置。
        ★必须在拥有窗口的 UI(STA) 线程执行 ReleaseCapture + SendMessage：
        桥接工作线程里的鼠标捕获与 UI 线程不互通，在工作线程发消息会拖不动。
        SendMessage 在拖拽期间模态阻塞，同步 Invoke 会等拖拽结束才返回，
        阻塞的只是桥接线程，不影响 UI 消息泵。
        """
        try:
            form = self._form()
            if form is None:
                return

            def do():
                WM_NCLBUTTONDOWN = 0x00A1
                HTCAPTION = 2
                user32 = ctypes.windll.user32
                hwnd = int(form.Handle.ToInt32())
                user32.ReleaseCapture()
                user32.SendMessageW(hwnd, WM_NCLBUTTONDOWN, HTCAPTION, 0)

            from System import Action
            try:
                if form.InvokeRequired:
                    form.Invoke(Action(do))
                else:
                    do()
            except Exception:
                try:
                    do()
                except Exception:
                    pass
        except Exception:
            pass

    def win_hide(self):
        """隐藏到托盘（不退出）。"""
        if self.window:
            try:
                self.window.hide()
            except Exception:
                pass

    def win_close(self):
        """标题栏 ×：默认停止任务并隐藏到托盘；
        若设置「关闭时缩小到托盘」取消勾选，则直接真正退出。"""
        self.stop_run()
        try:
            if not bool(storage.load_settings().get("minimize_to_tray", True)):
                self.app_quit()
                return
        except Exception:
            pass
        self.win_hide()

    def app_quit(self):
        """托盘菜单“退出”：停止任务并真正结束进程。"""
        self.stop_run()
        try:
            from . import trayhost
            trayhost.request_quit(self.window)
        except Exception:
            try:
                if self.window:
                    self.window.destroy()
            except Exception:
                pass

    # ---------------- 事件推送（队列 + 前端轮询拉取） ----------------

    def _event(self, kind: str, **data):
        """后台线程调用：仅把事件放入纯 Python 队列，绝不触碰 WebView2/.NET UI。

        前端通过 poll_events 在 UI 线程自己拉取，规避 pythonnet3 下后台线程
        evaluate_js/Invoke 重入导致的 0x80000003 致命错误。
        """
        try:
            ev = {"kind": kind, **data}
            if kind == "log":
                self._log_ring.append(ev.get("message", ""))
            self._events.put_nowait(ev)
        except Exception:
            pass

    def poll_events(self):
        """前端定时调用（运行在 UI 线程）：取走并返回当前所有待处理事件。"""
        out = []
        while True:
            try:
                out.append(self._events.get_nowait())
            except queue.Empty:
                break
        return out

    # ---------------- 命令行控制：临时单次介入（不改存档） ----------------

    def queue_override(self, flow_id: str, node_id: str, add_repeat=0,
                       extra_wait_ms=0, rounds=1):
        """入队一条临时单次介入：某功能某节点 +K 次重复、本轮额外等待。

        ★只在轮次边界应用（用临时副本），不改存档，也不影响正在跑的那一轮。
        """
        if not self.project:
            return {"ok": False, "error": "无活动项目"}
        flow = next((f for f in self.project.flows if f.id == flow_id), None)
        if not flow:
            return {"ok": False, "error": "功能不存在"}
        node = self.project.get_node(node_id)
        if not node:
            return {"ok": False, "error": "节点不存在"}
        if node.type == "key_press" or node.type in ("scroll_up", "scroll_down"):
            return {"ok": False, "error": "该节点类型没有“重复点击”，请选鼠标点击节点"}
        try:
            add_repeat = int(add_repeat or 0)
            extra_wait_ms = max(0, int(extra_wait_ms or 0))
            rounds = max(1, int(rounds or 1))
        except Exception:
            return {"ok": False, "error": "参数非法"}
        ov = {"id": f"ov_{int(time.time() * 1000)}_{len(self._overrides)}",
              "flow_id": flow_id, "node_id": node_id,
              "add_repeat": add_repeat, "extra_wait_ms": extra_wait_ms,
              "rounds": rounds, "created": time.time()}
        self._overrides.append(ov)
        self._event("log",
                    message=f"⚙ 已加入临时介入：节点「{node.name or node_id}」"
                            f"+{add_repeat} 次、额外等待 "
                            f"{round(extra_wait_ms / 60000.0, 1)} 分钟（{rounds} 轮）")
        return {"ok": True, "override": ov}

    def list_overrides(self):
        return {"ok": True, "items": list(self._overrides)}

    def clear_overrides(self, flow_id: str = ""):
        if flow_id:
            self._overrides = [o for o in self._overrides
                               if o.get("flow_id") != flow_id]
        else:
            self._overrides = []
        return {"ok": True}

    def _take_overrides_for(self, flow_id):
        take, keep = [], []
        for o in self._overrides:
            if o.get("flow_id") == flow_id and o.get("rounds", 0) > 0:
                take.append(o)
                o["rounds"] -= 1
                if o["rounds"] > 0:
                    keep.append(o)
            else:
                keep.append(o)
        self._overrides = keep
        return take

    def _apply_overrides(self, proj, overrides):
        """把节点级临时覆盖应用到项目副本；返回 (proj2, 额外等待ms)。"""
        if not overrides:
            return proj, 0
        import copy as _copy
        nodes = list(proj.nodes)
        index = {n.id: i for i, n in enumerate(nodes)}
        extra_wait = 0
        for ov in overrides:
            i = index.get(ov.get("node_id"))
            if i is None:
                continue
            n2 = _copy.copy(nodes[i])
            add = int(ov.get("add_repeat") or 0)
            if add:
                n2.repeat_count = max(0, int(getattr(n2, "repeat_count", 0) or 0) + add)
            nodes[i] = n2
            extra_wait += int(ov.get("extra_wait_ms") or 0)
        proj2 = _copy.copy(proj)
        proj2.nodes = nodes
        return proj2, extra_wait

    def log_tail(self, n: int = 50):
        try:
            n = max(1, min(500, int(n or 50)))
        except Exception:
            n = 50
        return {"ok": True, "lines": list(self._log_ring)[-n:]}

    def gc_status(self):
        """诊断用：返回 GC 保护状态（自动 GC 是否关闭、UI 定时器是否已装）。"""
        import gc
        from . import gcguard
        return {"auto_gc_enabled": gc.isenabled(), "ui_gc_installed": gcguard._installed}

    # ---------------- 项目 ----------------

    def list_projects(self):
        return storage.list_projects()

    def project_names(self):
        """轻量返回 {folder: 显示名}（不解析节点大图），管理弹窗用。"""
        return storage.project_names()

    def load_project(self, folder: str):
        self.project_folder = folder
        self._img_cache.clear()
        self.project = storage.load_project(folder)
        if self.project is None:
            return None
        return self._project_payload()

    def create_project(self, name: str):
        name = (name or "").strip()
        if not name:
            return {"ok": False, "error": "名称不能为空"}
        folder = storage.slugify(name)
        if folder in storage.list_projects():
            return {"ok": False, "error": "已存在同名项目"}
        self.project_folder = folder
        self.project = Project(name=name)
        storage.save_project(self.project)
        return {"ok": True, "folder": folder, "project": self._project_payload()}

    def rename_project(self, new_name: str, folder: str = ""):
        """重命名项目：同步改文件夹名与项目显示名（图片随文件夹一起移动）。

        不传 folder 则重命名当前活动项目；传 folder 可重命名任意项目（管理窗用）。
        """
        new_name = (new_name or "").strip()
        if not new_name:
            return {"ok": False, "error": "名称不能为空"}
        old_folder = (folder or "").strip() or self.project_folder
        if not old_folder:
            return {"ok": False, "error": "无活动项目"}
        old_proj = storage.load_project(old_folder)
        if old_proj is None:
            return {"ok": False, "error": "项目不存在或已损坏"}
        new_folder = storage.slugify(new_name)
        if new_folder != old_folder and new_folder in storage.list_projects():
            return {"ok": False, "error": "已存在同名项目"}
        if new_folder != old_folder:
            if not storage.rename_project_folder(old_folder, new_folder):
                return {"ok": False, "error": "重命名失败（目标可能已存在）"}
        old_proj.name = new_name
        # 存到新文件夹（slug 可能因名称而变）
        self_save_folder = self.project_folder
        try:
            storage.save_project(old_proj)
        finally:
            self.project_folder = self_save_folder
        is_current = (old_folder == self.project_folder)
        if is_current:
            self.project_folder = new_folder
            self.project = old_proj
        payload = self._project_payload() if is_current else None
        return {"ok": True, "folder": new_folder, "old_folder": old_folder,
                "project": payload}

    def delete_project(self, folder: str):
        """删除指定项目（整个目录含截图）。若删的是当前项目，清空活动项目。"""
        folder = (folder or "").strip()
        if not folder:
            return {"ok": False, "error": "未指定项目"}
        if folder not in storage.list_projects():
            return {"ok": False, "error": "项目不存在"}
        if not storage.delete_project(folder):
            return {"ok": False, "error": "删除失败"}
        if self.project_folder == folder:
            self.project = None
            self.project_folder = ""
        return {"ok": True}

    def reorder_projects(self, folders):
        """持久化项目顺序（folder 名数组）。"""
        try:
            names = [str(x) for x in (folders or [])]
            storage.reorder_projects(names)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def duplicate_project(self, folder: str):
        """整体复制指定项目（含截图），自动去重命名，排序表插在源项之后。"""
        folder = (folder or "").strip()
        if not folder:
            return {"ok": False, "error": "未指定项目"}
        existing = storage.list_projects()
        if folder not in existing:
            return {"ok": False, "error": "项目不存在"}
        src_name = storage.project_display_name(folder)
        # 自动生成不重名的目标显示名：名_副本、名_副本_1、名_副本_2…
        # （原实现 base + "_" + k 中 k 是 int，第二次复制会 TypeError，已一并修正）
        used = {storage.project_display_name(f) for f in existing}
        base = src_name + "_副本"
        dst_name, k = base, 1
        while dst_name in used:
            dst_name = base + "_" + str(k)
            k += 1
        try:
            new_folder = storage.copy_project(folder, dst_name)
        except Exception as e:
            return {"ok": False, "error": "复制失败：" + str(e)}
        # 排序表：把新副本插到源项紧后面
        try:
            s = storage.load_settings()
            order = [x for x in s.get("project_order", []) if x != new_folder]
            if folder in order:
                order.insert(order.index(folder) + 1, new_folder)
            else:
                order.append(new_folder)
            s["project_order"] = order
            storage.save_settings(s)
        except Exception:
            pass
        return {"ok": True, "folder": new_folder, "name": dst_name}

    # ---------------- 方案导入导出（.ag） ----------------

    def _desktop_dir(self) -> str:
        home = os.path.expanduser("~")
        desktop = os.path.join(home, "Desktop")
        return desktop if os.path.isdir(desktop) else home

    def export_project(self, folder: str = ""):
        """把项目（含节点截图）导出为单个 .ag 方案文件；不传 folder 则导出当前项目。"""
        folder = (folder or "").strip() or self.project_folder
        if not folder:
            return {"ok": False, "error": "请先选择要导出的项目"}
        proj = storage.load_project(folder)
        if proj is None:
            return {"ok": False, "error": "项目不存在或已损坏"}
        try:
            result = self.window.create_file_dialog(
                webview.FileDialog.SAVE,
                directory=self._desktop_dir(),
                save_filename=proj.name + ".ag",
                file_types=("AutoTrigger 方案 (*.ag)",),
            )
        except Exception as e:
            return {"ok": False, "error": "文件对话框异常：" + str(e)}
        if not result:
            return {"ok": False, "cancelled": True}
        path = result[0]
        if not path.lower().endswith(".ag"):
            path += ".ag"
        try:
            scheme = storage.build_scheme(folder)
            storage.write_scheme(path, scheme)
        except Exception as e:
            return {"ok": False, "error": "导出失败：" + str(e)}
        return {"ok": True, "path": path, "name": proj.name}

    def export_projects(self, folders):
        """批量导出：弹一次"选择文件夹"对话框，把勾选的每个项目各写成 <名称>.ag。

        重名文件自动加 _1/_2；返回成功写出的数量。
        """
        names = []
        for x in (folders or []):
            f = str(x or "").strip()
            if f and f not in names and f in storage.list_projects():
                names.append(f)
        if not names:
            return {"ok": False, "error": "请先勾选要导出的项目"}
        try:
            result = self.window.create_file_dialog(
                webview.FileDialog.FOLDER,
                directory=self._desktop_dir(),
            )
        except Exception as e:
            return {"ok": False, "error": "文件夹对话框异常：" + str(e)}
        if not result:
            return {"ok": False, "cancelled": True}
        out_dir = result if isinstance(result, str) else result[0]
        if not out_dir or not os.path.isdir(out_dir):
            return {"ok": False, "error": "所选文件夹无效"}
        count = 0
        used = set()
        for folder in names:
            proj = storage.load_project(folder)
            if proj is None:
                continue
            base = storage.slugify(proj.name)
            fname = base + ".ag"
            i = 1
            while fname.lower() in used or os.path.exists(os.path.join(out_dir, fname)):
                fname = "%s_%d.ag" % (base, i)
                i += 1
            used.add(fname.lower())
            try:
                storage.write_scheme(os.path.join(out_dir, fname),
                                     storage.build_scheme(folder))
                count += 1
            except Exception:
                continue
        if count == 0:
            return {"ok": False, "error": "导出失败（方案无法读取或写入）"}
        return {"ok": True, "count": count, "dir": out_dir}

    def import_project(self):
        """选择 .ag 方案导入为新项目；重名自动 _1；坏文件安全拒绝不崩。"""
        try:
            result = self.window.create_file_dialog(
                webview.FileDialog.OPEN,
                directory=self._desktop_dir(),
                allow_multiple=False,
                file_types=("AutoTrigger 方案 (*.ag)",),
            )
        except Exception as e:
            return {"ok": False, "error": "文件对话框异常：" + str(e)}
        if not result:
            return {"ok": False, "cancelled": True}
        path = result[0]
        try:
            scheme = storage.read_scheme(path)
            folder, proj = storage.import_scheme(scheme)
        except ValueError as e:
            return {"ok": False, "error": str(e)}
        except Exception:
            return {"ok": False, "error": "方案文件已损坏，导入失败"}
        self.project_folder = folder
        self.project = proj
        return {"ok": True, "folder": folder, "project": self._project_payload()}

    def _project_payload(self) -> dict:
        # 只下发结构（约 300 KB）；截图由前端按需调用 get_images() 取，
        # 避免把几百张图的 base64 一次性塞进桥（DOAXVV 曾达 35 MB）。
        return self.project.to_dict()

    def get_images(self, node_ids):
        """按需返回节点截图 dataURL：{node_id: dataURL}。

        同一图片文件只读/编码一次；前端会按项目/功能分批请求。
        """
        if not self.project or not isinstance(node_ids, (list, tuple, set)):
            return {}
        want = {str(i) for i in node_ids}
        by_file = {}
        for n in self.project.nodes:
            if n.id in want and getattr(n, "image", ""):
                by_file.setdefault(n.image, []).append(n.id)
        out = {}
        for image_file, ids in by_file.items():
            url = self._read_image(image_file)
            if not url:
                continue
            for nid in ids:
                out[nid] = url
        return out

    def _read_image(self, image_file: str) -> str:
        if not image_file:
            return ""
        path = storage.image_path(self.project.name, image_file)
        try:
            st = os.stat(path)
        except OSError:
            return ""
        key = (self.project_folder or "", image_file, st.st_mtime_ns, st.st_size)
        cached = self._img_cache.get(key)
        if cached is not None:
            return cached
        try:
            with open(path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode("ascii")
        except OSError:
            return ""
        url = f"data:image/png;base64,{b64}"
        if len(self._img_cache) > 4096:
            self._img_cache.clear()
        self._img_cache[key] = url
        return url


    def save_project(self, data: dict):
        """前端下发整包项目数据；校验、落盘，并把新节点截图字节写入 images/。"""
        if not self.project:
            return {"ok": False, "error": "无活动项目"}
        try:
            images = data.pop("_images", {})   # node_id -> dataURL
            proj = Project.from_dict(data)
            for node in proj.nodes:
                url = images.get(node.id)
                if url and url.startswith("data:image"):
                    b64 = url.split(",", 1)[1]
                    raw = base64.b64decode(b64)
                    fname = node.image or f"node_{node.id}.png"
                    node.image = fname
                    img_path = storage.image_path(proj.name, fname)
                    os.makedirs(os.path.dirname(img_path), exist_ok=True)
                    with open(img_path, "wb") as f:
                        f.write(raw)
            storage.save_project(proj)
            self.project = proj
            self._img_cache.clear()   # 截图可能被覆盖写：缓存整体失效
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def merge_projects(self, folders):
        """把多个项目合并为一个新项目（源项目保留、不删除）。

        按 folders 顺序依次并入：合并名 = 第一个项目名 + "_合并"；功能名、节点名
        冲突时追加 _1/_2，不冲突保留原名。节点 id 全部重新生成并重映射步骤引用，
        节点截图复制到新项目 images/。返回 {ok, folder, name}。
        """
        import shutil
        try:
            folders = [str(f) for f in (folders or []) if f]
            if len(folders) < 2:
                return {"ok": False, "error": "请至少选择两个项目"}
            src_projects = []
            for f in folders:
                proj = storage.load_project(f)
                if proj is None:
                    return {"ok": False, "error": f"项目「{f}」不存在或已损坏"}
                src_projects.append(proj)

            base_name = (src_projects[0].name or folders[0]) + "_合并"
            existing = set(storage.list_projects())
            merge_name, k = base_name, 1
            while storage.slugify(merge_name) in existing:
                merge_name = base_name + "_" + str(k)
                k += 1

            merged = Project(name=merge_name)
            used_flow = set()
            used_node = set()

            def _uniq(name, used):
                name = name or "未命名"
                if name not in used:
                    used.add(name)
                    return name
                i = 1
                while f"{name}_{i}" in used:
                    i += 1
                out = f"{name}_{i}"
                used.add(out)
                return out

            for proj in src_projects:
                # 窗口/进程绑定：第一个非空的胜出
                if not merged.window_title and proj.window_title:
                    merged.window_title = proj.window_title
                if not merged.process_name and proj.process_name:
                    merged.process_name = proj.process_name

                # 节点：旧 id -> 新节点（含重命名、id 重映射、截图复制）
                id_map = {}
                for old_node in proj.nodes:
                    nn = Node.from_dict(old_node.to_dict())
                    nn.id = new_id("node")
                    nn.name = _uniq(old_node.name, used_node)
                    # 复制截图文件到新项目
                    if old_node.image:
                        try:
                            src_img = storage.image_path(proj.name, old_node.image)
                            if os.path.isfile(src_img):
                                dst_img = storage.image_path(merge_name, old_node.image)
                                os.makedirs(os.path.dirname(dst_img), exist_ok=True)
                                shutil.copy2(src_img, dst_img)
                        except Exception:
                            pass
                    merged.nodes.append(nn)
                    id_map[old_node.id] = nn

                # 功能：深拷贝步骤并重映射 node_id
                for old_flow in proj.flows:
                    nf = Flow.from_dict(old_flow.to_dict())
                    nf.id = new_id("flow")
                    nf.name = _uniq(old_flow.name, used_flow)
                    for st in nf.steps:
                        if st.kind == "node":
                            mapped = id_map.get(st.node_id)
                            st.node_id = mapped.id if mapped else ""
                    merged.flows.append(nf)

            storage.save_project(merged)
            # 真正的「合并」：源项目并入后全部删除（含截图，并清理排序表）
            failed_del = []
            for f in folders:
                try:
                    if not storage.delete_project(f):
                        failed_del.append(f)
                except Exception:
                    failed_del.append(f)
            if failed_del:
                self._event("log",
                            message="! 合并后以下源项目文件夹未能删净（可手动删除）："
                                    + "、".join(failed_del))
            return {"ok": True, "folder": storage.slugify(merge_name),
                    "name": merge_name, "failed_delete": failed_del}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ---------------- 拾取 ----------------

    def pick_any(self):
        return self._pick(picker.pick_any)

    def _pick(self, fn):
        if not self.project:
            return {"ok": False, "error": "请先选择或新建项目"}
        if self.window:
            self.window.hide()
        try:
            data = tkhost.run_on_tk_thread(fn)   # Tk 会话固定在专用线程，避免跨线程 Tcl_Panic
            if data is None:
                return {"ok": False, "cancelled": True}
            return {"ok": True, "data": data}
        except Exception as e:
            return {"ok": False, "error": str(e)}
        finally:
            if self.window:
                self.window.show()
                self.window.restore()

    # ---------------- 自定义截图（框选区域） ----------------

    def capture_region(self):
        """QQ/微信式区域截图：隐藏主窗 → 抓整屏 → 独立全屏 Tk 窗口框选 → 裁剪。

        整个过程在桥接线程内阻塞完成（与拾取/录制一致），结束后恢复主窗。
        返回裁剪图 dataURL；取消返回 cancelled。
        """
        from . import capture as _cap
        if self.window:
            self.window.hide()
        try:
            time.sleep(0.25)   # 等窗口隐藏动画完成，避免把自己截进去
            rect, img = tkhost.run_on_tk_thread(_cap.select_region)
            if not rect:
                return {"ok": False, "cancelled": True}
            data_url = _cap.crop_to_data_url(img, rect)
            x, y, w, h = rect
            return {"ok": True, "image": data_url, "w": w, "h": h,
                    "x": x, "y": y}
        except Exception as e:
            return {"ok": False, "error": str(e)}
        finally:
            if self.window:
                self.window.show()
                self.window.restore()

    # ---------------- 摸鱼模式（全屏半透明遮罩） ----------------

    def stealth_start(self):
        """开启摸鱼模式：全屏半透明纯黑遮罩（鼠标/键盘穿透），小键盘 +/- 调明暗，Esc 退出。

        在守护线程中运行，不阻塞桥接；退出时把不透明度写回设置（记忆）。
        """
        from . import stealth as _stealth
        if self._stealth_thread and self._stealth_thread.is_alive():
            return {"ok": True, "already": True}
        try:
            alpha = float(storage.load_settings().get("stealth_alpha", 0.8))
        except Exception:
            alpha = 0.8

        def on_change(a):
            try:
                s = storage.load_settings()
                s["stealth_alpha"] = round(float(a), 2)
                storage.save_settings(s)
            except Exception:
                pass

        def worker():
            try:
                tkhost.run_on_tk_thread(_stealth.run_stealth, alpha, on_change)
            except Exception:
                pass

        t = threading.Thread(target=worker, daemon=True)
        self._stealth_thread = t
        t.start()
        return {"ok": True}

    def preview_node(self, node_dict):
        """预览鼠标节点位置：最小化主窗 → 在目标屏幕位置显示红点准心 → 点击后恢复。

        node_dict 为前端当前节点（含可能尚未保存的 cx/cy/ref_width）。区域解析
        与执行器共用 executor.resolve_target_area，坐标换算用 coord.to_screen。
        """
        from . import preview as _preview
        from .executor import resolve_target_area
        from . import coord as _coord
        if not self.project:
            return {"ok": False, "error": "请先选择或新建项目"}
        if not isinstance(node_dict, dict):
            return {"ok": False, "error": "节点数据无效"}
        try:
            l, t, w, h, _hwnd = resolve_target_area(self.project)
            ref_w = int(node_dict.get("ref_width") or w)
            sx, sy = _coord.to_screen(
                int(node_dict.get("cx", 0)), int(node_dict.get("cy", 0)),
                l, t, w, h, ref_w)
        except Exception as e:
            return {"ok": False, "error": "位置计算失败：" + str(e)}

        if self.window:
            try:
                self.window.minimize()   # 最小化到任务栏（不是托盘）
            except Exception:
                pass
        try:
            time.sleep(0.25)   # 等最小化动画，避免遮挡
            tkhost.run_on_tk_thread(_preview.preview_at, sx, sy)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
        finally:
            if self.window:
                try:
                    self.window.show()
                    self.window.restore()
                except Exception:
                    pass

    # ---------------- 录制 ----------------

    def record(self):
        """录制鼠标点击/按键，返回动作序列（前端转换为节点+流程）。"""
        if not self.project:
            return {"ok": False, "error": "请先选择或新建项目"}
        if self.window:
            self.window.hide()
        try:
            data = tkhost.run_on_tk_thread(recorder.record)
            if data is None:
                return {"ok": False, "cancelled": True}
            return {"ok": True, "data": data}
        except Exception as e:
            return {"ok": False, "error": str(e)}
        finally:
            if self.window:
                self.window.show()
                self.window.restore()

    # ---------------- 运行 ----------------

    def run_flow(self, flow_id: str):
        return self._start_single_run(flow_id, "")

    def run_flow_from(self, flow_id: str, step_id: str):
        """从指定步骤开始单次运行（“从此步播放”）。"""
        return self._start_single_run(flow_id, step_id or "")

    def _start_single_run(self, flow_id: str, start_step_id: str = ""):
        if not self.project:
            return {"ok": False, "error": "无活动项目"}
        flow = next((f for f in self.project.flows if f.id == flow_id), None)
        if not flow:
            return {"ok": False, "error": "功能不存在"}
        if not flow.steps:
            return {"ok": False, "error": "功能为空，请先拼入节点"}
        start_idx = 0
        if start_step_id:
            start_idx = next((i for i, s in enumerate(flow.steps)
                              if s.id == start_step_id), -1)
            if start_idx < 0:
                return {"ok": False, "error": "起始步骤不存在"}
            if flow.steps[start_idx].kind == "wait":
                return {"ok": False, "error": "等待块不能作为起始步骤"}
        with self._run_lock:
            self._run_seq += 1
            seq = self._run_seq
            self._stop_workers(join=True)
            self.executor = None

            def on_finished():
                if seq != self._run_seq:      # 已被新运行取代：静默收尾
                    return
                self._hotkeys_disarm()
                self._event("finished", flow_id=flow_id, ok=True, run_id=seq)

            def on_failed(err):
                if seq != self._run_seq:
                    return
                self._hotkeys_disarm()
                self._event("finished", flow_id=flow_id, ok=False, error=err,
                            run_id=seq)

            ovs = self._take_overrides_for(flow_id)
            proj_run, _ov_wait = self._apply_overrides(self.project, ovs)
            if ovs:
                self._event("log", message=f"⚙ 本次运行应用临时介入 {len(ovs)} 条")
            self.executor = Executor(
                proj_run, flow,
                on_log=lambda m: self._event("log", message=m),
                on_step=lambda m: self._event("step", message=m),
                on_progress=lambda c, t, d: self._event(
                    "progress", cur=c, total=t, desc=d, flow_id=flow_id),
                on_finished=on_finished,
                on_failed=on_failed,
                pause_event=self._pause,
                start_step_id=start_step_id,
            )
            self._hotkeys_arm()
            self.executor.start()
        tail = f"（从第 {start_idx + 1} 步开始）" if start_step_id else ""
        self._event("log", message=f"▶ 启动功能「{flow.name}」{tail}")
        return {"ok": True, "run_id": seq}

    def stop_run(self):
        with self._run_lock:
            self._stop_workers(join=True)
            self.executor = None
            self._hotkeys_disarm()
        return {"ok": True}

    # ---------------- 间隔循环运行 ----------------

    def start_interval_run(self, flow_id: str, mode: str, seconds: int,
                           jitter: int = 0, rounds: int = 0):
        if not self.project:
            return {"ok": False, "error": "无活动项目"}
        flow = next((f for f in self.project.flows if f.id == flow_id), None)
        if not flow:
            return {"ok": False, "error": "功能不存在"}
        if not flow.steps:
            return {"ok": False, "error": "功能为空，请先拼入节点"}
        if mode not in ("start", "end"):
            mode = "end"
        try:
            seconds = int(seconds)
        except Exception:
            return {"ok": False, "error": "间隔秒数非法"}
        if seconds < 1:
            return {"ok": False, "error": "间隔至少 1 秒"}
        try:
            jitter = max(0, int(jitter or 0))
        except Exception:
            jitter = 0
        try:
            rounds = int(rounds or 0)
        except Exception:
            return {"ok": False, "error": "循环次数非法"}
        if rounds < 0:
            rounds = 0
        if rounds > 999999:
            rounds = 999999

        with self._run_lock:
            self._run_seq += 1
            seq = self._run_seq
            self._stop_workers(join=True)
            self.executor = None
            self._interval_stop.clear()
            self._hotkeys_arm()
            t = threading.Thread(
                target=self._interval_loop,
                args=(seq, flow_id, mode, seconds, jitter, rounds), daemon=True)
            self._interval_thread = t
            t.start()
        hh, mm, ss = seconds // 3600, (seconds % 3600) // 60, seconds % 60
        jit_txt = f" · 每轮随机增加 0~{jitter}秒" if jitter > 0 else ""
        rounds_txt = "无限轮" if rounds == 0 else f"{rounds} 轮"
        self._event("log",
                    message=f"🔁 间隔运行「{flow.name}」· "
                            f"{'从运行开始计时' if mode == 'start' else '从单次结束计时'} · "
                            f"间隔 {hh}时{mm}分{ss}秒{jit_txt} · {rounds_txt}")
        return {"ok": True, "run_id": seq}

    def _stop_workers(self, join: bool = True):
        """给三种循环线程置停止位、停当前 Executor，并按需 join 等它们真正退出。

        ★这里不动 _run_seq / _hotkeys：用户停止时代次不变，各线程 finally 会正常
          发结束事件并注销热键；而启动新一代前会先自增代次，旧线程收尾时自动跳过
          这些副作用（否则旧运行会把新运行「关掉」但脚本继续跑）。
        """
        # 先在【调用线程】注销热键：避免循环线程 finally 再拦 F10(它自己) 时互相等待
        self._hotkeys_disarm()
        self._interval_stop.set()
        self._batch_stop.set()
        self._loop_stop.set()
        ex = self.executor
        if ex is not None:
            try:
                ex.stop()
            except Exception:
                pass
            if join and ex is not threading.current_thread() and ex.is_alive():
                try:
                    ex.join(timeout=2.0)
                except Exception:
                    pass
        if join:
            for attr in ("_interval_thread", "_batch_thread", "_loop_thread"):
                t = getattr(self, attr)
                if t is not None and t is not threading.current_thread() and t.is_alive():
                    try:
                        t.join(timeout=3.0)
                    except Exception:
                        pass
                if getattr(self, attr) is t:
                    setattr(self, attr, None)
        # 停止后不残留暂停态（间隔等待阶段 executor 已为 None，旧实现会漏清）
        if self._pause.is_set():
            self._pause.clear()
            self._event("resumed")

    def stop_interval_run(self):
        with self._run_lock:
            self._stop_workers(join=True)
            self.executor = None
            self._hotkeys_disarm()

    # ---------------- 批量运行（勾选功能） ----------------

    def run_batch(self, flow_ids, mode: str):
        """顺序/随机运行勾选的功能（各一次）。mode: 'sequence' | 'random'。"""
        if not self.project:
            return {"ok": False, "error": "无活动项目"}
        ids = [fid for fid in (flow_ids or []) if fid]
        flows = [f for f in self.project.flows if f.id in ids and f.steps]
        if not flows:
            return {"ok": False, "error": "没有可运行的勾选功能（未勾选或功能为空）"}
        with self._run_lock:
            self._run_seq += 1
            seq = self._run_seq
            self._stop_workers(join=True)
            self.executor = None
            self._batch_stop.clear()
            self._hotkeys_arm()
            t = threading.Thread(target=self._batch_loop,
                                 args=(seq, flows, mode), daemon=True)
            self._batch_thread = t
            t.start()
        self._event("log",
                    message=f"▶ 批量运行（{'顺序' if mode == 'sequence' else '随机'}）："
                            + "、".join(f.name for f in flows))
        return {"ok": True, "count": len(flows), "run_id": seq}

    def _batch_loop(self, seq, flows, mode: str):
        import random as _random
        ordered = list(flows)
        if mode == "random":
            _random.shuffle(ordered)
        total = len(ordered)
        try:
            for i, flow in enumerate(ordered, 1):
                if self._batch_stop.is_set():
                    break
                self._event("batch_progress", index=i, total=total,
                            name=flow.name, flow_id=flow.id)
                self._event("log", message=f"── 批量 [{i}/{total}] {flow.name} ──")
                done = threading.Event()

                def on_finished():
                    done.set()

                def on_failed(_err):
                    done.set()

                ex = Executor(
                    self.project, flow,
                    on_log=lambda m: self._event("log", message=m),
                    on_step=lambda m: self._event("step", message=m),
                    on_progress=lambda c, tt, d: self._event(
                        "progress", cur=c, total=tt, desc=d, flow_id=flow.id),
                    on_finished=on_finished,
                    on_failed=on_failed,
                    pause_event=self._pause,
                )
                self.executor = ex
                ex.start()
                while not done.wait(0.1):
                    if self._batch_stop.is_set():
                        ex.stop()
                        done.wait(timeout=2)
                        break
                self.executor = None
                if self._batch_stop.is_set():
                    break
        finally:
            if seq == self._run_seq:
                self._hotkeys_disarm()
                self._event("batch_finished", run_id=seq)
            if self._batch_thread is threading.current_thread():
                self._batch_thread = None

    # ---------------- 循环运行（勾选功能，按轮数/时间） ----------------

    def start_loop_run(self, flow_ids, stop_mode: str, rounds: int,
                       seconds: int, order: str):
        """按勾选功能循环运行。

        stop_mode: 'rounds'=跑满 rounds 轮；'time'=seconds 秒内一直跑，
        时间到后把当前这一轮跑完再结束。order: 'sequence' | 'random'。
        """
        if not self.project:
            return {"ok": False, "error": "无活动项目"}
        ids = [fid for fid in (flow_ids or []) if fid]
        flows = [f for f in self.project.flows if f.id in ids and f.steps]
        if not flows:
            return {"ok": False, "error": "没有可运行的勾选功能（未勾选或功能为空）"}
        if stop_mode not in ("rounds", "time"):
            stop_mode = "rounds"
        if order not in ("sequence", "random"):
            order = "sequence"
        if stop_mode == "rounds":
            try:
                rounds = int(rounds)
            except Exception:
                return {"ok": False, "error": "循环轮数非法"}
            if rounds < 1:
                return {"ok": False, "error": "循环轮数至少 1 轮"}
            seconds = 0
        else:
            try:
                seconds = int(seconds)
            except Exception:
                return {"ok": False, "error": "持续时间非法"}
            if seconds < 1:
                return {"ok": False, "error": "持续时间至少 1 秒"}
            rounds = 0
        with self._run_lock:
            self._run_seq += 1
            seq = self._run_seq
            self._stop_workers(join=True)
            self.executor = None
            self._loop_stop.clear()
            self._hotkeys_arm()
            t = threading.Thread(target=self._loop_loop,
                                 args=(seq, flows, stop_mode, rounds, seconds, order),
                                 daemon=True)
            self._loop_thread = t
            t.start()
        if stop_mode == "rounds":
            cond_txt = f"共 {rounds} 轮"
        else:
            hh, mm, ss = seconds // 3600, (seconds % 3600) // 60, seconds % 60
            cond_txt = f"持续 {hh}时{mm}分{ss}秒（到点跑完当前轮）"
        self._event("log",
                    message=f"🔁 循环运行 · {'顺序' if order == 'sequence' else '随机'} · "
                            + cond_txt + "：" + "、".join(f.name for f in flows))
        return {"ok": True, "count": len(flows), "run_id": seq}

    def _loop_loop(self, seq, flows, stop_mode: str, rounds: int,
                   seconds: int, order: str):
        import random as _random
        total = len(flows)
        start_ts = time.time()
        round_no = 0
        paused_total = 0.0     # 累计暂停秒数（暂停期间不计入持续时间）
        try:
            while not self._loop_stop.is_set():
                # 停止条件在每轮边界判定
                if stop_mode == "rounds":
                    if round_no >= rounds:
                        break
                else:
                    # 时间已到：不再开新一轮（上一轮已完整跑完）
                    # ★暂停时长要扣掉，否则暂停会"吃掉"持续时间
                    if time.time() - start_ts - paused_total >= seconds:
                        break
                round_no += 1
                ordered = list(flows)
                if order == "random":
                    _random.shuffle(ordered)
                for i, flow in enumerate(ordered, 1):
                    if self._loop_stop.is_set():
                        break
                    self._event("loop_progress", round=round_no,
                                total_rounds=(rounds if stop_mode == "rounds" else 0),
                                index=i, flow_total=total,
                                name=flow.name, flow_id=flow.id)
                    self._event("log",
                                message=f"── 循环 第{round_no}轮 [{i}/{total}] {flow.name} ──")
                    done = threading.Event()

                    def on_finished():
                        done.set()

                    def on_failed(_err):
                        done.set()

                    ex = Executor(
                        self.project, flow,
                        on_log=lambda m: self._event("log", message=m),
                        on_step=lambda m: self._event("step", message=m),
                        on_progress=lambda c, tt, d: self._event(
                            "progress", cur=c, total=tt, desc=d, flow_id=flow.id),
                        on_finished=on_finished,
                        on_failed=on_failed,
                        pause_event=self._pause,
                    )
                    self.executor = ex
                    ex.start()
                    while not done.wait(0.1):
                        if self._loop_stop.is_set():
                            ex.stop()
                            done.wait(timeout=2)
                            break
                    self.executor = None
                    paused_total += ex.paused_ms / 1000.0
                    if self._loop_stop.is_set():
                        break
        finally:
            if seq == self._run_seq:
                self._hotkeys_disarm()
                self._event("loop_finished", run_id=seq)
            if self._loop_thread is threading.current_thread():
                self._loop_thread = None

    def _interval_loop(self, seq, flow_id, mode: str, seconds: int,
                       jitter: int = 0, rounds: int = 0):
        round_no = 0
        total = rounds if rounds and rounds > 0 else 0   # 0 = 无限
        anchor = time.time()
        paused_total = 0.0     # 累计暂停秒数（暂停期间不计入间隔周期）
        try:
            while not self._interval_stop.is_set():
                # ★每轮按 id 从「当前项目」重新取功能：用的是最新保存的步骤/节点/参数。
                #   proj 与 flow 取自同一快照，避免保存时 self.project 被整体替换造成错配。
                proj = self.project
                flow = None
                if proj is not None:
                    flow = next((f for f in proj.flows if f.id == flow_id), None)
                if flow is None:
                    self._event("log",
                                message="! 间隔运行的功能已被删除（或切换了项目），已停止")
                    break
                if not flow.steps:
                    self._event("log",
                                message=f"! 功能「{flow.name}」已无步骤，间隔运行已停止")
                    break

                round_no += 1
                # 临时单次介入：轮次边界消费（用副本，不改存档、不影响上一轮）
                ovs = self._take_overrides_for(flow_id)
                ov_wait = 0
                if ovs:
                    proj, ov_wait = self._apply_overrides(proj, ovs)
                    self._event("log",
                                message=f"⚙ 第 {round_no} 轮应用临时介入 {len(ovs)} 条")
                self._event("interval_phase", round=round_no, total=total,
                            phase="run", seconds=0)
                self._event("log",
                            message=f"── 第 {round_no}" +
                                    (f"/{total}" if total else "") +
                                    f" 轮：{flow.name} ──")

                done = threading.Event()
                fid = flow.id

                def on_finished():
                    done.set()

                def on_failed(_err):
                    done.set()

                ex = Executor(
                    proj, flow,
                    on_log=lambda m: self._event("log", message=m),
                    on_step=lambda m: self._event("step", message=m),
                    on_progress=lambda c, tt, d: self._event(
                        "progress", cur=c, total=tt, desc=d, flow_id=fid),
                    on_finished=on_finished,
                    on_failed=on_failed,
                    pause_event=self._pause,
                )
                self.executor = ex
                ex.start()
                while not done.wait(0.1):
                    if self._interval_stop.is_set():
                        ex.stop()
                        done.wait(timeout=2)
                        break
                self.executor = None
                paused_total += ex.paused_ms / 1000.0
                if self._interval_stop.is_set():
                    break

                # 跑满指定轮数 → 直接停止（不再进入倒计时）
                if total and round_no >= total:
                    self._event("log", message=f"■ 间隔运行已完成 {total} 轮")
                    break

                # 计算到下一轮的等待时长；每轮再随机增加 0~jitter 秒
                extra = random.randint(0, jitter) if jitter > 0 else 0
                if mode == "start":
                    # 固定周期：以启动时刻为锚点，每 seconds(+随机) 触发一轮
                    # ★暂停时长要扣掉，否则暂停 10 分钟恢复后会攒下好几轮连发
                    elapsed = time.time() - anchor - paused_total
                    wait_s = seconds - elapsed + extra
                    anchor += seconds + extra
                else:
                    # 单次结束后再等待 seconds(+随机)
                    wait_s = seconds + extra
                wait_ms = max(0, int(wait_s * 1000)) + ov_wait
                if wait_ms > 0:
                    self._event("interval_phase", round=round_no, total=total,
                                phase="wait", seconds=int(wait_ms / 1000))
                    waited = 0
                    while waited < wait_ms and not self._interval_stop.is_set():
                        if self._pause.is_set():      # 等待倒计时也冻结
                            t0 = time.time()
                            while (self._pause.is_set()
                                   and not self._interval_stop.is_set()):
                                time.sleep(0.05)
                            paused_total += time.time() - t0
                            continue
                        chunk = min(200, wait_ms - waited)
                        time.sleep(chunk / 1000.0)
                        waited += chunk
        finally:
            if seq == self._run_seq:
                self._hotkeys_disarm()
                self._event("interval_stopped", run_id=seq)
            if self._interval_thread is threading.current_thread():
                self._interval_thread = None

    # ---------------- 热键 ----------------

    # 键位（用户指定）：F9 = 暂停/继续，F10 = 停止
    VK_F9 = 0x78
    VK_F10 = 0x79
    HKID_PAUSE = 0x4649
    HKID_STOP = 0x4650

    def start_hotkeys(self):
        """建好热键服务对象（此时不注册）。

        ★F9/F10 只在"运行期间"注册、运行结束立刻注销：平时不霸占这两个键，
          免得影响你在游戏或其它软件里正常使用它们。
        """
        if self._hk is None:
            from .hotkeys import HotkeyService
            self._hk = HotkeyService()

    def _hk_log(self, msg: str):
        """把热键诊断写进 logs/crash.log。

        ★旧实现把注册异常静默 `except: pass` 吞掉，导致「F9 一直没反应」
          却查不到任何线索（crash.log 里一条热键记录都没有）。这里全部留痕。
        """
        try:
            path = os.path.join(app_paths.logs_dir(), "crash.log")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                f.write("\n[%s] [热键] %s\n"
                        % (time.strftime("%H:%M:%S"), msg))
        except Exception:
            pass

    def _hotkeys_arm(self):
        """运行开始：注册 F9（暂停/继续）与 F10（停止）。

        走 autotrigger.hotkeys：独立线程 + 手写隐藏消息窗口 + 纯 ctypes。
        ★绝不再回到「RegisterHotKey(IntPtr.Zero) + Application.AddMessageFilter」
          那条老路——ctypes 无法转换 pythonnet 的 System.IntPtr，那行会直接抛
          ArgumentError，热键根本注册不上（实测定位：这是「按 F9 毫无反应」
          的真正原因）。
        """
        self.start_hotkeys()
        if self._hk is None:
            return
        info = self._hk.start([
            (self.HKID_PAUSE, self.VK_F9, self.toggle_run_pause),
            (self.HKID_STOP, self.VK_F10, self._hotkey_stop),
        ])
        if info.get("ok"):
            self._hk_log("热键已就绪 hwnd=%s：F9 暂停/继续 · F10 停止"
                         % info.get("hwnd"))
            self._event("log", message="■ 热键已就绪：F9 暂停/继续 · F10 停止")
            return
        names = {self.VK_F9: "F9", self.VK_F10: "F10"}
        parts = []
        for vk, err in (info.get("failed") or {}).items():
            why = "已被其它程序占用" if err == 1409 else "错误码 %s" % err
            parts.append("%s（%s）" % (names.get(vk, "键%s" % vk), why))
        if info.get("error"):
            parts.append(str(info["error"]))
        msg = "■ 热键注册失败：" + "、".join(parts) + "，请改用界面按钮"
        self._hk_log(msg + " raw=%r" % (info,))
        self._event("log", message=msg)

    def _hotkeys_disarm(self):
        """运行结束：注销热键（幂等）。"""
        if self._hk is not None:
            try:
                self._hk.stop()
            except Exception as e:
                self._hk_log("注销热键异常：%r" % (e,))

    def _hotkey_stop(self):
        """F10 → 停止。★在热键线程执行：只做纯 Python 动作（不碰 Tk/.NET）。"""
        try:
            self.stop_run()
            self._event("log", message="■ F10 停止")
        except Exception as e:
            self._hk_log("F10 停止异常：%r" % (e,))

    # ---------------- 暂停 / 继续 ----------------

    def _has_active_run(self) -> bool:
        return bool(self.executor is not None
                    or self._interval_thread is not None
                    or self._batch_thread is not None
                    or self._loop_thread is not None)

    def pause_run(self):
        """暂停（幂等）。"""
        if not self._has_active_run():
            return {"ok": False, "error": "当前没有正在运行的任务"}
        if self._pause.is_set():
            return {"ok": True, "paused": True}
        self._pause.set()
        self._event("log", message="⏸ 已暂停（F9 继续 · F10 停止）")
        self._event("paused")
        return {"ok": True, "paused": True}

    def resume_run(self):
        """继续（幂等）。"""
        if not self._pause.is_set():
            return {"ok": True, "paused": False}
        self._pause.clear()
        self._event("log", message="▶ 已继续")
        self._event("resumed")
        return {"ok": True, "paused": False}

    def toggle_run_pause(self):
        """F9：暂停 ⇄ 继续。可在热键线程调用（只碰 Event / queue）。"""
        if self._pause.is_set():
            return self.resume_run()
        if not self._has_active_run():
            self._hk_log("暂停/继续切换：当前没有正在运行的任务")
            return {"ok": False, "error": "当前没有正在运行的任务"}
        return self.pause_run()

    # 【已删除】旧实现 _register_f9_on_ui 的写法：
    #     user32.RegisterHotKey(IntPtr.Zero, ...) + Application.AddMessageFilter
    # ★它必然抛 ArgumentError（ctypes 无法把 pythonnet 的 System.IntPtr 转成
    #   C 参数），异常又被 `except Exception: pass` 静默吞掉 → 热键从未注册成功、
    #   过滤器从未挂上、界面也无任何提示。这是「按 F9 完全没反应」的真正原因。
    # 现已由 autotrigger/hotkeys.py（纯 ctypes + 独立线程 + 隐藏消息窗口）取代。

    # ---------------- 全局设置 ----------------

    def get_settings(self):
        return storage.load_settings()

    def save_setting(self, key: str, value):
        if key not in storage.DEFAULT_SETTINGS:
            return {"ok": False, "error": "未知设置项"}
        if key == "theme" and value not in ("light", "dark", "auto"):
            return {"ok": False, "error": "主题取值非法"}
        if key == "interval_mode" and value not in ("start", "end"):
            return {"ok": False, "error": "计时方式取值非法"}
        if key == "interval_seconds":
            try:
                value = int(value)
            except Exception:
                return {"ok": False, "error": "间隔秒数非法"}
            if value < 1:
                return {"ok": False, "error": "间隔至少 1 秒"}
        if key == "interval_jitter":
            try:
                value = int(value)
            except Exception:
                return {"ok": False, "error": "随机秒数非法"}
            if value < 0:
                return {"ok": False, "error": "随机秒数不能为负"}
        if key == "last_project":
            value = str(value or "").strip()
        if key == "ui_scale":
            value = storage.normalize_ui_scale(value)
            if value is None:
                return {"ok": False, "error": "界面比例取值非法"}
        if key == "allow_cli_control":
            value = bool(value)
        settings = storage.load_settings()
        settings[key] = value
        try:
            storage.save_settings(settings)
        except Exception as e:
            return {"ok": False, "error": str(e)}
        out = {"ok": True, "settings": settings}
        if key == "ui_scale":
            # 立即生效（窗口物理尺寸 + WebView2 缩放），无需重启程序
            out["ui_scale"] = self.apply_ui_scale(value)
        if key == "allow_cli_control":
            # 立即开启/关闭本机命令行控制（仅 127.0.0.1 + 令牌）
            try:
                from . import control as _control
                if value:
                    out["control"] = _control.start(self, app_paths.app_dir())
                else:
                    out["control"] = _control.stop(app_paths.app_dir())
            except Exception as e:
                return {"ok": False, "error": "命令行控制切换失败：" + str(e)}
        return out

    # ---------------- 版本信息 ----------------

    def get_version_info(self):
        """当前版本 / 最新版本（供设置界面显示一行「软件版本 | 最新版本」）。

        ★前端只在程序启动时调用一次；联网最长阻塞约 5 秒，所以前端用
          不 await 的方式调用，不拖慢启动。查不到最新版本时 latest 为空，
          前端显示「未知」——要下载新版本的用户自己去仓库 Releases 找。
        """
        return version.check()

    # ---------------- 项目级 UI 状态（勾选功能等，随项目文件夹存放） ----------------

    def get_ui_state(self, folder: str = ""):
        """读取指定项目（缺省=当前项目）的界面态；不存在时回空值。"""
        folder = (folder or "").strip() or self.project_folder
        if not folder or folder not in storage.list_projects():
            return {"checked_flow_ids": [], "interval_by_flow": {}}
        return storage.load_ui_state(folder)

    def save_flow_interval(self, folder: str, flow_id: str, mode: str,
                           seconds, jitter=0, rounds=0):
        """保存某个功能的「间隔运行」记忆（写入项目 ui_state.json，按功能 id）。

        ★项目必须仍存在，否则不落盘（原子写会 makedirs，避免重建已删项目目录）。
        rounds: 0 = 无限循环（∞），正数 = 循环次数。
        """
        folder = (folder or "").strip() or self.project_folder
        if not folder:
            return {"ok": False, "error": "未指定项目"}
        if folder not in storage.list_projects():
            return {"ok": False, "error": "项目不存在"}
        flow_id = str(flow_id or "").strip()
        if not flow_id:
            return {"ok": False, "error": "未指定功能"}
        if mode not in ("start", "end"):
            return {"ok": False, "error": "计时方式取值非法"}
        try:
            seconds = int(seconds)
            jitter = int(jitter)
            rounds = int(rounds or 0)
        except Exception:
            return {"ok": False, "error": "间隔时间非法"}
        if seconds < 1:
            return {"ok": False, "error": "间隔至少 1 秒"}
        if jitter < 0:
            return {"ok": False, "error": "随机秒数不能为负"}
        if rounds < 0:
            rounds = 0
        if rounds > 999999:
            rounds = 999999
        try:
            cur = storage.load_ui_state(folder)
            ivs = dict(cur.get("interval_by_flow") or {})
            ivs[flow_id] = {"mode": mode, "seconds": seconds,
                            "jitter": jitter, "rounds": rounds}
            storage.save_ui_state(folder, {"interval_by_flow": ivs})
        except Exception as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True}

    def save_ui_state(self, folder: str, checked_flow_ids):
        """保存勾选的功能 id 列表。★项目必须仍存在，否则不落盘。

        （storage 的原子写会 makedirs，若放任写入会把已删除项目的目录重新建出来。）
        """
        folder = (folder or "").strip() or self.project_folder
        if not folder:
            return {"ok": False, "error": "未指定项目"}
        if folder not in storage.list_projects():
            return {"ok": False, "error": "项目不存在"}
        ids = [x for x in (checked_flow_ids or []) if isinstance(x, str)]
        try:
            storage.save_ui_state(folder, {"checked_flow_ids": ids[:500]})
        except Exception as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True}


def _write_boot_js(theme_mode: str):
    """在首帧渲染前把主题写入 web/boot.js，避免浅色用户启动时闪深色。

    boot.js 由 <head> 中 style.css 之前的 <script> 同步加载，
    在任何样式应用前就设置好 <html data-theme>。
    """
    boot = os.path.join(WEB_DIR, "boot.js")
    with open(boot, "w", encoding="utf-8") as f:
        f.write(
            '// 由程序启动时自动生成，请勿手动编辑\n'
            'document.documentElement.dataset.theme = '
            f'"{theme_mode}";\n'
        )


def main():
    storage.ensure_dirs()

    # 启动前确定主题并写入 boot.js，同时让原生窗口背景色与之一致
    settings = storage.load_settings()
    theme_mode = settings.get("theme", "auto")
    effective = storage.resolve_theme(theme_mode)
    try:
        _write_boot_js(theme_mode)
    except Exception:
        pass
    bg_color = "#F3F5F9" if effective == "light" else "#050608"

    api = Api()
    # 命令行控制（默认关；设置里开启后才监听本机 127.0.0.1 + 令牌）
    if settings.get("allow_cli_control"):
        try:
            from . import control as _control
            _control.start(api, app_paths.app_dir())
        except Exception:
            pass
    # 固定画布 + 整体缩放：给 pywebview 的 width/height 是【逻辑】像素（它会 ×scale
    # 转物理，见 winforms.py:208-212），这里按目标物理尺寸换算，尽量减少首帧差异。
    # 实测：首帧尺寸实际由 WinForms 的 AutoScaleMode.Dpi 决定（与这里的初值无关，
    # 会短暂偏大），真正生效靠下面 20ms 轮询的 watcher（约 0.1s 内纠正到目标）。
    _dpi0 = system_dpi_scale() or 1.0
    try:
        _phys_h0 = winutils.screen_size()[1]
    except Exception:
        _phys_h0 = 1080
    _mode0, _pw, _ph, _zoom0 = storage.ui_geometry(ui_scale_mode(), _dpi0, _phys_h0)
    init_w = max(1, int(round(_pw / _dpi0)))
    init_h = max(1, int(round(_ph / _dpi0)))
    window = webview.create_window(
        "AutoTrigger",
        url=os.path.join(WEB_DIR, "index.html"),
        js_api=api,
        width=init_w, height=init_h, min_size=(init_w, init_h),
        resizable=False, zoomable=False,
        frameless=True, easy_drag=False,
        background_color=bg_color,
        text_select=False,
    )
    api.window = window
    api.start_hotkeys()

    # 固定画布 + 整体缩放：窗口出现后统一套用当前档位的几何
    # （物理尺寸 = 1280×820 × 2 × userScale；WebView2 缩放 = 2×userScale/系统DPI比例）。
    # MinimumSize 与 MaximumSize 都钉死在该尺寸，彻底封死 Win+↑ / 双击标题栏最大化。
    # Form 在 webview.start() 后才创建，起 watcher 等它出现再投递到 UI 线程。
    def _clamp_watcher():
        form = None
        # 20ms 轮询：Form 一出现就立刻套用目标几何，把「首帧尺寸」的闪现压到最短
        # （pywebview 建窗口时会把逻辑尺寸 ×scale，随后 WinForms 的
        #   AutoScaleMode.Dpi 又按 DPI 缩一次 → 首帧会偏大，见下方注释。）
        for _ in range(3000):                   # 最多等 ~60s
            form = api._form()
            if form is not None:
                break
            threading.Event().wait(0.02)
        if form is None:
            return

        def apply():
            apply_ui_geometry(form)             # 尺寸 + ZoomFactor + 居中，只此一处

        try:
            from System import Action
            form.BeginInvoke(Action(apply))
        except Exception:
            pass

    threading.Thread(target=_clamp_watcher,
                     name="AutoTrigger-LockSize", daemon=True).start()

    # 系统托盘图标（× 隐藏到托盘；右键菜单含外观主题 / 缩小到托盘 / 退出）
    from . import trayhost
    trayhost.install_tray(window, api)
    # 在 WinForms UI(STA) 线程安装周期 GC，避免后台线程回收 COM RCW 触发 0x80000003
    from . import gcguard
    if not gcguard.install_ui_gc(5000):
        import gc as _gc
        _gc.enable()   # 非 WinForms 后端回退普通自动 GC
    # 窗口/任务栏图标：显式传入设计稿 logo 转出的 app.ico。
    # （不传时 pywebview 会 ExtractIconW(sys.executable)，源码运行下取到的是
    #  pythonw.exe 的图标；打包后取到的正是 exe 图标本身，两条路径都对。）
    _app_icon = os.path.join(app_paths.assets_dir(), "app.ico")

    webview.start(gui="edgechromium", http_server=True,
                  icon=_app_icon if os.path.isfile(_app_icon) else None)
    try:
        from . import control as _control
        _control.stop(app_paths.app_dir())
    except Exception:
        pass


if __name__ == "__main__":
    main()
