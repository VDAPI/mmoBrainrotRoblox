--!strict
-- The watch over the fields (owner 2026-12-17: "guards keep watch over the grain round the city, so it shows the
-- fields are guarded from the Meadows' monsters"; docs/zespol/swiat/PLAN.md §14 "Straż pól"). Three watch sites stand
-- where the farmland round the city (Data/Farmland, Logic/Farmland) meets the wild Meadows, on the roads that leave the
-- fields for the hunting grounds:
--   * kupiecka  the Merchant Road out of Brama Kupiecka, at the city square's east edge: the last field before the
--               Meadows' canyon and Polana Królików (the Map Stone's place "watch:kupiecka", Logic/StonePlaces);
--   * wawozu    Podgórze's road to Wilczy Wąwóz (the Wolf Gorge into Duskwood) where it leaves the last strips north
--               of the city;
--   * wilcza    Mill Vale's Wolf Road where it leaves the last strips for Wilcze Wzgórza (the wolf den, the saddle).
-- Each site has a watchtower (the Blender model `world_field_tower_01` once imported, Data/WorldModels; until then a
-- small timber placeholder, World/FieldWatchPosts, or nothing), guards standing at the gate posts and one guard walking
-- a loop along the field's edge, pausing at its posts. World studs (the city stands at the world's origin); `facing`
-- and `rot` as Data/Npcs (degrees, 0 looks north (-z), 90 west, 180 south, 270 east).
-- Read through Logic/FieldWatch; the guards are Data/Npcs figures (decoration, no dialog), FieldWatchService (server:
-- the alarm and driving monsters out of the belt) and FieldWatchController (client: the patrols' walk, lanterns, the
-- alarm's horn and shout). RULES are balance numbers (tools/balance_reasons.luau, "FieldWatch:*").

export type Point = { number } -- { x, z } world studs
export type Post = { x: number, z: number, facing: number }
export type Patrol = {
	points: { Point }, -- a closed loop (the last point walks back to the first)
	pauses: { number }, -- seconds standing at each point (0 = walks on); the guard looks out at a pause
	looks: { number }, -- facing at each point's pause (degrees)
}
export type Site = {
	id: string,
	map: string, -- the map the site belongs to (Data/Maps; a land's sites belong to its map, Data/Lands)
	nameKey: string,
	tower: { x: number, z: number, rot: number }, -- the tower's foot centre; rot: its gate faces (-sin rot, -cos rot)
	model: string, -- the Blender kit model of the tower (Data/WorldModels once imported)
	watch: Point, -- the point the watch looks out from (the alarm's range is measured from it)
	-- the Map Stone's place at this site (Logic/StonePlaces kind "watch"): the landing point and the point it faces
	stone: { x: number, z: number, lookX: number, lookZ: number }?,
	posts: { Post }, -- guards standing at the gate
	patrols: { Patrol }, -- guards walking the field's edge
}

local FieldWatch = {}

FieldWatch.MODEL = "world_field_tower_01"

-- Balance and pace (tools/balance_reasons.luau "FieldWatch:*").
FieldWatch.RULES = table.freeze({
	-- a site wakes when a player comes this close to its watch point (the server's checks run, the client walks the
	-- patrols) and sleeps past sleepRadius (hysteresis)
	wakeRadius = 260,
	sleepRadius = 320,
	-- seconds between two server checks of the awake sites
	checkEvery = 1,
	-- a monster this close (flat studs) to a site's watch point raises the alarm: the horn, a shout, the guards turn
	alertRange = 110,
	-- seconds before the same site sounds again
	alarmCooldown = 25,
	-- the farmland belt: within this many studs of a crop strip
	beltPad = 16,
	-- a monster in the belt with a guard this close is driven back home (its leash return)
	driveRange = 40,
	-- ... unless a player hit it within this many seconds (the fight and its kill stay the player's)
	playerGrace = 8,
	-- the patrols' walk (studs per second; a player runs 16)
	patrolSpeed = 4,
	-- seconds the guards keep looking at the alarm's monster
	alarmLook = 6,
})

local SITES: { Site } = {
	{
		id = "kupiecka",
		map = "city",
		nameKey = "fieldwatch.kupiecka.name",
		-- south of the Merchant Road's cutting, 44 studs east of the last oat strip; the gate to the road (north)
		tower = { x = 572, z = 100, rot = 0 },
		model = FieldWatch.MODEL,
		watch = { 584, 70 },
		stone = { x = 566, z = 78, lookX = 572, lookZ = 100 },
		posts = {
			{ x = 556, z = 26, facing = 270 }, -- the road's north shoulder, looking down the road to the Meadows
			{ x = 560, z = 70, facing = 270 }, -- its south shoulder, by the tower
		},
		patrols = {
			{
				-- along the east edge of the ring's fields: the road, the strip ends, the far post, back
				points = { { 548, 82 }, { 552, 160 }, { 560, 236 }, { 556, 160 } },
				pauses = { 8, 0, 7, 0 },
				looks = { 270, 0, 270, 0 },
			},
		},
	},
	{
		id = "wawozu",
		map = "meadows",
		nameKey = "fieldwatch.wawozu.name",
		-- Podgórze (Data/Lands foothills): east of the Wolf Gorge's road (Data/WorldWays wilczy_wawoz) where it leaves
		-- the last strips north of the city for the canyon into Duskwood; the gate to the road (west)
		tower = { x = -482, z = -786, rot = 90 },
		model = FieldWatch.MODEL,
		watch = { -512, -814 },
		posts = {
			{ x = -512, z = -792, facing = 10 }, -- both shoulders of the road, looking up to the canyon
			{ x = -556, z = -786, facing = 10 },
		},
		patrols = {
			{
				-- along the north edge of Podgórze's fields
				points = { { -500, -772 }, { -440, -766 }, { -380, -768 }, { -440, -766 } },
				pauses = { 8, 0, 7, 0 },
				looks = { 10, 0, 0, 0 },
			},
		},
	},
	{
		id = "wilcza",
		map = "meadows",
		nameKey = "fieldwatch.wilcza.name",
		-- Mill Vale (Data/Lands millvale): east of the Wolf Road where it leaves the last strips for Wilcze Wzgórza; the
		-- gate to the road (west)
		tower = { x = -708, z = 806, rot = 90 },
		model = FieldWatch.MODEL,
		watch = { -740, 820 },
		posts = {
			{ x = -746, z = 790, facing = 135 }, -- both shoulders of the Wolf Road, looking to the saddle and the den
			{ x = -722, z = 800, facing = 135 },
		},
		patrols = {
			{
				points = { { -728, 814 }, { -680, 798 }, { -634, 800 }, { -680, 798 } },
				pauses = { 8, 0, 7, 0 },
				looks = { 135, 0, 180, 0 },
			},
		},
	},
}

FieldWatch.SITES = SITES
for _, site in SITES do
	table.freeze(site)
end
table.freeze(SITES)

return table.freeze(FieldWatch)
