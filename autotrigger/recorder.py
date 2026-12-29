# -*- coding: utf-8 -*-
"""录制器：监听鼠标点击与键盘按键，输出 AutoTrigger 自己的动作序列。

- 用 pynput 全局监听（独立第三方库，与任何外部脚本格式无关）。
- 只记录"动作落点 / 按键"，不记录鼠标移动轨迹——轨迹在回放时由
  humanize.bezier_path 随机生成，每次运行都不一样。
- 输出统一动作 dict 列表，由前端转换为 Node / Step（n8n 式模型），
  不读写任何外部脚本格式。
- F10 结束录制，Esc 取消。

阻塞式 API（在后台线程中调用，pywebview 桥接负责隐藏/恢复主窗）：
  record() -> dict | None
    正常返回 {"actions": [...], "window_title": str, "ref_w": int, "ref_h": int}
    Esc 取消返回 None。
"""
from __future__ import annotations

import base64
import ctypes
import io
import time
import itertools
import threading
from typing import Optional

from pynput import mouse, keyboard
from PIL import ImageGrab

from . import winutils
from .picker import OVL_ACCENT, OVL_DANGER, _Overlay  # 复用置顶提示浮条

_img_counter = itertools.count(1)

# 点击截图边长基准见 winutils.click_shot_half()（录制与拾取共用同一比例：
# 3840 宽屏幕下 300px，其它分辨率按主屏横向分辨率连续线性缩放）。
def _shot_half_px() -> int:
    """当前主屏下点击截图的半边长（像素，至少 1）。"""
    return winutils.click_shot_half()


# 修饰键 vk -> 名称（用于组合键显示）；通用码与左右变体都归并到同一名称
_MODIFIER_VK = {
    16: "shift",                          # VK_SHIFT（通用）
    17: "ctrl",                           # VK_CONTROL（通用）
    18: "alt",                            # VK_MENU（通用 Alt）
    160: "shift", 161: "shift",           # VK_LSHIFT / VK_RSHIFT
    162: "ctrl", 163: "ctrl",             # VK_LCONTROL / VK_RCONTROL
    164: "alt", 165: "alt",               # VK_LMENU / VK_RMENU
    91: "win", 92: "win",                 # VK_LWIN / VK_RWIN
}
# 修饰键名称 -> 回放用代表 vk
_MOD_NAME_VK = {"ctrl": 162, "alt": 164, "shift": 160, "win": 91}
_MOD_ORDER = {"ctrl": 0, "alt": 1, "shift": 2, "win": 3}

_CLICK_TYPE = {
    mouse.Button.left: "left_click",
    mouse.Button.right: "right_click",
    mouse.Button.middle: "middle_click",
}


def _dbl_click_ms() -> int:
    """系统双击时间阈值（毫秒）：取不到就用 500（Windows 默认）。

    ★win32api 未暴露 GetDoubleClickTime，直接走 user32。
    """
    try:
        v = int(ctypes.windll.user32.GetDoubleClickTime())
        return v if v > 0 else 500
    except Exception:
        return 500


def _dbl_click_tol() -> tuple:
    """双击位置容差 (tol_x, tol_y)：系统双击矩形的一半，且至少 8px。

    ★系统默认 SM_CXDOUBLECLK/SM_CYDOUBLECLK = 4（即 ±2px）对手动操作过严，
      这里放宽到下限 8px，避免手抖几像素就漏判双击。
    """
    try:
        cx = int(ctypes.windll.user32.GetSystemMetrics(36))   # SM_CXDOUBLECLK
        cy = int(ctypes.windll.user32.GetSystemMetrics(37))   # SM_CYDOUBLECLK
        return max(cx // 2, 8), max(cy // 2, 8)
    except Exception:
        return 8, 8


def _is_double_click(prev: Optional[dict], now: float, x: int, y: int,
                     dbl_ms: int, tol_x: int, tol_y: int) -> bool:
    """本次左键按下是否与上一次左键按下构成双击。

    prev 为上一次左键按下的记录 {"t": 原始秒, "x", "y", "idx"}；None 表示无。
    时间用系统双击阈值，位置用放宽后的容差。
    """
    if not prev:
        return False
    if (now - prev["t"]) * 1000.0 > dbl_ms:
        return False
    return abs(x - prev["x"]) <= tol_x and abs(y - prev["y"]) <= tol_y


def _vk_of(key) -> int:
    """取 pynput 键的 Windows 虚拟键码（特殊键在 key.value.vk，普通键在 key.vk）。"""
    vk = getattr(key, "vk", None)
    if vk:
        return int(vk)
    val = getattr(key, "value", None)
    vvk = getattr(val, "vk", None)
    if vvk:
        return int(vvk)
    return 0


def _is_ignored_vk(vk: int) -> bool:
    """F1-F24(112-135)、多媒体/浏览器/启动键(166-185)、截屏(44)、Pause(19) 不录制。"""
    if 112 <= vk <= 135:      # F1..F24
        return True
    if 166 <= vk <= 185:      # 媒体播放/音量/浏览器/启动键
        return True
    if vk in (44, 19):        # PrintScreen / Pause-Break
        return True
    if vk in (20, 144, 145):  # CapsLock / NumLock / ScrollLock
        return True
    return False


def _key_label(key, vk: int) -> str:
    """生成主键显示名（字母取小写字符，特殊键用 pynput 名）。"""
    ch = getattr(key, "char", None)
    if ch and ch.isprintable() and ch != "\x00":
        return ch.lower()
    s = str(key).replace("Key.", "")
    return s if s and s != str(key) else f"vk{vk}"


def record() -> Optional[dict]:
    """录制鼠标点击 + 键盘按键。F10 结束，Esc 取消。"""
    actions = []
    lock = threading.Lock()
    done = threading.Event()
    flag = {"cancel": False}
    bound = {"hwnd": None}
    t0 = time.time()
    shot_half = _shot_half_px()   # 本次录制点击截图半边长（按主屏宽度等比）
    dbl_ms = _dbl_click_ms()      # 双击时间阈值（系统值，默认 500ms）
    tol_x, tol_y = _dbl_click_tol()   # 双击位置容差（放宽，至少 8px）
    last = {"left": None}         # 最近一次左键按下：{"t": 原始秒, "x", "y", "idx"}

    def add(act: dict) -> int:
        with lock:
            act["t"] = int((time.time() - t0) * 1000)
            actions.append(act)
            return len(actions) - 1

    def _bind_window():
        # 第一次操作时绑定前台窗口（此时用户明确在目标游戏窗口里操作）；
        # ★跳过桌面/任务栏外壳窗口（Progman 等），否则会把项目绑成 "Program Manager"。
        if bound["hwnd"] is None:
            try:
                h = winutils.get_foreground_window()
                if h and not winutils.is_shell_window(h):
                    bound["hwnd"] = h
            except Exception:
                bound["hwnd"] = None

    def on_click(x, y, button, pressed):
        if not pressed:
            return
        ntype = _CLICK_TYPE.get(button)
        if not ntype:
            return
        _bind_window()
        now = time.time()
        if button == mouse.Button.left:
            # 与上一次左键按下足够接近 → 判为双击：把上一条改写成 left_double，
            # 本次按下丢弃（不新增动作、不截图）。回放端会把 left_double 连点两下。
            prev = last["left"]
            if _is_double_click(prev, now, int(x), int(y), dbl_ms, tol_x, tol_y):
                with lock:
                    if prev and 0 <= prev["idx"] < len(actions):
                        actions[prev["idx"]]["type"] = "left_double"
                last["left"] = None
                return
        else:
            last["left"] = None   # 其它鼠标键打断双击序列
        img_name, img_b64 = "", ""
        try:
            img = ImageGrab.grab(bbox=(x - shot_half, y - shot_half,
                                       x + shot_half, y + shot_half),
                                 all_screens=True)
            img_name = f"rec_{next(_img_counter)}_{int(time.time())}.png"
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            img_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            pass
        # 点击时按住的修饰键（如 Ctrl+左键）→ 存 mods，回放时按住修饰键再点击
        mods = [_MOD_NAME_VK[m] for m in sorted(held_mods, key=lambda m: _MOD_ORDER[m])]
        idx = add({"kind": "click", "type": ntype, "x": int(x), "y": int(y),
                   "image_name": img_name, "image_b64": img_b64, "mods": mods})
        if button == mouse.Button.left:
            last["left"] = {"t": now, "x": int(x), "y": int(y), "idx": idx}

    def on_scroll(x, y, dx, dy):
        _bind_window()
        last["left"] = None   # 滚轮打断双击序列
        stype = "scroll_up" if dy > 0 else "scroll_down"
        add({"kind": "scroll", "type": stype, "x": int(x), "y": int(y)})

    held_mods = set()  # 当前按住的修饰键名（ctrl/alt/shift/win）

    def on_press(key):
        if key == keyboard.Key.esc:
            flag["cancel"] = True
            done.set()
            return False
        if key == keyboard.Key.f10:
            done.set()
            return False
        last["left"] = None   # 键盘输入打断双击序列
        vk = _vk_of(key)
        if not vk:
            return
        mname = _MODIFIER_VK.get(vk)
        if mname:
            held_mods.add(mname)   # 修饰键：只记状态，不单独成动作
            return
        if _is_ignored_vk(vk):     # F 键 / 多媒体键等：忽略
            return
        mods = sorted(held_mods, key=lambda m: _MOD_ORDER[m])
        label = "+".join(mods + [_key_label(key, vk)]) if mods else _key_label(key, vk)
        add({"kind": "key", "vk": vk, "key_name": label,
             "mods": [_MOD_NAME_VK[m] for m in mods]})

    def on_release(key):
        vk = _vk_of(key)
        mname = _MODIFIER_VK.get(vk)
        if mname:
            held_mods.discard(mname)

    # 顶部浮条：· 录制中（红字）  |  F10 完成  |  ESC 取消
    ov = _Overlay([("· 录制中", OVL_DANGER),
                   ("  |  F10 完成  |  ESC 取消", OVL_ACCENT)])
    ml = mouse.Listener(on_click=on_click, on_scroll=on_scroll)
    kl = keyboard.Listener(on_press=on_press, on_release=on_release)
    ml.start()
    kl.start()
    try:
        while not done.is_set():
            ov.pump()
            time.sleep(0.02)
    finally:
        ml.stop()
        kl.stop()
        ov.close()

    if flag["cancel"]:
        return None

    # ★坐标区域恒为「主屏矩形」（Windows 设置里指定的主显示器）：
    #   副屏与任何窗口客户区都不参与坐标，保证「录制区域 == 回放区域」。
    #   （此前按绑定窗口客户区取区域，一旦绑到桌面 Progman，回放就整体错位。）
    left, top, w, h = winutils.primary_monitor_rect()

    # 目标窗口标题仅用于「回放前把游戏切到前台」，不参与坐标；外壳窗口不绑定。
    hwnd = bound["hwnd"]
    title = ""
    try:
        if hwnd is None:
            hwnd = winutils.get_foreground_window()
        if hwnd and not winutils.is_shell_window(hwnd):
            title = winutils.get_window_title(hwnd)
    except Exception:
        title = ""

    # 点击/滚动的屏幕绝对坐标 -> 区域中心原点像素（与拾取一致，回放按宽度等比缩放）
    from . import coord
    out = []
    for a in actions:
        if a["kind"] in ("click", "scroll"):
            cx, cy = coord.to_center(a["x"], a["y"], left, top, w, h)
            item = {"kind": a["kind"], "type": a["type"], "cx": cx, "cy": cy, "t": a["t"]}
            if a["kind"] == "click":
                item.update({"image_name": a["image_name"], "image_b64": a["image_b64"],
                             "mods": a.get("mods", [])})
            out.append(item)
        else:
            out.append({"kind": "key", "vk": a["vk"], "key_name": a["key_name"],
                        "mods": a.get("mods", []), "t": a["t"]})

    return {"actions": out, "window_title": title, "ref_w": w, "ref_h": h}
