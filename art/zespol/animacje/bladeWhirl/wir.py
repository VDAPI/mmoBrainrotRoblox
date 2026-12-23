"""Whirls (bladeWhirl): kin.py solves in the world frame, a spinning body needs the BODY frame. A key says how many
whole-or-part degrees the body has already turned (`turn`); hands, blade and feet are solved as if it had not, then
the turn is added to the root's yaw. Arms: both hands on the hilt from cleave/dwie.py, key after key.

    python3 art/zespol/animacje/bladeWhirl/wir.py art/zespol/animacje/bladeWhirl/v1a.spec.py OUT.luau

SPEC: HEADER, META, FLAT (how much the blade lies flat, see arms), keys(waves) -> [(t, name, turn, root(pitch, yaw, roll, lift), waist(x, y), (grip, el, yaw[, seed, keep]),
rAnk, lAnk, neck or None)]; neck None = the face looks at the target. The motion is `smooth`, no key has an ease.
Written: the 3-wave keys, the 4-wave keys, and both without legs for the walking cast (castMove)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.getcwd(), "tools/anim/film"), os.path.join(HERE, "../cleave")]
import dwie  # noqa: E402
import kin  # noqa: E402


CAMERA = (-.25, .5, .83)  # towards the camera behind the player


def arms(body, target, el, yaw, seed=None, keep=6e-6, flat=.6, side=(0, 1, 0)):
    """dwie.arms plus `flat`: how much the blade wants to show its broad side to `side`: up in the turns (edge
    first in the cut), to the player's camera (CAMERA) once it brakes."""
    r = kin.chain(body, ["rShoulder", "rElbow", "rWrist"])
    l = kin.chain(body, ["lShoulder", "lElbow", "lWrist"])
    want = kin.direction(el, yaw)

    def cost(p):
        m = r([p[:3], [p[3]], [p[4], 0, p[5]]])
        n = l([p[6:9], [p[9]], [p[10], 0, p[11]]])
        g, d = kin.ap(m, (.96, -.16, -.01)), kin.ap(m, (0, 0, -1), 0)
        h = kin.ap(n, (-.96, -.16, -.01))
        c = .5 * kin.d2(g, target) + 4 * kin.d2(d, want) + 4 * kin.d2(h, [g[i] - dwie.BOTH * d[i] for i in range(3)])
        c += flat * (1 - sum(m[i][0] * side[i] for i in range(3)) ** 2)
        return c + (keep * kin.d2(p, seed) if seed else 1e-6 * sum(x * x for x in p))

    starts = [seed] if seed else [dwie.SEED, [60, 30, 0, 60, -40, 0, 60, 0, 10, 80, 0, 0],
                                  [20, 60, 0, 60, -40, 0, 20, 0, 0, 90, 0, 0], [60, 0, 60, 60, 0, 40, 60, 0, 0, 60, 0, 0],
                                  [60, 40, 40, 80, -20, 50, 60, 0, 20, 40, 0, 0], [80, 60, 60, 60, 0, 50, 60, -30, 0, 40, 0, 0]]
    x, _ = min((kin.descend(cost, list(st), dwie.LIM * 2, (16, 8, 4, 2, 1, .5, .25)) for st in starts),
               key=lambda q: q[1])
    return x


def solve(raw, hit, flat):
    at = next(i for i, k in enumerate(raw) if abs(k[0] - hit) < 1e-6)
    last = max(i for i, k in enumerate(raw) if k[1].startswith("WAVE"))
    bodies = [{"root": list(k[3]), "waist": [*k[4], 0]} for k in raw]
    sol = {}
    for order in (range(at, len(raw)), range(at - 1, -1, -1)):
        for i in order:
            near = sol.get(i - 1) if i > at else sol.get(i + 1)
            a = raw[i][5]
            sol[i] = arms(bodies[i], *a[:3], *(a[3:] or (near,)), flat=0 if len(a) > 3 else flat,
                          side=CAMERA if i > last else (0, 1, 0))
    out = []
    for i, (t, name, turn, _, _, a, r, l, neck) in enumerate(raw):
        x, pose = sol[i], bodies[i]
        pose.update(rShoulder=x[:3], rElbow=[x[3], 0, 0], rWrist=[x[4], 0, x[5]],
                    lShoulder=x[6:9], lElbow=[x[9], 0, 0], lWrist=[x[10], 0, x[11]])
        if neck:
            pose["neck"] = [*neck, 0]
        p = kin.solve(f"{t:.2f} {name}", {"pose": pose, "rAnk": r, "lAnk": l}, "forward", "r", False)
        d, el, yaw = kin.aim(p)
        g = kin.grip(p)
        gap = kin.d2(kin.grip(p, "l"), [g[j] - .38 * d[j] for j in range(3)]) ** .5
        off = kin.d2(g, a[0]) ** .5
        if gap > .08 or off > .2 or abs(el - a[1]) > 5 or abs(yaw - a[2]) > 6:
            print(f"  .. left hand {gap:.2f} off the hilt, grip {off:.2f} off, aim {el - a[1]:.0f}/{yaw - a[2]:.0f} off")
        p["root"][1] += turn
        out.append((t, name, None, p))
    return out


def main(spec_path, out_path):
    spec = {"__file__": spec_path}
    exec(compile(open(spec_path).read(), spec_path, "exec"), spec)
    lua = "--!strict\n" + "".join(f"-- {ln}\n" for ln in spec["HEADER"].strip().splitlines()) + "\n"
    for w in (3, 4):
        print("==", w, "waves")
        lua += f"local WAVES_{w} = {kin.keys_lua(solve(spec['keys'](w), spec['META']['hit'], spec['FLAT']), '')}\n\n"
    lua += """-- the walking cast (castMove): arms, waist and turns only, the default animation walks the legs
local function walking(keys: { any }): { any }
	local out = {}
	for i, key in keys do
		local pose = table.clone(key.pose)
		pose.rHip, pose.lHip, pose.rKnee, pose.lKnee = nil, nil, nil, nil
		local root, waist = key.pose.root, key.pose.waist
		pose.root = { 0, root[2], 0, 0 }
		pose.waist = { waist[1] + root[1], waist[2], waist[3] } -- the lean moves to the waist: the blade stays level
		out[i] = { t = key.t, pose = pose }
	end
	return out
end

return {
	keys = WAVES_3,
"""
    lua += "".join(f"\t{kin.field(k, v)},\n" for k, v in spec["META"].items())
    a, b = spec["META"]["trail"]
    long = f"trail = {{ from = {kin.num(a)}, to = {kin.num(b + .2)} }}"
    lua += f"""	variants = {{
		{{ hits = 4, move = true, keys = walking(WAVES_4), {long} }},
		{{ hits = 4, keys = WAVES_4, {long} }},
		{{ move = true, keys = walking(WAVES_3) }},
		{{ weapon = "slash2h", keys = WAVES_3 }},
	}},
}}
"""
    open(out_path, "w").write(lua)
    print("->", out_path)


main(*sys.argv[1:3])
