# Wpisy do plików wspólnych: postac.swiatlo_ogniki v5

## docs/DECYZJE.md
- 2026-12-22 postac światła v2 (krytyk 3,6: „krople żelu”): świecące bryły bez Glass, z przezroczystych warstw Neon;
  poświaty (`halos`) = BillboardGui w grze, kwadrat przodem do kamery w podglądzie, bez cząsteczek. Jedyne PointLight
  siedzi w ogniku (`light.on`), nigdy w środku postaci. Ogony (`tails`, do 2) z małym LightEmission, żeby było je widać na bieli.
- 2026-12-23 postac światła v3 (krytyk 3,8): bez przezroczystej kuli wokół rdzenia (skorupka), ciemny brzeg to poświata za
  płomieniem; w podglądzie ogon = kwadraty `trailStreak`. Limit „5 brył” = 5 unoszących się rzeczy, Neon ≤ 15 części na
  gracza. Pole `flame` bryły: miejsce PointLight i iskier (latarnia 0,59 studa pod hakiem).
- 2026-12-23 postac światła v4 (krytyk 3,8): płomień ognika jaśniejszy od tła, 12 części Neon; wstążka znika, gdy bryła leci
  wzdłuż osi kamery (`LightMotion.across`). Latarnia: przesunięcie ku ciału najwyżej 0,15 studa i pochył 8 stopni
  (`inward`, `inwardTilt`): z 0,25 / 12 Pielgrzym i Tropiciel dotykali latarni w biegu na skos w lewo i w tył.
  Garderoba ze światłem patrzy 0,5 studa niżej.
- 2026-12-23 postac światła v5 (krytyk: „łokieć” w biegu): oś ognika = wypadkowa orbity i biegu (`reach`, `lift` w
  `LightMotion.axis`), wstążka w tej samej osi (bieg i postój do ok. 10–15 stopni), przy załamaniu od 25 stopni gaśnie. Rusza i hamuje
  miękko (`LightMotion.settle`). Widziany od końca z wysokości postaci płomień wstaje (`RISE`), stąd oś zależy od kamery widza.

## docs/SESJE.md (pod „światła przy postaci”)
- v2 „Błędnych Ogników”: rdzeń i płomień z Neon, 3 poświaty, 2 ogony, błysk (rdzeń ×1,5, poświata ×1,9, język `flame`).
  Podgląd: `LightMotion.streak` (v3), `LightMotion.halo`. Pliki: `CosmeticLights`, `LightMotion`,
  `LightLook`, `CosmeticLook.addTail`, `CosmeticFxController`, `PreviewFx`, `tools/postac/swiatla/`, `cosmeticlights.spec`.
- v3: 9 części Neon (było 12), 4 poświaty, `lean` 48–52, ogon zaczyna się w płomieniu (`Tail.up`), światło 0,7 / 6,5, `LightLook.source` + `flame`, garderoba z
  założonym światłem z 12,1 studa (było 11), wpis latarni `{ -2.2, 2.45, 1.2 }`, `yaw = -15`. Test `LightLook.glow` w Lune.
- v4: kształt płonącej kropli, 3 poświaty (było 4), fazy i wysokości ogników, krótsze ogony (2,3 / 2,6), `LightLook.fadeTail`,
  `LIGHT_LOOK_AT` w `Wardrobe`, id świateł w DODATKI. Narzędzia: `render.py --bg`, `zwis.luau` + `odstepy.py` (odstęp
  latarni od strojów na ruchu z gry; najmniej 0,13 studa na 19 strojach).
- v5: `LightMotion.axis/tip/rope/straight/show/settle/upright`, `lean` i `tailShown` usunięte, `Halo.upright` (język błysku
  tylko przy stojącym płomieniu), łagodniejsze zejście górnego ognika przed twarzą, faza środkowego 0,75. `pozy.luau` bierze bieg `VX,VZ` i oko
  (`render.py --eye WIDOK`).

## docs/PROGRESS.md (w punkcie „Światła przy postaci”)
- Zamiast „jasność Neon i Glass w nocy, ogon `Trail`” wpisać: „bloom na Neon, poświaty BillboardGui i ich kolejność z
  przezroczystymi bryłami, ogony `Trail`, siła PointLight”.
