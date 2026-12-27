// Sklada ramke B z atlasu + zywych elementow (to samo, co zrobi Fusion). Jednostki: px przy 1:1.
const Q = '../_wspolne/';
const AT = {board:[0,0,648,250,270,104], pet:[656,0,106,118,44,49], auto:[768,0,77,77,32,32], pvp0:[852,0,77,82,28,29.8], pvp1:[936,0,77,82,28,29.8], vip:[768,84,67,36,25,13.4]};
function spr(n, x, y, low){ const [ax,ay,aw,ah,w,h]=AT[n], k=w/aw;
  const pos=`left:${x}px;top:${y}px;width:${w}px;height:${ah*k}px;`, bg=`background:url(atlas.png) ${-ax*k}px ${-ay*k}px/${1024*k}px ${256*k}px no-repeat;`;
  // ImageColor3 = mnozenie koloru obrazu (niskie zycie)
  const t = low ? `background-color:#ff6a55;background-blend-mode:multiply;-webkit-mask:url(atlas.png) ${-ax*k}px ${-ay*k}px/${1024*k}px ${256*k}px no-repeat;` : '';
  return `<i class="s" style="${pos}${bg}${t}"></i>`; }
function txt(t,x,y,w,h,size,al,extra=''){ return `<svg class="s" style="left:${x}px;top:${y}px" width="${w}" height="${h}" overflow="visible"><text class="t" x="${al=='m'?w/2:0}" y="${h/2+size*.36}" font-size="${size}" text-anchor="${al=='m'?'middle':'start'}" ${extra}>${t}</text></svg>`; }
const C = {hp:['#e0563f','#b3261d','#7d1512'], low:['#ff6a4a','#d4261a','#8e100c'], mana:['#5e9ae0','#2f66b8','#1d437f'], energy:['#efc458','#c48d22','#875a10']};
function bar(x,y,w,h,r,p,c){ const [a,b,d]=C[c];
  return `<i class="s" style="left:${x}px;top:${y}px;width:${w*p}px;height:${h}px;border-radius:${r}px;background:linear-gradient(180deg,${d} 0%,${b} 16%,${a} 34%,${b} 64%,${d} 100%)"></i>
   <i class="s" style="left:${x+w*p-1.5}px;top:${y+1}px;width:1.5px;height:${h-2}px;background:#fff3d0;opacity:${p>=.99?0:.75}"></i>`; }
function ramka(o){ o=Object.assign({nick:'Boo',lvl:3,klasa:'cleric',hp:317,hpm:317,shield:0,res:'mana',mp:170,mpm:170,pet:{img:'pet_dragon_b',lvl:3,p:.4},pvp:0,auto:0,vip:0,low:0},o);
  const f=n=>String(n).replace(/(\d)(?=(\d{3})+$)/g,'$1 '), hp=o.hp/o.hpm, low=o.low;
  let h=''; const P=[10,12,48,72];
  h+=spr('board',0,0,low);
  h+=`<i class="s" style="left:${P[0]}px;top:${P[1]}px;width:${P[2]}px;height:${P[3]}px;border-radius:1px;overflow:hidden;background:#2b3142"><img src="popiersie.png" style="width:100%;height:100%;display:block">
    <i class="s" style="inset:0;background:linear-gradient(180deg,#0008 0,#0000 12%,#0000 78%,#0007 100%)"></i>${low?'<i class="s" style="inset:0;background:#c4140e;opacity:.32"></i>':''}</i>`;
  // zycie w rowku
  h+=bar(76.6,33.6,180.8,20.8,2.6,hp,low?'low':'hp');
  if(o.shield){ const a=Math.min(o.shield/o.hpm,1), x0=Math.min(hp,1-a);
    h+=`<i class="s" style="left:${76.6+180.8*x0}px;top:33.6px;width:${180.8*a}px;height:20.8px;border-radius:2.6px;background:linear-gradient(180deg,#f4f8ff,#b9cce4 50%,#8199b8)"></i>`; }
  h+=txt(`${f(o.hp)} / ${f(o.hpm)}`,76,33,182,22,15,'m','font-weight="800"');
  h+=bar(76.6,62.6,103.8,12.8,2,o.mp/o.mpm,o.res)+txt(`${f(o.mp)} / ${f(o.mpm)}`,76,62,105,14,12,'m','font-weight="700"');
  // nick, VIP
  h+=`<div class="s nk" style="left:74px;top:10px;width:162px;height:21px"><span class="n" style="font-size:${o.ns||15}px;font-weight:900">${o.nick}</span>${o.vip?`<b class="v">${spr('vip',0,0)}${txt('VIP',0,0,25,13.4,12,'m',' font-weight="800"')}</b>`:''}</div>`;
  h+=spr('pvp'+o.pvp,242,0);
  h+=`<img class="s" src="${Q}klasa_${o.klasa}.png" style="left:-1px;top:0px;width:26px">`;
  h+=txt(o.lvl,18,84,32,17,14,'m','font-weight="800" fill="#ffd98f"');
  // Auto: malowany guzik + strzalki (biale obrazy) + 3 kropki
  h+=spr('auto',187,61);
  const ac=o.auto?'#ffd98f':'#d9c7a0';
  h+=`<svg class="s" style="left:187px;top:61px" width="32" height="32"><g fill="none" stroke="${ac}" stroke-width="2.1" stroke-linecap="round"><path d="M10.2 14.6a6 6 0 0 1 10.3-3.4"/><path d="M21.8 13.4a6 6 0 0 1-10.3 3.4"/></g><path d="M22.4 8.2v5h-5z M9.6 19.8v-5h5z" fill="${ac}"/>
     ${[0,1,2].map(i=>`<circle cx="${11.6+i*4.4}" cy="24" r="1.45" fill="${i<o.auto?'#ffb84d':'#0d0f14'}" stroke="${i<o.auto?'#5a3a10':'#8d95a3'}" stroke-width=".5"/>`).join('')}</svg>`;
  if(o.pet){ h+=spr('pet',226,55);
    h+=`<i class="s" style="left:231px;top:68.6px;width:34px;height:22px;border-radius:3px;overflow:hidden"><img src="${Q}${o.pet.img}.png" style="position:absolute;left:${o.pet.x??3}px;top:${o.pet.y??-2}px;width:31px${o.pet.flip?";transform:scaleX(-1)":""}"></i>`; // flip: ujemny ImageRectSize.X
    // PD: caly rowek 35 x 5.4
    h+=`<i class="s" style="left:230.5px;top:93.7px;width:${35*o.pet.p}px;height:5.4px;border-radius:2px;background:linear-gradient(180deg,#8a5a16 0,#ffd27a 35%,#d98a24 100%)"></i>`;
    // poziom: tabliczka w lewym dolnym rogu obrazka
    const lw=o.pet.lvl>9?17:11;
    h+=`<i class="s" style="left:231px;top:77.6px;width:${lw}px;height:13px;border-radius:0 3px 0 3px;background:#0d1420;box-shadow:inset 0 0 0 .7px #b98a45"></i>`+txt(o.pet.lvl,231,77.6,lw,13,12,'m','font-weight="800"'); }
  return `<div class="r">${h}</div>`; }
