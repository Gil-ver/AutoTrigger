# -*- coding: utf-8 -*-
"""执行器：按功能(Flow)的步骤序列回放，节点引用实时解析，带拟人化处理。

Qt 无关版本：threading.Thread + 回调（on_log/on_step/on_progress/
on_finished/on_failed），供 pywebview 桥接使用。
"""
from __future__ import annotations

import time
import random
import threading
from typing import Callable, Optional

import win32api
import win32con

from .models import Project, Flow, Node, NodeType
from . import humanize
from . import winutils


def _move_to(x: int, y: int):
    win32api.SetCursorPos((x, y))


def _mouse_down(button: str):
    flag = {"left": win32con.MOUSEEVENTF_LEFTDOWN,
            "right": win32con.MOUSEEVENTF_RIGHTDOWN,
            "middle": win32con.MOUSEEVENTF_MIDDLEDOWN}[button]
    win32api.mouse_event(flag, 0, 0, 0, 0)


def _mouse_up(button: str):
    flag = {"left": win32con.MOUSEEVENTF_LEFTUP,
            "right": win32con.MOUSEEVENTF_RIGHTUP,
            "middle": win32con.MOUSEEVENTF_MIDDLEUP}[button]
    win32api.mouse_event(flag, 0, 0, 0, 0)


def _click(button: str, hold_ms: int):
    _mouse_down(button)
    time.sleep(hold_ms / 1000.0)
    _mouse_up(button)


def _scroll(clicks: int):
    # clicks>0 上滚，<0 下滚；一格 = WHEEL_DELTA(120)
    win32api.mouse_event(win32con.MOUSEEVENTF_WHEEL, 0, 0, clicks * 120, 0)


# 贝塞尔轨迹到位后、点击/滚动前的稳定等待 ms。
# 内置规则（不给用户设定）：轨迹走完指针虽已到位，但游戏客户端的鼠标跟随 / 悬停判定
# 会慢一拍，此时立刻按下会点空——表现为「重复点击次数忽多忽少」。仅对「走了贝塞尔
# 轨迹」的节点生效；关掉贝塞尔的节点没有移动过程，不受影响。
MOVE_SETTLE_MS = 150


def _key_press(vk: int, hold_ms: int):
    win32api.keybd_event(vk, 0, 0, 0)
    time.sleep(hold_ms / 1000.0)
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)


def _key_down(vk: int):
    win32api.keybd_event(vk, 0, 0, 0)


def _key_up(vk: int):
    win32api.keybd_event(vk, 0, win32con.KEYEVENTF_KEYUP, 0)


def resolve_target_area(project: Project,
                        on_log: Optional[Callable[[str], None]] = None):
    """解析回放/预览的坐标区域：恒为「主屏矩形」（Windows 指定的主显示器）。

    返回 (left, top, width, height, hwnd)；hwnd 仅用于回放前把游戏切到前台
    （不参与坐标换算），未找到目标窗口时为 None。

    ★坐标区域一律用主屏，保证「录制区域 == 回放区域」，并满足「双屏只对主屏生效」。
      此前按绑定窗口客户区取区域，一旦绑到桌面 Progman，回放就整体错位。
    """
    def _log(msg):
        if on_log:
            try:
                on_log(msg)
            except Exception:
                pass

    hwnd = None
    if project.window_title or project.process_name:
        hwnd = winutils.find_window(project.window_title,
                                    project.process_name)
        if not hwnd:
            _log("  ! 未找到目标窗口（回放仍按主屏坐标，请确认游戏已启动）")
    pl, pt, pw, ph = winutils.primary_monitor_rect()
    return pl, pt, pw, ph, hwnd


class Executor(threading.Thread):
    def __init__(self, project: Project, flow: Flow,
                 on_log: Optional[Callable[[str], None]] = None,
                 on_step: Optional[Callable[[str], None]] = None,
                 on_progress: Optional[Callable[[int, int, str], None]] = None,
                 on_finished: Optional[Callable[[], None]] = None,
                 on_failed: Optional[Callable[[str], None]] = None,
                 pause_event: Optional[threading.Event] = None,
                 start_step_id: str = ""):
        super().__init__(daemon=True)
        self.project = project
        self.flow = flow
        self.start_step_id = start_step_id or ""
        self.on_log = on_log or (lambda msg: None)
        self.on_step = on_step or (lambda msg: None)
        self.on_progress = on_progress or (lambda cur, total, desc: None)
        self.on_finished = on_finished or (lambda: None)
        self.on_failed = on_failed or (lambda err: None)
        self._stop = False
        # 暂停：与 Api 共享同一个 Event。间隔/批量/循环每一轮都会新建
        # Executor，状态若只挂实例上，换轮次就"失忆"了。
        self._pause = (pause_event if pause_event is not None
                       else threading.Event())
        self.paused_ms = 0        # 累计暂停毫秒（供间隔/循环做计时补偿）

    # ---------------- 暂停 / 继续 ----------------

    def pause(self):
        self._pause.set()

    def resume(self):
        self._pause.clear()

    def is_paused(self) -> bool:
        return self._pause.is_set()

    def _pause_wait(self):
        """暂停期间原地冻结，直到恢复或停止。

        ★只做 time.sleep，不碰 Tk / .NET / WebView（硬约束 B-12）。
        ★暂停只在"动作之间的安全点"调用：绝不能插进 _click 的
          down→hold→up 中间，否则鼠标会一直按住不放。
        """
        if not self._pause.is_set():
            return
        t0 = time.time()
        while self._pause.is_set() and not self._stop:
            time.sleep(0.05)
        self.paused_ms += int((time.time() - t0) * 1000)

    def stop(self):
        self._stop = True
        self._pause.clear()       # ★唤醒暂停中的等待：暂停中按停止要能立刻退出

    def _sleep(self, ms: int):
        """等待 ms 毫秒；暂停时冻结（不累加已睡时间），恢复后接着睡剩下的。"""
        slept = 0
        while slept < ms and not self._stop:
            if self._pause.is_set():
                self._pause_wait()
                continue
            step = min(50, ms - slept)
            time.sleep(step / 1000.0)
            slept += step

    def _resolve_area(self):
        return resolve_target_area(self.project, self.on_log)

    def run(self):
        try:
            steps = self.flow.steps
            if not steps:
                self.on_failed("功能为空，请先拼入节点")
                return
            al, at, aw, ah, hwnd = self._resolve_area()
            self.on_log(f"执行区域 {aw}x{ah}（主屏）")
            if hwnd:
                # ★窗口若在别的虚拟桌面：激活它会让系统切桌面 → 跳过自动聚焦。
                on_cur = winutils.is_window_on_current_desktop(hwnd)
                if on_cur is False:
                    self.on_log("  ! 目标窗口在其它虚拟桌面，已跳过自动聚焦（避免切换桌面）")
                else:
                    winutils.focus_window(hwnd)
                    time.sleep(0.4)

            self.on_log(f"==== 功能：{self.flow.name} ====")
            total = len(steps)
            # 从指定步骤开始（“从此步播放”）：跳过它之前的步骤，但日志/进度仍用原始编号
            start_idx = 0
            if self.start_step_id:
                for _idx, _st in enumerate(steps):
                    if _st.id == self.start_step_id:
                        start_idx = _idx
                        break
            for i, step in enumerate(steps, 1):
                if i - 1 < start_idx:
                    continue
                self._pause_wait()
                if self._stop:
                    break
                if step.kind == "wait":
                    ms = humanize.rand_between(step.wait_min, step.wait_max)
                    self.on_step(f"{i}. 等待 {ms}ms")
                    self.on_progress(i - 1, total, f"等待 {ms}ms")
                    self._sleep(ms)
                    continue
                node = self.project.get_node(step.node_id)
                if node is None:
                    self.on_log(f"  ! 第 {i} 步引用的节点已删除，跳过")
                    continue
                desc = node.name or NodeType.LABELS.get(node.type, "?")
                self.on_step(f"{i}. {desc}")
                self.on_progress(i - 1, total, desc)
                self._run_node(node, al, at, aw, ah)

            self.on_log("■ 已停止" if self._stop else "■ 完成")
            if self._stop:
                self.on_failed("已手动停止")
            else:
                self.on_finished()
        except Exception as e:
            self.on_failed(str(e))

    def _run_node(self, n: Node, al: int, at: int, aw: int, ah: int):
        delay = humanize.rand_delay(n)
        self._sleep(delay)
        self._pause_wait()
        if self._stop:
            return

        if n.type == NodeType.KEY_PRESS:
            if n.vk:
                mods = list(getattr(n, "mods", None) or [])
                # 整组键一次提交（SendInput + 扩展键标志）：避免个别系统把
                # Win+Ctrl+方向键这类快捷键处理两遍（一下跳两个桌面）。
                winutils.send_key_chord(mods, n.vk, humanize.rand_hold(n))
            return

        # 鼠标节点
        flow = self.flow
        is_scroll = n.type in NodeType.SCROLL_TYPES
        # 抖动半径（参考像素）：功能级 jitter_px>0 时覆盖节点自身；滚动不抖动
        if is_scroll:
            jitter_radius = 0
        else:
            flow_jitter = int(getattr(flow, "jitter_px", 0) or 0)
            jitter_radius = flow_jitter if flow_jitter > 0 \
                else int(getattr(n, "jitter_radius", 0) or 0)

        # 轨迹：节点自身启用 → 用节点自己的贝塞尔设置（混乱率=节点曲率）。
        # ★第一次移动（含间隔/循环每轮的第一下）也从当前鼠标位置走轨迹，不再瞬移。
        use_bezier = bool(n.bezier.enabled)
        bez_cfg = n.bezier

        # 移动到目标位置（滚动/点击共用）；滚动不重复、不点击
        def move_to_target():
            tx, ty = humanize.jittered_screen_point(
                n, jitter_radius, al, at, aw, ah)
            cur = win32api.GetCursorPos()
            if use_bezier:
                for px, py in humanize.bezier_path(cur, (tx, ty), bez_cfg):
                    if self._pause.is_set():
                        self._pause_wait()
                    if self._stop:
                        return False
                    _move_to(px, py)
                    time.sleep(random.uniform(0.004, 0.012))
                # ★轨迹落点后的稳定缓冲：等游戏客户端追上鼠标再点击/滚动。
                #   用 self._sleep（而非 time.sleep）：暂停 / 停止都能及时响应，
                #   且遵守硬约束 B-12（这里只 sleep，不碰 Tk / .NET / WebView）。
                self._sleep(MOVE_SETTLE_MS)
            else:
                _move_to(tx, ty)
            return True

        if is_scroll:
            if not move_to_target():
                return
            _scroll(1 if n.type == NodeType.SCROLL_UP else -1)
            return

        button = {NodeType.LEFT_CLICK: "left", NodeType.LEFT_DOUBLE: "left",
                  NodeType.RIGHT_CLICK: "right",
                  NodeType.MIDDLE_CLICK: "middle"}.get(n.type, "left")

        # Ctrl+点击 等：点击期间按住修饰键（mods 复用键盘组合键字段）
        mods = list(getattr(n, "mods", None) or [])
        for m in mods:
            _key_down(m)
        if mods:
            time.sleep(random.uniform(0.02, 0.05))

        # 重复次数：1（首次）+ 节点 repeat_count（额外重复）；每次重复重新移动+抖动
        repeats = 1 + max(0, int(getattr(n, "repeat_count", 0) or 0))
        try:
            for rep in range(repeats):
                self._pause_wait()
                if self._stop:
                    return
                if not move_to_target():
                    return
                _click(button, humanize.rand_hold(n))
                if rep == 0 and n.type == NodeType.LEFT_DOUBLE:
                    time.sleep(random.uniform(0.05, 0.09))
                    _click(button, humanize.rand_hold(n))
                if rep < repeats - 1:
                    # 两次重复点击之间：基准间隔 ± 随机偏移（默认 500±150ms）
                    base = max(0, int(getattr(n, "repeat_interval", 500) or 0))
                    jit = max(0, int(getattr(n, "repeat_jitter", 150) or 0))
                    lo = max(0, base - jit)
                    hi = base + jit
                    self._sleep(random.randint(lo, hi))
        finally:
            for m in reversed(mods):
                _key_up(m)
