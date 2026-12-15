// hud.sloty: składa sloty z atrybutów. <i class="is r4" data-ic="sword" data-up="7" data-n="20" data-f="new lock bound better mark src" data-req="Lv 42" data-gem="#E05A3A" data-sil="helmet"></i>
(function(){
// Rycinowe ikony przedmiotów (64×64): kremowy metal / kość z ciemnym konturem i grawerem; akcent kolorem tylko tam,
// gdzie niesie znaczenie (żywioł, płyn, klejnot). data-ic="sword" → SVG; nieznana nazwa → tekst (zgodność wstecz).
var ICD='<svg width="0" height="0" style="position:absolute"><defs>'+
 '<linearGradient id="icf" gradientUnits="userSpaceOnUse" x1="10" y1="4" x2="50" y2="62"><stop offset="0" stop-color="#FFF7E2"/><stop offset=".45" stop-color="#E4D0A4"/><stop offset="1" stop-color="#9C7E4E"/></linearGradient>'+
 '<linearGradient id="icw" gradientUnits="userSpaceOnUse" x1="10" y1="4" x2="50" y2="62"><stop offset="0" stop-color="#E9C99A"/><stop offset=".5" stop-color="#B98A58"/><stop offset="1" stop-color="#6E4A26"/></linearGradient>'+
 '<linearGradient id="icr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FF8A7A"/><stop offset="1" stop-color="#9E1C1C"/></linearGradient>'+
 '<linearGradient id="icb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D6ECFF"/><stop offset=".45" stop-color="#5AA8FF"/><stop offset="1" stop-color="#1B4FA8"/></linearGradient>'+
 '<linearGradient id="icg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D8F2B0"/><stop offset=".5" stop-color="#7DBE52"/><stop offset="1" stop-color="#3A6E22"/></linearGradient>'+
 '<linearGradient id="ico" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE38A"/><stop offset=".5" stop-color="#FF9A2E"/><stop offset="1" stop-color="#C43A12"/></linearGradient>'+
 '<linearGradient id="icv" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E6D2FF"/><stop offset=".5" stop-color="#9A6AE0"/><stop offset="1" stop-color="#3E1E78"/></linearGradient>'+
 '<linearGradient id="icm" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2B49A"/><stop offset=".55" stop-color="#B85A3E"/><stop offset="1" stop-color="#6A2414"/></linearGradient>'+
 '</defs></svg>';
var K='#140D06';
function L(d,w,f){ return '<path d="'+d+'" fill="none" stroke="'+K+'" stroke-width="'+(w+3)+'" stroke-linecap="round" stroke-linejoin="round"/><path d="'+d+'" fill="none" stroke="'+(f||'url(#icf)')+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"/>'; }
function F(d,f){ return '<path d="'+d+'" fill="'+(f||'url(#icf)')+'" stroke="'+K+'" stroke-width="2.2" stroke-linejoin="round"/>'; }
function E(d,o){ return '<path d="'+d+'" fill="none" stroke="'+K+'" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" opacity="'+(o||.7)+'"/>'; }
function C(x,y,r,f){ return '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+(f||'url(#icf)')+'" stroke="'+K+'" stroke-width="2.2"/>'; }
var SWORD=F('M57 5L59 7 56 15 28 43 21 36 49 8Z')+E('M52 12L27 37')+F('M13 34l4-4 17 17-4 4z')+F('M19 44l4 4-9 9-4-4z','url(#icw)')+C(9,55,4.2);
var IC={
sword:SWORD,
dagger:'<g transform="translate(7 5) scale(.82)">'+SWORD+'</g>',
swords:'<g transform="translate(64 0) scale(-1 1)">'+SWORD+'</g>'+SWORD,
axe:L('M12 56L44 20',4.5,'url(#icw)')+F('M32 24L42 10C49 15 56 13 60 6C64 22 60 36 48 42C49 34 46 29 40 28Z')+E('M44 15C49 19 55 18 58 13'),
bow:L('M12 8C40 8 56 24 56 52',5)+'<path d="M12 8L56 52" stroke="'+K+'" stroke-width="1.6"/>'+L('M8 56L46 18',2.6,'url(#icw)')+F('M42 12L55 9 52 22Z')+F('M9 55L7 45 14 52ZM9 55L19 57 12 50Z'),
shield:F('M32 5L55 11V29C55 44 45 54 32 59 19 54 9 44 9 29V11Z')+E('M32 10.5L50 15.5V29C50 40 42 49 32 53.5 22 49 14 40 14 29V15.5Z')+E('M32 14V52M17 28H47',.55),
ore:F('M10 44L17 23 30 12 45 17 55 32 51 49 34 55 17 52Z')+E('M30 12L32 31 55 32M32 31L17 52M32 31L17 23M32 31L34 55')+'<circle cx="42" cy="40" r="2.4" fill="#D9B45A"/><circle cx="23" cy="36" r="1.8" fill="#D9B45A"/>',
potion_r:F('M26 4h12v5h-2v10c10 4 15 11 15 21 0 11-8 19-19 19S13 51 13 40c0-10 5-17 15-21V9h-2z')+'<path d="M17 38h30c0 10-6 16-15 16s-15-6-15-16z" fill="url(#icr)"/>'+E('M20 26c-3 3-4 7-4 10',.5),
potion_b:F('M26 4h12v5h-2v10c10 4 15 11 15 21 0 11-8 19-19 19S13 51 13 40c0-10 5-17 15-21V9h-2z')+'<path d="M17 38h30c0 10-6 16-15 16s-15-6-15-16z" fill="url(#icb)"/>'+E('M20 26c-3 3-4 7-4 10',.5),
trident:L('M32 62V22',4)+L('M18 10V20C18 29 46 29 46 20V10',4)+L('M32 4V27',4)+F('M14 12L18 2 22 12ZM28 8L32 -1 36 8ZM42 12L46 2 50 12Z')+F('M26 34h12v5H26z'),
boots:F('M21 5h17v29l12 6c5 2 9 6 9 11v5H15v-8l6-14z')+E('M21 13h17M15 52h44M38 34c-4 2-10 2-14 0'),
helmet:F('M13 30C13 15 21 6 32 6S51 15 51 30V52C44 57 20 57 13 52Z')+'<path d="M17 31H47" stroke="'+K+'" stroke-width="3.4"/>'+E('M32 7V28M32 35V54')+'<g fill="'+K+'"><circle cx="24" cy="42" r="1.4"/><circle cx="24" cy="47" r="1.4"/><circle cx="40" cy="42" r="1.4"/><circle cx="40" cy="47" r="1.4"/></g>',
ring:L('M32 26A14 14 0 1 1 31.9 26',5)+F('M23 22L27 13H37L41 22L32 29Z','url(#icb)')+E('M23 22H41M27 13L32 22 37 13',.6),
herb:L('M32 60C32 44 30 30 34 6',2.6,'url(#icg)')+F('M32 48C16 50 7 38 7 29 22 27 30 36 32 48Z','url(#icg)')+F('M33 35C49 37 57 24 57 15 42 13 34 22 33 35Z','url(#icg)')+F('M33 21C23 20 17 11 17 4 27 4 33 11 33 21Z','url(#icg)')+E('M32 48L15 33M33 35L50 20M33 21L22 8',.5),
gem:F('M20 16H44L55 28 32 57 9 28Z','url(#icb)')+E('M9 28H55M20 16L26 28 32 57 38 28 44 16M26 28L32 16 38 28',.6),
scroll:F('M16 14H46V50H16Z')+F('M12 9h38a4.5 4.5 0 0 1 0 9H12a4.5 4.5 0 0 1 0-9z')+F('M14 46h38a4.5 4.5 0 0 1 0 9H14a4.5 4.5 0 0 1 0-9z')+E('M22 25h18M22 31h18M22 37h11')+C(42,42,4.5,'url(#icr)'),
bone:L('M19 45L45 19',11,K)+C(15,41,6)+C(23,49,6)+C(41,15,6)+C(49,23,6)+'<path d="M19 45L45 19" stroke="url(#icf)" stroke-width="8"/>',
wand:L('M10 58L40 24',4.5,'url(#icw)')+L('M39 25C36 18 39 11 45 8M39 25C46 28 53 25 56 19',2.2)+C(48,16,7,'url(#icv)')+E('M45 13l2 2',.8),
gloves:F('M20 58V34L17 23C16 19 21 18 23 21L25 29V14C25 10 30 10 30 14V27V10C30 6 35 6 35 10V27V13C35 9 40 9 40 13V30L44 26C47 23 52 26 49 30L42 42V58Z')+E('M20 49H42M20 53H42M25 29H40',.6),
armor:F('M18 7L26 11H38L46 7 57 16 51 26 48 24V54C40 58 24 58 16 54V24L13 26 7 16Z')+E('M26 11C28 17 36 17 38 11M32 18V56M20 30C26 34 38 34 44 30M20 42C26 45 38 45 44 42'),
fish:F('M47 32L60 21V43Z')+F('M6 32C16 17 40 17 50 32 40 47 16 47 6 32Z')+'<circle cx="16" cy="29" r="2.2" fill="'+K+'"/>'+E('M23 23C27 29 27 35 23 41M31 28l3 4-3 4M37 28l3 4-3 4'),
amulet:'<path d="M14 6C14 24 22 34 32 36 42 34 50 24 50 6" fill="none" stroke="'+K+'" stroke-width="5"/><path d="M14 6C14 24 22 34 32 36 42 34 50 24 50 6" fill="none" stroke="url(#icf)" stroke-width="2.6" stroke-dasharray="3 2"/>'+C(32,46,11)+C(32,46,5,'url(#icr)')+E('M32 35V38',.8),
meat:L('M14 52L26 40',5)+C(9,50,4.5)+C(15,57,4.5)+F('M24 42C13 32 21 9 38 9 53 9 59 25 50 37 44 45 32 47 24 42Z','url(#icm)')+E('M30 18C36 14 44 16 48 22M28 26C33 22 40 23 44 28',.55),
key:L('M27 32H57',5)+L('M16 32m-10 0a10 10 0 1 0 20 0a10 10 0 1 0-20 0',4.5)+F('M40 34h5v9h-5zM49 34h5v12h-5z'),
hide:F('M14 13C20 9 26 15 32 11 38 15 44 9 50 13 52 21 48 27 52 33 54 41 50 47 50 53 44 57 38 51 32 55 26 51 20 57 14 53 14 47 10 41 12 33 16 27 12 21 14 13Z','url(#icw)')+'<path d="M19 19C24 17 28 20 32 18 36 20 40 17 45 19 46 25 44 29 46 33 47 39 45 43 45 47 40 49 36 46 32 48 28 46 24 49 19 47 19 43 17 39 18 33 20 29 18 25 19 19Z" fill="none" stroke="'+K+'" stroke-width="1.4" stroke-dasharray="3 2.5" opacity=".7"/>',
wood:'<g transform="rotate(-24 32 32)">'+F('M12 22H50A6 11 0 0 1 50 44H12A6 11 0 0 1 12 22Z','url(#icw)')+'<ellipse cx="50" cy="33" rx="6" ry="11" fill="url(#icf)" stroke="'+K+'" stroke-width="2.2"/><ellipse cx="50" cy="33" rx="3" ry="6" fill="none" stroke="'+K+'" stroke-width="1.2" opacity=".7"/>'+E('M16 28H40M14 38H34M22 33H44',.5)+'</g>',
backpack:F('M22 14c0-6 4-8 10-8s10 2 10 8h4c5 0 8 4 8 9v33H10V23c0-5 3-9 8-9z','url(#icw)')+F('M18 30h28v12H18z')+E('M22 14h20M32 30v6')+C(32,37,2),
fire:F('M32 3C38 15 51 22 51 38 51 50 43 59 32 59S13 50 13 38C13 30 17 24 22 19 22 27 25 31 28 32 26 20 28 11 32 3Z','url(#ico)')+'<path d="M32 30C36 36 41 40 41 46 41 52 37 56 32 56S23 52 23 46C23 40 28 36 32 30Z" fill="#FFF0B0" stroke="'+K+'" stroke-width="1.2" opacity=".9"/>',
shadow:F('M41 8A25 25 0 1 0 56 42 21 21 0 1 1 41 8Z','url(#icv)')+'<g fill="#E6D2FF"><circle cx="44" cy="24" r="1.8"/><circle cx="50" cy="31" r="1.2"/><circle cx="38" cy="18" r="1.1"/></g>'
};
// kursor przeciągania (kuta rękawica zamiast emoji dłoni)
var HAND='<svg viewBox="0 0 64 64">'+F('M22 30V12c0-4 6-4 6 0v14V8c0-4 6-4 6 0v18V10c0-4 6-4 6 0v18V16c0-4 6-4 6 0v24c0 12-6 20-17 20-8 0-12-4-16-10L10 38c-2-4 3-7 6-4l6 6z')+E('M28 26v4M34 26v4M40 28v4',.5)+'</svg>';
var LOCK='<svg viewBox="0 0 16 16"><rect x="3" y="7" width="10" height="7.5" rx="1.5" fill="#D9DEEA" stroke="#000" stroke-width=".8"/><path d="M5 7V5a3 3 0 0 1 6 0v2" fill="none" stroke="#D9DEEA" stroke-width="1.8"/><circle cx="8" cy="10.6" r="1.2" fill="#141826"/></svg>';
var BOUND='<svg viewBox="0 0 16 16"><g fill="none" stroke="#E2D0FF" stroke-width="1.9" stroke-linecap="round"><path d="M6.6 9.4l-1.8 1.8a2.2 2.2 0 0 1-3.1-3.1l1.8-1.8a2.2 2.2 0 0 1 3.1 0"/><path d="M9.4 6.6l1.8-1.8a2.2 2.2 0 0 1 3.1 3.1l-1.8 1.8a2.2 2.2 0 0 1-3.1 0"/><path d="M6 10l4-4"/></g></svg>';
var S={ // proste sylwetki pustych miejsc ekwipunku (jeden gruby kształt, bez detalu)
helmet:'<path d="M12 34c0-12 8-22 20-22s20 10 20 22v10H40V34h-16v10H12z"/><path d="M28 34h8v18h-8z"/>',
armor:'<path d="M18 10l8 4h12l8-4 12 10-6 10-4-2v28H16V28l-4 2-6-10z"/>',
gloves:'<path d="M20 54V26c0-3 5-3 5 0v-8c0-3 5-3 5 0v-2c0-3 5-3 5 0v2c0-3 5-3 5 0v14l4-4c3-3 7 1 4 4l-8 10v12z"/>',
boots:'<path d="M20 8h16v30l18 8c4 2 4 10-2 10H16c-2 0-3-2-3-4l7-14z"/>',
weapon:'<path d="M46 6h12v12L28 48l-12-12z"/><path d="M14 36l14 14-4 4-4-4-6 6-4-4 6-6-4-4z"/>',
offhand:'<path d="M32 6l22 8v16c0 14-10 24-22 28C20 54 10 44 10 30V14z"/>',
necklace:'<path d="M14 10c0 16 8 26 18 26s18-10 18-26" fill="none" stroke="currentColor" stroke-width="4"/><path d="M32 36l8 8-8 12-8-12z"/>',
talisman:'<path d="M32 6l7 16 17 2-13 11 4 17-15-9-15 9 4-17L8 24l17-2z"/>',
ring:'<circle cx="32" cy="38" r="15" fill="none" stroke="currentColor" stroke-width="6"/><path d="M26 10h12l5 8-11 8-11-8z"/>',
backpack:'<path d="M22 14c0-6 4-8 10-8s10 2 10 8h4c5 0 8 4 8 9v31H10V23c0-5 3-9 8-9z"/><path d="M20 34h24v10H20z" fill="#0E121D"/>',
potion:'<path d="M26 6h12v6h-2v10l12 14c4 6 0 20-16 20S12 42 16 36l12-14V12h-2z"/>'
};
document.body.insertAdjacentHTML('afterbegin',ICD);
document.querySelectorAll('.hand').forEach(function(el){ el.innerHTML=HAND; });
document.querySelectorAll('.is').forEach(function(el){
  var d=el.dataset, f=(d.f||'').split(/\s+/), h='';
  if(d.s) el.style.setProperty('--s',d.s+'px');
  if(f.indexOf('hov')>=0||f.indexOf('sel')>=0||f.indexOf('ok')>=0||f.indexOf('bad')>=0) h+='<span class="hr"></span>';
  f.forEach(function(x){ if(['hov','sel','ok','bad','src','high','cls','mark','live','ghostdrag'].indexOf(x)>=0) el.classList.add(x); });
  if(d.sil){ el.classList.add('empty'); h+='<span class="sil"><svg viewBox="0 0 64 64" fill="currentColor">'+S[d.sil]+'</svg></span>'; }
  if(d.ic) h+='<span class="ic'+(IC[d.ic]?' sv':'')+'">'+(IC[d.ic]?'<svg viewBox="0 0 64 64">'+IC[d.ic]+'</svg>':d.ic)+'</span>';
  if(d.up){ var u=+d.up; h+='<span class="mk up '+(u>=7?'u3':u>=4?'u2':'u1')+'">+'+u+'</span>'; }
  if(f.indexOf('new')>=0) h+='<span class="mk new">✦</span>';
  else if(f.indexOf('lock')>=0) h+='<span class="mk lock">'+LOCK+'</span>';
  if(f.indexOf('mark')>=0) h+='<span class="veil"></span><span class="mk chk">✓</span>';
  if(f.indexOf('better')>=0) h+='<span class="mk better">▲</span>';
  else if(f.indexOf('bound')>=0) h+='<span class="mk bound">'+BOUND+'</span>';
  if(d.req) h+='<span class="req">'+d.req+'</span>';
  else if(d.n) h+='<span class="mk cnt">'+d.n+'</span>';
  else if(d.gem) h+='<span class="mk gem" style="background:'+d.gem+'"></span>';
  if(f.indexOf('src')>=0) h+='<span class="dash"></span>';
  el.innerHTML=h;
});
})();
