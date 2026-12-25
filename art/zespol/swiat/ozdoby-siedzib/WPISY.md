# Ozdoby siedzib v01 (swiat.ozdoby-siedzib): dwa zestawy drobnych modeli na obrzeża placów i miejsc elit

Powód: krytyka z 2026-12-24 (puste place, „goła ziemia” przy elitach, tyły bez niczego). Budowa jak zestaw posterunku:
jeden GLB trzyma wiele elementów, gra stawia każdy osobno (`piece` w `Data/WorldModels`). Element to osobny obiekt
`<przedrostek>_<element>` (dziki: `dzikie_`, mroźny: `mrozne_`), początek u stopy, front −Y, bez obrotu.

- `world_seat_set_wild_01.glb`: 21 elementów, 29 805 trójkątów, 168 siatek (Łąki, Mroczny Bór, wybrzeże, Pustkowia).
- `world_seat_set_frost_01.glb`: 14 elementów, 19 736 trójkątów, 115 siatek (Lodowe Szczyty, smoki).
- **Skala ostateczna: gracz ma 5 studów, nie skalować** (także w miejscach powiększonych: patrz „Jak stawiać”).
- Katalog: `world_seat_set_*_montaz.png` (czerwony gracz tylko na renderach). Budowa: `build_wild.py`, `build_frost.py`,
  wspólne narzędzia `wspolne.py` (`--glb`, `--work <elementy>`, `--final`). Skrypt usuwa ściany niewidoczne z zewnątrz.

## Zestaw dziki (`world_seat_set_wild_01`)
Kolizja w układzie elementu (Blender: x w prawo, y do tyłu, z w górę): p = pudełko szer.×głęb., w = walec, @ środek, ∠ obrót.

| element | co to | trójkąty / siatki | szer. × głęb. × wys. | r obrysu | kolizja |
|---|---|---|---|---|---|
| `slup` | pień z pazurami | 1125 / 7 | 5.9 × 5.3 × 11.9 | 4.3 | w r 1.5 z 0–10.5 @(0.1, 0) |
| `wilk` | wilk wyjący, wykuty z głazu | 1178 / 6 | 7.3 × 4.9 × 9.8 | 4.5 | p 4.6×3.4 z 0–2.35 @(0.0, 0.0); w r 1.6 z 2.35–9 @(0.2, 0.1) |
| `kosci` | stos kości, czaszka tura | 1777 / 8 | 9.2 × 7.1 × 5.6 | 6.1 | p 3.6×4.0 z 0–3.2 @(0.3, -1.4); p 6.4×3.9 z 0–1.2 @(-0.2, -0.1) |
| `palisada` | wrak palisady | 1055 / 8 | 15.8 × 7.8 × 8.9 | 10.1 | p 5.9×1.8 z 0–7.4 @(-4.0, 0.1); p 1.6×1.8 z 0–2.6 @(1.3, 0.1); p 5.3×1.8 z 0–7.4 @(4.8, 0.1); p 6.8×1.2 z 0–1.05 @(-2.4, -3.4) ∠57.5; p 5.8×1.2 z 0–1.4 @(3.6, -2.2) ∠45.9 |
| `krag` | krąg krzywych kijów, zielona latarnia | 2341 / 10 | 9.8 × 9.0 × 10.0 | 7.0 | w r 0.45 z 0–5.2 @(2.65, -3.39); w r 0.45 z 0–5.2 @(4.29, -0.35); w r 0.45 z 0–5.2 @(3.16, 2.91); w r 0.45 z 0–9 @(0, 4.3); w r 0.45 z 0–5.2 @(-3.16, 2.91); w r 0.45 z 0–5.2 @(-4.29, -0.35); w r 0.45 z 0–5.2 @(-2.65, -3.39); w r 1.4 z 0–1.65 @(0, 0.9) |
| `stol` | pień-stół z butelkami | 1165 / 11 | 8.4 × 6.3 × 4.6 | 5.6 | w r 2.15 z 0–2.7 @(0, 0); w r 0.8 z 0–1.35 @(-3.7, -1.3); w r 0.8 z 0–1.2 @(3.1, -2.2) |
| `drzewo` | skręcone martwe drzewo | 1329 / 5 | 11.5 × 8.0 × 16.0 | 7.2 | w r 1.45 z 0–6.5 @(0.35, 0); w r 1.1 z 6.5–11 @(-0.6, 0) |
| `runa1` | kamień runiczny | 477 / 6 | 5.8 × 4.4 × 9.1 | 3.8 | p 3.5×1.9 z 0–8.4 @(0.0, 0.0) |
| `runa2` | kamień runiczny pęknięty | 417 / 4 | 6.9 × 7.2 × 5.4 | 5.6 | p 3.7×2.0 z 0–5 @(-0.7, 0.5); p 2.8×3.4 z 0–1.2 @(1.9, -2.6) ∠-28 |
| `zarnik` | żarnik rytualny | 1585 / 9 | 6.0 × 6.4 × 8.7 | 4.6 | w r 2.75 z 0–0.6 @(0, 0); w r 2.1 z 0.6–5.2 @(0, 0) |
| `wywerna` | osmalony szkielet wywerny | 2020 / 8 | 18.5 × 8.8 × 9.2 | 10.7 | p 6.6×4.0 z 0–3.4 @(-0.7, 0.4); p 3.6×1.5 z 0–0.9 @(-5.8, 0.6); p 3.6×2.6 z 0–2.6 @(4.4, -0.9); p 3.4×2.2 z 0–2 @(7.9, -1.7) |
| `gniazdo` | gniazdo, nakrapiane jaja | 1823 / 9 | 7.5 × 7.4 × 3.1 | 5.4 | w r 3 z 0–1.4 @(0, 0); w r 1.7 z 1.4–2.7 @(0, 0) |
| `zarzewie` | komin żaru | 718 / 7 | 11.0 × 11.2 × 4.9 | 8.1 | w r 4.3 z 0–0.8 @(0, 0); w r 2.7 z 0.8–2 @(0, 0); w r 1.9 z 2–4.2 @(0, 0) |
| `bazalt` | zwalone kolumny bazaltu | 701 / 3 | 12.4 × 9.2 × 9.7 | 8.7 | p 7.8×3.5 z 0–5 @(0.0, 2.0); p 4.6×3.2 z 5–8.4 @(0.5, 2.1); p 8.2×1.9 z 0–2.6 @(1.5, -0.2); p 1.8×2.1 z 0–2.4 @(-4.8, 1.3); p 6.0×1.7 z 0–1.55 @(-1.5, -3.3) ∠-34; p 6.0×1.7 z 0–1.6 @(3.6, -2.4) ∠-16 |
| `lup` | łup przemytników | 1887 / 10 | 10.6 × 6.8 × 5.3 | 7.1 | p 3.6×2.4 z 0–1.9 @(-1.2, -0.4) ∠-12; p 2.6×2.5 z 0–3.7 @(2.1, 1.4); w r 1.2 z 0–2.65 @(-2.9, 1.9); p 2.2×1.9 z 0–1.95 @(4.8, -1.8) ∠-28; p 3.6×1.2 z 0–3.4 @(-1.0, 1.4) ∠-12 |
| `muszla` | olbrzymia muszla z glonem | 1442 / 9 | 10.0 × 7.4 × 6.3 | 6.3 | p 6.0×2.8 z 0–5.6 @(-0.3, 0.3) ∠-34; w r 2 z 0–5.2 @(0.3, 0.3) |
| `lodz` | wręgi rozbitej łodzi | 1653 / 7 | 16.5 × 9.1 × 7.0 | 9.9 | p 12.2×4.7 z 0–3.6 @(0.1, 0.4); p 1.8×1.4 z 0–5.8 @(7.1, 0.1); p 2.4×1.9 z 0–1.9 @(-1.2, -3.7) ∠-66 |
| `towary` | towary kupca | 1802 / 9 | 10.2 × 6.0 × 6.0 | 6.4 | p 6.9×3.7 z 0–2.6 @(-0.1, 0.0); p 2.9×2.8 z 2.6–4.1 @(-2.1, 0.6); p 5.2×2.5 z 0–1.6 @(-2.5, -2.2); p 1.9×2.3 z 2.6–3.1 @(0.4, 0.8); w r 0.9 z 0–2.6 @(3.5, -0.8) |
| `studnia` | kamienna studnia | 1772 / 12 | 6.4 × 6.7 × 8.5 | 4.7 | w r 2.35 z 0–2.45 @(0, 0); p 0.6×0.6 z 2.45–6.5 @(-1.9, 0.0); p 0.6×0.6 z 2.45–6.5 @(1.9, 0.0); p 5.6×4.2 z 6.3–8.3 @(0.0, 0.0); w r 0.62 z 0–0.95 @(2.4, -2.3) |
| `wozek` | wózek z sianem | 1438 / 8 | 11.7 × 7.3 × 8.1 | 7.4 | p 6.9×5.4 z 0–4.6 @(-0.2, 0.0); p 2.8×2.8 z 0–1.5 @(4.6, 0.0) |
| `brama` | brama z szyldem wozu | 2100 / 12 | 20.8 × 4.5 × 14.1 | 10.8 | p 1.2×1.2 z 0–13 @(-7.4, 0.0); p 1.2×1.2 z 0–13 @(7.4, 0.0); p 18.2×1.2 z 10.9–13.4 @(0.0, 0.0); p 1.8×1.8 z 0–1.5 @(9.5, 0.4); w r 0.9 z 0–1.95 @(-9.4, 0.3) |

## Zestaw mroźny (`world_seat_set_frost_01`)

| element | co to | trójkąty / siatki | szer. × głęb. × wys. | r obrysu | kolizja |
|---|---|---|---|---|---|
| `rycerz1` | rycerz w lodzie, włócznia | 1412 / 11 | 7.6 × 7.9 × 8.4 | 5.8 | w r 2.45 z 0–7.6 @(0.1, 0) |
| `rycerz2` | rycerz w lodzie, na kolanie | 1241 / 10 | 7.6 × 7.4 × 7.2 | 5.4 | w r 2.4 z 0–6.2 @(0, 0) |
| `oreze` | tarcze i włócznie w śniegu | 1377 / 8 | 9.4 × 6.0 × 10.4 | 5.8 | p 7.4×2.3 z 0–2.6 @(0.3, -0.2) |
| `misa` | misa zimnego ognia | 1441 / 8 | 6.6 × 6.0 × 8.1 | 4.7 | w r 2.35 z 0–0.5 @(0, 0); w r 1.5 z 0.5–2.6 @(0, 0); w r 2.2 z 2.6–5 @(0, 0) |
| `barykada` | rozbita barykada | 1650 / 8 | 15.9 × 7.1 × 5.5 | 9.0 | p 8.0×3.4 z 0–4.2 @(-2.6, 0.1); p 3.9×3.5 z 0–3.4 @(4.5, 0.1); p 5.0×0.9 z 0–0.85 @(2.8, -3.5) ∠-14 |
| `zebra` | żebra smoka w śniegu | 2501 / 4 | 19.4 × 10.2 × 9.6 | 11.5 | 13 słupków r 0.6 przy żebrach, z 0–5 (przejście między nimi) |
| `gniazdo` | pęknięte jaja smoka, zimny ogień | 1436 / 8 | 10.3 × 11.1 × 5.1 | 8.0 | w r 3.9 z 0–1.4 @(0, 0); w r 1.3 z 1.4–3.9 @(-1.35, 0.75); w r 1.2 z 1.4–3.6 @(1.55, 0.95); w r 1.4 z 1.4–2.4 @(0.1, -1.15); w r 1 z 0–0.8 @(2.6, -4.5) |
| `kolumna` | zwalona kolumna z kolcami | 1331 / 6 | 15.8 × 6.8 × 6.1 | 8.8 | p 4.2×4.2 z 0–1 @(-5.6, 0.3); w r 1.6 z 1–4.4 @(-5.6, 0.3); p 3.5×2.8 z 0–2.65 @(-1.3, -1.4) ∠-11.6; p 3.3×2.8 z 0–2.6 @(2.8, -0.8) ∠16.2; p 3.0×3.8 z 0–3.4 @(5.8, 0.5) ∠24 |
| `dlon` | kamienna ręka olbrzyma | 1142 / 6 | 9.4 × 7.3 × 7.8 | 6.4 | p 3.9×2.8 z 0–4.8 @(0.1, 0.2); p 4.0×2.0 z 4.8–7.4 @(0.1, 0.2); p 2.8×1.1 z 0–1.1 @(3.7, -2.4) ∠33 |
| `glowa` | kamienna głowa olbrzyma | 1413 / 9 | 10.5 × 9.2 × 9.2 | 7.5 | w r 2.9 z 0–7.6 @(-0.6, 0.6); p 4.3×3.0 z 0–2.6 @(0.2, -1.5) |
| `palenisko` | misa ognia olbrzymów | 1504 / 12 | 11.8 × 10.4 × 11.9 | 8.0 | w r 4.1 z 0–0.65 @(0, 0); w r 3 z 0.65–3.6 @(0, 0); w r 3.8 z 3.6–5.9 @(0, 0) |
| `sople` | skała z soplami | 692 / 5 | 10.3 × 6.5 × 8.2 | 6.2 | p 3.8×3.3 z 0–5.2 @(-2.1, 0.5); p 4.2×3.2 z 0–4.6 @(1.9, 0.5); p 8.5×3.7 z 4.6–7.6 @(0.3, 0.4) |
| `stojak` | stojak myśliwych ze skórami | 1581 / 9 | 13.0 × 6.2 × 8.7 | 7.5 | p 8.8×2.1 z 0–6.2 @(0.0, -0.2); p 2.4×1.8 z 0–1 @(-2.5, -2.5); w r 0.75 z 0–1.15 @(2.6, -2.7) |
| `drogowskaz` | runiczny drogowskaz | 1015 / 11 | 7.7 × 6.0 × 9.6 | 4.9 | w r 2.1 z 0–1.2 @(0, 0); p 2.4×1.8 z 1.2–8 @(0.0, 0.0) |

Bez kolizji: liny, rogi, płomienie, drzazgi, żagiew, drobne kamienie, zaspy (najwyżej 1.1 nad ziemię), drzewca włóczni.
Brama: 13.4 wolnego między kamieniami słupów, dół szyldu 8.15, zastrzały schodzą do 7.4 tylko przy słupach.

## Światła i efekty (w danych elementów)
Zielone #79F26A: `krag` (zasięg 22), `stol` (9). Ogień #FF9147: `zarnik` 26, `palenisko` 40, `zarzewie` 22 + dym. Zimne
#7FD4FF: `misa` 24, `gniazdo` (mroźne) 20, po 9 przy rycerzach, głowie i drogowskazie. Latarnie nocne: `lup`, `towary`,
`studnia`, `brama` (2), `drogowskaz`. Na jeden plac najwyżej 2 elementy z ogniem lub zimnym ogniem (budżet świateł).

## Jak stawiać
- Tylko na obrzeżu: r obrysu z tabeli + 2 studs poza wolnymi kręgami placu i elity, poza drogami, wejściami, kotwicami
  zadań i miejscami postaci. Front (−Y) do środka placu. 3–5 elementów na miejsce, wysoki (6–10) z niskim (2–4), nigdy
  dwa takie same w jednym kadrze.
- Zestaw dziki ma element `brama`, a gra dokłada element o tej nazwie na środek każdego wpisu zestawu: **wpis ozdób bez bramy
  musi mieć `gateless = true`**.
- Rozstawienie (2026-12-24): tabela w `Data/WorldModels/Dressing.luau` (miejsce, zestaw, elementy w jego układzie, w studach
  świata). Rola `dressing` dopuszcza ten sam zestaw w wielu miejscach; reguły z tej listy sprawdza `worldmodels_dressing.spec`.
- Spód każdego elementu schodzi 0.5–1 pod zero: na równym `sink` 0.1–0.2, na skosie do 0.4 (spadek pod obrysem do ok. 1.5).
- Wpis zestawu nie może mieć `scale` (skaluje też elementy): miejsca powiększone dostają osobny wpis zestawu bez skali.

## Propozycje miejsc (id z /tmp/krytyka.txt)
| id | gdzie pusto | elementy |
|---|---|---|
| bandit_camp | środek, elita za palisadą | `lup`, `palisada`, `slup`; przy wejściu `towary` |
| merchant_waystation | trawnik bez bramy, tyły straganów | `brama` nad wejściem, `studnia` na środku podwórza, `towary`, `wozek` |
| port_mists_town | brak bramy, mały targ | `brama`, 2 × `towary` (różne obroty), `studnia`, `wozek` |
| windmill | brak podwórza | `wozek`, `studnia`, `towary` |
| mill_village | pobocza ścieżek | `wozek`, `studnia` |
| witch_hut | goły plac i krąg elity | `krag` za elitą, `stol`, `drzewo`, `kosci` |
| cult_village | brak osi brama–ołtarz | 2 × `zarnik` po bokach drogi, `runa1`, `runa2` |
| whisper_circle | płaski pusty krąg | `runa1`, `runa2` na skraju, `drzewo` |
| cave_cliff, wolf_den | gołe podwórze, brak śladów wilków | `slup`, `wilk`, `kosci`, `drzewo` |
| bear_ravine (`bear_hollow` od v02 ma własne) | leże elity bez niczego | `slup`, `kosci` |
| troll_village | goły brzeg elity | `kosci`, `slup`, `palisada` |
| heart_tree | południe: same korzenie | zdjęte 2026-12-25: model v03 ma własne wyposażenie z każdej strony |
| rotting_grove, bat_cliffs (haunted_ruins od v02 bez zestawu) | pusty plac | `drzewo`, `runa2`, `kosci`; bat_cliffs także `krag` |
| toad_mire | elita na gołej ziemi | `drzewo`, `krag` |
| crab_cove | goła łacha elity | `muszla`, `lodz` |
| smuggler_wreck, cape_lighthouse | plaża, wejście | `lodz`, `lup`, `muszla` |
| wyvern_crags | goły popiół elity, jaja jak czaszki | `gniazdo`, `wywerna`, `bazalt` |
| lava_forge | pusty róg elity | `bazalt`, `zarzewie`, `zarnik` |
| burnt_ruins, burnt_ford | pobocza, niska sylwetka | `zarzewie`, `palisada`; przy brodzie `wywerna` |
| desert_tombs, dead_oasis | goła ziemia elity | `wywerna`, `kosci`, `runa2` |
| salamander_springs, scorpion_nests, basilisk_lair | plac | `zarzewie`, `bazalt`, `gniazdo` |
| ice_watch | tył donżonu z elitą, brak zamarzniętych rycerzy | `rycerz1`, `rycerz2`, `oreze`, `barykada`, `misa` |
| dragon_temple | oba place to goły śnieg | `zebra`, `gniazdo` (mroźne), `kolumna`, 2 × `misa` |
| giant_statues | pusty szczyt, tyły od wejścia | `dlon`, `glowa`, `palenisko`, `drogowskaz` przy wejściu |
| giants_hold | dziedzińce | `palenisko`, `dlon`, `kolumna` |
| mammoth_graveyard | wokół bramy z kłów | `zebra` nie (to smok); `stojak`, `drogowskaz`, `sople` |
| trapper_camp | brzeg obozu | `stojak`, `sople`, `drogowskaz` |
| harpy_rocks, yeti_caves, ice_wolf_valley, crystal_heart | podnóża, skraj | `sople`, `drogowskaz`, `oreze`; yeti także `stojak` |

## Samokrytyka
- Poprawione po pierwszej próbie: jaja (duże ciemne plamy czytały się jak oczodoły → 25 drobnych piegów), oczy głowy
  olbrzyma (wyglądały jak okulary → ciężkie powieki i zimna szpara), blok lodu (gładki klosz → kilka wielkich ścian),
  muszla (ślimak stał otworem do góry → spirala do widza), kolumna (rowki nieczytelne → 9 głębokich).
- Runy wymyślone (łuki, daszki, kropki), żadna kreska nie przecina drugiej; brak krzyży, krwi, ludzkich czaszek, szubienic.
- Najsłabsze: rycerze w lodzie z ponad 30 studów na tle śniegu są blade; stawiać na tle skały lub muru.
- Szkło w Roblox (`bryla`, przezroczystość 0.6) trzeba obejrzeć po wgraniu; renderu Studio jeszcze nie było.
