# Wpisy do plików wspólnych (bossy.anim-grimrok v2)

- `docs/DECYZJE.md`: styl Grimroka jest w `Data/GrimrokStyle.luau` (`BossStyles` tylko go wymaga). Broń Grimroka to na
  siatce topór z półksiężycem na KOŃCU drzewca (krawędź tnąca w poprzek czubka), nie tasak z bocznym ostrzem; pozy liczone
  są od zmierzonej broni (`kit.luau`). Ciosy `chop` i `overhead` nie są już klipami mocap (zginały go wpół, a topór
  wchodził w ziemię i nogi), tylko kluczami.
- `docs/SESJE.md`: sekcja sesji: źródła `art/zespol/bossy/anim-grimrok/` (`ruchy.luau` -> `poses.luau` -> `wpisz.py`), film
  na siatce `film.luau` + `klatki.py`, pomiar `pomiar.py`.
- `tools/anim/bossfilm/rigs.luau`, `WEAPONS.grimrok`: `dir = { -0.509, -0.283, -0.813 }`, `length = 2.75` (dziś szacunek
  krzywy o 27 stopni, manekin pokazuje topór za wysoko).
- `Data/BossMotions` / efekty: przy `boulder` głaz powinien do W leżeć na ostrzu topora (lewa dłoń modelu, około 9 studów od
  pięści wzdłuż drzewca) i wylecieć stamtąd; przy `axeThrow` / `axeFan` / `bombs` pociski wychodzą z wolnej (prawej) dłoni.
- Silnik (`Logic/BipedMotion`), nie ruszane: chód ma stopy do 1,2 studa pod ziemią i ślizg kilku studów na kroku;
  `BOSS_IN` 0,1 s wtapia każdy ruch bossa ze straży, dlatego `spawn` zaczyna się ze straży, a nie z powietrza.
