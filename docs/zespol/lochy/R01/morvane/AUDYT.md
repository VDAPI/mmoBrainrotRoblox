# Audyt: Boss Morvane, Królowa Krypt (lochy-R01, 2026-12-15)

Werdykt: najlepiej „zagrana” królowa w grze (unosi się, gonią cię dusze, ma historię i scenę po walce), ale jedna
mechanika jest zabójczo źle ustawiona, rytm walki to kopia Grimroka, a dźwięk i kolory nie mają własnego charakteru.

## Stan teraz (co gracz robi i widzi)
1. Przechodzi Kryptę Zapomnianych (jaskinia Boru), na końcu brama krypty (fiolet i turkus), zapowiedź z kamerą, potem
   arena: czarna mozaika, sarkofagi, absyda z pustym grobem królowej i jej posągiem.
2. Faza 1 (100–70%): Morvane unosi się nad posadzką i strzela; „Pociski cienia” to wolne dusze, które gonią 3 graczy
   (trzeba je obiec), „Pole klątwy” (krąg 9) co 6,5 s pod najbliższym, „Żniwo Dusz” (stożek), „Piętno Krypty” (krąg
   idzie za graczem, ma odejść od grupy).
3. Faza 2 (70%): 8 szkieletów-strażników, królowa nietykalna w środku i sypie spiralą dusz. Po strażnikach dochodzi
   „Requiem Umarłych”: 5 s czaru, który trzeba przerwać ciosami.
4. Faza 3 (35%): znów 8 strażników, potem „Pierścień śmierci” (bezpieczny środek przy królowej) co 16 s, szybsze
   salwy i spirala z środka areny co 15 s. Napis „Trzymaj się środka!”.
5. Po 8 min furia, od 9,3 min ściana (każdy traci coraz więcej HP). Po wygranej scena: duch królowej oddaje pierścień.
6. Nagroda: 1 przedmiot na gracza (Całun, Berło, Łuk lub losowy), materiały, szansa na wierzchowca 1,5% i skórkę 3%.
   3 próby dziennie na bossa (porażka też się liczy), reset o północy: „Próby dziś 1/3”.

## Problemy (od największego)
1. **Pole klątwy zabija tanka.** Według projektu tank ma je „przyjąć na siebie” (to jego główne obrażenia), ale to
   zwykły krąg do uniknięcia. Model liczy, że trafia: z umiejętnościami solo 147% HP Wojownika, w duecie 118%, w trójce
   98% (Grimrok: 64/51/43%, Azgor: 40/32/27%). Solo obrażenia/leczenie 1,61 (Grimrok 0,14). Co 6,5 s. Gracz w zwarciu
   albo cały czas ucieka z kręgu (traci atak), albo ginie od jednego ciosu. Dowód w sekcji „Technicznie”.
2. **Walka w trójce trwa 2,0 min** (duet 4,2, solo 11,8 = przegrana). Faza 3 z pierścieniem, czyli najciekawsza,
   to ok. 40 s; Requiem pada raz albo wcale. Gracz nie zdąży zrozumieć bossa. (Ogólne dla bossów, tu liczby Morvane.)
3. **Rytm jak u Grimroka:** te same progi 70/35%, dwie fale po 8 sług z tarczą, cios obszarowy wokół siebie w fazie 3. Komentarz skryptu mówi o „dwóch strażnikach”, dane mają 8.
4. **Wskazówka fazy 3 znika w najgorszym momencie.** Po 3,5 s „Trzymaj się środka!” zastępuje tekst fabularny
   „Wypowiadasz jej imię…” na tej samej linii. „Wypowiedzenie imienia” i „wywar Ragny” z questu dzieją się same, gracz nic nie robi.
5. **„Środek” znaczy dwie rzeczy:** pierścień liczy się od królowej (bezpiecznie przy niej i dalej niż 32 kratki),
   spirala leci ze środka areny. Napis nie mówi, który środek.
6. **Wszystko fioletowe:** aura #7A3FA0, dusze #B07CFF/#C99BFF/#9E6BFF, piętno #A35BFF, światło grobowca #72689A.
   Na fioletowej posadzce pociski, piętno i kręgi zlewają się (do sprawdzenia w grze).
7. **Dźwięk bez charakteru:** wszyscy 4 bossowie mają te same 2 ryki, 1 atak, 1 gong i 1 śmierć,
   ryk Morvane to pożyczony dźwięk zamieci, muzyka walki wspólna i retro.
8. **Trzy nowe ataki bez własnego ruchu:** Żniwo, Piętno i Requiem używają ogólnych gestów (Piętno ten sam co
   Azgor). Broń niespójna: berło w animacjach, kosa w wyglądzie, atak „Żniwo Dusz” brzmi jak kosa, a posąg celowo
   bez kosy.
9. **Nazwy się gryzą:** loch to „Krypta Zapomnianych” (tak samo nazywa się jaskinia przed nim), mapa areny
   „Grobowiec Morvane”. Wierzchowiec „Upiorny Jeleń”, a model to koń. Brak nazwanego przedmiotu Morvane dla Wojownika.

## Propozycje
(S = mała zmiana, M = średnia, L = duża)

- **P1 Pole klątwy jako pułapka terenu** (balansista + programista, M): cios prawie o połowę słabszy i oznaczony jako cios
  do uniknięcia; po wybuchu zostaje na 8 s trujący grunt (zielone wnętrze, pomarańczowy brzeg = uciekaj). Obrażenia tanka przejść na zwykły atak.
  Efekt: zamiast zabójstwa z ukrycia gracz układa walkę tak, by nie zapełnić areny polami. Cel: najwyższy cios
  ≤ 70% HP Wojownika w trójce.
- **P2 „Imię królowej”: kulminacja fazy 3** (programista + pisarz + projektant-ui, M): przerwane Requiem w fazie 3
  przewraca Morvane na 6 s (+25% obrażeń). Gracz z questem dostaje przycisk „Wypowiedz imię [E]” (wywar Ragny jako
  ikona), reszta widzi „Morvane się waha”. Fabuła staje się mechaniką i nagrodą za zgranie.
- **P3 Napisy fazy nie zastępują się** (projektant-ui, S): wskazówka walki zostaje na linii, tekst fabularny jako
  napis pod nią albo dymek nad królową. Fazę 3 nazwać jasno: „Pierścień: przy królowej albo pod ścianą”.
- **P4 Własny rytm zamiast kopii Grimroka** (projektant + balansista, M): faza 2 = dwóch dużych Strażników Krypty
  związanych łańcuchem z sarkofagami (zgodnie z opisem w skrypcie), nie 8 szkieletów; faza 3 bez drugiej fali, za to
  pierścień + spirala.
- **P5 Kod kolorów** (vfx-artysta, S), wg wspólnej karty telegrafów: brzeg mówi, co zrobić. Bezpieczny środek i pas
  pod ścianą w pierścieniu = błękit; pole klątwy i piętno = pomarańczowy brzeg (uciekaj), we wnętrzu żywioł: zieleń
  klątwy, fiolet dusz. Złoto tylko dla „stańcie razem”. Bez ciemnej czerwieni.
- **P6 Własne dźwięki i muzyka** (programista + właściciel wgrywa, S–M): zawodzenie banshee, dzwon na fazę, chór lub
  organy w walce; muzyka walki osobno dla każdego bossa.
- **P7 Długość walki w drużynie** (balansista, S): trójka ok. 4–5 min (np. więcej HP od 3 graczy), solo dalej przegrana.
- **P8 Porządek w nazwach i broni** (pisarz + animator, S–M): loch = „Grobowiec Morvane”, jaskinia zostaje Kryptą;
  jeleń albo koń; berło i dłoń (bez kosy, zgodnie z posągiem) i 3 własne gesty dla nowych ataków.

## Co zostawić
- Dusze, które gonią: czytelne, ruchowe, inne niż wszystko u Grimroka.
- Unoszenie się, suknia na wietrze, królewskie, wolne gesty; korona z lodu w lorze.
- Arena-grób (pusty sarkofag, posąg, wyryte imię) i scena po walce z ciepłym złotem świec.
- Brama krypty i zapowiedź. Furia/ściana jako twardy limit. Lore rodu Vael łączący Morvane z Vaelgrathem.

## Pytania do właściciela
1. Pole klątwy: ma być ciosem, który tank musi przyjąć, czy pułapką do omijania? **Rekomenduję pułapkę (P1).**
2. Walka w trójce trwa dziś 2 minuty. Celujemy w ok. 4–5 minut? **Rekomenduję tak (P7), solo dalej przegrywa.**
3. Czy „Wypowiedz imię” ma być przyciskiem w walce dla graczy z questem? **Rekomenduję tak (P2).**

## Technicznie
- Dane: `src/shared/Data/Bosses.luau:200–323` (morvane), FEW/FURY/STILL :788–798; skrypt
  `src/server/Entities/BossScripts/morvane.luau`; `Entities/Boss.luau` (channel :529–592, tarcza :963–975).
- Wzory: `Data/BossTuning.luau:45–55, 130–143` (spirala, zamiana pocisków), `Data/HazardPatterns.luau:133–190`.
- Wygląd/ruch: `Data/BossStyles.luau:1827+`, `Data/BossMotions.luau:95–124`, `Data/MonsterLooks.luau:513–526`,
  `Data/MonsterAssets.luau:213`, `Logic/CaveDress/Tomb.luau`, `docs/wyglad/mapy/bor.md` §E.
- Dźwięk: `Data/Sfx.luau:622–627, 773–776`, `Data/Music.luau:51`. Tekst: `client/Controllers/DungeonController.luau:236–258`.
- Łup: `Data/LootTables.luau:338–354`, `Data/Items/Uniques.luau:139–153`, `Data/Mounts.luau:117, 294`.
- Liczby: `tools/diag/boss_solo_diag.luau` + własne `/tmp/audyt/lochy-morvane/diag*.luau` (Balance.bossFight,
  bossNoSupport): z umiejętnościami L44: 1p 11,8 min, 2p 4,2, 3p 2,0; najwyższy cios Wojownika 1,47/1,18/0,98 HP;
  Requiem solo potrzebuje 8,1 s przy limicie 4,5 s (trafia 98% HP). Bez umiejętności: 1p 28,1, 2p 9,9, 3p 5,6 min.
