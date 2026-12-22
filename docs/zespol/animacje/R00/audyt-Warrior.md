# Audyt ruchów R00: Wojownik (krytyk + reżyser ruchu, 2026-12-22)

Średnia klasy: **2,86** na 5 (25 aktywnych umiejętności). „Zostaje”: **0**. Najlepsze: shieldBash (3,8), warStomp i titansWrath (3,5).
Źródła: klatki R00 oraz pomiar tych samych ruchów `dump.luau` + kinematyka `kin.py` (60 kl./s, bez renderu).
Kąty = wzniesienie ostrza (0° poziomo, 90° niebo). Pozycje w studach, układ `kin.py` (x prawo, y góra, przód = −z).

## 0. Wady wspólne (naprawić wszędzie, inaczej nic nie przejdzie progu)
1. **Broń nie celuje w cel.** W chwili zdarzenia ostrze stoi 65–89° w górę w: mightyStrike, brutalStrike, cleave, rend, bladeWhirl, vindicate, duel, advanceOrder.
2. **Broń „uniesiona” leży w tył.** Ręka 165–178° bez zgięcia nadgarstka daje ostrze za plecami (battleCry, carnage, vindicate, warBanner). Ostrze ku niebu: bark ~150°, łokieć 0°, nadgarstek −60°.
3. **Oburęczne nie są oburęczne.** Lewa dłoń w chwili trafienia jest 1,1–2,3 studa od prawej; trzeba `TWO = True` w `kin.py` (0,38 studa).
4. **Stopy pod ziemią i ślizg.** `crouch`/`braced` spuszcza ciało bardziej, niż zginają się nogi: kostki na y −2,4…−2,6 zamiast −1,95. `lunge` cofa tylną stopę o 1,4 studa, a przednia prawie nie wykracza. Używać `rAnk`/`lAnk`.
5. **Ciągle ta sama poza końcowa** (`SLAMMED`, `GUARD`): przez nią umiejętności zlewają się po trafieniu.

Uwaga do podglądu: umiejętności ścieżek są filmowane bez tarczy, a wspólne tylko z mieczem dwuręcznym. charge, taunt i battleCry sprawdzić też jako `#sword1h`; lastBastion i advanceOrder mogą być rzucane z tarczą i bez.

## 1. Oceny

| id | nazwa | poziom | pula | czyt. | char. | wyk. | funk. | średnia | najgorsza wada |
|---|---|---|---|---|---|---|---|---|---|
| mightyStrike | Potężne Uderzenie | 1 | tarcza | 2 | 2 | 3 | 3 | **2,5** | 0,30 s: ostrze celuje w niebo (80°), dopiero w 0,37 s jest poziomo; tylna stopa jedzie 1,4 studa po siatce |
| brutalStrike | Brutalny Cios | 1 | oburęczna | 2 | 3 | 2 | 3 | **2,5** | 0,30 s: ostrze 70° w górę obok głowy, a lewa dłoń 1,4 studa od rękojeści; w 0,20 s miecz zwisa przed goleniami |
| cleave | Rozpłatanie | 3 | oburęczna | 2 | 1 | 2 | 3 | **2,0** | 0,27 s: „płaskie” cięcie niesie miecz pionowo jak świecę (84°), dłonie 2,1 studa od siebie; w 0,15–0,22 s ostrze idzie przez głowę |
| shieldSweep | Zamach Tarczą | 3 | tarcza | 3 | 3 | 3 | 4 | **3,3** | 0,23–0,37 s: miecz (53–75° w górę) przelatuje przed twarzą i kradnie uwagę tarczy, która ma być bohaterem |
| charge | Szarża | 4 | wspólna | 3 | 3 | 2 | 3 | **2,8** | 0,13–0,37 s: miecz macha na wszystkie strony (75° w górę, potem −37° w dół), a uderzenie barkiem w 0,30 s nie ma mocnej pozy |
| shieldBash | Uderzenie Tarczą | 6 | tarcza | 4 | 4 | 3 | 4 | **3,8** | 0,22 s: dłoń z tarczą kończy na y 0,3 (brzuch celu, nie głowa), a tylna stopa ślizga się o 1,4 studa |
| sunder | Rozbicie | 6 | oburęczna | 3 | 3 | 3 | 4 | **3,3** | 0,33 s: cios idzie w ziemię (dłonie na y −1,0), nie w pancerz celu; druga dłoń 1,1 studa od rękojeści |
| bloodlust | Krwawy Szał | 10 | oburęczna | 3 | 3 | 1 | 3 | **2,5** | 0,35–0,75 s: miecz leży za karkiem i przenika przez głowę przez cały czas trzymanej pozy |
| intercept | Przechwycenie | 10 | tarcza | 3 | 3 | 3 | 4 | **3,3** | 0,30–0,70 s: zamrożona ogólna garda, miecz sterczy ukośnie przed twarzą; lądowanie nie ma ciężaru |
| taunt | Prowokacja | 12 | wspólna | 4 | 3 | 2 | 4 | **3,3** | 0,28–0,45 s: przy biciu się w pierś ostrze przechodzi przez głowę (w 0,57 s leży w poprzek karku) |
| rend | Rozdarcie | 15 | oburęczna | 3 | 3 | 2 | 4 | **3,0** | 0,32 s: ostrze 65° w górę, dłonie 1,1 studa od siebie, drugie cięcie w 0,46–0,60 s jest pionowym mieczem jedną ręką |
| crushingBlow | Miażdżący Cios | 15 | tarcza | 3 | 3 | 2 | 3 | **2,8** | 0,40 s: cios w jeden cel bije w ziemię (dłoń na y −1,4) tą samą pozą co Trzęsienie Ziemi; stopy 0,5 studa pod podłożem |
| bladeWhirl | Wir Ostrzy | 26 | oburęczna | 2 | 2 | 2 | 3 | **2,3** | 0,17–0,60 s: ostrze stoi 70° w górę jak antena, pierścienia stali nie ma; lewa dłoń nie trzyma broni |
| earthquake | Trzęsienie Ziemi | 26 | tarcza | 3 | 3 | 2 | 4 | **3,0** | 0,47 s: tuż przed lądowaniem miecz jeszcze w górze, w 0,48 s sztywny przysiad z obiema rękami w dół i stopami 0,55 studa pod ziemią |
| lastBastion | Ostatni Bastion | 26 | ścieżka Strażnik | 2 | 2 | 3 | 3 | **2,5** | 0,17–0,73 s: miecz trzymany pionowo przed twarzą w lekkim przysiadzie, czyta się jak zwykła garda, nie jak bastion |
| carnage | Rzeź | 26 | ścieżka Berserker | 3 | 2 | 3 | 3 | **2,8** | 0,40–0,70 s: miecz zwisa za plecami (−35°, w tył), postać wygląda, jakby się poddawała |
| duel | Pojedynek | 26 | ścieżka Czempion | 2 | 2 | 3 | 1 | **2,0** | 0,22–0,50 s: ostrze ma wskazać przeciwnika, a stoi idealnie pionowo (89°) |
| battleCry | Okrzyk Bojowy | 30 | wspólna | 3 | 2 | 3 | 3 | **2,8** | 0,30–0,70 s: broń „ku niebu” leży w tył za głową (−19°, 180°), z kamery gracza widać kij wystający z ucha |
| warBanner | Sztandar Wojenny | 33 | tarcza | 3 | 3 | 3 | 3 | **3,0** | 0,40 s: wbija pustą pięść, miecz sterczy 54° w górę; w 0,10–0,30 s ostrze leży poziomo za głową |
| warStomp | Tupnięcie | 33 | oburęczna | 4 | 3 | 3 | 4 | **3,5** | 0,30 s: obie stopy lądują razem w przysiadzie (0,5 studa pod ziemią), nie widać, która tupnęła |
| vindicate | Wyrok | 40 | tarcza | 2 | 3 | 3 | 3 | **2,8** | 0,20 s: miecz „ku niebu” wskazuje w tył (−21°), a w 0,30 s stoi 77° w górę; prawie ta sama poza co Potężne Uderzenie |
| execute | Egzekucja | 40 | oburęczna | 3 | 3 | 3 | 4 | **3,3** | 0,40 s: dłonie na y −1,1, ostrze 20° w górę, cios mija korpus celu; w 0,27 s miecz wisi za plecami aż do pięt |
| advanceOrder | Rozkaz Natarcia | 52 | ścieżka Strażnik | 3 | 3 | 3 | 2 | **2,8** | 0,53–0,77 s: „naprzód!” wskazuje niebo (74°), a opisanego uderzenia w ziemię nie ma wcale |
| shieldWall | Mur Tarcz | 60 | tarcza | 2 | 3 | 3 | 3 | **2,8** | 0,47 s: tarcza ląduje z lewego boku (x −1,6, z −0,2), nie przed postacią, i przykrywa ją sylwetka; pozę dominuje miecz |
| titansWrath | Gniew Tytana | 60 | oburęczna | 4 | 3 | 3 | 4 | **3,5** | 0,30 / 0,75 / 1,20 s: trzy identyczne lądowania różnią się tylko obrotem; stopy 0,55 studa pod ziemią, trzeci cios nie jest finałem |

(Średnie zaokrąglone do 0,1. Mocowanie broni jest wspólną przyczyną większości ocen 2.)
## 2. Podobne sylwetki
- **Skok i cios w ziemię w głębokim przysiadzie:** earthquake = crushingBlow = titansWrath (te same ręce 18–26°, ten sam przysiad). Najgorsza grupa; dwie pierwsze są w jednej puli.
- **Wypad prawą nogą z mieczem pionowo przed sobą:** mightyStrike = vindicate = advanceOrder; blisko rend.
- **Odchylenie w tył z rękami w górze:** battleCry = carnage ≈ bloodlust ≈ taunt.
- **Garda z mieczem ukosem przed twarzą:** lastBastion = końcówki intercept, duel, shieldBash; blisko shieldWall.
- **Oburącz zza głowy w ziemię, głęboki wypad:** sunder = execute.
- **Miecz pionowo niesiony w bok:** cleave ≈ bladeWhirl ≈ druga połowa rend.

## 3. Kolejność pracy
Żadna nie dostaje „zostaje” (próg 4,3).
1. **Fala 1, start gry (poz. 1–6):** mightyStrike (wersje R01 już są, §6), brutalStrike, cleave, charge, shieldSweep, sunder.
2. **Fala 2, najsłabsze:** duel, bladeWhirl, bloodlust, lastBastion.
3. **Fala 3, często używane:** crushingBlow razem z earthquake (rozdzielić), rend, taunt, intercept, battleCry.
4. **Fala 4, wysokie poziomy:** vindicate, execute, carnage, advanceOrder, shieldWall, warBanner.
5. **Fala 5, korekty (pomysł zostaje, poprawić wykonanie):** shieldBash, warStomp, titansWrath.

## 4. Rejestr sylwetek zdarzenia (jedna poza = jedna umiejętność)
Wersja a z mini-briefu zajmuje pozę z tej tabeli. Wersja b nie może wejść w pozę innej umiejętności tej samej puli.

| id | poza w klatce zdarzenia (wersja a) |
|---|---|
| mightyStrike | ukos z prawej góry, ostrze poziomo w cel, prawa noga z przodu, tarcza za biodrem |
| shieldSweep | tarcza daleko w lewo-przód, miecz schowany nisko za prawym biodrem |
| charge | ciało prawie poziomo, lewy bark w celu, broń wleczona za sobą |
| shieldBash | prosta lewa ręka z tarczą na wysokości twarzy celu, lewa noga z przodu |
| intercept | w powietrzu, tarcza nad głową z przodu, kolana pod brodą |
| taunt | szeroki krzyż ramion, broń w bok, pierś do przodu |
| battleCry | pion: broń prosto w niebo, lewa pięść przy biodrze, stopy szeroko |
| crushingBlow | na stojąco, cios głowicą rękojeści w dół w pierś celu, łokieć wysoko |
| earthquake | lądowanie na prawym kolanie, broń w ziemi z prawej, tarcza odrzucona w bok i w górę |
| warBanner | wyprostowany, obie dłonie jedna nad drugą na pionowym drzewcu przed sobą |
| vindicate | wysokie pchnięcie nad krawędzią tarczy, ostrze na linii oczu |
| shieldWall | tarcza wbita przed sobą, obie dłonie na krawędzi, ciało schowane za nią |
| duel | wyprostowany bokiem, prosta ręka i ostrze w cel, lewa dłoń za plecami |
| lastBastion | broń wbita sztychem w ziemię, obie dłonie na głowicy, nogi szeroko |
| advanceOrder | lewa ręka wskazuje cel, broń uderza w ziemię z prawej |
| carnage | niski drapieżnik, ręce rozrzucone w dół i w tył jak skrzydła, głowa w przód |
| bloodlust | sumo, broń poziomo w poprzek przed piersią w obu pięściach, łokcie w bok |
| brutalStrike | ukos z LEWEJ góry w dół w prawo, lewa noga z przodu, oburącz |
| cleave | płasko od lewej do prawej, bardzo szeroko, ostrze na wysokości pasa |
| sunder | ręce wysoko, ostrze ostro w dół na bark celu jak kilof |
| rend | wydarcie z dołu w górę, ciało prostuje się z przysiadu |
| bladeWhirl | miotacz młota: ręce proste przed sobą, ostrze promieniście, ciało odchylone |
| warStomp | prawa stopa tupie daleko z przodu, broń poziomo na karku |
| execute | na lewym kolanie, ręce proste, ostrze poziomo na wysokości szyi celu |
| titansWrath | szeroki rozkrok po skoku, broń w ziemi; 3 ciosy: prawy, lewy, środek |

## 5. Mini-briefy
Wszędzie: zdarzenia bez zmian, długość najwyżej obecna + 0,15 s, kostka stojącej stopy na y −1,95, cel stoi ok. 3–5 studów z przodu, środek jego piersi ok. y +0,5. Współrzędne to cele dla `kin.py`; większość poz a (dłoń z bronią) sprawdzona solverem co do zasięgu (błąd do ~0,25 studa zależnie od talii i tułowia), pozy b i ręka z tarczą są orientacyjne.

### Fala 1
**brutalStrike** (trafienie 0,30)
- a: „kowal”. Broń na lewym barku, talia skręcona w lewo, ciężar na prawej nodze; krok lewą i ukos w dół w prawo. Ostrze dojeżdża za prawe kolano i twardo staje.
- b: „pałkarz”. Broń za prawym barkiem, biodra ruszają pierwsze, poziome uderzenie całym ciałem i owinięcie broni na lewy bark.
- Zdarzenie a: dłonie (0,5, 0,4, −1,5), ostrze −10°, obrót −10°; lewa stopa z −1,2. Zdarzenie b: dłonie (0,3, 0,6, −1,4), ostrze 0°, prawa pięta oderwana.
- Pułapki: broń nie może wisieć przed goleniami w zamachu; tor nad głową, nie przez nią; b nie szersze niż cleave.

**cleave** (0,27)
- a: „kosiarz”. Rozkrok, dłonie przy lewym biodrze, ostrze w tył-lewo; płaski łuk 200° na wysokości pasa, ciężar przechodzi z lewej nogi na prawą.
- b: „podcięcie”. Głęboki przysiad z odchyleniem w tył, ostrze zatacza łuk na wysokości goleni i kończy uniesione po prawej.
- Zdarzenie a: dłonie (0,0, 0,2, −1,4), ostrze 0° ±5°, obrót 0°, stopy 2 study od siebie. Zdarzenie b: dłonie y −0,5, ostrze −15°.
- Pułapki: ostrze poziomo przez CAŁY łuk 0,20–0,36 s, nie tylko w kluczu; lewa dłoń na rękojeści; zamach nie przez głowę.

**charge** (0,15; kontakt ok. 0,30)
- a: „taran”. Dwa długie kroki, tułów pochylony 40°, broń wleczona nisko za sobą; w 0,30 s lewy bark (albo tarcza) wbija się w cel, a w 0,38 s ciało odbija się i staje na szerokich nogach.
- b: „kopia”. Broń pod pachą sztychem w cel przez cały bieg, w 0,30 s pchnięcie z bioder. Wariant `thrust` dla włóczni jest tu naturalny.
- Zdarzenie: w 0,15 s pełny wykrok w locie, prawa noga z przodu. Kontakt a: lewy bark z −1,2, prawa dłoń (1,3, −0,3, 0,9), ostrze w dół i w tył.
- Pułapki: broń stabilna w biegu, żadnych machnięć między krokami; sprawdzić z tarczą i bez.

**shieldSweep** (0,24)
- a: „drzwi”. Tarcza zawinięta za prawy bok, potem płaski zamach grzbietem ręki w lewo; kończy za lewym barkiem, postać otwarta.
- b: „zagarnięcie”. Krawędź tarczy od prawego kolana ukosem w górę w lewo, ciało prostuje się i podnosi wrogów.
- Zdarzenie a: lewa dłoń (−0,7, 1,0, −1,5), łokieć prawie prosty, lewa stopa z −1,0. Zdarzenie b: lewa dłoń y 1,4.
- Pułapki: miecz cały czas nisko za prawym biodrem, ostrze w dół; zakaz przelotu przed twarzą.

**sunder** (0,32)
- a: „kilof”. Broń pionowo nad głową, ciało na palcach; uderzenie z góry w bark celu i w 0,38 s szarpnięcie do biodra, jakby zrywał płytę zbroi.
- b: „przebicie”. Broń cofnięta do prawego biodra, długie pchnięcie oburącz z lewej nogi i obrót nadgarstków w 0,38 s. Też wariant dla włóczni.
- Zdarzenie a: dłonie (0,1, 1,0, −1,4), ostrze −35°, prawa noga z przodu. Zdarzenie b: dłonie (0,1, 0,3, −1,5), ostrze 0°.
- Pułapki: trafić w cel, nie w ziemię; szarpnięcie ma być widoczne z tyłu. Przy b łuk efektu `slash` nie pasuje: zgłosić do działu efektów.

### Fala 2
**duel** (0,22)
- a: „salut”. W 0,10 s ostrze pionowo przed twarzą, potem prosta ręka i sztych w cel; postać wysoka, bokiem, lewa dłoń za plecami. Trzyma do 0,50 s.
- b: „ty!”. Broń oparta płazem na prawym barku, lewa ręka wskazuje cel, broda w górę; potem dłoń zwija się w pięść.
- Zdarzenie a: prawa dłoń (0,7, 0,5, −1,5), ostrze 0° (bark ~60°, nadgarstek −60°), prawa stopa pół kroku z przodu. Zdarzenie b: lewa dłoń (−0,6, 1,3, −1,5).
- Pułapki: żadnego wypadu, to wyzwanie, a nie cios; koniec bez ogólnej gardy.

**bladeWhirl** (0,18, fale co 0,2)
- a: „miotacz młota”. Obie dłonie proste przed sobą, ostrze promieniście na zewnątrz, ciało lekko odchylone (do 5°, dalej dłonie nie sięgają) jako przeciwwaga; stopy przebierają małymi krokami.
- b: „spirala”. Trzy obroty na trzech wysokościach: barki, pas, kolana. Ostatni w przysiadzie z twardym stopem.
- Zdarzenie: dłonie (0,1, 0,5, −1,2) w układzie ciała, ostrze 0°, ciało przodem do celu (obrót 0° zamiast obecnych 90°) w 0,18 / 0,38 / 0,58 s.
- Pułapki: przeliczyć obrót dla wszystkich wariantów (4 fale, chodzenie, `slash2h`); ostrze poziomo ±10°; brak przenikania nóg przy obrocie.

**bloodlust** (0,40)
- a: „zacisk”. Broń poziomo w poprzek, obie pięści; do 0,34 s ściąga ją do brzucha w skuleniu, potem eksplozja w pozę sumo z wypchniętymi łokciami i drżeniem.
- b: „bębny”. Broń nisko z prawej, lewa pięść dwa razy wali w pierś (0,15 i 0,28 s), potem głowa w tył i pięść ściska powietrze.
- Zdarzenie a: dłonie (±0,5, 0,9, −1,1), ostrze w lewo 0°, biodra nisko, stopy 2,2 studa od siebie. Zdarzenie b: lewa pięść (−0,9, 1,5, −0,8), ostrze w dół.
- Pułapki: broń nigdy za karkiem; druga dłoń może trzymać klingę tylko płazem, bez skaleczeń.

**lastBastion** (0,18)
- a: „kotwica”. Broń podniesiona i wbita sztychem w ziemię przed sobą, obie dłonie na głowicy, broda nad dłońmi; tak trwa, kopuła rośnie z miejsca wbicia.
- b: „skała”. Opad na lewe kolano bokiem, lewe przedramię (lub tarcza) nad głową, broń płazem na barku.
- Zdarzenie a: dłonie (0, −0,3, −0,9), ostrze −80°, stopy 2,2 studa od siebie. Pion daje suma pochyleń: talia −20°, tułów −10°, nadgarstek −60°.
- Pułapki: tylko 0,18 s, więc mały zamach i szybki opad; działa z tarczą i bez; nie mylić z shieldWall (tam tarcza w ziemi).

### Fala 3
**crushingBlow** (0,40)
- a: „głowica”. Bez skoku: tarcza zbija gardę celu w dół, prawa ręka wysoko i cios głowicą rękojeści w dół w mostek; ostrze zostaje z tyłu nad barkiem.
- b: „młot z góry”. Jeden ciężki krok i pionowe uderzenie bronią na hełm, w 0,47 s dobicie całym ciężarem.
- Zdarzenie a: prawa dłoń (0,3, 0,9, −1,4), ostrze w górę i w tył ~110°, prawa noga z przodu, tarcza przy lewym udzie. Zdarzenie b: dłoń (0,2, 0,8, −1,8), ostrze −15°.
- Pułapki: zero przysiadu do ziemi, to cios w jeden cel; b nie może przypominać mightyStrike, więc tor czysto pionowy. Smugę (`trail`) sprawdzić przy a.

**earthquake** (trafienie i lądowanie 0,48)
- a: „meteor”. Skok, w locie broń wysoko i tarcza jako przeciwwaga; lądowanie na prawym kolanie, broń wbita obok, tarcza odrzucona w lewo i w górę.
- b: „dwie góry”. Lądowanie w szerokim rozkroku, równocześnie pięść z bronią i dolna krawędź tarczy biją w ziemię po obu stronach.
- Zdarzenie a: prawa dłoń (0,9, −1,2, −0,7), ostrze −25°, lewa stopa z −0,9, lewa dłoń (−1,9, 1,6, 0). Zdarzenie b: dłonie (±1,2, −1,1, −0,6).
- Pułapki: lądowanie i uderzenie w tej samej klatce; w R00 w 0,47 s miecz jest jeszcze w górze; stopy nie pod ziemią.

**rend** (0,32)
- a: „wydarcie”. Broń nisko przy prawej kostce, przysiad; ostrze idzie z dołu w górę przez cel w lewo, a w 0,46 s wraca ukosem w dół. Ciało pracuje jak sprężyna.
- b: „krzyż”. Dwa szybkie ukosy: prawa góra–lewy dół, potem lewa góra–prawy dół, z przeskokiem nóg.
- Zdarzenie a: dłonie (0,2, 0,3, −1,5), ostrze +15°, ciało w połowie wyprostu, prawa noga z przodu. Zdarzenie b: ostrze −10°, obrót +15°.
- Pułapki: oba cięcia oburącz; b za podobne do brutalStrike, jeśli drugi ukos nie jest równie mocny. Efekt `slash` idzie dziś z góry: przy a odwrócić.

**taunt** (0,20)
- a: „no chodź!”. Szeroki krzyż ramion z bronią w bok, potem dwa uderzenia lewą pięścią w pierś i skinienie.
- b: „bicie w tarczę”. Płaz broni wali w tarczę 3 razy (0,20 / 0,33 / 0,46 s), kolana uginają się w rytm; oburęczna wali końcem rękojeści w ziemię.
- Zdarzenie a: dłonie (±1,9, 1,2, −0,3), ostrze poziomo w przód-bok, pierś w przód. Zdarzenie b: dłonie razem (−0,2, 0,7, −1,2).
- Pułapki: prawa ręka NIE bije w pierś, bo wtedy ostrze przechodzi przez głowę; w a zostaje w boku.

**intercept** (0,15, w locie)
- a: „żywa tarcza”. Tygrysi skok, tarcza nad głową z przodu; lądowanie na lewym kolanie z tarczą wysoko, jakby osłaniał kogoś pod nią.
- b: „wślizg”. Niski ślizg na prawym udzie, tarcza nad sobą, broń w podporze.
- Zdarzenie a: lewa dłoń (−0,7, 2,2, −1,3), uniesienie ~1, kolana przy brzuchu, miecz w tył. Zdarzenie b: tarcza y 1,6, biodra −1,2.
- Pułapki: czytelne już w 4 klatkach; po lądowaniu osiadanie i oddech zamiast 0,4 s zamrożonej gardy.

**battleCry** (0,30)
- a: „iglica”. Skulenie i wystrzał w pion: broń prosto w niebo, lewa pięść przy biodrze, głowa w tył; dwa krótkie wstrząsy bronią.
- b: „zew”. Broń w dół z prawej, lewa dłoń przy ustach jak trąba, tułów wychyla się w przód i obiega drużynę wzrokiem.
- Zdarzenie a: prawa dłoń (0,8, 2,4, −0,8), ostrze 85–90°, stopy 1,8 studa od siebie. Zdarzenie b: lewa dłoń (−0,3, 1,9, −0,7).
- Pułapki: ostrze nie w tył (bark ~150°, nadgarstek −60°); odchylenie najwyżej 20°, żeby z tyłu było widać głowę.

### Fala 4
**vindicate** (0,30)
- a: „sztych sędziego”. Broń ku niebu nad tarczą (0,20 s, prosty pion), opada na poziom i pchnięcie nad krawędzią tarczy na linii oczu.
- b: „topór wyroku”. Pionowe cięcie z palców w dół, postać zostaje wyprostowana, tarcza nie drgnie.
- Zdarzenie a: prawa dłoń (0,1, 1,5, −1,4), ostrze −5°, tarcza (−0,5, 0,9, −1,1), lewa noga z przodu. Zdarzenie b: dłoń y 0,6, ostrze −10°.
- Pułapki: wzniesienie w 0,20 s w pionie, nie w tył. Efekt `slash` do zmiany przy a, słup światła pasuje do obu.

**execute** (0,40)
- a: „kat”. Długie, wolne wzniesienie do 0,31 s, potem opad na lewe kolano z prostymi rękami; w 0,47 s ostrze dochodzi do ziemi i chwila ciszy.
- b: „dobicie”. Odwrócony ciężar: obie dłonie na wysokości twarzy, ostrze stromo w dół w leżący cel, nacisk całym ciałem.
- Zdarzenie a: dłonie (0, 0,3, −1,5), ostrze 0…−10°, prawa stopa z −1,0. Zdarzenie b: dłonie (0, 0,9, −1,1), ostrze −50°.
- Pułapki: miecz w zamachu nie przez nogi i podłogę; trafienie na wysokości celu, dopiero potem ziemia; bez gore.

**carnage** (0,40)
- a: „skrzydła”. Zbiera wir: dłonie krążą do brzucha, skulenie; w 0,40 s ręce wystrzeliwują w dół i w tył, głowa w przód, ciało nisko.
- b: „rozerwanie”. Dłonie splecione przed piersią rozrywają łańcuch na boki na wysokości pasa, krok w przód.
- Zdarzenie a: dłonie (±1,6, −0,1, 0,7), ostrze w dół i w tył, tułów −35°, kolana mocno ugięte. Zdarzenie b: dłonie (±1,5, 0,5, −0,6).
- Pułapki: działa z każdą bronią, także z tarczą; nie prostować się i nie podnosić rąk (to battleCry).

**advanceOrder** (0,54)
- a: „za mną!”. W 0,20 s broń w górze, w 0,54 s broń bije w ziemię z prawej, a lewa ręka jednocześnie wskazuje cel; wykrok lewą nogą.
- b: „marsz”. Trzy tupnięcia w rytm (0,18 / 0,36 / 0,54 s), ostatnie najmocniejsze, broń opada z pionu do poziomu w cel.
- Zdarzenie a: lewa dłoń (−0,7, 1,2, −1,6), prawa (1,1, −1,0, −0,5), ostrze −30°. Zdarzenie b: prawa dłoń (0,8, 0,7, −1,3), ostrze 0°.
- Pułapki: musi być uderzenie w ziemię (tak mówi opis); b za blisko duel, więc a jest zalecane.

**shieldWall** (0,46)
- a: „wał”. Tarcza wysoko oburącz, wbicie krawędzią w ziemię PRZED sobą; ciało schowane, prawe kolano na ziemi, bark oparty o tarczę.
- b: „brama”. Zamaszysty łuk tarczą od lewej, wbicie przed sobą i wykrok lewą; broń wychyla się nad krawędzią w stronę wroga.
- Zdarzenie a: lewa dłoń (−0,2, −0,9, −1,3), prawa przy niej na krawędzi, głowa za tarczą. Zdarzenie b: prawa dłoń (0,8, 1,1, −1,1), ostrze 0°.
- Pułapki: tarcza na osi ciała, nie z boku; zmierzyć dół tarczy, żeby stykał się z ziemią; miecz przy a wzdłuż tarczy, nie przez nią.

**warBanner** (0,40)
- a: „chorąży”. Obie dłonie na wyobrażonym drzewcu, wyciąg w górę i wbicie na stojąco, prawa stopa dobija; potem lewa dłoń zostaje na drzewcu, wzrok w górę.
- b: „przysięga”. Wbicie z opadem na kolano, głowa pochylona, w 0,70 s wzrok wstaje do sztandaru.
- Zdarzenie a: prawa dłoń (0,3, −0,1, −1,2), lewa (0,1, 0,8, −1,1), plecy proste. Zdarzenie b: prawa dłoń y −0,6.
- Pułapki: sprawdzić, gdzie w grze staje sztandar i czy miecz znika na czas ruchu; jeśli nie, ostrze musi leżeć wzdłuż drzewca.

### Fala 5 (korekty)
**shieldBash** (0,22)
- a: obecny pomysł, ale prosta z biodra w twarz: lewa dłoń z y 0,3 na 1,2, prawa stopa stoi, lewa robi krok do z −1,2.
- b: „hak pod brodę”. Przysiad, tarcza z dołu w górę, ciało prostuje się.
- Zdarzenie a: lewa dłoń (−0,5, 1,2, −1,6), miecz nisko z tyłu. Zdarzenie b: lewa dłoń (−0,4, 1,7, −1,2), pięty w górze.
- Pułapki: tarcza ma być zwrócona płazem do celu; b nie może wyglądać jak shieldSweep.

**warStomp** (0,30)
- a: „sumo”. Broń poziomo na karku, kolano pod brodę, tupnięcie prawą daleko z przodu; ciężar widać na jednej nodze.
- b: „podwójny grom”. Stopa i koniec rękojeści biją w ziemię razem, tułów skręca się w dół w prawo.
- Zdarzenie a: prawa kostka (0,7, −1,95, −1,0), lewa noga ugięta, dłonie przy barkach. Zdarzenie b: prawa dłoń (1,1, −0,6, −0,8).
- Pułapki: na karku ostrze za głową, nie przez nią (w R00 ok. 0,23–0,25 s ociera o głowę); stopy nie pod ziemią.

**titansWrath** (0,30, fale co 0,45)
- a: „trzy gromy”. Skok 1 z prawego barku, skok 2 z lewego, skok 3 najwyższy, na wprost, z opadem na kolano i dłuższym trzymaniem.
- b: „młyn”. Między lądowaniami broń robi pełne koło obok ciała, bez pauzy; każdy cios bierze pęd z poprzedniego.
- Zdarzenie: dłonie (±0,4, −0,9, −1,1) po stronie ciosu, ostrze −20°, stopy 2,2 studa od siebie; ostatni na osi.
- Pułapki: fale 0,30 / 0,75 / 1,20 (i 1,65 w wariancie 4 fal) bez zmian; broń oburącz, nie przez głowę.

## 6. mightyStrike R01: niezależna ocena v1a i v1b
Rubryka KARTY: 1 czytelność, 2 charakter, 3 wykonanie, 4 budżet, 5 funkcja. Oba: trafienie 0,30 bez zmian, długość 0,94 s (obecnie 0,80, limit 0,95), stopy stoją, brak przenikania głowy i tułowia ostrzem w pomiarze.

| wersja | 1 | 2 | 3 | 4 | 5 | średnia | werdykt |
|---|---|---|---|---|---|---|---|
| v1a ukos znad barku | 4 | 3 | 4 | 5 | 5 | **4,2** | NA STRONĘ (z poprawkami niżej) |
| v1b płaskie cięcie z bioder | 3 | 4 | 4 | 5 | 3 | **3,8** | POPRAWKA |

**v1a.** W 0,30 s ostrze −13° naprawdę celuje w przeciwnika, a wyczekanie nad barkiem czyta się z tyłu. Słabość: krok jest drobny, postać garbi się nad mieczem zamiast wbić się w ziemię. Poprawki:
1. Krok: przednia kostka z −0,8 → −1,3, uniesienie ciała w trafieniu −0,22 → −0,45, tylna stopa zostaje.
2. Wysokość ciosu: dłoń z (0,4, −0,1, −1,6) na (0,3, 0,1, −1,7), ostrze −13° → 0°. Dziś sztych schodzi na ok. y −0,7, czyli uda celu. Talia −14° → −8°, żeby głowa patrzyła w cel, a nie w ziemię.
3. Wyczekanie: zamach dociąga do 0,18 s i od razu rusza. Domknąć go w 0,16 s, przytrzymać do 0,21 s (talia −28° → −32°), dopiero potem cięcie „in”.

**v1b.** Dobry skręt bioder i szeroka baza, ale z boku i z tyłu ostrze jest poziome od 0,05 do 0,50 s, więc w 0,27 i 0,30 s czyta się pchnięcie, nie zamach. Wchodzi też w sylwetkę shieldSweep i cleave. Poprawki:
1. Zamach: w 0,19 s ostrze z 4° / obrót −66° na ok. 40° / −120° (nad prawym barkiem, w tył), żeby łuk miał skąd ruszyć.
2. Trafienie: dłoń z (1,6, 1,0, −1,9) na (1,2, 0,9, −2,0), obrót ostrza z 35° na 15–20°; dziś ręka ucieka w bok, a ostrze mija oś.
3. Wariant oburęczny: dłonie z wysokości bioder (y 0,0–0,3) na pierś (y 0,8), zamach z −59° na −110°. Teraz wygląda jak szturchnięcie.

**Rekomendacja:** wybrać v1a. Pasuje do efektu (`slash` z nachyleniem 55°) i zostawia płaski łuk dla shieldSweep i cleave. v1b wymagałby też spłaszczenia efektu.
