"""Pictures of the gargoyle as the game would show it (run through build.py --render DIR): the exported FBX read back,
back faces cut, posed by the turns Logic/BipedMotion gives (poses.json, from pozy.luau). The scene and the posing are the
shore crab's (../shoreCrab/render.py). ONLY=name,name renders those alone; SIZE=n sets the pictures' height."""
import json, os
from build import HERE, NAME, sibling

R = sibling("render.py", "crab_render")


def main(out):
    os.makedirs(out, exist_ok=True)
    only = os.environ["ONLY"].split(",") if os.environ.get("ONLY") else None
    h = int(os.environ.get("SIZE", 720))
    bpy, sc, ob, arm, cam = R.scene()
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.50, 0.60, 0.76, 1)
    # Duskwood's wet earth
    ramp = next(n for n in bpy.data.materials["sand"].node_tree.nodes if n.type == "VALTORGB").color_ramp
    ramp.elements[0].color, ramp.elements[1].color = (0.055, 0.060, 0.040, 1), (0.12, 0.12, 0.085, 1)
    c = (0, 3.0, 0)
    views = {
        "front": ((0, 3.6, -19), c, 24), "side": ((19, 3.6, 0), c, 24), "back": ((0, 4.2, 19), c, 24),
        "threequarter": ((9.5, 5.6, -14.5), c, 24), "backquarter": ((-10, 7.0, 14), c, 24),
        "closeup": ((2.6, 5.0, -6.8), (0.1, 4.3, -0.7), 26),
    }
    size = (h, h)
    for name, (eye, at, fov) in views.items():
        if not only or name in only:
            R.shot(bpy, sc, cam, f"{out}/{name}.png", eye, at, fov, size)
    if not only or "game" in only:
        who = R.figure(bpy, 4.6, -5.0)
        R.shot(bpy, sc, cam, f"{out}/game.png", (1.4, 9.2, -21.0), (1.2, 3.2, -3.0), 50, (h * 16 // 9, h))
        for o in who:
            bpy.data.objects.remove(o)
    path = f"{out}/poses.json"
    if not os.path.exists(path):
        return print("no poses.json: no posed pictures")
    eyes = {"q": ((11, 6.4, -17), c, 30), "s": ((20, 4.4, -2.0), c, 30), "f": ((-3, 4.6, -20), c, 30), "b": ((9, 7, 18), c, 30)}
    for name, state in json.load(open(path)).items():
        if only and name not in only and "poses" not in only:
            continue
        R.pose(bpy, arm, state)
        for e in state.get("views", ["q"]):
            R.shot(bpy, sc, cam, f"{out}/pose_{name}_{e}.png", *eyes[e], size)
