# Wojownik: audyt i projekt efektów (E00, 2026-12-23)
25 aktywnych umiejętności. Oceny z kodu (`SgWarrior.luau`, `SgVfxWarrior.luau`, `SkillVfx.luau`) i z toru ostrza policzonego kinematyką
ruchów (`tools/anim/film/dump.luau` + `kin.py`). **Nic nie było oglądane w Studio**: tor jest pewny, siła wrażenia jest oceną.

**Zapis.** Czas w sekundach względem `hit` (−0,30 = początek ruchu, 0 = trafienie). Punkty (x w prawo, y w górę, z; minus = przód) w studach od środka postaci
(HumanoidRootPart; stopy y −2,2). Koszt „E/W/Ś/Z” = emitery / wiązki / światła / obrazy na ziemi i stojące krążki, szczyt trafienia; zapowiedź osobno.
Ocena: pomysł · zapowiedź i uwolnienie · siła · czytelność · zgodność z ruchem · styl · oszczędność → średnia.
„r” = promień ze zdarzenia (przełomy go powiększają), nie stała.

## Wnioski wspólne (najpierw to)
1. **Cztery łuki `bladeSweep` idą pod prąd miecza.** W `swing()` dodatni `tilt` unosi prawą stronę, a `from > 0` zaczyna z lewej, więc łuk rusza z dołu po lewej
   i kończy u góry po prawej. Ruchy idą odwrotnie. Poprawka danych `slash` w `SkillVfx.luau`:

   | | dziś (from, to, tilt) | ostrze naprawdę | wpisać |
   |---|---|---|---|
   | mightyStrike | 70, −70, 55 | znad prawego barku na lewe biodro | **−70, 70, 55** |
   | brutalStrike | 80, −60, 70 | znad lewego barku za prawe kolano | **80, −60, −70** |
   | execute | 90, −90, 85 | z góry pionowo w ziemię | **−90, 60, 88** |
   | sunder | 40, −80, 30 | pionowo w dół, potem w prawo | **−90, 40, 88** (i osobne wydarcie) |

   `rend` jest już rysowany w górę i kończy z prawej; nie odwracać (uwaga w `INTEGRACJA.md` tego nie rozstrzyga). Brakuje mu startu z prawej i drugiego uderzenia.
2. **Łuk z punktów, nie z okręgu.** Potrzebny jeden pomocnik `strikePath(points, seconds)` (krzywa przez 4–6 punktów w układzie ciała, na wiązkach `beams`, z `pre`).
   Punkty podane niżej. Końcówka: długość ostrza 1-ręcznego ok. 3, dwuręcznego ok. 4 od chwytu; przy innej broni punkty skalować.
3. **Ten sam wybuch 24 razy.** `heart` + `hitStar` / `rays` / `star` otwiera wszystko poza bladeWhirl, a `SkillJuice` dokłada kolejną gwiazdę `hitStar`, iskry i pierścień
   pyłu. Zostawić gwiazdę tylko w mightyStrike, brutalStrike i shieldBash; gdzie indziej jądrem jest kształt główny + `SgKit.core` do 2 studów.
4. **Klatka uwolnienia jest za ciemna.** `SgKit.disc` domyślnie wchodzi 0,1 s. Krążki trafienia: `fadeIn = 0.02`.
   Zapowiedzi wygaszać 0,05 s przed trafieniem (dziś strumień leci równo do końca, nie ma ciszy).
5. **Zły punkt zaczepienia:** duel woła `partOf(ctx, "rightHand")`, a `SgKit.point` zna `"l"`, `"r"`, `"tip"`…; nieznana nazwa daje pierś.
   crushingBlow zbiera żar na mieczu, choć bije tarcza. advanceOrder świeci z miecza, choć rozkaz daje lewa dłoń. battleCry woła z głowy, choć krzyczy uniesione ostrze.
6. **`trail = true`** zdjąć z crushingBlow (miecz tylko schodzi z drogi, więc smuga niczego nie znaczy), cleave, earthquake, titansWrath: łuk z wiązek jest dokładniejszy.
7. **Zatrzymanie klatki przesuwa ciało.** Kawałki zgrane z późniejszą klatką (drugi takt rend, walenie w pierś) startują o `hitstop` później niż czas w tabeli.
8. **Reakcja wroga** idzie przez istniejące `HitFx` (błysk, odchylenie, `hitDir`). Projekt nie wymaga nowej; podaję kierunek, z którym efekt ma się zgadzać. Hitstop w propozycjach ≤ 0,10 s.
9. Koło sztandaru w `Library.banner` to krążek i 24 klocki Neon. To łamie zasadę „bez widocznych klocków Neon”; zamienić na jeden obraz `ring` (sekcja warBanner).

**Trzy rodziny, żeby gracz od razu wiedział, czym bije.** Wspólne: stal `#DCE6F2` / `#6F849C` i iskry `#FFC35C`. Miecz i tarcza: stal + stare złoto `#E0962A`, ziemia. Dwuręczna: węgiel
`#2E2828` + żar `#FF6A24`, brzeg `#FFC35C`, bez samej `RAGE` na dużej płaszczyźnie. Złoto ma ciało (`emission` ≤ 0,5), nie jest białym światłem.

**Telefon / niska grafika:** gra kształt główny + jeden emiter + dźwięk, bez światła. W „Koszt” podany wariant „tel.”.

---

## mightyStrike
**Zwykła** (4 s, hit 0,30). Dziś: 3 · 3 · 3 · 3 · **1** · 4 · 4 → 3,0. Klasyczny sierp stali, ale leci do góry, gdy miecz spada.
**Nie pasuje:** kierunek (wnioski 1). Ostrze kończy przy lewym biodrze już w +0,03, łuk kończy się w +0,08.
**Obraz:** jeden czysty, ukośny sierp chłodnej stali spada z prawego barku, a krawędź strzela iskrami tylko tam, gdzie wgryzła się we wroga.
1. Zapowiedź −0,14…−0,05: ostrze stoi za barkiem (0,3; 3,8; 3,1). Cienka smuga stali 0,25 st. zjeżdża od chwytu do czubka i gaśnie: błysk „naostrzone”.
2. Uwolnienie 0: `hitStar` 4 st., 0,10 s, `#FFE6A8`; reszta ciemna.
3. Droga −0,06…+0,04: `strikePath` (1,0; 4,9; 0,8) → (0,6; 2,7; −4,0) → (−2,3; −2,1; −2,4); pas 1,1 st. `#6F849C`→`#46566A`, brzeg 0,3 st. `#FFE6A8`; życie 0,22 s.
4. Uderzenie: 18 iskier wzdłuż stycznej (w lewo w dół), stożek 25°, 26 st./s; kłąb stalowego pyłu 2 st.
5. Ślad 0,6 s: na wrogu jedna ukośna, stygnąca kreska 1,8 × 0,12 st., `#FFC35C`→`#FF6A24` (metal, nie rana). Na ziemi nic.
6. Dźwięk: krótki świst, suche „tszk” stali o blachę, bez basu. Wstrząs 0,18, hitstop 0,06. Wróg odchyla się w lewo.
**Koszt:** 6/3/1/0, zapowiedź 1/1; tel. 1/1/0/0.

## brutalStrike
**Zwykła** (4 s, hit 0,30). Dziś: 3 · 3 · 3 · 3 · **1** · 3 · 3 → 2,7. Taśmy przy czubku, gwiazda, stojący pierścień i łuk pod prąd: cztery pomysły naraz.
**Nie pasuje:** kierunek (wnioski 1); pierścień stoi prosto, a cios idzie w dół w prawo.
**Obraz:** kowal wali w rozgrzane żelazo i spod ostrza tryska płaski wachlarz stopionych iskier.
1. Zapowiedź −0,20…−0,05: ostrze nad lewym barkiem rozgrzewa się od nasady do czubka: 3 świecące ziarna 0,7 st. od węgla do żaru. Bez taśm.
2. Uwolnienie 0: `hitStar` 5 st. `#FFC35C`, 0,10 s, światło 9 st.
3. Droga −0,06…+0,03: `strikePath` (−2,1; 4,8; −1,3) → (−0,5; 3,5; −4,4) → (3,7; −1,6; −3,7); wąski pas 0,7 st. węgla, brzeg żaru 0,35 st.
4. Uderzenie, **kształt główny:** wachlarz 110°, promień 6 st., z punktu trafienia w prawo w dół; 34 równoległe iskry `#FFE6A8`→`#FF6A24`, 0,35 s, odbijają się nisko nad ziemią; 8 okruchów kamienia.
5. Ślad 0,8 s: 10 iskier dogasa na ziemi po prawej, smuga dymu 1,5 st. Przy +0,14 (ostrze staje i drga) druga, mała porcja 6 iskier.
6. Dźwięk: młot o kowadło z niskim dzwonem i sypnięcie iskier. Wstrząs 0,28, hitstop 0,08. Wróg w prawo w dół.
**Koszt:** 6/3/1/0, zapowiedź 1/0; tel. 1/1/0/0.

## cleave
**Zwykła** (7 s, stożek 90°, r 10, hit 0,27). Dziś: 3 · 3 · 3 · 4 · 4 · 4 · 3 → 3,4. Najlepiej zgrany łuk klasy (lewa → prawa). Siedem promieni pod sierpem zaciera go w klin.
**Nie pasuje:** ostrze sięga ok. 5 st., cios 10; promienie nie tłumaczą różnicy. Podwójna smuga (`trail`).
**Obraz:** żniwiarz: poziomy sierp schodzi z ostrza i kosi dalej sam, aż po kraniec stożka.
1. Zapowiedź −0,12…−0,05: ostrze leży z lewej z tyłu (−4,3; 0,1; 1,5); trawa pyłu 4 st. szer. kładzie się ku ostrzu (wciąganie w lewo).
2. Uwolnienie 0: ostrze mija środek; brzeg sierpa biały przez 1 klatkę. Bez gwiazdy w środku stożka.
3. Droga −0,07…+0,16, **kształt główny:** łuk 90° (+25° z obu stron), wysokość +0,4, rośnie z promienia 5 do r; pas 2,2→0,9 st. `#6F849C`, brzeg `#FFE6A8` 0,4 st. Czoło gaśnie dokładnie na r.
4. Uderzenie: na każdym trafionym mały poziomy błysk 1,8 st., 0,1 s (najwyżej 4); 14 iskier z brzegu w prawo.
5. Ślad 0,7 s: niska smuga pyłu po łuku r × 0,95, 12 cząstek kładzie się w prawo.
6. Dźwięk: szeroki, niski świst od lewej do prawej, na końcu metaliczny pogłos. Wstrząs 0,18, hitstop 0,05. Wrogowie w prawo.
**Koszt:** 6/4/0/0, zapowiedź 1/0; tel. 1/2/0/0. Zdjąć 7 smug i `trail`.

## shieldSweep
**Zwykła** (7 s, stożek 100°, r 6, odepchnięcie 4, hit 0,24). Dziś: 3 · 3 · 3 · 3 · **2** · 4 · 3 → 3,0.
**Nie pasuje:** tarcza wspina się z dołu po prawej (0,7; −1,0; −0,7) przez pierś wroga na lewy bark (−1,3; 1,7; −0,3). Efekt jest płaski (`tilt 0`) na jednej wysokości.
**Obraz:** tarcza nabiera wrogów jak szufla i wyrzuca przed sobą stromą zasłonę ziemi.
1. Zapowiedź −0,11…−0,07: tarcza nisko przy ziemi; pył 2 st. zsuwa się pod jej krawędź, jeden złoty błysk na okuciu.
2. Uwolnienie 0: krawędź tarczy zapala się na całej długości `#F2C14E`, 0,06 s.
3. Droga −0,07…+0,09: skośna wstęga-rampa, `swing` −65→65, `tilt −35`, promień 0,72 r; szer. 1,8 st. `#E0962A`, `emission 0.35`. Jeden pas i jeden brzeg.
4. Uderzenie, **kształt główny:** kurtyna pyłu i grud na łuku 100°, wysoka z prawej na 1, z lewej na 4 st.; 24 cząstki dymu w 5 krokach co 0,02 s od prawej, 12 grud.
5. Ślad 0,8 s: grudy opadają na r + 2 (tam lądują odepchnięci), pył osiada.
6. Dźwięk: szorowanie żelaza po żwirze w górę tonu, głuche „łup” drewna. Wstrząs 0,2, hitstop 0,05. Wróg w tył i w górę.
**Koszt:** 6/3/1/0, zapowiedź 1/0; tel. 1/2/0/0.

## bladeWhirl
**Zwykła** (8 s, r 8, 3 fale co 0,20 od 0,18). Dziś: 3 · 2 · 3 · 3 · **2** · 4 · **2** → 2,7. Pierścień, drugi pierścień, dysk, dwa wiatry, wir na ziemi; na trzech falach się nakładają.
**Nie pasuje (policzone):** w chwili każdej fali ostrze jest **na wprost** (0; 0,6; −4,6) i skręca w lewo. Pierścień trafienia zaczyna już na wprost i kręci dobrze; źle jest reszta:
- zapowiedź startuje z prawej z tyłu i robi 0,9 obrotu, a ostrze przechodzi wtedy tylko z prawej strony na wprost (ok. 80°);
- drugi pierścień pół obrotu dalej sugeruje drugie ostrze;
- po ostatniej fali efekt robi cały obrót, a ostrze hamuje już z lewej (−4,5; 0,3; 0,6) w +0,10;
- pierścień leży ok. 0,6 st. za nisko (y 0 zamiast 0,6).
**Obraz:** jedno ostrze toczy wokół Wojownika stalową obręcz, coraz jaśniejszą z każdym obrotem.
1. Zapowiedź −0,10…0: jedna smuga od (4,5; −0,3; −1,2) do czoła, narasta 0,3→1 st.; pył spod prawej stopy.
2. Uwolnienie 0 / 0,2 / 0,4: błysk 1,5 st. zawsze na wprost (0; 0,6; −4,6), jasność 0,8 / 1,0 / 1,3.
3. Droga, **kształt główny:** jedna kometa po okręgu: głowa na promieniu 4,7, y +0,6, w lewo, obrót 0,2 s; ogon 270° gaśnie od `#DCE6F2` do `#46566A`, szer. 1,6 st. Przełomy: tyle obrotów, ile fal.
   Ostatnia fala: tylko 110° i hamowanie; ogon zostaje z lewej 0,15 s.
4. Uderzenie: iskry stycznie z głowy przy trafieniu (10 na falę); na ziemi cienki pierścień pyłu rośnie 4,7→r i pokazuje zasięg.
5. Ślad: po ostatniej fali ostrze rysuje po lewej krótką bruzdę pyłu 2 st., 0,8 s.
6. Dźwięk: trzy świsty rosnące o ton, każdy z tupnięciem; na końcu zgrzyt hamowania. Wstrząs 0,08 / 0,08 / 0,2, hitstop 0,03 tylko na ostatniej. Wrogowie w lewo.
**Koszt:** w szczycie dwóch fal 5/6/1/2, zapowiedź 1/1; tel. 1/2/0/1. Usunąć: drugi pierścień, dysk, wiatry, powłokę gwiazdek.

## charge
**Mocna** (12 s, zasięg 25, zdarzenie 0,15, zderzenie +0,15). Dziś: 3 · 3 · 3 · 4 · 4 · 4 · 3 → 3,4. Czas (`coreDelay 0.15`) dobry. Sześć równoległych kresek jest bez kształtu.
**Nie pasuje:** taranem jest lewy bark za tarczą, a błysk jest na środku celu; broń wlecze się z prawej z tyłu bez śladu.
**Obraz:** taran przebija korytarz w powietrzu, a powietrze zatrzaskuje się za nim na wrogu.
1. Zapowiedź −0,15…0: spod prawej stopy 14 grud w tył, pył kładzie się pod nogami.
2. Uwolnienie 0: bufor pyłu 2,5 st. zostaje w miejscu startu (widać, skąd ruszył).
3. Droga 0…+0,12, **kształt główny:** korytarz: 4 smugi na rogach prostokąta 3 × 4 st. zbiegają się w punkt lewego barku przy celu; `#DCE6F2` 0,35 st., życie 0,25 s; środek pusty. Z prawej cienka bruzda iskier od wleczonego ostrza (y −2).
4. Uderzenie +0,15 na (−0,6; 0,8; −1,5): jądro 2 st. stali, dwa kłęby pyłu rozchodzą się na boki po 5 st. jak od dziobu, 10 odłamków w przód.
5. Ślad 1,2 s: bruzda pyłu na ostatnich 6 st. drogi.
6. Dźwięk: trzy szybkie kroki, pęd powietrza, ciężkie „bum” drewna i blachy. Wstrząs 0,35, hitstop 0,08. Wróg prosto w tył.
**Koszt:** 7/4/1/1, zapowiedź 1/0; tel. 2/2/0/0.

## taunt
**Mocna** (20 s, r 15, hit 0,20). Dziś: 3 · 3 · 2 · 3 · 3 · 3 · 3 → 2,9. Czerwony wybuch w piersi i pierścienie do środka: czerwień bez powodu.
**Nie pasuje:** w +0,16 i +0,32 lewa pięść bije w pierś; efekt milczy.
**Obraz:** Wojownik rozwiera ramiona i ściąga na siebie spojrzenia: z krawędzi koła biegną ku niemu ziemne promienie.
1. Zapowiedź −0,20…−0,05: pył cofa się od stóp na 2 st.; chwila pustki.
2. Uwolnienie 0: pierś zapala się matowym bursztynem 1,8 st., 0,08 s.
3. Droga 0…+0,35, **kształt główny:** 8 szprych z r do 2 st. od stóp: niskie smugi pyłu 0,8 st. z głową żaru `#FF8E3C`; biegną do środka i wzbijają przed nim próg pyłu.
4. Uderzenie: każdy uderzony wróg (najwyżej 6) dostaje krótki grot żaru 1 st. nad głową skierowany ku Wojownikowi, 0,4 s; dalej prowadzi aura „taunt”.
5. Ślad: +0,16 i +0,32 stuk w pierś: pierścień 2→4 st. na wysokości piersi, 0,25 s.
6. Dźwięk: ryk „no chodź!”, dwa głuche stuki o napierśnik. Wstrząs 0,15 i dwa po 0,06, bez hitstopu. Wrogowie zwracają się do niego.
**Koszt:** 5/6/1/2 (szprychy: 4 wiązki + 4 z cząstek); tel. 1/4/0/1.

## duel
**Mocna** (30 s, zasięg 15, krąg 12, hit 0,22). Dziś: 3 · **1** · 2 · 2 · **2** · 3 · 4 → 2,4.
**Nie pasuje:** `"rightHand"` nie istnieje (wnioski 5); wskazuje lewa ręka (−0,9; 1,2; −1,9), broń leży na barku. W +0,28 i +0,42 ręka ciska w ziemię „tu!”, efekt milczy. Pierścienie 4,5 st. nie pokazują kręgu 12, który idzie za Wojownikiem.
**Obraz:** Wojownik wypala na ziemi arenę dla dwóch: cienki krąg i jedną kreskę między nim a wyzwanym.
1. Zapowiedź −0,14…−0,04: trzy ziarna żaru biegną po lewym ramieniu do palca.
2. Uwolnienie 0: kreska światła od palca do piersi wroga, 0,2 st., 0,12 s, `#FFC35C`.
3. Droga +0,05…+0,25: po ziemi od Wojownika do wroga biegnie wypalana linia 0,4 st.
4. Uderzenie +0,28, **kształt główny:** krąg o promieniu `circle` (12) zapala się wokół Wojownika od dwóch przeciwnych punktów, 0,2 s; `ring` żaru, podąża za nim 1,4 s. Drugi rzut ręki +0,42: krąg jaśnieje raz.
5. Ślad: krąg gaśnie do +1,8; 8 iskier przy stopach wyzwanego. Potem samo oznaczenie statusu.
6. Dźwięk: krótki okrzyk, dwa uderzenia obcasa, syk przypalanej ziemi. Wstrząs 0,1, bez hitstopu. Wróg robi pół kroku w tył.
**Koszt:** 3/3/1/1, zapowiedź 1/0; tel. 0/1/0/1.

## rend
**Mocna** (10 s, hit 0,32). Dziś: 3 · 3 · 3 · 3 · **2** · 4 · 3 → 3,0. Krzyż dwóch kresek na wrogu to cięcia, których ciało nie robi.
**Nie pasuje:** ruch ma dwa takty: ostrze wchodzi z dołu od prawej (4,7; −0,8; −1,8) → (0; 0,9; −5,3), wbija się, a w +0,12…+0,16 zostaje **wyrwane w górę w prawo** (1,2; 4,9; −2,9) → (3,0; 5,3; −0,5). Efekt kończy się na pierwszym takcie.
**Obraz:** hak: ostrze wchodzi cicho pod pancerz, a potem wyrywa z wroga pionowy szew żaru.
1. Zapowiedź −0,16…−0,05: ostrze nisko z prawej skrobie ziemię, 1 iskra co 0,02 s.
2. Uwolnienie 0 (ciche): głuchy błysk 1,5 st. przy brzuchu wroga, hitstop 0,05. Cisza 0,08 s.
3. Droga: −0,08…0 wąski pas stali 0,6 st. po punktach powyżej; +0,12…+0,18 szeroki pas żaru 1,2 st. do góry w prawo.
4. Uderzenie +0,12, **kształt główny:** pionowe rozdarcie 5 st. na wrogu: dwa brzegi światła rozchodzą się na 0,9 st. w środku i zamykają w 0,25 s, `#FF6A24` z brzegiem `#FFC35C`, w szczelinie węglowy dym; 20 iskier **w górę w prawo** za ostrzem.
5. Ślad 1,2 s: szew stygnie jako 3 iskierki, dym `#2E2828` 2 st. Bez kropli i czerwonej mgły.
6. Dźwięk: niskie „hrk” wejścia, cisza, darcie blachy w górę tonu. Wstrząs 0,1 i 0,32 w +0,12, bez drugiego hitstopu. Wróg najpierw się kuli, potem idzie w górę.
**Koszt:** 6/6/1/0, zapowiedź 1/0; tel. 1/3/0/0. `furyConsume`: patrz „Wydana furia”.

## sunder
**Mocna** (12 s, hit 0,32). Dziś: 3 · 3 · 3 · 3 · **2** · 3 · 3 → 2,9. Kolejny ten sam sierp i szczelina w ziemi, choć ruch niczego w ziemi nie robi.
**Nie pasuje:** ostrze spada pionowo (0,4; 6,1; −1,2) → (0,1; −0,6; −5,0) i od +0,04 do +0,16 zrywa w prawo do biodra (3,6; 1,9; −2,6).
**Obraz:** ostrze jak kilof wchodzi w bark i wyrywa z wroga jedną wielką blachę.
1. Zapowiedź −0,16…−0,05: ostrze nad głową; cienka pionowa kreska stali 3 st. gaśnie w górę.
2. Uwolnienie 0: punktowy błysk 1,8 st. na barku celu, `#FFE6A8`.
3. Droga −0,05…+0,02: prosta pionowa smuga 0,35 st.; bez sierpa.
4. Uderzenie +0,06…+0,45, **kształt główny:** jedna duża płyta (`iceShard` barwiony `#6F849C`, emisja 0, 2,4 st.) wylatuje łukiem 5 st. w prawo z obrotem i spada; za nią 10 małych odłamków i 3 zgrzytające kreski iskier po drodze ostrza.
5. Ślad 0,9 s: płyta leży i gaśnie; na barku wroga stygnie kreska żaru 1 st.
6. Dźwięk: „kłap” kilofa, przeciągły jęk giętej blachy, brzęk o ziemię w +0,45. Wstrząs 0,25, hitstop 0,08. Wróg najpierw w dół, potem szarpnięty w prawo.
**Koszt:** 5/3/1/0, zapowiedź 0/1; tel. 1/1/0/0. Szczelina i pęknięcia do usunięcia.
*Tekstura do rozważenia (nie wymóg):* `armorPlate`, pojedyncza wygięta blacha z nitem.

## shieldBash
**Mocna** (12 s, hit 0,22). Dziś: 3 · 3 · 4 · 4 · 4 · **2** · 4 → 3,4. Poziomy kierunek i stojący pierścień pasują do prostego ciosu.
**Nie pasuje:** gwiazdki wokół głowy są kreskówkowe i dublują aurę `stunned`; docisk w +0,22 bez echa.
**Obraz:** wróg dostaje w twarz gongiem: stojące kręgi dźwięku wychodzą z tarczy jeden za drugim.
1. Zapowiedź −0,10…−0,06: tarcza za lewym barkiem (−1,4; 1,4; 0,2), złoty błysk przesuwa się po okuciu.
2. Uwolnienie 0 na (−0,7; 1,7; −1,8): `hitStar` 4,5 st. `#F2C14E`, 0,08 s.
3. Droga: brak pocisku; 2 cienkie kreski z łokcia do tarczy, 0,08 s.
4. Uderzenie, **kształt główny:** 3 stojące kręgi `ring` 1,5→4,5 st. co 0,05 s, każdy 1,2 st. dalej za wrogiem; złoto coraz ciemniejsze; stożek 14 iskier w przód.
5. Ślad: +0,22 docisk: jeden słaby krąg 2 st.; pył 1,5 st. przy lewej stopie; 0,6 s.
6. Dźwięk: głuchy gong z urwanym ogonem, w +0,22 stuk drewna. Wstrząs 0,3, hitstop 0,09. Głowa wroga prosto w tył.
**Koszt:** 5/2/1/3, zapowiedź 1/0; tel. 1/0/0/1. `sgwShieldBashStun` usunąć.

## vindicate
**Mocna** (10 s, hit 0,30). Dziś: 2 · 3 · 3 · 3 · **1** · **2** · 3 → 2,4.
**Nie pasuje:** ciało robi pchnięcie: miecz pionowo (0,1; 4,9; −1,2) do −0,10, potem po rancie tarczy prosto w oczy (−0,3; 1,3; −4,9). Efekt rysuje ukośne cięcie i słup z nieba, czyli język Kapłana.
**Obraz:** wyrok: wzdłuż ostrza wystrzela wąski, złoty sztych, który przechodzi wroga na wylot.
1. Zapowiedź −0,30…−0,10: każdy blok z ostatnich 6 s (do 3) to złota kreska na mieczu od rantu ku czubkowi, jeśli dane są u klienta; inaczej jedna. Runa pod stopami do usunięcia.
2. Uwolnienie −0,02…0: kreski zbiegają się w sztych; 1 klatka jasności, światło 10 st.
3. Droga −0,05…+0,03, **kształt główny:** lanca 9 st. od rantu tarczy przez cel: rdzeń 0,35 st. `#FFF1BE`, płaszcz 1,1 st. `#E0962A`, zwęża się do zera; życie 0,28 s.
4. Uderzenie: za plecami wroga wąski stożek 16 iskier (15°, 6 st.), przy wlocie krążek 1,2 st.
5. Ślad 0,8 s: smuga po lancy rozpada się na 10 złotych drobin opadających prosto.
6. Dźwięk: stuk głowicy o rant (−0,15), cisza 0,08 s, czyste „ting” i świst na wylot. Wstrząs 0,22 wzdłuż ciosu, hitstop 0,09. Wróg w tył.
**Koszt:** 4/4/1/1, zapowiedź 0/3; tel. 1/2/0/0.

## crushingBlow
**Mocna** (16 s, hit 0,40). Dziś: 3 · 2 · 4 · 4 · **1** · 4 · 3 → 3,0.
**Nie pasuje:** żar zbiera się na czubku miecza (3,6; 3,1; −0,9), a młotem jest **tarcza w lewej dłoni** nad głową (−0,3; 2,7; −0,1). Schodzi (−0,5; 1,6; −1,7) w 0 i dociska pas wroga (−0,4; 0,4; −2,1) do +0,10. Smuga miecza (`trail`) nic nie znaczy.
**Obraz:** nad wrogiem zatrzaskuje się żelazne wieko wielkości wozu i wbija go w ziemię.
1. Zapowiedź −0,18…−0,06: od tarczy w górę idzie cień i pył; 2,5 st. nad nią powstaje poziomy krążek 5 st., prawie przezroczysty.
2. Uwolnienie 0: krążek na głowie wroga, brzeg `#F2C14E`; 0,05 s najjaśniejszy.
3. Droga −0,06…+0,10, **kształt główny:** poziomy krążek-wieko (`runeWarrior`, r 2,5, ciemne złoto) spada z y +5 do y 0 razem z tarczą i tam gaśnie.
4. Uderzenie +0,10 (pełny docisk): krater `cracks` 3,5 st., niski krąg pyłu 5 st., 16 kamieni pionowo w górę 3 st. Obrażenia i tak lecą w 0, więc w 0 jest błysk brzegu i pierwszy huk.
5. Ślad 1,5 s: pęknięcia, 6 kamyków drga i opada.
6. Dźwięk: ciężkie wieko skrzyni: „ŁUP” i dudnienie, miech powietrza spod spodu. Wstrząs 0,45, hitstop 0,10. Wróg prosto w dół, kolana ugięte.
**Koszt:** 6/0/1/3, zapowiedź 1/0/0/1; tel. 1/0/0/2.

## execute
**Mocna** (10 s, hit 0,40). Dziś: 3 · 3 · 3 · 3 · **1** · 4 · 3 → 2,9. Kończący cios wygląda jak ciemniejszy mightyStrike i leci w górę.
**Nie pasuje:** ostrze stoi nad głową (1,0; 6,4; 0,8) do −0,09, spada pionowo (−0,2; −0,5; −5,2) i wbija się w ziemię (−0,2; −1,9; −5,1) w +0,07. Potem cisza do +0,24; efekt sypie wtedy najmocniej.
**Obraz:** gilotyna: pionowa, czarna kreska wyższa od dwóch ludzi spada jednym ruchem i świat na chwilę milknie.
1. Zapowiedź −0,28…−0,09: koło ostrza zostawia ślad dymu; w −0,09 wszystko gaśnie (0,06 s nic).
2. Uwolnienie 0: brzeg kreski biały 1 klatkę, bez gwiazdy.
3. Droga −0,03…+0,05, **kształt główny:** pionowa płaszczyzna w osi ciosu, z y +7 do ziemi, węgiel `#2E2828` 1,6 st. i brzeg żaru 0,35 st. z przodu; zostaje 0,30 s nieruchoma, zwęża się do nitki.
4. Uderzenie +0,07: w ziemi prosta szczelina żaru 5 st. przed Wojownikiem (nie gwiazda); 14 iskier na boki, nisko. Przy celu < 30% HP: kreska 9 st. i wstrząs 0,5, jeśli zdarzenie to niesie.
5. Ślad +0,24…+1,4: popiół (`dust`, `#2E2828`) opada pionowo; szczelina stygnie.
6. Dźwięk: skrzyp uniesienia, cisza, jedno tępe uderzenie bez ogona, na końcu wydech. Wstrząs 0,4, hitstop 0,10. Wróg w dół.
**Koszt:** 5/4/1/1, zapowiedź 1/0; tel. 1/2/0/0.

## warStomp
**Mocna** (18 s, r 6, hit 0,30). Dziś: 4 · 3 · 4 · 4 · **2** · 4 · 3 → 3,4.
**Nie pasuje:** bije **prawa stopa** w (1,3; −1,9; −0,7), a wszystko wychodzi ze środka postaci. Ugięcie w +0,06.
**Obraz:** but zostawia w ziemi rozżarzony ślad, od którego pęka cała okolica.
1. Zapowiedź −0,18…−0,06: prawe kolano w górze; kamyki pod uniesioną stopą drżą i zsuwają się do środka 2 st.
2. Uwolnienie 0: krótki, płaski błysk 2,5 st. pod stopą.
3. Droga 0…+0,12, **kształt główny:** 6 łamanych szczelin żaru od stopy; końce leżą na okręgu r **wokół Wojownika** (prawdziwy zasięg); 0,5→0,15 st.
4. Uderzenie: pęknięcia pod szczelinami, 16 kamyków podskakuje na 1,5 st. na całym polu i pada naraz w +0,35.
5. Ślad 1,4 s: szczeliny stygną od końców do stopy; na końcu świeci sam odcisk.
6. Dźwięk: tupnięcie i kamienny trzask biegnący na zewnątrz, stuk kamyków. Wstrząs 0,45, hitstop 0,06. Wrogowie podskakują pół studa (jeśli reakcja jest dostępna).
**Koszt:** 5/6/1/2, zapowiedź 1/0; tel. 1/4/0/1.

## earthquake
**Mocna** (14 s, r 12, hit 0,48). Dziś: 2 · 3 · 3 · 4 · **2** · 4 · 4 → 3,1. Pierścień pyłu jak wszędzie.
**Nie pasuje:** miecz wbija się z prawej (4,1; −1,9; −0,4), a wybuch jest pośrodku. Skok od −0,36 do −0,04 bez śladu.
**Obraz:** miecz wbija się w ziemię, a ta staje dęba: krąg skalnych płyt podnosi się falą i kładzie z powrotem.
1. Zapowiedź −0,38…−0,06: wybicie: kopuła pyłu 3 st. zostaje na ziemi; na 0,1 s przed trafieniem żwir wokół unosi się 0,5 st. i zawisa.
2. Uwolnienie 0: błysk żaru 2 st. przy czubku miecza.
3. Droga 0…+0,30: fala płyt biegnie od miecza na zewnątrz.
4. Uderzenie, **kształt główny:** dwa kręgi płyt (6 na 0,45 r w +0,06; 8 na 0,9 r w +0,18): kliny 2 × 1,2 × 0,5 st., Slate `#5E5348`, bez Neonu; unoszą się 1,2 st., pochylone na zewnątrz, stoją 0,15 s i opadają. Pierścień pyłu do r.
5. Ślad 1,8 s: `cracks` 0,9 r, mgła pyłu, płyty zapadają się pod ziemię.
6. Dźwięk: huk, narastający pomruk skał, sypki żwir. Wstrząs 0,6 z ogonem 0,5 s, hitstop 0,08. Wrogowie odchylają się od środka.
**Koszt:** 7/0/1/2 + 14 zwykłych części z puli; tel. 1/0/0/2 + 6 płyt. Płyty nie zasłaniają: maks. 1,2 st. nad ziemią.

## intercept
**Mocna** (16–12 s, zasięg 25, hit 0,15). Dziś: 3 · 3 · 3 · 3 · **2** · 3 · 3 → 2,9.
**Nie pasuje:** lądowanie na kolanie jest w +0,09, tarcza zamyka dach nad sojusznikiem w +0,29; błysk, pył i osłona lecą w 0.
**Obraz:** złoty łuk skoku kończy się dachem z tarczy, który zamyka się nad sojusznikiem.
1. Zapowiedź −0,12…0: błysk na okuciu lewej ręki, pył spod stóp.
2. Uwolnienie 0: podmuch 2 st. w miejscu startu.
3. Droga 0…+0,09, **kształt główny:** jeden łuk o wysokości 4 st. od startu do celu, złota wstęga 1,0 st. z ciemnym brzegiem; gaśnie od startu w 0,4 s.
4. Uderzenie: +0,09 pył 3 st. pod kolanem; +0,29 dwie skośne płaszczyzny światła 3 × 2 st. spotykają się nad sojusznikiem w kalenicę, 0,5 s.
5. Ślad 1 s: cienka nić Wojownik–sojusznik (zostaje z dzisiejszego), 6 drobin zsuwa się po dachu. Wariant „na sobie”: tylko dach.
6. Dźwięk: skok, stuk kolana, zatrzaśnięcie okutych desek w +0,29. Wstrząs 0,2 w +0,09, bez hitstopu.
**Koszt:** 5/5/1/1, zapowiedź 1/0; tel. 1/3/0/0.

## warBanner
**Mocna** (30 s, r 15, hit 0,40). Dziś: 3 · 3 · 3 · 3 · 4 · **2** · 3 → 3,0. Słup światła jak u Kapłana; stała obecność to krążek i 24 klocki Neon.
**Nie pasuje:** drzewce zatacza łuk nad głową od prawej (4,5; 1,7; −1,1) → (1,7; 5,0; −0,7), a zbieranie jest tylko w dłoni. W +0,30 tarcza otwiera się w lewo ku swoim: cisza.
**Obraz:** nad wbitym drzewcem na chwilę rozwija się chorągiew ze światła, wysoka jak dom.
1. Zapowiedź −0,30…−0,10: za czubkiem idzie szeroka, miękka wstęga koloru klasy, jak łopot płótna.
2. Uwolnienie 0 w (1,45; stopy; −0,6): pył, 6 grud, krótki błysk przy grocie.
3. Droga 0…+0,20: światło biegnie po drzewcu w górę.
4. Uderzenie +0,20…+1,2, **kształt główny:** płótno 6 × 4 st. z 3 równoległych wiązek falujących po krzywej, kolor klasy z brzegiem `#F2C14E`, `emission 0.4`, od y +4 do +8 z boku drzewca; zwija się w prawdziwe płótno. Fala `ring` po ziemi do r w 0,35 s.
5. Ślad i obecność 12 s: jeden spokojny krąg `ring` o promieniu r (przezroczystość 0,6, krycie faluje co 2 s) zamiast klocków Neon; środek pusty. Na sojusznikach zostaje aura.
6. Dźwięk: wbicie drzewca, trzask rozwijanego płótna, odległy róg w +0,30. Wstrząs 0,25.
**Koszt:** 5/4/1/2, zapowiedź 1/1; tel. 1/1/0/1.

## carnage
**Popisowa / wzmocnienie** (45 s, 8 s działania, hit 0,40). Dziś: 3 · 2 · 3 · 3 · **1** · 3 · 3 → 2,6.
**Nie pasuje:** w 0 pięść (−1,0; −1,3; −1,5) bije w ziemię, a efekt dopiero **zaczyna wciągać** wir do piersi i wybucha w +0,36. Kulminacja jest po ciosie, w złym miejscu.
**Obraz:** pięść otwiera pod ziemią piec: z miejsca ciosu wali w górę komin żaru wyższy od Wojownika.
1. Zapowiedź −0,25…−0,06: wciąganie przeniesione tutaj: 3 żarowe spirale r 4→0,3 do lewej pięści przy głowie (−1,4; 2,0; 0). 0,06 s ciszy, gdy ciało spada.
2. Uwolnienie 0: płaski, biały błysk 2 st. pod pięścią, światło 14 st. `#FF8E3C`.
3. Droga 0…+0,10: żar biegnie z pięści po ziemi 3 st.
4. Uderzenie, **kształt główny:** komin 9 st. wysoki, 2 st. u dołu, 3,5 u góry: 2 wiązki żaru + 26 cząstek `flame` 1,2→0,3 st. w górę 18 st./s, węglowy dym nad nim; 0,35 s pełny, 0,3 s gaśnie. Drugi, niski wyrzut 3 st. przy zrywie w +0,28.
5. Obecność 8 s (aura `carnage`): żar na obu barkach i przedramieniu z bronią, 4 iskry/s za ruchem, światło 7 st. bije co 1 s. Postać niezasłonięta; bez dużych płomieni wokół ciała.
6. Dźwięk: wdech miecha, uderzenie, ryk paleniska; w tle bicie serca, cicho. Wstrząs 0,45, hitstop własny 0,06.
**Koszt:** 7/2/1/2, zapowiedź 1/3; tel. 2/1/0/1.

## bloodlust
**Popisowa / wzmocnienie** (60 s, 12 s działania, hit 0,40). Dziś: **2** · 2 · 2 · 3 · **1** · 3 · 3 → 2,3. Czerwony kłąb; najsłabszy pomysł pośród „oddechów furii”.
**Nie pasuje:** lewa pięść chwyta coś przy prawym kolanie (0,4; −0,2; −1,1) i wyrywa to po skosie nad lewy bark (−1,6; 1,7; 0) od −0,06 do +0,04. Efekt zbiera do piersi.
**Obraz:** Wojownik wyrywa z ziemi rozżarzony łańcuch i zrywa go jednym szarpnięciem.
1. Zapowiedź −0,28…−0,08: z ziemi przy prawej stopie do pięści napina się sznur żaru 2 st., drży; pod nim ziemia czerwienieje jak kowadło (żar `#FF6A24`).
2. Uwolnienie 0: łańcuch pęka na wysokości piersi: błysk 1,5 st.
3. Droga −0,06…+0,06, **kształt główny:** 7 ogniw (`ring` 0,9 st., na przemian obrócone, żar→węgiel) ciągnie się skosem za pięścią, od prawego kolana nad lewy bark.
4. Uderzenie: +0,06 ogniwa rozlatują się łukiem w tył i spadają (0,4 s); podmuch ciepła 3 st. od piersi.
5. Obecność 12 s (aura): cienka, żarowa smuga krąży po lewym przedramieniu co 0,8 s; przy ciosach 3 iskry. Światło 5 st. Wyraźnie mniejsza niż carnage.
6. Dźwięk: naprężone żelazo, trzask ogniwa, krótki śmiech lub warknięcie. Wstrząs 0,25 w 0.
**Koszt:** 5/1/1/3, zapowiedź 1/1/0/1 (ogniwa: 1 emiter „exact” + 3 krążki); tel. 1/1/0/0.

## battleCry
**Popisowa / wzmocnienie** (40 s, 20 s działania, hit 0,30). Dziś: 3 · 3 · 3 · 3 · **2** · 3 · 3 → 2,9.
**Nie pasuje:** szczytem jest **czubek broni** (1,5; 6,3; −0,6), a kręgi idą z głowy. Dwa potrząśnięcia: broń wraca w górę w +0,22 i +0,38, kręgi lecą co 0,13.
**Obraz:** uniesione ostrze bije jak dzwon: nad polem rosną trzy piętra dźwięku.
1. Zapowiedź −0,18…−0,06: pył z 4 st. ściąga się pod stopy, ciało w dół; błysk zjeżdża po broni do chwytu.
2. Uwolnienie 0 na czubku: gwiazda `star` 2,5 st. `#FFC35C`, 0,1 s (jedyna w górze).
3. Droga 0…+0,10: smuga 0,3 st. od stóp po broni w górę.
4. Uderzenie, **kształt główny:** 3 poziome kręgi w powietrzu, ze środkiem w broni: 0 na y +5 (→ 5 st.), +0,22 na y +3 (→ 8 st.), +0,38 na y +1 (→ 11 st.); stożek jak dzwon, `#FF8E3C` ciemniejący do węgla.
5. Ślad 1 s: pył u ziemi rozchodzi się po trzecim kręgu. Obecność 20 s (aura): cienki żarowy brzeg broni i 2 iskry/s; mniejsza niż bloodlust.
6. Dźwięk: krzyk, dwa odzewy oddziału na potrząśnięcia, dzwonna stal. Wstrząs 0,2 / 0,08 / 0,08.
**Koszt:** 4/1/1/3, zapowiedź 1/1; tel. 1/0/0/2.

## lastBastion
**Popisowa / wzmocnienie** (90 s, 6 s, hit 0,18). Dziś: 3 · 2 · 3 · 3 · **2** · 3 · 3 → 2,7. Kula z gwiazdek; brak ciężaru jak na najdłuższe odnowienie klasy.
**Nie pasuje:** ruch buduje dach z ostrza nad czołem ((−1,6; 1,0; −1,5) – prawa dłoń), w +0,24 niewidzialny cios nim wstrząsa, w +0,42 Wojownik odpycha. Efekt świeci raz i gaśnie.
**Obraz:** nad Wojownikiem zatrzaskują się żebra stalowej kopuły; pierwszy cios uderza w nią i nie przechodzi.
1. Zapowiedź −0,10…0 (krótka): 6 iskier zbiega się po ziemi na okrąg 5 st.
2. Uwolnienie 0: ostrze nad czołem świeci na całej długości 0,06 s.
3. Droga 0…+0,16, **kształt główny:** 6 żeber-łuków z okręgu 5 st. do zwornika 6 st. nad ziemią; szer. 0,5 st. `#E0962A`, brzeg `#FFF1BE`; zatrzaskują się po dwa.
4. Uderzenie +0,24: z przodu, na wysokości 4 st., krąg stojący 1→4 st. i kopuła jaśnieje raz; +0,42 odepchnięcie: pył rusza po ziemi od 5 do 8 st.
5. Obecność 6 s: aura `guard`: żebra na 15% krycia przez pierwszą 1 s, potem tylko dwie płyty krążące nisko i cienki krąg u stóp. Sojusznicy pod osłoną: jedna płyta za plecami, bez runy.
6. Dźwięk: sześć rygli „klak-klak-klak”, potężny głuchy cios w +0,24, mruknięcie. Wstrząs 0,2 w 0 i 0,35 w +0,24.
**Koszt:** 4/6/1/2, zapowiedź 1/0; tel. 1/3/0/1. Żebra z dala od linii wzroku: między nimi pusto.

## shieldWall
**Popisowa** (60 s, r 15, hit 0,46). Dziś: 3 · 3 · 3 · 3 · 3 · 3 · 3 → 3,0. Poprawna; za mała (4 płytki 5 st.) i nie pokazuje 15 st.
**Nie pasuje:** tarcza wchodzi rantem w ziemię w 0 na (−0,8; −1,7; −1,1), w +0,20 coś w nią wali, w +0,31 wraca; efekt tego nie wie.
**Obraz:** za wbitą tarczą wyrasta z ziemi wał pięciu tarcz wyższych od człowieka.
1. Zapowiedź −0,17…−0,06: tarcza nad głową; od niej w dół spada zasłona pyłu, ziemia przed nim pęka cienką linią 6 st.
2. Uwolnienie 0: rant w ziemi: poziomy błysk 3 st.; cisza 0,04 s.
3. Droga 0…+0,16: płyty wychodzą z ziemi od środka na boki, co 0,04 s.
4. Uderzenie, **kształt główny:** 5 pionowych płyt 2,4 × 7 st. na łuku 100°, 4 st. przed Wojownikiem; ciemne złoto, `emission 0.35`, u dołu pył i ziemia, u góry jasny rant 0,2 st.; stoją 0,7 s. Fala `ring` po ziemi do r w 0,35 s (zasięg).
5. Ślad: +0,20 uderzenie: płyty odchylają się 6° i krąg 2 st. na środkowej; +0,31 wracają. Od +0,8 zapadają się w ziemię. Sojusznicy: jedna płytka 2 st. przed nimi, 0,5 s.
6. Dźwięk: wbicie w kamień, pięć ciężkich zatrzaśnięć, łomot w +0,20. Wstrząs 0,45 i 0,2.
**Koszt:** 5/5/1/2, zapowiedź 1/0/0/1, sojusznik 1/1/0/0; tel. 1/3/0/1. Płyty z krótkim stanem pełnym: nie zakrywają telegrafu dłużej niż 0,25 s (potem 60% przezroczystości).

## titansWrath
**Popisowa** (45 s, r 14, 3 fale co 0,45 od 0,30; przełom 4). Dziś: 3 · 3 · 3 · 4 · **1** · 4 · **2** → 2,9. Trzy razy ten sam złoty pierścień ze środka.
**Nie pasuje:** uderzenia są w trzech miejscach: (−4,0; −1,5; −1,8) lewa, (4,7; −1,8; −0,2) prawa, a trzecie po obrocie w powietrzu (−3,7; −1,8; −3,6) lewa z przodu. Trzecie ma zebrać cały pęd, dziś jest równe pierwszemu.
**Obraz:** za plecami Wojownika każdy cios powtarza widmowe ostrze olbrzyma, a trzecie rozcina całe pole.
1. Zapowiedź −0,18…−0,05: przy pierwszym zamachu nad głową ukazuje się zarys ostrza 6 st., 40% krycia. Bez wstążek wokół ciała i bez runy.
2. Uwolnienie 0 / 0,45 / 0,90: tylko brzeg ostrza jaśnieje; przed trzecim 0,08 s wszystko gaśnie, gdy ciało jest w górze (0,78–0,86).
3. Droga, **kształt główny:** widmowe ostrze (rdzeń 0,5 st. + ciało 1,6 st.) spada z góry w miejsce uderzenia: długość 8 / 9 / 14 st.; złoto `#E0962A`, brzeg `#FFF1BE`; życie 0,25 s, trzecie 0,45 s.
4. Uderzenie: ostrze zostawia prostą bruzdę: 1 w lewo, 2 w prawo, 3 na wprost przez całe pole. Pył po obu stronach bruzdy. Krąg zasięgu r na każdej fali, cienki; na trzeciej gruby + 20 kamieni w górę.
5. Ślad 2 s: trzy bruzdy żaru układają się w wachlarz; stygną razem. Przełom z 4 falami: ostatnia jest zawsze największa (czwarta).
6. Dźwięk: trzy uderzenia, każde niższe i dłuższe; przed trzecim wdech i pustka. Wstrząs 0,3 / 0,4 / 0,8 (dziś późniejsze fale mają **połowę** wstrząsu, `VfxController`: tu potrzebny wyjątek), hitstop 0,04 / 0,04 / 0,10.
**Koszt:** fala 1–2: 4/2/1/2; trzecia 8/4/1/3; dwie bruzdy starsze to dopalające się wiązki: szczyt 8/6/1/3; tel. 2/2/0/1.

## advanceOrder
**Popisowa** (60 s, sojusznicy r 30, wrogowie r 10, hit 0,54). Dziś: 3 · 2 · 3 · 3 · **2** · 3 · 3 → 2,7.
**Nie pasuje:** rozkaz daje lewa dłoń: w górze (−1,2; 2,8; −0,2) do −0,10, spada w 0, druga komenda w +0,30. Broń jest wbita po prawej (2,9; −2,0; 0) w 0. Efekt strumieni się z broni „wymierzonej”, a w +0,30 milczy. Pierścień do 15 st. przy zasięgu 30 kłamie.
**Obraz:** na opuszczoną dłoń rusza linia frontu: szereg włóczni ze światła wychodzi zza pleców i idzie na wroga.
1. Zapowiedź −0,34…−0,08: nad uniesioną dłonią wisi jedna spokojna złota gwiazda 1 st.; za plecami, 3 st. z tyłu, 7 pionowych smug 4 st. staje w szereg (30% krycia).
2. Uwolnienie 0: gwiazda gaśnie, broń wbita: pył 2 st. z prawej, szereg jaśnieje.
3. Droga 0…+0,35, **kształt główny:** szereg 14 st. szeroki, 7 włóczni 5 st. pochylonych 35° do przodu, idzie z −3 do +10 st. przed Wojownikiem (zasięg ciosu), za nim wał pyłu.
4. Uderzenie: w +0,30 druga komenda: włócznie robią ostatni skok 2 st. i rozpadają się w iskry. Zdarzenie obrażeń zostaje w 0: tam krąg `ring` do 10 st.
5. Ślad: fala po ziemi do 30 st. w 0,5 s, cienka i ledwo widoczna; sojusznicy dostają u stóp krótki złoty grot w przód, 0,8 s. Na końcu 8 drobin opada.
6. Dźwięk: „Naprzód!”, wbicie ostrza, tupot szeregu, w +0,30 drugi, krótszy rozkaz. Wstrząs 0,3 i 0,15.
**Koszt:** 5/7/1/2, zapowiedź 1/7 (te same wiązki idą dalej), sojusznik 1/0/0/1; tel. 1/3/0/1.

## Wydana furia (`sgwFuryDraw`, dodatek do rend, carnage, execute)
Dziś 5 emiterów i pierścień w tym samym momencie co cios: przykrywa go i razem z rend / execute zbliża koszt do budżetu. Projekt: n ziaren żaru (1–10, po jednym na ładunek, 0,35 st.) w 0,12 s z barków
na ostrze (carnage: do lewej pięści), bez pierścienia, dymu i światła. Gracz widzi, ile furii wydał. Jeśli zdarzenie przychodzi razem z trafieniem, ziarna biegną po ostrzu już po nim, do +0,12. Koszt 1/0/0/0.

---

## Tabela: umiejętność → kształt główny
| Umiejętność | Kształt główny | Oś / miejsce | Barwa |
|---|---|---|---|
| mightyStrike | cienki sierp ukośny, w dół w lewo | przed ciałem | stal |
| brutalStrike | płaski wachlarz stopionych iskier | od celu w prawo | żar |
| cleave | poziomy sierp odchodzący do kraju stożka | poziomo, w przód | stal |
| shieldSweep | skośna kurtyna ziemi | rampa prawa–lewa | ziemia + złoto |
| bladeWhirl | obręcz-kometa jednego ostrza | poziomo wokół | stal |
| charge | zbiegający się korytarz 4 smug | wzdłuż drogi | stal |
| taunt | szprychy z krawędzi do środka | po ziemi, do środka | pył + bursztyn |
| duel | wielki krąg areny z jedną kreską | na ziemi, r 12 | żar |
| rend | pionowe rozdarcie z dwoma brzegami | na wrogu | żar |
| sunder | jedna wyrwana blacha | lot w prawo | stal |
| shieldBash | trzy stojące kręgi gongu | prostopadle do ciosu | złoto |
| vindicate | prosta lanca na wylot | poziomo w przód | jasne złoto |
| crushingBlow | poziome wieko spadające z góry | nad wrogiem | ciemne złoto |
| execute | nieruchoma pionowa gilotyna | pionowo w osi ciosu | węgiel + żar |
| warStomp | gwiazda szczelin od odcisku buta | na ziemi | żar |
| earthquake | dwa kręgi podnoszących się płyt | z ziemi, r 12 | skała |
| intercept | łuk skoku zamknięty dachem | między dwiema postaciami | złoto |
| warBanner | wielkie płótno ze światła | nad drzewcem | kolor klasy |
| carnage | komin żaru | pionowo z ziemi | żar + dym |
| bloodlust | zerwany łańcuch ogniw | skos: kolano–bark | żar |
| battleCry | trzy piętra poziomych kręgów (dzwon) | w powietrzu | bursztyn |
| lastBastion | żebra kopuły | nad Wojownikiem | złoto |
| shieldWall | wał pięciu płyt | łuk z przodu | ciemne złoto |
| titansWrath | widmowe ostrze olbrzyma i trzy bruzdy | z góry, L / P / przód | złoto |
| advanceOrder | maszerujący szereg włóczni | poziomy front | złoto |

**Do pilnowania:** rend i execute (oba pionowe): rend jest krótki, otwiera się w środku i leci w górę, execute to jedna prosta kreska 7 st. z góry. duel i taunt (oba na ziemi): krąg pusty kontra szprychy bez obwodu.
warStomp i earthquake: światło w ziemi kontra bryły nad ziemią. shieldBash i battleCry: kręgi stojące kontra leżące. Trzy pierścienie zasięgu (shieldWall, warBanner, advanceOrder) są pomocnicze: ≤ 0,3 st., gasną do 0,5 s.
Słupa światła z nieba nie ma już żadna umiejętność Wojownika.

## Kolejność prac
0. **Szybkie, bez projektu (dane i jedno słowo):** `slash` czterech umiejętności; `"rightHand"` → `"l"` w duel; crushingBlow: zapowiedź na `"l"`, bez `trail`; usunąć gwiazdki shieldBash; `fadeIn 0.02` krążków trafienia.
1. **Pomocnicy:** `strikePath`; bruzda (prosta szczelina żaru w ziemi: execute, titansWrath, duel); pionowa płyta ze światła (shieldWall, intercept, lastBastion u sojusznika).
2. **Co kilka sekund od 1. poziomu:** mightyStrike, brutalStrike, cleave, shieldSweep, bladeWhirl.
3. **Najsłabsze:** bloodlust, vindicate, duel, carnage.
4. **Rotacja 10–18 s:** rend, crushingBlow, execute, sunder, charge, shieldBash.
5. **Popisowe:** titansWrath, lastBastion, advanceOrder, shieldWall.
6. **Reszta:** earthquake, warStomp, taunt, battleCry, warBanner (z wymianą koła Neon), intercept.

**Sprawdzić w kodzie przy wdrożeniu:** czy klient dostaje liczbę bloków (vindicate) i HP celu / dobicie (execute), bez nich działa wariant prosty; wyjątek wstrząsu ostatniej fali (titansWrath);
`SgVfxWarrior` i `tests/SkillLooks` po zmianie nazw i kosztów. Koszty są szacunkiem, `SkillJuice` ma osobny budżet.

**Do krytyka, w Studio:** tło jasne i ciemne, kamera gry 30–40 st., 15 i 60 klatek, telefon; każda umiejętność 5 razy pod rząd; Wojownik z tarczą i bez, miecz, topór i młot dwuręczny.
