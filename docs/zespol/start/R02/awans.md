# start-R02: paczka `awans` (karta awansu, odblokowania, HUD z poziomem)

Audyty: AUDYT-systemy P1–P7, AUDYT-godzina P4 (makieta_1) i P6, AUDYT-wow P3, P5, P6.

## Co zrobiono
- **Karta awansu** (`UI/LevelUpCard`): żelazna karta u góry (klasa `levelUp` w `Logic/NoticeQueue`: 3,5 s, walka jej
  nie wstrzymuje, nie zasłania środka, zwija się przed zniknięciem). „Poziom N”, żetony (statystyki, ★ kierunek,
  ⚔ umiejętność, 🎁 prezent, ikony odblokowań, maks. 5), „Rozdaj ›”, (i) z pełnymi zdaniami, linia „Następny poziom /
  Za 2 poziomy: …”, na poz. 5 „Jutro: dzień N nagrody, loch od poz. X”. Zastępuje toasty awansu, punktów i prezentu
  (`NotificationController` oddaje toast prezentu karcie).
- **Karty „Nowe!”** (`UnlockController`, klasa `unlock`: czeka na koniec walki do 10 min, stoi 15 s): ikona, 1 linia,
  „Pokaż” (okno albo mapa na lochu / kurhanie bossa świata). Pełna lista w `Logic/Unlocks` (kierunki 2,
  błogosławieństwo 3, poczta 5, loch 10 z radą „zalecany poz. 18, najlepiej w drużynie”, gildia 10, ostrzeżenie 19,
  zakładanie gildii / wierzchowce / arena 20, boss świata 70, łowienie przy pierwszej wędce). Wersje `.touch` mówią
  „≡ → ⋯”.
- **„!” na koncie** (`account.settings.unlockFresh`) i **zdanie przy pierwszym otwarciu** 13 okien
  (`account.settings.seen`, `Logic/FirstTime`, `UI/FirstTimeState`, walidacja w `SettingsService`).
- **HUD rośnie z poziomem** (`Logic/HudReveal.view`, `Config.Onboarding.hud`): po samouczku Mapa i Questy, Sklep
  i Grupa od 3, Gildia od 10 albo w gildii, poczta od 5 (wcześniej, gdy czekają paczki); arena / wierzchowce / VIP
  ukryte, od 18 szare z 🔒 i poziomem (klik mówi, kiedy się otworzy). Nowy przycisk pulsuje 3 s z dymkiem
  (`UI/HudIntro`).
- **Linia „Poz. N: … ›”** nad prawym końcem paska EXP (PC), lista pod podpowiedzią (`Unlocks.nextReward`).
- **Nagroda dnia**: okno otwiera się samo raz (pierwszy dzień po samouczku, `seen.loginAuto`); skrzynia 7. dnia
  zawsze Heroik (`Data/LoginReward`, wpis w `balance_reasons`, T-LR5 ≤ 30%), obramowana złotem od 1. dnia.
- „punkt kierunku” w tekstach; usunięte nieużywane klucze toastów awansu.

## Decyzje
- Karta awansu to `banner` (góra ekranu), karty „Nowe!” to `card` (róg) — awans widać od razu, odblokowanie nie
  ginie w walce.
- Loch na karcie ma radę z poziomu bossa − 2 (`Unlocks.DUNGEON_ADVICE_GAP`), nie zmienia poziomu wejścia.
- Linia następnej nagrody stoi NAD paskiem EXP (pasek leży na dole ekranu, pod nim nie ma miejsca); na telefonie brak.

## Pliki wspólne
`Localization/pl.luau`, `en.luau` (blok `-- start-R02 awans`), `Config.luau` (`Onboarding.hud`, `hudPeek`),
`Types.luau`, `AccountSchema.luau`, `tools/balance_reasons.luau`, `tests/textcaps.spec.luau` (usunięty przypadek
po skasowanym toaście), `tests/onboarding.spec.luau`, `wiki/src/data/meta.json`.

## Co zostało
- Bez Studio: układ karty (500×168), dymek HudIntro pod przyciskiem i linia nad paskiem EXP niewidziane.
- „Jutro: …” przy wyjściu z gry (audyt wow P6) — tylko na poz. 5.
