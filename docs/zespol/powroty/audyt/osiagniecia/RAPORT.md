# Audyt: osiągnięcia i tytuły (Vaelthorn, faza 1)

Ocena pod kątem właściciela (1–5): **CZYTELNY 2 · WYGODNY 2 · ŁADNY 2 · FUNKCJONALNY 3 · MA SENS 1**.
Kod jest porządny (czysta logika, testy, zapis bez migracji). Źle jest zaprojektowane to, CO gracz dostaje i JAK to widzi.

## (a) Jak działa teraz

1. Jest **83 osiągnięcia** w 6 kategoriach (Walka 24, Bossowie 12, Odkrywanie 9, Rzemiosło 16, Społeczność 6, Droga 16)
   i **55 tytułów** z 9 rodzajów warunków (poziom, fabuła, PvP i pojedynki, ścieżka, VIP, kupione, czasowe, sezon areny,
   osiągnięcie).
2. Każde osiągnięcie to licznik „zrób coś N razy” (`Data/Achievements`), z serią stopni (np. zabójstwa 100 → 1000 → 10 000
   → 50 000 → 200 000). Liczniki należą do konta albo do postaci.
3. Nagrody: punkty 5/10/25/50 (widać je tylko w profilu), 11 tytułów, 3 kosmetyki, Smocze Odłamki (razem 335 ◆),
   100 złota za poziom 10, do tego 50 punktów przepustki sezonu za każde osiągnięcie i +1% obrażeń na rodzinę z bestiariusza.
4. Od 2026-12-09 wszystko jest wstrzymane (`Config.Achievements.paused = true`): liczniki liczą, ale nikt nic nie
   dostaje, okno to księga statystyk, tracker w HUD nic nie śledzi.
5. Tytuł wybiera się w Plecaku przyciskiem „Zmień tytuł”. Otwiera się lista tylko odblokowanych tytułów.
   Domyślnie (gdy gracz nic nie wybrał) nad głową jest tytuł wiodącej ścieżki (np. „Berserker”).
6. Nad głową tytuł to zwykły kolorowy napis 14 px nad nickiem. Każdy tytuł ma własny, przypadkowy kolor hex.
7. Tytuły z poziomu, fabuły i PvP działają dalej. Tytuły z osiągnięć ma tylko ten, kto zdobył je przed pauzą.

## (b) Problemy (plik:linia, waga)

### Mechanizm osiągnięć

| # | Problem | Gdzie | Waga |
|---|---|---|---|
| 1 | **64% osiągnięć (53 z 83) nie daje nic** poza punktami, a punkty do niczego nie służą (tylko liczba w profilu). Brak powodu, żeby je robić. | `src/shared/Data/Achievements.luau:113-232` | Wysoka |
| 2 | **Wszystkie 83 to „zrób N razy”.** Nie ma wyczynów (bez śmierci, na czas, solo), sekretów (`secret` nie ma nikt), odkryć miejsc ani fabularnych smaczków. To księgowość, nie przygoda. | `Data/Achievements.luau:113-232` | Wysoka |
| 3 | **Absurdalne cele:** 200 000 zabójstw, 2500 Elit, 500 bossów lochów, 1000 rozbitych przedmiotów. Boss świata 50 razy przy 2 terminach dziennie (10:00 i 22:00) = co najmniej 25 dni zegarka. | `Data/Achievements.luau:121, 124, 161, 164, 189`; `Data/WorldBoss.luau:29` | Średnia |
| 4 | **Za łatwe i do nabicia:** 1 znajomy, wejście do gildii, 10 listów, poziom 10. Przy pierwszym wejściu dają falę toastów i nic nie znaczą. | `Data/Achievements.luau:201, 203, 206, 210` | Średnia |
| 5 | **Dwa systemy robią to samo:** tytuły za poziom i fabułę oraz osiągnięcia za poziom i fabułę żyją osobno. Te same nazwy: „Legenda Vaelthornu” (tytuł i osiągnięcie), „Pierwsze Kroki” (osiągnięcie poziomu 10 i tytuł samouczka), „Pogromca Olbrzymów” (osiągnięcie i węzeł Berserkera). | `Data/Titles.luau:43-71` vs `Data/Achievements.luau:210-226`; `Localization/pl.luau:2830, 11065, 11057, 11520, 4673, 10991` | Średnia |
| 6 | **Konto i postać pomieszane.** Część liczników jest na koncie, część na postaci; okno miało przełącznik Wszystkie/Konto/Ta postać. Gracz nie wie, czemu jego druga postać „nie ma” połowy rzeczy. | `Data/Achievements.luau:52-89` | Średnia |
| 7 | **Moc z osiągnięć:** bestiariusz dawał +1% obrażeń na wpis (do +3% na rodzinę). To jedyna nagroda wpływająca na walkę; pauza zabrała ją po cichu. | `src/server/Services/AchievementService.luau:201-220` | Średnia |
| 8 | **Wyłączenie pauzy = zalew.** `catchUp` przy wejściu przyzna naraz wszystko, co gracz zrobił od 2026-12-09 (zbiorczy toast + 3 pojedyncze). Każde osiągnięcie dawało też 50 pkt przepustki (83 × 50 = 4150), a teraz to źródło jest martwe. | `AchievementService.luau:318-354, 256, 312`; `Data/Seasons.luau:124` | Średnia |
| 9 | **Profil dalej pokazuje punkty i ostatnie osiągnięcia**, choć system jest wstrzymany. Starzy gracze mają tam liczby, nowi zawsze 0. | `src/server/Services/ProfileService.luau:38-62`; `src/client/UI/Screens/ProfileWindow.luau:79-106` | Średnia |
| 10 | Dokumenty rozjechane z danymi: DECYZJE S151 mówią 320 ◆ (dane: 335), DESIGN §20b mówi 5 kosmetyków (dane: 3). | `docs/DESIGN.md:1509`; `src/shared/Data/Cosmetics.luau:536-552` | Niska |
| 11 | Komenda admina `Give` przyznaje osiągnięcie z nagrodą mimo pauzy. | `AchievementService.luau:375` | Niska |

### Tytuły

| # | Problem | Gdzie | Waga |
|---|---|---|---|
| 12 | **Lista pokazuje tylko odblokowane tytuły.** Gracz nie wie, co istnieje, jak to zdobyć i ile mu brakuje. Brak celu, brak „chcę ten”. | `src/shared/Logic/Titles.luau:217-227`; `UI/Screens/CharacterWindow/TitleChooser.luau` | Wysoka |
| 13 | **Źródło tytułu nic nie mówi:** „Za fabułę”, „Za osiągnięcie” (które?), „Z garderoby”. | `Logic/Titles.luau:205-211`; `pl.luau:2816, 2824` | Średnia |
| 14 | Podpowiedź nieaktualna: „Tytuły odblokowujesz poziomem, fabułą, pojedynkami i PvP” (brak osiągnięć, areny, sezonu, wydarzeń). | `pl.luau:2805`, użyta w `CharacterWindow/init.luau:241` | Niska |
| 15 | **55 przypadkowych kolorów hex** poza `Data/UiPalette` (wbrew zasadzie S135). Kolor nie mówi o rzadkości: „Legenda Vaelthornu”, „Mistrz Areny” i „Pogromca Czterech” mają ten sam `#FF9F1C`. | `Data/Titles.luau:48, 258, 293`; `docs/DECYZJE.md:4889` | Średnia |
| 16 | **Powtórzone słowa:** Strażnik ×5 (ścieżka, Bram, Ksiąg, Kurhanu, Szronu), Pogromca ×5, Gladiator vs Gladiator Brązu, Czempion vs Czempion Vaelthorn, Weteran ×3. Na tabliczce nie da się ich odróżnić. | `pl.luau:2828-2834, 4608, 8700, 9127, 9138, 9326, 11321-11322` | Średnia |
| 17 | **Tytuł „VIP”** łamie poważne fantasy i pokazuje nad głową, że ktoś płaci. | `Data/Titles.luau:144`; `pl.luau:8412` | Średnia |
| 18 | **Tytuły kupione za ◆** (100–250) wyglądają nad głową tak samo jak zdobyte. „Strażnik Ksiąg” za 100 ◆ = ten sam prestiż co „Pogromca Smoka”. | `Data/Cosmetics.luau:392-396` | Średnia |
| 19 | **Domyślny tytuł = ścieżka** („Berserker”, „Traper”). Większość graczy nosi tytuł niczym niezasłużony, więc tytuły nie znaczą prestiżu. Mag ma 2 tytuły ścieżek, reszta klas po 3. | `Logic/Titles.luau:192-201`; `Data/Paths/Mage.luau:999` | Niska |
| 20 | Nad głową zwykły napis 14 px, bez ozdobnika dla rzadkich tytułów. Prestiżu nie widać z 10 metrów. | `src/shared/Config.luau:150`; `src/client/Controllers/NameplateController.luau:336-353` | Średnia |
| 21 | Podczas pauzy tytuły osiągnięć mają tylko starzy gracze; nowi nie mogą ich zdobyć. | `Logic/Titles.luau:86-92` + `Config.luau:1154` | Niska |

**Czemu stary mechanizm był zły:** liczył wszystko, ale niczego nie nagradzał (64% pustych), nie miał ani jednego wyzwania
ani sekretu, dublował tytuły, mieszał konto z postacią, a przy wejściu zalewał toastami za rzeczy, które gracz zrobił
mimochodem. Był to raport z liczników, nie powód, żeby wrócić do gry.

## (c) Nowy mechanizm: „Kronika Czynów”

**Zasada:** liczby żyją w księdze statystyk, a czyny to krótka lista rzeczy wartych opowiedzenia. Każda liczba w księdze
pokazuje swój następny próg, więc statystyki i czyny to jedno okno.

### Kategorie (6 zakładek po lewej, jak w księdze)
1. **Czyny** (nowa pierwsza zakładka): „Najbliższe 3”, „Ostatnio zdobyte”, pasek Chwały i nagrody za punkty.
2. **Walka**: progi liczników (zabójstwa, Elity, uniki, PvP, arena) i wyczyny (bez śmierci, na czas, solo).
3. **Bestiariusz**: stopnie wpisów (jak teraz) i komplety krain.
4. **Wyprawy** (Odkrywanie + Bossowie): bossowie, mapy, jaskinie, kryjówki, punkty widokowe, sekrety.
5. **Rzemiosło**: kowal, alchemia, zbieractwo, ryby.
6. **Wspólnota i Droga**: fabuła, grupa, gildia, wydarzenia (Krwawy Księżyc, Inwazja). Bez nagród za znajomych, listy i handel (do nabicia).

### Progi i punkty
- **Wszystko na koncie** (jak konto w WoW): liczniki sumują się ze wszystkich postaci, czyn zdobywa się raz. Wyjątek: poziom
  i fabuła liczą najlepszą postać. Koniec przełącznika Konto/Ta postać.
- **4 rangi czynu:** Brązowy 10 pkt, Srebrny 25, Złoty 50, Legendarny 100 (kolor ramki ikony). Cele maks. ok. 100–150 h gry
  zwykłej (200 000 zabójstw → 25 000).
- **Ok. 110 czynów:** ok. 45 progów liczników (3 na licznik zamiast 5), 30 wyczynów, 15 sekretów, 20 Droga i Wspólnota.
- **Chwała (punkty) ma cel:** nagrody za sumę punktów co 250 (jak „Achievement Points” w WoW i kamienie w grach Roblox):
  250 ramka portretu, 500 ślad kroków, 1000 tytuł „Kronikarz”, 2000 skórka wierzchowca, 3000 tytuł legendarny „Żywa Legenda”.
- **Każdy czyn coś daje**, choćby drobiazg: ikona do profilu, emotka, ramka czatu, kolor imienia w czacie, wpis w Kronice.
- **Bez pay2win:** zero mocy i zero ◆ w nowych czynach. Wygody tylko kosmetyczne lub organizacyjne: dodatkowy zapis zestawu
  stroju, dodatkowa zakładka magazynu (1500 Chwały).

### Jak gracz widzi postęp
- **Okno:** pierwsza zakładka „Czyny” na starcie pokazuje 3 najbliższe czyny (najwyższy % postępu) z paskiem i nagrodą.
  Jedna linia na wiersz: ikona, nazwa, pasek, nagroda; opis i warunki pod (i).
- **Księga statystyk:** każda karta ma mały pasek do następnego progu („Zabite potwory 12 430 · do 25 000 ▸ Ramka Łowcy”).
- **HUD:** bez ręcznej gwiazdki. Gdy czyn jest na ≥ 90%, w trackerze pojawia się jedna zwijana linia „◈ Postrach Boru 46/50”.
  Na telefonie tylko jedna linia, zwinięta domyślnie.
- **Zdobycie:** jeden krótki toast u góry z nazwą i nagrodą (do 60 znaków), dźwięk rogu; rangi Złoty i Legendarny dają
  ogłoszenie na czacie serwera („Kael zdobył czyn Bez Strat”). Społeczny dowód jak w Margonem.
- **Rzadkość jak na Steamie:** w szczegółach „ma 4% graczy”. Daje prestiż i chęć zdobycia rzadkich.
- **Profil:** gablota 3 wybranych czynów (zamiast „3 ostatnie”) i Chwała. Gracz sam wybiera, czym się chwali.
- **Start po pauzie:** zaległe czyny przyznane po cichu, jeden list „Kronika uzupełniona: 23 czyny, 410 Chwały”, bez toastów.

### 16 przykładowych czynów

| Czyn | Kategoria · ranga | Warunek | Nagroda |
|---|---|---|---|
| Pierwsza Krew | Walka · Brązowy | Pokonaj pierwszego potwora | Ikona profilu „Miecz” |
| Postrach Dziczy | Walka · Srebrny | 25 000 potworów (konto) | Ślad kroków „Popiół” |
| Nieuchwytny | Walka · Złoty | Unik przed 500 zapowiedzianymi ciosami | Tytuł „Nieuchwytny” (Epicki) |
| Czysta Robota | Walka · Złoty, wyczyn | Elita II pokonana bez spadku poniżej 50% HP | Ramka czatu „Hartowana Stal” |
| Upadek Grimroka | Wyprawy · Brązowy | Pokonaj Grimroka | Portret Grimroka do gabloty |
| Bez Strat | Wyprawy · Złoty, wyczyn | Morvane, nikt w grupie nie zginął | Tytuł „Niezłomny” (Epicki) |
| Ognisty Wyścig | Wyprawy · Legendarny, wyczyn | Loch Azgora w mniej niż 12 min | Efekt broni „Żar” |
| Pogromca Praojca | Wyprawy · Złoty | Pokonaj Hrimvalda (boss świata) | Tytuł „Pogromca Praojca” (Epicki) |
| Widok z Grani | Wyprawy · Srebrny | Odwiedź 8 punktów widokowych | Emotka „Zachwyt” |
| Szept Kurhanu | Wyprawy · Złoty, sekret | Znajdź ukrytą komnatę w jaskini Szczytów | Latarnia na plecy (kosmetyk) |
| Kartograf | Wyprawy · Złoty | Wszystkie mapy podróży | Tytuł „Kartograf” (Rzadki) |
| Znawca Szczytów | Bestiariusz · Legendarny | Każdy wpis Szczytów na III stopniu | Tytuł „Znawca Szczytów” (Legendarny) + sztandar w domu |
| Ręka Mistrza | Rzemiosło · Złoty | Ulepsz przedmiot do +9 | Tytuł „Mistrz Kuźni” (Epicki) |
| Cierpliwa Wędka | Rzemiosło · Brązowy | Złów 100 ryb | Wygląd wędki „Brzozowa” |
| Pięcioro | Wspólnota · Srebrny | 10 bossów w pełnej grupie 5 osób | Emotka grupowa „Toast” |
| Pierwsza Wiosna | Droga · Legendarny | Ukończ fabułę | Tytuł „Cierń Vaelthornu” (Legendarny) |

### Połączenie z księgą statystyk i bestiariuszem
- Księga to „liczby”, Kronika to „czyny”: progi liczników są jedną kolumną danych (`goal`), widoczną w obu miejscach.
- Bestiariusz zostaje sobą: stopnie odkrywają wiedzę o potworze (poziomy, łupy, słabości). Komplet krainy = czyn
  Legendarny z tytułem „Znawca …”. Premia +% obrażeń do decyzji (pytanie 3).

## (d) Tytuły: co zmienić

1. **4 rzadkości z kolorem z `UiPalette`** zamiast 55 hexów: Zwykły (kremowy), Rzadki (błękit), Epicki (fiolet),
   Legendarny (złoto + ozdobnik „◆ Tytuł ◆” i delikatna poświata). Czasowe z dopiskiem „jeszcze 3 d”, sezonowe z sezonem.
2. **Katalog wszystkich tytułów** w Plecaku: zdobyte na górze, niezdobyte szare z kłódką, pod (i) dokładnie skąd
   („Czyn: Bez Strat”, „Fabuła: Rozdział III”, „Sezon areny: Złoto”). Licznik „14 / 55”, filtr „Mam / Wszystkie”,
   podgląd tabliczki nad głową.
3. **Jeden system:** każdy tytuł z gry pochodzi z czynu (`req.kind = "achievement"`). Poziom, fabuła i PvP stają się
   czynami, które dają te tytuły. Zostają osobno tylko kupione, czasowe i sezonowe.
4. **Prestiż tylko z gry:** kupione tytuły najwyżej Rzadkie i z dopiskiem „z garderoby” w szczegółach. Legendarne tylko za
   trudne czyny, Salę Sław (pierwsza dziesiątka 100. poziomu w klasie, tytuł stały „Z Sali Sław”) i Mistrza Areny.
5. **Zmienić nazwy:** „VIP” na „Mecenas Vaelthornu”; usunąć powtórzenia (Strażnik ×5, Pogromca ×5, Weteran ×3,
   Gladiator, Czempion), żeby każdy tytuł był jedyny.
6. **Domyślnie bez tytułu** zamiast tytułu ścieżki (ścieżka zostaje do wyboru jako Zwykły). Wtedy tytuł nad głową coś znaczy.
   Dodać 3. tytuł ścieżki Maga razem z 3. ścieżką.
7. **Tabliczka:** tytuł 14 → 15 px, kolor rzadkości, ozdobnik Legendarnego; po najechaniu albo dotknięciu nicku pokazuje
   się dymek „Tytuł · czyn · ma 2% graczy”.
8. **Czasowe zostają** (tydzień, Krwawy Księżyc, turniej): to dobry powód powrotu. Termin widać w katalogu.

## (e) Pliki do zmiany w fazie 2

- Dane: `src/shared/Data/Achievements.luau` (nowa lista, rangi, wyczyny, sekrety), `Data/Titles.luau` (pole `tier`,
  nazwy, `req`), `Data/UiPalette` (kolory rzadkości), `Data/Cosmetics.luau` (nowe nagrody), `Data/Seasons.luau:124`
  (punkty za czyn), `Config.luau:1143-1162`, `Data/Localization/pl.luau` i `en.luau`.
- Logika: `Logic/Achievements.luau` (konto zamiast konto/postać, zdarzenia wyczynów), `Logic/AchievementView.luau`
  (najbliższe, gablota, rzadkość), `Logic/Titles.luau` (katalog z zablokowanymi, `sourceOf` z nazwą czynu),
  `Logic/StatsBook.luau` (następny próg), `Logic/Nameplate.luau`.
- Serwer: `Services/AchievementService.luau` (cichy catch-up, list zamiast toastów, wyczyny: śmierć w grupie, czas lochu),
  `Services/TitleService.luau`, `Services/ProfileService.luau`, źródła zdarzeń wyczynów (loch, boss, DeathService).
- Klient: `UI/Screens/AchievementsWindow/*` (zakładka Czyny, paski w Stats), `CharacterWindow/TitleChooser.luau`,
  `CharacterWindow/init.luau:241`, `Hud/QuestTracker.luau`, `Hud/AchievementToast.luau`, `ProfileWindow.luau`,
  `Controllers/NameplateController.luau`, `Controllers/AchievementController.luau`, `UI/TitleText.luau`.
- Testy i dokumenty: `tests/achievements.spec.luau`, `tests/titles.spec.luau`, `tests/statsbook.spec`, `docs/DESIGN.md` §20b,
  `docs/DECYZJE.md`.

## (f) Pytania do właściciela

1. **Czy wszystkie czyny mają być wspólne dla konta (zdobywasz raz, liczy się praca wszystkich postaci)?**
   Rekomendacja: TAK. Prościej, czytelniej, zachęca do drugiej postaci; poziom i fabuła liczą najlepszą postać.
2. **Czy czyny mają dawać Smocze Odłamki?** Rekomendacja: NIE w nowych czynach (tylko kosmetyki i Chwała). Kto dostał
   ◆ przed pauzą, ten je zatrzymuje. Waluta premium zostaje czysta, a nagrody są widoczne na postaci.
3. **Czy bestiariusz ma dalej dawać +1% obrażeń na wpis (do +3% na rodzinę)?** Rekomendacja: zamienić na wiedzę
   i wygląd (słabości, łupy, sztandar krainy). Wtedy żaden czyn nie daje mocy i nie trzeba go balansować.
