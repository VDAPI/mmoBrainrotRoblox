# Efekty broni dopasowane do broni (`postac.bron_dopasowanie`): wpisy do plików wspólnych

Właściciel, 2026-12-25: „Aury itp muszą być dostosowane pod bronie”.

## docs/DECYZJE.md
- Efekt broni siedzi na jej **części roboczej** (`Logic/WeaponWork`): ostrze, głowica, grot, głowica kostura, ramiona łuku, łęczysko
  kuszy, rant tarczy, kula, księga. Liczona raz przy założeniu z pudełka modelu i reguł typu (`Data/WeaponWork.RULES`), nigdy bliżej
  dłoni niż 0,42 studa; wielkość efektu 0,8–1,3 wielkości typu, górna granica 1,3 (v2; v1 schodziło do 0,65 i sztylet ginął z kamery gry).
- Wyjątek dla jednego modelu: `Data/WeaponWork.models[<model>] = { from, to, wide, deep, x, z }` (ułamki długości, jak `grip`).
- Druga ręka (tarcza, kula, księga, relikwia; nie kołczan) dostaje poświatę (tarcza tylko rant) i 35% cząstek broni, bez światła
  i brył; suma cząstek i świateł gracza bez zmian.
- (v2) Dokładna część robocza przychodzi z wierszem modelu: `work = { from, to, width }` w studach w układzie Grip (druga ręka: od środka
  rzeczy); `Logic/WeaponWork.index` szuka jej w `WeaponLooks.assets` i, gdy jest, w `Data/WeaponModels`. Wygrywa z `models` i z pudełkiem;
  zły wiersz = pomiar jak dotąd. Druga siatka „Ornament” nie jest mierzona i nie świeci.
- (v2) Ogień (`flare` w `CosmeticStyles`) przy głowicy na drzewcu i na ostrzu krótszym niż 1,8 studa jest 1,4 raza większy i leci wyżej,
  przy małych efektach jeszcze 1,3 raza; drzewce świeci w 60% (`glow.haft`). Smuga ciosu od 55% ostrza (kostur: od 40% głowicy).
- (v2) Na małej broni (efekt poniżej 0,8: sztylet, krótki miecz, różdżka, berło) gwiazdki, płatki i światełka pozostałych efektów są
  1,6 raza większe i unoszą się nad ramię (`SMALL`).
- (v2) Włócznia z głową szerszą niż 0,85 studa to halabarda: efekt jak na toporze dwuręcznym.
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

## docs/JAK-DODAC.md, wpis „Umiejętność / efekt broni” (v2)
- Nowe pole warstwy w `CosmeticStyles.Layer` trzeba przepisać też w funkcji `layer()` tego pliku, inaczej po cichu znika.

## docs/PROGRESS.md (Niedokończone)
- Dopasowanie efektów broni (2026-12-25): nieobejrzane w Studio na prawdziwych modelach; rant tarczy, cząstki na rancie
  (emiter Disc / Surface) i na kuli. Łuk w spoczynku leży przodem do ciała: przednie skrzydło Świętej Broni widać, tylne chowa peleryna.
