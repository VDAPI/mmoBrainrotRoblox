"""Glyph advances (1/1000 em) of the stand-in fonts, for Layout.luau, and one woff2 per face for paint.mjs."""
import json, sys, glob
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
kit = sys.argv[1]
out = {}
FACES = {"body400": ("Inter", 400), "body500": ("Inter", 500), "body700": ("Inter", 700), "display": ("Merriweather", 900)}
for face, (fam, w) in FACES.items():
    adv = {}
    for part in ("latin-ext", "latin"):
        f = TTFont(f"{kit}/{fam}-{w}-{part}.woff2")
        if "fvar" in f:
            axes = {a.axisTag: a.defaultValue for a in f["fvar"].axes}
            axes["wght"] = w
            f = instantiateVariableFont(f, axes)
        upm = f["head"].unitsPerEm
        hmtx = f["hmtx"]
        for cp, g in f.getBestCmap().items():
            adv[str(cp)] = round(hmtx[g][0] * 1000 / upm)
    out[face] = adv
json.dump(out, open(sys.argv[2], "w"))
def width(face, s): return sum(out[face].get(str(ord(c)), 600) for c in s) / 1000
print("Rozłóż", width("body500", "Rozłóż przedmioty u kowala"), 192)
print("Zlecenia", width("display", "Zlecenia dnia"), (1457-1387)/.68)
print("Wilcza", width("body400", "Wilcza skóra z łbem i toporek przy pasie."), (884-698)/.634)
print("Najemnik Północy", width("display", "Najemnik Północy"), (840-698)/.634, width("body700","Najemnik Północy"),(804-717)/.634)
