# postac.szlachcic: wpisy do plików wspólnych i uwagi do integracji

Wersja do integracji: v3. Źródło: `tools/postac/stroje/szlachcic.py --variant v3` (importuje zestaw
`uczen_akademii*`, bez kopii). Ciało: `tools/postac/cialo_b.py` v3. Rendery v1a, v1b, v2 i v3:
`/mnt/project-files/zespol/postac/R06/szlachcic/`.

## Strój
Wspólny dla wszystkich klas, bez znaków klasy. Podpis: rozcinane bufy w 2 piętrach (aksamitne panele na jedwabnym
balonie), szerokość barków 3,37 studa. Do tego koronkowy kołnierz w dwóch skrzydłach z obniżeniem na karku, V z galonu
i poły z jedwabnymi klinami. Na piersi łańcuch z medalionem, na plecach mały wisior.

## Wybór wariantu
- v1a (jedna bufa, bufiaste portki, jasne nogawice): czytelny, ale wygląda błazeńsko, odpadł.
- v1b (bufy w 2 piętrach, poły, wysokie buty; czerń i szkarłat): lepsza bryła, za ciemny z kamery.
- v2 = bryła v1b w szmaragdzie z szampańskim jedwabiem. Poprawki: podszewka nie przechodzi przez poły w ruchu, koronka
  bez dużych czarnych plam, spodnie zakryte, poły węższe przy dłoniach, bufy okrąglejsze i z czapeczką na barku,
  przebicia 65/47/44 -> 2/5/9.

- v3 = bryła v2. Kołnierz: UV po kolumnach siatki, rozety malowane po odległości na tkaninie (okrągłe na całym łuku), bez
  wyciętych dziurek. Pierścienie: pełne złote obrączki 0,036 studa ponad dłonią, kamień zielony albo perła. Dublet: galony
  od pasa pod stójkę i do szwu barkowego, owale w siatce 14 x 0,40. Medalion +30%, ogniwa +25%, galon dubletu
  #C0924A -> #7C5A2B, aksamit -15% nasycenia. Rękawiczki z objętością. Burgund -> śliwka.

## Import (Roblox)
- 7 warstw, wszystkie layered clothing: L1_Spodnia, L2_Dublet, L3_Bufy, L4_Kolnierz, L5_Pas, L6_Ozdoby, L7_Buty.
  **Nic sztywnego**: łańcuch, medalion, klamra, sakiewka i rękawiczki leżą na warstwach, więc są w warstwach.
- Jeden atlas 1024 + normal 1024 + MR 512 (G roughness, B metalness; R nieużywany).
- Bufy sięgają 0,5 studa poza ramię, a kołnierz 0,5 studa poza szyję: klatka zewnętrzna L3 i L4 powinna być ciasna albo z
  `cage_skip` w `roblox_b.py`, żeby nie rozdęła warstw leżących wyżej.
- Kołnierz (UpperTorso) zaczyna się 0,07 od głowy-szablonu; długie fryzury mogą go przeciąć na karku.
- Pierścienie: wagi `LeftHand` / `RightHand`.
- Szwy fałd są już striangulowane w GLB; nie łączyć trójkątów w czworokąty (podszewka wyjdzie przez wierzch).

## Barwienia (`v3_maska.png`, 1024)
R = aksamit, G = jedwab, czarne = bez zmian (złoto, koronka, skóra). Kolor = nowy kolor x (jasność teksela / jasność bazy),
patrz `recolour()`. Baza: aksamit #285A48, jedwab #DDBE82.

| Barwienie | Aksamit | Jedwab |
|---|---|---|
| szmaragd (domyślne) | #285A48 | #DDBE82 |
| czerń | #312B2C | #B23A2C |
| granat | #243A62 | #E2D6BC |
| śliwka | #56386C | #E0C27A |

## Rejestry
- Strój w garderobie: id `szlachcic`, każda klasa, PL „Szlachcic”, EN „Nobleman” (klucze Localization przy integracji).
- Neon / PointLight: brak.
- GLB bez głowy-szablonu (repo publiczne).

## Uwaga o wariantach
Obecny skrypt nie odtwarza już v2 co do piksela (stan v2: commit 945f86abd). v1a i v1b renderowano z wcześniejszego stanu skryptu; obecny `--variant v1a|v1b` da te same bryły z poprawkami v2.
