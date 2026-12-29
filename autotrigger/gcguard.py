# -*- coding: utf-8 -*-
"""GC / COM 线程亲和保护（修复 pythonnet3 下后台线程 GC 触发的 0x80000003 闪退）。

根因：pywebview 的 JS->Python 调用在桥接工作线程执行；pythonnet 3.1.0 下，.NET COM
对象(RCW，WebView2/WinForms 包装)的终结器必须在 UI(STA) 线程清理，而 Python 自动 GC
可能在任意后台线程触发，回收这些对象时 CLR 直接致命错误 0x80000003（crash.log 可见
"Garbage-collecting" + webview/util.py _call）。try/except 拦不住原生 abort。

策略：
- 进程早期 disable 自动循环 GC（引用计数仍即时回收绝大多数对象，不会内存泄漏），
  并用 gc.freeze() 把启动期产生的常驻对象移出回收集合，进一步减小后续 GC 工作量。
- 在 WinForms UI(STA) 线程装一个 System.Windows.Forms.Timer，周期性 gc.collect(2)，
  保证所有 COM RCW 终结都在正确的 UI 线程发生。
- 后台线程（如 Tk 宿主会话结束）可调用 request_ui_gc() 向 UI 线程追加一次异步 GC。
- 非 WinForms 后端回退为普通自动 GC，不影响源码/其它平台运行。
"""
from __future__ import annotations

import gc
import threading

_installed = False
_lock = threading.Lock()

# Tk 会话（拾取/录制/截图/摸鱼）期间暂停 UI 线程的代际 GC。
# crash.log 实锤的 0x80000003 发生在「Tk 会话结束」之后 UI 定时器的
# gc.collect(2) 里——此时 Tk win32 对象可能仍在跨线程终结。会话期间挂起
# UI GC（Tk 对象由 Tk 线程自己的第 0 代回收负责），会话结束后再延后几秒，
# 避开这个危险窗口。时间戳由任意线程写、UI 线程读，GIL 保证赋值原子。
_suspend_until: float = 0.0
_suspend_depth: int = 0   # >0 表示正处于 Tk 会话中，UI GC 必须全程跳过


def suspend() -> None:
    """进入 Tk 会话：整个会话期间挂起 UI 周期 GC（可嵌套，按深度计数）。"""
    global _suspend_depth
    _suspend_depth += 1


def resume() -> None:
    """离开 Tk 会话：深度归零后才允许 UI GC（配合 resume_ui_gc 再静默几秒）。"""
    global _suspend_depth
    if _suspend_depth > 0:
        _suspend_depth -= 1


def suspend_ui_gc(seconds: float = 0.0) -> None:
    """挂起 UI 线程周期 GC，直到「现在 + seconds」。可在任意线程调用。"""
    global _suspend_until
    try:
        import time as _time
        until = _time.monotonic() + float(seconds)
        if until > _suspend_until:
            _suspend_until = until
    except Exception:
        pass


def resume_ui_gc(quiet_seconds: float = 3.0) -> None:
    """Tk 会话结束后调用：再静默 quiet_seconds 才恢复 UI GC（避开终结窗口）。"""
    suspend_ui_gc(quiet_seconds)


def arm_early() -> None:
    """进程最早期调用：关闭自动 GC 并冻结常驻对象（在导入 webview/clr 之后即可）。"""
    try:
        gc.disable()
        try:
            gc.freeze()
        except Exception:
            pass
    except Exception:
        pass


def _collect_on_ui() -> None:
    try:
        gc.collect(2)
    except Exception:
        pass


def _setup_timer_on_ui(interval_ms: int) -> None:
    """必须在 WinForms UI(STA) 线程调用：创建并启动周期 GC 定时器。"""
    global _installed
    try:
        import clr
        clr.AddReference("System.Windows.Forms")
        import System.Windows.Forms as WinForms
        from System import EventHandler

        timer = WinForms.Timer()
        timer.Interval = int(interval_ms)

        def on_tick(sender, event):
            # Tk 会话期间及结束后的静默窗口内跳过代际 GC，避免跨线程终结 Tk
            # win32 对象触发原生 0x80000003（引用计数仍即时回收，不泄漏）。
            try:
                import time as _time
                if _suspend_depth > 0 or _time.monotonic() < _suspend_until:
                    return
            except Exception:
                pass
            _collect_on_ui()

        timer.Tick += EventHandler(on_tick)
        timer.Start()
        globals()["_ui_timer"] = timer   # 保活，避免被回收
        _installed = True
        _collect_on_ui()                 # 立刻清一次启动阶段积压
    except Exception:
        pass


def install_ui_gc(interval_ms: int = 5000) -> bool:
    """安排在 WinForms UI 线程安装周期 GC 定时器（可在 webview.start() 前任意线程调用）。

    pywebview 的 UI 线程是 start() 内部另起的线程，主 Form 稍后才创建，故起一个守护
    线程等 BrowserView.instances['master'] 出现，再 BeginInvoke 到 UI 线程安装定时器。
    返回 True 表示已安排（不代表此刻已装好）；非 WinForms 后端返回 False。
    """
    global _installed
    with _lock:
        if _installed:
            return True
        try:
            import clr  # noqa: F401  确认 pythonnet 可用
            from System import Action
            from webview.platforms.winforms import BrowserView
        except Exception:
            return False

    def watcher():
        form = None
        for _ in range(300):                 # 最多等 ~60s
            try:
                form = BrowserView.instances.get("master")
            except Exception:
                form = None
            if form is not None:
                break
            threading.Event().wait(0.2)
        if form is None:
            return
        try:
            form.BeginInvoke(Action(lambda: _setup_timer_on_ui(interval_ms)))
        except Exception:
            pass

    threading.Thread(target=watcher, name="AutoTrigger-GCGuard", daemon=True).start()
    return True


def _master_form():
    try:
        from webview.platforms.winforms import BrowserView
        return BrowserView.instances.get("master")
    except Exception:
        return None


def request_ui_gc() -> None:
    """供后台线程调用：把一次 gc.collect 异步投递到 UI(STA) 线程执行（fire-and-forget）。

    仅做纯 Python GC，不调用 evaluate_js，不会阻塞 UI、也不会重入 WebView2。
    """
    try:
        form = _master_form()
        if form is None:
            return
        from System import Action

        def run():
            _collect_on_ui()

        form.BeginInvoke(Action(run))
    except Exception:
        pass
