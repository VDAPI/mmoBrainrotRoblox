--!strict
-- Shapes of the open world's tunnel ways (S5, docs/zespol/swiat/PLAN.md §1 passes 2 and 3, §12 "shortcuts are harder"),
-- read by Logic/TunnelWay and carved by World/TunnelWriter. The way itself (its points, from the first region's road
-- to the last one's land) is in Data/WorldWays; this file says which of its points are the two mouths, how high the
-- floor runs under the rock, how wide and tall the passage is, its halls and side shafts, the dressing theme, where
-- the monster groups and the traps stand and which cave's light and sound the dark inside takes (style C: cool dusk
-- in the rock, warm lanterns). World studs (x east, z south, y up). Positions inside are `s`: studs along the way from
-- the first mouth. The balance numbers (levels, group size, respawn, trap damage) are in Config.Tunnels.

-- a pit in a hall's floor, only cut while the hall's `model` stands (its art fills it: without it the floor stays
-- whole): a rectangle on the world's axes, its middle `x`, `z` studs from the hall's, half-sizes `hx`, `hz`, its bottom
-- `depth` studs under the floor
export type Shaft = { x: number, z: number, hx: number, hz: number, depth: number }
-- at a way point (index), radius, floor-to-roof height; `model`: the Blender set (Data/WorldModels, role "hall") that
-- dresses the hall: while it is imported the generated dressing, rails and crystals inside the hall are left out
export type Hall = { at: number, r: number, h: number, model: string?, shafts: { Shaft }? }
-- a side passage `len` studs deep off the left (side -1) or right (+1) of the tunnel, `w` wide and `h` tall; `fallen`:
-- a collapsed shaft (rubble and broken beams fill its far end), else a stash alcove
export type Niche = { s: number, side: number, len: number, w: number, h: number, fallen: boolean }
-- a hidden dock: a pool of `r` studs `depth` under the floor in the hall at way point `hall`, `off` studs to the side
export type Dock = { hall: number, off: number, along: number, r: number, depth: number }
-- a monster group: `s` along the tunnel, `side` studs off the middle, its kinds (the first leads; Config.Tunnels sets
-- the size, levels and respawn); `elite` = one Elite of the first kind; `map`: the map it belongs to (the way's `from`
-- before its switch point, Logic/WorldRegions, `to` after it: tests/tunnelway.spec)
export type Group = { s: number, side: number, kinds: { string }, elite: boolean?, radius: number?, map: string }
-- a trap: "deadfall" (a tripwire lets a net of crates and logs drop) or "rockfall" (a cracked prop gives way)
export type Trap = { s: number, side: number, r: number, kind: string }

export type Tunnel = {
	way: string, -- Data/WorldWays id
	enter: number, -- way point of the first mouth (the passage starts here)
	leave: number, -- way point of the second mouth
	floor: { number }, -- floor y at the way points enter..leave (one per point)
	w: number, -- passage width (studs)
	h: number, -- floor to roof (studs; >= 14 everywhere: tests/tunnelway.spec)
	theme: string, -- "smugglers" | "mine" (Logic/TunnelWay props)
	wall: string, -- terrain material of the rock round the passage
	floorMaterial: string, -- terrain material of the floor
	path: string, -- terrain material of the beaten path from the road to the mouth (and on from the other mouth)
	look: string, -- the cave map whose light, music and ambience the dark inside takes (Data/Maps)
	lanternStep: number, -- studs between the lanterns (alternate walls)
	halls: { Hall },
	niches: { Niche },
	dock: Dock?,
	groups: { Group },
	traps: { Trap },
	-- the signpost at the road where the path leaves it (way point index of the road side)
	sign: number,
}

local T: { [string]: Tunnel } = {
	-- Ścieżka Przemytników (lvl 32): the smugglers' path from the Meadows' north-west corner (mouth at Meadows local
	-- -716, -588, the cliff foot past the farm) under both rims to Duskwood's Troll Swamp (local 812, 862). Half-way
	-- the smugglers' den: hammocks, contraband, the stash and a hidden dock on a black pool; the gang is long gone,
	-- ghouls and the bog's serpents hold it (2026-12-29: werewolves and wraiths while the way opened at 20). Tripwires with deadfalls guard the passage.
	sciezka_przemytnikow = {
		way = "sciezka_przemytnikow",
		enter = 7,
		leave = 18,
		floor = { 14, 13, 12, 10, 9, 10, 11, 12, 12, 13, 13, 13 },
		w = 20,
		h = 18,
		theme = "smugglers",
		wall = "Rock",
		floorMaterial = "Ground",
		path = "Ground",
		look = "meadows_hideout",
		lanternStep = 30,
		halls = { { at = 11, r = 45, h = 40, model = "world_smuggler_den_01" } },
		niches = {
			{ s = 62, side = -1, len = 12, w = 10, h = 14, fallen = false },
			{ s = 478, side = 1, len = 12, w = 10, h = 14, fallen = false },
			{ s = 610, side = -1, len = 14, w = 9, h = 14, fallen = true },
		},
		dock = { hall = 11, off = 31, along = 5, r = 22, depth = 5 },
		groups = {
			{ s = 96, side = 3, kinds = { "ghoul", "ghoul", "bogSerpent" }, map = "meadows" },
			{ s = 196, side = -3, kinds = { "bogSerpent" }, map = "meadows" },
			{ s = 255, side = 6, kinds = { "ghoul" }, elite = true, radius = 4, map = "meadows" },
			{ s = 262, side = -8, kinds = { "bogSerpent", "ghoul" }, radius = 10, map = "meadows" },
			{ s = 420, side = 2, kinds = { "ghoul", "bogSerpent" }, map = "meadows" },
			{ s = 545, side = -2, kinds = { "bogSerpent", "ghoul" }, map = "duskwood" },
			{ s = 640, side = 3, kinds = { "bogSerpent" }, elite = true, radius = 4, map = "duskwood" },
		},
		traps = {
			{ s = 150, side = 0, r = 6, kind = "deadfall" },
			{ s = 345, side = 0, r = 6, kind = "deadfall" },
			{ s = 590, side = 0, r = 6, kind = "deadfall" },
		},
		sign = 1,
	},
	-- Stara Sztolnia (lvl 45): the old adit at the head of the Meadows' former Duskwood pass (the road past the
	-- diggings and the goblin camp ends at it, Meadows local 848, -866), timbered every few studs, rails and ore carts,
	-- collapsed side shafts, a winch hall half-way, out through Ashen's south cliff (local 760, 912) to the dunes. Ash
	-- orcs dig here again; the cracked props drop rock.
	stara_sztolnia = {
		way = "stara_sztolnia",
		enter = 6,
		leave = 12,
		floor = { 16, 15, 13, 13, 13, 12, 12 },
		w = 20,
		h = 18,
		theme = "mine",
		wall = "Slate",
		floorMaterial = "Ground",
		path = "Ground",
		look = "ashen_mine",
		lanternStep = 24,
		halls = {
			{
				at = 9,
				r = 42,
				h = 42,
				model = "world_old_adit_01",
				-- the winding wheel's glowing shaft (the model's front, Blender -Y, is the world's +Z here)
				shafts = {
					{ x = -26.75, z = 0, hx = 10.25, hz = 17, depth = 22 },
					{ x = -23.75, z = -3, hx = 7.25, hz = 25, depth = 22 },
					{ x = -25.5, z = 25, hx = 5.5, hz = 3, depth = 22 },
				},
			},
		},
		niches = {
			{ s = 42, side = 1, len = 14, w = 9, h = 14, fallen = true },
			{ s = 205, side = -1, len = 14, w = 9, h = 14, fallen = true },
			{ s = 268, side = 1, len = 12, w = 9, h = 14, fallen = true },
		},
		dock = nil,
		groups = {
			{ s = 64, side = 3, kinds = { "ashOrc", "ashOrc", "salamander" }, map = "meadows" },
			{ s = 140, side = -6, kinds = { "ashOrc" }, elite = true, radius = 4, map = "meadows" },
			{ s = 150, side = 7, kinds = { "ashOrc", "wasteHyena" }, radius = 10, map = "meadows" },
			{ s = 235, side = -2, kinds = { "salamander", "ashOrc" }, map = "ashen" },
			{ s = 300, side = 2, kinds = { "wasteHyena" }, elite = true, radius = 4, map = "ashen" },
		},
		traps = {
			{ s = 88, side = 0, r = 7, kind = "rockfall" },
			{ s = 202, side = 0, r = 7, kind = "rockfall" },
			{ s = 280, side = 0, r = 7, kind = "rockfall" },
		},
		sign = 1,
	},
}

return table.freeze(T)
