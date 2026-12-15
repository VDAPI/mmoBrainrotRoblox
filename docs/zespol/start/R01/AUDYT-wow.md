# Audyt: momenty „wow” w pierwszych 10 minutach (start_wow, R01, 2026-12-15)

Werdykt: elementy spektaklu są (słup światła przy awansie, słup przy pierwszym łupie, trafienia z iskrami i liczbami), ale pierwsze minuty to spacer po mieście bez walki i bez obrazu świata, a najlepsze chwile chowają się w małych komunikatach.

## Stan teraz (oś czasu nowego gracza, szacunek z kodu, bez Studio)
1. **0:00–2:00** ekran wczytywania, wybór klasy i wygląd w kreatorze (inne audyty).
2. **~2:00** gracz stoi na rynku przy fontannie. Brak ujęcia „oto świat”: pierwszy obraz to podpowiedź „ruszaj się”.
3. **~2:30** rozmowa z kapitanem, potem pierwsza scenka: przelot nad miastem, tytuł „Vaelthorn” i 2 zdania kapitana. To samo co przed chwilą powiedział w oknie („kupcy przestali dojeżdżać”).
4. **~3:00–5:00** zlecenia w mieście: lekarka (wypij miksturę), kowal (ulepsz przedmiot na +1), brama na wschód. Około 660 studów marszu i 4 rozmowy.
5. **~5:00** Łąki, scenka z Mirą, zadanie „zabij 5 królików”. Pierwsza walka to bierne, małe zające (`passive`, rozmiar 0,5).
6. **~5:30** pierwsze zabicie: worek z łupem i słup światła w kolorze rzadkości, w środku Heroiczna kopia trzymanej broni. Po podniesieniu mała karta w rogu; okno odkrycia dopiero po „Szczegóły”.
7. **~6–8 min** pierwszy awans: słup światła, fanfara, napis „Poziom 2! +N pkt statystyk”. Do tego napisy o punktach umiejętności, prezencie i odblokowaniu.
8. **~10 min** koniec samouczka: zamiast okna z 7 dniami nagród pojawia się tylko napis „Nagroda dnia czeka: ☆”. Wątek fabuły (szron, Ilvar) zaczyna się dopiero przy poz. 7 (ruiny wieży).

## Problemy (od najważniejszego)
1. **Pierwsza walka dopiero po ~5 min.** Gry Roblox tracą graczy właśnie wtedy. Najpierw idą 4 zlecenia w mieście, a samouczek ataku czeka na łowisko. Dowód: `Quests/Main.luau:139-187` (arrival→healer→smith→portal→firstHunt), `Logic/Tutorial.luau:66-73` (attack ma `travel`).
2. **Brak sceny otwarcia.** Pierwszy obraz po stworzeniu postaci to fontanna i podpowiedź. Scenka przychodzi dopiero po rozmowie z kapitanem i nie pokazuje gór, Łąk ani zagrożenia. Dowód: `Data/Cutscenes.luau:152-161` (`ch1_open` na `accept` questa arrival, ujęcie `city`). Teksty powtarzają okno questa: `pl.luau:5812` i `pl.luau:5686`.
3. **Awans to tylko napis, który potrafi zniknąć.** Napis „Poziom N!” jest zwykłym komunikatem typu „sukces”. W walce taki komunikat czeka do 10 s, a potem przepada. Na PC widać naraz 2 komunikaty, na telefonie 1, a przy awansie przychodzą 3–4 naraz (poziom, punkty umiejętności, prezent, odblokowanie). Dowód: `EffectsController.luau:314`, `NoticeQueue.luau:172` (HOLD toast 10), `Notify.luau:8` (walka trwa 6 s po ataku), `UnlockController.luau:49`, `TutorialService.luau:297`.
4. **Pierwszy cenny łup nie robi wrażenia.** Wygląda tak samo jak broń w ręce (ten sam model, tylko inny kolor rzadkości). Okno odkrycia nie otwiera się samo. Dodatkowo kowal minutę wcześniej kazał ulepszyć startową broń na +1, a nowa broń przychodzi z +0, więc ulepszenie od razu idzie do kosza. Dowód: `Logic/Tutorial.luau:366-396` (ta sama `defId`, bez `up`), `LootController.luau:504-566`, `Quests/Main.luau:159-168`.
5. **Brak celu „na jutro”.** Okno nagrody dnia nie otwiera się już samo. Skrzynia z 7. dnia daje w 85% przedmiot Unikatowy, czyli słabszy niż Heroik, którego gracz dostał w 6. minucie. Nigdzie nie widać, co czeka dalej (tytuł na poz. 5, loch, wierzchowiec na poz. 20). Dowód: `LoginRewardController.luau:104`, `Data/LoginReward.luau:24,59`, `Logic/Unlocks.luau:33-37` (tylko 3 wpisy, pokazane dopiero po fakcie).
6. **Zagadka fabuły zbyt późno.** Szron, herb i Ilvar pojawiają się przy poz. 7 i później. W pierwszych 10 minutach nie widać żadnego zagrożenia, które ciągnęłoby historię dalej. Dowód: `Quests/Main.luau:246` (frostRuins, poz. 7).
7. **Pierwsze zabicie bez osobnego momentu.** Zwykły dymek i „+EXP · +złoto” jak przy setnym. Królik nie oddaje, więc brak emocji. Dowód: `MonsterViewController.luau:386`, `Monsters.luau:107-115`.

## Propozycje
- **P1 Scena przybycia (20 s, pomijalna) przed pierwszym sterowaniem.** Przelot od ośnieżonych szczytów nad Łąkami i murami do rynku, tytuł „Vaelthorn”. W połowie przelotu nad miasto nadlatuje mroźny wiatr i cień smoka (zapowiedź Vaelgratha), dzwon na wieży, a potem kamera wraca za plecy gracza. Na gotowych scenkach i kinowych pasach z wejść do bossów; `ch1_open` skrócona do 1 zdania. *Efekt:* „wow” w 1. minucie i pytanie „co to było?”. **M**, programista + vfx-artysta + pisarz.
- **P2 Pierwsza walka do 2. minuty.** Na rynku lub przy bramie mini-napad (np. 3 gobliny-złodzieje z workami złota, zgodnie z zasadą frakcji) albo wcześniejsze wyjście za mury. Lekarka i kowal przechodzą za pierwsze polowanie. Do uzgodnienia ze `start_godzina` i `start_samouczek`. *Efekt:* gracz od razu czuje walkę. **M**, projektant + programista + balansista.
- **P3 Awans jako moment.** Złoty pas na górze ekranu na 2,5 s („POZIOM 3”), który zbiera w jednym miejscu punkty, prezent i odblokowanie. Nie czeka w walce i nie zasłania środka. Słup światła i fanfara zostają. *Efekt:* awans zawsze widać i nie zalewa ekranu napisami. **S**, programista + projektant-ui.
- **P4 Pierwszy cenny łup z prawdziwego zdarzenia.** Lepszy model broni (wariant wizualny o oczko wyżej), na karcie przycisk „Załóż” od razu, a przy pierwszym łupie okno odkrycia otwiera się samo (zmienia decyzję UI 10 z 2026-11-10, tylko ten jeden raz). Ulepszenie przenosi się na nową broń albo zadanie kowala idzie po łupie. **S**, programista + grafik-2d.
- **P5 Pasek „Następna nagroda”.** Cienka linia pod paskiem doświadczenia, np. „Poz. 5: tytuł + zwoje ▸”, „Poz. 20: wierzchowiec ▸”. Szczegóły pod (i), a dla wierzchowca podgląd 3D (nie kręci się sam). **S**, projektant-ui + programista.
- **P6 Cel na jutro.** Raz pierwszego dnia, po samouczku, okno nagrody dnia otwiera się samo z widoczną skrzynią z 7. dnia. Skrzynia daje co najmniej Heroik. Przy wyjściu z gry lub przy poz. 5 jedno zdanie: „Jutro: dzień 2 i loch z poz. X”. **S**, balansista + projektant-ui.
- **P7 Pierwsze zabicie i pierwsza umiejętność.** Przy pierwszym zabiciu krótki rozbłysk, moneta i dźwięk „pierwsza krew” (bez krwi). Przy pierwszej umiejętności karta z jej nazwą i krótki pokaz. **S**, vfx-artysta + programista.

## Co zostawić
- Słup światła przy awansie (5 stylów) i fanfarę `ui.levelup`.
- Słup przy pierwszym łupie, napis „Coś błyszczy!” i to, że łup jest przypisany do postaci.
- Odczucie trafień: liczby, krytyki z wyskokiem, chwilowe zatrzymanie przy krytyku, iskry zależne od materiału, wychylenie trafionego, dymek przy śmierci.
- Prezenty na poz. 2–10 (bez EXP i złota) oraz lejek onboardingu (kroki 1–17) do mierzenia, gdzie gracze odpadają.
- Scenki: pomijalne, do obejrzenia z dziennika, z muzyką nastroju.
- Wejścia do bossów jako wzór spektaklu dla P1.

Wygląd miasta i Łąk (to, co gracz widzi w scenie przybycia) robią osobne wątki: P1 powinna użyć ich najlepszych widoków.

## Pytania do właściciela
1. Czy pierwsza walka ma być przed zleceniami w mieście (napad na rynku lub wyjście za mury od razu)? **Rekomendacja:** tak, napad 3 goblinów przy bramie w 1.–2. minucie.
2. Czy przy pierwszym cennym łupie okno ma się otworzyć samo (wyjątek od decyzji z 2026-11-10)? **Rekomendacja:** tak, tylko ten jeden raz na postać.
3. Czy w scenie przybycia pokazać cień smoka jako zapowiedź finału? **Rekomendacja:** tak, sam cień i ryk, bez modelu.

## Technicznie
- Scenki: `src/shared/Data/Cutscenes.luau:152-161`, `src/client/Controllers/CutsceneController.luau`, `Config.Cutscene` (`Config.luau:731`), kino: `Vfx/Cinematic`, `BossIntroController`.
- Start: `Data/Town/city.luau:369` (spawn -30,-4), NPC `Data/Npcs.luau` (captain -22,46; healer -142,50; blacksmith -100,-26), brama wschodnia `city.luau:28-37` (304,0).
- Questy startowe: `Data/Quests/Main.luau:139-260`. Samouczek: `Logic/Tutorial.luau:66-73`, `Data/Tutorial.luau`.
- Awans: `server/Services/LevelService.luau:84`, `client/Controllers/EffectsController.luau:44-160,293-316`, `UnlockController.luau`, `TutorialService.luau:234-300`.
- Komunikaty: `client/UI/Notify.luau:8,108-135`, `shared/Logic/NoticeQueue.luau:172-183`.
- Pierwszy łup: `TutorialService.luau:125-157`, `Logic/Tutorial.luau:358-396`, `LootController.luau:426-447,504-566`, `UI/Screens/LegendReveal.luau`.
- Nagroda dnia: `Data/LoginReward.luau`, `LoginRewardController.luau:98-113`. Odblokowania: `Logic/Unlocks.luau`.
- Walka: `CombatFxController.luau`, `MonsterViewController.luau:386`, `Data/Sfx.luau:206-213`.
