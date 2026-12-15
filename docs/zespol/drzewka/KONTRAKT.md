# KONTRAKT: drzewka klas 2.0 (silnik wspólny, 2026-12-15)

Właściciel silnika: wątek Wojownika (gałąź `drzewka/silnik`, potem `main`). Okno K: wątek Maga. Dane klas: każda klasa.
Ten plik = umowa nazw i pól. Zmiana tylko przez Wojownika (napisz do niego). Kopia w repo: `docs/zespol/drzewka/KONTRAKT.md`.

## 0. Zasada przejścia
- Klasa przechodzi na nowy model, gdy jej `Data/Paths/<Klasa>.luau` zwraca **`TreeDef`** (§1) zamiast listy `PathDef`.
  Dopóki zwraca starą listę, działa stary silnik (11 `ROWS`, mieszalne kierunki). Dzięki temu klasy wchodzą na `main`
  osobno, bez czekania na siebie.
- Węzły dalej mają typ `PathNode` (kind `skill | passive | modify | aura | luck | keystone`, `values`, `passive.hooks`,
  `modify`, `aura`, `luck`, `weapon`, `glyph`, `nameKey`, `descKey`): **wszystkie dzisiejsze mechaniki węzłów zostają**.
- Id węzła jak dziś: `<directionId>_<name>` (unikalne w grze). Id kierunku = dawne id ścieżki, jeśli kierunek zostaje
  (np. `guardian`, `berserker`), nowe dla nowych (np. `champion`).

## 1. Dane klasy: `TreeDef`

```lua
export type TreeDef = {
  version: number,          -- podbicie = darmowy pełny reset węzłów u graczy tej klasy (migracja §5)
  layout: Layout,           -- zasady klasy (§2)
  directions: { DirectionDef },  -- 2..4 kierunki
}
export type DirectionDef = {
  -- pola PathDef bez zmian: id, class, order, role, nameKey, descKey, titleId, weapon (ikona), statPlan, itemWeights, wiki
  trunk: { TreeRow },       -- pień kierunku
  branches: { BranchDef },  -- 2..3 podgałęzie
  reference: { ReferenceBuild }?,  -- buildy wzorcowe kierunku (stary format; nodes = { nodeId, rank })
}
export type BranchDef = {
  id: string,               -- unikalne w kierunku, np. "bastion"; pełne id podgałęzi = "<directionId>.<id>"
  nameKey: string, descKey: string, glyph: string,
  weaponLabel: string?,     -- klucz tekstu etykiety broni podgałęzi ("Berło", "Każda broń"); tylko opis
  rows: { TreeRow },
  reference: { ReferenceBuild }?,  -- build wzorcowy podgałęzi (balans)
}
export type TreeRow = {
  level: number,            -- poziom postaci, od którego rząd jest otwarty
  need: number,             -- punkty wydane w niższych rzędach (pień: w pniu; podgałąź: patrz needScope)
  needScope: ("trunk" | "branch")?,  -- domyślnie: pień "trunk", podgałąź "branch"; pierwszy rząd podgałęzi zwykle "trunk"
  kind: "normal" | "choice" | "skill" | "keystone" | "polish",
  -- choice  = romb: kup najwyżej JEDEN węzeł z rzędu (zwykle 2 węzły)
  -- skill   = węzeł kind "skill" (umiejętność kierunku; działa z każdą bronią i w każdej puli, chyba że node.weapon)
  -- keystone= zwornik: tylko w podgałęzi głównej, najwyżej layout.keystoneMax na postać
  -- polish  = rząd po zworniku: tylko w podgałęzi głównej i tylko gdy zwornik tej podgałęzi kupiony
  nodes: { PathNode },
}
```

### 1.1 Nowe pola węzła (`PathNode`, wszystkie opcjonalne)
| Pole | Znaczenie |
|---|---|
| `maxRank` | jak dziś (1..5). |
| `cost` | punkty za JEDNĄ rangę (domyślnie 1). Łowca: 3, zwornik 8; Mag 2–8. Koszt rangi r = `cost`. |
| `weapon` | jak dziś `{ main?, offhand? }` + nowe `element: { string }?` (żywioł broni Maga). Bez spełnienia: węzeł kupiony, ale nieaktywny; okno szare z powodem. |
| `variants` | `{ { weapon: WeaponReq, values?, passive?, modify?, descKey? } }`: pierwsza pasująca do noszonej broni podmienia te pola węzła (np. Blok z tarczą / Parowanie z dwuręczną). Brak pasującej = pola bazowe. |
| `drawbackKey` | zwornik: klucz tekstu wady (okno: czerwony wiersz). Wymagany dla `kind = "keystone"` w rzędzie keystone. |
| `disables` | zwornik: `{ nodes: { string }?, skills: { string }? }`: póki zwornik aktywny, te węzły nie działają, te umiejętności nie dają się rzucić (`cast.error.disabledByKeystone`). |
| `bridge` | `{ for: { string } }`: węzeł „most” w kierunku X, który mogą kupić TYLKO postacie, których kierunek główny jest na liście `for` (dla nich nie liczy się do limitu dotyku). Dla właścicieli kierunku X zwykły węzeł. |

## 2. `Layout` (zasady klasy, wszystko z danych)
```lua
export type Layout = {
  chooseLevel: number,         -- od kiedy wybiera się kierunek (wszystkie: 10)
  directionPick: "firstPoint", -- kierunek główny = kierunek pierwszego punktu w pniu (zmiana = reset)
  branchPick: "firstPoint" | "explicit",  -- podgałąź główna: pierwszy punkt w podgałęzi albo przycisk „Wybierz” (ChooseBranch)
  side: { max: number, maxRows: number? },  -- boczne podgałęzie kierunku głównego: ile (zwykle 1) i do którego rzędu
                                             -- (maxRows = liczba pierwszych rzędów; nil = bez limitu rzędu, tylko budżet)
  touch: { rows: number, fromRow: number?, maxPoints: number? }?,  -- dotyk: `rows` rzędów pnia JEDNEGO innego kierunku,
                               -- od rzędu `fromRow` (domyślnie 1; Kapłan: fromRow 2 = rzędy 15–20); nil = brak dotyku
  keystoneMax: number,         -- zworniki na postać (wszystkie: 1)
  pointsEvery: number?,        -- punkty drzewka: 1 na tyle poziomów (domyślnie Progression.pathPointsEvery = 2)
  pointsBonus: number?,        -- dodatkowe punkty (do kosztów > 1, np. Łowca/Mag); domyślnie 0
}
```
Wojownik: `{ chooseLevel = 10, directionPick = "firstPoint", branchPick = "firstPoint", side = { max = 1, maxRows = 3 },
touch = { rows = 2 }, keystoneMax = 1 }`. Łowca: `side = { max = 1 }` (bez limitu rzędu), `touch = nil`.

## 3. Reguły (Logic/Paths, nowy model)
1. Kupno rangi: klasa, ranga < maxRank, wolne punkty ≥ `cost`, poziom ≥ `row.level`, `need` spełnione, romb wolny.
2. Pierwszy punkt w pniu ustala `state.dir`. Pień innego kierunku: tylko dotyk (rzędy 1..touch.rows jednego kierunku,
   `state.touch` = jego id, `maxPoints`), inaczej `paths.error.otherDirection`. Podgałęzie innych kierunków: nigdy.
3. Podgałąź główna (`state.branch`): pierwszy punkt w podgałęzi kierunku głównego (`firstPoint`) albo `ChooseBranch`
   (`explicit`). Boczne: najwyżej `side.max`, tylko pierwsze `side.maxRows` rzędów, nigdy keystone/polish.
4. Zwornik: tylko podgałąź główna, ≤ `keystoneMax`. Polish: tylko z kupionym zwornikiem tej podgałęzi.
5. Zwrot rangi: nic powyżej nie traci wymagań (jak dziś); zwrot ostatniego punktu pnia czyści `state.dir`, ostatniego
   w podgałęzi głównej czyści `state.branch` (tylko gdy w bocznej nic nie zostało powyżej limitu).
6. `mainOf(character)` = `state.dir` (tytuł, plan statystyk, wagi przedmiotów, znak w drużynie). Nowe: `branchOf`.
7. Aktywne węzły: kupione, warunek broni/żywiołu spełniony, nie wyłączone przez `disables`. `variants` rozwiązywane
   przy liczeniu efektów (te same funkcje co dziś: hooks, passive, skillMods, auras, luck).
8. `DIP_*`, `TEAM_FULL_POINTS`, `MAIN_MIN_POINTS`, `CAPSTONES_MAX`, `SKILL_ROWS` nie dotyczą klas w nowym modelu.

## 4. Sieć i serwer
- Bez zmian: `BuyNode(nodeId)`, `RefundNode`, `ResetPaths`, `SetBreakpoint`. Nowe: `ChooseBranch(directionId, branchId)`
  (tylko `explicit`).
- Nowe błędy (`paths.error.*`, pl+en dodaje silnik): `otherDirection`, `touchUsed`, `touchRows`, `branchMain`,
  `sideMax`, `sideRows`, `keystoneOnlyMain`, `polishNeedsKeystone`, `bridgeOnly`, `chooseLevel`.
- Stan postaci: `path = { nodes, bp, dir?, branch?, touch? }` (dodatkowe pola w tym samym `PathState`, `cleanSet`
  je czyści / odtwarza z węzłów).

## 5. Migracja
- `TreeDef.version` różna od zapisanej (`character.treeVersion[classId]`) → wszystkie węzły tej klasy zwrócone
  (punkty wracają), `respecFree = true`, toast `paths.migrated` („Drzewko jest nowe. Punkty wróciły. Wybierz kierunek.”).
  Przełomy A/B umiejętności i punkty umiejętności bez zmian.

## 6. Okno (Mag) czyta z `Logic/PathView` (rozszerzane przez silnik)
`PathView.tree(character)` → `{ layout, dir, branch, touch, free, spent, directions = { { id, state = "main" | "touch" |
"open" | "locked", reasonKey?, trunk = rows, branches = { { id, state = "main" | "side" | "open" | "locked", rows } } } } }`,
każdy węzeł `{ id, rank, maxRank, cost, can = bool, reasonKey?, active = bool, inactiveKey?, drawbackKey?, kind }`.

## 7. Testy
- `tests/paths.spec.luau`: stare testy dla klas w starym modelu; nowe dla `TreeDef` (kształt, wyłączność, dotyk, boczna,
  zwornik, polish, koszt, most, warianty, disables, migracja). Każda klasa w nowym modelu: „na 100. nie da się kupić
  wszystkiego, kierunek główny + podgałąź główna się mieści” (asercja z danych, liczona automatycznie).
- Fixture: `tests/fixtures/tree.luau` = mała klasa testowa w nowym formacie (wzór dla klas).

## 7a. Poza zakresem silnika
- Licznik kierunku na HUD (prośba Maga): klasa robi sama przez `passive.hooks` + własny element HUD; silnik daje
  tylko `Paths.branchOf` / `mainOf`.

## 8. Kolejność
1. Silnik + fixture + testy na `main` (stare klasy działają jak dziś).  2. Klasy po kolei podmieniają swój plik.
3. Okno K czyta `PathView.tree`; do czasu przejścia klasy pokazuje stare drzewko.
