# Wpisy do plików wspólnych: postac.swiatlo_ogniki v2

## docs/DECYZJE.md
- 2026-12-22 postac światła v2 (krytyk 3,6: „krople żelu”): świecące bryły bez Glass, z przezroczystych warstw Neon;
  poświaty (`halos`) = BillboardGui w grze, kwadrat przodem do kamery w podglądzie, bez cząsteczek. Jedyne PointLight
  siedzi w ogniku (`light.on`), nigdy w środku postaci. Ogony (`tails`, do 2) z małym LightEmission, żeby było je widać na bieli.

## docs/SESJE.md (pod „światła przy postaci”)
- v2 „Błędnych Ogników”: rdzeń i płomień z Neon, 3 poświaty, 2 ogony, błysk (rdzeń ×1,5, poświata ×1,9, język `flame`).
  Podgląd: `LightMotion.shred` (strzępy zamiast wstążki), `LightMotion.halo`. Pliki: `CosmeticLights`, `LightMotion`,
  `LightLook`, `CosmeticLook.addTail`, `CosmeticFxController`, `PreviewFx`, `tools/postac/swiatla/`, `cosmeticlights.spec`.

## docs/PROGRESS.md (w punkcie „Światła przy postaci”)
- Zamiast „jasność Neon i Glass w nocy, ogon `Trail`” wpisać: „bloom na Neon, poświaty BillboardGui i ich kolejność z
  przezroczystymi bryłami, ogony `Trail`, siła PointLight”.
