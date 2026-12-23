// Self-check, written to <html data-check>: touch targets, cut text, content past its board, targets on each other.
addEventListener('load', function () { document.fonts.ready.then(function () {
  var tel = document.body.classList.contains('tel'), bad = [];
  function r(e) { return e.getBoundingClientRect(); } function say(e) { return e.className + ' "' + e.textContent.trim().slice(0, 20) + '"'; }
  var hits = [].slice.call(document.querySelectorAll('[data-hit]'));
  hits.forEach(function (e, n) { var a = r(e), min = tel ? 52 : +e.dataset.hit || 44;
    if (!/kaf/.test(e.className) && !/inf/.test(e.className) && (a.width < min - .5 || a.height < min - .5)) bad.push('small ' + say(e) + ' ' + Math.round(a.width) + 'x' + Math.round(a.height));
    var b = e.closest('.ow-board') || e.closest('.ow'), c = r(b); if (!e.closest('.polka') && (a.right > c.right - 2 || a.bottom > c.bottom - 2 || a.left < c.left)) bad.push('outside ' + say(e));
    if (e.closest('.polka')) return;
    hits.slice(n + 1).forEach(function (f) { if (f.closest('.polka')) return; var b = r(f); if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) bad.push('overlap ' + say(e) + ' / ' + say(f)); }); });
  document.querySelectorAll('[data-fit],.btn,.pole').forEach(function (e) { if (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline') bad.push('cut ' + say(e)); });
  document.querySelectorAll('.prawa .ow-board').forEach(function (b) { bad.unshift('free ' + Math.round(r(b).bottom - 14 - r(b.lastElementChild).bottom)); });
  document.documentElement.dataset.check = bad.join(' | ') || 'ok';
}); });
