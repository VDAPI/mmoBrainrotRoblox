"""Writes {asset id: file} of the uploaded pictures for paint.mjs: python3 tools/uiview/images.py <out.json>"""
import json, re, sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]
out = {}
for name, asset in re.findall(r'\["([^"]+)"\] = "(rbxassetid://\d+)"', (root / "src/shared/Data/UiArtSheets.luau").read_text()):
    for path in (f"art/ui/{name}", f"art/ui/single/{name}"):
        if (root / path).exists():
            out[asset] = path
for asset, n in re.findall(r'"(rbxassetid://\d+)", -- items_(\d+)', (root / "src/shared/Data/ItemIconSheets.luau").read_text()):
    out[asset] = f"art/icons/items_{n}.png"
# the painted world map (Data/WorldPicture): cut from the wiki's copy, a quarter of the game's sharpness
try:
    from PIL import Image
    text = (root / "src/shared/Data/WorldPicture.luau").read_text()
    world = Image.open(root / "wiki/public/img/maps/world-painted.webp").convert("RGB")
    frame = {k: int(v) for k, v in re.findall(r"(\w) = (-?\d+)", re.search(r"FRAME = {(.*)}", text)[1])}
    scale, folder = world.width / frame["w"], Path(sys.argv[1]).parent / "uiview-world"
    folder.mkdir(exist_ok=True)
    def cut(asset, x, z, w, h):
        left, top = (x - frame["x"]) * scale, (z - frame["z"]) * scale
        file = folder / (asset.rsplit("/", 1)[1] + ".jpg")
        world.crop((int(left), int(top), int(left + w * scale), int(top + h * scale))).save(file, quality=92)
        out[asset] = str(file)
    cut(re.search(r'OVERVIEW = "([^"]+)"', text)[1], frame["x"], frame["z"], frame["w"], frame["h"])
    for i, asset in enumerate(re.findall(r'"(rbxassetid://\d+)"', re.search(r"TILES = {(.*?)}", text, re.S)[1])):
        cut(asset, frame["x"] + i % 4 * 2048, frame["z"] + i // 4 * 2048, 2048, 2048)
    city = re.search(r'CITY.*id = "([^"]+)", x = (-?\d+), z = (-?\d+), w = (\d+), h = (\d+)', text)
    cut(city[1], *map(int, city.groups()[1:]))
except ImportError:
    print("no Pillow: the world map stays empty")
Path(sys.argv[1]).write_text(json.dumps(out))
print(len(out))
