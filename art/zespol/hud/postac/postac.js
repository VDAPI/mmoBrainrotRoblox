// hud.postac: buduje ramkę postaci z atrybutów data-* (makiety, nie kod gry). <div class="pf" data-...></div>
// Też: <span class="sym" data-sym="flame"></span> = rycinowy symbol (gwiazda, płomień, tarcza, szron, mikstura, miecz, kieł).
(function(){
var IC='../ikony/svg/A/';
var DEF='<svg width="0" height="0" style="position:absolute"><defs>'+
 // żelazo: światło z lewej góry
 '<linearGradient id="pfIron" x1=".2" y1="0" x2=".6" y2="1"><stop offset="0" stop-color="#8C96AE"/><stop offset=".3" stop-color="#56607A"/><stop offset=".65" stop-color="#2C3346"/><stop offset="1" stop-color="#11141E"/></linearGradient>'+
 '<linearGradient id="pfIronDk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5A6480"/><stop offset="1" stop-color="#151A28"/></linearGradient>'+
 '<linearGradient id="pfBevel" x1="0" y1="0" x2=".7" y2=".9"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".85"/><stop offset=".35" stop-color="#FFFFFF" stop-opacity=".15"/><stop offset=".6" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'+
 // brązowa obręcz (kolory rodziny), połysk z lewej góry
 '<linearGradient id="pfBand" x1="0" y1="0" x2=".85" y2="1"><stop offset="0" stop-color="#FFF2CC"/><stop offset=".14" style="stop-color:var(--hud-edge)"/><stop offset=".42" style="stop-color:var(--hud-edge2)"/><stop offset=".66" style="stop-color:var(--hud-edge)"/><stop offset=".86" stop-color="#3A2810"/><stop offset="1" stop-color="#1A1006"/></linearGradient>'+
 '<linearGradient id="pfLow" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFC0B0"/><stop offset=".35" stop-color="#E8443A"/><stop offset="1" stop-color="#4A100C"/></linearGradient>'+
 // ciepłe światło latarni z prawej
 '<linearGradient id="pfRim" x1="0" y1="0" x2="1" y2="0"><stop offset=".55" stop-color="#FFB35C" stop-opacity="0"/><stop offset="1" stop-color="#FFC77A" stop-opacity="1"/></linearGradient>'+
 '<linearGradient id="pfSteel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2F5FA"/><stop offset=".4" stop-color="#9AA6BE"/><stop offset=".75" stop-color="#4A5470"/><stop offset="1" stop-color="#262C3E"/></linearGradient>'+
 '<linearGradient id="pfField" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C8443A"/><stop offset="1" stop-color="#5A1410"/></linearGradient>'+
 '<radialGradient id="pfRiv" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#FFF6DA"/><stop offset=".3" stop-color="#D7B06A"/><stop offset=".65" stop-color="#7A5A26"/><stop offset="1" stop-color="#1A1006"/></radialGradient>'+
 // młotkowana faktura (ciemne wgłębienia + jasne grzbiety)
 '<filter id="pfHam" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7" result="n"/>'+
 '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.4 1.25" result="dk"/>'+
 '<feComposite in="dk" in2="SourceGraphic" operator="in" result="dk2"/>'+
 '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 2.2 -1.5" result="lt"/>'+
 '<feComposite in="lt" in2="SourceGraphic" operator="in" result="lt2"/>'+
 '<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="dk2"/><feMergeNode in="lt2"/></feMerge></filter>'+
 '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin',DEF);

function P(a,r){a=Math.PI*a/180;return [54+Math.cos(a)*r,54+Math.sin(a)*r];}
function riv(a,r,s){var p=P(a,r);return '<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+(s||2.8)+'" fill="url(#pfRiv)" stroke="#000" stroke-width=".7"/>';}
function ring(){
  var s='<svg class="pf-ring" viewBox="0 0 108 108">';
  // lewy kolec (kuty, z fazą)
  s+='<path d="M-3 54 L10 45 L12 63 Z" fill="url(#pfIron)" stroke="#05070C" stroke-width="1.4" stroke-linejoin="round"/>';
  s+='<path d="M-1 54 L10 46.5" stroke="#FFFFFF66" stroke-width="1"/>';
  // obręcz żelazna z młotkowaniem
  s+='<path fill-rule="evenodd" d="M54 3.5 A50.5 50.5 0 1 1 53.99 3.5 Z M54 18 A36 36 0 1 0 54.01 18 Z" fill="#05070C"/>';
  s+='<path fill-rule="evenodd" d="M54 4.8 A49.2 49.2 0 1 1 53.99 4.8 Z M54 13 A41 41 0 1 0 54.01 13 Z" fill="url(#pfIron)" filter="url(#pfHam)"/>';
  s+='<circle cx="54" cy="54" r="48.4" fill="none" stroke="url(#pfBevel)" stroke-width="1.6"/>';  // faza zewnętrzna (światło)
  s+='<circle class="rim" cx="54" cy="54" r="48.6" fill="none" stroke="url(#pfRim)" stroke-width="2" opacity=".75"/>'; // latarnia z prawej
  s+='<circle cx="54" cy="54" r="45.4" fill="none" stroke="#000000AA" stroke-width="1.1"/>';
  // brązowa obręcz z karbowaniem
  s+='<circle class="band" cx="54" cy="54" r="41.6" fill="none" stroke="url(#pfBand)" stroke-width="6.4"/>';
  for(var a=0;a<360;a+=10){var p1=P(a,38.8),p2=P(a,44.4);s+='<line x1="'+p1[0]+'" y1="'+p1[1]+'" x2="'+p2[0]+'" y2="'+p2[1]+'" stroke="#00000055" stroke-width=".8"/>';}
  s+='<path d="M'+P(200,44.2)+' A44.2 44.2 0 0 1 '+P(290,44.2)+'" fill="none" stroke="#FFF6DD" stroke-width="1" opacity=".75" stroke-linecap="round"/>'; // połysk obręczy
  s+='<circle cx="54" cy="54" r="38" fill="none" stroke="#000" stroke-width="2.4"/>';
  s+='<circle cx="54" cy="54" r="36.6" fill="none" stroke="#FFFFFF1E" stroke-width=".8"/>';
  // nity na żelazie (omijają herb, kolec i klin)
  [32,128,150,212,326].forEach(function(a){s+=riv(a,46.9,2.7);});
  // herb na grzebieniu: kute skrzydła + tarcza z cierniem Vaelthornu
  s+='<path d="M30 14 C36 6 44 4 46 -1 L47 12 C42 12 36 14 32 18 Z" fill="url(#pfIron)" stroke="#05070C" stroke-width="1.2" stroke-linejoin="round"/>';
  s+='<path d="M78 14 C72 6 64 4 62 -1 L61 12 C66 12 72 14 76 18 Z" fill="url(#pfIronDk)" stroke="#05070C" stroke-width="1.2" stroke-linejoin="round"/>';
  s+='<path d="M33 13 C38 7 43 5 45.5 1.5" fill="none" stroke="#FFFFFF55" stroke-width=".8"/>';
  s+='<path class="crest-rim" d="M41.5 -8 H66.5 V4 C66.5 12.5 60.5 17.5 54 20.5 C47.5 17.5 41.5 12.5 41.5 4 Z" fill="url(#pfIron)" stroke="#05070C" stroke-width="1.4" stroke-linejoin="round"/>';
  s+='<path d="M44.5 -5 H63.5 V4 C63.5 10.6 58.8 14.6 54 17 C49.2 14.6 44.5 10.6 44.5 4 Z" fill="url(#pfField)" stroke="var(--hud-edge)" stroke-width="1.1"/>';
  s+='<path d="M44.5 -5 H63.5 V-1 H44.5 Z" fill="#FFFFFF22"/>';
  // cierń: łodyga z trzema kolcami i grotem
  s+='<g stroke="#F4E6C4" stroke-width="1.7" stroke-linecap="round" fill="none"><path d="M54 -3 V14"/><path d="M54 1 L49.2 -1.6"/><path d="M54 5.5 L58.8 2.9"/><path d="M54 10 L49.6 7.6"/></g>';
  s+='<path d="M54 -5.4 L55.9 -2.6 L54 -0.8 L52.1 -2.6 Z" fill="#FFE7A8" stroke="#2A1704" stroke-width=".5"/>';
  s+='<circle cx="54" cy="-9.5" r="2.6" fill="url(#pfRiv)" stroke="#000" stroke-width=".6"/>';
  s+='<path d="M42.3 -7.2 H55" stroke="#FFFFFF88" stroke-width=".9"/>';
  return s+'</svg>';
}
function knight(){
  return '<svg viewBox="0 0 70 70">'+
   '<path d="M4 70 C7 55 19 50 35 50 C51 50 63 55 66 70 Z" fill="#26304C" stroke="#000" stroke-width="1"/>'+
   '<path d="M9 70 C11 59 21 55 35 55 C49 55 59 59 61 70" fill="none" stroke="var(--hud-edge)" stroke-width="1.6" opacity=".9"/>'+
   '<path d="M13 58 C9 51 14 46 22 47 L24 56 Z M57 58 C61 51 56 46 48 47 L46 56 Z" fill="url(#pfSteel)" stroke="#000" stroke-width="1"/>'+
   '<path d="M35 7 C22 7 18 18 18 30 L18 44 C22 50 28 52 35 52 C42 52 48 50 52 44 L52 30 C52 18 48 7 35 7 Z" fill="url(#pfSteel)" stroke="#000" stroke-width="1.4"/>'+
   '<path d="M52 30 C52 18 48 7 35 7 L35 52 C42 52 48 50 52 44 Z" fill="#FFB35C" opacity=".14"/>'+
   '<path d="M35 8 L35 50" stroke="#FFFFFF77" stroke-width="1.4"/>'+
   '<path d="M23 14 C26 10 30 9 33 9" stroke="#FFFFFFAA" stroke-width="1.6" fill="none" stroke-linecap="round"/>'+
   '<path d="M21 28 L49 28 L49 33 L21 33 Z" fill="#070A12"/>'+
   '<path d="M21 28 L49 28" stroke="#FFFFFF55" stroke-width=".8"/>'+
   '<path d="M33 33 L37 33 L37 46 L33 46 Z" fill="#070A12"/>'+
   '<g fill="#070A12"><circle cx="27" cy="38" r="1.1"/><circle cx="27" cy="42" r="1.1"/><circle cx="43" cy="38" r="1.1"/><circle cx="43" cy="42" r="1.1"/></g>'+
   '<path d="M35 8 C37 1 47 -3 56 3 C50 3 45 5 41 9 C46 8 50 9 53 12 C46 11 41 12 38 14 Z" fill="var(--hp)" stroke="#000" stroke-width="1"/>'+
   '<path d="M38 6 C42 2 48 1 52 2" stroke="#FFFFFF66" stroke-width="1" fill="none"/>'+
   '</svg>';
}
var PVP={g:'#3E9A4A',y:'#D9A232',r:'#C4473A'};
function pvp(k){return '<div class="pf-pvp '+k+'"><svg viewBox="0 0 30 34" width="30" height="34"><path d="M15 1 L29 6 V17 C29 25.5 22.5 31 15 33 C7.5 31 1 25.5 1 17 V6 Z" fill="'+PVP[k]+'" stroke="#000" stroke-width="1.6"/><path d="M15 1 L29 6 V17 C29 25.5 22.5 31 15 33 C7.5 31 1 25.5 1 17 V6 Z" fill="url(#pfBevel)" opacity=".45"/><path d="M15 3.6 L26.4 7.8 V17" fill="none" stroke="#FFFFFF77" stroke-width="1.2"/></svg><img src="'+IC+'pvp.svg">'+(k=='g'?'<span class="x"></span>':'')+'</div>';}

function bar(cls,d,p){
  var w=+(d[p]||0),h='<div class="pb '+cls+(p=='hp'&&d.low!=null?' low':'')+'">';
  if(p=='hp'&&d.ghost) h+='<i class="g" style="width:'+d.ghost+'%"></i>';
  if(p=='hp'&&d.heal) h+='<i class="h" style="width:'+d.heal+'%"></i>';
  h+='<i class="f" style="width:'+w+'%"></i>';
  if(p=='hp'&&d.shield){ var sw=+d.shield, over=w+sw>100; h+= over ? '<i class="s over" style="left:auto;right:0;width:'+sw+'%"></i>' : '<i class="s" style="left:'+w+'%;width:'+sw+'%"></i>'; }
  if(p=='hp'&&d.chev!=null) h+='<span class="chev" style="left:calc('+w+'% + 3px)">›››</span>';
  var t=d[p+'t']||''; if(t){var a=t.split('/');h+='<span class="n"><b>'+a[0]+(a[1]?'<small>/ '+a[1]+'</small>':'')+'</b></span>';}
  return h+'</div>';
}
document.querySelectorAll('.pf').forEach(function(el){
  var d=el.dataset, o='';
  if(d.low!=null) el.classList.add('low');
  if(d.vip) el.classList.add('vip');
  if(d.phone!=null) el.classList.add('ph');
  o+='<div class="pf-plate"></div><span class="pf-tip"></span>';
  o+='<span class="pf-rv" style="left:300px;top:10px"></span><span class="pf-rv" style="left:300px;top:94px"></span>';
  o+='<span class="pf-rv" style="left:110px;top:10px"></span>';
  o+='<div class="pf-in">';
  o+='<div class="pf-name"><span class="t">'+(d.name||'Wojmir')+'</span>'+(d.vip?'<span class="pf-vip"><img src="'+IC+'premium.svg">VIP</span>':'')+'</div>';
  if(d.phone!=null) o+=bar('hpb',d,'hp')+'<div class="pf-duo">'+bar('mp',d,'mp')+bar('en',d,'en')+'</div>';
  else o+=bar('hpb',d,'hp')+bar('mp',d,'mp')+bar('en',d,'en');
  o+='</div>';
  o+='<div class="pf-med"><div class="pf-por">'+knight()+'</div>'+ring();
  o+='<div class="pf-lv">Lv '+(d.lv||'37')+'</div>';
  o+=pvp(d.pvp||'g');
  if(d.auto!=null){var on=d.auto=='on',pips=(d.pips||'000').split('');
    o+='<div class="pf-auto'+(on?' on':'')+'"><span class="arc"></span><img src="'+IC+'auto.svg"><span class="pf-pips">'+pips.map(function(x){return '<i'+(x=='1'?' class="on"':'')+'></i>';}).join('')+'</span></div>';}
  o+='</div>';
  el.innerHTML=o;
});

// rycinowe symbole (jednobarwne, kontur) zamiast kolorowych emoji
var C='#F4E6C4';
var SYM={
 star:'<path d="M12 2 L14.6 8.6 L21.6 9 L16.2 13.4 L18 20.4 L12 16.6 L6 20.4 L7.8 13.4 L2.4 9 L9.4 8.6 Z"/>',
 flame:'<path d="M12 2 C13 7 18 9 18 15 C18 19 15 22 12 22 C9 22 6 19 6 15 C6 11 9 10 9 6 C11 8 11 10 12 11 C13 8 12 5 12 2 Z"/><path d="M12 14 C13 16 14.5 17 14 19 C13.5 20.5 10.5 20.5 10 19 C9.5 17 11 16 12 14 Z" stroke-width="1.2"/>',
 shield:'<path d="M12 2 L20 5 V11 C20 16.5 16.5 20 12 22 C7.5 20 4 16.5 4 11 V5 Z"/><path d="M12 5 V19 M7 10 H17" stroke-width="1.3"/>',
 snow:'<path d="M12 2 V22 M3.3 7 L20.7 17 M3.3 17 L20.7 7 M9.5 3.5 L12 6 L14.5 3.5 M9.5 20.5 L12 18 L14.5 20.5"/>',
 potion:'<path d="M9.5 2 H14.5 M10.5 2 V8 C6.5 9.5 5 12 5 15 C5 19 8 22 12 22 C16 22 19 19 19 15 C19 12 17.5 9.5 13.5 8 V2"/><path d="M6 14.5 C9 13.5 15 16 18 14.5" stroke-width="1.3"/>',
 sword:'<path d="M18 2 L22 2 L22 6 L9 19 L5 15 Z"/><path d="M4 13 L11 20 M5.5 18.5 L2.5 21.5"/>',
 fang:'<path d="M5 4 C8 4 9 7 9 9 L7.5 19 L6 9 C5.5 7 4 6 3 6 M19 4 C16 4 15 7 15 9 L16.5 19 L18 9 C18.5 7 20 6 21 6 M9 9 H15"/>',
 wind:'<path d="M3 8 H15 C18 8 18 4 15.5 4 M3 13 H19 C22 13 22 17.5 19 17.5 M3 18 H11"/>'
};
document.querySelectorAll('[data-sym]').forEach(function(el){
  var k=el.getAttribute('data-sym'), col=el.getAttribute('data-col')||C;
  el.innerHTML='<span class="sym"><svg viewBox="0 0 24 24" fill="none" stroke="'+col+'" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round" style="filter:drop-shadow(0 1px 0 #000) drop-shadow(0 0 1px #000)">'+SYM[k]+'</svg></span>';
});
})();
