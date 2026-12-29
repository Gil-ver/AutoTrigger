# -*- coding: utf-8 -*-
"""录制时“双击合并”的判定。"""
import unittest

from autotrigger import recorder


class DoubleClickTest(unittest.TestCase):
    def setUp(self):
        self.ms = recorder._dbl_click_ms()
        self.tx, self.ty = recorder._dbl_click_tol()
        self.t = 100.0
        self.prev = {"t": self.t, "x": 500, "y": 300, "idx": 0}

    def _is(self, dt, x=500, y=300, prev=True):
        return recorder._is_double_click(
            self.prev if prev else None, self.t + dt, x, y,
            self.ms, self.tx, self.ty)

    def test_no_prev(self):
        self.assertFalse(self._is(0.1, prev=False))

    def test_human_typical(self):
        self.assertTrue(self._is(0.18))   # ~180ms 真人双击均值
        self.assertTrue(self._is(0.224))  # 95 分位

    def test_edge_and_over(self):
        self.assertTrue(self._is(self.ms / 1000.0))
        self.assertFalse(self._is(self.ms / 1000.0 + 0.05))

    def test_position_tolerance(self):
        self.assertTrue(self._is(0.15, x=500 + self.tx, y=300 + self.ty))
        self.assertFalse(self._is(0.15, x=500 + self.tx + 1, y=300))


if __name__ == "__main__":
    unittest.main()
