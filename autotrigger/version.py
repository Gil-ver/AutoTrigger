# -*- coding: utf-8 -*-
"""版本信息：当前版本 + 从 GitHub 仓库读取最新版本。

「最新版本」不写死在代码里，而是从仓库中的一个纯文本文件（version.txt）
在线读取——以后发新版本只改那个文本，老客户端就能看到新版本号。

设计约束：
- 只用标准库（urllib / ssl），不引入新依赖（打包体积不变）。
- 全部走超时 + 宽异常捕获：离线、DNS 失败、仓库 404 等情况都只是
  「拿不到最新版本」，绝不能让设置界面卡住或报错。
- 该模块只做纯网络 + 字符串处理，不碰 UI / WinForms / Tk。
"""
from __future__ import annotations

import ssl
import urllib.error
import urllib.request

from . import __version__

# 版本号文本的在线地址。
# ★GitHub 的 raw 域名在国内 / 部分网络下会被重置连接（实测 WinError 10054），
#   所以这里给出一串候选地址，逐个尝试，第一个成功即用：
#     1) jsDelivr CDN（国内可直连，缓存 GitHub 仓库内容，推荐）
#     2) GitHub raw（官方源）
#     3) Statically CDN（备用）
#   jsDelivr / Statically 的 URL 都指向同一个仓库文件，只需维护 version.txt 一处。
_GH = "Gil-ver/AutoTrigger"
_BRANCH = "main"
VERSION_URLS = (
    f"https://cdn.jsdelivr.net/gh/{_GH}@{_BRANCH}/version.txt",
    f"https://raw.githubusercontent.com/{_GH}/{_BRANCH}/version.txt",
    f"https://cdn.statically.io/gh/{_GH}/{_BRANCH}/version.txt",
)

# 兼容旧引用：默认（首选）地址
VERSION_URL = VERSION_URLS[0]

# 发布页（点「检查更新」发现有新版时，给用户一个可点开的地址）
RELEASES_URL = f"https://github.com/{_GH}/releases"

# 超时（秒）：离线时也要尽快返回，不能让设置界面等太久。
# ★这是【单个】地址的超时；串行尝试多个地址时总耗时 = 超时 × 地址数。
TIMEOUT = 4.0


def current_version() -> str:
    """本机当前版本（取自 autotrigger/__init__.py）。"""
    return str(__version__)


def _to_tuple(text: str) -> tuple:
    """把 "1.2.3" 转成 (1, 2, 3) 便于比较；非法片段按 0 处理。

    兼容 "1.0.0-beta" 这类后缀：取每一段开头的数字。
    """
    parts = []
    for seg in str(text or "").strip().lstrip("vV").split("."):
        num = ""
        for ch in seg:
            if ch.isdigit():
                num += ch
            else:
                break
        parts.append(int(num) if num else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def is_newer(latest: str, current: str) -> bool:
    """latest 是否比 current 新。"""
    try:
        return _to_tuple(latest) > _to_tuple(current)
    except Exception:
        return False


def _fetch_one(url: str, timeout: float) -> dict:
    """尝试单个地址，返回 (ok, latest_or_error)。"""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"AutoTrigger/{current_version()}",
                 "Cache-Control": "no-cache"},
    )
    try:
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            status = getattr(resp, "status", 200)
            if status != 200:
                return {"ok": False, "error": f"服务器返回 {status}"}
            raw = resp.read(4096)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"ok": False, "error": "版本文件不存在（仓库里缺少 version.txt）"}
        return {"ok": False, "error": f"服务器返回 {e.code}"}
    except urllib.error.URLError as e:
        reason = getattr(e, "reason", e)
        return {"ok": False, "error": f"无法连接（{reason}）"}
    except Exception as e:
        return {"ok": False, "error": f"读取失败：{e}"}

    try:
        text = raw.decode("utf-8", "ignore")
    except Exception:
        return {"ok": False, "error": "返回内容无法解码"}
    # 只取第一行有效内容，容忍多余空行 / BOM / 前后空格
    for line in text.replace("\ufeff", "").splitlines():
        line = line.strip()
        if line:
            return {"ok": True, "latest": line}
    return {"ok": False, "error": "版本文件是空的"}


def fetch_latest(timeout: float = TIMEOUT, urls=None) -> dict:
    """在线读取最新版本号，自动在多个镜像地址间回退。

    返回 dict：
        成功 → {"ok": True,  "latest": "1.0.1", "url": 发布页, "source": 命中的地址}
        失败 → {"ok": False, "error": "人话错误原因"}
    ★任何异常都在这里被吃掉并转成 error 字段，调用方不需要 try。
    ★所有地址都失败时，返回【最后一个】错误（通常最有代表性）。
    """
    candidates = tuple(urls) if urls else VERSION_URLS
    last_err = "没有可用的下载地址"
    for url in candidates:
        r = _fetch_one(url, timeout)
        if r.get("ok"):
            return {"ok": True, "latest": r["latest"],
                    "url": RELEASES_URL, "source": url}
        last_err = r.get("error", last_err)
    return {"ok": False, "error": last_err}


def check() -> dict:
    """给设置界面用的一次性检查：当前版本 + 最新版本 + 是否有新版。

    网络失败也返回 ok=True（界面照样能显示当前版本），只是
    latest 为空、has_update=False，错误原因放在 error 字段里。
    """
    cur = current_version()
    info = fetch_latest()
    if not info.get("ok"):
        return {
            "ok": True,
            "current": cur,
            "latest": "",
            "has_update": False,
            "url": RELEASES_URL,
            "error": info.get("error", "检查失败"),
        }
    latest = info["latest"]
    return {
        "ok": True,
        "current": cur,
        "latest": latest,
        "has_update": is_newer(latest, cur),
        "url": info.get("url", RELEASES_URL),
        "error": "",
    }
