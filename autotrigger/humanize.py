# -*- coding: utf-8 -*-
"""拟人化引擎：随机延迟、坐标抖动、按住时长、贝塞尔曲线轨迹。"""
from __future__ import annotations

import random
import time
import math
from typing import Tuple, List

from .models import Node, BezierConfig
from . import coord


def rand_between(lo: int, hi: int) -> int:
    if hi < lo:
        lo, hi = hi, lo
    return random.randint(lo, hi)


def rand_delay(node: Node) -> int:
    return rand_between(node.delay_min, node.delay_max)


def rand_hold(node: Node) -> int:
    return max(1, rand_between(node.hold_min, node.hold_max))


def _disk_offset_ref(radius: float) -> Tuple[float, float]:
    """在半径 radius（参考像素）的圆内均匀取一个偏移，返回参考像素 (dx, dy)。

    角度均匀、距离用 sqrt(均匀) 保证圆内面积均匀（而非中心密边缘疏）。
    横纵同一半径，缩放后仍是正圆。
    """
    if radius <= 0:
        return 0.0, 0.0
    ang = random.uniform(0.0, 2.0 * math.pi)
    dist = radius * math.sqrt(random.random())
    return math.cos(ang) * dist, math.sin(ang) * dist


def jittered_screen_point(node: Node, radius_px: float,
                          left: int, top: int, area_w: int, area_h: int,
                          ) -> Tuple[int, int]:
    """节点中心坐标 + 圆内抖动 -> 实际区域上的屏幕绝对像素点。

    radius_px 为「参考像素」半径（节点自身 jitter_radius 或功能级 jitter_px）；
    偏移先在中心参考像素系内取，再与节点坐标一起按宽度比 s 等比缩放，
    横纵一致、抖动保持正圆。横向钳制在区域内，纵向不钳制（宽高比不符时
    可能偏出画面，按设计不补偿）。
    """
    s = coord.scale_for(area_w, node.ref_width)
    dx, dy = _disk_offset_ref(float(radius_px or 0))
    cx = float(node.cx) + dx
    cy = float(node.cy) + dy
    sx = left + area_w // 2 + round(cx * s)
    sy = top + area_h // 2 - round(cy * s)
    sx = min(left + area_w - 1, max(left, sx))
    return sx, sy


def _cubic(p0, p1, p2, p3, t):
    mt = 1 - t
    x = mt**3*p0[0] + 3*mt**2*t*p1[0] + 3*mt*t**2*p2[0] + t**3*p3[0]
    y = mt**3*p0[1] + 3*mt**2*t*p1[1] + 3*mt*t**2*p2[1] + t**3*p3[1]
    return (x, y)


def bezier_path(start: Tuple[int, int], end: Tuple[int, int],
                cfg: BezierConfig) -> List[Tuple[int, int]]:
    """生成从 start 到 end 的拟人化移动路径（屏幕绝对坐标点序列）。"""
    x0, y0 = start
    x3, y3 = end
    dx, dy = x3 - x0, y3 - y0
    dist = math.hypot(dx, dy)
    if dist < 1:
        return [(x3, y3)]

    target = (x3, y3)
    if dist > 30 and random.random() < cfg.overshoot_chance:
        nx, ny = dx / dist, dy / dist
        target = (x3 + nx * dist * cfg.overshoot_amount,
                  y3 + ny * dist * cfg.overshoot_amount)

    tx, ty = target
    px, py = -dy / dist, dx / dist
    bend = max(1.0, dist * 0.35) * cfg.curvature

    c1 = (x0 + (tx - x0) * 0.3 + px * bend * random.uniform(-1, 1),
          y0 + (ty - y0) * 0.3 + py * bend * random.uniform(-1, 1))
    c2 = (x0 + (tx - x0) * 0.7 + px * bend * random.uniform(-0.6, 0.6),
          y0 + (ty - y0) * 0.7 + py * bend * random.uniform(-0.6, 0.6))

    steps = random.randint(cfg.steps_min, cfg.steps_max)
    points = []
    for i in range(1, steps + 1):
        t = i / steps
        te = 0.5 - 0.5 * math.cos(math.pi * t)   # ease-in-out
        points.append(_cubic((x0, y0), c1, c2, (tx, ty), te))

    if target != (x3, y3):
        back = max(4, steps // 4)
        bx0, by0 = points[-1]
        for i in range(1, back + 1):
            t = i / back
            te = 0.5 - 0.5 * math.cos(math.pi * t)
            points.append((bx0 + (x3 - bx0) * te, by0 + (y3 - by0) * te))

    return [(int(round(x)), int(round(y))) for x, y in points]
