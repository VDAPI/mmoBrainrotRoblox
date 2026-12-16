// lowienie.karta_polowu: ikony SVG (ryba, mątwa, perła, skrzynia, esencje, moneta) i scena nad wodą.
// <i data-ic="fish" data-c="#B89B5A"></i> → <svg>. Kolory ryb z Data/Items/Materials (6. pole).
(function(){
var n=0;
function sh(c,k){ // rozjaśnij / przyciemnij hex
  var v=parseInt(c.slice(1),16),r=v>>16,g=v>>8&255,b=v&255;
  function f(x){return Math.max(0,Math.min(255,Math.round(k>0?x+(255-x)*k:x*(1+k))));}
  return '#'+((1<<24)+(f(r)<<16)+(f(g)<<8)+f(b)).toString(16).slice(1);
}
var I={
fish:function(c){var id='g'+(n++);return '<svg viewBox="0 0 64 64"><defs><linearGradient id="'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+sh(c,.35)+'"/><stop offset=".55" stop-color="'+c+'"/><stop offset="1" stop-color="'+sh(c,-.45)+'"/></linearGradient></defs>'+
 '<path d="M44 32 L60 20 Q57 32 60 44 Z" fill="'+sh(c,-.25)+'" stroke="#0B0F18" stroke-width="2" stroke-linejoin="round"/>'+
 '<path d="M22 19 Q30 9 40 18 Z" fill="'+sh(c,-.2)+'" stroke="#0B0F18" stroke-width="2" stroke-linejoin="round"/>'+
 '<path d="M5 32 Q14 16 30 17 Q44 18 49 32 Q44 46 30 47 Q14 48 5 32 Z" fill="url(#'+id+')" stroke="#0B0F18" stroke-width="2.4" stroke-linejoin="round"/>'+
 '<path d="M24 41 Q30 50 36 44" fill="'+sh(c,-.2)+'" stroke="#0B0F18" stroke-width="1.6"/>'+
 '<path d="M17 22 Q14 32 17 42" fill="none" stroke="#0B0F18" stroke-opacity=".55" stroke-width="1.6"/>'+
 '<path d="M24 26 q3 3 0 6 M30 24 q3 3 0 6 M36 25 q3 3 0 6 M27 33 q3 3 0 6 M33 32 q3 3 0 6" fill="none" stroke="'+sh(c,.5)+'" stroke-opacity=".6" stroke-width="1.3"/>'+
 '<path d="M10 28 Q20 20 32 21" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="2" stroke-linecap="round"/>'+
 '<circle cx="12" cy="29" r="3.2" fill="#fff" stroke="#0B0F18" stroke-width="1.2"/><circle cx="11.5" cy="29" r="1.6" fill="#0B0F18"/></svg>';},
squid:function(c){var id='g'+(n++);return '<svg viewBox="0 0 64 64"><defs><linearGradient id="'+id+'" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="'+sh(c,.35)+'"/><stop offset="1" stop-color="'+sh(c,-.4)+'"/></linearGradient></defs>'+
 '<path d="M8 22 Q20 18 34 22 L36 42 Q20 46 8 42 Q2 32 8 22 Z" fill="url(#'+id+')" stroke="#0B0F18" stroke-width="2.4" stroke-linejoin="round"/>'+
 '<path d="M8 22 Q4 32 8 42" fill="none" stroke="'+sh(c,-.35)+'" stroke-width="5"/>'+
 '<path d="M35 25 Q48 20 60 24 M35 29 Q50 28 61 31 M35 33 Q50 35 61 38 M35 37 Q48 42 59 45 M35 40 Q44 48 54 52" fill="none" stroke="#0B0F18" stroke-width="5" stroke-linecap="round"/>'+
 '<path d="M35 25 Q48 20 60 24 M35 29 Q50 28 61 31 M35 33 Q50 35 61 38 M35 37 Q48 42 59 45 M35 40 Q44 48 54 52" fill="none" stroke="'+c+'" stroke-width="2.6" stroke-linecap="round"/>'+
 '<path d="M14 27 Q22 23 30 25" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="2" stroke-linecap="round"/>'+
 '<circle cx="31" cy="31" r="3.4" fill="#FFF3C0" stroke="#0B0F18" stroke-width="1.2"/><rect x="29.5" y="30.2" width="3" height="1.6" rx=".8" fill="#0B0F18"/></svg>';},
pearl:function(c){var id='g'+(n++),dark=c<'#8';return '<svg viewBox="0 0 64 64"><defs><radialGradient id="'+id+'" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="'+(dark?'#8A8AA8':c)+'"/><stop offset=".8" stop-color="'+(dark?'#22222E':'#C9C2B4')+'"/><stop offset="1" stop-color="'+(dark?'#101018':'#8F8A80')+'"/></radialGradient></defs>'+
 '<path d="M6 46 Q4 30 16 26 L48 26 Q60 30 58 46 Q46 56 32 56 Q18 56 6 46 Z" fill="#C9B79A" stroke="#0B0F18" stroke-width="2.2" stroke-linejoin="round"/>'+
 '<path d="M12 44 L18 52 M22 47 L25 55 M32 48 L32 56 M42 47 L39 55 M52 44 L46 52" stroke="#8E7A5C" stroke-width="1.6"/>'+
 '<path d="M10 40 Q32 30 54 40 Q32 48 10 40 Z" fill="#5A3E3A" stroke="#0B0F18" stroke-width="1.6"/>'+
 '<circle cx="32" cy="30" r="15" fill="url(#'+id+')" stroke="#0B0F18" stroke-width="2.2"/>'+
 '<ellipse cx="26" cy="24" rx="5" ry="3" fill="#fff" opacity=".8" transform="rotate(-30 26 24)"/></svg>';},
chest:function(){return '<svg viewBox="0 0 64 64">'+
 '<path d="M8 54 Q14 40 10 30 M54 54 Q50 44 56 34" fill="none" stroke="#2E6A4A" stroke-width="3" stroke-linecap="round"/>'+
 '<path d="M8 30 Q8 14 32 14 Q56 14 56 30 Z" fill="#6B4528" stroke="#0B0F18" stroke-width="2.4" stroke-linejoin="round"/>'+
 '<path d="M14 30 Q14 18 32 18 M50 30 Q50 18 32 18" fill="none" stroke="#8A5E38" stroke-width="2"/>'+
 '<rect x="8" y="30" width="48" height="24" rx="2" fill="#5A3A22" stroke="#0B0F18" stroke-width="2.4"/>'+
 '<path d="M8 40 H56" stroke="#3E2816" stroke-width="2"/>'+
 '<rect x="17" y="14.5" width="6" height="39" fill="#B88A3E" stroke="#0B0F18" stroke-width="1.6"/><rect x="41" y="14.5" width="6" height="39" fill="#B88A3E" stroke="#0B0F18" stroke-width="1.6"/>'+
 '<rect x="27" y="26" width="10" height="12" rx="2" fill="#E8C25A" stroke="#0B0F18" stroke-width="1.8"/><circle cx="32" cy="31" r="1.8" fill="#0B0F18"/>'+
 '<path d="M30 24 Q38 6 50 10" fill="none" stroke="#FFE7A0" stroke-width="2" stroke-opacity=".0"/>'+
 '<circle cx="12" cy="50" r="2" fill="#9FD0E0" opacity=".8"/><circle cx="52" cy="22" r="1.6" fill="#9FD0E0" opacity=".8"/><circle cx="48" cy="48" r="1.3" fill="#9FD0E0" opacity=".7"/></svg>';},
ice:function(){return I.chest().replace(/#6B4528/g,'#6A8CA8').replace(/#5A3A22/g,'#4E6E8A').replace(/#8A5E38/g,'#A8D0EC').replace(/#3E2816/g,'#36506A');},
dust:function(){return '<svg viewBox="0 0 24 24"><circle cx="8" cy="15" r="4" fill="#B58CF0" stroke="#0B0F18"/><circle cx="15" cy="10" r="3.4" fill="#C9A8FF" stroke="#0B0F18"/><circle cx="16" cy="17" r="2.6" fill="#8E5BD8" stroke="#0B0F18"/><circle cx="7" cy="7" r="1.6" fill="#E0CCFF"/></svg>';},
shard:function(){return '<svg viewBox="0 0 24 24"><path d="M12 2 L18 10 L13 22 L6 11 Z" fill="#7FD8F0" stroke="#0B0F18" stroke-width="1.4" stroke-linejoin="round"/><path d="M12 2 L13 22 M6 11 L18 10" stroke="#fff" stroke-opacity=".5"/></svg>';},
crystal:function(){return '<svg viewBox="0 0 24 24"><path d="M7 9 L10 2 L13 9 L11 22 L8 22 Z" fill="#5A9CFF" stroke="#0B0F18" stroke-width="1.3" stroke-linejoin="round"/><path d="M13 11 L16 5 L19 11 L17 21 L14 21 Z" fill="#8FC0FF" stroke="#0B0F18" stroke-width="1.3" stroke-linejoin="round"/><path d="M10 2 L9.5 22" stroke="#fff" stroke-opacity=".5"/></svg>';},
coin:function(){return '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.5" fill="#E8B83A" stroke="#0B0F18" stroke-width="1.6"/><circle cx="12" cy="12" r="6.5" fill="none" stroke="#A8761C" stroke-width="1.4"/><path d="M8 9 Q12 6 15 9" fill="none" stroke="#FFF0B0" stroke-width="1.4" stroke-linecap="round"/></svg>';},
wave:function(){return '<svg viewBox="0 0 24 24" width="14" height="14"><path d="M2 10 q3 -4 6 0 t6 0 t6 0 M2 16 q3 -4 6 0 t6 0 t6 0" fill="none" stroke="#6FD6E8" stroke-width="2.2" stroke-linecap="round"/></svg>';},
root:function(){return '<svg viewBox="0 0 64 64"><path d="M14 50 Q30 40 50 16" stroke="#0B0F18" stroke-width="9" stroke-linecap="round" fill="none"/><path d="M14 50 Q30 40 50 16" stroke="#B8C77A" stroke-width="6" stroke-linecap="round" fill="none"/><path d="M20 46 L12 56 M28 40 L24 54 M36 32 L42 44" stroke="#8E7A4A" stroke-width="2.4" stroke-linecap="round"/></svg>';}
};
document.querySelectorAll('[data-ic]').forEach(function(e){
  var s=I[e.getAttribute('data-ic')](e.getAttribute('data-c')||'#9DA3AB');
  var t=document.createElement('span'); t.innerHTML=s; var svg=t.firstChild;
  if(e.className) svg.setAttribute('class',e.className);
  e.replaceWith(svg);
});
})();
