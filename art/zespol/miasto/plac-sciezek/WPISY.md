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
