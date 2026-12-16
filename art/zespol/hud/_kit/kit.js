// ?r=A|B|C wybiera rodzinę UI (domyślnie A). Dodaj <script src="../_kit/kit.js"></script> na końcu <body>.
(function(){var m=/[?&]r=([ABC])/.exec(location.search);var r=m?m[1]:(document.documentElement.getAttribute('data-r')||'A');document.documentElement.setAttribute('data-r',r);
var c=document.querySelector('[data-rodzina-label]');if(c)c.textContent={A:'Rodzina A: Żelazo i bursztyn',B:'Rodzina B: Kamień i złoto',C:'Rodzina C: Granat i latarnia'}[r];})();
