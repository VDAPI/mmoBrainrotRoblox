# Questy „zabij X” i potwory pod questy (questy.zabij, R01)

Rola: dyrektor-gameplay + balansista + pisarz. Liczby: skrypt Lune na `Data/Quests`, `Data/Spawns`, `Logic/AreaSpawns.liveWeights` (stan `main` 2026-12-15). Nie powtarzam fabula/poboczne/powtarzalne/pierwsza-godzina; mini-bossowie Basior 7 / Herszt 12 / Grimrok 18 wg SPOJNE §9.

## Jak jest teraz

- **Kroki (fabuła + poboczne, 354)**: zabij/zbierz ze zwykłych 127 (36%), elity 32 (9%), użyj 68, droga 49, rozmowa 43, zbieractwo 15, boss 4. Do tego 99 kontraktów = 100% „zabij” (2246 zabójstw), dzienne/tygodniowe hunt/prey/elites.
- **Czas (szacunek: 15 s/zwykły, 35 s/elita, collect = n/szansa)**: zwykłe zabijanie to **64%** czasu questów fabuły i pobocznych (Łąki 67, Bór 65, Pustkowia 62, Szczyty 62%), elity 12%, wszystko inne 24%.
- **Zaliczenie** tylko dla zadającego najwięcej obrażeń + jego drużyny (`CombatService.luau:850-863`). Uderzenie jednego członka grupy ciągnie całą grupę, grupa wraca 18–28 s po śmierci **ostatniego** członka (`MonsterService.luau:4-5,528-530`, `AreaSpawns.luau:49`), elity 90–150 s (`:50`). Odrodzenie nie zależy od liczby graczy.
- Skład na żywo: generator × 1,6 grup (`AreaSpawns.luau:36`), członkowie losowani wg udziału gatunku z podłogą 50% równego udziału (`:41`, `:171-187`).
- **Siła**: zwykły potwór na poziomie gracza = 6–10 s bez umiejętności, zwykły sprzęt (`BALANS.md:6509-6534`). Z umiejętnościami Wojownik 15 ma 200 DPS na 1 cel, potwór L15 ma 953 HP → ok. 5 s; potwór 4 poz. niżej ok. 3 s, z heroicznym sprzętem (+25% mocy, `BALANS.md:6646`) 2–3 ciosy. Elita: 20–35 s, 60–90% HP (`Combat.luau:142`, `BALANS.md:6600`).

## Problemy

1. **[duży] „Zabij 12” to naprawdę „zabij 40”.** Cel jest mniejszością w mieszanej strefie, a grupy trzeba czyścić całe. 60 ze 193 celów przypisanych do strefy ma udział < 40%. Przykłady (realne zabójstwa): `burntTemple` 12 impów → ~50 (`Main.luau:842`), `iceWatch` 12 rycerzy → ~44 (`Main.luau:1168-1176`), łańcuch karawan `ashRoad`+`side_ash_wagons`+`side_ash_mirror` 32 bazyliszki → ~130 (`Side.luau:1542,1577`), `side_ash_lookout` 10 wywern → ~48 (`Side.luau:1414`). Licznik rośnie co 3–4 zabójstwa: to „potworów jest za mało”.
2. **[duży] Za mało celów naraz.** Średnio quest każe zabić 0,9× (Łąki) do 1,7× (Szczyty) tyle, ile celów żyje w strefie; najgorsze 2,5–3,4× (bazyliszki 3,5 żywych na 10–12, `iceWatch` 4,8 na 12). Dwóch obcych graczy dzieli tę pulę i podbiera sobie zabójstwa (zaliczenie dla jednego).
3. **[duży] Cele za słabe.** W paśmie 70+ średni poziom celu jest **poniżej** poziomu questa w 36 z 75 kroków (np. `side_fp_warhorn` −8, `side_fp_boulders` −4,5, `side_ash_wards` −5). Do tego cele to zwykłe potwory (87% kroków walki), które z umiejętnościami padają w 2–3 ciosy.
4. **[średni] Ten sam potwór w kółko.** goblinScout w 11 krokach, frostGiant 10, bazyliszek/rycerz/smoczy pomiot 8–9 (z kontraktami). Questy różnią się tekstem, nie walką.
5. **[średni] Brak zadań grupowych w świecie.** Elity są tylko w jaskiniach i kryjówkach (2 grupy na gatunek, `inArea` 3–4 sztuki), więc „4 elity” przy 3 żyjących to czekanie 90–150 s. Wydarzenie z populacją na gracza (Inwazja, `WorldEvents.luau:67-69`) istnieje, ale questy go nie używają.
6. **[mały] Kruchość danych.** W wygenerowanym składzie Iglicy Wyrma nie ma ani jednego wyrma lodowego; 4 questy (`wyrmSpire`, `voiceOfWinter`, `side_fp_treatise`, `side_fp_bonetrail`) żyją tylko dzięki podłodze 20%.

## Propozycja

1. **Nowe typy celów** (dane w `Types.Objective` + czysta `Logic/QuestSpawns`, serwer na `MonsterService.spawnGroup` i strefie z Inwazji):
   - **Zasadzka**: dojście/eskorta do punktu, 2 fale z obu stron drogi.
   - **Obrona miejsca**: utrzymaj krąg (brama, wóz) przez 3 fale albo 90 s; obiekt ma HP.
   - **Przywódca stada** (PLAN §10: wataha z przewodnikiem, herszt przy łupach): elita z imieniem + 3–4 obstawy; po jego śmierci stado ucieka.
   - **Tropienie**: 3 ślady (użyj, 2 s), każdy wskazuje kolejny z 3 losowych punktów, na końcu legowisko.
   - **Zbieranie z mechaniką**: kotwica budzi strażnika, którego trzeba zbić w 40 s.
   - **Mini-boss**: 1 cel z zapowiedziami ataków (SPOJNE §9 + po 1–2 na rozdział z fabula.md).
   - **Wydarzenie questowe**: lokalna mini-Inwazja na 3–5 min.
2. **Reguła udziału**: zwykłe „zabij N” najwyżej 1 krok na quest i ≤ 30% kroków / ≤ 40% czasu rozdziału; co 3. quest ma nowy typ.
3. **Reguła poziomu**: potwory questowe = poziom questa +1..+3 albo elita (+2); średnia nigdy poniżej poziomu questa.
4. **Reguła liczby**: w strefie celu żywych sztuk ≥ 1,5×N i udział ≥ 40%, inaczej quest dostaje własną populację; N zwykłych ≤ 8 (dziś do 20).
5. **Kilku graczy**: populacja questowa = 6 + 3 na gracza w promieniu (max 18), odnawiana co 3 s; zabicie zalicza się każdemu, kto zadał ≥ 10% obrażeń, nie tylko liderowi. Zwykłe grupy: odrodzenie × 1/(1 + 0,25 × (gracze − 1)).
6. **Collect bez ukrytego grindu**: szansa ≥ 0,6 albo gwarancja co 3. potwora.
7. **Tracker pokazuje pulę**: „Bazyliszki 3/12 · w strefie 4”.
8. **Pięć przeróbek** (tabela na makiecie `img/zabij.png`): `banditRoad` → zasadzka na wóz; `golems` → rdzenie budzą strażników; `iceWatch` → obrona Strażnicy z Komturem; `side_ash_mirror` → tropienie i Bazyliszek-Matka z tarczą-lustrem; `side_fp_stampede` → Stary Byk i poganiacze (wybór „oszczędź” zostaje).

## Szybkie wygrane vs Duże zmiany

Szybkie (< 1 h każda): lista kontrolna `tools/` licząca N/żywe i N/udział dla każdego celu (z tego audytu); N zwykłych ≤ 8 i szansa collect ≥ 0,6 w 15 najgorszych krokach; wyrm lodowy jako gatunek główny jednej grupy Iglicy; skrócenie odrodzenia przy wielu graczach (`MonsterService.luau:528`).
Duże: `Logic/QuestSpawns` + 7 typów celów, zaliczenie za udział, przeróbka ok. 25 questów (5 na rozdział + łańcuchy karawan), test dostępności.

## Otwarty świat

- 193 cele mają `area`: po przebudowie krain (PLAN §11: grupy 4–8, watahy, patrole) udziały się zmienią. Zanim S4 przepisze `kinds`/`groups`, wpiąć test dostępności (reguła 4), żeby nowy skład nie zabił questów.
- Wataha z przewodnikiem i herszt w obozie z §10 to gotowi „przywódcy stada”: projektować je razem z typem celu.
- Zasadzki questowe i drogowe (otwarty-swiat.md #8) mają jedną technikę: strefa z populacją.

## Ryzyka i testy

- Testy: `quest.spec`, `story.spec`, `sidequests.spec` (109/34), `questbudget.spec` (wagi EXP przy dłuższych/krótszych krokach), `contracts.spec`, `prey.spec`, `areaspawns.spec`, `spawnroll.spec`, `respawn.spec`, `worldevents.spec`, `balance.spec` (elity 20–35 s), `storyguide.spec`, `questpath.spec` (punkt prowadzenia dla nowych typów).
- Ryzyko: populacje questowe obciążają serwer (pomiar z `dyrektor-tech`); zaliczenie za udział nie może pozwolić „dotknąć i odejść” (próg 10% + bycie w promieniu).

## Pytania do właściciela

1. Potwory questowe wspólne dla wszystkich w pobliżu czy tylko dla gracza i drużyny? Rekomendacja: wspólne, skalowane, zaliczane każdemu, kto pomógł (gracze sobie pomagają zamiast się podkradać).
2. Czy przerabiamy też kontrakty łowieckie (dziś 10–60 zwykłych)? Rekomendacja: co 10. kontrakt = przywódca stada, reszta bez zmian w tej fazie.
