# Okno garderoby: projekt R02 (2026-12-22)

Makiety: `/mnt/project-files/zespol/postac/okno-R02/` (`plansza_pc.png`, `plansza_telefon.png`, każdy widok osobno,
angielskie w `en/`). To projekt, kod gry bez zmian. Układ B z R01 odrzucony; z niego została jednolita scena.
Stan przed: `garderoba-spis.md` pkt 4.

Źródła w `tools/postac/okno/`: `render_postaci.py` (stroje z głową z kreatora, Blender) → `obrazki.py` (obrazy makiety)
→ `renderuj.sh` (widoki i samokontrola `sprawdz.js`) → `plansza.py`; `ikony.py` robi ikony strojów.

## Układ

| | PC | Telefon 844×390 (998×461 w pikselach gry) |
|---|---|---|
| Okno | 1240×720 (nowy wyjątek `wardrobe` w `WindowFrame.FIXED`) | cały ekran pod paskiem Robloxa, nagłówek 52 |
| Działy | zakładki u góry z nazwą | ikony z lewej 60×58, nazwa w tytule: „Garderoba: Efekty” |
| Podgląd | 440×604, bez ramki, na scenie wspólnej dla całego okna; postać 470 | 262×358, postać 297 |
| Półka | 4 kolumny, 2 pełne rzędy, kafelek 174×191 | 4 kolumny, kafelek 152×136; drugi rząd widać w 77% obrazu |
| Wybrana rzecz | karta 112: nazwa, (i), podpis, źródło, przycisk | karta 64: nazwa, (i), podpis, przycisk; źródło pod (i) |
| Zestawy | rząd pięciu pod postacią | przycisk; półka zamienia się w pięć zestawów, „Wróć” |

**Mniejsze ekrany.** Gra skaluje UI (`Logic/UiScale`): na 1280×720 okno ma 827×480 px (`pc1280_stroj.png`), na
1024×576 i 800×600 744×432. Nie mieści się dopiero poniżej 744×432. Tablet 1024×768 (dotyk) ma okno na cały ekran,
1210 w pikselach gry: ten sam układ, podgląd 380, cele 52 (`tab_stroj.png`).

## Zasady

- **Kafelek.** Obraz 73% wysokości (telefon 71%) bez nakładek poza znakiem stanu 26 px w rogu: ★ w użyciu,
  ✓ masz, kłódka do zdobycia; rzecz do kupienia nie ma znaku. Pasek pod obrazem: nazwa w jednej linii i stan
  („W użyciu”, „Masz”, ◆ cena, ◆ cena i −30%, albo źródło jednym słowem). Stara cena stoi tylko przy „Kup”.
- **Nazwy.** Rozmiar 17, za długa maleje do 15 (`TextMeasure.fitSize`), nigdy „…” ani druga linia. Na kafelku tytuły są
  bez „Tytuł:”. Nazwa szersza niż 142 px przy 15 dostaje krótki klucz `cosmetic.<id>.short` („Pogromca Smoka” zamiast
  „Barwy Pogromcy Smoka”); pełna stoi w karcie. Pomiar czcionką Inter: 31 z 221 nazw pl, 25 en, w większości Rysy
  z przedrostkiem „Zarost:”. Pilnuje tego limit w `TextCaps`.
- **Kategorie.** Strój (Stroje, Wygląd broni, Rysy) · Efekty (Aury, Ślady, Broń, Awans) · Towarzysze (Zwierzaki,
  Wierzchowce) · Wyróżnienia (Tytuły, Ramki) · Gesty (Emotki). Dział z jednym rodzajem ma podpis zamiast przycisku.
  Zakładka „Światła” pojawia się dopiero z pierwszym gotowym światłem.
- **Filtr strojów.** „Moja klasa / Wszystkie”; „Moja klasa” = klasowe, za nimi wspólne. Kolejność na półce: w użyciu,
  posiadane, oferta tygodnia, do kupienia, do zdobycia (w makiecie kolejność przykładowa).
- **Bez** kafelków „Wkrótce”, kółek barwień i przełącznika „Przy tobie”.
- **Podgląd.** Stoi, obraca go gracz (przeciągnięcie, przycisk o pół obrotu). Kadr mieści cały strój: przy wysokiej
  ozdobie głowy kamera oddala się (Żelazny Lord: postać 442 zamiast 470). Zwierzak i wierzchowiec z bliska. Aura gra
  na postaci w jej stroju. Tytuł nad głową; ramka na portrecie; emotkę gra „Pokaż”.
- **Wierzchowce.** ◀ nazwa ▶, przy nazwie ✓ gdy go masz (kłódka, gdy nie), pod nią „1/6”; kafelki tylko jego wyglądów.
- **Ikona torby** tylko przy źródle zakupu.
- **Głowy.** Jedna zastępcza na ikonach: twarz `calm`, brwi 1, fryzura `hair_short` z kreatora. Nakrycie, które chowa
  włosy, zostaje bez fryzury. W podglądzie gra pokazuje twarz i włosy gracza.

## Zmiany w plikach UI

| Plik | Zmiana |
|---|---|
| `src/shared/Logic/WindowFrame.luau` | `WARDROBE = { w = 1240, h = 720 }`, `wardrobe = true` w `FIXED`, komentarz klasy L; `HEADER_WARDROBE` 52 na telefonie |
| `src/client/Controllers/PremiumController.luau` | `size = WindowFrame.WARDROBE` zamiast `Size("L")`; tytuł z nazwą działu na telefonie |
| `src/client/UI/Components/Window.luau` | tytuł jako `Computed`, wysokość nagłówka z rejestracji okna, opcja sceny zamiast deski (bez paddingu treści) |
| `src/shared/Logic/GearLayout.luau` | nowe `WARDROBE` i `wardrobe(area, touch, compact)`: prostokąty podglądu, rzędu przycisków, półki, karty, zestawów |
| `src/shared/Logic/WardrobeShelf.luau` | nowy, czysty: stan kafelka, kolejność, tekst paska, krótka nazwa, filtr klasy |
| `src/client/UI/Components/LookTile.luau` | nowy: obraz, znak, pasek, zaznaczenie, przygaszenie (`VendorShop` bez zmian) |
| `src/client/UI/Screens/Wardrobe.luau` | z 1780 linii zostaje składanie okna i stan wyboru |
| `src/client/UI/Screens/Wardrobe/Preview.luau` | nowy: scena, viewport, kadr, pół obrotu, tytuł nad głową, portret w ramce |
| `src/client/UI/Screens/Wardrobe/Shelf.luau` | nowy: przyciski rodzajów, filtr, wybór wierzchowca, siatka |
| `src/client/UI/Screens/Wardrobe/Picked.luau` | nowy: karta wybranej rzeczy, kupno, załóż, zdejmij, pokaż |
| `src/client/UI/Screens/Wardrobe/Sets.luau` | nowy: rząd na PC, widok pięciu zestawów na telefonie |
| `src/client/UI/Screens/WardrobeTransmog.luau` | rodzaj „Wygląd broni” na `LookTile` |
| `src/shared/Data/Cosmetics.luau` | grupy: Strój, Efekty (z awansem), Towarzysze, Wyróżnienia, Gesty; barwniki poza oknem |
| `src/client/UI/WardrobeStart.luau`, `Controllers/MountController.luau`, `Controllers/PetController.luau` | otwieranie na właściwym dziale i rodzaju |
| `src/client/UI/Components/PreviewTurn.luau`, `src/shared/Logic/PreviewOrbit.luau` | pół obrotu, kadr z wysokości modelu |
| `src/client/Vfx/PreviewFx.luau` | aura na postaci w nowym kadrze |
| `src/shared/Data/Localization/pl.luau`, `en.luau` | działy, stany, `cosmetic.<id>.sign` (podpis do 60), `.info`, `.short` |
| `src/shared/Logic/TextCaps.luau` | powierzchnia `wardrobeTile` dla nazw kafelka |
| `tests/` | `gearlayout`, `uiframe`, `previewturn`, `textcaps`; nowy `wardrobeshelf.spec` |

## Kolejność wdrożenia

1. Ikony 20 strojów (niżej). Działają też w obecnym oknie; cztery wspólne dopiero po ich imporcie do gry.
2. Usunięcie starych strojów i migracja konta (osobny pakiet, `garderoba-spis.md` pkt 5; wymaga zamienników nagród).
3. `Cosmetics` (grupy), `WardrobeShelf`, `GearLayout.wardrobe`, `WindowFrame` ze specami. Bez zmiany wyglądu.
4. `LookTile`, `Preview`, `Shelf`, `Picked`, `Sets`: Strój i Towarzysze, PC, telefon i tablet w jednym commicie.
5. Efekty, Wyróżnienia i Gesty na tych samych częściach; usunięcie starego kodu z `Wardrobe.luau`.
6. Teksty: podpisy, `.short`, `.info`; `textcaps.spec`.
7. Później, gdy będą dane: rodzaj `light` (Światła) i barwienia strojów.

Krok 4 bez kroku 2 działa, ale „Moja klasa” pokaże ok. 70 kafelków zamiast 8.

## Ikony PNG 20 strojów

1. `<python z bpy> tools/postac/okno/render_postaci.py RENDERY`: 680×1000, przezroczyste, z modeli GLB (Strażnik Bramy
   i Astrolog z FBX paczki R02).
2. `python3 tools/postac/okno/ikony.py RENDERY <Graphics>/tylko_2d/kosmetyki`: 512 px, `outfit_b_<id>.png`. Gotowe:
   `okno-R02/ikony/`, podgląd `okno-R02/ikony_probka.png`.
3. `python3 tools/icons/import_ui.py --src <Graphics> --only kosmetyki`, wgranie zmienionych arkuszy `ui_shop_*`, id w
   `UiArtSheets`, `npm run icons` w `wiki/`.

Nowa wersja stroju: zmień ścieżkę w `GLB` w `render_postaci.py` i powtórz kroki.

## Słabe strony makiety

- Ikony aur to obecne ikony gry (ciemna sylwetka, 128 px); są małe i mniej czytelne niż reszta. Warto zrobić nowe.
- Aura Żaru na podglądzie jest narysowana, nie zrzucona z gry. Prawdziwa może być słabsza.
- Podpis Rycerza Zmierzchu (latarnia) jest na plecach; na kafelku i na wprost widać tylko jej znak na piersi.
- Ramki powiększone ze 128 px; w grze rysuje je `PortraitFrame`.
- Ceny czterech wspólnych strojów (900), źródło Zimowego Święta, przeceny i stan posiadania są przykładowe.
- Na 1280×720 napis 15–17 ma 10–11 px, jak w innych oknach gry.
- Czcionka Inter zamiast Builder Sans: szerokości nazw trzeba zmierzyć w grze.
