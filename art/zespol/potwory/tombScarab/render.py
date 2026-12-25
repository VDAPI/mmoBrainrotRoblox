"""Pictures of the tomb scarab as the game would show it (run through build.py --render DIR): the exported FBX read back,
back faces cut, posed by the turns Logic/OctoMotion gives (poses.json, from pozy.luau). The scene and the posing are the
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
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.62, 0.66, 1)
    # the Wastes' ashen sand
    ramp = next(n for n in bpy.data.materials["sand"].node_tree.nodes if n.type == "VALTORGB").color_ramp
    ramp.elements[0].color, ramp.elements[1].color = (0.20, 0.155, 0.105, 1), (0.34, 0.27, 0.185, 1)
    c = (0, 1.35, -0.3)
    views = {
        "front": ((0, 2.2, -16), c, 25), "side": ((16, 2.2, -0.3), c, 25), "back": ((0, 3.4, 15.5), c, 25), "top": ((0, 17, -0.29), c, 25),
        "threequarter": ((8.0, 5.6, -11.6), c, 25), "backquarter": ((-7.4, 6.6, 11.0), c, 25),
        "closeup": ((3.0, 2.9, -7.4), (0.1, 1.6, -1.9), 26),
    }
    size = (h * 4 // 3, h)
    for name, (eye, at, fov) in views.items():
        if not only or name in only:
            R.shot(bpy, sc, cam, f"{out}/{name}.png", eye, at, fov, size)
    if not only or "game" in only:
        # the player's camera, the scarab before the player
        who = R.figure(bpy, 4.6, -5.4)
        R.shot(bpy, sc, cam, f"{out}/game.png", (1.4, 8.0, -19.0), (1.2, 2.2, -3.0), 50, (h * 16 // 9, h))
        for o in who:
            bpy.data.objects.remove(o)
    path = f"{out}/poses.json"
    if not os.path.exists(path):
        return print("no poses.json: no posed pictures")
    eyes = {"q": ((9.0, 5.4, -12.6), c, 30), "s": ((16, 3.0, -2.0), c, 30), "f": ((-3, 3.6, -15.5), c, 30), "b": ((7.4, 6.4, 12.4), c, 30)}
    for name, state in json.load(open(path)).items():
        if only and name not in only and "poses" not in only:
            continue
        R.pose(bpy, arm, state)
        for e in state.get("views", ["q"]):
            R.shot(bpy, sc, cam, f"{out}/pose_{name}_{e}.png", *eyes[e], size)
