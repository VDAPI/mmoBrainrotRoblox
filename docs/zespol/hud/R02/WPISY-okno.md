# WPISY: HUD R02 okno (fala 1)

## DECYZJE (do dopisania na końcu `docs/DECYZJE.md`)
- HUD R02 okno (P5, właściciel 2026-12-15 „mniejsze niż makiety”): ~25 rozmiarów okien → 3 klasy
  `Logic/WindowFrame.SIZES` S 470×420, M 780×600, L 1010×650 (ok. 90% makiet 520×460/860×640/1080×700); rejestracje
  `size = WindowManager.Size("S"|"M"|"L")`, treść przewija się w klasie. Poza klasami (`WindowFrame.FIXED`): postać
  (1240×720, trzy kolumny), plecak-towarzysz `WindowFrame.BACKPACK` 560×580 (dół równo z usługą w parze), panel admina.
- L = `WindowFrame.NPC`: wszystkie okna NPC zmalały z 1080×700 do 1010×650; L trzyma szerokość 1010 (księga
  statystyk: 2 kolumny kart obok panelu) i 650 wysokości (pełna drużyna 5 osób); L < 1/3 ekranu 1080p.
- Progi widocznych wierszy na PC (lista się przewija): rankingi 5 → 3, wybór obszaru 9 → 8 nazw (tests/worldlayout),
  przepisy kowala 5 → 4 (tests/gearlayout). Nagroda logowania w L (7 komórek dni mieści „Skrzynia” tylko przy ≥ 826).
- (?) pomoc w lewym rogu nagłówka (P3): `WindowManager` podaje `Help = parts.Help or ui.help.<okno>` dla 16 głównych
  okien (postać, plecak, umiejętności, dziennik, mapa, sklep, kuźnie, garderoba, osiągnięcia, aukcja, depozyt,
  alchemik, poczta); 1–2 zdania pl+en ≤ 240 znaków.

## SESJE (sekcja)
- HUD R02 okno: `Logic/WindowFrame` (SIZES, size(), BACKPACK, FIXED, pair z dołem plecaka równo z usługą),
  `Controllers/WindowManager` (Size, HELP), rejestracje rozmiarów w 18 kontrolerach, klucze `ui.help.*` (pl/en),
  testy `uiframe` („Window sizes (HUD R02)”: klasy, 1280×720, 667×375, pomoc), `worldlayout`, `uifit` (rozmiar z klasy),
  `gearlayout`.

## PROGRESS
- Brak przeglądu w Studio: okna w nowych klasach (zwłaszcza L 1010×650 dla NPC, rankingi, drużyna) nie oglądane.

## Config / Definitions / UiArtSheets
- brak
