# miasto.skala-zamkowa v1, v2, v3: wpisy

**Do gry idzie v3** (v1 i v2 niżej to historia; osie, szew, łączenie i kolizja są te same).

## v3: v2 jako baza + czysta skała z v1
- `a` łęk: w środku jedna ciemna ściana skalna z pęknięciem i 2 głazy (bez płyt i trójkątów mchu).
- `b` korzenie: 3 zamiast 5, gładkie, górą ok. 0,7–0,9 szerokie i wpuszczone w szczeliny; lewa przypora 12,6 → 10,4,
  bez czapy, z wyrwaną połową górnej warstwy; prawa 8,0 (+1,7 czapa). Górne 40% to skała.
- `c` czysta skała bez wody: płyta 5 × 10 z lewej i 4 × 12 z prawej (z żebrem szwu ok. 5,5), w nich płytkie pęknięcia.
- `naroznik`: mur z ciosów do samej ziemi na skośnym cokole szerszym niż filar, 2 głazy przy stopie.
- Wszystkie: dół do ok. 3,6 nad ziemią (w skale nierówno, blok po bloku) i spody półek o jeden ton (ok. 16%) ciemniejsze;
  2–3 zacieki spod parapetu; spoiny z tłem albo pełnym ciosem, bez prześwitów na wylot (`verify.py`: a, b, c 0 promieni w niebo; narożnik 5 z 61 519, na samej krawędzi filara).

| Model | tris | Limit | Siatki | Pudło (Blender x; y; z) |
|---|---|---|---|---|
| v3_a | 683 | 700 | 5 | −6,00..6,00; −4,10..1,55; −1,50..20,50 |
| v3_b | 695 | 700 | 5 | −6,00..6,00; −4,45..1,55; −1,50..20,50 |
| v3_c | 513 | 700 | 5 | −6,00..6,00; −4,35..1,55; −1,50..20,60 |
| v3_naroznik | 344 | 700 | 5 | −3,81..3,83; −4,45..2,27; −1,50..20,58 |

**Kolejność (15 modułów, łęk najwyżej co trzeci):**

| Ciąg | Długość | Moduły | Rozciągnięcie | Kolejność |
|---|---|---|---|---|
| rw001–rw002 | 34,0 | 3 | 0,94 | `c a b` |
| rw003–rw005 | 52,6 | 4 | 1,10 | `c a b c` |
| rw006–rw007 | 37,6 | 3 | 1,04 | `b a c` |
| rw008–rw010 | 64,0 | 5 | 1,07 | `b c a b c` |

Razem 4 × `a`, 5 × `b`, 6 × `c`. Na załamaniu rw005/rw006 wychodzi `… a b c [narożnik] b a …`, dokładnie jak na `v3_1.png`.
Narożnik jak niżej: na załamaniu i na wolnych końcach.

**Kolory v3** (inne niż v1/v2, bo doszedł czwarty ton; `Data/KitColors.luau`): skz_ciemna #46423D, skz_dolna #615D56,
skz_srednia #757068, skz_jasna #8C867D (Slate), skz_mech #3B5B33 (Grass; też bluszcz), skz_korzen #392F28 (Ground, tylko
`v3_b`: korzenie i ziemia w szczelinach zamiast skz_ciemna, żeby zostało 5 siatek). skz_bluszcz i skz_woda nie są potrzebne.

`python3 build.py v3`, `python3 verify.py v3`, `python3 scene.py v3 1,2,3 24`, `python3 karta.py v3`.

---
# Historia: v1, v2

`python3 build.py` (GLB, `budzet_v*.txt`), `python3 verify.py` (trójkąty, końce, dziury), `python3 scene.py v1 1,2,3 24`,
`python3 karta.py`. Kamień z `../mur/kit.py`. Zastępuje 10 odcinków `kind = "cliff"` (`rw001`–`rw010`, bottom 12, top 32,5).

- **v1 „popękany klif”**: wysokie, pionowo spękane płyty i półki z mchem i trawą; `a` sam klif z głazami, `b` ze strużką
  wody w szczelinie i kałużą u stóp; narożnik zaokrąglony ze skały, na nim słupek parapetu.
- **v2 „skała podparta murem”**: `a` łęk odciążający z odsłoniętą skałą w środku, `b` łata muru między dwiema skarpami i
  korzenie spod parapetu; narożnik to zwężający się filar z ciosów na skalnej stopie.
- Obie wersje mają na górze parapet jak mur oporowy R18: dwie warstwy ciosów i czapa (od z 17,6), bluszcz zwisa na skałę.

| Model | tris | Limit | Siatki | Pudło (Blender x; y; z) |
|---|---|---|---|---|
| v1_a | 606 | 700 | 5 | ±6; −4,43..1,55; −1,5..20,5 |
| v1_b | 604 | 700 | 5 | ±6; −4,44..1,55; −1,5..20,65 |
| v1_naroznik | 388 | 700 | 5 | −3,46..3,86; −4,32..2,27; −1,5..20,58 |
| v2_a | 693 | 700 | 5 | ±6; −4,13..1,55; −1,5..20,57 |
| v2_b | 644 | 700 | 5 | ±6; −4,45..1,55; −1,5..20,60 |
| v2_naroznik | 354 | 700 | 5 | −3,63..3,83; −4,41..2,27; −1,5..20,59 |

`v1.glb` / `v2.glb` = trzy modele obok siebie (podgląd); do importu osobne pliki.

## Osie i łączenie
- Pivot: środek długości, oś muru, z 0 = `bottom` (12); czapa kończy się na z 20,5 = `top` (32,5), czyli skala pionowa 1:1
  i bez dodatku na czapę (inaczej niż `retain:*`). 1,5 pod z 0 jest w ziemi. Lico muru y −1,5, skała do 2,95 przed nim.
  Front = Blender −Y, tył płaski.
- Moduły stykają się na styk, bez zakładki. Oba końce `a` i `b` niosą połowę tego samego żebra, więc każda kolejność pasuje
  (`verify.py`: 0 różnic obrysu). Końcówek nie odbijać lustrzanie.
- Odcinki leżące w jednej linii trzeba łączyć w ciąg przed podziałem (same mają od 8,1 do 24 i nie dzielą się na 12):

| Ciąg | Długość | Moduły | Rozciągnięcie |
|---|---|---|---|
| rw001–rw002 | 34,0 | 3 | 0,94 |
| rw003–rw005 | 52,6 | 4 | 1,10 |
| rw006–rw007 | 37,6 | 3 | 1,04 |
| rw008–rw010 | 64,0 | 5 | 1,07 |

- Razem 15 modułów, układ na zmianę `a b a…`; w v1 woda wtedy wypada co drugi moduł, więc lepiej dać `b` najwyżej 2 na ciąg.
- Narożnik (bez rozciągania): na załamaniu rw005/rw006 (41,4°), obrócony o połowę kąta, i na wolnych końcach ciągów (zasłania
  otwarty przekrój modułu). Pivot w przecięciu osi. Pasuje do końca `retain:high*`.

## Kolizja
Modele bez kolizji. Koliduje gładkie pudło generatora: długość ciągu, z 0..20,5, bez brył ozdobnych, które dziś losuje
`Structures.retaining` (usunąć, bo można po nich wejść). Pudło 3 grube ma lico na y −1,5, więc postać wchodziłaby w skałę do
3 studów. Proponowane: dół z 0..17,6 od y −3,6 do 1,5, parapet z 17,6..20,5 od y −1,5 do 1,5. Łęk v2_a zostaje wtedy zamknięty.

## Kolory (`Data/KitColors.luau`)
Siatka `skz_<nazwa>__<Materiał>`: skz_ciemna #524E48, skz_srednia #706B64, skz_jasna #8F8980 (Slate; jasna blisko
opo_k_light #8E8B85), skz_mech #3F6136, skz_bluszcz #36522E (Grass, jak w murze R18), skz_woda #6F919B (SmoothPlastic, tylko
v1_b), skz_korzen #3E2E22 (Wood, tylko v2_b). Rendery mają na kamieniu ziarno zamiast faktury Slate; GLB jest bez tekstur.

## Znane
- `verify.py`: w spoinach v2 (0,09 studa) 0,1–0,6% promieni trafia w tył ścianki; w grze to włosowata szczelina przy krawędzi
  ciosu. W v1_naroznik 0,7% to tylna ścianka od strony ziemi.
