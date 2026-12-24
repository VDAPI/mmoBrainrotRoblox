# Wpisy do plików wspólnych: swiat.zatoka-krabow v02

v02 zastępuje v01 w tym samym miejscu (skala 1.46, początek, obrót, poziomy, wjazd, nory, obóz, pomost bez zmian).

## Poprawki po krytyku (2026-12-24, ten sam plik `v02.glb`; ocena była 77)
- **Łuk**: zwornik to teraz wygięty most skalny (`ragged_span`): węższe końce schowane w obu ramionach, łukowaty spód,
  darń na grzbiecie; prawe ramię niższe, nic nie sterczy nad zwornikiem.
- **Wielki pusty pancerz**: (−2.2, −28), obrót 0.9 rad, 0.6 wyżej; szczypce i nogi połączone z tułowiem i nad piaskiem
  (dawniej (−3, −30), 0.5 rad). Pozostałe wylinki też mają połączone szczypce.
- **Wylot wąwozu**: bez wydmy (cztery pady `over` usunięte). Pień leży pod zachodnią ścianą ((−24, −45.9) … (−12.8, −51), `TRUNK`),
  kopiec muszli przy wschodniej ścianie (14.6, −47.4). Wejście 16 szerokie (zmierzone). `gate` obozu: (−12, −44).
- **Sosny**: każda korona siedzi na końcu gałęzi. **Iglica (20, 43)**: mniejsza, postrzępiona kępa darni.

## Druga poprawka po krytyku (2026-12-24; ocena była 82)
- **Darń na głazach** (`sod`): zamiast płaskich czapek darń leży na ściankach samego głazu, postrzępiony brzeg kończy się
  tam, gdzie skała opada; pod darnią nie ma szczelin. Dotyczy głazów wąwozu, półek klifu, ramienia łuku i odłamka iglicy.
- **Wschodni głaz wąwozu**: niższy sąsiad (7.4, −61.4) nie przebija już darni; jego kolizja przesunięta razem z nim.

## Co się zmieniło względem v01 (krytycy 64: klockowaty łuk, kwadratowe zielone czapki, łacha bez niczego)
- **Łuk skalny** z ogromnych nieregularnych głazów: noga na cyplu (57, 25.6), ramię (53.6, 28.1), noga w wodzie
  (35.6, 41) i jej górny głaz (37, 40), zwornik (44.6, 34.6), wierzch z ≈ 23, darń zwisająca z krawędzi. Pod łukiem
  przejście w płyciźnie.
- **Klify** jako jedna popękana ściana na tych samych liniach stóp: przypory, szczeliny, półka z trawą w połowie, darń
  opadająca za krawędź, od lądu zbocze skały i trawy; głazy u stóp; sosny wygięte wiatrem. Wąwóz tak samo szeroki.
- **Iglice** podmyte przez fale (te same miejsca).
- **Wrak na płyciźnie** za łachą: oś (−4.4, 47.4), obrót 0.56 rad, żebra, stewa, resztki poszycia, strzępy żagla, maszt
  złamany nisko (bez rei i lin). Zamyka widok z miejsca Elity.
- **Brzeg łachy Elity**: olbrzymia przydacznia (−30.4, 14), trąbik (13.6, 27.6), dwa przegrzebki (12.4, 8.4), (15.4, 10.6),
  pas wodorostów i ukwiałów; na samej łasze tylko płaskie rozgwiazdy i muszle. **Koło (−8, 18) r 17 wolne.**

## Kit / import
- `v02.glb`: **29 920 trójkątów**, 18 siatek + znacznik `world_crab_cove_01__ref`; obrys x −75.1…75.2, y −71.8…57.9,
  z −8…31.9 (w grze ok. 219 × 189 × 58). Siatki pliku pod 5 tys. poza `kraby_muszle`; w grze po materiale
  55 siatek, największa 1 948.
- Nowe kolory: `sosna` #2C4B38, `sosna2` #3A5C42, `sloj` #C9A574, `perla` #E6E2D6.
- Budowanie: `build.py --ver v02` (domyślne v01 bez zmian). Światła jak w v01 (7).

## Kolizje i dane (commit „wiring”)
- `crab_collision` czyta listę głazów `CRAGS` z `build.py`; klify jak w v01 plus niższy rząd za nimi, burty i stępka
  wraku, muszle. Zmierzone w grze: plac 19.0, Elita 25.5, wejście 16, przejście plac–Elita 26, największe koło 27.
- Zmiana w `crab_cove`: siedem kół terenu więcej (płycizna pod wrakiem (−16, 40), (−5, 47), (7, 54.5); mokry cypel pod
  wodorostami (−13, 39.5), (−3, 39.5); piasek pod przydacznią i trąbikiem). Reszta danych bez zmian.

---

(poniżej: wpisy v01; układ, nory, spawny i światła nadal aktualne)

# Wpisy do plików wspólnych: swiat.zatoka-krabow v01

Nie edytowałem żadnego pliku wspólnego. Poniżej to, co trzeba dopisać przy wstawianiu do gry.

## Co to jest
Zatoka Krabów (PLAN.md, Wybrzeże Mgieł: „2 małe expowiska nadmorskie (Zatoka Krabów 10–16 …)”, §9 „zatoka krabów”,
§10–11): osłonięta skalna zatoka, expowisko poziomu 10–16. Obrys **ok. 138 × 122 studów z płycizną**
(x −69.2…69.2, y −71.2…51.0, z −8.8…30.4), **22 322 trójkątów** (limit ~28k). Elementy: plaża-półksiężyc z piasku
(suchy, mokry pas przy wodzie, dno płycizny), pierścień tarasowych klifów z murawą na szczytach (do ok. z 30),
wąwóz z piaszczystą ścieżką od lądu, 7 olbrzymich nor krabów (kopiec, ciemny pochyły otwór, wykopany piasek, ślady
szczypiec), 5 kopców muszli, rozsypane muszle (przegrzebki, trąbiki), 5 pustych pancerzy po linieniu (jeden wielki,
wybielony – punkt orientacyjny plaży), ości ryb; opuszczony obóz rybaków (2 łodzie dnem do góry, zbutwiała łódź na
boku przy wodzie, podarte sieci na złamanym palu, rozbite więcierze, zawalona suszarnia z ośćmi, szałas
z zawalonym płótnem, zimne ognisko z kłodami, rozbita beczka, deska ostrzegawcza z przybitym szczypcem – bez napisu);
urwany pomost (zawalone przęsło, gołe pale dalej), 3 iglice skalne w morzu, naturalny łuk skalny w płyciźnie,
półka skalna z 5 sadzawkami pływowymi, ukwiały świecące turkusowo i różowo (sadzawki, stopy iglic i łuku, pale
pomostu), wyrzucone drewno (duży pień z korzeniami), kelp w płyciźnie i wał wodorostów na plaży.
Bez krwi (tylko muszle, pancerze, ości), bez symboli religijnych.

## Kit / import (tools/kit, Data/WorldModels, Data/KitColors.luau)
- Plik `v01.glb` (Y w górę, 1 j. = 1 stud), 14 siatek `kraby_*` + znacznik `world_crab_cove_01__ref` (sześcian 1 stud
  na ścieżce w wąwozie, Blender (−3, −60, 3.5); do `tools/studio/sort_imports.luau` → `Assets.Kit.world`).
  Proponowana nazwa: `world_crab_cove_01.glb`.
- **Wszystkie siatki mają wspólny początek** (0, 0, 0) = poziom wody na osi zatoki, w połowie linii brzegu. Ląd = −Y
  Blendera (+Z gry), morze = +Y Blendera (−Z gry). Blender (x, y, z) → gra (x, z, −y).
- Poziomy jak w Porcie Mgieł v02: **woda z = 0**, tył plaży **z = 3** (piasek opada do wody na ok. 16 studach),
  dno płycizny do z −3.4 (brodzenie), klify do z ≈ 30.
- Siatki (trójkąty): `kraby_muszle` 6 222 (kopce, muszle, pancerze, ości), `kraby_klify` 3 390, `kraby_oboz` 3 313,
  `kraby_plaza` 2 528 (piasek + ścieżka), `kraby_nory` 1 428, `kraby_wodorosty` 1 086, `kraby_sadzawki` 1 069,
  `kraby_skaly` 730 (iglice, łuk, rafy), `kraby_pomost` 692, `kraby_drewno` 396; `*_swiatlo` (ukwiały, latarnia)
  razem 1 468.
- Kolory płaskie, jeden materiał na kolor (`PAL` w `build.py`). Nowe do `KitColors`: `piasek` #D6C18C,
  `piasek2` #C8B07A, `piasek_m` #A8946A (mokry), `dno` #8E8466, `diuna` #BFA672, `skala` #646A72, `skala2` #535A62,
  `skala3` #7A7E84, `skala_m` #3B4248 (mokra stopa), `murawa` #5E7A45, `murawa2` #4C6A3C, `dryf` #A79D8D,
  `dryf2` #8A8072 (wybielone drewno), `pancerz` #B8613E, `pancerz2` #D59A6A, `pancerz_c` #6E3324,
  `pancerz_b` #D9C2A2 (wybielony), `muszla` #E8DFCB, `muszla2` #D9B3A4, `muszla3` #B9B6C8, `muszla_c` #8A7362,
  `kosc` #DCD0B4, `nora` #1C1915, `nora2` #4A3F30, `kelp` #4B5A2C, `kelp2` #6E6B32, `sadzawka` #3A7C84,
  `anem_baza` #5C3E5A. Neon: `anemon` #4FF0D8 (turkus), `anemon2` #FF8CC6 (róż), `ogien` #FFB35C (latarnia).
- Pojedyncze płaszczyzny: tafla sadzawek (jednostronna, w górę), sieci, płótno szałasu i kelp (dwustronne parami).

## Światła (Blender (x, y, z), moc / zasięg)
- Sadzawki pływowe, PointLight turkus #59FFE0 słaby (Brightness ~0.6), zasięg 10: (−45, −2, 2.8), (−37, 3.5, 2.8),
  (−50, 7, 2.8), (−30, −4.5, 2.8), (−43, 11, 2.8). Najlepiej włączane o zmierzchu/nocą (ukwiały „budzą się”).
- Pale za pomostem: turkus, zasięg 9, (22, 18, 1.5).
- Obóz: jedyna ciepła latarnia na słupie sieci (16, −33.5, 7.5), #FFA857, zasięg 12 (dogasająca – może migać).
- Stopy iglic i łuku mają świecące ukwiały bez PointLight (sam neon wystarczy, oszczędność świateł).

## Układ i spawny (Blender x, y; gra = (x, z, −y)) dla balansisty / programisty
- **Plac A – otwarty piasek w środku (główne stado krabów):** x −34…8, y −40…−10, z 2–3. Przeszkody tylko na
  brzegach (nory (−24, −31), (−7, −15), (−41, −21); wielki pancerz (−3, −30) r ≈ 10 – kraby mogą się o niego ocierać).
- **Plac B – obóz rybaków (stado + „herszt” krabów przy łodziach):** x 14…48, y −50…−18. Nora pod obozem (31, −27),
  kopiec muszli (41, −39).
- **Plac C – mokry pas i płycizna (kraby wychodzące z wody):** pas wzdłuż brzegu y ≈ shore_y(x) −4…+8
  (shore_y = −6 + 26·(x/60)² w `build.py`), np. x −25…15, y −8…6; gracz brodzi do y ≈ 25 (z ≥ −3.4).
- **Plac D – sadzawki pływowe (małe kraby/pustelniki):** x −54…−27, y −8…16 (półka skalna z ≈ 0.75).
- Nory = punkty wyjścia grup (kraby wyłażą z otworu): (−24, −31), (9, −40), (−41, −21), (31, −27), (−7, −15),
  (44, −12), (−30, −46); otwór od strony −Y lokalnie (obrót w `crab_ground()`).
- Wejście gracza: wąwóz od lądu, ścieżka (−6, −71) → (0, −46); kompozytor dociąga drogę lądu do (−6, −71) na z 3
  albo rampą z wyżyny (dno wąwozu ma z 3).

## Kolizje (programista / teren)
- Plaża (`kraby_plaza`): kolizja z siatki (PreciseConvexDecomposition niepotrzebne – Default/Box wystarczy) albo
  Terrain Sand wypełniony pod tą powierzchnią przez teren-kompozytora (zalecane: teren Sand/Wet sand dla kroków,
  siatka plaży wtedy bez kolizji, CanCollide false).
- Klify: kolizja Hull po bloku albo ściana z kilku pudełek wzdłuż linii `CLIFF_L` / `CLIFF_R` (w `build.py`),
  wys. 12–30; nie do wspinania. Iglice i łuk: Hull; pod łukiem przejście w płyciźnie (prześwit ok. 11 st. nad wodą).
- Pomost: pudełko górą na z 3, x 19.8…24.2, y −17…6; zawalone przęsło i gołe pale bez kolizji (pale Hull opcjonalnie).
- Łodzie, kopce, pancerze (wielki pancerz: walec r 5, wys. 3), beczki, skrzynie: Box/Hull. Sieci, płótno, kelp,
  muszle, ości, ukwiały, więcierze: bez kolizji.

## Teren (teren-kompozytor)
- Za klifami wyżyna nadmorska ok. z 16 (w renderach płaskowyż z sosnami – tylko render); szczyty klifów z murawą
  stykają się z nią. Wąwóz w tyle (x −12…0) to jedyne zejście lądem.
- Woda Terrain Water na z 0 w całym obrysie po stronie morza (+Y); płycizna do z −3.4 opada dalej poza obrysem.
- Rogi zatoki (x ≈ ±58, y ≈ 15–30) schodzą do wody – brzeg krainy obok może iść dalej skałami.

## docs (PROGRESS / SESJE)
- 2026-12-18 swiat R10: Zatoka Krabów v01 (expowisko 10–16 na Wybrzeżu Mgieł, ok. 138 × 122 st. z płycizną:
  plaża-półksiężyc w pierścieniu klifów, nory i kopce muszli, wielki pusty pancerz, opuszczony obóz rybaków,
  urwany pomost, iglice i łuk skalny, sadzawki pływowe ze świecącymi ukwiałami; Blender, 22 322 trójkątów),
  montaż `zespol/swiat/R10/zatoka-krabow/v01_montaz.png`, czeka na krytyka i kartę.
