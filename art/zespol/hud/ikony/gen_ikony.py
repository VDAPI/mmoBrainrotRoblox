#!/usr/bin/env python3
"""Rodzina ikon HUD i menu Vaelthorn (hud.ikony, R01). Jedno źródło kształtów, trzy wyjścia:
svg/A (grawerowany metal: jasny symbol, gruby kontur, bursztyn), svg/B (ilustrowany: kolor + cieniowanie),
svg/sylwetka (biała, do atlasu tint=true jak dziś ui_hud_01). Siatka 64x64, symbol w polu 6..58, światło z góry-lewej.
Uruchom: python3 gen_ikony.py  (pisze svg/ i ikony.js dla makiet)."""
import math, os, json
HERE = os.path.dirname(os.path.abspath(__file__))

def f(v): return ('%.2f' % v).rstrip('0').rstrip('.')
def rr(x, y, w, h, r): return ('rect', dict(x=x, y=y, width=w, height=h, rx=r))
def ci(cx, cy, r): return ('circle', dict(cx=cx, cy=cy, r=r))
def pa(d, **kw): return ('path', dict(d=d, **kw))
def poly(pts): return ('path', dict(d='M' + ' L'.join(f(x) + ' ' + f(y) for x, y in pts) + ' Z'))
def E(role, shape, sw=None, tf=None):
    tag, a = shape; a = dict(a)
    if tf: a['transform'] = tf
    return dict(role=role, tag=tag, a=a, sw=sw)

def star(cx, cy, R, r, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        ang = math.radians(rot + i * 180 / n); rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    return poly(pts)

def sword(tf, blade='m', hilt='a', long=False):
    L = 30 if long else 26
    return [E(blade, pa(f'M0 {-L} L5.6 {-L+8} L5.6 8 L-5.6 8 L-5.6 {-L+8} Z'), tf=tf),
            E('k', pa(f'M0 {-L+9} L0 4'), sw=1.8, tf=tf),
            E(hilt, rr(-12.5, 7, 25, 6.5, 3), tf=tf),
            E('s', rr(-3.2, 13, 6.4, 9, 1.5), tf=tf),
            E(hilt, ci(0, 25.5, 4.6), tf=tf)]

def bust(cx, top, hr, bw, bottom, role):
    hy = top + hr
    return [E(role, pa(f'M{cx-bw} {bottom} Q{cx-bw} {hy+hr+2} {cx} {hy+hr+2} Q{cx+bw} {hy+hr+2} {cx+bw} {bottom} Z')),
            E(role, ci(cx, hy, hr))]

def gear():
    pts = []; n = 8
    for i in range(n * 4):
        ang = math.radians(i * 360 / (n * 4) - 90 + 360 / (n * 8) * 0.5)
        rad = 25 if (i % 4) in (1, 2) else 18.5
        pts.append((32 + rad * math.cos(ang), 32 + rad * math.sin(ang)))
    return poly(pts)

def arcarrow(a0, a1, r=19, cx=32, cy=32):
    p = lambda a: (cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
    (x0, y0), (x1, y1) = p(a0), p(a1)
    arc = pa(f'M{f(x0)} {f(y0)} A{r} {r} 0 0 1 {f(x1)} {f(y1)}')
    t = math.radians(a1 + 90); n = math.radians(a1)
    tip = (x1 + 9 * math.cos(t), y1 + 9 * math.sin(t))
    b1 = (x1 + 8 * math.cos(n) - 1 * math.cos(t), y1 + 8 * math.sin(n) - 1 * math.sin(t))
    b2 = (x1 - 8 * math.cos(n) - 1 * math.cos(t), y1 - 8 * math.sin(n) - 1 * math.sin(t))
    return [E('m', arc, sw=7), E('m', poly([b1, tip, b2]))]

def horn():
    # tapered curve (8,50)->(40,19) via (10,22), width 5 -> 17
    P0, P1, P2 = (8, 54), (9, 26), (40, 21)
    L, R = [], []
    N = 16
    for i in range(N + 1):
        t = i / N
        x = (1-t)**2*P0[0] + 2*(1-t)*t*P1[0] + t*t*P2[0]; y = (1-t)**2*P0[1] + 2*(1-t)*t*P1[1] + t*t*P2[1]
        dx = 2*(1-t)*(P1[0]-P0[0]) + 2*t*(P2[0]-P1[0]); dy = 2*(1-t)*(P1[1]-P0[1]) + 2*t*(P2[1]-P1[1])
        d = math.hypot(dx, dy); nx, ny = -dy/d, dx/d; w = (2.8 + 7.5 * t**1.8)
        L.append((x + nx*w, y + ny*w)); R.append((x - nx*w, y - ny*w))
    return poly(L + R[::-1])

I = {}
GRP = 'okno'
def icon(id, nazwa, els, b=None, a=None, grp=None):
    I[id] = dict(id=id, nazwa=nazwa, els=els, b=b or {}, a=a or {}, grp=grp or GRP)

# --- menu i okna ---
icon('inventory', 'Plecak', [
    E('m', pa('M25 19 Q25 9 32 9 Q39 9 39 19'), sw=4.5),
    E('m', rr(13, 17, 38, 40, 9)),
    E('s', rr(19, 39, 26, 14, 4)),
    E('m', pa('M14 32 Q14 20 32 20 Q50 20 50 32 L50 35 L14 35 Z')),
    E('a', rr(28.5, 30, 7, 9, 2)),
    E('k', rr(30.6, 33, 2.8, 3.2, 1)),
    E('k', pa('M24 44 L40 44'), sw=1.6),
], b=dict(m='#9a6236', s='#6e4122'))
icon('skills', 'Umiejętności', [
    E('s', pa('M5 29 L5 55 Q19 51 32 56 Q45 51 59 55 L59 29 Q45 26 32 31 Q19 26 5 29 Z')),
    E('m', pa('M8 27 Q20 23 31 28 L31 52 Q20 47 8 51 Z')),
    E('m', pa('M56 27 Q44 23 33 28 L33 52 Q44 47 56 51 Z')),
    E('k', pa('M13 34 Q19 32 26 35 M13 40 Q19 38 26 41 M38 35 Q45 32 51 34 M38 41 Q45 38 51 40'), sw=1.5),
    E('a', pa('M32 2 L35.5 12 L46 15.5 L35.5 19 L32 29 L28.5 19 L18 15.5 L28.5 12 Z')),
], b=dict(m='#efe2c2', s='#5b3f9e'))
icon('quests', 'Questy', [
    E('m', rr(16, 13, 32, 38, 2)),
    E('s', rr(11, 7, 42, 10, 5)),
    E('s', rr(11, 47, 42, 10, 5)),
    E('a', rr(28.5, 21, 7, 16, 3.5)),
    E('a', ci(32, 42, 3.8)),
], b=dict(m='#ecdcb4', s='#8a5a2e'))
icon('map', 'Mapa', [
    E('m', pa('M6 16 L21 11 L43 17 L58 12 L58 48 L43 53 L21 47 L6 52 Z')),
    E('s', pa('M21 11 L43 17 L43 53 L21 47 Z')),
    E('k', pa('M12 42 Q18 34 25 36 Q32 38 34 30 Q36 24 44 26'), sw=1.8),
    E('a', pa('M45 21 L55 31 M55 21 L45 31'), sw=4.2),
], b=dict(m='#e6d3a3', s='#c8b07c'))
icon('character', 'Postać', [
    E('m', pa('M14 36 Q14 11 32 9 Q50 11 50 36 L50 49 Q41 57 32 57 Q23 57 14 49 Z')),
    E('a', pa('M29 8 L35 8 L34.2 30 L29.8 30 Z')),
    E('k', rr(18, 31, 28, 5, 2)),
    E('k', pa('M26 42 L26 50 M32 42 L32 51 M38 42 L38 50'), sw=2),
], b=dict(m='#9aa6b8'))
icon('guild', 'Gildia', [
    E('s', pa('M17 9 L17 58'), sw=4.5),
    E('a', ci(17, 7, 4)),
    E('m', pa('M20 12 L52 12 L52 46 L36 39 L20 46 Z')),
    E('a', pa('M36 17 L44 25 L36 34 L28 25 Z')),
], b=dict(m='#2f5aa8', s='#6b4a2a'))
icon('party', 'Grupa', bust(15, 14, 7, 11, 50, 's') + bust(49, 14, 7, 11, 50, 's') + bust(32, 11, 9.5, 15, 57, 'm') + [
    E('a', pa('M32 42 L37 47 L32 53 L27 47 Z'))], b=dict(m='#c9d1de', s='#7d8799'))
icon('friends', 'Przyjaciele', bust(21, 19, 8, 13, 56, 's') + bust(43, 19, 8, 13, 56, 'm') + [
    E('a', pa('M32 17 C22 9 24 1 32 6 C40 1 42 9 32 17 Z'))], b=dict(m='#c9d1de', s='#7d8799'))
icon('mail', 'Poczta', [
    E('m', rr(7, 15, 50, 36, 5)),
    E('k', pa('M10 19 L32 37 L54 19'), sw=2.2),
    E('k', pa('M10 48 L25 33 M54 48 L39 33'), sw=1.4),
    E('a', ci(32, 37, 7.5)),
    E('k', pa('M32 33 L35.5 37 L32 41 L28.5 37 Z')),
], b=dict(m='#ead9b3'))
icon('premium', 'Sklep ◆', [
    E('a', pa('M12 24 L21 11 L43 11 L52 24 Z')),
    E('a2', pa('M12 24 L52 24 L32 56 Z')),
    E('kl', pa('M21 11 L26 24 L32 11 L38 24 L43 11 M26 24 L32 56 L38 24'), sw=1.4),
], b=dict(a='#4fc0ff', a2='#1f6fd0'))
icon('season', 'Przepustka', [
    E('m', pa('M8 20 L56 20 L56 28 A4.5 4.5 0 0 0 56 37 L56 45 L8 45 L8 37 A4.5 4.5 0 0 0 8 28 Z'), tf='rotate(-12 32 32)'),
    E('k', pa('M21 22 L21 43'), sw=1.6, tf='rotate(-12 32 32)'),
    E('a', star(38, 32.5, 10, 4.3), tf='rotate(-12 32 32)'),
], b=dict(m='#b0365a'))
icon('login', 'Nagroda dnia', [
    E('m', pa('M8 28 Q8 13 32 13 Q56 13 56 28 Z')),
    E('s', rr(8, 28, 48, 25, 3)),
    E('a', rr(15, 14, 6, 39, 1.5)),
    E('a', rr(43, 14, 6, 39, 1.5)),
    E('a', rr(26.5, 24, 11, 13, 2.5)),
    E('k', pa('M32 28 L32 33'), sw=2.4),
], b=dict(m='#a8683a', s='#7a4824'))
icon('rankings', 'Ranking', [
    E('a', pa('M19 16 Q8 15 9.5 24 Q11 31 21 31'), sw=4.2),
    E('a', pa('M45 16 Q56 15 54.5 24 Q53 31 43 31'), sw=4.2),
    E('a2', rr(28.5, 36, 7, 10, 1.5)),
    E('a', pa('M17 9 L47 9 L47 21 Q47 37 32 39 Q17 37 17 21 Z')),
    E('m', rr(18, 45, 28, 10, 2.5)),
    E('kl', star(32, 22, 7, 3), sw=None),
], b=dict(m='#5a3a24'))
icon('arena', 'Arena', [
    E('m', pa('M6 56 L6 26 Q32 8 58 26 L58 56 Z')),
    E('k', pa('M11 56 L11 44 Q15 38 19 44 L19 56 Z M27 56 L27 42 Q32 35 37 42 L37 56 Z M45 56 L45 44 Q49 38 53 44 L53 56 Z')),
    E('k', pa('M12 33 Q15 29 18 33 L18 37 L12 37 Z M24 30 Q27 26 30 30 L30 35 L24 35 Z M34 30 Q37 26 40 30 L40 35 L34 35 Z M46 33 Q49 29 52 33 L52 37 L46 37 Z')),
    E('s', pa('M32 17 L32 3'), sw=2.5),
    E('a', pa('M33 3 L45 6.5 L33 10 Z')),
], b=dict(m='#c8a77a'))
# HUD R02 ikony: the real "menu" (three plain bars, a phone's menu toggle); the gear button keeps "settings"
# (Logic/UiArt MENU_HUD_ICON menu -> settings). drawer = the list (bars with amber dots).
icon('menu', 'Menu ≡', [
    E('s', rr(8, 9, 48, 46, 9)),
    E('m', pa('M17 21 L47 21 M17 32 L47 32 M17 43 L47 43'), sw=6.5),
], b=dict(m='#e8dcc0', s='#3a4050'), a=dict(s='#4a5266'))
icon('drawer', 'Menu ☰', [
    E('m', rr(9, 11, 46, 10, 5)), E('m', rr(9, 27, 46, 10, 5)), E('m', rr(9, 43, 46, 10, 5)),
    E('a', ci(16, 16, 3)), E('a', ci(16, 32, 3)), E('a', ci(16, 48, 3)),
], b=dict(m='#c9d1de'))
icon('settings', 'Ustawienia', [
    E('m', gear()),
    E('s', ci(32, 32, 11)),
    E('a', ci(32, 32, 5.5)),
], b=dict(m='#9aa6b8', s='#5f6a7c'))
icon('chat', 'Czat', [
    E('s', pa('M30 10 L54 10 Q60 10 60 16 L60 30 Q60 36 54 36 L52 36 L54 44 L44 36 L30 36 Z')),
    E('m', pa('M10 20 L40 20 Q46 20 46 26 L46 42 Q46 48 40 48 L24 48 L12 57 L14 48 L10 48 Q4 48 4 42 L4 26 Q4 20 10 20 Z')),
    E('k', ci(15, 34, 2.8)), E('k', ci(25, 34, 2.8)), E('k', ci(35, 34, 2.8)),
], b=dict(m='#ead9b3', s='#8a9ab4'), grp='social')
icon('more', 'Więcej ⋯', [E('m', ci(14, 32, 6)), E('a', ci(32, 32, 6)), E('m', ci(50, 32, 6))], b=dict(m='#c9d1de'))
# --- akcje HUD ---
GRP = 'akcja'
icon('auto', 'Auto', arcarrow(200, 320) + arcarrow(20, 140) + [E('a', pa('M27 24 L41 32 L27 40 Z'))], b=dict(m='#79c24a'))
SHIELD = 'M19 22 Q32 18 45 22 L45 36 Q45 50 32 57 Q19 50 19 36 Z'
icon('pvp', 'PvP', sword('translate(32 29) rotate(45) scale(1.12)', long=True) + sword('translate(32 29) rotate(-45) scale(1.12)', long=True) + [
    E('s', pa(SHIELD)),
    E('a', pa('M22.5 25 Q32 22 41.5 25 L41.5 36 Q41.5 47 32 53 Q22.5 47 22.5 36 Z')),
    E('m', pa('M32 24 L32 52'), sw=3),
    E('m', pa('M23.5 34 L40.5 34'), sw=3),
], b=dict(m='#d9dee8', s='#6b7385', a='#c8352c'))
icon('mount', 'Wierzchowiec', [
    E('m', pa('M20 58 L23 41 Q19 36 15 31 L9 33 Q4 30 7 24 L21 14 L22 5 L28 11 L33 7 Q48 9 52 24 Q56 40 51 58 Z')),
    E('s', pa('M33 7 Q49 9 53 24 Q57 40 52 58 L46 58 Q50 41 45 27 Q41 16 31 11 Z')),
    E('a', pa('M12 26 L27 30 L30 18'), sw=2.6),
    E('k', ci(24, 20, 2)),
], b=dict(m='#8a5a34', s='#3d2618'))
icon('sprint', 'Sprint', [
    E('a', pa('M24 18 L5 11 L10 18 L3 21 L12 25 L5 30 L22 31 Z')),
    E('m', pa('M24 8 L38 8 L38 34 L53 41 Q58 44 56 50 L20 50 L20 40 Q24 30 24 8 Z')),
    E('s', rr(18, 48, 40, 7, 3)),
    E('k', pa('M38 34 L30 40'), sw=1.6),
], b=dict(m='#8a5a34', s='#3d2618'))
icon('lure', 'Przynęta', [
    E('m', horn()),
    E('a', ('ellipse', dict(cx=41, cy=21, rx=5, ry=13)), tf='rotate(-9 41 21)'),
    E('k', ('ellipse', dict(cx=41.5, cy=21, rx=2.6, ry=9)), tf='rotate(-9 41 21)'),
    E('a', pa('M8.5 38 L17.5 40'), sw=3.6),
    E('a', ci(8, 54, 4.2)),
    E('s', pa('M51 12 Q56 21 51 30'), sw=3.6),
    E('s', pa('M56.5 6 Q63.5 21 56.5 36'), sw=3.2),
], b=dict(m='#e8dcc0', s='#f2b84a'))
icon('target', 'Cel', [
    E('m', ci(32, 32, 21)), E('s', ci(32, 32, 15)), E('m', ci(32, 32, 9.5)), E('a', ci(32, 32, 4.5)),
    E('m', pa('M32 4 L32 13 M32 51 L32 60 M4 32 L13 32 M51 32 L60 32'), sw=4.5),
], b=dict(m='#eadfc8', s='#c8402f'))
icon('attack', 'Atak', sword('translate(31 31) rotate(42) scale(1.1)', long=True), b=dict(m='#d9dee8', s='#6b4a2a'))
icon('jump', 'Skok', [
    E('m', pa('M32 5 L52 27 L41 27 L41 44 L23 44 L23 27 L12 27 Z')),
    E('a', rr(10, 50, 44, 7, 3.5)),
], b=dict(m='#58b4e8'))
# --- znaki stanu ---
GRP = 'stan'
icon('st_new', 'Nowe', [E('a', ci(32, 32, 22)), E('k', rr(28.5, 17, 7, 19, 3.5)), E('k', ci(32, 43.5, 4))], b=dict(a='#f2b23a'))
icon('st_wait', 'Czeka', [
    E('m', pa('M18 14 L46 14 Q46 26 35 32 Q46 38 46 50 L18 50 Q18 38 29 32 Q18 26 18 14 Z')),
    E('a2', pa('M24 20 L40 20 Q38 25 32 28 Q26 25 24 20 Z')),
    E('a2', pa('M22 48 Q24 40 32 38 Q40 40 42 48 Z')),
    E('a', rr(13, 7, 38, 7, 3)), E('a', rr(13, 50, 38, 7, 3)),
], b=dict(m='#cfe6f2'))
icon('st_locked', 'Zablokowane', [
    E('s', pa('M21 31 L21 22 Q21 10 32 10 Q43 10 43 22 L43 31'), sw=7),
    E('m', rr(12, 28, 40, 29, 6)),
    E('k', ci(32, 38, 4.2)), E('k', pa('M29.8 40 L34.2 40 L35.2 49.5 L28.8 49.5 Z')),
    E('a', ci(17.5, 33.5, 2)), E('a', ci(46.5, 33.5, 2)), E('a', ci(17.5, 51.5, 2)), E('a', ci(46.5, 51.5, 2)),
], b=dict(m='#9aa6b8', s='#6b7385'))
icon('st_warn', 'Ostrzeżenie', [
    E('a', pa('M32 6 Q35 6 37 9.5 L58 48 Q60 54 54 54 L10 54 Q4 54 6 48 L27 9.5 Q29 6 32 6 Z')),
    E('k', rr(28.6, 20, 6.8, 19, 3.4)), E('k', ci(32, 46, 3.8)),
], b=dict(a='#f0a030'))
icon('st_info', 'Info', [E('m', ci(32, 32, 22)), E('k', ci(32, 19.5, 4)), E('k', rr(28.5, 26, 7, 21, 2.5)), E('k', rr(25, 43, 14, 5, 2))],
     b=dict(m='#5a9fe0'))

# --- symbole umiejętności i efektów (rycina: jeden kolor żywiołu + ciemny kontur), dla innych projektantów ---
GRP = 'sk'
def spiral_arm(rot):
    return E('m', pa('M32 32 Q29 12 53 9 Q39 16 39 30'), sw=5, tf=f'rotate({rot} 32 32)')
icon('sk_fire', 'Ogień', [
    E('m', pa('M32 4 C41 15 53 24 50 41 C48 53 41 59 32 59 C23 59 15 53 14 41 C13 31 19 26 21 17 C26 23 27 27 30 30 C30 20 27 12 32 4 Z')),
    E('a', pa('M33 29 C38 36 43 42 42 49 C41 55 37 57 32 57 C27 57 23 54 23 49 C23 42 29 39 33 29 Z')),
    E('k', pa('M45 20 C48 24 49 28 48 31 M18 34 C17 37 17 40 18 43'), sw=1.6),
], b=dict(m='#f07a2a', a='#ffd34a'), a=dict(m='#f08a3a', s='#a8481a', a='#ffd85a'))
icon('sk_ice', 'Lód', [
    E('m', pa('M32 5 L32 59 M8.6 18.5 L55.4 45.5 M8.6 45.5 L55.4 18.5'), sw=5.5),
    E('m', pa('M24 9 L32 16 L40 9 M24 55 L32 48 L40 55 M10 28 L19 25 L16 16 M48 16 L45 25 L54 28 M10 36 L19 39 L16 48 M48 48 L45 39 L54 36'), sw=3.6),
    E('a', poly([(32, 23), (39.8, 27.5), (39.8, 36.5), (32, 41), (24.2, 36.5), (24.2, 27.5)])),
    E('k', ci(32, 32, 2.6)),
], b=dict(m='#8fd4f4', a='#e6f7ff'), a=dict(m='#9fdcf6', a='#eaf8ff'))
icon('sk_lightning', 'Błyskawica', [
    E('m', poly([(40, 3), (14, 35), (29, 35), (21, 61), (51, 25), (35, 25), (46, 3)])),
    E('kl', pa('M38 8 L22 31'), sw=1.6),
    E('a', ci(53, 12, 3)), E('a', ci(11, 48, 2.4)),
], b=dict(m='#ffd84a', a='#fff3b0'), a=dict(m='#ffd24a', s='#b07a10', a='#fff2a8'))
icon('sk_slash', 'Cięcie', [
    E('m', pa('M7 51 Q17 18 57 7 Q30 24 15 57 Z')),
    E('s', pa('M21 58 Q30 34 59 24 Q38 38 27 60 Z')),
    E('a', pa('M8 30 Q10 22 18 19 Q13 25 12 31 Z')),
], b=dict(m='#e6ecf6', s='#9aa8c0', a='#f2b23a'), a=dict(m='#eef2f8', s='#a9b4c8'))
icon('sk_shield', 'Tarcza', [
    E('m', pa('M8 14 Q32 6 56 14 L56 32 Q56 50 32 60 Q8 50 8 32 Z')),
    E('s', pa('M14 18.5 Q32 12.5 50 18.5 L50 32 Q50 46 32 54 Q14 46 14 32 Z')),
    E('m', pa('M32 15 L32 54 M14 30 L50 30'), sw=4.2),
    E('a', ci(32, 30, 6)),
], b=dict(m='#b9c6dc', s='#56617a', a='#f2b23a'), a=dict(m='#c4cfe2', s='#5a6680'))
icon('sk_heal', 'Leczenie', [
    E('s', ci(32, 32, 26)),
    E('m', pa('M26 10 L38 10 L38 26 L54 26 L54 38 L38 38 L38 54 L26 54 L26 38 L10 38 L10 26 L26 26 Z')),
    E('kl', pa('M29 14 L29 28 M14 29 L27 29'), sw=1.8),
    E('a', ci(51, 13, 3.2)), E('a', ci(13, 51, 2.6)),
], b=dict(m='#7fe07a', s='#1f5a2a', a='#f4ffd0'), a=dict(m='#8ee68a', s='#1e4a26', a='#f2ffcc'))
icon('sk_poison', 'Trucizna', [
    E('m', pa('M30 6 Q44 26 46 38 Q48 56 30 58 Q12 56 14 38 Q16 26 30 6 Z')),
    E('k', pa('M21 40 Q22 48 29 51'), sw=2.2),
    E('a', ci(48, 15, 5.5)), E('a', ci(54, 28, 3.4)), E('a', ci(44, 6, 2.6)),
], b=dict(m='#8fd04a', a='#c9f27a'), a=dict(m='#9ad24e', s='#3f6a1a', a='#d6f58a'))
icon('sk_arrow', 'Strzała', [
    E('m', pa('M14 50 L46 18'), sw=5),
    E('a', poly([(58, 6), (52, 25), (46, 18), (39, 12)])),
    E('s', poly([(14, 50), (5, 49), (9, 42), (17, 38)])),
    E('s', poly([(14, 50), (15, 59), (22, 55), (26, 47)])),
    E('k', pa('M11 46 L18 39 M18 53 L25 46'), sw=1.4),
], b=dict(m='#c89a62', s='#e8e0d0', a='#c9d2e0'), a=dict(m='#e2c49a', s='#efe6d2', a='#cfd8e6'))
icon('sk_whirl', 'Wir', [spiral_arm(0), spiral_arm(120), spiral_arm(240), E('a', ci(32, 32, 6.5))],
     b=dict(m='#6fd8c8', a='#e6fff8'), a=dict(m='#7adccd', s='#1e6a60', a='#e8fff9'))
icon('sk_curse', 'Klątwa', [
    E('m', pa('M32 7 Q50 7 51 25 Q52 35 45 40 L44 47 L20 47 L19 40 Q12 35 13 25 Q14 7 32 7 Z')),
    E('s', pa('M22 45 L42 45 L40 55 L24 55 Z')),
    E('k', pa('M19 28 L28 25 L28 33 Q23 35 19 31 Z M45 28 L36 25 L36 33 Q41 35 45 31 Z')),
    E('k', pa('M32 34 L34.5 40 L29.5 40 Z')),
    E('k', pa('M28 46 L28 54 M32 46 L32 55 M36 46 L36 54'), sw=1.6),
    E('k', pa('M20 22 Q22 13 31 11'), sw=2.2),
    E('a', ci(24, 29.5, 1.6)), E('a', ci(40, 29.5, 1.6)),
], b=dict(m='#8a68be', s='#3c2768', a='#d8bcff'), a=dict(m='#7c58b2', s='#35215c', a='#c9a2f2'))

# --- symbole przedmiotów ---
GRP = 'it'
FLASK = 'M26 8 L38 8 L38 22 Q52 28 52 42 Q52 58 32 58 Q12 58 12 42 Q12 28 26 22 Z'
LIQ = 'M15 38 Q24 34 32 38 Q40 42 49 38 Q50 41 50 43 Q50 55 32 55 Q14 55 14 43 Q14 40 15 38 Z'
def potion(col):
    return [E('m', pa(FLASK)), E('a', pa(LIQ)), E('s', rr(24, 4, 16, 8, 2.5)),
            E('kl', pa('M19 34 Q18 40 20 46'), sw=2), E('k', pa('M26 21 L38 21'), sw=1.6)]
icon('it_sword', 'Miecz', sword('translate(33 31) rotate(-40) scale(1.1)', long=True),
     b=dict(m='#dfe6f0', s='#6b4a2a', a='#d9a440'), a=dict(m='#e6edf6', s='#7a5636'))
icon('it_bow', 'Łuk', [
    E('kl', pa('M50 9 L9 50'), sw=1.8),
    E('m', pa('M56 13 Q52 5 45 9 Q13 13 9 45 Q5 52 13 56'), sw=5.5),
    E('s', rr(14, 14, 10, 10, 2.5), tf='rotate(45 19 19)'),
    E('a', poly([(8, 8), (19, 11), (11, 19)])), E('a', pa('M13 13 L42 42'), sw=2.4),
    E('s', poly([(42, 42), (49, 40), (47, 47)])), E('s', poly([(42, 42), (40, 49), (47, 47)])),
], b=dict(m='#a8743e', s='#4a2e18', a='#e0b04a'), a=dict(m='#c99a62', s='#5a3a20', a='#e8e0d0'))
icon('it_staff', 'Kostur', [
    E('m', pa('M14 58 L40 22'), sw=5.5),
    E('s', pa('M40 22 Q34 12 40 6 M40 22 Q50 20 56 13'), sw=3.6),
    E('a', ci(47, 14, 7.5)),
    E('kl', ci(45, 12, 2.4)),
    E('s', rr(22, 41, 9, 5, 2), tf='rotate(-54 26.5 43.5)'),
], b=dict(m='#a8743e', s='#6b4a2a', a='#7fc8ff'), a=dict(m='#c99a62', s='#6a4a2c', a='#8fd2ff'))
icon('it_helmet', 'Hełm', [
    E('m', pa('M13 36 Q13 9 32 8 Q51 9 51 36 L51 51 Q47 56 41 56 L41 41 L23 41 L23 56 Q17 56 13 51 Z')),
    E('s', rr(11, 31, 42, 8, 3)),
    E('m', rr(29.5, 31, 5, 20, 2.2)),
    E('a', pa('M32 8 Q28 1 36 0.5 Q50 3 52 14 Q44 7 34 9 Z')),
    E('k', pa('M32 10 L32 30'), sw=1.6),
    E('a', ci(16, 35, 1.8)), E('a', ci(48, 35, 1.8)),
], b=dict(m='#b9c3d4', s='#5f6a7c', a='#e2483a'), a=dict(m='#c4cddc', a='#e5604c'))
icon('it_armor', 'Zbroja', [
    E('s', pa('M8 20 Q12 10 22 9 L26 15 L13 26 Z M56 20 Q52 10 42 9 L38 15 L51 26 Z')),
    E('m', pa('M14 22 L24 12 Q32 18 40 12 L50 22 L48 42 Q46 54 32 58 Q18 54 16 42 Z')),
    E('k', pa('M32 20 L32 56 M19 36 Q32 41 45 36 M20 46 Q32 51 44 46'), sw=1.6),
    E('a', ci(32, 28, 4)),
], b=dict(m='#b9c3d4', s='#6b7385', a='#f2b23a'), a=dict(m='#c4cddc', s='#6c7690'))
icon('it_ring', 'Pierścień', [
    E('a', ci(32, 38, 17), sw=6.5),
    E('s', rr(26, 16, 12, 6, 2)),
    E('m', pa('M32 4 L41 13 L32 22 L23 13 Z')),
    E('kl', pa('M28 11 L32 7'), sw=1.6),
], b=dict(m='#58c0f0', s='#9a6a1e', a='#f2c04a'), a=dict(m='#7ecbf2', s='#a87a2a'))
icon('it_potion_hp', 'Mikstura życia', potion('r'), b=dict(m='#dfe8ee', s='#8a5a2e', a='#e2382e'),
     a=dict(m='#e4ecf0', s='#8a5a2e', a='#e8473a'))
icon('it_potion_mp', 'Mikstura many', potion('b'), b=dict(m='#dfe8ee', s='#8a5a2e', a='#2f7ae0'),
     a=dict(m='#e4ecf0', s='#8a5a2e', a='#3a86ee'))

# --- HUD R02 ikony (fala 4): medaliony paneli kolumny, herby rodzin potworów, przyciski HUD, kafle menu ---
GRP = 'md'
def medal(sym):
    """Whole medallion (PanelHeader hides its code ring once the picture loads): iron rim, coloured disc, sign."""
    return [E('r', ci(32, 32, 29.5)), E('d', ci(32, 32, 23.5))] + sym
MD_RIM = '#6a7286'
def md_swords():
    return (sword('translate(32 32) rotate(45) scale(.72)', long=True) + sword('translate(32 32) rotate(-45) scale(.72)', long=True))
icon('md_boss', 'Medalion: boss', medal([
    E('a', pa('M18 40 L16.5 22 L25 30 L32 17 L39 30 L47.5 22 L46 40 Z')),
    E('a2', rr(17.5, 38, 29, 7.5, 2.5)),
    E('kl', ci(32, 41.8, 2.2)), E('kl', ci(23.5, 41.8, 1.6)), E('kl', ci(40.5, 41.8, 1.6)),
]), a=dict(r=MD_RIM, d='#b8322a', a='#ffd45a'))
icon('md_event', 'Medalion: wydarzenie', medal(md_swords()), a=dict(r=MD_RIM, d='#c07418', m='#eef2f8', s='#6b4a2a', a='#ffd45a'))
icon('md_moon', 'Medalion: krwawy księżyc', medal([
    E('a', ci(32, 32, 14.5)),
    E('s', ci(27, 27, 3.6)), E('s', ci(37.5, 36, 4.4)), E('s', ci(26.5, 38.5, 2.4)),
]), a=dict(r=MD_RIM, d='#5e1424', a='#f2a49a', s='#c0605a'))
icon('md_tourney', 'Medalion: turniej', medal([
    E('a', pa('M24.5 19 Q17 18.5 18 25 Q19 30 25 30'), sw=3),
    E('a', pa('M39.5 19 Q47 18.5 46 25 Q45 30 39 30'), sw=3),
    E('a2', rr(29.5, 33, 5, 7, 1)),
    E('a', pa('M23 16 L41 16 L41 24 Q41 34 32 35 Q23 34 23 24 Z')),
    E('a2', rr(23.5, 39, 17, 6.5, 2)),
    E('kl', star(32, 23.5, 4.6, 2), sw=None),
]), a=dict(r=MD_RIM, d='#2d6cc0', a='#ffd45a'))
icon('md_arena', 'Medalion: arena', medal([
    E('m', pa('M19 18 Q32 14 45 18 L45 30 Q45 42 32 48 Q19 42 19 30 Z')),
    E('a', pa('M32 18 L32 46 M20 29 L44 29'), sw=3.2),
]), a=dict(r=MD_RIM, d='#8a5a2a', m='#d8b07a', a='#7a3a12'))
icon('md_timers', 'Medalion: zegary', medal([
    E('a', rr(20, 15, 24, 5, 2)), E('a', rr(20, 44, 24, 5, 2)),
    E('m', pa('M23 20 L41 20 Q41 28 34 32 Q41 36 41 44 L23 44 Q23 36 30 32 Q23 28 23 20 Z')),
    E('a2', pa('M26.5 24 L37.5 24 Q36 27.5 32 29.5 Q28 27.5 26.5 24 Z')),
    E('a2', pa('M25.5 42.5 Q27 37.5 32 36 Q37 37.5 38.5 42.5 Z')),
]), a=dict(r=MD_RIM, d='#56606e', m='#dfeef6', a='#c9a05a'))
icon('md_quests', 'Medalion: zadania', medal([
    E('m', rr(22, 19, 20, 26, 1.5)),
    E('s', rr(18.5, 15, 27, 7, 3.5)), E('s', rr(18.5, 42, 27, 7, 3.5)),
    E('k', pa('M26 27 L38 27 M26 32 L38 32 M26 37 L35 37'), sw=1.6),
]), a=dict(r=MD_RIM, d='#a87a1c', m='#f6e8c0', s='#8a5a2e'))

GRP = 'crest'  # herby rodzin (Components/Medallion: on a slate disc in the rank's ring); a sign only, no disc
icon('crest_animal', 'Herb: zwierzę', [
    E('m', pa('M32 30 Q43 30 47 41 Q50 51 42 53 Q37 54 32 51 Q27 54 22 53 Q14 51 17 41 Q21 30 32 30 Z')),
    E('m', ('ellipse', dict(cx=16, cy=26, rx=5.5, ry=7)), tf='rotate(-25 16 26)'),
    E('m', ('ellipse', dict(cx=48, cy=26, rx=5.5, ry=7)), tf='rotate(25 48 26)'),
    E('m', ('ellipse', dict(cx=26, cy=15, rx=5.5, ry=7.5)), tf='rotate(-8 26 15)'),
    E('m', ('ellipse', dict(cx=38, cy=15, rx=5.5, ry=7.5)), tf='rotate(8 38 15)'),
], a=dict(m='#d8b48a'))
icon('crest_humanoid', 'Herb: humanoid', [
    E('s', pa('M15 30 Q6 24 7 10 Q12 20 19 22 Z')),
    E('s', pa('M49 30 Q58 24 57 10 Q52 20 45 22 Z')),
    E('m', pa('M14 38 Q14 13 32 12 Q50 13 50 38 L50 54 L39 54 L39 40 L25 40 L25 54 L14 54 Z')),
    E('a', rr(12, 32, 40, 7, 2.5)),
    E('m', rr(29.5, 32, 5, 17, 2)),
    E('k', pa('M32 14 L32 30'), sw=1.6),
], a=dict(m='#c4cddc', s='#efe2c2', a='#c99a4a'))
icon('crest_undead', 'Herb: nieumarły', [
    E('m', pa('M13 30 Q13 9 32 9 Q51 9 51 30 Q51 39 44 43 L44 54 L20 54 L20 43 Q13 39 13 30 Z')),
    E('k', ('ellipse', dict(cx=24, cy=30, rx=5.8, ry=6.4))), E('k', ('ellipse', dict(cx=40, cy=30, rx=5.8, ry=6.4))),
    E('k', pa('M32 36 L29 42.5 L35 42.5 Z')),
    E('k', pa('M26.5 46 L26.5 53 M32 46 L32 53 M37.5 46 L37.5 53'), sw=2),
    E('a', ci(24, 30, 2)), E('a', ci(40, 30, 2)),
], a=dict(m='#e8e2cc', a='#9af0b8'))
icon('crest_beast', 'Herb: bestia', [
    E('s', pa('M20 24 Q6 20 8 4 Q14 14 24 16 Z')),
    E('s', pa('M44 24 Q58 20 56 4 Q50 14 40 16 Z')),
    E('m', pa('M18 26 Q18 13 32 13 Q46 13 46 26 L46 38 Q46 50 38 56 L26 56 Q18 50 18 38 Z')),
    E('k', pa('M21 29 L29 31.5 L28 35 L21 33 Z M43 29 L35 31.5 L36 35 L43 33 Z')),
    E('k', rr(26, 42, 12, 8, 3)),
    E('kl', pa('M28.5 42 L30 47 L31.5 42 Z M32.5 42 L34 47 L35.5 42 Z')),
], a=dict(m='#8aa070', s='#efe2c2'))
icon('crest_elemental', 'Herb: żywiołak', [
    E('s', poly([(14, 52), (11, 32), (17, 22), (23, 32), (24, 52)])),
    E('s', poly([(40, 52), (41, 34), (48, 24), (54, 34), (51, 52)])),
    E('m', poly([(23, 54), (22, 22), (32, 6), (42, 22), (41, 54)])),
    E('kl', pa('M32 9 L32 52 M23 22 L32 26 L41 22'), sw=1.4),
    E('a', rr(9, 51, 46, 6, 3)),
], a=dict(m='#7fd8f2', s='#4aa0c8', a='#9aa6b8'))
icon('crest_dragon', 'Herb: smok', [
    E('s', pa('M30 18 Q34 6 46 4 Q40 10 40 18 Z')),
    E('m', pa('M10 30 Q14 18 30 16 Q44 15 50 22 L58 28 Q60 33 55 35 L44 36 Q40 42 44 50 L34 56 Q22 50 22 40 L12 38 Q7 35 10 30 Z')),
    E('k', pa('M32 23 L40 24 L38 28 Z')),
    E('k', pa('M44 32 L55 32'), sw=1.6),
    E('a', pa('M14 31 L18 32'), sw=2),
    E('kl', pa('M26 44 Q30 48 36 50'), sw=1.4),
], a=dict(m='#d0503a', s='#efe2c2', a='#ffd45a'))

GRP = 'akcja'
icon('hunt', 'Auto-polowanie', arcarrow(200, 320, r=26) + arcarrow(20, 140, r=26) + md_swords(),
     a=dict(m='#eef2f8', s='#6b4a2a', a='#ffd45a'))
for _e in I['hunt']['els'][:4]:
    _e['role'] = 'g'
I['hunt']['a']['g'] = '#8fd860'
icon('auto_potion', 'Auto-mikstura', [
    E('m', pa(FLASK), tf='translate(3 3) scale(.8)'), E('a', pa(LIQ), tf='translate(3 3) scale(.8)'),
    E('s', rr(24, 4, 16, 8, 2.5), tf='translate(3 3) scale(.8)'),
] + [dict(e, role='g') for e in arcarrow(200, 330, r=9, cx=48, cy=48) + arcarrow(20, 150, r=9, cx=48, cy=48)],
     a=dict(m='#e4ecf0', s='#8a5a2e', a='#e8473a', g='#8fd860'))
def foot(tf, role):
    return [E(role, pa('M0 0 Q7 -1 7 9 Q7 16 3 22 Q1 27 -3 27 Q-8 27 -7 20 Q-6 14 -7 8 Q-7 0 0 0 Z'), tf=tf),
            E(role, ci(-4.5, -4.5, 2.6), tf=tf), E(role, ci(0.5, -6, 2.3), tf=tf), E(role, ci(4.8, -4.6, 2), tf=tf),
            E(role, ci(7.8, -1.6, 1.7), tf=tf)]
icon('walk', 'Idź', foot('translate(20 30) rotate(-14)', 's') + foot('translate(42 16) rotate(12)', 'm'),
     a=dict(m='#e8d0a8', s='#b8946a'))
icon('guide', 'Prowadzenie', [
    E('s', rr(29, 8, 6, 50, 2)),
    E('m', pa('M14 13 L44 13 L52 20 L44 27 L14 27 Z')),
    E('a', pa('M50 32 L20 32 L12 39 L20 46 L50 46 Z')),
    E('s', rr(22, 55, 20, 5, 2)),
    E('k', pa('M20 20 L38 20'), sw=1.6),
], a=dict(m='#e6d3a3', s='#7a5636', a='#f0a836'))

GRP = 'okno'
icon('bloodmoon', 'Krwawy księżyc', [
    E('a', ci(32, 30, 22)),
    E('s', ci(24, 23, 4.5)), E('s', ci(40, 32, 6)), E('s', ci(27, 40, 3.2)),
    E('m', pa('M6 50 Q12 43 20 46 Q26 40 34 45 Q42 41 48 47 Q56 46 58 52 Q50 57 32 56 Q14 57 6 50 Z')),
], a=dict(a='#e0503e', s='#a8302a', m='#5a4a66'))
icon('achievements', 'Osiągnięcia', [
    E('s', pa('M20 6 L30 6 L36 26 L28 30 Z')), E('s', pa('M44 6 L34 6 L28 26 L36 30 Z'), tf=None),
    E('a', ci(32, 40, 17)),
    E('a2', ci(32, 40, 11.5)),
    E('kl', star(32, 40.5, 8, 3.4), sw=None),
], a=dict(s='#b0365a', a='#ffd45a'))
icon('wardrobe', 'Garderoba', [
    E('a', pa('M32 14 Q32 8 36 8 Q40 8 40 12'), sw=3),
    E('m', pa('M24 16 L32 14 L40 16 L54 24 L49 34 L44 31 L44 58 L20 58 L20 31 L15 34 L10 24 Z')),
    E('s', pa('M27 16 Q32 24 37 16 Z')),
    E('k', pa('M32 26 L32 56'), sw=1.4),
    E('a', ci(32, 31, 1.8)), E('a', ci(32, 39, 1.8)), E('a', ci(32, 47, 1.8)),
], a=dict(m='#4a8ac8', s='#2a4a7a'))
icon('emotes', 'Emotki', [
    E('m', pa('M20 58 L20 40 Q14 34 14 26 L14 22 Q14 18 18 18 Q21 18 21 22 L21 30 L21 12 Q21 8 25 8 Q28 8 28 12 L28 28 L28 8 Q28 4 32 4 Q35 4 35 8 L35 28 L35 11 Q35 7 39 7 Q42 7 42 11 L42 32 L42 28 Q42 18 46 18 Q49 18 49 22 L49 36 Q49 46 42 50 L42 58 Z'), tf='rotate(12 32 34)'),
    E('a', pa('M6 18 Q4 10 9 5'), sw=2.6), E('a', pa('M56 10 Q61 15 59 23'), sw=2.6),
], a=dict(m='#f0c890', a='#f0a836'))
icon('vip', 'VIP', [
    E('a', pa('M9 46 L6 18 L20 30 L32 10 L44 30 L58 18 L55 46 Z')),
    E('a2', rr(9, 44, 46, 10, 3)),
    E('m', pa('M32 24 L39 32 L32 41 L25 32 Z')),
    E('kl', ci(18, 49, 2)), E('kl', ci(46, 49, 2)),
    E('a', ci(6, 18, 3)), E('a', ci(32, 10, 3)), E('a', ci(58, 18, 3)),
], a=dict(m='#c060f0', a='#ffd45a'))
icon('whatsnew', 'Co nowego', [
    E('m', pa('M12 6 L38 6 L50 18 L50 58 L12 58 Z')),
    E('s', pa('M38 6 L38 18 L50 18 Z')),
    E('k', pa('M18 26 L40 26 M18 33 L36 33 M18 40 L32 40'), sw=1.8),
    E('a', star(46, 47, 14, 6)),
], a=dict(m='#f2e6c8', s='#c8b07c'))
icon('layout', 'Układ HUD', [
    E('a', pa('M8 18 L8 8 L18 8 M46 8 L56 8 L56 18 M56 46 L56 56 L46 56 M18 56 L8 56 L8 46'), sw=3.6),
    E('m', pa('M32 13 L39 21 L35 21 L35 29 L43 29 L43 25 L51 32 L43 39 L43 35 L35 35 L35 43 L39 43 L32 51 L25 43 L29 43 L29 35 L21 35 L21 39 L13 32 L21 25 L21 29 L29 29 L29 21 L25 21 Z')),
], a=dict(m='#e8dcc0', a='#f0a836'))

# --- R02b (emoji -> ikony, 2026-12-16): pictures for the places that showed colour emoji (sheet ui_hudicons_04) ---
icon('crown', 'Korona bossa', [
    E('a', pa('M8 48 L6 21 L19 31 L32 13 L45 31 L58 21 L56 48 Z')),
    E('a2', rr(8, 44, 48, 11, 3)),
    E('r', ci(32, 36, 5.5)),
    E('kl', ci(18, 49.5, 2)), E('kl', ci(46, 49.5, 2)),
    E('a', ci(6, 20, 3.6)), E('a', ci(32, 12, 3.6)), E('a', ci(58, 20, 3.6)),
], a=dict(a='#ffcf4a', r='#d8453a'))
icon('rest', 'Odpoczynek', [
    E('m', pa('M36 10 A24 24 0 1 0 56 44 A19 19 0 0 1 36 10 Z')),
    E('a', pa('M42 8 L52 8 L42 18 L52 18'), sw=3.2),
    E('a', pa('M54 24 L60 24 L54 30 L60 30'), sw=2.4),
], a=dict(m='#f3e2a8'))
icon('search', 'Szukaj', [
    E('w', pa('M37 37 L54 54'), sw=8),
    E('s', ci(26, 26, 17)),
    E('g', ci(26, 26, 11)),
    E('kl', pa('M18 22 Q20 17 25 16'), sw=2.4),
], a=dict(w='#8a5a34', g='#a8d8f2'))
icon('streak', 'Seria dni', [
    E('a', pa('M32 58 C16 58 10 46 14 34 C17 26 24 22 24 10 C32 16 37 24 36 32 C39 28 41 24 41 19 C51 28 55 40 51 48 C48 55 41 58 32 58 Z')),
    E('m', pa('M32 56 C25 56 22 50 24 44 C26 39 30 37 31 30 C36 35 40 41 39 47 C38 53 36 56 32 56 Z')),
], a=dict(a='#ff8a2a', m='#ffe9a0'))
icon('dice', 'Losuj', [
    E('m', pa('M32 7 L55 18 L32 29 L9 18 Z')),
    E('s', pa('M9 18 L32 29 L32 57 L9 45 Z')),
    E('d', pa('M55 18 L32 29 L32 57 L55 45 Z')),
    E('k', ci(32, 18, 3)),
    E('k', ci(15, 28, 2.6)), E('k', ci(26, 46, 2.6)), E('k', ci(20.5, 37, 2.6)),
    E('k', ci(39, 35, 2.6)), E('k', ci(48, 31, 2.6)), E('k', ci(39, 48, 2.6)), E('k', ci(48, 44, 2.6)),
], a=dict(m='#fbf3df', s='#d9ceb4', d='#b8ad94'))
icon('gift', 'Prezent', [
    E('b', rr(11, 29, 42, 27, 3)),
    E('b', rr(7, 20, 50, 11, 3)),
    E('a', rr(28, 20, 8, 36, 1)),
    E('a', pa('M32 20 C23 6 10 11 17 20 Z')),
    E('a', pa('M32 20 C41 6 54 11 47 20 Z')),
], a=dict(b='#3f7fc0'))
icon('scroll', 'Zwój', [
    E('m', rr(14, 13, 36, 38, 1)),
    E('s', rr(9, 8, 46, 10, 5)),
    E('s', rr(9, 46, 46, 10, 5)),
    E('k', pa('M20 25 L44 25 M20 31 L44 31 M20 37 L34 37'), sw=1.8),
    E('a', ci(43, 40, 5)),
], a=dict(s='#a87a4a'))
icon('trash', 'Kosz', [
    E('s', pa('M26 13 L26 8 L38 8 L38 13'), sw=3),
    E('s', pa('M16 20 L48 20 L45 57 L19 57 Z')),
    E('s', rr(10, 13, 44, 8, 2.5)),
    E('k', pa('M25 27 L26.5 51 M32 27 L32 51 M39 27 L37.5 51'), sw=2.2),
], a=dict(s='#9aa6b8'))
icon('book', 'Księga', [
    E('p', rr(44, 11, 9, 43, 1.5)),
    E('c', rr(11, 8, 38, 49, 3)),
    E('a', rr(11, 8, 8, 49, 2)),
    E('a', star(34, 31, 10, 4.3)),
], a=dict(c='#8a4a2a', p='#f2e6c8'))
icon('notice', 'Tablica ogłoszeń', [
    E('w', pa('M16 46 L14 59'), sw=4.5), E('w', pa('M48 46 L50 59'), sw=4.5),
    E('w', rr(7, 9, 50, 39, 3)),
    E('m', rr(13, 15, 17, 22, 1)),
    E('m', rr(34, 13, 17, 28, 1)),
    E('k', pa('M16 23 L27 23 M16 28 L27 28 M37 22 L48 22 M37 27 L48 27 M37 32 L44 32'), sw=1.5),
    E('a', ci(21.5, 16, 2.6)), E('a', ci(42.5, 14, 2.6)),
], a=dict(w='#8a6240'))
icon('calendar', 'Kalendarz', [
    E('m', rr(9, 13, 46, 43, 4)),
    E('a', rr(9, 13, 46, 12, 4)),
    E('s', rr(17, 6, 6, 13, 3)), E('s', rr(41, 6, 6, 13, 3)),
    E('k', pa('M16 33 L18 33 M25 33 L27 33 M34 33 L36 33 M43 33 L45 33 M16 41 L18 41 M25 41 L27 41 M34 41 L36 41 M16 49 L18 49 M25 49 L27 49'), sw=2.6),
    E('r', rr(39, 43, 11, 9, 2)),
], a=dict(r='#c8503a'))
for _n, _id, _col, _digit in ((1, 'medal_1', '#ffcf4a', 'M29 36 L33 33.5 L33 50'),
                              (2, 'medal_2', '#d8dde6', 'M27.5 37 Q32 32 36 36.5 Q38 40.5 28 50 L37 50'),
                              (3, 'medal_3', '#c98a4a', 'M28 34.5 L36 34.5 L31 40.5 Q37.5 40.5 37.5 45.5 Q35.5 51 28 49')):
    icon(_id, f'Medal {_n}', [
        E('r', pa('M19 5 L29 5 L37 28 L28 32 Z')),
        E('r2', pa('M45 5 L35 5 L27 28 L36 32 Z')),
        E('a2', ci(32, 42, 15)),
        E('a', ci(32, 42, 11)),
        E('k', pa(_digit), sw=2.8),
    ], a=dict(a=_col, r='#3d6fc0', r2='#2a4f90'))
icon('title', 'Tytuł', [
    E('r', pa('M25 33 L17 57 L25 53 L29 60 L35 37 Z')),
    E('r', pa('M39 33 L47 57 L39 53 L35 60 L29 37 Z')),
    E('a', star(32, 25, 20, 15, n=12)),
    E('m', ci(32, 25, 11)),
    E('a', star(32, 25, 8, 3.4)),
], a=dict(r='#3d6fc0'))
icon('surrender', 'Poddaj się', [
    E('s', pa('M15 6 L15 59'), sw=4.2),
    E('a', ci(15, 6, 3.6)),
    E('m', pa('M18 10 Q29 5 38 11 Q46 17 55 11 L55 37 Q46 43 38 37 Q29 31 18 36 Z')),
], a=dict(m='#fbf6ea', s='#8a6240'))
icon('freeze', 'Zamrożenie', [
    E('m', rr(11, 11, 42, 42, 9)),
    E('f', pa('M32 18 L32 46 M19.9 25 L44.1 39 M19.9 39 L44.1 25'), sw=3.2),
    E('f', pa('M28 20 L32 24 L36 20 M28 44 L32 40 L36 44'), sw=2.2),
    E('kl', pa('M16 22 Q16 16 22 16'), sw=2.4),
], a=dict(m='#a8d8f2', f='#3a6fa8'))
icon('cue_run', 'Uciekaj', [
    E('a', pa('M4 30 L16 30 M2 38 L13 38 M6 46 L15 46'), sw=3),
    E('m', pa('M36 19 L29 35'), sw=7),
    E('m', pa('M34 23 L45 29 M34 23 L23 27'), sw=5),
    E('m', pa('M29 35 L40 45 L37 57 M29 35 L22 46 L12 48'), sw=6),
    E('m', ci(39, 10, 6.5)),
], a=dict(a='#f6a836'))
icon('cue_together', 'Razem', [
    E('a', ci(32, 33, 25), sw=4),
] + bust(19, 20, 5.5, 8, 46, 's') + bust(45, 20, 5.5, 8, 46, 's') + bust(32, 16, 7, 11, 52, 'm'), a=dict(a='#f0c04a'))
icon('fishing', 'Wędka', [
    E('k', pa('M49 9 L53 32'), sw=1.8),
    E('w', pa('M8 57 L49 9'), sw=4.6),
    E('s', ci(19, 45, 5.5)),
    E('r', ci(53, 29, 5)),
    E('s', pa('M53 35 L53 46 Q53 54 45 51'), sw=3.4),
], a=dict(w='#8a5a34', r='#d8453a'))
R02B = ['crown', 'rest', 'search', 'streak', 'dice', 'gift', 'scroll', 'trash', 'book', 'notice', 'calendar', 'medal_1',
        'medal_2', 'medal_3', 'title', 'surrender', 'freeze', 'cue_run', 'cue_together', 'fishing']

# --- akcenty grup w stylu A (krytyk R01: jedna waga dla wszystkich; tu barwy grup i materiały) ---
for _id in ('guild', 'party', 'friends', 'mail'): I[_id]['grp'] = 'social'
ACC = dict(okno='#f0a836', social='#8fb4e6', akcja='#e5604c')
MAT_A = dict(inventory=dict(m='#d8bd92', s='#8a6240'), character=dict(m='#c2ccdc'), login=dict(m='#d6a46a', s='#7a4e2a'),
             guild=dict(m='#9fb6dc'), premium=dict(a='#7fd0ff', a2='#2f7ad8'), skills=dict(s='#7a64b0'),
             season=dict(m='#e08aa0'), mount=dict(m='#d8b48a', s='#6a4a30'), sprint=dict(m='#d8b48a', s='#6a4a30'),
             jump=dict(m='#a8d8f2'), auto=dict(m='#b8e6a0'), st_info=dict(m='#a8ccf0'), st_warn=dict(a='#f6a836'))
for _ic in I.values():
    g = _ic['grp']
    if g in ACC and 'a' not in _ic['a']: _ic['a'].setdefault('a', ACC[g])
    for k, v in MAT_A.get(_ic['id'], {}).items(): _ic['a'][k] = v

ORDER = ['inventory', 'skills', 'quests', 'map', 'character', 'guild', 'party', 'friends', 'mail', 'premium', 'season',
         'login', 'rankings', 'arena', 'menu', 'drawer', 'more', 'auto', 'pvp', 'mount', 'sprint', 'lure', 'target',
         'attack', 'jump', 'st_new', 'st_wait', 'st_locked', 'st_warn', 'st_info',
         'settings', 'chat'] + [k for k in I if k.startswith(('sk_', 'it_'))] + [
    k for k in I if k.startswith(('md_', 'crest_'))] + ['hunt', 'auto_potion', 'walk', 'guide', 'bloodmoon', 'achievements',
    'wardrobe', 'emotes', 'vip', 'whatsnew', 'layout'] + R02B

# --- palety ---
def mix(c, t, k):
    a = [int(c[i:i+2], 16) for i in (1, 3, 5)]; b = [int(t[i:i+2], 16) for i in (1, 3, 5)]
    return '#' + ''.join('%02x' % round(x + (y - x) * k) for x, y in zip(a, b))
A_PAL = dict(m=('#fbf3df', '#d9ceb4', '#9c917b'), s=('#a7a3a0', '#757170', '#47444a'),
             a=('#ffe08a', '#f0a836', '#b0661a'), a2=('#e79a35', '#b86c1c', '#7a420c'))
OUT_A, OUT_B, K_COL, KL = '#100c08', '#1a120c', '#2a2119', '#fff4d6'

def tone(c): return (mix(c, '#ffffff', .55), c, mix(c, '#000000', .38))
def pal_a(ic):
    out = dict(A_PAL)
    for r, c in ic['a'].items(): out[r] = tone(c)
    if 'a' in ic['a'] and 'a2' not in ic['a']: out['a2'] = tone(mix(ic['a']['a'], '#000000', .28))
    return out

def pal_b(ic):
    b = ic['b']; out = {}
    base = dict(m=b.get('m', '#c9d1de'), s=b.get('s', mix(b.get('m', '#c9d1de'), '#000000', 0.35)),
                a=b.get('a', '#f2b23a'), a2=b.get('a2', mix(b.get('a', '#f2b23a'), '#000000', 0.3)))
    for r, c in base.items():
        out[r] = (mix(c, '#ffffff', 0.45), c, mix(c, '#000000', 0.42))
    for r, c in ic['a'].items():  # R02: extra roles (rim, disc, green arrow) of the A palette
        out.setdefault(r, (mix(c, '#ffffff', 0.45), c, mix(c, '#000000', 0.42)))
    return out

def attrs(a):
    return ' '.join(f'{k.replace("_", "-")}="{f(v) if isinstance(v, (int, float)) else v}"' for k, v in a.items())

def render(ic, style, pre):
    """style A|B -> <g> markup (64x64) with ids prefixed by `pre`."""
    pal = pal_a(ic) if style == 'A' else pal_b(ic)
    OUT = OUT_A if style == 'A' else OUT_B
    OW = 5.0 if style == 'A' else 4.4
    defs, under, body = [], [], []
    for role, (c0, c1, c2) in pal.items():
        defs.append(f'<linearGradient id="{pre}g{role}" gradientUnits="userSpaceOnUse" x1="14" y1="6" x2="48" y2="60">'
                    f'<stop offset="0" stop-color="{c0}"/><stop offset=".5" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')
    for n, e in enumerate(ic['els']):
        t, a, sw, role = e['tag'], e['a'], e['sw'], e['role']
        if role in ('k', 'kl'):
            col = K_COL if role == 'k' else KL
            if sw:
                body.append(f'<{t} {attrs(a)} fill="none" stroke="{col}" stroke-width="{f(sw)}" stroke-linecap="round" stroke-linejoin="round" opacity="{1 if role=="k" else .75}"/>')
            else:
                body.append(f'<{t} {attrs(a)} fill="{col}" opacity="{1 if role=="k" else .55}"/>')
            continue
        if sw:
            under.append(f'<{t} {attrs(a)} fill="none" stroke="{OUT}" stroke-width="{f(sw + OW)}" stroke-linecap="round" stroke-linejoin="round"/>')
            body.append(f'<{t} {attrs(a)} fill="none" stroke="url(#{pre}g{role})" stroke-width="{f(sw)}" stroke-linecap="round" stroke-linejoin="round"/>')
            body.append(f'<{t} {attrs(a)} fill="none" stroke="#ffffff" stroke-opacity=".35" stroke-width="{f(sw*0.3)}" stroke-linecap="round" transform="translate(-.6 -.8)"/>' if 'transform' not in a else '')
            continue
        under.append(f'<{t} {attrs(a)} fill="{OUT}" stroke="{OUT}" stroke-width="{f(OW)}" stroke-linejoin="round"/>')
        cid = f'{pre}c{n}'
        defs.append(f'<clipPath id="{cid}"><{t} {attrs(a)}/></clipPath>')
        body.append(f'<{t} {attrs(a)} fill="url(#{pre}g{role})" stroke="{OUT}" stroke-width="1.3" stroke-linejoin="round"/>')
        hl = '#ffffff' if style == 'A' else '#ffffff'
        body.append(f'<g clip-path="url(#{cid})"><g transform="translate(1.3 1.5)"><{t} {attrs(a)} fill="none" stroke="{hl}" stroke-opacity="{.75 if style=="A" else .55}" stroke-width="2.2"/></g>'
                    f'<g transform="translate(-1.3 -1.5)"><{t} {attrs(a)} fill="none" stroke="#000" stroke-opacity=".38" stroke-width="2.6"/></g></g>')
    shadow = f'<g transform="translate(1.2 2)" opacity=".45">{"".join(under)}</g>'
    return f'<defs>{"".join(defs)}</defs>{shadow}{"".join(under)}{"".join(body)}'

def render_sil(ic, pre):
    m, cut = [], []
    for e in ic['els']:
        t, a, sw, role = e['tag'], e['a'], e['sw'], e['role']
        if role in ('k', 'kl'):
            if role == 'kl': continue
            cut.append(f'<{t} {attrs(a)} fill="{"none" if sw else "#000"}" stroke="{"#000" if sw else "none"}" stroke-width="{f(sw or 0)}" stroke-linecap="round"/>')
        elif sw:
            m.append(f'<{t} {attrs(a)} fill="none" stroke="#fff" stroke-width="{f(sw)}" stroke-linecap="round" stroke-linejoin="round"/>')
        else:
            m.append(f'<{t} {attrs(a)} fill="#fff" stroke="#000" stroke-width="1.4"/>')
    # the outer contour of overlaps stays white: draw a white underlay first
    under = ''.join(x.replace('stroke="#000" stroke-width="1.4"', 'stroke="#fff" stroke-width="1.4"') for x in m)
    return (f'<defs><mask id="{pre}m" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64"><rect width="64" height="64" fill="#000"/>'
            f'{under}{"".join(m)}{"".join(cut)}</mask></defs><rect width="64" height="64" fill="#fff" mask="url(#{pre}m)"/>')

def wrap(inner, size=128):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 64 64">{inner}</svg>\n'

ZETON_A = ('<defs><linearGradient id="zi" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5a6170"/><stop offset=".45" stop-color="#2e3440"/><stop offset="1" stop-color="#171a21"/></linearGradient>'
           '<radialGradient id="zc" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#3a4150"/><stop offset="1" stop-color="#141821"/></radialGradient>'
           '<radialGradient id="zr" cx=".35" cy=".35" r=".6"><stop offset="0" stop-color="#ffe2a0"/><stop offset=".55" stop-color="#b98a4a"/><stop offset="1" stop-color="#3a2a12"/></radialGradient></defs>'
           '<rect x="1" y="1" width="62" height="62" rx="11" fill="#0a0c10"/>'
           '<rect x="2.5" y="2.5" width="59" height="59" rx="10" fill="url(#zi)" stroke="#b98a4a" stroke-width="1.6"/>'
           '<rect x="7" y="7" width="50" height="50" rx="7" fill="url(#zc)" stroke="#07090d" stroke-width="1.5"/>'
           '<path d="M8 14 Q8 8 14 8 L50 8" fill="none" stroke="#ffffff" stroke-opacity=".12" stroke-width="1.5"/>'
           + ''.join(f'<circle cx="{x}" cy="{y}" r="1.9" fill="url(#zr)"/>' for x, y in ((6, 6), (58, 6), (6, 58), (58, 58))))

if __name__ == '__main__':
    js = {}
    for id in ORDER:
        ic = I[id]
        for st in 'AB':
            open(f'{HERE}/svg/{st}/{id}.svg', 'w').write(wrap(render(ic, st, f'{id}{st}')))
        open(f'{HERE}/svg/sylwetka/{id}.svg', 'w').write(wrap(render_sil(ic, f'{id}S')))
        js[id] = [ic['nazwa'], ic['grp']]
    open(f'{HERE}/svg/zeton_A.svg', 'w').write(wrap(ZETON_A))
    open(f'{HERE}/ikony.js', 'w').write('window.IKONY=' + json.dumps([[k] + js[k] for k in ORDER], ensure_ascii=False) + ';\n')
    print(len(ORDER), 'ikon')
