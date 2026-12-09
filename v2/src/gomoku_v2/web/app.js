// 人机对弈前端：画木纹棋盘、点交叉点落子、倒计时。
// 关键点：请求发出后立刻把"自己这一子"画出来（乐观显示），
// 不把服务器的错误对象当成棋盘数据。

const SIZE = 15;
const CELL = 33;
const MARGIN = 30;
const RADIUS = CELL * 0.42;
const STARS = [[3, 3], [3, 11], [11, 3], [11, 11], [7, 7]];
const PARAMS = new URLSearchParams(location.search);
const LIMIT = Number(PARAMS.get("limit")) || 30;

const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("status");
const timerEl = document.getElementById("timer");
const whoEl = document.getElementById("who");

canvas.width = MARGIN * 2 + CELL * (SIZE - 1);
canvas.height = canvas.width;

let state = null;
let remain = LIMIT;
let tick = null;
let busy = false;              // 一次只能有一个请求在路上
let pending = null;            // { row, col, color }：还没被服务端确认的那一子
let gameId = PARAMS.get("id") || "demo";

const pos = (i) => MARGIN + i * CELL;

// ---------- 木纹底 ----------
function drawWood() {
  const g = ctx.createLinearGradient(0, 0, canvas.width, canvas.height);
  g.addColorStop(0, "#f1d6a8");
  g.addColorStop(0.45, "#e8c38a");
  g.addColorStop(1, "#dcb377");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.strokeStyle = "rgba(150, 105, 60, 0.10)";
  ctx.lineWidth = 1;
  for (let y = 6; y < canvas.height; y += 9) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.bezierCurveTo(canvas.width * 0.3, y - 3, canvas.width * 0.6, y + 3, canvas.width, y);
    ctx.stroke();
  }
}

// ---------- 网格与星位 ----------
function drawGrid() {
  ctx.strokeStyle = "#6b4a2f";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let i = 0; i < SIZE; i++) {
    ctx.moveTo(pos(0), pos(i)); ctx.lineTo(pos(SIZE - 1), pos(i));
    ctx.moveTo(pos(i), pos(0)); ctx.lineTo(pos(i), pos(SIZE - 1));
  }
  ctx.stroke();

  ctx.fillStyle = "#6b4a2f";
  for (const [row, col] of STARS) {
    ctx.beginPath();
    ctx.arc(pos(col), pos(row), 3.5, 0, Math.PI * 2);
    ctx.fill();
  }
}

// ---------- 棋子（带高光） ----------
function drawStone(row, col, value) {
  const cx = pos(col), cy = pos(row);
  ctx.save();
  ctx.shadowColor = "rgba(60, 40, 20, 0.35)";
  ctx.shadowBlur = 5;
  ctx.shadowOffsetY = 2;

  const g = ctx.createRadialGradient(cx - RADIUS * 0.35, cy - RADIUS * 0.35, RADIUS * 0.2,
                                     cx, cy, RADIUS);
  if (value === 1) {
    g.addColorStop(0, "#5a564d");
    g.addColorStop(1, "#1c1a16");
  } else {
    g.addColorStop(0, "#ffffff");
    g.addColorStop(1, "#e9e2d4");
  }
  ctx.beginPath();
  ctx.arc(cx, cy, RADIUS, 0, Math.PI * 2);
  ctx.fillStyle = g;
  ctx.fill();
  ctx.restore();

  ctx.strokeStyle = value === 1 ? "#1c1a16" : "#a89d8c";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, RADIUS, 0, Math.PI * 2);
  ctx.stroke();
}

// ---------- 最后一手：红圈 + 四角 ----------
function drawLastMove() {
  if (!state || !state.last_move) return;
  const [row, col] = state.last_move;
  const cx = pos(col), cy = pos(row), r = RADIUS + 8;

  ctx.strokeStyle = "#c0392b";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.stroke();

  for (const [dx, dy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    ctx.beginPath();
    ctx.moveTo(cx + dx * r, cy + dy * (r - 6));
    ctx.lineTo(cx + dx * r, cy + dy * r);
    ctx.lineTo(cx + dx * (r - 6), cy + dy * r);
    ctx.stroke();
  }
}

// ---------- 还没被确认的那一子 ----------
function drawPending() {
  if (!pending) return;
  drawStone(pending.row, pending.col, pending.color);
  const cx = pos(pending.col), cy = pos(pending.row);
  ctx.strokeStyle = "rgba(192, 138, 46, 0.85)";
  ctx.lineWidth = 2;
  ctx.setLineDash([4, 4]);
  ctx.beginPath();
  ctx.arc(cx, cy, RADIUS + 5, 0, Math.PI * 2);
  ctx.stroke();
  ctx.setLineDash([]);
}

function boardReady() {
  return state && Array.isArray(state.board);
}

function draw() {
  drawWood();
  drawGrid();
  if (!boardReady()) { drawPending(); return; }
  for (let row = 0; row < SIZE; row++) {
    for (let col = 0; col < SIZE; col++) {
      if (state.board[row][col]) drawStone(row, col, state.board[row][col]);
    }
  }
  drawLastMove();
  drawPending();
}

// ---------- 文案 ----------
function resultText() {
  if (!boardReady()) return "";
  if (state.status === "draw") return "和棋";
  const winner = state.status === "black_win" ? 1 : 2;
  const side = winner === 1 ? "黑棋" : "白棋";
  return winner === state.human_color ? `${side}赢（你赢了）` : `${side}赢（电脑赢了）`;
}

function render() {
  draw();
  if (!boardReady()) {
    whoEl.textContent = "还没开局";
    stopTimer();
    paintTimer();
    return;
  }
  const myTurn = state.turn === state.human_color && state.status === "playing" && !busy;

  if (state.timed_out) statusEl.textContent = "你超时了，电脑赢了";
  else if (state.status !== "playing") statusEl.textContent = resultText();
  else if (busy) statusEl.textContent = "电脑思考中…";
  else if (myTurn) statusEl.textContent = "轮到你落子";
  else statusEl.textContent = "电脑思考中…";

  whoEl.textContent = state.human_color === 1 ? "你执黑" : "你执白";
  if (myTurn) startTimer(); else stopTimer();
}

// ---------- 计时 ----------
function stopTimer() {
  if (tick) { clearInterval(tick); tick = null; }
}

function startTimer() {
  stopTimer();
  remain = LIMIT;
  paintTimer();
  tick = setInterval(() => {
    remain -= 1;
    paintTimer();
    if (remain <= 0) {
      stopTimer();
      syncWithServer();
    }
  }, 1000);
}

function paintTimer() {
  if (!boardReady()) { timerEl.textContent = "—"; timerEl.classList.remove("danger"); return; }
  timerEl.textContent = Math.max(remain, 0);
  timerEl.classList.toggle("danger", remain <= 10);
}

// ---------- 网络 ----------
function syncRemain() {
  remain = boardReady() && state.remain != null ? Math.ceil(state.remain) : LIMIT;
  paintTimer();
}

// 带超时的 fetch：请求卡住时 abort，让界面能恢复，而不是永远"电脑思考中"
async function fetchJson(url, options, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, Object.assign({ signal: controller.signal }, options || {}));
    let data = {};
    try { data = await res.json(); } catch (err) { data = {}; }
    return { ok: res.ok, status: res.status, data };
  } finally {
    clearTimeout(timer);
  }
}

async function readJson(res) {
  try { return await res.json(); } catch (err) { return {}; }
}

function showError(text) {
  statusEl.textContent = text;
}

async function loadGame(color) {
  busy = true;
  pending = null;
  showError("开局中…");
  try {
    const res = await fetchJson(`/games/${gameId}?color=${color}&limit=${LIMIT}`, {}, 15000);
    if (!res.ok) {
      showError(`开局失败：${res.data.error || res.status}`);
      return;
    }
    state = res.data;
    history.replaceState(null, "", `?id=${encodeURIComponent(gameId)}&color=${color}`);
    syncRemain();
    render();
  } catch (err) {
    showError("连不上后端，先运行 launch.cmd");
  } finally {
    busy = false;
  }
}

async function syncWithServer() {
  if (!boardReady()) return;
  try {
    const res = await fetchJson(`/games/${gameId}?color=${state.human_color}&limit=${LIMIT}`, {}, 15000);
    if (!res.ok) {
      if (res.status === 404) showError("对局不存在（服务可能重启过），请点新局");
      return;
    }
    state = res.data;
    syncRemain();
    render();
  } catch (err) {
    showError("连不上后端");
  }
}

async function play(row, col) {
  if (busy) return;
  busy = true;
  pending = { row, col, color: state.human_color };
  stopTimer();
  timerEl.textContent = "…";
  timerEl.classList.remove("danger");
  render();
  try {
    const res = await fetchJson(`/games/${gameId}/moves`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, col }),
    }, 25000);

    if (!res.ok) {
      pending = null;
      if (res.data.error === "no_such_game") showError("对局不存在（服务可能重启过），请点新局");
      else showError(`这一手没被接受：${res.data.error || res.status}`);
      draw();
      await syncWithServer();
      return;
    }

    state = res.data;
    pending = null;
    syncRemain();
    render();
  } catch (err) {
    pending = null;
    if (err && err.name === "AbortError") showError("等太久了，电脑没有回手——请重试或点新局");
    else showError("连不上后端");
    draw();
  } finally {
    busy = false;
    if (boardReady()) render();
  }
}

// ---------- 交互 ----------
canvas.addEventListener("click", (ev) => {
  if (!boardReady() || busy) return;
  if (state.status !== "playing" || state.timed_out) return;
  if (state.turn !== state.human_color) return;

  const rect = canvas.getBoundingClientRect();
  const x = (ev.clientX - rect.left) * (canvas.width / rect.width);
  const y = (ev.clientY - rect.top) * (canvas.height / rect.height);
  const col = Math.round((x - MARGIN) / CELL);
  const row = Math.round((y - MARGIN) / CELL);
  if (row < 0 || col < 0 || row >= SIZE || col >= SIZE) return;
  if (state.board[row][col] !== 0) return;
  play(row, col);
});

document.getElementById("newBlack").addEventListener("click", () => {
  gameId = "demo-" + Date.now();
  loadGame(1);
});

document.getElementById("newWhite").addEventListener("click", () => {
  gameId = "demo-" + Date.now();
  loadGame(2);
});

// 切回标签页时对一次表（后台标签的定时器会被浏览器降频）
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !busy && boardReady() && state.status === "playing" && !state.timed_out) {
    syncWithServer();
  }
});

paintTimer();
render();

// 刷新后如果 URL 里带着 id，就接着同一局（不再要求重选边）
if (PARAMS.get("id")) {
  loadGame(Number(PARAMS.get("color")) || 1);
}
