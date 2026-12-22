# Wartownia straży miejskiej (miasto.wartownia, R12): wpisy dla integracji

Jedno źródło dla obu wersji: `python3 art/zespol/miasto/wartownia/build.py --version 1|2 [--render 1,2,3] [--samples 24]`,
montaż `--version N --karta`. Rendery Cycles 24 próbki + OIDN, 1280×800: `vN_1` 3/4 z przodu z oczu gracza, `vN_2`
bok/tył, `vN_3` detal przodu (rekwizyty). Karta `vN_karta.jpg` 1280×1080. Budynki obok, mur, góry i postacie na
renderach są tylko w scenie renderu (nie w GLB).

## Wspólne
- Działka 20×16 (x −10..10, y −8..8 w Blenderze), front = Blender −Y (ulica). **W GLB (Y w górę):** front = −Z,
  pivot (0, 0, 0) = środek działki na wysokości progu; podmurówka schodzi do −0.5 (w grunt). Importer Roblox ustawia pivot
  w środku obwiedni: przesuń model tak, żeby y = 0 było na poziomie ulicy (różnica niżej).
- Jedna siatka = jeden materiał, nazwy `wrt_<materiał>__<MateriałRoblox>` (30 siatek). Bez tekstur, **0 świateł**.
  Neon: `okna` #FFB35C (szyby, latarnie), `ogien` / `zar_ciemny` (kosz ognia). Szkło `szyba_ciemna` #1E2433 (okna ciemne).
- Nie do wchodzenia: drzwi zamknięte (deski pionowe, dwie poziome okucia, kółko). NPC sierżant Dobrosław: przed drzwiami.
- Kontrola briefu: brak krzyży (okna z dwoma pionowymi szczeblinami, kraty tylko pionowe, zastrzały muru pruskiego
  tylko w narożnych polach, szczyty z dwoma słupkami bez belki w środku, dzwon i iglice bez krzyża, skrzynie z pionowymi
  listwami, halabardy z ostrzem tylko z jednej strony); brak szubienic (latarnie stoją na słupie albo na wsporniku z
  dwoma ramionami, tablica na dwóch słupach z daszkiem, dzwon na belce opartej na dwóch stronach wieży / wnęki).
- Światła do dodania w grze (opcjonalnie, PointLight 255,186,110 wg STYL.md): latarnia na słupie, kosz ognia, latarnia
  w dzwonnicy (pozycje niżej, osie Blendera x, y, z → Roblox x, z, −y względem pivota).

## v1 „Dom z dzwonnicą” (`v1.glb`)
- **5 466 trójkątów** (limit 6 000), 30 siatek. Obwiednia x −10.2..10.1, y −8.0..8.1, z −0.5..41.1 (z pennantem);
  środek obwiedni w osi pionowej 20.3 → w Roblox przesuń o −20.3 w Y, żeby próg był na 0.
- Dom 11.6×8.2: kamienny parter (z 0..9.4) z dwoma okratowanymi oknami (jedno świeci), piętro w murze pruskim
  wysunięte o 0.8 z przodu i z lewej (belki stropowe i zastrzały pod występem), trzy okna z okiennicami, stromy łupkowy
  dach z wygiętą kalenicą (24) i kominem. Po prawej kamienna wieża 6.2×6.2 (drzwi do ulicy, herb z kluczem, strzelnice),
  na 23 otwarta drewniana dzwonnica z dzwonem, latarnią i spiczastym hełmem (37.6) z proporcem.
- Przed domem: tablica z listami gończymi (−7.7, −6.4), stojak z 3 halabardami (−4.5, −3.5), dwie okrągłe tarcze
  na ścianie, ławka z hełmem i kubkiem pod oknem, latarnia na słupie (1.9, −4.7, światło z ≈ 6.9), kosz ognia
  (8.4, −6.4, z ≈ 4.4); za wieżą stos drewna, beczki, skrzynia. Latarnia w dzwonnicy (4.0, −2.5, 25.7).

## v2 „Wieża straży z krużgankiem” (`v2.glb`)
- **5 094 trójkątów** (limit 6 000), 30 siatek. Obwiednia x −10.0..10.1, y −7.8..8.1, z −0.5..39.1; środek obwiedni
  w pionie 19.3 → w Roblox przesuń o −19.3 w Y.
- Przysadzista kamienna wieża 8.6×8.6 (z 0..19) na kamiennych wspornikach niesie drewnianą galerię strażniczą
  (hurdycję, wysięg 1.0, z 19..25) z otwartym frontowym przęsłem, w którym wisi dzwon alarmowy (z latarnią); łupkowy
  namiotowy dach do 36 z proporcem. Drzwi z okuciami, herb z kluczem, dwie tarcze, latarnia na wsporniku przy drzwiach.
- Obok niższa kamienna izba straży 9.1×7.4 szczytem do ulicy (szczyt w murze pruskim z oknem, brązowy dach, komin)
  i drewniany ganek (3 słupy z zastrzałami, daszek pulpitowy): pod nim ławka z hełmem, tablica z listami gończymi na
  ścianie, stojak z 3 halabardami. Kosz ognia (−6.4, −6.4), latarnia na słupie (9.5, −6.9). Latarnia w dzwonnicy
  (−5.7, −2.7, 21.0).

## v3 „Wieża straży, poprawki” (`v3.glb`, poprawki krytyka R12 do v2)
- **5 144 trójkąty** (limit 6 000), 30 siatek, 0 świateł. Obwiednia x −10.0..10.3, y −7.9..8.1, z −0.5..39.1;
  środek obwiedni w pionie 19.3 → w Roblox przesuń o −19.3 w Y (jak v2).
- Stojak z 3 halabardami (7.2 studa, ostrza w górę, topór tylko z jednej strony) pod daszkiem ganku tuż przy lewym
  słupie (x 1.3..3.2, y −5.4); ganek podniesiony o 0.9, bez zastrzału w lewym przęśle, więc halabardy stoją sylwetką na
  tle świecącego okna izby (render 1).
- Okno wieży nad herbem: same 3 pionowe kraty (zacieki przestały wchodzić w okno, nic jak „+”). Latarnia przy drzwiach
  wieży stoi na kamiennej półce (dwa wysunięte kamienie) zamiast na wsporniku.
- Kamień: mocniejsza mieszanka 3 odcieni (ok. 20 % ciemny, 16 % ciemniejszy, 12 % jasny), ciemniejszy cokół #4A4540
  wysunięty o 0.18 do ok. 3 studów, zacieki pod gankiem na froncie izby i niżej na wieży.
- Izba straży wysunięta o 1.6 w stronę ulicy (front y −2.6) i wyższa o 1.5 (mury do 9.5, szczyt i komin w górę).
  Nad tablicą z listami gończymi latarnia na wsporniku z dwoma ramionami (Neon). Latarnia na słupie (9.7, −7.3).
- Światła do dodania w grze (opcjonalnie): latarnia na słupie (9.7, −7.3, 7.6), kosz ognia (−6.4, −6.4, 4.0),
  latarnia w dzwonnicy (−5.7, −2.7, 21.0), latarnia nad tablicą (4.75, −3.5, 7.5); osie Blendera.

## Pliki
`build.py`, `v1.glb`, `v2.glb`, `v3.glb`, `v1_1..3.png`, `v2_1..3.png`, `v3_1..3.png`, `v1_karta.jpg`, `v2_karta.jpg`,
`v3_karta.jpg`.
