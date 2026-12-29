# -*- coding: utf-8 -*-
"""区域截图框选（QQ/微信式）：抓整屏后弹出独立全屏 Tk 窗口显示冻结画面，
鼠标拖拽画框 / 移动 / 四角调整，Enter 确认、Esc 取消。

阻塞式 API（在后台线程调用，pywebview 桥接负责隐藏/恢复主窗）：
  select_region() -> (x, y, w, h) | None   # 屏幕像素坐标的选区

※键盘（Esc 取消 / Enter 确认）走「抢焦点 + pynput 全局监听」双保险，不依赖覆盖层
  是否被系统激活 —— overrideredirect 顶窗不会自动拿到焦点，不抢就按不了键。
"""
from __future__ import annotations

import io
import base64
from typing import Optional, Tuple

from PIL import ImageGrab, ImageTk


def _force_foreground(root, canvas) -> None:
    """把全屏框选窗激活为前台窗口。

    ★为什么需要：键盘事件只发给「前台窗口」，鼠标事件却按光标下窗口投递 ——
    overrideredirect 全屏顶窗不会自动被系统激活（调用前主窗刚被 hide() 掉，
    本进程已不是前台进程），于是未点击覆盖层前按 Esc 完全无效、Enter 也无效；
    点一下"就好了"正是点击顺手把窗口激活了。
    ★写法沿用 stealth.py：overrideredirect 后真正的顶层句柄是
    GetParent(root.winfo_id())，不是 winfo_id()。
    """
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(root.winfo_id()) or root.winfo_id()
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)
    except Exception:
        pass
    try:
        root.focus_force()    # Tk 层兜底：焦点落到窗口
        canvas.focus_set()    # 画布持焦点，按键沿 bindtag 冒泡到 root 的绑定
    except Exception:
        pass


def select_region() -> Optional[Tuple[int, int, int, int]]:
    """抓主显示器整屏 → 全屏 Tk 框选 → 返回选区像素矩形 (x,y,w,h)；取消返回 None。

    Tk 全屏窗口只覆盖主显示器，故抓屏也只抓主屏，保证坐标一致。

    提示文字分两处显示：
      · 操作提示 + 按键提示 —— 屏幕【顶部居中】，视觉与拾取/录制的 _Overlay 浮条
        完全一致（深色底 + 青边 + Microsoft YaHei UI 13px bold + y=24×DPI 缩放），
        故直接复用 picker 的 OVL_* 常量与 _dpi_scale()：三处要改就一起改，不会走样。
      · 像素尺寸（如 1280 × 720）—— 仍在【框下方 8px】，但水平方向**居中于框**
        （下方放不下时改到框上方，居中于框不变）；纯文字 + 深色 1px 描边，
        不带矩形底盘/边框（文字不被任何方框"框住"）。
    """
    img = ImageGrab.grab()
    sw, sh = img.width, img.height

    import tkinter as tk
    import tkinter.font as tkfont

    from .picker import (OVL_ACCENT, OVL_BG, OVL_FONT_BOLD, OVL_FONT_FAMILY,
                         OVL_FONT_PX, _dpi_scale)

    root = tk.Tk()
    root.attributes("-fullscreen", True)
    root.attributes("-topmost", True)
    root.overrideredirect(True)
    root.configure(bg="black", cursor="crosshair")

    canvas = tk.Canvas(root, width=sw, height=sh, highlightthickness=0,
                       bg="black", cursor="crosshair")
    canvas.pack(fill="both", expand=True)
    photo = ImageTk.PhotoImage(img)
    canvas.create_image(0, 0, anchor="nw", image=photo)

    # ★抢焦点：让覆盖层成为前台窗口（键盘事件只发给前台窗口，鼠标不受影响）。
    # 不抢的话未点击前 Esc/Enter 全部落到别的窗口 —— 见 _force_foreground 注释。
    root.update_idletasks()   # 先让 HWND 真正创建，SetForegroundWindow 才有效
    _force_foreground(root, canvas)
    root.after(80, lambda: _force_foreground(root, canvas))   # 前台锁定是竞态，再补一次

    state = {"sx": 0, "sy": 0, "rx": 0, "ry": 0, "rw": 0, "rh": 0,
             "mode": None, "ox": 0, "oy": 0, "ow": 0, "oh": 0}
    MIN = 10
    HANDLE = 10
    ACCENT = OVL_ACCENT        # 与拾取/录制浮条同色（#4CC2FF）
    # ---- 提示条统一尺寸（全部按 DPI 缩放，与 _Overlay 保持一致）----
    dpi = _dpi_scale(root)     # 物理像素/逻辑像素，如 200% -> 2.0
    border = max(1, int(round(dpi)))
    font_px = max(1, int(round(OVL_FONT_PX * dpi)))
    FONT = ((OVL_FONT_FAMILY, -font_px, "bold") if OVL_FONT_BOLD
            else (OVL_FONT_FAMILY, -font_px))
    FONT_MEAS = tkfont.Font(root=root, family=OVL_FONT_FAMILY, size=-font_px,
                            weight="bold" if OVL_FONT_BOLD else "normal")
    PAD_X = int(round(16 * dpi))      # 提示条左右内边距（同 _Overlay）
    PAD_Y = int(round(10 * dpi))      # 上下内边距
    SEG_GAP = int(round(10 * dpi))    # 分段之间的间距
    TOP_Y = int(round(24 * dpi))      # 顶部条距屏幕顶边的距离（同 _Overlay）
    GAP_BELOW = int(round(8 * dpi))   # 像素标签与选区的间距
    LINE_H = int(round(FONT_MEAS.metrics("linespace")))
    BAR_H = LINE_H + PAD_Y * 2
    # 四角斜向拉伸光标（随对角方向旋转，QQ 式）
    CORNER_CURSOR = {"nw": "size_nw_se", "se": "size_nw_se",
                     "ne": "size_ne_sw", "sw": "size_ne_sw"}
    # 框内拖动光标：Windows 系统自带「四向移动箭头」(fleur = IDC_SIZEALL)，与系统
    # 截图工具 / 资源管理器拖动一致；系统光标有多尺寸帧，高 DPI 下清晰不虚。
    # （原 assets/grab.cur 只有单帧 32×32，200% 缩放下被系统拉伸 → 发虚发粗，
    #  且热点 (14,4) 偏离掌心手感也怪 —— 整条弃用；.cur 文件保留，可回退）
    GRAB_CURSOR = "fleur"        # 悬停：鼠标移入框内
    GRABBING_CURSOR = "fleur"    # 按住拖动（与悬停同款系统光标）

    dims = [canvas.create_rectangle(0, 0, 0, 0, fill="black", stipple="gray50",
                                    outline="") for _ in range(4)]
    rect_id = canvas.create_rectangle(0, 0, 0, 0, outline=ACCENT, width=2)
    handles = [canvas.create_rectangle(0, 0, 0, 0, fill=ACCENT, outline="white")
               for _ in range(4)]
    # 像素尺寸标签：纯文字 + 深色 1px 描边（不要矩形底盘/边框 —— 文字不被方框框住）
    # Tk canvas 文字没有描边属性，故用 8 个深色副本模拟；本体最后创建 → 压在最上层。
    PIX_STROKE = max(1, int(round(dpi)))      # 描边粗细（200% 屏幕 → 2px）
    STROKE_OFF = [(dx, dy) for dx in (-PIX_STROKE, 0, PIX_STROKE)
                  for dy in (-PIX_STROKE, 0, PIX_STROKE) if (dx, dy) != (0, 0)]
    px_halo = [canvas.create_text(0, 0, text="", fill=OVL_BG, font=FONT,
                                  anchor="nw") for _ in STROKE_OFF]
    px_txt = canvas.create_text(0, 0, text="", fill=ACCENT, font=FONT,
                                anchor="nw")
    # 顶部提示条：操作提示 + 按键提示（屏幕顶部居中，复刻 _Overlay 视觉）
    ov_bar = canvas.create_rectangle(0, 0, 0, 0, fill=OVL_BG, outline=ACCENT,
                                     width=border)
    ov_texts = [canvas.create_text(0, 0, text="", fill=ACCENT, font=FONT,
                                   anchor="w") for _ in range(3)]

    def set_top_tip(segs):
        """顶部居中提示条。segs = [(文字, 颜色), ...]，最多 3 段。

        整条宽度 = 各段实测文字宽之和 + 段间距 + 左右内边距（与 _Overlay 的
        自适应宽度算法一致，避免高 DPI 下文字被裁掉）。
        """
        widths = [int(round(FONT_MEAS.measure(t))) for t, _ in segs]
        bw = sum(widths) + SEG_GAP * max(0, len(segs) - 1) + PAD_X * 2
        bx = (sw - bw) // 2
        by = TOP_Y
        canvas.coords(ov_bar, bx, by, bx + bw, by + BAR_H)
        cx, cy = bx + PAD_X, by + BAR_H / 2
        for i, (txt, color) in enumerate(segs[:len(ov_texts)]):
            canvas.itemconfig(ov_texts[i], text=txt, fill=color)
            canvas.coords(ov_texts[i], cx, cy)
            cx += widths[i] + SEG_GAP
        for it in ov_texts[len(segs):]:      # 多余段清空，避免残留旧文字
            canvas.itemconfig(it, text="")

    def clamp(v, lo, hi):
        return max(lo, min(hi, v))

    def norm(x, y, w, h):
        # 选区始终为正方形：整体钳制在屏幕内
        s = max(MIN, min(w, h))
        x = clamp(x, 0, sw - s); y = clamp(y, 0, sh - s)
        s = min(s, sw - x, sh - y)
        return x, y, s, s

    def redraw():
        x, y, w, h = state["rx"], state["ry"], state["rw"], state["rh"]
        has = w >= MIN
        if has:
            # 选区外四块遮罩压暗
            canvas.coords(dims[0], 0, 0, sw, y)
            canvas.coords(dims[1], 0, y, x, y + h)
            canvas.coords(dims[2], x + w, y, sw, y + h)
            canvas.coords(dims[3], 0, y + h, sw, sh)
            canvas.coords(rect_id, x, y, x + w, y + h)
            canvas.itemconfig(rect_id, state="normal")
            pts = [(x, y), (x + w, y), (x, y + h), (x + w, y + h)]
            for hid, (hx, hy) in zip(handles, pts):
                canvas.coords(hid, hx - HANDLE / 2, hy - HANDLE / 2,
                              hx + HANDLE / 2, hy + HANDLE / 2)
                canvas.itemconfig(hid, state="normal")
            # 像素尺寸：仍在框下方、沿框中线居中（下方放不下→框上方）
            # 文字顶边距框底 = GAP_BELOW(8×DPI) + PAD_Y —— 与上一版带底盘时的文字
            # 视觉位置完全一致（原 8px 矩形外边距 + 原 PAD_Y 底盘内边距）。
            label = f"{w} × {h}"
            bw = int(round(FONT_MEAS.measure(label)))    # 纯文字：只量文字宽度
            bx = clamp(x + (w - bw) // 2, 0, max(0, sw - bw))
            by = y + h + GAP_BELOW + PAD_Y
            if by + LINE_H > sh:
                by = y - LINE_H - GAP_BELOW - PAD_Y
            by = clamp(by, 0, max(0, sh - LINE_H))
            canvas.itemconfig(px_txt, text=label)
            canvas.coords(px_txt, bx, by)                # 本体（最上层）
            for it, (dx, dy) in zip(px_halo, STROKE_OFF):
                canvas.itemconfig(it, text=label)
                canvas.coords(it, bx + dx, by + dy)
            canvas.itemconfig(px_txt, state="normal")
            for it in px_halo:
                canvas.itemconfig(it, state="normal")
            set_top_tip([("◎ 框选截图", ACCENT),
                         ("框内拖动移动 · 拖角调整大小", ACCENT),
                         ("│ Enter 确认 │ Esc 取消", ACCENT)])
        else:
            # 无选区：整屏压暗，隐藏选框/手柄/像素标签
            canvas.coords(dims[0], 0, 0, sw, sh)
            for d in dims[1:]:
                canvas.coords(d, 0, 0, 0, 0)
            canvas.itemconfig(rect_id, state="hidden")
            for hid in handles:
                canvas.itemconfig(hid, state="hidden")
            canvas.itemconfig(px_txt, state="hidden")
            for it in px_halo:
                canvas.itemconfig(it, state="hidden")
            set_top_tip([("◎ 框选截图", ACCENT),
                         ("按住鼠标左键拖拽，画出正方形选区", ACCENT),
                         ("│ Esc 取消", ACCENT)])

    def hit_handle(px, py):
        x, y, w, h = state["rx"], state["ry"], state["rw"], state["rh"]
        corners = {"nw": (x, y), "ne": (x + w, y),
                   "sw": (x, y + h), "se": (x + w, y + h)}
        for name, (cx, cy) in corners.items():
            if abs(px - cx) <= HANDLE and abs(py - cy) <= HANDLE:
                return name
        return None

    def inside(px, py):
        return (state["rw"] and state["rx"] <= px <= state["rx"] + state["rw"]
                and state["ry"] <= py <= state["ry"] + state["rh"])

    def set_cursor(px, py):
        """按当前位置设置光标：角柄上斜向缩放、框内四向移动箭头、框外十字。"""
        h = hit_handle(px, py)
        if h:
            canvas.config(cursor=CORNER_CURSOR[h])
        elif inside(px, py):
            canvas.config(cursor=GRAB_CURSOR)
        else:
            canvas.config(cursor="crosshair")

    def on_down(e):
        h = hit_handle(e.x, e.y)
        if h:
            state["mode"] = "resize:" + h
            canvas.config(cursor=CORNER_CURSOR[h])
        elif inside(e.x, e.y):
            state["mode"] = "move"
            canvas.config(cursor=GRABBING_CURSOR)
        else:
            state["mode"] = "draw"
            canvas.config(cursor="crosshair")
        # ★三种模式都记录按下点：移动/缩放首帧位移从 0 开始，避免用旧画框起点导致跳位
        state["sx"], state["sy"] = e.x, e.y
        state["ox"], state["oy"] = state["rx"], state["ry"]
        state["ow"], state["oh"] = state["rw"], state["rh"]

    def on_move(e):
        m = state["mode"]
        if not m:
            set_cursor(e.x, e.y)
            return
        dx, dy = e.x - state["sx"], e.y - state["sy"]
        if m == "draw":
            # 强制正方形：以拖拽起点为一角，边长取横纵位移较大者
            s = max(abs(dx), abs(dy))
            if s < MIN:   # 误点/拖拽过小：不生成选框
                state["rw"] = state["rh"] = 0
                redraw()
                return
            x = state["sx"] if dx >= 0 else state["sx"] - s
            y = state["sy"] if dy >= 0 else state["sy"] - s
            w = h = s
        elif m == "move":
            # 框内拖动：整框随鼠标平移（按下点已记录，首帧 dx=0 不跳）
            canvas.config(cursor=GRABBING_CURSOR)
            x = clamp(state["ox"] + dx, 0, sw - state["ow"])
            y = clamp(state["oy"] + dy, 0, sh - state["oh"])
            w, h = state["ow"], state["oh"]
        else:
            # 拖角缩放：被拖角跟随鼠标，对角锚点固定不动；正方形边长取鼠标到锚点的较大距离
            corner = m.split(":")[1]
            canvas.config(cursor=CORNER_CURSOR[corner])
            ox, oy, ow, oh = state["ox"], state["oy"], state["ow"], state["oh"]
            # 锚点 = 被拖角的对角（固定）
            ax = ox if "e" in corner else ox + ow
            ay = oy if "s" in corner else oy + oh
            # 被拖角相对锚点的增长方向
            dir_x = 1 if "e" in corner else -1
            dir_y = 1 if "s" in corner else -1
            s = max(abs(e.x - ax), abs(e.y - ay))
            s = max(s, MIN)
            x = ax if dir_x > 0 else ax - s
            y = ay if dir_y > 0 else ay - s
            w = h = s
        state["rx"], state["ry"], state["rw"], state["rh"] = norm(x, y, w, h)
        redraw()

    def on_up(e):
        state["mode"] = None
        set_cursor(e.x, e.y)   # 松开后按当前位置恢复悬停光标

    result = {"rect": None}
    closed = {"v": False}   # finish() 幂等：Tk 绑定与全局键盘兜底可能都触发，
                            # 二次 root.destroy() 会抛 TclError

    def finish(ok):
        if closed["v"]:
            return
        closed["v"] = True
        if ok and state["rw"] >= MIN and state["rh"] >= MIN:
            result["rect"] = (state["rx"], state["ry"], state["rw"], state["rh"])
        root.destroy()

    def on_key(e):
        if e.keysym == "Escape":
            finish(False)
        elif e.keysym == "Return":
            finish(True)

    canvas.bind("<ButtonPress-1>", on_down)
    canvas.bind("<Motion>", on_move)        # 无按键悬停移动：切换抓手/斜向拉伸光标
    canvas.bind("<B1-Motion>", on_move)
    canvas.bind("<ButtonRelease-1>", on_up)
    root.bind("<Escape>", on_key)
    root.bind("<Return>", on_key)

    # ---- 全局键盘兜底：抢焦点被系统前台锁定拒绝时，仍能 Esc 取消 / Enter 确认 ----
    # 与 picker 的 Esc 同套路（pynput 全局监听，不依赖 Tk 焦点；spec 已 collect
    # pynput.keyboard._win32）。监听线程只置标志，Tk 调用一律回到本 Tk 线程
    # （同 preview.py 的 50ms 轮询），绝不跨线程碰 Tk 对象。
    from pynput import keyboard as _kb
    kb = {"esc": False, "enter": False}

    def on_kb_press(key):
        if key == _kb.Key.esc:
            kb["esc"] = True
            return False      # 首个键即停监听
        if key == _kb.Key.enter:
            kb["enter"] = True
            return False

    listener = None
    try:
        listener = _kb.Listener(on_press=on_kb_press)
        listener.start()
    except Exception:
        listener = None       # 监听起不来就退回 Tk 绑定 + 抢焦点那条路

    def kb_pump():
        if kb["esc"]:
            finish(False)
            return
        if kb["enter"]:
            finish(True)
            return
        root.after(50, kb_pump)

    root.after(50, kb_pump)

    redraw()   # 初始无选区：整屏变暗，等待拖拽画正方形

    try:
        root.mainloop()
    finally:
        if listener is not None:
            try:
                listener.stop()
            except Exception:
                pass
    return result["rect"], img


def crop_to_data_url(img, rect) -> str:
    """按选区从冻结截图裁剪，返回 PNG dataURL。"""
    x, y, w, h = rect
    crop = img.crop((x, y, x + w, y + h))
    buf = io.BytesIO()
    crop.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
