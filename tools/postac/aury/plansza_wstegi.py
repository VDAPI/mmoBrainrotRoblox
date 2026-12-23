"""One review board from the frames of render.py: plansza_wstegi.py OUT.png COLUMNS "label=frame.png" ... A frame of the player's
camera gets a corner at its true size on a 1080p screen (35 studs, 70 degrees: 22 px a stud)."""
import sys

from PIL import Image, ImageDraw, ImageFont

out, cols, cells = sys.argv[1], int(sys.argv[2]), [c.split("=", 1) for c in sys.argv[3:]]
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
pics = [(label, Image.open(path).convert("RGB"), "_gra_" in path) for label, path in cells]
w, h = pics[0][1].size
rows = -(-len(pics) // cols)
board = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 34) + 8), (27, 29, 36))
draw = ImageDraw.Draw(board)
for i, (label, pic, far) in enumerate(pics):
    x, y = 8 + (i % cols) * (w + 8), 8 + (i // cols) * (h + 34)
    board.paste(pic, (x, y))
    if far:
        true = round(9.2 * 1080 / (2 * 35 * 0.7002)) / h
        small = pic.resize((round(w * true), round(h * true)), Image.LANCZOS)
        small = small.crop((small.width // 6, small.height // 8, small.width * 5 // 6, small.height))
        board.paste(small, (x + w - small.width - 4, y + 4))
        draw.rectangle((x + w - small.width - 5, y + 3, x + w - 4, y + 4 + small.height), outline=(200, 200, 200))
    draw.text((x + 6, y + h + 6), label, fill=(232, 228, 215), font=font)
board.save(out)
