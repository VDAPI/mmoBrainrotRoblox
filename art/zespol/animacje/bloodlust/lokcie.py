"""animacje.bloodlust: charge/taran.py's arms with two more wishes. The elbows point out to the sides (a strong man's arms, not a
push), and the blade keeps the same side towards the camera in every key, so it never rolls over between two of them.
solve(KEYS, side, out): side = 1 / -1 which side of the blade, out = how much the elbows want out (0 = taran.py's own way);
wide = how far out the left elbow must stay;
a key with "flat" unset is on the way to or from the guard and keeps the arm hanging as it does at rest;
"clear": True = the left arm keeps off the chest, its elbow under the fist, not beside it; "hang": True = the same for the left arm of a key that is still "flat"."""
import os
import sys

sys.path[:0] = [os.path.join(os.getcwd(), "art/zespol/animacje/" + d) for d in ("charge", "elementalVortex")]
import kin  # noqa: E402
import taran  # noqa: E402
import wir  # noqa: E402

OWN = taran.candidates
FLEXED = ((90, 0, 90, 90), (60, 0, 90, 90), (90, -20, 70, 110), (30, 0, 80, 100))  # the upper arm out, the fist up / ahead


def solve(keys, side=1, out=.05, tie=3, wide=0):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    plain = {tuple(sp[a]) if a == "left" else tuple(sp[a][0]) for *_, sp in keys if sp.pop("hang", not sp.get("flat")) for a in ("arm", "left")}

    clear = {tuple(sp["left"]) for *_, sp in keys if sp.pop("clear", False)}

    def candidates(pose, s, target, axis, want, flat, extra=()):
        k = 1 if s == "r" else -1
        keep = []
        extra = [*extra, *([x, y * k, z * k, e, 0, 0] for x, y, z, e in FLEXED)]
        for c, x in OWN(pose, s, target, axis, want, flat, extra):
            f = kin.chain(pose, [s + "Shoulder", s + "Elbow", s + "Wrist"])
            m = f([x[:3], [x[3]], [x[4], 0, x[5]]])
            if flat and sum(a * b for a, b in zip(kin.ap(m, (1, 0, 0), 0), flat)) * side < 0:
                c += 5
            elbow = kin.ap(kin.chain(pose, [s + "Shoulder"])([x[:3]]), kin.P[s + "Elbow"])
            c += 3e-5 * float(x @ x) if tuple(target) in plain and s == "l" else -out * k * elbow[0]
            if s == "l" and tuple(target) not in plain and -elbow[0] < wide:
                c += 3
            if s == "l" and tuple(target) in clear:
                c += 2 * wir.clip(wir.put({"neck": [0, 0, 0], **pose}, s, x), s, None) + max(0, elbow[1] - .95)
            keep.append((c, x))
        return sorted(keep, key=lambda o: o[0])

    taran.candidates = candidates
    try:
        return taran.solve_keys(keys, "two", tie=tie)
    finally:
        taran.candidates = OWN


def tremble(keys, start, stop, times, amount=2, joints=("rShoulder", "lShoulder")):
    """Extra keys between the keys at `start` and `stop`, on the straight way, the joints pushed up and down in turn by
    `amount` degrees: arms that shake under the strain. keys from solve(); the key at `stop` must have the ease "linear"."""
    (ta, _, _, a), (tb, _, _, b) = next(k for k in keys if k[0] == start), next(k for k in keys if k[0] == stop)
    out = []
    for i, t in enumerate(times):
        u = (t - ta) / (tb - ta)

        def mix(p, q):
            return [x + (y - x) * u for x, y in zip(p, q)]

        pose = {j: mix(a["pose"][j], b["pose"][j]) for j in b["pose"]}
        for j in joints:
            pose[j][0] += amount * (-1 if i % 2 else 1)
        out.append((t, "the arms shake", "linear", {"pose": pose, **{f: tuple(mix(a[f], b[f])) for f in ("rAnk", "lAnk", "look")}}))
    return sorted(list(keys) + out, key=lambda k: k[0])
