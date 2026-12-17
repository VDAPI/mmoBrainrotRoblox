# Wpisy do plików wspólnych: swiat.oboz-bandytow v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 16 228 trójkątów (limit 18 000), 14 osobnych obiektów `oboz_<element>`,
  każdy z własnymi slotami materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `palisada` 2616, `brama` 726, `czatownia` 1088 (martwe drzewo + platforma), `woz` 1120 (przewrócony wóz),
  `ladunek` 2096 (rozsypany towar + kozioł z zaostrzonych kłód na trakcie), `namiot_herszta` 1100, `namioty` 1192,
  `tablica` 620 (listy gończe, wymyślone twarze), `ognisko` 680 (rożen, ławy z kłód), `klatka` 1478 (z kupcem),
  `lupy` 1154, `stragan` 956, `stojak` 312 (broń), `drobiazgi` 1090 (beczki, skrzynie, pochodnie, kocioł).
- Proponowana nazwa: `world_bandit_camp_01` (Data/WorldModels), miejsce: Szepczące Łąki, Kupiecki Trakt (lvl 14–20).
- Układ: początek sceny = środek obozu (ognisko w x 0, y 1). Trakt biegnie wzdłuż osi X Blendera (w grze X) na
  y = −30 (w grze z = +30), szer. 18; wóz i ładunek leżą na jego północnym poboczu, tkanina i kozioł wchodzą na bruk.
  Obrys całości x −31…28, y −35…26 (gra: z −26…35), wys. 25.6 (czatownia). Brama w palisadzie x 1.6…12.4, y −13.
- Tył obozu (y > 20) nie ma palisady: zamyka go zbocze wąwozu z terenu (teren-kompozytor: skarpa/skały od y ≈ 22,
  boki palisady kończą się na y 19).
- Nowe kolory (do `KitColors`): płótna straganów `p_czerw` #A2442F, `p_krem` #E6D3AE, `p_nieb` #3F587A,
  `p_ziel` #3F6B5A, `p_musz` #C9963A, łaty `lata` #8A7350; wóz `woz_farba` #4A6E8A, `woz_kolo` #B5652F;
  kupiec `kupiec_plaszcz` #2F5A4E, `kupiec_kaftan` #C9A050, `kupiec_czapka` #6B1F24; złoto `zloto` #D4A548.
- Neon: `ogien` (latarnie), `plomien`, `plomien2` (ognisko, pochodnie, świece, kocioł).
- Światła (PointLight ciepłe #FFA857; współrzędne Blendera (x, y, z) → gra (x, z, −y)): ognisko (0, 1, 3.2) zasięg
  ~30 duża jasność; pochodnie bramy (0, −14.4, 7) i (14, −14.4, 7), pochodnie w obozie (−6, 12), (9, 0), (−13, −9),
  (15, 4) na wys. ~6.5; latarnia pod daszkiem namiotu herszta (2.4, 4.1, 3.7), latarnia w bramie (7, −13.7, 4.3),
  latarnia przy klatce (−11.8, −7.6, 5.3), latarnia na czatowni (−21.3, −21.8, 16.6); zasięg 14–18. Lista: `LIGHTS`.

## Kolizje / rozgrywka
- Przejście przez bramę 9.6 studów (słupy x 1.6 i 12.4), skrzydła otwarte do środka.
- Klatka (środek x −9, y −3.2, obrót 0.3 rad) 5.6×5.0×6.4; drzwi = prawa połowa frontu z kłódką → miejsce na
  ProximityPrompt „Uwolnij kupca” (zadanie z jeńcem, PLAN §10). Kupiec to część siatki klatki; jeśli NPC ma znikać po
  uwolnieniu, wydzielić go jako osobny obiekt (funkcja `merchant()` w `build.py`).
- Herszt: miejsce przy łupach/siedzisku pod daszkiem namiotu (x 2.7, y 7.9). Bandyci z zasadzki: za wozem i za
  kozłem na trakcie.
- Proste pudełka kolizji: palisada (pas 1.2 wzdłuż linii pali), namioty, wóz, klatka, stragan; reszta bez kolizji.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R06: Obóz Bandytów v01 (Blender, 16 228 trójkątów, 14 obiektów), czeka na krytyka i kartę;
  montaż `zespol/swiat/R06/oboz-bandytow/v01_montaz.png`.
