// hud.uklad: ładuje części (cz_*.html) do ramek z tą samą rodziną ?r=.
(function(){var r=document.documentElement.getAttribute('data-r')||'A';
document.querySelectorAll('iframe.part').forEach(function(f){f.setAttribute('allowtransparency','true');f.setAttribute('scrolling','no');
f.src=f.getAttribute('data-src')+'?r='+r+'&'+(f.getAttribute('data-q')||'');});})();
