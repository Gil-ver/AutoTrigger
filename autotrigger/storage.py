# -*- coding: utf-8 -*-
"""工程文件读写。

存储格式 v2（拆分存储，标准 JSON）：
  projects/<项目>/
    project.json        项目元信息（含 flow_dirs 映射、flow_order）
    nodes/<节点id>.json   节点库节点（共享模板）
    flows/<功能>/         每个功能一个子文件夹
      flow.json          功能属性 + 步骤（步骤标注引用的节点 id / 等待块）
      nodes/<节点id>.json 该功能私有的录制节点（in_library=False）
    images/*.png         截图（独立文件，节点里只记文件名）

旧格式 v1（单文件 project.json5）在加载时自动迁移为 v2，并备份原文件。
"""
from __future__ import annotations

import os
import re
import json
import base64
import datetime
import shutil
import stat
import json5
from typing import List, Optional, Tuple

from . import app_paths
from .models import Project

BASE_DIR = app_paths.app_dir()
PROJECTS_DIR = app_paths.projects_dir()

STORAGE_VERSION = 2
META_FILE = "project.json"
LEGACY_FILE = "project.json5"


def ensure_dirs():
    os.makedirs(PROJECTS_DIR, exist_ok=True)


def slugify(name: str) -> str:
    s = re.sub(r'[\\/:*?"<>|\s]+', "_", name.strip())
    return s or "project"


def project_dir(name: str) -> str:
    return os.path.join(PROJECTS_DIR, slugify(name))


def images_dir(name: str) -> str:
    d = os.path.join(project_dir(name), "images")
    os.makedirs(d, exist_ok=True)
    return d


def project_file(name: str) -> str:
    """v2 元信息文件路径。"""
    return os.path.join(project_dir(name), META_FILE)


def _meta_path_of(folder: str) -> str:
    return os.path.join(PROJECTS_DIR, folder, META_FILE)


def _legacy_path_of(folder: str) -> str:
    return os.path.join(PROJECTS_DIR, folder, LEGACY_FILE)


def project_storage_version(folder: str) -> int:
    """判断某项目文件夹的存储版本：2=拆分，1=旧单文件，0=空/无法识别。"""
    if os.path.isfile(_meta_path_of(folder)):
        return 2
    if os.path.isfile(_legacy_path_of(folder)):
        return 1
    return 0


def list_projects() -> List[str]:
    ensure_dirs()
    result = []
    for entry in os.listdir(PROJECTS_DIR):
        if not os.path.isdir(os.path.join(PROJECTS_DIR, entry)):
            continue
        if project_storage_version(entry) in (1, 2):
            result.append(entry)
    # 按 settings.project_order 自定义排序；未登记的按名称排在后面
    try:
        order = load_settings().get("project_order", [])
    except Exception:
        order = []
    rank = {name: i for i, name in enumerate(order)}
    result.sort(key=lambda x: (rank.get(x, len(order)), x.lower()))
    return result


def _remove_dir_robust(path: str) -> bool:
    """删除目录（清只读属性 + 失败重试），返回目录是否已不存在。

    ★Windows / OneDrive 下文件常被标只读或短暂占用：旧实现用
      `shutil.rmtree(ignore_errors=True)` 会“看似成功”却留下空壳目录，
      之后 os.rename 撞上它 → 重命名报“已存在”。（实测 projects/ 下残留空目录）
    """
    def _onerr(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
        except Exception:
            pass
        try:
            func(p)
            return
        except Exception:
            pass
        # 目录本身仍被占用：再递归清一次
        if os.path.isdir(p):
            try:
                _remove_dir_robust(p)
            except Exception:
                pass

    try:
        if os.path.isdir(path):
            try:
                shutil.rmtree(path, onexc=_onerr)
            except TypeError:          # 旧 Python 没有 onexc
                shutil.rmtree(path, onerror=_onerr)
    except Exception:
        pass
    return not os.path.exists(path)


def delete_project(folder_name: str) -> bool:
    """删除整个项目目录（含截图）；并从排序表移除。不存在/未删干净返回 False。"""
    folder_name = slugify(folder_name)
    d = os.path.join(PROJECTS_DIR, folder_name)
    if not os.path.isdir(d):
        return False
    if not _remove_dir_robust(d):
        return False
    try:
        s = load_settings()
        s["project_order"] = [x for x in s.get("project_order", []) if x != folder_name]
        save_settings(s)
    except Exception:
        pass
    return True


def reorder_projects(folders: List[str]) -> None:
    """持久化软件顺序（folder 名列表）。"""
    s = load_settings()
    s["project_order"] = [slugify(x) for x in folders]
    save_settings(s)


def copy_project(src_folder: str, dst_name: str) -> str:
    """整体复制项目目录（含 images 截图）到新名称，并把 project 名改为 dst_name。

    返回新 folder 名。源不存在抛 FileNotFoundError；目标已存在抛 FileExistsError。
    """
    src_folder = slugify(src_folder)
    src = os.path.join(PROJECTS_DIR, src_folder)
    dst_folder = slugify(dst_name)
    dst = os.path.join(PROJECTS_DIR, dst_folder)
    if not os.path.isdir(src):
        raise FileNotFoundError(src_folder)
    if os.path.exists(dst):
        raise FileExistsError(dst_folder)
    shutil.copytree(src, dst)
    # 副本不继承「勾选功能」等项目级 UI 状态（复制的是项目内容，不是上次的运行选择）
    try:
        os.remove(os.path.join(dst, UI_STATE_FILE))
    except OSError:
        pass
    # 把副本的项目显示名改为新名称（save 按 project.name 推导目录，正好写回副本）
    proj = load_project(dst_folder)
    if proj is not None:
        proj.name = dst_name
        save_project(proj)
    return dst_folder


# ------------------------------------------------------------------
# 项目级 UI 状态（projects/<项目>/ui_state.json）
# 只存「上次的运行选择」这类界面态，不属于项目内容：
#   checked_flow_ids  勾选用于批量/循环运行的功能 id
# ★单独一个文件的原因：save_project 只重写 project.json / nodes / flows，
#   不会碰它；rename_project_folder 整目录 os.rename → 状态自动跟随；
#   delete_project rmtree → 状态自动清除；build_scheme 走 proj.to_dict()
#   → 不会混进 .ag 方案。若塞进 project.json 的 meta，每次保存都会被冲掉。
# ------------------------------------------------------------------

UI_STATE_FILE = "ui_state.json"


def ui_state_path(folder_name: str) -> str:
    return os.path.join(project_dir(folder_name), UI_STATE_FILE)


def _sanitize_intervals(raw) -> dict:
    """校验并规范化「按功能的间隔运行记忆」。坏项丢弃，绝不抛。"""
    out = {}
    if not isinstance(raw, dict):
        return out
    for fid, cfg in raw.items():
        if not isinstance(fid, str) or not fid or not isinstance(cfg, dict):
            continue
        try:
            mode = cfg.get("mode", "end")
            if mode not in ("start", "end"):
                mode = "end"
            sec = int(cfg.get("seconds", 600))
            jit = int(cfg.get("jitter", 0))
            rnd = int(cfg.get("rounds", 0) or 0)
        except Exception:
            continue
        if sec < 1:
            sec = 600
        if jit < 0:
            jit = 0
        if rnd < 0:
            rnd = 0
        if rnd > 999999:
            rnd = 999999
        out[fid] = {"mode": mode, "seconds": sec, "jitter": jit, "rounds": rnd}
    return out


def load_ui_state(folder_name: str) -> dict:
    """读取项目级 UI 状态；文件缺失或损坏时回退空值，绝不抛。"""
    empty = {"checked_flow_ids": [], "interval_by_flow": {}}
    try:
        path = ui_state_path(folder_name)
        if os.path.isfile(path):
            data = _read_json(path)
            if isinstance(data, dict):
                ids = data.get("checked_flow_ids", [])
                if isinstance(ids, list):
                    empty["checked_flow_ids"] = [x for x in ids if isinstance(x, str)]
                empty["interval_by_flow"] = _sanitize_intervals(
                    data.get("interval_by_flow", {}))
    except Exception:
        pass
    return empty


def save_ui_state(folder_name: str, state: dict) -> bool:
    """写项目级 UI 状态（读-改-写合并：只更新传入字段，其余保留）。

    原子写 + 内容未变不重写。返回是否写盘。
    ★合并写：勾选 id 与按功能的间隔记忆各自防抖保存，任何一方写入都不能冲掉另一方。
    """
    current = load_ui_state(folder_name)
    if isinstance(state, dict):
        if "checked_flow_ids" in state:
            raw = state.get("checked_flow_ids", [])
            ids = [x for x in raw if isinstance(x, str)] if isinstance(raw, list) else []
            seen = set()
            uniq = []
            for i in ids:
                if i and i not in seen:
                    seen.add(i)
                    uniq.append(i)
            current["checked_flow_ids"] = uniq
        if "interval_by_flow" in state:
            current["interval_by_flow"] = _sanitize_intervals(
                state.get("interval_by_flow", {}))
    return _write_json_if_changed(ui_state_path(folder_name), current)


# ------------------------------------------------------------------
# v2 拆分存储：原子写 + 内容未变不重写
# ------------------------------------------------------------------

def _write_json_if_changed(path: str, obj) -> bool:
    """内容与现有文件一致则跳过；否则原子重写。返回是否写盘。"""
    text = json.dumps(obj, ensure_ascii=False, indent=2)
    try:
        with open(path, "r", encoding="utf-8") as f:
            if f.read() == text:
                return False
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)
    return True


def _read_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _is_library_node(node) -> bool:
    # 与前端口径一致：in_library 不是显式 False 的都算节点库节点
    return getattr(node, "in_library", True) is not False


def save_project(project: Project) -> str:
    """把项目以 v2 拆分结构落盘（增量：只重写变化的文件）。返回元信息文件路径。"""
    ensure_dirs()
    root = project_dir(project.name)
    os.makedirs(root, exist_ok=True)
    meta_path = os.path.join(root, META_FILE)
    old_meta = {}
    try:
        old_meta = _read_json(meta_path)
    except OSError:
        pass
    flow_dirs_old = dict(old_meta.get("flow_dirs", {}))

    # 1) 功能子文件夹：以功能名命名，改名则文件夹跟随；目标名被占用（重名）
    #    时保留旧文件夹或加后缀，避免冲突。
    used_dirs = set()
    flow_dirs = {}
    for flow in project.flows:
        base = slugify(flow.name)
        prev = flow_dirs_old.get(flow.id)
        if base not in used_dirs:
            cand = base
        elif prev and prev not in used_dirs:
            cand = prev
        else:
            k = 1
            while f"{base}_{k}" in used_dirs:
                k += 1
            cand = f"{base}_{k}"
        used_dirs.add(cand)
        flow_dirs[flow.id] = cand

    # 2) 节点归属：库节点 nodes/；私有节点 flows/<f>/nodes/
    flow_of_node = {}
    for flow in project.flows:
        for st in flow.steps:
            if getattr(st, "kind", "node") == "node" and getattr(st, "node_id", ""):
                flow_of_node.setdefault(st.node_id, flow.id)
    fallback_flow = project.flows[0].id if project.flows else ""

    lib_dir = os.path.join(root, "nodes")
    expected_node_files = set()
    for node in project.nodes:
        if _is_library_node(node):
            fpath = os.path.join(lib_dir, node.id + ".json")
        else:
            owner = flow_of_node.get(node.id, fallback_flow)
            fdir = flow_dirs.get(owner)
            if fdir:
                fpath = os.path.join(root, "flows", fdir, "nodes", node.id + ".json")
            else:
                fpath = os.path.join(lib_dir, node.id + ".json")
        expected_node_files.add(os.path.normcase(os.path.abspath(fpath)))
        _write_json_if_changed(fpath, node.to_dict())

    # 3) 功能 flow.json
    for flow in project.flows:
        fdir = flow_dirs[flow.id]
        fpath = os.path.join(root, "flows", fdir, "flow.json")
        payload = {
            "id": flow.id, "name": flow.name,
            "jitter_px": flow.jitter_px, "repeat_count": flow.repeat_count,
            "bezier_on": flow.bezier_on, "bezier_chaos": flow.bezier_chaos,
            "steps": [s.to_dict() for s in flow.steps],
        }
        _write_json_if_changed(fpath, payload)

    # 4) 元信息
    meta = {
        "storage_version": STORAGE_VERSION,
        "name": project.name,
        "window_title": project.window_title,
        "process_name": project.process_name,
        "ref_width": project.ref_width,
        "ref_height": project.ref_height,
        "flow_dirs": flow_dirs,
        "flow_order": [f.id for f in project.flows],
    }
    _write_json_if_changed(meta_path, meta)

    # 5) 清理已删除节点的孤儿文件
    #    ★仍被任何流程步骤引用的节点【绝不删除】（即使本次 project.nodes 里暂时没有它）。
    #      这是防止“前端偶发丢节点 → 保存 → 永久删光”的最后一道保险。
    referenced = set(flow_of_node.keys())
    trash_root = os.path.join(root, ".trash")
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    flows_root = os.path.join(root, "flows")
    _prune_node_files(lib_dir, expected_node_files, referenced,
                      os.path.join(trash_root, ts, "nodes"))

    # 6) 功能子文件夹：保留的清理孤儿节点；不再保留的整目录移到 .trash（不永久删）
    keep = set(flow_dirs.values())
    if os.path.isdir(flows_root):
        for fdir in os.listdir(flows_root):
            fpath = os.path.join(flows_root, fdir)
            if not os.path.isdir(fpath):
                continue
            if fdir in keep:
                _prune_node_files(os.path.join(fpath, "nodes"),
                                  expected_node_files, referenced,
                                  os.path.join(trash_root, ts, "flows", fdir, "nodes"))
            else:
                dst = os.path.join(trash_root, ts, "flows", fdir)
                try:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if os.path.exists(dst):
                        _remove_dir_robust(dst)
                    os.rename(fpath, dst)
                except Exception:
                    _remove_dir_robust(fpath)

    return meta_path


def _prune_node_files(directory: str, keep_abs: set,
                      protect_ids: Optional[set] = None,
                      trash_dir: Optional[str] = None) -> None:
    """清理目录里已不在 expected 集合里的节点文件。

    ★protect_ids 中的 id（仍被流程引用）一律跳过，绝不删除。
    ★trash_dir 给定时把要删的文件“移动”过去而不是永久删除（可恢复）。
    """
    if not os.path.isdir(directory):
        return
    protect_ids = protect_ids or set()
    for fname in os.listdir(directory):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(directory, fname)
        if os.path.normcase(os.path.abspath(fpath)) in keep_abs:
            continue
        if fname[:-5] in protect_ids:
            continue
        try:
            if trash_dir:
                os.makedirs(trash_dir, exist_ok=True)
                os.replace(fpath, os.path.join(trash_dir, fname))
            else:
                os.remove(fpath)
        except OSError:
            pass


def load_project(folder_name: str) -> Optional[Project]:
    """加载项目。v2 直接组装；v1 单文件先自动迁移（备份原文件）再组装。"""
    folder_name = slugify(folder_name)
    version = project_storage_version(folder_name)
    if version == 0:
        return None
    if version == 1:
        _migrate_v1_to_v2(folder_name)
    return _load_v2(folder_name)


def _migrate_v1_to_v2(folder: str) -> None:
    """旧单文件 project.json5 → v2：先备份，再拆分落盘。"""
    legacy = _legacy_path_of(folder)
    with open(legacy, "r", encoding="utf-8") as f:
        data = json5.load(f)
    project = Project.from_dict(data)
    backup = legacy + ".bak"
    if not os.path.exists(backup):
        shutil.copy2(legacy, backup)
    save_project(project)
    try:
        os.remove(legacy)   # 备份保留，旧单文件移除以免重复识别
    except OSError:
        pass


def _load_v2(folder: str) -> Optional[Project]:
    root = os.path.join(PROJECTS_DIR, folder)
    meta_path = os.path.join(root, META_FILE)
    try:
        meta = _read_json(meta_path)
    except OSError:
        return None

    nodes_by_id = {}

    def _load_nodes_in(directory: str):
        if not os.path.isdir(directory):
            return
        for fname in os.listdir(directory):
            if not fname.endswith(".json"):
                continue
            try:
                nd = _read_json(os.path.join(directory, fname))
                nid = nd.get("id") or fname[:-5]
                nd["id"] = nid
                nodes_by_id[nid] = nd
            except Exception:
                continue

    _load_nodes_in(os.path.join(root, "nodes"))
    flows_root = os.path.join(root, "flows")
    if os.path.isdir(flows_root):
        for fdir in os.listdir(flows_root):
            _load_nodes_in(os.path.join(flows_root, fdir, "nodes"))

    flow_dirs = meta.get("flow_dirs", {})
    order = meta.get("flow_order") or []
    flows = []
    seen = set()
    for fid in order:
        fdir = flow_dirs.get(fid)
        if not fdir:
            continue
        fpath = os.path.join(flows_root, fdir, "flow.json")
        if os.path.isfile(fpath):
            try:
                flows.append(_read_json(fpath))
                seen.add(fid)
            except Exception:
                pass
    if os.path.isdir(flows_root):
        for fdir in os.listdir(flows_root):
            fpath = os.path.join(flows_root, fdir, "flow.json")
            if os.path.isfile(fpath):
                try:
                    fd = _read_json(fpath)
                    if fd.get("id") not in seen:
                        flows.append(fd)
                except Exception:
                    pass

    assembled = {
        "name": meta.get("name", folder),
        "window_title": meta.get("window_title", ""),
        "process_name": meta.get("process_name", ""),
        "ref_width": meta.get("ref_width", 1920),
        "ref_height": meta.get("ref_height", 1080),
        "nodes": list(nodes_by_id.values()),
        "flows": flows,
    }
    return Project.from_dict(assembled)


# 旧 v1 文件：仅读取开头的 name 字段（管理弹窗只需显示名）
_NAME_RE = re.compile(r'"?name"?\s*:\s*"((?:\\.|[^"\\])*)"')


def project_display_name(folder_name: str) -> str:
    """轻量读取项目显示名；失败时回退 folder 名。优先 v2 元信息。"""
    meta_path = _meta_path_of(folder_name)
    if os.path.isfile(meta_path):
        try:
            val = _read_json(meta_path).get("name", "")
            if val and val.strip():
                return val
        except Exception:
            pass
    legacy = _legacy_path_of(folder_name)
    try:
        with open(legacy, "r", encoding="utf-8") as f:
            head = f.read(4096)
        m = _NAME_RE.search(head)
        if m:
            val = json.loads('"' + m.group(1) + '"')
            if val and val.strip():
                return val
    except Exception:
        pass
    return folder_name


def project_names() -> dict:
    """一次性返回 {folder: 显示名}（管理弹窗用，轻量）。"""
    result = {}
    for folder in list_projects():
        result[folder] = project_display_name(folder)
    return result


def rename_project_folder(old_name: str, new_name: str) -> bool:
    old = project_dir(old_name)
    new = project_dir(new_name)
    if old == new or not os.path.isdir(old):
        return False
    if os.path.exists(new):
        # 目标是「有效项目」= 真冲突，拒绝；只是残留/空目录 → 稳妥清掉后继续改名
        if project_storage_version(slugify(new_name)) != 0:
            return False
        if not _remove_dir_robust(new):
            return False
    try:
        os.rename(old, new)
    except Exception:
        return False
    return True


def image_path(project_name: str, image_file: str) -> str:
    return os.path.join(project_dir(project_name), "images", image_file)


# ------------------------------------------------------------------
# 方案导入导出（.ag：单个 UTF-8 JSON，节点截图以 base64 内嵌，便于分享）
# ------------------------------------------------------------------

SCHEME_FORMAT = "autotrigger"
SCHEME_VERSION = 1
# 注：已解除 .ag 导入容量限制（原 5MB 上限）。再大的方案也允许读取，
# 严格格式校验仍保留，防止损坏/别家文件导致崩溃。


def build_scheme(folder_name: str) -> dict:
    """从已落盘项目（v2 拆分结构）读取并打包成 .ag 方案 dict。"""
    proj = load_project(folder_name)
    if proj is None:
        raise ValueError("项目不存在或已损坏")
    images = {}
    for node in proj.nodes:
        fname = getattr(node, "image", "") or ""
        if not fname or fname in images:
            continue
        if fname != os.path.basename(fname):   # 只接受 images 目录内的纯文件名
            continue
        path = image_path(proj.name, fname)
        if os.path.isfile(path):
            try:
                with open(path, "rb") as f:
                    images[fname] = base64.b64encode(f.read()).decode("ascii")
            except Exception:
                pass
    return {
        "format": SCHEME_FORMAT,
        "version": SCHEME_VERSION,
        "exported_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "project": proj.to_dict(),
        "images": images,
    }


def write_scheme(path: str, scheme: dict) -> None:
    """把方案写成标准 UTF-8 JSON（.ag）。"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scheme, f, ensure_ascii=False, indent=2)


def read_scheme(path: str) -> dict:
    """读取并严格校验 .ag 方案。

    任何不符都抛 ValueError(中文消息)，不把原生异常泄漏给界面，保证喂入
    别家软件的同名 .ag / 损坏文件也绝不会让程序崩。
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        raise ValueError("不是有效的 AutoTrigger 方案文件（内容无法解析）")
    if not isinstance(data, dict):
        raise ValueError("不是有效的 AutoTrigger 方案文件")
    if data.get("format") != SCHEME_FORMAT:
        raise ValueError("不是 AutoTrigger 方案文件（格式标识不符）")
    if data.get("version") != SCHEME_VERSION:
        raise ValueError(f"方案版本不受支持（version={data.get('version')}）")
    proj = data.get("project")
    if not isinstance(proj, dict):
        raise ValueError("方案缺少项目数据")
    if not isinstance(proj.get("nodes"), list) or not isinstance(proj.get("flows"), list):
        raise ValueError("方案项目数据不完整")
    if "images" in data and not isinstance(data["images"], dict):
        raise ValueError("方案图片数据无效")
    return data


def _unique_project_name(name: str) -> str:
    """重名时显示名加 _1/_2…，直到 slug 后的文件夹名不与现有项目冲突。"""
    base = (name or "").strip() or "导入方案"
    existing = set(list_projects())
    candidate = base
    i = 1
    while slugify(candidate) in existing:
        candidate = f"{base}_{i}"
        i += 1
    return candidate


def import_scheme(scheme: dict) -> Tuple[str, Project]:
    """把已校验的方案落盘为新项目；重名自动 _1。返回 (folder, Project)。"""
    try:
        proj = Project.from_dict(scheme["project"])
    except Exception:
        raise ValueError("方案项目数据已损坏")
    proj.name = _unique_project_name(proj.name)
    save_project(proj)   # 以 v2 拆分结构落盘

    # 写图片：仅接受被节点引用的纯文件名，base64 解码失败则跳过该张
    images = scheme.get("images") or {}
    referenced = {getattr(n, "image", "") for n in proj.nodes}
    for fname, b64 in images.items():
        if not fname or fname != os.path.basename(fname) or fname not in referenced:
            continue
        try:
            raw = base64.b64decode(b64, validate=True)
        except Exception:
            continue
        if not raw:
            continue
        try:
            img = image_path(proj.name, fname)
            os.makedirs(os.path.dirname(img), exist_ok=True)
            with open(img, "wb") as f:
                f.write(raw)
        except Exception:
            continue
    return slugify(proj.name), proj


# ------------------------------------------------------------------
# 全局设置（settings.json，与具体项目无关）
# ------------------------------------------------------------------

SETTINGS_FILE = app_paths.settings_file()

DEFAULT_SETTINGS = {
    "theme": "auto",          # light / dark / auto（跟随系统）
    "ui_scale": "auto",       # 界面比例：auto=按屏幕分辨率自动 / 1 / 0.9 / 0.7 / 0.55 / 0.45 / 0.35
                              #   auto 规则见 ui_scale_for_screen()：
                              #   物理高 >2550（5K+）或「>1800 且 DPI≥175%」→ 1；>1800 → 0.9；
                              #   >1280 → 0.7；>980 → 0.55；>840 → 0.45；否则 0.35
    "interval_mode": "end",   # 间隔运行计时方式：start=从点击运行开始 / end=单次运行结束开始
    "interval_seconds": 600,  # 间隔运行间隔（秒），默认 10 分钟
    "interval_jitter": 0,     # 每轮间隔随机增加的最大秒数（实际额外等 0~该值）
    "stealth_alpha": 0.8,     # 摸鱼模式遮罩不透明度（0.30~0.95），记忆上次
    "project_order": [],      # 软件（项目）在列表中的自定义顺序（folder 名）
    "last_project": "",       # 上次打开的项目 folder 名（启动时自动回到它）
    "minimize_to_tray": True, # 关闭程序时缩小到托盘（× 隐藏到托盘）；False=点 × 直接退出
    "allow_cli_control": False, # 允许本机命令行（CLI）控制本程序（默认关；仅 127.0.0.1 + 令牌）
}


def load_settings() -> dict:
    """读取全局设置；文件缺失或损坏时回退默认值。"""
    try:
        if os.path.isfile(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json5.load(f)
            if isinstance(data, dict):
                merged = dict(DEFAULT_SETTINGS)
                merged.update({k: v for k, v in data.items()
                               if k in DEFAULT_SETTINGS})
                # 迁移旧键 close_no_tray（反向语义）→ minimize_to_tray
                if "minimize_to_tray" not in data and "close_no_tray" in data:
                    try:
                        merged["minimize_to_tray"] = not bool(data["close_no_tray"])
                    except Exception:
                        pass
                return merged
    except Exception:
        pass
    return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict) -> None:
    """把设置写回 settings.json。"""
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json5.dump(settings, f, indent=2, ensure_ascii=False)


def system_is_light() -> bool:
    """读取 Windows 注册表判断系统当前是否为浅色主题。

    非 Windows 或读取失败时默认返回 False（按深色处理）。
    """
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return bool(value)
    except Exception:
        return False


def resolve_theme(mode: str) -> str:
    """把 light/dark/auto 解析成实际生效的 light/dark。"""
    if mode == "light":
        return "light"
    if mode == "dark":
        return "dark"
    return "light" if system_is_light() else "dark"


# ------------------------------------------------------------------
# 界面比例（固定画布 + 整体缩放）
#
# 设计基准：CSS 视口恒为 1280 × 820（前端按这个尺寸排版，永不改变）。
#   K = UI_BASE × userScale      1 CSS px : K 物理 px
#   窗口物理尺寸 = round(1280 × K) × round(820 × K)      （与系统 DPI 无关）
#   WebView2.ZoomFactor = K / (系统 DPI / 96)            （把系统 DPI 完整抵消掉）
# 于是：元素物理 = CSS px × 2 × userScale，DPI 被约掉，只有缩放档位影响观感。
#
# auto 档由 ui_scale_for_screen() 按【物理屏高 + DPI 缩放】决定，规则见该函数。
#
# ui_scale 一律以【字符串】存取（"auto" 或 "1"/"0.9"/"0.7"/"0.55"/"0.45"/"0.35"），
# 避免 JSON 里 1.0 这类浮点与前端 data 属性、托盘勾选比较时对不上。
# ------------------------------------------------------------------

UI_SCALE_AUTO = "auto"
UI_SCALES = ("1", "0.9", "0.7", "0.55", "0.45", "0.35")
UI_SCALE_LABELS = {"auto": "自动", "1": "100%", "0.9": "90%", "0.7": "70%",
                   "0.55": "55%", "0.45": "45%", "0.35": "35%"}
UI_DESIGN_W, UI_DESIGN_H = 1280, 820   # CSS 视口（设计稿），恒定不变
UI_BASE = 2.0                          # 1 倍定义：1 CSS px = 2 物理 px（200% 屏的现状）
UI_SCALE_1X_MIN_H = 2550               # 自动档：物理高 > 2550（5K 及以上）直接 1 倍
UI_DPI_1X = 1.75                       # 自动档：DPI 缩放 ≥ 175% 时，0.9 档升级为 1 倍


def normalize_ui_scale(value) -> Optional[str]:
    """把任意输入规范成 ui_scale 合法取值；非法返回 None。

    容错：0.70 / "1.0" / 70 / "70%" / 1 都归一到上表里的短字符串。
    """
    if value is None:
        return None
    s = str(value).strip().lower()
    if s == UI_SCALE_AUTO:
        return UI_SCALE_AUTO
    s = s.rstrip("%")
    try:
        f = float(s)
    except Exception:
        return None
    if f > 10:                 # 允许直接写百分数（70 / 70%）
        f = f / 100.0
    for c in UI_SCALES:
        if abs(f - float(c)) < 1e-6:
            return c
    return None


def ui_scale_for_screen(phys_h: int, dpi_scale: float = 1.0) -> str:
    """按屏幕【物理】高度 + 系统 DPI 缩放选自动档。

    基础阈值照搬用户 n8n 启动器（>1800/>1280/>980/>840/else），另加两条：
      · 物理高 > 2550（5K 及以上）→ 直接 1 倍：屏幕足够大，1 倍也不会占满。
      · 物理高 > 1800 且 DPI ≥ 175% → 1 倍：高 DPI 屏观感偏小，
        把 0.9 档让给 150% 及以下缩放的 3K/4K 屏。
    """
    try:
        dpi_scale = float(dpi_scale) or 1.0
    except Exception:
        dpi_scale = 1.0
    if phys_h > UI_SCALE_1X_MIN_H:
        return "1"                          # 5K / 6K / 8K：一律 1 倍
    if phys_h > 1800:
        # 3K/4K 高屏：默认 0.90；系统缩放 ≥175% 时元素偏小，改用 1.00
        return "1" if dpi_scale >= UI_DPI_1X else "0.9"
    if phys_h > 1280:
        return "0.7"
    if phys_h > 980:
        return "0.55"
    if phys_h > 840:
        return "0.45"
    return "0.35"


def ui_geometry(mode: str, dpi_scale: float, phys_h: int):
    """算出一档的实际几何。

    返回 (scale_str, phys_w, phys_h, zoom_factor)：
      scale_str  —— 归一后的档位（"auto" 会被解析成具体档位）
      phys_w/h   —— WinForms Form.Size（物理像素，与系统 DPI 无关）
      zoom_factor—— WebView2.ZoomFactor（K / (dpi/96)，完整抵消系统 DPI）
    """
    try:
        dpi_scale = float(dpi_scale) or 1.0
    except Exception:
        dpi_scale = 1.0
    s = normalize_ui_scale(mode)
    if s is None or s == UI_SCALE_AUTO:
        # 自动档要看系统 DPI：≥175% 的 3K/4K 屏会升级到 1 倍
        s = ui_scale_for_screen(phys_h, dpi_scale)
    k = UI_BASE * float(s)
    return (s, int(round(UI_DESIGN_W * k)), int(round(UI_DESIGN_H * k)),
            k / dpi_scale)
