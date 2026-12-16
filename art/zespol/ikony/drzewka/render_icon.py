# Prototype: game-icons silhouette -> painted "iron and amber" talent icon (256 px)
import re, sys, json, io, math
import numpy as np, cairosvg
from PIL import Image, ImageFilter, ImageChops
GI = "/home/user/scratch/gi/gi_repo/"
S = 256
def mask_of(name, size, pad):
    svg = open(GI + name, encoding="utf8").read()
    svg = svg.replace('<path d="M0 0h512v512H0z"/>', '')
    inner = size - 2 * pad
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=inner, output_height=inner)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    a = np.array(im)[:, :, 3]
    m = Image.new("L", (size, size), 0); m.paste(Image.fromarray(a), (pad, pad))
    return m
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
rng = np.random.default_rng(7)
NOISE = None
def noise(size):
    global NOISE
    if NOISE is None:
        n = rng.random((size // 8, size // 8))
        n = np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), float) / 255
        f = rng.random((size, size))
        NOISE = 0.7 * n + 0.3 * f
    return NOISE
def render(name, glow="#e0a040", metal="steel", bg="#1a2333", size=S, keystone=False):
    ss = size * 2
    pad = int(ss * 0.17)
    m = mask_of(name, ss, pad)
    mf = np.array(m, float) / 255
    yy, xx = np.mgrid[0:ss, 0:ss] / ss
    # background: dark radial with theme glow, noise, vignette
    bgc = hexc(bg); gc = hexc(glow)
    r = np.sqrt((xx - 0.5) ** 2 + (yy - 0.45) ** 2)
    nz = np.array(Image.fromarray((noise(size) * 255).astype(np.uint8)).resize((ss, ss)), float) / 255
    base = bgc[None, None, :] * (1.0 - 0.9 * r[..., None]) * (0.85 + 0.3 * nz[..., None])
    halo = np.clip(1 - r / 0.55, 0, 1) ** 2
    img = base + gc[None, None, :] * halo[..., None] * (0.55 if keystone else 0.38)
    # outer glow of the symbol
    gl = np.array(m.filter(ImageFilter.GaussianBlur(ss * 0.05)), float) / 255
    img = img + gc[None, None, :] * gl[..., None] * (1.1 if keystone else 0.8)
    # drop shadow (dark) under symbol
    sh = np.array(m.filter(ImageFilter.GaussianBlur(ss * 0.012)), float) / 255
    sh = np.roll(np.roll(sh, int(ss * 0.012), 0), int(ss * 0.008), 1)
    img = img * (1 - 0.75 * sh[..., None])
    # metal fill: vertical gradient + bevel from blurred mask gradient
    if metal == "gold":
        top, mid, bot = hexc("#fff1c4"), hexc("#e6aa48"), hexc("#7a4612")
    else:
        top, mid, bot = hexc("#f4f1ea"), hexc("#a9adb3"), hexc("#3f444c")
    t = yy
    fill = np.where(t[..., None] < 0.5, top + (mid - top) * (t[..., None] / 0.5), mid + (bot - mid) * ((t[..., None] - 0.5) / 0.5))
    bl = np.array(m.filter(ImageFilter.GaussianBlur(ss * 0.008)), float) / 255
    gy, gx = np.gradient(bl)
    light = np.clip((-gx * 0.6 - gy * 0.8) * ss * 0.06, -1, 1)
    fill = fill * (1 + 0.55 * light[..., None]) + 40 * np.clip(light, 0, 1)[..., None]
    # amber rim light on edges
    edge = np.clip(bl * (1 - bl) * 4, 0, 1)
    fill = fill + gc[None, None, :] * edge[..., None] * 0.45
    fill = fill * (0.92 + 0.16 * nz[..., None])
    # dark outline
    ol = np.array(m.filter(ImageFilter.MaxFilter(7)), float) / 255
    img = img * (1 - ol[..., None] * 0.85) + hexc("#0b0b0e") * ol[..., None] * 0.85 * 0
    img = img * (1 - mf[..., None]) + fill * mf[..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)
    out = Image.fromarray(img, "RGB").resize((size, size), Image.LANCZOS)
    return out
if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); outdir = sys.argv[2]
    import os; os.makedirs(outdir, exist_ok=True)
    for it in spec:
        render(it["icon"], it.get("glow", "#e0a040"), it.get("metal", "steel"), it.get("bg", "#1a2333"), keystone=it.get("keystone", False)).save(f"{outdir}/{it['id']}.png")
