# miasto.przedpola (R26, rzecz 3): cztery przedpola, wersja v3 (skład rudy: v4)

Budowa: `python3 build.py [--only forge,ore,archery,arena] [--render 1,2,3] [--samples 16] [--no-glb] [--day]`
(render: po jednym modelu na wywołanie), `karta.py` = karty v1. `scena.py` = otoczenie renderów, nigdy nie eksportowane
(domy, arena, strzelnica, postać, droga, latarnie uliczne to rekwizyty).

Front = Blender −Y (z niego wchodzi gracz), Z w górę, 1 jednostka = 1 stud, pivot (0, 0, 0) = środek placu na gruncie.
Podłoże: płyta 0,14–0,2 nad 0 z nieregularnym brzegiem opadającym do −0,6 (pojedyncze płyty chodnika do 0,3).
Siatki `prz_<plac>_<część>__<Materiał Roblox>`, bez tekstur, 0 PointLight.

| plik | nazwa w grze | trójkąty / 3500 | siatki / 8 | x | y | z |
|---|---|---|---|---|---|---|
| v3_forge.glb | city_yard_forge_01 | 3499 | 8 | −9.30..9.27 | −6.14..6.72 | −0.6..9.03 |
| v4_ore.glb | city_yard_ore_01 | 1831 | 8 | −5.25..5.17 | −4.25..4.30 | −0.6..5.11 |
| v3_archery.glb | city_yard_archery_01 | 2938 | 8 | −7.45..7.38 | −12.20..12.28 | −0.6..6.15 |
| v3_arena.glb | city_yard_arena_01 | 3274 | 8 | −7.12..7.23 | −4.68..5.29 | −0.6..13.6 |

**v4, tylko `city_yard_ore_01`** (obrys, pivot, nazwy siatek i materiałów i 1831 trójkątów jak v3; render `R26/v4_woz_ruda.jpg`):
- na hałdzie 3 bryły miedzi zamiast 8, ok. 30% mniejsze, wciśnięte w stok; pozostałe to zwykła i ciemna ruda; miedź w taczce też mniejsza.
- miedź `#9A6E48` (tak jest już w `KitColors`).
- obie skrzynie cofnięte o 0,5 studa (tylna, bo przednia weszłaby w nią) i odsunięte od prawego brzegu płyty.
- **kolizja (`SCENES.oreYard`)**: tylko skrzynie: `{ 3.95, -0.55, 0.85, 1.8, 1.7, 1.7, 7 }` → `{ 3.9, -0.05, 0.85, 1.8, 1.7, 1.7, 7 }`,
  `{ 4.05, -2.5, 0.75, 1.8, 1.6, 1.5, 17 }` → `{ 3.9, -2.0, 0.75, 1.8, 1.6, 1.5, 17 }`. Hałda, ściany, taczka, stojak, światło bez zmian.

**v3** (po krytyku v2; obrys, pivot, nazwy siatek i materiałów jak w v2; rendery `v3_*_1.png` w świetle dnia: `--day --render eye`):
- strzelnica: stojaki przy bokach placu, obrócone wzdłuż toru, po 3 łuki leżące poziomo jeden nad drugim pod belką (bez pionowych
  cięciw); środek wolny x −4.6..2.7; ława w prawym przednim rogu. Tarcze: kwadratowe maty ze zwiniętej słomy na trójnogach, środek na
  wysokości 3,35 (było 2,17), czarny pierścień i czerwony środek (Loża obok ma okrągłe, białe); za nimi ciemna ściana. Bez chorągiewek.
- ruda: 8 jasnych brył miedzi na hałdzie, zagroda cała z ciemnych belek.
- kasa areny: brama bez proporców, słupki niższe (5,4), lewy przesunięty z x 0,5 na 1,75 (okienko odsłonięte); w świetle bramy 3,4.
- kuźnia: jaśniejsze żelazo, krawędzie blatu kowadła i obręcze pnia i koryta z jasnego kamień-materiału.

**Zmienione kolory (KitColors w grze trzeba podmienić)**: prz_archery_ochra #AE8B4C, prz_archery_skora #8C3326 (czerwona skóra: kołczany
i środki tarcz), prz_ore_miedz #9A6E48 (v4), prz_*_zelazo #4C5561 (forge, ore).

**v2** (po krytyku R26; pliki v1 zostają do porównania):
- kuźnia: ostatnia sztaba leży płasko na stosie, ciemna stal; ruda osadzona w wózku; dach #4B3A35, rzędy gontu przesunięte o pół.
- ruda: taczka cała na płycie, koło z żelazną obręczą, 7 szprychami i piastą; hałda ciemniejsza, kilka jaśniejszych brył.
- strzelnica: ława ponad 1,5 studa od stojaków, każdy łuk i kołczan na własnym miejscu, kołczany #5A3A28, tarcze czerń i ochra.
- kasa areny: brama kolejki od frontu (4,1 studa w świetle) między dwoma wysokimi słupkami z chorągiewkami; złoty wieniec laurowy zamiast
  tarczy; słupki z ciemnego metalu; płyta 0,2 jak w pozostałych, kamień do wsiadania usunięty; płomień #FFB35C na ciemniejszym dole.

**Strzelnica jest 14 szeroka i 24 głęboka** (tory biegną od frontu w głąb, tarcze przy +Y). W polu 24 × 14 trzeba ją obrócić o 90°.
Tarcze (3 snopy z deskami za nimi) nie były w briefie; bez nich tory nie czytały się jako strzelnica.

## Kolory (materiał Roblox, kolor)
ziemia Ground #5F5242, ziemia_ciemna Ground #463C32, tor Ground #7A6A52, kamien Slate #7E7A72, belki Wood #3B2A1F,
deski WoodPlanks #6A5139, dach Slate #343B47, gont Slate #4B3A35, wegiel Slate #1F2026, zelazo Metal #4C5561, ruda Slate #573D31,
ruda_ciemna Slate #3A2E2A, miedz Slate #9A6E48, ochra Fabric #AE8B4C, czern Fabric #1E1E22, skora Fabric #8C3326, czerwien Fabric #6E342D,
zloto SmoothPlastic #C9A050, zar Neon #D8702C, okna Neon #FFB35C. Barwa siedzi w materiale GLB.
- forge: ziemia_ciemna, kamien, belki, deski, gont (dach i ruda na wózku), wegiel, zelazo, zar
- ore: ziemia, belki, deski, ruda, ruda_ciemna, miedz, zelazo, okna
- archery: ziemia_ciemna, tor, belki, deski, ochra, skora, czern, okna
- arena: dach (dach, podłoże i ciemny metal), kamien, belki, deski, okna, zloto, czerwien, zar

## Kolizje v3 (zmienione względem v1 oznaczone **[v2]**, względem v2 **[v3]**; układ Blendera: środek x, y; rozmiar x × y; wysokość od–do; obrót wokół Z, dodatni = w lewo patrząc z góry)
Siatki `CanCollide = false`; niewidoczne pudła. Płyty podłoża i dachów nie potrzebują kolizji.
- **forge**: zasiek (−4.95, 3.1) 7.2 × 4.8, 0–2.6; słupy (−8.3 / −1.6, 0.9 / 5.3) 0.5 × 0.5, 0–5.7; żużel (1.9, 3.7) 3.4 × 3.0, 0–1.4;
  sztaby (6.24, 3.62) 4.3 × 3.7, 0–2.2, −7°; wózek (4.2, −2.76) 4.0 × 2.8, 0–4.2, 8°; kozioł szyn (8.46, −2.15) 1.3 × 3.3, 0–1.9, 8°;
  kowadło (−3.0, −2.2) 2.2 × 2.0, 0–3.05, −10°; koryto (−6.6, −2.7) 4.3 × 2.1, 0–1.8, 17°.
- **ore**: hałda (−1.9, 1.05) 4.6 × 4.0, 0–1.6 i 2.4 × 2.2, 1.6–3.2; ściana tylna (−1.97, 3.3) 5.6 × 0.7, 0–3.5; ściana boczna
  (−4.3, 1.85) 0.6 × 2.8, 0–2.7; taczka **[v2]** (0.18, −2.62) 3.6 × 2.1, 0–2.2, 11°; stojak (3.0, 2.84) 4.2 × 1.7, 0–3.6, −17°;
  skrzynie **[v4]** (3.9, −0.05) 1.8 × 1.7, 0–1.7, 7° i **[v4]** (3.9, −2.0) 1.8 × 1.6, 0–1.5, 17°.
- **archery**: płotki (±6.45 i ±2.15, 1.7) 0.4 × 13.8, 0–1.5; belka strzału (0, −6.1) 13.8 × 0.6, 0–0.7; słupy latarń (±6.95, −6.1)
  0.6 × 0.6, 0–6; **[v3]** stojaki (−5.5, −8.4) 1.9 × 4.3, 0–4.2, −3° i (5.5, −8.4) to samo, 3°; **[v3]** ława (4.4, −11.2) 3.5 × 0.9, 0–1.5, 0°;
  **[v3]** tarcze ze ścianą (0, 9.95) 13.6 × 3.0, 0–5.4.
- **arena**: budka (−3.15, 2.2) 6.0 × 4.4, 0–6.9; lada (−3.15, −0.2) 4.1 × 1.0, 0–3.0; barierki (3.15, −0.75) 5.4 × 0.5, 0–2.9,
  **[v3]** przód (−2.2, −3.55) 8.5 × 0.5, 0–2.9, prawy bok (5.55, −2.15) 0.5 × 3.3, 0–2.9, słupki bramy **[v3]** (1.75, −3.55) i (5.55, −3.55)
  0.5 × 0.5, 0–5.4; lewy bok (−6.2, −2.4) 0.5 × 2.8, 0–2.9; kosz ognia (2.0, 1.95) 2.2 × 2.2, 0–3.8; maszty (4.4, 3.3)
  1.4 × 1.4, 0–11 i (6.0, 1.1) 1.4 × 1.4, 0–8.7. **[v2]** Kamień do wsiadania usunięty.
  Kolejka **[v3]**: wejście od frontu, x 2.05..5.3 przy y −3.55, potem w lewo między rzędami y −0.75 i −3.55 do lady w (−3.15, −2.0).

## Punkty świateł (x, y, z; dziś 0 PointLight, punkty tylko gdyby silnik je dodawał)
- forge: latarnia (−1.6, 0.32, 4.45), żar żużla (1.8, 2.7, 1.2), rozgrzana sztaba na kowadle (−2.3, −2.5, 3.2).
- ore: latarnia na stojaku (4.64, 2.27, 4.1).
- archery: latarnie (±6.95, −6.1, 4.97).
- arena: okienko (−3.15, 1.0, 4.1), kosz ognia (2.0, 1.95, 4.4), latarenka na ladzie (−1.38, −0.42, 3.35).

## Czego pilnować
- Ściany v1 sprawdzone 60 000 promieni na model: żadnych dziur ani odwróconych ścian, zostają pojedyncze trafienia w same krawędzie.
