# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 配置：单文件、无控制台。构建：python\python\python.exe -m PyInstaller AutoTrigger.spec
import os

from PyInstaller.utils.hooks import collect_all, collect_submodules

datas = [
    ("web", "web"),
    ("autotrigger/assets", "autotrigger/assets"),
]
binaries = []
hiddenimports = [
    "webview.platforms.edgechromium",
    "webview.platforms.winforms",
    "clr",
    "pynput.keyboard._win32",
    "pynput.mouse._win32",
    "json5",
    "autotrigger.hotkeys",   # 热键服务：方法体内延迟 import，显式声明更稳妥
    "autotrigger.control",   # 本机命令行控制服务：方法体内延迟 import
    "autotrigger.apidesc",   # CLI/控制口自描述规范
]

for pkg in ("webview", "clr_loader", "pynput"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

hiddenimports += collect_submodules("webview")

a = Analysis(
    ["launcher.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6", "PyQt5", "PyQt6", "shiboken6",
        "numpy", "pandas", "matplotlib", "cv2", "pytest",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="AutoTrigger",
    icon=os.path.join(SPECPATH, "autotrigger", "assets", "app.ico"),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
)
