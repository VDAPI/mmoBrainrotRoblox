"""R05 city layout study: three versions of a bigger Vaelthorn (docs/zespol/miasto/UKLAD.md).

python3 tools/miasto/uklad_r5.py [outdir]  -> uklad_A.png, uklad_B.png, uklad_C.png (1600 x 1600)

Model footprints come from Data/Town/Models/*.luau `box` (Blender x/y spans; turned 90/270 swaps them):
kuźnia 96x110, koszary 92x140, arena 150x150, Plac Czempionów 48x57, karczma 54x51, Dom Alchemików 94.5x73.5,
strzelnica 102x84, Iglica 51x58, Krąg Maga 56x56, Ogród Świtu 56x59, Lecznica 60x60, Stół Wojenny 25x19.5,
Plac Czterech Ścieżek 103x117, Tablica 33.5x16.75, Krąg Kamieni 27.5x32. New: Sukiennice 34x80, świątynia 50x80,
gildia 36x30.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from uklad_engine import render  # noqa: E402

N, S_, E, W = (0, -1), (0, 1), (1, 0), (-1, 0)


def B(label, x, z, w, d, kind, front=None, lab=(0, 0), dot=False, ang=0, margin=6):
    return dict(label=label, x=x, z=z, w=w, d=d, kind=kind, front=front, lab=lab, dot=dot, ang=ang, margin=margin)


def circle(x, z, r, n=20):
    return [(x + r * math.cos(k * math.tau / n), z + r * math.sin(k * math.tau / n)) for k in range(n)]


def rect(x0, z0, x1, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


# ------------------------------------------------------------------ A: Gród na Wzgórzu (tarasy)

def version_a():
    wall = [(-440, -150), (-400, -330), (-250, -440), (-40, -440), (150, -420), (320, -290), (435, -90), (445, 110),
            (380, 300), (220, 420), (0, 435), (-210, 405), (-360, 280), (-440, 90)]
    TA = [(-470, -40), (-330, 0), (-180, 20), (-30, 25), (110, 18), (195, -30), (240, -140), (205, -250), (170, -250),
          (170, -470), (-470, -470)]
    GA = [(-470, -150), (-300, -122), (-190, -118), (-95, -130), (-20, -175), (5, -260), (5, -470), (-470, -470)]
    SA = [(-310, -300), (-220, -282), (-150, -300), (-140, -350), (-180, -400), (-260, -410), (-325, -372)]
    LA = [(30, -248), (168, -248), (178, -400), (30, -400)]
    NEH = [(270, -175), (390, -175), (400, -60), (330, -40), (265, -70)]
    rynek = rect(-45, 55, 205, 195)

    def base(X, Z):
        return 1.0 + np.clip((-X * 0.35 - Z * 0.5 + 40) / 500, 0, 1) * 5

    terrain = dict(base_fn=base, seed=3, noise=1.2, ops=[
        ("level", TA, 14, 2),
        ("level", GA, 28, 2),
        ("level", SA, 44, 3),
        ("hill", 10, -320, 90, 50),
        ("level", LA, 30, 2),
        ("level", NEH, 10, 10),
        ("level", rynek, 4, 5),
        ("mountain", [(-600, -600), (600, -600), (600, -330), (330, -330), (170, -450), (-60, -470), (-260, -470),
                      (-430, -380), (-600, -330)], 110, 30, 26),
        ("hill", -540, 200, 260, 22), ("hill", 540, 300, 220, 18), ("hill", 250, 560, 260, 16),
    ])
    rivers = [
        dict(pts=[(205, -470), (210, -330), (214, -200), (214, -100), (222, -30), (268, 25), (312, 58), (338, 125),
                  (372, 200), (405, 255), (470, 330), (600, 430)], w=14, bed=-3),
        dict(pts=[(-560, -600), (-525, -300), (-505, 0), (-520, 250), (-485, 600)], w=34),
    ]
    lakes = [dict(pts=circle(10, 135, 9, 14), bed=2)]
    roads = [
        dict(kind="trakt", pts=[(440, 20), (520, 30), (600, 45)]),
        dict(kind="trakt", pts=[(-418, -200), (-470, -250), (-540, -330), (-600, -380)]),
        dict(kind="trakt", pts=[(0, 435), (-10, 520), (-40, 600)]),
        dict(kind="trakt", pts=[(-440, 40), (-505, 42), (-600, 55)]),
        dict(kind="path", pts=[(300, 360), (380, 470), (450, 600)]),
        dict(kind="main", pts=[(440, 20), (380, 28), (320, 52), (250, 85), (205, 108)]),
        dict(kind="main", pts=[(0, 435), (6, 330), (12, 260), (15, 195)]),
        dict(kind="main", pts=[(-418, -200), (-360, -160), (-280, -142), (-192, -140)]),
        dict(kind="lane", pts=[(-45, 62), (-90, 40), (-120, 15), (-112, -2)]),
        dict(kind="lane", pts=[(-440, -40), (-300, -18), (-180, 2), (-115, 5)]),
        dict(kind="lane", pts=[(25, 0), (110, -2), (185, -45), (200, -140), (182, -215), (165, -246), (130, -258),
                               (95, -262)]),
        dict(kind="lane", pts=[(-140, -208), (-100, -238), (-40, -262), (-12, -275)]),
        dict(kind="lane", pts=[(-45, 178), (-140, 184), (-260, 162), (-360, 92), (-440, 40)]),
        dict(kind="lane", pts=[(-340, 262), (-160, 252), (15, 246), (112, 246)]),
        dict(kind="lane", pts=[(-280, 342), (-110, 352), (12, 360)]),
        dict(kind="lane", pts=[(250, 85), (300, 170), (320, 250), (300, 340)]),
        dict(kind="lane", pts=[(205, 150), (262, 165), (300, 170)]),
        dict(kind="lane", pts=[(-260, 162), (-250, 260), (-280, 342)]),
        dict(kind="lane", pts=[(-112, -2), (-180, -60), (-300, -80), (-400, -90)]),
        dict(kind="lane", pts=[(-280, -142), (-300, -60)]),
        dict(kind="path", pts=[(-150, -260), (-185, -300), (-205, -312)]),
        dict(kind="path", pts=[(-245, -330), (-252, -330)]),
        dict(kind="path", pts=[(200, -40), (230, -10), (268, 40)]),
        dict(kind="path", pts=[(-180, -400), (-120, -415), (-60, -420), (0, -410)]),
    ]
    plazas = [
        dict(pts=rynek),
        dict(pts=rect(-115, -20, 25, 20)),
        dict(pts=rect(345, -2, 432, 60)),
        dict(pts=rect(25, -255, 160, -235), col=(170, 160, 140)),
    ]
    stairs = [(0, 37, 40, 36), (-200, -295, 12, 22, -30)]
    bridges = [(312, 54, 30, 20, 20, "Most Kupiecki"), (-505, 42, 52, 16, 0, "Most Wilczy"),
               (300, 168, 26, 10, 30, None), (230, -12, 24, 6, 45, None)]
    retaining = [
        [(-440, -40), (-330, 0), (-180, 20), (-30, 25), (110, 18), (195, -30), (238, -140), (205, -248)],
        [(-440, -150), (-300, -122), (-190, -118), (-95, -130), (-20, -175), (5, -258)],
        [(30, -248), (168, -248)],
    ]
    cliffs = [SA + [SA[0]], [(5, -258), (10, -300), (30, -330), (30, -400)]]
    tunnels = [dict(pts=[(-12, -275), (18, -290), (45, -300)], name="Tunel pod Kowadłem")]
    buildings = [
        B("Sukiennice", 70, 115, 80, 34, "new", N, lab=(0, 0), dot=True),
        B("Targowisko", 160, 122, 64, 100, "yard", lab=(0, 0)),
        B("Ratusz\ni Skarbiec", 160, 30, 40, 32, "gen", S_, lab=(0, 0)),
        B("Tablica", 40, 72, 33.5, 16.75, "ok", S_, lab=(0, -18)),
        B("Stół\nWojenny", -32, 172, 25, 19.5, "ok", lab=(-38, 0)),
        B("Lecznica", -100, 140, 60, 60, "ok", S_),
        B("Dom\nAlchemików", -250, 100, 94.5, 73.5, "ok", S_),
        B("Świątynia", -60, -62, 50, 80, "new", S_, dot=True),
        B("Gildia", 65, -55, 36, 30, "new", S_),
        B("Chorągwie", 65, -22, 44, 22, "yard"),
        B("Plac Czterech\nŚcieżek", -140, -150, 103, 117, "ok", S_),
        B("Skryptorium", -75, -105, 14, 14, "new", lab=(0, -16)),
        B("Ogród\nŚwitu", -45, -225, 56, 59, "ok", W),
        B("Koszary\n+ Plac Próby", -310, -212, 140, 92, "ok", S_),
        B("Iglica\nMaga", -205, -345, 51, 58, "ok", S_, dot=True),
        B("Krąg\nMaga", -278, -345, 56, 56, "ok"),
        B("Kuźnia pod\nGórą", 90, -322, 96, 110, "ok", S_, dot=True),
        B("Arena", 190, 290, 150, 150, "ok", W, dot=True),
        B("Plac\nCzempionów", 78, 300, 57, 48, "ok", E),
        B("Karczma", 262, 135, 54, 51, "ok", N),
        B("Strzelnica\n+ Tor Łowiecki", 330, -120, 102, 84, "ok", S_, dot=True),
        B("Krąg\nKamieni", 378, -20, 27.5, 32, "ok", lab=(0, -28)),
        B("Stacja Wozów", 382, 82, 40, 30, "new", lab=(0, 24)),
        B("", 340, -24, 12, 12, "new"),
        B("Wartownia", 412, 120, 24, 18, "gen", lab=(-6, 18)),
        B("Młyn", 352, 182, 22, 18, "gen", lab=(-26, 0)),
        B("Spichlerz", 318, 238, 30, 20, "gen", lab=(0, 20)),
    ]
    forests = [
        ([(445, -600), (600, -600), (600, 0), (470, -60), (445, -120)], 3.2, True),
        ([(-600, -330), (-470, -260), (-450, -120), (-470, 80), (-480, 300), (-600, 300)], 2.4, True),
        ([(-600, 320), (-430, 300), (-250, 440), (-260, 600), (-600, 600)], 2.4, True),
        ([(470, 120), (600, 120), (600, 600), (400, 600), (380, 470)], 2.0, True),
        ([(-340, 175), (-280, 190), (-280, 250), (-350, 245)], 3.0),
        ([(-440, -150), (-330, -110), (-200, -100), (-200, -80), (-330, -90), (-440, -120)], 2.0),
        ([(-300, 10), (-180, 30), (-40, 35), (-40, 50), (-180, 50), (-300, 30)], 1.6),
        (SA, 1.2), ([(-420, -330), (-330, -300), (-330, -390), (-400, -340)], 3.0),
        ([(-25, -240), (5, -230), (5, -300), (-25, -290)], 2.0),
        ([(180, -400), (240, -400), (240, -200), (190, -200)], 2.0),
        ([(-400, 300), (-210, 380), (-220, 395), (-350, 300)], 2.5),
        ([(250, -260), (300, -250), (420, -190), (430, -60), (400, -40), (390, -170), (270, -180)], 3.0),
        ([(95, -120), (190, -120), (190, -230), (110, -230)], 1.4),
    ]
    fields = [([(80, 450), (230, 440), (300, 600), (60, 600)], (190, 170, 90)),
              ([(-200, 440), (-30, 450), (-60, 600), (-240, 600)], (170, 160, 80))]
    districts = [wall]
    keepout = [circle(10, 135, 14), rect(-20, 195, 40, 240)]
    labels = [
        (-150, 300, "DOLNE MIASTO", 22), (60, -110, "TARAS ŚWIĄTYNNY", 18), (-250, -265, "GÓRNE MIASTO", 18),
        (60, 210, "RYNEK", 18), (100, -440, "Skała Kowadła", 16, (230, 230, 230)),
        (220, -470, "potok", 12, (200, 235, 255)), (-520, -120, "Rzeka Łąk", 15, (200, 235, 255)),
        (340, -50, "Kapliczka", 11), (330, -200, "Wzgórze Sokolników", 13), (-300, 210, "Sad Zielarzy", 13),
        (0, -415, "Ścieżka Widokowa", 12), (-170, 40, "Zakręt Wozów", 12), (0, 58, "Wielkie Schody", 11),
    ]
    hlabels = [(60, 170, 4), (-250, -40, 14), (-120, -260, 28), (-240, -380, 44), (110, -390, 30), (330, -60, 10),
               (-150, 380, 2), (-10, -330, 70)]
    views = [
        (430, 25, 195, 60, 330, "z Bramy Kupieckiej: Most Kupiecki, karczma, rynek, a nad nimi trzy tarasy,"),
        (10, 170, 270, 70, 260, "ze spawnu: fontanna, Sukiennice, Wielkie Schody, świątynia, Iglica na szczycie"),
        (-110, -100, 40, 80, 400, "z Górnego Miasta: dachy całego miasta, Arena, Łąki do horyzontu"),
        (100, -255, 110, 60, 250, "z półki Kuźni: wodospad, rynek i Sukiennice z góry"),
    ]
    views[0] = views[0][:5] + ("z Bramy Kupieckiej: most, karczma, rynek; tarasy, Iglica i kominy Kuźni",)
    route = dict(
        pts=[(10, 170), (-15, 172), (-10, 100), (25, 84), (0, 55), (0, 20), (-40, 2), (-110, -80), (-140, -150),
             (-140, -205), (-80, -248), (-12, -275), (45, -300), (90, -264)],
        stops=[(10, 170), (25, 84), (0, 20), (-140, -150), (-12, -275), (90, -264)],
        branches=[
            [(-15, 178), (-100, 182), (-250, 158)],
            [(40, 90), (110, 95), (160, 95)],
            [(205, 110), (262, 104), (330, 55), (378, 8)],
            [(330, 55), (340, -70)],
            [(15, 200), (15, 250), (110, 290)],
            [(-192, -140), (-260, -150)],
            [(-150, -215), (-200, -310)],
            [(-90, -205), (-40, -190)],
        ],
        steps=[
            "Spawn przy fontannie; po lewej Stół Wojenny i Kapitan Aldric",
            "Rynek: Tablica pod Porożem, Sukiennice z gołębnikiem, Targowisko",
            "Wielkie Schody na Taras Świątynny: świątynia, gildia",
            "Plac Czterech Ścieżek: posągi wskazują klasy",
            "Ulica Górna i Tunel pod Kowadłem",
            "Kuźnia pod Górą na półce skalnej (widok na całe miasto)",
            "boczne: Lecznica i Alchemicy (zach.), karczma, Arena, strzelnica (wsch.)",
        ],
    )
    return dict(
        title="Wersja A: Gród na Wzgórzu",
        subtitle="Miasto wspina się czterema tarasami (y 4 → 14 → 28 → 44) od rynku do Iglicy; Kuźnia na półce pod Skałą Kowadła.",
        wall=wall, terrain=terrain, rivers=rivers, lakes=lakes, roads=roads, plazas=plazas, stairs=stairs,
        bridges=bridges, retaining=retaining, cliffs=cliffs, tunnels=tunnels, buildings=buildings, forests=forests,
        fields=fields, districts=districts, keepout=keepout, labels=labels, hlabels=hlabels, views=views,
        route=route, spawn=(10, 170), waterfalls=[((222, -30), "wodospad")], fountains=[(10, 138, 10)],
        gates=[
            dict(x=440, z=20, ang=0, name="Brama Kupiecka", to="Kupiecki Trakt →", lab=60),
            dict(x=-418, z=-200, ang=215, name="Brama Wąwozu", to="Wilczy Wąwóz, Bór", lab=75),
            dict(x=0, z=435, ang=90, name="Brama Młyńska", to="Wieś Młyńska, Wybrzeże", lab=50),
            dict(x=-440, z=40, ang=180, name="Brama Wilcza", to="Wilcze Wzgórza", lab=60),
            dict(x=300, z=360, ang=50, name="Furtka Królicza", to="Polana Królików", lab=50),
        ],
        seed=11,
    )


# ------------------------------------------------------------------ B: Miasto Dwóch Brzegów (rzeka, wyspa, mosty)

def version_b():
    wall = [(-450, -200), (-380, -350), (-250, -470), (-60, -470), (160, -420), (330, -330), (450, -150), (470, 60),
            (420, 250), (280, 380), (80, 435), (-120, 425), (-300, 350), (-430, 200), (-470, 0)]
    WB = [(-520, -520), (-175, -520), (-170, -400), (-210, -350), (-215, -230), (-150, -195), (-75, -160), (-62, -70),
          (-70, 60), (-60, 140), (-30, 220), (0, 300), (40, 470), (-520, 470)]
    castle = [(-520, -150), (-520, -330), (-400, -360), (-300, -330), (-255, -220), (-330, -150)]
    isl_rynek = [(-25, -55), (40, -55), (75, 40), (55, 140), (15, 160), (-30, 130), (-40, 40)]
    skala = [(-58 + 72 * math.cos(a * math.tau / 22), -285 + 42 * math.sin(a * math.tau / 22)) for a in range(22)]
    lake = [(-60 + 140 * math.cos(a * math.tau / 26) + (8 if a % 3 == 0 else 0), -288 + 92 * math.sin(a * math.tau / 26))
            for a in range(26)]
    terrain = dict(base=2.5, seed=5, noise=1.0, ops=[
        ("level", WB, 14, 2),
        ("level", castle, 30, 2),
        ("level", rect(170, -305, 340, -135), 7, 10),
        ("hill", 330, 230, 200, 5),
        ("mountain", [(-600, -600), (-185, -600), (-185, -500), (-100, -500), (-100, -600), (600, -600), (600, -300),
                      (380, -370), (160, -480), (-60, -510), (-250, -510), (-430, -400), (-600, -330)], 115, 28, 26),
        ("hill", -560, 250, 260, 20), ("hill", 560, 330, 240, 16), ("hill", 250, 580, 260, 14),
    ], post=[("level", skala, 22, 2), ("level", isl_rynek, 4, 3)])
    rivers = [
        dict(pts=[(-150, -600), (-140, -470), (-118, -380)], w=40),
        dict(pts=[(20, -215), (15, -130), (15, -75)], w=40),
        dict(pts=[(15, -75), (-30, -30), (-42, 40), (-28, 120), (15, 165)], w=24),
        dict(pts=[(15, -75), (68, -25), (84, 50), (62, 130), (15, 165)], w=24),
        dict(pts=[(15, 165), (40, 260), (80, 340), (118, 430), (150, 600)], w=40),
    ]
    lakes = [dict(pts=lake)]
    roads = [
        dict(kind="trakt", pts=[(470, 45), (540, 50), (600, 60)]),
        dict(kind="trakt", pts=[(-403, -300), (-470, -340), (-600, -390)]),
        dict(kind="trakt", pts=[(-468, 30), (-540, 35), (-600, 40)]),
        dict(kind="trakt", pts=[(-60, 428), (-65, 520), (-80, 600)]),
        dict(kind="path", pts=[(350, 318), (420, 450), (470, 600)]),
        dict(kind="main", pts=[(470, 45), (400, 45), (330, 48), (262, 48)]),
        dict(kind="main", pts=[(-60, 428), (-62, 320), (-30, 250), (2, 236)]),
        dict(kind="main", pts=[(72, 236), (130, 190), (160, 134)]),
        dict(kind="main", pts=[(-403, -300), (-300, -305), (-245, -300), (-240, -230), (-250, -160)]),
        dict(kind="main", pts=[(-198, -80), (-120, -60), (-86, -20), (-86, 20)]),
        dict(kind="lane", pts=[(-88, -150), (-85, -60)]),
        dict(kind="lane", pts=[(-86, 20), (-88, 80), (-80, 160), (-55, 230)]),
        dict(kind="lane", pts=[(-90, -120), (-25, -115)]),
        dict(kind="lane", pts=[(45, -112), (120, -120), (150, -170), (168, -200)]),
        dict(kind="lane", pts=[(150, -40), (220, -80), (255, -140)]),
        dict(kind="lane", pts=[(330, 48), (335, 120), (325, 180)]),
        dict(kind="lane", pts=[(160, 134), (210, 210), (230, 300), (170, 380), (60, 400)]),
        dict(kind="lane", pts=[(262, 120), (380, 160), (400, 230)]),
        dict(kind="lane", pts=[(262, -10), (380, -80), (400, -150)]),
        dict(kind="lane", pts=[(-80, 160), (-180, 172), (-290, 185), (-400, 110), (-468, 30)]),
        dict(kind="lane", pts=[(-198, -40), (-300, 10), (-420, 30)]),
        dict(kind="lane", pts=[(-180, 172), (-200, 280), (-260, 330)]),
        dict(kind="lane", pts=[(-62, 320), (-180, 340)]),
        dict(kind="lane", pts=[(-300, 10), (-320, 120), (-290, 185)]),
        dict(kind="lane", pts=[(-130, 75), (-300, 80)]),
        dict(kind="path", pts=[(-235, -285), (-200, -285), (-135, -285)]),
        dict(kind="path", pts=[(-170, -380), (-140, -330), (-160, -240)]),
        dict(kind="path", pts=[(85, 160), (110, 250), (140, 330)]),
    ]
    rynek = rect(105, -50, 262, 132)
    plazas = [
        dict(pts=rynek),
        dict(pts=[(-12, -35), (50, -35), (62, 40), (48, 128), (8, 140), (-14, 110), (-22, 40)]),
        dict(pts=rect(-102, -75, -66, 62)),
        dict(pts=rect(368, 8, 452, 78)),
        dict(pts=rect(-250, -330, -200, -312), col=(170, 160, 140)),
    ]
    bridges = [
        (-40, 20, 56, 14, 0, "Most Królewski"), (88, 28, 40, 14, 0, "Most Kupiecki"),
        (14, -114, 66, 12, 0, "Most Zamkowy"), (36, 236, 72, 16, -5, "Most Młyński"),
        (-167, -285, 66, 7, 0, "Most Maga"), (-468, 30, 1, 1, 0, None),
    ]
    retaining = [
        [(-170, -400), (-210, -350), (-215, -230), (-150, -195), (-75, -160), (-62, -70), (-70, 60), (-60, 140),
         (-30, 220), (0, 300), (30, 430)],
        [(-450, -150), (-330, -150), (-255, -220), (-300, -330), (-380, -355)],
    ]
    cliffs = [[(-185, -470), (-190, -420)], [(-100, -470), (-95, -420)]]
    tunnels = [dict(pts=[(-305, -305), (-280, -306), (-255, -302)], name="Skalna Brama")]
    buildings = [
        B("Sukiennice", 21, 15, 34, 80, "new", E, dot=True, lab=(0, 0)),
        B("Targowisko", 21, 100, 46, 40, "yard"),
        B("Stół\nWojenny", 140, 85, 25, 19.5, "ok", lab=(0, 22)),
        B("Tablica", 185, -38, 33.5, 16.75, "ok", S_, lab=(0, -18)),
        B("Ratusz\ni Skarbiec", 235, 95, 40, 32, "gen", W),
        B("Świątynia", -140, -40, 80, 50, "new", E, dot=True),
        B("Gildia", -170, 45, 36, 30, "new", E),
        B("Chorągwie", -132, 45, 22, 40, "yard", lab=(0, 30)),
        B("Lecznica", -125, 125, 60, 60, "ok", E),
        B("Dom\nAlchemików", -250, 238, 94.5, 73.5, "ok", N),
        B("Plac Czterech\nŚcieżek", -250, -100, 103, 117, "ok", S_),
        B("Ogród\nŚwitu", -178, -165, 56, 59, "ok", E),
        B("Koszary\n+ Plac Próby", -335, -235, 140, 92, "ok", S_),
        B("Iglica\nMaga", -88, -285, 51, 58, "ok", dot=True, margin=2),
        B("Krąg\nMaga", -28, -285, 56, 56, "ok", margin=2),
        B("Kuźnia\nu Wodnej Bramy", -235, -385, 96, 110, "ok", S_, dot=True),
        B("Arena", 255, -220, 150, 150, "ok", S_, dot=True),
        B("Plac\nCzempionów", 140, -215, 57, 48, "ok", E),
        B("Karczma", 300, 90, 54, 51, "ok", N),
        B("Strzelnica\n+ Tor Łowiecki", 315, 245, 102, 84, "ok", W, dot=True),
        B("Krąg\nKamieni", 410, -16, 27.5, 32, "ok", lab=(0, -28)),
        B("Stacja Wozów", 415, 110, 40, 30, "new", lab=(0, 24)),
        B("", 378, -16, 12, 12, "new"),
        B("Wartownia", 440, 150, 24, 18, "gen", lab=(-10, 18)),
        B("Młyn", 12, 300, 22, 18, "gen", lab=(-28, 0)),
        B("Przystań", 108, 175, 30, 12, "yard", lab=(26, 12)),
        B("Spichlerz", 190, 330, 30, 20, "gen", lab=(0, 20)),
        B("Skryptorium", -180, -112, 14, 14, "new", lab=(40, 0)),
    ]
    forests = [
        ([(450, -600), (600, -600), (600, 0), (480, -60), (455, -150)], 3.2, True),
        ([(-600, -330), (-460, -260), (-480, 0), (-460, 200), (-600, 300)], 2.4, True),
        ([(-600, 320), (-420, 230), (-280, 380), (-240, 600), (-600, 600)], 2.4, True),
        ([(470, 120), (600, 120), (600, 600), (460, 600), (420, 320)], 2.0, True),
        ([(250, 160), (420, 200), (410, 280), (260, 320)], 2.0),
        ([(-200, -240), (-170, -230), (-160, -380), (-195, -380)], 2.0),
        ([(40, 170), (140, 210), (170, 380), (120, 420), (60, 330)], 2.2),
        ([(-60, 250), (-10, 300), (20, 400), (-40, 400)], 1.6),
        ([(-450, -150), (-300, -140), (-300, -170), (-440, -170)], 2.0),
        ([(200, -360), (320, -320), (340, -310), (190, -320)], 2.0),
        ([(-60, -200), (60, -200), (40, -160), (-50, -170)], 1.5),
    ]
    fields = [([(120, 450), (300, 400), (360, 600), (120, 600)], (190, 170, 90)),
              ([(-280, 400), (-90, 450), (-110, 600), (-300, 600)], (170, 160, 80))]
    labels = [
        (-330, 80, "STARE MIASTO (wysoki brzeg)", 18), (300, -20, "MIASTO KUPIECKIE", 18),
        (21, 170, "WYSPA", 13), (-330, -125, "ZAMEK", 15), (-60, -350, "Staw Maga", 14, (200, 235, 255)),
        (-58, -246, "Skała Maga", 12), (-140, -485, "Wodna Brama", 13, (200, 235, 255)),
        (125, 455, "Krata Rzeczna", 12, (200, 235, 255)), (150, 300, "Łęgi", 13), (-230, 290, "Zaułek Zielarzy", 12),
        (60, 560, "Rzeka Łąk", 15, (200, 235, 255)), (330, 330, "Gaj Łowców", 12),
    ]
    hlabels = [(180, 110, 3), (-200, 0, 14), (-400, -190, 30), (-60, -305, 22), (21, 145, 4), (250, -130, 7),
               (-240, -445, 14), (-20, -520, 110)]
    views = [
        (462, 45, 182, 55, 360, "z Bramy Kupieckiej: ulica do rynku, rzeka, wyspa i świątynia na skarpie"),
        (125, 40, 190, 70, 280, "ze spawnu: Most Kupiecki, Sukiennice na wyspie, za wodą świątynia"),
        (14, -125, 235, 60, 220, "z Mostu Zamkowego: Iglica na skale w stawie, góry, Wodna Brama"),
        (-200, -95, 15, 90, 380, "z Placu Czterech Ścieżek: rzeka, wyspa, rynek i Arena za wodą"),
    ]
    route = dict(
        pts=[(125, 40), (135, 70), (175, -22), (110, 28), (60, 28), (40, -40), (0, -40), (-10, 20), (-70, 20),
             (-86, -20), (-120, -60), (-198, -80), (-245, -160), (-240, -230), (-243, -300), (-235, -326)],
        stops=[(125, 40), (175, -22), (21, -40), (-86, -20), (-198, -80), (-235, -326)],
        branches=[
            [(-240, -280), (-200, -285), (-118, -285)],
            [(-215, -170), (-200, -165)],
            [(-250, -160), (-300, -185)],
            [(-86, 40), (-88, 125), (-190, 175), (-250, 198)],
            [(262, 48), (330, 48), (300, 62)],
            [(400, 45), (410, 8)],
            [(200, -50), (240, -140)],
            [(335, 120), (320, 200)],
        ],
        steps=[
            "Spawn na rynku Miasta Kupieckiego; obok Stół Wojenny i Kapitan",
            "Tablica pod Porożem, Ratusz i Skarbiec",
            "Most Kupiecki na Wyspę: Sukiennice z gołębnikiem, Targowisko",
            "Most Królewski na wysoki brzeg: świątynia, gildia",
            "Plac Czterech Ścieżek pod zamkiem: posągi wskazują klasy",
            "Kuźnia u Wodnej Bramy (koło wodne, rzeka wpada spod gór)",
            "boczne: Iglica na Skale Maga, Lecznica i Alchemicy, karczma, Arena",
        ],
    )
    return dict(
        title="Wersja B: Miasto Dwóch Brzegów",
        subtitle="Rzeka Łąk płynie przez miasto: wysoki brzeg z zamkiem i świątynią, niski kupiecki, wyspa z Sukiennicami, 5 mostów.",
        wall=wall, terrain=terrain, rivers=rivers, lakes=lakes, islands=[skala], roads=roads, plazas=plazas,
        stairs=[(-75, 20, 14, 10, 0)], bridges=bridges[:5], retaining=retaining, cliffs=cliffs, tunnels=tunnels,
        buildings=buildings, forests=forests, fields=fields, districts=[wall], keepout=[circle(150, 10, 14)],
        labels=labels, hlabels=hlabels, views=views, route=route, spawn=(125, 40), fountains=[(150, 10, 10)],
        waterfalls=[((-140, -455), "próg wodny")],
        gates=[
            dict(x=470, z=45, ang=0, name="Brama Kupiecka", to="Kupiecki Trakt →", lab=60),
            dict(x=-403, z=-300, ang=215, name="Brama Wąwozu", to="Wilczy Wąwóz, Bór", lab=75),
            dict(x=-60, z=428, ang=90, name="Brama Młyńska", to="Wieś Młyńska, Wybrzeże", lab=50),
            dict(x=-468, z=30, ang=180, name="Brama Wilcza", to="Wilcze Wzgórza", lab=60),
            dict(x=350, z=318, ang=45, name="Furtka Królicza", to="Polana Królików", lab=50),
        ],
        seed=12,
    )


# ------------------------------------------------------------------ C: Kotlina pod Skałą (Kuźnia w górze)

def version_c():
    wall = [(-420, -260), (-300, -330), (-150, -420), (50, -430), (220, -380), (350, -290), (450, -120), (462, 80),
            (400, 260), (250, 380), (50, 432), (-150, 412), (-320, 322), (-430, 150), (-462, -60)]
    wall_line = [(-300, -330), (-420, -260), (-462, -60), (-430, 150), (-320, 322), (-150, 412), (50, 432), (250, 380),
                 (400, 260), (462, 80), (450, -120), (350, -290)]
    upper = [(-400, -170), (-200, -150), (-60, -140), (60, -140), (200, -165), (340, -205), (360, -300), (-400, -320)]
    ledge = rect(-125, -470, 15, -335)
    igla = circle(-190, -362, 40, 18)
    rynek = rect(-80, -10, 150, 100)
    lake = [(50 + 122 * math.cos(a * math.tau / 24), 192 + 66 * math.sin(a * math.tau / 24)) for a in range(24)]

    def base(X, Z):
        q = ((X - 30) / 440) ** 2 + ((Z - 60) / 390) ** 2
        inside = 26 * np.power(np.clip(q, 0, 1), 0.9)
        outside = np.clip(26 - (np.sqrt(np.maximum(q, 1)) - 1) * 70, 8, 26)
        return np.where(q <= 1, inside, outside) + 1

    terrain = dict(base_fn=base, seed=7, noise=1.2, ops=[
        ("level", upper, 30, 2),
        ("level", rynek, 4, 8),
        ("mountain", [(-600, -600), (600, -600), (600, -240), (360, -285), (200, -322), (0, -335), (-200, -325),
                      (-330, -300), (-430, -240), (-600, -200)], 150, 12, 34),
        ("hill", -560, 260, 260, 26), ("hill", 560, 300, 240, 22), ("hill", 0, 600, 300, 20),
        ("level", ledge, 64, 2),
    ], post=[("level", igla, 62, 2)])
    rivers = [
        dict(pts=[(150, -330), (148, -290), (140, -200), (150, -100), (172, -20), (168, 60), (150, 140)], w=10, bed=-2),
        dict(pts=[(60, 250), (80, 330), (100, 432), (130, 600)], w=16, bed=-3),
    ]
    lakes = [dict(pts=lake, bed=-6), dict(pts=circle(150, -290, 18, 14), bed=20)]
    roads = [
        dict(kind="trakt", pts=[(455, -45), (530, -50), (600, -60)]),
        dict(kind="trakt", pts=[(-440, -160), (-500, -210), (-560, -300), (-600, -330)]),
        dict(kind="trakt", pts=[(-445, 40), (-530, 45), (-600, 50)]),
        dict(kind="trakt", pts=[(-30, 425), (-40, 520), (-60, 600)]),
        dict(kind="path", pts=[(325, 320), (400, 450), (450, 600)]),
        dict(kind="main", pts=[(455, -45), (380, -35), (250, -12), (150, 18)]),
        dict(kind="main", pts=[(-30, 425), (-58, 330), (-78, 210), (-62, 100)]),
        dict(kind="main", pts=[(-440, -160), (-370, -150), (-250, -140), (-60, -138)]),
        dict(kind="main", pts=[(150, 18), (230, -60), (240, -130), (150, -150), (60, -145)]),
        dict(kind="lane", pts=[(-445, 40), (-340, 32), (-200, 38), (-80, 48)]),
        dict(kind="lane", pts=[(-400, -80), (-250, -90), (-100, -85), (100, -75), (250, -80), (380, -95)]),
        dict(kind="lane", pts=[(-330, 200), (-200, 255), (-70, 270)]),
        dict(kind="lane", pts=[(-62, 100), (-150, 150), (-280, 180), (-380, 160)]),
        dict(kind="lane", pts=[(150, 100), (230, 235), (260, 300), (180, 360), (60, 390)]),
        dict(kind="lane", pts=[(-250, -90), (-260, 30)]),
        dict(kind="lane", pts=[(-150, 150), (-200, 255), (-180, 340)]),
        dict(kind="lane", pts=[(100, -75), (120, -10)]),
        dict(kind="lane", pts=[(240, -130), (320, -200)]),
        dict(kind="lane", pts=[(-120, -138), (-120, -170)]),
        dict(kind="lane", pts=[(-220, -140), (-200, -215)]),
        dict(kind="lane", pts=[(330, -60), (420, 40), (400, 160)]),
        dict(kind="path", pts=[(-190, -285), (-190, -322)]),
        dict(kind="path", pts=[(0, -258), (40, -290), (60, -300)]),
        dict(kind="path", pts=[(-72, 140), (-60, 220), (-20, 262), (60, 268), (140, 245), (175, 192)]),
        dict(kind="path", pts=[(-260, -320), (-230, -390), (-160, -430), (-125, -420)]),
        dict(kind="path", pts=[(150, -280), (190, -250)]),
    ]
    plazas = [
        dict(pts=rynek),
        dict(pts=rect(-20, 100, 120, 124)),
        dict(pts=rect(380, -82, 448, -8)),
        dict(pts=rect(-125, -338, 15, -322), col=(170, 160, 140)),
        dict(pts=rect(200, -200, 260, -175)),
    ]
    stairs = [(0, -75, 22, 128)]
    bridges = [(172, 4, 26, 20, 0, None), (152, -80, 8, 22, 10, None), (162, 100, 24, 10, 0, None),
               (-190, -305, 8, 36, 0, None)]
    retaining = [[(-400, -170), (-200, -150), (-60, -140), (60, -140), (200, -165), (340, -205)]]
    cliffs = [
        [(-330, -300), (-200, -322), (0, -332), (200, -320), (360, -285)],
        [(-125, -335), (15, -335)],
    ]
    tunnels = [dict(pts=[(60, -300), (100, -330), (85, -362), (40, -360), (15, -350)], name="Tunel Żaru")]
    buildings = [
        B("Sukiennice", 35, 45, 80, 34, "new", S_, dot=True),
        B("Targ nad Wodą", 50, 112, 130, 20, "yard", lab=(0, 0)),
        B("Stół\nWojenny", -62, 82, 25, 19.5, "ok", lab=(-36, 0)),
        B("Tablica", 110, 0, 33.5, 16.75, "ok", S_, lab=(0, -18)),
        B("Ratusz\ni Skarbiec", 62, -28, 40, 32, "gen", S_),
        B("Plac Czterech\nŚcieżek", 0, -200, 103, 117, "ok", S_),
        B("Świątynia\npod Welonem", 230, -240, 50, 80, "new", S_, dot=True),
        B("Ogród\nŚwitu", 105, -232, 56, 59, "ok", S_),
        B("Gildia", -120, -205, 36, 30, "new", S_),
        B("Chorągwie", -170, -190, 22, 34, "yard", lab=(0, 26)),
        B("Krąg\nMaga", -235, -250, 56, 56, "ok"),
        B("Iglica\nna Igle", -190, -362, 51, 58, "ok", S_, dot=True, margin=2),
        B("Koszary\n+ Plac Próby", -320, -220, 140, 92, "ok", S_),
        B("Kuźnia\npod Górą", -55, -400, 96, 110, "ok", S_, dot=True),
        B("Lecznica", -150, 70, 60, 60, "ok", E),
        B("Dom\nAlchemików", -300, 85, 94.5, 73.5, "ok", E),
        B("Karczma", 202, 162, 54, 51, "ok", W),
        B("Arena", 315, 130, 150, 150, "ok", W, dot=True),
        B("Plac\nCzempionów", 320, 25, 57, 48, "ok", S_),
        B("Strzelnica\n+ Tor Łowiecki", 330, -140, 102, 84, "ok", S_, dot=True),
        B("Krąg\nKamieni", 425, -58, 27.5, 32, "ok", lab=(0, -28)),
        B("Stacja Wozów", 410, 20, 40, 30, "new", lab=(0, 24)),
        B("", 392, -72, 12, 12, "new"),
        B("Młyn", 80, 330, 22, 18, "gen", lab=(-28, 0)),
        B("Spichlerz", -120, 330, 30, 20, "gen", lab=(0, 20)),
        B("Skryptorium", 60, -160, 14, 14, "new", lab=(34, 10)),
    ]
    mountain_keep = [(-600, -600), (600, -600), (600, -260), (360, -290), (200, -325), (0, -338), (-200, -328),
                     (-330, -305), (-430, -250), (-600, -210)]
    forests = [
        ([(462, -100), (600, -150), (600, 120), (470, 100)], 3.0, True),
        ([(-600, -200), (-440, -230), (-470, -60), (-450, 160), (-600, 260)], 2.6, True),
        ([(-600, 280), (-430, 180), (-300, 360), (-260, 600), (-600, 600)], 2.4, True),
        ([(420, 220), (600, 160), (600, 600), (400, 600), (300, 420)], 2.0, True),
        ([(-430, -250), (-330, -300), (-250, -320), (-280, -360), (-420, -300)], 2.0, True),
        ([(200, -330), (350, -290), (360, -330), (200, -360)], 2.0, True),
        ([(-400, -140), (-280, -125), (-280, -105), (-400, -115)], 2.0),
        ([(-60, 160), (10, 250), (140, 265), (60, 285), (-40, 280), (-90, 200)], 1.6),
        ([(250, -260), (340, -230), (300, -200), (260, -210)], 2.4),
        ([(-100, 280), (40, 300), (40, 400), (-120, 380)], 1.4),
    ]
    fields = [([(120, 460), (300, 420), (360, 600), (120, 600)], (190, 170, 90)),
              ([(-260, 430), (-60, 460), (-80, 600), (-280, 600)], (170, 160, 80))]
    labels = [
        (60, -470, "GRAŃ KOWADŁA (urwisko 100–150 st.)", 18, (235, 235, 240)), (-250, -110, "GÓRNE MIASTO", 16),
        (-300, 260, "KOTLINA", 22), (50, 200, "Staw Lustro", 15, (200, 235, 255)), (-30, 140, "RYNEK", 14),
        (130, -110, "potok kaskadami", 11, (200, 235, 255)), (-200, -420, "Kozia Perć", 12),
        (-240, -300, "Most Maga", 11), (-500, -280, "Przełęcz Wilcza", 13), (110, 500, "Rzeka Łąk →", 13, (200, 235, 255)),
    ]
    hlabels = [(-40, 0, 4), (-300, -280, 30), (-70, -450, 64), (-190, -330, 62), (300, 330, 22), (50, 260, -1),
               (-250, -40, 14), (150, -270, 24), (100, -520, 150)]
    views = [
        (440, -48, 192, 60, 420, "z Bramy Kupieckiej: kotlina w dole, staw, rynek; ściana Grani z Kuźnią"),
        (-40, 60, 285, 70, 380, "ze spawnu: Sukiennice, Schody Stu Stopni, nad nimi żar Kuźni w skale"),
        (-55, -332, 90, 90, 460, "z półki Kuźni (y 64): całe miasto w kotlinie jak na dłoni"),
        (215, -180, 285, 60, 160, "spod świątyni: wodospad Welon spada z grani nad dachami"),
    ]
    route = dict(
        pts=[(-40, 60), (-55, 72), (-30, 100), (40, 100), (110, 85), (112, 14), (0, -5), (0, -140), (0, -258),
             (40, -290), (60, -300), (100, -330), (85, -362), (40, -360), (-55, -338)],
        stops=[(-40, 60), (110, 14), (0, -5), (0, -150), (60, -300), (-55, -338)],
        branches=[
            [(-80, 48), (-120, 60)], [(-200, 38), (-250, 70)],
            [(-60, -140), (-190, -150), (-235, -215)], [(-190, -285), (-190, -330)],
            [(-250, -140), (-300, -170)], [(60, -145), (110, -195)], [(150, -150), (220, -190)],
            [(150, 18), (250, -12), (420, -40)], [(240, -60), (300, 50)], [(150, 100), (175, 150)],
        ],
        steps=[
            "Spawn przy fontannie; po lewej Stół Wojenny i Kapitan",
            "Rynek: Sukiennice, Tablica pod Porożem, Targ nad Wodą",
            "Schody Stu Stopni w górę kotliny (y 4 → 30)",
            "Plac Czterech Ścieżek: posągi wskazują klasy",
            "Tunel Żaru w skale (rampa w górę, latarnie)",
            "Kuźnia pod Górą na półce (y 64), widok na całe miasto",
            "boczne: Iglica na Igle, świątynia pod wodospadem, karczma, Arena",
        ],
    )
    return dict(
        title="Wersja C: Kotlina pod Skałą",
        subtitle="Miasto w misie dolin pod pionową Granią Kowadła; Kuźnia w skale nad miastem (tunel), wodospad, staw w środku.",
        wall=wall, wall_line=wall_line, wall_gaps=[[(-300, -330), (-150, -380), (50, -375), (220, -345), (350, -290)]],
        terrain=terrain, rivers=rivers, lakes=lakes, islands=[igla], roads=roads, plazas=plazas, stairs=stairs,
        bridges=bridges, retaining=retaining, cliffs=cliffs, tunnels=tunnels, buildings=buildings, forests=forests,
        fields=fields, districts=[wall], keepout=[mountain_keep, circle(-40, 35, 14)], labels=labels,
        hlabels=hlabels, views=views, route=route, spawn=(-40, 60), fountains=[(-40, 35, 10)],
        waterfalls=[((150, -322), "wodospad Welon")],
        gates=[
            dict(x=455, z=-45, ang=0, name="Brama Kupiecka", to="Kupiecki Trakt →", lab=60),
            dict(x=-440, z=-160, ang=200, name="Brama Przełęczy", to="Wilczy Wąwóz, Bór", lab=80),
            dict(x=-30, z=425, ang=90, name="Brama Młyńska", to="Wieś Młyńska, Wybrzeże", lab=50),
            dict(x=-445, z=40, ang=180, name="Brama Wilcza", to="Wilcze Wzgórza", lab=60),
            dict(x=325, z=320, ang=45, name="Furtka Królicza", to="Polana Królików", lab=50),
        ],
        seed=13,
    )


VERSIONS = {"A": version_a, "B": version_b, "C": version_c}

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/uklad"
    which = sys.argv[2] if len(sys.argv) > 2 else "".join(VERSIONS)
    os.makedirs(out, exist_ok=True)
    for k in which:
        area = render(VERSIONS[k](), os.path.join(out, f"uklad_{k}.png"))
        print(k, round(area), round(area / 329220, 2))
