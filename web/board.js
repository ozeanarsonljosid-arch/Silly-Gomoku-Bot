// 画一个 15×15 的棋盘，并接收点击。
//
// 注意：现在点击只做"预览"——棋子画在本地，还没有发给后端。
// 等后端能收落子了，这段预览会被换成"发请求 → 用后端返回的棋盘重画"。

const SIZE = 15;   // 15 条横线、15 条竖线
const CELL = 40;   // 相邻两条线之间 40 像素
const MARGIN = 30; // 最外面那条线到画布边缘的距离

// 星位（0 开始的行列）：四个小星 + 天元
const STAR_POINTS = [
  [3, 3], [3, 11], [11, 3], [11, 11], [7, 7],
];

const canvas = document.getElementById("board");
const statusEl = document.getElementById("status");
const ctx = canvas.getContext("2d");

// 坐标换算交给 geom.js（纯函数，有自动测试）
const geo = makeGeometry({ size: SIZE, cell: CELL, margin: MARGIN });

// 画布尺寸由上面三个常量算出来，不再在 HTML 里写死一遍
canvas.width = MARGIN * 2 + CELL * (SIZE - 1);
canvas.height = canvas.width;

function drawGrid() {
  // 1) 木头底色（同时把上一帧擦掉）
  ctx.fillStyle = "#e8c38a";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // 2) 15 条横线 + 15 条竖线，一次画完再统一 stroke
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

  // 3) 五个星位
  ctx.fillStyle = "#6b4a2f";
  for (const [row, col] of STAR_POINTS) {
    ctx.beginPath();
    ctx.arc(geo.linePos(col), geo.linePos(row), 3.5, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawStone(row, col, color) {
  ctx.beginPath();
  ctx.arc(geo.linePos(col), geo.linePos(row), CELL * 0.42, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
}

let preview = null; // { row, col }，只是本地预览，不是真实棋局

function render() {
  drawGrid();
  if (preview) drawStone(preview.row, preview.col, "rgba(40, 35, 30, 0.45)");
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

  preview = cell;
  render();
  statusEl.textContent =
    `row=${cell.row}, col=${cell.col} · 将来要发 ${JSON.stringify({ row: cell.row, col: cell.col })}`;
});

try {
  render();
  statusEl.textContent = "点交叉点试试（本地预览，还没发给后端）";
} catch (err) {
  statusEl.textContent = `出错了：${err.message}`;
  statusEl.style.color = "#b3261e";
}
