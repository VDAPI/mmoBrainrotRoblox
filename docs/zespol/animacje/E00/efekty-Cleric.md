# Efekty umiejętności: Kapłan (E00, 2026-12-23)
Audyt z kodu (`Data/SkillVfx`, `Vfx/SgCleric`, `Data/SgVfxCleric`, `Data/SkillKeys`, `VfxController`, `Offense.luau`), bez oglądania w Studio. 25 aktywnych umiejętności.

**Zapis.** Czasy od startu rzucenia; `h` = `hit` / `release` ruchu. Ocena w kolejności rubryki: pomysł / zapowiedź i uwolnienie / siła uderzenia / czytelność / zgodność z ruchem /
styl / oszczędność. Koszt = szczyt całego uderzenia: E emitery, W wiązki, Ś światła, O obrazy na ziemi (limit 16/8/3/4 oraz W+O ≤ 10). Wstęga z `beams = n` liczy 2n wiązek, z
`coreOnly` n. „Niska” = co zostaje na telefonie i niskiej grafice. Liczb gry nie ruszamy.

## Wnioski dla całej klasy
1. **Jeden zestaw na wszystko.** `runeCleric` (słońce w kole) leży w 13 umiejętnościach, pionowy słup `beamHoly` z góry w 5 (plus ratunek anioła), śrubowa wstęga w 6, a prawie każde uderzenie zaczyna wspólny
   `sgcFlare` / `sgcBloom` / `sgcSunFlash`. Nowa zasada: runa tylko w **Piętnie** (na ciele) i **Sanktuarium** (podłoga); gładki słup z nieba nigdzie; pióra tylko w **Aniele Stróżu** i jego ratunku. Wspólne rdzenie i
   ogony znikają z list `impact`: każda umiejętność ma własny błysk o kształcie swojego obrazu.
2. **Efekty nie widziały nowych ruchów.** Tabela `HANDS` w `SgCleric` zna tylko heal, purify, renew, miracle; reszta zbiera moc na końcu broni. Poprawka:
   `rebuke, holyChains, guardianAngel, divineIntervention, miracle = "l"`, `purify, resurrection = "both"`; shieldOfFaith: z końca broni do lewej dłoni w 0,09–0,20 s; prayer: dwie osobne dłonie, nie ich środek (dziś świeci brzuch).
3. **Krzyż w Sądzie.** Miecz ostrzem w dół z prostym jelcem (klinga 5, jelec 3, rękojeść 1,4 studa) to wprost świecący krzyż łaciński. Łamie zakaz symboli religijnych, do zmiany w pierwszej kolejności.
   Aureole nad głową (heal, guardianAngel) też usuwamy. Tekstura `star` ma cztery długie ramiona: używać do 0,5 studa i w obrocie, większe błyski robi `hitStar` albo `rays`.
4. **`coreDelay` nie działa na `sgc*`.** Opóźnia zatrzymanie, dźwięk i wspólny błysk, ale nie `sgcFlare` / `sgcEmbers` (lista `CORE` zna tylko `impactFlash`, `burst`) ani wstrząs (czeka tylko na `landDelay`).
   Najprościej: własny rdzeń w kawałku z `SgKit.after`, a w `VfxController` jedna linia: wstrząs czeka `landDelay + coreDelay`.
5. **Młot Niebios spada w 1,00 s, nie w 0,50.** Serwer wysyła zdarzenie w `hit` (0,50) z `d = 0,5`, więc młot bije pół sekundy po buławie. Nagłówek ruchu zakłada, że spadają razem. Czasu trafienia nie ruszamy, projekt robi z tego dwa uderzenia kowala.
6. **Dwie palety w klasie.** Pula buławy: ciężkie, ciemne złoto (245,168,48) i bursztyn (255,170,60), iskry, pęknięcia. Pula berła: blade złoto (255,244,214) i (255,211,107), światło miękkie. Leczenie: zieleń (124,242,154) ze złotym
   brzegiem, nie sama zieleń. Fortuna: mosiądz (232,194,90). Biel tylko 1–2 klatki, jasność ≤ 1,4, szerokie warstwy `LightEmission` 0,5.
7. **Reakcja.** Obrażenia już dają odchylenie wroga. Dokładamy zatrzymanie: zwykłe 0,05, mocne 0,07, popisowe 0,10 s. Sojusznik „reaguje” światłem na własnym ciele: rozjaśnienie od środka, nie kula przed twarzą.
8. **Potrzebne małe klocki w `SgKit`:** (a) `disc` z `roll`: dziś `spin` kręci stojącym obrazem wokół pionu, a obraz widać z jednej strony; (b) `point(model, "foot")`: dolny koniec kostura = `grip − (tip − grip)`, bo Sanktuarium i Światłość biją stopą
   kostura, a `tip` to głowica; (c) łańcuch: `ring` co stały odstęp na wiązce. Bez tego projekty działają w wersji z wiązek.

# Pula buławy i cepa

## holyStrike
**Zwykła** (3 s). Ocena dziś: 2/3/3/3/1/4/4, średnia **2,9**. Złota smuga z gwiazdkami jak u wojownika; pomysł „cios światłem” bez własnego kształtu.
**Nie pasuje:** łuk biegnie z prawej góry w lewy dół, a nowy ruch to wahadło **od dołu w górę**; po ciosie buława stoi w górze jak pochodnia i nic na niej nie świeci. `trail = true` dokłada wspólną smugę broni.
**Obraz:** buława od dołu bije we wroga jak w dzwon i widać sam ton: stojące kręgi światła.
1. Zapowiedź 0–0,25: głowica żarzy się od dołu łuku (0,10), iskry ciągną się za nią przy ziemi; 0,20–0,25 gaśnie do połowy.
2. Uwolnienie `h`: biały rdzeń 1,8 studa przez 0,05 s w punkcie styku.
3. Droga: jeden sierp (`ribbon`, `beams = 2`, `pre` 0,08) z dołu po prawej przez cel w górę, promień 3,2, szerokość 0,7, życie 0,16 s, ciemne złoto z bladym brzegiem.
4. Uderzenie: dwa **stojące kręgi tonu** (`ring` jako cząstka) 1 → 5 i 1 → 7,5 studa, `h` i `h`+0,07, po 0,22 s; 14 iskier w górę za ciosem. Zatrzymanie 0,05 s, wstrząs 0,10.
5. Ślad: głowica dopala się jak pochodnia do 0,45 (1 emiter na broni); kilka iskier opada 0,6 s.
6. Dźwięk: krótki, niski dzwon dłoniowy, wysokość ±6 %, ogon 0,4 s. Bez grzmotu.
Koszt: E5 W4 Ś1 O0. Niska: sierp + jeden krąg.

## consecrate
**Mocna** (10 s, 4 fale co 0,5 s, promień 6). Ocena dziś: 2/3/2/3/3/4/4, średnia **3,0**. Obracająca się runa i mgła; fale to ledwie widoczne pyłki, więc nie czuć czterech ciosów.
**Nie pasuje:** ruch **tupie** pieczęć prawą stopą i wali buławą obok (0,25), drugi tupot w 0,75 (fala 2). Efekt wyrasta spod środka postaci bez uderzenia i nie rozróżnia fal.
**Obraz:** stopa wybija w ziemi pieczęć, a z jej pęknięć cztery razy bucha złote światło.
1. Zapowiedź 0–0,25: przy uniesionym kolanie światło zbiega się **po ziemi do punktu pod stopą** (cienkie smugi z promienia 4), nie do broni.
2. Uwolnienie `h`: ciemny ułamek (smugi giną 0,03 s przed), potem błysk 2,5 studa przy samej ziemi.
3. Droga: pęknięcia światła biegną od stopy do prawdziwego promienia w 0,18 s.
4. Uderzenie: **świecące pęknięcia** (`cracks` jako obraz `disc`) r = promień, ciemne złoto; krąg na krawędzi. Każda fala: 8 krótkich języków światła wysokości 1,5 → 2,5 studa z pęknięć (jeden emiter, `parallel`),
   krąg od środka do krawędzi w 0,2 s, fala 2 mocniejsza (drugi tupot), ostatnia najjaśniejsza. Wstrząs 0,15 / 0,08 / 0,08 / 0,15; zatrzymanie tylko fala 1.
5. Ślad: pęknięcia stygną ze złota w bursztyn i gasną 0,8 s po ostatniej fali.
6. Dźwięk: tupot w kamień, przy falach niskie uderzenia dzwonu coraz wyżej.
Koszt: E6 W0 Ś1 O3. Niska: pęknięcia i krąg krawędzi. Uwaga: `cracks` to tekstura znaku na ziemi, sprawdzić świecenie w Studio (zapas: `rays` zamiast pęknięć).

## holyChains
**Mocna** (12 s, cel do 15 st.). Ocena dziś: 4/3/3/3/2/4/3, średnia **3,1**. Cztery sznury koralików z ziemi: dobry pomysł, ale nitki 0,35 studa giną z kamery, a Kapłan nie jest z nimi połączony.
**Nie pasuje:** ruch to **harpun z lewej pięści** (`h` 0,25), szarpnięcie w 0,42 i drugie, głębsze w 0,58. Zbieranie jest na buławie; po trafieniu efekt już się nie rusza.
**Obraz:** z pięści leci jedno grube ogniwo, wbija się pod nogami wroga, a szarpnięcie zaciska na nim łańcuch.
1. Zapowiedź 0,09–0,25: ogniwo (`ring` 1,2 studa, spłaszczone) rośnie nad **lewą** pięścią za barkiem, trzy ogniwa zwisają za nim.
2. Uwolnienie `h`: smuga pięści, 8 iskier w dół do celu.
3. Droga: jeden **gruby łańcuch** pięść → stopy celu, dolatuje w 0,08 s. Dwie wiązki (rdzeń 0,35, poświata 1,1) i ogniwa `ring` 0,9 studa co 1,1 studa.
4. Uderzenie: `h`+0,08 trzy krótkie łańcuchy z ziemi (promień 4) chwytają cel, obręcz 2,4 studa na wysokości pasa. **0,42**: łańcuch się napina (ugięcie 1,2 → 0), błysk biegnie po nim od pięści do wroga, obręcz ścieśnia się
   do 1,8. **0,58**: drugi błysk, wiązka od pięści pęka na ogniwa i spada, kotwice zostają. Wstrząs 0,12 + 0,18 (0,58); zatrzymanie 0,05.
5. Ślad: kotwice i obręcz trzymają się prawdziwy czas unieruchomienia (2 s, z przełomem 2,5), słabnąc do 35 %. Na bossie (spowolnienie) tylko obręcz, bez kotwic.
6. Dźwięk: rzut łańcucha, trzask napięcia 0,42, niższy 0,58, brzęk ogniw o kamień.
Koszt: E7 W5 Ś1 O0. Niska: łańcuch z pięści + obręcz.

## auraOfEndurance
**Aura** (60 s, promień 30). Ocena dziś: 2/3/2/2/2/4/4, średnia **2,7**. Bursztynowy krąg pod nogami; pętla `holy` ta sama co w Odnowie, więc wzmocnienie zdrowia wygląda jak leczenie.
**Nie pasuje:** ruch to przysięga: tupnięcie i **pięść w pierś** w 0,40, drugi, mniejszy takt w 0,65. Efekt żyje przy ziemi i gra raz.
**Obraz:** dwa uderzenia serca rozchodzą się od piersi po całej drużynie.
1. Zapowiedź 0–0,40: buława w górze (0,29) łapie bursztyn; światło spływa z głowicy po trzonie, do piersi dochodzi w 0,38.
2. Uwolnienie `h`: błysk 1,6 studa na mostku, bez bieli.
3. Droga: **pozioma fala na wysokości piersi** (obraz `ring` uniesiony 3,2 studa) od 1 do 30 studów w 0,45 s, bursztyn, przezroczystość 0,3 → 1.
4. „Uderzenie”: gdy fala mija sojusznika, na jego tułowiu zapala się bursztynowa obręcz 2,2 studa i siada na pasie (0,35 s). **0,65**: druga fala, słabsza, do 15 studów. Wstrząs 0,10 (tupnięcie), bez zatrzymania.
5. Obecność 60 s: zamiast spirali `holy` osobny styl: niska obręcz przy pasie co 1,6 s robi podwójne tętno (jasno, przerwa, jaśniej), 2 iskry na takt. Bez runy pod stopami.
6. Dźwięk: głuchy bęben ta-dum, pod nim jeden niski ton rogu.
Koszt: E5 W0 Ś1 O2 (+ E1 O1 na sojusznika, najwyżej 4). Niska: jedna fala + obręcz.

## brandOfLight
**Mocna** (10 s, podpalenie 6 s). Ocena dziś: 4/3/3/3/3/4/4, średnia **3,4**. Płonące słońce na piersi wroga: pomysł dobry, brakuje samego momentu przyciśnięcia.
**Nie pasuje:** ruch **kładzie buławę z góry jak stempel** i dociska dwa razy ze skrętem; efekt pojawia się naraz. Cel bywa 12 studów dalej, więc stempel musi istnieć przy nim.
**Obraz:** rozżarzona pieczęć spada na wroga, dociska się dwa razy i zostawia wypalony znak.
1. Zapowiedź 0–0,25: głowica rozgrzewa się od bursztynu do złota (`fire` 10/s, żar 1 stud), nad celem w 0,12 zapala się blady zarys krążka.
2. Uwolnienie `h`−0,06 → `h`: krążek 3 studów (`runeCleric`, przodem do kamery) spada z 4 studów na pierś.
3. Droga: jedna krótka smuga żaru za krążkiem, 0,06 s.
4. Uderzenie `h`: krążek ściska się 3 → 2,2, na boki wypada pierścień iskier i para (`smoke`, jasna, 6 sztuk). **`h`+0,16**: drugi docisk ze skrętem 25°, znak rozjaśnia się raz jeszcze, mniejsza fala iskier. Zatrzymanie 0,06, wstrząs 0,12.
5. Ślad: znak 2,2 studa trzyma się 1,3 s na ciele i oddaje pole pętli podpalenia; stygnie złoto → bursztyn, **nigdy czerwień**.
6. Dźwięk: syk żelaza w wodzie dwa razy, mały dzwonek na pierwszym.
Koszt: E8 W1 Ś1 O0. Niska: znak + jeden pierścień iskier. Jedyna umiejętność puli z runą.

## holyNova
**Mocna** (14 s, promień 8, rani i leczy). Ocena dziś: 3/4/3/3/4/4/3, średnia **3,4**. Kula odłamków z poświatą, porządna, ale „kolejny wybuch”.
**Nie pasuje:** prawie nic; ruch kurczy się w kulę (0,22) i pęka w gwiazdę 0,9 studa nad ziemią. Efekt liczy środek od ziemi: podnieść do piersi w locie.
**Obraz:** Kapłan staje się na mgnienie gwiazdą: nieregularne kolce światła wystrzeliwują z ciała i gasną od środka.
1. Zapowiedź 0–0,26: światło wciągane **do** piersi z 5 studów; 0,22–0,28 wszystko gaśnie, zostaje iskra 0,4 studa (cisza przed ciosem).
2. Uwolnienie `h`: rdzeń 2,5 studa, biały przez jedną klatkę.
3. Droga: **7 kolców** (wiązki z rdzeniem, 0,7 → 0 studa) od 1 do pełnego promienia w 0,10 s; kąty nierówne, 4 celują w cztery kończyny pozy, 3 w głąb i po ziemi. Nigdy cztery równe ramiona.
4. Uderzenie: cienka kula poświaty do 60 % promienia; krąg na ziemi do prawdziwego promienia, złoty na zewnątrz, zielony wewnątrz; każdy leczony sojusznik dostaje jeden zielony błysk. Wstrząs 0,22; zatrzymanie 0,06.
5. Ślad: kolce pękają na iskry i **zawisają do 0,42** razem z postacią, potem opadają przez 0,7 s.
6. Dźwięk: wdech, ułamek ciszy, jasny akord z krótkim basem.
Koszt: E6 W7 Ś1 O2. Niska: 4 nierówne kolce + krąg.

## rebuke
**Mocna** (16 s, stożek 100°, r = 8, odrzut). Ocena dziś: 2/3/2/2/1/4/4, średnia **2,6**. Rozwiany złoty pył bez kształtu, najsłabszy wynik klasy.
**Nie pasuje:** ruch to **wierzch lewej dłoni** idący od prawej do lewej krawędzi stożka (0,155–0,27, środek w `h` 0,20). Efekt zbiera moc na buławie i dmucha wprost, wszystko naraz.
**Obraz:** odwrócona dłoń zatrzaskuje przed wrogami bramę z wiatru i światła.
1. Zapowiedź 0–0,15: powietrze ściąga się do **lewej** pięści przy prawej piersi (`smoke` w bladym złocie, 10 sztuk).
2. Uwolnienie 0,155: pierwsza smuga za dłonią.
3. Droga: **stojąca ściana łuku** 100°, wysokość 4,5, rysowana od prawej do lewej przez 0,115 s zgodnie z dłonią: trzy łuki jeden nad drugim (`beams = 1`, po 2 wiązki) na 0,8 / 2,4 / 4,0 studa. W `h` jest dokładnie na środku.
4. Uderzenie `h`: ściana rusza w przód od promienia 3 do 8 w 0,14 s i pcha wrogów (odrzut 8 zgodny z serwerem), niski pył przed nią. Przerwany kanał: 6 bladych odłamków z ust ofiary. Wstrząs 0,2; zatrzymanie 0,06.
5. Ślad: ugięte smugi pyłu na ziemi w kształcie łuku, 0,7 s.
6. Dźwięk: trzaśnięcie ciężkich drzwi i podmuch; bez chóru.
Koszt: E5 W6 Ś1 O1. Niska: środkowy łuk + pył.

## judgement
**Mocna** (15 s, ogłuszenie 1 s). Ocena dziś: 4/4/3/4/2/1/4, średnia **3,1**. Najlepiej czytelny kształt klasy, ale **miecz jest krzyżem** (patrz wnioski, 3).
**Nie pasuje, `fall = 0.13`:** ruch jest ustawiony pod tę liczbę (0,36 ręka wskazuje winnego, 0,49 buława stuka o ziemię jak młotek sędziego), więc `fall` **zostaje 0,13**. Rozjeżdża się reszta: `sgcFlare`, `sgcEmbers`, dźwięk,
wstrząs i `hitstop = 0,08` grają w 0,36, gdy miecz wisi 7 studów nad celem. Zatrzymanie w 0,36 opóźnia stuknięcie do 0,57, gdy miecz dawno wbity. Zbieranie nad celem rusza od 0, a buława sięga nieba dopiero w 0,24.
**Naprawa:** `coreDelay = 0.13` (zatrzymanie i dźwięk trafiają wtedy w pozę 0,49), rdzeń i żar przenieść do `SgKit.after(fall)` w `sgcJudgement`, wstrząs z tym samym opóźnieniem, wyłączyć `trail = true`. Pył lądowania w 0,36 (`land`) zostaje: Kapłan naprawdę wtedy ląduje.
**Obraz:** na wskazanego palcem spada szeroka klinga bez rękojeści i zostaje wbita na skos, a wyrok pieczętuje stuk buławy.
1. Zapowiedź 0,08–0,24: smuga z końca buławy w górę; klinga składa się z iskier 7 studów nad celem między 0,15 a 0,33, **pochylona 18°**. 0,33–0,36 przygasa.
2. Uwolnienie `h` 0,36 = wskazanie: cienka linia światła od lewej dłoni do celu i krążek 1,5 studa pod jego stopami, 0,10 s. Tłumaczy, skąd liczba obrażeń przed klingą.
3. Droga 0,36–0,49: klinga 7 studów (szerokość 1,8 → 0,2), zamiast jelca sierp końcami w dół tuż przy nasadzie albo nic; przyspiesza (`u²`), smuga 0,18 s.
4. Uderzenie 0,49: błysk `hitStar` 4,5 studa, szczelina światła w ziemi wzdłuż ostrza (6 × 1), iskry w górę, pył 3 studów, **drugi, mały błysk i pył pod głowicą buławy** przy Kapłanie. Wstrząs 0,35; zatrzymanie 0,08.
5. Ślad: klinga stoi wbita 0,45 s, drży, kruszy się od góry w iskry; szczelina stygnie do 1,4 s.
6. Dźwięk: rosnący świst, metal w kamień i w tym samym momencie suchy stuk drewna.
Koszt: E7 W5 Ś1 O2. Niska: klinga (2 wiązki) + szczelina. Celu nie zasłania: klinga ma 1,8 studa i stoi za nim od strony kamery.

## hammerOfHeaven
**Popisowa** (30 s, promień 8, U puli). Ocena dziś: 5/3/4/4/2/4/3, średnia **3,6**. Młot ze światła to najlepszy obraz klasy; wykonanie po poprawkach Studio trzyma kolor. Zostaje.
**Nie pasuje:** buława bije w 0,50, młot dopiero w **1,00** (patrz wnioski, 5). `hitstop` gra w 0,50, wstrząs i dźwięk w 1,00. Ruch ma jeszcze odbicie (0,61) i drugi stuk (0,68), których efekt nie widzi. Młot sam znika 0,3 s po ciosie.
**Obraz:** kowal uderza w ziemię jak w kowadło, a pół sekundy później niebo odpowiada tym samym ciosem, sto razy większym.
1. Zapowiedź 0–0,50: nad kręgiem zbiera się bryła światła; na szczycie skoku (0,31) ma już kształt młota 11 studów, 14 studów nad ziemią. Krąg celu 8 studów wyraźny od 0,50.
2. Uwolnienie `h` 0,50 = **pierwszy cios**: przy buławie krótka fala 3 studów i iskry; od niej bruzda światła biegnie po ziemi do kręgu w 0,15 s i go zapala. 0,61: iskry odbicia; 0,68: drugi, mniejszy brzęk.
3. Droga 0,50–1,00: młot odchyla się na trzonku o 35° (0,55–0,80), **0,80–0,84 cisza** i przygaśnięcie, potem 0,16 s zamachu po łuku.
4. Uderzenie 1,00: głowica 7 × 3 studów w środku; fala do prawdziwego promienia w 0,16 s, ziemia rozżarzona jak metal (`cracks` + `glow`), iskry kowalskie wysoko (30, z opadaniem), pył. Wstrząs 0,6; zatrzymanie wrogów 0,10, Kapłana nie.
5. Ślad: młot stoi 0,25 s, odskakuje o 1,5 studa i gaśnie; żar w ziemi stygnie 1,8 s.
6. Dźwięk: kowadło (0,50), cisza, głęboki dzwon z grzmotem (1,00), ogon 1,2 s.
Koszt: E11 W6 Ś2 O3. Niska: młot z 3 wiązek + krąg. Zatrzymanie na 1,00 wymaga, żeby `hitstop` czekał `landDelay` (dziś nie czeka).

# Pula berła i kostura

## lightRay
**Zwykła** (3 s, pocisk). Ocena dziś: 2/3/2/3/4/4/4, średnia **3,1**. Kula plus smuga i iskry: pocisk bez własnego ciała, najczęstsze użycie w puli.
**Nie pasuje:** start z lewej dłoni jest dobry. Ruch to **łucznik światła** (naciąg 0,18, wypuszczenie 0,25), a efekt gromadzi zwykłe drobinki zamiast napinać strzałę.
**Obraz:** Kapłan napina między dłonią a berłem strunę światła i wypuszcza igłę słońca.
1. Zapowiedź 0,10–0,25: cienka struna od lewej dłoni do końca berła wydłuża się z naciągiem; 0,18 jest prosta i najjaśniejsza, na dłoni punkt 0,6 studa.
2. Uwolnienie `h`: struna strzela w przód i znika w 0,05 s, stożek 8 iskier.
3. Droga: **igła 6 studów** (rdzeń 0,25, poświata 0,9) z trzema krótkimi promieniami skośnie w tył jak lotki; prędkość gry bez zmian. Kulę `orb` wyłączyć (własny `flight`).
4. Uderzenie: igła przechodzi na wylot 2,5 studa za cel, wachlarz 10 smug za plecami, błysk 2,6 studa. **Leczenie**: cienka zielono-złota nić odskakuje od celu do leczonego sojusznika w 0,15 s (tylko jeśli zdarzenie niesie jego id,
   inaczej poprosić o pole). Wstrząs 0,05; zatrzymanie 0,04 u celu.
5. Ślad: jasny punkt na celu, 0,5 s.
6. Dźwięk: szarpnięta struna i szklany stuk, bardzo krótko, ±8 % wysokości.
Koszt: E5 W5 Ś1 O0. Niska: igła + błysk. Zenit (trzymana wiązka) zostaje, tylko z zachodzącą struną na starcie.

## radiance
**Mocna** (10 s, promień 10). Ocena dziś: 2/3/3/3/3/4/4, średnia **3,1**. Płaski rozbłysk na ziemi; tak mógłby wyglądać każdy wybuch obszarowy.
**Nie pasuje:** ruch to **wschód słońca**: światło nisko przy lewym biodrze (0,13), berło wstaje do pionu (0,30), a lewa dłoń ścina w dół i posyła blask po ziemi. Kostur uderza stopą w 0,20 i unosi się: potrzebny punkt `foot`.
**Obraz:** słońce wschodzi po berle, staje nad głową, a jego blask zalewa ziemię.
1. Zapowiedź 0–0,30: krążek `glow` + `rays` rośnie 0,5 → 2 studów przyklejony do głowicy, bursztyn przechodzi w blade złoto. Kostur: w 0,20 krótki błysk u stopy.
2. Uwolnienie `h`: tarcza słońca 4,5 studa zatrzymuje się 7 studów nad ziemią, 2 klatki pełnej jasności.
3. Droga: **krawędź światła** biegnie po ziemi do prawdziwego promienia w 0,22 s, jak granica cienia o świcie: jasny pas szerokości 1,5 i ciepły blask za nim, nie kolejny cienki krąg.
4. Uderzenie: gdy pas mija wroga, wystrzeliwuje z niego krótka smuga za plecy; 12 długich promieni przy ziemi (jeden emiter). Wstrząs 0,18; zatrzymanie 0,05.
5. Ślad: blask na ziemi stygnie 0,9 s, tarcza zachodzi: opada 2 study i gaśnie w 0,5 s.
6. Dźwięk: narastający ciepły akord, uwolnienie jak gong pod dłonią.
Koszt: E6 W0 Ś2 O3. Niska: tarcza + pas.

## heal
**Zwykła** (3 s, najczęstsze leczenie). Ocena dziś: 3/4/3/4/3/3/2, średnia **3,1**. Dobrze widoczne, ale przeładowane (słup, runa, krąg, spirale, aureola, trzy źródła pyłków) i męczy co 3 s.
**Nie pasuje:** ruch **nabiera światło jak wodę** lewą dłonią (0,10), niesie je w górę (0,25), potem **przelewa** na sojusznika (0,42–0,48). Efekt nie łączy dłoni z celem.
**Obraz:** garść światła przelana z dłoni na rannego.
1. Zapowiedź 0,10–0,25: lewa dłoń bierze światło z dołu, 6 kropel kapie z powrotem; w dłoni czarka 0,9 studa.
2. Uwolnienie `h`: czarka jaśnieje, u celu w tej samej klatce rozjaśnia się pierś (leczenie jest w `h`).
3. Droga `h` → `h`+0,20: **struga** łukiem z dłoni nad głowę celu, wiązka 0,5 → 0,25, z kroplami; dłoń kończy ruch razem z nią. Leczenie siebie: struga z dłoni na własną pierś.
4. „Uderzenie” `h`+0,12: struga rozlewa się od barków w dół: zielono-złota warstwa spływa po ciele 0,3 s, u stóp jeden okrągły rozprysk 2,2 studa. Bez wstrząsu.
5. Ślad: 6–8 drobin wznosi się 0,8 s.
6. Dźwięk: krople i miękki dzwoneczek; przy przełomie z drugim celem druga struga, bez drugiego dźwięku.
Koszt: E5 W2 Ś1 O1 (dziś E11 W3 Ś1 O3). Niska: struga + rozprysk. Kasujemy: słup, runę, aureolę, spirale.

## blindingLight
**Mocna** (12 s, stożek 90°, r = 10). Ocena dziś: 3/2/3/3/3/4/4, średnia **3,1**. Pięć białych promieni jest czytelnych; samo „oślepienie” ginie, bo zapowiedź świeci równie mocno jak błysk.
**Nie pasuje:** w ruchu światło jest **schowane za prawym biodrem** (0,12–0,20), Kapłan zasłania oczy i smaga bronią z prawej (0,30). Dziś broń świeci od początku.
**Obraz:** ukryte za plecami światło zostaje odsłonięte jednym machnięciem i wrogom zostaje w oczach powidok.
1. Zapowiedź 0–0,30: przy broni tylko wąska, ciepła obwódka; 0,24–0,30 gaśnie.
2. Uwolnienie `h`: krążek `glow` 3 study na głowicy z ostrym promieniem w bok, biel dwie klatki, potem ciepły krem. **Żadnego błysku całego ekranu.**
3. Droga: **wachlarz 6 klinów** od broni do prawdziwego promienia i kąta, otwierany z prawej na lewo w 0,08 s; kliny nierównej długości, gasną od środka (ostatnie są końce).
4. Uderzenie: 0,3 studa przed oczami każdego trafionego wroga dwie poziome smugi powidoku. Wstrząs 0,12; zatrzymanie 0,06.
5. Ślad: powidok na wrogach 1,2 s, potem zwykła aura pudłowania; na ziemi nic.
6. Dźwięk: suchy trzask jak magnezja, po nim cichy, wysoki dzwonek w uszach 0,5 s (nie piskliwy).
Koszt: E4 W6 Ś1 O0. Niska: 3 kliny + powidok. Przełom z pełnym kręgiem: 8 klinów, bez światła.

## shieldOfFaith
**Mocna + aura** (20 s, tarcza 8 s). Ocena dziś: 2/3/2/3/2/4/4, średnia **2,9**. Trzy wstęgi i błyski: czyta się jak kolejne wzmocnienie, nie jak tarcza; dopiero pętla `guard` ma kopułę.
**Nie pasuje:** ruch zdejmuje światło z głowicy lewą dłonią (0,09) i wystawia **przedramię jak wielką pawęż** (0,20), a potem napiera na jej ciężar (0,27). Efekt zostaje na broni.
**Obraz:** przed sojusznikiem staje pawęż ze światła, dostaje próbny cios i zamyka się wokół niego.
1. Zapowiedź 0–0,20: smuga z głowicy do lewej dłoni (0,09), dalej z dłoni rośnie pionowa krawędź 2 studów.
2. Uwolnienie `h`: u sojusznika uderza o ziemię dolny koniec pawęży, 6 iskier.
3. Droga: pawęż rysuje się od dołu do góry w 0,12 s.
4. Uderzenie: **tarcza-migdał** 3,4 × 5 studów, 1,6 studa przed celem, od strony najbliższego wroga (gdy brak: przodu): dwa wygięte boki, jedna pionowa grań, pole `glow` 25 %. Bez belki w poprzek. **0,27**: tarcza ugina się o 0,3 studa i odpowiada falą
   po powierzchni. Wstrząs 0,08.
5. Obecność: 0,45–0,75 boki zawijają się w kopułę pętli `guard`. Po zużyciu tarczy: pęknięcie na 8 bladych odłamków.
6. Dźwięk: ciężkie oparcie tarczy o bruk i szklany dzwon.
Koszt: E4 W5 Ś1 O1. Niska: dwa boki + pole. Barwa blade złoto, nie bursztyn (odróżnić od Aury Wytrwałości).

## circleOfLight
**Mocna** (15 s, promień 14, leczy grupę). Ocena dziś: 2/3/2/3/3/4/4, średnia **3,0**. Krąg i runa: bliźniak Sanktuarium.
**Nie pasuje:** ruch **zakreśla krąg cyrklem** nogą i bronią przez pełny obrót 0,25–0,50; krąg domyka się w `h`. Efekt pokazuje gotową runę od początku.
**Obraz:** zakreślony krąg domyka się i jego obręcz unosi się przez ciała całej drużyny.
1. Zapowiedź 0,25–0,50: jasny punkt biegnie po okręgu r = 4 dokładnie za prawą stopą (obrót w lewo patrząc z góry: ujemny kierunek `helix`), linia za nim zostaje; `beams = 3`, `coreOnly`.
2. Uwolnienie `h`: linia się domyka, iskra w miejscu styku, krąg przeskakuje do prawdziwego promienia w 0,15 s.
3. Droga: **obręcz unosi się** z ziemi na 5 studów w 0,7 s i rozrzedza się, jak podnoszony obrus światła.
4. „Uderzenie”: gdy obręcz mija biodra i pierś sojusznika, na jego ciele biegnie zielona linia od stóp do głowy. Bez wstrząsu.
5. Ślad: słaba linia kręgu na ziemi 1,2 s; przełom z polem leczenia: linia zostaje na jego czas.
6. Dźwięk: palec po krawędzi kielicha, domknięcie jasną nutą.
Koszt: E4 W3 Ś1 O2. Niska: obręcz + linia na ziemi. Bez runy.

## renew
**Zwykła + aura** (8 s, leczenie 10 s). Ocena dziś: 3/2/2/3/3/4/5, średnia **3,1**. Liście światła to dobry motyw, ale dwie nitki po 0,2 studa są za cienkie na kamerę gry.
**Nie pasuje:** gest w `h` to **dmuchnięcie liści z dłoni** (0,35), a potem dłonie domykają wieniec (0,48–0,64). Liście pojawiają się u celu, nie lecą.
**Obraz:** tchnienie niesie garść liści, które splatają się na sojuszniku w wieniec laurowy.
1. Zapowiedź 0,11–0,35: 8 liści krąży w czarce obu dłoni, 0,23 unoszą się z wdechem, 0,32 stają.
2. Uwolnienie `h`: miękki podmuch od twarzy, liście ruszają.
3. Droga: smuga 10 liści do celu w 0,2 s lekkim łukiem w bok.
4. „Uderzenie” 0,48–0,64: dwie gałązki (`laurel` na wstęgach) obiegają cel z dwóch stron i **domykają wieniec** średnicy 3 studów na wysokości barków, błysk liściowej zieleni.
5. Obecność 10 s: wieniec opada do pasa, obraca się powoli, co leczenie wypuszcza jeden liść (własny styl zamiast spirali `holy`). Koniec: rozsypuje się.
6. Dźwięk: wydech, szelest liści, cichy dzwonek przy domknięciu.
Koszt: E5 W4 Ś0 O0. Niska: wieniec z 4 liści.

## sanctuary
**Mocna** (18 s, pole 6 s, promień 10). Ocena dziś: 2/3/2/3/3/4/4, średnia **3,0**. Runa z pyłkami; z daleka nie do odróżnienia od Poświęconej Ziemi i Kręgu.
**Nie pasuje:** ruch **rysuje krąg jednym pociągnięciem** od prawej do lewej (0,24–0,49), w 0,67 broń wyjmuje z niego światło w górę. Kostur rysuje stopą, a `tip` to głowica. Runa u celu kręci się, jakby nikt jej nie rysował.
**Obraz:** snopy światła jak przez niewidzialny witraż kładą na ziemi kolorową, cichą posadzkę.
1. Zapowiedź 0,24–0,40: linia rysuje się za bronią przy ziemi i jednocześnie, w tym samym tempie, krawędź kręgu u celu.
2. Uwolnienie `h`: krawędź domknięta, środek jeszcze ciemny.
3. Droga 0,40–0,67: posadzka zapala się od krawędzi do środka.
4. „Uderzenie” 0,67: razem z uniesieniem broni wstają **trzy ukośne snopy** (pod kątem 25°, szerokość 2,5, wysokość 12, 30 % krycia). Posadzka: `runeCleric` wielka i nieruchoma + `rays` w drugim odcieniu; zieleń, złoto, blady krem. Bez wstrząsu.
5. Pole 6 s: snopy bardzo powoli wędrują o 10°, 6 pyłków na sekundę wiruje tylko w nich, co leczenie jaśnieje posadzka pod sojusznikami. Koniec: gaśnie od krawędzi w 0,8 s.
6. Dźwięk: jeden trzymany, niski akord, uwolnienie jak otwarcie okiennicy; ogon cichy, żeby nie męczył 6 s.
Koszt: E3 W3 Ś1 O3. Niska: posadzka + jeden snop. Propozycja (nie wymóg): tekstura `vitrail`, okrągła mozaika bez postaci i znaków.

## purify
**Mocna** (12 s). Ocena dziś: 3/3/3/3/2/4/3, średnia **3,0**. Ciemne drobiny odpychane bielą: jasny pomysł, za to na końcu wchodzi słup światła, ten sam co wszędzie.
**Nie pasuje:** `HANDS.purify = "l"`, a ruch chwyta **oburącz** brzeg całunu (0,15), zrywa go przez głowę w prawo w górę (0,30) i odrzuca za prawe biodro (0,45). Efekt wybucha równo na boki.
**Obraz:** z sojusznika jednym pociągnięciem zdarty zostaje ciemny całun.
1. Zapowiedź 0–0,30: 0,10–0,15 na ciele celu zaciąga się fioletowoszara zasłona (59,49,80), krycie 60 %; w dłoniach Kapłana jej ciemny rąbek.
2. Uwolnienie `h`: rąbek świeci bladym złotem na szwie, ułamek ciszy przed.
3. Droga `h` → 0,45: **całun schodzi od lewych kolan w prawo nad głowę** jako dwie szerokie, matowe wstęgi (`emission` 0, 1,6 studa) i rwie się na strzępy dymu 5 studów dalej.
4. „Uderzenie”: pod całunem ciało jest czyste i jasne: blada obwódka 0,3 s, 10 drobin światła w górę. Zdjęty efekt negatywny gaśnie w tej samej klatce. Wstrząs 0,05.
5. Ślad: strzępy opadają i znikają nad ziemią 0,8 s. `darkSpark` usunąć (to kropla), dym i `glow` wystarczą.
6. Dźwięk: rwące się płótno, za nim czysty, pojedynczy ton.
Koszt: E5 W4 Ś1 O0. Niska: jedna wstęga całunu + obwódka. Gdy wejdą `shadowBody` / `shadowRim`, podmienić bez zmiany kształtu.

## miracle
**Mocna, waga popisowej** (15 s, modlitwa 1,2 s, największe leczenie). Ocena dziś: 2/3/3/3/2/3/4, średnia **2,9**. Dwie spirale, runa, potem słup z piórami: trzy cudze motywy naraz.
**Nie pasuje:** `HANDS.miracle = "both"` świeci w połowie tułowia, bo broń jest daleko z boku. Ruch **łapie wolną ręką nić z nieba** (0,26), wisi na niej w pętli i po wejściu leczenia ściąga ją jednym szarpnięciem (0,08 s po trafieniu).
Czas brać z `ctx.seconds`: przełom skraca modlitwę do 0,8 s.
**Obraz:** jedna złota nić zwisa z nieba; pociągnięta, zrzuca wielką kroplę światła.
1. Zapowiedź 0–1,2: 0,12 nić 40 studów spuszcza się do **lewej** dłoni, 0,26 chwyt. Z każdym przeciągnięciem pętli (co 0,2 s) po nici zjeżdża jaśniejszy węzeł, a wysoko nad celem (16 studów) pęcznieje kropla 0,8 → 3 studów.
2. Uwolnienie (leczenie, `L`): nić zrywa się bielą na jedną klatkę.
3. Droga `L` → `L`+0,10: **kropla spada** na cel, rozciągnięta w łzę (2 × 4). Ciało celu jaśnieje już w `L`, żeby liczba nie wyprzedzała obrazu.
4. „Uderzenie” `L`+0,10: kropla pęka koroną: 10 strużek po łuku na zewnątrz i w dół (jeden emiter z opadaniem), kałuża światła 5 studów, od stóp w górę ciepły rozbłysk. Wstrząs 0,15.
5. Ślad: `L`+0,27 Kapłan unosi dłoń i z kałuży wstaje 12 złoto-zielonych kropel; kałuża gaśnie 1,5 s. Reszta nici zwija się w górę.
6. Dźwięk: pojedyncza, coraz wyższa struna w pętli, cisza, głębokie „plum” z akordem. Bez chóru od początku.
Koszt: E7 W3 Ś2 O1. Niska: nić + kropla + kałuża. Przerwana modlitwa: nić gaśnie od dołu, kropla rozprasza się bez błysku.

## guardianAngel
**Popisowa** (120–90 s, promień 30, U puli). Ocena dziś: 4/2/3/4/2/3/3, średnia **3,0**. Skrzydła za plecami są ładne, ale to ozdoba postaci, nie ochrona drużyny; nad głową aureola.
**Nie pasuje:** ruch robi **dach z lewej ręki nad sojusznikiem** (0,45), dociska go w 0,60, w 0,75 otwiera. Pióra zbierają się na końcu berła zamiast pod lewym ramieniem.
**Obraz:** nad całą drużyną zamyka się dach z dwóch ogromnych skrzydeł.
1. Zapowiedź 0–0,45: 0,19 pióra podrywają się z ziemi po lewej; 0,33 idą za lewą ręką w górę; nad głową szkic dwóch łuków. 0,42–0,45 pióra stają w powietrzu.
2. Uwolnienie `h`: krawędzie skrzydeł zapalają się od nasady do końców w 0,10 s.
3. Droga: skrzydła opadają z 11 na 8 studów, końcami do ziemi po bokach.
4. „Uderzenie”: **dach skrzydeł** rozpiętości 16 studów, każde z trzech długich wygiętych krawędzi (`beams = 1`, `coreOnly`) i lotek z cząstek `feather` 1,4 studa. **0,60**: docisk o 1,5 studa, podmuch wypycha pył kręgiem do prawdziwego promienia; na każdym
   sojuszniku składa się para małych skrzydeł (4 pióra). Wstrząs 0,3. Bez aureoli, bez postaci anioła.
5. Obecność 6–8 s: pętla `angel` (2 pióra na sekundę) plus wąska poświata na łopatkach; dach rozwiewa się w 0,75–1,3 s, pióra opadają 2 s.
6. Dźwięk: jedno potężne machnięcie skrzydeł, harfa bez melodii, cisza.
Koszt: E7 W6 Ś1 O2 (+ E1 na sojusznika). Niska: 4 krawędzie + pióra.
**Ratunek (`angelSave`):** zamiast słupa skrzydła zatrzaskują się wokół ratowanego jak dłonie (0,12 s), biały szew, po 0,3 s wybuchają piórami na zewnątrz. Koszt: E4 W4 Ś1 O1; najjaśniejszy moment całej umiejętności.

# Wspólne i ścieżki

## resurrection
**Popisowa** (87–60 s). Ocena dziś: 2/1/3/4/2/3/4, średnia **2,7**. Słup, runa i pióra: znów wspólny zestaw; zapowiedzi praktycznie nie ma.
**Nie pasuje:** `hit = 0`, więc `castFx` i uderzenie grają jednocześnie, a prawdziwy wysiłek trwa po zdarzeniu: chwyt 0,23, dźwiganie 0,32–0,58, podrzut 0,80, postawienie 0,92. Moc zbiera się na broni, choć pracują **obie ręce**.
**Obraz:** dwa ramiona światła wchodzą pod poległego i dźwigają go z ziemi jak w objęciach.
1. Zapowiedź (po zdarzeniu) 0–0,23: tupnięcie, z dłoni dwie smugi biegną po ziemi i wchodzą pod ciało; pod nim zapala się wąska szczelina brzasku. `sgcResurrectionCast` skasować.
2. Uwolnienie 0,23: szczelina się rozchyla, ciepłe światło **od dołu**.
3. Droga 0,32–0,92: **kołyska z dwóch wstęg** (łuki 5 studów, szerokość 0,9) unosi świetlny zarys ciała: 0,32–0,58 powoli o 1 stud, 0,66 zapada się o 0,2, 0,80 w górę do piersi. Gracz wstaje od razu, więc to poświata na nim, nie zasłona.
4. „Uderzenie” 0,92: wstęgi rozwijają się w górę i na boki, krąg brzasku 8 studów, dwie klatki pełnej jasności. Wstrząs 0,1 (0,00) i 0,3 (0,92).
5. Ślad: ciepły prostokąt światła na ziemi 1,8 s, drobiny z ziemi w górę. Bez piór.
6. Dźwięk: stęk ziemi i niski, rosnący ton; w 0,92 akord i wdech ożywionego.
Koszt: E6 W4 Ś2 O2. Niska: dwie wstęgi + szczelina.

## prayer
**Popisowa spokojna** (kanał 3 s, 90 s). Ocena dziś: 2/2/2/3/3/3/4, średnia **2,7**. Runa i pyłki co 0,5 s; świeci środek między dłońmi, czyli brzuch.
**Nie pasuje:** nowy ruch **siada** (0,40), dłonie są szeroko nad kolanami, oddech w około 0,80, 1,68 i 2,40 s. Efekt tyka co 0,5 s, obok oddechu. Zdarzenie jest w 0, zanim usiądzie.
**Obraz:** ziemia pod siedzącym staje się taflą spokojnej, świecącej wody, a każdy oddech puszcza po niej krąg.
1. Zapowiedź 0–0,40: siadający spycha na boki drobiny jak liście na wodzie; tafla rozlewa się od niego do 5 studów.
2. Uwolnienie 0,40: dotknięcie ziemi, pierwszy, wąski krąg.
3. Droga: **kręgi na tafli** (`ring`, 1 → 7 studów w 0,9 s) w 0,80, 1,68 i 2,40, po jednym na wydech.
4. „Uderzenie” (powrót many): przy wdechu smużki błękitnozłotego światła (150,205,255 → 255,244,214) idą z tafli do **dwóch** dłoni; przy wydechu od kręgu odrywa się cienka nić do każdego sojusznika. Bez wstrząsu.
5. Ślad: po wstaniu tafla marszczy się i znika do środka w 0,8 s. Przerwanie: pęka od razu w drobne fale.
6. Dźwięk: oddech, pojedyncza kropla na krąg, bardzo cicho; tło kanału prawie nieme.
Koszt: E5 W2 Ś1 O4. Niska: tafla + krąg na oddech. Bez runy i bez złożonych dłoni.

## fortuneDice
**Mocna + aura** (24 s, ścieżka Fortuny). Ocena dziś: 3/2/2/2/2/4/4, średnia **2,7**. Kości 0,35 studa są niewidoczne, a skrzące się wstęgi mogą być czymkolwiek. O to chodzi w umiejętności: **co wypadło?**
**Nie pasuje:** kości lecą ze środka tułowia (+0,5) w 0,20, a ruch toczy je **nisko lewą dłonią po ziemi** (grzechot za biodrem 0,12 i 0,17, wypuszczenie 0,25, patrzy na nie do 0,50). `launch = "l"` nie działa dla tej gałęzi kontrolera.
**Obraz:** dwie duże kości toczą się po ziemi, zostawiają iskrzące odbicia i pokazują los drużyny.
1. Zapowiedź 0,08–0,25: w lewej pięści prześwituje światło, błysk na każdym grzechocie (0,12; 0,17). Wstęgi wokół dłoni usunąć.
2. Uwolnienie `h`: start z lewej dłoni, 0,4 studa nad ziemią, 6 iskier.
3. Droga 0,25–0,50: **dwie kości po 1,1 studa**, mosiądz z ciemnymi oczkami, trzy odbicia coraz niższe na 6 studach, każde z małym pyłem i brzękiem.
4. Uderzenie 0,50: kości stają, 0,08 s nic, potem w kolorze wyniku (ostrze: żar (255,138,58), wiatr (159,224,255), źródło: zieleń) krótki błysk ścianki 3 studów i trzy iskry skaczą do każdego sojusznika. Wstrząs 0,06.
   Barwy `FACE_COLORS.blade` #E2483A zmienić na żar.
5. Obecność 15 s: nad głową 0,8 s jedna ścianka w kolorze wyniku, dalej spokojna aura w tym kolorze.
6. Dźwięk: grzechot, trzy stuki po kamieniu, pauza, moneta.
Koszt: E6 W0 Ś1 O1 + 2 części kości. Niska: dwie kości + błysk wyniku. Sama kostka to bryła gry (tekstura, nie Neon).

## wheelOfFortune
**Popisowa** (90 s, promień 30, trzy ścianki naraz, pech dla wrogów w 15). Ocena dziś: 4/3/2/3/2/3/4, średnia **3,0**. Koło nad głową zwrócone do kamery, runa klasy w środku, kończy się konfetti.
**Nie pasuje:** ruch trzyma **stojące przed nim koło** za obręcz (0,14), napiera (0,33), puszcza w ruch (`h` 0,50) i patrzy, jak się kręci (0,66–0,75). Efekt startuje w `h` i wisi nad głową.
**Obraz:** Kapłan z wysiłkiem rozkręca wielkie, stojące koło losu, a gdy staje, jego trzy barwy spływają na drużynę.
1. Zapowiedź 0,08–0,50: koło 10 studów rysuje się 2,5 studa przed nim, środek na wysokości 5; 0,14–0,33 drga o 8° i zgrzyta, 0,38 rusza. Rysuje je `castFx`, a uderzenie przejmuje ten sam kąt.
2. Uwolnienie `h`: smuga stycznie do obręczy, po obu dłoniach iskry.
3. Droga 0,50–1,35: **stojące koło**: obręcz z trzech łuków w barwach ścianek (żar, jasny błękit, zieleń), pięć szprych (nie cztery, bez krzyża). Trzy obroty z hamowaniem, klik światła na górnym znaczniku co szprychę, coraz rzadziej.
4. Uderzenie 1,35: stop, 0,10 s ciszy, każdy łuk odrywa się i jako kometa leci do sojuszników (na wszystkich trzy barwy); po ziemi idzie szara fala pecha do 15 studów, wrogom na chwilę gaśnie obrys. Wstrząs 0,2 (`h`) i 0,3 (1,35).
   Buff działa od `h`: w tej klatce sojusznik dostaje krótki błysk.
5. Ślad: puste, blade koło przechyla się i rozsypuje w 0,6 s.
6. Dźwięk: skrzypienie drewna, terkot zwalniający do pojedynczych stuków, gong.
Koszt: E6 W8 Ś1 O1. Niska: obręcz z 3 łuków, 5 szprych pominięte. Koło nie zasłania telegrafów: krycie 60 %, po `h`+0,15 podnosi się o 3 studa. Wersja obrazkowa (`magicCircle` stojący) dopiero po dodaniu `roll`.

## divineIntervention
**Popisowa** (120 s, promień 30, nietykalność 2,5–4 s). Ocena dziś: 2/3/3/4/2/3/4, średnia **3,0**. Najdłuższe odnowienie klasy i dokładnie ten sam słup co we Wskrzeszeniu, tylko grubszy.
**Nie pasuje:** ruch **ściąga z nieba kurtynę** lewą ręką (chwyt 0,34, wisi na niej 0,45, ląduje 0,77, trzyma rąbek przy ziemi do 0,90) i stawia ją między drużyną a wrogiem. Słup spada na głowę Kapłana.
**Obraz:** Kapłan zrywa z nieba zasłonę światła i zawiesza ją między swoimi a śmiercią.
1. Zapowiedź 0–0,45: 0,16 wysoko (14 studów) zapala się pozioma linia fałdy; 0,34 lewa dłoń ją chwyta, linia ugina się w tym miejscu. 0,40–0,45 wszystko poza linią gaśnie.
2. Uwolnienie `h`: linia pęka blaskiem, 2 klatki; ochrona działa od tej chwili, więc sojusznicy dostają pionowy błysk na ciele.
3. Droga 0,45–0,77: **kurtyna** szeroka na 18, wysoka na 14 studów, 3 studa przed nim, zjeżdża z opóźnieniem na brzegach: 6 pionowych pasów `beamHoly` (po 3,2 studa, krycie 45 %) falujących w różnym rytmie, dolny brzeg jasny.
4. Uderzenie 0,77: rąbek uderza o ziemię, fala światła biegnie od niego do prawdziwego promienia w 0,4 s; każdy sojusznik, którego mija, dostaje pas światła z góry na dół (jedna cząstka, nie wiązka). Wstrząs 0,45; zatrzymanie samego Kapłana 0,08 w 0,77.
5. Ślad: do 0,90 kurtyna stoi, potem unosi się i rzednie do 1,6 s. Dalej tylko kopuła `invuln` na sojusznikach (bez runy pod stopami).
6. Dźwięk: jeden potężny trzepot tkaniny, cisza, dzwon tak niski, że czuć go bardziej niż słychać.
Koszt: E7 W6 Ś2 O2 (+ E1 na sojusznika). Niska: 3 pasy + fala. Kurtyna po 0,25 s od lądowania ma najwyżej 30 % krycia, żeby boss i telegrafy były widoczne.

# Kształty główne (kontrola powtórek)

| Umiejętność | Klasa siły | Kształt główny | Ocena dziś |
|---|---|---|---|
| holyStrike | zwykła | sierp od dołu i stojące kręgi tonu | 2,9 |
| consecrate | mocna | świecące pęknięcia od stopy | 3,0 |
| holyChains | mocna | gruby łańcuch z pięści | 3,1 |
| auraOfEndurance | aura | podwójna fala na wysokości piersi | 2,7 |
| brandOfLight | mocna | dociskany krążek-pieczęć | 3,4 |
| holyNova | mocna | gwiazda z 7 nierównych kolców | 3,4 |
| rebuke | mocna | stojąca ściana łuku | 2,6 |
| judgement | mocna | skośna klinga wbita w ziemię | 3,1 |
| hammerOfHeaven | popisowa | młot | 3,6 |
| lightRay | zwykła | igła światła | 3,1 |
| radiance | mocna | tarcza słońca i granica świtu | 3,1 |
| heal | zwykła | struga przelana łukiem | 3,1 |
| blindingLight | mocna | wachlarz klinów | 3,1 |
| shieldOfFaith | mocna + aura | tarcza-migdał | 2,9 |
| circleOfLight | mocna | obręcz unosząca się w górę | 3,0 |
| renew | zwykła + aura | wieniec laurowy | 3,1 |
| sanctuary | mocna | witrażowa posadzka i ukośne snopy | 3,0 |
| purify | mocna | zdarty ciemny całun | 3,0 |
| miracle | mocna (waga popisowej) | nić i spadająca kropla | 2,9 |
| guardianAngel | popisowa | dach z dwóch skrzydeł | 3,0 |
| resurrection | popisowa | kołyska z dwóch wstęg | 2,7 |
| prayer | popisowa (kanał) | tafla wody z kręgami | 2,7 |
| fortuneDice | mocna + aura | dwie toczące się kości | 2,7 |
| wheelOfFortune | popisowa | stojące koło | 3,0 |
| divineIntervention | popisowa | kurtyna z pasów | 3,0 |

Pary do pilnowania: **radiance / circleOfLight** (granica światła po ziemi i tarcza w górze, a nie krąg; obręcz unosi się w pionie), **circleOfLight / auraOfEndurance** (krawędź idzie w górę, fala idzie w bok na wysokości piersi),
**consecrate / hammerOfHeaven / judgement** (pęknięcia są kształtem głównym tylko w pierwszej; pod młotem żar koliście, w Sądzie jedna szczelina), **heal / miracle** (cienka struga łukiem, ciężka kropla z góry),
**blindingLight / divineIntervention** (kliny leżą i się rozchodzą, pasy stoją równolegle), **shieldOfFaith / rebuke** (migdał przy sojuszniku, łuk przed Kapłanem).

# Kolejność prac
0. **Poprawki od ręki (kod, bez nowych kształtów):** `HANDS`, jelec i `coreDelay` w Sądzie, wstrząs i zatrzymanie czekające na `coreDelay` / `landDelay`, aureole, start kości z lewej dłoni.
1. **Najczęstsze:** heal, lightRay, holyStrike, consecrate. Odnowienie 3 s (Poświęcona Ziemia 10 s) i pierwsze poziomy gry.
2. **Najsłabsze i niezgodne z ruchem:** rebuke, judgement, shieldOfFaith, circleOfLight, radiance.
3. **Długo widoczne:** renew, auraOfEndurance (nowe pętle w `StatusAuras`), sanctuary, fortuneDice.
4. **Walka od środka gry:** holyChains, brandOfLight, blindingLight, purify, holyNova.
5. **Widowiska:** hammerOfHeaven, miracle, resurrection, divineIntervention, guardianAngel z ratunkiem, wheelOfFortune, prayer.

Po każdej partii: usunąć nieużywane wspólne kawałki, zaktualizować koszty w `SgVfxCleric`, test limitów, przegląd w Studio na wysokiej i niskiej grafice oraz z kosturem (osobne klucze ruchu).
