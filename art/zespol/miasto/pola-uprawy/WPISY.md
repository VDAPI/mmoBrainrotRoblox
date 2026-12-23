# Pola uprawne (miasto.pola-uprawy, R24 nr 1, prefiks `upr`): wpisy dla integracji

`python3 build.py v1 v2 v3` (GLB, `budzet_v*.txt` z wymiarami i środkami brył), `python3 scene.py v3 1,2,3 28`, `python3 karta.py`.
`vN_<model>.glb` osobno (do importu), `vN.glb` = wszystko obok siebie (podgląd).

- **v1**: łan to jedna niska bryła z falistym wierzchem, na niej 5 rzędów kłosów, po bokach wysokie kępy do ziemi. Młode zboże: osobne kępki.
  Mendel: 5 snopów związanych w pasie, korona kłosów. Bela: 9 boków, wklęsłe zwoje na końcach. Bruzdy: 5 ciągłych skib.
- **v2**: łan to 5 osobnych rzędów (wał łodyg + kłosy na dwie strony), między nimi widać ziemię i nogi gracza. Młode zboże: pełne rzędy.
  Mendel: 4 snopy w namiot + czapa z piątego. Bela: wypukła, jaśniejszy pas. Bruzdy: połamane skiby.
- **v3** (po krytyku: „pocięta tektura”): rzędy z v2, ale 215 wąskich źdźbeł na moduł zamiast 105, pochylonych w jedną stronę (0,25–0,5),
  pęczkami po trzy, z kłosem zgrubiałym u góry (romb albo pół rombu, 0,4–0,65 szer.), czubki 2,0–2,75. Wał niższy (ok. 1,0) i łamany,
  żeby między źdźbłami nie było widać gładkiej ściany. Młode zboże, bela i bruzdy z v1, mendel z v2, wszystko z poprawkami.
  Świadomie poza zleceniem: kłosy węższe niż 0,6 (szersze z 2 studów wyglądały jak liście); szersze przy stopie (0,6–1,0) jest co trzecie
  źdźbło; górne wcięcia czapy mendla na 1,78, bo wyżej powstawała dziura nad snopami.

| model | v1 tris / siatki | v1 dł. × szer. × wys. | v2 tris / siatki | v2 dł. × szer. × wys. | limit |
|---|---|---|---|---|---|
| zboze_a | 260 / 2 | 21,5 × 11,5 × 3,66 | 260 / 2 | 21,0 × 11,1 × 3,60 | 260 / 2 |
| zboze_b | 260 / 2 | 21,3 × 11,5 × 3,65 | 260 / 2 | 20,8 × 11,1 × 3,60 | 260 / 2 |
| mlode | 200 / 2 | 20,0 × 10,5 × 1,42 | 200 / 2 | 20,4 × 10,7 × 1,40 | 200 / 2 |
| mendel | 60 / 2 | 2,0 × 1,9 × 3,0 | 55 / 2 | 1,9 × 2,6 × 3,0 | 60 / 2 |
| bela | 68 / 2 | 2,3 × 2,6 × 2,6 | 60 / 2 | 2,3 × 2,5 × 2,6 | 70 / 2 |
| bruzdy | 120 / 1 | 20,0 × 11,3 × 1,0 | 120 / 1 | 20,3 × 11,4 × 1,0 | 120 / 1 |

| v3 | tris / siatki | limit | dł. × szer. × wys. |
|---|---|---|---|
| zboze_a | 320 / 2 | 320 / 2 | 20,6 × 11,5 × 3,75 |
| zboze_b | 320 / 2 | 320 / 2 | 20,6 × 11,5 × 3,75 |
| mlode | 200 / 2 | 200 / 2 | 20,8 × 10,7 × 1,40 |
| mendel | 55 / 2 | 60 / 2 | 1,8 × 2,3 × 3,0 |
| bela | 68 / 2 | 70 / 2 | 2,3 × 2,6 × 2,6 |
| bruzdy | 120 / 1 | 120 / 1 | 20,0 × 12,5 × 1,0 |

Wysokości liczą część pod ziemią: zboże 1,0, młode zboże i mendel 0,3, bruzdy 0,4.

## v3: import i kolory
- **DoubleSided = true** (tylko Studio może to ustawić: wpis `BOTH_SIDES` w `tools/studio/sort_imports.luau`) dla czterech siatek:
  `upr_zboze_a_lan__Grass`, `upr_zboze_a_klosy__Grass`, `upr_zboze_b_lan__Grass`, `upr_zboze_b_klosy__Grass`. Bez tego połowa źdźbeł znika.
  Pozostałe modele (także młode zboże) są dwustronne w siatce i tego nie potrzebują.
- Siatka `lan` ma własny kolor, o 20% ciemniejszy od `CROPS.c`: pszenica #9E7D3A, żyto #8B774D, jęczmień #A4945D, owies #828046.
  `klosy` = `CROPS.top`.
- Młode zboże #5F8038 / #7FA24C, mendel #9A7A3C / #CFAF66, bela #A38C4C / #C9B26C, bruzdy #54422F.
- Bruzdy mają stopy szersze niż 11,5 (sięgają y -6,3..6,2), brzeg schowany w ziemi (-0,4).
- `lan` rzuca cień; są w nim też pojedyncze źdźbła.

## Ustawianie
- Długość modułu = oś X, **krok 20** (nie długość bryły: czubki kłosów wystają do 0,8 poza koniec i wchodzą w sąsiada). Pivot = środek na
  ziemi, środek bryły jest przesunięty: brać z `budzet_vN.txt` („box centre”; `y` i `z` w układzie Blendera).
- Oba końce A i B mają ten sam, symetryczny profil: A-A, A-B, B-B i moduł obrócony o 180 stopni pasują bez szczeliny. Obracać cały pas naraz
  (kłosy lekko pochylone w jedną stronę), a wariant losować na moduł.
- Uprawy: ten sam model, skala pionowa `crop.h / 2.4` (jęczmień 0,83, owies 0,88, żyto 1,21), pivot zostaje na ziemi.
- Kolory zboża: patrz „v3: import i kolory” (`lan` o 20% ciemniejszy od `CROPS.c`, `klosy` = `CROPS.top`). Młode: `zielen` = c, `zielen_jasna` = top.
- Bez kolizji i zapytań. Cień rzuca tylko `lan` (kłosy nie), jak dziś `ridge`.
- **Zachować normalne z pliku przy imporcie**: normalne kłosów są odgięte w górę, żeby połowa liści nie była czarna o zmierzchu.
- Różnice w renderze: liście przepuszczają trochę światła (Cycles inaczej czerni liść odwrócony od słońca); ziarno na
  powierzchni zastępuje materiał Grass z Roblox. Bryła i kolory są z GLB.
- Poprawki przy wpięciu do gry (bez nowej wersji, `v3_1–3.png` są sprzed nich): grzbiet wału 1,25 → 1,0; młode zboże rozrzucone w poprzek ±0,25,
  wys. 0,6–1,1; bruzdy z grzbietem 0,5 ± 0,08.
