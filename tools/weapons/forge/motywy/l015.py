"""Meadows, tier 15 (goblins): crooked bone and scrap iron, toxic green glass, a moss-green rag."""
import laki
from geo import *
from mats import *

MATS = {
    "podklad": metal("#5f5a44", lo="#26241a", wear="#9c9676"),
    "zlom": metal("#7a7442", lo="#26260f", wear="#c9c283", edge="#e3dda0", engrave=0.1, scale=0.5, hammer=0.7, rough=0.46, metallic=0.6),
    "kolec": bone("#a89c6c", lo="#474020", wear="#ddd3a4", cracks=0.6, rings=0.2),
    "kiel": bone("#e2dcb4", lo="#6f7a2c", wear="#fbf8e0", cracks=0.3, rings=0.2),
    "szklo": gem("#5fa81a", lo="#1f4204", core="#c8f060", veins=0.7, scale=0.6),
    "blask": gem("#9be838", lo="#4c9c0c", core="#eaffa6", veins=0.5, scale=0.8),
    "wstega": cloth("#4f5f26", lo="#1b220a", wear="#8fa352"),
}


def fang(mat):
    """A crooked goblin fang bound with a scrap ring, a splinter beside it."""
    a = horn([(0, 0, 0), (0.09, 0.3, 0), (-0.03, 0.62, 0), (0.08, 1.0, 0)], 0.105, mat, sides=5, n=5)
    b = horn([(0.04, 0.05, 0), (0.2, 0.3, 0.02), (0.23, 0.52, 0)], 0.06, mat, sides=3, n=3)
    return join(a, b, turned([(0.11, 0.0), (0.15, 0.07), (0.1, 0.15)], "zlom", sides=5, e=0.6))


MOTIF = dict(spur=lambda: fang("kolec"), noble=lambda: fang("kiel"), trim="zlom", gem="szklo", glow="blask", cloth="wstega")
laki.theme(globals(), 15)
