# Ice ornaments for the unique items (transparent sprites): spiky fan, icicle row, single shard, star, pale crown spires.
import sys
from lib import *


def run(name, f, **k):
    reset(11)
    f(crystal('ice', '#2E8CCB', '#EFFCFF', glow=.42, trans=.25, er=.03))
    render(name, spp=24, res=384, warm=(1, .95, .88), **k)


def fan(m):
    for a, l, r in ((90, 1.3, .17), (62, 1., .13), (120, .95, .13), (38, .7, .1), (145, .66, .1), (78, .75, .1), (106, .7, .09)):
        q = math.radians(a)
        gem('g', m, (math.cos(q) * .05, rng.uniform(-.1, .1), 0), (math.cos(q), rng.uniform(-.25, 0), math.sin(q)), l, r, 5, .6)


def icicles(m):
    for i, l in enumerate((.35, .6, .42, .85, .5, .7, .33)):
        cone('c', m, (i * .17, 0, 0), (i * .17 + .01, 0, -l), .075, m=7)


def star(m):
    for i in range(12):
        q = i * math.pi / 6 + math.pi / 2
        gem('s', m, (0, 0, 0), (math.cos(q), -.08, math.sin(q)), 1. if i % 3 == 0 else (.55 if i % 3 else .7), .11 if i % 3 == 0 else .07, 4, .8, twist=.3)
    gem('c', m, (0, -.12, 0), (0, 0, 1), .3, .2, 6, .7)
    gem('c', m, (0, -.12, 0), (0, 0, -1), .3, .2, 6, .7)


def shard(m):
    gem('g', m, (0, 0, 0), (0, 0, 1), 1., .22, 6, .5)
    gem('g', m, (0, 0, 0), (0, 0, -1), .6, .22, 6, .7)


def spires(m):
    for i, l in enumerate((.45, .7, 1., .75, .5)):
        x = (i - 2) * .3
        gem('g', m, (x, .08 * abs(i - 2), 0), (x * .22, -.05, 1), l, .11, 5, .7)


def chain(_):
    iron = pbr('iron', '#8A8494', rough=.35, metal=.85, mottle=(9, .4), bump=(24, .3), edge=('#F0E8FF', .8, .02))
    n = 15
    for i in range(n):
        t = i / (n - 1)
        c = np.array([(t - .5) * 2, 0, .75 * (2 * t - 1) ** 2])
        d = norm(np.array([2., 0, 3. * (2 * t - 1)]))
        s = np.array([-d[2], 0, d[0]]) if i % 2 else np.array([0, 1., 0])
        s = norm(s + np.array([0, .35, 0]) * (i % 2) + np.array([-d[2], 0, d[0]]) * .3 * (1 - i % 2))
        a = np.linspace(0, 2 * np.pi, 13)[:-1]
        tube('l', iron, [c + d * math.cos(q) * .13 + s * math.sin(q) * .075 for q in a], .03, closed=True, n=48, m=10)


for k, f in dict(sp_chain=chain, sp_fan=fan, sp_icicles=icicles, sp_star=star, sp_shard=shard, sp_spires=spires).items():
    if len(sys.argv) < 2 or k in sys.argv[1:]:
        run(k, f)
