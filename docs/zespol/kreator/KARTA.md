# Obszar: kreator wyglądu (`kreator`)

Wątek (Producent): „Dopracuj kreator, twarze i fryzury” · start 2026-12-23 · stan: R01 i R02 ocenione na 100 i na main, R03 na stronie odbioru

## Cel
Głowa, twarze, włosy, zarost, malunki i detale na poziomie nowych strojów na smukłym ciele B, a kreator pokazuje je tak,
że chce się wybierać. Zapisane postacie zachowują swoje wybory: te same id, nowe modele.

## Decyzje
- Głowa B zastępuje klocek (właściciel 2026-12-23: „dopracuj wszystkie elementy garderoby + kreatora wyglądu”): rzeźba w
  `tools/postac/glowa/` (pole odległości → siatka), mieści się w obrysie starej głowy 1,2, więc hełmy i kaptury zostają.
- Niewidoczna część Head (hitbox, klatka strojów warstwowych, zaczepy) zostaje; głowa B to siatka na niej.
- Malowanie to półprzezroczysta tekstura nad kolorem części: skóra, oczy i włosy w dowolnym kolorze, bez osobnych obrazów.
- Brwi są modelem w kolorze włosów. Fryzura dzieli się na górę i dół: pod czapką lub hełmem zostaje dół.
- Wspólna czaszka i linia włosów, twarze różnią się szczęką, policzkami, nosem, oczami, ustami i malowaniem.

## Budżety
| Rzecz | Trójkąty | Tekstury |
|---|---|---|
| Głowa z uszami i oczami | ≤ 4500 | twarz 1024, oczy 256 (wspólne) |
| Fryzura | ≤ 4500 (krótka 3500) | pasma 512×1024 + normal, wspólne dla wszystkich |
| Zarost | ≤ 1500 | te same pasma |
| Brwi | ≤ 300 | te same pasma |

## Rzeczy
| Id | Pliki | Ocena | Stan |
|---|---|---|---|
| 8 twarzy, 15 fryzur | `rzezba.py`, `malarz.py`, `twarze.py`, `fryzury/` | R01: 100 | w grze i zaimportowane |
| `kreator.okno` | `UI/Components/LookPicker`, `LookPreview`, `CharacterSelect`, `LookWindow` | R01: 100 | na main (9025dd061), nieobejrzane w Studio |
| 13 zarostów | `zarost/` | R02: 100 | `face_b_beards.glb` na main, czeka na import |
| kozia bródka, broda wzdłuż żuchwy | `zarost/` | R03: – | na stronie |
| 7 ozdób | `detale/` | R03: – | na stronie |
| 9 malunków | `malunki.py`, `art/zespol/kreator/malunki/` | R03: – | na stronie |
| miniatury | `atlas.py`, `art/zespol/kreator/atlas/` | – | 3 arkusze gotowe, do wgrania po R03 |

## Po ocenie R03
1. `eksport.py --only heads,beards` (bez `--skip`; głowy jeszcze raz: UV karku) → `do_importu/` na main, opis w `CO-WGRAC`.
2. Wgranie 9 malunków i 3 arkuszy (konto właściciela, za jego zgodą) → id w `BodyLooks.paints` i `UiArtSheets`.
3. `atlas/LookTiles.luau` → `src/shared/Data/LookTiles.luau`.
