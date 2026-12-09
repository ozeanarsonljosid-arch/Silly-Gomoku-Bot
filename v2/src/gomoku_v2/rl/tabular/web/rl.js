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
let replayTimer = null;
let replaying = false;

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

// 逐手回放：清空棋盘，然后每 450ms 落一子
function replay(sequence, winner) {
  if (replayTimer) { clearTimeout(replayTimer); replayTimer = null; }
  board = new Array(9).fill(0);
  lastIndex = null;
  drawBoard();
  replaying = true;

  let i = 0;
  let player = 1;

  const oneMove = () => {
    if (i >= sequence.length) {
      replaying = false;
      winnerEl.textContent = "本局 " + sequence.length + " 手，" + winnerText(winner);
      return;
    }
    const index = sequence[i];
    board[index] = player;
    lastIndex = index;
    drawBoard();
    winnerEl.textContent = "第 " + (i + 1) + " 手：" + (player === 1 ? "黑" : "白")
      + "落在 " + index + " 号";
    player = player === 1 ? 2 : 1;
    i += 1;
    replayTimer = setTimeout(oneMove, 450);
  };
  oneMove();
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
  const res = await fetch("/state");
  if (!res.ok) throw new Error("HTTP " + res.status);
  return await res.json();
}

async function apply(action) {
  if (replaying) return;
  try {
    const data = await action();
    paintStats(data);
    if (Array.isArray(data.sequence) && data.sequence.length) {
      replay(data.sequence, data.winner);          // 一子一子地播
    } else if (data.board) {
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
  apply(() => post("/step")));

document.getElementById("train100").addEventListener("click", () =>
  apply(async () => {
    const data = await post("/train", { games: 100 });
    winnerEl.textContent = "刚训练了 100 局";
    return data;
  }));

document.getElementById("train1000").addEventListener("click", () =>
  apply(async () => {
    const data = await post("/train", { games: 1000 });
    winnerEl.textContent = "刚训练了 1000 局";
    return data;
  }));

document.getElementById("reset").addEventListener("click", () =>
  apply(async () => {
    if (replayTimer) { clearTimeout(replayTimer); replayTimer = null; }
    replaying = false;
    board = new Array(9).fill(0);
    lastIndex = null;
    drawBoard();
    winnerEl.textContent = "已清空 Q 表";
    return await post("/reset");
  }));

document.getElementById("eps").addEventListener("change", (ev) => {
  const value = parseFloat(ev.target.value);
  eps = value;
  epsEl.textContent = value.toFixed(2);
  apply(() => post("/epsilon", { epsilon: value }));
});

buildGrid();
drawBoard();
apply(getState);
