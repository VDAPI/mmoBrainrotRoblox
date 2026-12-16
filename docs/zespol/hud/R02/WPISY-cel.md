# WPISY hud cel (fala 2) dla dyrektor-tech i pakietów fal 3–4

Gałąź `zespol/hud/cel-r02`. Definitions, Config, UiArtSheets: bez zmian.

## Pliki wspólne (dopisane w gałęzi)
- `Localization/pl.luau`, `en.luau`: blok `-- HUD R02 cel` na końcu (rangi ramki, „maks. Lv”, „osłania”, zegar szału
  i furii, „osłona ×N”, limit, pasek telefonu, „PRZERWIJ”, „{time} s”, „Zaklęcie”, `hud.layout.el.bossBar`).
- `Logic/HudLayout.luau`: **dopisane** id `bossBar` (`zone = "bossBar"`, `phone = "bossBar"`) zaraz po `castBar`;
  `tests/hudlayout.spec` liczy 34 elementy (było 33). Przy scalaniu z innymi pakietami fali, które dopisują id,
  zsumować liczbę.
- Testy czytające kod, poprawione pod nowy TargetFrame/ChannelBar: `tests/hudzones.spec` (literały TargetFrame:
  miejsce ze stref zamiast 420×92 i paddingu), `tests/phonehud.spec` (ikony efektów pod paskiem bossa na wierszu
  czaru, `TargetHud.insideIcons`), `tests/textargs.spec` (przecinek dziesiętny: `CastLine` zamiast `ChannelBar`),
  `tests/TextScan.luau` (właściciele HUD: `CastLine`, `BossBar`, `Medallion`). Nowy `tests/targethud.spec`.

## Nowe API (dla pakietów efekty, telefon, ikony)
- `Logic/TargetHud` (czysty): `frame(w, h)` wiersze ramki (medalion, nazwa, pasek, czar; niska ramka < 50),
  `bossBar(w, h)`, `rank(variant, player, hostile, locked)`, `tagKey(rank)`, `far(d)` (FAR = rangedRange + tolerancja),
  `phaseMarks`, `clock(boss, now)` (enrage → fury → pulse), `warn(s)`, `castShare(cast, now)`, `insideIcons`.
- `Components/CastLine` `{ Cast: StateObject<Cast?>, Now?, Position, Size, ZIndex, Visible, TextSize }`, Cast =
  `{ name, kind = "avoid"|"channel"|"plain", start, seconds }` albo `{ name, kind = "channel", endsAt, need, done }`
  (czas serwera); własny Heartbeat tylko, gdy czar trwa.
- `Components/ChannelBar`: to samo API + opcjonalny `Boss` (nazwa zaklęcia z `BossCast.nameKeys`); rysuje CastLine.
- `Components/Medallion` `{ Size, Ring, Thickness?, Key?, Glyph, Level?, Gem?, Glow? }` (pakiet grupa/efekty mogą
  użyć dla portretów).
- `Components/BossBar` `{ Boss, Cast, Compact, Position, Size }` (DungeonController; bind „bossBar”).
- `Vfx/BossCastBar.castOf(model)` → bieżący czar modelu dla HUD (czas serwera); nad głową już tylko cienka kreska bez
  nazwy (pytanie 13).

## Odstępstwo od planu (do DECYZJE)
- Atrybuty modelu `CastName/CastEndsAt/CastKind` NIE dodane: klient już dostaje każdy czar w zdarzeniu „tele”
  (CombatFx), więc `BossCastBar` zapamiętuje go per rzucający (bez dodatkowej replikacji, działa dla bossa lochu,
  bossa świata i Elity II). Kanał do przerwania dalej z gałęzi stanu (`boss.channel`, `worldBoss.channel`).
- Herby potworów: brak komórek w atlasie; medalion pokazuje portret bossa (`bossowie/boss_<id>`), herb klasy gracza
  (`klasy/emblem`) albo pierwszą literę nazwy (kremowa, Display). Propozycja dla `ikony`/F0c-2: komórki
  `hudicons/crest_<family>` (animal, humanoid, undead, beast, elemental, dragon) z `cel.js`, wtedy `Medallion.Key`.

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 cel: ramka celu jednego kształtu w rozmiarze strefy (konsola 300×66, niska 280×38 pod paskiem
  bossa, tablet 420×92, telefon 220×92): medalion z obręczą w kolorze rangi, plakietka rangi, odległość tylko poza
  zasięgiem (> rangedRange + tolerancja), pasek czaru celu pod paskiem życia; PC: menu gracza też prawym klikiem.
- 2026-12-15 HUD R02 cel: pasek bossa 612×96 = medalion bossa, płyta z rombami progów faz na pasku życia, zegar
  szału → furia (×N, sekundy do impulsu), „osłona ×N”, linia czaru (kanał wygrywa), twardy limit pod zegarem
  (najechanie albo < 3 min); serwer publikuje `enrageAt`, `furyPulses`, `nextFury`, `shieldAdds`.
- 2026-12-15 HUD R02 cel (P13): czar bossa i celu w HUD, nad głową cienka kreska bez nazwy; stan czaru po stronie
  klienta (`BossCastBar.castOf`) zamiast atrybutów modelu.

## SESJE (propozycja)
- HUD R02 cel: `Screens/Hud/TargetFrame`, nowe `Components/BossBar`, `CastLine`, `Medallion`, `ChannelBar`
  (przez CastLine), `Controllers/DungeonController` (BossBar, model bossa, bind), `Vfx/BossCastBar` (castOf, kreska),
  `Hud/WorldBossPanel` (rama bossa, nazwa zaklęcia), `Services/DungeonService.publish` (+4 pola), `Logic/TargetHud`,
  `Logic/HudLayout` (+bossBar); testy targethud (nowy), hudlayout, hudzones, phonehud, textargs, TextScan.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (ramka celu w konsoli i pod paskiem bossa, pasek bossa, kreska czaru nad głową, pas
  telefonu). Herby potworów czekają na komórki atlasu (litera jako zapas). Kanał bossa świata w ramce celu nie jest
  pokazywany (jest w panelu bossa świata).
