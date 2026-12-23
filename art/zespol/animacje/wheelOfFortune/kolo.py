"""Arms of the wheelOfFortune specs: stormArmor/burza.py (hand / elbow / aim targets, the cleanest path between the keys), one set of
keys for every weapon of the path: the thumb side of the fist is held as well ("up"; default 90 degrees over the mace's aim), so
a mace (FORWARD mount) and a holy staff (UPRIGHT mount) both stay out of the body.

    python3 art/zespol/animacje/wheelOfFortune/kolo.py SPEC.py [r|l]    solves both arms (or one), writes ARMS into the spec; then kin.py build
    python3 art/zespol/animacje/wheelOfFortune/kolo.py FILM.json        measures a dump.luau film (burza.measure)"""
import os
import re
import sys

BURZA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor/burza.py")
src = open(BURZA).read()
for a, b in (("range(70)", "range(24)"), ("i < 70", "i < 24"), ("[:44]", "[:26]"), ("else 6]]", "else 3]]"),
             ("            if elb:\n", "                if a.get('up'):\n                    c += a.get('k', .2) * d2(ap(m, (0, 1, 0), 0), direction(*a['up']))\n            if elb:\n")):
    assert a in src
    src = src.replace(a, b, 1)
burza = {"__file__": BURZA, "__name__": "burza_kolo"}
exec(compile(src, BURZA, "exec"), burza)
one = burza["clip"]
burza["clip"] = lambda p, s, way: one(p, s, way) + (.5 * one(p, s, "upright") if way else 0)
keys = burza["keys"]


def h(x, y, z, el=None, yaw=None, up=None, elb=None):
    out = {"hand": (x, y, z)}
    if el is not None:
        out.update(aim=(el, yaw), up=up or (90 + el, yaw))
    if elb:
        out["elb"] = elb
    return out


if __name__ == "__main__":
    if sys.argv[1].endswith(".json"):
        burza["clip"] = one
        burza["measure"](sys.argv[1])
        sys.exit()
    spec, only = sys.argv[1], sys.argv[2:] or ["r", "l"]
    text = open(spec).read()
    sp = {"__file__": os.path.abspath(spec)}
    exec(re.sub(r"^ARMS = .*$", "ARMS = {}", text, flags=re.M), sp)
    old = eval(re.search(r"^ARMS = (.*)$", text, re.M).group(1))
    out = {s: burza["solve"](sp["ROWS"], sp[t], s, "forward") if s in only else old[s] for s, t in (("r", "RIGHT"), ("l", "LEFT"))}
    open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {out}", text, flags=re.M))
