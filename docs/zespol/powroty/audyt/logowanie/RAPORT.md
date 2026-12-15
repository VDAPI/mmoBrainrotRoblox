# Audyt: nagroda za logowanie i powroty (faza 1)

Zakres: nagroda dnia (`LoginRewardService`, `Data/LoginReward`, `Logic/LoginReward`, `UI/Screens/LoginReward.luau`,
`LoginRewardController`, przycisk ☆ w HUD), premia powrotu (`ReturningService`, `Logic/Returning`), list „Co nowego”
(`WhatsNew.luau`, `Data/Changelog`) i kolejność rzeczy, które wyskakują po wejściu do gry. Oferta tygodnia
(`Logic/WeeklyOffer`) nie dotyczy wejścia: to tylko lista w sklepie i garderobie, nic się samo nie otwiera.
Repo tylko czytane, nic nie zmienione.

## (a) Jak to działa teraz

1. Konto ma serię 7 dni liczoną w dniach UTC (reset o 1:00 w nocy czasu polskiego zimą, o 2:00 latem). Dzień liczy się
   dopiero po kliknięciu „Odbierz”, samo wejście nie wystarcza.
2. Po wejściu do świata (2 s po wczytaniu, po samouczku nowej postaci) pojawia się na 6 s dymek „Nagroda dnia czeka: ☆
   (na telefonie w ≡)”. Okno samo się nie otwiera (zmiana z 2026-10-31, bo zasłaniało pierwszy widok świata).
3. Gracz klika ☆ przy portrecie (z „!”), widzi okno z 7 kartami dni i klika „Odbierz”; potem zamyka okno ×. Razem
   3 kliknięcia i trzeba trafić w mały symbol, który zniknie z dymka po 6 s.
4. Nagroda zależy od poziomu postaci, która odbiera: złoto (jednostka 10 + 8 × poziom), mikstury, esencja, Kamienie
   Powrotu, błogosławieństwo klasy, a w 7. dniu skrzynia z przedmiotem Unikatowym (85%) lub Heroicznym (15%).
5. Jeden pełny dzień przerwy zeruje serię do dnia 1. Po dniu 7 seria i tak wraca do 1, więc nie ma nic dłuższego
   niż tydzień.
6. Premia powrotu: kto nie grał 7+ dni i ma postać 10+, dostaje 60 min gry z podwójnym EXP (raz na 14 dni). Pokazuje
   to tylko dymek „Witaj z powrotem!”. Przerwa 2–6 dni nie daje nic, poza wyzerowaną serią.
7. List „Co nowego” otwiera się sam 4 s po wejściu u każdego gracza, który ma nieprzeczytany wpis (nie tylko u
   wracających). Ostatni wpis jest z 19 października.

## (b) Problemy

| # | Waga | Problem | Gdzie |
|---|---|---|---|
| 1 | wysoka | Jeden dzień przerwy zeruje serię. Gracz, który opuścił 1 dzień w 6. dniu, traci skrzynię i widzi czerwony napis „Przerwa wyzerowała serię”. Okno dwa razy straszy karą („Jutro dzień N. Przerwa zeruje serię”). To zniechęca, zamiast przyciągać. | `src/shared/Logic/LoginReward.luau:118-120`, `src/shared/Data/Localization/pl.luau:5436`, `:5441` |
| 2 | wysoka | Cykl tylko 7 dni, potem w kółko to samo. Nie ma celu na miesiąc (Genshin, Lost Ark, gry Roblox mają kalendarz miesięczny z nagrodą na koniec). Od 8. dnia nie ma powodu, by czekać na „jutro”. | `src/shared/Data/LoginReward.luau:18-26`, `src/shared/Logic/LoginReward.luau:117` |
| 3 | wysoka | Nagrody są bardzo małe i nudne na wysokim poziomie. Cały tydzień to 0,15–0,6 h zwykłej gry (cele w testach). Na lvl 80: dzień złota = 650 zł, a jedno zlecenie dzienne daje 2 450 zł; mikstury = 1 Wielka życia + 1 many. Na lvl 5 jest OK (50–75 zł, 5+5 Małych mikstur, 3 pyły). Gracz na 80. nie poczuje nagrody. | `src/shared/Data/LoginReward.luau:31-36`, `:49`; `tests/balance.spec.luau:2924-2938` |
| 4 | średnia | 3 kliknięcia i dymek, którego nie da się kliknąć. Tekst dymku to opis sterowania z symbolami („☆ (na telefonie w ≡)”), wbrew UI-ZASADY §3 (bez nazw okien i sterowania w dymkach). | `src/client/Controllers/LoginRewardController.luau:104`, `pl.luau:5446` |
| 5 | średnia | Dymek nagrody nie czeka na koniec ekranu wczytywania (sprawdza tylko 2 s opóźnienia). Ekran wczytywania jest nad wszystkim (DisplayOrder 100), więc dymek może zniknąć, zanim gracz coś zobaczy. List „Co nowego” na to czeka, nagroda nie. | `LoginRewardController.luau:37`, `:70-88` vs `ReturningController.luau:61-64`; `WorldController.luau:405-407` |
| 6 | średnia | Na wejściu nakładają się do 4 rzeczy w ciągu 4–6 s: dymek nagrody (2 s, trwa 6 s), dymek „Witaj z powrotem” (gdy postać wchodzi), okno „Co nowego” (4 s), modal zmian postaci i przerywnik fabularny. Okno „Co nowego” otwiera się po każdej aktualizacji u każdego, także u kogoś, kto grał wczoraj. | `ReturningController.luau:33`, `:76-85`; `ReturningService.luau:218-224`, `:399-403`; `src/shared/Logic/Returning.luau:83-98` (brak warunku nieobecności) |
| 7 | średnia | List „Co nowego” jest nieaktualny: ostatni wpis 19.10.2026, a pierwszy opisuje „pergamin w żelaznej ramie”, choć dziś okna to drewniane deski (decyzja 2026-12-09). Gracz czyta nieprawdę. | `src/shared/Data/Changelog.luau:24-30`, `pl.luau:11409` |
| 8 | średnia | Premia powrotu tylko po 7+ dniach i od lvl 10; nie ma powitania (tylko dymek), nie ma przypomnienia „gdzie skończyłeś”. Przerwa 2–6 dni = tylko kara. | `src/shared/Config.luau:1168-1175`, `ReturningService.luau:218-224` |
| 9 | niska | Dwie różne „serie 7 dni” w dwóch miejscach: nagroda dnia (`account.login`) i komplet zleceń dziennych (`account.dailies.streak`, odłamki). Gracz nie wie, która seria jest która. | `src/shared/Logic/Dailies.luau:11-40`, `docs/DESIGN.md:1428-1435` |
| 10 | niska | Nagroda trafia do postaci, która odbiera. Na niskiej postaci pobocznej gracz bierze słabszą nagrodę bez ostrzeżenia (wyjaśnienie jest tylko pod (i)). | `src/client/UI/Screens/LoginReward.luau:586-606`, `LoginRewardService.luau:409`, `:424` |
| 11 | niska | Telefon: siatka 4 + 3 zostawia pustą 8. komórkę; ikony nagród 36 px (to tylko podgląd, więc dotyk 44 px nie jest konieczny, ale są drobne). | `LoginReward.luau:202-203`, `:466-470` |
| 12 | niska | Niespójności w dokumentach: DECYZJE S100 mówi „okno otwiera się samo” i „przycisk ✧”, a kod daje dymek i ☆. Reset o północy UTC nie jest nigdzie podany jako godzina (jest tylko odliczanie). | `docs/DECYZJE.md:2859-2861`, `:2883`; `src/client/Controllers/ScreenController.luau:153-156`; `src/shared/Logic/Time.luau:10-16` |

Co działa dobrze (zostawić): serwer pilnuje dnia (cofnięty zegar nie da drugiej nagrody), pełny plecak wysyła nagrodę
pocztą, skrzynia daje przedmiot dla klasy i związany z postacią (bez farmy na kontach pobocznych), zero EXP i zero
Robuxów (bez pay2win), nagroda nie wyskakuje na serwerach areny ani podczas samouczka.

## (c) Propozycja: „Kalendarz Wędrowca” (28 dni)

**Sedno:** zamiast 7-dniowej serii, która się zeruje, kalendarz 28 pól. Każdy dzień, w którym gracz wejdzie i odbierze,
przesuwa go o jedno pole. **Przerwa nic nie zabiera** (kalendarz czeka). Co 7 pól skrzynia, na 28. polu kosmetyk
miesiąca (nie da siły, tylko wygląd). Seria dni pod rząd zostaje jako mały „płomień” z drobnym bonusem, a nie jako kara.

**Co gracz widzi po wejściu (jedno okienko, nic nie zasłania):**
1. Ekran wczytywania znika → ewentualny przerywnik → samouczek (nowa postać). Dopiero potem, po 1 s:
2. Z prawej strony, pod listą celów, wysuwa się mała drewniana karta (ok. 320 × 110 px): ikona dzisiejszej nagrody,
   „Dzień 9 z 28” i zielony przycisk **„Odbierz”**. Jedno kliknięcie odbiera, karta pokazuje „+2 Wielkie mikstury” i
   chowa się po 2 s. Pod kartą link „Kalendarz ▸” otwiera pełne okno (makieta). Karta ma „×” i sama się zwija po 20 s
   do ☆ przy portrecie (jak dziś).
3. Wracający gracz (7+ dni) ma w tej samej karcie drugą linię: „Witaj po 12 dniach: ×2 EXP przez 60 min”, i
   „Co nowego ▸”. List „Co nowego” otwiera się sam **tylko** u wracających 7+ dni; reszta graczy widzi „!” na kafelku
   menu.
4. Zasada: na wejściu najwyżej **jedno** samo otwierające się okienko (karta), reszta to znaczki „!”.

**Kalendarz (liczby dla lvl 5 / lvl 80, jednostka złota bez zmian: 50 / 650 zł).** Tydzień ma ten sam rytm, co dziś,
więc budżet ekonomii się nie zmienia, poza dniami 14/21/28:

| Pole | Nagroda | lvl 5 | lvl 80 |
|---|---|---|---|
| 1, 8, 15, 22 | złoto ×1 + Kamienie Powrotu | 50 zł + 2 kamienie | 650 zł + 2 kamienie |
| 2, 9, 16, 23 | mikstury życia i zasobu klasy | 5 + 5 Małych | **2 + 2 Wielkie** (dziś 1 + 1) |
| 3, 10, 17, 24 | esencja | 3 pyły | 2 odłamki |
| 4, 11, 18, 25 | błogosławieństwo klasy (Zwykłe) + 1 kamień | 1 + 1 | 1 + 1 |
| 5, 12, 19, 26 | złoto ×1,5 + mikstury | 75 zł + 5 + 5 Małych | 975 zł + 2 + 2 Wielkie |
| 6, 13, 20, 27 | złoto ×1 + esencja | 50 zł + 3 pyły | 650 zł + 2 odłamki |
| 7, 14, 21 | **Skrzynia**: przedmiot Unikat 85% / Heroik 15% + błog. Unikatowe | jak dziś | jak dziś |
| 14 / 21 | + tytuł „Wierny Wędrowiec” / + ślad kroków (kosmetyk) | | |
| 28 | **Skrzynia + kosmetyk miesiąca** (np. „Płaszcz Zmierzchu”, co miesiąc inny) | | |

**Płomień serii (dni pod rząd):** od 3. dnia pod rząd złoto dnia +10%, od 7. +20% (najwyżej). Przerwa gasi tylko
płomień, nie kalendarz. Tekst przy przerwie: brak czerwonego ostrzeżenia, tylko „Płomień zgasł. Kalendarz czeka.”
**Po 28 polach** zaczyna się nowy kalendarz z nowym kosmetykiem (rotacja co 28 dni, data końca nie istnieje, więc
nikt nie traci kosmetyku przez urlop: zbiera go w swoim tempie).

**Powroty (poza kalendarzem):** 3–6 dni przerwy: karta „Witaj” z 3 + 3 miksturami poziomu i 1 kamieniem; 7+ dni:
dzisiejsza premia (×2 EXP przez 60 min, od lvl 10, raz na 14 dni) + list „Co nowego” + linia „Ostatni quest: …” z
przyciskiem „Prowadź ▸” (przewodnik już istnieje, `StoryGuideController`).

**Okno kalendarza (makieta `makieta.png`):** drewniana deska, tabliczka z tytułem, czerwony ×; u góry jedna linia
„Dzień 9 z 28 · Przerwa nie zeruje kalendarza” i płomień „Seria 4 dni” z (i); 28 kart (7 × 4), odebrane z zielonym
✓, dzisiejsza w złotej ramce z „DZIŚ”, kamienie milowe (7/14/21/28) jaśniejsze z mosiężną ramką. Karta pokazuje
główną nagrodę i liczbę, pełna zawartość w dymku (Alt / przytrzymanie). Stopka: „Dziś: …”, „Skrzynia za 5 dni” i
zielone „Odbierz”. Telefon: 7 kolumn się nie zmieści, więc tylko bieżący tydzień (7 kart w 2 rzędach 4 + 3 z
podpisem tygodnia „Tydzień 2 z 4 ▸”), karty min. 76 px, przycisk 52 px.

**Porównanie:** Genshin (miesięczny kalendarz z odbiorem w przeglądarce, bez kary za przerwę), Lost Ark (kalendarz
z liczeniem dni logowania, nagrody milowe), gry Roblox typu Pet Simulator / Blox Fruits (siatka dni na wejściu, jedno
kliknięcie). Wspólne: przerwa nie zabiera postępu, jest nagroda „na koniec miesiąca”, odbiór 1 kliknięciem. Dla
Vaelthorn: kosmetyk zamiast mocy (bez pay2win), skrzynia klasowa zostaje, poważny drewniany styl zamiast kolorowej
siatki.

**Co gracz poczuje w pierwszych 5 minutach:** po wejściu jedna mała karta z boku, 1 klik i nagroda, świat od razu
widoczny. Nowy gracz widzi kartę dopiero po samouczku.

## (d) Szybkie poprawki vs większa przebudowa

**Szybkie (1 sesja, bez zmiany ekonomii):**
- Dymek nagrody czeka na koniec ekranu wczytywania i przerywnika (jak list „Co nowego”).
- Dymek zamienić na klikalną kartę z „Odbierz” (1 klik), bez „☆ (na telefonie w ≡)”.
- „Co nowego” otwiera się sam tylko po 7+ dniach nieobecności; reszta: „!” na kafelku.
- Uaktualnić wpisy listu (drewniane okna i nowości od listopada), poprawić wpis „pergamin”.
- Zmiękczyć teksty kary (usunąć „Przerwa zeruje serię” ze stopki, zostawić w (i)).
- Lvl 70+: 2 + 2 Wielkie mikstury zamiast 1 + 1 (do sprawdzenia przez balansistę w testach T-LR).

**Większa przebudowa (2–3 sesje):** kalendarz 28 pól bez zerowania, płomień serii, kosmetyki na 14/21/28 (trzeba je
wymodelować), karta powrotu 3–6 dni, „Ostatni quest ▸”, nowe okno (makieta) + widok telefonu, migracja zapisu
`account.login` (stare `day` 0–7 → pole 0–7 kalendarza, nic nie przepada).

## (e) Pliki do zmiany w fazie 2

- `src/shared/Data/LoginReward.luau` (28 pól, płomień, kosmetyki milowe, mikstury 70+)
- `src/shared/Logic/LoginReward.luau` (stan: pole + płomień; brak zerowania; migracja ze starego stanu)
- `src/server/Services/LoginRewardService.luau` (odbiór pola, kosmetyk do kolekcji konta)
- `src/shared/Logic/AccountSchema.luau` (nowe pola `account.login`)
- `src/client/Controllers/LoginRewardController.luau` (karta na wejściu, czekanie na wczytanie/przerywnik)
- `src/client/UI/Screens/LoginReward.luau` (nowe okno 7 × 4, telefon tydzień po tygodniu)
- nowy komponent karty wejścia, np. `src/client/UI/Screens/Hud/LoginCard.luau`
- `src/client/UI/Screens/Hud/LoginButton.luau`, `src/client/Controllers/ScreenController.luau` (ikona, „!”)
- `src/shared/Config.luau` (`Returning`: próg 3 dni dla karty „Witaj”), `src/shared/Logic/Returning.luau`,
  `src/server/Services/ReturningService.luau`, `src/client/Controllers/ReturningController.luau` (list tylko u wracających)
- `src/shared/Data/Changelog.luau` + `src/shared/Data/Localization/pl.luau` i `en.luau` (teksty `login.*`,
  `returning.*`, `changelog.*`)
- `src/client/Controllers/TutorialController.luau` (kolejka wejścia: jedna rzecz naraz)
- `src/shared/Data/Cosmetics.luau` (kosmetyki kalendarza), `tools/balance_reasons.luau`, `tests/balance.spec.luau`,
  `tests/loginreward.spec.luau`, `tests/returning.spec.luau`
- `docs/DESIGN-15.md` §5, `docs/DESIGN.md` §20a, `docs/DECYZJE.md`

## (f) Pytania do właściciela

1. **Czy przerwa ma kasować postęp?** Rekomendacja: nie. Kalendarz czeka, przerwa gasi tylko płomień (mały bonus
   złota). Kara za przerwę w grze bez pay2win głównie zniechęca do powrotu.
2. **Co na 28. dzień: kosmetyk czy coś mocniejszego?** Rekomendacja: kosmetyk miesiąca (płaszcz, ślad, rama portretu),
   co 28 dni inny, bez daty końca. Moc (Heroik gwarantowany) przekroczyłaby limit ekonomii z testów.
3. **Czy okienko ma wyskakiwać samo przy wejściu?** Rekomendacja: tak, ale jako mała karta z boku z jednym
   przyciskiem „Odbierz” (nie zasłania świata), a pełny kalendarz tylko z „Kalendarz ▸” albo ☆.
