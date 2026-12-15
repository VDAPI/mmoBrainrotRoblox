# Audyt: ekrany wczytywania i przejścia (start_wczytywanie) · R01 · 2026-12-15

Werdykt: ekran wejścia jest dopracowany technicznie (nigdy nie wisi, wraca po „Graj”), ale wygląda jak złote popołudnie,
a nie „chłodny zmierzch”, mówi do nowego gracza „czeka na Twój powrót”, a ekran podróży to zupełnie inny, goły ekran.
Przy wejściu w świat oba ekrany mogą pokazać się jeden po drugim.

## Stan teraz (co gracz widzi)
1. 0–2 s: logo Roblox, potem ciemnobrązowe tło, złoty napis VAELTHORN zwykłą czcionką z poświatą, ozdobnik ◆, podtytuł
   „Kraina czeka na Twój powrót”, unoszące się iskry.
2. Po 1–2 s wjeżdża tło: malowane niebo „Łąki” (złote popołudnie, 17:00), przyciemnione brązem.
3. Na dole żelazny panel: etap („Łączenie ze światem…” → „Wczytywanie świata…” → „Wczytywanie postaci…”), procenty,
   złoty pasek z połyskiem, porada zmieniana co 6 s (10 porad, losowa kolejność).
4. Ekran nigdy się nie poddaje: po 45 s pisze „Serwer wczytuje się dłużej…” i czeka.
5. Znika nad wyborem postaci (rozmyte miasto, muzyka menu startuje dopiero teraz; wcześniej cisza).
6. Po „Graj” ten sam ekran wraca z napisem „Wczytywanie postaci…” i paskiem od 70%, znika, gdy postać ma korpus.
7. Pod spodem od razu włącza się drugi ekran (podróży): jednolite brązowe tło, nazwa mapy, poziomy i strefa,
   porada. Ten sam ekran przy każdej podróży, portalu, jaskini, bossie i nawet po śmierci.
8. Ekran podróży trwa zwykle ok. 1 s (porada nieczytelna), a po 8 s gaśnie sam, nawet gdy ziemia się jeszcze nie wczytała.

## Problemy (od najważniejszego)
1. **Nie ten styl.** Tło to złote popołudnie łąk, cienie i tło brązowe (#120D08), a biblia stylu każe granatowy
   wieczór, ośnieżone szczyty i ciepłe okna. Pierwsze wrażenie gracza jest inne niż gra po decyzji z 15.12.
   Dowód: Loading.client.luau:24-25 (laki ft), :28 (night #120D08); STYL.md „UI: granat i łupek jako tło”.
2. **Dwa różne ekrany jeden po drugim przy wejściu w świat.** Ekran wejścia znika, gdy postać ma korpus + 0,6 s,
   a serwer trzyma postać zakotwiczoną do potwierdzenia ziemi (do 10 s) i dopiero potem gasi ekran podróży.
   Gracz widzi: złoty ekran → przenikanie → goły brązowy ekran z nazwą mapy → świat. Dowód: ScreenController.luau:466-474,
   CharacterService.luau:249 i 305, Placement.luau:18 (HOLD_TIMEOUT 10).
3. **Ekran podróży to inny świat wizualnie.** Bez tła, bez paska, bez ozdobnika, inne kolory i rozmiary
   (WorldController.luau:404-432). Gracz nie czuje, że to ta sama gra.
4. **Tekst nie dla nowego gracza.** „Kraina czeka na Twój powrót” (:54-55) przy pierwszym wejściu; po „Graj” etap
   „Wczytywanie postaci…” zamiast „Wkraczasz do świata” (:533-536). Porady to późna gra: ulepszenia +6, Elity II,
   błogosławieństwa, depozyt, reset bossów (pl.luau:1780-1789). Na telefonie porada „M otwiera mapę, Tab…” nie ma sensu.
5. **Telefon: drobny tekst.** Cały ekran wejścia używa TextScaled z minimum 10 px (:135-139), wbrew zasadzie
   „Bez TextScaled” (UI-ZASADY.md:251). Panel ma 21% wysokości: przy 375 px to ok. 79 px na etap, pasek i 2 linie
   porady, więc porada ma ok. 11–12 px.
6. **Logo to zwykły napis.** Gra ma przygotowane `logo.png` i `loading.png` (docs/ASSETS.md:661), ale ich nie używa.
7. **Ekran podróży: za krótko i za krótki bezpiecznik.** Porada na ok. 1 s (TravelService.luau:111-128), a bezpiecznik
   8 s (WorldController.luau:466-471) krótszy niż czekanie na ziemię 10 s: ekran może zniknąć, zanim świat stoi.
8. **Cisza na starcie.** Pierwsze 5–30 s bez dźwięku; muzyka menu (vs_music_menu) rusza dopiero przy wyborze postaci.
9. **Śmierć = ekran „podróży”** z nazwą tej samej mapy i poziomami (CharacterService.luau:249), co myli.

## Propozycje
- **P1 Jeden wspólny ekran „Brama”** dla wejścia, „Graj”, podróży, jaskini i bossa: to samo tło-obraz, logo, panel
  z paskiem i poradą; zmienia się tylko napis (nazwa gry albo nazwa mapy + poziomy + strefa). Efekt: gra wygląda
  na jedną całość. **M**, programista + projektant-ui.
- **P2 Tło w stylu C i prawdziwe logo.** Render „C_wjazd”/„C_lot” (wieczór, okna, szczyty) jako tło, cień granatowy
  zamiast brązowego, `logo.png` zamiast napisu (po sprawdzeniu, czy pasuje do C). Dla map: przednia ściana ich
  malowanego nieba albo kadr mapy. Efekt: „wow” w pierwszej sekundzie. **S–M**, grafik-2d + programista.
- **P3 Jedno przekazanie bez mrugania.** Ekran wejścia znika dopiero, gdy serwer zgasi ekran podróży (ziemia gotowa),
  a ekran podróży nie pokazuje się, gdy ekran wejścia już stoi. Bezpiecznik podróży ≥ 12 s. **S**, programista.
- **P4 Teksty dla pierwszej godziny.** Podtytuł: nowy gracz „Witaj w Vaelthorn”, powracający „Kraina czeka na Twój
  powrót”; po „Graj” etap „Wkraczasz do świata…”. Porady w 2 pulach: początkujące (do lvl 15: ruch, questy, mapa,
  plecak, zbieranie łupów) i późne; osobne wersje na telefon (bez klawiszy). Max 1 linia. **S**, pisarz.
- **P5 Telefon.** Stałe rozmiary tekstu (etap Body 20, porada Small 17), panel o stałej wysokości ok. 120 px,
  porada w 1 linii. **S**, programista.
- **P6 Krótka podróż = krótki ekran.** Ekran podróży min. 1,5 s tylko gdy jest porada; przy szybkich podróżach
  bez porady, sama nazwa mapy jak tablica przy drodze. **S**, projektant-ui.
- **P7 Dźwięk od pierwszej sekundy.** Cichy wiatr/dzwon albo motyw menu już na ekranie wejścia, potem płynne
  przejście w muzykę wyboru postaci. **S**, programista.
- **P8 Śmierć bez „podróży”.** Po śmierci krótki ciemny ekran „Odradzasz się…” albo samo przyciemnienie. **S**, programista.

## Co zostawić
- Logikę, która nigdy nie wisi i nie mruga: komunikat o wolnym serwerze, min. 1,5 s, powrót po „Graj”, token
  w ekranie podróży (starsze zgaszenie nie wyłącza nowego).
- Tło pokazuje się dopiero po wczytaniu (bez szarego kwadratu); język z konta podmienia teksty w locie.
- Iskry, połysk paska, ozdobnik ◆ i ćwieki panelu: ładne, spokojne; po zmianie koloru pasują do C.
- Na ekranie podróży: nazwa mapy, poziomy i kolor strefy (jak tablica w Margonem) to dobra informacja.
- Czysty ekran (HUD ukryty za HudGate), boss czeka na zniknięcie ekranu przed intro.

## Pytania do właściciela
1. Tło ekranu wejścia: render wjazdu do miasta w stylu C czy widok z lotu ptaka? Rekomendacja: wjazd (okna, brama,
   szczyty, od razu klimat).
2. Czy użyć istniejącego `logo.png`? Rekomendacja: tak, jeśli pasuje kolorystycznie do C; inaczej nowe logo (grafik-2d).
3. Ekran podróży: jedno wspólne tło czy osobny obraz dla każdej mapy? Rekomendacja: osobny (przednia ściana nieba mapy),
   wspólne jako zapas.

## Technicznie
- `src/first/Loading.client.luau` (ekran wejścia; tło :25, kolory :27-36, TextScaled :129-143, teksty :45-57,
  powrót po „Graj” :524-538).
- `src/client/Controllers/WorldController.luau` buildLoading :404-432, showLoading :437-473 (bezpiecznik 8 s), MapTransition :966-990.
- `src/client/Controllers/ScreenController.luau:457-476` (VaelUiReady po korpusie + 0,6 s).
- `src/client/UI/Screens/CharacterSelect/init.luau:70-105` (VaelUiReady przy liście i „Graj”).
- `src/server/Services/CharacterService.luau:223,249,305`, `TravelService.luau:99-129`, `src/server/Placement.luau:18,62-75`.
- Porady: `src/shared/Data/Localization/pl.luau:1777-1789`; muzyka: `Logic/MusicPick.luau:46`, `Data/Music.luau:61`.
- Tło: `Data/MapLooks.luau:187` (laki), są też `miastoNoc` i inne malowane nieba.
