# hud.uklad: układ całego ekranu (R01, audyt)

Liczby z kodu: PC 1920×1080 (warstwa HUD 1920×1022 pod paskiem Robloxa 58), telefon 844×390 (warstwa ~886×436).
Pomiar: `zblizenie.png` (prostokąty z `HudZones`/`PhoneHud`, liczby w tabeli niżej).

## Teraz
- PC: postać w lewym górnym rogu (portret 340×110, Auto, efekty), drużyna pod nią, cel na środku u góry, pod nim
  komunikaty, prawy górny róg: 8 ikon i ⋯, minimapa 264, kolumna paneli i tropiciel, prawy dół karta, dół pasek
  akcji (918 szer.), linia rzucania, EXP przez cały ekran, lewy dół czat Robloxa.
- Zajętość ekranu: w spokoju 21%, w walce z grupą 35%. Środek (środkowa 1/3) czysty w obu stanach: to działa.
- Stale widoczne grupy na PC: 8 (limit 9), na telefonie ok. 7 (limit 7, bez zapasu).
- Telefon: portret z lewej, cel w środku, minimapa i ☰ z prawej, łuk umiejętności w prawym dole, gałka wolna.
- Strefy są pilnowane testami (`tests/hudzones.spec`, `phonehud.spec`): nic na siebie nie wchodzi, wszystko się zwija.

## Problemy (od największego)
1. **Życie daleko od rąk i oczu.** Gracz w walce patrzy na postać i na odnowienia (dół), a życie jest w lewym górnym
   rogu: od paska akcji do paska życia 1170 px, od postaci 900 px (`HudStack.luau:86` PORTRAIT przy MARGIN,
   `HudZones.luau:106` cel u góry). WoW i Lost Ark trzymają życie przy pasku umiejętności.
2. **Karta w PC zasłania PvP i pocztę.** `HudZones.cardSlot` (`HudZones.luau:344`) to 1580..1898 × 838..990, a PvP
   (`HudStack.luau:121`) 1834..1898 × 838..902 i poczta (`:120`) 1846..1898 × 938..990 stoją w tym samym rogu.
   Spec sprawdza kartę tylko z kolumną, nie z przyciskami rogu (na PC `corner = {}`).
3. **Telefon: stos ma tylko 1 linię.** `STACK_TOP` 153 (`PhoneHud.luau:78`) a dół stosu to 0,58 h − 8 ≈ 245, więc
   na 844×390 mieści się jedna linia 52 px; tropiciel albo wydarzenie, reszta za „+N”. Rząd efektów (`:177`)
   zjada 60 px nad stosem.
4. **Telefon: prawy kciuk sięga do połowy ekranu.** Mikstury (`PhoneHud.luau:212`, 180 szer.) i peleryna (`:216`)
   zaczynają się na 43–46% szerokości; 15 celów dotyku po prawej, poczta jako osobny przycisk nad łukiem.
5. **Za dużo w prawym górnym rogu PC.** Menu 8+⋯ (532 px, `HudBar.DEFAULT`) + minimapa + prowadzenie + rząd „coś
   czeka” + kolumna; to 6 rzeczy w jednym pionie. UI-ZASADY §5 mówi „zębatka, reszta pod ⋯”, `HudMenu.BAR` mówi
   6 przycisków, `HudBar.DEFAULT` daje 8: trzy różne prawdy.
6. **Czat Robloxa 467×250** (`HudZones.luau:154`) to największy stały prostokąt na PC, większy niż minimapa.
7. **EXP przez całą szerokość** (4..1916): cienka linia, ale jedyna rzecz, która dotyka obu krawędzi; rozbija dół.

## Propozycja (po poprawce: rekomendacja = wariant B krytyka)
Ekrany są złożone z prawdziwych nowych elementów (`cz_*.html` ładuje makiety postac, pasek, cel, minimapa, kolumna,
komunikaty, telefon w ramkach, bez mieszania CSS), więc pokazują ich wygląd w moim miejscu.
- **P1 (L) „Ja | cel nad paskiem” (PC).** Medalion `hud.postac` z paskami nad lewą połową paska, zwykły cel
  `hud.cel` lustrzanie nad prawą, rzucanie między nimi. Wzrok pasek → życie ≈230 px (dziś 1170). Boss zostaje
  szerokim pasem u góry (nad bossem). `makieta_pc.png`.
- **P2 (S) Lewa krawędź = ludzie.** Drużyna (4 × 216×48, herb klasy, poziom, korona lidera) na wysokości oczu,
  czat pod nią: w walce 1 linia, po walce 3. Lewy górny róg pusty (bez 2 pustych kwadratów).
- **P3 (S) Prawy górny róg = jeden mebel.** Belka 6+☰+zębatka, minimapa z zegarem, „czeka” i strefą (`hud.minimapa`,
  do 334 px), pod nią kolumna (`hud.kolumna`): w walce zwinięta do nagłówków, w spokoju Cele otwarte.
- **P4 (S) Bez paska „Zadanie”.** Postęp questu to pigułka `hud.komunikaty` na 3 s u góry, potem tylko w Celach.
- **P5 (S) Kieszeń celu = miejsce karty łupu.** Bez celu karta (`hud.komunikaty`) staje nad paskiem po prawej; nic
  nie zasłania PvP ani poczty (są w rogu mapy). `spokoj.png`.
- **P6 (M) Telefon** według `hud.telefon` (łuk kciuka od 61% szerokości, 14 celów ≥ 44 px), cel `hud.cel` 200×54,
  1 linia Celów + „+N” nad strefą gałki. `makieta_tel.png`.
- **Wariant B** (`wariant_b.png`): te same elementy na dzisiejszych miejscach (ja w lewym górnym rogu, cel u góry).
  Mniej pracy, ale lewy bok pełny od góry do czatu i wzrok pasek → życie 550 px.

Grupy stałe PC (≤ 9): ja, pasek (z kulami, V/H, EXP, rzucaniem), cel (w walce), drużyna, czat, belka menu,
minimapa z rogiem, kolumna = **8**, w spokoju 7. Chwilowe: pigułka postępu, karta łupu, pas bossa.

| | teraz | rekomendacja |
|---|---|---|
| pasek akcji → życie | 1170 px | ≈230 px |
| grupy stałe PC | 8 (+3 w makiecie v1) | 8 (spokój 7) |
| zajętość prostokątów walka / spokój | 33% / 21% | 42% / 38% (nowe elementy są większe; środek wolny) |
| kciuk od (telefon) | 46% szer. | 61% szer. |

## Co zostawić
- Czysty środek, pasmo celu u góry i komunikaty pod nim (dobrze zrobione i pilnowane testem).
- Jedno źródło liczb (`HudZones`, `PhoneHud`, `HudStack.place`) i zasada „zwiń do linii, potem +N”.
- Łuk umiejętności na telefonie, wolna gałka, cele 44/52.
- Minimapa w prawym górnym rogu i kolumna paneli pod nią.

## Pytania do właściciela
1. Życie przy pasku akcji (P1) czy zostaje w lewym górnym rogu? **Rekomenduję P1** (zmienia decyzję z planu UI
   2026-11-10: „lewy górny róg: postać”).
2. Układ „ja | cel nad paskiem” (makieta_pc) czy elementy w dzisiejszych miejscach (wariant_b)? **Rekomenduję
   makieta_pc** (rada krytyka): życie i cel w jednym spojrzeniu, góra wolna; boss dalej u góry.

## Wdrożenie
- Pliki: `Logic/HudStack.luau` (PORTRAIT, EXTRAS, PARTY_TOP, PVP, MAIL), `Logic/HudZones.luau` (strefa Z1 na dół,
  nowa strefa „konsola”, `cardSlot`, `chat`, EXP), `Logic/PhoneHud.luau` (portret z efektami, STACK_TOP, prawy róg),
  `Logic/HudBar.luau` + `HudMenu.luau` (jedna lista), `Screens/Hud/init.luau` (portret → medalion, paski nad paskiem
  akcji), `Hud/WaitingRow`, `Hud/PvpToggle`, `Hud/MailButton`, `Hud/PotionBar` (tryb jednej mikstury na telefonie),
  `UI/HudSlots`, `UI/HudAnchors` (samouczek wskazuje portret i pocztę).
- Wspólne: pasek zasobu (`hud.postac`), slot (`hud.sloty`), rząd chipów pod minimapą (`hud.minimapa`).
- Testy do zmiany: `hudzones.spec` (liczby 1920×1080), `phonehud.spec`, `hudlayout.spec`; dopisać test „karta nie
  wchodzi na przyciski rogu”.
- Ryzyka: zapisane przez graczy położenia (`HudLayout`) wypadną z nowych stref i wrócą na miejsce; konsola na dole
  ciasna przy 1280×720 (skala 0,6: sprawdzić, że rzucanie i efekty nie wchodzą na czat).

## Poprawki po krytyku
- Ekran złożony z prawdziwych elementów (postac, pasek, cel, minimapa, kolumna, komunikaty, telefon) w ramkach `cz_*`;
  drużyna i czat dorysowane w kutym żelazie z herbami klas (SVG), zero kolorowych emoji.
- Za bazę wziąłem wariant B krytyka: ja | cel nad paskiem; stary układ A jest teraz `wariant_b.png` do porównania.
- Usunięte 2 puste kwadraty i dublujący pasek „Zadanie” (postęp = pigułka 3 s); grupy stałe 11 → 8.
- Tekst ≥ 12 px na PC, ≥ 11 px na telefonie i w schemacie (`zblizenie.png` przerysowane, podpisy poza małymi polami).
- Nowy obraz `spokoj.png`: stan po walce, karta łupu w kieszeni celu, Cele rozwinięte, czat 3 linie.
