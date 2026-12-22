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

## Pliki
`build.py`, `v1.glb`, `v2.glb`, `v1_1..3.png`, `v2_1..3.png`, `v1_karta.jpg`, `v2_karta.jpg`.
