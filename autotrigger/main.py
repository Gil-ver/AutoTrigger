# -*- coding: utf-8 -*-
"""AutoTrigger 程序入口：启动 pywebview 界面。

另负责崩溃日志：pythonw 无控制台，原生致命错误/后台线程未捕获异常会静默丢失，
统一追加写入 logs/crash.log，便于事后排查（如 Tcl_Panic 闪退）。
"""
from __future__ import annotations

import datetime
import faulthandler
import os
import threading
import traceback

from . import app_paths

# 缺 WebView2 运行时时的官方下载页：弹窗里可一键打开，也印在文案里兜底
WEBVIEW2_URL = "https://developer.microsoft.com/microsoft-edge/webview2/"


def log_path() -> str:
    return os.path.join(app_paths.logs_dir(), "crash.log")


def _setup_crash_log():
    f = open(log_path(), "a", encoding="utf-8", buffering=1)
    f.write("\n" + "=" * 70 +
            f"\n[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] "
            f"AutoTrigger 启动 (pid={os.getpid()})\n")
    # 原生致命错误（访问违规等）时把所有线程的 Python 栈 dump 到文件
    faulthandler.enable(f)

    def thread_excepthook(args):
        try:
            f.write(f"\n[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] "
                    f"后台线程 {args.thread.name} 未捕获异常:\n")
            traceback.print_exception(args.exc_type, args.exc_value,
                                      args.exc_traceback, file=f)
            f.flush()
        except Exception:
            pass

    threading.excepthook = thread_excepthook
    return f


def _fatal_box(title: str, text: str, yes_no: bool = False) -> bool:
    """用 Win32 原生 MessageBox 报错（不依赖 .NET/WebView2，缺运行时也能弹）。

    yes_no=False（默认）＝只有一个「确定」，行为与原来完全一致；
    yes_no=True ＝「是 / 否」，返回是否点了「是」（问用户要不要打开下载页）。
    """
    try:
        import ctypes
        # MB_ICONERROR | MB_TOPMOST | MB_SETFOREGROUND，再按需叠加 MB_YESNO
        flags = 0x10 | 0x40000 | 0x10000 | (0x04 if yes_no else 0x00)
        return ctypes.windll.user32.MessageBoxW(0, text, title, flags) == 6   # IDYES
    except Exception:
        return False


def _open_url(url: str) -> bool:
    """用系统默认浏览器打开网址（ShellExecuteW；不依赖 .NET/WebView2）。

    ★ShellExecuteW 返回值 >32 才算成功（微软 API 文档规定）。
    """
    try:
        import ctypes
        return int(ctypes.windll.shell32.ShellExecuteW(
            None, "open", url, None, None, 1)) > 32
    except Exception:
        return False


def _webview2_available() -> bool:
    """检测目标机是否安装 WebView2 Runtime（查注册表的已安装版本）。"""
    try:
        import winreg
        sub = r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            try:
                with winreg.OpenKey(root, sub) as k:
                    ver, _ = winreg.QueryValueEx(k, "pv")
                    if ver:
                        return True
            except OSError:
                pass
    except Exception:
        pass
    return False


def _acquire_single_instance():
    """全局命名互斥量，保证只运行一个实例。

    返回的句柄需在进程生命周期内一直持有（不释放/不关闭）；进程退出时 OS
    自动回收。重复启动时 GetLastError==ERROR_ALREADY_EXISTS，此时把已有窗口
    唤到前台，本进程静默退出。返回 None 表示已有实例在运行。
    """
    import ctypes
    from ctypes import wintypes

    ERROR_ALREADY_EXISTS = 183
    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32
    kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE

    handle = kernel32.CreateMutexW(None, True, "Local\\AutoTrigger_SingleInstance_v1")
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        try:
            hwnd = user32.FindWindowW(None, "AutoTrigger")
            if hwnd:
                user32.ShowWindow(hwnd, 9)          # SW_RESTORE
                user32.SetForegroundWindow(hwnd)
        except Exception:
            pass
        return None
    return handle


def main():
    single = _acquire_single_instance()
    if single is None:
        return   # 已有实例运行，静默退出

    crash = _setup_crash_log()
    from . import gcguard
    gcguard.arm_early()
    try:
        if not _webview2_available():
            msg = ("未能启动：这台电脑缺少 WebView2 运行时（界面内核）。\n\n"
                   "是否现在打开微软官方下载页？\n"
                   "点「是」自动打开浏览器 → 下载 Evergreen Standalone Installer\n"
                   "安装即可（约 1~2 分钟），装完再双击本程序。\n\n"
                   "Windows 11 / 较新的 Windows 10 通常已自带。\n"
                   "若未自动打开，请手动访问：\n" + WEBVIEW2_URL)
            crash.write("\n[启动中止] 未检测到 WebView2 Runtime\n")
            crash.flush()
            if _fatal_box("AutoTrigger 无法启动", msg, yes_no=True):
                _open_url(WEBVIEW2_URL)
            return

        from .web_app import main as _web_main   # 延迟导入：缺 .NET 时也能被捕获并弹窗
        _web_main()
    except BaseException:
        crash.write("\n[主线程致命异常]\n")
        traceback.print_exc(file=crash)
        crash.flush()
        tb = traceback.format_exc()
        _fatal_box(
            "AutoTrigger 启动失败",
            "程序遇到错误：\n\n" + tb[-1200:] +
            "\n\n完整日志见程序目录 logs\\crash.log",
        )
        raise


if __name__ == "__main__":
    main()



