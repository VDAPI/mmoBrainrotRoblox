# start-R02 sceny: scena przybycia, zwiastun mrozu, pierwsze zabicie i umiejętność

Audyty: AUDYT-wow P1, P7; AUDYT-samouczek P5; AUDYT-godzina P3.

## Co zrobiono
- **Scena przybycia** (~19,5 s, pomijalna): 3 odcinki kamery po ścieżce Catmull-Rom — róg Mroźnych Szczytów o
  zmierzchu, nisko nad Łąkami do bramy, nad polami i wschodnią bramą przez dachy na rynek; tytuł „Vaelthorn” + podtytuł,
  mroźny podmuch (biała zasłona, wstrząs), cień smoka po ekranie z rykiem, dzwon ratusza, zejście za plecy gracza.
  Między mapami biały „mroźny” przejściowy kadr (mapa doczytywana w tle; odcinek bez terenu jest pomijany).
  Pominięcie: przycisk „Pomiń”, Esc, pad B od razu; klik/dotyk/Spacja/Enter/pad A pyta drugi raz.
- Punkty kamery liczone z danych świata (`Town.city.gates` east, `Town.special` hala/ratusz, `Areas` meadows.gate,
  frostpeak.summit) w `Data/Cutscenes.INTRO` — przebudowa świata przesuwa ujęcia razem z nim.
- `ch1_open` skrócona: karta „Rozdział I — Znak Mrozu” i jedno zdanie narratora (nie powtarza okna kapitana).
- **Zwiastun mrozu**: po 5 zabiciach na Łąkach w jednej sesji (≈ pierwsze polowanie) i 2,5 s bez obrażeń: postać
  w szarym płaszczu na najwyższym widocznym wzniesieniu przed graczem, oszroniony trop do niej, 1 zdanie Miry,
  postać znika w szronie (7 s, pomijalny). Wyzwalany z `IntroService`, dane questów nietknięte.
- **Pierwsze zabicie**: złoty rozbłysk, moneta leci do gracza, dźwięk łupu + monety (bez krwi).
  **Pierwsza umiejętność**: mała karta z nazwą umiejętności („Pierwsza umiejętność”) i słup światła w kolorze klasy.

## Atrybut `VaelIntroDone` — kto ustawia
Tylko `IntroService` (serwer). Na wejściu postaci: `false`, gdy scena przybycia jest należna; `true` od razu dla
postaci nie nowej / sceny już widzianej; `true` po `IntroSeen("arrival")` od klienta (koniec lub pominięcie);
awaryjnie `true` po `INTRO.serverWait` = 180 s (scena zostaje należna). `nil` między postaciami.
Samouczek ma po swojej stronie bezpiecznik 30 s.

## Zapis
`character.quests.scenes`: `introArrival`, `introOmen`, `introKill`, `introSkill` (false = należne, true = widziane,
brak = niezdecydowane). Postać „świeża” (`Cutscenes.isFresh`: poz. 1, 0 EXP, brak questów fabuły) dostaje false,
każda inna od razu true — stare postacie nie zobaczą scen.

## Decyzje
- Zwiastun po 5 zabiciach na Łąkach zamiast przy pierwszym wejściu: przy wejściu gra już scena `portal_gate` z Mirą.

## Pliki
`src/shared/Data/Cutscenes.luau`, `src/shared/Logic/Cutscenes.luau`, `src/server/Services/IntroService.luau`,
`src/client/Controllers/IntroController.luau`, `src/client/Controllers/CutsceneController.luau` (Hold),
`src/client/UI/Screens/Cutscene.luau` (Frost, Shadow, NextVisible), `src/client/Vfx/IntroFx.luau`,
`tests/intro.spec.luau`. Wspólne: Localization pl/en (blok `-- start-R02 sceny` + klucze `ch1_open`),
`Net/Definitions.luau` (`IntroSeen`, `IntroMoment`).

## Zostało
- Bez przeglądu w Studio: ujęcia (wysokości, odsunięcia) do dostrojenia na oko w `Data/Cutscenes.INTRO`.
- Dźwięki: ryk `vs_mob_dragon_aggro_1`, dzwon zastępczo `vs_boss_phase_1` (brak dedykowanego dzwonu w AudioIds).
