# Krytyka rundy 21 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R20.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`. „Niesprawdzone” = pomysł bez rachunku.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia w punkt z błędem do 0,1 studa; większy błąd jest podany.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| deepFreeze v1a „wieko” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| deepFreeze v1b „oddech mrozu” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| tempest v1a „uwieszony u pioruna” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| tempest v1b „tupnięcie gromu” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| drive v1a „zagon” | 4 | 3 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| drive v1b „tupnięcie” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| guardianAngel v1a „uderzenie skrzydeł” | 3 | 2 | 4 | 5 | 4 | **3,6** | POPRAWKA (kryterium 2 < 3: poza „T”) |
| guardianAngel v1b „pod skrzydłem” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |

## Uwagi i szlif
**deepFreeze v1a.** Szeroko otwarty zamach, trzask i zupełny bezruch na złączonych, prostych nogach: rytm lodu jest dobry, a wąski „sopel” z poziomą bronią odróżnia się od wykroków w puli. Zza pleców dłoń wisi wysoko nad bronią, więc w trafieniu wieko jest jeszcze otwarte, a domyka się dopiero w 0,50 s i tylko trochę. Z różdżką poza jest krewna `firebolt` v1b. Szlif:
1. 0,34–0,45 s: dłoń niżej i bardziej z przodu: (−1,42; 2,25; −0,67) → (−1,3; 1,9; −1,1) (ekran −1,57 → −1,68, zasięg sprawdzony).
2. 0,50–0,58 s: dłoń dociśnięta do głowicy: (−1,37; 1,56; −1,00) → (−1,27; 0,98; −1,16) (ekran −1,69 → −1,68, zasięg sprawdzony; dotyk broni sprawdzić na klatkach, w różdżce też).

**deepFreeze v1b.** Wdech w tył i jaskółka: jeden skos od dłoni po prawą stopę, z boku najładniejsza poza Maga w rundzie. Zatrzymanie na jednej nodze do 0,52 s opowiada zamrożenie i kierunek na cel. Takiej pozy na jednej nodze klasa nie ma. Szlif:
1. 0,34–0,52 s: dłoń trochę dalej od głowy, dziś czyta się jak uniesiona pięść: (−0,95; 1,08; −2,18) → (−1,4; 1,2; −2,0) (ekran −1,91 → −2,22, zasięg sprawdzony), palce otwarte do celu.
2. 0,11–0,27 s: zza pleców wdechu prawie nie widać (postać stoi, kij nieruchomy). Barki o ok. 8° mocniej w tył albo wolna dłoń szerzej w bok (niesprawdzone).

**tempest v1a.** Odważny pomysł, jest wysokość i mocne lądowanie w 0,78 s. Ale w samym trafieniu zza pleców nie widać uwieszenia: lewa ręka jest na ekranie tylko 33° nad poziomem i kończy się na wysokości twarzy, więc postać wygląda, jakby przewracała się w powietrzu. Najmocniejsza chwila przychodzi 0,23 s po trafieniu. Szlif:
1. 0,55–0,64 s: lewa ręka naprawdę w niebo: (−2,60; 3,27; 0,13) → (−2,02; 3,64; −0,19) (ekran −2,20 → −1,85, na ekranie 33° → 63°, zasięg sprawdzony).
2. 0,45–0,64 s: przechył ciała (`root` z) z 24–26° na ok. 14–16°, stopy pod lewą dłonią: lina, nie upadek (niesprawdzone).

**tempest v1b.** Najlepsze wyczekanie rundy: noga wysoko w bok, 0,35–0,43 s zawieszenia, potem cały ciężar w ziemię dokładnie w trafieniu. Góra i dół burzy w jednym ruchu. Sama poza trafienia z różdżką jest prawie taka jak w `wovenShields` v1a (szeroki przysiad, prawa ręka w górę, lewa w dół); różni je zamach i kierunek przechyłu. Szlif:
1. 0,55–0,72 s: przechył w lewo (`root` z) z 13–14° na ok. 18°, żeby ciężar leżał na nodze, która tupnęła, i poza odeszła od `wovenShields` (niesprawdzone, stopy przeliczyć).
2. 0,55–0,72 s: mimo „bicia gromów” postać stoi. Dwa krótkie ugięcia po 0,05–0,08 studa pokażą uderzenia piorunów (niesprawdzone).

**drive v1a.** Mocny przechył w prawo, łuk 44° w górę do przodu, już nie za plecy. Dwie wady. Z kuszą trafienie jest niemal identyczne z `netShot` v1a (widać przy zestawieniu: ten sam szeroki przysiad, ta sama kusza). Zagarnięcie z prawej na lewą, czyli cała opowieść, od 0,62 s chowa się zza pleców za głową. Szlif:
1. 0,30–0,68 s, łuk i kusza: prawdziwy wypad w prawo, lewa noga prosta (tak chciał brief). Lewa kostka (−0,89; −1,65; −0,53) → (−1,7; −1,75; −0,4) (ekran −1,04 → −1,68, zasięg sprawdzony, kolano 32°).
2. 0,62–0,68 s: dłoń ma wyjść z lewej strony głowy. 0,62: (0,27; 1,86; −1,65) → (−0,38; 1,76; −1,50) (ekran −0,59 → −1,08); 0,67: (−0,46; 1,01; −1,47) → (−0,96; 0,95; −1,41) (ekran −1,14 → −1,54). Zasięg sprawdzony, kolizję z ręką łuku sprawdzić na klatkach.

**drive v1b.** Strzał na jednej nodze, tupnięcie i ręce szeroko jak ściana w 0,45–0,55 s, potem ściągnięcie do pasa. Zza pleców widać każdy etap poza samym zamknięciem, a z kuszą jest równie czytelnie. Trafienie jest krewne `arrowRain` v1b (też jedna noga i łuk w górę), ale noga i ciąg dalszy są inne. Szeroki rozkrok rąk trwa ok. 0,1 s i jest niski, u Łowcy nie przeszkadza. Szlif:
1. 0,63–0,71 s: prawa ręka znika za tułowiem i ściąganie widać tylko po łuku. Całe ciało ma ciągnąć: tułów o ok. 8–10° w tył, biodra o 0,2 studa niżej (niesprawdzone).
2. 0,67–0,70 s: górne ramię łuku schodzi przy samej piersi (pomiar 0,56 studa od osi tułowia). Na filmie nie przenika; na grubym stroju może.

**guardianAngel v1a.** Tak, ręce w locie dają „T”. Pomiar na ekranie gracza w trafieniu (0,45 s): z berłem lewa ręka 16° i prawa 13° nad poziomem; z Kosturem Świętym lewa 16° nad, prawa 7° **pod** poziomem. Tułów jest zza pleców pionowy, więc z kosturem to wprost poza krzyża, od 0,40 do ok. 0,50 s. „Głębokie V” istnieje tylko w widoku z przodu. Zamach, lot i miękkie lądowanie są dobre, więc pomysł zostaje. Poprawki:
1. 0,45–0,53 s, berło: obie ręce ok. 50° nad poziomem na ekranie. Lewa (−2,05; 2,65; −0,56) → (−1,53; 3,18; −0,70) (56°), prawa (1,89; 2,48; 0,83) → (1,66; 3,05; 0,38), broń 85°/173° (49°). Zasięg sprawdzony.
2. 0,38–0,53 s, kostur: prawa dłoń nie sięga wysoko z kijem (błąd ponad 1 stud), więc ma zostać nisko: (2,04; 1,89; 0,78) → (1,6; 0,9; 0,3), kij 80°/−90° (ręka 53° w dół, ekran 1,54, zasięg sprawdzony), lewa wysoko jak w punkcie 1. Wychodzi jeden skos zamiast „T”.
3. 0,31–0,42 s: ręce mijają poziom w różnym czasie. Lewa ma być nad barkiem już w 0,36 s, prawa dopiero po 0,40 s; dziś w 0,42 s obie są w granicach 10° od poziomu.

**guardianAngel v1b.** Od razu widać osłonę: długi boczny wypad, ręka jak dach, pochylenie nad kimś obok i przytrzymanie. Nie ma „T” ani gestu religijnego. Sylwetki nikt w klasie nie powtarza; ręka nad głową jest tylko krewna `blindingLight` v1a. Szlif:
1. 0,53–0,65 s, kostur: kij opada z 49° do 32° i wygląda, jakby wypadał z ręki. Trzymać ok. 49° jak w trafieniu (osiągalne z tej samej dłoni, wychodzi 47°).
2. 0,45–0,60 s: lewa dłoń płasko, wnętrzem w dół, i palce poza obrys głowy; dziś zza pleców może wyglądać na zasłanianie własnej głowy (niesprawdzone; sama ręka dalej już nie sięga, błąd 0,4).

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: bezruch na dwóch nogach / jaskółka, w powietrzu / przy ziemi, przechył / tupnięcie, lot / osłona.
Kapłan: złożonych dłoni i klęku nie ma. Poza krzyża tylko w `guardianAngel` v1a (kostur wyraźnie, berło blisko).
Nie wybierać razem: drive a (przed szlifem) + netShot a, tempest b + wovenShields a, drive b + arrowRain b (słabsze podobieństwo).

## Budżet i czego nie sprawdzono
Mag i Łowca dłużsi od starych ruchów o 0,11–0,15 s (`drive` dokładnie na granicy), `guardianAngel` krótszy o 0,06–0,07 s. `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano. Stopy stojące nie wchodzą w ziemię (kostki min. −1,96). Broń nie wchodzi w tułów ani głowę (pomiar uproszczonymi bryłami i klatki). W kuszy obie dłonie są na kolbie w chwili strzału.
Pliki `drive@…_geste.png` mają tylko jedną klatkę (0,30 s), reszta jest czarna; gęste klatki wycięto z mp4.
Biegu (`run`) i efektów na filmach nie ma. Kolizji po proponowanych zmianach nie liczono. Które wersje rund 1–20 wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
