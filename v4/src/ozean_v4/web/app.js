const SIZE = 15;
const STARS = new Set(["3,3", "3,11", "7,7", "11,3", "11,11"]);

const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const modelEl = document.getElementById("model");
const colorEl = document.getElementById("color");
const newGameEl = document.getElementById("new-game");

const state = {
  gameId: null,
  board: null,
  turn: 0,
  humanColor: 1,
  busy: false,
  status: "playing",
};

function setStatus(text, isError = false) {
  statusEl.textContent = text;
  statusEl.classList.toggle("error", isError);
}

function render() {
  boardEl.innerHTML = "";
  const last = state.lastMove;
  for (let row = 0; row < SIZE; row += 1) {
    for (let col = 0; col < SIZE; col += 1) {
      const cell = document.createElement("div");
      cell.className = "cell";
      const key = `${row},${col}`;
      if (STARS.has(key)) cell.classList.add("star");

      const value = state.board ? state.board[row][col] : 0;
      if (value === 1) cell.classList.add("stone", "black");
      if (value === 2) cell.classList.add("stone", "white");
      if (last && last[0] === row && last[1] === col) cell.classList.add("last");

      if (state.status === "playing" && state.turn === state.humanColor && !state.busy) {
        cell.addEventListener("click", () => playMove(row, col));
      }
      boardEl.appendChild(cell);
    }
  }
}

function updateStatus() {
  if (state.status === "playing") {
    const side = state.turn === 1 ? "黑" : "白";
    if (state.turn === state.humanColor) {
      setStatus(`轮到你下：${side}`);
    } else {
      setStatus("等待电脑落子……");
    }
  } else if (state.status === "black_win") {
    setStatus("黑棋赢。点“新对局”再来一局。");
  } else if (state.status === "white_win") {
    setStatus("白棋赢。点“新对局”再来一局。");
  } else {
    setStatus("和棋。点“新对局”再来一局。");
  }
}

function applyResponse(data) {
  const view = data.state;
  state.gameId = data.game_id;
  state.humanColor = data.human_color;
  state.board = view.board;
  state.turn = view.turn;
  state.lastMove = view.last_move;
  state.status = view.status;
  state.busy = false;
  render();
  updateStatus();
}

async function newGame() {
  state.busy = true;
  render();
  setStatus("电脑开局中……");
  try {
    const response = await fetch("/v1/games", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model_id: modelEl.value,
        human_color: Number(colorEl.value),
      }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "开局失败");
    applyResponse(data);
  } catch (error) {
    state.busy = false;
    render();
    setStatus(`开局失败：${error.message}`, true);
  }
}

async function playMove(row, col) {
  if (!state.gameId || state.busy) return;
  if (state.status !== "playing" || state.turn !== state.humanColor) return;

  state.busy = true;
  state.board[row][col] = state.humanColor;
  state.lastMove = [row, col];
  state.turn = state.humanColor === 1 ? 2 : 1;
  render();
  setStatus("电脑思考中……");

  try {
    const response = await fetch(`/v1/games/${state.gameId}/move`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ move: [row, col] }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "落子失败");
    applyResponse(data);
  } catch (error) {
    // 回滚乐观落子：重新拉一次服务器局面。
    state.busy = false;
    setStatus(`落子失败：${error.message}`, true);
    try {
      const response = await fetch(`/v1/games/${state.gameId}`);
      const data = await response.json();
      if (response.ok) applyResponse(data);
    } catch (_) {
      render();
    }
  }
}

newGameEl.addEventListener("click", newGame);
render();
newGame();
