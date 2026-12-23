// Wardrobe mock-ups (OKNO.md): makieta.html?d=pc|pc1280|tel|tab&t=stroj|efekty|swiatla|zwierzaki|wierzchowce|tytuly|ramki|gesty|zestawy&l=pl|en
(function () {
var q = new URLSearchParams(location.search), D = q.get('d') || 'pc', P = q.get('t') || 'stroj', L = q.get('l') || 'pl';
var tel = D === 'tel', i = L === 'en' ? 1 : 0, IC = '../../../art/zespol/hud/ikony/svg/A/';
document.body.className = tel ? 'tel' : D === 'tab' ? 'pc tbl' : D === 'pc1280' ? 'pc mal' : 'pc';
document.documentElement.lang = L;
function T(a) { return typeof a === 'string' ? a : a[i]; }
var S = {
  title: ['Garderoba', 'Wardrobe'], cats: [['Strój', 'Outfit'], ['Efekty', 'Effects'], ['Towarzysze', 'Companions'], ['Wyróżnienia', 'Marks'], ['Gesty', 'Gestures']],
  sets: ['Zestawy', 'Looks'], set: ['Zestaw', 'Look'], wear: ['Załóż', 'Wear'], off: ['Zdejmij', 'Take off'], buy: ['Kup', 'Buy'], play: ['Pokaż', 'Play'], save: ['Zapisz obecny', 'Save current'],
  on: ['W użyciu', 'In use'], own: ['Masz', 'Owned'], empty: ['Pusty', 'Empty'], back: ['Wróć', 'Back'], shop: ['Smoczy Sklep', 'Dragon Shop'],
};
var lock = '<svg viewBox="0 0 16 16"><path d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2" fill="none" stroke="#D9C39A" stroke-width="2"/><rect x="2.5" y="7" width="11" height="7.5" rx="1.6" fill="#D9C39A"/></svg>';
var bag = '<svg viewBox="0 0 18 18"><path d="M3 6h12l1 10H2z" fill="#D9C39A"/><path d="M6 8V5a3 3 0 0 1 6 0v3" fill="none" stroke="#D9C39A" stroke-width="1.6"/></svg>';
var check = '<svg viewBox="0 0 16 16"><path d="M3 8.5l3.4 3.4L13 4.8" fill="none" stroke="#10240B" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
var star = '<svg viewBox="0 0 16 16"><path d="M8 1.6l1.9 4.1 4.5.5-3.3 3 .9 4.4L8 11.4l-4 2.2.9-4.4-3.3-3 4.5-.5z" fill="#FFC56E"/></svg>';
var rot = '<svg viewBox="0 0 24 24" fill="none" stroke="#F1E7D2" stroke-width="2.4" stroke-linecap="round"><path d="M5 12a7 7 0 1 0 2.4-5.3"/><path d="M8 2.6L7 7l4.4.7"/></svg>';
function gem(n, cls) { return '<span class="gemn ' + (cls || '') + '">' + n + '</span>'; }
// item: n the full name, t the tile's short one (cosmetic.<id>.short, only for names over 142 px at 15).
// state: 'w' in use, 'o' owned, number price, {off,p,old} the offer of the week, [pl,en] where it is earned
function sign(s) { return s === 'w' ? '<b class="sg w">' + star + '</b>' : s === 'o' ? '<b class="sg o">' + check + '</b>' : Array.isArray(s) ? '<b class="sg l">' + lock + '</b>' : ''; }
function line(s) {
  if (s === 'w') return '<span class="on">' + T(S.on) + '</span>';
  if (s === 'o') return '<span class="own">' + T(S.own) + '</span>';
  if (typeof s === 'number') return gem(s);
  if (s.off) return gem(s.p) + '<em>−' + s.off + '%</em>'; // the old price stands by the Buy button
  return T(s);
}
var ME = 'najemnik_polnocy';
function bust(id, cls) { return '<img class="' + (cls || 'bust') + '" src="img/' + id + '_kaf.png">'; }
function framed(f) { return '<div class="frm"><img src="img/' + f + '.png"><div>' + bust(ME) + '</div></div>'; }
function pic(o) { return o.fig ? bust(o.fig) : o.frame ? framed(o.frame) : '<img class="' + (o.k || 'obj') + '" src="img/' + o.img + '.png">'; }
function tile(o, sel) {
  return '<div class="tile' + (sel ? ' sel' : '') + (Array.isArray(o.s) ? ' locked' : '') + '" data-hit style="--c:' + (o.c || '#5B6A92') + '"><div class="pic">' + pic(o) + sign(o.s) + '</div>' +
    '<div class="bar"><div class="nm" data-fit>' + T(o.t || o.n) + '</div><div class="st" data-fit>' + line(o.s) + '</div></div></div>';
}
var companions = [['Zwierzaki', 'Pets'], ['Wierzchowce', 'Mounts']], effects = [['Aury', 'Auras'], ['Światła', 'Lights'], ['Ślady', 'Trails'], ['Broń', 'Weapon'], ['Awans', 'Level-up']], marks = [['Tytuły', 'Titles'], ['Ramki', 'Frames']];
var BUY = ['Smoczy Sklep, zostaje na zawsze', 'Dragon Shop, yours for good'];
var pages = {
  stroj: { cat: 0, kinds: [['Stroje', 'Outfits'], ['Wygląd broni', 'Weapon looks'], ['Rysy', 'Features']], kind: 0, filter: [['Moja klasa', 'My class'], ['Wszystkie', 'All']], hero: 'rycerz_zmierzchu', pick: 1,
    items: [
      { n: ['Najemnik Północy', 'Northern Mercenary'], t: ['Najemnik Północy', 'Mercenary'], fig: 'najemnik_polnocy', s: 'w', c: '#9A5B3A' }, { n: ['Rycerz Zmierzchu', 'Dusk Knight'], fig: 'rycerz_zmierzchu', s: 1300, c: '#5570B8' },
      { n: ['Strażnik Bramy', 'Gate Warden'], fig: 'straznik_bramy', s: 'o', c: '#2F6E78' }, { n: ['Żelazny Lord', 'Iron Lord'], fig: 'zelazny_lord', s: { off: 30, p: 1050 }, c: '#8A3A44' },
      { n: ['Mieszczanin', 'Burgher'], fig: 'mieszczanin', s: 900, c: '#8E6A32' }, { n: ['Szlachcic', 'Nobleman'], fig: 'szlachcic', s: 900, c: '#6B5AA0' }, { n: ['Wędrowiec', 'Wanderer'], fig: 'wedrowiec', s: 900, c: '#A07A3A' }, { n: ['Zimowe Święto', 'Winter Feast'], fig: 'zimowe_swieto', s: ['Wydarzenie', 'Event'], c: '#4A8AA0' }],
    name: ['Rycerz Zmierzchu', 'Dusk Knight'], sig: ['Mosiężna latarnia na łańcuchu, świeci w grze.', 'A brass lantern on a chain, it glows in the game.'], src: BUY, shop: 1, price: 1300 },
  efekty: { cat: 1, kinds: effects, kind: 0, hero: ME, fx: 1, pick: 1,
    items: [
      { n: ['Aura Męstwa', 'Aura of Valour'], img: 'aura_valor', s: 'w' }, { n: ['Aura Żaru', 'Ember Aura'], img: 'aura_ember', s: { off: 30, p: 455 } }, { n: ['Mroźna Aura', 'Frost Aura'], img: 'aura_frost', s: 500 }, { n: ['Aura Cienia', 'Shadow Aura'], img: 'aura_shadow', s: 650 },
      { n: ['Złota Aura', 'Golden Aura'], img: 'aura_gold', s: 500 }, { n: ['Mróz Praojca', 'Frost of the Forefather'], t: ['Mróz Praojca', "Forefather's Frost"], img: 'aura_ancestorfrost', s: ['Osiągnięcie', 'Achievement'] }, { n: ['Aura Zwycięzcy Sezonu', "Season Victor's Aura"], t: ['Zwycięzca Sezonu', 'Season Victor'], img: 'aura_arena_season', s: ['Arena', 'Arena'] }, { n: ['Serce Zimy', 'Heart of Winter'], img: 'aura_s1_winterheart', s: ['Sezon 1', 'Season 1'] }].map(function (o) { o.k = 'full'; return o; }),
    name: ['Aura Żaru', 'Ember Aura'], sig: ['Płomienie u stóp i iskry wokół ciebie.', 'Flames at your feet and sparks around you.'], src: BUY, shop: 1, price: 455, old: 650 },
  swiatla: { cat: 1, kinds: effects, kind: 1, hero: 'light_ogniki', view: '', pick: 0,
    items: [{ n: ['Błędne Ogniki', "Will-o'-the-Wisps"], img: 'light_ogniki_kaf', s: 600, k: 'full low' }],
    name: ['Błędne Ogniki', "Will-o'-the-Wisps"], sig: ['Trzy ogniki krążą wokół ciebie, także z aurą.', 'Three wisps circle you, also with an aura.'], src: BUY, shop: 1, price: 600 },
  zwierzaki: { cat: 2, kinds: companions, kind: 0, obj: 'pet_fox', objW: [366, 226, 330], pick: 0,
    items: [
      { n: ['Lisek', 'Fox'], img: 'pet_fox', s: 'w', c: '#C06A36' }, { n: ['Sowa', 'Owl'], img: 'pet_owl', s: 'o', c: '#8A6A4A' }, { n: ['Chart', 'Hound'], img: 'pet_hound', s: 'o', c: '#8A7A6A' }, { n: ['Lodowy Wilk', 'Ice Wolf'], img: 'pet_wolf_ice', s: 'o', c: '#4F7FA8' },
      { n: ['Smoczek', 'Little Dragon'], img: 'pet_dragon', s: 1200, c: '#5E8A9A' },
      { n: ['Kotek', 'Cat'], img: 'pet_cat', s: 500, c: '#8A7AA8' }, { n: ['Kryształowy Duszek', 'Crystal Wisp'], t: ['Duszek', 'Crystal Wisp'], img: 'pet_wisp', s: 900, c: '#5F7FC0' }, { n: ['Wilk Zmierzchu', 'Dusk Wolf'], img: 'pet_wolf_dusk', s: ['Sezon 2', 'Season 2'], c: '#9A80B0' }, { n: ['Żaba', 'Frog'], img: 'pet_frog', s: 400, c: '#7A7AB0' }, { n: ['Śnieżny Lis', 'Snow Fox'], img: 'pet_snowfox', s: ['Sezon 1', 'Season 1'], c: '#7FA8C8' }],
    k: 'pet', name: ['Lisek', 'Fox'], sig: ['Poz. 1: +3% złota · +1% łupu', 'Lv 1: +3% gold · +1% loot'], src: ['Należy do ciebie', 'Yours'], btn: 'off', more: ['Karm i rozwijaj ›', 'Feed and level up ›'] },
  wierzchowce: { cat: 2, kinds: companions, kind: 1, mount: ['Gniady koń', 'Bay Horse'], obj: 'mountskin_herald', objW: [318, 194, 280], pick: 2,
    items: [
      { n: ['Kupiecki juk', "Merchant's Pack"], img: 'mountskin_dapple', s: 'w', c: '#5E7A8A' }, { n: ['Kruczy', 'Raven Black'], img: 'mountskin_raven', s: 'o', c: '#8A7A90' }, { n: ['Barwy herolda', "Herald's Colours"], img: 'mountskin_herald', s: 900, c: '#7A8AB8' }, { n: ['Barwy Łąk', 'Meadow Colours'], img: 'mountskin_meadow', s: ['Quest', 'Quest'], c: '#6E9A5A' },
      { n: ['Barwy Pogromcy Smoka', "Dragonslayer's Colours"], t: ['Pogromca Smoka', 'Dragonslayer'], img: 'mountskin_dragonslayer', s: ['Quest', 'Quest'], c: '#8E949C' }, { n: ['Rząd Gladiatora', "Gladiator's Barding"], img: 'mountskin_gladiator', s: ['Arena', 'Arena'], c: '#B07A5A' }],
    name: ['Barwy herolda', "Herald's Colours"], sig: ['Granatowy czaprak ze złotem i chorągwią.', 'A navy caparison with gold and a banner.'], src: ['Smoczy Sklep, tylko dla: Gniady koń', 'Dragon Shop, only for: Bay Horse'], shop: 1, price: 900 },
  tytuly: { cat: 3, kinds: marks, kind: 0, hero: ME, small: 1, plate: ['Skryba', 'Scribe'], pick: 1,
    items: [
      { n: ['Pierwsze Kroki', 'First Steps'], img: 'title_firststeps', s: 'w' }, { n: ['Skryba', 'Scribe'], img: 'title_lorekeeper', s: 150 }, { n: ['Pielgrzym', 'Pilgrim'], img: 'title_pilgrim', s: 'o' }, { n: ['Nocna Straż', 'Nightwatch'], img: 'title_nightwatch', s: 200 },
      { n: ['Wysoko Urodzony', 'Highborn'], img: 'title_highborn', s: 250 }, { n: ['Związany Przysięgą', 'Oathbound'], img: 'title_oathbound', s: 200 }, { n: ['Żelazna Wola', 'Iron Will'], img: 'title_ironwill', s: ['Arena', 'Arena'] }, { n: ['Mistrz Łowów', 'Master of the Hunt'], img: 'title_huntlord', s: ['Zlecenia', 'Contracts'] }].map(function (o) { o.k = 'med'; return o; }),
    name: ['Skryba', 'Scribe'], sig: ['Napis pod imieniem, widzą go inni gracze.', 'A line under your name, other players see it.'], src: BUY, shop: 1, price: 150 },
  ramki: { cat: 3, kinds: marks, kind: 1, portrait: 'frame_royal', pick: 3,
    items: [
      { n: ['Brązowa ramka', 'Bronze Frame'], frame: 'frame_bronze', s: 'w' }, { n: ['Srebrna ramka', 'Silver Frame'], frame: 'frame_silver', s: 'o' }, { n: ['Runiczna ramka', 'Runic Frame'], frame: 'frame_runic', s: 200 }, { n: ['Królewska ramka', 'Royal Frame'], frame: 'frame_royal', s: 300 },
      { n: ['Cierniowa ramka', 'Thorned Frame'], frame: 'frame_thorns', s: 250 }, { n: ['Ramka Gladiatora', "Gladiator's Frame"], frame: 'frame_gladiator', s: ['Arena', 'Arena'] }, { n: ['Ramka Krwawego Księżyca', 'Blood Moon Frame'], t: ['Krwawy Księżyc', 'Blood Moon'], frame: 'frame_bloodmoon', s: ['Wydarzenie', 'Event'] }, { n: ['Ramka Szadzi', 'Rime Frame'], frame: 'frame_s1_rime', s: ['Sezon 1', 'Season 1'] }],
    name: ['Królewska ramka', 'Royal Frame'], sig: ['Zdobi twój portret u ciebie i w drużynie.', 'Decorates your portrait, also in a party.'], src: BUY, shop: 1, price: 300 },
  gesty: { cat: 4, kinds: [['Emotki', 'Emotes']], kind: 0, hero: ME, view: 'gest', pick: 0,
    items: [['Pozdrowienie', 'Greeting', 'wave', 'o'], ['Wskazanie', 'Point', 'point', 'o'], ['Śmiech', 'Laugh', 'laugh', 'o'], ['Brawo', 'Applause', 'clap', 'o'], ['Ukłon', 'Bow', 'bow', 50], ['Salut', 'Salute', 'salute', 50], ['Serce', 'Heart', 'heart', 100], ['Chuchanie w dłonie', 'Warm Breath', 's1_breath', ['Sezon 1', 'Season 1']]].map(function (e) { return { n: [e[0], e[1]], img: 'emote_' + e[2], s: e[3], k: 'emo' }; }),
    name: ['Pozdrowienie', 'Greeting'], sig: ['Machasz ręką do gracza obok.', 'You wave to the player beside you.'], src: ['Darmowa', 'Free'], btn: 'play' },
};
pages.zestawy = { cat: 0, setsOpen: 1, hero: 'straznik_bramy', pick: 1, name: ['Zestaw 2', 'Look 2'], sig: ['Strażnik Bramy · Mroźna Aura · Lisek', 'Gate Warden · Frost Aura · Fox'], btn: 'set',
  items: [[ME, 'w'], ['straznik_bramy', 'o'], 0, 1, 1] };
var pg = pages[P];
if (pg.k) pg.items.forEach(function (o) { o.k = 'obj ' + pg.k; });
var catIcons = ['<img src="' + IC + 'wardrobe.svg">', '<i data-i="flame"></i>', '<i data-i="wolf"></i>', '<img src="' + IC + 'crown.svg">', '<img src="' + IC + 'emotes.svg">'];
var tabs = '<div class="ow-tabs">' + S.cats.map(function (c, k) { return '<div class="ow-tab' + (k === pg.cat ? ' on' : '') + '" data-hit>' + catIcons[k] + '<span data-fit>' + T(c) + '</span></div>'; }).join('') + '</div>';
var rail = '<div class="rail">' + catIcons.map(function (c, k) { return '<div class="rt' + (k === pg.cat ? ' on' : '') + '" data-hit>' + c + '</div>'; }).join('') + '</div>';
function pill(k, on, x) { return '<span class="pill' + (on ? ' on' : '') + '" data-hit>' + (x || '') + T(k) + '</span>'; }

// the control row: the kinds of the tab, then its filter or the mount picker (owned sign, n/N)
var ctl = pg.setsOpen ? pill(S.back, 0, '◀&nbsp;')
  : pg.kinds.length < 2 ? '<span class="cap">' + T(pg.kinds[0]) + '</span>' : '<div class="pills">' + pg.kinds.map(function (k, n) { return pill(k, n === pg.kind); }).join('') + '</div>';
if (pg.filter) ctl += '<div class="seg">' + pg.filter.map(function (k, n) { return '<i data-hit class="' + (n ? '' : 'on') + '">' + T(k) + '</i>'; }).join('') + '</div>';
if (pg.mount) ctl += '<div class="picker"><b data-hit>◀</b><span class="mt"><span>' + check + T(pg.mount) + '</span><small>1/6</small></span><b data-hit>▶</b></div>';

// the shelf
var shelf;
if (pg.setsOpen) shelf = '<div class="grid sets5">' + pg.items.map(function (o, k) {
  var inner = o.length ? bust(o[0]) + sign(o[1]) : '<span class="big">' + (o ? lock : '+') + '</span>', st = o.length ? line(o[1]) : T(o ? 'Garderoba+' : S.empty);
  if (o === 1 && i) st = 'Wardrobe+';
  return '<div class="tile' + (k === pg.pick ? ' sel' : '') + '" data-hit style="--c:#5570B8"><div class="pic">' + inner + '</div><div class="bar"><div class="nm" data-fit>' + T(S.set) + ' ' + (k + 1) + '</div><div class="st" data-fit>' + st + '</div></div></div>'; }).join('') + '</div>';
else shelf = '<div class="grid' + (pg.items.length > 8 ? ' more' : '') + '">' + pg.items.map(function (o, k) { return tile(o, k === pg.pick); }).join('') + '</div>' + ((tel && pg.items.length > 4) || pg.items.length > 8 ? '<div class="ow-scroll"><i style="--t:0%;--h:' + (tel && pg.items.length < 9 ? 70 : tel ? 50 : 66) + '%"></i></div>' : '');

// the picked thing
var btn = pg.btn === 'set' ? '<span class="btn" data-hit>' + T(S.save) + '</span><span class="btn primary" data-hit>' + T(S.wear) + '</span>'
  : pg.price ? (pg.old ? '<s>' + pg.old + '</s>' : '') + '<span class="btn primary" data-hit>' + T(S.buy) + ' ' + gem(pg.price, 'dark') + '</span>' : '<span class="btn" data-hit>' + T(S[pg.btn]) + '</span>';
var det = '<div class="det"><div><div class="nmr"><h2 data-fit>' + T(pg.name) + '</h2>' + (pg.setsOpen ? '' : '<span class="hitbox" data-hit><i class="info">i</i></span>') + '</div><div class="sig" data-fit>' + T(pg.sig) + '</div>' +
  (tel || !pg.src ? '' : '<div class="src">' + (pg.shop ? bag : '') + '<span data-fit>' + T(pg.src) + '</span></div>') + '</div><div class="act">' + (pg.more ? '<span class="link" data-hit>' + T(pg.more) + '</span>' : '') + btn + '</div></div>';

// the preview on the scene
// an animal stands on the wide plinth (okno.css .comp: its centre, from the left and from the bottom) by the middle of its feet
var AT = tel ? [131, 93] : D === 'tab' ? [165, 132] : [205, 120];
function stand(id, w) {
  var f = FEET[id], h = w * f.h / f.w, xs = f.feet.map(function (p) { return p[0]; }), ys = f.feet.map(function (p) { return p[1]; });
  var mx = (Math.min.apply(0, xs) + Math.max.apply(0, xs)) / 2, my = (Math.min.apply(0, ys) + Math.max.apply(0, ys)) / 2;
  return '<img class="thing" data-thing="' + id + '" src="img/' + id + '.png" style="width:' + w + 'px;left:' + (AT[0] - mx * w) + 'px;bottom:' + (AT[1] - (1 - my) * h) + 'px">';
}
var show = pg.obj ? stand(pg.obj, pg.objW[tel ? 1 : D === 'tab' ? 2 : 0])
  : pg.portrait ? '<div class="plate">' + framed(pg.portrait) + '<b>Aldren</b><span>Lv 24</span></div>'
  : (pg.fx ? aura(0) : '') + '<img class="fig" data-fig src="img/' + pg.hero + (pg.view === '' ? '' : '_' + (pg.view || '34')) + '.png">' + (pg.fx ? aura(1) : '') + (pg.plate ? '<div class="over"><b>Aldren</b><span>' + T(pg.plate) + '</span></div>' : '');
var turn = pg.portrait ? '' : '<span class="turn" data-hit>' + rot + '</span>';
var sets = tel ? '<span class="turn setbtn' + (pg.setsOpen ? ' on' : '') + '" data-hit>' + T(S.sets) + '</span>' : '<div class="sets"><span class="cap" data-fit>' + T(S.sets) + '</span><div class="set on" data-hit>' + bust(ME) + '</div><div class="set" data-hit>' + bust('straznik_bramy') + '</div><div class="set" data-hit>+</div><div class="set" data-hit>' + lock + '</div><div class="set" data-hit>' + lock + '</div></div>';
var left = '<div class="left' + (pg.small ? ' small' : pg.obj ? ' comp' : pg.view === '' ? ' lamp' : '') + '">' + (pg.portrait ? '' : '<div class="dais"></div>') + show + turn + sets + '</div>';

var title = T(S.title) + (tel ? ': ' + T(pg.setsOpen ? S.sets : S.cats[pg.cat]) : '');
var head = '<div class="ow-head"><div class="wallet"><span class="pl">' + gem(2450) + '</span><span class="plus" data-hit>+</span></div><div class="plqw"><div class="plq">' + (tel ? '' : '<i class="gem"></i>') + '<span>' + title + '</span>' + (tel ? '' : '<i class="gem"></i>') + '</div></div><div class="ow-x" data-hit>×</div></div>';
document.body.insertAdjacentHTML('afterbegin', '<div class="screen"><div class="ow ' + (tel ? 'tel' : '') + '">' + head + (tel ? '' : tabs) + '<div class="ow-body">' + (tel ? rail : '') + '<div class="ow-board stage">' + left +
  '<div class="right"><div class="ctl">' + ctl + '</div><div class="shelf">' + shelf + '</div>' + det + '</div></div></div></div></div>');
// long names: the game's TextMeasure.fitSize, never under 15
document.fonts.ready.then(function () { document.querySelectorAll('.tile .nm').forEach(function (e) { for (var f = 17; e.scrollWidth > e.clientWidth && f > 15; f -= .5) e.style.fontSize = f - .5 + 'px'; }); });
})();
