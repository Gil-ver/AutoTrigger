# -*- coding: utf-8 -*-
"""回归测试：保存时绝不能删掉“仍被流程引用”的节点文件。

背景：曾发生「大量节点被永久删除 / 引用丢失」——根因之一是某一时刻前端内存里的
project.nodes 少了一批本地节点，随后保存触发孤儿清理，把磁盘上的节点文件删光。
这里断言：
  1) 流程步骤引用、但本次 project.nodes 未包含的节点文件 → 必须保留；
  2) 真正没被引用、也不在 project.nodes 里的孤儿节点 → 只是移到 .trash，不永久删。
"""
import json
import os
import tempfile
import unittest

from autotrigger import storage
from autotrigger.models import Project, Flow, Step


class SafePruneTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="at_prune_")
        self._old_projects_dir = storage.PROJECTS_DIR
        self._old_load = storage.load_settings
        self._old_save = storage.save_settings
        storage.PROJECTS_DIR = self.tmp
        storage.load_settings = lambda: {}
        storage.save_settings = lambda s: None

    def tearDown(self):
        storage.PROJECTS_DIR = self._old_projects_dir
        storage.load_settings = self._old_load
        storage.save_settings = self._old_save

    def _write_json(self, path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    def test_referenced_node_survives_prune(self):
        root = os.path.join(self.tmp, "P")
        # 磁盘上：一个被引用的节点 + 一个孤儿节点
        self._write_json(os.path.join(root, "nodes", "ref.json"),
                         {"id": "ref", "type": "left_click", "name": "被引用"})
        self._write_json(os.path.join(root, "nodes", "orphan.json"),
                         {"id": "orphan", "type": "left_click", "name": "孤儿"})
        self._write_json(os.path.join(root, "project.json"), {
            "storage_version": 2, "name": "P",
            "flow_dirs": {"f1": "F1"}, "flow_order": ["f1"],
        })
        self._write_json(os.path.join(root, "flows", "F1", "flow.json"), {
            "id": "f1", "name": "F1", "steps": [{"kind": "node", "node_id": "ref"}],
        })

        # 本次保存的 project：nodes 里“两个都没了”（模拟前端内存丢失），
        # 但流程步骤仍引用 ref。
        proj = Project(name="P")
        f = Flow(name="F1")
        f.id = "f1"
        f.steps = [Step(kind="node", node_id="ref")]
        proj.flows = [f]
        proj.nodes = []
        storage.save_project(proj)

        self.assertTrue(os.path.isfile(os.path.join(root, "nodes", "ref.json")),
                        "仍被流程引用的节点文件被误删了")
        self.assertFalse(os.path.isfile(os.path.join(root, "nodes", "orphan.json")),
                         "孤儿节点应被移走")
        # 孤儿应进 .trash（可恢复），而不是永久消失
        trash_hits = []
        for dp, _, fns in os.walk(os.path.join(root, ".trash")):
            trash_hits += [os.path.join(dp, fn) for fn in fns if fn == "orphan.json"]
        self.assertTrue(trash_hits, "孤儿节点应被移到 .trash 以便恢复")


if __name__ == "__main__":
    unittest.main()
