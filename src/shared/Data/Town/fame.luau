--!strict
-- Hand-placed Hall of Fame by the town hall (S124, DESIGN-17 §5), next to the generated plan (city.luau is generated,
-- do not edit it). `board` = the double notice board, `plinths` = statue plinths in Data/Leaderboards.TOWN.plinths
-- order (left to right as seen from the market); S128 / S130 append arena and tournament plinths. x, z and facing
-- like city.npcs (facing 180 looks into the market square). tests/town.spec checks open ground, distance and reach.

export type Spot = { x: number, z: number, facing: number }
-- S128: `arena` = the arena Hall of Fame (board + one plinth per arena bracket, Data/Arena).
-- S130: `tourney` = the Champions of Vaelthorn (the Champion's Tournament): board + one statue plinth per arena bracket
-- (the newest champion of the bracket). Both on the Champions' Square north of the Ristalle (2026-12-10).
-- 2026-12-15 plac_czempionow (audit arena_wyglad P7, P8): the Champions' Square as one axis from the Ristalle's north
-- gate: an alley with the eight statues (arena champions west, tournament champions east), the Champions' Fire, and
-- behind it a half-round exedra of four piers (θ = ±90 and ±30 degrees from north, `r` from the fire) with the two
-- boards in its side bays, facing the fire, and a wall with the city's crest and the square's name in the middle bay.
-- `alley` = the paved strip (x half width, z from the gate to the fire's steps); `signs` = fingerposts to the square
-- (x, z, rot: the arm, local +X, points (cos rot, -sin rot), like the street lamps).
export type Square = {
	fire: { x: number, z: number, r: number },
	exedra: { x: number, z: number, r: number },
	alley: { x: number, half: number, z1: number, z2: number },
	signs: { { x: number, z: number, rot: number } },
}
export type Fame = {
	board: Spot,
	plinths: { Spot },
	arena: { board: Spot, plinths: { Spot } },
	tourney: { board: Spot, plinths: { Spot } },
	square: Square,
}

local fame: Fame = {
	-- on the north side of the market, east of the banker (56, -72) and west of the mouth of Ulica Leśna (84, -78)
	board = { x = 72, z = -66, facing = 180 },
	-- two plinths on each side, a step into the square, leaving the view of the board open
	plinths = {
		{ x = 58, z = -56, facing = 180 },
		{ x = 64, z = -56, facing = 180 },
		{ x = 80, z = -56, facing = 180 },
		{ x = 86, z = -56, facing = 180 },
	},
	-- S128 (DESIGN-17 §6) / S130 (§8) on the Champions' Square (city.squares placCzempionow) before the Ristalle's north
	-- gate (2026-12-10). 2026-12-15 plac_czempionow: the boards in the exedra's side bays facing the fire (θ -60 / +60),
	-- the statues along the alley (bracket 1 by the gate), turned 15 degrees from the alley toward the gate
	arena = {
		board = { x = 177.62, z = -249.64, facing = 240 },
		plinths = {
			{ x = 179, z = -221.5, facing = 255 },
			{ x = 179, z = -227.8, facing = 255 },
			{ x = 179, z = -234.1, facing = 255 },
			{ x = 179, z = -240.4, facing = 255 },
		},
	},
	tourney = {
		board = { x = 202.38, z = -249.64, facing = 120 },
		plinths = {
			{ x = 201, z = -221.5, facing = 105 },
			{ x = 201, z = -227.8, facing = 105 },
			{ x = 201, z = -234.1, facing = 105 },
			{ x = 201, z = -240.4, facing = 105 },
		},
	},
	square = {
		fire = { x = 190, z = -242.5, r = 4.6 },
		exedra = { x = 190, z = -242.5, r = 16.5 },
		alley = { x = 190, half = 6, z1 = -218, z2 = -238 },
		signs = {
			{ x = 175, z = -100, rot = 180 }, -- by the arena's exit and the Arena Master, pointing west to the path
			{ x = 122.5, z = -114, rot = 90 }, -- where the path leaves Turniejowa, pointing north
		},
	},
}

return fame
