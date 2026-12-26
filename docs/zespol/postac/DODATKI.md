# Garderoba: zwierzaki, wierzchowce, efekty i światła (plan artystyczny v1, 2026-12-22)

Wzorzec: stroje R05 (100/100). Plansze: `/mnt/project-files/zespol/postac/dodatki/` (`v1_zwierzaki.png`,
`v1_wierzchowce.png`, `v1_ikony_efektow.png`). Każdy wykonawca czyta najpierw `GUST.md`, `KARTA.md` i §2 poniżej.
Bez statystyk za nowe rzeczy, bez krwi. Animacje umiejętności to inny wątek.

## 1. Co jest i co słabe

**Zmierzone / obejrzane** (rendery bpy modeli z repo) i **z kodu** (dane, bez oglądania w ruchu):

| Rzecz | Stan | Problem | Skąd wiadomo |
|---|---|---|---|
| Zwierzaki: 13 wpisów, 8 modeli | anatomia poprawna, szkielety i ruch gotowe | **gołe zwierzęta bez podpisu**: tylko Śnieżny Lis (szalik) i Chart (obroża) coś noszą; stroje mają 5+ drobiazgów | render |
| 5 sezonowych | Śnieżny Szczeniak, Lodowy Wilk, Szczenię Wilka, Wilk Zmierzchu = **ten sam beagle co Chart**, Nocna Sowa = zwykła Sowa | model ze skórą zachowuje teksturę, a kolory `look` są pomijane (z `look` działa tylko `glow`), więc to nie jest nawet przebarwienie. To nagrody przepustki, m.in. progu 50 | `PetModels.MODEL`, `CosmeticLook.skinnedPet` |
| Skala | 1,1–1,4 studa przy postaci ok. 5 (ok. 6 z rogami) | z kamery ok. 40 px na 720: znika obok stroju | render |
| Budżet zwierzaka | 14,6–21,8 tys. trójkątów | więcej niż cały strój z ciałem (14,1 tys.); niewidoczne z kamery, kosztuje telefon | GLB |
| Podgląd zwierzaka | garderoba: mały, w pozie spoczynkowej, kamera na postać; `PetWindow`: sam glif | dlatego właściciel „nie widzi towarzyszy” | kod |
| Styl | Duszek ma rumieniec i uśmiech maskotki, Smoczek jest gładko zielony jak plastik, Sowa to jajko z kratką zamiast piór | łamie „poważne fantasy” | render |
| Nazwa „Chart” | model to beagle | nazwa na „Ogar” albo inny pies | render, `pl.luau` |
| Wierzchowce, 26 wyglądów | **druga najlepsza grupa**: siodła, kropierze, chorągwie, hełmy | najsłabsze z obejrzanych 12: Kupiecki juk i Barwy Łąk (różni je prawie tylko derka), Lew Pustyni; u gryfa ucięte motywy na czapraku i granatowe siodło spod spodu; 16 z 26 bez żadnego efektu; rząd 12–18 tys. trójkątów + ciało 13–15 tys. | render 12, reszta ikony i dane |
| Aury, 24 | każda ma inny zestaw warstw | wszystkie to płaskie obrazki cząsteczek: **zero brył, zero rytmu**. Część zasłania strój (Cień, Męstwo, Czempion, Gladiator, Mgła Zmierzchu), część ledwo widać (Korona Areny, Zwycięzca Sezonu, Gwiezdna Noc) | wskaźnik krycia¹ |
| Ślady, 9 | tylko w biegu | „Wilczy Trop” nie ma łap (kurz i kółka), obie Zorze to kilka smużek, Iskrzący prawie niewidoczny (0,6) | dane |
| Efekty broni, 13 | broń świeci i pulsuje, zgodnie z życzeniem | cząsteczek prawie nie ma przy Grocie (0,1) i Lodowym Ostrzu (0,2); przy Świętej Broni kopia Neon prawie zakrywa rzeźbę | dane, ikony |
| Awans, 15 | tylko 5 układów w różnych kolorach, wszystkie z tym samym otwarciem | **ikona obiecuje więcej niż gra**: zorza, pnącza i lodowa korona to w kodzie kółka i słup | `EffectsController.levelUpFx` |
| Światła | jeden gracz może mieć naraz światło aury, broni, stroju i zwierzaka | brak wspólnego limitu, noc robi się plamą | kod |

¹ Suma: żywe cząsteczki × średni rozmiar² × krycie. Czytelnie jest ok. 5–20; Cień 53, Mglisty Ślad 35, Męstwo 32,
Czempion 30, Gladiator 29 / Korona 0,8, Zwycięzca 2,3, Gwiezdna Noc 2,7. To wskazówka do przeglądu, nie wyrok.

**Czego bez Studio nie da się ocenić:** realnej jasności i przezroczystości cząsteczek na tle map C (bloom, mgła),
czy warstwy zasłaniają strój w ruchu, tempa i płynności śladów, pulsu broni w dłoni, PointLight w nocy, płynności na
telefonie, animacji zwierzaków w chodzie, przenikania rzędu z kośćmi wierzchowca w galopie, ostrości tekstur ciał
Tripo (w repo jest tylko 128 px). Dlatego oceny efektów wyżej to hipotezy; przed D3 `operator-studio` robi jeden
zestaw zrzutów: 24 aury + 13 broni + 9 śladów, noc i dzień, kamera 35 studów.

## 2. Wzorzec jakości

**Zwierzak**
- **Podpis**: jedna rzecz czytelna z 35 studów (sylwetka, nie wzór), drugi akcent z bliska. Zwierzę **służy u kogoś**:
  uprząż, juki, latarenka, ochraniacz, dzwonek, pióro. Paleta jak w `KARTA.md`: 3 kolory + metal + 1 ciepły akcent.
- 2–3 rzeczy noszone, 3+ materiały (sierść, skóra, metal/szkło), 4+ drobiazgi (klamra, szew, przetarcie, talizman).
- Sierść/pióra/łuski jako **bryły na sylwetce** (kryza, pędzle, kolce), nie tylko malowane. Wyraz pyska spokojny i
  czujny; bez rumieńców, uśmiechów i wielkich źrenic.
- Wysokość: małe 1,7–2,0 studa, wilk i smok 2,2–2,5; nigdy wyżej niż pas postaci (ok. 2,6), uszy i skrzydła mogą.
- Budżet: **≤ 8000 trójkątów**, 1 mesh, 1 atlas 1024 + normal, ten sam szkielet i te same nazwy kości co dziś, 1 światło tylko
  gdy świecenie jest podpisem.
- Oddanie: GLB, plansza przód/bok/tył + obok stroju R05 + kamera 35 studów + poza siadu z `qa_render.py`, ikona 512 px.

**Efekt (aura, ślad, broń, awans, światło)**
- **Podpis**: jeden kształt, który da się nazwać z sylwetki („świece”, „płatki”, „łapy”). Test: w szarości i bez
  koloru odróżnisz go od reszty.
- Maks. **3 rodziny kształtu**: jeden duży (podpis), jeden drobny (ruch), jeden na ziemi. Najwyżej 1 miękka poświata.
- **Rytm**: coś się dzieje co 2–6 s (błysk, obrót, opadnięcie), nie równy strumień. Strój ma być widać: od kolan do
  czoła nic dużego z przodu postaci.
- Budżet aury: ≤ 40 żywych cząsteczek, ≤ 3 emitery, krycie¹ 5–20. Światła dodane: ≤ 5 brył, ≤ 1500 trójkątów, 1 emiter.
  „5 brył” = 5 unoszących się rzeczy (`pieces`), każda z kilku części; części Neon najwyżej 15 na gracza.
- **Telefon / niska jakość**: `SettingsController` zbija emisję do 1/3, więc podpis z emisją ok. 1/s zacznie migać.
  Podpis ma być bryłą albo mieć zapas; bez cząsteczek nadal wiadomo, co to jest.
- **Światło: najwyżej 2 PointLight na gracza razem ze zwierzakiem**, zasięg ≤ 12, jasność ≤ 2. Kolejność: dodatek
  świetlny, strój, aura, broń, zwierzak; na telefonie 1.
- Kolory nie mogą czytać się jak krew (`tests/cosmeticstyles.spec`); każdy styl inny od reszty rodzaju.
- Oddanie: klatki 0 / 0,5 / 1 / 2 / 4 s, nad strojem jasnym i ciemnym, na tle nocy C i dnia.

## 3. Rundy

Zwierzaki i wierzchowce ocenia teraz właściciel (13 + 26, osobna lista). **Ocena wygrywa z planem**: ≥ 80 = model
zostaje, dostaje tylko skalę i podgląd; 60–79 = strojenie z briefu; < 60 = brief w całości. Runda D1 od tych ocen nie
zależy. Cenę nowej rzeczy pytamy w tle, praca nie czeka.

### D1: największa różnica (6)

**`postac.pet_podglad`** · programista + projektant-ui · `Wardrobe.luau`, `PetWindow.luau`, `Anim/PetRig` (odczyt), `Data/PetRigs`
1. Zakładka „Zwierzaki”: kamera zbliża się na zwierzaka (ok. 60% kadru), postać z tyłu dla skali; wyjście przywraca kadr.
2. Zwierzak żyje przez `PetRig`: mruga, oddycha, po kilku sekundach siada; skrzydlaty macha. Podgląd **nie kręci się sam**.
3. `PetWindow`: ten sam model 3D (popiersie) zamiast glifu; na telefonie i liście ikona PNG.
4. Nowe pole `scale` w `PetRigs`: psowate, sowa i duszek ×1,5, kotek ×1,4, smoczek ×1,75, żaba ×1,2 (plansza, rząd 2).
5. Sprawdź kontakt stóp, krok `quad` (jednostka = długość nogi), odległość od właściciela i zasięg ataku w `PetCombat`
   (liczby balansu bez zmian); test `petrigs.spec`.

**`postac.pet_wilk`** · modelarz-postaci · `tools/pets/spec_wolf.py`, `art/pets/pet_wolf_*.glb`, potem `PetModels.MODEL`
1. Jeden wilk na szkielecie `quad.py`, dwa atlasy i dwa zestawy ozdób: `pet_s1_icewolf` i `pet_s2_duskwolf`.
2. Sylwetka: wysokie barki, gruba kryza bryłowa, niski ogon, wąski pysk zamknięty. Ma wyglądać na wilka, nie psa.
3. Lodowy Wilk: biel #DDE8F2, grzbiet #8FB0D0, granat #1E2A4A; sople w kryzie, naszyjnik z lodowym kłem w srebrze.
4. Wilk Zmierzchu: grafit #4A4458, końcówki #B8B0D8; skórzany naramiennik z półksiężycem ze srebra, nacięte ucho (stare, bez rany).
5. Podpis: kryza + sople / półksiężyc. Świecą tylko oczy i lód (kolor w atlasie, bez PointLight).
6. 2,3 studa, ≤ 8000 trójkątów, siad i truchcik bez przebić.

**`postac.swiatla_system`** · programista (kontrakt z vfx-artysta) · `Data/CosmeticLights.luau` (nowy), `CosmeticLook`, `CosmeticFxController`, `PreviewFx`
1. Nowy `kind = "light"`, zakładka „Światła”, osobny slot `equipped.light`: noszone **razem** z aurą. Technika w §4.
2. Dane: lista brył (model albo prosta część), miejsce, ruch, opcjonalne warstwy z `CosmeticStyles`, jedno światło.
3. Trzy ruchy: `orbit`, `hover` (faluje w miejscu), `swing` (istniejący `ClothController`).
4. Limit 2 świateł na gracza (§2) w jednym miejscu, obejmuje też strój, aurę, broń i zwierzaka.
5. Podgląd rysuje te same bryły; ruch liczony wspólną czystą funkcją w `Logic` + test Lune.
6. Pliki wspólne (Localization, slot w `CosmeticRules`, wiki) wpisuje dyrektor-tech.

**`postac.swiatlo_latarnia` „Latarnia Przewodnika”** · modelarz-blender · `art/zespol/postac/swiatlo_latarnia/`
1. Stara latarnia pielgrzyma unosi się za **lewym** barkiem, trochę nad nim; idzie za graczem z opóźnieniem i kołysze się.
2. Kuta stal #3B3F45, mosiądz #B08A4A, szyby z rysami i jedną pękniętą, kopcenie u góry, urwany łańcuch pod spodem.
3. Podpis: ciepły prostokąt światła #FFB35C w czarnej klatce. W środku płomyk (Neon), PointLight 1,6 / 11.
4. Rytm: co 4–6 s płomień przygasa i wraca, 2–3 iskry w dół.
5. 1,1 studa wysokości, ≤ 1200 trójkątów, atlas 512; nie dotyka hełmu z rogami, naramienników ani peleryn.
6. Inna sylwetka niż latarnia na drzewcu Zakonu Lampy; sprawdź oba naraz.

**`postac.swiatlo_ogniki` „Błędne Ogniki”** · vfx-artysta · wpis w `CosmeticLights`
1. Trzy ogniki krążą na różnych wysokościach (kolano, biodro, bark), promień 1,9–2,4 studa, różne prędkości, jeden pod
   prąd; żadne dwa nie wiszą obok siebie na jednej wysokości (para oczu).
2. Bryła (v5): jedna płonąca kropla z 4 brył Neon: rdzeń 0,25, ciepła nasada, płomień i cienki język. Wszystko jaśniejsze od
   trawy i nocy (ciemny płomień = osobny listek za żarówką). Ciemny brzeg to tylko miękka poświata za płomieniem, nie bryła.
   Bez Glass. Ogon 0,85–0,95 s: miękki `trailSoft` i postrzępiony `trailStreak`, do 2,3 / 2,6 studa, zawsze w osi
   płomienia: płomień leży wzdłuż toru (orbita + bieg gracza), a wstążka gaśnie przy załamaniu od 25 stopni i wzdłuż osi
   kamery (poniżej 20 stopni; płomień wtedy wstaje, żeby nie było go widać jako krążka). W podglądzie ogony to dwa kwadraty `trailStreak` przodem do kamery.
3. Kolor: rdzeń #FFE3A0 najjaśniejszy → nasada #E0CF8C → płomień #B4B878 → język #ACB475; brzeg #465938, nie mięta.
4. Rytm: co 5 s jeden zatrzymuje się, rozbłyska (rdzeń ×1,5, poświata ×1,9, na ok. 0,5 s język ognia) i dogania resztę.
5. Jedno PointLight **w dolnym ogniku** (0,7 / 6,5, ciepłe #FFE3A0), nigdy w środku postaci: stamtąd świeci spod brody i
   przez szpary przy rękach.
6. Mijają twarz: z przodu postaci żaden nie jest wyżej niż mostek.

**`postac.swiatlo_swiece` „Wieniec Świec”** · modelarz-blender · `art/zespol/postac/swiatlo_swiece/`
1. Pięć świec stoi w powietrzu łukiem za plecami, od barku do barku nad głową; różne wysokości (0,45–0,9 studa).
2. Kremowy wosk #E6D8B8 z zaciekami, osmalony knot, u trzech spodki z mosiądzu i pasek modlitewny z papieru.
3. Podpis: łuk pięciu płomieni widoczny z przodu i z tyłu. Płomień = mały stożek Neon #FFC878.
4. Rytm: świece falują jedna po drugiej, co 6 s podmuch kładzie płomienie; kropla wosku znika w locie.
5. 5 × 280 trójkątów, atlas 512, jedno PointLight 1,4 / 10 za głową.
6. Odstęp od aureoli Kapłana Świtu i rogów Żelaznego Lorda: promień łuku 1,9 studa.

### D2: zwierzaki po ocenach (6)

**`postac.pet_szczenie`** · modelarz-postaci · `tools/pets/spec_pup.py`
1. Szczenię wilka z dużymi łapami, krótkim pyskiem i puchem, dwa atlasy: `pet_s1_snowpup`, `pet_s2_wolfpup`.
2. Śnieżny: biel #F2F6FA, niebieski cień; za duży wełniany szalik, dzwonek z mosiądzu.
3. Wilczy: szarość #8A8A9A; za duży pas z klamrą przewieszony przez grzbiet, w nim patyk.
4. Podpis: za duża rzecz po dorosłym na małym ciele. Urok z proporcji, nie z kreskówkowych oczu.
5. Szkielet `quad`, 1,7 studa, ≤ 7000 trójkątów; jedno ucho opada.

**`postac.pet_nocna_sowa`** · modelarz-postaci · `tools/pets/spec_nightowl.py`
1. Własna bryła na szkielecie `pet_owl`: płomykówka, tarcza twarzy w kształcie serca, nie jajko.
2. Granat #4A4A6A, twarz #C8C0E0, na skrzydłach jasne punkty jak gwiazdozbiór (malowane).
3. Lotki jako osobne bryły na krawędzi skrzydła, brew wystaje poza obrys głowy.
4. Podpis: srebrny półksiężyc na piersi i list w tulei przy nodze.
5. Oczy #E8E8FF bez światła; 1,8 studa, ≤ 7000 trójkątów; skrzydła złożone i rozłożone bez dziur.

**`postac.pet_smok` v2** · modelarz-postaci · `tools/pets/spec_dragon.py` (najdroższy zwierzak, 1200)
1. Kanciasta głowa, kryza z kolców, dłuższa szyja, klatka cofnięta: młody drapieżnik, nie zielony piesek.
2. Butelkowa zieleń #2F5A3E, brzuch stare złoto #A8843C, ciemne krawędzie łusek; koniec z jednolitą zielenią.
3. Skórzana uprząż z mosiężnymi sprzączkami, na piersi płytka; na jednym rogu pierścień.
4. Podpis: postrzępione skrzydła z żebrami + żar w gardle (malowany; dymek z nozdrzy co 6 s, 1 emiter).
5. 2,4 studa, ≤ 8000 trójkątów, szkielet bez zmian; błona dwustronna.
6. Kierunek A: jak wyżej. Gdy ocena < 40, B: smok kamienny (gargulec z omszałego łupka, żar w pęknięciach).

**`postac.pet_duszek` v2** · modelarz-postaci · `tools/pets/spec_wisp.py`
1. Duch uwięziony w kryształach: zakapturzona sylwetka bez twarzy, tylko dwa punkty światła. Bez uśmiechu i rumieńca.
2. Ciało #9ED8FF przechodzi w dół w strzępy materiału; w środku pionowy odłamek kryształu jak serce.
3. Kryształy krążą na kościach `Mote`, ale nierówne, ciemne u nasady, w srebrnych oprawkach.
4. Podpis: kaptur + jasne serce. Światło jak dziś, zasięg z 9 na 7.
5. ≤ 6000 trójkątów, 1,7 studa, przezroczystość 0,12 bez warstw jedna na drugiej.

**`postac.pet_rynsztunek`** · modelarz-postaci · `spec_{fox,snowfox,hound}.py`
1. Zwierzaki ocenione 60–79 dostają rynsztunek i lżejszą siatkę; anatomia i malowanie sierści zostają.
2. Lisek: małe juki listonosza z pieczęcią, na szyi zielona chusta z przetarciem.
3. Śnieżny Lis: szalik zostaje, dochodzi futrzana kryza i mosiężna zapinka; wzór szalika spokojniejszy.
4. Chart: skórzany napierśnik tropiciela, zwinięta lina, róg myśliwski; nazwa „Ogar” (pl; en sprawdzić).
5. Kitka i pędzle uszu jako bryły; każdy ≤ 8000 trójkątów, podgląd siadu bez przebić ogona i juków.

**`postac.pet_drobne`** · modelarz-postaci · `spec_{cat,owl,frog}.py`
1. Kotek: kaptur zaklinaczki z dziurami na uszy i dzwoneczek; ogon grubszy, pręgi mniej równe.
2. Sowa: tarcza twarzy i pióra piersi jako zachodzące bryły zamiast kratki; na łapie obrączka, przy pasku zwój.
3. Żaba „Bagienny głaz”: na grzbiecie 3 kanciaste płyty szarego kamienia, mech tylko w szczelinach i na brzegach, z lewej dwa niskie turkusowe grzyby, na prawym barku lilia; złote oczy widać też zza pleców; skóra przygaszona, nie plastikowa. Bez korony i niczego, co ją przypomina (właściciel 2026-12-11: „no crown”).
4. Podpis musi być widać z góry pod 35 stopni, bo tak widzi go gracz.
5. Każde ≤ 7000 trójkątów, szkielety i powieki bez zmian.

### D3: efekty, które dziś obiecują za dużo albo giną (6)

Start po zrzutach ze Studio (§1). Każda rzecz ma własny brief; wszystkie zostają pod tym samym id kosmetyku.

**`postac.awans_uklady`** · vfx-artysta + programista · `EffectsController`, `PreviewFxPlan.burst`, `PreviewFx`, `LevelUpStyle`
1. Pięć nowych układów, każdy z własnym otwarciem (nie wspólny błysk + gwiazdy + kółko), 1,8–2,4 s, limity `Vfx/Library`.
2. `aurora` (Awans Zorzy, v1 po Play 2026-12-24): 3 zasłony wstają od kolan nad głowę wokół postaci, z przodu do pasa; światło nie sięga ziemi. `growth` (Krąg Zbieracza): pędy wyrastają spiralą, liście opadają.
3. `icecrown` (Mroźny krąg, Awans Szronu): 7 brył lodu wybija z ziemi w koronę i pęka w pył.
4. `moon` (Księżycowy Blask, Wschód Księżyca): półksiężyc wschodzi zza pleców do nad głowy. `howl` (Awans Wycia): widmowy łeb wilka podnosi pysk.
5. Od 2026-12-23 każdy z 15 stylów i awans bez kosmetyku ma własną scenę (`Logic/LevelUpScene`), także Blask, Trofeum Łowcy, Runy,
   trzy ogniste i Śnieżyca (v7: wir śniegu w trzech zwojach od ziemi nad głowę; pojedynczy wielki płatek pośrodku ma tylko Awans Szronu).
6. Bez białego błysku na cały ekran; na telefonie znika drugi element, podpis zostaje.

**`postac.aura_cien` v2** · vfx-artysta · `CosmeticStyles`
1. Dziś dym 1,4–2,6 studa zakrywa postać (krycie 53). Cel ≤ 20.
2. Podpis: trzy ciemne wstęgi pełzną po ziemi i owijają się do kolan; nad pasem tylko pojedyncze strzępy.
3. Fiolet #7A3AB0 tylko na krawędzi wstęgi, wnętrze #1E1430, emisja światła 0.
4. Rytm: co 4 s wstęgi zaciskają się i puszczają. Wir w środku ciała usunąć.
5. Czytelne na nocnym tle: cienki fioletowy obrys na ziemi.

**`postac.aura_zlota` v2** · vfx-artysta · `CosmeticStyles`
1. Pierwsza aura w sklepie, dziś ogólny brokat i poświata na całej postaci.
2. Podpis: płatki złotej folii (nowa tekstura, nieregularne) opadają i błyskają przy obrocie.
3. Kolor stare złoto #D9B25A → #FFF6D0, mniej żółtego; miękka poświata tylko przy ziemi.
4. Rytm: co 3 s jeden większy płat przelatuje w poprzek pleców.
5. ≤ 30 żywych, krycie 6–10; bez aureoli z gwiazd (zostaje Czempionowi).

**`postac.aura_chwaly` v2** · vfx-artysta · `aura_valor`, `aura_champion`, `aura_gladiator`
1. Trzy aury prestiżu, które mają mocny pomysł, ale za dużo wypełnienia; w sylwetce muszą się różnić.
2. Męstwo: promienie węższe, tylko za głową i barkami, wolny obrót; gwiazdy rzadsze i większe.
3. Czempion: złoty strumień z ziemi tylko za plecami, nad głową wieniec `laurel`; środek postaci czysty.
4. Gladiator: piasek do kolan i pierścień kurzu co 3 s jak uderzenie w arenę; nic wyżej niż pas poza iskrami.
5. Krycie każdej ≤ 20, światło ≤ 2.

**`postac.aury_ciche` v2** · vfx-artysta · `aura_arena_crown`, `aura_arena_season`, `aura_s2_starnight`
1. Nagrody arenowe i sezonu, które ledwo widać. Każda dostaje jeden duży podpis.
2. Korona: 5 kryształowych zębów świeci w kręgu nad głową, piórka rzadkie.
3. Zwycięzca Sezonu: gruby wieniec laurowy z bryłowych liści, liść odpada co 4 s.
4. Gwiezdna Noc: gwiazdozbiór za plecami (6 stałych gwiazd i cienkie linie), nie drobny pył.
5. Krycie 5–12, mają działać nad jasnym i ciemnym strojem; pierwsze klatki nad R05.

**`postac.slady_ksztalt` v2** · vfx-artysta + grafik-2d (1 tekstura) · `trail_s2_pawprints`, obie `*_aurora`, `trail_spark`
1. Wilczy Trop: prawdziwe odciski łap na ziemi, lewa i prawa na zmianę, gasną po 1,5 s; tekstura `paw` 256 px, biała.
2. Zorze: dwie cienkie wstęgi przy łydkach, falują i gasną z tyłu. Nie „belka za plecami”: szerokość ≤ 0,5, z odstępem od ciała.
3. Śnieżna w błękicie i zieleni wysoko, Nocna w fiolecie i różu nisko z gwiazdami, żeby różniły się kształtem.
4. Iskrzący: mniej iskier, większe, odbijają się raz od ziemi przy kroku.
5. Tylko w biegu (`RUN_SPEED`), ≤ 30 żywych, nic wyżej niż kolano.

### D4: reszta świateł (5)

Wszystkie: limity §2, technika §4, zdjęcia nad Żelaznym Lordem (rogi), Astrologiem (peleryna) i Tropicielem (kołczan),
stojąc i w biegu. Źródła: `art/zespol/postac/swiatlo_<nazwa>/`.

**`postac.swiatlo_runy` „Kamienne Runy”** · modelarz-blender
1. Cztery płytki łupku 0,5 × 0,7 studa krążą na wysokości pasa, twarzą na zewnątrz, promień 2,1.
2. Każda inaczej ukruszona, z mchem na krawędzi; znak **wykuty** w bryle, każdy inny.
3. Podpis: ciężkie kamienne tablice. Kamień #5C6168, znak Neon #8FB8FF.
4. Rytm: co 4 s zapala się kolejny znak, reszta tli się w kolorze kamienia.
5. ≤ 1200 trójkątów razem, atlas 512; światło 0,8 / 7.

**`postac.swiatlo_ksiezyc` „Srebrny Nów”** · modelarz-blender
1. Półksiężyc 2,6 studa za plecami, rogami do góry, środek na wysokości karku.
2. Stare srebro #C9CED6 z czernią w rysach, młotkowana powierzchnia, na krawędzi grawer gwiazd.
3. Podpis: łuk rogów nad barkami widoczny z przodu. Z dolnej krawędzi zwisają 3 dzwonki (`swing`).
4. Rytm: powolny przechył ±6 stopni; co 6 s błysk przebiega po krawędzi.
5. ≤ 1000 trójkątów, atlas 512; światło 1,0 / 9 #D8E0F8. Nie dotyka peleryny w biegu (odstęp 0,6).

**`postac.swiatlo_cmy` „Ćmy do Światła”** · vfx-artysta
1. Mały żar wisi nad prawym barkiem, wokół niego krążą nierówno 4 ćmy.
2. Ćma: dwie płytki skrzydeł z teksturą (nowa `moth` 256 px, szarobrązowa, malowana) i drobny tułów.
3. Podpis: trzepot skrzydeł; w szarości nie do pomylenia z ognikami.
4. Rytm: co 5 s jedna siada na barku na 2 s i składa skrzydła.
5. ≤ 200 trójkątów; na telefonie 2 ćmy; światło 1,0 / 8 #FFE3A0.

**`postac.swiatlo_sfera` „Sfera Gwiazd”** · modelarz-blender
1. Mosiężna sfera armilarna 1,0 studa unosi się nad prawym barkiem.
2. Trzy pierścienie z podziałką i nitami, pośniedziały mosiądz #B08A4A, jeden pierścień naprawiany drutem.
3. Podpis: pierścienie obracają się osobno wokół świecącego ziarna Neon #FFD08A.
4. Rytm: co 5 s pierścienie ustawiają się w jednej płaszczyźnie i ziarno rozbłyska.
5. ≤ 1400 trójkątów, atlas 512; światło 0,8 / 7. Ma pasować do Astrologa i być czytelna przy zbroi.

**`postac.swiatlo_lod` „Lodowa Straż”** · vfx-artysta (bryły prosto w Blenderze)
1. Pięć nierównych sopli 0,6–1,2 studa wisi pionowo wokół bioder, promień 2,0, luka z przodu.
2. Lód mleczny u nasady, przejrzysty na czubku, w środku pęknięcia; barwy #9ED8FF → #E4F6FF.
3. Podpis: krąg pionowych ostrzy. Od `aura_frost` różni go wielkość, liczba i brak chmury.
4. Rytm: w biegu odchylają się w tył, na postoju wracają z lekkim drżeniem; co 6 s szron osypuje się z jednego.
5. ≤ 600 trójkątów razem; światło 0,8 / 8.

### D5: wierzchowce i broń po ocenach (6)

**`postac.kon_podroz`** · modelarz-blender · `tools/mountgear/kits_horse.py` (`dapple`, `meadow`)
1. Dziś dwa razy ta sama derka. Kupiecki juk: koc podróżny, zwinięty namiot, garnek i latarnia przy siodle.
2. Barwy Łąk: wieniec polnych kwiatów na szyi, kosze z ziołami po bokach, wstążki w grzywie i ogonie.
3. Podpis musi wyjść poza obrys konia (rulon wysoko / kosze szeroko), tak by z 35 studów
   nie dało się ich pomylić. Koń zostaje gniady, tekstury Tripo nie ruszamy.
4. Ozdoby na istniejących kościach, bez przebić łydki jeźdźca; ≤ 10 000 trójkątów.

**`postac.lew_pustynny` v2** · modelarz-blender · `kits_lion.py` (`lion_desert`)
1. Dziś mała derka i czepek. Podpis: baldachim-żagielek z frędzlami za siodłem, z tyłu dwa zwinięte dywany.
2. Płótno #D4BE8E, turkus #2F7F7A, mosiądz; wyblakłe od słońca, połatane.
3. Osłona karku z monet na sznurkach (bryły, nie wzór), dzwonki przy łapach.
4. Baldachim niżej niż głowa jeźdźca, nie zasłania stroju z kamery; ≤ 10 000 trójkątów.

**`postac.gryf_czaprak` v2** · modelarz-blender · `kits_griffin.py`, malowanie `paint.py` (4 wyglądy gryfa)
1. Motywy ucięte w połowie: rozłóż je na środku pola albo zamień na bordiurę.
2. Granatowe siodło z modelu Tripo wychodzi spod spodu: zakryj całe nowym siodłem i popręgiem.
3. Czaprak ma układać się na zadzie fałdami; dziś wygląda jak sztywna płachta.
4. Napierśnik grubszy, z nitami i wgnieceniem; klejnot mniejszy.
5. Najpierw sprawdź w Studio, które z tych rzeczy widać z teksturą w pełnej jakości.

**`postac.wierzch_ruch`** · vfx-artysta · `Cosmetics` (`skin.fx`)
1. 16 z 26 wyglądów nie ma żadnego efektu. Dodaj go tylko tym, którym pasuje: maks. 6, reszta zostaje czysta.
2. Obsydianowy Smok: żar w szczelinach zbroi. Kościany Warg: kościany pył przy łapach w galopie.
3. Złoty Gryf: pojedyncze złote pióro co 5 s. Kruczy: czarne pióra w galopie. Kość słoniowa i Barwy herolda: bez efektu.
4. Tylko rodzaje z `MountGear.FX_SETTINGS`; nowy rodzaj (`feather`) uzgodnij z programistą. ≤ 12 żywych, 1 światło.

**`postac.wierzch_lekki`** · dyrektor-tech + modelarz-blender · `tools/mountgear/mglib.py`
1. Rząd 18 000 → cel 9–10 tys.; razem z ciałem ≤ 25 000. Kosmetycznie nic nie ma się zmienić z 15 studów.
2. Tnij tył tkanin i spody pod siodłem, zachowaj frędzle, chorągiew, hełm.
3. Plansza przed/po dla 3 wyglądów, dopiero po zgodzie krytyka cała seria. Import 26 plików dla właściciela: jedna paczka.

**`postac.bron_podpis`** · vfx-artysta · `CosmeticStyles` (`weapon_thorn_head`, `weapon_s2_iceedge`, `weapon_holy`)
1. Dopiero po zrzutach ze Studio. Reszty broni nie przygaszać: właściciel chce, żeby świeciła mocno.
2. Cierń Vaela: Grot: 3 duże odłamki lodu odrywają się od ostrza co 2 s zamiast drobnego pyłu.
3. Lodowe Ostrze: płatki większe (0,28 → 0,45) i chłodna mgła spływająca z krawędzi w dół.
4. Święta Broń: kopia Neon bardziej przezroczysta (0,12 → 0,35), za to mocniejsze promienie; ma być widać rzeźbę ostrza.
5. Sprawdź na mieczu, łuku, kosturze i kuszy; ≤ 25 żywych.

## 4. Światła i dodatki do aury (8)

| # | Id, nazwa | Podpis i ruch | Światło | Runda |
|---|---|---|---|---|
| 1 | `light_latarnia` Latarnia Przewodnika | kuta latarnia za lewym barkiem, `hover` + `swing` | 1,6 / 11 #FFB35C | D1 |
| 2 | `light_ogniki` Błędne Ogniki | 3 łzy na różnych wysokościach, `orbit` | 0,7 / 6,5 #FFE3A0, w dolnym ogniku | D1 |
| 3 | `light_swiece` Wieniec Świec | łuk 5 świec za głową, `hover` po kolei | 1,4 / 10 #FFC878 | D1 |
| 4 | `light_runes` Kamienne Runy | 4 płytki łupku z wykutym znakiem krążą na wysokości pasa, twarzą na zewnątrz; co 4 s zapala się kolejna | 0,8 / 7 #8FB8FF | D4 |
| 5 | `light_now` Srebrny Nów | wielki porysowany półksiężyc ze srebra za plecami, na nim 3 dzwonki, powolny przechył | 1,0 / 9 #D8E0F8 | D4 |
| 6 | `light_moths` Ćmy do Światła | mały żar nad prawym barkiem, wokół 4 ćmy z bijącymi skrzydłami (po 2 trójkątne płytki) | 1,0 / 8 #FFE3A0 | D4 |
| 7 | `light_sfera` Sfera Gwiazd | mosiężna sfera armilarna nad prawym barkiem, 3 pierścienie obracają się osobno | 0,8 / 7 #FFD08A | D4 |
| 8 | `light_shards` Lodowa Straż | 5 nierównych sopli wisi pionowo wokół bioder; w biegu odchylają się do tyłu, na postoju wracają | 0,8 / 8 #9ED8FF | D4 |

Id 1, 2, 3, 5 i 7 jak w kodzie (zrobione, R08); 4, 6 i 8 dostaną polskie id przy wykonaniu.

**Jak zbudować w obecnym systemie**
- `Data/CosmeticLights.luau`: `{ pieces = { { model | shape, size, material, color, at, motion } }, layers?, light? }`;
  `layers` w formacie `CosmeticStyles.style` (jak wygląd mikstur w `Data/Experiments`), więc cząsteczki daje gotowe
  `CosmeticLook.addStyle` pod nazwą `VaelthornLight` i `clearNamed` przy zdjęciu.
- Jedyne światło siedzi w bryle poza ciałem (`light.on`), nie w korzeniu postaci: ze środka ciała świecą szpary stroju.
  Pole `flame` bryły przesuwa światło i iskry do płomienia (latarnia: `{ 0, -0.59, 0 }` od haka).
- `CosmeticLook.applyLight(model, id)` obok `applyAura`, wołane w `applyEffects`. Bryły: Massless, bez kolizji i cienia,
  `Weld` do `HumanoidRootPart` (nie do głowy, żeby nie trzęsły się w animacjach). Modele w `Assets.CosmeticLights`;
  brak modelu = proste części zapasowe + ostrzeżenie.
- Ruch u klienta: tag `VaelthornOrbit` na `Weld`, `CosmeticFxController` liczy `C0` z czystej funkcji
  `Logic/LightMotion` (orbita, falowanie, opóźnienie za ruchem). Serwer nic nie rusza. Tylko najbliżsi gracze
  (budżet jak `ClothController`), dalej bryły stoją. Kołysanie: istniejące `ClothSway`, jak latarnia Rycerza Zmierzchu.
- Podgląd: `ViewportFrame` nie rysuje cząsteczek, PointLight ani nie rozwiązuje weldów, ale **bryły rysuje**. `PreviewFx`
  ustawia je co klatkę tą samą funkcją, tak jak kopie broni. Dlatego podpis jest bryłą.
- Zapis: nowy slot `light` w `CosmeticRules.SLOT_KINDS`; stare zapisy bez pola działają (nil), do potwierdzenia przez
  programistę w `AccountSchema`. Potrzebne też: `KINDS`, `GROUPS`, atrybuty w `CosmeticService`, zapisane zestawy, wiki, testy.
- Zderzenia: latarnia, księżyc, świece i `aura_valor` zajmują plecy. Wolno je łączyć, ale limit świateł gasi aurę, nie dodatek.

## 5. Czego nie ruszać

- 16 strojów B i ciała B (100/100), ich latarni i świecących kamieni. Stare stroje usuwa osobny wątek.
- Szkieletów, nazw kości, znaczników `__ref/__up/__fwd` i ruchu `PetMotion` / `QuadMotion`; bonusów, poziomów i walki zwierzaków.
- Ciał wierzchowców (Tripo) i ich szybkości; wyglądów ocenionych ≥ 80. Z obejrzanych bronią się: Pogromca Smoków,
  Kościany Warg, Popiół Azgora, Całun Morvane, Rząd Pierwszej Wiosny, Smok Burzy.
- Id kosmetyków, źródeł i cen: v2 podmienia wygląd pod tym samym id, nikt nic nie traci.
- Zasad: ślad tylko w biegu, broń świeci mocno, podgląd nie kręci się sam, żadna para efektów nie jest taka sama.
- Animacji umiejętności, efektów walki, ramek, tytułów i emotek (poza tym planem).
