# Krytyka rundy 16 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R15.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`, odległości od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). Czasy podane w skali klipu: pętla liczona raz, bez powtórzeń z filmu.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| shieldWall v1a „wał” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| shieldWall v1b „brama” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ, po szlifie miecza |
| miracle v1a „rzucone słońce” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| miracle v1b „nić z nieba” | 4 | 5 | 4 | 5 | 4 | **4,4** | NA STRONĘ, lepsza |
| arcaneTorrent v1a „wąż strażacki” | 4 | 5 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| arcaneTorrent v1b „luneta” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| volley v1b „Trzy garście” (powtórka) | 4 | 4 | 3 | 5 | 4 | **4,0** | NA STRONĘ na granicy; v1a (4,4) nadal lepsza |

## Uwagi i szlif
**shieldWall v1a.** Tarcza nad głową, potem całe ciało spada za nią na kolano: mały człowiek za murem. Nikt w klasie nie ma tarczy w ziemi, więc sylwetka jest własna. Dolna krawędź nie jeździ. Szlif:
1. 0,46–0,88 s: miecz stoi krawędzią do kamery gracza i jest cienką kreską (widać). Obrócić ostrze wokół własnej osi o ok. 30°, położenie bez zmian.
2. 0,66 s: uderzenie w wał prawie niewidoczne zza pleców, poza wygląda na zamrożoną od 0,46 do 0,88 s. Biodra −1,22 → ok. −1,05, tułów 35° → ok. 25°, w 0,77 s mocny powrót jak teraz.
3. 0,48–0,62 s: tarcza lekko wchodzi w pierś (pomiar do 0,12, nie widać). Pochylenie w 0,54 s 13° → ok. 9° albo pierś 48° → ok. 44°.

**shieldWall v1b.** Szerokie otwarcie z herbem do kamery i zatrzaśnięcie z tupnięciem: duży, czytelny zamach, reakcja na cios widoczna lepiej niż w v1a. Sama poza trafienia jest blisko shieldSweep v1a i charge v1b (tarcza w lewo, nisko na nogach); ratują ją poziomo położona tarcza i brak miecza z prawej. Szlif:
1. 0,46–0,90 s: miecz całkiem schowany za ciałem, z prawej widać pustą pięść. Obrót −4° → ok. −35° na zewnątrz (ekran sztychu −0,5 → 1,3). Wtedy ostrze wychodzi obok biodra. Nadgarstek do sprawdzenia solverem.
2. 0,46 s: w chwili trafienia ciało jeszcze opada, najniżej jest dopiero w 0,53 s (biodra −0,55, potem −0,80). Dać −0,7 w 0,46 s, żeby tupnięcie i zatrzask były jednym uderzeniem.

**miracle v1a.** Nabranie światła, łuk w tył pod ciężarem, rzut na jednej nodze: dużo ruchu i mocne wyjście z pętli. Gestu religijnego brak: ręce rozłożone, broń w dłoni, kolana ugięte, żadnych złożonych dłoni. Zza pleców odgięcie skraca postać, a uniesione ręce są bliskie auraOfEndurance v1b i blindingLight v1a. Rzut leci w górę, a leczony stoi obok, stąd funkcja 4. Szlif:
1. 0,71 s: rzut pada 0,11 s po leczeniu; brief dopuszcza 0,07. Klucz 0,65 → 0,63 s i 0,71 → 0,67 s.
2. 0,40–0,60 s: berło odchylone w tył, zza pleców zostaje z niego sama kostka przy dłoni (widać). Wzniesienie 51° → ok. 70°, dłoń bez zmian (czubek z y 3,8 na ok. 4,1, ekran ok. 1,5). Nie kłaść go poziomo nad głową, bo to shieldOfFaith v1b.
3. 0,50 s: ugięcie w pętli małe (biodra −0,24 → −0,33). Dać ok. −0,42. Pętla ma tylko 0,2 s, więc nie więcej, bo zacznie się trząść.

**miracle v1b.** Długi skos od dłoni w niebie do berła, potem jedno pociągnięcie z góry na dół do rannego w niskim kroku. Od razu widać, skąd bierze światło i komu je daje. Skosu w pętli nikt w klasie nie ma. Gestu religijnego brak. Zakończenie bliskie fortuneDice v1b i holyChains v1a (niski wypad, lewa dłoń nisko, broń w prawo). Szlif:
1. 0,73 s: podanie jest 0,13 s po leczeniu, brief dopuszcza 0,07. Klucz 0,66 → 0,63 s, 0,73 → 0,68 s.
2. 0,87 s: uniesienie rannego za małe. Lewa dłoń (−1,25; −0,15; −1,85) → ok. (−1,2; 0,5; −1,85) (ekran −2,01 → −1,97). To też oddzieli koniec od fortuneDice i holyChains.
3. 0,50 s: nić szarpie słabo (dłoń ok. 0,2 studa). Dłoń (−0,74; 2,2; −0,68) → ok. (−0,78; 2,4; −0,6) (ekran −0,98, bez zmian).

**arcaneTorrent v1a.** Naprawia główną wadę obecnej wersji: głowica celuje we wroga, obie dłonie trzymają drzewce (pomiar: lewa 0,01–0,04 od osi), ciężar siedzi w nogach. Siłę promienia widać z postawy. Różdżka też działa. Szerokie nogi ma też iceBarrier v1a, ale kij tam stoi pionowo. Drzewce przylega do boku, przenikania nie widać. Szlif:
1. 0,36 s: odepchnięcie zza pleców słabe (biodra −0,65 → −0,74, głowica 12°). Obie dłonie ok. 0,3 studa bardziej do tyłu, głowica ok. 16° (ekran głowicy −1,68 → ok. −1,5). Kluczy 0,50 i 0,75 s nie ruszać, bo od nich zależy przeskok po 4 s.
2. 0,17–0,23 s, kij: przed tupnięciem prawie nic się nie dzieje, ciało już stoi w wykroku. W 0,19 s biodra −0,42 → ok. −0,25, żeby uderzenie w 0,25 s siadło.

**arcaneTorrent v1b.** Smukła, wysoka sylwetka i kij jak rura na barku: wyraźnie inna niż v1a i różna od firebolt v1b (tam broń z prawej nad głową, lewa ręka z przodu, nogi proste). Pętla żywsza, bo ciało odgina się w tył. Mniej siły: przy wąskich nogach promień wygląda na lekki. Dłonie na drzewcu, kij blisko szyi (pomiar ok. 0,2), bez przenikania. Szlif:
1. 0,25–0,95 s: stopy na ekranie prawie razem (−0,28 i 0,26). Lewa kostka (−0,64; −1,96; 0,55) → ok. (−1,1; −1,95; 0,4) (ekran −0,76), prawa (0,70; −1,95; −0,70) → ok. (0,9; −1,95; −0,5) (ekran 0,53).
2. 0,60–0,68 s: głowica opada do −9° i promień idzie w ziemię (widać z przodu i z boku). Zatrzymać na ok. −4°, dociśnięcie pokazać tułowiem.

**volley v1b, powtórka.** Błąd z R14 usunięty: dłoń cięciwy idzie obok prawego barku (pomiar: przedramię najbliżej 0,27 od tułowia i 0,34 od głowy), na plecach już nie leży. Pierwsza garść siada niżej, trzy coraz szersze kroki i otwarcie rąk czytają się jako seria. Kusza w porządku. Zostaje wada rytmu z łukiem: dłoń nie dochodzi do cięciwy w chwili strzału, więc wygląda to trochę jak machanie pięścią. Pierwsza klatka nadal bliska aimedShot v1b. Szlif:
1. 0,13–0,22 s, łuk: dłoń jest przed barkiem w 0,13 s, ale już w 0,17 s z boku, za wcześnie. Trzymać ok. (0,6; 1,3; −0,8) do 0,18 s (ekran 0,12), potem jednym szarpnięciem do obecnej pozy z 0,22 s.
2. 0,36–0,40 i 0,53–0,58 s: to samo. Dłoń ok. (0,6; 1,3; −0,85) do klatki przed strzałem, a wyjście w bok w 1–2 klatkach.

## Różnice a i b
Każda para różni się pomysłem i sylwetką: klęk za wbitą tarczą / rozkrok z tarczą pod brodą, rzut w górę / ściągnięcie w dół, nisko z biodra / wysoko z barku. Kopii gotowego ruchu nie ma. Bliskie pozy wymienione wyżej.

## Czego nie sprawdzono
Efektów, biegu (`run`), wariantów `move` Strumienia, przeskoku po 4 s kanału i salwy 8 strzał na ocenianych filmach nie ma. Które wersje rund 1–15 wybrał właściciel, nie sprawdzano. Podane współrzędne to punkt startu: ekran policzony, zasięg i nadgarstki bez solvera.
