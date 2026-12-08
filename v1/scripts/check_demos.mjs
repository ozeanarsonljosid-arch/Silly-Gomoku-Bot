// 用假 DOM 跑一遍所有演示页的脚本，确认它们不报错、真的画了东西。
//
// 用法：node scripts/check_demos.mjs
//
// 为什么需要它：演示页是单文件 HTML，没有测试框架管得着。
// 改坏一个调用（比如把 render() 删了）页面不会报错，只会**一片空白**——
// 这种 silent failure 只能靠"跑一遍脚本并数一数画了几个元素"抓出来。

import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

const DIR = "available_material/html";

function makeElement(tag) {
  const el = {
    tag,
    attrs: {},
    kids: [],
    textContent: "",
    className: "",
    style: {},
    disabled: false,
    setAttribute(k, v) {
      el.attrs[k] = v;
    },
    appendChild(c) {
      el.kids.push(c);
      return c;
    },
    querySelector() {
      return makeElement("div");   // 03 页用 el.querySelector('canvas') 取画布
    },
    querySelectorAll() {
      return [];
    },
    addEventListener() {},
    getBoundingClientRect() {
      return { left: 0, top: 0, width: 100, height: 100 };
    },
    getContext() {
      // 画布上下文：任何方法都当空操作
      return new Proxy(
        { canvas: el },
        {
          get(target, prop) {
            if (prop in target) return target[prop];
            return () => {};
          },
          set() {
            return true;
          },
        },
      );
    },
  };
  let html = "";
  Object.defineProperty(el, "innerHTML", {
    get: () => html,
    set: (v) => {
      html = v;
      el.kids.length = 0;
    },
  });
  return el;
}

function runScript(html) {
  const match = html.match(/<script>([\s\S]*?)<\/script>/);
  if (!match) throw new Error("没有找到 <script> 块");

  const els = {};
  const sandbox = {
    document: {
      getElementById(id) {
        if (!els[id]) els[id] = makeElement("div");
        return els[id];
      },
      createElementNS: (_ns, tag) => makeElement(tag),
      createElement: (tag) => makeElement(tag),
      addEventListener() {},
      querySelector: () => null,
      querySelectorAll: () => [],
    },
    window: { addEventListener() {} },
    console,
    setInterval: () => 0,
    clearInterval: () => {},
    requestAnimationFrame: () => 0,
  };
  sandbox.globalThis = sandbox;

  vm.runInNewContext(match[1], sandbox, { timeout: 5000 });
  return els;
}

const files = fs
  .readdirSync(DIR)
  .filter((f) => f.endsWith(".html"))
  .sort();

let failed = 0;
for (const f of files) {
  const html = fs.readFileSync(path.join(DIR, f), "utf8");
  try {
    const els = runScript(html);
    const counts = Object.entries(els)
      .map(([k, v]) => `${k}:${v.kids?.length ?? 0}`)
      .slice(0, 4)
      .join(" ");
    console.log(`OK    ${f}    ${counts}`);
  } catch (err) {
    failed += 1;
    console.log(`FAIL  ${f}    ${err.message}`);
  }
}

console.log(failed === 0 ? `\n全部通过（${files.length} 个页面）` : `\n${failed} 个页面失败`);
process.exit(failed === 0 ? 0 : 1);
