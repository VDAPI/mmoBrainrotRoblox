# Łowca: audyt i projekt efektów (E00, 2026-12-23)
Podstawa: kod (`SkillVfx`, `SgHunter`, `SgVfxHunter`, `SgKit`, `VfxController`) i nagłówki `Data/SkillKeys`. Bez Studio, więc oceny są z kodu, nie z ekranu.

**Jak czytać.** R = `release`, H = chwila trafienia (`hit`, a dla pocisku chwila dolotu: R + dystans/90, najwyżej R + 0,42 s przy 38 st.). Koszt = emitery / wiązki / światła / obrazy na ziemi, suma całego rzucenia
(limit 16/8/3/4, wiązki + obrazy ≤ 10). Wstążki `ribbon` bez `beams` nie wchodzą do kolumn. Wstrząs w skali `shake`. „Telefon” = co zostaje przy `simple` i niskiej grafice.
Ocena: pomysł · zapowiedź i uwolnienie · uderzenie · czytelność · zgodność z ruchem · styl · oszczędność.

## Diagnoza klasy
1. **Jeden przepis na wszystko.** Prawie każdy strzał to: zbieranie iskier w dłoni → prosta jasna wstążka → `star` + `core` + `sparks` → liście i kurz. Różni je kolor i liczba, nie kształt.
2. **Tor zawsze prosty.** `Library.projectile` leci po linii, a skórka „jazdy” to ta sama `shotStreak`. Wpis `flight` w `SkillVfx` (dziś używany przez pociski maga) pozwala na własny tor bez zmiany czasu trafienia.
3. **Pociski nie mają przytrzymania.** `VfxController.onImpact` dla `kind == "projectile"` kończy się `return` przed blokiem `entry.hitstop`, a zwykłe trafienie umiejętnością w `CombatFxController` też nie zatrzymuje ciał (tylko mocne, np. krytyk). Łowca nie ma żadnego wpisu `hitstop`.
4. **Zły punkt startu.** Bez `launch` punkt to `VaelthornTip`, czyli koniec ramienia łuku, nie cięciwa. Dotyczy: volley, piercingArrow, drawBead, arrowRain, drive, netShot.
5. **Efekt startuje od zera, ruch ma akcent później.** Kurz stóp w aimedShot, arrowRain i heavyBolt wychodzi w złej chwili: tupnięcie, podniesienie łuku i krok są później albo wcześniej.
6. **Wzmocnienia gubią styl.** `statBuff` (windstep) dostaje ogólny złoty krąg `magicCircle`, `nextShot` i pewny krytyk żółte iskry. To aury wspólne, nie Łowcy.
7. **Czerwień.** `sghHeartMotes` puszcza czerwony dym z trafionego: czyta się jak krew. Znaki `#E2483A` przechodzą na żar. `runeHunter` ma w środku cztery równe ramiona (celownik, a obrócony: krzyż): nie używać.

## Wspólne klocki do zrobienia raz
- **W1 `flight` Łowcy:** strzała z modelem `arrow`, funkcja toru, ogon jako opcja, `onArrive` dokładnie w tym samym czasie co dziś. Używają: doubleShot, venomArrow, heavyBolt, stormArrow, heartseeker, deadlyBolt.
- **W2 przytrzymanie dla pocisku:** w `arrive()` zatrzymać **tylko cel** na `entry.hitstop` (strzelec stoi 38 st. dalej, jego nie mrozić). Poniżej „przytrzymanie” = to.
- **W3 `launch = "l"`** dla sześciu umiejętności z punktu 4; dla `volley`, `arrowRain`, `drive`, `netShot` ten sam punkt dostają `releaseFx` i strzały.
- **W4 strzała wbita w ziemię:** `Library.projectile` ma `stick`; dziś tylko deszcz. Nie wbijać w ruchomy cel (zawiśnie w powietrzu).
- **W5 własne style w `StatusAuras.skills`:** `windstep = "windcloak"`, `disengage = "readyshot"`, `camouflage = "leafveil"`, ≤ 2 emitery i bez światła każdy.
- **Paleta (RGB):** wiatr 228,243,232 · liść 111,168,58 · ciemny liść 63,107,42 · drewno 138,95,54 · kora 90,62,36 · kurz 168,145,108 · żelazo 154,147,138 · lina 201,178,136 · bursztyn 224,162,50 · żar znaku 255,122,46 · jad 155,255,74, cień jadu 47,90,18 · burza 154,125,255 (element jak u maga, nie żółty) · szron 168,226,255.
- **Podział kolorów:** łuk = wiatr i liść, kusza = żelazo i kurz, jad tylko szkoła trucizny, bursztyn tylko „moje” (wnyki, znak, sokół), fiolet tylko stormArrow.

---

## aimedShot
**Zwykła** (4 s, podstawowy strzał łuku). Ruch: przysiad na prawej (0,27), tupnięcie i łuk na linię (0,38), R 0,58, ręce rozlatują się (0,65).
**Dziś: 3 · 3 · 3 · 3 · 2 · 4 · 3 = 3,0.** Porządny, ale wzorcowo ogólny: gwiazda, iskry, drzazgi. Liście w tle odwracają uwagę.
**Nie pasuje:** kurz stóp w 0,0 zamiast w 0,38 przy tupnięciu; zbieranie płynie równo przez 0,58 s, bez ciszy w pełnym napięciu.
**Obraz:** igła wiatru przechodzi cel na wylot i wyrywa za nim stożek drzazg.
1. Zapowiedź: 0–0,27 rzadkie liście w dół ku stopie (10/s). 0,38 wachlarz kurzu od przedniej stopy w stronę celu, 2,5 st. 0,38–0,54 cienka biała kreska na strzale rośnie 0 → 2,5 st. 0,54–0,58 cisza.
2. Uwolnienie: jeden płaski pierścień wiatru 0,6 → 2,2 st. w 0,10 s, prostopadle do strzału; druga kreska wzdłuż cięciwy.
3. Droga: idealna prosta, ciało strzały + jedna igła 9 st. × 0,25 st., kolor wiatru, gaśnie 0,18 s. Bez iskier w ogonie.
4. Uderzenie: **stożek wylotowy** za celem: 5 st. długości, kąt 22°, 14 smug 40–60 st./s, w nim 8 drzazg drewna; z przodu tylko mały błysk 1,6 st. przez 0,06 s.
5. Ślad: smuga kurzu na ziemi za celem 4 st., 0,6 s.
6. Dźwięk i kamera: skrzyp napinania, suche głębokie „tung”, krótki gwizd, drewniany trzask. Wstrząs 0,06; przytrzymanie 0,04 s; cel odchyla się od strzelca.
**Koszt:** 3+2+5 = 10/0/1/0. **Telefon:** igła i stożek (6 smug).

## doubleShot
**Zwykła** (6 s, 2–3 strzały co 0,15 s). Ruch: unik w lewo z łukiem płasko (0,16), w prawo z łukiem pionowo (0,31), trzecia znowu w lewo, niżej (0,46).
**Dziś: 2 · 2 · 3 · 2 · 2 · 4 · 2 = 2,4.** Dwa małe powtórzenia aimedShot. 7 emiterów na strzałę żyje do 1,3 s, więc trzy strzały trzymają ok. 21 naraz.
**Nie pasuje:** obie strzały lecą tą samą prostą, choć ciało przeskakuje na boki; `sghTwinHit` daje pierwszej gwiazdę po prawej, a strzelec jest wtedy po lewej.
**Obraz:** dwie strzały wychodzą z obu boków i zamykają się na celu jak nożyce.
1. Zapowiedź: brak zbierania; 0,08–0,16 krótka smuga liści przy lewej stopie w kierunku uniku.
2. Uwolnienie: przy każdym strzale poprzeczny błysk łuku (1,6 st., 0,05 s): poziomy, potem pionowy.
3. Droga (W1): pierwsza łukiem w bok 2,5 st. po lewej, druga 2,5 st. po prawej, trzecia dołem z podbiciem w górę. Ogon krótki 3 st., wstążka 0,3 st., dwa odcienie: wiatr i liść.
4. Uderzenie: każda rysuje jedno **ukośne nacięcie** 2,6 st. × 0,35 st. (0,10 s), skośnie od swojej strony; dwa pod kątem ok. 60° dają ostrza nożyc, nie krzyż prosty. 5 drzazg na strzałę.
5. Ślad: dwie obracające się lotki, 0,8 s; tylko po ostatnim strzale.
6. Dźwięk i kamera: „tik-tak” cięciwy, drugi ton wyżej. Wstrząs 0,03 każda; bez przytrzymania pierwszej, 0,04 s na ostatniej; głowa celu odskakuje w lewo, potem w prawo.
**Koszt:** na strzałę 3/1/0/0, razem z trzecią ≤ 11/3/0/0. **Telefon:** łuki torów i nacięcia.

## heavyBolt
**Zwykła** (5,2 s, podstawowy strzał kuszy). Ruch: kolba w bark (0,27), napór całym ciałem (0,30–0,42), R 0,42, odrzut (0,46).
**Dziś: 3 · 3 · 4 · 3 · 3 · 4 · 3 = 3,3.** Najlepszy cios z podstawowych, ale gwiazda + pierścień + pęknięcia + kurz naraz to nadmiar na 5 s; pęknięcia ziemi od strzału w pierś są bez sensu.
**Nie pasuje:** `sghHeavyBrace` daje kurz w 0,0, a ciężar schodzi w stopę dopiero przy odrzucie (0,46); dymny wyziew wygląda jak wystrzał prochowy.
**Obraz:** żelazny taran w kształcie bełtu wciska powietrze w cel jak tarczę.
1. Zapowiedź: 0,27 dwa żelazne błyski na cięciwie; 0,30–0,42 powietrze przed kuszą zagęszcza się w cienki dysk 0,6 → 1,2 st.
2. Uwolnienie: 6 rudych iskier z zamka w dół i na boki (nie do przodu), 0,46 kurz spod prawej pięty 2 st. do tyłu.
3. Droga (W1): tor z lekkim opadem (łuk 0,8 st.), bełt 1,4×, ogon gruby i **ciemny**: lit, żelazo z korą, szerokość 0,5 st., 0,22 s, bez białego rdzenia.
4. Uderzenie: **dysk nacisku** pionowy, prostopadły do lotu, 1 → 6 st. w 0,14 s, kurz i ciepła biel; środek 1,8 st. przez 0,05 s. Odłamki lecą po obwodzie dysku, nie w górę.
5. Ślad: dwie bruzdy pod stopami celu w kierunku strzału, 2,5 st., 0,9 s (dwie płaskie wiązki, bez światła).
6. Dźwięk i kamera: zapadka, niskie „dunk”, głuche uderzenie w żelazo. Wstrząs 0,15; przytrzymanie 0,07 s; cel cofa się całym tułowiem.
**Koszt:** 2+2+5 = 9/2/1/1. **Telefon:** dysk i ciemny ogon.

## venomArrow
**Zwykła** (8 s, trucizna 6 s). Ruch: grot w sakwie na prawym biodrze (0,13–0,175), nisko obok kolana, R 0,36 z przysiadu, tułów w prawo „zza rogu”.
**Dziś: 3 · 1 · 3 · 3 · 1 · 4 · 3 = 2,6.** Trafienie ma bąble i kałużę, ale nie ma żadnej zapowiedzi, a to jest cała treść ruchu.
**Nie pasuje:** zanurzenie grotu w prawej dłoni jest niewidoczne; strzał wychodzi prosto, choć ciało strzela zza rogu; ogon dostaje dwie warstwy (`beamPoison` + `trailSoft`).
**Obraz:** mokry bełt zakręca zza rogu, wbija się i jad ścieka z celu w kałużę.
1. Zapowiedź: 0,10–0,175 przy **prawym biodrze** bąble 1 st. i zielony odblask od dołu; 0,18–0,33 z grotu spadają 4 ciężkie krople, znacząc łuk ruchu przy ziemi.
2. Uwolnienie: krótki rozbryzg w bok 1,2 st.; bez pierścienia.
3. Droga (W1): łuk w prawo 2,2 st. i nisko, wraca na cel; ogon lepki, falujący (0,45 → 0,1 st.), krople zostawiają na ziemi 3 małe plamki.
4. Uderzenie: płaski **zaciek**: trzy pionowe strużki 2,2 st. ściekają po celu przez 0,35 s (wiązki z ruchomym dolnym końcem), rozbryzg 10 kropli tylko od strony strzału.
5. Ślad: kałuża 0,6 → 1,8 st. rośnie, gdy strużki do niej dochodzą, żyje 1,8 s; dalej prowadzi zwykły efekt trucizny.
6. Dźwięk i kamera: mlaśnięcie sakwy, stłumiony strzał, syk. Wstrząs 0,04; przytrzymanie 0,03 s; cel kuli się w stronę, z której przyszedł bełt.
**Koszt:** 2+2+4 = 8/3/1/1. **Telefon:** łuk toru, zaciek (1 strużka) i kałuża.

## pinningShot
**Mocna** (12 s, unieruchomienie 2 s). Ruch: skok (0,14), strzał z góry 32° w stopy (R 0,28), lądowanie i łuk w dół (0,42).
**Dziś: 2 · 2 · 3 · 3 · 2 · 1 · 3 = 2,3.** Cztery słupy światła `beamHoly` to klatka kapłana, nie łowiectwo.
**Nie pasuje:** strzała leci do środka celu, a flash jest przy stopach; brak śladu skoku; lądowanie w 0,42 nie ma akcentu.
**Obraz:** jedna długa strzała przybija cień wroga do ziemi.
1. Zapowiedź: 0,08–0,14 kurz spod obu stóp 2 st.; w górze 0,14–0,28 liście wiszą nieruchomo pod Łowcą.
2. Uwolnienie: ukośna kreska wiatru w dół 3 st., 0,06 s.
3. Droga: prosta, stroma, do **punktu przy stopie celu** (tor własny, koniec = ziemia, czas ten sam); ogon pionowo spłaszczony, 5 st.
4. Uderzenie: **gwóźdź**: strzała 3,2 st. wbita pod 60° obok stopy (W4), dookoła ciemny cień 2,2 st. ściąga się do niej z 3,5 st. w 0,15 s; dwa krótkie korzenie-liny od drzewca do nóg.
5. Ślad: strzała drży 0,25 s (±4°) i stoi 1,8 s; cień gaśnie z nią. Liście przygniecione do ziemi.
6. Dźwięk i kamera: świst w dół, „tok” w ziemię, drżenie drzewca. Wstrząs 0,10 dopiero w chwili wbicia; przytrzymanie 0,06 s; nogi celu stają, tułów leci do przodu.
**Koszt:** 2+1+4 = 7/2/1/2. **Telefon:** strzała i cień.

## netShot
**Mocna** (18 s, 5 st., unieruchomienie 2,5 s). Ruch: dwa tupnięcia, moździerz 43° w górę, R = `hit` 0,30, zapada się niżej (0,35), ręce idą za spadającą siecią (0,57).
**Dziś: 4 · 3 · 3 · 3 · 3 · 4 · 3 = 3,3.** Pomysł jest, ale płaska krata 3×3 nie leży na nikim. Pakiet leci tym samym czasem, w którym sieć już spada nad celem.
**Nie pasuje:** lot i rozwinięcie nakładają się; tor z wysokością 3 st. jest za płaski na lufę 43°; start z końca łożyska (W3).
**Obraz:** zwój pęka nad wrogami i opada na nich namiot z liny z ciężarkami.
1. Zapowiedź: 0,14 i 0,23 kurz po kolei spod prawej i lewej stopy; na lufie zwój liny kręci się coraz szybciej.
2. Uwolnienie: tępy krąg kurzu pod Łowcą 3 st. (0,35), z lufy tylko strzępy włókien.
3. Droga: kula liny 0,8 st. po łuku na wysokość 7 st., 0,12 s, ogon z 3 luźnych końców.
4. Uderzenie: na wys. 6 st. trzask i sześć promieni rozwija się w 0,06 s, potem **namiot** opada do R + 0,25: środek zatrzymuje się na wysokości głów (4,5 st.), brzegi na okręgu 5 st.; 6 ciężarków uderza kolejno co 0,015 s i podbija kurz.
5. Ślad: namiot osiada do 2,5 st. i leży 1,2 s; brzeg jako pierścień liny pokazuje prawdziwy promień.
6. Dźwięk i kamera: „tump”, furkot liny, sześć głuchych stuknięć. Wstrząs 0,12 przy ciężarkach; przytrzymanie 0,06 s; wrogowie uginają się w dół.
**Koszt:** 1+2+4 = 7/6/0/1. **Telefon:** 4 promienie i brzeg.

## piercingArrow
**Mocna** (12 s, linia 35 × 4 st.). Ruch: przysiad, kusza przy prawym biodrze (0,17–0,26), obie stopy w powietrzu (0,33), bardzo długi wykrok, R = `hit` 0,40, odrzut 0,45.
**Dziś: 3 · 4 · 3 · 3 · 2 · 4 · 3 = 3,1.** Helisa i pierścienie ładne, ale pierścienie na torze to drugi raz ten sam pomysł; szerokości 4 st. nie widać.
**Nie pasuje:** linia zaczyna się nad środkiem ciała, a kusza jest na końcu nisko wyciągniętych rąk; helisa krąży wokół końca łuku (W3); brak wyskoku.
**Obraz:** włócznia powietrza orze ziemię jak lemiesz, zostawiając dwie skiby na szerokość strzału.
1. Zapowiedź: 0,17–0,33 powietrze i liście ściągane **od tyłu wzdłuż ciała** do prawego biodra (2 wiązki 3 st.); 0,33–0,40 kurz znika, cisza.
2. Uwolnienie: przy grocie klin światła 2,5 st.; pięta i plecy dostają jedną smugę na linii strzału.
3. Droga: 35 st. w 0,22 s (jak dziś, 160 st./s): na czele **grot fali** w kształcie V 4 st. szerokości, dwie wstążki odchodzące na boki do ±2 st.
4. Uderzenie: każdy wróg na linii dostaje krótkie poziome cięcie 2 st. w chwili przejścia grotu; na końcu linii stożek kurzu 4 st.
5. Ślad: **dwie skiby** ±2 st. od osi, 35 st., rozwijają się z grotem i gasną od początku po 0,9 s; liście wciągnięte do środka.
6. Dźwięk i kamera: wdech, trzask powietrza, przeciągły świst z efektem przelotu. Wstrząs 0,22 wzdłuż strzału; przytrzymanie 0,06 s; wrogowie rozchylani na boki od osi.
**Koszt:** 2+1+5 = 8/6/1/0. **Telefon:** grot V i skiby.

## deadlyBolt
**Mocna** (10 s, egzekucja na zatrutych). Ruch: kusza jak topór nad głową (0,24), zawis (0,37), R 0,50 z góry, topór spada: tupnięcie i zapad ciała (0,67), stoi nad skazanym (0,80).
**Dziś: 2 · 3 · 3 · 3 · 1 · 4 · 3 = 2,7.** To większy venomArrow: promienie, korona kropli, kałuża. Nic nie mówi „egzekucja”.
**Nie pasuje:** cały ruch jest pionowy, a efekt kulisty; tupnięcie w 0,67 bez śladu.
**Obraz:** topór kata z jadu spada pionowo przez cel i rozcina pod nim ziemię.
1. Zapowiedź: 0,09–0,24 jad ścieka po łożysku w dół, za bronią rysuje się blade ostrze 3,5 st.; 0,37–0,50 zawis: krople stają, światło przygasa o połowę.
2. Uwolnienie: ostrze gaśnie, w 0,05 s wciąga się w bełt; ciemny błysk.
3. Droga (W1): bełt opada z góry (łuk 1,5 st.), za nim cień ostrza: pionowy płat 2,2 st. wysoki, jad w cieniu, 0,16 s. Nie kapie.
4. Uderzenie: **pionowe cięcie** 9 → 0 st. przez cel w 0,08 s (dwie wiązki, krawędź VENOM, płat 0,5 przezroczystości), po obu stronach rozchyla się rozbryzg jak dwie połowy.
5. Ślad: szczelina 5 st. na ziemi w kierunku strzału, świeci od środka 1,2 s, z niej niskie opary; tupnięcie Łowcy (R + 0,17) kurz 2 st.
6. Dźwięk i kamera: długi zgrzyt cięciwy, cisza, ciężkie ostrze w pniu, syk. Wstrząs 0,30 pionowy; przytrzymanie 0,09 s; cel klęka lub siada w dół.
**Koszt:** 2+1+6 = 9/4/1/1. **Telefon:** cięcie i szczelina. Premię za 3 dawki trucizny można pokazać drugim, cieńszym cięciem, jeśli zdarzenie poda liczbę dawek (dziś nie podaje).

## stormArrow
**Popisowa** (29 s, ostatnia umiejętność łuku, promień 8 st.). Ruch: łuk w niebo (0,20), czekanie na piorun (0,27), ugięcie kolan (0,31), wykrok, R 0,58, dłoń w tył (0,63).
**Dziś: 4 · 3 · 4 · 4 · 3 · 4 · 2 = 3,4.** Najmocniejsza w klasie, lecz dwa odnóża pioruna nie wypełniają 8 st., a `sghStormCall` strzela też w 0,05, zanim łuk się podniesie, więc psuje moment 0,27.
**Nie pasuje:** pierwszy piorun za wcześnie; kolory żółto-białe łatwo robią się kremowe.
**Obraz:** Łowca łapie piorun łukiem i odsyła go: strzała staje w ziemi jak piorunochron, a niebo odpowiada na cały krąg.
1. Zapowiedź: 0,08–0,25 powietrze ciemnieje nad łukiem (dym 6 st. na wys. 12), pojedyncze iskry **w górę**; 0,27 **jeden** gruby piorun w lewą dłoń, światło 20 st., pod stopami promienie 3 st.; 0,31–0,54 wyładowania schodzą po ramieniu na grot i cichną.
2. Uwolnienie: 0,58 całe światło przeskakuje z postaci na strzałę, postać na 0,1 s ciemniejsza.
3. Droga (W1): tor **łamany**: 4 krótkie skoki o ±0,8 st. zbiegające do celu; ogon = jedna wiązka pioruna przeskakująca co 0,07 s. Bez sześciu osobnych łuków.
4. Uderzenie: H: błysk 3 st. (jedna klatka), H + 0,05 piorun z 24 st. w punkt trafienia, H + 0,08 **korona ziemna**: 5 rozgałęzionych linii po ziemi do pełnych 8 st. w 0,10 s, na końcach małe wybicia iskier.
5. Ślad: osmalone linie gasną od końców do środka 1,4 s, resztkowe trzaski co 0,2 s, dym 2 st.
6. Dźwięk i kamera: narastający szum, trzask w łuk, cisza 0,1 s, grzmot z ogonem 1,5 s. Wstrząs 0,40 i dogrzmot 0,12 po 0,25 s; przytrzymanie 0,10 s; wszyscy w kręgu drgają co 0,1 s.
**Koszt:** 3+1+6 = 10; wiązki szczytowo 8 (piorun 3 + korona 5, zapowiedź i lot już zgasły); światła 2; ziemia 1. Razem 10/8/2/1. **Telefon:** piorun jednolity i 3 linie.

## heartseeker
**Popisowa** (31 s, celowanie 1,5 s, dobicie poniżej 20% życia). Ruch: łuk znad czoła powoli na linię, bezruch, uderzenie serca co 0,3 s (0,70 / 1,00 / 1,30), R 1,50, dopiero wtedy wszystko puszcza.
**Dziś: 2 · 3 · 3 · 3 · 2 · 2 · 3 = 2,6.** „Serce światła” to zwykły błysk z promieniami; złota nić kręci się dookoła, choć ruch nosi tytuł „Cisza”.
**Nie pasuje:** impulsy w 0,2 / 0,7 / 1,2 s, a serce bije w 0,7 / 1,0 / 1,3 (przy krótszym `ct` też co 0,3 od 0,7); biją w lewej dłoni, a naciąga prawa. Czerwony dym do usunięcia (krew).
**Obraz:** złota nić łączy cięciwę z sercem wroga, trzy razy drga i pęka w nim jak szkło.
1. Zapowiedź: 0,28–0,50 nić 0,08 st. wysuwa się z grotu do celu (dociera w 0,50). Potem spokój; w 0,70, 1,00 i 1,30 impuls biegnie nicią od **prawej dłoni** do celu w 0,12 s i za każdym razem zaciska pierścień przy celu: 4 → 3 → 2 st. Ostatnie 0,12 s: nić gaśnie, całkowita cisza.
2. Uwolnienie: krótka biała kreska przez łuk; ręce zostają otwarte, z obu sypie się złoty pył.
3. Droga (W1): prosta po dawnej nici, bez spirali; ogon złoty, bardzo cienki, zostaje w całości na 0,3 s.
4. Uderzenie: H: punkt światła 0,8 st. i nic więcej przez 0,06 s, potem **pęknięcie**: 7 łamanych złotych linii od serca na zewnątrz 3 → 7 st. w płaszczyźnie kamery, 0,10 s, i odłamki.
5. Ślad: linie gasną od środka 0,5 s, złoty pył opada 1,4 s. Zero dymu.
6. Dźwięk i kamera: trzy uderzenia serca, urwane tło, sucha cięciwa, dźwięk pękającego szkła i niskie echo. Wstrząs 0,35 po pauzie; przytrzymanie 0,12 s; cel prostuje się i zastyga, potem opada.
**Koszt:** 2+1+5 = 8/8/1/1 (nić gaśnie przed uderzeniem; pęknięcie 7). **Telefon:** nić, pierścień, 4 linie. Przerwane celowanie (`cancelled`): nić pęka bez błysku.

## volley
**Mocna** (13 s, stożek 25 st., 60°, 7–8 strzał co 0,06 s). Ruch: kosa od lewej do prawej w czterech uderzeniach: 0,22 / 0,34 / 0,46 / 0,58.
**Dziś: 3 · 1 · 2 · 3 · 2 · 4 · 3 = 2,6.** Tylko pierwszy beat ma wybuch; koniec stożka to trzy obłoczki kurzu. Brak zapowiedzi.
**Nie pasuje:** strzały wychodzą z końca ramienia płasko trzymanego łuku (raz z lewa, raz z prawa), trzy pozostałe uderzenia ciała są nieme.
**Obraz:** kosa ze strzał kładzie pas trawy: na dalekim łuku wyrasta wachlarz wbitych drzewc.
1. Zapowiedź: 0–0,22 liście układają się przed łukiem w poziomy pas 4 st. i cofają w lewo.
2. Uwolnienie: cztery podmuchy zgodne z beatami, każdy obrócony za ciałem (−30°, −10°, +10°, +30°), klin 3 st.; każdy trochę mocniejszy.
3. Droga: strzały 140 st./s nisko (1,5 st. nad ziemią); co druga ma ogon 5 st. Pod nimi po ziemi przesuwa się fala traw od lewej do prawej.
4. Uderzenie: na promieniu 25 st. strzały wbijają się kolejno i tworzą **palisadę-wachlarz** (W4), każde wbicie wyrzuca grudkę ziemi; granica stożka widoczna bez linii.
5. Ślad: drzewca stoją 0,9 s, od nich do Łowcy bledną cienkie bruzdy (3 płaskie wiązki).
6. Dźwięk i kamera: cztery uderzenia cięciwy w rytmie, coraz niższe, na końcu grad stuknięć. Wstrząs 0,05 × 3, ostatni 0,14; przytrzymanie 0,04 s tylko na ostatniej; wrogowie odchylani w prawo z ruchem kosy.
**Koszt:** 2+3+4 = 9/3/1/0. **Telefon:** 3 strzały, łuk palisady, 1 fala. Szerszy kąt i ósma strzała idą z danych zdarzenia (`a`, `w`).

## arrowRain
**Mocna** (10 s, promień 9 st., 4 fale co 0,5 s). Ruch: garść strzał z kołczanu (0,09–0,15), łuk 48° w górę, R 0,30.
**Dziś: 3 · 2 · 3 · 4 · 2 · 4 · 3 = 3,0.** Fale działają, ale strzały spadają losowo i prawie pionowo; każda fala wygląda tak samo.
**Nie pasuje:** smugi z łuku idą niemal pionowo (34–42 st. w górę, w poziomie ledwie 35% drogi), łuk celuje 48°; brak garści strzał; kurz stóp bez związku z ciężarem na prawej nodze.
**Obraz:** ukośna kurtyna strzał schodzi z nieba jak ulewa z jednej chmury i zostawia las drzewc.
1. Zapowiedź: 0,09–0,15 przy prawej dłoni nad barkiem 3 błyski lotek; 0,15–0,30 smuga za unoszonym łukiem.
2. Uwolnienie: 5 strzał naraz jak rozchylony snop pod prawdziwym kątem 48°, wspólny szeroki podmuch 3 st.
3. Droga: znikają na wys. 30 st.; nad kręgiem na 0,1 s zapada cień (ciemny obraz 9 st., alfa 0,65).
4. Uderzenie: każda fala to **ukośne pręgi** z jednego kierunku (od Łowcy, nachylenie 25°), pokrywa cały krąg w ciągu 0,08 s; fale rosną: 6, 8, 10, 12 strzał; przy ostatniej fala kurzu od środka do 9 st.
5. Ślad: wbite strzały zostają 0,6 s, z ostatniej fali 1,6 s; brzeg kręgu pokazuje pierścień kurzu.
6. Dźwięk i kamera: szelest kołczanu, wspólna cięciwa, świst z góry, cztery grady uderzeń. Wstrząs 0,06 na falę, ostatnia 0,18; bez przytrzymania; wrogowie kulą się pod falą.
**Koszt:** 1+2+5 = 8/2/1/2 (strzały to modele z puli). **Telefon:** 4 strzały na falę i brzeg.

## drive
**Popisowa** (33 s, promień 12 st., przyciąga do 10 st., obrażenia 0,22 s po zdarzeniu). Ruch: na jednej nodze, R = `hit` 0,38 pod 54°, tupnięcie i ręce szeroko (0,46), zamknięcie i ściągnięcie rąk do pasa (0,63–0,71).
**Dziś: 2 · 2 · 2 · 3 · 1 · 4 · 3 = 2,4.** Najbardziej rozjechana z treścią: ściana kurzu biegnie po brzegu, nic nie pokazuje spędzania wrogów do środka.
**Nie pasuje:** tupnięcie bez efektu; ruch ściągania rąk bez ruchu na ziemi; strzały lądują 0,15 s po zdarzeniu, a koniec ściągania (0,60) jest pusty.
**Obraz:** nagonka: pierścień drzewc i kurzu zaciska się i spędza zwierzynę do środka.
1. Zapowiedź: 0,09–0,31 od stóp Łowcy rozchodzi się w ziemi dudnienie: trzy słabe kręgi 2 st.; łuk zbiera liście.
2. Uwolnienie: 0,38 wachlarz 8 smug rozchodzi się w lewo i prawo po łuku nad kręgiem; 0,46 tupnięcie: wał kurzu na boki 5 st.
3. Droga: 0,38–0,53 strzały spadają na brzeg 12 st. **parami od strony Łowcy ku tyłowi**, zamykając krąg po drugiej stronie.
4. Uderzenie: 0,38–0,60 **zaciskający się wał** kurzu i liści, wysoki 3,5 st., z promienia 12 do 3, razem z przyciąganymi wrogami; 0,60 wały zderzają się: słup kurzu 7 st. w środku i odbity krąg na ziemi do 12.
5. Ślad: drzewca na brzegu 1,6 s jako ogrodzenie; do środka zbiegają się bruzdy (4 płaskie wiązki).
6. Dźwięk i kamera: róg myśliwski krótko i cicho, tętent narastający do środka, uderzenie. Wstrząs 0,12 w 0,46 i 0,38 w 0,60; przytrzymanie 0,09 s; wrogowie ciągnięci i sczepieni w środku.
**Koszt:** 1+2+7 = 10/4/2/3. **Telefon:** kurczący się krąg i zderzenie.

## disengage
**Mocna** (10 s, skok 15 st. w tył, następny strzał wzmocniony). Ruch: przysiad 0,05 (`hit`), długie salto, lądowanie na trzy punkty 0,50, prawa dłoń zamiata do cięciwy (0,67–0,76).
**Dziś: 3 · 2 · 3 · 3 · 2 · 4 · 4 = 3,0.** Czysto i tanio, ale to zwykły skok z kurzem.
**Nie pasuje:** serwer przenosi postać od razu, więc salto gra na miejscu lądowania, a kurz i łuk rysują lot stamtąd. Nie ma nic, co by ten skok tłumaczyło. Ładowanie strzału w 0,67 niewidoczne.
**Obraz:** wróg uderza w Łowcę z liści, a prawdziwy ląduje już 15 studów dalej.
1. Zapowiedź: brak czasu (0,05 s), więc uwolnienie niesie wszystko.
2. Uwolnienie: 0,05 w miejscu startu staje **sylwetka z liści** 5 st. wysoka (gęsta kolumna z głową i barkami, 26 liści, jasne światło za plecami), trzyma się 0,22 s.
3. Droga: jeden płaski łuk wiatru od sylwetki do lądowania, 3 wstążki liści rozciągane za nim; łuk rysuje się do 0,40.
4. Uderzenie: 0,27 sylwetka rozpada się w stronę wroga 4 st.; 0,50 lądowanie: trzy małe wyrzuty kurzu tam, gdzie lewa stopa, prawa stopa i prawa dłoń, nie równy pierścień.
5. Ślad: 0,67–0,76 liście z ziemi idą za prawą dłonią na broń; dalej styl `readyshot`: 3 liście krążą nisko przy lewej dłoni, na grocie zielony punkt aż do strzału.
6. Dźwięk i kamera: furkot liści, tkanina, trzy stuknięcia o ziemię, klik cięciwy. Wstrząs 0,08 przy lądowaniu; bez przytrzymania; wróg najbliżej startu dostaje tylko podmuch liści.
**Koszt:** 0+3+5 = 8/0/1/1. **Telefon:** sylwetka (10 liści) i łuk.

## windstep
**Aura** (20 s, 4 s uniku i szybkości). Ruch: ciężar w prawą nogę (0,07), `hit` 0,15 odepchnięcie w **lewo**, ślizg, prawa ręka i noga jak szalik (0,24), lądowanie 0,32.
**Dziś: 3 · 2 · 3 · 3 · 1 · 2 · 2 = 2,3.** Siedem smug i trzy pętle dookoła w jednej chwili; potem przez 4 s wspólny złoty krąg na ziemi.
**Nie pasuje:** smugi płyną symetrycznie z przodu do tyłu, a ciało leci w bok; odepchnięcie jest z prawej stopy, pierścień wychodzi ze środka.
**Obraz:** Łowca zakłada wiatr jak długi szal, który ciągnie się za nim przez cały bieg.
1. Zapowiedź: 0–0,15 trawa i liście kładą się w prawo przy prawej stopie, 2 st.
2. Uwolnienie: 0,15 z prawej stopy skośny podmuch w prawo i w dół, wachlarz 100°, 3,5 st.
3. Droga: 0,15–0,32 trzy długie wstęgi 7 st. zaczepione przy prawej dłoni, prawej stopie i biodrze, ciągną się **w prawo**, faliste (po 2 zakręty), każda innej długości.
4. Uderzenie: 0,32 lewa stopa: krótki łuk kurzu w lewo, wstęgi dobijają i owijają barki w 0,15 s.
5. Ślad / obecność: styl `windcloak` do końca wzmocnienia: dwie wstęgi 3,5 st. przy barkach, wydłużają się w biegu, na postoju opadają; co krok 2 liście przy pięcie. Bez kręgu, bez światła.
6. Dźwięk i kamera: krótki wdech wiatru z prawej do lewej, potem ciche łopotanie. Wstrząs 0; przytrzymanie 0. Na 0,4 s przed końcem wstęgi zrywają się i odlatują.
**Koszt:** wejście 1+0+3 = 4/3/0/0, obecność 1 emiter i 2 wstążki. **Telefon:** jedna wstęga.

## camouflage
**Aura** (67 s, 4 s, potem pewny krytyk do 10 s). Ruch „Kot”: `hit` 0,20 płasko przy ziemi, dłoń na ziemi szeroko, skradanie: łapa w górę 0,38, w dół 0,47, ciężar 0,62.
**Dziś: 3 · 3 · 2 · 2 · 1 · 4 · 4 = 2,7.** Dwie spirale liści w górę do 2,6 st. i dym: głośny znak „tu jestem” nad kimś, kto właśnie padł na ziemię.
**Nie pasuje:** efekt rośnie, ciało schodzi; kroki kota puste; potem szary dym u stóp bez związku z lasem.
**Obraz:** płaszcz z runa leśnego opada z góry i przykrywa kota, a las go wciąga.
1. Zapowiedź: 0–0,20 liście unoszą się z ziemi w promieniu 4 st. na 3 st. i zawisają nad postacią.
2. Uwolnienie: 0,20, w chwili dłoni na ziemi, wszystko **opada naraz** (kopuła 3,2 → 0,8 st. w 0,14 s).
3. Droga: fala liści rozchodzi się po ziemi od dłoni 4 st. i wygasza jasność przy postaci; bez światła, bez poświaty.
4. Uderzenie: kopuła dotyka ziemi, 0,3 s ciszy; dwie plamy cienia liści przesuwają się po ciele.
5. Ślad / obecność: 0,47 i dalej co krok płaski **ślad z przygniecionych liści** 0,8 st. przez 1 s; styl `leafveil`: 3–4 liście leżą i zsuwają się z pleców, sporadycznie. Po wyjściu z ukrycia: jeden bursztynowy błysk grotu i mały punkt do krytyka.
6. Dźwięk i kamera: szelest, który nagle cichnie, stłumienie; miękkie kroki. Wstrząs 0; przytrzymanie 0.
**Koszt:** 2+0+4 = 6/0/0/2, obecność 1 emiter. **Telefon:** opadnięcie i ślady. Widoczność postaci dla innych zostaje po stronie obecnego kodu, efekt jej nie zdradza.

## huntersMark
**Mocna** (25 s, znak 10 s). Ruch „Widzę cię”: dwa palce prawej dłoni przy oku (0,10–0,15), `hit` 0,22 spojrzenie puszczone wzdłuż ramienia, wyprost 0,27, skinięcie 0,35.
**Dziś: 3 · 0 · 3 · 3 · 1 · 2 · 3 = 2,1.** Brak zapowiedzi i brak związku z gestem; na ziemi celownik z krzyżem.
**Nie pasuje:** cała treść gestu (oko → ramię → cel) nie ma efektu; `sghMarkFlash` wybucha na celu jak trafienie, choć nic nie uderza.
**Obraz:** wzrok Łowcy zostawia trop, który dobiega do zwierzyny i zapala nad nią poroże.
1. Zapowiedź: 0,10–0,15 mały bursztynowy błysk przy **prawym oku** 0,3 st.; 0,15–0,22 gaśnie, w dłoni żarzy się punkt.
2. Uwolnienie: 0,22 punkt rusza z wyciągniętych palców; kreska 2 st., bez rozbłysku na postaci.
3. Droga: po ziemi w 0,18 s biegnie **trop**: 6 par krótkich śladów (małe skośne błyski po obu stronach linii) coraz jaśniejszych ku celowi. Znak jest nałożony od razu, efekt tylko dobiega.
4. Uderzenie: nad głową celu (+3,5 st.) **poroże**: dwa lustrzane łuki z 2 odnogami każdy, szerokość 3 st., rozrasta się od środka w 0,12 s; żar 255,122,46, bez białego środka.
5. Ślad / obecność: poroże 1,2 s w pełni, potem mała, spokojna wersja zamiast gwiazdy ze stylu `marked` (0,6 rozmiaru) do końca znaku. Trop gaśnie 0,8 s.
6. Dźwięk i kamera: krótki wdech, stłumione kroki zwierzęcia, niski ton. Wstrząs 0,03; przytrzymanie 0; cel odwraca głowę do Łowcy.
**Koszt:** 1+1+3 = 5/6/0/0. **Telefon:** 3 pary śladów i poroże bez odnóg. Poroże z wiązek, bez nowej tekstury. Z 5B (promień 6 st.) każdy oznaczony dostaje samo poroże, trop tylko główny cel.

## drawBead
**Mocna** (25 s, 10 s więcej krytyków). Ruch „Zasadzka”: broń przy ziemi (0,125), wędruje po nogach do serca, `hit` 0,25, siedzi w bezruchu, wodzi za celem (0,45–0,77), opuszcza (0,83).
**Dziś: 3 · 2 · 2 · 4 · 2 · 3 · 3 = 2,7.** Cztery ramiona celownika działają, ale wyglądają nowocześnie i kłócą się z zasadą „bez czterech równych ramion”; razem z runą znaku to dwa razy celownik.
**Nie pasuje:** krzyż zamyka się od zewnątrz, a broń jedzie **od stóp do serca**; błysk dopiero w 0,80 s (0,25 + 0,55), gdy broń już schodzi.
**Obraz:** jeden punkt światła wspina się po zwierzynie do serca, a świat dookoła wstrzymuje oddech.
1. Zapowiedź: 0,125–0,25 punkt 0,35 st. pojawia się przy stopach celu i wjeżdża na pierś; kreska od grotu, ledwie widoczna.
2. Uwolnienie: 0,25 punkt staje: ostry błysk 1 st. przez 0,05 s.
3. Droga: brak pocisku; cienka linia grot–serce napina się i trzyma do 0,77, podąża za celem.
4. Uderzenie: **zamykająca się przysłona**: jeden pierścień w płaszczyźnie kamery 6 → 1,4 st. przez 0,25–0,62; w środku nic, by nie zasłaniać; liście wokół celu zwalniają i zawisają.
5. Ślad / obecność: 0,77 wydech: pierścień miękko rozchodzi się 1,4 → 3 st. i gaśnie; do końca efektu mały punkt na piersi, pulsuje co 1,2 s (zamiast gwiazdy nad głową).
6. Dźwięk i kamera: skrzyp cięciwy, wyciszenie, jeden stłumiony oddech. Wstrząs 0; przytrzymanie 0. Cel nie reaguje: nie wie, że jest na muszce.
**Koszt:** 1+0+3 = 4/2/0/0 (pierścień jako jedna cząstka `ring`). **Telefon:** punkt i pierścień.

## frostTrap
**Mocna** (18 s, 6 st., unieruchomienie 2–3,5 s). Ruch „Zatrzask”: pułapka zza biodra (0,07), pokazana płasko z boku (0,16), wbita w ziemię **prawą dłonią** (`hit` 0,35), dociśnięta 0,41, dłoń cofa się jak od żywych szczęk (0,45–0,51).
**Dziś: 3 · 1 · 3 · 4 · 2 · 4 · 3 = 2,9.** Zadziałanie: kryształy lecą na boki jak nova maga. Założenie: brak czegokolwiek przed 0,35.
**Nie pasuje:** pułapka leży w punkcie postaci, a dłoń bije w ziemię obok (ok. 1,5–2 st. w prawo); szron w ręce nie istnieje.
**Obraz:** paszcza z lodowych kłów zatrzaskuje się nad tym, kto na nią wejdzie.
1. Zapowiedź: 0,07–0,35 szron ciągnie się wstążką za prawą dłonią, w 0,16 błysk płytki.
2. Uwolnienie: 0,35 z miejsca **pod dłonią** żyła szronu 2 st. przeskakuje na środek pułapki w 0,08 s; 0,41 drugie, ciche stuknięcie, krąg 1,8 st.
3. Droga (czekanie): co 2 s jeden bardzo słaby błysk kłów; żadnego kręgu 6 st. na stałe.
4. Uderzenie (`trapTrigger`): 0–0,05 szron zbiega się z 6 st. do środka; 0,05–0,13 **8 kłów** (siatka `fx_ice` albo `iceShard`) po obwodzie 3 st., wysokość 4 st., pochyla się **do środka i zamyka**; trzask i pierścień szronu na prawdziwe 6 st.
5. Ślad: kły stoją 1,2 s, pękają od góry, nisko toczy się mgła; ziemia oszroniona 1,5 s.
6. Dźwięk i kamera: brzęk płytki, zatrzask; potem kłapnięcie i pękający lód. Wstrząs 0,18 przy zatrzaśnięciu; przytrzymanie 0,08 s; wróg urywa krok, tułów chwieje się do przodu.
**Koszt:** założenie 3/0/0/1, zadziałanie 6/0/1/2 + 8 siatek. **Telefon:** 4 kły i pierścień.

## venomSnare
**Mocna** (14 s, 6 st., trucizna i spowolnienie). Ruch „Kaczka”: płaski rzut z boku tuż nad ziemią (0,14), `hit` 0,34 pułapka spada, ciało skręcone w lewo.
**Dziś: 3 · 1 · 4 · 4 · 1 · 4 · 3 = 2,9.** Gejzer i kałuża dobre, choć gejzer bąbli = ta sama tekstura co cztery inne efekty jadu.
**Nie pasuje:** pułapka leci lobem 2,5 st. (`Config.Vfx.tossArc` wspólne), a rzut jest płaski; brak śladu po ziemi.
**Obraz:** odbita jak kaczka na wodzie purchawka, która pod stopami pęka chmurą zarodników.
1. Zapowiedź: 0,07–0,14 krople jadu lecą łukiem w prawo za wyciągniętą dłonią.
2. Uwolnienie: 0,14 płaska smuga 3 st. tuż nad ziemią.
3. Droga: 0,14–0,34 **trzy odbicia** (wysokości 1,2 / 0,8 / 0,4 st.), przy każdym plamka jadu i kreska kurzu wzdłuż lotu. Wymaga parametru łuku na umiejętność.
4. Uderzenie (`trapTrigger`): purchawka puchnie 0,8 → 2 st. w 0,08 s i pęka: **kopuła zarodników** rośnie po ziemi do 6 st. w 0,25 s, niska (3 st.), z ciemną zielenią na dole i jasnym brzegiem; tylko 10 kropli wyrzuconych w górę.
5. Ślad: kopuła opada w 0,9 s i zamienia się w cienką warstwę mgły 6 st. do 1,8 s; z kałuży 2 st. pojedyncze bąble. Przezroczystość ≥ 0,6 po 0,25 s, by nie zakryć telegrafów.
6. Dźwięk i kamera: trzy mokre klapnięcia coraz ciszej; potem „puf” i syk. Wstrząs 0,12; przytrzymanie 0,04 s; wrogowie zasłaniają się i zwalniają.
**Koszt:** rzut i założenie 4/0/0/1, zadziałanie 6/0/1/2. **Telefon:** kopuła i kałuża.

## snarefield
**Popisowa** (35 s, 5 wnyków w kręgu 8 st., każdy 3,5 st.). Ruch „Cyrkiel”: niski pełny obrót w prawo, wnyki z dłoni 0,20–0,40, `hit` 0,45 nagły stop na zamkniętym kręgu.
**Dziś: 3 · 1 · 3 · 3 · 2 · 4 · 4 = 2,9.** Szczęki przy zadziałaniu są dobre. Założenie popisowej umiejętności to pięć małych gwiazdek.
**Nie pasuje:** noga rysuje krąg, którego nie widać; stop w 0,45 bez akcentu; wnyki nie są ze sobą związane.
**Obraz:** cyrklem z własnego ciała Łowca zamyka krąg z pięciu paści spiętych jednym drutem.
1. Zapowiedź: 0,14–0,40 prawa stopa rysuje na ziemi łuk 3 st. zgodnie z ruchem wskazówek zegara (wstążka z `beams = 2`, `pre` od nogi).
2. Uwolnienie: 5 wnyków wychodzi kolejno z prawej dłoni, każdy z krótką nicią; kolejność punktów już zgadza się z obrotem.
3. Droga: nici ciągną się za wnykami do pola (do 30 st.); w 0,45 wszystkie odpadają od dłoni.
4. Uderzenie: 0,45 stop: **drut** napina się między wnykami w pięciokąt 8 st., światło obiega go raz w 0,20 s, każda paść odpowiada metalowym błyskiem; u stóp Łowcy krótki wał kurzu.
5. Ślad: drut wtapia się w ziemię 0,9 s; potem tylko wnyki. Po zadziałaniu jednego: jego szczęki (jak dziś, bez dodatkowej gwiazdy) i drgnięcie drutu do dwóch sąsiadów 0,2 s.
6. Dźwięk i kamera: narastający terkot, pięć szczęknięć, jeden wspólny brzęk struny; zadziałanie: ciężkie kłapnięcie. Wstrząs 0,22 w 0,45, 0,14 na wnyk; przytrzymanie 0,07 s na złapanym; wróg szarpnięty w dół.
**Koszt:** założenie 5/5/1/1 (+ 2 wiązki kręgu stopy, zgasłe przed drutem), zadziałanie 4/2/1/1. **Telefon:** pięciokąt i szczęki.

## huntersSnare
**Mocna** (12 s, 4 st., sam wybiera grupę, unieruchomienie 2 s). Ruch „Lasso”: zamach nad barkiem (0,10), rzut 0,14, `hit` 0,34 szarpnięcie w tył do prawego biodra, ciągnie dalej (0,41), lina puszcza (0,53).
**Dziś: 2 · 0 · 3 · 3 · 0 · 3 · 3 = 2,0.** Najsłabsza w klasie. Ruch jest o linie, a liny nie ma. Zadziałanie pożycza szczęki ze snarefield, więc dwie umiejętności mają ten sam kształt główny.
**Nie pasuje:** szarpnięcie (0,34) w pustkę; leci zwykły wnyk po łuku; „pnącza” to krótkie iskry.
**Obraz:** lasso kładzie na ziemi pętlę, która zaciska się na nogach i podrywa jeńca za kostki.
1. Zapowiedź: 0,03–0,14 pętla 1,4 st. kręci się nad prawym barkiem (wstążka z `beams = 2`), kolor liny.
2. Uwolnienie: 0,14 pętla otwiera się do 2,5 st. i wylatuje; lina 0,12 st. łączy ją z **prawą dłonią** (wiązka `follow`).
3. Droga: 0,14–0,34 łuk 3 st., pętla lekko koziołkuje, lina zwisa.
4. Uderzenie (założenie, 0,34): pętla pada na pełne 4 st. i w chwili szarpnięcia napina się do 3 st.; lina prostuje się jak struna, 0,41 drga, 0,53 puszcza i zwija się do ręki. Zostają cztery kołki i pętla, bursztynowy odblask co 2 s.
   Zadziałanie: **pętla** podrywa się z ziemi, 4 → 1 st. w 0,12 s na wysokość kolan (+2 st.), druga pętla łapie wyżej (+3 st.); koniec liny pręży się w bok do kołka.
5. Ślad: pętle trzymają 1,2 s i obluzowują się; włókna, kilka liści. Bez szczęk i bez wiru na ziemi.
6. Dźwięk i kamera: furkot lassa, plaśnięcie, napięta lina; zadziałanie: szybki świst i „trzask” węzła. Wstrząs 0,05 przy szarpnięciu, 0,15 przy złapaniu; przytrzymanie 0,07 s; wróg traci równowagę do tyłu.
**Koszt:** założenie 2/4/0/1, zadziałanie 5/6/1/1. **Telefon:** jedna pętla i lina. Kilka wnyków z drzewka (Dense Snares, Killing Field): lina tylko do pierwszego.

## falcon
**Popisowa** (36 s, wejście; ptak przez 20 s, pierwszy cios po 1 s). Ruch „Otwarta dłoń”: twarz przy ptaku nisko przy lewym kolanie (0,17–0,24), wyrzut w górę, `hit` 0,35 **prawa** dłoń w niebie, zawis 0,42, potem dłoń nad oczami (0,57–0,70).
**Dziś: 3 · 3 · 2 · 3 · 3 · 4 · 3 = 3,0.** Dłoń już poprawna. Pióra i wiatr są, ale nic nie pokazuje, że wyleciało coś **dużego**.
**Nie pasuje:** spirale wiatru wychodzą ze środka tułowia, nie z prawej dłoni; po 0,42 pusto, choć Łowca wypatruje.
**Obraz:** z otwartej dłoni rozkładają się wielkie skrzydła i jednym uderzeniem zabierają cały wiatr w górę.
1. Zapowiedź: 0,06–0,24 pióra zbierają się w niskiej dłoni, ciepłe światło 4 st. na twarzy Łowcy; 0,24–0,33 smuga za unoszoną dłonią; tuż przed 0,35 wszystko cichnie.
2. Uwolnienie: 0,35 nad dłonią rozkłada się **para skrzydeł** o rozpiętości 7 st. (po 2 łuki `slashBold` na stronę, bursztyn z wiatrem), jedno uderzenie w dół 0,12 s; podmuch odgina trawę w kręgu 5 st.
3. Droga: skrzydła zwijają się w smugę, która idzie za ptakiem z dłoni w górę 12 st. skrętem (jedna wstążka).
4. Uderzenie: krąg podmuchu na ziemi 5 st.; przez 0,1 s cień ptaka przelatuje w stronę celu.
5. Ślad: 8 piór opada 1,6 s; ptak krąży. Cios `falconStrike`: trzy smugi szponów zostają (dobre), odjąć pierścień i rdzeń: 3/3/0/0 co 2 s, bez wstrząsu.
6. Dźwięk i kamera: cichy szczebiot, jedno potężne uderzenie skrzydeł, krzyk w górze. Wstrząs 0,18; przytrzymanie 0 (0,03 s na szponach); cel ogląda się w górę po 0,6 s.
**Koszt:** 2+0+5 = 7/4/1/1. **Telefon:** skrzydła i jedna smuga.

## falconDive
**Mocna** (10 s, wymaga sokoła, `hit` 0,35 = obrażenia). Ruch „Człowiek-sokół”: ręce jak skrzydła (0,10–0,18), wstrzymany oddech (0,23), nurkuje; 0,35 całe ciało jedną skośną linią, 0,56 skrzydła hamują.
**Dziś: 3 · 0 · 3 · 3 · 1 · 4 · 3 = 2,4.** Trafienie dobre, ale to to samo co zwykły cios sokoła plus kreska z góry. Ptak pojawia się 6 st. nad celem na 0,06 s: nurkowania nie widać.
**Nie pasuje:** `sghFalconWake` kręci spiralę **w górę** wokół Łowcy, gdy ten leci w dół; 0,35 s zapowiedzi puste.
**Obraz:** sokół i Łowca pikują razem, a w miejscu trafienia ziemia rozchyla się jak dwa skrzydła.
1. Zapowiedź: 0,10–0,20 przy obu dłoniach krótkie pióra-smugi 2 st.; w tym czasie ptak wznosi się nad cel; 0,20–0,28 cisza, mały cień 1 st. pod celem.
2. Uwolnienie: 0,23–0,28 złożenie: smugi z dłoni wciągają się do tyłu wzdłuż ciała.
3. Droga: 0,25–0,35 **spadająca łza**: 16 st. z góry, skośnie od strony Łowcy, szpic 0,2 → 1,2 st. szerokości, wiatr z bursztynem. Wymaga `castFx` z celem (kontekst już go ma) i startu lotu ptaka przed zdarzeniem.
4. Uderzenie: 0,35 szpic w ziemi: kurz tylko w dwie strony, **dwa płaty V** po 5 st., podniesione na 2 st.; jeden pionowy szpon zamiast trzech.
5. Ślad: bruzda 3 st. w kierunku lotu 0,9 s, 5 piór; 0,56 podmuch hamowania u Łowcy 2 st. Bez spirali.
6. Dźwięk i kamera: krótki krzyk, gwizd opadający, tępe uderzenie i skrzydła. Wstrząs 0,18 w dół; przytrzymanie 0,07 s; cel przygięty do ziemi.
**Koszt:** 2+1+5 = 8/4/1/1. **Telefon:** łza i płaty. Samodzielne nurkowania z drzewka (`extras`) nie mają `castFx`: grają od punktu 3 skrócone do 0,06 s.

---

## Kontrola powtórek: umiejętność → kształt główny
| Umiejętność | Kształt główny | Tor / ogon | Kolor |
|---|---|---|---|
| aimedShot | stożek wylotowy za celem | idealna prosta / igła 9 st. | wiatr |
| doubleShot | dwa ukośne nacięcia (nożyce) | łuki z lewej i prawej / krótki 3 st. | wiatr, liść |
| heavyBolt | pionowy dysk nacisku | lekki opad / gruby, ciemny | żelazo, kurz |
| venomArrow | pionowy zaciek i kałuża | łuk zza rogu w prawo / lepki, faluje | jad |
| pinningShot | wbita strzała-gwóźdź i ściągnięty cień | stromo w ziemię / spłaszczony | liść, cień |
| netShot | namiot z liny | wysoki lob / luźne końce | lina |
| piercingArrow | grot V i dwie skiby | 35 st. po linii / rozchodzące się burty | wiatr, kurz |
| deadlyBolt | pionowe cięcie toporem | opad z góry / płat ostrza | cień jadu |
| stormArrow | korona pioruna na ziemi 8 st. | łamany / przeskakująca wiązka | fiolet burzy |
| heartseeker | złote pęknięcie szkła | po nici / cienki, zostaje w całości | złoto |
| volley | palisada na dalekim łuku | nisko, wachlarz | wiatr, drewno |
| arrowRain | ukośna kurtyna i las drzewc | z nieba, pochyło | wiatr, kurz |
| drive | zaciskający się wał | po brzegu, parami | kurz, liść |
| disengage | sylwetka z liści | płaski łuk | liść |
| windstep | szal wiatru w prawo | wstęgi przy ciele | wiatr |
| camouflage | opadający płaszcz z liści | z góry w dół | ciemny liść |
| huntersMark | trop i poroże nad głową | ślady po ziemi | żar |
| drawBead | punkt w górę i jedna przysłona | cienka linia | bursztyn |
| frostTrap | zamykające się lodowe kły | szron za dłonią | szron |
| venomSnare | niska kopuła zarodników | trzy odbicia | jad |
| snarefield | pięciokąt z drutu (paści: żelazne szczęki) | nici z obrotu | żelazo |
| huntersSnare | zaciskająca się pętla liny | lasso z liną do dłoni | lina, bursztyn |
| falcon | rozłożone skrzydła w górze (cios: trzy szpony) | skręt w górę | bursztyn |
| falconDive | łza z nieba i dwa płaty V | skos w dół | wiatr, bursztyn |

**Pary do pilnowania:** arrowRain / volley / drive (wszystkie zostawiają drzewca: w kręgu, na łuku, na brzegu, więc nie dawać innych śladów wspólnych); disengage / camouflage (liście w górę i postać / liście w dół i nic); drive / huntersSnare (oba się zaciskają: 12 st. kurzu wysokiego na 3,5 / 4 st. cienkiej liny); piercingArrow / falconDive (V leży wzdłuż linii / V stoi w miejscu); heartseeker / stormArrow (łamane linie w pionie do kamery, złote / po ziemi, fioletowe).

## Kolejność prac
0. **Wspólne:** W2 (przytrzymanie dla pocisków) i W3 (`launch`), potem W1 (tory). Małe zmiany, poprawiają kilkanaście umiejętności naraz.
1. **Używane co chwilę:** aimedShot, heavyBolt, doubleShot, venomArrow. Od 1. poziomu i setki użyć, więc decydują o odczuciu klasy; po nich zrobić jeden przegląd w Studio przed resztą.
2. **Najsłabsze, ruch bez efektu:** huntersSnare (2,0), huntersMark (2,1), pinningShot (2,3), falconDive (2,4), drive (2,4).
3. **Rdzeń walki:** deadlyBolt, volley, arrowRain, piercingArrow, frostTrap.
4. **Aury i ucieczki (z W5):** windstep (2,3), disengage, camouflage, drawBead.
5. **Popisowe:** heartseeker, snarefield, falcon, stormArrow (ta wymaga najmniej: jeden piorun w 0,27 i korona).
6. **Domknięcie:** venomSnare, netShot.

**Od razu, niezależnie od kolejki:** usunąć czerwony dym w `sghHeartMotes` i przestać używać `runeHunter` w `sghMarkReticle`.

## Propozycje tekstur (nie warunek)
- `antler.png`: połówka poroża do huntersMark (wiązki wystarczą na start).
- `track.png`: ślad łapy do tropu i skradania.
- `rope.png`: splot liny powtarzalny wzdłuż wiązki (huntersSnare, netShot).

## Do sprawdzenia w Studio
- Czy łuk wiązki 4 st. (pętla lassa, łuki poroża) nie łamie się przy 15 kl./s; grubość drutu snarefield i liny z 40 st. na telefonie.
- disengage: czy sylwetka z liści pokazuje się dokładnie tam, gdzie postać znika.
- drive: czy kurczący się wał idzie równo z przyciąganymi wrogami (0,22 s).
- pinningShot: tor do ziemi obok stopy, gdy cel się porusza.
- `perCast` w testach liczy tylko listę `impact`; projekty liczą całe rzucenie, więc sumy z notatki są ostrzejsze niż test.
