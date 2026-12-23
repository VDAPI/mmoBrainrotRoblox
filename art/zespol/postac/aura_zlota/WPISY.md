# Wpisy do plików wspólnych: postac.aura_zlota v2

## Wgranie tekstur (właściciel albo operator-studio)
1. Wgraj `art/vfx/foil.png` (1024, flipbook 8×8) i `art/vfx/foil_one.png` (256) według `docs/ANIMACJE.md` §8 „Wgranie”.
2. ID wpisz w `src/shared/Data/VfxTextures.luau`, wiersze `foil` i `foilOne` (`id = "rbxassetid://…"`). `stand` może zostać.
Do tego czasu w obu miejscach rysuje się `iceShard` w złocie (płatek bez obrotu, cały jaśnieje do połowy błysku).

## Ikona
`art/zespol/postac/aura_zlota/aura_gold.png` → folder właściciela `tylko_2d/kosmetyki`, potem `import_ui.py --only kosmetyki`
i wgranie atlasu `shop` (stara ikona pokazuje jeszcze gwiazdki). Ikonę rysuje `make_cosmetic_icons.icon_foil` (aury z `turns`).

## Zmienione pliki poza `CosmeticStyles`
- `Data/Cosmetics.luau`: `aura_gold` kolor #FFD86A → #E3BE64. #D9B25A z briefu leży za blisko `aura_gladiator` (#D9A441, test
  wymaga odstępu 40); cienie płatka ściągają #E3BE64 do starego złota. Potem `wiki/src/data/cosmetics.json` (wikidump).
- `Data/VfxTextures.luau`, `Util/CosmeticLook.luau`, `Vfx/PreviewFx.luau`, `Logic/PreviewFxPlan.luau`.

## docs/DECYZJE.md
- 2026-12-23 postac Złota Aura: płatki folii zamiast brokatu. Tekstura `foil` jest malowana własnym kolorem (`VfxTextures.painted`),
  barwi ją tylko kolor błysku; błysk jest w klatkach, na 1-2 fałdach (≤ 1/4 powierzchni, 0,16-0,21 s), a nie na całym płatku.
  4 pół-obroty na życie cząsteczki (`oneShot`); garderoba (`foilOne`) przygasa między błyskami (`PAINTED_REST`), zapas
  `iceShard` jaśnieje do połowy (`PLAIN_FLASH`).
  Nowe pola warstwy: `shift, hold, vary, turns, influence, keep, even`; światło aury `feet` = przy ziemi.
- `ParticleEmitter.Drag` = spadek prędkości o połowę: podgląd liczy teraz tak samo (dotyczy też aur z `drag`).

## docs/PROGRESS.md
- Złota Aura: czeka na wgranie `foil.png`, `foil_one.png` i ikony; w Studio niesprawdzona.
- Poświaty na ziemi wszystkich aur (`CosmeticStyles.FEET` = -2,85) wiszą ok. 0,3 studa nad podeszwami ciała B (-3,22).
