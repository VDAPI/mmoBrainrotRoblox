"""Builds pets: `python build.py fox [--quick] [--no-preview] [--out DIR]` (Blender's bpy as a module, Python 3.13).
Output: <out>/<pet id>.glb, the colour and normal PNGs, the rig dump JSON and preview contact sheets."""

import argparse
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import creature  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pets', nargs='+')
    ap.add_argument('--out', default='/tmp/pets_out/build')
    ap.add_argument('--quick', action='store_true')
    ap.add_argument('--no-preview', action='store_true')
    ap.add_argument('--size', type=int, default=1024)
    a = ap.parse_args()
    for name in a.pets:
        mod = importlib.import_module(f'spec_{name}')
        for spec in getattr(mod, 'SPECS', [getattr(mod, 'SPEC', mod)]):  # SPECS: one species, several pets (wolf)
            creature.build(spec, a.out, size=a.size, preview=not a.no_preview, quick=a.quick)


if __name__ == '__main__':
    main()
