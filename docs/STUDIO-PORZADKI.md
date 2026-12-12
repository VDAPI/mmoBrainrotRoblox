# Porządki w miejscu Studio (lista dla właściciela, 2026-12-12)

Sprawdzone przez Studio MCP (tylko odczyt) w miejscu „Vaelthorn: Fantastyczne MMO RPG” 2026-12-12. Kod gry **nie czyta**
żadnej z tych rzeczy (grep po `src/`): gra bierze modele tylko z `ReplicatedStorage.Assets` (Monsters, Pets, Weapons,
Mounts, ClassLooks, Npcs, Kit, Gather, Layered, FaceLooks, Loot, Vfx, Sky). Usunięcie nie zmienia gry, a miejsce
otwiera się i zapisuje szybciej (Studio używa dziś ~1,7 GB).

**Jak bezpiecznie:** najpierw Ctrl+S (w miejscu czekają dzisiejsze peleryny), potem prawy klik na folder → *Save to File…* (kopia `.rbxm` na dysku, np. `D:\Dev\Graphics\_studio_kopie\`),
potem Delete, na końcu Ctrl+S. Historia wersji miejsca w Creator Hub też trzyma stan sprzed zmiany.

## Do usunięcia (z kopią na dysk)
| Gdzie | Co to jest | Rozmiar |
|---|---|---|
| `ServerStorage.RBX_ANIMSAVES` | zapisy edytora animacji (59 rigów: bossowie, potwory, klipy Mixamo „Standing…”, `X Bot`). Klipy są już w kodzie | **746 tys. obiektów** (największy) |
| `ServerStorage.bandit_duplicates (delete later)` | 15 kopii bandyty z Tripo | 18 tys. |
| `ServerStorage._StareImporty` | stare pety, stary strój wojownika, resztki VFX (przeniesione tu 12-09) | 6,3 tys. |
| `ServerStorage.Imports` | 23 surowe klipy Mixamo z importu | 5,2 tys. |
| `ServerStorage.SwapV2Backup` | kopie wrony, nietoperza, sępa, Teodora sprzed wymiany modeli | 1,3 tys. |
| `ServerStorage._ImportDuplicates` | podwójne importy (niedźwiedź ×3, wierzchowce, skorpion) | 1,2 tys. |
| `ServerStorage.KitBackup` | kopia jednego rekwizytu i jednego modelu Tripo | 254 |
| `ServerStorage.brownBear_old`, `youngFrostDragon_old`, `desertScorpion_old`, `caveSpider_rigid` | stare modele potworów | ~70 |
| `ServerStorage.Assets` | pusty folder | 0 |
| `ReplicatedStorage.Assets.Imports` | jeden model `bandit` z importu; leży w Replicated, więc **każdy gracz go pobiera** | 256 |

## Do sprawdzenia, potem usunąć
- `Workspace.RuchDoPublikacji`: 12 klipów ruchu postaci (`ruch_idle`, `ruch_walk`, `ruch_run`…, W08). Jeśli są już
  opublikowane (gra ma ich id w `Data/Locomotion`), folder jest zbędny; w Workspace i tak go nie widać w grze.
- `Workspace.Baseplate` i `SpawnLocation`: gra buduje świat sama; zostaw, jeśli Studio ich potrzebuje do testów.

Nie ruszaj: `ServerStorage.ServerPackages`, `__Rojo_SessionLock` (Rojo), `ReplicatedStorage.Packages`, `Shared`, `Assets`.

## Creator Hub (opcjonalnie)
Osierocone wgrania (stare atlasy z krwią i stare wersje) są wypisane w `docs/ASSETS.md` → szukaj „Osierocone”.
Archiwizacja w Creator Hub nic nie zmienia w grze.
