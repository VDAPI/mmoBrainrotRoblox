# postac.pani_nocy: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v3 (`v3_pani_nocy.glb`, `v3_atlas.png`, `v3_normal.png`, `v3_mr.png`, `v3_maska.png`).
Źródło: `tools/postac/stroje/pani_nocy.py --variant v3`, `pani_nocy_paint.py` (malowanie), `pani_nocy_kit.py` (sylwetka
kobiety, włosy, broń, siodło, pomiary). Część geometrii i malowania importowana z `wladca_nocy*.py`, `uczen_akademii*.py`,
`wedrowiec.py`, `zelazny_lord_kit.py`: ich zmiana zmienia ten strój.

## Wersje
- v1a (dwa skrzydła, wybrany), v1b (jeden płaszcz z ostrzem pośrodku), v2: commit `87c21220f`; kod buduje teraz tylko v3.
- v3 (szlif po krytyku, ta sama koncepcja): płaszcz trzyma się tułowia, połowy zszyte, środek brzegu krótszy (pięta przechodzi pod
  nim), dół odchylony w tył, węższa talia płaszcza; rozeta o 30 % większa i 0,15 studa wyżej; szkło z dwa razy większych rombów,
  cienkie żebra ciemniejsze, brzeg jasny; boczne szpice kołnierza o 20 % wyższe, tył kołnierza przy szyi; koronka z dużych
  półkolistych zębów na karminie; bez nietoperzy na podszewce; tył spódnic krótszy i płytszy.

## Import (Roblox)
- Model i wagi na `cialo_b`, kobieta przez `roblox_k.py` (k3) z tego samego GLB. Bez `cage_skip` i bez wycinania „box”.
- Wspólny atlas 1024 + normal 1024 + MR 512. GLB zawiera części ciała poglądowego `Body_*` (bez głowy): nie importować.
- Trójkąty: `L1_Spod` 528, `L2_Gorset` 2188, `L3_Spodnica` 1328, `L4_Plaszcz` 2900, `L5_Kolnierz` 978, `L6_Buty` 1020,
  `L7_Ozdoby` 1705. Razem 10647 (limit 11700, warstwa 4000).
- BEZ kości `Cape*`, bez kołysania, bez zawiasów (`swing` / `extract` niepotrzebne). Wagi płaszcza: `UpperTorso`, od talii
  `LowerTorso`, w dolnych 40 % za nogą do 55 % `LeftUpperLeg` / `RightUpperLeg` (przejście w środkowych 0,2 studa), długie
  ostrza po bokach 12 %. Nie zamieniać na sam `UpperTorso` i nie dzielić na połowy. Spódnice: tułów, od bioder udo (i częściowo
  łydka) swojej strony.
- Część sztywna: tylko `L5_Kolnierz` (`UpperTorso`). Luźne (`loose`): brak.
- Wpis `OUTFITS` (`tools/postac/roblox_b.py`; kształt sprawdzony z tabelą na `origin/main` 2026-12-25, warstwy od ciała na zewnątrz):

```python
    "pani_nocy": {
        "glb": "v3_pani_nocy.glb",
        "maps": {"color": "v3_atlas.png", "normal": "v3_normal.png", "mr": "v3_mr.png"},
        "layers": ["L1_Spod", "L6_Buty", "L2_Gorset", "L3_Spodnica", "L4_Plaszcz", "L7_Ozdoby"],
        "fit": "strict",
        "rigid": ["L5_Kolnierz"],
        "hair": "all",
    },
```

## Fryzury kobiece (wszystkie 12, `v3_wlosy.png`; liczby = pary trójkątów, w nawiasie v2)
- 0 przecięć: `hair_k_bob`, `hair_k_crown`, `hair_k_highpony`, `hair_k_chignon`, `hair_k_lowpony`, `hair_k_pixie`,
  `hair_k_sidebraid` (13), `hair_k_twinbraids` (9).
- Zostaje: `hair_k_halfup` 35 (65), końce pasm przy klamrze i rozecie.
- Do zamiany: `hair_k_curls` 198 (262), `hair_k_fringe` 149 (205; z kołnierzem 47 zamiast 130, reszta to rozeta pod włosami),
  `hair_k_waves` 93 (113).
- Reguła `HeadB.OUTFIT_STYLES` (`swap` jest na gałęzi `zespol/postac/wlosy-stroje-v1`; na `origin/main` jeszcze tylko `only` i `never`):
  `pani_nocy = { swap = { hair_k_curls = "hair_k_bob", hair_k_fringe = "hair_k_bob", hair_k_waves = "hair_k_crown" } }`.
- Włosy za łopatki zasłaniają górę rozety; dół rozety, okna i ostrza zostają widoczne.

## Broń i siodło (`v3_bron.png`, bryły zastępcze; w nawiasie v2)
- Spoczynek, chód i bieg: 0 przecięć (buzdygan w spoczynku 30, kołczan w biegu 28). Broń 0,86-1,13 studa za osią tułowia.
- Drugi krok biegu (lewa noga z tyłu; w v2 nie był mierzony w tabeli): uniesiona fałda nad łydką dotyka broni skierowanej w dół
  przy lewym udzie: buzdygan 74 (145), miecz 34 (84), kostur 5 (28), kołczan 0 (64).
- Kołczan z gry (`WeaponLooks.quiver`): 0 we wszystkich pozach.
- W siodle ostrza schodzą po bokach, krótki środek brzegu wchodzi w zad wierzchowca.

## Barwienia
- `v3_maska.png` (biały = kolor główny): czarny aksamit płaszcza, gorsetu, rękawów i spódnicy. Karmin, szkło, srebro, koronka, skóra i
  złoto bez zmian. Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #36343B) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa: pl „Pani Nocy”, en „Lady of the Night”. Wspólna dla wszystkich klas, kobieta; para dla `wladca_nocy`
  (`outfit_lc_nightlord_black`): kupno jednego daje oba.
- `docs/zespol/postac/KARTA.md`: `postac.pani_nocy` | modelarz-postaci | `tools/postac/stroje/pani_nocy.py`;
  `zespol/postac/pani_nocy-v1` | v3 | podpis: płaszcz ze skrzydeł nietoperza z karminowymi oknami gotyckimi między srebrnymi żebrami
  i srebrną rozetą | do krytyka.
- Pomiary na kobiecie: 0 przecięć między częściami stroju oraz tkanin z ciałem w spoczynku, chodzie i biegu (oba kroki); 0
  ścianek buta przez płaszcz. Zostaje po 1-2 wierzchołki górnego brzegu nogawic wewnątrz `LowerTorso` (niewidoczne).
