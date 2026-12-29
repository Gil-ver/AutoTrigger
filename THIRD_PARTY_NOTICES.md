# 第三方组件声明 / Third-Party Notices

AutoTrigger 的发布版本（`AutoTrigger.exe` 与 `AutoTriggerCLI.exe`）由 Python 编写并经由
PyInstaller 打包，其中包含了以下第三方开源组件。

本软件自身以 GNU General Public License v3.0（GPL-3.0，见 [`LICENSE`](LICENSE)）发布；
**下列第三方组件仍受其各自许可证约束**，其版权归各自作者所有。此处按其许可证要求作出声明。

---

## 1. pynput

- **用途**：全局键鼠监听（录制功能、热键服务）
- **版本**：1.8.2
- **许可证**：GNU Lesser General Public License v3.0 (LGPL-3.0)
- **版权**：Copyright (c) 2015-2024 Moses Palmér
- **项目主页**：https://github.com/moses-palmer/pynput
- **许可证全文**：https://www.gnu.org/licenses/lgpl-3.0.html

> **LGPL-3.0 合规说明**
>
> 本软件以 **动态调用（import）** 的方式使用 pynput，未对其源码做任何修改，
> 未将其代码并入本软件自有代码。
>
> 由于本软件以 PyInstaller 打包为单一可执行文件分发，为保障 LGPL-3.0
> 所要求的「可替换性」：
>
> 1. pynput 的**完整源码**可通过上述项目主页公开获取（版本 1.8.2），
>    用户亦可自行修改该库；
> 2. 本软件的构建脚本（PyInstaller `.spec` 文件）、源码与构建说明已在本仓库公开，
>    用户可将自行修改后的 pynput 源码与构建脚本一起**重新打包生成本软件的可执行文件**。

---

## 2. pywebview

- **用途**：界面渲染（加载本地 HTML/CSS/JS 前端）
- **版本**：6.2.1
- **许可证**：BSD 3-Clause License
- **版权**：Copyright (c) 2014-2024 Roman Yakovenko
- **项目主页**：https://github.com/r0x0r/pywebview

---

## 3. pywin32

- **用途**：Win32 API 调用（鼠标键盘事件注入、窗口定位、屏幕捕获）
- **版本**：312
- **许可证**：Python Software Foundation License (PSF)
- **版权**：Copyright (c) 1994-2025 Mark Hammond and contributors
- **项目主页**：https://github.com/mhammond/pywin32

---

## 4. pythonnet (Python.NET) 与 clr_loader

- **用途**：向 pywebview 提供 WinForms / WebView2 后端支持
- **版本**：pythonnet 3.1.0 / clr_loader 0.3.1
- **许可证**：MIT License
- **版权**：Copyright (c) 2006-2025 The Contributors of the Python.NET project
- **项目主页**：https://github.com/pythonnet/pythonnet

---

## 5. json5

- **用途**：解析设置文件 `settings.json` 与旧版项目配置（json5 格式）
- **版本**：0.15.0
- **许可证**：Apache License 2.0
- **版权**：Copyright (c) 2014-2025 Dirk Pranke
- **项目主页**：https://github.com/dpranke/pyjson5

---

## 6. bottle

- **用途**：pywebview 内置的本地 HTTP 服务
- **版本**：0.13.4
- **许可证**：MIT License
- **版权**：Copyright (c) 2009-2024 Marcel Hellkamp
- **项目主页**：https://github.com/bottlepy/bottle

---

## 7. proxy_tools

- **用途**：pywebview 依赖
- **版本**：0.1.0
- **许可证**：MIT License
- **版权**：Copyright (c) 2013 Chris AtLee
- **项目主页**：https://github.com/catlee/proxy_tools

---

## 8. cffi

- **用途**：pynput 依赖（C 语言外部函数接口）
- **版本**：2.1.1
- **许可证**：MIT License
- **版权**：Copyright (c) 2013-2025 Armin Rigo, Maciej Fijalkowski
- **项目主页**：https://github.com/python-cffi/cffi

---

## 9. pycparser

- **用途**：cffi 依赖
- **版本**：3.0
- **许可证**：BSD 3-Clause License
- **版权**：Copyright (c) 2008-2025 Eli Bendersky
- **项目主页**：https://github.com/eliben/pycparser

---

## 10. typing_extensions

- **用途**：多组件依赖
- **版本**：4.15.0
- **许可证**：Python Software Foundation License (PSF)
- **项目主页**：https://github.com/python/typing_extensions

---

## 11. Python 解释器

- **用途**：本软件的运行环境（随 PyInstaller 打包内嵌）
- **版本**：3.13.13
- **许可证**：Python Software Foundation License Version 2 (PSF-2.0)
- **版权**：Copyright (c) 2001-2025 Python Software Foundation
- **主页**：https://www.python.org/

---

## 12. PyInstaller

- **用途**：构建工具，用于将本软件打包为单一可执行文件
- **版本**：6.22.2
- **许可证**：GNU General Public License v2.0，**附 Bootloader Exception**
- **版权**：Copyright (c) 2010-2025 Hartmut Goebel, Giovanni Bajo,
  David Vierra, Martin Zibricky
- **项目主页**：https://github.com/pyinstaller/pyinstaller

> **关于 GPL 的说明**
>
> PyInstaller 的 GPL-2.0 许可证包含 **Bootloader Exception** 条款，
> 允许使用其打包各类软件（包括闭源或 GPL 软件），不要求打包产物采用 GPL。
> AutoTrigger 自身以 GPL-3.0 发布，PyInstaller 仅作为构建工具使用。

---

## 13. Microsoft WebView2 Runtime

- **用途**：界面渲染所依赖的系统运行时组件
- **许可证**：Microsoft 软件许可条款（随 Windows 系统分发）
- **说明**：本软件**不包含** WebView2 Runtime，而是调用系统中已安装的版本。
  Windows 11 及较新的 Windows 10 已内置；若缺失，本软件会提示用户
  前往微软官方页面安装。

---

## 联系方式

如对上述第三方组件的使用方式有任何疑问：

**GitHub**: https://github.com/Gil-ver/AutoTrigger

---

_最后更新：2026-12-29_
