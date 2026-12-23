"""Arms of the holyNova specs: stormArmor/burza.py (hand / elbow / aim targets, the cleanest path between the keys) with fewer random
starts, for a mace only.

    python3 art/zespol/animacje/holyNova/nova.py SPEC.py [r|l]    solves both arms (or one), writes ARMS into the spec; then kin.py build
    python3 art/zespol/animacje/holyNova/nova.py FILM.json        measures a dump.luau film (burza.measure)"""
import os
import re
import sys

BURZA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor/burza.py")
src = open(BURZA).read()
for a, b in (("range(70)", "range(24)"), ("i < 70", "i < 24"), ("[:44]", "[:26]"), ("else 6]]", "else 3]]")):
    assert a in src
    src = src.replace(a, b, 1)
burza = {"__file__": BURZA, "__name__": "burza_nova"}
exec(compile(src, BURZA, "exec"), burza)


def bodies(rows):
    """Hips in the plain half of the angles (the high front thigh of a lunge flips to its 180-degree twin otherwise)."""
    out = [burza["body"](r) for r in rows]
    for p in out:
        for s in "rl":
            p[s + "Hip"] = min(burza["dive"].twins(p[s + "Hip"]), key=lambda w: abs(w[1]) + abs(w[2]))
    return out


burza["bodies"] = bodies
keys = burza["keys"]


def h(x, y, z, el=None, yaw=None, elb=None):
    out = {"hand": (x, y, z)}
    if el is not None:
        out["aim"] = (el, yaw)
    if elb:
        out["elb"] = elb
    return out


if __name__ == "__main__":
    if sys.argv[1].endswith(".json"):
        burza["measure"](sys.argv[1])
        sys.exit()
    spec, only = sys.argv[1], sys.argv[2:] or ["r", "l"]
    text = open(spec).read()
    sp = {"__file__": os.path.abspath(spec)}
    exec(re.sub(r"^ARMS = .*$", "ARMS = {}", text, flags=re.M), sp)
    old = eval(re.search(r"^ARMS = (.*)$", text, re.M).group(1))
    out = dict(old)
    for s, t in (("r", "RIGHT"), ("l", "LEFT")):
        if s in only:
            burza["LIM"][4:] = [(-60, 60)] * 2 if s == "r" else [(-15, 15)] * 2  # an empty hand goes on straight from its forearm
            out[s] = burza["solve"](sp["ROWS"], sp[t], s, "forward")
    open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", text, flags=re.M))
