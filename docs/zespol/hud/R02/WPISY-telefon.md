# WPISY hud telefon (fala 3) dla dyrektor-tech i uklad-2

Gałąź `zespol/hud/telefon-r02`. Definitions, Config, UiArtSheets: bez zmian (ikony `hudicons/jump`, `sprint`, `mount`,
`lure`, `target` już są w atlasie F0c).

## Lokalizacja (dopisane, blok `-- HUD R02 telefon` na końcu pl/en)
`hud.jump` „Skok” / „Jump”, `hud.pageSwitch` „{first}⇄{second}” (obie), `hud.layout.el.jump` „Skok” / „Jump”.
Klucz `hud.page` („Umiejętności {page}/2”) nie jest już czytany: do usunięcia przy porządkach.

## Logic/HudLayout (plik `dostosowanie`, nie ruszałem) — do dopisania
- `{ id = "jump", spec = { zone = "jump", phone = "jump", only = "phone" } }` po `attack` w `SPECS`. Do tego czasu
  `Hud/JumpButton` się nie rejestruje (`TouchControl.bindWhile` pomija id nieznane w `HudLayout.ELEMENTS`); klucz
  `hud.layout.el.jump` już jest w obu językach. Uwaga: `phone = "jump"` nie istnieje w `PhoneHud.places` na warstwie
  < 400 (patrz niżej), więc edytor powinien brać miejsce z `PhoneControls.jumpPlace(w, h)` albo uklad-2 dopisuje je
  do `places`.

## Logic/PhoneHud (plik `uklad`, liczby nie ruszane) — dla uklad-2
- Skok na krótkiej warstwie (< 400, pasek Robloxa na 844×390 / 667×375): `Logic/PhoneControls.jumpPlace` stawia go
  bez nowych liczb: rozmiar `JUMP.size` 52, kąt w połowie między 2. a 3. umiejętnością łuku, promień
  `attack/2 + GAP_TOUCH + 26` (8 od Ataku, 6,5 od umiejętności — jak odstępy krótkiego łuku 6,7). Propozycja: przenieść
  to do `PhoneHud.places` (`jump` na obu łukach) i do `problems`; test `phonecontrols.spec` sprawdza dziś brak kolizji
  ze wszystkimi miejscami na 3 telefonach × paski 0/36/58.
- Tablet: przycisk skoku Robloxa zostaje (strażnik działa tylko przy `PhoneLayout.Compact`); audyt P6 (skok gry
  w łuku tabletu) czeka na łuki tabletu w uklad-2.
- Mikstury na telefonie stoją w ramce `ActionBar` (miejsce `potions`), która od tej fali rejestruje się jako
  `actionBar` tylko poza telefonem; na telefonie `actionBar` = łuk umiejętności (`MobileSkills`, pudełko od rogu
  `PhoneControls.arcBox`). Mikstury mają na telefonie tylko własne `potions` (`place = false`: skala i ukrycie, bez
  przesuwania) — jeśli mają się przesuwać, `PotionBar` musiałby się wiązać z `place = true` na telefonie.

## Nowe API
- `Logic/PhoneControls` (czysty): `jumpPlace(w, h) -> PhoneHud.Place`, `arcBox(w, h) -> (w, h)`,
  `dots(hotbar, cooldowns, now, page) -> { "ready" | "cooling" | "empty" }`, `readyCount(dots)`, `PAGE_SIZE = 5`.
- `Screens/Hud/TouchControl`: `face(scope, { Key, Caption, Room, Color?, Dim?, Value?, ZIndex? })` (ikona HUD,
  podpis zapasowy dopasowany ≥ 13 px = 11 pt, płytka wartości u dołu), `bindWhile(scope, id, root, when, opts?)`,
  `bindPhone(scope, id, root, opts?)`.
- `Screens/Hud/JumpButton (scope)`: montowany w `MobileSkills` (Hud/init bez zmian dla skoku).
- `MobileSkills.Props.Usable?` (SkillController.Usable; `Hud/init` przekazuje `props.SkillUsable`).
- `Hud/init`: 3 linie (require `TouchControl`, `Usable`, wiązanie `actionBar` paska PC przez `bindWhile` poza telefonem).

## DECYZJE (propozycja)
- 2026-12-16 HUD R02 telefon: łuk umiejętności ma stan paska PC (tarcza z sekundami, błysk, bursztynowa obwódka
  gotowej, jeden kanał stanu), koszt na płytce u dołu wewnątrz koła; przycisk strony „1⇄2” 52×52 z 5 kropkami drugiej
  strony; przytrzymanie 0,5 s otwiera dymek umiejętności, który zostaje do stuknięcia obok („Więcej ›”).
- 2026-12-16 HUD R02 telefon: własny przycisk skoku (żelazo, 52) w łuku, skok Robloxa z TouchGui schowany na telefonie
  ze strażnikiem (respawn, przebudowa TouchGui, zmiana Visible); tablet bez zmian do uklad-2.
- 2026-12-16 HUD R02 telefon: przyciski telefonu z ikonami HUD (podpis zapasowy), stan „włączone” na bursztynie z
  ciemnym `AccentText`; każdy przycisk telefonu rejestruje się w układzie gracza tylko na telefonie.

## SESJE (propozycja)
- HUD R02 telefon: `Logic/PhoneControls` (+ `tests/phonecontrols.spec`), `Screens/Hud/{MobileSkills, JumpButton (nowy),
  TouchControl (nowy), AttackButton, SprintButton, MountButton, LureTouchButton, init (3 linie)}`, Localization
  (3 klucze), komentarz w `tests/phonehud.spec`.

## PROGRESS (niedokończone)
- Brak przeglądu w Studio / emulatorze telefonu: ukrycie skoku Robloxa (nazwa `TouchGui…JumpButton` i kolejność
  render stepu względem ControlModule), przytrzymanie skoku, dymek umiejętności (zamykanie przez
  `GetGuiObjectsAtPosition`), tarcza na okrągłym przycisku.
- `jump` brak w `HudLayout.SPECS` (wyżej): skoku nie da się jeszcze przesunąć w edytorze.
