// ゴロゴロ回折譚 Purrism 回帰テスト
// 実行: node games/purrism/regression.test.mjs
import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert";

const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*)<\/script>/)[1];

function makeEl() {
  return {
    style: {}, textContent: "", innerHTML: "", children: [],
    appendChild(c) { this.children.push(c); },
    addEventListener() {}, getBoundingClientRect: () => ({ width: 720, height: 540 }),
    getContext: () => new Proxy({}, { get: (t, k) => (k === "createConicGradient" ? undefined : () => {}), set: () => true }),
    width: 720, height: 540,
  };
}
const els = {};
const sandbox = {
  console, Math, JSON, Promise,
  document: {
    getElementById: id => (els[id] ??= makeEl()),
    createElement: () => makeEl(),
  },
  addEventListener() {},
  requestAnimationFrame() {}, // ループは回さず step を直接叩く
  fetch: () => Promise.reject(new Error("no build.json in test")),
};
sandbox.window = sandbox;
vm.createContext(sandbox);
vm.runInContext(script, sandbox);
const G = sandbox.__purrism;
assert(G, "__purrism フックがある");

let passed = 0;
function check(name, fn) { fn(); passed++; console.log("PASS", name); }
const dt = 1 / 60;
function fresh(seed = "test") {
  const s = G.newGame(seed);
  s.running = true;
  G.setState(s);
  return s;
}
function runSeconds(s, sec, ai) {
  const steps = Math.round(sec / dt);
  for (let i = 0; i < steps && !s.over; i++) {
    if (s.draft) { ai?.draft?.(s); if (s.draft) G.pickUpgrade(s.draft[0].id); continue; }
    ai?.move?.(s);
    G.step(dt);
  }
}
// AI: 近い敵から逃げつつ、ジェムと盤の射線を少し意識する
function aiMove(s) {
  let x = 0, y = 0;
  for (const e of s.enemies) {
    const dx = s.player.x - e.x, dy = s.player.y - e.y;
    const d = Math.hypot(dx, dy) || 1;
    const w = e.kind === "vacuum" && e.state === "telegraph" ? 3 : 1;
    if (d < 190) { x += (dx / d) * (190 - d) * w; y += (dy / d) * (190 - d) * w; }
  }
  // 盤を挟んで敵の反対側に立つと分岐するので、盤へ寄るバイアス
  let bd = 1e9, disc = null;
  for (const dc of s.discs) { const d = Math.hypot(dc.x - s.player.x, dc.y - s.player.y); if (d < bd) { bd = d; disc = dc; } }
  if (disc && bd > 130) { x += (disc.x - s.player.x) * 0.25; y += (disc.y - s.player.y) * 0.25; }
  // 壁際回避
  if (s.player.x < 90) x += 160; if (s.player.x > 630) x -= 160;
  if (s.player.y < 80) y += 160; if (s.player.y > 460) y -= 160;
  s.input.x = x; s.input.y = y;
}
const draftPriority = ["prism", "beamWide", "hairball", "purrRange", "purrRate", "speed", "magnet", "heal"];
function aiDraft(s) {
  for (const id of draftPriority) if (s.draft.some(u => u.id === id)) { G.pickUpgrade(id); return; }
}

check("起動: 状態が作られ盤が3枚ある", () => {
  const s = fresh();
  assert.equal(s.discs.length, 3);
  assert.equal(s.player.hp, 120);
});

check("seed決定性: 同じseedで同じ盤配置、違うseedで変わる", () => {
  const a = G.newGame("abc"), b = G.newGame("abc"), c = G.newGame("xyz");
  assert.deepEqual(a.discs, b.discs);
  assert.notDeepEqual(a.discs, c.discs);
});

check("回折分岐: 盤を挟むと光が3分岐する", () => {
  const s = fresh();
  const dc = s.discs[0];
  s.player.x = dc.x - 160; s.player.y = dc.y;
  s.enemies.push({ kind: "dust", x: dc.x + 150, y: dc.y, r: 13, hp: 100, speed: 0, dmg: 1, xp: 1, vx: 0, vy: 0 });
  s.beamTimer = 0; s.purrTimer = 99; s.spawnTimer = 99;
  G.step(dt);
  assert(s.stats.splits >= 1, "splits=" + s.stats.splits);
  assert(s.beams.length >= 3, "beams=" + s.beams.length);
});

check("通常光: 盤を通らない射線は分岐しない", () => {
  const s = fresh();
  s.discs = [{ x: 60, y: 60, r: 34 }];
  s.player.x = 360; s.player.y = 400;
  s.enemies.push({ kind: "dust", x: 360, y: 250, r: 13, hp: 100, speed: 0, dmg: 1, xp: 1, vx: 0, vy: 0 });
  s.beamTimer = 0; s.purrTimer = 99; s.spawnTimer = 99;
  G.step(dt);
  assert.equal(s.stats.splits, 0);
  assert(s.stats.beams >= 1);
});

check("ドラフト: レベルアップで3択が出て選択が反映される", () => {
  const s = fresh();
  s.gems.push({ x: s.player.x, y: s.player.y, v: 6 });
  for (let i = 0; i < 12 && !s.draft; i++) G.step(dt);
  assert(s.draft && s.draft.length === 3, "draft=" + JSON.stringify(s.draft?.map(u => u.id)));
  const id = s.draft[0].id;
  G.pickUpgrade(id);
  assert.equal(s.up[id], 1);
  assert.equal(s.draft, null);
});

check("進化: 回折光Lv3+プリズム首輪で進化する", () => {
  const s = fresh();
  s.up.beamWide = 2; // beamLevel 3
  s.draft = G.UPGRADES.filter(u => u.id === "prism");
  G.pickUpgrade("prism");
  assert(s.evolved);
  assert.equal(s.stats.evolutions, 1);
});

check("掃除機: 予告→突進に遷移する", () => {
  const s = fresh();
  s.t = 30; s.vacuumTimer = 0; s.spawnTimer = 99; s.splashTimer = 99;
  G.step(dt);
  const vac = s.enemies.find(e => e.kind === "vacuum");
  assert(vac && vac.state === "telegraph");
  runSeconds(s, 1.3, { move: s2 => { s2.input.x = 0; s2.input.y = 1; } });
  assert(["charge", "chase"].includes(vac.state) || vac.dead, "state=" + vac.state);
});

check("水たまり: 水しぶき撃破で残り、移動が遅くなる", () => {
  const s = fresh();
  s.enemies.push({ kind: "splash", x: s.player.x + 40, y: s.player.y, r: 15, hp: 0.1, speed: 0, dmg: 1, xp: 2, vx: 0, vy: 0 });
  s.purrTimer = 0; s.beamTimer = 99; s.spawnTimer = 99;
  G.step(dt);
  assert(s.puddles.length >= 1);
  const x0 = s.player.x;
  s.puddles[0].x = s.player.x; s.puddles[0].y = s.player.y;
  s.input.x = 1; s.input.y = 0; s.enemies = []; s.spawnTimer = 99;
  runSeconds(s, 1, {});
  const slowed = s.player.x - x0;
  assert(slowed < 175 * 0.8, "slowed distance=" + slowed);
});

check("ゲームオーバー: HP0で終了する", () => {
  const s = fresh();
  s.player.hp = 1;
  s.enemies.push({ kind: "dust", x: s.player.x, y: s.player.y, r: 13, hp: 100, speed: 0, dmg: 50, xp: 1, vx: 0, vy: 0 });
  s.spawnTimer = 99;
  G.step(dt);
  assert(s.over && !s.won);
});

check("勝利: 180秒で生存成功になる", () => {
  const s = fresh();
  s.t = 179.99; s.enemies = []; s.spawnTimer = 99;
  runSeconds(s, 0.1, {});
  assert(s.over && s.won);
});

check("AIプレイ: 60秒で討伐・分岐・ドラフトが回る", () => {
  const s = fresh("ai-1");
  runSeconds(s, 60, { move: aiMove, draft: aiDraft });
  console.log("  60s:", JSON.stringify({ t: Math.round(s.t), hp: Math.round(s.player.hp), kills: s.kills, level: s.level, splits: s.stats.splits, drafts: s.stats.drafts, vacuums: s.stats.vacuums }));
  assert(s.t >= 59 || s.over);
  assert(s.kills >= 25, "kills=" + s.kills);
  assert(s.stats.splits >= 3, "splits=" + s.stats.splits);
  assert(s.stats.drafts >= 2, "drafts=" + s.stats.drafts);
  assert(s.stats.vacuums >= 1);
});

check("AIプレイ: 180秒ランが最後まで進む（生存時間と進化を記録）", () => {
  const s = fresh("ai-2");
  runSeconds(s, 180, { move: aiMove, draft: aiDraft });
  console.log("  180s:", JSON.stringify({ t: Math.round(s.t), won: s.won, hp: Math.round(s.player.hp), kills: s.kills, level: s.level, splits: s.stats.splits, evolved: s.evolved, score: Math.floor(s.score) }));
  assert(s.over);
  assert(s.t >= 100, "survived=" + s.t);
});


check("盤配置: どのseedでも盤同士が重ならない", () => {
  for (const seed of ["cat", "dot-1", "a", "b", "c", "purr", "xyz"]) {
    const s = G.newGame(seed);
    for (let i = 0; i < 3; i++) for (let j = i + 1; j < 3; j++) {
      const d = Math.hypot(s.discs[i].x - s.discs[j].x, s.discs[i].y - s.discs[j].y);
      assert(d > 150, seed + " disc distance=" + d);
    }
  }
});

check("HTML必須要素", () => {
  for (const needle of ["ゴロゴロ回折譚", "Purrism", "スタート", "やり直す", "DVD-R", "build.json", "no-store"]) {
    assert(html.includes(needle), needle);
  }
});

console.log(`\nALL PASS (${passed} checks)`);
