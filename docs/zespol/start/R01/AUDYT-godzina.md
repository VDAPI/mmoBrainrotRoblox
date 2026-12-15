# Audyt: pierwsza godzina gracza (koniec samouczka → poziom 15)

Audytor: start_godzina · runda audyt-R01 · 2026-12-15 · dział „Świat i questy”. Audyt z kodu i danych, bez Studio.

## Stan teraz (co gracz robi i widzi)
1. Po samouczku złota strzałka (przewodnik fabuły) prowadzi do poziomu 15: najpierw do celu śledzonego questu, potem do
   osoby z następnym questem fabularnym, a gdy fabuła czeka na poziom, do najbliższego NPC ze złotym „!” albo „?”.
2. W trackerze, gdy fabuła czeka: szara linia „Fabuła od poz. X”, pod nią „Teraz: questy poboczne (złote !)”.
3. Treści jest dużo: na poz. 1–15 jest **16 questów fabularnych, 24 poboczne (8 wątków z NPC i nagrodą do wyboru
   na końcu) i 15 kontraktów łowieckich** (po jednym na każdy poziom). Fabuła prawie nigdy nie stoi: quest można wziąć
   2 poziomy wcześniej.
4. Tempo (model balansu, Wojownik, sama walka z odpoczynkiem): poz. 5 po ok. 13 min, poz. 10 po ok. 42 min,
   **poz. 15 po ok. 90 min walki**. Gdy doliczyć rozmowy, kursy miasto–Łąki i zbieranie, poz. 15 to ok. 2 h. Po
   „pierwszej godzinie” gracz ma zwykle poz. 9–11.
5. Pierwsze nagrody: przy pierwszym zabitym potworze wypada niebieska (Heroiczna) broń, przy queście 6 większy plecak,
   na poz. 3 pierwsza umiejętność na pasku, na poz. 4–14 koniec każdego wątku pobocznego daje wybór 1 z 3 przedmiotów
   klasy. Wierzchowiec dopiero od poz. 20.
6. Prezenty za poziomy 2–10 (bez 5): mikstury, kamienie powrotu, błogosławieństwa. Widać je tylko jako dymek „Prezent
   za poz. X: …”. Na poz. 5 tytuł i paczka.
7. Po rozmowie z NPC okno samo otwiera się ponownie, gdy ten NPC ma coś jeszcze (łańcuch okien).
8. Fabuła rozdziału I („Znak Mrozu”): przybycie z planszą rozdziału, potem 6 questów „zabij/zbierz” u Miry; pierwszy
   ślad mrozu (szron na ruinach) dopiero na poz. 7, imię Ilvara na poz. 12.

## Problemy (od najważniejszego)
1. **Strzałka „poboczna” prowadzi do kontraktów, a nie do wątków.** Gdy fabuła czeka, strzałka szuka najbliższego NPC ze
   złotym „!” na mapie. Kontrakt łowiecki jest dostępny na każdym poziomie i daje złote „!” zwiadowczyni Mirze, tablicy
   i Łowczemu. Na Łąkach strzałka wskaże więc zawsze Mirę (kontrakt), a nie karczmarza czy młynarkę z historią. Test
   tego nie łapie, bo wyłącza kontrakty. Gracz dostaje „zabij 10 wilków” zamiast opowieści.
   Dowód: `Logic/NpcMarks.luau:96-101`, `Logic/Contracts.luau:219-229` (zwiadowca regionu = dający kontrakt),
   `Logic/StoryGuide.luau:119-121`, `tests/storyguide.spec.luau:17` (`contract = { done = MAX_LEVEL }`).
2. **Haczyk fabularny przychodzi za późno.** Pierwsze ok. 30–35 min to króliki, wilki, kły, dziki, zioła (questy 5–10).
   Pierwszy „dziwny” moment (szron w środku lata) jest na poz. 7, a pierwsze nazwisko złoczyńcy na poz. 12 (ok. 1,5 h).
   Do tego 8 z 16 questów fabularnych 1–15 to „zabij/zbierz z potworów”. Dowód: `Data/Quests/Main.luau:180-238`,
   `docs/FABULA.md` §2.2 (wiersze 5–11).
3. **Strzałka gaśnie na poz. 15, a rozdział trwa do 20.** Najtrudniejsze kroki (Jaskinia Mchów 16, loch Grimroka 18,
   narada 16) gracz robi już bez prowadzenia. Dowód: `Config.luau:600` (`guideMaxLevel = 15`), `Main.luau:347-389`.
4. **Awans to sterta dymków.** Na parzystym poziomie naraz: „Poziom X! +5 pkt”, punkt ścieżki, punkty umiejętności,
   1–2 prezenty, a na 10 jeszcze odblokowanie lochu: do 6 dymków w kilka sekund, każdy znika po 4–7 s.
   Dowód: `EffectsController.luau:264-281, 314`, `TutorialService.luau:289-300`, `UnlockController.luau:46-52`.
5. **Prezenty nie cieszą.** 8 paczek to głównie mikstury i kamienie (mikstur gracz ma też z questów: 5+10+10+5+5…).
   Nic, co widać na postaci albo co zmienia zabawę. Dowód: `Data/Tutorial.luau:39-48`, `Main.luau:146, 233`.
6. **Fałszywy sygnał na poz. 10:** dymek „pierwszy loch otwarty. Szukaj go na mapie.”, a boss Grimrok ma poz. 20 i jest
   celowo trudny solo; fabuła wysyła tam dopiero na 18. Dowód: `Logic/Unlocks.luau:24-35`, `Data/Bosses.luau:780`
   (`ENTRY_GAP = 10`), `pl.luau:11515`.
7. **Linia „Fabuła od poz. X” jest szara i ogólna.** Nie mówi, ile brakuje ani co konkretnie zrobić teraz.
   Dowód: `QuestTracker.luau:866-882`, `pl.luau:2975-2976`.
8. **Dużo kursów miasto–Łąki.** 8 z 9 wątków pobocznych 1–19 zaczyna się u NPC w mieście i większość też tam się kończy; fabuła
   wraca do miasta na poz. 7 i 12. Każdy kurs to brama, portal i ok. 200 kroków do Miry. Dowód: `Side.luau` (giver/turnIn
   wątków farm, pond, forest, mill, road, quarry, goblins), `Npcs.luau:217-240`.

## Propozycje
- **P1. Strzałka do wątków, nie do kontraktów** (S, programista). Kolejność wyboru w trybie „pobocznym”: quest poboczny
  w toku → następny quest wątku, który gracz zaczął → nowy wątek na jego poziom → dopiero kontrakt. Test z kontraktami
  włączonymi. Efekt: gracz trafia na historie i nagrody do wyboru, a kontrakty zostają dodatkiem.
- **P2. Przewodnik do końca rozdziału I** (S, programista). `guideMaxLevel` 15 → 20 albo do oddania narady
  (warCouncil). Efekt: strzałka prowadzi przez jaskinię i loch, czyli tam, gdzie gracz najłatwiej się gubi.
- **P3. Zwiastun w 10. minucie** (M, pisarz + vfx-artysta). Na queście „portal” albo „firstHunt”: oszroniony trop na
  trakcie, zamarznięty zając, postać w szarym płaszczu na wzgórzu, która znika w szronie (krótka scena, 5–8 s).
  Mira wtrąca jedno zdanie. Efekt: „wow” i pytanie „co to było?” w pierwszych minutach, nie po pół godzinie.
- **P4. Karta awansu zamiast dymków** (M, projektant-ui + programista; makieta_1). Jedna żelazna karta u góry ekranu na
  3–4 s: „Poziom 10”, rząd ikon tego, co przyszło (punkty, prezent, odblokowanie), przycisk „Rozdaj ▸”. Szczegóły pod (i).
  Efekt: awans jest świętem, a nie spamem; nic nie zasłania walki (karta się zwija).
- **P5. Mniej prezentów, ale widocznych** (M, projektant + balansista + grafik-2d). Zamiast 8 paczek 3 kamienie milowe:
  poz. 3 pierwsza umiejętność z pokazem, poz. 7 kosmetyk widoczny na postaci (np. szal zwiadowców Miry), poz. 10
  „pożyczony koń” na jedną trasę questu na trakt bandytów (smak wierzchowca przed 20, bez stałego konia). Bez EXP,
  złota i siły, czyli bez łamania decyzji „tylko wygoda”.
- **P6. Uczciwy dymek o lochu** (S, programista + pisarz). Odblokowanie lochu pokazywać na poz. 16 (quest jaskini) albo
  zmienić tekst: „Loch Grimroka: zalecany poz. 18, najlepiej w drużynie”.
- **P7. Mniej „zabij X” w questach Miry 1–6** (M, pisarz + projektant). Połączyć króliki/wilki/kły/dziki w 2–3 questy z
  jedną nitką (wilki schodzą ze wzgórz, bo coś je wygania z północy) i dodać jeden cel „inny” (trop, pułapka, ratunek).
- **P8. Żywa linia czekania** (S, projektant-ui). „Fabuła od poz. 8 · brakuje 40%” z cienkim paskiem i pod spodem nazwa
  konkretnego questu, do którego prowadzi strzałka. Efekt: gracz wie, ile i po co grinduje.

## Co zostawić
- Złota strzałka z priorytetem samouczek > fabuła i wyłączaniem jej razem z „ukryj strzałkę”.
- Pierwszy drop: niebieska broń przy pierwszym zabiciu. To najlepszy moment „wow” pierwszych minut.
- Gęstość treści: 9 wątków z własnym NPC, czynnościami innymi niż walka (świece, płot, sieć, kłody) i wyborem nagrody.
- Łańcuch okien NPC, rozmowy z dobrą odpowiedzią, Mira i sierżant jako towarzysze w questach eskorty.
- Zasada „prezenty bez EXP i złota” (tempo i ekonomia 1–20 bez zmian).

## Pytania do właściciela
1. Czy złota strzałka ma prowadzić do końca rozdziału I (poz. 20)? **Rekomendacja: tak** (P2).
2. Czy na poz. 10 dać graczowi jednorazową przejażdżkę pożyczonym koniem w queście (stały koń dalej od 20)?
   **Rekomendacja: tak**, to tani „wow” i zachęta do celu na 20.
3. Czy zamienić paczki mikstur na 3 widoczne nagrody (umiejętność z pokazem, kosmetyk, przejażdżka)? **Rekomendacja: tak.**

## Świat ciągły (inny wątek)
Gdy miasto stanie w dolinie Łąk, quest „portal” i logika strzałki „ta mapa, inaczej miasto” muszą przejść na współrzędne
świata; kursy miasto–Łąki staną się krótkim spacerem bez ładowania, co samo poprawi pierwszą godzinę (problem 8).

## Technicznie
- Przewodnik: `src/shared/Logic/StoryGuide.luau` (pick, 3 kroki), `src/client/Controllers/StoryGuideController.luau`,
  `src/shared/Config.luau:599-601`, test `tests/storyguide.spec.luau`.
- Znaczniki NPC: `src/shared/Logic/NpcMarks.luau` (kontrakty 96-101), `src/shared/Logic/Contracts.luau:204-229`.
- Questy: `src/shared/Data/Quests/Main.luau:138-389` (rozdz. I), `Side.luau` (wątki 1–19), `Contracts.luau` (RULES).
- Prezenty i awans: `src/shared/Data/Tutorial.luau:31-48`, `src/server/Services/TutorialService.luau:237-300`,
  `src/client/Controllers/EffectsController.luau:264-315`, `UnlockController.luau`, `src/shared/Logic/Unlocks.luau`.
- Tracker: `src/client/UI/Screens/Hud/QuestTracker.luau:850-882`; łańcuch okien `Controllers/QuestController.luau:183-218`.
- Tempo: `docs/BALANS.md` „Tempo: model okna od 1. poziomu (S91)” (suma h poz. 1–14 ≈ 1,5), `Data/QuestBudget.luau`
  (mnożnik EXP potworów 0,59–0,65 na poz. 4–19: kto pomija questy, grinduje wyraźnie wolniej).
- Fabuła: `docs/FABULA.md` §1 i §2.2.
