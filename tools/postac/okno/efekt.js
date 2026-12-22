// The ember aura of the Effects preview as SVG: aura(front) returns one layer (behind or in front of the figure).
function aura(front) {
  var s = front ? 7 : 3, r = function () { s = (s * 16807 + 11) % 2147483647; return (s % 10000) / 10000; };
  for (var w = 0; w < 9; w++) r();
  var o = '', N = front ? 13 : 17;
  if (!front) o += '<ellipse cx="200" cy="548" rx="150" ry="34" fill="#FF6A2A" opacity=".55" filter="url(#bl)"/><ellipse cx="200" cy="330" rx="120" ry="230" fill="#FF7A32" opacity=".22" filter="url(#bl2)"/>';
  for (var k = 0; k < N; k++) {
    var a = Math.PI * (k + .5) / N, x = 200 - 128 * Math.cos(a), y = 546 + (front ? 24 : -20) * Math.sin(a), h = (front ? 46 : 120) * (.55 + .8 * r()), b = 9 + 9 * r(), t = 16 * (r() - .5);
    o += '<path d="M' + (x - b) + ' ' + y + 'C' + (x - b) + ' ' + (y - h * .45) + ' ' + (x + t - 3) + ' ' + (y - h * .5) + ' ' + (x + t) + ' ' + (y - h) + 'C' + (x + t + 5) + ' ' + (y - h * .55) + ' ' + (x + b) + ' ' + (y - h * .4) + ' ' + (x + b) + ' ' + y + 'Q' + x + ' ' + (y + b * .8) + ' ' + (x - b) + ' ' + y + 'Z" fill="url(#fl)" filter="url(#sf)" opacity="' + (.65 + .3 * r()) + '"/>';
  }
  for (k = 0; k < (front ? 34 : 46); k++) {
    var q = r(), u = 200 + (r() - .5) * (front ? 290 : 330), v = 540 - 470 * q * q * 1.02 - 10, z = (1.2 + 2.6 * r()) * (1 - q * .45);
    if (front && Math.abs(u - 200) < 78) u += u < 200 ? -78 : 78;
    o += '<g transform="translate(' + u + ' ' + v + ')"><circle r="' + z * 3.2 + '" fill="#FF6A2A" opacity=".28"/><ellipse rx="' + z * .8 + '" ry="' + z * 1.5 + '" fill="' + (r() > .4 ? '#FFC35C' : '#FFF0C0') + '"/></g>';
  }
  return '<svg class="aura" viewBox="0 0 400 600"><defs><linearGradient id="fl" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#FFF0B8"/><stop offset=".28" stop-color="#FFC35C"/><stop offset=".62" stop-color="#FF6A2A"/><stop offset="1" stop-color="#C22A10" stop-opacity="0"/></linearGradient><filter id="sf"><feGaussianBlur stdDeviation="1.6"/></filter><filter id="bl" x="-50%" y="-100%" width="200%" height="300%"><feGaussianBlur stdDeviation="16"/></filter><filter id="bl2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="34"/></filter></defs>' + o + '</svg>';
}
