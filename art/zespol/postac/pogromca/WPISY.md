# postac.pogromca: wpisy do plików wspólnych (dla dyrektora-tech przy integracji)

Wersja do integracji: v2 (`v2_pogromca.glb`, `v2_atlas.png`, `v2_normal.png`, `v2_mr.png`, `v2_maska.png`).
Źródło: `tools/postac/stroje/pogromca.py --variant v2` i `pogromca_kit.py` (geometria i malowanie importowane też z
`uczen_akademii*`, `wedrowiec.py`, `zelazny_lord_kit.py`, `zelazny_lord_paint.py`: ich zmiana zmienia ten strój).
Zastępuje skórkę `outfit_cleric_inquisitor` (Kapłan, 600 odłamków, id i cena bez zmian).

## Wybór wariantu
- v1a (równe szerokie rondo, pelerynka przez oba barki, odrzucona nad stalowy naramiennik) wybrany zamiast v1b (rondo
  podpięte z prawej, półpeleryna z jednego barku do kolana). v1b powtarza kapelusz Wędrowca i jednobarkową pelerynę
  Rekruta, a do tego zasłania od tyłu księgę, kołki i płaszcz.
- v2: płaskie rondo i wyższa główka (mniej kowbojska), neutralna czerń płaszcza odróżniona od filcu i skóry, głębokie
  fałdy pelerynki, okrągłe haftowane słońce, rękawice bez prześwitu skóry, zerowe przebicia ciała.

## Import (Roblox)
- 7 obiektów w GLB (bez głowy-szablonu), kości R15 + `Cape1`/`Cape2` pelerynki, wspólny atlas 1024 + normal 1024 + MR.
- Warstwowe: `L1_Spodnie` 544 tr., `L2_Plaszcz` 2568, `L3_Pancerz` 1554, `L4_Pas` 1508, `L5_Peleryna` 2264, `L6_Buty` 1748.
  Razem z kapeluszem 11416 (limit 12000).
- **`L7_Kapelusz` (1230) jest sztywną ozdobą głowy**: Accessory na `HatAttachment`, wagi tylko `Head`.
- **Włosy**: kapelusz chowa wszystko nad rondem. Pod rondem mieszczą się krótkie włosy na bokach i karku do ok. 0,06 studa
  od głowy; długie i odstające fryzury ukryć (stoją w kołnierzu). Ukryć inne ozdoby głowy; ozdoby twarzy mogą zostać.
- Kołnierz ma luz 0,11 studa od głowy i wagę `UpperTorso`: przy dużym obrocie głowy sprawdzić rogi w Studio.
- Warstwy luźne (`loose` w `tools/postac/roblox_b.py`): `L2_Plaszcz` (dwie poły idą każda ze swoją nogą, rozcięcie z tyłu
  i otwarcie z przodu) i `L5_Peleryna`.
- `L4_Pas`: księga, fiolki, kołki, pismo i łańcuch mają stałe wagi w miejscu zawieszenia (same się nie wyginają).
- Broń na plecach: buzdygan leży na pelerynce bez zmian. Kostur (5,2 studa) przecina rondo i dół pelerynki: odsunąć go
  w tył o ok. 0,4 studa albo opuścić przy tym stroju. Podgląd: `v2_wlosy_bron.png`.
- `v2_suwaki.png` to rozciągnięcie siatki w Blenderze, nie klatka Roblox: sprawdzić w Studio.

## Barwienia
- `v2_maska.png` (biały = kolor główny): pelerynka, kołnierz, czerwona podszewka i lamówka płaszcza. Reszta bez zmian.
  Przeliczenie: `atlas * (1 - m) + atlas * (nowy / #7A2428) * m`.

## Świecenie
- Brak (bez Neon i PointLight).

## Inne
- Nazwa w katalogu: pl „Pogromca”, en „Witch Hunter”.
- `docs/zespol/postac/KARTA.md`: `postac.pogromca` | modelarz-postaci | `tools/postac/stroje/pogromca.py`;
  `zespol/postac/pogromca-v1` | v2 | – | do krytyka.

## v3 (szlif przy integracji R11, 2026-12-23; wariant domyślny, v2 odtwarza `--variant v2`)
- Czerwień #732325 (o 18% ciemniejsza), podszewka kołnierza matowa; filc #262327 bez jasnych plam i z ciemnym rantem; prawy naramiennik
  mniejszy o 10%; łańcuch z modelowanych ogniw z przodu, od klamry pod pismem do biodra. 0 przebić ciała, 11 684 trójkąty.
- Kostur na plecach: gra nosi broń tylko w dłoni, więc w podglądzie stoi po prostu za rondem (y 1,44); kapelusz bez zmian.
- Włosy: `hair = "low"` (tylko pod rondem na nowej głowie; stara fryzura bez podziału znika). Maska: `v3_maska.png`.
