# -*- coding: utf-8 -*-
"""CLI / 控制口的自描述规范（纯静态，不依赖运行中的 AutoTrigger）。

`AutoTriggerCLI.exe describe` 和 `python -m autotrigger.cli describe` 都输出本规范；
AI 会话只需要知道入口 exe，就能自己发现全部命令、参数与语义，不需要 README。
"""
from __future__ import annotations

import copy

PROTOCOL = 1

SPEC = {
    "name": "AutoTrigger control",
    "protocol": PROTOCOL,
    "summary": "本机自动化控制入口：只能查看状态、运行当前项目里已录制的流程、"
               "起停间隔/暂停，以及给下一轮临时加重复点击/等待；不能改坐标、"
               "不能编辑节点/项目、不能执行任意代码。",
    "entry": {
        "exe": "AutoTriggerCLI.exe（与 AutoTrigger.exe 放在同一目录）",
        "source": "python -m autotrigger.cli",
        "discovery": "直接运行 `describe` 得到本规范；`--help` 是给人看的简版。",
        "global_flags": {
            "--json": "输出机器可读 JSON（可放在子命令前或后）",
            "--app-dir <path>": "指定 AutoTrigger 目录（含 control.json；可放在子命令前或后）",
            "--version": "打印 CLI 版本",
        },
    },
    "prerequisite": [
        "AutoTrigger.exe 正在运行",
        "设置里已开启「允许外部程序控制（CLI 服务）」",
        "控制口只监听 127.0.0.1，用 control.json 里的随机令牌鉴权",
    ],
    "control_file": {
        "locations": [
            r"%LOCALAPPDATA%\AutoTrigger\control.json",
            r"<AutoTrigger.exe 所在目录>\control.json",
        ],
        "fields": {
            "port": "int，TCP 端口",
            "token": "str，随机十六进制令牌",
            "pid": "int，主程序进程 id",
            "started": "int，Unix 秒",
        },
        "note": "令牌每次启动主程序都会变；客户端每次调用前重新读取，别缓存。",
    },
    "wire": {
        "transport": "TCP 127.0.0.1:<port>，一行一个 JSON",
        "request": {"token": "<control.json.token>", "cmd": "<wire 命令>",
                    "args": {"...": "命令参数"}},
        "response_success": {"ok": True},
        "response_error": {"ok": False, "error": "<原因>"},
        "exit_codes": {"0": "成功", "1": "失败（ok=false、连接失败或参数错误）"},
        "args_note": "args 里使用各命令的 wire_args 键（例如 nodes 用 flow_id）；"
                     "没有 wire_args 的命令表示无参数。"
                     "CLI 的 --flow / --add-repeat / --extra-wait-min 只是便捷写法，"
                     "发送前会转成 wire_args 的键。",
        "examples": [
            {"token": "<token>", "cmd": "nodes", "args": {"flow_id": "<flowId>"}},
            {"token": "<token>", "cmd": "override",
             "args": {"flow_id": "<flowId>", "node_id": "<nodeId>",
                      "add_repeat": 10, "extra_wait_ms": 600000, "rounds": 1}},
            {"token": "<token>", "cmd": "status", "args": {}},
        ],
    },
    "commands": {
        "status": {
            "cli": "status", "wire": "status", "args": {},
            "desc": "运行状态：项目、running、interval/batch/loop、paused、待处理 override 数。",
        },
        "projects": {
            "cli": "projects", "wire": "projects", "args": {},
            "desc": "项目列表（folder + 显示名）。",
        },
        "flows": {
            "cli": "flows", "wire": "flows", "args": {},
            "desc": "当前项目的功能列表：id / name / steps 数。",
        },
        "nodes": {
            "cli": "nodes [--flow <flowId>]", "wire": "nodes",
            "args": {"--flow <flowId>": "可选；只看该功能引用的节点"},
            "wire_args": {"flow_id": "可选；功能 id"},
            "desc": "节点列表：id / name / type / vk / mods / repeat_count / in_library。"
                    "不含坐标和截图；不指定 flow_id 时只列节点库。",
        },
        "run": {
            "cli": "run <flowId>", "wire": "run",
            "args": {"flow_id": "位置参数，功能 id"},
            "wire_args": {"flow_id": "功能 id"},
            "desc": "运行一轮。会先停掉正在跑的间隔/批量/循环；立即返回，"
                    "用 status.running 轮询是否结束。",
        },
        "stop": {"cli": "stop", "wire": "stop", "args": {}, "desc": "停止当前运行。"},
        "pause": {"cli": "pause", "wire": "pause", "args": {}, "desc": "暂停当前运行。"},
        "resume": {"cli": "resume", "wire": "resume", "args": {}, "desc": "继续当前运行。"},
        "interval_start": {
            "cli": "interval-start <flowId> [--mode start|end] [--seconds N] "
                   "[--jitter N] [--rounds N]",
            "wire": "interval_start",
            "args": {
                "flow_id": "位置参数，功能 id",
                "--mode": "start=从本轮开始计时；end=本轮结束后计时（默认 end）",
                "--seconds": "间隔秒数（默认 600，最小 1）",
                "--jitter": "每轮额外随机 0~N 秒（默认 0）",
                "--rounds": "总轮数；0=无限（默认 0）",
            },
            "wire_args": {
                "flow_id": "功能 id",
                "mode": "start | end（默认 end）",
                "seconds": "间隔秒数（默认 600）",
                "jitter": "额外随机秒数（默认 0）",
                "rounds": "总轮数，0=无限（默认 0）",
            },
            "desc": "间隔运行：立即跑一轮，然后按 seconds(+jitter) 等待。",
        },
        "interval_stop": {"cli": "interval-stop", "wire": "interval_stop",
                          "args": {}, "desc": "停止间隔运行。"},
        "stealth": {"cli": "stealth", "wire": "stealth", "args": {},
                    "desc": "开启摸鱼遮罩（纯界面效果）。"},
        "override": {
            "cli": "override --flow <flowId> --node <nodeId> "
                   "[--add-repeat N] [--extra-wait-min M] [--rounds R]",
            "wire": "override",
            "args": {
                "--flow": "功能 id",
                "--node": "鼠标节点 id（key/scroll 节点不支持）",
                "--add-repeat": "给该节点增加多少次重复点击（默认 0，可为负）",
                "--extra-wait-min": "给该轮间隔增加多少分钟等待（默认 0，可为小数）",
                "--rounds": "这条介入持续几轮（默认 1）",
            },
            "wire_args": {
                "flow_id": "功能 id",
                "node_id": "鼠标节点 id（key/scroll 节点不支持）",
                "add_repeat": "增加多少次重复点击（默认 0，可为负）",
                "extra_wait_ms": "给该轮间隔增加多少毫秒等待（默认 0）",
                "rounds": "持续几轮（默认 1）",
            },
            "desc": "临时介入：在下一轮边界生效，用副本执行，不修改保存的流程；"
                    "跑完即失效。想改/取消先 override-clear。",
        },
        "override_list": {"cli": "override-list", "wire": "override_list",
                          "args": {}, "desc": "查看尚未消费的临时介入。"},
        "override_clear": {
            "cli": "override-clear [--flow <flowId>]", "wire": "override_clear",
            "args": {"--flow <flowId>": "可选；只清该功能的"},
            "wire_args": {"flow_id": "可选；只清该功能的"},
            "desc": "清空临时介入（不传 flow_id 则全部清）。",
        },
        "log": {
            "cli": "log [--n N]", "wire": "log",
            "args": {"--n": "返回最近 N 行（默认 50）"},
            "wire_args": {"n": "返回最近 N 行（默认 50）"},
            "desc": "最近日志。",
        },
        "describe": {
            "cli": "describe", "wire": "describe", "args": {},
            "desc": "输出本规范；不需要 AutoTrigger 运行。",
        },
    },
    "semantics": [
        "override 在下一轮间隔边界生效，只作用于临时副本，不修改保存的流程。",
        "override 的 add_repeat 增加目标鼠标节点的重复点击次数；extra_wait_ms 只加到间隔模式的轮后等待。",
        "多次 override 会叠加；要改先 override-clear，再发新的。",
        "run 会先停掉正在跑的间隔/批量/循环；run 立即返回，用 status.running 轮询完成。",
        "interval-start 立即跑一轮，然后等待；rounds=0 表示无限。",
        "nodes 不返回坐标/截图；不指定 --flow 时只列节点库。",
        "CLI 只能运行当前已打开项目里的流程；不能切换项目、不能编辑节点。",
        "describe 不需要 AutoTrigger 运行，也不需要 control.json。",
    ],
    "examples": [
        "AutoTriggerCLI.exe describe",
        "AutoTriggerCLI.exe status --json      # 也可写成 --json status",
        "AutoTriggerCLI.exe flows",
        "AutoTriggerCLI.exe nodes --flow <flowId>",
        "AutoTriggerCLI.exe override --flow <flowId> --node <nodeId> "
        "--add-repeat 10 --extra-wait-min 10 --rounds 1",
        "AutoTriggerCLI.exe override-list",
        "AutoTriggerCLI.exe interval-start <flowId> --seconds 600 --rounds 0",
    ],
}


def describe_spec() -> dict:
    """返回规范副本（调用方随意修改，不影响全局）。"""
    return copy.deepcopy(SPEC)
