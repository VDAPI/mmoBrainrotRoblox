# Wpisy do plików wspólnych: swiat.martwa-oaza v02 (2026-12-26)

Przebudowa siedziby hien (`dead_oasis`): `build_v02.py` → `v02.glb`, 30 264 trójkąty (v01: 27 746), 14 obiektów, po konwersji 64 siatki, największa 2 663 trójkąty.
W świecie (skala 1,42) 187 × 189 × 91 studów (v01: wysokość 30). Obrazy w skali świata: `v02_1_wejscie.png`, `v02_2_plac.png`, `v02_3_elita.png`,
`v02_4_z_gory.png` (robi je `widoki_v02.py`).

**Poprawki po krytyce (2026-12-26, wieczór):** miejsce Elity urządzone (`arena`), skrzynie obok i na markizie zamiast przez nią, szkielet zwierzęcia od nowa
(kręgosłup w jednej bryle, ogon na piasku, rogi z dala od karku), wozy przechylone na bok bez koła, który leży na ziemi, jedna dłoń kolosa zamiast sierocych palców.
Kolos to duch wody: płetwy uszne i grzebień, rybie oczy, skrzela, łuski, ogon z płetwą na cokole, fale u rąbka szaty. **Niebieska tafla za murem postoju to
prawdziwy ostatni staw oazy** (`lakes[1]` w `Data/Areas/ashen`, (−560, 612), r 24: gorące źródło z pomostem, sekretem i parą), zostaje; obrazy robi się teraz ze zrzutu z `margin=70`,
żeby było go widać w całości.

**Druga runda krytyki:** żebro nie wychodzi już przez kciuk dłoni (`spikes` w skrypcie sprawdza każde stojące żebro), z ramienia kolosa zniknęły ciemne pręty wiszące
przed pasem, a pęknięcie zaczyna się pod pasem. Rogate czaszki mają oczodoły na wierzchu kości z łukiem brwiowym, wielka także kość policzkową i linię żuchwy.
Przy czerwonej markizie trzy skrzynie mniej: jedna duża, jedna mała i jedna rozbita, z wiekiem opartym o bok.

**Historia:** kolos Matki Wód wylewał wodę z dzbana do oazy. Dzban jest suchy: z wargi wiszą nacieki wapienne, pod nim stoi ułamany słup skamieniałego
wodospadu, wapienne misy schodzą do ostatniej kałuży. Na brzegu czekają w rzędzie puste dzbany. Oazę zajęły hieny.

- `posag`, `cokol`: kolos na dwustopniowym cokole przy (−25, 35), przodem do środka niecki, szczyt 54,6 w sztuce. Prawa ręka odłamana w łokciu,
  pęknięcia na szacie, fryz fal z turkusowych płytek. Postać wymyślona, bez znaków religijnych.
- `wapien`: sześć mis i słup nacieków między cokołem a niecką.
- `nory`: wielka nora pod ułamanym rogiem cokołu (−35, 21), trzy małe: (−57, 3), (−46, −45,5), (31,5, 44,5). Miejsce Elity: głowa powalonej
  bliźniaczki przy (−2,5, 57) (dolna część twarzy odpadła i to jest wejście do nory przewodnika) i jej dłoń przy (15, 61,7) z siedziskiem ze skórą.
- `arena`: podłoga Elity: piasek wydeptany na ciemno, dwie bruzdy od wleczenia do nory, tropy hien; poza kołem r 14,4: żebra olbrzyma wbite w piasek,
  dwa bloki z czaszkami hien od strony placu, trzecia przy wejściu do nory, kawał szaty bliźniaczki i jej zatopiony dzban, ogryzione kości.
- `kosci`: szkielet wielkiego zwierzęcia na zachodnim polu, zwierzę juczne przy wozach, ogryzione kości przed norami. Bez krwi.
- `brama`: dwie stele przy (−9,5, −57) i (20,5, −57,5), druga złamana; resztki brukowanej drogi do niecki. `brzeg`: kamienny krawężnik niecki.
- `niecka`, `studnia`, wozy i markizy: z v01 (te same miejsca); mury postoju wygładzone w jedną bryłę, tym samym śladem.
- **Usunięte z v01:** blade wydmy, gniazda skorpionów z płytą bazaltu, brama-kapliczka, bazaltowe odłamki na placu, połowa palm.

## Dla gry
- **Wydmy to teren**, nie siatka: `DUNES` w `build_v02.py` = `pads` z `over = true` w `Data/WorldModels`. Zmiana w jednym miejscu wymaga zmiany w drugim.
- **Kolizje:** lista `SOLIDS` w `build_v02.py` (czyta ją `oasis_collision` w `tools/kit/world_models.py`), mury postoju jak dotąd `mudwall_boxes`. Misy w niecce i druga misa przy brzegu są bez kolizji (test: nic stałego nad wycięciem terenu).
- Miejsce Elity: `{ 13, 42, r 14,4 }` (było `{ 10, 52, 13,5 }`). Plac, brama, studnia, postój, skrzynia i postacie bez zmian.
- Ozdoby zestawu `wild` (3) usunięte z `Dressing.luau`: miejsce ma własne.
- Neon: `oko` #FFB02E (ślepia w norach), `zar`. Światła: pniak (−40, 3, 3,4), ognisko (40, −24, 1,5).
- Kolory materiałów są w danych modelu (`colors`), `KitColors` bez zmian.

| koła wolne (świat) | v01 | v02 |
| --- | --- | --- |
| największe w modelu | 28,0 | 35,4 |
| plac (zmierzony) | 25,2 | 25,3 |
| Elita (zmierzone) | 20,8 | 21,1 |
| wejście / plac do Elity | 40 / 12 | 35 / 34 |

---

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
