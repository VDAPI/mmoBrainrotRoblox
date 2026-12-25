# Wpisy do plików wspólnych: swiat.nawiedzone-ruiny v02 (2026-12-25)

Nowy projekt dworu rodu Vael w tym samym obrysie co v01 (ten sam początek układu, zwrot, wysokość gruntu, brama,
wielka sala, wieża, krużganek, cmentarz, krypta, kuchnia, mur). Stare pliki `v01*` zostają obok. Opis v01 jest w historii gita.

## Co opowiada miejsce
W danych: `duskwood_ruins`, poziom 24–31, widma lasu i ghule, Elita „Mglista Zjawa”. Zadanie z żetonami służby mówi, kim są
widma: to dawna służba domu w fartuchach, z numerowanymi mosiężnymi żetonami. Dlatego:
- **Brama:** dwoje kamiennych służących z latarniami w rękach, jedno bez głowy (głowa leży obok).
- **Dziedziniec:** fontanna z zawoalowaną Panią, która trzyma zimny płomień; plac widm ze spiralą w bruku.
- **Wielka sala** (szczyt z wielkim oknem, żyrandol z zimnym światłem): stół nakryty dla nieobecnych, zimny kominek, meble
  pod prześcieradłami, obrazy, zegar, zawalony dach.
- **Miejsce Elity:** sala taneczna pod gołym niebem: marmurowa szachownica w kręgu, pęknięte lustro, kolumny, harfa.
- **Kuchnia:** tablica z żetonami (cztery haki puste), trzy fartuchy, dzwonki pokojowe, kocioł na zimnym ogniu.
- **Wieża:** wysoka, rozdarta od południa, z zimnym ogniem straży w szkielecie dachu i biblioteką na dole.
- **Cmentarz:** nagrobki z kręgami i spiralami, dwa grobowce, jeden otwarty. **Krypta:** schody, uchylone drzwi, światło.

## Pliki
- `build.py` (`--shots 1234 --samples 24 --threads 1`, `--no-render`), `v02.glb`, `v02_1..4.png`, `montage.py`, `v02_montaz.png`.
- 31 822 trójkątów, 49 siatek `ruiny_<element>` (każda poniżej 5 tys.), znacznik `world_haunted_ruins_01__ref`.
- Z ziemią: x −62,3…62,3; y −61,7…57,3; wys. 54,8 (iglica wieży, v01: 29,6); dno krypty −4,5.
  Przedni brzeg ziemi jest o ok. 4 dłuższy niż w v01.

## Miary (świat, `tools/world_room.py`)
| | v01 | v02 |
| --- | --- | --- |
| plac widm, wolny promień | 31,8 | 31,4 |
| miejsce Elity, wolny promień | 23,1 | 22,7 |
| wejście, szerokość | 12 | 12 |
| od placu do Elity | 36 | 28 |

Położenie w `Data/WorldModels/init.luau` bez zmian (plac, Elita, brama, drzwi, dziura krypty x 42, y 34,825).

## Do gry
- Kolizje, światła (16), dwa efekty zimnego ognia, przezroczystość i cienie: `tools/kit/world_models.py`, wpis `world_haunted_ruins_01`.
- Teren idzie za ziemią modelu (`relief`). Zestaw ozdób (`Dressing.luau`) dla tego miejsca usunięty: drzewo, dwa głazy i krąg
  zastępują własne elementy modelu.
- Bez krzyży, run, kresek, szubienic, krwi i czaszek. Czerwona postać jest tylko na renderach.
