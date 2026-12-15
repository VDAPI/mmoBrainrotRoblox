# Wdrożenie: tytuły (powroty, faza 2, 2026-12-15)

Gałąź `powroty/tytuly`. Źródło: `docs/zespol/powroty/audyt/osiagniecia/RAPORT.md` §d + `makieta2.png`.

## Decyzje (do `docs/DECYZJE.md`)
- Tytuł ma `rarity` ("common" | "rare" | "epic" | "legendary"); kolor tylko z `Data/UiPalette.titleRarity`
  (kremowy, błękit, fiolet, złoto; pary kontrastu na desce i na kafelku HUD w `PAIRS`). Pole `color` w `Data/Titles`
  zostaje, ale jest wyliczane z rzadkości (czytelnicy bez zmian). Typ: `Titles.Rarity` (Logic) / `TitleData.Rarity`.
- Legendarny rysuje się „◆ Nazwa ◆” (`Titles.decorate`) z ciepłym obrysem na tabliczce; tytuł na tabliczce 14 → 15 px.
- Domyślnie brak tytułu: `Titles.shown` pokazuje tylko wybrany i odblokowany tytuł. Postać, która nigdy nie wybierała
  (`character.title == nil`), traci tytuł ścieżki bez migracji; wybrany ręcznie (także tytuł ścieżki) zostaje. Tytuł
  czasowy nadany postaci bez wyboru nadal zakłada się sam (GrantTimed).
- Kupione tytuły (◆, VIP, płatna ścieżka przepustki) mają `bought = true`, najwyżej Rzadkie, w katalogu dopisek
  „kupiony” i notka pod (i). Tytuły za Żetony Areny i Znaki Łowcy to nagrody gry, nie kupione.
- Nazwy bez powtórzeń (test): Czempion → Bohater (poz. 75), Strażnik Bram → Obrońca Bram, Pogromca Smoka → Smokobójca,
  Pogromca Praojca → Zguba Praojca (tytuł; nazwa czynu bez zmian), Gladiator → Fechmistrz, Strażnik Ksiąg → Skryba,
  Strażnik Szronu → Wartownik Mrozu, Weteran Ristalle → Lew Ristalle, Weteran Sezonu Szronu → Ocalały z Sezonu Szronu,
  VIP → Mecenas Vaelthornu (EN: Hero, Defender of the Gates, Blademaster, Scribe, Lion of the Ristalle, Survivor of the
  Season of Frost, Patron of Vaelthorn). Id bez zmian, zapisy graczy działają.
- Katalog (`Titles.catalog`): wszystkie tytuły, które ta postać może kiedyś nosić (tytuły ścieżek innych klas
  pominięte), grupy rzadkości od Legendarnego, w grupie zdobyte pierwsze. „Skąd” (`Titles.sourceOf`): własne
  `source` wpisu albo domyślne z `req.kind` z nazwą (questu, ścieżki, czynu `ach.<id>.name`, progu areny); brakujący
  klucz nazwy → `title.src.<kind>.any`, więc nowe/zmienione czyny Kroniki nigdy nie pokażą „{name}”.
- Sekcja tytułu w Plecaku pokazuje się od początku (katalog jest celem), nie dopiero po pierwszym tytule.

## Co zrobiono
- `Data/Titles`: `rarity` dla 55 tytułów, `bought`, `source` (tygodniowy, Krwawy Księżyc, turniej, sklep areny,
  Łowczy, 99. zlecenie, przepustka darmowa/płatna, samouczek), `secret`, `RARITIES`, `rank`; kolor z palety.
- `Logic/Titles`: `shown` bez tytułu ścieżki, `catalog`, `counts`, `decorate`, `sourceOf` z nazwami i fallbackiem;
  usunięte `choices` i `pathTitle` (martwe po zmianie).
- `UI/Screens/CharacterWindow/TitleChooser`: katalog wg makiety 2 (Wszystkie / Mam, „Odblokowane 14 / 55”, grupy
  rzadkości w kolorze, wiersz: nazwa w kolorze rzadkości lub wyszarzona, „skąd” pod spodem, „Noszony” / „zablokowany”,
  (i) z rzadkością i źródłem; po prawej podgląd tabliczki nad głową z imieniem postaci, szczegóły i jeden przycisk
  Noś tytuł / Zdejmij tytuł / Nie zdobyty). Dotyk: podgląd jako pasek nad listą, przyciski 44 px.
- `NameplateController`, `Logic/Nameplate` (`titleRarity` → `titleGlow`), `UI/TitleText` (`shown`, `source`),
  `Config.Nameplate.titleSize` 15, `UiPalette.titleRarity` + pary, `TitleService` (komentarze), `CharacterWindow/init`,
  `Logic/CharacterSections` (komentarz), teksty pl/en (blok `-- powroty/tytuly 2026-12-15` przy `title.src.*`).
- Testy: `tests/titles.spec` (katalog, kolejność, nowe wpisy same w katalogu, źródła i ich nazwy w obu językach,
  kupione ≤ Rzadki, unikalne nazwy, brak „VIP”, ◆), `tests/nameplate.spec` (poświata legendarnego).
- `docs/JAK-DODAC.md`: wpis „Tytuł” (nowy) i poprawiony „Tytuł ścieżki”.
- `tests/paywall.spec` (S123): kupiony tytuł może nieść też pola wyglądu `rarity`, `bought`, `source` (nadal bez mocy).
- Licznik „Odblokowane X / Y”: Y = tytuły tej postaci (bez tytułów ścieżek innych klas), np. 47 zamiast 55.

## Pliki wspólne ruszone
`Data/Localization/pl.luau`, `en.luau` (blok + zmiana wartości nazw tytułów, `cosmetic.title_*` i `vip.benefit.title`),
`Data/UiPalette.luau` (`titleRarity` + pary), `Config.luau` (`Nameplate.titleSize`).

## Co zostało
- Wiki: `titles.json` nadal ma `color` (teraz z rzadkości); pole `rarity` na wiki wymaga `Schema.rec` + buildera
  (`tools/WikiData/Basics.titles`) i `npm run data` przy scalaniu. Teksty wiki ze starymi nazwami tytułów do przejrzenia.
- §d.3 (poziom, fabuła, PvP jako czyny Kroniki) i Sala Sław: robi agent Kroniki Czynów (jego tytuły w bloku na końcu
  `Data/Titles` z `rarity` i `source` pojawią się w katalogu same).
- Dymek „ma 2% graczy” po najechaniu na nick (§d.7): brak danych o odsetku graczy, nie zrobione.
- 3. tytuł ścieżki Maga: razem z 3. ścieżką Maga (osobna sesja klasy).
