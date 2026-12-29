# -*- coding: utf-8 -*-
"""系统托盘（通知区域图标）宿主。

在 pywebview 的 WinForms UI(STA) 线程上创建 NotifyIcon：
- 左键单击/双击：显示并激活主窗口（最小化时先还原）。
- 右键菜单：显示窗口 / 隐藏窗口 / 外观主题 >(浅色·深色·跟随系统 二级子菜单) /
  界面比例 >(自动·100%·90%·70%·55%·45%·35% 二级子菜单) / 缩小到托盘 / 退出。
  主题、界面比例与托盘勾选项都直接读写 settings.json（与设置弹窗同一份），并通过
  api._event 把「主题/界面比例已变」投入纯 Python 队列，由前端 poll_events 拉取
  （换肤 / 同步分段控件高亮；后台线程禁止 evaluate_js，pythonnet3 下会触发 0x80000003）。
- 接管主窗口 FormClosing：用户点 × 或 Alt+F4 时不退出，改为隐藏到托盘
  （系统关机/注销、任务管理器结束、Application.Exit 仍放行）；
  只有托盘菜单“退出”才真正结束进程。

所有 WinForms 操作都通过 form.BeginInvoke 投递到 UI 线程，后台线程绝不直接碰。
"""
from __future__ import annotations

import os
import threading

_refs = {}          # 保活 NotifyIcon / 委托，避免被 GC
_quitting = False
_installed = False
_menu_open = False  # 自绘菜单是否已弹出（防重复右键叠多个）


def _log(msg):
    try:
        import os, datetime
        from . import app_paths
        path = os.path.join(app_paths.logs_dir(), "crash.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write("[%s] [托盘] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), msg) + chr(10))
    except Exception:
        pass


def _master_form():
    try:
        from webview.platforms.winforms import BrowserView
        return BrowserView.instances.get("master")
    except Exception:
        return None


def _begin(form, fn):
    try:
        from System import Action
        form.BeginInvoke(Action(fn))
    except Exception as e:
        import traceback
        _log("BeginInvoke 失败: " + repr(e) + " | " + traceback.format_exc())


def _icon_path():
    """设计稿 logo 转出的图标文件（assets/app.ico；打包后在 _MEIPASS 内）。"""
    import os
    from . import app_paths
    return os.path.join(app_paths.assets_dir(), "app.ico")


def _asset_icon():
    """读 assets/app.ico 生成 Icon；按系统小图标尺寸取最佳帧（高 DPI 更清晰）。"""
    import os
    import System.Drawing as Drawing
    path = _icon_path()
    if not os.path.isfile(path):
        return None
    size = 16
    try:
        from ctypes import windll
        size = int(windll.user32.GetSystemMetrics(49)) or 16   # SM_CXSMICON
    except Exception:
        pass
    size = max(size, 16)
    return Drawing.Icon(path, size, size).Clone()


def _make_icon():
    """托盘图标：优先设计稿 logo（assets/app.ico），失败才回退代码绘制的老图标。"""
    try:
        icon = _asset_icon()
        if icon is not None:
            return icon
    except Exception as e:
        _log("读取 app.ico 失败，回退代码绘制图标: " + repr(e))
    return _draw_icon()


def _draw_icon():
    """兜底：代码绘制托盘图标（深色圆角底 + 青色播放三角，呼应 ROG 风格）。"""
    import System.Drawing as Drawing
    size = 32
    bmp = Drawing.Bitmap(size, size)
    g = Drawing.Graphics.FromImage(bmp)
    g.SmoothingMode = Drawing.Drawing2D.SmoothingMode.AntiAlias
    g.Clear(Drawing.Color.Transparent)

    radius = 8
    d = radius * 2
    path = Drawing.Drawing2D.GraphicsPath()
    path.AddArc(0, 0, d, d, 180, 90)
    path.AddArc(size - d, 0, d, d, 270, 90)
    path.AddArc(size - d, size - d, d, d, 0, 90)
    path.AddArc(0, size - d, d, d, 90, 90)
    path.CloseFigure()
    bg_brush = Drawing.SolidBrush(Drawing.Color.FromArgb(255, 12, 16, 23))
    g.FillPath(bg_brush, path)

    tri = [
        Drawing.PointF(11.0, 8.0),
        Drawing.PointF(11.0, 24.0),
        Drawing.PointF(24.0, 16.0),
    ]
    fg_brush = Drawing.SolidBrush(Drawing.Color.FromArgb(255, 0, 229, 255))
    g.FillPolygon(fg_brush, tri)

    g.Dispose()
    bg_brush.Dispose()
    fg_brush.Dispose()
    hicon = bmp.GetHicon()
    icon = Drawing.Icon.FromHandle(hicon)
    cloned = icon.Clone()
    try:
        from ctypes import windll
        windll.user32.DestroyIcon(hicon)
    except Exception:
        pass
    bmp.Dispose()
    return cloned


def _show_window(form, window):
    def _do():
        _log("菜单: 显示窗口")
        try:
            import System.Windows.Forms as WinForms
            if form.WindowState == WinForms.FormWindowState.Minimized:
                form.WindowState = WinForms.FormWindowState.Normal
            form.Show()
            form.Activate()
        except Exception as ex:
            _log("显示窗口失败，改走 window.show(): " + repr(ex))
            try:
                window.show()
            except Exception as ex2:
                _log("显示窗口兜底也失败: " + repr(ex2))
    _begin(form, _do)


def _hide_window(form, window):
    def _do():
        _log("菜单: 隐藏窗口")
        try:
            form.Hide()
        except Exception as ex:
            _log("隐藏窗口失败，改走 window.hide(): " + repr(ex))
            try:
                window.hide()
            except Exception as ex2:
                _log("隐藏窗口兜底也失败: " + repr(ex2))
    _begin(form, _do)


def _really_quit(window):
    """真正退出：置退出标志 → 关闭主窗口 → 看门狗兜底强制结束进程。

    ★早期实现先 `ni.Visible=False` 再 `window.destroy()`，而 destroy 失败会抛
    WebViewException 并被 `except: pass` 吞掉 —— 结果是托盘图标消失、窗口还在、
    用户再也找不到退出入口（实测踩到过）。现在改为：
      1) 先置 _quitting（FormClosing 直接放行，不再取消关闭）；
      2) 尽力销毁窗口，异常写日志；
      3) 起 1.5s 看门狗：进程仍在就 shutdown_tk 后在 Tk 线程外 os._exit(0) 强退，
         保证「退出」永远能退出。
    """
    global _quitting
    _quitting = True
    _log("菜单: 退出（开始关闭）")
    try:
        window.destroy()
    except Exception as ex:
        _log("退出：销毁窗口异常（转强退）: " + repr(ex))
    try:
        ni = _refs.get("notify_icon")
        if ni is not None:
            ni.Visible = False
    except Exception as ex:
        _log("退出：隐藏托盘图标异常: " + repr(ex))

    def watchdog():
        import time
        time.sleep(1.5)
        _log("退出：看门狗触发，强制结束进程")
        try:
            from . import tkhost
            tkhost.shutdown_tk(2.0)
        except Exception:
            pass
        os._exit(0)

    threading.Thread(target=watchdog, name="AutoTrigger-QuitWatchdog",
                     daemon=True).start()


def _install_on_ui(form, window, api=None):
    global _installed
    if _installed:
        return
    try:
        import clr
        clr.AddReference("System.Windows.Forms")
        clr.AddReference("System.Drawing")
        import System.Windows.Forms as WinForms
        from System import EventHandler

        notify = WinForms.NotifyIcon()
        notify.Icon = _make_icon()
        notify.Text = "AutoTrigger"
        notify.Visible = True

        # 不再用 WinForms 原生 ContextMenuStrip：右键改弹 Tk 自绘圆角菜单
        # （traymenu.py，经 tkhost 线程显示），NotifyIcon 不挂 ContextMenuStrip。

        def cb_show():
            _show_window(form, window)    # 内部 BeginInvoke 到 UI 线程

        def cb_hide():
            _hide_window(form, window)

        def cb_tray():
            # 纯文件操作：切换「关闭时缩小到托盘」并持久化，与设置弹窗联动
            try:
                from . import storage as _storage
                s = _storage.load_settings()
                s["minimize_to_tray"] = not bool(s.get("minimize_to_tray", True))
                _storage.save_settings(s)
            except Exception:
                pass

        def cb_theme(mode):
            # 与设置弹窗写同一份 settings.json，实现双向联动
            try:
                from . import storage as _storage
                s = _storage.load_settings()
                s["theme"] = mode
                _storage.save_settings(s)
            except Exception:
                pass
            # 纯 Python 队列投递，由前端 poll_events 拉取换肤；
            # 后台线程禁止 evaluate_js（pythonnet3 下会触发 0x80000003）
            if api is not None:
                try:
                    api._event("theme", theme=mode)
                except Exception:
                    pass

        def cb_ui_scale(mode):
            # 与设置弹窗写同一份 settings.json，实现双向联动
            try:
                from . import storage as _storage
                s = _storage.load_settings()
                s["ui_scale"] = mode
                _storage.save_settings(s)
            except Exception:
                pass
            # 立即换档：窗口物理尺寸 + WebView2 缩放（内部 BeginInvoke 到 UI 线程）
            applied = None
            if api is not None:
                try:
                    r = api.apply_ui_scale(mode)
                    if isinstance(r, dict) and r.get("ok"):
                        applied = r.get("ui_scale") or {}
                except Exception:
                    applied = None
                # 通知前端同步分段控件高亮 + 提示（纯 Python 队列，前端轮询拉取）
                try:
                    api._event("ui_scale", value=(applied or {}).get("mode", mode),
                               **dict((applied or {})))
                except Exception:
                    pass

        def cb_quit():
            _log("菜单: 退出（投递到 UI 线程）")
            _begin(form, lambda: _really_quit(window))

        def build_items():
            try:
                from . import storage as _storage
                s = _storage.load_settings()
                tray_checked = bool(s.get("minimize_to_tray", True))
                cur_theme = s.get("theme", "auto")
                cur_scale = (_storage.normalize_ui_scale(s.get("ui_scale"))
                             or "auto")
            except Exception:
                tray_checked = True
                cur_theme = "auto"
                cur_scale = "auto"
            return [
                ("item", "显示窗口", cb_show, False),
                ("item", "隐藏窗口", cb_hide, False),
                # 外观主题：二级子菜单（悬停延迟展开 / 点击直接展开），
                # 三项单选由 checked 决定 ✓；闭包里必须用默认参数绑定 mode，
                # 否则会全部指向最后一个值。
                ("sub", "外观主题", [
                    ("item", "浅色", lambda m="light": cb_theme(m),
                     cur_theme == "light"),
                    ("item", "深色", lambda m="dark": cb_theme(m),
                     cur_theme == "dark"),
                    ("item", "跟随系统", lambda m="auto": cb_theme(m),
                     cur_theme == "auto"),
                ], False),
                # 界面比例：二级子菜单（固定画布 + 整体缩放，切档免重启）
                ("sub", "界面比例", [
                    ("item", "自动", lambda m="auto": cb_ui_scale(m),
                     cur_scale == "auto"),
                    ("item", "100%", lambda m="1": cb_ui_scale(m),
                     cur_scale == "1"),
                    ("item", "90%", lambda m="0.9": cb_ui_scale(m),
                     cur_scale == "0.9"),
                    ("item", "70%", lambda m="0.7": cb_ui_scale(m),
                     cur_scale == "0.7"),
                    ("item", "55%", lambda m="0.55": cb_ui_scale(m),
                     cur_scale == "0.55"),
                    ("item", "45%", lambda m="0.45": cb_ui_scale(m),
                     cur_scale == "0.45"),
                    ("item", "35%", lambda m="0.35": cb_ui_scale(m),
                     cur_scale == "0.35"),
                ], False),
                ("item", "缩小到托盘", cb_tray, tray_checked),
                ("sep", None, None, False),
                ("item", "退出", cb_quit, False),
            ]

        def popup_menu():
            global _menu_open
            if _menu_open:
                _log("右键：已有菜单在显示，忽略")
                return
            try:
                import win32gui
                pos = win32gui.GetCursorPos()
            except Exception as ex:
                _log("右键：取光标位置失败: " + repr(ex))
                return
            items = build_items()
            _menu_open = True
            _log("右键：弹出菜单 pos=%r" % (tuple(pos),))

            def worker():
                global _menu_open
                try:
                    from . import tkhost, traymenu
                    tkhost.run_on_tk_thread(traymenu.show_menu, items, pos)
                except Exception as ex:
                    _log("菜单显示失败: " + repr(ex))
                finally:
                    _menu_open = False

            threading.Thread(target=worker,
                             name="AutoTrigger-TrayMenu", daemon=True).start()


        def on_mouse(sender, args):
            try:
                _log("托盘鼠标事件 button=%s" % (args.Button,))
                if args.Button == WinForms.MouseButtons.Left:
                    _show_window(form, window)
                elif args.Button == WinForms.MouseButtons.Right:
                    popup_menu()
            except Exception as ex:
                _log("托盘鼠标事件处理异常: " + repr(ex))

        h_mouse = WinForms.MouseEventHandler(on_mouse)
        notify.MouseDown += h_mouse
        notify.MouseDoubleClick += h_mouse


        # 勾选状态在每次右键弹出时由 build_items() 实时读取，无需菜单 Opening 事件。

        # 接管关闭：× / Alt+F4 -> 隐藏到托盘；系统关机/任务管理器等仍放行
        def on_form_closing(sender, args):
            if _quitting:
                args.Cancel = False      # 真退出：显式放行（不依赖默认值）
                return
            # 仅系统关机/注销与 Application.Exit 放行；用户点 ×、Alt+F4、
            # 甚至外部 PostMessage(WM_CLOSE)（会被报成 TaskManagerClosing）
            # 都改为隐藏到托盘，保证程序常驻。
            try:
                if args.CloseReason in (
                    WinForms.CloseReason.WindowsShutDown,
                    WinForms.CloseReason.ApplicationExitCall,
                ):
                    _quitting_global()
                    return
            except Exception:
                pass
            # 设置「关闭时缩小到托盘」未勾选：用户点 × / Alt+F4 直接退出
            try:
                from . import storage as _storage
                if not bool(_storage.load_settings().get("minimize_to_tray", True)):
                    _quitting_global()
                    return
            except Exception:
                pass
            args.Cancel = True
            _hide_window(form, window)

        def _quitting_global():
            global _quitting
            _quitting = True

        h_closing = WinForms.FormClosingEventHandler(on_form_closing)
        form.FormClosing += h_closing

        _refs.update({
            "notify_icon": notify,
            "tray_icon": notify.Icon,      # 保活 Icon（原生 HICON 被 GC 会变空白）
            "handlers": (h_mouse, h_closing),
        })
        _installed = True
        _log("托盘图标已安装（右键菜单为 Tk 自绘）")
    except Exception as e:
        import traceback
        _log("安装异常: " + repr(e) + " | " + traceback.format_exc())
        _installed = False


def install_tray(window, api=None) -> bool:
    """安排在 WinForms UI 线程安装托盘图标（可在 webview.start() 前任意线程调用）。

    api：Api 实例（可选）。仅用于菜单切换主题后调用 api._event() 通知前端换肤，
    纯 Python 队列投递，不触碰 WebView2/.NET。
    """
    try:
        import clr  # noqa: F401
    except Exception:
        return False

    def watcher():
        form = None
        for _ in range(300):                 # 最多等 ~60s
            form = _master_form()
            if form is not None:
                break
            threading.Event().wait(0.2)
        if form is None:
            _log("等待 master form 超时，托盘未安装")
            return
        _begin(form, lambda: _install_on_ui(form, window, api))

    threading.Thread(target=watcher, name="AutoTrigger-Tray", daemon=True).start()
    return True


def is_quitting() -> bool:
    return _quitting


def request_quit(window) -> None:
    """托盘菜单“退出”入口：置真退出标志并关闭主窗口（须在 UI 线程或经其调用）。"""
    _really_quit(window)
