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
  color: string?,           -- kolor kierunku w oknie, "#RRGGBB" (Data bez Color3; UI robi Color3.fromHex)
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
  choice: boolean?,         -- romb w KAŻDYM rodzaju rzędu (≥ 2 węzły); rząd polish z ≥ 2 węzłami jest rombem sam
  -- choice  = skrót: zwykły rząd-romb, kup najwyżej JEDEN węzeł z rzędu (zwykle 2 węzły)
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
| `soon` | `true` = efekt węzła nie ma jeszcze kodu (hak bez odbiorcy): węzeł da się kupić, ale nic nie daje (`activeNodes` go pomija, z wadą i `disables` zwornika), okno: `inactiveKey = "paths.error.soon"` („Wkrótce”). Test odbiorców haków go pomija; lista klasy w `art/zespol/drzewka/<klasa>/BRAKI-HAKOW.md`. |
| `bridge` | `{ for: { string } }`: węzeł „most” w kierunku X, który mogą kupić TYLKO postacie, których kierunek główny jest na liście `for` (dla nich nie liczy się do limitu dotyku), najwyżej `layout.bridgeMax` mostów na postać. Właściciel kierunku X mostu NIE kupuje (`paths.error.bridgeOnly`). |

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
  bridgeMax: number?,          -- mosty (węzły z `bridge`) na postać; domyślnie 1 (`paths.error.bridgeMax`)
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
  `sideMax`, `sideRows`, `keystoneOnlyMain`, `polishNeedsKeystone`, `bridgeOnly`, `bridgeMax`, `chooseLevel`,
  `skillSoon` (tylko `inactiveKey`).
- Stan postaci: `path = { nodes, bp, dir?, branch?, touch? }` (dodatkowe pola w tym samym `PathState`, `cleanSet`
  je czyści / odtwarza z węzłów). `branch` = krótkie id podgałęzi (`"wall"`, nie `"tGuard.wall"`).
- `ChooseBranch`: `rate = 2`, `args = { "string", "string" }`; tylko gdy podgałąź główna nie ma jeszcze punktów.
- Rzucanie: `Paths.skillUsable` zwraca `cast.error.disabledByKeystone` dla umiejętności (bazowej albo z węzła)
  wyłączonej działającym zwornikiem (SkillService, pasek i okno czytają to samo).

## 5. Migracja
- `TreeDef.version` różna od zapisanej (`character.treeVersion[classId]`) → wszystkie węzły tej klasy zwrócone
  (punkty wracają), `respecFree = true`, toast `paths.migrated` („Drzewko jest nowe. Punkty wróciły. Wybierz kierunek.”).
  Przełomy A/B umiejętności i punkty umiejętności bez zmian.

## 5a. Doprecyzowania silnika (wdrożone 2026-12-15, `drzewka/silnik`)
- Punkty liczone wszędzie jako ranga × `cost` (`need`, `spent`, `free`, dotyk `maxPoints`, zwrot `points`). Stare węzły
  kosztują 1, więc stare reguły liczą tak samo.
- `pointsBonus` dochodzi od `layout.chooseLevel` (wcześniej i tak nic się nie kupi).
- Zwornik ponad `keystoneMax` → istniejący klucz `skills.error.capstoneTaken` (bez nowego klucza).
- Dotyk ponad `touch.maxPoints` → `paths.error.touchRows`. Dotyk od `fromRow`: `need` rzędu liczony od `need` rzędu
  `fromRow` (pierwszy rząd dotyku ma 0), punkty tylko w pniu tamtego kierunku.
- Most: `need` sprawdzany w punktach własnego pnia kupującego (scope ignorowany); węzeł z `bridge` dla kierunku spoza
  `for` (i nie właściciela) → `paths.error.bridgeOnly`, nawet w rzędach dotyku.
- Punkt w podgałęzi bez kierunku → `paths.error.need`; `explicit` bez wybranej głównej → `paths.error.branchMain`.
- Po zwrocie ostatniego punktu głównej (`firstPoint`) zostaje boczna w swoich limitach; odczyt (`branchOf`) wyprowadza
  wtedy główną z punktów (ta z zwornikiem/szlifem, potem z rzędami ponad `maxRows`, potem najwięcej punktów).
- Brak zapisanego `dir` / `branch` (stary zapis, admin) = wyprowadzenie z węzłów: kierunek z punktami w podgałęzi, inaczej
  najwięcej punktów w pniu (remis: niższy `order`); `touch` = pierwszy inny kierunek z punktami w pniu.
- Migracja: bez węzłów w obu zestawach zapisuje tylko wersję (bez toastu i `respecFree`); z węzłami `respecFree = true`
  na obu zestawach. Szablon postaci ma `treeVersion = {}`.
- `Paths.weaponTypesOf` zwraca też `element` (żywioł broni głównej, `Data/Elements.weaponElement`).
- Testy silnika: `tests/tree.spec.luau` (nie `paths.spec`), budżet na 100. liczony automatycznie dla każdej klasy z
  `Paths.treeOf(classId) ~= nil`.

### 5a2. Prośby klas (wdrożone 2026-12-15, `drzewka/silnik2`)
- Romb: `TreeRow.choice = true` w każdym `kind` (`choice` zostaje skrótem), rząd `polish` z ≥ 2 węzłami = romb sam;
  romb ma ≥ 2 węzły (asercja). Budżet na 100. i wszystkie liczenia biorą z rombu jeden (najdroższy) węzeł.
- Most: właściciel kierunku nie kupuje (`bridgeOnly`); `layout.bridgeMax` (domyślnie 1, ≥ 0) mostów na postać, kolejny
  → `paths.error.bridgeMax`, nadmiar (admin) wypada przy `cleanSet` (zostaje pierwszy w kolejności drzewka). Punkty
  w mostach nie wyznaczają kierunku. Budżet na 100. dolicza `bridgeMax` najdroższych mostów otwartych dla kierunku.
- Węzeł `kind = "skill"`, którego umiejętności nie ma w `Data/Skills`: ładuje się, można go kupić (punkty liczą się do
  `need`), nigdy nie działa (`activeNodes`); okno: `inactiveKey = "paths.error.skillSoon"` (też przed kupnem);
  `Paths.skillSoon(node)`. `paths.spec` pomija klasy w nowym modelu w testach starego kształtu i `SKILL_ROWS`.
- Klucze tekstów (`nameKey`, `descKey`) mogą się powtarzać (np. korona w każdej drodze); unikalne są tylko id węzłów.
- `DirectionDef.color` = `"#RRGGBB"` (asercja wzoru), w kierunku po `expand` i w `PathView.tree`.
- Okno: rzędy pnia innego kierunku pokazują `need` dotyku (od rzędu `fromRow` minus jego `need`), jak liczy `canBuy`.
- Haki, `modify`, aury i szczęście nowych klas idą przez te same funkcje (`passiveTotals`, `skillMods`, `auras`,
  `luck`); test na fixture (`tDuel_hook/mod/aura/luck`).

### 5b. API
- Dane: `Data/Paths.treeOf(classId)` / `.trees` (rozwinięte drzewo: `{ class, version, layout, directions }`), kierunek
  w `list` / `byId` / `byClass` jak `PathDef` z `tree = true`, `rows` = pień + rzędy podgałęzi (każdy rząd: `level`,
  `need`, `needScope`, `kind`, `branch` (nil = pień), `index` w swojej części, `choice`), `trunk`, `branches`
  (`{ id, fullId, nameKey, descKey, glyph, weaponLabel?, rows, first, reference? }`). `Data/Paths/Tree.expand` sprawdza
  kształt (asercje przy starcie).
- `Logic/Paths` (dla klas w nowym modelu; dla starych zwracają stare wyniki): `treeOf`, `isTree`, `mainOf` (= dir),
  `branchOf`, `touchOf`, `pointsFor(classId, level)`, `nodeCost`, `rowLevel`, `partPoints(nodes, path, branch?, below?)`,
  `rowsFor(classId, pathId?)` (RowInfo z `branch`, `at`, `scope`), `ranksIn` (punkty wg scope), `canBuy` / `canRefund`,
  `findNode(nodeId) -> (node, kierunek, rząd)`, `skillSoon(node)`,
  `buy(char, nodeId)` / `refundOne(char, nodeId)` / `withNodes(char, nodes)` (nowy `PathState`), `chooseBranch(char,
  dirId, branchId) -> (ok, err, state)`, `migrateTree(char) -> { path, other?, versions, respec }?`, `variantOf(node,
  weapons)`, `disabledOf(char, weapons) -> { nodes, skills }`, `treeProblem(char)`, `sourceOfTree(classId, treeDef,
  skills?)` (testy).

## 6. Okno (Mag) czyta z `Logic/PathView` (rozszerzane przez silnik)
`PathView.tree(character)` → `{ layout, dir, branch, touch, free, spent, directions = { { id, state = "main" | "touch" |
"open" | "locked", reasonKey?, trunk = rows, branches = { { id, state = "main" | "side" | "open" | "locked", rows } } } } }`,
każdy węzeł `{ id, rank, maxRank, cost, can = bool, reasonKey?, active = bool, inactiveKey?, drawbackKey?, kind }`.

Wdrożone: `PathView.tree(character, weapons?)` (weapons domyślnie z `character.equipment`; `nil` dla starej klasy) →
`{ layout, version, dir, branch, touch, free, spent, directions }`; kierunek `{ id, def, role, color?, state, reasonKey?,
points (pień), trunk, branches }`, podgałąź `{ id, def, nameKey, descKey, glyph, weaponLabel?, state, reasonKey?, points,
rows }`, rząd `{ index, at, level, need, have, kind, choice, nodes }`, węzeł jak wyżej plus `node` (z rozwiązanym
wariantem broni), `canRefund`, `refundKey?`, `bridge?`, `nameKey`, `descKey` (z wariantu), `glyph`.
`reasonKey` kierunku: `paths.error.chooseLevel | otherDirection | touchUsed`; podgałęzi: `chooseLevel | need |
otherDirection | sideMax` (albo `branchMain` przy stanie `open` w trybie `explicit`). `inactiveKey`:
`paths.error.soon | cast.error.disabledByKeystone | cast.error.pathWeapon | paths.error.level`.
`paths.error.skillSoon | cast.error.disabledByKeystone | cast.error.pathWeapon | paths.error.level`.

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

## 9. Jak przejść klasą (krok po kroku)
1. Przepisz `src/shared/Data/Paths/<Klasa>.luau`, żeby zwracał `TreeDef` (wzór: `tests/fixtures/tree.luau`):
   `version = 1`, `layout` (§2), `directions` (2–4), każdy kierunek z polami dawnego `PathDef` (bez `rows`) plus
   `trunk` (rzędy `{ level, need, kind, nodes }`) i `branches` (2–3, `{ id, nameKey, descKey, glyph, rows }`).
   Id węzłów `<kierunek>_<nazwa>`; rząd `keystone` = jeden węzeł `kind = "keystone"` z `drawbackKey`; `polish` tylko po
   zworniku; `skill` = węzły `kind = "skill"`. Koszty przez `cost`, wymogi broni przez `weapon` / `variants`.
   ```lua
   return {
     version = 1,
     layout = { chooseLevel = 10, directionPick = "firstPoint", branchPick = "firstPoint",
       side = { max = 1, maxRows = 3 }, touch = { rows = 2 }, keystoneMax = 1 },
     directions = {
       { id = "guardian", class = "Warrior", order = 1, role = "tank", nameKey = "path.guardian.name",
         descKey = "path.guardian.desc", titleId = "path_guardian", weapon = {},
         trunk = { { level = 10, need = 0, kind = "normal", nodes = { ... } }, ... },
         branches = { { id = "bastion", nameKey = "...", descKey = "...", glyph = "...", rows = { ... } }, ... } },
       ...
     },
   }
   ```
2. Umiejętności kierunku: `SkillDef.path` = id kierunku, `unlock` = poziom rzędu ze swoim węzłem `skill`.
3. Teksty: `path.<kierunek>.<węzeł>.name/.desc`, nazwy i opisy podgałęzi, `drawbackKey` zworników (pl + en).
4. `lune run tests/run.luau`: `tree.spec` sam sprawdzi budżet na 100. (kierunek + główna ≤ punkty, całość legalna >
   punkty), `paths.spec` dalej sprawdza stare klasy. Kształt pilnuje `Data/Paths/Tree.expand` (asercje przy starcie).
5. Haki / efekty nowych węzłów jak dziś (`passive.hooks`, `HOOK_RULES`); buildy wzorcowe w `BranchDef.reference`.
6. Gracze: przy wejściu `PathService` porówna `character.treeVersion[klasa]` z `version` i zwróci węzły (toast
   `paths.migrated`). Każda późniejsza przebudowa drzewka = `version + 1`.
7. Wiki i stare okno czytają `rows` jak dotąd (pień + podgałęzie po kolei); okno K przechodzi na `PathView.tree`.

Przykład z fixture (`tests/tree.spec.luau`): postać Warrior na 50. kupuje `tGuard_t1a` (kierunek `tGuard`), pień do 9
pkt, `tGuard_ward1` (główna `ward`), `tGuard_wall1` (boczna), a `tGuard_banner1` dostaje `paths.error.sideMax`;
`tFury_t1a` to dotyk (`touch = "tFury"`), potem `tDuel_t1a` → `paths.error.touchUsed`; zwornik `tGuard_wallKs` w głównej
`wall` wyłącza `tGuard_t1b` i umiejętność `charge` (`cast.error.disabledByKeystone`).
