# Audyt: Boss świata Hrimvald (lochy-R01, 2026-12-15)

**Werdykt:** walka i nagrody są przemyślane, ale wydarzenie nie zbiera ludzi: każdy serwer walczy osobno, o 10:00
w tygodniu nikogo nie ma, a gracz nie widzi, ilu was jest i po co warto przyjść.

## Stan teraz (co gracz robi i widzi)
1. Dwa razy dziennie, o 10:00 i 22:00 czasu polskiego, na każdym serwerze osobno budzi się Hrimvald w Kurhanie Praojca
   (Lodowe Szczyty, poziom 100). Stoi do 2 h, szał po 60 min.
2. Gracz dowiaduje się o nim: z banera 10 i 2 min przed startem i przy pojawieniu się, z linii w HUD
   (tylko od 10 min przed i tylko postać 70+), z korony na mapie i minimapie, z karty na mapie („Śpi · następny 22:00”).
3. Na Szczytach panel HUD na żelazie: pasek HP, faza 1–3, czas do odejścia, pasek przerwania zaklęcia, „Udział 12,5%”,
   „✓ Nagroda: tak” albo powód, przycisk „Prowadź”.
4. Walka: 8 ciosów (pięść, głaz, tąpnięcie, kolce, lawina, wspólny Kamień Rozbicia, 3 piętna naraz, Wieczna Zima do
   przerwania) i 4 stałe wzory (deszcz odłamków, mroźny oddech, oszczepy, ściany lodowca od fazy 2), pomocnicy w fazach 2–3.
   Kamień Rozbicia działa wg zasady złotego kręgu: każdy stojący w kręgu dostaje ok. 40 % HP niezależnie od liczby
   osób; pusty krąg zadaje każdemu ok. 120 % HP.
5. Po zabiciu karta nagrody: EXP (~25% poziomu), złoto, materiały, jeden przedmiot Heroiczny/Legendarny/Mityczny,
   czasem przedmiot Hrimvalda (Mityczny, związany); wkład mnoży szanse ×0,5–2. Po 30 walkach bez przedmiotu Hrimvalda
   jest on pewny (licznik szczęścia). Nieobecny dostaje paczkę pocztą.
6. Nagroda raz na konto na termin, od 70. poziomu; w kręgu nie ma PvP; osiągnięcia 1/10/50 walk (tytuł, aura), punkty
   przepustki i gildii.

## Problemy (od najważniejszego)
1. **Każdy serwer ma własnego bossa, a trzeba ~10 graczy 70+ naraz w jednym miejscu.** Na serwerze 50 osób rozsianych po
   poziomach 1–100 tylu wysokich graczy zwykle nie będzie, zwłaszcza po starcie gry. Nie ma sposobu, by zebrać się z
   innych serwerów (wyszukiwarka drużyn nie zna bossa świata, „Dołącz” działa tylko do znajomego). Według symulacji walki
   (poziom 99): 10 graczy 11,6 min, 5 graczy 23 min, ale mała grupa (7 osób i mniej) nie ma dość rąk, by przerwać
   Wieczną Zimę, i ginie.
2. **Godziny mijają się z graczami.** 10:00 w dzień roboczy to szkoła i praca, 22:00 to późno dla młodszych graczy
   Roblox. Najlepszy czas (17:00–21:00) jest pusty.
3. **Gracz nie wie, ilu was jest ani czy jest sens iść.** Panel pokazuje własny udział, ale nie liczbę walczących ani
   „potrzeba ~10”. Mała grupa zaczyna bić, nie przerywa Wiecznej Zimy, ginie i nie rozumie dlaczego.
4. **O wydarzeniu dowiadujesz się dopiero 10 min przed.** Panel „Minutniki” nie ma bossa (tylko zadania dzienne,
   tygodniowe i Elitę II ★★), linia HUD pojawia się w ostrzeżeniu, nie ma przypomnienia 30–60 min wcześniej.
5. **Główna przynęta jest niewidoczna.** Karta na mapie wymienia rzadkości i materiały, ale nie pokazuje przedmiotów
   Hrimvalda (Topór Praojca, Kostur Wiecznej Zimy…) ani licznika szczęścia (pewny przedmiot po 30 walkach). Licznik
   nie jest nigdzie pokazany.
6. **Brak sceny przebudzenia.** Bossy lochów dostały 2026-12-13 scenę wejścia (kamera, krąg run, ryk, karta tytułowa);
   Hrimvald po prostu pojawia się w pustym kurhanie. Róg słyszą tylko osoby z panelem.
7. **Brak własnego głosu.** Ryk, cios, śmierć i faza Hrimvalda to te same dźwięki co u wszystkich bossów.
   Olbrzym 100. poziomu brzmi jak Grimrok.
8. **Za dużo naraz w fazie 3 przy 20 osobach.** Z odstępów ciosów i wzorów wychodzi ok. 30 zagrożeń na minutę (część
   to wiele kręgów naraz). Do sprawdzenia w grze: przy 20 efektach klas telegrafy mogą ginąć.
9. **Drobne niespójności.** „8 przedmiotów, dwa na klasę”, a Łowca i Mag mogą wylosować tylko broń (płaszcz i szata
   są tylko u kowala); Wojownik i Kleryk mogą dostać duplikat. Opisy w danych i w dokumencie projektu wciąż mówią
   „co 3 godziny”. Boss nie leczy się w przerwie, więc przez 2 h mała grupa może go „wyginąć” na raty, wbrew zasadzie
   „pięciu nie wygrywa”.

## Propozycje
Wielkość pracy: S = mała zmiana, M = średnia, L = duża.

- **P1 Zbiórka na Hrimvalda (między serwerami).** Od 15 min przed startem na karcie i w linii HUD przycisk „Dołącz do
  walki”: przenosi na serwer świata z największą liczbą zapisanych graczy 70+ (do ~25 na serwer, potem następny).
  Efekt: zawsze 10–25 osób w kurhanie, wydarzenie naprawdę „masowe”. **L**, programista.
- **P2 Licznik w panelu.** „W kręgu: 7 · potrzeba ~10” (kolor: pomarańczowy do 7, żółty 8–9, zielony 10+), ta sama
  liczba w linii na innych mapach. Efekt: gracz wie, czy iść i czy czekać na innych. **S**, programista + projektant-ui.
- **P3 Przypomnienie i kalendarz.** W „Minutnikach” stała, zwinięta linia dla 70+ z najbliższym terminem
  (np. „👑 Hrimvald 18:00 · Szczęście 12/30”), dodatkowe ostrzeżenie 30 min przed, dźwięk rogu na całej mapie przy
  przebudzeniu. **S**, programista.
- **P4 Przynęta na karcie.** W karcie mapy i karcie nagrody: ikony 2 przedmiotów Hrimvalda dla klasy, „Szczęście
  12/30”, zasada „bez duplikatu, póki brakuje drugiego”. Zasady walki (6 linii) pod „Więcej ▸”. **S–M**,
  projektant-ui + programista.
- **P5 Przebudzenie jako scena.** Między terminami w kurhanie leży skuty lodem olbrzym (posąg z obecnego modelu); o
  czasie runy się zapalają, lód pęka, ryk, karta tytułowa (scena z lochów do ponownego użycia). **M**, vfx-artysta + programista.
- **P6 Własny głos Hrimvalda.** 4 dźwięki: niski ryk, kamienne tąpnięcie, pękający lód przy fazie, długi upadek.
  **S**, właściciel wgrywa, programista podpina.
- **P7 Godziny dla graczy (zmienia decyzję z 2026-10-20).** Dodać 18:00 i skrócić okno do 90 min; 10:00 zostawić
  w weekend. 18:00–19:30 nie wchodzi na Krwawy Księżyc ani turniej. **S**, balansista.
- **P8 Czytelność w tłumie.** Sprawdzić fazę 3 przy 20 graczach w grze; wzory Hrimvalda nad efektami graczy, w fazie 3
  nie więcej niż 2 wzory naraz. **M**, vfx-artysta.

## Co zostawić
- Wkład liczony z obrażeń, leczenia, tarcz i przejętych ciosów (tank i kleryk nie są stratni); mnożnik ×0,5–2.
- Pewny przedmiot Hrimvalda po 30 walkach, paczka pocztą dla nieobecnych, „raz na konto na termin”: uczciwe i odporne
  na skakanie po serwerach.
- Różnorodne mechaniki (wspólny cios w złotym kręgu, 3 piętna, zaklęcie do przerwania, ściany z luką): naprawdę inne
  niż bossy lochów.
- Kurhan z kamieniami runicznymi, przedsionek bez PvP, karta na mapie z „Prowadź”, osiągnięcia z tytułem i aurą.

## Pytania do właściciela
1. Czy robimy zbiórkę między serwerami (P1)? **Rekomendacja: tak**, bez niej boss będzie martwy po starcie gry.
2. Czy dodać termin 18:00 i skrócić okno do 90 min (P7)? **Rekomendacja: tak**, 10:00 tylko w sobotę i niedzielę.
3. Jeśli P1 nie teraz: czy boss może dostać mniej HP, gdy walczy mniej osób (zmienia decyzję S149 „nie zależy od
   liczby graczy”)? **Rekomendacja: dopiero, gdy P1 nie wystarczy.**

## Technicznie
- Dowody do problemów: (1) `WorldBossService` „no message between servers”, `PartyFinder.KINDS` bez „worldboss”;
  (2) `Data/WorldBoss.schedule.times = {10:00, 22:00}`; (3) `Logic/WorldBoss.Public` bez pola z liczbą walczących;
  (4) `Hud/TimerPanel.luau` (tylko dzienne, tygodniowe, Elita II), `schedule.warn = {600, 120}`; (5) `CreatureCards.worldBoss`
  (sekcja loot), brak `worldBossPity` w `src/client`; (6) `BossIntro` wysyła tylko `DungeonService`, `WorldBossArena`
  „between the occurrences the barrow stands empty”; (7) `Data/Sfx.luau:773–776` (`vs_boss_roar_1/2`,
  `vs_boss_attack_1`…); (9) `LootRules.craftOnly`, komentarz w `Data/Bosses` i DESIGN §15.6 „co 3 godziny”,
  `Logic/BossSchedule.luau` to wybór ciosu, nie harmonogram (myląca nazwa), `keepHp`.
- Wspólny cios: model walki liczy go po swojemu (`Balance.S149.split7`); do ujednolicenia z zasadą złotego kręgu
  obszaru (ok. 40 % HP dla każdego w kręgu, pusty krąg ok. 120 % HP).
- Dane: `src/shared/Data/WorldBoss.luau` (godziny, nagrody, f, pity), `Data/Bosses.luau:605–750` (ciosy, `enrageAfter`
  3600, `timeLimit` 7200, komentarz „every 3 h”), `Data/BossTuning.luau` hrimvald (wzory), `Data/HazardPatterns.luau:302+`.
- Logika: `Logic/WorldBoss.luau` (terminy, `canReward`, `factor`, `namedChance`, `panelOf`), `Logic/BossSchedule.luau`
  (wybór ciosu). Serwer: `server/Services/WorldBossService.luau` (osobno na serwer, `keepHp`, poczta).
- Klient: `Hud/WorldBossPanel.luau`, `WorldMap/CreatureCards.luau:486+`, `Screens/BossReward.luau`,
  `Hud/TimerPanel.luau` (brak bossa), `BossIntroController` (tylko lochy), `Data/Sfx.luau:773`.
- Model (Lune, `tests/Balance.bossFight`): L99 3/5/7/10/15/20 graczy = 33/23/16/11,6/7,7/5,8 min; L80 10 graczy 18 min.
  Przedmiot Hrimvalda średnio co 9,8 walki przy f=1 (11,3 przy f=0,5; 7,6 przy f=2); Mityczny 6% (3,8–8,6%).
