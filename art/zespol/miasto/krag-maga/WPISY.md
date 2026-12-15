# miasto.krag-maga v1: wpisy do plików wspólnych

## KARTA.md (tabela Rzeczy)
| `miasto.krag-maga` | modelarz-blender | `art/zespol/miasto/krag-maga/` | v1 | – | do oceny R03 |

## Import do gry (dla integratora / teren-kompozytora)
- Plik `v01.glb`, 1 jednostka = 1 stud, Y w górę. Schody (przód) = +Z Roblox (−Y w Blenderze). Ulica przed schodami
  y 0, posadzka platformy y 4,0 (+0,12 płyty). Środek kręgu w grze ok. (−270, y 12, −150); obrócić tak, by schody
  patrzyły na ścieżkę od Iglicy (Iglica leży na +X/−Z w grze, ok. 35 studów). Promień całości ok. 12 (murek), z
  terenem 28.
- Grupy: `teren` (zbocze + głazy; wskazówka dla Terrain, można zastąpić Terrainem), `krag` (mur oporowy, posadzka,
  krąg, murek, schody, latarnie, słupy, pulpit, kamienie z runami), `golem_1..3` (statyczne), `anim_orb_1..5` (pivot =
  środek kuli: powolne bujanie ±0,3 studa, 3 s; `anim_orb_4/5` mają mosiężny pierścień, obrót 20°/s).
- Kolizja: posadzka, murek, schody, golemy (pudełko), słupy; kule bez kolizji (`CanCollide=false`).
- Neon kręgu `krag_rune__Neon` = #5E52C8 (przygaszony fiolet), runy `*_rune_glyph__Neon` #6F62E0; ciepłe latarnie
  `*_lantern__Neon` #FFB35C zostają najjaśniejsze.

## PointLight (4, przez LightBudget)
| # | gdzie (Blender x, y, z) | kolor | Range | Brightness |
|---|---|---|---|---|
| 1 | latarnia lewa (−3,5, −9,9, 10,3) | 255,186,110 | 20 | 2,2 |
| 2 | latarnia prawa (3,5, −9,9, 10,3) | 255,186,110 | 20 | 2,2 |
| 3 | latarnia przy pulpicie (obok pulpitu, z ≈ 10,3) | 255,186,110 | 18 | 2,0 |
| 4 | środek kręgu (0, 0, 5,6) | 122,108,255 | 14 | 0,8 |

## Localization (pl / en), gdy miejsce trafi do gry
- `place.krag_maga` = „Krąg Ćwiczebny Iglicy” / „Spire Training Circle”

## SESJE.md
- R03 miasto.krag-maga v1: plac szkoleniowy Maga przy Iglicy (taras na zboczu, krąg runiczny, 3 golemy-kukły, kule-cele,
  pulpit z księgą), 9 888 trójkątów, 4 PointLight. Pliki: `art/zespol/miasto/krag-maga/`.
