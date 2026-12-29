# -*- coding: utf-8 -*-
"""中心原点坐标系换算（跨分辨率分享脚本用）。

节点坐标 (cx, cy) 以「录制参考区域」的像素表示，原点在区域正中心：
  x 轴：向右为正、向左为负
  y 轴：向上为正、向下为负（数学笛卡尔方向；与 Windows 屏幕坐标 y 向下相反）

例：3840x2160 区域，几何中心为 (0,0)，右下角为 (+1920, -1080)。

跨分辨率回放时只按「宽度」推导唯一缩放比 s = 新区域宽 / 参考宽，横、纵
位移都乘同一个 s（各向同性，抖动圆不被拉扁、轨迹不变形）。当新区域宽高比
与录制时不同，纵向落点会按宽度比例走、可能偏出画面——不做补偿、不加黑边。

奇数宽高：中心用整除 //2，缩放后的落点用 round 取整。
"""
from __future__ import annotations

from typing import Tuple


def to_center(x: int, y: int, left: int, top: int,
              w: int, h: int) -> Tuple[int, int]:
    """屏幕绝对像素 (x, y) -> 区域中心原点像素 (cx, cy)。

    cx 右正左负；cy 上正下负（故相对屏幕 y 取反）。
    """
    cx = int(x) - (int(left) + int(w) // 2)
    cy = (int(top) + int(h) // 2) - int(y)
    return cx, cy


def scale_for(area_w: int, ref_w: int) -> float:
    """唯一缩放比：只由宽度推导（横纵通用）。"""
    return int(area_w) / max(1, int(ref_w))


def to_screen(cx, cy, left: int, top: int, w: int, h: int,
              ref_w: int) -> Tuple[int, int]:
    """中心原点像素 (cx, cy) -> 新区域上的屏幕绝对像素 (sx, sy)。

    横纵都乘宽度缩放比 s；sy 把数学坐标的 y 翻转回屏幕方向（向下为正）。
    """
    s = scale_for(w, ref_w)
    sx = int(left) + int(w) // 2 + round(float(cx) * s)
    sy = int(top) + int(h) // 2 - round(float(cy) * s)
    return sx, sy
