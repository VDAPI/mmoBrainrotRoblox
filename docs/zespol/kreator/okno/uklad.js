// The window as the game's code places it: uklad.html?o=pc|gra|tel&t=outfit|face|hair|beard|body&u=PLACES.js (uklad.luau);
// for t=outfit: &k=Warrior|Hunter|Mage|Cleric &n=the picked outfit, 1..5.
(function () {
var q = new URLSearchParams(location.search), o = q.get('o') || 'pc', t = q.get('t') || 'hair';
var s = document.createElement('script'); s.src = q.get('u'); s.onload = draw; document.head.appendChild(s);
function box(r, cls, inner, css) { return '<div class="a ' + cls + '" style="left:' + r.left + 'px;top:' + r.top + 'px;width:' + (r.right - r.left) + 'px;height:' + (r.bottom - r.top) + 'px;' + (css || '') + '">' + (inner || '') + '</div>'; }
function draw() {
  var U = window.UKLAD[o], w = U.window, f = U.frame, p = U.pages[t], tel = f.phone, gra = o === 'gra', out = '';
  var K = q.get('k') || 'Warrior', N = +(q.get('n') || 1), H5 = window.UKLAD.outfits[K], KI = ['Warrior', 'Hunter', 'Mage', 'Cleric'].indexOf(K);
  function sheet(c, wide, css) { var z = wide / c.w; return '<div class="a" style="width:' + wide + 'px;height:' + c.h * z + 'px;background:url(../../../../art/ui/' + c.sheet + ') ' + -c.x * z + 'px ' + -c.y * z + 'px/' + 1024 * z + 'px;' + (css || '') + '"></div>'; }
  document.body.className = (tel ? 'tel ' : 'pc ') + (gra ? 'gra' : '');
  var S = ' viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round" stroke-linejoin="round"';
  var rot = '<svg' + S + '><path d="M4 12c0-2.800 3.600-5 8-5s8 2.200 8 5-3.600 5-8 5"/><path d="M15 13.500L11.500 17l3.500 3.500"/></svg>';
  var miecz = '<svg' + S + '><path d="M20 4l-1 4.500L10 17.500 6.500 14l9-9L20 4z"/><path d="M4.500 13l6.500 6.500M7.500 16.500L4 20"/></svg>';
  var info = '<i class="info">i</i>', gem = '<span class="gemn">200</span>';
  var C = { hairColor: ['#141210', '#2E2620', '#4A3020', '#5A3A24', '#6E2E18', '#8A3A1E', '#A55A2A', '#8C6A3A', '#C9A86A', '#D8BC7A', '#9A9690', '#E8E4DA'],
    skin: ['#F6DCC6', '#EFCDAF', '#E3B992', '#D6A57C', '#C68C63', '#A9714B', '#8C5A3B', '#6E442C', '#553323', '#3E2519', '#D9B48A', '#2C1A12', '#A9A7A2', '#8E9478', '#A8BCCB', '#6A5A7E'],
    eyes: ['#5C3C24', '#3B2617', '#94642A', '#6E6232', '#4A6A3A', '#6F7880', '#41679A', '#8FA7BA'] };
  var IMG = { hair: 'short fringe charmer slicked curls bob long straight mane ponytail sidetail braid twinbraids warrior bun shaved', beard: 'none stubble moustache goatee vandyke chinstrap short full bushy long handlebar muttonchops forked braided sage twinbraids',
    face: 'calm stern young weary scarred bearded freckled sharp', body: 'slim average broad tall stocky heroic', brows: '1 2 3 4 5 6' };
  var PICK = { hair: 9, beard: 13, face: 1, body: 2, brows: 1, hairColor: 6, eyes: 1, skin: 3 };
  var LABEL = { eyes: 'Oczy', skin: 'Skóra', brows: 'Brwi', hairColor: 'Kolor' };
  // the boards
  out += box({ left: w.left.right, top: 0, right: w.right.left, bottom: w.left.bottom }, 'pion');
  out += box(w.left, 'ow-board') + box(w.right, 'ow-board');
  // the left one
  var full = t === 'body' || t === 'outfit', hero = { hair: 'glowa_wlosy', face: 'glowa_twarz', beard: 'glowa_broda', body: 'cala' }[t], H = w.preview.bottom - w.preview.top;
  out += box(w.preview, 'scena' + (full ? ' stoi' : ''), (full ? '<div class="dais" style="width:' + H * .56 + 'px;height:' + H * .11 + 'px;bottom:' + H * (tel ? .17 : .105) + 'px"></div>' : '') +
 (t === 'outfit' ? sheet(H5[N - 1].cell, H * .37, 'left:50%;margin-left:' + -H * .185 + 'px;bottom:' + H * (tel ? .16 : .085) + 'px;' + (tel ? 'transform:scale(.72);transform-origin:50% 100%' : '')) :
    '<img class="fig" src="img/' + hero + '.webp" style="' + (full ? 'height:' + H * (tel ? .58 : .8) + 'px;bottom:' + H * (tel ? .21 : .14) + 'px' : 'height:' + H * (tel ? 1.0 : 1.2) + 'px;top:' + (tel ? w.switch.bottom - w.switch.top - 4 : 12) + 'px') + '">'));
  if (w.classes.length) w.classes.forEach(function (r, i) { var n = [['warrior', 'Wojownik'], ['hunter', 'Łowca'], ['mage', 'Mag'], ['cleric', 'Kapłan']][i]; out += box(r, 'kl' + (i !== KI ? '' : ' on') + (w.classNames ? '' : ' bez'), '<img src="img/class_' + n[0] + '.webp"><span>' + n[1] + '</span>', 'z-index:3'); });
  if (w.info) out += box(w.info, 'inf', info, 'z-index:3');
  if (w.switch) out += box(w.switch, '', '<div class="stroj a" style="top:' + ((w.switch.bottom - w.switch.top) / 2 - 18) + 'px"><span class="on"><u style="margin-top:3px">Strój gry</u></span><span><u style="margin-top:3px">Mój awatar</u></span></div>', 'z-index:4');
  if (w.switch && !w.classNames) out += '<div class="a tyt" style="left:' + (w.preview.left + 6) + 'px;top:' + (w.switch.bottom - 2) + 'px;font-size:17px;z-index:4;text-shadow:0 1px 3px #000">' + ['Wojownik', 'Łowca', 'Mag', 'Kapłan'][KI] + '</div>';
  var T = w.tools, x = T.left; [['Losuj', tel ? 66 : 78], ['Cofnij', tel ? 70 : 82]].forEach(function (b) { out += box({ left: x, top: T.top, right: x + b[1], bottom: T.bottom }, 'btn stone', b[0], 'z-index:5;font-size:17px'); x += b[1] + 8; });
  out += box({ left: T.right - w.hit, top: T.top, right: T.right, bottom: T.bottom }, 'turn', rot, 'z-index:5');
  if (!gra) out += box({ left: T.right - 2 * w.hit - 8, top: T.top, right: T.right - w.hit - 8, bottom: T.bottom }, 'turn atak', miecz, 'z-index:5');
  // the tabs
  x = w.tabs.left; (gra ? [] : [['outfit', 'stroj', 'Strój']]).concat([['face', 'twarz', 'Twarz'], ['hair', 'wlosy', 'Włosy'], ['beard', 'zarost', 'Zarost'], ['extras', 'ozdoby', 'Ozdoby'], ['body', 'sylwetka', 'Sylwetka']]).forEach(function (b, i) {
    var on = b[0] === t, h = on ? w.band : w.hit, k = tel ? 22 : 28; out += box({ left: x, top: w.band - h, right: x + U.tabs[i], bottom: w.band }, 'zak' + (on ? ' on' : ''), '<img src="ikony/' + b[1] + '.svg" style="width:' + k + 'px;height:' + k + 'px;margin-right:' + (tel ? 5 : 8) + 'px">' + b[2], 'padding-left:' + U.pad + 'px;z-index:3'); x += U.tabs[i] + 4; });
  // the page
  function cell(field, r, i) { if (field === 'outfit') return box(r, 'kaf' + (i + 1 === N ? ' sel' : ''), sheet(H5[i].cell, r.right - r.left) + '<div class="a" style="left:0;right:0;bottom:0;height:30px;background:#0D1220E0;display:flex;align-items:center;justify-content:center;font-weight:500;font-size:' + (r.right - r.left < 100 ? 13 : 17) + 'px;color:' + (i + 1 === N ? 'var(--heading)' : 'var(--text)') + '">' + H5[i].name + '</div>', 'overflow:hidden');
    var on = i + 1 === PICK[field], cw = r.right - r.left, ch = r.bottom - r.top;
    if (C[field]) { var d = tel || cw > 48 ? 36 : 32; return box(r, 'prob' + (on ? ' sel' : ''), '<i style="width:' + d + 'px;height:' + d + 'px"></i>', '--c:' + C[field][i]); }
    var css = field === 'hair' ? 'width:' + cw / .78 + 'px;height:auto;left:' + -cw * .06 + 'px;top:' + -cw * .07 + 'px;bottom:auto;transform:none' : field === 'beard' ? 'width:' + cw / .72 + 'px;height:auto;left:' + -cw * .2 + 'px;top:' + (-cw * .27 - Math.max(0, cw * 1.16 - ch) * .5) + 'px;bottom:auto;transform:none' :
      field === 'face' ? 'width:100%;height:auto;top:' + -cw * .1 + 'px;bottom:auto' : field === 'brows' ? 'height:auto;width:172%;bottom:-20px' : 'bottom:4%;height:90%';
    return box(r, 'kaf' + (on ? ' sel' : ''), '<img src="img/' + field + '_' + IMG[field].split(' ')[i] + '.webp" style="' + css + '">' + (field === 'beard' && i > 9 ? '<span class="cena">' + gem + '</span>' : '')); }
  var page = '', two = tel && p.pinned, buy = t === 'beard' ? (tel ? 112 : 190) : 0;
  if (p.name.bottom > p.name.top) page += box({ left: p.name.left, top: p.name.top, right: p.name.right - (buy ? buy + 6 : 0), bottom: p.name.bottom }, 'tyt', { outfit: H5[N - 1].name, hair: 'Grzywa', beard: 'Rozwidlona broda', face: 'Twarz Ardena', body: 'Sylwetka: średnia' }[t] + (t === 'body' ? '<span style="margin-left:14px">' + info + '</span>' : ''), 'line-height:1.1;font-size:' + (two ? 17 : tel ? 20 : 24) + 'px');
  if (buy) page += box({ left: p.name.right - buy, top: p.name.top, right: p.name.right, bottom: p.name.bottom }, 'btn primary', 'Kup ' + gem, 'font-size:17px');
  var shelf = '', roll = 0, room = p.shelf.bottom - p.shelf.top;
  p.sections.forEach(function (c) { if (c.label && LABEL[c.field]) shelf += box(c.label, 'podpis', LABEL[c.field]); c.cells.forEach(function (r, i) { shelf += cell(c.field, r, i); }); });
  var first = p.sections[0], pick = first.cells[(t === 'outfit' ? N : PICK[first.field]) - 1];
  if (pick.bottom > room) roll = Math.min((pick.top + pick.bottom - room) / 2, p.canvas.h - room);
  page += box(p.shelf, 'polka2', '<div class="a" style="top:' + -roll + 'px;left:0">' + shelf + '</div>' + (p.canvas.h > room + 1 ? '<div class="ow-scroll" style="right:0"><i style="--t:' + 100 * roll / p.canvas.h + '%;--h:' + 100 * room / p.canvas.h + '%"></i></div>' : ''));
  if (p.hint) page += box(p.hint, '', 'Proste stroje na start, za darmo. Zmienisz je potem w garderobie.', 'display:flex;align-items:center;font-size:17px;color:var(--muted)');
  if (p.pinned) { if (p.pinned.label) page += box(p.pinned.label, 'podpis', LABEL[p.pinned.field]); page += '<div class="a" style="left:' + p.pinned.left + 'px;right:0;top:' + p.pinned.top + 'px;height:' + p.pinned.h + 'px;overflow:hidden">' + p.pinned.cells.map(function (r, i) { return cell(p.pinned.field, { left: r.left - p.pinned.left, right: r.right - p.pinned.left, top: 0, bottom: r.bottom - r.top }, i); }).join('') + '</div>'; }
  (p.sliders.length ? p.sliders : []).forEach(function (r, i) { page += box(r, 'suw', '<b style="width:82px">' + ['Wzrost', 'Budowa', 'Głowa'][i] + '</b><div class="tor"><u style="--v:50%"></u></div>', 'height:' + (r.bottom - r.top) + 'px'); });
  out += box(w.picker, '', page, 'z-index:2');
  // the row on the wood
  var row = '', n = U.name;
  if (n) { if (n.label.right > n.label.left) row += box(n.label, 'podpis', 'Imię bohatera', 'color:#F1E7D2;white-space:nowrap'); row += box(n.field, 'pole', 'Brannok<em>Imię wolne</em>') + box(n.dice, 'btn stone kostka', '<img src="../../../../art/zespol/hud/ikony/svg/A/dice.svg">') + box(n.button, 'btn primary', 'Utwórz i graj'); }
  else { var W = w.row.right - w.row.left; row += '<div class="a koszt" style="right:' + (w.button + 16) + 'px;top:15px">Włosy i broda: za darmo.</div>' + box({ left: W - w.button, top: 0, right: W, bottom: 52 }, 'btn primary', 'Zmień wygląd'); }
  out += box(w.row, '', row, 'z-index:4');
  var head = '<div class="ow-head">' + (gra ? '<div class="ow-x">×</div>' : '<span class="btn stone a" style="left:' + (tel ? 6 : 16) + 'px;top:' + (tel ? 0 : 4) + 'px;height:44px;width:84px;font-size:' + (tel ? 17 : 20) + 'px">‹ Wróć</span>') + '<div class="plqw"><div class="plq"><i class="gem"></i><span>' + (gra ? 'Wygląd' : 'Nowy bohater') + '</span><i class="gem"></i></div></div></div>';
  document.body.insertAdjacentHTML('afterbegin', '<div class="screen"><div class="ow a ' + (tel ? 'tel' : '') + '" style="--fw:' + (tel ? 5 : 8) + 'px;--hh:' + f.header + 'px;left:' + f.x + 'px;top:' + f.y + 'px;width:' + f.w + 'px;height:' + f.h + 'px">' + head + '<div class="a" style="left:0;top:' + f.header + 'px;right:0;bottom:0">' + out + '</div></div></div>');
  var k = document.createElement('script'); k.src = '../../../../art/zespol/hud/okno/okno.js'; document.body.appendChild(k);
}
})();
