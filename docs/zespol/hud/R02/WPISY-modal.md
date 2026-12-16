# WPISY hud modal (fala 3) dla dyrektor-tech

Gałąź `zespol/hud/modal-r02`. Definitions, Config, UiArtSheets: bez zmian. Localization: blok `-- HUD R02 modal` na końcu
`pl.luau` / `en.luau` (9 kluczy `hud.modal.*`).

## Pliki poza listą pakietu (dotknięte minimalnie, do akceptu)
- `Controllers/WindowManager.luau`: nowe opcjonalne pole `WindowDef.frame: (scope, FrameProps) -> GuiObject` i typ
  `FrameProps { Content, Close, Closing, ZIndex, OnFocus }`; `openWindow` buduje wtedy korzeń okna przez `def.frame`
  zamiast `Components/Window` (reguły, Esc, HudCover, motion zamykania bez zmian). Diff wygląda na większy przez
  przesunięcie wcięcia `Window(...)` (stylua).
- `Controllers/NpcController.luau`: 1 linia w rejestracji `"npc"`: `frame = NpcWindow.frame`.

## WindowRules.NPC (plik pakietu `okno`) — propozycja
- Wyjąć `npc = true` z `WindowRules.NPC`: rozmowa to już pas na dole (`WorldLayout.npcBand`), nie okno 1080×700.
  Dziś zostaje (nic się nie psuje: `NpcWindow.frame` ignoruje `npcPlace`, `uiframe.spec` dalej widzi rozmiar NPC w
  rejestracji). Po wyjęciu: w `WindowManager.Open` usługa otwierana z rozmowy przestanie „sunąć ze środka”
  (`fromCentre` liczy tylko okna NPC) — to dobrze, bo pas nie stoi na środku. Komentarz w `WindowRules` i
  `WindowFrame.NPC` („the dialogue”) do poprawy razem z wpisem.

## Dla innych pakietów (nowe opcjonalne API, stare wywołania działają jak dziś)
- **grupa / SocialController** — `Prompt.Spec.userId: number?` (portret: `Players:GetUserThumbnailAsync` w tle, glif
  rodzaju do czasu wczytania, potem plakietka na rogu) i `Prompt.Spec.who: ((use) -> string)?` (1. linia nad akcją).
  Wzór dla zaproszenia do grupy:
  ```lua
  userId = fromUserId,
  who = function(use)
      return `<b>{fromName}</b>  {Text.get(use, "hud.modal.prompt.meta", { level = lvl, class = Text.get(use, classKey) })}`
  end,
  line = function(use, left) return Text.get(use, "party.invitedShort", ...) end, -- sama akcja, bez imienia
  ```
  (`party.invited` dziś zawiera imię; przy `who` dać krótszy klucz akcji, np. „zaprasza Cię do grupy”.)
- **ItemController.openMenu** — `ActionMenu` przyjmuje `Anchor` (slot, który przytrzymano), `ItemId = item.id`,
  `Rarity = item.r` (rzadkość egzemplarza): menu staje obok slotu (`Popover.place`, prefer right), nagłówek z ikoną i
  nazwą w kolorze rzadkości. Bez nich: środek ekranu jak dziś. „Anuluj” tylko na dotyku.
- **Sklep premium / garderoba** — `PremiumConfirm.Spec.iconKey: string?` (klucz UiArt towaru) trafia do pieczęci
  modala (`Modal.Spec.IconKey`), bez niego pieczęć ◆.
- **SkillController** (gdyby `ContextActionService` nie zatrzymał klawiszy): w `InputBegan` dopisać
  `or WindowManager.IsOpen("npc")`-strażnik obok `EmoteWheelOpen` (pas trzyma 1–4 dla odpowiedzi).

## DECYZJE (propozycja)
- 2026-12-16 HUD R02 modal (P4/P1 R01): rozmowa z NPC to pas na dole ~1100×300 wirtualnych px PC (≈85% makiety
  884×258 przy 1280 px; ~1000×280 tablet, telefon cała szerokość ≤ 980×236), nad paskiem akcji, nigdy nad środkiem
  ekranu; medalion z portretem 3D wystaje z lewego górnego rogu, imię na plakietce, rola wersalikami; po lewej kwestia
  i odpowiedzi 1–4 (telefon 2×2), po prawej słupek „Sprawy” (questy, potem usługi). Okna usług zostają 1080×700.
  Zmienia 2026-12-07 (rozmowa jako okno NPC na środku).
- 2026-12-16 HUD R02 modal: zaproszenie z portretem i „Lv · klasa”, lont bursztynowy z iskrą (czerwony ostatnie 5 s);
  menu gracza w trzech piętrach (4 kafelki, lista z ikonami, Ignoruj/Zgłoś osobno, czerwone); zakup z pieczęcią i
  linią „Masz ◆ → po zakupie ◆”; menu przedmiotu przy slocie, „Anuluj” tylko na dotyku.
- Uwaga liczby briefu: „780×225” to piksele makiety (ekran 1280); warstwa PC jest w jednostkach 1920×1080, więc pas
  1100×300 to ≈733×200 px na ekranie 1280×720 (~83% makiety).

## SESJE (propozycja)
- HUD R02 modal: `Logic/WorldLayout` (npcBand, NPC_BAND*, npcDialog z kolumną „Sprawy”, npcMain), `UI/NpcWindow`
  (band, frame), `Screens/NpcDialog` (pas: medalion, plakietka, kwestia, odpowiedzi 1–4 przez ContextActionService,
  „Sprawy”), `Components/Prompt` (portret, who, lont), `Screens/PlayerMenu` (3 piętra), `UI/PremiumConfirm` (pieczęć,
  księga), `Components/ActionMenu` (kotwica, nagłówek przedmiotu), `WindowManager` (WindowDef.frame), `NpcController`
  (1 linia); test `worldlayout` (pas na każdym ekranie: nie nad środkiem, kwestia mieści się, 4 odpowiedzi, odpowiedź
  ≤ 2 linie w komórce telefonu, 3+ sprawy).

## PROGRESS (niedokończone)
- Brak przeglądu w Studio: pas NPC (medalion z ViewportFrame w okrągłej ramie, plakietka, ×), klawisze 1–4 (czy
  `ContextActionService` Sink blokuje `SkillController`), portret w zaproszeniu, menu gracza, menu przy slocie.
- Wywołujący jeszcze nie podają nowych pól (`Prompt.userId/who`, `ActionMenu.Anchor/ItemId/Rarity`,
  `PremiumConfirm.iconKey`) — wpisy wyżej. Wariant kinowy (B) dla fabuły: R03.
