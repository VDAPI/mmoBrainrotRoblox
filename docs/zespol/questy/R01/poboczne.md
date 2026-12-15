# Questy poboczne: audyt R01 (dyrektor-swiat + pisarz)

## Jak jest teraz

- **109 questów w 34 łukach** (test pilnuje liczb: `tests/sidequests.spec.luau:78-79`, lista łuków `src/shared/Data/Quests/Side.luau:2128`). Każdy łuk = 2–5 questów, ostatni (★) z nagrodą końcową.
- Rozkład na krainy (liczone z danych):

| Kraina | Poziomy | Łuki | Questy | Questy / poziom | Z NPC z miasta |
|---|---|---|---|---|---|
| Łąki | 1–19 | 9 | 28 | 1,5 | 19 |
| Mroczny Bór | 20–44 | 9 (z Stajnią) | 30 | 1,2 | 12 |
| Spalone Pustkowia | 45–68 | 8 | 26 | 1,1 | 6 |
| Lodowe Szczyty | 70–99 | 8 | 25 | 0,8 | 2 |

- **Brak questów pobocznych** na poziomach 18, 28, 33, 35, 43, 55, 69, 72, 75, 81, 83, 88, 95, 98.
- **Kroki**: `kill` w 59/109 questów (6–15 sztuk, np. `Side.luau:226` 10 królików, `:314` 12 ropuch, `:463` 15 bandytów), `collect` z szansą dropu 0,35–0,5 w 36, `use` przy kotwicy (ok. 50 efektów FX, `Side.luau:59-112`) w ok. połowie, `deliver/reach/escort/fish/gather` reszta. Tylko „zabij N” bez niczego innego: 4 questy.
- **Mini-historie są i są dobre**: każdy łuk ma własnego NPC i wątek (wdowa Hanna i spalony młyn → księga Herszta, `Side.luau:406-421`; Wanda i brat-wilkołak „Przynieś mi jego latarnię. Nie jego.”, `pl.luau:6970`). Od Boru wybory w rozmowie (`choices`) w prawie każdym queście, `recall` (NPC pamięta odpowiedź), towarzysz w 8 questach. Brat Anzelm spina 9 questów w 4 krainach (od kapliczki do traktatu Vigdis, `Side.luau:2073`).
- **Nagrody**: EXP z budżetu pasma, od 20 poziomu łączne poboczne = **6%** EXP poziomu (`Data/QuestBudget.luau:26`), kontrakty 12%. Ostatni quest łuku = **losowa klasowa broń/zbroja z DevPreset**, rzadkość 3 (`Logic/SideQuests.luau:366-410`, `Config.luau:589-596`). Unikat tylko w 2 z 34 łuków (33 łuki kończą się losową zbroją): wierzchowiec + skórka (Stajnia, `Side.luau:646`), czaprak latarni (`Side.luau:727`). Zero tytułów, mimo że `Data/Titles` umie dać tytuł przez kosmetyk/osiągnięcie (`Titles.luau:21,30`). Osiągnięcia: tylko „25/100 pobocznych” (`Achievements.luau:227-228`).
- **Odkrywanie**: plotka karczmarza `giversWithWork` (`NpcDialog.luau:119`), postęp łuku w dzienniku (`QuestJournal.luau:624`), limit 10 aktywnych.
- Generatory (`DuskwoodGen/Quest`, `AshenGen/Quest`) **nie generują questów**, tylko rekwizyty kotwic „przed/po”. Jedyne generowane zadania to kontrakty (99 × „zabij N”, `Data/Quests/Contracts.luau:1-20`), osobny temat.

## Problemy

1. **[duży] Nagroda końcowa nie jest „tej historii”.** NPC mówi „weź to, należy ci się” (`pl.luau:7559, 7618, 8127`), a gracz dostaje tę samą losową zbroję co z łupu. Nie ma po co kończyć łuku, nic nie zostaje na pamiątkę.
2. **[duży] Za mało EXP, żeby chcieć.** 6% poziomu za cały pas łuków (od 20) to mniej niż kontrakt „zabij 30”. Gracz nastawiony na wynik pomija poboczne, a to najlepsze teksty w grze.
3. **[duży] Bieganie do miasta w środku krainy.** 39 questów ma zleceniodawcę albo odbiorcę w mieście, także na 45+ (`side_ash_eyes` → alchemik, `Side.luau:1429`; `side_hexPouches` → Anzelm, `:1042`). W otwartym świecie bez portali to kilka minut marszu tam i z powrotem.
4. **[średni] „Zbierz 5 z szansą 40%”.** Collect z dropem to ukryte „zabij ~13”; razem z kill daje wrażenie listy do odhaczenia, nie przygody.
5. **[średni] Gęstość spada z poziomem**: 1,5 questu/poziom na Łąkach, 0,8 w Szczytach, 14 pustych poziomów, gdzie gracz jest najbardziej znudzony grindem.
6. **[średni] Wybory nie mają skutku w świecie.** `choices` dają wskazówkę/podpowiedź (`Talk.hint`, `Talk.focus`), ale zakończenie i nagroda są zawsze takie same.
7. **[mały] Brak „flagowca” krainy.** Wszystkie łuki są równej wagi (3 questy), żaden nie jest zapowiadany ani nie kończy się czymś, o czym gracz opowie.
8. **[mały] Brat Anzelm jako klamra jest niewidoczny**: 9 questów, ale gracz nie widzi, że to jedna większa historia.

## Propozycja

1. **Pamiątka łuku** (każdy z 34): obok wyboru przedmiotu stały drobiazg z tej historii: tytuł albo kosmetyk (sygnet Hanny, latarnia Wandy, maska strażnika grobów, róg Eskila). Ikona pamiątki widoczna w dzienniku *przed* wzięciem łuku.
2. **Tytuł krainy** za komplet łuków: „Przyjaciel Łąk”, „Latarnik Boru”, „Wędrowiec Popiołów”, „Głos Północy” (osiągnięcie → `Titles` kind `achievement`).
3. **Jeden łuk flagowy na krainę** (5–7 questów, wybór ze skutkiem, unikat): Łąki: Spalony młyn + Kupiecki Trakt w jedno; Bór: Latarnie Zmierzchu; Pustkowia: Solne karawany; Szczyty: Kości wyrmów. Na mapie złota pieczęć.
4. **Kronika Anzelma** jako meta-łuk: każdy dokument oddany Anzelmowi zapełnia półkę w archiwum miasta; komplet = tytuł „Kronikarz Vaelthornu”.
5. **Zleceniodawcy w klastrach przy posterunkach** z planu świata (Wieś Młyńska, Przystań Rybaka, Osada Leśna, Oaza Karawan, Obóz Traperów, Schronisko). Od 20 poziomu oddanie w mieście tylko w questach-klamrach (Anzelm), reszta u NPC w krainie.
6. **Mniej liczenia**: kill max 8, collect bez losu (gwarantowany z co 2. potwora albo „przeszukaj zwłoki”), w zamian nowe kroki z istniejących klocków: trop (2–3 `reach` z podpowiedzią), obrona (fala przy kotwicy), noc (krok tylko po zmroku, latarnie).
7. **Wybór ze skutkiem** w finale flagowców: dwie drogi, inna pamiątka i inny stan NPC (np. księga Herszta: straż albo przemytnicy).
8. **Świat pamięta**: po łuku zostaje trwała zmiana (Hanna w odbudowanym młynie, latarnia płonie przy bramie). FX kotwic już to umieją.
9. **Załatać luki poziomów**: +1 łuk w Szczytach (72–75), +1 w Pustkowiach (69), 2-questowe łączniki na 18/28/43.
10. **EXP**: side 6% → 9–10% budżetu (kosztem kontraktów), decyzja balansisty.

## Szybkie wygrane vs Duże zmiany

- **Szybkie (<1 h każda)**: tytuły za 4 komplety krain (osiągnięcia + `Titles`); ikona nagrody-pamiątki w dzienniku dla 3 istniejących unikatów; kill 12–15 → 8 (8 questów); szanse collect 0,35–0,4 → 0,6; przeniesienie odbiorcy `side_ash_eyes`/`side_ash_nest` z alchemika do Wiesławy.
- **Duże**: 34 pamiątki (kosmetyki + teksty pl/en), 4 flagowce z wyborem ze skutkiem, Kronika Anzelma, kroki „trop/obrona/noc”, nowe łuki na luki poziomów, przebalans EXP.

## Otwarty świat

- Pozycje NPC i kotwic (`Data/Areas/*` `questAnchors`, `regionfolk`) zmienią się razem z krainami: **zablokować** dodawanie nowych kotwic do starych map, dopóki S1–S2 planu nie da nowych współrzędnych.
- Kroki `reach` z twardymi `x/z` (37 miejsc w `Side.luau`) trzeba przepiąć na nazwane miejsca krainy (`place.*`), inaczej rozjadą się po przebudowie.
- Klastry zleceniodawców projektować od razu pod posterunki i wóz (PLAN §2), nie pod portale.
- Łuk „Solne karawany” może odblokowywać przystanek wozu w Oazie: nagroda, która jest też szybką podróżą.

## Ryzyka i testy

- `tests/sidequests.spec.luau` (liczby 109/34, finały, kotwice, pasma EXP), `questbudget.spec.luau` (po zmianie: `lune run tools/quest_budget.luau`), `questcategories`, `questtalk`, `questrows`, `npcmarks.spec.luau`, `mounts.spec`.
- Ryzyko: nowe kosmetyki = budżet modeli/ikon; zmiana EXP przesuwa `MONSTER_EXP_MUL` całej gry.

## Pytania do właściciela

1. Pamiątka łuku: tytuł czy przedmiot wyglądu? *Rekomendacja: tytuł dla każdego łuku (tanie), kosmetyk tylko we flagowcach.*
2. Czy wolno odebrać trochę EXP kontraktom na rzecz pobocznych? *Rekomendacja: tak, 12% → 9%, poboczne 6% → 9%.*
