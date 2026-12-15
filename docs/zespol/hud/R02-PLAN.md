# HUD i okna, runda R02: plan wdrożenia (dyrektor-tech, 2026-12-15)

Źródła: KARTA, R01/PYTANIA (P1–P14), `art/zespol/hud/<rzecz>/AUDYT.md` (Propozycja, Wdrożenie, Poprawki), KRYTYK.
Stan ocen: strona R01 **nie ma jeszcze ocen właściciela**. Krytyk: 16 rzeczy „NA STRONĘ” (4,0–4,4),
`hud.telefon` i `hud.ikony` „POPRAWKA” (3,8). Plan zakłada rekomendacje z PYTANIA; przed każdą falą Producent
puszcza `tools/review/oceny.py` i przesuwa pakiety wg §3.

Zasady: każdy pakiet = osobny agent w worktree, gałąź `zespol/hud/<rzecz>-r02`. Pliki wspólne (`Localization/*`,
`Net/Definitions`, `Config`, `Data/UiArtSheets`, `DECYZJE/SESJE/PROGRESS`) tylko dyrektor-tech na końcu fali, z
`WPISY.md` pakietu. Po każdej fali: rebase, `bash scripts/check.sh`, scalenie.

## 0. Największe ryzyko: „gorące” pliki układu
`Screens/Hud/init.luau` (1343 l.), `Logic/HudZones`, `HudStack`, `PhoneHud`, `HudBar`, `HudMenu` rusza 11 z 18
AUDYTÓW. Rozwiązanie: w fali 1 jeden pakiet (`uklad`) jest ich jedynym właścicielem: wpisuje **wszystkie**
prostokąty z AUDYTÓW (portret+klin, TARGET 78, BOSS_BAR ~120, PARTY_FRAME 393×90, belka 6+☰+⚙, kolumna 320,
DEATH 468×600, łuki telefonu z `telefon/tel.js`) i **rozcina `init.luau`** na moduły bez zmiany wyglądu:
`Hud/Portrait.luau`, `Hud/ExpBar.luau`, `Hud/MenuBelt.luau`, `Hud/EffectsRow.luau`. Od fali 2 nikt nie zmienia
`init.luau` ani `HudZones/PhoneHud/HudStack`; poprawki liczb idą jako `WPISY.md` → dyrektor-tech.

## 1. Fundament (fala 0, przed wszystkim)

**F0a Tokeny rodziny A (S, ~0,5 h, 1 agent).** `src/shared/Data/UiPalette.luau`: role `iron` (żelazo HUD:
#1B2230/#2A3344, rant bursztyn), `wood` (dąb #3E2C1F/#57402C/#24180F), `brass` (#F3D9A0→#B98A4A→#4E3416), `paper`
= granatowa deska (kit `--board`), `accent` = bursztyn głównego przycisku (P3), `itemTip.delta.same`, kolory `+N`
(krem/złoto/płomień), ▲ zielony, stany „nowe/czeka/pilne”, poświata gotowości (z C). Wartości z
`_kit/kit.css` (?r=A). `src/client/UI/Theme.luau`: role Color3 + `BarGhostHold 0.6`, `Glow`, `RarityFrame`.
Testy: `uipalette.spec` (pary WCAG dla granatowej deski i bursztynu), `uitheme.spec`.

**F0b Komponenty wspólne (M, ~2 h, 2 agenci równolegle, rozłączne pliki).**
- F0b-1 okno: `UI/Wood.luau` (rama jako ImageLabel 9-slice z atlasu, rysunek kodem dopóki id = ""), plakietka-
  wstęga, okucia), `Components/Window.luau` (lewy slot `Help`/`HeaderAction`, bez `Rule`), `Modal.luau` (dziedziczy
  ramę; `Variant="danger"`, `Icon`, `Hold`), `Section.luau` (romb pełny/pusty + linia), `Tabs`/`SideTabs` (bursztynowa
  krawędź, licznik), `Tooltip.luau`/`InfoTip.luau` (rama dymka z narożnikami, kolor z propsa `Rarity`).
- F0b-2 kontrolki: `Button.luau` (główny bursztyn, zwykły kamień, niebezpieczny, tekstowy, `Reason`, odmiana
  `price`), `Toggle.luau` (przełącznik 64×28), nowy `Segmented.luau`, `Slider.luau` (wartość, `Mid`, wysyłka po
  puszczeniu), `Select.luau`, `IconButton.luau` (znak iskra/liczba/pilne, klawisz w dymku), `ArtIcon.luau`
  (`ImageColor` dla stanu wyłączonego przy `tint=false`), `RarityFrame.luau` + `Logic/RarityFrame.luau` (5 kształtów),
  `ItemSlot.luau` (obwód stanu 5 px na zewnątrz, gramatyka narożników, listwa „Lv 42”), `Bar.luau` (`Shield`, `Heal`,
  duch, pigułka liczby).
- Testy: `rarityframe.spec`, `uifit.spec`, `glyphs.spec`, `textcaps.spec`, `sectionfold.spec`.

**F0c Atlasy (M, ~1 h, 1 agent, równolegle z F0b).** `tools/icons/import_ui.py` (regiony `hudicons`, `hudframes`,
bez nadpisywania innych MAP_FRAMES), `Data/UiArt.luau`, `Logic/UiArt.luau` (STYLE `hudicons={tint=false}`,
`UiArt.menu(id)` szuka najpierw `hudicons/`), `Logic/UiArtKeys.luau`; test `uiart.spec`. Wiersze `""` w
`Data/UiArtSheets` wpisuje dyrektor-tech (WPISY `ikony`).

Render: w chmurze nie ma `rsvg-convert`, jest `google-chrome` (jak `_kit/render.sh`). Nowy skrypt
`tools/icons/render_svg.sh`: strona HTML z SVG na przezroczystym tle → `--screenshot` z `--default-background-color=0`
→ PNG; składanie atlasu w Pythonie (PIL). Pliki: `art/zespol/hud/_wgranie/R02/` w repo, Producent kopiuje do
`Downloads\do_wgrania\hud-R02\` (device_commit). Przed wydaniem `tools/icons/content_block.py`.

| Plik PNG | Rozmiar | Zawartość | Źródło |
|---|---|---|---|
| `ui_hudicons_01.png` | 1024² (8×8 po 128) | 50 ikon `ikony/svg/A` (menu, `st_*`, `sk_*`, `it_*`, jump, target) | `svg/A/*.svg` |
| `ui_hudframes_01.png` | 1024² | rama okna 9-slice 256² (deski+okucia, SliceCenter 72) · okucie narożne 64² · plakietka-wstęga 256×64 (9-slice poziomy) · obręcz medalionu 128² (otwór 70) · klin z grotem 256×64 · żelazna płytka z nitami 96² (9-slice 24) · ramki rzadkości 5×128² · ramki buff/debuff 2×64² · szewron 32² · rowek+gałka suwaka 64² ×2 | `okno/deski_h.svg`, `deska_v.svg`, `okno.css`, `postac.css` (.pf-*), `sloty.css`, `efekty.css`, `kontrolki` |
| `ui_hudfx_01.png` | 1024² | półkole zegara odnowienia 128² · promienie poziomu 256² · błysk krawędzi 256² · winieta owalna 256² · latarnia 3×128² (śmierć) · tekstura deski/płótna 256² (kafel) | `pasek`, `komunikaty`, `smierc` |
| `single/loading__brama.jpg` | 1280×720 | tło wczytywania | `_kit/tlo_brama.jpg` |

Do czasu wgrania id = "": komponenty rysują stary wygląd kodem (jak dziś `UiArtSheets`). Nic nie czeka na upload.

## 2. Pakiety (fale 1–4)

Kolumny: pliki (`src/client/UI/` skracam do `UI/`, `src/shared/` do `sh/`) · fundament · pytanie · testy · serwer ·
ryzyko · wielkość.

### Fala 1 (6 równolegle, ~2 h)
1. **uklad** (L): `sh/Logic/HudZones`, `HudStack`, `PhoneHud`, `HudBar`, `HudMenu`, `HudLayout`, `UI/Screens/Hud/init.luau`
   (+rozcięcie, §0), `UI/HudSlots`, `UI/HudAnchors`, `Hud/WaitingRow`, `PvpToggle`, `MailButton`. F0a. P2, P6, P7.
   Testy `hudzones`, `phonehud`, `hudlayout`, `hudbar`, `hudmenu`, `hudslots` + nowy przypadek „karta nie wchodzi na
   przyciski rogu”. Serwer: brak. Ryzyko: zapisane położenia `HudLayout` (filtr LEGACY), 1280×720 przy skali 0,6.
2. **okno** (M): `sh/Logic/WindowFrame` (SIZES 520×460/860×640/1080×700), `WindowRules`, rejestracje rozmiarów
   (`Controllers/ScreenController`, `WindowManager`), `Data/UiWindows`. F0b-1. P1, P3. Testy `uiframe`, `windowrules`,
   `uipalette`. Ryzyko: 25 okien zmienia rozmiar; treść ma się przewijać, nie rozpychać.
3. **dymki** (M): `UI/Components/ItemTooltip.luau`, `sh/Logic/TooltipModel.luau` (pole `delta`, `verdict` z
   `ItemScore`), `UI/SkillInfo.luau`. F0b-1, F0b-2 (RarityFrame). P5, P14. Testy `tooltip`, `itemcompare`, `textcaps`.
   Ryzyko: werdykt ≠ karta „Lepszy przedmiot” (ta sama funkcja `ItemScore`).
4. **kontrolki** (M): `UI/Screens/GameMenu.luau` (dwie kolumny, Toggle/Segmented/Select/Slider), `NumberInput`,
   `TextInput`, `Details`, `FoldRow`. F0b-2. P3. Testy `uifit`, `textcaps`, `sectionfold`. Ryzyko: en „Medium” w
   segmentach; `SetSetting` max 2/s (DECYZJE W28).
5. **sloty** (M): `UI/Components/SelectableSlot.luau`, `Screens/CharacterWindow/Equipment.luau`, `BackpackPanel.luau`,
   lista „widziane” (`UI/State` po stronie klienta), plakietka ceny w `VendorShop.luau`. F0b-2. Bez pytań. Testy
   `rarityframe`, `gearlayout`, `itemicons`. Ryzyko: obwód 5 px wymaga odstępu ≥6 w siatkach (handel, poczta), okucia
   vs `ClipsDescendants`.
6. **smierc** (M): `UI/Screens/Hud/DeathScreen.luau`, `Hud/LowHpVignette.luau`, `src/first/Loading.client.luau`,
   `src/server/Services/DeathService.luau`. F0a, F0c (latarnia). P11. Testy `respawn`, `characterlife`. Serwer: pola
   `death.killer/killerLv/mapId`, wybór Miasto/Tutaj w trakcie licznika (remote `RespawnPick` albo zmiana zakresu
   `RespawnChoice` → WPISY), kapłan w zasięgu. Ryzyko: `Loading` bez Shared (własne assetId, preload); DoT/upadek bez
   zabójcy = tekst zapasowy. Prostokąt `DEATH` daje `uklad`.

### Fala 2 (6 równolegle, ~2,5 h; po rozcięciu `init.luau`)
7. **postac** (M): `Hud/Portrait.luau` (nowy z fali 1), `Components/PortraitFrame.luau`, `Hud/AutoGroup.luau`,
   `UI/PvpSwitch`. F0b-2 (`Bar`), F0c (obręcz, klin). P2, P7. Testy `phonehud` tylko odczyt (liczby w WPISY). Serwer:
   brak (tarcza z `EffectStack` po stronie klienta). Ryzyko: czerwona obręcz + winieta naraz za mocno.
8. **pasek** (M): `Hud/SkillBar.luau` (tarcza zegara z dwóch półkoli, `state.gcd`, stany P2), `Components/CostBadge`,
   `Hud/PotionBar` (2 kule + płaszcz V), `Hud/LureButton`, `Hud/CastBar`, `Hud/ExpBar.luau`, `Components/BuildSetSwitch`.
   F0b-2, F0c (`ui_hudfx` półkole). P7, P10. Testy `skilljuice`, `glyphs`. Ryzyko: wydajność 10 zegarów (aktualizuj
   tylko trwające), 🚫 poza czcionką.
9. **minimapa** (M): `Hud/Minimap.luau`, nowy `Hud/GameClock.luau` (`Logic/DayCycle`, co 10 s), `Hud/MenuBelt.luau`,
   `Hud/LoginButton`, `SeasonButton`, `UI/MenuAttention`. F0b-2 (`IconButton`), F0c. P6. Testy `hudbar`, `hudmenu`
   (odczyt), `daycycle`. Ryzyko: kapsuła zegara na 667×375.
10. **cel** (L): `Hud/TargetFrame.luau`, nowy `Components/BossBar.luau`, `Components/CastLine.luau` (+`ChannelBar`),
    `Controllers/DungeonController.luau`, `Vfx/BossCastBar.luau`, `Hud/WorldBossPanel` (rama bossa),
    `src/server/Services/DungeonService.luau`. F0b-2 (`Bar`). P13. Testy `bosscast`, `bossmechanics`, `worldboss`.
    Serwer: `publish` + `enrageAt`, `furyPulses`, `nextFury`, `shieldAdds`; atrybuty modelu `CastName/CastEndsAt/
    CastKind`. Ryzyko: brak portretów potworów (na start herby SVG z `cel.js` w atlasie).
11. **kolumna** (M): `Hud/PanelHeader.luau`, `UI/HudDrag.luau`, `Hud/StackChip.luau`, `Hud/QuestTracker.luau`,
    `Hud/TimerPanel.luau`, `BloodMoonPanel`, `WorldEventPanel`, `TourneyPanel`, `ArenaPanel`. F0c (6 medalionów). P12.
    Testy `trackerfold`, `hudlayout` (odczyt). Ryzyko: tryb „Układ HUD” na dotyku = nowe wejście w ☰.
12. **komunikaty** (M): `Components/Toast.luau`, `Announcement.luau`, `Hud/AreaBanner`, `ZoneBanner`,
    `AchievementToast`, `Screens/LegendReveal.luau`, nowy `Hud/LevelUpBanner.luau`, `Controllers/EffectsController`
    (1 push zamiast 3), `LootComfortController`, `sh/Logic/NoticeQueue`, `TopBand`. F0c (`ui_hudfx`). P10. Testy
    `noticequeue`, `topband`. Ryzyko: napis bez tła na śniegu (obrys + cień).

### Fala 3 (5 równolegle, ~3 h)
13. **efekty** (M): `Hud/EffectIcons.luau`, `Hud/EffectsRow.luau`, nowy `Hud/LongBuffs.luau` (zastępuje
    `BlessingBadge`/`BlessingIcon`), sekcja efektów w `TargetFrame` (po `cel`). F0c (ramki buff/debuff). Bez pytań.
    Testy `effectstack`, `glyphs`. Serwer: źródło efektu w `EffectSources` (`sh/Logic/EffectStack`,
    `StatusEffectService`). Ryzyko: ForValues co 0,25 s na 20 ikonach (wycinek przez UIGradient, bez przebudowy).
14. **grupa** (M): `Screens/PartyFrames.luau`, `ReadyCheck.luau`, `PartyWindow.luau`, `Controllers/PartyController`
    (F1–F4, `userId`/poziom/klasa dla zaproszeń z `modal`), `sh/Data/Keybinds.luau`, `Services/PartyService.luau`.
    F0b-2 (`Bar`). Testy `party`, `keybinds`. Serwer: `effects` (≤6), `shield`, `incomingHeal`, `respawnAt`, `ready`;
    wysyłać tylko zmiany. Ryzyko: rozmiar stanu 2×/s.
15. **czat** (L, osobny pakiet): `Hud/ChatDock.luau`, nowy `Hud/ChatPanel.luau`, `Controllers/ChatController`,
    `Services/ChatService` (kanały). P8. Testy: nowy tylko jeśli logika kanałów jest czysta. Ryzyko: `/w`, komendy,
    zgłaszanie jak w oknie Robloxa; jeśli nie zdąży, zostaje okno Robloxa rozwinięte.
16. **telefon** (M): `Hud/MobileSkills.luau` (stan jak `SkillBar`, strona z kropkami, `LongPress`), nowy
    `Hud/JumpButton.luau` (+strażnik `TouchGui` po respawnie), `Hud/MountButton`, `LureTouchButton`, `SprintButton`,
    `AttackButton`. F0c, pasek (wzór stanu). P9. Testy `phonehud` (odczyt; liczby od `uklad`). Ryzyko: Roblox może
    zmienić `TouchGui`; przed falą zamknąć „POPRAWKA” krytyka (budżet 3).
17. **modal** (L): `Screens/NpcDialog.luau` (pas 860×250), `sh/Logic/WorldLayout` (`npcDialog`), `UI/NpcWindow`,
    `Components/Prompt.luau` (portret, lont), `Screens/PlayerMenu.luau`, `UI/PremiumConfirm.luau`,
    `Components/ActionMenu.luau`. F0b-1 (`Modal`). P4. Testy `worldlayout`, `windowrules`, `dialogue`. Ryzyko: przejście
    rozmowa → okno usługi, `HudCover`; `GetUserThumbnailAsync` asynchronicznie (glif zastępczy).
    `WindowRules.NPC` (wyjęcie rozmowy) → WPISY dla dyrektor-tech, bo plik ma `okno` z fali 1.

### Fala 4 (~1,5 h)
18. **ikony** (S): podmiana glifów na `hudicons` w miejscach, których nie dotknął żaden pakiet (`AutoGrindButton`,
    `AutoPotionButton`, `NavBar`, `WalkPill`, menu ☰), po wgraniu id. Testy `uiart`, `glyphs`.
19. **uklad-2** (S): strojenie liczb z WPISY fal 2–3, tablet (10 naraz, pasek PC schowany), 1280×720.
20. **integracja** (dyrektor-tech): `Localization` pl/en, `Definitions`, `UiArtSheets`, DECYZJE (P1–P14), zrzuty w
    Studio przez operator-studio (blokada §7).

## 3. Co zależy od ocen
- **≥ 80**: pakiet zostaje w swojej fali bez zmian (szlif z notatki).
- **60–79**: pakiet idzie w swojej fali, ale agent najpierw stosuje notatkę i 3 poprawki krytyka (+~30 min);
  jeśli poprawka zmienia układ, liczby trafiają do `uklad` przed falą 1, inaczej przez WPISY.
- **< 60**: pakiet wypada z R02; rzecz wraca do nowej rundy makiet (40–59: 2 kierunki dyrektora; < 40: A/B albo nowy
  brief). Komponent/rama z fundamentu zostaje w obecnym wyglądzie; zwolnione miejsce w fali bierze następny pakiet.
- **rodzina** (P1) ≠ A albo < 60: wstrzymać F0a i atlas `hudframes` (kształt komponentów bez zmian, inne tokeny i
  obrazy); F0b i fale 1–2 (logika, układ) mogą iść. **uklad** < 60 (P2 „nie”): fala 1 robi wariant B (dzisiejsze
  miejsca), `postac`/`cel` tracą klin nad paskiem.
- Brak oceny = rekomendacja z PYTANIA (jak pisze nagłówek PYTANIA).

## 4. Kolejność i czas chmury
| Krok | Równolegle | Czas |
|---|---|---|
| F0a tokeny | 1 | 0,5 h |
| F0b-1, F0b-2, F0c atlasy + render PNG | 3 | 2 h |
| Integracja + paczka `hud-R02` do wgrania | – | 0,5 h |
| Fala 1 (uklad, okno, dymki, kontrolki, sloty, smierc) | 6 | 2 h + 0,5 h integracji |
| Fala 2 (postac, pasek, minimapa, cel, kolumna, komunikaty) | 6 | 2,5 h + 0,5 h |
| Fala 3 (efekty, grupa, czat, telefon, modal) | 5 | 3 h + 0,5 h |
| Fala 4 (ikony, uklad-2, integracja, zrzuty) | 2–3 | 1,5 h |
| **Razem** | | **≈ 13–14 h pracy chmury** (≈ 2 noce) |

Właściciel wgrywa paczkę po F0 (3 atlasy + tło); wszystko działa też bez niej (stary rysunek kodem).

## 5. Decyzja właściciela 2026-12-15 15:00 PL (przyjęte, obowiązuje każdy pakiet)
- „Zrób tak, jak proponujesz… jest mega spoko”: **wszystkie 14 rekomendacji z R01/PYTANIA przyjęte** (rodzina A).
- **Mniejsze i czytelniejsze niż na makietach**: na makietach elementy są duże i zasłaniają dużo ekranu. Domyślny
  rozmiar każdego elementu HUD ok. **80–85% makiety** (tekst nadal ≥ 12 px przy 1080p, liczby czytelne). Cel:
  HUD w walce ≤ 30% ekranu PC (prostokąty), środek pusty. Przy wątpliwości: mniejsze.
- **Własny układ HUD dla gracza** (nowy pakiet `dostosowanie`, fala 1): tryb „Układ HUD” (z ☰ i z Ustawień, na
  telefonie też): każdy element HUD można **przesunąć**, **ukryć/pokazać** i **zmniejszyć/zwiększyć** (skala
  70–130%, krok 5%), „Przywróć domyślne” dla elementu i całości; zapis na koncie (jak HudLayout dziś), przyciąganie
  do krawędzi i innych elementów, elementy nie mogą wyjść poza ekran ani zakryć się nawzajem przy zapisie
  (ostrzeżenie). Ukryć nie można: życie, pasek akcji, ☰ (żeby nie zgubić wejścia). Pliki: `sh/Logic/HudLayout.luau`
  (model danych: pozycja, skala, widoczność na element; migracja starych zapisów), `UI/HudDrag.luau`, nowy
  `UI/Screens/HudEditor.luau`, `UI/HudSlots.luau` (stosuje skalę/ukrycie) — pakiet `uklad` tych plików NIE rusza.
- Właściciel przetestuje w grze i zgłosi poprawki.
