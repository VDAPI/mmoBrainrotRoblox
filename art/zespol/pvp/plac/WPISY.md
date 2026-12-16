# pvp.plac_czempionow v02 (runda pvp-R03): dwa warianty po ocenie 17/100

Uwaga właściciela do v1 (pvp-R02): „Wydaje się zbyt prosta, jakieś wzory, filary ciekawsze, posągi są brzydkie”.

## Jak budować
Ten sam warsztat co koszary miasta (miasto-R02, ocena 100): czysty bpy (pip `bpy` 5.3), jedna siatka na materiał
Roblox (`<część>__<Materiał>`), 1 jednostka = 1 stud, Z w górę, światło stylu C (`docs/wyglad/STYL.md`).

    python3 build_a.py [--shots 1,2,3,4] [--samples 32] [--out DIR] [--no-render]   # v02a Aleja Triumfu
    python3 build_b.py [--shots 1,2,3,4] [--samples 32] [--out DIR] [--no-render]   # v02b Krąg Czempionów
    python3 statue_test.py --mat braz_jasny|marmur --shots 1,4,5                    # cztery posągi obok siebie

- `lib.py`: kopia zestawu siatek z `art/zespol/miasto/koszary/build.py` (mur, płótno, ogień, latarnie), bez zmian.
- `common.py`: podział na siatki, eksport GLB, render Cycles (słońce nisko, chłodne wypełnienie, ognie).
- `arch.py`: kolumny korynckie z kanelurami, belkowanie z fryzem (tryglify, tarcze), schody, mozaiki, róża
  wiatrów, trójnogi z ogniem, tablice Hali Sław, chorągwie, latarnie; `town()` i `arena_backdrop()` to tylko tło renderu.
- `statues.py`: cztery posągi klas (wojownik: miecz w górę, tarcza, stopa na kamieniu; mag: kostur z kryształem
  w górze i krąg run nad dłonią; łowca: naciągnięty łuk, kołczan, kaptur; kapłan: tarcza słońca w górze, buzdygan,
  aureola) + cokoły (kwadratowy ze złotymi płycinami lub okrągły z kanelurami) z tabliczką na imię.

## Posągi w grze (propozycja zamiast posągów z wyglądu gracza)
Posąg z prawdziwego wyglądu mistrza (Logic/StatueLook + World/FameStatues, gałąź plac-czempionow) to klockowa postać
R15 w marmurze: właściciel uznał ją za brzydką (12-12 i 12-15). Zamiast tego:
- 4 modele posągów (po jednym na klasę) z `statues.py`, ok. 7 tys. trójkątów każdy, w brązie (v02a) albo
  marmurze (v02b), z jednym gestem bohatera i złotymi akcentami; klasa mistrza wybiera model.
- Imię mistrza na złotej tabliczce cokołu (SurfaceGui), kolor chorągwi za posągiem = kolor mistrza, sezon/turniej
  w podpisie. Wygląd zapisywany po meczu (StatueLooks) może zostać dla tabliczki/koloru.
- Zostają: Hala Sław 1 na 1 (zachód) i turnieju (wschód), Ogień Czempionów, droga od północnej bramy areny.

## v03 posągi (2026-12-16, po krytyku 2/5: „plastikowy brąz, rurki i kule, prymitywne twarze, aureola jak ikona
ładowania, wiszące cięciwy, tabliczki jak przyciski”)
- `heroes.py`: kończyny jako gładkie rury po splajnie z profilem mięśni, łokcie i kolana z IK (8 głów wzrostu), zbroja
  warstwowa (napierśnik z grzbietem, fartuch z lam, taszki, naramienniki z 3 lam podnoszone z ramieniem, nałokcice,
  nakolanniki, nagolenice, obojczyk), płaszcze z fałdami jako bryły. Twarzy brak: hełm garnczkowy z pióropuszem
  (wojownik), głęboki kaptur z brodą (mag), kaptur z chustą (łowca), maska z krzyżową szczeliną i słonecznym diademem
  (kapłan).
- Brąz matowy, zielono-szara patyna w zagłębieniach i na górnych płaszczyznach (AO + szum), jaśniejsze wytarte krawędzie
  (pointiness); złoto tylko na brzegach i herbach. Marmur chłodny szary z ciemnymi szczelinami.
- Cięciwa jednym kawałkiem: górny koniec łuku → palce → dolny koniec; strzała na cięciwie. Słońce kapłana to pełna
  złota tarcza z promieniami na drzewcu; krąg run maga to cienki złoty pierścień z sześcioma stojącymi znakami.
- Cokół gotycki (`build_plinth`): stopnie, kolumienki w narożach, ostrołukowa płycina z herbem w kamieniu (skrzyżowane
  miecze albo słońce), imię i „CZEMPION SEZONU/TURNIEJU” wypukłymi literami z tego samego kamienia, gzyms, pinakle.
- Budżet: ok. 12,6–19,7 tys. trójkątów surowo, Decimate do 10 tys. na posąg (render z tą wersją).
- `render_heroes.py --cls warrior,mage,hunter,cleric,group [--mat bronze|marble|mixed]`; rendery w
  /mnt/project-files/zespol/pvp/R03/plac/posag_*.png, posagi_razem.png (brąz + marmur), posag_cleric_marble.png.
- API: `statues.build_statue(cls, material, location, rotation, height=11.0)` (to samo w `heroes`),
  `statues.build_plinth(location, rotation, width, height, name, crest)` → wysokość wierzchu.

## v03 „Krąg Czempionów, gotycki” (`build_c.py`, po krytyku v02a/v02b)
- Układ v02b (okrągły plac na tarasie z 6 st., mozaika słońca, kolumna z Ogniem Czempionów, 8 posągów w kręgu twarzą
  do ognia, brama z dwiema wieżami na tablice Hali Sław) + bogactwo v02a, przebrane na gotyk XIV–XV w.
- Nowe posągi (`heroes.py`) na gotyckich cokołach z imieniem i herbem w kamieniu; brąz i marmur na przemian.
- Krużganek zamiast gładkiej arkady: kolumny wiązkowe z kapitelami, ostrołuki, fryz z czwórliśćmi i tarczami,
  pulpitowy dach z łupka, ażurowa balustrada, pinakle, świecące maswerki w tylnej ścianie.
- Pylony wejścia: kolumienki w narożach, herb w kamieniu, gzyms, mali brązowi rycerze na szczycie; schody z
  balustradą, latarniami i koszami ognia. Brama: boniowanie, przypory, ostrołukowe okna, machikuły, łupkowe hełmy.
- Chłodny szary kamień i marmur z ciemnymi szczelinami (AO w shaderze), łupek z fakturą dachówki; ~109 domów
  szachulcowych wokół, tarasy i mury oporowe. ~128 tys. trójkątów, 25 siatek.
- `python3 build_c.py [--shots 1,2,3,4] [--samples 40] [--out DIR]`; rendery
  /mnt/project-files/zespol/pvp/R03/plac/v03_1..4.png (wejście, krąg, posąg wojownika, z góry).
- Słabe: domy z góry stoją w regularnych rzędach, teren poza tarasem prawie płaski; taras placu od tyłu to gładki
  ciemny mur; posągi z bliska nadal trochę „gładkie” (zbroja bez grawerunku).

## v04 (`build_d.py` + poprawki `heroes.py`, po krytyku v03: posągi 3,3, plac 3,2)
- Posągi: jeden materiał (ciemny brąz z patyną + złoto), także w ujęciu zbiorczym. Nowy materiał `shadow` (prawie
  czarny brąz) na szczelinę przyłbicy, otwory oddechowe, krzyż maski i podszewkę kapturów, żeby twarz/przyłbica
  czytała się z daleka. Hełm wojownika: dwie wystające wargi przyłbicy wokół szczeliny i łuk brwiowy. Pod kapturami
  twarz z płaszczyzn: łuk brwi, prosty nos, kości policzkowe, żuchwa (bez oczu). Rękawice: rozszerzony mankiet ze
  złotym rantem, płytka kłykci, cztery zgięte palce i kciuk.
- `render_heroes.py`: kamera na wysokości piersi posągu (jak z tarasu), 3/4 od przodu, azymut dobrany per klasa
  (`AZ`), ciepły reflektor od dołu z przodu + wypełnienie + chłodny kontur; ujęcia nadpisują posag_*.png i
  posagi_razem.png (wszystkie z brązu).
- Plac: tylko 4 czempionów (zachód: wojownik, mag = sezon 1 na 1; wschód: łowca, kapłan = turniej) i 4 puste
  ozdobne cokoły „CZEKA NA CZEMPIONA” ze złotym wieńcem laurowym na marmurowej poduszce; reflektory w posadzce przed
  każdym posągiem. Pylony bez figurek: duże kosze ognia na szczycie (mniej postaci na raz).
- Teren: plac na szczycie wzgórza; miasto schodzi trzema tarasami (mury oporowe z gzymsem i przyporami na r 48/86/122,
  poziomy 0 / −4,5 / −9 / −13,5), dalej −16, na północy wznosi się ku szczytom. Droga na arenę zjeżdża rampą.
- Domy: bloki po 3–5 domów w szeregu wzdłuż ulic warstwicowych (bruk na r 67/104/140), frontem do ulicy, przerwy na
  zaułki/podwórka z drzewami, drzewa na koronach murów; bez siatki i bez losowych obrotów.
- `python3 build_d.py [--shots 1,2,3,4] [--samples 40] [--out DIR]`; rendery
  /mnt/project-files/zespol/pvp/R03/plac/v04_1..4.png. Budowa sceny trwa ok. 5–8 min (dużo domów w jednym bmesh).
