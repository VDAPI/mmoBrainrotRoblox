# postac.aura_cien v1: wpisy do plików wspólnych (wkleja dyrektor-tech)

Localization, Net, Config, ceny: bez zmian (to samo id `aura_shadow`, te same kolory w `Data/Cosmetics`).

## docs/DECYZJE.md
- **Wstęgi aur (2026-12-23)**: nowe pole `ribbons` w `Data/CosmeticStyles`: pasma pełznące po ziemi i owijające się do kolan.
  Jeden ruch w `Logic/RibbonMotion` dla świata (`Util/RibbonLook`: płaskie `Beam` bez tekstury), garderoby
  (`Vfx/PreviewRibbons`: drobne części, bo viewport nie rysuje `Beam`) i renderów (`tools/postac/aury`). Rusza
  `RibbonController`: 10 najbliższych postaci do 90 studów, 4 na telefonie i przy niskiej jakości.
- Aura Cienia (`aura_shadow`): trzy wstęgi #1E1430 z brzegiem #7A3AB0, zacisk co 4 s; bez dymu i wiru na postaci, bez światła.

## docs/JAK-DODAC.md: „aura ze wstęgami”
- W stylu aury w `Data/CosmeticStyles` pole `ribbons`: do 3 wstęg (`from`, `turn`, `outer`, `knee`), wspólne `inner`,
  `width`, `rim`, rytm `every` / `close` / `hold` / `open`, `creep`, kolory `core` / `edge` (1 albo 2). Test:
  `tests/ribbonmotion.spec`. Klatki: `tools/postac/aury/klatki.luau` → `render.py` → `plansza.py`.

## docs/MAPA-KODU.md
- Wstęgi aur: `Logic/RibbonMotion`, `Util/RibbonLook`, `Controllers/RibbonController`, `Vfx/PreviewRibbons`.

## Zależność od `zespol/postac/swiatla-v1`
- Nic z tamtej gałęzi nie jest potrzebne; osobne pliki, osobny kontroler. Wspólne pliki z małą zmianą: `CosmeticLook`
  (`applyAura`), `PreviewFx` (jedno wywołanie), `Wardrobe` (`RIBBON_ORBIT`), `CosmeticStyles`.
- Przy scaleniu garderoby: światło i ta aura naraz → kadr `RIBBON_ORBIT` (szerszy), ma być ustawiany po `LIGHT_ORBIT`.
- Limit PointLight: aura nie ma światła, więc nie zajmuje miejsca w `Logic/WornLights`.

## Do sprawdzenia przez operator-studio
- `Beam.ZOffset`: przyjęte „większe = bliżej kamery” (jak w `ParticleEmitter`; dokumentacja `Beam` nie mówi, w którą stronę).
  Jeśli wstęgi są całe fioletowe, zamienić znaki `OVER` / `UNDER` w `Util/RibbonLook`.
- Płaska `Beam`: przyjęte, że jej lico patrzy wzdłuż osi Y zaczepu (jak łuk cięcia w `Vfx/Library`).

## Ikona
- Ikona 2D aury (`tools/icons/make_cosmetic_icons.py`) rysuje same cząsteczki; trzeba dorysować wstęgi i wgrać nową.
