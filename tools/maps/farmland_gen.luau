--!strict
-- Generator of Data/Farmland (owner 2026-12-17: "more fields round the city, grain, small cottages, polished"):
--   lune run tools/maps/farmland_gen.luau   (then stylua src/shared/Data/Farmland.luau)
-- The farmland round the city as furlongs of crop strips, tiled per zone in the zone's own direction and trimmed to
-- the ground that may take a field: off the walls and the moat, the roads (and with the open world the walked ways'
-- cuttings and passes), the river, the farmsteads, the steep rim; in Mill Vale off its roads, streams, the lake and
-- its sites. A strip is cut back along its length to its longest clear run and dropped when that is under MIN_LEN,
-- so no field is ever a sliver or a triangle clipped by an edge (what the old ring of 48-stud cells looked like).
--
-- The city's ring is checked under both layouts (Data/WorldLayout): a strip clear under both stands in both; one clear
-- only with the open world (the outer band, where the city's edges open onto the lands and the Meadows,
-- Logic/TownTerrain) or only without it (on a cutting's ground) gets that layout. The lands (Mill Vale, Owcze
-- Pastwiska, Podgórze; owner 2026-12-17 "Szepczące Łąki all round the city") exist only with the open world.

local fs = require("@lune/fs")

local LandTerrain = require("../../src/shared/Logic/LandTerrain")
local Lands = require("../../src/shared/Data/Lands")
local PassTerrain = require("../../src/shared/Logic/PassTerrain")
local Rng = require("../../src/shared/Logic/Rng")
local Town = require("../../src/shared/Data/Town")
local TownGeom = require("../../src/shared/Logic/TownGeom")
local TownTerrain = require("../../src/shared/Logic/TownTerrain")
local TownWays = require("../../src/shared/Logic/TownWays")

local OUT = "src/shared/Data/Farmland.luau"
local MIN_LEN = 28 -- shortest strip kept (studs)
local STEP = 2 -- sampling step along a strip
local GAP = 1.2 -- furrow between two strips of a furlong
local BALK = 5 -- between two furlongs side by side (the hedge or wall stands in its middle)
local LANE = 6 -- between two furlongs end to end (a headland)

local city = Town.city
local CUTS = TownWays.cuts(true)
local PASSES = PassTerrain.forMap("city", true)
local MOAT_CLEAR = city.terrain.moat.center + city.terrain.moat.half

local LAND_IDS = { "millvale", "sheepdowns", "foothills" }

type Valid = (x: number, z: number) -> boolean

-- Occupancy grid of 2-stud cells (one per layout).
local function grid(): { [number]: boolean }
	return {}
end
local function key(x: number, z: number): number
	return math.floor(x / 2) * 65536 + math.floor(z / 2)
end
local function taken(g: { [number]: boolean }, x: number, z: number): boolean
	return g[key(x, z)] == true
end

-- Marks a rectangle (centre, axes, half sizes + pad) in a grid.
local function markRect(g: { [number]: boolean }, s: any, pad: number)
	local r = math.sqrt(s.l * s.l + s.w * s.w) / 2 + pad + 2
	for x = s.x - r, s.x + r, 1 do
		for z = s.z - r, s.z + r, 1 do
			local dx, dz = x - s.x, z - s.z
			local u = dx * s.ux + dz * s.uz
			local v = -dx * s.uz + dz * s.ux
			if math.abs(u) <= s.l / 2 + pad and math.abs(v) <= s.w / 2 + pad then
				g[key(x, z)] = true
			end
		end
	end
end
local function markCircle(g: { [number]: boolean }, x0: number, z0: number, r: number)
	for x = x0 - r, x0 + r, 1 do
		for z = z0 - r, z0 + r, 1 do
			if (x - x0) ^ 2 + (z - z0) ^ 2 <= r * r then
				g[key(x, z)] = true
			end
		end
	end
end

-- The city ----------------------------------------------------------------------------------------------------------

local function cityLive(x: number, z: number): number
	return TownTerrain.heightAt(x, z)
end
local function cityOpen(x: number, z: number): number
	local h = TownTerrain.openHeight(x, z)
	for _, cut in CUTS do
		h = TownWays.apply(cut, x, z, h, math.huge, 0)
	end
	return h
end

local CITY_CLEAR: { { number } } = { { city.outside.windmill.x, city.outside.windmill.z, 30 } }
for _, f in city.outside.farms do
	table.insert(CITY_CLEAR, { f.x, f.z, 34 })
end
table.insert(CITY_CLEAR, { city.outside.ruin.x, city.outside.ruin.z, 24 })

-- (the rim's rise past 520 is 0.35 a stud: hillside fields may climb it a little)
local function gentle(ground: (number, number) -> number, x: number, z: number, maxH: number): boolean
	local h = ground(x, z)
	if h > maxH or h < 0.8 then
		return false
	end
	local sx = math.abs(ground(x + 3, z) - ground(x - 3, z)) / 6
	local sz = math.abs(ground(x, z + 3) - ground(x, z - 3)) / 6
	return math.max(sx, sz) < 0.42
end

local function cityCommon(x: number, z: number): boolean
	if TownGeom.inPoly(city.wall, x, z) or TownGeom.edgeDist(city.wall, x, z) < MOAT_CLEAR + 9 then
		return false
	end
	for _, road in city.outside.roads do
		if TownGeom.lineDist(road.pts, x, z) < road.w / 2 + 5 then
			return false
		end
	end
	if (TownTerrain.water(x, z)) < city.terrain.river.bank + 9 then
		return false
	end
	for _, c in CITY_CLEAR do
		if (x - c[1]) ^ 2 + (z - c[2]) ^ 2 < c[3] * c[3] then
			return false
		end
	end
	return true
end

local cityValidLive: Valid = function(x, z)
	if math.max(math.abs(x), math.abs(z)) > 540 or not cityCommon(x, z) then
		return false
	end
	return gentle(cityLive, x, z, 20)
end

local cityValidOpen: Valid = function(x, z)
	-- (the low northern ridge stays pasture: the wall walk's view over Podgórze, its fields past the edge; the ring's
	-- shell keeps its budget, tests/farmland)
	if math.max(math.abs(x), -z) > 540 or z > 584 or z < -430 or not cityCommon(x, z) then
		return false
	end
	for _, cut in CUTS do
		if TownGeom.lineDist(cut.pts, x, z) < cut.half + cut.bank + 4 then
			return false
		end
	end
	if PassTerrain.onCorridor(PASSES, x, z, 10) then
		return false
	end
	return gentle(cityOpen, x, z, 20)
end

-- The lands (land-relative) ------------------------------------------------------------------------------------------

-- clearance round a land's own sites (its Data/Lands SITES; default 24)
local SITE_R: { [string]: { [string]: number } } = {
	millvale = {
		village = 82,
		mill = 34,
		shrine = 16,
		stonecircle = 60,
		wolfTor = 80,
		cairn = 16,
		burntMill = 30,
		crowOak = 120,
		watchtower = 24,
		woodcutter = 24,
		fisher = 26,
	},
	-- (the hamlets' greens are the Farmland hamlets' own middles)
	sheepdowns = { hamlet = 0, crossroads = 26, folds = 34, hut = 24 },
	foothills = { hamlet = 0, burner = 30, pool = 50, lookout = 16 },
}

local function landValid(id: string): Valid
	local land = assert(Lands.get(id))
	local L = assert(LandTerrain.get(id))
	local clear: { { number } } = {}
	for sid, site in LandTerrain.data(id).sites do
		table.insert(clear, { site.x, site.z, SITE_R[id][sid] or 24 })
	end
	for _, c in L.T.crossings() do
		table.insert(clear, { c.x, c.z, c.span / 2 + 14 })
	end
	return function(x, z)
		if math.abs(x) > land.hx - 20 or math.abs(z) > land.hz - 14 then
			return false
		end
		if L.T.roadDistance(x, z) < 4.5 or L.T.streamDistance(x, z) < 9 or L.T.lakeDistance(x, z) < 12 then
			return false
		end
		for _, c in clear do
			if (x - c[1]) ^ 2 + (z - c[2]) ^ 2 < c[3] * c[3] then
				return false
			end
		end
		if L.isWater(x, z) or L.slope(x, z, 3) > 0.28 then
			return false
		end
		return L.height(x, z) < 24
	end
end

-- Zones ----------------------------------------------------------------------------------------------------------------

type Zone = {
	land: string,
	name: string,
	poly: { { number } }, -- land-relative
	angle: number, -- degrees: the strips' length axis (cos, sin) in (x, z)
	seed: number,
	width: { number }, -- strip width range
	per: { number }, -- strips per furlong
	len: { number }, -- furlong length range
	bounds: { [string]: number }, -- kind -> weight ("none" too)
}

local CROP_WEIGHTS = {
	{ "wheat", 24 },
	{ "rye", 12 },
	{ "barley", 14 },
	{ "oats", 8 },
	{ "green", 10 },
	{ "stubble", 14 },
	{ "hay", 8 },
	{ "ploughed", 10 },
}

local function pick(rng: Rng.Rng, list: { { any } }): any
	local total = 0
	for _, e in list do
		total += e[2]
	end
	local r = rng:float(0, total)
	for _, e in list do
		r -= e[2]
		if r <= 0 then
			return e[1]
		end
	end
	return list[#list][1]
end

local zones: { Zone } = {}

-- the city's ring: eight wedges round the centre; along the walls (N, E, S, W) the strips run with the wall, in the
-- corners away from the town (the old open fields' look)
local SECTOR_ANGLE = { [0] = 90, [1] = 135, [2] = 0, [3] = 45, [4] = 90, [5] = 135, [6] = 0, [7] = 45 }
local ORDER = { 2, 1, 3, 0, 4, 7, 5, 6 } -- S first: the band the open world opens onto
for _, k in ORDER do
	local a0, a1 = math.rad(k * 45 - 22.5), math.rad(k * 45 + 22.5)
	table.insert(zones, {
		land = "city",
		name = `ring{k}`,
		poly = { { 0, 0 }, { math.cos(a0) * 900, math.sin(a0) * 900 }, { math.cos(a1) * 900, math.sin(a1) * 900 } },
		angle = SECTOR_ANGLE[k],
		seed = 4100 + k * 17,
		width = { 11, 14 },
		per = { 3, 5 },
		len = { 56, 96 },
		bounds = { hedge = 55, wall = 30, none = 15 },
	})
end

-- world points -> a land's own
local function lp(pts: { { number } }, id: string?): { { number } }
	local land = assert(Lands.get(id or "millvale"))
	local out = {}
	for _, p in pts do
		table.insert(out, { p[1] - land.x, p[2] - land.z })
	end
	return out
end
local MV_BOUNDS = { hedge = 65, none = 35 }
-- A: between the Wolf Road and the Mill Road along the seam (strips east-west like the city's south band over it)
table.insert(zones, {
	land = "millvale",
	name = "seamWest",
	poly = lp({ { -730, 606 }, { -96, 606 }, { -120, 700 }, { -150, 772 }, { -730, 772 } }),
	angle = 0,
	seed = 7101,
	width = { 12, 15 },
	per = { 3, 5 },
	len = { 60, 100 },
	bounds = MV_BOUNDS,
})
-- B: between the Mill Road and the river's ravine along the seam
table.insert(zones, {
	land = "millvale",
	name = "seamEast",
	poly = lp({ { -96, 606 }, { 112, 606 }, { 100, 700 }, { 60, 800 }, { -10, 880 }, { -150, 880 }, { -150, 772 } }),
	angle = 72,
	seed = 7202,
	width = { 12, 15 },
	per = { 3, 5 },
	len = { 50, 90 },
	bounds = MV_BOUNDS,
})
-- C: the downs between the two roads, down to the side road and the Wolf Brook
table.insert(zones, {
	land = "millvale",
	name = "downs",
	poly = lp({
		{ -470, 772 },
		{ -150, 772 },
		{ -210, 860 },
		{ -290, 950 },
		{ -380, 1030 },
		{ -560, 1040 },
		{ -680, 980 },
		{ -700, 880 },
		{ -560, 800 },
	}),
	angle = 122,
	seed = 7303,
	width = { 12, 16 },
	per = { 3, 6 },
	len = { 60, 110 },
	bounds = MV_BOUNDS,
})
-- D: between the river and the Mill Road north of the village
table.insert(zones, {
	land = "millvale",
	name = "riverside",
	poly = lp({ { -150, 880 }, { -10, 880 }, { -60, 940 }, { -140, 1010 }, { -250, 1050 }, { -300, 980 } }),
	angle = 38,
	seed = 7404,
	width = { 12, 14 },
	per = { 3, 4 },
	len = { 50, 80 },
	bounds = MV_BOUNDS,
})

-- E: the river's east bank by the seam, under the woods (the patchwork on both sides of the river)
table.insert(zones, {
	land = "millvale",
	name = "eastBank",
	poly = lp({ { 176, 612 }, { 345, 612 }, { 345, 690 }, { 305, 780 }, { 215, 820 }, { 168, 720 } }),
	angle = 104,
	seed = 7505,
	width = { 12, 14 },
	per = { 3, 4 },
	len = { 50, 80 },
	bounds = MV_BOUNDS,
})

-- Owcze Pastwiska (west of the city): the downs between the Sheep Brook and the Shepherds' Road, and the strip
-- between the road and the city's west edge (strips north-south, along the road)
local SD_BOUNDS = { hedge = 40, wall = 40, none = 20 }
table.insert(zones, {
	land = "sheepdowns",
	name = "westDownsNorth",
	poly = lp({ { -930, -420 }, { -780, -420 }, { -770, 10 }, { -930, 10 } }, "sheepdowns"),
	angle = 90,
	seed = 8101,
	width = { 12, 15 },
	per = { 3, 5 },
	len = { 60, 100 },
	bounds = SD_BOUNDS,
})
table.insert(zones, {
	land = "sheepdowns",
	name = "westDownsSouth",
	poly = lp({ { -920, 130 }, { -770, 130 }, { -780, 560 }, { -880, 560 } }, "sheepdowns"),
	angle = 90,
	seed = 8202,
	width = { 12, 15 },
	per = { 3, 5 },
	len = { 60, 100 },
	bounds = SD_BOUNDS,
})
table.insert(zones, {
	land = "sheepdowns",
	name = "byTheWalls",
	poly = lp({ { -712, -520 }, { -604, -520 }, { -604, 580 }, { -712, 580 } }, "sheepdowns"),
	angle = 90,
	seed = 8303,
	width = { 11, 14 },
	per = { 3, 4 },
	len = { 60, 110 },
	bounds = SD_BOUNDS,
})
-- Podgórze (north of the city): Kamionka's fields east of the river and the meadow west of it, south of the valley
-- road (strips east-west, along the valley)
local FH_BOUNDS = { hedge = 50, wall = 35, none = 15 }
table.insert(zones, {
	land = "foothills",
	name = "kamionka",
	poly = lp({ { 60, -745 }, { 420, -790 }, { 440, -612 }, { 70, -612 } }, "foothills"),
	angle = 0,
	seed = 9101,
	width = { 12, 15 },
	per = { 3, 5 },
	len = { 60, 100 },
	bounds = FH_BOUNDS,
})
table.insert(zones, {
	land = "foothills",
	name = "westMeadow",
	poly = lp({ { -500, -758 }, { -220, -772 }, { -200, -612 }, { -500, -612 } }, "foothills"),
	angle = 0,
	seed = 9202,
	width = { 12, 15 },
	per = { 3, 5 },
	len = { 60, 100 },
	bounds = FH_BOUNDS,
})

-- Sites (land-relative): hamlets and farmsteads, placed by hand on clear ground near the roads ------------------------

local SITES = {
	-- the city's ring (both layouts): two small hamlets, in the south-west corner and on the east band
	{ land = "city", id = "ringHamletSW", kind = "hamlet", x = -418, z = 494, rot = 80, n = 3, r = 30 },
	{ land = "city", id = "ringHamletE", kind = "hamlet", x = 524, z = -238, rot = 90, n = 3, r = 30 },
	-- Mill Vale: a hamlet on the Mill Road, one on the Wolf Road, a farmstead between the road and the river
	{ land = "millvale", id = "millRoadHamlet", kind = "hamlet", x = -208, z = 772, rot = 72, n = 4, r = 38 },
	{ land = "millvale", id = "wolfRoadHamlet", kind = "hamlet", x = -700, z = 700, rot = 90, n = 3, r = 34 },
	{ land = "millvale", id = "riverFarm", kind = "farm", x = 30, z = 690, rot = 250, n = 0, r = 34 },
	-- Owcze Pastwiska: Owczarnia's cottages round its green, a farmstead by the Shepherds' Road
	{ land = "sheepdowns", id = "owczarnia", kind = "hamlet", x = -1072, z = 80, rot = 270, n = 4, r = 36 },
	{ land = "sheepdowns", id = "roadFarm", kind = "farm", x = -790, z = -200, rot = 270, n = 0, r = 34 },
	-- Podgórze: Kamionka's cottages round its green, a farmstead on the meadow west of the river
	{ land = "foothills", id = "kamionka", kind = "hamlet", x = 190, z = -802, rot = 180, n = 4, r = 36 },
	{ land = "foothills", id = "westFarm", kind = "farm", x = -300, z = -690, rot = 0, n = 0, r = 34 },
}

-- Generation -----------------------------------------------------------------------------------------------------------

type Out = { strips: { any }, bounds: { any }, sites: { any } }
local out: { [string]: Out } = { city = { strips = {}, bounds = {}, sites = {} } }
-- occupancy per land and layout ("live", "open"; the lands only "open")
local occ: { [string]: { [string]: { [number]: boolean } } } = { city = { live = grid(), open = grid() } }
for _, id in LAND_IDS do
	out[id] = { strips = {}, bounds = {}, sites = {} }
	occ[id] = { open = grid() }
end

local function r1(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end
local function r4(v: number): number
	return math.floor(v * 10000 + 0.5) / 10000
end

-- The validity checks of a land: { layout name -> Valid }.
local CHECKS: { [string]: { [string]: Valid } } = { city = { live = cityValidLive, open = cityValidOpen } }
for _, id in LAND_IDS do
	CHECKS[id] = { open = landValid(id) }
end

for _, s in SITES do
	-- a site's middle must be clear ground under every layout of its land
	local x, z = s.x, s.z
	if s.land ~= "city" then
		local at = assert(Lands.get(s.land))
		x, z = x - at.x, z - at.z
	end
	for lay, check in CHECKS[s.land] do
		if not check(x, z) then
			error(`site {s.id} is not on clear ground ({lay})`)
		end
	end
	for _, g in occ[s.land] do
		markCircle(g, x, z, s.r)
	end
	table.insert(out[s.land].sites, {
		id = s.id,
		kind = s.kind,
		x = x,
		z = z,
		rot = s.rot,
		n = s.n,
		seed = 900 + #out[s.land].sites * 37,
	})
end

-- Longest clear run along a strip candidate under the given layouts (every one must be clear and free).
local function run(
	landId: string,
	layouts: { string },
	inZone: Valid,
	ux: number,
	uz: number,
	cx: number,
	cz: number,
	u0: number,
	u1: number,
	v0: number,
	v1: number
): (number, number)
	local vx, vz = -uz, ux
	local vs = { v0 + 0.6, (v0 + v1) / 2, v1 - 0.6 }
	local bestA, bestB = 0, -1
	local a: number? = nil
	local u = u0
	while u <= u1 + 1e-6 do
		local ok = true
		for _, v in vs do
			local x, z = cx + ux * u + vx * v, cz + uz * u + vz * v
			if not inZone(x, z) then
				ok = false
				break
			end
			for _, lay in layouts do
				if taken(occ[landId][lay], x, z) or not CHECKS[landId][lay](x, z) then
					ok = false
					break
				end
			end
			if not ok then
				break
			end
		end
		if ok then
			if a == nil then
				a = u
			end
			if u - (a :: number) > bestB - bestA then
				bestA, bestB = a :: number, u
			end
		else
			a = nil
		end
		u += STEP
	end
	return bestA, bestB
end

local furlongs = { city = 0, millvale = 0, sheepdowns = 0, foothills = 0 }

for _, zone in zones do
	local rng = Rng.new(zone.seed)
	local a = math.rad(zone.angle)
	local ux, uz = math.cos(a), math.sin(a)
	local vx, vz = -uz, ux
	local umin, umax, vmin, vmax = math.huge, -math.huge, math.huge, -math.huge
	for _, p in zone.poly do
		local u = p[1] * ux + p[2] * uz
		local v = p[1] * vx + p[2] * vz
		umin, umax = math.min(umin, u), math.max(umax, u)
		vmin, vmax = math.min(vmin, v), math.max(vmax, v)
	end
	local function inZone(x: number, z: number): boolean
		return TownGeom.inPoly(zone.poly, x, z)
	end
	local layoutSets: { { string } } = if zone.land == "city"
		then { { "live", "open" }, { "open" }, { "live" } }
		else { { "open" } }
	local v = vmin + rng:float(0, 6)
	while v < vmax do
		local n = rng:int(zone.per[1], zone.per[2])
		local w = rng:float(zone.width[1], zone.width[2])
		local furW = n * w + (n - 1) * GAP
		local u = umin - rng:float(0, 40)
		while u < umax do
			local len = rng:float(zone.len[1], zone.len[2])
			local cropA = pick(rng, CROP_WEIGHTS)
			local cropB = if rng:chance(0.55) then pick(rng, CROP_WEIGHTS) else cropA
			local runLen = rng:int(1, 3)
			local accepted: { [string]: { any } } = {}
			furlongs[zone.land] += 1
			local fId = furlongs[zone.land]
			for i = 0, n - 1 do
				local v0 = v + i * (w + GAP)
				local v1 = v0 + w
				local crop = if (i // runLen) % 2 == 0 then cropA else cropB
				for si, lays in layoutSets do
					local ra, rb = run(zone.land, lays, inZone, ux, uz, 0, 0, u, u + len, v0, v1)
					if rb - ra >= MIN_LEN then
						local um, vm = (ra + rb) / 2, (v0 + v1) / 2
						local s = {
							x = r1(ux * um + vx * vm),
							z = r1(uz * um + vz * vm),
							ux = r4(ux),
							uz = r4(uz),
							l = r1(rb - ra),
							w = r1(w),
							crop = crop,
							seed = rng:int(1, 99999),
							f = fId,
							layout = if zone.land == "city" and si == 2
								then "open"
								elseif zone.land == "city" and si == 3 then "live"
								else nil,
							-- the strip's place in the furlong, for the bounds
							_i = i,
							_a = ra,
							_b = rb,
							_v0 = v0,
							_v1 = v1,
						}
						for _, lay in lays do
							markRect(occ[zone.land][lay], s, GAP / 2 + 0.2)
						end
						table.insert(out[zone.land].strips, s)
						local k = s.layout or "both"
						accepted[k] = accepted[k] or {}
						table.insert(accepted[k], s)
						if si == 1 then
							break -- clear under both layouts: one strip for both
						end
					end
				end
			end
			-- bounds on the furlong's long sides: a hedge, a dry-stone wall or a fence in the balk
			for layKey, list in accepted do
				local first, last = list[1], list[#list]
				for _, side in { { s = first, v = first._v0 - BALK / 2 }, { s = last, v = last._v1 + BALK / 2 } } do
					local kind = pick(
						rng,
						(function()
							local l = {}
							for k2, wgt in zone.bounds do
								table.insert(l, { k2, wgt })
							end
							table.sort(l, function(p, q)
								return p[1] < q[1]
							end)
							return l
						end)()
					)
					if kind == "none" then
						continue
					end
					local lays: { string } = if layKey == "both" then { "live", "open" } else { layKey }
					if zone.land ~= "city" then
						lays = { "open" }
					end
					-- trim the line to clear ground (the strips' own cells are taken: check the checks only)
					local sa, sb = side.s._a - 1, side.s._b + 1
					local best0, best1, a0 = 0, -1, nil :: number?
					local uu = sa
					while uu <= sb + 1e-6 do
						local x, z = ux * uu + vx * side.v, uz * uu + vz * side.v
						local ok = inZone(x, z)
						for _, lay in lays do
							ok = ok and CHECKS[zone.land][lay](x, z)
						end
						if ok then
							a0 = a0 or uu
							if uu - (a0 :: number) > best1 - best0 then
								best0, best1 = a0 :: number, uu
							end
						else
							a0 = nil
						end
						uu += STEP
					end
					if best1 - best0 < 14 then
						continue
					end
					local ax, az = ux * best0 + vx * side.v, uz * best0 + vz * side.v
					local bx, bz = ux * best1 + vx * side.v, uz * best1 + vz * side.v
					local trees = {}
					if kind == "hedge" or (kind == "wall" and rng:chance(0.3)) then
						local t = rng:float(6, 20)
						while t < best1 - best0 - 4 do
							if rng:chance(0.5) then
								table.insert(trees, { r1(ax + ux * t), r1(az + uz * t) })
							end
							t += rng:float(26, 44)
						end
					end
					table.insert(out[zone.land].bounds, {
						kind = kind,
						ax = r1(ax),
						az = r1(az),
						bx = r1(bx),
						bz = r1(bz),
						f = fId,
						layout = if zone.land == "city" and layKey ~= "both" then layKey else nil,
						trees = if #trees > 0 then trees else nil,
					})
				end
			end
			u += len + LANE
		end
		v += furW + BALK
	end
end

-- Write --------------------------------------------------------------------------------------------------------------

local function num(v: number): string
	if v == math.floor(v) then
		return tostring(math.floor(v))
	end
	return tostring(v)
end

local lines = {
	"--!strict",
	"-- GENERATED by tools/maps/farmland_gen.luau (lune run tools/maps/farmland_gen.luau, then stylua). Do not edit by hand.",
	'-- The farmland round the city (owner 2026-12-17): per land ("city": city-relative, the lands: land-relative',
	"-- studs) the crop strips (centre, length axis, length, width, crop, furlong), the furlongs' hedges, dry-stone walls",
	'-- and fences (with their hedgerow trees) and the hamlets and farmsteads. `layout`: nil both, "open" only with the',
	'-- open world, "live" only without it. Read through Logic/Farmland.',
	"",
	"return {",
}
for _, landId in { "city", "millvale", "sheepdowns", "foothills" } do
	local o = out[landId]
	table.insert(lines, `\t{landId} = \{`)
	table.insert(lines, "\t\tstrips = {")
	for _, s in o.strips do
		local lay = if s.layout then `, layout = "{s.layout}"` else ""
		table.insert(
			lines,
			`\t\t\t\{ x = {num(s.x)}, z = {num(s.z)}, ux = {num(s.ux)}, uz = {num(s.uz)}, l = {num(s.l)}, w = {num(s.w)}, crop = "{s.crop}", seed = {s.seed}, f = {s.f}{lay} \},`
		)
	end
	table.insert(lines, "\t\t},")
	table.insert(lines, "\t\tbounds = {")
	for _, b in o.bounds do
		local lay = if b.layout then `, layout = "{b.layout}"` else ""
		-- (every bound lists its trees, none too: the literal's rows keep one type, luau-lsp)
		local trees = ", trees = {}"
		if b.trees then
			local ts = {}
			for _, t in b.trees do
				table.insert(ts, `\{ {num(t[1])}, {num(t[2])} \}`)
			end
			trees = `, trees = \{ {table.concat(ts, ", ")} \}`
		end
		table.insert(
			lines,
			`\t\t\t\{ kind = "{b.kind}", ax = {num(b.ax)}, az = {num(b.az)}, bx = {num(b.bx)}, bz = {num(b.bz)}, f = {b.f}{lay}{trees} \},`
		)
	end
	table.insert(lines, "\t\t},")
	table.insert(lines, "\t\tsites = {")
	for _, s in o.sites do
		table.insert(
			lines,
			`\t\t\t\{ id = "{s.id}", kind = "{s.kind}", x = {num(s.x)}, z = {num(s.z)}, rot = {num(s.rot)}, n = {s.n}, seed = {s.seed} \},`
		)
	end
	table.insert(lines, "\t\t},")
	table.insert(lines, "\t},")
end
table.insert(lines, "}")
fs.writeFile(OUT, table.concat(lines, "\n") .. "\n")
local counts = {}
for landId, o in out do
	table.insert(counts, `{landId}: {#o.strips} strips, {#o.bounds} bounds, {#o.sites} sites`)
end
print(table.concat(counts, "; "))
