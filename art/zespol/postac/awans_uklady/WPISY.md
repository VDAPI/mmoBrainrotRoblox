# Wpisy do plików wspólnych: postac.awans_uklady v2

## Wgranie (właściciel albo operator-studio)
1. Tekstury z `art/vfx/` według `docs/ANIMACJE.md` §8 „Wgranie”, ID do `src/shared/Data/VfxTextures.luau` (`id = "rbxassetid://…"`):
   `band_soft` → `bandSoft`, `aurora` → `aurora`, `rune_sign` → `runeSign`, `frost_star` → `frostStar`,
   `moon_crescent` → `moonCrescent`, `moon_half` → `moonHalf`, `moon_full` → `moonFull`, `wolf_howl` → `wolfHowl`.
   Nowe w v2: `fire_tongue` → `fireTongue`, `corona` → `corona`, `flower_petal` → `flowerPetal`.
   Najważniejsze: `wolfHowl` i trzy księżyce. Bez nich Wycie, Księżycowy Blask i Wschód Księżyca grają stary efekt
   (`LevelUpScene.NEEDS`); po wpisaniu ID nowa scena włącza się sama. Potem `corona`, `aurora`, `fireTongue`, `flowerPetal`.
2. `art/zespol/postac/awans_uklady/lu_crystal.fbx` → `ReplicatedStorage.Assets.Vfx.lu_crystal` (jeden MeshPart, 46 trójkątów,
   bez tekstury). Bez niego kryształy lodu to dwa kliny.
3. Ikony `art/zespol/postac/awans_uklady/ikony/*.png` (15 × 512) → `tylko_2d/kosmetyki`, `import_ui.py --only kosmetyki`,
   wgranie atlasu `shop`.

## Zmienione pliki wspólne (już na gałęzi)
- `Data/Cosmetics.luau`: `LevelUpStyle` ma 16 układów zamiast 5, każdy kosmetyk `levelup_*` ma własny. Ceny i kolory bez zmian.
- `Data/VfxTextures.luau` (11 wpisów; `petal` i `flame` bez zbędnego `stand`), `Data/VfxMeshes.luau` (`lu_crystal`), `Logic/CosmeticRules.luau` (domyślny `herald`).

## docs/DECYZJE.md
- 2026-12-23 postac Awans: każdy z 15 stylów i awans bez kosmetyku to osobna scena w `Logic/LevelUpScene` (aktorzy = czyste
  funkcje czasu; zapowiedź, kulminacja, wygaszenie; 1,8–2,5 s). Ten sam opis rysują świat i garderoba (`Vfx/LevelUpFx`) oraz
  klatki do oceny (`tools/postac/awans`). Zastępuje „7 stylów zostaje na starych układach” z DODATKI D3.5.
- Budżet sceny w `LevelUpScene.BUDGET` (test pilnuje); telefon, niska jakość i cudzy awans = wersja bez `extra`. Naraz
  5 cudzych scen (telefon 3), do 150 studów i do 80% limitu wiązek; dalej jeden pierścień. Własny awans zabiera miejsce cudzym.
- Zniknął słup światła 80 studów i dysk Neon 26 studów: duże rzeczy stoją nad głową, za plecami albo na ziemi (słup zostaje
  tylko w Wyciu i Wschodzie Księżyca do wgrania ich tekstur).
- v2: promienie, odłamki i groty to wiązki z gradientem, nie części Neon; limit 15 części Neon na scenę (`BUDGET.neon`, test).
  Obraz może mieć `color2` (UIGradient od nasady do góry). Każda kulminacja ma falę światła na ziemi (8 studów średnicy).

## docs/SESJE.md
- postac.awans_uklady v2: `Logic/LevelUpScene`, `Vfx/LevelUpFx`, `EffectsController`, `Vfx/PreviewFx`, `Logic/PreviewFxPlan`,
  `Wardrobe/Preview`, `tests/levelupscene.spec`, `tools/vfx/levelup_textures.py`, `tools/vfx/lu_crystal.py`, `tools/postac/awans`.

## docs/PROGRESS.md
- Awans: czeka na wgranie 11 tekstur, bryły `lu_crystal` i 15 ikon; w Studio niesprawdzony (góra/dół obrazu zorzy na wiązce, bloom, ostre groty z wiązek o `CurveSize` 0).

## docs/JAK-DODAC.md
- **Styl awansu**: scena w `Logic/LevelUpScene.scenes`, jej nazwa w `STYLES` i w `Cosmetics.LevelUpStyle`, `levelup.style` kosmetyku.
  Rzecz, po której styl się poznaje, nigdy nie jest `extra`. `tests/levelupscene.spec` sprawdza budżet, zasięg, początek i koniec;
  klatki: `lune run tools/postac/awans/klatki.luau`, `tools/postac/awans/plansza.py`.
