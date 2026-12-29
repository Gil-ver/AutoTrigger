# -*- coding: utf-8 -*-
"""CLI 自描述：describe 不依赖运行中的程序，且覆盖全部命令。"""
import contextlib
import io
import json
import unittest

from autotrigger.apidesc import describe_spec
from autotrigger.cli import build_parser, main


class DescribeTest(unittest.TestCase):
    def test_spec_covers_commands(self):
        spec = describe_spec()
        cmds = spec["commands"]
        for name in ("status", "projects", "flows", "nodes", "run",
                     "stop", "pause", "resume", "interval_start",
                     "interval_stop", "override", "override_list",
                     "override_clear", "log", "describe"):
            self.assertIn(name, cmds)
        # 关键语义必须写进规范（下一轮生效 / 不改存档）
        text = json.dumps(spec, ensure_ascii=False)
        self.assertIn("下一轮", text)
        self.assertIn("不修改保存的流程", text)
        json.dumps(spec)   # 必须是合法 JSON 结构

    def test_describe_without_running_app(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["describe"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["protocol"], 1)
        self.assertIn("override", data["commands"])

    def test_version(self):
        buf = io.StringIO()
        with self.assertRaises(SystemExit) as cm:
            with contextlib.redirect_stdout(buf):
                main(["--version"])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn("AutoTriggerCLI", buf.getvalue())

    def test_global_flags_before_or_after_subcommand(self):
        for argv in (["--json", "status"], ["status", "--json"]):
            args = build_parser().parse_args(argv)
            self.assertTrue(args.json, argv)
        for argv in (["--app-dir", "X", "nodes"],
                     ["nodes", "--app-dir", "X"]):
            args = build_parser().parse_args(argv)
            self.assertEqual(args.app_dir, "X", argv)

    def test_spec_documents_wire_args(self):
        cmds = describe_spec()["commands"]
        self.assertIsInstance(cmds["nodes"]["wire_args"]["flow_id"], str)
        self.assertIn("flow_id", cmds["override"]["wire_args"])
        self.assertIsInstance(cmds["override"]["wire_args"]["extra_wait_ms"], str)
        wire_text = json.dumps(describe_spec()["wire"], ensure_ascii=False)
        self.assertIn("flow_id", wire_text)


if __name__ == "__main__":
    unittest.main()
