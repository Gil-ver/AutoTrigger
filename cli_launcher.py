# -*- coding: utf-8 -*-
"""AutoTriggerCLI.exe 入口：只做命令行控制，不启动界面。"""
import sys

from autotrigger.cli import main

if __name__ == "__main__":
    sys.exit(main())
