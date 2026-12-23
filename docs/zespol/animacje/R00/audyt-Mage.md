# Audyt ruchów: Mag (R00, 2026-12-22)

Oceniono 39 aktywnych umiejętności z klatek R00 (kij, ciało B). Umiejętności biernych nie ma w ocenie.
**Średnia klasy: 2,55 / 5. „Zostaje” (≥ 4,3): 0.** Czwarty składnik rubryki KARTY (budżet) nie jest oceniany osobno, jak w briefie.

## Najważniejsze: skąd biorą się wady
1. **Klucze są ułożone pod różdżkę, a film i część graczy używa kija.** Różdżka (FORWARD) celuje przodem pięści, kij (UPRIGHT)
   wzdłuż pięści w górę. Tylko `firebolt`, `fireball`, `lightningBolt`, `arcaneDischarge` (i kopia `counterspell`) mają wariant
   `weapon = "staff"`. Pozostałe grają kijem pozy różdżki: głowica ląduje za plecami, przy kostkach albo w brzuchu.
2. **Każda nowa wersja potrzebuje dwóch kompletów kluczy:** główne dla różdżki (`MODE = "forward"`) i wariant
   `weapon = "staff"` (`mode = "upright"`) z tą samą sylwetką ciała i lewej ręki. Różdżkę filmuj jako `<id>#wand`.
   Film R00 pokazuje tylko kij, więc oceny poniżej dotyczą kija; różdżki nie widziałem.
3. **Granica kija:** głowica jest po przeciwnej stronie niż przedramię, a nadgarstek daje ±60°. Kij z głowicą w niebo
   wymaga dłoni najwyżej na wysokości piersi. Dłoń nad głową = głowica w dół. Kij poziomo w cel wymaga dłoni przy biodrze,
   za biodrem albo przy barku, nie wyprostowanej ręki. Wysokość sylwetki buduje więc lewa ręka i sama długość kija.
4. **Skupienie (`pyroblast`, `glacialSpike`)** ma pętlę 0,08 s; każdy większy ruch w niej będzie drżeniem 12 razy na sekundę.
   Jeśli skupienie ma żyć (oddech, rosnąca kula), Producent musi zgodzić się na dłuższą pętlę; dziś twarda reguła 1 tego zabrania.

## 1. Tabela
| id | nazwa | poz. | pula / ścieżka | czyt. | char. | wyk. | funk. | średnia | najgorsza wada |
|---|---|---|---|---|---|---|---|---|---|
| `firebolt` | Ognisty Pocisk | 1 | ogień | 3 | 3 | 3 | 4 | **3,25** | W 0,17 s głowica dobrze celuje w przód, ale ciało stoi słupem i kij drgnął tylko o pół obrotu; w 0,10 s głowica jest jeszcze za plecami. |
| `fireball` | Kula Ognia | 3 | ogień | 3 | 3 | 3 | 4 | **3,25** | Dobry wykrok, lecz w 0,37 s kij stoi pionowo jak laska, a dłonie są osobno, więc nie widać, skąd wychodzi kula. |
| `iceShard` | Lodowy Odłamek | 1 | lód | 2 | 2 | 3 | 3 | **2,50** | W 0,27 s kij leży pod pachą z głowicą ZA plecami, w cel celuje dolny koniec. |
| `chainLightning` | Łańcuch Błyskawic | 3 | burza | 3 | 2 | 2 | 3 | **2,50** | W 0,27 s drzewce przechodzi przez lewy bark i głowica wystaje za plecami; w 0,20 s głowica przecina udo. |
| `blink` | Błysk | 4 | wspólna | 3 | 3 | 2 | 3 | **2,75** | W 0,10 s kij jest odwrócony (głowica przy kostce), a drzewce zasłania głowę; wyjście w 0,23 s to zwykłe opuszczenie rąk. |
| `frostNova` | Lodowa Nova | 6 | lód | 3 | 3 | 2 | 3 | **2,75** | Przysiad jest, ale w 0,33 s głowica sterczy za plecami i nic nie uderza w ziemię: dłonie wiszą w powietrzu. |
| `meteor` | Meteor | 26 | ogień | 3 | 2 | 3 | 3 | **2,75** | W 0,60 s dół kija celuje w niebo za głową, a głowica dotyka brzucha; ciągnięcie w dół przychodzi dopiero w 0,90 s, po zdarzeniu. |
| `firewall` | Burza Piorunów | 26 | burza | 2 | 2 | 3 | 2 | **2,25** | Kij stoi ukośnie do góry nogami (głowica przy biodrze, 0,30–0,50 s), a ruch nie mówi „burza nad kręgiem”. |
| `flameWave` | Fala Płomieni | 6 | ogień | 3 | 2 | 3 | 3 | **2,75** | Wykrok i lewa dłoń dają kierunek, ale w 0,27 s głowica jest za plecami, a stożek 70° nie ma zamiatania. |
| `emberShield` | Żarząca Osłona | 10 | ogień | 3 | 2 | 2 | 3 | **2,50** | W 0,27 s z boku kija prawie nie widać, a pusty rozkrok rąk wygląda jak wzruszenie, nie osłona. |
| `pyroblast` | Pożoga | 15 | ogień | 3 | 2 | 2 | 3 | **2,50** | Przez cały czas skupienia (0,37–1,37 s) stoi zamrożony z głowicą wciśniętą w brzuch, a po wypuszczeniu (1,70 s) kij celuje w ziemię. |
| `combustion` | Zapłon | 33 | ogień | 2 | 2 | 3 | 2 | **2,25** | W 0,27 s kij przecina uda, głowica za kolanem; nic nie mówi „zapal to, co już płonie”. |
| `immolate` | Spopielenie | 40 | ogień | 3 | 2 | 2 | 3 | **2,50** | W 0,17 s drzewce przechodzi za głową, głowica za plecami; lewa ręka w bok nie pokazuje celu. |
| `meteorStorm` | Deszcz Meteorów | 60 | ogień | 3 | 3 | 3 | 2 | **2,75** | W 0,57 s zostaje wykrok z rękami na boki, a z boku sylwetka jest pusta; ruch nie mówi „deszcz z góry”. |
| `elementalVortex` | Wir Żywiołów | 10 | Niszczyciel | 2 | 2 | 2 | 2 | **2,00** | Między 0,23 a 0,30 s nic się nie zmienia, zdarzenie nie ma uderzenia; żadnego obrotu, choć to wir wokół postaci. |
| `cataclysm` | Kataklizm | 40 | Niszczyciel | 3 | 2 | 2 | 2 | **2,25** | W 0,60 s mag kuli się jak trafiony, głowica zachodzi na głowę; brak czytelnego ściągania do środka. |
| `manaShield` | Tarcza Many | 12 | wspólna | 3 | 2 | 3 | 2 | **2,50** | W 0,27 s ręce w górze jak przy przywołaniu z nieba, głowica przy udzie; nie widać tarczy. |
| `evocation` | Inwokacja | 30 | wspólna | 4 | 3 | 2 | 4 | **3,25** | Unoszenie się dobrze czyta kanał, lecz kij wisi do góry nogami przez całe 3 s, a ciało tylko lekko faluje. |
| `arcaneDischarge` | Wyładowanie Arkanów | 10 | Arkanista | 3 | 3 | 3 | 3 | **3,00** | W 0,40 s kij pionowo jak podpora, rozładowanie ładunków wygląda jak odepchnięcie się. |
| `arcaneTorrent` | Strumień Arkanów | 40 | Arkanista | 2 | 2 | 2 | 3 | **2,25** | Przez 0,23–2,23 s dolny koniec kija celuje w cel, głowica za plecami: promień wychodzi ze złego końca; ciało nieruchome. |
| `hailstorm` | Grad | 3 | lód | 3 | 2 | 3 | 3 | **2,75** | Z góry w dół czyta się ogólnie, ale w 0,43 s kij jest skierowany w ziemię za sobą, a poza to rozłożone ręce jak w kilku innych czarach. |
| `iceBarrier` | Lodowa Bariera | 10 | lód | 3 | 2 | 2 | 3 | **2,50** | W 0,27 s kij odwrócony, głowica na wysokości kolan, dłonie zlewają się z głową. |
| `glacialSpike` | Lodowa Włócznia | 15 | lód | 3 | 2 | 2 | 3 | **2,50** | Przez cały czas skupienia (0,37–1,33 s) głowica jest przy brzuchu, a „włócznię” zastępuje dół kija za plecami. |
| `frozenOrb` | Lodowa Kula | 26 | lód | 3 | 3 | 3 | 4 | **3,25** | Najlepszy pomysł puli (toczenie), ale w 0,37 s kij staje przed twarzą, a wyrzucająca dłoń ginie za ciałem. |
| `deepFreeze` | Głęboki Mróz | 33 | lód | 2 | 2 | 2 | 3 | **2,25** | W 0,33 s kij odwrócony, głowica przy kostkach, sylwetka to skulony człowiek; nie widać, że czar idzie w cel. |
| `shatter` | Roztrzaskanie | 40 | lód | 3 | 2 | 2 | 3 | **2,50** | Poza trafienia stoi już w 0,20 s, więc w 0,27 s nic nie uderza; w cel celuje dolny koniec kija. |
| `blizzard` | Zamieć | 60 | lód | 3 | 3 | 3 | 3 | **3,00** | Obie ręce szeroko i duży zamach, ale w 0,57 s z boku kij znika za ciałem i poza jest jak w Gradzie i Deszczu Meteorów. |
| `lightningBolt` | Piorun | 1 | burza | 2 | 2 | 3 | 3 | **2,50** | Klatka zdarzenia (0,17 s) jest identyczna z Ognistym Pociskiem; różni je tylko klucz 0,10 s z odwróconym kijem. |
| `staticShock` | Porażenie | 6 | burza | 3 | 2 | 3 | 3 | **2,75** | Lewa ręka unosi się w 0,20 s, a w 0,27 s już opada, więc trafienie jest słabsze niż zamach; kij leży głowicą do tyłu. |
| `stormArmor` | Pancerz Burzy | 10 | burza | 2 | 2 | 3 | 2 | **2,25** | W 0,27 s odchylenie w tył z ręką w bok wygląda jak utrata równowagi, nie jak pancerz. |
| `thunderStrike` | Grom | 15 | burza | 4 | 3 | 3 | 3 | **3,25** | Dobry łuk góra–dół, lecz w 0,43 s głowica stoi pionowo przy głowie, a przed zdarzeniem (0,27 s) kij jest do góry nogami. |
| `ballLightning` | Kulisty Piorun | 33 | burza | 2 | 3 | 3 | 3 | **2,75** | W 0,37 s głowica jest za plecami, a najgłębsze pchnięcie przychodzi dopiero w 0,43 s, już po wypuszczeniu. |
| `lightningLance` | Lanca Błyskawic | 40 | burza | 3 | 2 | 3 | 2 | **2,50** | W 0,27 s „lanca” leci tyłem: głowica za ramieniem, w cel celuje dół kija. |
| `tempest` | Nawałnica | 60 | burza | 2 | 2 | 2 | 3 | **2,25** | W 0,57 s przysiad z drzewcem w poprzek twarzy: sylwetka maleje zamiast rosnąć w największym czarze puli. |
| `counterspell` | Kontrzaklęcie | 40 | Arkanista | 2 | 1 | 3 | 2 | **2,00** | Dosłowna kopia Ognistego Pocisku (0,17 s ta sama klatka); przerwania czaru nie widać. |
| `elementalBurst` | Rozprysk Żywiołu | 40 | Niszczyciel | 3 | 3 | 2 | 3 | **2,75** | Szkoda dobrej, wyprostowanej sylwetki: w 0,37 s w cel celuje dół kija, głowica jest przy lewym biodrze. |
| `weaveRune` | Runa Splotu | 10 | Runista | 2 | 2 | 2 | 1 | **1,75** | Kopia Lodowej Novy: przysiad „wokół siebie” (0,33 s), a runa staje w punkcie do 30 st. od maga. |
| `wovenShields` | Splecione Osłony | 40 | Runista | 2 | 1 | 2 | 1 | **1,50** | Kopia Lodowej Bariery: zamknięta poza tylko dla siebie (0,27 s), choć osłona idzie na drużynę. |
| `sealCage` | Klatka Pieczęci | 40 | Runista | 2 | 2 | 2 | 2 | **2,00** | Kopia Lodowej Novy: rozłożone ręce w przysiadzie (0,33 s) nie zamykają niczego, a klatka staje w dali. |

## 2. Podobne sylwetki (klatka zdarzenia)
- **Identyczne:** `firebolt` = `lightningBolt` = `counterspell` (0,17 s); `frostNova` = `weaveRune` = `sealCage` (0,33 s);
  `iceBarrier` = `wovenShields` (0,27 s).
- **Rozłożone ręce, lekki przysiad:** `hailstorm`, `blizzard`, `meteorStorm`, `frostNova` (i kopie), do tego `emberShield` bez przysiadu.
- **Wykrok z kijem pod pachą, głowica z tyłu:** `iceShard`, `shatter`, `lightningLance`, `flameWave`, `ballLightning`, `chainLightning`.
- **Wykrok z kijem pionowo:** `fireball`, `thunderStrike`, `arcaneDischarge`, `frozenOrb`.
- **Obie ręce w górze, kij do góry nogami:** `manaShield`, `elementalVortex`, `meteor`, skupienie `pyroblast` i `glacialSpike`; także zamachy
  `firewall`, `hailstorm`, `tempest`, `cataclysm`, `meteorStorm`, `thunderStrike`.
- **Skulony z kijem pionowo i głowicą przy ziemi:** `iceBarrier` (i kopia), `deepFreeze`.

## 3. Kolejność pracy
Najpierw to, co gracz widzi od 1. poziomu i najczęściej, oraz kopie; potem kapsztyny i rzadkie. Nic nie dostaje „zostaje”.
`frozenOrb`, `evocation`, `thunderStrike` mają dobry pomysł: tam wystarczy zachować ideę i naprawić kij.

1. `lightningBolt` Piorun (poz. 1, 2,50)
2. `iceShard` Lodowy Odłamek (poz. 1, 2,50)
3. `firebolt` Ognisty Pocisk (poz. 1, 3,25)
4. `chainLightning` Łańcuch Błyskawic (poz. 3, 2,50)
5. `weaveRune` Runa Splotu (poz. 10, 1,75)
6. `fireball` Kula Ognia (poz. 3, 3,25)
7. `hailstorm` Grad (poz. 3, 2,75)
8. `elementalVortex` Wir Żywiołów (poz. 10, 2,00)
9. `frostNova` Lodowa Nova (poz. 6, 2,75)
10. `flameWave` Fala Płomieni (poz. 6, 2,75)
11. `staticShock` Porażenie (poz. 6, 2,75)
12. `blink` Błysk (poz. 4, 2,75)
13. `emberShield` Żarząca Osłona (poz. 10, 2,50)
14. `iceBarrier` Lodowa Bariera (poz. 10, 2,50)
15. `stormArmor` Pancerz Burzy (poz. 10, 2,25)
16. `wovenShields` Splecione Osłony (poz. 40, 1,50)
17. `counterspell` Kontrzaklęcie (poz. 40, 2,00)
18. `sealCage` Klatka Pieczęci (poz. 40, 2,00)
19. `arcaneTorrent` Strumień Arkanów (poz. 40, 2,25)
20. `elementalBurst` Rozprysk Żywiołu (poz. 40, 2,75)
21. `pyroblast` Pożoga (poz. 15, 2,50)
22. `glacialSpike` Lodowa Włócznia (poz. 15, 2,50)
23. `combustion` Zapłon (poz. 33, 2,25)
24. `firewall` Burza Piorunów (poz. 26, 2,25)
25. `deepFreeze` Głęboki Mróz (poz. 33, 2,25)
26. `cataclysm` Kataklizm (poz. 40, 2,25)
27. `manaShield` Tarcza Many (poz. 12, 2,50)
28. `immolate` Spopielenie (poz. 40, 2,50)
29. `shatter` Roztrzaskanie (poz. 40, 2,50)
30. `lightningLance` Lanca Błyskawic (poz. 40, 2,50)
31. `tempest` Nawałnica (poz. 60, 2,25)
32. `arcaneDischarge` Wyładowanie Arkanów (poz. 10, 3,00)
33. `thunderStrike` Grom (poz. 15, 3,25)
34. `meteor` Meteor (poz. 26, 2,75)
35. `ballLightning` Kulisty Piorun (poz. 33, 2,75)
36. `meteorStorm` Deszcz Meteorów (poz. 60, 2,75)
37. `frozenOrb` Lodowa Kula (poz. 26, 3,25)
38. `blizzard` Zamieć (poz. 60, 3,00)
39. `evocation` Inwokacja (poz. 30, 3,25)

## 4. Mini-briefy
Liczby w nawiasach to poza zdarzenia **kija** policzona solverem `kin.py` (osiągalna w zakresach stawów): P = chwyt prawej dłoni,
L = lewa dłoń, układ postaci (x w prawo, y w górę, przód = −z, w studach), głowica = wzniesienie i obrót (+ w lewo, −90° = w prawo),
korpus = obniżenie. To punkt startu, nie wyrocznia; bez filmu.
Gdzie opis mówi o dwóch dłoniach na drzewcu, L jest przybliżone: ustaw je przez `both`/`off` dokładnie na kiju. Różdżka: ta sama sylwetka, czubek w tę samą stronę.
Pozy a i b całej klasy porównano ze sobą, żeby żadne dwie nie miały tej samej sylwetki.
Jeśli animator zmieni pozę zdarzenia, niech sprawdzi sąsiadów z tej samej puli.

### 1. `lightningBolt` · Piorun (burza) · release 0.16
- **a** „Trzask z góry”: prawa ręka strzela w przód jak batem, kij zostaje stromo, piorun wychodzi z pięści.
- **Poza a:** prawa dłoń wyciągnięta w cel na wysokości piersi, kij stromo w górę; lewa ręka cofnięta. [P (0,7; 0,3; −1,2), głowica 64°, obrót −2°, L (−1,2; 1,2; 0,5), korpus 0,0]
- **b** „Krzesiwo”: krótkie smagnięcie z prawego boku, skręt talii w lewo, jakby zapalał iskrę o powietrze.
- **Poza b:** prawa dłoń z boku w przodzie, głowica w przód-lewo; lewa nisko przy udzie. [P (1,6; 0,2; −0,7), głowica 24°, obrót 25°, L (−1,0; 0,2; 0,3), korpus 0,0]
- **Pułapki:** pocisk startuje z prawej DŁONI (launch = "r"): dłoń ma być z przodu, drzewce nie na linii strzału; bez nóg; wariant hits = 2 (0,31 s).

### 2. `iceShard` · Lodowy Odłamek (lód) · release 0.26
- **a** „Bagnet”: dwa ostre kąty: kij twardo w poziom, stop, oburącz sztych w przód bez łuku.
- **Poza a:** obie dłonie na drzewcu, głowica prawie poziomo w cel; lewa noga z przodu, biodra nisko. [P (1,0; 0,4; 0,2), głowica 14°, obrót 6°, L (0,1; 0,6; −1,2), korpus −0,4]
- **b** „Karta lodu”: lewa dłoń od prawego biodra tnie na odlew w poziomie i wyrzuca odłamek z krawędzi palców; kij wbity obok jako oś.
- **Poza b:** lewa ręka wyprostowana w przód i lewo na wysokości barku, kij pionowo po prawej; prawa noga z przodu. [P (1,3; −0,0; −0,6), głowica 88°, L (−1,6; 1,3; −0,8), korpus −0,3]
- **Pułapki:** dziś noga ślizga się już w 0,20 s: stopy ustaw do 0,10 s; łuki kanciaste, bez „smooth”.

### 3. `firebolt` · Ognisty Pocisk (ogień) · release 0.16
- **a** „Pchnięcie z biodra”: kij cofnięty przy pasie, skręt talii w prawo, krótkie dźgnięcie głowicą jak rozżarzonym pogrzebaczem.
- **Poza a:** prawa dłoń przy biodrze, głowica poziomo w cel; lewa dłoń szarpnięta w tył, bark lewy cofnięty. [P (1,0; 0,1; 0,3), głowica 6°, obrót 0°, L (−1,1; 0,5; 0,7), korpus 0,0]
- **b** „Oszczep przy uchu”: kij wskakuje nad bark i krótko kłuje z góry, lewa dłoń wcześniej osłania płomyk przy piersi.
- **Poza b:** prawa dłoń na wysokości barku, głowica przed czołem w cel; lewa opada nisko przed pas. [P (1,0; 1,7; −0,2), głowica −7°, obrót 6°, L (−0,9; 0,3; −0,5), korpus 0,0]
- **Pułapki:** rzucane w marszu: bez kluczy nóg i root; zostaw wariant hits = 2 z drugim wypuszczeniem w 0,31 s (drugie pchnięcie niżej, nie kopia pierwszego).

### 4. `chainLightning` · Łańcuch Błyskawic (burza) · hit 0.26, release 0.26
- **a** „Bicz”: głowica idzie zza prawego boku, łamie się w połowie i strzela w przód-lewo, biodra prowadzą, kij goni.
- **Poza a:** prawa ręka przed piersią, głowica w przód-lewo, lewa ręka rozłożona w tył; prawa noga z przodu. [P (0,3; 0,5; −0,9), głowica 13°, obrót 37°, L (−1,8; 1,3; 0,4), korpus −0,3]
- **b** „Przewodnik”: kij łapie prąd z tyłu, fala przechodzi przez barki do lewej dłoni i skacze z palców na cel.
- **Poza b:** jedna ukośna linia: kij z tyłu w prawo i w górę, lewa ręka wyciągnięta w cel; ciało bokiem, lewa noga z przodu. [P (1,2; 0,2; 0,3), głowica 53°, obrót −121°, L (−0,5; 1,4; −1,4), korpus −0,2]
- **Pułapki:** w b głowica jest ładunkiem, nie wskazuje celu (świadomy wyjątek): cel musi czytać się z lewej ręki; w a uważaj na lewy bark.

### 5. `weaveRune` · Runa Splotu (Runista) · hit 0.34, lock
- **a** „Pismo na ziemi”: głowica kreśli przed magiem pętlę runy i stawia ostatnią kropkę.
- **Poza a:** skłon, głowica w dół tuż przed stopami, lewa ręka założona za plecy; prawa noga pół kroku z przodu. [P (0,5; 1,1; −0,9), głowica −63°, obrót −1°, L (−0,7; 0,3; 0,5), korpus −0,3]
- **b** „Odcisk pieczęci”: lewa dłoń przeciąga znak w powietrzu i wciska go płasko w dół, na ziemię.
- **Poza b:** półprzysiad szeroko, lewa dłoń nisko z przodu wnętrzem w dół; kij pionowo po prawej. [P (1,2; −0,1; −0,4), głowica 86°, L (−0,3; −0,2; −1,1), korpus −0,8]
- **Pułapki:** częsta umiejętność (6 s): skromny ruch; w a głowica nad ziemią; pismo zmieść przed 0,34 s jednym S, nie trzema kreskami; lock = true.

### 6. `fireball` · Kula Ognia (ogień) · hit 0.38, release 0.38
- **a** „Rzut kowalski”: kula rośnie w lewej dłoni nisko za biodrem, pół obrotu bioder i wyrzut lewą od dołu, ręka kończy wysoko.
- **Poza a:** lewa dłoń otwarta wysoko przed twarzą, kij odchylony w prawo jako przeciwwaga; lewa noga w głębokim wykroku. [P (1,3; 0,1; −0,2), głowica 76°, obrót −40°, L (−0,3; 2,0; −1,2), korpus −0,3]
- **b** „Wybicie głowicą”: oburącz zamach kijem od prawej kostki w górę, głowica wybija kulę łukiem w cel.
- **Poza b:** obie dłonie na drzewcu przed pasem, głowica ukośnie w górę i przód; prawa noga z przodu, tułów odchylony. [P (1,0; −0,1; −0,7), głowica 45°, obrót 12°, L (−0,1; 0,7; −0,7), korpus −0,2]
- **Pułapki:** kula wychodzi z „both”: w b dłonie blisko siebie; kula leci do 1 s, więc domknięcie trzymaj do 0,48 s.

### 7. `hailstorm` · Grad (lód) · hit 0.42
- **a** „Garść gradu”: lewa dłoń chwyta z wysoka i sypie w dół jak kości na stół, kij pod pachą.
- **Poza a:** skłon w przód, lewa dłoń nisko z przodu, palce rozwarte; kij ukośnie w górę przy prawym biodrze; prawa noga z przodu. [P (1,0; 0,2; 0,2), głowica 35°, obrót 0°, L (−0,4; 0,5; −1,3), korpus −0,2]
- **b** „Sito”: oburącz trzyma kij poziomo przed sobą i wytrząsa grad krótkimi, twardymi szarpnięciami.
- **Poza b:** kij w poprzek na wysokości piersi, obie dłonie wyciągnięte; stopy szeroko, kolana ugięte. [P (1,2; 0,8; −1,4), głowica 2°, obrót 104°, L (−0,7; 1,0; −1,2), korpus −0,3]
- **Pułapki:** 3 fale co 0,5 s: po 0,42 s wystarczy jedno słabsze szarpnięcie, nie trzymaj postaci do końca czaru; kij w b nie na szyi.

### 8. `elementalVortex` · Wir Żywiołów (Niszczyciel) · hit 0.3
- **a** „Piruet”: obrót na prawej nodze, głowica ciągnie wir w poziomie, lewa ręka zawija go nad głową.
- **Poza a:** kij w poprzek przed pasem (głowica w lewo), lewa ręka wysoko; ciężar na prawej nodze, lewa podkurczona z tyłu. [P (0,6; 0,6; −0,7), głowica 26°, obrót 74°, L (−0,8; 2,7; 0,3), korpus 0,1]
- **b** „Kij za pasem”: kij obiega talię szeroko z prawej strony, nogi się krzyżują, biodra dokręcają.
- **Poza b:** głowica w przód-prawo prawie poziomo, lewa ręka w przód-lewo; nogi skrzyżowane, lewa z przodu. [P (0,6; 0,3; 0,8), głowica 19°, obrót −60°, L (−1,5; 1,0; −1,0), korpus −0,2]
- **Pułapki:** wir idzie za magiem i nie blokuje innych czarów: skończ szybko i wróć do 0° (bez skoku −180/180); w b kij nie może przejść przez biodra.

### 9. `frostNova` · Lodowa Nova (lód) · hit 0.34, lock
- **a** „Pieczęć lodu”: kij w górę obiema dłońmi i pionowe wbicie dolnego końca w ziemię z klęknięciem na prawe kolano.
- **Poza a:** obie dłonie na pionowym kiju przed piersią, głowa skłoniona; lewa stopa z przodu, prawe kolano przy ziemi. [P (0,5; 0,0; −1,0), głowica 84°, L (0,2; 0,6; −1,2), korpus −0,8]
- **b** „Cyrkiel”: niski obrót na lewej pięcie, głowica zatacza krąg nad ziemią, lewa ręka równoważy.
- **Poza b:** bardzo nisko, głowica prawie poziomo w przód-prawo, lewa ręka uniesiona w lewo; prawa noga daleko w bok. [P (1,3; −0,0; 0,6), głowica 23°, obrót −18°, L (−1,6; 1,3; −0,4), korpus −0,9]
- **Pułapki:** lock = true, stopy muszą stać; w a dolny koniec ma dotknąć ziemi, nie wejść pod nią (kucnięcie najwyżej ok. 0,75 st.); chwyt przesuwa się na drzewcu tylko pozornie.

### 10. `flameWave` · Fala Płomieni (ogień) · hit 0.26, release 0.26
- **a** „Kosa ognia”: niski, szeroki półobrót, głowica zamiata od prawej kostki przez cały stożek.
- **Poza a:** bardzo nisko, głowica poziomo w przód-lewo w środku łuku, lewa ręka odrzucona w lewo-tył; stopy bardzo szeroko. [P (1,0; −0,2; −0,3), głowica −1°, obrót 21°, L (−1,6; 0,6; 0,5), korpus −0,8]
- **b** „Kopnięcie żaru”: oparty na kiju wyrzuca prawą stopę w przód i zrywa z ziemi falę ognia.
- **Poza b:** prawa stopa na wysokości biodra w przód, kij pionowo po prawej jak podpora, lewa ręka w lewo; lewa noga stoi, tułów odchylony. [P (1,4; −0,0; 0,0), głowica 86°, L (−1,5; 1,4; −0,4), korpus −0,1]
- **Pułapki:** trafienie w 0,26 s: w a środek łuku, nie koniec; w b stopa podporowa bez ślizgu, kopnięcie jako pchnięcie podeszwą, nie sportowy wykop.

### 11. `staticShock` · Porażenie (burza) · hit 0.26
- **a** „Iskra z palców”: bokiem, lewa ręka prostuje się nagle do celu, dwa palce, całe ciało za nią.
- **Poza a:** lewa ręka prosta w cel, ciało bokiem w prawo, kij pionowo z tyłu; lewa noga z przodu. [P (1,0; 0,0; 0,7), głowica 80°, L (−0,3; 1,3; −1,4), korpus −0,2]
- **b** „Szermierz”: szybki wypad i dotknięcie głowicą jednorącz, lewa ręka wysoko z tyłu.
- **Poza b:** głowica poziomo w cel przy pasie, lewa ręka w górze za plecami; prawa noga daleko z przodu. [P (0,7; 0,2; −0,2), głowica −1°, obrót 0°, L (−1,1; 2,2; 0,9), korpus −0,6]
- **Pułapki:** to paraliż: po trafieniu 0,08 s bezruchu, potem szarpnięcie w tył; w b nie za głęboko, by odróżnić od Lancy.

### 12. `blink` · Błysk (wspólna) · hit 0.1
- **a** „Nurek”: zapada się barkiem w kierunku ruchu, kij przytulony do boku, po teleporcie wyrasta z półprzysiadu.
- **Poza a:** skulony, lewa dłoń przy drzewcu, kij prawie pionowo przed prawym bokiem; prawe kolano uniesione, ciężar na lewej. [P (0,9; 0,2; −0,6), głowica 73°, obrót −2°, L (−0,3; 0,9; −0,9), korpus −0,5]
- **b** „Wirująca poła”: szybki skręt całego ciała o ok. 95° jakby wciągał się w róg płaszcza, wyjście odkręceniem w drugą stronę.
- **Poza b:** ciało bokiem, kij wzdłuż ciała, lewa ręka z tyłu jak poła; nogi blisko, prawa z przodu. [P (−0,0; 0,3; −0,9), głowica 79°, L (−0,7; 1,4; 0,7), korpus −0,3]
- **Pułapki:** zdarzenie jest już w 0,10 s: jeden klucz bez wyczekania; kierunek teleportu bywa dowolny, więc bez gestu „w przód”; w b wróć root yaw do 0.

### 13. `emberShield` · Żarząca Osłona (ogień) · hit 0.28
- **a** „Ściana z żaru”: dół kija stuka o ziemię, lewa dłoń wyciąga płomienie spod stóp do góry przed twarz.
- **Poza a:** kij pionowo po prawej, lewa dłoń podniesiona przed głowę, wnętrzem do siebie; nisko, stopy szeroko. [P (1,2; −0,0; −0,5), głowica 89°, L (−0,7; 1,8; −0,7), korpus −0,7]
- **b** „Płaszcz żaru”: skręt w prawo, lewa ręka zarzuca ognistą połę na prawy bark.
- **Poza b:** lewe przedramię w poprzek piersi, kij odchylony w prawo i w górę; prawa noga z przodu, tułów skręcony. [P (1,2; 0,2; 0,2), głowica 64°, obrót −65°, L (0,5; 1,4; −0,8), korpus −0,1]
- **Pułapki:** w a lewa dłoń nie może wejść w twarz; to osłona siebie, więc nic nie wskazuje celu; można rzucać w ruchu, nogi delikatnie.

### 14. `iceBarrier` · Lodowa Bariera (lód) · hit 0.28
- **a** „Lodowa ściana”: ostre zatrzaśnięcie kija pionowo przed sobą, lewe przedramię zapiera go od środka.
- **Poza a:** kij pionowo przed piersią, lewa dłoń wyżej na drzewcu; szeroko i nisko, bark w stronę ciosu. [P (0,4; 0,1; −0,9), głowica 81°, L (−0,1; 1,1; −1,2), korpus −0,6]
- **b** „Strop lodu”: kij poziomo wypchnięty przed czoło jak belka przyjmująca cios z góry.
- **Poza b:** kij w poprzek nad linią oczu, obie ręce w górze; stopy szeroko w wykroku, kolana ugięte. [P (1,1; 1,9; −0,9), głowica −11°, obrót 99°, L (−0,8; 2,1; −0,9), korpus −0,5]
- **Pułapki:** dwa twarde kąty i stop, bez falowania; kij i dłonie przed twarzą, z odstępem co najmniej 0,6 st. od środka głowy.

### 15. `stormArmor` · Pancerz Burzy (burza) · hit 0.28
- **a** „Uderzenie w pierś”: szeroki tupot, lewa pięść uderza w pierś, prąd biegnie po barkach.
- **Poza a:** lewa pięść przed piersią, kij pionowo daleko w prawo jak drzewce sztandaru; stopy skrajnie szeroko. [P (1,6; 0,1; −0,1), głowica 88°, L (0,2; 1,1; −0,7), korpus −0,4]
- **b** „Zrzucenie burzy”: skulenie, potem klatka w górę i ręce w dół-tył, iskry schodzą po ramionach.
- **Poza b:** pierś wypchnięta, lewa ręka w dół-lewo za sobą, kij w prawo i w górę; nogi proste. [P (1,4; 0,1; 0,2), głowica 53°, obrót −45°, L (−1,8; 0,3; 0,4), korpus 0,1]
- **Pułapki:** w a pięść zatrzymuje się 0,1 st. przed tułowiem; obie wersje bez wskazywania celu; kolana bez przeprostu.

### 16. `wovenShields` · Splecione Osłony (Runista) · hit 0.28
- **a** „Osnowa”: ręce krzyżują się na piersi, łapią nici i rozciągają je szeroko na sojuszników.
- **Poza a:** lewa ręka poziomo daleko w lewo, wnętrzem w górę, kij pionowo daleko w prawo; stopy na szerokość bioder, pierś otwarta. [P (1,8; 0,3; −0,3), głowica 84°, L (−2,2; 0,9; −0,4), korpus −0,1]
- **b** „Igła i nić”: głowica jak igła idzie w dół w lewo, lewa dłoń wyciąga nić wysoko nad głowę.
- **Poza b:** głowica w dół-lewo przed kolanami, lewa ręka pionowo w górze; prawa noga lekko z przodu. [P (0,9; 1,5; −0,8), głowica −47°, obrót 72°, L (−1,0; 2,6; −0,1), korpus −0,2]
- **Pułapki:** gest ma obejmować innych: dłonie na zewnątrz, płynnie („smooth”); w b kij przed udami, nie przez nie; można rzucać w ruchu.

### 17. `counterspell` · Kontrzaklęcie (Arkanista) · release 0.16
- **a** „Dość!”: lewa dłoń gwałtownie w górę jak zatrzymanie, głowica w tej samej chwili strzela spod niej.
- **Poza a:** lewa dłoń otwarta w cel na wysokości twarzy, kij prawie poziomo w cel przy pasie; talia skręcona w prawo. [P (1,0; 0,5; 0,6), głowica 11°, obrót 4°, L (−0,5; 1,6; −1,4), korpus 0,0]
- **b** „Skreślenie”: głowica przekreśla czar wroga jednym cięciem z góry w lewo i staje w linii celu.
- **Poza b:** głowica w przód-lewo przed pasem, lewa ręka odrzucona wysoko w tył; talia mocno skręcona w lewo. [P (1,0; 0,0; −0,3), głowica 10°, obrót 26°, L (−1,4; 1,7; 0,4), korpus 0,0]
- **Pułapki:** tylko 0,16 s: jeden klucz zamachu, jeden stop; bez nóg; pocisk z końca broni; po trafieniu poza zostaje ok. 0,08 s, bez falowania.

### 18. `sealCage` · Klatka Pieczęci (Runista) · hit 0.34, lock
- **a** „Zatrzask”: ręce z szeroka zamykają się przed piersią jak dwa skrzydła kraty, przedramiona krzyżują się ze stukiem.
- **Poza a:** kij ukośnie w lewo przed piersią, lewa dłoń dochodzi do niego z drugiej strony; nisko, lewa noga z przodu. [P (0,9; 0,1; −0,8), głowica 67°, obrót 82°, L (0,0; 1,3; −1,2), korpus −0,6]
- **b** „Łańcuchy”: głowica wskazuje krąg, lewa ręka szarpie niewidzialny łańcuch za biodro i napina klatkę.
- **Poza b:** odchylony, głowica w przód i w górę, lewa pięść daleko za biodrem; prawa noga zaparta z przodu. [P (1,2; 0,5; −0,3), głowica 37°, obrót 7°, L (−1,2; 0,2; 0,8), korpus −0,7]
- **Pułapki:** krąg jest w punkcie, nie pod stopami: ciężar skierowany w cel; stop bez odbicia; w a ręce nie przechodzą przez siebie; lock = true.

### 19. `arcaneTorrent` · Strumień Arkanów (Arkanista) · hit 0.25, loop 0.25–0.95, lock
- **a** „Zaparty strumień”: oburącz przy biodrze, bardzo szeroko i nisko, ciało faluje pod naporem promienia.
- **Poza a:** głowica poziomo w cel, obie dłonie na drzewcu; stopy skrajnie szeroko, biodra nisko. [P (0,8; 0,4; 0,6), głowica 7°, obrót 0°, L (0,2; 0,4; −1,0), korpus −0,8]
- **b** „Luneta”: kij na wysokości barku oparty o lewą dłoń, ciało smukłe, bokiem; celuje jak przyrządem.
- **Poza b:** prawa dłoń przy barku, głowica w cel, lewa dłoń podpiera z przodu; lewa noga lekko z przodu. [P (1,0; 1,7; 0,5), głowica −10°, obrót 8°, L (0,1; 1,4; −1,1), korpus −0,1]
- **Pułapki:** pętla 0,25–0,95 s: przeniesienie ciężaru przód–tył, a głowica odchyla się najwyżej 3°; dłonie nie odchodzą od drzewca; lock = true.

### 20. `elementalBurst` · Rozprysk Żywiołu (Niszczyciel) · hit 0.38, release 0.38
- **a** „Chlust”: głowica nabiera żywiołu nisko i chlusta nim łukiem do przodu, lekko, z łokcia.
- **Poza a:** prawa dłoń nisko z przodu, głowica ukośnie w górę-przód, lewa ręka luźno w bok; prawa noga pół kroku z przodu. [P (0,8; −0,1; −0,7), głowica 44°, obrót −1°, L (−1,3; 0,7; −0,3), korpus −0,1]
- **b** „Rzutka”: lewa dłoń rzuca małą iskrę znad ucha jak lotkę, kij stoi z boku.
- **Poza b:** lewa ręka prosta w przód powyżej barku, kij stromo w prawo; prawa noga pół kroku z przodu. [P (1,3; 0,2; −0,3), głowica 70°, obrót −19°, L (−0,8; 1,6; −1,3), korpus −0,1]
- **Pułapki:** używane seriami (3 ładunki): lekko, małe nogi, szybki powrót, dobrze wygląda trzy razy z rzędu; pasuje do każdego żywiołu.

### 21. `pyroblast` · Pożoga (ogień) · loop 0.2–0.28
- **a** „Słońce w dłoni”: kula rośnie nad lewą dłonią, kij krąży pod nią; wypuszczenie = pchnięcie kulą w dół-przód z głębokim wykrokiem.
- **Poza a:** (trzymanie) lewa dłoń wysoko nad głową, kij stromo w prawo; lewa noga z przodu, tułów odchylony. Wypuszczenie: lewa ręka prosta w cel. [P (1,3; 0,2; −0,2), głowica 70°, obrót 6°, L (−0,6; 2,6; 0,0), korpus −0,1]
- **b** „Działo”: ognista kula sprężana między głowicą a lewą dłonią, oburącz przy biodrze; wypuszczenie = pchnięcie i odrzut w tył.
- **Poza b:** (trzymanie) nisko bokiem, kij z biodra lekko w górę w cel, lewa dłoń na drzewcu przed pasem; lewa noga z przodu. Wypuszczenie: głowica w cel, tułów odrzucony. [P (1,0; 0,4; 1,1), głowica 17°, obrót 16°, L (−0,1; 0,6; −1,0), korpus −0,5]
- **Pułapki:** pętla 0,20–0,28 s powtarza się ok. 10 razy: ruch między kluczami najwyżej 2–3° albo drżenie; ma nie wyglądać na pauzę, więc napięcie daj w pozie; uderzenie zaraz po loop.to.

### 22. `glacialSpike` · Lodowa Włócznia (lód) · loop 0.18–0.26
- **a** „Dobycie”: nisko bokiem, kij schowany przy prawym biodrze jak broń w pochwie; wypuszczenie = wyprostowanie i sztych.
- **Poza a:** (trzymanie) bardzo nisko, bokiem, głowica poziomo w cel przy biodrze, lewa dłoń przed pasem; długi wykrok lewą. Wypuszczenie: oburącz w przód. [P (0,7; 0,2; 1,2), głowica 8°, obrót 4°, L (0,1; 0,2; −0,1), korpus −0,7]
- **b** „Oszczepnik”: lewa ręka trzyma nad głową rosnącą włócznię lodu, kij jest celownikiem; wypuszczenie = rzut lewą.
- **Poza b:** (trzymanie) lewa dłoń wysoko i lekko z tyłu, kij ukośnie w przód-górę; lewa noga z przodu, tułów odchylony. Wypuszczenie: lewa prosta w cel. [P (1,0; −0,0; 0,1), głowica 56°, obrót 10°, L (−1,1; 2,3; 0,4), korpus −0,2]
- **Pułapki:** pętla 0,18–0,26 s: prawie bez ruchu (2–3°), bo inaczej wibruje; w b włócznia nie przechodzi przez głowę; uderzenie zaraz po loop.to.

### 23. `combustion` · Zapłon (ogień) · hit 0.26
- **a** „Zaciśnięcie żaru”: lewa dłoń otwarta w stronę celu gwałtownie zamyka się w pięść i szarpie do barku.
- **Poza a:** lewa pięść przy głowie, łokieć w bok, kij odchylony w prawo; stopy szeroko, tułów odchylony. [P (1,3; 0,1; 0,0), głowica 73°, obrót −100°, L (−1,1; 1,6; −0,6), korpus −0,3]
- **b** „Klucz w ranie ognia”: głowica wchodzi w cel w linii prostej i obraca się wokół osi drzewca o ćwierć obrotu.
- **Poza b:** oburącz, głowica poziomo w cel, bark prawy wysunięty; prawa noga w wykroku. [P (0,9; 0,9; −0,6), głowica 7°, obrót 10°, L (0,1; 0,8; −0,8), korpus −0,5]
- **Pułapki:** w a otwarta dłoń w cel musi być widoczna przed 0,20 s; w b sam obrót nadgarstka niewidoczny z 30 st.: obróć też łokcie i barki.

### 24. `firewall` · Burza Piorunów (burza) · hit 0.42
- **a** „Zamieszanie chmury”: głowica kreśli koło nad celem i zatrzymuje się wskazaniem w górę-przód, z długiego wykroku.
- **Poza a:** kij ukośnie w górę w stronę celu, lewa ręka odrzucona w tył i dół; prawa noga z przodu. [P (0,7; 0,2; −0,4), głowica 61°, obrót −6°, L (−1,2; 0,1; 0,4), korpus −0,4]
- **b** „Rozsunięcie nieba”: obie ręce od środka na boki, jak rozrywanie ciemnej zasłony; klatka otwarta.
- **Poza b:** lewa ręka poziomo daleko w lewo, kij w prawo i w górę; stopy szeroko, tułów odchylony. [P (1,4; 0,2; −0,4), głowica 64°, obrót −41°, L (−2,1; 1,7; −0,4), korpus −0,1]
- **Pułapki:** burza trwa 5 s po rzucie: gest ma uruchomić, nie udawać każdego pioruna; odróżnij od Nawałnicy brakiem skrajnych wysokości.

### 25. `deepFreeze` · Głęboki Mróz (lód) · hit 0.34
- **a** „Wieko trumny”: lewa dłoń zamyka się z góry, głowica z dołu, przestrzeń między nimi zastyga.
- **Poza a:** lewa dłoń płasko nad linią oczu z przodu, kij od dołu w przód-prawo; stopy prawie razem, twarde kolana. [P (0,7; −0,1; −0,7), głowica 61°, obrót −36°, L (−0,1; 2,0; −1,0), korpus −0,2]
- **b** „Oddech mrozu”: nabiera powietrza i zdmuchuje szron z lewej dłoni w stronę celu.
- **Poza b:** lewa dłoń daleko przed ustami, wnętrzem w górę, skłon w przód; kij pionowo po prawej; lewa noga z przodu. [P (1,3; 0,0; 0,2), głowica 80°, L (−0,5; 1,5; −1,6), korpus −0,2]
- **Pułapki:** zatrzymaj pozę ok. 0,1 s po trafieniu (zamarznięcie); w a nie krzyżuj drzewca z lewą ręką; w b dłoń nie dotyka twarzy.

### 26. `cataclysm` · Kataklizm (Niszczyciel) · hit 0.6, lock
- **a** „Zapadnia”: ręce z szerokiego rozwarcia zgarniają wszystko do siebie, ciało zapada się do kuli.
- **Poza a:** głęboki skłon w przysiadzie, kij stromo przy prawym boku, lewa pięść zebrana przed brzuch; stopy szeroko. [P (1,2; −0,3; −0,7), głowica 69°, obrót −5°, L (−0,8; 0,5; −1,0), korpus −1,0]
- **b** „Sieć rybacka”: głowica zahacza krąg nisko z przodu, oburącz szarpnięcie w tył całym ciężarem.
- **Poza b:** odchylony i nisko, głowica w przód i w dół, lewa pięść szarpnięta za biodro; lewa noga zaparta z przodu. [P (1,3; 0,6; 0,7), głowica −14°, obrót 15°, L (−1,1; 0,2; 0,6), korpus −0,8]
- **Pułapki:** najpierw rozwarcie do 0,40 s, inaczej ściąganie się nie przeczyta; w a głowa nie wchodzi w kij; w b stopy nie jadą; lock = true.

### 27. `manaShield` · Tarcza Many (wspólna) · hit 0.28
- **a** „Zasłona z many”: lewa dłoń maluje owal od biodra do czoła, ciało schowane za nią.
- **Poza a:** lewa dłoń przed twarzą wnętrzem na zewnątrz, kij z tyłu przy biodrze ukośnie w górę; stopy blisko, bark lewy cofnięty. [P (1,1; 0,1; 0,4), głowica 30°, obrót 0°, L (−0,1; 1,6; −0,7), korpus −0,1]
- **b** „Myśl”: kij przed twarzą, czoło pochyla się do głowicy, mana spływa z umysłu.
- **Poza b:** obie dłonie na pionowym kiju tuż przed piersią, głowa pochylona; stopy razem. [P (0,3; 0,4; −1,1), głowica 88°, L (0,1; 0,9; −1,0), korpus 0,0]
- **Pułapki:** spokojnie, „smooth”, bez zamachu; w b dłonie jedna nad drugą, nigdy złożone (zakaz gestu modlitwy); osłona siebie, bez celowania.

### 28. `immolate` · Spopielenie (ogień) · hit 0.16
- **a** „Słup ognia”: obie dłonie podrywają się od ud, jakby wyrywały płomień spod celu.
- **Poza a:** głowica stromo w górę przed prawym barkiem, lewa dłoń wysoko w przodzie wnętrzem do góry; nogi proste, wyrost. [P (0,8; 0,3; −0,8), głowica 76°, obrót −3°, L (−0,8; 2,1; −0,9), korpus 0,0]
- **b** „Podpis popiołu”: bokiem, dwa palce lewej ręki kreślą pion od ziemi ponad głowę, kij nisko z boku.
- **Poza b:** ciało bokiem w prawo, lewa ręka wysoko w przód, kij ukośnie w górę przy biodrze; kolana lekko ugięte. [P (1,0; 0,1; 0,5), głowica 45°, obrót 9°, L (−0,2; 2,6; −0,9), korpus −0,2]
- **Pułapki:** tylko 0,16 s do trafienia: start od razu z dołu, jedna faza; lewa dłoń przed głową, nie na niej.

### 29. `shatter` · Roztrzaskanie (lód) · hit 0.26
- **a** „Kilof”: oburącz krótki cios znad barku, który zatrzymuje się na wysokości pasa z tąpnięciem prawej stopy.
- **Poza a:** głowica poziomo w cel przed pasem, obie dłonie na drzewcu, głęboki skłon; prawa noga z przodu, bardzo szeroko. [P (0,8; 0,1; −0,6), głowica 1°, obrót 14°, L (−0,0; 0,2; −1,0), korpus −0,6]
- **b** „Złamanie”: chwyta kij poziomo i uderza nim o uniesione prawe kolano, jak łamie się gałąź.
- **Poza b:** kij w poprzek na wysokości pasa, obie dłonie na drzewcu; prawe kolano wysoko, stoi na lewej. [P (1,2; 0,1; −1,1), głowica 13°, obrót 99°, L (−0,5; 0,2; −1,0), korpus −0,1]
- **Pułapki:** wyczekanie do 0,20 s, zamach musi być widoczny; w b dotknięcie uda dokładnie w 0,26 s i odbicie dłoni na boki; kij się nie łamie.

### 30. `lightningLance` · Lanca Błyskawic (burza) · hit 0.26
- **a** „Kopia”: pełny wypad bokiem, kij jest przedłużeniem linii od tylnej stopy po głowicę.
- **Poza a:** głowica poziomo w cel przy pasie, lewa ręka wyrzucona w tył; prawa noga skrajnie z przodu, prawy bark w cel. [P (0,6; 0,4; −0,1), głowica 0°, obrót 0°, L (−1,3; 0,7; 1,0), korpus −0,6]
- **b** „Cięciwa”: lewa ręka trzyma niewidzialny łuk, prawa odciąga kij do żeber i puszcza lancę.
- **Poza b:** bokiem, lewa ręka prosta w cel, kij poziomo przy prawych żebrach; lewa noga z przodu. [P (1,0; 0,9; 1,0), głowica 7°, obrót 12°, L (−0,4; 1,5; −1,4), korpus −0,3]
- **Pułapki:** wąska linia 26 st.: kij równolegle do kierunku (obrót ±5°); w b wyrzut w 0,26 s, naciąg wcześniej; w b odróżnij od Łowcy brakiem dłoni przy policzku.

### 31. `tempest` · Nawałnica (burza) · hit 0.55, lock
- **a** „Ściągnięcie pioruna”: wspięcie na palce, lewa ręka w niebo, prąd schodzi po ciele do kija.
- **Poza a:** pełny wyrost, lewa ręka pionowo nad głową, kij pionowo z przodu; stopy blisko, na palcach. [P (1,0; 0,4; −0,7), głowica 85°, L (−0,8; 2,9; −0,1), korpus 0,1]
- **b** „Dyrygent burzy”: szeroka, ukośna linia od lewej dłoni przy udzie po głowicę wysoko z prawej, zatrzymana jak ostatni takt.
- **Poza b:** kij wysoko w prawo, lewa ręka nisko w lewo; stopy skrajnie szeroko, biodra przesunięte. [P (1,4; 0,1; −0,3), głowica 72°, obrót −53°, L (−1,9; 0,3; −0,3), korpus −0,4]
- **Pułapki:** kapsztyn: szerokie wyczekanie do 0,44 s; głowica w niebo wymaga dłoni na wysokości piersi, nie nad głową; lock = true.

### 32. `arcaneDischarge` · Wyładowanie Arkanów (Arkanista) · hit 0.4, release 0.4
- **a** „Harpun”: ładunki zbiegają się na głowicy nad barkiem, długi wykrok i sztych z góry.
- **Poza a:** prawa dłoń przy barku, głowica poziomo w cel, lewa ręka wyciągnięta równolegle; lewa noga daleko z przodu. [P (0,8; 1,7; −0,3), głowica −4°, obrót 0°, L (−0,2; 1,3; −1,4), korpus −0,5]
- **b** „Odrzut”: strzał z biodra tak silny, że mag odchyla się w tył, a przednia stopa odrywa się od ziemi.
- **Poza b:** kij z biodra w cel i lekko w górę, lewa ręka odrzucona w bok; tułów w tył, lewa stopa uniesiona. [P (1,1; −0,3; 0,7), głowica 29°, obrót 4°, L (−1,3; 1,7; −0,5), korpus −0,2]
- **Pułapki:** pocisk wychodzi z końca broni: głowica w 0,40 s ma być z przodu; siłę czyta się w odrzucie dopiero po zdarzeniu.

### 33. `thunderStrike` · Grom (burza) · hit 0.42
- **a** „Młot nieba”: lewa ręka z wysoka tnie w dół i wskazuje cel, kij zostaje z tyłu jako piorunochron.
- **Poza a:** lewa ręka w cel, głęboki skłon; kij stromo przy prawym biodrze; prawa noga z przodu. [P (1,1; 0,4; 0,3), głowica 60°, obrót 0°, L (−0,3; 0,8; −1,4), korpus −0,5]
- **b** „Piorunochron”: długi krok i wbicie kija daleko przed sobą oburącz, grom spada na znak.
- **Poza b:** kij pionowo na wyprostowanych rękach przed ciałem; prawa noga z przodu, kolana ugięte. [P (0,4; −0,1; −1,3), głowica 86°, L (0,2; 0,5; −1,3), korpus −0,5]
- **Pułapki:** grom spada 0,5 s później: domknięcie trzymaj spokojnie do ok. 0,68 s; nie dodawaj drugiego ciosu; w b dół kija dotyka ziemi.

### 34. `meteor` · Meteor (ogień) · hit 0.6, lock
- **a** „Hak z nieba”: zahacza głowicą wysoko, zawisa na kiju całym ciężarem i ściąga skałę, siadając w tył.
- **Poza a:** siad w tył, obie dłonie na drzewcu, głowica w górę; kolana mocno ugięte, stopy równolegle z przodu. [P (0,6; −0,1; −0,8), głowica 81°, L (−0,2; 0,8; −0,9), korpus −0,8]
- **b** „Wyrok”: powolne wzniesienie kija, potem lewa ręka wskazuje na ziemi miejsce uderzenia, wzrok w niebo.
- **Poza b:** kij pionowo przy prawym boku, lewa ręka wyprostowana w cel na wysokości barku; lewa noga z przodu. [P (1,1; 0,2; −0,5), głowica 84°, L (−0,5; 1,0; −1,3), korpus −0,2]
- **Pułapki:** skała spada 1 s po zdarzeniu (0,5 s z 5A): domknięcie = krótkie szarpnięcie w dół, nie drugi cios; lock = true.

### 35. `ballLightning` · Kulisty Piorun (burza) · hit 0.38, release 0.38
- **a** „Kula na głowicy”: zakręca kulą na czubku kija i zsuwa ją w stronę celu, lewa dłoń prowadzi z góry.
- **Poza a:** głowica w przód i lekko w górę, lewa ręka nad drzewcem wyciągnięta w cel; lewa noga z przodu. [P (0,7; 0,1; −0,5), głowica 34°, obrót −1°, L (−0,2; 1,5; −1,1), korpus −0,3]
- **b** „Ciężka kula”: bokiem, nisko, lewa dłoń od dołu toczy ładunek od biodra w cel, opór widać w plecach.
- **Poza b:** lewa dłoń nisko z przodu, ciało bokiem i nisko; kij stromo z tyłu; lewa noga daleko z przodu. [P (1,1; −0,1; 0,7), głowica 69°, obrót −13°, L (−0,4; 0,3; −1,2), korpus −0,8]
- **Pułapki:** kula leci powoli (16 st.): płynne domknięcie; najmocniejsza poza w 0,38 s, nie później; w b dłoń wyżej niż w Lodowej Kuli.

### 36. `meteorStorm` · Deszcz Meteorów (ogień) · hit 0.55, lock
- **a** „Młyn na niebie”: kij wchodzi poziomo nad głowę i zatacza pełne koło, lewa dłoń dociska krąg do ziemi.
- **Poza a:** kij poziomo nad głową w poprzek (głowica w prawo), lewa ręka nisko w bok wnętrzem w dół; stopy szeroko. [P (0,5; 2,2; −0,3), głowica −4°, obrót −92°, L (−1,5; 0,3; −0,6), korpus −0,4]
- **b** „Pierwszy meteor to ja”: krótkie uniesienie i lądowanie pięścią przy ziemi, kij odrzucony w bok.
- **Poza b:** skrajnie nisko, lewa pięść przy ziemi przed stopami, kij w prawo i w górę; obie stopy na ziemi, kolana mocno zgięte. [P (1,4; 0,1; 0,3), głowica 49°, obrót −23°, L (−0,4; −1,0; −1,2), korpus −1,1]
- **Pułapki:** kapsztyn puli: wyczekanie do 0,44 s; lądowanie b dokładnie w 0,55 s; po nim spadają kolejne meteory, więc poza trwa ok. 0,15 s; lock = true.

### 37. `frozenOrb` · Lodowa Kula (lód) · hit 0.38, release 0.38
- **a** „Kula po lodzie”: głęboki zamach jak w kręglach, lewa dłoń wypuszcza kulę przy ziemi, prawa noga zakrokiem.
- **Poza a:** lewa dłoń tuż nad ziemią z przodu, kij wysoko w prawo jako przeciwwaga; lewa noga zgięta z przodu, prawa daleko z tyłu. [P (1,4; 0,3; −0,0), głowica 58°, obrót −20°, L (−0,4; −0,3; −1,1), korpus −0,7]
- **b** „Miotła”: głowica prowadzi kulę po ziemi, oburącz, długim pchnięciem.
- **Poza b:** głowica nisko w przód, obie dłonie na drzewcu przy biodrze; prawa noga z przodu, tułów pochylony. [P (0,9; 0,2; −0,4), głowica −24°, obrót 0°, L (0,2; 0,2; −0,9), korpus −0,5]
- **Pułapki:** kula leci wolno: domknięcie długie i płynne, dłoń zostaje w linii lotu; w b głowica nad ziemią, nie pod nią.

### 38. `blizzard` · Zamieć (lód) · hit 0.55, lock
- **a** „Wicher z boku”: całe ciało skręca z prawej na lewą, obie ręce ciągną zamieć przez krąg.
- **Poza a:** kij w poprzek przed piersią z głowicą w lewo, lewa ręka daleko w lewo; stopy bardzo szeroko, ciężar na lewej. [P (0,8; 0,8; −1,5), głowica 13°, obrót 68°, L (−1,7; 1,5; 0,1), korpus −0,3]
- **b** „Śnieżny młyn”: kij przed uniesioną twarzą obraca się jak skrzydło wiatraka i zatrzymuje w poziomie.
- **Poza b:** kij w poprzek przed czołem ukośnie, obie ręce wysoko, plecy wygięte; nogi proste, blisko. [P (1,2; 1,7; −1,0), głowica 19°, obrót 111°, L (−0,7; 2,3; −0,9), korpus 0,0]
- **Pułapki:** kapsztyn puli: obrót zaczyna się z bioder ok. 0,20 s; w b młyn robią nadgarstki ±60° i barki, nie pełny obrót stawu; lock = true.

### 39. `evocation` · Inwokacja (wspólna) · hit 0.4, loop 0.4–2, lock
- **a** „Lewitacja w siadzie”: unosi się ze skrzyżowanymi nogami, kij leży w poprzek nad kolanami, lewa dłoń zbiera manę kołem.
- **Poza a:** kij poziomo w poprzek z przodu, lewa ręka otwarta w bok; stopy skrzyżowane w powietrzu, root w górze. [P (1,1; 0,9; −0,7), głowica 14°, obrót 98°, L (−1,3; 0,8; −0,8), korpus 0,8]
- **b** „Studnia”: kij wbity przed sobą, lewa dłoń wyciąga z powietrza długie nici i nawija je na głowicę.
- **Poza b:** kij pionowo z przodu, lewa ręka szeroko w lewo wnętrzem do góry; stopy na ziemi, tułów lekko odchylony. [P (0,7; 0,4; −0,8), głowica 89°, L (−1,8; 1,2; −0,8), korpus 0,1]
- **Pułapki:** pętla 0,40–2,00 s: klucze na końcach identyczne; zachowaj wariant move = true (tam bez lewitacji i bez nóg); lock = true.


