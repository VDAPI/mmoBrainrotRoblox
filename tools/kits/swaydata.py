"""Data/ClassKits.SWAY read from the Luau source (pure Python, for tools/kits/fitting.py and fold_parts.py): every
hanging piece's hinge (kit frame, Roblox axes), side, amplitude and folds (heights, top to bottom; [] = one board)."""

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(os.path.dirname(HERE)), "src", "shared", "Data")

NUM = r"(-?[\d.]+)"
CALL = (r"sway\(\{\s*" + NUM + r",\s*" + NUM + r",\s*" + NUM + r"\s*\},\s*\"(\w+)\",\s*" + NUM
        + r"(?:,\s*(\{[^}]*\}|\w+))?\s*\)")
LISTS = {}  # local NAME = { -1.95, ... }: the fold lists the sway calls name


def _heights(text):
    return [float(v) for v in text.strip("{} ").split(",") if v.strip()]


def _entry(m, first):
    g = [m.group(first + k) for k in range(6)]
    folds = []
    if g[5]:
        folds = _heights(g[5]) if g[5].startswith("{") else list(LISTS[g[5]])
    return {"hinge": (float(g[0]), float(g[1]), float(g[2])), "side": g[3], "amp": float(g[4]), "folds": folds}


def sway_table(path=None):
    src = open(path or os.path.join(DATA, "ClassKits.luau"), encoding="utf8").read()
    LISTS.clear()
    for m in re.finditer(r"local (\w+) = (\{\s*-?[\d.]+(?:\s*,\s*-?[\d.]+)*\s*\})\n", src):
        LISTS[m.group(1)] = _heights(m.group(2))
    named = {}
    for m in re.finditer(r"local (\w+) = " + CALL, src):
        named[m.group(1)] = _entry(m, 2)
    body = src[src.index("ClassKits.SWAY = table.freeze({"):]
    body = body[: body.index("} :: { [string]: Sway })")]
    out = {}
    for line in body.splitlines():
        m = re.match(r"\s*\[?\"?([\w\-]+)\"?\]? = (\w+),", line)
        if m and m.group(2) in named:
            out[m.group(1)] = named[m.group(2)]
            continue
        m = re.match(r"\s*\[?\"?([\w\-]+)\"?\]? = " + CALL, line)
        if m:
            out[m.group(1)] = _entry(m, 2)
    return out


def fold_of(name):
    """(the piece a fold segment was cut from, its segment) for `fold_<kit>-<piece>_<k>`, else (name, None)."""
    m = re.match(r"^fold_[A-Za-z0-9_]+-(.+)_(\d+)$", name)
    if m:
        return m.group(1), int(m.group(2))
    return name, None
