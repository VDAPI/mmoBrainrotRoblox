# HUD R02: zasady wspólne każdego agenta fali (producent, 2026-12-15)

1. Worktree: `cd /home/user/mmobrainrotroblox && git worktree add /tmp/wt/<rzecz> -b zespol/hud/<rzecz>-r02 hud/r02`;
   pracuj tylko tam (inne agenty pracują równolegle w swoich). `export PATH=$HOME/bin:$PATH` (rojo, stylua, selene,
   luau-lsp, lune). Skopiuj `/home/user/mmobrainrotroblox/roblox.yml` do worktree (lokalny std selene; dopisz do
   `.git/info/exclude`, nie commituj).
2. Czytaj: `CLAUDE.md`, `docs/zespol/GUST.md`, `docs/zespol/hud/R02-PLAN.md` (swój pakiet + §5), `docs/zespol/hud/R01/PYTANIA.md`
   (wszystkie 14 rekomendacji PRZYJĘTE), `art/zespol/hud/<rzecz>/` (AUDYT.md: Propozycja/Wdrożenie/Poprawki, KRYTYK.md,
   makiety HTML/PNG), `docs/zespol/hud/R02/WPISY-f0a.md`, `WPISY-f0b1.md`, `WPISY-f0c.md` (nowe API fundamentu: Button
   Reason/Price, Toggle, Segmented, Slider, Select, IconButton, ItemSlot, RarityFrame, Bar Shield/Heal/Pill, Window Help,
   Modal Variant/Icon/Hold, Tabs count, Tooltip rarity, UiArt.hudIcon/hudFrame/hudFx; role Theme.Accent, Badge, Glow…).
3. Właściciel (§5): **mniejsze niż makiety (~80–85%), czytelność i wolny ekran najważniejsze**, HUD w walce ≤ 30% ekranu
   PC, środek pusty; przy wątpliwości mniejsze. Tekst ≥ 12 px przy 1080p (telefon ≥ 11), bez emoji, bez AutomaticSize X
   + truncacji dla etykiet (`UI/TextMeasure`). Ikony z atlasu przez `UiArt` z rysunkiem kodem jako zapas (id = "" do
   wgrania). Gracz będzie mógł każdy element HUD przesunąć/ukryć/skalować (pakiet `dostosowanie`): elementy HUD
   budujesz tak, by dało się je opakować (jeden korzeń, stały rozmiar bazowy, brak twardych założeń o sąsiadach).
4. Pliki: ruszaj tylko pliki swojego pakietu z planu. Wyjątek: możesz DOPISAĆ nowe klucze do
   `src/shared/Data/Localization/pl.luau` i `en.luau` (w jednym bloku z komentarzem `-- HUD R02 <rzecz>`, na końcu tabeli)
   — nie zmieniaj cudzych. `Net/Definitions`, `Config`, `Data/UiArtSheets`, `DECYZJE/SESJE/PROGRESS`: tylko wpisy do
   `docs/zespol/hud/R02/WPISY-<rzecz>.md` (dla remote podaj pełną definicję; w kodzie serwera i klienta możesz już go
   używać, jeśli dopiszesz wpis do Definitions w swoim commicie — wtedy oznacz to w WPISY jako „dopisane”).
   Zachowaj API istniejących modułów (grep wywołań), nowe propsy opcjonalne.
5. Kod po angielsku, `--!strict`, teksty gracza tylko przez Locale (pl+en). Fusion: mieszane dzieci `:: any`.
   Serwer autorytetem, liczby balansu tylko w Data/Config.
6. Koniec: `bash scripts/check.sh` w worktree musi dać EXIT 0 (trwa ~8 min; uruchamiaj w tle z zapisem do pliku i czekaj,
   timeout narzędzia max 10 min). Przy błędzie uruchamiaj ponownie tylko padający test (`lune run tests/run.luau`
   + filtr, jeśli działa). Commit po angielsku z liniami na końcu:
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` i
   `Claude-Session: https://claude.ai/code/session_01RZoNmhrXnARNPn9E4DV4A2`; `git push -u origin zespol/hud/<rzecz>-r02`.
7. Raport (≤ 25 linii, po polsku): co zrobione, pliki, nowe API, check, WPISY, ryzyka. Bez Studio (brak przeglądu = ryzyko).
