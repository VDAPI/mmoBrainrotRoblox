# miasto.stacja-wozow (R15): wpisy dla integracji (dyrektor-tech)

Prefab `city_wagonstation_01`, NPC `stablemaster` (Zoran Koniuszy, przewóz do posterunków). Dwie wersje do wyboru,
jedno źródło: `python3 build.py 1|2 [render N]`, karta: `python3 karta.py 1|2`.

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

## Pliki
`build.py`, `karta.py`, `v1.glb`, `v2.glb`, `v1_1..3.png`, `v2_1..3.png`, `v1_karta.jpg`, `v2_karta.jpg`.
