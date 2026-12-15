# hud.postac: ramka postaci gracza (R01, 2026-12-15)

## Teraz
- Lewy górny róg: prostokątny kafel 340×110 (`HudStack.PORTRAIT`), żelazne tło i mosiężna linia 1 px (`Hud/init.luau:270-284`).
- W środku emblemat klasy 68 px w okrągłej ramce (`PortraitFrame`), pod nim tabliczka „Lv 37”, nad nim kropka PvP 14 px.
- Imię i trzy paski po 20 px: „HP 1 234 / 2 000”, „Mana …”, „Energia …” (`init.luau:376-411`).
- Życie: szary-mosiężny „duch” po stracie (0,35 s, `Bar.luau:39`, `Theme.luau:277`), oddycha pod 25% (`Bar.luau:42`) razem z czerwoną winietą (`LowHpVignette`).
- Obok ramki osobny kafel „Auto” 44 px (`HudStack.EXTRAS`), klik otwiera Przynętę, Łowy i Mikstury (`AutoGroup`).
- Telefon: ta sama ramka w skali 0,7 (`PhoneHud.luau:55,174`), Auto 44 px w rzędzie pod nią, PvP jako przycisk w rogu.

## Problemy (od najważniejszego)
1. **Wygląda jak widżet ze strony www, nie jak ramka z gry fantasy.** Płaski prostokąt z linią 1 px, portret wciśnięty w róg, brak sylwetki (`init.luau:270-284`). Ramki kosmetyczne poprawiano już dwa razy (`PortraitFrame.luau:5-12`: „so-so”, „still tragic”), bo to cienki `UIStroke` na małym kafelku. WoW i Lost Ark mają tu ciężki medalion.
2. **Życie nie jest najważniejsze.** Trzy paski mają równą wagę (po 20 px) i każdy zaczyna się od słowa „HP/Mana/Energia” (`init.luau:376-411`, `Bar.luau:166-172`). Kolor już mówi, czym jest pasek, więc ten tekst jest zbędny.
3. **Tarczy nie widać na pasku.** Absorpcja trzyma punkty w efekcie (`EffectStack.luau:292-298`, wartość dochodzi do klienta przez `EffectIcons.luau:91`), a gracz widzi tylko ikonę. Nie wie, ile ciosów jeszcze wytrzyma.
4. **Cios i leczenie słabo widać.** Duch jest beżowy i znika po 0,35 s. Wzrost życia od razu go chowa i niczego nie rysuje (`Bar.luau:63-67`), więc regeneracji i mikstury nie widać. Puls niskiego życia to biała zasłona do 0,72 przezroczystości (`Bar.luau:42`), prawie niewidoczna na czerwonym.
5. **PvP jest ukrytym przyciskiem.** Na PC kropka 14 px między emblematem a imieniem przełącza PvP (`init.luau:190-235`), ale nic nie mówi, że da się ją kliknąć. Cel ma 28 px.
6. **Z zamkniętego Auto nie widać, co działa.** Złota rama znaczy „coś działa”, ale nie wiadomo co (`AutoGroup.luau:1-6`). Kafel stoi poza ramką i zajmuje miejsce w strefie Z1.
7. **Na telefonie wszystko jest małe.** Skala 0,7 daje paski 14 px i trzy rzędy liczb ok. 12 px. Brak VIP przy ramce (VIP widać tylko w oknach).

## Propozycja
- **P1 Medalion (M).** Okrągły portret 70 px w żelaznej obręczy 108 px z nacięciami, ćwiekami i grzebieniem. Tabliczka „Lv” stoi na dole. Ramka kosmetyczna zastępuje tylko obręcz (ten sam otwór), więc każda ramka ze sklepu pasuje bez skalowania.
- **P2 Klin z paskami (M).** Za medalionem żelazny klin zakończony grotem. Życie ma 24 px i liczbę 14 px bez słowa „HP”, maksimum przygaszone. Mana i energia mają po 14 px.
- **P3 Stany paska (M).** Duch biały, trzyma się 0,6 s i spływa. Tarcza to srebrne skośne pasy za życiem; ponad maksimum nachodzi od prawej z blaskiem. Leczenie w drodze to jasny pas i strzałki ››› przy regeneracji. Niskie życie: klin i obręcz czerwienieją, a pasek pulsuje mocniej.
- **P4 Auto w medalionie (S).** Okrągły przycisk 38 px w prawym dole medalionu, a pod nim trzy kropki: Przynęta, Łowy, Mikstury (świeci ta, która działa). Panel otwiera się jak dziś. Na telefonie 44 px w rzędzie pod ramką.
- **P5 PvP i VIP (S).** PvP to tarczka 30 px na lewej górze medalionu: zielona 🕊, żółta ⚔ (klik przełącza), czerwona ⚔. VIP to klejnot „♛ VIP” na grzebieniu, tylko gdy aktywny.
- **P6 Telefon (S).** Bez zmniejszania liczb: życie ma 30 px (na ekranie 21 px, liczba 13 px), a mana i energia stoją obok siebie bez liczb, które pokazuje dotknięcie. *(Zmienia decyzję z 2026-10-31 „liczby HP, many i energii zostają”, tylko na telefonie.)*
- **Wariant B (`wariant_b.png`):** życie jako łuk 270° wokół portretu (jak kula w Diablo), duża liczba życia w płycie. Mocniejsza sylwetka, ale trudniejsza w Roblox (łuk z masek albo obrazków).

## Co zostawić
Miejsce (lewy górny róg, Z1, 340 px szerokości), logika ducha i pulsu (`Bar`, `LowHp` z histerezą), winietę, ustawienie `lowHpWarn`, panel Auto z trzema usługami, tabliczkę „Lv N”, dymek PvP z jedną linią i szczegółami pod klawiszem.

## Pytania do właściciela
1. Wariant A (medalion i klin) czy B (łuk życia)? **Rekomendacja: A.** Łatwiej go zrobić w Roblox (9-slice, zwykłe paski), lepiej się czyta i zostawia miejsce na ramki ze sklepu.
2. Czy na telefonie mana i energia mogą być bez liczb (liczby po dotknięciu)? **Rekomendacja: tak**, bo życie ważniejsze, a dziś trzy rzędy po 12 px.

## Wdrożenie
- **Pliki:** `Screens/Hud/init.luau` (`portrait()`, tabela `P`, `pvpSwitch`), `Components/Bar.luau` (nowe props `Shield`, `Heal`, kolor ducha, `Pulse` mocniejszy), `Components/PortraitFrame.luau` (obręcz jako obraz 128 px z atlasu, ramka kosmetyczna w tym samym otworze), `Theme.luau` (`BarGhostHold` 0,6), `Hud/AutoGroup.luau` (przycisk w medalionie i kropki), `Logic/HudStack.luau` (`EXTRAS` znika na PC), `Logic/HudZones.luau` (prostokąt `auto` w portrecie), `Logic/PhoneHud.luau` (portret bez skali tekstu, układ pasków).
- **Wspólne komponenty:** `Bar` (tarcza i leczenie przydadzą się ramce celu i drużyny), obręcz medalionu (`hud.cel`, `hud.grupa`).
- **Ryzyka:** testy `hudzones.spec` i `phonehud.spec` (prostokąty się przesuną). Klin z grotem i obręcz to obrazy 9-slice (nie ma clip-path), potrzebny grafik (`hud.ikony`). Suma tarczy z `EffectStack` po stronie klienta: tylko odczyt, bez nowego remote. Na niskim życiu trzeba sprawdzić, czy czerwona obręcz plus winieta to nie za dużo.

## Poprawki po krytyku
- Medalion dopracowany jako wzór dla rodziny: młotkowane żelazo z fazą od lewej góry, brązowa obręcz z karbowaniem, herb z cierniem na grzebieniu, ciepłe światło latarni z prawej, szklany odblask portretu. Klin: profil 3 px z jasną górną krawędzią i nitami. CSS i JS do skopiowania: `postac.css`, `postac.js` (klasy `.pf-*`).
- Panel Auto otwiera się w prawo od przycisku (od x 176) i nie zasłania efektów.
- Każda liczba na pasku min. 12 px (telefon 11 px) na ciemnej pigułce (60% czerni, obrys 1 px), nad duchem, tarczą i leczeniem. Mana i energia 16 px wysokości.
- Telefon: PvP zszedł z medalionu do rzędu z Auto (oba 44 px), efekty 32 px, mana i energia 14 px na ekranie z liczbami (zmienia P6: liczby zostają).
- Zero kolorowych emoji: PvP, Auto, VIP, Przynęta, Łowy z `ikony/svg/A/`; efekty i mikstura to rycinowe symbole SVG. VIP przeniesiony z grzebienia na plakietkę przy nicku (grzebień = herb, złoty przy VIP).
- Wariant B odrzucony na teraz (zdanie krytyka): plik zostaje, ale wypadł z `karta.json`.
