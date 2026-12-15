# questy.znaczniki — znaczniki nad NPC, cele, mapa, minimapa, strzałka (R01, v1)

Autor: projektant-ui + dyrektor-swiat. Makieta: `img/znaczniki.png`.

## Jak jest teraz

- **4 stany znacznika** dla wszystkich rodzajów questów naraz: `available` złoty !, `availableLow` szary !, `turnIn` złoty ?, `active` szary ? (`src/shared/Logic/NpcMarks.luau:21`, priorytet `:123-130`). Szary ! gdy quest > `greyGap`=6 poz. niżej (`Config.luau:605`).
- Kolory: `available` i `turnIn` mają ten sam `#E8C25A`, `low` i `active` ten sam `#B3B6BF` (`Data/UiPalette.luau:246-251`); różni je tylko znak ! / ? (`UI/NpcMarkState.luau:37-43`).
- Znak nad NPC to tekst 40 px doklejony do tabliczki (`Controllers/QuestController.luau:101-129`), nad ikoną usługi i imieniem (`NpcController.luau:454-466`); widoczny do 70 studów (`Logic/Nameplate.luau:144`).
- Dane: 70 questów fabuły, ~109 pobocznych, kontrakty, dzienne, tygodniowe (`Data/Quests/*`). W fabule 22 cele „zabij”, 5 „zbierz”, 4 „zdobądź”, 9 „dojdź”.
- **Prowadzenie w świecie**: złota strzałka nad głową + 7 jodełek + romb z metrami + strzałka na krawędzi ekranu (`GuidePointerController.luau:1-12`), tylko samouczek i fabuła do **15 poz.** (`Logic/StoryGuide.luau:29-31`, `Config.luau:600`). Osobno „Idź do” (`NavController.luau:1-13`): ścieżka z pathfindingu i własne znaczniki.
- **Minimapa**: gwiazdka celu śledzonego questa tylko gdy jest na dysku (`Hud/Minimap.luau:631-644`, komentarz `:16` „no edge marker”); strzałkę na krawędzi ma tylko cel „Idź do” (`:645-672`).
- **Cele „zabij/zbierz”** wskazują środek obszaru jako punkt (`UI/QuestText.luau:294-298`, `:384-386`); obszary na minimapie są barwione wszystkie, wg poziomu (`Minimap.luau:403-425`).
- **Kotwice** („użyj”): znak ❖ 34 px, do 90 studów, zasłaniany przez teren (`QuestAnchorController.luau:1535-1545`). Plik ma 1577 linii, z czego ~1190 to budowanie efektów sceny (`:248-1437`), nie znaczniki.

## Problemy

1. **[duży] Po 15. poziomie gracz traci prowadzenie w świecie.** Zostaje mała strzałka w tropicielu i gwiazdka na minimapie, która znika, gdy cel jest poza dyskiem (`Minimap.luau:16`, `:640`). Pytanie „dokąd iść?” wraca dokładnie wtedy, gdy questy idą w dalsze krainy. `StoryGuide.luau:29`.
2. **[duży] Rodzaj questa jest niewidoczny.** Fabuła, poboczny i kontrakt z tablicy mają ten sam złoty ! (`NpcMarks.luau:45,63,101`). Gracz nie wie, który NPC prowadzi historię, a który daje powtarzalną robotę. Rozróżnia tylko ! i ?, czyli cienki znak w tym samym kolorze.
3. **[duży] Jodełki idą na przełaj** (`GuidePointerController.luau:337`: prosty wektor do celu). W planie otwartego świata (klify, rzeki, przełęcze, `swiat/PLAN.md` §3) prowadzą w skałę. „Idź do” ma ścieżkę, ale to drugi, inny wizualnie system.
4. **[średni] Strefa zabijania to punkt.** Gwiazdka w środku obszaru ~300 studów (`StoryGuide.luau:25`) nie mówi, gdzie strefa się zaczyna. Brak „jesteś w strefie”, brak oznaczenia potworów liczonych do questa.
5. **[średni] Na tabliczce NPC zbitka trzech warstw**: znak questa nad złotą ikoną usługi (ten sam kolor, `Theme.Brass.Bright`) nad imieniem. Z 30–40 studów zlewają się w jedną plamę.
6. **[średni] Błąd: tabliczka nie dostaje klasy.** `QuestText.marker` woła `NpcMarks.of(npcId, quests, level)` bez `class` (`UI/QuestText.luau:586-587`), a mapa i minimapa z klasą (`NpcMarkState.luau:23`). Krok „porozmawiaj z kupcem klasy” ma ? na mapie, ale nie nad NPC. Do tego `refreshMarkers` liczy `NpcMarks.all` osobno dla każdego NPC.
7. **[średni] Mapa świata pokazuje złoty „!” przy NPC fabularnym bez questa**: kategoria `quest` ma glif ! (`MapMarkers.luau:24`), a NPC z usługą `story`/`quests` wpada do niej zawsze (`:49-51`, `:74-85`). Wygląda jak quest do wzięcia.
8. **[mały] Cztery różne złota**: `#E8C25A` (znaki), `#F5C542` (kategoria mapy, `UiPalette.luau:322`), `#F5C842` wpisany w kod (`GuidePointerController.luau:43`), `Brass.Bright` (kotwica). To łamie zasadę jednej palety.
9. **[mały] Kotwica „użyj” za słaba**: 34 px, chowa się za terenem, gaśnie po 90 studach; nie ma jej na minimapie jako „E”.

## Propozycja

1. **Kształt = rodzaj, kolor = stan** (makieta): fabuła = złota tarcza z poświatą, poboczne = bursztynowe koło, powtarzalne (tablica, kontrakty, dzienne) = błękitny żeton. „W toku” = pusty szary kontur tego samego kształtu. Szary = za niski poziom, mniejszy, tylko z bliska. Fabuła nigdy nie szarzeje.
2. **Jeden symbol nad NPC**: osobny Billboard (nie tekst w tabliczce), który przy znaczniku chowa ikonę usługi. Zasięg wg rodzaju: 120/90/70/30 studów. Rozmiar w studach z minimum 28 px, więc na 40 studach jest czytelny. „+2”, gdy NPC ma więcej questów.
3. **`NpcMarks.allKinds`** zwraca `{mark, kind}` (story/side/repeat). Stare `all` zostaje dla testów. Jedna tabela stylu `Logic/QuestMarkStyle` dla tabliczek, mapy, minimapy i wpisu w tropicielu (ten sam znacznik kategorii co w `QuestCard`).
4. **Romb celu na każdym poziomie** dla śledzonego questa (romb + metry + strzałka na krawędzi ekranu). Strzałka nad głową i jodełki do 15 poz., potem na żądanie. Ustawienie „Prowadzenie: pełne / romb / wył.”.
5. **Jeden system prowadzenia**: jodełki GuidePointer idą po ścieżce z `NavController`/`NavPath` (drogą, mostem, przez przełęcz), a nie na przełaj. Jedna wizualna mowa dla samouczka, fabuły i „Idź do”.
6. **Strefa celu zamiast punktu**: dla „zabij/zbierz/zdobądź” kreskowany złoty kontur obszaru na minimapie i mapie, z etykietą „Wilki 3/8”. Pozostałe strefy przygaszone. W strefie romb gaśnie, pod minimapą pojawia się „W strefie: Wilki 3/8”, a potwory liczone do questa mają mały złoty ✦ na tabliczce.
7. **Minimapa**: strzałka na krawędzi z metrami także dla celu questa. Najwyżej 1 cel śledzony + 2 przypięte (przygaszone).
8. **Kotwica** = romb z „E”, AlwaysOnTop, do 60 studów, na minimapie mała kropka. Efekty scen wyjąć z `QuestAnchorController` do `Vfx/QuestScenes/` (kontroler zostaje ~250 linii).
9. **Jedno złoto** `UiPalette.mark.story` używane wszędzie (w tym GuidePointer). Kategoria „quest” na mapie tylko wtedy, gdy NPC ma znacznik.

## Szybkie wygrane (<1 h) vs Duże zmiany

- Szybkie: przekazać `class` w `QuestText.marker` i liczyć `all` raz na odświeżenie (pkt 6 Problemów); `npcCategory` bez wpadania `story` w „quest” (7); stała `GOLD` z UiPalette (8); strzałka krawędziowa dla `questStar` (wzór `navArrow`); kotwica AlwaysOnTop + 44 px; ukryć ikonę usługi, gdy jest znacznik.
- Duże: rodzaje znaczników (1–3, grafiki od grafik-2d: 3 kształty × 4 stany); romb na każdym poziomie i ustawienie (4); jodełki po ścieżce (5); strefy celu (6); podział `QuestAnchorController`.

## Otwarty świat

- `MapRoute.nextExit` (portale) w GuidePointer, Minimap i NavController trzeba zastąpić trasą po drogach przez przełęcze (PLAN §5). Do tego czasu **nie rozwijać** prowadzenia „do portalu”.
- Romb na przełęczy z podpisem „przez Wilczy Wąwóz”; strefy celu z `Data/World`, a nie z offsetu mapy.
- Zablokować teraz: współrzędne celów jako „kraina + punkt” (już tak jest), bez nowych celów typu „wejdź na mapę X” przez portal.
- Minimapa przy granicy krainy pokazuje cele sąsiada (`location.map` ustawiany przez `RegionWatcher`).

## Ryzyka i testy

- `tests/npcmarks.spec.luau` (17 przypadków na `Mark` jako tekst, dlatego nowa funkcja obok), `storyguide.spec`, `guidepointer.spec`, `mapmarkers.spec`, `maproute.spec`, `navpath.spec`, `uipalette.spec` (kontrast nowych kolorów na żelazie), `glyphs.spec` (kształty jako obraz lub Frame, nie glif), `hudzones.spec`/`phonehud.spec` (napis „W strefie”).
- Wydajność: Billboardy ze skalą w studach przy ~40 NPC w mieście; ścieżka liczona co 2 s (`Config.Nav.recompute`), a nie na każdą klatkę.
- Błękit powtarzalnych nie może się mylić z drużyną (`party`) na minimapie, więc trzeba to sprawdzić na zrzucie.

## Pytania do właściciela

1. Strzałka nad głową po 15. poziomie: domyślnie tylko romb? **Rekomendacja: tak**, pełne prowadzenie w ustawieniach.
2. Kontrakty i dzienne na błękitno zamiast na złoto? **Rekomendacja: tak**, złoto zostaje tylko dla historii i pobocznych.
