// hud.postac: buduje ramkę postaci z atrybutów data-* (makiety, nie kod gry). <div class="pf" data-...></div>
(function(){
var DEF='<svg width="0" height="0" style="position:absolute"><defs>'+
 '<linearGradient id="gBand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" style="stop-color:var(--lampHot)"/><stop offset=".3" style="stop-color:var(--hud-edge)"/><stop offset=".55" style="stop-color:var(--hud-edge2)"/><stop offset=".8" style="stop-color:var(--hud-edge)"/><stop offset="1" style="stop-color:#3A2A12"/></linearGradient>'+
 '<linearGradient id="gLow" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFB0A0"/><stop offset=".4" stop-color="#E8443A"/><stop offset="1" stop-color="#5A1410"/></linearGradient>'+
 '<linearGradient id="gIron" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A5470"/><stop offset="1" stop-color="#151A28"/></linearGradient>'+
 '<linearGradient id="gSteel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E4ECF8"/><stop offset=".45" stop-color="#8E9AB4"/><stop offset="1" stop-color="#3C4660"/></linearGradient>'+
 '<radialGradient id="gRiv" cx=".35" cy=".35" r=".7"><stop offset="0" stop-color="#FFF0C8"/><stop offset=".5" stop-color="#B98A4A"/><stop offset="1" stop-color="#2A1C0A"/></radialGradient>'+
 '</defs></svg>';
document.body.insertAdjacentHTML('afterbegin',DEF);

function ring(){
  var s='<svg class="pf-ring" viewBox="0 0 108 108">';
  // grzebień u góry i dwa kolce po bokach (sylwetka „hełmu” medalionu)
  s+='<path d="M54 2 L62 12 L46 12 Z" fill="url(#gIron)" stroke="#000" stroke-width="1.5"/>';
  s+='<path d="M4 54 L13 47 L13 61 Z" fill="url(#gIron)" stroke="#000" stroke-width="1.5"/>';
  s+='<circle cx="54" cy="54" r="49" fill="#06080E"/>';
  s+='<circle cx="54" cy="54" r="47" fill="url(#gIron)" stroke="#000" stroke-width="1.5"/>';
  s+='<circle class="band" cx="54" cy="54" r="41.5" fill="none" stroke="url(#gBand)" stroke-width="7"/>';
  s+='<circle cx="54" cy="54" r="45.5" fill="none" stroke="#FFFFFF22" stroke-width="1"/>';
  s+='<circle cx="54" cy="54" r="37.2" fill="none" stroke="#000" stroke-width="2"/>';
  // nacięcia co 30°
  for(var a=0;a<360;a+=30){var r=Math.PI*a/180,x1=54+Math.cos(r)*38.5,y1=54+Math.sin(r)*38.5,x2=54+Math.cos(r)*44.5,y2=54+Math.sin(r)*44.5;
    s+='<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="#00000088" stroke-width="1.2"/>';}
  [45,135,225,315].forEach(function(a){var r=Math.PI*a/180;s+='<circle cx="'+(54+Math.cos(r)*46.5)+'" cy="'+(54+Math.sin(r)*46.5)+'" r="2.6" fill="url(#gRiv)" stroke="#000" stroke-width=".6"/>';});
  return s+'</svg>';
}
function knight(){
  return '<svg viewBox="0 0 70 70">'+
   '<path d="M6 70 C8 54 20 50 35 50 C50 50 62 54 64 70 Z" fill="#2A3554" stroke="#000" stroke-width="1"/>'+
   '<path d="M10 70 C12 58 22 55 35 55 C48 55 58 58 60 70" fill="none" stroke="var(--lamp)" stroke-width="1.6" opacity=".8"/>'+
   '<path d="M14 58 C10 52 14 47 22 48 L24 56 Z M56 58 C60 52 56 47 48 48 L46 56 Z" fill="url(#gSteel)" stroke="#000" stroke-width="1"/>'+
   '<path d="M35 6 C22 6 18 18 18 30 L18 44 C22 50 28 52 35 52 C42 52 48 50 52 44 L52 30 C52 18 48 6 35 6 Z" fill="url(#gSteel)" stroke="#000" stroke-width="1.4"/>'+
   '<path d="M35 6 L35 50" stroke="#FFFFFF66" stroke-width="1.4"/>'+
   '<path d="M21 28 L49 28 L49 33 L21 33 Z" fill="#0A0E18"/>'+
   '<path d="M33 33 L37 33 L37 46 L33 46 Z" fill="#0A0E18"/>'+
   '<circle cx="28" cy="40" r="1.2" fill="#0A0E18"/><circle cx="42" cy="40" r="1.2" fill="#0A0E18"/>'+
   '<path d="M35 7 C38 0 48 -2 54 4 C47 4 42 6 39 12 Z" fill="var(--hp)" stroke="#000" stroke-width="1"/>'+
   '</svg>';
}
var PVP={g:['#3E9A4A','🕊'],y:['#D9A232','⚔'],r:['#C4473A','⚔']};
function pvp(k){var c=PVP[k];return '<div class="pf-pvp"><svg viewBox="0 0 30 32" width="30" height="32"><path d="M15 1 L28 6 V16 C28 24 22 29 15 31 C8 29 2 24 2 16 V6 Z" fill="'+c[0]+'" stroke="#000" stroke-width="1.6"/><path d="M15 3.5 L25.5 7.6 V16 C25.5 22.5 21 26.5 15 28.5" fill="none" stroke="#FFFFFF55" stroke-width="1.2"/></svg><span class="ic">'+c[1]+'</span></div>';}

function bar(cls,d,p){
  var w=+(d[p]||0),h='<div class="pb '+cls+(p=='hp'&&d.low!=null?' low':'')+'">';
  if(p=='hp'&&d.ghost) h+='<i class="g" style="width:'+d.ghost+'%"></i>';
  if(p=='hp'&&d.heal) h+='<i class="h" style="width:'+d.heal+'%"></i>';
  h+='<i class="f" style="width:'+w+'%"></i>';
  if(p=='hp'&&d.shield){ var sw=+d.shield, over=w+sw>100; h+= over ? '<i class="s over" style="left:auto;right:0;width:'+sw+'%"></i>' : '<i class="s" style="left:'+w+'%;width:'+sw+'%"></i>'; }
  if(p=='hp'&&d.chev!=null) h+='<span class="chev" style="left:calc('+w+'% + 3px)">›››</span>';
  var t=d[p+'t']||''; if(t){var a=t.split('/');h+='<span class="n">'+a[0]+(a[1]?'<small>/ '+a[1]+'</small>':'')+'</span>';}
  return h+'</div>';
}
document.querySelectorAll('.pf').forEach(function(el){
  var d=el.dataset, o='';
  if(d.low!=null) el.classList.add('low');
  o+='<div class="pf-plate"></div>';
  o+='<span class="pf-rv" style="left:'+(58+252)+'px;top:17px"></span><span class="pf-rv" style="left:'+(58+252)+'px;top:86px"></span>';
  o+='<div class="pf-plate-in" style="position:absolute;left:58px;top:12px;width:282px;height:86px"><div class="pf-in">';
  o+='<div class="pf-name"><span class="t">'+(d.name||'Wojmir')+'</span></div>';
  if(d.phone!=null){var m=Object.assign({},d);m.mpt='';m.ent='';o+=bar('hpb',d,'hp')+'<div class="pf-duo">'+bar('mp',m,'mp')+bar('en',m,'en')+'</div>';}
  else o+=bar('hpb',d,'hp')+bar('mp',d,'mp')+bar('en',d,'en');
  o+='</div></div>';
  o+='<div class="pf-med">'+ring()+'<div class="pf-por">'+knight()+'</div>';
  o+='<div class="pf-lv">Lv '+(d.lv||'37')+'</div>';
  o+=pvp(d.pvp||'g');
  if(d.vip) o+='<div class="pf-vip">♛ VIP</div>';
  if(d.auto!=null){var on=d.auto=='on',pips=(d.pips||'000').split('');
    o+='<div class="pf-auto'+(on?' on':'')+'"><span class="arc"></span>A<span class="pf-pips">'+pips.map(function(x){return '<i'+(x=='1'?' class="on"':'')+'></i>';}).join('')+'</span></div>';}
  o+='</div>';
  el.innerHTML=o;
});
})();
