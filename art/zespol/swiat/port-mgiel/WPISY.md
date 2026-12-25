# Wpisy do plików wspólnych: swiat.port-mgiel v03 (miasto; port zostaje v02)

`v03.glb` to sam drugi plik gry, **miasto** (`world_fog_harbor_town_01`, umieszczenie `port_mists_town`). Port na wodzie
(`world_fog_harbor_01`: nabrzeże, mola, statki, domy na palach) zostaje z `v02.glb` (poprawione tylko latarnie). Początek układu, obrót
i poziomy te same (woda z 0, bruk i ląd z 3).

## Poprawki po krytyku (2026-12-24, te same pliki; ocena była 87)
- **Latarnie** (oba pliki, także `v02.glb` portu): wszystkie latarnie na słupach moli, przy drzwiach i na rufach statków wisiały
  0.13–0.35 pod ramieniem albo bez zaczepu; teraz łączą się z ramieniem, wspornikiem lub belką. W hali targu rybnego
  doszła belka, na której wiszą.
- **Łańcuchy pomnika**: ciemne, cienkie, obwisłe, po cztery ogniwa. **Mur**: duże łaty innego kamienia jak na filarach bramy.
- Port na wodzie w grze: 30 602 trójkąty; wgrać trzeba oba pliki.

## Co się zmieniło względem v02 (krytycy 63: rząd domów-pudełek, ślepe tyły, brak bramy i bruku, zabawkowa latarnia)
- **Brama Portowa** na wjeździe (0, −92.4): kamienny łuk między dwoma filarami (przejazd x −5.5…5.5, prześwit 12), nad nim
  rufa starego galeonu z oświetloną galerią, trzema latarniami rufowymi i masztem; od zachodu okrągła baszta ze stożkowym
  dachem, od wschodu krzywa rogatka z tablicą opłat na ścianie; granatowe chorągwie z kotwicą.
- **Mur miejski** z przyporami, bluszczem i dwiema latarnianymi basztami na końcach (`WALL` w `build.py`).
- **Dwa tarasy** 3 nad rynkiem (z 6, x −103…−21 i 21…87, y −97…−72): drugi rząd 9 krzywych domów (`BACK`) ze szczytami
  i oknami także od drogi, brukowany chodnik z balustradą, cztery kamienne schody (dwa na rynek, dwa na zaułek).
- **Bruk**: ulica nabrzeżna, rynek (x −20…20, y −88…−50), ulica pod bramą do y −104, wznosząca się z terenem o 0.9 do poziomu traktu, luźne kamienie w zaułku.
- **Pomnik na rynku**: wielka zardzewiała kotwica (0, −77) na trzystopniowym cokole, cztery pachoły z łańcuchami.
- **Latarnia morska**: zwietrzały szary kamień, resztki wapna, zardzewiałe obręcze i galeria, łupkowy hełm; światło w tym
  samym miejscu (95.5, −29, 34.6). Latarenka falochronu w kolorze rdzy.
- Pierwszy rząd (`FRONT`), karczma, kapitanat, magazyny i pięć kramów stoją **tam, gdzie w v02**, z drzwiami od nabrzeża;
  dostały wykusze, przewieszone piętra, wygięte dachy i tyły z oknami. Studnia przesunięta na (12.2, −74.8).
- Kratki okien 2 × 3 (dwie poprzeczki), żeby nie układały się w krzyż.

## Kit / import
- `v03.glb`: **31 915 trójkątów** (limit 32 000), 50 siatek + znacznik `world_fog_harbor_town_01__ref`; największa
  `port_brama` ok. 3 500. Obrys x −106…111.7, y −104.0…50.1, z −3.2…43.2 (ok. 218 × 154 × 46). W grze siatki łączą się po
  materiale: 55 siatek, największa 11 935.
- Nowe kolory: `tynk3` #B7A27C, `tynk4` #98A3A3, `tynk5` #B08A76, `okien2` #6B3A2E, `okien3` #4F6B4A, `rdza` #6E4632,
  `kadlub` #5A3D28, `kadlub2` #43301F, `pas` #2F4652, `murawa` #5E7A45.
- Budowanie: `build.py --ver v03` (v02 i v01 dalej odtwarzalne przez `--ver`). Rendery `v03_1…4.png` powstały na
  prawdziwym terenie gry (zrzut `world_audit … dump`), razem z portem v02.

## Światła
Pełna lista: linie `LIGHT` przy budowaniu (44). W grze 23: latarnia morska (zasięg 60), falochron (30), rufa i filary bramy
(20), latarnie ulic, tarasów, pomnika i baszt (18), drzwi karczmy i kapitanatu, kram nawigacji (14).

## Kolizje i dane (commit „wiring”)
- Kolizja z układu `build.py` (`town_collision`): domy do okapów, filary bramy (przejazd wolny), rufa od z 17, mur, tarasy
  pełne do z 6 z rampami schodów, balustrady, kramy, studnia, cokół kotwicy, słupy latarni, latarnia morska.
- Zmiana w `port_mists_town`: dwa koła terenu na z 3 pod bramą i rogatką ((0, −88), (17, −86)), bo teren podnosi się tam
  do 3.9; oba poza Nadmorskim Traktem i kołem przystanku wozu; `clears` obejmuje dalekie rogi muru (drzewa generatora nie wchodzą w miasto).
- NPC, kramy, tablica rejsów, przystanek wozu i trasa drogi **bez zmian**.

---

(poniżej: wpisy v02, aktualne dla portu na wodzie)

# Wpisy do plików wspólnych: swiat.port-mgiel v02

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry. v02 zastępuje v01
(ten sam początek układu, te same poziomy; v01 zostaje w gałęzi `zespol/swiat/port-mgiel-v1`).

## Co się zmieniło względem v01 (notatka właściciela: „Bardzo małe”, ocena 27)
- Obrys z ok. 126 × 89 na **ok. 218 × 163 studów** (x −106.4…111.7, y −97.0…66.5, z −4…42.9), z 7 na **18 budynków**
  (bez latarni i budki wędkarza): v01 (warsztat szkutnika, 2 domy na palach, 2 magazyny, rybak, kapitan) + nowe:
  karczma „Pod Mglistą Kotwicą”, kapitanat (urząd portowy) z wieżyczką i masztem flagowym, 6 domów (4 piętrowe,
  2 parterowe), 2 magazyny na lądzie, hala targu rybnego na palach.
- Rynek (32 × 24 st.) z 5 kramami o unikalnych towarach: przyprawy, tkaniny, ceramika, skarby morza (koral, muszle,
  perły, skrzyneczka), nawigacja (mapy, lunety, kompas, latarenki); studnia z daszkiem, wózek z beczkami.
- Brukowana ulica nabrzeżna (y −42…−50, x −106…89), droga na południe (x −5…5 do y −97) = wjazd Nadmorskiego Traktu.
- 4 mola: A (zach., v01), B (główne, v01), **C** (wsch., z głowicą T, x 58…64 do y 37), **D** (zach., x −102…−96.5 do
  y 18); promenada wydłużona na x −106…−62.5 i −46…85. Platforma ładunkowa x 64.5…84, y −33…−23.
- Statki: przy molo 4 (dwumasztowiec B jak v01, dwumasztowiec C z czerwonym pasem, slup A jak v01, slup D z granatowym
  pasem), na redzie 2 dwumasztowce z żaglami zwiniętymi i liną kotwiczną z bojką; 7 łodzi.
- 2 dźwigi deptakowe (koło do chodzenia, wysięgnik z siecią ładunkową), falochron kamienny od cypla latarni łukiem do
  wejścia portu z latarenką na głowicy. **Latarnia z cyplem przesunięta o +38 st. w x** (teraz (95.5, −29)).
- Budżet: v01 24 790 → v02 **46 836 trójkątów** (cel ~45k, +4%). Oszczędności bez straty wyglądu: brak niewidocznych
  ścianek (spody pudełek na pokładzie, boki desek w szczelinach, spody pali, tyły listew na ścianach), płaskie okiennice
  i szprosy, bruk jako płyty na ciemnym podkładzie, statki na redzie bez drobiazgów na pokładzie.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v02.glb` (Y w górę, 1 j. = 1 stud), **46 836 trójkątów**, 62 siatki + znacznik `world_fog_harbor_01__ref`
  (sześcian 1 studa na promenadzie u nasady mola B, Blender (0, −36.5, 3.5); do `tools/studio/sort_imports.luau` →
  `Assets.Kit.world`). Proponowana nazwa: `world_fog_harbor_01.glb` (zastępuje v01).
- Jeden układ: **wszystkie siatki mają wspólny początek** (0, 0, 0) = poziom wody pod osią mola B, 40 st. od lica
  nabrzeża. Ląd = −Y Blendera (+Z gry), morze = +Y Blendera (−Z gry). Blender (x, y, z) → gra (x, z, −y).
- Poziomy: **woda z = 0**, pomosty, nabrzeże, bruk i ląd z = 3.0 (płyty bruku do 3.15), lico nabrzeża y −40, ląd od
  y −42. Pale do z −4. Platforma latarni z 6.6 (schody z promenady x 84.5…88.8).
- Siatki (trójkąty): `port_pomosty` 8 538, `port_szkutnik` 3 234, `port_targ` 3 138 (kramy, studnia, wózek, latarnie
  rynku), `port_latarnia` 2 084, `port_karczma` 2 060, `port_targ_rybny` 1 734, `port_statek` 1 698, `port_statek2`
  1 650, `port_kapitanat` 1 420, `port_dzwigi` 1 236, `port_kapitan` 1 228, `port_rybak` 1 218, `port_lodzie` 998,
  `port_statek3`/`4` po 990, `port_dom1…8` 498–948, `port_magazyn1…4` 724–904, `port_falochron` 842, `port_slup`/`2`
  po 786, `port_nabrzeze` 688, `port_wedkarz` 510, `port_bruk` 244; do tego `*_swiatlo` (okna, latarnie, szkło).
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`). Nowe w v02 do `KitColors`: `bruk` #77746E,
  `bruk2` #8A867E, `lod` #B9D3DA (lód na stołach targu), `glina` #A0583A, `glina2` #C9A57A, `koral` #C8705A,
  `perla` #E6E2D6, `fiolet` #5B4A6E, `zielen` #4F6B4A, `ochra` #B08A3E (reszta jak v01).
- Neon: `ogien` #FFB35C (latarnie), `okno` #F4B862, `latarnia` #FFD58A.
- Uwaga dla importu: okiennice, szprosy okien, płyty bruku i lico kamieni nabrzeża to pojedyncze płaszczyzny
  (jednostronne, normalne na zewnątrz) – w Roblox bez DoubleSided są poprawne z normalnej strony widoku.

## Światła (PointLight #FFA857), Blender (x, y, z); pełna lista: `build.py --no-render`, linie `LIGHT` (55)
- Latarnia morska (95.5, −29.0, 34.7): ciepła #FFC773, zasięg 60+, mocna (punkt orientacyjny wybrzeża).
- Latarenka falochronu (74.0, 45.0, 9.6), zasięg 30.
- Nowe latarnie na słupach (zasięg 18): mola C (65.3, 0 / 27, 8.4), D (−99, 14 / −16, 8.4), promenada (66, −35.5),
  (−60, −35.5), (−84, −35.5), ulica nabrzeżna (−63.5 / −17 / 17 / 50.5, −47.7, 8.8), droga (−3.7, −80, 8.8).
- Targ rybny: 4 latarnie pod dachem (−83 / −79 / −75 / −71, −26, 8.3). Kapitanat: wieżyczka (28, −55.6, 26.1).
- Drzwi domów na lądzie (zasięg 14): ok. y −50.5, x −74.2, −52.9, −29.4 (karczma), 28.4 (kapitanat), 43.8, 57.0;
  magazyny (−96.5, −50.2) i (69, −50.7); domy przy drodze (−7.4, −84.8), (7.4, −84.7). Rufy statków na redzie
  (−28.7, 62.4) i (18.5, 62.6), statek C (52.6, 19.9), slup D (−92.4, −6), kram z nawigacją (10, −69.4, 6.4).

## NPC i miejsca (dla programisty / `Data`)
- **Kapitan** (rejsy „Wkrótce”) i **Mistrz Wędkarski** bez zmian względem v01: tablica (−6.2, −4.6), NPC (−6.2, −6, 3);
  budka (−7.5, 19, 3), klient na molo (−1.5, 19, 3).
- **Kupcy portu (pytanie 5 planu) = kramy na rynku**: kupiec za ladą / klient przed ladą (z 3):
  przyprawy (−11.5, −56) / (−8, −56); tkaniny (−11.5, −64.5) / (−8, −64.5); ceramika (−11.5, −72) / (−8, −72);
  skarby morza (11.5, −58) / (8, −58); nawigacja (11.5, −67) / (8, −67).
- **Karczmarz**: drzwi karczmy (−27, −52.6), stoły na ulicy (−27 i −34.6, −48). **Kapitan portu**: drzwi kapitanatu
  (30.8, −51.8), tablica opłat i pływów obok (25.0, −51.3).
- **Targ rybny**: sprzedawca przy stołach (−77, −26, 3), wejście od promenady (−77, −32), waga (−69.2, −32.3).
- **Punkty łowienia** (PLAN §12): koniec mola B (−6…5, 42.5, 3) z ławką; skały pod latarnią od morza
  (95.5, −17…−15, 3–4); nowe możliwe: głowica mola C (55…67, 36.5, 3) z poręczą linową, falochron (wierzch z 3).
- Wejście z lądu (Nadmorski Trakt): droga x 0, od y −97 przez rynek do ulicy nabrzeżnej (y −46) i mola B; wóz /
  odrodzenie najlepiej na rynku (0, −60) albo na drodze (0, −90).

## Kolizje (programista / teren)
- Pomosty: pudełka górą na z 3.0 (grubość 1.2): promenada x −106…−62.5 i −46…85, y −40…−33; molo A x −21…−16,
  y −33…15; molo B x −3…3, y −33…34 + koniec x −7…5, y 34…43; molo C x 58…64, y −33…30 + głowica x 55…67, y 30…37;
  molo D x −102…−96.5, y −33…18; targ rybny x −88…−66, y −33…−19; platforma ładunkowa x 64.5…84, y −33…−23; reszta
  platform jak v01 (`piers()`, `harbour_works()` w `build.py`).
- Ląd: bruk i ziemia na z 3 (płyty bruku 0.07–0.15 nad z 3; kolizja jednym pudełkiem górą na z 3.1).
- Budynki = pudełka z obrysów (`stilt_house`/`warehouse` w `build.py`, środek i obrót w `land_town()`), kramy =
  pudełko lady + słupy, dźwigi = podstawa + koło (bez kolizji wysięgnika i lin), falochron = pudełka wzdłuż osi
  (szer. 4.6, wierzch z 3), statki = pudełko kadłuba do pokładu. Łodzie, liny, sieci, ryby bez kolizji.
- Wnętrz brak (drzwi zamknięte).

## Uwagi
- Ląd, plaża, droga poza miastem, woda, wyspy, mgła, góry i postacie na renderach są tylko do renderów. Teren wokół
  (wzgórza za miastem, tarasy — GUST: „teren nigdy płaski”) robi kompozytor; budynki na lądzie stoją na z 3.
- Bez krwi, bez prawdziwych symboli religijnych: szyldy to kufel z kotwicą (karczma), złota kotwica (kapitanat),
  drewniana ryba (targ rybny), plus znaki z v01.

## docs (PROGRESS / SESJE)
- 2026-12-17 swiat R08: Port Mgieł v02 (miasteczko portowe ok. 218 × 163 st.: 18 budynków, rynek z 5 kramami,
  karczma, kapitanat, targ rybny, 4 mola, 2 dźwigi, 4 statki przy molo + 2 na redzie, falochron, latarnia; Blender,
  46 836 trójkątów), montaż `zespol/swiat/R08/port-mgiel/v02_montaz.png`, czeka na krytyka i kartę.
