# postac.tropiciel: wpisy do plików wspólnych

Strój „Tropiciel” (klasa Łowca, strój startowy), ciało B v3. Źródło: `tools/postac/stroje/tropiciel.py`
(+ `tropiciel_kit.py`, kopia zestawu ze Strażnika Lasu), wersja `v2` (z v1a; v1b z łukiem odrzucony: łuk krzyżuje
kołczan od tyłu i miesza podpis). Build: `--variant v2`. Renderery R05: `/mnt/project-files/zespol/postac/R05/tropiciel/`.

## Rejestr strojów (Data, wardrobe)
- id `tropiciel`, klasa `Lowca`, strój startowy Łowcy. 9 warstw (WrapLayer, skin na kości R15): Koszula (kołnierz,
  mankiety), Spodnie, Kaftan (lniana tunika z rozciętym dołem), Kubrak (skóra, sznurowanie, łapki pod pasem), Buty
  (cholewy z wywinięciem, owijacze łydek z rzemieniami), Pas (pas, klamra, sakwa, nóż, pas kołczana z amuletem),
  Karwasze (karwasz lewy, mankiet prawy, rzemyki na rękawach), Peleryna (pelerynka z kapturem, zapinka), Kolczan
  (kołczan, 11 strzał, 2 pióra, zwój liny przy biodrze).
- Localization: `outfit.tropiciel.name` PL „Tropiciel”, EN „Tracker”; opis PL „Praktyczny strój myśliwego z
  pogranicza: skórzany kubrak, pelerynka z kapturem i duży kołczan na skos pleców.”, EN „A frontier hunter's practical
  gear: a leather jerkin, a hooded capelet and a big quiver slung across the back.”

## Sztywne elementy (akcesoria w znaczeniu briefu)
- Kołczan ze strzałami i piórami, zwój liny, nóż w pochwie, sakwa, klamry i zapinka są sztywne (waga 1.0 na jednej
  kości: kołczan UpperTorso, lina/pas/sakwa/nóż LowerTorso, karwasze LowerArm, rzemyki UpperArm). Pas kołczana i
  pas idą jak tułów (torso_w). Bez emisji i sheen.
- Lotki: najwyżej z 2,51 (nad lewym barkiem, obok głowy), najdalej x 1,21; kołczan 1,59 studa, stopa przy prawym
  biodrze (-0,38; 0,91; 0,36), wylot (0,56; 0,93; 1,64).

## Pelerynka
- Pelerynka krótka (rąbek z tyłu z 0,87, z boku 0,99, 10 nieregularnych języków), bez kości `Cape`: pasy nad
  ramionami ważone na UpperArm, reszta na UpperTorso (nie powiewa, zgina się z barkami). Kaptur opuszczony
  (góra z 1,97, czubek z 1,39), sztywny na UpperTorso.

## Materiały (SurfaceAppearance)
- Jeden atlas 1024: `ColorMap` (v2_atlas.png), `NormalMap` (v2_atlas_normal.png), `MetalnessMap` (v2_metal.png,
  metal tylko mosiądz i żelazo, ok. 1,3% atlasu) i `RoughnessMap` (v2_rough.png); MR zapisane w 1024, można
  zmniejszyć do 512 przy imporcie (brief dopuszcza MR 512). Wypełnienie atlasu 95,1%, gęstość 128,9 px/stud.
- GLB `v2_tropiciel.glb`: tylko meshe stroju + szkielet ciała B, bez ciała i bez głowy z szablonu.

## Narzędzie (dla `docs/JAK-DODAC.md`, hasło „strój warstwowy”)
- `settle(P, body)` w `tropiciel.py`: po zbudowaniu stroju dosuwa każdą warstwę zewnętrzną (Pas, Karwasze, Peleryna,
  Kolczan) na 0,010 studa nad to, co leży pod nią w spoczynku (pchnięcie promieniowo na zewnątrz, maks. 0,03 na
  rundę, podszewki pomijane, małe części jako całość, paski i taśmy po wierzchołkach z sąsiedztwem 0,05). Kołczan
  i jego ładunek się nie ruszają (dopasowuje je `quiver_frame`). Z 3255 do 20 przecięć.
- `sling_path` (paski przez bark): podnoszenie nad całą szerokość paska także na barku, `bridge` (pasek nie nurkuje
  pod rąbek pelerynki), bez zawracania ścieżki.

## Ciało B (dla `docs/DECYZJE.md`)
- Ręce ciała B w spoczynku dotykają pasa: kubrak nad biodrami bliżej ciała (offset 0,028 zamiast 0,042), pas między
  nim a rękawami (półosie 0,758 x 0,495, grubość 0,020), łapki kubraka wsunięte pod pas. Zostaje 16 trójkątów styku
  pas/rękaw tylko w spoczynku (w chodzie i biegu ręce odchodzą).
- Karwasz i opaski otwarte od strony ciała (jak u Wydmowego Biegacza), sznurowanie karwasza na przodzie
  przedramienia.

## KARTA (wiersz)
- `tropiciel` | Łowca | v2 | 11118/11700 tris (9 warstw, max warstwa Buty 1932/4000) | atlas 1024 + normal + MR |
  przebicia: 16 tr. pas/rękaw w spoczynku, 4 bazowe (Kaftan/ramię przez Kubrak w biegu) | zespol/postac/tropiciel-v2
