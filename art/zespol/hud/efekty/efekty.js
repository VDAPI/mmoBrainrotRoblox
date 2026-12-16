// hud.efekty: buduje ikony efektów z atrybutów (makiety, nie kod gry).
// <span class="ef bad|good" data-i="sk_poison" data-s="34" data-t="60" data-p="40" data-sec="2" data-stk="3" data-cnt="7/10"></span>
//  data-i: plik ../ikony/svg/A/<i>.svg albo własny symbol (star, up, rage, root) w tym samym stylu rycinowym
//  data-t: % czasu, który ZOSTAŁ (pasek pod złym); data-p: % czasu, który MINĄŁ (wycinek na dobrym)
// <span class="cap" data-q="80" data-min="24m" data-plus="+3"></span> = kapsuła długich buffów
(function(){
var IC='../ikony/svg/A/';
// własne symbole: jeden gruby kształt, wypełnienie w kolorze + ciemny kontur 2 px, blik z lewej góry (jak sk_*.svg)
function G(id,a,b,c){return '<linearGradient id="'+id+'" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="'+a+'"/><stop offset=".5" stop-color="'+b+'"/><stop offset="1" stop-color="'+c+'"/></linearGradient>';}
document.body.insertAdjacentHTML('afterbegin','<svg width="0" height="0" style="position:absolute"><defs>'+
  G('efGold','#FFF2C4','#F2C263','#9A6A18')+G('efGreen','#E2FBE8','#7EE0A8','#2E8A5C')+G('efRage','#FFD6B0','#FF7A3C','#8A2A0C')+G('efIron','#E6EAF2','#9AA6BE','#3A4258')+'</defs></svg>');
var K='stroke="#100C08" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"';
var SYM={
 star:'<path d="M12 1.5 L14.9 8.3 L22.3 8.9 L16.7 13.7 L18.4 21 L12 17.1 L5.6 21 L7.3 13.7 L1.7 8.9 L9.1 8.3 Z" fill="url(#efGold)" '+K+'/><path d="M12 5 L13.6 9.2" stroke="#FFFFFFAA" stroke-width="1.2" stroke-linecap="round"/>',
 up:'<path d="M12 2 L21 11 H15.5 V22 H8.5 V11 H3 Z" fill="url(#efGreen)" '+K+'/><path d="M10.5 12 V19" stroke="#FFFFFF99" stroke-width="1.3" stroke-linecap="round"/>',
 rage:'<path d="M12 22 C6 22 3 18 3.5 13 L5 6 L8 10 L9.5 2 L12 8 L14.5 2 L16 10 L19 6 L20.5 13 C21 18 18 22 12 22 Z" fill="url(#efRage)" '+K+'/><path d="M8 15 L11 16.5 M16 15 L13 16.5" stroke="#100C08" stroke-width="2" stroke-linecap="round"/>',
 root:'<g fill="none" '+K+'><rect x="3" y="7" width="9" height="10" rx="4.5" stroke-width="5.4"/><rect x="12" y="7" width="9" height="10" rx="4.5" stroke-width="5.4"/></g>'+
      '<g fill="none" stroke="url(#efIron)" stroke-width="2.6"><rect x="3" y="7" width="9" height="10" rx="4.5"/><rect x="12" y="7" width="9" height="10" rx="4.5"/></g>'
};
function sym(i){ return SYM[i] ? '<svg viewBox="0 0 24 24">'+SYM[i]+'</svg>' : '<img src="'+IC+i+'.svg">'; }
document.querySelectorAll('.ef[data-i]').forEach(function(el){
  var d=el.dataset, o='';
  if(d.s) el.style.setProperty('--s',d.s+'px');
  o+='<span class="bg'+(el.classList.contains('bad')?' oct':'')+'"></span><span class="sym">'+sym(d.i)+'</span>';
  if(d.p) o+='<span class="sweep" style="--p:'+d.p+'%"></span>';
  if(d.t) o+='<span class="tbar"><i style="width:'+d.t+'%"></i></span>';
  if(d.sec) o+='<span class="pill sec">'+d.sec+'</span>';
  if(d.stk) o+='<span class="pill stk">'+d.stk+'</span>';
  if(d.cnt) o+='<span class="pill cnt">'+d.cnt+'</span>';
  el.innerHTML=o;
});
document.querySelectorAll('.ef.more[data-n]').forEach(function(el){
  if(el.dataset.s) el.style.setProperty('--s',el.dataset.s+'px');
  el.innerHTML='<span class="bg"></span><span class="sym">'+el.dataset.n+'</span>';
});
document.querySelectorAll('.cap[data-q]').forEach(function(el){
  var d=el.dataset;
  if(d.s) el.style.setProperty('--s',d.s+'px');
  el.innerHTML='<span class="arc" style="--q:'+d.q+'%"></span><span class="med"><svg viewBox="0 0 24 24">'+SYM.star+'</svg></span>'+
    (d.min?'<span class="pill min">'+d.min+'</span>':'')+(d.plus?'<span class="pill plus">'+d.plus+'</span>':'');
});
})();
