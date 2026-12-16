# WPISY hud komunikaty (fala 2, pakiet 12) dla dyrektor-tech

Gałąź `zespol/hud/komunikaty-r02`. Net/Definitions, Config, UiArtSheets: bez zmian. Hud/init: bez zmian
(AreaBanner zostaje zamontowany jako pusty folder).

## Pliki poza listą pakietu (świadomie, małe)
- `Controllers/LootController.luau` (nikt go nie ma w R02): `openReveal` woła `Notify.card(LegendReveal.card(...))`
  (karta z „Odsłoń ›” i „Załóż”), pętla toastów „+N <nazwa>” usunięta (łup idzie do kroniki w LootComfortController).
- Testy czytające kod: `tests/textargs.spec` (AreaBanner area.label → ZoneBanner hud.entry.levels), `tests/textcaps.spec`
  (usunięty przypadek `paths.toast.pointSoon`: klucz nie ma już wywołania), `tests/noticequeue.spec` (szew łupu).
- Nieużywane teraz klucze (zostawione, do sprzątania): `toast.levelUp`, `paths.toast.point(s)(Soon)`,
  `skills.toast.points`, `area.label` (minimapa dalej go używa), `ach.toast.title/cosmetic/shards/gold`
  (używa AchievementController do `reward`, wstęga go już nie rysuje).

## Localization (dopisane, blok `-- HUD R02 komunikaty` na końcu pl/en)
`hud.levelUp.medal/title/line/stats/path/skills`, `hud.entry.levels`, `hud.entry.zone.green/yellow/red`,
`hud.legend.reveal`, `hud.legend.meta`.

## Nowe API
- `Logic/NoticeQueue`: klasa `levelUp` (rodzaj banner, przed `banner` w drabinie, pilna, bez czekania w walce),
  `SECONDS.levelUp = 3.5`, `SECONDS.entry = 3.5`, ton `entry` (pilny jak zone/area).
- `Logic/TopBand`: `TOAST_WIDTH 440` (było 520), `TOAST_MIN 180`, `BANNER 760×56`, `BANNER_BIG 840×72`,
  `LEVEL_UP {380,140, phone 44}`, `ENTRY {520,66, chip 34}`, `RIBBON 360×64`, `BANNERS.achievement` 64 wysokości,
  `FEED {w 300, line 22, lines 2, seconds 3}`, `lootFeed(device, w, h) -> Rect?` (tylko PC, nad najwyższą kartą).
- `Components/Toast.widthOf(text, info?)` (pigułka szeroka jak linia); `Announcement.plain(text) -> (line, global)`.
- `Screens/Hud/LevelUpBanner`: `push(Gains)`, `build(Gains)`; `Gains = { level, stats, path, skills, pathDot }`.
- `Screens/LegendReveal.card(item, titleKey?, reveal, equip) -> Notify.Card`.
- `AchievementToast.SIZE` = `TopBand.RIBBON` (PC i dotyk).

## HudLayout / HudSlots
Komunikaty nie są elementami układu gracza: stawia je UI/Notify w pasie (pas pod celem, róg kart, strefa M). Dlatego
bez `HudSlots.bind` i bez nowych id w SPECS. Kronika łupu stoi w warstwie HUD nad kartą (bez id). Propozycja dla
uklad-2: id `lootFeed` (zone `card`, only `pc`), jeśli gracz ma ją przesuwać.

## DECYZJE (propozycja)
- 2026-12-15 HUD R02 komunikaty: cztery głośności. Poziom w górę = jedna fanfara (medal 80, promienie, wstęga, żetony
  nagród; telefon linia 44) zamiast 3 toastów, klasa `levelUp` przed banerami; toast = pigułka z ikoną rodzaju
  (✓ ! ✕ i rysowane), szerokość wg tekstu ≤ 440; ogłoszenie = wstęga z medalionem (emoji z tekstu serwera ucięte).
- 2026-12-15 HUD R02 komunikaty: jeden baner wejścia (nazwa bez ramki z obrysem i cieniem, „Lv a–b”, żeton strefy;
  sama zmiana strefy = sam żeton); osiągnięcie = wstęga 360×64 bez linii nagród (nagrody w oknie); karta legendy
  z oddychającym rantem, połyskiem, „Odsłoń ›” i „Załóż”; łup do cichej kroniki nad kartą (PC), dotyk: 1 toast.

## SESJE (propozycja)
- HUD R02 komunikaty: `Logic/NoticeQueue` (levelUp, entry), `Logic/TopBand` (rozmiary, lootFeed), `Components/Toast`,
  `Announcement`, `Hud/ZoneBanner` (baner wejścia), `Hud/AreaBanner` (pusty), `Hud/AchievementToast` (wstęga), nowy
  `Hud/LevelUpBanner`, `Screens/LegendReveal` (card), `EffectsController` (1 push), `LootComfortController` (kronika),
  `LootController` (karta, bez toastów łupu); testy noticequeue, topband, textargs, textcaps.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio (fanfara, napis wejścia na śniegu, kronika). Złoty błysk krawędzi przy legendzie (P3): dalej
  błysk całego ekranu z LootController (`Notify.flash`); błysk krawędzi wymaga warstwy Notify (pakiet bez Notify).
- Wysokość ogłoszenia liczy Notify bez medalionu: bardzo długi tekst może się uciąć na końcu (TextTruncate).
