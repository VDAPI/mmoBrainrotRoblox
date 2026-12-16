# WPISY hud R02 efekty (fala 3, pakiet 13) dla dyrektor-tech

## Nowe API
- Atrybut modelu **`EffectFrom`** (serwer, `StatusEffectService` publikuje razem z `Effects`/`EffectSources`):
  `"kind:startedAt:src,src;..."`, posortowane po rodzaju; `startedAt` = czas (re)nałożenia wpisu, który kończy się
  najpóźniej (czas serwera, 0,1 s), źródła = klucze `p<userId>` / `env` aktywnych wpisów rodzaju, max
  `EffectStack.FROM_MAX` (4). Kodek: `EffectStack.encodeFrom(list: {Origin}, now)` / `decodeFrom(raw)`.
  `EffectSources` bez zmian (aury dalej czytają stary format).
- `Logic/EffectRow` (czysty): `KINDS` (glif zapasowy bez emoji, `good`, `lasting`, `count`), `order(list, target?)`
  (złe najpierw, na celu moje złe przed cudzymi, najkrótszy czas pierwszy, liczniki na końcu), `fit(ordered, opts)`
  (`width`, `bad`, `good`, `gap`, `chip`, `foldGood`, `target`, `max` → `shown/sizes/rest/good/width`), `wipe`,
  `seconds` (tylko ostatnie 10 s, całe), `flashing` (3 s), `stacks`, `mine`, długie: `longOrder`, `longRing`,
  `longTime`, `LONG_SOON`.
- `Hud/EffectIcons` nowe propsy (stare działają): `Good` (bok dobrej ikony), `Width` (szerokość rzędu, wygrywa z `Max`),
  `Target` (moje złe duże z bursztynową kreską, cudze małe przygaszone), `FoldGood` (telefon: licznik dobrych „7 ▲”,
  stuknięcie = lista), `ListUp` (lista nad rzędem). Rząd ma wysokość ikony (sekundy na ikonie, nie pod nią).
  Pula 12 ikon budowana raz, zegar 0,25 s ustawia prymitywy (bez przebudowy ForValues).
- Nowy `Hud/LongBuffs(scope, { Size, LayoutOrder }) -> (medalion, shown)`; usunięte `Hud/BlessingBadge`
  i `Hud/BlessingIcon` (jedyne wywołania były w `EffectsRow`; `BlessingBadge.statLine/describe` przeniesione do
  LongBuffs jako lokalne).
- `Hud/EffectsRow`: jeden korzeń o rozmiarze strefy `effects` (PC 300×34, telefon 220×52), `HudSlots.bind("effects")`.
  PC: medalion 30, herb gildii 18, złe 30, dobre 24; telefon: 36 / 30 / 36 / 30.
- `Hud/TargetFrame`: rzędy efektów celu z `Target = true` (konsola 28/22 w 196 px, tablet 26/22 w szerokości miejsca,
  telefon 30/24 w `PHONE_EFFECTS.w`, w ramce pod paskiem bossa 20/20 jak dotąd z `TargetHud.insideIcons`).

## Testy
- `tests/effectstack.spec`: `EffectFrom` (kodek, limit), `EffectRow` (klucze pl/en każdego rodzaju, brak emoji, order,
  fit z limitem i składaniem dobrych, sekundy/wycinek/stosy, kapsuła). `glyphs.spec` przechodzi (nowe glify).
- `tests/hudzones.spec` „takes its numbers from today's code”: dwie przypięte linie starego `EffectIcons`
  (`size * 8 + 28`, `below`) zamienione na nowy kontrakt (rząd = wysokość ikony, szerokość z miejsca). Liczby
  `HudZones` bez zmian.
- `tests/TextScan.luau`: `BlessingBadge`, `BlessingIcon` → `LongBuffs` w liście plików HUD.
- `tests/phonehud.spec`: przypięte linie rzędu celu na telefonie → `Size = PHONE_ICON`, `Width = PHONE_EFFECTS.w`;
  rząd = szerokość miejsca, wysokość 30 + plakietka 5 (≤ 36, 4 px nad linią rzucania jak dotąd).
- `tests/textargs.spec`: `EffectIcons` wypada z listy plików z `format.decimal` (sekundy tylko całe).

## Localization
- Dopisane (blok `-- HUD R02 efekty`): `hud.fx.sec/min/from/fromYou/you/fromWorld/goodCount/listGood/listMore/
  longMin/longSec`.

## Data/UiArtSheets
- Bez zmian: ramki `hudframes/buff` i `hudframes/debuff` czytane przez `UiArt.regionArt`; bez id arkusza rysowane kodem
  (zielona zaokrąglona obręcz 2 px / czerwona 3 px ze ściętymi rogami).

## DECYZJE (propozycja)
- 2026-12-16 HUD R02 efekty: źródło efektu w osobnym atrybucie `EffectFrom` (start + kto nałożył), nie w
  `EffectSources` (aury czytają jego format); wycinek czasu liczony z `startedAt`, bez zmiany kodeka `Effects`.
- 2026-12-16 HUD R02 efekty: długie buffy (błogosławieństwo, eliksiry, premia powrotu) jako jeden złoty medalion
  z pierścieniem i minutami („24m”, „+N”), bez zegara mm:ss i pulsowania rozmiaru; BlessingBadge/BlessingIcon usunięte.
- 2026-12-16 HUD R02 efekty: rząd efektów: złe najpierw i większe, sekundy tylko w ostatnich 10 s, telefon: złe +
  licznik dobrych; na celu moje złe pierwsze z bursztynową kreską, cudze przygaszone. Glify zapasowe bez emoji.

## SESJE (propozycja)
- HUD R02 efekty: `Logic/EffectStack` (`EffectFrom`), `Logic/EffectRow` (nowy), `StatusEffectService` (publikacja
  `EffectFrom`), `Screens/Hud/{EffectIcons,EffectsRow,LongBuffs (nowy),TargetFrame}`, usunięte `BlessingBadge`,
  `BlessingIcon`; testy effectstack, hudzones, TextScan.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (wycinek przez CooldownDial na ikonach 20–36 px, ścięte rogi rysowane kodem, lista „+N”
  nad rzędem na PC, licznik dobrych na telefonie).
- Herb gildii (`GuildBadge`, poza pakietem) ma podpis 16 px pod ikoną: na PC w rzędzie 34 px dostaje bok 18, żeby się
  zmieścić; do przerysowania w pakiecie gildii (podpis na ikonie).
- Komentarz w `Controllers/ReturningController.luau:10` wskazuje `Hud/BlessingIcon` (teraz `Hud/LongBuffs`).

## JAK-DODAC (propozycja hasła „efekt na ikonach HUD”)
- Nowy rodzaj efektu: wpis w `Logic/EffectRow.KINDS` (glif bez emoji, `good`, ewentualnie `lasting`/`count`), klucz
  `effect.<kind>` w pl i en, obrazek `efekty/effect_<kind>` (UiArt.effect). Test effectstack sprawdza klucze i glif.
