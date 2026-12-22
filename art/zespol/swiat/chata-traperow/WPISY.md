# Wpisy do plików wspólnych: swiat.chata-traperow v01

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Co to jest
Chata nad Zamarzniętym Jeziorem / Obóz Traperów (PLAN.md §9 Lodowe Szczyty „chata nad zamarzniętym jeziorem”,
posterunki „Obóz Traperów, Schronisko”): bezpieczna, ciepło oświetlona osada traperów na brzegu zamarzniętego jeziora.
Obrys **ok. 130 × 108 studów z lodem i sosnami** (x −67.1…63.0, y −62.6…45.9, z −1.6…26.5; bez skrajnych sosen
ok. 120 × 100), **26 457 trójkątów** (limit ~28k).

Ląd (−Y Blendera): duża chata z bali 28 × 15 (stromy dach z grubą warstwą śniegu i soplami, kamienny komin z prawej,
druga rura pieca, ganek przez całą szerokość z ławkami, futrami na ramach, porożem nad drzwiami, szyldem z odciskiem
łapy, 2 latarniami) + niższe skrzydło od zachodu (narty oparte o ścianę); 2 mniejsze chaty z bali (rury pieców,
rakiety śnieżne, stos drewna); spiżarnia na 4 palach z blaszanymi opaskami i drabiną; suszarnia futer (futra przewieszone
przez żerdź, 3 obręcze z wiklinowymi naciągami, rama z futrem, deski do naciągania, tobół na pniu); 3 budy dla psów
(słoma, miski, linka do uwiązania – bez zwierząt) i sanie z ładunkiem futer; 3 stosy drewna (przy ganku, przy chacie A,
przy kuchni) i pieniek z siekierką; wieża obserwacyjna na brzegu (pomost na +12, daszek, drabina, latarnia, proporzec);
ognisko z trójnogiem i kociołkiem, 4 ławy z bali na pniakach (na jednej skóra); przystanek wozu (słup ze znakiem koła,
latarnia, żerdź do uwiązania koni, ławka z daszkiem); tablica ogłoszeń z daszkiem; 5 latarń na słupach; stojak
ze sztokfiszem; schodki z bali na lód z poręczą z liny; wędki, piła-kozioł, świder przy schodkach; 16 ośnieżonych sosen,
kamienie na brzegu, zaspy pod ścianami.

Lód (+Y): 4 przeręble (ciemna woda, połamany brzeg lodu, stołek, wędka na widełkach z żyłką, czerwona chorągiewka
„tip-up”, wiadro z rybą, latarenka na tyczce); przy 2 – wiatrochron ze skór na tyczkach, przy 1 – stożkowy namiot
ze skór z żarem w środku (otwarty w stronę przerębla); łódź wmarznięta w lód, pełna śniegu, z wiosłem; pęknięcia
lodu z odgałęzieniami; 4 skupiska krze/kier spiętrzonych lodem; zaspy; tyczki z czerwonymi szmatkami od schodków do
przerębli.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 8 siatek + znacznik `world_trapper_lodge_01__ref` (sześcian 1 studa
  na lądzie u szczytu schodków na lód, Blender (−6, −8, 2.5); do `tools/studio/sort_imports.luau` → `Assets.Kit.world`).
  Proponowana nazwa: `world_trapper_lodge_01.glb`.
- **Wspólny początek** (0, 0, 0) = linia brzegu przy x 0 na **poziomie lodu**. Ląd = −Y Blendera (+Z gry),
  jezioro = +Y Blendera (−Z gry). Blender (x, y, z) → gra (x, z, −y).
- Poziomy: **lód z = 0**, **ląd z = 2** (skarpa brzegu między y ≈ −5 a −1; schodki z bali x −8.6…−3.4,
  y −4.8…−1.2). Tafla lodu, skarpa, droga i teren NIE są w modelu (tylko do renderów) – lód robi
  `Logic/FrostpeakGen` (frozenLakes); przeręble w modelu to ciemne krążki wody na z 0…0.06.
- Siatki (trójkąty): `traperzy_oboz` 8 141 (ognisko, suszarnia, budy, sanie, drewno, wóz, tablica, latarnie, wieża,
  sosny, schodki), `traperzy_chata` 7 604 (chata + skrzydło + ganek), `traperzy_domki` 5 776 (2 chaty, spiżarnia),
  `traperzy_lod` 4 448 (przeręble, namiot, wiatrochrony, łódź, pęknięcia, kry, zaspy); `*_swiatlo` (okna, latarnie,
  płomienie, żar) razem 488.
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`; paleta Lodowej Strażnicy + drewno traperów). Nowe do
  `KitColors` (jeśli brak): `log` #6A4A30, `log2` #5A3D27, `log3` #7A5636, `czolo` #B58E5E (jasne czoła bali),
  `rysa` #2C4E63 (pęknięcia lodu), `woda` #10252F (przerębel), `futro2` #8A6E50, `futro3` #D9D2C4, `futro4` #4A3A2E,
  `skora` #B89A70, `kosc` #D8CDB4 (poroże), `snieg2` #CBD5E2 (udeptany śnieg), `okiennice` #2F4F5A,
  `sosna` #22402D, `sosna2` #294A35. Neon: `ogien` #FFB35C, `okno` #F4B862, `plomien` #FF7A1F, `zar` #FF6A1A.
- Czoła bali (`czolo`) to pojedyncze sześciokąty (jednostronne, normalna na zewnątrz) – oszczędność ~3k trójkątów.

## Światła (PointLight #FFA857, ognisko/żar #FF8A3D), Blender (x, y, z), moc W w renderze / zasięg
- Ognisko (−3.0, −8.0, 4.6) zasięg 30, najsilniejsze. Żar w namiocie na lodzie (2.0, 19.9, 1.4) zasięg 12.
- Okna chaty (zasięg 14): front (−21.5/−25.8/−8.5/−3.5, −17.5, 6.0), tył (−8.0/−20.0, −36.5, 6.0), bok (2.0, −31.6, 6.0);
  skrzydło (−32.1, −18.5, 5.4), (−41.1, −26.5, 5.4), (−33.6, −34.5, 5.4). Drzwi chaty (−12.7, −17.9, 6.7);
  latarnie ganku (−23.8, −14.9, 6.5), (−5.2, −14.9, 6.5) zasięg 18.
- Chata A: drzwi (23.0, −24.2, 6.7), okna (25.8, −22.3, 5.6), (18.3, −33.7, 5.6), (27.2, −37.2, 5.6).
  Chata B: drzwi (38.8, −6.9, 6.7), okna (36.7, −13.9, 5.5), (45.8, −4.7, 5.5), (42.2, −20.3, 10.2).
- Latarnie na słupach (zasięg 18): (26.0, −14.2, 7.3), (2.8, −21.0, 7.3), (−20.0, −7.2, 7.3), (16.2, −40.0, 7.3),
  (31.0, −4.2, 7.3); przystanek wozu (39.6, −41.6, 8.0); tablica (10.0, −32.2, 6.8) zasięg 12; wieża (−50.1, −6.1, 16.4)
  zasięg 22; latarenki przerębli (−19.6, 13.7, 2.0), (3.6, 22.1, 2.0), (22.5, 10.7, 2.0), (37.7, 26.7, 2.0) zasięg 12.
  Pełna lista: `stats.txt` (wiersze LIGHT).
- **Dym** (ParticleEmitter, szary, wolny, znoszony na −X): komin chaty (1.8, −27.0, 22.1), rura chaty (−23.0, −24.4, 18.8),
  skrzydło (−35.6, −29.0, 14.9), chata A (29.9, −30.1, 15.1), chata B (44.9, −15.8, 15.0). W modelu nie ma dymu.
- Ognisko: drugi ParticleEmitter z iskrami / Fire nad (−3.0, −8.0, 3.0).

## NPC i miejsca (dla programisty / `Data`)
- **Łowienie** (`GatherNodes` `fishing_frostpeak`, „Ice hole”, woda `ice` w `Data/Fish` frostpeak): gracz siedzi/stoi
  przy stołku, spławik w środku przerębla. Stołek → przerębel: A (−21.2, 13.5) → (−22.0, 16.0); B (2.0, 22.4) →
  (2.0, 25.0) przy namiocie; C (21.1, 11.6) → (22.0, 14.0); D (36.5, 27.9) → (38.0, 30.0). Woda przerębla r ≈ 1.3.
  Jeśli łowienie wymaga prawdziwej wody (Terrain Water), wyciąć w lodzie otwór r 1.3 pod każdym krążkiem.
- **Torvi (icefisher_torvi)**: przy schodkach na lód (−8.5, −7.0, z 2) twarzą do jeziora (+Y Blendera) albo przy
  przeręblu B; skrzynka pocztowa (`Mailboxes` dx 6 dz 4) wypada na ławach przy ognisku.
- **Sigrun (trapper)**: przy suszarni futer (−41.0, −13.3, z 2), twarzą do ogniska (obrót 0.35 rad); 4+ st. od ram.
- Ławy przy ognisku (siedziska, `stats.txt` SPOT bench0–3): (0.1, −4.1), (−7.3, −5.4), (−5.5, −12.4), (0.9, −11.2).
- **Wóz / odrodzenie**: znak wozu (40.0, −42.0); wóz z zestawu `posterunek_woz` w zatoczce ok. (30, −46) wzdłuż drogi
  (droga przychodzi z południowego wschodu, render: (120, −150) → (50, −54) → (18, −22) → dziedziniec przy ognisku).
  Odrodzenie przy znaku (36, −38, z 2).
- **Tablica ogłoszeń** (zadania) (12.0, −30.0), lico na drogę (obrót −2.1 rad).
- Wieża: szczyt pomostu (−53, −9, z 14) – punkt widokowy / miejsce na dzwon alarmowy w przyszłości.
- Uwaga do danych: `Data/Areas/frostpeak.luau` ma `trapperCamp` jako **opuszczony** obóz (x −548, z −168) i Torviego na
  północnym brzegu Zamarzniętego Jeziora (x 128, z 412). Ten model to **zamieszkały, bezpieczny** posterunek – pasuje
  do brzegu jeziora przy Torvim (respawn), a nie do opuszczonego obozu w dolinie. Decyzja dla kompozytora/producenta.

## Kolizje (programista / teren)
- Chaty, skrzydło, spiżarnia (pudełko na z 7.5…13), budy, stosy drewna = pudełka z obrysów (`log_house(W, D, …)`
  w `build.py`; chata: środek (−14, −27), 28 × 15, wys. ścian 8.3 + dach; skrzydło (−33.6, −26.5) 11 × 12; chata A
  (26, −30) 13 × 10 obrót 0.45; chata B (44, −12.5) 12 × 9.5 obrót 1.35).
- Ganek: podłoga z 2.55 (x −27.5…−0.5, y −18.9…−14.5), schodki y −14.5…−12.7; słupy ganku cienkie walce.
- Wieża: 4 słupy, pomost 6 × 6 na z 14, drabina od strony lądu (−Y) – CanClimb przez TrussPart albo bez wejścia.
- Schodki na lód: rampa od (−6, −4.8, 2) do (−6, −1.2, 0.35); poręcze z liny bez kolizji.
- Bez kolizji: sopelki, futra, obręcze, liny, dym, pęknięcia, zaspy na lodzie (niskie), tyczki, żyłki, chorągiewki.
- Namiot na lodzie i wiatrochrony: kolizja cienkim pudełkiem/klinem; łódź: pudełko 3 × 9 do z 1.3.
- Wnętrz brak (drzwi zamknięte; tylko płytki namiot ze skór na lodzie z żarem w środku).

## Uwagi
- Teren (śnieg, skarpa brzegu, droga, tafla lodu), dalekie sosny, góry, dym i postać są tylko do renderów.
- Bez krwi i gore: futra całe na ramach/obręczach, ryby całe, siekierka wbita w pieniek. Bez symboli religijnych:
  godła to koło wozu (sieć posterunków) i odcisk łapy na szyldzie chaty; poroże jako ozdoba nad drzwiami.

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R10: Chata nad Zamarzniętym Jeziorem / Obóz Traperów v01 (bezpieczny posterunek traperów nad
  zamarzniętym jeziorem ok. 130 × 108 st. z lodem: chata z bali z gankiem i kominem, 2 chaty, spiżarnia na palach,
  suszarnia futer, budy i sanie, wieża obserwacyjna, ognisko, przystanek wozu, tablica; na lodzie 4 przeręble z
  namiotem i wiatrochronami, wmarznięta łódź, pęknięcia; Blender, 26 457 trójkątów), montaż
  `zespol/swiat/R10/chata-traperow/v01_montaz.png`, czeka na krytyka i kartę.
