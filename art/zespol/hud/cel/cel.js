// hud.cel: herby (jednobarwne sylwetki SVG) i żelazny medalion z hud.postac. Makiety, nie kod gry.
// <span class="med" data-h="goblin">…</span> → pierścień medalionu + łupkowa tarcza + herb; inne [data-h] → sam herb.
(function(){
var DEF='<svg width="0" height="0" style="position:absolute"><defs>'+
 '<linearGradient id="cBand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--lampHot)"/><stop offset=".3" style="stop-color:var(--hud-edge)"/><stop offset=".55" style="stop-color:var(--hud-edge2)"/><stop offset=".8" style="stop-color:var(--hud-edge)"/><stop offset="1" stop-color="#3A2A12"/></linearGradient>'+
 '<linearGradient id="cElite" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFF0C0"/><stop offset=".35" stop-color="#E8B85A"/><stop offset=".7" stop-color="#8A6420"/><stop offset="1" stop-color="#FFE3A0"/></linearGradient>'+
 '<linearGradient id="cBoss" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFD08A"/><stop offset=".35" stop-color="#FF9F1C"/><stop offset=".7" stop-color="#7A4210"/><stop offset="1" stop-color="#FFB35C"/></linearGradient>'+
 '<linearGradient id="cRed" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFB0A0"/><stop offset=".4" stop-color="#E0574A"/><stop offset="1" stop-color="#5A1410"/></linearGradient>'+
 '<linearGradient id="cShield" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#DDF0FF"/><stop offset=".45" stop-color="#6FB4F0"/><stop offset="1" stop-color="#22406A"/></linearGradient>'+
 '<linearGradient id="cIron" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A5470"/><stop offset="1" stop-color="#151A28"/></linearGradient>'+
 '<radialGradient id="cRiv" cx=".35" cy=".35" r=".7"><stop offset="0" stop-color="#FFF0C8"/><stop offset=".5" stop-color="#B98A4A"/><stop offset="1" stop-color="#2A1C0A"/></radialGradient>'+
 '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin',DEF);

// pierścień medalionu skopiowany z hud.postac (ta sama sylwetka w całej rodzinie)
function ring(){
  var s='<svg class="mring" viewBox="0 0 108 108">';
  s+='<path d="M54 2 L62 12 L46 12 Z" fill="url(#cIron)" stroke="#000" stroke-width="1.5"/>';
  s+='<circle cx="54" cy="54" r="49" fill="#06080E"/>';
  s+='<circle cx="54" cy="54" r="47" fill="url(#cIron)" stroke="#000" stroke-width="1.5"/>';
  s+='<circle class="band" cx="54" cy="54" r="41.5" fill="none" stroke="url(#cBand)" stroke-width="7"/>';
  s+='<circle cx="54" cy="54" r="45.5" fill="none" stroke="#FFFFFF22" stroke-width="1"/>';
  s+='<circle cx="54" cy="54" r="37.2" fill="none" stroke="#000" stroke-width="2"/>';
  for(var a=0;a<360;a+=30){var r=Math.PI*a/180;
    s+='<line x1="'+(54+Math.cos(r)*38.5)+'" y1="'+(54+Math.sin(r)*38.5)+'" x2="'+(54+Math.cos(r)*44.5)+'" y2="'+(54+Math.sin(r)*44.5)+'" stroke="#00000088" stroke-width="1.2"/>';}
  [45,135,225,315].forEach(function(a){var r=Math.PI*a/180;s+='<circle cx="'+(54+Math.cos(r)*46.5)+'" cy="'+(54+Math.sin(r)*46.5)+'" r="2.6" fill="url(#cRiv)" stroke="#000" stroke-width=".6"/>';});
  return s+'</svg>';
}

// herby w polu 64×64: f = wypełniony kształt (dziury przez evenodd), s = linia [d, grubość]
var H={
 goblin:[ // wódz goblinów: głowa z uszami-ostrzami pod koroną z rogów
  ['f','M18 21 L21 7 L26 15 L32 5 L38 15 L43 7 L46 21 Q32 15 18 21Z'],
  ['f','M20 27 Q20 18 32 17 Q44 18 44 27 L44 37 Q44 49 32 53 Q20 49 20 37Z M23 30 L30 33 L29 35.5 L23 33.5Z M41 30 L34 33 L35 35.5 L41 33.5Z M25 42 Q32 46.5 39 42 L37.5 46 L35.5 44.6 L34 47 L32 45.6 L30 47 L28.5 44.6 L26.5 46Z M31 36 L33 36 L34 40 L30 40Z'],
  ['f','M21 28 L3 19 L9 30 L20 38Z M43 28 L61 19 L55 30 L44 38Z']],
 zwiad:[ // goblin zwiadowca: głowa w kapturze
  ['f','M13 34 Q12 7 32 5 Q52 7 51 34 L45 26 Q32 15 19 26Z'],
  ['f','M20 30 Q20 21 32 20 Q44 21 44 30 L44 38 Q44 50 32 54 Q20 50 20 38Z M23 33 L30 35.5 L29 38 L23 36Z M41 33 L34 35.5 L35 38 L41 36Z M26 44 Q32 48 38 44 L36.5 47.5 Q32 49.5 27.5 47.5Z'],
  ['f','M20 31 L5 26 L10 35 L20 40Z M44 31 L59 26 L54 35 L44 40Z']],
 wilk:[
  ['f','M13 6 L25 21 L39 21 L51 6 L53 27 Q56 36 47 45 L38 56 L32 60 L26 56 L17 45 Q8 36 11 27Z M20 31 L28 34 L27 37 L20 35Z M44 31 L36 34 L37 37 L44 35Z M28 48 L36 48 L32 53Z M18 12 L22 19 L19 21Z M46 12 L42 19 L45 21Z']],
 lisz:[
  ['f','M15 14 L17 2 L24 9 L32 1 L40 9 L47 2 L49 14 Q32 8 15 14Z'],
  ['f','M14 31 Q14 13 32 13 Q50 13 50 31 Q50 39 44 43 L44 52 L20 52 L20 43 Q14 39 14 31Z M18.5 30 a5.5 5.5 0 1 0 11 0 a5.5 5.5 0 1 0 -11 0Z M34.5 30 a5.5 5.5 0 1 0 11 0 a5.5 5.5 0 1 0 -11 0Z M32 36 L29 42 L35 42Z M25 46 h2.4 v6 h-2.4Z M30.8 46 h2.4 v6 h-2.4Z M36.6 46 h2.4 v6 h-2.4Z']],
 luk:[
  ['s','M22 5 Q52 32 22 59',5],['s','M22 5 L22 59',1.6],['s','M7 32 L50 32',3],
  ['f','M57 32 L46 26 L48 32 L46 38Z'],['s','M12 32 L6 26 M12 32 L6 38 M17 32 L11 26 M17 32 L11 38',2]],
 niedzwiedz:[
  ['f','M10 19 A8.5 8.5 0 1 1 24 11 Q32 8.5 40 11 A8.5 8.5 0 1 1 54 19 Q57 27 55 37 Q52 53 32 57 Q12 53 9 37 Q7 27 10 19Z M14 16 a3.5 3.5 0 1 0 7 0 a3.5 3.5 0 1 0 -7 0Z M43 16 a3.5 3.5 0 1 0 7 0 a3.5 3.5 0 1 0 -7 0Z M21.5 30 a2.8 2.8 0 1 0 5.6 0 a2.8 2.8 0 1 0 -5.6 0Z M36.9 30 a2.8 2.8 0 1 0 5.6 0 a2.8 2.8 0 1 0 -5.6 0Z M22 45 Q32 34 42 45 Q32 54 22 45Z M28 41 L36 41 L32 46Z']],
 skorpion:[
  ['s','M27 31 Q17 26 17 15 M37 31 Q47 26 47 15',4],
  ['f','M11 16 Q12 4 21 8 L19 13 L23 15 Q17 21 11 16Z M53 16 Q52 4 43 8 L45 13 L41 15 Q47 21 53 16Z'],
  ['s','M27 36 L14 33 M27 40 L12 42 M27 44 L14 50 M37 36 L50 33 M37 40 L52 42 M37 44 L50 50',2.6],
  ['f','M26 31 Q32 24 38 31 L38 45 Q32 51 26 45Z'],
  ['s','M32 47 Q33 60 44 58 Q56 55 53 43 Q51 35 45 36',5],
  ['f','M46 37 L39 31 L48 30Z']],
 helm:[
  ['f','M12 36 Q12 10 32 8 Q52 10 52 36 L52 54 L40 54 L40 38 L24 38 L24 54 L12 54Z M17 28 L47 28 L47 32 L17 32Z']],
 mroz:[['s','M32 5 V59 M8.6 18.5 L55.4 45.5 M8.6 45.5 L55.4 18.5',4],['s','M25 9 L32 16 L39 9 M25 55 L32 48 L39 55 M9 27 L18 24 L15 15 M55 37 L46 40 L49 49 M9 37 L18 40 L15 49 M55 27 L46 24 L49 15',3.2]],
 ogien:[['f','M32 3 Q45 17 44 30 Q51 25 49 15 Q61 30 55 45 Q50 59 32 61 Q14 59 9 45 Q5 31 17 19 Q17 30 24 33 Q19 17 32 3Z M32 35 Q41 43 38.5 51 Q32 57 25.5 51 Q23 43 32 35Z']],
 jad:[['f','M32 5 Q49 28 49 41 A17 17 0 0 1 15 41 Q15 28 32 5Z M24 40 Q24 34 28 30 Q26 38 30 44 Q25 46 24 40Z']],
 wir:[['s','M33 31 a3.5 3.5 0 1 0 3 4.5 M29 23 a10.5 10.5 0 1 1 -9.5 13 M37 12 a20.5 20.5 0 1 1 -27.5 13',5.5]],
 czaszka:[['f','M14 30 Q14 10 32 10 Q50 10 50 30 Q50 38 44 42 L44 52 L20 52 L20 42 Q14 38 14 30Z M18.5 29 a5.5 5.5 0 1 0 11 0 a5.5 5.5 0 1 0 -11 0Z M34.5 29 a5.5 5.5 0 1 0 11 0 a5.5 5.5 0 1 0 -11 0Z M32 35 L29 41 L35 41Z M25 46 h2.4 v6 h-2.4Z M30.8 46 h2.4 v6 h-2.4Z M36.6 46 h2.4 v6 h-2.4Z']],
 tarcza:[['f','M32 4 L54 12 Q55 42 32 60 Q9 42 10 12Z M32 12 L47 17.5 Q47 38 32 51Z']],
 klodka:[['s','M22 29 V21 a10 10 0 0 1 20 0 V29',5.5],['f','M14 28 h36 v28 h-36Z M29 38 a3 3 0 1 1 6 0 L34 48 L30 48 L31 41 A3 3 0 0 1 29 38Z']],
 miecz:[['f','M32 2 L36.5 9 L36.5 40 L27.5 40 L27.5 9Z M31 10 L33 10 L33 38 L31 38Z'],['f','M16 40 h32 v5.5 h-32Z M29.5 45.5 h5 v10 h-5Z M27.5 58.5 a4.5 4.5 0 1 0 9 0 a4.5 4.5 0 1 0 -9 0Z']],
 wybuch:[['f','M32 3 L37 22 L55 9 L43 27 L61 32 L43 37 L55 55 L37 42 L32 61 L27 42 L9 55 L21 37 L3 32 L21 27 L9 9 L27 22Z M32 24 L36 32 L32 40 L28 32Z']],
 mikstura:[['f','M26 5 h12 v5 h-2.5 v9 Q51 25 51 40 A19 19 0 0 1 13 40 Q13 25 28.5 19 V10 H26Z M19 40 Q20 34 26 31 Q23 38 25 46 Q19 46 19 40Z']]
};
function herb(k){
  var a=H[k]; if(!a) return '';
  var u='',t='';
  a.forEach(function(p){
    if(p[0]=='f'){u+='<path class="u" d="'+p[1]+'" fill="#0A0D14" stroke="#0A0D14" stroke-width="3" stroke-linejoin="round" fill-rule="evenodd"/>';
      t+='<path d="'+p[1]+'" fill="currentColor" fill-rule="evenodd"/>';}
    else {u+='<path class="u" d="'+p[1]+'" fill="none" stroke="#0A0D14" stroke-width="'+(p[2]+3)+'" stroke-linecap="round" stroke-linejoin="round"/>';
      t+='<path d="'+p[1]+'" fill="none" stroke="currentColor" stroke-width="'+p[2]+'" stroke-linecap="round" stroke-linejoin="round"/>';}
  });
  return '<svg class="hs" viewBox="0 0 64 64">'+u+t+'</svg>';
}
document.querySelectorAll('[data-h]').forEach(function(el){
  var h=herb(el.dataset.h);
  if(el.classList.contains('med')) el.insertAdjacentHTML('afterbegin',ring()+'<span class="por">'+h+'</span>');
  else el.insertAdjacentHTML('afterbegin',h);
});
})();
