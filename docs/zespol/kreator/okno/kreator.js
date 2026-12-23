// Creator mock-up: makieta.html?d=pc|tel&t=twarz|wlosy|zarost|sylwetka&o=kreator|gra (gra: the in-game "Wygląd" window)
(function () {
var q = new URLSearchParams(location.search), tel = q.get('d') === 'tel', t = q.get('t') || 'wlosy', gra = q.get('o') === 'gra';
document.body.className = (tel ? 'tel ' : 'pc ') + (gra ? 'gra' : '');
var lock = '<svg viewBox="0 0 16 16"><path d="M4.500 7V5a3.500 3.500 0 0 1 7 0v2" fill="none" stroke="#D9C39A" stroke-width="2.2"/><rect x="2.500" y="7" width="11" height="7.500" rx="1.600" fill="#D9C39A"/></svg>';
var S = ' viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"';
var rot = '<svg' + S + '><path d="M4 12c0-2.800 3.600-5 8-5s8 2.200 8 5-3.600 5-8 5"/><path d="M15 13.500L11.500 17l3.500 3.500"/></svg>';
var undo = '<svg' + S + '><path d="M9 5L4 10l5 5"/><path d="M4.500 10H14a5.500 5.500 0 0 1 0 11h-3"/></svg>';
var mix = '<svg' + S + '><path d="M3 7h3.500c5 0 6 10 11 10H21"/><path d="M3 17h3.500c1.700 0 2.900-1.200 4-2.800M13.500 9.800C14.600 8.200 15.800 7 17.500 7H21"/><path d="M18 4l3 3-3 3M18 14l3 3-3 3"/></svg>';
var miecz = '<svg' + S + '><path d="M20 4l-1 4.500L10 17.500 6.500 14l9-9L20 4z"/><path d="M4.500 13l6.500 6.500M7.500 16.500L4 20"/></svg>';
var info = '<span class="inf" data-hit><i class="info">i</i></span>';
function gem(n) { return '<span class="gemn">' + n + '</span>'; }
// the part of the picture a tile shows (ImageRectSize in the game): x, y from its left top corner, z = its width shown
function kadr(w, x, y, z) { var i = w / z; return 'height:' + i.toFixed(1) + 'px;left:' + (-x * i).toFixed(1) + 'px;top:' + (-y * i).toFixed(1) + 'px;bottom:auto;transform:none'; }
function kaf(img, sel, price, st, ist) { return '<div class="kaf' + (sel ? ' sel' : '') + '" data-hit style="' + (st || '') + '"><img src="img/' + img + '.webp" style="' + (ist || '') + '">' + (price ? '<span class="cena">' + gem(price) + '</span>' : '') + '</div>'; }
function probki(list, sel, w, d) { return '<div class="kolory">' + list.map(function (c, k) { return '<span class="prob' + (k === sel ? ' sel' : '') + '" data-hit="' + (tel ? '' : 40) + '" style="--c:' + c.replace('!', '') + (w && !tel ? ';--w:' + w + 'px;--d:' + d + 'px' : '') + '"><i></i>' + (/!/.test(c) ? lock : '') + '</span>'; }).join('') + '</div>'; }
function nazwa(n, price, i) { return '<div class="nazwa' + (price || i ? ' p' : '') + '"><h2 data-fit>' + n + '</h2>' + (i ? info : '') + (price ? '<span class="btn primary small" data-hit>Kup ' + gem(price) + '</span>' : '') + '</div>'; }

var HAIR = ['#141210', '#2E2620', '#4A3020', '#5A3A24', '#6E2E18', '#8A3A1E', '#A55A2A', '#8C6A3A', '#C9A86A', '#D8BC7A', '#9A9690', '#E8E4DA'];
// natural tones by lightness (the two of 2026-12-07 in their places), then the fantasy ones
var SKIN = ['#F6DCC6', '#EFCDAF', '#E3B992', '#D9B48A', '#D6A57C', '#C68C63', '#A9714B', '#8C5A3B', '#6E442C', '#553323', '#3E2519', '#2C1A12', '#A9A7A2', '#8E9478', '#A8BCCB!', '#6A5A7E!'];
var EYES = ['#5C3C24', '#3B2617', '#94642A', '#6E6232', '#4A6A3A', '#6F7880', '#41679A', '#8FA7BA'];
var HAIRS = 'short fringe charmer slicked curls bob long straight mane ponytail sidetail braid twinbraids warrior bun shaved'.split(' ');
var BEARDS = 'none stubble moustache goatee vandyke chinstrap short full bushy long handlebar:150 muttonchops:150 forked:200 braided:250 sage:250 twinbraids:300'.split(' ');
var FACES = 'calm stern young weary scarred bearded freckled sharp'.split(' ');
var BODIES = 'slim average broad tall stocky heroic'.split(' ');
function wiersz(b, x) { return '<div class="wiersz">' + (tel ? '' : '<b>' + b + '</b>') + x + '</div>'; }
function polka(grid, bar, top) { return tel ? '<div class="polka">' + grid + '<div class="ow-scroll"><i style="--t:' + (top || 0) + '%;--h:' + bar + '%"></i></div></div>' : grid; }
var W = tel ? 98 : gra ? 117 : 125, h = tel ? 87 : gra ? 126 : 146, hs = '--h:' + h + 'px';
var B = tel ? '--h:84px' : hs;
var P = {
  twarz: function () { var a = '<div class="siatka duze">' + FACES.map(function (f, k) { return kaf('face_' + f, k === 0, 0, '--h:' + (tel ? 118 : gra ? 124 : 168) + 'px', 'width:' + (tel || gra ? 89 : 100) + '%;height:auto;bottom:auto;top:' + (tel || gra ? -13 : -17) + 'px'); }).join('') + '</div>' +
    wiersz('Brwi', '<div class="siatka brwi">' + [1, 2, 3, 4, 5, 6].map(function (n) { return kaf('brows_' + n, n === 1, 0, '--h:58px'); }).join('') + '</div>') +
    wiersz('Oczy', probki(EYES, 0, 42, 32)) + wiersz('Skóra', probki(SKIN, 2, 42, 32));
    return nazwa('Twarz Ardena') + (tel ? '<div class="przewin" style="display:contents">' + polka(a, 52) + '</div>' : a); },
  wlosy: function () { return nazwa('Grzywa') + polka('<div class="siatka">' + HAIRS.map(function (f) { return kaf('hair_' + f, f === 'mane', 0, hs, kadr(W, .05, .055, tel ? .8 : .78)); }).join('') + '</div>', 78) + wiersz('Kolor', probki(HAIR, 5, 54, 36)); },
  zarost: function () { return nazwa('Rozwidlona broda', 200) + polka('<div class="siatka">' + BEARDS.map(function (f) { var a = f.split(':'); return kaf('beard_' + a[0], a[0] === 'forked', a[1], B, tel ? kadr(W, -.13, .195, .94) : kadr(W, .16, .197, .68)); }).join('') + '</div>', 70, 30) + wiersz('Kolor', probki(HAIR, 5, 54, 36)); },
  sylwetka: function () { return nazwa('Sylwetka: średnia', 0, 1) + '<div class="siatka" style="--h:' + (tel ? 124 : gra ? 230 : 334) + 'px;--i:90%">' + BODIES.map(function (f) { return kaf('body_' + f, f === 'average', 0, '', 'bottom:4%'); }).join('') + '</div><div style="margin-top:' + (tel ? 4 : 20) + 'px">' +
    [['Wzrost', 50], ['Budowa', 50], ['Głowa', 50]].map(function (s) { return '<div class="suw"><b>' + s[0] + '</b><div class="tor" data-tor><i style="--v:' + s[1] + '%;--l:' + Math.abs(s[1] - 50) + '%"></i><u style="--v:' + s[1] + '%"></u></div></div>'; }).join('') + '</div>'; },
};
var HERO = { // image, css (PC creator, PC in-game window, phone): what the camera shows on the tab
  wlosy: ['glowa_wlosy', 'height:620px;top:12px', 'height:560px;top:20px', 'height:264px;top:50px'], twarz: ['glowa_twarz', 'height:650px;top:12px', 'height:560px;top:20px', 'height:264px;top:50px'],
  zarost: ['glowa_broda', 'height:630px;top:12px', 'height:560px;top:20px', 'height:264px;top:50px'], sylwetka: ['cala', 'height:436px;bottom:68px', 'height:450px;bottom:70px', 'height:164px;bottom:62px'] }[t];
var full = t === 'sylwetka';
var stroj = gra ? '' : '<div class="stroj"><span class="on" data-hit><u data-fit>Strój gry</u></span><span data-hit><u data-fit>Mój awatar</u></span></div>';
// the hint is drawn on one picture, as if hovered
var atak = gra ? '' : '<span class="turn atak" data-hit>' + miecz + (full && !tel ? '<em>Pokaż atak</em>' : '') + '</span>';
var klasy = gra ? '' : '<div class="klasy">' + [['warrior', 'Wojownik'], ['hunter', 'Łowca'], ['mage', 'Mag'], ['cleric', 'Kapłan']].map(function (k, n) { return '<div class="kl' + (n ? '' : ' on') + '" data-hit><img src="img/class_' + k[0] + '.webp"><span data-fit>' + k[1] + '</span></div>'; }).join('') + info + '</div>';
var scena = '<div class="scena' + (full ? ' stoi' : '') + '">' + (full ? '<div class="dais" style="' + (tel ? 'width:170px;height:34px;bottom:54px' : 'width:300px;height:62px;bottom:52px') + '"></div>' : '') + '<img class="fig" src="img/' + HERO[0] + '.webp" style="' + HERO[tel ? 3 : gra ? 2 : 1] + '">' +
  (tel && !gra ? stroj + '<div class="kn">Wojownik</div>' : '') + '<div class="dol"><span class="btn small stone" data-hit>' + (tel ? '' : mix) + 'Losuj</span><span class="btn small stone" data-hit>' + (tel ? '' : undo) + 'Cofnij</span>' + atak + '<span class="turn" data-hit>' + rot + '</span></div></div>';
var TABS = [['twarz', 'Twarz'], ['wlosy', 'Włosy'], ['zarost', 'Zarost'], ['ozdoby', 'Ozdoby'], ['sylwetka', 'Sylwetka']];
var dice = '<span class="btn stone kostka" data-hit><img src="../../../../art/zespol/hud/ikony/svg/A/dice.svg"></span>';
var pole = '<div class="pole" data-hit>Brannok<em>Imię wolne</em></div>' + dice, submit = '<span class="btn primary glowny" data-hit>Utwórz i graj</span>';
var html;
if (tel) html = '<div class="ow-head"><span class="btn stone back" data-hit>‹</span>' + pole + submit + '</div><div class="ow-body"><div class="rail">' +
  TABS.map(function (x) { return '<div class="rt' + (x[0] === t ? ' on' : '') + '" data-hit><img src="ikony/' + x[0] + '.svg"></div>'; }).join('') + '</div><div class="ow-board jedna"><div style="display:flex;flex-direction:column;gap:6px;min-height:0">' + klasy + scena + '</div><div class="prawo">' + P[t]() + '</div></div></div>';
else html = '<div class="ow-head">' + (gra ? '<div class="ow-x" data-hit>×</div>' : '<span class="btn small stone back" data-hit>‹ Wróć</span>') + '<div class="plqw"><div class="plq"><i class="gem"></i><span>' + (gra ? 'Wygląd' : 'Nowy bohater') + '</span><i class="gem"></i></div></div></div>' +
  '<div class="ow-body"><div class="lewa"><div class="ow-board">' + klasy + stroj + scena + '</div></div><div class="prawa"><div class="ow-tabs">' +
  TABS.map(function (x) { return '<div class="ow-tab' + (x[0] === t ? ' on' : '') + '" data-hit><img src="ikony/' + x[0] + '.svg"><span data-fit>' + x[1] + '</span></div>'; }).join('') + '</div><div class="ow-board">' + P[t]() + '</div></div></div>' +
  '<div class="stopka">' + (gra ? '<span class="koszt">Włosy i broda: za darmo.</span><span class="btn primary glowny" data-hit>Zmień wygląd</span>' : '<label>Imię bohatera</label>' + pole + submit) + '</div>';
document.body.insertAdjacentHTML('afterbegin', '<div class="screen"><div class="ow ' + (tel ? 'tel' : '') + '">' + html + '</div></div>');
// a list opens where the picked tile is seen
var pick = document.querySelector('.polka .kaf.sel'), box = pick && pick.closest('.polka'), over = pick ? pick.offsetTop + pick.offsetHeight + 6 - box.clientHeight : 0;
if (over > 0) box.querySelector('.siatka').style.marginTop = -over + 'px';
})();
