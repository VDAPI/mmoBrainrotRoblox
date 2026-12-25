"""Meadows, tier 10 (bandits): raven feathers of dark steel and brass, rubies, a red ribbon."""
import laki
from geo import *
from mats import *

MATS = {
    "podklad": metal("#5a4c44", lo="#241c18", wear="#988878"),
    "mosiadz": metal("#a07a34", lo="#38260a", wear="#ecc878", edge="#ffe3a0", engrave=0.4, scale=0.5, hammer=0.3, rough=0.32, metallic=0.6),
    "kruk": metal("#34323a", lo="#0d0c10", wear="#8d8a98", edge="#b9b6c6", engrave=0.55, pattern="feathers", scale=1.0, hammer=0.1, rough=0.36),
    "krew": metal("#9c1a18", lo="#350505", wear="#ff7a5e", edge="#ffc07a", engrave=0.55, pattern="feathers", scale=1.0, hammer=0.1, rough=0.3, metallic=0.5),
    "rubin": gem("#c20d18", lo="#4a0206", core="#ff6a5a", veins=0.5, scale=0.6),
    "blask": gem("#ff3a30", lo="#b80a10", core="#ffb09a", veins=0.5, scale=0.8),
    "wstega": cloth("#a3161a", lo="#3a0507", wear="#e0504a"),
}


def plume(mat):
    """A raven's feather with a brass quill."""
    vane = turned([(0, 0), (0.1, 0.12), (0.145, 0.38), (0.1, 0.64), (0, 0.9)], mat, sides=4, flat=0.22, smooth=False).move(0, 0.1, 0)
    return join(vane, horn([(0, 0, 0), (0.01, 0.45, 0.0), (0.07, 0.8, 0)], 0.034, "mosiadz", sides=3, n=4))


MOTIF = dict(spur=lambda: plume("kruk"), noble=lambda: plume("krew"), trim="mosiadz", gem="rubin", glow="blask", cloth="wstega")
laki.theme(globals(), 10)
