# Audyt: łup i nagrody z bossów lochów i elit (lochy-R01, 2026-12-15)

Werdykt: liczby są rozsądne i uczciwie pokazane, ale „legendarny drop” to dziś losowy przedmiot w worku pod nogami,
bez sceny, bez tożsamości bossa i bez ochrony przed pechem; do tego łup da się po prostu stracić.

## Stan teraz (co gracz robi i widzi)
1. Przy bramie i na mapie świata widzi „Próby dziś 1/3” (3 próby dziennie na bossa, porażka też się liczy) i swoje szanse: legenda 6 %, mityk 1 % (karta bossa pokazuje też 3 nazwane mityki).
2. Po zabiciu każdy zwycięzca dostaje własny worek (inni go nie widzą): 1 przedmiot + materiały (rzadki materiał regionu zawsze, Rdzeń Legendy 10–30 %, zwoje), 20 % szansy na błogosławieństwo, rzut na wierzchowca 1–2 %, strój klasy za pierwsze zwycięstwo.
3. Przedmiot: mityk 1 % → legenda 6 % → inaczej Unikat/Heroik. Każde kolejne zabicie tego dnia daje +1 pkt do obu szans (7/2, potem 8/3 %); o północy UTC licznik wraca do zera.
4. Worek leży 3 kroki od miejsca śmierci bossa: broń wbita w ziemię albo okuta skrzynka, poświata w kolorze rzadkości; legenda = pomarańczowy słup światła, mityk = wyższy czerwony słup, błysk ekranu, fanfara.
5. Cały serwer widzi baner „⚜ Ala: [Topór]!” (mityk „❖”), osobno „⚔ Ala: Grimrok pada!”.
6. W rogu karta „Pokonano: Grimrok” z EXP, złotem, linią „Legendarny przedmiot czeka w worku!” i szansą na następne; tabela walki pod „Szczegóły”. Odsłonięcie legendy (bonusy po kolei, „Załóż”) otwiera się dopiero z karty, nigdy samo.
7. Podział w drużynie: EXP i złoto z puli (5 osób = po 60 %), przedmioty osobiste, więc nie ma kłótni. Priorytet klasy przy podziale działa tylko dla zwykłych potworów.
8. Elity II: 1–2 przedmioty, ok. 2,5 % na legendę na zabicie (średnio co 40 zabić), tylko ze swoich 2–3 grup slotów.

## Realne liczby (symulacja 4000 postaci na bossa i klasę, szczegóły w „Technicznie”)
| Boss | 3 próby dziennie, wszystkie wygrane: 1. legenda | 1. mityk | 1 wygrana dziennie: 1. legenda | 1. mityk |
|---|---|---|---|---|
| Grimrok 20, Morvane 45, Azgor 70 | 11 zabić (~4 dni), mediana 8, pechowe 10 %: 25+ | ~50 zabić (~17 dni) | ~14 dni | ~100 dni |
| Vaelgrath 100 | 12 zabić (~4 dni) | ~77 zabić (~26 dni) | ~16 dni | ~330 dni |

Legenda pasuje do klasy w ~90 % (w ~43 % to broń). Nazwany mityk wypada w połowie mityków: ~100+ zabić, czyli gracz
praktycznie nigdy go nie zobaczy. EXP z bossa = 60 zwykłych potworów; dla 5 osób to 0,9 poziomu na Grimroku, ale już
tylko 0,3 poziomu na Vaelgrathcie.

## Problemy (od najważniejszego)
1. **Łup można stracić.** Po 60 s wszystkich wyrzuca z lochu, a worek trzeba podnieść ręcznie z 12 kratek. Pełny plecak = „część łupu została w worku” i po wyrzuceniu legenda przepada (nie ma poczty). Tylko płatny Auto-łup zbiera z daleka. (Dowód w „Technicznie”.)
2. **Brak ochrony przed pechem między dniami.** Licznik +1 % zeruje się o północy; co dziesiąty gracz czeka 25+ zabić (8+ dni) na pierwszą legendę, mityk z Vaelgratha przy 1 zabiciu dziennie to ~11 miesięcy. Miejsce na licznik pecha w zapisie gracza już istnieje, ale nic go nie używa. Boss świata Hrimvald ma gwarancję po 30 walkach, lochy nie. Karta mapy w kodzie mówi o „licznikach pecha”, których nie ma.
3. **Moment „wow” jest płaski.** Worek pod nogami zamiast sceny: brak napięcia przed odkryciem, legenda i mityk mają ten sam dźwięk, odsłonięcie trzeba kliknąć (to „odpowiedź domyślna” pytania UI 10, nie Twoja decyzja), karta zdradza wynik zanim gracz podejdzie.
4. **Łup bossa nie ma tożsamości.** Legenda z Grimroka to ten sam losowy przedmiot co z Elity II; jedyne „przedmioty bossa” to nazwane mityki (0,5 % na zabicie). Morvane nie ma nazwanego przedmiotu dla Wojownika i Maga (szata jest tylko z kuźni), Vaelgrath i Azgor nie mają broni dla Łowcy.
5. **Baner nie mówi skąd.** „⚜ Ala: [Topór]!” bez nazwy bossa; wariant z kapłanem Fortuny ma ten sam tekst, choć gra zna jego imię (oba teksty są identyczne).
6. **Luki poziomów bez bossa:** okna wejścia 10–29, 35–54, 60–79, 90–100; na 30–34, 55–59 i 80–89 nie ma żadnego bossa, a przedmiot bossa zawsze ma poziom bossa (legenda 20 przy wejściu na 10).
7. **Mityk świeci na czerwono** (słup, żar, czerwone światło i czerwony błysk całego ekranu): łamie zakaz czerwonych poświat, a czerwony błysk czyta się jak „dostałeś obrażenia”.
8. **Dokumenty rozjechane z grą:** DESIGN §5.5 mówi Elita II 45/50/5, gra 255/40/5 (Twoja zmiana z 2026-12-09); notatki podają inny limit niż gra i DESIGN §16 (3 próby dziennie na bossa).

## Propozycje
Wielkość zmiany: S = mała, M = średnia, L = duża.

- **P1 Skrzynia bossa z ceremonią** (M; programista, vfx-artysta, projektant-ui, animator). Zamiast worka na środku areny staje skrzynia każdego zwycięzcy. Podchodzisz, przytrzymujesz E przez 1 s: wieko drga, szpara świeci kolorem rzadkości (napięcie), potem przedmiot unosi się nad skrzynią; dla legendy i mityka samo krótkie odsłonięcie (3 s, karta z nazwą i „Załóż”, zamyka się samo). Karta w rogu przestaje zdradzać wynik („Twoja skrzynia czeka”). Efekt: każdy boss kończy się sceną, legenda ma swoją chwilę.
- **P2 Prawdziwa ochrona przed pechem** (S; balansista, programista). Użyć gotowego miejsca na licznik w zapisie gracza: każde zabicie bez legendy +1,5 pkt do szansy (bez zerowania o północy), legenda pewna przy 15. pustym zabiciu, mityk pewny przy 60. (Vaelgrath 90). Na karcie mały pasek „Pech: 7/15”. Efekt: najgorszy przypadek 5 dni zamiast 8+, każde puste wejście coś daje.
- **P3 Łup nigdy nie przepada** (S; programista). Gdy loch się zwalnia, nieotwarta skrzynia bossa (i wszystko, co się nie zmieściło do pełnego plecaka) trafia pocztą („Łup z Grimroka”); skrzynia mówi to wprost przed wyjściem. Efekt: zero „straciłem legendę”.
- **P4 Przedmioty z imieniem bossa** (M; projektant, balansista, pisarz, grafik-2d). Każdy boss: 1 nazwana legendarna broń na klasę (4) + 2 nazwane ozdoby; 1/3 legend z bossa to nazwane. Lista „Łup bossa” z ✓ przy zdobytych w bestiariuszu i na karcie lochu (zapis widzianych dropów już jest). Efekt: wiesz, po co wracasz: „brakuje mi Rozłupywacza Grimroka”.
- **P5 Legenda i mityk brzmią i świecą inaczej** (S; vfx-artysta, programista). Osobny dźwięk mityka (niski dzwon + chór), słup mityka złoty z białym rdzeniem i fioletowymi iskrami, bez żadnej czerwieni; błysk ekranu złoty zamiast czerwonego. Słup widać z daleka także drużynie (tylko światło, bez worka). Efekt: drużyna krzyczy „mityk!” zanim przeczyta czat.
- **P6 Baner z nazwą bossa i kapłanem** (S; pisarz, programista). „⚜ Ala zdobywa [Topór Szarży] z Grimroka!”, z Fortuną „…dzięki Fortunie Olka”. Naprawia błąd, przez który imię kapłana ginie.
- **P7 Pierwsze zwycięstwo = legenda — DO DECYZJI, duża zmiana balansu** (S w pracy, duża w skutkach; balansista). Pierwsze w życiu postaci zabicie każdego bossa daje pewną legendarną broń dla klasy (4 na całą grę, poza pulą szans). Uzupełnia „pierwszy cenny łup” z samouczka (ten jest tylko z pierwszego potwora). Efekt: każdy nowy gracz przeżywa moment legendy w pierwszym lochu. Koszt: pierwsza legenda przestaje być rzadka (dziś ~4 dni), szanse z P2 trzeba wtedy przeliczyć. Patrz pytanie 4.
- **P8 Osiągnięcia łupu** (S; projektant, pisarz). „Pierwsza legenda”, „Mityk”, „Komplet Grimroka (wszystkie nazwane)”; tytuły zamiast odłamków.
- **P9 Uporządkować dokumenty** (S; programista). DESIGN §5.5 (Elita II 255/40/5), opis karty mapy o „licznikach pecha” (zgodny dopiero po P2), notatka o limicie → 3 próby dziennie na bossa.

## Co zostawić
- Osobisty rzut każdego zwycięzcy (bez kłótni o łup) i „Łup drużyny” na karcie (u innych widać tylko od legendy).
- Uczciwe pokazywanie szans przy bramie, na mapie i na karcie; rosnąca szansa w ciągu dnia.
- Mityk zawsze pasuje do klasy, legenda w ~90 %; legenda zbroi tylko z kuźni (rzadkie materiały bossa zasilają kuźnię).
- Wygląd łupu na ziemi (broń wbita w ziemię, skrzynka z uchylonym wiekiem, pierścień run): dobra baza pod P1.
- Elity II jako drugie źródło legend (wolniejsze, z wybranych slotów): daje cel w jaskiniach.

## Pytania do właściciela
1. Limit: gra ma 3 próby dziennie na bossa (porażka też się liczy, reset o północy), notatki podają mniej. Czy zostaje 3? Rekomendacja: tak (przy 1 wygranej dziennie mityk to ~100 dni); poprawić notatkę.
2. Czy odsłonięcie legendy/mityka z bossa ma się pokazać samo na 3 s (bez klikania)? Rekomendacja: tak, tylko dla bossa (dziś to domyślna odpowiedź UI 10, nie Twoja decyzja).
3. Gwarancja (P2): legenda po 15 pustych zabiciach, mityk po 60 (Vaelgrath 90)? Rekomendacja: tak, jak u Hrimvalda.
4. P7: czy pierwsze zwycięstwo nad każdym bossem ma dawać pewną legendę? To duża zmiana balansu. Rekomendacja: raczej nie teraz; najpierw P2, a P7 dopiero gdy testy pokażą, że nowi gracze odpadają przed pierwszą legendą.

## Technicznie
- Dane: `src/shared/Data/LootTables.luau` (BOSS_ROLL 6/1/+1 %, BOSSES, ELITE2_SLOTS), `Data/Rarities.luau` (DROP_WEIGHTS, ITEM_DROPS, kolory, `announce`/`reveal`), `Data/LootRules.luau` (craftOnly zbroja), `Config.luau` (Boss.dailyRuns 3, BossLoot 0.8/0.5, LootLifetime 120, LootPickupRange 12, LevelLock.gap 10), `Data/Bosses.luau` (LEGENDARY_BLESSING_CHANCE 0.2, RELEASE_AFTER 60, ENTRY_GAP 10), `Data/Mounts.luau` BOSS_DROPS, `Data/Luck.luau`.
- Logika: `Logic/Loot.luau` (rollBossItem, chancesOf, bossChances), `Logic/PartyLoot.luau`, `Logic/LootLook.luau`, `Logic/LootFilter.luau`, `Logic/Exp.luau` (bossExpFor), `Logic/Tutorial.luau` (S155b, pierwszy cenny łup), `Logic/Bestiary.luau`, `Data/Achievements.luau` 154–165.
- Serwer: `Services/DungeonService.luau` 296–458 (reward), 229 (finish), `Services/LootService.luau` 113–206 (announceDrop, SpawnBag), 262 (Pickup). Martwe pole: `Types.luau:199 bossPity` (do P2). Utrata łupu: `DungeonService` RELEASE_AFTER 60 + `finish()`→`sendOut`, `LootService.Pickup` zasięg, brak poczty. Dźwięk `ui.loot.legendary` wspólny; `loot.announceLuck` = `loot.announce`; błysk mityka `#E5302A`; `PartyLoot.distribute` tylko zwykłe potwory.
- Klient: `Controllers/LootController.luau` 132–183 (słup), 419–448 (dźwięk/błysk), `UI/Screens/BossReward.luau`, `UI/Screens/DungeonWindow.luau`, `WorldMap/CreatureCards.luau` 600–660, `Data/Sfx.luau` 200–212.
- Teksty: `Localization/pl.luau` 1054–1062, 3613–3619, 4330.
- Symulacja: `/tmp/audyt/lochy-lup/sim/lup_sim.luau`, `exp.luau`, wynik `wynik.csv`.
