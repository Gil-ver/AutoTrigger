# -*- coding: utf-8 -*-
"""专用 Tk 线程宿主。

★为什么需要它：Tcl/Tk 解释器有严格线程亲和性——一个 interp 必须由创建它的
线程销毁，否则 Tcl 会直接 Tcl_Panic("Tcl_AsyncDelete: async handler deleted
by the wrong thread") 中止整个进程（异常码 0x80000003，try/except 拦不住）。

pywebview 的 JS->Python 调用落在线程池的不同工作线程上，而拾取(picker)/区域
截图(capture)/录制(recorder)/摸鱼遮罩(stealth) 各自 tk.Tk()...destroy()，
多次使用后创建与销毁可能落在不同线程 -> 偶发闪退（事件查看器可见
pythonw.exe 崩在 tcl86t.dll 的 Tcl_PanicVA）。

解决：进程内唯一的长驻守护线程，所有 Tk 会话（函数内部自行 tk.Tk()/mainloop/
destroy）都提交到这同一个线程串行执行，保证 interp 的创建与销毁永远同线程。
调用方线程阻塞等待结果，用法不变。

进程退出时通过 atexit 在该 Tk 线程内统一销毁解释器，避免主线程终结 Tcl 触发
Tcl_AsyncDelete。
"""
from __future__ import annotations

import atexit
import datetime
import os
import threading
import queue
from typing import Any, Callable


def _log(msg: str):
    """记录一行到 logs/crash.log（与 main.py 同一文件，追加写）。

    每次 Tk 会话开始/结束各写一行：若进程在某次会话中原生 panic，文件最后一行
    停在 start，即可直接定位是哪个 Tk 操作。
    """
    try:
        from . import app_paths
        path = os.path.join(app_paths.logs_dir(), "crash.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write("[%s] [Tk线程] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), msg) + chr(10))
    except Exception:
        pass


class _TkHost:
    def __init__(self):
        self._q: "queue.Queue" = queue.Queue()
        self._t = threading.Thread(target=self._worker,
                                   name="AutoTrigger-Tk", daemon=True)
        self._t.start()

    def _worker(self):
        # 本线程常驻（daemon，随进程退出）。所有 tk.Tk() 都发生在这里，
        # 因此 Tcl 的进程级一次性初始化也固定在本线程。
        while True:
            item = self._q.get()
            if item is None or item == "__shutdown__":
                # 进程退出前在本 Tk 线程销毁所有 Tcl/Tk 对象，避免解释器被
                # 主线程终结而触发 Tcl_AsyncDelete(async handler deleted by
                # the wrong thread)。
                try:
                    import tkinter as _tk
                    import gc as _gc
                    if getattr(_tk, "_default_root", None) is not None:
                        try:
                            _tk._default_root.destroy()
                        except Exception:
                            pass
                        _tk._default_root = None
                    _gc.collect()
                except Exception:
                    pass
                return
            fn, args, kwargs, ev, box = item
            name = getattr(fn, "__qualname__", getattr(fn, "__name__", "?"))
            _log("会话开始 " + name)
            # 会话期间挂起 UI 线程代际 GC（崩溃点在会话结束后的 gc.collect(2)）
            try:
                from . import gcguard
                gcguard.suspend()   # 整个会话期间挂起 UI GC（不再是 0 秒空挂）
            except Exception:
                gcguard = None
            try:
                box["result"] = fn(*args, **kwargs)
                _log("会话结束 " + name)
            except BaseException as e:   # 含 TclError 等，回传给调用方
                box["error"] = e
                _log("会话异常 " + name + ": " + repr(e))
            finally:
                # 会话结束后再静默 UI GC 3 秒，避开 Tk 对象跨线程终结窗口
                try:
                    if gcguard is not None:
                        gcguard.resume()          # 先解除会话挂起
                        gcguard.resume_ui_gc(3.0) # 再静默 3 秒避开终结窗口
                except Exception:
                    pass
                ev.set()
                # Tk 的 win32 对象都出生在本 Tk 线程，必须在同一线程回收；早期版本
                # 把它们投递到 UI(STA) 线程做 gc.collect，跨线程终结反而触发原生
                # 0x80000003（crash.log: gcguard _collect_on_ui 崩溃）。这里只在本
                # 线程做第 0 代轻量回收，.NET/WebView2 的 RCW 仍由 gcguard 的
                # UI 定时器负责。
                try:
                    import tkinter as _tk
                    import gc as _gc
                    # Tkinter 会把最后一个根窗口缓存在 _default_root；在本线程
                    # 释放引用，保证其在正确线程被回收。
                    if getattr(_tk, "_default_root", None) is not None:
                        _tk._default_root = None
                    _gc.collect(0)
                except Exception:
                    pass

    def run(self, fn: Callable[..., Any], *args, **kwargs):
        """在专用 Tk 线程同步执行 fn，阻塞到其返回；异常原样抛回调用线程。"""
        ev = threading.Event()
        box: dict = {}
        self._q.put((fn, args, kwargs, ev, box))
        ev.wait()
        if "error" in box:
            raise box["error"]
        return box.get("result")

    def shutdown(self, timeout: float = 3.0):
        """进程退出时调用：让 Tk 线程自行销毁 Tcl 解释器（同步等待）。"""
        if not self._t.is_alive():
            return
        self._q.put("__shutdown__")
        self._t.join(timeout)


_host: "_TkHost | None" = None
_lock = threading.Lock()


def run_on_tk_thread(fn: Callable[..., Any], *args, **kwargs):
    """把一个完整的 Tk 会话（内部自建/自毁 Tk 根窗口）放到专用线程执行。"""
    global _host
    if _host is None:
        with _lock:
            if _host is None:
                _host = _TkHost()
    return _host.run(fn, *args, **kwargs)


def shutdown_tk(timeout: float = 3.0) -> None:
    """在进程退出前于 Tk 线程内销毁 Tcl/Tk 解释器。"""
    global _host
    h = _host
    if h is not None:
        h.shutdown(timeout)


atexit.register(shutdown_tk)
