# Arena v04: poprawka po grze (2026-12-17)

Wygląd v04 (ocena 100) bez zmian. Poprawione dwie rzeczy, które właściciel zobaczył w grze.

## 1. „Między witrażami są dziury”

Co było źle:
- Nad oknami górnej kondygnacji (pas 25,6–27,2) powłoka miała szczelinę przez cały obwód. Za nią stała tylna ściana
  galerii od strony areny, zwrócona przodem do środka. Roblox rysuje ścianę tylko od przodu, więc z zewnątrz był
  tam prześwit na wylot (w Blenderze tego nie widać, bo Cycles rysuje obie strony).
- Szyby witraży, ciemne wypełnienia łuków i wzory na piasku to pojedyncze płaszczyzny. `recalc_face_normals`
  ustawiał im stronę losowo, więc mniej więcej połowa szyb patrzyła do środka i w grze okno było dziurą.
- Arkada parteru: za ciemnym wypełnieniem łuku nie było tylnej ściany ani spodu stropu. Patrząc z ukosa, widać
  było przez nią arenę.

Co zmieniono (`build.py`):
- Ciemny, cofnięty pas cienia nad oknami jest teraz zamkniętą bryłą, a attyka ma spód. Wygląda tak jak w v04.
- Pojedyncze płaszczyzny dostają kopię od tyłu, przesuniętą o 0,01 (`two_sided`, 354 ściany, ok. 1,5 tys.
  trójkątów). Szyba siedzi 0,1 za licem muru, przed ciemnym wypełnieniem wewnętrznej galerii (wcześniej 0,6, za nim).
- Arkada parteru ma ciemną tylną ścianę przez całe przęsło, strop ze spodem i posadzkę.

## 2. „Wejścia zamknięte, nie da się wejść” / „wejście z drugiej strony prowadzi do niczego”

Gra stawia model z rot 270: Blender −X to mapa południe, czyli wyjście do miasta (`exit` areny, `arrive`, tablica).
- **Brama główna, południowa (bok 4, Blender −X), otwarta.** Brona jest podniesiona (widać zęby pod szczytem łuku),
  ciemne wypełnienie zniknęło. Wybrukowane przejście (9 szerokości) prowadzi przez wieżę, a potem obmurowanym
  przekopem przez trybuny prosto na piasek. Ściany przekopu schodzą stopniami razem z rzędami ław, mają latarnie,
  a u wylotu stoją dwa filary bramy z koszami ognia i herbami. Galeria przechodzi nad przekopem mostkiem
  z balustradą. Przed bramą jest płaski próg zamiast schodków.
- **Pozostałe trzy bramy są zamknięte.** Północna (Latarnia) i dwie bramy wojowników (zachód, wschód) mają
  dębowe wrota z okuciami za opuszczoną do ziemi broną. Małe bramy wojowników w murze areny dostały opuszczoną kratę.
- **Kolizja (`tools/kit/arena_model.py`):** przejście przez wieżę, mur areny i trybuny jest puste na szerokość 9.
  Ściany przekopu, filary i mostek mają swoje bryły. Bramy północna, zachodnia i wschodnia są pełne, łącznie
  z dawnymi przejściami wojowników (zamknięta brona, więc przejścia nie ma). Świateł dalej 8 (limit testu); przekop świecą latarnie (Neon)
  i kosze ognia na filarach.

Rendery: `fix_1.png` (pas okien z bliska), `fix_2.png` (otwarta brama z zewnątrz), `fix_3.png` (brama od środka).
Model: `python3 tools/kit/arena_model.py --art art/zespol/pvp/arena --glb art/zespol/pvp/arena/game
--data src/shared/Data/Town/Models` (potem `stylua` na pliku danych).

Budżet: budynek ma teraz 152 099 trójkątów w 29 siatkach (największa 17 064, limit importu 20 000). Wcześniej było
ok. 146 tys.: przybyło ok. 6 tys. na przekop, wrota i tylne kopie płaszczyzn. Posągi bez zmian. Światła: 8.
Na `fix_2` zabudowa miasta przed bramą jest schowana, żeby nie zasłaniała kamery (razem z gruntem, stąd niebieskie tło).
Testy lune: 12 468 zaliczonych, 0 błędów.

## Druga poprawka po krytyku (2026-12-17, R07)

1. **Arkada parteru nie wygląda już jak wejścia.** Każdy ostrołuk parteru (wszystkie 36 przęseł, także te przy
   otwartej bramie) ma w grubości muru niską kamienną balustradę na 3,8 wysokości, czyli ok. 1/3 otworu: pełny
   cokół, kwadratowe tralki i poręcz (`arcade_rail`). Kolizja powłoki sięga teraz do lica arkady (`FAC + 1`), więc
   nie da się wejść nawet we wnękę łuku. Render `fix2_2.png`: trzy zamknięte bramy (północna, zachodnia, wschodnia)
   z tej samej odległości co `fix_2`, obok siebie.
2. **Przejście ciemniejsze, z boniowaniem.** Ściany przekopu i ościeża bramy w wieży mają ciemnoszary blok
   (kamien_ciemny, czasem szarość muru areny) na ciemnych spoinach, warstwy co 1 studs, co druga przesunięta o pół
   bloku (`passage_courses`). Posadzka przejścia też ciemna (kamien_ciemny, spoina sadzy co 3 studs). Latarnie na
   ścianach przekopu świecą w renderze słabiej (w grze to i tak Neon, bez światła). Render `fix2_3.png`.
   **Linie i kręgi w oknach 4 i 5** nie były przezroczystością szyby: szyba stała dokładnie w płaszczyźnie tylnej
   ściany chodnika za arkadą (kamien_ciemny) i obie powierzchnie walczyły ze sobą (w grze migotałoby). Szyba stoi
   teraz 0,15 przed nią, a strop chodnika, który wystawał 0,4 przez okno (ciemna pozioma kreska), kończy się za
   szybą. Dodatkowo szyba w renderze świeci tylko emisją, jak Neon w grze. Render `fix2_4.png` (widok `fix_1`).
3. **Próg w kontekście.** `fix2_1.png` to kadr `fix_2` z gruntem na poziomie placu i brukowaną ulicą od progu.
   W grze plac areny (góra modelu, y = 7) leży równo z płaskowyżem „arena” z `Data/Town/city.luau` (y = 7), który
   ciągnie się jeszcze ok. 17 studs na południe od placu i dopiero tam łagodnie opada; przy bramie nie ma schodów
   miasta, więc w renderze ich nie ma. Próg (górą +0,04) i plac (0) schodzą się z gruntem bez szczeliny i stopnia.

Rendery: `python3 art/zespol/pvp/arena/render_fix.py 1234` (zabudowa miasta v04 nie pasuje pod model gry, więc jest
schowana, a zamiast niej płaski grunt i ulica).
Budżet: budynek 156 019 trójkątów (po scaleniu płaskich ścian 155 759) w 29 siatkach, największa 12 337 (limit
20 000); przybyło ok. 3,7 tys. (balustrady ok. 3 tys., boniowanie ok. 0,6 tys.). Światła w grze: 8. Testy
`lune run tests/run.luau arena`: 109 zaliczonych, 0 błędów.
