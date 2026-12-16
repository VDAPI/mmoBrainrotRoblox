// hud.telefon: buduje Atak, łuki i wolne przyciski z opisu window.TEL (te same liczby co w PhoneHud.luau po wdrożeniu).
// Pozycje liczone z kąta i promienia, potem kontrola: każde dwa koła ≥ minGap px od siebie i w obszarze bezpiecznym.
// Kolizja = czerwony okrąg na makiecie i wpis w tytule strony. ?nc=1 chowa objaśnienia (podgląd w zbliżeniu).
(function(){
var T=window.TEL; if(!T) return;
var IC='../ikony/svg/A/', host=document.querySelector(T.host||'.screen'), circles=[];
if(/[?&]nc=1/.test(location.search)) document.querySelectorAll('.callout').forEach(function(c){c.remove();});
function btn(it,x,y,s){
  var d=document.createElement('div'), cls='tb'+(it.st?' '+it.st:'')+(it.page?' page':'')+(it.cost==null&&it.n==null&&!it.page?' solo':'');
  d.className=cls; d.style.cssText='left:'+x+'px;top:'+y+'px;width:'+s+'px;height:'+s+'px';
  var h='';
  if(it.page){ h='<b>'+it.page+'</b><span class="pp">'+(it.pips||[]).map(function(p){return '<i'+(p?' class="r"':'')+'></i>';}).join('')+'</span>'; }
  else h='<img src="'+IC+it.ic+'.svg"'+(it.keep?' class="keep"':'')+'>';
  if(it.cost!=null) h+='<span class="bd '+(it.ct||'mp')+'">'+it.cost+'</span>';
  if(it.n!=null) h+='<span class="bd n">'+it.n+'</span>';
  if(it.cd!=null) h+='<div class="cd" style="--p:'+(it.p||50)+'%">'+it.cd+'</div>';
  if(it.cd!=null&&(it.cost!=null||it.n!=null)) h=h.replace(/(<span class="bd[^>]*>[^<]*<\/span>)(<div class="cd"[^>]*>[^<]*<\/div>)/,'$1$2$1');
  d.innerHTML=h; host.appendChild(d); circles.push([x,y,s/2+5,it.ic||'page']); // +5 = obręcz żelaza
}
var A=T.A, ar=T.atk/2;
if(A){
  var a=document.createElement('div'); a.className='atk'; a.style.cssText='left:'+A[0]+'px;top:'+A[1]+'px;width:'+T.atk+'px;height:'+T.atk+'px;--sw:'+(T.sw||0)+'%';
  var rv=''; [45,135,225,315].forEach(function(g){var r=ar-1,q=g*Math.PI/180;rv+='<i class="rv" style="left:'+(ar+Math.cos(q)*r-3.5)+'px;top:'+(ar+Math.sin(q)*r-3.5)+'px"></i>';});
  a.innerHTML='<span class="sw"></span><img src="'+IC+'attack.svg">'+rv; host.appendChild(a); circles.push([A[0],A[1],ar+6+(T.sw?5:0),'atak']);
}
(T.rings||[]).forEach(function(r){ r.items.forEach(function(it,i){ var g=(r.a0+i*r.da)*Math.PI/180;
  btn(it,Math.round(A[0]+Math.cos(g)*r.R),Math.round(A[1]+Math.sin(g)*r.R),it.size||r.size); }); });
(T.free||[]).forEach(function(it){ btn(it,it.x,it.y,it.size); });
(T.walls||[]).forEach(function(w){ circles.push(w.concat([1])); });
var bad=[], G=T.minGap==null?8:T.minGap, B=T.safe;
for(var i=0;i<circles.length;i++){ var p=circles[i];
  if(B&&(p[0]-p[2]<B[0]-1||p[1]-p[2]<B[1]-1||p[0]+p[2]>B[2]+1||p[1]+p[2]>B[3]+1)&&!p[4]) bad.push(p[3]+' poza');
  for(var j=i+1;j<circles.length;j++){ var q=circles[j], g=Math.hypot(p[0]-q[0],p[1]-q[1])-p[2]-q[2];
    if(g<G-0.01){ bad.push(p[3]+'~'+q[3]+' '+g.toFixed(1));
      [p,q].forEach(function(c){var e=document.createElement('div');e.className='clash';e.style.cssText='left:'+(c[0]-c[2])+'px;top:'+(c[1]-c[2])+'px;width:'+2*c[2]+'px;height:'+2*c[2]+'px';host.appendChild(e);}); } } }
document.title=bad.length?'KOLIZJE: '+bad.join(', '):'OK '+circles.length;
})();
