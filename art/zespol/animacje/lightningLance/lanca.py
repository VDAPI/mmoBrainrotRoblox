"""Pose helper of the lightningLance specs: tempest/nawalnica.py (arms) with the head held level under a tipped body.

    python3 art/zespol/animacje/lightningLance/lanca.py SPEC.py...    writes ARMS; then tools/anim/film/kin.py build
    python3 art/zespol/animacje/lightningLance/lanca.py FILM.json     measures a dump.luau film (fps 120); `run` = legs and
                                                                      root at rest, as in the game while the caster runs"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../tempest"))
import nawalnica  # noqa: E402
from nawalnica import burza, keys, kin  # noqa: E402,F401

_body = burza.body


def body(row):
    pose = _body(row)
    pose["neck"][2] = 0
    tip = lambda z: kin.ap(kin.worlds({**{j: pose[j] for j in ("root", "waist")}, "neck": [*pose["neck"][:2], z]})["neck"], (1, 0, 0), 0)[1]
    pose["neck"][2] = .9 * min(range(-45, 46), key=lambda z: abs(tip(z)))
    return pose


burza.body = body
R0, L0 = dict(at=(0.36, 0.0), out=6), dict(at=(-0.36, 0.0), out=6)


def on(x, z, out=8):
    return dict(at=(x, z), out=out)


def air(x, y, z, knee=None, out=8):
    return dict(air=(x, y, z), out=out, **({"knee": knee} if knee else {}))


def spots(rows, col):
    """dict(spot=(x, y, z)): a planted hand's grip in the character frame -> the offset from its shoulder nawalnica.py takes."""
    out = []
    for row, a in zip(rows, col):
        if "spot" in a:
            sh = kin.ap(kin.worlds(body(row))["waist"], (-.95, 1.37, 0))
            a = dict(hand=tuple(round(p - q, 3) for p, q in zip(a["spot"], sh)))
            print(f"{row[0]:.2f} planted hand, reach {sum(v * v for v in a['hand']) ** .5:.2f} of 1.50")
        out.append(a)
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        if arg == "run":
            continue
        if arg.endswith(".json") and "run" in sys.argv:
            film = json.load(open(arg))
            for m in film:
                m["frames"] = [{j: v for j, v in f.items() if j not in ("root", "rHip", "lHip", "rKnee", "lKnee")} for f in m["frames"]]
            json.dump(film, open(arg + ".run.json", "w"))
            arg += ".run.json"
        if arg.endswith(".json"):
            burza.measure(arg)
            continue
        # nawalnica.py's own solver, with this body(), more starts and a stricter weapon aim
        path = os.path.join(HERE, "../tempest/nawalnica.py")
        src = open(path).read().replace("keep=60, tries=360", "keep=80, tries=1500")
        src = src.replace("r.append(1.3 *", "r.append(2.6 *").replace("\nburza.body = body\n", "\n")
        sys.argv = [path, arg]
        exec(compile(src, path, "exec"), {"__name__": "__main__", "__file__": path})
        subprocess.run([sys.executable, "tools/anim/film/kin.py", "build", arg, arg.replace(".spec.py", ".luau")], check=False)
