// hud.kontrolki: jednobarwne ikony kontrolek (SVG, currentColor) zamiast emoji. Użycie: <svg class="ico"><use href="#k-lock"/></svg>
(function(){
var S='fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';
var I={
 cv:'<path d="M3 5l5 5 5-5" '+S+'/>',
 cr:'<path d="M6 3l5 5-5 5" '+S+'/>',
 lock:'<rect x="3" y="7" width="10" height="7.5" rx="1.5" fill="currentColor"/><path d="M5 7V5a3 3 0 0 1 6 0v2" '+S+'/>',
 spk:'<path d="M2 6h3l4-3v10l-4-3H2z" fill="currentColor"/><path d="M11 5.5a3.5 3.5 0 0 1 0 5M12.8 3.6a6 6 0 0 1 0 8.8" '+S+' stroke-width="1.6"/>',
 mute:'<path d="M2 6h3l4-3v10l-4-3H2z" fill="currentColor"/><path d="M11 6l4 4M15 6l-4 4" '+S+' stroke-width="1.6"/>',
 note:'<path d="M6 12.5V3.5l8-2v9" '+S+' stroke-width="1.6"/><circle cx="4.3" cy="12.5" r="2.2" fill="currentColor"/><circle cx="12.3" cy="10.5" r="2.2" fill="currentColor"/>',
 leaf:'<path d="M3 13C3 7 7 3 14 2.5 13.5 9.5 9 13 3 13z" fill="currentColor"/><path d="M3 13l6-6" stroke="#0B0F18" stroke-width="1.3" stroke-linecap="round"/>',
 eye:'<path d="M1.5 8S4 3.5 8 3.5 14.5 8 14.5 8 12 12.5 8 12.5 1.5 8 1.5 8z" '+S+' stroke-width="1.6"/><circle cx="8" cy="8" r="2.2" fill="currentColor"/>',
 cam:'<rect x="1.5" y="4.5" width="13" height="9" rx="1.5" fill="currentColor"/><path d="M5 4.5l1.2-2h3.6l1.2 2" fill="currentColor"/><circle cx="8" cy="9" r="2.4" fill="#0B0F18"/>',
 clock:'<circle cx="8" cy="8" r="6" '+S+' stroke-width="1.8"/><path d="M8 4.5V8l2.5 1.5" '+S+' stroke-width="1.8"/>',
 warn:'<path d="M8 1.8L15 14H1z" fill="currentColor"/><path d="M8 6v3.6M8 11.6v.1" stroke="#1A0604" stroke-width="1.9" stroke-linecap="round"/>',
 check:'<path d="M3 8.5l3.2 3.2L13 4.8" '+S+' stroke-width="2.4"/>'
};
var d='<svg width="0" height="0" style="position:absolute"><defs>';
for (var k in I) d+='<symbol id="k-'+k+'" viewBox="0 0 16 16">'+I[k]+'</symbol>';
document.body.insertAdjacentHTML('afterbegin', d+'</defs></svg>');
})();
