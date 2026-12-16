# start-R02 · samouczek (audyt „pierwsza godzina”: samouczek P1–P4, P6–P9; wow P2, P4)

## Co zrobiono
- **Napad goblinów na targu** (P1, wow P2): quest `arrival` = „przegoń 3 gobliny-złodzieje” (kill goblinScout, obszar
  `cityRaid`). Serwer stawia graczowi jego własne 3 gobliny poz. 1 (hp×0,45, atk×0,55, nazwa „Goblin Złodziej”) przy
  straganach (x 58, z 14), tylko gdy quest ich chce i gracz jest w mieście; tylko właściciel może je bić i tylko jego
  atakują, także w zielonej strefie. Pierwsze zabójstwo daje pierwszy cenny łup.
- **Łańcuch**: arrival → portal (od kapitana) → firstHunt → healer (od Miry) → smith → gearUp (od kowala) → wolves.
  Lekarka i kowal po pierwszym polowaniu, +1 idzie na nową broń (wow P4). quest_budget: tabela bez zmian.
- **Kroki** (P2/P3): ruch + kamera (P7, 60° obrotu) → kapitan → atak → umiejętność → podnieś łup (strzałka na worek)
  → załóż broń. Mikstura to podpowiedź przy HP < 60% do pierwszego wypicia (`state.potion`).
- **Tekst za strzałką** (P4): gdy strzałka prowadzi gdzie indziej niż cel kroku, karta mówi „Idź za złotą strzałką:
  {cel}” (`Tutorial.followName`, test zgodności). Cel questa napadu w trackerze = „Targ”.
- **Jedna strzałka** (P6): samouczek nie odpala już ścieżki NavController, tylko złotą strzałkę.
- **Koniec** (P8): karta „PIERWSZE KROKI · 6/6 ✓”, dźwięk `ui.achievement`, linia celu „Na 5. poziomie: tytuł, …”.
- **Nazwa** (P9): osiągnięcie poz. 10 „Na szlaku” / „On the Trail”.
- **Pierwszy łup** (wow P4): karta ma „Załóż”, okno odkrycia otwiera się samo (raz na postać, bo łup jest raz).
- Krok 1 czeka na atrybut gracza `VaelIntroDone` (scena przybycia), max 30 s.

## Pliki
Data/Tutorial, Logic/Tutorial, Logic/TutorialRaid (nowy), server/TutorialRaid (nowy), TutorialService,
TutorialController, Hud/TutorialHint, LootController (pierwszy łup), UI/QuestText (cel `cityRaid`), Quests/Main,
Entities/Monster, MonsterService, CombatService, SkillService (po 1–3 linie), AdminCommands, Localization (blok
`-- start-R02 samouczek` + zmiany kluczy samouczka i questów 1–6), testy: tutorial, tutorialraid (nowy), story,
dialogue, hudreveal, shorttext3.

## Decyzje
- Gobliny napadu są prywatne (atrybut `RaidOwner`, `Monster.lockedFor`), bez nowego potwora w Data/Monsters.
- Zapisy w trakcie questów 1–6 (mainLast) przechodzą wg nowej kolejności; LEGACY_ORDER bez zmian.
- `Tutorial.indexOf.backpack` zostaje aliasem kroku „atak” (HudReveal odsłania plecak i umiejętności z walką).

## Zostało
- Przegląd w Studio: miejsca goblinów między straganami, tempo walki 3 goblinów vs świeża postać, obrót kamery na
  telefonie (czy kamera sama się nie obraca przy chodzeniu).
