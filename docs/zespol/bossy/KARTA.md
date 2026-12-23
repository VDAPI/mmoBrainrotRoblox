# Obszar: bossowie i ich sale (`bossy`)

Wątek (Producent): „Dopracuj bossów i ich sale” · start 2026-12-23 · stan: runda R01

> Właściciel 2026-12-23: „sale bossów też dopracuj, walkę z nimi, ich umiejętności, animacje i to wszystko”.
> Gałąź robocza `zespol/bossy/R01`; na `main` trafia tylko to, co właściciel oceni na „Podoba się” (błędy można od razu).

## Cel
Wejście do sali ma zatrzymać gracza w miejscu: jedno wielkie, zapamiętywalne miejsce na bossa, a nie okrągła jaskinia z
klockami pod ścianą. W walce każdy cios bossa czyta się z ruchu ciała, zanim pojawi się krąg na ziemi, a każdy boss ma
własny charakter i własną sztuczkę.

## Bossowie
| Boss | Poziom | Mapa | Sala | Motyw |
|---|---|---|---|---|
| Grimrok, Wódz Goblinów | 20 | `dungeon_meadows` | Komnata Grimroka | tron ze zdobycznego złomu, bębny, ogień |
| Morvane, Królowa Krypt | 45 | `dungeon_duskwood` | Grobowiec Morvane | królewska krypta, pęknięty sarkofag, świece, zimny księżyc |
| Azgor, Pan Płomieni | 70 | `dungeon_ashen` | Palenisko Azgora | krasnoludzki piec-kolos, Paszcza, Kajdany, fosa lawy |
| Vaelgrath, Smok Mrozu | 100 | `dungeon_frostpeak` | Leże Vaelgratha | zamarznięte leże, szkielety poprzedników, skarb w lodzie |
| Hrimvald (boss świata) | 100 | `frostpeak` | kurhan na Szczytach | sala na otwartym świecie, później |

## Kontrakt areny (mechanika walki, nie do ruszenia)
- Współrzędne gry: środek walki **(0, -10)** (x, z), podłoga na **y 0**, płaska w promieniu **74**.
- W promieniu **50** od środka **nic z kolizją i nic wyższego niż 0,1**. Posadzka może mieć wzór w grubości ≤ 0,1.
- Między 50 a 74 tylko wąskie rzeczy (słupy, totemy), nie na osi wejścia. Wejście: od południa, pas |x| < 14 dla z > -10
  aż do z = 80 wolny, nisza wejścia w (0, 72), promień 20. Punkt odrodzenia (0, 60).
- Główny punkt widokowy na północy (z -100 … -150): gracz wchodzi od południa i patrzy prosto na niego.
- Kamera gracza stoi 25–40 studów za plecami i nad głową: nic nie może wisieć niżej niż 28 nad areną w promieniu 80.
- Punkty używane przez walkę zostają: Grimrok galerie bębnów x ±96 (półka +12, stopy ±80); Morvane sarkofagi strażników
  (±78, 25), galeria +14, absyda (0, -128); Azgor fosa lawy r 82–96, Paszcza (0, -150), półki +12; Vaelgrath 4 kosze ognia
  (±32, -32) i (±32, 28), gniazdo na półce +12 na północy, dziura w kopule (0, -110). Szczegóły: `Data/CaveShapes`,
  `Logic/CaveDress/{GoblinThrone,Tomb,Furnace,DragonLair}.luau`, `Entities/BossScripts/`.

## Biblia stylu
- `docs/wyglad/STYL.md` (styl C) + `docs/zespol/GUST.md`. Poważne fantasy, mocne proste bryły, stary brudny kamień i drewno.
- Światło: chłodne tło, jedno mocne źródło ciepła albo magii w punkcie widokowym. Telegrafy walki (pomarańcz, złoto,
  błękit) muszą być najjaśniejsze na posadzce, więc posadzka ciemna, spokojna, bez neonów w promieniu 60.
- Skala: model od razu wielki. Boss ma 15–20 studów, tron i pomniki 25–45, sala 200–236 średnicy, 40–56 wysokości.
- Zakazy: krew, rany, symbole religijne (krzyże, miecz ostrzem w dół z jelcem, krzyż z belek lub szczebli), kształt
  szubienicy (słup, ramię i coś, co zwisa), ciemna czerwień jako światło.

## Budżety
- Sala: ≤ 35 000 trójkątów razem, siatka ≤ 5 000, ≤ 24 siatki, ≤ 10 PointLight, bez tekstur (kolor + materiał Roblox).
- Powtarzalne rzeczy (sarkofag, totem, kolumna) jako osobny obiekt wstawiany wiele razy, liczony raz do importu.

## Rzeczy R01
| Id | Rola | Pliki | Stan |
|---|---|---|---|
| `bossy.sala-grimrok` | modelarz-blender | `art/zespol/bossy/sala-grimrok/` | w pracy |
| `bossy.sala-morvane` | modelarz-blender | `art/zespol/bossy/sala-morvane/` | w pracy |
| `bossy.sala-azgor` | modelarz-blender | `art/zespol/bossy/sala-azgor/` | w pracy |
| `bossy.sala-vaelgrath` | modelarz-blender | `art/zespol/bossy/sala-vaelgrath/` | w pracy |
| `bossy.film` | programista | `tools/anim/bossfilm/` | w pracy |
| `bossy.walka` | dyrektor-gameplay | `docs/zespol/bossy/R01/walka.md` | w pracy |

Modele samych bossów zostają (Tripo, właściciel 2026-12-15: bez nowych modeli potworów).
