"""The woman's body ("postac.cialo_k"): body B (cialo_b.py) under one warp of space, so everything made for body B comes along.

Owner 2026-12-25: a man / woman switch in the creator. The bones, their heights and every animation stay body B's; only the widths,
the depths and the shoulder, elbow and wrist pivots' x change. The same warp moves a mesh of body B, its cage and an outfit
(each vertex by the parts it is skinned to), so an outfit is not modelled twice: in Roblox its layers follow the body's
cage by themselves, and the warp shows here what comes out and moves the rigid pieces and the stand-ins.

    warp = Warp("k2");  warp.point("UpperTorso", p) -> Vector;  warp.mesh(object, part=None);  warp.joints() -> pivots

Not a pin-up: narrower shoulders and a waist, soft hips, one modest soft chest under the shirt, slim limbs, smaller
hands and boots. Blender axes like cialo_b: +Z up, the figure faces -Y.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402,F401,I001
from mathutils import Vector  # noqa: E402

import cialo_b as B  # noqa: E402


def table(rows, z):
    """Smooth between (z, value) rows (z upward), flat past the ends."""
    if z <= rows[0][0]:
        return rows[0][1]
    for (z0, a), (z1, b) in zip(rows, rows[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            t = t * t * (3 - 2 * t)
            return a + (b - a) * t
    return rows[-1][1]


# width / depth: of the torso by height; chest: how far the front comes out; arms (shoulder, elbow, wrist): how far the
# pivots move in; arm / hand / leg / calf / boot: thickness; hip: the leg pivots' x
SHAPES = {
    "k1": dict(width=[(-0.2, 1.0), (0.1, 1.0), (0.30, 0.96), (0.52, 0.89), (0.74, 0.86), (1.0, 0.885), (1.30, 0.905),
                      (1.50, 0.91), (1.75, 0.89), (1.95, 0.88)],
               depth=[(-0.2, 1.0), (0.1, 0.98), (0.52, 0.91), (0.74, 0.89), (1.3, 0.91), (1.95, 0.88)],
               chest=0.030, arms=(0.075, 0.045, 0.02), arm=0.90, hand=0.90, leg=0.97, calf=0.92, boot=0.93, hip=0.335),
    "k2": dict(width=[(-0.2, 1.0), (0.08, 1.02), (0.28, 0.98), (0.52, 0.855), (0.74, 0.80), (1.0, 0.835), (1.30, 0.865),
                      (1.50, 0.87), (1.75, 0.85), (1.95, 0.84)],
               depth=[(-0.2, 1.0), (0.1, 0.99), (0.52, 0.87), (0.74, 0.84), (1.3, 0.87), (1.95, 0.84)],
               chest=0.055, arms=(0.110, 0.065, 0.03), arm=0.85, hand=0.86, leg=0.95, calf=0.88, boot=0.90, hip=0.332),
    "k3": dict(width=[(-0.2, 1.0), (0.06, 1.05), (0.26, 1.00), (0.50, 0.82), (0.74, 0.74), (1.0, 0.785), (1.30, 0.825),
                      (1.50, 0.83), (1.75, 0.81), (1.95, 0.80)],
               depth=[(-0.2, 1.02), (0.1, 1.02), (0.52, 0.85), (0.74, 0.80), (1.3, 0.84), (1.95, 0.80)],
               chest=0.080, arms=(0.145, 0.085, 0.04), arm=0.80, hand=0.82, leg=0.95, calf=0.84, boot=0.86, hip=0.335),
}
HIP, ANKLE_Y = B.JOINTS["LeftHip"][0], 0.0
LEG_R = 0.27  # inside this distance of the leg's axis the leg is slimmed round it; from there to x = 0 (a skirt's seam) it evens out


class Warp:
    def __init__(self, shape="k2"):
        self.s = SHAPES[shape]
        ax = [B.JOINTS["Left" + j] for j in ("Shoulder", "Elbow", "Wrist")]
        self.axis = [(z, x) for x, _, z in reversed(ax)]  # upward
        self.shift = [(z, d) for (_, _, z), d in reversed(list(zip(ax, self.s["arms"])))]

    def torso(self, p):
        s = self.s
        x, y = p.x * table(s["width"], p.z), p.y * table(s["depth"], p.z)
        if p.y < 0:
            up = (p.z - 1.17) / (0.20 if p.z > 1.17 else 0.17)
            side = max(0.0, 1 - (p.x / 0.72) ** 2)
            y -= s["chest"] * math.exp(-up * up) * side * min(1.0, -p.y / 0.25)
        return Vector((x, y, p.z))

    def arm(self, p, k):
        side = 1 if p.x >= 0 else -1
        ax = table(self.axis, p.z)
        x = ax - table(self.shift, p.z) + (abs(p.x) - ax) * k
        return Vector((side * x, p.y * k, p.z))

    def leg(self, p, k):
        side = 1 if p.x >= 0 else -1
        hip, d = self.s["hip"], abs(p.x) - HIP
        if d >= -LEG_R:
            x = hip + d * k
        else:
            x = (hip - LEG_R * k) * abs(p.x) / (HIP - LEG_R)
        return Vector((side * x, p.y * k, p.z))

    def point(self, part, p):
        s = self.s
        if part.endswith(("UpperArm", "LowerArm")):
            return self.arm(p, s["arm"])
        if part.endswith("Hand"):
            return self.arm(p, s["hand"])
        if part.endswith("UpperLeg"):
            return self.leg(p, table([(-1.0, (s["leg"] + s["calf"]) / 2), (-0.3, s["leg"])], p.z))
        if part.endswith("LowerLeg"):
            return self.leg(p, table([(-1.95, s["boot"]), (-1.4, s["calf"]), (-1.0, (s["leg"] + s["calf"]) / 2)], p.z))
        if part.endswith("Foot"):
            return self.leg(p, s["boot"])
        if part == "Head":
            return p.copy()
        return self.torso(p)

    def joints(self):
        """Body B's pivots on this body."""
        out = {}
        for name, at in B.JOINTS.items():
            p = Vector(at)
            if name.endswith(("Shoulder", "Elbow", "Wrist")):
                out[name] = self.arm(p, 1.0)
            elif name.endswith(("Hip", "Knee", "Ankle")):
                out[name] = Vector((math.copysign(self.s["hip"], p.x), p.y, p.z))
            else:
                out[name] = p
        return out

    def mesh(self, ob, part=None):
        """Moves a mesh in body B's space: all of it with `part`, else each vertex by its skin weights."""
        names = {g.index: g.name for g in ob.vertex_groups}
        m, inv = ob.matrix_world.copy(), ob.matrix_world.inverted()
        for v in ob.data.vertices:
            p = m @ v.co
            w = [(part, 1.0)] if part else [(names[g.group], g.weight) for g in v.groups if g.weight > 0]
            total = sum(k for _, k in w)
            if total <= 0:
                continue
            v.co = inv @ (sum((self.point(n, p) * k for n, k in w), Vector()) / total)
        ob.data.update()


def build(templates, shape="k2"):
    """Body B in the current scene, warped (rest pose; the armature stays body B's: for renders at rest)."""
    body = B.build(templates)
    warp = Warp(shape)
    for part, ob in body.parts.items():
        warp.mesh(ob, part)
    return body, warp
