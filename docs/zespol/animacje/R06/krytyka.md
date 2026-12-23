# Krytyka rundy 6 (niezależna, 2026-12-22)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R05.
„Widać” = klatki z mp4 co ok. 1/30 s. „Pomiar” = `dump.luau` + `kin.py report`. „Przypuszczenie” = nie widać na filmie.
Pomiar wszystkich 8 (główna broń filmu): czasy trafień bez zmian, długość +0,12…+0,15 s, stawy w zakresach. Kuszy i różdżki osobno nie mierzono.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| hailstorm v1a „garść gradu” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| hailstorm v1b „sito” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ (różdżka słabsza) |
| bloodlust v1a „zacisk” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| bloodlust v1b „zryw” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| huntersSnare v1a „lasso” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| huntersSnare v1b „szczęki” | 3 | 4 | 3 | 5 | 4 | **3,8** | POPRAWKA |
| brandOfLight v1a „pieczęć” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, lepsza |
| brandOfLight v1b „sztych” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |

## Uwagi i poprawki
**hailstorm v1a.** Ręka w niebie, potem całe ciało spada w lewo, a broń leci w górę. Różdżka równie dobra. Szlif:
1. 0,42–0,55 s (widać): sylwetka blisko weaveRune v1b (przysiad, lewa dłoń nisko w lewo, kij w górze po prawej), a dłoń bije w bok, nie w stronę celu. Lewa dłoń (−1,87; 0,0; −0,65) → ok. (−1,2; 0,0; −1,6). Ekran −1,95 → −1,84, więc nadal ją widać.
2. 0,90–0,95 s, kij: druga fala zza pleców wygląda jak powrót do chwytu, bo kij celuje od kamery. Obrót −39° → ok. −80° (wychylenie kija na ekranie 0,13 → 0,65 jego długości).

**hailstorm v1b.** Kij w obu dłoniach wystaje po obu stronach ciała, a ruch góra–dół jest jasny. Najbardziej odmienna sylwetka Maga. Szlif:
1. 0,42 s: głowica chowa się za lewą dłonią, dominuje goły koniec kija. Prawa dłoń x 1,35 → ok. 1,0, lewa bez zmian; głowica wysunie się o ok. 0,3 w lewo.
2. 0,89–0,95 s: kij staje skosem (37–43°) jak w chwycie, druga fala ginie. Wzniesienie → ok. 15°, lewa dłoń y 1,1 → ok. 0,5.
3. Różdżka, 0,42 s: sita nie widać, zostają dwie opuszczane ręce. Szarpnięcie pogłębić o ok. 0,3 studa.

**bloodlust v1a.** Skulenie i pozioma sztaba ostrza bardzo wyraźne, miecz nie dotyka głowy. Czyta się jednak trochę jak zasłona, nie jak szał. Szlif:
1. 0,33–0,40 s: wybuch za mały. Prawa dłoń (0,51; 0,79; −1,08) → ok. (0,5; 1,0; −1,4), lewa razem z nią.
2. 0,43–0,50 s: prawie bezruch. Dodać drżenie rąk ok. 2° (prosił o nie audyt).
3. 0,40 s (z przodu): lewa dłoń wisi ok. 0,1 studa nad ostrzem. Opuścić y 0,90 → ok. 0,8, żeby naciskała płaz.

**bloodlust v1b.** Głęboki skręt i nagłe rozwarcie ciała: od razu czuć furię, miecz szeroko z prawej. Szlif:
1. 0,40–0,50 s: podniesiona dłoń zza pleców może się kojarzyć z machaniem. Lewa dłoń (−1,20; 2,02; −0,42) → ok. (−1,35; 1,6; −0,5), łokieć mocniej zgięty (ekran −1,25 → −1,42).
2. 0,43–0,50 s: poza stoi. Napinać pięść i pierś do 0,50 s, skręt tułowia o ok. 5° więcej.
3. 0,67–0,77 s: ostrze kantem do kamery prawie znika. Obrócić nadgarstek (może to być błąd podglądu klingi, jak w `duel`).

**huntersSnare v1a.** Dwa osobne akcenty: rzut i szarpnięcie z siadem w tył. Z boku wzorowe zaparcie, kusza działa tak samo. Szlif:
1. 0,14–0,24 s: ręka przy głowie i broń w dole to prawie poza trafienia huntersMark. W 0,22 s dłoń y 1,40 → ok. 0,9.
2. 0,34 s: zza pleców obie ręce są na boki i szarpnięcie jest słabsze niż z boku. Prawa dłoń z 0,22 → ok. 0,6 (ekran 1,50 → 1,69).

**huntersSnare v1b.** Pomysł dobry, z przodu i z boku widać zatrzask. Zza pleców widać pięść i kawałek łuku przy prawym boku, nie szczęki. Poprawki:
1. 0,24–0,31 s: dolna „szczęka” jest schowana za tułowiem. Lewa dłoń (0,64; 0,51; −0,79) → ok. (1,25; 0,1; −0,35) (ekran 0,16 → 0,91).
2. 0,34–0,44 s: zatrzask za blisko ciała. Prawa dłoń (1,53; 0,93; −0,11) → ok. (1,8; 0,9; 0,1) (ekran 1,28 → 1,62), lewa (1,26; 0,40; −0,31) → ok. (1,3; 0,4; 0,0) (0,94 → 1,13).
3. Kusza, 0,21–0,31 s: znika za ciałem, koniec wystaje między nogami; w 0,51–0,54 s wyskakuje nagle po lewej. Obrót −40° → ok. −80°, a powrót zacząć od ok. 0,45 s.

**brandOfLight v1a.** Szeroki, niski krok i obie ręce wciskające buławę; z boku od razu „pieczęć”. Szlif:
1. 0,13–0,22 s: buława nad głową zza pleców zapowiada zwykły cios z góry, jak Święte Uderzenie. W 0,17 s wzniesienie 70° → ok. 45°, dłoń (0,86; 1,24; −0,83) → ok. (1,2; 0,9; −0,8) (ekran 0,33 → 0,64).
2. 0,30–0,46 s: dociśnięcia są zza pleców małe. Biodra w dół o ok. 0,15 studa więcej na każde.

**brandOfLight v1b.** Z boku piękny wypad w jednej linii. Zza pleców głowica jest tam, gdzie w holyStrike v1a i v1b, a zlane nogi i zgięta ręka wyglądają jak bieg. Poprawki:
1. 0,25–0,45 s: nogi w jednej linii. Prawa kostka x 0,20 → ok. 0,0, lewa −0,11 → ok. 0,2 (odstęp na ekranie 0,73 → 1,18).
2. 0,25–0,45 s: lewa ręka nie przedłuża linii. Dłoń x 0,02 → ok. 0,5 (ekran 0,86 → 1,28), łokieć prostszy.
3. 0,28–0,45 s: ok. 0,2 s prawie bez ruchu. Biodra niżej i dalej w przód o ok. 0,15 studa do 0,44 s.

## Różnice a i b
Wszystkie cztery pary różnią się pomysłem i sylwetką. Dokładnej kopii gotowego ruchu nie ma.
Najbliżej: hailstorm v1a do weaveRune v1b; huntersSnare v1a w chwili rzutu (nie trafienia) do huntersMark; brandOfLight v1b do holyStrike.
bloodlust v1b (ręce szeroko, lewa w górze) jest blisko przyszłego taunt v1a; tam trzeba pilnować innego układu.
Gestów religijnych u Kapłana nie widać: v1a trzyma trzonek oburącz, v1b ma ręce osobno.

## Czego nie sprawdzono
Biegu, trzeciej fali gradu ani efektów na filmach nie ma. Przenikania broni nie widać, ale siatki nie były mierzone; najciaśniej jest w huntersSnare v1b (łuk przy piersi i udzie, kusza przy udzie, przypuszczenie) i hailstorm v1b (kij przed twarzą 0,25–0,35 s).
Podane współrzędne to punkt startu: rachunek ekranu zrobiony, osiągalności póz nie liczono solverem.
