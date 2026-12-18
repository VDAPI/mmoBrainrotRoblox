# Wpisy do plików wspólnych: swiat.martwa-oaza v01

Nie edytowałem plików wspólnych; poniżej to, co trzeba dopisać przy wstawianiu do gry. Pierwsza wersja, od razu
duża (lekcja z obozów: v1 22–32 „bardzo małe”, powiększone v2 = 100).

## Kit / import
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), **27 746 trójkątów** (limit ~30 000), 9 obiektów `oaza_<element>` + sześcian
  1 stud `world_dead_oasis_01__ref` w początku sceny (znacznik do ustawienia, nie renderować). Każdy obiekt ma własne
  sloty materiałów (kolor bazowy + chropowatość, bez tekstur), początek obiektu = środek dołu:
  `niecka` 2342 (wyschnięty staw: brzeg, skarpa z liniami dawnej wody, spękane płyty błota, kałuża, trzciny, szkielet
  ryby, łódź-koryto), `palmy` 8916 (18 palm stojących: uschnięte z szarymi liśćmi i daktylami, spalone na węgiel,
  2 złamane; 3 powalone z korzeniami, 4 pniaki, 6 suchych krzaków), `studnia` 975, `karawana` 6386 (mury z cegły
  mułowej, markiza stojąca i zawalona, 3 wozy, skrzynie, dzbany całe i rozbite, worki, beczki, wygasłe ognisko,
  palik do wiązania, drogowskaz), `ruiny` 2945 (brama-kapliczka oazy), `kosci` 2924, `gniazda` 1548, `wydmy` 1192,
  `skaly` 518.
- Proponowana nazwa: `world_dead_oasis_01` (Data/WorldModels), miejsce: Spalone Pustkowia (45–70), expowisko
  potworów pustyni/popiołu (PLAN §9, wiersz Pustkowi: „martwa oaza”).
- Układ (Blender (x, y, z) → gra (x, z, −y)): początek = środek niecki na poziomie terenu. Obrys x −67…65,
  y −59…62 (gra: z −62…59) = **132 × 122 studów**, wys. 21.3 (stojący filar bramy), dno niecki −2.4.
  Strefy: niecka środek (0, 6), studnia (31, 3), postój karawan x 24…62, y −48…−6 (SE), brama-ruina (−37, 35) (NW),
  szkielet bestii (−24, −32), gniazda: NE (30…48, 30…45), SW (−55…−40, −48…−36), S (6, −34) i (14, −45), W (−52, 30).
- **Otwarte pola pod spawn** (celowo puste): południe x −15…20, y −58…−20 (poza 2 gniazdami), zachód x −62…−32,
  y −15…22, północny wschód x 0…30, y 30…52.
- **Teren**: niecka jest zamodelowana poniżej 0 (dno −2.4). Teren-kompozytor musi zostawić otwór w elipsie
  (x/26)² + ((y−6)/19)² < 1 (gra: (x/26)² + ((−z−6)/19)² < 1) albo obniżyć tam teren poniżej −2.5. Reszta stoi na
  płaskim poziomie 0; ruina bramy jest celowo zapadnięta (podest −1.2).
- Nowe kolory (do `KitColors`): popiół `popiol` #A8A097, `popiol2` #8E877F, `popiol3` #B5AEA4; błoto `bloto` #857664,
  `bloto2` #978670, `bloto3` #A89A84, `bloto_m` #4E4236, `szczelina` #2A231E, `woda` #3B4637 (mętna, chrop. 0.08);
  palmy `pien` #5A4A3C, `pien2` #4A3D32, `wegiel` #221D1B, `wegiel2` #332C28, `lisc_s` #8C7C60, `lisc_s2` #6E6250,
  `daktyl` #4A2E22; kamień `piaskowiec` #B9A98D, `piaskowiec2` #A08F74, `rzezba` #5E5042, `kafel` #4F8C88,
  `kafel2` #2F5E64, `cegla` #A68C6C, `cegla2` #8C755A; płótna `p_rdza` #A8664A, `p_krem` #D6C6A2, `p_nieb` #5C7686;
  `dzban` #A8603E, `dzban2` #C47C52; `kosc` #E2D9C4, `kosc2` #C8BCA2; `kopiec` #7A7064, `pancerz` #2C2830.
- Neon: `zar` #FF5A14 (tlące się pniaki i żar w ognisku). Światła (PointLight #FF6A26, słabe, zasięg ~10):
  pniaki (−14, −14.5, 3.4) i (−27.5, 20, 4.0), ognisko karawany (40, −24, 1.5).

## Kolizje / rozgrywka
- Proste pudełka kolizji: palmy (pień, walec r ≈ 0.9), studnia (walec r 3.3, wys. 2.6), mury z cegły, wozy, skrzynie,
  markizy (słupy), filary i nadproże bramy, misa fontanny, głowa strażnika, szkielet bestii (pudło 20 × 7 × 3),
  duże skały. Bez kolizji: płyty błota, trzciny, kości drobne, odłamki, liście, wydmy (teren).
- Kałuża: `woda` w niecce (−5, 3), półosie 7.5 × 4.6, na z −2.2 — ewentualnie trucizna/spowolnienie albo miejsce
  zadania „ostatnia woda oazy”.
- Nory gniazd (12 szt., czarne otwory) = punkty wyjścia skorpionów/żuków; pozycje w `nests()` w `build.py`.
- Rzeźby na bramie i drogowskazie to wymyślone glify wody (fale, krąg z kroplą, jodełka liści) — bez prawdziwych
  symboli religijnych; brak krwi.

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R09: Martwa Oaza v01 (Blender, 27 746 trójkątów, 9 obiektów, obrys 132 × 122 st.), montaż
  `zespol/swiat/R09/martwa-oaza/v01_montaz.png`.
