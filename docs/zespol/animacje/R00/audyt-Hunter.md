# Audyt ruchów R00: Łowca (Hunter)

Krytyk i reżyser ruchu, 2026-12-22. Podstawa: 24 paski klatek z `/mnt/project-files/zespol/animacje/R00/`, opisy umiejętności,
`SkillVfx`, `SkillMotions` oraz pomiar poz (`dump.luau` + `kin.py report`, bez renderu). Kąty i odległości w tekście to
pomiar, nie wrażenie. „0,43 s” = najbliższa klatka paska. Paski Namierzenia i Pola Sideł nie mają złotej ramki, a Strzał
w Serce nie ma jej z założenia (zdarzenie tuż po pętli); oceniłem najbliższą klatkę. Filmy pokazują jedną broń puli, więc
wariantu drugiej broni w umiejętnościach wspólnych i kierunkowych nie widziałem na obrazie.

**Średnia klasy: 2,82** (czytelność 2,67, charakter 2,75, wykonanie 2,67, funkcja 3,21).
Do przerobienia: 24, „zostaje”: 0. Najbliżej progu są Odskok i Krok Wiatru: tam pomysł zostaje, poprawiamy wykonanie.

## 0. Wady wspólne (naprawić raz, w obu uchwytach)

1. **Łuk zadarty.** Drzewce łuku idzie wzdłuż przedramienia, więc przy ręce wyciągniętej poziomo górne ramię łuku kładzie
   się na strzelca (nadgarstek ma tylko −60°). Celny Strzał mierzy 41° za wysoko, Podwójny 25°, Strzał w Serce 28°.
   Strzał poziomy: bark + łokieć + nadgarstek + talia + pochylenie ciała ≈ 0, łokieć łuku prosty, dłoń łuku **pod**
   barkiem (y ≈ 0,9–1,05), tułów pochylony 8–15° do celu. W `kin.py` (upright, `MAIN = "l"`): wzniesienie ≥ 80.
2. **Strzały w niebo idą za plecy.** Deszcz Strzał i Nagonka mają łuk przekręcony za pion. Strzał pod kątem 55° =
   górne ramię łuku na wzniesieniu 35, obrót 180 (bark ok. 115, nadgarstek −60, bez odchylania talii o 30°).
3. **Linia strzału ucieka 30–70° w lewo**, bo ręka cięciwy stoi przy prawym barku, a dłoń łuku przy lewym. Dłoń łuku ma
   wejść przed mostek (x od −0,4 do −0,1, z ≈ −1,6), cięciwa do żuchwy (x ≈ 0,25, y ≈ 1,2–1,4, z ≈ 0,3). Klatka obrócona
   30–40° w prawo i nie więcej: nie ma stawu głowy, twarz idzie z klatką.
4. **Kusza bez drugiej ręki.** Prawa dłoń jest ok. 1,5 studa od broni. Prawa leży na kolbie 0,38 studa za lewą
   (`TWO = True`), łokieć prawy uniesiony, kolba przy prawym barku albo biodrze, zależnie od pomysłu.
5. **Kopnięcie przed strzałem.** Kusza w kluczu `release` ma już 48–50° wzniesienia. W kluczu zdarzenia broń jest pozioma,
   odrzut dopiero 0,03–0,05 s później.
6. **Stopy w ziemi.** Przysiady toną 0,5–0,7 studa. Kostki stojących stóp trzymać na y −1,95 przez `rAnk` / `lAnk`.
7. **Zła noga.** Broń jest w lewej ręce, więc w wykroku i klęku strzeleckim z przodu jest **lewa** noga, klęczy **prawe**
   kolano. Wspólne `lunge` i `KNEEL` robią odwrotnie. Wyjątki są nazwane w mini-briefach.
8. **Dwie bronie, jeden zestaw kluczy.** Odskok, Znak Łowcy, Sidło Łowcy i Nurkuj grają łukiem i kuszą, a nie mają wariantu.
   Mocowania różnią się o 90°, więc każdy z tych ruchów dostaje wariant `weapon = "crossbow"` z tą samą sylwetką.

## 1. Oceny

Kolejność wg poziomu. Pasywne pominięte. Budżet (czasy, zakresy) pilnują testy, więc nie wchodzi do średniej.

| id | nazwa pl | poziom | pula | czytelność | charakter | wykonanie | funkcja | średnia | najgorsza wada |
|---|---|---|---|---|---|---|---|---|---|
| `aimedShot` | Celny Strzał | 1 | łuk | 3 | 3 | 3 | 4 | 3,25 | 0,57 s: łuk odchylony o 41° do tyłu, więc strzała szłaby 41° nad cel; linia dłoń–dłoń ucieka 30° w lewo. |
| `heavyBolt` | Ciężki Bełt | 1 | kusza | 2 | 3 | 3 | 2 | 2,50 | 0,43 s: w samej chwili strzału kusza celuje już 48° w niebo (kopnięcie zagrane za wcześnie), prawa dłoń nie trzyma broni. |
| `arrowRain` | Deszcz Strzał | 3 | łuk | 3 | 2 | 3 | 2 | 2,50 | 0,30 s: łuk przekręcony za pion, strzały poleciałyby za plecy Łowcy; głowa odgięta od celu. |
| `piercingArrow` | Bełt Przebijający | 3 | kusza | 2 | 2 | 2 | 2 | 2,00 | 0,40 s: strzał „po linii” 35 studów celuje 48° w górę, a klęk jest ten sam co w Bełcie Egzekutora. |
| `disengage` | Odskok | 4 | wspólna | 4 | 4 | 3 | 5 | 4,00 | 0,50 s: lądowanie zapada stopy 0,5 studa pod ziemię, prawa dłoń ma dotykać podłoża, a wisi 1,6 studa nad nim. |
| `pinningShot` | Przyszpilenie | 6 | łuk | 3 | 3 | 3 | 4 | 3,25 | 0,27 s: łuk stoi pionowo i nie celuje w stopy celu, wykrok idzie prawą nogą (dla łuku w lewej ręce to noga zła). |
| `frostTrap` | Pułapka Lodowa | 6 | kusza | 3 | 3 | 2 | 3 | 2,75 | 0,33 s: „uderzenie w ziemię” kończy się 1,6 studa nad ziemią, a stopy toną 0,57 studa. |
| `camouflage` | Kamuflaż | 10 | kusza | 3 | 2 | 2 | 4 | 2,75 | 0,20 s: kusza sterczy pionowo przy samej twarzy (69°), wystaje nad głowę i psuje chowanie się; stopy 0,6 studa pod ziemią. |
| `windstep` | Krok Wiatru | 10 | łuk | 4 | 4 | 3 | 4 | 3,75 | 0,13 s: skręcony hop czytelny, ale łuk w obrocie leci za plecy, a lądowanie 0,33 s zapada stopy 0,42 studa. |
| `falconDive` | Nurkuj | 10 | kierunek (Sokolnik) | 1 | 2 | 3 | 1 | 1,75 | 0,33 s: kopia Sokoła, ręka w niebo i ciało do tyłu, gdy ptak ma spaść w dół na cel: gest mówi odwrotność. |
| `huntersMark` | Znak Łowcy | 12 | wspólna | 2 | 2 | 3 | 2 | 2,25 | 0,23 s: wskazuje ręka z bronią, więc kusza staje pionowo (85°) i cel zasłania „toast kuszą”. |
| `venomArrow` | Zatruta Strzała | 15 | kusza | 2 | 3 | 2 | 3 | 2,50 | 0,07 s: maczania w truciźnie nie widać (ręka przy biodrze bez gestu), 0,37 s to bezimienny kucany strzał; stopy 0,5 studa pod ziemią. |
| `doubleShot` | Podwójny Strzał | 15 | łuk | 2 | 3 | 3 | 4 | 3,00 | 0,17 i 0,30 s: oba strzały są tą samą pozą i różnią się 4° skrętu; z kamery gracza widać jeden, do tego łuk zadarty 25°. |
| `huntersSnare` | Sidło Łowcy | 16 | kierunek (Traper) | 2 | 2 | 2 | 3 | 2,25 | 0,33 s: kopia Trujących Sideł, łuk leży poziomo w poprzek pleców, nic nie mówi „zatrzasnęło się”. |
| `venomSnare` | Trujące Sidła | 26 | kusza | 3 | 3 | 2 | 4 | 3,00 | 0,33 s: tylna stopa wisi 0,6 studa w powietrzu przez cały wykrok, kusza wbita ukosem za udo. |
| `volley` | Salwa | 26 | łuk | 3 | 3 | 3 | 4 | 3,25 | 0,23 s: pierwszy strzał celuje 37° w górę, a 0,43–0,63 s ręka cięciwy ledwo drga i siedem strzał wygląda jak jeden obrót. |
| `drive` | Nagonka | 28 | kierunek (Sokolnik) | 3 | 2 | 3 | 3 | 2,75 | 0,37 s: znów łuk za pion (strzały za plecy), sylwetka jak Deszcz Strzał, zaganiania nie widać. |
| `drawBead` | Namierzenie | 30 | wspólna | 2 | 3 | 4 | 3 | 3,00 | 0,23 s: zwykłe trzymanie kuszy nisko przy brzuchu, oko nie jest na linii broni; czyta się jak zacięty strzał. |
| `falcon` | Sokół | 33 | łuk | 2 | 3 | 3 | 3 | 2,75 | 0,33 s: w niebo leci łuk, nie ptak; ręka i broń w pionie wyglądają na okrzyk zwycięstwa. |
| `netShot` | Sieć | 33 | kusza | 3 | 2 | 3 | 3 | 2,75 | 0,30 s: kusza przekręcona za pion (11° do tyłu), sieć spadłaby na strzelca; brak podparcia kolby. |
| `heartseeker` | Strzał w Serce | 40 | łuk | 3 | 3 | 2 | 4 | 3,00 | 0,50–1,73 s: przez 1,5 s celowania łuk zadarty 28°, klęk na złym kolanie (prawa noga w przodzie), prawa stopa 0,5 studa w ziemi. |
| `deadlyBolt` | Bełt Egzekutora | 40 | kusza | 2 | 3 | 2 | 3 | 2,50 | 0,50 s: strzał kończący celuje 50° w niebo, klęk zapada stopę do 0,7 studa. |
| `stormArrow` | Strzała Burzy | 60 | łuk | 4 | 3 | 2 | 3 | 3,00 | 0,37 s: łuk uniesiony za pion, a w wykroku 0,57 s zadarty 40° z prawą nogą w przodzie: burza jest, strzał obok celu. |
| `snarefield` | Pole Sideł | 60 | kusza | 3 | 3 | 3 | 4 | 3,25 | 0,43 s: zamach w bok czytelny, ale jednostajny, bez pięciu wyrzutów; kusza szoruje po ziemi między stopami. |

## 2. Podobne sylwetki

- **Kopie 1:1:** Nurkuj = Sokół; Sidło Łowcy = Trujące Sidła.
- **Ten sam klęk z kuszą w niebo:** Bełt Przebijający = Bełt Egzekutora. Ta sama góra ciała na stojąco: Ciężki Bełt.
- **Ten sam strzał „T” z łuku:** Celny Strzał, Podwójny Strzał, środek Salwy; Strzała Burzy i Przyszpilenie różnią się tylko
  wykrokiem, Strzał w Serce tylko klękiem.
- **Broń w niebo, plecy odgięte:** Deszcz Strzał, Nagonka, Sieć, wyczekanie Strzały Burzy, z daleka też Sokół.
- **Kucany z kuszą przed brzuchem:** Zatruta Strzała, Namierzenie, wyczekanie Ciężkiego Bełtu.
- **Zwinięty przysiad:** Pułapka Lodowa i Kamuflaż (z kamery gracza ten sam garb).

## 3. Kolejność pracy

0. **Uchwyty wzorcowe** (Celny Strzał i Ciężki Bełt, razem): na nich ustalić łuk i kuszę z §0; reszta strzałów korzysta z wyniku.
1. **Poziomy 1–12, najsłabsze:** Bełt Przebijający, Deszcz Strzał, Nurkuj, Znak Łowcy.
2. **Poziomy 6–16:** Sidło Łowcy, Zatruta Strzała, Pułapka Lodowa, Kamuflaż, Podwójny Strzał, Przyszpilenie.
3. **Środek gry:** Bełt Egzekutora, Sieć, Sokół, Nagonka, Namierzenie, Trujące Sidła, Salwa.
4. **Finałowe:** Strzał w Serce, Strzała Burzy, Pole Sideł.
5. **Szlif:** Odskok, Krok Wiatru (pomysł zdrowy, poprawić wykonanie).

„Zostaje” (średnia ≥ 4,3): brak.

### Mapa sylwetek zdarzenia (cała klasa naraz)

| umiejętność | sylwetka a | sylwetka b |
|---|---|---|
| Celny Strzał | wysokie, spokojne „T” | „T” na jednej nodze, tylna w powietrzu |
| Podwójny Strzał | strzał w marszu, łuk skośnie | nisko i wąsko, dwa boki ciała |
| Deszcz Strzał | przekątna w niebo, ciężar z tyłu | lewa noga wykopana jako przeciwwaga |
| Przyszpilenie | z wyskoku w dół | długi ukłon nad lewym kolanem |
| Salwa | rozkrok, łuk poziomo na mostku | cyrkiel: obrót wokół lewej stopy |
| Strzała Burzy | długi wypad lewą, ciało w przód | cofnięty rozkrok po obrocie |
| Strzał w Serce | wyprostowany klęk na prawym kolanie | siad na pięcie, lewa noga wprost do celu |
| Sokół | przedramię-żerdź pchnięte skosem w górę | łuk opuszczony, prawa dłoń otwarta w niebo |
| Krok Wiatru | wir w powietrzu, zwarte ciało | ślizg łyżwiarza w lewo |
| Ciężki Bełt | mur: kolba w barku | strzał z biodra |
| Bełt Przebijający | „włócznia”: pięta, plecy, bełt w jednej linii | szermierz: jedna ręka, bokiem |
| Pułapka Lodowa | dłoń na ziemi między stopami | stopa wbija pułapkę |
| Kamuflaż | kula pod płaszczem | kot płasko przy ziemi |
| Zatruta Strzała | skręt z prawego biodra | bocian: ciężar z tyłu, lewa na palcach |
| Trujące Sidła | kręgle: niski wykrok lewą | dysk: płaski rzut przez ciało |
| Sieć | moździerz na stojąco | kolba oparta o ziemię |
| Bełt Egzekutora | klęk na prawym kolanie, broń poziomo | wyrok z góry, stojąc na palcach |
| Pole Sideł | siewca: ręka daleko w prawo | wir z klękiem, ręce szeroko |
| Odskok | rozciągnięte salto, lądowanie na trzech punktach | przerzut przez prawą dłoń |
| Znak Łowcy | dwa palce od oka do celu | pieczęć: otwarta dłoń pchnięta w cel |
| Namierzenie | policzek na broni, łokieć w górze | niski przysiad, broń podniesiona od ziemi |
| Nagonka | kosa po niebie, wypad w prawo | szeroka litera „Y” po obrocie |
| Sidło Łowcy | lasso: odchylony, pięść przy biodrze | szczęki: przedramiona zatrzaśnięte |
| Nurkuj | rozkaz: ręka z nieba w dół | człowiek-sokół: ręce jak złożone skrzydła |

Nie łączyć przy wyborze: Ciężki Bełt b z Siecią a (oba z biodra), Bełt Przebijający a ze Strzałą Burzy a bez różnicy
wysokości (Przebijający musi leżeć dużo niżej), Podwójny Strzał b z Zatrutą Strzałą a.

## 4. Mini-briefy

Układ `kin.py`: x w prawo, y w górę, przód = −z, podeszwy y −2,22, kostki stojących stóp y −1,95. L = lewa dłoń (broń), P = prawa.
„Broń 0°” = celuje poziomo w cel. W nawiasie: czas zdarzenia, dziś trwa (limit: + 0,15 s). Liczby są punktem wyjścia dla `kin.py`.

### aimedShot, Celny Strzał (release 0,58; dziś 1,12 s; łuk, wariant kuszy)
- **a „Kotwica”:** podręcznikowy strzał. Strzała z kołczanu, łuk wznosi się lekko nad cel i **opada** na linię razem z naciągiem; 0,44–0,55 absolutny bezruch, 0,58 strzał, ręka cięciwy sunie za ucho, łuk pada w przód dopiero po 0,65.
- **b „Waga”:** podczas naciągu ciężar przechodzi na lewą stopę, przy strzale prawa noga odrywa się i prostuje w tył; po strzale miękko wraca na ziemię.
- **Poza 0,58:** L (−0,3; 1,0; −1,65), broń 0–8°, P (0,25; 1,35; 0,35), łokieć P na wysokości ucha. Lewa stopa z przodu, sylwetka wysoka, kolana prawie proste.
- **Pułapki:** to wzorzec uchwytu dla całej puli, więc najpierw kąt łuku i linia dłoń–dłoń (≤ 10° od celu). W b biodra nie mogą opaść. Kusza: kolba w barku, kopnięcie po 0,61.

### heavyBolt, Ciężki Bełt (release 0,42; dziś 0,98 s; kusza, wariant łuku zostaje w kluczach głównych)
- **a „Mur”:** broń wbita w prawy bark, lewa stopa mocno do przodu (0,12), ciało się zapiera i naciska na broń; po strzale odrzut przesuwa bark i biodra w tył, prawa pięta dobija, broń wraca na linię z oporem.
- **b „Z biodra”:** kolba pod prawym łokciem przy biodrze, tułów skręcony, wypchnięcie bełtu biodrem jak taranem; po strzale broń szarpie w górę i P ją ściąga.
- **Poza 0,42:** a) L (−0,1; 1,0; −1,15), P na kolbie przy (0,2; 1,05; −0,75), broń 0°. b) L (0,1; 0,05; −1,1), P (0,45; 0; −0,75), broń +3°. Obie: lewa noga w przodzie, prawa prosta.
- **Pułapki:** cały odrzut po 0,45 (do 25° wzniesienia, nie 48°). Umiejętność z 1. poziomu grana co 5 s: ma być ciężka, ale krótka i nienużąca. Stopy stoją od 0,12.

### piercingArrow, Bełt Przebijający (hit/release 0,40; dziś 1,01 s; kusza + łuk)
- **a „Włócznia”:** 0,1–0,3 Łowca cofa się na prawą nogę i ściąga broń, potem całe ciało wystrzeliwuje w bardzo długi, niski wypad; w 0,40 pięta, plecy i bełt tworzą jedną linię. Ruch pokazuje pas 35 studów.
- **b „Szermierz”:** staje bokiem, broń w samej lewej ręce wyciągnięta do celu, prawa po napięciu odrzucona prosto do tyłu jak u szermierza; po strzale lewa ręka odskakuje w bok i wraca.
- **Poza 0,40:** a) biodra 0,8 studa niżej, tułów 40° w przód, L (−0,1; 0; −1,7), P na kolbie, broń 0°, lewa stopa daleko z przodu, prawa noga prosta. b) L (−0,45; 1,0; −1,85), broń 0°, P (0,6; 1,2; 1,2), rozkrok bokiem.
- **Pułapki:** żadnego klęku (ma go Bełt Egzekutora). W a tułów nie kładzie się na broń, tylna stopa na palcach, nie w powietrzu. W b łuk zostaje zwykłym strzałem w szerokim rozkroku, bo jedną ręką nie da się go napiąć.

### arrowRain, Deszcz Strzał (hit/release 0,30; dziś 0,90 s; łuk + kusza)
- **a „Przekątna”:** krok prawą nogą w tył, garść strzał z kołczanu, łuk idzie z dołu w górę jednym łukiem i w 0,30 ciało od lewej pięty po czubek łuku jest jedną skośną linią; po strzale ręka cięciwy opada otwarta, łuk zostaje w górze do 0,45.
- **b „Przeciwwaga”:** ten sam kierunek, ale lewa noga wykopuje prosto w przód, tułów kładzie się na prawej nodze; opad nogi (0,5) wygląda jak tupnięcie, z którym spadają strzały.
- **Poza 0,30:** broń 55° w górę **do przodu** (górne ramię łuku: wzniesienie 35, obrót 180), L (−0,5; 2,2; −1,1), P (0,2; 1,3; 0,35), prawa noga ugięta. b) lewa kostka (−0,3; −0,9; −1,4).
- **Pułapki:** talia najwyżej 12° w tył, reszta z barków, inaczej łuk znów mija pion. Cięciwa nie przechodzi przez twarz. W b lewa stopa nie dotyka ziemi w kluczu strzału.

### disengage, Odskok (hit 0,05, land 0,50; dziś 0,85 s; łuk + nowy wariant kuszy) – SZLIF
- **a „Rozciągnięte salto”:** obecne salto, ale zamiast kulki smukły, wygięty lot: kop z lewej nogi, ręce prowadzą, broń przy ciele; lądowanie na trzech punktach z bronią od razu w celu.
- **b „Przerzut przez dłoń”:** niżej i szybciej: w 0,22–0,28 prawa dłoń podpiera się o ziemię, nogi przechodzą górą w rozkroku, ląduje w ślizgu.
- **Poza 0,05:** głęboki zamach, ręce za biodrami, ciało już ciągnie w tył. **Poza 0,50:** lewa stopa z przodu, prawa noga wyciągnięta w tył, P przy ziemi (0,9; −2,0; 0,2), L (−0,6; 0,3; −1,5), broń 0–5°.
- **Pułapki:** obrót ciała kończy na dokładnie 360° (test), serwer przesuwa ciało o 15 studów, więc nie dodawać własnego przesuwu. W b policzyć `lift`, żeby dłoń trafiła w ziemię, a głowa nie. Broń w locie z dala od głowy (0,23 s).

### pinningShot, Przyszpilenie (release 0,28; dziś 0,75 s; łuk + kusza)
- **a „Z góry”:** krótki wyskok z obu nóg, w szczycie strzał w dół pod stopy celu, ciężkie lądowanie na lewej nodze, które „dobija” gwóźdź.
- **b „Gwóźdź”:** długi krok lewą, tułów składa się nad kolanem, łuk skierowany skosem w ziemię przed celem; po strzale dłoń łuku dociska w dół.
- **Poza 0,28:** broń 25–30° **w dół** (górne ramię łuku: wzniesienie 62, obrót 0). a) ciało uniesione 1 stud, nogi podkurczone nierówno, L (−0,35; 0,5; −1,5). b) L (−0,3; 0; −1,6), P (0,3; 0,8; 0,1), lewe kolano mocno zgięte.
- **Pułapki:** bez zdarzenia `land` (nie wolno go dodać), lądowanie ok. 0,42. Umiejętność nie blokuje ruchu: skok musi wyglądać dobrze także w biegu. Dolne ramię łuku nie wchodzi w udo.

### frostTrap, Pułapka Lodowa (hit 0,35; dziś 0,92 s; kusza)
- **a „Zatrzask”:** prawa dłoń zdejmuje talerz pułapki z pasa, pokazuje go w bok (0,15) i pełnym opadem ciała wbija między stopy; 0,40–0,55 dłoń cofa się gwałtownie, jakby szczęki już były uzbrojone.
- **b „Obcas”:** pułapka rzucona z dłoni pod nogi (0,18), prawe kolano idzie wysoko i stopa wbija ją w ziemię w 0,35; ramiona w bok dla równowagi, ciało nad stopą.
- **Poza 0,35:** a) prawe kolano nisko, lewa stopa płasko z przodu, P (0,15; −2,0; −0,7) naprawdę przy ziemi, L z bronią w tył w lewo (−1,5; 0,3; 0,6). b) prawa stopa (0,1; −1,95; −0,7), P (1,3; 0,6; −0,3).
- **Pułapki:** dziś brakuje 1,6 studa do ziemi: zniżyć biodra i pochylić tułów, a nie wyciągać rękę. Kusza nie dotyka ziemi i nie przecina łydki. Powrót pionowo, bez przeskoku stóp.

### camouflage, Kamuflaż (hit 0,20; dziś 0,90 s; kusza)
- **a „Zasłona”:** prawa ręka łapie rąbek płaszcza (0,08) i jednym kolistym ruchem zaciąga go przed twarz, ciało zapada się pod niego w kulę; potem tylko wolny oddech i ledwo widoczny skręt głowy z klatką.
- **b „Kot”:** nagłe przypadnięcie do ziemi: prawa dłoń na podłożu, prawa noga w tył, broń płasko pod sobą; po 0,3 powolne przeniesienie ciężaru jak u skradającego się drapieżnika.
- **Poza 0,20:** a) P (0,1; 1,2; −0,75) z łokciem w przód, broń w dół wzdłuż lewego uda: L (−0,9; −0,6; −0,2), celuje 60° w dół. b) tułów 65° w przód, P (0,7; −2,0; −0,9), L (−0,7; −1,2; −1,1), broń 0°.
- **Pułapki:** broń nigdy przy twarzy ani ponad głową. Kula ma być naprawdę najniższą sylwetką puli, ale z kostkami na ziemi. W b głowa nad ziemią min. 0,5 studa.

### windstep, Krok Wiatru (hit 0,15, land 0,32; dziś 0,71 s; łuk) – SZLIF
- **a „Wir”:** obecny piruet w lewo, ale ciasny: łuk przyciągnięty do piersi w środku obrotu, ręce wybuchają na boki dopiero tuż przed lądowaniem; wyraźne przyspieszenie i hamowanie.
- **b „Ślizg”:** bez obrotu: odbicie z prawej nogi i ślizg łyżwiarza w lewo tuż nad ziemią, prawa noga ciągnie prosto z boku, prawa ręka w tył, stop na lewej krawędzi stopy.
- **Poza 0,15:** a) `lift` 0,8, łokcie przy ciele, L (−0,3; 0,8; −0,5). b) ciało przechylone 25° w lewo, `lift` 0,2, prawa noga na bok, P (1,5; 0,9; 0,8). **Lądowanie 0,32:** nisko, przodem do wroga, broń przed sobą.
- **Pułapki:** obrót kończy na 360° i wraca krótszą drogą. Prawdziwe ciało się nie przesuwa: ślizg to poza, nie podróż po siatce. Bez zapadania stóp przy lądowaniu.

### falconDive, Nurkuj (hit 0,35; dziś 1,00 s; łuk + nowy wariant kuszy) – WŁASNY RUCH ZAMIAST KOPII
- **a „Rozkaz z nieba”:** prawa ręka strzela w górę i **znajduje ptaka** (0,16, sylwetka wysoka, na palcach), 0,08 s bezruchu, potem całe ciało i ręka spadają razem w cel: gest rysuje tor nurkowania. Po 0,35 dłoń zaciska się w pięść jak szpony.
- **b „Człowiek-sokół”:** obie ręce rozpostarte szeroko i wysoko jak skrzydła (0,18), w 0,35 ciało rzuca się w przód na lewą nogę, ręce składają się w tył przy bokach: Łowca sam jest nurkującym ptakiem. Potem ręce rozkładają się z hamowaniem.
- **Poza 0,35:** a) wypad lewą, P (0,25; 0,75; −1,8), wskazuje 20° w dół, L z bronią w tył w lewo (−1,3; 0,5; 0,8). b) tułów 45° w przód, P (1,0; 0,6; 1,2), L (−1,0; 0,6; 1,2), prawa noga prosta w tył, broń w linii ręki.
- **Pułapki:** kierunek musi być **z góry na dół**; Sokół jest z dołu w górę. Efekt gra sam ptak, więc ręka nie potrzebuje kotwicy cząstek. Różnica od Znaku Łowcy: tu cała ręka i opad ciała. Łuk w b nie orze ziemi (wzniesienie broni ≥ 0).

### huntersMark, Znak Łowcy (hit 0,22; dziś 0,77 s; kusza i łuk: nowy wariant)
- **a „Widzę cię”:** prawa dłoń przykłada dwa palce pod oko (0,10), potem wysyła je prosto w cel; reszta ciała prawie nieruchoma, zimna, z jednym krótkim skinieniem w 0,32. Broń spokojnie w dole.
- **b „Pieczęć”:** prawa dłoń robi w powietrzu ciasne kółko przy barku (celownik) i otwartą dłonią przybija je do celu, z krokiem prawej nogi; palce wolno się zamykają, aż do spoczynku.
- **Poza 0,22:** a) P (0,3; 1,45; −1,45), łokieć prosty, L (−1,1; −0,3; 0,1), ciężar na prawej z przodu tylko o pół stopy. b) P (0,45; 1,15; −1,6), nadgarstek zgięty w górę, bark mocno w przód, głębszy krok prawą.
- **Pułapki:** wskazuje **wolna prawa ręka**, nigdy ta z bronią. Tu prawa noga z przodu jest celowa. Kusza w dole celuje 40–60° w ziemię, łuk wisi pionowo obok uda. Gest krótki, gra się go w biegu.

### venomArrow, Zatruta Strzała (release 0,36; dziś 0,88 s; kusza + łuk)
- **a „Z kieszeni”:** bełt zanurzony w sakwie na prawym biodrze: biodra i klatka skręcają się w prawo, broń schodzi tam razem z rękami (0,14), potem całe ciało odkręca się jak sprężyna i strzela nisko w skręcie.
- **b „Nalewka”:** broń postawiona pionowo przed twarzą, prawa ręka przeciąga dłonią po bełcie od dołu do grotu (0,08–0,20), po czym broń opada na linię; strzał z ciężarem na tylnej nodze, lewa stopa tylko dotyka palcami.
- **Poza 0,36:** a) przysiad 0,4 studa, ciało przechylone 12° w prawo, L (−0,1; 0,45; −1,3), P na kolbie, broń 0° i lekko skantowana. b) biodra w tył, prawa noga ugięta, L (−0,1; 0,95; −1,2), broń 0°.
- **Pułapki:** gest nakładania musi mieć jedną wyraźną zatrzymaną pozę, bo to jedyna różnica od innych strzałów. Dziś oba stany toną 0,5 studa. Broń w b stoi min. 0,5 studa przed głową. Łuk: maczać samą strzałę prawą ręką.

### doubleShot, Podwójny Strzał (release 0,16, potem 0,31, z 5A 0,46; dziś 0,76 s; warianty kuszy i 3 strzał)
- **a „W marszu”:** każdy strzał ma swój krok: 0,16 na lewej nodze, 0,31 na prawej; klatka bije raz w prawo, raz w lewo, łuk skantowany 35°, krótki naciąg do piersi, bez pełnej kotwicy.
- **b „Dwa boki”:** stopy stoją wąsko i nisko; pierwszy strzał w schyleniu na lewy bok, drugi po przerzucie ciężaru na prawy, jak dwa uniki; druga strzała trzymana w palcach ręki cięciwy, bez sięgania do kołczanu.
- **Poza 0,16:** L (−0,4; 0,85; −1,6), broń 0–5°, P (0,2; 0,95; 0,1), tułów 12° w przód. **Poza 0,31:** ta sama broń w celu, ale przeciwna noga i przechył bioder o min. 15° inny.
- **Pułapki:** między strzałami jest 0,15 s: maks. dwa klucze, bez ruchu ręki do pleców. Oba strzały na `snap`. Trzeci (5A) wraca do pozy pierwszego, głębiej. Bez `lock`, więc nogi muszą znieść bieg.

### huntersSnare, Sidło Łowcy (hit 0,34, sidło opuszcza **prawą** dłoń w 0,14; dziś 0,80 s; łuk + nowy wariant kuszy) – WŁASNY RUCH ZAMIAST KOPII
- **a „Lasso”:** ciasna pętla nad głową (0–0,09), rzut znad barku w 0,14, dłoń leci za sidłem (0,22), a w 0,34 Łowca **szarpie linkę**: pięść wraca pod prawe biodro, ciało siada w tył. Rzut i zaciśnięcie to dwa różne akcenty.
- **b „Szczęki”:** krótki podrzut z nadgarstka od biodra (0,14), ramiona otwierają się szeroko (0,24) i w 0,34 oba przedramiona zatrzaskują się przed piersią, górne i dolne, jak szczęki sidła; skurcz barków, ugięcie kolan.
- **Poza 0,34:** a) odchylenie 15°, lewa noga prosta z przodu, prawa ugięta, P (0,55; −0,1; 0,2), L (−0,8; 0,5; −1,2). b) P (0; 1,25; −1,1) nad L (−0,2; 0,55; −1,1), stopy równo i szeroko.
- **Pułapki:** w 0,14 prawa dłoń ma być przed ciałem i otwarta (stamtąd startuje sidło, efekt `toss`). Pętla nad głową omija broń i głowę. W b broń celuje w bok i w dół, nie przez pierś. Zostaje `lock`.

### venomSnare, Trujące Sidła (hit 0,34, toss 0,14; dziś 0,80 s; kusza)
- **a „Kręgle”:** obecny pomysł doprowadzony do końca: zamach za prawe biodro, długi krok lewą, puszczenie nisko, ręka idzie za sidłem i w 0,34 zatrzymuje się palcami nad miejscem lądowania; po tym dłoń strzepuje truciznę.
- **b „Dysk”:** płaski rzut z prawego boku na wysokości kolan z pełnym skrętem bioder; ręka przechodzi przez ciało i kończy po lewej, klatka obrócona w lewo, sidło ślizga się nad ziemią.
- **Poza 0,34:** a) L (−1,2; 0,2; 0,7) z bronią w tył i w dół, P (0,3; 0,5; −1,8), lewe kolano nad stopą, prawa stopa na palcach na ziemi. b) P (−0,9; 0,4; −1,2), biodra nisko, prawa noga prosta w bok.
- **Pułapki:** tylna kostka y ok. −1,7 (sama pięta w górze), nie −1,37. Kusza z dala od uda. W 0,14 dłoń przed ciałem. Nie powtarzać rzutu znad głowy (Sidło Łowcy a).

### volley, Salwa (hit/release 0,22, strzały co 0,06 do 0,64 / 0,70 z 5A; dziś 1,18 s; warianty 8 strzał i kuszy)
- **a „Kosa”:** szeroki rozkrok, łuk **poziomo** na wysokości mostka, wachlarz strzał między palcami; ciało tnie od lewej do prawej, a prawa dłoń bije w pierś w rytmie strzał: 3–4 wyraźne uderzenia.
- **b „Cyrkiel”:** lewa stopa jest osią, prawa zatacza łuk po ziemi w tył; ciało przechodzi cały wachlarz jednym obrotem i zatrzymuje się nagle z łukiem wyrzuconym w prawo.
- **Poza 0,22:** cel 30° w lewo od osi, L (−0,9; 0,9; −1,4), broń 0°, P (0; 0,95; −0,2), biodra 0,35 studa niżej. **Koniec 0,64:** lustrzanie 30° w prawo, L (0,5; 0,9; −1,6).
- **Pułapki:** stożek ma 60°, więc zamiatać ±30°, dziś jest ok. −47…+40. Poziomy łuk: policzyć też obrót wokół osi łuku, cięciwa ma być od strony ciała. W a stopy stoją; w b sunie tylko prawa.

### drive, Nagonka (hit/release 0,38; dziś 0,92 s; łuk + kusza)
- **a „Kosa po niebie”:** łuk uniesiony skośnie z lewej, ciężar wędruje na prawą nogę i cały tułów przechyla się w prawo za bronią, jakby zagarniał obszar; po strzale wolna ręka zagarnia zwierzynę **do środka**.
- **b „Wieniec”:** pełny obrót w lewo na lewej stopie (0,12–0,34) z bronią ku niebu, nagły stop i strzał; potem obie ręce otwarte szeroko i powoli schodzące się ku sobie, jak zamykana obława.
- **Poza 0,38:** a) głęboki wypad w prawo, lewa noga prosta, tułów przechylony 20°, broń 50° w górę do przodu, L (0; 2,1; −1,0). b) stopy szeroko, broń 45°, L (−0,9; 1,9; −1,0), P (1,2; 1,8; 0,3) odrzucona po cięciwie.
- **Pułapki:** broń nigdy za pion. Druga faza (zagarnięcie, 0,45–0,62) opowiada, co robi umiejętność: nie skracać. W b obrót zamknąć na 360°. Różnica od Deszczu Strzał: tam ciało w tył, tu w bok albo po obrocie.

### drawBead, Namierzenie (hit 0,25; dziś 1,12 s; kusza i łuk)
- **a „Policzek na kolbie”:** broń wchodzi na linię oka jednym twardym ruchem, prawy łokieć wysoko w bok, głowa z klatką kładzie się na broni; potem bardzo wolne śledzenie celu o 4–5° i zatrzymany oddech.
- **b „Zasadzka”:** zejście w niski przysiad, broń podnosi się od ziemi po nogach celu aż na jego środek i tam zamiera; lewy łokieć prawie oparty na lewym kolanie.
- **Poza 0,25:** a) L (0; 1,25; −1,2), P na kolbie, broń 0°, lewa stopa z przodu, tułów 10° w przód. b) biodra 0,9 studa niżej, obie stopy na ziemi, L (−0,2; 0,1; −1,3), broń +5°.
- **Pułapki:** nie ma strzału: zero odrzutu i zero puszczenia cięciwy, łuk napięty do połowy i opuszczony łagodnie. Iskra celownika idzie za bronią, więc broń nie drży. Broń nie wchodzi w twarz.

### falcon, Sokół (hit 0,35; dziś 1,00 s; łuk)
- **a „Żerdź”:** lewe przedramię poziomo przed piersią jak żerdź, prawa dłoń gładzi / osłania ptaka (0,12), ugięcie kolan, i przedramię **pcha** skosem w górę; ręka zostaje, ciało i klatka śledzą lot w prawo.
- **b „Wolna dłoń”:** ptak startuje z prawej ręki: broń opuszczona, prawa zamach od biodra i otwarta dłoń w niebo na palcach, potem powolne osłonięcie oczu dłonią i spojrzenie za ptakiem.
- **Poza 0,35:** a) L (−0,7; 1,9; −1,2), łuk wychylony na zewnątrz, na palcach, P przy boku w tył. b) P (0,7; 2,7; −0,6), L (−1,1; −0,2; 0,3), klatka w górę, lewa noga lekko w tył.
- **Pułapki:** łuk nie może być najwyższym punktem sylwetki. Efekt startu ptaka jest przypięty do **lewej** dłoni (`sghFalconLift`, punkt „l”), pióra z castu do czubka broni: b wymaga zmiany punktu na „r” w efekcie, a nie wymaga nic.

### netShot, Sieć (hit/release 0,30; dziś 0,86 s; kusza + łuk)
- **a „Moździerz”:** kolba wciśnięta w prawe biodro, lufa wysoko do przodu, głębokie ugięcie; strzał sadza Łowcę piętro niżej, a po nim lewa ręka podąża za opadającą siecią w dół.
- **b „Kotwica w ziemi”:** opad na prawe kolano, kolba oparta o ziemię przy kolanie, lewa ręka trzyma lufę jak rurę moździerza, prawa zwalnia spust i odskakuje; chmura siły idzie w ziemię, nie w bark.
- **Poza 0,30:** broń 40–45° w górę **do przodu**. a) L (0,1; 0,6; −1,1), P (0,4; 0,1; −0,7), lewa noga z przodu. b) L (0; −0,7; −1,0), P przy kolbie (0,3; −1,3; −0,5), lewa stopa płasko, prawe kolano na ziemi.
- **Pułapki:** dziś broń mija pion o 11°. Przy opadzie w 0,30 s kolano nie może wbić się w grunt. Sieć leci nisko i krótko, więc nie przekraczać 50°. Łuk: w obu wersjach zwykły strzał 40° z tą samą pozą nóg.

### heartseeker, Strzał w Serce (pętla 0,50–0,80, strzał 0,82; bez hit/release/lock; dziś 1,50 s bez pętli; łuk + kusza)
- **a „Cisza”:** klęk na prawym kolanie, plecy proste jak struna, naciąg głębszy niż w każdym innym strzale; w pętli tylko oddech klatki i milimetr łokcia. Strzał: cała energia puszcza naraz, ręka cięciwy leci prosto w tył i zostaje.
- **b „Snajper”:** siad na prawej pięcie, lewa noga wyprostowana po ziemi w stronę celu, łuk skantowany prawie poziomo tuż nad lewym kolanem; najniższa i najszersza sylwetka puli.
- **Poza 0,50–0,82:** a) L (−0,3; 0,1; −1,7), broń 0–5°, P (0,25; 0,45; 0,45). b) L (−0,3; −0,7; −1,55), P (0,2; −0,3; 0,2), lewa kostka (−0,35; −1,95; −1,6).
- **Pułapki:** początek i koniec pętli to ta sama poza. Celowanie trwa 1,5 s, więc każdy błąd kąta widać długo: łuk i linia strzału muszą być idealne. Prawe kolano na ziemi, nie pod nią. W pętli `trail` i duże drżenie zakazane.

### deadlyBolt, Bełt Egzekutora (release 0,50; dziś 1,13 s; kusza + łuk)
- **a „Wyrok na kolanie”:** ciężki opad na prawe kolano, bełt dociśnięty kciukiem (0,16), broń wolno idzie do policzka i zamiera na 0,1 s; po strzale Łowca nie opuszcza broni, tylko wolno unosi głowę z klatką znad kolby.
- **b „Wyrok z góry”:** powoli rośnie: broń nad prawym barkiem, łokcie wysoko, pięty odrywają się od ziemi, bełt pochylony w dół jak miecz kata; po strzale całe ciało opada o pół głowy.
- **Poza 0,50:** a) L (−0,1; 0,1; −1,2), P na kolbie, broń 0°, lewa stopa płasko z przodu. b) L (0; 1,75; −1,1), P (0,2; 1,95; −0,75), broń 12° w dół, nogi proste, lewa pół kroku z przodu.
- **Pułapki:** to finisz: wyczekanie musi być widoczne (0,30–0,48 prawie bez ruchu), odrzut krótszy niż w Ciężkim Bełcie. W b broń obok głowy, nie przez nią. Dziś w 0,13 s stopa tonie 0,7 studa.

### stormArrow, Strzała Burzy (release 0,58; dziś 1,19 s; łuk + kusza)
- **a „Piorunochron”:** prawa ręka wznosi **samą strzałę** prosto w niebo (0,22–0,40), łuk opuszczony; pioruny biją w grot, ciało szarpie, potem strzała spada na cięciwę i Łowca rzuca się w długi wypad ze strzałem.
- **b „Oko burzy”:** łuk nad głową, pełny obrót na lewej stopie zbiera chmury (0,10–0,42), nagły stop w bardzo szerokim rozkroku, tułów odchylony od celu jak napięta sprężyna, strzał i ciało zostaje pchnięte w tył.
- **Poza 0,58:** broń 0°. a) wypad lewą, tułów 20° w przód, L (−0,3; 0,7; −1,8), P (0,3; 1,1; 0,2). b) rozkrok bokiem, prawe kolano mocno ugięte, tułów 12° w tył, L (−0,4; 0,9; −1,6).
- **Pułapki:** efekt przywołania burzy płynie za lewą dłonią, więc w a pioruny trzeba przepiąć na prawą albo trzymać łuk blisko strzały. Naciąg 0,48–0,55 nie może zniknąć. Obrót domknąć na 360°. Wariant kuszy: w a wznosi bełt.

### snarefield, Pole Sideł (hit 0,45, toss 0,20–0,40; dziś 0,97 s; kusza)
- **a „Siewca”:** pięć wyraźnych rzutów z nadgarstka na jednym zamachu z lewej na prawą: ręka idzie skokami co 0,05 s, biodra ją ciągną; w 0,45 dłoń opada i pierścień „klika” razem z przysiadem.
- **b „Wieniec sideł”:** pełny obrót w prawo na lewej stopie, sidła wylatują z otwartej dłoni na całym obwodzie, zatrzymanie na prawym kolanie z rękami szeroko: Łowca w środku własnej pułapki.
- **Poza 0,45:** a) klatka 40° w prawo, P (1,7; 0,6; −0,6), ciężar na prawej nodze, broń w lewej ręce celuje w cel (−0,6; 0,2; −1,3). b) prawe kolano na ziemi, P (1,7; 0,7; −0,3), L (−1,7; 0,7; −0,3), broń 0° w bok.
- **Pułapki:** sidła wylatują z **prawej** dłoni 0,20–0,40: w b nie może być wtedy schowana za ciałem dłużej niż 0,08 s. Kusza nie szoruje po ziemi (dziś 0,43 s). W b obrót kończy na 360°, a kolano nad gruntem.

## 5. Uwagi dla Producenta

- Ruchy strzałów powstają dziś z dwóch wspólnych uchwytów `BOW` i `CROSSBOW`. Poprawa §0 pkt 1–5 w uchwytach podniesie całą
  klasę, zanim powstaną wersje a/b, ale nie zastąpi nowych sylwetek.
- `WeaponLooks.Mount` ma pole `tilt`. Pochylenie łuku o 20–30° w dłoni zdjęłoby problem 1 u źródła, lecz zmieni też atak
  podstawowy i zwis łuku przy chodzeniu. Nie sprawdzałem tego; najpierw próbować pozą.
- Zmian w efektach wymagają tylko: Sokół b (punkt „l” → „r”) i ewentualnie Strzała Burzy a (błyskawice przy prawej dłoni).
