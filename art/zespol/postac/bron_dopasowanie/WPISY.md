# Efekty broni dopasowane do broni (`postac.bron_dopasowanie`): wpisy do plików wspólnych

Właściciel, 2026-12-25: „Aury itp muszą być dostosowane pod bronie”.

## docs/DECYZJE.md
- Efekt broni siedzi na jej **części roboczej** (`Logic/WeaponWork`): ostrze, głowica, grot, głowica kostura, ramiona łuku, łęczysko
  kuszy, rant tarczy, kula, księga. Liczona raz przy założeniu z pudełka modelu i reguł typu (`Data/WeaponWork.RULES`), nigdy bliżej
  dłoni niż 0,42 studa; wielkość efektu 0,65–1,3 wielkości typu, górna granica 1,3.
- Wyjątek dla jednego modelu: `Data/WeaponWork.models[<model>] = { from, to, wide, deep, x, z }` (ułamki długości, jak `grip`).
- Druga ręka (tarcza, kula, księga, relikwia; nie kołczan) dostaje poświatę (tarcza tylko rant) i 35% cząstek broni, bez światła
  i brył; suma cząstek i świateł gracza bez zmian.
- Świecąca kopia broni rośnie o stały margines z każdej strony, nie o procent długości.

## docs/SESJE.md
- Pliki: `Data/WeaponWork`, `Logic/WeaponWork`, `Data/WeaponFx` (Seat), `Logic/WeaponFxMotion`, `Util/WeaponFxLook.hold`,
  `Util/CosmeticLook.applyWeapon`, `Util/WeaponBuild` (atrybut `WeaponModel`), `CosmeticFxController`, `Vfx/PreviewFx`,
  `tools/weapons/prepare_glb.py` (`marks_of`), `tools/postac/bron`, `tests/weaponwork.spec`.

## docs/JAK-DODAC.md, wpis „Model broni”
- Po `hold`: efekt broni sam znajduje ostrze albo głowicę. `prepare_glb.py` drukuje pod każdym modelem gotową linię do
  `Data/WeaponWork.models`; wklej ją tylko wtedy, gdy efekt siedzi źle (broń z głową w połowie drzewca, bardzo gruby jelec).

## docs/MAPA-KODU.md
- Dopasowanie efektów broni: `Data/WeaponWork`, `Logic/WeaponWork` → `Util/WeaponFxLook.hold`.

## docs/PROGRESS.md (Niedokończone)
- Dopasowanie efektów broni (2026-12-25): nieobejrzane w Studio na prawdziwych modelach; rant tarczy, cząstki na rancie
  (emiter Disc / Surface) i na kuli.
