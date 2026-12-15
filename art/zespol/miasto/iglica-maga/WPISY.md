# Iglica Maga v2: wpisy dla integracji (dyrektor-tech)

Model: `v02.glb` (Y w górę, 1 jednostka = 1 stud). Środek placu w (0,0) Blendera, **ulica przed schodami na z = 0**,
plac na tarasie na z = 3,9, wysepka pod wieżą i ganek przed portalem na z = 4,5. Front (portal, schody) w Blenderze
leży na -Y; po eksporcie glTF (Blender (x,y,z) → (x, z, -y)) front patrzy na +Z pliku: przy wstawianiu obrócić o 180°
wokół Y, jeśli wejście ma patrzeć na ulicę z rynku.
Obrys ok. 51 (X) × 58 (Y): taras r ≈ 23,3, schody wystają na -Y do y ≈ -30,4, skalny występ z tyłu do y ≈ +27,6.
Najwyższy punkt (kryształ nad kopułą) 74,5 studa nad ulicą; szczelina między blankami korony (38,6) a najniższym
punktem unoszonej góry (47,0): 8,4 studa.

## Nazwy i materiały
Każda siatka ma jeden materiał i nazwę `<grupa>_<materiał>__<MateriałRoblox>` (np. `iglica_base_stone_a__Slate`,
`teren_pave_b__Cobblestone`, `anim_top_glass_warm__Neon`), więc po imporcie każda to jedna MeshPart. Kolor MeshPart =
kolor bazowy materiału z GLB. Grupy (puste węzły) trzymają pivoty. Razem ok. 105 siatek.
Materiały Roblox: Slate (kamień 3 odcienie #8E8C88/#A7A49D/#7B7975, ciemny #5E5C59, fugi #4C4C50, łupek #343B47/
#3D4552/#252A33), Cobblestone (bruk), Rock (skała #5C6168/#4E545B), Grass (mech #3F6136), Wood/WoodPlanks (belki,
drzwi), SmoothPlastic (metal #1E1E22, złoto #C9A050, księgi), Fabric (sztandary #1E2A44), Glass (woda #17585F
przezroczystość 0,3; kryształy #6A78C8/#56619F, przezroczystość ok. 0,2), Neon (okna i latarnie #FFB35C, szkło
portalu #7A6CFF, runy i słup #4FC3FF), ForceField (`fx_beam_beam_haze`, poświata słupa).

## Obiekty (grupy w GLB)
| grupa | co to | ruch (propozycja) | pivot (Blender x,y,z) |
|---|---|---|---|
| `teren` | taras: mur oporowy z bloków, skała z tyłu i skalny występ, schody z policzkami i 2 latarenkami, plac, staw (kształt C), 4 latarnie przy stawie, 5 kryształów | statyczny, kolizja | (0,0,3.3) |
| `iglica_base` | wieża z bloków (cokół, gzymsy, korona z blankami, przypory), portal z łukiem z klińców, drzwi 3,6×6,4, lada kupca | statyczny, kolizja | (0,0,3.3) |
| `fx_beam` | słup światła #4FC3FF (rdzeń r 1,8 + 2 półprzezroczyste powłoki) | puls jasności / Beam, bez kolizji | (0,0,3.3) |
| `anim_top` | unoszona góra: skała z odłamkami, platforma z obmurowaniem, balustrada, bęben z oknami | kołysanie ±0,6 w pionie, okres ok. 6 s | (0,0,49.7) |
| `anim_dome` | kopuła z łupkowych dachówek, szczelina, luneta, iglica, kryształ | obrót wokół pionu (~60 s/obrót), razem z `anim_top` | (0,0,61.7) |
| `anim_ring_1..3` | mosiężne pierścienie sfery armilarnej | obrót w płaszczyźnie pierścienia | (0,0,59.2) |
| `anim_stone_1..6` | kamienie z runami | orbita wokół osi wieży (r 11,8–12,8) + lekkie kołysanie | środek kamienia |
| `anim_shards` | 5 okruchów skały w szczelinie, poza słupem (r 5,2–6,4) | wolny obrót wokół pionu | (0,0,42.3) |
| `anim_lanterns` | 8 ciepłych lampionów na liściach w stawie | kołysanie w pionie ±0,1 | (0,0,3.75) |

Osie obrotu pierścieni bez zmian względem v1 (układ Roblox, Y w górę): `anim_ring_1` (0.083, 0.970, 0.227),
`anim_ring_2` (0.740, 0.616, -0.270), `anim_ring_3` (-0.230, 0.839, 0.494).

## Światła (≤ 6 PointLight, przez LightBudget), ciepłe 255,186,110
1–4. Latarnie przy stawie: (18.9·cos φ, 18.9·sin φ, 10.3) Blender dla φ = -56°, -124°, 28°, 148°; zasięg 20,
   Brightness 2.2.
5. Portal (między dwiema latarenkami): (0, -10.2, 9.0), zasięg 14.
6. Słup światła (0, 0, 39.8): #4FC3FF, zasięg ~22.
Okna bębna, latarenki przy schodach i lampiony w stawie: sam Neon, bez PointLight.

## NPC
- `vendor_mage` za ladą: (3.9, -11.0, 4.5) Blender, twarzą do -Y (do gracza idącego od schodów).

## Kolizja
- Schody: 7 stopni po 0,56 studa (gracz wchodzi bez skoku), szer. 9,2. Wejście na wyspę z placu: stopień 0,6.
- Drzwi są zamknięte (siatka), za nimi lita wieża: wejście do środka tylko jako interakcja/teleport.
