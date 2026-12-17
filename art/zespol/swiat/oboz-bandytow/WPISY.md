# Wpisy do plików wspólnych: swiat.oboz-bandytow v02

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. v02 zastępuje v01
(notatka właściciela do v01: „super ale troche powieksz”).

## Kit / import
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), 27 082 trójkątów (limit ~30 000), 17 osobnych obiektów `oboz_<element>`,
  każdy z własnymi slotami materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `palisada` 4968 (z wyłomem na wschodzie), `brama` 726, `czatownia` 1088, `woz` 1120 (przewrócony wóz),
  `ladunek` 2096 (rozsypany towar + kozioł z kłód), `woz2` 2732 (drugi obrabowany wóz na kamieniu traktu, bez koła,
  pusta skrzynia, ściąte drzewo w poprzek drogi), `namiot_herszta` 1560 (większy pawilon, podest z tronem, 2 sztandary
  z pochodniami), `namioty` 2256 (6 namiotów w dwóch grupach), `ognisko` 680, `ognisko2` 362 (małe ognisko zachodniej
  grupy), `tablica` 620, `klatka` 1478 (z kupcem), `lupy` 1154, `stragan` 956, `stojak` 312, `drobiazgi` 2264 (beczki,
  skrzynie, 9 pochodni, kocioł, kukła treningowa), `zagroda` 2626 (płot, stajnia-wiata z pasiastego płótna, siano,
  koryto, siodła, 2 konie i muł z jukami).
- Proponowana nazwa: `world_bandit_camp_01` (Data/WorldModels; nadpisuje v01), miejsce: Szepczące Łąki, Kupiecki
  Trakt (lvl 14–20).
- Układ: początek sceny = środek obozu (ognisko w x 0, y 4). Trakt wzdłuż osi X Blendera (w grze X) na y = −36
  (w grze z = +36), szer. 18 (bruk y −44.5…−27.5). Palisada: front y −18, boki x ≈ ±56, tył otwarty na y 40.
  Obrys całości x −57…64, y −49…41 (gra: z −41…49) = **121 × 90 studów** z traktem (v01: 59 × 61), wys. 25.6
  (czatownia). Wnętrze za palisadą ok. 110 × 58 studów, środek (x −20…35, y −15…15) celowo pusty pod spawn potworów.
- Wejścia: brama x 1.6…12.4 na y −18 (9.6 st.), wyłom we wschodniej palisadzie x ≈ 56, y 1…9.5 (8.5 st., powalone
  pale leżą na zewnątrz), tył (y > 38) otwarty na zbocze wąwozu (teren-kompozytor: skarpa od y ≈ 42).
- Nowe kolory (do `KitColors`) ponad v01: `woz2_farba` #7A3B2E, `woz2_kolo` #C9963A, `siano` #C9AE5A, `siano2` #A88E46,
  `woda` #3E5F73, `kon` #6B4630, `kon2` #B8AC98, `mul` #5E554C, `grzywa` #2E2420, `grzywa2` #E8E0CC, `pysk` #3A302A,
  `kopyto` #2A2420 (reszta jak v01: płótna `p_czerw/p_krem/p_nieb/p_ziel/p_musz`, `woz_farba`, kupiec, `zloto`).
- Neon: `ogien` (latarnie), `plomien`, `plomien2` (ogniska, pochodnie, świece, kocioł).
- Światła (PointLight ciepłe #FFA857; Blender (x, y, z) → gra (x, z, −y)): ognisko (0, 4, 3.2) zasięg ~30, ognisko2
  (−33, 0, 2.4) zasięg ~20; pochodnie bramy (0, −19.4, 7) i (14, −19.4, 7); pochodnie przy sztandarach herszta
  (±7.9, 12.5, 6.5); pochodnie obozu (−8, 17), (9, 2), (−20, −11.5), (22, 8), (−36, 12), (34, 4), (−30, 34.5),
  (28, −10), (46, 8) na wys. ~6.5; latarnie: pod daszkiem herszta (1.4, 15.8, 4.7), w bramie (7, −18.7, 4.3), przy
  klatce (−18.8, −10.4, 5.3), czatownia (−43.3, −28.8, 16.6), zagroda: brama (−32, 24, 4.75) i stajnia (−37.6, 30.9, 4.2);
  zasięg 14–18. Pełna lista: `LIGHTS` w `build.py`.

## Kolizje / rozgrywka
- Klatka (środek x −16, y −6, obrót 0.3 rad) 5.6×5.0×6.4; drzwi = prawa połowa frontu z kłódką → ProximityPrompt
  „Uwolnij kupca” (PLAN §10). Kupiec jest częścią siatki klatki (funkcja `merchant()` do wydzielenia, jeśli ma znikać).
- Herszt: tron na podeście pod daszkiem pawilonu (x 1.4, y 18.7), łupy obok (x 17, y 20).
- Zasadzka: bandyci za przewróconym wozem (x −20, y −29) i za drugim wozem (x 30, y −35); ścięte drzewo (x 50) i kozioł
  z kłód (x 0) zamykają trakt z obu stron.
- Zagroda x −53…−32, y 18…37, wejście od wschodu (y 24…30). Konie i muł są częścią siatki `oboz_zagroda`
  (statyczne); jeśli mają być „do odbicia” w zadaniu, wydzielić funkcją `horse()`.
- Proste pudełka kolizji: palisada (pas 1.2 wzdłuż pali), namioty, pawilon, wozy, klatka, stragan, płot zagrody,
  ścięte drzewo; reszta bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R08: Obóz Bandytów v02 (Blender, 27 082 trójkątów, 17 obiektów, obrys 121 × 90 st.), po notatce
  „super ale troche powieksz”; montaż `zespol/swiat/R08/oboz-bandytow/v02_montaz.png`.
