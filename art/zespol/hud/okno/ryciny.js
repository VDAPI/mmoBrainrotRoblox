// hud.okno: rycinowe ikony (jeden kształt, kremowy grawerunek, ciemny kontur) zamiast emoji.
// Użycie: <i data-i="sword"></i> albo <i data-i="potion" data-c="r"></i> (kolor żywiołu: r czerwony, b niebieski,
// g zielony, a bursztyn). Linie grawerunku (e) są ciemne, kształt bierze wypełnienie z gradientu.
(function(){
var E = ' fill="none" stroke="#24150A" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"';
var SW = '<path d="M16 1.5L18.6 5.5V19.5H13.4V5.5Z"/><rect x="8.5" y="19.5" width="15" height="3.2" rx="1.6"/><rect x="14.4" y="22.7" width="3.2" height="5.3" rx="1"/><circle cx="16" cy="29.4" r="2.2"/><path d="M16 5V18.5"'+E+'/>';
var I = {
 sword: '<g transform="rotate(45 16 16)">'+SW+'</g>',
 swords: '<g transform="translate(16 16) rotate(40) scale(.9) translate(-16 -16)">'+SW+'</g><g transform="translate(16 16) rotate(-40) scale(.9) translate(-16 -16)">'+SW+'</g>',
 shield: '<path d="M5.5 4.5H26.5V14C26.5 22 21.5 27 16 30.2C10.5 27 5.5 22 5.5 14Z"/><path d="M9 8H23V14C23 19.5 20 23.5 16 26C12 23.5 9 19.5 9 14Z"'+E+'/><path d="M16 8.5V25M9.5 14H22.5"'+E+'/>',
 helmet: '<path d="M5.5 23C5.5 12.5 9.5 5.5 16 5.5S26.5 12.5 26.5 23V27H19.5V19H12.5V27H5.5Z"/><path d="M16 5.8V15M8 20.5H12.5M19.5 20.5H24"'+E+'/>',
 potion: '<rect x="12" y="2.5" width="8" height="3.6" rx="1"/><path d="M13.2 6.1V12.6C8.6 14 5.8 17.4 5.8 21.4C5.8 26.4 10.4 30 16 30S26.2 26.4 26.2 21.4C26.2 17.4 23.4 14 18.8 12.6V6.1Z"/><path d="M8 20C12 22.4 19.5 17.6 24 20.2M12 24.5H12.1M17 26H17.1M20 23.6H20.1"'+E+'/>',
 meat: '<path d="M20 3.5C26 3.5 29.5 9 27.4 14.2C25.4 19.2 19.6 21.2 15.4 19.4L10.4 24.4C11.3 26.4 10 28.4 8 28.4C7.3 30.2 4.2 29.6 4 27.6C2 27.2 1.8 24 3.8 23.4C4 21.4 6.4 20.4 8 21.6L12.8 16.8C10.8 12 13.8 3.5 20 3.5Z"/><path d="M18 8C21 7.6 23.6 10 23.4 13M15.4 19.4L12.8 16.8"'+E+'/>',
 scroll: '<path d="M9 7H25V25H9Z"/><rect x="5.5" y="3.5" width="21" height="5.5" rx="2.75"/><rect x="5.5" y="23" width="21" height="5.5" rx="2.75"/><path d="M12 12.5H22M12 15.8H22M12 19H18.5"'+E+'/>',
 log: '<path d="M6 11.5H24C27.4 11.5 29.6 15 29.6 19S27.4 26.5 24 26.5H6C3.4 26.5 1.6 23 1.6 19S3.4 11.5 6 11.5Z"/><ellipse cx="24" cy="19" rx="3.6" ry="5.6" fill="#E9D3A6" stroke="#24150A" stroke-width="1"/><ellipse cx="24" cy="19" rx="1.7" ry="2.8"'+E+'/><path d="M5 16H19M7 21.5H18M10 11.5L8 7.5L11 8.4"'+E+'/>',
 chain: '<g fill="none" stroke-linecap="round"><g stroke="#120A04" stroke-width="5.4"><rect x="2.5" y="11.5" width="12" height="9" rx="4.5"/><rect x="17.5" y="11.5" width="12" height="9" rx="4.5"/><rect x="10" y="12.6" width="12" height="6.8" rx="3.4" transform="rotate(90 16 16)"/></g><g stroke="url(#ryC)" stroke-width="2.8"><rect x="2.5" y="11.5" width="12" height="9" rx="4.5"/><rect x="17.5" y="11.5" width="12" height="9" rx="4.5"/><rect x="10" y="12.6" width="12" height="6.8" rx="3.4" transform="rotate(90 16 16)"/></g></g>',
 ring: '<circle cx="16" cy="19.5" r="8.6" fill="none" stroke="#120A04" stroke-width="5.4"/><circle cx="16" cy="19.5" r="8.6" fill="none" stroke="url(#ryC)" stroke-width="2.9"/><path d="M11.5 9L16 3.5L20.5 9L16 12.6Z"/><path d="M11.5 9H20.5M16 3.5V12.6"'+E+'/>',
 glove: '<path d="M9 30V18.4L6.8 11.6C6.2 9.4 9 8.6 10 10.6L11.2 13.6V6.2C11.2 4 14.2 4 14.2 6.2V4.8C14.2 2.6 17.2 2.6 17.2 4.8V5.8C17.2 3.6 20.2 3.6 20.2 5.8V8.4C20.2 6.4 23.2 6.4 23.2 8.4V20C23.2 24.6 21.2 26.6 21.2 30Z"/><path d="M9 25H21.2M14.2 6V14M17.2 5.6V14M20.2 8V14.6"'+E+'/>',
 boot: '<path d="M9 3H19.4V16.8C19.4 18.8 21.2 19.8 24.2 20.4C27.6 21 29.2 23 29.2 25.6V28.6H5V24C8 22 9 20 9 17Z"/><path d="M5 25.2H29M9 7.5H19.4M12 11H16.5"'+E+'/>',
 ore: '<path d="M3.6 24.5L7 13L13.4 7.6L21.6 8.6L27.6 15L29.2 25.4L22 28.6H9.8Z"/><path d="M13.4 7.6L15.2 17L27.6 15M15.2 17L9.8 28.6M15.2 17L22 28.6M7 13L15.2 17"'+E+'/>',
 bow: '<path d="M9 2.5C25.5 7.5 25.5 24.5 9 29.5" fill="none" stroke="#120A04" stroke-width="5.4" stroke-linecap="round"/><path d="M9 2.5C25.5 7.5 25.5 24.5 9 29.5" fill="none" stroke="url(#ryC)" stroke-width="2.8" stroke-linecap="round"/><path d="M9 2.5V29.5" stroke="#E9D3A6" stroke-width="1"/><path d="M3 16H25"'+E+' stroke-width="1.8"/><path d="M24 12.6L30 16L24 19.4Z"/><path d="M3 16L1 13.4M3 16L1 18.6"'+E+'/>',
 axe: '<g transform="rotate(-18 16 16)"><rect x="13.4" y="2.5" width="3.2" height="28" rx="1.6"/><path d="M16.6 7.4C19.4 8 21.4 7.6 22.8 6.2C24.8 4.2 27.4 3 29.6 3.2C31 8.4 31 15.2 29.6 20.6C27.4 20.8 24.8 19.6 22.8 17.4C21.4 16 19.4 15.6 16.6 16.2Z"/><path d="M27.8 5.6C28.8 10 28.8 14.6 27.8 18.4M13.4 26H16.6"'+E+'/></g>',
 candle: '<path d="M16 1.8C19.2 5.6 19.2 8.8 16 10.6C12.8 8.8 12.8 5.6 16 1.8Z" fill="url(#ryA)"/><path d="M11 12.4H21V27H11Z"/><path d="M11 12.4C13 15 14 13.4 15 16.4C16 13.2 18.6 15 21 12.4"'+E+'/><ellipse cx="16" cy="27.6" rx="10" ry="2.6"/>',
 rope: '<g fill="none"><circle cx="16" cy="16" r="11.2" stroke="#120A04" stroke-width="5"/><circle cx="16" cy="16" r="11.2" stroke="url(#ryC)" stroke-width="2.6"/><circle cx="16" cy="16" r="6.6" stroke="#120A04" stroke-width="5"/><circle cx="16" cy="16" r="6.6" stroke="url(#ryC)" stroke-width="2.6"/><path d="M16 16C18 18 21 20 27 26" stroke="#120A04" stroke-width="5" stroke-linecap="round"/><path d="M16 16C18 18 21 20 27 26" stroke="url(#ryC)" stroke-width="2.6" stroke-linecap="round"/></g>',
 star: '<path d="M16 2.6L19.8 11.4L29.4 12.2L22.2 18.6L24.4 28L16 23L7.6 28L9.8 18.6L2.6 12.2L12.2 11.4Z"/><path d="M16 7.4V19.6"'+E+'/>',
 tower: '<path d="M8 30V12H5.5V4.5H10V7.5H13.2V4.5H18.8V7.5H22V4.5H26.5V12H24V30Z"/><path d="M13 30V24.4C13 21 19 21 19 24.4V30M15 13.5H17V17.5H15ZM8 12H24"'+E+'/>',
 wolf: '<path d="M5 5L11 10.6C13.4 9.8 18.6 9.8 21 10.6L27 5L26.4 14.6C27.4 17.4 28.4 19.6 28.4 21.8L20.4 28.8C18.2 30 13.8 30 11.6 28.8L3.6 21.8C3.6 19.6 4.6 17.4 5.6 14.6Z"/><path d="M9.6 16.8L13.8 18.4M22.4 16.8L18.2 18.4M14.2 24.4H17.8L16 26.4ZM7.4 8.2L8.8 12.8M24.6 8.2L23.2 12.8M16 11V20"'+E+'/>',
 herb: '<path d="M16 30.5C16 22 16.6 12 16 3.5" fill="none" stroke="#120A04" stroke-width="3.4" stroke-linecap="round"/><path d="M16 30.5C16 22 16.6 12 16 3.5" fill="none" stroke="url(#ryC)" stroke-width="1.6" stroke-linecap="round"/><path d="M16 23C9.6 23 5.4 18.4 4.2 12.4C10.6 12.2 15 16.4 16 23Z"/><path d="M16.4 16.6C22.4 16.8 26.8 12.6 27.8 6.6C21.6 6.4 17.2 10.4 16.4 16.6Z"/><path d="M16.2 9.6C12.6 9 10.8 6.4 10.6 2.8C14 3 16 5.6 16.2 9.6Z"/><path d="M15.4 22C12 19 9 16 6.4 13.8M17 15.8C20.4 13.2 23.6 10.2 26 7.8"'+E+'/>',
 crate: '<path d="M4.5 9H27.5V28H4.5Z"/><path d="M4.5 13.5H27.5M4.5 23.5H27.5M7 13.5L25 23.5M9.5 13.5V23.5M22.5 13.5V23.5"'+E+'/><path d="M3.5 5H28.5V9H3.5Z"/>',
 sun: '<circle cx="16" cy="16" r="6.4"/><path d="M16 1.5L18 7.4H14ZM16 30.5L14 24.6H18ZM1.5 16L7.4 14V18ZM30.5 16L24.6 18V14ZM5.7 5.7L11.2 8.6L8.6 11.2ZM26.3 26.3L20.8 23.4L23.4 20.8ZM26.3 5.7L23.4 11.2L20.8 8.6ZM5.7 26.3L8.6 20.8L11.2 23.4Z"/><path d="M13.4 14.6H13.5M18.5 14.6H18.6M13.2 18C15 19.6 17 19.6 18.8 18"'+E+'/>',
 calendar: '<rect x="4.5" y="6.5" width="23" height="22" rx="2.4"/><rect x="9" y="3" width="3" height="7" rx="1.2"/><rect x="20" y="3" width="3" height="7" rx="1.2"/><path d="M4.5 12.5H27.5M9.5 17H9.6M14 17H14.1M18.5 17H18.6M23 17H23.1M9.5 21.5H9.6M14 21.5H14.1M18.5 21.5H18.6M9.5 25.6H9.6M14 25.6H14.1"'+E+' stroke-width="2.2"/>',
 check: '<path d="M4 16.8L12.4 25L28 7.4" fill="none" stroke="#120A04" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 16.8L12.4 25L28 7.4" fill="none" stroke="url(#ryC)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
 hammer: '<rect x="14.4" y="11" width="3.2" height="19" rx="1.6"/><path d="M5 4.5H22L27 7V12.5L22 15H5Z"/><path d="M9.5 4.5V15M22 4.5V15"'+E+'/>',
 gem: '<path d="M8.5 5H23.5L29 12L16 28.5L3 12Z"/><path d="M3 12H29M8.5 5L12.4 12L16 28.5L19.6 12L23.5 5M12.4 12L16 5L19.6 12"'+E+'/>',
 flame: '<path d="M16 2.5C20 8 26 11.6 26 19.4C26 25.6 21.6 29.6 16 29.6S6 25.6 6 19.4C6 15 8.4 12.4 10.6 10.6C10.6 14 12 15.6 13.4 16.4C13 10.4 14.6 6 16 2.5Z"/><path d="M16 29.4C12.8 29.4 11 27 11 24.4C11 21 14 19.6 15.4 16.8C17.6 19.4 21 21.4 21 24.6C21 27.2 19 29.4 16 29.4Z"'+E+'/>',
 skull: '<path d="M16 3.5C9 3.5 5 8.6 5 14.6C5 18.6 6.8 20.8 9 22V27.5H23V22C25.2 20.8 27 18.6 27 14.6C27 8.6 23 3.5 16 3.5Z"/><path d="M8.8 15.4C8.8 13 13.6 12.6 13.6 15.4C13.6 18 8.8 18.2 8.8 15.4ZM18.4 15.4C18.4 12.6 23.2 13 23.2 15.4C23.2 18.2 18.4 18 18.4 15.4ZM16 18.6L14.4 22H17.6ZM12.6 24.4V27.4M16 24.4V27.4M19.4 24.4V27.4"'+E+'/>',
 hill: '<path d="M2 27.5L11.5 9L16.4 17.4L20.6 11.4L30 27.5Z"/><path d="M8.2 15.4L11.5 9L14.6 14.4L12.6 13.2L10.6 15.6ZM18.8 14L20.6 11.4L23 15.4L21.4 14.6Z" fill="#F7EFDF" stroke="#24150A" stroke-width=".9"/>',
 people: '<circle cx="11" cy="10" r="4.6"/><path d="M2.6 27.5C2.6 21 6.4 17 11 17S19.4 21 19.4 27.5Z"/><circle cx="21.6" cy="8.6" r="3.8"/><path d="M17.6 15.6C18.8 14.8 20.2 14.4 21.6 14.4C25.6 14.4 29.4 17.8 29.4 24H20.4"/>',
 coin: '<circle cx="16" cy="16" r="12" fill="url(#ryA)"/><circle cx="16" cy="16" r="8"'+E+'/><path d="M16 11V21M13 13.4H19"'+E+'/>',
 bag: '<path d="M11 10.6C10 8 11.6 5 13.4 4.6H18.6C20.4 5 22 8 21 10.6"'+E+' stroke-width="2.4"/><path d="M8.6 10.6H23.4C26 14 27.6 19.6 27 24C26.6 27 24.6 29 21.6 29H10.4C7.4 29 5.4 27 5 24C4.4 19.6 6 14 8.6 10.6Z"/><path d="M8.6 10.6C11 13.6 21 13.6 23.4 10.6M13.6 17.4H18.4V21.4H13.6Z"'+E+'/>'
};
var defs = '<svg width="0" height="0" style="position:absolute"><defs>'+
 '<linearGradient id="ryC" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6E2"/><stop offset=".55" stop-color="#E3CDA0"/><stop offset="1" stop-color="#A68A5C"/></linearGradient>'+
 '<linearGradient id="ryR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFB8A8"/><stop offset=".55" stop-color="#E0604E"/><stop offset="1" stop-color="#8E2A1E"/></linearGradient>'+
 '<linearGradient id="ryB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D2ECFF"/><stop offset=".55" stop-color="#7FB8E8"/><stop offset="1" stop-color="#3A6A9C"/></linearGradient>'+
 '<linearGradient id="ryG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E4F6C4"/><stop offset=".55" stop-color="#9CCB6A"/><stop offset="1" stop-color="#4E7A2E"/></linearGradient>'+
 '<linearGradient id="ryA" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF0B8"/><stop offset=".5" stop-color="#F3B54A"/><stop offset="1" stop-color="#A2621A"/></linearGradient>';
for (var k in I) defs += '<symbol id="ry-'+k+'" viewBox="0 0 32 32">'+I[k]+'</symbol>';
defs += '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin', defs);
var G = { r:'ryR', b:'ryB', g:'ryG', a:'ryA' };
document.querySelectorAll('[data-i]').forEach(function(el){
  var g = G[el.getAttribute('data-c')] || 'ryC';
  el.classList.add('ry');
  el.innerHTML = '<svg viewBox="0 0 32 32" fill="url(#'+g+')" stroke="#120A04" stroke-width="1.3" stroke-linejoin="round"><use href="#ry-'+el.getAttribute('data-i')+'"/></svg>' + el.innerHTML;
});
})();
