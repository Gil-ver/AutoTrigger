/* ============================================================
   AutoTrigger 前端逻辑（原生 JS）
   ============================================================ */

// ---------- 内联 SVG 图标（线性，ROG 风格） ----------
const ICONS = {
  logo: '<svg viewBox="0 0 357.45 404.83" fill-rule="evenodd" clip-rule="evenodd" shape-rendering="geometricPrecision"><defs><linearGradient id="tbgLogo" gradientUnits="userSpaceOnUse" x1="-42.97" y1="74.42" x2="400.42" y2="330.41"><stop offset="0" stop-color="#1E6FFF"/><stop offset="1" stop-color="#45E0FF"/></linearGradient></defs><g fill="currentColor"><path d="M344.58 312.98l-76.55 44.2c-0.44,0.25 -0.89,0.49 -1.34,0.71l-75.45 43.56c-8,4.64 -17.5,4.33 -24.98,0.03l-0.05 0.09 -52.28 -30.18 16.29 -19.51 41.8 24.13 0 -32.09 -14.17 0 8.1 -9.45 6.07 0 0 -24.29 13.49 -8.1 0 32.39 6.07 0 8.1 9.45 -14.17 0 0 32.04 146.89 -84.81 0 -177.45 -75.57 -43.63 11.35 -22.36 76.74 44.3c8.58,4.95 13.12,14.22 12.46,23.48l0 175.63c0.01,9.39 -5.16,17.57 -12.81,21.85zm-72.24 -149.77l-76.07 -0.02 82.81 -163.15 -193.93 232.17 76.07 0.02 -82.81 163.15 193.93 -232.17zm-86.85 32.5l13.49 0 0 13.49 -13.49 0 0 13.49 -13.49 0 0 -13.49 -13.49 0 0 -13.49 13.49 0 0 -13.49 13.49 0 0 13.49zm-0.07 -101.08l0 -24.29 6.07 0 8.1 -9.45 -14.17 0 0 -32.05 36.5 21.07 16.29 -19.51 -46.98 -27.12 -0.03 0.05c-7.46,-4.3 -16.95,-4.62 -24.95,-0.01l-76.84 44.36 0.02 0.04 -76.55 44.2c-7.61,4.26 -12.76,12.38 -12.78,21.72l0 175.12c-0.9,9.45 3.65,19.01 12.41,24.07l73.06 42.18 11.35 -22.36 -71.89 -41.5 0 -177.45 146.89 -84.81 0 31.99 -14.17 0 8.1 9.45 6.07 0 0 32.39 13.49 -8.1zm73.23 15.56c2.19,1.9 4.31,3.87 6.36,5.92 19,19 31.76,44.23 34.96,72.37l-10.79 0c-3.49,-28 -17.39,-52.76 -37.69,-70.31l7.16 -7.98zm-93.86 -18.25c-50.37,6.29 -90.29,46.23 -96.54,96.61l-10.79 0c3.18,-28.17 15.95,-53.43 34.97,-72.44 19,-19 44.23,-31.76 72.37,-34.96l0 10.79zm-96.53 124.39c3.31,26.53 15.96,50.15 34.54,67.49l-7.16 7.98c-1.09,-1.01 -2.16,-2.05 -3.22,-3.1 -19,-19 -31.76,-44.23 -34.96,-72.37l10.79 0zm124.39 96.53c50.37,-6.29 90.29,-46.22 96.55,-96.61l10.79 0c-3.18,28.17 -15.95,53.43 -34.97,72.44 -19,19 -44.23,31.76 -72.37,34.96l0 -10.79zm93.85 -103.76l24.29 0 0 6.07 9.45 8.1 0 -14.17 12.14 0 0 -13.49 -12.14 0 0 -14.17 -9.45 8.1 0 6.07 -32.39 0 8.1 13.49zm-215.56 -13.41l-24.29 0 0 -6.07 -9.45 -8.1 0 14.17 -12.14 0 0 13.49 12.14 0 0 14.17 9.45 -8.1 0 -6.07 32.39 0 -8.1 -13.49z"/></g></svg>',
  minus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14"/></svg>',
  x: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  grid: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>',
  crosshair: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="7"/><path d="M12 2v4M12 18v4M2 12h4M18 12h4"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/></svg>',
  keyboard: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="2" y="6" width="20" height="12" rx="1"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M6 14h.01M18 14h.01M9 14h6"/></svg>',
  plus: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14M5 12h14"/></svg>',
  stop: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12"/></svg>',
  record: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="6"/></svg>',
  save: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 3h11l3 3v15H5z"/><path d="M8 3v5h7V3"/><rect x="8" y="13" width="8" height="5"/></svg>',
  listOrdered: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 6h13M4 12h13M4 18h13"/><path d="M19 9l2.5 3L19 15"/></svg>',
  shuffle: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 3h5v5"/><path d="M4 20L21 3"/><path d="M21 16v5h-5"/><path d="M15 15l6 6"/><path d="M4 4l4 4"/></svg>',
  play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 4l13 8-13 8V4z"/></svg>',
  pause: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="5" width="4" height="14"/><rect x="14" y="5" width="4" height="14"/></svg>',
  repeat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 2l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg>',
  loop: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/></svg>',
  timer: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l3 2M9 2h6"/></svg>',
  download: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3v12m0 0l-4-4m4 4l4-4M4 21h16"/></svg>',
  upload: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 15V3m0 0L8 7m4-4l4 4"/><path d="M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/></svg>',
  chevronDown: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9l6 6 6-6"/></svg>',
  chevronUp: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 15l6-6 6 6"/></svg>',
  trash: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>',
  mouse: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="7" y="3" width="10" height="18" rx="5"/><path d="M12 7v4"/></svg>',
  link: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.5 1.5"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.5-1.5"/></svg>',
  unlink: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 6l-2.5 2.5M14 11l3 3"/><path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-3.5-8.5"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 3.5 8.5"/></svg>',
  check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M5 13l4 4L19 7"/></svg>',
  dots: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/></svg>',
  gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
  eyeOff: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><path d="M1 1l22 22"/></svg>',
  eye: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"/><circle cx="12" cy="12" r="3"/></svg>',
  copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
  edit: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4Z"/></svg>',
  up: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M18 15l-6-6-6 6"/></svg>',
  down: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9l6 6 6-6"/></svg>',
  grip: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="9" cy="6" r="1.6"/><circle cx="15" cy="6" r="1.6"/><circle cx="9" cy="12" r="1.6"/><circle cx="15" cy="12" r="1.6"/><circle cx="9" cy="18" r="1.6"/><circle cx="15" cy="18" r="1.6"/></svg>',
};

function icon(name) { return ICONS[name] || ""; }

// ---------- 状态 ----------
const state = {
  projects: [],
  projectNames: {},       // folder -> 显示名（下拉列表显示用；folder 名会被 slugify 成下划线）
  project: null,          // 当前项目数据（镜像 models.to_dict 结构）
  currentFolder: "",      // 当前加载项目的 folder 名（未选择时为 ""）
  currentFlowId: null,
  selectedStepId: null,   // 画布选中（流程中的步骤）
  selectedLibNodeId: null, // 节点库选中（用于"加节点到流程"/"重新拾取更新"）
  running: false,
  runFlowId: null,
  runStart: 0,
  runTimer: null,
  paused: false,          // 暂停中（F9 切换；按钮与热键共用同一状态）
  pauseStart: 0,          // 本次暂停开始时刻（计时补偿用）
  pausedTotal: 0,         // 累计暂停毫秒（恢复时累加）
  saveTimer: null,
  newImages: {},          // node_id -> dataURL（新拾取截图，需随保存落盘）
  imgCache: {},           // image 文件名 -> dataURL（懒加载的旧截图，不参与保存）
  dirty: false,           // 有未保存修改（保存按钮变红）
  undoStack: [],          // 撤销快照栈（Ctrl+Z）
  savedSteps: "",         // 最近一次已保存/加载的各功能步骤快照（切换复原用）
  savedCanvasSig: "",     // 最近一次已保存/加载的画布签名（判断流程是否有未保存修改）
  themeMode: "auto",      // light / dark / auto
  uiScale: "auto",        // 界面比例：auto / "1" / "0.9" / "0.7" / "0.55" / "0.45" / "0.35"
  recording: false,       // 录制中
  intervalMode: "end",    // 间隔计时：start=从运行开始 / end=从单次结束
  intervalSeconds: 600,   // 间隔秒数
  intervalRunning: false, // 间隔循环运行中
  intervalPhase: "",      // run / wait
  intervalRound: 0,
  intervalTotal: 0,       // 本轮运行的总轮数（0=无限）
  intervalWaitEnd: 0,     // 等待阶段结束时间戳
  intervalTimer: null,
  runId: 0,               // 当前运行的代次（后端 start 返回；用于丢弃陈旧运行的收尾事件）
  _lastNodeIdx: -1,       // 最近执行过的“节点步骤”下标（供间隔等待时显示暂停/继续）
  checkedFlows: [],       // 勾选用于批量运行的功能 id
  intervalByFlow: {},     // 按功能记忆的间隔运行配置：flowId -> {mode, seconds, jitter}
  lastProject: "",        // 上次打开的项目 folder（启动时自动回到它）
  allowCli: false,        // 是否允许本机命令行控制（设置项 allow_cli_control）
  batchRunning: false,    // 批量运行中
  batchFlowId: null,      // 批量运行当前功能 id
  loopRunning: false,     // 循环运行中
  loopRound: 0,           // 当前轮数
  loopTotalRounds: 0,     // 计划总轮数（按时间模式为 0=不限）
  loopFlowId: null,       // 循环内当前功能 id
  loopStopMode: "rounds", // 停止条件：rounds=按轮数 / time=按时间
  loopOrder: "sequence",  // 每轮顺序：sequence / random
};

const $ = (sel) => document.querySelector(sel);
const api = () => window.pywebview.api;

const NODE_LABELS = {
  left_click: "左键点击", left_double: "左键双击",
  right_click: "右键点击", middle_click: "中键点击",
  scroll_up: "滚轮上滚", scroll_down: "滚轮下滚",
  key_press: "键盘按键",
};

function uid(prefix) {
  return prefix + "_" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
}

function currentFlow() {
  if (!state.project) return null;
  return state.project.flows.find(f => f.id === state.currentFlowId) || null;
}
function findNode(id) {
  return state.project ? state.project.nodes.find(n => n.id === id) : null;
}

// 节点截图：新截图优先（image_data），否则用懒加载缓存（按 image 文件名去重）。
function nodeImg(n) {
  if (!n) return "";
  if (n.image_data) return n.image_data;
  if (state.newImages[n.id]) return state.newImages[n.id];
  return n.image ? (state.imgCache[n.image] || "") : "";
}

// 按需补图：只请求缓存里没有的截图；返回是否拿到了新图（调用方决定是否重绘）。
async function ensureImages(nodes) {
  if (!state.project) return false;
  const ids = Array.from(new Set((nodes || [])
    .filter(n => n && n.image && !n.image_data && !(n.image in state.imgCache))
    .map(n => n.id)));
  if (!ids.length) return false;
  const folder = state.currentFolder;
  let res = {};
  try { res = (await api().get_images(ids)) || {}; } catch (e) { return false; }
  if (folder !== state.currentFolder) return false;   // 项目已切走，丢弃旧结果
  let got = false;
  Object.keys(res).forEach(id => {
    const n = findNode(id);
    if (n && n.image && res[id]) { state.imgCache[n.image] = res[id]; got = true; }
  });
  return got;
}

// 当前功能里所有步骤引用的节点（去重）
function flowNodes(flow) {
  const out = [];
  const seen = new Set();
  ((flow && flow.steps) || []).forEach(s => {
    if (s.kind === "wait" || !s.node_id || seen.has(s.node_id)) return;
    const n = findNode(s.node_id);
    if (n) { seen.add(s.node_id); out.push(n); }
  });
  return out;
}

// ---------- Toast / 日志 ----------
function toast(msg, isErr) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (isErr ? " err" : "");
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.className = "toast", 2600);
}

// ---------- 悬浮提示（替代原生 title） ----------
// 原生 title 由 OS 绘制：需指针静止约 0.5s 才弹、禁用态控件完全不弹、
// 且无法设样式。这里改页内实现：进入 ~400ms 即显示，样式可控，
// 禁用态（提示挂在 .tip-wrap 包裹层上）同样生效。
const TIP_DELAY = 400;   // 对齐 Windows 系统悬停时间（MouseHoverTime=400ms），与原生 title 提示手感一致
let tipEl = null, tipTimer = null;

function showTip(el) {
  const tip = $("#tip");
  if (!tip) return;
  tip.textContent = el.dataset.tip;
  tip.hidden = false;
  const r = el.getBoundingClientRect();
  const t = tip.getBoundingClientRect();
  const GAP = 8, EDGE = 6;

  // 垂直：优先按钮下方，放不下翻到上方，最后夹进视口
  let y = r.bottom + GAP;
  if (y + t.height > window.innerHeight - EDGE) y = r.top - t.height - GAP;
  y = Math.max(EDGE, y);

  // 水平：默认与按钮居中对齐；右侧越界 → 右对齐按钮、向左展开；兜底夹进视口
  let x = r.left + r.width / 2 - t.width / 2;
  if (x + t.width > window.innerWidth - EDGE) x = r.right - t.width;
  x = Math.max(EDGE, Math.min(x, window.innerWidth - t.width - EDGE));

  tip.style.left = x + "px";
  tip.style.top = y + "px";
}

function hideTip() {
  clearTimeout(tipTimer);
  tipTimer = null;
  tipEl = null;
  const tip = $("#tip");
  if (tip) tip.hidden = true;
}

document.addEventListener("mouseover", (e) => {
  const el = e.target && e.target.closest ? e.target.closest("[data-tip]") : null;
  if (!el) { if (tipEl) hideTip(); return; }
  if (el === tipEl) return;              // 在同一提示元素内部移动：保持不变
  tipEl = el;
  clearTimeout(tipTimer);
  tipTimer = setTimeout(() => { if (tipEl === el) showTip(el); }, TIP_DELAY);
});

document.addEventListener("mouseout", (e) => {
  const el = e.target && e.target.closest ? e.target.closest("[data-tip]") : null;
  if (!el) return;
  const to = e.relatedTarget;
  if (to && el.contains(to)) return;     // 仍在该元素内部：不隐藏
  hideTip();
});

document.addEventListener("mousedown", hideTip);
document.addEventListener("wheel", hideTip, true);
window.addEventListener("blur", hideTip);

function log(msg, cls) {
  const el = $("#log");
  const time = new Date().toLocaleTimeString("zh-CN", { hour12: false });
  const line = document.createElement("div");
  line.innerHTML = `<span class="l-time">[${time}]</span> ` +
    (cls ? `<span class="${cls}">${escapeHtml(msg)}</span>` : escapeHtml(msg));
  el.appendChild(line);
  el.scrollTop = el.scrollHeight;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// 复制全部日志（Clipboard API，失败时用隐藏 textarea 兜底）
async function copyLog() {
  const text = $("#log").innerText.trim();
  if (!text) { toast("日志为空", true); return; }
  let ok = false;
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
      ok = true;
    }
  } catch (e) { ok = false; }
  if (!ok) {
    try {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      ok = document.execCommand("copy");
      document.body.removeChild(ta);
    } catch (e) { ok = false; }
  }
  toast(ok ? "日志已复制到剪贴板" : "复制失败", !ok);
}


// ---------- 后端事件轮询 ----------
// 后台线程(执行器/间隔/批量)只把事件放入 Python 队列，由这里在 UI 线程定时拉取，
// 避免后台线程 evaluate_js 重入 WebView2 触发 pythonnet CLR 致命错误(0x80000003)。
let _eventPolling = false;

async function pollEventsOnce() {
  try {
    const evs = await api().poll_events();
    if (Array.isArray(evs) && typeof window.onPyEvent === "function") {
      evs.forEach(ev => {
        try { window.onPyEvent(ev); } catch (e) { /* 单事件异常不影响其余 */ }
      });
    }
  } catch (e) { /* 单次轮询失败忽略，下一拍继续 */ }
}

function startEventPolling() {
  if (_eventPolling) return;
  _eventPolling = true;
  const tick = async () => {
    await pollEventsOnce();
    if (_eventPolling) setTimeout(tick, 120);   // 递归排程，不堆积
  };
  setTimeout(tick, 120);
}

// ---------- 初始化 ----------
window.addEventListener("pywebviewready", init);
window.addEventListener("error", (e) => {
  log("JS错误: " + (e.message || (e.error && e.error.message) || e), "l-err");
});
window.addEventListener("unhandledrejection", (e) => {
  log("Promise错误: " + (e.reason && e.reason.message ? e.reason.message : e.reason), "l-err");
});
// 兜底：若 pywebviewready 未触发，DOM 就绪后也尝试
document.addEventListener("DOMContentLoaded", () => {
  if (window.__inited) return;
  setTimeout(() => { if (!window.__inited) { log("pywebviewready 未触发，尝试直接初始化", "l-err"); init(); } }, 1500);
});

async function init() {
  if (window.__inited) return;
  window.__inited = true;
  try {
    document.querySelectorAll("[data-icon]").forEach(el => {
      el.innerHTML = icon(el.dataset.icon);
    });
    bindWindowControls();
    bindCommands();
    loadVersion();   // 启动时查一次最新版本（不 await，不拖慢启动；查不到显示「未知」）
    // 关窗/刷新前把待写的勾选冲掉（best effort，正常情况 400ms 防抖早已写完）
    window.addEventListener("pagehide", () => { flushUiStateSave(); });

    if (!window.pywebview || !window.pywebview.api) {
      log("桥接未就绪", "l-err");
      return;
    }
    startEventPolling();
    await loadSettings();
    state.projects = await api().list_projects();
    renderProjectMenu();
    if (state.projects.length) {
      // 优先回到上次打开的项目（settings.last_project）；它已被删除则退回第一个
      const target = state.projects.includes(state.lastProject)
        ? state.lastProject : state.projects[0];
      await loadProject(target);
    } else {
      log("未发现项目，点击「新建项目」开始", "l-accent");
    }
    requestAnimationFrame(alignProjectSelect);
    window.addEventListener("resize", alignProjectSelect);
  } catch (err) {
    log("初始化异常: " + (err && err.message ? err.message : String(err)), "l-err");
  }
}

// ---------- 窗口控制 ----------
function bindWindowControls() {
  $("#btn-min").onclick = () => api().win_minimize();
  $("#btn-close").onclick = () => api().win_close();

  // 标题栏拖拽交给 Windows 原生（WM_NCLBUTTONDOWN/HTCAPTION）：仅移动窗口位置。
  // 窗口已锁定固定尺寸，不会最大化/吸附。
  const bar = document.getElementById("app-titlebar");
  if (bar) {
    bar.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      if (e.target.closest && e.target.closest(".tb-win")) return;  // 窗口按钮区不拖
      api().win_drag_begin();
    });
  }
}

// ---------- 项目 ----------
// 下拉列表显示【项目显示名】（project.json 里的 name），而不是文件夹名：
// 文件夹名会被 storage.slugify 把空格等字符换成下划线（"Master Duel" → "Master_Duel"），
// 用户要求「写的什么就显示什么」。folder 仍作为内部标识传给 loadProject。
async function renderProjectMenu() {
  const menu = $("#project-menu");
  menu.innerHTML = "";
  try {
    const names = await api().project_names();
    if (names && typeof names === "object") state.projectNames = names;
  } catch (e) { /* 取不到就退回文件夹名 */ }
  state.projects.forEach(folder => {
    const label = state.projectNames[folder] || folder;
    const item = document.createElement("div");
    item.className = "select-item" + (folder === state.currentFolder ? " active" : "");
    item.textContent = label;
    item.onclick = () => {
      $("#project-select").classList.remove("open");
      loadProject(folder);
    };
    menu.appendChild(item);
  });
}

async function loadProject(folder) {
  // 切换前先把上一个项目待写的勾选冲掉（否则"勾完立刻切项目"会丢这次勾选）
  await flushUiStateSave();
  const data = await api().load_project(folder);
  if (!data) { toast("加载失败", true); return; }
  state.project = data;
  state.currentFolder = folder;
  state.newImages = {};
  state.imgCache = {};
  // 载入即自动修复历史数据：被多个功能共用的本地节点拆为独立副本（幂等，无共享则跳过）
  const repaired = repairCrossFlowLocalNodes();
  // 勾选状态按项目记忆：读该项目自己的 ui_state.json，并剔除已删除功能的僵尸 id
  const validFlowIds = new Set((data.flows || []).map(f => f.id));
  let checked = [];
  let ivByFlow = {};
  try {
    const ui = await api().get_ui_state(folder);
    checked = ((ui && ui.checked_flow_ids) || []).filter(id => validFlowIds.has(id));
    // 按功能记忆的间隔运行配置：只保留当前仍存在的功能
    const rawIv = (ui && ui.interval_by_flow) || {};
    Object.keys(rawIv).forEach(fid => {
      if (validFlowIds.has(fid) && rawIv[fid] && typeof rawIv[fid] === "object") {
        ivByFlow[fid] = rawIv[fid];
      }
    });
  } catch (e) {
    checked = [];
    ivByFlow = {};
  }
  state.checkedFlows = checked;
  state.intervalByFlow = ivByFlow;
  state.currentFlowId = (data.flows[0] && data.flows[0].id) || null;
  state.selectedStepId = null;
  state.selectedLibNodeId = null;
  $("#project-name").textContent = data.name;
  renderProjectMenu();
  renderFlows();
  // 截图懒加载：先补节点库 + 当前（第一个）功能的图，再渲染，避免图标闪一下变缩略图
  const firstWant = state.project.nodes.filter(n => n.in_library !== false);
  firstWant.push(...flowNodes(currentFlow()));
  await ensureImages(firstWant);
  renderLibrary();
  renderCanvas();
  renderProps();
  log(`已载入项目「${data.name}」：${data.nodes.length} 节点 / ${data.flows.length} 功能`);
  if (repaired) {
    if (await saveNow()) {
      log(`已自动修复 ${repaired} 处跨功能共享的节点（已各归其功能）`, "l-accent");
    }
  }
  setSavedBaseline();
  rememberProject(folder);
}

// 记住当前项目（跨会话）：写入 settings.last_project，失败静默（不影响使用）
function rememberProject(folder) {
  if (!folder || state.lastProject === folder) return;
  state.lastProject = folder;
  try { api().save_setting("last_project", folder); } catch (e) { /* 忽略 */ }
}

async function createProject() {
  // 直接创建（用唯一临时名，避免重名），随后内联输入名称；不弹 prompt
  let base = "新项目";
  let tmp = base, n = 2;
  while (state.projects.includes(tmp)) { tmp = base + n; n++; }
  const res = await api().create_project(tmp);
  if (!res.ok) { toast(res.error || "创建失败", true); return; }
  state.projects = await api().list_projects();
  state.project = res.project;
  state.newImages = {};
  state.imgCache = {};
  state.checkedFlows = [];
  state.currentFlowId = null;
  state.selectedStepId = null;
  state.selectedLibNodeId = null;
  $("#project-name").textContent = res.project.name;
  renderProjectMenu();
  renderFlows(); renderLibrary(); renderCanvas(); renderProps();
  setSavedBaseline();
  rememberProject(res.folder);   // 新建即成为"上次打开的项目"
  log(`新建项目「${res.project.name}」`, "l-ok");
  // 立即让项目名进入内联输入状态
  requestAnimationFrame(() => {
    const nameEl = $("#project-name");
    startInlineRename(nameEl, res.project.name, async (val) => {
      const r = await api().rename_project(val);   // 同步重命名文件夹+项目名
      if (!r.ok) { toast(r.error || "重命名失败", true); return; }
      state.projects = await api().list_projects();
      state.project = r.project;
      state.currentFolder = r.folder || state.currentFolder;
      $("#project-name").textContent = r.project.name;
      renderProjectMenu();
      setSavedBaseline();
      rememberProject(state.currentFolder);   // 文件夹已改名，记忆跟着更新
      toast("已创建项目「" + r.project.name + "」");
    });
  });
}

// ---------- 方案导入导出（.ag） ----------
async function exportProject() {
  if (!state.project) { toast("请先选择要导出的项目", true); return; }
  if (!(await saveNow())) { toast("保存失败，已取消导出", true); return; }
  const res = await api().export_project();
  if (!res) { toast("导出失败", true); return; }
  if (res.cancelled) return;
  if (!res.ok) { toast(res.error || "导出失败", true); return; }
  toast("已导出方案：" + res.name + ".ag");
  log("方案已导出：" + res.path, "l-ok");
}

async function importProject() {
  const res = await api().import_project();
  if (!res) { toast("导入失败", true); return; }
  if (res.cancelled) return;
  if (!res.ok) { toast(res.error || "导入失败", true); return; }
  state.projects = await api().list_projects();
  await loadProject(res.folder);
  toast("已导入方案：" + res.project.name);
  log(`已导入方案「${res.project.name}」：${res.project.nodes.length} 节点 / ${res.project.flows.length} 功能`, "l-ok");
}

// ---------- 项目管理弹窗（列表交互完全照抄主界面「功能」列表：
//   整行可拖拽排序（插入标记线）、勾选框多选、铅笔按钮内联改名、hover 出 ✕ 删除；
//   在此基础上单击行 = 载入该项目） ----------
let pmFolders = [];          // 弹窗内的顺序（folder 名）
let pmSelected = "";         // 当前载入的 folder
const pmNames = {};          // folder -> 显示名
const pmChecked = new Set(); // 勾选待批量导出的 folder
let pmDragFolder = "";       // 正在拖拽排序的 folder

async function pmLoadNames() {
  for (const f of pmFolders) {
    if (!pmNames[f]) {
      try {
        const p = await api().load_project(f);
        pmNames[f] = p ? p.name : f;
      } catch (e) { pmNames[f] = f; }
    }
  }
}

let pmOpening = false;   // 防重入：快速连点管理时不重复加载

async function openProjectsModal() {
  if (pmOpening) return;
  // 已打开则不重复处理
  const modal = $("#projects-modal");
  if (modal && !modal.hidden) return;
  pmOpening = true;
  try {
    pmFolders = (await api().list_projects()).slice();
    // 轻量取名：一次后端调用，只读 project.json5 开头的 name（不解析大图）
    try {
      const names = await api().project_names();
      if (names && typeof names === "object") {
        pmFolders.forEach((f) => { if (names[f]) pmNames[f] = names[f]; });
      }
    } catch (e) { /* 失败则沿用 folder 名 */ }
    // 初始高亮 = 当前已加载项目（currentFolder 可靠）；无加载项时高亮第一个
    pmSelected = state.currentFolder || (pmFolders[0] || "");
    if (!pmFolders.includes(pmSelected)) pmSelected = pmFolders[0] || "";
    renderPmList();
    modal.hidden = false;
  } finally {
    pmOpening = false;
  }
}

// 关闭项目管理弹窗：面板内的点击/新建/删除只改了临时高亮(pmSelected)，
// 此刻才按最终选择统一应用到主界面（加载 / 清空 / 保持）。
async function closeProjectsModal() {
  $("#projects-modal").hidden = true;
  if (pmSelected === state.currentFolder) return;   // 最终选择与当前一致：无需动作
  if (pmSelected) await loadProject(pmSelected);
  else clearCurrentProject();
}

function pmSyncExportBtn() {
  const btn = $("#pm-export");
  if (btn) {
    btn.disabled = pmChecked.size === 0;
    btn.innerHTML = icon("download") + "导出" + (pmChecked.size ? `（${pmChecked.size}）` : "");
  }
  const mbtn = $("#pm-merge");
  if (mbtn) {
    mbtn.disabled = pmChecked.size < 2;
    mbtn.innerHTML = icon("shuffle") + "合并" + (pmChecked.size >= 2 ? `（${pmChecked.size}）` : "");
  }
}

function renderPmList() {
  const list = $("#pm-list");
  list.innerHTML = "";
  $("#pm-empty").hidden = pmFolders.length > 0;
  pmFolders.forEach((folder) => {
    const row = document.createElement("div");
    row.className = "pm-row" + (folder === pmSelected ? " active" : "");
    row.draggable = true;
    row.dataset.folder = folder;
    row.innerHTML = `
      <span class="pm-check" data-tip="勾选用于批量导出\nCheck to Export">
        <input type="checkbox" ${pmChecked.has(folder) ? "checked" : ""}>
        ${icon("check")}
      </span>
      <span class="pm-name">${escapeHtml(pmNames[folder] || folder)}</span>
      <button class="pm-rename">${icon("edit")}</button>
      <button class="pm-copy">${icon("copy")}</button>
      <button class="pm-del">${icon("x")}</button>`;

    // 拖拽排序（与功能列表完全一致：整行可抓，插入标记线，松手才换位）
    row.addEventListener("dragstart", (e) => {
      pmDragFolder = folder;
      e.dataTransfer.setData("text/pm-folder", folder);
      e.dataTransfer.effectAllowed = "move";
      row.classList.add("dragging");
    });
    row.addEventListener("dragend", () => {
      pmDragFolder = "";
      row.classList.remove("dragging");
      pmHideMarker();
    });

    // 单击行 = 载入该项目（点勾选框/重命名/删除键除外）
    row.onclick = (e) => {
      if (e.target.closest(".pm-del") || e.target.closest(".pm-check")
          || e.target.closest(".pm-rename") || e.target.closest(".pm-copy")) return;
      pmSelect(folder);
    };
    // 复制（hover 出现的 copy 按钮，后端整体复制，仅高亮不加载）
    row.querySelector(".pm-copy").onclick = (e) => {
      e.stopPropagation();
      pmDuplicate(folder);
    };
    // 重命名（hover 出现的铅笔按钮，行内改名）
    row.querySelector(".pm-rename").onclick = (e) => {
      e.stopPropagation();
      const nameEl = row.querySelector(".pm-name");
      startInlineRename(nameEl, pmNames[folder] || folder,
                        (val) => pmCommitRename(folder, val));
    };
    // 删除（hover 出现的 ✕）
    row.querySelector(".pm-del").onclick = (e) => {
      e.stopPropagation();
      pmDelete(folder);
    };
    // 勾选（批量导出）
    const check = row.querySelector(".pm-check");
    check.onclick = (e) => e.stopPropagation();
    check.querySelector("input").onchange = (e) => {
      if (e.target.checked) pmChecked.add(folder);
      else pmChecked.delete(folder);
      pmSyncExportBtn();
    };

    list.appendChild(row);
  });
  bindPmListDnd();
  pmSyncExportBtn();
}

// 单击行：只更新管理面板内的临时高亮，不联动主界面；
// 真正加载延迟到点「完成/关闭」时（见 closeProjectsModal）。
function pmSelect(folder) {
  if (folder === pmSelected) return;
  pmSelected = folder;
  document.querySelectorAll("#pm-list .pm-row").forEach(el => {
    el.classList.toggle("active", el.dataset.folder === folder);
  });
}

// ---- 项目列表拖拽排序（插入标记线，逻辑照抄功能列表 bindFlowListDnd） ----
let pmMarker = null, pmMarkerIndex = -1;

function pmHideMarker() {
  if (pmMarker) { pmMarker.remove(); pmMarker = null; }
  pmMarkerIndex = -1;
}

function pmInsertIndex(list, clientY) {
  const rows = [...list.querySelectorAll(".pm-row")];
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i].getBoundingClientRect();
    if (clientY < r.top + r.height / 2) return i;
  }
  return rows.length;
}

function pmShowMarker(list, index) {
  if (!pmMarker) {
    pmMarker = document.createElement("div");
    pmMarker.className = "pm-insert-marker";
  }
  const rows = [...list.querySelectorAll(".pm-row")];
  index = Math.max(0, Math.min(index, pmFolders.length));
  if (index < rows.length) list.insertBefore(pmMarker, rows[index]);
  else list.appendChild(pmMarker);
  requestAnimationFrame(() => requestAnimationFrame(() => {
    if (pmMarker) pmMarker.style.height = "22px";
  }));
}

function bindPmListDnd() {
  const list = $("#pm-list");
  if (list.dataset.dndBound) return;
  list.dataset.dndBound = "1";
  list.addEventListener("dragover", (e) => {
    if (!pmDragFolder) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    const idx = pmInsertIndex(list, e.clientY);
    if (idx !== pmMarkerIndex) { pmShowMarker(list, idx); pmMarkerIndex = idx; }
  });
  list.addEventListener("drop", async (e) => {
    if (!pmDragFolder) return;
    e.preventDefault();
    const folder = pmDragFolder;
    let idx = pmMarkerIndex >= 0 ? pmMarkerIndex : pmInsertIndex(list, e.clientY);
    pmHideMarker();
    const from = pmFolders.indexOf(folder);
    if (from < 0) return;
    const next = pmFolders.slice();
    const [moved] = next.splice(from, 1);
    if (from < idx) idx -= 1;
    next.splice(Math.max(0, Math.min(idx, next.length)), 0, moved);
    if (next.some((f, i) => f !== pmFolders[i])) {
      pmFolders = next;
      await api().reorder_projects(pmFolders);
      state.projects = pmFolders.slice();
      renderProjectMenu();
    }
    renderPmList();
  });
  list.addEventListener("dragleave", (e) => {
    if (!list.contains(e.relatedTarget)) pmHideMarker();
  });
}

// 重命名的提交回调（输入框由通用 startInlineRename 管理，与功能列表改名同款）
async function pmCommitRename(folder, val) {
  const r = await api().rename_project(val, folder);
  if (!r.ok) { toast(r.error || "重命名失败", true); return; }
  // ★必须在改 state.currentFolder 之前判定「是否当前项目」。
  //   旧代码用 state.project.name === folder 比较“显示名 vs 文件夹 slug”，
  //   名字含空格/特殊字符时 slugify 后永不相等 → 顶栏项目名不刷新、要重新载入才变。
  const isCurrent = (state.currentFolder === folder);
  delete pmNames[folder];
  delete state.projectNames[folder];
  pmNames[r.folder] = val;
  state.projectNames[r.folder] = val;
  const i = pmFolders.indexOf(folder);
  if (i >= 0) pmFolders[i] = r.folder;
  await api().reorder_projects(pmFolders);
  state.projects = await api().list_projects();
  if (isCurrent) {
    // 当前项目改名：文件夹已随之一并搬走（ui_state.json 也在里面）→ 路径跟着更新
    state.currentFolder = r.folder;
  }
  if (state.lastProject === folder) {
    // 改名的是「上次打开的项目」→ 记忆跟着改（无论它当前是否被加载）
    state.lastProject = r.folder;
    try { api().save_setting("last_project", r.folder); } catch (e) { /* 忽略 */ }
  }
  if (isCurrent) {
    if (r.project) state.project = r.project;
    // 顶栏当前项目名立刻刷新（用显示名，不是文件夹 slug）
    $("#project-name").textContent = (r.project && r.project.name) || val;
  }
  if (pmSelected === folder) pmSelected = r.folder;
  renderProjectMenu();
  renderPmList();
  toast("已重命名为「" + val + "」");
}

async function pmDelete(folder) {
  const disp = pmNames[folder] || folder;
  const ok = await confirmDialog({
    title: "删除项目", en: "DELETE", danger: true, okText: "删除",
    msg: `确定删除项目「<b>${disp}</b>」吗？<br>其全部功能、节点与截图都会被永久删除，且不可恢复。`,
  });
  if (!ok) return;
  const r = await api().delete_project(folder);
  if (!r.ok) { toast(r.error || "删除失败", true); return; }

  // 1) 先更新本地数据（管理列表 / 全局项目列表 / 名称与勾选缓存）
  delete pmNames[folder];
  pmChecked.delete(folder);
  pmFolders = pmFolders.filter(f => f !== folder);
  await api().reorder_projects(pmFolders);
  state.projects = pmFolders.slice();

  // 删掉的若正是「上次打开的项目」，记忆一并清掉（避免启动时指向已删除目录）
  if (state.lastProject === folder) {
    state.lastProject = "";
    try { api().save_setting("last_project", ""); } catch (e) { /* 忽略 */ }
  }

  // 2) 不立即加载/清空主界面：删除只影响管理面板。若删的是临时高亮项，
  //    把高亮移到第一个（或空）；真正的加载/清空延迟到关闭时统一执行。
  if (pmSelected === folder) pmSelected = pmFolders[0] || "";

  // 3) 即时重绘（管理列表 + 左上角下拉）
  renderProjectMenu();
  renderPmList();
  toast("已删除「" + disp + "」");
}

// 复制项目：后端整体复制（含截图、自动去重命名、排序插源项之后）。
// 仅刷新列表/下拉并高亮新副本，不加载主界面（关闭弹窗时才统一应用）。
async function pmDuplicate(folder) {
  const r = await api().duplicate_project(folder);
  if (!r.ok) { toast(r.error || "复制失败", true); return; }
  pmFolders = (await api().list_projects()).slice();
  pmNames[r.folder] = r.name;
  state.projects = pmFolders.slice();
  pmSelected = r.folder;
  renderProjectMenu();
  renderPmList();
  toast("已复制项目「" + r.name + "」");
}

async function pmAdd() {
  let base = "新项目", tmp = base, n = 1;
  const used = new Set(pmFolders.map(f => pmNames[f] || f));
  while (used.has(tmp)) { tmp = base + "_" + n; n++; }
  const res = await api().create_project(tmp);
  if (!res.ok) { toast(res.error || "创建失败", true); return; }
  pmFolders = (await api().list_projects()).slice();
  pmNames[res.folder] = res.project.name;
  state.projects = pmFolders.slice();
  // 不立即加载：仅高亮新建行；是否加载由关闭弹窗时按最终选择统一决定
  pmSelected = res.folder;
  renderProjectMenu();
  await pmLoadNames();
  renderPmList();
  // 新建后直接进入行内重命名（与功能列表新建后立即改名同款），方便用户立刻起名
  requestAnimationFrame(() => {
    const target = Array.from(document.querySelectorAll("#pm-list .pm-row"))
      .find(r => r.dataset.folder === res.folder);
    if (target) {
      const nameEl = target.querySelector(".pm-name");
      startInlineRename(nameEl, res.project.name, (val) => pmCommitRename(res.folder, val));
    }
  });
}

// 合并勾选的多个项目（按列表顺序）：后端生成新项目，不删除源项目
async function pmMerge() {
  const folders = pmFolders.filter(f => pmChecked.has(f));
  if (folders.length < 2) { toast("请至少勾选两个项目", true); return; }
  const r = await api().merge_projects(folders);
  if (!r.ok) { toast(r.error || "合并失败", true); return; }
  pmFolders = (await api().list_projects()).slice();
  pmNames[r.folder] = r.name;
  state.projects = pmFolders.slice();
  pmChecked.clear();
  renderProjectMenu();
  await pmLoadNames();
  renderPmList();
  // 源项目已被合并删除：加载合并结果到主界面
  await loadProject(r.folder);
  toast("已合并为「" + r.name + "」");
}

async function pmExportSelected() {
  const folders = pmFolders.filter(f => pmChecked.has(f));
  if (!folders.length) return;
  const r = await api().export_projects(folders);
  if (!r) { toast("导出失败", true); return; }
  if (r.cancelled) return;
  if (!r.ok) { toast(r.error || "导出失败", true); return; }
  pmChecked.clear();
  renderPmList();
  if (r.count === 1) toast("已导出 1 个方案到所选文件夹");
  else toast(`已导出 ${r.count} 个方案到所选文件夹`);
}

async function pmImport() {
  const res = await api().import_project();
  if (!res || res.cancelled) return;
  if (!res.ok) { toast(res.error || "导入失败", true); return; }
  pmFolders = (await api().list_projects()).slice();
  pmNames[res.folder] = res.project.name;
  state.projects = pmFolders.slice();
  pmSelected = res.folder;
  renderProjectMenu();
  await pmLoadNames();
  renderPmList();
  toast("已导入方案：" + res.project.name);
}

function clearCurrentProject() {
  state.project = null;
  state.currentFolder = "";
  state.newImages = {};
  state.imgCache = {};
  state.checkedFlows = [];
  state.intervalByFlow = {};
  state.currentFlowId = null;
  state.selectedStepId = null;
  state.selectedLibNodeId = null;
  $("#project-name").textContent = "未选择";
  renderFlows(); renderLibrary(); renderCanvas(); renderProps();
}

// ---------- 保存 / 脏状态 / 撤销 ----------
// 流程步骤快照：只含各功能的「步骤」（功能增删/改名不属流程画布，不进撤销、不被切换复原）。
function stepsSnapshot() {
  if (!state.project) return "";
  return JSON.stringify(state.project.flows.map(f => ({ id: f.id, steps: f.steps })));
}

// 流程本地节点(in_library:false)快照 + 其图片（撤销/复原用）；节点库源节点不属流程域。
// ★不把懒加载的旧截图(image_data)放进快照：它只是显示缓存，序列化会拖慢每次编辑/撤销。
function localNodesSnapshot() {
  if (!state.project) return { local: [], localImg: {} };
  const local = state.project.nodes
    .filter(n => n.in_library === false)
    .map(n => { const c = { ...n }; delete c.image_data; return c; });
  const localImg = {};
  local.forEach(n => { if (state.newImages[n.id]) localImg[n.id] = state.newImages[n.id]; });
  return { local, localImg };
}

// 画布签名：流程步骤 + 本地节点 + 待保存的新截图（功能增删/改名、节点库都不点亮保存按钮）
function canvasSignature() {
  if (!state.project) return "";
  const { local, localImg } = localNodesSnapshot();
  return JSON.stringify({
    steps: state.project.flows.map(f => ({ id: f.id, steps: f.steps })),
    local, localImg,
  });
}

// 按「画布签名 vs 最近已保存基线」判断脏状态
function syncDirty() {
  state.dirty = canvasSignature() !== state.savedCanvasSig;
  updateSaveBtn();
}

// 保存成功 / 加载 / 新建后：记录基线，清空撤销栈
function setSavedBaseline() {
  state.savedSteps = stepsSnapshot();
  state.savedCanvasSig = canvasSignature();
  state.undoStack = [];
  syncDirty();
}

function updateSaveBtn() {
  const btn = $("#btn-save-flow");
  if (btn) btn.classList.toggle("dirty", !!state.dirty);
}

// 数据改动后调用：不自动落盘，仅按画布签名刷新脏状态（需手动点「保存」）
function scheduleSave() {
  syncDirty();
}

// 节点编辑后的持久化：库节点(in_library!==false)的改动自动落盘（实例改动不依赖流程
// 「保存」按钮），但不点亮流程保存按钮；流程本地节点仍只标脏、走手动保存。
let _libSaveTimer = null;
function persistNodeEdit(node) {
  syncDirty();
  if (node && node.in_library === false) return;   // 流程本地节点：不自动保存
  clearTimeout(_libSaveTimer);
  _libSaveTimer = setTimeout(async () => {
    if (await saveNow()) {
      state.savedSteps = stepsSnapshot();
      state.savedCanvasSig = canvasSignature();
      syncDirty();
    }
  }, 400);
}

// 功能勾选（批量/循环运行的选择）按项目记忆：写项目自己的 ui_state.json。
// ★不走 saveNow()：勾选是运行态而非项目内容，不能点亮流程「保存」按钮、也不标脏。
// 防抖 400ms（同 persistNodeEdit）；切换项目 / 关闭页面前会先把待写任务冲掉，
// 避免"刚勾完就切项目/关软件"导致这次勾选丢失。
let _uiStateSaveTimer = null;
let _uiStatePending = null;   // { folder, ids }

function scheduleUiStateSave() {
  const folder = state.currentFolder;
  if (!folder) return;
  _uiStatePending = { folder: folder, ids: state.checkedFlows.slice() };
  clearTimeout(_uiStateSaveTimer);
  _uiStateSaveTimer = setTimeout(flushUiStateSave, 400);
}

async function flushUiStateSave() {
  clearTimeout(_uiStateSaveTimer);
  const job = _uiStatePending;
  _uiStatePending = null;
  if (!job || !job.folder) return;
  try {
    await api().save_ui_state(job.folder, job.ids);
  } catch (e) { /* 忽略：勾选记忆失败不影响本次使用 */ }
}

// 功能增删 / 改名：即时持久化（不进流程撤销、不点亮保存、不被切换复原影响）
async function persistFlows() {
  if (!state.project) return;
  const ok = await saveNow();
  if (ok) {
    state.savedSteps = stepsSnapshot();   // 功能结构已落盘，更新步骤基线
    state.savedCanvasSig = canvasSignature();
    syncDirty();
  }
}

// 流程画布离散修改前压栈（只存步骤 + 本地节点；功能增删/改名、节点库操作不压栈）
function pushUndo() {
  if (!state.project) return;
  const { local, localImg } = localNodesSnapshot();
  state.undoStack.push(JSON.stringify({ steps: stepsSnapshot(), local, localImg }));
  if (state.undoStack.length > 50) state.undoStack.shift();
}

// 还原流程画布：只按 id 还原各功能的「步骤」与本地节点；功能增删/改名保持当前，节点库源节点不动。
function restoreFlowDomain(snap) {
  const stepsById = {};
  (snap.steps ? JSON.parse(snap.steps) : []).forEach(s => { stepsById[s.id] = s.steps; });
  state.project.flows.forEach(f => { if (stepsById[f.id]) f.steps = stepsById[f.id]; });
  // ★保留当前全部节点（库 + 本地），只把快照里“已不存在”的本地节点补回来。
  //   旧实现按 [libNodes, safeLocal] 重建，且 safeLocal 只留“当前不存在”的快照节点，
  //   等于把当前所有本地节点整批丢掉（切功能/撤销时触发，随后保存 → 永久删除
  //   大量录制节点，表现为“很多节点引用丢失”）。
  const existing = new Set(state.project.nodes.map(n => n.id));
  const libNodes = state.project.nodes.filter(n => n.in_library !== false);
  const localNodes = state.project.nodes.filter(n => n.in_library === false);
  const addLocal = (snap.local || []).filter(n => n && n.id && !existing.has(n.id));
  state.project.nodes = [...libNodes, ...localNodes, ...addLocal];
  const libImg = {};
  libNodes.forEach(n => { if (state.newImages[n.id]) libImg[n.id] = state.newImages[n.id]; });
  state.newImages = Object.assign({}, libImg, snap.localImg || {});
}

function undo() {
  if (!state.undoStack.length) { toast("没有可撤销的操作", true); return; }
  restoreFlowDomain(JSON.parse(state.undoStack.pop()));
  state.selectedStepId = null;
  state.selectedLibNodeId = null;
  if (!currentFlow()) state.currentFlowId = (state.project.flows[0] && state.project.flows[0].id) || null;
  renderProjectMenu(); renderFlows(); renderLibrary(); renderCanvas(); renderProps();
  syncDirty();
  toast("已撤销");
}

// 切换功能时：若画布有未保存修改，复原为最后一次保存的步骤（丢弃未保存改动，保存按钮变蓝）
function revertFlowDomainToSaved() {
  if (!state.project || !state.savedSteps) return;
  restoreFlowDomain({ steps: state.savedSteps, local: [], localImg: {} });
  state.undoStack = [];
  syncDirty();
}

async function saveNow() {
  if (!state.project) return false;
  const payload = JSON.parse(JSON.stringify(state.project));
  // 剥离仅前端使用的临时字段（下划线开头，如键盘节点的空槽 _pending）；
  // 旧截图的 base64 只用于显示，不随保存回传（新截图走 _images），否则每次保存都会传几十 MB。
  (payload.nodes || []).forEach(n => {
    Object.keys(n).forEach(k => { if (k[0] === "_") delete n[k]; });
    delete n.image_data;
  });
  payload._images = state.newImages;
  const res = await api().save_project(payload);
  if (!res.ok) { toast(res.error || "保存失败", true); return false; }
  return true;
}

// 手动保存（流程头部「保存」按钮）
async function manualSave() {
  if (!state.project) { toast("无活动项目", true); return; }
  if (await saveNow()) {
    setSavedBaseline();
    toast("已保存");
  }
}

// ---------- 功能列表 ----------
function renderFlows() {
  const list = $("#flow-list");
  list.innerHTML = "";
  state.project.flows.forEach(f => {
    const item = document.createElement("div");
    const isRunning = (f.id === state.runFlowId && state.running) ||
                      (state.batchRunning && f.id === state.batchFlowId);
    item.className = "flow-item" +
      (f.id === state.currentFlowId ? " active" : "") +
      (isRunning ? " running" : "");
    item.draggable = !(state.running || state.batchRunning || state.intervalRunning);
    item.dataset.flowId = f.id;
    item.innerHTML = `
      <span class="fi-check" data-tip="勾选用于批量运行\nCheck to Run">
        <input type="checkbox" ${state.checkedFlows.includes(f.id) ? "checked" : ""}>
        ${icon("check")}
      </span>
      <span class="fi-name">${escapeHtml(f.name)}</span>
      <button class="fi-rename">${icon("edit")}</button>
      <button class="fi-copy">${icon("copy")}</button>
      <button class="fi-del">${icon("x")}</button>`;
    item.addEventListener("dragstart", (e) => {
      e.dataTransfer.setData("text/flow-id", f.id);
      e.dataTransfer.effectAllowed = "move";
      item.classList.add("dragging");
    });
    item.addEventListener("dragend", () => item.classList.remove("dragging"));
    item.onclick = (e) => {
      if (e.target.closest(".fi-del") || e.target.closest(".fi-check")
          || e.target.closest(".fi-rename") || e.target.closest(".fi-copy")) return;
      setFlowSelection(f.id);
    };
    item.querySelector(".fi-copy").onclick = (e) => {
      e.stopPropagation();
      duplicateFlow(f);
    };
    item.querySelector(".fi-rename").onclick = (e) => {
      e.stopPropagation();
      const nameEl = item.querySelector(".fi-name");
      startInlineRename(nameEl, f.name, (val) => {
        f.name = uniqueFlowName(val);   // 功能名唯一：重名自动 _1/_2；即时持久化、不进撤销
        renderFlows(); renderCanvas();
        persistFlows();
      });
    };
    item.querySelector(".fi-del").onclick = (e) => {
      e.stopPropagation();
      deleteFlow(f);
    };
    const check = item.querySelector(".fi-check");
    check.onclick = (e) => e.stopPropagation();
    check.querySelector("input").onchange = (e) => {
      if (e.target.checked) {
        if (!state.checkedFlows.includes(f.id)) state.checkedFlows.push(f.id);
      } else {
        state.checkedFlows = state.checkedFlows.filter(x => x !== f.id);
      }
      scheduleUiStateSave();   // 按项目记忆勾选（防抖落盘 ui_state.json）
    };
    list.appendChild(item);
  });
}

// 通用确认弹窗（ROG 风格，替代原生 confirm）；返回 Promise<boolean>
function confirmDialog({ title = "确认", en = "CONFIRM", msg = "", okText = "确认", danger = false } = {}) {
  return new Promise(resolve => {
    const modal = $("#confirm-modal");
    $("#confirm-title").textContent = title;
    $("#confirm-en").textContent = en;
    $("#confirm-msg").innerHTML = msg;
    const okBtn = $("#btn-confirm-ok");
    okBtn.innerHTML = (danger ? icon("trash") : "") + okText;
    okBtn.className = "btn " + (danger ? "btn-danger" : "btn-accent");
    modal.hidden = false;

    const close = (val) => {
      modal.hidden = true;
      okBtn.onclick = null;
      cancelBtn.onclick = null;
      closeBtn.onclick = null;
      modal.onclick = null;
      document.removeEventListener("keydown", onKey);
      resolve(val);
    };
    const cancelBtn = $("#btn-confirm-cancel");
    const closeBtn = $("#btn-confirm-close");
    const onKey = (e) => {
      if (e.key === "Escape") { e.preventDefault(); close(false); }
      else if (e.key === "Enter") { e.preventDefault(); close(true); }
    };
    okBtn.onclick = () => close(true);
    cancelBtn.onclick = () => close(false);
    closeBtn.onclick = () => close(false);
    modal.onclick = (e) => { if (e.target === modal) close(false); };
    document.addEventListener("keydown", onKey);
  });
}

// 录制前置确认弹窗（标准 modal 样式，同管理/设置）；返回 Promise<boolean>。
// 仅当目标功能已有步骤、录制会替换其内容时，在「开始录制之前」弹出。
function recordReplaceDialog(flowName, stepCount) {
  return new Promise(resolve => {
    const modal = $("#record-confirm-modal");
    $("#record-confirm-msg").innerHTML =
      `功能「<b>${escapeHtml(flowName)}</b>」中已有 <b>${stepCount}</b> 步。<br>` +
      `开始录制将<b>清空并替换</b>这些内容，且不可恢复。是否继续？`;
    const okBtn = $("#btn-record-confirm-ok");
    const cancelBtn = $("#btn-record-confirm-cancel");
    const closeBtn = $("#btn-record-confirm-close");
    modal.hidden = false;

    const close = (val) => {
      modal.hidden = true;
      okBtn.onclick = null;
      cancelBtn.onclick = null;
      closeBtn.onclick = null;
      modal.onclick = null;
      document.removeEventListener("keydown", onKey);
      resolve(val);
    };
    const onKey = (e) => {
      if (e.key === "Escape") { e.preventDefault(); close(false); }
      else if (e.key === "Enter") { e.preventDefault(); close(true); }
    };
    okBtn.onclick = () => close(true);
    cancelBtn.onclick = () => close(false);
    closeBtn.onclick = () => close(false);
    modal.onclick = (e) => { if (e.target === modal) close(false); };
    document.addEventListener("keydown", onKey);
  });
}

async function deleteFlow(f) {
  if (!state.project) return;
  const ok = await confirmDialog({
    title: "删除功能", en: "DELETE FLOW", danger: true, okText: "确认删除",
    msg: `确定删除功能 <b>「${escapeHtml(f.name)}」</b>？<br>节点库中的节点会保留。`,
  });
  if (!ok) return;
  const idx = state.project.flows.findIndex(x => x.id === f.id);
  if (idx < 0) return;
  state.project.flows.splice(idx, 1);
  if (state.currentFlowId === f.id) {
    state.currentFlowId = (state.project.flows[0] && state.project.flows[0].id) || null;
  }
  state.selectedStepId = null;
  // 该功能若被勾选过，同步摘掉这个 id（避免留下僵尸勾选）
  if (state.checkedFlows.includes(f.id)) {
    state.checkedFlows = state.checkedFlows.filter(x => x !== f.id);
    scheduleUiStateSave();
  }
  renderFlows(); renderCanvas(); renderProps();
  persistFlows();   // 功能删除即时持久化（不进流程撤销）
  toast("已删除功能「" + f.name + "」");
}

// 功能名去重：base 已被占用时追加 _1/_2…
// （原 excludeId 形参已删除：唯一调用点误传源功能 id，使源功能被排除出占用集合，
//   导致去重完全失效、复制必然产生同名功能。）
function uniqueFlowName(base) {
  if (!state.project) return base;
  const used = new Set(state.project.flows.map(f => f.name));
  if (!used.has(base)) return base;
  let k = 1;
  while (used.has(base + "_" + k)) k++;
  return base + "_" + k;
}

// 复制功能：深拷贝步骤（新 step id）、新功能 id、重名去重；
// ★本地节点(in_library:false)按设计只属于单个功能：复制功能时必须为其生成独立副本，
//   否则两个功能的步骤会共用同一 Node 对象（改一处另一功能跟着变，且本地节点不在节点库、
//   没有「断开链接」入口）。库节点(in_library:true)保持共享——那是节点库的实例语义。
// 插入到原功能紧后面，即时持久化，并自动选中新副本（照节点库复制模式）
async function duplicateFlow(src) {
  if (!state.project) return;
  const copy = deepClone(src);
  copy.id = uid("flow");
  copy.name = uniqueFlowName(src.name + "_副本");
  // 为源步骤引用的本地节点各建一份独立副本（同一本地节点被多步引用 → 映射到同一新副本）
  const localMap = {};   // 旧本地节点 id -> 新副本 id
  (src.steps || []).forEach(s => {
    if (s.kind !== "node" || localMap[s.node_id] !== undefined) return;
    const n = findNode(s.node_id);
    if (!n || n.in_library !== false) return;   // 仅本地节点；库节点保持共享
    const nc = JSON.parse(JSON.stringify(n));
    nc.id = uid("node");
    nc.in_library = false;
    if (nc.image_data) state.newImages[nc.id] = nc.image_data;
    state.project.nodes.push(nc);
    localMap[s.node_id] = nc.id;
  });
  copy.steps = copy.steps.map(s => {
    s.id = uid("step");
    if (s.kind === "node" && localMap[s.node_id] !== undefined) s.node_id = localMap[s.node_id];
    return s;
  });
  const idx = state.project.flows.findIndex(f => f.id === src.id);
  state.project.flows.splice(idx + 1, 0, copy);
  await persistFlows();
  renderFlows();               // 先重建列表，新副本才进入 DOM（否则要重启才可见）
  setFlowSelection(copy.id);   // 再选中，此时才能给新元素加 active
  toast("已复制功能「" + copy.name + "」");
}

// 一次性自动修复（幂等）：本地节点(in_library:false)按设计只属于单个功能，但历史版本的
// 「复制功能」曾让多个功能共用同一本地节点对象（改一处另一功能跟着变）。此处检测被 ≥2 个
// 功能引用的本地节点，第一个引用它的功能保留原节点，其余功能各拿到一份独立副本并改指。
// 修完再跑无事发生，故每次载入项目调一次即可。
function repairCrossFlowLocalNodes() {
  if (!state.project) return 0;
  const refFlows = {};   // 本地节点 id -> 引用它的功能 id 列表（按功能顺序、去重）
  state.project.flows.forEach(f => {
    const seen = new Set();
    (f.steps || []).forEach(s => {
      if (s.kind !== "node" || seen.has(s.node_id)) return;
      const n = findNode(s.node_id);
      if (!n || n.in_library !== false) return;   // 只看本地节点
      seen.add(s.node_id);
      (refFlows[s.node_id] || (refFlows[s.node_id] = [])).push(f.id);
    });
  });
  let repaired = 0;
  Object.keys(refFlows).forEach(nodeId => {
    const owners = refFlows[nodeId];
    if (owners.length < 2) return;
    const src = findNode(nodeId);
    if (!src) return;
    owners.slice(1).forEach(fid => {
      const flow = state.project.flows.find(x => x.id === fid);
      if (!flow) return;
      const nc = JSON.parse(JSON.stringify(src));
      nc.id = uid("node");
      nc.in_library = false;
      if (nc.image_data) state.newImages[nc.id] = nc.image_data;
      state.project.nodes.push(nc);
      flow.steps.forEach(s => {
        if (s.kind === "node" && s.node_id === nodeId) s.node_id = nc.id;
      });
      repaired++;
    });
  });
  return repaired;
}

// 功能列表内拖拽排序
function moveFlowTo(flowId, targetIndex) {
  if (!state.project) return;
  const flows = state.project.flows;
  const from = flows.findIndex(x => x.id === flowId);
  if (from < 0) return;
  let to = targetIndex;
  if (from < to) to -= 1;
  const [moved] = flows.splice(from, 1);
  to = Math.max(0, Math.min(to, flows.length));
  flows.splice(to, 0, moved);
  renderFlows();
  persistFlows();   // 功能排序即时持久化（不进流程撤销）
}

function bindFlowListDnd() {
  const list = $("#flow-list");
  let marker = null, markerIndex = -1;
  const hideMarker = () => { if (marker) { marker.remove(); marker = null; } markerIndex = -1; };

  list.addEventListener("dragover", (e) => {
    if (!e.dataTransfer.types.includes("text/flow-id")) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    const idx = flowInsertIndex(list, e.clientY);
    if (idx !== markerIndex) { showMarker(list, idx); markerIndex = idx; }
  });
  list.addEventListener("drop", (e) => {
    if (!e.dataTransfer.types.includes("text/flow-id")) return;
    e.preventDefault();
    const id = e.dataTransfer.getData("text/flow-id");
    const idx = markerIndex >= 0 ? markerIndex : flowInsertIndex(list, e.clientY);
    hideMarker();
    if (id) moveFlowTo(id, idx);
  });
  list.addEventListener("dragleave", (e) => {
    if (!list.contains(e.relatedTarget)) hideMarker();
  });
  document.addEventListener("dragend", hideMarker);

  function showMarker(lv, index) {
    if (!marker) {
      marker = document.createElement("div");
      marker.className = "flow-insert-marker";
    }
    const items = [...lv.querySelectorAll(".flow-item")];
    const total = state.project ? state.project.flows.length : items.length;
    index = Math.max(0, Math.min(index, total));
    if (index < items.length) lv.insertBefore(marker, items[index]);
    else lv.appendChild(marker);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (marker) marker.style.height = "22px";
    }));
  }
}

function flowInsertIndex(list, clientY) {
  const items = [...list.querySelectorAll(".flow-item")];
  for (let i = 0; i < items.length; i++) {
    const r = items[i].getBoundingClientRect();
    if (clientY < r.top + r.height / 2) return i;
  }
  return items.length;
}

function addFlow() {
  if (!state.project) { toast("请先选择或新建项目", true); return; }
  const flow = { id: uid("flow"), name: uniqueFlowName("新功能"), steps: [],
                 jitter_px: 0, repeat_count: 0, bezier_on: true, bezier_chaos: 0.35 };
  state.project.flows.push(flow);
  state.currentFlowId = flow.id;
  state.selectedStepId = null;
  state.selectedLibNodeId = null;
  renderFlows(); renderCanvas(); renderProps();
  persistFlows();   // 功能新增即时持久化（不进流程撤销、不点亮保存）
  // 直接进入名称内联输入状态；改名即时持久化
  requestAnimationFrame(() => {
    const item = document.querySelector(`#flow-list .flow-item[data-flow-id="${flow.id}"] .fi-name`);
    if (item) startInlineRename(item, flow.name, (val) => {
      flow.name = uniqueFlowName(val);   // 功能名唯一：重名自动 _1/_2
      renderFlows(); renderCanvas();
      persistFlows();
    });
  });
  toast("已新建功能，直接输入名称；从右侧拖入节点拼流程");
}


// ---------- 流程画布 ----------
function renderCanvas(runState) {
  const canvas = $("#canvas");
  const flow = currentFlow();
  // 面板英文副标题保持固定 "FLOW"，不随所选功能名变化
  canvas.innerHTML = "";

  if (!flow) {
    canvas.innerHTML = `<div class="canvas-empty">${icon("plus")}<p>先在左侧新建或选择一个功能</p></div>`;
    return;
  }
  if (!flow.steps.length) {
    canvas.innerHTML = `<div class="canvas-empty">${icon("download")}<p>录制或从节点库中拖入节点</p></div>`;
    return;
  }

  flow.steps.forEach((step, i) => {
    if (step.kind === "wait") {
      // 等待块：缩成挂在交界处的小图标（自带连接线），不额外加 connector
      canvas.appendChild(buildWaitJunction(step, i, runState));
    } else {
      canvas.appendChild(buildStepCard(step, i, runState));
      // 仅当下一步也是节点时，才在两张卡片之间加普通连接线（等待步骤自带连接行）
      const next = flow.steps[i + 1];
      if (next && next.kind !== "wait") {
        const conn = document.createElement("div");
        conn.className = "connector" +
          (runState && runState.running && i === runState.cur ? " live" : "");
        canvas.appendChild(conn);
      }
    }
  });
}

// 等待块：渲染为 26px 高的连接行，小芯片挂在交界处左侧外边；点击可选中编辑时长
function buildWaitJunction(step, i, runState) {
  const row = document.createElement("div");
  row.className = "wait-junction";
  row.dataset.stepId = step.id;
  if (step.id === state.selectedStepId) row.classList.add("selected");
  if (runState && runState.running) {
    if (i === runState.cur) row.classList.add("running");
    if (i < runState.cur) row.classList.add("done");
  }
  const ms = step.wait_min === step.wait_max
    ? fmtWait(step.wait_min)
    : fmtWait(step.wait_min) + "~" + fmtWait(step.wait_max);
  row.innerHTML = `
    <div class="wj-line"></div>
    <div class="wj-chip">
      ${icon("timer")}<span>${ms}</span>
      <button class="wj-del">${icon("x")}</button>
    </div>`;
  row.querySelector(".wj-chip").onclick = () => setStepSelection(step.id);
  row.querySelector(".wj-del").onclick = (e) => {
    e.stopPropagation();
    stepAction(step, "del");
  };
  // 等待块也可拖拽排序（与节点卡片同一套 step 拖拽机制；运行中禁拖）
  row.draggable = !(runState && runState.running);
  row.addEventListener("dragstart", (e) => {
    e.dataTransfer.setData("text/step-id", step.id);
    e.dataTransfer.effectAllowed = "copyMove";
    row.classList.add("dragging");
  });
  row.addEventListener("dragend", () => row.classList.remove("dragging"));
  return row;
}

// 等待时长紧凑显示：<1s 显示 ms，否则显示秒
function fmtWait(ms) {
  ms = +ms || 0;
  return ms >= 1000 ? (ms / 1000) + "s" : ms + "ms";
}

// 断开链接：把引用节点库源节点的步骤，转为引用一个独立的流程本地节点（深拷贝当前数据）
function breakLink(step) {
  const src = findNode(step.node_id);
  if (!src || src.in_library !== true) return;
  pushUndo();
  const local = JSON.parse(JSON.stringify(src));
  local.id = uid("node");
  local.in_library = false;
  if (local.image_data) state.newImages[local.id] = local.image_data;
  state.project.nodes.push(local);
  step.node_id = local.id;
  scheduleSave();
  renderFlows(); renderCanvas(); renderProps();
  toast("已断开链接，成为独立节点（可单独编辑）");
}

// 名称内联改名：把名称元素临时替换为输入框，回车/失焦提交，Esc 取消
function startInlineRename(nameEl, currentName, onCommit) {
  if (!nameEl) return;
  const input = document.createElement("input");
  input.type = "text";
  input.className = "inline-rename";
  input.value = currentName || "";
  input.setAttribute("draggable", "false");
  nameEl.style.display = "none";
  nameEl.parentNode.insertBefore(input, nameEl.nextSibling);

  // 重命名期间禁止拖动所在项：找到最近的可拖行，临时关掉 draggable
  const dragRow = nameEl.closest(
    ".pm-row, .flow-item, .step-card, .wait-junction, .lib-node");
  let prevDraggable = null;
  if (dragRow) {
    prevDraggable = dragRow.getAttribute("draggable");
    dragRow.setAttribute("draggable", "false");
  }
  // 输入框上彻底拦拖拽（防止框选文字时把项拖走）
  const killDrag = (e) => { e.preventDefault(); e.stopPropagation(); };
  input.addEventListener("dragstart", killDrag);

  input.focus();
  input.select();
  let done = false;
  const finish = (save) => {
    if (done) return; done = true;
    // 恢复可拖
    if (dragRow) {
      if (prevDraggable === null) dragRow.removeAttribute("draggable");
      else dragRow.setAttribute("draggable", prevDraggable);
    }
    const val = input.value.trim();
    nameEl.style.display = "";
    input.remove();
    if (save && val && val !== (currentName || "")) onCommit(val);
  };
  input.addEventListener("keydown", (e) => {
    e.stopPropagation();
    if (e.key === "Enter") { e.preventDefault(); finish(true); }
    else if (e.key === "Escape") { e.preventDefault(); finish(false); }
  });
  input.addEventListener("blur", () => finish(true));
}

// ---- 轻量选中：只切换高亮 class + 刷新属性面板，不重建列表（保留名字元素，内联改名才能触发）----
function clearStepHighlight() {
  document.querySelectorAll("#canvas .step-card, #canvas .wait-junction")
    .forEach(el => el.classList.remove("selected"));
}
function clearLibHighlight() {
  document.querySelectorAll("#node-lib .lib-node").forEach(el => el.classList.remove("selected"));
}

function setLibSelection(nodeId) {
  state.selectedLibNodeId = nodeId;   // 单击总是选中（幂等），保证内联改名时元素/选中不被打断
  state.selectedStepId = null;
  clearStepHighlight();
  document.querySelectorAll("#node-lib .lib-node").forEach(el => {
    el.classList.toggle("selected", el.dataset.nodeId === nodeId);
  });
  syncLibButtons();
  renderProps();
}

function setStepSelection(stepId) {
  state.selectedStepId = stepId;
  state.selectedLibNodeId = null;
  clearLibHighlight();
  document.querySelectorAll("#canvas .step-card, #canvas .wait-junction").forEach(el => {
    el.classList.toggle("selected", el.dataset.stepId === stepId);
  });
  syncLibButtons();
  renderProps();
}

function setFlowSelection(flowId) {
  let reverted = false;
  if (flowId !== state.currentFlowId && state.dirty) {
    revertFlowDomainToSaved();   // 切换到别的功能且有未保存修改 → 复原为最后保存状态
    reverted = true;
    toast("已复原为最后保存的状态");
  }
  state.currentFlowId = flowId;
  // 复原后目标功能可能已不存在（它本身是未保存的新功能被丢弃）→ 回退到第一个
  if (!state.project.flows.some(fl => fl.id === state.currentFlowId)) {
    state.currentFlowId = (state.project.flows[0] && state.project.flows[0].id) || null;
  }
  state.selectedStepId = null;
  state.selectedLibNodeId = null;
  if (reverted) {
    renderFlows();   // 复原改变了功能列表数据，需重建（重建后 active 按 currentFlowId 设置）
  } else {
    document.querySelectorAll("#flow-list .flow-item").forEach(el => {
      el.classList.toggle("active", el.dataset.flowId === state.currentFlowId);
    });
  }
  clearLibHighlight();
  syncLibButtons();
  renderCanvas();   // 画布内容随功能更换
  renderProps();
  // 该功能的截图按需补取（已缓存的直接命中，无请求）
  ensureImages(flowNodes(currentFlow())).then(got => { if (got) renderCanvasQuiet(); });
}

function buildStepCard(step, i, runState) {
  const card = document.createElement("div");
  card.className = "step-card";
  card.dataset.stepId = step.id;
  if (step.id === state.selectedStepId) card.classList.add("selected");
  // 不再给“跑过的步骤”打勾/置灰：只标记当前正在执行的步骤
  if (runState && runState.running && i === runState.cur) {
    card.classList.add("running");
  }
  const isNode = step.kind !== "wait";
  const busy = !!(state.running || state.intervalRunning ||
                  state.batchRunning || state.loopRunning);
  const intervalWaiting = !!state.intervalRunning && state.intervalPhase === "wait";
  const activeIdx = (runState && runState.running) ? runState.cur
                  : (intervalWaiting ? state._lastNodeIdx : -1);
  const isActive = isNode && i === activeIdx;

  // 拖拽排序（运行中禁止拖动）
  card.draggable = !(runState && runState.running);
  card.addEventListener("dragstart", (e) => {
    e.dataTransfer.setData("text/step-id", step.id);
    e.dataTransfer.effectAllowed = "copyMove";   // 画布内移动排序 / 拖到节点库复制
    card.classList.add("dragging");
  });
  card.addEventListener("dragend", () => card.classList.remove("dragging"));

  let body, chainHtml = "";
  if (step.kind === "wait") {
    body = `
      <div class="step-icon">${icon("timer")}</div>
      <div class="step-info">
        <div class="step-name">等待</div>
        <div class="step-meta">${step.wait_min} – ${step.wait_max} ms</div>
      </div>`;
  } else {
    const node = findNode(step.node_id);
    const nodeSrc = node ? nodeImg(node) : "";
    const thumb = node && node.type === "key_press"
      ? `<div class="step-icon">${icon("keyboard")}</div>`
      : (nodeSrc
          ? `<img class="step-thumb" src="${nodeSrc}" draggable="false">`
          : `<div class="step-icon">${icon("mouse")}</div>`);
    const name = node ? (node.name || NODE_LABELS[node.type] || "节点") : "（节点已删除）";
    const meta = node
      ? (node.type === "key_press" ? `按键 · ${comboName(node)}`
                                   : `${NODE_LABELS[node.type] || node.type} · 延迟 ${node.delay_min}-${node.delay_max}ms`)
      : "引用丢失";
    body = `${thumb}
      <div class="step-info">
        <div class="step-name">${escapeHtml(name)}</div>
        <div class="step-meta">${escapeHtml(meta)}</div>
      </div>`;
    // 引用节点库源节点（带锁链=引用占位符）：常显锁链，点击断开为独立节点
    if (node && node.in_library === true) {
      chainHtml = `<button class="step-link" data-tip="已链接到节点库（引用）· 点击断开为独立节点\nLinked to Library Node · Click to Unlink">${icon("link")}</button>`;
    }
  }

  // 运行键已移到卡片外侧（见下方 .step-line），这里不再放卡片内按钮。

  card.innerHTML = `
    <div class="step-num">${i + 1}</div>
    ${body}
    ${chainHtml}
    <div class="step-actions">
      ${step.kind === "wait" ? "" : `<button class="sa-rename">${icon("edit")}</button>`}
      <button class="sa-del">${icon("x")}</button>
    </div>`;

  card.onclick = () => setStepSelection(step.id);
  card.querySelectorAll(".step-actions button").forEach(b => {
    b.draggable = false;
  });
  card.querySelector(".sa-del").onclick = (e) => {
    e.stopPropagation();
    stepAction(step, "del");
  };
  const renameBtn = card.querySelector(".sa-rename");
  if (renameBtn) renameBtn.onclick = (e) => {
    e.stopPropagation();
    const nd = findNode(step.node_id);
    if (!nd) return;
    startInlineRename(card.querySelector(".step-name"), nd.name, (val) => {
      if (nd.in_library === true) {
        nd.name = val;                 // 引用占位符：改名到源头库节点（不进流程撤销）
        scheduleSave();
        renderLibrary(); renderCanvasQuiet();
      } else {
        pushUndo();
        nd.name = val;
        scheduleSave();
        renderLibrary(); renderCanvasQuiet();
      }
    });
  };
  const linkBtn = card.querySelector(".step-link");
  if (linkBtn) {
    linkBtn.draggable = false;
    linkBtn.onclick = (e) => {
      e.stopPropagation();
      breakLink(step);
    };
  }
  // 双击截图缩略图 → 重新截图（单击仍冒泡到卡片 → 选中该步骤）
  const thumb = card.querySelector(".step-thumb");
  if (thumb) {
    const nd = findNode(step.node_id);
    if (nd && nodeCanCapture(nd)) {
      thumb.classList.add("capturable");
      thumb.dataset.tip = "双击重新截图\nDouble-click to Re-capture";
      thumb.addEventListener("dblclick", (e) => {
        e.stopPropagation();
        openCapture(nd);
      });
    }
  }
  // 运行键放在卡片【外侧右边】（兄弟元素，避免被卡片切角 clip-path 裁掉）
  const line = document.createElement("div");
  line.className = "step-line";
  if (isNode && (isActive || !busy)) {
    const paused = !!state.paused;
    const btn = document.createElement("button");
    btn.className = "step-run-ctl" + (isActive ? " active" : "");
    btn.draggable = false;
    btn.innerHTML = icon(isActive ? (paused ? "play" : "pause") : "play");
    btn.dataset.tip = isActive
      ? (paused ? `继续运行（F9）
Resume` : `暂停运行（F9）
Pause`)
      : `从此步骤开始运行
Run from here`;
    btn.onclick = (e) => {
      e.stopPropagation();
      if (isActive) togglePause();
      else runFlowFromStep(step.id);
    };
    line.appendChild(card);
    line.appendChild(btn);
    return line;
  }
  line.appendChild(card);
  return line;
}

// 画布内拖拽排序：把步骤移动到指定落点
function moveStepTo(stepId, targetIndex) {
  const flow = currentFlow();
  if (!flow) return;
  const from = flow.steps.findIndex(s => s.id === stepId);
  if (from < 0) return;
  pushUndo();
  let to = targetIndex;
  if (from < to) to -= 1;   // 先删除原元素，其后的落点索引前移
  const [moved] = flow.steps.splice(from, 1);
  to = Math.max(0, Math.min(to, flow.steps.length));
  flow.steps.splice(to, 0, moved);
  scheduleSave();
  renderFlows(); renderCanvas(); renderProps();
}

function stepAction(step, act) {
  const flow = currentFlow();
  pushUndo();
  const idx = flow.steps.indexOf(step);
  if (act === "del") {
    flow.steps.splice(idx, 1);
    if (state.selectedStepId === step.id) state.selectedStepId = null;
  }
  scheduleSave();
  renderFlows(); renderCanvas(); renderProps();
}

// 画布拖拽委托：同时支持「步骤排序」与「节点库拖入」，用动态插入条做让位动画
function bindCanvasDnd() {
  const canvas = $("#canvas");
  let dragKind = "";   // "step" | "node"
  let dragId = "";
  let marker = null;
  let markerIndex = -1;

  const hideMarker = () => {
    if (marker) { marker.remove(); marker = null; }
    markerIndex = -1;
    canvas.classList.remove("dragging");
  };

  document.addEventListener("dragstart", (e) => {
    const t = e.target;
    if (t && t.closest && (t.closest(".step-card") || t.closest(".wait-junction"))) {
      dragKind = "step";
    } else if (t && t.closest && t.closest(".lib-node")) {
      dragKind = "node";
    } else {
      dragKind = "";
    }
  });

  canvas.addEventListener("dragover", (e) => {
    if (!dragKind) return;
    e.preventDefault();
    canvas.classList.add("dragging");
    e.dataTransfer.dropEffect = dragKind === "step" ? "move" : "copy";
    const flow = currentFlow();
    if (!flow) return;
    const idx = insertIndexFromEvent(canvas, e.clientY);
    if (idx !== markerIndex) {
      showInsertMarker(canvas, idx);
      markerIndex = idx;
    }
  });

  canvas.addEventListener("drop", (e) => {
    if (!dragKind) return;
    e.preventDefault();
    const idx = markerIndex >= 0 ? markerIndex
      : insertIndexFromEvent(canvas, e.clientY);
    hideMarker();
    if (dragKind === "step") {
      const stepId = e.dataTransfer.getData("text/step-id");
      if (stepId) moveStepTo(stepId, idx);
    } else {
      const nodeId = e.dataTransfer.getData("text/node-id");
      if (nodeId) addNodeToFlow(nodeId, idx);
    }
    dragKind = ""; dragId = "";
  });

  canvas.addEventListener("dragleave", (e) => {
    // 只有真正离开画布（不是进入子元素）才隐藏
    if (!canvas.contains(e.relatedTarget)) hideMarker();
  });
  document.addEventListener("dragend", () => { hideMarker(); dragKind = ""; dragId = ""; });

  function showInsertMarker(cv, index) {
    if (!marker) {
      marker = document.createElement("div");
      marker.className = "insert-marker";
    }
    const rows = [...cv.querySelectorAll(".step-card, .wait-junction")];
    const flow = currentFlow();
    const total = flow ? flow.steps.length : rows.length;
    index = Math.max(0, Math.min(index, total));
    if (index < rows.length) cv.insertBefore(marker, rows[index]);
    else cv.appendChild(marker);
    // 下一帧再撑开高度，触发过渡动画（把后续卡片平滑推开）
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (marker) marker.style.height = "30px";
    }));
  }
}

// 节点库内部拖拽排序（只重排库节点，流程本地节点相对位置保持不变）
function bindLibraryReorderDnd() {
  const lib = $("#node-lib");
  let marker = null, markerIndex = -1;
  const hideMarker = () => { if (marker) { marker.remove(); marker = null; } markerIndex = -1; };

  function libInsertIndex(clientY) {
    const rows = [...lib.querySelectorAll(".lib-node")];
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i].getBoundingClientRect();
      if (clientY < r.top + r.height / 2) return i;
    }
    return rows.length;
  }

  function showMarker(index) {
    if (!marker) {
      marker = document.createElement("div");
      marker.className = "lib-insert-marker";
    }
    const rows = [...lib.querySelectorAll(".lib-node")];
    index = Math.max(0, Math.min(index, rows.length));
    if (index < rows.length) lib.insertBefore(marker, rows[index]);
    else lib.appendChild(marker);
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (marker) marker.style.height = "22px";
    }));
  }

  lib.addEventListener("dragover", (e) => {
    const types = e.dataTransfer && e.dataTransfer.types;
    if (!types || !Array.from(types).includes("text/lib-reorder")) return;
    e.preventDefault();
    e.stopPropagation();
    e.dataTransfer.dropEffect = "move";
    lib.classList.remove("drag-over");   // 库内排序不显示"链接"高亮
    const idx = libInsertIndex(e.clientY);
    if (idx !== markerIndex) { showMarker(idx); markerIndex = idx; }
  });
  lib.addEventListener("drop", (e) => {
    const types = e.dataTransfer && e.dataTransfer.types;
    if (!types || !Array.from(types).includes("text/lib-reorder")) return;
    e.preventDefault();
    e.stopPropagation();
    const id = e.dataTransfer.getData("text/lib-reorder");
    const idx = markerIndex >= 0 ? markerIndex : libInsertIndex(e.clientY);
    hideMarker();
    if (id) moveLibNodeTo(id, idx);
  });
  lib.addEventListener("dragleave", (e) => {
    if (!lib.contains(e.relatedTarget)) hideMarker();
  });
  document.addEventListener("dragend", hideMarker);
}

// 把库节点移动到库内目标位；重建 nodes 数组时保持流程本地节点的相对位置
function moveLibNodeTo(nodeId, targetIndex) {
  if (!state.project) return;
  const all = state.project.nodes;
  const libNodes = all.filter(n => n.in_library !== false);
  const from = libNodes.findIndex(n => n.id === nodeId);
  if (from < 0) return;
  let to = targetIndex;
  if (from < to) to -= 1;
  const [moved] = libNodes.splice(from, 1);
  to = Math.max(0, Math.min(to, libNodes.length));
  libNodes.splice(to, 0, moved);
  // 用新的库顺序重建：本地节点(in_library===false)按原相对顺序插回原位
  const locals = all.filter(n => n.in_library === false);
  const rebuilt = [];
  let li = 0, ki = 0;
  for (const n of all) {
    if (n.in_library === false) rebuilt.push(locals[li++]);
    else rebuilt.push(libNodes[ki++]);
  }
  state.project.nodes = rebuilt;
  renderLibrary();
  persistNodeEdit(moved);   // 库结构改动自动落盘（不点亮流程保存按钮）
}

// 节点库放置：把流程里的步骤(节点)拖到节点库 → 复制为一个节点库节点（等待块不允许）
function bindLibraryDnd() {
  const lib = $("#node-lib");

  function hasType(e, type) {
    const t = e.dataTransfer && e.dataTransfer.types;
    return !!(t && Array.from(t).includes(type));
  }

  lib.addEventListener("dragover", (e) => {
    e.preventDefault();   // 必须阻止默认行为，浏览器才会在该区域允许 drop
    e.dataTransfer.dropEffect = "copy";   // 步骤 effectAllowed=copyMove，允许 copy
    if (hasType(e, "text/step-id")) lib.classList.add("drag-over");
  });
  lib.addEventListener("dragleave", (e) => {
    if (!lib.contains(e.relatedTarget)) lib.classList.remove("drag-over");
  });
  lib.addEventListener("drop", (e) => {
    lib.classList.remove("drag-over");
    const stepId = e.dataTransfer.getData("text/step-id");
    if (!stepId) return;        // 非流程步骤（如库内节点拖动）→ 忽略
    e.preventDefault();
    const flow = currentFlow();
    const step = flow && flow.steps.find(s => s.id === stepId);
    if (!step) return;
    if (step.kind === "wait") { toast("等待块不能加入节点库", true); return; }
    const src = findNode(step.node_id);
    if (!src) { toast("该步骤引用的节点已删除", true); return; }
    if (src.in_library !== false) { toast("该节点已在节点库中（已链接）", true); return; }
    // 提升为库节点：不复制、不改 id，步骤继续引用同一对象 → 立即成为实例（占位符）。
    // 引用它的所有步骤都随之链接（实例语义）。
    src.in_library = true;
    state.undoStack = [];   // 节点从流程本地域移到库域，清空撤销避免跨域 id 冲突
    state.selectedLibNodeId = src.id;
    state.selectedStepId = null;
    persistNodeEdit(src);
    renderLibrary(); renderCanvas(); renderProps();
    toast("已链接到节点库：" + (src.name || "节点"));
  });
  document.addEventListener("dragend", () => lib.classList.remove("drag-over"));
}

// 按鼠标 Y 与各卡片中点比较，得出插入索引（插到第几张卡片之前）
function insertIndexFromEvent(canvas, clientY) {
  const rows = [...canvas.querySelectorAll(".step-card, .wait-junction")];
  for (let i = 0; i < rows.length; i++) {
    const r = rows[i].getBoundingClientRect();
    if (clientY < r.top + r.height / 2) return i;
  }
  return rows.length;
}

function addNodeToFlow(nodeId, index) {
  const flow = currentFlow();
  if (!flow) { toast("请先选择功能", true); return; }
  if (!findNode(nodeId)) return;
  pushUndo();
  flow.steps.splice(index, 0, { id: uid("step"), kind: "node", node_id: nodeId });
  scheduleSave();
  renderFlows(); renderCanvas();
}

// 插入等待块：插到「当前选中步骤」的下方；没有选中（或选中项已失效）则追加到最底部。
// 插入后自动选中新块，右侧属性面板立刻显示等待时长可直接调。
function addWait() {
  const flow = currentFlow();
  if (!flow) { toast("请先选择功能", true); return; }
  const idx = flow.steps.findIndex(s => s.id === state.selectedStepId);   // -1 = 未选中
  const at = idx >= 0 ? idx + 1 : flow.steps.length;
  pushUndo();
  const step = { id: uid("step"), kind: "wait", wait_min: 500, wait_max: 1500 };
  flow.steps.splice(at, 0, step);
  scheduleSave();
  renderFlows(); renderCanvas();
  setStepSelection(step.id);   // 必须在 splice 之后：画布重建后才能高亮到它
  toast(idx >= 0 ? "已在选中节点下方插入等待块" : "已插入等待块（末尾）");
}

// ---------- 数字输入框：自建步进器 ----------
// 原生 <input type=number> 的步进器是浏览器按「浅色 UA 主题」画的：深色皮肤上会
// 贴出一块白底方块，还只在聚焦/悬停时才冒出来，与本作风格完全不搭；而 Chromium
// 又不允许重绘它（appearance:none 之后连自绘背景也不画）。所以 CSS 里彻底隐藏，
// 这里在 DOM 上自动包一层 .num-wrap 并补一对上下按钮。
// 用「自动包裹 + MutationObserver」而不是逐个改模板：属性面板每次重绘、各弹窗、
// 以后新增的数字框都能自动跟上（全站 16 个）。
// 按钮点击 = 按 min/max/step 自己算并 clamp 后写回 value，再派发 input 事件，
// 于是属性面板原有的 .oninput 逻辑（保存 / 重绘画布）一行都不用改。
function decorateNumberInputs(root) {
  (root || document).querySelectorAll('input[type="number"]:not([data-num-ready])').forEach(inp => {
    const host = inp.parentElement;
    if (!host) return;
    inp.dataset.numReady = "1";        // 先打标：MutationObserver 回环时不会重复包裹
    if (host.classList.contains("num-wrap")) return;

    const wrap = document.createElement("div");
    wrap.className = "num-wrap";
    host.insertBefore(wrap, inp);

    const step = document.createElement("div");
    step.className = "num-step";
    step.innerHTML = '<button type="button" class="num-up" tabindex="-1" aria-label="增加"></button>'
                   + '<button type="button" class="num-dn" tabindex="-1" aria-label="减少"></button>';
    wrap.appendChild(inp);
    wrap.appendChild(step);

    const nudge = (dir) => {
      const cur = parseFloat(inp.value);
      const size = parseFloat(inp.step) || 1;                       // 缺省步长 1（step="any" 同）
      const min = inp.min === "" ? -Infinity : parseFloat(inp.min);
      const max = inp.max === "" ? Infinity : parseFloat(inp.max);
      let v = (isNaN(cur) ? 0 : cur) + dir * size;
      v = Math.min(max, Math.max(min, v));
      v = Math.round(v * 1e6) / 1e6;                                 // 去掉 0.05 步进的浮点尾巴
      inp.value = String(v);
      inp.dispatchEvent(new Event("input", { bubbles: true }));      // 触发既有 oninput
    };
    let holdT = null, holdI = null;
    const stopHold = () => { clearTimeout(holdT); clearInterval(holdI); holdT = holdI = null; };
    const startHold = (dir) => {
      stopHold();
      nudge(dir);
      holdT = setTimeout(() => { holdI = setInterval(() => nudge(dir), 70); }, 400);  // 长按连加/连减
    };
    // preventDefault：按下按钮不夺走输入框焦点（与原生步进器的手感一致）
    step.querySelector(".num-up").addEventListener("pointerdown", e => { e.preventDefault(); startHold(1); });
    step.querySelector(".num-dn").addEventListener("pointerdown", e => { e.preventDefault(); startHold(-1); });
    step.addEventListener("pointerup", stopHold);
    step.addEventListener("pointerleave", stopHold);
    step.addEventListener("pointercancel", stopHold);
  });
}

// ---------- 属性面板 ----------
// 属性面板当前显示的节点：与 renderProps 的选择逻辑一致——节点库选中优先，否则取选中步骤的节点
function currentPropNode() {
  const libNode = findNode(state.selectedLibNodeId);
  if (libNode) return libNode;
  const flow = currentFlow();
  const step = flow && flow.steps.find(s => s.id === state.selectedStepId);
  if (step && step.kind !== "wait") return findNode(step.node_id);
  return null;
}

// 同步属性面板头部按钮：
//   预览位置（eye）—— 仅鼠标类、非空节点显示；
//   重新拾取（crosshair）—— 面板显示任何节点即可用（含空节点），否则置灰。
// node 传 undefined 时按 currentPropNode() 取；传 null 强制全部复位。
function syncPropButtons(node) {
  const n = node === undefined ? currentPropNode() : node;
  const prev = $("#btn-preview-pos");
  if (prev) prev.hidden = !(n && n.type !== "key_press" && !n.empty);
  const pick = $("#btn-pick");
  if (pick) pick.disabled = !n;
}

function renderProps() {
  const box = $("#props");
  syncPropButtons(null);

  // 节点库选中的节点优先：不依赖“已选中功能”，点了库节点就显示它的参数
  const libNode = findNode(state.selectedLibNodeId);
  if (libNode) {
    syncPropButtons(libNode);
    if (libNode.empty) {
      box.innerHTML = `<div class="props-hint">空节点（待拾取）<br>保持选中，点右上角 ◎ 重新拾取位置或按键</div>`;
      return;
    }
    renderNodeProps(box, libNode); return;
  }

  const flow = currentFlow();
  if (!flow) { box.innerHTML = `<div class="props-hint">请先选择功能</div>`; return; }

  const step = flow.steps.find(s => s.id === state.selectedStepId);
  if (!step) { box.innerHTML = `<div class="props-hint">选择节点以编辑属性</div>`; return; }

  if (step.kind === "wait") {
    box.innerHTML = `
      <div class="prop-row">
        <div class="prop-label">等待时长 <span class="pl-en">WAIT ms</span></div>
        <div class="prop-range">
          <input type="number" id="p-wmin" value="${step.wait_min}"><span>–</span>
          <input type="number" id="p-wmax" value="${step.wait_max}">
        </div>
      </div>`;
    $("#p-wmin").oninput = e => { step.wait_min = +e.target.value || 0; scheduleSave(); renderCanvasQuiet(); };
    $("#p-wmax").oninput = e => { step.wait_max = +e.target.value || 0; scheduleSave(); renderCanvasQuiet(); };
    return;
  }

  const node = findNode(step.node_id);
  if (!node) { box.innerHTML = `<div class="props-hint">引用的节点已删除</div>`; return; }
  // 链接到节点库的节点也可直接在此编辑：与库是同一对象，改动两边同步（实例语义）。
  // 卡片上的锁链按钮仍可手动断开为独立节点。
  syncPropButtons(node);
  renderNodeProps(box, node);
}

// 节点属性编辑（流程步骤引用的节点 与 节点库选中的节点 共用同一套表单）
function renderNodeProps(box, node) {
  // 旧数据兜底：个别旧节点可能缺 bezier 子对象，避免整块面板渲染失败
  if (!node.bezier || typeof node.bezier !== "object") {
    node.bezier = { enabled: true, curvature: 1, steps_min: 18, steps_max: 35,
                    overshoot_chance: 0.15, overshoot_amount: 0.06 };
  }
  // 点击类型（仅鼠标节点）：拾取来的节点按拾取按键定类型，此处可随时改。
  const CLICK_TYPES = [["left_click", "左键"], ["right_click", "右键"],
                       ["middle_click", "中键"], ["left_double", "双击"]];
  const mouseFields = node.type !== "key_press" ? `
    <div class="prop-row">
      <div class="prop-label">点击类型 <span class="pl-en">BUTTON</span></div>
      <div class="seg" id="p-ctype">${CLICK_TYPES.map(([v, l]) =>
        `<button class="seg-btn${node.type === v ? " active" : ""}" data-ctype="${v}">${l}</button>`).join("")}</div>
    </div>
    <div class="prop-row">
      <div class="prop-label">前置延迟 <span class="pl-en">DELAY ms · 点击前等待</span></div>
      <div class="prop-range">
        <input type="number" id="p-dmin" value="${node.delay_min}"><span>–</span>
        <input type="number" id="p-dmax" value="${node.delay_max}">
      </div>
    </div>
    <div class="prop-row">
      <div class="prop-label">抖动半径 <span class="pl-en">RADIUS px · 圆内随机落点</span></div>
      <div class="prop-range"><input type="number" id="p-jr" min="0" value="${node.jitter_radius != null ? node.jitter_radius : 10}"></div>
    </div>
    <div class="prop-row">
      <div class="prop-label">按住时长 <span class="pl-en">HOLD ms · 按下到抬起</span></div>
      <div class="prop-range">
        <input type="number" id="p-hmin" value="${node.hold_min}"><span>–</span>
        <input type="number" id="p-hmax" value="${node.hold_max}">
      </div>
    </div>
    <div class="prop-row">
      <div class="prop-label">重复点击 <span class="pl-en">REPEAT · 额外次数，0=只点一次</span></div>
      <div class="prop-range"><input type="number" id="p-repeat" min="0" value="${node.repeat_count != null ? node.repeat_count : 0}"></div>
    </div>
    <div class="prop-row">
      <div class="prop-label">重复间隔 <span class="pl-en">REPEAT GAP ms · 基准 ± 随机</span></div>
      <div class="prop-range">
        <input type="number" id="p-rint" min="0" value="${node.repeat_interval != null ? node.repeat_interval : 500}">
        <span>±</span>
        <input type="number" id="p-rjit" min="0" value="${node.repeat_jitter != null ? node.repeat_jitter : 150}">
      </div>
    </div>
    <div class="prop-row prop-switch">
      <div class="prop-label" style="margin:0">贝塞尔轨迹 <span class="pl-en">BEZIER · 全程生效</span></div>
      <label class="switch"><input type="checkbox" id="p-bez" ${node.bezier.enabled ? "checked" : ""}><span class="sl"></span></label>
    </div>
    <div class="prop-row">
      <div class="prop-label">轨迹混乱率 <span class="pl-en">CHAOS 0-1 · 越大越曲折</span></div>
      <div class="prop-range"><input type="number" id="p-chaos" min="0" max="1" step="0.05" value="${node.bezier.curvature}"></div>
    </div>` : "";

  if (node.type === "key_press") {
    renderKeyProps(box, node);
    return;
  }
  box.innerHTML = mouseFields;

  box.querySelectorAll("#p-ctype .seg-btn").forEach(b => {
    b.onclick = () => {
      node.type = b.dataset.ctype;
      persistNodeEdit(node);
      renderLibrary();
      renderCanvasQuiet();
      renderProps();
    };
  });

  const bindNum = (loSel, hiSel, loKey, hiKey) => {
    $(loSel).oninput = e => { node[loKey] = +e.target.value || 0; persistNodeEdit(node); };
    $(hiSel).oninput = e => { node[hiKey] = +e.target.value || 0; persistNodeEdit(node); };
  };
  bindNum("#p-dmin", "#p-dmax", "delay_min", "delay_max");
  bindNum("#p-hmin", "#p-hmax", "hold_min", "hold_max");
  $("#p-jr").oninput = e => { node.jitter_radius = Math.max(0, +e.target.value || 0); persistNodeEdit(node); };
  $("#p-repeat").oninput = e => { node.repeat_count = Math.max(0, Math.floor(+e.target.value || 0)); persistNodeEdit(node); };
  $("#p-rint").oninput = e => { node.repeat_interval = Math.max(0, +e.target.value || 0); persistNodeEdit(node); };
  $("#p-rjit").oninput = e => { node.repeat_jitter = Math.max(0, +e.target.value || 0); persistNodeEdit(node); };
  $("#p-bez").onchange = e => { node.bezier.enabled = e.target.checked; persistNodeEdit(node); };
  $("#p-chaos").oninput = e => {
    let v = +e.target.value || 0; v = Math.min(1, Math.max(0, v));
    node.bezier.curvature = v; persistNodeEdit(node);
  };
}

// ---------- 键盘节点：组合键编辑（点按键直接录入，无需拾取） ----------
const MOD_VKS = [17, 16, 18, 91];                       // Ctrl, Shift, Alt, Win（通用 vk）
const MOD_LABEL = { 17: "Ctrl", 16: "Shift", 18: "Alt", 91: "Win" };
const SPECIAL_VK_LABEL = {
  13: "Enter", 27: "Esc", 32: "Space", 9: "Tab", 8: "Backspace", 46: "Delete",
  45: "Insert", 36: "Home", 35: "End", 33: "PageUp", 34: "PageDown",
  37: "←", 38: "↑", 39: "→", 40: "↓",
  19: "Pause", 44: "PrtSc", 145: "ScrollLock",
  192: "`", 186: ";", 187: "=", 188: ",", 189: "-", 190: ".", 191: "/",
  219: "[", 220: "\\", 221: "]", 222: "'",
};

function vkToLabel(vk) {
  if (MOD_LABEL[vk]) return MOD_LABEL[vk];
  if (SPECIAL_VK_LABEL[vk]) return SPECIAL_VK_LABEL[vk];
  if (vk >= 48 && vk <= 57) return String.fromCharCode(vk);          // 0-9
  if (vk >= 65 && vk <= 90) return String.fromCharCode(vk + 32);     // a-z
  if (vk >= 96 && vk <= 105) return "Num" + (vk - 96);              // 小键盘
  return "vk" + vk;
}

// 组合键自动命名：Ctrl+Shift+a；只剩修饰键显示修饰键；全空显示"按键"
function comboName(node) {
  const mods = (node.mods || []).map(v => MOD_LABEL[v] || vkToLabel(v));
  if (node.vk) return [...mods, vkToLabel(node.vk)].join("+");
  return mods.join("+") || "按键";
}

// 是否为系统自动生成的位置节点默认名：旧版「位置 N」与新版「位置 (cx, cy)」（含 _k 去重后缀）
function isDefaultPosName(name) {
  return /^位置\s*\d+(?:_\d+)?$/.test(name) || /^位置\s*\(-?\d+\s*,\s*-?\d+\)(?:_\d+)?$/.test(name);
}

// 节点名去重：base 已被占用时追加 _1/_2…；excludeId 指定的节点自身不计入占用
function uniqueNodeName(base, excludeId) {
  if (!state.project) return base;
  const used = new Set(state.project.nodes.filter(n => n.id !== excludeId).map(n => n.name));
  if (!used.has(base)) return base;
  let k = 1;
  while (used.has(base + "_" + k)) k++;
  return base + "_" + k;
}

// ---------- 节点库内存剪贴板（跨项目可用；不污染系统剪贴板） ----------
// 仅承载节点数据
let clipboard = null;

// 深拷贝（数据均为可 JSON 序列化的结构）
function deepClone(o) { return JSON.parse(JSON.stringify(o)); }

// 复制节点库选中节点
function copyNodeToClipboard(node) {
  const data = deepClone(node);
  // 懒加载的图可能只在缓存里：复制时把 dataURL 带进剪贴板，
  // 这样跨项目粘贴也能把截图写进目标项目。
  const url = nodeImg(node);
  if (url && !data.image_data) data.image_data = url;
  clipboard = { data };
  toast("已复制节点「" + (node.name || "未命名") + "」");
}
// 粘贴节点到当前项目节点库：新 id、入库、重名去重；返回新节点
function pasteNodeFromClipboard() {
  if (!state.project) { toast("请先选择或新建项目", true); return null; }
  const copy = deepClone(clipboard.data);
  copy.id = uid("node");
  copy.in_library = true;
  delete copy.empty;
  copy.name = uniqueNodeName(copy.name || "未命名");
  if (copy.image_data) state.newImages[copy.id] = copy.image_data;
  state.project.nodes.push(copy);
  state.selectedLibNodeId = copy.id;
  persistNodeEdit(copy);
  renderLibrary(); renderCanvasQuiet(); renderProps();
  toast("已粘贴节点「" + copy.name + "」");
  return copy;
}

let _keyCaptureHandler = null;
// 进入"等待按键"状态：捕获下一个键。onKey(vk)：vk=null=Esc取消，false=不支持，否则键码
function armCapture(onKey) {
  if (_keyCaptureHandler) document.removeEventListener("keydown", _keyCaptureHandler, true);
  const handler = (e) => {
    e.preventDefault(); e.stopPropagation();
    document.removeEventListener("keydown", handler, true);
    _keyCaptureHandler = null;
    const vk = e.keyCode;
    if (vk === 27) return onKey(null);                 // Esc 取消
    if (vk >= 112 && vk <= 123) return onKey(false);  // F1-F24（含 F9 停止热键）
    if (vk >= 166 && vk <= 185) return onKey(false);  // 多媒体/浏览器/启动键
    onKey(vk);
  };
  _keyCaptureHandler = handler;
  document.addEventListener("keydown", handler, true);
}
function cancelCapture() {
  if (_keyCaptureHandler) {
    document.removeEventListener("keydown", _keyCaptureHandler, true);
    _keyCaptureHandler = null;
  }
}

function renderKeyProps(box, node) {
  if (!Array.isArray(node.mods)) node.mods = [];
  // 左右变体修饰键归并为通用 vk（兼容录制生成的 160/162/164/92 等）
  const MOD_CANON = { 160: 16, 161: 16, 162: 17, 163: 17, 164: 18, 165: 18, 91: 91, 92: 91 };
  node.mods = [...new Set(node.mods.map(v => MOD_CANON[v] || v))];

  // 空槽持久化在 node._pending（下划线字段不进后端存档、不影响运行）。
  // 槽位 = 已填修饰键(有序) + 已填主键 + 至多一个 null 空槽。
  if (!Array.isArray(node._pending)) node._pending = [];
  let slots = [];
  MOD_VKS.forEach(v => { if (node.mods.includes(v)) slots.push(v); });
  if (node.vk) slots.push(node.vk);
  node._pending.forEach(() => slots.push(null));

  const apply = (oldCombo) => {
    // 同步“显示用的组合键标签”。名字只有原本就是自动组合键名（或空）时才跟着改，
    // 用户自定义的名字（如“上一个桌面”）保留，不会被改键覆盖。
    const combo = comboName(node);
    node.key_name = combo;
    if (!node.name || node.name === oldCombo) node.name = combo;
    persistNodeEdit(node);
    renderLibrary();
    renderCanvasQuiet();
  };

  // 把槽位写回 node.mods / node.vk / node._pending（null 进 _pending）
  const writeBack = () => {
    const filled = slots.filter(v => v != null);
    node.mods = MOD_VKS.filter(v => filled.includes(v));
    const mains = filled.filter(v => !MOD_VKS.includes(v));
    node.vk = mains.length ? mains[mains.length - 1] : 0;
    node._pending = slots.filter(v => v == null);
  };

  const hasEmpty = slots.some(v => v == null);

  // 让某个槽进入捕获状态（互斥，同时只有一个）
  const armSlot = (chip, idx) => {
    cancelCapture();
    box.querySelectorAll(".key-chip").forEach(c => c.classList.remove("key-capturing"));
    chip.classList.add("key-capturing");
    chip.textContent = "按键…";
    armCapture(vk => {
      chip.classList.remove("key-capturing");
      if (vk == null) { renderProps(); return; }   // Esc：保留空槽/原值，不删除
      if (vk === false) { toast("该按键不支持", true); renderProps(); return; }
      // 重复修饰键：忽略
      if (MOD_VKS.includes(vk) && slots.some((x, j) => j !== idx && x === vk)) {
        toast(MOD_LABEL[vk] + " 已存在", true); renderProps(); return;
      }
      const oldCombo = comboName(node);
      slots[idx] = vk;
      writeBack();
      apply(oldCombo);
      renderProps();   // 重排（修饰键归位、主键到末尾、空槽仍在末尾）
    });
  };

  const rowHtml = (v, idx) => `
    <div class="key-row">
      <button type="button" class="key-chip${v == null ? " key-empty" : ""}" data-idx="${idx}">${v == null ? "按键…" : vkToLabel(v)}</button>
      <button type="button" class="key-del" data-del="${idx}" data-tip="删除该键\nDelete Key">${icon("trash")}</button>
    </div>`;

  box.innerHTML = `
    <div class="prop-label">组合按键 <span class="pl-en">KEYS · 点空槽后按键盘</span></div>
    <button type="button" class="btn btn-mini" id="key-add" ${hasEmpty ? "disabled" : ""}><span class="key-add-ic">${icon("plus")}</span>增加按键</button>
    <div class="key-rows">${slots.map(rowHtml).join("")}</div>`;

  box.querySelectorAll(".key-chip").forEach(chip => {
    chip.onclick = () => armSlot(chip, +chip.dataset.idx);
  });
  box.querySelectorAll(".key-del").forEach(btn => {
    btn.onclick = () => {
      cancelCapture();
      const oldCombo = comboName(node);
      slots.splice(+btn.dataset.del, 1);
      writeBack();
      apply(oldCombo); renderProps();
    };
  });

  $("#key-add").onclick = () => {
    if (slots.some(v => v == null)) return;   // 已有空槽：禁用，不做任何事
    cancelCapture();
    slots.push(null);          // 只加一个空栏目占位，不捕获、不提示
    writeBack();               // null 进 _pending，node.mods/vk 不变
    apply(comboName(node));    // 仅同步 key_name（组合不变、名字保持）
    renderProps();
  };
}

// 刷新画布但保留当前选中（输入参数时不重建属性面板，避免失焦）
function renderCanvasQuiet() {
  const flow = currentFlow();
  if (!flow) return;
  renderFlows();
  renderCanvas(state.running ? { running: true, cur: state._cur || 0 } : null);
  // 重新选中
  state.selectedStepId && document.querySelectorAll(".step-card").forEach(c => c.classList.remove("selected"));
}

// ---------- 自定义截图（框选区域） ----------
// 节点是否可截图：鼠标点击类（有截图意义）；键盘/滚轮/空节点不截图
function nodeCanCapture(node) {
  return !!node && node.type !== "key_press"
    && node.type !== "scroll_up" && node.type !== "scroll_down"
    && !node.empty;
}

async function openCapture(node) {
  if (!nodeCanCapture(node)) return;
  // 框选在独立的原生全屏窗口完成（主窗自动隐藏/恢复），这里阻塞等待结果
  const res = await api().capture_region();
  if (!res || !res.ok) {
    if (res && res.cancelled) return;   // Esc 取消，静默
    toast((res && res.error) || "截图失败", true);
    return;
  }
  node.image_data = res.image;
  state.newImages[node.id] = res.image;   // 下次保存落盘
  persistNodeEdit(node);
  renderLibrary(); renderCanvasQuiet();
  toast("已更新截图");
}

// ---------- 拾取（统一：点击目标位置 或 按下按键） ----------
// 由拾取结果构造节点（id 由调用方决定；截图 dataURL 由调用方登记到 newImages）
function makeKeyNode(d) {
  return {
    id: uid("node"), name: comboName({ vk: d.vk, mods: d.mods }), type: "key_press",
    cx: 0, cy: 0, ref_width: 1920, ref_height: 1080, image: "", image_data: "",
    delay_min: 200, delay_max: 500,
    jitter_radius: 0, repeat_count: 0,
    hold_min: 40, hold_max: 100, vk: d.vk, key_name: d.key_name,
    mods: Array.isArray(d.mods) ? d.mods : [],
    in_library: true,
    bezier: { enabled: false, curvature: 1, steps_min: 18, steps_max: 35,
              overshoot_chance: 0.15, overshoot_amount: 0.06 },
  };
}

function makeClickNode(d) {
  return {
    id: uid("node"), name: "", type: d.type || "left_click",
    cx: d.cx, cy: d.cy, ref_width: d.ref_w, ref_height: d.ref_h,
    image: d.image_name, image_data: "data:image/png;base64," + d.image_b64,
    delay_min: 300, delay_max: 800,
    jitter_radius: 10, repeat_count: 0, repeat_interval: 500, repeat_jitter: 150,
    hold_min: 40, hold_max: 120, vk: 0, key_name: "",
    in_library: true,
    bezier: { enabled: true, curvature: 1, steps_min: 18, steps_max: 35,
              overshoot_chance: 0.15, overshoot_amount: 0.06 },
  };
}

function bindWindowIfNeeded(d) {
  if (d.window_title && state.project && !state.project.window_title) {
    state.project.window_title = d.window_title;
    log("已自动绑定窗口：" + d.window_title, "l-accent");
  }
}

// 节点库头部 ＋：只添加一个"空节点"（不立即拾取）；选中后点属性面板右上角 ◎ 拾取获取位置/按键
function addEmptyNode() {
  if (!state.project) { toast("请先选择或新建项目", true); return; }
  const node = {
    id: uid("node"), name: "", type: "left_click",
    cx: 0, cy: 0, ref_width: 1920, ref_height: 1080, image: "", image_data: "",
    delay_min: 300, delay_max: 800,
    jitter_radius: 10, repeat_count: 0, repeat_interval: 500, repeat_jitter: 150,
    hold_min: 40, hold_max: 120, vk: 0, key_name: "",
    in_library: true, empty: true,   // empty=待拾取；◎ 拾取后被新数据替换、该标记消失
    bezier: { enabled: true, curvature: 1, steps_min: 18, steps_max: 35,
              overshoot_chance: 0.15, overshoot_amount: 0.06 },
  };
  state.project.nodes.push(node);
  state.selectedLibNodeId = node.id;   // 自动选中，方便直接点 ◎ 拾取
  persistNodeEdit(node);
  renderLibrary(); renderProps();
  toast("已添加空节点：保持选中，点属性面板右上角 ◎ 拾取位置或按键");
}

// 属性面板头部 ◎：重新拾取，更新属性面板当前显示的那个节点
// （id 保持不变，流程引用不丢；库节点/流程本地节点都可直接重拾取）
async function pickUpdateNode() {
  if (!state.project) { toast("请先选择或新建项目", true); return; }
  const target = currentPropNode();
  if (!target) { toast("请先选择要修改的节点", true); return; }
  const idx = state.project.nodes.indexOf(target);
  if (idx < 0) { toast("该节点已不存在", true); return; }
  toast("重新拾取以更新「" + (target.name || "该节点") + "」…（Esc 取消）");
  const res = await api().pick_any();
  if (res.cancelled) { toast("已取消拾取"); return; }
  if (!res.ok) { toast(res.error || "拾取失败", true); return; }
  const d = res.data;
  const keepId = target.id;
  let fresh;
  if (d.kind === "key") {
    fresh = makeKeyNode(d);   // 名称由前端 comboName 生成（如 Ctrl+Num1），再做重名去重
    fresh.name = uniqueNodeName(fresh.name, keepId);
  } else {
    fresh = makeClickNode(d);
    bindWindowIfNeeded(d);
    // 位置节点：保留用户自定义名；默认名（旧「位置 N」/ 新「位置 (cx, cy)」）视为未自定义
    fresh.name = target.name && !isDefaultPosName(target.name)
      ? target.name
      : uniqueNodeName(`位置 (${d.cx}, ${d.cy})`, keepId);
  }
  fresh.id = keepId;
  // 保留原归属：库节点留库、流程本地节点留本地（否则会把本地节点错误提升进库）
  fresh.in_library = target.in_library !== false;
  if (fresh.image_data) state.newImages[keepId] = fresh.image_data;
  state.project.nodes.splice(idx, 1, fresh);
  persistNodeEdit(fresh);
  renderLibrary();
  renderCanvasQuiet();   // 刷新流程中引用该节点的卡片（名称/缩略图）
  renderProps();         // 空节点拾取后，属性面板从"待拾取"提示刷新为参数编辑
  if (d.kind === "key") {
    toast("已更新为按键「" + fresh.name + "」");
    log(`更新节点为按键 ${fresh.name} (VK ${d.vk})`, "l-ok");
  } else {
    toast("已更新节点「" + fresh.name + "」");
    log(`更新节点为位置「${fresh.name}」 @ (${d.cx}, ${d.cy})`, "l-ok");
  }
}

// 预览当前属性面板对应鼠标节点的屏幕位置
async function previewCurrentNode() {
  const node = currentPropNode();
  if (!node) { toast("请先选择一个鼠标节点", true); return; }
  if (node.type === "key_press") { toast("按键节点没有鼠标位置", true); return; }
  if (node.empty) { toast("空节点还没有位置，请先拾取", true); return; }
  const r = await api().preview_node(node);
  if (!r || !r.ok) { toast((r && r.error) || "预览失败", true); }
}

// 同步节点库选中态：选中节点已不存在则清空（重拾取按钮已移至属性面板，见 syncPropButtons）
function syncLibButtons() {
  if (!findNode(state.selectedLibNodeId)) state.selectedLibNodeId = null;
}

// 删除节点库节点 = 自动断开链接：引用它的每个步骤各保留一份独立副本（in_library:false），
// 此后互不影响；不再产生悬空引用。不弹二次确认、不进 Ctrl+Z。
function deleteLibNode(n) {
  if (!state.project) return;
  // 1) 为所有引用该库节点的步骤，各自生成独立本地节点并改指
  state.project.flows.forEach(f => {
    f.steps.forEach(s => {
      if (s.kind !== "node" || s.node_id !== n.id) return;
      const copy = JSON.parse(JSON.stringify(n));
      copy.id = uid("node");
      copy.in_library = false;
      if (copy.image_data) state.newImages[copy.id] = copy.image_data;
      state.project.nodes.push(copy);
      s.node_id = copy.id;
    });
  });
  // 2) 删除库节点本体
  const idx = state.project.nodes.findIndex(x => x.id === n.id);
  if (idx >= 0) state.project.nodes.splice(idx, 1);
  if (state.selectedLibNodeId === n.id) state.selectedLibNodeId = null;
  state.undoStack = [];   // 结构已变，清空撤销避免跨域 id 冲突
  persistNodeEdit(n);
  renderLibrary();
  renderCanvas();
  renderProps();
  toast("已删除库节点「" + (n.name || "未命名") + "」，流程中的引用已自动断开为独立节点");
}

// ---------- 运行 / 停止 ----------
async function runFlow(flowId) {
  if (!state.project) { toast("请先选择项目", true); return; }
  if (!(await saveNow())) { toast("保存失败，请重试", true); return; }
  setSavedBaseline();
  const res = await api().run_flow(flowId);
  if (!res.ok) {
    toast(res.error || "启动失败", true);
    log(res.error || "启动失败", "l-err");
    return;
  }
  state.runId = res.run_id;
  state.running = true;
  state.runFlowId = flowId;
  state._cur = 0;
  state.runStart = Date.now();
  resetPauseState();          // 新的一轮：清掉上次的暂停残留
  setRunningUI(true);
  clearInterval(state.runTimer);
  state.runTimer = setInterval(tickTime, 500);
  tickTime();
}

// 从某个步骤开始单次运行（步骤卡片上的 ▶）
async function runFlowFromStep(stepId) {
  if (!state.project) { toast("请先选择项目", true); return; }
  if (state.running || state.intervalRunning || state.batchRunning || state.loopRunning) {
    toast("正在运行，请先停止", true); return;
  }
  const f = currentFlow();
  if (!f) { toast("请先选择功能", true); return; }
  if (!(await saveNow())) { toast("保存失败，请重试", true); return; }
  setSavedBaseline();
  const res = await api().run_flow_from(f.id, stepId);
  if (!res || !res.ok) { toast((res && res.error) || "启动失败", true); return; }
  state.runId = res.run_id;
  state.running = true;
  state.runFlowId = f.id;
  state._cur = 0;
  state.runStart = Date.now();
  resetPauseState();
  renderCanvas();
  setRunningUI(true);
  clearInterval(state.runTimer);
  state.runTimer = setInterval(tickTime, 500);
  tickTime();
}

function tickTime() {
  // 暂停期间计时冻结（否则暂停时数字继续走，恢复后与后端对不上）
  const pauseExtra = state.paused ? (Date.now() - state.pauseStart) : 0;
  const sec = Math.floor((Date.now() - state.runStart - state.pausedTotal
                          - pauseExtra) / 1000);
  const mm = String(Math.floor(sec / 60)).padStart(2, "0");
  const ss = String(sec % 60).padStart(2, "0");
  $("#status-time").textContent = `${mm}:${ss}`;
}

function stopRun() {
  if (state.batchRunning) {
    api().stop_run();
    finishBatch();
    toast("已停止批量运行");
  } else if (state.loopRunning) {
    api().stop_run();
    finishLoop();
    toast("已停止循环运行");
  } else if (state.intervalRunning) {
    api().stop_interval_run();
    finishInterval();
    toast("已停止间隔运行");
  } else {
    api().stop_run();
    finishRun(false, "已停止");
  }
}

// ---------- 暂停 / 继续 ----------
// 暂停按钮文案/外观（后端 state.paused 为唯一真值；热键触发也走这里）
function setPausedUI(paused) {
  const btn = $("#btn-pause");
  if (!btn) return;
  btn.classList.toggle("paused", !!paused);
  const lab = $("#btn-pause-label");
  if (lab) lab.textContent = paused ? "继续" : "暂停";
  btn.dataset.tip = paused
    ? "继续运行（F9）\nResume"
    : "暂停运行（F9）\nPause";
}

// 统一的暂停状态入口（按钮返回值 + paused/resumed 事件都会调用，幂等）
function applyPaused(paused) {
  paused = !!paused;
  if (paused === state.paused) return;
  if (paused) {
    state.paused = true;
    state.pauseStart = Date.now();
  } else {
    const extra = Date.now() - state.pauseStart;
    state.pausedTotal += extra;
    state.pauseStart = 0;
    state.paused = false;
    // 间隔运行的等待倒计时顺延：后端暂停期间冻结，前端也要跟着冻结
    if (state.intervalWaitEnd) state.intervalWaitEnd += extra;
  }
  setPausedUI(state.paused);
  if (state.running) {
    setRailStatus("running", state.paused ? "已暂停" : "运行中");
  } else if (state.intervalRunning) {
    setRailStatus("running", state.paused ? "已暂停" : "等待");
  }
  // 按阶段刷新右上角时间，并重绘画布让步骤上的 ⏸/▶ 立即切换
  if (state.running) {
    tickTime();
    renderCanvas({ running: true, cur: state._cur || 0 });
  } else if (state.intervalRunning) {
    tickIntervalWait();
    renderCanvas();
  } else {
    tickTime();
  }
}

// 一轮运行开始/结束时清空暂停残留（否则下次运行会带着旧暂停态）
function resetPauseState() {
  state.paused = false;
  state.pauseStart = 0;
  state.pausedTotal = 0;
  state.intervalWaitEnd = 0;
  state._lastNodeIdx = -1;
  setPausedUI(false);
  const btn = $("#btn-pause");
  if (btn) btn.hidden = true;
}

async function togglePause() {
  const res = state.paused ? await api().resume_run() : await api().pause_run();
  if (!res || !res.ok) { toast((res && res.error) || "操作失败", true); return; }
  applyPaused(!!res.paused);
  if (res.paused) toast("已暂停（F9 继续 · F10 停止）");
  else toast("已继续运行");
}

// 左侧竖栏顶部状态灯：mode = 'idle' | 'running' | 'error'；label 为短状态名（灯下方文字）
function setRailStatus(mode, label) {
  const el = $("#rail-status");
  if (!el) return;
  el.classList.toggle("running", mode === "running");
  el.classList.toggle("error", mode === "error");
  el.dataset.tip = "状态：" + label;   // 状态灯提示随状态更新（原来写的是原生 title）
  const lab = $("#rail-status-label");
  if (lab) lab.textContent = label;
}

function setRunningUI(running) {
  const box = $("#run-status");
  box.classList.toggle("running", running);
  if (!running) box.classList.remove("error");
  const busy = running || state.intervalRunning || state.batchRunning || state.loopRunning;
  $("#btn-run").hidden = busy;
  $("#btn-interval").hidden = busy;
  $("#btn-stop").hidden = !busy;
  $("#btn-pause").hidden = !busy;
  setPausedUI(state.paused);
  if (running) {
    setRailStatus("running", state.paused ? "已暂停" : "运行中");
  } else if (state.intervalRunning) {
    setRailStatus("running", state.paused ? "已暂停" : "等待");
  } else if (!state.batchRunning && !state.loopRunning) {
    setRailStatus("idle", "就绪");
  }
  if (!running) {
    clearInterval(state.runTimer);
    $("#status-step").textContent = "";
    if (!state.intervalRunning) $("#status-time").textContent = "";
  }
  renderFlows();
}

function finishRun(ok, msg) {
  state.running = false;
  state.runFlowId = null;
  resetPauseState();
  setRunningUI(false);
  const box = $("#run-status");
  box.classList.toggle("error", !ok);
  setRailStatus(ok ? "idle" : "error", ok ? "完成" : "停止");
  renderCanvas();
  if (ok) toast("运行完成");
  else if (msg) toast(msg, true);
}

// ---------- Python -> JS 事件 ----------
window.onPyEvent = function (ev) {
  // 陈旧运行的收尾事件：run_id 与当前运行不符 → 丢弃
  // （否则「旧运行的 interval_stopped」会把「新运行的界面」关掉，但脚本还在跑）
  if (ev.run_id != null && ev.run_id !== state.runId
      && (ev.kind === "finished" || ev.kind === "interval_stopped"
          || ev.kind === "batch_finished" || ev.kind === "loop_finished")) {
    return;
  }
  if (ev.kind === "log") {
    const isErr = ev.message.includes("失败") || ev.message.includes("停止") || ev.message.includes("！");
    log(ev.message, isErr ? "l-err" : "");
  } else if (ev.kind === "step") {
    log(ev.message, "l-accent");
  } else if (ev.kind === "progress") {
    state._cur = ev.cur;
    $("#status-step").textContent = `STEP ${ev.cur + 1}/${ev.total}`;
    if (ev.flow_id === state.currentFlowId) {
      // 记录“最近执行过的节点步骤”下标（间隔等待时把 ⏸/▶ 挂到它上面）
      const _fl = currentFlow();
      if (_fl && _fl.steps[ev.cur] && _fl.steps[ev.cur].kind !== "wait") {
        state._lastNodeIdx = ev.cur;
      }
      renderCanvas({ running: true, cur: ev.cur });
    }
  } else if (ev.kind === "finished") {
    if (state.intervalRunning || state.batchRunning || state.loopRunning) return; // 循环/批量由各自事件驱动
    if (ev.ok) { log("■ 运行完成", "l-ok"); finishRun(true); }
    else { log("✕ " + (ev.error || "运行结束"), "l-err"); finishRun(false, ev.error); }
  } else if (ev.kind === "paused") {
    applyPaused(true);
  } else if (ev.kind === "resumed") {
    applyPaused(false);
  } else if (ev.kind === "interval_phase") {
    state.intervalRound = ev.round;
    state.intervalTotal = ev.total || 0;
    if (ev.phase === "run") {
      state.intervalPhase = "run";
      state.running = true;
      clearInterval(state.intervalTimer);
      setRunningUI(true);
      state.runStart = Date.now();
      clearInterval(state.runTimer);
      state.runTimer = setInterval(tickTime, 500);
      tickTime();
    } else {
      state.intervalPhase = "wait";
      state.running = false;
      clearInterval(state.runTimer);
      $("#status-step").textContent = "";
      $("#status-time").textContent = "";
      state.intervalWaitEnd = Date.now() + ev.seconds * 1000;
      clearInterval(state.intervalTimer);
      state.intervalTimer = setInterval(tickIntervalWait, 250);
      tickIntervalWait();
      setRunningUI(false);
      // 等待阶段：把 ⏸/▶ 显示在上一轮最后执行过的节点上
      renderCanvas();
    }
  } else if (ev.kind === "batch_progress") {
    state.batchFlowId = ev.flow_id;
    state.runFlowId = ev.flow_id;
    state.running = true;
    state.runStart = Date.now();
    state._cur = 0;
    clearInterval(state.runTimer);
    state.runTimer = setInterval(tickTime, 500);
    tickTime();
    setRailStatus("running", `批量 ${ev.index}/${ev.total}`);
    renderFlows();
    if (ev.flow_id === state.currentFlowId) renderCanvas({ running: true, cur: 0 });
  } else if (ev.kind === "batch_finished") {
    log("■ 批量运行完成", "l-ok");
    finishBatch();
  } else if (ev.kind === "interval_stopped") {
    finishInterval();
    log("■ 间隔运行已结束", "l-err");
  } else if (ev.kind === "loop_progress") {
    state.loopRound = ev.round;
    state.loopFlowId = ev.flow_id;
    state.runFlowId = ev.flow_id;
    state.running = true;
    state.runStart = Date.now();
    state._cur = 0;
    clearInterval(state.runTimer);
    state.runTimer = setInterval(tickTime, 500);
    tickTime();
    const roundTxt = ev.total_rounds
      ? `循环 ${ev.round}/${ev.total_rounds}`
      : `循环 ${ev.round}`;
    setRailStatus("running", roundTxt);
    $("#status-step").textContent = `${roundTxt} · ${ev.index}/${ev.flow_total} ${ev.name}`;
    renderFlows();
    if (ev.flow_id === state.currentFlowId) renderCanvas({ running: true, cur: 0 });
  } else if (ev.kind === "loop_finished") {
    log("■ 循环运行完成", "l-ok");
    finishLoop();
  } else if (ev.kind === "theme") {
    // 托盘右键切换主题：与设置弹窗写同一份设置，这里立即换肤并同步分段控件
    // （applyTheme 会一并刷新 state.themeMode 与 #theme-seg 的 .active）
    applyTheme(ev.theme || "auto");
    toast(ev.theme === "light" ? "已切换为浅色模式"
         : ev.theme === "dark" ? "已切换为深色模式"
         : "已设为跟随系统");
  } else if (ev.kind === "ui_scale") {
    // 托盘右键切换界面比例：与设置弹窗写同一份设置，这里同步分段控件高亮
    // （窗口物理尺寸 / WebView2 整体缩放已由 Python 端应用好）
    // 静默切换：不弹底部提示（切档时窗口尺寸会变，提示反而干扰）
    applyUiScale(ev.value || ev.mode || "auto");
  }
};

// ---------- 录制 ----------
async function toggleRecord() {
  if (state.recording) return;
  if (!state.project) { toast("请先选择或新建项目", true); return; }
  const flow = currentFlow();
  if (!flow) { toast("请先新建一个功能，再录制到该功能", true); return; }
  // 功能已有内容：在「开始录制之前」提醒会被替换（空功能不弹）
  if (flow.steps.length) {
    const goOn = await recordReplaceDialog(flow.name, flow.steps.length);
    if (!goOn) return;
  }
  state.recording = true;
  const btn = $("#btn-record");
  btn.classList.add("recording");
  btn.innerHTML = icon("record") + "停止";
  btn.dataset.tip = "停止录制\nStop Recording";
  toast("录制中…操作鼠标键盘，F10 结束（Esc 取消）");
  let res;
  try {
    res = await api().record();
  } catch (e) {
    res = { ok: false, error: (e && e.message) || String(e) };
  }
  state.recording = false;
  btn.classList.remove("recording");
  btn.innerHTML = icon("record") + "录制";
  btn.dataset.tip = "录制操作\nRecord";
  if (!res) { toast("录制失败", true); return; }
  if (res.cancelled) { toast("已取消录制"); return; }
  if (!res.ok) { toast(res.error || "录制失败", true); return; }
  await buildRecordedFlow(res.data);
}

// 录制结果生成节点 + 步骤，写入"当前功能"的流程画布；
// 录制节点标记 in_library:false（数据存 project.nodes 供引用，但不显示在节点库）
async function buildRecordedFlow(data) {
  const actions = (data && data.actions) || [];
  if (!actions.length) { toast("没有录制到任何操作", true); return; }
  const flow = currentFlow();
  if (!flow) { toast("请先新建一个功能，再录制到该功能", true); return; }
  const nodes = [];
  const steps = [];
  let prevT = null;
  let clickNo = 0, keyNo = 0, scrollNo = 0;
  actions.forEach(a => {
    if (prevT !== null) {
      const gap = Math.max(0, a.t - prevT);
      if (gap >= 200) {
        steps.push({ id: uid("step"), kind: "wait", wait_min: gap, wait_max: gap });
      }
    }
    prevT = a.t;
    if (a.kind === "click") {
      clickNo++;
      const imgData = a.image_b64 ? "data:image/png;base64," + a.image_b64 : "";
      const modLabel = (a.mods && a.mods.length)
        ? " " + a.mods.map(m => ({16:"Shift",17:"Ctrl",18:"Alt"}[m] || "")).filter(Boolean).join("+") + "+点击"
        : "";
      const node = {
        id: uid("node"), name: "录制点击 " + clickNo + modLabel, type: a.type || "left_click",
        cx: a.cx, cy: a.cy, ref_width: data.ref_w || 1920, ref_height: data.ref_h || 1080,
        image: a.image_name || "", image_data: imgData,
        delay_min: 300, delay_max: 800,
        jitter_radius: 10, repeat_count: 0, repeat_interval: 500, repeat_jitter: 150,
        hold_min: 40, hold_max: 120, vk: 0, key_name: "",
        mods: a.mods || [],
        in_library: false,   // 录制节点只进流程，不进节点库
        bezier: { enabled: true, curvature: 1, steps_min: 18, steps_max: 35,
                  overshoot_chance: 0.15, overshoot_amount: 0.06 },
      };
      if (imgData) state.newImages[node.id] = imgData;
      nodes.push(node);
      steps.push({ id: uid("step"), kind: "node", node_id: node.id });
    } else if (a.kind === "scroll") {
      scrollNo++;
      const node = {
        id: uid("node"), name: (a.type === "scroll_up" ? "录制滚轮上滚 " : "录制滚轮下滚 ") + scrollNo,
        type: a.type,
        cx: a.cx, cy: a.cy, ref_width: data.ref_w || 1920, ref_height: data.ref_h || 1080,
        image: "", image_data: "",
        delay_min: 200, delay_max: 500,
        jitter_radius: 0, repeat_count: 0,
        hold_min: 40, hold_max: 100, vk: 0, key_name: "",
        in_library: false,   // 录制节点只进流程，不进节点库
        bezier: { enabled: true, curvature: 1, steps_min: 18, steps_max: 35,
                  overshoot_chance: 0.15, overshoot_amount: 0.06 },
      };
      nodes.push(node);
      steps.push({ id: uid("step"), kind: "node", node_id: node.id });
    } else if (a.kind === "key") {
      keyNo++;
      const node = {
        id: uid("node"), name: "录制按键 " + (a.key_name || keyNo), type: "key_press",
        cx: 0, cy: 0, ref_width: 1920, ref_height: 1080, image: "", image_data: "",
        delay_min: 200, delay_max: 500,
        jitter_radius: 0, repeat_count: 0,
        hold_min: 40, hold_max: 100, vk: a.vk, key_name: a.key_name || "",
        mods: a.mods || [],
        in_library: false,   // 录制节点只进流程，不进节点库
        bezier: { enabled: false, curvature: 1, steps_min: 18, steps_max: 35,
                  overshoot_chance: 0.15, overshoot_amount: 0.06 },
      };
      nodes.push(node);
      steps.push({ id: uid("step"), kind: "node", node_id: node.id });
    }
  });
  if (!steps.length) { toast("没有录制到有效操作", true); return; }

  pushUndo();
  state.project.nodes.push(...nodes);   // 节点数据入库供引用（in_library:false 不显示在节点库）
  flow.steps = steps;                   // 步骤写入当前功能流程画布
  if (data.window_title && !state.project.window_title) {
    state.project.window_title = data.window_title;
    log("已自动绑定窗口：" + data.window_title, "l-accent");
  }
  state.selectedStepId = null;
  renderProjectMenu(); renderFlows(); renderLibrary(); renderCanvas(); renderProps();
  if (await saveNow()) setSavedBaseline();   // 录制结束自动保存
  toast("已录制到功能「" + flow.name + "」：" + steps.length + " 步");
  log("● 录制完成：" + nodes.length + " 个动作已写入功能「" + flow.name + "」流程（不进节点库）", "l-ok");
}

// ---------- 批量运行（勾选功能） ----------
async function runBatch(mode) {
  if (!state.project) { toast("请先选择项目", true); return; }
  const ids = state.checkedFlows.slice();
  if (!ids.length) { toast("请先勾选要运行的功能", true); return; }
  if (!(await saveNow())) { toast("保存失败，请重试", true); return; }
  setSavedBaseline();
  const res = await api().run_batch(ids, mode);
  if (!res || !res.ok) { toast((res && res.error) || "启动失败", true); return; }
  state.runId = res.run_id;
  state.batchRunning = true;
  state.batchFlowId = null;
  resetPauseState();
  setRunningUI(true);
  toast(mode === "sequence" ? "顺序批量运行中" : "随机批量运行中");
}

function finishBatch() {
  state.batchRunning = false;
  state.batchFlowId = null;
  state.running = false;
  state.runFlowId = null;
  resetPauseState();
  clearInterval(state.runTimer);
  setRunningUI(false);
  setRailStatus("idle", "就绪");
  $("#status-step").textContent = "";
  $("#status-time").textContent = "";
  renderFlows(); renderCanvas();
}

// ---------- 循环运行（勾选功能，按轮数/时间） ----------
function openLoopModal() {
  applyLoopStopSeg(state.loopStopMode);
  applyLoopOrderSeg(state.loopOrder);
  document.querySelectorAll("#loop-stop-seg .seg-btn").forEach(b => {
    b.onclick = () => applyLoopStopSeg(b.dataset.lstop);
  });
  document.querySelectorAll("#loop-order-seg .seg-btn").forEach(b => {
    b.onclick = () => applyLoopOrderSeg(b.dataset.lorder);
  });
  $("#loop-modal").hidden = false;
}

function closeLoopModal() {
  $("#loop-modal").hidden = true;
}

function applyLoopStopSeg(mode) {
  state.loopStopMode = mode;
  document.querySelectorAll("#loop-stop-seg .seg-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.lstop === mode);
  });
  $("#loop-rounds-row").hidden = (mode !== "rounds");
  $("#loop-time-row").hidden = (mode !== "time");
}

function applyLoopOrderSeg(mode) {
  state.loopOrder = mode;
  document.querySelectorAll("#loop-order-seg .seg-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.lorder === mode);
  });
}

async function startLoopRun() {
  if (!state.project) { toast("请先选择项目", true); return; }
  const ids = state.checkedFlows.slice();
  if (!ids.length) { toast("请先勾选要循环运行的功能", true); return; }
  let rounds = 0, seconds = 0;
  if (state.loopStopMode === "rounds") {
    rounds = Math.floor(+$("#lp-rounds").value || 0);
    if (rounds < 1) { toast("循环轮数至少 1 轮", true); return; }
  } else {
    const h = +$("#lp-h").value || 0;
    const m = +$("#lp-m").value || 0;
    const s = +$("#lp-s").value || 0;
    seconds = h * 3600 + m * 60 + s;
    if (seconds < 1) { toast("持续时间至少 1 秒", true); return; }
  }
  if (!(await saveNow())) { toast("保存失败，请重试", true); return; }
  setSavedBaseline();
  const res = await api().start_loop_run(
    ids, state.loopStopMode, rounds, seconds, state.loopOrder);
  if (!res || !res.ok) { toast((res && res.error) || "启动失败", true); return; }
  closeLoopModal();
  state.runId = res.run_id;
  state.loopRunning = true;
  state.loopRound = 0;
  state.loopTotalRounds = rounds;
  state.loopFlowId = null;
  resetPauseState();
  setRunningUI(true);
  toast("循环运行中，停止按钮或 F9 结束");
}

function finishLoop() {
  state.loopRunning = false;
  state.loopRound = 0;
  state.loopTotalRounds = 0;
  state.loopFlowId = null;
  state.running = false;
  state.runFlowId = null;
  resetPauseState();
  clearInterval(state.runTimer);
  setRunningUI(false);
  setRailStatus("idle", "就绪");
  $("#status-step").textContent = "";
  $("#status-time").textContent = "";
  renderFlows(); renderCanvas();
}

// ---------- 摸鱼模式（全屏半透明遮罩） ----------
async function startStealth() {
  try {
    const res = await api().stealth_start();
    if (!res || !res.ok) { toast((res && res.error) || "开启失败", true); return; }
    if (res.already) return;
    // 操作提示已常驻在摸鱼遮罩左下角，不再弹中心 toast
  } catch (e) {
    toast("开启失败：" + ((e && e.message) || e), true);
  }
}

// ---------- 间隔运行 ----------
function openIntervalModal() {
  const f = currentFlow();
  if (!f) { toast("请先选择功能", true); return; }
  // 按功能记忆：有记忆用该功能的记忆；从未设置过则 10:00 / 随机 0 / 单次结束计时 / ∞ 轮
  const iv = state.intervalByFlow[f.id] || { mode: "end", seconds: 600, jitter: 0, rounds: 0 };
  const sec = iv.seconds || 600;
  $("#iv-h").value = Math.floor(sec / 3600);
  $("#iv-m").value = Math.floor((sec % 3600) / 60);
  $("#iv-s").value = sec % 60;
  $("#iv-js").value = iv.jitter || 0;
  applyIntervalSeg(iv.mode || "end");
  applyIntervalRounds(iv.rounds || 0);
  document.querySelectorAll("#interval-mode-seg .seg-btn").forEach(b => {
    b.onclick = () => applyIntervalSeg(b.dataset.imode);
  });
  bindIntervalRoundsStepper();
  $("#interval-modal").hidden = false;
}

// 循环次数：单值序列 ∞ → 1 → 2 …（0 = ∞；∞ 的下一档就是 1，永远没有 0）
function setIntervalRoundsValue(rounds) {
  rounds = Math.floor(+rounds || 0);
  if (rounds < 0) rounds = 0;
  if (rounds > 999999) rounds = 999999;
  const inp = $("#iv-rounds");
  if (inp) inp.value = rounds > 0 ? String(rounds) : "∞";
  return rounds;
}
function applyIntervalRounds(rounds) { setIntervalRoundsValue(rounds); }

function currentIntervalRounds() {
  const inp = $("#iv-rounds");
  if (!inp) return 0;
  const raw = String(inp.value || "").trim();
  if (raw === "" || raw === "∞") return 0;
  const n = Math.floor(Number(raw));
  if (!isFinite(n) || n < 1) return 0;   // 0 / 负数 / 非数字 → ∞
  return Math.min(999999, n);
}

// 把 ± 按钮/输入框绑定到这个单值控件（用 onclick/onchange 赋值，重复调用不会叠加）
function bindIntervalRoundsStepper() {
  const wrap = $("#iv-rounds-wrap");
  const inp = $("#iv-rounds");
  if (!wrap || !inp) return;
  const nudge = (dir) => {
    let v = currentIntervalRounds();                 // 0 = ∞
    if (dir > 0) v = (v === 0 ? 1 : v + 1);          // ∞ → 1 → 2 …
    else v = (v === 0 ? 0 : (v === 1 ? 0 : v - 1));  // 1 → ∞；2 → 1；∞ 保持
    if (v > 999999) v = 999999;
    inp.value = v > 0 ? String(v) : "∞";
  };
  const up = wrap.querySelector(".num-up");
  const dn = wrap.querySelector(".num-dn");
  if (up) up.onclick = (e) => { e.preventDefault(); nudge(1); };
  if (dn) dn.onclick = (e) => { e.preventDefault(); nudge(-1); };
  const normalize = () => {
    const v = currentIntervalRounds();
    inp.value = v > 0 ? String(v) : "∞";
  };
  inp.onchange = normalize;
  inp.onblur = normalize;
}

function closeIntervalModal() {
  $("#interval-modal").hidden = true;
}

function applyIntervalSeg(mode) {
  state.intervalMode = mode;
  document.querySelectorAll("#interval-mode-seg .seg-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.imode === mode);
  });
}

async function startIntervalRun() {
  const f = currentFlow();
  if (!f) { toast("请先选择功能", true); return; }
  const h = +$("#iv-h").value || 0;
  const m = +$("#iv-m").value || 0;
  const s = +$("#iv-s").value || 0;
  const sec = h * 3600 + m * 60 + s;
  if (sec < 1) { toast("间隔时间至少 1 秒", true); return; }
  const jit = Math.max(0, Math.floor(+$("#iv-js").value || 0));
  const rounds = currentIntervalRounds();   // 0 = ∞
  state.intervalSeconds = sec;
  state.intervalJitter = jit;
  // 按功能记忆：只记到当前功能（项目 ui_state.json），不影响其它功能
  state.intervalByFlow[f.id] = { mode: state.intervalMode, seconds: sec,
                                 jitter: jit, rounds: rounds };
  try {
    await api().save_flow_interval(state.currentFolder, f.id,
                                   state.intervalMode, sec, jit, rounds);
  } catch (e) { /* 记忆保存失败不阻塞运行 */ }
  closeIntervalModal();
  if (!(await saveNow())) { toast("保存失败，请重试", true); return; }
  setSavedBaseline();
  const res = await api().start_interval_run(f.id, state.intervalMode, sec, jit, rounds);
  if (!res || !res.ok) { toast((res && res.error) || "启动失败", true); return; }
  state.runId = res.run_id;
  state.intervalRunning = true;
  state.intervalRound = 0;
  state.intervalTotal = rounds || 0;
  state.intervalPhase = "";
  resetPauseState();
  setRunningUI(false);
  toast("已开始间隔运行，停止按钮或 F9 结束");
}

function finishInterval() {
  state.intervalRunning = false;
  state.intervalPhase = "";
  state.intervalTotal = 0;
  state.running = false;
  resetPauseState();
  clearInterval(state.intervalTimer);
  clearInterval(state.runTimer);
  setRunningUI(false);
  setRailStatus("idle", "就绪");
  $("#status-step").textContent = "";
  $("#status-time").textContent = "";
  renderCanvas();
}

function tickIntervalWait() {
  const roundTxt = `第 ${state.intervalRound}` +
                   (state.intervalTotal ? `/${state.intervalTotal}` : "") + " 轮完成";
  if (state.paused) {
    // 暂停时保留“冻结的剩余时间”（用暂停瞬间的 pauseStart 计算，不随真实时间走）
    const remain = Math.max(0, Math.round(
      (state.intervalWaitEnd - (state.pauseStart || Date.now())) / 1000));
    const hh = String(Math.floor(remain / 3600)).padStart(2, "0");
    const mm = String(Math.floor((remain % 3600) / 60)).padStart(2, "0");
    const ss = String(remain % 60).padStart(2, "0");
    setRailStatus("running", "已暂停");
    $("#status-time").textContent =
      `${roundTxt} · 剩余 ${hh}:${mm}:${ss}（已暂停 · F9 继续 · F10 停止）`;
    return;
  }
  const remain = Math.max(0, Math.round((state.intervalWaitEnd - Date.now()) / 1000));
  const hh = String(Math.floor(remain / 3600)).padStart(2, "0");
  const mm = String(Math.floor((remain % 3600) / 60)).padStart(2, "0");
  const ss = String(remain % 60).padStart(2, "0");
  setRailStatus("running", "等待");
  $("#status-time").textContent = `${roundTxt} · ${hh}:${mm}:${ss} 后再次运行`;
}

// ---------- 主题 / 设置 ----------
async function loadSettings() {
  try {
    const s = await api().get_settings();
    state.themeMode = (s && s.theme) || "auto";
    state.uiScale = (s && s.ui_scale) || "auto";
    state.intervalMode = (s && s.interval_mode) || "end";
    state.intervalSeconds = (s && s.interval_seconds) || 600;
    state.intervalJitter = (s && s.interval_jitter) || 0;
    state.minToTray = (s && typeof s.minimize_to_tray !== "undefined")
      ? !!s.minimize_to_tray : true;
    state.allowCli = !!s && !!s.allow_cli_control;
    // 上次打开的项目（启动时优先加载它；不存在则退回列表第一个）
    state.lastProject = (s && s.last_project) || "";
  } catch (e) {
    state.themeMode = "auto";
    state.uiScale = "auto";
    state.intervalMode = "end";
    state.intervalSeconds = 600;
    state.intervalJitter = 0;
    state.minToTray = true;
    state.allowCli = false;
    state.lastProject = "";
  }
  applyTheme(state.themeMode);
}

function applyTheme(mode) {
  // light/dark 直接套用；auto 交给 CSS 的 prefers-color-scheme 媒体查询，
  // 系统切换深浅色时会自动跟随，无需 JS 监听。
  document.documentElement.dataset.theme = mode;
  state.themeMode = mode;
  document.querySelectorAll("#theme-seg .seg-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.theme === mode);
  });
}

function openSettings() {
  applyTheme(state.themeMode);
  applyUiScale(state.uiScale);
  const cb = $("#min-to-tray");
  if (cb) cb.checked = state.minToTray !== false;
  const cliCb = $("#allow-cli-control");
  if (cliCb) cliCb.checked = !!state.allowCli;
  $("#settings-modal").hidden = false;
}

// ---------- 版本信息：软件版本 | 最新版本 ----------
// ★只在程序启动时查一次（init 里调用）。读不到就显示「未知」，不弹窗、不报错。
//   要下载新版本的用户自己去 GitHub 仓库的 Releases 页面找。
async function loadVersion() {
  const curEl = $("#ver-current");
  const latEl = $("#ver-latest");
  let r = null;
  try {
    r = await api().get_version_info();
  } catch (e) {
    r = null;
  }
  if (curEl && r && r.current) curEl.textContent = r.current;
  if (latEl) latEl.textContent = (r && r.latest) ? r.latest : "未知";
}

function closeSettings() {
  $("#settings-modal").hidden = true;
}

async function chooseTheme(mode) {
  applyTheme(mode);   // 立即生效
  try {
    const r = await api().save_setting("theme", mode);
    if (r && r.ok) {
      toast(mode === "light" ? "已切换为浅色模式"
           : mode === "dark" ? "已切换为深色模式"
           : "已设为跟随系统");
    } else {
      toast((r && r.error) || "设置保存失败", true);
    }
  } catch (e) {
    toast("设置保存失败", true);
  }
}

// ---------- 界面比例（固定画布 + 整体缩放，与主题同款分段按钮） ----------
function applyUiScale(mode) {
  // 只负责分段控件（#uiscale-seg）的选中态；窗口物理尺寸与 WebView2 整体缩放
  // 由 Python 端应用（切档即时生效，无需重启），改完回报实际档位与尺寸。
  state.uiScale = mode || "auto";
  document.querySelectorAll("#uiscale-seg .seg-btn").forEach(b => {
    b.classList.toggle("active", b.dataset.uiscale === state.uiScale);
  });
}

async function chooseUiScale(mode) {
  if (state.uiScale === mode) return;   // 已是当前档位：不做无谓的窗口变更
  applyUiScale(mode);                   // 立即点亮按钮
  try {
    const r = await api().save_setting("ui_scale", mode);
    if (r && r.ok) {
      const u = (r && r.ui_scale) || {};
      applyUiScale(u.mode || mode);     // 高亮跟【设置值】走（选「自动」就亮「自动」）
      // 静默切换：不再弹底部提示（当前档位看分段控件高亮即可）
    } else {
      toast((r && r.error) || "设置保存失败", true);
    }
  } catch (e) {
    toast("设置保存失败", true);
  }
}

// ---------- 命令绑定 ----------

// 让顶部项目选择框右边缘对齐下方功能面板右边缘（运行时测量，适配字体/DPI）
function alignProjectSelect() {
  const panel = $(".panel-flows");
  const group = $("#project-select").parentElement;
  const label = group.querySelector(".cmd-label");
  const sel = $("#project-select");
  if (!panel || !label || !sel) return;
  const targetRight = panel.getBoundingClientRect().right;
  const groupLeft = group.getBoundingClientRect().left;
  const gap = parseFloat(getComputedStyle(group).columnGap) || 0;
  const w = Math.max(170, Math.round(targetRight - groupLeft - label.offsetWidth - gap));
  sel.style.width = w + "px";
}

function bindCommands() {
  const projSelect = $("#project-select");
  projSelect.onclick = (e) => {
    // 点的是下拉菜单项时不切换开合（菜单项自己负责收起并加载）
    if (e.target.closest(".select-menu")) return;
    e.stopPropagation();
    projSelect.classList.toggle("open");
  };
  document.addEventListener("click", () => projSelect.classList.remove("open"));

  $("#btn-manage-projects").onclick = openProjectsModal;
  $("#btn-add-project").onclick = createProject;
  $("#btn-projects-close").onclick = closeProjectsModal;
  $("#pm-done").onclick = closeProjectsModal;
  $("#pm-add").onclick = pmAdd;
  $("#pm-import").onclick = pmImport;
  $("#pm-export").onclick = pmExportSelected;
  $("#pm-merge").onclick = pmMerge;
  $("#projects-modal").onclick = (e) => {
    if (e.target === $("#projects-modal")) closeProjectsModal();
  };
  $("#btn-add-flow").onclick = addFlow;
  $("#btn-add-wait").onclick = addWait;
  $("#btn-lib-add").onclick = addEmptyNode;
  $("#btn-pick").onclick = pickUpdateNode;
  $("#btn-preview-pos").onclick = previewCurrentNode;
  $("#btn-run").onclick = () => { const f = currentFlow(); if (f) runFlow(f.id); };
  $("#btn-stop").onclick = stopRun;
  $("#btn-pause").onclick = togglePause;
  $("#btn-record").onclick = toggleRecord;
  $("#btn-save-flow").onclick = manualSave;
  $("#rail-batch-seq").onclick = () => runBatch("sequence");
  $("#rail-batch-rand").onclick = () => runBatch("random");
  $("#rail-batch-loop").onclick = openLoopModal;
  $("#btn-stealth").onclick = startStealth;
  $("#btn-interval").onclick = openIntervalModal;
  $("#btn-interval-close").onclick = closeIntervalModal;
  $("#btn-interval-start").onclick = startIntervalRun;
  $("#btn-clear-log").onclick = () => { $("#log").innerHTML = ""; };
  $("#btn-copy-log").onclick = copyLog;

  bindCanvasDnd();   // 画布拖拽排序/节点拖入（事件委托，#canvas 不被重建，只绑一次）
  bindLibraryDnd();  // 流程步骤拖到节点库 → 复制为节点库节点
  bindLibraryReorderDnd(); // 节点库内部拖拽排序
  bindFlowListDnd(); // 功能列表拖拽排序
  // 属性编辑前快照：仅流程域编辑（等待块 / 已解锁独立节点）压栈；编辑节点库源节点不压栈
  $("#props").addEventListener("focusin", () => {
    if (state.selectedLibNodeId) return;   // 正在编辑节点库源节点 → 不进流程撤销
    pushUndo();
  });

  // 设置 / 主题
  $("#rail-settings").onclick = openSettings;
  $("#btn-settings-close").onclick = closeSettings;
  $("#settings-modal").onclick = (e) => {
    if (e.target === $("#settings-modal")) closeSettings();
  };
  $("#interval-modal").onclick = (e) => {
    if (e.target === $("#interval-modal")) closeIntervalModal();
  };
  $("#btn-loop-close").onclick = closeLoopModal;
  $("#btn-loop-start").onclick = startLoopRun;
  $("#loop-modal").onclick = (e) => {
    if (e.target === $("#loop-modal")) closeLoopModal();
  };
  document.querySelectorAll("#theme-seg .seg-btn").forEach(b => {
    b.onclick = () => chooseTheme(b.dataset.theme);
  });
  document.querySelectorAll("#uiscale-seg .seg-btn").forEach(b => {
    b.onclick = () => chooseUiScale(b.dataset.uiscale);
  });
  const trayCb = $("#min-to-tray");
  if (trayCb) trayCb.onchange = async () => {
    state.minToTray = trayCb.checked;
    const r = await api().save_setting("minimize_to_tray", trayCb.checked);
    if (r && r.ok) toast(trayCb.checked ? "关闭时将缩小到托盘"
                                        : "关闭时将直接退出程序");
    else toast("设置保存失败", true);
  };
  const cliCb = $("#allow-cli-control");
  if (cliCb) cliCb.onchange = async () => {
    state.allowCli = cliCb.checked;
    const r = await api().save_setting("allow_cli_control", cliCb.checked);
    if (r && r.ok) toast(cliCb.checked ? "已开启外部控制（仅本机 127.0.0.1）；AutoTriggerCLI.exe 可连接"
                                       : "已关闭外部控制");
    else {
      toast((r && r.error) || "设置保存失败", true);
      cliCb.checked = !cliCb.checked;
      state.allowCli = cliCb.checked;
    }
  };
  document.addEventListener("keydown", (e) => {
    const t = e.target;
    const inField = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA");
    if ((e.ctrlKey || e.metaKey) && (e.key === "z" || e.key === "Z")) {
      if (inField) return; // 输入框内用原生撤销
      e.preventDefault();
      undo();
      return;
    }
    // Ctrl+C / Ctrl+V：仅节点库（支持跨项目），默认粘贴到当前项目节点库；
    // 焦点在输入框/行内改名时保留原生行为
    if ((e.ctrlKey || e.metaKey) && (e.key === "c" || e.key === "C"
        || e.key === "v" || e.key === "V")) {
      if (inField) return;
      e.preventDefault();
      if (e.key === "c" || e.key === "C") {
        const n = findNode(state.selectedLibNodeId);
        if (n) copyNodeToClipboard(n);
        else toast("请先在节点库选中节点", true);
      } else if (clipboard) {
        pasteNodeFromClipboard();
      } else {
        toast("剪贴板为空", true);
      }
      return;
    }
    if (e.key !== "Escape") return;
    if (!$("#projects-modal").hidden) closeProjectsModal();
    else if (!$("#settings-modal").hidden) closeSettings();
    else if (!$("#interval-modal").hidden) closeIntervalModal();
    else if (!$("#loop-modal").hidden) closeLoopModal();
  });

  // 数字输入框：首屏 + 之后任何动态插入的（属性面板重绘 / 各弹窗）都套上自建步进条
  decorateNumberInputs(document);
  new MutationObserver(() => decorateNumberInputs(document))
    .observe(document.body, { childList: true, subtree: true });
}

// ---------- 节点库 ----------
function renderLibrary() {
  const lib = $("#node-lib");
  lib.innerHTML = "";
  if (!state.project) {
    lib.innerHTML = `<div class="lib-empty">请先选择或新建项目</div>`;
    syncLibButtons();
    return;
  }
  const libNodes = state.project.nodes.filter(n => n.in_library !== false);
  if (!libNodes.length) {
    lib.innerHTML = `<div class="lib-empty">添加或拖入节点</div>`;
    syncLibButtons();
    return;
  }
  libNodes.forEach(n => {
    const el = document.createElement("div");
    el.className = "lib-node" + (n.id === state.selectedLibNodeId ? " selected" : "");
    el.dataset.nodeId = n.id;
    el.draggable = true;
    const libSrc = nodeImg(n);
    const thumb = n.empty
      ? `<span class="ln-icon">${icon("crosshair")}</span>`
      : (n.type === "key_press"
          ? `<span class="ln-icon">${icon("keyboard")}</span>`
          : (libSrc ? `<img src="${libSrc}" draggable="false">`
                    : `<span class="ln-icon">${icon("mouse")}</span>`));
    const dispName = n.empty ? "空节点（待拾取）" : (n.name || "未命名");
    const typeTxt = n.empty ? "待拾取"
      : (n.type === "key_press"
          ? (NODE_LABELS[n.type] || "键盘按键") + " · " + comboName(n)
          : (NODE_LABELS[n.type] || n.type));
    el.innerHTML = `${thumb}
      <div class="ln-info">
        <div class="ln-name">${escapeHtml(dispName)}</div>
        <div class="ln-type">${escapeHtml(typeTxt)}</div>
      </div>
      ${n.empty ? "" : `<button class="ln-rename">${icon("edit")}</button>
      <button class="ln-copy">${icon("copy")}</button>`}
      <button class="ln-del">${icon("x")}</button>`;
    el.addEventListener("click", () => setLibSelection(n.id));
    const lnCopyBtn = el.querySelector(".ln-copy");
    if (lnCopyBtn) lnCopyBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      copyNodeToClipboard(n);
      pasteNodeFromClipboard();
    });
    const lnRenameBtn = el.querySelector(".ln-rename");
    if (lnRenameBtn) lnRenameBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      const nameEl = el.querySelector(".ln-name");
      startInlineRename(nameEl, n.name, (val) => {
        n.name = val;   // 节点库改名不进流程撤销
        persistNodeEdit(n);
        renderLibrary(); renderCanvasQuiet();
      });
    });
    el.querySelector(".ln-del").addEventListener("click", (e) => {
      e.stopPropagation();
      deleteLibNode(n);
    });
    // 双击截图缩略图 → 重新截图（单击仍冒泡到整行 → 选中节点并显示属性）
    const libThumb = el.querySelector("img");
    if (libThumb && nodeCanCapture(n)) {
      libThumb.classList.add("capturable");
      libThumb.dataset.tip = "双击重新截图\nDouble-click to Re-capture";
      libThumb.addEventListener("dblclick", (e) => {
        e.stopPropagation();
        openCapture(n);
      });
    }
    el.addEventListener("dragstart", (e) => {
      // text/lib-reorder：库内排序；text/node-id：拖到画布添加（两者并存）
      e.dataTransfer.setData("text/lib-reorder", n.id);
      e.dataTransfer.setData("text/node-id", n.id);
      e.dataTransfer.effectAllowed = "copyMove";
      el.classList.add("dragging");
    });
    el.addEventListener("dragend", () => el.classList.remove("dragging"));
    lib.appendChild(el);
  });
  syncLibButtons();
}
