# postac.zelazny_lord: wpisy do plików wspólnych i uwagi do integracji

Źródła: `tools/postac/stroje/zelazny_lord.py` (stroje, malowanie, budowa), `zelazny_lord_kit.py` (wagi, atlas, rendery,
test przebić, poza „run”, łańcuch kości peleryny), `zelazny_lord_geo.py`, `zelazny_lord_paint.py` (zestaw przejęty
z Rycerza Zmierzchu v5; dodane: czernione żelazo z oksydacją i wytartymi krawędziami, nity o nierównym rozstawie,
grzbiet i żłobienia napierśnika, trawiona korona, poszarpany brzeg wełny, łaty, róg, znak korony i miecza).
Ciało: `tools/postac/cialo_b.py` v3.

Uruchomienie: `/tmp/bpyenv/bin/python -I tools/postac/stroje/zelazny_lord.py --templates <szablony> --out <dir>
--variant v3` (domyślnie v3; `v1a`, `v1b`, `v2` też; `--no-render --fast` = tylko liczby i test przebić;
`ZL_ONLY=sheet,close,player,front,roblox` = tylko wybrane rendery; `ZL_TRIS=1` = szacunek trójkątów na element).

## Do rejestrów (dyrektor-tech)
- Wpis stroju w garderobie: id `zelazny_lord`, klasa Wojownik (najdroższy strój Wojownika), nazwa PL „Żelazny Lord”,
  EN „Iron Lord” (klucze Localization do nadania przy integracji).
- Hełm: osobny wpis ozdoby głowy w garderobie, np. `zelazny_lord_helm`, PL „Rogaty hełm Żelaznego Lorda”, EN „Iron
  Lord's Horned Helm”; zakładany razem ze strojem, ale gracz może go zdjąć (strój bez L7_Helm jest kompletny).
- `docs/zespol/postac/KARTA.md`, wiersz rzeczy: `postac.zelazny_lord` | modelarz-postaci |
  `tools/postac/stroje/zelazny_lord*.py`, `art/zespol/postac/zelazny_lord/` | v3.
- GLB w repo jest bez głowy-szablonu (repo publiczne).

## Warstwy v3 (trójkąty, każda osobny obiekt w GLB = osobne akcesorium warstwowe)
L1_Kolczuga 796 (rękawy, korpus kolczy w szczelinach pod pachami, fartuch kolczy, nogawice), L2_Szata 660 (szarfa
z przodu, poły pod nabiodrkami, tył spódnicy), L3_Napiersnik 2181 (napierśnik, naplecznik, 2 faldy, obojczyk 3 lamy,
5 kolców na obojczykach), L3_Naramienniki 2043 (2 naramienniki: 3 płyty + 2 lamy, 7 kolców z mosiężnymi
kołnierzami), L3_Rece 782 (nałokietniki z kolcem, karwasze, rękawice), L4_Pas 1024 (pas, klamra z koroną, 8 ćwieków,
4 nabiodrki, łańcuch na biodrze), L5_Ozdoby 376 (2 łańcuchy przez pierś, 2 mosiężne guzy), L5_Peleryna 1172,
L6_Buty 916 (nakolanniki, nagolenniki, trzewiki), L7_Helm 1137.
Razem 11087 (strój bez hełmu 9950, hełm 1137; limit briefu 11700, warstwa ≤ 4000, ozdoba głowy ≤ 1500).
Przebicia (ciało B, parzystość 3 promieni, głębiej niż 0.012): rest 0, walk 0, run 0; hełm w głowie 0.

## Hełm (L7_Helm) = akcesorium głowy, nie layered clothing
- Sztywny, 100% Head (w GLB skórowany do kości Head). W grze: MeshPart/Accessory z HatAttachment (albo spawany do
  Head), jedna tekstura ze wspólnego atlasu stroju.
- Zasięg: x ±1.27 (rogi), y -0.84..0.70, z 2.30..3.90 względem Root ciała B (głowa 1.94..3.14). Otwarta twarz:
  czoło pod opaską od z ≈ 2.79, osłony policzków po bokach.
- **Ryzyko: fryzury.** Kopuła hełmu zamyka górę głowy (włosy pod spodem przebiją kopułę albo będą widoczne pod
  osłoną karku). Zalecenie: przy założonym hełmie chować fryzurę (jak czepiec Wyroczni / zawój Wydmowego Biegacza)
  albo pozwolić tylko krótkim fryzurom. Rogi (z 2.9..3.9 przy skroniach) kolidują z wysokimi fryzurami i z innymi
  ozdobami głowy: hełm ma wykluczać inne ozdoby głowy.

## Peleryna: segmenty (Logic/ClothSway)
- Pełna peleryna na plecach od łopatek (pod naramiennikami) do połowy łydki (środek -1.62, boki -1.18), poszarpany
  brzeg (każda kolumna inaczej, 3 głębokie rozdarcia).
- Skóra do łańcucha kości `Cape1` → `Cape2` → `Cape3` → `Cape4` (rodzic UpperTorso), na osi pleców: zawiasy
  (0, 0.58, 1.40), (0, 0.64, 0.70), (0, 0.68, 0.02), (0, 0.74, -0.68), koniec Cape4 (0, 0.82, -1.50) względem Root
  ciała B. Nad z ≈ 1.3 waga UpperTorso; pasy przy ramionach (z 0.3–1.6) częściowo na Left/RightUpperArm (do 0.85).
- Test przebić liczony z wychyleniem segmentów: chód 8/6/6/7°, bieg 22/14/12/14° (0 przebić). W grze ClothSway
  powinien sterować czterema kośćmi jak segmentami panelu.

## Światło
Brak. Strój nie ma świecących elementów (ciepły akcent to stary mosiądz: klamra, guzy, kołnierze kolców, korona
w znaku na pelerynie, obręcze rogów). Żadnego Neon ani PointLight.

## Paleta
Czernione żelazo #4A4F57 (cień #2C3036, wytarte krawędzie #9097A0, plamy brązowej oksydacji #5A4232 i niebieskawej
#46536A), kolczuga #6A7078, bordo #5E1B26 (ciemne #3A0F17), podszewka #2C0D13, skóra pasa #2E241F, róg #2A2420 → czubek
#8F8577, stary mosiądz #A07C3E (jasny #C9A866, ciemny #5E4522). 3 kolory (bordo, ciemny brąz skóry/rogu, mosiądz)
+ metal (żelazo, kolczuga).

## Tekstury
- Atlas koloru 1024 (`v3_atlas.png`), normal 1024 (`v3_normal.png`), MR 512 (`v3_mr.png`: G szorstkość, B metal;
  żelazo 0.46/0.92, kolczuga 0.55/0.85, mosiądz 0.40/0.90, wełna 0.9/0, peleryna 0.88/0, róg 0.55/0). W Roblox
  `SurfaceAppearance.MetalnessMap` / `RoughnessMap` przyjmują 512 obok ColorMap 1024 (mapa MR ma płaskie pola na
  materiał, detal jest w kolorze i normalu).
- Pakowanie gilotyną: ~76% atlasu, gęstość ~95 px/stud (peleryna ×1.1). Kolce dzielą jeden prostokąt.

## Klatka
Ciało B nadal bez klatki layered clothing; przy integracji klatka musi objąć: naramienniki z kolcami (x do ±1.53,
z do 2.61: kolce najlepiej jako część sztywna MeshPart na UpperTorso/UpperArm, jeśli layered clothing źle je
deformuje), kolce na obojczykach (do z ≈ 2.0, x ±0.95), pelerynę (do ≈ 1.0 studa za plecami na dole, x ±1.3)
i nabiodrki (≈ 0.12 przed spódnicą). Hełm poza klatką (akcesorium).
Sztywne części (do zamiany na MeshPart przy integracji, jeśli trzeba): kolce (`*_spike*`), guzy i łańcuchy na piersi
(100% UpperTorso), klamra (100% LowerTorso), karwasze (100% LowerArm), rękawice (100% Hand), nagolenniki
(100% LowerLeg).

## Wersje
- v1a „Tyran”: pełna peleryna, symetryczne naramienniki z kolcami, bordowe poły z przodu, rogi do góry.
- v1b „Zdobywca”: lewy naramiennik 1.3× z 4 kolcami, prawy mały, peleryna do kolan, wąska szarfa z przodu, rogi byka.
- v2 (wybór: v1a, bo pełna długa peleryna i ostrzejsza sylwetka z tyłu; z v1b szarfa z przodu, bo v1a z przodu był
  prawie samym czarnym żelazem): kolce wyższe i odchylone do tyłu (lekka asymetria 1.2× / 1.1×), 5 większych kolców
  na obojczykach z mosiężnymi kołnierzami, mosiężny łańcuch na piersi przed płytą, głębsze rozdarcia peleryny,
  nierówne fałdy (dwie fale), bez kolców na kolanach (z przodu czubek wyglądał jak oko).
- v3 (domyślna): korona w znaku peleryny ze starego mosiądzu (ciepły akcent widoczny zza pleców), grubszy kontur
  znaku, jaśniejsze starte czubki kolców, łańcuchy niżej na piersi, spokojniejszy napierśnik (3 proste żłobienia,
  większa trawiona korona), nity o większym rozrzucie rozstawu i rozmiaru, szersze otwarcie hełmu.
