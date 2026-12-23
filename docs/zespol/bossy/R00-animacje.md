# R00: audyt ruchów pięciu bossów (2026-12-23)

Filmy i arkusze: `/mnt/project-files/zespol/bossy/R00-animacje/<boss>/` (113 ruchów, `pomiary.txt` z liczbami).
Narzędzie: `tools/anim/bossfilm/` (README w folderze). Ruch liczą moduły gry, ciało to manekin z kości.

**Skala ocen:** 5 zostaje, 4 drobna poprawka, 3 działa, ale bez ciężaru, 2 do przerobienia, 1 nie spełnia roli.

**Czego oceny nie wiedzą na pewno.** Kierunek i długość broni są oszacowane, więc uwagi o czubku (oznaczone ≈) trzeba
potwierdzić na prawdziwym modelu. Szkielet Vaelgratha jest cały oszacowany, bo w repo nie ma jego zrzutu. Akcje oceniałem
z arkuszy i liczb; stany (straż, bezruch, drgnięcie) z liczb i z próbki arkuszy.

## Najpierw do przerobienia

1. **Vaelgrath, wspólny ryk zamiast ataków.** `iceComet`, `frostTomb`, `absoluteZero`, `vg_avalanche`, `vg_iceComets`,
   `vg_frostOrbs` i `vg_skyShards` to jeden ruch (różnica poniżej 0,02). Cztery wzory `vg_*` nie mają wpisu w `abilities`
   stylu `wyvern` i lecą na ruch zapasowy. Z sylwetki nie da się poznać, co nadchodzi.
2. **Vaelgrath `vg_skyShards`.** Cios w animacji pada 0,6 s po obrażeniach (1,8 s zamiast 1,2 s), a smok w locie prostuje się jak na ziemi.
3. **Vaelgrath `tail`.** Ogon nigdy nie trafia w linię przed smokiem: w chwili ciosu jest z tyłu i z boku. Zapowiedź widać dopiero po 0,63 s.
4. **Grimrok `splitter`.** Tasak ląduje pod nogami zamiast na linii pęknięcia (≈), prawa dłoń siedzi w brzuchu przez 0,9 s.
5. **Azgor `cleave` i `hew`.** W chwili ciosu miecz jest już za nim (≈), najszybszy był 0,15 s wcześniej. Gracz dostaje po przejściu ostrza.
6. **Azgor `rend`.** Zamach chowa miecz za ciałem, a kończy się ostrzem w górze: obrażenia padają, gdy broń mija gracza o kilkanaście studów (≈).
7. **Grimrok `axeFan`, `bombs`, `leap`.** Ramię przeskakuje 45°, 52° i 68° w jednej klatce. Przyczyna: klucz ciosu z „out” rusza od razu z pełną prędkością.
8. **Hrimvald `brand`, `walls`, `rage`.** Olbrzym krzyżuje ręce na piersi lub przy głowie. Brak kierunku i ciężaru.
9. **Hrimvald `boulder`.** Schylenie, podniesienie i rzut w 0,85 s przy 68 studach wzrostu: waży tyle, co człowiek.
10. **Wejścia wszystkich bossów.** 0,5 s i koniec po nieco ponad sekundzie. U Grimroka to zaledwie skinienie.

## Wspólne przyczyny

- **Martwe nogi w ciosach z mocapu.** `sweep`, `chop`, `hack`, `overhead` i ryki z `battlecry` grają tylko górą ciała:
  biodra ruszają się o 0,01 długości nogi. Ciężar trzeba dodać w biodrach i kroku.
- **Kopie między bossami.** Grimrok, Azgor i Hrimvald mają ten sam klip ryku (`battlecry`), w którym odwracają się od
  gracza. `stagger` mają z jednego przepisu. Pięści Hrimvalda to jeden klip w lustrze, podobnie oba pociski Morvane.
- **Zastygnięte zapowiedzi.** Długie zapowiedzi dochodzą do pozy w połowie i czekają. Najgorzej `winter` (1,4 s bezruchu) i `absoluteZero` (0,75 s).
- **Chód ciężkich.** Azgor i Hrimvald pod koniec wymachu szorują palcami po ziemi (11 i 14 studów na krok), bo korekta
  zanurzenia dociska stopę za wcześnie. Sama stopa podporowa ślizga się mało, ok. 1 i 2,5 studa.
- **Bezruch.** Stopy w `idle` wchodzą pod ziemię: Grimrok 0,5, Azgor 0,7, Hrimvald 1,0 studa.

## Grimrok

| Ruch | Ocena | Co słabe |
|---|---|---|
| sweep | 3 | Czytelny zamach, dobry łuk. Nogi martwe, czubek najszybszy 0,08 s po ciosie. |
| leap | 3 | Dobry przysiad i lądowanie. Ramię szarpie o 68° na starcie lotu. |
| whirlwind | 3 | Zapowiedź to trzymanie tasaka w bok, bez skrętu przeciwnego. Stopy jadą po ziemi 8 studów. |
| boulder | 3 | Schylenie i dźwignięcie czytelne. Rzut kończy się nisko, bez kroku, trzyma tasak zamiast głazu. |
| axeFan | 2 | Dłoń 2,5 studa w tułowiu przez 0,9 s, potem przeskok 45° i zastygnięcie z rozłożonymi rękami. |
| axeThrow | 3 | Skręt jest, ale rzut krótki, a tasak zostaje przy piersi i udaje, że nic nie poleciało. |
| bombs | 2 | Skok ramienia 52°, krótka zapowiedź (0,65 s), tasak podskakuje bez powodu. |
| splitter | 2 | Świetne odchylenie, potem cios pod własne nogi (≈). |
| chop | 4 | Czyta się dobrze. Brak pracy bioder. |
| hack | 3 | Zamach chowa się za głową, widać go dopiero od 0,29 s. |
| overhead | 4 | Najlepszy cios podstawowy. Za podobny do `chop`. |
| roar | 2 | Odwraca się od gracza, tasak za plecami. Klip wspólny z dwoma innymi bossami. |
| rage | 2 | Przez 0,5 s prawie nic, potem rozłożone ręce. Podobny do `axeFan`. |
| stagger | 3 | Dobre załamanie, wspólny przepis. |
| spawn | 1 | Skinienie w 0,2 s, potem postawa. |
| death | 4 | Klęka i pada z ciężarem. Stopa 0,5 studa pod ziemią. |
| chód | 4 | Najlepszy z humanoidów. |
| straż, bezruch, szał, tarcza, drgnięcie | 3 | Poprawne, bardzo spokojne. |

## Morvane

| Ruch | Ocena | Co słabe |
|---|---|---|
| curse | 3 | Klątwę rzuca lewa dłoń zza głowy, berło bierne. Cios mały. |
| deathRing | 4 | Skupienie i rozłożenie rąk czytelne. Ręka przeskakuje 37°. |
| soulReap | 2 | Zamach dobry, ale w ciosie berło jest już za nią (≈), poza stożkiem. |
| brand | 2 | Mały gest nad głową, prawie ten sam co `rage` i `soulOrbs`. |
| requiem | 4 | Unosi się i rośnie, najlepsza zapowiedź. Rozładowanie to kopia `deathRing`. |
| soulOrbs | 2 | Za podobny do `rage`, wypchnięcie małe. |
| soulVolley | 3 | Krótki i czytelny, ale ręka skacze 40° i kończy w bok, nie w gracza. |
| spiral | 4 | Obrót z rozłożonymi rękami pasuje do wzoru. |
| bolt | 4 | Pełne wychylenie, dobry kierunek. |
| boltLeft | 3 | Ten sam klip w lustrze. |
| wail | 3 | Rozłożone ręce, sztywny tułów, brak wydechu. |
| rage | 3 | Uniesienie dobre, finał gasi energię. |
| stagger | 4 | Załamanie czytelne. |
| spawn | 2 | Rozłożenie rąk w 0,5 s, bez wynurzenia. |
| death | 4 | Unosi się, opada, zwija. Na końcu stoi pochylona; sprawdzić, czy zanika. |
| chód | 3 | Stałe pochylenie jak posąg na wózku, bez falowania. |
| straż, bezruch, szał, tarcza, drgnięcie | 3 | Prawie nieruchome. |

**Do sprawdzenia w Studiu:** w zrzucie szkieletu ciało Morvane stoi ok. 5 studów przed środkiem modelu (inni bossowie 0).
Jeśli tak jest w grze, `deathRing` i `requiem` mają środek za jej plecami, a przy obrocie zatacza łuk. `BipedRigs` ma na to pole `centre`.

## Azgor

| Ruch | Ocena | Co słabe |
|---|---|---|
| cleave | 2 | Efektowny obrót, ale cios pada po przejściu miecza (≈). |
| inferno | 3 | Skulenie i wybuch czytelne. Dłoń w tułowiu 1,5 s, zapowiedź stoi. |
| eruption | 4 | Wbicie miecza z góry, dobry ciężar. |
| volcano | 4 | Najlepszy: przysiad, wzniesienie, uklęknięcie. Podobny do `magma`. |
| brand | 2 | Miecz opada w bok, nie wskazuje gracza. |
| fireballs | 2 | Miecz trzymany nisko, machnięcie w bok. Nie widać, skąd kule. |
| flameWall | 4 | Długi podcinający zamach wzdłuż linii. |
| magma | 3 | Dobry kształt, ale ramię przeskakuje 51°. |
| meteor | 3 | Lewa ręka ściąga meteor, pomysł dobry. Tułów nie idzie za nią. |
| hew | 2 | Najszybszy czubek 0,15 s przed ciosem, w ciosie miecz pod nim (≈), nadgarstek 41°. |
| rend | 2 | Zamach zasłonięty ciałem, koniec z ostrzem w górze (≈). |
| smash | 3 | Czytelny, ale prawie `eruption` w wersji krótkiej. |
| roar | 2 | Wspólny klip, miecz ucieka za plecy. |
| rage | 3 | Miecz w górę i w dół. Brak wybuchu. |
| stagger | 3 | Wspólny przepis. |
| spawn | 2 | Rozłożenie rąk w 0,5 s. |
| death | 4 | Opiera się na mieczu i pada. |
| chód | 2 | Palce szorują po ziemi, wielki miecz w jednej ręce bez wagi. |
| tarcza | 4 | Miecz w poprzek, czytelna. |
| straż, bezruch, szał, drgnięcie | 3 | Poprawne. |

## Hrimvald

| Ruch | Ocena | Co słabe |
|---|---|---|
| fistSlam | 4 | Duża sylwetka, pięść spada przed gracza. |
| stomp | 4 | Uniesiona noga czytelna z daleka. Druga stopa ślizga się o 11 studów. |
| shatter | 3 | Uderzenie mocne, zapowiedź widać dopiero od 0,62 s, ręka skacze 44°. |
| brand | 1 | Krzyżuje ręce na piersi. Dłoń 4,6 studa w tułowiu. |
| winter | 3 | Mocny finał. Przedtem 4 s zastygnięty, dłoń 8,5 studa w tułowiu. |
| boulder | 2 | Za szybki o połowę jak na tę wielkość. |
| breath | 3 | Odchylenie i zamiatanie dobre, ale na starcie głowa patrzy poza stożek. |
| walls | 2 | Podniesienie z ziemi kończy się łokciami przy głowie, a nie w górze. |
| avalanche | 3 | Prawie `hammer`, ręce na głowie przez 1,5 s. |
| javelins | 3 | Skręt mocny, dłoń 4,5 studa w tułowiu. |
| shardRain | 3 | Wzywająca ręka czytelna, ciało stoi. |
| spikes | 3 | Dobry, ale bliźniak `fistSlam`. |
| fist | 3 | Szeroki i niski, przedramię szarpie 43°. |
| backfist | 2 | Ten sam klip w lustrze. |
| hammer | 3 | Dobry kształt, za szybki, dłoń w tułowiu. |
| roar | 2 | Wspólny klip, odwraca się od gracza. |
| rage | 2 | Podskok ledwo widoczny, finał to skrzyżowane ręce. |
| stagger | 3 | Wspólny przepis. |
| spawn | 2 | Olbrzym rozkłada ręce w 0,5 s. Stopa 1,2 studa pod ziemią. |
| death | 4 | Kolana, potem upadek. Stopy 1,1 studa pod ziemią. |
| chód | 2 | Palce szorują po ziemi, tułów nie przenosi ciężaru. |
| szał | 2 | Ręce skrzyżowane przy piersi, wygląda, jakby mu było zimno. |
| straż, bezruch, drgnięcie | 3 | Poprawne. |

## Vaelgrath (szkielet przybliżony)

| Ruch | Ocena | Co słabe |
|---|---|---|
| breath | 4 | Wdech, wyprost, wydech. Najlepszy ruch smoka. |
| buffet | 3 | Skrzydła szeroko, potem klaśnięcie. Zapowiedź widać dopiero od 0,48 s. |
| tail | 1 | Ogon nie dochodzi do pola ciosu. |
| stomp | 4 | Wspięcie i opadnięcie z ciężarem. |
| roar (iceComet, frostTomb, absoluteZero) | 2 | Ryk sam w sobie dobry, ale służy za trzy różne ataki. |
| heavy (vg_avalanche, vg_iceComets, vg_frostOrbs) | 1 | Ruch zapasowy, ten sam ryk. |
| heavy (vg_skyShards) | 1 | Jak wyżej, spóźniony o 0,6 s, w locie staje na wyprostowanych nogach. |
| bite | 3 | Czytelny, ale paszcza kończy ok. 10 studów nad ziemią, nad głową gracza. |
| claw, clawL | 3 | Skręt dobry. Prawa łapa kończy pod brzuchem, nie na graczu. |
| roar.ryk | 3 | Ten sam ryk, tu na miejscu. |
| spawnDragon | 2 | Wyprost w 0,5 s, brak lądowania. |
| deathDragon | 2 | Pada w 1,3 s, w połowie czasu pozostałych bossów. |
| chód | 3 | Stopy trzymają się ziemi, kolano strzela (24° na klatkę). |
| lot | 4 | Równe, czytelne machanie. Ogon sztywny, bo nie ma kości. |
| straż, bezruch, drgnięcie | 3 | Bezruch prawie martwy (0,1° na klatkę). |

**Brakuje ze Studia:** pozycji i osi spoczynkowych 55 kości Vaelgratha (`tools/anim/rigs/vaelgrath.json`). `wyvern.json` to
inny szkielet (71 kości), więc go nie zastąpi. Po dodaniu zrzutu filmy smoka trzeba nagrać ponownie.
