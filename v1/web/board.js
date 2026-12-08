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
let myColor = 1;            // 1 = 黑，2 = 白（和后端一致）
let gameId = "demo";        // 换边就换一局，避免接着上一局的残局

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
  not_your_turn: "现在不是你的回合",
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

// 最后一手落在哪 —— 用它画个圈，不然眼睛找不到电脑刚下在哪
let lastMove = null;

function drawLastMove() {
  if (!lastMove) return;
  const { row, col } = lastMove;
  ctx.beginPath();
  ctx.arc(geo.linePos(col), geo.linePos(row), CELL * 0.56, 0, Math.PI * 2);
  ctx.strokeStyle = "#c0392b";
  ctx.lineWidth = 3;
  ctx.stroke();

  // 四个小角，进一步指出位置
  const r = CELL * 0.56;
  const cx = geo.linePos(col);
  const cy = geo.linePos(row);
  ctx.lineWidth = 2;
  ctx.strokeStyle = "#c0392b";
  for (const [dx, dy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    ctx.beginPath();
    ctx.moveTo(cx + dx * r, cy + dy * (r - 6));
    ctx.lineTo(cx + dx * r, cy + dy * r);
    ctx.lineTo(cx + dx * (r - 6), cy + dy * r);
    ctx.stroke();
  }
}

function render() {
  drawGrid();
  if (state) drawStones(state.board);
  drawLastMove();
}

const OFFLINE = "连不上后端：8000 那个窗口开了吗？";

// 后端给的 status → 给人看的话
// 注意：谁赢要结合"我是哪一方"，不能写死
function resultText(status) {
  if (status === "draw") return "和棋";
  const winner = status === "black_win" ? 1 : 2;
  const side = winner === 1 ? "黑棋" : "白棋";
  return winner === myColor ? `${side}赢（你赢了）` : `${side}赢（电脑赢了）`;
}

// 页面一打开，先问后端"现在棋盘什么样"——所以刷新不会丢子
async function loadState() {
  const response = await fetch(`${API}/games/${gameId}`);
  const data = await response.json();
  state = data.state;
  render();
}

async function aiMove() {
  statusEl.textContent = "电脑在想…";

  let response;
  try {
    response = await fetch(`${API}/games/${gameId}/ai-move`, { method: "POST" });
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
    statusEl.textContent = resultText(state.status);
    return;
  }
  const { row, col } = data.last_move;
  lastMove = { row, col };
  render();
  statusEl.textContent = `电脑下了 (${row}, ${col})，轮到你了（红圈是它刚下的）`;
}

async function sendMove(row, col) {
  statusEl.textContent = "发送中…";

  let response;
  try {
    response = await fetch(`${API}/games/${gameId}/moves`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ row, col, player: myColor }),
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

  lastMove = { row, col };
  state = data.state;
  render();
  if (state.status !== "playing") {
    statusEl.textContent = resultText(state.status);
    return;
  }
  await aiMove();
}

canvas.addEventListener("click", (event) => {
  const rect = canvas.getBoundingClientRect();
  // 画布可能被 CSS 缩放，先换算回画布内部坐标
  const px = (event.clientX - rect.left) * (canvas.width / rect.width);
  const py = (event.clientY - rect.top) * (canvas.height / rect.height);

  if (!state || state.status !== "playing") {
    statusEl.textContent = "这一局已经结束了";
    return;
  }
  if (state.turn !== myColor) {
    statusEl.textContent = "现在不是你的回合，等电脑走完";
    return;
  }

  const cell = geo.pixelToCell(px, py);
  if (!cell) {
    statusEl.textContent = "没点到交叉点附近，再试一次";
    return;
  }

  sendMove(cell.row, cell.col);
});

async function startGame() {
  gameId = myColor === 1 ? "demo" : "demo-white";
  state = null;
  lastMove = null;
  render();
  statusEl.textContent = "正在读取棋局…";
  statusEl.style.color = "";

  try {
    await loadState();
  } catch (err) {
    statusEl.textContent = OFFLINE;
    statusEl.style.color = "#b3261e";
    return;
  }

  if (state.status !== "playing") {
    statusEl.textContent = resultText(state.status);
    return;
  }

  // 轮到电脑 → 让它先走
  if (state.turn !== myColor) {
    await aiMove();
  } else {
    statusEl.textContent = myColor === 1 ? "你执黑，点交叉点落子" : "你执白，等电脑先走";
  }
}

document.querySelectorAll('input[name="side"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    myColor = Number(radio.value);
    startGame();
  });
});

startGame();
