# Krytyka rundy 18 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R17.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`. „Przypuszczenie” = nie widać na filmie.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver `kin.py` na jednej klatce trafia w punkt do 0,1 studa.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| carnage v1a „skrzydła” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| carnage v1b „spuszczony z łańcucha” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| prayer v1a „czuwanie” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ (kostur: wyjąć z ziemi) |
| prayer v1b „spokojna woda” | 5 | 4 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |
| sealCage v1a „zatrzask” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| sealCage v1b „łańcuch” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| elementalBurst v1a „chlust” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| elementalBurst v1b „rzutka” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Modlitwa: czy przyklęk v1a to modlitwa?
**Nie czyta się jako modlitwa kościelna.** Widać: dłonie daleko od siebie, plecy proste, głowa wysoko, broń w prawej ręce. Czyta się jako medyk albo strażnik, który klęka i wyciąga otwartą dłoń. Stary ruch miał złożone dłonie i pochyloną głowę; tego już nie ma. Sam klęk pojawia się też w `judgement` v1b i u Wojownika w `warBanner` v1b.
v1b to siad po turecku: medytacja, spokój, nie gest kościelny. Kojarzy się z medytacją Wschodu, ale nie z konkretnym obrzędem. Obie wersje spełniają zakaz.

## Uwagi i szlif
**carnage v1a.** Skulenie, wyrzut rąk, dwa niskie kroki drapieżnika. Bez makabry. W samej chwili trafienia „skrzydeł” jeszcze nie ma: dłonie są przed biodrami (pomiar z −0,41 i −0,24), za plecy idzie dopiero prawa, do 0,49 s. Zza pleców zostaje niski przysiad z mieczem w prawo, z rodziny `bloodlust` v1b, `charge` v1a i `intercept` v1a. Szlif:
1. 0,40 s: dłonie już w tyle. Lewa (−2,10; 0,23; −0,41) → (−2,0; 0,3; 0,1), prawa (1,31; −0,43; −0,24) → (1,55; −0,45; 0,1) (ekran −2,04 → −1,69 i 1,01 → 1,40; zasięg sprawdzony, tarczę sprawdzić).
2. 0,32 s: prawe przedramię wchodzi w tułów na ok. 0,26 (pomiar, na filmie zasłonięte). Dłoń ok. 0,2 dalej do przodu.

**carnage v1b.** Pięść nad głową, upadek na trzy kończyny, ostrze staje pionowo za plecami, potem jeszcze jedno szarpnięcie. Najbardziej dziki ruch klasy, sylwetki nikt nie ma; najbliżej jest `earthquake`, ale tam ostrze leży. Bez makabry: bije w ziemię, nie w ciało. Szlif:
1. 0,40–0,68 s: pięść w ziemi chowa się dokładnie za lewą nogą (ekran obu −1,19). Dłoń w wersji z tarczą (−0,45; −1,35; −1,60) → (−1,0; −1,3; −1,5) (ekran −1,62, zasięg sprawdzony); w wariancie bez tarczy tak samo o ok. 0,5 w lewo (niesprawdzone).
2. 0,40–0,68 s, tarcza: krawędzią do kamery, czyli kreska (widać). Obrócić o ok. 30° herbem do kamery; dolny brzeg zostaje w ziemi.
3. 0,40 s: z kamery gracza dominują biodra. Obniżyć je o ok. 0,1 studa, żeby plecy i głowa wyszły na pierwszy plan.

**prayer v1a.** Dłoń po lewej, broń po prawej, wszystko widać zza pleców. Oddech unosi lewą dłoń o 0,7 studa: pętla żyje, szwów nie widać. Wada: poza to prawie `judgement` v1b i `fortuneDice` v1b (niski klęk, buława w prawo, lewa ręka w bok). Ratuje ją 3 s spokoju. Szlif:
1. 0,3–3,2 s, kostur: dolny koniec jest 0,37–0,39 studa w ziemi przez cały kanał (pomiar; w spoczynku 0,14). Prawa dłoń z y −0,44 na −0,1 (zasięg sprawdzony, kostur nadal pionowo). Buława może iść razem z nią.
2. 0,40–2,00 s: dłoń ze światłem bliżej przodu, żeby gest był „trzymam światło”, a nie „zapraszam”: (−1,67; 0,05; −0,84) → ok. (−1,35; 0,3; −1,1) (ekran −1,87 → −1,72, zasięg sprawdzony). Klucze 0,40, 1,40 i 2,00 s identyczne.

**prayer v1b.** Jedyny siad w klasie, rozpoznawalny natychmiast także po samym kształcie. Wejście miękkie, wstanie czyste. Kapłan jest spokojny i symetryczny. Wada: na wdechu buława unosi się razem z ręką jak dzwonek albo grzechotka. Szlif:
1. 0,80 s (i proporcjonalnie 1,68 s): prawa dłoń prawie zostaje przy kolanie, buława leży. (1,9; −0,57; −0,63) → ok. (1,75; −1,0; −0,8), broń z 32° na ok. 12° (dłoń w zasięgu; dokładnie 12° solver jeszcze nie dał).
2. 0,80 s: oddech przejmuje lewa dłoń: y −0,43 → −0,1 (zasięg sprawdzony).
3. Kostur leży na skos przez kolana i jest mniej spokojny niż buława. Do przyjęcia; nóg nie przecina (pomiar).

**sealCage v1a.** Szerokie otwarcie na jednej nodze, tupnięcie, zatrzask, potem rygiel w poziomie. Najlepiej z całej czwórki opowiada nazwę. Kij skosem w lewo w górę jest bliski `fireball` v1b i `arcaneTorrent` v1a; zamknięcie z szeroka i rygiel rozdzielają. Szlif:
1. 0,34–0,42 s: lewa dłoń ginie przy głowie. (−0,71; 1,11; −1,31) → (−0,95; 1,2; −1,2) (ekran −1,27 → −1,43, zasięg sprawdzony, dłoń zostaje przy drzewcu).
2. 0,34–0,57 s, różdżka: zza pleców widać tylko koniec, a rygla prawie wcale. Prawą dłoń z x 0,0 na ok. 0,3 i różdżkę równolegle do ekranu, żeby wystawała z obu stron tak daleko, jak się da.
3. 0,52 s: rygiel trwa 2–3 klatki. Zatrzymać poziomą broń o 0,05 s dłużej kosztem powrotu.

**sealCage v1b.** Sięgnięcie i odchylenie do tyłu z bocznego widoku są dobre. Zza pleców szarpnięcie słabo widać: dłoń zostaje na wysokości barku i wygląda na otwartą, a postać jakby siadała na krześle albo traciła równowagę. Głowica (50°) mierzy w niebo, nie w krąg. Pochylenie w prawo z lewą ręką w bok bliskie `wovenShields` v1a. Szlif:
1. 0,34 s: pięść od razu nisko za biodrem: (−1,98; 1,01; 0,74) → (−1,6; 0,3; 0,85) (ekran −1,35 → −0,97, zasięg sprawdzony także z różdżką). Wtedy łańcuch idzie z góry w dół przez cały ekran. Dobicie w 0,55 s zostaje, trochę niżej.
2. 0,34–0,42 s, kij: głowica z 50° na ok. 35–40°, żeby wskazywała krąg (brief: 37°; w tej pozie niesprawdzone).
3. 0,34 s: mniej przechyłu na bok (root i talia z), zostaje odchylenie do tyłu; wtedy to zaparcie, nie upadek.

**elementalBurst v1a.** Głowica nisko z lewej, drugi koniec kija wysoko z prawej, potem szybki łuk przez cel w prawo do góry. Kierunek i siła czytelne od razu, małe nogi, dobre do serii. Różdżka też czytelna. W samym trafieniu poza podobna do `fireball` v1b, ale tor i otwarta lewa ręka są inne. Szlif:
1. **Przy wdrożeniu:** `SkillVfx.elementalBurst` ma `launch = "both"`, czyli środek między dłońmi. Lewa ręka jest wtedy daleko w bok, więc pocisk wyleciałby z powietrza na lewo od piersi (pomiar różdżki: ok. (−0,7; 1,0; −0,8)). Trzeba puścić go z końca broni.
2. 0,38 s: lewa dłoń dalej w tył jako przeciwwaga: (−2,19; 1,02; 0,06) → (−1,9; 1,2; 0,5) (ekran −1,88 → −1,40, zasięg sprawdzony). Odsłania głowicę.

**elementalBurst v1b.** Rzut lotką czytelny, całe ciało idzie za ręką. Uniesiona lewa ręka i kij stojący z prawej są bliskie `fireball` v1a i `counterspell` v1a. Tylna noga chowa się za przednią i zza pleców postać chwilami jakby się potykała. Szlif:
1. **Przy wdrożeniu:** pocisk z lewej dłoni (`launch = "l"`), dziś „both” wypuściłby go sprzed brzucha.
2. 0,38–0,48 s: lewa stopa w bok, żeby nie krzyżowała nóg: (−0,60; −1,41; 0,84) → (−1,0; −1,5; 0,75) (ekran −0,10 → −0,49, zasięg sprawdzony).
3. 0,18–0,31 s, różdżka: znika za głową, a jej koniec wystaje nad czubkiem jak klocek (widać). Prawa dłoń w 0,25 s (1,37; 0,45; −1,12) → (1,5; 0,1; −0,5), obrót −6° → −50° (ekran 0,64 → 1,06, zasięg sprawdzony).

## Różnice a i b
Każda para różni się pomysłem i sylwetką: ręce w tył / pięść w ziemi, klęk / siad, zamknięcie w przód / szarpnięcie w tył, zamach bronią / rzut dłonią. Kopii gotowego ruchu nie ma, bliskie pozy wymienione wyżej.

## Budżet i czego nie sprawdzono
Ruchy dłuższe od starych o 0,05–0,15 s, w limicie (`carnage` v1b dokładnie na granicy 0,15). Kij i różdżka Maga nie wchodzą w tułów, głowę ani nogi (pomiar uproszczonymi bryłami). `dump.luau` przyjął czasy zdarzeń; testów repo nie uruchamiano.
Efektów, biegu (`run`) i serii trzech rzutów na filmach nie ma. Miejsce startu pocisku wynika z kodu i pomiaru dłoni, nie z filmu. Kolizji tarczy po proponowanych zmianach nie liczono. Które wersje wybrał właściciel, nie sprawdzano. Współrzędne to punkt startu do solvera.
