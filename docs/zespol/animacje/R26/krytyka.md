# Krytyka rundy 26 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R25.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, uproszczone bryły. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). Przy współrzędnych podany jest punkt, który solver naprawdę osiąga, albo błąd.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| meteorStorm v1a „rozdarte niebo” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| meteorStorm v1b „pierwszy meteor to ja” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |
| manaShield v1a „zasłona z many” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| manaShield v1b „myśl” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza (różdżka: szlif 1 przed pokazaniem) |
| frozenOrb v1a „kula po lodzie” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| frozenOrb v1b „krążek” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy (kij: szlif 1 przed pokazaniem) |
| holyNova v1a „supernowa” | 5 | 4 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| holyNova v1b „pęknięte serce” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |

## Uwagi i szlif
**meteorStorm v1a.** Dobre jest samo przejście: wąska kreska na palcach (0,32–0,45 s), a w 0,55 s nagle szeroka postać. Z różdżką X jest pełny. Z kijem słabszy: prawa dłoń zostaje na wysokości piersi, lewa ręka jest zgięta przy głowie, więc sama klatka trafienia przypomina `fireball` v1a, `ballLightning` v1a i `firewall` v1a. Trzy ściągnięcia czytają się jako seria. Szlif:
1. 0,55 s: lewa dłoń wyżej: (−1,90; 2,19; −0,05) → (−1,74; 2,44; −0,13) (osiągalne; wyżej ręka nie sięga). Zysk mały.
2. 0,55 s, kij: bardziej na skos: dłoń (1,65; 0,74; −0,41), 65°/−109° → (1,48; 0,76; −0,31), 49°/−107° (głowica na ekranie 2,31 → 2,81, ciało wolne). Prawe ramię X robi się wyraźnie szersze.

**meteorStorm v1b.** Najczytelniejszy Mag rundy: przysiad, skok, pięść w ziemię i dwa następne uderzenia. Lewa pięść jest widoczna z kamery gracza przez cały czas (ekran ok. −1,9 do −2,2), broń w prawo robi przeciwwagę. Skoku z pięścią nie ma nikt w klasie; sama klatka trafienia jest krewna `tempest` v1b (nisko, lewa dłoń przy ziemi). Szlif:
1. 0,735 s: pięść staje wyżej niż w pozostałych uderzeniach (y −1,52 wobec −1,81 i −1,80), więc drugi cios wygląda na niedokończony. O ok. 0,25 studa niżej (niesprawdzone).

**manaShield v1a.** Smukłe ciało wygięte w tył i długi skos kija są ładne, a ręka w 0,18–0,28 s naprawdę zatacza łuk. W trafieniu dłoń stoi jednak obok głowy ze zgiętym łokciem i zza pleców wygląda jak pozdrowienie, nie jak osłona. Górna połowa (lewa ręka w górze, kij skosem za biodrem) jest krewna `elementalVortex` v1a i v1b. Szlif:
1. 0,28–0,38 s: dłoń przed siebie i w bok: (−1,04; 2,16; −0,70) → (−1,44; 1,93; −0,86) (ekran −1,25 → −1,68, osiągalne, ciało wolne). Ręka się prostuje i podpiera zasłonę zamiast machać. **Zalecane**, nie warunek.

**manaShield v1b.** Bardzo wąska, zgarbiona sylwetka z głową przy kiju: od razu widać skupienie. Szerokie otwarcie rąk w 0,11–0,18 s daje dobry kontrast. Krewna `iceBarrier` v1a (obie dłonie na kiju po lewej), ale tam jest wykrok i prosta głowa. Szlif:
1. 0,28–0,45 s, **różdżka**: dłonie są jedna na drugiej (odstęp ok. 0,3 studa) pod pochyloną głową i to wygląda jak modlitwa; brief zabrania złożonych dłoni. Lewa dłoń do skroni, bez dotykania głowy: 0,28 i 0,42 s → (−1,25; 2,0; −0,9) (osiągalne, ekran −1,53, głowa wolna, odstęp dłoni 1,3). Pasuje też do pomysłu „myśl”. Dojście ręki między kluczami do sprawdzenia. **Zrobić przed pokazaniem.** Kij zostaje: obie dłonie trzymają drzewce.
2. 0,33–0,42 s, kij: drzewce muska ciało (pomiar, do 0,12 studa; na filmie nie widać). Można zostawić; próby przesunięcia kija nie pomogły.

**frozenOrb v1a.** Kręglarz: zakrok, zamach za siebie, wypuszczenie tuż nad ziemią i ręka idąca za kulą do 0,57 s. Kierunek i ciężar są jasne, w klasie nikt tak nie rzuca. Lewa dłoń w trafieniu jest widoczna (ekran −1,72). Szlif:
1. 0,38 s, kij: zza pleców stoi pionowo, więc obiecanego jednego skosu nie ma. Dłoń (1,50; 0,19; −0,25), 48°/−34° → (1,38; 0,03; −0,21), 50°/−53° (głowica na ekranie 1,30 → 1,75, ciało wolne).
2. 0,31–0,51 s: tylna noga jest zgięta, więc zza pleców poza trochę przypomina bieg. Stopa dalej w tył o ok. 0,2 studa (niesprawdzone).

**frozenOrb v1b.** Zamach w 0,25–0,31 s jest świetny: kij szeroko w poprzek ekranu. W samym trafieniu kij odwraca się od gracza, a lewa dłoń zasłania drzewce, więc widać tylko mały klocek głowicy. Z różdżką lepiej, bo cała wystaje w lewo. Szlif:
1. 0,38–0,46 s, kij: lewa ręka nisko zamiast w górę do tyłu: (−1,80; 1,00; 0,05) → (−1,60; −0,67; 0,09), w 0,46 s (−1,53; −0,55; −0,01). Odstęp ręki od drzewca na ekranie 0,08 → 0,40 studa (0,46 s: 0,36 → 0,93), osiągalne, ciało wolne. **Zrobić przed pokazaniem.**
2. 0,38 s: głowica jest ok. 1,1 studa nad ziemią (pomiar), więc raczej uderza kulę, niż zmiata ją z lodu. Niżej nie liczyłem; kulę w `castFx` ustawić na tej wysokości.

**holyNova v1a.** Najlepszy ruch rundy. Kula, pęknięcie i gwiazda z czterema ramionami oraz buławą daleko od głowy: wybuch wokół siebie widać od razu. Zawis do 0,42 s daje czas na obejrzenie, lądowanie miękkie. Obie ręce ok. 40° w górę, więc to nie krzyż. `guardianAngel` v1a też unosi obie ręce w locie, ale nogi ma wąsko. Bez obowiązkowych poprawek.

**holyNova v1b.** Zwinięcie nad światłem i wyrzut piersi są dobre z boku i z przodu. Zza pleców pierś jest niewidoczna, zostaje długi wykrok z rękami w tyle, czyli biegacz na mecie. Drugie uderzenie serca prawie ginie, bo między 0,41 a 0,47 s dłonie ruszają się o ok. 0,2–0,3 studa. Szlif:
1. 0,41 s: ręce wyraźnie do ciała i w dół: prawa → (1,47; −0,29; 0,18), broń −27°/−106°, lewa → (−1,46; −0,37; −0,11) (osiągalne, ciało wolne). **Zalecane**, najwięcej daje.
2. 0,47 s: szerzej: prawa → (1,89; 0,46; 0,74), broń 25°/−125°, lewa → (−2,12; 0,44; 0,50) (osiągalne, ciało wolne). Po zmianie puścić `poza_t.py`, bo ręce idą wyżej.

## holyNova a Kostur Święty
**Tą umiejętnością nie da się zagrać z Kosturem.** Jest tylko w puli `hammer`, a ta ma broń `mace1h` i `flail1h` (`Data/SkillPools/Cleric.luau`). Kostur (`holystaff`) wybiera pulę `light`, a serwer odrzuca umiejętność spoza aktywnej puli (`cast.error.wrongPool`, `Paths.skillUsable`). Wspólna rodzina `smash` dotyczy tylko wyboru kluczy ruchu. Policzenie samej buławy jest więc poprawne i poprawek pod kostur nie trzeba.
Na wszelki wypadek obejrzano oba ruchy z kosturem. v1b nadaje się bez zmian (kostur pionowo po prawej, nic nie przenika). v1a nie: w trafieniu kostur obraca się głowicą w dół i do tyłu, a w 0,08–0,13 s wchodzi do 0,33 studa pod ziemię. Gdyby pule kiedyś się zmieniły, v1a trzeba policzyć od nowa.

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: rozdarcie nieba / skok z pięścią, wygięcie w tył / skłon do broni, rzut dłonią / uderzenie kijem, gwiazda w locie / wykrok.
Kapłan: żadnych złożonych dłoni ani klęku, `poza_t.py` nie zgłasza żadnej klatki w obu wersjach `holyNova`. U Maga jedyny podobny gest to `manaShield` v1b z różdżką (szlif 1).
Nie wybierać razem (przed szlifem): meteorStorm b + tempest b, manaShield a + elementalVortex a lub b; słabiej: meteorStorm a + fireball a, manaShield b + iceBarrier a.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od obecnych o 0,11–0,15 s, w limicie. `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Stopy najwyżej 0,13 studa pod ziemią (`manaShield`, `frozenOrb` v1a), na filmie niewidoczne. Kij w `meteorStorm` v1a schodzi pod ziemię najwyżej 0,1 studa.
Nie sprawdzono: ruchu w biegu (`run`), efektów, proponowanych póz na filmie ani tego, które wersje rund 1–25 wybrał właściciel. Podobieństwa oceniono na klatkach trafienia; `glacialSpike`, `pyroblast` i `miracle` nie weszły do zestawienia (brak złotej ramki na klatkach).
