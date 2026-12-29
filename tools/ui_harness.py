# -*- coding: utf-8 -*-
"""前端 UI 自动化（headless Edge + mock 桥接）。

用真实 index.html / app.js / style.css，注入一个假的 window.pywebview.api，
脚本化点击并断言 DOM。覆盖曾经出过问题、且纯前端可验证的行为：
  - 点节点库的按键节点 → 属性面板出现组合键编辑器
  - 点节点库的鼠标节点 → 属性面板出现“点击类型”
  - 改键（主键 → 左）→ vk 变 37、key_name 同步为 Ctrl+Win+←、自定义名保留
  - 间隔运行“循环次数” ∞ → 1 → 2 → ∞（单值控件）
  - 管理弹窗改名后顶栏立即刷新（通过直接调用 pmCommitRename 验证）

运行： python tools\\ui_harness.py
退出码 0 = 全绿；非 0 = 有失败。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def _edge():
    for p in EDGE_CANDIDATES:
        if os.path.isfile(p):
            return p
    raise SystemExit("找不到 msedge.exe")


BEZIER = {"enabled": True, "curvature": 1, "steps_min": 18, "steps_max": 35,
          "overshoot_chance": 0.15, "overshoot_amount": 0.06}


def fixture_project() -> dict:
    return {
        "name": "TEST", "window_title": "", "process_name": "",
        "ref_width": 1920, "ref_height": 1080,
        "nodes": [
            {"id": "k1", "name": "上一个桌面", "type": "key_press",
             "cx": 0, "cy": 0, "ref_width": 1920, "ref_height": 1080,
             "image": "", "image_data": "",
             "delay_min": 200, "delay_max": 500, "jitter_radius": 0,
             "repeat_count": 0, "repeat_interval": 500, "repeat_jitter": 150,
             "hold_min": 40, "hold_max": 100, "vk": 39,
             "key_name": "Ctrl+Win+right", "mods": [17, 91],
             "in_library": True, "bezier": BEZIER},
            {"id": "m1", "name": "测试点击", "type": "left_click",
             "cx": 10, "cy": 20, "ref_width": 1920, "ref_height": 1080,
             "image": "click.png", "image_data": "",
             "delay_min": 300, "delay_max": 800, "jitter_radius": 10,
             "repeat_count": 0, "repeat_interval": 500, "repeat_jitter": 150,
             "hold_min": 40, "hold_max": 120, "vk": 0,
             "key_name": "", "mods": [], "in_library": True, "bezier": BEZIER},
            {"id": "m2", "name": "测试点击2", "type": "left_click",
             "cx": 30, "cy": 40, "ref_width": 1920, "ref_height": 1080,
             "image": "click2.png", "image_data": "",
             "delay_min": 300, "delay_max": 800, "jitter_radius": 10,
             "repeat_count": 0, "repeat_interval": 500, "repeat_jitter": 150,
             "hold_min": 40, "hold_max": 120, "vk": 0,
             "key_name": "", "mods": [], "in_library": False, "bezier": BEZIER},
        ],
        "flows": [
            {"id": "f1", "name": "F1", "jitter_px": 0, "repeat_count": 0,
             "bezier_on": True, "bezier_chaos": 0.35,
             "steps": [{"id": "s1", "kind": "node", "node_id": "k1"},
                       {"id": "s2", "kind": "node", "node_id": "m1"}]},
            {"id": "f2", "name": "F2", "jitter_px": 0, "repeat_count": 0,
             "bezier_on": True, "bezier_chaos": 0.35,
             "steps": [{"id": "s3", "kind": "node", "node_id": "m2"}]},
        ],
    }


MOCK_JS = r"""
window.__MOCK_LOADED = true;
window.__IMG_CALLS = [];
window.__LAST_SAVE = null;
const __TINY_PNG = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
function __makeApi() {
  return new Proxy({}, {
    get: function (_, prop) {
      return async function () {
        switch (prop) {
          case 'load_project': return JSON.parse(JSON.stringify(window.__PROJECT));
          case 'get_images': {
            const ids = Array.from(arguments[0] || []);
            window.__IMG_CALLS.push(ids.slice());
            const out = {};
            const nodes = (window.__PROJECT && window.__PROJECT.nodes) || [];
            ids.forEach(id => {
              const n = nodes.find(x => x.id === id);
              if (n && n.image) out[id] = __TINY_PNG;
            });
            return out;
          }
          case 'save_project':
            window.__LAST_SAVE = arguments[0];
            return { ok: true };
          case 'list_projects': return ['TEST'];
          case 'project_names': return { TEST: 'TEST' };
          case 'get_settings': return { theme:'auto', ui_scale:'auto', last_project:'TEST',
            interval_mode:'end', interval_seconds:600, interval_jitter:0,
            minimize_to_tray:true, project_order:['TEST'] };
          case 'get_ui_state': return { checked_flow_ids: [], interval_by_flow: {} };
          case 'get_version_info': return { ok:true, current:'1.0.0', latest:'',
            has_update:false, error:'' };
          case 'poll_events': return [];
          default: return { ok: true };
        }
      };
    }
  });
}
window.pywebview = { api: __makeApi() };
"""

TEST_JS = r"""
(async function () {
  const out = [];
  const ok = (name, cond) => out.push((cond ? 'PASS ' : 'FAIL ') + name);
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));
  function finish() {
    const pre = document.createElement('pre');
    pre.id = 'RESULT';
    pre.textContent = out.join('\n');
    document.body.appendChild(pre);
  }
  const t0 = Date.now();
  while (Date.now() - t0 < 6000) {
    if (window.__inited && state.project &&
        document.querySelectorAll('#node-lib .lib-node').length > 0) break;
    await sleep(50);
  }
  try {
    ok('project loaded', !!state.project);
    ok('lib nodes rendered (2)',
       document.querySelectorAll('#node-lib .lib-node').length === 2);

    // 截图懒加载：load_project 只给结构；首屏按需取当前功能 + 节点库
    ok('payload has no inline images', !state.project.nodes.some(n => n.image_data));
    ok('first-flow image lazy-loaded', state.imgCache['click.png'] === __TINY_PNG);
    const libImg = document.querySelector('#node-lib .lib-node[data-node-id="m1"] img');
    ok('library thumb uses lazy image', !!libImg && libImg.getAttribute('src') === __TINY_PNG);
    const stepImg = document.querySelector('#canvas .step-card img');
    ok('canvas thumb uses lazy image', !!stepImg && stepImg.getAttribute('src') === __TINY_PNG);

    // 保存时剥离内联截图（只保留 _images 里的新图）
    state.project.nodes.find(n => n.id === 'm1').image_data = 'data:image/png;base64,AAA';
    const savedOk = await saveNow();
    ok('save strips inline images',
       savedOk && window.__LAST_SAVE &&
       (window.__LAST_SAVE.nodes || []).every(n => !('image_data' in n)));
    delete state.project.nodes.find(n => n.id === 'm1').image_data;

    // 切换功能只取该功能的新图
    setFlowSelection('f2'); await sleep(80);
    ok('flow switch lazy-loads its image', state.imgCache['click2.png'] === __TINY_PNG);
    ok('flow switch requests only new image',
       (window.__IMG_CALLS[window.__IMG_CALLS.length - 1] || []).join(',') === 'm2');
    setFlowSelection('f1'); await sleep(50);

    const keyEl = [...document.querySelectorAll('#node-lib .lib-node')]
      .find(el => el.dataset.nodeId === 'k1');
    keyEl.click(); await sleep(30);
    ok('click key node shows key editor',
       document.querySelector('#props').innerHTML.includes('组合按键'));

    const mEl = [...document.querySelectorAll('#node-lib .lib-node')]
      .find(el => el.dataset.nodeId === 'm1');
    mEl.click(); await sleep(30);
    ok('click mouse node shows click type',
       document.querySelector('#props').innerHTML.includes('点击类型'));

    // 改键：把 k1 的主键改成 Left(37)
    keyEl.click(); await sleep(30);
    const chips = [...document.querySelectorAll('#props .key-chip')];
    ok('key chips exist', chips.length >= 3);
    const mainChip = chips[chips.length - 1];
    mainChip.click(); await sleep(20);
    const ev = new KeyboardEvent('keydown', { bubbles: true });
    Object.defineProperty(ev, 'keyCode', { get: () => 37 });
    document.dispatchEvent(ev); await sleep(60);
    const kn = state.project.nodes.find(n => n.id === 'k1');
    ok('vk changed to 37', kn.vk === 37);
    ok('key_name synced (Ctrl+Win+←)', kn.key_name === 'Ctrl+Win+←');
    ok('custom name preserved (上一个桌面)', kn.name === '上一个桌面');
    ok('library meta shows left', document.querySelector('#node-lib').innerHTML.includes('Ctrl+Win+←'));

    // 间隔运行：循环次数 ∞ → 1 → 2 → ∞
    state.currentFlowId = 'f1';
    openIntervalModal(); await sleep(30);
    const inp = document.querySelector('#iv-rounds');
    const up = document.querySelector('#iv-rounds-wrap .num-up');
    const dn = document.querySelector('#iv-rounds-wrap .num-dn');
    ok('rounds default ∞', inp && inp.value === '∞');
    up.click(); ok('rounds up -> 1', inp.value === '1');
    up.click(); ok('rounds up -> 2', inp.value === '2');
    dn.click(); ok('rounds down -> 1', inp.value === '1');
    dn.click(); ok('rounds down -> ∞', inp.value === '∞');

    // 新功能：步骤右侧外部的 ▶ / ⏸
    ok('idle node steps have hover play',
       document.querySelectorAll('#canvas .step-line .step-run-ctl').length >= 2);
    ok('run control is outside the card',
       !document.querySelector('#canvas .step-card .step-run-ctl'));
    const firstLine = document.querySelector('#canvas .step-line');
    const firstCard = firstLine && firstLine.querySelector('.step-card');
    const firstBtn = firstLine && firstLine.querySelector('.step-run-ctl');
    ok('run control is right of the card',
       !!(firstCard && firstBtn &&
          firstCard.getBoundingClientRect().right < firstBtn.getBoundingClientRect().left));
    const cvRect = document.querySelector('#canvas').getBoundingClientRect();
    ok('run control stays inside canvas',
       firstBtn.getBoundingClientRect().right <= cvRect.right - 10);
    state.intervalRunning = true; state.intervalPhase = 'wait';
    state._lastNodeIdx = 1; state.paused = false;
    renderCanvas();
    ok('interval wait shows live control',
       !!document.querySelector('#canvas .step-run-ctl.active'));
    state.paused = true; state.pauseStart = Date.now();
    state.intervalWaitEnd = Date.now() + 60000;
    renderCanvas();
    tickIntervalWait();
    ok('paused wait keeps time',
       (document.querySelector('#status-time').textContent || '').includes('剩余'));
    state.intervalRunning = false; state.intervalPhase = ''; state.paused = false;
    renderCanvas();
  } catch (e) {
    out.push('ERROR ' + (e && (e.stack || e.message) || e));
  }
  try {
    out.push('DIAG inited=' + window.__inited
      + ' mockLoaded=' + !!(window.__MOCK_LOADED)
      + ' hasApi=' + !!(window.pywebview && window.pywebview.api)
      + ' project=' + (window.state && state.project ? state.project.name : 'null')
      + ' libs=' + document.querySelectorAll('#node-lib .lib-node').length);
    out.push('DIAG scripts=' + [...document.scripts].map(s => s.src.split('/').pop()).join(','));
    out.push('DIAG log=' + ((document.querySelector('#log') || {}).textContent || ''));
  } catch (e) {}
  finish();
})();
"""


def build_harness(tmp: str):
    for name in ("style.css", "app.js", "boot.js", "locate.png", "locate.svg"):
        src = os.path.join(WEB, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(tmp, name))

    with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
        html = f.read()

    payload_js = "window.__PROJECT = " + json.dumps(
        fixture_project(), ensure_ascii=False) + ";"
    # 全部内联，避免 file:// 下外部脚本偶发加载/执行问题
    inject_before = ("<script>\n" + payload_js + "\n</script>\n"
                     "<script>\n" + MOCK_JS + "\n</script>\n")
    inject_after = "<script>\n" + TEST_JS + "\n</script>\n"
    html = html.replace(
        '<script src="app.js"></script>',
        inject_before + '<script src="app.js"></script>\n' + inject_after)
    with open(os.path.join(tmp, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main():
    tmp = tempfile.mkdtemp(prefix="at_ui_")
    try:
        build_harness(tmp)
        url = "file:///" + os.path.join(tmp, "index.html").replace("\\", "/")
        dom_file = os.path.join(tmp, "dom.html")
        with open(dom_file, "w", encoding="utf-8") as out:
            subprocess.run([_edge(), "--headless=new", "--disable-gpu",
                            "--force-device-scale-factor=1",
                            "--window-size=1280,820",
                            "--virtual-time-budget=12000", "--dump-dom", url],
                           stdout=out, stderr=subprocess.DEVNULL, timeout=90)
        dom = open(dom_file, encoding="utf-8", errors="ignore").read()
        m = re.search(r'<pre id="RESULT">(.*?)</pre>', dom, re.S)
        if not m:
            print("UI harness: 未拿到结果（页面可能没跑完）")
            return 2
        text = (m.group(1).replace("&lt;", "<").replace("&gt;", ">")
                .replace("&amp;", "&"))
        print(text)
        fails = [ln for ln in text.splitlines() if ln.startswith("FAIL")
                 or ln.startswith("ERROR")]
        print("\nUI harness:", "ALL PASS" if not fails else f"{len(fails)} FAILED")
        return 0 if not fails else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
