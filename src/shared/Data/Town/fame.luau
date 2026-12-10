--!strict
-- Hand-placed Hall of Fame by the town hall (S124, DESIGN-17 §5), next to the generated plan (city.luau is generated,
-- do not edit it). `board` = the double notice board, `plinths` = statue plinths in Data/Leaderboards.TOWN.plinths
-- order (left to right as seen from the market); S128 / S130 append arena and tournament plinths. x, z and facing
-- like city.npcs (facing 180 looks into the market square). tests/town.spec checks open ground, distance and reach.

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
	-- on the north side of the market, east of the banker (56, -72) and west of the mouth of Ulica Leśna (84, -78)
	board = { x = 72, z = -66, facing = 180 },
	-- two plinths on each side, a step into the square, leaving the view of the board open
	plinths = {
		{ x = 58, z = -56, facing = 180 },
		{ x = 64, z = -56, facing = 180 },
		{ x = 80, z = -56, facing = 180 },
		{ x = 86, z = -56, facing = 180 },
	},
	-- S128 (DESIGN-17 §6) / S130 (§8), moved 2026-12-10 (owner: "squeezed between gardens, ugly"): both halls stand
	-- side by side on the Champions' Square (city.squares placCzempionow) before the Ristalle's north gate, the boards
	-- facing the arena (south). Each hall has its board on a stone dais and four statues in a shallow arc beside the view
	-- of the board (the inner pair 10 studs in front, the outer pair 6, turned 8 / 15 degrees toward the board's axis);
	-- the gap between the halls opens on the north gate (x 184..196).
	arena = {
		board = { x = 164, z = -242, facing = 180 },
		plinths = {
			{ x = 147.5, z = -236, facing = 195 },
			{ x = 153.5, z = -232, facing = 188 },
			{ x = 174.5, z = -232, facing = 172 },
			{ x = 180.5, z = -236, facing = 165 },
		},
	},
	tourney = {
		board = { x = 206, z = -242, facing = 180 },
		plinths = {
			{ x = 189.5, z = -236, facing = 195 },
			{ x = 195.5, z = -232, facing = 188 },
			{ x = 216.5, z = -232, facing = 172 },
			{ x = 222.5, z = -236, facing = 165 },
		},
	},
}

return fame
