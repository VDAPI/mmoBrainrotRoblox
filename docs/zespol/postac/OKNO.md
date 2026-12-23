# Okno garderoby: projekt v3 (2026-12-22), w grze od 2026-12-23

Makiety: `/mnt/project-files/zespol/postac/okno-R03/` (`plansza_pc.png`, `plansza_telefon.png`, każdy widok osobno,
angielskie w `en/`). Stan przed: `garderoba-spis.md` pkt 4.

## W grze (2026-12-23) i różnice względem makiety

Kod: `UI/Screens/Wardrobe/` (`init` składa okno, `Model` wie i robi wszystko, `Depts`, `Pills`, `Preview`, `Shelf`, `Picked`,
`Sets`, `Obtain`), `UI/Components/LookTile`, `Logic/WardrobeShelf`, `Logic/GearLayout.wardrobe`, `WindowFrame.zoom`,
`PreviewOrbit.stand`. Dalsza część dokumentu to projekt; tam, gdzie się różni, obowiązuje ta lista:

- **Stare stroje zostają.** Nowe (id `outfit_b_*`) stoją przed nimi, stare pod napisem „Starsze stroje”. Powstają tylko kafelki
  blisko widoku, więc długa półka kosztuje tyle co krótka.
- **Zestawy na PC** mają podpis, pięć kafelków i zawsze widoczny „Zapisz” (makieta: „Zapisz obecny” dopiero w karcie). Zapis idzie
  do wybranego zestawu, bez wyboru do pierwszego pustego; nadpisanie pyta. Kliknięcie zestawu pokazuje go na podglądzie, zakłada
  „Załóż” w karcie (dawniej zakładało samo kliknięcie). Na tablecie bez podpisu. Po angielsku „Sets”.
- **Barwniki** są nadal rodzajem w dziale Strój. Kółka barw stoją z lewej strony podglądu na półce strojów (`Model.tones`),
  posiadane pierwsze i większe; klik przymierza barwę i pokazuje jej kartę (kup, załóż, zdejmij albo skąd jest). Strój, który
  barwników nie przyjmuje, i awatar Roblox kółek nie mają.
- **Awatar Roblox** to kafelek wśród strojów (dawniej przełącznik nad podglądem), obok kafelka „Strój klasy”.
- **Filtr** ma dwie pozycje; dawnego przeglądania każdej klasy osobno nie ma, cudze stroje są w „Wszystkie” na końcu.
- **Telefon**: nagłówek 44 (jak każde okno), nie 52; 844×390 i mniejsze mają 3 kolumny, bo okno omija wycięcie ekranu. Rząd
  rodzajów przesuwa się palcem, gdy się nie mieści.
- **Ramka portretu** pokazuje emblemat klasy, jak HUD, a nie popiersie. **Kafelek bez ikony** ma znak rzeczy w okrągłym
  medalionie na jej kolorze.
- **Zwierzak** stoi w podglądzie sam tylko w swoim rodzaju; na innych półkach nie ma go obok postaci.
- Zakładka „Wygląd broni” ma dawną zawartość (`WardrobeTransmog`), jeszcze nie na `LookTile`.

Od v2: zwierzęta stoją na szerokim podeście, rodzaj Światła, większe okno na małych ekranach, spokojny filtr, kolory
deski z `UiPalette`, oba wilki, nowe wersje trzech strojów.

Źródła w `tools/postac/okno/`: `render_postaci.py` (stroje z głową z kreatora, Blender; `--light`: światło na postaci),
`render_wilk.py` → `obrazki.py` (obrazy makiety) → `renderuj.sh` (widoki i samokontrola `sprawdz.js`) → `plansza.py`;
`ikony.py` robi ikony strojów.

## Układ

| | PC | Telefon 844×390 (998×461 w pikselach gry) |
|---|---|---|
| Okno | 1240×720 (nowy wyjątek `wardrobe` w `WindowFrame.FIXED`) | cały ekran pod paskiem Robloxa, nagłówek 52 |
| Działy | zakładki u góry z nazwą | ikony z lewej 60×58, nazwa w tytule: „Garderoba: Efekty” |
| Podgląd | 440×604, bez ramki, na scenie wspólnej dla całego okna; postać 470 | 262×358, postać 297 |
| Półka | 4 kolumny, 2 pełne rzędy, kafelek 174×191 | 4 kolumny, kafelek 152×136; drugi rząd widać w 77% obrazu |
| Wybrana rzecz | karta 112: nazwa, (i), podpis, źródło, przycisk | karta 64: nazwa, (i), podpis, przycisk; źródło pod (i) |
| Podest | postać 310×54, zwierzę 390×124 | postać 170×36, zwierzę 240×78 nad przyciskami |
| Zestawy | rząd pięciu pod postacią | przycisk; półka zamienia się w pięć zestawów, „Wróć” |

**Mniejsze ekrany.** Przy zwykłej skali UI (`Logic/UiScale`) okno miałoby na 1280×720 tylko 827×480 px. Dlatego
garderoba ma własną skalę, nową czystą funkcję `WindowFrame.zoom`; `k` to skala UI, `w`, `h` to ekran w prawdziwych px:

`skala = clamp(min(1; 0,85·h/720; 0,92·w/1240); k; max(1; k))`, a `UIScale` okna = `skala / k`.

| Ekran | Skala było → jest | Okno w px | Wysokość |
|---|---|---|---|
| 1280×720 (`pc1280_*.png`) | 0,67 → 0,85 | 1054×612 | 85% |
| 1366×768 | 0,71 → 0,91 | 1124×653 | 85% |
| 1600×900 | 0,83 → 1 | 1240×720 | 80% |
| 1920×1080 | 1 | 1240×720 | 67% |
| 1024×576 | 0,60 → 0,68 | 843×490 | 85% |

Nazwa na kafelku ma na 1280×720 14,5 px (było 11), stan 13,6, przyciski 37. Okno stoi na środku pod paskiem Robloxa
(góra 83 px). Przykrywa wtedy większość HUD, tak jak inne duże okna: to okno do przeglądania, nie do walki.

Tablet 1024×768 (dotyk) ma okno na cały ekran, 1210 w pikselach gry: ten sam układ, podgląd 380, cele 52
(`tab_stroj.png`).

## Zasady

- **Kafelek.** Obraz 73% wysokości (telefon 71%) bez nakładek poza znakiem stanu 26 px w rogu: ★ w użyciu,
  ✓ masz, kłódka do zdobycia; rzecz do kupienia nie ma znaku. Pasek pod obrazem: nazwa w jednej linii i stan
  („W użyciu”, „Masz”, ◆ cena, ◆ cena i −30%, albo źródło jednym słowem). Stara cena stoi tylko przy „Kup”.
- **Nazwy.** Rozmiar 17, za długa maleje do 15 (`TextMeasure.fitSize`), nigdy „…” ani druga linia. Na kafelku tytuły są
  bez „Tytuł:”. Nazwa szersza niż 142 px przy 15 dostaje krótki klucz `cosmetic.<id>.short` („Pogromca Smoka” zamiast
  „Barwy Pogromcy Smoka”); pełna stoi w karcie. Pomiar czcionką Inter: 31 z 221 nazw pl, 25 en, w większości Rysy
  z przedrostkiem „Zarost:”. Pilnuje tego limit w `TextCaps`.
- **Kategorie.** Strój (Stroje, Wygląd broni, Rysy) · Efekty (Aury, Światła, Ślady, Broń, Awans) · Towarzysze (Zwierzaki,
  Wierzchowce) · Wyróżnienia (Tytuły, Ramki) · Gesty (Emotki). Dział z jednym rodzajem ma podpis zamiast przycisku.
  Rząd pięciu rodzajów Efektów zajmuje na telefonie 365 z 629 px po polsku i 410 po angielsku.
- **Światła.** Rodzaj `light` (gałąź `swiatla-v1`, `Data/CosmeticLights`), noszony razem z aurą. Na półce tylko gotowe
  światła, dziś jedno: Błędne Ogniki. Kadr mieści cały krąg ruchu: na telefonie postać stoi na środku i ma 260 zamiast 297.
- **Złoto.** Pełne złoto ma tylko główny przycisk (Kup, Załóż). Wybrany rodzaj i filtr: granatowe tło, złoty napis i dolna
  kreska. Znak „w użyciu” to złota gwiazdka na ciemnym kółku.
- **Kolory deski.** Jak w każdym oknie gry od HUD R02: `UiPalette.paper` (`surface` #1E2230, `raised` #262B3C, `sunken`
  #151925), za postacią poświata `border` #7C86A3, przy podeście ciepła. Wpis o ciemnobrązowej desce w `UI-ZASADY.md` §7
  jest starszy (2026-12-09) i nieaktualny; tak samo „główny przycisk zielony”.
- **Filtr strojów.** „Moja klasa / Wszystkie”; „Moja klasa” = klasowe, za nimi wspólne. Kolejność na półce: w użyciu,
  posiadane, oferta tygodnia, do kupienia, do zdobycia (w makiecie kolejność przykładowa).
- **Bez** kafelków „Wkrótce”, kółek barwień i przełącznika „Przy tobie”.
- **Podgląd.** Stoi, obraca go gracz (przeciągnięcie, przycisk o pół obrotu). Kadr mieści cały strój: przy wysokiej
  ozdobie głowy kamera oddala się (Żelazny Lord: postać 442 zamiast 470). Zwierzak i wierzchowiec z bliska, na szerszym
  podeście: środek łap na środku podestu, wszystkie łapy w kręgu, miękki cień pod nimi (`sprawdz.js` mierzy: najdalsza
  łapa ≤ 0,95 promienia). Aura gra na postaci w jej stroju. Tytuł nad głową; ramka na portrecie; emotkę gra „Pokaż”.
- **Wierzchowce.** ◀ nazwa ▶, przy nazwie ✓ gdy go masz (kłódka, gdy nie), pod nią „1/6”; kafelki tylko jego wyglądów.
- **Pasek przewijania** na PC, gdy rzeczy jest więcej niż 8 (zwierzaki), na telefonie, gdy więcej niż 4.
- **Ikona torby** tylko przy źródle zakupu.
- **Głowy.** Jedna zastępcza na ikonach: twarz `calm`, brwi 1, fryzura `hair_short` z kreatora. Nakrycie, które chowa
  włosy, zostaje bez fryzury. W podglądzie gra pokazuje twarz i włosy gracza.

## Zmiany w plikach UI

| Plik | Zmiana |
|---|---|
| `src/shared/Logic/WindowFrame.luau` | `WARDROBE = { w = 1240, h = 720 }`, `wardrobe = true` w `FIXED`, komentarz klasy L; `HEADER_WARDROBE` 52 na telefonie; `zoom(w, h, k)` |
| `src/client/Controllers/PremiumController.luau` | `size = WindowFrame.WARDROBE` zamiast `Size("L")`; tytuł z nazwą działu na telefonie |
| `src/client/UI/Components/Window.luau` | tytuł jako `Computed`, wysokość nagłówka z rejestracji okna, opcja sceny zamiast deski (bez paddingu treści), `UIScale` ze skali okna |
| `src/shared/Logic/GearLayout.luau` | nowe `WARDROBE` i `wardrobe(area, touch, compact)`: prostokąty podglądu, rzędu przycisków, półki, karty, zestawów |
| `src/shared/Logic/WardrobeShelf.luau` | nowy, czysty: stan kafelka, kolejność, tekst paska, krótka nazwa, filtr klasy |
| `src/client/UI/Components/LookTile.luau` | nowy: obraz, znak, pasek, zaznaczenie, przygaszenie (`VendorShop` bez zmian) |
| `src/client/UI/Screens/Wardrobe.luau` | z 1780 linii zostaje składanie okna i stan wyboru |
| `src/client/UI/Screens/Wardrobe/Preview.luau` | nowy: scena, viewport, kadr, dwa podesty, pół obrotu, tytuł nad głową, portret w ramce |
| `src/client/UI/Screens/Wardrobe/Shelf.luau` | nowy: przyciski rodzajów, filtr, wybór wierzchowca, siatka |
| `src/client/UI/Screens/Wardrobe/Picked.luau` | nowy: karta wybranej rzeczy, kupno, załóż, zdejmij, pokaż |
| `src/client/UI/Screens/Wardrobe/Sets.luau` | nowy: rząd na PC, widok pięciu zestawów na telefonie |
| `src/client/UI/Screens/WardrobeTransmog.luau` | rodzaj „Wygląd broni” na `LookTile` |
| `src/shared/Data/Cosmetics.luau` | grupy: Strój, Efekty (ze światłami i awansem), Towarzysze, Wyróżnienia, Gesty; barwniki poza oknem |
| `src/client/UI/WardrobeStart.luau`, `Controllers/MountController.luau`, `Controllers/PetController.luau` | otwieranie na właściwym dziale i rodzaju |
| `src/client/UI/Components/PreviewTurn.luau`, `src/shared/Logic/PreviewOrbit.luau` | pół obrotu, kadr z wysokości modelu |
| `src/client/Vfx/PreviewFx.luau` | aura i światło na postaci w nowym kadrze |
| `src/shared/Data/Localization/pl.luau`, `en.luau` | działy, stany, `cosmetic.<id>.sign` (podpis do 60), `.info`, `.short` |
| `src/shared/Logic/TextCaps.luau` | powierzchnia `wardrobeTile` dla nazw kafelka |
| `tests/` | `gearlayout`, `uiframe` (także `zoom` na pięciu ekranach), `previewturn`, `textcaps`; nowy `wardrobeshelf.spec` |

## Kolejność wdrożenia

1. Ikony 20 strojów (niżej). Działają też w obecnym oknie; cztery wspólne dopiero po ich imporcie do gry.
2. Usunięcie starych strojów i migracja konta (osobny pakiet, `garderoba-spis.md` pkt 5; wymaga zamienników nagród).
3. `Cosmetics` (grupy), `WardrobeShelf`, `GearLayout.wardrobe`, `WindowFrame` ze specami. Bez zmiany wyglądu.
4. `LookTile`, `Preview`, `Shelf`, `Picked`, `Sets`: Strój i Towarzysze, PC, telefon i tablet w jednym commicie.
5. Efekty (Światła po scaleniu `swiatla-v1`), Wyróżnienia i Gesty na tych samych częściach; usunięcie starego kodu z `Wardrobe.luau`.
6. Teksty: podpisy, `.short`, `.info`; `textcaps.spec`.
7. Później, gdy będą dane: barwienia strojów.

Krok 4 bez kroku 2 działa, ale „Moja klasa” pokaże ok. 70 kafelków zamiast 8.

## Ikony PNG 20 strojów

1. `<python z bpy> tools/postac/okno/render_postaci.py RENDERY`: 680×1000, przezroczyste, z modeli GLB (Strażnik Bramy
   i Astrolog z FBX paczki R02).
2. `python3 tools/postac/okno/ikony.py RENDERY <Graphics>/tylko_2d/kosmetyki`: 512 px, `outfit_b_<id>.png`. Gotowe:
   `okno-R03/ikony/`, podgląd `okno-R03/ikony_probka.png`.
3. `python3 tools/icons/import_ui.py --src <Graphics> --only kosmetyki`, wgranie zmienionych arkuszy `ui_shop_*`, id w
   `UiArtSheets`, `npm run icons` w `wiki/`.

Wersje: Mieszczanin v3, Szlachcic v3, Wędrowiec v4; Zimowe Święto jeszcze v3, bo powstaje v5. Nowa wersja stroju: zmień ścieżkę w `GLB` w `render_postaci.py` i powtórz kroki.

## Słabe strony makiety

- Ikony aur to obecne ikony gry (ciemna sylwetka, 128 px); są małe i mniej czytelne niż reszta. Warto zrobić nowe.
- Aura Żaru na podglądzie jest narysowana, nie zrzucona z gry. Prawdziwa może być słabsza.
- Podpis Rycerza Zmierzchu (latarnia) jest na plecach; na kafelku i na wprost widać tylko jej znak na piersi.
- Ramki powiększone ze 128 px; w grze rysuje je `PortraitFrame`.
- Ceny czterech wspólnych strojów (900) i Ogników (600), źródło Zimowego Święta, przeceny i stan posiadania są przykładowe.
- Czaprak konia: w modelach Barw herolda, Kruczego i Pogromcy Smoka strzemię (biały okruch) i klapa siodła przebijają
  przez materiał. W makiecie zamalowane, w grze trzeba poprawić modele (`tools/mountgear/kits_horse.py`).
- Wilki na kafelkach są wyrenderowane od nowa z `v3_pet_wolf_*.glb`: ikony `v3_ikona_*.png` mają uciętą łapę, a Wilk
  Zmierzchu stoi na nich tyłem.
- Błędne Ogniki pokazują ruch i kolor v1; ich v2 jest w pracy. Na kafelku są powiększone. Półka Świateł ma jedną rzecz.
- Lisek, sowa i reszta starych zwierzaków są prostsze od wilków; stoją do czasu nowych modeli.
- Czcionka Inter zamiast Builder Sans: szerokości nazw trzeba zmierzyć w grze.
