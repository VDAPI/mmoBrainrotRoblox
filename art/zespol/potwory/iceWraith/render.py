"""Pictures of the ice wraith as the game would show it (run through build.py --render DIR): the exported FBX read back,
back faces cut, posed by the turns Logic/SpiritMotion gives (poses.json, from pozy.luau). The scene and the posing are
the shore crab's (../shoreCrab/render.py). It stands on the Peaks' snow in the evening's blue light; the pictures `snow`
and `snowgame` are against bright noon snow and a white slope. ONLY=name,name renders those alone; SIZE=n sets the
pictures' height; BONES=1 prints the lowest vertex of every pose."""
import json, os
from build import HERE, NAME, sibling

R = sibling("render.py", "crab_render")


def main(out):
    os.makedirs(out, exist_ok=True)
    only = os.environ["ONLY"].split(",") if os.environ.get("ONLY") else None
    h = int(os.environ.get("SIZE", 720))
    bpy, sc, ob, arm, cam = R.scene()
    sc.render.threads_mode, sc.render.threads = "FIXED", 2
    sky = sc.world.node_tree.nodes["Background"]
    ramp = next(n for n in bpy.data.materials["sand"].node_tree.nodes if n.type == "VALTORGB").color_ramp

    def ground(a, b, air, power):
        ramp.elements[0].color, ramp.elements[1].color = (*a, 1), (*b, 1)
        sky.inputs[0].default_value, sky.inputs[1].default_value = (*air, 1), power
    evening = ((0.30, 0.36, 0.46), (0.42, 0.48, 0.58), (0.42, 0.54, 0.74), 0.75)
    noon = ((0.80, 0.86, 0.93), (0.90, 0.94, 0.98), (0.80, 0.88, 0.97), 0.85)
    ground(*evening)
    c = (0, 3.3, 0)
    views = {
        "front": ((0, 3.9, -19), c, 24), "side": ((19, 3.9, 0), c, 24), "back": ((0, 4.5, 19), c, 24),
        "threequarter": ((9.5, 5.4, -14.5), c, 24), "backquarter": ((-10, 7.0, 14), c, 24),
        "closeup": ((2.2, 5.3, -6.6), (0.0, 4.9, -0.2), 26),
    }
    size = (h, h)
    for name, (eye, at, fov) in views.items():
        if not only or name in only:
            R.shot(bpy, sc, cam, f"{out}/{name}.png", eye, at, fov, size)
    if not only or "game" in only or "snowgame" in only:
        who = R.figure(bpy, 4.6, -5.0)
        for name in ("game", "snowgame"):
            if not only or name in only:
                ground(*(noon if name == "snowgame" else evening))
                R.shot(bpy, sc, cam, f"{out}/{name}.png", (1.4, 9.2, -21.0), (1.2, 3.2, -3.0), 50, (h * 16 // 9, h))
        for o in who:
            bpy.data.objects.remove(o)
    if not only or "snow" in only:
        ground(*noon)
        R.shot(bpy, sc, cam, f"{out}/snow.png", *views["threequarter"], size)
    ground(*evening)
    path = f"{out}/poses.json"
    if not os.path.exists(path):
        return print("no poses.json: no posed pictures")
    eyes = {"q": ((11, 6.4, -17), c, 30), "s": ((20, 4.4, -2.0), c, 30), "f": ((-3, 4.6, -20), c, 30), "b": ((9, 7, 18), c, 30)}
    for name, state in json.load(open(path)).items():
        if only and name not in only and "poses" not in only:
            continue
        R.pose(bpy, arm, state)
        if os.environ.get("BONES"):
            seen = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            low = min((ob.matrix_world @ v.co).z for v in seen.vertices)
            print(f"LOWEST {name} {low:.3f}", flush=True)
        for e in state.get("views", ["q"]):
            if e in eyes:
                R.shot(bpy, sc, cam, f"{out}/pose_{name}_{e}.png", *eyes[e], size)
