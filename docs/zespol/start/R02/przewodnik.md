# start-R02 · przewodnik (audyt „pierwsza godzina” P1, P2, P5, P8)

## Co zrobiono
- **P1 kolejność strzałki** (`Logic/StoryGuide.pick`): śledzony quest → zleceniodawca następnej fabuły → NPC do oddania
  → (fabuła czeka na poziom) quest poboczny w toku (cel z `QuestText.sideTarget`, inaczej NPC oddania) → następny quest
  rozpoczętego wątku → nowy wątek najbliższy poziomowi (złote przed szarymi) → dopiero inne złote „!” (kontrakty,
  tablice, bossy). `Pick` ma teraz `quest` i `why` = side/arc/arcNew/offer. Test z kontraktami WŁĄCZONYMI
  (`tests/storyguide.spec.luau`: zwiadowca z kontraktem stoi obok, strzałka i tak idzie do wątku).
- **P2 do poz. 20** (`Config.Onboarding.guideMaxLevel` 15 → 20). Wybór: koniec rozdziału I zamiast oddania narady
  warCouncil – jedna prosta liczba, obejmuje jaskinię (16) i loch Grimroka (18), gdzie gracze się gubią; przy 18–20
  prowadzi dalej do questu rozdziału II.
- **P8 żywa linia czekania** (`QuestTracker`): „Fabuła od poz. N · brakuje X%”, cienki pasek (EXP do poziomu fabuły,
  `StoryGuide.waitMissing`), pod spodem „→ nazwa questu” z `UI/StoryGuideState.Lead` (pisze `StoryGuideController`).
- **P5 trzy kamienie milowe** (`Data/Tutorial.GIFTS`): poz. 3 obrys-puls przycisku umiejętności (`LevelGiftController`,
  zdarzenie `LevelGift`) + 5 małych mikstur; poz. 7 `trail_scout` „Ślad Zwiadowcy” (istniejący rodzaj śladu, nowy
  wpis z ceną 0, `obtain.tutorial`, zakładany od razu, gdy slot pusty: `CosmeticService.WearIfFree`); poz. 10
  pożyczony koń `mount_horse` na 30 min gry (`MountService.Lend`, `character.mounts.loan`, `Logic/Mounts.loanView`),
  potem toast „Koń wrócił do stajni. Za N poz. własny!”. Bez EXP/złota/siły; stare zapisy liczą od swojego licznika.

## Decyzje
- Kosmetyk poz. 7 to nowy wpis w istniejącym systemie śladów (styl z istniejących tekstur liści i kurzu), bo wszystkie
  darmowe kosmetyki są przypisane do VIP / areny / paczek startowych i rozdanie ich zepsułoby ich wyjątkowość.
- Pożyczka liczy się tylko w świecie (tik 10 s), koń nie trafia do „posiadanych”, więc nie da się go ulepszać; od poz. 20 pożyczka nie działa.
- Powód balansu: `tools/balance_reasons.luau` `Tutorial:*` (2026-12-15).

## Pliki wspólne
Localization pl/en (blok `-- start-R02 przewodnik`), `Config.Onboarding`, `Net/Definitions` (LevelGift), `Types`
(MountLoan), `Data/Cosmetics`, `Data/CosmeticStyles`, `Logic/Mounts`, `MountService`, `MountController`,
`CosmeticService` (WearIfFree). **Wardrobe.luau** (obszar garderoby): tylko tekst „skąd” dla kosmetyku z prezentu
(poziom z GIFTS zamiast stałego 5) – 6 linii.

## Co zostało
- Brak przeglądu w Studio (wygląd obrysu, śladu, czas pożyczki na HUD). Licznik minut pożyczki nie jest pokazany w HUD.
