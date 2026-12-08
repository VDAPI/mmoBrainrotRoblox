--!strict
-- Walk-in caves (owner 2026-12-08: "the way into a cave without a portal at its mouth, the portal only inside the
-- cave, or stairs down into a cave with a hall and the portal there"): every cave mouth of a region map (Data/Areas
-- caves) opens on a passage into the rock of the free edge (Logic/MapRim) that ends in a hall with the cave's portal.
-- Logic/CaveTunnel turns an entry into the passage and the hall, World/Build.tunnel carves them into the terrain,
-- Logic/WorldGen/Tunnel dresses them by `style`. Keyed by the cave portal's id (Data/Portals: `<map>_<cave>`).
--
--   len    passage length from the mouth to the hall's edge, studs along its axis
--   split  share of `len` that runs straight before the passage bends (default 0.45)
--   turn   degrees the passage bends after that (+ towards the mouth's local +x), 0 straight
--   down   how far the hall's floor lies under the mouth's floor: a ramp, or stairs for the built caves
--   ramp   { from, to } shares of `len` over which the floor goes down (default { 0.32, 0.86 })
--   w, h   the passage's width and height (default 18 and 19: the generators' mouth openings, 17 x 17)
--   hall   the hall's radius and height (default 22 and 28: the painted arch, 21 x 16.5 x 18, with room round it)
--   wall   terrain material of the passage's lining, `floor` of its floor (Enum.Material names)
--   stairs whether the way down is built steps (false: a rough ramp of the floor's material)
--   front  studs into the mouth's frame where the rock over the passage starts (Logic/TunnelCover; default 4, the
--          generic rock mouth's lintel): a region generator's facade sets its own face, so the rock rises behind it

export type Spec = {
	len: number,
	split: number?,
	turn: number?,
	down: number?,
	ramp: { number }?,
	w: number?,
	h: number?,
	hall: number?,
	hallH: number?,
	wall: string,
	floor: string,
	stairs: boolean?,
	front: number?,
	style: string,
}

local T: { [string]: Spec } = {
	-- Whispering Meadows
	-- the Smugglers' Hideout: a dry passage bending away from the light, the smugglers' store in the hall
	meadows_meadows_hideout = { len = 34, turn = -28, down = 3, wall = "Rock", floor = "Ground", style = "hideout" },
	-- the Goblin Warren: an earthen burrow going down under roots, the goblins' den at its end
	meadows_meadows_burrow = {
		len = 36,
		turn = 30,
		down = 6,
		w = 17,
		h = 17,
		wall = "Ground",
		floor = "Mud",
		style = "burrow",
	},
	-- the Moss Cave: behind the curtain of water a damp passage with glowing moss and mushrooms
	meadows_meadows_cave = { len = 40, turn = -22, down = 5, wall = "Slate", floor = "Ground", style = "moss" },

	-- Duskwood
	-- the Wolf Den: a rough rock passage under the dead oak, gnawed bones, the pack's lair in the hall
	duskwood_duskwood_den = {
		len = 34,
		turn = 26,
		down = 3,
		front = 8,
		wall = "Rock",
		floor = "Ground",
		style = "den",
	},
	-- the Cultists' Barrow: stone stairs down under the mound into a pillared burial hall
	duskwood_duskwood_barrow = {
		len = 38,
		down = 11,
		ramp = { 0.28, 0.82 },
		wall = "Slate",
		floor = "Cobblestone",
		stairs = true,
		style = "barrow",
	},
	-- the Crypt of the Forgotten: through the red gate down a long flight of stairs into the crypt's hall
	duskwood_duskwood_cave = {
		len = 44,
		down = 10,
		ramp = { 0.3, 0.84 },
		hall = 24,
		hallH = 30,
		wall = "Rock",
		floor = "Cobblestone",
		stairs = true,
		front = 10,
		style = "crypt",
	},

	-- Ashen Wastes
	-- the Abandoned Mine: a straight timbered adit with rails sloping down to the old working
	ashen_ashen_mine = { len = 42, down = 5, front = 10, wall = "Rock", floor = "Ground", style = "mine" },
	-- the Wyvern Lair: a huge scorched passage bending into the beast's nest
	ashen_ashen_lair = {
		len = 36,
		turn = -24,
		down = 4,
		w = 22,
		h = 22,
		hall = 26,
		hallH = 32,
		front = 11,
		wall = "Basalt",
		floor = "Ground",
		style = "lair",
	},
	-- Deepforge: the dwarven gate opens on dressed stairs down to a forge hall with glowing seams
	ashen_ashen_cave = {
		len = 40,
		down = 8,
		ramp = { 0.3, 0.8 },
		hall = 24,
		hallH = 30,
		wall = "Basalt",
		floor = "Pavement",
		stairs = true,
		front = 10,
		style = "forge",
	},

	-- Frost Peaks
	-- the Ice Grotto: a blue ice tunnel bending into a hall of crystals
	frostpeak_frostpeak_grotto = {
		len = 36,
		turn = 24,
		down = 4,
		front = 10,
		wall = "Glacier",
		floor = "Snow",
		style = "ice",
	},
	-- the Frozen Hold: the gate in the glacier opens on the fortress's stairs down to its frozen hall
	frostpeak_frostpeak_hold = {
		len = 38,
		down = 10,
		ramp = { 0.3, 0.84 },
		wall = "Slate",
		floor = "Cobblestone",
		stairs = true,
		front = 10,
		style = "hold",
	},
	-- the Glacier Heart: the cleft runs on into the glacier and opens into a cyan hall of ice
	frostpeak_frostpeak_cave = {
		len = 42,
		turn = -16,
		down = 5,
		hall = 24,
		hallH = 30,
		front = 10,
		wall = "Glacier",
		floor = "Snow",
		style = "heart",
	},
}

return table.freeze(T)
