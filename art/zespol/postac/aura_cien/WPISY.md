# postac.aura_cien v2: wpisy do plików wspólnych (wkleja dyrektor-tech)

Localization, Net, Config, ceny: bez zmian (to samo id `aura_shadow`, te same kolory w `Data/Cosmetics`).

## docs/DECYZJE.md
- **Wstęgi aur (2026-12-23)**: nowe pole `ribbons` w `Data/CosmeticStyles`: pasma pełznące po ziemi i owijające się do kolan.
  Jeden ruch w `Logic/RibbonMotion` dla świata (`Util/RibbonLook`: płaskie `Beam`), garderoby (`Vfx/PreviewRibbons`:
  miękkie pociągnięcia z `glow`, bo viewport nie rysuje `Beam`) i renderów (`tools/postac/aury`). Rusza
  `RibbonController`: 10 najbliższych postaci do 90 studów, 4 na telefonie i przy niskiej jakości.
- Aura Cienia (`aura_shadow`): trzy wstęgi dymu #1E1430 z przerywanym zewnętrznym brzegiem #7A3AB0; zacisk co 4 s
  (zamyka 0,4 s, puszcza 2 s, średnica o 30% mniejsza). Wstęga = dwie połowy od środka, każda 2 `Beam` (dym, brzeg):
  razem 12 zamiast 30. Bez dymu i wiru na postaci, bez światła.
- Nowe tekstury `shadowBody` i `shadowRim` (512×128): z wgranych żadna nie ma postrzępionego końca ani brzegu z jednej
  strony (`trailSoft` to równe rozmycie, `trailStreak` włosowe kreski, `beamPoison` ma bąble, `beamHoly` równe pasy).
  Do wgrania rysuje się `trailSoft` (`stand`), szerzej, fiolet pod ciemnym.

## docs/ANIMACJE.md: tabela tekstur (§8)
- `shadowBody`, `shadowRim` | `shadow_body.png`, `shadow_rim.png` | smuga | połowa wstęgi aury: cała przy U = 0, w strzępach
  przy U = 1, dół obrazka = zewnętrzny brzeg

## Do wgrania (właściciel albo Studio MCP, `docs/ANIMACJE.md` §8 „Wgranie”)
1. `art/vfx/shadow_body.png` i `art/vfx/shadow_rim.png` (konto właściciela gry).
2. ID wpisać w `src/shared/Data/VfxTextures.luau`, wiersze `shadowBody` i `shadowRim`, pole `id`. Muszą być OBA:
   z jednym ID wstęgi liczą szerokość jak dla zapasu. Garderoba ich nie używa.

## docs/JAK-DODAC.md: „aura ze wstęgami”
- W stylu aury w `Data/CosmeticStyles` pole `ribbons`: do 3 wstęg (`from`, `turn`, `outer`, `knee`), wspólne `inner`,
  `shut`, `width`, `rim`, rytm `every` / `close` / `hold` / `open`, `creep`, kolory `core` / `edge` (1 albo 2). Test:
  `tests/ribbonmotion.spec`. Klatki: `tools/postac/aury/klatki.luau` → `render.py` → `plansza_wstegi.py`.

## docs/MAPA-KODU.md
- Wstęgi aur: `Logic/RibbonMotion`, `Util/RibbonLook`, `Controllers/RibbonController`, `Vfx/PreviewRibbons`.

## Zależność od `zespol/postac/swiatla-v1`
- Nic z tamtej gałęzi nie jest potrzebne; osobne pliki, osobny kontroler. Wspólne pliki z małą zmianą: `CosmeticLook`
  (`applyAura`), `PreviewFx` (jedno wywołanie), `Wardrobe` (`RIBBON_ORBIT`), `CosmeticStyles`, `VfxTextures`.
- Przy scaleniu garderoby: światło i ta aura naraz → kadr `RIBBON_ORBIT` (szerszy), ma być ustawiany po `LIGHT_ORBIT`.
- Limit PointLight: aura nie ma światła, więc nie zajmuje miejsca w `Logic/WornLights`.

## Do sprawdzenia przez operator-studio
- Fioletowy brzeg ma być na zewnątrz (dalej od nóg). Jeśli jest od strony nóg: `SIDE = -1` w `Util/RibbonLook`.
- `Beam.ZOffset`: przyjęte „większe = bliżej kamery”. Jeśli brzeg znika pod dymem, zamienić `OVER` / `UNDER`.
- Płaska `Beam`: przyjęte, że jej lico patrzy wzdłuż osi Y zaczepu (jak łuk cięcia w `Vfx/Library`).

## Ikona
- Ikona 2D aury (`tools/icons/make_cosmetic_icons.py`) rysuje same cząsteczki; trzeba dorysować wstęgi i wgrać nową.
