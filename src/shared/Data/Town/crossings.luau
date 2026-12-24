--!strict
-- miasto R24 (2026-12-23, art/zespol/miasto/pola-granice v3): where a path crosses a bound of the fields outside the walls
-- (Data/Farmland "city"; the generated bounds stop short of every road, so these are set by hand): a gate in a hedge, a
-- stile over a wall. City-relative studs, on the bound itself. Logic/FarmBuild cuts FarmBuild.GATE studs out of the hedge
-- for a gate and moves a stile to the middle of the wall's module there. Both sides are free of standing crops for 2.5
-- studs, no hedgerow tree within 5 and no other bound (tests/townfields.spec).

export type Crossing = { kind: string, x: number, z: number } -- "gate" | "stile"

local crossings: { Crossing } = {
	{ kind = "gate", x = 411.4, z = 433.2 }, -- the oats by the end of the Rabbit Postern's path
	{ kind = "gate", x = -451.6, z = 511.5 }, -- the ploughed fields behind the hamlet of the Merchant Road
	{ kind = "gate", x = -480.1, z = 406.6 }, -- the harvested and the ploughed fields by the south-western farm
	{ kind = "stile", x = 305.6, z = 539 }, -- the stubble by the southern farm
	{ kind = "stile", x = -412.9, z = 377 }, -- the wheat by the south-western farm
}

return crossings
