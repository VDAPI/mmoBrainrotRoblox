"""The review sheets of the level-up scenes, from klatki.luau's frames and tlo.py's plates.

    lune run tools/postac/awans/klatki.luau FRAMES all
    bpy-python -I tools/postac/aury/tlo.py PLATES JOBS.json     # noc_awans, dzien_awans (view awans), garderoba_awans (awans_garderoba)
    python plansza.py FRAMES PLATES OUT [ID,ID]                 # with ids only their strips and icons

The old effect ("przed") is a sketch of EffectsController.levelUpFx as it was before 2026-12-23: its pillar, rings, circle and
particles with their sizes and times; its 0.08 s flash is left out.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "icons")]
from klatki import SOLE, Plate, Scene, lin  # noqa: E402

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F, G = ImageFont.truetype(FONT, 17), ImageFont.truetype(FONT, 26)
INK, PAPER = (235, 232, 220), (24, 24, 30)
OLD = {
    "levelup_none": "pillar", "levelup_radiance": "pillar", "levelup_runes": "runes", "levelup_embers": "embers",
    "levelup_frost": "frost", "levelup_quarry": "pillar", "levelup_gatherer": "rings", "levelup_streak": "embers",
    "levelup_s1_hoarfrost": "frost", "levelup_s1_snowfall": "pillar", "levelup_s1_aurora": "rings",
    "levelup_s2_aurora": "rings", "levelup_s2_moonglow": "rings", "levelup_s2_moonfire": "embers",
    "levelup_s2_howl": "runes", "levelup_s2_moonrise": "pillar",
}
# the tile: the moment (a share of the way to the climax, or seconds after it), the middle's height, studs across,
# how far it is seen from above (radians)
ICON = {
    "levelup_radiance": (0.0, 8, 9.5), "levelup_embers": (0.2, 6, 12.5), "levelup_frost": (-0.02, 8, 8),
    "levelup_gatherer": (0.1, 7.2, 7.5), "levelup_streak": (0.02, 8.2, 8.2), "levelup_s1_hoarfrost": (-0.12, 8.2, 6),
    "levelup_s1_snowfall": (-0.67, 4.6, 10.6, 0.38), "levelup_s1_aurora": (0.15, 7.6, 9.5), "levelup_s2_aurora": (0.12, 6, 11.5),
    "levelup_s2_moonglow": (-0.75, 7.4, 9.5), "levelup_s2_moonfire": (0.1, 8.3, 7.8), "levelup_s2_howl": (0.1, 9, 7.4),
    "levelup_s2_moonrise": (0.1, 7.9, 8.8), "levelup_quarry": (0.1, 8.4, 8), "levelup_runes": (0.22, 7.6, 7.5),
}


def old(new):
    """The level-up of before in klatki.luau's format, in this cosmetic's colours."""
    style, c1, c2 = OLD[new["id"]], new["look"][0], new["look"][1]
    times = [0.15, 0.5, 1, 1.5]
    actors, bursts = [], []

    def flat(texture, radius, at, long, color, spin=0.0):
        frames = []
        for t in times:
            u = (t - at) / long
            d = 2 * radius * (1 - (1 - min(1, max(0, u))) ** 2) if not spin else 2 * radius
            frames.append([0, 0.07, 0, 0, spin * t, 0, d, d, 0, (1 - u if not spin else 0.9) if 0 <= u < 1 else 0])
        actors.append({"kind": "flat", "texture": texture, "color": color, "frames": frames})

    def burst(texture, color, count, speed, life, rise, size, spread=35):
        bursts.append({"at": 0, "texture": texture, "color": color, "count": count, "x": 0, "y": 0.7, "z": 0, "spread": spread,
                       "speed": speed, "life": life, "rise": rise, "drag": 3, "size": size, "seen": [1, 0.3]})

    flat("ring", 7, 0, 0.6, c1)
    burst("star", c2, 24, [6, 15], [0.9, 1.6], 3, [0.9, 0.5])
    if style in ("rings", "frost"):
        for i in range(3):
            flat("ring", 5 + i * 2, i * 0.35, 0.7, c2 if i % 2 else c1)
        if style == "frost":
            burst("iceShard", c2, 14, [8, 16], [0.6, 1.1], -18, [0.8, 0.5])
    else:
        q = [1 - (1 - t / 2.2) ** 2 for t in times]
        actors.append({"kind": "solid", "shape": "rod", "color": c1,
                       "frames": [[0, 40, 0, 0, 0, 0, 1 + 6 * k, 80, 1 + 6 * k, 0.85 * (1 - k)] for k in q]})
        actors.append({"kind": "solid", "shape": "rod", "color": c2,
                       "frames": [[0, 0.2, 0, 0, 0, 0, 4 + 22 * k, 0.3, 4 + 22 * k, 0.8 * (1 - k)] for k in q]})
        if style == "runes":
            flat("magicCircle", 6, 0, 2.2, c1, 0.5)
        elif style == "embers":
            burst("spark", c2, 18, [6, 14], [0.8, 1.4], 4, [0.9, 0.5])
    files = {k: {"file": f, "stand": f} for k, f in (("ring", "ring.png"), ("star", "star.png"), ("iceShard", "ice_shard.png"),
                                                     ("magicCircle", "magic_circle.png"), ("spark", "spark.png"))}
    light = {"x": 0, "y": 8, "z": 0, "color": c1, "range": 24, "brightness": 3}
    return {**new, "style": style, "seconds": 2.2, "peak": 0.1, "light": light, "times": times, "actors": actors,
            "bursts": bursts, "files": files}


class Tile(Plate):
    """The wardrobe tile's ground: the kind's dark backing with the figure as a dim shape, seen straight on."""

    def __init__(self, color, color2, middle, across, rise=0.0):
        import make_cosmetic_icons as icons

        S = icons.SIZE
        c = icons.Canvas(S)
        k = S / across
        icons.background(c, icons.rgb(color), icons.rgb(color2))
        foot = S / 2 + middle * k
        fig = icons.mask_image(lambda d, m: icons.standing_figure(d, m, S / 2, foot - 6 * k, 6 / 5.3 * k), S)
        icons.figure_layer(c, fig, icons.rgb(color) * 0.6)
        self.rgb = lin(np.asarray(c.image().convert("RGB"), dtype=np.float32) / 255)
        self.depth = np.full((S, S), 1e6, dtype=np.float32)
        away = 60
        self.focal = k * away
        c, s = math.cos(rise), math.sin(rise)
        self.world = np.array([[1, 0, 0, 0], [0, s, -c, -away * c], [0, c, s, SOLE + middle + away * s], [0, 0, 0, 1.0]])
        self.cam, self.eye, self.sky = np.linalg.inv(self.world), self.world[:3, 3], "noc"
        self.axes = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float)


def sheet(cells, cols, path, title=None):
    w, h = cells[0][0].size
    top = 44 if title else 0
    rows = (len(cells) + cols - 1) // cols
    S = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + 30) + 6 + top), PAPER)
    d = ImageDraw.Draw(S)
    if title:
        d.text((12, 8), title, fill=INK, font=G)
    for i, (c, t) in enumerate(cells):
        x, y = 6 + i % cols * (w + 6), 6 + top + i // cols * (h + 30)
        S.paste(c, (x, y))
        d.text((x + 4, y + h + 5), t, fill=INK, font=F)
    S.save(path)
    print(path, S.size, flush=True)


def fit(img, w):
    return img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)


def main():
    """PREFIX names the version, so an earlier one's sheets stay beside it."""
    frames, plates, out = sys.argv[1:4]
    pre = os.environ.get("PREFIX", "")
    os.makedirs(out, exist_ok=True)
    only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
    night, day, room = (Plate(f"{plates}/{n}.npz") for n in ("noc_awans", "dzien_awans", "garderoba_awans"))
    subprocess.run(["lune", "run", "tools/postac/awans/klatki.luau", f"{frames}/now", "all", "-", "now"], check=True)
    ids = [i for i in OLD if not only or i in only]
    boards = {k: [] for k in ("wszystkie", "garderoba", "szarosc", "dzien", "przed_wgraniem", "telefon", "ikony")}
    for id_ in ids:
        path = f"{frames}/{id_}.json"
        d = json.load(open(path))
        name = d["name"]
        says = lambda t: "zapowiedź" if t < 0.75 * d["peak"] else "kulminacja" if t < d["peak"] * 1.3 else "wygaszenie"
        now = Scene(path)
        shots = [now.draw(night, i) for i in range(6)]
        title = f"{name}   ({id_}, układ „{d['style']}”, {d['seconds']} s)"
        sheet([(fit(s, 400), f"{t:.2f} s  {says(t)}") for s, t in zip(shots, d["times"])], 6, f"{out}/{pre}{id_}_1_klatki.png", title)
        was = f"{frames}/old_{id_}.json"
        json.dump(old(d), open(was, "w"))
        o = Scene(was)
        light, front = now.draw(day, 3), now.draw(room, 3)
        cells = [(fit(o.draw(night, i), 400), f"PRZED {o.d['times'][i]:.2f} s  („{o.d['style']}”)") for i in (1, 2)]
        cells += [(fit(shots[3], 400), f"PO {d['peak']:.2f} s, noc"), (fit(light, 400), f"PO {d['peak']:.2f} s, dzień")]
        w, h = cells[0][0].size
        box = Image.new("RGB", (w, h), PAPER)
        f = fit(front, w)
        box.paste(f, (0, (h - f.height) // 2))
        cells.append((box, f"PO {d['peak']:.2f} s, garderoba"))
        sheet(cells, 5, f"{out}/{pre}{id_}_2_przed_po.png", f"{name}: przed i po")
        boards["wszystkie"].append((fit(shots[3], 340), name))
        boards["szarosc"].append((fit(shots[3], 340).convert("L").convert("RGB"), name))
        boards["garderoba"].append((fit(front, 340), name))
        boards["dzien"].append((fit(light, 340), name))
        boards["przed_wgraniem"].append((fit(Scene(f"{frames}/now/{id_}.json", stand=True).draw(night, 3), 340), name))
        boards["telefon"].append((fit(Scene(path, reduced=True).draw(night, 3), 340), name))
        if id_ in ICON:
            after, *view = ICON[id_]
            subprocess.run(["lune", "run", "tools/postac/awans/klatki.luau", f"{frames}/icon", id_, f"{d['peak'] + after}"],
                           check=True)
            small = Scene(f"{frames}/icon/{id_}.json").draw(Tile(*d["look"], *view), 0)
            small.save(f"{out}/{pre}{id_}_ikona.png")
            boards["ikony"].append((fit(small, 200), name))
    if only:
        return
    sheet(boards["wszystkie"], 6, f"{out}/{pre}00_wszystkie_style.png", "Wszystkie style awansu w kulminacji (kamera gracza, noc)")
    sheet(boards["dzien"], 6, f"{out}/{pre}01_wszystkie_dzien.png", "Te same style w dzień")
    sheet(boards["garderoba"], 6, f"{out}/{pre}02_podglad_garderoba.png", "Podgląd w garderobie w tej samej chwili")
    sheet(boards["telefon"], 6, f"{out}/{pre}03_telefon_i_inni_gracze.png", "Wersja lżejsza: telefon, niska jakość, inni gracze")
    sheet(boards["przed_wgraniem"], 6, f"{out}/{pre}04_przed_wgraniem_tekstur.png", "Do czasu wgrania tekstur i bryły (zastępniki)")
    sheet(boards["szarosc"], 6, f"{out}/{pre}06_szarosc.png", "Kulminacje bez koloru: czy widać, który to styl")
    sheet(boards["ikony"], 8, f"{out}/{pre}05_ikony.png", "Ikony kafelków")


if __name__ == "__main__":
    main()
