# Efekty umiejętności: Mag (E00, audyt i projekt)
Podstawa: `EFEKTY.md`, `SgMage.luau`, `SgVfxMage.luau`, `SkillVfx.luau`, `Data/Skills/Mage.luau`, nagłówki `SkillKeys/<id>`. Ocena jest z kodu, bez oglądania w Studio. 39 aktywnych umiejętności.

**Skróty.** `h` = chwila `hit` / `release`; `h−0,10` = 0,10 s przed. `st.` = studs. Koszt = szczyt uderzenia: E emitery / W wiązki / Ś światła / O obrazy na ziemi; w nawiasie zapowiedź. Limit 16/8/3/4 oraz W+O ≤ 10.
Ocena = pomysł / zapowiedź i uwolnienie / uderzenie / czytelność / ruch / styl / oszczędność → średnia. „Niska” = co zostaje na telefonie i niskiej grafice.
Nazwy kolorów (`FIRE_HOT`, `STORM_DEEP`…) są z `SgMage`. Tekstury z `VfxTextures`; siatki z `MeshFx` (w grze, jeśli zaimportowane, inaczej warstwa z cząstek).

## Co jest wspólne i dlaczego „wszystko podobne”
1. **Ten sam rdzeń i ogon w każdej umiejętności.** `sgmHeatFlash` + `sgmCinders`, `sgmFrostFlash` + `sgmRime` itd. zabierają 5–6 z 16 emiterów i zawsze rysują kulę blasku w środku. Własny kształt konkuruje z nią i przegrywa. Decyzja: rdzeń skrócić z 0,14–0,24 s do **0,06 s**, wspólny ogon usunąć, ślad robi część własna.
2. **Ponad dziesięć efektów kończy się tym samym: płaski `ring` + pierścień cząstek po ziemi.** W projekcie pierścień na ziemi jest głównym kształtem tylko raz (`frostNova`), gdzie indziej znika.
3. **Zapowiedź to prawie zawsze „iskry lecą do dłoni”** (`gather`). W projekcie zapowiedź pokazuje to, co robi ciało.
4. **Kule skaczą.** `sgmFrozenOrb` i `sgmBallLightning` rysują kulę nieruchomo w punkcie fali, a fala co 0,4–0,5 s jest 2 st. dalej: widać przeskoki, nie toczenie.
5. **Pożyczone efekty w złym żywiole.** `elementalBurst` (kawałki Fireball), `counterspell` (gest Fire Bolt, płomienie), `weaveRune`, `wovenShields`, `sealCage` (lód) zawsze grają cudzą szkołę, także z inną bronią.
6. **Mag nie ma żadnego zatrzymania klatki** z `SkillVfx.hitstop`. Pole zatrzymuje też rzucającego, więc przy pociskach nie wolno go po prostu włączyć: potrzebne `hitstopTarget` (sam cel).
7. **Kierunki obrotu.** Dodatni `disc.spin` kręci w lewo (z góry), rosnący kąt `helix` w prawo. Obraz i wstęgi kręcą się przeciw sobie w `sgmVortex`, `sgmBlizzard` i `sgmTempestEye`.

**Małe narzędzia do dorobienia raz (przed umiejętnościami):** `hitstopTarget`; `rollingBall` (jedna kula żyje od fali 1 do ostatniej, przesuwana w `over`, fale dokładają tylko wyładowania); `standDisc` (obraz pionowo, dziś lokalne `rune()` w `SgMage`); `shell` (wiązki po łuku lub w kratę z listy punktów, do krat i nici).
Czas ruchu po `h` jest znany, więc kawałek uderzenia może wołać `SgKit.after` i dalej śledzić dłoń (`SgKit.follow`).

## Język żywiołów
| | Ogień | Lód | Burza | Arkana |
|---|---|---|---|---|
| Kształt | ciężka masa, języki, nieregularne krawędzie | płaskie kąty, tafle, igły | linia łamana, nigdy kula blasku | koło i cienka, dokładna linia |
| Rytm | narasta, pęka, dopala się | dwie klatki i **bezruch**, potem pęka | błysk, 0,06 s ciemno, błysk mocniejszy | do środka, cisza 0,06–0,10 s, na zewnątrz |
| Ruch | w górę, kłębi się | stoi albo spada, nie wiruje | skacze, nie płynie | po torze, równo |
| Kolor | `FIRE_HOT` 1 klatka → kolor → `FIRE_DEEP` → `SMOKE` | krawędź `ICE_WHITE`, ciało `ICE_DEEP`, cień `MIST` | rdzeń `STORM_VIOLET`, poświata `STORM_DEEP`, nigdy krem | `ARC_PALE` linia, `ARC_VIOLET` ciało, `ARC_DEEP` tło |
| Ślad | żar i dym 1–2 s | szron, stojące bryły 0,8–2 s | rysy 0,6–1 s, spóźnione iskry | drobiny układają się w koło i gasną 0,6–1 s |
| Dźwięk | niski podmuch, trzask drewna | suchy trzask, cisza, brzęk szkła | klik, huk po 0,03–0,08 s, syk | wciągnięcie, ton, krótki dzwonek szkła |

Adaptacyjne (`elementalBurst`, `elementalVortex`, `cataclysm`, runy): **kształt zostaje, zmienia się materiał i rytm** według tabeli; trucizna = `poisonBubble` + `POISON_DEEP`, rytm ognia bez białej klatki.

---
# OGIEŃ

## firebolt
**Zwykła** (2,5 s). Dziś 3/3/2/3/3/4/4 → **3,1**. Poprawna kometka; uderzenie to ogólny plusk z rdzeniem 0,22 s.
**Nie pasuje:** iskry zbierają się równo w końcówce, a ruch jest potarciem zapałki: końcówka idzie nisko z tyłu i biczem w górę.
**Obraz:** zapałka potarta o powietrze strzela jednym długim językiem ognia.
1. Zapowiedź 0–0,16: do 0,09 tylko 3–4 pomarańczowe iskry przy końcówce; 0,10–0,16 rysa żaru po torze końcówki (wstęga na wiązkach, 0,25 st.).
2. Uwolnienie h: płomyk `flame` 1,4 st. zapala się na końcu rysy, 1 klatka `FIRE_HOT`.
3. Droga: smukły płomień 0,6 × 2,2 st., rdzeń jasny, ogon 0,18 s, bez dymu.
4. Uderzenie: **jeden język** 3 st. przechylony w kierunku lotu, żyje 0,18 s; 8 iskier dalej w tym samym kierunku. Z 10B drugi język w przeciwnym skosie.
5. Ślad: punkt żaru 0,8 st. na celu 0,6 s.
6. Dźwięk: potarcie siarki, krótkie „fsst”. Wstrząs 0, `hitstopTarget` 0,03.
Koszt 5/0/1/0 (2/1). Niska: płomyk i język.

## fireball
**Zwykła, górna granica** (8 s). Dziś 4/3/4/4/2/4/3 → **3,4**. Grzyb to dobry pomysł, ale przykrywa go pierścień, `ring` i ciężki ogon.
**Nie pasuje:** ruch dźwiga kulę **lewą** dłonią spod lewego biodra; `launch = "both"` i zbieranie są między dłońmi. Zmienić na `"l"`.
**Obraz:** kowal wyrzuca od biodra ciężką, ociekającą kulę, a ta staje dębem w grzyb ognia.
1. Zapowiedź 0–0,38: 0,10 iskra na lewej dłoni; do 0,28 kula rośnie 0,5 → 2 st. i **kapie** 3 kroplami żaru na ziemię; 0,28–0,38 pociemnienie skorupy (dym na wierzchu). Bez runy pod stopami.
2. Uwolnienie: skorupa pęka, jasne szczeliny 0,05 s, struga żaru od biodra w górę po torze dłoni.
3. Droga: kula 1,8 st., czarno-pomarańczowa, ogon 0,28 s, krople spadają co 0,06 s.
4. Uderzenie: 0–0,05 płaski rozbłysk 0,4 r; 0,05–0,20 słupek do 0,6 r; 0,15–0,55 **kapelusz** 1,2 r szeroki, spód jasny, wierzch dym. Cały promień 8 pokazuje niska fala płomieni 0,3 s.
5. Ślad: ciemny kapelusz odpływa w górę 1,2 s, 5 małych ognisk na ziemi 1,4 s.
6. Dźwięk: stęk podmuchu, głuche „whump”, ogon trzasków. Wstrząs 0,35, `hitstopTarget` 0,05.
Koszt 10/0/1/1 (3). Niska: słupek i kapelusz.

## flameWave
**Mocna** (14 s). Dziś 2/2/3/3/1/4/4 → **2,7**. Ściana ognia jedzie do przodu.
**Nie pasuje najmocniej w ogniu:** ruch to kosa: głowica idzie nisko **z prawej przez środek w lewo**, a efekt zbiera żar w obu dłoniach i pcha ścianę prosto.
**Obraz:** ognista kosa zżyna cały stożek od prawej do lewej, a za ostrzem wstaje płonące ściernisko.
1. Zapowiedź 0–0,26: głowica broni (`tip`) sypie żarem po ziemi od 0,07; od 0,19 smuga 0,4 st. nabiera 1 st. grubości.
2. Uwolnienie h: sierp zapala się od prawej krawędzi, już w ⅓ drogi (`pre`).
3. Droga h−0,04…h+0,11: **sierp** po łuku stożka 70°, promień 5–8 st., 1,2 st. nad ziemią, 2 wiązki + płomienie na czole. Pełny zasięg 8.
4. Uderzenie: za sierpem w 5 krokach (0,02 s) wstają języki 1,5 → 3 st., pochylone w lewo; wróg odlatuje, więc 10 iskier leci z nim.
5. Ślad: łuk żaru na ziemi 1,2 s, gaśnie w kolejności cięcia.
6. Dźwięk: świst kosy z prawej na lewą, zaraz ryk ognia. Wstrząs 0,2; `hitstop` 0,05 (jest kontakt z bliska).
Koszt 9/4/1/0 (2/2). Niska: sierp i 3 języki.

## emberShield
**Aura** (24 s, 8 s działania). Dziś 2/2/3/3/1/4/3 → **2,6**. Wirujące wstęgi jak w `iceBarrier` i `stormArmor`.
**Nie pasuje:** ruch wyrywa ogień z ziemi lewą dłonią i stawia **mur** przed twarzą; efekt kręci się dookoła, wyrzuca nieprawdziwy obszarowy pierścień 14 st./s.
**Obraz:** mag wyrywa spod stóp wał żaru i stawia go jak tarczę z palisady.
1. Zapowiedź: 0,165 tupnięcie, szczelina żaru w ziemi 3 st. w poprzek przed magiem; 0,225 rozżarza się.
2. Uwolnienie h: szczelina strzela w górę za lewą dłonią.
3. Droga h…h+0,07: wał rośnie 0 → 4,5 st., półkole promienia 2,2 st.
4. Uderzenie: **palisada** 7 grubych języków; skrajne niższe; przez 0,12 s jasny spód, dalej ciemne wierzchołki.
5. Aura: 0,35–0,60 języki zsuwają się do niskiego wieńca 0,8 st. przy stopach; 3 żary krążą na wysokości pasa. Widok na wroga wolny. Uderzony wręcz mag: najbliższy język liże napastnika 0,2 s.
6. Dźwięk: kamień i podmuch, potem cichy żar. Wstrząs 0,15.
Koszt 8/0/1/1 (2/0/0/1). Niska: wał, potem sam wieniec.

## pyroblast
**Mocna** (10 s, skupienie 1 s). Dziś 3/4/4/4/3/4/3 → **3,6**. Najlepsza zapowiedź ognia; wybuch to większy Fireball.
**Nie pasuje:** słońce ma 3,8 st. i jest w dłoni wyciągniętej w bok; ciało ma je ledwo utrzymać, a kula nie „ciągnie”. Emitery zapowiedzi są drogie (6).
**Obraz:** małe słońce na uwięzi wyrywa maga z ziemi, a u celu gaśnie i otwiera się koroną.
1. Zapowiedź, 1 s: kula 0,6 → 3 st. w lewej dłoni, skokami co 0,25 s (puls serca); cienkie pasma żaru ciągną po ziemi **w stronę kuli**; światło otoczenia rośnie 8 → 18 st. Ostatnie 0,08 s kula kurczy się do 2 st. i ciemnieje.
2. Uwolnienie: błysk 1 klatka, za kulą lina ognia od dłoni 3 st., zrywa się przy +0,13 (mag odrywa się od ziemi).
3. Droga: słońce 2,4 st. z czarną obwódką, ogon 5 st., gorąca smuga na ziemi pod nim.
4. Uderzenie: 0–0,07 **zapada się** do 0,8 st. (cisza); 0,07 stojąca **korona** (`rays` pionowo do kamery) 0,5 → 7 st. w 0,12 s + 8 protuberancji łukiem. Bez płaskiego pierścienia.
5. Ślad: czarna plama z żarzącym brzegiem 3 st. 1,6 s, kolumna dymu.
6. Dźwięk: narastający buczący ton, urwanie, huk z długim dołem. Wstrząs 0,45, `hitstopTarget` 0,09.
Koszt 10/2/2/1 (4/0/1/0). Niska: kula, korona.

## meteor
**Mocna** (20 s). Dziś 4/3/4/4/2/4/2 → **3,3**. Czytelne, ale koszt 15 emiterów i 6 warstw naraz.
**Nie pasuje:** ruch zarzuca hak w niebo, wisi na nim i **zrywa** głaz przy h = 0,6; efekt daje spirale wokół ciała i runę.
**Obraz:** mag ściąga z nieba skałę na płonącym łańcuchu.
1. Zapowiedź: 0,23–0,31 żarowa lina od broni w górę w stronę szczeliny (ok. 14 st. widoczne, zanika); 0,4–0,5 lina drga i się napina, z nieba sypie się żwir; na celu czytelny okrąg promienia 10.
2. Uwolnienie h: lina pęka z trzaskiem, szczelina otwiera się raz na 0,25 s.
3. Droga h…h+1,0 (z 5A 0,5): skała `fx_meteor` 4 st., długi ogon; cień pod nią rośnie 2 → 8 st. Ostatnie 0,1 s bez iskier.
4. Uderzenie: **krater**: 10 płyt ziemi (`debris` duże) odchyla się na zewnątrz po obwodzie 0,5 r, ze środka gejzer żaru 9 st., niska ściana pyłu do pełnego r.
5. Ślad: `cracks` r żarzą się 2 s, środek dymi.
6. Dźwięk: skrzyp łańcucha, gwizd, **0,05 s ciszy**, uderzenie z dołem, grad kamyków. Wstrząs 0,8, `hitstopTarget` 0,08.
Koszt 11/2/2/2 (2/2/0/1). Niska: skała, krater, okrąg.

## combustion
**Mocna** (16 s). Dziś 3/3/3/3/3/4/3 → **3,1**.
**Nie pasuje:** ruch **miażdży** ogień w pięści przy h, a otwiera dłoń dopiero przy 0,40; efekt wybucha od razu i nie ma ściśnięcia. Lewa dłoń już poprawiona.
**Obraz:** ogień na wrogu zostaje zgnieciony w pięść i wraca przez wszystkie szpary.
1. Zapowiedź 0–0,26: 3 żarowe nitki od ognia na celu do lewej dłoni; cel pokrywa się świecącymi szparami.
2. Uwolnienie h: nitki gasną, płomienie celu **wciąga do środka** w 0,06 s, w pięści jeden jasny punkt.
3. Droga: brak pocisku; między h a +0,14 cel tli się od środka ciemnym pomarańczem (obrażenia są przy h, więc przy h także mały trzask).
4. Uderzenie +0,14 (dłoń się otwiera): **9 sztywnych strug** z tułowia na boki i w górę, 4–6 st., grubość 0,5, żyją 0,16 s; każdy ładunek dokłada strugę. `sgmCombustionBurst` (`detonate`) ma ten sam kształt; złączyć, nie grać dwa razy.
5. Ślad: dym uchodzi szparami 1,2 s.
6. Dźwięk: zgniecenie skóry i syk, 0,14 s ciszy, suchy wybuch. Wstrząs 0,3, `hitstopTarget` 0,07.
Koszt 9/4/2/0 (3/3). Niska: strugi (5).

## immolate
**Mocna** (9 s, cios kończący). Dziś 4/2/3/4/3/4/4 → **3,4**.
**Nie pasuje:** zapowiedź to 0,16 s, a runa pod celem zużywa ją całą; ruch ma **drugi takt** przy 0,37–0,44 (uderzenie w dół), którego efekt nie widzi.
**Obraz:** mag wyrywa spod wroga słup ognia i wbija go z powrotem.
1. Zapowiedź 0,09–0,16: żarowa szczelina w ziemi pod celem, 2 st., bez runy.
2. Uwolnienie h: szczelina staje się białą kreską 1 klatkę.
3. Droga h…h+0,08: słup wyskakuje 0 → 12 st., promień 1,3; na końcu broni ten sam płomień.
4. Uderzenie: **słup** o postrzępionym wierzchu, 0,2 s; przy h+0,24 (0,40) spada w 0,06 s i rozlewa się na 3 st. języków przy ziemi. Poniżej 30% życia celu słup jest o 40% wyższy.
5. Ślad: komin żaru 1 st., 1 s.
6. Dźwięk: rozdarcie i ryk w górę, twarde stuknięcie w dół. Wstrząs 0,2 przy h, 0,3 przy drugim takcie; `hitstopTarget` 0,06.
Koszt 7/2/1/1 (2). Niska: słup i drugi takt.

## meteorStorm
**Popisowa** (50 s). Dziś 3/3/3/4/1/4/3 → **3,0**.
**Nie pasuje:** ruch: skok, pięść w ziemię przy 0,55, potem jeszcze 0,735 i 0,895; „każdy cios woła głaz”. Efekt wysyła wstęgi z obu dłoni w górę, ciosy są nieme, a pierwszy głaz spada ok. 1,50.
**Obraz:** trzy uderzenia pięści pękają niebo, a z pęknięć leje się płonący deszcz.
1. Zapowiedź 0,24–0,55: lewa pięść ciągnie smugę żaru w górę i w dół; okrąg 16 st. zapala się od brzegu do środka; światło otoczenia przygasa.
2. Uwolnienie h oraz +0,185 i +0,345: pod pięścią pęknięcie 2,5 st., a na niebie (26 st.) **za każdym razem otwiera się jedna szczelina** 8 / 11 / 14 st.
3. Droga +0,45…: 0,3 s ciszy, potem ukośne smugi wszystkie w **jednym kierunku**, 24 st. długie; prawdziwe skały na punktach serwera, 6 tanich smug w tle.
4. Uderzenie każdego głazu: krótka **skośna fontanna** 4 st. po stronie wylotu, dół 1,5 st.; ostatni głaz dwa razy większy i fala żaru do pełnego 16.
5. Ślad: siatka 7–8 żarzących się dołów 2 s, wspólny dym.
6. Dźwięk: trzy głuche bębny, ryk nieba, nierówna seria uderzeń, ostatnie najniższe. Wstrząs 0,2 × 3, 0,5 pierwszy głaz, 0,25 dalsze, 0,7 ostatni.
Koszt otwarcia 6/0/2/3; na głaz 6/0/1/1, najwyżej 2 naraz. Niska: jedna szczelina, skały, okrąg.

---
# LÓD

## iceShard
**Zwykła** (3 s). Dziś 2/3/2/3/3/4/4 → **3,0**. Ten sam szkielet co Fire Bolt: gather, wstęga, rozprysk.
**Nie pasuje:** ruch to pchnięcie bagnetem z twardym zatrzymaniem; efekt miękko mgli między dłońmi. `launch = "both"` jest dobry (obie dłonie na broni).
**Obraz:** bagnet z lodu, który wbija się i zostaje.
1. Zapowiedź: 0,08 jedna tafla wyskakuje przy głowicy (2 klatki), 0,16 druga; 0,16–0,20 **bezruch**.
2. Uwolnienie h: tafle zestrzelone w igłę, cienka biała krawędź 1 klatkę.
3. Droga: **igła** 0,25 × 3 st. (`fx_ice`), sztywna, bez wirowania, ogon szronu 0,12 s.
4. Uderzenie: igła wbija się i **tkwi** 1,2 st. poza tułów, kierunek lotu zachowany; 6 drobin w tył.
5. Ślad: igła pęka po 0,45 s na 3 kawałki; szron 1 st.
6. Dźwięk: suche „tk”, po chwili brzęk. Wstrząs 0, `hitstopTarget` 0,04.
Koszt 4/1/0/0 (2). Niska: igła.

## hailstorm
**Zwykła** (8 s). Dziś 3/3/3/3/2/4/3 → **3,0**.
**Nie pasuje:** (a) mgła idzie z obu dłoni, ruch łapie grad **lewą garścią** w niebie; (b) efekt fali startuje przy obrażeniach, a grad spada jeszcze 0,28 s, więc **ląduje za późno**; (c) fale są przy 0,42 / 0,92 / 1,42, ruch prowadzi dwie i kończy się przy 1,03, trzecia nie ma ręki.
**Obraz:** garść gradu rzucona o ziemię, aż pęka sama chmura.
1. Zapowiedź: 0,10–0,32 kulki lodu zbierają się w lewej dłoni; nad kołem płaska, stalowa chmura 13 st.; pierwsze ziarna wylatują **h−0,28**, by spaść w h.
2. Uwolnienie h: lewa garść uderza, z chmury leci sznur skośny od dłoni.
3. Droga: **okrągłe grudy** (`debris` w kolorze lodu, 0,5–0,9 st.), smuga krótka, nie „iskry”.
4. Uderzenie: grudy **odbijają się** raz na 1–1,5 st. i toczą. Fala 1 pas lewy, fala 2 pas prawy (broń stuka w prawo), fala 3: chmura **pęka na pół i spada cała** gęsto na środek: nie potrzebuje gestu. Wiadomość o niej daje cienka nitka od końca broni do chmury przy 0,95–1,03. Każda fala zaplanowana 0,28 s wcześniej z fali 1.
5. Ślad: biała warstwa kulek na ziemi 1,2 s.
6. Dźwięk: grzechot jak groch o blachę, fala 3 z trzaskiem chmury. Wstrząs 0,1 / 0,1 / 0,25.
Koszt 7/0/1/1 na falę (3). Niska: grudy i chmura. Obrażenia fal bez zmian.

## frostNova
**Mocna** (16 s). Dziś 4/2/4/4/2/4/3 → **3,3**. Kryształy na brzegu są dobre; rozlewa się równo i z trzema obrazami na ziemi.
**Nie pasuje:** dłonie „uniesione” i zasysana mgła; ruch **wbija broń po prawej** i lewą dłonią rozgarnia pierścień w lewo do 0,47.
**Obraz:** lodowa pieczęć: od wbitej broni pęka ziemia i wieńcem wstają kły.
1. Zapowiedź 0,2–0,34: szron spływa po drzewcu w dół; 0,26–0,34 cisza, para zamiera.
2. Uwolnienie h: w punkcie broni gwiazda pęknięć 2 st. i ostry biały błysk krawędzi.
3. Droga h…h+0,08: 6 prostych rys do pełnego promienia 10 (obrażenia obejmują już całe koło: brzeg świeci od pierwszej klatki).
4. Uderzenie h+0,05…+0,13: **wieniec** 16 kłów 2–3 st. na brzegu, wstają kolejno od prawej przez przód do lewej, razem z dłonią. Każdy sztywny, nachylony na zewnątrz.
5. Ślad: kły stoją 1,1 s, pękają w tej samej kolejności; tafla 1,6 s.
6. Dźwięk: stal w lód, seria szybkich trzasków w panoramie, cisza. Wstrząs 0,35; `hitstop` 0,05.
Koszt 8/6/1/2 (2). Niska: brzeg i 8 kłów.

## iceBarrier
**Aura** (24 s). Dziś 2/2/3/3/1/4/3 → **2,6**. Trzy wstęgi wokół ciała, jak w ogniu.
**Nie pasuje:** „klęcząca” mgła; ruch **zatrzaskuje** broń pionowo z lewej i zapiera się o nią.
**Obraz:** trzy lodowe wrota zatrzaskują się przed magiem.
1. Zapowiedź: 0,17–0,215 dwie płyty płasko przy ziemi, nieruchome.
2. Uwolnienie h: skok do pionu, pył lodu z krawędzi.
3. Droga: płyty stają co 0,02 s: lewa, środek, prawa.
4. Uderzenie: **trzy płyty** 1,6 × 4,2 st., półkole promienia 2,3, grube krawędzie; h+0,065 (kolana przyjmują cios) wszystkie drgają 0,1 st. Bez `ring`.
5. Aura: po 0,5 s płyty zwężają się do trzech łusek 0,9 st. krążących wolno (zastąpić 4 odłamki `frostward`), stopy w szronie. Cios wręcz: jedna łuska obraca się do napastnika i pęka, odrasta po 0,4 s.
6. Dźwięk: trzy głuche „tuk-tuk-TUK”. Wstrząs 0,2.
Koszt 5/6/1/1 (2). Niska: trzy płyty, potem łuski.

## glacialSpike
**Mocna** (10 s, skupienie 0,8 s). Dziś 3/3/4/4/3/4/3 → **3,4**.
**Nie pasuje:** kryształ pęcznieje jak balon, a ruch trzyma **gotowy oszczep** poziomo między dłońmi; śnieg nad głową i koło nie mają związku.
**Obraz:** oszczep z lodowca przebija cel i wyrasta za nim.
1. Zapowiedź 0,8 s: oszczep składa się z 4 segmentów co 0,2 s wzdłuż linii dłoń–dłoń, do 5 st.; po każdym cisza; mróz ciągnie po ziemi do stopy z tyłu.
2. Uwolnienie: krawędź błyska od grotu do końca, stożek szronu za barkiem.
3. Droga: oszczep 0,8 × 5 st., bez obrotu, 3 pierścienie pary co 6 st. (cząstki, nie obrazy).
4. Uderzenie: oszczep **przechodzi**, a za plecami celu w 0,05 s wyrasta **jeden ukośny kieł** 7 st. i 4 mniejsze w kierunku lotu. Zamrożony cel: kieł 9 st.
5. Ślad: kieł stoi 1,2 s w bezruchu, rysa, rozpad.
6. Dźwięk: 4 kliknięcia, gwizd, grube pęknięcie lodowca. Wstrząs 0,4, `hitstopTarget` 0,09.
Koszt 8/1/1/1 (4). Niska: oszczep i kieł.

## frozenOrb
**Mocna** (16 s, 10 fal, 20 st.). Dziś 3/3/2/3/3/4/2 → **2,9**.
**Nie pasuje:** kula **przeskakuje** 2 st. co 0,4 s, wisi 2,2 st. nad ziemią i nie toczy się. Lewa dłoń już poprawna.
**Obraz:** lodowy kamień toczy się po tafli, którą sam przed sobą rozlewa.
1. Zapowiedź 0,06–0,30: kula 1 st. w lewej dłoni w zamachu, zostawia łuk szronu.
2. Uwolnienie h: styka się z ziemią, tafla 2 st. pod dłonią.
3. Droga 3,6 s: **jedna kula** 2,4 st., środek 1,2 nad ziemią, 5 st./s bez przerw (`rollingBall`); 5 płaskich ścianek (`iceShard` na kuli) obraca się w kierunku toczenia; wchodzi od pierwszej fali w 2 st. od maga.
4. Uderzenie fali: 6 poziomych odprysków na prawdziwy promień 5, płasko, 0,12 s. Fala 10: kula staje i rozłupuje się na dwie połówki.
5. Ślad: **tor lodu** 2 st. szerokości za kulą, każdy odcinek 1,4 s (5 odcinków, cząstki płaskie).
6. Dźwięk: kamień kurlingowy, ciche stuknięcia fal, pęknięcie na końcu. Wstrząs 0; ostatnia 0,15.
Koszt 9/0/1/1 (2). Niska: kula i tor.

## deepFreeze
**Mocna** (20 s). Dziś 3/2/4/4/1/4/4 → **3,1**.
**Nie pasuje:** nitki z obu dłoni; ruch **chucha** z lewej dłoni przy ustach i zamiera na jednej nodze.
**Obraz:** jeden zimny oddech zamyka wroga w bloku lodu.
1. Zapowiedź: 0,07–0,15 obłoczek w miseczce lewej dłoni; 0,25 wdech: mgła **cofa się** do ust; 0,28–0,34 nic.
2. Uwolnienie h: biały stożek oddechu od dłoni.
3. Droga h…+0,06: pasmo pary 1 → 3 st. do celu (przy h krawędzie celu już białe, bo skutek jest natychmiast).
4. Uderzenie: **prostopadłościenna bryła** 3,5 × 6 st. z 8 dużych tafli, składa się z dołu do góry w 0,10 s i staje. Cel widoczny w środku (przezroczystość 0,45). Boss: tylko do pasa.
5. Ślad: bryła trwa tyle co skutek zamrożenia (3–4 s), rysy w ostatnich 0,4 s; wrogowi nic nie zasłania celu, bo jest w nim.
6. Dźwięk: wydech, narastający trzask, głuche zamknięcie, **cisza**. Wstrząs 0,2, `hitstopTarget` 0,08 i mag też stoi (ruch ma pauzę 0,42–0,52).
Koszt 6/0/1/1 (3). Niska: bryła.

## shatter
**Mocna** (9 s, cios kończący). Dziś 3/3/3/3/2/4/3 → **3,0**.
**Nie pasuje:** mróz na prawej pięści; ruch wbija **głowicę broni** oburącz w h, stoi do 0,33 i dopiero przy 0,39 wyrywa.
**Obraz:** czekan siedzi w lodzie, rysy idą po ciele, szarpnięcie i cała tafla się sypie.
1. Zapowiedź 0,14–0,26: jeden ostry refleks jedzie po głowicy do grotu.
2. Uwolnienie h: biały punkt wbicia, suchy trzask (to jest chwila obrażeń, musi być wyraźna).
3. Droga h…+0,11: **pionowa pajęczyna rys** (`cracks` stojąco) rozrasta się na celu 1 → 5 st. w 3 skokach.
4. Uderzenie +0,13: **wachlarz 9 dużych tafli** 1–2 st. leci w prawo i w górę za bronią, każda obraca się wolno, błyska krawędzią raz. Zdarzenie `shatter` (rozbite zamrożenie): 16 tafli i drugi rząd; połączyć z `sgmShatterBreak`.
5. Ślad: odłamki leżą 0,9 s i topnieją; pył 0,8 s.
6. Dźwięk: „tk”, seria pęknięć, rozbita szyba. Wstrząs 0,15 + 0,35; `hitstop` 0,07 w h.
Koszt 7/0/1/2 (1). Niska: pajęczyna, 5 tafli.

## blizzard
**Popisowa** (50 s, 8 fal). Dziś 3/2/3/3/2/4/2 → **2,7**.
**Nie pasuje:** wiruje jak `tempest`, obraz i wstęgi w przeciwne strony; ruch to **trzy coraz szersze podmuchy**: prawo, lewo (h = 0,55), prawo (0,82).
**Obraz:** ściana zamieci zmiata koło na przemian z dwóch stron, aż świat stanie.
1. Zapowiedź: 0,15 podmuch 3 st. przy magu w lewo; 0,38 w prawo 6 st.; śnieg na celu leci poziomo; na 0,08 s przed h wiatr ustaje.
2. Uwolnienie h: pas śniegu szerokości całego koła rusza w lewo.
3. Droga fali 0,30 s: **ukośna ściana** 24 × 5 st. z 4 poziomych pasów (wiązki 1,2–2 st., `emission` 0,4) i 30 płatków `snowflake` lecących równolegle; nie ma spirali.
4. Uderzenie: fale na przemian lewo / prawo; każda zostawia szron o pas wyżej na wrogach. **Fala 5** (zamrożenie): wiatr urywa się, 0,12 s ciszy, cały śnieg zawisa w powietrzu, tafla 12 st. zapala się; fale 6–8 pełna siła.
5. Ślad: biała ziemia i zaspy przy krawędzi, 2 s; ostatnie płatki opadają prosto.
6. Dźwięk: wycie z panoramą, cisza w fali 5, trzask tafli. Wstrząs 0,3 na start, 0,45 fala 5, reszta 0,08.
Koszt 8/4/1/2 na falę (3/2). Niska: 2 pasy, płatki, obraz koła. Środek koła przejrzysty, pasy niżej niż 5 st. nie kryją telegrafów dłużej niż 0,2 s.

---
# BURZA

## lightningBolt
**Zwykła** (2,5 s). Dziś 3/3/3/3/2/4/3 → **3,0**. Dopracowany kolor; uderzenie spada z góry jak mały `thunderStrike`.
**Nie pasuje:** ruch **krzesze iskrę** ukosem z prawej góry i zatrzymuje się przy ciele; ładowanie wisi przez 0,16 s w dłoni, piorun w celu bije pionowo.
**Obraz:** krzesiwo: jeden zygzak wyskakuje z powietrza i przechodzi wroga na wylot.
1. Zapowiedź: do 0,12 prawie nic (2 iskry przy głowicy); 0,12–0,16 ukośna rysa po torze.
2. Uwolnienie h: gwiazda 7 iskier 1 st. w miejscu zatrzymania (`launch "r"` zostaje).
3. Droga: **zygzak** 3 odcinki, 6 st. długi, przeskakuje w 3 pozycjach zamiast płynąć; między skokami 1 ciemna klatka.
4. Uderzenie: **widełki** za plecami celu: 3 wiązki 3–4 st. w kierunku lotu. Usunąć pionowy piorun i `cracks`.
5. Ślad: 2 spóźnione trzaski na ciele, +0,12 i +0,25.
6. Dźwięk: klik krzemienia, krótki trzask. Wstrząs 0, `hitstopTarget` 0,03. 10B: drugi zygzak lustrzany.
Koszt 4/6/1/0 (1/2). Niska: zygzak, jedne widełki.

## chainLightning
**Zwykła, górna granica** (8 s). Dziś 3/2/3/4/1/4/3 → **2,9**.
**Nie pasuje:** kula w odrzuconej prawej dłoni, łącza wychodzą z dłoni i są prostymi piorunami; ruch to **bicz** głowicą z prawego biodra, przeciągnięty w lewo (0,34).
**Obraz:** bicz z pioruna strzela końcówką, owija się i biegnie do następnego.
1. Zapowiedź 0,09–0,26: za głowicą ciągnie się zwisający sznur iskier 3 st., opóźniony o 0,06 s.
2. Uwolnienie h: końcówka `tip`, trzask 1 klatka.
3. Droga: pierwsze łącze to **wygięty łuk** (strzałka 20% długości, 3 odcinki, 0,16 s); start łączy = `tip` u maga.
4. Uderzenie: na każdym wrogu pętla 1,2 st. wokół tułowia, 0,10 s, potem łącze dalej co 0,06 s; łuki na przemian w lewo i w prawo. Ostatni cel: pętla pęka 5 iskrami.
5. Ślad: łącza dogasają od maga do końca, 0,25 s.
6. Dźwięk: świst, strzał bicza, coraz wyższe trzaski na skokach. Wstrząs 0,1, `hitstopTarget` 0,03 na pierwszym.
Koszt 5/8/1/0 na szczyt: łącze ma 4 wiązki, naraz najwyżej 2 (1/3). Niska: sam łuk.

## staticShock
**Mocna** (12 s, zwarta). Dziś 3/3/3/3/3/4/3 → **3,1**.
**Nie pasuje:** iskry siedzą też w prawej dłoni przy biodrze; prawa strona jest teraz **uziemieniem**: broń nisko z tyłu. Efekt miga 3 razy od razu, a ruch trzyma do 0,34 i ma drgnięcia przy 0,40 / 0,46 / 0,52.
**Obraz:** palec dotyka klamki: krótki most iskry i sieć prądu oplata ciało.
1. Zapowiedź 0,1–0,26: włoski iskier na lewej dłoni za uchem, rosnące; 0,215 cisza.
2. Uwolnienie h: jedna kreska od lewej dłoni do celu, najcieńsza i najjaśniejsza ze wszystkich.
3. Droga: most **trzyma się** do +0,08, drga w miejscu; druga krótka kreska od broni w ziemię za magiem.
4. Uderzenie: **siatka** 6 łuków po obrysie tułowia i kończyn celu, zaciska się 1,8 → 1,2 st.; +0,14, +0,20, +0,26 przeskakuje na nowy układ (równo z drgnięciami maga), potem rzadko do końca ogłuszenia 0,8 s.
5. Ślad: 3 iskry spadają z palców.
6. Dźwięk: „pstryk”, przytrzymany bzyk, dwa echa. Wstrząs 0,15, `hitstopTarget` 0,08.
Koszt 4/8/1/0 (2/2). Niska: most i 3 łuki.

## stormArmor
**Aura** (24 s, 10 s). Dziś 3/2/3/3/2/4/3 → **2,9**.
**Nie pasuje:** pioruny biegną **z ziemi do ciała**, dysk przy stopach; ruch zwija się wokół ładunku i wybucha **z piersi na zewnątrz** w powietrzu, ląduje przy 0,53.
**Obraz:** burza wyrywa się z piersi do pięści i stóp i zostaje na kościach.
1. Zapowiedź 0,09–0,28: węzeł iskier 1,2 st. zaciśnięty na piersi, coraz szybszy; ostatnie 0,05 s ciemny.
2. Uwolnienie h: błysk piersi 0,05 s.
3. Droga: **czteroramienna gwiazda ciała**: 4 grube łuki pierś → lewa pięść, prawa pięść, obie stopy, trzymają się dłoni do 0,37. Kształt daje sylwetka, nie znak: łuki nierówne i zagięte.
4. Uderzenie +0,25 (lądowanie): łuki schodzą przez stopy w ziemię, 4 rysy 3 st.
5. Aura: co 0,6–0,9 s jeden łuk po kościach (przedramię, łydka, obojczyk), pięści tlą się fioletem. `StatusAuras.stormArmor` ma błękit `#8FD3FF`: zmienić na fiolet burzy. Oddany cios: łuk z najbliższej pięści.
6. Dźwięk: narastający brzęk, rozerwanie, ciche tyknięcia. Wstrząs 0,15 przy lądowaniu.
Koszt 5/8/1/0 (2). Niska: 4 łuki.

## thunderStrike
**Mocna** (9 s). Dziś 4/3/4/4/3/4/2 → **3,4**. Piorun czytelny, ale 12 emiterów i runa.
**Nie pasuje:** piorun spada przy **h+0,5** (0,92 s), mag od 0,80 puszcza piorunochron i wstaje, więc między wbiciem a gromem brak związku. Czasu nie ruszamy: 0,5 s trzeba **wypełnić biegiem**.
**Obraz:** wbity piorunochron woła, niebo schodzi do ziemi po stopniach i trafia.
1. Zapowiedź: 0,12–0,19 cienka kreska od broni do celu (nazwany); 0,31 iskry na szczycie; chmura 6 st. nad celem.
2. Uwolnienie h: kopnięcie iskier u stopy piorunochronu.
3. Droga h…+0,48: rysa prądu **biegnie po ziemi** od maga do celu (dociera +0,42), a z chmury schodzi blady **zwiastun** w 4 stopniach: +0,10 / 0,20 / 0,30 / 0,40, po 7 st. Z celu wychyla się iskra 2 st. w górę; +0,45…+0,50 ciemno.
4. Uderzenie +0,50: **pionowy pień** 34 st., rdzeń 1 st., poświata 3, błysk, 0,05 s przerwy, drugi mocniejszy; od stóp celu 5 **korzeni** 4–7 st. po ziemi.
5. Ślad: korzenie tlą się 1 s, z czubka broni maga ulatuje dymek (wstający mag jest częścią obrazu: „już po robocie”).
6. Dźwięk: stuk drzewca, tykanie stopni, cisza, huk o 0,03 s po błysku i długi grzmot. Wstrząs 0,5, `hitstopTarget` 0,08.
Koszt 6/8/2/1 (2/2). Niska: pień, 2 korzenie, rysa.

## firewall
Thunderstorm, „Burza”. **Mocna** (22 s, 10 piorunów, 5 s). Dziś 3/3/3/3/3/4/4 → **3,3**.
**Nie pasuje:** ruch **miesza chmurę** nad głową (prawo, tył, lewo = zgodnie z zegarem z góry), a chmura stoi; lewa dłoń ma iskry bez powodu; koło na ziemi jak w innych.
**Obraz:** mag zamieszał niebo jak kocioł i kocioł kipi piorunami.
1. Zapowiedź 0,13–0,36: za głowicą ciągnie się pasmo ciemnej chmury, pełne koło; nad celem zawiązuje się ten sam ruch.
2. Uwolnienie h: broń i lewa dłoń wskazują chmurę, przeskok jednej iskry 14 st.
3. Droga: **obracająca się tarcza chmur** 12 st. promienia na 14 st. wysokości, z ciemną dziurą 3 st., 0,6 rad/s w stronę ruchu; brzeg chmury rozświetla się 0,15 s przed każdym piorunem po stronie, z której uderzy (rytm 0,5 s jest znany).
4. Uderzenie: cienki piorun ze **zmiennego miejsca brzegu**, ukośny; u celu gwiazda iskier 1,5 st. Pierwszy (0,50) grubszy.
5. Ślad: mokre refleksy (`glow` płaskie, 0,4 st.), deszcz 5 s; chmura rozsuwa się od środka.
6. Dźwięk: szum deszczu, daleki pomruk, suche trzaski w różnej wysokości. Wstrząs 0,2 pierwszy, 0,06 reszta.
Koszt pola 5/0/0/1 + piorun 4/5/1/0 (2/1). Niska: tarcza chmur (4 kłęby) i pioruny.

## ballLightning
**Mocna** (18 s, 8 fal, 16 st.). Dziś 3/2/3/3/2/4/3 → **2,9**.
**Nie pasuje:** łuki między dłońmi, choć prawa trzyma broń z tyłu; kula w dłoni 1,5 st., a ruch pcha **głaz** lewą dłonią i całym ciałem; kula potem skacze co 2 st.
**Obraz:** kula burzy toczy się na własnych nogach z piorunów.
1. Zapowiedź: 0,14 iskra przy lewej dłoni na wysokości brzucha; 0,31 kula 2,5 st. przed lewą dłonią, dwa druty prądu z niej w ziemię: ciężar.
2. Uwolnienie h: ściska się na dłoni do owalu i odskakuje.
3. Droga 3,5 s: jedna kula 2,6 st., płynnie 4 st./s (`rollingBall`); ciemne wnętrze, jasna popękana skorupa.
4. Uderzenie fali: **3 nogi-łuki** stają dalej w kierunku marszu (na prawdziwym promieniu 4), jak kroki pająka, 0,15 s; co falę zamiana stron. Finał: kula kurczy się 0,10 s, 6 nóg naraz, pęka; bez białej kuli blasku.
5. Ślad: ślady kroków 0,6 st. żarzą się 0,8 s.
6. Dźwięk: transformator idzie w panoramie, tupnięcia trzasków, na końcu „bzz–TRZASK”. Wstrząs 0; finał 0,3.
Koszt 5/6/1/0 (2/2). Niska: kula, jedna noga.

## lightningLance
**Mocna** (9 s, cios kończący). Dziś 3/3/4/4/3/4/4 → **3,6**. Czysta, mocna linia; brak drugiej warstwy kształtu.
**Nie pasuje:** środek dłoni zamiast **grotu broni**; ruch trzyma wyprostowaną linię do 0,40, wiązka gaśnie wcześniej.
**Obraz:** mag i kopia to jedna prosta, która przebija powietrze z trzema obręczami.
1. Zapowiedź 0,10–0,26: cienka blada linia celu 26 st., gruba 0,1; iskry płyną po niej **wstecz** do broni; ostatnie 0,04 s gaśnie.
2. Uwolnienie h: grot rozbłyska, linia ma od razu całą długość.
3. Droga: idealnie **prosta kopia**, szerokość 3 (prawdziwa) → 0,6 przy końcu, jasna krawędź po obu stronach, środek `STORM_DEEP`.
4. Uderzenie: 3 **stojące obręcze** prostopadłe do kopii na 6 / 13 / 20 st., otwierają się 0,5 → 3 st. kolejno co 0,02 s; każdy przebity wróg ma 6 iskier w kierunku kopii.
5. Ślad: kopia zwęża się do włosa i trzyma do +0,14 (tyle co poza), rysa na ziemi 26 st. 0,6 s.
6. Dźwięk: dzwon stali i trzask w jednym. Wstrząs 0,35, `hitstopTarget` 0,07.
Koszt 5/5/2/3 (1/1). Niska: kopia, jedna obręcz.

## tempest
**Popisowa** (50 s, 12 piorunów). Dziś 3/2/3/3/1/4/4 → **2,9**. Zbyt podobna do `firewall`: chmura, obraz na ziemi, pioruny.
**Nie pasuje:** wstęgi wokół ciała; ruch **łapie piorun lewą dłonią**, wisi na nim 1,6 st. nad ziemią (h = 0,55) i zrywa go przy 0,71–0,78. Obraz kręci w prawo, wstęgi w lewo.
**Obraz:** mag wisi na linie z błyskawicy, zrywa niebo i oko cyklonu zamyka pole.
1. Zapowiedź 0,16–0,55: cienki piorun schodzi do lewej dłoni (0,31), **lina** 22 st. trzyma ją i gęstnieje; niebo nad kołem ciemnieje; 0,50–0,55 lina gaśnie do włosa.
2. Uwolnienie h: lina napina się prosto, błysk; pierwszy krąg wiatru odchodzi od maga.
3. Droga: przy h+0,20 lewa pięść ściąga linę: ta pęka od góry, a na brzegu koła opada **mur oka cyklonu**: pierścień chmury promienia 12, wysokość 2–5 st. na ziemi, przejrzysty środek, obrót w jednym kierunku.
4. Uderzenie: pioruny biją **parami od przeciwnych stron muru** do jednego celu (V), co 0,35 s; co czwarty trzykrotnie szerszy w poświacie. Ostatni: cały mur błyska, 0,10 s ciszy, zapada się do środka.
5. Ślad: pierścień mokrego pyłu 1,8 s, pojedyncze trzaski.
6. Dźwięk: szarpnięta struna, wiatr dookoła, grzmoty przyspieszające, na końcu implozja. Wstrząs 0,35 przy zerwaniu, 0,5 pierwszy piorun, 0,1 reszta, 0,6 koniec.
Koszt pola 6/0/0/1 + piorun 3/6/1/0 (2/3). Niska: lina, 6 kłębów muru, jeden piorun z pary.

---
# ARKANA

## blink
**Mocna** z odnowienia (12 s), w skali zwarta. Dziś 4/3/3/4/3/4/3 → **3,4**. Jeden z lepszych pomysłów.
**Nie pasuje:** ruch przed skokiem tylko się składa (bez kierunku), po nim **nurkuje przez dziurę** i hamuje do 0,31; efekt wyjścia to stojąca szczelina bez hamowania.
**Obraz:** mag znika w zszytej szczelinie i wypada z drugiej głową naprzód.
1. Zapowiedź 0–0,10: światło sylwetki ściąga się w pionową kreskę 4 st.
2. Uwolnienie h: szczelina wejścia zaszywa się od góry i dołu w 0,06 s.
3. Droga: 3 cienkie nitki po ziemi z punktu do punktu, 0,10 s, bez grubej smugi.
4. Uderzenie: wyjście to **szczelina** 5 × 1,6 st., krawędzie `ARC_PALE`, ciemne `ARC_DEEP` wnętrze, stoi **poprzecznie do skoku**; mag wypada z niej do 0,15.
5. Ślad: dwie smugi hamowania pod stopami i końcem broni 3 st., 0,5 s; szczelina zamyka się przy +0,25.
6. Dźwięk: zassanie, cisza 0,03, dmuchnięcie i szuranie butów. Wstrząs 0.
Koszt 5/4/1/1 (1/1). Niska: dwie szczeliny.

## manaShield
**Aura** (40 s, 8–20 s). Dziś 3/2/3/3/1/4/3 → **2,7**.
**Nie pasuje:** ramiona w górę i runa nad głową (dodatkowo wygląda jak aureola: **usunąć**); ruch **pochyla czoło do broni** i myśl wypływa.
**Obraz:** myśl rozchodzi się z czoła i zamyka w obręczach mosiężnego globusa nieba, tylko ze światła.
1. Zapowiedź 0,15 wdech: drobiny odpływają od ciała; 0,21–0,28 wracają **do czoła**, jedna iskra między czołem a bronią.
2. Uwolnienie h: iskra gaśnie, 0,05 s nic.
3. Droga +0,05…+0,19: z czoła rozwija się bańka 0 → 2,8 st.
4. Uderzenie: **trzy skrzyżowane obręcze** (`ring`, stojące) pod różnym kątem, 0,1 st. cienkie, każda zapala się osobno i zatrzaskuje na swoim torze.
5. Aura: dwie obręcze obracają się bardzo wolno, przezroczystość 0,6; zastępują `fx_shield` i 3 gwiazdki. Cios: obręcz po stronie ciosu błyska i zwalnia; spadek many: jaśnieją rzadziej.
6. Dźwięk: wciągnięty oddech, trzy ciche tony szkła. Wstrząs 0.
Koszt 4/0/1/3 (2/1). Niska: dwie obręcze.

## evocation
**Aura / kanał popisowy** (120 s, 3 s). Dziś 3/1/3/4/2/4/3 → **2,9**. Runy orbitują tak jak w `manaShield`.
**Nie pasuje:** ruch **unosi maga za pierś** 1,3 st. i oddycha: fala 0,40–1,40 i mniejsza 1,40–2,00; efekt pulsuje równo co 0,5 s i nie ma zapowiedzi przed 0,40.
**Obraz:** deszcz pada w górę: krople many odrywają się od ziemi i niosą maga.
1. Zapowiedź 0,14–0,40: (z `castFx`) koło 5 st. pod stopami, kropelki leżą na nim i drżą; 0,27 pierwsze się odrywają.
2. Uwolnienie h: wszystkie puszczają naraz.
3. Droga: 7 **pionowych strug kropel w górę** na obwodzie 2,6 st., 0 → 7 st., cienkie; pod piersią ciepły punkt.
4. Uderzenie = oddech: przy 0,90 (dłonie do piersi) i drugi raz w małej fali krople **stają w powietrzu 0,08 s** i wpadają w pierś z trzech wysokości. Takty liczyć z pętli ruchu (jak klucze), nie co 0,5 s.
5. Ślad: koniec 2,42 (lądowanie): reszta kropel spada zwykłym deszczem, kręgi na ziemi 0,6 s. Przerwanie: spadają od razu.
6. Dźwięk: deszcz puszczony wstecz, dwa oddechy, plusk na końcu. Wstrząs 0.
Koszt 6/4/1/2 (3/0/0/1). Niska: koło, 4 strugi.

## arcaneDischarge
**Zwykła** (6 s). Dziś 4/3/3/4/3/4/4 → **3,6**. Dobre: liczba pocisków = ładunki.
**Nie pasuje:** ładunki krążą przy końcówce; ruch zagarnia je oburącz (0,14) i **miażdży na prawym biodrze** (0,26–0,34), potem kopie magiem do tyłu do 0,47.
**Obraz:** garść gwiazd odpalona z biodra jak armata.
1. Zapowiedź: 0,14–0,26 każdy ładunek leci osobną nitką do prawego biodra; 0,34–0,40 zbite w jeden punkt, ciemno.
2. Uwolnienie h: stożek `ARC_PALE` 2 st. z broni i **podmuch w tył** za magiem 3 st.
3. Droga: **wachlarz 2–7 cienkich strzał** otwiera się na 5 st. w bok i zbiega w cel; równe odstępy (geometria, nie rój).
4. Uderzenie: strzały wpadają co 0,02 s w jeden punkt; po ostatniej punkt otwiera się w małe koło kresek 1,5–3 st. zależnie od ładunków. Bez runy na ziemi.
5. Ślad: tory strzał blakną 0,25 s.
6. Dźwięk: zgniecenie, głuche działo, szybkie „tik-tik-tik-TON”. Wstrząs 0,1 + 0,02 na ładunek, `hitstopTarget` 0,04.
Koszt 4/7/1/0 (1/3). Niska: 2–3 strzały, koło.

## counterspell
**Mocna** z odnowienia (14 s), w skali zwarta. Dziś 1/1/2/3/1/2/4 → **2,0**. Najsłabsza: płomienie Fire Bolt w błękicie i pociski Arcane Discharge.
**Nie pasuje:** ruch to otwarta **lewa** dłoń „Dość!” i zatrzymanie, przy 0,335 dłoń gasi czar w dół. Efekt nie zna dłoni.
**Obraz:** krąg cudzego czaru zatrzaskuje się jak powieka.
1. Zapowiedź 0,085–0,16: przed lewą dłonią cienki otwarty łuk ¾ koła, 1,2 st.
2. Uwolnienie h: łuk domyka się i rusza; z broni sama iskra (serwerowy pocisk zostaje przy `weapon`).
3. Droga: **płaska obręcz** 1,2 st. lecąca czołem, bez ogona gwiazd.
4. Uderzenie: przed celem obręcz 4 st. **zatrzaskuje się w poziomą kreskę** w 0,08 s i kreska pęka w środku. Udane przerwanie: po 0,06 s ciszy obie połówki opadają jak zbita szyba, na celu drobna zamknięta kreska przez czas blokady. Bez trafionego czaru sama kreska.
5. Ślad: brak poza znakiem; **pustka jest pomysłem**.
6. Dźwięk: urwanie wszystkiego, „klap”, cisza 0,1 s, szkło tylko przy sukcesie. Wstrząs 0,1, `hitstopTarget` 0,06.
Koszt 3/2/1/1 (1/2). Niska: obręcz i kreska. Potrzebna wiadomość o udanym przerwaniu po stronie klienta (sprawdzić, czy zdarzenie niesie wynik).

## arcaneTorrent
**Popisowa** (25 s, promień 4 s). Dziś 3/2/3/4/3/4/3 → **3,1**. Promień dobry, brak zapowiedzi, siła prawie stała, a obok gra ogólny `beam`.
**Nie pasuje:** broń zapiera się przy **lewym biodrze**, promień odpycha maga (0,36), mag go łapie (0,50); efekt o tym nie wie.
**Obraz:** wąż strażacki z czystej many, który z każdą sekundą trudniej utrzymać.
1. Zapowiedź 0,10–0,25: (z `castFx`) wszystko w promieniu 4 st. cofa się do lewego biodra; 0,20–0,25 cisza.
2. Uwolnienie h: rura rusza cienka 0,6 st., w 0,08 s ma 2 st.
3. Droga: **strumień** 2 → 3,8 st.: ciemny korpus, 2 jasne włókna skręcone wokół (nie spirala gwiazd), a w nim co 0,5 s **zgrubienie** płynie od broni do celu i dociera na takt obrażeń.
4. Uderzenie: na celu rozbryzg w tył w kształcie parasola 3 → 6 st.; przy tyknięciach 3–8 rośnie. Broń drży, z tyłu maga odrzut drobin.
5. Ślad: koniec od broni: strumień ucieka do celu w 0,12 s, resztki krążą 0,8 s.
6. Dźwięk: niski szum wody z tonem idącym w górę z taktami, urwanie. Wstrząs 0,08 na takt, ostatni 0,3.
Koszt 7/6/1/0 (3). Niska: korpus, jedno włókno. Usunąć `beam` z listy.

---
# ŻYWIOŁ BRONI (Niszczyciel) I RUNY

## elementalVortex
**Mocna** (12 s, 10 fal). Dziś 3/3/3/3/3/4/2 → **3,0**.
**Nie pasuje:** ciało i wstęgi (`helix`) kręcą się w **prawo**, a obraz `swirl` ma `spin = 3`, czyli w lewo: zmienić na **−3**. Wstęgi zaczynają się co falę w miejscu, zamiast wychodzić z broni; po 0,74 mag stoi, wir trwa do 3,9 s. Cztery kolory niezależnie od broni rozmywają żywioł.
**Obraz:** piruet nawija na maga cztery wstęgi, które dalej tańczą same.
1. Zapowiedź 0,1–0,3: 4 krótkie pasma przy ziemi po lewej, zwinięte jak sprężyna.
2. Uwolnienie h: jedna wstęga wychodzi z **broni po prawej** (`pre` 0,05).
3. Droga: **cztery wstęgi** jako ciągły wir (jeden układ na cały czas, nie nowy co falę), promień 2 → 7, wysokość 0,5–5 st., 3 rad/s w prawo; główna w kolorze broni 0,7 st., trzy pozostałe cienkie 0,2.
4. Uderzenie fali: zewnętrzna krawędź na 7 st. błyska kolejną ćwiartką, 3 drobiny żywiołu na wroga. Ostatnia fala: wstęgi puszczają i odlatują po stycznej.
5. Ślad: spirala na ziemi 0,8 s, materiał żywiołu.
6. Dźwięk: płótno na wietrze, 10 lekkich tyknięć, puszczenie. Wstrząs 0; koniec 0,15.
Koszt 7/6/1/1 (0/4). Niska: główna wstęga, obraz.

## cataclysm
**Popisowa** (30 s, 5 fal, przyciąga). Dziś 3/3/4/3/2/4/1 → **2,9**. Za drogo: 15 emiterów, 4 wiązki, 3 obrazy; z `meteor` wygląda jak Meteor.
**Nie pasuje:** ruch rozpościera się nad kołem i **zgarnia je w jeden punkt** (lej), przy 0,775–0,83 wbija; efekt otwiera szczelinę na niebie i nie pokazuje przyciągania. Skała spada 0,2 s po fali, a obrażenia są przy fali.
**Obraz:** ziemia zapada się lejem i wszystko spływa do jednego punktu.
1. Zapowiedź 0,29–0,60: krawędź koła 12 st. pęka, ku środkowi suną kamienie i pył; światło otoczenia gaśnie do środka.
2. Uwolnienie h: lej łapie, 0,08 s bez dźwięku i cząstek.
3. Droga h…+0,20: **lej**: 8 pasów pyłu i żywiołu spływa po łuku do środka, tym szybciej, im bliżej; ziemia udaje głębię ciemnym `glow`em o `emission` 0.
4. Uderzenie: każda fala przy obrażeniach daje w środku **kieł żywiołu w górę**: ogień jęzor 8 st., lód kolumna, piorun pień z dołu do góry, trucizna bąbel, arkana słup linii; fale rosną 5 → 12 st. Skała tylko w pierwszej fali (na nią przypada cios broni +0,2) i ostatniej.
5. Ślad: lej wypełnia się pyłem 2 s, pęknięcia skierowane do środka.
6. Dźwięk: odwrócony grzmot, cisza, 5 coraz niższych uderzeń. Wstrząs 0,25 rosnąco do 0,7 na ostatniej.
Koszt 10/4/2/3 (3/0/0/2). Niska: pasy leja, kieł.

## elementalBurst
**Zwykła** (4 s, ładunki; bardzo częsta). Dziś 1/2/2/3/1/2/2 → **1,9**. W całości Fireball, także z bronią lodu i pioruna.
**Nie pasuje:** `sgmFireballCast` stawia runę i kulę ognia między dłońmi; ruch **nabiera** głowicą przy lewym kolanie i chlusta bekhendem w prawo do góry.
**Obraz:** mag chlusta żywiołem jak wodą z wiadra.
1. Zapowiedź 0,06–0,34: w dole przy lewym kolanie między głowicą a dłonią rośnie kałuża żywiołu 0,5 → 1,2 st.
2. Uwolnienie h: struga po torze broni od lewego dołu, 0,05 s.
3. Droga: nieregularna bryła 1 st. z 3 kroplami po bokach, lot lekko łukiem.
4. Uderzenie: **korona rozbryzgu**: 7 zagiętych języków po obwodzie 5 st., wyższe po stronie wylotu, 0,16 s. Materiał: ogień płomień; lód zastyga w pół ruchu na 0,4 s; piorun rozchodzi się 7 łukami po ziemi; trucizna krople; arkana 7 kresek.
5. Ślad: mokra plama żywiołu 0,7 s, 5 st.
6. Dźwięk: chlust + krótki głos żywiołu. Wstrząs 0,1, `hitstopTarget` 0,03.
Koszt 5/2/1/1 (2). Niska: korona. Wariant 10A: małe korony, nie kule.

## weaveRune
**Zwykła** (6 s, runa 20 s). Dziś 1/1/1/3/1/2/4 → **1,9**. Mgła lodu + ogólny błysk, pierścień i iskierki; runa pojawia się znikąd.
**Nie pasuje:** ruch **rysuje koło** lewą ręką nad głową (0,18–0,305) i wciska je dłonią w ziemię w h.
**Obraz:** palec rysuje w powietrzu krąg, dłoń wciska go w ziemię jak pieczęć w wosk.
1. Zapowiedź 0,09–0,305: lewa dłoń zostawia **świecącą linię** po swoim torze, koło 1,6 st. domyka się w 0,305.
2. Uwolnienie h: małe koło spada z dłoni; w miejscu runy ziemia ugina się (ciemny dysk 1 klatka).
3. Droga: jedna iskra skacze z dłoni do punktu runy w 0,05 s (punkt bywa 30 st. dalej).
4. Uderzenie: **wyciśnięta pieczęć**: krąg 6 st. pali się w 4 ćwiartkach co 0,03 s, brzeg wystaje pyłem na boki, środek zapala się ostatni.
5. Trwanie 20 s: spokojny krąg, puls co takt tylko brzegiem, lekki (0,15 przezroczystości); sojusznik w środku ma nitkę światła od brzegu do stóp. Przy 3 runach naraz wspólny limit obrazów: wewnętrzny znak tylko przy najbliższej.
6. Dźwięk: skrobnięcie kredy, stempel, ciche buczenie. Wstrząs 0,1.
Koszt 4/1/1/2 (1/3). Niska: sam krąg. Cząstki w materiale broni.

## wovenShields
**Aura** (30 s, 3–4 sojuszników). Dziś 1/1/2/3/1/2/3 → **1,9**. Ice Barrier na magu, ogólna tarcza na drużynie.
**Nie pasuje:** ruch to **igła i nić**: przewleczenie nisko, naciągnięcie długiego skosu od lewej dłoni nisko do broni wysoko, przy 0,48 lewa dłoń oddaje koniec.
**Obraz:** jedna napięta nić zszywa drużynę we wspólny splot.
1. Zapowiedź 0,055–0,28: broń przeciąga świetlną nitkę z lewa przez środek; dłoń łapie koniec.
2. Uwolnienie h: nić napina się między lewą dłonią a bronią, drży jak struna.
3. Droga h…+0,20: z lewej dłoni nić biegnie **od sojusznika do sojusznika** (0,05 s na odcinek), wraca do maga.
4. Uderzenie: na każdym **ukośna krata nici** 6 linii w poprzek tułowia (2 × 3), zaciąga się od dołu w 0,12 s. Sam mag (bez drużyny): krata podwójnie gęsta.
5. Aura 8 s: 2 nitki kraty żywe przy barku i biodrze; cios zrywa jedną, koniec tarczy pruje się od dołu. Zastąpić ogólną kopułę u sojuszników.
6. Dźwięk: szarpnięta struna na każdego, wyższy ton z każdym kolejnym. Wstrząs 0.
Koszt 4/8/1/0 (1/2); u sojuszników po 2 wiązki i 1 emiter, najwyżej 3 w pełnej wersji. Niska: nić i jedna para linii. Kolor nici = żywioł broni.

## sealCage
**Mocna** (24 s, klatka 4 s, koło 8). Dziś 1/1/3/3/1/2/3 → **2,0**. To Frost Nova w kolorze broni; gracz nie widzi, że jest **zamknięty**.
**Nie pasuje:** ruch zatrzaskuje dwa skrzydła bramy (h = 0,34), dociska (0,42) i opuszcza rygiel poziomo (0,52–0,57); efekt pokazuje rozlany szron.
**Obraz:** dwie połowy żelaznej bramy ze światła zatrzaskują się, spada rygiel.
1. Zapowiedź 0,065–0,34: po obu stronach koła leżą dwa półkręgi, uchylone o 30°, sunące za rękami.
2. Uwolnienie h: półkręgi zderzają się przed magiem i po przeciwnej stronie, dwa krótkie błyski w miejscach styku.
3. Droga h…+0,08: z brzegu wyskakują **pręty** 7 st., od styków ku bokom.
4. Uderzenie: **krata**: 8 pionowych prętów na promieniu 8, górą otwarta (kamera widzi środek); +0,18…+0,23 rygiel: pozioma obręcz spada z 7 na 3,5 st. i staje.
5. Trwanie 4 s (5,5): pręty cienkie 0,2 st., ciemny korpus i jasna krawędź; wróg przy krawędzi: 2 najbliższe pręty błyskają i iskrzą w żywiole broni. Koniec: rygiel pęka, pręty gasną od góry.
6. Dźwięk: dwa ciężkie skrzydła, łańcuch, głuchy rygiel. Wstrząs 0,3 w h, 0,2 przy ryglu; `hitstopTarget` 0,06.
Koszt 6/8/1/2 (2/0/0/1). Niska: 5 prętów i brzeg. Pręty: `core` ze stałą przezroczystością, przez cały czas zajmują 8 wiązek z 20 telefonu, stąd 5.

---
# Tabela: umiejętność → kształt główny
| Ogień | Lód | Burza | Arkana / żywioł / runy |
|---|---|---|---|
| firebolt: jeden język w skosie | iceShard: wbita igła | lightningBolt: zygzak na wylot | blink: szczelina |
| fireball: grzyb | hailstorm: odbijające się grudy | chainLightning: bicz z pętlami | manaShield: trzy skrzyżowane obręcze |
| flameWave: sierp | frostNova: wieniec kłów na brzegu | staticShock: siatka na ciele | evocation: deszcz w górę |
| emberShield: palisada, półkole | iceBarrier: trzy płyty | stormArmor: łuki z piersi do kończyn | arcaneDischarge: zbiegający się wachlarz |
| pyroblast: stojąca korona słońca | glacialSpike: jeden wielki ukośny kieł | thunderStrike: pień i korzenie | counterspell: obręcz zatrzaśnięta w kreskę |
| meteor: krater z odchylonych płyt | frozenOrb: kula z torem lodu | firewall: obracana tarcza chmur | arcaneTorrent: strumień ze zgrubieniami |
| combustion: strugi ze środka | deepFreeze: prostopadłościan | ballLightning: kula na nogach | elementalVortex: cztery wstęgi |
| immolate: słup, który wraca w dół | shatter: pajęczyna rys i wachlarz tafli | lightningLance: idealna prosta z obręczami | cataclysm: lej do środka |
| meteorStorm: równoległe skośne smugi | blizzard: przemienne poziome pasy | tempest: mur oka cyklonu i lina | elementalBurst: korona rozbryzgu |
| | | | weaveRune: krąg z 4 ćwiartek |
| | | | wovenShields: krata nici |
| | | | sealCage: pręty i rygiel |

**Kontrola powtórek (pary ryzyka):**
- `emberShield` / `iceBarrier`: oba półkole; różni je liczba i krawędź (7 miękkich języków, 3 twarde płyty) oraz stan po 0,5 s (wieniec przy stopach, łuski w obiegu).
- `frozenOrb` / `ballLightning`: tor na ziemi i ścianki kontra nogi i ciemne wnętrze.
- `firewall` / `tempest`: chmura **w górze** z dziurą kontra mur **na ziemi** wokół pola; to para do pokazania krytykowi obok siebie.
- `immolate` / `cataclysm` (ogień): wąski słup wracający w dół kontra lej, z którego coś wychodzi. Lej musi być widoczny pierwszy.
- `counterspell` / `lightningLance` / `manaShield`: obręcz znika / jest dodatkiem do linii / otacza ciało.
- `frostNova` / `sealCage`: niskie krzywe kły na 1,1 s kontra proste pręty 7 st. na 4 s.

# Kolejność prac
Klucz: im słabsza dziś i częściej używana, tym wcześniej.
0. **Podstawa:** krótki rdzeń bez wspólnego ogona, `hitstopTarget`, `standDisc`, `rollingBall`, `shell`; naprawy bez projektu: znak `spin` w `sgmVortex` (3 → −3), `sgmBlizzard` i `sgmTempestEye`, `launch "l"` dla fireball, grad 0,28 s wcześniej, `tip` jako start bicza.
1. **Najsłabsze, pożyczone:** elementalBurst, weaveRune, counterspell, wovenShields, sealCage.
2. **Pierwsze czary i te, które gra się cały czas:** lightningBolt, iceShard, firebolt, chainLightning, hailstorm, fireball.
3. **Ruch mówi co innego niż efekt:** flameWave, frostNova, staticShock, thunderStrike, frozenOrb, ballLightning.
4. **Aury:** emberShield, iceBarrier, stormArmor, manaShield (razem ze `StatusAuras`, obejrzeć cztery obok siebie).
5. **Ciosy mocne:** shatter, combustion, immolate, deepFreeze, elementalVortex, arcaneDischarge, meteor, glacialSpike, pyroblast, lightningLance, firewall, blink.
6. **Popisowe, na końcu i najdłużej:** blizzard, tempest, meteorStorm, cataclysm, arcaneTorrent, evocation.

# Uwagi do wdrożenia
- Koszty są szacunkiem. Po wpisaniu do `SgVfxMage` sprawdza je `tests/skillmotion.spec` i `skilljuice.spec` (W+O ≤ 10); koszt siatek liczy się do limitu żywych siatek.
- Tekstury: wszystko wykonalne na istniejących. Propozycje, nie warunek: rozbryzg (korona cieczy), pęknięta tafla, pas śniegu.
- Nie używać pojedynczej dużej `star` ani czterech równych ramion: czyta się jak krzyż. Nad głową żadnych obręczy.
- Do obejrzenia w Studio: czy obrazy stojące widać z obu stron, czy `fx_ice` i `fx_meteor` są zaimportowane, czas huku względem błysku, białe klatki przy bloomie.
- Obrażenia Cataclysm i skał Meteor Storm spadają wraz ze zdarzeniem serwera, a skała 0,2 / 0,15 s później. Projekt daje znak przy obrażeniach; czasu serwera nie zmieniamy.
