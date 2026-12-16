# Wojownik, drzewko A: węzły `soon` (haki bez kodu, 2026-12-15)

**Wszystkie haki zrobione (2026-12-16): 0 węzłów `soon`.** Strażnik (`drzewka/woj-haki-guardian`), Czempion
(`drzewka/woj-haki-champion`) i Berserker (`drzewka/woj-haki-berserker`) mają odbiorców w kodzie; opis haków w
`HAKI.md`. Plik zostaje jako przepis na przyszłe węzły `soon`.

Węzeł z `soon = true` (`src/shared/Data/Paths/Warrior.luau`) da się kupić, ale nie daje **żadnego** efektu
(`Logic/Paths.activeNodes` go pomija, więc także jego działające części i wada zwornika), a okno pokazuje go jako
nieaktywny z powodem `paths.error.soon` („Wkrótce” / „Coming soon”). Test „every passive hook of a path node has a
receiver in the code” (`tests/paths.spec.luau`) pomija węzły `soon`.

Jak zdjąć `soon`: napisz odbiorcę haka (`WarriorService` / `CombatService` / `Logic/WarriorHooks`, wzór w `HAKI.md`,
stałe w `Data/WarriorRules`), dopisz hak w `tests/SkillModel` (`HOOKS_MODELLED` albo `HOOKS_NONE`), usuń `soon = true`
z węzła i jego wiersz stąd (dziś lista jest pusta). Opisy „Co ma robić” z `WPISY.md` §3 (PROJEKT A). Zamiana na istniejący hak: tylko Zew Krwi
(`furyAnyDamage` → `furyDamage`, jak w `HAKI.md`).

**0 węzłów.**
