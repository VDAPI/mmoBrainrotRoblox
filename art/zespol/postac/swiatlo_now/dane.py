"""The numbers of the Silver Crescent (studs, degrees) and its motion; no bpy.

The moon is a crescent bent round the wearer: its belly hangs behind the small of the back, the horns come up and forward
on both sides of the shoulders. Its frame (`__ref`) is the lowest point of the belly: there the bells hang, so whatever
the moon does the hook does not leave them. Local axes as in Blender: x left hand of the wearer, y back, z up.
"""
import math

LIMB = "#BCCDF4"  # the lit limb, always on (Neon)
GLOW = "#EEF3FF"  # the flash (Neon)
DIM = "#7F8DB4"  # the limb beside a scratch (Neon)
FLASH_AT = 0.575  # its place, share of the arc
SOFT = 0.5  # transparency of the flash's soft edge
LIGHT = "#E0E4EC"

# R: outer radius; belly: its width; horn: degrees from the belly to a tip; turn: the whole crescent rolled in its own
# plane (+ = the horn over the left shoulder goes up); lean: its top tipped to the wearer; wrap: studs the sides come
# forward; thick: half the thickness of the silver
# hook: degrees along the arc from its lowest point to the ring of the bells; low: where the lowest point is (x, y, z of the
# game's root frame); mirror: the long horn over the right shoulder (the wardrobe looks from there)
# v1-v3 are in the history (commit 4b7a5625e and before)
VARIANTS = {
    # v4: v3 a quarter of a stud farther back, rolled 8 degrees down (the long horn clear of the Iron Lord's helmet)
    "v4": dict(R=2.0, belly=0.64, horn=120, turn=23, lean=16, wrap=0.12, thick=0.07, seg=29, low=(0.0, -0.55, 2.87), hook=-54,
               broken=True, crack=0.8, kink=0.03, lamp=(1.6, 0.8, 1.6), mirror=True),
}

SWAY, PERIOD, BOB, BOB_PERIOD, FOLLOW, TILT = 4.0, 7.0, 0.1, 4.6, 0.25, 3
INWARD, INWARD_TILT = 0.08, 1  # the most of FOLLOW and of the tilt that goes towards the body (a run backwards)
BELL = dict(period=2.3, angle=9, tilt=14, inward_tilt=4)
FLASH = dict(every=5, hold=1.1, glow=1.0)
GROW = 0.35  # CosmeticLights.FLARE
# deep scratches that cross the lit limb, which is cut and dim there: place (share of the arc) -> how far along the arc it
# leans over the whole width, and from where to where across it goes
CUTS = {0.235: (0.062, 0.03, 0.80), 0.478: (-0.050, 0.10, 0.93), 0.662: (0.072, 0.0, 0.66)}


def bent(c, phi, rho):
    """The bent plane the crescent is cut from: degrees from its lowest point and radius -> x, y, z (Blender) from there."""
    a, lean, R = math.radians(phi), math.radians(c["lean"]), c["R"]
    x, up = rho * math.sin(a), R - rho * math.cos(a)
    return x, -(up * math.sin(lean) + c["wrap"] * (x / R) ** 2), up * math.cos(lean)


for _c in VARIANTS.values():
    if "low" in _c:
        _x, _y, _z = bent(_c, _c["hook"], _c["R"])
        _c["at"] = (round(_c["low"][0] + (_x if _c.get("mirror") else -_x), 2), round(_c["low"][1] + _z, 2), round(_c["low"][2] + _y, 2))


def radius_in(c, phi):
    """The inner edge at `phi` degrees from the belly's middle (two circles, the inner one pushed to the opening)."""
    R, t = c["R"], c["belly"]
    e = t * (2 * R - t) / (2 * (R - t) - 2 * R * math.cos(math.radians(c["horn"])))
    r, a = R - t + e, math.radians(phi)
    return min(R, -e * math.cos(a) + math.sqrt(r * r - (e * math.sin(a)) ** 2))


def flash(t):
    """Logic/LightMotion.glow of the moon."""
    u = t % FLASH["every"]
    return FLASH["glow"] * math.sin(math.pi * u / FLASH["hold"]) ** 2 if u < FLASH["hold"] else 0.0


def _drag(mx, mz, x, z, whole, limit):
    """LightMotion.drag: at most `limit` of `whole` of what pushes the piece towards the body."""
    ix, iz = mx if mx * x > 0 else 0, mz if mz * z > 0 else 0
    size = math.hypot(ix, iz)
    keep = limit / whole / size if size > limit / whole else 1
    return mx * keep if ix else mx, mz * keep if iz else mz


def _move(c, vx, vz, tilt, inward_tilt, sign):
    v = math.hypot(vx, vz)
    if v > 1:
        vx, vz = vx / v, vz / v
    x, _, z = c["at"]
    fx, fz = _drag(vx, vz, x, z, FOLLOW, INWARD)
    lx, lz = _drag(vx, vz, x, z, tilt, inward_tilt)
    k = math.radians(tilt)
    return -fx * FOLLOW, -fz * FOLLOW, -sign * lz * k, sign * lx * k


def moon(c, t, vx=0.0, vz=0.0, waves=None):
    """Logic/LightMotion.at of the moon (hover): x, y, z, pitch, yaw, roll; vx, vz = shares of a full run, z back.
    `waves` = (bob, sway) from -1 to 1 in place of those at `t` (the gap test takes the ends of both)."""
    x, y, z = c["at"]
    bob, sway = waves or (math.sin(math.tau * t / BOB_PERIOD), math.sin(math.tau * t / PERIOD))
    dx, dz, p, r = _move(c, vx, vz, TILT, INWARD_TILT, 1)
    return x + dx, y + BOB * bob, z + dz, p, 0.0, math.radians(SWAY) * sway + r


def bells(c, t, vx=0.0, vz=0.0, waves=None):
    """The bells (swing) from the same point, with the same rise and fall. `waves` = (bob, sideways, forwards)."""
    x, y, z = c["at"]
    a = math.radians(BELL["angle"])
    bob, side, fore = waves or (math.sin(math.tau * t / BOB_PERIOD), math.sin(math.tau * t / BELL["period"]),
                                math.sin(math.tau * t / (BELL["period"] * 1.37)))
    dx, dz, p, r = _move(c, vx, vz, BELL["tilt"], BELL["inward_tilt"], -1)
    return x + dx, y + BOB * bob, z + dz, p + a * 0.45 * fore, 0.0, a * side + r
