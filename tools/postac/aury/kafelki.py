"""The shop pictures of the auras: the aura itself (aura.py, a moment of the wardrobe) round the dark cloaked figure of
the other wardrobe tiles (tools/icons/make_cosmetic_icons.py), with its glow.

    python kafelki.py STYLES.json OUTDIR [ID ...]        # STYLES: tools/icons/cosmetic_styles.luau -> OUTDIR/<id>.png
"""

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "icons")]
from aura import Aura, Plate, lin, rgb, srgb  # noqa: E402
from make_cosmetic_icons import mask_image  # noqa: E402

SIZE = 512
FAR, RISE = 22.0, 0.2
LOW, HIGH = -3.6, 5.2  # studs of the root's frame at the lower and upper edge of the tile
MOMENT = 1.7
MOMENTS = {"aura_arena_storm": 5.6, "aura_vip_bloodrose": 4.7}  # an uneven cloud, two roses alike
# a sign that reaches higher needs a higher upper edge; a dim one more light in a small picture
TOPS = {
    "aura_arena_storm": 6.0,
    "aura_s2_duskmist": 6.2,
    "aura_vip_hearth": 6.3,
    "aura_s1_starfrost": 5.8,
    "aura_arena_diamond": 5.7,
}
GAINS = {"aura_shadow": 3.0, "aura_gold": 2.2, "aura_gladiator": 1.8, "aura_arena_storm": 1.4}
TINTS = {"aura_shadow": (0.62, 0.42, 1.1)}  # the wardrobe's light washes the violet out


# half the width of the hooded cloak, by studs below the crown
HOOD = ((0, 0.0), (0.05, 0.16), (0.2, 0.34), (0.45, 0.46), (0.75, 0.45), (0.98, 0.37))
CLOAK = ((0.96, 0.36), (1.1, 0.62), (1.28, 0.9), (1.55, 1.04), (2.2, 1.06), (3.2, 1.08), (4.4, 1.2), (5.3, 1.34))


def figure(d, k, cx, top, scale):
    for shape in (HOOD, CLOAK):
        ys = np.linspace(shape[0][0], shape[-1][0], 60)
        xs = np.interp(ys, *zip(*shape))
        side = [((cx + x * scale) * k, (top + y * scale) * k) for x, y in zip(xs, ys)]
        d.polygon(side + [(2 * cx * k - x, y) for x, y in reversed(side)], fill=255)


def folds(top, scale):
    """How much light the cloak's folds and the hood's edge catch (0..1), brighter towards the hem."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    y, x = (yy - top) / scale, (xx - SIZE / 2) / scale
    wide = np.interp(y, *zip(*CLOAK))
    u = np.clip(x / np.maximum(wide, 0.1), -1, 1)
    waves = np.clip(np.cos(u * 11 + np.sign(u) * 0.6), 0, 1) ** 5 * (0.35 + 0.65 * np.abs(u))
    cloth = waves * np.clip((y - 1.3) / 2.2, 0, 1)
    hood = np.exp(-(((np.hypot(x / 0.3, (y - 0.56) / 0.36)) - 1) / 0.14) ** 2) * (y < 0.98)
    return np.maximum(cloth * 0.8, hood * 0.7)


class Tile(Plate):
    """A plate without a render: the figure is a flat shape a little before its middle."""

    def __init__(self, c1, c2, high):
        up = np.array([0, math.sin(RISE), math.cos(RISE)])
        to = np.array([0, -math.cos(RISE), math.sin(RISE)])
        right = np.array([1.0, 0, 0])
        self.sky, self.right, self.up, self.to = "garderoba", right, up, to
        self.focal = SIZE / (high - LOW) * FAR
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2] = right, up, to
        m[:3, 3] = np.array([0, 1.0, (LOW + high) / 2]) + to * FAR
        self.cam = np.linalg.inv(m)
        self.depth = np.full((SIZE, SIZE), np.inf, dtype=np.float32)
        scale = self.focal / FAR
        _, feet, _ = self.project((0, -3.0, 0))
        fig = mask_image(lambda d, k: figure(d, k, SIZE / 2, feet - 5.3 * scale, scale), SIZE)
        self.figure = np.asarray(fig, dtype=np.float32) / 255
        # an upright front: the higher, the nearer to a camera that looks down
        front = np.array([self.project((0, y, -0.7))[1:] for y in (high, LOW)])
        rows = np.interp(np.arange(SIZE), front[:, 0], front[:, 1]).astype(np.float32)
        self.depth = np.where(self.figure > 0.5, rows[:, None], self.depth)
        yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) / SIZE
        self.low = np.clip((yy * SIZE - feet + 4.3 * scale) / (0.3 * scale), 0, 1)  # from the shoulders down
        glow = np.clip(1 - np.hypot(xx - 0.5, yy - 0.45) / 0.62, 0, 1) ** 1.6
        tint = c1 * 0.6 + c2 * 0.4
        back = np.array([0.045, 0.04, 0.055]) + tint * (0.2 * glow)[:, :, None]
        edge = np.asarray(fig.filter(ImageFilter.GaussianBlur(5)), dtype=np.float32) / 255
        rim = np.clip(edge - self.figure * 0.85, 0, 1)[:, :, None]
        back = back + (c1 * 0.7 + c2 * 0.3) * rim * 1.7
        a = self.figure[:, :, None]
        cloth = np.array([0.03, 0.028, 0.04]) + (c1 * 0.7 + c2 * 0.3) * 0.26 * folds(feet - 5.3 * scale, scale)[:, :, None]
        self.rgb = lin(np.clip(back * (1 - a) + cloth * a, 0, 1)).astype(np.float32)


def tile(styles, id_):
    aura = Aura(styles, id_)
    plate = Tile(*aura.c, TOPS.get(id_, HIGH))
    img = aura.draw(plate, MOMENTS.get(id_, MOMENT))
    seen = lin(np.asarray(img, dtype=np.float32) / 255)
    own = np.clip(seen - plate.rgb, 0, 1) * GAINS.get(id_, 1.35) * np.array(TINTS.get(id_, (1, 1, 1)))
    # the light the effect throws round itself; on the cloak only near its outline, brighter low down, never on the face
    small = Image.fromarray((np.clip(own, 0, 1) * 255).astype(np.uint8)).resize((128, 128), Image.BOX)
    halo = sum(
        np.asarray(small.filter(ImageFilter.GaussianBlur(r)).resize((SIZE, SIZE), Image.BICUBIC), dtype=np.float32) / 255
        for r in (3, 11)
    )
    inside = Image.fromarray((plate.figure * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))
    edge = np.clip(2 - 2 * np.asarray(inside, dtype=np.float32) / 255, 0, 1) * plate.low
    lit = plate.rgb + own + halo * (0.6 * (1 - plate.figure) + 0.9 * plate.figure * edge)[:, :, None]
    return Image.fromarray((srgb(lit) * 255 + 0.5).astype(np.uint8))


def main(styles, out, *ids):
    every = [c["id"] for c in json.load(open(styles))["cosmetics"] if c["id"].startswith("aura_")]
    os.makedirs(out, exist_ok=True)
    for id_ in ids or every:
        tile(styles, id_).save(f"{out}/{id_}.png")


if __name__ == "__main__":
    main(*sys.argv[1:])
