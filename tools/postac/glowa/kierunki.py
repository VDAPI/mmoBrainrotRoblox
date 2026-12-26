"""Directions of softer faces for the owner to choose from (2026-12-26): every face keeps its character.

A, B (first try): fuller cheeks, B with bigger eyes; the owner: "nadal spiczaste, dziwnie wertykalnie".
C, D (second): the whole lower face shorter and wider, a broad round chin; D goes further than C.
"""
from dataclasses import replace


def make(shape, look, d):
    s, l = shape, dict(look)
    w = s.neck > 0
    far = d == "D"
    e = (0.50 if w else 0.30) + (0.12 if far else 0)  # how much bigger the eyes get
    k = dict(
        plump=0.06 if w else 0.01, block=((0.35 if w else 0.60) + (0.45 if far else 0)),
        square=0.0 if w else 0.075, oval=0.0, taper=0.0, socket=0.68, chin_soft=0.06,
        jaw=s.jaw * 0.6 + (0.0 if w else 0.020), cheek=min(s.cheek, 0.004) * 0.6 - 0.022,
        cheek_full=max(s.cheek_full * 0.4, 0) + (0.010 if w else 0.0),
        chin_w=s.chin_w * 0.6 + (0.040 if w else 0.062) + (0.022 if far else 0),
        chin_z=s.chin_z * 0.35 - (0.045 if not far else 0.066), chin_y=-0.010 if w else 0.004,
        mouth_dz=0.012 if not far else 0.020, mound=s.mound + (0.004 if w else -0.006),
        nose_y=s.nose_y + 0.004, nose_bridge=s.nose_bridge * 0.5, nose_len=s.nose_len * 0.5 - (0.010 if not far else 0.018),
        nose_k=s.nose_k * 0.95, ridge_k=s.ridge_k * 0.84, brow=s.brow * 0.6 - 0.003,
        eye_w=min(s.eye_w * (1 + 0.17 * e), 0.272), eye_top=s.eye_top * (1 + 0.30 * e), eye_bot=s.eye_bot * (1 + 0.22 * e),
        iris=s.iris * (1 + 0.30 * e), eye_dx=0.008, look_z=s.look_z + 0.003,
        mouth_w=s.mouth_w + 0.014, lips=s.lips + 0.003)
    l.update(form_k=0.55, folds=l.get("folds", 0) * 0.7, fold_line=0.15, bags=l.get("bags", 0) * 0.6,
             forehead=l.get("forehead", 0) * 0.4, contour=0, crow=l.get("crow", 0) * 0.5, smile=l.get("smile", 0.004) + 0.003,
             nose_ink=l.get("nose_ink", 1.0) * 0.8)
    return replace(s, **k), l
