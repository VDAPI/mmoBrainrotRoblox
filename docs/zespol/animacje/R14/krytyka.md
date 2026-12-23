# Krytyka rundy 14 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R13.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, odległości od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar: czasy zdarzeń bez zmian, żaden ruch nie jest dłuższy od obecnego o więcej niż 0,15 s (`volley` jest krótszy). „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| execute v1a „kat” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| execute v1b „dobicie” | 4 | 4 | 3 | 5 | 5 | **4,2** | NA STRONĘ, po szlifie głowicy |
| volley v1a „Kosa” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| volley v1b „Trzy garście” | 3 | 4 | 2 | 5 | 4 | **3,6** | POPRAWIĆ (łuk); kusza w porządku |
| holyChains v1a „harpun” | 5 | 5 | 4 | 5 | 4 | **4,6** | NA STRONĘ, lepsza |
| holyChains v1b „okowy” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| stormArmor v1a „jarzmo burzy” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ z kijem; różdżka słaba |
| stormArmor v1b „zrzucenie burzy” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |

## Uwagi i szlif
**execute v1a.** Koło mieczem, chwila ciszy z ostrzem w niebie, potem wszystko spada na kolano: wyrok widać bez tłumaczenia, także zza pleców. Sama klatka trafienia jest zza pleców zwykła (ostrze w lewo w górę jak w sunder v1a i rend v1b); ruch ratują zamach i klęk. Szlif:
1. 0,28–0,33 s: rękojeść stoi przed twarzą (widać z przodu; pomiar: ostrze ok. 0,1 od głowy). Obie dłonie ok. 0,3 wyżej i 0,2 bliżej ciała: prawa (0,48; 2,36; −0,59) → ok. (0,48; 2,7; −0,4), lewa (0,30; 1,95; −0,64) → ok. (0,3; 2,3; −0,5) (ekran prawej 0,12 → 0,22). To prawie pełny zasięg rąk.
2. 0,47–0,61 s: sztych nie sięga ziemi (pomiar: ok. 0,35 studa nad nią). Ostrze −21° → ok. −25°.
3. 0,61–0,69 s: przy wstawaniu prawa stopa odjeżdża ok. 0,2 studa w prawo i wraca (pomiar). Zatrzymać ją do 0,69 s.

**execute v1b.** Celowanie na jednej nodze i ciężki wypad na rękojeść są dobre z boku i z przodu. Zza pleców ostrze jest krótkie i ciemne, więc siła widać słabiej niż w v1a. Szlif:
1. 0,40–0,63 s: głowica miecza siedzi przy brodzie (widać z przodu; pomiar: odstęp od −0,04 do 0,06). Dłonie niżej: w 0,40 s o ok. 0,3 (prawa y 1,44 → 1,15), w 0,47–0,61 s o ok. 0,2, ten sam kąt. W 0,61 s pilnować, by sztych nie wszedł w ziemię.
2. 0,54–0,61 s: drugie dociśnięcie jest małe (dłonie opadają ok. 0,3 studa). W 0,54 s podnieść biodra jeszcze o ok. 0,2, żeby było z czego docisnąć.

**volley v1a.** Szeroki, niski rozkrok, łuk poziomo, ciało kosi w prawo, a dłoń co chwilę odskakuje w górę: rytm serii widać. Stopy stoją. Bliskie doubleShot v1b (nisko, łuk skośnie), ale rozkrok i obrót rozdzielają. Szlif:
1. 0,12–0,22 s: przed pierwszą salwą nic się nie dzieje, poza stoi. W 0,15 s biodra ok. 0,25 wyżej, żeby pierwsze uderzenie też siadło.
2. 0,52–0,62 s, kusza: łoże chowa się za plecami, a szarpnięć prawej ręki prawie nie widać. Prawą dłoń przy szarpnięciu wyrzucić w bok, do ok. (1,3; 0,6; −0,2) (ekran ok. 1,03).

**volley v1b.** Pomysł zrozumiały, końcowe otwarcie rąk ładne, ale rytm zlewa się w machanie jedną ręką. Z łukiem jest błąd. Poprawki:
1. 0,17–0,23, 0,37–0,42 i 0,55–0,58 s, łuk: dłoń cięciwy przechodzi przez kark i bark na wylot (pomiar: odstęp 0), a w chwili trafienia leży na plecach (widać zza pleców). Poprowadzić ją obok prawego barku: w 0,22 s (0,23; 1,21; 0,34) → ok. (1,05; 1,35; 0,15) (ekran 0,37 → 0,99), w 0,40 s → ok. (1,1; 1,35; 0) (0,96), w 0,58 s → ok. (1,1; 1,4; −0,25) (0,83).
2. Klatka przed każdym strzałem, łuk: dłoń przed prawym barkiem, ok. (0,6; 1,25; −0,75), nie przed szyją. Wtedy ruch idzie krótko w bok, bez skrótu przez ciało.
3. 0,22 s: pierwsza garść to zwykły wykrok, blisko aimedShot v1b. Od razu niżej: biodra −0,3 → ok. −0,45.

**holyChains v1a.** Najlepszy ruch rundy: rzut w ziemię, potem ciało odrzucone w tył i drugie pociągnięcie. Linę widać, choć jej na filmie nie ma. Bez gestów religijnych. Szlif:
1. 0,25–0,30 s: sama klatka jest blisko fortuneDice v1b (niski wypad, lewa ręka nisko, buława w prawo) i circleOfLight v1a. Szarpnięcie to rozdziela, ale jeśli wejdą obie, tu wyrzucić lewą dłoń dalej w przód i w dół: (−1,22; −0,55; −1,9) → ok. (−1,05; −0,75; −2,0) (ekran −2,01 → −1,91).
2. 0,25–0,32 s: głowa mocno przechylona na bok (widać zza pleców i z przodu). Wyprostować o ok. 10°.

**holyChains v1b.** Rozerwanie na boki od 0,45 s jest czytelne i szerokie. Trafienie słabsze: zza pleców skrzyżowania nie widać, jest buława przy głowie w lewo, jak w holyStrike i brandOfLight. Nie wygląda na modlitwę ani na znak krzyża. Szlif:
1. 0,25–0,30 s: opuścić buławę: kąt +49° → ok. −15°, w lewo ok. 70°. Głowica schodzi z (−1,22; 1,8; −2,57) do ok. (−2,2; −0,1; −2,2) (ekran −2,34 → −3,0): moment zamknięcia idzie w ziemię, tam gdzie łańcuchy, i nie udaje ciosu. Zakres nadgarstka do sprawdzenia solverem.
2. 0,25 s: lewy łokieć wystawić w lewo o ok. 0,3 studa, żeby drugą rękę było widać obok tułowia.

**stormArmor v1a.** Z kijem długa belka na barkach i ciężar w kolanach: nikt w klasie jej nie ma. Krzyża nie przypomina: belka jest skośna i wystaje prawie tylko w prawo (ekran od −0,85 do 3,5), łokcie zgięte, nogi szeroko. Nie wyśrodkowywać jej i nie prostować rąk. Szlif:
1. 0,25–0,48 s, różdżka: belki nie ma, zza pleców mała rzecz na karku i dwie zgięte ręce, jak drapanie się po plecach. Skierować różdżkę w prawo, na zewnątrz barku (czubek ok. (2,5; 1,5; 0,3), ekran −0,2 → 2,3), lewa pięść zostaje przy barku. Zakres nadgarstka do sprawdzenia.
2. 0,35–0,47 s: wypchnięcie ciężaru małe (biodra ok. 0,3 w górę). Dodać ok. 0,15 i wyraźniejszy przechył belki.

**stormArmor v1b.** Skulenie, wybuch w powietrze, ciężkie lądowanie: mocny kontrast, od razu widać z obiema broniami. Jedyny skok wśród porównanych ruchów Maga. Bardziej wybuch niż pancerz, dlatego funkcja 4. Szlif:
1. 0,53–0,62 s, kij: dolny koniec wchodzi ok. 0,15 studa w ziemię (pomiar). Prawa dłoń y −0,30 → ok. −0,1.
2. 0,53–0,65 s: po lądowaniu zamknąć pancerz: obie dłonie ok. 0,3 bliżej ciała i pierś w górę, żeby burza na nim została, zamiast tylko wylecieć.

## Różnice a i b
Wszystkie pary różnią się pomysłem i sylwetką: cięcie z klękiem / pchnięcie z wypadem, łuk poziomo / pionowo, rzut i ciągnięcie / zamknięcie i rozerwanie, belka na ziemi / skok. Kopii gotowych ruchów brak; bliskie poza zdarzenia wymienione wyżej.

## Czego nie sprawdzono
Biegu (`run`), efektów, łańcuchów, strzał i wersji 5A (osiem strzał) na filmach nie ma. Podane współrzędne to punkt startu: ekran policzony, zasięg rąk sprawdzony tylko dla execute, reszta z grubsza.
