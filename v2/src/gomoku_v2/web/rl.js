// 3×3 表格 RL 沙盘：只负责画与发请求。

const gridEl = document.getElementById("grid");
const gamesEl = document.getElementById("games");
const sizeEl = document.getElementById("size");
const winnerEl = document.getElementById("winner");
const dotsEl = document.getElementById("dots");
const exploreEl = document.getElementById("explore");
const epsEl = document.getElementById("epsVal");

let board = new Array(9).fill(0);
let lastIndex = null;
let eps = 0.2;

function buildGrid() {
  let html = "";
  for (let i = 0; i < 9; i++) {
    html += '<div class="cell" id="cell-' + i + '"></div>';
  }
  gridEl.innerHTML = html;
}

const STONE = { 1: "●", 2: "○" };

function drawBoard() {
  for (let i = 0; i < 9; i++) {
    const cell = document.getElementById("cell-" + i);
    const value = board[i];
    cell.textContent = value ? STONE[value] : "";
    cell.className = "cell"
      + (value === 1 ? " b" : value === 2 ? " w" : "")
      + (i === lastIndex ? " last" : "");
  }
}

function winnerText(winner) {
  if (winner === 1) return "黑棋赢";
  if (winner === 2) return "白棋赢";
  if (winner === 0) return "和棋";
  return "";
}

function paintStats(data) {
  gamesEl.textContent = data.games;
  sizeEl.textContent = data.table_size;
  epsEl.textContent = Number(data.epsilon).toFixed(2);
  eps = Number(data.epsilon);
  document.getElementById("eps").value = String(eps);

  const pct = data.steps ? (data.ratio * 100).toFixed(1) : "0.0";
  exploreEl.textContent = "探索 " + data.explored + " 步 / 共 " + data.steps + " 步（" + pct + "%）";

  let dots = "";
  for (const item of data.recent) {
    const cls = item === 1 ? "b" : item === 2 ? "w" : "d";
    dots += '<i class="' + cls + '"></i>';
  }
  dotsEl.innerHTML = dots;
}

async function post(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  if (!res.ok) throw new Error("HTTP " + res.status);
  return await res.json();
}

async function getState() {
  const res = await fetch("/rl/state");
  if (!res.ok) throw new Error("HTTP " + res.status);
  return await res.json();
}

async function apply(action) {
  try {
    const data = await action();
    paintStats(data);
    if (data.board) {
      board = data.board;
      lastIndex = data.last == null ? null : data.last;
      drawBoard();
      winnerEl.textContent = "本局 " + data.moves + " 手，" + winnerText(data.winner);
    }
  } catch (err) {
    winnerEl.textContent = "连不上后端：" + err.message;
  }
}

document.getElementById("step").addEventListener("click", () =>
  apply(() => post("/rl/step")));

document.getElementById("train100").addEventListener("click", () =>
  apply(async () => {
    const data = await post("/rl/train", { games: 100 });
    winnerEl.textContent = "刚训练了 100 局";
    return data;
  }));

document.getElementById("train1000").addEventListener("click", () =>
  apply(async () => {
    const data = await post("/rl/train", { games: 1000 });
    winnerEl.textContent = "刚训练了 1000 局";
    return data;
  }));

document.getElementById("reset").addEventListener("click", () =>
  apply(async () => {
    board = new Array(9).fill(0);
    lastIndex = null;
    drawBoard();
    winnerEl.textContent = "已清空 Q 表";
    return await post("/rl/reset");
  }));

document.getElementById("eps").addEventListener("change", (ev) => {
  const value = parseFloat(ev.target.value);
  eps = value;
  epsEl.textContent = value.toFixed(2);
  apply(() => post("/rl/epsilon", { epsilon: value }));
});

buildGrid();
drawBoard();
apply(getState);
