# postac.rycerz_zmierzchu: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/rycerz_zmierzchu.py` (stroje, malowanie, budowa), `rycerz_zmierzchu_kit.py` (wagi, atlas,
rendery, test przebić, poza „run”, łańcuch kości peleryny), `rycerz_zmierzchu_geo.py`, `rycerz_zmierzchu_paint.py`
(zestaw z Kapłana Świtu v4; dodane: stal z filigranem i złotym obrzeżem, kolczuga z reliefem kółek, pikowanie, motywy
`scroll` i `rivets`, emblemat latarni). Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/rycerz_zmierzchu.py --templates <szablony> --out <dir>
--variant v4` (domyślnie v4; `v1a`, `v1b`, `v2`, `v3` też; `--no-render --fast` = tylko liczby i test przebić; `RZ_ONLY=sheet,close` = tylko
wybrane rendery).

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `rycerz_zmierzchu`, klasa Wojownik, nazwa PL „Rycerz Zmierzchu”, EN „Dusk Knight”
  (klucze Localization do nadania przy integracji).
- `docs/zespol/postac/KARTA.md`, wiersz rzeczy: `postac.rycerz_zmierzchu` | modelarz-postaci |
  `tools/postac/stroje/rycerz_zmierzchu*.py`, `art/zespol/postac/rycerz_zmierzchu/` | v4.
- GLB w repo jest bez głowy-szablonu (repo publiczne).

## Warstwy (v2, trójkąty)
L1_Kolczuga 1376 (rękawy, fartuch kolczy, nogawice), L2_Tabard 1896 (przód i tył), L3_Plyty 1738 (obojczyk 3 lamy,
naramiennik prawy: kopuła + 3 lamy), L3_Rece 1260 (nałokietniki, karwasze, rękawice), L4_Pas 842 (pas, klamra, ćwieki,
koniec pasa, latarnia), L5_Peleryna 1468 (półpeleryna, frędzla, zapinka), L5_Ozdoby 524 (łańcuch, medal, rozeta),
L6_Buty 1440 (nakolanniki, nagolenniki, trzewiki). Razem 10544 (limit briefu 11700, warstwa ≤ 4000).
Sztywne części (do zamiany na MeshPart przy integracji, jeśli layered clothing źle je deformuje): latarnia
(`lantern_*`, 100% LowerTorso), medal i rozeta (100% UpperTorso), nagolenniki (100% LowerLeg), karwasze (100% LowerArm),
rękawice (100% Hand), lamy naramiennika (100% UpperArm).

## Warstwy (v3, trójkąty)
L1_Kolczuga 1688 (+ korpus kolczy do pach, widać go w wcięciu tabardu), L2_Tabard 1980 (przód: tors + dwa płaty
poł, tył), L3_Plyty 2444 (+ mały naramiennik lewy pod peleryną: kopuła + 2 lamy), L3_Rece 1260, L4_Pas 842,
L5_Peleryna 1468, L5_Ozdoby 524, L6_Buty 1440. Razem 11646 (limit briefu 11700, największa warstwa 2444 ≤ 4000).
Tabard sam: pierś 1.583, talia (z 0.62) 1.178 (v2: 1.358), dół 1.158 studa; `szerokosci_studs.talia` 2.386 to cały
strój z rękami (oś ramion ciała B x 0.955), tej liczby strój nie zmieni.

## Półpeleryna: segmenty (Logic/ClothSway)
- Peleryna wisi na lewym barku; skóra do łańcucha kości `Cape1` → `Cape2` → `Cape3` (rodzic UpperTorso): zawiasy
  w (0.32, 0.56, 1.32), (0.32, 0.60, 0.62), (0.30, 0.64, 0.02) względem Root ciała B; nad z≈1.3 waga UpperTorso, pas za
  lewym ramieniem i część na barku z wagą LeftUpperArm (do 0.85).
- Każdy segment pochyla się do tyłu osobno (dolny dalej): chód 8° / 6° / 6°, bieg 22° / 14° / 12° (tak liczony jest
  test przebić: 0 w rest, walk, run). W grze ClothSway powinien sterować tymi trzema kośćmi jak segmentami panelu
  (`ClothSway.most` na segment); przy mniejszym wychyleniu w biegu pięta prawej nogi zbliża się do rąbka.

## Światło latarni (Roblox nie ma emisji w layered clothing)
- W szkle latarni (prawe biodro z tyłu, środek szkła ok. (-0.50, 0.64, -0.06) względem Root ciała B, przyspawane do
  LowerTorso) mała część `Neon` (kolor #FFB35C, walec r ≈ 0.08, h ≈ 0.18) + `PointLight` (Range 6, Brightness 1.0,
  Color 255,179,92, Shadows false). Opcjonalnie słaby drugi `PointLight` (Range 3) przy emblemacie na piersi nie jest
  potrzebny: emblemat jest malowany ciepłym szkłem.
- Render kontrolny bez emisji: `v2_roblox_mapy.png` (kolor, normal, MR).

## Latarnia v3 (zamiast pozycji z v2 poniżej)
Latarnia 1.3× większa (skala 1.625 wzgl. v1), na wolnym prawym biodrze dalej od osi: środek szkła ok. (-0.64, 0.60,
-0.14) względem Root ciała B, szkło r ≈ 0.15, h ≈ 0.27, kolor szkła #FFC77A. W grze: `Neon` walec r ≈ 0.12,
h ≈ 0.26, kolor #FFC77A, `PointLight` Range 7, Brightness 1.1, Color 255,199,122, Shadows false.

## Paleta (biblia stylu)
Granat wełny / aksamitu #1E2A44 (ciemny #141C30), podszewka peleryny #2F4652, stal #8C9298 (ciemna #5E656D), kolczuga
#98A0A8, złoto filigranu #C9A24E (jasne #E8C978, ciemne #7A5C2C), mosiądz kółek #B08A4A, skóra pasa #4A3326, jedyny
ciepły akcent: płomień latarni #FFB35C.
v3: aksamit peleryny #15182E (ciemny #0D0F20, o 2 tony ciemniejszy i chłodniej fioletowy niż tabard), szkło
latarni #FFC77A; stal MR szorstkość 0.56 (v2: 0.36).

## Tekstury (v2)
- Atlas koloru 1024 (`v2_atlas.png`), normal 1024 (`v2_normal.png`: relief kółek kolczugi, rowki lam, filigran, szwy),
  MR 512 (`v2_mr.png`: R sheen, G szorstkość, B metal; stal 0.36/0.95, kolczuga 0.52/0.85, złoto 0.30/0.95, wełna 0.9/0,
  aksamit 0.85/0). W Roblox `SurfaceAppearance.MetalnessMap` / `RoughnessMap` przyjmują 512 obok ColorMap 1024.
- Pakowanie gilotyną: ~76% atlasu zajęte, gęstość ~115 px/stud (peleryna ×1.15, kopuła naramiennika ×1.25).

## Klatka
Ciało B nadal bez klatki layered clothing; przy integracji klatka musi objąć kopułę naramiennika (do x ≈ -1.32, z ≈ 1.74),
pelerynę (do ≈ 0.5 studa za plecami na dole) i latarnię (≈ 0.8 za biodrem), albo latarnia i medal idą jako MeshPart.

## v4 (drugi krytyk: z kamery „granatowy prostokąt”)
- Warstwy: L1_Kolczuga 1648 (nogawice kolcze ucięte pod nagolennikiem: dół w -1.22 wewnątrz nagolennika), L2_Tabard
  1436 (przód + dwa płaty + tył tylko od pasa w dół), L3_Plyty 2980 (+ stalowy naplecznik zamiast granatowego tyłu
  tabardu), L3_Rece 1204 (mankiet rękawicy ~17% węższy i krótszy, chowa się pod karwasz), L4_Pas 842, L5_Peleryna 1468,
  L5_Ozdoby 524, L6_Buty 1440. Razem 11542 (limit 11700), największa warstwa 2980 (≤ 4000). Przebicia 0/0/0.
- Tabard: dół 1.158 → 1.511 studa (z = -1.02), brzeg zębaty (co druga kolumna rąbka podniesiona o 0.10, lamówka idzie
  po zębach). Pierś 1.583, talia 1.178 bez zmian.
- Naplecznik (L3_Plyty, sztywny na UpperTorso/LowerTorso jak tułów): stal #9AA0A6, złote obrzeże, malowane lamy fartucha,
  filigran, przetarcia. Klatka layered clothing musi go objąć jak tabard (r + 0.022).
- Peleryna: podszewka #4A6A7A wywinięta 0.26 studa wzdłuż obu otwartych brzegów + złoty sznur 0.064 (2× v3), złota
  lamówka dołu 0.16 + pasek 0.06 (2× v3); dół wewnętrznego brzegu -1.40 (połowa łydki), zewnętrznego -0.72, flare 0.32.
  Kąt wewnętrznego brzegu 112° → 100° (odsłania naplecznik po prawej stronie pleców).
- Kości peleryny v4: Cape1 (0.32, 0.56, 1.32) → Cape2 (0.32, 0.60, 0.62) → Cape3 (0.30, 0.64, 0.02) → Cape4
  (0.28, 0.72, -0.66), koniec Cape4 (0.26, 0.80, -1.42). Wagi: Cape4 od z ≈ -0.56 do -0.78 w dół. Test przebić liczony
  z wychyleniem chód 8/6/6/7°, bieg 22/14/12/14°; ClothSway w grze steruje czterema segmentami.
- Emblemat na plecach peleryny: średnica 1.26 studa (v3 1.29: przy węższej peleryny i szerszej podszewce większy się
  nie mieści między brzegami), ale pole w pierścieniu to teraz malowana poświata (rdzeń #FFE9C4 → #FFB35C → #9A4E1E
  przy pierścieniu) z ciemną sylwetką latarni i miękką ciepłą aureolą na aksamicie: ciepła plama ~4× większa niż w v3.
  Emblemat malowany jest prosto „na ciele”: wiersze atlasu peleryny są poziome (v środkowej kolumny, `grid_v` z
  `vrow`), a każdy wiersz przesunięty wzdłuż pionowej linii na plecach (`emblem_line`), bo wiersze peleryny wydłużają się
  ku barkowi.
- Latarnia przy pasie: 1.5× szersza niż v3 (szkło r ≈ 0.22, h ≈ 0.35), dach bez zmiany wysokości (nie sięga uda w
  biegu), środek szkła ok. (-0.70, 0.70, -0.20) względem Root ciała B. W grze: `Neon` walec r ≈ 0.18, h ≈ 0.32, kolor
  #FFC77A, `PointLight` Range 8, Brightness 1.2, Color 255,199,122, Shadows false.
- Zużycie: na płytach ciemniejszy pas AO tuż wewnątrz obrzeży, rysy, wyszczerbienia złotego obrzeża; kolczuga w dużych
  plamach jaśniejsza/ciemniejsza z lekką rdzą przy dole; dół tabardu i peleryny ciemniejszy, nierówny.
- MR zostaje 512: mapa MR ma tylko płaskie pola na materiał (stal / kolczuga / złoto / wełna / aksamit / szkło) bez
  detalu w obrębie pola, więc 1024 nic nie dodaje; detal rys i przetarć jest w kolorze i normalu (1024). Roblox przyjmuje
  MetalnessMap / RoughnessMap 512 obok ColorMap 1024.
