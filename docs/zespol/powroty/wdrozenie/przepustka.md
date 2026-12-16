# Wdrożenie: przepustka sezonowa („Przepustka 2.0”), 2026-12-15

Gałąź `powroty/przepustka`. Raport: `docs/zespol/powroty/audyt/przepustka/RAPORT.md` (+ `makieta.png`).

## Decyzje (do `docs/DECYZJE.md`)

- **Sezon 1 trwa 12 tygodni** (koniec 2027-01-25 00:00 UTC), **sezon 2 „Sezon Wilczej Nocy”** (`s2`) zaczyna się w tej
  samej chwili i trwa 8 tygodni. Kolejny sezon zawsze startuje w poniedziałek końca poprzedniego (test
  `season.spec`: brak dziury między sezonami).
- **50 stopni po 1000 pkt**, nagroda na każdym stopniu obu ścieżek. Płaszcz Przynęty tylko na darmowej ścieżce
  (test `paywall.spec` „11.”: premium nigdy nie daje `lure`); wypełniacze premium to Kamienie Powrotu ×5.
- **Premium 550 ◆** (= paczka 499 R$, `Data/Products.seasonPass`); cena nie wpływa na punkty (S152 bez zmian).
- **Punkty (cel: 1 h ≈ 1000 pkt/dzień):** potwory do 300 pkt/dobę UTC (było 400) z toastem raz dziennie, limit
  narastający 7000 × tydzień (było 6500), **pierwsze zwycięstwo dnia +150** (boss lochu, boss świata, wydarzenie świata,
  Krwawy Księżyc, wygrany mecz areny: zdarzenie `arenaWin` bez własnych punktów), **7 wyzwań tygodnia po 300**
  (rotacja puli 12 z `Seasons.CHALLENGES`, liczone z tych samych zdarzeń co punkty, nie wygasają do końca sezonu,
  zaliczane automatycznie bez odbioru). Nadrabianie ×1,5 tylko na punktach bazowych (premie płaskie bez mnożnika).
- **Gwiazdy sezonu:** punkty ponad limit tygodnia i po 50. stopniu nie przepadają, tylko idą w gwiazdy (2000 pkt =
  ★); 10 gwiazd daje kosmetyk `star` sezonu (aura: `aura_s1_starfrost`, `aura_s2_starnight`), od razu i raz. Czysto
  wygląd. Toast „limit tygodnia” mówi teraz prawdę (punkty idą w gwiazdy), po 50. stopniu nie pokazuje się wcale.
- **Osiągnięcia → czyny Kroniki:** źródło `achievement` usunięte, w jego miejsce `deed` (50 pkt) przez
  `SeasonService.Deed(player, n)`. Daje punkty i pokazuje się w zakładce „Punkty” tylko przy
  `Data/Seasons.DEED_ACTIVE = true` (teraz `false`, bo osiągnięcia są wstrzymane). Hak siedzi w AchievementService w
  miejscu starego wywołania; Kronika (inny agent) przełącza flagę, gdy ruszy.
- **Pety przepustki** (s1: Śnieżny Szczeniak, Lodowy Wilk; s2: Szczenię Wilka, Nocna Sowa, Wilk Zmierzchu) noszą
  istniejący szkielet (`Data/PetModels.MODEL`: psowate → `pet_hound`, sowa → `pet_owl`) we własnych kolorach i mają
  własną parę premii w limitach `Data/PetBonuses` (bez statystyk walki), jak pety ze sklepu.
- **Test ekonomii zestawów dnia** (`tests/dailies.spec`): przepustka 550 ◆ to 19 tygodni pełnych zestawów (było 27);
  próg 20 → 18 (nadal dłużej niż sezon).
- **Model tempa** (`Balance.targetsS152`) liczy standardowy sezon `Balance.seasonDef()` (ostatni w danych, 8 tygodni):
  1 h od tygodnia 1 → 45–50 stopni (model: 50 w 8. tygodniu, każdy dochodzi do limitu), 2 h → koniec w tygodniu 7–8,
  4 h → nigdy przed 8. (limit), 2 h od tygodnia 5 → co najmniej 40, potwory ≤ 50% (model 22–30%). Wpis powodu
  `Seasons:*` sesja `2026-12-15`.

## Gracze trwającego sezonu 1 (przeliczenie 40 → 50)

- **Bez przeliczania punktów i stopni.** Stopień to dalej `punkty / 1000`, więc gracz na 23. stopniu zostaje na 23.
  Zmienia się tylko górna granica: 40 → 50 (`Season.tierOf` i `sanitize` przyjmują 1..50).
- **Odebrane nagrody zostają odebrane:** mapy `free` / `prem` trzymają numery stopni, a nagrody sezonu 1 zostały na
  swoich stopniach: wszystkie kosmetyki 1..40 obu ścieżek i wszystkie parzyste stopnie darmowe 2..40 (z tymi samymi
  wypełniaczami: Kamienie ×3 i godzina Płaszcza na zmianę; test „season 1 keeps what its players claimed”). Nowe
  nagrody doszły na nieparzystych stopniach darmowych i na 41..50 obu ścieżek, więc gracz po prostu ma więcej do
  odebrania (wstecz też, np. stopień 1, 3, 5 darmowej).
- **Płaszcz z premium:** nieodebrane stopnie premium, które dawały Płaszcz, dają teraz Kamienie ×5; kto Płaszcz już
  odebrał, ten go ma (stopień oznaczony jako odebrany).
- **Gracz, który był na 40. stopniu** (limit 6500 × 7 = 45 500 > 40 000): ma 40 000 pkt i od razu zbiera dalej do 50.
  Punkty utracone wcześniej przez sufit 40. stopnia nie wracają (nie były zapisywane).
- **Kto kupił premium za 800 ◆**, ma je dalej (pole `premium`); nowa cena dotyczy nowych zakupów. Zwrotu różnicy nie ma
  (decyzja do potwierdzenia przez właściciela, jeśli chce rekompensaty).
- Nowe pola stanu (`dayPts`, `win`, `over`, `star`, `ch`) dodaje reconcile (`AccountSchema`) i `Season.sanitize`; bez
  migracji.

## Co zrobiono

- Dane: `Data/Seasons` (s1 12 tyg. i 50 stopni, s2, `track()`, POINTS bez `achievement` + `deed`/`firstWin`/`challenge`,
  `EVENTS`, `FIRST_WIN`, `CHALLENGES`, `LIMITS` 300/7000/dayGoal 1000, `STARS`, `DEED_ACTIVE`), `Data/Cosmetics`
  (10 nowych s1 + 31 s2 + 2 aury gwiazd; stroje s2 przez `restyle`), `Data/CosmeticStyles` (10 nowych stylów aur,
  śladów i efektów broni), `Data/Emotes` (`howl`, `wolfbow`), `Data/Titles` (7 tytułów z `rarity` + pole typu),
  `Data/Products` (550), `Data/PetModels` i `Data/PetBonuses` (5 petów).
- Logika: `Logic/Season` (stan z gwiazdami, dniem, pierwszym zwycięstwem i wyzwaniami; `add` zwraca `AddInfo`;
  `challenges`, `challengeRows`, `openEarlier`, `stars`, `starDue`, `markStar`, `today`), `Logic/SeasonView` (pola
  gwiazd, dnia, tygodnia i wyzwań; `shownSources`, `forecast`, `previewTier`, `nextLook`), `Logic/WorldLayout.season`
  (podgląd, stopka, wyzwania; telefon bez stopki).
- Serwer: `SeasonService` (toast limitu potworów raz dziennie, toasty pierwszego zwycięstwa, wyzwań i gwiazd, kosmetyk
  gwiazd, `Deed`), `ArenaService` (`arenaWin`), `AchievementService` (`Deed` zamiast `Add("achievement")`).
- UI: `Screens/SeasonPass` przebudowane wg makiety (nagłówek z pierścieniem stopnia i paskiem, zakładki Nagrody /
  Wyzwania n/7 / Punkty, „Dziś: x / 1000 pkt”, duży podgląd nagrody po lewej (telefon: arkusz od dołu po dotknięciu),
  pas stopni, zwinięte wyzwania pod pasem, stopka z celem, „Odblokuj premium ◆ 550” i „Odbierz (n)”; wiersze liczb z
  kolumną po prawej), `Hud/SeasonButton` (cienki pasek postępu stopnia / gwiazdy, wyzwania w dymku),
  `SeasonPassBuy` (linia „do końca d dni: ok. n stopni więcej”).
- Teksty pl/en (blok `-- powroty/przepustka 2026-12-15` przy kluczach przepustki), usunięte martwe `season.endsIn`,
  `season.source.achievement`.
- Testy: `season.spec`, `seasonview.spec` (nowe: wyzwania, pierwsze zwycięstwo, gwiazdy, dzień, prognoza, ciągłość
  sezonów, zachowanie nagród s1), `paywall.spec` (premium bez Płaszcza, aura gwiazd, `rarity` tytułu),
  `cosmetics2.spec` (31 emotek), `dailies.spec` (próg 18), `worldlayout.spec` (3 zakładki, stopka), model `Balance.luau`.
- Docs: `docs/JAK-DODAC.md` (wpis przepustki), `docs/SKLEP-ID.md` (wygenerowany `tools/shop_report.luau`),
  `tools/balance_report.luau` (opis modelu).

## Co zostało

- `docs/DESIGN.md` §21b opisuje jeszcze 40 stopni i 800 ◆: do przepisania przy scalaniu (liczby jak wyżej).
- Wiki nieregenerowana (`npm run data` przy scalaniu; kosmetyki sezonu mają `wiki = false`).
- Ikony PNG nowych kosmetyków: na razie glify na kolorze (jak reszta bez grafiki, `UiArt.cosmetic`).
- HUD ❖ dalej pokazuje się tylko z nagrodą do odebrania (decyzja właściciela z 2026-10-31 o mniejszym HUD); postęp
  widać na cienkim pasku pod nim i w kafelku menu.
- Rekompensata dla kupujących za 800 ◆ (jeśli właściciel chce): poza zakresem.

## Scalenie z main: Pety A (2026-12-15, `merge-powroty`)
- Pety A wymagają kategorii i wzrostu każdego peta. 5 petów sezonowych przepustki dostało je w `Data/PetLevels` poniżej
  darmowego najlepszego w kategorii: snowpup skarb (złoto 2→12, mróz 2→6), icewolf droga (ruch 2→8, mróz 3→6), wolfpup
  droga (ruch 1→7, łup 1→4), nightowl łowy (EXP 1→6, błyskawica 2→6), duskwolf skarb (złoto 2→11, ogień 3→6).
