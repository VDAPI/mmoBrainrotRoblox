// lowienie.zamowienia: rycinowe ikony łowienia w stylu hud/okno/ryciny.js (te same gradienty ryC/ryB/ryG/ryA/ryR).
// Użycie: <i data-f="mackerel" data-c="b"></i>. Wołać PO ryciny.js (gradienty) i PRZED kit.js.
(function(){
var E = ' fill="none" stroke="#24150A" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"';
var FISH = '<path d="M3 16C7 9.5 13 7 19 7.5C23 8 25.5 11 26.5 13L30 9V23L26.5 19C25.5 21 23 24 19 24.5C13 25 7 22.5 3 16Z"/>' +
  '<circle cx="8.5" cy="14.6" r="1.3" fill="#24150A" stroke="none"/><path d="M12 11C13.5 13.5 13.5 18.5 12 21"'+E+'/>';
var F = {
 fish: FISH + '<path d="M16 12.5C18 14.5 21 14.5 23 13M16 19.5C18 17.5 21 17.5 23 19"'+E+'/>',
 mackerel: FISH + '<path d="M15 9.5L17 13M18.5 8.6L20.5 12.5M22 9.4L23.6 12.6M15.5 13.5L17.5 16.5M19 13L21 16.2"'+E+'/><path d="M13 18.5H25"'+E+'/>',
 cod: '<path d="M2.5 16C6 10 12 8 18.5 8.6C22.5 9 25 11.5 26 13.5L30 10.5V21.5L26 18.5C25 20.5 22.5 23 18.5 23.4C12 24 6 22 2.5 16Z"/><circle cx="7.6" cy="14.4" r="1.3" fill="#24150A" stroke="none"/><path d="M5 19.5C5.5 22 6.5 24 7.5 25.5M11 11C12.5 13.5 12.5 18.5 11 21M14 16H25"'+E+'/>',
 squid: '<path d="M10.5 16C9 21 7 24 3.5 26.5L5 28C9 25.5 11.5 22 13 16Z"/><path d="M13 16C12.6 22 11.5 26 9.5 29.5L11.5 30C14 26.5 15 22 15 16Z"/><path d="M15 16H17V30.5H15Z"/><path d="M19 16C19 22 20 26.5 22.5 30L20.5 29.5C18.5 26 17.4 22 17 16Z"/><path d="M21.5 16C23 21 25 24 28.5 26.5L27 28C23 25.5 20.5 22 19 16Z"/><path d="M16 2.5C21 6 22.5 11 21.5 16.5H10.5C9.5 11 11 6 16 2.5Z"/><circle cx="13.6" cy="12.6" r="1.1" fill="#24150A" stroke="none"/><circle cx="18.4" cy="12.6" r="1.1" fill="#24150A" stroke="none"/><path d="M13 7.5H19"'+E+'/>',
 eel: '<path d="M3 20C6 14 10 12 14 14.5S20 21 24 18.5S28.5 12 30 10.5L29 15C27.5 19 25 23.5 21 24S15 21 12 19S6 19.5 4.5 22.5Z"/><circle cx="27.3" cy="12.6" r="1" fill="#24150A" stroke="none"/>',
 pearl: '<path d="M16 29L4.5 21.5C3.5 17.5 5 14 8 12.5L16 15L24 12.5C27 14 28.5 17.5 27.5 21.5Z"/><path d="M16 29L9 20.5M16 29L12.5 18M16 29V16M16 29L19.5 18M16 29L23 20.5"'+E+'/><circle cx="16" cy="9.5" r="6.8" fill="url(#ryP)"/><circle cx="13.6" cy="7.2" r="2" fill="#FFFFFF" stroke="none" opacity=".9"/>',
 dust: '<path d="M16 3L18.3 10.2L25.5 12.5L18.3 14.8L16 22L13.7 14.8L6.5 12.5L13.7 10.2Z"/><path d="M25 18L26.2 21.3L29.5 22.5L26.2 23.7L25 27L23.8 23.7L20.5 22.5L23.8 21.3Z"/><path d="M7 20L8 22.5L10.5 23.5L8 24.5L7 27L6 24.5L3.5 23.5L6 22.5Z"/>',
 clock: '<circle cx="16" cy="16" r="12.5"/><path d="M16 8V16.5L21.5 19.5"'+E+' stroke-width="2"/><path d="M16 4.8V6.4M27.2 16H25.6M16 27.2V25.6M4.8 16H6.4"'+E+'/>',
 swap: '<path d="M5 12.5C6.5 7.5 11 4.5 16 4.5C20 4.5 23.5 6.5 25.5 9.5L27.5 6.5V14.5H19.5L22.5 12C21 9.5 18.5 8 16 8C12.5 8 9.5 10.5 8.5 13.5Z"/><path d="M27 19.5C25.5 24.5 21 27.5 16 27.5C12 27.5 8.5 25.5 6.5 22.5L4.5 25.5V17.5H12.5L9.5 20C11 22.5 13.5 24 16 24C19.5 24 22.5 21.5 23.5 18.5Z"/>',
 lock: '<path d="M10 14V10C10 6.5 12.7 4 16 4S22 6.5 22 10V14H19V10C19 8.3 17.7 7 16 7S13 8.3 13 10V14Z"/><rect x="6.5" y="14" width="19" height="14.5" rx="2.5"/><path d="M16 19V23.5"'+E+' stroke-width="2.2"/>',
 pin: '<path d="M16 30C16 30 6.5 19.5 6.5 12.5C6.5 7 10.8 3 16 3S25.5 7 25.5 12.5C25.5 19.5 16 30 16 30Z"/><circle cx="16" cy="12.5" r="3.6"'+E+'/>',
 rod: '<path d="M4 29L26 4" fill="none" stroke-width="3" stroke-linecap="round" style="stroke:inherit"/><path d="M4 29L26 4"'+E+' stroke="#F6E7C4" stroke-width="1"/><circle cx="9" cy="23.5" r="3.4"/><path d="M26 4C29 9 29.5 15 27.5 21" fill="none" stroke="#CFC4A8" stroke-width="1"/><path d="M27.5 21C26 22.5 26.5 24.5 28 24.5"'+E+' stroke="#CFC4A8"/>',
 hook: '<path d="M18 3V20C18 25 14.5 28.5 10.5 28.5S4 25.5 4 21.5L7.5 23.5C8 25 9 25.5 10.5 25.5C12.7 25.5 14.5 23.5 14.5 20.5V3Z"/><circle cx="16.2" cy="4.5" r="3"/>',
 chef: '<path d="M8 19C4.5 18 3 15 4 12C5 9 8 8 10 8.8C11 5.5 13.5 4 16 4S21 5.5 22 8.8C24 8 27 9 28 12C29 15 27.5 18 24 19V27H8Z"/><path d="M8 22.5H24M12.5 14V19M16 13V19M19.5 14V19"'+E+'/>',
 check: '<path d="M3 16.5L7 12.5L12.5 18L25 5.5L29 9.5L12.5 26Z"/>',
 chest: '<path d="M4 13C4 8 8 5.5 16 5.5S28 8 28 13V15H4Z"/><rect x="4" y="15" width="24" height="12.5" rx="1.5"/><rect x="13.5" y="12.5" width="5" height="6.5" rx="1"/><path d="M9 5.9V27.5M23 5.9V27.5"'+E+'/>'
};
var defs = '<svg width="0" height="0" style="position:absolute"><defs>' +
 '<radialGradient id="ryP" cx=".38" cy=".35" r=".7"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#E7E4F2"/><stop offset="1" stop-color="#9C98B4"/></radialGradient>';
for (var k in F) defs += '<symbol id="rf-'+k+'" viewBox="0 0 32 32">'+F[k]+'</symbol>';
defs += '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin', defs);
var G = { r:'ryR', b:'ryB', g:'ryG', a:'ryA' };
document.querySelectorAll('[data-f]').forEach(function(el){
  var g = G[el.getAttribute('data-c')] || 'ryC';
  el.classList.add('ry');
  el.innerHTML = '<svg viewBox="0 0 32 32" fill="url(#'+g+')" stroke="#120A04" stroke-width="1.3" stroke-linejoin="round" style="stroke:#120A04"><use href="#rf-'+el.getAttribute('data-f')+'"/></svg>' + el.innerHTML;
});
})();
