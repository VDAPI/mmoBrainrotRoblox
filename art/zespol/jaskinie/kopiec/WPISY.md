# jaskinie.kopiec v1: wpisy dla sesji w kodzie

- **Pliki:** `build.py` (modele) + `gobkit.py` (wspólne funkcje z obozu goblinów) → `cave_warren_*_01.glb`; `places.py` +
  `layout.py <view.json>` → `place.json`; `light.json`; `paint.json` = kolory skał wspólnych (pole `paint` we wpisie: część
  `skala` / `ciemna` / `nalot` → kolor i materiał). W grze to zwykłe `Color` + `Material` na kopii, bez nowych siatek.
- **Zastępuje buildy** (`CaveDress/Warren.luau`): JunkGate, JunkShack_1–5, VillageCauldron, VillageLadders, Diggings,
  DiggingsWebs, ChiefShaft, ChoppingStump, ScrapThrone, SpiderPit, RoomTorch_5. **Zostają:** JunkDoorway (wyjście), OreVeins.
- **Do przeniesienia z ChiefShaft:** sekretna skrzynka z mroźnymi amuletami (W21, laki.md 3.5) nie ma nowego modelu;
  klocki skrzynki zostawić przy szybie albo dorobić.
- **Życie** (Kit.life: nietoperze, para nad kotłem, mgła, pająki, krople) zostaje z kodu; para nad kotłem: (-53.6, 9, 71),
  ogień: `cauldron` (0, -1, 2) i dwa kosze przy tronie (±7, -5, 4) w osiach modelu.
- **Stan kontroli:** `cavespots --check` 0 bad, pełne `lune run tests/run.luau` przechodzi. Skały wspólne nie są w tym commicie.
- **Teren** (`CaveShapes.byMap.meadows_burrow`, zrobione na tej gałęzi): 3 wysokie wnęki za chatkami, rusztowaniem i tronem
  (`niche` + `chimney`) i 4 wydeptane ścieżki (`paint` Mud). Test `cave` przechodzi. Wnęki przesuwają część miejsc rud
  (losowanie po ścianach): pozycje w `place.json` liczone już po zmianie. Eksport wiki aktualny (`wikidump --check`); do odświeżenia zostaje obraz
  minimapy tej jaskini (ścieżki).
- **Światło** (`light.json` → `Data/Maps` lighting, `MapLooks` kolory terenu): chłodniejsze i ciemniejsze tło, ziemia
  zamiast oliwkowej zieleni; granice testu zachowane. 21 lamp, maks. 5 na salę, zasięg do 40.
- **Kolizje:** modele przy ścianach „Hull” / „Box” na częściach `belki`, `deski*`, `beczka`, `metal`, `ziemia*`, skałach; bez
  kolizji: wszystko powyżej 14 st. (`rope_bridge`, `hang_rail`, `roots_*`, `web_*`, `cocoons`, `cage`), płaskie (`boards`,
  `track_24`, `bones`, `rubble`), pajęczyny, szmaty, liny, Neon. Drabin nie da się użyć (ozdoba): część bez kolizji.
- **Przezroczystość:** część `*_plotno__SmoothPlastic` (pajęczyna) = Transparency 0,66, bez cienia. Import 3D jej nie przenosi.
- **Ramy przejść** (`beam_arch`): przejścia w terenie są kręte, więc rama obejmuje i prostą trasę, i prawdziwy wylot (część
  szersza ×1,2–1,5). Wylot kopalni do wioski nie ma ramy (rudy po obu stronach): stoją tam dwie lampy.
- **Ryzyka:** liczba MeshPartów (ok. 10–20 kolorów na model, 840 kopii w całej jaskini): chatki warto rysować tylko z sali 2 i
  sąsiednich (StreamingEnabled); chłodny kolor `Ground` zmienia też ściany tuneli.
