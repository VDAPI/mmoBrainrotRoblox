# Questy powtarzalne: dzienne, tygodniowe, zlecenia łowieckie, tablica (audyt R01)

Rola: dyrektor-gameplay + projektant-ui. Makieta: `img/powtarzalne.png`.

## Jak jest teraz

- **Dzienne**: 4 na dzień UTC (`Data/Quests/Daily.luau:179`), 12 szablonów w 4 grupach: walka 5 (hunt, prey, elites, boss, event), zbieranie 3, kowal 2, społeczne 2 (`Daily.luau:26-135`). Pierwsze z „walki”, drugie ze „zbierania”, reszta losowo z wagami (`:199`). 1 darmowa zamiana (`:200`). Nagroda każdego zlecenia jednakowa: 9% EXP poziomu, 40+20×L złota, 2 pyły (`:145-154`).
- **Premia za komplet** z ostatnim odbiorem: EXP 4%+1%/dzień serii, 2 błogosławieństwa, ◆ 2 (+1 od 5. dnia) raz na konto (`Daily.luau:159-177`). Seria kontowa, limit 7 dni, dzień przerwy = od 1 (`Logic/Dailies.luau:47-56`). Osobna 7-dniowa seria logowania (DESIGN §20a).
- **Tygodniowe**: 3 z 10 szablonów + zlecenie na bossa (2 wygrane) poza kompletem (`Weekly.luau:20-96,140,170`); komplet: 20% EXP, ◆ 8 (`:127`).
- **Łowy (prey)**: „zabij N jednego gatunku na expowisku” w dziennych i tygodniowych (`Logic/Prey.luau:76-81`), liczba skalowana udziałem gatunku.
- **Zlecenia łowieckie**: 99 jednorazowych, po jednym na poziom (`Data/Quests/Contracts.luau:11,62-1003`), wszystkie naraz aktywne, 1 zabicie liczy się do każdego pasującego (`Logic/Contracts.luau:2-4`). Płacą Znakami Łowcy, jedyne źródło Znaków (`Data/HuntShop.luau:2-3`).
- **Odbiór** dziennych/tygodniowych tylko przy tablicy w mieście (`QuestService.luau:614-616`, `Data/Npcs.luau:205-209`); łowieckie też u Łowczego i zwiadowcy krainy (`Logic/Contracts.luau:219-229`).
- **Tablica** (`UI/Screens/QuestBoard.luau`): zakładki Dzień/Tydzień, nad obiema sekcja łowiecka (`:72,544`), linia stanu „2/4 · czas · Seria · Zamiana” (`:608-619`), karta premii pod kartami (`:474,507`). Karta 110/92 px, na telefonie widać 2 (`Logic/WorldLayout.luau:266`).
- Pełny dzień ≈ 0,41-0,47 poziomu EXP (`docs/BALANS.md:1089`). Szacunek czasu (L30, ok. 12-15 s/zabicie): 20-30 min, ale z „event” lub „boss” 40-90 min.

## Problemy

1. **[duży] Zlecenie „wydarzenie świata” to czekanie do godziny.** Wydarzenie startuje co ~60 min ±10 na serwer, w krainie z graczami, niekoniecznie Twojej (`Data/WorldEvents.luau:27-29,34`). W grupie „walka” (`Daily.luau:65-72`), więc często trafia w gwarantowany slot. Gracz z 20 min nie domknie kompletu, a seria pęka.
2. **[duży] Nagroda nie zależy od wysiłku.** 5 ryb = wygrany loch z bossem = 9% EXP (`Daily.luau:148-154`). Zamiana zawsze idzie na trudne, karty pokazują 4 identyczne wiersze nagród (szum).
3. **[duży] Seria karze, a po 7. dniu nie rośnie.** Jeden dzień przerwy zeruje (`Dailies.luau:47-51`), limit 7 (`Daily.luau:166`), różnica to +1% EXP/dzień i 1 ◆. Brak powodu, by wracać 20. dnia; utrata 30-dniowej serii zniechęca. Dwie serie (komplet i logowanie) z innymi zasadami mylą.
4. **[duży] Odbiór tylko w mieście.** W otwartym świecie (4,5× teren, `swiat/PLAN.md` §2) powrót do tablicy po każde 9% to marsz bez sensu; tropiciel każe „Odbierz na tablicy” (`pl.luau:2110`).
5. **[średni] Trzy systemy „zabij X” bez spięcia.** Dzień często ma 2-3 cele walki (wagi `Daily.luau:31,42,69`), prey losuje inne expowisko niż aktywne zlecenie łowieckie (`Prey.luau:77`). Gracz biega w 3 miejsca zamiast jednego, a tablica nie mówi, gdzie zrobić najwięcej naraz.
6. **[średni] Po 99. zleceniu Znaki znikają.** Sklep Łowczego martwieje dla 100 poziomu, dokładnie wtedy, gdy pętla dzienna jest najważniejsza.
7. **[średni] Czytelność tablicy.** Sekcja łowiecka nad obiema zakładkami spycha karty dnia (na telefonie zwinięta, ale zabiera nagłówek, `QuestBoard.luau:96-103`); premia (główny magnes) jest na dole, pod kartami; tytuły ogólne („Łowy na zwierzynę” także dla kultystów, „Elity II”, `pl.luau:2156,5097`), cel dopiero w wierszu.
8. **[mały] Nazwy.** „Zlecenia dnia” vs „Zlecenia łowieckie” vs „Zlecenie na bossa”: jedno słowo na trzy różne rzeczy (UI-ZASADY §3 sam to zostawia otwarte).
9. **[mały] Ilości liczone przy losowaniu**, nagroda przy odbiorze (`QuestService.luau:118,625`): po awansie w ciągu dnia gracz dostaje więcej za łatwiejsze; drobne, ale warto wiedzieć.

## Propozycja

1. **Tablica = 3 zakładki: Dziś / Tydzień / Łowy.** Licznik na zakładce (2/4, 1/3, ● gotowe). Łowieckie wychodzą spod dziennych.
2. **Cel w tytule karty**: „Wilki 12/12”, pod nim miejsce; ikona rodzaju. Jedna linia, reszta pod (i).
3. **Nagroda wg trudności**: 3 progi (●○○ 6%, ●●○ 9%, ●●● 12% EXP), średnia dnia bez zmian. Boss i elity ●●●, ryby ●○○.
4. **Zero czekania**: „event” wyjęty z gwarantowanego slotu i zastąpiony „weź udział LUB 3 elity w tej krainie”; to samo dla bossa („loch albo 8 elit”). Cel na dzień 20-30 min.
5. **Seria z ochroną**: 1 dzień ochrony zdobywany co 7 dni (max 2), przerwa bez ochrony = seria /2 zamiast 0. Progi 7/14/30/60 z kosmetykami (lampion łowcy, tytuł, peleryna). Połączyć z serią logowania w jedną „Serię”.
6. **Szlak dnia**: tablica wylicza expowisko, gdzie wypada najwięcej celów (dzienne + prey + aktywne łowieckie), z „Pokaż na mapie”. Prey losuje najpierw z tego samego terenu co najbliższe zlecenie łowieckie.
7. **Znaki Łowcy z dziennych i tygodniowych** (2-5 za kartę, 5 za skrzynię): sklep Łowczego żyje do 100 poziomu.
8. **Odbiór na każdej tablicy** w mieście i w posterunkach (Posterunek Wąwozu, Osada Leśna, Oaza Karawan, Obóz Traperów…). Opcjonalnie „Odbierz wszystkie” jednym klikiem.
9. **Skrzynia kompletu na górze prawej kolumny** z widocznym następnym progiem serii.
10. **Słownik**: „Ogłoszenia” (dzień/tydzień), „Zlecenia łowieckie” (99), „Łowy na bossa”; do potwierdzenia przez właściciela.

## Szybkie wygrane vs Duże zmiany

Szybkie (<1 h): wag „event” do 0 w slocie gwarantowanym (`Daily.SLOTS` kolejność); tytuły prey z gatunkiem zamiast „zwierzyny”; „Elity II” → „Elity jaskini”; karta premii nad kartami; jedna linia nagrody w karcie zamiast 4 slotów; Znaki za skrzynię kompletu.

Duże: progi trudności (Daily + tests/Balance), seria z ochroną i progami (`Logic/Dailies`, migracja konta), zakładka Łowy (`QuestBoard`, `WorldLayout.questBoard`), Szlak dnia (nowa czysta logika), tablice w posterunkach.

## Otwarty świat

- `Prey.REGION_MAPS` i `scout_{map}` zakładają mapę = krainę (`Prey.luau:18`, `Contracts.luau:224`): po złączeniu potrzebne id krainy, nie mapy. Zablokować zmianę `map` w `contracts_gen` do decyzji S1.
- Odbiór przy NPC „quests”: dodać tablice do każdego posterunku z planu (§2) zanim zniknie portal z bram.
- Generator łowieckich losuje expowisko; przy dalszych dojściach rotacja (`penalty.previous`) może kazać biegać przez pół krainy. Dodać karę za odległość od poprzedniego.

## Ryzyka i testy

- `tests/dailies.spec.luau` (losowanie, zamiana, seria, ◆ ≤ 29/tydz., EXP tygodnia ±10%): progi i ochrona serii zmienią asercje.
- `tests/prey.spec.luau`, `tests/contracts.spec.luau` (lista aktualna, rotacja, Znaki), `tests/huntshop.spec`, `tests/paywall.spec` (Znaki nigdy za walutę), `tests/questbudget.spec`, `tests/trackerfold.spec`, `tests/balance.spec` (T-EC3 złoto dodatków).
- Ryzyko: więcej Znaków = presja na ceny HuntShop; ochrona serii nie może być do kupienia za ◆ (pay2win odczucia).

## Pytania do właściciela

1. Jedna wspólna seria (komplet + logowanie)? Rekomendacja: tak, prostsze.
2. Nazwa dla dziennych/tygodniowych: „Ogłoszenia”? Rekomendacja: tak, „Zlecenia” zostają dla 99 łowieckich.
3. Przerwa w serii: połowa zamiast zera? Rekomendacja: tak, plus 1 dzień ochrony co tydzień.
