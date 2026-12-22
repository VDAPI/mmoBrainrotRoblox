// Self-check of a mock-up, written to <html data-check>: touch targets (44 real px), text cut off or wider than its
// place, targets on top of each other or outside the window, a control on the figure, the tile's rules (picture at
// least 70% and clear but for one sign up to 28 px, a name in one line of 15 px or more), the phone's second row (at
// least half of its pictures), an animal's feet on the plinth. <html data-num> carries the measured numbers.
addEventListener('load', function () { document.fonts.ready.then(function () { return new Promise(function (r) { setTimeout(r, 60); }); }).then(function () {
  var cl = document.body.classList, touch = cl.contains('tel') || cl.contains('tbl'), min = touch ? 52 : 44, bad = [], num = {};
  function r(e) { return e.getBoundingClientRect(); }
  function all(s) { return [].slice.call(document.querySelectorAll(s)); }
  function say(e) { return (e.className + ' "' + e.textContent.trim().slice(0, 24) + '"'); }
  var ow = document.querySelector('.ow'), z = ow.getBoundingClientRect().width / ow.offsetWidth; // the window's own scale
  var win = r(document.querySelector('.ow')), shelf = r(document.querySelector('.shelf')), hits = all('[data-hit]');
  function seen(e) { var a = r(e), c = e.closest('.shelf') ? shelf : win; return { left: a.left, right: a.right, top: a.top, bottom: Math.min(a.bottom, e.closest('.shelf') ? c.bottom : 1e9), width: a.width, height: a.height }; }
  function over(a, b) { return Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1; }
  hits.forEach(function (e, n) { var a = seen(e);
    if (a.width < min - .5 || a.height < min - .5) bad.push('small ' + say(e) + ' ' + Math.round(a.width) + 'x' + Math.round(a.height));
    if (a.left < win.left - 1 || a.right > win.right + 1 || a.bottom > win.bottom + 1) bad.push('outside ' + say(e));
    hits.slice(n + 1).forEach(function (f) { if (!e.contains(f) && !f.contains(e) && over(a, seen(f))) bad.push('overlap ' + say(e) + ' / ' + say(f)); }); });
  all('[data-fit],.pill,.seg i,.btn,.cap,.picker .mt,.plq').forEach(function (e) { var a = r(e);
    if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') bad.push('cut ' + say(e));
    var p = e.closest('.det>div:first-child, .bar, .ow-tab, .left, .right'); if (p && (a.right > r(p).right + 1 || a.left < r(p).left - 1)) bad.push('wide ' + say(e)); });
  all('.det').forEach(function (e) { if (e.scrollHeight > e.clientHeight + 1) bad.push('det high ' + e.scrollHeight + '>' + e.clientHeight); });
  // the parts of a row must not touch: the wallet, the title and the ×; the kinds and the filter
  [['.wallet', '.plq'], ['.plq', '.ow-x'], ['.pills', '.seg'], ['.pills', '.picker'], ['.det>div', '.act'], ['.over', '.wallet']].forEach(function (p) { var a = document.querySelector(p[0]), b = document.querySelector(p[1]); if (a && b && over(r(a), r(b))) bad.push('overlap ' + p); });
  // the figure's body: the feet are +-0.62 stud wide, the shoulders +-1.35, in a frame of 6.6 studs
  var fig = document.querySelector('.fig'); if (fig) { var f = r(fig), u = f.height / 6.6, cx = (f.left + f.right) / 2; num.figure = Math.round(u * 5.36 / z);
    all('.left [data-hit]').forEach(function (e) { var a = r(e); if (over(a, { left: cx - .62 * u, right: cx + .62 * u, top: f.top + 5 * u, bottom: f.top + 6.27 * u }) || over(a, { left: cx - 1.35 * u, right: cx + 1.35 * u, top: f.top + u, bottom: f.top + 4.6 * u })) bad.push('on the figure ' + say(e)); }); }
  var font = 99, share = 1; all('.tile').forEach(function (t) { var p = r(t.querySelector('.pic')), n = t.querySelector('.nm'); share = Math.min(share, p.height / r(t).height); font = Math.min(font, parseFloat(getComputedStyle(n).fontSize));
    if (r(n).height / z > 23) bad.push('2 lines ' + say(n)); var g = t.querySelector('.sg'); if (g && r(g).width / z > 28) bad.push('sign ' + r(g).width); });
  if (share < .7) bad.push('picture ' + share); if (font < 15) bad.push('font ' + font);
  num.picture = Math.round(share * 100) + '%'; num.font = font;
  var t5 = all('.grid:not(.sets5) .tile')[4]; if (t5) { var p5 = r(t5.querySelector('.pic')), v = Math.max(0, Math.min(1, (shelf.bottom - p5.top) / p5.height)); num.row2 = Math.round(v * 100) + '%'; if (v < .5) bad.push('second row ' + num.row2); }
  all('.thing').forEach(function (e) { var a = r(e), d = r(document.querySelector('.dais')), worst = 0; // 1 = the plinth's edge
    FEET[e.dataset.thing].feet.forEach(function (p) { var x = (a.left + p[0] * a.width - (d.left + d.right) / 2) / (d.width / 2), y = (a.top + p[1] * a.height - (d.top + d.bottom) / 2) / (d.height / 2); worst = Math.max(worst, Math.sqrt(x * x + y * y)); });
    num.feet = worst.toFixed(2); if (worst > .95) bad.push('feet off the plinth ' + num.feet); if (a.top < win.top) bad.push('animal over the window');
    all('.left [data-hit]').forEach(function (h) { if (over(r(h), { left: a.left + a.width * .1, right: a.left + a.width * .9, top: a.top, bottom: a.top + a.height * .8 })) bad.push('on the animal ' + say(h)); }); });
  var scr = r(document.querySelector('.screen')); num.window = Math.round(win.width / scr.width * 100) + 'x' + Math.round(win.height / scr.height * 100) + '%';
  var c = document.querySelector('.ctl'), kids = [].slice.call(c.children); if (kids.length && r(kids[kids.length - 1]).right > r(c).right + 1) bad.push('row of kinds too wide'); if (kids.length) num.kinds = Math.round(r(kids[0]).width / z) + '/' + Math.round(r(c).width / z);
  var l = r(document.querySelector('.left')), b = r(document.querySelector('.stage')); num.preview = Math.round(l.width / z) + 'x' + Math.round(b.height / z);
  all('img').forEach(function (e) { if (!e.naturalWidth) bad.push('no picture ' + e.getAttribute('src')); });
  document.documentElement.dataset.check = bad.length ? bad.join(' | ') : 'ok'; document.documentElement.dataset.num = JSON.stringify(num).replace(/"/g, '');
}); });
