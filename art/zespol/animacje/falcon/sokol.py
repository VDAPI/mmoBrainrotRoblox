"""Shared by the falcon specs: frostTrap/noga.py keys (legs, both arms) with the head kept upright on a leaning body."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frostTrap"))
import kin  # noqa: E402
import noga  # noqa: E402


def key(*a, **more):
    k = noga.key(*a, **more)
    pose = k[3]["pose"]

    def roll(z):
        pose["neck"][2] = z
        return abs(kin.ap(kin.worlds(pose)["neck"], (1, 0, 0), 0)[1])

    pose["neck"][2] = min(range(-25, 26), key=roll)
    return k


solve = noga.solve


def solve_low(keys, start, mode, kind):
    """solve(), the right leg again through kin.solve_leg: no winding hip when the thigh passes the level in a deep crouch."""
    keys = solve(keys, start, mode, kind)
    for _, _, _, sp in keys:
        kin.solve_leg(sp["pose"], "r", kin.ankle(sp["pose"], "r"))
    return keys
