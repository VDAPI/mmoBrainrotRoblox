// hud.kolumna: wspólne klocki makiet (panele kolumny). Wstawia SVG ikon i wypełnia elementy [data-p="..."].
(function () {
  var SYM = '<svg width="0" height="0" style="position:absolute"><defs>' +
    '<symbol id="i-crown" viewBox="0 0 24 24"><path d="M3 7l4.5 4L12 4l4.5 7L21 7l-2 11H5z"/><rect x="5" y="19" width="14" height="2.5" rx="1"/></symbol>' +
    '<symbol id="i-swords" viewBox="0 0 24 24"><path d="M4 3l7.5 7.5-1.6 1.6L2.5 4.6V3zM20 3h1.5v1.6l-9.4 9.4 1.9 1.9-1.4 1.4-1.9-1.9-2.6 2.6.9.9-1.4 1.4-3.6-3.6 1.4-1.4.9.9 2.6-2.6-1.9-1.9 1.4-1.4 1.9 1.9zM15.6 13.7l5 5 .9-.9 1.4 1.4-3.6 3.6-1.4-1.4.9-.9-5-5z"/></symbol>' +
    '<symbol id="i-moon" viewBox="0 0 24 24"><path d="M15.5 2.5A9.5 9.5 0 1 0 21.5 17 8 8 0 0 1 15.5 2.5z"/></symbol>' +
    '<symbol id="i-glass" viewBox="0 0 24 24"><path d="M5 2h14v2h-1.5c0 3.5-2 5.6-4 8 2 2.4 4 4.5 4 8H19v2H5v-2h1.5c0-3.5 2-5.6 4-8-2-2.4-4-4.5-4-8H5zm3.6 2c.2 2.4 1.6 4.1 3.4 6 1.8-1.9 3.2-3.6 3.4-6zM9 20h6c-.4-1.8-1.6-3.1-3-4.6-1.4 1.5-2.6 2.8-3 4.6z"/></symbol>' +
    '<symbol id="i-scroll" viewBox="0 0 24 24"><path d="M6 3h11a3 3 0 0 1 3 3v1h-3v11a3 3 0 0 1-3 3H6a3 3 0 0 1-3-3v-1h3V6a3 3 0 0 1 0-3zm2 4v2h7V7zm0 4v2h7v-2zm0 4v2h5v-2z"/></symbol>' +
    '<symbol id="i-cup" viewBox="0 0 24 24"><path d="M6 3h12v2h3v3a4 4 0 0 1-4 4h-.4A5 5 0 0 1 13 15v3h3v3H8v-3h3v-3a5 5 0 0 1-3.6-3H7a4 4 0 0 1-4-4V5h3zm-1 4v1a2 2 0 0 0 2 2V7zm14 0h-2v3a2 2 0 0 0 2-2z"/></symbol>' +
    '<symbol id="i-chev" viewBox="0 0 10 10"><path d="M3 1l5 4-5 4z"/></symbol>' +
    '<symbol id="i-arrow" viewBox="0 0 12 12"><path d="M1 5h6V2l4.5 4L7 10V7H1z"/></symbol>' +
    '<symbol id="i-sword" viewBox="0 0 24 24"><path d="M20.5 2.5h1v1L11 14l-1-1zM6.2 13.4l4.4 4.4-1.3 1.3-1.2-1.2-3 3-1.6-1.6 3-3-1.2-1.2z"/></symbol>' +
    '<symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 2l8 3v6c0 5.2-3.4 9.1-8 11-4.6-1.9-8-5.8-8-11V5zm0 2.2V19.7c3.4-1.6 5.8-4.8 5.8-8.7V6.5z"/></symbol>' +
    '<symbol id="i-flame" viewBox="0 0 24 24"><path d="M12.5 2c.8 4 6.5 6.4 6.5 12.2A7 7 0 0 1 5 14.5c0-3.4 2.2-5.4 3.4-7.6.3 2.4 1.3 3.6 2.6 4C11.3 7.8 10.6 5 12.5 2zM12 21a3 3 0 0 0 3-3c0-2.2-2-3.2-2.6-5-.9 1.8-3.4 3-3.4 5a3 3 0 0 0 3 3z"/></symbol>' +
    '<symbol id="i-burst" viewBox="0 0 24 24"><path d="M12 1l2 7 6-4-3.5 6.3L23 12l-6.5 1.7L20 20l-6-4-2 7-2-7-6 4 3.5-6.3L1 12l6.5-1.7L4 4l6 4z"/></symbol>' +
    '<symbol id="i-swirl" viewBox="0 0 24 24"><path d="M12 3a9 9 0 1 0 9 9h-2.2A6.8 6.8 0 1 1 12 5.2a4.6 4.6 0 0 1 0 9.2 2.4 2.4 0 0 1 0-4.8V7.4a4.6 4.6 0 0 0 0 9.2 6.8 6.8 0 0 0 0-13.6z"/></symbol>' +
    '</defs></svg>';
  document.body.insertAdjacentHTML('afterbegin', SYM);

  function ic(id) { return '<svg><use href="#i-' + id + '"/></svg>'; }
  function head(k, icon, title, value, open, hot) {
    return '<div class="ph"><span class="em">' + ic(icon) + '</span><span class="pt">' + title + '</span>' +
      (value ? '<span class="pv' + (hot ? ' hot' : '') + '">' + value + '</span>' : '<span class="pv"></span>') +
      '<svg class="kcv' + (open ? ' open' : '') + '"><use href="#i-chev"/></svg></div>';
  }
  function ring(p, ok) { var C = 2 * Math.PI * 5.5; return '<svg class="tmr' + (ok ? ' ok' : '') + '" viewBox="0 0 14 14"><circle class="t" cx="7" cy="7" r="5.5"/><circle class="v" cx="7" cy="7" r="5.5" stroke-dasharray="' + (C * p / 100) + ' ' + C + '" transform="rotate(-90 7 7)"/></svg>'; }
  var RV = '<span class="rv a"></span><span class="rv b"></span><span class="rv c"></span><span class="rv d"></span>';
  function panel(k, inner, extra) { return '<div class="pn ' + k + ' ' + (extra || '') + '"><span class="glow"></span>' + inner + RV + '</div>'; }

  var P = {
    // boss świata otwarty: pasek z fazami, jedna linia stanu, udział
    boss: panel('k-boss', head('k-boss', 'crown', 'Hrimvald', '', true) +
      '<div class="kb"><div class="hpbar"><i style="width:64%"></i><s style="left:66.6%"></s><s style="left:33.3%"></s><b>64% · faza 2/3</b></div>' +
      '<div class="ln"><span class="n mut">Udział 8% <span style="color:var(--ok);font-weight:800">✓ nagroda</span></span><span class="c">12:40</span></div></div>'),
    bossF: panel('k-boss', head('k-boss', 'crown', 'Hrimvald', '64% · 12:40', false, true), 'folded'),
    // wydarzenie świata (Inwazja) otwarte
    event: panel('k-event', head('k-event', 'swords', 'Inwazja', '', true) +
      '<div class="kb"><div class="hpbar"><i style="width:38%"></i><b>Faza 2/6</b></div>' +
      '<div class="ln"><span class="n mut">Zostało</span><span class="c">8:15</span></div></div>'),
    eventF: panel('k-event', head('k-event', 'swords', 'Inwazja', 'Faza 2/6', false, true), 'folded'),
    moonF: panel('k-moon', head('k-moon', 'moon', 'Krwawy Księżyc', 'za 9:41', false, true), 'folded'),
    tournF: panel('k-tourn', head('k-tourn', 'cup', 'Turniej', 'do 18:50', false, true), 'folded'),
    // Cele: spokój, 2 questy (od najwyższego poziomu), śledzony rozwinięty
    quests2: panel('k-quest', head('k-quest', 'scroll', 'Cele', '', true) +
      '<div class="kb">' +
      '<div class="ln track"><svg class="arrow"><use href="#i-arrow"/></svg><span class="n">Szron w środku lata</span><span class="lvb">Lv 38</span></div>' +
      '<div class="ln ob"><span class="n">Porozmawiaj z Mirą</span><span class="c">0/1</span></div>' +
      '<div class="ln pl"><span class="n">Wilcze stado</span><span class="c">7/12</span></div>' +
      '</div>'),
    // Cele w pełnej kolumnie: quest + zlecenie łowieckie
    questsFull: panel('k-quest', head('k-quest', 'scroll', 'Cele', '', true) +
      '<div class="kb">' +
      '<div class="ln track"><svg class="arrow"><use href="#i-arrow"/></svg><span class="n">Szron w środku lata</span><span class="lvb">Lv 38</span></div>' +
      '<div class="ln ob"><span class="n">Wilki Szronu</span><span class="c">7/12</span></div>' +
      '<div class="ln pl"><span class="n">Wilcze stado</span><span class="c">3/8</span></div>' +
      '<div class="ln cap"><span>Zlecenia 1</span></div>' +
      '<div class="ln pl"><span class="n">Jarl Mrozu</span><span class="c">0/1</span></div>' +
      '</div>'),
    questsF: panel('k-quest', head('k-quest', 'scroll', 'Cele', 'Szron… 7/12', false), 'folded'),
    // Minutniki
    timers: panel('k-time', head('k-time', 'glass', 'Minutniki', '', true) +
      '<div class="kb">' +
      '<div class="ln">'+ring(66)+'<span class="n">Zlecenia dnia 2/3</span><span class="c">0:52</span></div>' +
      '<div class="ln">'+ring(100,true)+'<span class="n">Jarl Mrozu</span><span class="c ok">już</span></div>' +
      '</div>'),
    timersF: panel('k-time', head('k-time', 'glass', 'Minutniki', '2/3 · 0:52', false), 'folded'),
  };
  document.querySelectorAll('[data-p]').forEach(function (el) {
    el.innerHTML = el.getAttribute('data-p').split(' ').map(function (k) { return P[k] || ''; }).join('') + el.innerHTML;
  });
  // przygaszona reszta HUD PC: ramka postaci z hud.postac, menu z ikon SVG, pasek umiejętności z rycin
  var g = document.querySelector('[data-ghost="pc"]');
  if (g) {
    var M = ['inventory', 'skills', 'character', 'quests', 'map', 'menu'];
    g.innerHTML = '<div class="pf" style="left:22px;top:22px" data-hp="72" data-hpt="1 840/2 560" data-mp="55" data-mpt="410/740" data-en="80" data-ent="80/100" data-auto="off"></div>' +
      '<div class="abs gmenu">' + M.map(function (m) { return '<span class="ibtn"><img src="../ikony/svg/A/' + m + '.svg"></span>'; }).join('') + '</div>' +
      '<div class="abs minimap" style="right:22px;top:58px;width:170px;height:170px"></div>' +
      '<div class="abs" style="left:50%;transform:translateX(-50%);bottom:14px;display:flex;flex-direction:column;align-items:center;gap:5px"><div class="hud gskills">' +
      ['sword', 'swirl', 'shield', 'burst', 'flame'].map(function (k, i) { return '<span class="slot"><span class="key">' + (i + 1) + '</span>' + ic(k) + '</span>'; }).join('') +
      '<span class="slot empty"><span class="key">6</span></span></div><div class="bar exp thin" style="width:560px"><i style="width:63%"></i></div></div>';
  }
  window.KOL = { ic: ic, RV: RV };
})();
