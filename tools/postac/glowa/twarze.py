"""The faces of the creator on head B: Data/ClassLooks.FACES id -> (FaceShape, paint). See malarz.face_texture.

The ids are the saved ones; the men and women keep the names the creator gives them (Arden, Bregor, Ilva, Rennar, Andra,
Robin, Harva, Adelis). Each face has one thing you know it by.
"""

from rzezba import variant as V

ROSE, WINE, BARE, PEACH = (176, 78, 74), (142, 44, 52), (150, 78, 66), (190, 96, 78)

FACES = {
    # Arden: the open, even hero
    "face_calm": (V(jaw=0.012, chin_w=0.014, brow=0.006, nose_y=0.004, eye_top=0.070, eye_bot=0.046, iris=0.068),
                  dict(lash=0.45, lip_k=0.32, lips=BARE, blush=0.12)),
    # Bregor: a square jaw, a heavy brow, a broken nose
    "face_stern": (V(jaw=0.040, chin_w=0.034, chin_z=0.012, brow=0.024, nose_y=0.012, nose_bridge=0.016, nose_w=0.012,
                     eye_top=0.054, eye_bot=0.036, eye_tilt=0.002, eye_hood=0.014, iris=0.061, lips=-0.006,
                     mouth_w=0.012, cheek_full=-0.022, eye_w=0.222),
                   dict(lash=0.05, blush=0.07, lip_k=0.22, lips=BARE, folds=0.65, forehead=0.35, smile=-0.004,
                        stubble=0.55)),
    # Ilva: a heart-shaped face, wide eyes, a turned-up nose
    "face_young": (V(jaw=-0.045, chin_w=-0.022, chin_z=-0.018, brow=-0.020, nose_y=-0.010, nose_up=0.012, nose_w=-0.007,
                     eye_w=0.246, eye_top=0.090, eye_bot=0.055, iris=0.079, lips=0.005, mouth_w=-0.020,
                     cheek_full=0.018, cheek=-0.006),
                   dict(lash=1.25, blush=0.30, lip_k=0.55, lips=ROSE, smile=0.009)),
    # Rennar: long, hollow-cheeked, tired eyes
    "face_weary": (V(jaw=-0.012, chin_z=0.026, chin_w=0.004, cheek=0.012, cheek_full=-0.042, brow=0.014, nose_len=0.020,
                     nose_y=0.014, nose_bridge=0.008, eye_top=0.050, eye_bot=0.050, eye_tilt=-0.010, eye_hood=0.018,
                     iris=0.063, lips=-0.007),
                   dict(lash=0.10, blush=0.04, lip_k=0.22, lips=BARE, bags=1.0, folds=0.80, crow=0.8, forehead=0.8,
                        smile=-0.003)),
    # Andra: strong cheekbones, an old pale scar over the brow and the cheek, a level look
    "face_scarred": (V(jaw=0.004, chin_w=0.004, cheek=0.020, cheek_full=-0.012, brow=0.000, nose_y=0.002, nose_w=0.004,
                       eye_w=0.238, eye_top=0.066, eye_bot=0.044, eye_tilt=0.020, iris=0.069, lips=0.004),
                     dict(lash=0.95, blush=0.14, lip_k=0.48, lips=WINE, liner=0.35, smile=0.001,
                          scar=[(-0.285, 0.255), (-0.262, 0.165), (-0.252, 0.120)],
                          scar2=[(-0.262, -0.075), (-0.276, -0.140), (-0.262, -0.205)])),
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
    "face_sharp": (V(jaw=-0.034, chin_w=-0.020, chin_z=0.012, cheek=0.016, cheek_full=-0.022, brow=-0.006, nose_len=0.006,
                     nose_y=0.006, nose_w=-0.008, nose_bridge=0.004, eye_w=0.246, eye_top=0.064, eye_bot=0.040,
                     eye_tilt=0.036, iris=0.069, lips=0.006, mouth_w=-0.010),
                   dict(lash=1.7, blush=0.12, lip_k=0.72, lips=WINE, liner=0.75, smile=-0.001)),
}

# the brows each face wears on the review sheets and as its default in the creator
BROWS = {"face_calm": "brows_1", "face_stern": "brows_2", "face_young": "brows_5", "face_weary": "brows_4",
         "face_scarred": "brows_1", "face_bearded": "brows_6", "face_freckled": "brows_4", "face_sharp": "brows_3"}
