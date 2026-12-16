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
