"""One review board from the frames of render.py: plansza.py OUT.png COLUMNS "label=frame.png" ..."""
import sys

from PIL import Image, ImageDraw, ImageFont

out, cols, cells = sys.argv[1], int(sys.argv[2]), [c.split("=", 1) for c in sys.argv[3:]]
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
pics = [(label, Image.open(path).convert("RGB")) for label, path in cells]
w, h = pics[0][1].size
rows = -(-len(pics) // cols)
board = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 40) + 8), (27, 29, 36))
draw = ImageDraw.Draw(board)
for i, (label, pic) in enumerate(pics):
    x, y = 8 + (i % cols) * (w + 8), 8 + (i // cols) * (h + 40)
    board.paste(pic, (x, y))
    draw.text((x + 6, y + h + 6), label, fill=(232, 228, 215), font=font)
board.save(out)
