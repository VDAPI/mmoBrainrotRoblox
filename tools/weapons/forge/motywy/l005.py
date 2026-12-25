"""Meadows, tier 5 (hunters): boar tusks set in bronze, honey amber, a fur-brown ribbon."""
import laki
from geo import *
from mats import *

MATS = {
    "podklad": metal("#6d5a45", lo="#2a2018", wear="#a89070"),
    "braz": metal("#8f6331", lo="#33200c", wear="#dcae6c", edge="#f4cf92", engrave=0.3, scale=0.5, hammer=0.5, rough=0.38, metallic=0.6),
    "kiel": bone("#d9c08e", lo="#7a5528", wear="#fff3d4", cracks=0.3, rings=0.3),
    "kosc": bone("#efe2c2", lo="#a06a2c", wear="#fffaf0", cracks=0.15, rings=0.15),
    "bursztyn": gem("#f07c08", lo="#8a3200", core="#ffd063", veins=0.7, scale=0.6),
    "blask": gem("#ff9c24", lo="#d85c04", core="#ffe29a", veins=0.5, scale=0.8),
    "wstega": cloth("#7a4a26", lo="#2f1a0c", wear="#c28a55"),
}


def tusk(mat, root):
    """A curved tusk in a bronze socket."""
    a = horn([(0, 0, 0), (0.05, 0.35, 0), (0.0, 0.7, 0), (-0.14, 1.0, 0)], 0.1, mat, sides=5, n=5)
    return join(a, turned([(0.1, -0.02), (0.14, 0.04), (0.1, 0.17)], root, sides=5, e=0.7))


MOTIF = dict(spur=lambda: tusk("kiel", "braz"), noble=lambda: tusk("kosc", "braz"), trim="braz", gem="bursztyn", glow="blask", cloth="wstega")
laki.theme(globals(), 5)
