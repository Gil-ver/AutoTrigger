# 构建与开发说明

AutoTrigger 以 **GPL-3.0** 开源。本文说明如何从源码运行、测试并打包 Windows 可执行文件。

## 环境

- Windows 10 1809+ / Windows 11，x64
- Python 3.13（x64）
- WebView2 Runtime（Windows 11 / 较新的 Windows 10 已内置；运行界面需要）
- 运行 UI 自动化测试需要本机安装 Microsoft Edge

## 获取源码

```
git clone https://github.com/Gil-ver/AutoTrigger.git
cd AutoTrigger
```

## 安装依赖

建议使用虚拟环境：

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 从源码运行

```
python launcher.py
# 或
python -m autotrigger.main
```

命令行客户端（需要 AutoTrigger 正在运行，并在设置里开启「允许外部程序控制（CLI 服务）」）：

```
python -m autotrigger.cli describe
python -m autotrigger.cli status --json
```

## 测试

```
python -m unittest discover -s tests
python tools/ui_harness.py
```

`tools/ui_harness.py` 用无头 Edge 加载真实前端并注入 mock 桥接，检查关键交互。

## 打包

```
pip install -r requirements-dev.txt
python -m PyInstaller --noconfirm AutoTrigger.spec
python -m PyInstaller --noconfirm AutoTriggerCLI.spec
```

输出：

- `dist/AutoTrigger.exe` —— 主程序（无控制台）
- `dist/AutoTriggerCLI.exe` —— 命令行 / 自动控制客户端（控制台）

也可以运行 `python tools/build_verify.py --build` 一次完成两个打包并校验：

- 主 exe 内的 `web/` 资源与源码一致
- `AutoTriggerCLI.exe describe` 能输出规范

## 目录说明

| 路径 | 内容 |
|---|---|
| `autotrigger/` | 后端：执行器、存储、热键、录制、拾取、CLI、控制口、WebView 桥 |
| `web/` | 前端：index.html / app.js / style.css |
| `tests/` | 单元测试（unittest，26 个） |
| `tools/` | 开发工具：UI 自动化、构建校验、诊断脚本 |
| `AutoTrigger.spec` | 主程序 PyInstaller 配置 |
| `AutoTriggerCLI.spec` | CLI 客户端 PyInstaller 配置 |
| `assets/` | README 用的界面图片与 Logo |
| `autotrigger/assets/` | 应用图标与光标 |

运行数据（`projects/`、`settings.json`、`logs/`）不会提交到仓库，首次运行自动生成。

## 许可证

GPL-3.0，见 [LICENSE](LICENSE)。第三方组件许可见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
