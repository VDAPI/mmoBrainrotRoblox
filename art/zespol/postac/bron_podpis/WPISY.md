# Wpisy: podpisy efektów broni (`postac.bron_podpis` v1)

## Wgranie (właściciel, Studio w trybie Edit)
1. Import 3D (zwykły model, bez rigu): `wfx_grot.glb`, `wfx_sople.glb`, `wfx_piora.glb`. Tekstury są w plikach; `*_color.png` to kopie.
2. Cała treść `tools/studio/import_weapon_fx.luau` do paska poleceń, Enter. Ma napisać „made 6 weapon signature models". Zapisać miejsce.
3. Ikony `weapon_*.png` do folderu właściciela `tylko_2d/kosmetyki`, potem `import_ui.py --only kosmetyki` i wgranie atlasu `shop`.

Bez modeli w `ReplicatedStorage.Assets.CosmeticWeapons` gra i garderoba rysują stary wygląd (`CosmeticStyles.before`), osobno dla każdego efektu.

## docs/DECYZJE.md
- 2026-12-23 postac.bron_podpis: efekt broni może mieć podpis z brył (`Data/WeaponFx`), poruszany jedną funkcją
  (`Logic/WeaponFxMotion`) w grze, garderobie i na renderach. Grot = trzy odłamki co 2,6 s pękają i się zatrzaskują; Lodowe
  Ostrze = grzebień kryształów rosnący od chwytu; Święta Broń = para skrzydeł przy jelcu. Kopia Neon Świętej Broni 0,12 → 0,35.
- Arkusz smugi zamachu pod podpisem ma przezroczystość 0,7 zamiast 0,3 (`WeaponFx.SHEET_ALPHA`); ruch niosą cienkie wstęgi brył.

## docs/MAPA-KODU.md (przy `Data/CosmeticStyles`)
- podpisy broni: `Data/WeaponFx`, `Logic/WeaponFxMotion`, `Util/WeaponFxLook`, `CosmeticFxController`; rendery `tools/postac/bron`.

## docs/PROGRESS.md
- Podpisy broni czekają na import trzech GLB; w Studio niesprawdzone (wielkość na prawdziwych modelach broni, bloom, telefon).

## Już zmienione poza plikami rzeczy
- `tools/balance_reasons.luau`: jedna linia `Data/WeaponFx` na liście „wygląd" (bez niej pada test Balance ledger).
- `tools/postac/aury/tlo.py`: `main()` tylko przy uruchomieniu, żeby dało się go zaimportować.
