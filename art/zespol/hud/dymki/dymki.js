// hud.dymki: kute narożniki w kolorze rzadkości do każdego .dk (oprócz .nocn) i rycinowe glify [data-g] (bez emoji).
(function(){
var p='<svg viewBox="0 0 20 20"><path d="M1.5 19 L1.5 6 Q1.5 1.5 6 1.5 L19 1.5" fill="none" stroke="#000" stroke-width="4.5"/>'+
 '<path d="M1.5 19 L1.5 6 Q1.5 1.5 6 1.5 L19 1.5" fill="none" stroke="var(--rc)" stroke-width="2.4"/>'+
 '<path d="M2.6 15 L2.6 6.3 Q2.6 2.6 6.3 2.6 L15 2.6" fill="none" stroke="var(--rc2)" stroke-width=".9" opacity=".8"/>'+
 '<circle cx="5.6" cy="5.6" r="3" fill="var(--rc)" stroke="#000" stroke-width="1.1"/><circle cx="4.9" cy="4.9" r="1" fill="var(--rc2)"/></svg>';
document.querySelectorAll('.dk:not(.nocn)').forEach(function(d){['tl','tr','bl','br'].forEach(function(c){var s=document.createElement('span');s.className='cn '+c;s.innerHTML=p;d.appendChild(s);});});
var K='#0C0804';
var G={
 fire:'<path d="M12 1.5C14 6 19 8.5 19 14.5 19 19 16 22.5 12 22.5S5 19 5 14.5C5 11 7 9 8.5 7.5 8.5 10 9.5 11.5 11 12 10.5 8 11 4.5 12 1.5Z" fill="#FF9F3A" stroke="'+K+'" stroke-width="1.4" stroke-linejoin="round"/><path d="M12 12.5C13.5 14.5 15 15.5 15 17.5 15 19.5 13.7 20.8 12 20.8S9 19.5 9 17.5C9 15.5 11 14.5 12 12.5Z" fill="#FFE7A0"/>',
 burst:'<path d="M12 1.5L14 8.5 21 6 16.5 11.5 22.5 14 15.5 15 17 22 12 17 7 22 8.5 15 1.5 14 7.5 11.5 3 6 10 8.5Z" fill="#FFC062" stroke="'+K+'" stroke-width="1.3" stroke-linejoin="round"/><circle cx="12" cy="12.5" r="2.6" fill="#FFF1C8"/>',
 drop:'<path d="M12 2C15 7 19 10.5 19 15A7 7 0 0 1 5 15C5 10.5 9 7 12 2Z" fill="#6FB2FF" stroke="'+K+'" stroke-width="1.5"/><path d="M9 14.5A3 3 0 0 0 11 18" fill="none" stroke="#D8ECFF" stroke-width="1.6" stroke-linecap="round"/>',
 clock:'<circle cx="12" cy="13" r="8.5" fill="#E9EEF5" stroke="'+K+'" stroke-width="1.6"/><path d="M12 8V13L15.5 15" fill="none" stroke="'+K+'" stroke-width="1.8" stroke-linecap="round"/><path d="M9.5 2.5H14.5" stroke="'+K+'" stroke-width="2.4" stroke-linecap="round"/>',
 range:'<path d="M2 12H22M2 12L6.5 7.5M2 12L6.5 16.5M22 12L17.5 7.5M22 12L17.5 16.5" fill="none" stroke="#E9EEF5" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
 swap:'<path d="M4 8H19L15 4M20 16H5L9 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
};
document.querySelectorAll('[data-g]').forEach(function(e){ if(G[e.dataset.g]) e.insertAdjacentHTML('afterbegin','<svg class="gl" viewBox="0 0 24 24">'+G[e.dataset.g]+'</svg>'); });
})();
