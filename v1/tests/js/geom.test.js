// 测试几何换算：这是"点下去落在哪一格"的唯一依据，错一格就全错。
// 运行：node --test tests/js

const test = require("node:test");
const assert = require("node:assert");
const { makeGeometry } = require("../../web/geom.js");

const geo = makeGeometry({ size: 15, cell: 40, margin: 30 });

test("左上角交叉点 (30,30) 是 row0 col0", () => {
  assert.deepStrictEqual(geo.pixelToCell(30, 30), { row: 0, col: 0 });
});

test("天元 (310,310) 是 row7 col7", () => {
  // 30 + 7*40 = 310
  assert.deepStrictEqual(geo.pixelToCell(310, 310), { row: 7, col: 7 });
});

test("右下角交叉点 (590,590) 是 row14 col14", () => {
  // 30 + 14*40 = 590
  assert.deepStrictEqual(geo.pixelToCell(590, 590), { row: 14, col: 14 });
});

test("离交叉点 10 像素以内仍然算落子", () => {
  assert.deepStrictEqual(geo.pixelToCell(40, 30), { row: 0, col: 0 });
});

test("点在格子正中（离四个交叉点都远）返回 null", () => {
  assert.strictEqual(geo.pixelToCell(50, 50), null);
});

test("棋盘外面返回 null", () => {
  assert.strictEqual(geo.pixelToCell(0, 0), null);
  assert.strictEqual(geo.pixelToCell(610, 310), null);
  assert.strictEqual(geo.pixelToCell(310, -5), null);
});

test("linePos 把第 i 条线换算成像素", () => {
  assert.strictEqual(geo.linePos(0), 30);
  assert.strictEqual(geo.linePos(14), 590);
  assert.strictEqual(geo.linePos(7), 310);
});
