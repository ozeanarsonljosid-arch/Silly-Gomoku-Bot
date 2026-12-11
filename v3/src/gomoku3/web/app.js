"use strict";

const SIZE = 15;
const STARS = new Set(["3,3", "3,11", "7,7", "11,3", "11,11"]);
const COLOR_NAME = { 1: "黑", 2: "白" };

const state = {
  board: Array.from({ length: SIZE }, () => Array(SIZE).fill(0)),
  turn: 1,
  status: "playing",
  lastMove: null,
  modelId: "linear-v3-default",
  humanColor: 1,
  gameId: null,
  session: 0,
  busy: false,
  lastError: "",
};

const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const modelEl = document.getElementById("model");
const colorEl = document.getElementById("color");

function newGameId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  return Date.now().toString(16) + "-" + Math.random().toString(16).slice(2);
}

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
  if (state.lastError) {
    statusEl.textContent = state.lastError;
    return;
  }
  if (state.status === "black_win" || state.status === "white_win") {
    const winner = state.status === "black_win" ? 1 : 2;
    statusEl.textContent = winner === state.humanColor ? "你赢了！" : "电脑赢了。";
  } else if (state.status === "draw") {
    statusEl.textContent = "和棋。";
  } else if (state.busy) {
    statusEl.textContent = "电脑思考中...";
  } else if (state.turn === state.humanColor) {
    statusEl.textContent = "轮到你下（" + COLOR_NAME[state.humanColor] + "）";
  } else {
    statusEl.textContent = "等待电脑...";
  }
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

function applyState(data) {
  state.lastError = "";
  state.board = data.board;
  state.turn = data.turn;
  state.status = data.status;
  state.lastMove = data.bot_move || data.human_move || state.lastMove;
  if (data.game_id) state.gameId = data.game_id;
}

async function onCell(row, col) {
  if (state.busy || state.status !== "playing") return;
  if (state.turn !== state.humanColor) return;
  if (state.board[row][col] !== 0) return;

  const session = state.session;

  // 先画自己的子；请求里发"落子前"的棋盘
  const before = state.board.map((line) => line.slice());
  state.board[row][col] = state.humanColor;
  state.turn = 3 - state.humanColor;
  state.lastMove = [row, col];
  state.busy = true;
  render();

  try {
    const data = await post("/v1/games/step", {
      board: before,
      turn: state.humanColor,
      move: [row, col],
      model_id: state.modelId,
      human_color: state.humanColor,
      game_id: state.gameId,
    });
    if (session !== state.session) return;     // 期间开了新局，丢弃旧响应
    applyState(data);
  } catch (error) {
    if (session !== state.session) return;
    console.error(error);
    state.board = before;
    state.turn = state.humanColor;
    state.lastError = "出错：" + error.message + "（可刷新页面重试）";
  } finally {
    if (session === state.session) {
      state.busy = false;
      render();
    }
  }
}

async function newGame() {
  state.session += 1;
  const session = state.session;
  const color = state.humanColor;

  state.gameId = newGameId();
  state.board = Array.from({ length: SIZE }, () => Array(SIZE).fill(0));
  state.turn = 1;
  state.status = "playing";
  state.lastMove = null;
  state.lastError = "";
  state.busy = true;
  render();

  try {
    const data = await post("/v1/games/open", {
      model_id: state.modelId,
      human_color: color,
      game_id: state.gameId,
    });
    if (session !== state.session) return;     // 已切到别的新局
    applyState(data);
    state.humanColor = color;                   // 以当前选择为准
  } catch (error) {
    if (session !== state.session) return;
    console.error(error);
    if (error.message === "not_found") {
      state.lastError = "服务器版本旧：请关掉旧窗口，重新运行 launch.cmd。";
    } else {
      state.lastError = "开局失败：" + error.message + "（可刷新页面重试）";
    }
  } finally {
    if (session === state.session) {
      state.busy = false;
      render();
    }
  }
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

colorEl.addEventListener("change", () => {
  state.humanColor = Number(colorEl.value);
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
