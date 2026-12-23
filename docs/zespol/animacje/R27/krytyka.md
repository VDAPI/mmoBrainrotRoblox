# Krytyka rundy 27 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R26.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, uproszczone bryły. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). Przy współrzędnych podany jest punkt, który solver naprawdę osiąga.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| shieldBash v1a „prosta” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| shieldBash v1b „hak” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| disengage v1a „rozciągnięte salto” | 5 | 5 | 4 | 5 | 5 | **4,8** | NA STRONĘ, lepsza |
| disengage v1b „przerzut przez dłoń” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| hammerOfHeaven v1a „podniebny kowal” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| hammerOfHeaven v1b „pociągnięty przez młot” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| blizzard v1a „wicher z boku” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |
| blizzard v1b „na wietrze” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |

Żadna poprawka nie jest warunkiem pokazania.

## Uwagi i szlif
**shieldBash v1a.** Cios całym ciałem: od tylnej pięty do tarczy jeden skos, w 0,19–0,22 s tarcza przeskakuje zza barku przed twarz celu. Miecza prawie nie widać, więc od razu wiadomo, czym bije. Wada: ta sama sylwetka co `shieldSweep` v1a (wykrok, ciemna tarcza po lewej), różni je głównie długi miecz tamtego; krewna też `intercept` v1a. Szlif:
1. 0,35 s: obiecanego odbicia zza pleców nie widać, bo tarcza cofa się i jednocześnie podnosi (pomiar: środek na ekranie przesuwa się z 0,22 s o ok. 0,07 studa). Cofnąć ją bez podnoszenia: środek (−1,05; 1,62; −1,55) → (−1,16; 1,17; −1,16), lico 10° w górę (osiągalne, nic nie przenika; na ekranie opada o ok. 0,65 studa). Wtedy docisk w 0,44 s czyta się jako drugie pchnięcie. **Zalecane.**

**shieldBash v1b.** Tarcza leci z kolana ponad głowę, jasny znak na niej jest widoczny cały czas, a uniesione kolano daje pozę, której nie ma nikt w klasie. W samym trafieniu wygląda jednak trochę jak zasłonięcie się tarczą, bo stoi do kamery licem i dopiero się wznosi. Ciężaru mniej niż w v1a. Szlif:
1. 0,07–0,17 s: w przysiadzie miecz wchodzi w prawe udo (pomiar, do 0,26 studa; zza pleców nie widać). Prawa dłoń bardziej w bok: 0,12 s → (1,55; −0,32; −0,86), 0,155 s → (1,52; −0,34; −0,84), miecz ok. −8°/−23° (osiągalne, ciało wolne). **Zalecane.**

**disengage v1a.** Najlepszy ruch rundy. Z kamery gracza widać kolejno: przysiad, twarz do góry nogami w 0,15 s, szpagat w powietrzu w 0,22–0,28 s i niskie lądowanie z bronią w celu. Obrót jest pełny i nigdzie się nie zacina, broń jest z dala od głowy, łuk i kusza czytają się tak samo dobrze. Lądowanie jest prawie tą samą pozą co `camouflage` v1b (niski wypad, długa prawa noga, prawa ręka przy ziemi), ale tam nie ma skoku. Szlif:
1. 0,50–0,55 s: podpartej dłoni zza pleców nie widać, jest za udem (ekran 0,80, noga do ok. 1,6). Można dać ją szerzej w prawo, x ok. 1,9 (niesprawdzone). Zysk mały.

**disengage v1b.** Gwiazda na jednej ręce przy samej ziemi: szerokie V nóg w 0,15–0,22 s jest czytelne i zupełnie inne niż salto. Głowa mija ziemię, choć blisko. Słabsze jest 0,08 s: ciało patrzy wprost na kamerę i na jedną klatkę robi się z niego kłębek. Zza pleców czyta się bardziej jako przewrót w bok niż ucieczka w tył. Lądowanie z ręką w górze jest krewne `snarefield` v1a. Szlif:
1. 0,68–0,77 s: Łowca stoi prawie prosto z nogami obok siebie i napięcie znika. Obniżyć biodra o ok. 0,3 studa (niesprawdzone).

**hammerOfHeaven v1a.** Skok z buławą nad głową, zawis do 0,40 s i nagły spadek: siłę i moment uderzenia widać od razu. Głowica bije w ziemię ok. 2,7 studa przed stopami (pomiar), tak jak chciał brief. W trafieniu postać jest zwarta, a buława mała i blisko kolana. Szlif:
1. 0,50–0,54 s: głowica dalej od nogi: prawa dłoń (−0,47; −0,75; −1,98), −57°/12° → (−0,76; −0,57; −1,79), −51°/32° (głowica na ekranie −2,09 → −2,60, osiągalne). Lewą dłoń doprowadzić na trzonek od nowa. **Zalecane.**

**hammerOfHeaven v1b.** Skok płotkarza z buławą zamachniętą w bok jest najładniejszą fazą lotu w klasie, a skos lewa ręka–głowica dobrze widać. Samo uderzenie idzie jednak w prawo, nie do celu: buława wskazuje 78° w bok, a prawe ramię chowa się za tułowiem. Młot światła spada przed Kapłanem, więc cios i efekt się rozchodzą. Szlif:
1. 0,50 s: dłoń (1,98; −1,27; −1,13), −32°/−78° → (1,83; −1,16; −1,38), −30°/−66° (głowica ok. 0,55 studa dalej w przód, na ekranie 2,33 → 1,87, więc nadal widoczna; osiągalne, ciało wolne). To samo w 0,54 s: (1,89; −1,22; −1,47), −30°/−65°. **Zalecane.** Bardziej w przód nie warto, bo głowica znika za ciałem.

**blizzard v1a.** Prawo, lewo, prawo, za każdym razem szerzej: rytm wichury jest jasny, stopy stoją. Najmocniejszy jest jednak trzeci podmuch (0,83–0,89 s), a nie trafienie: tam mag jest skulony, a kij przechodzi poziomo za głową i wygląda, jakby przebijał kark (nie przenika, pomiar). Z różdżką czyściej, bo jest cała po lewej. Krewna `cataclysm` v1b i `shatter` v1a (kij w lewo), ale tam nie ma kołysania. Szlif:
1. 0,55 s, kij: odsłonić drzewce, prostując tułów o ok. 0,3 studa w górę, żeby kij szedł na wysokości barków, nie karku (niesprawdzone; samo przesuwanie dłoni nie pomogło, bo ręka tam nie sięga).

**blizzard v1b.** Odważny pomysł i jeden czysty skos od stóp do głowy. Bez efektu śniegu zza pleców wygląda jednak na lewitację albo upadek: stopy są razem na palcach i nie widać, co maga trzyma. Kij leży równolegle do ciała, więc nie dodaje drugiej linii i nie wskazuje kręgu. Fale (0,55 i 0,85 s) różnią się słabo. Górna połowa jest krewna `tempest` v1a (ciało w powietrzu, kij skosem po prawej, lewa ręka w bok). Szlif:
1. 0,55 i 0,61 s, różdżka: szerzej od ciała: (1,13; 0,75; 0,18), 12°/−14° → (1,58; 1,15; 0,08), 15°/−64° (koniec na ekranie 0,56 → 2,44, osiągalne, ciało wolne). Robi z ręki drugie skrzydło, ale różdżka przestaje wskazywać krąg. Do wyboru.
2. Kij: podobnego ustawienia ręka nie sięga (błąd 0,3–0,7 studa), zostawić.
3. 0,55 s: lewa stopa 0,5–0,6 studa w tył od prawej, żeby było widać zaparcie (niesprawdzone).

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: prosty cios / podbródkowy, wysokie salto / niski przerzut, oburącz w lewo / jedną ręką w prawo, szerokie kołysanie / wąski skos.
Kapłan: żadnych złożonych dłoni ani klęku. `poza_t.py` w `hammerOfHeaven` v1b nie zgłasza nic, w v1a jedną klatkę (0,20 s, kamera gracza) w trakcie wymachu: obie dłonie są wtedy na trzonku, na obrazie to nie krzyż. Bez poprawki.
Nie wybierać razem: shieldBash a + shieldSweep a (już w `INTEGRACJA.md`); słabiej: disengage a + camouflage b, blizzard b + tempest a, blizzard a + cataclysm b. `hammerOfHeaven` v1a przypomina `sanctuary` v1b, ale to inna pula i inna broń.

## Do wdrożenia
`disengage`: serwer przenosi postać jednym `PivotTo` (`Movement.blink`), nie płynnie. Salto zagra więc już w miejscu lądowania, tak jak na filmie; dłoń w v1b nie pojedzie 15 studów po ziemi (sama poza przesuwa ją o ok. 0,4 studa w 0,15–0,22 s, na filmie prawie niewidoczne). Wygładzania po stronie klienta nie znalazłem (tylko wyszukiwanie w kodzie). Sprawdzić w Studio, czy skok i salto się zgrywają.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od obecnych o 0,14–0,15 s, w limicie. `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Stopy w `shieldBash` schodzą do 0,29 studa pod ziemię (v1b, 0,05 s) i ok. 0,2 (v1a), na filmie prawie niewidoczne.
Nie sprawdzono: ruchu w biegu (`run`), efektów, proponowanych póz na filmie ani tego, które wersje rund 1–26 wybrał właściciel. Podobieństwa oceniono na klatkach trafienia; ruchy bez złotej ramki na klatkach nie weszły do zestawienia.
