# -*- mode: python ; coding: utf-8 -*-
# AutoTrigger 命令行客户端（控制台 onefile）。
# 构建：.\python\python\python.exe -m PyInstaller --noconfirm AutoTriggerCLI.spec
import os

a = Analysis(
    ["cli_launcher.py"],
    pathex=[SPECPATH],
    binaries=[],
    datas=[],
    hiddenimports=["autotrigger.cli", "autotrigger.apidesc"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6", "PyQt5", "PyQt6", "shiboken6",
        "numpy", "pandas", "matplotlib", "cv2", "pytest",
        "webview", "clr", "clr_loader", "pynput", "json5", "tkinter",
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
    name="AutoTriggerCLI",
    icon=os.path.join(SPECPATH, "autotrigger", "assets", "app.ico"),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
)
