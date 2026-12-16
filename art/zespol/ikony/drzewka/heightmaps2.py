# v2: symbol height + optional heraldic plate (heads) + cut-corner frame (keystones); mask = metal parts; glow = thin halo
import sys, io, json, numpy as np, cairosvg
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage
GI = "/home/user/scratch/gi/gi_repo/"
S = 512
def sym(name, pad_frac):
    svg = open(GI + name, encoding="utf8").read().replace('<path d="M0 0h512v512H0z"/>', '')
    pad = int(S * pad_frac); inner = S - 2 * pad
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=inner, output_height=inner)
    a = np.array(Image.open(io.BytesIO(png)).convert("RGBA"))[:, :, 3]
    m = Image.new("L", (S, S), 0); m.paste(Image.fromarray(a), (pad, pad)); return m
def bevel(m, r1=3, r2=8):
    mf = np.array(m, float) / 255
    b1 = np.array(m.filter(ImageFilter.GaussianBlur(r1)), float) / 255
    b2 = np.array(m.filter(ImageFilter.GaussianBlur(r2)), float) / 255
    h = mf * (0.55 + 0.45 * np.clip(b2 * 1.6 - 0.3, 0, 1))
    return 0.6 * h + 0.4 * b1 * mf
def build(it, out):
    kind = it["kind"]
    head = kind == "head"; key = it["keystone"]
    pad = 0.2 if head else (0.19 if key else 0.15)
    m = sym(it["icon"], pad)
    h = bevel(m)
    metal = np.array(m, float) / 255
    plate = np.zeros((S, S))
    if head:
        p = Image.new("L", (S, S), 0); d = ImageDraw.Draw(p)
        x0, x1, y0 = 0.17 * S, 0.83 * S, 0.1 * S
        pts = [(x0, y0), (x1, y0), (x1, 0.52 * S)]
        for t in np.linspace(0, 1, 24):
            pts.append((x1 - (x1 - S / 2) * t, 0.52 * S + (0.92 * S - 0.52 * S) * np.sin(t * np.pi / 2)))
        for t in np.linspace(1, 0, 24):
            pts.append((x0 + (S / 2 - x0) * t, 0.52 * S + (0.92 * S - 0.52 * S) * np.sin(t * np.pi / 2)))
        d.polygon(pts, fill=255)
        plate = bevel(p, 2, 6) * 0.35
        # plate rim (metal)
        rim = np.array(p, float) / 255 - np.array(p.filter(ImageFilter.MinFilter(17)), float) / 255
        rim = np.clip(rim, 0, 1)
        metal = np.maximum(metal, rim)
        plate = plate + rim * 0.12
    if key:
        f = Image.new("L", (S, S), 0); d = ImageDraw.Draw(f)
        c, a, b = 0.06 * S, 0.06 * S, 0.94 * S; k = 0.12 * S
        oct_ = [(a + k, a), (b - k, a), (b, a + k), (b, b - k), (b - k, b), (a + k, b), (a, b - k), (a, a + k)]
        d.polygon(oct_, outline=255, width=14)
        for (x, y) in [(a + k * 0.9, a + 22), (b - k * 0.9, a + 22), (a + k * 0.9, b - 22), (b - k * 0.9, b - 22)]:
            pass
        fr = bevel(f, 2, 4) * 0.8
        h = np.maximum(h, fr); metal = np.maximum(metal, np.array(f, float) / 255)
    hh = np.maximum(h, plate)
    Image.fromarray((np.clip(hh, 0, 1) * 255).astype(np.uint8)).save(f"{out}/{it['id']}_h.png")
    Image.fromarray((np.clip(metal, 0, 1) * 255).astype(np.uint8)).save(f"{out}/{it['id']}_m.png")
    filled = ndimage.binary_fill_holes(np.array(m) > 128).astype(float)
    g = np.array(Image.fromarray((filled * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(10)), float)
    g = np.clip(g * 1.4, 0, 255) * (1 - filled)
    Image.fromarray(g.astype('uint8')).save(f"{out}/{it['id']}_g.png")
if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); out = sys.argv[2]
    for it in spec: build(it, out)
