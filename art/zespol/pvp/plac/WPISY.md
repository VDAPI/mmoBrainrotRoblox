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
