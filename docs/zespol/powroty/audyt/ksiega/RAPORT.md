# Audyt: księga statystyk i bestiariusz (faza 1)

Data: 2026-12-15. Tylko czytałem repo. Makiety: `makieta.png` (bestiariusz), `makieta2.png` (zakładka Walka).

## (a) Jak działa teraz

Okno „Osiągnięcia” (klawisz N, 1040×680) to od 2026-12-09 księga statystyk. Po lewej jest 5 kamiennych zakładek, okno
otwiera się na Bestiariuszu. Bestiariusz układa 50 potworów i bossów według map: mapa regionu (z bossem świata),
jaskinia, loch z bossem. Pod kamiennym nagłówkiem mapy („3/9 znanych”) stoją kafelki: znak rodziny, nazwa i „× N”.
Przed pierwszym zabiciem kafelek to „?” i „???”. Prawy panel pokazuje model 3D od pierwszego zabicia, potem poziomy
i atak od 10 zabić, łupy i obronę od 100, słabości od 1000 (bossowie 1/10/50). Pozostałe 4 zakładki to siatki kart
„etykieta + duża liczba” z liczników osiągnięć i `character.pvp`, a Walka kończy się tabelą „gracze według klas”.
Osiągnięcia są wstrzymane (`Config.Achievements.paused`), więc bestiariusz liczy, ale nic nie mówi i nic nie daje.

## (b) Problemy

| # | Waga | Gdzie | Co jest źle |
|---|---|---|---|
| 1 | Wysoka | `src/client/UI/Screens/WorldMap/Preview.luau:38`, `:234-241` | Model potwora w panelu sam się kręci (`TURN_SPEED 0.45`, `RenderStepped`). Właściciel 2026-12-09: podglądy 3D w oknach nie kręcą się same. Brak obrotu przeciągnięciem. |
| 2 | Wysoka | `src/shared/Data/Bestiary.luau:36-39`, `:50-54` | Progi 10/100/1000. Słabości (najbardziej przydatna wiedza do walki) wychodzą po 1000 zabiciach, gdy gracz dawno przerósł potwora. 50 rodzajów × 1000 = 50 000 zabić do pełnej księgi. Królika na lv 1–3 nikt nie zabije 1000 razy. Cel jest nierealny i wiedza przychodzi za późno. |
| 3 | Wysoka | `src/server/Services/AchievementService.luau:246` | Przy pauzie osiągnięć nie ma żadnego komunikatu o nowym progu („Odkryto: łupy i obronę”). Odkrycie dzieje się po cichu, więc pętla „zabij jeszcze 3, coś się odsłoni” nie działa. Wiedza o potworze to nie nagroda, a mimo to wyłącza ją ta sama pauza. |
| 4 | Średnia | `BestiaryTab.luau:178-191`, `Logic/Bestiary.luau:300-302`, `:430-434` | Kafelek ma tylko „× 41”. Nie ma paska do następnego progu ani znaku stopnia, choć `Row.pct`, `tier` i `View.steps` są policzone i nikt ich nie pokazuje. Gracz nie widzi, ile mu brakuje. |
| 5 | Średnia | `BestiaryTab.luau:167-177`, `Logic/WorldLayout.luau:207` | Nazwa w jednej linii, kafelek 112 px, ucinanie na końcu: „Dziki Królik Polny”, „Brunatny Niedźwiedź”, „Kruk Padlinożerca” kończą się na „…”. |
| 6 | Średnia | `BestiaryTab.luau:234-243`, `:355-357` | Nowa postać widzi ścianę „?/???” we wszystkich 4 krainach, a prawy panel mówi tylko „Wybierz potwora z listy.” Nie ma poziomu ani sylwetki nieznanego potwora, więc to nie wygląda jak cel, tylko jak pusta strona. |
| 7 | Średnia | `BestiaryTab.luau:49`, `:580-584` | Telefon: arkusz ma przycisk 44 + podgląd 190 nad tekstem. Przy treści ok. 330 px (telefony 375–430 pt z `PhoneHud.DEVICES`) na opis zostaje ok. 80–100 px, czyli 3–4 linie. `tests/worldlayout.spec` nie sprawdza arkusza. Do potwierdzenia w Studio. |
| 8 | Średnia | `BestiaryTab.luau:63` | Zwinięte mapy pamięta zmienna modułu „do końca gry”, a nie konto. UI-ZASADY §4 każe zapisywać zwinięte sekcje na koncie i trzymać domyślne w `Data/Folds`. |
| 9 | Średnia | `Data/Monsters.luau` (`ability = …`, 49 wpisów), `pl.luau:310-326` (`monster.*.elite/elite2`) | Bestiariusz nie zna zdolności elit (Skok, Szarża, Kałuża jadu…, telegrafowane, S03) ani imiennych odmian (Wilk Wataha, Alfa Watahy, Królowa Splotu). To najciekawsza wiedza i gotowy cel kolekcji, a leży nieużyta. |
| 10 | Średnia | `StatsBook.luau:78-155`, `Stats.luau:162-235` | Statystyki to suche liczby: każda karta ma tę samą wagę, nie ma kontekstu („1 na 26 zabić”, „+312 dziś”), rekordów ani nic osobistego. Nowa postać widzi same zera. |
| 11 | Średnia | `Logic/AccountSchema.luau:115`, `:239-240` | `playtime` i `createdAt` są w zapisie, a księga ich nie pokazuje. „Czas w grze” to najczęściej oglądana liczba w takich oknach. |
| 12 | Niska | `StatsBook.luau:117` | Karta „Poziom postaci” powtarza to, co widać w HUD i na plakietce. |
| 13 | Niska | `StatsBook.luau:150-153` | „Zdobyte kosmetyki” stoją w grupie „Wspólne wyprawy”, choć to nie wyprawa. |
| 14 | Niska | `pl.luau:11213` | „Lochy pełną drużyną”: według słownika UI-ZASADY §3 gracze razem to Grupa, a Drużyna to strona areny. Powinno być „pełną grupą”. |
| 15 | Niska | `Stats.luau:343-347`, `:282-300` | Tabela klas zawsze rozwinięta: 4 wiersze, zwykle same zera. „Z ręki graczy” (grupa Śmierci) to suma kolumny „Zabili mnie”, więc ta sama treść stoi w dwóch miejscach. |
| 16 | Niska | `Stats.luau:113` | Strzałki „˄/˅” zamiast „▾/▸” z UI-ZASADY §4 (w reszcie gry `Section` ma „▾ Tytuł / ▸ Tytuł”). |
| 17 | Niska | `BestiaryTab.luau:374`, `:385`, `:427` | Miejsce stoi trzy razy: meta „Szepczące Łąki · …”, potem „Szukaj go w krainie …”, potem „Mieszka w krainie …”. Przy bossie lochu `where.open` podaje region zamiast lochu. |
| 18 | Niska | `BestiaryTab.luau:359-366`, `pl.luau:11222` | „Więcej odkryjesz po 1000 zabiciach” podaje próg, a nie to, ile brakuje („jeszcze 59”). |
| 19 | Niska | `BestiaryTab.luau:53-60`, `Context.luau:124` | Zwierzę i bestia mają ten sam znak 🐺, a zakładka Bestiariusz też ma 🐺. Na 22 z 50 kafelków jest ten sam znak. |
| 20 | Niska | `pl.luau:11124-11142`, `:11158`, `:11223` | Martwe klucze po starym oknie: `best.tab`, `best.head`, `best.region.tiers`, `best.points`, `best.section.progress/bonus`, `best.kills`, `best.step`, `best.reveal1-3`, `best.locked`, `best.bonus`, `best.empty` (grep: 0 użyć poza Localization). |
| 21 | Niska | `BestiaryTab.luau:442-461` | Łupy to lista nazw bez częstości. Gracz nie wie, czy Wilcza Skóra to 40%, czy 2%. |

Ocena w 5 kątach: **CZYTELNY** 3/5 (porządne nagłówki, ale ucięte nazwy i potrójne miejsce), **WYGODNY** 2/5
(brak filtrów, brak zapisu zwinięcia, arkusz na telefonie ciasny), **ŁADNY** 3/5 (drewno i kamień są dobre, kafelki
monotonne, jeden znak na pół siatki), **FUNKCJONALNY** 2/5 (wiedza przychodzi za późno, zdolności i odmiany pominięte),
**MA SENS** 2/5 (nierealne 1000, odkrycia bez sygnału, statystyki bez kontekstu).

## (c) Propozycja

### Bestiariusz z progami wiedzy (makieta.png)

Potwory: **1 / 10 / 50 / 200** zabić. Bossowie: **1 / 3 / 10 / 25** zwycięstw. Pełna księga to ok. 10 000 zabić zamiast
50 000, a każdy próg da się zrobić na expowisku potwora.

| Próg | Nazwa progu | Co odsłania |
|---|---|---|
| 1 | Wygląd | nazwa, model (obrót przeciągnięciem, sam stoi), mapa, rodzina, poziomy |
| 10 | Walka | wręcz/dystans, fizyczne/magiczne, HP i atak w połowie poziomów, zdolność elity z jednym zdaniem „co zrobić” (np. „Skok: wyjdź z kręgu”) |
| 50 | Słabości | obecne `Bestiary.weaknesses` + cecha obrony + żywioł; mała ikona słabości przy pasku HP tego potwora w świecie (wiedza zdobyta grą, bez statystyk) |
| 200 | Mistrz | częstość łupów słowami (często / rzadko / bardzo rzadko), 2 zdania opowieści pod (i), złota ramka i ★ na kafelku |

- **Łupy** odkrywają się same od pierwszego wypadnięcia (jak dziś `bd`), bez czekania na próg. Na progu 200 dochodzą
  słowa o częstości.
- **Odmiany** (nowa sekcja): elita i Elita II z imienną nazwą, „1/2 widziane”. Liczy zabicie odmiany (nowe pole
  zapisu `bv`, bez migracji, jak `bd`).
- **Przed pierwszym zabiciem:** kafelek z ciemną sylwetką, „???” i poziomem („Lv 10–15”). Mapa, na której postać nie
  była, ma zwinięty nagłówek „Nieodkryta kraina”.
- **Kafelek:** nazwa w 2 liniach, cienki pasek do następnego progu, 4 kropki progów, „41/50”. Mistrz ma złotą ramkę i
  „★ mistrz”.
- **Góra strony:** „Poznane 23/58 · Opanowane 2” i 3 filtry z kamienia: Wszystkie / Nieznane / Blisko progu (blisko =
  brakuje ≤ 20%).
- **Prawy panel:** podgląd (bez obrotu), nazwa, linia „mapa · rodzina · Lv”, oś 4 progów z „✓”, linia „Zabito 41 · do
  Słabości jeszcze 9”, potem zwijane sekcje: otwarta tylko ta, której dotyczy następny próg, reszta to „▸ Łupy 2/3”,
  „▸ Odmiany 1/2”, „▸ Opowieść od 200”. Na dole zielony „Pokaż na mapie” (otwiera mapę na expowisku potwora).
- **Komunikat progu** zawsze, także przy pauzie osiągnięć: krótki toast „Szary Wilk: odkryto Słabości” (do 60 znaków)
  i „!” na przycisku menu. Pierwsze zabicie nowego rodzaju też dostaje jedną linię: „Nowy wpis: Szary Wilk”.
- **Nagroda bez pay2win:** tytuł „Znawca …” za krainę na progu Mistrz (jest w danych), złota ramka portretu w księdze i
  pieczęć krainy na profilu. Zostaje mała premia +1% obrażeń przeciw rodzinie za mistrza, najwyżej 3% (już jest,
  S151c). Wszystko zdobywa się tylko grą.
- **Telefon:** arkusz z podglądem 120 px (nie 190) i przyciskiem „←” w pasku tytułu arkusza. Wtedy na opis zostaje ok.
  170 px. Siatka zostaje 4 kolumny po 100.

### Księga statystyk (makieta2.png)

- **Pasek „wizytówka” na górze każdej zakładki:** 4 duże liczby ze złotym obrysem. Walka: Czas w grze (`playtime`),
  Zabite potwory (+ dziś), Najmocniejszy cios (umiejętność, mapa), Najrzadszy łup (rzadkość w kolorze, nazwa).
- **Każda karta ma linię kontekstu** pod liczbą, liczoną z tego, co już jest: „1 na 26 zabić” (elity / zabicia),
  „1 na 215 zabić” (śmierci), „różnych 3/4”, „co 9. cios wroga” (uniki).
- **Nowa grupa Rekordy:** najdłuższa seria zabić bez śmierci, najszybszy loch (jeśli serwer mierzy czas wejścia i
  śmierci bossa), najwięcej złota z jednej sprzedaży, najwyższy cios. To 3–4 nowe liczniki „max”.
- **Śmierci z historią:** „Najczęściej zabija cię: Goblin Szaman (14)” (nowy słownik `deathsByMonster`), „Ostatnia
  śmierć: mapa, kiedy”.
- **Zwinięte domyślnie, z podsumowaniem w nagłówku:** „▸ Gracze według klas: Pokonani 12 · Zabili mnie 7”,
  „▸ Pojedynki i arena: Wygrane 9/15”.
- Usunąć „Poziom postaci”. „Zdobyte kosmetyki” przenieść do Społeczności jako „Kolekcja”. „Wymiany” i „Wysłane listy”
  zostają, bo to tania i prawdziwa historia gracza.
- Pusta strona nowej postaci: zamiast samych zer jedna linia „Pierwsze liczby pojawią się po walce” na grupę z zerami.

## (d) Szybkie poprawki a przebudowa

**Szybkie (1–2 dni, bez zmian zapisu):**
1. Wyłączyć samoczynny obrót w podglądzie okna, dodać obrót przeciągnięciem (problem 1).
2. Toast odkrycia progu także przy pauzie (problem 3).
3. Pasek postępu, kropki progów i nazwa w 2 liniach na kafelku (problemy 4, 5).
4. „Jeszcze N zabić” zamiast progu, jedna linia miejsca zamiast trzech (17, 18).
5. Zwijanie map przez `Section.state` + `Data/Folds/World`, strzałki ▾/▸ (8, 16).
6. „pełną grupą”, usunięcie „Poziom postaci”, przeniesienie kosmetyków, tabela klas zwinięta z podsumowaniem,
   karta „Czas w grze” z `playtime` (11–15).
7. Usunąć martwe klucze `best.*` (20), osobne znaki dla zwierzęcia i bestii (19).

**Przebudowa (3–5 dni):**
1. Nowe progi 1/10/50/200 i 1/3/10/25 oraz `REVEAL` z 4 stopniami (`Data/Bestiary`, `Logic/Bestiary`, specy).
   Zapis bez migracji, bo `b` trzyma surowe zabicia. Liczba punktów `POINTS` dostaje 4 pozycje.
2. Sekcje Walka (zdolność elity), Odmiany (`bv`), częstość łupów, opowieść (nowe klucze `monster.<id>.lore`, 50 × 2
   zdania, pl i en).
3. Sylwetka nieznanego potwora (podgląd z czarnym materiałem albo gotowy obraz rodziny) i „Nieodkryta kraina”.
4. Filtry i pasek „Poznane / Opanowane”, „Pokaż na mapie”.
5. Ikona słabości przy pasku HP potwora (próg 50).
6. Księga statystyk: wizytówka, linie kontekstu, grupa Rekordy, nowe liczniki (`maxHit`, `bestStreak`,
   `deathsByMonster`, `lastDeath`, `bestDrop`, `bestSale`).

## (e) Pliki do zmiany w fazie 2

- `src/shared/Data/Bestiary.luau` (TIERS, POINTS, REVEAL)
- `src/shared/Logic/Bestiary.luau` (view: zdolność, odmiany, częstość, `bv`, repair)
- `src/shared/Logic/StatsBook.luau` (wizytówka, kontekst, rekordy, grupy)
- `src/shared/Logic/WorldLayout.luau` (STATS_BOOK: kafelek 112×136, podgląd telefonu 120, pasek górny)
- `src/client/UI/Screens/AchievementsWindow/BestiaryTab.luau`, `Stats.luau`, `Context.luau`, `init.luau`
- `src/client/UI/Screens/WorldMap/Preview.luau` (opcja `turn = false` + przeciąganie)
- `src/server/Services/AchievementService.luau` (toast progu przy pauzie, odmiany, nowe liczniki)
- `src/shared/Data/Achievements.luau` (nowe liczniki max), `src/shared/Logic/AccountSchema.luau` (`bv`, rekordy)
- `src/shared/Data/Folds/World.luau` (domyślne zwinięcia map i grup)
- `src/shared/Data/Localization/pl.luau`, `en.luau` (nowe klucze, usunięcie martwych)
- `tests/bestiary.spec.luau`, `tests/statsbook.spec.luau`, `tests/worldlayout.spec.luau` (arkusz telefonu), `tests/balance.spec.luau` (S151c)
- `docs/DESIGN.md` §20c, `docs/DECYZJE.md` (nowa decyzja o progach)

## (f) Pytania do właściciela

1. **Progi bestiariusza: 1/10/50/200 (bossowie 1/3/10/25) zamiast 10/100/1000?** Rekomendacja: tak. Słabości przydają
   się, gdy potwór jest jeszcze groźny, a pełna księga staje się realnym celem (ok. 10 000 zabić, nie 50 000).
2. **Nagroda za mistrza: zostawić +1% obrażeń przeciw rodzinie (max 3%) obok kosmetyki?** Rekomendacja: tak. Jest mała,
   zdobywa się ją tylko grą, nie da się kupić, a do tego dochodzi złota ramka, pieczęć i tytuł krainy.
3. **Komunikaty odkryć w bestiariuszu włączyć mimo pauzy osiągnięć?** Rekomendacja: tak. To wiedza, nie nagroda.
   Bez tego bestiariusz nie daje graczowi powodu, żeby zabić „jeszcze kilka”.
