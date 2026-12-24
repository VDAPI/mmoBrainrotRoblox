# Mapa kodu (gdzie co leży)

Krótki przewodnik dla następnych sesji (porządki 2026-12-12). Zasady pracy: `CLAUDE.md`; przepisy „jak dodać X”:
`docs/JAK-DODAC.md` (grep po haśle). Ten plik mówi tylko, **gdzie szukać**. Nazwa systemu = nazwa pliku, więc zwykle
wystarczy `ls src/server/Services | grep -i <system>` i to samo w `Controllers`, `UI/Screens`, `Data`, `Logic`.

## Gra (`src/`, Rojo `default.project.json`)

| Folder | W grze | Co tam jest |
|---|---|---|
| `src/shared/Config.luau`, `Types.luau` | ReplicatedStorage.Shared | stałe gry i typy wspólne |
| `src/shared/Data/` (~260) | | **tabele**: przedmioty, potwory, mapy, questy, umiejętności, teksty, wygląd. Liczby balansu tylko tu i w `Config` |
| `src/shared/Logic/` (~410) | | **czyste funkcje** (działają w Lune, bez API Roblox): wzory walki, generatory map, UI-modele, krzywe |
| `src/shared/Util/` | | budowanie modeli z danych (`AvatarBuild`, `WeaponBuild`, `LookBuild`, `KitAssets`), `Locale`, `Loader` |
| `src/shared/Net/` | | `Definitions.luau` (każdy remote: typy, rate) + `init.luau` (`Net.On/Handle/Send/Invoke`, RequestGuard) |
| `src/server/Services/` (~85) | ServerScriptService.Server | **1 plik = 1 serwis** (`XService`), loader znajduje sam |
| `src/server/<Obszar>/` | | pomocnicze moduły dużych serwisów: `Arena`, `Tourney`, `Guild`, `Market`, `Leaderboard`, `BloodMoon`, `Social`, `Friends`, `Skills`, `Entities`, `Admin` |
| `src/server/World/` | | budowa świata: `WorldBuilder`, `TerrainWriter`/`CaveTerrainWriter`/`TownTerrainWriter`, `Prefabs`, `Layouts/` (areny, lochy) |
| `src/client/Controllers/` (~85) | StarterPlayerScripts.Client | **1 plik = 1 kontroler** (`XController`), np. walka/efekty, kamera, NPC, mapa |
| `src/client/UI/` | | `Theme`, `State` (stan gracza jako Fusion Value), `Text`, `Scale`, `Notify` (jedyne drzwi komunikatów), `NetCall` (wołanie serwera + toast błędu) i drobne stany HUD |
| `src/client/UI/Components/` | | wspólne klocki okien: `Button`, `Toast`, `InfoTip`, `Details`, `VendorShop`, `FoldRow`, `LookPreview`… |
| `src/client/UI/Screens/` | | okna i HUD (`Hud/`, `WorldMap/`, `BlacksmithWindow/`, `SkillsWindow/`, `PremiumShop/`…) |
| `src/client/Vfx/` | | efekty: `Library` (klocki), `SkillFx/<id>` (własne efekty każdej umiejętności, dane `Data/SkillFx/<id>`), `SgKit`/`LmKit`/`SkillFxKit` (narzędzia), `SgExtra` (efekty przełomów), `WkFx` (pętle aur, krytyk), `GroundTelegraph`, `HazardFx` |
| `src/client/Anim/` | | rigi i klipy kości: gracz (`BipedRig`), potwory (`QuadRig`, `FlyerRig`, `RigidRig`), NPC, pety, podglądy |

### Gdzie szukać systemu (serwer → klient → dane)
- **Walka, obrażenia, efekty statusów**: `CombatService`, `ResourceService`, `StatusEffectService`, `StatService` →
  `CombatFxController`, `TargetController` → `Data/Combat`, `Logic/Burn`, `Logic/Chill`, `Logic/BasicBlow`.
- **Umiejętności**: `SkillService` + `src/server/Skills/` → `SkillController`, `UI/Screens/SkillsWindow/` →
  `Data/Skills/`, `Data/SkillPools/`, `Data/SkillMotions`, `Data/SkillVfx`, `Vfx/Sg*`.
- **Potwory, bossowie, spawny**: `MonsterService`, `DungeonService`, `WorldBossService`, `HazardService` →
  `MonsterViewController`, `MobVizController` → `Data/Monsters`, `Data/Bosses`, `Data/Spawns/`, `Data/MonsterAssets`.
  Stada i patrole expowisk (prototyp otwartego świata, każda kraina osobno; pola spawnera w nawiasach):
  Łąki `Logic/GroundSpawns` + `Data/MeadowsGrounds` (`role`/`route`/`post`, `walk`, `Monster.SetPackGoal`/`hold`);
  Bór `Logic/PackMove` + `Data/HuntPacks` (`pack`, `Monster.SetPatrol`); Pustkowia `Logic/AshenPatrol` ←
  `WorldGen.packPlan` (`Logic/AshenGen/Grounds`), liczby `Data/Areas/ashen` `packs` (`patrol`, pauzy na punkt w
  `SetPatrol`); Szczyty `Logic/FrostPacks` + `Data/Packs/` (`herd`/`herdRoute`, `Spawns.herds`, `Monster.Follow`).
  Skróty górskie (S5, Wiszący Most, Szlak Olbrzymów): strażnicy i elity `Data/WayDangers` → `Logic/PassDangers`
  (`Spawns`, `post`), spadające kamienie `RockfallService`; teren, most, półka, kopce i Schronisko
  `Data/Terrain/Passes` → `Logic/PassTerrain` (`props`, `deckAt`) → `World/PassWriter`.
  Ile potworów żyje (S6): grupy serwera `Logic/SpawnerPlan`, budżet przy graczach `Logic/MonsterBudget` +
  `Config.MonsterBudget` (pomiar `tools/diag/monster_budget.luau`, `/monsters`).
  Boss świata: `Data/WorldBoss`, `Logic/WorldBoss`, zbiórka między serwerami `Logic/WorldBossGather`, HUD
  `Hud/WorldBossPanel` i linia w `Hud/TimerPanel`, karta `WorldMap/CreatureCards.worldBoss`.
- **Przedmioty, plecak, kowal**: `InventoryService`, `EquipmentService`, `BlacksmithService`, `LootService` →
  `ItemController`, `UI/Screens/BackpackPanel`, `BlacksmithWindow/` → `Data/Items/`, `Data/ItemTraits`, `Logic/ItemBest`.
- **Questy, zlecenia, dzienne**: `QuestService`, `SideQuestService`, `ContractService` → `QuestController`,
  `QuestJournal`, `QuestDialog` → `Data/Quests/`, `Data/QuestBudget` (+ `tools/quest_budget.luau`).
  Śledzenie (Prowadź / Śledź): `Logic/QuestFocus` → `UI/QuestTrack`; linia „Teraz”: `Logic/QuestGoal` →
  `UI/QuestText.goalLine`; kolory questów: `Data/UiPalette.mark`.
  Potwory questów i
  spotkania (Q-typy-zadan): `QuestSpawnService`, `QuestEncounterService` → `Logic/QuestSpawns`, `Data/QuestSpawnRules`
  (+ `tools/audit_quest_kills.luau`).
  Nazwane miejsca questów (Q-otwarty-swiat): `Data/QuestPlaces` → `Logic/QuestPlace` (+ `tools/quest_places.luau`).
- **NPC i sklepy**: `NpcService`, `ShopService` → `NpcController`, `UI/NpcWindow`, `Components/VendorShop` → `Data/Npcs`, `Data/Shops`.
- **Mapy, podróż, portale**: `WorldService`, `TravelService`, `ZoneService` → `WorldController`, `AreaController`,
  `UI/Screens/WorldMap/` → `Data/Maps`, `Data/Areas/`, `Data/Portals`, generatory `Logic/*Gen/`, `Logic/WorldGen/`.
  Pola wokół miasta (pierścień miasta i Dolina Młyńska): `Data/Farmland` (generuje `tools/maps/farmland_gen.luau`) →
  `Logic/Farmland` → `Logic/FarmBuild` (z `TownGen/Outside` i `LandGen`); podgląd `tools/maps/farmview.luau` + `farmtop.py`.
  Punkty orientacyjne otwartego świata (modele Blendera `world_*_01`): `Data/WorldModels` → `Logic/WorldModels` →
  `server/World/WorldModelWriter` (generator danych `tools/kit/world_models.py`). Podgląd miejsca z danych gry: `tools/maps/placeview.luau` + `.py`.
- **Wygląd postaci, garderoba**: `CosmeticService`, `CharacterService` → `UI/Screens/Wardrobe/` (`Model` = stan i
  czynności, reszta rysuje; kafelek `UI/Components/LookTile`, półka `Logic/WardrobeShelf`, układ `Logic/GearLayout.wardrobe`,
  projekt `docs/zespol/postac/OKNO.md`), `LookWindow` →
  `Data/ClassLooks`, `Data/LayeredOutfits`, `Data/Cosmetics`, `Data/CosmeticStyles` (wstęgi aur: `Logic/RibbonMotion`,
  `Util/RibbonLook`, `Controllers/RibbonController`, `Vfx/PreviewRibbons`), `Data/CosmeticLights` (światła:
  `Logic/LightMotion`, `Util/LightLook`, limit `Logic/WornLights`), `Data/WeaponFx` (podpisy efektów broni:
  `Logic/WeaponFxMotion`, `Util/WeaponFxLook`, `CosmeticFxController`, rendery `tools/postac/bron`), `Util/AvatarBuild`; ciało B i jego
  stroje: `Util/BodyB`, `Data/OutfitsB` (generuje `tools/postac/roblox_b.py`); ich barwniki: `Data/OutfitDyes`, `Logic/OutfitDye`,
  `tools/postac/barwniki.py`, `tools/studio/import_dyes.luau`; kolor barwnika w sklepach: `UI/DyeLook`.
- **Efekt awansu**: `Logic/LevelUpScene` (16 scen), `client/Vfx/LevelUpFx` (świat i garderoba), `EffectsController`, `tools/postac/awans/`
- **Ślady z kształtem**: `Logic/TrailWalk`, `Logic/TrailPieces`, `client/Vfx/TrailFx`, `client/Vfx/PreviewTrail`, `client/Controllers/TrailController`, `tools/postac/slady/`
- **Kreator i okno „Wygląd”**: `UI/Screens/CharacterSelect/Creator`, `UI/Screens/LookWindow` z tych samych części:
  `UI/Components/LookPicker/` (zakładki, kafelki, suwaki), `UI/Components/LookPreview` (rzutnia, kadry `Logic/LookShots`),
  układ `Logic/LookLayout`, miniatury `Data/LookTiles`, stroje startowe `Data/StarterOutfits`; projekt `docs/zespol/kreator/okno/OKNO.md`.
- **Sklep Robux, VIP, przepustka**: `MonetizationService`, `PremiumShopService`, `VipService`, `SeasonService` →
  `PremiumController`, `UI/Screens/PremiumShop/` → `Data/Products` (id produktów: `docs/SKLEP-ID.md`).
- **Społeczne**: `PartyService`, `GuildService`, `TradeService`, `MailService`, `AuctionService`, `FriendService`.
- **Arena, PvP, rankingi**: `ArenaService` + `src/server/Arena/`, `TourneyService`, `PvpService`, `LeaderboardService`.
- **Grafiki i dźwięki (id Roblox)**: `Data/UiArt`, `Data/UiArtSheets`, `Data/ItemIconSheets`, `Data/AudioIds`, `Data/VfxTextures`.
- **Teksty dla gracza**: `Data/Localization/pl.luau` i `en.luau` (zawsze oba).

## Testy (`tests/`)
- `lune run tests/run.luau` (~10,8 tys. testów); `*.spec.luau` + `Test.luau`. Modele balansu: `tests/Balance.luau`,
  `tests/SkillModel.luau`; skaner tekstów: `tests/TextScan.luau`; dane porównawcze: `tests/fixtures/`.
- Całość: `bash scripts/check.sh` (StyLua, Selene, luau-lsp, Lune, wiki keys).

## Narzędzia (`tools/`)
- **W użyciu przez CI / testy**: `balance_report.luau`, `balance_reasons.luau`, `quest_budget.luau` + `QuestBudgetGen`,
  `wiki_keys_diff.luau`, `wikidump.luau` + `WikiData/`, `WikiMaps/`, `WikiLooks.luau`, `lookdump.luau`,
  `rankings_fetch.luau` + `Rankings/`, `PerfCells.luau` + `perf_report.luau`, `TownCells.luau` + `town_perf.luau` (miasto), `fontcmap.luau`, `town_lamps.luau`,
  `arrivals.luau`, `contracts_gen.luau`, `shop_report.luau`.
- **Grafika i modele** (Python/Blender, na PC właściciela; biblioteka grafik `D:\Dev\Graphics`, zmienna
  `VAELTHORN_GRAPHICS`): `icons/` (atlasy, `braki.luau` = brakujące grafiki), `layered/` (stroje warstwowe),
  `kits/` (części strojów), `faces/`, `pets/`, `monsters/`, `weapons/`, `kit/` (domy, rekwizyty), `loot/`, `sky/`,
  `paint/`, `vfx/`, `anim/` (klipy), `studio/` (skrypty do wklejenia w Studio), `audio/` (wgrywanie dźwięków), `wiki-renders/`.
- **`maps/`**: podglądy map i jaskiń bez Studio (`regiondump`/`regionmap.py`, `regionview`, `cavedump`/`cavemap.py`)
  i generatory danych testów (`fixture_*.luau` → `tests/fixtures/`).
- **`quest_room.luau`**: wolne koło, dojście od drogi i plac obozu dla każdego miejsca zadania
  (`docs/zespol/swiat/MIEJSCA-MISJI.md`).
- **`world_audit.luau`** + `world_audit_mesh.py`: sprawdzenie ustawionych modeli świata (dojście, grunt, nakładanie) po
  każdej zmianie w `Data/WorldModels` lub terenie; uruchamiane ręcznie (`TRAP`: pułapka bez wyjścia, `pit=x,z`: jedno miejsce).
- **`diag/`**: jednorazowe diagnozy i zrzuty (`points_diag`, `boss_solo_diag`, `audit_first_hour`, `motionkeys`,
  `posedump`, `dump` (miasto), `classlooks_slots`). Uruchamiane ręcznie, nic od nich nie zależy.

## Grafiki i modele w repo
- `art/`: źródła tego, co jest wgrane do Roblox (atlasy `ui/`, ikony `icons/`, `face/`, `kits/`, `pets/`, `loot/`,
  `vfx/`, `paint/`). Duże surowe modele (`*.glb` w `assets/`) nie idą do gita.
- Nigdy do repo: klipy Mixamo i szablony Roblox (licencja), obrazki z krwią (`tools/icons/content_block.json`).

## Dokumentacja (`docs/`)
- Na start: `PROGRESS.md` (stan), potem grep w `DECYZJE.md` / `SESJE.md` (duże, nie czytać w całości).
- Kontrakty: `DESIGN.md` (+ `DESIGN-15..18`), `ARCHITECTURE.md`, `ROZWOJ.md` (klasy), `STATY.md` (przedmioty), `SILNIKI.md` (generatory map).
- Wygląd: `WYGLAD.md`, `WYGLAD-KLAS.md`, `UI-ZASADY.md`, `ANIMACJE.md`, `ANIM-WZORCE.md`, `ASSETS.md`, `GRAFIKA.md`,
  `wyglad/` (dziennik W, plany map, `BRAKI-GRAFIK.md` = jedyna lista brakujących grafik), `miasto/` (plan i narzędzia miasta: `tools/regen.sh` eksport planu B, `tools/render_top.py` render kontrolny z góry).
- Generowane: `BALANS.md` (`tools/balance_report.luau`), `PRZEDMIOTY.md` (wiki dump), `SKLEP-ID.md` (`tools/shop_report.luau`).
- Procedury do wklejenia: `sessions/` (`FIX.md`, `IMPORT-GRAFIK.md`, `IMPORT-MODELI.md`).
- `archiwum/`: wszystko, co już nie steruje pracą (stare prompty, listy testów po nocach, audyty); tylko grep.
- Kandydaci do uproszczeń: `UPROSZCZENIA.md`.

## Wiki (`wiki/`, Astro)
- Dane z gry: `npm run data` (= `tools/wikidump.luau`) → `wiki/src/data/*.json`; strony `wiki/src/pages`, treści
  `wiki/src/content`. Wszystko o wiki: `docs/WIKI.md`. Wdrożenie: GitHub Actions przy pushu na `main`.

## Poza repo
- Miejsce Roblox (`.rbxl`) na PC właściciela (lista śmieci do usunięcia: `docs/STUDIO-PORZADKI.md`): modele w `ServerStorage.Assets` / `Workspace`, Rojo serwuje kod
  (VDaPi PC: `D:\Dev\mmoBrainrotRoblox`, port 34872, autopull co minutę).
- Folder projektu (`/mnt/project-files/`): paczki do wgrania, plany, notatki z nocy.
- Głowa B: `Data/HeadB`, `Logic/HeadPieces`, `Util/AvatarBuild` („Head B”), modele `ReplicatedStorage.Assets.FaceLooks`.

## Przegląd miasta (render w chmurze, bez Studio)
`tools/cityview/`: miasto z prawdziwego kodu gry (`Util/KitAssets`, `Util/TownModels`, `Util/BlueprintBuild` w Lune) i z tych samych GLB,
render Cycles (`bpy`) z wysokości oczu gracza. Kopie modeli i pliki pośrednie: `/home/user/cache/kit/` (poza repo).
1. `python3 tools/cityview/glb_cache.py`: zbiera GLB (źródło każdego: `sources.json`); po nowej paczce modeli.
2. `python3 tools/cityview/library.py`: `kit.blend` i wymiary `sizes.json` (ok. 4 min); po kroku 1.
3. `lune run tools/cityview/export.luau [plik] [godzina]`: układ miasta do `city.json` (7 s); po każdej zmianie danych miasta. Drukuje modele,
   których brak (stoją za nie klocki generatora).
4. `python3 tools/cityview/render.py [kadr ...]`: 1600x900, ok. 80 s na kadr; kadry w `shots.json` (`--list`), domyślnie wszystkie, do
   `/mnt/project-files/zespol/miasto/przeglad/` (`--out`). `--quick` podgląd 10 s, `--eye X Z --look X Z` dowolne miejsce, `--plan X Z SZER`
   widok z góry, `--day` dzień, `--design` modele zestawu przodem tak, jak zakłada `Data/Kit` (bez obrotu o 180, który robi Import 3D).
Nie rysuje: napisów na szyldach, traw `DecorController`, dymu, posągów mistrzów, gór na horyzoncie. Ściany są jednostronne jak w Roblox.
