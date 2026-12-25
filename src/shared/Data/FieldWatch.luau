--!strict
-- The watch over the fields (owner 2026-12-17: "guards keep watch over the grain round the city, so it shows the
-- fields are guarded from the Meadows' monsters"; docs/zespol/swiat/PLAN.md §14 "Straż pól"). Three watch sites stand
-- where the farmland round the city (Data/Farmland, Logic/Farmland) meets the wild Meadows, on the roads that leave the
-- fields for the hunting grounds:
--   * kupiecka  the Merchant Road out of Brama Kupiecka, at the city square's east edge: the last field before the
--               Meadows' canyon and Polana Królików (the Map Stone's place "watch:kupiecka", Logic/StonePlaces);
--   * wawozu    Podgórze's valley road where it leaves Kamionka's strips (north of the city) for the bridge, the wild
--               meadow west of the river and Wilczy Wąwóz (the Wolf Gorge into Duskwood);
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

-- R06 (2026-12-17): the Blender watchtower (Data/WorldModels role "watch") stands at every site: its gate across the
-- road where it leaves the fields (the fields' side, Blender -Y, towards the city), its walls closing the road's floor
-- either side, the tower beside the road. `tower` is the tower piece's foot (its origin) and turn, the posts stand
-- just behind the gate's pillars on the Meadows' side, the Merchant Road's Map Stone place before the model's teleport
-- stone (tests/fieldwatch.spec keeps them on the model).
local SITES: { Site } = {
	{
		id = "kupiecka",
		map = "city",
		nameKey = "fieldwatch.kupiecka.name",
		-- the gate across the Merchant Road's straight between the last oat strips and the cutting (550.5, 46), the tower
		-- north of the road, the shelter and the hay cart south of it, the teleport stone on the fields' side
		tower = { x = 557.2, z = 21.3, rot = 79.32 },
		model = FieldWatch.MODEL,
		watch = { 566.2, 49 },
		-- before the model's teleport stone (Blender -38, -12), facing the tower
		stone = { x = 539.4, z = 13.4, lookX = 557.2, lookZ = 21.3 },
		posts = {
			{ x = 556.7, z = 37.4, facing = 259 }, -- behind the gate's pillars, looking down the road to the Meadows
			{ x = 553.1, z = 56.3, facing = 259 },
		},
		patrols = {
			{
				-- from the gate's south wall along the east edge of the ring's fields to the far post, back
				points = { { 550.8, 76.6 }, { 552, 150 }, { 558, 212 }, { 555, 150 } },
				pauses = { 8, 0, 7, 0 },
				looks = { 259, 0, 270, 0 },
			},
		},
	},
	{
		id = "wawozu",
		map = "meadows",
		nameKey = "fieldwatch.wawozu.name",
		-- Podgórze (Data/Lands foothills): the valley road where it leaves Kamionka's fields west for the bridge, the
		-- meadow of the hunting ground meadows_foothills and Wilczy Wąwóz; the gate across it (40, -765.8), its
		-- Meadows' side to the river, the tower south of the road (2026-12-25: moved here from (-486, -756), when the
		-- strips west of the river gave way to the hunting ground)
		tower = { x = 37.4, z = -740.3, rot = 268.6 },
		model = FieldWatch.MODEL,
		watch = { 24.0, -766.2 },
		posts = {
			{ x = 35.3, z = -756.3, facing = 89 }, -- behind the gate's pillars, looking over the bridge to the meadow
			{ x = 35.8, z = -775.5, facing = 89 },
		},
		patrols = {
			{
				-- from the tower south along the west edge of Kamionka's fields to the city's ridge, back
				points = { { 51, -712 }, { 50, -680 }, { 53, -642 }, { 50, -680 } },
				pauses = { 8, 0, 7, 0 },
				looks = { 89, 0, 89, 0 },
			},
		},
	},
	{
		id = "wilcza",
		map = "meadows",
		nameKey = "fieldwatch.wilcza.name",
		-- Mill Vale (Data/Lands millvale): the gate across the Wolf Road (-733.6, 800) where it leaves the last strips
		-- for Wilcze Wzgórza, its Meadows' side south to the saddle and the den, the tower east of the road
		tower = { x = -708.9, z = 793.2, rot = 19.8 },
		model = FieldWatch.MODEL,
		watch = { -728.2, 815.1 },
		posts = {
			{ x = -723, z = 801, facing = 200 }, -- behind the gate's pillars, looking to the saddle and the den
			{ x = -741.1, z = 807.5, facing = 200 },
		},
		patrols = {
			{
				points = { { -693.9, 792.1 }, { -680, 798 }, { -634, 800 }, { -680, 798 } },
				pauses = { 8, 0, 7, 0 },
				looks = { 200, 0, 180, 0 },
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
