# postac.mieszczka: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_mieszczka.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/mieszczka.py --variant v3`, `mieszczka_kit.py` (sylwetka kobiety, włosy, sprawdziany, plansze).
Paleta, barwienia, pas i nadgarstki importowane z `mieszczanin.py`, buty z `uczen_akademii.py`: ich zmiana zmienia ten strój.

## Wybór wariantu
- v1a: wielka ochrowa chusta ze znakiem cechu, związana z tyłu w kokardę. v1b: wiklinowy kosz z belami sukna na chuście.
- Wybrano v1a: z kamery gracza widać biało-petrolowy znak na ochrze i kokardę na petrolowej spódnicy; kosz zlewał się z chustą
  w brązową plamę, a na plecach zderzał się z bronią i kołczanem.
- v2: większy, okrągły na sylwetce kobiety znak z nożycami, frędzle z nitek zamiast ząbków, spokojniejsza ochra, wszystkie
  warstwy spódnicy na wspólnej siatce i wagach (nic nie przebija w biegu), kieszeń leży na fartuchu, luz dla dłoni i pasa.
- v3 (po krytyku): frędzle z osobnych, nierównych nitek i chwostów; przód spódnicy w biegu w łuk zamiast ostrego rogu, fartuch
  krojony ze spódnicy, halka układana pod nią we wszystkich pozach; sakiewka mniejsza, przy samym biodrze; druk rąbka przygaszony,
  biel jako stary len, koronka o połowę niższa, brud na dole; miara jest malowana na kieszeni (jako pasek wystawała na siodle);
  chusta domknięta przy kołnierzu.
- Kod buduje też v1a i v1b (`--variant`), ale już z poprawkami v3; obrazy `v1a_*`, `v1b_*` są sprzed nich.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Warstwy: `L1_Koszula` 1636, `L2_Suknia` 2884, `L3_Chusta` 3824, `L4_Fartuch` 1682, `L5_Dodatki` 342, `L6_Buty` 952.
  Razem 11320 (limit 11700, warstwa 4000).
- Wpis `OUTFITS` w `tools/postac/roblox_b.py` (klucze jak w dzisiejszej tabeli):
```python
    "mieszczka": {
        "glb": "v3_mieszczka.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Koszula", "L2_Suknia", "L3_Chusta", "L4_Fartuch", "L6_Buty"],
        "fit": "strict",
        "rigid": ["L5_Dodatki"],  # the wrist tape and the pincushion, one bone each (RightLowerArm, LeftLowerArm)
    },
```
- Warstwy luźne (`loose`): brak. Spódnica, halka, fartuch, sakiewka i końce kokardy idą za udami tymi samymi wagami.
- Zawiasy (`swing`), `extract`, `hood`: brak. Żadna kość spoza R15.
- Sztywne części wewnątrz warstw miękkich, nie do wydzielania: zapięcia chusty (`clasp_*`), medalion z łańcuchem, klamra, szatelena.
- Broń: poglądowe miecz, kostur, buzdygan i kusza leżą na plecach za kokardą, kołczan z gry obok znaku (`v3_bron.png`).
  Miecz i kołczan zasłaniają ok. połowy znaku. Siodło: `v3_siodlo.png`.

## Fryzury kobiece (sprawdzone wszystkie 12, `v3_wlosy.png`)
- Zamiana potrzebna: żadna (bez wpisu w `HeadB.OUTFIT_HAIR` i `OUTFIT_STYLES`). 9 fryzur ma 0 przecięć.
- `hair_k_curls` (69 par), `hair_k_halfup` (33), `hair_k_waves` (3): końcówki pasm wchodzą w chustę, wyglądają jak włosy leżące na niej.
- `hair_k_fringe` i `hair_k_waves` zakrywają większość znaku cechu, `hair_k_halfup`, `hair_k_lowpony` i `hair_k_highpony` jego część.
  To kwestia podpisu, nie błąd. Podgląd w sklepie pokazywać z `hair_k_crown` albo `hair_k_chignon`.

## Barwienia
- `v3_maska.png`: R = petrol (spódnica, tło znaku, paski), G = cegła (gorset, halka, bordiury, sakiewka). Układ jak u Mieszczanina.
- Wzór: `atlas * (1 - R - G) + atlas * (nowy1 / #294A54) * R + atlas * (nowy2 / #7C3B2A) * G`. Gra farbuje jednym kolorem: użyć samego R;
  `OutfitDyes.cloth`: `mieszczka = "#1E373F"` (średnia petrolu w atlasie; do potwierdzenia wydrukiem `barwniki.py maps`).
- Cztery barwienia Mieszczanina: petrol, śliwka, oliwka, tytoń (`v3_atlas_<nazwa>.png`, `v3_barwienia.png`). Ochra chusty stała.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Mieszczka”, en „Burgher Woman”. Wszystkie klasy, kobieta; para dla `mieszczanin` (zakup jednego daje oba).
- `docs/zespol/postac/KARTA.md`: `postac.mieszczka` | modelarz-postaci | `tools/postac/stroje/mieszczka.py`;
  `zespol/postac/mieszczka-v1` | v3 | podpis: ochrowa chusta z nożycami cechu w petrolowym kole i kokarda z frędzlami | do krytyka.
- Znane styki na kobiecie: 1 wierzchołek rękawa na stronę w ramieniu (pod pachą, pod chustą), w drugim kroku biegu 1 punkt gorsetu.
  Ciało przez spódnicę: 0. Dłonie w spoczynku, chodzie i biegu: 0 par. Warstwy o siebie: spoczynek 11 par, chód 17, bieg 99 i 133
  (v2: 427 i 492); reszta to halka pod tyłem spódnicy i zgięcie fartucha w pachwinie, niewidoczne. Sakiewka: 0 par, 0,02-0,03 studa
  od spódnicy.
- Na siodle fartuch składa się na kolanach w wąski pas, kieszeni i miary wtedy nie widać.
