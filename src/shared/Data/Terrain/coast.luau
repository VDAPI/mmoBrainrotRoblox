--!strict
-- Wybrzeże Mgieł (Data/Areas/coast): the shape of the coast's ground (Logic/RegionTerrain). Map-relative studs, the
-- square 1504 (half 752): the north edge is Mill Vale's south edge (Logic/LandTerrain blends the vale's last 96 studs
-- into this edge), the sea fills the south (Data/Areas/coast `lakes`, the water at `lakeLevel` out to the edge).
--
--   * the north hills: a band of high knolls along the seam with Mill Vale, cut by two gorges: the trakt's canyon
--     (x 350, its floor at the vale road's height) and the river's (x -128, its floor just under Mill Vale's pond), both
--     through the free edge's rim (`rim.canyons`); everywhere else the rim's cliffs and invisible walls close the seam;
--   * the uplands: a broad heath plateau (y ~12) with seaside pines on its southern slope, falling to the dunes;
--   * the shore: dunes east of the port, a sandy beach, the rocky headland over Zatoka Krabów in the west (a table with
--     cliffs into the bay), the cape's rock table with the lighthouse in the south-east;
--   * Port Mgieł: the land town levelled 3 studs over the water behind the quay (the port model's own pads do it
--     again when it is imported), the sea under its piers.
-- The free edge (Logic/MapRim): cliffs on the west and east; along the south the rim's mood keeps it flat under the
-- sea (no wall of rock out at sea), its invisible walls past the edge keep swimmers in.

local Areas = require("../Areas/coast")
local Types = require("./Types")

local sites = assert(Areas.sites, "coast sites")

local SEA = -1 -- the sea's level (the port's land 3 over it)

local respawns: { Types.Respawn } = {
	{ x = -10, z = 146, lookX = 0, lookZ = 260 }, -- the port's wagon stop above the town
	{ x = 318, z = -560, lookX = 250, lookZ = -470 }, -- where the trakt leaves the canyon
}

local flats: { Types.Flat } = {
	-- the port's land town: 3 studs over the water behind the quay (z 203..258)
	{ x = -70, z = 230, r = 42, blend = 20, y = SEA + 3 },
	{ x = 0, z = 228, r = 46, blend = 22, y = SEA + 3 },
	{ x = 72, z = 230, r = 42, blend = 20, y = SEA + 3 },
	{ x = sites.watchpost.x, z = sites.watchpost.z, r = 30, blend = 16 },
	{ x = sites.traktCairn.x, z = sites.traktCairn.z, r = 6, blend = 8 },
	{ x = sites.crabCove.x, z = sites.crabCove.z - 30, r = 14, blend = 12 }, -- R10: the cove's beach (the site is on the water)
}
for _, r in respawns do
	table.insert(flats, { x = r.x, z = r.z, r = 10, blend = 12 })
end

-- The free edge: the land's outline (the sea counts as land: the outline runs along the south edge under it).
local rim = {
	seed = 88,
	outline = {
		-- north: along the seam with Mill Vale (the two canyons cut through)
		{ 680, -732 },
		{ 500, -732 },
		{ 350, -732 },
		{ 200, -732 },
		{ 0, -732 },
		{ -200, -732 },
		{ -400, -732 },
		{ -660, -732 },
		-- west: behind the heath, then the headland's cliffs down to the sea
		{ -670, -600 },
		{ -650, -450 },
		{ -675, -300 },
		{ -660, -150 },
		{ -690, 0 },
		{ -700, 150 },
		{ -720, 300 },
		{ -728, 450 },
		{ -732, 600 },
		{ -732, 732 },
		-- south: under the sea
		{ -500, 732 },
		{ 0, 732 },
		{ 500, 732 },
		{ 732, 732 },
		-- east: past the cape up the dunes and the heath
		{ 732, 600 },
		{ 726, 480 },
		{ 680, 380 },
		{ 660, 250 },
		{ 650, 100 },
		{ 665, -50 },
		{ 650, -200 },
		{ 665, -350 },
		{ 650, -500 },
		{ 665, -640 },
	},
	canyons = {
		-- the trakt's canyon (Data/WorldWays nadmorski_trakt; Mill Vale's own canyon meets it at the seam)
		{ half = 18, pts = { { 320, -600 }, { 340, -680 }, { 350, -734 } } }, -- (its end + half = the edge)
		-- the river's gorge (Mill Vale's pond outflow)
		{ half = 18, pts = { { -114, -610 }, { -122, -690 }, { -128, -734 } } },
	},
	calm = {
		{ 350, -752, 70 },
		{ -128, -752, 70 },
	},
	-- the sea: no cliff out past the south edge
	moods = {
		{ 0, 800, 720, 0.05, 1 },
		{ -700, 800, 420, 0.05, 1 },
		{ 700, 800, 420, 0.05, 1 },
	},
	wobble = { amp = 16, scale = 120 },
	foot = { band = 30, h = 3 },
	cliff = { width = 20, h = 22, vary = 8 },
	peaks = { rise = 0.3, max = 30, amp = 6, scale = 140 },
	wall = 7,
}

local shape: Types.Shape = {
	map = "coast",
	seed = 88,
	writer = { bottom = -24, top = 64, margin = 64 },
	rim = rim,
	rimTrees = 30,
	lakeLevel = SEA,
	lakeDepth = 14,
	lakeShore = 16,
	swell = { amp = 3, scale = 260 },
	detail = { amp = 2.5, scale = 70 },
	fine = { amp = 1, scale = 16 },
	zones = {
		{ rect = { -752, -752, 752, -500 }, blend = 80, amp = 5 }, -- the north hills: rougher
		{ rect = { -300, 140, 300, 300 }, blend = 40, amp = 0.6 }, -- the port and the beach before it
	},
	hills = {
		-- the heath plateau
		{ x = 0, z = -420, rx = 1000, rz = 380, rot = 0, h = 12, flat = 0.55 },
		-- the north hills along the seam (the gorges cut the road and the river through)
		{ x = -560, z = -736, rx = 160, rz = 70, rot = 0, h = 22, flat = 0.1 },
		{ x = -330, z = -736, rx = 140, rz = 64, rot = 0, h = 20, flat = 0.1 },
		{ x = 90, z = -736, rx = 160, rz = 70, rot = 0, h = 20, flat = 0.1 },
		{ x = 570, z = -736, rx = 150, rz = 70, rot = 0, h = 24, flat = 0.1 },
		-- knolls on the heath and the pines' slope
		{ x = -420, z = -430, rx = 90, rz = 70, rot = 20, h = 8, flat = 0 },
		{ x = 470, z = -380, rx = 100, rz = 80, rot = 0, h = 9, flat = 0 },
		{ x = -20, z = -520, rx = 80, rz = 60, rot = 0, h = 6, flat = 0 },
		{ x = 380, z = -120, rx = 90, rz = 70, rot = 0, h = 7, flat = 0 },
		{ x = -480, z = -180, rx = 80, rz = 70, rot = 0, h = 7, flat = 0 },
		-- the beach's low back behind the port
		{ x = 0, z = 60, rx = 420, rz = 120, rot = 0, h = 4, flat = 0.4 },
	},
	ridges = {},
	plateaus = {
		-- the headland over Zatoka Krabów: a rock table with cliffs into the bay
		{ y = 18, cliff = 14, noise = 2, poly = { -752, -150, -580, -150, -540, -10, -580, 150, -752, 180 } },
		-- the lighthouse's cape
		-- (R11: where it was before the site moved to the lighthouse model's origin, 42 studs south)
		{ y = 12, cliff = 8, noise = 1, x = 500, z = 392, rx = 56, rz = 48, rot = 30 },
	},
	gorges = {
		-- the river's gorge from the seam (Mill Vale's outflow gorge runs on into it) down to the heath
		{
			wall = 16,
			pts = {
				{ x = -128, z = -800, half = 16, floor = -2 },
				{ x = -122, z = -690, half = 15, floor = -2 },
				{ x = -114, z = -610, half = 15, floor = 0.2 },
				{ x = -140, z = -520, half = 16, floor = 0 },
			},
		},
		-- the trakt's canyon at the vale road's height
		{
			wall = 18,
			pts = {
				{ x = 352, z = -790, half = 20, floor = 9 },
				{ x = 344, z = -700, half = 20, floor = 9.5 },
				{ x = 324, z = -610, half = 22, floor = 10 },
			},
		},
	},
	basins = {},
	marshes = {},
	flats = flats,
	ramps = {},
	crossings = {
		{ x = sites.bridge.x, z = sites.bridge.z, kind = "stone" }, -- the cove road over the river's mouth
	},
	dunes = {
		{
			rect = { 90, 30, 300, 180 },
			blend = 30,
			wind = 330,
			wave = 28,
			height = 4,
			lee = 0.3,
			valley = 0.35,
			wander = 10,
			material = "Sand",
		},
	},
	themes = {
		{ rect = { -752, -752, 752, -300 }, theme = "heath" },
		{ rect = { -752, -300, 752, -20 }, theme = "pines" },
		{ rect = { -752, -20, 752, 760 }, theme = "shore" },
		{ rect = { -752, -160, -520, 200 }, theme = "headland" },
		{ rect = { -640, -60, -290, 170 }, theme = "cove" },
		{ rect = { -130, 140, 130, 300 }, theme = "port" },
		{ rect = { 200, 100, 470, 330 }, theme = "wreck" },
		{ rect = { 430, 320, 600, 470 }, theme = "cape" },
	},
	defaultTheme = "heath",
	themeJitter = 30,
	patches = {
		{ x = sites.watchpost.x, z = sites.watchpost.z, r = 12, material = "Ground" },
		{ x = 500, z = 392, r = 14, material = "Rock" }, -- the cape's table (R11: the site moved to the model's origin)
	},
	materialRules = {
		{ minRim = 1, minSlope = 36, minNoise = 0.56, mat = "Slate" },
		{ minRim = 1, minSlope = 36, mat = "Rock" },
		{ minRim = 1, minSlope = 22, mat = "Ground" },
		{ minRim = 1, mat = "LeafyGrass" },
		{ minSlope = 40, mat = "Rock" },
		{ minSlope = 26, gorge = true, mat = "Rock" },
		{ plateau = true, minSlope = 24, mat = "Rock" },
		{ theme = { "cape", "headland" }, minNoise = 0.6, mat = "Slate" },
		{ theme = "cape", mat = "Rock" },
		{ maxY = SEA + 1.6, mat = "Sand" },
		{ theme = { "shore", "wreck", "port" }, maxY = SEA + 5, mat = "Sand" },
		{ theme = "cove", minSlope = 20, mat = "Rock" },
		{ theme = "cove", minNoise = 0.7, mat = "Rock" },
		{ theme = "cove", mat = "Sand" },
		{ theme = "wreck", mat = "Sand" },
		{ theme = "port", mat = "Ground" },
		{ theme = "shore", minNoise = 0.6, mat = "Sand" },
		{ theme = "shore", mat = "LeafyGrass" },
		{ theme = "pines", minNoise = 0.72, mat = "Ground" },
		{ theme = "pines", mat = "LeafyGrass" },
		{ theme = "headland", minNoise = 0.55, mat = "Rock" },
		{ theme = "headland", mat = "Grass" },
		{ minNoise = 0.78, mat = "Ground" },
		{ maxNoise = 0.22, mat = "LeafyGrass" },
		{ mat = "Grass" },
	},
	-- big trees on the server; the seaside pines on the slope towards the sea, a few on the heath and the headland
	flora = {
		heath = { spacing = 34, dense = 0.12, sparse = 0.01, clump = 0.62, kinds = { darkPine = 60, gnarledOak = 40 } },
		pines = { spacing = 22, dense = 0.3, sparse = 0.04, clump = 0.5, kinds = { darkPine = 85, gnarledOak = 15 } },
		shore = { spacing = 36, dense = 0.06, sparse = 0, clump = 0.7, kinds = { darkPine = 100 } },
		headland = { spacing = 30, dense = 0.1, sparse = 0.01, clump = 0.6, kinds = { darkPine = 100 } },
		cove = { spacing = 40, dense = 0, sparse = 0, clump = 1, kinds = { darkPine = 100 } },
		port = { spacing = 40, dense = 0, sparse = 0, clump = 1, kinds = { darkPine = 100 } },
		wreck = { spacing = 40, dense = 0, sparse = 0, clump = 1, kinds = { darkPine = 100 } },
		cape = { spacing = 40, dense = 0.02, sparse = 0, clump = 0.8, kinds = { darkPine = 100 } },
	},
	respawns = respawns,
}

return shape
