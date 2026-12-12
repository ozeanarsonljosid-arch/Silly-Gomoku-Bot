const SIZE = 15;

const pointsEl = document.getElementById("points");
const statusEl = document.getElementById("status");
const modelEl = document.getElementById("model");
const colorEl = document.getElementById("color");
const simEl = document.getElementById("simulations");
const simLabelEl = document.getElementById("sim-label");
const newGameEl = document.getElementById("new-game");
const engineInfoEl = document.getElementById("engine-info");

const state = {
  gameId: null,
  board: null,
  turn: 0,
  humanColor: 1,
  busy: false,
  status: "playing",
  lastMove: null,
};

function setStatus(text, isError = false) {
  statusEl.textContent = text;
  statusEl.classList.toggle("error", isError);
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

function render() {
  pointsEl.innerHTML = "";

  for (let row = 0; row < SIZE; row += 1) {
    for (let col = 0; col < SIZE; col += 1) {
      const point = document.createElement("button");
      point.type = "button";
      point.className = "point";
      point.setAttribute("aria-label", `${row},${col}`);

      const value = state.board ? state.board[row][col] : 0;
      if (value === 1) point.classList.add("stone", "black");
      if (value === 2) point.classList.add("stone", "white");
      if (state.lastMove && state.lastMove[0] === row && state.lastMove[1] === col) {
        point.classList.add("last");
      }

      const playable = state.status === "playing"
        && state.turn === state.humanColor
        && !state.busy
        && value === 0;
      if (playable) {
        point.addEventListener("click", () => playMove(row, col));
      } else {
        point.disabled = true;
      }

      pointsEl.appendChild(point);
    }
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
        package_id: modelEl.value,
        human_color: Number(colorEl.value),
        simulations: Number(simEl.value),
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

let packages = [];

function selectedPackage() {
  return packages.find((item) => item.id === modelEl.value) || null;
}

function updateEngineInfo() {
  const pkg = selectedPackage();
  if (!pkg) {
    engineInfoEl.textContent = "随机玩家";
    return;
  }
  const file = pkg.weights ? pkg.weights.split(/[\\/]/).pop() : "weights";
  engineInfoEl.textContent =
    `${pkg.name} · ${pkg.simulations} 模拟 · ${pkg.use_vcf ? "VCF" : "无 VCF"} · ${file}`;
}

async function loadPackages() {
  const response = await fetch("/v1/packages");
  const data = await response.json();
  packages = Array.isArray(data.packages) ? data.packages : [];

  modelEl.innerHTML = "";
  for (const pkg of packages) {
    const option = document.createElement("option");
    option.value = pkg.id;
    option.textContent = `${pkg.name}（${pkg.simulations} 模拟）`;
    modelEl.appendChild(option);
  }
  const randomOption = document.createElement("option");
  randomOption.value = "random";
  randomOption.textContent = "random（随机）";
  modelEl.appendChild(randomOption);

  if (!modelEl.value && packages.length > 0) {
    modelEl.value = packages[0].id;
  }
  updateEngineInfo();
}

async function init() {
  try {
    await loadPackages();
  } catch (error) {
    engineInfoEl.textContent = `参数包加载失败：${error.message}`;
  }
  render();
  await newGame();
}

function updateSimLabel() {
  simLabelEl.textContent = simEl.value;
}

newGameEl.addEventListener("click", newGame);
modelEl.addEventListener("change", updateEngineInfo);
simEl.addEventListener("input", updateSimLabel);
updateSimLabel();
init();
