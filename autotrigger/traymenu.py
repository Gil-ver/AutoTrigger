# -*- coding: utf-8 -*-
"""托盘右键自绘菜单（Tk，ROG 深色 + 青色高亮）。

移植自 AltPilot 的 Tk 圆角菜单，跑在 tkhost 专用 Tk 线程上：
- 圆角外框、统一边距、悬停圆角高亮块；
- 勾选用「文字后缀 ✓」表达，不占左侧勾选槽，菜单宽度随文字自适应；
- 支持分隔线与二级子菜单（悬停延迟展开，主菜单右侧放不下时自动翻到左侧）；
- 关闭：Esc / 菜单外点击（轮询鼠标，不依赖抢焦点）。

show_menu(items, pos) 自建并自毁 Tk 根窗口。
items 元素：
    ("item", label, callback, checked)   普通项，checked 为 bool
    ("sub",  label, subitems, False)     二级子菜单，右侧自动绘制「>」指示；
                                         subitems 是同结构的 item 列表
    ("sep", None, None, False)           分隔线
"""
from __future__ import annotations

import datetime
import math
import os


def _log(msg):
    """记录一行到 logs/crash.log（与 main.py / tkhost.py 同一文件，追加写）。"""
    try:
        from . import app_paths
        path = os.path.join(app_paths.logs_dir(), "crash.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write("[%s] [自绘菜单] %s" % (
                datetime.datetime.now().strftime("%H:%M:%S"), msg) + chr(10))
    except Exception:
        pass

# ---- 几何（逻辑像素基准，对齐 qfluentwidgets SystemTrayMenu） ----
# 这些是 96DPI 下的逻辑值；实际绘制前由 _dpiscale() 按显示器缩放放大，
# 否则在高 DPI（如 200%）屏上会小到看不清。
MARGIN = 6       # 高亮块距菜单四边距离
ROWH = 28        # 普通行高（qfluent itemHeight=28）
HL_H = 24        # 高亮块高度
TEXT_X = 12      # 文字距高亮块左边距离
HL_CORNER = 6    # 高亮块圆角
CORNER = 12      # 菜单外框圆角
SEPH = 9         # 分隔线占用高度（含上下留白）
FONT_PX = 12     # 正文字号（逻辑像素，qfluent getFont(12)）


def _dpiscale(root) -> float:
    """取当前 Tk 会话的 DPI 缩放比（物理像素/逻辑像素），如 200%→2.0。"""
    try:
        return max(1.0, float(root.winfo_fpixels("1i")) / 96.0)
    except Exception:
        return 1.0


def _s(v, scale) -> int:
    return int(round(v * scale))


# ---- ROG 配色 ----
C_BG = "#0B0E14"      # 菜单底（panel）
C_LINE = "#1B2230"    # 外框/分隔线
C_FG = "#E8ECF3"      # 文字
C_HL = "#122338"      # 悬停块底（青色暗底）
C_HLFG = "#4CC2FF"    # 悬停文字（青）
C_TRANS = "#010203"   # 透明色（Win10 兜底）

# 字体在 show_menu 内按 DPI 缩放构造（FONT_PX 逻辑像素 × scale 物理像素）。


def _round_rect_points(x1, y1, x2, y2, r, steps=6):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    pts = []
    corners = [
        (x1 + r, y1 + r, 180, 270),
        (x2 - r, y1 + r, 270, 360),
        (x2 - r, y2 - r, 0, 90),
        (x1 + r, y2 - r, 90, 180),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _enable_round_corner(hwnd, radius_px):
    """Win11 DWM 圆角；Win10 不支持则静默失败（由透明色多边形兜底）。"""
    try:
        import ctypes
        pref = ctypes.c_int(2)   # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            int(hwnd), 33, ctypes.byref(pref), ctypes.sizeof(pref))
    except Exception:
        pass


# ---- 子菜单几何（逻辑像素） ----
SUB_GAP = 3          # 子菜单面板与主菜单面板的间隙
SUB_DELAY = 220      # 悬停展开子菜单的延迟(ms)，避免扫过父项时误展开
SUB_ARROW_W = 5       # 父项右侧「>」指示的宽
SUB_ARROW_H = 9       # 父项右侧「>」指示的高
SUB_ARROW_LW = 1.6    # 「>」的线宽
SUB_ARROW_INSET = 4   # 「>」尖端距高亮块右缘的距离（贴右，与其它软件一致）
SUB_ARROW_RESERVE = 4  # 为「>」额外预留的面板宽度（很小，菜单几乎不变宽）
# 面板宽 = 最宽文字 + 2*text_x + 2*margin + SUB_ARROW_RESERVE，
# 「>」尖端画在 bx1 - SUB_ARROW_INSET。两者配合的结果：不论哪一行文字最宽，
# 「>」左缘都恒定比最宽文字右缘多出约 4px（永不压字），尖端也只多约 10px，
# 菜单宽度几乎不增加。


def _item_text(it):
    """一行的显示文字；分隔线返回 None。

    子菜单的「>」指示不进文字：它由 _make_panel 按行高画在高亮块右侧、
    贴近右缘，比字体里的 ▸ 更大更清晰；所需宽度由 SUB_ARROW_RESERVE 预留。
    """
    if it[0] == "sep":
        return None
    return it[1] + ("  ✓" if it[3] else "")


def _layout(items, g, meas):
    """算出一组菜单项的行区间、宽度、高度（均为物理像素）。

    meas：用于量文字宽度的 tk.Label，**必须是无内边距/无边框的**
    （padx=0,pady=0,bd=0,highlightthickness=0），否则 winfo_reqwidth 会比
    文字实际宽度多约 6px，把「>」指示顶得偏右。
    """
    ranges = []
    y = 0
    for it in items:
        hh = g["seph"] if it[0] == "sep" else g["rowh"]
        ranges.append((y, y + hh))
        y += hh
    h = y + 2 * g["margin"]

    max_w = 0
    for it in items:
        t = _item_text(it)
        if t is None:
            continue
        meas.configure(text=t)
        meas.update_idletasks()
        max_w = max(max_w, meas.winfo_reqwidth())
    # 含子菜单时，右侧只多留一点点给「>」（见 SUB_ARROW_RESERVE 注释）
    gutter = (g.get("sub_arrow_reserve", 0)
              if any(it[0] == "sub" for it in items) else 0)
    w = max_w + 2 * g["text_x"] + 2 * g["margin"] + gutter
    return ranges, w, h


def _make_panel(root, items, ranges, w, h, g, font):
    """建一个圆角透明无边框面板（Toplevel + Canvas + 各行），返回状态 dict。"""
    import tkinter as tk

    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    win.withdraw()
    win.configure(bg=C_TRANS)
    try:
        win.attributes("-transparentcolor", C_TRANS)
    except Exception:
        pass

    canvas = tk.Canvas(win, width=w, height=h,
                       bg=C_TRANS, highlightthickness=0, bd=0)
    canvas.pack()

    margin = g["margin"]
    bx0, bx1 = margin, w - margin
    pts = _round_rect_points(0.5, 0.5, w - 1, h - 1, g["corner"])
    canvas.create_polygon(
        [c for p in pts for c in p], fill=C_BG, outline=C_LINE)

    hl_h = _s(HL_H, (g["rowh"] / ROWH))
    sep_inset = _s(6, (g["rowh"] / ROWH))
    ratio = g["rowh"] / ROWH
    aw = _s(SUB_ARROW_W, ratio)
    ah = _s(SUB_ARROW_H, ratio)
    alw = max(1, _s(SUB_ARROW_LW, ratio))

    blocks = []
    for it, (top, bottom) in zip(items, ranges):
        cy = (top + bottom) / 2 + margin
        if it[0] == "sep":
            canvas.create_line(
                bx0 + sep_inset, cy, bx1 - sep_inset, cy,
                fill=C_LINE, width=1)
            blocks.append(None)
            continue
        bpts = _round_rect_points(
            bx0, cy - hl_h / 2, bx1, cy + hl_h / 2, g["hl_corner"])
        block = canvas.create_polygon(
            [c for p in bpts for c in p], fill=C_BG, outline="")
        txt = canvas.create_text(
            bx0 + g["text_x"], cy, text=_item_text(it), fill=C_FG,
            anchor="w", font=font)
        arrow = None
        if it[0] == "sub":
            # 贴近高亮块右侧画「>」：两段折线 + 圆头圆角，比字体里的 ▸
            # 更大更清晰，与其它软件的菜单箭头一致。
            ax = bx1 - g["sub_arrow_inset"]
            arrow = canvas.create_line(
                ax - aw, cy - ah / 2, ax, cy, ax - aw, cy + ah / 2,
                fill=C_FG, width=alw, capstyle="round", joinstyle="round")
        blocks.append((block, txt, arrow))

    return {"win": win, "canvas": canvas, "blocks": blocks,
            "items": items, "ranges": ranges, "w": w, "h": h,
            "hover": -1}


def _panel_row_at(p, g, y):
    """画布 y 落在哪一行；分隔线/空白返回 -1。"""
    yy = y - g["margin"]
    for i, (top, bottom) in enumerate(p["ranges"]):
        if top <= yy < bottom:
            return i if p["items"][i][0] in ("item", "sub") else -1
    return -1


def _panel_set_hover(p, i):
    """高亮第 i 行（-1 表示全部还原）。"""
    if p["hover"] == i:
        return
    p["hover"] = i
    for idx, ent in enumerate(p["blocks"]):
        if ent is None:
            continue
        block, txt, arrow = ent
        if idx == i:
            p["canvas"].itemconfig(block, fill=C_HL)
            p["canvas"].itemconfig(txt, fill=C_HLFG)
            if arrow is not None:
                p["canvas"].itemconfig(arrow, fill=C_HLFG)
        else:
            p["canvas"].itemconfig(block, fill=C_BG)
            p["canvas"].itemconfig(txt, fill=C_FG)
            if arrow is not None:
                p["canvas"].itemconfig(arrow, fill=C_FG)


def _work_area(x, y, screen_w, screen_h):
    """菜单可放置区域 (left, top, right, bottom)，物理像素。

    ★必须排除任务栏：托盘图标本身就在任务栏里，若按整屏（screen_h）夹取，
    菜单底边会贴到屏幕底部而被 topmost 的任务栏盖住 —— 最后 1~2 行（含
    「退出」）既看不见也点不到。这里取光标所在显示器的工作区。
    """
    area = [0, 0, screen_w, screen_h]
    try:
        import win32api
        import win32con
        hmon = win32api.MonitorFromPoint(
            (int(x), int(y)), win32con.MONITOR_DEFAULTTONEAREST)
        left, top, right, bottom = win32api.GetMonitorInfo(hmon)["Work"]
        if right - left > 100 and bottom - top > 100:
            area = [left, top, right, bottom]
    except Exception:
        pass
    return area


def _panel_place(p, x, y, screen_w, screen_h, corner):
    """定位并显示面板（夹取到工作区内，不压任务栏）。"""
    w, h = p["w"], p["h"]
    left, top, right, bottom = _work_area(x, y, screen_w, screen_h)
    x = min(max(left + 4, x), max(left + 4, right - w - 4))
    y = min(max(top + 4, y), max(top + 4, bottom - h - 4))
    p["win"].geometry(f"{int(w)}x{int(h)}+{int(x)}+{int(y)}")
    p["win"].deiconify()
    _enable_round_corner(p["win"].winfo_id(), corner)


def _panel_inside(p, mx, my):
    """屏幕坐标 (mx,my) 是否落在面板矩形内。"""
    try:
        wx, wy = p["win"].winfo_rootx(), p["win"].winfo_rooty()
    except Exception:
        return False
    return (wx <= mx <= wx + p["w"]) and (wy <= my <= wy + p["h"])


def _panel_rect(p):
    """面板在屏幕上的矩形 (x, y, w, h)；取不到返回 None（只用于日志）。"""
    try:
        return (p["win"].winfo_rootx(), p["win"].winfo_rooty(), p["w"], p["h"])
    except Exception:
        return None


def _panel_row_screen(p, g, my):
    """屏幕 y 落在面板 p 的哪一行（-1 表示分隔线/空白/取不到位置）。"""
    try:
        wy = p["win"].winfo_rooty()
    except Exception:
        return -1
    return _panel_row_at(p, g, my - wy)


def show_menu(items, pos):
    """在当前 Tk 线程自建根窗口显示菜单，关闭后返回。"""
    import tkinter as tk

    root = tk.Tk()
    root.withdraw()
    scale = _dpiscale(root)

    # 缩放后的几何（物理像素）
    g = {
        "margin": _s(MARGIN, scale),
        "rowh": _s(ROWH, scale),
        "text_x": _s(TEXT_X, scale),
        "seph": _s(SEPH, scale),
        "hl_corner": _s(HL_CORNER, scale),
        "corner": _s(CORNER, scale),
        "sub_arrow_inset": _s(SUB_ARROW_INSET, scale),
        "sub_arrow_reserve": _s(SUB_ARROW_RESERVE, scale),
    }
    font = ("Microsoft YaHei UI", -_s(FONT_PX, scale))

    # 量宽 Label 必须去掉内边距/边框，否则 reqwidth 比文字实际宽度多约 6px
    meas = tk.Label(root, font=font, padx=0, pady=0, bd=0, highlightthickness=0)
    ranges, w, h = _layout(items, g, meas)
    meas.destroy()

    _TrayMenu(root, items, ranges, w, h, pos, g, font)
    try:
        root.mainloop()
    finally:
        # ★必须显式销毁 Tk 根窗：tkhost 只把 tkinter._default_root 置 None，
        # 不销毁的话每次弹菜单都泄漏一个隐藏的 Tk 顶层窗（实测会累积）。
        try:
            root.destroy()
        except Exception:
            pass


class _TrayMenu:
    def __init__(self, root, items, ranges, w, h, pos, g, font):
        self.root = root
        self.items = items
        self.g = g
        self.font = font
        self._poll_job = None
        self._sub = None        # 当前展开的子菜单面板（dict）或 None
        self._sub_for = -1      # 子菜单对应主菜单的行号
        self._sub_job = None    # 悬停展开的延时任务
        # ★光标连续「既不在主菜单、也不在子菜单」内的轮询次数。用于可靠收起子菜单：
        #   Tk <Motion> 在这些无焦点 overrideredirect 顶层窗上不可靠，只能靠轮询。
        #   宽容 2 个周期（约 180ms）再收，避免斜穿「父项→子菜单」间隙时闪退。
        self._sub_leave_ticks = 0
        self._poll_alive = 0    # 轮询心跳计数（诊断用，确认轮询没停）
        self._closed = False    # close() 幂等（Tk 事件与轮询可能同时到达）
        self._handled = False   # 菜单项只能被激活一次（防两路重复派发）
        self._lb_prev = True    # ★上一次轮询时按键是否按下。初值必须为 True：
        self._rb_prev = True    #   菜单是「右键弹出」的，若初值为 False，第一次轮询就会把
                                #   仍按住的右键当成一次「新的按下沿」-> 菜单刚出现就被关掉。
                                #   置 True 表示「假定按键本来就是按下的」，等它真的抬起后
                                #   再按下才算一次新的点击。
        self._poll_logged = False

        self.main = _make_panel(root, items, ranges, w, h, g, font)
        cv = self.main["canvas"]
        cv.bind("<Motion>", self._on_motion)
        cv.bind("<Button-1>", self._on_click)
        cv.bind("<Leave>", lambda e: _panel_set_hover(self.main, -1))

        win = self.main["win"]
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        _panel_place(self.main, pos[0], pos[1], sw, sh, g["corner"])

        win.bind("<Escape>", lambda e: self.close())
        # 诊断：pos 来自 UI 线程 GetCursorPos，winfo_* 来自本 Tk 线程；若两者不在
        # 同一坐标空间（进程 DPI 感知不一致），菜单就会画到别处、点不到。
        try:
            import win32api
            cur = win32api.GetCursorPos()
        except Exception:
            cur = None
        try:
            win.update_idletasks()      # 让 winfo_rootx/y 反映 geometry 后的真实位置
        except Exception:
            pass
        _log("弹出 菜单 pos=%s 光标=%s 面板=%sx%s @(%s,%s) 屏幕=%sx%s"
             % (tuple(pos), cur, self.main["w"], self.main["h"],
                win.winfo_rootx(), win.winfo_rooty(), sw, sh))

        # Tk 的鼠标事件在「抢不到前台焦点的 overrideredirect 顶层窗」上不可靠，
        # 因此点击另有 Win32 边沿轮询兜底派发（两路用 _handled 互斥）。
        self._drain_buttons()
        self._poll_job = win.after(120, self._poll_mouse)

    # ---------------- 点击派发（Tk 事件 + Win32 轮询双入口） ----------------

    def _drain_buttons(self):
        """丢弃「打开菜单之前」遗留的按键按下沿锁存。

        GetAsyncKeyState 低位是「距上次调用是否按下过」的锁存位：右键弹出菜单
        的那一次按下若不清掉，首次轮询会把「光标在菜单外」（托盘图标处）当成
        外部点击，菜单刚弹出就被关掉。这里连同当前按住状态一起记入 _prev，
        之后只认「新出现的按下」。
        """
        try:
            import win32api
            import win32con
            lp = win32api.GetAsyncKeyState(win32con.VK_LBUTTON)
            rp = win32api.GetAsyncKeyState(win32con.VK_RBUTTON)
            self._lb_prev = bool(lp & 0x8000)
            self._rb_prev = bool(rp & 0x8000)
        except Exception:
            self._lb_prev = False
            self._rb_prev = False

    def _activate(self, it):
        """执行菜单项并关闭菜单（同一次点击只会执行一次）。"""
        if self._handled:
            return
        self._handled = True
        cb = it[2] if it else None
        _log("选中 «%s»" % (it[1] if it else "?",))
        self.close()
        if cb:
            try:
                cb()
            except Exception as ex:
                _log("菜单项回调异常: " + repr(ex))

    def _activate_row(self, p, i):
        """激活面板 p 的第 i 行（i<0 表示空白/分隔线 -> 关菜单）。"""
        if i < 0:
            self.close()
            return
        it = p["items"][i]
        if p is self.main and it[0] == "sub":
            self._open_sub(i)             # 点子菜单父项：展开，不关菜单
            return
        self._activate(it)

    def _click_at(self, p, mx, my):
        """按屏幕坐标 (mx,my) 在面板 p 上派发点击（等价于该处的 <Button-1>）。"""
        self._activate_row(p, _panel_row_screen(p, self.g, my))


    # ---------------- 二级子菜单 ----------------

    def _cancel_sub_job(self):
        if self._sub_job is not None:
            try:
                self.main["win"].after_cancel(self._sub_job)
            except Exception:
                pass
            self._sub_job = None

    def _close_sub(self):
        self._cancel_sub_job()
        p = self._sub
        self._sub = None
        self._sub_for = -1
        self._sub_leave_ticks = 0
        if p is not None:
            _log("收起子菜单")
            try:
                p["win"].destroy()
            except Exception:
                pass

    def _open_sub(self, idx):
        """展开第 idx 行（须为 "sub"）的子菜单；已展开同一行则不动。"""
        self._cancel_sub_job()
        if idx < 0 or idx >= len(self.items):
            return
        it = self.items[idx]
        if it[0] != "sub":
            return
        if self._sub_for == idx and self._sub is not None:
            return
        self._close_sub()

        import tkinter as tk
        g = self.g
        meas = tk.Label(self.root, font=self.font,
                        padx=0, pady=0, bd=0, highlightthickness=0)
        try:
            ranges, w, h = _layout(it[2], g, meas)
        finally:
            meas.destroy()

        p = _make_panel(self.root, it[2], ranges, w, h, g, self.font)
        cv = p["canvas"]
        cv.bind("<Motion>",
                lambda e: _panel_set_hover(p, _panel_row_at(p, g, e.y)))
        cv.bind("<Button-1>", lambda e: self._on_sub_click(p, e.y))
        cv.bind("<Leave>", lambda e: _panel_set_hover(p, -1))
        p["win"].bind("<Escape>", lambda e: self.close())

        # 位置：默认贴主菜单右侧；右边放不下（托盘在屏幕右下角）就翻到左侧。
        # 纵向与父项所在行的顶端对齐。
        # ★必须用屏幕绝对坐标：winfo_x()/winfo_y() 是【相对父窗口(root)】的偏移，
        #   而 _panel_inside 判定用的是 winfo_rootx()/rooty()（屏幕绝对）。
        #   两者基准不一致会让子菜单画到别处、且「光标在子菜单内」永远判 False。
        mwin = self.main["win"]
        mx, my = mwin.winfo_rootx(), mwin.winfo_rooty()
        sw, sh = mwin.winfo_screenwidth(), mwin.winfo_screenheight()
        gap = _s(SUB_GAP, (g["rowh"] / ROWH))
        top = my + g["margin"] + self.main["ranges"][idx][0]
        if mx + self.main["w"] + gap + w <= sw - 4:
            px = mx + self.main["w"] + gap
        else:
            px = mx - gap - w
        _panel_place(p, px, top, sw, sh, g["corner"])
        try:
            p["win"].lift()
        except Exception:
            pass

        self._sub = p
        self._sub_for = idx
        # 诊断：确认子菜单面板的真实屏幕矩形（与 _panel_inside 同一基准）
        try:
            p["win"].update_idletasks()
        except Exception:
            pass
        _log("展开子菜单 idx=%d 请求pos=(%s,%s) 尺寸=%sx%s 实位=%s"
             % (idx, px, top, w, h, _panel_rect(p)))

    def _on_sub_click(self, p, y):
        self._activate_row(p, _panel_row_at(p, self.g, y))

    # ---------------- 主菜单交互 ----------------

    def _on_motion(self, e):
        i = _panel_row_at(self.main, self.g, e.y)
        _panel_set_hover(self.main, i)
        if i < 0:
            # 分隔线/空白：不动子菜单（光标可能正从父项移向子菜单）
            return
        if self.items[i][0] == "sub":
            if self._sub_for == i:
                return
            if self._sub_for >= 0:      # 已展开别的子菜单 -> 立即切换
                self._open_sub(i)
                return
            self._cancel_sub_job()
            self._sub_job = self.main["win"].after(
                SUB_DELAY, lambda: self._open_sub(i))
        else:
            self._close_sub()           # 悬停到普通行 -> 收起子菜单

    def _on_click(self, e):
        self._activate_row(self.main, _panel_row_at(self.main, self.g, e.y))

    def _poll_mouse(self):
        """轮询鼠标（不依赖 Tk 的鼠标事件投递）。

        - 出现「新的按下」时：在面板内 -> 按行派发激活；在面板外 -> 关闭菜单。
          低电平采样会漏掉短按，所以用 GetAsyncKeyState 的按下沿锁存位（低 1 位）
          与「本次按下沿」两者相或。
        - 每次顺带更新悬停高亮：Tk 的 <Motion> 在抢不到前台焦点的
          overrideredirect 顶层窗上可能压根收不到，否则菜单看起来是死的。
        """
        win = self.main["win"]
        try:
            import win32api
            import win32con
            if self._closed or not win.winfo_exists():
                return
            mx, my = win32api.GetCursorPos()
            lv = win32api.GetAsyncKeyState(win32con.VK_LBUTTON)
            rv = win32api.GetAsyncKeyState(win32con.VK_RBUTTON)
            lb, rb = bool(lv & 0x8000), bool(rv & 0x8000)
            lp = bool(lv & 0x0001) or (lb and not self._lb_prev)
            rp = bool(rv & 0x0001) or (rb and not self._rb_prev)
            self._lb_prev, self._rb_prev = lb, rb
            if not self._poll_logged:
                self._poll_logged = True
                _log("轮询启动 光标=%s 主面板=%s 内部=%s"
                     % ((mx, my), _panel_rect(self.main),
                        _panel_inside(self.main, mx, my)))

            sub = self._sub
            in_sub = sub is not None and _panel_inside(sub, mx, my)
            in_main = _panel_inside(self.main, mx, my)

            # 诊断：光标不在任一菜单内时，把两面板的真实矩形与判定结果打一次
            if sub is not None and not in_sub and not in_main:
                if self._sub_leave_ticks == 0:
                    _log("光标离开 光标=%s 主=%s 子=%s in_sub=%s in_main=%s"
                         % ((mx, my), _panel_rect(self.main),
                            _panel_rect(sub), in_sub, in_main))

            if lp or rp:
                if lp:
                    # 左键：在哪个面板内就派发哪个面板的行
                    if in_sub:
                        self._click_at(sub, mx, my)
                        return
                    if in_main:
                        self._click_at(self.main, mx, my)
                        return
                    self.close()
                    return
                # ★右键：托盘菜单是右键弹出的，在菜单区域内再按一次右键＝收起菜单。
                #   旧版这里对 rp 不做任何处理（`if lp:` 挡掉了），于是「右键点一下一级菜单」
                #   既不执行动作也不关闭 -> 菜单永久常驻（用户报的 bug）。
                self.close()
                return

            # 悬停高亮兜底（光标在子菜单上时保持父项高亮）
            if in_sub:
                _panel_set_hover(sub, _panel_row_screen(sub, self.g, my))
                _panel_set_hover(self.main, self._sub_for)
                self._sub_leave_ticks = 0        # 光标在子菜单内 -> 复位离开计数
            elif in_main:
                _panel_set_hover(self.main,
                                 _panel_row_screen(self.main, self.g, my))
                # 光标回到主菜单内（通常是回退到父项或相邻项）-> 不收起子菜单
                self._sub_leave_ticks = 0
            else:
                # ★光标既不在主菜单、也不在子菜单：子菜单必须收起。
                #   Tk 的 <Motion> 在这些「抢不到焦点的 overrideredirect 顶层窗」上
                #   常常收不到（见本方法开头注释），所以这里是唯一可靠的收起路径；
                #   旧版只在这里清高亮、不收子菜单 → 鼠标移开后子菜单永久滞留（用户报的 bug）。
                #   宽容 2 个轮询周期（约 180ms）再收，避免斜穿父项→子菜单的间隙时闪退。
                if sub is not None:
                    self._sub_leave_ticks += 1
                    if self._sub_leave_ticks >= 2:
                        self._close_sub()
                    else:
                        _panel_set_hover(sub, -1)
                _panel_set_hover(self.main, -1)
            self._poll_alive += 1
            if self._poll_alive % 20 == 0:
                _log("轮询心跳 tick=%d 光标=%s sub=%s ticks=%d"
                     % (self._poll_alive, (mx, my),
                        "yes" if self._sub is not None else "no",
                        self._sub_leave_ticks))
            self._poll_job = win.after(90, self._poll_mouse)
        except Exception as ex:
            try:
                if not self._poll_logged:
                    self._poll_logged = True
                    _log("轮询异常: " + repr(ex))
                self._poll_job = self.main["win"].after(90, self._poll_mouse)
            except Exception:
                pass

    def close(self):
        """关闭菜单（幂等：Tk 事件与轮询可能同时到达）。"""
        if self._closed:
            return
        self._closed = True
        self._close_sub()
        try:
            if self._poll_job is not None:
                self.main["win"].after_cancel(self._poll_job)
                self._poll_job = None
        except Exception:
            pass
        try:
            self.main["win"].destroy()
        except Exception as ex:
            _log("销毁菜单窗失败: " + repr(ex))
        try:
            self.root.quit()
        except Exception as ex:
            _log("root.quit 失败: " + repr(ex))



