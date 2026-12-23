# bossy.anim-azgor v1: wpisy do wspólnych plików

Ruchy: `src/shared/Data/AzgorStyle.luau` (styl `azgor`, rejestruje `Data/BossStyles`). Pozy liczy `build.py` z `spec.py`
(gdzie dłonie, dokąd ostrze); zmiana ruchu = zmiana `spec.py`, `python3 art/zespol/bossy/anim-azgor/build.py`, `stylua`.
Filmy: `/mnt/project-files/zespol/bossy/R03-animacje/azgor/`, obecne ruchy w `przed/`.

## 1. Efekty ruchu: `Data/MotionFx`, tabela stylu `azgor` (dziś jej brak)

Do sprawdzenia z efektami `Data/BossMotions` (`impact`), żeby nic nie grało podwójnie:

```lua
azgor = {
	hew = { fx("trail", "weapon", "S0", "F0.2"), fx("slam", "weapon", "W", nil, { size = 0.8 }) },
	rend = { fx("trail", "weapon", "S0", "F0.4") },
	smash = { fx("trail", "weapon", "S0", "W"), fx("slam", "weapon", "W") },
	cleave = { fx("trail", "weapon", "S0", "F0.35", { element = "fire" }) },
	flameWall = { fx("trail", "weapon", "S0", "F0.35", { element = "fire" }) },
	eruption = { fx("slam", "weapon", "W", nil, { size = 0.8 }) },
	volcano = { fx("slam", "front", "W", nil, { size = 1.4 }) },
	magma = { fx("dust", "feet", "W", nil, { size = 1.6 }), fx("slam", "weapon", "W", nil, { size = 1.2 }) },
	fireballs = { fx("charge", "handL", "A0.32", "S0.5", { element = "fire" }), fx("bolt", "handL", "W", nil, { element = "fire" }) },
	meteor = { fx("charge", "handL", "A0.55", "S0.5", { element = "fire" }) },
	inferno = { fx("charge", "chest", "A0.1", "S0.5", { size = 1.4, element = "fire" }) },
	rage = { fx("charge", "chest", "A0.2", "S0.5", { size = 1.2, element = "fire" }), fx("slam", "feet", "F0.62") },
	roar = { fx("screech", "mouth", "W", nil, { size = 1.3 }) },
	death = { fx("dust", "body", "R0.7", nil, { size = 1.8 }) },
},
```

## 2. Broń: `Data/MonsterAssets`

Zmierzone na siatce: broń (drzewce z szerokim ostrzem, nie miecz) w PRAWEJ dłoni, w poprawionym układzie kierunek ostrza
`grip = { 0.811, -0.23, -0.539 }`. Kierunek jest w stylu (`AzgorStyle.grip`), więc wpis w `MonsterAssets` nie jest
potrzebny. `tools/anim/bossfilm/rigs.luau` ma tu oszacowanie `{ 0.93, 0.21, 0.28 }`: znaki y i z są odwrotne.

## 3. Braki w silniku (nie ruszane)

- Chód: palce stopy wchodzą pod ziemię (0,4 do 0,6 studa) przy odbiciu; `heavyStep` pilnuje stawu palców, nie czubka stopy.
- Wejście: przejście 0,1 s (`BOSS_IN`) pokazuje na starcie ułamek postawy stojącej, zanim uklęknie.
- Dłonie nie mają sterowania palcami: szpon w `meteor` i `fireballs` zostaje w kształcie z modelu.
- `tools/anim/film/mobs/sim.luau` nie zna bossów (`Data/Bosses`) ani ich chwil ciosu; filmy zrobiła lokalna kopia.
