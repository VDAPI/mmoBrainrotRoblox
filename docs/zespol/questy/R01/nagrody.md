# Nagrody z questów i tempo EXP (questy.nagrody, R01, v1)

Autor: balansista + dyrektor-gameplay. Liczby z `lune run tools/quest_budget.luau report` i modelu `Balance.extrasExpPerHour` (profil 2 h/dzień), stan `main` 2026-12-15.

## Jak jest teraz

- **Liczba zadań:** 70 questów fabuły (L1–100, 5 rozdziałów), 109 pobocznych w 34 łukach, 4 bossowe, 99 łowieckich (po jednym na poziom), dzienne 4/dzień, tygodniowe 3 + zlecenie na bossa (`Daily.luau:179`, `Weekly.luau:4`).
- **Budżet EXP:** `TARGET` = łowieckie 12%, fabuła 10%, poboczne 6%, bossowe 2% (ok. 30%) (`Data/QuestBudget.luau:26`). Dzienne i tygodniowe są **poza budżetem**. `MONSTER_EXP_MUL` wyrównuje EXP z potworów tak, żeby godziny bicia zostały jak w S94 (`QuestBudget.luau:11-21`). Audyt T-QB1…7: wszystko OK, poza wierszami „raport” dla 1–19.
- **Udział źródeł EXP (gracz robi wszystko, 2 h/dzień):**

| pasmo | fabuła | poboczne | bossowe | łowieckie | dzienne+tyg. | potwory |
|---|--:|--:|--:|--:|--:|--:|
| 1–19 | 42 | 40 | 2 | 12 | 1 | 4 |
| 20–44 | 10 | 6 | 2 | 12 | 16 | 54 |
| 45–69 | 9 | 6 | 2 | 12 | 23 | 48 |
| 70–99 | 10 | 6 | 2 | 12 | 27 | 43 |

  Przy 1 h/dzień dzienne+tygodniowe dają 25% (20–44) do 38% (70–99). Udział zadań na poziom: L4–19 ok. 95%, L21 48%, L27 34%, L40 22%.
- **Dzienne:** 4 × 9% poziomu + premia 5–11% = ok. 45% poziomu dziennie (`Daily.luau:145`, `BALANS.md:8972`). Tygodniowe: 3 × 25% + 20% + boss 50% = ok. 1,45 poziomu na tydzień (`Weekly.luau:120,127,150`).
- **Co dają questy poza EXP/złotem:** fabuła: 45/70 z przedmiotem, ale tylko mikstury, błogosławieństwa, kamienie, 7 plecaków; **0 przedmiotów do założenia**, 0 wyborów (`Main.luau:146-1377`). Poboczne: wybór 1 z 3 przedmiotów heroicznych tylko na końcu łuku (33 z 109), reszta (76) tylko EXP+złoto (`Side.luau:160`, `Config.luau:589-593`). Wierzchowiec 1, wyglądy 2 (+2 w fabule, 1 tytuł w łowieckich `Contracts.luau:1001`). Tytuły z fabuły: 3 (`Titles.luau:50-67`).
- **Pokazanie:** `QuestRewards.luau` pokazuje „14 858 EXP”, złoto, sloty przedmiotów i tekst „heroiczny przedmiot do wyboru” ze znakiem „?” (`QuestRewards.luau:116-166`); przedmioty wyboru losują się dopiero po wykonaniu (`SideQuestService.luau:130`). Oddanie = toast 5 s „Zadanie ukończone” + dźwięk (`QuestController.luau:406-413`), także przy finale Vaelgratha (371 503 EXP + wygląd wierzchowca).
- **Złoto:** w 1–19 questy dają ok. 74% złota (18,9 tys. wobec 6,5 tys. z zabić i dropu, `BALANS.md:6710-6735`); od 20 ok. 1,5 tys. na poziom wobec 7–15 tys./h z bicia (`BALANS.md:9017-9028`).

## Problemy

1. **[duży] Klif na 20. poziomie.** Łąki płacą prawie wyłącznie zadaniami, Bór nagle w połowie potworami (95% → 48% → 22%). Gracz uczy się, że „EXP = questy”, a po przełęczy czuje ścianę grindu. `MONSTER_EXP_MUL` 1,231 na L20 to łata, nie płynne przejście (`QuestBudget.luau:13`).
2. **[duży] Dzienne ważniejsze od fabuły.** Od 45. poziomu obowiązki dzienne dają 2–3× więcej EXP niż cała fabuła i nie są wyrównane w `MONSTER_EXP_MUL`. Opowieść jest „bonusem”, a codzienna lista jest głównym paliwem.
3. **[duży] Brak momentu „wow”.** Koniec rozdziału, zabicie Morvane czy Vaelgratha kończy ten sam 5-sekundowy toast co „porozmawiaj z kowalem” (`QuestController.luau:413`).
4. **[duży] Fabuła nie daje sprzętu.** 70 questów, zero rzeczy do założenia; najlepsze nagrody (heroiki) są tylko na końcach łuków pobocznych.
5. **[średni] Wybór „w ciemno”.** „?” + tekst; gracz nie wie, czy to broń jego klasy i czy jest lepsza niż jego (`QuestRewards.luau:151-166`).
6. **[średni] EXP jako gołe liczby.** „66 499 EXP” nic nie mówi; gracz myśli w pasku poziomu.
7. **[średni] 76 pobocznych bez niczego do zapamiętania.** Kolekcja łuków krainy nie daje tytułu ani wyglądu.
8. **[mały] Rozrzut EXP w fabule.** `crypt` L37 daje 1 145 EXP (ok. 7% poziomu), sąsiedzi 6–10 tys.; `frostRuins` L7 83 EXP (`Main.luau:246,626`).
9. **[mały] Model godzin nie liczy czasu na same questy** (`QuestBudgetGen.luau:502`: „all quests 0,5 h” dla 1→20 to tylko bicie).

## Propozycja

1. **Wygładzić klif:** udział zadań 1–19 z ok. 95% do ok. 75% (mniej EXP w pobocznych Łąk), pierwsze łuki Boru (L20–28) dostają tę część; potwory w Łąkach ok. 20%, żeby walka od początku „płaciła”.
2. **Fabuła = główne źródło poza biciem:** `TARGET.main` 10% → 14%, poboczne 6% → 8%, bossowe 2% → 3%, łowieckie 12% → 10%.
3. **Dzienne do budżetu:** jedno zlecenie 9% → 6%, tygodniowe 25% → 20%; zostaje liczba 4/dzień (decyzja właściciela S159). Generator liczy dzienne w `MONSTER_EXP_MUL` przy profilu 2 h/dzień.
4. **Drabina nagród fabuły:** co 4–5 questów przedmiot klasy do wyboru (Unikat), koniec rozdziału = heroik 1 z 3 + tytuł rozdziału („Pogromca Morvane”).
5. **Okno oddania zamiast toastu** (drewno): pasek poziomu napełnia się, przedmioty wlatują do slotów, wybór 1 z 3 z porównaniem ▲/▼ do założonego. Na końcu rozdziału pełna karta z tytułem, muzyką i podglądem wyglądu.
6. **Podgląd wyboru od przyjęcia:** losowanie przy przyjęciu (ziarno questa), w oknie questa 3 ikony z (i).
7. **EXP jako % paska:** na wierzchu „+45% poziomu”, liczba pod (i).
8. **Kronika krainy:** komplet łuków pobocznych krainy = tytuł krainy + wygląd latarni/peleryny (konto).
9. **Odkrycia (otwarty świat):** pierwsza przełęcz, wioska, punkt widokowy = mała porcja EXP (razem ok. 3% pasma) + wpis w kronice.
10. **Model:** czas wykonania questów i odkryć w godzinach pasma; wiersz audytu „najmniejsza nagroda fabuły ≥ 15% poziomu”.

## Szybkie wygrane vs Duże zmiany

- **Szybkie (<1 h każda):** „+X% poziomu” w `QuestRewards`; lista nagród w toście `QuestCompleted`; tytuły rozdziałów I–IV w `Titles` (`mainDone`, jak `sentinel`); podniesienie `crypt`/`frostRuins` wagą.
- **Duże:** okno oddania + karta rozdziału; drabina przedmiotów fabuły; nowy `TARGET` z dziennymi w generatorze (ponowne `quest_budget.luau` + powody w `balance_reasons`); Kronika krainy; podgląd wyboru przy przyjęciu.

## Otwarty świat

- Krainy 3–7× większe: dojścia wydłużają czas questów. Przed S2 zamrozić `TARGET` i dodać czas drogi do modelu.
- Przełęcze L20/45/70 to naturalne miejsca na moment „wow” (pierwsze przejście = odkrycie + wpis w kronice).
- Kroki „wejdź na mapę” zamienią się na „wejdź w granicę krainy”; nagrody bez zmian, ale łowieckie (`map`, `area`) trzeba przypiąć do nowych łowisk.
- Nie ruszać nagród łowieckich ani EXP odkryć, zanim S2 nie ustali posterunków.

## Ryzyka i testy

- Zmiana `TARGET` przesuwa całe `MONSTER_EXP_MUL`: `tests/questbudget.spec.luau`, `tests/balance1_20.spec.luau` (fixture), `tests/balancemodel.spec.luau`. `tests/fixtures/quest_budget_base.json` się nie zmienia (baza S94).
- Dzienne/tygodniowe: `tests/dailies.spec.luau`, T-EC3 (dodatki ≤ 35% dochodu).
- Fabuła i poboczne: `tests/story.spec.luau`, `tests/sidequests.spec.luau`, `tests/quest.spec.luau`, `tests/questcategories.spec.luau`, `tests/onboarding.spec.luau`, `tests/contracts.spec.luau`, `tests/titles.spec.luau`, `tests/TextScan.luau` (nowe klucze pl/en).
- Ryzyko: przedmioty z fabuły zbiją wartość dropu i ulepszania; heroik tylko na końcu rozdziału, reszta Unikat na poziomie questa.

## Pytania do właściciela

1. Czy dzienne mają dawać mniej EXP (9% → 6% na zlecenie)? Rekomendacja: tak, fabuła ma być głównym źródłem poza walką.
2. Czy koniec rozdziału może zatrzymać grę na pełnoekranową kartę (ok. 5 s, da się pominąć)? Rekomendacja: tak.
3. Czy tytuły rozdziałów i Kronika krainy mają być na konto czy na postać? Rekomendacja: tytuły na postać, wygląd z Kroniki na konto.
