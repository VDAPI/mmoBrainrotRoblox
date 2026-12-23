# Krytyka rundy 12 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R11.
„Widać” = klatki i mp4 co ok. 1/30 s. „Pomiar” = `dump.luau` + `kin.py` i odległość broni od uproszczonych brył ciała. „Przypuszczenie” = nie widać na filmie.
Pomiar: czasy zdarzeń bez zmian, długość +0,10…+0,15 s względem obecnej, broń nie wchodzi w tułów ani głowę, stojące stopy nie jeżdżą. „Ekran” = 0,87·x + 0,5·z (ujemne = w lewo).

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| battleCry v1a „iglica” | 5 | 5 | 4 | 5 | 5 | **4,8** | NA STRONĘ, lepsza |
| battleCry v1b „za mną!” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ |
| deadlyBolt v1a „na kolanie” | 3 | 4 | 4 | 5 | 5 | **4,2** | NA STRONĘ |
| deadlyBolt v1b „z góry” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| emberShield v1a „ściana z żaru” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| emberShield v1b „płaszcz żaru” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| blink v1b (ponownie, R10: 3,8) | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Runda 12: uwagi i szlif
**battleCry v1a.** Skulenie i wystrzał w pion: ostrze prosto w niebo, płazem do kamery, stopy szeroko. Nikt w klasie nie ma takiej linii. Z tarczą równie czytelne. Szlif:
1. 0,45 i 0,61 s: dwa szarpnięcia zza pleców są małe, rusza się tylko ręka. Biodra −0,34 → ok. −0,55 i −0,42 → ok. −0,7, żeby ugięły się kolana.
2. 0,07–0,20 s: broń chowa się za ciałem, zza głowy wystaje cienka kreska. Dłoń (0,8; −0,35; −0,95) → ok. (1,3; −0,45; −0,6) (ekran 0,22 → 0,83).

**battleCry v1b.** Głęboki zamach w prawo, tupnięcie z wykrokiem i ostrze machające jak chorągiew: żywe i do drużyny. Dłoni przy ustach zza pleców nie widać, wygląda jak pięść przy uchu. Szlif:
1. 0,40–0,43 i 0,57–0,60 s: ostrze staje do kamery kantem i prawie znika w połowie machnięcia. Obrócić je wokół własnej osi tak, by zostało płazem do kamery.
2. 0,30–0,75 s: łokieć lewej ręki ok. 0,4 studa w lewo i w górę, żeby był trójkąt „trąby”, nie garda.

**deadlyBolt v1a.** Ciężki klęk, bezruch przed strzałem i krótki odrzut: spokojna egzekucja, z boku wzorowa. Zza pleców kusza jest w połowie zasłonięta głową, a górą ciała przypomina piercingArrow v1a; ratuje klęk. Z łukiem czytelniej. Szlif:
1. 0,36–0,50 s, kusza: obie dłonie ok. 0,3 studa w lewo: prawa (0,33; 0,48; −0,79) → x ok. 0,03, lewa (0,31; 0,50; −1,16) → x ok. 0 (ekran −0,11 → −0,37 i −0,31 → −0,58). Głowa pochylona za nimi.
2. 0,15–0,20 s, łuk (pomiar): dolny koniec wchodzi w ziemię do 0,26 studa. Lewa dłoń w 0,17 s y −0,96 → ok. −0,65.

**deadlyBolt v1b.** Kusza pionowo nad głową (0,20–0,27 s), powolne opadnięcie na cel, po strzale całe ciało spada razem z bronią: trzy wyraźne momenty. Kusza stoi obok głowy i jest widoczna cały czas. Stanie na palcach zza pleców ledwo widać. Szlif:
1. 0,30–0,50 s: stopy blisko siebie, żeby ciało było słupem i nie myliło się z Ciężkim Bełtem. Kostki (0,43; 0,37) → ok. (0,2; 0,25) i (−0,40; 0,03) → ok. (−0,2; 0,05) (ekran 0,56 → 0,30 i −0,33 → −0,15).
2. 0,37–0,50 s, łuk (pomiar): łuk celuje ok. 10° w górę, a miał lekko w dół. Przechylić górny koniec do przodu o ok. 20°.
3. 0,50 s, łuk: poza jest blisko doubleShot v1a (skośny łuk na stojąco). Lewa dłoń y 0,75 → ok. 1,3, razem z węższymi stopami.

**emberShield v1a.** Tupnięcie w szeroki przysiad, wyrwanie ognia od ziemi i przedramię przed twarzą: najszersze nogi w klasie, wbity kij stoi nieruchomo. Dłoń nie dotyka twarzy (z boku widać odstęp). Szlif:
1. 0,23–0,45 s, różdżka: góra ciała jest blisko fireball v1a z różdżką (lewa dłoń w górze, prawa ręka w bok). Prawa dłoń (2,2; 0,2; −0,3) → ok. (1,6; −0,5; −0,6) (ekran 1,76 → 1,09), różdżka przy ziemi jak kij.
2. 0,28–0,40 s: po trafieniu obraz prawie stoi, „wypchnięcia nad czoło” nie widać. W 0,35 s lewa dłoń y 1,95 → ok. 2,3, biodra ok. 0,2 studa wyżej.

**emberShield v1b.** Zamach poły dookoła ciała jest płynny, z przodu przedramię pod brodą naprawdę osłania. Zza pleców w chwili trafienia lewa ręka to tylko guzek przy głowie i zostaje sam skos broni. Szlif:
1. 0,28–0,35 s: mocniejszy skręt. Biodra −32…−37° → ok. −60° (brief: −65°), wtedy kamera widzi lewy bok i zgiętą rękę.
2. 0,18–0,23 s: dłoń nad głową przez chwilę daje fireball v1a. Prowadzić ją na wysokości barku: (−1,14; 2,29; −1,11) → ok. (−1,5; 1,3; −1,0) (ekran −1,54 → −1,81).
3. 0,27–0,30 s: dłoń dotyka brody (widać z przodu, pomiar: odstęp 0–0,06). Opuścić o ok. 0,25 studa.

## Ponowna ocena rundy 10
**blink v1b.** Wszystkie trzy zarzuty usunięte. Słup bokiem jest gotowy w 0,07 s i trwa do 0,13 s, wyjście jest bokiem w lewo, a ręka zamiata nisko, więc z fireball v1a już się nie myli. Broń nie dotyka ciała. Nadal lepsza v1a „nurek” (4,4 w R10). Szlif:
1. 0,20–0,33 s: zza pleców wyjście wygląda jak krok w biegu, nogi blisko staticShock v1b. Biodra −0,34 → ok. −0,55, przednia kostka x −0,42 → ok. −0,8 (ekran −0,73 → −1,06).
2. 0,17 s: jedna klatka z pełnymi plecami i rękami na boki to jeszcze ślad starej pozy. Lewa dłoń w tej klatce ok. 0,4 studa niżej.

## Różnice a i b
Wszystkie pary różnią się pomysłem i sylwetką. battleCry: w obu broń jest w górze, ale pion i tupnięcie na wprost odróżniają się od skosu z wykrokiem i machaniem.
Powtórzeń z gotowymi ruchami klas brak. Blisko: deadlyBolt v1b z łukiem do doubleShot v1a, emberShield v1a z różdżką do fireball v1a, emberShield v1b do fireball v1a (tylko chwila ok. 0,20 s).

## Czego nie sprawdzono
Biegu (`run`), efektów, płaszcza i strojów na filmach nie ma, przeniesienia postaci w blink też nie. Tarczy, nóg i zagłębienia palców stóp nie mierzono, tylko obejrzano.
Podane współrzędne to punkt startu: rachunek ekranu zrobiony, osiągalności póz i odstępów po zmianie nie liczono solverem.
