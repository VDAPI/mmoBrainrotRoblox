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
Path(sys.argv[1]).write_text(json.dumps(out))
print(len(out))
