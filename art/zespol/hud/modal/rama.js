// hud.okno: dokłada do każdego .ow stojaki (.st), mosiężne okucia narożne (SVG) i nity. Wołać przed kit.js.
(function(){
  var defs = '<svg width="0" height="0" style="position:absolute"><defs>' +
    '<linearGradient id="okb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--b1)"/><stop offset=".45" style="stop-color:var(--b2)"/><stop offset="1" style="stop-color:var(--b3)"/></linearGradient>' +
    '<radialGradient id="okr" cx=".35" cy=".35" r=".7"><stop offset="0" style="stop-color:var(--b1)"/><stop offset=".55" style="stop-color:var(--b2)"/><stop offset="1" style="stop-color:var(--b3)"/></radialGradient>' +
    '<symbol id="ok" viewBox="0 0 48 48">' +
      '<path d="M3 3H35C39 3 41 6 38 9C34 12 27 12 22 14C17 16 15 21 14 26C13 31 12 37 9 39C6 41 3 38 3 35Z" fill="url(#okb)" stroke="#120A04" stroke-width="1.4"/>' +
      '<path d="M7 7H31C27 9 22 9 18 11C13 14 11 18 10 23C9.4 27 8.6 31 7 33Z" fill="none" stroke="#FFF3D0" stroke-opacity=".35" stroke-width="1"/>' +
      '<path d="M15 15L22 18L25 25L18 22Z" fill="url(#okb)" stroke="#120A04" stroke-width="1"/>' +
      '<circle cx="10" cy="10" r="3.6" fill="url(#okr)" stroke="#120A04" stroke-width=".9"/>' +
      '<circle cx="29" cy="6.6" r="2" fill="url(#okr)" stroke="#120A04" stroke-width=".7"/>' +
      '<circle cx="6.6" cy="29" r="2" fill="url(#okr)" stroke="#120A04" stroke-width=".7"/>' +
    '</symbol></defs></svg>';
  document.body.insertAdjacentHTML('afterbegin', defs);
  document.querySelectorAll('.ow').forEach(function(w){
    var h = '<i class="st l"></i><i class="st r"></i>';
    ['tl','tr','bl','br'].forEach(function(c){ h += '<svg class="ok '+c+'"><use href="#ok"/></svg>'; });
    if (!w.classList.contains('tel') && !w.classList.contains('nonit')) {
      h += '<i class="nit" style="left:calc(var(--fw)/2 - 4.5px);top:50%"></i><i class="nit" style="right:calc(var(--fw)/2 - 4.5px);top:50%"></i>';
      h += '<i class="nit" style="left:50%;bottom:calc(var(--fw)/2 - 4.5px)"></i>';
    }
    w.insertAdjacentHTML('afterbegin', h);
  });
})();
