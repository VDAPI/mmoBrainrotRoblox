"""The held aim of the heartseeker specs, on top of ../drawBead/muszka.py: a loop that lives and never jumps.

The rows hold the full draw once (t = 0.5). beat() adds the rest of the loop: the very same angles at 0.6 and 0.8 and one
heartbeat between them (0.7): the chest opens by `lean` degrees and the string elbow pulls `pull` studs further, the weapon
hand and the aim stay where they are, the hips and the legs do not move. The pose of 0.6 equals the loop's end because an
aim of 1.5 s leaves the loop there (0.5 + (1.5 - 0.5) mod 0.3) and jumps to 0.8."""
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "drawBead"))
import kin

ARMS = ("Shoulder", "Elbow", "Wrist")


def _fit(pose, base, s, move=(0, 0, 0)):
    """The arm `s` put back where it is in `base` (its hand moved by `move`), from the same angles: never another elbow."""
    want = [a + b for a, b in zip(kin.grip(base, s), move)]
    r0 = kin.worlds(base)[s + "Wrist"]
    j = [s + a for a in ARMS]
    x0 = list(base[j[0]]) + [base[j[1]][0]] + list(base[j[2]])

    def put(p):
        pose[j[0]], pose[j[1]], pose[j[2]] = list(p[:3]), [p[3], 0, 0], list(p[4:])

    def cost(p):
        put(p)
        r = kin.worlds(pose)[s + "Wrist"]
        turn = sum((r[i][k] - r0[i][k]) ** 2 for i in range(3) for k in range(3))
        return 6 * kin.d2(kin.grip(pose, s), want) + (1 if s == "l" else .05) * turn + 2e-6 * kin.d2(p, x0)

    lim = [(-180, 180)] * 3 + [(0, 148)] + [(-60, 60)] * 3
    put(kin.descend(cost, x0, lim, (2, 1, .5, .2, .1))[0])


def beat(out, lean=2.5, pull=(.02, .04, .1), t=(.5, .6, .7, .8)):
    i = next(n for n, k in enumerate(out) if k[0] == t[0])
    base = out[i][3]
    top = copy.deepcopy(base)
    p = top["pose"]
    p["waist"][0] = min(35, p["waist"][0] + lean)
    p["neck"][0] -= lean
    for s, mv in (("l", (0, 0, 0)), ("r", pull)):
        _fit(p, base["pose"], s, mv)
    print("  beat: aim", [round(a, 1) for a in kin.aim(p, "l", "forward")[1:]], "before",
          [round(a, 1) for a in kin.aim(base["pose"], "l", "forward")[1:]])
    out[i + 1:i + 1] = [(t[1], "still", "linear", copy.deepcopy(base)), (t[2], "a heartbeat", "inOut", top),
                        (t[3], "the loop's end = 0.5: the shot", "inOut", copy.deepcopy(base))]
    return out


def step(out, t, s, foot):
    """A key between two others that only lifts the foot `s` over the ground (mixed angle by angle it would sink)."""
    import noga
    i = next(n for n, k in enumerate(out) if k[0] > t)
    a, b = out[i - 1], out[i]
    f = (t - a[0]) / (b[0] - a[0])
    f = {"in": f * f, "out": 1 - (1 - f) ** 2, "inOut": f * f * (3 - 2 * f)}.get(b[2], f)
    pa, pb = a[3]["pose"], b[3]["pose"]
    pose = {j: [x + (y - x) * f for x, y in zip(pa[j], pb[j])] for j in pb}
    near = pose[s + "Hip"]
    miss = noga.leg(pose, s, foot)
    pose[s + "Hip"] = min(noga.ramiona.twins(pose[s + "Hip"]), key=lambda w: kin.d2(w, near))
    print(f"  step {t} {s}: bend {pose[s + 'Knee'][0]:.0f} miss {miss:.2f}")
    out[i:i + 1] = [(t, "the foot passes over the ground", "linear", {"pose": pose}), (b[0], b[1], "linear", b[3])]
    return out
