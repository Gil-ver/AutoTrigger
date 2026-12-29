# -*- coding: utf-8 -*-
"""虚拟桌面“一次组合键切几个桌面”诊断（手动运行；自恢复）。

为什么要单独做：验证“Windows/壳层对一次 Win+Ctrl+方向键 到底切 1 个还是 2 个”
必须真的切换虚拟桌面。本脚本会临时切换，但会**尝试切回原桌面**。

用法：
    python tools\\desktop_switch_diag.py
    python tools\\desktop_switch_diag.py --dir left

原理：用一个“探针窗口”（默认取当前前台窗口）配合
IVirtualDesktopManager.IsWindowOnCurrentVirtualDesktop 判断当前是否已离开它的桌面；
发一次组合键后，再逐个发反方向，数几次回到原桌面 = 正向一次切了几个桌面。
"""
from __future__ import annotations

import argparse
import sys
import time

from autotrigger import winutils

VK_RIGHT = 39
VK_LEFT = 37
MODS = [17, 91]   # Ctrl + Win


def probe(hwnd):
    return winutils.is_window_on_current_desktop(hwnd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", choices=["right", "left"], default="right")
    args = ap.parse_args()

    hwnd = winutils.get_foreground_window()
    if not hwnd:
        print("拿不到前台窗口，无法诊断")
        return 2
    on0 = probe(hwnd)
    if on0 is None:
        print("系统不支持 IsWindowOnCurrentVirtualDesktop，无法诊断")
        return 2
    if on0 is False:
        print("请先让前台窗口位于你当前所在的桌面，再运行本诊断。")
        return 2

    fwd, back = (VK_RIGHT, VK_LEFT) if args.dir == "right" else (VK_LEFT, VK_RIGHT)
    print(f"诊断开始：探针窗口={hwnd}，先向 {'右' if args.dir == 'right' else '左'} 发一次…")
    time.sleep(0.3)

    winutils.send_key_chord(MODS, fwd, 60)
    time.sleep(0.8)   # 等桌面切换动画
    moved = probe(hwnd) is False
    if not moved:
        print("这次组合键没有切换桌面（可能已在最边上的桌面）。可换 --dir 另一方向重试。")
        return 0

    # 反方向逐个切回，数几次回到原桌面
    steps = 0
    while steps < 10:
        winutils.send_key_chord(MODS, back, 60)
        steps += 1
        time.sleep(0.6)
        if probe(hwnd) is not False:
            break
    if probe(hwnd) is False:
        print("未能自动切回原桌面，请手动切回。")
        return 1

    print(f"结果：一次组合键移动了 {steps} 个桌面（反方向用了 {steps} 次回到原点）。")
    if steps == 1:
        print("=> 正常：一次只切一个桌面。")
    else:
        print("=> 异常：一次切了多个桌面（这就是“跳两个/三个桌面”的系统侧原因）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
