# -*- coding: utf-8 -*-
"""路径解析：同时兼容「源码运行」与「PyInstaller 打包后运行」。

- 可写数据（projects/、logs/、settings.json）：始终放在程序所在目录。
  · 源码运行：仓库根（autotrigger 的上一级）。
  · 打包运行：exe 所在目录（onefile 时绝不能放进每次都会清空的 _MEIPASS）。
- 只读资源（web/、assets/）：打包后在 PyInstaller 解压目录 sys._MEIPASS 内，
  源码运行时则在仓库根。
"""
from __future__ import annotations

import os
import sys


def _frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> str:
    """可写数据根目录（exe 旁 / 仓库根）。"""
    if _frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resource_dir() -> str:
    """只读资源根目录（打包后为 _MEIPASS，源码运行为仓库根）。"""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return str(base)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def web_dir() -> str:
    return os.path.join(resource_dir(), "web")


def assets_dir() -> str:
    return os.path.join(resource_dir(), "autotrigger", "assets")


def logs_dir() -> str:
    d = os.path.join(app_dir(), "logs")
    os.makedirs(d, exist_ok=True)
    return d


def projects_dir() -> str:
    return os.path.join(app_dir(), "projects")


def settings_file() -> str:
    return os.path.join(app_dir(), "settings.json")
