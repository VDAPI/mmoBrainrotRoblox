# miasto.stacja-wozow (R15): wpisy dla integracji (dyrektor-tech)

Prefab `city_wagonstation_01`, NPC `stablemaster` (Zoran Koniuszy, przewóz do posterunków). Dwie wersje do wyboru,
jedno źródło: `python3 build.py 1|2|3 [render N]`, karta: `python3 karta.py 1|2|3`.

## Wspólne
- Siatki `woz_<część>__<MateriałRoblox>` = jedna MeshPart na materiał (kolor w materiale, bez tekstur), paleta STYL.md C
  (plandeka stonowana #BDB39C / łata #9C927E, słoma jak w stajni). 0 PointLight: latarnie świecą tylko Neon
  (`woz_swiatlo__Neon`).
- Osie: Blender (x, y, z) → GLB (x, z, −y). Front (plac, NPC) = Blender −Y = GLB +Z. 1 jednostka = 1 stud.
  Pivot = środek prostokąta obrysu na poziomie progu (z = 0; klepisko / bruk sięga −0.3..−0.4 w dół, do wtopienia
  w teren). Pozycje niżej w układzie Blendera, już po wyśrodkowaniu.
- Bez krzyży: drogowskaz ma 5 desek na 5 różnych wysokościach (co 0.9), sąsiednie różnią się kierunkiem ≥ 100°,
  żadne dwie nie są naprzeciw siebie; latarnia stoi NA czapie słupa (4 krótkie zastrzały dookoła, bez ramienia).
  Tablica rozkładu: tylko poziome malowane linie i krótkie znaczniki wierszy (bez pionowego podziału). Skrzynie:
  narożniki + jedna pozioma opaska. Szczyt v2: słupki i zastrzały przy narożnikach (/ \), bez słupka środkowego.
  Nic nie wisi na ramieniu (latarnie przy wiacie stoją na półce z zastrzałem albo na czapach filarów).

## v1 „Wiata Wozowa”
- **5 822 trójkątów** (limit 6 000), 35 siatek. Obrys x −16.2..16.3, y −11.1..11.0, z −0.4..14.0 (≈ 32.5 × 22 × 14).
- Wiata: 4 pary słupów na kamiennych stopach (rozstaw 19.5 × 9.2), oczepy z zastrzałami, 4 wiązary z
  jętką/słupem królewskim, dach dwuspadowy z gontu (44°, okap 1.9, kalenica z ≈ 14), zadeskowana tylna ściana i niska
  ściana szczytowa w zatoce załadunkowej. Dach ok. 23.3 × 13.
- Wóz 1 wyciągnięty przed wiatę po lewej (dyszel na ziemi), wóz 2 w środkowej zatoce (dyszel na ziemi, koleiny na plac).
  Prawa zatoka: skrzynie, beczki, worki, zapasowe koło, chomąto i lina na ścianie.
- Plac: drogowskaz z latarnią (11.7, −7.3), tablica rozkładu (9.4, −3.5), koryto z wiadrem (−13.9, 3.1), stóg siana
  (13.1, 6.0), stos bel (12.3, 0.9).
- **NPC v1**: `stablemaster` stopy (4.7, −4.9, 0) na płytach 4 × 4 przed zatoką załadunkową, twarzą do −Y
  (GLB: (4.7, 0, 4.9), twarzą do +Z).

## v2 „Brama Wozowa”
- **5 656 trójkątów** (limit 6 000), 37 siatek. Obrys x −16.7..16.6, y −14.4..14.4, z −0.3..16.3 (≈ 33 × 29 × 16).
- Brama-wiata przelotowa: 4 kamienne filary (1.7, wys. 3.2) ze słupami do oczepu z = 10.2, przejazd brukowany
  szer. 8 między osiami słupów (światło między filarami ≈ 6.3), długość 12 (y −6..6 przed przesunięciem; po
  wyśrodkowaniu y −5.1..6.9), wysoki dach z dachówki 52°, kalenica z ≈ 16, szczyty z murem pruskim i złotą podkową.
  Wóz wyjeżdża przez bramę (dyszel na drodze).
- Przybudówki (dachy pulpitowe z dachówki): prawa = rampa załadunkowa (pomost z = 1.6, pochylnia do przodu, skrzynie,
  beczki, worki), lewa = bele siana, chomąto, beczka.
- Plac: drogowskaz z latarnią (14.1, −8.5), tablica rozkładu na czole lewego filara, latarnie na czapach przednich
  filarów, koryto (−12.3, −2.1), stóg (−13.5, 5.1).
- **NPC v2**: `stablemaster` stopy (8.0, −8.9, 0) na płytach 4 × 4 przed rampą, twarzą do −Y
  (GLB: (8.0, 0, 8.9)). Przejazd bramy zostaje wolny dla gracza.

## v3 „Brama Wozowa” po krytyce (na bazie v2, ocena 4.0)
- **5 928 trójkątów** (limit 6 000), 41 siatek. Obrys jak v2: x −16.7..16.6, y −14.4..14.4, z −0.3..16.3
  (≈ 33 × 29 × 16); GLB min (−16.67, −0.3, −14.41), max (16.63, 16.32, 14.43). Pivot = środek obrysu na progu (z = 0).
- Wóz wysunięty o 2.8 do przodu (środek y −6.4 przed wyśrodkowaniem): przednie koła i dyszel wychodzą przed
  kamienne filary, bruk przejazdu wydłużony do przodu. Plandeka złamany krem #D8CCAC (łaty #B5A888), brudny pas u dołu
  (`woz_plandeka_brud__Fabric`, #7E715B).
- Jedna latarnia Neon pod belką bramy (siodło z belki na spodzie belki + dwie żelazne taśmy po bokach, nic na ramieniu);
  na czapie lewego filara latarni już nie ma (zasłaniała ją tablica), prawa została.
- Dachówka: rzędy w trzech czerwieniach (`woz_dach__ClayRoofTiles` #7A3F2E, `woz_dach_jasna__ClayRoofTiles` #8C4A33,
  ciemniejszy rząd co 3–4 `woz_dach_listwy__ClayRoofTiles` #582D21), brudny rząd okapowy
  `woz_dach_okap_brudny__ClayRoofTiles` #45291F; między rzędami ciemne szczeliny płyty. Tak samo dachy przybudówek.
- Zacieki na czołach filarów o 0.5 niżej.
- Stóg 20% niższy (5.4 → 4.3), ciemniejsza brązowa słoma (`woz_sloma_stog__Fabric` #8A7043, spód #6A5434), 3 bele
  u podstawy (dwie na ziemi, jedna na nich). Płyty miejsca NPC w dwóch ciemniejszych odcieniach kamienia (#77756F, #5E5C59).
  Tablica rozkładu 30% większa (3.4 × 2.5, dolna krawędź z = 2.2).
- **NPC v3**: bez zmian względem v2: `stablemaster` stopy (8.0, −8.9, 0), twarzą do −Y (GLB: (8.0, 0, 8.9), twarzą do +Z).
- Ujęcia kontrolne: `build.py 3 render 8` (latarnia w bramie z bliska), `9` (stóg, bele, koryto), `10` (płyty NPC).

## Pliki
`build.py`, `karta.py`, `v1.glb`, `v2.glb`, `v3.glb`, `v1_1..3.png`, `v2_1..3.png`, `v3_1..3.png`, `v1_karta.jpg`,
`v2_karta.jpg`, `v3_karta.jpg`.
