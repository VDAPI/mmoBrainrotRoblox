# Zapełniacze miasta (miasto.zapelniacze) v1 i v2: wpisy dla integracji

Odpowiedź na „za dużo pustych miejsc” (właściciel 12-17): po 8 małych scenek w każdej wersji, do wstawiania przez
generator w trawniki między domami, puste rogi placów i brzegi rzeki. Źródło: jeden skrypt
`python3 art/zespol/miasto/zapelniacze/build.py --variant 1|2 [--render 1,2,3,cells] [--only a,b]`, montaż
`python3 art/zespol/miasto/zapelniacze/karta.py 1|2` (siatka 4 × 2 z nazwami, 1920 × 1080).

## Układ GLB (`v1.glb`, `v2.glb`)
- Każda scenka to węzeł-rodzic `city_fill_<nazwa>` (pusty) z siatkami-dziećmi `<nazwa>_<materiał>__<MateriałRoblox>`
  (jedna siatka = jeden materiał, kolor w materiale, bez tekstur, 0 obrazów w GLB).
- W pliku rodzice stoją w siatce 4 × 2 co 18 studów (Roblox X = −27, −9, 9, 27; Z = +9 rząd 1, −9 rząd 2), żeby nic
  się nie nakładało. **Generator bierze każdego rodzica osobno i stawia jego pivot w wybranym miejscu**: pivot = środek
  podstawy na poziomie gruntu (0, 0, 0 lokalnie), front na −Z w Roblox (−Y w Blenderze), czyli w stronę drogi/gracza.
- Importer Roblox ustawia pivot modelu w środku obwiedni: przed użyciem ustaw `Model.WorldPivot` na pozycję rodzica
  (dolna ściana obwiedni = grunt, poza kilkoma elementami wbitymi lekko w ziemię do −0.4).
- Każda scenka ma własną łatę podłoża (trawa / ziemia / bruk, n-kąt na wysokości 0.02–0.05), która przykrywa szew
  z terenem; na nierównym zboczu generator powinien dawać spadek ≤ ok. 0.6 studa na 12 studów albo zrównać teren pod
  podstawą (łata leży płasko).
- Obrót wolny (0/90/180/270 albo losowy): żadna scenka nie wymaga konkretnego kierunku, ale front (−Z) ładniej patrzy
  na drogę.

## Budżet (zmierzone; limit 1500 trójkątów, podstawa ≤ 12 × 12)
| v | scenka (`city_fill_…`) | trójkąty | siatki | obwiednia X × Z (w poziomie) | wys. |
|---|---|---|---|---|---|
| 1 | ogrodek: ogródek warzywny, płotek, strach na wróble | 1468 | 19 | −5.8..5.9 × −5.8..5.1 | 6.2 |
| 1 | studnia: studnia na korbę, daszek, wiadro, koryto | 666 | 13 | −5.2..5.3 × −5.0..5.4 | 7.2 |
| 1 | pranie: dwa słupy, dwa sznury z praniem, kosz, stołek | 913 | 12 | −5.7..5.8 × −3.4..3.5 | 6.8 |
| 1 | drewno: stos pod daszkiem, pniak z siekierą, szczapy | 1115 | 9 | −5.7..5.6 × −4.4..4.6 | 5.0 |
| 1 | woz: dwukółka z sianem na dyszlach, widły | 1007 | 10 | −5.6..5.2 × −4.2..4.3 | 5.3 |
| 1 | kram: zamknięty kram, okiennice z kłódką, markiza, beczki, skrzynie | 1256 | 14 | −5.7..5.8 × −5.8..5.6 | 6.3 |
| 1 | latarnia: kamienny słup z latarnią-niszą, kwiaty, ławka | 851 | 16 | −5.1..5.2 × −4.9..4.7 | 10.9 |
| 1 | lipa: mała lipa, kamienny krąg, ławka z koszem jabłek | 725 | 14 | −5.4..5.8 × −4.9..5.4 | 8.9 |
| 2 | pasieka: 3 słomiane ule pod daszkiem, ul skrzynkowy, lawenda | 1370 | 18 | −5.6..5.7 × −5.3..4.5 | 4.5 |
| 2 | golebnik: gołębnik na słupie z podporami, gołębie | 899 | 15 | −4.7..4.9 × −4.5..4.5 | 12.0 |
| 2 | deszczowka: wiata z rynną, 2 beczki z wodą, balia, narzędzia | 971 | 9 | −5.7..5.8 × −4.2..4.4 | 5.6 |
| 2 | koziol: kozioł z kłodą i piłą kabłąkową, trociny, krążki | 485 | 11 | −5.2..5.1 × −4.5..4.5 | 4.9 |
| 2 | kwiaty: wózek-stragan z wiadrami kwiatów, parasol, stołek | 1427 | 16 | −5.0..5.2 × −4.6..4.7 | 5.9 |
| 2 | warsztat: płótno na 4 tyczkach, stół ciesielski, szlifierka, beczka w budowie | 805 | 11 | −5.6..5.7 × −4.5..4.8 | 5.6 |
| 2 | ognisko: krąg kamieni, ogień (Neon), trójnóg z kociołkiem, kłody do siedzenia | 760 | 13 | −5.3..5.6 × −4.9..5.1 | 4.0 |
| 2 | kurnik: kurnik na palach z trapem, plecionka, 3 kury | 1159 | 17 | −5.8..5.9 × −5.5..5.2 | 5.7 |

Liczba siatek na scenkę 9–19 (jedna na materiał); przy ~100 kopiach warto łączyć w grze przez `PackageLink`/klon jednego
wzorca, nie budować od nowa.

## Światła (PointLight dodaje gra, GLB ich nie niesie)
- v1 `latarnia`: PointLight w (0, 7.15, 0) lokalnie (Roblox, Y w górę), kolor 255,186,110, Range 18, Brightness 2.2,
  Shadows wył. Neon `latarnia_ogien__Neon` = rdzeń w niszy.
- v2 `ognisko`: PointLight w (0, 1.6, 0), kolor 255,186,110, Range 20, Brightness 2.4; w grze lekkie migotanie
  (Brightness 2.0–2.6) i ewentualnie `Fire`/cząsteczki dymu, jeśli budżet pozwala.
- Pozostałe scenki: 0 PointLight. Kram v1 ma małą latarenkę tylko z Neonem (`kram_okna__Neon`), bez światła.

## Kolizje (propozycja)
- `CanCollide = false` dla: pranie (tkaniny, sznury), łat podłoża, trawy, kwiatów, liści lipy, siana luzem, trocin,
  wiórów; `CanQuery = false` dla trawy i łat.
- Kolizja (prosty `CollisionFidelity = Box`/`Hull`) dla brył: studnia, stos drewna, wóz, kram, słup latarni, pień lipy
  i ławka, ule, słup gołębnika, beczki, kozioł, wózek kwiatów, stół, kurnik.

## Treść
- Bez symboli religijnych: kapliczka jest kamienną latarnią z kulą na czubku; strach na wróble ma opuszczone ręce
  w płaszczu (nie układa się w krzyż); kozioł ma nogi w A, nie w X. Bez krwi.
- Kolory z palety stylu C (`docs/wyglad/STYL.md`), nasycone tylko kwiaty, ogień, latarnia i jabłka.

## Pliki
`build.py`, `karta.py`, `v1.glb`, `v2.glb`, `v1_1..3.png`, `v2_1..3.png` (1: 3/4 z ulicy, 2: z drugiej strony,
3: z góry), `v1_karta.jpg`, `v2_karta.jpg`. Pojedyncze kadry scenek (`cells/`) nie są commitowane (`.gitignore`),
odtwarza je `--render cells`.

## v3: jeden zestaw 8 najlepszych scenek (v1 + v2) z poprawkami krytyka
`python3 art/zespol/miasto/zapelniacze/build.py --variant 3 [--render 1,2,3,cells]`, montaż `karta.py 3`.
**Do gry bierzemy `v3.glb`** (v1/v2 zostają jako źródło; ich geometria się nie zmieniła, poprawki działają tylko przy
`--variant 3`). Układ GLB, pivoty, kolizje i zasady jak wyżej; v3 nie ma żadnego PointLight (bez latarni i ogniska).

| scenka (`city_fill_…`) | skąd | trójkąty | siatki | obwiednia X × Z | wys. |
|---|---|---|---|---|---|
| studnia | v1 | 753 | 16 | −5.6..5.1 × −5.0..3.8 | 7.2 |
| pranie | v1 | 1018 | 15 | −5.7..5.8 × −3.4..3.5 | 6.8 |
| drewno | v1 | 1208 | 11 | −5.7..5.9 × −5.1..4.4 | 5.0 |
| ogrodek | v1 | 1494 | 21 | −5.6..5.7 × −5.9..5.3 | 6.2 |
| woz | v1, poprawiony | 1210 | 12 | −5.6..5.0 × −4.5..4.5 | 5.3 |
| golebnik | v2 | 796 | 18 | −5.3..4.8 × −4.1..4.6 | 12.7 |
| warsztat (Warsztat pod płótnem) | v2 | 1028 | 13 | −5.9..5.5 × −5.3..4.8 | 5.6 |
| kurnik | v2 | 1381 | 19 | −5.9..5.3 × −5.2..5.1 | 5.7 |

Razem 8888 trójkątów, 125 siatek, 0 obrazów w GLB.

Zmiany względem v1/v2:
- Łaty podłoża: 14+ wierzchołków, promień każdego ±15–20 % (gładki szum + losowo), obrys skalowany do 12 × 12 (bez
  przycinania na prostą); ciemniejszy pierścień 0.4 studa na brzegu (`*_trawa_ciemna__Grass`, `*_ziemia_ciemna__Ground`,
  `*_bruk_ciemny__Cobblestone`, 4 mm niżej niż środek łaty); szare łaty bruku 30 % mniejsze (studnia, gołębnik).
- Brud: `<scenka>_brud__Wood` (#2E251D, 1 siatka na scenkę) na dolnych 0.3 studa każdego drewnianego słupka, nogi, deski,
  beczki, koryta i pniaka stojącego na ziemi, plus pas wzdłuż stóp sztachet.
- Wóz: siano `siano_jasne` #C8AB60 (było #A08C55), jedna niska kopa + mniejsza czapa zamiast 4 kulistych brył, 14 źdźbeł
  `slomka_jasna` #D4BA72 na bokach, końcach i czubku; kupki siana na ziemi płaskie, z 3 źdźbłami każda.
- Kurnik: otwór między listwami (x = 0.375), nadproże 0.7 schowane za listwami, trap pod otworem; okienko też między
  listwami; kury ×1.4.
- Gołębnik: zostały 2 gołębie ×1.5 na kalenicy (profilem do ulicy); usunięte z ziemi i ten z półki.
- Krzyże: strach na wróble ma ręce opuszczone wzdłuż płaszcza (łokieć 3.15, dłoń 2.25); korba studni ma krótki czop
  (0.5) i ramię opadające do przodu, więc na słupie nie zostaje „+”; płoty to sztachety, plecionka i drabina wozu bez
  przedłużeń za słupki. Ogródek: narożne słupki nie są dublowane, rzadsze sztachety (krok 1.32), żeby zmieścić brud w
  1500 tr.

Pliki v3: `v3.glb`, `v3_1..3.png`, `v3_karta.jpg` (siatka 4 × 2 z nazwami).
