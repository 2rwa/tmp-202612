// Cat Fluid 回帰テスト
// 実行: node games/cat-fluid/regression.test.mjs
// index.html の <script> を DOM スタブ付きで読み込み、物理シミュレーションを回す。
import { readFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, "index.html"), "utf8");
const script = html.match(/<script>([\s\S]*)<\/script>/)[1];

let failures = 0;
function check(name, cond, detail = "") {
  console.log((cond ? "PASS" : "FAIL") + "  " + name + (detail ? "  (" + detail + ")" : ""));
  if (!cond) failures++;
}

function loadGame({ fetchImpl } = {}) {
  const elements = {};
  const el = (id) => (elements[id] ??= {
    textContent: "", style: {}, classList: { toggle() {} },
    addEventListener() {}, setPointerCapture() {},
    width: 520, height: 620,
    getContext: () => new Proxy({}, { get: () => () => {}, set: () => true }),
    getBoundingClientRect: () => ({ left: 0, width: 520 }),
  });
  const timers = [];
  const rafCallbacks = [];
  const sandbox = {
    document: { getElementById: el },
    window: { addEventListener() {} },
    fetch: fetchImpl ?? (() => Promise.resolve({ ok: false })),
    requestAnimationFrame: (cb) => { rafCallbacks.push(cb); },
    setTimeout: (fn, ms) => { timers.push({ fn, ms }); return timers.length; },
    console,
  };
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(script + `
    ;globalThis.__api = {
      setupLevel, spawnCat, step, fillRatio, spilled, avgSpeed, judge, LEVELS,
      get box() { return box; }, get cats() { return cats; },
      get budget() { return budget; }, get judged() { return judged; },
      set pointerX(v) { pointerX = v; }, set purring(v) { purring = v; },
      set SEED(v) { SEED = v; },
    };`, sandbox);
  return { api: sandbox.__api, elements, timers, rafCallbacks };
}

// 箱の中心付近に振りながら注ぎ切り、ゴロゴロで均して静止させる自動プレイ
function autoPlay(api, lv, { purr = true } = {}) {
  api.setupLevel(lv);
  let f = 0;
  while (api.budget > 0 && f < 8000) {
    if (f % 5 === 0) api.spawnCat();
    api.purring = purr && (f % 600) > 450;
    api.step(); api.step(); f++;
    api.pointerX = api.box.x + api.box.w / 2 + Math.sin(f / 90) * api.box.w * 0.28;
  }
  for (let i = 0; i < 600; i++) { api.purring = purr && i < 300; api.step(); api.step(); }
  api.purring = false;
  return { fill: api.fillRatio(), spill: api.spilled(), speed: api.avgSpeed(), cats: api.cats.length };
}

const tick = () => new Promise((r) => setImmediate(r));

// --- 起動: build.json が無くてもレベル1が始まる ---
{
  const { api, elements } = loadGame();
  await tick(); await tick();
  check("起動してレベル1が始まる", api.box !== null && elements.lv.textContent === "1",
        "lv=" + elements.lv.textContent);
}

// --- 起動競合: build.json の fetch 完了前に rAF が回っても死なない ---
// （ブラウザ実機テストで発見。初回フレームで box=null を踏んでループが止まっていた）
{
  const { rafCallbacks } = loadGame({ fetchImpl: () => new Promise(() => {}) });
  let ok = true;
  try {
    for (let i = 0; i < 5; i++) {
      const cb = rafCallbacks.shift();
      if (!cb) { ok = false; break; }
      cb();
    }
  } catch (e) { ok = false; }
  check("fetch完了前のrAFで死なず再登録される", ok && rafCallbacks.length >= 1);
}

// --- seed 決定性: 同じ seed は同じ盤面、違う seed は違う盤面 ---
{
  const { api } = loadGame();
  await tick();
  api.SEED = "dot-1"; api.setupLevel(0);
  const x1 = api.box.x;
  api.SEED = "dot-1"; api.setupLevel(0);
  check("同じseedで箱位置が一致", api.box.x === x1, "x=" + x1.toFixed(1));
  const xs = new Set();
  for (const s of ["a", "b", "c", "d", "e"]) { api.SEED = s; api.setupLevel(0); xs.add(Math.round(api.box.x)); }
  check("seedで盤面が変わる", xs.size >= 3, "distinct=" + xs.size + "/5");
}

// --- 全レベル: 自動プレイで目標到達・こぼれ少・静止 ---
for (let lv = 0; lv < 3; lv++) {
  const { api } = loadGame();
  await tick();
  api.SEED = "cat";
  const r = autoPlay(api, lv);
  const target = api.LEVELS[lv].target;
  check(`レベル${lv + 1} 目標充填率に到達`, r.fill >= target,
        `fill=${r.fill.toFixed(3)} target=${target}`);
  check(`レベル${lv + 1} こぼれが少ない`, r.spill <= 8, `spill=${r.spill}`);
  check(`レベル${lv + 1} 静止する`, r.speed < 0.3, `avgSpeed=${r.speed.toFixed(3)}`);
}

// --- ゴロゴロ効果: 振動流動化で充填が悪化しない ---
{
  const a = loadGame(); await tick(); a.api.SEED = "cat";
  const noPurr = autoPlay(a.api, 0, { purr: false });
  const b = loadGame(); await tick(); b.api.SEED = "cat";
  const withPurr = autoPlay(b.api, 0, { purr: true });
  check("ゴロゴロで充填率が下がらない", withPurr.fill >= noPurr.fill - 0.02,
        `purr=${withPurr.fill.toFixed(3)} nopurr=${noPurr.fill.toFixed(3)}`);
}

// --- 予算: 猫は予算以上出ない ---
{
  const { api } = loadGame();
  await tick();
  api.setupLevel(0);
  const budget0 = api.budget;
  for (let i = 0; i < budget0 + 50; i++) api.spawnCat();
  check("予算を超えて猫が出ない", api.cats.length === budget0 && api.budget === 0,
        `cats=${api.cats.length} budget0=${budget0}`);
}

// --- 判定: 目標到達でクリア文言、次レベル遷移タイマーが入る ---
{
  const { api, elements, timers } = loadGame();
  await tick();
  api.SEED = "cat";
  autoPlay(api, 0);
  api.judge(false);
  check("判定でクリア文言が出る", /完璧|目標達成/.test(elements.msg.textContent),
        elements.msg.textContent.slice(0, 40));
  check("次レベル遷移が予約される", timers.length === 1 && timers[0].ms === 3000);
  api.judge(false);
  check("二重判定されない", timers.length === 1);
}

// --- workflow: dispatch / seed / Pages デプロイの必須要素 ---
{
  const wfPath = join(here, "..", "..", ".github", "workflows", "cat-fluid-pages.yml");
  check("workflowファイルが存在", existsSync(wfPath));
  if (existsSync(wfPath)) {
    const wf = readFileSync(wfPath, "utf8");
    for (const needle of ["workflow_dispatch", "seed", "configure-pages",
                          "upload-pages-artifact", "deploy-pages",
                          "pages: write", "id-token: write", "build.json"]) {
      check("workflowに " + needle, wf.includes(needle));
    }
  }
}

// --- HTML: 必須UI要素 ---
for (const id of ["cv", "purrBtn", "judgeBtn", "resetBtn", "fill", "de"]) {
  check("HTMLに #" + id, html.includes('id="' + id + '"'));
}

console.log(failures === 0 ? "\nALL PASS" : `\n${failures} FAILURES`);
process.exit(failures === 0 ? 0 : 1);
