"""The numbers of the Silver Crescent (studs, degrees) and its motion; no bpy.

The moon is a crescent bent round the wearer: its belly hangs behind the small of the back, the horns come up and forward
on both sides of the shoulders. Its frame (`__ref`) is the lowest point of the belly: there the bells hang, so whatever
the moon does the hook does not leave them. Local axes as in Blender: x left hand of the wearer, y back, z up.
"""
import math

LIMB = "#BCCDF4"  # the lit limb, always on (Neon)
GLOW = "#FFFFFF"  # the flash (Neon)
LIGHT = "#D8E0F8"

# R: outer radius; belly: its width; horn: degrees from the belly to a tip; turn: the whole crescent rolled in its own
# plane (+ = the horn over the left shoulder goes up); lean: its top tipped to the wearer; wrap: studs the sides come
# forward; thick: half the thickness of the silver
VARIANTS = {
    # a: even, broad, a lunula lying across the back
    "a": dict(R=2.05, belly=0.62, horn=108, turn=0, lean=24, wrap=0.35, thick=0.085, seg=28, at=(0.0, -0.35, 2.35),
              broken=False),
    # b: a real young moon, rolled over; one horn broken off and riveted back
    "b": dict(R=2.0, belly=0.66, horn=128, turn=24, lean=26, wrap=0.3, thick=0.085, seg=28, at=(0.0, -0.35, 2.35),
              broken=True),
    # v2: b slimmer in the metal, straighter up and farther from the capes and the heels, the mended horn set askew
    "v2": dict(R=2.0, belly=0.64, horn=128, turn=24, lean=19, wrap=0.3, thick=0.07, seg=29, at=(0.0, 0.0, 2.8),
               broken=True, kink=0.05, lamp=(0, 1.6, 1.6)),
    # v3: lower and nearer, so that from the front the horns rise from the shoulders and not from the head; the bells hang
    # (mirrored: the wardrobe looks from the wearer's right, there the long horn stands clear of the head) under the short horn, clear of capes and heels. `hook` = degrees along the arc, `low` = where the belly's lowest point is
    "v3": dict(R=2.0, belly=0.64, horn=120, turn=31, lean=16, wrap=0.12, thick=0.07, seg=29, low=(0.0, -0.55, 2.62), hook=-54,
               broken=True, kink=0.05, lamp=(1.6, 0.8, 1.6), side_bells=True,
               mirror=True),
}

SWAY, PERIOD, BOB, BOB_PERIOD, FOLLOW, TILT = 4.0, 7.0, 0.1, 4.6, 0.25, 3
BELL = dict(period=2.3, angle=9, tilt=14)
STEPS = 4  # places of the flash that runs from horn to horn
FLASH = dict(every=0.6, of=10, hold=0.56, glow=1.0)  # one segment after another, once in six seconds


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


def flash(i, t):
    """Logic/LightMotion.glow of segment i (0..3)."""
    ev, of, hold = FLASH["every"], FLASH["of"], FLASH["hold"]
    u = t % ev
    return FLASH["glow"] * math.sin(math.pi * u / hold) ** 2 if int(t // ev) % of == i and u < hold else 0.0


def _move(vx, vz, follow, tilt, sign):
    v = math.hypot(vx, vz)
    if v > 1:
        vx, vz = vx / v, vz / v
    k = math.radians(tilt)
    return -vx * follow, -vz * follow, -sign * vz * k, sign * vx * k


def moon(c, t, vx=0.0, vz=0.0):
    """Logic/LightMotion.at of the moon (hover): x, y, z, pitch, yaw, roll; vx, vz = shares of a full run, z back."""
    x, y, z = c["at"]
    dx, dz, p, r = _move(vx, vz, FOLLOW, TILT, 1)
    return (x + dx, y + BOB * math.sin(math.tau * t / BOB_PERIOD), z + dz, p, 0.0,
            math.radians(SWAY) * math.sin(math.tau * t / PERIOD) + r)


def bells(c, t, vx=0.0, vz=0.0):
    """The bells (swing) from the same point, with the same rise and fall."""
    x, y, z = c["at"]
    a = math.radians(BELL["angle"])
    dx, dz, p, r = _move(vx, vz, FOLLOW, BELL["tilt"], -1)
    return (x + dx, y + BOB * math.sin(math.tau * t / BOB_PERIOD), z + dz,
            p + a * 0.45 * math.sin(math.tau * t / (BELL["period"] * 1.37)), 0.0, a * math.sin(math.tau * t / BELL["period"]) + r)
