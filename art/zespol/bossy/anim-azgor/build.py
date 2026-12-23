"""Builds src/shared/Data/AzgorStyle.luau from spec.py (run from the repo's root; then stylua):
  python3 art/zespol/bossy/anim-azgor/build.py
Prints what the solver missed: a palm off its goal, a bent wrist (degrees), the shaft inside the body (leg lengths)."""
import importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import poser  # noqa: E402
import spec  # noqa: E402

rig = poser.Rig()
ORDER = ["tremble", "air", "px", "py", "pz", "pyaw", "ppitch", "proll", "syaw", "spitch", "sroll", "hyaw", "hpitch", "hroll",
         "cRu", "cRf", "aRp", "aRo", "aRy", "aRt", "eR", "wRp", "wRy", "wRr", "bRx", "bRy", "bRz", "cLu", "cLf", "aLp", "aLo", "aLy", "aLt",
         "eL", "wLp", "wLy", "wLr", "fLx", "fLy", "fLz", "fLyaw", "fLp", "tL", "fRx", "fRy", "fRz", "fRyaw", "fRp", "tR"]


def solved(what, b, R, B, L, prev, stiff=0.1, near=0.07, flat=None, base=None):
    c = dict(base or spec.G)
    c.update(b)
    for f in "RL":  # a heel off the floor: the toes stay flat on it
        up = -c.get(f"f{f}p", 0)
        if up > 0:
            c[f"t{f}"] = min(0.75, up)
            c[f"f{f}y"] = c.get(f"f{f}y", 0) + 0.05 * min(up, 0.5)
    s = poser.solve(rig, c, R, B, L, prev=prev, stiff=stiff, near=near, flat=flat)
    bad = []
    if s.get("_missR", 0) > 0.03:
        bad.append(f"R off {s['_missR']:.2f}")
    if s.get("_missL", 0) > 0.04:
        bad.append(f"L off {s['_missL']:.2f}")
    if s["_bend"] > 75:
        bad.append(f"wrist {s['_bend']:.0f}")
    if s["_shaft"] > 0.05:
        bad.append(f"shaft in body {s['_shaft']:.2f}")
    low = min(s["_tip"][1], s["_butt"][1])
    if low < -0.08:
        bad.append(f"weapon under floor {low:.2f}")
    if bad:
        print(f"{what}: " + ", ".join(bad))
    return {k: round(float(v), 3) for k, v in s.items() if k[0] != "_"}


def lua(c, base=None):
    out = []
    for k in ORDER:
        if k in c:
            v = c[k]
            if base is not None and abs(v - base.get(k, 0.0)) < 0.004:
                continue
            out.append(f"{k} = {v:g}")
        elif base is not None and abs(base.get(k, 0)) > 0.004:
            out.append(f"{k} = 0")
    return "{ " + ", ".join(out) + " }"


guard = solved("guard", *spec.GUARD, None)
guard1 = solved("guard1", *spec.GUARD1, None, base=spec.G1)
stances = {n: solved(n, *v, guard, flat=spec.FLAT.get(n)) for n, v in spec.STANCES.items()}
text = open(os.path.join(HERE, "head.luau")).read()
text = text.replace("--GUARD--", lua(guard)).replace("--RAGE--", lua(stances["RAGE"], guard))
text = text.replace("--SHIELD--", lua(stances["SHIELD"], guard))
parts = []
for name, a in spec.A.items():
    kept = name in spec.KEPT
    prev = guard1 if kept else guard
    rows = []
    for i, k in enumerate(a["keys"]):
        if k == "guard":
            rows.append('key("R", 1, "out", GUARD),')
            continue
        c = solved(f"{name} {i} {k['seg']}{k['u']}", k["b"], k["R"], k["B"], k["L"], prev, k["stiff"], k["near"], k["flat"], spec.G1 if kept else None)
        prev = {n: v for n, v in c.items() if n[0] in "aew"}
        rows.append(f"key(\"{k['seg']}\", {k['u']:g}, \"{k['ease']}\", az({lua(c, guard)})),")
    note = "\n".join("-- " + s for s in a["note"].split("\n"))
    lag = ", ".join(f"{k} = {v}" for k, v in a["lag"].items())
    flags = "".join(f"\t{f} = true,\n" for f in ("legs", "full", "hold") if a.get(f))
    parts.append(f"{note}\nactions.{name} = {{\n\tstrike = {a['strike']},\n\tfollow = {a['follow']},\n\trecover = {a['recover']},\n"
                 f"{flags}\tlag = {{ {lag} }},\n\tkeys = {{\n" + "\n".join(rows) + "\n},\n}\n")
text = text.replace("--ACTIONS--", "\n".join(parts))
open("src/shared/Data/AzgorStyle.luau", "w").write(text)
