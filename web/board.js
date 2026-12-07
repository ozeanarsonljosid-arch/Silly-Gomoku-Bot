// 棋盘前端：只负责"画"和"把意图发给后端"。
// 规则、轮到谁、有没有赢——全部由后端决定，前端一个字都不判断。

const SIZE = 15;   // 15 条横线、15 条竖线
const CELL = 40;   // 相邻两条线之间 40 像素
const MARGIN = 30; // 最外面那条线到画布边缘的距离

// 星位（0 开始的行列）：四个小星 + 天元
const STAR_POINTS = [
  [3, 3], [3, 11], [11, 3], [11, 11], [7, 7],
];

const API = "http://127.0.0.1:8000";
const GAME_ID = "demo";

const canvas = document.getElementById("board");
const statusEl = document.getElementById("status");
const ctx = canvas.getContext("2d");

// 坐标换算交给 geom.js（纯函数，有自动测试）
const geo = makeGeometry({ size: SIZE, cell: CELL, margin: MARGIN });

canvas.width = MARGIN * 2 + CELL * (SIZE - 1);
canvas.height = canvas.width;

// 后端返回的 state 存在这里；画的时候照它画，前端不自己记棋局
let state = null;

// 错误码 → 人话（后端只给机器看的代号，翻译是前端的事）
const MESSAGES = {
  occupied: "这格已经有棋子了",
  out_of_range: "下到棋盘外面了",
  bad_request: "坐标不对",
  bad_json: "请求格式不对",
  not_found: "接口地址不对",
  game_over: "棋局已经结束",
};

function drawGrid() {
  ctx.fillStyle = "#e8c38a";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  ctx.strokeStyle = "#6b4a2f";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let i = 0; i < SIZE; i++) {
    ctx.moveTo(geo.linePos(0), geo.linePos(i));
    ctx.lineTo(geo.linePos(SIZE - 1), geo.linePos(i));
    ctx.moveTo(geo.linePos(i), geo.linePos(0));
    ctx.lineTo(geo.linePos(i), geo.linePos(SIZE - 1));
  }
  ctx.stroke();

  ctx.fillStyle = "#6b4a2f";
  for (const [row, col] of STAR_POINTS) {
    ctx.beginPath();
    ctx.arc(geo.linePos(col), geo.linePos(row), 3.5, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawStone(row, col, fill, stroke) {
  ctx.beginPath();
  ctx.arc(geo.linePos(col), geo.linePos(row), CELL * 0.42, 0, Math.PI * 2);
  ctx.fillStyle = fill;
  ctx.fill();
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1;
    ctx.stroke();
  }
}

function drawStones(board) {
  for (let row = 0; row < SIZE; row++) {
    for (let col = 0; col < SIZE; col++) {
      if (board[row][col] === 1) drawStone(row, col, "#26241f");
      else if (board[row][col] === 2) drawStone(row, col, "#faf8f4", "#8a8378");
    }
  }
}

function render() {
  drawGrid();
  if (state) drawStones(state.board);
}

const OFFLINE = "连不上后端：8000 那个窗口开了吗？";

// 后端给的 status → 给人看的话
const RESULTS = {
  black_win: "黑棋赢（你赢了）",
  white_win: "白棋赢（电脑赢了）",
  draw: "和棋",
};

// 页面一打开，先问后端"现在棋盘什么样"——所以刷新不会丢子
async function loadState() {
  const response = await fetch(`${API}/games/${GAME_ID}`);
  const data = await response.json();
  state = data.state;
  render();
}

async function aiMove() {
  statusEl.textContent = "电脑在想…";

  let response;
  try {
    response = await fetch(`${API}/games/${GAME_ID}/ai-move`, { method: "POST" });
  } catch (err) {
    statusEl.textContent = OFFLINE;
    return;
  }

  const data = await response.json();
  if (!response.ok) {
    statusEl.textContent = MESSAGES[data.error] || data.error;
    return;
  }

  state = data.state;
  render();
  if (state.status !== "playing") {
    statusEl.textContent = RESULTS[state.status];
    return;
  }
  const { row, col } = data.last_move;
  statusEl.textContent = `电脑下了 (${row}, ${col})，轮到你了`;
}

async function sendMove(row, col) {
  statusEl.textContent = "发送中…";

  let response;
  try {
    response = await fetch(`${API}/games/${GAME_ID}/moves`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, col }),
    });
  } catch (err) {
    statusEl.textContent = OFFLINE;
    return;
  }

  const data = await response.json();
  if (!response.ok) {
    statusEl.textContent = MESSAGES[data.error] || data.error;
    return;
  }

  state = data.state;
  render();
  if (state.status !== "playing") {
    statusEl.textContent = RESULTS[state.status];
    return;
  }
  await aiMove();
}

canvas.addEventListener("click", (event) => {
  const rect = canvas.getBoundingClientRect();
  // 画布可能被 CSS 缩放，先换算回画布内部坐标
  const px = (event.clientX - rect.left) * (canvas.width / rect.width);
  const py = (event.clientY - rect.top) * (canvas.height / rect.height);

  const cell = geo.pixelToCell(px, py);
  if (!cell) {
    statusEl.textContent = "没点到交叉点附近，再试一次";
    return;
  }

  sendMove(cell.row, cell.col);
});

(async function boot() {
  render();
  statusEl.textContent = "正在读取棋局…";
  try {
    await loadState();
    statusEl.textContent = "点交叉点落子（你执黑先行）";
  } catch (err) {
    statusEl.textContent = OFFLINE;
    statusEl.style.color = "#b3261e";
  }
})();
