# Jaskinie R03: Popielne Pustkowia

Obowiązuje `docs/zespol/jaskinie/R01/BRIEF.md` (praca, osie, `place.json`, oddanie; R01 → R03 w ścieżkach kart) i „Lekcje z R01” z
`docs/zespol/jaskinie/R02/BRIEF.md` (symbole, zakotwiczenie, budżet). Tu: lekcje z R02 i temat trzech jaskiń. Obejrzyj karty
`/mnt/project-files/zespol/jaskinie/R01/` i `R02/` (`*_karta.jpg`): właściciel dał R01 komplet setek, a nowe jaskinie mają się od nich różnić.

## Lekcje z R02
- **Budżet od początku**: unikalne trójkąty ≤ 60 tys., żaden model > 9 tys., ustawione ≤ 140 tys., siatek ≤ 450, z tego bez
  `"lod": "fine"` najwyżej ok. 330. Model, który ma `lights`, nie jest `fine`.
- **Widok „wow” widać z progu sali**, nieucięty stropem; główna rzecz stoi na jaśniejszym tle albo w świetle, nie w cieniu.
- Nic nie urywa się w powietrzu: żebra, belki, łańcuchy i korzenie wchodzą co najmniej 3 st. w skałę. Mury i modele przy ścianie nie mogą
  być przebite przez teren (wysuń je albo zmniejsz `wall.amp`). Obejrzyj z boku.
- Poważne fantasy, nie kreskówka: czaszki, twarze i posągi bez równych ząbków, „złych” skośnych oczu i białych świecących masek.
- Postać w kapturze z rękami na piersi = figura święta (nie). Stół z obrusem i księgą = ołtarz (nie). Półksiężyc = symbol religijny (nie).
  Trzy przecięte kreski = runa (nie). Pion + poziom w osi kadru = krzyż: sprawdź główny kadr. Rdzawoczerwony korzeń = mięso (nie).
- Cechy terenu dopisuj **na końcu** listy `features` (numer cechy jest ziarnem szumu, a `Data/Ambience` liczy po kolei).
- Kolizja: w `WPISY.md` podaj dla każdego modelu proste bryły (co jest pełne, co nie) i wolne światło przejść. Podest, po którym się chodzi, musi być pełny.
- Lawa z silnika jaskini (`liquid = "lava"`) i jej światło zostają: modele nie mogą jej zasłonić ani stać w niej bez powodu.

## Opuszczona Kopalnia (`ashen_mine`, poziomy 46–56) → `art/zespol/jaskinie/kopalnia/`, prefiks `cave_mine_`
Kopalnia porzucona w pośpiechu i zajęta przez bandytów z psami. Wielka drewniano-żelazna maszyneria: wieża wyciągowa z kołem i klatką
windy w Hali Windy (widok „wow”, światło dnia z szybu), pompa z miechami i rurami w Obozie, tory na nasypach i estakadach pod stropem, wagoniki,
kruszarka, składy rudy z żyłami mitrylu. Komnata Herszta: biuro sztygara przerobione na siedzibę (mapy, sejf, stół, skrzynie). Psiarnia:
kojce z desek i siatki, legowiska, przebicie do magmy z tyłu. Kolor: szary bazalt i popiół, ciepłe lampy górnicze, żar tylko w głębi.
Ma się wyraźnie różnić od Kryjówki Przemytników (tam mosty linowe i płótno; tu żelazo, nity, koła, tory).

## Leże Wywerny (`ashen_lair`, 56–63) → `art/zespol/jaskinie/leze/`, prefiks `cave_lair_`
Dzikie, naturalne wnętrze wygasłego wulkanu: kolumny bazaltu jak organy, kominy z dymem, gniazda z kości, zwęglonych pni i tarcz. Widok
„wow”: Gniazdo Wywerny, olbrzymi szkielet pradawnego smoka owinięty wokół gniazda ze świecącymi od środka jajami, pod wielkim kominem, z
pierścieniem lawy (jest w terenie). Grzędy: wysokie półki z gniazdami i łuskami, światło z wielkiej dziury. Piaskowe Gniazda: wydmy, żebra w piasku,
piasek sypiący się z dziury. Spiżarnia: zwęglone wozy i szkielety zwierząt (czyste kości, bez mięsa). Kominy: iglice i para. Kolor: czerń i grafit,
piaskowe światło dnia, pomarańczowy żar tylko przy lawie i jajach.

## Kuźnia Głębin (`ashen_cave`, 63–70, przed salą Azgora) → `art/zespol/jaskinie/kuznia/`, prefiks `cave_forge_`
Podziemna kuźnia dawnych olbrzymich kowali: **architektura** z ciosanego bazaltu z mosiężnymi okuciami. Widok „wow”: Wielka Kuźnia, olbrzymi tygiel na
łańcuchach pod kominem i posągi kowali trzymające sklepienie na barkach (atlanci), między nimi paleniska. Odlewnia: forma niedokończonego
golema 25–30 st. leżąca lub stojąca w rusztowaniu. Zbrojownia: rzędy olbrzymich zbroi i tarcz (nie wbite miecze: krzyż). Serce Kuźni: kowadło pierwszego
kowala z gigantycznym młotem opartym o nie (młot głową w dół, żeby nie był krzyżem) i misa metalu. Wytapialnia: przechylony tygiel, z którego
spływa metal do form (lava w terenie). Gardziel: naturalna jaskinia lawy z mostem i łańcuchami. Przedsionek: aleja do bramy bossa,
brama wolna i widoczna, sali bossa nie ruszaj. Kolor: czerń bazaltu, mosiądz, żar; nie wszystko pomarańczowe: chłodne, szare światło w górze sal.
