# Brief animatora umiejętności (obszar `animacje`)

Czytasz najpierw: `docs/zespol/animacje/KARTA.md` (biblia ruchu, twarde reguły), `docs/zespol/GUST.md`,
górny komentarz `src/shared/Data/SkillMotions.luau` (osie stawów), obecny ruch swojej umiejętności w tym pliku
(`grep -n "^motions.<id>"`), jej opis w `src/shared/Data/Skills/<Klasa>.luau` i wygląd efektu w
`src/shared/Data/SkillVfx.luau` (żeby ruch pasował do efektu: pocisk z ręki / kija, obszar pod stopami, skok…),
oraz klatki stanu obecnego `/mnt/project-files/zespol/animacje/R00/<id>_klatki.png` i notatkę krytyka z audytu.

## Zadanie
Dwie wyraźnie różne wersje ruchu jednej umiejętności: `art/zespol/animacje/<id>/v1a.luau` i `v1b.luau`
(samodzielne moduły `--!strict` zwracające Motion; pomocnicze funkcje kopiujesz do pliku). Te same zdarzenia
(`hit`/`release`/`land`/`lock`/`loop`) co obecny ruch; zachowaj warianty broni (Łowca: wariant kuszy przy każdym strzale).

## Pozy licz, nie zgaduj: `tools/anim/film/kin.py`
Piszesz `v1a.spec.py`: dla każdego klucza podajesz, gdzie jest dłoń z bronią i dokąd broń celuje (wzniesienie, obrót),
gdzie druga dłoń i gdzie kostki stóp; narzędzie liczy kąty, pilnuje zakresów i zapisuje moduł:
`python3 tools/anim/film/kin.py build art/zespol/animacje/<id>/v1a.spec.py art/zespol/animacje/<id>/v1a.luau` (~1 s).
Opis pól na górze `kin.py`, gotowy przykład: `art/zespol/animacje/mightyStrike/v1a.spec.py`. Stopa, która stoi, ma ten
sam cel kostki we wszystkich kluczach. `kin.py report <film.json>` mierzy gotowy ruch klatka po klatce (też między
kluczami: tam broń potrafi przejść przez głowę). `root` ma dokładnie 4 wartości.

## Pętla pracy (min. 2 przebiegi na wersję)
1. Napisz wersję. 2. `bash tools/anim/film/film.sh /tmp/anim_<id> --no-mp4 --size 320 --views gra,przod,bok -- <id>=art/zespol/animacje/<id>/v1a.luau`
   (z katalogu repo; ~30 s). 3. Obejrzyj `<id>@v1a_klatki.png` (Read). Sprawdź: broń w klatce zdarzenia celuje w cel,
   brak przenikania, stopy, sylwetka z boku i z przodu, różnica a/b. 4. Popraw najsłabszy punkt, powtórz.
   Wariant innej broni: `<id>#sword2h=…/v1a.luau` (albo `#crossbow`, `#spear2h`…). Kilka ruchów naraz w jednym
   poleceniu jest szybsze. Procesor jest wspólny: nie uruchamiaj dwóch renderów naraz.
5. Na koniec film: ten sam skrypt bez `--no-mp4` i bez `--size`, wynik skopiuj do `/mnt/project-files/zespol/animacje/R01/`
   (`<id>@v1a.mp4`, `<id>@v1a_klatki.png`, to samo dla b).
6. `v1a_notatka.md` i `v1b_notatka.md`: 3–5 zdań po polsku (pomysł, co widać w której chwili).

Nie ruszasz `src/` ani plików innych umiejętności. Nie commitujesz; Producent integruje.

## RAPORT (ostatnia wiadomość)
```
rzecz: animacje.<id>  wersje: v1a, v1b
tytul: <nazwa umiejętności po polsku>
a: <1 zdanie: pomysł wersji a>
b: <1 zdanie: pomysł wersji b>
zmiana: <co naprawiono względem obecnego ruchu>
obrazy: <ścieżki klatek a i b w /mnt/project-files/zespol/animacje/R01/>
budzet: <długość a/b vs obecna, zdarzenia bez zmian: tak/nie>
ryzyka: <max 2>
```
