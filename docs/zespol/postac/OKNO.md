# Okno garderoby: projekt R01 (2026-12-22)

Makiety: `/mnt/project-files/zespol/postac/okno-R01/` (angielskie w `en/`). Źródła: `tools/postac/okno/`
(`wytnij.py` → `ikony.py`, `renderuj.sh`; samokontrola nakładania, ucięć i celów dotyku w `sprawdz.js`).
Stan przed: `garderoba-spis.md` pkt 4. To projekt, kod gry bez zmian. **Polecany układ: A.**

## Układy

| | A „Lustro i półka” | B „Scena” |
|---|---|---|
| Rozmiar PC | L 1010×650, bez wyjątku | 1240×740, wymaga wyjątku w `WindowFrame.FIXED` |
| Kategorie | zakładki u góry (telefon: ikony z lewej) | pasek ikon z lewej |
| Podgląd | z lewej na całą wysokość; postać 392 px, telefon 258 | środek okna; postać 438 px, telefon 206 |
| Lista | siatka 4 kolumny, 8 kafelków naraz na PC | jeden rząd na dole, przewijany w bok, 7 naraz |
| Wybrana rzecz | belka pod siatką | karta obok postaci |

A: na telefonie postać jest o 25% większa niż w B, na PC widać wszystko dla klasy bez przewijania, a okno trzyma
rozmiar L. B ma ładniejszą scenę na PC, ale rząd w bok źle znosi „Wszystkie” (20 strojów) i mysz.

## Zasady wspólne

- **Kategorie:** Strój (Stroje, Wygląd broni, Rysy) · Efekty (Aury, **Światła**, Ślady, Broń, Awans) · Towarzysze
  (Zwierzaki, Wierzchowce) · Wyróżnienia (Tytuły, Ramki) · Gesty (Emotki). Efekt awansu przechodzi z Gestów do Efektów.
- **Filtr strojów:** tylko „Moja klasa / Wszystkie”. „Moja klasa” = stroje klasy, za nimi wspólne; filtr „Wspólne” znika.
  Kolejność: założony, posiadane, oferta tygodnia, do kupienia, do zdobycia.
- **Kafelek:** obraz, nazwa (do 2 linii), jeden znacznik stanu w lewym górnym rogu: „Założony” (bursztyn), ✓
  (posiadany), ◆ cena, ◆ cena i −30% (oferta tygodnia), kłódka i źródło jednym słowem (Quest, Boss, Arena, Sezon 1).
  Rzecz do zdobycia ma przygaszony obraz. Pełne źródło stoi w opisie wybranej rzeczy (`obtainText`).
- **Wybrana rzecz:** nazwa, (i), jedna linia podpisu (do 60 znaków), źródło, jeden główny przycisk. Pod (i): opis
  warstw i drobiazgów. „Zdejmij” wraca do stroju klasy, więc osobny kafelek „Strój klasy” znika.
- **Podgląd:** stoi; obraca go gracz (przeciągnięcie, przycisk o pół obrotu). Zwierzak: „Z bliska / Przy tobie”.
  Wierzchowiec: strzałki zmieniają wierzchowca, kafelki pokazują tylko jego wyglądy.
- **Zestawy:** PC rząd pięciu, telefon przycisk „Zestawy” (lista, „Załóż”, „Zapisz obecny”). Kłódka = Garderoba+.
- **4 barwienia stroju:** kółka przy prawej krawędzi podglądu (oryginał + 4). Dziś barwniki nie działają na strojach B,
  więc rząd **nie pojawia się w grze**, dopóki strój nie ma danych barwienia. Zakładka „Barwniki” znika razem ze starymi
  strojami; 24 barwniki-nagrody czekają na decyzję.
- **Światła:** nowy rodzaj `light` z własnym miejscem, noszony razem z aurą. Cztery kafelki na makiecie to przykłady.
- Telefon: makieta liczona w pikselach gry 998×461 (skala 0,846), dlatego każdy cel ma 52 (= 44 px na ekranie).
  Nagłówek tego okna musi mieć 52 zamiast dzisiejszych 44.

## Pliki do zmiany

| Plik | Zmiana |
|---|---|
| `src/client/UI/Screens/Wardrobe.luau` (1780 l.) | zostaje składaniem okna; części do folderu `Wardrobe/`: `Preview` (viewport, orbita), `Shelf` (siatka), `Picked` (belka), `Sets`, `Entries` (stan i kolejność) |
| `src/client/UI/Components/LookTile.luau` | nowy kafelek 144×147; `VendorShop` bez zmian (używają go sklepy NPC) |
| `src/shared/Logic/GearLayout.luau` | nowe prostokąty `wardrobe` (PC i telefon); `tests/gearlayout.spec` |
| `src/shared/Logic/WardrobeShelf.luau` | nowy: stan i kolejność kafelków, czysta logika + spec |
| `src/shared/Data/Cosmetics.luau` | grupy (5), kolejność rodzajów, rodzaj `light` |
| `src/client/UI/WardrobeStart.luau`, `MountController`, `PetController`, `PremiumController` | otwieranie na właściwej zakładce |
| `src/client/UI/Screens/WardrobeTransmog.luau` | jako rodzaj w kategorii Strój |
| `src/client/UI/Components/PreviewTurn.luau`, `src/shared/Logic/PreviewOrbit.luau` | pół obrotu; kadr na zwierzaka; `tests/previewturn.spec` |
| `Data/CosmeticStyles`, `Logic/CosmeticRules`, `Logic/Premium` (zestawy), `Util/CosmeticLook`, `Vfx/PreviewFx`, `CosmeticFxController`, `CosmeticService` | światła |
| `Data/Localization/pl.luau`, `en.luau` | grupy, stany, podpisy `cosmetic.<id>.sign`, opisy `.info`; limity `TextCaps` |

## Kolejność wdrożenia

1. Ikony 16 strojów (niżej): działają też w obecnym oknie.
2. Usunięcie starych strojów i migracja konta (osobny pakiet, `garderoba-spis.md` pkt 5; wymaga zamienników nagród).
3. Nowe grupy, `WardrobeShelf`, `GearLayout.wardrobe` ze specami.
4. `LookTile`, `Wardrobe/*`: Strój i Towarzysze, PC i telefon razem.
5. Podgląd zwierzaka z bliska (`PetRig` w viewporcie), kadr wierzchowca.
6. Efekty z rodzajem `light` i pierwszymi światłami; Wyróżnienia i Gesty na tym samym kafelku.
7. Barwienia: dopiero gdy strój ma cztery wersje tekstury koloru; wtedy pojawia się rząd kółek.

Krok 4 bez kroku 2 działa, ale „Moja klasa” pokaże ok. 70 kafelków zamiast 8.

## Ikony PNG 16 strojów

1. `python3 tools/postac/okno/wytnij.py`: wycina postacie z zaakceptowanych plansz (szare tło, 3/4 z przodu).
2. `python3 tools/postac/okno/ikony.py <Graphics>/tylko_2d/kosmetyki`: 512 px, przezroczyste, od głowy do kolan,
   `outfit_b_<id>.png`. Gotowe 16 plików: `okno-R01/ikony/`, podgląd `okno-R01/ikony_probka.png`.
3. `python3 tools/icons/import_ui.py --src <Graphics> --only kosmetyki`: komórki 128 px w atlasie `ui_shop_*` i
   `Data/UiArt`; zmienione arkusze trzeba wgrać i wpisać id (`UiArtSheets`), potem `npm run icons` w `wiki/`.
4. Docelowo render z modelu (przezroczyste tło, ten sam kadr, twarz z gry zamiast pustej głowy): funkcja
   `setup_scene` + `shoot` z `tools/postac/stroje/*_kit.py`, podmiana w kroku 2. Nowe wspólne stroje od razu tak.

## Słabe strony makiety

- Głowy są puste, bo takie są rendery strojów. W grze podgląd ma twarz i włosy gracza.
- Podpis Rycerza Zmierzchu (latarnia) jest na plecach, więc na kafelku go nie widać; trzeba obrócić podgląd.
- Wierzchowiec w podglądzie to powiększona ikona 128 px (w repo nie ma większego renderu).
- Cztery wspólne stroje to sylwetki zastępcze z innych strojów; ceny i światła są przykładowe.
- Czcionka Inter zamiast Builder Sans; długie nazwy trzeba zmierzyć `TextMeasure.fitSize`.
