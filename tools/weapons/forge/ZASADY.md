# Kuźnia broni: jak zrobić motyw

Jeden motyw = `motywy/mNNN.py` = 24 rzeczy trzymane w ręku na jednym progu przedmiotów (NNN). Wzór: `motywy/m025.py`. Klocki: `geo.py`,
malowanie: `mats.py`, ozdoby rzadkości: `ozdoby.py`, budowa: `build.py`. Każdy plik ma opis na początku i przy funkcjach.

## Wygląd
- Wzorem jest ikona przedmiotu (arkusz 4×6 w kolejności `TYPES`): ten sam pomysł, kształt i barwy. Model czyta się z 35 studów, więc
  najpierw sylwetka, potem duże plamy barw, na końcu drobiazgi. Ciemne partie mają być ciemne jak na ikonie, metal z jasną krawędzią.
- Motyw ma się różnić od sąsiednich **kształtem**, nie tylko barwą. W motywie też: trzy łuki to trzy różne łuki, trzy laski, dwie kusze.
  Tarcza ma własny obrys (nie zawsze koło).
- Zwykły przedmiot jest czysty i porządny; bogactwo dokładają ozdoby, więc nie zużywaj na nim wszystkiego.
- Bez krwi, wnętrzności i realistycznych trupów; czaszki najwyżej stylizowane.

## Wymiary i chwyt (pilnuje ich build.py i gra)
- Układ: +Y do czubka, +X ostrze / lico tarczy / grzbiet łuku / góra kuszy / zamek księgi, początek układu w dłoni (rzeczy do drugiej ręki: środek).
- Długości i udziały chwytu: `SIZE` w build.py. Najwyżej 4500 trójkątów, zwykle 900–2500.
- Chwyt prosty, równoległy do Y, okrągły, średnica 0,18–0,22. Czysty po 0,25 w obie strony od dłoni (laski 0,5, włócznia 0,3).
- Druga dłoń: sword2h ok. 0,5 nad chwytem, axe2h, hammer2h i spear2h ok. 0,8 nad chwytem; tam drzewce gładkie i proste.
- Łuk: majdan prosty przez 0,5, cięciwa w płaszczyźnie XY. Tarcza: tył (−X) płaski, bez uchwytów. Kołczan: bez wystających pasków na ±X.
- Księga, kula i relikwia stoją na pięści.

## Ozdoby
Motyw podaje `MOTIF` (`spur` = kolec 1 stud wzdłuż +Y zagięty ku +X, `noble` = ten sam lub bogatszy w szlachetnym materiale; `trim`, `gem`, `glow`,
`cloth`; części robione „na 1 stud” i pomniejszane psują gęstość tekstury, więc zmniejsz też ich UV) i `SPOTS` (gdzie zaczyna się głowica, promień drzewca, stacje głowni, ramię łuku...). `spur` i `noble` to dziesiątki kopii: najwyżej ok. 60
trójkątów każdy. Każdy motyw ma **inny** kolec: pazur, cierń, pióro, płomień, lód, skrzydło nietoperza. Glow ma być jasny i czytelny.

## Praca
1. `python3 tools/weapons/forge/build.py mNNN --out /tmp/wNNN --only sword1h,saber1h` = szybki szkic (`_szkic*.jpg`); `--rare --only a,b,c,d` = pięć rzadkości.
2. Obejrzyj szkic obok ikony, popraw, dopiero potem następne.
3. `--check` (kilkanaście sekund, bez obrazów) liczy wymiary i szuka ścian wywróconych na lewą stronę (Roblox rysuje je jako dziury) i kopii bez
   oryginału. Puszczaj go po każdej większej zmianie. Własna funkcja `warp`, która odbija kształt, potrzebuje na końcu `.flip()`.
4. Na końcu całość bez `--only`: ma wypisać `0 problems`; obejrzyj `_plansza.jpg`.
`move`, `turn` i `scale` zmieniają bryłę **w miejscu**: w `join(x.move(0, 0, D), x.copy().turn(y=180))` kopia jest już przesunięta, więc drugi
`move` ustawi ją dwa razy za daleko (tak odstawały tylne okładki ksiąg). Szkice nie używają atlasu: smugi tekstury widać dopiero na `_plansza.jpg`.
Cień w teksturze bierze się z **pierwszej** kopii części: gdy pierwsze pióro lub kosmyk leży w pęku, wszystkie wychodzą szare. Pierwszą daj tam,
gdzie nic jej nie zasłania. Szkice po ponad 3 rzeczy nadpisują `_szkic.jpg`: partie do osobnych folderów. Naraz najwyżej 3–4 budowy (pamięć).
Powtarzane drobiazgi (pazury, chwyty, głowice) rób funkcjami z `@shared`, bo zajmują wtedy miejsce na teksturze tylko raz.

## Bossowie i Łąki
- `boss_<boss>.py`: `IDS` = funkcja -> id przedmiotu, `BASE` = jej typ, gdy nazwa jest inna.
- `lNNN.py`: tylko `MATS` i `MOTIF`; bryły zastępcze i `SPOTS` robi `laki.py` z obrysów w `dane_laki.txt`. Szare bryły na planszach to nie są modele z gry: patrz, czy ozdoby leżą na nich, a wygląd sprawdzaj w grze.
- Odłamki stoją na broni (`Kit.grown`), nic nie wisi w powietrzu obok niej.
