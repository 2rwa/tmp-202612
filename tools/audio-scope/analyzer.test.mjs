import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { test } from 'node:test';

const binary = await readFile(new URL('./analyzer.wasm', import.meta.url));
const { instance, module } = await WebAssembly.instantiate(binary);
const w = instance.exports, n = w.frame_size();
const pcm = new Float32Array(w.memory.buffer, w.samples(), n);
const bins = new Float32Array(w.memory.buffer, w.magnitudes(), n / 2 + 1);
const rate = 48000;
const near = (actual, expected, limit) =>
  assert.ok(Math.abs(actual - expected) <= limit, actual + ' vs ' + expected);
function run(fn, length=n, hz=rate) {
  pcm.fill(0);
  for (let i=0;i<length;i++) pcm[i]=fn(i);
  assert.equal(w.analyze(length,hz),1);
  return [...new Float64Array(w.memory.buffer,w.results(),4)];
}
const tone = (hz,a=0.8,sr=rate) => i=>a*Math.sin(2*Math.PI*hz*i/sr);
test('real wasm, no host imports, fixed FFT size', () => {
  assert.deepEqual(WebAssembly.Module.imports(module),[]);
  assert.equal(n,4096);
});
test('bin-centered sine: RMS, peak, dominant frequency, centroid and amplitude', () => {
  const v=run(tone(1500));
  near(v[0],0.8/Math.sqrt(2),1e-7);
  near(v[1],0.8,1e-7);
  near(v[2],1500,0.001);
  near(v[3],1500,0.005);
  near(bins[128],0.8,1e-6);
});
test('440 Hz off-bin detected at 48 kHz and 44.1 kHz', () => {
  for (const sr of [48000,44100]) {
    const v=run(tone(440,0.8,sr),n,sr);
    near(v[0],0.8/Math.sqrt(2),0.003);
    near(v[1],0.8,0.0001); near(v[2],440,0.7); near(v[3],440,2);
  }
});
test('silence has zero level, no frequency', () => {
  assert.deepEqual(run(()=>0),[0,0,-1,-1]);
  assert.ok(bins.every(x=>x===0));
});
test('constant component excluded from frequency, not levels', () => {
  assert.deepEqual(run(()=>0.25),[0.25,0.25,-1,-1]);
});
test('deterministic uniform white noise', () => {
  let state=123456789;
  const v=run(()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return (state/2**32*2-1)*0.5;});
  near(v[0],0.5/Math.sqrt(3),0.012); near(v[1],0.5,0.005); near(v[3],12000,900);
});
test('short frame measures only available samples; bad arguments rejected', () => {
  const v=run(()=>0.5,5);
  near(v[0],0.5,0); near(v[1],0.5,0); assert.equal(v[2],-1);
  assert.equal(w.analyze(0,rate),0); assert.equal(w.analyze(n+1,rate),0);
  assert.equal(w.analyze(n,NaN),0); pcm[0]=NaN; assert.equal(w.analyze(n,rate),0);
});
