const $ = id => document.getElementById(id);
let wasm, pcm, bins, data, rate, title, ctxAudio, version = 0, latest;
const fmt = x => x < 0 ? '—' : x.toFixed(2) + ' Hz';
function status(message, error=false) {
  $('status').textContent=message;
  $('status').classList.toggle('bad',error);
}
const tone = () => {
  const x=new Float32Array(48000);
  for(let i=0;i<x.length;i++) x[i]=0.8*Math.sin(2*Math.PI*440*i/48000);
  return x;
};
function setSource(channels, hz, name) {
  data=channels; rate=hz; title=name;
  $('channel').replaceChildren(...data.map((_,i)=>new Option('CH '+(i+1),i)));
  $('channel').disabled=data.length<2;
  $('pos').max=Math.max(0,data[0].length-pcm.length);
  $('pos').value=0; $('pos').disabled=+$('pos').max===0;
  render();
}
function render() {
  const source=data[+$('channel').value], start=+$('pos').value;
  const frame=source.subarray(start,start+pcm.length);
  pcm.fill(0); pcm.set(frame);
  if(!wasm.analyze(frame.length,rate)) {status('この区間は解析できません。',true);return;}
  const [r,p,f,c]=new Float64Array(wasm.memory.buffer,wasm.results(),4);
  $('rms').textContent=r.toFixed(5); $('peak').textContent=p.toFixed(5);
  $('dominant').textContent=fmt(f); $('centroid').textContent=fmt(c);
  $('detail').textContent=title+' · '+rate.toLocaleString('ja-JP')+' Hz · '+frame.length+' サンプル · '+(1000*start/rate).toFixed(1)+' ms から';
  latest={frame,p,f}; draw();
  status('Wasm 解析完了');
}
function graph(id, labels, maxY, minY) {
  const canvas=$(id), dpr=devicePixelRatio||1, w=canvas.clientWidth, h=canvas.clientHeight;
  canvas.width=Math.round(w*dpr); canvas.height=Math.round(h*dpr);
  const g=canvas.getContext('2d');g.scale(dpr,dpr);
  const L=48,T=13,W=Math.max(1,w-L-14),H=h-39;
  const X=x=>L+x*W, Y=y=>T+(maxY-y)*H/(maxY-minY);
  g.font='11px system-ui';g.fillStyle='#a9bdd1';g.strokeStyle='#263d56';g.lineWidth=1;
  for(let i=0;i<=4;i++){
    const y=T+i*H/4; g.beginPath();g.moveTo(L,y);g.lineTo(L+W,y);g.stroke();
    const v=maxY-i*(maxY-minY)/4;
    g.fillText(id==='wave'?v.toFixed(2):String(Math.round(v)),5,y+3);
  }
  labels.forEach(([x,label])=>{
    g.textAlign=x===0?'left':x===1?'right':'center';
    g.fillText(label,X(x),h-8);
  });
  g.save();g.beginPath();g.rect(L,T,W,H);g.clip();
  return {g,X,Y};
}
function draw() {
  if(!latest)return;
  const {frame,p,f}=latest, ms=(frame.length-1)*1000/rate;
  let {g,X,Y}=graph('wave',[[0,'0 ms'],[0.5,(ms/2).toFixed(1)+' ms'],[1,ms.toFixed(1)+' ms']],Math.max(1,p),-Math.max(1,p));
  g.beginPath();g.strokeStyle='#72e9c6';g.lineWidth=1.25;
  for(let i=0;i<frame.length;i++){const x=X(i/Math.max(1,frame.length-1)),y=Y(frame[i]);if(i===0)g.moveTo(x,y);else g.lineTo(x,y);}
  if(frame.length===1)g.lineTo(X(1),Y(frame[0]));
  g.stroke();g.restore();
  const hi=rate/2, lo=Math.min(20,hi/4), toX=hz=>Math.log(hz/lo)/Math.log(hi/lo);
  const labels=[[0,lo.toFixed(0)+' Hz'],[1,(hi/1000).toFixed(1)+' kHz']];
  for (const hz of [100,1000,10000]) if(hz>lo&&hz<hi && toX(hz)<0.89)labels.push([toX(hz),hz>=1000?hz/1000+' kHz':hz+' Hz']);
  const b=graph('spectrum',labels,0,-100); g=b.g; X=b.X; Y=b.Y;
  g.beginPath();g.strokeStyle='#88b7ff';g.lineWidth=1.5;
  let first=true;
  for(let k=1;k<bins.length;k++){
    const hz=k*rate/pcm.length;if(hz<lo)continue;
    const db=Math.max(-100,20*Math.log10(bins[k]||1e-12));
    if(first){g.moveTo(X(toX(hz)),Y(db));first=false;}else g.lineTo(X(toX(hz)),Y(db));
  }
  g.stroke();
  if(f>=lo&&f<=hi){
    const x=X(toX(f));g.beginPath();g.setLineDash([4,3]);g.strokeStyle='#72e9c6';g.moveTo(x,Y(0));g.lineTo(x,Y(-100));g.stroke();
  }
  g.restore();
}
$('demo').onclick=()=>{version++;$('file').value='';setSource([tone()],48000,'内蔵正弦波 440 Hz / 振幅 0.8');};
$('pos').oninput=()=>render();
$('channel').onchange=()=>render();
$('file').onchange=async()=>{
  const file=$('file').files[0]; if(!file)return;
  const token=++version;
  if(file.size>32*1024*1024){status('32 MiB 以下の音声ファイルを選んでください。',true);return;}
  status('音声をデコード中…');
  try {
    const Audio=window.AudioContext||window.webkitAudioContext;
    ctxAudio ||= new Audio();
    const decoded=await ctxAudio.decodeAudioData(await file.arrayBuffer());
    if(token!==version)return;
    if(decoded.length===0)throw Error('empty buffer');
    setSource(Array.from({length:decoded.numberOfChannels},(_,i)=>decoded.getChannelData(i)),decoded.sampleRate,file.name);
  } catch { if(token===version)status('このファイルをデコードできません。WAVなど別形式を試してください。',true); }
};
new ResizeObserver(draw).observe($('wave'));
try {
  const response=await fetch('./analyzer.wasm');
  if(!response.ok)throw Error('HTTP '+response.status);
  const bytes=await response.arrayBuffer();
  const {instance}=await WebAssembly.instantiate(bytes);
  wasm=instance.exports;
  const n=wasm.frame_size();
  pcm=new Float32Array(wasm.memory.buffer,wasm.samples(),n);
  bins=new Float32Array(wasm.memory.buffer,wasm.magnitudes(),n/2+1);
  $('demo').disabled=$('file').disabled=false;
  status('Wasm 読み込み済み（'+bytes.byteLength.toLocaleString('ja-JP')+' bytes）');
} catch(error) {status('Wasm を読み込めません: '+error.message,true);}
