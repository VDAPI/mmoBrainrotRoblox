--!strict
-- Hand-placed Hall of Fame on the Rynek (S124, DESIGN-17 §5), next to the generated plan (city.luau is generated,
-- do not edit it). `board` = the double notice board, `plinths` = statue plinths in Data/Leaderboards.TOWN.plinths
-- order (left to right as seen from the market); S128 / S130 append arena and tournament plinths. x, z and facing
-- like city.npcs (facing 0 looks north, into the square). tests/town.spec checks open ground, distance and reach.

export type Spot = { x: number, z: number, facing: number }
-- S128: `arena` = the arena Hall of Fame (board + one plinth per arena bracket, Data/Arena).
-- S130: `tourney` = the Champions of Vaelthorn (the Champion's Tournament): board + one statue plinth per arena bracket
-- (the newest champion of the bracket). Both on the Champions' Square north of the Ristalle (2026-12-10).
export type Fame = {
	board: Spot,
	plinths: { Spot },
	arena: { board: Spot, plinths: { Spot } },
	tourney: { board: Spot, plinths: { Spot } },
}

local fame: Fame = {
	-- 2026-12-24: on the south side of the Rynek, in sight of the start, looking north (it stood before the town hall's
	-- new wing)
	board = { x = 140, z = 122, facing = 0 },
	-- two plinths on each side, a step into the square, leaving the view of the board open
	plinths = {
		{ x = 154, z = 112, facing = 0 },
		{ x = 148, z = 112, facing = 0 },
		{ x = 132, z = 112, facing = 0 },
		{ x = 126, z = 112, facing = 0 },
	},
	-- S128 (DESIGN-17 §6) / S130 (§8), moved 2026-12-10 (owner: "squeezed between gardens, ugly"): both halls stand
	-- side by side on the Champions' Square (city.squares placCzempionow) before the Ristalle's north gate, the boards
	-- facing the arena (south). R06: moved with the square's model (Town/models placCzempionow, +68, -50).
	arena = {
		board = { x = 232, z = -292, facing = 180 },
		plinths = {
			{ x = 215.5, z = -286, facing = 195 },
			{ x = 221.5, z = -282, facing = 188 },
			{ x = 242.5, z = -282, facing = 172 },
			{ x = 248.5, z = -286, facing = 165 },
		},
	},
	tourney = {
		board = { x = 274, z = -292, facing = 180 },
		plinths = {
			{ x = 257.5, z = -286, facing = 195 },
			{ x = 263.5, z = -282, facing = 188 },
			{ x = 284.5, z = -282, facing = 172 },
			{ x = 290.5, z = -286, facing = 165 },
		},
	},
}

return fame
