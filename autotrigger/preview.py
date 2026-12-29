# -*- coding: utf-8 -*-
"""鼠标节点位置预览：最小化主窗后，在目标屏幕位置显示「红点 + 狙击准心」。

阻塞式 API（在专用 Tk 线程中运行）：
  preview_at(sx, sy) -> None

★为什么用低级鼠标钩子：-transparentcolor 色键透明区域在 Windows 上天然鼠标
穿透，用户点透明处时点击直接落到下层窗口，Tk 窗口收不到 <Button> 事件，
mainloop 永不退出。改为装 WH_MOUSE_LL 全局钩子，任意一次鼠标按下即结束
（与摸鱼 stealth 的 WH_KEYBOARD_LL 同款做法）；另支持 Esc 结束与超时兜底。
准心固定 60px，不随分辨率缩放。
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes

# 虚拟屏幕（所有显示器合并）度量
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79

# 色键：背景品红在 -transparentcolor 下完全透明
KEY_COLOR = "magenta"
CROSS_SIZE = 60          # 狙击准心外接尺寸 px
DOT_R = 5                # 中心红点半径 px
RING_MARGIN = 6          # 圆环相对准心外接框的内缩 px
GAP = 10                 # 十字线相对圆环留出的缺口 px
LINE_W = 3               # 十字线 / 圆环粗细（加粗保证可见）

# 低级鼠标钩子
WH_MOUSE_LL = 14
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONDOWN = 0x0204
WM_MBUTTONDOWN = 0x0207

# ctypes 签名（64 位下 LRESULT/LPARAM 必须显式声明）
# ★独立实例（不要用共享的 ctypes.windll.user32）：在这里设 argtypes 会污染 pynput 对
#   SetWindowsHookExW / CallNextHookEx / GetModuleHandleW 的调用（同 hotkeys.py 的坑）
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


class _MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", wintypes.POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


def preview_at(sx: int, sy: int) -> None:
    """在屏幕绝对像素 (sx, sy) 处显示红点准心，阻塞到任意鼠标点击 / Esc / 超时。"""
    import tkinter as tk

    user32 = ctypes.windll.user32
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)

    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    try:
        root.attributes("-transparentcolor", KEY_COLOR)
    except Exception:
        pass
    root.configure(bg=KEY_COLOR)
    root.geometry(f"{vw}x{vh}+{vx}+{vy}")

    cv = tk.Canvas(root, width=vw, height=vh, highlightthickness=0,
                   bg=KEY_COLOR, bd=0)
    cv.pack(fill="both", expand=True)

    # Canvas 坐标相对窗口：窗口左上角在 (vx,vy)，必须减去虚拟屏幕偏移，
    # 否则在多屏（vx/vy 非 0）时图标会画错显示器。
    x, y = int(sx) - vx, int(sy) - vy
    half = CROSS_SIZE // 2
    red = "#ff2a2a"

    # 1) 定位图标（用户提供的 SVG 栅格化 PNG），固定 60×60
    import os as _os
    from . import app_paths as _ap
    icon_png = _os.path.join(_ap.web_dir(), "locate.png")
    try:
        ic = tk.PhotoImage(file=icon_png)
        # 源图 120px，subsample 2 → 60px
        ic = ic.subsample(2)
        cv.create_image(x, y, image=ic)
        cv._ic = ic   # 保活，防止被 GC
    except Exception:
        # 兜底：画一个红圈
        cv.create_oval(x - half, y - half, x + half, y + half,
                       outline=red, width=LINE_W)
    # 2) 中心红色实心圆点
    cv.create_oval(x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R,
                   fill=red, outline="")

    root.update_idletasks()

    # ---- 结束标志：鼠标钩子 / Esc / 超时 任一触发 ----
    state = {"quit": False}
    hook_ref = [None]
    hook_handle = [None]

    def low_level_proc(n_code, w_param, l_param):
        if n_code >= 0 and w_param in (WM_LBUTTONDOWN, WM_RBUTTONDOWN,
                                       WM_MBUTTONDOWN):
            state["quit"] = True
        return _user32.CallNextHookEx(hook_ref[0], n_code, w_param, l_param)

    hook_ref[0] = ctypes.CFUNCTYPE(
        ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
    )(low_level_proc)
    hinst = _kernel32.GetModuleHandleW(None)
    hook_handle[0] = _user32.SetWindowsHookExW(
        WH_MOUSE_LL, hook_ref[0], hinst, 0)

    def on_esc(e=None):
        state["quit"] = True

    root.bind("<Escape>", on_esc)

    # 超时兜底（30 秒），避免钩子异常时永久卡住
    deadline_ticks = 30 * 20

    def pump():
        nonlocal deadline_ticks
        if state["quit"]:
            root.destroy()
            return
        deadline_ticks -= 1
        if deadline_ticks <= 0:
            root.destroy()
            return
        root.after(50, pump)

    root.after(50, pump)
    root.mainloop()

    # 退出：先在本线程卸载鼠标钩子，再断开回调引用
    if hook_handle[0]:
        try:
            _user32.UnhookWindowsHookEx(hook_handle[0])
        except Exception:
            pass
        hook_handle[0] = None
    hook_ref[0] = None
