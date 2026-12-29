# -*- coding: utf-8 -*-
"""回归：流程第一个鼠标节点（以及间隔/循环每轮第一下）也要走贝塞尔轨迹。"""
import threading
import unittest
from unittest import mock

from autotrigger import executor
from autotrigger.models import Flow, Node, Project, Step


class FirstMoveBezierTest(unittest.TestCase):
    def _run(self, bezier_enabled: bool):
        node = Node(name="click", type="left_click")
        node.bezier.enabled = bezier_enabled
        project = Project(name="P", nodes=[node])
        flow = Flow(name="F", steps=[Step(kind="node", node_id=node.id)])
        ex = executor.Executor(project, flow, pause_event=threading.Event())
        # 只测移动逻辑：区域/等待/真实输入全部替换
        ex._resolve_area = lambda: (0, 0, 1920, 1080, None)
        ex._sleep = lambda ms: None
        ex._pause_wait = lambda: None
        calls = {"bezier": 0, "start": None, "moves": []}

        def fake_bezier(start, end, cfg):
            calls["bezier"] += 1
            calls["start"] = start
            return [end]

        with mock.patch.object(executor.humanize, "bezier_path", fake_bezier), \
             mock.patch.object(executor.humanize, "jittered_screen_point",
                               lambda *a, **k: (500, 400)), \
             mock.patch.object(executor.humanize, "rand_delay", lambda n: 0), \
             mock.patch.object(executor.humanize, "rand_hold", lambda n: 1), \
             mock.patch.object(executor.win32api, "GetCursorPos", lambda: (10, 20)), \
             mock.patch.object(executor, "_move_to",
                               lambda x, y: calls["moves"].append((x, y))), \
             mock.patch.object(executor, "_click", lambda *a, **k: None):
            ex.run()
        return calls

    def test_first_move_uses_bezier(self):
        calls = self._run(True)
        self.assertEqual(calls["bezier"], 1)
        self.assertEqual(calls["start"], (10, 20))   # 从当前真实鼠标位置出发
        self.assertEqual(calls["moves"], [(500, 400)])

    def test_disabled_bezier_still_jumps(self):
        calls = self._run(False)
        self.assertEqual(calls["bezier"], 0)
        self.assertEqual(calls["moves"], [(500, 400)])


if __name__ == "__main__":
    unittest.main()
