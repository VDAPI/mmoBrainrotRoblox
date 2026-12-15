// hud.smierc: latarnia (SVG), pierścień odliczania, śnieg. data-f = siła płomienia 0..1, data-p = postęp 0..1.
(function(){
function lantern(f, id){
  var a = 0.25 + 0.75*f, s = 0.45 + 0.55*f;
  return '<svg viewBox="0 0 76 112" width="100%" height="100%"><defs>'+
  '<radialGradient id="fl'+id+'" cx="50%" cy="60%" r="50%"><stop offset="0" stop-color="#FFF6D8"/><stop offset=".45" stop-color="#FFD08A"/><stop offset="1" stop-color="#E0761E" stop-opacity="0"/></radialGradient>'+
  '<linearGradient id="ir'+id+'" x1="0" x2="1"><stop offset="0" stop-color="#1A2033"/><stop offset=".5" stop-color="#4A5570"/><stop offset="1" stop-color="#1A2033"/></linearGradient>'+
  '<linearGradient id="gl'+id+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFB35C" stop-opacity="'+(0.10+0.32*f)+'"/><stop offset="1" stop-color="#7A3A10" stop-opacity="'+(0.05+0.2*f)+'"/></linearGradient></defs>'+
  '<circle cx="38" cy="8" r="6" fill="none" stroke="url(#ir'+id+')" stroke-width="3"/>'+
  '<path d="M22 22 L54 22 L60 30 L16 30 Z" fill="url(#ir'+id+')" stroke="#05070D" stroke-width="1.5"/>'+
  '<rect x="34" y="13" width="8" height="10" fill="#2A3248"/>'+
  '<path d="M19 30 L57 30 L53 86 L23 86 Z" fill="url(#gl'+id+')" stroke="#05070D" stroke-width="1.5"/>'+
  '<g transform="translate(38 64) scale('+s+')" opacity="'+a+'"><ellipse cx="0" cy="0" rx="16" ry="24" fill="url(#fl'+id+')"/><path d="M0 -16 C7 -6 7 4 0 10 C-7 4 -7 -6 0 -16Z" fill="#FFF4D6"/></g>'+
  '<path d="M19 30 L23 86 M57 30 L53 86 M38 30 L38 86" stroke="url(#ir'+id+')" stroke-width="3"/>'+
  '<path d="M14 86 L62 86 L58 96 L18 96 Z" fill="url(#ir'+id+')" stroke="#05070D" stroke-width="1.5"/>'+
  '<rect x="24" y="96" width="28" height="6" rx="2" fill="#1A2033"/></svg>';
}

// ikony rycinowe (poprawka po krytyku): jednobarwne, kontur + szrafura, kolor = currentColor
var ICO = {
 castle:'<path d="M3 21V9h3v2h2V9h3v3h2V9h3v2h2V9h3v12z" fill="currentColor" fill-opacity=".18" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M10 21v-4a2 2 0 0 1 4 0v4" fill="#0008" stroke="currentColor" stroke-width="1.4"/><path d="M12 9V3l4 1.5-4 1.5" fill="currentColor" stroke="currentColor" stroke-width="1.2" stroke-linejoin="round"/><path d="M5 14h1M18 14h1M5 17h1M18 17h1" stroke="currentColor" stroke-width="1.4"/>',
 lantern:'<circle cx="12" cy="3.2" r="1.6" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M7.5 7h9l1.5 2h-12z" fill="currentColor"/><path d="M7 9h10l-1 10H8z" fill="currentColor" fill-opacity=".2" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><path d="M12 11.5c1.6 1.8 1.6 3.6 0 5-1.6-1.4-1.6-3.2 0-5z" fill="currentColor"/><path d="M6 19h12l-1 2.2H7z" fill="currentColor"/>',
 shield:'<path d="M12 2.5l8 3v6c0 5-3.4 8.6-8 10-4.6-1.4-8-5-8-10v-6z" fill="currentColor" fill-opacity=".18" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 5.5v13M7 9.5h10" stroke="currentColor" stroke-width="1.4"/>',
 cross:'<path d="M10 3h4v6h6v4h-6v8h-4v-8H4V9h6z" fill="currentColor" stroke="currentColor" stroke-width=".6" stroke-linejoin="round"/>',
 grave:'<path d="M6 21V10a6 6 0 0 1 12 0v11z" fill="currentColor" fill-opacity=".2" stroke="currentColor" stroke-width="1.5"/><path d="M12 9v7M9.5 11.5h5" stroke="currentColor" stroke-width="1.6"/><path d="M3 21h18" stroke="currentColor" stroke-width="1.6"/>'
};
document.querySelectorAll('i.ico[data-i]').forEach(function(el){ el.innerHTML='<svg viewBox="0 0 24 24">'+(ICO[el.dataset.i]||'')+'</svg>'; });
// płyty z kutego żelaza: wnętrze + 4 nity
document.querySelectorAll('.iron').forEach(function(el){ el.insertAdjacentHTML('afterbegin','<div class="plate"></div><b class="rv tl"></b><b class="rv tr"></b><b class="rv bl"></b><b class="rv br"></b>'); });
var n=0;
document.querySelectorAll('.lan').forEach(function(el){ el.innerHTML = lantern(parseFloat(el.dataset.f||'1'), n++); });
document.querySelectorAll('.lantern-ring').forEach(function(el){
  var p = parseFloat(el.dataset.p||'0'), sz = el.offsetWidth||184, r = sz/2-8, c = 2*Math.PI*r;
  var svg = '<svg class="ring-svg" viewBox="0 0 '+sz+' '+sz+'" width="'+sz+'" height="'+sz+'">'+
   '<circle cx="'+sz/2+'" cy="'+sz/2+'" r="'+r+'" fill="none" stroke="#05080F" stroke-width="9"/>'+
   '<circle cx="'+sz/2+'" cy="'+sz/2+'" r="'+r+'" fill="none" stroke="#2C3A5C" stroke-width="5"/>'+
   '<circle cx="'+sz/2+'" cy="'+sz/2+'" r="'+r+'" fill="none" stroke="#FFB35C" stroke-width="5" stroke-linecap="round" stroke-dasharray="'+(c*(1-p))+' '+c+'" style="filter:drop-shadow(0 0 5px #FFB35C)"/>';
  for (var i=0;i<12;i++){ var a=i/12*2*Math.PI; svg+='<circle cx="'+(sz/2+Math.cos(a)*(r+9))+'" cy="'+(sz/2+Math.sin(a)*(r+9))+'" r="1.6" fill="#8A97B8"/>'; }
  el.insertAdjacentHTML('afterbegin', svg+'</svg>');
});
document.querySelectorAll('.snow').forEach(function(el){
  var k = parseInt(el.dataset.n||'60'), seed = 7, h='';
  function rnd(){ seed = (seed*9301+49297)%233280; return seed/233280; }
  for (var i=0;i<k;i++){ var s=1+rnd()*3; h+='<i style="left:'+(rnd()*100)+'%;top:'+(rnd()*100)+'%;width:'+s+'px;height:'+s+'px;opacity:'+(0.2+rnd()*0.6)+'"></i>'; }
  el.innerHTML = h;
});
})();
