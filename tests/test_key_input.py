# -*- coding: utf-8 -*-
"""按键注入结构（不真正发键）：确保“一次组合键 = 一次按下组 + 一次抬起组”。"""
import ctypes
import unittest

from autotrigger import winutils


class KeyInputTest(unittest.TestCase):
    def test_input_struct_size_64bit(self):
        # 64 位下 INPUT 必须是 40 字节，否则 SendInput 会失败/错位
        self.assertEqual(ctypes.sizeof(winutils._INPUT), 40)

    def test_scan_codes(self):
        self.assertEqual(winutils._u32.MapVirtualKeyW(37, 0), 0x4B)  # Left
        self.assertEqual(winutils._u32.MapVirtualKeyW(39, 0), 0x4D)  # Right

    def test_arrow_has_extended_flag(self):
        left = winutils._mk_key_input(37, False)
        self.assertTrue(left.u.ki.dwFlags & winutils._KEYEVENTF_EXTENDEDKEY)
        right = winutils._mk_key_input(39, False)
        self.assertTrue(right.u.ki.dwFlags & winutils._KEYEVENTF_EXTENDEDKEY)

    def test_modifier_not_extended(self):
        ctrl = winutils._mk_key_input(17, False)
        self.assertFalse(ctrl.u.ki.dwFlags & winutils._KEYEVENTF_EXTENDEDKEY)

    def test_chord_event_counts(self):
        # 模拟 send_key_chord 的构造逻辑（不调用 SendInput）
        mods, vk = [17, 91], 37
        downs = [winutils._mk_key_input(m, False) for m in mods] + [winutils._mk_key_input(vk, False)]
        ups = [winutils._mk_key_input(vk, True)] + [winutils._mk_key_input(m, True) for m in reversed(mods)]
        self.assertEqual(len(downs), 3)
        self.assertEqual(len(ups), 3)
        # 抬起组都带 KEYUP
        self.assertTrue(all(x.u.ki.dwFlags & winutils._KEYEVENTF_KEYUP for x in ups))
        self.assertFalse(any(x.u.ki.dwFlags & winutils._KEYEVENTF_KEYUP for x in downs))


if __name__ == "__main__":
    unittest.main()
