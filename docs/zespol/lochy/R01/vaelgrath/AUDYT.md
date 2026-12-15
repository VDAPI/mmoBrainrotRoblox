# Audyt: Boss Vaelgrath, Smok Mrozu (Leże Vaelgratha, lvl 100)

Werdykt: smok ma piękne leże i bogaty zestaw ataków, ale w drużynie finał gry trwa niecałe 2 minuty, a w fazie 3 zabija niewidzialna reguła, której gra nigdzie nie tłumaczy.

## Stan teraz (co gracz robi i widzi)
1. Wchodzi przez bramę w kształcie smoczej paszczy, a potem idzie krótkim korytarzem prosto na arenę. Loch to tylko arena (okrąg 74 kroków) i mały przedsionek, bez sal i potworów po drodze.
2. Leże jest dopieszczone: lodowe kolce dookoła, zamarznięty skarb, poprzednicy zamrożeni w ścianach, gniazdo pod dziurą w kopule, cztery ogniska na kręgach roztopionej skały.
3. Faza 1 (100–70%): smok chodzi po ziemi, zieje mrozem, smaga ogonem, kładzie lodowy grobowiec (oznaczony gracz odchodzi od drużyny) i lodową kometę (wszyscy w złotym kręgu dzielą cios).
4. Faza 2 (70%): okrzyk „Zrywa się zamieć!”. Smok wznosi się 14 kroków w górę i wisi w miejscu 12 s, nie można go trafić. Pojawia się 8 smoczych pomiotów, które go osłaniają. Po lądowaniu napis „Vaelgrath ląduje: atakuj!”. Do tego lawina z kul śniegu i grad z nieba.
5. Faza 3 (35%): okrzyk „Lodowiec odpowiada smokowi!”. Od tej chwili co 3 s każdy, kto stoi dalej niż 9 kroków od ogniska, dostaje cios bez ostrzeżenia. Dochodzą lodowy pierścień, Zero Absolutne (trzeba przerwać obrażeniami) i druga fala pomiotów.
6. Trudność (model z umiejętnościami, poziom 99): solo 10,2 min i przegrana (ściana furii 9,3 min), 2 graczy 3,6 min, 3 graczy ok. 1,9 min. Fazy przy 3 graczach: 30 s, 45 s (w tym 10 s zawisu), 35 s, plus kilka sekund przejść.
7. Nagroda: przedmiot do własnej torby, 3 nazwane przedmioty (dla Wojownika, Kleryka i Maga), Mityk 0,3%, wierzchowiec 1%, materiały do legendarnych przepisów. Po zadaniu fabularnym przerywnik z Cierniem Vaela w lodzie, tytuł i śnieg w mieście.

## Problemy (od najważniejszego)
1. **Faza 3 zabija regułą, której nie widać.** Burza nie ma ani telegrafu, ani napisu. Jeden cios co 3 s zabiera Magowi 36% życia, Wojownikowi 24%, więc trzy ciosy z rzędu to śmierć. Okrzyk fazy nie mówi, co robić. Gracz, który pierwszy raz przyszedł do finału, ginie i nie wie dlaczego. Dowód: skrypt bossa i symulacja walki (szczegóły w sekcji „Technicznie”).
2. **Finał gry jest za krótki w drużynie.** Przy 3 graczach walka trwa ok. 1,9 min, a cel dla każdego bossa lochu to 4–5 min. Teraz to tyle co z Azgorem (1,9) i krócej niż z Grimrokiem (3,5). Zero Absolutne (odnowienie 36 s) pojawia się w fazie 3 raz albo wcale. Fale pomiotów przy 3 graczach padają w 2 s. Ostatni boss lochu nie ma momentu kulminacji.
3. **Za dużo naraz i mylące nazwy.** W 35 s fazy 3 jest około 10 rodzajów zagrożeń (oddech, zamieć, pierścień, lawina, kometa, Zero Absolutne, grad, kule mrozu, burza, przyspieszenie). Nazwy się mieszają: na pasku czaru pojawia się „Zamieć”, a lecą „Lodowe Komety”. „Lodowa Kometa” to z kolei coś innego, złoty krąg do dzielenia ciosu. Okrzyk „Zrywa się zamieć!” pada wtedy, gdy smok startuje do lotu.
4. **Lot nie jest lotem.** Smok wisi w miejscu (podniesiona wysokość), jest nietykalny, a drużyna przez około 10 s czeka. To miał być najbardziej smoczy moment walki.
5. **Brak własnego głosu.** Wszyscy czterej bossowie lochów mają ten sam ryk, cios, śmierć, gong fazy i tę samą muzykę walki. Ryk Vaelgratha to dźwięk umiejętności gracza. Tematycznie dubluje się z Hrimvaldem: oba lodowe, oba mają lawinę, mroźny oddech i bladoniebieskie telegrafy na śniegu.
6. **Słaby powód do powrotów.** Łowca nie ma żadnego nazwanego przedmiotu Vaelgratha. Jest jedno osiągnięcie („Pokonaj”), bez wyzwań mistrzowskich. Cierń Vaela, wokół którego kręci się fabuła („Cierń wie, gdzie uderzyć”), w walce nic nie robi. Wierzchowiec w danych to biały koń z lodowymi rogami, a model to bezskrzydły smok.

## Propozycje
Wielkość pracy: S = mała zmiana, M = średnia, L = duża.

- **P1 Czytelna burza (S, programista + projektant-ui + vfx-artysta).** Okrzyk fazy 3 zmienić na „Burza mrozu! Stań przy ogniu.”. Nad graczem poza ogniem pokazać pasek wychłodzenia (3 kratki, jedna na tick, bez obrażeń przy pierwszej i drugiej kratce, pełny cios dopiero przy trzeciej). Przy starcie fazy ogniska rozbłyskują, a kręgi roztopionej skały dostają błękitny brzeg, bo błękit w telegrafach znaczy „bezpieczne miejsce” (płomień w środku to tylko dekoracja, bez pomarańczowego wnętrza, które znaczy „uciekaj”). Efekt: gracz rozumie regułę za pierwszym razem i ma 6 s na reakcję.
- **P2 Kulminacja finału (M, balansista + projektant).** Celem dla 3 graczy jest 4–5 min (jak u każdego bossa lochu), nie 2. Na makiecie: F1 60 s, lot 30 s, F2 60 s, F3 90 s, finisz ok. 20 s, razem ok. 4,3 min. Nie robić tego samym życiem bossa (2 graczy by wtedy nie zdążyło przed szałem), tylko scenami o stałym czasie: prawdziwy lot (P3) i finisz „Wbij Cierń” przy 10% (P5), plus życie ×1,3–1,5 tylko od 3 graczy wzwyż. Decyzja „solo trudno, w drużynie do zrobienia” zostaje.
- **P3 Prawdziwy lot w fazie 2 (M/L, animator + programista + vfx-artysta).** Smok okrąża arenę, dwa razy przelatuje nad nią z oddechem wzdłuż pasa (telegraf linii, gracze uciekają w bok) i ląduje w losowym miejscu z falą uderzenia. Wtedy nikt nie czeka bezczynnie, bo lot zamienia się w uniki.
- **P4 Jedna myśl na fazę i porządek w nazwach (S, projektant + pisarz).** Faza 1 to „ziemia” (oddech, ogon, grobowiec), faza 2 „niebo” (lot, grad, kometa), faza 3 „ogień i lód” (ogniska, pierścień, Zero Absolutne). Z fazy 3 zdjąć kule mrozu z tła. Nazwy: zamieć staje się „Gradem Lodu”, kometa zostaje jedna i dzieli cios, okrzyk fazy 2 to „Vaelgrath wzbija się w powietrze!”.
- **P5 Cierń Vaela jako finisz (M, pisarz + programista + animator).** Przy 10% smok pada na ziemię, a na środku pojawia się przycisk „Wbij Cierń” (dla każdego gracza, 5 s). Po nim przerywnik „Cierń Vaela tkwi w ranie”, który już istnieje. Za pierwszym razem pełny, potem skrócony. Fabuła i walka łączą się w jedno.
- **P6 Własny głos smoka (S, właściciel wgrywa CC0 + programista).** Osobny ryk, oddech, upadek i własny utwór walki dla finału. Paleta inna niż u Hrimvalda: głęboki granat i zorza w fazie 3 zamiast bladego błękitu.
- **P7 Powody do powrotów (S/M, projektant + balansista).** Nazwany przedmiot dla Łowcy (np. łuk z żebra smoka). 3 wyzwania z tytułem lub kosmetykiem: „Nikt nie zamarzł w burzy”, „Zero Absolutne przerwane za każdym razem”, „Smok poniżej 3,5 min”. Ujednolicić opis wierzchowca z modelem (smok, nie koń). Bez pay2win: nagrody wyzwań wyłącznie kosmetyczne.

## Co zostawić
- Leże: kręgi roztopionej skały o promieniu dokładnie 9 kroków, równym promieniowi bezpiecznej strefy burzy. To świetna wskazówka w świecie gry, wystarczy ją ogłosić (P1).
- Bramę-paszczę smoka i wejście z kartą tytułową.
- Mechanikę drużynową: podział ciosu, oznaczenie, przerwanie czaru. Każda wymaga współpracy.
- Trudność solo zgodną z decyzją z 2026-12-09. Na poziomie 100 nie da się przerosnąć bossa, więc solo zostaje przegraną, a to jest spójne.
- Przerywnik z Cierniem, tytuł, śnieg w mieście, zmianę barwy w fazach 2 i 3, ruchomą szczękę i głowę modelu.

## Pytania do właściciela
1. Czy finał przy 3 graczach ma trwać 4–5 min zamiast 2? Rekomendacja: tak, przez sceny lotu i finiszu, a nie przez samo życie bossa.
2. Czy robimy prawdziwy lot dookoła areny (więcej pracy animatora), czy zostaje zawis? Rekomendacja: lot, tylko w fazie 2.
3. Czy dodać finisz „Wbij Cierń” przy 10%? Rekomendacja: tak, krótki i przy kolejnych walkach skrócony.

## Technicznie
- Dane: `src/shared/Data/Bosses.luau:458-604` (ataki, fazy, fale 86/87, szał 480 s); `Data/BossTuning.luau:13` (burza 3,9), `:77-96` (tarcza, dystans), `:156-176` (zamiana zamieci i lawiny na wzory, grad i kule w tle); `Data/HazardPatterns.luau:247-303`.
- Skrypt: `src/server/Entities/BossScripts/vaelgrath.luau` (lot przez podniesienie wysokości bioder o 14 na 12 s, burza bez telegrafu co 3 s, promień 9).
- Arena: `World/Layouts/dungeon_frostpeak.luau`, `Data/CaveShapes.luau:1061-1092`, `Logic/CaveDress/DragonLair.luau`.
- Wygląd i ruch: `Data/MonsterAssets.luau:461` (model sztywny, styl „wyvern”), `Data/BipedStyles.luau:2403+`, `Data/BipedRigs.luau:240`, `Data/BossMotions.luau:156-190` (ryk = `skill.bloodlust`), `Data/MonsterLooks.luau:544`.
- Dźwięk: `Data/Sfx.luau:634` i `:773-777` (wspólne nagrania wszystkich bossów), `Data/Music.luau:51` (jeden utwór `boss`).
- Teksty: `Localization/pl.luau:1886-1889, 1923-1940, 1958-1961, 2074`.
- Nagroda: `Data/LootTables.luau:375-394`, `Data/Items/Uniques.luau:185-202` (brak Łowcy), `Data/Achievements.luau:157`, `Data/Mounts.luau:156-171` i `:296` kontra `Data/QuadRigs.luau:577`.
- Burza: `windup = 0` w skrypcie bossa, tekst `boss.vaelgrath.phase3`; cios burzy w modelu 0,24–0,36 maks. HP.
- Model: `tools/diag/boss_solo_diag.luau` i mój `/tmp/audyt/lochy-vaelgrath/vg_audit.luau` (fazy i cios burzy).
- Na marginesie, dla audytora ogólnych lochów: `Config.Boss.dailyRuns = 3`, a w pamięci zapisano „boss raz dziennie na postać”.
