# Wpisy do plików wspólnych (bossy.efekty)

## docs/DECYZJE.md
- (bossy.efekty) Własny efekt ataku bossa to pole `fx` w `Data/BossMotions` (albo `events` dla ciosów skryptu: `fury`,
  `flightBreath`, `landing`); rysuje go `client/Vfx/BossFx`, a wspólne ładowanie, pociski, pierścienie i odłamki skał są
  wtedy wyłączone. Przed ciosem unikalnym ubrany jest tylko brzeg strefy; telegraf i bezpieczny krąg zostają czyste.
- (bossy.efekty) Szał (`a = "fury"`) ma pierwszy raz obraz, dźwięk ataku i wstrząs u każdego gracza w pobliżu.
- (bossy.efekty) Budżet w `BossFx.LIMITS`, sprzątanie `BossFx.MAX_AFTER` = 3 s; pilnuje `tests/bossfx.spec.luau`.

## docs/SESJE.md
- bossy.efekty: 12 efektów (`src/client/Vfx/BossFx.luau`), `SgKit.brush`, pola w `Data/BossMotions`, podpięcie w
  `CombatFxController`, scena i podgląd `tools/vfx/bossfx/` (stage, dump, render), test `tests/bossfx.spec.luau`.

## docs/JAK-DODAC.md
- **Własny efekt ataku bossa**: funkcja `{ wind?, blow }` w `BossFx.pieces`, nazwa w `Data/BossMotions` (`fx` ataku albo
  `events`), wpis w `EVENTS` w `tests/bossfx.spec.luau`; podgląd: `tools/vfx/bossfx/dump.luau`, potem `render.py`.
