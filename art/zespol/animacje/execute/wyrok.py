"""Pose helper of animacje.execute: both arms on the greatsword and feet standing exactly on the ground (frostTrap/noga.py).
Key spec = root, chest, arm, flat of ciag.solve (or of bastion.solve_keys with high=True: a hilt above the head whose point looks
down needs the whole wrist), plus "rFoot" / "lFoot": noga's foot, dict(at=(x, z), out=) or dict(air=(x, y, z), knee=), or a plain ankle
(x, y, z) for a straight standing leg."""
import sys

sys.dont_write_bytecode = True
sys.path[:0] = ["art/zespol/animacje/lastBastion", "art/zespol/animacje/frostTrap", "art/zespol/animacje/sunder"]
import bastion  # noqa: E402
import ciag  # noqa: E402
import noga  # noqa: E402


def solve(keys, high=False, **opt):
    keys = [(t, n, e, dict(sp)) for t, n, e, sp in keys]
    feet = [(sp.pop("rFoot"), sp.pop("lFoot")) for *_, sp in keys]
    if high:
        for *_, sp in keys:
            sp.setdefault("on", (-.38, (0, 0, 0)))
    keys = (bastion.solve_keys if high else ciag.solve)(keys, **opt)
    near = {"r": [0, 0, 0], "l": [0, 0, 0]}
    for (t, _, _, sp), pair in zip(keys, feet):
        for s, foot in zip("rl", pair):
            if isinstance(foot, tuple):
                sp[s + "Ank"] = foot
                continue
            miss = noga.leg(sp["pose"], s, foot)
            near[s] = sp["pose"][s + "Hip"] = min(noga.ramiona.twins(sp["pose"][s + "Hip"]),
                                                  key=lambda w: noga.kin.d2(w, near[s]))
            low = min(p[1] for p in noga.sole(sp["pose"], s))
            if miss > .03 or low < -2.26:
                print(f"  .. {t:.3f} {s} foot: off {miss:.2f}, sole at {low:.2f} (ground -2.22)")
    return keys
