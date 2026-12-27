--!strict
-- W12: the land beyond the edge of a map (docs/wyglad/MAPY.md "Horyzont", docs/wyglad/mapy/miasto.md Z3): a ring of
-- silhouettes the client builds from parts (Logic/HorizonGen, client/Controllers/HorizonController), no collision, no
-- server parts, facing the neighbouring regions so the horizon tells which gate leads where, and no grey band where the
-- terrain ends. Looks only.
--
-- Angles are compass degrees around the map's centre: 0 = north (-Z), 90 = east (+X), 180 = south (+Z), 270 = west
-- (-X); an arc may pass 360 (from 315 to 405 = the north quarter). Distances in studs from the centre.

export type Range = { number } -- { min, max }

export type Arc = {
	from: number,
	to: number,
	kind: "hills" | "pines" | "rocks" | "peaks" | "walls" | "massif",
	dist: Range,
	height: Range,
	color: string,
	color2: string, -- a second tone mixed in (lit tops, snow, darker rock)
	step: number, -- degrees between two silhouettes (smaller = denser)
	snow: number?, -- "massif": the snow line as a share of the arc's top height (default 0.5)
	far: boolean?, -- drawn over a neighbour map of the open world too (keep it 1100+ studs out: beyond what streams in)
}

export type Landmark = {
	model: string, -- Data/Kit model name in ReplicatedStorage.Assets.Kit (none = nothing drawn)
	smoke: boolean?, -- W17: a plume of smoke and a glow at the top (a volcano)
	deg: number,
	dist: number,
	height: number, -- studs the model is scaled to
	turn: number?, -- yaw in degrees (`far`: off facing the map's centre)
	far: boolean?, -- a mountain drawn over a neighbour map too, in place of the `far` arcs once all of them are imported
	vista: boolean?, -- pulled toward the camera with the `far` ones (Horizon.pull), to stay in front of them
}

export type Horizon = {
	groundY: number, -- the height the silhouettes stand on (relative to the map's offset)
	-- a low band of land from `ground[1]` to `ground[2]` studs, in the colour of each arc, so the terrain's edge and
	-- the silhouettes meet without a gap
	ground: Range,
	groundColor: string, -- between the arcs and under them
	arcs: { Arc },
	landmarks: { Landmark },
	-- The `far` vistas (and `vista` landmarks) stand at this share of their distance from the camera, at this share of
	-- their size, and move along with it: the same picture, but inside what the client still draws (HorizonGen.pull).
	pull: number?,
	-- 2026-12-27: how many times further out than drawn the `far` vistas really stand: they hardly turn while the
	-- player walks a map across, as mountains past the world's end would (nil = 1; Logic/HorizonGen.drift)
	reach: number?,
	-- 2026-12-27 (owner: the mountains round the city vanished on the Meadows): the map whose `far` vistas this one
	-- shows too; a walk between the two leaves them standing
	vistas: string?,
}

local Horizons: { [string]: Horizon } = {
	-- Vaelthorn: east the golden hills of the Meadows, north the dark wall of the Duskwood with the Old Tree's crown,
	-- west the red rocks and the volcano of the Ashen Wastes, south the white Frostpeak (miasto.md Z3). R06 (plan B):
	-- 200 studs further out with the map (800 -> 1200).
	city = {
		groundY = -4,
		-- 2026-12-25 (shots in the game): from the Rynek the mountains 1500+ studs off were missing or cut to shards
		pull = 0.7,
		-- (the Meadows see the same mountains: at their east edge, 2616 studs from the city, still past what streams in)
		reach = 8,
		ground = { 640, 1200 },
		groundColor = "#6E8743",
		arcs = {
			-- 2026-12-24 (critic: the streets end in empty sky; owner's reference scene): snowy massifs over the roofs.
			-- The highest close the long views: west (the start's street), south (Frostpeak's side), and the pass
			-- above the East Gate stays lower so the Meadows look open.
			{
				from = 125,
				to = 325,
				kind = "massif",
				dist = { 1500, 1620 },
				height = { 420, 620 },
				color = "#6C737C",
				color2 = "#F2F5F8",
				step = 19,
				snow = 0.5,
				far = true,
			},
			{
				from = 325,
				to = 485,
				kind = "massif",
				dist = { 1520, 1640 },
				height = { 290, 460 },
				color = "#6E757E",
				color2 = "#EEF2F6",
				step = 22,
				snow = 0.62,
				far = true,
			},
			{
				from = 40,
				to = 140,
				kind = "hills",
				dist = { 800, 1100 },
				height = { 45, 110 },
				color = "#8C9A48",
				color2 = "#C2A55A",
				step = 5,
			},
			{
				from = 315,
				to = 405,
				kind = "pines",
				dist = { 760, 960 },
				height = { 55, 95 },
				color = "#1E3020",
				color2 = "#2C4128",
				step = 1.6,
			},
			{
				from = 225,
				to = 315,
				kind = "rocks",
				dist = { 820, 1100 },
				height = { 60, 150 },
				color = "#8A4A32",
				color2 = "#5C3324",
				step = 4,
			},
			{
				from = 140,
				to = 225,
				kind = "peaks",
				dist = { 900, 1150 },
				height = { 170, 320 },
				color = "#8C939C",
				color2 = "#EEF2F4",
				step = 7,
			},
		},
		landmarks = {
			-- 2026-12-24: the Blender massifs (art miasto.gory-horyzont) in the place of the two far arcs above
			{ model = "city_massif_01", deg = 270, dist = 1560, height = 600, turn = 0, far = true },
			{ model = "city_massif_03", deg = 244, dist = 1500, height = 500, turn = 8, far = true },
			{ model = "city_massif_02", deg = 218, dist = 1640, height = 460, turn = -6, far = true },
			{ model = "city_massif_01", deg = 192, dist = 1580, height = 620, turn = -14, far = true },
			{ model = "city_massif_03", deg = 168, dist = 1500, height = 470, turn = 0, far = true },
			{ model = "city_massif_02", deg = 143, dist = 1580, height = 430, turn = 10, far = true },
			{ model = "city_massif_04", deg = 117, dist = 1560, height = 330, turn = 0, far = true },
			{ model = "city_massif_04", deg = 92, dist = 1640, height = 270, turn = -12, far = true },
			{ model = "city_massif_02", deg = 66, dist = 1620, height = 300, turn = 6, far = true },
			{ model = "city_massif_03", deg = 40, dist = 1540, height = 370, turn = -10, far = true },
			{ model = "city_massif_02", deg = 14, dist = 1640, height = 380, turn = 0, far = true },
			{ model = "city_massif_04", deg = 348, dist = 1560, height = 330, turn = 8, far = true },
			{ model = "city_massif_03", deg = 322, dist = 1500, height = 440, turn = -6, far = true },
			{ model = "city_massif_02", deg = 296, dist = 1620, height = 470, turn = 4, far = true },
			{ model = "desert_landmark_01", deg = 272, dist = 1130, height = 300, turn = 90, vista = true },
			{ model = "forest_horizon_01", deg = 352, dist = 920, height = 150 },
		},
	},
	-- Whispering Meadows (laki.md 1.7 c): north beyond the forest the snowy border peaks (the "lord from the north"),
	-- north-east the dark wall of the Duskwood, west behind the gate the walls of Vaelthorn, south golden hills; the
	-- east is closed by the map's own mountains, beyond them higher grey rock.
	-- 2026-12-08: pushed out ~260 studs past the free edge of the land and its mountains (Logic/MapRim)
	meadows = {
		vistas = "city",
		groundY = -2,
		ground = { 1080, 1760 },
		groundColor = "#7C8F45",
		arcs = {
			{
				from = 300,
				to = 395,
				kind = "peaks",
				dist = { 1520, 1760 },
				height = { 220, 380 },
				color = "#8A919A",
				color2 = "#F2F5F7",
				step = 6,
			},
			{
				from = 395,
				to = 440,
				kind = "pines",
				dist = { 1160, 1360 },
				height = { 70, 120 },
				color = "#1C2C1E",
				color2 = "#283C26",
				step = 1.4,
			},
			{
				from = 80,
				to = 165,
				kind = "rocks",
				dist = { 1300, 1600 },
				height = { 90, 200 },
				color = "#7E7A72",
				color2 = "#5A5650",
				step = 5,
			},
			{
				from = 165,
				to = 255,
				kind = "hills",
				dist = { 1220, 1540 },
				height = { 50, 120 },
				color = "#8E9A48",
				color2 = "#C8A85A",
				step = 6,
			},
			{
				from = 262,
				to = 292,
				kind = "walls",
				dist = { 1260, 1260 },
				height = { 34, 34 },
				color = "#B9AE98",
				color2 = "#8E8676",
				step = 1.6,
			},
			{
				from = 255,
				to = 300,
				kind = "hills",
				dist = { 1400, 1660 },
				height = { 40, 80 },
				color = "#7F9446",
				color2 = "#A9A256",
				step = 7,
			},
		},
		-- W12: the castle of Vaelthorn behind the walls (the owner's Tripo model)
		landmarks = {
			{ model = "city_castle_01", deg = 277, dist = 1320, height = 110, turn = 90 },
		},
	},
	-- Duskwood (MAPY.md): dark wooded hills all round under the grey sky, east the red cliffs toward the Ashen Wastes,
	-- west the lighter hills toward the Meadows; the Old Tree stands inside the map (W15).
	-- 2026-12-08: Duskwood, the Ashen Wastes and the Frost Peaks pushed out 260 studs past their free edges (Logic/MapRim)
	duskwood = {
		groundY = -4,
		ground = { 1080, 1760 },
		groundColor = "#2E3A26",
		arcs = {
			{
				from = 200,
				to = 330,
				kind = "hills",
				dist = { 1210, 1560 },
				height = { 50, 110 },
				color = "#4A5A34",
				color2 = "#6E7A44",
				step = 6,
			},
			{
				from = 330,
				to = 430,
				kind = "pines",
				dist = { 1140, 1360 },
				height = { 80, 130 },
				color = "#16231A",
				color2 = "#22311F",
				step = 1.3,
			},
			{
				from = 70,
				to = 140,
				kind = "rocks",
				dist = { 1260, 1560 },
				height = { 110, 220 },
				color = "#7E3A28",
				color2 = "#552A20",
				step = 4,
			},
			{
				from = 140,
				to = 200,
				kind = "pines",
				dist = { 1160, 1360 },
				height = { 70, 120 },
				color = "#18261B",
				color2 = "#26351F",
				step = 1.5,
			},
		},
		landmarks = {},
	},
	-- Ashen Wastes (pustkowia.md 6): west the dark wall of the Duskwood, north-east white peaks over the Frostpeak portal,
	-- east the Forge Peak with its glow (a model beyond the edge, the owner's choice in W11), south dunes in the dust.
	ashen = {
		groundY = -4,
		ground = { 1080, 1760 },
		groundColor = "#8E6A4A",
		arcs = {
			{
				from = 230,
				to = 310,
				kind = "pines",
				dist = { 1160, 1360 },
				height = { 70, 120 },
				color = "#1C281E",
				color2 = "#2A3826",
				step = 1.5,
			},
			{
				from = 20,
				to = 75,
				kind = "peaks",
				dist = { 1460, 1710 },
				height = { 200, 340 },
				color = "#8C8F96",
				color2 = "#EEF1F4",
				step = 6,
			},
			{
				from = 75,
				to = 125,
				kind = "rocks",
				dist = { 1260, 1560 },
				height = { 90, 180 },
				color = "#6A3424",
				color2 = "#3E2018",
				step = 4,
			},
			{
				from = 125,
				to = 230,
				kind = "hills",
				dist = { 1210, 1610 },
				height = { 30, 70 },
				color = "#C49A64",
				color2 = "#D8B07A",
				step = 5,
			},
			{
				from = 310,
				to = 380,
				kind = "rocks",
				dist = { 1260, 1610 },
				height = { 70, 150 },
				color = "#7A4632",
				color2 = "#4E2C20",
				step = 5,
			},
		},
		landmarks = {
			-- pustkowia.md 1.2: in the axis of the main road (z = 0) at (980, 0), top at about y 260, smoking
			{ model = "desert_landmark_01", deg = 90, dist = 1240, height = 270, turn = 0, smoke = true },
		},
	},
	-- Wybrzeże Mgieł: the open sea south to the horizon (the ground band in the sea's colour just under its level: the
	-- far water past the terrain's own) with the misty islands of the captain's voyages far out; the land north is
	-- Mill Vale's (the one world).
	coast = {
		groundY = -5,
		ground = { 780, 1500 },
		groundColor = "#40606E",
		arcs = {
			{
				from = 150,
				to = 215,
				kind = "rocks",
				dist = { 1300, 1460 },
				height = { 18, 46 },
				color = "#56646C",
				color2 = "#7E8C92",
				step = 9,
			},
		},
		landmarks = {},
	},
	-- Frostpeak: a crown of white peaks all round, lower grey ridges toward the Ashen Wastes in the west.
	frostpeak = {
		groundY = -4,
		ground = { 1080, 1760 },
		groundColor = "#D8E0E6",
		arcs = {
			{
				from = 300,
				to = 420,
				kind = "peaks",
				dist = { 1410, 1710 },
				height = { 260, 420 },
				color = "#8C939C",
				color2 = "#F4F7F9",
				step = 6,
			},
			{
				from = 60,
				to = 230,
				kind = "peaks",
				dist = { 1410, 1710 },
				height = { 220, 380 },
				color = "#8A929B",
				color2 = "#F2F5F8",
				step = 7,
			},
			{
				from = 230,
				to = 300,
				kind = "rocks",
				dist = { 1260, 1560 },
				height = { 90, 170 },
				color = "#6E7276",
				color2 = "#9AA0A6",
				step = 5,
			},
		},
		landmarks = {},
	},
}

return table.freeze({
	byMap = Horizons,
	get = function(mapId: string): Horizon?
		return Horizons[mapId]
	end,
})
