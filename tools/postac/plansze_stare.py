"""Boards and karty.json of the round "postac-STARE-R01": the wardrobe's old things (the 90 outfits made for the block
body, the 26 mount looks, the 13 pets) on 26 cards, for the owner to decide what stays (docs/ZESPOL.md section 8).
One card = one model or family with all its colour variants side by side, every tile numbered and signed with its Polish
name (Data/Localization/pl.luau) and where it comes from (Data/Cosmetics, Seasons, Arena).

    python3 tools/postac/plansze_stare.py --src DIR --out /mnt/project-files/zespol/postac/STARE-R01
        [--data cos.json] [--karty docs/zespol/postac/STARE-R01/karty.json]
        --src   the renders (transparent, cropped here; .png or .webp): przod/<id>, tyl/<id> (outfits, front and back),
                wierzchowce/<id>, zwierzaki/<model>
        --data  the outfits, mount looks and pets of Data/Cosmetics as JSON (default <src>/cos.json)

The renders come from the repo's own tools:
- outfits: tools/icons/outfit_icons_data.luau, then tools/icons/outfit_icons.py --all --samples 32 --yaw -30 (front) and
  --yaw 150 (back); kits from branch rc/stroje-zrodla (art/kits_src), stroje-warstwowe/ (kit_lc_*) and art/kits,
- mounts: MG_OUT=DIR ICON_ONLY=1 tools/mountgear/build_all.sh (the game mount with its gear, needs scipy),
- pets: tools/pets/wiki_render.py DIR art/pets/pet_*.glb.
"""

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
FONTS = "/usr/share/fonts/truetype/dejavu/"
BG, PANEL, TILE = (27, 29, 36), (34, 37, 46), (62, 68, 80)
GOLD, TXT, DIM, ORANGE = (214, 178, 90), (232, 228, 215), (170, 172, 184), (235, 160, 80)
W, PAD, GAP = 1600, 30, 18

OUTFIT_RULE = (
    "Ocena 80 lub więcej: zostaje w garderobie i dostaje wersję na nowe, smukłe ciało. Niżej: znika z gry, a gracze, "
    "którzy go mają, dostaną zamiennik albo zwrot. Jeśli chcesz zostawić tylko część, wpisz w notatce numery z obrazka."
)
REWARD_RULE = (
    "Ocena 80 lub więcej: wzór zostaje i dostaje wersję na nowe, smukłe ciało. Niżej: znika, a w jego miejsce za to samo "
    "wchodzi nowy strój (gracze nic nie tracą). Jeśli chcesz zostawić tylko część, wpisz w notatce numery z obrazka."
)
BEAST_RULE = (
    "Ocena 80 lub więcej: zostaje tak, jak jest. Niżej: idzie do przerobienia (nie znika z gry). "
    "Jeśli dotyczy to tylko części, wpisz w notatce numery z obrazka."
)
RENDER = "Render modelu z gry"

QUEEN = "nagroda: „Dziedzictwo królowej”"
AZGOR = "nagroda: wygrana z Azgorem"
# where a thing comes from, when it has no price
SOURCE = {
    **{f"outfit_{c}_duskwood": QUEEN for c in ("warrior", "cleric", "hunter", "mage")},
    **{f"outfit_{c}_ashen": AZGOR for c in ("warrior", "cleric", "hunter", "mage")},
    "outfit_vip_herald": "VIP, kwiecień 2027 (jeszcze niewydany)",
    "outfit_wayfarer": "Paczka Wędrowca, 199 Robux",
    "outfit_s1_frostwarden": "Sezon Szronu, płatny tor, poz. 20",
    "outfit_s2_tracker": "Sezon Wilczej Nocy, darmowy tor, poz. 30",
    "outfit_s2_wolfnight": "Sezon Wilczej Nocy, płatny tor, poz. 21",
    "outfit_s2_alpha": "Sezon Wilczej Nocy, płatny tor, poz. 42",
    "mountskin_shade": "nagroda: pokonanie Morvane",
    "mountskin_cinder": "nagroda: pokonanie Azgora",
    "mountskin_meadow": "zadanie „Pierwsza jazda”",
    "mountskin_dragonslayer": "zadanie „Vaelgrath”",
    "mountskin_spring": "zadanie „Pierwsza Wiosna”",
    "mountskin_lantern": "zadanie „Ostatnie światło”",
    "mountskin_gladiator": "sklep Areny, 2000",
    "mountskin_s1_frost": "Sezon Szronu, płatny tor, poz. 27",
    "pet_hound": "Paczka Wędrowca, 199 Robux",
    "pet_s1_snowfox": "Sezon Szronu, płatny, poz. 31",
    "pet_s1_snowpup": "Sezon Szronu, darmowy, poz. 45",
    "pet_s1_icewolf": "Sezon Szronu, płatny, poz. 50",
    "pet_s2_wolfpup": "Wilcza Noc, darmowy, poz. 40",
    "pet_s2_nightowl": "Wilcza Noc, płatny, poz. 33",
    "pet_s2_duskwolf": "Wilcza Noc, płatny, poz. 50",
}
# Data/PetModels.MODEL: the season pets on a shared model. Util/CosmeticLook.skinnedPet keeps the model's texture, so
# the look colours never show: they are drawn as the game draws them, not in the colours of their names.
PET_MODEL = {
    "pet_s1_snowfox": "pet_snowfox",
    "pet_s1_snowpup": "pet_hound",
    "pet_s1_icewolf": "pet_hound",
    "pet_s2_wolfpup": "pet_hound",
    "pet_s2_duskwolf": "pet_hound",
    "pet_s2_nightowl": "pet_owl",
}
PET_NOTE = {i: "dziś wygląda jak " + ("Sowa" if m == "pet_owl" else "Chart")
            for i, m in PET_MODEL.items() if m != "pet_snowfox"}
CALENDAR = {"outfit_lc_shade_night", "outfit_lc_wanderer_indigo"}  # Data/LoginReward: also in the calendar's draw


def lc(name):
    return lambda d: d["kind"] == "outfit" and d["id"].startswith(f"outfit_lc_{name}_")


def ids(*names):
    return lambda d: d["id"] in names


def class_shop(cls):
    return lambda d: d["kind"] == "outfit" and d.get("class") == cls and d["price"] > 0


def mount(name):
    return lambda d: d["kind"] == "mountskin" and d.get("mount") == "mount_" + name


LC = "Strój wspólny (dla każdej klasy) z grudniowego arkusza wzorów, zrobiony pod kwadratowe ciało"
RESTYLE_SHOP = [f"outfit_{n}" for n in ("ranger", "paladin", "shadow", "royal", "frost", "ember", "druid", "saint")]
REWARDS = ["outfit_vip_herald", "outfit_wayfarer", "outfit_s1_frostwarden", "outfit_s2_tracker", "outfit_s2_wolfnight",
           "outfit_s2_alpha"]
CLASS_REWARDS = [f"outfit_{c}_{k}" for k in ("duskwood", "ashen") for c in ("warrior", "cleric", "hunter", "mage")]

# (card id, title, what it is, filter, columns)
CARDS = [
    ("stare.wojownik", "Stare stroje Wojownika", "Siedem sklepowych strojów Wojownika na kwadratowe ciało: zbroje, "
     "kolczugi i futra z pelerynami", class_shop("Warrior"), 3),
    ("stare.kaplan", "Stare stroje Kapłana", "Siedem sklepowych strojów Kapłana na kwadratowe ciało", class_shop("Cleric"), 3),
    ("stare.lowca", "Stare stroje Łowcy", "Siedem sklepowych strojów Łowcy na kwadratowe ciało", class_shop("Hunter"), 3),
    ("stare.mag", "Stare stroje Maga", "Siedem sklepowych strojów Maga na kwadratowe ciało", class_shop("Mage"), 3),
    ("stare.rycerz", "Rycerz (5 kolorów)", f"{LC}: pełna zbroja płytowa z peleryną", lc("plate"), 3),
    ("stare.mroczny_rycerz", "Mroczny rycerz (3 kolory)", f"{LC}: ciężka mroczna zbroja", lc("dread"), 3),
    ("stare.zimowa_szata", "Zimowa szata (3 kolory)", f"{LC}: długa szata z futrem", lc("winter"), 3),
    ("stare.czarodziej", "Czarodziej (3 kolory)", f"{LC}: szata maga", lc("wizard"), 3),
    ("stare.szaty_kaplana", "Szaty kapłana (3 kolory)", f"{LC}: uroczysta szata ze stułą", lc("priest"), 3),
    ("stare.mnich", "Mnich (3 kolory)", f"{LC}: prosty habit przewiązany pasem", lc("monk"), 3),
    ("stare.lesny_lowca", "Leśny łowca (3 kolory)", f"{LC}: tunika i skóry", lc("ranger"), 3),
    ("stare.cien", "Cień (4 kolory)", f"{LC}: płaszcz skrytobójcy z kapturem", lc("shade"), 2),
    ("stare.frak", "Frak (3 kolory)", f"{LC}: elegancki frak", lc("tailcoat"), 3),
    ("stare.wladca_nocy", "Władca Nocy (3 kolory)", f"{LC}: dworski płaszcz ze złotem", lc("nightlord"), 3),
    ("stare.wedrowiec", "Wędrowiec (3 kolory)", f"{LC}: podróżny płaszcz", lc("wanderer"), 3),
    ("stare.suknia", "Suknia (4 kolory)", f"{LC}: długa suknia", lc("rose"), 2),
    ("stare.przebrane", "Najstarsze stroje w nowym przebraniu", "Osiem najstarszych strojów sklepowych. W grudniu "
     "dostały modele z arkusza wzorów, więc powtarzają kroje z innych kart w innych kolorach", ids(*RESTYLE_SHOP), 3),
    ("stare.nagrody_klasowe", "Stroje-nagrody: zadanie i Azgor", "Osiem strojów, których nie da się kupić. 1–4 (po "
     "jednym na klasę) daje zadanie „Dziedzictwo królowej”, 5–8 wygrana z Azgorem tą klasą", ids(*CLASS_REWARDS), 4),
    ("stare.nagrody_platne", "Stroje-nagrody: VIP, paczka, przepustki", "Sześć strojów z VIP-a, płatnej paczki i "
     "przepustek dwóch sezonów. Też korzystają z krojów z arkusza wzorów", ids(*REWARDS), 3),
    ("wierzchowce.kon", "Koń (6 wyglądów)", "Sześć wyglądów gniadego konia: siodła, czapraki i pancerze", mount("horse"), 3),
    ("wierzchowce.lew", "Lew Azgora (4 wyglądy)", "Cztery zestawy na Żarogrzywego Lwa: siodła, okrycia, zbroje i sztandary", mount("azgor"), 2),
    ("wierzchowce.warg", "Warg Grimroka (4 wyglądy)", "Cztery zestawy na bojowego warga: pancerze, okrycia i sztandary", mount("grimrok"), 2),
    ("wierzchowce.jelen", "Rumak Morvane (4 wyglądy)", "Cztery zestawy na upiornego rumaka: okrycia i ozdoby na porożu", mount("morvane"), 2),
    ("wierzchowce.smok", "Smok Vaelgratha (4 wyglądy)", "Cztery zestawy na Szronoroga, młodego smoka mrozu: okrycia, zbroje i ozdoby na rogach", mount("vaelgrath"), 2),
    ("wierzchowce.gryf", "Królewski Gryf (4 wyglądy)", "Cztery zestawy na Królewskiego Gryfa. Sam gryf (płatny) nie jest jeszcze w "
     "sprzedaży", mount("royal"), 2),
    ("zwierzaki.wszystkie", "Zwierzaki (13)", "Wszyscy towarzysze: 8 własnych modeli i 5 zwierzaków z przepustek (9–13), "
     "które nie mają własnego modelu. Gra pokazuje je dziś jako zwykłego Charta albo Sowę, bez kolorów z nazwy, więc "
     "te pięć i tak warto zrobić od nowa", lambda d: d["kind"] == "pet", 4),
]


def font(size, bold=False, serif=False):
    name = "DejaVuSerif-Bold" if serif else "DejaVuSans-Bold" if bold else "DejaVuSans"
    return ImageFont.truetype(f"{FONTS}{name}.ttf", size)


def fit_font(d, text, width, size, **kw):
    """The largest font up to `size` in which `text` fits `width`."""
    while size > 14 and d.textlength(text, font=font(size, **kw)) > width:
        size -= 1
    return font(size, **kw)


def picture(src, name, faint=24, height=None):
    for ext in (".png", ".webp"):
        p = src / f"{name}{ext}"
        if p.exists():
            im = Image.open(p).convert("RGBA")
            if height and im.height != height:  # one camera, renders of several sizes
                im = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
            box = im.getchannel("A").point(lambda a: 255 if a > faint else 0).getbbox()
            return im.crop(box) if box else None
    return None


def scale_of(im, w, h):
    return min(w / im.width, h / im.height)


def put(board, im, box, k):
    """`im` at scale `k`, centred in the box, standing on its bottom."""
    x0, y0, x1, y1 = box
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    board.paste(im, ((x0 + x1 - im.width) // 2, y1 - im.height), im)


def pictures(src, d):
    if d["kind"] == "outfit":
        return [picture(src / view, d["id"], height=640) for view in ("przod", "tyl")]
    if d["kind"] == "mountskin":
        return [picture(src / "wierzchowce", d["id"])]
    return [picture(src / "zwierzaki", PET_MODEL.get(d["id"], d["id"]), faint=1)]


def source_text(d):
    if d["price"] > 0:
        extra = " · też w Kalendarzu Wędrowca" if d["id"] in CALENDAR else ""
        return f"{d['price']} Odłamków{extra}"
    return SOURCE[d["id"]]


def board(title, items, cols, src, names):
    kind = items[0]["kind"]
    rows = -(-len(items) // cols)
    tw = (W - 2 * PAD - (cols - 1) * GAP) // cols
    label = 116 if kind == "pet" else 92
    head = 96
    # the tile's height: the shape its pictures need, within the board's 2000 px
    shape = {"outfit": 0.68, "mountskin": 0.86, "pet": 0.80}[kind]
    ph = min(int(tw * shape), (1960 - head) // rows - GAP - label)
    if kind == "outfit":
        ph = min(ph, 620)
    im = Image.new("RGB", (W, head + rows * (ph + label + GAP) + PAD - GAP + 12), BG)
    d = ImageDraw.Draw(im)
    tag = f"{RENDER}: przód i tył" if kind == "outfit" else RENDER
    d.text((W - PAD - d.textlength(tag, font=font(22)), 38), tag, font=font(22), fill=DIM)
    room = W - 2 * PAD - d.textlength(tag, font=font(22)) - 40
    d.text((PAD, 22), title, font=fit_font(d, title, room, 42, serif=True), fill=GOLD)
    d.line((0, 84, W, 84), fill=GOLD, width=3)
    missing = 0
    shown = [[p for p in pictures(src, it) if p] for it in items]
    m = 16
    views = 2 if kind == "outfit" else 1
    slot = (tw - m * (views + 1)) // views
    # one scale for a whole board (the same mannequin or mount everywhere); each pet its own
    common = min((scale_of(p, slot, ph - 2 * m) for v in shown for p in v), default=1)
    for i, it in enumerate(items):
        x = PAD + (i % cols) * (tw + GAP)
        y = head + 8 + (i // cols) * (ph + label + GAP)
        d.rounded_rectangle((x, y, x + tw, y + ph + label), 14, fill=PANEL)
        d.rounded_rectangle((x, y, x + tw, y + ph), 14, fill=TILE)
        if shown[i]:
            for k, p in enumerate(shown[i]):
                bx = x + m + k * (slot + m)
                put(im, p, (bx, y + m, bx + slot, y + ph - m),
                    common if kind != "pet" else scale_of(p, slot, ph - 2 * m))
        else:
            missing += 1
            d.text((x + 24, y + ph // 2 - 14), "brak obrazu", font=font(24), fill=DIM)
        num = str(i + 1)
        nw = max(44, int(d.textlength(num, font=font(24, True))) + 20)
        d.rounded_rectangle((x + 10, y + 10, x + 10 + nw, y + 52), 10, fill=BG)
        d.text((x + 10 + nw / 2, y + 31), num, font=font(24, True), fill=GOLD, anchor="mm")
        name = names[it["id"]]
        d.text((x + 16, y + ph + 12), name, font=fit_font(d, name, tw - 32, 28, bold=True), fill=TXT)
        s = source_text(it)
        d.text((x + 16, y + ph + 52), s, font=fit_font(d, s, tw - 32, 22), fill=DIM)
        if it["id"] in PET_NOTE:
            d.text((x + 16, y + ph + 82), PET_NOTE[it["id"]], font=font(20), fill=ORANGE)
    return im, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--data", type=Path)
    ap.add_argument("--karty", type=Path, default=REPO / "docs/zespol/postac/STARE-R01/karty.json")
    args = ap.parse_args()
    data = json.loads((args.data or args.src / "cos.json").read_text(encoding="utf8"))
    data = [d for d in data if not d["id"].startswith("outfit_b_")]
    order = {i: n for n, i in enumerate(CLASS_REWARDS + REWARDS + RESTYLE_SHOP)}
    data.sort(key=lambda d: (d["id"] in PET_NOTE, order.get(d["id"], -1)))
    names = dict(re.findall(r'\["cosmetic\.(\w+)"\] = "([^"]+)"',
                            (REPO / "src/shared/Data/Localization/pl.luau").read_text(encoding="utf8")))
    args.out.mkdir(parents=True, exist_ok=True)
    used, cards, total = [], [], 0
    for cid, title, what, match, cols in CARDS:
        items = [d for d in data if match(d)]
        used += [d["id"] for d in items]
        im, missing = board(title, items, cols, args.src, names)
        path = args.out / (cid.replace(".", "_") + ".png")
        im.save(path, optimize=True)
        total += missing
        print(f"{cid}: {len(items)} items, {im.width}x{im.height}, no picture {missing}")
        kind = items[0]["kind"]
        rule = BEAST_RULE if kind != "outfit" else REWARD_RULE if "nagrody" in cid else OUTFIT_RULE
        where = {"outfit": "Garderoba → Wygląd → Stroje", "mountskin": "Garderoba → Towarzysze → Wierzchowce",
                 "pet": "Garderoba → Towarzysze → Zwierzaki"}[kind]
        note = {"outfit": "Obraz to render modeli z gry na manekinie, nie zrzut ekranu.",
                "mountskin": "Obraz to render modelu z gry (sierść w grze jest ostrzejsza). Bez efektów ruchomych (iskry, mgła, płatki).",
                "pet": "Obraz to render modeli z gry, w pozie spoczynkowej."}[kind]
        cards.append({
            "id": cid,
            "dzial": {"outfit": "Stare stroje", "mountskin": "Wierzchowce", "pet": "Zwierzaki"}[kind],
            "tytul": title,
            "autor": "Grafik 2D (przegląd)",
            "etap": "W grze",
            "wersja": "v1",
            "opis": f"{what}. {rule}",
            "zmiana": "",
            "gdzie": f"{where}. {note}",
            "obrazy": [str(path)],
        })
    assert sorted(used) == sorted(d["id"] for d in data), "an item is on no card or on two"
    args.karty.parent.mkdir(parents=True, exist_ok=True)
    args.karty.write_text(json.dumps({
        "id": "postac-STARE-R01",
        "tytul": "Garderoba: co zostaje ze starych rzeczy",
        "obszar": "postac",
        "data": "2026-12-22",
        "opis": "Przegląd starych rzeczy z garderoby: 90 strojów zrobionych pod kwadratowe ciało, 26 wyglądów "
                "wierzchowców i 13 zwierzaków. Stroje: 80 i więcej zostaje i dostaje wersję na nowe ciało, niżej znika z "
                "gry. Wierzchowce i zwierzaki: 80 i więcej zostaje, niżej idzie do przerobienia. Nowych strojów tu nie "
                "ma, one zostają. Nic nie zostało jeszcze zmienione w grze.",
        "karty": cards,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print(f"{len(cards)} cards, {len(used)} items, {total} without a picture")


if __name__ == "__main__":
    main()
