// Self-check of a mock-up, written to <html data-check>: touch targets (44 real px), cut-off text, targets on top of
// each other or outside the window, controls over the figure's body.
addEventListener('load', function () { document.fonts.ready.then(function () {
  var tel = document.body.classList.contains('tel'), min = tel ? 52 : 44, bad = [];
  function r(e) { return e.getBoundingClientRect(); }
  function say(e) { return (e.className + ' "' + e.textContent.trim().slice(0, 24) + '"'); }
  var win = r(document.querySelector('.ow')), hits = [].slice.call(document.querySelectorAll('[data-hit]'));
  function clip(e) { for (var p = e.parentElement; p; p = p.parentElement) if (/shelf|strip/.test(p.className)) return p; }
  hits.forEach(function (e, n) { var a = r(e); if (!a.width) return;
    if (a.width < min - .5 || a.height < min - .5) bad.push('small ' + say(e) + ' ' + Math.round(a.width) + 'x' + Math.round(a.height));
    if (!clip(e) && (a.left < win.left - 1 || a.right > win.right + 1 || a.bottom > win.bottom + 1)) bad.push('outside ' + say(e));
    hits.slice(n + 1).forEach(function (f) { var b = r(f); if (!b.width || e.contains(f) || f.contains(e) || clip(e) !== clip(f) && (clip(e) || clip(f)) && false) return;
      var ca = clip(e), cb = clip(f), ay = ca ? Math.min(a.bottom, r(ca).bottom) : a.bottom, by = cb ? Math.min(b.bottom, r(cb).bottom) : b.bottom;
      var w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(ay, by) - Math.max(a.top, b.top);
      if (w > 1 && h > 1) bad.push('overlap ' + say(e) + ' / ' + say(f)); }); });
  document.querySelectorAll('[data-fit],.pill,.seg i,.btn,.cap,.picker span,.plq').forEach(function (e) { var a = r(e); if (!a.width) return;
    if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') bad.push('cut ' + say(e));
    var p = e.closest('.det>div:first-child, .tile, .rt, .left, .right, .side, .B .det'); if (p) { var b = r(p); if (a.right > b.right + 1 || a.left < b.left - 1) bad.push('wide ' + say(e)); } });
  document.querySelectorAll('.det').forEach(function (e) { if (e.scrollHeight > e.clientHeight + 1) bad.push('det high ' + e.scrollHeight + '>' + e.clientHeight); });
  document.querySelectorAll('.tile .nm').forEach(function (e) { if (r(e).height > 22 + 7 + 37) bad.push('3 lines ' + say(e)); });
  if (tel) { document.querySelectorAll('.B .det').forEach(function (d) { document.querySelectorAll('.B .pill, .B .seg i, .B .turn, .B .picker').forEach(function (e) { var a = r(e), b = r(d); if (a.right > b.left && a.top < b.bottom && a.left < b.right) bad.push('under det ' + say(e)); }); }); }
  document.documentElement.dataset.check = bad.length ? bad.join(' | ') : 'ok';
}); });
