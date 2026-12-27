// Draws the pictures Layout.dump wrote (<name>.json) into <name>.png with Chromium's canvas.
//   node tools/uiview/paint.mjs <images.json> <file.json>...
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
let chromium;
for (const p of ["playwright", "/opt/node22/lib/node_modules/playwright", "playwright-core"]) {
  try { ({ chromium } = require(p)); break; } catch {}
}
const root = path.resolve(import.meta.dirname, "../..");
const [imagesFile, ...files] = process.argv.slice(2);
const images = JSON.parse(fs.readFileSync(imagesFile, "utf8"));
const kit = path.join(root, "art/zespol/hud/_kit/fonts");
const mime = { png: "image/png", jpg: "image/jpeg", woff2: "font/woff2" };
const url = (f) => "http://ui.local/" + encodeURIComponent(path.resolve(f));
const face = (name, fam, w) => ["latin-ext", "latin"].map((p) =>
  `@font-face{font-family:${name};font-weight:400;src:url(${url(`${kit}/${fam}-${w}-${p}.woff2`)});unicode-range:${p === "latin" ? "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215" : "U+0100-02BA,U+1E00-1E9F"}}`).join("");
const html = `<style>${face("body400", "Inter", 400)}${face("body500", "Inter", 500)}${face("body700", "Inter", 700)}${face("display", "Merriweather", 900)}body{margin:0}</style>
<canvas id=c></canvas>${["body400","body500","body700","display"].map((f) => `<p style="font-family:${f}">aąłż</p>`).join("")}`;
const browser = await chromium.launch({ executablePath: "/usr/bin/google-chrome", args: ["--no-sandbox"] });
const page = await browser.newPage();
await page.route("**/*", (r) => {
  const u = new URL(r.request().url());
  if (u.hostname !== "ui.local") return r.abort();
  if (u.pathname === "/") return r.fulfill({ contentType: "text/html", body: html });
  const f = decodeURIComponent(u.pathname.slice(1));
  if (!fs.existsSync(f)) return r.fulfill({ status: 404, body: "" });
  r.fulfill({ contentType: mime[f.split(".").pop()] ?? "application/octet-stream", body: fs.readFileSync(f) });
});
page.on("pageerror", (e) => console.log("page error", e.message));
await page.goto("http://ui.local/");
await page.evaluate(() => document.fonts.ready);
await page.addScriptTag({ content: `
const cache = {};
function load(u){ return cache[u] ??= new Promise((ok)=>{ const i=new Image(); i.onload=()=>ok(i); i.onerror=()=>ok(null); i.src=u; }); }
const SX = {body400:.96,body500:.96,body700:.96,display:1}, EM = {body400:.927,body500:.927,body700:.927,display:1};
window.draw = async function(doc, urls){
  const c = document.getElementById("c"); c.width = doc.w; c.height = doc.h;
  let g = c.getContext("2d"); g.imageSmoothingQuality = "high";
  if (doc.back) { const b = await load(doc.back); if (b) { const k=Math.max(doc.w/b.width,doc.h/b.height); g.drawImage(b,(doc.w-b.width*k)/2,(doc.h-b.height*k)/2,b.width*k,b.height*k);} }
  else { const q=g.createLinearGradient(0,0,0,doc.h); q.addColorStop(0,"#7fa8c9"); q.addColorStop(.5,"#8c927f"); q.addColorStop(1,"#5c5a4c"); g.fillStyle=q; g.fillRect(0,0,doc.w,doc.h); }
  const ids = new Set(); (function w(l){ for (const n of l){ if(n.img) ids.add(n.img.id); if(n.k) w(n.k);} })(doc.tree);
  const im = {}; const missing = [];
  await Promise.all([...ids].map(async (id)=>{ im[id] = urls[id] ? await load(urls[id]) : null; if(!im[id]) missing.push(id); }));
  function rr(g,x,y,w,h,r){ g.beginPath(); if(r>0) g.roundRect(x,y,w,h,r); else g.rect(x,y,w,h); }
  function rgba(h,a){ const n=parseInt(h.slice(1),16); return "rgba("+(n>>16)+","+((n>>8)&255)+","+(n&255)+","+a+")"; }
  function mul(a,b){ const x=parseInt(a.slice(1),16),y=parseInt(b.slice(1),16); const m=(s)=>Math.round(((x>>s)&255)*((y>>s)&255)/255); return "#"+((1<<24)|(m(16)<<16)|(m(8)<<8)|m(0)).toString(16).slice(1); }
  function at(list,t,f){ if(t<=list[0][0]) return list[0][1]; for(let i=1;i<list.length;i++) if(t<=list[i][0]){ const [a,va]=list[i-1],[b,vb]=list[i]; const k=b>a?(t-a)/(b-a):1; return f(va,vb,k);} return list.at(-1)[1]; }
  const lerpN=(a,b,k)=>a+(b-a)*k, lerpC=(a,b,k)=>{ const x=parseInt(a.slice(1),16),y=parseInt(b.slice(1),16); const m=(s)=>Math.round(lerpN((x>>s)&255,(y>>s)&255,k)); return "#"+((1<<24)|(m(16)<<16)|(m(8)<<8)|m(0)).toString(16).slice(1); };
  function grad(g,gr,x,y,w,h,base,alpha){
    const r=gr.r*Math.PI/180, cx=x+w/2+gr.ox*w, cy=y+h/2+gr.oy*h; const L=Math.abs(w*Math.cos(r))+Math.abs(h*Math.sin(r));
    const q=g.createLinearGradient(cx-Math.cos(r)*L/2,cy-Math.sin(r)*L/2,cx+Math.cos(r)*L/2,cy+Math.sin(r)*L/2);
    const ts=new Set([0,1,...gr.c.map(k=>k[0]),...gr.a.map(k=>k[0])]);
    for(const t of [...ts].sort((a,b)=>a-b)) q.addColorStop(Math.min(1,Math.max(0,t)), rgba(mul(base,at(gr.c,t,lerpC)), alpha*at(gr.a,t,lerpN)));
    return q;
  }
  function picture(n){
    const p=n.img, src=im[p.id]; const w=Math.max(1,Math.ceil(n.w)), h=Math.max(1,Math.ceil(n.h));
    const o=new OffscreenCanvas(w,h), q=o.getContext("2d"); q.imageSmoothingQuality="high";
    if(!src){ return null; }
    const sx=p.rx, sy=p.ry, sw=p.rw||src.width-p.rx, sh=p.rh||src.height-p.ry;
    if(p.m==="Fit"||p.m==="Crop"){ const k=(p.m==="Fit"?Math.min:Math.max)(w/sw,h/sh); q.drawImage(src,sx,sy,sw,sh,(w-sw*k)/2,(h-sh*k)/2,sw*k,sh*k); }
    else if(p.m==="Slice"){ const [a,b,c2,d,k]=p.sl; let L=a*k,T=b*k,R=(sw-c2)*k,B=(sh-d)*k; const f=Math.min(1,w/(L+R||1),h/(T+B||1)); L*=f;T*=f;R*=f;B*=f;
      const X=[0,a,c2,sw],Y=[0,b,d,sh],DX=[0,L,w-R,w],DY=[0,T,h-B,h];
      for(let i=0;i<3;i++)for(let j=0;j<3;j++){ const ww=X[i+1]-X[i],hh=Y[j+1]-Y[j],dw=DX[i+1]-DX[i],dh=DY[j+1]-DY[j]; if(ww>0&&hh>0&&dw>0&&dh>0) q.drawImage(src,sx+X[i],sy+Y[j],ww,hh,DX[i],DY[j],dw,dh); } }
    else if(p.m==="Tile"){ const [tw,th]=p.tile; for(let x=0;x<w;x+=Math.max(2,tw))for(let y=0;y<h;y+=Math.max(2,th)) q.drawImage(src,sx,sy,sw,sh,x,y,tw,th); }
    else q.drawImage(src,sx,sy,sw,sh,0,0,w,h);
    if(p.c!=="#ffffff"){ q.globalCompositeOperation="multiply"; q.fillStyle=p.c; const keep=new OffscreenCanvas(w,h); keep.getContext("2d").drawImage(o,0,0); q.fillRect(0,0,w,h); q.globalCompositeOperation="destination-in"; q.drawImage(keep,0,0); }
    if(n.grad){ const keep=new OffscreenCanvas(w,h); keep.getContext("2d").drawImage(o,0,0); q.globalCompositeOperation="multiply"; q.fillStyle=grad(q,{...n.grad,a:[[0,1],[1,1]]},0,0,w,h,"#ffffff",1); q.fillRect(0,0,w,h); q.globalCompositeOperation="destination-in"; q.drawImage(keep,0,0); q.fillStyle=grad(q,{...n.grad,c:[[0,"#ffffff"],[1,"#ffffff"]]},0,0,w,h,"#ffffff",1); q.fillRect(0,0,w,h); }
    return o;
  }
  function node(g,n){
    g.save();
    if(n.rot){ const cx=n.x+n.w/2, cy=n.y+n.h/2; g.translate(cx,cy); g.rotate(n.rot*Math.PI/180); g.translate(-cx,-cy); }
    if(n.group!==undefined && n.group<1){ const o=new OffscreenCanvas(doc.w,doc.h), q=o.getContext("2d"); q.setTransform(g.getTransform()); body(q,n); g.setTransform(1,0,0,1,0,0); g.globalAlpha=n.group; g.drawImage(o,0,0); }
    else body(g,n);
    g.restore();
  }
  function body(g,n){
    const {x,y,w,h}=n, r=n.r||0;
    if(n.bg){ rr(g,x,y,w,h,r); g.fillStyle=n.grad?grad(g,n.grad,x,y,w,h,n.bg,n.ba):rgba(n.bg,n.ba); g.fill(); if(n.border){ g.strokeStyle=n.border[1]; g.lineWidth=n.border[0]; g.strokeRect(x-.5,y-.5,w+1,h+1);} }
    if(n.vp){ g.save(); rr(g,x,y,w,h,r); g.clip(); const k=Math.min(w,h*.6)/2, cx=x+w/2; g.fillStyle="rgba(150,160,185,.45)"; g.beginPath(); g.ellipse(cx,y+h*.24,k*.3,h*.1,0,0,7); g.fill(); g.beginPath(); g.roundRect(cx-k*.45,y+h*.36,k*.9,h*.32,k*.15); g.fill(); g.beginPath(); g.roundRect(cx-k*.4,y+h*.69,k*.36,h*.26,4); g.roundRect(cx+k*.04,y+h*.69,k*.36,h*.26,4); g.fill(); g.restore(); }
    if(n.img && w>0 && h>0){ const o=picture(n); if(o){ g.save(); if(r>0){ rr(g,x,y,w,h,r); g.clip(); } g.globalAlpha*=n.img.a; g.drawImage(o,x,y,w,h); g.restore(); } else { g.save(); g.strokeStyle="#ff00ff"; g.setLineDash([3,3]); g.strokeRect(x+.5,y+.5,w-1,h-1); g.restore(); } }
    for(const s of n.st||[]){ const d=s.p==="Inner"?-s.t/2:s.p==="Center"?0:s.t/2; g.lineWidth=s.t; rr(g,x-d,y-d,w+2*d,h+2*d,r>0?Math.max(0,r+d):0); g.strokeStyle=s.grad?grad(g,s.grad,x,y,w,h,s.c,s.a):rgba(s.c,s.a); g.stroke(); }
    if(n.tx){ g.save(); g.textBaseline="alphabetic"; g.lineJoin="round";
      for(const pass of n.tx.st?[0,1]:[1]) for(const l of n.tx.l){ g.save(); const em=l.z*EM[l.f]; g.font=(l.i?"italic ":"")+em+"px "+l.f+", 'DejaVu Sans', 'Noto Sans Symbols2', sans-serif"; g.translate(l.x,l.y+em*.36); g.scale(SX[l.f],1);
        const a=(l.a??1)*n.tx.a;
        if(pass===0){ g.lineWidth=n.tx.st.t*2; g.strokeStyle=rgba(n.tx.st.c,n.tx.st.a*n.tx.a); g.strokeText(l.t,0,0); }
        else { g.fillStyle=n.grad&&!n.bg?grad(g,n.grad,x-l.x,y-l.y,w,h,/^#/.test(l.c)?l.c:"#ffffff",a):/^#/.test(l.c)?rgba(l.c,a):l.c; g.fillText(l.t,0,0); const m=g.measureText(l.t).width; if(l.s) g.fillRect(0,-em*.3,m,Math.max(1,em*.07)); if(l.u) g.fillRect(0,em*.12,m,Math.max(1,em*.07)); }
        g.restore(); } g.restore(); }
    if(n.k){ if(n.clip){ g.save(); g.beginPath(); g.rect(x,y,w,h); g.clip(); } for(const c of n.k) node(g,c); if(n.clip) g.restore(); }
    if(n.bar){ const [t,a,b,c,al]=n.bar; g.fillStyle=rgba(c,al); rr(g,x+w-t,y+a*h,t,b*h,t/2); g.fill(); }
  }
  for(const n of doc.tree) node(g,n);
  return missing;
};` });
for (const f of files) {
  if (!fs.existsSync(f)) { console.log("no file", f); continue; }
  const doc = JSON.parse(fs.readFileSync(f, "utf8"));
  if (doc.back) doc.back = url(doc.back);
  await page.setViewportSize({ width: doc.w, height: doc.h });
  const urls = Object.fromEntries(Object.entries(images).map(([id, p]) => [id, url(path.resolve(root, p))]));
  const missing = await page.evaluate(([d, u]) => window.draw(d, u), [doc, urls]);
  const data = await page.evaluate(() => document.getElementById("c").toDataURL("image/png"));
  fs.writeFileSync(f.replace(/\.json$/, ".png"), Buffer.from(data.split(",")[1], "base64"));
  console.log(path.basename(f), missing.length ? "missing images: " + missing.join(" ") : "ok");
}
await browser.close();
