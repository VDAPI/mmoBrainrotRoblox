--!strict
-- 2026-12-24: which pieces of the seats' two sets (swiat.ozdoby-siedzib) dress which place's bare rims (role "dressing").
-- One entry a place: `set` "wild" or "frost", `pieces`: the piece, the point `at` in world studs of the place's own frame
-- (Blender axes; what world_audit's dumps print) and its `yaw` (0: its front looks to the frame's -Y, counter-clockwise
-- from above). Placing rules: art/zespol/swiat/ozdoby-siedzib/WPISY.md, checked in tests/worldmodels_dressing.spec.

local Types = require("./Types")

export type Dressing = { place: string, set: "wild" | "frost", pieces: { Types.SetPiece } }

local DRESSING: { Dressing } = {
	{
		place = "bandit_camp",
		set = "wild",
		pieces = {
			{ piece = "palisada", at = { -87, -61.3 }, yaw = 100 },
			{ piece = "lup", at = { -25.5, -56.3 }, yaw = 270 },
			{ piece = "stol", at = { 1.7, -3.9 }, yaw = 110 },
			{ piece = "towary", at = { 42.3, 33.7 }, yaw = 335 },
		},
	},
	{
		place = "goblin_camp",
		set = "wild",
		pieces = {
			{ piece = "palisada", at = { -51.3, -37.5 }, yaw = 90 },
			{ piece = "kosci", at = { 12.3, -56.6 }, yaw = 235 },
			{ piece = "stol", at = { -28.4, -8.7 }, yaw = 25 },
			{ piece = "drzewo", at = { 44.4, 2.1 }, yaw = 290 },
		},
	},
	{
		place = "old_quarry",
		set = "wild",
		pieces = {
			{ piece = "lup", at = { -61, -36.4 }, yaw = 65 },
			{ piece = "stol", at = { -15.8, -70.7 }, yaw = 220 },
			{ piece = "kosci", at = { -26.3, -20.2 }, yaw = 345 },
		},
	},
	{
		place = "wolf_den",
		set = "wild",
		pieces = {
			{ piece = "wilk", at = { -31.6, -33.7 }, yaw = 130 },
			{ piece = "kosci", at = { -14.6, -88.3 }, yaw = 155 },
			{ piece = "slup", at = { 24.8, -50.4 }, yaw = 285 },
			{ piece = "drzewo", at = { 22, -30.6 }, yaw = 240 },
		},
	},
	{
		place = "bear_ravine",
		set = "wild",
		pieces = {
			{ piece = "kosci", at = { 6.4, 29.2 }, yaw = 10 },
			{ piece = "runa1", at = { 38.8, -1.9 }, yaw = 260 },
			{ piece = "slup", at = { 28.5, 20.5 }, yaw = 315 },
		},
	},
	{
		place = "toad_mire",
		set = "wild",
		pieces = {
			{ piece = "drzewo", at = { 41.4, -85.4 }, yaw = 150 },
			{ piece = "runa2", at = { 72.8, -35.7 }, yaw = 325 },
			{ piece = "kosci", at = { 66.3, -24.5 }, yaw = 345 },
		},
	},
	{
		place = "heart_tree",
		set = "wild",
		pieces = {
			{ piece = "runa1", at = { 3, -42.4 }, yaw = 30 },
			{ piece = "runa2", at = { 29.1, -48.1 }, yaw = 300 },
			{ piece = "stol", at = { -7.7, -56.3 }, yaw = 85 },
			{ piece = "drzewo", at = { -53.2, -56.6 }, yaw = 110 },
		},
	},
	{
		place = "troll_village",
		set = "wild",
		pieces = {
			{ piece = "runa1", at = { -70.4, -69.8 }, yaw = 100 },
			{ piece = "slup", at = { -37.5, -89.2 }, yaw = 200 },
			{ piece = "palisada", at = { -34.1, -32.6 }, yaw = 340 },
		},
	},
	{
		place = "haunted_ruins",
		set = "wild",
		pieces = {
			{ piece = "drzewo", at = { -71.3, -11.3 }, yaw = 55 },
			{ piece = "runa1", at = { -44.2, 2.2 }, yaw = 10 },
			{ piece = "runa2", at = { 46.6, -63.9 }, yaw = 230 },
			{ piece = "krag", at = { 39.1, -16.4 }, yaw = 330 },
		},
	},
	{
		place = "meadow_farm",
		set = "wild",
		pieces = {
			{ piece = "wozek", at = { 27.6, -35 }, yaw = 270 },
			{ piece = "towary", at = { 20.3, -6.4 }, yaw = 280 },
			{ piece = "stol", at = { 18.5, 60.3 }, yaw = 115 },
		},
	},
	{
		place = "mill_village",
		set = "wild",
		pieces = {
			{ piece = "wozek", at = { 37.2, -30 }, yaw = 285 },
			{ piece = "towary", at = { -9.8, 8.1 }, yaw = 320 },
			{ piece = "stol", at = { -38.1, 0.3 }, yaw = 320 },
		},
	},
	{
		place = "bat_cliffs",
		set = "wild",
		pieces = {
			{ piece = "drzewo", at = { -27.6, -12.9 }, yaw = 65 },
			{ piece = "kosci", at = { 33, -35.1 }, yaw = 255 },
			{ piece = "runa2", at = { -20.4, 14.9 }, yaw = 90 },
		},
	},
	{
		place = "bear_hollow",
		set = "wild",
		pieces = {
			{ piece = "runa1", at = { -34.6, -56 }, yaw = 105 },
			{ piece = "slup", at = { 33, 17.5 }, yaw = 0 },
			{ piece = "kosci", at = { 33, 44.3 }, yaw = 0 },
			{ piece = "drzewo", at = { -38.4, 0 }, yaw = 90 },
		},
	},
	{
		place = "orc_camp",
		set = "wild",
		pieces = {
			{ piece = "kosci", at = { 54.3, -26.6 }, yaw = 220 },
			{ piece = "palisada", at = { 47.1, 28.2 }, yaw = 340 },
			{ piece = "stol", at = { -10.7, -2.4 }, yaw = 25 },
		},
	},
	{
		place = "dead_oasis",
		set = "wild",
		pieces = {
			{ piece = "bazalt", at = { -7, 52.6 }, yaw = 135 },
			{ piece = "runa2", at = { -22.3, -59.4 }, yaw = 105 },
			{ piece = "wywerna", at = { 52.2, 70.5 }, yaw = 265 },
		},
	},
	{
		place = "desert_tombs",
		set = "wild",
		pieces = {
			{ piece = "wywerna", at = { 105.4, -30 }, yaw = 270 },
			{ piece = "kosci", at = { 78.1, -64.8 }, yaw = 195 },
			{ piece = "runa2", at = { 53.1, -2.8 }, yaw = 30 },
		},
	},
	{
		place = "lava_forge",
		set = "wild",
		pieces = {
			{ piece = "zarnik", at = { 55.7, -53.4 }, yaw = 255 },
			{ piece = "zarzewie", at = { 66, -75.8 }, yaw = 230 },
			{ piece = "bazalt", at = { 29.7, -2.1 }, yaw = 295 },
		},
	},
	{
		place = "scorpion_nests",
		set = "wild",
		pieces = {
			{ piece = "kosci", at = { 41.4, 9.5 }, yaw = 335 },
			{ piece = "wywerna", at = { -46.8, -27.4 }, yaw = 65 },
			{ piece = "bazalt", at = { 52.7, -34 }, yaw = 230 },
		},
	},
	{
		place = "basilisk_lair",
		set = "wild",
		pieces = {
			{ piece = "gniazdo", at = { -30.3, -14.3 }, yaw = 75 },
			{ piece = "bazalt", at = { 34.5, -19.4 }, yaw = 275 },
			{ piece = "kosci", at = { 34, -79.6 }, yaw = 250 },
		},
	},
	{
		place = "salamander_springs",
		set = "wild",
		pieces = {
			{ piece = "zarzewie", at = { -50.4, -64.2 }, yaw = 155 },
			{ piece = "gniazdo", at = { 43.2, -58.4 }, yaw = 240 },
			{ piece = "kosci", at = { -34.3, -71.5 }, yaw = 135 },
		},
	},
	{
		place = "dragon_temple",
		set = "frost",
		pieces = {
			{ piece = "zebra", at = { -67.6, -67.4 }, yaw = 45 },
			{ piece = "misa", at = { -44.6, -122.3 }, yaw = 175 },
			{ piece = "gniazdo", at = { 67.2, -67.8 }, yaw = 315 },
			{ piece = "kolumna", at = { 42, -56.5 }, yaw = 0 },
			{ piece = "oreze", at = { 33.3, -125.3 }, yaw = 165 },
		},
	},
	{
		place = "trapper_camp",
		set = "frost",
		pieces = {
			{ piece = "stojak", at = { 0, 9.7 }, yaw = 0 },
			{ piece = "sople", at = { -22.9, 3.2 }, yaw = 60 },
			{ piece = "drogowskaz", at = { 32.6, -15.8 }, yaw = 260 },
		},
	},
	{
		place = "yeti_caves",
		set = "frost",
		pieces = {
			{ piece = "sople", at = { -20.4, -75.9 }, yaw = 215 },
			{ piece = "drogowskaz", at = { 28.6, -68.2 }, yaw = 225 },
			{ piece = "oreze", at = { -47, -85.3 }, yaw = 160 },
		},
	},
	{
		place = "ice_wolf_valley",
		set = "frost",
		pieces = {
			{ piece = "stojak", at = { -64.1, -35.3 }, yaw = 70 },
			{ piece = "sople", at = { -18.5, -77.9 }, yaw = 210 },
			{ piece = "drogowskaz", at = { 34.6, -61.3 }, yaw = 245 },
		},
	},
	{
		place = "crystal_heart",
		set = "frost",
		pieces = {
			{ piece = "sople", at = { -30.8, -81.9 }, yaw = 175 },
			{ piece = "rycerz1", at = { -53, -42.2 }, yaw = 70 },
			{ piece = "oreze", at = { 43.9, -60.5 }, yaw = 245 },
		},
	},
	{
		place = "giants_hold",
		set = "frost",
		pieces = {
			{ piece = "dlon", at = { -42.8, -81.6 }, yaw = 110 },
			{ piece = "palenisko", at = { 42.8, -85.9 }, yaw = 245 },
			{ piece = "kolumna", at = { -41.5, -42 }, yaw = 60 },
		},
	},
	{
		place = "smuggler_wreck",
		set = "wild",
		pieces = {
			{ piece = "lodz", at = { -33.1, -66.4 }, yaw = 160 },
			{ piece = "muszla", at = { -43.2, -14.3 }, yaw = 45 },
			{ piece = "lup", at = { 75.6, -56.2 }, yaw = 235 },
		},
	},
	{
		place = "cape_lighthouse",
		set = "wild",
		pieces = {
			{ piece = "lup", at = { 19, 5 }, yaw = 309 },
			{ piece = "muszla", at = { 16.2, -13.5 }, yaw = 40 },
			{ piece = "lodz", at = { -28.8, -41.9 }, yaw = 110 },
		},
	},
	{
		place = "fieldwatch_kupiecka", -- the meadow beyond the Merchant Gate (Data/Town/merchantMeadow)
		set = "wild",
		pieces = {
			{ piece = "studnia", at = { -45.4, -23.8 }, yaw = 112 },
			{ piece = "towary", at = { 33.7, 26.2 }, yaw = 300 },
			{ piece = "wozek", at = { 28.2, 39.4 }, yaw = 297 },
		},
	},
}

return table.freeze(DRESSING)
