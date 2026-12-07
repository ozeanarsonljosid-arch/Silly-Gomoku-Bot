// 画一个 15×15 的空棋盘。
// 这一版只画，不接收点击——点击要等接口契约定下来再写，否则坐标怎么传都是猜的。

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

// 画布尺寸由上面三个常量算出来，不再在 HTML 里写死一遍
canvas.width = MARGIN * 2 + CELL * (SIZE - 1);
canvas.height = canvas.width;

// 第 i 条线在画布上的像素位置
function linePos(i) {
  return MARGIN + i * CELL;
}

function drawBoard() {
  // 1) 木头底色
  ctx.fillStyle = "#e8c38a";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  // 2) 15 条横线 + 15 条竖线，一次画完再统一 stroke，比逐条画快
  ctx.strokeStyle = "#6b4a2f";
  ctx.lineWidth = 1;
  ctx.beginPath();
  for (let i = 0; i < SIZE; i++) {
    ctx.moveTo(linePos(0), linePos(i));
    ctx.lineTo(linePos(SIZE - 1), linePos(i));
    ctx.moveTo(linePos(i), linePos(0));
    ctx.lineTo(linePos(i), linePos(SIZE - 1));
  }
  ctx.stroke();

  // 3) 五个星位，方便你以后说"天元附近"
  ctx.fillStyle = "#6b4a2f";
  for (const [row, col] of STAR_POINTS) {
    ctx.beginPath();
    ctx.arc(linePos(col), linePos(row), 3.5, 0, Math.PI * 2);
    ctx.fill();
  }
}

// 出错时不要静默：把错误写到页面上，人一眼能看见，
// 而不是打开开发者工具去猜。
try {
  drawBoard();
  statusEl.textContent = `画布 ${canvas.width}×${canvas.height} · 已画好，还没接后端`;
} catch (err) {
  statusEl.textContent = `出错了：${err.message}`;
  statusEl.style.color = "#b3261e";
}
