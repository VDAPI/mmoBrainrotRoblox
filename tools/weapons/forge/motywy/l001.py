"""Meadows, tier 1 (farmers): ornaments of bronze and gold wheat, amber, an ochre ribbon."""
import laki
from geo import *
from mats import *

MATS = {
    "podklad": metal("#6d5a45", lo="#2a2018", wear="#a89070"),
    "braz": metal("#a9742f", lo="#3f260b", wear="#efc37a", edge="#ffdf9d", engrave=0.3, scale=0.6, hammer=0.4, rough=0.34, metallic=0.6),
    "klos": metal("#c08c34", lo="#553508", wear="#ffe09a", engrave=0.45, pattern="feathers", scale=0.8, hammer=0.15, rough=0.36, metallic=0.5),
    "zloto": metal("#e0ac3c", lo="#6d4408", wear="#fff0ad", edge="#fff6cf", engrave=0.4, pattern="feathers", scale=0.8, hammer=0.1, rough=0.26, metallic=0.6),
    "bursztyn": gem("#e07a10", lo="#7a3402", core="#ffc65a", veins=0.5, scale=0.6),
    "blask": gem("#ffd25a", lo="#e0951a", core="#fff3bd", veins=0.5, scale=0.8),
    "wstega": cloth("#b07a26", lo="#4a2f0c", wear="#e0b25c"),
}


def ear(mat):
    """An ear of wheat along +Y."""
    grain = turned([(0, 0), (0.072, 0.12), (0, 0.34)], mat, sides=4, flat=0.6, smooth=False)
    out = [spike(0.04, 0.95, mat, sides=3)]
    for i in range(3):
        for s in (-1, 1):
            out.append(grain.copy(twin=len(out) > 1).turn(z=-s * 26).move(s * 0.03, 0.2 + 0.17 * i, 0))
    out.append(grain.copy(twin=True).move(0, 0.7, 0))
    return join(*out)


MOTIF = dict(spur=lambda: ear("klos"), noble=lambda: ear("zloto"), trim="braz", gem="bursztyn", glow="blask", cloth="wstega")
laki.theme(globals(), 1)
