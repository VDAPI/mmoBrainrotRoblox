# jaskinie.mchy v1: wpisy do integracji

## Pliki
- `build.py` (bpy) → 13 GLB `cave_moss_<co>_01.glb`; `place.py <view.json>` → `place.json`; `light.json`.
- `place.json`: `"pal": "mech"` = skała ze wspólnego zestawu w palecie mechu. W podglądzie użyte barwy: skala `#56625F`, ciemna `#28312F`,
  nalot `#456B35` (chłodniejsze niż `mech` w `skaly/palety.json`; proszę przyjąć je dla tej mapy). `s[0] < 0` = odbicie lustrzane w osi X
  (18 razy): w Roblox MeshPart nie ma ujemnej skali, więc eksport odbitego wariantu albo zwykły obrót (kompozycja to znosi).
- Modele wiszące (`curtain`, `stars`, `cocoons`, `cave_rock_hang_*`) mają początek **na stropie** (`p.y` = strop), nie na podłodze:
  strop ma tu 14–47 st., więc odległość od podłogi nic nie mówi.

## Teren: `CaveShapes.byMap.meadows_cave` (zmienione w tej gałęzi)
- podłoga `Ground`, ściany `Slate`, bez mchu z szumu; mech = 12 krętych pasów `paint` + model `carpet` (poszarpany, 0,4 st. wysokości);
- większe jezioro i nisza, 5 półek skalnych (`terrace`) przy ścianach sal 2, 6, 7, wyższe stropy sal 3–7. Nowe cechy są na końcu listy, bo
  numer niszy w liście jest jej ziarnem szumu.
- **Trzeba odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau` (plik spoza briefu, więc nie ruszany).
  Do tego czasu pada jeden test („matches the frozen shapes”). Sprawdzone na kopii: po odświeżeniu zmienia się tylko wpis `meadows_cave` i 59/59 przechodzi.

## Światło
`light.json` → nowe wartości `LIGHT.caveMoss` i kolory terenu mapy (Slate, Rock, Ground, LeafyGrass, Salt). Mieści się w granicach testu.

## Co zastępuje które buildy (`CaveDress/Moss`)
| Nowe | Zamiast |
|---|---|
| waterfall, shrooms, shroomlets | GrottoShore (kolumna wody, grzyby) |
| avenue (sala 2, 4, 8) | GrottoFire, GoblinTent_*, BarracksDrum, BannerAvenue |
| bearden | BearDen |
| camp | Barracks_1–4 |
| web, cocoons | QueenWeb, QueenAltar, QueenThreads, SpiderHall, GoblinBarricade |
| shrine | ShamanShrine, ShrineMarks |
| wall, curtain, stars, carpet | MossGlow_*, TunnelMarks, MossWarningTotem |

Zostają: MossEntrance (wodna zasłona wyjścia), GoblinMaw i brama, OreVeins, RoomTorch, życie (`Kit.life`: świetliki, krople, nietoperze, pająki).
W QueenAltar jest sekret W21 (mroźny amulet, `laki.md` 4.5): przy usuwaniu przenieść sam amulet pod sieć w sali 5.

## Kolizje
- Pełne (Hull/Box): skały, trzony grzybów, pień, palisada, namioty, bębny, kamienie kręgu, totemy, cokół.
- Bez kolizji: kapelusze, `wall`, `curtain`, `stars`, `carpet`, `cocoons`, `web`, woda, sztandary, płomienie, paprocie.
- Woda (`water`, `foam`): tag `waterfall`; sztandary (`red`): tag `flag`.

## Ryzyka
- Wiele części: ok. 770 MeshPart w całej jaskini (jedna część na kolor). `StreamingEnabled` i wspólne `MeshId` pomagają, ale limity
  `tests/PerfBudgets` dla `meadows_cave` (lowParts 290) trzeba podnieść albo na niskiej grafice chować `wall`, `stars`, `carpet`.
- Podgląd nie rysuje bramy bossa ani jej ramy: aleję w sali 8 (x 247–352) obejrzeć razem z bramą.
