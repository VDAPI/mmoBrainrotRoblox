# Audyt: przepustka sezonowa (faza 1)

Audytor systemu przepustki, 2026-12-15. Repo tylko czytane. Makieta: `makieta.png`, karta: `karta.json`.

## (a) Jak działa teraz

Jest jeden sezon, „Sezon Szronu” (`s1`): 8 tygodni od 2026-11-02, czyli koniec **2026-12-28** (za 13 dni). Ma 40 stopni
po 1000 pkt (razem 40 000). Punkty przychodzą ze zwykłej gry na całym koncie: potwór 2, Elita 10, Elita II 40, boss lochu
150, boss świata 200, quest fabuły 60, poboczny 40, zlecenie łowieckie 40, zlecenie dzienne 60 (4 dziennie), tygodniowe
250, wydarzenie świata 120, Krwawy Księżyc 150, arena 20, osiągnięcie 50. Są dwa limity: potwory dają najwyżej 400 pkt
dziennie, a konto może mieć najwyżej 6500 pkt × tydzień sezonu (nadwyżka przepada). Kto jest w tyle, dostaje ×1,5.
Darmowa ścieżka ma nagrodę co 2 stopnie (5 kosmetyków, reszta to Kamienie Powrotu i godziny Płaszcza Przynęty). Premium
kosztuje 800 Smoczych Odłamków i ma nagrodę na każdym stopniu (12 kosmetyków, reszta to wypełniacze). Po sezonie jest 14
dni na odbiór, potem nieodebrane nagrody przychodzą pocztą. Okno otwiera klawisz C albo menu. Przycisk ❖ na HUD
pojawia się tylko wtedy, gdy jest coś do odebrania. Kolejnego sezonu nie ma w danych.

**Tempo realnie (model `tests/Balance.luau` + moje liczenie):** 1 h dziennie daje ok. 800–1000 pkt (potwory ok. 400,
dzienne 240, tygodniowe ok. 70 na dzień, reszta 100–250), czyli ok. 1 stopień dziennie. Według `docs/BALANS.md` 1 h,
2 h i 4 h dziennie kończą 40 stopni w tym samym 7. tygodniu, bo wszystkich zatrzymuje limit tygodnia.

**Czy wstrzymane osiągnięcia blokują przepustkę? Nie.** Źródło „osiągnięcie” nie działa (szczegóły w p. 6), ale w
modelu dawało tylko ok. 2% punktów (150 na tydzień). Gracz grający 1 h dziennie i tak dochodzi do limitu.

## (b) Problemy

| # | Waga | Problem | Gdzie |
|---|---|---|---|
| 1 | **Krytyczna** | Jedyny sezon kończy się 28.12. Sezonu 2 nie ma, więc od tego dnia przepustka jest martwa: każde `Add` zwraca 0, przycisk ❖ znika, a okno pokazuje „Następny sezon wkrótce” z tekstem „Data kolejnego sezonu jeszcze nieznana”. To pierwsze tygodnie po premierze, kiedy gra najbardziej potrzebuje pętli powrotu. | `src/shared/Data/Seasons.luau:96-104`, `src/server/Services/SeasonService.luau:152-155`, `src/shared/Data/Localization/pl.luau:2491` |
| 2 | **Krytyczna** | Premiera była 2026-12-09, w 6. tygodniu sezonu. Nowy gracz ma 19 dni i dojdzie do ok. 20–25 stopni z 40. Okno zakupu (800 ◆) tego nie mówi: tekst to tylko „Druga ścieżka nagród za grę, także wstecz…”. Taki gracz kupuje coś, czego nie zdąży zdobyć. | `src/client/UI/SeasonPassBuy.luau:38`, `pl.luau:11373` |
| 3 | Wysoka | **Miękkie pay2win.** Płaszcz Przynęty przyciąga do 15 potworów co 30 s (`Config.luau:301`), czyli przyspiesza bicie i EXP. Premium daje 14 h Płaszcza, darmowa 7 h. Kupujący dostaje więc 7 h szybszego expienia więcej. W cenach sklepu (150 ◆ za 1 h) to 2100 ◆, więcej niż cena przepustki. | `src/shared/Data/Seasons.luau:77`, `:90`; `src/shared/Data/Products.luau:159` |
| 4 | Wysoka | Limit tygodnia (6500) blokuje już przy ok. 1 h gry dziennie. Gracz, który gra 3 h, nie ma po co grać dla przepustki dłużej niż 1 h, a punkty ponad limit przepadają. Po 40. stopniu nie ma już nic (`clamp` do `tiers`). Dla gry, która ma uzależniać, to za mało celu dla zaangażowanych graczy. | `Seasons.luau:162`, `src/shared/Logic/Season.luau:148`, `:170-172`, `:206-210` |
| 5 | Średnia (błąd) | Po zdobyciu 40. stopnia każde źródło trafia w „cap”, więc raz na tydzień wyskakuje „Tygodniowy limit punktów przepustki: więcej od poniedziałku”. To nieprawda, bo więcej już nie będzie. | `SeasonService.luau:161-162` + `Season.luau:157-159`, `pl.luau:11293` |
| 6 | Średnia (martwe źródło) | „Osiągnięcie 50 pkt” nigdy nie przychodzi, bo `grantAll` zwraca pustą listę, gdy `paused = true`. Zakładka „Punkty” dalej je obiecuje, a model tempa dalej liczy 3 osiągnięcia na tydzień. | `Config.luau:1154`, `src/server/Services/AchievementService.luau:180-182`, `:256`, `:312`; `src/shared/Logic/SeasonView.luau:56`; `src/client/UI/Screens/SeasonPass.luau:636`; `tests/Balance.luau:13827` |
| 7 | Średnia | Dzienny limit potworów (400 = 200 zabić, ok. 40 min) kończy się po cichu. Serwer obsługuje toast tylko dla „cap”, a dla „killCap” nie. Gracz bije dalej, a pasek stoi. | `SeasonService.luau:157-163` |
| 8 | Średnia | Nagrody są słabe. Darmowa ścieżka: 5 kosmetyków na 20 miejsc, 15 wypełniaczy. Premium: 12 kosmetyków na 40 stopni, 28 wypełniaczy. Kamień Powrotu kosztuje 100 złota (`Items/Consumables.luau:95`), więc od średnich poziomów jest prawie nic nie wart. | `Seasons.luau:50-92` |
| 9 | Niska (UI) | Darmowa nagroda jest tylko co 2 stopnie, więc połowa górnego rzędu w oknie jest pusta i pas wygląda na niepełny. | `Seasons.luau:71` (`for tier = 2, 40, 2`) |
| 10 | Niska (pętla) | ❖ jest widoczny tylko przy nagrodzie do odebrania. Między stopniami gracz nie widzi postępu, ma tylko toast „Stopień N!”. Brakuje stałej, małej informacji „jestem blisko”. | `src/client/UI/Screens/Hud/SeasonButton.luau:38`, `SeasonService.luau:126-131` |
| 11 | Niska (UI) | Brak dużego podglądu nagrody. Pas PC ma 40 kolumn po 128 px, a widać ok. 7. Główna nagroda (aura na 40.) jest schowana na końcu pasa, więc gracz nie widzi, „po co” gra. | `src/shared/Logic/WorldLayout.luau:151`, `:173` |
| 12 | Niska (sklep) | 800 ◆ nie pasuje do żadnej paczki (100/550/1200), więc trzeba kupić 1200 za 999 R$ albo cztery paczki. To drogo jak na Roblox. | `Products.luau:74-78`, `:211` |
| 13 | Niska (kod) | Model tempa ma na sztywno `Seasons.list[1]`, więc sezon 2 wymaga uogólnienia testu. Sezon areny jest miesięczny, a przepustka trwa 8 tygodni: dwa różne rytmy. | `tests/Balance.luau:13892`, DECYZJE S126 |
| 14 | Info | „Season” w kodzie znaczy dwie rzeczy: przepustkę i porę roku w mieście (`Logic/CitySeason`, `/season`). Gracz tego nie widzi, ale programistom łatwo to pomylić. | `src/shared/Logic/CitySeason.luau` |

**Telefon:** układ jest w porządku (lista stopni po 50 px, komórki ≥ 44 px, nagłówek w jednej linii, limity pod (i)).
Brakuje podglądu nagrody po dotknięciu (jest tylko dymek).
**Wygląd:** okno używa palety `Theme.Paper`, czyli od 2026-12-09 ciemnej deski. Kierunek jest zgodny ze `STYL.md`.

## (c) Propozycja przebudowy: „Przepustka 2.0”

**Rytm:** sezon trwa 8 tygodni (bez zmian), a następny zaczyna się w poniedziałek zaraz po końcu poprzedniego, bez dziur.
Sezon 1 przedłużyć do 12 tygodni (koniec 2027-01-25), żeby gracze z premiery mieli fair szansę. Sezon 2 „Wilcza Noc” od
2027-01-25.

**Poziomy:** 50 stopni po 1000 pkt. Po 50. są „Gwiazdy sezonu”: co 2000 pkt jedna gwiazdka przy tytule, a 10 gwiazdek
odblokowuje drugi kolor aury sezonu. Nadwyżka ponad limit tygodnia nie przepada, tylko idzie w gwiazdki. To czysto
kosmetyczne i daje cel graczom, którzy grają dużo.

**Punkty na dzień (cel: 1 h ≈ 1000 pkt, 50 stopni w 7.–8. tygodniu):**

| źródło | pkt | 1 h dziennie |
|---|---|---|
| 4 zlecenia dzienne | 60 każde | 240 |
| Potwory (limit dzienny 300, z toastem przy limicie) | 2 / 10 / 40 | 300 |
| **Pierwsze zwycięstwo dnia** (boss lochu, wydarzenie albo arena) | 150 raz dziennie | 150 |
| **Wyzwania tygodnia** (7 na tydzień, nie wygasają do końca sezonu) | 300 każde | ok. 300 |
| Zlecenia łowieckie, questy, wydarzenia | jak teraz | 50–100 |
| Osiągnięcia | wyłączone, dopóki są wstrzymane | 0 |

Limit tygodnia rośnie: 7000 × tydzień, więc nikt nie skończy przed 7. tygodniem. Nadrabianie ×1,5 zostaje. Wyzwania
tygodnia dają kierunek („pokonaj 3 Elity II”, „wygraj z bossem lochu”) i powód, żeby co tydzień wrócić, tak jak w
Fortnite i Genshin.

**Nagrody** (przykład sezonu 2 „Wilcza Noc”, tylko wygląd; Płaszcz Przynęty wychodzi z premium):

| stopień | darmowa (każdy) | premium |
|---|---|---|
| 1 | Kamienie Powrotu ×3 | Ramka „Księżycowa” |
| 5 | Emotka „Wycie” | Emotka „Pokłon wilka” |
| 10 | Ramka „Wilczy Kieł” | Ślad „Srebrne iskry” |
| 15 | Barwnik „Zmierzch” | Barwnik „Granat Nocy” |
| 20 | Tytuł „Tropiciel” | Tytuł „Strażnik Nocy” |
| 21 | Kamienie Powrotu ×3 | **Strój „Peleryna Wilczej Nocy”** |
| 25 | Efekt awansu „Księżycowy blask” | Efekt broni „Lodowe ostrze” |
| 30 | **Strój „Płaszcz Tropiciela”** | Wygląd wierzchowca „Rumak Zmierzchu” |
| 40 | **Pet „Szczenię wilka”** | Efekt awansu „Zorza” |
| 50 | Aura „Mgła Zmierzchu” + tytuł weterana | **Pet „Wilk Zmierzchu”** i aura „Serce Nocy” |

Darmowa ścieżka ma nagrodę na każdym stopniu: 12 kosmetyków, w tym strój, pet i aura, a resztę stanowią Kamienie Powrotu
×3 i 30 min Płaszcza (Płaszcz zostaje tylko tu, bo za niego nikt nie płaci). Premium: 30 kosmetyków na 50 stopni, reszta
to Kamienie ×5, bez Płaszcza. Tańsze rodzaje (ramki, barwniki, tytuły, emotki) to głównie dane, więc da się ich zrobić
dużo bez nowych modeli.

**Cena:** 550 ◆, czyli dokładnie paczka za 499 R$ („kup paczkę, masz przepustkę”). Premium nadal nic nie daje do siły
i nie przyspiesza punktów. Stopni nie da się kupić (S152 zostaje).

**Porównanie** (orientacyjnie, z wiedzy ogólnej): Fortnite ma ok. 100 stopni, punkty głównie z wyzwań tygodnia, a
waluta wraca na kolejną przepustkę (u nas odłamki w nagrodach zakazuje S152, więc tego nie bierzemy). Genshin ma 50
poziomów na ok. 6 tygodni, misje dzienne i tygodniowe oraz limit tygodnia, czyli najbliżej obecnego modelu. Popularne gry
Roblox mają sezony 4–8 tygodni, 30–100 stopni, płatną ścieżkę za ok. 400–800 R$ i duży podgląd nagród. Vaelthorn bierze
od nich: wyzwania tygodnia, pełną darmową ścieżkę z dużymi nagrodami, duży podgląd i cel po końcu (gwiazdki).

**Układ okna** (`makieta.png`): ciemna deska, tabliczka z tytułem, czerwony × (44 px).
- Nagłówek: nazwa sezonu i czas do końca, stopień „17/50” w kole, pasek stopnia z „640 / 1000”, (i) z limitami.
- Zakładki: Nagrody | Wyzwania 3/7 | Punkty, a z prawej „Dziś: 620 / 900 pkt”.
- Lewa strona: duży podgląd wybranej nagrody (nazwa, ścieżka, stopień, „Więcej ▸”).
- Środek: 7 stopni, darmowa nad premium. Stany: ✓ odebrane, zielona ramka do odebrania, kłódka premium.
- Pod spodem zwinięte „▾ Wyzwania tygodnia” z 2 pozycjami i „Więcej ▸”.
- Dół: cel główny („Nagroda za 50: …”), przycisk „Odblokuj premium ◆ 550” (bursztynowy, drugi) i zielony „Odbierz (N)”.
- Telefon: podgląd jako arkusz od dołu po dotknięciu komórki, lista stopni bez zmian.
- HUD: ❖ zawsze widoczny, mały, z cienkim pierścieniem postępu stopnia, a „!” tylko przy nagrodzie. Jeśli to za dużo na
  HUD, to samo idzie w kafelek menu ☰.

## (d) Szybkie poprawki vs przebudowa

**Szybkie (1–2 dni, same dane i drobny kod):**
1. `weeks = 12` dla `s1` (koniec 2027-01-25). Zmienia się jedna liczba, sprawdzić `tests/season.spec` i model.
2. Toast „cap” nie dla gracza na ostatnim stopniu (warunek `points < tiers × TIER_POINTS`) oraz toast „killCap” raz
   dziennie.
3. Ukryć wiersz „Osiągnięcie” w zakładce Punkty, gdy `Config.Achievements.paused`, i wyzerować `achievementsPerWeek`
   w modelu.
4. W modalu zakupu jedna linia: „Do końca 13 d · realnie ok. 12 stopni więcej”, liczona z `SeasonView`.
5. Premium: Płaszcz Przynęty zamienić na Kamienie Powrotu ×5 albo kosmetyk.
6. Cena 550 ◆ (decyzja właściciela).

**Przebudowa (2–3 tygodnie, przed końcem przedłużonego s1):** dane sezonu 2 (50 stopni, ok. 42 kosmetyki), wyzwania
tygodnia (nowe dane i licznik w questach), „pierwsze zwycięstwo dnia”, gwiazdki po 50., panel podglądu nagrody, pełna
darmowa ścieżka, mały postęp na ❖, uogólniony model tempa na każdy sezon.

## (e) Pliki do zmiany w fazie 2

- Dane: `src/shared/Data/Seasons.luau` (s1 `weeks`, s2, POINTS, LIMITS, gwiazdki), `src/shared/Data/Cosmetics.luau`,
  `src/shared/Data/Titles.luau`, `src/shared/Data/Products.luau` (cena), nowy `src/shared/Data/SeasonChallenges.luau`.
- Logika: `src/shared/Logic/Season.luau` (gwiazdki, nadwyżka), `src/shared/Logic/SeasonView.luau` (lista źródeł bez
  martwych, prognoza stopni).
- Serwer: `src/server/Services/SeasonService.luau` (toasty, pierwsze zwycięstwo, wyzwania), haki w
  `QuestService` / `DungeonService` / `WorldEventService` / `ArenaService`.
- UI: `src/client/UI/Screens/SeasonPass.luau`, `src/client/UI/Screens/Hud/SeasonButton.luau`,
  `src/client/UI/SeasonPassBuy.luau`, `src/client/UI/SeasonState.luau`, `src/shared/Logic/WorldLayout.luau` (season).
- Teksty: `src/shared/Data/Localization/pl.luau` i `en.luau`.
- Testy i balans: `tests/season.spec.luau`, `tests/seasonview.spec.luau`, `tests/paywall.spec.luau`,
  `tests/Balance.luau` (S152), `docs/BALANS.md`.
- Dokumenty: `docs/DESIGN.md` §21b, `docs/DECYZJE.md`, `docs/SKLEP-ID.md`.

## (f) Pytania do właściciela

1. **Sezon 1 kończy się 28.12, a sezonu 2 nie ma. Przedłużamy s1 do 25.01 (12 tygodni)?** Rekomendacja: tak. To
   jedna liczba, gracze z premiery mają fair szansę, a my mamy czas na porządny sezon 2.
2. **Zabieramy Płaszcz Przynęty z płatnej ścieżki?** Przyspiesza expienie, więc za pieniądze to pay2win. Rekomendacja:
   tak, zostaje tylko na darmowej, a w premium są kosmetyki i Kamienie.
3. **Cena przepustki 550 ◆ (= paczka 499 R$) zamiast 800 ◆?** Rekomendacja: tak. Jedna paczka to jedna przepustka,
   bez reszty w portfelu i bliżej cen na Roblox.
