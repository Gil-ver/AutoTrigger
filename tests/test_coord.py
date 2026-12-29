# -*- coding: utf-8 -*-
import unittest

from autotrigger import coord


class CoordTest(unittest.TestCase):
    AREA = (0, 0, 3072, 1920)

    def test_roundtrip_same_resolution(self):
        l, t, w, h = self.AREA
        points = [(0, 0), (1, 1), (1536, 960), (3071, 1919), (500, 1500)]
        for x, y in points:
            cx, cy = coord.to_center(x, y, l, t, w, h)
            sx, sy = coord.to_screen(cx, cy, l, t, w, h, w)
            self.assertEqual((sx, sy), (x, y), f"roundtrip {x},{y}")

    def test_center_is_origin(self):
        l, t, w, h = self.AREA
        cx, cy = coord.to_center(w // 2, h // 2, l, t, w, h)
        self.assertEqual((cx, cy), (0, 0))

    def test_width_scaling(self):
        l, t, w, h = self.AREA
        # 参考宽 1920 → 当前宽 3072，s = 1.6
        sx, sy = coord.to_screen(100, 50, l, t, w, h, 1920)
        self.assertEqual(sx, l + w // 2 + round(100 * (w / 1920)))
        self.assertEqual(sy, t + h // 2 - round(50 * (w / 1920)))

    def test_y_is_flipped(self):
        l, t, w, h = self.AREA
        # 中心上方 100px（数学 y=+100）→ 屏幕 y = 中心 - 100
        _, sy = coord.to_screen(0, 100, l, t, w, h, w)
        self.assertEqual(sy, t + h // 2 - 100)


if __name__ == "__main__":
    unittest.main()
