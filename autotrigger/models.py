# -*- coding: utf-8 -*-
"""数据模型（n8n 式）：

项目(Project)
├── 节点库 nodes[]：拾取的屏幕位置/按键，可被任意功能复用
└── 功能 flows[]：流程 = 节点引用 + 等待块 的有序序列，从上到下执行

所有位置坐标以「参考区域中心原点」像素 (cx, cy) 存储：原点在区域中心，
x 右正左负、y 上正下负。回放时只按宽度等比缩放（见 coord.py），便于跨
分辨率分享脚本。
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field, asdict
from typing import List, Optional, Any

_id_counter = itertools.count(1)


def new_id(prefix: str = "id") -> str:
    return f"{prefix}_{next(_id_counter)}"


class NodeType:
    LEFT_CLICK = "left_click"
    LEFT_DOUBLE = "left_double"
    RIGHT_CLICK = "right_click"
    MIDDLE_CLICK = "middle_click"
    SCROLL_UP = "scroll_up"
    SCROLL_DOWN = "scroll_down"
    KEY_PRESS = "key_press"

    MOUSE_TYPES = {LEFT_CLICK, LEFT_DOUBLE, RIGHT_CLICK, MIDDLE_CLICK,
                   SCROLL_UP, SCROLL_DOWN}
    # 需要移动到目标位置但不点击的类型（滚轮滚动）
    SCROLL_TYPES = {SCROLL_UP, SCROLL_DOWN}

    LABELS = {
        LEFT_CLICK: "左键点击",
        LEFT_DOUBLE: "左键双击",
        RIGHT_CLICK: "右键点击",
        MIDDLE_CLICK: "中键点击",
        SCROLL_UP: "滚轮上滚",
        SCROLL_DOWN: "滚轮下滚",
        KEY_PRESS: "键盘按键",
    }


@dataclass
class BezierConfig:
    enabled: bool = True
    curvature: float = 1.0
    steps_min: int = 18
    steps_max: int = 35
    overshoot_chance: float = 0.15
    overshoot_amount: float = 0.06

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Optional[dict]) -> "BezierConfig":
        if not d:
            return cls()
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Node:
    """节点库中的一个可复用节点：屏幕位置（或按键）+ 拟人参数。"""
    name: str = ""
    type: str = NodeType.LEFT_CLICK
    cx: int = 0   # 中心原点 x 像素（右正左负，相对参考区域中心）
    cy: int = 0   # 中心原点 y 像素（上正下负，相对参考区域中心）
    ref_width: int = 1920
    ref_height: int = 1080
    image: str = ""

    delay_min: int = 300
    delay_max: int = 800
    offset_x_min: int = -3
    offset_x_max: int = 3
    offset_y_min: int = -3
    offset_y_max: int = 3
    hold_min: int = 40
    hold_max: int = 120

    jitter_radius: int = 10     # 圆内随机抖动半径 px（参考分辨率，回放随客户区等比缩放）
    repeat_count: int = 0       # 额外重复点击次数（实际点击 1+N，每次重新移动+抖动）
    repeat_interval: int = 500  # 重复点击之间的基准间隔 ms
    repeat_jitter: int = 150    # 重复间隔的 ±随机 ms（实际 uniform(基准±偏移)）

    vk: int = 0
    key_name: str = ""
    mods: List[int] = field(default_factory=list)  # 组合键修饰键 vk（ctrl/alt/shift/win）

    bezier: BezierConfig = field(default_factory=BezierConfig)
    in_library: bool = True       # 是否显示在节点库（录制生成的节点为 False，仅供流程引用）
    id: str = field(default_factory=lambda: new_id("node"))

    @property
    def is_mouse(self) -> bool:
        return self.type in NodeType.MOUSE_TYPES

    def to_dict(self) -> dict:
        d = asdict(self)
        d["bezier"] = self.bezier.to_dict()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Node":
        d = dict(d)
        saved_id = d.get("id")
        d["bezier"] = BezierConfig.from_dict(d.get("bezier"))
        # 旧存档兼容：无 jitter_radius 时，从旧的矩形 offset_* 字段绝对值最大值推算
        if "jitter_radius" not in d:
            r = max(abs(int(d.get(k, 0) or 0)) for k in
                    ("offset_x_min", "offset_x_max", "offset_y_min", "offset_y_max"))
            d["jitter_radius"] = r if r > 0 else 10
        d = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        obj = cls(**d)
        if saved_id:
            obj.id = saved_id
        return obj


@dataclass
class Step:
    """流程中的一步：节点引用（kind='node'）或等待块（kind='wait'）。"""
    kind: str = "node"            # 'node' | 'wait'
    node_id: str = ""             # kind='node' 时引用的节点 id
    wait_min: int = 500           # kind='wait' 时的随机等待 ms
    wait_max: int = 1500
    id: str = field(default_factory=lambda: new_id("step"))

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Step":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Flow:
    """功能：从上到下顺序执行的步骤序列。"""
    name: str = "新功能"
    steps: List[Step] = field(default_factory=list)
    jitter_px: int = 0          # 随机点击偏移范围 px（0=用各节点自身偏移）
    repeat_count: int = 0       # 额外重复点击次数（0=只点一次）
    bezier_on: bool = True      # 随机轨迹开关（含第一个鼠标节点）
    bezier_chaos: float = 0.35  # 轨迹混乱率/曲率，越大越曲折
    id: str = field(default_factory=lambda: new_id("flow"))

    def to_dict(self) -> dict:
        return {"name": self.name, "id": self.id,
                "jitter_px": self.jitter_px,
                "repeat_count": self.repeat_count,
                "bezier_on": self.bezier_on,
                "bezier_chaos": self.bezier_chaos,
                "steps": [s.to_dict() for s in self.steps]}

    @classmethod
    def from_dict(cls, d: dict) -> "Flow":
        obj = cls(
            name=d.get("name", "新功能"),
            id=d.get("id", new_id("flow")),
            jitter_px=int(d.get("jitter_px", 0) or 0),
            repeat_count=int(d.get("repeat_count", 0) or 0),
            bezier_on=bool(d.get("bezier_on", True)),
            bezier_chaos=float(d.get("bezier_chaos", 0.35) or 0.35),
        )
        obj.steps = [Step.from_dict(s) for s in d.get("steps", [])]
        return obj


@dataclass
class Project:
    """项目（一个游戏/应用）。"""
    name: str = "新项目"
    window_title: str = ""        # 拾取时自动绑定
    process_name: str = ""
    ref_width: int = 1920
    ref_height: int = 1080
    nodes: List[Node] = field(default_factory=list)
    flows: List[Flow] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "window_title": self.window_title,
            "process_name": self.process_name,
            "ref_width": self.ref_width,
            "ref_height": self.ref_height,
            "nodes": [n.to_dict() for n in self.nodes],
            "flows": [f.to_dict() for f in self.flows],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Project":
        obj = cls(
            name=d.get("name", "新项目"),
            window_title=d.get("window_title", ""),
            process_name=d.get("process_name", ""),
            ref_width=d.get("ref_width", 1920),
            ref_height=d.get("ref_height", 1080),
        )
        obj.nodes = [Node.from_dict(n) for n in d.get("nodes", [])]
        obj.flows = [Flow.from_dict(f) for f in d.get("flows", [])]
        return obj

    def get_node(self, node_id: str) -> Optional[Node]:
        return next((n for n in self.nodes if n.id == node_id), None)

