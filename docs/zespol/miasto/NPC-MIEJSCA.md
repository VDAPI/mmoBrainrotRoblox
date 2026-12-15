# Miasto: miejsca NPC i place szkoleniowe klas (dyrektor-swiat, 2026-12-15)

Właściciel 2026-12-15 (głos): „sensowne miejsca NPC-tów, żeby każdy NPC, na przykład lecznik albo jakiś kapitan był
w fajnym miejscu… lecznik w jakimś medycznym miejscu typu apteka” oraz „brakuje mi placu z tyłu dziedzińca wojownika,
na przykład szkoleniowy. I tak samo w sumie jakieś place szkoleniowe” (dla klas).

Zasada: **każdy NPC ma swoje miejsce, które z 40 studów mówi, kim jest**, zanim gracz przeczyta tabliczkę. Miejsce =
jeden znak widoczny z daleka (sylwetka albo kolor światła) + rama (ściana, wiata, drzewo) + 2–3 propy przy NPC.
Kolory światła klas i paleta: `KARTA.md` (biblia stylu), `docs/wyglad/STYL.md`. Bez krzyży, krwi, ran.

Teren (z `docs/wyglad/mapy/miasto.md`): rynek y 4, górne miasto y 12 (mur oporowy, Wielkie Schody), wzgórze zamkowe
y 20 (klif), wschód i Ristalle y 6. Współrzędne „ok.” to propozycja; działkę wybiera `teren-kompozytor`
(`miasto.uklad`) w generatorze `docs/miasto/tools/` (city.luau jest generowany). Każde przesunięcie NPC musi dalej
przejść `tests/town*.spec.luau` (wolny grunt, dojście od spawnu, ≤ 16 st. od drzwi budynku z `at`).

## 1. NPC: obecne i proponowane miejsca

Priorytet: 1 = gracz widzi w pierwszych minutach / najczęściej używa, 4 = rzadko odwiedzany.

| id | Kim jest | Obecnie | Proponowane miejsce i charakter | Nowa rzecz (`miasto.<id>`) | P |
|---|---|---|---|---|---|
| `captain` | Kapitan Aldric, fabuła główna | (-40, 6) obok spawnu, goły bruk | **Stół Wojenny pod Grotem**: zostaje przy spawnie, ale stoi na kamiennym podeście 3 stopnie wyżej, za stołem z rozłożoną mapą Łąk (kamienie-pionki, sztylet wbity w mapę), nad nim maszt 16 st. ze sztandarem miasta (złoty grot na czerwieni), kosz ognia, dwa stojaki z włóczniami. Pierwsze, co widzi nowy gracz. | `miasto.stol-wojenny`: podest + stół z mapą + wysoki maszt ze sztandarem; z daleka: czerwono-złoty sztandar nad tłumem | 1 |
| `questboard` + `huntmaster` | Tablica zleceń, Łowczy Dalibor | (28, -68) i (40, -64), tablica z generatora | **Tablica pod Porożem**: kryta tablica z daszkiem z gontu, nad nią wielkie poroże łosia i dwa lampiony, obok Dalibora pień do rąbania z toporkiem i stojak ze skórami (bez krwi) i rogiem myśliwskim. | `miasto.tablica`: tablica z daszkiem i porożem; z daleka: poroże na tle nieba | 1 |
| `healer` | Lekarka Mirela, darmowe leczenie, mikstury | (-120, -134) w świątyni, razem z nauczycielem i Milladą | **Lecznica pod Srebrną Lipą** na początku Zaułka Zielarzy (ulica z rynku na zachód do Domu Alchemików), ok. (-120, -20), y 4. Dom szachulcowy, przez dach i podwórze rośnie stara lipa o srebrnych, lekko świecących liściach (znak lecznic: srebrny liść w otwartej dłoni na chorągwi, kolor światła miętowo-biały #BFF5DA). Pod płóciennym zadaszeniem 3 łóżka polowe z kocami, parujący kocioł z ziołami, pęki ziół pod okapem, studnia z kołowrotem, skrzynki z bandażami i fiolkami. Mirela stoi w progu pod lipą. | `miasto.lecznica`: dom + lipa + wiata z łóżkami; z daleka: srebrna korona lipy i miętowe światło w oknach | 1 |
| `auctioneer` | Licytatorka Selma, aukcje i poczta | (-16, -14) przy Sukiennicach | **Podest Licytatorki w Sukiennicach** z mównicą, młotkiem i mosiężnym dzwonem; na dachu Sukiennic **gołębnik poczty** z krążącymi gołębiami, pod arkadą ściana przegródek na listy. | `miasto.golebnik`: gołębnik + mównica z dzwonem; z daleka: wieżyczka gołębnika i ptaki | 2 |
| `merchant`, `backpacker`, `barber`, `fishwife` | Bogdan, Hilda, cyrulik Bazyli, Jagna | przed straganami (6–76, 24) | Zostają. Każdy stragan dostaje wielki szyld-rzeźbę nad daszkiem: sakiewka ze złotem (Bogdan), ogromny plecak (Hilda), nożyce i lustro (Bazyli), srebrna ryba na haku (Jagna). | `miasto.szyldy`: 4 szyldy straganów; z daleka: kształt mówi, co sprzedają | 2 |
| `banker` | Depozytariusz Wincenty, depozyt konta | (56, -72) przed ratuszem | **Skarbiec pod Ratuszem**: zejście 6 stopni w dół pod łuk w cokole ratusza, na końcu wielkie okrągłe drzwi skarbca z mosiądzu (koło z zębami, uchylone), po bokach dwa kamienne posągi strażników z kluczami zamiast mieczy, złote światło z wnętrza. Wincenty stoi na pierwszym spocznik schodów. | `miasto.skarbiec`: portal w cokole + okrągłe drzwi + 2 posągi; z daleka: złoty blask z dziury w ziemi pod zegarem | 2 |
| `blacksmith` | Kowal Dorgan, ulepszanie | (-160, 32) przed kuźnią | **Wielka Kuźnia, kowadło z runami** pod środkowym kominem (KARTA). | część `miasto.wielka-kuznia` | 1 |
| `weaponsmith` | Mistrz Broni Brannoc, broń | (-174, 32) | Wielka Kuźnia, stanowisko z szlifierką na pedał i ścianą mieczy. | część `miasto.wielka-kuznia` | 2 |
| `armorer` | Płatnerka Hedda, zbroje | (-152, 24) | Wielka Kuźnia, rząd manekinów w zbroi, stół z nitami. | część `miasto.wielka-kuznia` | 2 |
| `jeweler` | Jubiler Orsino, biżuteria | (-166, 23) | **Antresola nad kuźnią**: mały warsztat za szkłem (lupy, sejf, fioletowa lampa), z dala od żaru; schody z hali. Jedyne zimne światło w ciepłej kuźni. | część `miasto.wielka-kuznia` (stanowisko 4) | 3 |
| `fence` | Bertold Handlarz, skup i odkup | (-126, 33) przed zbrojownią | **Lombard pod Krzywą Wagą** w bocznej przybudówce Kuźni: szyld z przekrzywioną wagą, skrzynie używanego sprzętu, wózek z łupem, tablica z kredą („gdzie kupić sprzęt?” prowadzi do kupców klas). | `miasto.lombard`: przybudówka + szyld z wagą | 4 |
| `alchemist` | Alchemiczka Ysolde, błogosławieństwa | (-200, 22) przed apteką | **Dom Alchemików**, stanowisko Ysolde: ołtarzyk z rzędami świec i flakonów błogosławieństw, złote światło. | `miasto.dom-alchemikow` (w KARCIE, czeka na A/B/C) | 2 |
| `alchemist_distiller` | Fabian Destylator, mikstury, eliksiry, oleje | (-192, 24) tymczasowo | Dom Alchemików: miedziany alembik przez dwa piętra, z rury nad dachem bucha zielona para (znak domu z daleka). | jw. | 2 |
| `alchemist_transmuter` | Orvel, Mistrz Przemian | (-208, 24) tymczasowo | Dom Alchemików: krąg transmutacji w posadzce, nad nim unosi się obracający kamień, kolor światła turkus. | jw. | 2 |
| `teacher` | Mistrz Eldwin, zwoje zapomnienia ścieżek | (-100, -134) w świątyni | **Skryptorium Klepsydry** przy Placu Czterech Ścieżek (§2), ok. (-165, -160), y 12: wąska kamienna wieżyczka z regałami zwojów, na szczycie wielka klepsydra, w której piasek płynie **w górę** (zapomnienie = cofnięcie ścieżki). Eldwin przy pulpicie z otwartą księgą. Logika: gracz zmienia ścieżkę zaraz obok miejsc klas. | `miasto.skryptorium`: wieżyczka + klepsydra; z daleka: klepsydra ze świecącym piaskiem | 3 |
| `guildmaster` | Mistrz Gildii Varek | (-150, -122) przed gildią | **Dziedziniec Chorągwi** przed Halą Gildii: ściana z 8 masztami na chorągwie (później herby prawdziwych gildii graczy), misa ognia, długi stół z ławami. | `miasto.choragwie`: ściana masztów + stół; z daleka: las kolorowych chorągwi | 3 |
| `vendor_warrior` | Radwan Płatnerz, sprzęt Wojownika | (-210, -205) przy donżonie | Dziedziniec Żelaznej Przysięgi, pod posągiem klęczącego rycerza, przy stojakach z bronią. | część `miasto.koszary` | 2 |
| `vendor_mage` | Magister Orsolya | (-246, -168) przy wieży | Iglica Maga, przy stawie z lampionami, pod unoszącym się dołem iglicy. | część `miasto.iglica-maga` | 2 |
| `vendor_cleric` | Siostra Milada | (-110, -130) w świątyni | Ogród Świtu, przy sadzawce uzdrowień pod złotym pierścieniem. | część `miasto.sanktuarium` | 2 |
| `vendor_hunter` | Mestwin Myśliwy | (262, 21) przy loży | Gniazdo Sokolników, u stóp prastarego drzewa, przy schodach na platformę. | część `miasto.strzelnica` | 2 |
| `guard1`, `guard2` | Straż miejska (dekoracja) | (270, ±16) w bramie wschodniej | Zostają, w nowej bramie (`miasto.mur-brama`). | – | – |
| `portalmaster` | Teodor, kamienie teleportu | (250, -5) przy bramie wschodniej | **Krąg Kamieni Drogi**: pierścień 6 stojących kamieni z niebieskimi runami, w środku płaski kamień z wiecznie świecącym błękitnym znakiem (#7FB8FF). Teodor w środku. Pierwszy widok przy wejściu z Łąk. | `miasto.krag-kamieni`; z daleka: niebieskie runy w półmroku | 2 |
| `oblivion_monk` | Ignacy, Mnich Niepamięci | (240, 10) naprzeciw Teodora | **Kapliczka Niepamięci**: mała kamienna kapliczka z posągiem, którego twarz zakrywa całun, wokół zgaszone świece i niska mgła przy ziemi. Ciche, chłodne miejsce naprzeciw jasnego kręgu. | `miasto.kapliczka-niepamieci` | 3 |
| `stablemaster` | Zoran Koniuszy, wierzchowce, wozy (PLAN świata) | (243, 23) przy stajni | **Stajnia i Stacja Wozów**: wiata z dwoma wozami, słup z drogowskazami do posterunków (`swiat/PLAN.md`), koryto, siano. | `miasto.stacja-wozow` | 3 |
| `sergeant` | Sierżant Dobrosław | (256, -33) przy wartowni | Zostaje przy wartowni: kosz ognia, ławka strażników, tarcze na ścianie. | – | 4 |
| `innkeeper` | Wacław Karczmarz | (152, -17) przed karczmą | **Za szynkwasem w środku karczmy** (wnętrze w KARCIE); szyld z kuflem nad drzwiami. Przeniesienie do środka sprawdzić z testem dojścia. | część `miasto.karczma` | 2 |
| `arenamaster` | Mistrz Areny | (204, -96) przed Ristalle | Zostaje; przy nim tablica wyników na sztalugach i dwa skrzyżowane kopie z proporcami. | – (props z generatora) | 3 |
| `brother_anzelm` | Brat Anzelm, kronikarz | (-124, -141) przy świątyni | Zostaje przy świątyni, przy drzwiach archiwum (pulpit, sterta kronik). | – | 4 |
| `granary_keeper`, `miller_widow` | Kazimir, Ludmiła | spichlerz, młyn | Zostają; dobre miejsca. | – | 4 |

## 2. Plac Czterech Ścieżek (węzeł górnego miasta)

Na szczycie Wielkich Schodów, ok. (-160, -160), y 12, między świątynią, gildią, donżonem i Iglicą: okrągły plac
z fontanną, na której 4 posągi (rycerz, łuczniczka, mag, kapłanka) stoją plecami do siebie i każdy wskazuje ręką
swoje miejsce klasy (Łowczyni na wschód, przez całe miasto, ku drzewu Gniazda). Z placu widać naraz Iglicę Maga,
posąg rycerza nad koszarami i złoty pierścień Ogrodu Świtu. Na brzegu Skryptorium Eldwina. `miasto.plac-sciezek`.

## 3. Place szkoleniowe klas

| Klasa | Plac | Gdzie | Co na nim | Osobna rzecz? |
|---|---|---|---|---|
| Wojownik | **Plac Próby** za Dziedzińcem Żelaznej Przysięgi | taras ok. (-235, -262), y 16, między klifem zamkowym a murem; z dziedzińca schody w dół, a od strony górnego miasta **Przejście Przysięgi**: tunel w skale pod wzgórzem zamkowym (łuk z pochodniami, na końcu jasny plac) | piaskowy krąg pojedynków z kamiennym obrzeżem, 2 kręcące się kukły-kwintany na słupie, rząd 4 manekinów ze słomy w starych hełmach, równoważnia z belek nad rowem, stojaki z drewnianymi mieczami, tarcze z herbami na palisadzie, 2 kosze ognia, chorągwie czerwień + żelazo; 3–4 ćwiczący rekruci jako dekoracja (bez dialogu, jak straż) | tak: `miasto.plac-proby` (tunel robi teren-kompozytor) |
| Łowca | **Tor Łowiecki** pod Gniazdem Sokolników | przy strzelnicy, ok. (255, 75), na zboczu za stajnią (uwaga: obszar strzelnicy z KARTY nachodzi na stajnię (236, 40), do ustalenia w `miasto.uklad`) | do tarcz ze słomy dochodzą: drewniane sylwetki dzika, jelenia i wilka na ramach, tarcze na 3 wysokościach w górę zbocza, tarcza-wahadło na łańcuchu, kładka linowa z platformą strzelecką w koronie drzewa, żerdzie z piórami sokołów | nie: część `miasto.strzelnica` v3 |
| Mag | **Krąg Ćwiczebny Iglicy** | obok stawu Iglicy, ok. (-270, -150), y 12, przy zachodnim murze | okrągła platforma z fioletowym kręgiem runicznym w posadzce, 3 kamienne kukły-golemy z runą na piersi i kryształem w miejscu głowy (okopcone, jedna w połowie zamrożona), unoszące się kule-cele, osmalone ślady na bruku, pulpit z otwartą księgą zaklęć | tak: `miasto.krag-maga` (Iglica już na granicy budżetu) |
| Kapłan | **Ogród Ciszy** w Ogrodzie Świtu | wschodnia część ogrodu, ok. (-75, -176), y 12, z widokiem na cmentarz niżej | labirynt modlitewny wyłożony jasnym kamieniem w trawie (piękny z tarasu i z góry), w środku kamień światła, który jaśnieje; 8 klęczników wokół sadzawki, 3 łuki z dzwonkami, słomiane kukły z białymi szarfami do ćwiczenia leczenia i tarcz (bez ran) | nie: część `miasto.sanktuarium` (mały zestaw propów, jeśli budżet nie wystarczy) |

## 4. Ścieżka gracza

1. **Spawn (-30, -4)**: przed nim fontanna „Pani z Cierniem”, Wielkie Schody, Iglica Ciernia; po lewej czerwono-złoty
   sztandar **Stołu Wojennego** i Kapitan Aldric (pierwszy quest).
2. **Rynek**: Tablica pod Porożem i Łowczy, Sukiennice z gołębnikiem, stragany z szyldami; zegar ratusza, a pod nim
   złoty blask Skarbca.
3. **Zaułek Zielarzy na zachód**: srebrna lipa **Lecznicy** widoczna już ze spawnu, dalej zielona para Domu Alchemików
   i trzy kominy Wielkiej Kuźni z Lombardem.
4. **Wielkie Schody w górę**: Plac Czterech Ścieżek, posągi wskazują klasy; Skryptorium, Dziedziniec Chorągwi.
5. **Miejsce swojej klasy**: Ogród Świtu i Ogród Ciszy, Iglica i Krąg Ćwiczebny, Dziedziniec Przysięgi i tunel pod
   skałą na Plac Próby; Łowca schodzi przez rynek na wschód.
6. **Ulica Kupiecka na wschód**: karczma, Ristalle, Gniazdo Sokolników z Torem Łowieckim, Stacja Wozów, Krąg Kamieni
   Drogi i Kapliczka Niepamięci przy bramie na Łąki.

Nagroda za zboczenie z drogi: tunel pod klifem (Przejście Przysięgi), taras Ogrodu Ciszy z widokiem na labirynt,
antresola jubilera, gołębnik na dachu Sukiennic (schody z arkady, widok na rynek).

## 5. Nowe rzeczy do modelowania (kolejność)

1. `miasto.lecznica`: dom z lipą o srebrnych liściach, wiata z łóżkami polowymi, kocioł, studnia.
2. `miasto.stol-wojenny`: podest Kapitana ze stołem z mapą i wysokim sztandarem miasta.
3. `miasto.plac-proby`: plac szkoleniowy Wojownika za koszarami (krąg, kwintany, manekiny, równoważnia) + wylot tunelu.
4. `miasto.krag-maga`: platforma z kręgiem runicznym i kamiennymi golemami-kukłami przy Iglicy.
5. `miasto.tablica`: kryta tablica zleceń z porożem łosia i lampionami.
6. `miasto.krag-kamieni`: krąg stojących kamieni z niebieskimi runami dla Mistrza Portali przy bramie.
7. `miasto.skarbiec`: zejście pod ratusz z okrągłymi drzwiami skarbca i posągami strażników z kluczami.
8. `miasto.plac-sciezek`: plac z fontanną czterech posągów klas wskazujących ich miejsca.
9. `miasto.golebnik`: gołębnik poczty na dachu Sukiennic i mównica licytatorki z dzwonem.
10. `miasto.szyldy`: 4 rzeźbione szyldy straganów (sakiewka, plecak, nożyce, ryba).
11. `miasto.skryptorium`: wieżyczka zwojów z klepsydrą, w której piasek płynie w górę.
12. `miasto.choragwie`: ściana masztów z chorągwiami gildii i stół z ławami.
13. `miasto.stacja-wozow`: wiata z wozami i słup drogowskazów do posterunków.
14. `miasto.kapliczka-niepamieci`: kapliczka z posągiem w całunie, zgaszonymi świecami i mgłą.
15. `miasto.lombard`: przybudówka Kuźni z szyldem krzywej wagi i skrzyniami.

Rozszerzenia istniejących rzeczy (bez nowego id): `miasto.strzelnica` v3 + Tor Łowiecki, `miasto.sanktuarium` +
Ogród Ciszy, `miasto.wielka-kuznia` + antresola jubilera, `miasto.karczma` + Wacław za szynkwasem.

## 6. Dla pisarza i programisty
- Nazwy miejsc (Lecznica pod Srebrną Lipą, Plac Próby, Przejście Przysięgi, Krąg Ćwiczebny, Ogród Ciszy, Tor Łowiecki,
  Plac Czterech Ścieżek, Skryptorium Klepsydry, Skarbiec, Krąg Kamieni Drogi, Kapliczka Niepamięci) idą do `Locale`
  (pl, en), gdy miejsce trafi do gry (np. tabliczki, mapa).
- Niespójność do poprawy: bankier pl „Depozytariusz Wincenty”, en „Keeper Stoyan” (`Localization/*.luau` 1473);
  `docs/FABULA.md` mówi „Wincenty”.
- Przeniesienia NPC (healer, teacher, innkeeper do środka) zmieniają `npcs` / `npcExtra` i muszą przejść
  `tests/town*.spec.luau`; Mirela opuszcza świątynię, więc linie dialogów o „świątyni” sprawdzić grepem.
