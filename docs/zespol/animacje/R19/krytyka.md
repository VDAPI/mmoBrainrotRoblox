# Krytyka rundy 19 (niezależna, 2026-12-23)

Rubryka KARTY: 1 czytelność z kamery gracza, 2 charakter i biblia, 3 wykonanie, 4 budżet, 5 funkcja. Próg: średnia ≥ 4 i nic < 3. Skala jak w R02–R18.
„Widać” = klatki i mp4. „Pomiar” = `dump.luau` (60 kl./s) + `kin.py`. „Przypuszczenie” = nie widać na filmie.
„Ekran” = 0,87·x + 0,5·z (ujemne = w lewo). „Zasięg sprawdzony” = solver trafia w punkt; przy błędzie ponad 0,1 studa podany jest błąd.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| stormArrow v1a „piorunochron” | 4 | 4 | 4 | 5 | 5 | **4,4** | NA STRONĘ, lepsza |
| stormArrow v1b „oko burzy” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |
| wheelOfFortune v1a „wielkie koło” | 5 | 4 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| wheelOfFortune v1b „kierat” | 3 | 4 | 4 | 5 | 4 | **4,0** | NA STRONĘ na granicy |
| titansWrath v1a „trzy gromy” | 4 | 5 | 4 | 5 | 4 | **4,4** | NA STRONĘ |
| titansWrath v1b „młyn” | 5 | 5 | 4 | 5 | 4 | **4,6** | NA STRONĘ, lepsza |
| glacialSpike v1a „oszczepnik” | 5 | 4 | 4 | 5 | 5 | **4,6** | NA STRONĘ, lepsza |
| glacialSpike v1b „sopel spod ziemi” | 4 | 4 | 4 | 5 | 4 | **4,2** | NA STRONĘ |

## Uwagi i szlif
**stormArrow v1a.** Łuk w niebo jedną ręką, ugięcie od pioruna, potem długi wypad: historia czytelna zza pleców od razu, najmocniejsza w klasie. Kusza też. Sam wypad powtarza `piercingArrow` v1a, z kuszą prawie dokładnie; ratuje go początek z bronią w niebie. Szlif:
1. 0,50–0,58 s, łuk: dłoń cięciwy przy uchu, łuk na wysokości pasa. Linia dłoń–dłoń schodzi o 34° w dół (pomiar, widać z boku), choć sam łuk celuje poziomo. Prawa dłoń (0,25; 1,13; −0,10) → ok. (0,6; 0,6; 0,3) (ekran 0,17 → 0,67; linia −17°; zasięg z błędem 0,22). Łokieć w tył, nie w górę.
2. 0,63–0,75 s, kusza: po strzale postać stoi jak zamrożona w pozie `piercingArrow`. Kopnięcie wyraźnie większe: dziób z 18° na ok. 30°, klatka w tył (niesprawdzone).

**stormArrow v1b.** Obrót z łukiem po spirali czytelny, nagłe zatrzymanie dobre, odrzut ciała w tył inny niż wszystko w klasie. W strzale zza pleców dominują szerokie biodra („siad na stołku”), a łuk jest blisko ciała. Szlif:
1. 0,52–0,58 s: lewa dłoń (−0,35; 0,0; −1,80) → (−0,6; 0,4; −1,6) (ekran −1,20 → −1,32, zasięg sprawdzony, łuk nadal poziomo w cel). Linia strzały z −17° na −10°.
2. 0,52–0,58 s: biodra o ok. 0,15 studa wyżej, prawa stopa dalej w tył zamiast w bok; wtedy to zaparcie, nie przysiad (niesprawdzone).
3. 0,31 s: ciało na dwie klatki zwęża się do kreski, a łuk chowa się za głową. Lewa dłoń ok. 0,3 dalej od głowy.

**wheelOfFortune v1a.** Dłonie na obręczy, ciężar wisi, koło puszcza, przekątna od ręki z buławą do drugiej dłoni. Bez efektu widać, że kręci wielkim kołem. Sylwetka wolna w klasie. Szlif:
1. 0,50 s, kostur: leży poziomo nad głową, a nie idzie po obręczy (widać). Do przyjęcia, ale buława opowiada to lepiej; osobny klucz dla kostura tylko jeśli będzie wariant.
2. 0,14–0,33 s, kostur: dolny koniec ok. 0,2–0,3 studa w ziemi (pomiar i widać z przodu). Prawa dłoń ok. 0,25 wyżej.
3. 0,31 s, buława: głowica chowa się przy barku i głowie. Obrót broni z −60° na ok. −80°, żeby wystawała w prawo (niesprawdzone).

**wheelOfFortune v1b.** Napieranie całym ciałem i skos od pięty do dłoni są ładne. Ale czyta się „pcha ciężki wóz w prawo”, nie „kręci kołem”: w trafieniu Kapłan stoi bokiem do celu (obrót 76° w prawo), a efekt koła kręci się nad głową. Szlif:
1. 0,50 s, kostur: głowica cofa się do głowy, z kija zostaje kawałek (widać; głowica 33° w górę i w tył). To główna słabość wersji. Potrzebny osobny klucz z kosturem bliżej pionu; pion w tej pozie jest poza zasięgiem (błąd 0,35–0,7), więc dłoń musi zejść niżej, ok. y 0,6.
2. 0,38–0,66 s: koło musi być widać w rękach. Po puszczeniu dłonie jadą dalej po szerokim, poziomym łuku przed ciałem (lewa aż na lewą stronę ekranu), zamiast od razu opadać.
3. 0,50 s: lewa dłoń chowa się pod prawą ręką. (2,28; 0,17; −0,24) → (1,9; 0,0; −0,9) (ekran 1,86 → 1,20, zasięg sprawdzony).

**titansWrath v1a.** Tupnięcie w prawo, skok w lewo, najwyższy skok na wprost: narastanie wysokości jest prawdziwe (pomiar: 0 / 0,75 / 2,35 studa) i widoczne. Wada: finał jest w kadrze najsłabszą pozą serii. Miecz idzie w głąb i skraca się, sztych na ekranie −3,87 wobec −4,94 w drugim ciosie. Szlif:
1. 1,20–1,42 s: ostrze z obrotu 15° na 38–45° w lewo. Sztych −3,87 → −4,74 do −4,94 (solver: błąd 0,17–0,23 studa, 6–8°). Obie dłonie zostają na rękojeści.
2. 0,73–0,75 s: ostrze i lewa ręka ocierają się o klatkę (pomiar ok. 0,16 i 0,42; na filmie zasłonięte). Dłonie ok. 0,2 dalej do przodu.
3. 0,55–0,58 s: miecz ustawia się krawędzią do kamery i znika na 2 klatki. Obrócić ostrze o ok. 20° w zamachu.

**titansWrath v1b.** Miecz się nie zatrzymuje, ciosy lewy i prawy biorą się z jednego koła, obrót w powietrzu porywa ciało. Finał zza pleców jest najlepszą klatką rundy: jedna linia od tylnej stopy do sztychu (ekran −5,45). Stopy stoją przez dwa ciosy. Obrót jest krewny `bladeWhirl`, finał nie. Szlif:
1. 0,30 i 0,75 s: dwa pierwsze ciosy są lustrzane i tej samej wielkości. Pierwszy zmniejszyć: 0,30 s biodra z −0,50 na ok. −0,3, talia prostsza; drugi zostaje. Wtedy seria rośnie od początku (niesprawdzone).
2. 0,17–0,25 s: ostrze krawędzią do kamery, zamach prawie niewidoczny. Obrócić płazem do kamery o ok. 20–30°.
3. 0,38 s: ostrze przechodzi przez lewe udo i kolano na ok. 0,12–0,15 (pomiar uproszczoną bryłą). Dłonie ok. 0,15 dalej w lewo.

**glacialSpike v1a.** Skupienie to od pierwszej chwili oszczepnik: broń nad barkiem, lewa ręka jako celownik, ciężar z tyłu. Rzut (kolumny 1,50–1,60) ma biodra, rękę i odrywaną tylną stopę. Kij i różdżka czytelne; różdżka w rzucie nawet lepiej. Pętla nie drży, ale jest martwa: ruch broni 0,8°, dłoni 0,03 studa przez całe skupienie. Szlif:
1. **Przy wdrożeniu:** pętla 0,08 s nie pozwala na oddech. Dłuższa pętla (np. 0,18–0,80 s, już w `INTEGRACJA.md`) z odchyleniem 3–4° i lewą dłonią 0,1 studa da życie. Bez tego zostawić tak, jak jest.
2. 0,285–0,325 s: pocisk wylatuje w 0,26 s (z notatki), ręka dobiega ok. 0,065 s później. Przyspieszyć: klucz rzutu na ok. 0,30 s, żeby oko połączyło rzut z pociskiem.
3. 0,325–0,40 s, kij: drzewce przechodzi zza głowy i środek znika (widać). Prawa dłoń ok. 0,2 w prawo.

**glacialSpike v1b.** Klęk i zryw z dołu w górę: kontrast jest, całe ciało pracuje. Klęk z drzewcem przy prawym biodrze jest jednak bliski `iceShard` v1a z tej samej puli, a sam klęk `frostNova` v1a. Przez całe skupienie zza pleców widać tylko tylny koniec kija; głowica chowa się za tułowiem, różdżka prawie cała. Szlif:
1. 0,18–0,26 s, kij: prawa dłoń (1,13; −0,49; 0,76) → (1,7; −0,2; 0,7) (ekran 1,37 → 1,83, zasięg z błędem 0,16); broń odchodzi od pleców.
2. 0,33–0,41 s, różdżka: celuje 36–41° w niebo, nad celem. W 0,33 s dłoń ok. (0,55; 0,7; −2,05), broń ok. 18° (zasięg z błędem 0,2). Dopiero w 0,41 s wyżej.
3. **Przy wdrożeniu:** `launch = "both"` to środek między dłońmi, czyli tu okolice kolan i brzucha (pomiar ok. (0,1; −0,3; −0,3)). Puścić z końca broni (`"weapon"`). W v1a środek wypada przy piersi i może zostać, choć koniec broni jest lepszy.

## Różnice a i b, gesty
Każda para różni się pomysłem i sylwetką: broń w niebo / obrót, koło pionowe / poziome, skoki / młyn, rzut z góry / zryw z klęku.
Kapłan: żadnego gestu religijnego, złożonych dłoni ani pozy krzyża. W v1a ręce są na przekątnej, nie w poziomie.

## Budżet i czego nie sprawdzono
`dump.luau` przyjął czasy zdarzeń. Testów repo nie uruchamiano. Stopy stoją; pojedyncze zagłębienia czubka stopy do 0,35 studa przy odrywaniu nogi (glacialSpike 0,07 i 1,67 s, stormArrow 0,03 s; pomiar, na filmie nie rażą).
Wariantu czterech fal titansWrath, biegu (`run`) i efektów na ocenianych filmach nie ma. Wersje z obrotem (stormArrow b, titansWrath b) kończą na 360° i 720°: powrót sprawdzić w Studio (już w `INTEGRACJA.md`). Przenikanie liczone uproszczonymi bryłami. Współrzędne to punkt startu do solvera.
