# jaskinie.kopiec v2: wpisy dla sesji w kodzie

- **Pliki:** `build.py` (modele) + `gobkit.py` (wspólne funkcje z obozu goblinów) → `cave_warren_*_01.glb`; kolejność:
  `build.py` → `layout.py <view.json>` (czyta `places.py`) → `anchors.py <view.json>` (liny kotwiące, dopisuje jeden model do
  `place.json`) → `cavespots --check`. `light.json`; pole `paint` we wpisie = kolory skał wspólnych (część `skala` / `ciemna` /
  `nalot` → kolor i materiał), w grze zwykłe `Color` + `Material` na kopii. Skały wspólne: v2, wiszące na najwyższym punkcie stropu.
- **Zastępuje buildy** (`CaveDress/Warren.luau`): JunkGate, JunkShack_1–5, VillageCauldron, VillageLadders, Diggings,
  DiggingsWebs, ChiefShaft, ChoppingStump, ScrapThrone, SpiderPit, RoomTorch_5. **Zostają:** JunkDoorway (wyjście), OreVeins.
- **Sekret (W21, laki.md 3.5):** nowy model `frost_chest` stoi przed szybem (228.5, -6.5); w grze podpiąć do niego to, co dziś
  wisi na klockach skrzynki w ChiefShaft.
- **Sieci sali 5:** `cave_warren_web_anchors_01` (jedna siatka) liczy się z terenu tej mapy: 218 lin, wszystkie końce w skale, 215 co
  najmniej 3 st. pod powierzchnią (3 trafiają w cienką skałę: 0,5–3 st.). Po zmianie terenu lub ustawienia sieci uruchomić `anchors.py`.
- **Życie** (Kit.life: nietoperze, para nad kotłem, mgła, pająki, krople) zostaje z kodu; para nad kotłem: (-53.6, 9, 71),
  ogień: `cauldron` (0, -1, 2) i dwa kosze przy tronie (±7, -5, 4) w osiach modelu.
- **Stan kontroli:** `cavespots --check` 0 bad, pełne `lune run tests/run.luau` przechodzi. Skały wspólne nie są w tym commicie.
- **Teren** (`CaveShapes.byMap.meadows_burrow`, zrobione na tej gałęzi): 3 wysokie wnęki za chatkami, rusztowaniem i tronem
  (`niche` + `chimney`) i 4 wydeptane ścieżki (`paint` Mud). Test `cave` przechodzi. Wnęki przesuwają część miejsc rud
  (losowanie po ścianach): pozycje w `place.json` liczone już po zmianie. Eksport wiki aktualny (`wikidump --check`); do odświeżenia zostaje obraz
  minimapy tej jaskini (ścieżki).
- **Światło** (`light.json` → `Data/Maps` lighting, `MapLooks` kolory terenu): chłodne, ciemne tło; granice testu zachowane.
  Limonkowe lampy mają zasięg 20 (stała `JAR_REACH`), ciepłe ognie 24–40. Maks. 5 lamp na salę.
- **Kolizje:** modele przy ścianach „Hull” / „Box” na częściach `belki`, `deski*`, `beczka`, `metal`, `ziemia*`, skałach; bez
  kolizji: wszystko powyżej 14 st. (`rope_bridge`, `hang_rail`, `roots_*`, `web_*`, `cocoons`, `cage`), płaskie (`boards`,
  `track_24`, `bones`, `rubble`), pajęczyny, szmaty, liny, Neon. Drabin nie da się użyć (ozdoba): część bez kolizji.
- **Przezroczystość:** część `*_plotno__SmoothPlastic` (pajęczyna) = Transparency 0,66, bez cienia. Import 3D jej nie przenosi.
- **Ramy przejść** (`beam_arch`): przejścia w terenie są kręte, więc rama obejmuje i prostą trasę, i prawdziwy wylot (część
  szersza ×1,2–1,5). Wylot kopalni do wioski nie ma ramy (rudy po obu stronach): stoją tam dwie lampy.
- **Części:** bliskie kolory scalone (`FOLD` w `build.py`): 490 siatek w całej jaskini (v1: 840), 135 059 trójkątów. Najwięcej: dwie
  chatki po 10, kocioł, tron i brama po 9, reszta 2–7.
- **Ryzyka:** chłodny kolor `Ground` zmienia też ściany tuneli.
