# Okno kreatora: projekt R01, v2 (2026-12-23), w kodzie od v3

Przyjęte (100) dla PC. **Telefon ma wyglądać tak samo jak PC** (uwaga właściciela: makiety `okno_telefon_*` z ikonami z
boku wyglądały „jak inne UI”, nie używać ich): ta sama rama z okuciami, tabliczka „Nowy bohater”, zakładki u góry z ikoną
i nazwą, lewa tablica z klasami i podglądem, prawa z miniaturami, dolna belka z imieniem. Tylko ciaśniej.

- Obrazy makiety: `/mnt/project-files/zespol/kreator/R01/okno/okno_pc_*`. **Obrazy układu z kodu** (PC, w grze, telefon):
  `/mnt/project-files/zespol/kreator/R02/okno/`, robi je `uklad.sh` z prawdziwych liczb `Logic/LookLayout`.
- Źródła tutaj: `rendery.py` (Blender: warstwy miniatur, podgląd, sylwetki) → `zloz.py` (nakłada i barwi warstwy) →
  `makieta.html` + `renderuj.sh`. Styl i części jak w przyjętej garderobie (okno-R03).

## Układ (piksele gry, 1920×1080)

| Część | Kreator PC | „Wygląd” w grze PC | Telefon 998×461 (cele 52 = 44 pt) |
|---|---|---|---|
| Okno | 1400×810 na środku | 1240×720, jak garderoba | cały ekran pod paskiem Robloxa |
| Nagłówek | „‹ Wróć”, tabliczka „Nowy bohater” | „Wygląd”, × | jak PC, pas 44 (jak każde okno) |
| Lewa tablica | 544: klasy 70, przełącznik stroju 36, podgląd 524×546 | sam podgląd | 280: klasy 54×52 bez nazw (nazwa nad postacią), podgląd 268×246 z przełącznikiem u góry |
| Zakładki | 5 u góry, ikona i nazwa, 48 | to samo | to samo, 52, mniejsze odstępy |
| Prawa tablica | nazwa wybranej rzeczy, miniatury, kolory na dole | to samo | nazwa, „Kup” i kolory w jednym rzędzie, pod nimi miniatury przewijane |
| Belka | imię, kostka, „Utwórz i graj” | koszt, „Zmień wygląd” | jak PC, 52 |

Jedna funkcja dla wszystkich rozmiarów: `Logic/LookLayout` (`window`, `page`, `nameRow`, `tabWidths`); gdy brakuje
miejsca, najpierw maleją marginesy, potem znikają nazwy klas i podpis „Imię bohatera”.

- **Pod podglądem:** „Losuj”, „Cofnij”, a po prawej dwa okrągłe przyciski: miecz (dymek „Pokaż atak”, raz pierwsza
  umiejętność klasy, jak dziś) i obrót. **Pod klasami:** mały przełącznik „Strój gry | Mój awatar”, działa jak dziś
  (ustawienie konta `robloxAvatar`). Oba są tylko w kreatorze; w oknie „Wygląd” ich nie ma, strój przełącza garderoba.
- **Strój** (tylko kreator, pierwsza i otwarta na start; 2026-12-24): 5 prostych, darmowych strojów klasy w jednym rzędzie, obrazy z `ui_starters_*`
  z nazwą na dole; na PC nad nimi jedno zdanie podpowiedzi. Kadr podglądu jak w Sylwetce.
- **Twarz:** 8 twarzy (4×2, kadr od brwi do brody, prawie na wprost), 6 brwi (sam pas oczu), 8 kolorów oczu, 16 odcieni skóry. Na telefonie przewija się całość.
- **Telefon:** widać kawałek następnego rzędu, żeby było jasne, że lista się przewija. Kafelek fryzury ok. 106×122, 6 w rzędzie.
  Lista otwiera się na wybranej rzeczy. Sylwetki przewijają się w bok, suwaki stoją obok nich.
- **Włosy:** 16 fryzur (6 w rzędzie, 125×146), 12 kolorów. **Zarost:** 16, te same kolory (kolor jest wspólny).
- **Ozdoby:** 8 ozdób, 10 malunków, 6 kolorów malunku; ten sam kafelek, dwa podpisane rzędy.
- **Sylwetka:** 6 gotowych i trzy suwaki: wzrost, budowa (szerokość i grubość razem), głowa. Bez liczb: kreska na
  środku znaczy „zwykła”, a wynik widać na postaci.
- Na wierzchu tylko nazwa wybranej rzeczy. Nazwy pozostałych w dymku (PC). (i) przy klasach: jak gra klasa, trzy paski,
  opis. (i) przy sylwetce: tylko wygląd, stroje się dopasują.
- **Płatne:** cena w lewym dolnym rogu kafelka (nie zasłania twarzy), kłódka na próbce skóry. Można je przymierzyć; wtedy obok nazwy stoi „Kup ◆ 200”. Po zakupie
  cena znika. Pytanie przy „Utwórz i graj” z płatną rzeczą zostaje, jak jest.
- **Losuj** losuje wygląd (kostka przy imieniu losuje imię). **Cofnij** cofa ostatnią zmianę, także losowanie, do 20
  kroków; na początku jest szary. Zastępuje „Domyślny”. Przeciąganie suwaka to jeden krok.

## Co zniknęło z wierzchu

- Pasek „jak gra klasa” pod sceną: zdanie i paski przechodzą pod (i). Pokaz ataku i „Strój gry | Mój awatar”
  **zostają** (właściciel już je przyjął), tylko mniejsze.
- Suwaki szerokość i grubość osobno, typ ciała, smukłość, „Zeruj ciało”. Zapisane wartości zostają na postaci, dopóki
  gracz nie ruszy budowy albo nie wybierze gotowej sylwetki („Średnia” zeruje wszystko).

## Kamera

FOV 40, cel na osi postaci. Kąt 0 = twarz na wprost.

| Zakładka | Widać (wysokość) | Odległość | Kąt | W kadrze |
|---|---|---|---|---|
| Twarz | 2,4 studa | 3,3 | 12° | głowa i ramiona |
| Włosy | 2,8 | 3,8 | 38° | cała fryzura, bok i końce |
| Zarost, Ozdoby | 2,6 | 3,6 | 20° | głowa i pierś (długie brody) |
| Sylwetka | 6,9 | 9,4 | 25° | cała postać na podeście |

- Telefon: przełącznik i przyciski stoją na podglądzie, więc kamera cofa się tyle, żeby włosy były pod przełącznikiem, a
  w Sylwetce stopy nad przyciskami (`LookLayout.cover` → `LookShots.view`).
- „Mój awatar”: na każdej zakładce cała postać, bo wybory z listy na niej nie widać.

- Zmiana zakładki: 0,35 s, łagodny start i koniec, naraz odległość, cel i kąt. Potem stoi; nic nie kręci się samo.
- Przeciąganie obraca (jak dziś), przycisk ↷ obraca o pół obrotu i z powrotem. Kółko i szczypanie przybliżają.
- Kąt zakładki ustawia się tylko przy jej zmianie. Kto obrócił postać tyłem i klika fryzury, dalej widzi tył.
- Przy innym wzroście lub głowie cel idzie za prawdziwą głową, a odległość rośnie z jej skalą.
- Zmiana klasy zmienia strój w tym samym kadrze.
- Pokaz ataku: kamera odjeżdża do kadru Sylwetki (0,35 s), ruch i efekt jak dziś (2,6 s), kamera wraca do zakładki.

## Miniatury: polecam wypieczony atlas z warstwami

| | ViewportFrame na kafelek | Atlas z trzech warstw |
|---|---|---|
| Zakładka Włosy | 16 rzutni, ok. 140 tys. trójkątów (głowa 4412 + oczy 260 + fryzura śr. 4190), ok. 200 instancji | 48 `ImageLabel`, bez 3D |
| Zmiana koloru włosów lub skóry | 16 rzutni rysuje się od nowa | nowy `ImageColor3` na 16–32 obrazkach |
| Otwarcie zakładki | klonowanie ok. 100 siatek, przycięcie na telefonie | nic; atlasy wczytane przy otwarciu okna |
| Pamięć | 16 buforów obrazu + siatki 15 fryzur | 3 atlasy 1024×1024, razem najwyżej 12 MB bez kompresji |
| Nowa fryzura | nic do zrobienia | jeden render i ponowne wgranie atlasu |

Jak działa: kafelek to trzy obrazki w tym samym miejscu. `skora` (biała, `ImageColor3` = skóra), `stale` (oczy, koszula),
`wlosy` (białe, `ImageColor3` = kolor włosów, z wycięciem tam, gdzie zasłania je głowa). Spinki i pierścienie w zaroście to
czwarty obrazek bez barwienia (10 rzeczy). **Miniatury na makiecie powstały dokładnie tak**, a nie jako 48 osobnych
renderów w kolorze, więc jakość jest sprawdzona.

- Barwa: warstwy są renderowane w szarości `#DCDCDC`, więc tint = kolor / 0,863 (najwyżej 1). Skóra zgadza się z modelem.
  Włosy trzeba przygasić, bo szare pasma leżą na kolorze: tint = 0,72 × kolor / 0,863 + 0,28 × (0,57; 0,57; 0,60).
- **Oczy:** tekstura oka (cień powieki, światło) szarzy barwę, więc oko dostaje kolor próbki z nasyceniem ×1,35 i jasnością
  ×1,15 (`eye_paint` w `rendery.py`); wtedy tęczówka na ekranie czyta się jak próbka. W grze to samo przeliczenie
  sprawdzić przy świetle podglądu.
- **Zarost** ma własny kadr (o ok. 10% dalej i niżej), żeby najdłuższe warkocze mieściły się w kafelku, i własną bazę głowy.
- Komórki 146×170: włosy 15, zarost 15, ozdobne pierścienie 10, baza głowy 3, baza zarostu 4, twarze 8×3, brwi 6 + 2, sylwetki 6×3 po dwie
  komórki, malunki 9, ozdoby 7. Razem ok. 131, po 42 w atlasie: 3 atlasy tylko z brwiami po dwie w komórce (4 komórki mniej).
- Uproszczenia: miniatury włosów i zarostu są zawsze na twarzy Ardena, twarze zawsze w krótkich włosach, tęczówki w
  jednym kolorze. Dokładny wygląd pokazuje duży podgląd, jedyna rzutnia 3D w oknie.
- Zanim atlas będzie wgrany, kafelek pokazuje nazwę, a zakładka samą nazwę bez ikony.

### Kontrakt `Data/LookTiles` (generowany)

```lua
SHEETS = { "ui_looks_01.png", ... }                -- arkusze 1024; id w Data/UiArtSheets, brak albo "" = niewgrany
frames[kadr] = { under = {Layer}, over = {Layer}, focus = 0..1 } -- baza pod i nad warstwami; focus = co zostaje przy cięciu wysokości
tiles[id] = { frame = kadr, layers = {Layer} }     -- id z ClassLooks / BodyLooks; hair_shaved i beard_none: layers = {}
tabs[zakładka] = Layer                             -- face, hair, beard, extras, body
Layer = { sheet = "ui_looks_01.png", x, y, w, h, tint = "skin" | "hair" | "paint" | nil }
```

Kadry: `face`, `hair`, `beard`, `brows` (2:1), `body`, `detail`, `paint`. Wszystkie warstwy jednego kafelka mają ten sam
rozmiar. Barwione warstwy w szarości `#DCDCDC`. Przeliczenie barwy: `Logic/LookTileArt`.

## Kod

| Plik | Co robi |
|---|---|
| `Logic/LookLayout` | układ obu okien i stron, na PC, tablecie i telefonie |
| `Logic/LookShots`, `Logic/LookHistory` | kadry kamery i przejście; „Cofnij”, 20 kroków, suwak jako jeden krok |
| `Logic/LookTileArt`, `Data/LookTiles` | warstwy i barwa kafelka; atlas |
| `UI/Components/LookPicker/` | `Model` (wybór, ceny, losowanie, cofanie, zakup), `Tile`, `Swatches`, `Body`, `Tools`, `init` (zakładki i strona) |
| `UI/Components/LookPreview` | jedyna rzutnia 3D: podest, kadry, obrót, pokaz ataku i figura awatara (dawny `ClassScene`) |
| `UI/Screens/CharacterSelect/Creator`, `UI/Screens/LookWindow` | dwa okna z tych części |
| `Util/AvatarBuild` (`eyePaint`) | kolor oczu ×1,35 / ×1,15, tylko głowa B |

Serwer, zapis postaci i ceny bez zmian. Zostało: atlas (`tools/postac/glowa/atlas.py` z `rendery.py`) z ikonami zakładek
(`ikony/*.svg`) i wygenerowany `Data/LookTiles`.

## Obiegi i słabe strony

1. Koszula zajmowała pół miniatury, a brwi były na łysych głowach: ciaśniejszy kadr, brwi jako sam pas oczu, większe okno.
2. Zarost ginął przy długich włosach: teraz na krótkich włosach i z bliska. Na telefonie brakowało nazwy klasy.
3. Sylwetki jako szare posągi wyglądały martwo: teraz zwykła postać w kolorach gracza. Telefon: (i) wchodziło na kafelek,
   a wybrana broda była poza widokiem; lista otwiera się teraz na wybranej rzeczy.
4. v2, po uwagach: twarze z bliska i na wprost, oczy w kolorze próbki, suwaki bez „0%”, całe długie brody, wyraźny trzeci
   rząd na telefonie, powrót pokazu ataku i przełącznika stroju.
5. v3, w kodzie: telefon w wyglądzie PC; „Losuj” i „Cofnij” bez ikon; na telefonie postać schodzi spod przełącznika i
   przycisków.
