# WPISY hud uklad-2 (HUD R02 fala 4) dla dyrektor-tech

Gałąź `zespol/hud/uklad2-r02`. Definitions, Config, UiArtSheets: bez zmian. Localization: blok `-- HUD R02 uklad2`
(`hud.layout.el.lootFeed`) i usunięte nieużywane klucze (niżej).

## Liczby (Logic, pliki `uklad`)
- `HudZones.ACTION_BAR.set = 22`, `.divider = 10` (Hud/SkillBar `SET_W` / `DIVIDER_W`, test pilnuje zgodności);
  `actionBarWidth(false)` = 962 (było 918), tablet 828 bez zmian. 1920×1080 (pasek 58): pasek 479–1441, portret
  (479,836)-(779,930), cel (1141,864)-(1441,930), linia rzucania (810,908)-(1110,930) bez zmian.
- `HudStack.TRACKER = PANEL_PC` (280): tor kolumny 1618–1898 przy 1920.
- `HudStack.chatWidthScale`, `chatHeightScale`, `CHAT_MIN` usunięte (nikt ich nie wołał od ChatPanel); `CHAT_GAP` i
  `CHAT_MIN_H` zostają (HudZones.chat).
- `PhoneHud`: `jump` w `places` na obu łukach (krótki: między umiejętnością 2 i 3, 8 od Ataku, 6,5 od umiejętności),
  `PhoneControls.jumpPlace` czyta PhoneHud; `PARTY_TILES = 4`, `PARTY_TILE = 50`, `PARTY_MORE = 0` (pas 209 jak był);
  `PORTRAIT = 300×94`, `PORTRAIT_SCALE = 0.85`, miejsce portretu 255×80 (pigułki many/energii 13 × 0,85 = 11 px).
- `HudZones.DEATH_PHONE` (720×360, lewa kolumna 45%, odstęp 16, skala ≥ 0,8) i `HudZones.deathPhone(w, h) ->
  (card, left, right, scale)`: karta śmierci telefonu w dwóch kolumnach (AUDYT smierc P7). **Do zrobienia w
  `Hud/DeathScreen`** (nie mój plik): na telefonie czytać ten prostokąt zamiast `death`/`deathScale`.
- `HudLayout`: id `lootFeed` (zone `card`, only `pc`), 36 elementów. **Do zrobienia w `LootComfortController`**:
  `HudSlots.bind(scope, "lootFeed", root)` na korzeniu kroniki łupu (do tego czasu edytor jej nie pokazuje).
- `TutorialTile.OVER_BAR` liczony od konsoli (pasek + GAP + portret z rzędem efektów), `TutorialTile.avoid` na PC
  zawiera miejsca konsoli (`PC_AVOID`): kafel samouczka nie wchodzi na portret, cel ani linię rzucania.

## Usunięte klucze Locale (pl i en, grep bez użyć w src/tests/tools/wiki)
`hud.page`, `hud.expPct`, `hud.expTooltip`, `party.far`, `party.chatGeneral`, `party.chatParty`, `death.title`,
`death.countdown`, `death.nothingLost`, `death.respawnNow`, `death.topUp`, `death.shardsOwned`, `death.choose`,
`death.respawnCity`, `death.respawnHere`, `death.respawnHereCost`, `death.goldOwned`, `death.respawnEntrance`,
`death.error.wait`, `toast.levelUp`, `paths.toast.point(s)(Soon)`, `skills.toast.points`, `pvp.dot.toggle`,
`arena.panel.queue`. Zostawione (mają użycia): `death.protectionNote` (baza `.info` w socialshort),
`ach.toast.*` (AchievementController), `menu.hudLayout.info` (testy textcaps, shorttext3).

## Testy
- Nowy `tests/hudsummary.spec.luau`: 1920×1080, 1280×720 (własna skala i 0,6), 1024×600 × paski 0/36/58 × 4 walki: nic
  nie wychodzi i nie nachodzi, środek pusty, ≤ 30% ekranu; telefony 667×375 i 844×390: `PhoneHud.problems` puste,
  środek (38–62% × 28–55%) bez stałych elementów.
- `hudzones`: 962, nowe liczby 1920, tor 280, karta śmierci telefonu, próg 30% także dla 1024×600 (max 29,8%).
- `phonehud`: skok krótkiego łuku, portret ≥ 11 px, 4 kafle grupy; `tutorial`: kafel poza konsolą; `topband`: nowa
  linia OVER_BAR; `hudlayout`: 36 id, bez testu chatWidthScale.

## Pominięte
- Tablet (10 umiejętności naraz, pasek PC schowany, skok w łuku tabletu): wymaga przebudowy `MobileSkills`/`Hud/init`
  (pliki telefon/pasek), żaden WPISY tego nie zgłasza jako prośby o liczby. Tablet zostaje jak przed R02.
- Listwa kolumny z nitami (WPISY kolumna): element rysunku, nie liczba.

## DECYZJE (propozycja)
- 2026-12-16 HUD R02 uklad-2: pasek akcji PC liczony z przełącznikiem zestawu i rombem (962 przy 1920), tracker jak
  panele kolumny (280); HUD w walce ≤ 30% na każdym ekranie PC planu (1024×600 też), sprawdza `tests/hudsummary`.
- 2026-12-16 HUD R02 uklad-2: telefon: skok gry w obu łukach (`PhoneHud.places.jump`), 4 kafle grupy bez „+N”, portret
  w skali 0,85 (tekst ≥ 11 px), karta śmierci w dwóch kolumnach (`HudZones.deathPhone`).

## SESJE (propozycja)
- HUD R02 uklad-2: `Logic/{HudZones,HudStack,PhoneHud,PhoneControls,HudLayout,TutorialTile}`, Localization (1 klucz,
  27 usuniętych), testy `hudsummary` (nowy), `hudzones`, `phonehud`, `hudlayout`, `tutorial`, `topband`, `socialshort`.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio. `DeathScreen` nie czyta jeszcze `deathPhone`, kronika łupu nie wiąże `lootFeed`. Tablet bez
  własnego układu R02.
