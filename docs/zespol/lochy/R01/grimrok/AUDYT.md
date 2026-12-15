# Audyt: Boss Grimrok, Wódz Goblinów (Komnata Grimroka, Łąki, lvl 20)

Werdykt: boss ma dobry charakter (goblin z tasakiem, topory, bomby, tarcza z goblinów), ale jako **pierwszy boss gry** wali w gracza wszystkim naraz, a jego jedyna mechanika drużynowa (Głaz Wodza) uczy złego nawyku. Do tego wszyscy bossowie mają ten sam ryk i tę samą muzykę.

## Stan teraz (co gracz robi i widzi)
1. Quest główny „Grimrok” (lvl 18) od Zwiadowczyni Miry; brama obozu wojennego w Jaskini Mchów (bębny, pomarańczowy ogień); wejście od lvl 10 z drużyną.
2. Teleport do komnaty, 5 s odliczania, scena przybycia (boss wyrasta na środku areny, ryk, kamera). Tron w północnej niszy stoi pusty.
3. Arena: płaskie koło ziemi, ok. 100 studów wolnej przestrzeni (totemy na promieniu 56, galerie z bębnami nieosiągalne). Żadnych przeszkód.
4. Faza 1 (100–70 %): Zamach (stożek w tanka), Skok (krąg na losowym + pierścień wstrząsu do przeskoczenia), Rozłupanie Ziemi (pęknięcie po linii), topory za uciekającym, krąg pod stojącym w miejscu > 5 s. To 5–6 rzeczy już w pierwszej minucie.
5. Faza 2 (70 %): 8 zwiadowców naraz, boss nietykalny na środku i rzuca wachlarz 5 toporów co 5 s; potem bomby co 11 s i Głaz Wodza (dzielony cios w złotym kręgu).
6. Faza 3 (35 %): Wir ostrzy + 4 topory dookoła, +25 % szybkości, druga fala 8 goblinów. Szał po 8 min, potem „furia” (ściana ok. 9,3 min).
7. Nagroda: 1 przedmiot na gracza (3 unikaty Grimroka), materiały, 2 % na wierzchowca, osiągnięcie „Upadek Grimroka” (1 zabójstwo), scena z ostatnimi słowami o „panu z północy”.

## Problemy (od najważniejszego)
1. **Głaz Wodza karze za to, czego uczy.** Napis: „Wszyscy do złotego kręgu!”. Liczby: w kręgu cios dzieli się na osoby (21 ÷ n), pusty krąg = każdy dostaje 25 %. Dla 1, 2 i 3 graczy **ucieczka z kręgu jest lepsza** (solo: w kręgu 177 % HP Wojownika L20 = śmierć, poza 44 %; 2 graczy: 71 % vs 35 %; 3: 39 % vs 30 %). Opłaca się dopiero od 5 osób, a bossy są robione dla 2–5 graczy, najlepiej 3 (liczby z modelu walki gry, szczegóły w „Technicznie”).
2. **Za dużo naraz jak na pierwszego bossa.** W fazie 1 sześć zagrożeń, w fazie 2 jeszcze 3 nowe, nic nie jest wprowadzane po kolei; ataki mają nazwy, ale wskazówkę „co zrobić” dostają tylko mechaniki drużynowe. Gracz ginie i nie wie od czego. W Margonem/WoW pierwszy boss uczy 1–2 rzeczy.
3. **Solo nie do zrobienia na poziomie questa, a gra tego nie mówi.** Model: solo L19 z umiejętnościami 16,7 min przy ścianie furii 9,3 min (przegrana), L23 ok. 10 min, L25 8,6 min (na styk); 2 graczy 6,7 min, 3 graczy 3,5 min (w celu ok. 3–4 min dla 3 graczy, wspólne ustalenie dla pierwszego bossa). Zgodne z decyzją właściciela (2026-12-09), ale brama i quest nie mówią, ilu graczy wziąć, a quest mówi tylko „Nie idź sam”.
4. **Brak własnego dźwięku.** Ryk, cios, śmierć i gong fazy to te same dźwięki dla wszystkich bossów, jedna muzyka „boss” dla wszystkich lochów. Pęknięcie, ryk i wir używają dźwięków umiejętności graczy (Prowokacja, Okrzyk bojowy, Wir ostrzy): gracz słyszy „swojego” Wojownika.
5. **Arena nie gra.** Pusta płaska misa, tron i galerie z bębnami to tylko tło: boss nie schodzi z tronu, gobliny nie zeskakują z galerii, bębny nie grają na zmianę fazy. Nie ma za czym się schować przed wachlarzem toporów.
6. **Faza tarczy to czekanie.** 8 goblinów naraz (stała liczba, dwa razy w walce) i boss stoi nietykalny; dla 1–2 graczy to najdłuższy, najnudniejszy kawałek.
7. **Niespójności danych i tekstów:** wierzchowiec nazywa się „Bojowy Warg”, a w danych gry to koń; faza 2 „wzywa wojowników”, a przychodzą zwiadowcy; opis w skrypcie bossa mówi „4 gobliny co 20 s” (dane: 8 raz na fazę); jeden komentarz o brakującym dźwięku ataku jest nieaktualny; Głaz używa ogólnego ruchu skoku, choć boss ma własny.
8. Jedno osiągnięcie (1 zabójstwo) i brak celu po pierwszym razie poza łupem i 2 % na wierzchowca.

## Propozycje
Wielkość zmiany: S = mała zmiana, M = średnia, L = duża.

- **P1. Naprawić Głaz Wodza** (balansista, S): cios liczony na osobę: w kręgu każdy ok. 40 % HP niezależnie od liczby graczy, pusty krąg = ok. 120 % HP dla każdego (zabija); ta sama zasada u wszystkich bossów z kręgiem, także solo. Solo też ma uciekać DO kręgu. Efekt: mechanika uczy tego, co mówi napis. (Wspólne ustalenie obszaru: Azgor, Vaelgrath, Hrimvald tak samo.)
- **P2. Grimrok jako „szkoła bossów”** (projektant + programista, M): faza 1 tylko Zamach i Skok; faza 2 dochodzą Rozłupanie i bomby; faza 3 Głaz i Wir. Przy pierwszym użyciu każdego ataku (tylko przy pierwszym zabiciu postaci) krótki pasek pod paskiem bossa: ikona + 3 słowa („Skok: wyjdź z kręgu”). Efekt: gracz rozumie, czego uczy się na kolejnych bossach.
- **P3. Jasna informacja o drużynie** (projektant-ui + pisarz, S): na karcie bramy i w queście jedna linijka „Dla 2–5 graczy, najlepiej 3” z ikoną ludzików, solo ostrzeżenie „Sam: bardzo trudne” przed wejściem (solo dalej przegrywa, decyzja 2026-12-09).
- **P4. Własny głos i muzyka** (dźwiękowiec/programista, S–M): goblińskie ryki, okrzyk przy Skoku, syk bomb, bębny wojenne jako muzyka walki (szybsze w fazie 3); usunąć dźwięki umiejętności graczy z jego ataków.
- **P5. Arena, która gra** (projektant + vfx-artysta, M): boss zeskakuje z tronu w scenie wejścia; w fazie 2 gobliny zeskakują z galerii przy uderzeniu bębnów; 3–4 niskie palisady (łamią się po 2 toporach) jako osłona przed wachlarzem toporów.
- **P6. Krótsza, ciekawsza tarcza** (balansista, S): fala 4/6/8 goblinów zależnie od drużyny albo jeden „chorąży” goblin, którego zabicie zdejmuje tarczę. Bez zmiany trudności solo w ogólnym rozrachunku.
- **P7. Porządek w danych i tekstach** (programista + pisarz, S): warg zamiast konia (albo nazwa „Bojowy Koń”), „wzywa zwiadowców”, poprawne komentarze, Głaz na własnym ruchu.
- **P8. Powód, by wrócić** (projektant, S): 2–3 osiągnięcia mistrzowskie („Nikt nie trafiony Głazem”, „Grimrok w 4 min”, „Bez śmierci w 3 osoby”) z tytułem albo odznaką, bez mocy.

## Co zostawić
- Charakter bossa: mocny wygląd (hełm z czaszki niedźwiedzia, tasak, tarcza z czaszki), własny zestaw ruchów (chop/hack/overhead z mocapu, poza szału, poza tarczy, rzut toporem, bomby), lustrzane ustawienie pod model.
- Mechaniki „do uniknięcia” są fajne i czytelne: topory, które wracają, pierścień do przeskoczenia, pęknięcie po linii.
- Brama obozu wojennego, scena przybycia, ostatnie słowa z wątkiem „pana z północy” – dobra fabularna klamra rozdziału I.
- Łup: unikaty z per-klasowymi cechami, wierzchowiec 2 %.

## Pytania do właściciela
1. Czy Grimrok ma być „szkołą” (łatwiejszy start, kolejne mechaniki po kolei), skoro to pierwszy boss? **Rekomendacja: tak**, trudność solo zostaje, zmienia się tylko kolejność.
2. Głaz Wodza: czy solo też ma „wchodzić do kręgu” (jedna zasada dla wszystkich)? **Rekomendacja: tak** (P1).
3. Wierzchowiec Grimroka: warg (jak w nazwie) czy koń (jak w danych)? **Rekomendacja: warg**, pasuje do goblinów.

## Technicznie
- Głaz: `Bosses.luau` boulder damage 21, missAll 0.25; `BossMechanics.splitShare` (21 ÷ n); diag „split 1.77”. Dźwięki: `Sfx` vs_boss_*, skill.taunt/battleCry/bladeWhirl. Wierzchowiec: plan = horse. Komentarz „boss.grimrok.attack nie ma dźwięku” nieaktualny; Głaz w `BossMotions` = jumpSlam mimo ruchu w `BossStyles`.
- Dane bossa: `src/shared/Data/Bosses.luau` (grimrok: l. 110–200; FEW/FURY/STILL l. 788–798), `Data/BossTuning.luau` (extra shield/far, patterns), `Data/HazardPatterns.luau` (gr_*, l. 50–131), `Logic/BossMechanics.luau` (splitShare), `server/Services/CombatService.luau` l. 2295–2300.
- Wygląd/ruch: `Data/BossStyles.luau` (GRIMROK l. 65–180, mocap l. 6199–6230, mirror l. 6228), `Data/BossMotions.luau` l. 68–94 (boulder = jumpSlam), `Data/MonsterLooks.luau` l. 501, `Data/MonsterClips/grimrok.luau`.
- Dźwięk: `Data/Sfx.luau` l. 614–651 i 773–776 (wspólne vs_boss_*), `Data/Music.luau` (jedna ścieżka „boss”).
- Arena: `Data/CaveShapes.luau` l. 370–391, `Logic/CaveDress/GoblinThrone.luau`, `server/World/Layouts/DungeonArena.luau`, start: `server/Services/DungeonService.luau` l. 587–640.
- Teksty: `Localization/pl.luau` (boss.grimrok.*, mount.mount_grimrok.*), `Data/Mounts.luau` l. 104–115, `server/Entities/BossScripts/grimrok.luau` (nieaktualny opis).
- Trudność: `tools/diag/boss_solo_diag.luau` → grimrok 1p 30,1 / 2p 10,8 / 3p 6,2 min (bez umiejętności); z umiejętnościami L19: 16,7 / 6,7 / 3,5 min; ściana furii 558 s.
