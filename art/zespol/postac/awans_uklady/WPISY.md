# Wpisy do plików wspólnych: postac.awans_uklady v1

## Wgranie (właściciel albo operator-studio)
1. Tekstury z `art/vfx/` według `docs/ANIMACJE.md` §8 „Wgranie”, ID do `src/shared/Data/VfxTextures.luau` (`id = "rbxassetid://…"`):
   `band_soft` → `bandSoft`, `aurora` → `aurora`, `rune_sign` → `runeSign`, `frost_star` → `frostStar`,
   `moon_crescent` → `moonCrescent`, `moon_half` → `moonHalf`, `moon_full` → `moonFull`, `wolf_howl` → `wolfHowl`.
   Najważniejsze: `wolfHowl` i trzy księżyce (bez nich Wycie, Blask i Wschód Księżyca pokazują miękkie światło), potem `aurora`.
2. `art/zespol/postac/awans_uklady/lu_crystal.fbx` → `ReplicatedStorage.Assets.Vfx.lu_crystal` (jeden MeshPart, 46 trójkątów,
   bez tekstury). Bez niego kryształy lodu to dwa kliny.
3. Ikony `art/zespol/postac/awans_uklady/ikony/*.png` (15 × 512) → `tylko_2d/kosmetyki`, `import_ui.py --only kosmetyki`,
   wgranie atlasu `shop`.

## Zmienione pliki wspólne (już na gałęzi)
- `Data/Cosmetics.luau`: `LevelUpStyle` ma 16 układów zamiast 5, każdy kosmetyk `levelup_*` ma własny. Ceny i kolory bez zmian.
- `Data/VfxTextures.luau` (8 wpisów), `Data/VfxMeshes.luau` (`lu_crystal`), `Logic/CosmeticRules.luau` (domyślny `herald`).

## docs/DECYZJE.md
- 2026-12-23 postac Awans: każdy z 15 stylów i awans bez kosmetyku to osobna scena w `Logic/LevelUpScene` (aktorzy = czyste
  funkcje czasu; zapowiedź, kulminacja, wygaszenie; 1,8–2,5 s). Ten sam opis rysują świat i garderoba (`Vfx/LevelUpFx`) oraz
  klatki do oceny (`tools/postac/awans`). Zastępuje „7 stylów zostaje na starych układach” z DODATKI D3.5.
- Budżet sceny w `LevelUpScene.BUDGET` (test pilnuje); telefon, niska jakość i cudzy awans = wersja bez `extra`. Naraz
  5 cudzych scen (telefon 3), do 150 studów i do 80% limitu wiązek; dalej jeden pierścień. Własny awans zabiera miejsce cudzym.
- Zniknął słup światła 80 studów i dysk Neon 26 studów: duże rzeczy stoją nad głową, za plecami albo na ziemi.

## docs/SESJE.md
- postac.awans_uklady v1: `Logic/LevelUpScene`, `Vfx/LevelUpFx`, `EffectsController`, `Vfx/PreviewFx`, `Logic/PreviewFxPlan`,
  `Wardrobe/Preview`, `tests/levelupscene.spec`, `tools/vfx/levelup_textures.py`, `tools/vfx/lu_crystal.py`, `tools/postac/awans`.

## docs/PROGRESS.md
- Awans: czeka na wgranie 8 tekstur, bryły `lu_crystal` i 15 ikon; w Studio niesprawdzony (góra/dół obrazu zorzy na wiązce, bloom).

## docs/JAK-DODAC.md
- **Styl awansu**: scena w `Logic/LevelUpScene.scenes`, jej nazwa w `STYLES` i w `Cosmetics.LevelUpStyle`, `levelup.style` kosmetyku.
  Rzecz, po której styl się poznaje, nigdy nie jest `extra`. `tests/levelupscene.spec` sprawdza budżet, zasięg, początek i koniec;
  klatki: `lune run tools/postac/awans/klatki.luau`, `tools/postac/awans/plansza.py`.
