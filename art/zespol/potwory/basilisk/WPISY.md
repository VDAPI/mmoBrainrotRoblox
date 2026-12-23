# Bazyliszek: wpisy do plików wspólnych (dla Producenta)

## `src/shared/Data/MotionFx.luau`
Nowy styl nie ma jeszcze efektów (jad przy pluciu, kurz przy upadku). Przed `MotionFx.STYLES`:

```lua
-- The basilisk on its skeleton (Data/MonsterStyles/Basilisk).
local BASILISK: { [string]: { Fx } } = {
	breath = LIZARD.breath,
	spit = { fx("spit", "mouth", "W") },
	spitShot = LIZARD.spitShot,
	heavy = { fx("dust", "front", "W", nil, { size = 0.6 }) },
	crush = LIZARD.crush,
	pounce = LIZARD.pounce,
	deathSprawl = { fx("dust", "body", "F0.46", nil, { size = 0.6 }) },
	deathFall = { fx("dust", "body", "F0.52", nil, { size = 0.6 }) },
}
```

W `STYLES`: `basilisk = freezeAll(BASILISK),` i `basiliskB = freezeAll(BASILISK),`.
Akcji `summon` (była w `lizard`) typ `QuadStyles.Style` nie ma, tak jak u innych czworonogów.
