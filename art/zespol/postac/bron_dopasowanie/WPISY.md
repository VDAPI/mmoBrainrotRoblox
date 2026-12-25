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
- (v2) Ogień (`flare` w `CosmeticStyles`) przy głowicy na drzewcu jest 1,4 raza większy i leci wyżej, na różdżce jeszcze 1,3 raza; drzewce świeci w 60% (`glow.haft`). Smuga ciosu od 55% ostrza.
- (v3, zastępuje `SMALL` z v2) Broń, której czubek jest bliżej niż 1,95 studa od dłoni (sztylet, krótki miecz, różdżka), zasłania z kamery
  gry naramiennik (`WeaponWork.HIDDEN`, `Seat.out`): cząstki rodzą się na górnej części ostrza i do 0,25 studa za czubkiem, 0,4 studa od
  ciała, 2,1 raza większe (`hidden` w warstwie = jeszcze więcej); wielka śnieżynka Zamarzniętej Broni 1,3 raza większa i przy czubku.
  Żadna cząstka nie rośnie przez to ponad 1,6 studa (`most`), przygaszone warstwy (mgła) nie rosną, a `hidden = 0` zostawia warstwę na metalu
  (Lodowcowe Ostrze). Warstwa z `behind` jest większa na broniach, z których zza hełmu widać mało (`WeaponWork.BEHIND`).
- (v2) Włócznia z głową szerszą niż 0,85 studa to halabarda: efekt jak na toporze dwuręcznym.
- (v3) Ogień na ostrzu to języki wzdłuż klingi, nie kula: płomienie stoją (`lean`), miecz ma dwa miejsca ognia (połowa przy jelcu, połowa przy
  czubku), blask broni 70% (`glow.bare`), poświata 70%. Na halabardzie ogień rodzi się na krawędziach i na szpicu, płatek najwyżej 0,45
  głowicy (`CLING`).
- (v3) Łuk: po jednym skrzydle i jednym sierpie na ramieniu (42% i 45% długości), wychylone w bok z płaszczyzny łuku, bo opuszczony łuk
  celuje od kamery i w swojej płaszczyźnie jest niewidoczny; pół studa wokół dłoni wolne. Groty Ciernia wchodzą w drewno.
- (v3) Druga ręka przy efekcie z `marks` (Święta, Gladiator, Cierń: Grot, Arcymistrz): zamiast 35% cząstek 4 znaki na krawędzi
  (`WeaponWork.SPOTS`) i jasność z v1 (`OFFHAND.marked`). Inne efekty bez zmian.
- (v3) Smuga ciosu kostura i ukrytej broni leży 0,3 studa dalej i jest o 30% węższa (`PAST`, `NARROW`); efekt „shift” zostawia smugę koloru
  pośredniego. Poświata włóczni i halabardy kończy się 0,7 studa przed końcem drzewca (`BUTT`).
- (v3) Wiersz `work` kuszy idący wzdłuż całego łoża (tak ma 8 kusz z kuźni) nie liczy się od dłoni: efekt siada na łęczysku.
- (v4) Smuga ciosu 7 zwykłych efektów (Płonąca, Cierń: Drzewce, Cierń cały, Szron, Gwiazda Areny, Arcymistrz, Światło Gwiazd) to jedna zakrzywiona
  wstęga jak przy efektach z bryłami (`WeaponFx.RIBBON.plain`: 0,5 studa, przezroczystość 0,4, zwęża się do zera); kolor `swing` w stylu
  (Gwiazda Areny turkus), inaczej kolor kosmetyku. Serwer stawia tylko znak (`WeaponFxLook.RIBBON`), 6 belek robi klient raz przy założeniu;
  16 najbliższych (5 na słabym sprzęcie), osobny limit od efektów z bryłami. Zwykły `Trail` broni znika.
- (v4) Wstęga sztyletu, krótkiego miecza i różdżki urywa się, zanim czubek wejdzie nad hełm (`WeaponWork.HELMET`); tylko zwykłe efekty.
- (v4) Warstwa z `lead` (Szron, Arcymistrz, Światło Gwiazd, Gwiazda Areny, Cierń: Drzewce) na włóczni i halabardzie jest 1,5 raza większa i 0,35 studa bliżej
  czubka, na mieczu i szabli 1,3 raza większa, na górnej połowie ostrza, 0,3 studa od głowy (`WeaponWork.LEAD`); nigdy ponad 1,6 studa.
- (v4) Cierń: Drzewce świeci (Neon, jaśniejsza zieleń) zamiast szkła, które przyciemniało broń; na kuszy 4 osobne miejsca liści (`PROD`).
  Szron na ukrytej broni: 4 płatki w osobnych miejscach (`few`, `FEW`). Arcymistrz: bledsze wiry, 2 znaki na drugiej ręce (`spots`).
- (v4) Gladiator: wielkie sierpy 25% bliżej na toporze 2H, młocie, włóczni i halabardzie (`close`), małe 0,3 studa wyżej na różdżce i toporze 1H (`lift`).
  Grot Ciernia 0,3 studa niżej na toporze 2H i młocie (`sunk`). Skrzydła na kuszy obrócone o 30° (130 → 160).
- (v4) Księga i relikwia świecą tylko brzegiem i klamrami (kopia cieńsza od okładki, `OFFHAND.rim.thin.book`).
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

## docs/JAK-DODAC.md, wpis „Efekt broni” (v3)
- Zwykły efekt (bez brył w `Data/WeaponFx`): kolor smugi `swing`; warstwa, którą ma być widać zza hełmu, dostaje `lead = true`; `few`, `prod`, `spots` opisane
  w nagłówku `CosmeticStyles`. Test pilnuje 25 cząstek i 1,6 studa.
- Efekt, który na tarczy, kuli i księdze byłby samym zabarwieniem, dostaje w stylu `marks = { warstwa }` (`rate` = na jeden z 4 znaków).
- Zdjęcia kontrolne na prawdziwych modelach: `tools/postac/bron/render.py` z `BRON_MODELE` (pola `model`, `offmodel`, `share` w zadaniu).

## docs/PROGRESS.md (Niedokończone)
- Dopasowanie efektów broni (2026-12-25): nieobejrzane w Studio na prawdziwych modelach; rant tarczy, cząstki na rancie
  (emiter Disc / Surface) i na kuli, płynność znaków na drugiej ręce, wstęgi 7 zwykłych efektów (v4), jasność Neonu Drzewca z bloomem.
  Wstęga efektów z bryłami na sztylecie dalej przechodzi przy hełmie. Sztyletu i krótkiego miecza nie ma jeszcze wśród broni.
