# Wdrożenie: nagroda za logowanie, powroty, „Co nowego” (powroty/logowanie, 2026-12-15)

Gałąź `powroty/logowanie`. Raport audytu: `docs/zespol/powroty/audyt/logowanie/RAPORT.md` (+ `makieta.png`).

## Decyzje (do `docs/DECYZJE.md`)

- **Kalendarz Wędrowca zamiast serii 7 dni.** 28 pól na konto; każdy dzień z odbiorem przesuwa o 1 pole, przerwa nic
  nie zabiera. Pola powtarzają rytm 7 dni z S100 (pole f = dzień (f − 1) % 7 + 1), więc tydzień kosztuje tyle co
  dawniej; skrzynia klasowa na 7/14/21/28. Po polu 28 nowy kalendarz (`account.login.cycle` + 1).
- **Kosmetyki kamieni milowych (tylko wygląd).** 14: nowy tytuł „Wierny Wędrowiec” (`title_faithful`, `obtain.login`,
  `rarity = "rare"`); 21: ślad z puli `trail_spark`/`trail_mist`; 28: kosmetyk cyklu z puli istniejących wyglądów
  (`outfit_lc_shade_night`, `frame_runic`, `outfit_lc_wanderer_indigo`, `levelup_runes`, `aura_frost`, `frame_thorns`), rotacja co cykl.
  Posiadany ustępuje następnemu z puli, którego konto nie ma; wszystkie posiadane: esencja jak zapas skrzyni.
- **Płomień = jedna seria dni (`Logic/DayStreak`, `account.dayStreak`).** Złoto pola +10% od 3 dni pod rząd, +20% od
  7. Przerwa gasi tylko płomień. Jedynym miejscem, które zapisuje serię, jest `LoginRewardService.TouchStreak`
  (wołane przy `CharacterService.CharacterEntered`). Gracz widzi jedno słowo „Seria dni” (kalendarz liczy „Dzień N z 28”).
- **Mikstury od 70: 2 + 2 Wielkie** (było 1 + 1). Model balansu liczy z najwyższym płomieniem; najdroższy dzień 1–6 to
  0,16 h dochodu (Mag 80, dzień 5), więc cel T-LR2 podniesiony z 0,12 do 0,17 h; tydzień 0,22–0,51 h (cel 0,15–0,6).
- **Migracja bez straty.** Zapis S100 `{ day = 0..7, last }` czyta się jako to samo pole pierwszego kalendarza
  (`cycle` dochodzi przez reconcile); po dniu 7 gracz idzie na pole 8, nie na 1.
- **Jedna kolejka powitań (`EntryController`).** Po ekranie wczytywania (`VaelUiReady`), wczytaniu świata,
  przerywniku i samouczku, przy pustym ekranie (bez okna i modala) + 1 s: karta nagrody → karta „Witaj” → list „Co
  nowego”; zawsze jedna rzecz naraz. Karty idą przez `UI/Notify` (nowa klasa `welcome`, najniższa z kart, róg prawy
  dolny, żelazo jak każda karta HUD, nie drewno: HUD żelazny wg GUST). Karta stoi 20 s, potem zwija się do ☆ z „!”.
- **Karta nagrody: 1 kliknięcie.** Tytuł „Kalendarz: dzień 9 z 28”, ikony nagrody z podpowiedziami, „Kalendarz” i
  „Odbierz”; po odbiorze pokazuje, co przyszło, i znika po 2,5 s. Telefon: linia w strefie M, dotknięcie otwiera arkusz
  z „Odbierz”.
- **Powroty.** Przerwa 3+ dni (`Config.Returning.welcomeDays`): karta „Witaj po N dniach!” z prezentem 3 + 3 mikstury
  poziomu i 1 Kamień Powrotu (`ClaimWelcome`, poczta przy pełnym plecaku) i „Prowadź” do celu śledzonego questu. 7+ dni:
  dodatkowo premia ×2 EXP (bez zmian) i list „Co nowego” sam. Prezent też dla 7+ (odstępstwo od raportu, który dawał go
  tylko przy 3–6 dniach: karta „Witaj” jest jedna dla obu przypadków). Toast „Witaj z powrotem” przy wejściu usunięty
  (kartę widać i tak).
- **„Co nowego” sam tylko po 7+ dniach**; wszyscy inni widzą „!” na kafelku menu, dopóki jest nieprzeczytany wpis.
  Wpis 1 opisuje teraz drewniane okna (był „pergamin w żelaznej ramie”); nowy wpis 8 „Kalendarz Wędrowca” (15.12.2026).
- **Nazwa:** kafelek, okno i poczta „Kalendarz Wędrowca” (en „Daily Calendar”: „Wanderer's Calendar” ma 19 znaków,
  limit kafelka 18).

## Co zrobiono

- Dane i logika: `Data/LoginReward` (FIELDS 28, `milestones`, `flame`, mikstury 70+), `Logic/LoginReward` (stan z
  `cycle`, `status` bez zerowania, `weekday`, `weekOf`, `toChest`, `flamePct`, `flameMax`, `flameArgs`, `milestone`,
  `cosmeticPlanned`, `cosmeticFor`, `calendar`, `contents(…, flamePct)`), `Logic/Returning` (`away`, `gift`, `daysAway`,
  `arrive`, `letterDue`, `gift`), `Config.Returning.welcomeDays/welcome`.
- Serwer: `LoginRewardService` (TouchStreak przy wejściu, płomień, kosmetyk przez `CosmeticService.Grant` cicho,
  esencja za posiadany), `ReturningService` (`arrive`, `ClaimWelcome`), komendy `/login` (pole, cykl, seria, płomień),
  `/loginset 0–28`, `/loginnext`, nowa `/streakset <dni>`.
- Klient: `EntryController` (kolejka), `LoginRewardController` (karta, okno, `Flame`), `ReturningController` (karta
  „Witaj”, list tylko po 7+ dniach, `Badge` kafelka), `Hud/EntryCard` (wygląd kart), `Screens/LoginReward` (okno 7 × 4,
  telefon tydzień po tygodniu z ◀ ▶, stopka: dziś + płomień, „Do skrzyni: N · <kosmetyk>: dzień 28”, (i) ze skrzynią
  i postacią), `Hud/LoginButton` (tekst), `ScreenController` („!” kafelka „Co nowego”), `TutorialController` (nie czeka
  już na nagrodę ani list: to one czekają na samouczek), `Wardrobe` (źródło `obtain.login`).
- Usunięte: dymek „Nagroda dnia czeka: ☆ (na telefonie w ≡)”, napisy kary „Przerwa wyzerowała serię”, „Przerwa zeruje
  serię”, `login.next/.nextRestart/.reset/.day/.toast/.claimFor.short/.chest.short`, samootwieranie listu u każdego.
- Testy: `loginreward.spec` (kalendarz, migracja, płomień, kamienie milowe), `returning.spec` (powrót, prezent, list),
  `balance.spec` T-LR2, `uifit.spec` F4 (pola okna), `noticequeue.spec`, `character.spec`, `premium.spec`,
  `paywall.spec` (pole `rarity` tytułu), `shopshort.spec`.

## Pliki wspólne ruszone

`Config.luau` (Returning), `Net/Definitions.luau` (`ClaimWelcome`), `Types.luau` (login, ReturningState),
`Logic/AccountSchema.luau` (login.cycle, returning.away/gift), `Data/Localization/pl.luau` i `en.luau` (blok login +
changelog + menu.tile.login), `Data/Titles.luau` (pole typu `rarity` + tytuł `faithful` w osobnym bloku),
`Data/Cosmetics.luau` (`title_faithful`, `Obtain.login`), `Data/AdminCommands.luau`, `Logic/NoticeQueue.luau` (klasa
`welcome`), `tools/balance_reasons.luau`, `tools/balance_report.luau` (opis T-LR2), `tests/Balance.luau` (płomień w
modelu), `docs/JAK-DODAC.md` (wpis „Co się zmieniło” + nowy wpis kalendarza).

## Zostało dla scalającego

- `docs/UI-ZASADY.md` §6: kolejność kolejki ma teraz „… > lepszy przedmiot > powitanie > baner …”.
- `docs/DESIGN-15.md` §5 i `docs/DESIGN.md` §20a/§11 opisują jeszcze serię 7 dni i list u każdego.
- Wiki: `npm run data` (zmiana `Data/LoginReward`, `Cosmetics`, `Titles`).
- Kosmetyki kamieni milowych to istniejące wyglądy ze sklepu; własny „Płaszcz Zmierzchu” i ślad kroków do wymodelowania
  (raport) wejdą do pul bez zmiany kodu.

## Scalenie z main: start-R02 (2026-12-15, `merge-powroty`)
- start-R02 („okno nagrody dnia otwiera się samo raz, pierwszego dnia po samouczku”, `loginAuto` w `account.settings.seen`)
  połączone z kartą wejścia: konto, które nigdy nic nie odebrało, w chwili karty (po wczytaniu i samouczku,
  EntryController) dostaje raz okno kalendarza zamiast karty; każdego kolejnego dnia jest karta z „Odbierz”. Toast
  „nagroda czeka” z main nie wraca (zastąpiony kartą).
- Skrzynia dnia 7 zawsze Bohaterska (start-R02) dotyczy skrzyń kalendarza 7/14/21/28 (ta sama `chest.rarity`, nadal 1 na
  7 dni). Ramka mosiężna od 1. dnia: pola kamieni milowych (nasze). `NoticeQueue`: `welcome` (karta) przed `levelUp`
  (pasek) i `unlock` z main.
