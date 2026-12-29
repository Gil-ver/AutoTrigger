# -*- coding: utf-8 -*-
"""控制口 nodes：原始 wire 的 flow_id 与 CLI --flow 必须返回同一批节点。"""
import json
import os
import tempfile
import unittest

from autotrigger import control, storage


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


class NodesDispatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="at_disp_")
        self._old = storage.PROJECTS_DIR
        storage.PROJECTS_DIR = self.tmp
        root = os.path.join(self.tmp, "P")
        _write(os.path.join(root, "project.json"), {
            "storage_version": 2, "name": "P",
            "flow_dirs": {"f1": "F1"}, "flow_order": ["f1"],
        })
        _write(os.path.join(root, "nodes", "lib.json"),
               {"id": "lib", "type": "left_click", "in_library": True})
        _write(os.path.join(root, "flows", "F1", "flow.json"), {
            "id": "f1", "name": "F1",
            "steps": [{"kind": "node", "node_id": "priv"}],
        })
        _write(os.path.join(root, "flows", "F1", "nodes", "priv.json"),
               {"id": "priv", "type": "left_click", "in_library": False})

    def tearDown(self):
        storage.PROJECTS_DIR = self._old

    def test_flow_id_and_aliases_agree(self):
        from autotrigger.web_app import Api
        api = Api()
        api.project_folder = "P"
        api.project = storage.load_project("P")

        # 不带 flow：只列节点库
        lib = control._dispatch(api, "nodes", {})
        self.assertTrue(lib["ok"])
        self.assertEqual({n["id"] for n in lib["nodes"]}, {"lib"})

        # 三种写法都必须返回该功能的私有节点（与 CLI --flow 一致）
        for args in ({"flow_id": "f1"}, {"flow": "f1"}, {"--flow": "f1"}):
            r = control._dispatch(api, "nodes", args)
            self.assertTrue(r["ok"], args)
            self.assertEqual({n["id"] for n in r["nodes"]}, {"priv"}, args)

        bad = control._dispatch(api, "nodes", {"flow_id": "nope"})
        self.assertFalse(bad["ok"])


if __name__ == "__main__":
    unittest.main()
