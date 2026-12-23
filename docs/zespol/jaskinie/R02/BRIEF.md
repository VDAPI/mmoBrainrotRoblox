# Jaskinie R02: Mroczny Bór

Obowiązuje cały `docs/zespol/jaskinie/R01/BRIEF.md` (praca, układ osi, `place.json`, `light.json`, oddanie; tylko R01 → R02 w
ścieżkach kart). Tu: temat trzech jaskiń i lekcje z krytyki R01.

## Lekcje z R01 (krytyk odrzucał za to)
- **Jeden ciepły punkt na salę**, który prowadzi wzrok; reszta w półmroku. Bez girland, chorągiewek, pasków i wielu jaskrawych
  kolorów: jaskinia nie jest festynem. Latarnie `#FFB35C`, nigdy białe.
- Symbole: zero krzyży (też przypadkowych: belki okien, szczeble, świeczniki, miecz wbity w ziemię, szwy na workach), zero run
  historycznych (ᛉ, ᛟ, ᛋ i podobne), zero pentagramów i symboli religii. Znaki tylko wymyślone i proste (księżyc, pazur, korona, oko).
- Zero ciał, nóg wystających z kokonów, wisielców, pętli, krwi, czerwonych kałuż. Szkielet lub czysta kość: tak.
- Wszystko zakotwiczone: pajęczyny, liny, korzenie i skały kończą się w skale, nic nie wisi w powietrzu i nic nie lewituje nad
  falującą podłogą. Obejrzyj z boku.
- Bez ujemnych skal (odbić) w `place.json`.
- Budżet: ≤ 8 siatek na model, ≤ 500 siatek i ≤ 145 tys. trójkątów na ustawioną jaskinię, ≤ 5 świateł na salę, ≤ 25 w jaskini.
  Drobiazgi do ukrycia na słabym sprzęcie mają w `place.json` `"lod": "fine"`.
- Skały można malować: `"paint": { "skala": ["#hex", "Slate"], ... }` w `place.json`; gotowe palety w
  `art/zespol/jaskinie/skaly/palety.json` (gałąź `zespol/jaskinie/skaly-v1`, kopia na `/mnt/project-files/zespol/jaskinie/skaly/`).
- Główna sala musi się różnić sylwetką od pozostałych sal i od jaskiń z R01 (karty: `/mnt/project-files/zespol/jaskinie/R01/`).

## Wilcza Nora (`duskwood_den`, poziomy 21–31) → `art/zespol/jaskinie/nora/`, prefiks `cave_den_`
Ziemna nora pod korzeniami olbrzymiego martwego dębu, w której mieszkają wilkołaki i niedźwiedzie. Wielkie korzenie grubości
wozu przebijają strop i schodzą po ścianach jak żebra; legowiska z futer i gałęzi, ślady pazurów w skale, czyste kości, resztki
wozu zawleczonego do nory. Widok „wow”: Sala Księżyca, snop księżyca przez dziurę w stropie na wielki kamień księżycowy, na
skale nad nim kamienny (z korzenia) wilk. Gawra: ogromne gniazdo z pni, plastry miodu świecące bursztynem (ciepły punkt bez ognia).
Mokra Nora: źródło, paprocie, blade grzyby. Kolor: chłodny granat i brąz ziemi, ciepło tylko z miodu i jednego porzuconego obozu łowców.

## Kurhan Kultystów (`duskwood_barrow`, 31–38) → `art/zespol/jaskinie/kurhan/`, prefiks `cave_barrow_`
Wnętrze starego kopca z kamieni układanych na sucho, sklepienia schodkowe; kult zajął go niedawno i dobudował swoje: fioletowe
płomienie w misach, płachty, stoły z księgami, klatki na kruki. Dwie warstwy: stary spokojny kamień (olbrzymie głazy, nisze z urnami,
posągi królów kurhanu bez twarzy) i nowy kult (fiolet, świece, liny z amuletami z kości). Widok „wow”: Sala Ołtarza, olbrzymia
kamienna głowa zapomnianego króla albo korzeń-serce opleciony świecącymi żyłami, nad czarnym lustrem wody. „Ołtarz” to kamienny
stół z misą, bez znaków religijnych i bez ofiar. Zalana Krypta: posągi po pas w czarnej wodzie, łódki ze świecami.

## Krypta Zapomnianych (`duskwood_cave`, 38–45, przed salą Morvane) → `art/zespol/jaskinie/krypta/`, prefiks `cave_crypt_`
Krypta zapomnianego rodu królewskiego: proste mury, sklepienia beczkowe, posadzka, oś procesji od wejścia do pieczęci. Budowla,
nie grota: rozwiązuj ją **architekturą** (filary z głowicami, żebra sklepienia, wysokie nisze, galeria na piętrze ściany, posągi 25–30 st.,
rząd sarkofagów ze śpiącymi królami), a skał z zestawu używaj tylko jako zawalisk. Widok „wow”: Sala Kolumn, aleja filarów z
olbrzymimi posągami rycerzy opartych na tarczach (nie na mieczach: miecz wbity wygląda jak krzyż) i zimne światło z góry. Studnia Dusz:
wir turkusowych dusz (Neon + przezroczyste wstęgi) w kamiennej studni. Ossuarium: ściany z czystych czaszek w równych wzorach.
Kolor: zimny turkus i grafit, ciepło tylko od świec przy pojedynczych grobach. Kaganki i świece tak, krzyże i nagrobki w kształcie krzyża nie.
Sali bossa i bramy bossa nie ruszaj (inny wątek); w przedsionku zostaw bramę wolną i widoczną.
Ta mapa ma dziś 2117 klocków: `WPISY.md` musi wymienić, które buildy zastępujesz, żeby suma nie rosła.
