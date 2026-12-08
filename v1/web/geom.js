// 纯几何：像素坐标 ↔ 棋盘行列。
// 这里不碰 canvas、不碰 DOM，所以浏览器和 Node 都能直接用——
// 也正因为纯，才能被自动测试（见 tests/js/geom.test.js）。

function makeGeometry({ size, cell, margin }) {
  // 第 i 条线在画布上的像素位置
  function linePos(i) {
    return margin + i * cell;
  }

  // 像素 → 行列。点得太偏就返回 null，不猜。
  function pixelToCell(px, py) {
    const col = Math.round((px - margin) / cell);
    const row = Math.round((py - margin) / cell);

    if (row < 0 || row >= size || col < 0 || col >= size) return null;

    // 离交叉点超过半格就不算，避免点格子中间也落子
    const dx = px - linePos(col);
    const dy = py - linePos(row);
    if (Math.hypot(dx, dy) > cell * 0.45) return null;

    return { row, col };
  }

  return { linePos, pixelToCell };
}

// 浏览器里用 <script> 直接加载（函数是全局的）；Node 里用 require 拿。
if (typeof module !== "undefined" && module.exports) {
  module.exports = { makeGeometry };
}
