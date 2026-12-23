"""The review sheets of an aura: before and after, night, day, the player's camera, the wardrobe, the rhythm.

    python plansza.py jobs OLD.json NEW.json ID LIGHT.glb DARK.glb JOBS.json     # then: bpy-python -I tlo.py PLATES JOBS.json
    python plansza.py draw OLD.json NEW.json ID PLATES OUT_PREFIX [STAND]        # OLD / NEW: tools/icons/cosmetic_styles.luau
STAND = the uploaded texture that stands in for the foil until its upload (one more sheet).
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aura import Aura, Plate  # noqa: E402


def jobs(old, new, id_, light, dark, path):
    lamps = {}
    for word, file in (("stara", old), ("nowa", new)):
        entry = next(c for c in json.load(open(file))["cosmetics"] if c["id"] == id_)
        spec = entry["style"].get("light")
        lamps[word] = spec and {
            "at": [0, -2.35 if spec.get("feet") else 0, 0],
            "brightness": spec["brightness"],
            "range": spec["range"],
            "color": entry["color2" if spec["color"] == 2 else "color"],
        }
    out = []
    for suit, glb, hair in (("jasny", light, True), ("ciemny", dark, False)):
        base = {"glb": glb, "hair": hair}
        for sky in ("noc", "dzien"):
            for word, lamp in lamps.items():
                for view, run in (("przod", 0), ("tyl", 0), ("gra", 0), ("gra", 1)):
                    if word == "nowa" or view != "gra":
                        name = f"{suit}_{sky}_{word}_{view}{'_bieg' if run else ''}"
                        out.append({**base, "name": name, "sky": sky, "view": view, "run": bool(run), "lamp": lamp})
        for view in ("garderoba", "garderoba_tyl"):
            out.append({**base, "name": f"{suit}_{view}", "sky": "garderoba", "view": view, "run": False, "lamp": None})
    json.dump(out, open(path, "w"))


def draw(old_file, new_file, id_, plates, O, stand=None):
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)

    def sheet(cells, path, cols, zoom=1):
        cells = [
            (c.resize((int(c.width * zoom), int(c.height * zoom)), Image.BICUBIC) if zoom != 1 else c, t) for c, t in cells
        ]
        w, h = cells[0][0].size
        H = h + 28
        rows = (len(cells) + cols - 1) // cols
        S = Image.new("RGB", (cols * (w + 6) + 6, rows * H + 6), (24, 24, 30))
        d = ImageDraw.Draw(S)
        for i, (c, t) in enumerate(cells):
            x, y = 6 + i % cols * (w + 6), 6 + i // cols * H
            S.paste(c, (x, y))
            d.text((x + 4, y + h + 3), t, fill=(235, 232, 220), font=F)
        S.save(path)
        print(path, S.size)

    new, old = Aura(new_file, id_), Aura(old_file, id_)
    T = [i * 0.1 for i in range(300)]
    print("old", old.budget(T))
    print("new", new.budget(T))
    pl = {}

    def pt(n):
        if n not in pl:
            pl[n] = Plate(f"{plates}/{n}.npz")
        return pl[n]

    N = {"noc": "noc", "dzien": "dzień"}
    S = {"ciemny": "ciemny strój", "jasny": "jasny strój"}
    c = []
    for s, o in (("noc", "ciemny"), ("dzien", "jasny")):
        for w, A, n in (("stara", old, "PRZED"), ("nowa", new, "PO")):
            for v in ("przod", "tyl"):
                c.append((A.draw(pt(f"{o}_{s}_{w}_{v}"), 1.7), f"{n}, {N[s]}, {'przód' if v=='przod' else 'tył'}"))
    sheet(c, O + "przed_po.png", 4)
    for s in ("noc", "dzien"):
        sheet(
            [
                (new.draw(pt(f"{o}_{s}_nowa_{v}"), t), f"{N[s]}, {S[o]}, {t:g} s".replace(".", ","))
                for o in S
                for v, t in (("przod", 1.7), ("tyl", 1.7), ("tyl", 3.2))
            ],
            O + s + ".png",
            3,
        )
    c = []
    for s in N:
        for o in S:
            for b, t in (("", 1.7), ("_bieg", 1.7), ("_bieg", 2.2)):
                c.append(
                    (
                        new.draw(pt(f"{o}_{s}_nowa_gra{b}"), t, run=bool(b)),
                        f"{N[s]}, 35 studów, {'bieg' if b else 'stoi'}, {t:g} s".replace(".", ","),
                    )
                )
    sheet(c, O + "kamera_gracza.png", 3, 2)
    sheet(
        [
            (new.draw(pt(f"{o}_garderoba{b}"), t), f"garderoba, {'od tyłu' if b else 'start'}, {t:g} s".replace(".", ","))
            for o in S
            for b, t in (("", 1.7), ("_tyl", 1.7), ("_tyl", 2.2))
        ],
        O + "garderoba.png",
        3,
        1.5,
    )
    sheet(
        [(new.draw(pt("ciemny_noc_nowa_tyl"), t), f"{t:g} s".replace(".", ",")) for t in (0, 0.5, 1, 2, 3, 4)]
        + [(new.draw(pt("jasny_dzien_nowa_tyl"), t), f"{t:g} s".replace(".", ",")) for t in (0, 0.5, 1, 2, 3, 4)],
        O + "rytm.png",
        6,
    )
    if stand:
        st = Aura(new_file, id_, stand={"foil": stand, "foilOne": stand})
        sheet(
            [(st.draw(pt(n), 1.7), f"zapas ({stand}) do wgrania") for n in ("ciemny_noc_nowa_tyl", "jasny_dzien_nowa_tyl")],
            O + "zapas.png",
            2,
        )


if __name__ == "__main__":
    {"jobs": jobs, "draw": draw}[sys.argv[1]](*sys.argv[2:])
