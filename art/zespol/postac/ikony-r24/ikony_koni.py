"""Wardrobe tiles of three horses whose own boards show them from behind: from the front, as every other mount (same camera, lights
and size as tools/mountgear/lux_board.py). MG_LIBS = a folder with scipy.

    /path/to/bpy-python ikony_koni.py OUT_DIR        OUT_DIR/mountskin_<id>_b.png (512 px, transparent)
"""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
sys.path.insert(0, os.path.join(REPO, "tools", "mountgear"))
sys.path.append(os.environ.get("MG_LIBS", ""))
import bpy  # noqa: E402
import kon_gladiator  # noqa: E402
import kon_kruk  # noqa: E402
import lux_view as W  # noqa: E402
import mglib  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

VIEWS = {  # coat, target, yaw, width in studs, gamma (the raven is black on a dark tile)
    "gladiator": (kon_gladiator.gladiator_coat, (0, 3.05, -0.2), 42, 7.2, 1),
    "raven": (kon_kruk.raven_coat, (0, 3.0, -0.2), 68, 7.0, 1.25),
    "ivory": (lambda body: body, (0, 3.0, -0.3), 42, 6.8, 1),
}
out = os.path.abspath(sys.argv[1])
os.makedirs(out, exist_ok=True)
for name, (coat, at, yaw, wide, gamma) in VIEWS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    coat(W.body(mglib.Mount("mount_horse"), out))
    bpy.ops.import_scene.gltf(filepath=f"{REPO}/art/mounts/gear/gear_mountskin_{name}.glb")
    cam = W.scene((512, 512), 32)
    render = bpy.context.scene.render
    render.film_transparent, render.image_settings.color_mode = True, "RGBA"
    W.aim(cam, at, yaw, 24 if yaw == 42 else 22, ortho=wide)
    render.filepath = path = f"{out}/mountskin_{name}_b.png"
    bpy.ops.render.render(write_still=True)
    if gamma != 1:
        a = np.asarray(Image.open(path).convert("RGBA")) / 255.0
        a[..., :3] = np.clip(a[..., :3] ** (1 / gamma) * 1.03, 0, 1)
        Image.fromarray((a * 255).astype("uint8")).save(path)
