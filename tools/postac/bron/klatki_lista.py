"""The frames of the review sheets (plansze.py) as render.py's jobs: python3 klatki_lista.py OUT.json [--przed] [id ...]
--przed = the look an effect had before its signature too (else plansze.py puts the last version's frames beside)."""
import json
import sys

P = "/mnt/project-files/zespol/postac/"
DARK, LIGHT = P + "R05/zelazny_lord/v3_zelazny_lord.glb", P + "R11/straz_switu/v4_straz_switu.glb"
REST = {"weapon_thorn_head": 2.0, "weapon_s2_iceedge": 3.0, "weapon_holy": 3.2, "weapon_s1_glacier": 0.9, "weapon_gladiator": 0.9, "weapon_frost": 2.9}
RHYTHM = {"weapon_thorn_head": (0.8, 1.12, 1.6, 2.45), "weapon_s2_iceedge": (0.35, 1.0, 3.0, 4.35), "weapon_holy": (3.2, 0.7, 1.1, 1.7),
          "weapon_s1_glacier": (0.9, 1.7, 2.8, 0.22), "weapon_gladiator": (0.9, 2.05, 2.62, 0.06), "weapon_frost": (0.6, 1.2, 2.44, 3.2)}
WEAPONS = [("sword1h", "bok", {}), ("axe1h", "bok", {}), ("hammer2h", "wysoki", {}), ("staff", "wysoki", {}), ("bow", "bok", {}), ("crossbow", "bok", {"aim": 0.12})]
BEFORE = "--przed" in sys.argv


def jobs(i):
    out, t = [], REST[i]

    def a(name, weapon, view, t, ver="nowa", blow=None, sky="noc", glb=DARK, **k):
        out.append(dict(name=f"{i}/{name}", id=i, ver=ver, weapon=weapon, t=t, blow=blow, sky=sky, view=view, glb=glb, hair=glb == LIGHT, **k))
    for ver in ("nowa", "stara")[:1 + BEFORE]:
        for w, v, k in WEAPONS:
            a(f"pp_{w}_{ver}", w, v, t, ver, **k)
        a(f"gra_bok_sword1h_noc_{ver}", "sword1h", "gra_bok", t, ver)
    a("gra_sword1h_noc_nowa", "sword1h", "gra", t)
    a("gra_bok_sword1h_dzien_nowa", "sword1h", "gra_bok", t, sky="dzien", glb=LIGHT)
    a("gra_staff", "staff", "gra", t)
    a("gra_bow", "bow", "gra_bok", t)
    a("dzien", "sword1h", "bok", t, sky="dzien", glb=LIGHT)
    for n, b in enumerate((0.1, 0.15, 0.183, 0.25)):
        a(f"zam_sword1h_{n}", "sword1h", "zamach", t + b, blow=b)
    for n, b in enumerate((0.2, 0.25)):
        a(f"zam_axe2h_{n}", "axe2h", "zamach", t + b, blow=b)
    for n, t2 in enumerate(RHYTHM[i]):
        a(f"rytm_{n}", "sword1h", "bok", t2)
    a("ikona", "sword1h", "ikona", 0.8 if "head" in i else t, lift=0.55 if "head" in i else 0.1, zoom=1.05 if "head" in i else 1.45)
    return out


json.dump([j for i in ([a for a in sys.argv[2:] if a in REST] or REST) for j in jobs(i)], open(sys.argv[1], "w"))
