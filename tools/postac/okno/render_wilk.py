"""The two wolves for the wardrobe's tiles, turned like the other pets and whole in the frame (their own v3 icons cut a
paw, and show the Dusk Wolf from behind): bpy-python render_wilk.py OUT_DIR [WOLF_TOOLS] -> OUT_DIR/pet_wolf_<ice|dusk>.png

WOLF_TOOLS: the folder of plansza_wilk.py (tools/pets of the pet_wilk package), whose light and materials it uses.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
sys.path.insert(0, sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "..", "pets"))
import plansza_wilk as pw  # noqa: E402

for model, _ in pw.MODELS:
    sc = pw.scene(48)
    pw.load(f"/mnt/project-files/zespol/postac/R06/pet_wilk/v3_{model}.glb")
    pw.bpy.data.objects["__floor"].hide_render = True
    sc.render.film_transparent = True
    c = (0, 0.1, 1.1)
    pw.shoot(f"{OUT}/{model}.png", pw.around(c, 8.6, 42, 19), c, 768, 768)
