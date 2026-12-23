"""Face paints for head B: one image each, white and see-through, laid out like the face's texture (planar front,
rzezba.FACE_HALF). The game tints it with the paint colour and lays it as a Decal over the head, on every face alike.

    PAINTS[id]() -> 1024 RGBA, grey-white strokes with their alpha (the brush, worn edges)
    over(face_texture, id, colour) -> the face with its paint, for the previews
"""

import numpy as np
from PIL import Image

import malarz  # noqa: F401
import rzezba as rz  # noqa: F401

PAINTS = {}


def over(face, paint, color):
    p = np.asarray(PAINTS[paint](), float) / 255
    rgb = p[..., :3] * [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    top = Image.fromarray((np.dstack([rgb, p[..., 3]]) * 255 + 0.5).astype(np.uint8), "RGBA")
    return Image.alpha_composite(face, top)
