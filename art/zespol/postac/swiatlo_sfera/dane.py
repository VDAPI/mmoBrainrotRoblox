"""The Star Sphere (postac.swiatlo_sfera, worn light light_sfera): the numbers shared by build.py, widoki.py and WPISY.md.

Game frame of a piece: x right, y up, z back (the front is -z). Every ring is a piece of its own at the same place with
motion "hover": it turns about its own level axis (`yaw`) by `sway` * sin(...), so it stops at both ends of the swing.
With sway = 180 (a whole turn there and back) or 90 (axis at right angles to that plane) both ends are the same plane, which
is how the rings meet every five seconds with no new code in Logic/LightMotion.
"""
import math

import numpy as np

AT = (2.4, 2.3, -0.3)          # from the root's centre, over the right shoulder
EVERY, HOLD = 5.0, 1.2          # the beat: the seed flares while the rings lie in one plane
PERIOD = 2 * EVERY
PHASE = 0.25 - HOLD / 2 / PERIOD  # the end of the swing falls on the top of the flare
FOLLOW, BOB, BOB_PERIOD = 0.1, 0.07, 4.4
BEARING, RISE = 14.0, 35.0      # where the common plane faces (v1): back at the player's camera, a little outwards
SEED, CORE, DEEP = "#FFD08A", "#FFF0CC", "#D9802B"  # the rays, the grain, the deep side of the rays

SQUARE = 90 + BEARING           # yaw of a level axis at right angles to it

# r = mean radius, t = thickness along the radius, w = width of the band, seg = sides, tone = which brass
VERSIONS = {
    "v1a": dict(
        name="trzy obręcze",
        rings=[dict(r=0.595, t=0.11, w=0.12, seg=30, yaw=SQUARE, sway=90, tone="mosiadz", rivets=8),
               dict(r=0.425, t=0.09, w=0.12, seg=26, yaw=SQUARE + 38, sway=-180, tone="braz", rivets=6, wire=True),
               dict(r=0.270, t=0.075, w=0.11, seg=20, yaw=SQUARE - 38, sway=180, tone="zloto", rivets=0)],
        seed=dict(r=0.10, spike=0.185)),
    "v1b": dict(
        name="tarcza, pas i strzała",
        rings=[dict(r=0.575, t=0.15, w=0.05, seg=30, yaw=SQUARE, sway=90, tone="mosiadz", rivets=8, arrow=True),
               dict(r=0.430, t=0.05, w=0.24, seg=26, yaw=SQUARE + 38, sway=-180, tone="braz", rivets=6, wire=True),
               dict(r=0.250, t=0.10, w=0.05, seg=20, yaw=SQUARE - 38, sway=180, tone="zloto", rivets=0)],
        seed=dict(r=0.10, spike=0.17)),
}


# v2+: the dial (ring 1) turns about an axis close to its own normal, so from the player's camera it is an open circle at
# every moment and the other two rings cross inside it
LEAN = dict(plane=(10.0, 17.0))
VERSIONS["v2"] = dict(
    LEAN, name="tarcza gwiazd, pas i obręcz",
    rings=[dict(r=0.612, t=0.13, w=0.055, seg=32, yaw=10, sway=180, tone="mosiadz", rivets=0, stars=9, orbit=0.026, tips=True),
           dict(r=0.462, t=0.065, w=0.15, seg=28, yaw=100 + 22, sway=-180, tone="braz", rivets=6, wire=True),
           dict(r=0.290, t=0.07, w=0.085, seg=22, yaw=100 - 40, sway=180, tone="zloto", rivets=0)],
    seed=dict(r=0.095, spike=0.2, short=0.135), zar="#F0A850",
    halos=[dict(texture="glow", size=1.35, color="#F2A650", alpha=0.62, toward=-0.75, flare=0.3)])

# v3: the same places and motion; a round grain with rays, the wire and the crack of the belt made anew, a smoother dial
VERSIONS["v3"] = dict(VERSIONS["v2"], seed=dict(r=0.078, spike=0.186, short=0.132))
VERSIONS["v3"]["rings"] = [dict(VERSIONS["v2"]["rings"][0], seg=40), *VERSIONS["v2"]["rings"][1:]]


def plane(spec):
    b, r = (math.radians(v) for v in spec.get("plane", (BEARING, RISE)))
    return np.array([math.sin(b) * math.cos(r), math.sin(r), math.cos(b) * math.cos(r)])


def rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array({"x": ((1, 0, 0), (0, c, -s), (0, s, c)), "y": ((c, 0, s), (0, 1, 0), (-s, 0, c)),
                     "z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis])


def frame(ring, normal):
    """The ring's own axes (columns: across, along, its normal) in its piece, so that at an end of the swing it lies in
    the plane they all meet in (`normal`). Its first column is the piece's turning axis where that lies in the plane (the pivots sit there)."""
    n = rot("z", -ring["sway"]) @ rot("y", -ring["yaw"]) @ normal
    x = np.array([0, 0, 1.0]) - n * n[2]
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(n, x), n], 1)


def motion(ring=None):
    m = dict(kind="hover", at=list(AT), period=PERIOD, phase=round(PHASE, 4), bob=BOB, bobPeriod=BOB_PERIOD, follow=FOLLOW,
             beat=dict(every=EVERY, hold=HOLD, glow=1))
    if ring:
        m.update(yaw=ring["yaw"], sway=ring["sway"])
    return m


def at(m, t, vx=0.0, vz=0.0):
    """Logic/LightMotion.at for "hover" without `tilt` (checked against the game's own function by ruch.luau): x, y, z,
    pitch, yaw, roll; `vx`, `vz` the run in the character's frame, 1 = a full run."""
    phase = m["phase"]
    p = m["at"]
    y = p[1] + m["bob"] * math.sin(math.tau * (t / m["bobPeriod"] + phase))
    wave = math.sin(math.tau * (t / m["period"] + phase))
    f = m["follow"]
    return p[0] - vx * f, y, p[2] - vz * f, 0.0, math.radians(m.get("yaw", 0)), math.radians(m.get("sway", 0)) * wave


def glow(m, t):
    u = t % m["beat"]["every"]
    return math.sin(math.pi * u / m["beat"]["hold"]) ** 2 if u < m["beat"]["hold"] else 0.0
