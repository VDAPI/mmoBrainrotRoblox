# Fabuła główna 1–100: audyt (questy.fabula, dyrektor-swiat + pisarz, R01)

## Jak jest teraz
- **70 questów** w `src/shared/Data/Quests/Main.luau` (q() od :139 do :1376), 5 rozdziałów (`CHAPTERS` :1460): I Łąki 1–20 (19 questów), II Bór 20–45 (17), III Pustkowia 45–70 (15), IV Szczyty 70–97 + finał 98–100 (19). Zarys i tło: `docs/FABULA.md` §1 (Vaelgrath, Cierń Vaela, 3 pieczęcie, Brat Ilvar).
- **Cele (70 questów):** kill w 51, reach 22, use (przytrzymaj 3–5 s) 22, talk 20, collect 12, escort 6, deliver 5, gather 4, boss 4. Czysto „zabij” tylko 5. Odpowiedzi w dialogach są w 40 questach, ale tylko jako smak, podpowiedź albo prezent (`Types.luau:73-77`).
- **40 scenek** (`Data/Cutscenes.luau`, 6 kart rozdziałów), towarzysze w 10 questach (`companion`). Teksty mają strony p1..pN i są dobre: krótkie, poważne, z własnym głosem (np. `pl.luau:6785-6811`).
- **Kto daje questy:** zwiadowcy krain dają 49 z 70 (Halvar 15, Borin 12, Mira 11, Kesra 11), kapitan 13.
- **Tempo** (`docs/BALANS.md:12156-12201`, model okna): 1→20 trwa 2,5 h, 20→45 13,5 h, 45→70 24,5 h, 70→100 38 h. Przerwa poziomów między questami to najwyżej 3 (69→72), `LEVEL_SLACK = 2` (`Main.luau:1504`).

## Problemy
1. **[duży] Fabuła rzednie z każdym rozdziałem.** W rozdziale I quest wypada co ok. 8 min, w IV mniej więcej co 2 h gry (19 questów na 38 h). Liczba poziomów wygląda dobrze, ale liczy się czas. Na 70+ gracz przez godzinę i dłużej bije potwory bez żadnej opowieści.
2. **[duży] Ilvar nie ma walki.** Przeciwnik całej gry ginie, kiedy gracz przytrzyma klawisz przez 5 s, po zabiciu 16 zwykłych potworów (`voiceOfWinter`, `Main.luau:1352-1356`). W `Data/Bosses.luau` nie ma Ilvara. Ostatni prawdziwy szczyt to smok na 97, potem napięcie siada.
3. **[duży] Epilog za ścianą poziomu.** `firstSpring` wymaga poziomu 100 (`Main.luau:1384`). Po wbiciu Ciernia gracz musi jeszcze zdobyć cały poziom (ok. 1,5 h), zanim zobaczy zakończenie.
4. **[duży] Bohaterowie są wymienni.** Mira daje 11 questów, a z imienia pada w 8 linijkach (`pl.luau:2079, 5693, 5712…`). Po poziomie 16 znika i wraca tylko jako postać w scence `eveOfBattle`. Czterech zwiadowców to cztery takie same skrzynki z questami, żaden nie ma własnej historii.
5. **[średni] Cierń, nagroda całej opowieści, nigdy nie trafia do rąk gracza.** Pojawia się tylko jako prop w scenkach (`Util/StoryProps.luau`). Nagrody kluczowych questów są nijakie: plecak, błogosławieństwo, kamień (`Main.luau:420, 572, 985`). Za finał jest tytuł i skórka wierzchowca (:1387).
6. **[średni] Te same schematy kroków.** „Wejdź do jaskini i zabij N elit” powtarza się 10 razy (mosshollow, barrow, crypt, mineDepths, wyvernLair, deepforge, iceGrotto, frozenHold, glacier, warrenCharms), a „przytrzymaj 3 s przy kotwicy” 22 razy. Nie ma obrony, śledzenia, zagadki ani wyboru, który coś zmienia.
7. **[średni] Bossowie fabuły co 25 poziomów** (18, 43, 68, 97). W środku rozdziału nie ma żadnego wyzwania, które by się pamiętało.
8. **[mały] EXP questów bez logiki dla gracza.** Waga `houseOfVael` to 9,45 (:518), a krypty z elitami 0,6 (:635). Rozmowa płaci 16 razy więcej niż loch.
9. **[mały] Stare questy mówią językiem gry,** np. `giants`: „ulepsz broń do +5, będzie potrzebna” (`pl.luau:2259`).

## Propozycja
1. **Łuk Miry przez całą grę.** Mira to ostatnia krew rodu Vael (pieczęć Krwi), choć sama o tym nie wie. Ilvar szuka jej od rozdziału II, w III Mirę porywają, w IV gracz ją odbija i to ona niesie chorągiew w finale. Gracz ma wtedy osobisty powód i jeden zwrot na rozdział.
2. **Walka z Ilvarem w Kręgu Obrzędu (99) w 3 fazach:** głos (cisza i przywołania), mróz (zamrożone pole areny), posąg (gracz musi wbić Cierń w odpowiednim momencie). Zostaje rytuał z kotwicą, ale jako ostatni cios, a nie cała walka.
3. **Epilog bez ściany:** `firstSpring` kończy się na wbiciu Ciernia i scenie w mieście. Poziom 100 osobno, jako „Koniec i początek” (odblokowanie gry po fabule).
4. **„Mostki” na 45–100:** co 2 poziomy krótki quest fabularny z gońcem, listem albo wizją Ilvara, w miejscu, gdzie gracz i tak poluje (pole `area`). Cel: najwyżej ok. 45 min gry bez fabuły.
5. **Mini-bossowie w środku rozdziałów** (np. Herszt Bandytów 10, Odstępca-kapłan 31, Wywerna-matka 59, Rycerz-Komtur 88) z istniejących modeli i większymi liczbami.
6. **Cierń jako żywa nagroda:** okno „Cierń Vaela” z 3 gniazdami (drzewce 28, grot 69, przysięga 90). Po każdym gnieździe Cierń zmienia wygląd jako skórka broni/pleców, bez wpływu na walkę. Na koniec gracz dostaje świecący wariant.
7. **Nowe rodzaje kroków (po 1–2 na rozdział):** obrona (fale, 2 min), śledzenie kultysty (trzeba trzymać się w zasięgu), zagadka (dzwony / runy w kolejności), wybór z konsekwencją (np. ocal jeńców albo goń kuriera, inna nagroda i inna linijka później).
8. **Każdy zwiadowca dostaje jedną osobistą sprawę** (Borin: syn Radomira, Kesra: dług u orków, Halvar: brat w zakonie) i jedną scenkę, w której mówi o sobie.
9. **Wagi EXP po wysiłku:** loch ≥ rozmowa. To zadanie dla balansisty, przy tym samym `TARGET.main`.

## Szybkie wygrane vs Duże zmiany
**Szybkie (<1 h każda):** usunąć `level 100` z `firstSpring` (+ test); przepisać `.text` 5 starych questów językiem świata; dodać imię Miry do 6–8 barków i stron w rozdz. I; podnieść wagi `crypt`/`glacier`; dopisać Mirę do linii `eveOfBattle`.
**Duże:** łuk Miry (ok. 8 nowych questów i scenek), boss Ilvar (dane bossa, arena, scenki), mostki 45–100 (ok. 15 questów), okno Ciernia i skórki, nowe typy kroków (`QuestLogic` + serwer), mini-bossowie.

## Otwarty świat
- `portal` (`Main.luau:169-178`, tekst `pl.luau:2181`) zakłada portal. Trzeba go przerobić na „wyjdź bramą”.
- Na sztywno wpisane współrzędne: 7 celów `reach` z x/z, 14 `Talk.hint`, 6 tras eskorty, 10 startów towarzyszy. Wszystkie przesuną się w S2/S4. **Przed S2 zablokować:** współrzędne fabuły biorą się z nazwanych miejsc w `Areas` (`SITES`/kotwice), a nie z liczb w `Main.luau`.
- Zamknięcia rozdziałów w mieście (`queensLegacy`, `coldFire`, `eveOfBattle` → droga na Szczyty) oznaczają długi marsz. Trzeba wóz albo kamień powrotu w nagrodzie, albo Aldric przychodzi na posterunek.
- Przełęcze (Wilczy Wąwóz 20, Popielne Schody 70) to dobre miejsca na karty rozdziałów zamiast obecnego „wejdź na mapę”.

## Ryzyka i testy
- `tests/story.spec.luau`: `LEGACY_ORDER`, `EXPECTED_INSERTS`, łańcuch daje→oddaje, „poziomy nie spadają”, kolejność scenek, reguła EXP. Każda wstawka wymaga wpisu, bez migracji (`StoryProgress`).
- `quest.spec`, `questpath.spec`, `storyguide.spec`, `npcmarks.spec`, `dialogue.spec`, `tutorial.spec`, `onboarding.spec`, `frostpeak.spec`, `wikidump.spec`, `balancemodel.spec` / `tests/Balance.luau` (tempo), `lune run tools/quest_budget.luau`.
- Questy 1–19 są zamrożone od S91 (`ALLOWED_1_20_DIFFS`). Łuk Miry w rozdziale I oznacza wpisy do księgi balansu.

## Pytania do właściciela
1. Czy Mira może być ostatnią z rodu Vael i porwaną w rozdz. III? **Rekomendacja: tak.** To daje fabule serce i ciągłość.
2. Walka z Ilvarem jako boss w 3 fazach zamiast samego rytuału? **Rekomendacja: tak**, na tych samych zasadach co inni bossowie.
3. Zakończenie bez wymogu poziomu 100? **Rekomendacja: tak**, poziom 100 jako osobna nagroda.
