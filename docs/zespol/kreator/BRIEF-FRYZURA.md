# Brief: jedna fryzura (albo zarost) na głowie B

Robisz JEDNĄ rzecz. Przeczytaj: `docs/zespol/GUST.md`, `docs/zespol/postac/KARTA.md` (biblia stylu), potem kod
`tools/postac/glowa/wlosy.py` (zestaw: `cap`, `comb`, `lock`, `braid`, `ring`), `rzezba.py` (układ osi, położenie oczu,
uszu, ust) i przykład `fryzury/hair_short.py`. Piszesz tylko swój plik `fryzury/<id>.py` (zarost: `zarost/<id>.py`) z
`build() -> Kit`. Pomocnicze funkcje trzymaj u siebie; błąd w zestawie opisz w raporcie, nie poprawiaj wspólnych plików.
Bez gita: commituje producent.

## Cel
Stylizowana postać dobrej gry fantasy (nie realizm, nie anime, nie kreskówka): duże, czytelne pasma z wyraźnym kierunkiem,
ładna sylwetka z każdej strony, szczególnie Z TYŁU, bo tak gracz widzi postać przez całą grę. Poziom: stroje z garderoby
(`/mnt/project-files/zespol/postac/R06/szlachcic/v3_zblizenie.png`, `R10/baza_lowca/v3_widoki.png`).

## Lekcje z próby
- Trzy skale pasm: kilka DUŻYCH (0,20–0,35 szer.), średnie na nich, parę cienkich kosmyków na brzegach. Same małe,
  równe pasma wyglądają jak łuski albo dachówki. Pasma długie, mocno na siebie zachodzą, żadnych równych rzędów.
- Korzeń pasma ma siedzieć W czapce (lift u nasady ok. 0,015 mniej niż grubość czapki), dalej wychodzi nad nią. Pasmo
  zaczynające się nad czapką wygląda jak przyklejone; pasmo całe w czapce znika.
- Czapka bez pasm widoczna jest jako gładka miska: linia włosów z przodu, skronie i kark muszą być złamane pasmami.
- `hairdark` pod spodem i w głębi, `hairlight` tylko na 3–5 pasmach, które łapią światło.
- Uszy widoczne albo zakryte zdecydowanie; pasma nie przecinają ucha w połowie.
- Długie włosy leżą na plecach i barkach (kolizja jest w `comb`), nie wiszą sztywno; stroje mają kołnierze i peleryny,
  więc trzymaj 0,06–0,10 luzu od barków. Boki do przodu najwyżej do obojczyka, nie zasłaniają twarzy z 3/4.

- Gotowe klocki z pierwszych fryzur (importuj, nie kopiuj): `fryzury/hair_short.py` `guide()` + `strand()` (pasmo przez
  punkty azymut/elewacja/uniesienie, brzegi opadają za krzywizną głowy), `hair_long.py` `strand(under=False)` (tanie długie
  pasma), `hair_ponytail.py` `shell()` + `sweep()` (włosy zbiegające się do węzła), `hair_warrior.py` `heavy_braid()`,
  `thin_braid()`, `cuff()`. Obejrzyj ich rendery w `/mnt/project-files/zespol/kreator/R01/`: to jest poziom minimum, a Twoja
  fryzura ma się od nich wyraźnie różnić sylwetką.
- Pamiętaj o `--face`: męska / żeńska twarz wg koncepcji (Arden face_calm, Bregor face_stern, Robin face_bearded, Rennar
  face_weary; Ilva face_young, Andra face_scarred, Harva face_freckled, Adelis face_sharp).

## Poprawki po krytyku (R01)
- Linia włosów nie może być równą krawędzią czepka: skronie schodzą do górnej krawędzi ucha, czoło i kark łamią 2–5 krótkich
  kosmyków różnej długości. Ucho całe widoczne albo całe zakryte.
- Pasma mają łuki, nie odcinki: przekroje dokładaj na zgięciach (`bends()` w `hair_slicked.py`), tam gdzie prosto, zabieraj.
- Końce pasm zwężone, nie ucięte (`tip=0.02`), nie szpikulce; `hairdark` tylko w głębi, nie na widocznych końcach.

## Budżet i kontrola
- ≤ 4500 trójkątów (krótkie ≤ 3500, zarost ≤ 1500), `nad_oczami` 0, `w_barkach` 0, `wierzch` ≤ 0,72 (irokez i kok
  mogą wyżej), `poza_glowa_1_2` ≤ 0,10 powyżej uszu (hełmy).
- Podgląd (z katalogu /tmp, nigdy z repo):
  `/tmp/bpyenv/bin/python -I /home/user/wt/glowa/tools/postac/glowa/podglad.py --out DIR --hair <id>`
  (`--views glowa|twarz|gra|kolory`, `--outfit /mnt/project-files/zespol/postac/R10/baza_mag/v3_baza_mag.glb`,
  `--color`, `--face`, `--beard`). Jeden render naraz, 1 wątek: obok pracują inni agenci.
- Co najmniej 3 obiegi: render → obejrzyj obraz (Read) → wypisz 3 najsłabsze miejsca → popraw. Oceń się wg rubryki
  `docs/ZESPOL.md` §5 jak surowy krytyk; oddaj dopiero, gdy każda pozycja ma ≥ 4.
- Na koniec zrób `--views glowa`, `--views gra --outfit …` i `--views kolory` do katalogu z zadania.

## Raport (krótko)
id, 1–2 zdania dla właściciela (co to za fryzura), JSON z RAPORT, ścieżki obrazów, najsłabszy punkt.
