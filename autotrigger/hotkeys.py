# -*- coding: utf-8 -*-
"""全局热键服务：专用线程 + 手写隐藏消息窗口 + Win32 RegisterHotKey（纯 ctypes）。

★为什么不用 pywebview / WinForms 那一套（历史事故，勿再回头）：
  旧实现（web_app.py 的 _register_f9_on_ui）写的是
      user32.RegisterHotKey(IntPtr.Zero, ...)  +  Application.AddMessageFilter
  但 ctypes 无法把 pythonnet 的 System.IntPtr 转成 C 参数，那一行调用会直接抛
      ArgumentError: Don't know how to convert parameter 1
  异常又被外层 `except Exception: pass` 吞掉 → RegisterHotKey 从未真正执行、
  消息过滤器从未挂上、界面也没有任何提示（用户报「按 F9 完全没反应」）。
  实测复现：IntPtr.Zero 必抛该异常，传普通 0 则返回 1（成功）。

  本模块彻底绕开 .NET：纯 ctypes 注册一个"仅消息窗口"（HWND_MESSAGE），
  WM_HOTKEY 由系统投递到本模块自己的线程消息队列，与 pywebview / WebView2 /
  Application 消息泵 / IMessageFilter 全无关系。

★线程安全（硬约束 A-4）：
  回调在【热键线程】里执行，只允许做纯 Python 动作（置 threading.Event、
  queue.put_nowait、改 bool）。绝不可触碰 Tk / .NET / WebView，
  否则会重演 CLR 0x80000003 原生崩溃。回调内的异常一律吞掉，
  否则会打断消息循环导致热键"用一会儿就失灵"。

用法：
    svc = HotkeyService()
    info = svc.start([(hotkey_id, vk, callback), ...])   # 阻塞到注册有结果
    #   info = {"ok": bool, "failed": {vk: errcode}, "hwnd": int, "error": str}
    svc.stop()
"""
from __future__ import annotations

import ctypes
import threading
from ctypes import wintypes
from typing import Callable, Dict, List, Optional, Tuple

user32 = ctypes.WinDLL("user32")        # ★不要用 ctypes.windll.user32：那是【进程内共享】
kernel32 = ctypes.WinDLL("kernel32")    #   的同一实例，在这里设 argtypes 会污染其它库
                                        #   （pynput）对同名函数的调用——实测后果：pynput 的
                                        #   GetMessageW.argtypes 被换成本模块的 MSG 类型，
                                        #   其监听线程一调用就参数不匹配而静默死掉，
                                        #   表现为「录制时 F10/ESC 完全没反应」。
                                        #   WinDLL(...) 每次都是独立实例，各设各的互不影响。

# ---------------- Win32 常量 ----------------
WM_HOTKEY = 0x0312
WM_DESTROY = 0x0002
WM_QUIT = 0x0012
MOD_NOREPEAT = 0x4000          # 长按不重复触发（Vista+）
HWND_MESSAGE = -3              # 仅消息窗口（不可见、不进任务栏）
ERROR_CLASS_ALREADY_EXISTS = 1410
ERROR_HOTKEY_ALREADY_REGISTERED = 1409

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, ctypes.c_uint,
                             wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("style", ctypes.c_uint),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", ctypes.c_uint),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", wintypes.POINT),
    ]


def _declare():
    """显式声明 64 位安全的原型与 restype（不声明会按 c_int 处理指针）。"""
    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int,
                                      ctypes.c_uint, ctypes.c_uint]
    user32.RegisterHotKey.restype = wintypes.BOOL
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.UnregisterHotKey.restype = wintypes.BOOL
    user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    user32.RegisterClassExW.restype = ctypes.c_ushort
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.DestroyWindow.restype = wintypes.BOOL
    user32.DefWindowProcW.argtypes = [wintypes.HWND, ctypes.c_uint,
                                      wintypes.WPARAM, wintypes.LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND,
                                   ctypes.c_uint, ctypes.c_uint]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
    user32.TranslateMessage.restype = wintypes.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
    user32.DispatchMessageW.restype = LRESULT
    user32.PostThreadMessageW.argtypes = [wintypes.DWORD, ctypes.c_uint,
                                          wintypes.WPARAM, wintypes.LPARAM]
    user32.PostThreadMessageW.restype = wintypes.BOOL
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.PostQuitMessage.restype = None
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
    kernel32.GetLastError.restype = wintypes.DWORD


_declare()



_CLASS_NAME = "AutoTriggerHotkeyWnd"
_class_atom = 0
_class_lock = threading.Lock()
_proc_ref = None          # ★模块级保活 WNDPROC：窗口类里存的是这个函数指针，
                          #   一旦被 GC 回收，消息到达就会跳进已释放内存而崩溃
_active: Optional["HotkeyService"] = None


def _wndproc(hwnd, msg, wparam, lparam):
    """窗口过程（模块级单例，永续保活）。只处理 WM_HOTKEY / WM_DESTROY。"""
    try:
        if msg == WM_HOTKEY:
            svc = _active
            if svc is not None:
                svc._dispatch(int(wparam))
            return 0
        if msg == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
    except Exception:
        # 回调内的任何异常都必须吞掉，否则消息循环会被打断
        return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def _ensure_class() -> bool:
    """注册窗口类（幂等；类已存在也算成功）。"""
    global _class_atom, _proc_ref
    with _class_lock:
        if _class_atom:
            return True
        if _proc_ref is None:
            _proc_ref = WNDPROC(_wndproc)          # 保活
        hinst = kernel32.GetModuleHandleW(None)
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.style = 0
        wc.lpfnWndProc = _proc_ref
        wc.cbClsExtra = 0
        wc.cbWndExtra = 0
        wc.hInstance = hinst
        wc.hIcon = None
        wc.hCursor = None
        wc.hbrBackground = None
        wc.lpszMenuName = None
        wc.lpszClassName = _CLASS_NAME
        wc.hIconSm = None
        atom = user32.RegisterClassExW(ctypes.byref(wc))
        if atom:
            _class_atom = int(atom)
            return True
        if kernel32.GetLastError() == ERROR_CLASS_ALREADY_EXISTS:
            _class_atom = 1
            return True
        return False


class HotkeyService:
    """F9/F10 之类的全局热键服务（重复 start 会先停旧的）。"""

    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._tid = 0
        self._hwnd = None
        self._ready = threading.Event()
        self._result: Dict[str, object] = {}
        self._bindings: Dict[int, Tuple[int, Callable[[], None]]] = {}
        self._running = False

    def start(self, bindings, timeout: float = 3.0) -> Dict[str, object]:
        """启动线程并注册热键。bindings = [(hotkey_id, vk, callback), ...]

        返回 {"ok": bool, "failed": {vk: 错误码}, "hwnd": int, "error": 文本}
        1409 = ERROR_HOTKEY_ALREADY_REGISTERED（该组合键已被别的程序占用）。
        """
        global _active
        self.stop()
        with _class_lock:
            self._bindings = {int(hid): (int(vk), cb)
                              for hid, vk, cb in bindings}
        self._ready = threading.Event()
        self._result = {"ok": False, "failed": {}, "hwnd": 0, "error": ""}
        _active = self
        t = threading.Thread(target=self._thread_main,
                             name="AutoTrigger-HotKey", daemon=True)
        self._thread = t
        t.start()
        if not self._ready.wait(timeout):
            return {"ok": False, "failed": {}, "hwnd": 0,
                    "error": "热键线程启动超时"}
        return dict(self._result)

    def stop(self, timeout: float = 1.5):
        """让热键线程退出（顺带注销全部热键）。

        ★若在热键线程自己的回调里被调用（F10 停止 → stop_run → 这里），
          只投递 WM_QUIT、不 join 自己（join 当前线程会抛 RuntimeError）。
        """
        t = self._thread
        tid = self._tid
        self._thread = None
        self._tid = 0
        self._hwnd = None
        self._running = False
        if t is None or not t.is_alive():
            return
        try:
            if tid:
                user32.PostThreadMessageW(tid, WM_QUIT, 0, 0)
        except Exception:
            pass
        if threading.current_thread() is not t:
            try:
                t.join(timeout=timeout)
            except Exception:
                pass

    @property
    def running(self) -> bool:
        return self._running

    # ---------------- 线程内部 ----------------

    def _dispatch(self, hotkey_id: int):
        """在热键线程里执行回调；异常必须吞掉，否则会打断消息循环。"""
        item = self._bindings.get(hotkey_id)
        if item is None:
            return
        cb = item[1]
        try:
            cb()
        except Exception:
            pass

    def _thread_main(self):
        try:
            self._tid = int(kernel32.GetCurrentThreadId())
            if not _ensure_class():
                self._result["error"] = (
                    f"RegisterClassExW 失败 err={int(kernel32.GetLastError())}")
                self._ready.set()
                return
            hinst = kernel32.GetModuleHandleW(None)
            hwnd = user32.CreateWindowExW(
                0, _CLASS_NAME, "AutoTriggerHotkey", 0,
                0, 0, 0, 0,
                ctypes.c_void_p(HWND_MESSAGE), None, hinst, None)
            if not hwnd:
                self._result["error"] = (
                    f"CreateWindowExW 失败 err={int(kernel32.GetLastError())}")
                self._ready.set()
                return
            self._hwnd = hwnd

            failed: Dict[int, int] = {}
            for hid, (vk, _cb) in self._bindings.items():
                if not user32.RegisterHotKey(hwnd, hid, MOD_NOREPEAT, vk):
                    failed[vk] = int(kernel32.GetLastError())
            self._result["failed"] = failed
            self._result["ok"] = not failed
            self._result["hwnd"] = int(hwnd) if hwnd else 0
            self._running = True
            self._ready.set()

            # 消息循环：WM_HOTKEY 由系统投递到本线程队列
            msg = MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    self._dispatch(int(msg.wParam))
                    continue
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        except Exception as e:
            try:
                self._result["error"] = repr(e)
                self._ready.set()
            except Exception:
                pass
        finally:
            self._running = False
            hwnd = self._hwnd
            if hwnd:
                for hid in list(self._bindings.keys()):
                    try:
                        user32.UnregisterHotKey(hwnd, hid)
                    except Exception:
                        pass
                try:
                    user32.DestroyWindow(hwnd)
                except Exception:
                    pass
            self._hwnd = None
