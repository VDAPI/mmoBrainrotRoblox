--!strict
-- Shapes of the caves and boss chambers on the cave engine (S48; S49-S51 add their maps here). One entry per map id;
-- the room plan and the monsters stay in Data/Areas/Caves (generated caves: Logic/CaveGen from their seed), so this
-- file only shapes, paints and names what is already there. Read by Logic/CaveTerrain (rock, floor, ceiling,
-- liquids), Logic/CaveDress (the dressing per room role), Data/Ambience (moods per room) and the tools.
--
-- Column model: every column has one gap of air between a floor and a ceiling (or none: rock). Rooms are rings whose
-- wall radius wanders outwards by `wall.amp` studs (never inwards: the plan's room is always open); near the wall
-- the floor rises and the ceiling falls until they meet (no vertical voxel walls). Tunnels join the rooms and wind
-- sideways (`wiggle`). The core of every fighting room (0.65 r + 8 round its centre) stays dry, flat and high:
-- floor features (pools, terraces, pits, stalagmites) never touch it.
--
-- Fields of an entry:
--   theme       dressing module (Logic/CaveDress: S48 "Moss", "Smugglers", "Warren", "GoblinThrone"; S49 "Den",
--               "Barrow", "Crypt", "Tomb"; S50 "Mine", "Lair", "Forge", "Furnace"; S51 "Grotto", "Hold", "Heart",
--               "DragonLair")
--   scale       S134h: horizontal scale of the drawn cave (default 1; the 12 caves of Data/Areas/Caves 1.35): every
--               position and radius here and in the room plan grows by it, room heights and corridor widths by half
--               of it; read only through Logic/CavePlan (CavePlan.shape, CavePlan.plan, CavePlan.point)
--   floorY      floor of the plan (default 0; entrances, the boss antechamber and arenas stay on it)
--   wall        { amp, scale }: how far the walls bulge out (studs) and the noise scale along the wall
--   ceiling     { amp, scale }: ceiling noise (studs) outside the cores
--   materials   { wall, floor, accent (bands in the walls), bed (under liquids), moss? (by water, on ledges) }
--   rooms[i]    per room of the plan: role (an id of ROLES), decor (client decoration theme), dy (floor offset),
--               floor (floor material), flat (flat ceiling at h: entrances, antechambers), h (ceiling override)
--   tunnels     corridors when the plan has none (boss caves, chambers): { ax, az, bx, bz, w, h? }
--   tunnelH     ceiling of the tunnels (default 14), wiggle = sideways wander of the tunnels (studs, default 6)
--   extraRooms  rooms outside the plan (chambers: arena, entry niche, throne niche, galleries): { x, z, r, h, role,
--               flat?, dy?, decor?, floor? }
--   features    the feature list below
--   arena       chambers: { x, z, r } of the flat fighting floor (the contract of World/Layouts/DungeonArena)
--
-- Features (S49-S51 add kinds without changing these):
--   pool        { kind, x, z, r, level, depth, ragged?, liquid? ("water" | "lava" | "ice") }
--   stream      { kind, points, width, level, drop, depth, liquid? }: an open channel, the level falls by `drop`
--   waterfall   { kind, x, z, top }: water falling from a crack in the ceiling (dressing and life; no terrain)
--   skyhole     { kind, x, z, r }: the ceiling opens to the sky
--   terrace     { kind, x, z, r, dy, blend, unreachable? }: the floor raised by dy; `blend` = width of the ramp
--               (small = a ledge nobody climbs: unreachable galleries); sx, sz stretch it into an ellipse (bossy-R06)
--   pit         { kind, x, z, r, depth, blend }: a hollow with a ramp out (at most 8 studs deep)
--   pillar      { kind, x, z, r }: rock from floor to ceiling
--   stalagmites { kind, x, z, r, spacing, height }: cones of the floor (tall ones reach the ceiling)
--   stalactites { kind, x, z, r, spacing, length }: cones of the ceiling
--   niche       { kind, x, z, r, h, dy?, plan?, hx?, hz?, rot?, ceil? }: a hollow behind a room's wall (a small extra room)
-- S49 (architecture: crypts and barrows; natural rooms unchanged):
--   rooms[i] / extraRooms: plan = "rect" (hx, hz half sizes, rot degrees) | "octagon" (inradius r) with straight walls
--               without noise (the inscribed circle stays >= the core), ceil = "vault" (barrel vault along the longer
--               axis) | "corbel" (stepped beehive dome) | "dome" (default)
--   masonry     true: the tunnels run straight with a constant width and a vaulted ceiling
--   chimney     { kind, x, z, r, h, blend? }: the ceiling raised to h over the floor (a shaft over a well); `blend`:
--               sinking softly to the room's own ceiling over so many studs (bossy-R06)
--   dais        { kind, x, z, r, h, dir }: a podium h studs high, stairs (steps <= 2 studs every 4) towards bearing dir
--               (degrees, 0 = +x, 90 = +z), straight drops on the other sides
--   causeway    { kind, points, width }: a dry path across a pool (a ring of water with `inner` keeps its middle dry)
--   ring        { kind, x, z, bands = { { r1, r2, material } }, spokes = { n, width, material, from?, to? } }: a mosaic
--               of floor materials (bands >= 4 studs wide)
--   niches      { kind, room, spacing, tiers, w, h }: rows of niches along a room's walls (positions: T.niches(); the
--               terrain keeps a plain wall, the dressing builds the shelves with skulls and shrouds)
--   pool.inner  a ring of water from `inner` to `r`; terrace.inner / terrace.gaps a ring terrace with gaps
-- S50 (lava; decoration: it hurts nobody, its surface is solid CrackedLava 1.25 studs under a Basalt shore):
--   pool / stream liquid = "lava"; a lava stream may lie in a canyon: bank (width of the sloping banks), rise (their
--               height over the shore), roof (ceiling over the lava), bankMat (their material, default `bed`)
--   lavafall    { kind, x, z, top, rot? }: lava falling from a crack or a nozzle into the pool below (dressing only)
--   vent        { kind, x, z, r }: a glowing fumarole in the floor (lava for every distance rule)
--   crack       { kind, points, width }: a narrow glowing crack along a line (lava, a little sunk)
--   moat        { kind, x, z, inner, outer, level, gap = { width, dir }?, gaps = { { fromDeg, toDeg } }? }: a ring of
--               lava with a straight lane (from the centre along bearing dir) and angular gaps left dry
--   bridge      { kind, ax, az, bx, bz, width }: a strip over a lava stream or canyon where the stream does not cut
--               (the floor of the tunnel runs on; the arch and railings are the dressing's shell)
--   edgeFloors  true: the tunnels' floors blend between the rooms' walls instead of their centres
--   tunnels[j].carved / wiggle  a dwarven tunnel (straight like masonry) / the wander of one tunnel
--   rooms[i] carved halls use the S49 plans (`octagon` with the inscribed circle = r, `rect`) and `h` for the dome
-- S51 (ice; a frozen surface is a walkable floor, only water counts as a liquid for the distance rules):
--   pool liquid = "ice"   a frozen pool: solid Ice 0.5 under its shore
--   icefall     { kind, x, z, w, top, pool?, hole? = { x, z, r }, yaw? }: a frozen waterfall by a wall (the curtains and
--               the glow are the dressing's, T.icefalls()), a frozen pool (r `pool`) at its foot and an ice hole of water
--   skyhole     points + width: a slit of sky along a line (besides the round { x, z, r })
--   drift       { kind, x, z, r, h }: a drift of Snow (at most +2 and gentle in a core)
--   icewall     { kind, x, z, r, h, windows? = { { x, z, w, h, yaw } } }: a tongue of glacier pressing in by a wall (a
--               mound of Glacier, never in a core); windows = ice panes of the dressing (T.windows())
--   window      { kind, x, z, w, h, yaw }: an ice window in a wall (the dressing's pane with a silhouette behind)
--   paint       { kind, points, width, material }: a strip of another floor material (a frozen brook)
--   stalagmites.material  cones of another material (Ice spikes)
--   tunnels[j].profile = "bore" (a wyrm's round tunnel), straight, floor (material)

export type RoomShape = {
	role: string,
	decor: string?,
	dy: number?,
	floor: string?,
	flat: boolean?,
	h: number?,
	plan: string?,
	hx: number?,
	hz: number?,
	rot: number?,
	ceil: string?,
}

export type ExtraRoom = {
	x: number,
	z: number,
	r: number,
	h: number,
	role: string,
	flat: boolean?,
	dy: number?,
	decor: string?,
	floor: string?,
	plan: string?,
	hx: number?,
	hz: number?,
	rot: number?,
	ceil: string?,
	still: boolean?, -- bossy-R06: no floor noise (a niche that reaches into the arena's flat circle)
	edge: number?, -- bossy-R06: studs of the wall zone, where the ceiling comes down (10): less = steeper walls
}

export type Tunnel = {
	ax: number,
	az: number,
	bx: number,
	bz: number,
	w: number,
	h: number?,
	carved: boolean?, -- S50: straight, constant width, flat floor, vaulted ceiling (a dwarven tunnel)
	wiggle: number?, -- S50: sideways wander of this tunnel (default the shape's)
	profile: string?, -- S51: "bore" = the round smooth tunnel of a wyrm (height = width, flat floor >= 8)
	straight: boolean?, -- S51: no sideways wander
	floor: string?, -- S51: floor material of the tunnel
}

export type Feature = { [string]: any } -- `kind` + the fields of its kind (above)

export type Materials = {
	wall: string,
	floor: string,
	accent: string,
	bed: string,
	moss: string?,
	lava: string?, -- S50: the lava's surface (default CrackedLava)
	shore: string?, -- S50: the rim of the lava (default Basalt)
	glacier: string?, -- S51: the tongues of glacier (`icewall`, default Glacier)
}

export type Shape = {
	theme: string,
	scale: number?, -- S134h: horizontal scale of the drawn cave (default 1), read only through Logic/CavePlan
	floorY: number?,
	wall: { amp: number, scale: number },
	ceiling: { amp: number, scale: number },
	materials: Materials,
	rooms: { [number]: RoomShape }?,
	tunnels: { Tunnel }?,
	tunnelH: number?,
	wiggle: number?,
	masonry: boolean?,
	edgeFloors: boolean?, -- S50: tunnel floors blend between the rooms' walls (deep rooms without a step at the wall)
	extraRooms: { ExtraRoom }?,
	features: { Feature },
	arena: { x: number, z: number, r: number }?,
	braziers: { { number } }?, -- S51: Vaelgrath's braziers (arena points, x/z) for the dressing and the tests
}

-- Room roles (English ids; S49-S51 extend the list). Used by /tpcave, the dressing, the moods and the wiki.
local ROLES = {
	"entrance",
	"antechamber",
	"arena",
	"throne",
	"gallery",
	"grotto",
	"bearden",
	"barracks",
	"queennest",
	"spiderhall",
	"shrine",
	"landing",
	"council",
	"chief",
	"pen",
	"village",
	"diggings",
	"shaft",
	"spiderpit",
	"niche",
	-- S50 Ashen Wastes
	"lift",
	"camp",
	"kennel",
	"chimneys",
	"sands",
	"roosts",
	"larder",
	"greatforge",
	"gullet",
	"smelter",
	"foundry",
	"armory",
	"heart",
	"furnace",
	-- S51 Frost Peaks
	"icefalls",
	"chimney",
	"kingden",
	"wolfden",
	"gatehouse",
	"breach",
	"courtyard",
	"chapel",
	"commandery",
	"crevasse",
	"crystalhall",
	"hatchery",
	"organ",
	"burrows",
	"hoard",
	"ribcage",
	-- S49 Duskwood
	"feeding",
	"moon",
	"wetden",
	"dromos",
	"ritual",
	"burial",
	"altar",
	"ghoulden",
	"flooded",
	"columns",
	"familycrypt",
	"soulwell",
	"ossuary",
	"sanctum",
	"apse",
}

local function room(r: RoomShape): RoomShape
	return r
end

local function extra(r: ExtraRoom): ExtraRoom
	return r
end

local function tunnel(t: Tunnel): Tunnel
	return t
end

-- A band of a floor mosaic: { from radius, to radius, material }.
local function band(r1: number, r2: number, material: string): { any }
	return { r1, r2, material }
end

local byMap: { [string]: Shape } = {}

-- Mosshollow Cave (16-20): a green grotto under Bear Ravine; water from the Meadows' waterfall seeps in, the moss
-- glows, Grimrok's goblins camp, spiders hunt the goblins.
byMap.meadows_cave = {
	theme = "Moss",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 14, scale = 26 },
	ceiling = { amp = 3, scale = 24 },
	-- jaskinie R01: damp earth between slate walls; no noise moss (square patches), the moss runs in the painted belts
	-- below and in the cave_moss_carpet models
	materials = { wall = "Slate", floor = "Ground", accent = "Rock", bed = "Salt" },
	wiggle = 9,
	rooms = {
		room({ role = "entrance", decor = "moss", flat = true }),
		room({ role = "grotto", decor = "moss", h = 34 }),
		room({ role = "bearden", decor = "den", h = 25 }),
		room({ role = "barracks", decor = "junk", h = 25 }),
		room({ role = "queennest", decor = "web", dy = -3, h = 27 }),
		room({ role = "spiderhall", decor = "web", h = 30 }),
		room({ role = "shrine", decor = "moss", h = 30 }),
		room({ role = "antechamber", decor = "junk", flat = true }),
	},
	tunnels = {
		tunnel({ ax = -215, az = 0, bx = -100, bz = 0, w = 16, h = 18 }),
		tunnel({ ax = -150, az = 0, bx = -150, bz = -110, w = 16, h = 16 }),
		tunnel({ ax = -150, az = 0, bx = -150, bz = 110, w = 16, h = 16 }),
		tunnel({ ax = -30, az = -70, bx = -30, bz = -180, w = 16, h = 16 }),
		tunnel({ ax = -30, az = 70, bx = 60, bz = 170, w = 16, h = 16 }),
		tunnel({ ax = 40, az = 0, bx = 190, bz = 0, w = 16, h = 18 }),
		tunnel({ ax = 100, az = 0, bx = 130, bz = -120, w = 16, h = 16 }),
	},
	tunnelH = 16,
	features = {
		-- the Great Grotto: the underground lake in a bay behind the south-east wall, the waterfall from a crack
		{ kind = "niche", x = 44, z = 62, r = 32, h = 27 },
		{ kind = "pool", x = 37, z = 54, r = 26, level = -1.2, depth = 4, ragged = 6 },
		{ kind = "waterfall", x = 45, z = 63, top = 44 },
		{ kind = "stalagmites", x = -30, z = -64, r = 26, spacing = 9, height = 7 },
		{ kind = "stalactites", x = -30, z = 0, r = 90, spacing = 12, length = 5 },
		-- the bear den's lairs in the wall's bulges
		{ kind = "niche", x = -182, z = -162, r = 13, h = 14 },
		{ kind = "niche", x = -159, z = -184, r = 20, h = 24 },
		-- the Queen's web behind the nest
		{ kind = "niche", x = 158, z = -200, r = 18, h = 26, dy = -3 },
		-- the spider hall's stalactites and pillars by the walls
		{ kind = "stalactites", x = -30, z = -230, r = 50, spacing = 9, length = 8 },
		{ kind = "pillar", x = -78, z = -262, r = 4 },
		{ kind = "pillar", x = 22, z = -270, r = 4 },
		-- the shrine's altar terrace by the south wall
		{ kind = "niche", x = 90, z = 274, r = 18, h = 20 },
		{ kind = "terrace", x = 90, z = 278, r = 14, dy = 4, blend = 6 },
		-- drops in the tunnels
		{ kind = "stalactites", x = -150, z = 0, r = 30, spacing = 10, length = 4 },
		-- jaskinie R01, always last: a niche's noise seed is its index in this list
		-- shelves of rock by the grotto's walls (no more bowl)
		{ kind = "terrace", x = -88, z = 58, r = 21, dy = 5, blend = 9 },
		{ kind = "terrace", x = -90, z = -56, r = 20, dy = 4, blend = 9 },
		{ kind = "terrace", x = 36, z = -56, r = 20, dy = 5, blend = 9 },
		-- shelves in the spider hall and the shrine
		{ kind = "terrace", x = 44, z = -204, r = 18, dy = 4, blend = 8 },
		{ kind = "terrace", x = 144, z = 172, r = 18, dy = 4, blend = 8 },
		-- winding belts of moss: along the way through the cave and round the walls
		{
			kind = "paint",
			points = { -286, 14, -262, 4, -236, -7, -206, 5, -176, -4, -146, 7, -112, -3 },
			width = 11,
			material = "LeafyGrass",
		},
		{
			kind = "paint",
			points = { -104, 10, -88, 40, -60, 66, -28, 78, 4, 70, 14, 44 },
			width = 19,
			material = "LeafyGrass",
		},
		{
			kind = "paint",
			points = { -100, -20, -76, -56, -40, -74, 6, -68, 34, -44 },
			width = 16,
			material = "LeafyGrass",
		},
		{ kind = "paint", points = { 10, 40, 22, 28, 48, 24, 74, 34, 82, 58 }, width = 14, material = "LeafyGrass" },
		{
			kind = "paint",
			points = { -192, -112, -186, -146, -164, -176, -128, -172, -112, -146 },
			width = 12,
			material = "LeafyGrass",
		},
		{
			kind = "paint",
			points = { -190, 150, -172, 178, -140, 184, -114, 160, -112, 130 },
			width = 9,
			material = "LeafyGrass",
		},
		{
			kind = "paint",
			points = { 96, -128, 88, -164, 104, -196, 136, -208, 168, -198, 176, -160 },
			width = 12,
			material = "LeafyGrass",
		},
		{
			kind = "paint",
			points = { -88, -204, -90, -246, -60, -280, -18, -290, 18, -264, 28, -222 },
			width = 14,
			material = "LeafyGrass",
		},
		{
			kind = "paint",
			points = { 36, 186, 28, 224, 48, 262, 90, 272, 134, 258, 148, 214, 128, 168 },
			width = 16,
			material = "LeafyGrass",
		},
		{ kind = "paint", points = { 60, 3, 92, -5, 126, 6, 158, -4, 188, 3 }, width = 9, material = "LeafyGrass" },
		{ kind = "paint", points = { 192, 36, 224, 48, 262, 44, 282, 26 }, width = 12, material = "LeafyGrass" },
		{ kind = "paint", points = { 192, -38, 226, -50, 262, -46, 284, -28 }, width = 12, material = "LeafyGrass" },
		-- R05: the high bay of the spider hall's east wall, over the Elder (cave_moss_elder)
		{ kind = "niche", x = 30, z = -203, r = 25, h = 40 },
		-- the bay of the goblins' camp, opposite the way into the barracks
		{ kind = "niche", x = -134, z = 181, r = 19, h = 21 },
		{ kind = "niche", x = -166, z = 181, r = 19, h = 21 },
		-- the vault rises over the lake: a high dome over the waterfall and one before it, so the crack shows from the door
		{ kind = "niche", x = 42, z = 60, r = 32, h = 52 },
		{ kind = "niche", x = 14, z = 38, r = 27, h = 46 },
		-- R06: a higher vault over the great web opposite the way into the spider hall
		{ kind = "niche", x = -31, z = -272, r = 33, h = 38 },
		-- R08: a bay with a high vault for the goblins' house in the great old mushroom, across from the water
		{ kind = "niche", x = -96, z = -33, r = 23, h = 56 },
		{ kind = "niche", x = -74, z = -24, r = 25, h = 50 }, -- the vault before it, so its cap shows from across the grotto
		-- R09: a bay with a higher vault for the goblins' blockhouse in the barracks, one for the hunting spider's larder
		{ kind = "niche", x = -186, z = 121, r = 16, h = 27 },
		{ kind = "niche", x = 92, z = -178, r = 18, h = 26, dy = -3 },
	},
}

-- Smugglers' Hideout (7-12): the gang's den under the Merchants' Road: an underground stream, contraband from
-- robbed wagons, the moon in a sinkhole.
byMap.meadows_hideout = {
	theme = "Smugglers",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 12, scale = 24 },
	ceiling = { amp = 2.5, scale = 22 },
	wiggle = 8,
	materials = { wall = "Rock", floor = "Ground", accent = "Slate", bed = "Salt" },
	rooms = {
		room({ role = "entrance", decor = "smugglers", flat = true }),
		room({ role = "landing", decor = "smugglers" }),
		room({ role = "council", decor = "smugglers", h = 32 }),
		room({ role = "chief", decor = "smugglers", floor = "Slate" }),
		room({ role = "pen", decor = "pen", floor = "Mud" }),
	},
	features = {
		-- the black stream from a crack in the north round the landing's north-west wall
		{
			kind = "stream",
			points = { -70, -96, -96, -84, -120, -64, -129, -42 },
			width = 8,
			level = -1.2,
			drop = 0.6,
			depth = 2.5,
		},
		-- R01: the stream widens into the harbour basin in a bay of the landing's north-west wall (the jetty and the boat)
		{ kind = "niche", x = -128, z = -76, r = 22, h = 24 },
		{ kind = "pool", x = -125, z = -71, r = 14, level = -1.2, depth = 4, ragged = 3 },
		-- R01: the chief's alcove behind the east wall (his canopy and bed)
		{ kind = "niche", x = 169, z = -58, r = 17, h = 24 },
		-- R05: the landing's dry dock, left of the way on to the chief (the lugger under repair)
		{ kind = "niche", x = -61.8, z = -70.5, r = 18, h = 21, plan = "rect", hx = 18.5, hz = 11, rot = 36 },
		-- R01: trodden mud between the rooms and bare slate in the halls, so the floors are not one colour
		{ kind = "paint", points = { 10, 36, 34, 58 }, width = 34, material = "Slate" },
		{ kind = "paint", points = { -100, -40, -74, -30 }, width = 26, material = "Slate" },
		{
			kind = "paint",
			points = { -210, 0, -160, -14, -122, -22, -86, -34, -50, -10, -16, 14, 10, 36 },
			width = 8,
			material = "Mud",
		},
		{ kind = "paint", points = { -86, -36, -84, -96, -82, -130 }, width = 8, material = "Mud" },
		{ kind = "paint", points = { 10, 36, 44, 6, 62, -14 }, width = 8, material = "Mud" },
		-- the sinkhole over the council hall, the lookout terrace by the north wall
		{ kind = "skyhole", x = -5, z = 72, r = 12 },
		{ kind = "terrace", x = 24, z = -14, r = 13, dy = 6, blend = 7 },
		{ kind = "stalactites", x = -86, z = -36, r = 50, spacing = 11, length = 5 },
		{ kind = "stalactites", x = 10, z = 36, r = 66, spacing = 10, length = 6 },
		{ kind = "stalactites", x = 127, z = -69, r = 56, spacing = 10, length = 4 },
		{ kind = "stalactites", x = -81, z = -157, r = 58, spacing = 11, length = 4 },
	},
}

-- Goblin Burrow (12-16): a low winding warren: goblins hoard scrap from the Meadows, kobolds dig, spiders nest in
-- the old diggings.
byMap.meadows_burrow = {
	theme = "Warren",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 11, scale = 20 },
	ceiling = { amp = 2, scale = 18 },
	materials = { wall = "Ground", floor = "Ground", accent = "Mud", bed = "Salt" },
	rooms = {
		room({ role = "entrance", decor = "junk", flat = true }),
		room({ role = "village", decor = "junk" }),
		room({ role = "diggings", decor = "diggings", floor = "Salt" }),
		room({ role = "shaft", decor = "diggings" }),
		room({ role = "spiderpit", decor = "web", dy = -4 }),
	},
	tunnelH = 13,
	wiggle = 10,
	features = {
		-- the dug step by the diggings' wall, the chief's shaft in a niche behind the east wall
		{ kind = "niche", x = -40, z = -84, r = 15, h = 14 }, -- the caved-in side gallery the spiders took
		{ kind = "terrace", x = -40, z = -84, r = 12, dy = -3, blend = 6 },
		{ kind = "niche", x = 178, z = 0, r = 14, h = 20 },
		{ kind = "pit", x = 180, z = 0, r = 12, depth = 5, blend = 11 },
		-- blind holes off the tunnels (the goblins' beds)
		{ kind = "niche", x = -140, z = 56, r = 9, h = 10 },
		{ kind = "niche", x = -24, z = 30, r = 8, h = 10 },
		{ kind = "niche", x = 68, z = -40, r = 8, h = 10 },
		{ kind = "stalactites", x = 96, z = 114, r = 50, spacing = 10, length = 4 },
		-- 2026-12-23 (jaskinie R01): high alcoves for the big models: the village's huts, the kobolds' scaffold, the
		-- chief's throne (behind the rooms' cores; the throne's one moved on 2026-12-24 to where the way in sees it)
		{ kind = "niche", x = -53.5, z = 101, r = 13, h = 27 },
		{ kind = "chimney", x = -54, z = 92, r = 18.5, h = 28.9 },
		{ kind = "niche", x = 37, z = -93.3, r = 13.3, h = 25.5 },
		{ kind = "chimney", x = 34.1, z = -86.7, r = 19.3, h = 27.2 },
		{ kind = "niche", x = 162.3, z = -20.6, r = 10, h = 25.5 },
		{ kind = "chimney", x = 156.6, z = -17.2, r = 16, h = 27.5 },
		-- trodden paths between the rooms
		{
			kind = "paint",
			points = {
				-203.6,
				0.1,
				-193.8,
				2,
				-183.9,
				2.6,
				-173.2,
				4.4,
				-164.9,
				-3.1,
				-156.8,
				16.7,
				-148.1,
				22.2,
				-138.3,
				29.1,
				-128.4,
				35.9,
				-119.1,
				41.2,
				-112,
				38.5,
				-94.5,
				51.3,
				-88.9,
				59.1,
				-75.9,
				45.2,
				-68.1,
				47.4,
				-60.7,
				39,
				-53.3,
				30.6,
				-45.9,
				22.2,
				-41.5,
				11.9,
				-37,
				1.5,
				-32.6,
				-8.9,
				-24.1,
				-15.2,
				-14.8,
				-19.4,
				-6.2,
				-25.2,
			},
			width = 9,
			material = "Mud",
		},
		{
			kind = "paint",
			points = {
				-7.3,
				-31.2,
				1.5,
				-32.1,
				11.9,
				-34.6,
				22.2,
				-37.1,
				21.3,
				-28.6,
				38.1,
				-24.1,
				46.4,
				-15,
				60,
				-14.8,
				74.1,
				-11.9,
				83.9,
				-7.9,
				91.4,
				-1.3,
				103.7,
				0,
				114,
				1.8,
				127.1,
				5.1,
				134.8,
				0.1,
				145.2,
				0,
				155.6,
				0,
			},
			width = 8,
			material = "Mud",
		},
		{
			kind = "paint",
			points = {
				22.2,
				-37,
				21.8,
				-22.1,
				30,
				-11.3,
				34.1,
				1.5,
				38.8,
				11.3,
				43.6,
				21,
				48.3,
				30.8,
				53,
				40.6,
				57.8,
				50.4,
				64.2,
				59.8,
				66.2,
				70.6,
				71.1,
				83.8,
				81.7,
				89.5,
				85.3,
				101.3,
				92.5,
				111,
				95.7,
				101.1,
				98.9,
				91.1,
				102,
				81.1,
				105.2,
				71.1,
				114,
				57.9,
				110.1,
				49.4,
				115,
				37.1,
				109.6,
				25.8,
				106.7,
				12.8,
				103.7,
				0,
			},
			width = 7,
			material = "Mud",
		},
		{ kind = "paint", points = { -88.9, 59.3, -79.6, 66.7, -70.4, 74.1, -56.3, 83 }, width = 8, material = "Mud" },
	},
}

-- Grimrok's Chamber (boss of the Meadows): a flat arena of trampled earth under a dome, war totems round it, the
-- throne niche in the north, unreachable galleries east and west.
-- bossy-R06: grown for the Beast Throne of the Blender hall (Data/CaveModels): a higher dome, the throne's great niche
-- with a shaft over the mane of spears, an oval dais, wider drum galleries.
byMap.dungeon_meadows = {
	theme = "GoblinThrone",
	wall = { amp = 6, scale = 30 },
	ceiling = { amp = 2, scale = 30 },
	materials = { wall = "Rock", floor = "Ground", accent = "Slate", bed = "Salt" },
	extraRooms = {
		extra({ x = 0, z = -10, r = 90, h = 56, role = "arena", decor = "junk" }),
		extra({ x = 0, z = 76, r = 26, h = 28, role = "entrance", flat = true }),
		extra({ x = 0, z = -102, r = 46, h = 54, role = "throne", decor = "junk", still = true }),
		extra({ x = -97, z = -10, r = 29, h = 40, role = "gallery" }),
		extra({ x = 97, z = -10, r = 29, h = 40, role = "gallery" }),
	},
	features = {
		{ kind = "terrace", x = 0, z = -116, r = 25, sx = 1.44, dy = 4, blend = 4 },
		{ kind = "terrace", x = -107, z = -10, r = 20, sz = 2.2, dy = 12, blend = 1.5, unreachable = true },
		{ kind = "terrace", x = 107, z = -10, r = 20, sz = 2.2, dy = 12, blend = 1.5, unreachable = true },
		{ kind = "chimney", x = 0, z = -118, r = 44, h = 70, blend = 16 },
	},
	arena = { x = 0, z = -10, r = 74 },
}

-- S49 ---------------------------------------------------------------------------------------------------------------

-- Wolfden Hollow (24-31): an earthen den under the roots of a giant dead oak, dug by werewolves and bears; hanging
-- roots, claw marks, fur; the Moon Chamber's shaft of moonlight on the moonstone.
byMap.duskwood_den = {
	theme = "Den",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 12, scale = 22 },
	ceiling = { amp = 2.5, scale = 18 },
	-- jaskinie R02: bare earth between slate walls; no noise moss (square patches), grass only in the painted belts
	materials = { wall = "Slate", floor = "Ground", accent = "Rock", bed = "Mud" },
	rooms = {
		room({ role = "entrance", decor = "den", flat = true }),
		room({ role = "feeding", decor = "den", dy = -2, h = 31 }),
		room({ role = "bearden", decor = "den", h = 37 }),
		room({ role = "moon", decor = "den", dy = 6, h = 46 }),
		room({ role = "wetden", decor = "moss", dy = -4, h = 32 }),
	},
	tunnelH = 16,
	wiggle = 8,
	features = {
		-- the ghouls' feeding pits by the walls of the Feeding Pit (out of the core)
		{ kind = "pit", x = -142, z = -66, r = 6, depth = 1.5, blend = 4 },
		{ kind = "pit", x = -78, z = -114, r = 6, depth = 1.5, blend = 4 },
		{ kind = "pit", x = -52, z = -100, r = 5, depth = 1.5, blend = 4 },
		-- the Great Den: the oak's taproot down to the floor by the north wall, the terrace by the north-east wall
		{ kind = "pillar", x = 20, z = -52, r = 4.5 },
		{ kind = "terrace", x = 70, z = -44, r = 13, dy = 4, blend = 6 },
		-- the Moon Chamber: the hole in the vault, over the moonstone in the alcove opposite the way in (the floor of the
		-- fight stays free)
		{ kind = "skyhole", x = 181, z = -98, r = 12 },
		-- the Wet Den: the spring pool in a niche on the axis of both ways in
		{ kind = "niche", x = -137, z = 104, r = 31, h = 44, dy = -4 },
		{ kind = "pool", x = -137, z = 105, r = 15, level = -4.6, depth = 1.4, ragged = 1.5 },
		{ kind = "stalactites", x = 26, z = -6, r = 60, spacing = 11, length = 4 },
		-- jaskinie R02, always last: a niche's noise seed is its index in this list
		{ kind = "niche", x = 185, z = -101, r = 22, h = 46, dy = 6 }, -- the alcove of the moonstone
		{ kind = "niche", x = 92, z = 9, r = 30, h = 40 }, -- behind the great nest
		{ kind = "niche", x = 175, z = -94, r = 17, h = 48, dy = 6 }, -- its open mouth: the whole wolf in sight
		{ kind = "niche", x = -101, z = -119, r = 22, h = 24, dy = -2 }, -- where the skeleton of the beast lies
		-- shelves of earth by the walls (no more bowl)
		{ kind = "terrace", x = -136, z = -92, r = 13, dy = 4, blend = 7 },
		{ kind = "terrace", x = -48, z = -38, r = 9, dy = 3, blend = 6 },
		{ kind = "terrace", x = 52, z = 42, r = 13, dy = 4, blend = 7 },
		{ kind = "terrace", x = 100, z = -122, r = 14, dy = 4, blend = 7 },
		{ kind = "terrace", x = 152, z = -22, r = 12, dy = 4, blend = 7 },
		{ kind = "terrace", x = -160, z = 72, r = 9, dy = 3, blend = 6 },
		-- trodden mud on the way through the den, damp grass by the spring, bare rock before the moonstone
		{
			kind = "paint",
			points = { -206, 2, -184, -3, -160, -22, -132, -48, -104, -66, -76, -58 },
			width = 9,
			material = "Mud",
		},
		-- pale trodden sand before the skeleton: the black bears stand against it
		{ kind = "paint", points = { -126, -96, -106, -102, -86, -103, -68, -96 }, width = 15, material = "Sand" },
		{ kind = "paint", points = { -52, -46, -28, -28, 0, -14, 26, -4, 52, 4 }, width = 9, material = "Mud" },
		{ kind = "paint", points = { 56, -28, 84, -40, 108, -56, 134, -70, 156, -84 }, width = 10, material = "Mud" },
		{ kind = "paint", points = { 148, -108, 152, -92, 160, -80, 172, -70 }, width = 11, material = "Rock" },
		{
			kind = "paint",
			points = { -148, 74, -144, 86, -131, 95, -114, 101, -96, 98 },
			width = 13,
			material = "LeafyGrass",
		},
		{ kind = "paint", points = { -146, 38, -152, 58, -148, 78 }, width = 10, material = "LeafyGrass" },
		{ kind = "niche", x = -28, z = -6.3, r = 19, h = 30 }, -- jaskinie R09: where the old bear sleeps
	},
}

-- Cultist Barrow (31-38): inside a burial mound of dry stone walls with corbelled vaults, taken by the cult; the
-- ghouls dug in from the side, the lower crypt is flooded with black water and snakes.
byMap.duskwood_barrow = {
	theme = "Barrow",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 4, scale = 20 },
	ceiling = { amp = 1.5, scale = 18 },
	materials = { wall = "Slate", floor = "Ground", accent = "Basalt", bed = "Mud" },
	masonry = true,
	tunnelH = 21.5, -- the capstones over the ways (team model `gate`) clear 21.7: the camera behind the player sees the hall
	rooms = {
		room({ role = "dromos", decor = "barrow", plan = "rect", hx = 34, hz = 26, flat = true, h = 26 }),
		room({ role = "ritual", decor = "barrow", plan = "octagon", ceil = "corbel", h = 44 }),
		room({ role = "burial", decor = "barrow", plan = "rect", hx = 48, hz = 46, ceil = "corbel", h = 36 }),
		room({ role = "altar", decor = "barrow", plan = "octagon", ceil = "corbel", dy = 2, h = 52 }),
		room({ role = "ghoulden", decor = "den", h = 30 }),
		room({ role = "flooded", decor = "barrow", plan = "octagon", ceil = "corbel", dy = -5, h = 42 }),
	},
	features = {
		-- the rite circle's paving and the old procession way of cobbles (entry, rite circle, burial chamber, altar)
		{ kind = "ring", x = -86, z = -18, bands = { band(20, 25, "Basalt") } },
		{ kind = "paint", points = { -214, 0, -185, 0, -112, -13 }, width = 9, material = "Cobblestone" },
		{ kind = "paint", points = { -61, -18, 27.8, -20, 134, 50 }, width = 9, material = "Cobblestone" },
		{ kind = "paint", points = { 134, 50, 180, 50 }, width = 14, material = "Cobblestone" },
		{ kind = "niches", room = 3, spacing = 7, tiers = 3, w = 5, h = 5 },
		-- the Heart of the Barrow: the apse behind the east wall, wide open to the hall, all of it a black mirror of
		-- water with the drowned head of the forgotten king (team model `head`)
		{ kind = "niche", x = 198, z = 50, r = 26, h = 50, dy = 2, plan = "octagon", ceil = "corbel" },
		{ kind = "pool", x = 202, z = 50, r = 21, level = 1.2, depth = 3 },
		-- the Flooded Crypt: a ring of black water by the walls, the flooded nave behind the south wall, the causeway
		{
			kind = "niche",
			x = -69,
			z = 159.6,
			r = 18,
			h = 47,
			dy = -5,
			plan = "rect",
			hx = 16,
			hz = 32,
			ceil = "corbel",
		},
		{ kind = "pool", x = -69, z = 113, r = 70, inner = 40, level = -4.4, depth = 2.2 },
		{ kind = "causeway", points = { -73, 62, -71, 82 }, width = 8 },
		-- its procession way, from the causeway to the first king's nave
		{
			kind = "paint",
			points = { -72.5, 78, -70.5, 104, -67.5, 128, -69, 152 },
			width = 8,
			material = "Cobblestone",
		},
		-- the bays below stay after the two old niches: Data/Ambience counts rooms by their order
		-- flat bays behind the four kings of the Altar Hall, so that they stand clear of the wall
		{ kind = "niche", x = 163.8, z = 79.8, r = 18, h = 42, dy = 2, plan = "rect", hx = 17, hz = 5.8, rot = 45 },
		{ kind = "niche", x = 134.1, z = 92.1, r = 18, h = 42, dy = 2, plan = "rect", hx = 17, hz = 5.8, rot = 0 },
		{ kind = "niche", x = 134.1, z = 8.1, r = 18, h = 42, dy = 2, plan = "rect", hx = 17, hz = 5.8, rot = -180 },
		{ kind = "niche", x = 163.8, z = 20.4, r = 18, h = 42, dy = 2, plan = "rect", hx = 17, hz = 5.8, rot = -225 },
		-- the ghouls' den: the bay where the old beast lies (team model `ribs`)
		{ kind = "niche", x = -145, z = -151, r = 25, h = 36 },
		-- and three straight bays for the walls the ghouls broke through (team model `burrow`)
		{ kind = "niche", x = -72.8, z = -163.4, r = 16, h = 30, plan = "rect", hx = 15.5, hz = 5.8, rot = 127 },
		{ kind = "niche", x = -127.3, z = -174, r = 16, h = 30, plan = "rect", hx = 14.5, hz = 5.8, rot = -149 },
		{ kind = "niche", x = -72.3, z = -114, r = 16, h = 30, plan = "rect", hx = 14.5, hz = 5.8, rot = 54 },
		-- two hollows with their beds of bones (team model `hoard`)
		{ kind = "niche", x = -108.4, z = -179.3, r = 10.5, h = 24 },
		{ kind = "niche", x = -130.0, z = -105.2, r = 10.5, h = 24 },
		-- the tall bay over the lord of the burial chamber (team model `king_05`)
		{ kind = "niche", x = 63, z = -24.4, r = 18, h = 58, plan = "rect", hx = 30.4, hz = 20, ceil = "vault" },
	},
}

-- Crypt of the Forgotten (38-45, boss cave): the crypt of a forgotten royal house, built by hand: straight walls,
-- barrel vaults, paved floors, the procession axis z = 0 from the entrance to the seal of Morvane.
byMap.duskwood_cave = {
	theme = "Crypt",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 0, scale = 30 },
	ceiling = { amp = 0, scale = 30 },
	materials = { wall = "Slate", floor = "Basalt", accent = "Slate", bed = "Mud" }, -- one stone: no bands
	masonry = true,
	tunnelH = 19,
	rooms = {
		room({
			role = "entrance",
			decor = "crypt",
			plan = "rect",
			hx = 38,
			hz = 34,
			ceil = "vault",
			h = 26,
			floor = "Pavement",
		}),
		room({
			role = "columns",
			decor = "crypt",
			plan = "rect",
			hx = 70,
			hz = 66,
			ceil = "vault",
			h = 42,
			floor = "Pavement",
		}),
		room({ role = "familycrypt", decor = "crypt", plan = "octagon", ceil = "vault", h = 38 }),
		room({ role = "barracks", decor = "crypt", plan = "rect", hx = 46, hz = 42, ceil = "vault", h = 31 }),
		room({ role = "soulwell", decor = "crypt", plan = "octagon", h = 32 }),
		room({ role = "ossuary", decor = "crypt", plan = "octagon", h = 30, floor = "Pavement" }),
		room({ role = "gallery", decor = "crypt", plan = "rect", hx = 54, hz = 42, ceil = "vault", h = 30 }),
		room({ role = "sanctum", decor = "crypt", plan = "octagon", h = 32 }),
		room({
			role = "antechamber",
			decor = "crypt",
			plan = "rect",
			hx = 48,
			hz = 40,
			flat = true,
			h = 32,
			floor = "Pavement",
		}),
	},
	tunnels = {
		tunnel({ ax = -215, az = 0, bx = -170, bz = 0, w = 14, h = 20 }),
		tunnel({ ax = -110, az = -60, bx = -110, bz = -130, w = 14 }),
		tunnel({ ax = -110, az = 60, bx = -110, bz = 130, w = 14 }),
		tunnel({ ax = -50, az = 0, bx = -10, bz = 0, w = 14, h = 20 }),
		tunnel({ ax = 40, az = -50, bx = 40, bz = -130, w = 14 }),
		tunnel({ ax = 40, az = 50, bx = 40, bz = 130, w = 14 }),
		tunnel({ ax = 90, az = 0, bx = 110, bz = 0, w = 14, h = 20 }),
		tunnel({ ax = 190, az = 0, bx = 205, bz = 0, w = 14, h = 20 }),
		tunnel({ ax = -70, az = -170, bx = 0, bz = -170, w = 14 }),
		tunnel({ ax = -70, az = 170, bx = 0, bz = 170, w = 14 }),
	},
	features = {
		-- (the pillars of the Hall of Columns, the niches of rooms 3 and 6: models, art/zespol/jaskinie/krypta)
		-- the Soul Well: the apse behind the north wall, the shaft over the well
		{ kind = "niche", x = 40, z = -223, r = 20, h = 36, plan = "rect", hx = 17, hz = 18 },
		-- the weeping faces on the axis of the west door
		{ kind = "niche", x = 84, z = -170, r = 20, h = 32, plan = "rect", hx = 13, hz = 20 },
		{ kind = "niche", x = 76, z = -170, r = 32, h = 31, plan = "rect", hx = 9, hz = 32 },
		{ kind = "pit", x = 40, z = -228, r = 6, depth = 2, blend = 4 },
		{ kind = "chimney", x = 40, z = -228, r = 9, h = 44 },
		-- the two broken shafts over the guards of the gate (the light of the Hall of Columns)
		{ kind = "chimney", x = -54.07, z = -22.22, r = 5.6, h = 53 },
		{ kind = "chimney", x = -54.07, z = 22.22, r = 5.6, h = 53 },
		-- the necromancer's summoning circle, the seal of Morvane before the gate
		{
			kind = "ring",
			x = 150,
			z = 0,
			bands = { band(11, 15, "Pavement") },
			spokes = { n = 5, width = 4, material = "Pavement", from = 0, to = 11 },
		},
		{ kind = "ring", x = 262, z = 0, bands = { band(6, 10, "Slate"), band(13, 16, "Pavement") } },
		-- apses for the big tombs: the founder (3), the stone cortege (7), the crowned skull (8)
		{ kind = "niche", x = -160, z = -177.5, r = 14, h = 27, plan = "rect", hx = 9, hz = 14 },
		{ kind = "niche", x = 96, z = 170, r = 16, h = 26, plan = "rect", hx = 9, hz = 17 },
		{ kind = "niche", x = 150, z = -42, r = 18, h = 32, plan = "rect", hx = 17, hz = 15 },
		-- (under the king's shrine of the Family Crypt: no ore vein takes the place)
		{ kind = "pit", x = -137.8, z = -201.5, r = 2.4, depth = 2, blend = 1 },
		-- (inside a wall pier of the barracks: the vein drawn there moves 4 studs off it)
		{ kind = "pillar", x = -135.6, z = 130.2, r = 1.6 },
		-- the armoury of the barracks (4), opposite the way in
		{ kind = "niche", x = -110, z = 211, r = 22, h = 30, plan = "rect", hx = 22, hz = 6 },
		-- (under its plinth: no ore vein takes the place)
		{ kind = "pit", x = -91, z = 212, r = 2.4, depth = 2, blend = 1 },
		-- the hall's floor: a dark field inside a pale band
		{ kind = "ring", x = -110, z = 0, bands = { band(0, 19, "Slate"), band(25, 28, "Slate") } },
	},
}

-- The Tomb of Morvane (boss of Duskwood): a queen's tomb: black floor with a mosaic, sarcophagi under an unreachable
-- gallery, the apse with the broken sarcophagus and the statue of the young queen; the arena contract holds.
byMap.dungeon_duskwood = {
	theme = "Tomb",
	wall = { amp = 2, scale = 30 },
	ceiling = { amp = 1.5, scale = 30 },
	materials = { wall = "Slate", floor = "Basalt", accent = "Slate", bed = "Mud" },
	extraRooms = {
		extra({ x = 0, z = -10, r = 110, h = 56, role = "arena" }),
		extra({ x = 0, z = 72, r = 20, h = 26, role = "entrance", flat = true }),
		extra({ x = 0, z = -124, r = 33, h = 62, role = "apse", decor = "crypt" }),
	},
	features = {
		-- bossy-R06: the mosaic is the Blender floor's (Data/CaveModels); the vault rises before the great arch, the moon
		-- falls through the apse's shaft on the statue
		{ kind = "chimney", x = 0, z = -96, r = 44, h = 62, blend = 18 },
		{ kind = "skyhole", x = 0, z = -124, r = 9 },
		{ kind = "dais", x = 0, z = -128, r = 14, h = 4, dir = 90 },
		-- the gallery round the arena (+14, no stairs), open to the apse and the entry sector
		{
			kind = "terrace",
			x = 0,
			z = -10,
			r = 112,
			inner = 90,
			dy = 14,
			blend = 1.5,
			gaps = { { 57, 123 }, { 255, 285 } },
			unreachable = true,
		},
	},
	arena = { x = 0, z = -10, r = 74 },
}

-- S50 ----------------------------------------------------------------------------------------------------------------

-- Abandoned Mine (49-56): a dwarven silver and mithril mine, left when the miners broke through to the magma, taken
-- by the Ash Orcs with their hyenas and vultures. The rails lead in; deeper is quieter and bluer.
byMap.ashen_mine = {
	theme = "Mine",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	edgeFloors = true,
	wall = { amp = 7, scale = 34 },
	ceiling = { amp = 3, scale = 22 },
	materials = { wall = "Basalt", floor = "Ground", accent = "Basalt", bed = "Salt" },
	wiggle = 1,
	rooms = {
		room({ role = "entrance", decor = "mine", flat = true, h = 31 }),
		room({ role = "lift", decor = "mine", h = 42 }),
		room({ role = "camp", decor = "camp", dy = -4, h = 30 }),
		room({ role = "chief", decor = "mine", dy = -8, h = 31 }),
		room({ role = "kennel", decor = "kennel", dy = -8, h = 26 }),
	},
	features = {
		-- the lift's shaft in the north-west of the Lift Hall
		{ kind = "niche", x = -112, z = -60, r = 12, h = 26 },
		{ kind = "chimney", x = -114, z = -62, r = 5, h = 44 },
		-- the tents in the south niche of the Pump Chamber
		{ kind = "niche", x = 6, z = 100, r = 16, h = 18, dy = -4 },
		-- the chief's terrace by the mithril vein (+3 over the hall) and the vultures' shaft
		{ kind = "niche", x = 157, z = 53, r = 18, h = 31, dy = -5 },
		{ kind = "chimney", x = 116, z = 26, r = 9, h = 52 },
		-- the breakthrough to the magma behind the kennel
		{ kind = "niche", x = 34, z = -110, r = 12, h = 24, dy = -8 },
		{ kind = "pool", x = 32, z = -116, r = 6, level = -9.25, depth = 0, liquid = "lava" },
		-- the great shaft between the two ways on, straight ahead of who comes in: the headframe, daylight from above
		{ kind = "niche", x = -44, z = -17, r = 18, h = 50 },
		{ kind = "chimney", x = -41, z = -17, r = 13, h = 70 },
		-- the pump's bay in the camp, across from the way in
		{ kind = "niche", x = 47, z = 86, r = 15, h = 34, dy = -4 },
		-- the winding engine's bay by the way to the camp
		{ kind = "niche", x = -71, z = 22, r = 15, h = 34 },
		-- the ore mill's bay in the Chief's Hall
		{ kind = "niche", x = 135, z = 17, r = 13, h = 31, dy = -8 },
		-- the three pens of the kennel
		{ kind = "niche", x = 71, z = -71, r = 13, h = 17.5, dy = -8 },
		{ kind = "niche", x = -4, z = -81, r = 13, h = 17.5, dy = -8 },
		{ kind = "niche", x = 49, z = -27, r = 11, h = 17, dy = -8 },
		-- cinders under the rails
		{ kind = "paint", points = { -196, 0, -91, -24.6, 6, 55, 116, 57, 142, 54 }, width = 6, material = "Slate" },
		{ kind = "paint", points = { -91, -24.6, 22, -62 }, width = 6, material = "Slate" },
		-- room for the torn bulkhead door by the breakthrough
		{ kind = "niche", x = 52, z = -99, r = 11, h = 31, dy = -8 },
		-- the cables' cut in the rock from the headframe to the winding engine, a higher rim before the head wheels
		{ kind = "chimney", x = -57, z = 1.5, r = 6.5, h = 45 },
		{ kind = "chimney", x = -61.5, z = 9, r = 6.5, h = 38 },
		{ kind = "niche", x = -63, z = 8.4, r = 6, h = 36 },
		{ kind = "chimney", x = -62, z = -16.5, r = 13, h = 50 },
		-- the old adit over the high line in the Lift Hall
		{ kind = "niche", x = -62, z = -64.5, r = 9, h = 33 },
		{ kind = "chimney", x = -63, z = -57, r = 10, h = 37 },
		-- headroom over the torn bulkhead
		{ kind = "chimney", x = 42, z = -101, r = 13, h = 30 },
		-- R09: the mouth of the old gallery over the landing in the Lift Hall (15 over the floor)
		{ kind = "niche", x = -136, z = -43, r = 6.5, h = 10, dy = 14.8 },
		-- R09: the loading stage's bay in the Chief's Hall, beside the rails to the ore mill
		{ kind = "niche", x = 88, z = 26, r = 15, h = 24, dy = -8 },
	},
}

-- Wyvern Lair (56-63): a volcanic cave open to the sky under the Wyvern Spires; wyverns nest high up, imps tend the
-- lava, scorpions dig in the sand the wind pours in through the holes.
byMap.ashen_lair = {
	theme = "Lair",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	edgeFloors = true,
	wall = { amp = 12, scale = 24 },
	ceiling = { amp = 4, scale = 22 },
	materials = { wall = "Basalt", floor = "Basalt", accent = "Basalt", bed = "Sand" },
	wiggle = 6,
	rooms = {
		room({ role = "entrance", decor = "ash", flat = true }),
		room({ role = "chimneys", decor = "ash", h = 31 }),
		room({ role = "sands", decor = "sand", dy = 2, h = 32, floor = "Sand" }),
		room({ role = "roosts", decor = "bone", dy = 4, h = 42 }),
		room({ role = "larder", decor = "bone", dy = -4, h = 28 }),
		room({ role = "queennest", decor = "ash", dy = -6, h = 40 }),
	},
	features = {
		-- the imps' pool in the north-east niche of the Chimneys and a fumarole by the wall
		{ kind = "niche", x = -49, z = -87, r = 21, h = 43 },
		{ kind = "pool", x = -46, z = -89, r = 5, level = -1.25, depth = 0, liquid = "lava" },
		{ kind = "vent", x = -104, z = -72, r = 1.5 },
		-- the Sand Nests: the hole in the vault, the cone of sand under it, sand on the floor, a fumarole
		{ kind = "niche", x = 13, z = 112, r = 16, h = 22, dy = 2 },
		{ kind = "skyhole", x = 13, z = 116, r = 10 },
		{ kind = "terrace", x = 13, z = 118, r = 12, dy = 4, blend = 10 },
		{ kind = "ring", x = 13, z = 108, bands = { band(0, 26, "Sand") } },
		{ kind = "vent", x = 56, z = 80, r = 1.5 },
		-- the Roosts: the great hole in the east wall, the unreachable ledges with nests round the walls
		{ kind = "skyhole", x = 174, z = -14, r = 14 },
		{
			kind = "terrace",
			x = 132,
			z = -18,
			r = 62,
			inner = 44,
			dy = 8,
			blend = 2,
			gaps = { { 120, 208 }, { 250, 300 } }, -- R03: open at the passage from the Chimneys too
			unreachable = true,
		},
		-- the Larder's glowing crack by the west wall, on the level ground at its foot (R06: its end climbed the wall)
		{
			kind = "crack",
			points = { -123.5, -147.5, -123.2, -154, -122.4, -160, -121, -166, -119, -170.5 },
			width = 2,
		},
		-- the Queen's Nest: the mound in the east niche ringed with lava under a great chimney
		{ kind = "niche", x = 202, z = -162, r = 24, h = 40, dy = -6 },
		{ kind = "terrace", x = 202, z = -162, r = 9, dy = 3, blend = 3 },
		{ kind = "moat", x = 202, z = -162, inner = 10, outer = 15, level = -7.25 },
		{ kind = "skyhole", x = 202, z = -162, r = 12 },
		-- R03 (docs/zespol/jaskinie/R03): dunes against the walls of the Sand Nests, sand blown under the holes, the
		-- niche of the Larder where the burnt wagon lies, with a small hole
		{ kind = "terrace", x = 58, z = 104, r = 13, dy = 7, blend = 12 },
		{ kind = "terrace", x = -34, z = 78, r = 12, dy = 6, blend = 11 },
		{ kind = "terrace", x = 40, z = 128, r = 13, dy = 8, blend = 12 },
		{ kind = "terrace", x = -14, z = 118, r = 12, dy = 7, blend = 11 },
		{ kind = "ring", x = 174, z = -14, bands = { band(0, 20, "Sand") } },
		{ kind = "ring", x = 202, z = -162, bands = { band(16, 23, "Sand") } },
		{ kind = "niche", x = -98, z = -200, r = 14, h = 26, dy = -4 },
		{ kind = "skyhole", x = -96, z = -206, r = 5 },
		-- the corner that hid the skull and the nest from the way in
		{ kind = "niche", x = 188, z = -138, r = 14, h = 34, dy = -6 },
		-- room for the neck of the skeleton between its shoulders and the skull
		{ kind = "niche", x = 217, z = -145, r = 13, h = 34, dy = -6 },
	},
}

-- Deepforge (63-70, boss cave): the dwarves' forge in the deep of the Forge Mountain, taken by Azgor's renegades.
-- Carved halls (straight walls, paving) between natural caves of magma; old dwarven runes glow cold blue where they
-- were not chiselled off, Azgor's signs glow red. Wrota -> the Great Forge -> bridges over the River of Fire to the
-- Gullet and the Smelter -> the Foundry and the Armoury -> the Heart of the Forge -> the Antechamber -> the gate.
byMap.ashen_cave = {
	theme = "Forge",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 8, scale = 24 },
	ceiling = { amp = 3, scale = 22 },
	materials = { wall = "Basalt", floor = "Basalt", accent = "Basalt", bed = "Salt" },
	wiggle = 5,
	rooms = {
		room({ role = "entrance", decor = "forge", plan = "octagon", ceil = "vault", h = 28, floor = "Pavement" }),
		room({ role = "greatforge", decor = "forge", plan = "octagon", h = 48, floor = "Pavement" }),
		room({ role = "gullet", decor = "slag", dy = -6, h = 42 }),
		room({ role = "smelter", decor = "slag", dy = -6, h = 34 }),
		room({ role = "foundry", decor = "forge", plan = "octagon", dy = 4, h = 48, floor = "Pavement" }),
		room({ role = "armory", decor = "forge", plan = "octagon", dy = 4, h = 36, floor = "Pavement" }),
		room({ role = "heart", decor = "forge", plan = "octagon", h = 44, floor = "Pavement" }),
		room({
			role = "antechamber",
			decor = "forge",
			plan = "rect",
			hx = 52,
			hz = 40,
			ceil = "vault",
			h = 34,
			floor = "Pavement",
		}),
	},
	tunnels = {
		tunnel({ ax = -215, az = 0, bx = -160, bz = 0, w = 16, h = 20, carved = true }),
		tunnel({ ax = -100, az = -60, bx = -100, bz = -125, w = 16, h = 18, wiggle = 0 }),
		tunnel({ ax = -100, az = 60, bx = -100, bz = 125, w = 16, h = 18, wiggle = 0 }),
		tunnel({ ax = -55, az = -165, bx = 20, bz = -155, w = 16, h = 18 }),
		tunnel({ ax = -55, az = 165, bx = 20, bz = 155, w = 16, h = 18 }),
		tunnel({ ax = 60, az = -105, bx = 90, bz = -40, w = 16, h = 18, carved = true }),
		tunnel({ ax = 60, az = 105, bx = 90, bz = 40, w = 16, h = 18, carved = true }),
		tunnel({ ax = -40, az = 0, bx = 70, bz = 0, w = 16, h = 20, carved = true }),
		tunnel({ ax = 150, az = 0, bx = 195, bz = 0, w = 16, h = 20, carved = true }),
	},
	tunnelH = 18,
	features = {
		-- the Gate of the Deep: the gutter of molten metal along the south wall into a crack under the west wall
		{
			kind = "stream",
			points = { -224, 27, -250, 28, -272, 25, -284, 20 },
			width = 3,
			level = -1.25,
			drop = 0,
			depth = 0,
			liquid = "lava",
		},
		-- the Great Forge: the rune ring under the Crucible, the smoke hole, four forge bays with their troughs
		{
			kind = "ring",
			x = -100,
			z = 0,
			bands = { band(14, 18, "Cobblestone"), band(30, 34, "Cobblestone") },
			spokes = { n = 8, width = 2, material = "Slate", from = 18, to = 30 },
		},
		{ kind = "skyhole", x = -100, z = 0, r = 6 },
		{ kind = "niche", x = -50.5, z = -49.5, r = 16, h = 30, plan = "rect", hx = 11, hz = 11, rot = 45 },
		{ kind = "niche", x = -149.5, z = -49.5, r = 16, h = 30, plan = "rect", hx = 11, hz = 11, rot = 45 },
		{ kind = "niche", x = -50.5, z = 49.5, r = 16, h = 30, plan = "rect", hx = 11, hz = 11, rot = 45 },
		{ kind = "niche", x = -149.5, z = 49.5, r = 16, h = 30, plan = "rect", hx = 11, hz = 11, rot = 45 },
		{ kind = "pool", x = -47.7, z = -52.3, r = 2.5, level = -1.25, depth = 0, liquid = "lava" },
		{ kind = "pool", x = -152.3, z = -52.3, r = 2.5, level = -1.25, depth = 0, liquid = "lava" },
		{ kind = "pool", x = -47.7, z = 52.3, r = 2.5, level = -1.25, depth = 0, liquid = "lava" },
		{ kind = "pool", x = -152.3, z = 52.3, r = 2.5, level = -1.25, depth = 0, liquid = "lava" },
		-- the River of Fire in two canyons under the bridges of tunnels 2-3 and 2-4
		{
			kind = "stream",
			points = { -185, -92, -140, -95, -100, -92, -60, -90, -22, -94 },
			width = 12,
			level = -10,
			drop = 0,
			depth = 0,
			liquid = "lava",
			bank = 16,
			rise = 6,
			roof = 22,
		},
		{
			kind = "stream",
			points = { -185, 92, -140, 95, -100, 92, -60, 90, -22, 94 },
			width = 12,
			level = -10,
			drop = 0,
			depth = 0,
			liquid = "lava",
			bank = 16,
			rise = 6,
			roof = 22,
		},
		{ kind = "bridge", ax = -100, az = -66, bx = -100, bz = -118, width = 10 },
		{ kind = "bridge", ax = -100, az = 66, bx = -100, bz = 118, width = 10 },
		{ kind = "lavafall", x = -190, z = -92, top = 12, rot = 90 },
		{ kind = "lavafall", x = -190, z = 92, top = 12, rot = 90 },
		-- the Gullet: the lake of lava in the gallery north of the room
		{ kind = "niche", x = -104, z = -220, r = 37, h = 58, dy = -6 },
		{ kind = "pool", x = -104, z = -223, r = 21, level = -7.25, depth = 0, ragged = 3, liquid = "lava" },
		-- the Smelter: the cascade of metal from the tilted crucible, the gutter to the moulds in the west gallery
		{ kind = "niche", x = -100, z = 226, r = 34, h = 60, dy = -6 },
		{ kind = "niche", x = -148, z = 222, r = 20, h = 22, dy = -6 },
		{ kind = "pool", x = -100, z = 219, r = 8.5, level = -7.25, depth = 0, liquid = "lava" },
		{
			kind = "stream",
			points = { -106, 220, -130, 219, -160, 222 },
			width = 3,
			level = -7.25,
			drop = 0,
			depth = 0,
			liquid = "lava",
		},
		{ kind = "lavafall", x = -72, z = 238, top = 20, rot = 180 },
		-- the Golem Foundry: the casting pit in the north-east niche
		{ kind = "niche", x = 102, z = -188, r = 14, h = 22, dy = 4 },
		{ kind = "pool", x = 103, z = -190, r = 7, level = 2.75, depth = 0, liquid = "lava" },
		-- the Heart of the Forge: the First Smith's anvil on its dais (north niche), the bowl of metal (south niche)
		{ kind = "niche", x = 110, z = -56, r = 17, h = 30, plan = "rect", hx = 12, hz = 13 },
		{ kind = "dais", x = 110, z = -58, r = 6, h = 3, dir = 90 },
		{ kind = "niche", x = 110, z = 56, r = 17, h = 30, plan = "rect", hx = 12, hz = 13 },
		{ kind = "pool", x = 110, z = 54, r = 4.5, level = -1.25, depth = 0, liquid = "lava" },
		-- the Antechamber: two gutters of lava flowing east under the gate
		{
			kind = "stream",
			points = { 202, -30, 240, -31, 278, -28 },
			width = 4,
			level = -1.25,
			drop = 0,
			depth = 0,
			liquid = "lava",
		},
		{
			kind = "stream",
			points = { 202, 30, 240, 31, 278, 28 },
			width = 4,
			level = -1.25,
			drop = 0,
			depth = 0,
			liquid = "lava",
		},
		-- R03 (art/zespol/jaskinie/kuznia): the apse of the unfinished golem behind the north wall of the Foundry
		{ kind = "niche", x = 60, z = -198, r = 18, h = 42, dy = 4, plan = "rect", hx = 17, hz = 9 },
	},
}

-- Azgor's Furnace (boss 70): the flat basalt circle of the fight ringed by a moat of lava, open to the south where the
-- causeway leads in from the niche; the Maw of the Furnace in the north niche (bossy-R06: grown for the Blender face,
-- Data/CaveModels, which pours the lava into the moat); unreachable ledges east and west behind the moat. Azgor's phase 3 disc (r 64, ring to 74) lies on the flat floor.
byMap.dungeon_ashen = {
	theme = "Furnace",
	wall = { amp = 2, scale = 30 },
	ceiling = { amp = 1.5, scale = 26 },
	materials = { wall = "Basalt", floor = "Basalt", accent = "Slate", bed = "Salt" },
	extraRooms = {
		extra({ x = 0, z = -10, r = 120, h = 66, role = "arena", decor = "forge" }),
		extra({ x = 0, z = 72, r = 20, h = 22, role = "entrance", flat = true, decor = "forge" }),
		extra({ x = 0, z = -116, r = 50, h = 78, role = "furnace", decor = "forge", still = true }),
	},
	features = {
		{ kind = "ring", x = 0, z = -10, bands = { band(66, 74, "Slate") } },
		{ kind = "moat", x = 0, z = -10, inner = 82, outer = 96, level = -1.25, gap = { width = 68, dir = 90 } },
		-- the unreachable ledges east and west behind the moat
		{
			kind = "terrace",
			x = 0,
			z = -10,
			r = 118,
			inner = 102,
			dy = 12,
			blend = 1.5,
			gaps = { { 40, 140 }, { 232, 308 } },
			unreachable = true,
		},
		-- room for the pipes from the Maw to the smiths' ledges where the two vaults meet
		{ kind = "chimney", x = -62, z = -110, r = 20, h = 52, blend = 10 },
		{ kind = "chimney", x = 62, z = -110, r = 20, h = 52, blend = 10 },
	},
	arena = { x = 0, z = -10, r = 74 },
}

-- S51 ----------------------------------------------------------------------------------------------------------------

-- Ice Grotto (74-83): ice burrows of the yeti under the Yeti Slopes, melted and clawed into the glacier; wolves in a
-- side burrow, harpies in the chimney. Light comes from the ice; one warm lantern of the trappers by the entrance.
byMap.frostpeak_grotto = {
	theme = "Grotto",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	edgeFloors = true,
	wall = { amp = 12, scale = 24 },
	ceiling = { amp = 3, scale = 20 },
	-- jaskinie R04: snow on the ground between walls of blue ice without bands (it was one pale colour everywhere)
	materials = { wall = "Glacier", floor = "Snow", accent = "Glacier", bed = "Salt" },
	wiggle = 6,
	rooms = {
		room({ role = "entrance", decor = "icecave", plan = "octagon", flat = true, h = 22 }), -- straight faces: the exit stays flat
		room({ role = "icefalls", decor = "icecave", h = 42 }),
		room({ role = "chimney", decor = "harpynest", h = 40 }),
		room({ role = "kingden", decor = "yetiden", dy = 4, h = 36 }),
		room({ role = "wolfden", decor = "wolfden", dy = -3, h = 23 }),
	},
	features = {
		-- the Mouth of Icicles: a drift blown in from the exit
		{ kind = "drift", x = -200, z = -16, r = 10, h = 3 },
		-- the Hall of Icefalls: a small one by the yeti's old ice hole; the three great ones stand opposite the way in
		-- (jaskinie R04), the biggest at the end of the list
		{ kind = "niche", x = -95, z = -46, r = 11, h = 30 },
		{ kind = "niche", x = -56, z = -38, r = 13, h = 44 },
		{ kind = "niche", x = -107, z = 60, r = 11, h = 30 },
		{
			kind = "icefall",
			x = -95,
			z = -48,
			w = 16,
			top = 28,
			pool = 7,
			hole = { x = -90, z = -42, r = 2.5 },
			yaw = 0,
		},
		{ kind = "icefall", x = -58, z = -40, w = 18, top = 36, pool = 6, yaw = 330 },
		{ kind = "icefall", x = -38, z = 6, w = 16, top = 34, pool = 6, yaw = 270 },
		-- the Harpies' Chimney: a crack to the sky with a drift under it, unreachable ledges; the great shaft is at the end
		{ kind = "skyhole", x = 20, z = 80, r = 4.5 },
		{ kind = "drift", x = 20, z = 82, r = 9, h = 2 },
		{ kind = "terrace", x = -29, z = 59, r = 9, dy = 12, blend = 1.5, unreachable = true },
		{ kind = "terrace", x = 68, z = 74, r = 9, dy = 12, blend = 1.5, unreachable = true },
		{ kind = "terrace", x = 50, z = 95, r = 9, dy = 12, blend = 1.5, unreachable = true },
		-- the Mountain King's Den: the throne niche with its dais, the wall of ice with the frozen mammoth
		{ kind = "niche", x = 172, z = -14, r = 15, h = 36, dy = 4 },
		{ kind = "dais", x = 175, z = -14, r = 5, h = 2, dir = 180 },
		{ kind = "window", x = 168, z = 26, w = 24, h = 22, yaw = 225 },
		-- the Wolf Den: four burrows in the walls, a frozen brook across the floor
		{ kind = "niche", x = -22, z = -70, r = 5, h = 10, dy = -3 },
		{ kind = "niche", x = 5, z = -104, r = 5, h = 10, dy = -3 },
		{ kind = "niche", x = 52, z = -90, r = 5, h = 10, dy = -3 },
		{ kind = "niche", x = 58, z = -62, r = 5, h = 10, dy = -3 },
		{
			kind = "paint",
			points = { 22, -106, 14, -92, 20, -78, 14, -62, 2, -52, -8, -40 },
			width = 6,
			material = "Ice",
		},
		-- jaskinie R04, always last: a niche's noise seed is its index in this list
		{ kind = "niche", x = -36, z = -15, r = 18, h = 45 }, -- the great fall
		{ kind = "niche", x = -36, z = 7, r = 10, h = 42 }, -- the right fall
		{ kind = "niche", x = 66, z = 80, r = 18, h = 52 }, -- the shaft
		{ kind = "niche", x = 162, z = 22, r = 14, h = 34, dy = 4 }, -- the wall with the mammoth
		{ kind = "niche", x = 22, z = -103, r = 23, h = 44, dy = -3 }, -- the pack's great burrow
		{ kind = "skyhole", x = 67, z = 79, r = 11 },
		{
			kind = "icefall",
			x = -40,
			z = -18,
			w = 26,
			top = 38,
			pool = 7,
			hole = { x = -61.5, z = -28, r = 3 },
			yaw = 292,
		},
		-- the frozen lake from the falls over half of the hall, ragged
		{ kind = "paint", points = { -46, -16, -62, -8, -80, 2, -96, 6 }, width = 26, material = "Ice" },
		{ kind = "paint", points = { -58, -32, -74, -22, -92, -12 }, width = 15, material = "Ice" },
		{ kind = "paint", points = { -48, 4, -66, 14, -84, 22 }, width = 14, material = "Ice" },
		-- the ice before the mammoth and round the throne
		{ kind = "paint", points = { 158, 18, 148, 8, 138, 4 }, width = 13, material = "Ice" },
		-- 2026-12-24: the wolves have worn the snow of their den down to the rock and to old ice (it was one white floor)
		{ kind = "paint", points = { 43, -78, 37, -85, 29, -87 }, width = 5, material = "Slate" },
		{ kind = "paint", points = { -10, -84, -3, -78, 2, -70 }, width = 6, material = "Slate" },
		{ kind = "paint", points = { 34, -54, 26, -58, 20, -52 }, width = 6, material = "Slate" },
		{ kind = "paint", points = { 47, -62, 39, -66, 33, -72 }, width = 8, material = "Ice" },
		{ kind = "paint", points = { -6, -58, -2, -64, 6, -62 }, width = 5, material = "Glacier" },
		-- jaskinie R09, last again: room for the harpies' tree opposite their chimney
		{ kind = "niche", x = 3, z = 14, r = 7.5, h = 46 },
	},
}

-- Frozen Hold (83-92): the fortress of the Ice Guard swallowed by the glacier; the knights froze and still keep watch,
-- giants broke in through breaches, elementals are born of the glacier's crystals. Straight walls and paving, on one
-- side always the pressing ice; vaulted masonry corridors 22 studs high (giant-sized doors).
byMap.frostpeak_hold = {
	theme = "Hold",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	edgeFloors = true,
	masonry = true,
	tunnelH = 22,
	wall = { amp = 0, scale = 30 },
	ceiling = { amp = 2, scale = 26 },
	materials = { wall = "Slate", floor = "Cobblestone", accent = "Slate", bed = "Salt" },
	rooms = {
		room({ role = "gatehouse", decor = "fortress", plan = "rect", hx = 36, hz = 30, ceil = "vault", h = 30 }),
		room({ role = "breach", decor = "fortress", plan = "rect", hx = 52, hz = 50, ceil = "vault", h = 52 }),
		room({ role = "courtyard", decor = "crystal", plan = "octagon", h = 56, floor = "Pavement" }),
		room({
			role = "chapel",
			decor = "fortress",
			plan = "rect",
			hx = 45,
			hz = 56,
			ceil = "vault",
			h = 47,
			floor = "Pavement",
		}),
		room({ role = "barracks", decor = "fortress", plan = "rect", hx = 50, hz = 48, ceil = "vault", h = 34 }),
		room({
			role = "commandery",
			decor = "fortress",
			plan = "rect",
			hx = 56,
			hz = 46,
			ceil = "vault",
			h = 40,
			dy = 2,
			floor = "Pavement",
		}),
	},
	features = {
		-- the Gate under the Ice: the glacier breaks the north wall
		{ kind = "icewall", x = -185, z = -24, r = 8, h = 2 },
		-- the Giants' Breach: the frozen wave of the glacier through the south-east wall, a drift at its foot
		{ kind = "icewall", x = -58, z = 106, r = 12, h = 2 },
		{ kind = "drift", x = -66, z = 98, r = 6, h = 1 },
		-- the Courtyard under the Glacier: the slit in the glacier's vault, the rays of frost in the paving
		{ kind = "skyhole", points = { -22, -5, 36, -5 }, width = 4 },
		{
			kind = "ring",
			x = 7,
			z = -5,
			bands = { band(4, 8, "Pavement") }, -- R04: the frost flower of the floor is a model (cave_hold_rosette)
		},
		-- the Chapel of Eternal Winter: the ice windows, the order's sign in the paving (R04: no dais, a worldly hall of oaths)
		{ kind = "drift", x = 141, z = -80, r = 6, h = 1.6 },
		{ kind = "window", x = 130, z = -81, w = 10, h = 16, yaw = 0 },
		{ kind = "window", x = 173, z = -12, w = 10, h = 16, yaw = 270 },
		{ kind = "ring", x = 130, z = -26, bands = { band(6, 10, "Pavement") } },
		-- the Barracks: the north wall broken by the giants into the glacier
		{ kind = "icewall", x = -110, z = -111, r = 6, h = 1 },
		-- the Commander's Hall: the high chair on its dais, the Wall of the Fallen (half the hall swallowed by ice)
		{ kind = "dais", x = 208, z = 95, r = 4, h = 2, dir = 180 },
		{
			kind = "icewall",
			x = 114,
			z = 100,
			r = 6,
			h = 1,
			windows = { { x = 112, z = 100, w = 14, h = 14, yaw = 90 } },
		},
		-- R04 (last, the number of a feature seeds its noise): the glacier behind the broken walls. The giants' wave, the
		-- swallowed keep of the courtyard, the shield wall and the sword in the chapel, the breach of the barracks, the
		-- Wall of the Fallen (south wall of the commandery), the giants' camp
		{ kind = "niche", x = -51, z = 103, r = 34, h = 50, plan = "rect", hx = 31, hz = 14, rot = 45, ceil = "vault" },
		{ kind = "niche", x = 48, z = -46, r = 26, h = 48, plan = "rect", hx = 24, hz = 14, rot = -45, ceil = "vault" },
		{ kind = "niche", x = 177, z = -26, r = 42, h = 40, plan = "rect", hx = 10, hz = 42, ceil = "vault" },
		{ kind = "niche", x = 130, z = -84, r = 22, h = 26, plan = "rect", hx = 16, hz = 8, ceil = "vault" },
		{ kind = "niche", x = -110, z = -111, r = 26, h = 53, plan = "rect", hx = 31, hz = 26 }, -- koszary v5: the wall of the breach stands 60 high
		{ kind = "niche", x = 158, z = 146, r = 32, h = 34, plan = "rect", hx = 31, hz = 10, dy = 2, ceil = "vault" },
		{ kind = "niche", x = -105, z = 114, r = 26, h = 28, plan = "rect", hx = 23, hz = 12, rot = 9, ceil = "vault" },
	},
}

-- Heart of the Glacier (92-100, boss cave): the inside of the glacier where the dragons sleep. The Dragon's Way (rooms
-- 1 -> 2 -> 7 -> 8 and their tunnels on z = 0) runs straight from the respawn to the red gate; the loops are the round
-- tunnels of the wyrms. The crystals' veins beat with one heart (every 2.4 s).
byMap.frostpeak_cave = {
	theme = "Heart",
	scale = 1.35, -- S134h: bigger caves (Logic/CavePlan)
	wall = { amp = 8, scale = 26 },
	ceiling = { amp = 3, scale = 22 },
	materials = { wall = "Glacier", floor = "Ice", accent = "Glacier", bed = "Salt" },
	wiggle = 4,
	rooms = {
		room({
			role = "crevasse",
			decor = "icecave",
			plan = "rect",
			hx = 42,
			hz = 26,
			flat = true,
			h = 36,
			floor = "Snow",
		}),
		room({ role = "crystalhall", decor = "crystal", h = 52 }),
		room({ role = "hatchery", decor = "dragon", dy = -2, h = 34 }),
		room({ role = "organ", decor = "icecave", h = 40 }),
		room({ role = "burrows", decor = "icecave", h = 32 }),
		room({ role = "hoard", decor = "hoard", h = 34 }),
		room({ role = "ribcage", decor = "dragon", h = 54 }),
		room({ role = "antechamber", decor = "dragon", plan = "rect", hx = 52, hz = 40, ceil = "vault", h = 34 }),
	},
	tunnels = {
		tunnel({ ax = -215, az = 0, bx = -170, bz = 0, w = 22, h = 24, straight = true }),
		tunnel({ ax = -110, az = -65, bx = -110, bz = -135, w = 18, h = 18, profile = "bore" }),
		tunnel({ ax = -110, az = 65, bx = -110, bz = 135, w = 18, h = 18, profile = "bore" }),
		tunnel({ ax = -65, az = -170, bx = 20, bz = -155, w = 18, h = 18, profile = "bore" }),
		tunnel({ ax = -65, az = 170, bx = 20, bz = 155, w = 18, h = 18, profile = "bore" }),
		tunnel({ ax = 60, az = -105, bx = 90, bz = -45, w = 18, h = 18, profile = "bore" }),
		tunnel({ ax = 60, az = 105, bx = 90, bz = 45, w = 18, h = 18, profile = "bore" }),
		tunnel({ ax = -35, az = 0, bx = 60, bz = 0, w = 22, h = 34, straight = true }), -- high: the skull is seen from the far threshold
		tunnel({ ax = 160, az = 0, bx = 200, bz = 0, w = 22, h = 24, straight = true }),
	},
	tunnelH = 20,
	features = {
		-- the Crevasse: the walls narrow up into a slit of sky along the axis
		{ kind = "skyhole", points = { -282, 1, -264, -2, -244, 2, -222, -1 }, width = 4 },
		-- the Crystal Hall: the four colossal crystals are models now (art/zespol/jaskinie/serce): no rock shafts, the
		-- entries stay because the number of a feature seeds its noise
		{ kind = "pillar", x = -60, z = -40, r = 0 },
		{ kind = "pillar", x = -60, z = 40, r = 0 },
		{ kind = "pillar", x = -140, z = -40, r = 0 },
		{ kind = "pillar", x = -140, z = 40, r = 0 },
		-- the Hatchery: ice niches with the dragons' eggs
		{ kind = "niche", x = -110, z = -224, r = 27, h = 44, dy = -2 },
		{ kind = "niche", x = -154, z = -202, r = 9, h = 14, dy = -2 },
		{ kind = "niche", x = -68, z = -212, r = 9, h = 14, dy = -2 },
		-- the Ice Organ: curtains of giant icicles and a frozen waterfall by the south wall
		{ kind = "niche", x = -110, z = 228, r = 22, h = 40 },
		{ kind = "icefall", x = -110, z = 232, w = 16, top = 26, pool = 6, yaw = 180 },
		{ kind = "stalagmites", x = -125, z = 226, r = 5, spacing = 5, height = 7, material = "Ice" },
		{ kind = "stalagmites", x = -95, z = 226, r = 5, spacing = 5, height = 7, material = "Ice" },
		-- the Wyrm Burrows: round blind burrows in the walls
		{ kind = "niche", x = 60, z = -196, r = 5, h = 10 },
		{ kind = "niche", x = 97, z = -121, r = 7, h = 14 },
		{ kind = "niche", x = 107, z = -156, r = 21, h = 36 },
		{ kind = "niche", x = 24, z = -187, r = 14, h = 27 },
		-- the Ice Hoard: the bay of the great heap, in sight of both ways in
		{ kind = "niche", x = 90, z = 185, r = 23, h = 44 },
		-- the Dragon's Ribs: room at both sides of the way for the skull's lower jaw
		{ kind = "niche", x = 158, z = -18, r = 8, h = 30 },
		{ kind = "niche", x = 158, z = 18, r = 8, h = 30 },
		-- drifts of snow by the walls (none on the Dragon's Way, z = 0)
		{ kind = "drift", x = -128, z = -62, r = 17, h = 1.6 },
		{ kind = "drift", x = -92, z = 66, r = 17, h = 1.6 },
		{ kind = "drift", x = -52, z = -58, r = 14, h = 1.3 },
		{ kind = "drift", x = -150, z = 52, r = 15, h = 1.4 },
		{ kind = "drift", x = -104, z = 28, r = 12, h = 0.7 },
		{ kind = "drift", x = -128, z = -24, r = 11, h = 0.6 },
		{ kind = "drift", x = -140, z = -150, r = 13, h = 1.2 },
		{ kind = "drift", x = -84, z = -212, r = 13, h = 1 },
		{ kind = "drift", x = -76, z = 150, r = 13, h = 1.2 },
		{ kind = "drift", x = -142, z = 206, r = 13, h = 1.2 },
		{ kind = "drift", x = 28, z = -128, r = 13, h = 1.1 },
		{ kind = "drift", x = 90, z = -168, r = 13, h = 1 },
		{ kind = "drift", x = 34, z = 176, r = 13, h = 1 },
		{ kind = "drift", x = 84, z = 128, r = 12, h = 1 },
		{ kind = "drift", x = 88, z = 40, r = 13, h = 1.3 },
		{ kind = "drift", x = 126, z = -42, r = 13, h = 1.3 },
		{ kind = "drift", x = 100, z = -32, r = 10, h = 0.7 },
		{ kind = "drift", x = 212, z = 24, r = 12, h = 0.8 },
		{ kind = "drift", x = 262, z = -26, r = 12, h = 0.8 },
		-- the four colossal crystals stand half in the rock: a hollow behind each, so that one looks deep into them; the ship's bow;
		-- the vault over the dragon's skull and its horns
		{ kind = "niche", x = -46, z = 40, r = 15, h = 46 },
		{ kind = "niche", x = -46, z = -40, r = 15, h = 46 },
		{ kind = "niche", x = -154, z = 40, r = 15, h = 46 },
		{ kind = "niche", x = -154, z = -40, r = 15, h = 46 },
		{ kind = "niche", x = 27, z = 184, r = 10, h = 24 },
		{ kind = "niche", x = 148, z = 0, r = 21, h = 52 },
		-- snow behind the monsters of the Hatchery: they are of the ice's own colour
		{ kind = "drift", x = -132, z = -182, r = 15, h = 0.5 },
		-- R09: the bay of the ice wall in the Hoard (the one by the Organ has none: it would swallow the ore vein beside it)
		{ kind = "niche", x = 30, z = 116, r = 16, h = 26 },
	},
}

-- Vaelgrath's Lair (boss 100): the frozen lair of the dragon: the flat ice of the fight with four braziers (the only
-- warm light), a crown of ice spikes behind the circle, the frozen hoard and predecessors, the nest on an unreachable
-- ledge under a hole in the dome.
byMap.dungeon_frostpeak = {
	theme = "DragonLair",
	wall = { amp = 1, scale = 30 },
	ceiling = { amp = 1.5, scale = 26 },
	materials = { wall = "Glacier", floor = "Ice", accent = "Slate", bed = "Salt" },
	extraRooms = {
		extra({ x = 0, z = -10, r = 118, h = 66, role = "arena", decor = "dragon", floor = "Ice" }),
		extra({ x = 0, z = 72, r = 20, h = 24, role = "entrance", flat = true, decor = "dragon", floor = "Ice" }),
		-- bossy-R06: the apse of the ancestor's skull: flat, with steep walls (a dome or a soft wall would cut its horns),
		-- to z -175: inside the written terrain (184)
		extra({
			x = 0,
			z = -100,
			r = 74,
			h = 92,
			role = "apse",
			decor = "dragon",
			floor = "Ice",
			flat = true,
			still = true,
			edge = 3,
		}),
	},
	features = {
		{ kind = "ring", x = 0, z = -10, spokes = { n = 10, width = 2, material = "Glacier", from = 4, to = 72 } },
		-- the nest on the unreachable ledge in the north and the hole in the dome over it
		{
			kind = "terrace",
			x = 0,
			z = -10,
			r = 176,
			inner = 96,
			dy = 12,
			blend = 1.5,
			gaps = { { 330, 210 } },
			unreachable = true,
		},
		{ kind = "skyhole", x = 0, z = -110, r = 11 },
	},
	arena = { x = 0, z = -10, r = 74 },
	-- the four braziers (the same points as World/Layouts/dungeon_frostpeak and Vaelgrath's script + (0, -10))
	braziers = { { -32, -32 }, { 32, -32 }, { -32, 28 }, { 32, 28 } },
}

return table.freeze({
	byMap = byMap,
	ROLES = ROLES,
})
