// hud.modal: medalion portretu jak w hud.postac (żelazna młotkowana obręcz + brązowy pierścień + nity), bez herbu gracza.
// <div class="medal"><img src="bust.svg"></div> albo <div class="medal"><i data-i="hammer"></i></div>. Wołać przed ryciny.js.
(function(){
var DEF='<svg width="0" height="0" style="position:absolute"><defs>'+
 // żelazo: światło z lewej góry
 '<linearGradient id="mdIron" x1=".2" y1="0" x2=".6" y2="1"><stop offset="0" stop-color="#8C96AE"/><stop offset=".3" stop-color="#56607A"/><stop offset=".65" stop-color="#2C3346"/><stop offset="1" stop-color="#11141E"/></linearGradient>'+
 '<linearGradient id="mdIronDk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5A6480"/><stop offset="1" stop-color="#151A28"/></linearGradient>'+
 '<linearGradient id="mdBevel" x1="0" y1="0" x2=".7" y2=".9"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".85"/><stop offset=".35" stop-color="#FFFFFF" stop-opacity=".15"/><stop offset=".6" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'+
 // brązowa obręcz (kolory rodziny), połysk z lewej góry
 '<linearGradient id="mdBand" x1="0" y1="0" x2=".85" y2="1"><stop offset="0" stop-color="#FFF2CC"/><stop offset=".14" style="stop-color:var(--hud-edge)"/><stop offset=".42" style="stop-color:var(--hud-edge2)"/><stop offset=".66" style="stop-color:var(--hud-edge)"/><stop offset=".86" stop-color="#3A2810"/><stop offset="1" stop-color="#1A1006"/></linearGradient>'+
 '<linearGradient id="mdLow" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFC0B0"/><stop offset=".35" stop-color="#E8443A"/><stop offset="1" stop-color="#4A100C"/></linearGradient>'+
 // ciepłe światło latarni z prawej
 '<linearGradient id="mdRim" x1="0" y1="0" x2="1" y2="0"><stop offset=".55" stop-color="#FFB35C" stop-opacity="0"/><stop offset="1" stop-color="#FFC77A" stop-opacity="1"/></linearGradient>'+
 '<linearGradient id="mdSteel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2F5FA"/><stop offset=".4" stop-color="#9AA6BE"/><stop offset=".75" stop-color="#4A5470"/><stop offset="1" stop-color="#262C3E"/></linearGradient>'+
 '<linearGradient id="mdField" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C8443A"/><stop offset="1" stop-color="#5A1410"/></linearGradient>'+
 '<radialGradient id="mdRiv" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#FFF6DA"/><stop offset=".3" stop-color="#D7B06A"/><stop offset=".65" stop-color="#7A5A26"/><stop offset="1" stop-color="#1A1006"/></radialGradient>'+
 // młotkowana faktura (ciemne wgłębienia + jasne grzbiety)
 '<filter id="mdHam" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="7" result="n"/>'+
 '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.4 1.25" result="dk"/>'+
 '<feComposite in="dk" in2="SourceGraphic" operator="in" result="dk2"/>'+
 '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 2.2 -1.5" result="lt"/>'+
 '<feComposite in="lt" in2="SourceGraphic" operator="in" result="lt2"/>'+
 '<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="dk2"/><feMergeNode in="lt2"/></feMerge></filter>'+
 '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin',DEF);
function P(a,r){a=Math.PI*a/180;return [54+Math.cos(a)*r,54+Math.sin(a)*r];}
function riv(a,r,s){var p=P(a,r);return '<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+(s||2.8)+'" fill="url(#mdRiv)" stroke="#000" stroke-width=".7"/>';}
function ring(thin){
  var s='<svg class="md-ring" viewBox="0 0 108 108">';
  s+='<path fill-rule="evenodd" d="M54 3.5 A50.5 50.5 0 1 1 53.99 3.5 Z M54 18 A36 36 0 1 0 54.01 18 Z" fill="#05070C"/>';
  s+='<path fill-rule="evenodd" d="M54 4.8 A49.2 49.2 0 1 1 53.99 4.8 Z M54 13 A41 41 0 1 0 54.01 13 Z" fill="url(#mdIron)" filter="url(#mdHam)"/>';
  s+='<circle cx="54" cy="54" r="48.4" fill="none" stroke="url(#mdBevel)" stroke-width="1.6"/>';
  s+='<circle cx="54" cy="54" r="48.6" fill="none" stroke="url(#mdRim)" stroke-width="2" opacity=".75"/>';
  s+='<circle cx="54" cy="54" r="45.4" fill="none" stroke="#000000AA" stroke-width="1.1"/>';
  s+='<circle cx="54" cy="54" r="41.6" fill="none" stroke="url(#mdBand)" stroke-width="6.4"/>';
  for(var a=0;a<360;a+=10){var p1=P(a,38.8),p2=P(a,44.4);s+='<line x1="'+p1[0]+'" y1="'+p1[1]+'" x2="'+p2[0]+'" y2="'+p2[1]+'" stroke="#00000055" stroke-width=".8"/>';}
  s+='<path d="M'+P(200,44.2)+' A44.2 44.2 0 0 1 '+P(290,44.2)+'" fill="none" stroke="#FFF6DD" stroke-width="1" opacity=".75" stroke-linecap="round"/>';
  s+='<circle cx="54" cy="54" r="38" fill="none" stroke="#000" stroke-width="2.4"/>';
  s+='<circle cx="54" cy="54" r="36.6" fill="none" stroke="#FFFFFF1E" stroke-width=".8"/>';
  if(!thin)[40,140,220,320].forEach(function(a){s+=riv(a,46.9,2.7);});
  return s+'</svg>';
}
document.querySelectorAll('.medal').forEach(function(el){
  el.innerHTML='<div class="md-por">'+el.innerHTML+'</div>'+ring(el.classList.contains('thin'));
});
})();
