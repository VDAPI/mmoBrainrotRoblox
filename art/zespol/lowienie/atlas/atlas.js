// lowienie.atlas: rycinowe ryby i znaleziska (ten sam styl co hud/okno/ryciny.js: jeden kształt, kremowy lub
// barwiony gradient, ciemny kontur, ciemne linie grawerunku). Użycie: <i data-f="carp" data-t="gold"></i>;
// data-u="1" = sylwetka nieznanej ryby (ciemna, bez grawerunku). Wołać przed kit.js.
(function(){
var E = ' fill="none" stroke="#24150A" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"';
var EYE = function(x,y,r){ return '<circle cx="'+x+'" cy="'+y+'" r="'+(r||1.4)+'" fill="#24150A" stroke="none" style="opacity:var(--eng,1)"/>'; };
var CARP = '<path d="M11.5 9C13 6.2 15.6 4.7 19.6 5.3L20.6 8.7Z"/>' +
  '<path d="M3 16C6 9.5 12 7 18.5 8.2C22 8.9 24.6 11 25.8 13.4L30 9.5C30.6 13.6 30.6 18.4 30 22.5L25.8 18.6C24.6 21 22 23.1 18.5 23.8C12 25 6 22.5 3 16Z"/>' +
  '<path d="M14.5 22.8L16.5 26.5L19.5 23.2Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M11 10.6C9.6 13.6 9.6 18.4 11 21.4M14 12.4C15.4 13.4 16.8 13.4 18.2 12.4C19.6 13.4 21 13.4 22.4 12.4M13.6 16C15.2 17 16.8 17 18.2 16C19.6 17 21 17 22.6 16M14 19.6C15.4 20.6 16.8 20.6 18.2 19.6C19.6 20.6 21 20.6 22.4 19.6M3.6 16.4H6"'+E+'/></g>' + EYE(7.6,14.2);
var F = {
 carp: CARP,
 cod: CARP + '<path d="M4.4 18.4C4 20.2 4.4 21.6 5.4 22.6" style="opacity:var(--eng,1)"'+E+'/>',
 king: '<g transform="translate(0 3)">'+CARP+'</g><path d="M9.5 9.2L10.6 3.6L13.4 6.6L16 2L18.6 6.6L21.4 3.6L22.5 9.2Z"/><path d="M10.4 7.6H21.6" style="opacity:var(--eng,1)"'+E+'/>',
 pike: '<path d="M18.6 12.2L22.4 8.2L24.2 13.6Z"/><path d="M19.4 20.6L22 24.4L23.6 19.6Z"/>' +
  '<path d="M1.5 16.5C4 13.2 9.5 11.6 17 11.8C21 11.9 23.8 13 25.4 14.6L30.5 11.2C30.9 14.3 30.9 18.3 30.5 21.4L25.4 18.2C23.8 19.9 21 21 17 21.1C9.5 21.3 4 19.6 1.5 16.5Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M9 13.4V19.6M12.6 12.6V20.4M16.2 12.4V20.6M1.9 16.6H5.4"'+E+'/></g>' + EYE(6,15.1,1.2),
 mackerel: '<path d="M2 16C5 12.4 10.5 10.8 17 11.2C21 11.4 24 12.6 25.6 14.4L30.6 10.6C30 14 30 18 30.6 21.4L25.6 17.6C24 19.4 21 20.6 17 20.8C10.5 21.2 5 19.6 2 16Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M10 12.2C11.4 13.4 11.4 14.6 10 15.6M13.6 11.6C15 12.8 15 14 13.6 15M17.2 11.4C18.6 12.6 18.6 13.8 17.2 14.8M20.6 11.8C22 13 22 14.2 20.6 15.2M6 17.6C12 19.4 18 19.4 24.6 16.8"'+E+'/></g>' + EYE(6,14.8,1.2),
 spiky: '<path d="M9.5 9.6L10.6 4.2L13.2 8.2L15 3.2L17.2 7.8L19.6 3.8L21 9.4Z"/>' +
  '<path d="M3 16C6 9.8 12 7.6 18.5 8.6C22 9.2 24.6 11.2 25.8 13.4L30.4 8.8C30.8 13.4 30.8 18.6 30.4 23.2L25.8 18.6C24.6 20.8 22 22.8 18.5 23.4C12 24.4 6 22.2 3 16Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M11 10.8C9.6 13.6 9.6 18.4 11 21.2M14 13L20 15M14 17.6L21 18.4M3.6 16.4H6"'+E+'/></g>' + EYE(7.6,14.2),
 eel: '<path d="M2.5 14.5C4 11.5 7.5 11 10 13.2C12.5 15.4 14.5 16.4 17 14.6C19.6 12.6 22.6 10.4 26 11.4C28 12 29.5 13 30.5 14.6C28.5 14.4 27 14.2 25.6 14.8C23 15.8 21.4 18.4 17.8 19.6C14 20.8 11.6 18.6 9.4 17.2C7.4 15.9 5.4 16.4 3.4 17.6C2.4 16.8 2.2 15.6 2.5 14.5Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M11.6 16.6C13.8 18.4 16.4 18.4 19 16.6C21.4 14.8 23.4 13.4 26.4 13.4"'+E+'/></g>' + EYE(5.2,14.2,1.1),
 wyrm: '<path d="M8.6 12.6L9.4 8.4L12 13.4ZM15.6 15.4L17.2 11L19 14ZM22.4 11.6L24.6 8.4L25.4 12Z"/>' +
  '<path d="M2.5 14.5C4 11.5 7.5 11 10 13.2C12.5 15.4 14.5 16.4 17 14.6C19.6 12.6 22.6 10.4 26 11.4C28 12 29.5 13 30.5 14.6C28.5 14.4 27 14.2 25.6 14.8C23 15.8 21.4 18.4 17.8 19.6C14 20.8 11.6 18.6 9.4 17.2C7.4 15.9 5.4 16.4 3.4 17.6C2.4 16.8 2.2 15.6 2.5 14.5Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M11.6 16.6C13.8 18.4 16.4 18.4 19 16.6C21.4 14.8 23.4 13.4 26.4 13.4M2.8 15.6L5 15.8"'+E+'/></g>' + EYE(5.2,14,1.1),
 shark: '<path d="M14.4 12.6L18.4 4.6L21.6 13Z"/><path d="M12 20.5L10.2 26.4L16.4 21.2Z"/>' +
  '<path d="M2 17C5 13.4 10 12 16 12.2C20 12.4 24 13.6 26.6 15.3L30.6 10.6L29.6 17L30.6 23L26.4 19.2C24 21.2 19 22.4 13 22C8 21.7 4 20 2 17Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M9.6 15V18.6M11.2 14.8V18.8M12.8 14.7V18.8M3 18.4C4.5 19.4 6.5 19.6 8 19.2"'+E+'/></g>' + EYE(6.4,15.8,1.2),
 lantern: '<path d="M13 9.4C12 4.6 8.4 3 5 4.4" style="opacity:var(--eng,1)"'+E+'/><circle cx="4.6" cy="6.2" r="2.6" style="fill:var(--bulb,inherit)"/>' +
  '<path d="M5 18C5 12 10 8.5 16 8.5C21 8.5 24.5 11.5 25.5 14.5L30 11V24L25.5 20.5C24.2 23.6 20.6 26 16 26C10 26 5 23 5 18Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M5.3 19.4L7.4 18.2L9.2 19.8L11 18.4L12.6 19.8M5.6 17.2H12.4M17 11.4C19.4 13.6 19.4 20.4 17 22.8"'+E+'/></g>' + EYE(10.6,13.6,1.9),
 jaw: '<path d="M4.4 18C4.4 12 9.6 8.2 16 8.2C21 8.2 24.5 11.4 25.5 14.4L30.4 10.4V24.6L25.5 20.6C24.2 23.8 20.6 26.4 16 26.4C9.6 26.4 4.4 23 4.4 18Z"/>' +
  '<path d="M12 8.6L14.4 4L16.4 8.2L19 4.6L20.4 9.2Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M4.8 18H14M5.4 18L6.6 20.2L7.8 18L9 20.2L10.2 18L11.4 20.2L12.6 18M6 18L7.2 16L8.4 18L9.6 16L10.8 18L12 16"'+E+'/></g>' + EYE(10.8,13,1.7),
 catfish: '<path d="M13 11.2L16.5 7.4L19.6 11.6Z"/>' +
  '<path d="M2.5 17C3.5 12.5 8 10.5 14 10.8C19 11 23 12.4 25.5 14.2L30.5 11.2V22.6L25.5 19.6C22.6 21.6 18.4 22.8 13.5 22.8C7.5 22.8 3.3 20.6 2.5 17Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M4 18.6C2.6 21 1.6 23 1.2 25.6M5.8 19.4C5.2 22 5.4 24.6 6.2 26.6M3.8 15.4C2.4 13.8 1.6 11.8 1.2 9.4M2.8 17.4H7.4"'+E+'/></g>' + EYE(8,14.6,1.3),
 squid: '<path d="M8 13.6C5 12.6 3 12 1.4 10.4C3 13.2 4.6 14.6 7.6 15.4ZM7.8 16.6C5 17.2 3 18.6 1.4 21.2C3.8 20 5.6 19.4 8.2 18.8Z"/>' +
  '<path d="M11 9.8C16 8.4 24 8.8 28 12.4C30.6 14.6 30.6 17.4 28 19.6C24 23.2 16 23.6 11 22.2C8.6 20.8 7.6 18.6 7.6 16S8.6 11.2 11 9.8Z"/>' +
  '<g style="opacity:var(--eng,1)"><path d="M12.4 11C17 9.4 24.4 10 27.6 13.4M12.4 21C17 22.6 24.4 22 27.6 18.6"'+E+'/><path d="M17 14.4h.1M21 13.6h.1M19 17.4h.1M23.6 16.4h.1M15.2 18.6h.1" fill="none" stroke="#24150A" stroke-width="2.2" stroke-linecap="round"/></g>' + EYE(10.6,14.4,1.3),
 // znaleziska
 pearl: '<path d="M4 23C8 18 24 18 28 23C24 27.4 8 27.4 4 23Z"/><circle cx="16" cy="15" r="7.4"/><g style="opacity:var(--eng,1)"><path d="M12.4 12.2C13.2 10.8 14.4 10 15.8 9.8"'+E+'/></g>',
 drop: '<path d="M16 3C20 9.6 24.6 14.4 24.6 20.2C24.6 25.2 20.8 29 16 29S7.4 25.2 7.4 20.2C7.4 14.4 12 9.6 16 3Z"/><g style="opacity:var(--eng,1)"><path d="M11.6 20.6C11.8 23.2 13.4 24.8 15.6 25.2"'+E+'/></g>',
 crystal: '<path d="M16 2L22 10L19.6 28H12.4L10 10Z"/><path d="M6 13L10 11L11.4 24L7 27Z"/><path d="M26 13L22 11L20.6 24L25 27Z"/><g style="opacity:var(--eng,1)"><path d="M16 2.6V27.4M10.4 10.4L16 13L21.6 10.4"'+E+'/></g>',
 amulet: '<path d="M8 3.5C9 10 12 12.6 16 12.6S23 10 24 3.5" fill="none" stroke="#120A04" stroke-width="3.4"/><path d="M8 3.5C9 10 12 12.6 16 12.6S23 10 24 3.5" fill="none" stroke="#E3CDA0" stroke-width="1.6" style="opacity:var(--eng,1)"/><path d="M16 12L24 19.6L16 29.6L8 19.6Z"/><g style="opacity:var(--eng,1)"><circle cx="16" cy="20" r="2.8"'+E+'/></g>',
 feather: '<path d="M26.6 3C17 4.4 9.6 11.4 7.4 21.4L6.4 26.4L8.6 25.2C19 23 25.4 14.6 26.6 3Z"/><g style="opacity:var(--eng,1)"><path d="M24.6 5.4L4.6 29.4M18.4 9.2L18 14.4M14.6 13.2L13.8 18.6M20.8 13.2L15.6 15M17.6 17.6L12.6 19.4"'+E+'/></g>',
 core: '<path d="M16 2.5L27.6 9.2V22.8L16 29.5L4.4 22.8V9.2Z"/><g style="opacity:var(--eng,1)"><path d="M16 2.5V9.6M27.6 9.2L21.4 12.6M27.6 22.8L21.4 19.4M16 29.5V22.4M4.4 22.8L10.6 19.4M4.4 9.2L10.6 12.6"'+E+'/><circle cx="16" cy="16" r="5.4"'+E+'/></g>',
 dust: '<path d="M3.6 27C5 21.6 9.4 19 16 19S27 21.6 28.4 27Z"/><path d="M16 3.6L17.6 8.4L22.4 10L17.6 11.6L16 16.4L14.4 11.6L9.6 10L14.4 8.4Z"/><path d="M24.6 12.6L25.4 14.6L27.4 15.4L25.4 16.2L24.6 18.2L23.8 16.2L21.8 15.4L23.8 14.6Z"/>',
 blob: '<path d="M6 27C3 27 2.6 23.6 5 21.6C4 15.6 7 8.4 13 5.4C18.6 2.6 25.4 6 26.4 12.6C27.2 17 26.6 20 27.6 22C29.4 25 27.6 27.4 25 27C22.6 26.6 22 28.6 19.6 28.6C17.4 28.6 16.6 26.8 14.6 26.8C12.4 26.8 11.4 28.6 9.4 28.4C8 28.2 7.4 27 6 27Z"/>' + EYE(12.6,14.2,1.6) + EYE(19.6,14.2,1.6),
 root: '<path d="M16 3.5C14.4 9 15.8 13 15 17C12 17.6 8.6 20 7.6 24.6C10 22.4 12.4 21.6 14.6 21.4C13.8 24 13.6 26.8 14.6 29.4C15.6 26.6 16.6 24 17.4 21.4C19.8 21.6 22.4 22.4 24.6 24.6C23.6 20 20.2 17.6 17.2 17C16.8 13 18 8.6 16 3.5Z"/><g style="opacity:var(--eng,1)"><path d="M16 5V16.6"'+E+'/></g>',
 chest: '<path d="M4 14H28V28H4Z"/><path d="M4 14C4 8.4 8 5 16 5S28 8.4 28 14Z"/><g style="opacity:var(--eng,1)"><path d="M4 14H28M9 6.4V28M23 6.4V28"'+E+'/></g><rect x="13.4" y="12" width="5.2" height="6.4" rx="1"/>',
 rod: '<path d="M4 29L24.6 3.4" fill="none" stroke="#120A04" stroke-width="3.6" stroke-linecap="round"/><path d="M4 29L24.6 3.4" fill="none" stroke="#E3CDA0" stroke-width="1.8" stroke-linecap="round" style="opacity:var(--eng,1)"/><path d="M24.6 3.4C27.6 8 28.4 14 27.4 19.4" fill="none" stroke="#E3CDA0" stroke-width="1" style="opacity:var(--eng,1)"/><circle cx="27.2" cy="22" r="2.4"/><circle cx="9" cy="22.6" r="3.2"/>',
 scale: '<path d="M16 4V27M8 27H24" fill="none" stroke="#120A04" stroke-width="3.4" stroke-linecap="round"/><path d="M16 4V27M8 27H24" fill="none" stroke="#E3CDA0" stroke-width="1.6" stroke-linecap="round" style="opacity:var(--eng,1)"/><path d="M5 8H27" fill="none" stroke="#120A04" stroke-width="3"/><path d="M5 8H27" fill="none" stroke="#E3CDA0" stroke-width="1.4" style="opacity:var(--eng,1)"/><path d="M2 18L5.5 9L9 18Z"/><path d="M23 18L26.5 9L30 18Z"/><path d="M1.5 18H9.5C9.5 21 7.6 22.6 5.5 22.6S1.5 21 1.5 18ZM22.5 18H30.5C30.5 21 28.6 22.6 26.5 22.6S22.5 21 22.5 18Z"/>',
 waves: '<path d="M2 11C6 7 10 7 14 11S22 15 26 11L30 9V14C26 18 22 18 18 14S10 10 6 14L2 16ZM2 20C6 16 10 16 14 20S22 24 26 20L30 18V23C26 27 22 27 18 23S10 19 6 23L2 25Z"/>'
};
var T = {
 cream:['#FFF6E2','#E3CDA0','#A68A5C'], bronze:['#F6DDB0','#C99A5A','#6E4A22'], gold:['#FFF0B8','#F3B54A','#A2621A'], sea:['#D6F2F2','#7EC4C8','#2E6E78'],
 blue:['#D2ECFF','#7FB8E8','#3A6A9C'], deep:['#C8D8FF','#6F8FE0','#2C3F8E'], ember:['#FFD8A8','#FF8A3A','#9A3410'],
 ice:['#FFFFFF','#BFE6F7','#6FA6C4'], green:['#E4F6C4','#9CCB6A','#4E7A2E'], violet:['#EBD8FF','#B48CEB','#5E3E9A'],
 pearl:['#FFFFFF','#EDE6DA','#A89E8C'], dark:['#8A8FA8','#4A4F66','#1E2132'], red:['#FFB8A8','#E0604E','#8E2A1E']
};
var defs = '<svg width="0" height="0" style="position:absolute"><defs>';
for (var t in T) defs += '<linearGradient id="ft-'+t+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+T[t][0]+'"/><stop offset=".55" stop-color="'+T[t][1]+'"/><stop offset="1" stop-color="'+T[t][2]+'"/></linearGradient>';
for (var k in F) defs += '<symbol id="fy-'+k+'" viewBox="0 0 32 32">'+F[k]+'</symbol>';
defs += '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin', defs);
document.querySelectorAll('[data-f]').forEach(function(el){
  var unk = el.getAttribute('data-u') === '1';
  var fill = unk ? '#0B0E18' : 'url(#ft-'+(el.getAttribute('data-t')||'cream')+')';
  var stroke = unk ? '#4A5576' : '#120A04';
  el.classList.add('fy'); if (unk) el.classList.add('unk');
  el.innerHTML = '<svg viewBox="0 0 32 32" fill="'+fill+'" stroke="'+stroke+'" stroke-width="1.3" stroke-linejoin="round"><use href="#fy-'+el.getAttribute('data-f')+'"/></svg>' + el.innerHTML;
});
})();
