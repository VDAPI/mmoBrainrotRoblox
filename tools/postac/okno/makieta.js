// Wardrobe mock-ups: makieta.html?v=A|B&d=pc|tel&t=stroj|zwierzaki|wierzchowce|swiatla&l=pl|en&n=1 (n: notes, PC only)
(function () {
var q = new URLSearchParams(location.search), V = q.get('v') || 'A', D = q.get('d') || 'pc', P = q.get('t') || 'stroj', L = q.get('l') || 'pl';
var tel = D === 'tel', i = L === 'en' ? 1 : 0, IC = '../../../art/zespol/hud/ikony/svg/A/';
document.body.className = V + ' ' + D;
document.documentElement.lang = L;
function T(a) { return a[i]; }
var S = {
  title: ['Garderoba', 'Wardrobe'], cats: [['Strój', 'Outfit'], ['Efekty', 'Effects'], ['Towarzysze', 'Companions'], ['Wyróżnienia', 'Marks'], ['Gesty', 'Gestures']],
  sets: ['Zestawy', 'Looks'], wear: ['Załóż', 'Wear'], off: ['Zdejmij', 'Take off'], buy: ['Kup', 'Buy'], save: ['Zapisz obecny', 'Save current'],
  worn: ['Założony', 'Worn'], wornPet: ['Przy tobie', 'With you'], soon: ['Wkrótce', 'Soon'], dyes: ['Barwienia: wkrótce', 'Dyes: soon'],
};
var lock = '<svg viewBox="0 0 16 16"><path d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2" fill="none" stroke="#D9C39A" stroke-width="2"/><rect x="2.5" y="7" width="11" height="7.5" rx="1.6" fill="#D9C39A"/></svg>';
var bag = '<svg viewBox="0 0 18 18"><path d="M3 6h12l1 10H2z" fill="#D9C39A"/><path d="M6 8V5a3 3 0 0 1 6 0v3" fill="none" stroke="#D9C39A" stroke-width="1.6"/></svg>';
var check = '<svg viewBox="0 0 16 16"><path d="M3 8.5l3.4 3.4L13 4.8" fill="none" stroke="#10240B" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var rot = '<svg viewBox="0 0 24 24" fill="none" stroke="#F1E7D2" stroke-width="2.4" stroke-linecap="round"><path d="M5 12a7 7 0 1 0 2.4-5.3"/><path d="M8 2.6L7 7l4.4.7"/></svg>';
function fmt(n) { return n >= 10000 ? String(n).replace(/(\d)(?=(\d{3})+$)/g, '$1 ') : String(n); }
function gem(n, cls, old) { return '<span class="gemn ' + (cls || '') + '">' + (old ? '<s>' + old + '</s>' : '') + fmt(n) + '</span>'; }
// state: w worn, o owned, number price, {off,p,old} the offer of the week, [pl,en] earned from, 's' soon
function state(s, wornText) {
  if (s === 'w') return '<div class="st wear">' + T(wornText || S.worn) + '</div>';
  if (s === 'o') return '<div class="st own">' + check + '</div>';
  if (s === 's') return '<div class="st soon">' + T(S.soon) + '</div>';
  if (typeof s === 'number') return '<div class="st">' + gem(s) + '</div>';
  if (s.off) return '<div class="off">−' + s.off + '%</div><div class="st">' + gem(s.p) + '</div>';
  return '<div class="st earn">' + lock + T(s) + '</div>';
}
function tile(o, sel, wornText) {
  var cls = 'tile' + (sel ? ' sel' : '') + (Array.isArray(o.s) ? ' locked' : '') + (o.s === 's' ? ' shade' : '');
  return '<div class="' + cls + '" data-hit style="--c:' + (o.c || '#5B6A92') + '">' + (o.lights ? '<div class="lights">' + o.lights + '</div>' : '') +
    (o.img ? '<img src="img/' + o.img + '.png" style="' + (o.css || '') + '">' : '') + state(o.s, wornText) + '<div class="nm' + (T(o.n).length > 18 ? ' long' : '') + '" data-fit>' + T(o.n) + '</div></div>';
}
function glow(x, y, r, c) { return '<i style="left:' + x + '%;top:' + y + '%;width:' + r + 'px;height:' + r + 'px;background:radial-gradient(circle,#FFFDF0 0 8%,' + c + ' 22%,' + c + '55 45%,#0000 70%)"></i>'; }
function ring(n, rx, ry, cx, cy, r, c, off) { var s = ''; for (var k = 0; k < n; k++) { var a = (k + (off || 0)) / n * 6.283; s += glow(cx + rx * Math.cos(a), cy + ry * Math.sin(a), r * (0.75 + 0.35 * Math.sin(a)), c); } return s; }

var W = '#3E5FA8';
var pages = {
  stroj: { cat: 0, kinds: [['Stroje', 'Outfits'], ['Wygląd broni', 'Weapon looks'], ['Rysy', 'Features']], kind: 0, filter: [['Moja klasa', 'My class'], ['Wszystkie', 'All']],
    hero: 'rycerz_zmierzchu_34', pick: 1, info: 1,
    items: [
      { n: ['Strażnik Bramy', 'Gate Warden'], img: 'straznik_bramy_34', s: 'w', c: '#2F6E78' }, { n: ['Rycerz Zmierzchu', 'Dusk Knight'], img: 'rycerz_zmierzchu_34', s: 1300, c: '#5570B8' },
      { n: ['Najemnik Północy', 'Northern Mercenary'], img: 'najemnik_polnocy_34', s: 'o', c: '#9A5B3A' }, { n: ['Żelazny Lord', 'Iron Lord'], img: 'zelazny_lord_34', s: { off: 30, p: 1050 }, c: '#8A3A44' },
      { n: ['Mieszczanin', 'Townsman'], img: 'uczen_akademii_34', s: 's' }, { n: ['Szlachcic', 'Nobleman'], img: 'astrolog_34', s: 's' }, { n: ['Wędrowiec', 'Wanderer'], img: 'pielgrzym_34', s: 's' }, { n: ['Zimowe Święto', 'Winter Feast'], img: 'mag_szronu_34', s: 's' }],
    name: ['Rycerz Zmierzchu', 'Dusk Knight'], sig: ['Mosiężna latarnia na łańcuchu, świeci w grze.', 'A brass lantern on a chain, it glows in the game.'],
    src: ['Smoczy Sklep, zostaje na zawsze', 'Dragon Shop, yours for good'], srcTel: ['Smoczy Sklep', 'Dragon Shop'], price: 1300, btn: 'buy' },
  zwierzaki: { cat: 2, kinds: [['Zwierzaki', 'Pets'], ['Wierzchowce', 'Mounts']], kind: 0, view: [['Z bliska', 'Close'], ['Przy tobie', 'With you']],
    hero: 'pet_fox', heroCss: { Apc: 'height:auto;width:292px;bottom:-6px', Atel: 'height:auto;width:226px;bottom:36px;left:50%', Bpc: 'height:350px;bottom:162px', Btel: 'height:180px;bottom:114px' }, pick: 0, info: 1, worn: S.wornPet,
    items: [
      { n: ['Lisek', 'Fox'], img: 'pet_fox', s: 'w', c: '#C06A36' }, { n: ['Sowa', 'Owl'], img: 'pet_owl', s: 'o', c: '#8A6A4A' }, { n: ['Chart', 'Hound'], img: 'pet_hound', s: 'o', c: '#8A7A6A' }, { n: ['Smoczek', 'Little Dragon'], img: 'pet_dragon', s: 1200, c: '#3E8A4A' },
      { n: ['Kotek', 'Cat'], img: 'pet_cat', s: 500, c: '#6A7088' }, { n: ['Żaba', 'Frog'], img: 'pet_frog', s: 400, c: '#5EA83A' }, { n: ['Kryształowy Duszek', 'Crystal Wisp'], img: 'pet_wisp', s: 900, c: '#5F9FD0' }, { n: ['Śnieżny Lis', 'Snow Fox'], img: 'pet_snowfox', s: ['Sezon 1', 'Season 1'], c: '#7FA8C8' }],
    name: ['Lisek', 'Fox'], sig: ['Poz. 1: +3% złota · +1% łupu', 'Lv 1: +3% gold · +1% loot'], src: ['Należy do ciebie', 'Yours'], btn: 'off', more: ['Karm i rozwijaj ›', 'Feed and level up ›'] },
  wierzchowce: { cat: 2, kinds: [['Zwierzaki', 'Pets'], ['Wierzchowce', 'Mounts']], kind: 1, mount: ['Gniady koń', 'Bay Horse'],
    hero: 'mountskin_herald', heroCss: { Apc: 'height:330px;bottom:14px', Atel: 'height:232px;bottom:52px;left:50%', Bpc: 'height:430px;bottom:180px', Btel: 'height:206px;bottom:127px' }, pick: 2, info: 1,
    items: [
      { n: ['Kupiecki juk', "Merchant's Pack"], img: 'mountskin_dapple', s: 'w', c: '#8A6A5A' }, { n: ['Kruczy', 'Raven Black'], img: 'mountskin_raven', s: 'o', c: '#6A6A80' }, { n: ['Barwy herolda', "Herald's Colours"], img: 'mountskin_herald', s: 900, c: '#4A62B0' }, { n: ['Barwy Łąk', 'Meadow Colours'], img: 'mountskin_meadow', s: ['Quest', 'Quest'], c: '#5E8A4A' },
      { n: ['Barwy Pogromcy Smoka', "Dragonslayer's Colours"], img: 'mountskin_dragonslayer', s: ['Boss', 'Boss'], c: '#8E949C' }, { n: ['Rząd Gladiatora', "Gladiator's Barding"], img: 'mountskin_gladiator', s: ['Arena', 'Arena'], c: '#A8483A' }],
    name: ['Barwy herolda', "Herald's Colours"], sig: ['Granatowy czaprak ze złotem i chorągwią.', 'A navy caparison with gold and a banner.'], src: ['Smoczy Sklep, tylko dla: Gniady koń', 'Dragon Shop, only for: Bay Horse'], srcTel: ['Tylko dla: Gniady koń', 'Only for: Bay Horse'], price: 900, btn: 'buy' },
  swiatla: { cat: 1, kinds: [['Aury', 'Auras'], ['Światła', 'Lights'], ['Ślady', 'Trails'], ['Broń', 'Weapon'], ['Awans', 'Level-up']], kind: 1,
    hero: 'straznik_bramy_34', heroLights: function (a) { return '<div class="lights">' + ring(7, a ? 36 : 17, 8, 50, a ? 58 : 46, 46, '#FFB648', .3) + '</div>'; }, pick: 0, info: 1,
    items: [
      { n: ['Krąg świec', 'Ring of Candles'], s: 1, c: '#7A5A34', lights: ring(6, 28, 13, 50, 42, 30, '#FFB648') }, { n: ['Błędne ogniki', 'Will-o-Wisps'], s: 2, c: '#2F6E78', lights: ring(3, 24, 16, 50, 42, 40, '#58E0D0', .4) },
      { n: ['Świetliki', 'Fireflies'], s: 3, c: '#4E6B34', lights: ring(9, 32, 20, 50, 42, 17, '#D8F060', .2) }, { n: ['Gwiezdny pył', 'Stardust'], s: 4, c: '#54479A', lights: ring(11, 34, 22, 50, 42, 15, '#C0B0FF', .6) }],
    name: ['Krąg świec', 'Ring of Candles'], sig: ['Siedem płomyków krąży wokół ciebie.', 'Seven small flames circle around you.'], src: ['Działa razem z aurą', 'Worn together with an aura'], btn: 'soon' },
};
var pg = pages[P];
if (P === 'swiatla') pg.items.forEach(function (o) { o.s = 's'; });
if (P === 'stroj') pg.items.forEach(function (o) { if (o.s === 's') o.c = '#4A5676'; });

var catIcons = ['<img src="' + IC + 'wardrobe.svg">', '<i data-i="flame"></i>', '<i data-i="wolf"></i>', '<img src="' + IC + 'crown.svg">', '<img src="' + IC + 'emotes.svg">'];
var tabs = S.cats.map(function (c, k) { return '<div class="ow-tab' + (k === pg.cat ? ' on' : '') + '" data-hit>' + catIcons[k] + '<span data-fit>' + T(c) + '</span></div>'; }).join('');
var rail = '<div class="rail">' + S.cats.map(function (c, k) { return '<div class="rt' + (k === pg.cat ? ' on' : '') + '" data-hit>' + catIcons[k] + '<span data-fit>' + T(c) + '</span></div>'; }).join('') + '</div>';
var wallet = '<div class="wallet"><span class="pl">' + gem(2450) + '</span><span class="plus" data-hit>+</span></div>';
var pills = '<div class="pills">' + pg.kinds.map(function (k, n) { return '<span class="pill' + (n === pg.kind ? ' on' : '') + '" data-hit>' + T(k) + (P === 'swiatla' && n === 1 ? '<i class="neu"></i>' : '') + '</span>'; }).join('') + '</div>';
function seg(a, on) { return '<div class="seg">' + a.map(function (k, n) { return '<i data-hit class="' + (n === on ? 'on' : '') + '">' + T(k) + '</i>'; }).join('') + '</div>'; }
var flt = pg.filter ? seg(pg.filter, 0) : pg.view ? seg(pg.view, 0) : pg.mount ? '<div class="picker"><b data-hit>◀</b><span>' + T(pg.mount) + '</span><b data-hit>▶</b></div>' : '';
var items = pg.items.map(function (o, k) { var c = Object.assign({}, o);
  if (/^pet_|^mountskin/.test(o.img || '')) { var h = V === 'A' ? (tel ? 92 : 108) : (tel ? 78 : 110); c.css = 'height:' + h + 'px;max-width:90%;object-fit:contain;top:' + (tel ? 10 : 14) + 'px;'; }
  return tile(c, k === pg.pick, pg.worn); }).join('');
var dyes = '<div class="dyes">' + ['#2B3F78', '#7A2E34', '#3E6B45', '#C9CED6', '#2A2A32'].map(function (c, k) { return '<span class="dye ' + (k ? 'off' : 'on') + '" data-hit style="--c:' + c + '"><i></i></span>'; }).join('') + '</div>';
var css = pg.heroCss ? pg.heroCss[V + D] : '';
function stage(extra) { return '<div class="stage"><div class="dais"></div><img class="fig" data-fig src="img/' + pg.hero + '.png" style="' + css + '">' + (pg.heroLights ? pg.heroLights(V === 'A') : '') + extra + '</div>'; }
var btn = pg.btn === 'buy' ? '<span class="btn primary" data-hit>' + T(S.buy) + ' ' + gem(pg.price, 'dark') + '</span>' : pg.btn === 'soon' ? '<span class="btn" data-hit style="opacity:.6">' + T(S.soon) + '</span>' : '<span class="btn" data-hit>' + T(pg.btn === 'off' ? S.off : S.wear) + '</span>';
var info = '<span class="hitbox" data-hit><i class="info">i</i></span>';
var name = '<div class="nmr"><h2 data-fit>' + T(pg.name) + '</h2>' + info + '</div>';
var src = '<div class="src">' + bag + '<span data-fit>' + T((tel || V === 'B') && pg.srcTel ? pg.srcTel : pg.src) + '</span></div>';
var more = pg.more ? '<span class="link" data-hit>' + T(pg.more) + '</span>' : '';
var setTiles = '<div class="set on" data-hit><img src="img/straznik_bramy_przod.png"></div><div class="set" data-hit><img src="img/najemnik_polnocy_przod.png"></div><div class="set" data-hit>+</div><div class="set" data-hit>' + lock + '</div><div class="set" data-hit>' + lock + '</div>';
function turn(style) { return '<span class="turn" data-hit style="' + style + '">' + rot + '</span>'; }

var body, head = '<div class="ow-head">' + wallet + '<div class="plqw"><div class="plq"><i class="gem"></i><span>' + T(S.title) + '</span><i class="gem"></i></div></div><div class="ow-x" data-hit>×</div></div>';
if (V === 'A') {
  var st = stage((P === 'stroj' ? dyes : '') + turn(tel ? 'left:6px;bottom:6px' : 'left:10px;bottom:10px') + (pg.view ? '<div style="position:absolute;left:6px;top:6px">' + flt + '</div>' : ''));
  if (tel) st = st.replace(/<\/div>$/, '<span class="turn setbtn" data-hit style="right:6px;bottom:6px">' + T(S.sets) + '</span></div>');
  var left = '<div class="left">' + st + (tel ? '' : '<div class="sets"><span class="cap" style="flex:1" data-fit>' + T(S.sets) + '</span>' + setTiles + '</div>') + '</div>';
  var det = '<div class="det"><div>' + name + '<div class="sig" data-fit>' + T(pg.sig) + '</div>' + (tel && pg.more ? '' : src) + '</div><div class="act">' + more + btn + '</div></div>';
  body = '<div class="ow-board"><div class="cols">' + left + '<div class="right"><div class="ctl">' + pills + (pg.view ? '' : flt) + '</div><div class="shelf"><div class="grid">' + items + '</div>' + (tel && pg.items.length > 5 ? '<div class="ow-scroll"><i style="--t:0%;--h:60%"></i></div>' : '') + '</div>' + det + '</div></div></div>';
  body = (tel ? '' : '<div class="ow-tabs">' + tabs + '</div>') + '<div class="ow-body">' + (tel ? rail : '') + body + '</div>';
} else {
  var side = '<div class="side"><span class="cap">' + T(S.sets) + '</span><div class="sets">' + setTiles + '</div><span class="btn" data-hit style="height:44px;font-size:18px">' + T(S.save) + '</span>' + (P === 'stroj' ? '<span class="cap" style="margin-top:8px">' + T(S.dyes) + '</span>' + dyes : '') + '</div>';
  var d2 = '<div class="det">' + name + '<div class="sig" data-fit>' + T(pg.sig) + '</div>' + (tel && pg.more ? '' : src) + '<div class="act">' + more + btn + '</div></div>';
  var ex = '<div class="ctl">' + pills + '</div><div class="flt">' + flt + '</div>' + d2 + side + turn(tel ? 'left:48%;margin-left:68px;bottom:136px' : 'left:50%;margin-left:150px;bottom:206px') +
    (tel ? '<span class="turn setbtn" data-hit>' + T(S.sets) + '</span>' : '') + '<div class="strip">' + items + '</div>';
  body = '<div class="ow-body">' + rail + '<div class="ow-board">' + stage(ex) + '</div></div>';
}
var notes = {
  A: [['L', 230, 'Podgląd stoi. Obracasz go palcem lub myszą; przycisk obraca o pół obrotu, bo podpis stroju bywa na plecach. W grze ma twoją twarz i włosy.'], ['L', 420, 'Tu wejdą 4 barwienia stroju, obok modelu. Do czasu wdrożenia rząd jest ukryty w grze.'], ['L', 790, 'Zestawy: dwa zapisane, jeden wolny, dwa z Garderobą+.'],
    ['R', 270, 'Dwa filtry zamiast sześciu. Wspólne stroje stoją za klasowymi, więc nie ma pustej zakładki.'], ['R', 400, 'Stan w rogu kafelka: założony, posiadany, cena, przecena albo źródło nagrody.'], ['R', 540, 'Cztery nowe wspólne: sylwetki zastępcze, aż stroje będą gotowe.'], ['R', 740, 'Nazwa, podpis stroju, skąd go wziąć i jeden główny przycisk. Reszta pod (i).']],
  B: [['L', 270, 'Karta wybranej rzeczy: nazwa, podpis, skąd ją wziąć, przycisk.'], ['L', 760, 'Kafelki w jednym pasku pod sceną. Przewijasz je w bok.'], ['R', 270, 'Zestawy, a pod nimi miejsce na 4 barwienia (ukryte, aż zadziałają).'], ['R', 560, 'Scena na całe okno. Postać stoi, obracasz ją palcem, myszą albo przyciskiem.']],
};
if (P === 'zwierzaki') notes = { A: [['L', 240, 'Z bliska: kamera na samym zwierzaku. Przy tobie: zwierzak obok postaci.'], ['R', 700, 'Bonus w jednej linii. Karmienie i poziomy zostają w oknie zwierzaka, tu jest do niego droga.']], B: [['R', 180, 'Z bliska: kamera na samym zwierzaku. Przy tobie: zwierzak obok postaci.'], ['L', 270, 'Bonus w jednej linii. Karmienie zostaje w oknie zwierzaka.']] };
if (P === 'wierzchowce') notes = { A: [['R', 270, 'Strzałki zmieniają wierzchowca, kafelki pokazują tylko jego wyglądy.'], ['L', 420, 'Obraz zastępczy (ikona 128 px). W grze stoi tu model 3D.']], B: [['R', 180, 'Strzałki zmieniają wierzchowca, pasek pokazuje tylko jego wyglądy.'], ['R', 560, 'Obraz zastępczy (ikona 128 px). W grze stoi tu model 3D.']] };
if (P === 'swiatla') notes = { A: [['R', 270, 'Nowy rodzaj „Światła”: osobne miejsce, noszone razem z aurą.'], ['R', 400, 'Cztery przykłady, nazwy do ustalenia.'], ['L', 420, 'Światło widać na postaci w obecnym stroju.']], B: [] };
var nn = '';
if (q.get('n') && !tel) nn = notes[V].map(function (c, k) { return '<div class="callout" data-n="' + (k + 1) + '" style="top:' + c[1] + 'px;' + (c[0] === 'L' ? 'left:' + (V === 'A' ? 110 : 20) : 'right:' + (V === 'A' ? 110 : 20)) + 'px">' + c[2] + '</div>'; }).join('');
document.body.insertAdjacentHTML('afterbegin', '<div class="screen">' + nn + '<div class="ow ' + (tel ? 'tel' : '') + '">' + head + body + '</div></div>');
document.querySelectorAll('.tel .plq .gem').forEach(function (g) { g.remove(); });
})();
