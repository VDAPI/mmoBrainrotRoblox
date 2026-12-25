--!strict
-- W01: the look of every map on top of its Data/Maps lighting preset (docs/WYGLAD.md §1, §4.2): a fixed hour (the owner
-- wants a fixed time and mood per map, the day and night cycle only in the city), the sun's colour, post effects
-- (bloom, sun rays, depth of field, colour contrast) and clouds. Defaults per biome, overrides per map id. The client
-- (WorldController) scales the post effects by the graphics level (Config.Graphics). Looks only, no gameplay.

local Maps = require("./Maps")

export type Bloom = { intensity: number, size: number, threshold: number }

export type Clouds = { cover: number, density: number, color: string }

-- 2026-10-20 (owner: no paid packs, the painted skies are generated, docs/wyglad/ZAKUPY.md): the six faces of a painted
-- sky as uploaded image ids (0 = not uploaded yet), and its turn around the vertical axis in degrees (Sky.
-- SkyboxOrientation) so the painted sun glow sits behind the engine's sun.
export type PaintedSky = {
	ids: { bk: number, dn: number, ft: number, lf: number, rt: number, up: number },
	turn: number,
}

export type Look = {
	-- Fixed clock time (0..24): no day and night on this map. nil = the map's own clock (its preset, or the cycle).
	clock: number?,
	-- Lighting.ColorShift_Top: the colour of the sunlit side ("#FFFFFF" = neutral).
	sunColor: string,
	bloom: Bloom,
	-- SunRaysEffect intensity (0 = none; underground maps never).
	sunRays: number,
	-- ColorCorrection contrast and brightness added on top of the preset's tint and saturation.
	contrast: number,
	brightness: number,
	-- 2026-12-24: the same two at full night on a map with the cycle (nil = as by day): the day's contrast pushes the
	-- dark half of a night picture to black.
	nightGrade: { contrast: number, brightness: number }?,
	-- Terrain Clouds (nil = none; underground maps never).
	clouds: Clouds?,
	-- DepthOfField far blur (0 = none); only on the high graphics level on a computer.
	farBlur: number,
	-- Sky key in ReplicatedStorage.Assets.Sky (nil or missing = the default sky).
	sky: string?,
	-- Painted sky (MapLooks.paintedSkies key): wins over `sky` once all six of its ids are uploaded. On a map with the
	-- day and night cycle `paintedNight` shows at night (MapLooks.NIGHT); without it the night keeps the place's sky.
	painted: string?,
	paintedNight: string?,
	-- W02: painted terrain materials (MaterialVariant in MaterialService) shown on this map: base material name ->
	-- variant name (nil = the plain materials). The client sets them with SetBaseMaterialOverride on entering the map.
	materials: { [string]: string }?,
	-- Terrain colours of this map over TERRAIN_COLORS (material name -> hex), set by the client on entering the map.
	terrainColors: { [string]: string }?,
}

-- Terrain material colours of every map (Terrain:SetMaterialColor; the server sets them, maps override some through
-- `terrainColors`). Moved here from World/WorldBuilder so the client can put them back after a map's own.
local TERRAIN_COLORS: { [string]: string } = {
	Grass = "#5C7A3A",
	LeafyGrass = "#34452A",
	Ground = "#7A6A4E",
	Mud = "#3F3A2E",
	Cobblestone = "#8A8070",
	Pavement = "#7A7468",
	Rock = "#5A5650",
	Slate = "#4A4744",
	Basalt = "#2F2B30",
	Sand = "#C2A878",
	Snow = "#EEF3F7",
	Glacier = "#A8D8F0",
	Ice = "#C9E8F7",
	CrackedLava = "#D6542A",
	-- S21: light warm stone of the city market and temple square (no other map uses it).
	Limestone = "#B9AE96",
	-- S26: grey gravel of the Meadows' quarry terraces and stream beds (S47 the Peaks' moraines and trails, S48 the
	-- caves' lake and stream beds use the same colour; Pebble is a part-only material, terrain rejects it).
	Salt = "#8A847A",
	-- S45: dark red rock of Duskwood's Blood Cliffs (S46's red crags of the Ashen Wastes match it).
	Sandstone = "#6E2F2A",
	-- S46: the Ashen Wastes' grey ash and the salt crust of the Dead Oasis (no other map uses them).
	Asphalt = "#77716C",
	Concrete = "#D6CFC0",
}

local UNDERGROUND = { cave = true, crypt = true, dungeon = true }

-- W01 (Studio): bloom from 1.15 up: under Future the sunlit sand, snow and pale paving pass 1.0 and bloomed white;
-- lamps, runes and skill effects stay far above it.
local OUTDOOR: Look = {
	clock = nil,
	sunColor = "#FFFFFF",
	bloom = { intensity = 0.45, size = 24, threshold = 1.15 },
	sunRays = 0.05,
	contrast = 0.08,
	brightness = 0,
	clouds = { cover = 0.45, density = 0.6, color = "#F4F4F4" },
	farBlur = 0.12,
	sky = nil,
}

-- Underground: the light comes from lamps, fires, moss and crystals (Data/Maps presets, RegionLightController); a
-- stronger bloom makes them glow, a little contrast keeps the rooms readable. W01 (Studio): +0.04 brightness and more
-- contrast lift the near-black walls without washing the lamps out.
local UNDER: Look = {
	clock = nil,
	sunColor = "#FFFFFF",
	bloom = { intensity = 0.55, size = 20, threshold = 0.9 },
	sunRays = 0,
	contrast = 0.1,
	brightness = 0.04,
	clouds = nil,
	farBlur = 0,
	sky = nil,
}

local function with(base: Look, overrides: { [string]: any }): Look
	local look = table.clone(base) :: any
	for key, value in overrides do
		look[key] = value
	end
	return look :: Look
end

-- Per map (docs/WYGLAD.md §4.2). The city keeps its day and night cycle (clock nil). W01 (Studio): hours and colours
-- tuned on screenshots (docs/wyglad/SESJE-W.md "W01 (Studio)"); the presets' light and air are in Data/Maps.
local BY_MAP: { [string]: Look } = {
	city = with(OUTDOOR, {
		sunColor = "#FFE6C4",
		-- The city's lawns are LeafyGrass (no decoration grass, Logic/TownTerrain.LAWN), tinted like the old Grass.
		-- R32: the flagstone ways lighter than the squares' cobbles (they were the same grey, so the Rynek was one floor).
		terrainColors = { LeafyGrass = "#5C7A3A", Cobblestone = "#7C7468", Pavement = "#9C958A" },
		contrast = 0.14,
		brightness = -0.03,
		nightGrade = { contrast = 0.02, brightness = 0.02 },
		clouds = { cover = 0.4, density = 0.55, color = "#F6EFE6" },
		painted = "miastoDzien",
		paintedNight = "miastoNoc",
	}),
	-- Late afternoon, golden sun (16.6 still looked like noon: the sun is low enough from 17).
	meadows = with(OUTDOOR, {
		clock = 17,
		sunColor = "#FFB46A",
		sunRays = 0.08,
		contrast = 0.12,
		clouds = { cover = 0.55, density = 0.5, color = "#FFE8CC" },
		-- W02: the painted rock of the border mountains (the generated grass and dirt looked worse than the plain ones)
		materials = { Rock = "VaelthornRock" },
		-- audit 2026-10-21: the strip beside the roads (Logic/MeadowsTerrain.VERGE) in the colour of the Grass next to it
		-- 2026-12-25 (laki-wyglad): the leafy patches a shade under the Grass (the forest's dark LeafyGrass read as dirt stains
		-- on the open lands); Sandstone the warm ochre bed of the cliffs' strata (Data/Lands `strata`)
		terrainColors = { Limestone = TERRAIN_COLORS.Grass, LeafyGrass = "#4E6B34", Sandstone = "#8C7352" },
		painted = "laki",
	}),
	-- Overcast day under a grey sky, shafts through the crowns (the sun high enough to reach between the trees).
	duskwood = with(OUTDOOR, {
		clock = 15.5,
		sunColor = "#E6DCC0",
		sunRays = 0.12,
		contrast = 0.14,
		clouds = { cover = 0.85, density = 0.8, color = "#7A8078" },
		-- 2026-12-25: the Blood Cliffs darker and less red than the Ashen crags: under the grey sky the long low band
		-- read as blood or lava from the Misty Crossroads
		terrainColors = { Sandstone = "#52332E" },
		sky = "overcast",
		painted = "bor",
	}),
	-- Sunset through dust, hot air.
	ashen = with(OUTDOOR, {
		clock = 17.2,
		sunColor = "#FF9A50",
		sunRays = 0.12,
		contrast = 0.16,
		bloom = { intensity = 0.5, size = 24, threshold = 1.15 },
		clouds = { cover = 0.25, density = 0.5, color = "#E8A27A" },
		sky = "dustSunset",
		painted = "pustkowia",
	}),
	-- Cold morning, low sun: warm light on the snow, blue shadows.
	frostpeak = with(OUTDOOR, {
		clock = 7.6,
		sunColor = "#FFE2C8",
		sunRays = 0.08,
		contrast = 0.16,
		brightness = -0.02,
		clouds = { cover = 0.45, density = 0.55, color = "#FFFFFF" },
		painted = "szczyty",
	}),
	-- Wybrzeże Mgieł: a misty sea morning, the sun low over the water, pale clouds (no painted sky yet: TODO)
	coast = with(OUTDOOR, {
		clock = 9.2,
		sunColor = "#F2E6D2",
		sunRays = 0.06,
		contrast = 0.1,
		brightness = 0.01,
		clouds = { cover = 0.7, density = 0.6, color = "#E4E9EC" },
	}),
	-- Underground rooms that stayed too dark with the shared lift (W01, Studio): the Wyvern's roosts, the tomb of
	-- Morvane and Azgor's furnace (their lamps light the edges only).
	ashen_lair = with(UNDER, { brightness = 0.08, contrast = 0.12 }),
	dungeon_duskwood = with(UNDER, { brightness = 0.07 }),
	dungeon_ashen = with(UNDER, { brightness = 0.06 }),
}

local MapLooks = {}

-- 2026-10-20: the generated painted skies (tools/sky/sky.py; PNGs in the owner's D:/Dev/Graphics/niebo/<folder>,
-- uploaded 2026-10-21 through Studio MCP); a sky with any id 0 is skipped and the map keeps its `sky` (or the place's
-- sky). The glow of each is painted at the sun of
-- its map's hour (east +X, Roblox latitude); `turn` corrects it if the engine's sun shows elsewhere.
MapLooks.paintedSkies = {
	laki = {
		ids = {
			bk = 111973926781440,
			dn = 130419743016858,
			ft = 108410197500358,
			lf = 132776300500921,
			rt = 84050767163122,
			up = 139614090925949,
		},
		turn = 0,
	}, -- folder laki: Meadows 17:00, golden afternoon
	miastoDzien = {
		ids = {
			bk = 84085079984549,
			dn = 105517969356842,
			ft = 108180633713936,
			lf = 99941987569372,
			rt = 72527182654836,
			up = 103941250450475,
		},
		turn = 0,
	}, -- folder miasto-dzien: the city by day, high sun
	miastoNoc = {
		ids = {
			bk = 118648995820514,
			dn = 92945774741073,
			ft = 102369609065402,
			lf = 120471458650734,
			rt = 71763486584982,
			up = 135924412097534,
		},
		turn = 0,
	}, -- folder miasto-noc: the city at night, moonlit clouds, stars
	bor = {
		ids = {
			bk = 127491639040313,
			dn = 107276565259757,
			ft = 74708928701669,
			lf = 108651548144178,
			rt = 104620415227364,
			up = 88657699707764,
		},
		turn = 0,
	}, -- folder bor: Duskwood 15:30, violet dusk under heavy cloud
	pustkowia = {
		ids = {
			bk = 122096844162370,
			dn = 122661951015929,
			ft = 76108831185706,
			lf = 89712099928253,
			rt = 103120003643593,
			up = 134035674694626,
		},
		turn = 0,
	}, -- folder pustkowia: Ashen Wastes 17:12, warm dust haze
	szczyty = {
		ids = {
			bk = 82075995385111,
			dn = 114579150338642,
			ft = 83387606618266,
			lf = 117365338339076,
			rt = 103091531325127,
			up = 85182541007840,
		},
		turn = 0,
	}, -- folder szczyty: Frostpeak 07:36, cold clear morning
} :: { [string]: PaintedSky }

-- The night of the cycle for `paintedNight`: from 18.5 to 6.5 (the lamps' hours, the sky swaps in the twilight).
-- The grading's contrast and brightness of a look at `t` of the night (0 day .. 1 night).
function MapLooks.grade(look: Look, t: number): (number, number)
	local g = look.nightGrade
	if not g then
		return look.contrast, look.brightness
	end
	return look.contrast + (g.contrast - look.contrast) * t, look.brightness + (g.brightness - look.brightness) * t
end

MapLooks.NIGHT = { from = 18.5, to = 6.5 }

local function uploaded(sky: PaintedSky?): boolean
	if not sky then
		return false
	end
	local ids = sky.ids
	return ids.bk > 0 and ids.dn > 0 and ids.ft > 0 and ids.lf > 0 and ids.rt > 0 and ids.up > 0
end

-- The painted sky a look shows at an hour (clock nil = no cycle): its key and entry, or nil (keep `sky`).
function MapLooks.paintedSky(look: Look, clock: number?): (string?, PaintedSky?)
	local key = look.painted
	if look.paintedNight and clock and (clock >= MapLooks.NIGHT.from or clock < MapLooks.NIGHT.to) then
		key = look.paintedNight
	end
	local sky = if key then MapLooks.paintedSkies[key] else nil
	if uploaded(sky) then
		return key, sky
	end
	return nil, nil
end

MapLooks.OUTDOOR = OUTDOOR
MapLooks.UNDERGROUND_LOOK = UNDER
MapLooks.byMap = BY_MAP
MapLooks.TERRAIN_COLORS = table.freeze(TERRAIN_COLORS)

-- Terrain colours on a map: TERRAIN_COLORS with the map's own `terrainColors` on top.
function MapLooks.terrainColorsOf(mapId: string): { [string]: string }
	local out = table.clone(TERRAIN_COLORS)
	local own: { [string]: string } = MapLooks.of(mapId).terrainColors or {}
	for name, color in own do
		out[name] = color
	end
	return out
end

-- S3 painted map (audit R01 mapa-okno P2, style C "chłodny zmierzch", docs/wyglad/STYL.md): the colours the relief
-- picture of the world map and the minimap (Logic/MapRelief) paints a terrain material with. Not the terrain's own
-- colours (TERRAIN_COLORS stay for the world): muted, a little cool, the dithered neighbours (grass and leafy grass,
-- dirt and mud, ash and sand) close in tone so a region reads as calm painted ground, not as noise.
local MAP_PAINT: { [string]: string } = {
	Grass = "#5A7550",
	LeafyGrass = "#3A5640", -- the forests (the relief adds crowns where it dominates)
	Ground = "#6A6850",
	Mud = "#525643",
	Cobblestone = "#8C877C",
	Pavement = "#847F76",
	Rock = "#6C7078",
	Slate = "#5A6068",
	Basalt = "#45444C",
	Sand = "#B2A37E",
	Snow = "#D6DFEA",
	Glacier = "#A6C4D8",
	Ice = "#BBD5E4",
	CrackedLava = "#C4643C",
	Limestone = "#A39C88",
	Salt = "#8C8A82",
	Sandstone = "#7A4038",
	Asphalt = "#817C77",
	Concrete = "#CBC5B6",
}

-- Per map paint on top of MAP_PAINT (the Meadows' road verges are grass on the ground, so on the map too).
local MAP_PAINT_BY_MAP: { [string]: { [string]: string } } = {
	meadows = { Limestone = MAP_PAINT.Grass },
	city = { LeafyGrass = MAP_PAINT.Grass },
	-- the Ashen Wastes: their dirt is dusty brown ash, not the olive earth of the green regions
	ashen = { Ground = "#7A7064", Asphalt = "#7C7773" },
}

-- Studs high where snow caps the peaks on a map's relief (MapLooks.reliefSnowOf; math.huge = no snow).
local RELIEF_SNOW: { [string]: number } = {
	ashen = math.huge, -- burnt peaks, no snow
}
local RELIEF_SNOW_DEFAULT = 70

function MapLooks.reliefSnowOf(mapId: string): number
	return RELIEF_SNOW[mapId] or RELIEF_SNOW_DEFAULT
end

MapLooks.MAP_PAINT = table.freeze(MAP_PAINT)

-- Paint of every material on `mapId`'s relief: the terrain colours, MAP_PAINT over them, the map's own paint on top.
function MapLooks.mapPaintOf(mapId: string): { [string]: string }
	local out = MapLooks.terrainColorsOf(mapId)
	for name, color in MAP_PAINT do
		out[name] = color
	end
	local own: { [string]: string } = MAP_PAINT_BY_MAP[mapId] or {}
	for name, color in own do
		out[name] = color
	end
	return out
end

-- S3: the rest of the painted relief (hex): water from the shore to the deep, the light foam along the shore and the
-- wave line off it, the navy of the shadows and the warm north-west light, the slate of the mountains past the edge,
-- their snow, the ink of the land's outline and the coasts.
MapLooks.relief = table.freeze({
	shallow = "#4D8A8A",
	deep = "#173F52",
	foam = "#B4D2CC",
	shadow = "#26304C",
	light = "#FFE4BC",
	mountain = "#5A6272",
	snow = "#E4EAF2",
	ink = "#1A1C26",
})

-- W12 (docs/wyglad/mapy/miasto.md A7): windows at night: about a third glow, a warm amber instead of the yellow neon.
MapLooks.windows = { share = 0.35, color = "#F06A5A", day = "#2B3644" }

-- W12: the sun's colour over the city's day (hour, colour), blended between the points; used on maps with the day and
-- night cycle instead of `sunColor` (dawn warm orange, a creamy day, a deep evening gold).
MapLooks.sunByHour = {
	{ 5, "#FFC090" },
	{ 8, "#FFD8B0" },
	{ 10, "#FFE6C4" },
	{ 16, "#FFE6C4" },
	{ 18, "#FFB878" },
	{ 19.5, "#FF9A60" },
} :: { { any } }

-- The sun's colour at an hour of the cycle (MapLooks.sunByHour).
function MapLooks.sunAt(hour: number): string
	local list = MapLooks.sunByHour
	if hour <= list[1][1] then
		return list[1][2]
	end
	for i = 2, #list do
		local a, b = list[i - 1], list[i]
		if hour <= b[1] then
			local t = (hour - a[1]) / (b[1] - a[1])
			local function channel(hex: string, at: number): number
				return tonumber(string.sub(hex, at, at + 1), 16) :: number
			end
			local out = "#"
			for _, at in { 2, 4, 6 } do
				local v = channel(a[2], at) + (channel(b[2], at) - channel(a[2], at)) * t
				out ..= string.format("%02X", math.floor(v + 0.5))
			end
			return out
		end
	end
	return list[#list][2]
end

-- W02: every base material some map overrides (the client clears the ones the current map does not set).
function MapLooks.overriddenMaterials(): { string }
	local seen: { [string]: boolean } = {}
	local list = {}
	for _, look in BY_MAP do
		local materials: { [string]: string } = look.materials or {}
		for base in materials do
			if not seen[base] then
				seen[base] = true
				table.insert(list, base)
			end
		end
	end
	table.sort(list)
	return list
end

function MapLooks.isUnderground(biome: string): boolean
	return UNDERGROUND[biome] == true
end

-- The look of a map: its own entry, else the default of its biome (underground or outdoor).
function MapLooks.of(mapId: string): Look
	local own = BY_MAP[mapId]
	if own then
		return own
	end
	local map = Maps.get(mapId)
	if map and UNDERGROUND[map.biome] then
		return UNDER
	end
	return OUTDOOR
end

return table.freeze(MapLooks)
