"use strict";

const SIZE = 15;
const STARS = new Set(["3,3", "3,11", "7,7", "11,3", "11,11"]);
const state = {
  board: Array.from({ length: SIZE }, () => Array(SIZE).fill(0)),
  turn: 1,
  status: "playing",
  lastMove: null,
  modelId: "linear-v3-default",
  gameId: null,
  busy: false,
};

function newGameId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  return Date.now().toString(16) + "-" + Math.random().toString(16).slice(2);
}

const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const modelEl = document.getElementById("model");

function render() {
  boardEl.replaceChildren();
  for (let row = 0; row < SIZE; row++) {
    for (let col = 0; col < SIZE; col++) {
      const cell = document.createElement("div");
      cell.className = "cell";
      if (STARS.has(row + "," + col)) cell.classList.add("star");
      const value = state.board[row][col];
      if (value) {
        const stone = document.createElement("div");
        stone.className = "stone " + (value === 1 ? "black" : "white");
        if (state.lastMove && state.lastMove[0] === row && state.lastMove[1] === col) {
          stone.classList.add("last");
        }
        cell.appendChild(stone);
      }
      cell.addEventListener("click", () => onCell(row, col));
      boardEl.appendChild(cell);
    }
  }
  updateStatus();
}

function updateStatus() {
  if (state.status === "black_win") statusEl.textContent = "你赢了！";
  else if (state.status === "white_win") statusEl.textContent = "电脑赢了。";
  else if (state.status === "draw") statusEl.textContent = "和棋。";
  else statusEl.textContent = state.busy ? "电脑思考中..." : "轮到你下（黑）";
}

async function post(path, body) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "请求失败");
    return data;
  } finally {
    clearTimeout(timer);
  }
}

async function onCell(row, col) {
  if (state.busy || state.status !== "playing" || state.turn !== 1) return;
  if (state.board[row][col] !== 0) return;

  // 先把自己的子画上去，再发请求（否则等待期间看起来什么都没发生）
  // 注意：请求里要发"落子前"的棋盘，否则服务端会认为这格已经被占
  const before = state.board.map((line) => line.slice());
  state.board[row][col] = 1;
  state.turn = 2;
  state.lastMove = [row, col];
  state.busy = true;
  render();

  try {
    const data = await post("/v1/games/step", {
      board: before,
      turn: 1,
      move: [row, col],
      model_id: state.modelId,
      game_id: state.gameId,
    });
    state.board = data.board;
    state.turn = data.turn;
    state.status = data.status;
    state.lastMove = data.bot_move || data.human_move || state.lastMove;
    if (data.game_id) state.gameId = data.game_id;
  } catch (error) {
    console.error(error);
    state.board = before;           // 请求失败：撤回刚才画的子
    state.turn = 1;
    statusEl.textContent = "出错：" + error.message + "（可刷新页面重试）";
  } finally {
    state.busy = false;
    render();
  }
}

function newGame() {
  state.gameId = newGameId();
  state.board = Array.from({ length: SIZE }, () => Array(SIZE).fill(0));
  state.turn = 1;
  state.status = "playing";
  state.lastMove = null;
  state.busy = false;
  render();
}

async function loadModels() {
  try {
    const response = await fetch("/v1/models");
    const data = await response.json();
    modelEl.replaceChildren();
    for (const model of data.models) {
      const option = document.createElement("option");
      option.value = model.id;
      option.textContent = model.id + " (" + model.kind + ")";
      if (model.id === state.modelId) option.selected = true;
      modelEl.appendChild(option);
    }
  } catch (error) {
    statusEl.textContent = "无法获取模型列表";
  }
}

modelEl.addEventListener("change", () => {
  state.modelId = modelEl.value;
  newGame();
});
document.getElementById("new").addEventListener("click", newGame);

window.addEventListener("error", (event) => {
  statusEl.textContent = "页面脚本错误：" + event.message;
});

try {
  loadModels();
  newGame();
} catch (error) {
  statusEl.textContent = "初始化失败：" + error.message;
}
