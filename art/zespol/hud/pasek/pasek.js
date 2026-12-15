// hud.pasek: rycinowe symbole umiejętności (SVG inline, kolor żywiołu, kontur 2 px). Użycie: <span class="ico" data-i="fire"></span>
(function(){
var K='#0A0604'; // kontur
var C={fire:['#FFB45C','#FFE7A6'],ice:['#BFEAFF','#F2FBFF'],storm:['#FFE27A','#FFF6C8'],arcane:['#D2A8FF','#F1E4FF'],
  light:['#FFE3A0','#FFF7DC'],neutral:['#E9DCC0','#FFF6E2'],bad:['#FF8A7E','#FFD2CC']};
// wypełniony kształt z konturem
function F(d,c,w){return '<path d="'+d+'" fill="'+c+'" stroke="'+K+'" stroke-width="'+(w||2.4)+'" stroke-linejoin="round"/>';}
// kreska z konturem (najpierw ciemna szersza, potem kolor)
function S(d,c,w){return '<path d="'+d+'" fill="none" stroke="'+K+'" stroke-width="'+(w+3)+'" stroke-linecap="round" stroke-linejoin="round"/>'+
  '<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"/>';}
// szrafowanie ryciny (cienkie ciemne linie)
function H(d,o){return '<path d="'+d+'" fill="none" stroke="'+K+'" stroke-width="1.2" stroke-linecap="round" opacity="'+(o||.5)+'"/>';}
var I={
 fire:['fire',function(a,b){return F('M24 3C28 12 37 16 37 29C37 38 31 44 24 44C17 44 11 38 11 30C11 22 15 19 17 13C19 19 21 21 23 21C21 14 21 9 24 3Z',a)+
   F('M24 23C28 28 31 31 31 36C31 40 28 42 24 42C20 42 17 40 17 36C17 32 21 29 24 23Z',b,1.6)+H('M15 30Q16 36 20 40M33 27Q33 34 29 39M19 18Q18 22 15 25');}],
 meteor:['fire',function(a,b){return F('M21 37Q10 31 4 5Q19 13 37 21Z',a)+H('M9 11Q17 24 23 33M16 12Q24 20 31 23M7 19Q14 28 20 35')+
   F('M41 31A10 10 0 1 1 21 31A10 10 0 1 1 41 31Z',b)+H('M25 27Q31 24 37 28M24 33Q31 30 39 34',.45);}],
 blast:['fire',function(a,b){return F('M24 2L28 15L40 6L34 19L46 20L35 27L44 38L30 33L28 46L22 34L11 43L15 30L2 28L14 21L6 9L19 15Z',a)+
   F('M24 13L27 21L34 19L29 25L33 32L25 29L21 35L20 28L13 27L19 23L16 16Z',b,1.6);}],
 volcano:['fire',function(a,b){return F('M2 45L16 19H32L46 45Z','#B07A52')+H('M9 40L17 26M39 40L31 26',.55)+
   F('M16 19H32L35 30Q30 27 28 33Q25 29 22 36Q20 30 14 31Z',a,1.8)+S('M22 36L20 44M28 33L30 43',a,2.2)+
   F('M17 19Q10 12 15 3Q20 9 24 2Q28 9 33 3Q38 12 31 19Z',b,2);}],
 bolt:['storm',function(a,b){return F('M29 2L10 27L21 27L15 46L38 18L26 18L33 2Z',a)+H('M27 8L17 23M24 30L20 39',.45)+S('M30 6L27 14',b,1.4);}],
 shield:['neutral',function(a,b){return F('M24 3L41 9Q42 32 24 45Q6 32 7 9Z',a)+F('M24 9L35 13Q35 30 24 39Q13 30 13 13Z','#8C7A58',1.6)+
   S('M24 12V36M15 20H33',b,2.4)+H('M10 14Q11 28 20 39',.4);}],
 snow:['ice',function(a,b){var d='M24 4V44M7 14L41 34M41 14L7 34M24 4L19 9M24 4L29 9M24 44L19 39M24 44L29 39M7 14L9 21M7 14L14 12M41 34L39 27M41 34L34 36M41 14L39 21M41 14L34 12M7 34L9 27M7 34L14 36';
   return S(d,a,2.6)+F('M24 18L29 21V27L24 30L19 27V21Z',b,1.6);}],
 vortex:['arcane',function(a,b){return S('M25 24C25 21 21 21 21 24C21 29 29 29 29 23C29 15 17 15 17 24C17 34 34 35 34 22C34 9 12 9 12 24C12 38 30 43 40 33',a,3)+
   '<circle cx="24" cy="24" r="2.6" fill="'+b+'" stroke="'+K+'" stroke-width="1.4"/>';}],
 candle:['light',function(a,b){return F('M17 22H31V44H17Z','#E6D6B4')+H('M20 26V41M24 25V42M28 26V41',.35)+F('M15 42H33V46H15Z','#8C7A58',1.8)+
   S('M24 22V18',K,1)+F('M24 3C27 8 30 11 30 15C30 18 27 20 24 20C21 20 18 18 18 15C18 11 21 8 24 3Z',a)+F('M24 10C25.5 12 27 14 27 15.5C27 17 25.5 18 24 18C22.5 18 21 17 21 15.5C21 14 22.5 12 24 10Z',b,1.2);}],
 halo:['light',function(a,b){var r='';for(var i=0;i<8;i++){var t=i*Math.PI/4,x1=24+Math.cos(t)*14,y1=24+Math.sin(t)*14,x2=24+Math.cos(t)*21,y2=24+Math.sin(t)*21;r+='M'+x1.toFixed(1)+' '+y1.toFixed(1)+'L'+x2.toFixed(1)+' '+y2.toFixed(1);}
   return S(r,a,2.6)+F('M33 24A9 9 0 1 1 15 24A9 9 0 1 1 33 24Z',b)+H('M19 22Q24 18 29 22M19 27Q24 30 29 27',.4);}],
 bow:['neutral',function(a,b){return S('M13 5Q38 24 13 43',a,3.2)+S('M13 5V43',b,1.2)+S('M8 24H42',a,2)+F('M42 24L35 20L37 24L35 28Z',b,1.6)+S('M8 24L5 21M8 24L5 27',b,1.6);}],
 nope:['bad',function(a){return S('M36 24A12 12 0 1 1 12 24A12 12 0 1 1 36 24ZM15.5 15.5L32.5 32.5',a,4);}],
 hood:['neutral',function(a,b){return F('M24 4Q36 6 38 22Q39 32 44 44H4Q9 32 10 22Q12 6 24 4Z',a)+F('M24 14Q31 15 31 25Q31 33 24 35Q17 33 17 25Q17 15 24 14Z','#1C1810',1.6)+
   '<circle cx="21" cy="25" r="1.6" fill="'+b+'"/><circle cx="27" cy="25" r="1.6" fill="'+b+'"/>'+H('M12 30Q14 38 13 44M36 30Q34 38 35 44M24 4Q19 10 17 18',.45);}]
};
document.querySelectorAll('[data-i]').forEach(function(el){var d=I[el.getAttribute('data-i')];if(!d)return;var c=C[d[0]];
  el.innerHTML='<svg viewBox="0 0 48 48" aria-hidden="true">'+d[1](c[0],c[1])+'</svg>';
  var host=el.closest('.ps')||el;if(!host.hasAttribute('data-e'))host.setAttribute('data-e',d[0]);});
})();
