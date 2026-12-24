# miasto.koszary v6 (R25, posąg): wpisy do integracji (dla dyrektor-tech)

- Model `v06.glb`: 31 siatek (te same nazwy co v5), 27 683 trójkąty (v5: 28 347; limit 28 528). Pudło bez zmian:
  min (-46, -60, -11), max (46, 80, 55.9). Drzwi, schody, poziomy, `gfun`, stałe układu i NPC bez zmian.
- Zmienione kolory siatek: `braz__Metal` #A0A6AB (było #949BA2), `patyna__CorrodedMetal` #4F5963 (było #5F6A6C; drugi,
  ciemniejszy odcień zbroi i tablica). Nowych i usuniętych części brak.
- `tools/kit/town_models.py`, `barracks()`: `v04.glb`/`v05.glb` -> `v06.glb`, opis `miasto.koszary v6`; reszta zmian z v5
  (niżej) dalej do zrobienia, poza posągiem.
- Kolizja posągu (zamiast klocka z v5; posąg zajmuje min (-9.1, -1.0, 3), max (10.6, 11.2, 25.8)):
  `box((-5, 7), (-1, 10), (3, 23))` i niska goleń `box((-9.2, -5), (4, 10), (3, 6.2))`. Ostrze (z > 19, do x = 10.6) bez kolizji.
- Lewy kosz ognia przy szczycie górnych schodów: z (-8.2, -26.3) na (-11.2, -25.45), 3 study na zewnątrz, na własnym
  słupku w murku. Światło: (-8.2, -26.3, 6.1) -> **(-11.2, -25.45, 6.1)**. Kolizja słupka: `box((-12.4, -10), (-26, -24.4), (0, 1.5))`.
  Prawy kosz (8.2, -26.3, 6.1) i pozostałe światła bez zmian.
- Zmiany: posąg obrócony z -14 na +24 st. klęczącą stroną do schodów, kolano odsunięte w bok, goleń ułożona na zewnątrz,
  płaszcz zebrany na drugą stronę; kanciaste nagolenniki z krawędzią, płaskie szerokie buty, rękawice z mankietem i palcami,
  zbroja z płyt w 2 odcieniach; hełm bez nosala (szczelina i po 2 krótkie otwory na policzkach); miecz bez jelca (kołnierz
  nie szerszy od klingi), więc krzyża nie ma z żadnej strony; wierzch cokołu z 8 płyt (`kamien_jasny` / `plyty`).

Poniżej wpisy v5: dalej ważne poza tym, co wyżej (posąg, kolory stali, lewy kosz).

# miasto.koszary v5 (R25): wpisy do integracji (dla dyrektor-tech)

- Model `v05.glb`: 31 siatek (v4: 31), 28 347 trójkątów (v4: 24 807; +14,3%, limit +15% = 28 528). Pudło w osiach
  Blendera: min (-46, -60, -11), max (46, 80, 55.9); v4 miało max z = 29.25. Obrys przy ziemi, poziomy, drzwi, schody,
  światła, `gfun`, stałe układu i NPC bez zmian. Nazwa siatki = nazwa obiektu.
- Nowa część: `sztandar_czerwony__Fabric` #8E2428. Znikła: `sztandar_brud__Fabric`. Zmienione kolory:
  `braz__Metal` #949BA2 (jasna stal posągu, było #4A4D52), `patyna__CorrodedMetal` #5F6A6C (okucia posągu i tablica,
  było #55625D). `zloto` obejmuje też finiale donżonu, głowicę miecza i pasy sztandarów; płaszcz posągu jest w `kamien`.
- `tools/kit/town_models.py`, funkcja `barracks()`:
  - `v04.glb` -> `v05.glb`, opis `miasto.koszary v5`; `FLIP_TILES` nie jest już potrzebne dla `city_barracks_01`
    (płyty mają normalne w górę w samym GLB).
  - donżon: `box((-9, 9), (17, 27), (0, 25))` -> z do 36, dodać `box((-10.8, 10.8), (15.2, 28.8), (36, 38.4))` (ganek)
    i `box((-5.6, 5.6), (18.4, 25.6), (38, 48))` (górne piętro); wieżyczki narożne (oś ±9.9, 16.1 / 27.9, promień 2.45,
    z od 30.8 do 50) są nad głowami, kolizja zbędna.
  - posąg: `box((-3.5, 3.5), (3, 10.5), (3, 18))` -> `box((-5, 5), (1, 13), (3, 21))`.
- Zmiany: (a) donżon 56 studów: trzon do 36, ganek obronny na wspornikach z blankami, 4 wieżyczki, cofnięte piętro pod
  stromym dachem, czerwone sztandary z szewronem, 10 nowych ciepłych okien w `okna` (front trzonu 1, boki 2, tył 1,
  górne piętro 4, wieżyczki 2). (b) Posąg K 17 -> 13.6 (-20%), hełm do z ok. 23, czubek miecza z = 25.7, obrót -14 st.;
  miecz ukosem na prawym barku, jelec krótki, zagięty w V. (c) Podest z = -4.5: pełne płyty z bokami, fuga 0.1, próg
  z płyt u szczytu obu biegów (był pas gołego podłoża). (d) Płyty i inne otwarte kawałki mają normalne ustawiane przy
  budowie; `build.py --check` puszcza promienie z góry i z boków: 0 płyt w dół, 0 dziur w posadzkach.
- Poprawione błędy v4: boczne okładziny donżonu stały poza murem (wystawały w powietrze); arkusz ściany zamurowywał
  bramę od strony placu szkoleniowego; cokół ściany przecinał bramę i drzwi.
- Bez krzyży: okna mają same pionowe pręty, herb to szewrony, tarcze jedno okucie, manekiny ręce w V albo opuszczone
  (te same miejsca), worek kwintany wprost na ramieniu bez łańcucha.

Poniżej wpisy v4: dalej ważne poza tym, co wyżej.

# miasto.koszary v4: wpisy do integracji (dla dyrektor-tech)

- Model: `v04.glb`, 31 siatek, razem 24 775 trójkątów (limit od Producenta dla v4: 25 000; v3 miało 19 861). Każda siatka = jedna MeshPart z jednym
  materiałem Roblox, nazwa `<część>__<Materiał>`: `fuga/kamien/kamien_ciemny/kamien_jasny/kamien_sadza/plyty/
  plyty_jasne/dach/dach_b/dach_listwy__Slate`, `drewno__Wood`, `deski/okiennice__WoodPlanks`,
  `metal/zloto/szklo__SmoothPlastic`, `sztandar/sztandar_brud/sztandar_kraj/sloma/plotno__Fabric`, `braz__Metal`
  (posąg, #4A4D52), `patyna__CorrodedMetal`, `okna/zar/ogien__Neon`, `piasek__Sand`, `mech__Grass` (trawa terenu
  i kępki), `ziemia__Ground`, `skala__Rock`, `skala_ciemna__Basalt`. Kolor MeshPart = kolor bazowy materiału GLB.
- Skala 1 jednostka = 1 stud. Osie: w Blenderze Z w górę, schody i ulica na -Y; w GLB (Y w górę) schody patrzą na +Z.
  Model ma własny skrawek zbocza (siatka terenu x[-46, 46] y[-60, 80], od ok. -9.5 przy ulicy do ok. -2.5 za
  budynkiem, za placem szkoleniowym zbocze wznosi się dalej do ok. +8.5 przy y = 66 i ok. +9.5 przy y = 80); teren mapy dopasować do jego krawędzi (wzór `gfun` w `build.py`).
- Poziomy: dziedziniec z = 0, przedziedziniec (dolny taras) z = -4.5, ulica u stóp schodów z = -9.5 (y < -54),
  plac szkoleniowy (v4) z = +3.
- Kolizja (klocki gry): górny taras x[-31.5, 31.5] y[-26, 25] do z = 0; dolny taras x[-24, 24] y[-44, -26] do
  z = -4.5; schody górne x[-7.5, 7.5] y[-35.9, -26] (9 stopni po 0.5), dolne x[-7.5, 7.5] y[-53.9, -44] (9 stopni
  po 0.56); skrzydło tylne x[-30, 30] y[17, 25] wys. 16 (+dach do 22.6) z przejściem bramnym x[-20.3, -15.7]
  (sklepienie do z = 8.2, sześć stopni po 0.5 w y[19.6, 25] z 0 do +3); skrzydła boczne x[-30, -22] / [22, 30]
  y[-16, 17]; pawilon x[-9, 9] y[17, 27] wys. 25 (blanki do ok. 29); cokół posągu x[-9, 9] y[-4, 16.6] wys. 3
  (posąg do z = 28.1, obrócony o 25 st.); niskie murki (ok. 1.2) na krawędziach obu tarasów.
- Światła v3 (6 PointLight; v4 dodaje 2, patrz niżej), pozycje w osiach Blendera: kosze ognia przed cokołem (±11.8, -0.5, 5.6)
  i na głowicach górnych schodów (±8.2, -26.3, 6.1) pomarańcz 255,158,82; lada kupca (18, -7, 6.5); światło na
  posąg (2, -6, 9) ciepłe 255,186,110. Żar na słupkach dolnych schodów to tylko Neon.
- NPC `vendor_warrior`: za ladą pod arkadą, ok. (20.2, -7, 0), twarzą do -X (na dziedziniec).

## v4: plac szkoleniowy za koszarami
- Taras x[-31.5, 31.5] y[25, 64] na z = +3 (piasek, pas płyt y[25, 29.5]). Wejście tylko przez bramę w skrzydle
  tylnym (oś x = -18, światło 4.6 x 8.2 od dziedzińca, 5.2 od placu). Kolizja: klocek tarasu do z = 3, klocek
  schodów w bramie, mury boczne: y[25, 46] tylko do z = 3 + palisada (pale do ok. z = 7.7, x = ±30.9),
  y[46, 55] mur do z = 5.5, y[55, 65.2] i mur tylny y[64, 65.2] do z = 8 (grubość 1.2, na zewnątrz x ±32.7).
- Rekwizyty (pozycje w osiach Blendera, z = 3): kwintana (2, 41), obrót 28 st., ramię 9.6 długości na z = 12.3
  (do ewentualnej animacji obrotu wokół pionowej osi słupa: osobna MeshPart nie jest wydzielona, cała jest w
  `drewno/sloma/metal/...`); 4 słomiane manekiny y ≈ 51.5–52.3, x -27..-13.8; 6 pali x[15.5, 25.5] y[31.5, 35];
  tor przeszkód x[15, 26] y[43, 62] (2 płotki, równoważnia na z = 5, ścianka 5 x 4.8); 2 tarcze do rzutów
  (-23 / -15.5, 61.4); wiata z beczkami x[-31, -25] y[30, 41]; wieża instruktora (2, 60.4): pomost na z = 9,
  dach do ok. z = 16.7, chorągiewka do z = 19.5; 2 maszty chorągwi (±28, 62) do z = 18.
- Światła (razem 8 ≤ 8): dotychczasowe 6 + kosz ognia przy wieży (-4.2, 58, 8.6) pomarańcz 255,158,82 + latarnia
  przy bramie od strony placu (-22, 26.4, 6.6) ciepła 255,186,110 (Brightness ok. 1.5, Range 16).
- NPC (propozycja): instruktor na pomoście wieży, ok. (2, 59.5, 9.2), twarzą do -Y (na plac).
