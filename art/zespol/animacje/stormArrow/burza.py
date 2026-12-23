"""Shared bits of the stormArrow specs: the arms and legs of ../drawBead/muszka.py on a body that may also spin.
keys(..., turns = {t: degrees}) solves every row as if the body had not turned (hands, aim, feet and face in the body's own
frame) and then adds the turn to the root's yaw, so a foot under the origin is the pivot of the spin."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "drawBead"))
import muszka
from muszka import A, Bow, C, Crossbow, E, S  # noqa: F401
import kin


def keys(rig, rows, start, looks=None, mode="upright", turns=None, rolls=None):
    out = muszka.keys(rig, rows, start, looks or [(0, 0)] * len(rows), rolls or {}, mode)
    for t, _, _, sp in out:
        sp["pose"]["root"][1] += (turns or {}).get(t, 0)
    return out
