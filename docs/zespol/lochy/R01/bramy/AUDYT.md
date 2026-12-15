# Audyt: Bramy bossów, scena wejścia i wygląd sal (lochy-R01, 2026-12-15, v2 po uwagach krytyka)

Werdykt: bramy są dobrze pomyślane i każda ma charakter, ale zawsze krzyczą tak samo (także gdy próby na dziś się
skończyły), scena przy wejściu do sali zasłania pasek bossa i pasek umiejętności, a same sale są wielkie, płaskie
i w ciepłym, brązowo-rudym świetle, które nie pasuje do stylu „chłodny zmierzch”. Audyt z kodu, bez Studio
(bramy zrobione 12–13 grudnia, jeszcze nieoglądane w grze).

Wielkości propozycji: S = mała zmiana, M = średnia, L = duża.

## Stan teraz (co gracz robi i widzi)
1. Z otwartego świata wchodzi tunelem do jaskini bossa i idzie przez nią do przedsionka z bramą.
2. W przedsionku stoi brama ok. 18 studów wysokości (z ozdobą na szczycie ok. 25): obóz wojenny goblinów (Łąki,
   pomarańcz i zieleń), krypta (Bór, fiolet i morski błękit), obsydianowe wrota (Pustkowia, lawa i złoto), paszcza
   lodowego smoka (Szczyty). Obok dwa obeliski z ogniem, krąg run na ziemi, cząsteczki, dźwięki.
3. Od 70 studów narasta „groza”: jaśniejsze runy i światło, gęstsze cząsteczki, buczenie, a przy samych drzwiach bicie
   serca. Boss ryczy zza drzwi co 10–32 s (z lekkim wstrząsem kamery), gdy gracz jest bliżej niż 55 studów.
4. Za pierwszym razem w sesji (blisko 28 studów, przy bramie): czarne pasy kinowe i karta z imieniem bossa
   („Grimrok”, „Wódz Goblinów”, „Poziom 20 · Bębny wojenne już grają.”) w dolnej części ekranu przez 3,6 s, ryk, fala, błysk.
5. „E” przy drzwiach otwiera okno lochu (drużyna, poziomy). Po wejściu: teleport do sali, 5 s odliczania.
6. Scena przybycia w sali: na środku rośnie krąg przywołania i słup światła, ziemia drży. Za pierwszym razem w sesji
   kamera leci nad areną do środka (ruch zablokowany, HUD ukryty, dowolny klawisz pomija). Boss wybucha z ziemi
   i pojawia się wielka karta z imieniem na środku ekranu. Bez lotu kamery (każde kolejne wejście w sesji):
   **karta tytułowa 4,2 s, pasy kinowe jeszcze 3,6 s** od wybuchu bossa. Z lotem kamery pasy schodzą po 2,5 s.
7. Sala: okrągła arena o płaskiej podłodze promienia 74 studów (cała jaskinia 86–118), gracz startuje 65 studów od
   środka. Światło nocne, brązowo-pomarańczowe (Łąki, Pustkowia), fioletowe (Bór), niebieskie (Szczyty).

## Problemy (od najważniejszego)
1. **Scena przybycia zasłania HUD na starcie walki.** Pasy kinowe zajmują po 11 % ekranu u góry i u dołu, czyli
   dokładnie pasek bossa (górne ok. 12 %) i pasek umiejętności. Bez lotu kamery pasy zostają 3,6 s po wybuchu bossa,
   a wielka karta tytułowa stoi na środku ekranu, tam gdzie boss, przez 4,2 s. Pierwszy atak bossa przychodzi po ok. 4 s,
   czyli jeszcze pod kartą. Łamie zasadę „nic nie zasłania”.
2. **Brama nie wie, ile prób zostało.** Na bossa są 3 próby dziennie (porażka też się liczy), nowe o północy. Po każdej
   walce wyjście z sali stawia gracza 24 studia przed bramą: pełna groza, bicie serca, ryk co 11–22 s ze wstrząsem.
   Brama „ryczy” tak samo po zwycięstwie i po wykorzystaniu wszystkich prób, a gracz nie widzi przy niej, ile prób
   mu dziś zostało ani że następna będzie dopiero jutro (dowiaduje się dopiero z odmowy w oknie lochu).
3. **Ta sama karta dwa razy w minutę.** Karta przy bramie i karta przy przybyciu pokazują to samo imię, poziom i hasło;
   obie co sesję, więc praktycznie co dzień. Druga traci efekt „wow”.
4. **Wstrząsy przy zbieraniu drużyny.** Przed bramą gracze czekają na drużynę i czytają okno lochu, a kamera drga przy
   każdym ryku bez końca.
5. **Sala nie pasuje do „chłodnego zmierzchu”.** W stylu gry baza jest chłodna i granatowa, ciepłe są tylko ogień
   i okna. Sale Łąk i Pustkowi mają ciepłe, brązowe tło, więc ogień nie odcina się od otoczenia, a mgła Pustkowi jest
   ciemnordzawa (blisko zakazanej ciemnoczerwonej poświaty).
6. **Arena jest za duża i pusta.** Płaski krąg o średnicy 148 studów, ściany 86–118 od środka, start 65 studów od bossa.
   Dla drużyny (2–5 graczy, najlepiej 3) boss wygląda na mały, a w kadrze jest głównie pusta podłoga (styl: „teren
   nigdy nie jest płaski”).
7. **Bramy z prostych klocków.** Ozdoby (kły, ostrokół, łuk krypty, smocze czoło) to bloki i kliny. Z bliska skromniej
   niż reszta świata, która przechodzi na modele z Blendera.
8. **Kolory bram mocno nasycone.** Limonkowe runy goblinów na pomarańczu, fiolet z morskim błękitem w krypcie:
   dwa krzykliwe kolory na bramę, wbrew zasadzie stylu „nic poza ogniem nie jest nasycone”.
9. **Pomijanie sceny dowolnym klawiszem.** W, A, S, D czy dotknięcie joysticka na telefonie od razu ją pomija, więc
   gracz, który z odruchu rusza postacią, nie zobaczy lotu kamery.
10. Drobne: w otwartym świecie przy wejściu do jaskini bossa nie ma żadnej zapowiedzi (brama jest dopiero ok. 550 studów
   w głębi). Zapasowy kolor bramy bez motywu jest nadal karmazynowy; dziś nie występuje, ale łamie zakaz czerwieni.

## Propozycje
- **P1. Brama zna stan prób (S, programista).** Nad drzwiami mała żelazna tabliczka w jednej linii. Gdy próby są:
   „Poz. 20 · próby 1/3 · ⚔ gotowy”. Po zwycięstwie dziś, gdy próby zostały: „✓ Pokonany · próby dziś 1/3”, ryk
   i bicie serca milkną, drzwi dalej świecą. Gdy próby się skończyły, brama „śpi”: przygaszone runy, brak ryku,
   wstrząsów i bicia serca, tabliczka „✓ Pokonany · próby dziś 3/3 · nowe jutro” (bez zwycięstwa: „Próby dziś 3/3 ·
   następna próba jutro”). Efekt: brama coś mówi, zamiast wiecznie straszyć.
- **P2. Scena przybycia nie zasłania walki (S, programista).** Pasy kinowe tylko podczas lotu kamery, a znikają w chwili
   wybuchu bossa. Wielka karta na środku tylko z lotem, inaczej mała u góry pod paskiem bossa i 2,5 s. Pierwszy atak
   bossa najwcześniej 1 s po zejściu karty. Efekt: start walki czytelny, zasada „nic nie zasłania” zachowana.
- **P3. Jedna karta, pamiętana na stałe (S, programista).** Duża karta przy bramie tylko przy pierwszym podejściu w życiu
   postaci (zapis w profilu). Lot kamery tylko przy pierwszej walce z danym bossem i przy pierwszym zwycięstwie
   nad nim w danym tygodniu. Inaczej krótka scena: krąg, wybuch, mała karta.
- **P4. Spokój przy zbieraniu drużyny (S, balansista/programista).** Wstrząs kamery tylko przy karcie (raz).
   Ryk rzadziej (30–50 s) i wcale, gdy otwarte jest okno lochu. Bicie serca tylko w ostatnich 5 studach.
- **P5. Światło sal w stylu „chłodny zmierzch” (M, grafik-2d/programista).** Chłodna, łupkowo-granatowa baza w każdej
   sali, ciepło tylko z ognia i lawy. Pustkowia: mgła z popiołu (szaro-bursztynowa) zamiast rdzawej. Szczyty bez zmian.
- **P6. Arena oprawiona, nie pusta (M, programista + grafik 3D).** Pierścień 50–74 studów: niskie stopnie,
   gruz, filary i krąg koksowników, które wyznaczają scenę. Start graczy 40 studów od środka. Światło skupione na
   środku. Boss w kadrze większy, walka ciągle na płaskim.
- **P7. Modele bram z Blendera (L, grafik 3D).** Cztery ozdoby (kły goblinów, łuk z rozetą, korona z obsydianu,
   smocza głowa) jako własne modele; obecne wymiary drzwi i rogów zostają.
- **P8. Jedna barwa na bramę (S, vfx-artysta).** Każda brama ma jedną mocną barwę, druga przygaszona. Gobliny: ogień
   i kość zamiast limonki (zieleń tylko na tarczy). Krypta: morski błękit jako duch, fiolet ciemny.
- **P9. Pomijanie sceny Spacją/Esc lub przyciskiem „Pomiń ▸” na telefonie (S, programista).** Ruch postaci nie pomija.
- **P10. Zapowiedź bossa przy wejściu do jaskini (M, wątek otwartego świata).** Dym z obozu, fioletowa poświata,
  łuna lawy, lodowa czaszka nad wejściem; do przekazania wątkowi otwartego świata.

## Co zostawić
- Cztery wyraźne motywy, każdy inny w kolorze, dźwięku i cząsteczkach; hasła na kartach są krótkie i dobre.
- Narastanie grozy od odległości (płynne krzywe, wszystko w danych, łatwe do strojenia).
- Lot kamery krótki (ok. 4–7 s), z możliwością pominięcia; tryby „pełny / krótki / spóźniony” przy wolnym ładowaniu.

## Pytania do właściciela
1. Czy brama ma pokazywać próby („próby dziś 1/3”) i zasypiać, gdy się skończą? Rekomendacja: tak (P1). Osobno, wspólne
   dla lochów: czy zostają 3 próby dziennie? Rekomendacja: zostają 3.
2. Lot kamery tylko za pierwszym razem z danym bossem (a nie co sesję)? Rekomendacja: tak, plus krótka scena zawsze (P3).
3. Czy sale bossów mają przejść na chłodne światło jak reszta gry? Rekomendacja: tak, ogień i lawa zostają ciepłe (P5).

## Technicznie
- Dowody (numery jak w Problemach):
  1. `BossGates.INTRO.bars = 0.11`, `title = 4.2` (karta tytułowa 4,2 s); `BossIntroController.burst` zwalnia pasy po
     `I.title - 0.6` = 3,6 s bez lotu, po `camera.hold + camera.back` = 2,5 s z lotem; `Boss.luau:181`
     `nextGlobal = os.clock() + 4`. Karta przy bramie: `GATE.reveal.seconds = 3.6`.
  2. `Config.Boss.dailyRuns = 3` (`Config.luau:933`), `BossScaling.isLocked` (`runsToday >= limit`), porażka też dodaje
     próbę (`addRun`); `Portals.luau` wyjście sali `arrive = entrance.x - 24`; `GATE.sound.heartbeatAt = 0.82`;
     `BossGateController.update` nie czyta `bossRuns`.
  3. `BossGateController.reveal` i `.Title` z tym samym tekstem; `revealed` i `flown` żyją tylko do końca sesji.
  4. `GATE.roar = { every = {16,32}, within = 55, shake = 0.14 }` (wstrząs 0,10–0,17).
  5. `Maps.LIGHT.dungeonGoblin` ambient `#6E5748`, mgła `#2F1D16`; `dungeonFurnace` mgła `#4C1D12`, atmosfera `#662A13`.
  6. `CaveShapes` `arena = { r = 74 }`, pokoje areny `r = 86/106/118`; `DungeonService` spawn `z = 55`.
  7. Ozdoby z `Prefabs` (bloki i kliny). 8. Runy goblinów `#9BE04A`.
  9. `fly` → `InputBegan` dla każdego klawisza i dotyku. 10. `Portals.LOOK.gate` `#7A1210`.
- Dane: `src/shared/Data/BossGates.luau` (GATE, INTRO, motywy), `src/shared/Logic/GateDread.luau` (krzywe, `plan`).
- Klient: `src/client/Controllers/BossGateController.luau` (reveal, roar, update, Title),
  `src/client/Controllers/BossIntroController.luau` (summon, fly, burst; skip w `InputBegan`), `src/client/Vfx/Cinematic.luau`
  (bars, title, DisplayOrder 30 nad HUD).
- Serwer: `src/server/World/Prefabs.luau` (`dungeonGate` od l. 1925, `gateObelisk` 1441, `gateCrest` 1596),
  `src/server/Services/DungeonService.luau` (`start` ok. l. 586: spawn z = 55, BossIntro po 1,5 s, boss po COUNTDOWN + 1).
- Sale: `src/shared/Data/CaveShapes.luau` (`dungeon_*`: arena r 74, pokoje r 86–118), `src/shared/Data/Maps.luau`
  (`LIGHT.dungeonGoblin/dungeonTomb/dungeonFurnace/lairFrost`, mapy bossów l. 825), `World/Layouts/DungeonArena.luau`.
- Bramy w jaskiniach: `src/shared/Data/Portals.luau` `BOSS_CAVES` (brama x ≈ 272–284), wyjście sali → 24 studia przed bramą.
- P1 może czytać `bossRuns` postaci (`BossScaling.runsToday`/`killsToday`, to samo co `isLocked` w `DungeonService`
  l. 662). Test: `tests/bossgates.spec.luau`.
