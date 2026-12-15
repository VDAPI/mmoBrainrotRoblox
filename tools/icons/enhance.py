# Icon readability pass (audyt-plecak2 P2): import_png.pack runs it on every cell when the PNG atlases are packed.
# On its own (sources are always art/icons/src, never the already enhanced atlases):
#   python3 tools/icons/enhance.py atlases <out_dir>      the PNG atlases items_<n>.png, same file names and cells
#   python3 tools/icons/enhance.py sample <out.png>       "before -> after" sheet of ~24 icons on a game slot
# Long weapons (staves, wands, sceptres, spears, bows) are thin diagonal lines in a 128 px cell (6-14% of the area):
# they get a zoomed crop on their head (the end with the most paint; the shaft runs off the cell edge), so on a phone
# slot a staff, a wand and a sceptre look different. Every picture gets +15% brightness and a thin light rim (2 px at
# 128 px) so dark icons do not sink into the dark slot. Pure Pillow + numpy, deterministic (same input, same bytes).
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

CELL = 128
# eq/<type>@<tier> types (and the boss items of those types, uniq/<id>) cropped on their head.
LONG = ("staff", "wand", "runestaff", "holystaff", "scepter", "spear2h", "bow", "longbow", "shortbow")
# Bows have no head: a gentle zoom on the grip keeps the curve of both limbs readable.
BOWS = ("bow", "longbow", "shortbow")
BOW_ZOOM = {"bow": 1.25, "longbow": 1.3, "shortbow": 1.2}
MAX_ZOOM = {"wand": 1.9, "scepter": 2.4}
DEFAULT_MAX_ZOOM = 3.0
TARGET_FILL = 0.35  # share of the cell covered by paint (alpha > 50%) the zoom aims at
BRIGHTNESS = 1.15
RIM_COLOR = (246, 232, 198)  # warm parchment, readable on the brown and navy slots
RIM_ALPHA = 0.62
RIM_PX = 2


def long_type(key, item_types=None):
    """Weapon type of a key cropped on its head, or None. uniq/<id> keys need `item_types` {id: type}."""
    group, rest = key.split("/", 1)
    if group == "eq":
        t = rest.split("@")[0]
        return t if t in LONG else None
    if group == "uniq" and item_types:
        t = item_types.get(rest)
        return t if t in LONG else None
    return None


def _alpha(img):
    return np.asarray(img.getchannel("A"), dtype=np.float32) / 255.0


def fill(img):
    """Share of the cell covered by paint (alpha > 50%)."""
    return float((_alpha(img) > 0.5).mean())


def _axis(a):
    """Points with paint (N x 2, x y), the unit main axis pointing to the head and the projections on it."""
    ys, xs = np.nonzero(a > 0.3)
    pts = np.stack([xs, ys], 1).astype(np.float32)
    c = pts.mean(0)
    _, vecs = np.linalg.eigh(np.cov((pts - c).T))
    u = vecs[:, -1]
    proj = (pts - c) @ u
    # The pictures are drawn handle low-left, head high-right (checked on every long weapon of the atlases; a wand's
    # bone grip may carry more paint than its tip, so the mass does not decide).
    if u[0] - u[1] < 0:
        u, proj = -u, -proj
    return pts, u, proj


def _cover(a, x, y, w):
    """Share of the window x, y, w covered by paint (outside the cell counts as empty)."""
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, CELL), min(y + w, CELL)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return float((a[y0:y1, x0:x1] > 0.5).sum()) / (w * w)


def _head_window(a, pts, u, proj, w):
    """Window of side w holding the head (paint within ~half a window of the tip) with a margin, shaft cut off."""
    head = pts[proj >= proj.max() - 0.55 * w]
    x0, y0 = head.min(0)
    x1, y1 = head.max(0) + 1
    m = 0.08 * w

    def place(lo, hi, toward_high):
        if hi - lo > w - 2 * m:
            return (lo + hi) / 2 - w / 2
        return hi + m - w if toward_high else lo - m

    x = place(x0, x1, u[0] > 0)
    y = place(y0, y1, u[1] > 0)
    return int(round(x)), int(round(y))


def _grip_window(pts, proj, w):
    """Window of side w centred on the middle of the weapon (the grip of a bow)."""
    mid = np.median(proj)
    near = pts[np.abs(proj - mid) <= max(2.0, 0.08 * (proj.max() - proj.min()))]
    cx, cy = near.mean(0)
    return int(round(cx - w / 2)), int(round(cy - w / 2))


def crop_window(img, t):
    """(x, y, side) of the zoomed square for a long weapon of type t, or None when it already fills enough."""
    a = _alpha(img)
    if (a > 0.5).mean() >= TARGET_FILL or (a > 0.3).sum() < 20:
        return None
    pts, u, proj = _axis(a)
    if t in BOWS:
        w = int(round(CELL / BOW_ZOOM.get(t, 1.4)))
        x, y = _grip_window(pts, proj, w)
        return x, y, w
    zmax = MAX_ZOOM.get(t, DEFAULT_MAX_ZOOM)
    z, choice = 1.2, None
    while z <= zmax + 1e-6:
        w = int(round(CELL / z))
        x, y = _head_window(a, pts, u, proj, w)
        choice = (x, y, w)
        if _cover(a, x, y, w) >= TARGET_FILL:
            break
        z += 0.1
    return choice


def _zoom(img, box):
    x, y, w = box
    part = img.crop((x, y, x + w, y + w)).convert("RGBa").resize((CELL, CELL), Image.LANCZOS).convert("RGBA")
    rgb = part.convert("RGB").filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=2))
    return Image.merge("RGBA", (*rgb.split(), part.getchannel("A")))


def _brighten(img):
    r, g, b, a = img.split()
    lut = [min(255, int(round(v * BRIGHTNESS))) for v in range(256)]
    return Image.merge("RGBA", (r.point(lut), g.point(lut), b.point(lut), a))


def _rim(img):
    """Light rim behind the picture: alpha grown by RIM_PX, softened, minus nothing (the picture covers the inside)."""
    a = img.getchannel("A")
    grown = a.filter(ImageFilter.MaxFilter(2 * RIM_PX + 1)).filter(ImageFilter.GaussianBlur(0.6))
    grown = grown.point(lambda v: int(round(v * RIM_ALPHA)))
    rim = Image.new("RGBA", img.size, RIM_COLOR + (0,))
    rim.putalpha(grown)
    return Image.alpha_composite(rim, img)


def _clear_rgb(img):
    arr = np.asarray(img).copy()
    arr[arr[:, :, 3] == 0, :3] = 0
    return Image.fromarray(arr, "RGBA")


def enhance(img, key, item_types=None, layer="b"):
    """The enhanced 128 px cell of one picture layer. Tinted layers (m, a) only get the crop, never colour or rim."""
    img = img.convert("RGBA")
    t = long_type(key, item_types)
    if t:
        box = crop_window(img, t)
        if box:
            img = _zoom(img, box)
    if layer != "b":
        return _clear_rgb(img)
    return _clear_rgb(_rim(_brighten(img)))


# ------------------------------------------------------------------------------------------------ CLI

def _root():
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def item_types(root):
    """{unique item id: type} from Data/Items via Lune (tools/icons/ids.luau), {} without Lune."""
    import json
    import shutil
    import subprocess
    lune = shutil.which("lune")
    if not lune:
        print("Uwaga: brak Lune w PATH, unikaty (uniq/) długich broni bez kadru", file=sys.stderr)
        return {}
    out = subprocess.run([lune, "run", "tools/icons/ids.luau"], cwd=root, capture_output=True, text=True,
                         encoding="utf-8")
    if out.returncode != 0:
        return {}
    items = json.loads(out.stdout).get("items", {})
    return {i: v.get("type") for i, v in items.items() if i.startswith("unique_")}


def source_cells(root):
    """{key: [(layer, raw 128 px cell)]} of art/icons/src (import_png.scan + cells_of, before this pass)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import atlas_index
    import import_png
    index = atlas_index.parse(os.path.join(root, "src", "shared", "Data", "ItemIconAtlas.luau"))
    found = import_png.scan(os.path.join(root, "art", "icons", "src"), index["icons"])
    return index, {key: import_png.cells_of(key, layers) for key, layers in found.items()}


def enhance_atlases(root, out_dir, types=None):
    """The picture atlases (sheets after SVG_SHEETS) packed from art/icons/src with this pass, in the cells of the
    current index (Data/ItemIconAtlas.luau), so only the asset ids change after the upload. Returns file names."""
    index, cells = source_cells(root)
    types = item_types(root) if types is None else types
    missing = sorted(set(index["png"]) - set(cells))
    if missing:
        raise SystemExit("Klucze w atlasie bez pliku w art/icons/src (uruchom import_png.py): " + ", ".join(missing))
    sheets = {}
    for key, e in index["png"].items():
        for L, (layer, img) in zip(e["layers"], cells[key]):
            dst = sheets.setdefault(L["sheet"], Image.new("RGBA", (1024, 1024), (0, 0, 0, 0)))
            dst.paste(enhance(img, key, types, layer), (L["x"], L["y"]))
    os.makedirs(out_dir, exist_ok=True)
    names = []
    for n in sorted(sheets):
        name = f"items_{n}.png"
        sheets[n].save(os.path.join(out_dir, name), format="PNG", optimize=True)
        names.append(name)
    return names


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("atlases", "sample"):
        sys.exit("python3 tools/icons/enhance.py atlases <out_dir> | sample <out.png>")
    root = _root()
    if sys.argv[1] == "atlases":
        for name in enhance_atlases(root, sys.argv[2]):
            print(name)
    else:
        import enhance_sample
        enhance_sample.sample(root, sys.argv[2], item_types(root))


if __name__ == "__main__":
    main()
