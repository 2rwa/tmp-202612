// Layer Nyan 回帰テスト: node regression.test.mjs
import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert";

const html = readFileSync(new URL("./index.html", import.meta.url), "utf8");
const script = html.match(/<script>([\s\S]*)<\/script>/)[1];
const sandbox = { console, module: { exports: {} }, window: undefined, document: undefined };
vm.runInNewContext(script, sandbox);
const G = sandbox.module.exports;

let passed = 0;
function check(name, fn) { fn(); passed++; console.log("PASS " + name); }
function run(s, sec, ai = false) {
  for (let i = 0; i < sec * 60 && !s.over; i++) { if (ai) G.aiInput(s); G.step(s, 1 / 60); }
  return s;
}

check("起動: 状態が作られスケジュールがある", () => {
  const s = G.newGame("cat");
  assert(s.schedule.length > 80, "schedule=" + s.schedule.length);
  assert(s.lockSlots === 5 && s.gauge === 100);
});

check("seed決定性: 同じseedで同じ出現、違うseedで変わる", () => {
  const a = G.newGame("cat").schedule.map(e => e.x.toFixed(1)).join(",");
  const b = G.newGame("cat").schedule.map(e => e.x.toFixed(1)).join(",");
  const c = G.newGame("purr-1").schedule.map(e => e.x.toFixed(1)).join(",");
  assert(a === b && a !== c);
});

check("層の撃ち分け: ショットは低層に当たらず前景に当たる", () => {
  const s = G.newGame("cat"); s.schedule = [];
  const bg = G.spawnEnemy(s, "bg", s.player.x); bg.y = s.player.y - 120; bg.riseAt = Infinity;
  run(s, 0.6);
  assert(!bg.dead && bg.hp === 1, "bg hp=" + bg.hp);
  const fg = G.spawnEnemy(s, "fg", s.player.x); fg.y = s.player.y - 120;
  run(s, 0.8);
  assert(fg.dead, "fg should die by shot");
});

check("ロックオン: 照準内の低層が順にロックされ倍率が付く", () => {
  const s = G.newGame("cat"); s.schedule = [];
  const es = [170, 225, 280].map(x => { const e = G.spawnEnemy(s, "bg", x); e.y = s.player.y - 150; e.vy = 0; e.riseAt = Infinity; return e; });
  s.player.x = 225;
  run(s, 0.6);
  assert(s.locks.length === 3, "locks=" + s.locks.length);
  const n = G.fireLasers(s);
  assert(n === 3);
  run(s, 2.5);
  assert(es.every(e => e.dead), "all locked enemies die");
  assert(s.stats.maxMult === 4, "maxMult=" + s.stats.maxMult); // x1,x2,x4
  assert(s.bestChain === 3);
});

check("ロック失効: 4秒撃たないと外れる", () => {
  const s = G.newGame("cat"); s.schedule = [];
  const e = G.spawnEnemy(s, "bg", s.player.x); e.y = s.player.y - 150; e.vy = 0; e.riseAt = Infinity;
  run(s, 0.3);
  assert(s.locks.length === 1);
  e.x = 30; // 照準外へ逃がして再ロックを防ぐ
  run(s, 4.2);
  assert(s.locks.length === 0 && !e.locked);
});

check("上昇: 低層の敵は時間で前景化し色分け対象になる", () => {
  const s = G.newGame("cat"); s.schedule = [];
  const e = G.spawnEnemy(s, "riser", 100); e.y = 200;
  assert(e.layer === "bg");
  run(s, 3.6);
  assert(e.layer === "fg");
});

check("ミサイル: 12発一斉発射、煙軌跡、両層に当たる、倍率なし", () => {
  const s = G.newGame("cat"); s.schedule = [];
  const bg = G.spawnEnemy(s, "bg", 180); bg.y = 220; bg.vy = 0; bg.riseAt = Infinity; bg.hp = 2;
  const fg = G.spawnEnemy(s, "fg", 300); fg.y = 220; fg.vy = 0; fg.hp = 2;
  assert(G.fireMissiles(s) === 12);
  assert(s.gauge === 0);
  let sawSmoke = false;
  for (let i = 0; i < 60 * 4 && !s.over; i++) { G.step(s, 1 / 60); if (s.smoke.length > 20) sawSmoke = true; }
  assert(sawSmoke, "smoke trail");
  assert(bg.dead && fg.dead, "both layers hit");
  assert(s.stats.missileKills >= 2);
  assert(s.stats.maxMult === 1, "missiles give no multiplier");
  assert(G.fireMissiles(s) === 0, "gauge empty blocks refire");
});

check("ゲージ充填: ロック撃破の体数で溜まる", () => {
  const s = G.newGame("cat"); s.schedule = []; s.gauge = 0;
  [180, 240, 300].forEach(x => { const e = G.spawnEnemy(s, "bg", x); e.y = s.player.y - 150; e.vy = 0; e.riseAt = Infinity; });
  run(s, 0.6); G.fireLasers(s); run(s, 2.5);
  assert(s.gauge > 25, "gauge=" + s.gauge);
});

check("被弾: 残機が減りロック枠は維持される", () => {
  const s = G.newGame("cat"); s.schedule = []; s.lockSlots = 7;
  s.ebullets.push({ x: s.player.x, y: s.player.y, vx: 0, vy: 0, r: 5 });
  run(s, 0.1);
  assert(s.lives === 2 && s.lockSlots === 7 && s.player.invuln > 0);
});

check("ゲームオーバー: 残機を使い切ると終了", () => {
  const s = G.newGame("cat"); s.schedule = []; s.lives = 0;
  s.ebullets.push({ x: s.player.x, y: s.player.y, vx: 0, vy: 0, r: 5 });
  run(s, 0.1);
  assert(s.over && !s.won);
});

check("ボス: 冷却器を壊すとコアが露出し、コア破壊で勝利", () => {
  const s = G.newGame("cat"); s.schedule = []; s.t = 150;
  s.bossSpawned=true; G.spawnBoss(s);
  const boss = s.boss;
  // 閉鎖中はショット無効
  s.bullets.push({ x: boss.x, y: boss.y, vx: 0, vy: 0, r: 4 });
  run(s, 0.1);
  assert(boss.hp === boss.maxhp, "closed core immune");
  // 冷却器をロックで壊す
  const coolers = s.enemies.filter(e => e.kind === "cooler");
  assert(coolers.length === 2);
  coolers.forEach(c => { c.hp = 3; });
  s.player.x = coolers[0].x; s.player.y = coolers[0].y + 150;
  run(s, 0.4);
  assert(s.locks.length >= 1, "cooler lockable");
  G.fireLasers(s); run(s, 2);
  assert(coolers[0].dead && boss.coreOpen > 0, "core opens");
  boss.hp = 2;
  s.bullets.push({ x: boss.x, y: boss.y, vx: 0, vy: 0, r: 4 });
  s.bullets.push({ x: boss.x, y: boss.y, vx: 0, vy: 0, r: 4 });
  run(s, 0.2);
  assert(s.won && s.over);
});

check("AIプレイ: 60秒でロック撃破とミサイルが回る", () => {
  const s = run(G.newGame("cat"), 60, true);
  console.log("  60s:", JSON.stringify({ t: Math.round(s.t), lives: s.lives, score: s.score, kills: s.kills, lockKills: s.stats.lockKills, bestChain: s.bestChain, maxMult: s.stats.maxMult, missiles: s.missilesFired }));
  assert(s.kills >= 15, "kills=" + s.kills);
  assert(s.stats.lockKills >= 5, "lockKills=" + s.stats.lockKills);
  assert(s.bestChain >= 3, "bestChain=" + s.bestChain);
});

check("AIプレイ: 200秒ランが最後まで進む（生存と到達を記録）", () => {
  const s = run(G.newGame("cat"), 210, true);
  console.log("  210s:", JSON.stringify({ t: Math.round(s.t), won: s.won, lives: s.lives, score: s.score, kills: s.kills, area: s.area, boss: s.bossSpawned }));
  assert(s.t > 60);
});

check("HTML必須要素", () => {
  for (const id of ["cv", "startBtn", "laserBtn", "missileBtn", "restartBtn", "score", "locks", "gauge", "buildInfo"])
    assert(html.includes('id="' + id + '"'), id);
  assert(html.includes('cache:"no-store"') || html.includes('cache: "no-store"'));
  assert(html.includes("pointerup"), "drag release fires laser");
});

console.log("\nALL PASS (" + passed + " checks)");
