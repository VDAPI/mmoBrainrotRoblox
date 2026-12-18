# postac.tropiciel: wpisy do plików wspólnych

Strój „Tropiciel” (klasa Łowca, strój startowy), ciało B v3. Źródło: `tools/postac/stroje/tropiciel.py`
(+ `tropiciel_kit.py`, kopia zestawu ze Strażnika Lasu), wersja `v3` (z v2, ocena krytyka R05 3,8). Build:
`--variant v3`. Rendery: `/mnt/project-files/zespol/postac/R05/tropiciel/` (pliki `v3_*`).

## Rejestr strojów (Data, wardrobe)
- id `tropiciel`, klasa `Lowca`, strój startowy Łowcy. 9 warstw (WrapLayer, skin na kości R15): Koszula (kołnierz,
  mankiety), Spodnie, Kaftan (lniana tunika z rozciętym dołem), Kubrak (skóra, sznurowanie, łapki pod pasem), Buty
  (gładkie cholewy bez wywinięcia z rolowanym brzegiem i uszkiem, skórzane sztylpy sznurowane z boku), Pas (pas,
  klamra, sakwa, nóż, pas kołczana z amuletem), Karwasze (długi karwasz lewy, krótki mankiet prawy, rzemyki na
  rękawach), Peleryna (pelerynka z kapturem, zapinka), Kolczan (kołczan, 11 strzał, 2 pióra, zwój liny przy biodrze).
- Localization: `outfit.tropiciel.name` PL „Tropiciel”, EN „Tracker”; opis PL „Praktyczny strój myśliwego z
  pogranicza: skórzany kubrak, pelerynka z kapturem i duży kołczan na skos pleców.”, EN „A frontier hunter's practical
  gear: a leather jerkin, a hooded capelet and a big quiver slung across the back.”

## Sztywne elementy (akcesoria w znaczeniu briefu)
- Kołczan ze strzałami i piórami, zwój liny, nóż w pochwie, sakwa, klamry, zapinka, mosiężna płytka karwasza są
  sztywne (waga 1.0 na jednej kości: kołczan UpperTorso, lina/pas/sakwa/nóż LowerTorso, karwasze LowerArm, rzemyki
  UpperArm, sztylpy LowerLeg). Pas kołczana i pas idą jak tułów (torso_w). Bez emisji i sheen.
- Podpis v3 (pomiary `v3_pomiary.json`): lotki najwyżej z 2,775 (v2 2,51), najdalej x 1,466 (v2 1,21); najbliżej
  głowy 0,328 studa, 0 przecięć z głową w spoczynku, chodzie i obu krokach biegu. Kołczan 1,59 studa, stopa przy
  prawym biodrze (-0,38; 0,91; 0,36), wylot (0,56; 0,93; 1,64). Lotki: rdzawe #A2442F w ciemne paski (7), ciemne w
  jasne paski (2), ciemne z rdzawym pasem (2). Pióra bażancie 0,69 i 0,57 (v2 0,46 i 0,38), ciemne w jasne paski.
  Obręcze kołczana: płaskie mosiężne pasy 0,046 (v2 rurka śr. 0,022).

## Pelerynka
- Pelerynka krótka (rąbek z tyłu z 0,87, z boku 0,99, 10 nieregularnych języków), bez kości `Cape`: pasy nad
  ramionami ważone na UpperArm, reszta na UpperTorso (zgina się z barkami). Kaptur opuszczony (góra z 1,94, czubek
  z 1,33), sztywny na UpperTorso: szew środkowy, 2 wciśnięte fałdy, ciemniejszy wywinięty brzeg.
- Kolory v3: wełna #585E3C (v2 #6F6C40, ok. 1,5 tonu ciemniej, chłodniej, nadal oliwka), dolne ~20% i rąbek
  o ~30% ciemniej, przetarcia na barkach, ściegi #CFC7B6 przy 60% krycia, nierówny odstęp; AO pelerynki i kaptura
  pogłębione (pod kapturem, pod pasem kołczana).

## Materiały (SurfaceAppearance)
- Jeden atlas 1024: `ColorMap` (v3_atlas.png), `NormalMap` (v3_atlas_normal.png), `MetalnessMap` (v3_metal.png,
  512) i `RoughnessMap` (v3_rough.png, 512; brief dopuszcza MR 512). Metal tylko mosiądz i żelazo. Karwasz lewy
  szorstkość 0,46 (twarda, gładka skóra). Wypełnienie atlasu 94,7%, gęstość 129,3 px/stud.
- GLB `v3_tropiciel.glb`: tylko meshe stroju + szkielet ciała B, bez ciała i bez głowy z szablonu.

## Narzędzie (dla `docs/JAK-DODAC.md`, hasło „strój warstwowy”)
- `settle(P, body)` w `tropiciel.py`: dosuwa każdą warstwę zewnętrzną (Pas, Karwasze, Peleryna, Kolczan) na 0,010
  studa nad to, co leży pod nią w spoczynku (pchnięcie promieniowo, maks. 0,03 na rundę, podszewki pomijane).
- v3 `arms_out(body, 70)`: AO warstw bazowych pieczone z rękami odwiedzionymi na boki (wiszące rękawy nie zostawiają
  ciemnych „łez” na bokach kubraka i tuniki); AO kubraka dodatkowo co najmniej 75. percentyl w każdym rzędzie wysokości
  (bez plam przy pachach).
- v3 `head_check`: przecięcia kołczana i pelerynki z głową i odstęp ładunku kołczana od głowy w każdej pozie
  (clip_check głowę pomija).
- v3 `bracer_drop`: górny brzeg długiego karwasza ścięty o 0,16 od strony zgięcia łokcia (miejsce na zgięty łokieć).

## Ciało B (dla `docs/DECYZJE.md`)
- Ręce ciała B w spoczynku dotykają pasa: kubrak nad biodrami bliżej ciała (offset 0,028), pas między nim a rękawami
  (półosie 0,758 x 0,495, grubość 0,020), łapki kubraka wsunięte pod pas; v3: łapki z tyłu o 0,014 dalej od tuniki.
- Karwasz i opaski otwarte od strony ciała, sznurowanie karwasza na przodzie przedramienia.

## Przebicia (jeden opis, liczby z `v3_pomiary.json`)
Metoda: `clip_check` (wierzchołki warstw wewnętrznych odsłonięte w pozie + przecięcia trójkątów warstw zewnętrznych
z każdą inną warstwą i ciałem) w spoczynku, chodzie i obu krokach biegu; głowa osobno (`head_check`). Razem 17:
- spoczynek, Pas z Kaftanem (rękaw tuniki): 16 trójkątów, głębokość 0,000 (styk), pod wiszącymi rękawami przy biodrach;
  schowane pod rękawem, w chodzie i biegu ręce odchodzą (0);
- bieg (krok 2), ciało prawe UpperArm przez Kubrak: 1 wierzchołek, 0,008, pod pachą, zakryty rękawem.
- Chód: 0. Głowa: 0. (v2: 20, w tym 3 wierzchołki tuniki przez łapkę kubraka z tyłu w biegu: w v3 usunięte.)

## KARTA (wiersz)
- `tropiciel` | Łowca | v3 | 10980/11700 tris (9 warstw, max warstwa Buty 1780/4000) | atlas 1024 + normal + MR 512 |
  przebicia: 17 (16 styk pas/rękaw w spoczynku pod rękawem, 1 wierzchołek pod pachą w biegu) | zespol/postac/tropiciel-v3
