"""Arms of the wovenShields specs: stormArmor/burza.py with fewer random starts, continued from the ARMS already in the
spec, so a small change of a pose costs a minute instead of ten.

    python3 art/zespol/animacje/wovenShields/splot.py SPEC.py [Wr Wl Sr Sl ...]     (W wand, S staff; r / l arm; default all)"""
import os
import re
import sys

BURZA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../stormArmor/burza.py")
src = open(BURZA).read().replace("range(70)", "range(16)").replace("i < 70", "i < 16").replace("[:44]", "[:26]").replace("else 6]]", "else 3]]")
burza = {"__file__": BURZA, "__name__": "burza_quick"}
exec(compile(src, BURZA, "exec"), burza)

spec, only = sys.argv[1], sys.argv[2:]
sp = {"__file__": os.path.abspath(spec)}
exec(open(spec).read(), sp)
arms = {k: dict(sp["ARMS"].get(k, {})) for k in "WS"}
for k, mode in (("W", "forward"), ("S", "upright")):
    for s in "rl":
        if only and k + s not in only:
            continue
        rows, want = sp["ROWS"], sp[("R" if s == "r" else "L") + k]
        old = arms[k].get(s) or ()
        arms[k][s] = burza["solve"](rows, want, s, mode, sp.get("TWIST", 180), old)
same = sp["LS"] is sp["LW"]
if same and (not only or "Wl" in only):
    arms["S"]["l"] = arms["W"]["l"]
text = open(spec).read()
open(spec, "w").write(re.sub(r"^ARMS = .*$", lambda m: f"ARMS = {arms}", text, flags=re.M))
