# jaskinie.krypta v1 (duskwood_cave): wpisy do integracji

## Pliki
- `build.py` (bpy) → 29 GLB `cave_crypt_<co>_01.glb` (i `knight_02`, `mourner_02`); `place.py <view.json>` → `place.json` (161 ustawień);
  `light.json`; `montage.py`. Znak rodu (tarcze, groby, sztandary): korona o trzech zębach nad rombem.
- Skała z zestawu tylko jedna (`cave_rock_boulders_01`, zawalisko przy wejściu), przemalowana polem `paint`.
- `"lod": "fine"` (103 siatki: `floorstrip`, `roundel`, `banner`, `bier`, `candles`): niska grafika ich nie stawia.

## Co zastępuje które buildy (`CaveDress/Crypt`): 2117 → 92 klocki + 499 siatek
| Nowe | Usunąć build (klocki) |
|---|---|
| mourner ×2, loculi, gateway (sala 1) | CryptMourners (14, z gniazdem Kit `landmark:mourner`) |
| column, knight, gallery, rib, oculus, tomb, candles (2) | PillarTorch_* (12), AisleSarcophagus_1–4 (8) |
| canopy, loculi, tomb (3) | FamilyNiches (621), RoyalSarcophagus_*, FamilyCandles (3) |
| nameless (3) | EmptyNiche (13); sekret W22: pusta nisza ze skutą nazwą, na wprost przejścia z Sali Kolumn |
| armory, bier, brazier, banner (4) | DeadBier_1–5 (42), GuardBanner (3), BarracksTorch (3) |
| soulwell, wellarch, mourner_02 (5) | SoulWell (26), WellChains (4), RoomTorch_5 (3) |
| spearhead (5) | grot z brązu z SoulWell (sekret W22), dno studni, [59; 0,3; −297] |
| skullwall, ossarch, chandelier (6) | OssuaryNiches (868), SkullPyramid_1–4 (220), BoneChandelier (61) |
| cortege, gallery, banner, tomb (7) | SpecterGallery (14), NobleStatue_* (8), RoomTorch_7 (3) |
| crownskull, library, mourner_02, knight (8) | GreenBasket_1–4 (8), NecroProp_1–3 (14), SummoningRunes (5) |
| knight ×2, column, gallery, roundel, candles (9) | SealKnights (22), CandlePath (48), MorvaneSeal (2) |

Zostają: OreVeins (50), CryptGate (21, rama wyjścia), SealLintel (21) i brama bossa bez zmian. Zachować „życie” (`mist`, `wisp`, `drips`).

## Teren: `CaveShapes.byMap.duskwood_cave` (zmienione w tej gałęzi)
- Usunięte 12 filarów z terenu Sali Kolumn i cechy `niches` (sale 3, 6): robią to modele. **Do czasu wstawienia modeli Sala Kolumn nie ma filarów**, więc
  scalać razem z modelami. Wyższe stropy sal 2–5, 7, 8. Nowe nisze (apsydy): grób założyciela, kondukt, czaszka; większa apsyda studni.
- **Odświeżyć `tests/fixtures/caveShapes.luau`**: `lune run tools/maps/fixture_caveshapes.luau`. Bez tego pada 1 test („matches the frozen shapes”),
  po przeliczeniu 69/69 (sprawdzone); zmienia się tylko `duskwood_cave`. Potwory, żyły i punkty zostają na miejscach (żyły ±2 st.).

## Światło
`light.json` → preset mapy (`ambient`, `outdoorAmbient`, mgła, atmosfera, `tint`) i kolory terenu Slate, Basalt, Pavement. 22 światła, najwyżej 5 na salę.

## Kolizje
- Pełne (Hull/Box): cokoły i nogi `knight`, `column`, `tomb`, `canopy` (cokół i filary), `cortege` (cokół), `loculi`, `gallery`, `skullwall`, `armory`,
  `crownskull`, `library`, cembrowina `soulwell`, piony `gateway`/`ossarch`/`wellarch` (łuk musi zostać przechodni: nie jeden Hull na całość).
- Bez kolizji: `rib`, `chandelier`, `banner`, `oculus`, `floorstrip`, `roundel` (≤ 0,5 st.), `candles`, `brazier`, `spearhead`, wszystko z Neonu.
- Przezroczystość do ustawienia ręcznie (importer jej nie bierze): `soulwell_veil` 0,8; `oculus_beam` 0,96, obie bez cienia. Tag `glow` dla `soul`, `wisp`,
  `veil`; tag `flag` dla `banner_cloth`. Wir (`soul`, `veil`, `wisp`) może się powoli obracać wokół osi studni.

## Ryzyka
- Podgląd nie rysuje bramy bossa: przedsionek obejrzeć razem z nią (rycerze stoją przy [378; ±30], brama wolna na ±14 st.).
- Żyła żelaza [−61; 11] stoi tuż przed filarem portalu do Ossuarium: widać ją, ale zasłania ornament.
