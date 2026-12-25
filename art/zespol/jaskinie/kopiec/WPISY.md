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

## Poprawa po zrzutach z gry (2026-12-24, `vgra_2..5.jpg`)
- **Sala 4:** tron (329°, skala 1,7 × 1,6 × 1,45) w szerszej wnęce (`niche` 162.3/-20.6 r 10 + `chimney` 156.6/-17.2 r 16; wszystkie 10
  żył rudy bez zmian, sprawdzone `cavespots --check`: poszerzenie w lewo przerzuca żyły, w prawo nie). Dwa światła nad misami ognia zamiast jednego
  na środku. Nowe modele: `banner` (wygięty maszt z płachtą wzdłuż masztu, bez poprzeczki; lewy 183.5/-43.2, prawy przy wejściu do
  szybu 215/-4, płachta bez kolizji) i `hide_rug` (skóry, 0,35 st., `fine`). Stare proporce z poprzeczką zdjęte z modelu tronu. Po prawej
  gniazdo strażnika 1,3, na środku ściany korzenie i łup.
- **Korzenie** (`roots_hang`, wszystkie sale): wspólna gruda ziemi widoczna 2–3 st. pod stropem, korzenie wychodzą z niej.
- **Rama przejścia** (`beam_arch`): górne bryły ziemi po bokach zdjęte (wisiały przy ścianie), dolne cofnięte. `rock:hang_02` w sali 3: 2,6 st. głębiej.
- **Biały środek sieci w sali 5** dawało światło pomocnicze podglądu (`fills`, tylko render), nie lampa gry; w danych gry nic do ściemnienia.
- **Sala 3:** rusztowanie 1,65 × 1,4 × 1,5, większe żyły, dwa ciepłe światła zamiast ciepłego i zielonego.
- **Sala 2:** drugie gniazdo (122°) ma własne światło. Liny mostu: ze słupków na końcach odciągi w strop.
- **Sala 5:** kilofy (kształt T) usunięte z kokonów; reszta bez zmian. Łopata zamiast jednego kilofa w `pit_props`.
- **Wiszące:** `UP` w `layout.py`: skały 4,6, korzenie 2,0, kokony i klatki 1,9 st. nad najwyższym punktem stropu.
- **Nazwy:** trzy siatki `pajeczyna__SmoothPlastic` są teraz `pajeczyna__Fabric` (gra i tak daje im Fabric); `build.py` pilnuje 50 znaków.
- **`lod: fine`** (lista `FINE` w `layout.py`): płaskie, małe i wiszące bez kolizji. Budżet: 436 siatek, 331 bez `fine`, 59 948 trójkątów unikalnych.
- **Do zrobienia przez scalającego:** import paczki `cave_pack_warren_01.glb` od nowa; obraz minimapy (przeniesiona wnęka; eksport wiki `--check` aktualny).

## Druga strona sal (R09, gałąź `kopiec-r09`)
- **Sala 1, wyjście:** nowy model `palisade` w osi portalu wyjścia (-284.85, 0; obrót 90): brama 22 × 18,4 st. w świetle z koroną szefa na szyldzie,
  ostrokół od ściany do ściany, budka strażnika na palach, kosz ognia i beczka. Dwa ciepłe światła. Zastępuje klocki generatora `JunkDoorway` (dopisane do listy w
  `cave_models.py`) i słoik `jar_post`.
- **Sala 4, wejście:** nowy model `court_stand` (trybuna dworu: trzy rzędy ław po łuku, sztandary z koroną, tarcze, bęben) po obu stronach bramy: 159° i 232°,
  każda z jednym światłem. Rama przejścia (`beam_arch`) stoi teraz przy samym wylocie, oba słupy na wierzchu. Zdjęte: skała 160° i stos łupu 256°.
- **Światła sali 4** nadal pięć: dwa z kołowrotu w szybie przeszły na trybuny.
- **Oszczędności:** `column_02`, `buttress_02`, `spikes_02`, `hang_02` zamienione na bliźniaki, których ta jaskinia i tak używa; zdjęta skała 130° w sali 1 i 40°
  w sali 5; `anchors.py`: dwie nitki przy końcu liny zamiast trzech (3552 trójkąty).
- **`cavespots --check`** zgłasza 3 razy „bad”: pudełko obwiedni łukowych trybun i prosta linia korytarza obok krętego wylotu. Kolizja ręczna (`BOXES`)
  zostawia rdzeń wolny, test dróg przechodzi.
- **Budżet:** 439 siatek, 334 bez `fine`, 59 971 trójkątów unikalnych. **Do importu od nowa:** `cave_pack_warren_01.glb`.

### Poprawka po krytyku (R09)
- **Trybuny (sala 4)** rozdzielone: `court_stand` to już tylko ławy, barierka i maszty z latarniami; barwy to osobne modele w tym samym miejscu i skali:
  `court_trio` (prawa, 232°: trzy sztandary, cztery tarcze) i `court_wide` (lewa, 159°: jeden szeroki sztandar z wielką koroną, bęben, dwie tarcze). Skrajne sztandary, które ucinała skała, zniknęły.
  Sztandary mają tylko przód (za nimi skała), bez wpisu w `BOTH_SIDES`.
- **Sala 1**: korzeń ze sklepienia (-262, -14) przesunięty na (-258, -33), nad gołą ścianę obok wieży; nie wchodzi już w jej dach.
- **Budżet:** 439 siatek, 334 bez `fine`, 59 859 trójkątów unikalnych. **Do importu od nowa:** `cave_pack_warren_01.glb`.
