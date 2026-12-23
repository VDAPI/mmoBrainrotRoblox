# Krytyka R01 (skrót) i decyzje Producenta

Wersja `a` po poprawkach = najlepsza mieszanka (ta wejdzie do gry), `b` = wyraźnie inny charakter, też poprawiony.

- **lynx** (a 4,2 / b 4,0): do `a` cios 1 z `b` (stanięcie na tylnych łapach, wyżej uniesiona łapa) i początek śmierci
  z `b` (najpierw uginają się przednie łapy, bark opada) z końcową pozą z `a`. `hit` 1,5× mocniej (skręt klatki, cofnięcie
  barków). `b`: śmierć kończy pozą z `a` w lustrze albo inną czytelną (dziś gładki wałek bez łap), `attack2` z zapowiedzią
  (tułów cofnięty, głowa między barkami), bieg nie traci kociego wyciągnięcia. Fałda skóry za łokciem w galopie.
- **rabbit** (a 4,0 / b 3,6): `attack2` w chwili trafienia siedzi w powietrzu: tułów odchylony 30–40°, obie tylne nogi
  wyprostowane do celu. `run`: w szczycie przód sięga do przodu, tył do tyłu, uszy na karku. `death` a: niższy podskok, jedno
  miękkie dobicie. `b`: śmierć kończy na boku z głową i uszami na ziemi (dziś wygląda na żywego), boks: pełny wyprost
  dopiero w chwili trafienia.
- **swampToad** (a 3,6 / b 4,0): do `a` cios 1 z `b` (staje i opada na cel). Śmierć a: najpierw opada na brzuch, wolny
  przewrót ciężkiego ciała, na końcu łapy WIOTCZEJĄ i opadają na boki (dziś to nadal obrót figurki z łapami w górze); śmierć b:
  przewrót rozłożony na 0,5 s, brzuch się rozpłaszcza, łapy opadają. `attack2`: czytelna zapowiedź (przysiad, nadęte
  podgardle), dłuższy wypad, głowa poziomo, otwarty pysk widać. Bieg b: pełny wyprost i oderwanie od ziemi.
- **basilisk** (a 3,8 / b 3,4): do `a` cios 1 `STAB` i śmierć `DEATH_FALL` z `b` (łapa opada na brzuch do ok. 1,9 s). Cios
  ogonem (obie): w chwili trafienia ogon prawie prosty i wycelowany w cel (zgięcie 6–8° na kość, obrót ok. 140–150°, stopy
  razem). `b`: bieg na dwóch nogach wygląda jak sunąca figurka: albo naprawdę biegnie (tylne nogi pracują szeroko, tułów
  pochylony w przód), albo wyrzucić; śmierć `b` = rozjechanie z przechyłem 15–20° i jedną wyciągniętą tylną łapą.
- **salamander** (a 3,8 / b 4,0): do `a` cios 1 z `b` (obrót z płonącym ogonem) i śmierć na pierś z `b`; bieg zostaje z `a`.
  Pazury (obie): łeb patrzy na cel, łapa przed pyskiem (skręt tułowia 0,5 → 0,3). Spoczynek martwy: potrzebne kołysanie końca
  ogona, spojrzenia, uszy. `b`: skok niższy (0,5 → 0,3), śmierć z `a` poprawiona: łapy rozrzucone, ucho położone, ogon w łuku.
- **bogSerpent** (a 4,2 / b 4,0): `hit` prawie niewidoczny: szyja odskakuje 20–25° i wraca z opóźnioną głową. Fala w
  pierścieniu w chodzie +30–40%. Śmierć: załamanie szyi rozłożone na 2–3 kości, głowa leży na boku lub brodzie; `b`: nie
  pyskiem w ziemię. `b`: jeden z ciosów niski i prosty.
- **rotEnt** (a 3,8 / b 3,8): NAJWAŻNIEJSZE: w chwili trafienia (0,55 s po starcie) gałąź ma już być w dole / z przodu, dziś
  dociera 0,2 s później (opóźnienie kończyn `lag`: wyprzedzić je w kluczach albo wyłączyć w ciosach); to samo cios 2 i
  zwarcie ramion w `b`; mocniejszy skręt pnia. `cast`: wstawanie z ziemi 1,0–1,1 s zamiast 0,4 (pień, potem korona). Śmierć b:
  odbicie o połowę mniejsze, dół pnia cały czas na ziemi. Do `a` bieg z `b` (więcej charakteru).
- **frostWyrm** śmierć (4,2): łuk szyi 30–40% niżej, żeby oparła się o zwoje; ostatnie 0,5 s powolne osiadanie.
