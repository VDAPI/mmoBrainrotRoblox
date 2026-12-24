"""Emotki sezonu 2 w stylu tools/icons/emote_icons.py (importowany, nie zmieniany): wycie wilka i wilczy uklon."""
import io
import os
import sys

import cairosvg
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, "tools", "icons"))
import emote_icons as e  # noqa: E402

OUT = os.environ.get("OUT_KOSMETYKI", "/tmp/ikony/kosmetyki/tylko_2d/kosmetyki")


def emote_s2_howl():
    c, moon = "#B8B0D8", "#F2E6B0"
    head = ("p", "M250 860 C262 740 300 660 330 590 L262 470 L400 500 C440 450 500 410 560 350 L640 214 L700 238 L716 262 L668 330 "
                 "L748 306 L770 340 C730 400 690 440 660 500 C640 600 690 720 720 860 Z", c)
    ear = ("ff", "M306 502 L386 520 L350 566 Z", "#6A5E94")
    eye = ("f", "M520 440 Q548 446 566 424", e.INK, 20)
    fur = [("f", "M420 640 L450 700 L470 640", e.INK, 14), ("f", "M520 690 L548 752 L572 690", e.INK, 14), ("f", "M400 770 L428 826 L452 770", e.INK, 14)]
    waves = [("s", f"M{800 + 46 * i} {190 - 22 * i} Q{846 + 56 * i} {270} {800 + 46 * i} {352 + 22 * i}", "#E8E0FF", 28) for i in range(2)]
    return c, [("c", 470, 440, 330, moon), ("ff", e.circ(300, 330, 46), "#D8C88A"), ("ff", e.circ(420, 210, 30), "#D8C88A"), head, ear, eye] + fur + waves


def emote_s2_wolfbow():
    c = "#8A7AC8"
    light = "#D8D0F0"
    body = [
        ("s", e.line([(760, 420), (770, 610), (720, 830)]), c, 78),
        ("s", e.line([(690, 440), (640, 640), (690, 830)]), c, 78),
        ("s", "M800 400 C900 350 920 250 880 170", c, 84),
        ("p", "M850 420 C840 330 740 320 660 380 C560 450 460 520 380 600 C340 640 350 700 400 716 C480 730 560 640 660 590 C760 560 850 540 850 420 Z", c),
        ("s", e.line([(440, 660), (330, 800), (180, 820)]), c, 74),
        ("s", e.line([(500, 640), (450, 800), (330, 850)]), c, 74),
    ]
    head = e.g("translate(330 610) rotate(24)", [
        ("p", "M96 -80 L60 -196 L-6 -110 C-60 -104 -110 -60 -130 -10 L-236 40 L-232 84 L-120 104 C-40 128 60 110 100 40 Z", c),
        ("ff", "M58 -156 L20 -108 L66 -96 Z", "#4A3E80"),
        ("ff", "M-238 40 L-200 26 L-204 70 L-234 80 Z", e.INK),
        ("f", "M-74 -10 Q-46 8 -20 -8", e.INK, 18),
        ("ff", "M-110 76 C-60 84 0 86 40 60 C20 104 -60 110 -110 98 Z", light),
    ])
    return c, body + [head, e.sparkle(250, 270, 64, light), e.sparkle(420, 180, 40, light)]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    e.EMOTES.update(emote_s2_howl=emote_s2_howl, emote_s2_wolfbow=emote_s2_wolfbow)
    for k in ("emote_s2_howl", "emote_s2_wolfbow"):
        png = cairosvg.svg2png(bytestring=e.svg(k).encode(), output_width=1024, output_height=1024)
        Image.open(io.BytesIO(png)).convert("RGB").resize((512, 512), Image.Resampling.LANCZOS).save(os.path.join(OUT, k + ".png"))
