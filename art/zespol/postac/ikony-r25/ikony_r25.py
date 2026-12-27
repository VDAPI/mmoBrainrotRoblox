"""Wardrobe tiles of the R25 mounts and pets, one camera and light as in tools/mountgear/lux_board.py (`icon`): the drakes from
the back three-quarter (their sets live on the tail and the rump), the raven with a cool rim light, the lantern horse
cropped to its lamps, the shroud stag from the front as the other stags. MG_LIBS = a folder with scipy.

    /path/to/bpy-python ikony_r25.py OUT_DIR [name ...]      OUT_DIR/mountskin_<id>_b.png (512 px, transparent)
    NAME:YAW[:PITCH[:WIDTH]] as a name = a try with another camera, saved as <name>_<yaw>_<pitch>.png
The pets: tools/pets/plansza_lis.py --mode ikona --yaw 30 (snow fox), plansza_zabka.py --mode ikona (frog)."""

import math
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
sys.path.insert(0, os.path.join(REPO, "tools", "mountgear"))
sys.path.append(os.environ.get("MG_LIBS", ""))
import bpy  # noqa: E402
import kon_kruk  # noqa: E402
import lux_view as W  # noqa: E402
import mglib  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402

DRAKE, HORSE, STAG = "mount_vaelgrath", "mount_horse", "mount_morvane"
VIEWS = {  # mount, target, yaw, pitch, width in studs, gamma, rim light (energy), fade of the bottom (px)
    "drake_obsidian": (DRAKE, (0, 3.0, 0.2), 128, 22, 8.4, 1, 0, 0),
    "drake_rider": (DRAKE, (0, 3.0, 0.2), 128, 22, 8.4, 1, 0, 0),
    "s1_frost": (DRAKE, (0, 3.0, 0.2), 128, 22, 8.4, 1, 0, 0),
    "shade": (STAG, (0, 3.9, -0.1), 42, 24, 8.4, 1.1, 0, 0),
    "raven": (HORSE, (0, 3.0, -0.2), 68, 22, 7.0, 1.3, 9, 0),
    "lantern": (HORSE, (0, 4.45, 0.45), 25, 20, 4.75, 1.1, 0, 90),
}


def rim(yaw, energy):
    """Two cool suns behind the mount, seen from the camera: they draw the edge of a black coat."""
    for turn in (145, -145):
        ob = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", "SUN"))
        bpy.context.scene.collection.objects.link(ob)
        ob.data.energy, ob.data.color, ob.data.angle = energy, (0.62, 0.76, 1.0), math.radians(12)
        a, e = math.radians(yaw + turn), math.radians(32)
        d = W.Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        ob.matrix_world = Matrix.Translation(d * 10) @ (-d).to_track_quat("-Z", "Y").to_matrix().to_4x4()


def lamplight(a):
    """A soft blue halo round the lit panes (the game has a light there), so that the lamps lead at 64 px."""
    lit = (a[..., 2] > 0.7) & (a[..., 2] - a[..., 0] > 0.18) & (a[..., 3] > 0.5)
    lit[len(a) // 2:] = False
    spot = Image.fromarray((lit * 255).astype("uint8"))
    k = sum(np.asarray(spot.filter(ImageFilter.GaussianBlur(r)), float) / 255 * g for r, g in ((9, 0.9), (26, 1.8)))
    k = np.clip(k, 0, 0.75) * (1 - a[..., 3])  # (behind the picture)
    out = a.copy()
    out[..., 3] = a[..., 3] + k
    out[..., :3] = (a[..., :3] * a[..., 3:] + np.array((0.5, 0.8, 1.0)) * k[..., None]) / np.maximum(out[..., 3:], 1e-6)
    return out


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    for arg in sys.argv[2:] or VIEWS:
        name, *cam_at = arg.split(":")
        mount, at, yaw, pitch, wide, gamma, edge, fade = VIEWS[name]
        path = f"{out}/mountskin_{name}_b.png"
        if cam_at:
            yaw, pitch, wide = [float(v) for v in cam_at] + [yaw, pitch, wide][len(cam_at):]
            path = f"{out}/{name}_{yaw:.0f}_{pitch:.0f}.png"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        body = W.body(mglib.Mount(mount), out)
        if name == "raven":
            kon_kruk.raven_coat(body)
        bpy.ops.import_scene.gltf(filepath=f"{REPO}/art/mounts/gear/gear_mountskin_{name}.glb")
        cam = W.scene((512, 512), 32)
        if edge:
            rim(yaw, edge)
        render = bpy.context.scene.render
        render.film_transparent, render.image_settings.color_mode = True, "RGBA"
        W.aim(cam, at, yaw, pitch, ortho=wide)
        render.filepath = path
        bpy.ops.render.render(write_still=True)
        a = np.asarray(Image.open(path).convert("RGBA")) / 255.0
        if gamma != 1:
            a[..., :3] = np.clip(a[..., :3] ** (1 / gamma) * 1.03, 0, 1)
        if name == "lantern":
            a = lamplight(a)
        if fade:  # cropped below: fades out, as the outfits' tiles do (tools/postac/okno/ikony.py)
            a[-fade:, :, 3] *= np.linspace(1, 0, fade)[:, None]
        Image.fromarray((a * 255).astype("uint8")).save(path)


main()
