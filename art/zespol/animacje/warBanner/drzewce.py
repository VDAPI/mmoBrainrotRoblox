"""Pose helper of animacje.warBanner: hands on an upright pole. The banner's shaft and the sword share the fist's axis, so the blade
stands along the shaft, point up. shieldWall/mur.py solves body, sword, shield and feet; it wants the MIDDLE of the shield, here a key
says where the left HAND is and how the board lies on it.

grip(hand, yaw)            the left fist round an upright pole: the board lies level, its face `yaw` degrees left of forward
board(hand, el, yaw, up)   the left hand anywhere, the board's face and its long side given
sword goes into "arm" as usual: ((x, y, z), 88, yaw)."""
import math
import sys

sys.path.insert(0, "art/zespol/animacje/shieldWall")
from mur import solve  # noqa: E402,F401
import kin  # noqa: E402


def board(hand, el, yaw, up):
    n = kin.direction(el, yaw)
    k = sum(a * b for a, b in zip(n, up))
    u = [b - k * a for a, b in zip(n, up)]
    s = math.sqrt(sum(a * a for a in u))
    u = [a / s for a in u]
    return tuple(h + .32 * a + .55 * b for h, a, b in zip(hand, n, u)), el, yaw, tuple(u)


def grip(hand, yaw):
    n = kin.direction(0, yaw)
    return board(hand, 0, yaw, (n[2], 0, -n[0]))
