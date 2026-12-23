# Krytyka rundy 10 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R09.
„Widać” = klatki i mp4 co ok. 1/30 s. „Pomiar” = `dump.luau` + `kin.py` i odległość broni od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar wszystkich 7: czasy zdarzeń bez zmian, długość +0,08…+0,15 s względem obecnej, stojące stopy nie jeżdżą i nie toną. „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| rend v1a „wydarcie” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| rend v1b „zerwanie z ostrza” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| doubleShot v1a „w marszu” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| doubleShot v1b „dwa boki” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| blink v1a „nurek” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| blink v1b „wirująca poła” | 3 | 3 | 4 | 5 | 4 | **3,8** | POPRAWKA |
| crushingBlow v1a „głowica” (ponownie, R08: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Uwagi i poprawki
**rend v1a.** Wbicie z niskiego przysiadu, chwila oporu i wyrwanie z wyskokiem: dwa osobne momenty, ostrze przeskakuje z lewej strony głowy na prawą. Ciężar pracuje z nóg, obie dłonie na rękojeści. Szlif:
1. 0,32–0,38 s: zza pleców nogi zlewają się w jedną. Prawa stopa (0,72; −1,05) → ok. (1,2; −1,05) (ekran 0,10 → 0,52).
2. 0,55–0,62 s: końcówka (ostrze skosem w prawo) jest blisko duel v1b z dwuręcznym. Wzniesienie 30–36° → ok. 60° (ostrze stromo w górę).

**rend v1b.** Kopnięcie zrywające cel z ostrza (0,42–0,60 s) od razu widać i nikt w klasie go nie ma. Sama klatka trafienia jest słabsza: wąska postać z ostrzem w lewo przy głowie, prawie jak trafienie sunder v1a (ta sama broń). Szlif:
1. 0,32 s: obie stopy są na ekranie w jednym punkcie (0,06 i 0,04). Prawa (0,3; −0,4) → ok. (0,75; −0,6), lewa (−0,5; 0,95) → ok. (−1,1; 0,7) (ekran 0,35 i −0,61).
2. 0,37–0,42 s: stopa na celu wcześniej, 0,42 → ok. 0,39 s, żeby kopnięcie szybciej odróżniło ruch od sunder.

**doubleShot v1a.** Dwa kroki i zmiana nóg są żywe, z boku ładne. Zza pleców łuk w obu strzałach stoi po lewej prawie tak samo, a pierwszy strzał przypomina aimedShot. Z kuszą różnica między strzałami jest jeszcze mniejsza. Szlif:
1. 0,31 s: drugi strzał niżej, biodra −0,24 → ok. −0,5, żeby strzały różniły się wysokością.
2. 0,31–0,42 s: szerszy krok, prawa stopa x 0,88 → ok. 1,2, lewa −0,72 → ok. −1,0 (ekran 0,49 → 0,77 i −0,43 → −0,67).
3. 0,16 s: łuk mocniej pochylony w prawo, do ok. 35° jak w briefie. W 0,31 s tyle samo w lewo.

**doubleShot v1b.** Pierwszy strzał: głęboki przechył w lewo, łuk płasko. Drugi: przechył w prawo, łuk na sztorc. Oba strzały da się policzyć zza pleców, także przy trzech. Stopy stoją. Kusza też czytelna. Szlif:
1. 0,31 s: łuk skosem i przechył w prawo są blisko venomArrow v1a z łukiem. Ratują to wąskie stopy, więc ich nie rozszerzać; skręt łuku 40° → ok. 65°.
2. 0,16 s, kusza: broń częściowo chowa się za głową. Dłonie ok. 0,3 studa w lewo.

**blink v1a.** Kłębek, wystrzał i hamowanie z niską lewą ręką: od razu widać, że mag skądś wypadł. Różdżka i kij równie dobre, broń nie dotyka ciała. Szlif:
1. 0,13–0,17 s: nurkowanie widać z boku, zza pleców to prawie stojący podskok. Pochylenie bioder −26° → ok. −40°, lewa dłoń (−1,55; 0,35; 0,45) → ok. (−2,1; 0,9; 0,3) (ekran −1,12 → −1,68).
2. Kij, 0,10 s: skos nad plecami jak w chainLightning v1a. Wzniesienie 52° → ok. 75° (głowica na ekranie −0,2 → ok. 0,7, przy prawym boku).

**blink v1b.** Wąski słup w 0,10 s jest własny, ale trwa ok. 2 klatek. Po teleporcie gracz ogląda już wyjście (0,17–0,36 s), a ono zza pleców jest prawie kopią fireball v1a: lewa pięść w górze po lewej, broń w prawo, wykrok lewą. Oddarcia poły bez płaszcza nie widać. Poprawki:
1. 0,17–0,30 s: odkręcić się dalej, do pozycji bokiem. Obrót bioder 8°/12° → ok. 40°, talia bez zmian. Teraz do kamery stoją całe plecy, jak w fireball.
2. 0,17–0,30 s: lewa ręka zamiata połę nisko i do tyłu, nie w górę. Dłoń (−2,0; 1,7; −0,35) → ok. (−1,65; 0,3; 0,45) (ekran −1,9 → −1,2, na wysokości pasa).
3. 0,07 s: słup ma być gotowy wcześniej. Obrót bioder −45° → ok. −75°, lewa ręka już przy twarzy, wtedy w 0,10 s poza chwilę trwa.

**crushingBlow v1a, ponowna ocena.** Trzy zarzuty z R08 usunięte: pięść z jelcem jest daleko po lewej (ekran −1,49), tarcza jej nie zasłania, ostrze ma od głowy ok. 0,4 studa zamiast 0–0,1. Widać cios rękojeścią i siadający za nim ciężar. Bez powtórzeń w klasie. Szlif:
1. 0,30–0,33 s: nadgarstek i ostrze ocierają się o czoło (pomiar: odstęp ok. 0,1; wejście w hełm to przypuszczenie). Pięść (0,55; 2,85; −0,5) → ok. (0,9; 2,75; −0,5) (ekran 0,23 → 0,53).
2. 0,33–0,40 s: opadanie to tylko 2 klatki, w 0,37 s pięść ledwo wystaje zza głowy. W 0,36 s x −0,3 → ok. −0,6 (ekran −1,01 → −1,27).

## Różnice a i b
Wszystkie pary różnią się pomysłem i sylwetką. crushingBlow: v1b (4,2 w R08) po poprawkach obejrzano tylko na klatkach, bez nowej oceny; nadal minimalnie lepsza, bo wielka płyta czyta się szybciej niż pięść.
Powtórzenia z gotowymi ruchami klasy: blink v1b = fireball v1a (wyjście). Blisko: rend v1b do sunder v1a (tylko trafienie), doubleShot v1a do aimedShot (pierwszy strzał), doubleShot v1b do venomArrow v1a z łukiem (drugi strzał).

## Czego nie sprawdzono
Biegu (`run`), efektów, płaszcza, hełmów i strojów na filmach nie ma. Samego przeniesienia postaci w blink też nie: film stoi w miejscu.
Końcówka miecza w rend (0,42–0,65 s) wychodzi poza kadr. Odległości liczono od prostych brył, nie od siatek; warianty kuszy, różdżki i trzech strzał oceniono tylko z klatek.
Podane współrzędne to punkt startu: rachunek ekranu zrobiony, osiągalności póz nie liczono solverem.
