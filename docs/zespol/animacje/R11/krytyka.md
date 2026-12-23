# Krytyka rundy 11 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R10.
„Widać” = klatki i mp4 co 1/30–1/15 s. „Pomiar” = `dump.luau` + `kin.py` i odległość broni od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar: czasy zdarzeń bez zmian, długość +0,08…+0,15 s względem obecnej, broń nie wchodzi w tułów ani głowę, stojące stopy nie jeżdżą. „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| taunt v1a „no chodź!” | 5 | 5 | 4 | 5 | 5 | **4,8** | NA STRONĘ, lepsza |
| taunt v1b „bicie w tarczę” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| pinningShot v1a „z góry” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| pinningShot v1b „gwóźdź” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| auraOfEndurance v1a „przysięga” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| auraOfEndurance v1b „udźwig” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| staticShock v1a (ponownie, R09: 3,8) | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| staticShock v1b (ponownie, R09: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| camouflage v1a (ponownie, R09: 3,6) | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |

## Runda 11: uwagi i szlif
**taunt v1a.** Szeroki krzyż ramion z bronią w bok: największa i najczytelniejsza sylwetka klasy, od razu „bijcie mnie”. Z tarczą równie dobra. Uderzenia w pierś widać jako dwa zgięcia lewej ręki. Broń nie zbliża się do głowy (pomiar: do 0,60 s ponad 1,3 studa). Szlif:
1. 0,53–0,60 s: broń opada, więc ostatnie otwarcie jest słabsze od pierwszego. Prawa dłoń w 0,60 s (2,04; 0,70; −0,54) → ok. (2,1; 1,4; −0,5), wzniesienie 21° → ok. 35° (ekran 1,50 → 1,58, wyżej).
2. 0,35 i 0,51 s: zza pleców pięść ginie za barkiem, ciało prawie nie drga. Biodra o ok. 0,15 studa niżej w chwili uderzenia.

**taunt v1b.** Trzy uderzenia mają wyraźny rytm, stopy tupią razem z nimi, z przodu ostrze naprawdę leży na tarczy. Zza pleców ostrze startuje zza głowy, a kontakt zasłania tarcza. Z dwuręcznym trafienie (ostrze poziomo w lewo) jest blisko bloodlust v1a, sunder v1a i lastBastion v1b, a „klepania w dłoń” trzeba się domyślić. Szlif:
1. 0,13, 0,28 i 0,44 s: zamach z prawej strony głowy, żeby ostrze przeleciało przez cały ekran. Dłoń ok. (0,5; 1,35; −1,15) → ok. (0,95; 1,5; −0,8), wzniesienie ok. 85° (ekran −0,14 → 0,43).
2. 0,36 i 0,52 s, dwuręczny (pomiar): ostrze zatrzymuje się 0,5–0,8 studa od lewej dłoni, przy pierwszym uderzeniu 0,13. Dosunąć lewą dłoń do ostrza albo opuścić ostrze.
3. 0,52 s: trzeci cios mocniejszy od pierwszego: biodra niżej o ok. 0,2 studa.

**pinningShot v1a.** Skok, strzał ok. 32° w dół (pomiar) i ciężkie lądowanie z ręką w górze: trzy osobne momenty, najwyżej w klasie. Kusza trzymana z boku jest nawet czytelniejsza od łuku. Szlif:
1. 0,22–0,30 s: w samej klatce strzału nogi wyglądają jak wykrok na ziemi, nie jak skok. Prawa kostka (0,50; −0,75; 0,95) → ok. (0,65; −0,35; 0,6) (ekran 0,91 → 0,87, 0,4 studa wyżej).
2. 0,30 s: dłoń cięciwy odskakuje dopiero w 0,33 s. Rzut w górę zacząć zaraz po 0,28 s, żeby moment wypuszczenia był widoczny.

**pinningShot v1b.** Zamach w górę (0,15 s) i spadek całego ciała są dobre, z boku to naprawdę „gwóźdź”. Zza pleców klatka strzału to prawie poza v1a, tylko niżej, a łuk zasłania własną krawędź. Szlif:
1. 0,28–0,45 s: szerszy krok. Prawa kostka (0,54; −1,52; 0,67) → ok. (0,95; −1,52; 0,75) (ekran 0,80 → 1,20).
2. 0,30–0,45 s: dłoń cięciwy tylko opada w bok (1,07; 0,85; 1,09). Wyrzucić ją wyżej w tył, ok. (1,3; 1,6; 0,9) (ekran 1,48 → 1,58, na wysokości barku).
3. Kusza, 0,28 s: broń w połowie za udem i tułowiem. Obie dłonie ok. 0,3 studa w lewo; pomaga też w 0,50 s, gdzie broń prawie ociera się o ciało (pomiar: odstęp ok. 0,1).

**auraOfEndurance v1a.** Kolano w górę, tupnięcie i nieruchomy „sztandar” z buławy: dostojnie i z ciężarem. Pięści na piersi zza pleców nie widać, czyta się ostry łokieć. Szlif:
1. 0,56 s: drugi zamach za mały. Lewa dłoń (−1,10; 1,31; −0,76) → ok. (−1,6; 1,5; −0,6) (ekran −1,34 → −1,69).
2. 0,40–0,48 s: osiadanie prawie niewidoczne. Biodra jeszcze ok. 0,15 studa niżej.

**auraOfEndurance v1b.** Głęboki przysiad i zarzucenie ciężaru na wysokość głowy: duża zmiana sylwetki, nogi pchają przed rękami. Końcowe „W” wygląda jednak trochę jak prężenie mięśni, mniej dostojnie. Szlif:
1. 0,20–0,27 s: buława chowa się za ciałem. Obrót −12° → ok. −60° (głowica na ekranie ok. 0 → 1,4, przy prawym kolanie).
2. 0,50 s: ciężar ma mocniej wcisnąć w ziemię: dłonie y 1,1–1,3 → ok. 0,9, biodra razem z nimi.

## Ponowna ocena rundy 9
**staticShock v1a.** Zarzut usunięty. Jedna skośna linia od palców w lewo-górę do broni w prawo-dół, ciało bokiem i pochylone: z fireball v1a już się nie myli, także z różdżką. Bezruch i odskok „oparzonej” dłoni zostały. Kij nie wchodzi w brzuch (pomiar: odstęp ok. 0,35). Szlif:
1. 0,26–0,34 s, kij: głowica prosto za plecami, a z przodu dół kija jak wbity w brzuch. Dłoń (0,71; 0,50; 0,33) → ok. (1,1; 0,45; 0,35), obrót 173° → ok. −160° (głowica na ekranie ok. 1,55 → 2,6; odstęp od ciała ok. 0,5).
2. 0,26 s: przednia stopa stoi na samej pięcie z palcami w górze, choć ma tupać. Położyć ją płasko do 0,28 s.

**staticShock v1b.** Zarzut usunięty: kij pod głową, nie nad nią, wąski profil, lewa ręka wysoko po prawej. Od chainLightning v1a i firebolt v1a odróżnia się od razu. Z różdżką lepiej niż z kijem. Szlif:
1. 0,26–0,34 s: zza pleców nogi wyglądają jak w biegu. Przednia kostka x 0 → ok. −0,35 (ekran −0,73 → −1,03).
2. Kij, 0,20–0,26 s: pchnięcie krótkie (dłoń z −0,97 → −1,16). Start w 0,17 s cofnąć z −0,71 do ok. −0,2.

**camouflage v1a.** Poprawa: broń leży z boku, ciało niżej, w 0,10–0,30 s widać łuk ręki i pociągnięcie po głowie. Potem przez 0,3 s pięść leży na głowie i bez kaptura nadal może to wyglądać jak osłona przed ciosem. Szlif:
1. 0,30–0,60 s: łokieć w bok, nie w przód, żeby zostawał trójkąt ręki: łokieć w stronę ok. (2,6; 1,4; −1,5) zamiast (1,7; 0,9; −3,2).
2. 0,46–0,60 s: „jeszcze jedno pociągnięcie” prawie niewidoczne. Przesunąć pięść o ok. 0,3 studa do przodu po głowie.
3. Łuk, 0,20–0,60 s: dolny koniec na ekranie nadal zasłania lewą kostkę. Dłoń z bronią ok. 0,2 studa w lewo.

## Różnice a i b
Wszystkie pary różnią się pomysłem. pinningShot: klatka strzału z łukiem zza pleców prawie ta sama, różni ją wysokość, zamach i lądowanie.
camouflage: nadal lepsza v1b „kot” (4,4 w R09); jej poprawionej wersji nie oceniano ponownie.
Powtórzeń z gotowymi ruchami klas brak. Blisko: taunt v1b z dwuręcznym do bloodlust v1a i sunder v1a (tylko trafienie).
Gestów religijnych u Kapłana nie widać: v1a to pięść na piersi (przysięga), v1b zgięte ręce z ciężarem.

## Czego nie sprawdzono
Biegu (`run`), efektów, płaszcza, kaptura i strojów na filmach nie ma. Tarczy i nóg nie mierzono pod kątem przenikania, tylko obejrzano.
Końcówka miecza w taunt wychodzi poza kadr. Podane współrzędne to punkt startu: rachunek ekranu zrobiony, osiągalności póz nie liczono solverem.
