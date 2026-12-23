# Obszar: kreator wyglądu (`kreator`)

Wątek (Producent): „Dopracuj kreator, twarze i fryzury” · start 2026-12-23 · stan: runda R01 w pracy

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
| Id | Pliki | Wersja | Ocena | Stan |
|---|---|---|---|---|
| `kreator.glowa` | `rzezba.py`, `malarz.py`, `scena.py` | v1 | – | w pracy |
| `kreator.twarze` | `twarze.py` | v1 | – | w pracy |
| `kreator.<hair_id>` | `fryzury/<id>.py` | v1 | – | w pracy, jeden agent na fryzurę |
| `kreator.<beard_id>` | `zarost/<id>.py` | – | – | po fryzurach |
| `kreator.okno` | `UI/Components/LookPicker`, `LookPreview`, `CharacterSelect` | – | – | po modelach |
