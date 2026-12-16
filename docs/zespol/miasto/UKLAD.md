# Miasto: trzy układy większego Vaelthornu (R05, dyrektor-swiat, 2026-12-16)

Właściciel 2026-12-16: miasto to pierwsza prezentacja gry i jej najważniejsza część. Obecne trzyma stary układ z
generatora i jest za małe. Można je przebudować w całości, jeśli wyjdzie lepiej. Do tego zadbać o samo chodzenie:
ścieżki, górki, ukształtowanie terenu, krzaki. O wyborze decyduje Producent, a właściciel ocenia wersje na stronie.

Mapy z góry (1600 × 1600, N u góry, warstwice co 4 st., budynki w skali z `box` modeli):
`img/uklad_A.png`, `img/uklad_B.png`, `img/uklad_C.png` (kopie: `/mnt/project-files/zespol/miasto/R05/uklad/`).
Rysuje je `tools/miasto/uklad_r5.py` (dane wersji) i `tools/miasto/uklad_engine.py` (PIL + numpy).

## 0. Punkt wyjścia

- **Dziś** (`Data/Town/city.luau`): mur 14 wierzchołków, ok. 618 × 620 st., **329 tys. st²** w murach, mapa 800 × 800.
  Uwaga do briefu: „ok. 560 × 560” to mniej więcej obecne miasto, nie cel. Wszystkie trzy wersje mają
  **630–685 tys. st², czyli 1,9–2,1× obecnej powierzchni**, obrys ok. 890–940 st.
- **Otwarty świat** (`docs/zespol/swiat/PLAN.md`, mapa Łąk v3): miasto stoi w środku Łąk, bez portali w bramach.
  Wychodzą z niego 4 drogi i 1 ścieżka. Każda wersja ma bramę dokładnie w ich kierunku:
  - NW **Brama Wąwozu**: główny trakt do Wilczego Wąwozu (Bór, od 20 lvl).
  - E **Brama Kupiecka**: Kupiecki Trakt.
  - S **Brama Młyńska**: Wieś Młyńska i Nadmorski Trakt.
  - W **Brama Wilcza**: Wilcze Wzgórza.
  - SE **Furtka Królicza**: ścieżka na Polanę Królików.

  Na północy są góry (klif Jaskini Mchów), więc każda wersja opiera miasto plecami o skałę.
- **Modele przyjęte** (wymiary z `Data/Town/Models/*.luau` `box`, Blender x × y; obrót o 90° je zamienia):

  | Model | Wymiar |
  |---|---|
  | Kuźnia pod Górą | 96 × 110 |
  | Koszary z Placem Próby | 92 × 140 |
  | Arena | 150 × 150 |
  | Plac Czempionów | 48 × 57 |
  | Karczma | 54 × 51 |
  | Dom Alchemików | 94,5 × 73,5 |
  | Strzelnica z Torem Łowieckim | 102 × 84 |
  | Iglica Maga | 51 × 58 |
  | Krąg Maga | 56 × 56 |
  | Ogród Świtu | 56 × 59 |
  | Lecznica | 60 × 60 |
  | Stół Wojenny | 25 × 19,5 |
  | Plac Czterech Ścieżek | 103 × 117 |
  | Tablica pod Porożem | 33,5 × 16,75 |
  | Krąg Kamieni | 27,5 × 32 |

  **Nowe:**

  | Model | Wymiar |
  |---|---|
  | Sukiennice z gołębnikiem | 34 × 80 |
  | Świątynia | 50 × 80 |
  | Gildia | 36 × 30 |
  | Targowisko | ok. 50–130 × 20–100, zależnie od wersji |
  | Stacja Wozów | 40 × 30 |
  | Kapliczka Niepamięci | 12 × 12 |
  | Skryptorium | 14 × 14 |

  Ratusz ze Skarbcem, młyn, spichlerz, wartownia i domy zostają z generatora.
  Place szkoleniowe klas są częścią modeli: Plac Próby w koszarach, Krąg Maga, Tor Łowiecki w strzelnicy, Ogród Ciszy
  w Ogrodzie Świtu.
- **Zasady wspólne dla wszystkich wersji:**
  - Teren nigdy płaski: każda działka stoi na tarasie albo zboczu.
  - Drogi: główne 18 st., uliczki 10 st., ścieżki 5 st.
  - Domy gęsto, w 1–2 rzędach przy każdej ulicy.
  - Zieleń kępami: sady, ogrody, gaj łowców, skarpy z drzewami.
  - Każde miejsce klasy stoi przy ulicy, nie w zaułku.
  - Za każde zboczenie z drogi jest nagroda: tunel, widok, ścieżka po skale.

## 1. Wersja A: Gród na Wzgórzu (tarasy)

![A](img/uklad_A.png)

**Idea.** Miasto wspina się czterema tarasami: Dolne Miasto z rynkiem (y 4), Taras Świątynny (y 14), Górne Miasto
(y 28) i Wzgórze Iglicy (y 44). Im wyżej, tym ważniej: na dole handel, na górze klasy, a na szczycie Iglica.
Kuźnia stoi na półce skalnej (y 30) pod Skałą Kowadła, a z Górnego Miasta prowadzi do niej krótki Tunel pod Kowadłem.

- **Droga gracza:**
  1. Spawn przy fontannie, obok Stół Wojenny.
  2. Rynek: Tablica, Sukiennice, Targowisko.
  3. Wielkie Schody na Taras Świątynny: świątynia, gildia.
  4. Plac Czterech Ścieżek.
  5. Ulica Górna i tunel.
  6. Kuźnia.

  Trasa ma ok. 760 st., ok. 45 s marszu. Boczne odnogi: Zaułek Zielarzy na zachód (Lecznica, Alchemicy), a na
  wschód karczma, Arena, strzelnica i Brama Kupiecka.
- **Widoki:**
  - **W1 z Bramy Kupieckiej:** Most Kupiecki, karczma, rynek, a nad nimi schodzące tarasy z Iglicą na szczycie
    i dymiącymi kominami Kuźni na tle skały.
  - **W2 ze spawnu:** Wielkie Schody prowadzą wzrok do świątyni i Iglicy.
  - **W3 z Górnego Miasta:** całe dachy, Arena, Łąki aż po horyzont.
  - **W4 z półki Kuźni:** wodospad i rynek z góry.
- **Plusy:**
  - Najczytelniejsza sylwetka: „idź w górę” zawsze znaczy „do klas i Kuźni”.
  - Każdy taras odsłania nowy widok.
  - Najbliżej obecnej logiki generatora (rynek 4, górne 12, zamek 20 dziś), więc najmniej nowego kodu.
  - Najkrótsza trasa spawn → Kuźnia.
- **Minusy:**
  - Dużo schodów i ramp: wierzchowce i telefon wolą szersze rampy, więc każda zmiana poziomu potrzebuje rampy
    obok schodów.
  - Duże płaskie modele (Arena, koszary) zajmują cały taras.
  - Dolne Miasto na płaskim południu grozi monotonią domów.
  - Woda to tylko potok.
  - Tunel jest krótki (ok. 60 st.), więc bardziej „brama w skale” niż przeżycie.
- **Koszt (wspólny z §4 plus):**
  - Nowe płaskowyże i mury oporowe w planie: 4 poziomy, Skała Kowadła jako wzgórze i Tunel pod Kowadłem.
  - Tunel to w terenie pustka albo model łuku. `TownTerrain` tuneli nie zna; najtańszy jest łuk z modelu nad wąwozem.
  - Ok. 4–5 sesji (teren-kompozytor + programista), najtańsza z trzech.

## 2. Wersja B: Miasto Dwóch Brzegów (rzeka, wyspa, mosty)

![B](img/uklad_B.png)

**Idea.** Rzeka Łąk wpada do miasta Wodną Bramą spod gór i rozlewa się w Staw Maga z Iglicą i Kręgiem na Skale Maga.
Potem dzieli miasto na wysoki zachodni brzeg (y 14, z zamkiem y 30, świątynią, gildią i Placem Czterech Ścieżek) i
niski Brzeg Kupiecki (y 3, z rynkiem, karczmą i Areną). Na środku, między dwoma ramionami rzeki, leży Wyspa
z Sukiennicami i Targowiskiem. Pięć mostów (Kupiecki, Królewski, Zamkowy, Młyński, Maga) to pięć osobnych modeli,
zgodnie z PLAN §12 („rzeka z ładnymi mostami”).

- **Droga gracza:**
  1. Spawn na rynku Brzegu Kupieckiego.
  2. Tablica, Ratusz i Skarbiec.
  3. Most Kupiecki na Wyspę: Sukiennice, Targowisko.
  4. Most Królewski na skarpę: świątynia.
  5. Plac Czterech Ścieżek pod zamkiem.
  6. Kuźnia u Wodnej Bramy, z kołem wodnym na rzece (zgodnie z koncepcją Kuźni z KARTY).

  Trasa ma ok. 930 st., ok. 55 s marszu. Do Iglicy prowadzi wąski Most Maga.
- **Widoki:**
  - **W1 z bramy:** ulica do rynku, za nim woda, Wyspa i świątynia na skarpie.
  - **W2 ze spawnu:** Sukiennice na wyspie, a za wodą świątynia odbita w rzece.
  - **W3 z Mostu Zamkowego:** Iglica na skale w stawie, za nią góry i próg Wodnej Bramy.
  - **W4 z Placu Czterech Ścieżek:** rzeka, wyspa i Arena na drugim brzegu.
- **Plusy:**
  - Najbardziej „żywe” i fotogeniczne miasto: odbicia, mosty, łodzie, przystań (Jagna, wędkarstwo).
  - Wyspa z Sukiennicami jest niepowtarzalna.
  - Iglica w stawie to najmocniejszy pojedynczy „wow”.
  - Orientacja jest prosta: „kupcy po tej stronie, klasy za rzeką”.
  - Wysokości są umiarkowane (3 / 14 / 30), więc chodzi się wygodnie, także z telefonu i na wierzchowcu.
  - Generator już ma rzekę i mosty (`terrain.river`, `bridges` kamienne i drewniane), więc koszt jest średni.
- **Minusy:**
  - Mosty to wąskie gardła: przy spawnie trzeba je zrobić szerokie, co najmniej 14 st.
  - Trzeba zmienić mapę Łąk: rzeka w v3 płynie na zachód od miasta, a tu musi przez nie przechodzić. Na etapie planu
    to przesunięcie kreski o ok. 500 st., ale trzeba to uzgodnić z wątkiem `swiat`.
  - Woda w terenie Roblox kosztuje: woksele wody, pływanie, wpadanie do rzeki. Potrzebne są barierki na bulwarach.
  - Pięć mostów to pięć modeli do zrobienia.
  - Miasto jest mniej „pionowe” niż A i C.
- **Koszt:**
  - Nowe w `TownTerrain`: drugie ramię rzeki (wyspa), staw z wyspą skalną, bulwar jako mur oporowy wzdłuż wody.
  - Ok. 5–6 sesji.

## 3. Wersja C: Kotlina pod Skałą (Kuźnia w górze)

![C](img/uklad_C.png)

**Idea.** Miasto leży w misie doliny (rynek y 4, staw y −1), której brzegi (y 22–26) niosą mur. Od północy zamyka je
pionowa Grań Kowadła (100–150 st.), więc tam muru nie ma: jest urwisko. Kuźnia stoi wykuta w skale na półce y 64 nad
całym miastem, a prowadzi do niej Tunel Żaru: rampa w skale z latarniami, ok. 150 st. Obok z grani spada wodospad
Welon nad Świątynią pod Welonem, a potok kaskadami spływa do Stawu Lustro.

- **Droga gracza:**
  1. Spawn przy fontannie, obok Stół Wojenny.
  2. Rynek: Sukiennice, Tablica, Targ nad Wodą.
  3. Schody Stu Stopni (y 4 → 30).
  4. Plac Czterech Ścieżek.
  5. Tunel Żaru.
  6. Kuźnia (y 64).

  Trasa ma ok. 940 st., ok. 55–60 s marszu. Iglica stoi na Igle, osobnej turni połączonej mostkiem; Kozia Perć to
  sekretna ścieżka po skale.
- **Widoki:**
  - **W1 z bramy:** kotlina w dole, staw, rynek, a za nimi ściana grani z żarem Kuźni i wodospadem.
  - **W2 ze spawnu:** schody prowadzą wzrok do Kuźni w skale.
  - **W3 z półki Kuźni:** całe miasto jak na dłoni.
  - **W4 spod świątyni:** wodospad nad dachami.
- **Plusy:**
  - Największe „wow” i najmocniejsza zgodność z otwartym światem (naturalna bariera zamiast muru, przełęcz
    w Bramie Przełęczy).
  - Z każdej bramy widać całe miasto, więc orientacja jest natychmiastowa.
  - Kuźnia pod Górą jest naprawdę „pod górą”.
  - Misa daje krótkie odległości między dzielnicami.
- **Minusy:**
  - Najdroższa technicznie: urwisko 150 st., tunel wewnątrz terenu, półka y 64, wodospad, staw.
    `TownTerrain` nie ma tuneli ani nawisów, a wysoki teren to więcej woksli i dłuższy start serwera.
  - Kowal (priorytet 1) jest daleko w górze: każde ulepszenie to tunel w obie strony. Pomoże skrót, np. winda
    górnicza lub kosz na linie (nagroda za odkrycie).
  - Strome zbocza misy grożą miejscami, na które nie da się wejść.
  - Grań widać zawsze, więc trzeba jej sylwetki (LOD).
- **Koszt:**
  - Nowe w terenie: misa, grań, półka, tunel (pustka w terenie albo model wnętrza tunelu), wodospad (VFX), staw.
  - Ok. 6–8 sesji. Największe ryzyko startu serwera i telefonu.

## 4. Koszt przebudowy (wspólny dla każdej wersji)

| Co | Gdzie | Co trzeba zrobić |
|---|---|---|
| Plan miasta | `docs/miasto/tools/plan.py` (588 linii), `extras.py` (243), `export.py` → `src/shared/Data/Town/city.luau` (5243 linie, generowany) | nowy plan: mur, bramy (bez portali, drogi na Łąki), płaskowyże, ulice, place, mosty, domy, ogrody, mury oporowe; eksport od nowa |
| Teren | `src/shared/Logic/TownTerrain.luau` (388) + test zgodności z Pythonem (`tests/townterrain.spec.luau`) | nowe kształty (B: wyspa, staw; C: misa, grań, półka, tunel); `size` 800 → ok. 1100–1200 (albo miasto jako część Łąk w S1) |
| Miejsca modeli | `src/shared/Data/Town/models.luau` (15 wpisów z `clear` starych działek, ulic i ogrodów) | wszystkie `x`, `z`, `y`, `rot` od nowa, listy `clear` znikają (nowy plan nie stawia nic pod modelami); geometria `Models/*.luau` bez zmian |
| NPC | `Data/Town/city.luau` (npcs), `npcExtra.luau`; `Data/Npcs` czyta `Town.npcSpot` | nowe miejsca według `NPC-MIEJSCA.md` (każdy przy swoim modelu); test ≤ 16 st. od drzwi |
| Questy i samouczek | `Data/QuestPlaces.luau` (`city.temple` x/z, `city.route.guardhouseToTemple` punkty), `Data/Tutorial.luau` (najazd goblinów: x 58 przy straganach), komentarz o schodach w `Data/Quests/Main.luau` | nowe punkty; przeliczyć `lune run tools/quest_budget.luau` tylko, jeśli zmienią się cele (pozycje nie ruszają EXP) |
| Latarnie, szyldy, szkic mapy | `Logic/TownLamps` (+ `tools/town_lamps.luau`), `Logic/TownSigns`, `Logic/TownSketch`, `Logic/TownPlaces`, `Logic/LotPads` | liczą się z planu same; sprawdzić gęstość latarni (co 24 st.) na dłuższych ulicach |
| Inne pozycje w mieście | `Data/WanderingMerchant` (place miasta), `Data/ArenaPit`, `Logic/ChampionSquare`, `Data/Portals` (portale w bramach) | nowe place; portale bram usuwa i tak plan świata (S1/S2) |
| Testy | `tests/town.spec` (plan, chodzenie BFS), `towngen`, `townmodels`, `townplaces`, `townsigns`, `townsketch`, `townterrain` | przejść na nowym planie; BFS dojścia od spawnu do każdego NPC i bramy |
| Wiki i mapa | `npm run data` (mapa miasta, minimapa z `TownSketch`) | odświeżyć po eksporcie |

**Ryzyka wspólne:**
- **Części:** dziś `maxParts` 7600 przy 7056 częściach. Dwa razy większe miasto to ok. 1,6–1,9× domów z
  generatora. Trzeba zmniejszyć domy LOD-em i streamingiem, budować detal domów u klienta (już działa:
  `TownDetailController`) albo zostawić rzadszą zabudowę na obrzeżach (sady, pola w murach).
- **Start serwera:** teren ok. 2× (w C z wysoką granią więcej). Plan B z PLAN §4: teren „wypiekany” w Studio.
- **Kolejność z otwartym światem:** bramy i drogi wychodzą na Łąki, więc obrys i bramy muszą trafić do S1 świata
  (miasto przysunięte do Łąk, jedna prawdziwa brama). Środek miasta może iść równolegle.
- **Domy w PNG to szkic:** rozkład z automatu wzdłuż ulic. Prawdziwy plan robi generator z działkami.

## 5. Porównanie

| | A Gród na Wzgórzu | B Dwa Brzegi | C Kotlina pod Skałą |
|---|---|---|---|
| Powierzchnia w murach | 643 tys. st² (2,0×) | 684 tys. st² (2,1×) | 630 tys. st² (1,9×) |
| Największe „wow” | tarasy i Iglica na szczycie | Iglica w stawie, Wyspa Sukiennic, 5 mostów | grań, wodospad, Kuźnia w skale |
| Spawn → Kuźnia | ok. 760 st. | ok. 930 st. | ok. 940 st. (z tunelem w górę) |
| Wygoda chodzenia | dużo schodów | najlepsza (płasko przy wodzie, 2 poziomy) | strome zbocza, długi tunel |
| Nowe modele poza budynkami | łuk tunelu | 5 mostów, bulwary, przystań | wnętrze tunelu, wodospad, półka |
| Koszt | ok. 4–5 sesji | ok. 5–6 sesji | ok. 6–8 sesji |
| Ryzyko techniczne | niskie | średnie (woda, mapa Łąk) | wysokie (tunel, wysokość, start) |

## 6. Rekomendacja dyrektora świata

**Polecam B, „Miasto Dwóch Brzegów”, z dwoma elementami z innych wersji.**

**Dlaczego B:**
- Daje najwięcej życia i „wow” na metr: woda, odbicia, mosty, Iglica w stawie, Sukiennice na wyspie.
- Zachowuje wygodne chodzenie (dwa poziomy plus zamek), co ma znaczenie przy pierwszej prezentacji na telefonie.
- Najlepiej łączy się z planem świata: rzeka z ładnymi mostami jest już wymaganiem właściciela (PLAN §12), a miasto
  staje się jej najpiękniejszym odcinkiem.
- Kosztuje średnio, bo generator już umie rzekę i mosty.

**Elementy z innych wersji:**
1. **Z C:** grań za północnym murem i próg wodny w Wodnej Bramie (już na szkicu). Kuźnia stoi u stóp skały, z kołem
   wodnym, a Skalna Brama to krótki przejazd w skale. Kuźnia jest blisko (kowal to priorytet 1) i nadal „pod Górą”.
2. **Z A:** zachodni brzeg schodzi tarasami do bulwaru (y 30 zamek → 14 skarpa → 4 bulwar). Każdy most kończy się
   schodami i rampą, więc wysoki brzeg ma też pionowy rytm.

**Warunki, zanim B pójdzie dalej:**
- Wątek `swiat` przesuwa rzekę Łąk tak, by płynęła przez miasto z północy na południe. Na mapie v3 to korekta kreski.
- `dyrektor-tech` sprawdza budżet części dla 2× miasta.
- Na spawnie Most Kupiecki ma co najmniej 18 st. szerokości.

Jeśli Producent woli najmniejsze ryzyko, A jest bezpiecznym wyborem. C zostawiłbym na „drugie miasto” albo posterunek
w górach, bo jego koszt i trasa do kowala są za duże jak na miasto, do którego gracz wraca co kilka minut.
