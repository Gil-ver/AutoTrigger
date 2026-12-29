# -*- coding: utf-8 -*-
"""打包 + 成品校验。

用法：
    python tools\\build_verify.py            # 只校验现有 dist\\AutoTrigger.exe
    python tools\\build_verify.py --build    # 先重新打包再校验

校验项：exe 内 web/app.js、index.html、style.css 与源文件 SHA-256 逐字节一致。
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXE = os.path.join(ROOT, "dist", "AutoTrigger.exe")
CLI_EXE = os.path.join(ROOT, "dist", "AutoTriggerCLI.exe")


def build():
    # 先清 build 目录（OneDrive 云占位会导致 PermissionError）
    py = sys.executable
    for name, spec in (("AutoTrigger", "AutoTrigger.spec"),
                       ("AutoTriggerCLI", "AutoTriggerCLI.spec")):
        build_dir = os.path.join(ROOT, "build", name)
        if os.path.isdir(build_dir):
            subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", build_dir],
                           cwd=ROOT, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        r = subprocess.run([py, "-m", "PyInstaller", "--noconfirm", spec],
                           cwd=ROOT)
        if r.returncode != 0:
            return False
    return True


def verify():
    if not os.path.isfile(EXE):
        print("[MISS] dist\\AutoTrigger.exe 不存在")
        return False
    from PyInstaller.archive.readers import CArchiveReader
    r = CArchiveReader(EXE)
    toc = r.toc
    entries = toc if isinstance(toc, dict) else dict(toc)
    ok = True
    for rel in ("web/app.js", "web/index.html", "web/style.css"):
        src = os.path.join(ROOT, rel)
        src_h = hashlib.sha256(open(src, "rb").read()).hexdigest()
        hits = [k for k in entries if k.replace("\\", "/").endswith(rel)]
        if not hits:
            print(f"[MISS] {rel} 不在 exe 内")
            ok = False
            continue
        data = r.extract(hits[0])
        exe_h = hashlib.sha256(data or b"").hexdigest()
        same = exe_h == src_h
        print(f"[{'OK  ' if same else 'DIFF'}] {rel}  src={src_h[:12]} exe={exe_h[:12]}")
        ok = ok and same

    # CLI 客户端：必须存在，且 describe 能独立输出规范
    if not os.path.isfile(CLI_EXE):
        print("[MISS] dist\\AutoTriggerCLI.exe 不存在")
        return False
    try:
        p = subprocess.run([CLI_EXE, "describe"], capture_output=True,
                           timeout=60)
        import json as _json
        spec = _json.loads((p.stdout or b"").decode("utf-8", "ignore"))
        same = p.returncode == 0 and "commands" in spec and "override" in spec["commands"]
        print(f"[{'OK  ' if same else 'DIFF'}] AutoTriggerCLI.exe describe")
        ok = ok and same
    except Exception as e:
        print(f"[FAIL] AutoTriggerCLI.exe describe: {e}")
        ok = False

    print("BUILD VERIFY:", "OK" if ok else "FAILED")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="先重新打包")
    args = ap.parse_args()
    if args.build and not build():
        print("打包失败")
        return 1
    return 0 if verify() else 1


if __name__ == "__main__":
    sys.exit(main())
