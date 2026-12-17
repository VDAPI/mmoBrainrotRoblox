"""PPM -> PNG for tools/maps/relief_png.luau: python3 tools/maps/relief_png.py <dir> (converts every .ppm there)."""
import pathlib
import sys

from PIL import Image

folder = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "relief-out")
for ppm in sorted(folder.glob("*.ppm")):
    Image.open(ppm).save(ppm.with_suffix(".png"), optimize=True)
    ppm.unlink()
    print(ppm.with_suffix(".png"))
