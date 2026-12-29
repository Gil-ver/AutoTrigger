# -*- coding: utf-8 -*-
"""Windows 窗口工具：查找窗口、客户区坐标、激活窗口"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from typing import Optional, Tuple

import win32gui
import win32con
import win32process
import win32api


def _enum_windows():
    result = []

    def cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        if not title:
            return
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
        except Exception:
            pid = 0
        result.append((hwnd, title, pid))

    win32gui.EnumWindows(cb, None)
    return result


def _process_name(pid: int) -> str:
    try:
        import psutil
        return psutil.Process(pid).name().lower()
    except Exception:
        return ""


# 桌面/任务栏等外壳窗口的类名：这些永远不能当作"目标游戏窗口"绑定
# （曾把项目绑成 "Program Manager"（Progman），回放区域取到桌面矩形 → 坐标整体错位）
_SHELL_CLASSES = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                  "SysListView32", "SysShadow", "Button"}


def is_shell_window(hwnd: int) -> bool:
    """是否是桌面/任务栏外壳窗口（Progman/WorkerW 等），不能作为目标窗口。"""
    if not hwnd:
        return True
    try:
        if hwnd == win32gui.GetShellWindow():
            return True
    except Exception:
        pass
    try:
        return win32gui.GetClassName(hwnd) in _SHELL_CLASSES
    except Exception:
        return False


def find_window(title_contains: str = "", process_name: str = "") -> Optional[int]:
    """按标题包含匹配（+可选进程名）查找窗口句柄。找不到返回 None。

    ★跳过桌面/任务栏等外壳窗口：否则 "Program Manager" 之类的桌面标题会被
      当成目标窗口绑定，回放区域取到桌面矩形导致坐标错位。
    """
    title_contains = (title_contains or "").lower().strip()
    process_name = (process_name or "").lower().strip()
    for hwnd, title, pid in _enum_windows():
        if is_shell_window(hwnd):
            continue
        if title_contains and title_contains not in title.lower():
            continue
        if process_name:
            pn = _process_name(pid)
            if pn and process_name not in pn:
                continue
        return hwnd
    return None


def get_client_rect_on_screen(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
    """返回客户区在屏幕上的 (left, top, width, height)。"""
    try:
        l, t, r, b = win32gui.GetClientRect(hwnd)
        left, top = win32gui.ClientToScreen(hwnd, (l, t))
        right, bottom = win32gui.ClientToScreen(hwnd, (r, b))
        return left, top, right - left, bottom - top
    except Exception:
        return None


def get_foreground_window() -> int:
    return win32gui.GetForegroundWindow()


def get_window_title(hwnd: int) -> str:
    try:
        return win32gui.GetWindowText(hwnd)
    except Exception:
        return ""


def focus_window(hwnd: int) -> bool:
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return True
    except Exception:
        return False


def screen_size() -> Tuple[int, int]:
    w = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
    h = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
    return w, h


# 点击截图基准：3840 宽屏幕下截 300×300（半边 150）；其它分辨率按屏幕物理宽等比。
# ★录制(recorder)与拾取(picker)必须共用这一套，否则不同分辨率下截取的“视野”不一致。
SHOT_REF_WIDTH = 3840
SHOT_REF_SIZE = 300


def click_shot_half() -> int:
    """点击截图（录制/拾取共用）的半边长，至少 1：300 × 屏宽 / 3840 / 2。"""
    try:
        sw = screen_size()[0]
        return max(1, int(round(SHOT_REF_SIZE * sw / SHOT_REF_WIDTH / 2.0)))
    except Exception:
        return SHOT_REF_SIZE // 2


def primary_monitor_rect() -> Tuple[int, int, int, int]:
    """返回主显示器在虚拟屏幕中的真实矩形 (left, top, width, height)。

    与显示器编号无关——按 Windows「主显示器」（系统设置里勾选"使之成为主显示
    器"的那块）取。主屏不在虚拟屏幕原点 (0,0) 时（如副屏摆在主屏左侧），
    left/top 可能为负，不能再写死 (0,0)。用 ctypes 直接调 MonitorFromPoint +
    GetMonitorInfoW（本环境 pywin32 未暴露这两个函数）。
    """
    import ctypes
    from ctypes import wintypes

    MONITOR_DEFAULTTOPRIMARY = 0x00000001

    class MONITORINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", wintypes.DWORD),
        ]

    # ★独立实例：与此处同名的 MonitorFromPoint/GetMonitorInfoW 若用共享的
    #   ctypes.windll.user32 设 argtypes，会污染其它库（虽与 pynput 不冲突，仍保持一致的写法）
    user32 = ctypes.WinDLL("user32")
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]

    hmon = user32.MonitorFromPoint(wintypes.POINT(0, 0), MONITOR_DEFAULTTOPRIMARY)
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
        r = info.rcMonitor
        return r.left, r.top, r.right - r.left, r.bottom - r.top
    # 兜底：退回 SM_CXSCREEN + 原点（理论上走不到）
    return 0, 0, *screen_size()


# ------------------------------------------------------------------
# 虚拟桌面：判断窗口是否在当前桌面
#   ★激活「别的虚拟桌面上的窗口」会让 Windows 切到那个桌面。自动聚焦前先判断，
#     不在当前桌面就不聚焦，避免“一启动功能就莫名跳到下一个桌面”。
# ------------------------------------------------------------------
class _GUID(ctypes.Structure):
    _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]


def _guid(text: str) -> "_GUID":
    import uuid
    u = uuid.UUID(text)
    g = _GUID()
    g.Data1 = u.time_low
    g.Data2 = u.time_mid
    g.Data3 = u.time_hi_version
    for i, b in enumerate(u.bytes[8:]):
        g.Data4[i] = b
    return g


_CLSID_VDM = _guid("AA509086-5CA9-4C25-8F95-589D3C07B48A")
_IID_IVDM = _guid("A5CD92FF-29BE-454C-8D04-D82879FB3F1B")
_vdm_ptr = None
_vdm_failed = False


def _get_vdm():
    global _vdm_ptr, _vdm_failed
    if _vdm_ptr is not None or _vdm_failed:
        return _vdm_ptr
    try:
        ole32 = ctypes.WinDLL("ole32")
        try:
            ole32.CoInitialize(None)
        except Exception:
            pass
        ole32.CoCreateInstance.restype = ctypes.c_long
        ole32.CoCreateInstance.argtypes = [
            ctypes.POINTER(_GUID), ctypes.c_void_p, wintypes.DWORD,
            ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)]
        p = ctypes.c_void_p()
        hr = ole32.CoCreateInstance(ctypes.byref(_CLSID_VDM), None, 1,
                                    ctypes.byref(_IID_IVDM), ctypes.byref(p))
        if hr != 0 or not p.value:
            _vdm_failed = True
            return None
        _vdm_ptr = p
    except Exception:
        _vdm_failed = True
        return None
    return _vdm_ptr


def is_window_on_current_desktop(hwnd: int):
    """窗口是否在当前虚拟桌面：True / False；系统不支持或取不到时返回 None。"""
    if not hwnd:
        return None
    p = _get_vdm()
    if p is None:
        return None
    try:
        vtbl = ctypes.cast(p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        proto = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p,
                                   wintypes.HWND, ctypes.POINTER(ctypes.c_int))
        fn = proto(vtbl[3])   # IUnknown 0/1/2 → IsWindowOnCurrentVirtualDesktop=3
        out = ctypes.c_int(0)
        hr = fn(p, hwnd, ctypes.byref(out))
        if hr != 0:
            return None
        return bool(out.value)
    except Exception:
        return None


# ------------------------------------------------------------------
# 键盘注入：SendInput（整组键一次提交 + 扩展键标志，比 keybd_event 更稳）
#   ★旧实现用 keybd_event + 多次 sleep 发 Win+Ctrl+方向键时，个别系统会把
#     虚拟桌面快捷键处理两遍（一下跳两个桌面）。这里改成一次提交按下组/抬起组，
#     并给方向键补 KEYEVENTF_EXTENDEDKEY。
# ------------------------------------------------------------------
_INPUT_KEYBOARD = 1
_KEYEVENTF_EXTENDEDKEY = 0x0001
_KEYEVENTF_KEYUP = 0x0002
_ULONG_PTR = ctypes.c_size_t

# 需要“扩展键”标志的键（方向键 / 编辑键区）
_EXTENDED_VKS = {33, 34, 35, 36, 37, 38, 39, 40, 45, 46}


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG),
                ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", _ULONG_PTR)]


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", _ULONG_PTR)]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD),
                ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT), ("hi", _HARDWAREINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


_u32 = ctypes.WinDLL("user32")
_u32.SendInput.restype = wintypes.UINT
_u32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(_INPUT), ctypes.c_int]
_u32.MapVirtualKeyW.restype = wintypes.UINT
_u32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]


def _mk_key_input(vk: int, up: bool) -> "_INPUT":
    inp = _INPUT()
    inp.type = _INPUT_KEYBOARD
    inp.u.ki.wVk = vk & 0xFFFF
    inp.u.ki.wScan = _u32.MapVirtualKeyW(vk, 0) & 0xFF
    flags = _KEYEVENTF_EXTENDEDKEY if vk in _EXTENDED_VKS else 0
    if up:
        flags |= _KEYEVENTF_KEYUP
    inp.u.ki.dwFlags = flags
    inp.u.ki.time = 0
    inp.u.ki.dwExtraInfo = 0
    return inp


def _send_inputs(items):
    if not items:
        return
    arr = (_INPUT * len(items))(*items)
    _u32.SendInput(len(items), arr, ctypes.sizeof(_INPUT))


def send_key_chord(mods, vk: int, hold_ms: int):
    """发送组合键：修饰键按下 → 主键按下 → 保持 hold_ms → 主键抬起 → 修饰键逆序抬起。

    按下组 / 抬起组各用一次 SendInput 提交；方向键等补扩展键标志。
    """
    import time
    vk = int(vk)
    if not vk:
        return
    mods = [int(m) for m in (mods or []) if m]
    downs = [_mk_key_input(m, False) for m in mods] + [_mk_key_input(vk, False)]
    ups = [_mk_key_input(vk, True)] + [_mk_key_input(m, True) for m in reversed(mods)]
    _send_inputs(downs)
    try:
        time.sleep(max(1, int(hold_ms)) / 1000.0)
    finally:
        _send_inputs(ups)
