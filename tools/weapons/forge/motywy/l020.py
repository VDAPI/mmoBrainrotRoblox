"""Meadows, tier 20 (Grimrok's guard): forged steel claws, emeralds, a dark green ribbon."""
import laki
from geo import *
from mats import *

MATS = {
    "podklad": metal("#55524c", lo="#22201d", wear="#94908a"),
    "stal": metal("#8c8a86", lo="#2a2927", wear="#dedbd4", edge="#f2efe8", engrave=0.4, scale=0.5, hammer=0.25, rough=0.3),
    "szpon": metal("#57524c", lo="#1a1816", wear="#b8b2a8", edge="#d8d2c6", hammer=0.4, rough=0.36),
    "jasny": metal("#b9bcb6", lo="#3f4a3c", wear="#f4f7ee", edge="#ffffff", engrave=0.35, scale=0.6, hammer=0.12, rough=0.24),
    "szmaragd": gem("#1c9c30", lo="#043f10", core="#86f07c", veins=0.6, scale=0.6),
    "blask": gem("#5cf04a", lo="#12a020", core="#d6ffc0", veins=0.5, scale=0.8),
    "wstega": cloth("#234a26", lo="#0b1c0d", wear="#5c8f58"),
}


def claw(mat):
    """A forged claw with a ridge and a steel cuff."""
    a = horn([(0, 0, 0), (0.1, 0.34, 0), (0.08, 0.7, 0), (-0.08, 1.0, 0)], 0.12, mat, sides=5, n=5, flat=0.6)
    return join(a, turned([(0.11, -0.02), (0.155, 0.05), (0.11, 0.16)], "stal", sides=5, flat=0.75, e=0.7))


MOTIF = dict(spur=lambda: claw("szpon"), noble=lambda: claw("jasny"), trim="stal", gem="szmaragd", glow="blask", cloth="wstega")
laki.theme(globals(), 20)
