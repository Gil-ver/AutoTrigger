# -*- coding: utf-8 -*-
"""回归测试：项目加载不再内联截图，改由 get_images 按需取。

背景：DOAXVV 曾把 467 个节点的 base64 一次性塞进 payload（35 MB），
载入/保存/撤销都要反复序列化。这里断言：
  1) load 的 payload 不再含 image_data；
  2) get_images 只返回请求的节点，按图片文件名去重（共享文件 → 同一 dataURL）。
"""
import base64
import json
import os
import tempfile
import unittest

from autotrigger import storage


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)


class LazyImageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="at_img_")
        self._old = storage.PROJECTS_DIR
        storage.PROJECTS_DIR = self.tmp
        root = os.path.join(self.tmp, "P")
        _write(os.path.join(root, "project.json"), {
            "storage_version": 2, "name": "P",
            "flow_dirs": {"f1": "F1"}, "flow_order": ["f1"],
        })
        # n1 / n2 共用同一张图；n3 没有图
        _write(os.path.join(root, "nodes", "n1.json"),
               {"id": "n1", "type": "left_click", "image": "shared.png"})
        _write(os.path.join(root, "nodes", "n2.json"),
               {"id": "n2", "type": "left_click", "image": "shared.png"})
        _write(os.path.join(root, "nodes", "n3.json"),
               {"id": "n3", "type": "left_click"})
        _write(os.path.join(root, "flows", "F1", "flow.json"), {
            "id": "f1", "name": "F1",
            "steps": [{"kind": "node", "node_id": "n1"},
                      {"kind": "node", "node_id": "n2"},
                      {"kind": "node", "node_id": "n3"}],
        })
        img = os.path.join(root, "images", "shared.png")
        os.makedirs(os.path.dirname(img), exist_ok=True)
        with open(img, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\nFAKE")

    def tearDown(self):
        storage.PROJECTS_DIR = self._old

    def test_payload_and_get_images(self):
        from autotrigger.web_app import Api
        api = Api()
        api.project_folder = "P"
        api.project = storage.load_project("P")
        self.assertIsNotNone(api.project)

        data = api._project_payload()
        self.assertEqual(len(data["nodes"]), 3)
        for n in data["nodes"]:
            self.assertNotIn("image_data", n)

        urls = api.get_images(["n1", "n2", "n3", "nope"])
        self.assertIn("n1", urls)
        self.assertIn("n2", urls)
        self.assertNotIn("n3", urls)       # 没图
        self.assertNotIn("nope", urls)     # 不存在
        self.assertEqual(urls["n1"], urls["n2"])   # 同一文件只编码一次
        self.assertTrue(urls["n1"].startswith("data:image/png;base64,"))
        expected = base64.b64encode(b"\x89PNG\r\n\x1a\nFAKE").decode("ascii")
        self.assertEqual(urls["n1"], "data:image/png;base64," + expected)


if __name__ == "__main__":
    unittest.main()
