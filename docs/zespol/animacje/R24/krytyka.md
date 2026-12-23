# Krytyka rundy 24 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R23.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, uproszczone bryły. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia z błędem do 0,1 studa; większy błąd jest podany.
Czasy `pyroblast` po pętli to czasy kluczy (na filmie o 1,2 s później).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| pyroblast v1a „młociarz” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| pyroblast v1b „działo” | 3 | 5 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| shatter v1a „kilof” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| shatter v1b „złamanie o kolano” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy (różdżka) |
| snarefield v1a „rozdanie” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| snarefield v1b „cyrkiel” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| sanctuary v1a „płótno światła” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| sanctuary v1b „narysowany krąg” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| cataclysm v1b (powtórka, R22: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Uwagi i szlif
**pyroblast v1a.** Skupienie jest najlepszą częścią: ciało wisi przeciw ciężarowi kuli, a kula ma wolne miejsce po lewej stronie ekranu. Tę pozę gracz widzi najdłużej i nikt w klasie jej nie ma. Nic nie drży. Rzut idzie z bioder, a przeskok nóg daje mu wagę. Samo wypuszczenie (0,33 s) jest jednak krewne `fireball` v1a z tej samej puli: lewa ręka w lewo, broń w prawo. Różnią je skupienie, wyższa dłoń i przeskok. Szlif:
1. 0,33–0,35 s: ręka na ekranie idzie bardziej w bok niż w cel. Lewa dłoń (−0,99; 0,93; −2,43) → (−0,6; 1,1; −2,2) (ekran −2,08 → −1,62, zasięg sprawdzony). Odsuwa też od `fireball`.
2. 0,42–0,49 s: lewa dłoń po rzucie znika za ciałem. Zostawić ją wyciągniętą w celu o ok. 0,05 s dłużej (niesprawdzone).

**pyroblast v1b.** Odrzut jest świetny: strzał podrywa maga z ziemi, noga kopie w powietrze, takiego domknięcia klasa nie ma. Słabsze jest skupienie, czyli to, co widać najdłużej: zza pleców to przysiad z bronią z boku, a lewa dłoń i kula chowają się za tułowiem. Z kijem samo wypuszczenie celuje w górę (44° w 0,33 s), nie w cel. Szlif:
1. 0,20–0,28 s: lewa dłoń z kulą ma wyjść zza prawego barku: (1,02; 0,87; −0,26) → (1,2; 1,2; 0,0) (ekran 0,76 → 1,04, błąd 0,14; ta sama zmiana we wszystkich kluczach pętli). Dalej w prawo ręka nie sięga (błąd 0,35).
2. 0,33 s, kij: niżej, ok. 25–30° nad poziomem. Samą prawą ręką się nie da (błąd 0,5–0,9), trzeba dokręcić tułów (niesprawdzone). Z różdżką jest dobrze (20°).

**shatter v1a.** Jeden twardy cios z góry i nagłe zatrzymanie: „rozbijam” widać od razu. Ciało bokiem odsłania broń i obie dłonie na niej, a wyrwanie w 0,39 s jest dobrym drugim akcentem. Działa z kijem i z różdżką. Skos kija w lewo mają też `deepFreeze` v1a i `arcaneTorrent` v1a, ale ciało jest zupełnie inne. Szlif:
1. 0,26–0,33 s: zza pleców nogi zlewają się w jedną i wygląda to trochę jak siadanie na krześle. Tylna (lewa) stopa ok. 0,3 studa dalej w tył (niesprawdzone).
2. 0,38 s, kij: na jedną klatkę ociera o nogę (pomiar), niewidoczne na filmie. Można zostawić.

**shatter v1b.** Bardzo własny pomysł, z kijem i z przodu od razu widać łamanie o kolano. Zza pleców kij wystaje po obu stronach ciała, ale jego środek i dłonie są zasłonięte. **Z różdżką zostaje człowiek na jednej nodze**: broń i dłonie są za barkiem. Poprawki:
1. 0,26–0,31 s, różdżka: dłoń (1,42; 0,45; 0,20) → (1,3; 0,7; 0,1), broń 42°/−6° → 60°/−30°, lewa dłoń 0,5 studa wyżej na broni (czubek na ekranie 0,86 → 1,20 i wysokość 1,52 → 2,08, błąd lewej dłoni 0,17, broń wolna od ciała). **Zrobić przed pokazaniem.**
2. 0,36–0,41 s, różdżka: „pęknięcie” ma nieść czytelność: dłonie rozrywają się na boki szybciej, już w 0,35 s (niesprawdzone).

**snarefield v1a.** Trzy rzuty (lewo, przód, prawo) widać osobno, a ciało przelewa się za ręką z lewej na prawą. W trafieniu Łowca siada, ale prawa dłoń ucieka w bok i lekko w tył, więc docisku pierścienia nie widać. Końcowa poza jest krewna `camouflage` v1b i `frostTrap` v1b: nisko, kusza w lewo. Szlif:
1. 0,45–0,57 s: prawa dłoń w dół przed siebie: (1,91; −0,25; 0,39) → (1,7; −0,5; −0,3) (ekran 1,86 → 1,33, ręka na ekranie z 17° na 65° w dół, zasięg sprawdzony).
2. 0,20 s: pierwszy rzut wychodzi zza głowy, widać tylko dłoń. Tułów o ok. 8° mocniej w lewo (niesprawdzone).

**snarefield v1b.** Noga rysuje na ziemi ten sam krąg, który powstaje: najlepsze połączenie ruchu z działaniem w tej rundzie. Pełny obrót w 0,3 s jest szybki, ale czytelny, bo długa noga i kusza robią szeroką sylwetkę, a na końcu postać staje twardo w 0,45 s. Kusza nigdzie nie wchodzi w ciało. Pełny obrót ma też `stormArrow` v1b (łuk), ale tam nogi są blisko siebie, a broń idzie w górę, więc sylwetki się różnią. Szlif:
1. 0,45–0,57 s: prawa ręka stoi prawie poziomo i z kuszą po lewej wychodzi szerokie „T” (`poza_t.py`, widok gracza). Dłoń (2,31; 0,41; −0,13) → (1,8; −0,2; −0,1) (ekran 1,94 → 1,52, ręka 40° w dół, zasięg sprawdzony). Dłoń schodzi wtedy nad nogę i zamyka krąg. **Zrobić przed pokazaniem.**
2. 0,15–0,40 s: stojąca stopa nie jest osią, tylko objeżdża koło o promieniu ok. 0,35 studa (pomiar). Przesuwać `root` x i z tak, by lewa kostka została w jednym punkcie (niesprawdzone).

**sanctuary v1a.** Podrzut płótna i rozłożenie go na ziemi to jeden ciągły gest z dobrym ciężarem. Zza pleców od razu widać „kładę coś szerokiego na ziemi”. Ręce są ok. 50° w dół, więc krzyża nie ma. Nie jest to klęk: oba kolana są nad ziemią, a stopy szeroko. Poza jest krewna `holyChains` v1a (nisko, dłoń w lewo-dół, broń w prawo); różnią je mocno pochylone plecy i podrzut. Szlif:
1. 0,10–0,13 i 0,55–0,63 s, kostur: drzewce przechodzi przez prawą nogę (pomiar). Dłoń → (1,7; 0,0; −1,1), kij 80°/−90° (błąd do 0,15, noga wolna). **Zrobić przed pokazaniem.**
2. 0,38–0,57 s, kostur: dolny koniec schodzi do ok. 0,3 studa pod ziemię (pomiar). 0,40 s: dłoń (1,73; −0,61; −1,14) → (1,75; −0,25; −1,05), 75°/−80° (zasięg sprawdzony, koniec na ziemi).

**sanctuary v1b.** Z kosturem ładne: długi skos od głowicy do ziemi od razu mówi „rysuję”. Z berłem najważniejsza część, czyli pociągnięcie od prawej do lewej w 0,28–0,37 s, chowa się za ciałem. W trafieniu widać mały czubek pod głową i lewą dłoń na plecach, więc czyta się schylenie albo szukanie na ziemi. Szlif:
1. 0,40–0,50 s, berło: dalej w lewo: dłoń (−0,77; −0,37; −1,81) → (−1,2; −0,2; −1,5), broń −54°/−7° → −45°/40° (czubek na ekranie −1,96 → −3,05, dalej nisko przy ziemi, błąd 0,16–0,24, ciało wolne). **Zrobić przed pokazaniem.**
2. 0,40–0,50 s: lewa ręka zlewa się z plecami. Dłoń (−0,96; 1,64; 1,13) → (−1,6; 1,9; 0,6) (ekran −0,27 → −1,09, zasięg sprawdzony); sprawdzić, czy nie zasłania głowy. W prawo za plecy nie sięga (błąd 0,6–0,7).
3. 0,75 s, kostur: ociera o nogę (pomiar, jedna klatka). Dłoń → (1,4; 0,25; −0,6), 80°/−60° (zasięg sprawdzony, noga wolna).

## Powtórka: cataclysm v1b
Trzy uwagi z R22 wykonane. Obrót zmalał ze 115–120° do ok. 80°, a **twarz patrzy 19° od celu zamiast 69°** (pomiar), więc mag ciągnie, a nie ucieka. Różdżka wystaje w lewo i wskazuje krąg (czubek na ekranie −0,78). Broń nie wchodzi już w głowę; kij w 0,55 s tylko jej dotyka. Lina na ramieniu i drugie szarpnięcie czytają się z kijem i z różdżką. Lepsza zostaje v1a (4,4), bo zapadnięcie do środka lepiej pokazuje, co robi czar. Szlif:
1. 0,60–0,78 s: różnica między szarpnięciami jest mała. Drugie (0,81 s) głębiej o ok. 0,15 studa (niesprawdzone).

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: ciężar w bok / przysiad i odrzut, cios z góry / kolano w górze, trzy rzuty / jeden obrót, oburącz szeroko / wypad w lewo.
Kapłan: żadnych złożonych dłoni, klęku ani krzyża; `poza_t.py` nie zgłasza ani jednej klatki w obu wersjach `sanctuary`, z berłem i z kosturem.
Miernik zgłasza też `pyroblast` v1a z różdżką: 3 klatki z kamery gracza, a z przodu całe skupienie. Ciało jest tam mocno przechylone i jedna ręka wyżej, krzyża nie widać.
Nie wybierać razem: sanctuary a + holyChains a, pyroblast a (przed szlifem) + fireball a; słabiej: snarefield a + camouflage b lub frostTrap b.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od starych o 0,12–0,15 s, w limicie (`cataclysm` v1b, `sanctuary` i `shatter` v1b na granicy lub tuż przy niej). `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Kostki stojących stóp nie wchodzą w ziemię (min. −1,97).
Przenikanie liczono tylko dla broni wobec głowy, tułowia i nóg. Biegu (`run`), wariantu łuku w `snarefield` i efektów nie oglądano. Które wersje rund 1–23 wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
