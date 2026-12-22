# miasto.brama-kupiecka (R12): wpisy dla integracji (dyrektor-tech, teren-kompozytor)

Brama wschodnia (Kupiecka) zamiast `city_gate_02` w slocie `wall:gate` (`Data/Kit.luau`). Jedno źródło:
`build.py --version 1|2|3 [--render 1,2,3] [--samples 24] [--no-glb]` (Blender 5.3 bpy, Cycles; Eevee nie startuje bez
EGL), montaż `karta.py 1|2|3`.

## Wspólne
- Osie: Blender (x, y, z) → GLB (x, z, −y). Mur wzdłuż X, **oś muru y = 0** (lica y = ±3), **front (Łąki, na
  zewnątrz) = Blender −Y = GLB +Z**, miasto = +Y. 1 jednostka = 1 stud. Pivot: x = środek przejazdu, y = oś muru,
  z = 0 = podłoga przejazdu (próg). Uwaga: mur-brama v1 miał zewnątrz po +Y, ten model ma po −Y (jak w briefie R12):
  przy wstawianiu obrót o 180° względem `city_gate_02`, jeśli gra trzyma tamto ustawienie.
- Przejazd: **14 szer. × ≥ 14 wys.**, w środku nic (otwarte skrzydła płasko przy ścianach, prześwit 12,5;
  brona podniesiona, spód 12,3–12,4). Podłoga przejazdu: płyty Cobblestone na z 0,03–0,07.
- Chodnik muru gry (16,5) trafia w boczne ściany: v1 ma drzwi na chodnik w obu basztach (z 16,5), v2 skrzydła mają
  górę na 17 (płyty) z blankami od zewnątrz.
- Siatki `brk_<materiał>__<MateriałRoblox>` (jedna MeshPart na materiał). Kamień jak mur-brama v1 (#8E8C88, cokół
  #5E5C59, dwa ciemniejsze odcienie #7C7A76 / #6F6D69, jasny #A09D97, fuga #45433F), dach #343B47 / listwy #252A33,
  tynk #CFC7B6 Plaster, belki #3B2A1F, herb #1E2A44 + złoto #C9A050, Neon #FFB35C (okna, latarnie). **0 PointLight**,
  bez tekstur. Światło gry (LightBudget) proponuję przy latarniach z tabeli niżej.
- Bez krzyży: herb z kluczem (pierścień + trzon + zęby w jedną stronę), brona bez pręta na osi, szczeliny strzelnicze
  same pionowe, okna z dwoma pionowymi szczeblinami, mur pruski bez X i bez „+” na środku (zastrzały tylko w skrajnych
  polach, rygle w sąsiednich polach na różnych wysokościach), latarnie stoją na kamiennych wspornikach albo słupach
  (bez wysięgników), sztandary płasko na ścianie na pręcie z dwoma uchwytami. Bez wagi na stole celnika.

## v1 „Dwie baszty”
| plik | trójkąty | siatki | wymiary x × y × z (studs) |
|---|---|---|---|
| `v1.glb` | 10 342 / 12 000 | 25 | 40,1 × 22,6 × 54,3 (x −20,0…20,1; y −13,6…9,0; z 0…54,3) |

- Dwie baszty 10,3 × 16,3 (x 8,5…18,8, y −12,3…4) na skarpowym cokole (2 uskoki, ciemny kamień, mech), machikuły
  + blanki na 28,6–31,8, wysokie dachy namiotowe z łupka do 50 z iglicami i proporcem; sztandary 4,2 × 11 z rombem.
- Brama cofnięta (lico y −8): łuk ostry 14 × 15,8, kliński z kluczem, herb (tarcza z kluczem) w kamiennej płycinie,
  ganek z machikułami i blankami (22,6–27,6). Od miasta: kamień do 17,6, wysunięta drewniana wartownia z muru
  pruskiego (17,6–25,2, okna 2 świecące + 1 z okiennicami, skrzynki z kwiatami), dach dwuspadowy do 34,6, komin.
- Latarnie (Neon) na wspornikach: (±8,5; −11; 7,4) w niszy frontu i (±10,6; 4; 7,4) od miasta.
- Wystaje poza obrys 40 × (±10 od lica): cokół i mech do y −13,6 (0,6 za limitem), x ±20,1.

## v2 „Wieża bramna”
| plik | trójkąty | siatki | wymiary x × y × z (studs) |
|---|---|---|---|
| `v2.glb` | 9 909 / 12 000 | 26 | 40,2 × 23,1 × 62,3 (x −20,1…20,1; y −13,1…10,0; z 0…62,3) |

- Jedna wieża 20 × 16 (y −9…7) nad łukiem półkolistym 14 × 14, gzyms na 23, wysunięte o 0,9 na zastrzałach piętro
  celne z muru pruskiego (23,8–31,4, okna na 4 stronach), dach czterospadowy z łupka do 50 z 3 lukarnami, świecąca
  latarnia na kalenicy + iglica z proporcem (do 62). Herb z kluczem nad łukiem, sztandar od miasta.
- Skrzydła x 10…16,5 (y −7…5) do 17 z blankami od frontu, okrągłe (8-boczne) baszty narożne Ø5 ze stożkami do 31,5
  (świecąca szczelina). Przed bramą 2 kamienne słupy z latarniami (±8,6; −12,2; 5,2), od miasta: budka celnika
  (daszek pulpitowy, lada, skrzynka na monety, latarenka, świecące okno), po drugiej stronie drzwi, beczki, skrzynie.
- Latarnie (Neon): słupy (±8,6; −12,2; 5,2), wsporniki od miasta (±1,25; 7; 7,0), budka (11,2; 8,3; 3,7),
  latarnia kalenicy (0; −1; 51).

## v3 „Wieża bramna, stary kamień” (v2 po uwagach krytyka R12)
| plik | trójkąty | siatki | wymiary x × y × z (studs) |
|---|---|---|---|
| `v3.glb` | 10 607 / 12 000 | 30 | 40,2 × 23,1 × 62,9 (x −20,1…20,1; y −13,1…10,0; z 0…62,9) |

- Bryła, osie, pivot, przejazd 14 × 14 i latarnie jak v2 (latarnia kalenicy bez zmian).
- Kamień cieplejszy i brudniejszy: baza #8B867D, jasny #9C978D, ~24 % bloków w dwóch nowych odcieniach
  (#7D7366 brudny brąz, #6C7262 zielonkawy) obok dwóch ciemniejszych; cokół wieży, skrzydeł i baszt do z ≈ 3 ciemniejszy
  o ~25–35 % (#625E56 / #5E5C59 / #575148). Zacieki #3E3A34: 12 pod piętrem celnym od frontu, 6 od miasta, 4 pod
  herbem, po jednym pod pierścieniem co drugiej ściany baszt, 4 pod koroną skrzydeł.
- Strzelnice bez Neonu (ciemna szczelina), obramienia o dwa tony ciemniejsze (węgary #8B867D, nadproże/parapet
  #7C7A76). Neon zostaje tylko w oknach, lukarnach, latarniach.
- Sztandary od frontu przeniesione ze skrzydeł na lico wieży po obu stronach herbu (x ±4,9, pręt 0,95 przed licem,
  góra z 20, 3,2 × 5,8); skrzydła od frontu bez sztandarów. Sztandar od miasta bez zmian.
- Zamiast drewnianych zastrzałów pod piętrem celnym kamienne machikuły: schodkowe wsporniki co ~2,2 na 4 stronach
  (z 21,6–23,2), między nimi ciemne otwory zrzutowe (podsufitka #2A2927).
- Iglice baszt i kalenicy: złota kula na szczycie pręta + krótki grot nad nią (bez kuli w połowie pręta, która
  z daleka czytała się jak poprzeczka). Proporzec na iglicy kalenicy zostaje.
- Nowe siatki: `brk_kamien_brudny__Slate`, `brk_kamien_zielony__Slate`, `brk_kamien_cokol3__Slate`,
  `brk_kamien_cokol_br__Slate`, `brk_zaciek__Slate`.

## Kit (propozycja)
`["wall:gate"] = { fit = "width", size = 40, city = { { model = "city_gate_03", ... } } }` (v3 albo v1 po ocenie);
krata i pochodnie gry przy bramie do usunięcia (model ma swoje), `sink` 0 (dół = 0).
