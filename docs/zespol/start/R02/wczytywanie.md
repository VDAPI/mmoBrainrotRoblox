# start-R02 · wczytywanie (ekrany wczytywania „Brama”)

## Co zrobiono (audyt P1–P8)
- **P1/P2** Jeden wygląd „Brama” (`src/first/Gate/init.luau`, dane `src/first/Gate/Data.luau`) dla ekranu wejścia,
  ekranu po „Graj”, podróży, jaskini, bossa i odrodzenia: malowane tło pod granatowym cieniem (#0B1120) z winietą,
  złoty tytuł VAELTHORN w Merriweather Heavy z poświatą i gradientem, ozdobnik ◆, iskry, żelazny panel z ćwiekami,
  pasek z połyskiem i jedną linią porady. Haki: `Data.LOGO` (logo.png, 0 = napis) i `Data.BACKDROP` (render C_wjazd,
  0 = przednia ściana nieba `miastoNoc`). Podróż: przednia ściana nocnego/dziennego nieba mapy.
- **P3** Ekran wejścia znika dopiero, gdy postać stoi i serwer zgasił przejście mapy (atrybut `VaelInTransit`
  z WorldController, ScreenController czeka, max 30 s). Pod ekranem wejścia ekran podróży się nie pokazuje; ekran
  wejścia przejmuje nazwę mapy i jej tło. Bezpiecznik podróży 12 s (> Placement 10 s).
- **P4** Podtytuł: nowy „Witaj w Vaelthorn”, powracający „Kraina czeka na Twój powrót”; po „Graj” „Wkraczasz do
  świata…”. Dwie pule porad (początkujące do poz. 15, późne); na dotyku porady z klawiszami mają wersję `.touch` albo
  są pomijane. Test pilnuje 1 linii (≤ 64 znaki); 10 starych porad skrócono do tej długości.
- **P5** Stałe rozmiary (status 20, porada 17, bez TextScaled); duże ekrany skalują blok w górę, telefon nigdy w dół.
- **P6** Krótka podróż = sama nazwa mapy; porada dopiero po 1,2 s i wtedy trzyma się min. 1,5 s.
- **P7** Motyw menu (`vs_music_menu`) cicho od 1. sekundy; MusicController przejmuje go od tej samej pozycji.
- **P8** Śmierć: krótki ciemny „Odradzasz się…” bez panelu (nazwa mapy tylko przy odrodzeniu na innej mapie).

## Pliki
`src/first/Loading.client.luau`, `src/first/Gate/{init,Data}.luau`, `src/client/Controllers/WorldController.luau`
(ekran podróży, atrybuty dla ekranu wejścia), `ScreenController.luau` (fragment VaelUiReady),
`src/server/Services/CharacterService.luau` (powód `enter`/`respawn` w MapTransition), `Net/Definitions.luau`
(komentarz MapTransition), Localization pl/en (blok `-- start-R02 wczytywanie`), `tests/gate.spec.luau`,
`default.project.json`.

## Decyzje
- `default.project.json`: nowy folder `ReplicatedFirst.Gate` — konieczny, bo ekran wejścia działa, zanim
  ReplicatedStorage.Shared się zreplikuje, a kontrolery używają tego samego modułu. **Po scaleniu zrestartuj `rojo serve`.**
- Ekran wejścia nie ma Shared: dostaje fazę, „powracający” i poziom przez atrybuty gracza (`VaelGatePhase`,
  `VaelGateReturning`, `VaelGateLevel`) ustawiane przez WorldController. Kopie id (tło, muzyka) pilnuje test.
- `WorldController.IsLoading()` jest prawdą też w trakcie przejścia i pod ekranem wejścia, więc scena/intro bossa
  czeka, aż świat będzie widać.

## Co zostało
- Wgrać `logo.png` i render C_wjazd, wpisać id w `Gate/Data.luau` (LOGO, LOGO_ASPECT, BACKDROP).
- Bez przeglądu w Studio (zgodnie z zasadami fazy).
