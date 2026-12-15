# hud.telefon: sterowanie dotykiem (R01, audyt)

## Teraz
- Atak 80 wirtualnych (68 px na ekranie 844×390, skala 44/52) w prawym dolnym rogu, wokół niego łuk 5 umiejętności
  (52 → 44 px, r 125, kąty 185…85) i przyciski „Umiejętności 1/2” i „Cel” (84×44) na lewo od łuku (`PhoneHud.luau:69-73,191-192`).
- Dalej w lewo: mikstury 3×56, nad nimi Sprint, Dosiądź i Przynęta (64) w rzędzie (`PhoneHud.luau:193-197`).
- Lewa strona: portret, pod nim jeden przycisk Auto (Przynęta, Łowy, Mikstury w okienku), stos linii nad strefą gałki
  (decyzja 2026-11-10). Gałka Robloxa dynamiczna w lewym dole, nic tam nie stoi.
- Tablet: większy atak (104) i ten sam łuk (68, r 120), pasek umiejętności PC też widoczny (`HudStack.luau:123-144`).
- Dotyk umiejętności rzuca, przeciągnięcie celuje (`MobileSkills.luau:131-170`); długie przytrzymanie Auto czyta dymek.

## Problemy (od najgorszego)
1. **Skok Robloxa leży na Ataku.** Nic w kodzie nie rusza `TouchGui`/`JumpButton` (grep pusty). Domyślnie Roblox stawia
   go 70×70 px w (1,−95, 1,−90): x 702–772, y 279–349; Atak to x 723–790, y 281–349, czyli ~70% Ataku pod skokiem
   (wyliczone z domyślnego miejsca Robloxa). Na tablecie (skok 120) róg był ominięty, na telefonie nie.
2. **Łuk na telefonie nie ma odnowienia ani stanu.** `actionBar` chowa pasek umiejętności na telefonie
   (`Hud/init.luau:909-918`), a `MobileSkills` nie czyta `skills` (brak cooldown/usable): gracz nie wie, co jest gotowe,
   czego nie stać i co jest na drugiej stronie.
3. **Za małe cele i napisy, które się nie mieszczą.** `MIN_TOUCH = 44` liczy się w pikselach wirtualnych, czyli 37 px na
   ekranie (`PhoneHud.luau:35-38`): „Strona”, „Cel” 71×37, poczta 41. „Umiejętności 2/2” (Small 17, ~143 px) w 84
   (`MobileSkills.luau:225-230`, `pl.luau:1430`), „Przynęta” ~76 px w 64 (`LureTouchButton.luau:295-299`), Dosiądź/Zsiądź
   samym tekstem bez ikony (`MountButton.luau:208`).
4. **Przynęta, Koń, Sprint i mikstury daleko od kciuka**: 370–590 px od prawego rogu, w środku dołu ekranu, pod nogami postaci.
5. **Łuk tabletu nachodzi na siebie**: przyciski 68 co 30° na r 120 mają środki 62 px od siebie (`HudStack.luau:126`).
6. **Drobne**: `TextScaled = true` na umiejętności (`MobileSkills.luau:118`, wbrew UI-ZASADY §8); umiejętności nie mają
   dymka na przytrzymanie (pasek PC ma); strona nie mówi, co jest gotowe na drugiej.

Porównanie: Lost Ark mobile i Genshin trzymają róg dla ataku i skoku tuż obok, odnowienie zawsze na przycisku. Albion:
mikstury małe, tuż za łukiem. Wiele gier Roblox chowa skok Robloxa i rysuje własny przy ataku.

## Propozycja
- **P1 Własny Skok (M).** Chowamy `JumpButton` Robloxa na telefonie, rysujemy własny 52 w dolnym rzędzie przy łuku
  (`Humanoid.Jump = true`). Róg tylko dla Ataku. Na tablecie tak samo (jedna logika dotyku).
- **P2 Stan na łuku (M).** Ten sam stan co pasek PC: obrót odnowienia z sekundami, szary przy braku many (koszt na
  czerwono), bursztynowa obwódka „gotowa”, błysk przy powrocie. Wspólny komponent ze `SkillBar` (`hud.sloty`).
- **P3 Przycisk strony „1⇄2” (S).** Okrągły 46 na końcu drugiego łuku: cyfra strony i 5 kropek = które umiejętności
  drugiej strony są gotowe. Bez napisu „Umiejętności 1/2”. Przesunięcie po łuku też zmienia stronę.
- **P4 Drugi łuk pod kciukiem (M).** Łuk 1: 5 umiejętności 46 px, r 112. Łuk 2 (r 180): Skok, Mikstura życia,
  Mikstura many, Cel, Strona. Sprint obok Auto pod medalionem (przełącznik, lewy kciuk), Wierzchowiec i Przynęta w rzędzie
  przy minimapie (poza walką). Po prawej 3 grupy zamiast 6; nic w strefie gałki.
- **P5 Rozmiary w punktach ekranu (S).** `MIN_TOUCH` i `CONTROL` liczone po skali: każdy cel ≥ 44 px na ekranie
  (w wirtualnych ≥ 52). `PhoneHud.problems` sprawdza to w testach.
- **P6 Tablet: 10 naraz (M).** Łuki 5×64 (r 150) i 5×58 (r 232), trzeci łuk 54 px (r 312): Skok, mikstury, Cel. Bez
  stron; skok Robloxa schowany też na tablecie (jedna logika dotyku). Pasek PC na tablecie chowa się (dziś dubel).
- Wariant B (telefon): siatka 5×3 kutych płytek 48 px, Atak 2×2 w rogu, 5 umiejętności w „L” wokół niego, dwie kolumny
  zaplecza (Skok, Mikstury, Cel, Sprint, Strona). Prosty `UIGridLayout`, nic się nie nakłada z definicji; minus: mniej
  naturalny ruch kciuka niż po łuku.
## Co zostawić
Atak w rogu i łuk wokół niego; przeciąganie do celowania i auto-celowanie dotykiem; jeden Auto pod portretem z okienkiem;
pusta strefa gałki i lewy stos nad nią (decyzja 2026-11-10); koszt na obwódce od strony Ataku.

## Pytania do właściciela
1. Chowamy skok Robloxa i dajemy własny w rzędzie przy łuku? **Rekomendacja: tak** (inaczej Atak i Skok wciskają się razem).
2. Telefon: łuki wokół Ataku (makieta główna) czy siatka płytek (wariant B)? **Rekomendacja: łuki**, kciuk chodzi po
   łuku naturalnie; siatka jest prostsza w kodzie, więc to bezpieczny zapas.

## Wdrożenie
- Pliki: `Logic/PhoneHud.luau` (nowe miejsca: jump, page w kieszeni, cel, potions jako 3 miejsca, dolny rząd; MIN_TOUCH
  w px ekranu), `Logic/HudStack.luau` (łuk tabletu r 140 + drugi łuk), `Hud/MobileSkills.luau` (stan odnowienia, strona
  z kropkami, bez TextScaled, przytrzymanie = dymek przez `LongPress`), `Hud/MountButton.luau` (ikona mount.svg), `Hud/LureTouchButton.luau`
  (ikona, sekundy tylko w odnowieniu), nowy `Hud/JumpButton.luau` + ukrycie skoku Robloxa, `Hud/init.luau` (pasek PC na tablecie).
- Wspólne: okrągły slot ze stanem (z `hud.sloty`), ikona mikstury (z `hud.ikony`).
- Ryzyka: ukrycie `JumpButton` to grzebanie w `PlayerGui.TouchGui` Robloxa (może się zmienić; potrzebny strażnik, który
  chowa go po każdym respawnie); gęsty łuk na 667×375 (sprawdzić `phonehud.spec` na trzech telefonach).

## Poprawki po krytyku
- Układ liczony z kąta i promienia (`tel.js`, te same liczby trafią do `PhoneHud.luau`): każde dwa koła ≥ 8 px od siebie
  razem z obręczą, sprawdzane przy renderze (kolizja = czerwony okrąg). Telefon 18 kół, tablet 22, wariant B 18: zero kolizji.
- Koszt, liczba mikstur i sekundy odnowienia w środku koła (dół, 12 px na ciemnej plakietce z obrysem), nic na krawędzi.
- Zero emoji: ikony z `ikony/svg/A` w jednym kremowym tonie; kolor tylko dla stanu (bursztyn = gotowa, szary = brak many,
  kolor płynu w miksturach). Przyciski z kutego żelaza, medalion z `hud.postac`, panele celu i zadania jasnym kremem.
- Po prawej 3 grupy (Atak + łuk, drugi łuk, rząd przy mapie) zamiast 6. Sprint przeniesiony do Auto.
- Wariant B zastąpiony siatką kutych płytek (stary: 10 kół stykających się krawędziami odpadł).
- Przegląd 2: po prawej 12 stałych celów dotyku zamiast 15. Cel = przytrzymanie Ataku, Koń, Przynęta i Menu w jednej
  szufladzie przy mapie; na ekranie 7 grup (postać z Auto/Sprint/efektami, zadanie, cel, mapa + szuflada, róg, gałka, EXP).
- Oba łuki na stałych promieniach od środka Ataku (106 px co 34,75°, 168 px co 24°), koła 44 px, Strona na końcu
  zewnętrznego łuku; `tel.js` dalej sprawdza odstęp ≥ 8 px: telefon i wariant B bez kolizji.
- Wariant B: płytki 44 px, bez półprzezroczystej płyty, Atak 2×2 = 100 px, siatka x 490–797 (było 460–800, połowa
  wysokości), Sprint wrócił do Auto, minimapa okrągła jak w całej rodzinie.
