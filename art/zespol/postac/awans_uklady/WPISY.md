# Wpisy do plików wspólnych: postac.awans_uklady v7

## Wgranie (właściciel albo operator-studio)
Komplet leży w `/mnt/project-files/zespol/postac/R14/awans_uklady/v7_do_wgrania/` (zastępuje foldery v1–v6; żaden plik z nich
nie był wgrany). Źródła: `art/vfx/`, `art/zespol/postac/awans_uklady/`.
1. 25 tekstur według `docs/ANIMACJE.md` §8 „Wgranie”, ID do `src/shared/Data/VfxTextures.luau` (`id = "rbxassetid://…"`):
   `band_soft` → `bandSoft`, `aurora` → `aurora`, `rune_sign` → `runeSign`, `rune_sign_b` → `runeSignB`, `rune_sign_c` → `runeSignC`,
   `frost_star` → `frostStar`, `frost_arm` → `frostArm`, `rime` → `rime`, `light_shaft` → `lightShaft`, `voice_arc` → `voiceArc`,
   `wreath` → `wreath`, `moon_crescent` → `moonCrescent`, `moon_half` → `moonHalf`, `moon_full` → `moonFull`, `wolf_howl` → `wolfHowl`,
   `fire_tongue` → `fireTongue`, `corona` → `corona`, `flower_petal` → `flowerPetal`,
   `scorch` → `scorch`, `aurora_ground` → `auroraGround`, `oath_ring` → `oathRing`,
   `snow_wind` → `snowWind`, `snow_whirl` → `snowWhirl`, `storm_flake` → `stormFlake`, `snow_streak` → `snowStreak`.
   Nowe w v7 (śnieg z własną niebieską krawędzią, Awans Śnieżycy): `snow_wind`, `snow_whirl`, `storm_flake`, `snow_streak`; przerysowany
   `oath_ring` (ciemna krawędź, czytelny na jasnej trawie). Nowe w v5: tylko `oath_ring` (krąg z podziałką i 12 nierównymi promieniami, awans bez kosmetyku); reszta bez zmian od v4.
   Nowe w v4: `scorch` (wypalony krąg z żarem), `aurora_ground` (odbicie zorzy). Przerysowane w v4: `rime` (gałązki na brzegu),
   `fire_tongue` (dolna trzecia pusta).
   Nowe w v3: `rune_sign_b`, `rune_sign_c`, `frost_arm`, `rime`, `light_shaft`, `voice_arc`, `wreath`. Przerysowane: `wolf_howl`
   (zamknięty pysk), `fire_tongue` (wygaszony dół). Znaki run są własne: celowo nie przypominają odala ani sig (zakaz Roblox).
2. `lu_crystal.fbx` → `ReplicatedStorage.Assets.Vfx.lu_crystal` (jeden MeshPart, 46 trójkątów, bez tekstury). Używa go Mroźny krąg
   (kryształy i odłamki) i Żarzące iskry (bryły lawy).
3. Ikony `ikony/*.png` (15 × 512, wszystkie nowe; w v5 zmieniony Awans Wycia, w v7 Awans Śnieżycy) → `tylko_2d/kosmetyki`, `import_ui.py --only kosmetyki`, wgranie atlasu `shop`.

## Zapas przed wgraniem
- Bez swoich obrazów trzy style grają **stary efekt** sprzed 2026-12-23 (`LevelUpScene.NEEDS`, funkcja `before`): Awans Wycia
  (`wolfHowl`) słup i krąg runiczny, Księżycowy Blask (`moonCrescent`, `moonHalf`, `moonFull`) trzy pierścienie, Wschód Księżyca
  (`moonCrescent`) słup światła. Po wpisaniu ID nowa scena włącza się sama, bez zmiany kodu.
- Reszta gra nową scenę od razu, a brakujący obraz zastępuje pole `stand` (np. `frostArm` → `snowflake`, `wreath` i `rime` →
  `dustRing`, `runeSign*` → `star`, `lightShaft` → `glow`). Płomień Serii ma do wgrania `scorch` ciemny krąg pyłu z żarem, Awans Zorzy bez
  `auroraGround` dwie plamy światła jak w v3, Żarzące iskry bez `fireTongue` stare położenie języków ognia. Księżycowy Ogień ma wtedy gładką czarną kulę zamiast tarczy z kraterami.
  Bez `lu_crystal` kryształy i lawa to pary klinów. Awans bez kosmetyku nie czeka na nic: miecz jest z części, a krąg zastępuje wgrany `runeWarrior` (trzy miecze). Śnieżyca bez swoich 4 tekstur bierze `beamHoly`, `swirl`, `snowflake` i `glow`: wir jest cały, tylko
  bez niebieskiej krawędzi. Podgląd: `v7_04_przed_wgraniem_tekstur.png`.

## Zmienione pliki wspólne (już na gałęzi)
- `Data/Cosmetics.luau`: `LevelUpStyle` ma 16 układów zamiast 5, każdy kosmetyk `levelup_*` ma własny. Ceny i kolory bez zmian.
- v4: `Data/Localization/pl.luau` i `en.luau`: `cosmetic.levelup_quarry` = „Trofeum Łowcy” / „Hunter's Trophy” (id bez zmian);
  `wiki/src/data`, `docs/PRZEDMIOTY.md` przeliczone.
- `Data/VfxTextures.luau` (25 wpisów; `petal` i `flame` bez zbędnego `stand`), `Data/VfxMeshes.luau` (`lu_crystal`), `Logic/CosmeticRules.luau` (domyślny `herald`).

## docs/DECYZJE.md
- 2026-12-23 postac Awans: każdy z 15 stylów i awans bez kosmetyku to osobna scena w `Logic/LevelUpScene` (aktorzy = czyste
  funkcje czasu; zapowiedź, kulminacja, wygaszenie; 1,8–2,5 s). Ten sam opis rysują świat i garderoba (`Vfx/LevelUpFx`) oraz
  klatki do oceny (`tools/postac/awans`). Zastępuje „7 stylów zostaje na starych układach” z DODATKI D3.5.
- Budżet sceny w `LevelUpScene.BUDGET` (test pilnuje); telefon, niska jakość i cudzy awans = wersja bez `extra`. Naraz
  5 cudzych scen (telefon 3), do 150 studów i do 80% limitu wiązek; dalej jeden pierścień. Własny awans zabiera miejsce cudzym.
- Zniknął słup światła 80 studów i dysk Neon 26 studów: duże rzeczy stoją nad głową, za plecami albo na ziemi (słup zostaje
  tylko w Wyciu i Wschodzie Księżyca do wgrania ich tekstur).
- v2: promienie, odłamki i groty to wiązki z gradientem, nie części Neon; limit 15 części Neon na scenę (`BUDGET.neon`, test).
  Obraz może mieć `color2` (UIGradient od nasady do góry).
- v3: fala światła na ziemi (tekstura „ring”) tylko w 3 scenach (bez kosmetyku, Płomień Serii, Awans Wycia), limit 6 pilnuje test;
  każda inna scena ma własny ślad na ziemi. Nowe pola aktora: `half` (jeden klin szpica) i `tip` (koniec wstęgi gaśnie).
- v4: fala światła na ziemi już tylko w 2 scenach (bez kosmetyku, Awans Wycia), limit w teście 3. Śnieżyca: 7 płatków z jednej
  tekstury (wielki i wieniec 6), drobne to cząsteczki; przed postacią wstęgi mają 30% krycia.
- v5: awans bez kosmetyku to wzniesiony miecz (zamiast grotu): wychodzi z kręgu na ziemi, w 0,80 s błysk na ostrzu i fala światła
  od stóp razem, wszystko gaśnie jednym ruchem do 1,77 s. Śnieżyca: 7 płatków w trzech rozmiarach (1 / 1,6 / 2,4) jedzie po łuku
  wiru zamiast wieńca; pole `turning` wstęgi = pętla wokół postaci, w garderobie rysowana miękkimi plamami (bez uciętych końców).
- v6: Śnieżyca: każdy z 7 płatków ma własny kąt i miejsce (od kulminacji nie nachodzą na siebie), granatową krawędź z tej samej
  tekstury (czytelne na jasnej trawie), pętla w garderobie cieńsza. Awans bez kosmetyku: szersza klinga, bursztynowe podłoże i
  poświata, fala 9,5 zamiast 12, deszcz iskier z ostrza.
- v7: Śnieżyca: jeden wir z 17 wiązek (3,35 obrotu, od 1 do 2 szerokości postaci) trwa przez kulminację, przyspiesza w 1,4 s i
  rozrywa się po 2,0 s; wielki płatek jedzie na przedzie górnego zwoju, sześć mniejszych (60–25%) za nim po tej samej drodze;
  10 smug śniegu zamiast kulistej poświaty; niebieska krawędź jest w teksturach, więc płatek to jeden obraz. Zwoje w garderobie:
  `LevelUpFx.PATCHES` (mgła i nitka). Zastępuje v5–v6.
- v7: awans bez kosmetyku trwa 2,0 s: spadająca iskra, miecz z obrotem, blask od jelca po sztych (0,64–0,80), krótkie pchnięcie w dół
  (0,98) puszcza falę, miecz rozsypuje się od głowicy po sztych w złoty pył. Stare złoto #D9A23C zamiast pomarańczu.

## docs/SESJE.md
- postac.awans_uklady v7: `Logic/LevelUpScene`, `Vfx/LevelUpFx`, `EffectsController`, `Vfx/PreviewFx`, `Logic/PreviewFxPlan`,
  `Wardrobe/Preview`, `tests/levelupscene.spec`, `tools/vfx/levelup_textures.py`, `tools/vfx/lu_crystal.py`, `tools/postac/awans`.

## docs/PROGRESS.md
- Awans: czeka na wgranie 25 tekstur, bryły `lu_crystal` i 15 ikon; w Studio niesprawdzony (góra/dół obrazu zorzy na wiązce, bloom, ostre promienie z wiązek o `CurveSize` 0, jasność miecza z części Neon).

## docs/JAK-DODAC.md
- **Styl awansu**: scena w `Logic/LevelUpScene.scenes`, jej nazwa w `STYLES` i w `Cosmetics.LevelUpStyle`, `levelup.style` kosmetyku.
  Rzecz, po której styl się poznaje, nigdy nie jest `extra`. `tests/levelupscene.spec` sprawdza budżet, zasięg, początek i koniec;
  klatki: `lune run tools/postac/awans/klatki.luau`, `tools/postac/awans/plansza.py`.
