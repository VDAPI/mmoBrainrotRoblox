// Frame C: gauge arcs around the portrait. 1 unit = 1 px at 1:1.
const CX=57, CY=57, A=114;               // arcs run from -A to +A degrees, 0 = top
const LIFE=[53.2,38.2], MANA=[36.6,31.2], PR=29.5;
const MAXR=232;                         // right edge cap; +3 px of red glow on the left = 235 in total
const P='../_wspolne/';
const rad=a=>a*Math.PI/180;
const pt=(r,a,cx=CX,cy=CY)=>[cx+r*Math.sin(rad(a)),cy-r*Math.cos(rad(a))].map(v=>v.toFixed(2)).join(' ');
function band([ro,ri],a0,a1,cx=CX,cy=CY){ if(a1-a0<.05) return ''; const l=a1-a0>180?1:0;
  return `M${pt(ro,a0,cx,cy)}A${ro} ${ro} 0 ${l} 1 ${pt(ro,a1,cx,cy)}L${pt(ri,a1,cx,cy)}A${ri} ${ri} 0 ${l} 0 ${pt(ri,a0,cx,cy)}Z`; }
const arc=(r,a0,a1,cx=CX,cy=CY)=>`M${pt(r,a0,cx,cy)}A${r} ${r} 0 ${a1-a0>180?1:0} 1 ${pt(r,a1,cx,cy)}`;
const cv=document.createElement('canvas').getContext('2d');
const tw=(s,f)=>{cv.font=f;return cv.measureText(s).width};
const nf=n=>String(n).replace(/\B(?=(\d{3})+$)/g,'\u00a0');
let uid=0;

function defs(k){ const rg=(id,[ro,ri],stops)=>`<radialGradient id="${id}${k}" gradientUnits="userSpaceOnUse" cx="${CX}" cy="${CY}" r="${ro}">`+
  stops.map(([t,c])=>`<stop offset="${(ri+(ro-ri)*t)/ro}" stop-color="${c}"/>`).join('')+'</radialGradient>';
  const lg=(id,...s)=>`<linearGradient id="${id}${k}" x1="0" y1="0" x2="0" y2="1">`+s.map(([o,c])=>`<stop offset="${o}" stop-color="${c}"/>`).join('')+'</linearGradient>';
  return '<defs>'+
  rg('life',LIFE,[[0,'#6d0f10'],[.25,'#a91c1a'],[.62,'#d23329'],[.82,'#ef5a47'],[1,'#b3241d']])+
  rg('shield',LIFE,[[0,'#8fa3b8'],[.4,'#dbe7f1'],[.8,'#ffffff'],[1,'#b9cadb']])+
  rg('track',LIFE,[[0,'#2a1216'],[.5,'#1d0c10'],[1,'#0c0507']])+
  rg('trackL',LIFE,[[0,'#571016'],[.5,'#430b10'],[1,'#240508']])+
  rg('mana',MANA,[[0,'#1c4fa8'],[.5,'#3f86ec'],[.8,'#7fb6ff'],[1,'#3a78d6']])+
  rg('ener',MANA,[[0,'#9a6410'],[.5,'#e0a52c'],[.8,'#ffd975'],[1,'#c88b1e']])+
  rg('mt',MANA,[[0,'#121a2b'],[1,'#080c16']])+
  lg('steel',[0,'#4b5a76'],[.45,'#27324a'],[1,'#141b2b'])+
  lg('brass',[0,'#f3d794'],[.5,'#b98a41'],[1,'#74501f'])+
  lg('red',[0,'#ff9a86'],[.5,'#e23b2d'],[1,'#8f1a14'])+
  lg('cloth',[0,'#33466f'],[.5,'#253455'],[1,'#18223c'])+
  lg('plate',[0,'#10172a'],[1,'#1b2540'])+
  lg('gold',[0,'#fff0bd'],[.5,'#e3b65c'],[1,'#a97a2e'])+
  `<linearGradient id="fold${k}"><stop offset="0" stop-color="#050912" stop-opacity=".85"/><stop offset="1" stop-color="#050912" stop-opacity="0"/></linearGradient>`+
  `<radialGradient id="vig${k}"><stop offset=".78" stop-color="#0a0d16" stop-opacity="0"/><stop offset="1" stop-color="#0a0d16" stop-opacity=".75"/></radialGradient>`+
  `<radialGradient id="vigr${k}"><stop offset=".6" stop-color="#c01612" stop-opacity="0"/><stop offset="1" stop-color="#d01a14" stop-opacity=".62"/></radialGradient>`+
  `<radialGradient id="halo${k}"><stop offset=".93" stop-color="#ff2a1c" stop-opacity=".8"/><stop offset="1" stop-color="#ff2a1c" stop-opacity="0"/></radialGradient>`+
  `<clipPath id="pc${k}"><circle cx="${CX}" cy="${CY}" r="${PR}"/></clipPath></defs>`; }

// round satellite: dark lip, brass ring, steel face
const chip=(k,x,y,r,rim='brass')=>`<circle cx="${x}" cy="${y+.9}" r="${r+.6}" fill="#04070e" opacity=".55"/><circle cx="${x}" cy="${y}" r="${r}" fill="#0b101c"/>
 <circle cx="${x}" cy="${y}" r="${r-1.7}" fill="url(#steel${k})" stroke="url(#${rim}${k})" stroke-width="1.7"/>`;

function pvp(k,x,y,on){ const f=on?'#c5302a':'#3f7fc4', d=on?'#7c1613':'#224a80';
 return chip(k,x,y,16)+`<g transform="translate(${x} ${y+.4})"><path d="M0-10.2C3-8 6-7.4 8.8-7.4V-1C8.8 5 4.6 8.7 0 10.6C-4.6 8.7-8.8 5-8.8-1V-7.4C-6-7.4-3-8 0-10.2Z" fill="${d}" stroke="#dfe7f2" stroke-width="1.3" stroke-linejoin="round"/>
 <path d="M0-9C2.8-7-5.6-6.3 0-6.3Z" fill="none"/><path d="M0-8.9V9.2C-4-7.6-7.8 4.3-7.8-1V-6.4C-5.4-6.5-2.6-7.1 0-8.9Z" fill="none"/><path d="M0-8.8C2.7-7 5.3-6.5 7.8-6.4V-1C7.8 4.4 4 7.6 0 9.3Z" fill="${f}"/>
 ${on?CROSSED:SINGLE}</g>`; }
// PvP on: two crossed swords, points up. PvP off: one sword at rest, point down.
const CROSSED=`<g stroke="#0a1322" stroke-width="3.6" stroke-linecap="round"><path d="M-4.2-4.3L4.2 4.6M4.2-4.3L-4.2 4.6"/></g><g stroke="#f4f7fb" stroke-width="1.7" stroke-linecap="round"><path d="M-4.2-4.3L4.2 4.6M4.2-4.3L-4.2 4.6"/></g>
 <g stroke="#f0c96f" stroke-width="1.5" stroke-linecap="round"><path d="M1.6 4.9L4.7 2M-1.6 4.9L-4.7 2"/></g>`;
const SINGLE=`<path d="M-1.7-2.6H1.7V4.6L0 7.4L-1.7 4.6Z" fill="#f4f7fb" stroke="#0a1322" stroke-width="2" paint-order="stroke" stroke-linejoin="round"/><path d="M0-2V6" stroke="#9fb2c9" stroke-width=".7"/>
 <g stroke-linecap="round"><path d="M-4.4-3H4.4M0-3V-6.6" stroke="#0a1322" stroke-width="3.8"/><path d="M-4.4-3H4.4M0-3V-6.6" stroke="#f0c96f" stroke-width="1.9"/></g>`;

function auto(k,x,y,on){ const c=on?'#ffdf8d':'#c9d2e2'; const R=8.2, cy=y-2.6;
 const ar=a0=>`<path d="${arc(R,a0,a0+128,x,cy)}" fill="none" stroke="${c}" stroke-width="2.5"/><path d="M0-4.4L6.2 0L0 4.4Z" fill="${c}" transform="translate(${pt(R,a0+126,x,cy)}) rotate(${a0+126})"/>`;
 return chip(k,x,y,18)+(on?`<circle cx="${x}" cy="${y}" r="14.6" fill="#5c4110" opacity=".75"/>`:'')+ar(-62)+ar(118)+[-5.4,0,5.4].map((d,i)=>`<circle cx="${x+d}" cy="${y+11.2-(d?0.9:0)}" r="1.75" fill="${on&&i<2?'#ffd25e':'#0a0f1b'}" stroke="${c}" stroke-width=".7"/>`).join(''); }

function pet(k,x,y,p){ const r=22, a=360*p.pd;
 return `<path d="M${x-4.5} 69h9v7h-9z" fill="#0b101c"/><path d="M${x-2.6} 69h5.2v7h-5.2z" fill="url(#brass${k})"/>
 <circle cx="${x}" cy="${y+.9}" r="${r+.6}" fill="#04070e" opacity=".55"/><circle cx="${x}" cy="${y}" r="${r}" fill="#0b101c"/>
 <circle cx="${x}" cy="${y}" r="${r-1.1}" fill="none" stroke="url(#brass${k})" stroke-width="1.3"/>
 <circle cx="${x}" cy="${y}" r="18.6" fill="none" stroke="#1d1733" stroke-width="3.2"/><path d="${arc(18.6,0,a,x,y)}" fill="none" stroke="#a98bff" stroke-width="3.2"/>
 <circle cx="${x}" cy="${y}" r="16.6" fill="#5d7391"/><circle cx="${x}" cy="${y-5}" r="11" fill="#8fa6c2" opacity=".55"/>
 <clipPath id="pet${k}"><circle cx="${x}" cy="${y}" r="16.6"/></clipPath><image href="${P+p.img}" x="${x-16+(p.dx||0)}" y="${y-15}" width="33" height="33" clip-path="url(#pet${k})"/>
 <circle cx="${x}" cy="${y}" r="16.6" fill="none" stroke="#0b101c" stroke-width="1"/>
 ${chip(k,x+17,y+13,[9,10.6,12.6][String(p.lv).length-1])}<text x="${x+17}" y="${y+17.4}" class="n" font-size="${p.lv>9?12:12.5}" ${p.lv>99?'letter-spacing="-.5"':''} text-anchor="middle" fill="#fff">${p.lv}</text>`; }

function frame(o,scale,layer){ const k='_'+(uid++); const low=o.hp/o.max<=.3;
 const NX=127, room=MAXR-12-NX;
 let fs=14, nick=o.nick; const nwid=()=>tw(nick,`700 ${fs}px Merriweather`);
 while(nwid()>room&&fs>12) fs-=.5;
 if(nwid()>room){ let n=o.nick.length; do nick=o.nick.slice(0,--n)+'\u2026'; while(nwid()>room); }
 const end=NX+nwid();
 const cur=nf(o.hp), rest='\u00a0/\u00a0'+nf(o.max), TX=116;
 let hs=16.5, rs=12, c1, c2;          // numbers shrink only if they would push the plate past the cap
 for(;;){ c1=tw(cur,`800 ${hs}px "Open Sans"`); c2=tw(rest,`700 ${rs}px "Open Sans"`); if(TX+c1+c2+6<=MAXR-3||hs<=13) break; hs-=.5; }
 const tabR=Math.max(TX+c1+c2+6,196);
 const rib=Math.min(MAXR,Math.max(end+12,tabR+3)); const W=Math.ceil(rib), H=120;
 const vx=o.pet?169:124, vy=77;       // VIP plate hangs right of the pet, or in its place
 const tot=Math.max(o.max,o.hp+(o.sh||0)), ang=v=>-A+2*A*Math.min(1,v/tot), aH=ang(o.hp), aS=ang(o.hp+(o.sh||0));
 const mA=-A+2*A*o.mp/o.mmax, en=o.res==='energy';
 const ribY=9, rh=24;
 const tail=5;
 const ribbon=`M80 ${ribY}H${rib-1}l${-tail-1} ${rh/2}l${tail+1} ${rh/2}H80Z`;
 const tab=`M90 30H${tabR}V63q0 7-7 7H90Z`;
 const ticks=[.25,.5,.75].map(f=>{const a=-A+2*A*f;return `<path d="M${pt(LIFE[0],a)}L${pt(LIFE[1],a)}" stroke="#14060a" stroke-width="${f==.5?1.5:1}" opacity=".6"/>`}).join('');
 const tip=(b,a,c,w)=>a<A-.5&&a>-A+1?`<path d="M${pt(b[0]+.3,a)}L${pt(b[1]-.3,a)}" stroke="${c}" stroke-width="${w}"/>`:'';
 const rim=low?'red':'brass';
 const s=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W*scale}" height="${H*scale}" data-w="${W}" style="overflow:visible">${defs(k)}
 <path d="${tab}" transform="translate(0 1.4)" fill="#04070e" opacity=".5"/><path d="${tab}" fill="url(#plate${k})" stroke="#070b15" stroke-width="2.4"/><path d="M90 31.5H${tabR-1}V63q0 6-6 6H90" fill="none" stroke="url(#${rim}${k})" stroke-width="1.1"/>
 ${o.pet?pet(k,137,96,o.pet):''}
 ${o.vip?`<path d="M${vx+5} 69h3.4v9h-3.4zM${vx+19.6} 69h3.4v9h-3.4z" fill="url(#brass${k})" stroke="#0b101c" stroke-width="1"/><rect x="${vx-.6}" y="${vy+.6}" width="29.2" height="17" rx="4" fill="#04070e" opacity=".55"/><rect x="${vx}" y="${vy}" width="28" height="16" rx="3.5" fill="url(#gold${k})" stroke="#2a1c08" stroke-width="1.2"/><text x="${vx+14}" y="${vy+12.4}" class="n" font-size="12" text-anchor="middle" fill="#2d1c04">VIP</text>`:''}
 <path d="${ribbon}" transform="translate(0 1.4)" fill="#04070e" opacity=".5"/><path d="${ribbon}" fill="url(#cloth${k})" stroke="#0a1020" stroke-width="1.6" stroke-linejoin="round"/>
 <path d="M80 ${ribY+2.4}H${rib-4}M80 ${ribY+rh-2.4}H${rib-4}" stroke="#d9ae5c" stroke-width="1.1"/><rect x="96" y="${ribY+.8}" width="30" height="${rh-1.6}" fill="url(#fold${k})"/>
 <text x="${NX}" y="${ribY+rh/2+fs*.35}" class="m" font-size="${fs}" fill="#fff3d6" stroke="#0a1020" stroke-width="1.6" paint-order="stroke" stroke-linejoin="round">${nick}</text>
 <text x="${TX}" y="49.4" class="n" font-size="${hs}" fill="${low?'#ff9c8c':'#fff'}">${cur}<tspan font-size="${rs}" style="font-weight:700" fill="${low?'#e2a59c':'#c9cfdd'}">${rest}</tspan></text>
 <text x="${TX}" y="64.4" class="n" font-size="12.5" font-weight="700" fill="${en?'#ffd372':'#9cc7ff'}">${nf(o.mp)}<tspan fill="${en?'#c9a45a':'#7fa3d6'}">\u00a0/\u00a0${nf(o.mmax)}</tspan></text>
 ${low?`<circle cx="${CX}" cy="${CY}" r="60" fill="url(#halo${k})"/>`:''}
 <circle cx="${CX}" cy="${CY+1.2}" r="57" fill="#04070e" opacity=".5"/><circle cx="${CX}" cy="${CY}" r="56.6" fill="#0a0f1b"/>
 <circle cx="${CX}" cy="${CY}" r="55" fill="url(#steel${k})" stroke="url(#${rim}${k})" stroke-width="1.8"/>
 <path d="${band([LIFE[0]+1,MANA[1]-1],-A-1.4,A+1.4)}" fill="#070a13"/>
 <path d="${band(LIFE,-A,A)}" fill="url(#${low?'trackL':'track'}${k})"/>
 ${o.sh?`<path d="${band(LIFE,aH,aS)}" fill="url(#shield${k})"/>`:''}
 <path d="${band(LIFE,-A,aH)}" fill="url(#life${k})"/>${ticks}${tip(LIFE,aH,o.sh?'#7d1310':'#ffe9d2',2)}
 <path d="${band(MANA,-A,A)}" fill="url(#mt${k})"/><path d="${band(MANA,-A,mA)}" fill="url(#${en?'ener':'mana'}${k})"/>${tip(MANA,mA,'#fff',1.4)}
 <image href="portret.png" x="${CX-PR}" y="${CY-PR}" width="${2*PR}" height="${2*PR}" clip-path="url(#pc${k})" preserveAspectRatio="none"/>
 <circle cx="${CX}" cy="${CY}" r="${PR}" fill="url(#${low?'vigr':'vig'}${k})"/><circle cx="${CX}" cy="${CY}" r="${PR}" fill="none" stroke="url(#${rim}${k})" stroke-width="1.4"/>
 ${pvp(k,21,93.5,o.pvp)}${auto(k,92,94,o.auto)}
 ${chip(k,57,106,13)}<image href="${P}klasa_${o.cls}.png" x="44.6" y="93.6" width="24.8" height="24.8"/>
 ${chip(k,112.4,21,12.2)}<text x="112.4" y="${25.6}" class="n" font-size="${o.lv>99?12:13.5}" text-anchor="middle" fill="#ffe3a0" ${o.lv>99?'letter-spacing="-.4"':''}>${o.lv}</text>
 </svg>`; return s; }
const DRAGON={img:'pet_dragon_b.png',lv:3,pd:.4}, FOX={img:'pet_fox_b.png',lv:7,pd:.3,dx:-1}, WOLF={img:'pet_s2_duskwolf.png',lv:12,pd:.85};
const S={ zwykly:{nick:'Boo',lv:3,cls:'cleric',hp:317,max:317,res:'mana',mp:170,mmax:170,pvp:0,auto:1,pet:DRAGON},
 low:{nick:'Borzywoj',lv:42,cls:'warrior',hp:386,max:2194,res:'energy',mp:64,mmax:100,pvp:1,auto:0,pet:FOX},
 tarcza:{nick:'VDaPi',lv:70,cls:'cleric',hp:1480,max:2194,sh:420,res:'mana',mp:96,mmax:170,pvp:0,auto:0,pet:WOLF},
 bez:{nick:'Mirela',lv:8,cls:'hunter',hp:317,max:317,res:'energy',mp:100,mmax:100,pvp:0,auto:0},
 dlugi:{nick:'KrólZygfrydZPółnocy1',vip:1,lv:100,cls:'mage',hp:11240,max:12480,res:'mana',mp:1310,mmax:1640,pvp:1,auto:1,pet:DRAGON}};

// Atlas 4 x 256: disc, white life arc (tinted in game), white mana arc, small parts.
function atlas(){ const k='_a', vb='viewBox="0 0 114 114" width="256" height="256"';
 const w=(b,id)=>`<radialGradient id="${id}" gradientUnits="userSpaceOnUse" cx="57" cy="57" r="${b[0]}">`+[[0,'#777'],[.25,'#aaa'],[.62,'#ddd'],[.82,'#fff'],[1,'#b0b0b0']].map(([t,c])=>`<stop offset="${(b[1]+(b[0]-b[1])*t)/b[0]}" stop-color="${c}"/>`).join('')+'</radialGradient>';
 return `<svg ${vb}>${defs(k)}<circle cx="57" cy="57" r="56.6" fill="#0a0f1b"/><circle cx="57" cy="57" r="55" fill="url(#steel${k})" stroke="url(#brass${k})" stroke-width="1.8"/>
 <path d="${band([LIFE[0]+1,MANA[1]-1],-A-1.4,A+1.4)}" fill="#070a13"/><path d="${band(LIFE,-A,A)}" fill="url(#track${k})"/><path d="${band(MANA,-A,A)}" fill="url(#mt${k})"/><circle cx="57" cy="57" r="${PR}" fill="#1b2233" stroke="url(#brass${k})" stroke-width="1.4"/></svg>
 <svg ${vb}>${w(LIFE,'wl')}<path d="${band(LIFE,-A,A)}" fill="url(#wl)"/></svg><svg ${vb}>${w(MANA,'wm')}<path d="${band(MANA,-A,A)}" fill="url(#wm)"/></svg>
 <svg ${vb}><path d="M2 3H112l-6 12l6 12H2Z" fill="url(#cloth${k})" stroke="#0a1020" stroke-width="1.6"/><path d="M2 5.4H109M2 24.6H109" stroke="#d9ae5c" stroke-width="1.1"/>
 <circle cx="24" cy="54" r="22" fill="#0b101c"/><circle cx="24" cy="54" r="20.9" fill="none" stroke="url(#brass${k})" stroke-width="1.3"/><circle cx="24" cy="54" r="18.6" fill="none" stroke="#1d1733" stroke-width="3.2"/><circle cx="24" cy="54" r="16.6" fill="#5d7391"/>
 <circle cx="70" cy="54" r="18.6" fill="none" stroke="#fff" stroke-width="3.2"/>${chip(k,20,95,17)}${pvp(k,57,95,0)}${pvp(k,93,95,1)}</svg>`; }
