// Player frame, version A "no panel". One SVG, 280 x 104 at 1:1. frame(opts) -> svg string; fit() lays out nick + VIP.
let N = 0;
const S = "../_wspolne/";
const INK = "#070B15"; // the dark contour that holds every element on a bright sky
const RES = {
  mana: ["#8CC4FF", "#3F83E6", "#1D4796"],
  energy: ["#FFE79A", "#E3AC34", "#8F5F12"],
};
const fmt = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, "\u2005");
const PET = { dragon: ["pet_dragon_b.png", 167.5, 63, 36], fox: ["pet_fox_b.png", 167.5, 62, 37], duskwolf: ["pet_s2_duskwolf.png", 165, 62, 38] };

function bar(x0, y, w, h, cut, fillTo, cols, id, extra = "") {
  // cut = depth of the pointed end; 0 = straight end (the brass cap covers it)
  const shape = cut ? `M${x0} ${y}H${x0 + w - cut}L${x0 + w} ${y + h / 2}L${x0 + w - cut} ${y + h}H${x0}Z` : `M${x0} ${y}H${x0 + w}V${y + h}H${x0}Z`;
  return `<defs><clipPath id="${id}"><path d="${shape}"/></clipPath>
    <linearGradient id="${id}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${cols[0]}"/><stop offset=".34" stop-color="${cols[1]}"/><stop offset=".62" stop-color="${cols[1]}"/><stop offset="1" stop-color="${cols[2]}"/></linearGradient>
    <linearGradient id="${id}s" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#05070E" stop-opacity=".55"/><stop offset=".45" stop-color="#05070E" stop-opacity="0"/><stop offset="1" stop-color="#FFC9A0" stop-opacity=".2"/></linearGradient></defs>
  <path d="${shape}" fill="${INK}" stroke="${INK}" stroke-width="3.6" stroke-linejoin="round" opacity=".88"/>
  <g clip-path="url(#${id})">
    <rect x="${x0}" y="${y}" width="${w}" height="${h}" fill="#1A2134"/>
    <rect x="${x0}" y="${y}" width="${w}" height="${h * 0.3}" fill="#000" opacity=".35"/>
    <rect x="${x0}" y="${y}" width="${fillTo}" height="${h}" fill="url(#${id}g)"/>
    <rect x="${x0}" y="${y}" width="${fillTo}" height="${h}" fill="url(#${id}s)"/>
    ${fillTo < w - 1 ? `<rect x="${x0 + fillTo - 1.6}" y="${y}" width="1.6" height="${h}" fill="#fff" opacity=".8"/>` : ""}
    ${extra}
    <rect x="${x0}" y="${y + 1}" width="${w}" height="${h * 0.3}" fill="#fff" opacity=".1"/>
    <rect x="${x0}" y="${y}" width="${w}" height="1" fill="#fff" opacity=".38"/>
  </g>`;
}
// Brass end cap of the life bar: 9 x 26, collar with flared feet and a pointed boss.
function cap(id, x, y, low) {
  const half = `M0 13V0H4.2C4 4 4.600 6.200 6.400 8.200C8 10 9 11.300 9.200 13Z`;
  const whole = `M0 0H4.200C4 4 4.600 6.200 6.400 8.200C8 10 9 11.300 9.200 13C9 14.700 8 16 6.400 17.800C4.600 19.800 4 22 4.200 26H0Z`;
  return `<g transform="translate(${x} ${y})"><path d="${whole}" fill="${INK}" stroke="${INK}" stroke-width="3.400" stroke-linejoin="round" opacity=".92"/>
    <path d="${whole}" fill="url(#${id}m)"/><path d="${half}" fill="#FFF3CF" opacity=".28"/><path d="M0 26V13H9.200C9 14.700 8 16 6.400 17.800C4.600 19.800 4 22 4.200 26Z" fill="#4A2E12" opacity=".3"/>
    <path d="M.7 .7V25.300" stroke="#FFF1C8" stroke-width="1" opacity=".85"/>
    <path d="M4.700 9.800L7 13L4.700 16.200L2.400 13Z" fill="${low ? "#FF5A48" : "#7E1219"}" stroke="#4A2E12" stroke-width=".7"/></g>`;
}
// Pet progress ring: a 3 px gauge with a gap where the level badge sits, so no part of the fill is ever hidden.
function ring(cx, cy, rad, v) {
  const A0 = 152, SPAN = 296, pt = (d) => { const t = (d - 90) * Math.PI / 180; return `${(cx + rad * Math.cos(t)).toFixed(2)} ${(cy + rad * Math.sin(t)).toFixed(2)}`; };
  const arc = (d) => `M${pt(A0)}A${rad} ${rad} 0 ${d > 180 ? 1 : 0} 1 ${pt(A0 + d)}`;
  return `<path d="${arc(SPAN)}" fill="none" stroke="#3A4562" stroke-width="3"/>
    <path d="${arc(SPAN * v)}" fill="none" stroke="#B68AFF" stroke-width="3"/>${v < 1 ? `<path d="${arc(SPAN * v)}" fill="none" stroke="#fff" stroke-width="3" pathLength="100" stroke-dasharray="0 ${100 - 2.2 / v} 100"/>` : ""}`;
}
function disc(id, cx, cy, rim) {
  return `<circle cx="${cx}" cy="${cy}" r="18" fill="${INK}" opacity=".88"/>
  <circle cx="${cx}" cy="${cy}" r="16.4" fill="url(#${id}d)" stroke="${rim}" stroke-width="1.2"/>`;
}
function frame(o) {
  const id = "f" + ++N, low = o.hp / o.max < 0.3, X = 60, W = 210;
  const seen = 88, vis = X + W - seen; // the first 26 px of a bar hide under the portrait
  const hpTo = seen - X + vis * (o.hp / o.max), full = o.hp >= o.max;
  const shW = o.shield ? vis * (o.shield / o.max) : 0;
  const shX = Math.min(X + hpTo, X + W - shW);
  const shield = o.shield ? `<rect x="${shX}" y="21" width="${shW}" height="22" fill="url(#${id}sh)"/><rect x="${shX}" y="21" width="1.4" height="22" fill="#fff" opacity=".95"/>` : "";
  const rim = low ? "#FF5A48" : `url(#${id}m)`, thin = "#C9A46A";
  const rw = 179, rTo = seen - X + (X + rw - seen) * (o.res / o.resMax);
  const hpc = low ? ["#FF7A62", "#E82A1E", "#8E100D"] : ["#F2604C", "#C9241F", "#6E0D14"];
  return `<svg class="ramka" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 280 104" width="280" height="104">
  <defs>
    <linearGradient id="${id}m" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FBE6B4"/><stop offset=".5" stop-color="#C2985A"/><stop offset="1" stop-color="#8A6536"/></linearGradient>
    <radialGradient id="${id}d" cx=".5" cy=".28" r=".8"><stop offset="0" stop-color="#34425F"/><stop offset="1" stop-color="#121A2C"/></radialGradient>
    <linearGradient id="${id}sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".45" stop-color="#C6DDF2"/><stop offset="1" stop-color="#7F9FC2"/></linearGradient>
    <radialGradient id="${id}v" cx=".5" cy=".45" r=".55"><stop offset=".55" stop-color="${low ? "#FF2A1A" : "#05070E"}" stop-opacity="0"/><stop offset="1" stop-color="${low ? "#E0180C" : "#05070E"}" stop-opacity="${low ? 0.6 : 0.45}"/></radialGradient>
    <radialGradient id="${id}h"><stop offset=".78" stop-color="#FF3422" stop-opacity=".75"/><stop offset="1" stop-color="#FF3422" stop-opacity="0"/></radialGradient>
    <clipPath id="${id}p"><circle cx="46" cy="46" r="39.4"/></clipPath>
    <clipPath id="${id}e"><circle cx="186" cy="83" r="15"/></clipPath>
  </defs>
  ${low ? `<path d="M80 18.6H270V45.4H80Z" fill="none" stroke="#FF4632" stroke-width="3" stroke-linejoin="round" opacity=".85"/>` : ""}
  ${bar(X, 21, W, 22, 0, full ? W : hpTo, hpc, id + "a", shield)}
  ${cap(id, 269.6, 19, low)}
  ${bar(X, 46.6, rw, 14, 4.5, o.res >= o.resMax ? rw : rTo, RES[o.kind], id + "b")}
  <text class="num hp" x="179" y="37.2" text-anchor="middle"${low ? ' fill="#FFE1DA"' : ""}>${fmt(o.hp)}<tspan class="of"> / ${fmt(o.max)}</tspan></text>
  <text class="num res" x="162" y="57.9" text-anchor="middle">${fmt(o.res)}<tspan class="of"> / ${fmt(o.resMax)}</tspan></text>
  ${low ? `<circle cx="46" cy="46" r="46" fill="url(#${id}h)"/>` : ""}
  <circle cx="46" cy="46" r="44" fill="${INK}" opacity="${low ? 1 : 0.9}"/>
  <image href="zrodla/portret_ostry.png" x="6" y="6" width="80" height="80" clip-path="url(#${id}p)"/>
  <circle cx="46" cy="46" r="39.4" fill="url(#${id}v)"/>
  <circle cx="46" cy="46" r="41.2" fill="none" stroke="${rim}" stroke-width="2"/>
  <rect x="17" y="77" width="58" height="22" rx="11" fill="${INK}" opacity=".94"/>
  <rect x="18.6" y="78.6" width="54.8" height="18.8" rx="9.4" fill="url(#${id}d)" stroke="${thin}" stroke-width="1.2"/>
  <image href="${S}klasa_${o.cls}.png" x="16" y="76" width="24" height="24"/>
  <text class="num lvl" x="55.5" y="92.8" text-anchor="middle">${o.lvl}</text>
  <text class="nick" x="91" y="15">${o.nick}</text>
  ${o.vip ? `<g class="vip"><rect width="30" height="16" rx="4" fill="${INK}" opacity=".94"/><rect x="1.2" y="1.2" width="27.6" height="13.6" rx="3" fill="url(#${id}d)" stroke="${thin}" stroke-width="1"/><text class="viptxt" x="15" y="12.3" text-anchor="middle">VIP</text></g>` : ""}
  <g transform="translate(0 3)">
  ${disc(id, 101, 81, o.pvp ? "#FF6A58" : thin)}
  <path d="M101 70.5c2.9 2 5.900 2.700 8.800 2.800v7.200c0 5.300-3.600 8.900-8.800 11.300c-5.200-2.400-8.800-6-8.800-11.300v-7.200c2.900-.1 5.900-.8 8.800-2.800z" fill="${o.pvp ? "#C8322A" : "#4A7DB8"}" stroke="#F4EAD2" stroke-width="1.5" stroke-linejoin="round"/>
  ${o.pvp
    ? `<path d="M97 77L105 86M105 77L97 86" stroke="#F4EAD2" stroke-width="1.9" stroke-linecap="round"/>`
    : `<path d="M96.900 81L100 84.200L105.300 77.900" fill="none" stroke="#F4EAD2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`}
  ${disc(id, 143, 81, o.auto ? "#FFC35E" : thin)}
  <g fill="none" stroke="${o.auto ? "#FFD27A" : "#F4EAD2"}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M136.300 77.600A7 7 0 0 1 149 75.200M149.700 80.400A7 7 0 0 1 137 82.800"/><path d="M149.700 71.300V75.700H145.300M136.300 86.700V82.300H140.700"/></g>
  ${[0, 1, 2].map((k) => `<circle cx="${137.5 + k * 5.500}" cy="${k === 1 ? 91.600 : 90.600}" r="1.700" fill="${o.auto && o.auto[k] ? "#FFC35E" : "#66738F"}"/>`).join("")}
  </g>
  ${o.pet ? `<g transform="translate(0 1)"><circle cx="186" cy="83" r="20" fill="${INK}" opacity=".9"/><circle cx="186" cy="83" r="15.400" fill="url(#${id}d)"/>
  <g clip-path="url(#${id}e)"><image href="${S}${PET[o.pet][0]}" x="${PET[o.pet][1] + 1}" y="${PET[o.pet][2] + 2}" width="${PET[o.pet][3]}" height="${PET[o.pet][3]}"/></g>
  <circle cx="186" cy="83" r="15.200" fill="none" stroke="${thin}" stroke-width=".9"/>
  ${ring(186, 83, 17.4, o.petExp)}
  <circle cx="201.500" cy="92" r="9.200" fill="${INK}"/><circle cx="201.500" cy="92" r="7.400" fill="url(#${id}d)" stroke="${thin}" stroke-width="1.200"/>
  <text class="num pet" x="201.500" y="${o.petLvl > 9 ? 95.9 : 96.3}" text-anchor="middle"${o.petLvl > 9 ? ' style="font-size:11px;letter-spacing:-.4px"' : ""}>${o.petLvl}</text></g>` : ""}
  </svg>`;
}
function fit() {
  for (const s of document.querySelectorAll("svg.ramka")) {
    const n = s.querySelector(".nick"), v = s.querySelector(".vip"), room = 278 - 91 - (v ? 36 : 0);
    let f = 15.5;
    n.style.fontSize = f + "px";
    while (n.getComputedTextLength() > room && f > 12) n.style.fontSize = (f -= 0.5) + "px";
    if (v) v.setAttribute("transform", `translate(${91 + n.getComputedTextLength() + 6} 1.5)`);
  }
}
