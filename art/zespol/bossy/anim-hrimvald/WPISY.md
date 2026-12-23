# bossy.anim-hrimvald v1: wpisy do wspólnych plików

Ruchy: `src/shared/Data/HrimvaldStyle.luau`, generowany z `poses.luau` przez `build.luau` (oba w tym folderze):
`lune run art/zespol/bossy/anim-hrimvald/build.luau && stylua src/shared/Data/HrimvaldStyle.luau` (stylua dwa razy).
Filmy: `/mnt/project-files/zespol/bossy/R03-animacje/hrimvald/` (nowe) i `przed/` (origin/main).
Poprawki po krytyku: `R05-animacje/hrimvald/` (bezruch i straż używają `procedural.alive`).

Gra działa bez poniższych wpisów. To propozycje do wspólnych plików, żaden nie jest wymagany.

## 1. Silnik: `Logic/BipedMotion`

- Marsz w walce: postawa bojowa kładzie się na tułów z wagą `combat * (1 - 0.65 * run)`, więc przy samym chodzie tułów
  bossa stoi sztywno nad biodrami. Obejście w stylu: `runAt = 0.2`, dzięki czemu waga spada do ok. 0,45. Docelowo pole
  `boss.walkUpper` (waga postawy w ruchu).
- Chód proceduralny: `move = ratio / 0.5`, więc poniżej 13,6 studa na sekundę krok jest krótszy niż droga i stopa się
  ślizga: przy powrocie do kurhanu (9,1) ok. jedna trzecia drogi, przy spacerze (5,2) ponad połowa. Pogoń (13) trzyma
  ziemię. Dla `style.boss` waga powinna być 1 jak w chodzie z mocapu.
- Zamach ramion w chodzie proceduralnym ma stałe 0,12 rad. Potrzebne pole `arms` w `procedural.walk`.
- Wejście: akcja startuje z przejściem 0,1 s z postawy stojącej, więc `spawn` zaczyna się mgnieniem stojącego
  olbrzyma, który od razu klęczy. Poprawka: start `spawn` bez przejścia (to samo zgłosił Vaelgrath).

## 2. Serwer

- `hv_boulder`: wypuszczenie w 0,85 s jest za krótkie na dźwignięcie i rzut 68-studowego olbrzyma. Ruch to jeden
  długi zamach od ziemi, bez pokazania głazu nad głową. Dłuższa zapowiedź (np. 1,3 s, lot krótszy) dałaby prawdziwe
  dźwignięcie. To zmiana chwili uderzenia, decyzja gameplay.

## 3. Do sprawdzenia w Studio

- Pięść w `fist`, `backfist` i `hammer` spada 25-30 studów przed środkiem bossa. Gracz stojący przy samych stopach
  (ok. 8 studów) ma ją nad sobą lub za sobą.
- Broda i wisior przy `breath`, `roar`, `winter` (odchylenie głowy) na prawdziwych teksturach.
- Zwijanie skóry na barkach przy dłoniach nad koroną (`hammer`, `walls`, `rage`).
- `breath`: pierś stoi ok. 30° bliżej osi gracza niż początek stożka (60°, serwer), głowa patrzy w stożek.
