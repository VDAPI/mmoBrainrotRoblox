--!strict
-- Shape of the Whispering Meadows terrain (S26), read by the pure height function Logic/MeadowsTerrain. Roads,
-- lakes, streams and building sites come from Data/Areas/meadows (one source with the monster areas and the map);
-- this file holds everything that only shapes the ground. Map-relative studs, y = 0 is the old flat ground.
--
-- Layers (in order): rolling ground (two noise octaves, amplitude per zone) + hills (soft ellipses) + the eastern
-- highland -> Bear Ravine (carved gorge with a bowl and the waterfall) -> Old Quarry (three terraces) -> marsh ->
-- flats (buildings, portals, cave mouths, NPC spots) -> roads (smoothed profile) -> ramps (paths with their own
-- height) -> lakes -> streams (water level falling along the stream).

local Areas = require("../Areas/meadows")
local WorldWays = require("../WorldWays")

export type Zone = { rect: { number }, blend: number, amp: number }
export type Hill = { x: number, z: number, rx: number, rz: number, rot: number, h: number, flat: number }
export type RavinePoint = { x: number, z: number, half: number, floor: number }
export type Flat = { x: number, z: number, r: number, blend: number, y: number? }
-- Ramp point: { x, z, y? } (y = nil: the ground height there before the ramp).
export type Ramp = { w: number, pts: { { number } } }
export type Theme = { rect: { number }, theme: string }
-- A painted circle, or with `x2`, `z2` a band `r` either side of the line from (x, z) to (x2, z2) with round ends.
export type Patch = { x: number, z: number, r: number, material: string, x2: number?, z2: number? }
export type Crossing = { x: number, z: number, kind: "stone" | "wood" | "ford" }
-- Quarry profile breakpoint: normalised radius e and terrace height y (nil = the ground around the pit).
export type Level = { e: number, y: number? }
-- R13: the old quarry's rim (Data/WorldModels old_quarry): at the map angle `a` (degrees, 0 = +x, 90 = +z) the ground
-- at the pit's edge (e = 1) is at `y`, stays there `hold` (in e, default 0) further out and eases back into the ground
-- around over `fade` (in e) past that.
export type RimPoint = { a: number, y: number, fade: number, hold: number? }

local sites = assert(Areas.sites, "meadows sites")

local function site(name: string, r: number, blend: number, y: number?): Flat
	local s = sites[name]
	return { x = s.x, z = s.z, r = r, blend = blend, y = y }
end

local flats: { Flat } = {
	{ x = -890, z = 0, r = 18, blend = 24 }, -- city portal (end of the canyon, rim below)
	{ x = 842, z = -842, r = 18, blend = 24 }, -- Duskwood portal (top of the pass)
	{ x = 60, z = 735, r = 24, blend = 22 }, -- Smugglers' Hideout
	{ x = 420, z = -745, r = 24, blend = 22 }, -- Goblin Warren
	-- Mosshollow Cave (W31, Studio: the bowl's wall stood up to 10 studs in front of the dark hole, a beige slope behind
	-- the veil): level ground from the arch to past the hole, inside the mouth's slabs (Data/CaveMouth)
	{ x = 745, z = 330, r = 16, blend = 8 },
	{ x = -700, z = 30, r = 10, blend = 12 }, -- respawn points
	{ x = -60, z = -250, r = 10, blend = 12 },
	{ x = 120, z = 300, r = 10, blend = 12 }, -- (R13: in the merchants' waystation's yard, its flat below)
	{ x = 395, z = -150, r = 10, blend = 12 },
	site("gate", 14, 16),
	site("shrine", 13, 22),
	site("farm", 66, 24), -- R13: under the whole meadow farm model (Data/WorldModels meadow_farm: fields, orchard)
	site("fisher", 16, 18, 1.2),
	site("woodcutter", 22, 22),
	site("ruins", 18, 18),
	site("stonecircle", 16, 20),
	site("mill", 18, 24),
	site("minerShed", 14, 16),
	site("goblinCamp", 106, 24),
	site("hunterCamp", 15, 14),
	site("waystation", 66, 22), -- R13: the merchants' waystation's yard (Data/WorldModels merchant_waystation)
	-- prepared: wolf_den
	site("wolfTor", 106, 30, 14), -- the Wolves' Lair (Data/WorldModels wolf_den): the knoll's top cut, its tor stands there
	-- prepared: bear_ravine
	{ x = 590, z = 284, r = 10, blend = 12 }, -- the ravine's respawn point, out before the Bears' Ravine (bear_ravine)
	-- prepared: toad_mire
	site("toadHall", 74, 24, -0.4), -- the Toads' Mire (Data/WorldModels toad_mire), its pond a stud under the ground
	{ x = -387, z = 693, r = 27, blend = 16, y = -0.4 }, -- its Elite II's meadow beside the way in (camp.elite)
	-- prepared: old_oakwood
	site("wallow", 84, 24), -- the Old Oakwood (Data/WorldModels old_oakwood)
	-- prepared: rabbit_glade
	site("rabbitHill", 80, 24), -- the Rabbits' Glade (Data/WorldModels rabbit_glade)
}
for _, s in assert(Areas.npcSpots, "meadows npc spots") do
	-- R13: a spot on a big site's flat keeps that flat's level (the farmer in the meadow farm model's yard: its own
	-- flat stood 2 studs over the yard's, a bump through the model's floor)
	local onSite = false
	for _, f in flats do
		onSite = onSite or (f.r >= 30 and (s.x - f.x) ^ 2 + (s.z - f.z) ^ 2 < (f.r - 8) ^ 2)
	end
	if not onSite then
		table.insert(flats, { x = s.x, z = s.z, r = 8, blend = 10 })
	end
end

-- Owner 2026-12-08 ("the maps are square, make them more interesting, portals in canyons or at real cave mouths"):
-- the land ends at a free outline (Logic/MapRim) instead of the old 1600-stud square. Every site keeps its place;
-- the north-west corner is cut, the Old Forest runs on into a wooded gully in the north, a rock shelf opens east of
-- the quarry, the south bulges past the bandit road. The city portal stands at the end of a canyon behind the timber
-- gate, the Duskwood portal at the top of a pass in the north-east, the Smugglers' Hideout and the Goblin Warren open
-- at the foot of the cliff.
local CITY_PORTAL = { -890, 0 }
local DUSKWOOD_PORTAL = { 842, -842 }
local rim = {
	seed = 2612,
	outline = {
		-- west (city canyon at z = 0)
		{ -810, -60 },
		-- a side valley north of the canyon
		{ -846, -130 },
		{ -930, -176 },
		{ -956, -262 },
		{ -900, -330 },
		{ -836, -380 },
		-- the north-west corner cut
		{ -792, -470 },
		{ -700, -600 },
		{ -560, -722 },
		{ -420, -800 },
		-- north: the wooded gully past the Old Forest
		{ -330, -832 },
		{ -224, -852 },
		{ -156, -930 },
		{ -84, -1006 },
		{ -8, -958 },
		{ 40, -864 },
		{ 160, -846 },
		{ 280, -822 },
		-- the Goblin Warren at the cliff foot
		{ 372, -780 },
		{ 420, -762 },
		{ 474, -782 },
		-- north-east (the Duskwood pass leaves at the corner)
		{ 560, -816 },
		{ 650, -822 },
		{ 742, -800 },
		{ 800, -742 },
		-- east and the rock shelf past the quarry
		{ 834, -660 },
		{ 842, -540 },
		{ 852, -420 },
		{ 884, -310 },
		{ 960, -228 },
		{ 990, -124 },
		{ 952, -30 },
		{ 872, 30 },
		{ 846, 150 },
		{ 850, 270 },
		{ 850, 420 },
		{ 852, 560 },
		{ 846, 700 },
		-- 2026-12-25 (the larger Meadows): the south edge is open onto the land Zbójecki Kanion (Data/Lands/banditlands: the
		-- outline runs out past the square there and leaves it at the same points as the land's own), but for the
		-- smugglers' rock between x -80 and 160 with their cave in its north face
		{ 860, 800 },
		{ 868, 940 },
		{ 868, 1008 },
		{ 868, 1076 },
		{ 868, 1150 },
		{ 160, 1150 },
		{ 160, 1076 },
		{ 160, 1008 },
		{ 160, 940 },
		{ 146, 846 },
		-- the Smugglers' Hideout at the cliff foot
		{ 104, 768 },
		{ 60, 750 },
		{ 16, 770 },
		{ -50, 840 },
		{ -80, 940 },
		{ -80, 1008 },
		{ -80, 1076 },
		{ -80, 1150 },
		{ -860, 1150 },
		{ -860, 1076 },
		{ -860, 1008 },
		{ -860, 940 },
		-- the reed lobe west of Toad Pond
		{ -884, 840 },
		{ -900, 720 },
		{ -840, 610 },
		{ -820, 470 },
		{ -804, 360 },
		{ -790, 260 },
		-- a bay of the cliff south of the canyon
		{ -776, 170 },
		{ -800, 90 },
	},
	canyons = {
		-- behind the timber gate (site "gate" at x -736) to the city portal (open world S1: on to the west edge, `variant`)
		{ half = 15, pts = { { -730, 0 }, { -800, -4 }, { -860, 3 }, { CITY_PORTAL[1] - 14, CITY_PORTAL[2] } } },
		-- the Duskwood pass
		{
			half = 15,
			pts = { { 716, -686 }, { 760, -740 }, { 800, -792 }, { DUSKWOOD_PORTAL[1] + 10, DUSKWOOD_PORTAL[2] - 10 } },
		},
	},
	calm = {
		{ CITY_PORTAL[1], CITY_PORTAL[2], 90 },
		{ DUSKWOOD_PORTAL[1], DUSKWOOD_PORTAL[2], 90 },
		{ 60, 742, 70, 6 }, -- Smugglers' Hideout: the mouth sits in the cliff face
		{ 420, -752, 70, 6 }, -- Goblin Warren
		-- where the edge runs on into the land Zbójecki Kanion's: no noise, so both walls meet
		{ 868, 1008, 110 },
		{ 160, 1008, 110 },
		{ -80, 1008, 110 },
		{ -860, 1008, 110 },
	},
	wobble = { amp = 30, scale = 150 },
	foot = { band = 42, h = 7 },
	cliff = { width = 30, h = 28, vary = 10 },
	peaks = { rise = 0.5, max = 32, amp = 8, scale = 110 },
	wall = 7,
}

-- Open world S1 prototype (Data/WorldLayout): the west canyon no longer ends at the city portal under the rim but runs
-- on through it to the map's west edge (local x -1008 = world 600, the city's east edge), bending north to meet the
-- road out of the city's east gate (Data/WorldWays city_meadows: world 600, 48), and a ramp holds its floor at the
-- way's seam height there (the city's cutting ends at the same height, Logic/TownWays). The canyon runs SEAM_RUN
-- studs past the edge so its end cap (and its rim walls, clipped by Logic/WorldSeam) lies in the city's square; the
-- terrain writer leaves that ground to the city (Logic/WorldSeam.blockClip), and `halfCap` keeps the land's square
-- at the map's own size. Pure: `variant(on)` builds either layout (the tests build the prototype in Lune).
local MAP_HALF = 1008 -- Data/Maps meadows size / 2
local SEAM_RUN = 52
local BASE_RAMPS: { Ramp } = {
	{ w = 9, pts = { { 670, 354 }, { 640, 336, 15 }, { 600, 326, 9.5 }, { 556, 316, 4.6 }, { 522, 300 } } },
	-- R13: from the bandit road down to the old quarry's floor before its mouth, where the model's own road starts
	-- (Data/WorldModels old_quarry, Blender (-1, -68)); the two ramps round the old pit's terraces went with them
	{ w = 9, pts = { { 428, -126 }, { 454, -124, -6 }, { 484, -121, -12.5 } } },
	-- the dry causeway from the Toadmire's arrival to the Toads' Mire (Data/WorldModels toad_mire: its way in)
	{ w = 9, pts = { { -456, 632 }, { -438, 634, 0.3 }, { -400, 636, 0 } } },
}

export type Variant = {
	rim: any, -- Logic/MapRim config
	ramps: { Ramp },
	halfCap: number?, -- the land's square is never larger than this (nil: as the rim says)
	clear: { { number } }, -- { x, z, r }: scenery keeps off (the canyon's new floor)
	-- owner 2026-12-17: the west edge is open onto the city's square (no rim from the north-west mountains to the reed
	-- lobe); within this many studs of it the ground blends into the city's edge (Logic/MeadowsTerrain). nil: shut
	westSeam: number?,
}

local function seamY(): number
	for _, way in WorldWays do
		if way.id == "city_meadows" then
			return way.seamY or 14
		end
	end
	return 14
end

local function variant(on: boolean): Variant
	if not on then
		return { rim = rim, ramps = BASE_RAMPS, halfCap = nil, clear = {} }
	end
	local y = seamY()
	local edge = { -MAP_HALF, 48 }
	local beyond = { -MAP_HALF - SEAM_RUN, 54 }
	local open = table.clone(rim)
	-- owner 2026-12-17 ("Szepczące Łąki all round the city"): no rim along the west edge between the north-west
	-- mountains (they stay over the smugglers' tunnel, their foot at about z -470) and the reed lobe south of the
	-- city's corner: the outline runs out past the square's edge there (x -1100), so the meadow runs on into the city's
	-- outer fields (the ground blends into the city's edge, `westSeam`) and the old canyon is a road over open land
	local outline: { { number } } = { { -1100, -446 } }
	local from = 0
	for i, p in rim.outline do
		if p[1] == -792 and p[2] == -470 then
			from = i
		end
	end
	assert(from > 0, "meadows rim: the north-west corner's point moved")
	for i = from, #rim.outline do
		local p = rim.outline[i]
		table.insert(outline, p)
		if p[1] == -840 and p[2] == 610 then
			break
		end
	end
	table.insert(outline, { -1100, 640 })
	open.outline = outline
	open.canyons = { rim.canyons[2] }
	open.calm = table.clone(rim.calm)
	table.insert(open.calm, { -950, 24, 80 })
	table.insert(open.calm, { edge[1], edge[2], 70 })
	local ramps = table.clone(BASE_RAMPS)
	-- the road's end (the old portal) up or down to the seam height, level from the first bend to past the edge
	table.insert(ramps, {
		w = 20,
		pts = {
			{ -878, 0 },
			{ CITY_PORTAL[1] - 14, CITY_PORTAL[2] },
			{ -944, 20, y },
			{ -978, 40, y },
			{ edge[1], edge[2], y },
			{ beyond[1], beyond[2], y },
		},
	})
	return {
		rim = open,
		ramps = ramps,
		westSeam = 96,
		halfCap = MAP_HALF,
		clear = {
			{ -900, 0, 26 },
			{ -926, 10, 26 },
			{ -950, 26, 26 },
			{ -978, 40, 26 },
			{ -1000, 46, 26 },
		},
	}
end

local proto = variant(true) -- owner 2026-12-17: the one world is the only layout

return table.freeze({
	-- open world S1: either layout's rim, ramps, land cap and scenery clearings (the module's own are the live one's)
	variant = variant,
	halfCap = proto.halfCap,
	westSeam = proto.westSeam,
	clear = proto.clear,
	seed = 26,
	-- the edge of the land (Logic/MapRim) and the two portals' places (Data/Portals reads them)
	rim = proto.rim,
	cityPortal = CITY_PORTAL,
	duskwoodPortal = DUSKWOOD_PORTAL,
	-- Lake and marsh water surface (Toad Pond, the bandits' pond, marsh pools).
	lakeLevel = -1,
	lakeDepth = 7,
	lakeShore = 16,
	-- Rolling ground: broad swell + detail octave whose amplitude depends on the zone (soft rectangles).
	-- (amplitudes are about the typical peak-to-peak height: fbm noise rarely leaves 0.25..0.75)
	swell = { amp = 7, scale = 260 },
	detail = { amp = 8, scale = 70 },
	fine = { amp = 1.4, scale = 18 },
	zones = {
		{ rect = { -470, -330, -200, 330 }, blend = 70, amp = 18 }, -- Wolf Hills
		{ rect = { -320, -780, 220, -380 }, blend = 60, amp = 11 }, -- Old Forest
		{ rect = { -180, -330, 260, 60 }, blend = 60, amp = 5 }, -- Crow Field (old fields)
		{ rect = { -150, 380, 450, 780 }, blend = 60, amp = 11 }, -- south of the merchant road
		{ rect = { 420, -780, 780, -340 }, blend = 60, amp = 10 }, -- goblin hills
		{ rect = { 560, 360, 800, 800 }, blend = 60, amp = 12 }, -- bear highland
		{ rect = { -760, -330, -480, 330 }, blend = 60, amp = 6 }, -- Rabbit Glade (gentle)
	} :: { Zone },
	hills = {
		-- Wolf Hills: the ridge with the stone circle, a southern knoll, smaller hills
		{ x = -340, z = -150, rx = 66, rz = 150, rot = 8, h = 15, flat = 0.22 },
		{ x = -355, z = 205, rx = 70, rz = 86, rot = -10, h = 5, flat = 0.1 },
		{ x = -425, z = -275, rx = 46, rz = 40, rot = 0, h = 7, flat = 0 },
		{ x = -290, z = -290, rx = 34, rz = 30, rot = 0, h = 5, flat = 0 },
		{ x = -420, z = 120, rx = 40, rz = 50, rot = 0, h = 6, flat = 0 },
		-- Rabbit Glade: the shrine knoll and two soft swells
		{ x = -606, z = -72, rx = 46, rz = 40, rot = 20, h = 4.5, flat = 0.45 },
		{ x = -560, z = 210, rx = 70, rz = 60, rot = 0, h = 4, flat = 0 },
		{ x = -700, z = -300, rx = 60, rz = 50, rot = 0, h = 5, flat = 0 },
		-- Toad Pond: a low ridge west of the water
		{ x = -700, z = 690, rx = 60, rz = 80, rot = 0, h = 5, flat = 0 },
		-- Old Forest
		{ x = -240, z = -680, rx = 80, rz = 60, rot = 0, h = 8, flat = 0 },
		{ x = 110, z = -700, rx = 70, rz = 55, rot = 0, h = 7, flat = 0 },
		{ x = -40, z = -640, rx = 50, rz = 45, rot = 0, h = 5, flat = 0 },
		-- Crow Field: the mill's rise (W13, laki.md Z2: higher and wider, the mill shows over the saddle)
		{ x = 40, z = -150, rx = 60, rz = 55, rot = 0, h = 9, flat = 0.5 },
		-- south: hills around the hideout
		{ x = 50, z = 610, rx = 70, rz = 60, rot = 0, h = 7, flat = 0 },
		{ x = 210, z = 690, rx = 80, rz = 60, rot = 0, h = 9, flat = 0 },
		{ x = -40, z = 330, rx = 55, rz = 45, rot = 0, h = 4, flat = 0 },
		-- quarry surroundings and the goblin hills
		{ x = 705, z = -10, rx = 60, rz = 55, rot = 0, h = 8, flat = 0 },
		{ x = 330, z = -240, rx = 50, rz = 45, rot = 0, h = 5, flat = 0 },
		{ x = 520, z = -660, rx = 60, rz = 55, rot = 0, h = 8, flat = 0 },
		-- R13: the slope the old quarry is cut into (Data/WorldModels old_quarry), up to its rim behind the horseshoe
		{ x = 640, z = -120, rx = 95, rz = 125, rot = 0, h = 36, flat = 0.35 },
		{ x = 760, z = -560, rx = 50, rz = 70, rot = 0, h = 10, flat = 0 },
	} :: { Hill },
	-- Eastern highland: Bear Ridge stands ~20 studs over the plains; Bear Ravine is cut into it.
	highland = { rect = { 570, 140, 900, 900 }, blend = 120, h = 19 },
	-- Bear Ravine: centre line with the floor half-width and height; the last point is the bowl under the
	-- waterfall (with the mouth of Mosshollow Cave in its east wall). Walls `wall` studs wide (steep rock).
	ravine = {
		wall = 8,
		pts = {
			{ x = 420, z = 292, half = 16, floor = 3 },
			{ x = 500, z = 286, half = 22, floor = 3.4 },
			{ x = 570, z = 282, half = 26, floor = 3.8 },
			{ x = 635, z = 286, half = 30, floor = 4.2 },
			{ x = 690, z = 296, half = 40, floor = 4.6 },
			{ x = 718, z = 300, half = 44, floor = 4.8 },
		} :: { RavinePoint },
	},
	-- Studio review 2026-10-21: the plunge pool under the waterfall. The pool's shallow rim was written as ground (a
	-- 4-stud voxel is water only where the ground fills less than half of it), so the fall and its foam landed on a
	-- dry bank 3-5 studs short of the water. Within `r` (blending out over `blend`) the low bank under the wall is cut
	-- down to `floor` and holds the pool's water; the wall above keeps its face. Within `wet` studs of the point the
	-- dry ground under `wetTop` (the wall and the bank beside the fall, not the plateau) is wet dark rock (Basalt).
	plunge = { x = 745, z = 269, r = 6, blend = 4, floor = 0.9, wet = 17, wetTop = 25 },
	-- 2026-12-08 (owner: "jeziorko pobugowane przy jaskini mnichów", the bowl under the waterfall by the Moss Cave): the
	-- pond the waterfall falls into, where the brook's head was a ragged sheet of shallow water. Within `r` studs of the
	-- point (the shore wavers `ragged` studs either way) the low ground of the bowl is cut into a round basin `deep`
	-- studs under the pool's water in the middle, rising to `shore` studs over it at the edge and blending back into the
	-- bowl over `blend`; like the plunge pool only the low bank is cut, so the walls keep their faces. Its bed is sand
	-- in the shallows and grey gravel in the deep, its dry shore a ring of sand (Logic/MeadowsTerrain).
	pond = { x = 738, z = 278, r = 16, ragged = 1.8, blend = 6, deep = 4.5, shore = 0.3 },
	-- Old Quarry: elliptic pit, three terraces (outer ring -> bottom), each `y` deep, walls between them.
	-- R13 (Data/WorldModels old_quarry, its origin at the mouth's floor (552, -120) on -12.5): the pit is the model's
	-- outline (its floor ellipse round Blender (0, 8): 63 across the mouth's axis, 69 along it), one floor at -12.5 under
	-- the model's terraces (the model stands on it and its walls reach the ground), the ground at its edge as high as the
	-- model's rim (`rim`: the horseshoe's back at +36, its ends down to the floor in the open mouth to the west).
	quarry = {
		x = sites.quarry.x,
		z = sites.quarry.z,
		rx = 63,
		rz = 69,
		-- breakpoints of the profile by normalised radius e (1 = rim): ground outside, terraces inside
		levels = {
			{ e = 1.0, y = nil },
			{ e = 0.97, y = -12.5 },
			{ e = 0, y = -12.5 },
		} :: { Level },
		noise = 0, -- the floor level under the model's gravel (no bumps through it)
		-- the model's rim by angle (Blender rim height - 12.5 a stud under its top, the mouth at the floor), easing
		-- into the hill behind and the slopes beside it; the mouth's floor on out under the model's road (`hold`), then
		-- up into the meadow over a whole radius (the ramp's slope)
		rim = {
			{ a = 0, y = 35.5, fade = 0.4 },
			{ a = 40, y = 35.5, fade = 0.5 },
			{ a = 62, y = 35.5, fade = 0.8 },
			{ a = 76, y = 30.5, fade = 0.8 },
			{ a = 90, y = 14.5, fade = 0.8 },
			{ a = 105, y = -2, fade = 0.9 },
			{ a = 118, y = -12.5, fade = 1, hold = 0.22 },
			{ a = 242, y = -12.5, fade = 1, hold = 0.22 },
			{ a = 255, y = -2, fade = 0.9 },
			{ a = 270, y = 14.5, fade = 0.8 },
			{ a = 284, y = 30.5, fade = 0.8 },
			{ a = 298, y = 35.5, fade = 0.8 },
			{ a = 320, y = 35.5, fade = 0.5 },
		} :: { RimPoint },
	},
	-- Paths with their own height: down into Bear Ravine by the hunter's camp, the quarry ramps (open world S1: and the
	-- way up the west canyon to the seam with the city, `variant`).
	ramps = proto.ramps,
	-- Marsh around Toad Pond: pulled down to the water with noise, so shallow pools open between tussocks.
	-- (a soft ellipse with a ragged edge; `edge` = width of the transition as a fraction of the radii)
	marsh = {
		x = -500,
		z = 575,
		rx = 230,
		rz = 205,
		edge = 0.35,
		ragged = 0.25,
		level = -1.05,
		amp = 2.6,
		scale = 24,
		strength = 0.92,
	},
	flats = flats,
	-- Bridges and the ford where roads cross the streams (checked by tests/meadowsterrain.spec).
	crossings = {
		{ x = 10, z = 161, kind = "stone" },
		{ x = 360, z = 259, kind = "wood" },
		{ x = -250, z = 46, kind = "wood" },
		{ x = 5, z = -428, kind = "ford" },
	} :: { Crossing },
	-- Surface themes (dithered borders, ~50 studs): what the ground is painted with outside roads and water.
	themes = {
		{ rect = { -800, -800, -480, 340 }, theme = "meadow" },
		{ rect = { -480, -340, -190, 340 }, theme = "hills" },
		{ rect = { -800, 340, -190, 800 }, theme = "wet" }, -- the marsh core comes from the marsh weight
		{ rect = { -330, -800, 230, -350 }, theme = "forest" },
		{ rect = { -190, -350, 270, 70 }, theme = "field" },
		{ rect = { -190, 70, 470, 800 }, theme = "road" },
		{ rect = { 270, -350, 800, 90 }, theme = "quarry" },
		{ rect = { 230, -800, 800, -350 }, theme = "goblin" },
		{ rect = { 470, 90, 800, 800 }, theme = "ravine" },
	} :: { Theme },
	themeJitter = 52,
	-- Ground patches painted over the theme (first match wins).
	patches = {
		{ x = sites.wallow.x, z = sites.wallow.z, r = 18, material = "Mud" }, -- boar wallow
		-- the frosted wolf of firstHunt (Data/Areas/meadows anchor frost_carcass, client/Util/QuestThings): snow in July,
		-- seen from afar, and no waist-high terrain grass over the wolf
		{ x = -640, z = 60, r = 9, material = "Snow" },
		{ x = sites.goblinCamp.x, z = sites.goblinCamp.z, r = 76, material = "Ground" },
		{ x = sites.hunterCamp.x, z = sites.hunterCamp.z, r = 10, material = "Ground" },
		-- vegetable plot of the farm (R13: under the meadow farm model's garden west of its yard)
		{ x = -693, z = -195, r = 13, material = "Ground" },
		{ x = sites.mill.x, z = sites.mill.z, r = 15, material = "Ground" },
		{ x = sites.woodcutter.x, z = sites.woodcutter.z, r = 16, material = "Ground" },
		-- the Crows' Field (Data/WorldModels crow_field: X = 6 + x, Z = -16 - y): bare soil under its fields, tracks and
		-- trodden spots, mud under the ditches and the flooded field, so no terrain grass grows through the model's soil
		{ x = -94, z = 48, x2 = -54, z2 = 50, r = 3.5, material = "Mud" }, -- ditch
		{ x = -54, z = 50, x2 = -34, z2 = 47, r = 3.5, material = "Mud" }, -- ditch
		{ x = -34, z = 47, x2 = -20, z2 = 38, r = 3.5, material = "Mud" }, -- ditch
		{ x = 89, z = 12, x2 = 90, z2 = -6, r = 3.5, material = "Mud" }, -- ditch
		{ x = 90, z = -6, x2 = 93, z2 = -44, r = 3.5, material = "Mud" }, -- ditch
		{ x = -48, z = -99, x2 = 2, z2 = -102, r = 3.5, material = "Mud" }, -- ditch
		{ x = -77, z = 26, x2 = -41, z2 = 22, r = 26.2, material = "Ground" }, -- zboze_a
		{ x = -23, z = -83, x2 = 3, z2 = -73, r = 22.8, material = "Ground" }, -- zboze_b
		{ x = 38, z = 34, x2 = 74, z2 = 24, r = 34.2, material = "Ground" }, -- pole_c
		{ x = 113, z = -8, x2 = 115, z2 = -32, r = 26.2, material = "Mud" }, -- pole_d
		{ x = -82, z = -55, x2 = -74, z2 = -61, r = 25.1, material = "Ground" }, -- pole_e
		{ x = -52, z = -111, x2 = -4, z2 = -119, r = 14.8, material = "Ground" }, -- zboze_f
		{ x = 98, z = -90, x2 = 118, z2 = -102, r = 21.7, material = "Ground" }, -- zboze_g
		{ x = -60, z = 71, x2 = -20, z2 = 81, r = 18.2, material = "Ground" }, -- zboze_h
		{ x = -128, z = 4, x2 = -124, z2 = -40, r = 14.8, material = "Ground" }, -- pole_i
		{ x = 35, z = 83, x2 = 73, z2 = 79, r = 13.7, material = "Ground" }, -- zboze_j
		{ x = -125, z = -75, x2 = -119, z2 = -81, r = 14.8, material = "Ground" }, -- pole_k
		{ x = 60, z = -6, x2 = 66, z2 = -22, r = 11.4, material = "Ground" }, -- zboze_l
		{ x = 17, z = -96, x2 = 47, z2 = -100, r = 12.5, material = "Ground" }, -- zboze_m
		{ x = -24, z = -20, r = 23, material = "Ground" },
		{ x = -60, z = -93, r = 12, material = "Ground" },
		{ x = 84, z = -63, r = 14, material = "Ground" },
		{ x = -74, z = 64, r = 11, material = "Ground" },
		{ x = -28, z = -20, x2 = -78, z2 = -16, r = 6, material = "Ground" }, -- track
		{ x = -78, z = -16, x2 = -94, z2 = -15, r = 6, material = "Ground" }, -- track
		{ x = -16, z = -4, x2 = -4, z2 = 22, r = 4.5, material = "Ground" }, -- track
		{ x = -4, z = 22, x2 = 6, z2 = 40, r = 4.5, material = "Ground" }, -- track
		{ x = 6, z = 40, x2 = 9, z2 = 54, r = 4.5, material = "Ground" }, -- track
		{ x = -3, z = 21, x2 = 20, z2 = 26, r = 4.5, material = "Ground" }, -- track
		{ x = 20, z = 26, x2 = 58, z2 = 30, r = 4.5, material = "Ground" }, -- track
		{ x = 58, z = 30, x2 = 86, z2 = 35, r = 4.5, material = "Ground" }, -- track
		{ x = 60, z = 19, x2 = 74, z2 = 6, r = 4.2, material = "Ground" }, -- track
		{ x = 74, z = 6, x2 = 81, z2 = -12, r = 4.2, material = "Ground" }, -- track
		{ x = 81, z = -12, x2 = 84, z2 = -60, r = 4.2, material = "Ground" }, -- track
		{ x = -34, z = -38, x2 = -44, z2 = -58, r = 4.2, material = "Ground" }, -- track
		{ x = -44, z = -58, x2 = -60, z2 = -92, r = 4.2, material = "Ground" }, -- track
	} :: { Patch },
})
