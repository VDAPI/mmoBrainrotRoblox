"""The faces of the creator on head B: Data/ClassLooks.FACES id -> (FaceShape, paint). See malarz.face_texture.

The ids are the saved ones; the men and women keep the names the creator gives them (Arden, Bregor, Ilva, Rennar, Andra,
Robin, Harva, Adelis). Each face has one thing you know it by.
"""

from dataclasses import replace

from rzezba import variant as V

ROSE, WINE, BARE, PEACH = (176, 78, 74), (142, 44, 52), (150, 78, 66), (190, 96, 78)

FACES = {
    # Arden: the open, even hero
    "face_calm": (V(jaw=0.012, chin_w=0.014, brow=0.006, nose_y=0.004, eye_top=0.062, eye_bot=0.044, iris=0.068),
                  dict(lash=0.45, lip_k=0.36, lips=BARE, blush=0.16, smile=0.009)),
    # Bregor: a square jaw, a heavy brow, a broken nose
    "face_stern": (V(jaw=0.040, chin_w=0.034, chin_z=0.012, brow=0.024, nose_y=0.012, nose_bridge=0.016, nose_w=0.012,
                     eye_top=0.054, eye_bot=0.036, eye_tilt=0.002, eye_hood=0.014, iris=0.061, lips=-0.006,
                     mouth_w=0.012, cheek_full=-0.022, eye_w=0.222),
                   dict(lash=0.05, blush=0.07, lip_k=0.22, lips=BARE, folds=0.50, forehead=0.40, smile=0.001,
                        stubble=0.55)),
    # Ilva: a heart-shaped face, wide eyes, a turned-up nose
    "face_young": (V(jaw=-0.058, chin_w=-0.032, chin_z=-0.016, brow=-0.020, nose_y=-0.010, nose_up=0.012, nose_w=-0.007,
                     eye_w=0.246, eye_top=0.079, eye_bot=0.050, iris=0.073, lips=0.006, mouth_w=-0.018,
                     cheek_full=0.018, cheek=-0.006),
                   dict(lash=0.90, blush=0.28, lip_k=0.55, lips=ROSE, smile=0.011)),
    # Rennar: long, hollow-cheeked, tired eyes
    "face_weary": (V(jaw=-0.012, chin_z=0.026, chin_w=0.004, cheek=0.012, cheek_full=-0.042, brow=0.014, nose_len=0.020,
                     nose_y=0.014, nose_bridge=0.008, eye_top=0.050, eye_bot=0.050, eye_tilt=-0.010, eye_hood=0.018,
                     iris=0.063, lips=-0.007),
                   dict(lash=0.10, blush=0.04, lip_k=0.22, lips=BARE, bags=0.75, folds=0.50, crow=0.6, forehead=0.5,
                        smile=0.002)),
    # Andra: strong cheekbones, an old pale scar over the brow and the cheek, a level look
    "face_scarred": (V(jaw=0.004, chin_w=0.004, cheek=0.020, cheek_full=-0.012, brow=0.000, nose_y=0.002, nose_w=0.004,
                       eye_w=0.238, eye_top=0.066, eye_bot=0.044, eye_tilt=0.020, iris=0.069, lips=0.004),
                     dict(lash=0.95, blush=0.14, lip_k=0.48, lips=WINE, liner=0.35, smile=0.001,
                          scar=[(-0.290, 0.262), (-0.272, 0.215), (-0.258, 0.165), (-0.250, 0.118)],
                          scar2=[(-0.250, -0.070), (-0.254, -0.105), (-0.255, -0.140), (-0.252, -0.175),
                                 (-0.244, -0.212)])),
    # Robin: round and warm, laugh lines, a broad nose
    "face_bearded": (V(jaw=0.022, chin_w=0.022, chin_z=-0.012, cheek_full=0.026, cheek=0.006, brow=0.010, nose_w=0.017,
                       nose_y=0.016, nose_up=0.004, eye_top=0.060, eye_bot=0.036, eye_tilt=0.004, iris=0.067,
                       mouth_w=0.014, ear=0.08),
                     dict(lash=0.20, blush=0.30, lip_k=0.34, lips=PEACH, folds=0.40, crow=0.9, smile=0.013)),
    # Harva: freckles, full cheeks, a wide smile
    "face_freckled": (V(jaw=-0.022, chin_w=-0.004, chin_z=-0.012, cheek_full=0.022, brow=-0.012, nose_y=-0.004,
                        nose_up=0.007, nose_w=0.002, eye_w=0.236, eye_top=0.082, eye_bot=0.050, iris=0.075, lips=0.003,
                        mouth_w=0.010),
                      dict(lash=0.80, blush=0.26, lip_k=0.44, lips=PEACH, freckles=1.0, smile=0.013)),
    # Adelis: narrow, long lashes, slanted eyes, dark lips
    "face_sharp": (V(jaw=-0.052, chin_w=-0.026, chin_z=0.014, cheek=0.024, cheek_full=-0.034, brow=-0.006, nose_len=0.006,
                     nose_y=0.006, nose_w=-0.008, nose_bridge=0.004, eye_w=0.246, eye_top=0.064, eye_bot=0.040,
                     eye_tilt=0.036, iris=0.069, lips=0.006, mouth_w=-0.010),
                   dict(lash=1.1, blush=0.16, lip_k=0.62, lips=WINE, liner=0.55, smile=0.006)),
}

# the brows each face wears on the review sheets and as its default in the creator
BROWS = {"face_calm": "brows_1", "face_stern": "brows_2", "face_young": "brows_5", "face_weary": "brows_4",
         "face_scarred": "brows_1", "face_bearded": "brows_6", "face_freckled": "brows_4", "face_sharp": "brows_3"}

# ---------------------------------------------------------------------------------------------------------------
# the women's faces: a soft round jaw, a fine nose, lashes on the upper lid, full calm lips

BERRY, ROSEWOOD, CORAL, MAUVE = (178, 62, 64), (152, 48, 46), (196, 80, 64), (162, 72, 68)

FACES_K = {
    # owner 2026-12-25: the first ones were "very pointed / bony": round soft jaws (oval), full cheeks, no sharp chin
    # Mila: gentle and open, a soft round oval, full lips
    "face_k_mila": (V(neck=0.13, oval=0.50, chin_soft=0.10, eye_under=-0.08, taper=0.09, jaw=-0.020, chin_w=0.030,
                      chin_z=-0.008, chin_y=-0.042, cheek=-0.024, cheek_full=0.022, brow=-0.012,
                      ridge_k=0.85, nose_k=0.90, nose_y=-0.012, nose_up=0.006, nose_w=-0.006, nose_len=0.000,
                      eye_w=0.256, eye_top=0.071, eye_bot=0.046, eye_tilt=0.004, iris=0.072, look_z=0.004, lips=0.010,
                      mouth_w=0.007, mound=0.010, ear=-0.10),
                    dict(lash=0.95, lashes=3, lid=0.45, blush=0.26, bow=1.0, lip_k=0.62, lips=BERRY, smile=0.009,
                         nose_ink=0.38, line_k=0.80)),
    # Vera: the fighter, a firm but round jaw, a level, slanted look
    "face_k_vera": (V(neck=0.13, oval=0.35, chin_soft=0.08, eye_under=-0.08, taper=0.07, jaw=-0.004, chin_w=0.026,
                      chin_z=-0.002, chin_y=-0.030, cheek=0.000, cheek_full=0.004, brow=-0.010,
                      ridge_k=0.90, nose_k=0.94, nose_y=-0.004, nose_w=-0.004, nose_len=0.002,
                      eye_w=0.256, eye_top=0.067, eye_bot=0.040, eye_tilt=0.032, iris=0.071, lips=0.010, mouth_w=0.014,
                      mound=0.008, ear=-0.08),
                    dict(lash=1.15, lashes=3, lid=0.60, liner=0.18, blush=0.14, contour=0.25, bow=1.0, lip_k=0.55,
                         lips=ROSEWOOD, smile=0.004, nose_ink=0.48, line_k=0.90)),
    # Runa: a short, broad, sunny face: freckles, the roundest cheeks, a wide smile
    "face_k_runa": (V(neck=0.13, oval=0.60, chin_soft=0.10, eye_under=-0.08, taper=0.085, jaw=-0.004, chin_w=0.036,
                      chin_z=-0.018, chin_y=-0.046, cheek=-0.010, cheek_full=0.028, brow=-0.010,
                      ridge_k=0.90, nose_k=0.92, nose_y=-0.010, nose_up=0.010, nose_w=0.004, nose_len=-0.002,
                      eye_w=0.248, eye_top=0.073, eye_bot=0.036, eye_tilt=0.004, iris=0.072, look_z=0.004, lips=0.006,
                      mouth_w=0.028, mound=0.004, ear=-0.04),
                    dict(lash=0.80, lashes=2, lid=0.35, blush=0.24, bow=1.0, lip_k=0.58, lips=CORAL, smile=0.014,
                         freckles=0.9, seed=4, folds=0.08, nose_ink=0.36, line_k=0.90)),
    # Sana: about 45, a longer calm face, heavy lids, fine lines round the eyes and the mouth
    "face_k_sana": (V(neck=0.13, oval=0.35, chin_soft=0.10, eye_under=-0.08, taper=0.14, jaw=-0.018, chin_w=0.022,
                      chin_z=0.020, chin_y=-0.036, cheek=-0.006, cheek_full=0.004, brow=-0.008,
                      ridge_k=0.92, nose_k=0.95, nose_y=0.000, nose_w=-0.002, nose_len=0.006, nose_bridge=0.003,
                      eye_w=0.248, eye_top=0.068, eye_bot=0.040, eye_tilt=0.002, eye_hood=0.014, iris=0.069, lips=0.008,
                      mouth_w=0.010, mound=0.006, ear=0.00),
                    dict(lash=0.75, lashes=0, lid=0.65, blush=0.16, contour=0.10, bow=0.8, lip_k=0.60, lips=MAUVE,
                         smile=0.010, folds=0.24, crow=0.70, forehead=0.20, bags=0.36, nose_ink=0.50, line_k=0.90)),
}
MEN = dict(FACES)  # the narrow first shapes: beards and eye ornaments are cut to these, then settled (dopasowanie)


def short(shape, look, woman=False):
    """The face the game shows (owner 2026-12-26: "zbyt kosciste", "spiczaste, dziwnie wertykalnie"; version D): the same
    character on a short, wide lower face with a broad round chin, no bones, no painted hollows, eyes a little bigger."""
    s, w = shape, woman
    e = 0.62 if w else 0.42  # how much bigger the eyes get
    return replace(
        s, plump=0.06 if w else 0.01, block=0.80 if w else 1.05, square=0.0 if w else 0.075, oval=0.0, taper=0.0,
        socket=0.68, chin_soft=0.06, jaw=s.jaw * 0.6 + (0.0 if w else 0.020), cheek=min(s.cheek, 0.004) * 0.6 - 0.022,
        cheek_full=max(s.cheek_full * 0.4, 0) + (0.010 if w else 0.0), chin_w=s.chin_w * 0.6 + (0.062 if w else 0.084),
        chin_z=s.chin_z * 0.35 - 0.066, chin_y=-0.010 if w else 0.004, mouth_dz=0.020,
        mound=s.mound + (0.004 if w else -0.006), nose_y=s.nose_y + 0.004, nose_bridge=s.nose_bridge * 0.5,
        nose_len=s.nose_len * 0.5 - 0.018, nose_k=s.nose_k * 0.95, ridge_k=s.ridge_k * 0.84, brow=s.brow * 0.6 - 0.003,
        eye_w=min(s.eye_w * (1 + 0.17 * e), 0.272), eye_top=s.eye_top * (1 + 0.30 * e), eye_bot=s.eye_bot * (1 + 0.22 * e),
        iris=s.iris * (1 + 0.30 * e), eye_dx=0.008, look_z=s.look_z + 0.003, mouth_w=s.mouth_w + 0.014, lips=s.lips + 0.003,
    ), dict(look, form_k=0.55, folds=look.get("folds", 0) * 0.7, fold_line=0.15, bags=look.get("bags", 0) * 0.6,
            forehead=look.get("forehead", 0) * 0.4, contour=0, crow=look.get("crow", 0) * 0.5,
            smile=look.get("smile", 0.004) + 0.003, nose_ink=look.get("nose_ink", 1.0) * 0.8)


FACES = {k: short(*f) for k, f in MEN.items()}
FACES_K = {k: short(*f, woman=True) for k, f in FACES_K.items()}
ALL_MEN = dict(FACES)
FACES.update(FACES_K)
BROWS.update({"face_k_mila": "brows_k1", "face_k_vera": "brows_k2",
              "face_k_runa": "brows_k3", "face_k_sana": "brows_k4"})
