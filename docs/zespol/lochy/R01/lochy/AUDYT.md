# Audyt: system lochów jako całość (lochy-R01)

Werdykt: wejście, gotowość i scena przybycia są dopracowane, ale loch to w praktyce jedna okrągła sala z bossem,
a śmierć, wyjście i zegar karzą gracza w sposób, którego gra mu nie tłumaczy.

## Stan teraz (oczami gracza)
1. O lochu gracz dowiaduje się z mapy świata (karta bossa: poziom wejścia, „Dziś 0/3”, szanse na legendę, „Grupa 1–5
   osób”), z questa bossa i z Kamieni Lochu (500/1100/1700/2300 zł) albo idąc przez całą jaskinię.
2. Przy bramie „E” otwiera okno „Loch bossa”: nazwa, poziomy, „Wolny / Zajęty: grupa X (mm:ss)”, lista drużyny z ✓/×
   i powodem, przycisk „Wejdź” albo „Gotowi?” (lider). Członkowie do 20 kroków od lidera wchodzą razem.
3. Za bramą jest od razu arena bossa (mapa 300×300, boss 70 kroków od miejsca przybycia). Nic po drodze.
4. 5 s odliczania i scena przybycia (kamera, napis), potem walka; na górze pasek bossa z fazą i zegarem 15:00.
5. Trudność: solo boss ma ×1,4 HP i bije ×1,5, we dwóch ×1,15/×1,2, od 3 bez zmian. Po 8 min szał, po 9 min „furia”
   (co 6 s −20% HP, rośnie), za stanie 5 s w miejscu krąg pod stopami.
6. Śmierć: 5 s + 0,3 s/poziom czekania, potem „Miasto” albo „Przed wejściem” – oba są poza lochem. Wrócić się nie da.
7. Wygrana: karta nagrody, osobisty worek z łupem przy bossie, po 60 s wszyscy są wyrzucani przed bramę.
8. Limit: 3 próby dziennie na bossa na postać (porażka też zużywa), reset o północy. Jedna grupa na serwer.
9. Wyszukiwarka drużyn jest tylko w oknie drużyny (zakładka), nie przy bramie ani na karcie bossa.

## Problemy (od najważniejszego)
1. **Śmierć = koniec walki dla tej osoby.** Kto padnie w 2. minucie, przez resztę walki stoi w jaskini. Brama mówi
   „W środku jest inna grupa”, bo podejście jego drużyny dalej trwa, a wejść może tylko lider. Do tego boss zaczyna
   mocniej bić tych, co zostali (liczy osoby w sali). W grze drużynowej to najgorszy moment: nie ma powrotu i nie ma
   co robić.
2. **Można stracić legendę po wygranej.** Worek leży przy bossie, podnosi się go z 12 kroków, a po 60 s gra wyrzuca
   wszystkich z lochu. Nic nie odlicza tych 60 s. Pełny plecak albo chwila nieuwagi i przedmiot zostaje w pustej sali
   (worek znika po 120 s).
3. **Gra nie mówi, że to boss dla drużyny.** Karta i okno piszą „Grupa 1–5 osób”. Solo z umiejętnościami walka trwa
   10–17 min, a furia zabija ok. 9,3 min (model niżej), więc samotny gracz przegrywa i traci próbę, nie wiedząc czemu.
   Przy bramie nie ma przycisku „Szukaj drużyny”.
4. **Zegar kłamie.** Pasek pokazuje 15:00 i ostrzega przy 5 i 1 minucie, ale prawdziwa ściana to ok. 9:20 (furia).
   Drużyna 3+ kończy w 2–3,5 min, więc ani szału, ani ostrzeżeń nigdy nie zobaczy.
5. **Walka drużyny jest za krótka, a skok 1→2→3 za ostry.** Model z umiejętnościami (poziom bossa −1): Grimrok 16,7 /
   6,7 / 3,5 min, Morvane 11,8 / 4,2 / 2,0, Azgor 11,4 / 3,9 / 1,9, Vaelgrath 10,2 / 3,6 / 1,9 (1p/2p/3p). Ostatni boss
   gry pada w 3 osoby w 2 minuty, a cel to ok. 4–5 min dla 3 graczy (Grimrok jako pierwszy ok. 3–4 min); fazy 2 i 3
   ledwo się pokazują.
6. **Licznik „zabić” liczy porażki.** Teksty mówią „do 3 zabić dziennie” i „dzienny limit zabić wykorzystany”, a próbę
   zużywa też porażka – także temu, kto padł w 1. minucie. Gracz nie wie, ile prób mu zostało.
7. **Zajęty loch = czekanie bez informacji.** Druga grupa widzi „Zajęty (mm:ss)” do 16 min, bez kolejki i bez
   powiadomienia, że już wolne. Musi stać przy bramie i klikać.
8. **Loch to tylko sala bossa.** Jedna okrągła arena, brak drogi, brak napięcia przed bossem, brak skrótu dla drużyny
   wracającej po porażce. „Lochem” jest naprawdę jaskinia przed bramą (audytuje to wątek jaskiń).
9. **Drobne:** wyszukiwarka przyjmuje do bossa graczy do 10 poziomów wyżej niż boss, a loch wpuszcza tylko do 9
   poziomów wyżej; mechanika bossa „Furia” ma tę samą nazwę co zasób Wojownika „Furia”; jeden loch ma 4 nazwy
   (Jaskinia Mchów, Komnata Grimroka, Grimrok, „Loch bossa”); kara za stanie w miejscu nie jest nigdzie opisana; kto
   wypadł z walki, ma zablokowaną wyszukiwarkę i arenę aż do końca walki drużyny.

## Propozycje
Wielkość pracy: S = mała zmiana, M = średnia, L = duża.

- **P1 Powrót do walki.** Śmierć w trakcie podejścia odradza przy wejściu do sali, nie w jaskini. Drużyna ma 3 powroty
  na wejście do lochu (licznik na pasku bossa); wybicie wszystkich dalej kończy podejście. Efekt: śmierć boli, ale
  gracz wraca do drużyny. S/M · programista, projektant-ui.
- **P2 Łup nie ginie.** Po wygranej każdy zwycięzca ma swoją skrzynię bossa (wg karty łupu); gdy loch się zwalnia,
  nieotwarta skrzynia trafia pocztą. Na pasku „Wyjście za 0:45 · Wyjdź teraz”. Efekt: zero straconych legend.
  S · programista, projektant-ui.
- **P3 Brama mówi prawdę i pomaga zebrać drużynę.** W oknie i na karcie: „Dla 2–5 graczy, najlepiej 3”, zasady
  (szał, furia, nie stój w miejscu) pod (i), przycisk „Szukaj drużyny” otwierający wyszukiwarkę z tym bossem.
  S · projektant-ui, programista, pisarz.
- **P4 Uczciwy zegar.** Pasek pokazuje „Szał za 5:12”, potem „Furia za 0:48”; limit czasu skrócony do ściany (ok. 10
  min), ostrzeżenia przed szałem zamiast 5/1 min. S · programista, balansista.
- **P5 Kolejka przy bramie.** Gdy zajęte: „Powiadom mnie” (kolejka grup, pozycja w oknie), a po zwolnieniu lider dostaje
  powiadomienie i 60 s na wejście. M · programista, projektant-ui.
- **P6 Walka drużyny ok. 4–5 minut.** Cel dla 3 graczy: ok. 4–5 min na każdego bossa lochu (Grimrok jako pierwszy ok.
  3–4 min). Więcej HP dla 3+ (np. HP rośnie lekko z liczbą graczy 3→5) i łagodniejszy próg 2 graczy, żeby każda faza
  trwała ok. minutę. Solo dalej przegrywa z furią. M · balansista (z audytorami bossów).
- **P7 Jasny licznik prób.** „Próby dziś 1/3 (porażka też się liczy)”, po trzeciej „następna próba jutro”; w karcie
  nagrody i oknie to samo słowo. S · pisarz.
- **P8 Przedsionek.** Krótki korytarz 1–2 min przed salą: 2–3 grupy potworów regionu (istniejące modele), brama do
  sali otwiera się po nich, punkt powrotu z P1 stoi za nimi. M/L · projektant poziomów, programista.
- **P9 Porządki.** Wyszukiwarka i loch z tym samym limitem (do 9 poziomów nad bossem); „Furia bossa” → „Gniew” (inna
  nazwa niż zasób Wojownika); jedna nazwa lochu = nazwa sali; podpowiedź przy pierwszym kręgu „Nie stój w miejscu”.
  S · programista, pisarz.

## Co zostawić
Sprawdzenie gotowości (3‑2‑1, powody przy każdym członku), scena przybycia i bramy regionów, osobisty łup z rosnącą
szansą, podsumowanie walki, kamienie lochów po cenie regionu, karta bossa na mapie z „Prowadź”, zasada „solo trudno,
drużyna da radę” (tylko trzeba ją pokazać), pasek bossa w pasie celu na telefonie.

## Pytania do właściciela
1. Powroty po śmierci (P1): bez limitu czy 3 na drużynę? **Rekomendacja: 3 na wejście do lochu** – zostaje napięcie.
2. Limit dzienny: zostają 3 próby dziennie na bossa (porażka się liczy)? **Rekomendacja: zostaje 3, tylko jasno nazwane
   („Próby dziś 1/3”)**; porażka dalej liczy się, żeby nie było darmowych prób.
3. Przedsionek z potworami przed bossem (P8)? **Rekomendacja: tak, mały**, po rundzie wyglądu świata, bez nowych modeli.

## Technicznie
- Dowody do problemów: problem 1 (śmierć) – DeathService.luau:104–108, WorldService.luau:51–60 (odrodzenie lochu
  w jaskini), DungeonService.luau:941, :948 (InRun, zajęta brama), Boss.luau stepSmallParty :845 (mnożnik małej
  drużyny); problem 2 (łup) – DungeonService.luau:465 (RELEASE_AFTER 60), Config LootPickupRange 12, LootLifetime 120
  (:367); problem 3 – pl.luau „worldmap.card.group.short”, brak przycisku w UI/Screens/DungeonWindow.luau;
  problem 4 (zegar) – DungeonService.luau:599, DungeonController.luau:213, Bosses.TIME_WARNINGS;
  problem 6 (limit) – Config.luau:932–933 (dailyRuns 3, od S30; starszy zapis z 2026-10-03 mówił o jednej próbie);
  problem 9 – Logic/PartyFinder.luau:72 (boss+10) vs Logic/LevelLock.luau:51 maxLevel (boss+9).
- Pozostałe miejsca: server/Services/DungeonService.luau (enter :930, start :588, step :980), Entities/Boss.luau
  (new :160, stepFury :858, stepStill :890), Logic/BossScaling.luau, Data/Bosses.luau (:771–:798),
  client: Controllers/DungeonController.luau, WorldMap/CreatureCards.luau:600–697.
- Model czasu walki: `lune run tools/diag/boss_solo_diag.luau` (main f39e92d), wojownik z umiejętnościami, poziom
  bossa −1; wyniki w problemie 5. Wcześniejszy cel z S134 (5–7,5 min) zastąpiony wspólnym celem 4–5 min.
