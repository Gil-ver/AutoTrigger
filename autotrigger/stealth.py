# -*- coding: utf-8 -*-
"""摸鱼模式：全屏半透明纯黑遮罩，置顶覆盖所有显示器，鼠标/键盘穿透不抢焦点。
- 变暗 / - 变亮 / Esc 停止摸鱼；退出时通过回调把不透明度交回保存（记忆）。

阻塞式 API（在专用 Tk 线程中运行）：
  run_stealth(alpha, on_change) -> None

★按键检测：摸鱼会话期间在【Tk 线程】装一个手写的极简 WH_KEYBOARD_LL 低级
键盘钩子（ctypes，约 30 行），由真实按键消息边沿触发 ESC/+/-。
  - 不用 pynput：pynput 的 GlobalHotKeys/Listener 常驻独立钩子线程、回调抢 GIL，
    会让全系统打字卡顿，其残留钩子对象被别的线程 GC 时还会原生 0x80000003 闪退。
  - 也不能用 GetAsyncKeyState 轮询：实测个别机器在完全没按 ESC 时，ESC 的异步
    状态位会被常置（卡键/远程或按键映射软件/驱动），轮询第一次就误判 ESC，
    遮罩"闪一下就没"。低级钩子只认真实的 WM_KEYDOWN 消息，不受该状态位影响。
  - 本钩子回调只做几行整数判断、置标志即返回（不做热键解析、不碰 Tk、不抢 GIL），
    不吞键（始终 CallNextHookEx），打字零影响；钩子与 Tk mainloop 同线程，
    退出时先 UnhookWindowsHookEx 再 destroy，回调对象全程保活，无残留/跨线程 GC。
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from typing import Callable, Optional

# Win32 扩展样式
GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020   # 鼠标穿透
WS_EX_TOOLWINDOW = 0x00000080   # 不进任务栏/Alt-Tab
WS_EX_NOACTIVATE = 0x00000008   # 不抢焦点

# 低级键盘钩子
WH_KEYBOARD_LL = 13
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_SYSKEYDOWN = 0x0104
WM_SYSKEYUP = 0x0105


class _KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


# ctypes 函数签名（64 位下 LRESULT/LPARAM 必须显式声明，否则指针被截断）
# ★独立实例（不要用共享的 ctypes.windll.user32）：在这里设 argtypes 会污染 pynput
#   对 SetWindowsHookExW / CallNextHookEx / GetModuleHandleW 的调用（同 hotkeys.py 的坑）
_user32 = ctypes.WinDLL("user32")
_kernel32 = ctypes.WinDLL("kernel32")
_user32.SetWindowsHookExW.restype = wintypes.HHOOK
_user32.SetWindowsHookExW.argtypes = (ctypes.c_int, ctypes.c_void_p,
                                      wintypes.HINSTANCE, wintypes.DWORD)
_user32.CallNextHookEx.restype = ctypes.c_ssize_t
_user32.CallNextHookEx.argtypes = (wintypes.HHOOK, ctypes.c_int,
                                   wintypes.WPARAM, wintypes.LPARAM)
_user32.UnhookWindowsHookEx.argtypes = (wintypes.HHOOK,)
_kernel32.GetModuleHandleW.restype = wintypes.HMODULE
_kernel32.GetModuleHandleW.argtypes = (wintypes.LPCWSTR,)

# 虚拟屏幕（所有显示器合并）度量
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

ALPHA_MIN, ALPHA_MAX, ALPHA_STEP = 0.30, 0.95, 0.05

SPI_GETWORKAREA = 0x0030
HWND_TOPMOST = -1


def _make_hint_window(user32, master=None):
    """左下角常驻操作提示：独立的不透明置顶小窗。

    必须独立于半透明遮罩——若画在遮罩 Canvas 上，文字会随 -alpha 一起变暗
    （0.9 不透明度下浅蓝字几乎看不见），且 z 序在遮罩表面。本窗口：
      - 不透明、永远置顶（创建于遮罩之后，z 序在遮罩之上）；
      - WS_EX_TRANSPARENT 鼠标穿透、WS_EX_NOACTIVATE 不抢焦点、WS_EX_TOOLWINDOW 不进任务栏；
      - 定位在主屏工作区左下角（自动避开 Windows 任务栏）；
      - 作为本次摸鱼 root 的 Toplevel 子窗，mainloop 退出后显式销毁。
    """
    import tkinter as tk
    import tkinter.font as tkfont
    from ctypes import wintypes
    from .picker import (OVL_ACCENT, OVL_BG, OVL_FONT_FAMILY,
                         OVL_FONT_PX, OVL_FONT_BOLD, _dpi_scale)

    # (按键, 说明)：按键列居中对齐，说明列左对齐
    hints = [("+", "变暗"),
             ("-", "变亮"),
             ("ESC", "停止摸鱼")]

    win = tk.Toplevel(master)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    s = _dpi_scale(win)

    family = OVL_FONT_FAMILY
    try:
        tkfont.Font(root=win, family=family, size=11)
    except Exception:
        family = "Segoe UI"
    font_px = max(1, int(round(OVL_FONT_PX * s)))
    f = (family, -font_px, "bold") if OVL_FONT_BOLD else (family, -font_px)

    border = max(1, int(round(s)))            # 青色外框厚度（高 DPI 加粗）
    pad_y = int(round(8 * s))                 # 上下内边距（紧凑）
    text_pad = int(round(9 * s))              # 文字距框线内缩
    meas = tkfont.Font(root=win, family=family, size=-font_px,
                       weight="bold" if OVL_FONT_BOLD else "normal")
    # 行距 1.15 倍：紧凑包裹文字（原 1.5 倍偏松）
    line_h = int(round(meas.metrics("linespace") * 1.15))
    text_h = int(round(meas.metrics("linespace")))
    key_w = max(int(round(meas.measure(k))) for k, _ in hints)     # 按键列宽
    desc_w = max(int(round(meas.measure(d))) for _, d in hints)    # 说明列宽
    col_gap = int(round(10 * s))                                   # 两列间距
    w = (border + text_pad) * 2 + key_w + col_gap + desc_w
    h = (len(hints) - 1) * line_h + text_h + pad_y * 2
    del meas   # tkfont.Font 无 destroy()，靠 __del__ 自动回收

    # 主屏工作区（已扣除任务栏）
    rc = wintypes.RECT()
    if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rc), 0):
        x = rc.left + int(round(18 * s))
        y = rc.bottom - h - int(round(12 * s))
    else:
        x, y = int(round(18 * s)), 120

    win.configure(bg=OVL_ACCENT)
    win.geometry("%dx%d+%d+%d" % (w, h, x, y))
    cv = tk.Canvas(win, width=w, height=h, highlightthickness=0, bd=0,
                   bg=OVL_ACCENT)
    cv.pack()
    # 深色底板（外圈留 border 宽的青色描边）
    cv.create_rectangle(border, border, w - border, h - border,
                        fill=OVL_BG, outline="")
    tx_key = border + text_pad + key_w // 2        # 按键列中线（"n" 水平居中）
    tx_desc = border + text_pad + key_w + col_gap  # 说明列左边缘
    for i, (key, desc) in enumerate(hints):
        ty = pad_y + i * line_h
        cv.create_text(tx_key, ty, text=key, anchor="n",
                       fill=OVL_ACCENT, font=f)
        cv.create_text(tx_desc, ty, text=desc, anchor="nw",
                       fill=OVL_ACCENT, font=f)

    win.update_idletasks()
    hwnd = user32.GetParent(win.winfo_id())
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_FRAMECHANGED)
    return win

# SetWindowPos 标志
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020


def run_stealth(alpha: float = 0.8,
                on_change: Optional[Callable[[float], None]] = None) -> None:
    """显示全屏黑色半透明遮罩并阻塞，直到按 ESC。

    按键检测用本线程的极简 WH_KEYBOARD_LL 钩子（真实按键消息边沿触发）：
    不用 pynput（独立钩子线程抢 GIL 卡顿、残留对象跨线程 GC 闪退），也不用
    GetAsyncKeyState 轮询（个别机器 ESC 异步状态位常置会导致遮罩闪一下就没）。
    """
    import tkinter as tk

    user32 = ctypes.windll.user32
    alpha = max(ALPHA_MIN, min(ALPHA_MAX, round(float(alpha), 2)))

    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    root.attributes("-alpha", alpha)
    root.configure(bg="black")
    root.geometry(f"{vw}x{vh}+{vx}+{vy}")

    root.update_idletasks()
    # overrideredirect 后真正的顶层窗口是 Tk 子帧的父窗口
    hwnd = user32.GetParent(root.winfo_id())
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    style |= WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
    # 刷新帧，让扩展样式（鼠标穿透/不激活）立即生效
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER
                        | SWP_NOACTIVATE | SWP_FRAMECHANGED)

    # 左下角常驻操作提示：独立的不透明置顶小窗（不随遮罩变暗、鼠标穿透）
    hint_win = None
    try:
        hint_win = _make_hint_window(user32)
    except Exception:
        hint_win = None

    # ---- 按键检测：本线程装极简低级键盘钩子，真实按键消息边沿触发 ----
    VK_ESCAPE = 0x1B
    PLUS_VKS = (107, 0xBB)    # 小键盘 + / 主键区 =/+
    MINUS_VKS = (109, 0xBD)   # 小键盘 - / 主键区 -/_

    # 钩子回调只写这几个纯 Python 标志，绝不碰 Tk；Tk 操作只在 after 定时器里做
    flags = {"esc": False, "plus": False, "minus": False}
    held = {"esc": False, "plus": False, "minus": False}
    hook_ref = [None]        # 保活 CFUNCTYPE，防止 GC 后回调崩溃
    hook_handle = [None]

    def low_level_proc(n_code, w_param, l_param):
        # n_code >= 0 时处理；按下边沿触发（自动重复不连发），抬起复位
        if n_code >= 0:
            kb = ctypes.cast(l_param, ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
            vk = kb.vkCode
            if w_param in (WM_KEYDOWN, WM_SYSKEYDOWN):
                if vk == VK_ESCAPE:
                    if not held["esc"]:
                        flags["esc"] = True
                    held["esc"] = True
                elif vk in PLUS_VKS:
                    if not held["plus"]:
                        flags["plus"] = True
                    held["plus"] = True
                elif vk in MINUS_VKS:
                    if not held["minus"]:
                        flags["minus"] = True
                    held["minus"] = True
            elif w_param in (WM_KEYUP, WM_SYSKEYUP):
                if vk == VK_ESCAPE:
                    held["esc"] = False
                elif vk in PLUS_VKS:
                    held["plus"] = False
                elif vk in MINUS_VKS:
                    held["minus"] = False
        # 始终放行：不吞键，打字照常穿透给前台程序
        return _user32.CallNextHookEx(hook_ref[0], n_code, w_param, l_param)

    hook_ref[0] = ctypes.CFUNCTYPE(
        ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
    )(low_level_proc)
    hinst = _kernel32.GetModuleHandleW(None)
    hook_handle[0] = _user32.SetWindowsHookExW(
        WH_KEYBOARD_LL, hook_ref[0], hinst, 0)

    state = {"alpha": alpha, "quit": False}

    def pump():
        if flags["esc"]:
            state["quit"] = True
        if flags["plus"]:
            state["alpha"] = min(ALPHA_MAX, round(state["alpha"] + ALPHA_STEP, 2))
        if flags["minus"]:
            state["alpha"] = max(ALPHA_MIN, round(state["alpha"] - ALPHA_STEP, 2))
        flags["esc"] = flags["plus"] = flags["minus"] = False

        if state["quit"]:
            root.destroy()
            return
        try:
            root.attributes("-alpha", state["alpha"])
        except Exception:
            return
        root.after(50, pump)

    root.after(50, pump)
    root.mainloop()

    # 退出：先在本 Tk 线程卸载钩子，再断开回调引用（避免残留/跨线程 GC）
    if hook_handle[0]:
        try:
            _user32.UnhookWindowsHookEx(hook_handle[0])
        except Exception:
            pass
        hook_handle[0] = None
    hook_ref[0] = None

    # mainloop 已退出：在本 Tk 线程显式销毁提示窗并断开闭包引用，
    # 避免 Toplevel 残留到下次会话、靠跨线程 GC 回收引发原生崩溃。
    if hint_win is not None:
        try:
            hint_win.destroy()
        except Exception:
            pass
    hint_win = None
    pump = None

    if on_change:
        try:
            on_change(state["alpha"])
        except Exception:
            pass
