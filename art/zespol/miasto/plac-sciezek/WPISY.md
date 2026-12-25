# miasto.plac-sciezek v6 (R34): wpisy do integracji

- `v06.glb`: 25 siatek (te same nazwy), 24 633 trójkąty (v05: 24 557, +0,3%; limit +5%).
- Pudło: min (-52, -65, -13), max (52, 52, 45.22); było max z 29.88 (x1,51). Oś i początek bez zmian.
- Basen, bruk, schody, skarpy, lampy, ławki: trójkąt w trójkąt jak v05 (`check_v06.py`, tolerancja 0.01).

| Wymiar (z nad posadzką) | v05 | v06 |
|---|---|---|
| wierzch cokołu = stopy figur | 10.13 | 15.6 |
| wysokość figury (moduł H) | 14 | 21 (x1,5) |
| głowy / czubek kostura | ok. 24 / 29.88 | ok. 36 / 45.22 |
| oś figury od środka | 4.7 | 6.1 |
| trzon cokołu (r do ściany) | 5.45 | 6.1 |
| gzyms (r do ściany) | 7.05 | 9.75 do wyjść, 8.75 na przekątnych, na z 14.8–15.3 (nad górną misą) |
| słup pod górną misą | r 2.8 | r 3.8; misa bez zmian (r 7.7), woda basenu odsłonięta od 7.7 do 9.75 |
| dzbany | r 6.45, z 6.1 | r 6.7, z 6.15; woda spada w to samo miejsce (r 9.2) |

- **Misy ognia (4):** środek (±7.07, ±7.07), stopa z 15.0, rant 16.7, płomień do 19.8, o 20% większe. Sięgają r 11.5,
  czyli 0.2 nad obrzeże basenu, na wysokości 15 (nie zahaczają gracza).
- **Światła (7, kolor 255,186,110):** dwa przy południowych misach: (-9.62, -9.62, 20.0) i (9.62, -9.62, 20.0),
  Brightness 1.8, Range 32 (było (±8.31, -8.31, 15), 1.3 / 22; Range większy, bo do twarzy jest ok. 17 studów).
  Pięć bez zmian: (-7.07, -29.0, 6.94), (7.07, -29.0, 6.94), (28.6, 7.0, 2.61), (-28.6, -7.0, 2.61), (-5.47, 28.2, 6.94).
  Północne misy świecą tylko Neonem. Brightness to propozycja: rendery mają moc dobraną do Cycles.
- `posag__Slate`: #C0BCB2 (było #B7B2A6), 15% jaśniej niż najjaśniejszy kamień muru `kamien_jasny` #A7A49D.
- Płaszcze owinięte wokół ciał, szaty węższe o ok. 6%: przy rozstawie 6.1 figury, broń i misy nie przecinają się
  nawzajem (`check_v06.py`). Postawy bez zmian.
- Kod: `city_pathsquare_01`: `glb` v06.glb, etykieta v6, `lights` jak wyżej, siatka wysokości i kolizje środka do przeliczenia.
- Rendery (Cycles, 1120x630, 16 próbek): 1 z placu, 2 z ulicy, 95 studów od pomnika, oczy 6. Mury tarasu i ulica to atrapa sceny.

---

# miasto.plac-sciezek v5 (R30 A): wpisy do integracji

- `v05.glb`: 25 siatek (te same nazwy i kolory co v04), 24 557 trójkątów (v04: 22 529, +9,0%; limit +10%).
- Pudło: min (-52, -65, -13), max (52, 52, 29.88); było max z 27.25. Obrys, posadzka, schody, wejścia, lampy, ławki bez zmian.

| Wymiar (z nad posadzką) | v04 | v05 |
|---|---|---|
| wierzch cokołu = stopy posągów | 7.5 | 10.13 (+35%) |
| posągi (ten sam rozmiar 14; czubek kostura) | do 27.25 | do 29.88 (+2.63) |
| cokół | romb, naroże r 7.3 | ośmiokąt (ściany do wyjść i na przekątne): stopnie do z 5.16 i 5.78 (r do ściany 6.5 i 6.12), trzon 5.45, gzyms z 8.9–9.9 (r 7.05) |
| dzbany | z 6.75, r 7.05 | z 6.1, r 6.45 (leżą na górnym stopniu); woda spada w to samo miejsce, r 9.2 |
| próg u stóp schodów (y -58.6..-65) | wierzch -10.0, szer. 14 + krawężniki do -9.82 | wierzch -10.3 na całej szer. 15.4, bez krawężników; kamienny brzeg do z -13 |

- Nowe z posągów: `PED_TOP` = 10.13. Małe kubki z Neonem między posągami usunięte. Na trzonie godła klas (`zloto`).
- **Misy ognia (4):** na wspornikach na przekątnych, środek (±6.05, ±6.05), stopa z 9.75, rant 11.17, płomień do ok. 13.5.
  Okucie w `metal__SmoothPlastic` (#1E1E22), płomień w `okna__Neon` (#FFB35C).
- **Światło nr 1 (0, 0, 17) usunąć: paliło tylko plecy.** Zamiast niego cztery, z przodu i z boku twarzy:
  (±8.31, ±8.31, 16.5), Brightness 1.3, Range 22, kolor 255,186,110. Razem 9 świateł zamiast 6. Gdy to za dużo, zostawić
  tylko dwa południowe (y = -8.31): oświetlają widok ze schodów i z ulicy, razem 7. Pozostałe 5 świateł bez zmian.
- Próg: gra ma tam teren na -10.4 (`plac_ground`, y < -60) i dolne miasto na -10.0. Próg wystaje 0.1 nad -10.4; gdyby teren
  podnieść do -10.0, zakryje go trawa. Podstopień pod ostatnim stopniem ma 0.3 (inne 0.5).
- Kod: `city_pathsquare_01`: `glb` v05.glb, etykieta v5, `lights` jak wyżej, siatka wysokości i kolizje do przeliczenia.
- Rendery: 1 z ulicy (34 studów od schodów, oczy 6), 2 z półpiętra, 3 z góry, 4 posągi i misy, 5 próg. Mury tarasu i ulica na nich
  to atrapa sceny, nie część GLB. Moc świateł mis i Neonu na renderach jest dobrana do Cycles.

---

# miasto.plac-sciezek v4 (R25, poprawki po ocenie v3): wpisy do integracji

- `v04.glb`: 25 siatek (v03: 25), 22 529 trójkątów (v03: 22 461; limit 22 540). Nazwa siatki = nazwa obiektu.
- Pudło bez zmian: min (-52, -65, -13), max (52, 52, 27.25). Oś, posadzka, schody, lampy, ławki bez zmian.

| Część | Kolor | Zmiana |
|---|---|---|
| `patyna__Slate` | #6F9180 | NOWA NAZWA: było `patyna__CorrodedMetal` (w Roblox rudy); doszły buty łowczyni |
| `sciezka_zielona__Slate` | #5A7568 | było #5F7E58; na placu drobna kostka zamiast dużych płyt |

- **Światło nr 1: (0, 0, 17), Brightness 1.2, Range 24** (było (0, 0, 10.5), 2). W Roblox Y = 17 nad posadzką. Pozostałe 5 bez zmian.
  Jest 2.5 studa od płaszczy: gdyby w grze je przepalało, zejść do 0.8 (na renderze moc jest obniżona, nie przeliczona).
- Schody: tarcza `fuga` wystawała łukiem na pierwszy stopień (ciemny pas); ucięta prosto pod progiem (S, E, W). Ten sam
  pas przy krawędzi półpiętra zamyka podstopnica `kamien`. Siatkę kolizji i wysokości przeliczyć.
- Dojścia i półpiętro: fuga 0.07, podłoże 0.10 pod wierzchem płyt.
- Rycerz: miecz uniesiony ukosem w prawej ręce, okrągła gałka zamiast jelca, tarcza po drugiej stronie niż w v3.
  Kapłanka: kadzielnica o 35% większa, na wyciągniętym ramieniu.

---

# miasto.plac-sciezek v3 (R25): wpisy do integracji

- `v03.glb`: 25 siatek (v02: 22), 22 461 trójkątów (v02: 19 604, +14,6%; limit +15%). Nazwa siatki = nazwa obiektu.
- Pudło (Blender, x prawo / y tył / z góra): min (-52, -65, -13), max (52, 52, 27.25). Było max z 20.12: wyższe są tylko
  figury (14 zamiast 10 studów, kula kostura na 27). Oś, poziom posadzki (z = 0), lampy, ławki i drzewa bez zmian.

## Części
| Część | Kolor | Uwaga |
|---|---|---|
| `posag__Slate` | #B7B2A6 | NOWA: ciała figur |
| `sciezka_czerwona__Slate` | #8F5A53 | NOWA: ramię rycerza (N) |
| `sciezka_blekitna__Slate` | #58718F | NOWA: ramię maga (W) |
| `sciezka_zielona__Slate` | #5F7E58 | NOWA: ramię łowczyni (S) |
| `sciezka_zlota__Slate` | #A88E55 | NOWA: ramię kapłanki (E) |
| `braz__Metal` | #B08D55 | było #8C7550; teraz broń, hełm, pasy, dzbany |
| `patyna__CorrodedMetal` | #6F9180 | było #4F6B5A; teraz całe płaszcze i kaptury |
| `fuga__Slate` | #3F3D3A | było #45433F; pełna tarcza r 30.25, z -0.08..-1.5 |
| `braz_ciemny__Metal`, `deski__WoodPlanks` | - | USUNIĘTE (deski drogowskazu są w `drewno__Wood`) |

`okna__Neon` ma dodatkowo kulę kostura i żar kadzielnicy.

## Kod (tools/kit/town_models.py)
- Spec `city_pathsquare_01`: `glb` v03.glb, etykieta v3. `hide` bez zmian: pas ziemi r 30..52 jest nadal w `skala`.
- `FLIP_TILES`: v03 nie potrzebuje odwracania (płyty mają normalną w górę); `flip_lone_tiles` niczego w nim nie rusza.
- `cut` bez zmian: podłoża dojść mają podział na 38.9 (wschód) i 38.4 (północ), więc cięcie nie otwiera bryły.
- Siatka wysokości i kolizje do przeliczenia. Wschodnie i zachodnie dojście jest teraz poziome w poprzek i dochodzi do
  poziomu górnego miasta (-0.5, `PLAC_SITE`); krawężnik od strony zbocza rośnie do 1.8.
- Światła (6) bez zmian. Propozycja: światło nr 1 z (0, 0, 10.5) na (0, 0, 17): dziś pali tylko plecy płaszczy.
- Godła w posadzce i na drogowskazie: rycerz ma tarczę (dawny miecz z jelcem czytał się jak krzyż), mag gwiazdę ośmioramienną.

---

# miasto.plac-sciezek v2: wpisy do plików wspólnych (do przeniesienia przez dyrektora-tech / integrację)

## Import (Studio)
- `v02.glb`: 22 siatki, każda `<część>__<MateriałRoblox>` (jedna MeshPart, jeden materiał). 19 604 trójkąty.
  Brąz w dwóch odcieniach: `braz__Metal` (#8C7550), `braz_ciemny__Metal` (#5A4A35), `patyna__CorrodedMetal` (#4F6B5A).
- Środek placu = początek układu, bruk z = 0 (w Roblox Y = 0). GLB ma Y w górę; Blender -Y (Wielkie Schody) = glTF +Z.
- Postawić na (-160, y 12, -160) wg `docs/zespol/miasto/NPC-MIEJSCA.md` §2 i obrócić tak, żeby wyjścia wskazywały
  miejsca klas: lokalne -Y (Wielkie Schody, posąg Łowczyni) w stronę rynku / bramy na Łąki, +X (Kapłanka) w stronę
  Sanktuarium, +Y (Rycerz) w stronę koszar / Donżonu, -X (Mag) w stronę Iglicy. Ręce posągów wskazują kierunek
  odchylony o ok. 12 st. od osi wyjścia (Łowczyni -78 st., Kapłanka -12, Rycerz 78, Mag 168 w układzie lokalnym).
- `woda__Glass` i `woda_spad__Glass`: Transparency ok. 0.3 (woda) i 0.6 (strumienie),
  CanCollide wyłączone dla `woda_spad` (4 łuki wody z dzbanów u stóp posągów + rozbryzgi). Woda w misie: CanCollide wyłączone lub kolizja klockiem dna.
- `okna__Neon` = szybki latarń (#FFB35C). Kolizja: z klocków gry (bruk, murki, schody), nie z siatki.
- Teren modelu sięga r = 52 (trawa, ziemia, skały), poza nim teren gry ma iść tą samą funkcją wysokości:
  północ ok. +4.5 przy murze i dalej w górę, południe -4.5 przy parapecie, ok. -10 u stóp schodów (y lokalne -59),
  wschód/zachód ok. -2.

## Światła (LightBudget: 6 PointLight, kolor 255,186,110)
| # | gdzie (lokalnie x, y, z Blendera) | Brightness / Range |
|---|---|---|
| 1 | nad wodą fontanny, między plecami posągów (0, 0, 10.5) | 2 / 24 |
| 2 | latarnia przy schodach, lewa (-7.07, -29.0, 6.94) | 2.2 / 20 |
| 3 | latarnia przy schodach, prawa (7.07, -29.0, 6.94) | 2.2 / 20 |
| 4 | słupek z lampą przy wyjściu wschodnim (28.6, 7.0, 2.61) | 1.6 / 16 |
| 5 | słupek z lampą przy wyjściu zachodnim (-28.6, -7.0, 2.61) | 1.6 / 16 |
| 6 | latarnia wyjścia północnego (-5.47, 28.2, 6.94) | 2.2 / 20 |
Pozostałe lampy (4 słupki na parapecie i półpiętrze schodów, 4 kamienne kubki z Neonem na cokole między posągami)
świecą tylko Neonem. v2: bez słupa z latarnią i złotego pierścienia w środku fontanny.

## city.luau (teren-kompozytor, `miasto.uklad`)
- Działka placu: koło r 30 + schody na południe do r 65, wyjścia E/W/N po 10 studów szerokości (biegi schodów
  do r 35-36). Kupcy klas zostają w swoich miejscach; plac nie ma NPC.

Po krytyku (v05, 4,2): płomienie mis do ok. 12,6 (nie zlewają się z kosturem), wsporniki 1,0 zamiast 1,35, światła mis z 15; w grze tylko dwa południowe.
