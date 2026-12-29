# -*- coding: utf-8 -*-
"""间隔运行“按功能记忆”的数据校验。"""
import unittest

from autotrigger import storage


class IntervalConfigTest(unittest.TestCase):
    def test_defaults_and_rounds(self):
        s = storage._sanitize_intervals({
            "a": {"mode": "end", "seconds": 90, "jitter": 5},          # 缺 rounds → 0(∞)
            "b": {"mode": "start", "seconds": 60, "jitter": 0, "rounds": 3},
            "c": {"mode": "end", "seconds": 60, "jitter": 0, "rounds": -5},
            "d": {"mode": "end", "seconds": 60, "jitter": 0, "rounds": "x"},  # 坏 → 丢弃
            "e": {"mode": "end", "seconds": 60, "jitter": 0, "rounds": 9999999},
        })
        self.assertEqual(s["a"], {"mode": "end", "seconds": 90, "jitter": 5, "rounds": 0})
        self.assertEqual(s["b"]["rounds"], 3)
        self.assertEqual(s["c"]["rounds"], 0)
        self.assertNotIn("d", s)
        self.assertEqual(s["e"]["rounds"], 999999)

    def test_bad_mode_and_seconds(self):
        s = storage._sanitize_intervals({
            "a": {"mode": "bad", "seconds": 0, "jitter": -1},
        })
        self.assertEqual(s["a"], {"mode": "end", "seconds": 600,
                                  "jitter": 0, "rounds": 0})

    def test_non_dict(self):
        self.assertEqual(storage._sanitize_intervals(None), {})
        self.assertEqual(storage._sanitize_intervals([]), {})


if __name__ == "__main__":
    unittest.main()
