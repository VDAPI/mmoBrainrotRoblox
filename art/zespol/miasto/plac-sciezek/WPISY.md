# miasto.plac-sciezek v1: wpisy do plików wspólnych (do przeniesienia przez dyrektora-tech / integrację)

## Import (Studio)
- `v01.glb`: 21 siatek, każda `<część>__<MateriałRoblox>` (jedna MeshPart, jeden materiał). 19 968 trójkątów.
- Środek placu = początek układu, bruk z = 0 (w Roblox Y = 0). GLB ma Y w górę; Blender -Y (Wielkie Schody) = glTF +Z.
- Postawić na (-160, y 12, -160) wg `docs/zespol/miasto/NPC-MIEJSCA.md` §2 i obrócić tak, żeby wyjścia wskazywały
  miejsca klas: lokalne -Y (Wielkie Schody, posąg Łowczyni) w stronę rynku / bramy na Łąki, +X (Kapłanka) w stronę
  Sanktuarium, +Y (Rycerz) w stronę koszar / Donżonu, -X (Mag) w stronę Iglicy. Ręce posągów wskazują kierunek
  odchylony o ok. 30 st. od osi wyjścia (Łowczyni -62 st., Kapłanka -30, Rycerz 62, Mag 150 w układzie lokalnym).
- `woda__Glass` i `woda_spad__Glass`: Transparency ok. 0.3 (woda) i 0.6 (spadająca kurtyna i strumienie),
  CanCollide wyłączone dla `woda_spad`. Woda w misie: CanCollide wyłączone lub kolizja klockiem dna.
- `okna__Neon` = szybki latarń (#FFB35C). Kolizja: z klocków gry (bruk, murki, schody), nie z siatki.
- Teren modelu sięga r = 52 (trawa, ziemia, skały), poza nim teren gry ma iść tą samą funkcją wysokości:
  północ ok. +4.5 przy murze i dalej w górę, południe -4.5 przy parapecie, ok. -10 u stóp schodów (y lokalne -59),
  wschód/zachód ok. -2.

## Światła (LightBudget: 6 PointLight, kolor 255,186,110)
| # | gdzie (lokalnie x, y, z Blendera) | Brightness / Range |
|---|---|---|
| 1 | korona fontanny (0, 0, 26.5) | 3 / 40 |
| 2 | latarnia przy schodach, lewa (-7.07, -29.0, 6.94) | 2.2 / 20 |
| 3 | latarnia przy schodach, prawa (7.07, -29.0, 6.94) | 2.2 / 20 |
| 4 | latarnia wyjścia wschodniego (29.0, 5.47, 6.94) | 2.2 / 20 |
| 5 | latarnia wyjścia zachodniego (-29.0, -5.47, 6.94) | 2.2 / 20 |
| 6 | latarnia wyjścia północnego (-5.47, 28.2, 6.94) | 2.2 / 20 |
Pozostałe lampy (4 słupki na parapecie i półpiętrze schodów, 4 lampki na narożach cokołu posągów) świecą tylko Neonem.

## city.luau (teren-kompozytor, `miasto.uklad`)
- Działka placu: koło r 30 + schody na południe do r 65, wyjścia E/W/N po 10 studów szerokości (biegi schodów
  do r 35-36). Kupcy klas zostają w swoich miejscach; plac nie ma NPC.
