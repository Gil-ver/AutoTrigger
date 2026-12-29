# -*- coding: utf-8 -*-
"""单步拾取器（Qt 无关版）：统一拾取 pick_any() 同时监听鼠标点击与键盘按键——
点目标 → 记录截图 + 中心原点像素坐标 + 自动绑定窗口；按键 → 记录虚拟键码；Esc 取消。
另保留单独的 pick_click() / pick_key()。

阻塞式 API（在后台线程中调用，pywebview 桥接负责隐藏/恢复主窗）：
  pick_any()   -> dict | None   # 点击或按键，谁先触发即返回哪种节点
  pick_click() -> dict | None
  pick_key()   -> dict | None
"""
from __future__ import annotations

import base64
import io
import time
import itertools
import threading
from typing import Optional

from pynput import mouse, keyboard
from PIL import ImageGrab

from . import winutils

_img_counter = itertools.count(1)

# ---- 提示浮条共用样式（拾取/录制顶部浮条 与 摸鱼左下角提示 统一引用） ----
OVL_ACCENT = "#4CC2FF"    # 文字/描边 青色
OVL_DANGER = "#FF4D5E"    # 录制中红字（同 web/style.css 深色主题 --danger）
OVL_BG = "#0A0D13"        # 深色底
OVL_FONT_FAMILY = "Microsoft YaHei UI"
OVL_FONT_PX = 13          # 字号（逻辑像素，高 DPI 下按缩放放大）
OVL_FONT_BOLD = True


def _dpi_scale(root) -> float:
    """Tk 会话的 DPI 缩放比（物理像素/逻辑像素），如 200% -> 2.0。"""
    try:
        return max(1.0, float(root.winfo_fpixels("1i")) / 96.0)
    except Exception:
        return 1.0


class _Overlay:
    """tkinter 置顶提示条（ROG 深色青边），在调用线程内用 update() 驱动。

    text 传 str（整条青色）或 [(文字, 颜色), ...] 分段配色（如录制中红字）。
    """

    def __init__(self, text):
        import tkinter as tk
        import tkinter.font as tkfont
        segs = [(text, OVL_ACCENT)] if isinstance(text, str) else list(text)
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        s = _dpi_scale(self.root)
        sw = self.root.winfo_screenwidth()
        border = max(1, int(round(s)))
        font_px = max(1, int(round(OVL_FONT_PX * s)))
        font = (OVL_FONT_FAMILY, -font_px, "bold") if OVL_FONT_BOLD \
            else (OVL_FONT_FAMILY, -font_px)
        # 宽度按各段文字实际长度之和自适应（高 DPI 下文字很大，固定宽会装不下被裁掉）
        meas = tkfont.Font(root=self.root, family=OVL_FONT_FAMILY,
                           size=-font_px,
                           weight="bold" if OVL_FONT_BOLD else "normal")
        pad_x = int(round(16 * s))     # 左右内边距（紧凑包裹文字）
        pad_y = int(round(10 * s))     # 上下内边距
        text_w = sum(int(round(meas.measure(t))) for t, _ in segs)
        text_h = int(round(meas.metrics("linespace")))
        del meas   # tkfont.Font 无 destroy()，靠 __del__ 自动回收
        w = min(max(text_w + pad_x * 2, int(round(160 * s))),
                sw - int(round(40 * s)))
        h = text_h + pad_y * 2
        x = (sw - w) // 2
        y = int(round(24 * s))
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.configure(bg=OVL_ACCENT)
        bar = tk.Frame(self.root, bg=OVL_BG)
        bar.place(x=border, y=border,
                  width=w - 2 * border, height=h - 2 * border)
        row = tk.Frame(bar, bg=OVL_BG)
        row.pack(expand=True)          # 整行居中，不拉伸
        for seg_text, seg_fg in segs:
            tk.Label(row, text=seg_text, bg=OVL_BG, fg=seg_fg, font=font,
                     bd=0, highlightthickness=0).pack(side="left")
        self.root.update_idletasks()

    def pump(self):
        try:
            self.root.update()
        except Exception:
            pass

    def close(self):
        try:
            self.root.destroy()
        except Exception:
            pass


def _wait(done: threading.Event, ov: _Overlay):
    while not done.is_set():
        ov.pump()
        time.sleep(0.02)


# 单独按下无意义、不拾取的键：修饰键（ctrl/alt/shift/win 通用码与左右变体）+ 锁定键
_LOCK_VKS = {20, 144, 145}  # CapsLock / NumLock / ScrollLock

# 修饰键 vk（通用码与左右变体）-> 通用 vk（归并，与前端 MOD_VKS 一致）
_MOD_CANON = {
    16: 16, 160: 16, 161: 16,   # Shift
    17: 17, 162: 17, 163: 17,   # Ctrl
    18: 18, 164: 18, 165: 18,   # Alt
    91: 91, 92: 91,             # Win
}
_MODIFIER_VKS = set(_MOD_CANON)  # 兼容旧引用：所有修饰键 vk 集合


def _vk_of(key) -> int:
    """取 pynput 键的 Windows 虚拟键码（特殊键在 key.value.vk，普通键在 key.vk）。

    与 recorder._vk_of 同一取法，保证回车/空格/方向键等特殊键也能取到码。
    """
    vk = getattr(key, "vk", None)
    if vk:
        return int(vk)
    val = getattr(key, "value", None)
    vvk = getattr(val, "vk", None)
    if vvk:
        return int(vvk)
    return 0


def _key_label(key, vk: int) -> str:
    """生成按键显示名（可打印字符取小写，特殊键用 pynput 名）。"""
    ch = getattr(key, "char", None)
    if ch and ch.isprintable() and ch != "\x00":
        return ch.lower()
    s = str(key).replace("Key.", "")
    return s if s and s != str(key) else f"vk{vk}"


# 修饰键通用 vk -> 显示名（与前端 MOD_LABEL 一致）
_MOD_LABEL = {17: "Ctrl", 16: "Shift", 18: "Alt", 91: "Win"}
_MOD_ORDER = (17, 16, 18, 91)


def _combo_label(mods, main_label: str) -> str:
    """把修饰键 vk 列表与主键名拼成 Ctrl+Shift+a 形式。"""
    parts = [_MOD_LABEL[v] for v in _MOD_ORDER if v in (mods or [])]
    parts.append(main_label)
    return "+".join(parts)


# pynput 鼠标键 -> 节点点击类型（拾取时按哪个键，就生成哪种点击节点）
_BUTTON_TYPE = {"left": "left_click", "right": "right_click", "middle": "middle_click"}


def _click_node_at(x: int, y: int, button: str = "left") -> dict:
    """屏幕坐标 -> 点击节点 dict（算中心原点像素、截与录制同尺寸的图）。

    ★坐标区域恒为「主屏矩形」（与录制/回放口径一致）；副屏与窗口客户区不参与。
    button 为拾取时按下的键（left/right/middle），决定节点 type（默认左键）。
    """
    from . import coord
    l, t, w, h = winutils.primary_monitor_rect()

    # 目标窗口标题仅用于回放前聚焦游戏（不参与坐标）；外壳窗口不绑定。
    title = ""
    try:
        hwnd = winutils.get_foreground_window()
        if hwnd and not winutils.is_shell_window(hwnd):
            title = winutils.get_window_title(hwnd)
    except Exception:
        title = ""
    cx, cy = coord.to_center(x, y, l, t, w, h)

    shot_half = winutils.click_shot_half()   # 与录制共用：不同分辨率下视野一致
    img = ImageGrab.grab(bbox=(x - shot_half, y - shot_half,
                               x + shot_half, y + shot_half),
                         all_screens=True)
    img_name = f"node_{next(_img_counter)}_{int(time.time())}.png"
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    img_b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    return {
        "kind": "click", "type": _BUTTON_TYPE.get(button, "left_click"),
        "cx": cx, "cy": cy,
        "ref_w": w, "ref_h": h, "window_title": title,
        "image_name": img_name, "image_b64": img_b64,
    }


def pick_click() -> Optional[dict]:
    """点击拾取。返回节点数据 dict；Esc 取消返回 None。"""
    result: dict = {}
    done = threading.Event()

    def on_click(x, y, button, pressed):
        if not pressed or button not in (mouse.Button.left, mouse.Button.right,
                                         mouse.Button.middle):
            return
        result["pt"] = (int(x), int(y))
        result["button"] = button.name
        done.set()
        return False

    def on_press(key):
        if key == keyboard.Key.esc:
            result["cancel"] = True
            done.set()
            return False

    ov = _Overlay("◎ 拾取位置：左键/右键/中键点击目标均可  ·  Esc 取消")
    ml = mouse.Listener(on_click=on_click)
    kl = keyboard.Listener(on_press=on_press)
    ml.start(); kl.start()
    try:
        _wait(done, ov)
    finally:
        ml.stop(); kl.stop(); ov.close()

    if result.get("cancel") or "pt" not in result:
        return None
    return _click_node_at(result["pt"][0], result["pt"][1],
                          result.get("button", "left"))


def pick_key() -> Optional[dict]:
    """按键拾取（支持组合键）。返回 {kind:'key', vk, key_name, mods:[vk...]}；Esc 取消。

    按住 Ctrl/Shift/Alt/Win 再按主键即录为组合键；只按修饰键不结束，继续等主键。
    """
    result: dict = {}
    done = threading.Event()
    held = set()   # 当前按住的修饰键通用 vk

    def on_press(key):
        if key == keyboard.Key.esc:
            result["cancel"] = True
            done.set()
            return False
        vk = _vk_of(key)
        if not vk:
            return
        if vk in _MODIFIER_VKS:
            held.add(_MOD_CANON[vk])
            return  # 修饰键：记录但不结束，继续等主键
        result["key"] = key
        result["vk"] = vk
        result["mods"] = sorted(held)
        done.set()
        return False

    def on_release(key):
        vk = _vk_of(key)
        if vk in _MODIFIER_VKS:
            held.discard(_MOD_CANON[vk])

    ov = _Overlay("⌨ 拾取按键：按下键或组合键（如 Ctrl+C）  ·  Esc 取消")
    kl = keyboard.Listener(on_press=on_press, on_release=on_release)
    kl.start()
    try:
        _wait(done, ov)
    finally:
        kl.stop(); ov.close()

    if result.get("cancel") or "key" not in result:
        return None
    vk = result["vk"]
    mods = result.get("mods", [])
    name = _combo_label(mods, _key_label(result["key"], vk))
    return {"kind": "key", "vk": vk, "key_name": name, "mods": mods}


def pick_any() -> Optional[dict]:
    """统一拾取：同时监听鼠标点击与键盘按键，谁先触发即返回哪种节点。

    - 鼠标左键点击  -> 点击节点（截图 + 中心原点像素坐标 + 绑定窗口）
    - 键盘按键      -> 按键节点（支持组合键：按住修饰键再按主键）
    - 单独按修饰键(ctrl/alt/shift/win)或锁定键(Caps/Num/Scroll)：忽略，继续等待
    - Esc 取消返回 None
    """
    result: dict = {}
    done = threading.Event()
    held = set()

    def on_click(x, y, button, pressed):
        if not pressed or button not in (mouse.Button.left, mouse.Button.right,
                                         mouse.Button.middle):
            return
        result["pt"] = (int(x), int(y))
        result["button"] = button.name
        done.set()
        return False

    def on_press(key):
        if key == keyboard.Key.esc:
            result["cancel"] = True
            done.set()
            return False
        vk = _vk_of(key)
        if not vk:
            return
        if vk in _MODIFIER_VKS:
            held.add(_MOD_CANON[vk])
            return  # 修饰键：记录但不结束
        if vk in _LOCK_VKS:
            return
        result["key"] = key
        result["vk"] = vk
        result["mods"] = sorted(held)
        done.set()
        return False

    def on_release(key):
        vk = _vk_of(key)
        if vk in _MODIFIER_VKS:
            held.discard(_MOD_CANON[vk])

    ov = _Overlay("◎ 拾取：左键/右键/中键点击目标位置 或 按下按键/组合键  ·  Esc 取消")
    ml = mouse.Listener(on_click=on_click)
    kl = keyboard.Listener(on_press=on_press, on_release=on_release)
    ml.start(); kl.start()
    try:
        _wait(done, ov)
    finally:
        ml.stop(); kl.stop(); ov.close()

    if result.get("cancel"):
        return None
    if "pt" in result:
        return _click_node_at(result["pt"][0], result["pt"][1],
                              result.get("button", "left"))
    if "key" in result:
        vk = result["vk"]
        mods = result.get("mods", [])
        name = _combo_label(mods, _key_label(result["key"], vk))
        return {"kind": "key", "vk": vk, "key_name": name, "mods": mods}
    return None


