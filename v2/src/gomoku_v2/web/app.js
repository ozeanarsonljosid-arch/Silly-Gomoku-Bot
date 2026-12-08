// 人机对弈前端：画棋盘、点落子、显示倒计时。

const SIZE = 15;
const MARGIN = 20;
const CELL = (520 - MARGIN * 2) / (SIZE - 1);
const R = 13;
const LIMIT = 30;

const canvas = document.getElementById("board");
const ctx = canvas.getContext("2d");
const statusEl = document.getElementById("status");
const timerEl = document.getElementById("timer");
const whoEl = document.getElementById("who");

let state = null;
let remain = LIMIT;
let tick = null;
let gameId = new URLSearchParams(location.search).get("id") || "demo";

// ---------- 画 ----------
function draw() {
  ctx.clearRect(0, 0, 520, 520);
  ctx.strokeStyle = "#d8d0c2";
  ctx.lineWidth = 1;
  for (let i = 0; i < SIZE; i++) {
    const p = MARGIN + i * CELL;
    ctx.beginPath(); ctx.moveTo(MARGIN, p); ctx.lineTo(520 - MARGIN, p); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(p, MARGIN); ctx.lineTo(p, 520 - MARGIN); ctx.stroke();
  }
  if (!state) return;
  for (let r = 0; r < SIZE; r++) {
    for (let c = 0; c < SIZE; c++) {
      const v = state.board[r][c];
      if (!v) continue;
      ctx.beginPath();
      ctx.arc(MARGIN + c * CELL, MARGIN + r * CELL, R, 0, Math.PI * 2);
      ctx.fillStyle = v === 1 ? "#2b2b2b" : "#fff";
      ctx.fill();
      ctx.strokeStyle = v === 1 ? "#2b2b2b" : "#b9b0a1";
      ctx.stroke();
    }
  }
  if (state.last_move) {
    const [r, c] = state.last_move;
    ctx.beginPath();
    ctx.arc(MARGIN + c * CELL, MARGIN + r * CELL, R + 3, 0, Math.PI * 2);
    ctx.strokeStyle = "#c08a2e";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.lineWidth = 1;
  }
}

// ---------- 状态文案 ----------
const TEXT = {
  playing: "轮到你落子",
  black_win: "黑棋赢",
  white_win: "白棋赢",
  draw: "和棋",
};

function render() {
  draw();
  if (!state) return;
  const myTurn = state.turn === state.human_color && state.status === "playing";
  statusEl.textContent = TEXT[state.status] || state.status;
  if (state.status === "playing" && !myTurn) statusEl.textContent = "电脑思考中…";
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
    if (remain <= 0) stopTimer();
  }, 1000);
}

function paintTimer() {
  timerEl.textContent = Math.max(remain, 0);
  timerEl.classList.toggle("danger", remain <= 10);
}

// ---------- 网络 ----------
async function loadGame(color) {
  const res = await fetch(`/games/${gameId}?color=${color}`);
  state = await res.json();
  redrawAll();
}

async function play(row, col) {
  const res = await fetch(`/games/${gameId}/moves`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ row, col }),
  });
  state = await res.json();
  redrawAll();
}

function redrawAll() {
  stopTimer();
  render();
}

// ---------- 交互 ----------
canvas.addEventListener("click", (ev) => {
  if (!state || state.status !== "playing" || state.turn !== state.human_color) return;
  const rect = canvas.getBoundingClientRect();
  const x = ev.clientX - rect.left;
  const y = ev.clientY - rect.top;
  const col = Math.round((x - MARGIN) / CELL);
  const row = Math.round((y - MARGIN) / CELL);
  if (row < 0 || col < 0 || row >= SIZE || col >= SIZE) return;
  if (state.board[row][col] !== 0) return;
  play(row, col);
});

document.getElementById("newBlack").addEventListener("click", () => {
  gameId = "demo-" + Date.now();
  loadGame(1).catch((e) => { statusEl.textContent = "连接后端失败"; });
});

document.getElementById("newWhite").addEventListener("click", () => {
  gameId = "demo-" + Date.now();
  loadGame(2).catch((e) => { statusEl.textContent = "连接后端失败"; });
});

loadGame(1).catch(() => {
  statusEl.textContent = "连不上后端，先运行 launch.cmd";
});
