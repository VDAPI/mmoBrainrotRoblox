// hud.grupa (poprawka): buduje ramki członków grupy z atrybutów data-* (makiety, nie kod gry).
// <div class="gf" data-c="war|hun|mag|cle" data-name data-lv data-hp data-inc data-sh data-mp data-t data-fx="-*skull,-web,shield,flame,+2"
//      data-st="low tgt dead far hover" data-tag data-lead data-rc="yes|no|wait"></div>  (PC)
// <div class="gt" ...></div> (telefon: kafelek). <span class="gs" data-s="skull" data-col></span> = rycinowy symbol.
// <span class="gm" data-c data-lv data-size></span> = sam medalion.
(function(){
var IC='../ikony/svg/A/';
var CLS={war:{c:'#E0684F',i:'it_sword'},hun:{c:'#6FCB78',i:'sk_arrow'},mag:{c:'#6BA6F5',i:'sk_fire'},cle:{c:'#F0CC62',i:'sk_heal'}};
var DEF='<svg width="0" height="0" style="position:absolute"><defs>'+
 '<linearGradient id="gfIron" x1=".2" y1="0" x2=".6" y2="1"><stop offset="0" stop-color="#8C96AE"/><stop offset=".3" stop-color="#56607A"/><stop offset=".65" stop-color="#2C3346"/><stop offset="1" stop-color="#11141E"/></linearGradient>'+
 '<linearGradient id="gfBevel" x1="0" y1="0" x2=".7" y2=".9"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".85"/><stop offset=".35" stop-color="#FFFFFF" stop-opacity=".15"/><stop offset=".6" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'+
 '<linearGradient id="gfCrown" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF2C0"/><stop offset=".5" stop-color="#E2AE48"/><stop offset="1" stop-color="#8A5A14"/></linearGradient>'+
 '<radialGradient id="gfRiv" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#FFF6DA"/><stop offset=".3" stop-color="#D7B06A"/><stop offset=".65" stop-color="#7A5A26"/><stop offset="1" stop-color="#1A1006"/></radialGradient>'+
 '<filter id="gfHam" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="4" result="n"/>'+
 '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.4 1.25" result="dk"/><feComposite in="dk" in2="SourceGraphic" operator="in" result="dk2"/>'+
 '<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 2.2 -1.5" result="lt"/><feComposite in="lt" in2="SourceGraphic" operator="in" result="lt2"/>'+
 '<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="dk2"/><feMergeNode in="lt2"/></feMerge></filter>'+
 '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin',DEF);

// rycinowe symbole (jednobarwne, kontur), viewBox 24
var S={
 skull:'<path d="M12 3 C7 3 4 6.5 4 11 C4 14 5.5 15.5 7 16.5 V20.5 H17 V16.5 C18.5 15.5 20 14 20 11 C20 6.5 17 3 12 3 Z"/><path d="M8 11.5 h2.6 M13.4 11.5 h2.6" stroke-width="3.2"/><path d="M10.5 20.5 V17.6 M13.5 20.5 V17.6"/>',
 web:'<path d="M12 2.5 V21.5 M2.5 12 H21.5 M5.3 5.3 L18.7 18.7 M18.7 5.3 L5.3 18.7"/><path d="M12 7 L15.5 8.5 L17 12 L15.5 15.5 L12 17 L8.5 15.5 L7 12 L8.5 8.5 Z" stroke-width="1.5"/>',
 drop:'<path d="M12 3 C15 8 18 11 18 15 C18 18.5 15.3 21 12 21 C8.7 21 6 18.5 6 15 C6 11 9 8 12 3 Z"/><path d="M9.5 15.5 C9.5 17 10.5 18 12 18.3" stroke-width="1.4"/>',
 shield:'<path d="M12 2.5 L20 5.5 V11 C20 16.5 16.5 20 12 21.8 C7.5 20 4 16.5 4 11 V5.5 Z"/><path d="M12 5.5 V18.5 M7 10.5 H17" stroke-width="1.4"/>',
 flame:'<path d="M12 2 C13 7 18 9 18 15 C18 19 15 22 12 22 C9 22 6 19 6 15 C6 11 9 10 9 6 C11 8 11 10 12 11 C13 8 12 5 12 2 Z"/>',
 star:'<path d="M12 2 L14.6 8.6 L21.6 9 L16.2 13.4 L18 20.4 L12 16.6 L6 20.4 L7.8 13.4 L2.4 9 L9.4 8.6 Z"/>',
 heal:'<path d="M9.5 3.5 H14.5 V9.5 H20.5 V14.5 H14.5 V20.5 H9.5 V14.5 H3.5 V9.5 H9.5 Z"/>',
 check:'<path d="M5 12.5 L10 17.5 L19.5 6.5" stroke-width="3"/>',
 cross:'<path d="M6.5 6.5 L17.5 17.5 M17.5 6.5 L6.5 17.5" stroke-width="3"/>',
 wait:'<path d="M12 5 V12 L16 14.5" stroke-width="2.6"/><circle cx="12" cy="12" r="9"/>',
 arrow:'<path d="M6 18 L18 6 M9.5 6 H18 V14.5" stroke-width="2.6"/>',
 map:'<path d="M3 6 L9 4 L15 6 L21 4 V18 L15 20 L9 18 L3 20 Z M9 4 V18 M15 6 V20"/>',
 pin:'<path d="M9 3 H15 L14 9.5 L17.5 13.5 H6.5 L10 9.5 Z M12 13.5 V21.5"/>',
 crown:'<path d="M3 18.5 L2 7 L7.5 11 L12 3.5 L16.5 11 L22 7 L21 18.5 Z" fill="url(#gfCrown)" stroke="#2A1704" stroke-width="1.3"/><path d="M3.5 21 H20.5" stroke="url(#gfCrown)" stroke-width="2.4"/>'
};
function sym(k,col,sw){return '<svg viewBox="0 0 24 24" fill="none" stroke="'+(col||'#F4E6C4')+'" stroke-width="'+(sw||2)+'" stroke-linejoin="round" stroke-linecap="round" style="overflow:visible;filter:drop-shadow(0 1px 0 #000) drop-shadow(0 0 1px #000)">'+S[k]+'</svg>';}
window.gfSym=sym;

function P(a,r){a=Math.PI*a/180;return [(30+Math.cos(a)*r).toFixed(2),(30+Math.sin(a)*r).toFixed(2)];}
function ring(cc,low){
  var s='<svg class="gm-ring" viewBox="0 0 60 60">';
  s+='<path fill-rule="evenodd" d="M30 0.6 A29.4 29.4 0 1 1 29.99 0.6 Z M30 12.6 A17.4 17.4 0 1 0 30.01 12.6 Z" fill="#05070C"/>';
  s+='<path fill-rule="evenodd" d="M30 1.6 A28.4 28.4 0 1 1 29.99 1.6 Z M30 8.6 A21.4 21.4 0 1 0 30.01 8.6 Z" fill="url(#gfIron)" filter="url(#gfHam)"/>';
  s+='<circle cx="30" cy="30" r="27.6" fill="none" stroke="url(#gfBevel)" stroke-width="1.3"/>';
  if(low) s+='<circle cx="30" cy="30" r="28" fill="none" stroke="#FF5A44" stroke-width="1.6"/>';
  s+='<circle cx="30" cy="30" r="21.6" fill="none" stroke="#000" stroke-width="1"/>';
  s+='<circle cx="30" cy="30" r="19.6" fill="none" stroke="'+cc+'" stroke-width="3.4"/>';
  s+='<path d="M'+P(195,20.6)+' A20.6 20.6 0 0 1 '+P(285,20.6)+'" fill="none" stroke="#FFFFFFAA" stroke-width=".9" stroke-linecap="round"/>';
  s+='<circle cx="30" cy="30" r="17.7" fill="none" stroke="#000" stroke-width="1.4"/>';
  [35,145,215,325].forEach(function(a){var p=P(a,25);s+='<circle cx="'+p[0]+'" cy="'+p[1]+'" r="1.9" fill="url(#gfRiv)" stroke="#000" stroke-width=".5"/>';});
  return s+'</svg>';
}
function medal(d,size,extra){
  var k=CLS[d.c]||CLS.war, dead=(d.st||'').indexOf('dead')>=0, low=(d.st||'').indexOf('low')>=0;
  var o='<span class="gm'+(dead?' dead':'')+'" style="--cc:'+k.c+';width:'+size+'px;height:'+size+'px">';
  o+='<span class="gm-por"><img src="'+IC+k.i+'.svg"></span>'+ring(k.c,low);
  if(dead) o+='<span class="gm-skull">'+sym('skull','#EDE6D6',1.8)+'</span>';
  if(d.lead!=null) o+='<span class="gm-crown">'+sym('crown')+'</span>';
  if(d.lv) o+='<span class="gm-lv">'+d.lv+'</span>';
  if(d.rc) o+='<span class="gm-rc '+d.rc+'">'+sym({yes:'check',no:'cross',wait:'wait'}[d.rc],'#fff',d.rc=='wait'?2:3)+'</span>';
  return o+(extra||'')+'</span>';
}
function fx(list){
  if(!list) return '';
  var o='<span class="gfx">';
  list.split(',').forEach(function(t){
    if(t[0]=='+'){o+='<i class="more">'+t+'</i>';return;}
    var db=t.indexOf('-')>=0, disp=t.indexOf('*')>=0, k=t.replace(/[-*]/g,'');
    var col={skull:'#D7A8FF',web:'#E8DCC8',drop:'#9BE07A',shield:'#CFE6FF',flame:'#FFA060',star:'#FFE08A',heal:'#FFE08A'}[k];
    o+='<i class="'+(db?'db':'')+(disp?' disp':'')+'">'+sym(k,col,2.2)+'</i>';
  });
  return o+'</span>';
}
function bar(d,cls){
  var hp=+(d.hp||0),o='<span class="gb hp '+(cls||'')+'"><i class="f" style="width:'+hp+'%"></i>';
  if(d.inc) o+='<i class="inc" style="left:'+hp+'%;width:'+d.inc+'%"></i>';
  if(d.sh) o+='<i class="shd" style="left:'+hp+'%;width:'+d.sh+'%"></i>';
  if(d.t) o+='<span class="n"><b>'+d.t+'</b></span>';
  return o+'</span>';
}
document.querySelectorAll('.gf').forEach(function(el){
  var d=el.dataset; (d.st||'').split(' ').forEach(function(c){if(c)el.classList.add(c);});
  var o='<span class="gf-plate"></span><span class="rv" style="left:4px;top:4px"></span><span class="rv" style="right:4px;top:4px"></span><span class="rv" style="left:4px;bottom:4px"></span><span class="rv" style="right:4px;bottom:4px"></span>';
  o+='<span class="gf-in"><span class="gf-top">'+(d.lead!=null?'<span class="lead">'+sym('crown')+'</span>':'')+'<span class="nm">'+d.name+'</span>'+(d.tag?'<span class="tag">'+d.tag+'</span>':'')+fx(d.fx)+'</span>'+bar(d)+
     '<span class="gb mp"><i class="f" style="width:'+(d.mp||0)+'%"></i></span></span>';
  o+=medal({c:d.c,st:d.st,lv:d.lv,rc:d.rc},62);
  if(el.classList.contains('tgt')) o+='<span class="pick"></span>';
  el.innerHTML=o;
});
document.querySelectorAll('.gt').forEach(function(el){
  var d=el.dataset; (d.st||'').split(' ').forEach(function(c){if(c)el.classList.add(c);});
  var o='<span class="rv" style="left:3px;top:3px"></span><span class="rv" style="right:3px;top:3px"></span>';
  o+=medal({c:d.c,st:d.st,lead:d.lead},36,d.t?'<span class="gt-t">'+d.t+'</span>':'');
  o+='<span class="gb hp"><i class="f" style="width:'+(d.hp||0)+'%"></i>'+(d.inc?'<i class="inc" style="left:'+d.hp+'%;width:'+d.inc+'%"></i>':'')+'</span>';
  o+='<span class="gb mp"><i class="f" style="width:'+(d.mp||0)+'%"></i></span>';
  el.innerHTML=o;
});
document.querySelectorAll('span.gm[data-c]').forEach(function(el){
  var d=el.dataset; el.outerHTML=medal(d,+(d.size||60));
});
document.querySelectorAll('.gs').forEach(function(el){el.innerHTML=sym(el.dataset.s,el.dataset.col,el.dataset.w);});
})();
