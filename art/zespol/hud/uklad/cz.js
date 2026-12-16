// hud.uklad: część ekranu w ramce. ?x=&y= przesuwa #w, ?v= zostawia tylko [data-v] z tą literą (domyślnie a).
(function(){var q=new URLSearchParams(location.search),w=document.getElementById('w');
if(w){if(q.get('x'))w.style.left=q.get('x')+'px';if(q.get('y'))w.style.top=q.get('y')+'px';}
var v=q.get('v')||'a';document.querySelectorAll('[data-v]').forEach(function(e){if(e.getAttribute('data-v').indexOf(v)<0)e.remove();});})();
