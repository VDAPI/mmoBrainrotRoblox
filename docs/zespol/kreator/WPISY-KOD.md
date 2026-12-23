# Wpisy do plików wspólnych: głowa B w grze (gałąź `zespol/kreator/kod-v1`)

## docs/DECYZJE.md
- Głowa B (2026-12-23): część Head zostaje (hitbox, klatka, zaczepy) i jest niewidoczna, gdy `Assets.FaceLooks.face_b_heads`
  ma twarz z wyglądu, a `face_b_hair` choć jedną fryzurę; bez włosów zostaje cały stary wygląd (nikt nie jest łysy).
  Zapisane id bez zmian.
- Brak nowej fryzury = najbliższa nowa (`Data/HeadB.nearest`), potem dowolna nowa; brak brody = najbliższa albo żadna;
  brak detalu = stary detal z `face_kit`. Kreator oferuje wtedy tylko fryzury, które mają nowy model.
- Włosy pod nakryciem: `hair = "all" | "low" | "none"` w wpisie stroju (`Data/OutfitsB`), a dopóki go nie ma,
  `HeadB.OUTFIT_HAIR`, potem `hood`. Stara fryzura (bez podziału) przy „low” znika, tak jak przy `hood`.
- Ozdoba czubka głowy (`top`: opaska, pióro, diadem) nie jest rysowana pod nakryciem stroju B (tylko na nowej głowie).

## docs/SESJE.md
**Kreator, głowa B: kod** (2026-12-23). `Data/HeadB` (modele, role, przesunięcia twarzy, zastępstwa, włosy pod
nakryciem), `Logic/HeadPieces` (nazwy siatek, tryb włosów, wybór zastępczy), `Util/AvatarBuild` (`headModel`, `headFace`,
`headHair`, `placeHeadGroup`; `seatOnHead` wspólne z `face_kit`), `World/FameStatues` (skóra głowy = marmur ciała),
`tools/studio/sort_imports.luau` (`face_b_*`), test `tests/headb.spec`.

## docs/PROGRESS.md (Niedokończone)
- Głowa B: kod gotowy, brak modeli `face_b_heads`, `face_b_hair`, `face_b_beards` w miejscu; `HeadB.faces` to zera do
  wygenerowania; nie oglądane w Studio.

## docs/JAK-DODAC.md
- **Twarz / fryzura / broda na głowie B**: model w `tools/postac/glowa`, siatki `<id>-<rola>[_dol|_gora]` (id z
  `Data/ClassLooks`, role `HeadB.ROLES`), eksport do jednego z trzech plików `face_b_*`, Import 3D i `sort_imports`. Nowe
  id: wpis w `HeadB.nearest` (fryzura, broda) albo `HeadB.faces` (twarz); broda na ustach albo detal na oczach w
  `HeadB.FOLLOWS`. Nakrycie głowy stroju: `hair` w `Data/OutfitsB`.

## docs/MAPA-KODU.md
- Głowa B: `Data/HeadB`, `Logic/HeadPieces`, `Util/AvatarBuild` („Head B”), modele `ReplicatedStorage.Assets.FaceLooks`.

## Do wątku garderoby (`tools/postac/roblox_b.py`)
- Generator pisze typ `Outfit` w nagłówku `OutfitsB.luau`: trzeba dopisać tam linię
  `hair: ("all" | "low" | "none")?,` (za `hood`), inaczej następne generowanie ją skasuje i `Logic/HeadPieces` przestanie
  przechodzić sprawdzanie typów. Gdy stroje dostaną własne `hair`, `HeadB.OUTFIT_HAIR` można usunąć.
