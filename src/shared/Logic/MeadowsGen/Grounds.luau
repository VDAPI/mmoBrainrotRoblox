--!strict
-- Open world (Data/WorldLayout, docs/zespol/swiat/PLAN.md §10): every Meadows hunting ground dressed as its monsters'
-- home, from code (scenes of MeadowsGen/GroundProps). A pure planner: each ground lists its scenes (`SCENES`) with how
-- many and where (`where`): anywhere on the ground, by the water's edge, by a brook, on high ground, by a road, round
-- the packs' loops, at the ambush posts or at fixed places of a camp. A spot must be
--   * inside the ground's rect (the scene's radius + EDGE in), on dry, walkable ground (MeadowsTerrain.walkable) of
--     gentle slope,
--   * free of buildings, NPC places, quest objects, crossings, cave mouths and the generated groups (Nature.isClear),
--     of what the other generators asked to keep clear (Kit.keepClear) and of the other scenes,
--   * off the roads (ROAD studs past the edge; covers and roadside scenes by their own band, never on the road),
--   * off the ground's group posts (camps, ambushes: POST_GAP) and the packs' loops (ROUTE_GAP), so nothing blocks a
--     spawn point or the way a pack walks,
-- and every ground stays within BUDGET parts (client detail and fine; server shell). Each scene asks the trees to keep
-- off it (`clear`, Kit.keepClear) and so do the posts and the packs' waypoints. Off: no scene at all.

local AreaSpawns = require("../AreaSpawns")
local Areas = require("../../Data/Areas/meadows")
local GroundProps = require("./GroundProps")
local GroundSpawns = require("../GroundSpawns")
local Kit = require("./Kit")
local MeadowsGrounds = require("../../Data/MeadowsGrounds")
local MeadowsTerrain = require("../MeadowsTerrain")
local Nature = require("./Nature")
local Rng = require("../Rng")
local Steps = require("../Steps")

local sites = assert(Areas.sites, "meadows sites")

local Grounds = {}

type Build = Kit.Build

-- Per ground: parts the client builds (detail + fine) and the server holds (shell).
-- (2026-12-25: 650 -> 1000, the grounds are two to four times larger; the budgets a cell are tests/PerfBudgets)
Grounds.BUDGET = table.freeze({ client = 1000, shell = 8 })
Grounds.EDGE = 6
Grounds.ROAD = 4 -- studs past a road's edge for an ordinary scene
Grounds.POST_GAP = 6 -- a scene's radius plus this from a camp's or an ambush's point (a cover: COVER_GAP)
Grounds.COVER_GAP = 3
Grounds.ROUTE_GAP = 4 -- a scene's radius plus this from every leg of a pack's loop
Grounds.SLOPE = 0.45

type Where = "area" | "shore" | "brook" | "high" | "road" | "route" | "cover" | "fixed"
type Scene = {
	kind: string,
	draw: (b: Build, gy: GroundProps.Ground, variant: number) -> (),
	r: number,
	count: number,
	where: Where,
	band: { number }?, -- "road": studs past the road's edge (from, to); "shore" / "brook": from the water's edge
	at: { { number } }?, -- "fixed": local x, z (and yaw) in the frame of `site`
	site: string?,
	face: boolean?, -- turn the scene's local -Z toward the nearest road
}

local function scene(kind: string, r: number, count: number, where: Where, extra: { [string]: any }?): Scene
	local draw = (GroundProps :: any)[kind]
	assert(draw, kind)
	local s: any = { kind = kind, draw = draw, r = r, count = count, where = where }
	for k, v in (extra or {}) :: { [string]: any } do
		s[k] = v
	end
	return s :: Scene
end

-- The scenes of every ground (PLAN §10 table), in drawing order (a later scene keeps off the earlier ones).
Grounds.SCENES = {
	meadows_rabbitfields = {
		scene("carrotPatch", 8, 2, "area"),
		scene("warren", 5, 10, "area"),
		scene("clover", 3, 9, "area"),
		scene("boneHeap", 4, 3, "route"), -- the young wolves' rounds
	},
	meadows_wolfhills = {
		-- (the lone howling tree stands in the Wolves' Lair: Data/WorldModels wolf_den, with its own dens)
		scene("den", 6, 1, "route"),
		scene("boneHeap", 4, 7, "route"),
	},
	meadows_toadmire = {
		scene("reeds", 4, 10, "shore", { band = { 1, 9 } }),
		scene("toadStones", 3, 5, "shore", { band = { 1, 7 } }),
		scene("toadstools", 4, 10, "area"),
		scene("fallenOak", 8, 2, "area"),
	},
	meadows_oldforest = {
		scene("fallenOak", 8, 5, "area"),
		scene("rooting", 4, 10, "area"),
		scene("acorns", 3, 8, "area"),
		scene("lootPile", 6, 1, "area"), -- 2026-12-25: the forest's bandits
		scene("lookout", 3, 1, "road", { band = { 6, 14 }, face = true }),
	},
	meadows_crowfield = {
		scene("brokenFence", 9, 4, "area"),
		scene("carcass", 4, 5, "route"),
		scene("sheaves", 4, 4, "area"),
	},
	meadows_banditroad = {
		scene("cover", 4, 4, "cover"),
		scene("lootPile", 6, 1, "fixed", { site = "banditCamp", at = { { -4, -35, 0 } } }),
		scene("captive", 4, 1, "fixed", { site = "banditCamp", at = { { 9, -15, 20 } } }),
		scene("lootedWagon", 9, 1, "road", { band = { 3, 12 }, face = true }),
		scene("lookout", 3, 1, "road", { band = { 6, 14 }, face = true }),
		scene("spikedBarrier", 5, 3, "road", { band = { 1, 4 }, face = true }),
	},
	meadows_diggings = {
		scene("collapsedShaft", 7, 1, "area"),
		scene("rails", 9, 3, "area"),
		scene("scaffold", 6, 2, "area"),
		scene("oreCrates", 4, 4, "area"),
	},
	meadows_goblincamp = {
		scene("hoard", 5, 1, "fixed", { site = "goblinCamp", at = { { -6, -16, 0 } } }),
		scene("hoard", 5, 3, "area"),
		scene("stashShack", 6, 4, "area"),
		scene("stolenCart", 5, 2, "road", { band = { 4, 12 }, face = true }),
		scene("trap", 3, 5, "route"),
	},
	meadows_bearridge = {
		scene("brokenHive", 4, 5, "area"),
		scene("clawLog", 6, 5, "area"),
		scene("berries", 3, 9, "area"),
		scene("fishBones", 3, 3, "brook", { band = { 3, 12 } }),
	},
} :: { [string]: { Scene } }

export type Plan = {
	builds: { Build },
	clear: { { x: number, z: number, r: number } },
	report: { [string]: { client: number, shell: number, scenes: number } },
}

local function distSeg(px: number, pz: number, ax: number, az: number, bx: number, bz: number): number
	local dx, dz = bx - ax, bz - az
	local l2 = dx * dx + dz * dz
	local t = if l2 > 0 then math.clamp(((px - ax) * dx + (pz - az) * dz) / l2, 0, 1) else 0
	return math.sqrt((px - ax - dx * t) ^ 2 + (pz - az - dz * t) ^ 2)
end

-- The yaw (degrees, the Build convention) that turns a frame's local -Z toward the nearest road.
local function faceRoad(x: number, z: number): number
	local best, bx, bz = math.huge, x, z
	for _, road in Areas.roads do
		local p = road.points
		for i = 1, #p - 3, 2 do
			local ax, az, cx, cz = p[i], p[i + 1], p[i + 2], p[i + 3]
			local dx, dz = cx - ax, cz - az
			local l2 = dx * dx + dz * dz
			local t = if l2 > 0 then math.clamp(((x - ax) * dx + (z - az) * dz) / l2, 0, 1) else 0
			local qx, qz = ax + dx * t, az + dz * t
			local d = (x - qx) ^ 2 + (z - qz) ^ 2
			if d < best then
				best, bx, bz = d, qx, qz
			end
		end
	end
	-- front of a frame = (-sin rot, -cos rot) (Data/Areas sites)
	return math.deg(math.atan2(-(bx - x), -(bz - z)))
end

-- Horizontal reach of a Build from its `at` point (as MeadowsGen.radius).
local function reach(b: Build): number
	local r = 0
	for _, piece in b.bp.pieces do
		local p, size = piece.p, piece.size
		r = math.max(r, math.sqrt(p[1] * p[1] + p[3] * p[3]) + math.max(size[1], size[2], size[3]) / 2)
	end
	return r
end

-- Builds bigger than this (camps, the quarry, fields) are kept off by Data/Areas' avoid circles or are open ground.
Grounds.BIG_BUILD = 40

local cache: Plan? = nil

function Grounds.reset()
	cache = nil
end

-- The plan of every ground's scenes (cached until `reset`). `on` false: an empty plan. `before`: the Meadows' Builds
-- drawn so far (the scenes keep off them, and off the rock outcrops Nature draws later).
function Grounds.plan(on: boolean, before: { Build }?): Plan
	if not on then
		return { builds = {}, clear = {}, report = {} }
	end
	if cache then
		return cache
	end
	local plan: Plan = { builds = {}, clear = {}, report = {} }
	local placed: { { number } } = {} -- x, z, r of every scene and every Build to keep off
	local function keepOff(list: { any })
		for _, b in list do
			if b.tag ~= "field" then
				local r = reach(b)
				if r <= Grounds.BIG_BUILD then
					table.insert(placed, { b.at.x, b.at.z, r })
				end
			end
		end
	end
	keepOff(before or {})
	keepOff(Nature.rocks())
	for _, c in AreaSpawns.reservedCircles(Areas) do
		table.insert(placed, { c.x, c.z, c.r })
	end
	local posts: { { number } } = {} -- x, z of every camp / ambush group
	local legs: { { number } } = {} -- ax, az, bx, bz of every pack loop leg
	for _, s in GroundSpawns.apply(Areas, {}) do
		if s.post then
			table.insert(posts, { s.position.x, s.position.z })
			table.insert(plan.clear, { x = s.position.x, z = s.position.z, r = 8 })
		end
	end
	for _, area in Areas.areas do
		for _, route in GroundSpawns.packRoutes(Areas, area.id) do
			for i, p in route do
				local q = route[i % #route + 1]
				table.insert(legs, { p[1], p[2], q[1], q[2] })
				table.insert(plan.clear, { x = p[1], z = p[2], r = 6 })
			end
		end
	end

	local function clearOf(x: number, z: number, r: number, postGap: number): boolean
		for _, c in Kit.keepClear do
			if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + r) ^ 2 then
				return false
			end
		end
		for _, p in placed do
			if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < (p[3] + r + 2) ^ 2 then
				return false
			end
		end
		for _, p in posts do
			if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < (r + postGap) ^ 2 then
				return false
			end
		end
		for _, l in legs do
			if distSeg(x, z, l[1], l[2], l[3], l[4]) < r + Grounds.ROUTE_GAP then
				return false
			end
		end
		return true
	end

	local function groundOk(x: number, z: number, r: number): boolean
		if not MeadowsTerrain.rim.inside(x, z, r + 6) or not MeadowsTerrain.walkable(x, z) then
			return false
		end
		if MeadowsTerrain.isWater(x, z) or MeadowsTerrain.streamDistance(x, z) < 3 + r * 0.5 then
			return false
		end
		if MeadowsTerrain.lakeDistance(x, z) < 1 then
			return false
		end
		return MeadowsTerrain.slope(x, z, math.max(2, r * 0.6)) < Grounds.SLOPE
	end

	for _, area in Areas.areas do
		local scenes = Grounds.SCENES[area.id]
		local ground = MeadowsGrounds.grounds[area.id]
		if not scenes or not ground then
			continue
		end
		local report = { client = 0, shell = 0, scenes = 0 }
		plan.report[area.id] = report
		local rng = Rng.new(Rng.seedOf(`grounds:{area.id}`))
		local rect = area.rect
		local covers: { GroundSpawns.Post } = if ground.ambush then GroundSpawns.ambushPosts(Areas, area.id) else {}
		local routePoints: { { number } } = {}
		for _, route in GroundSpawns.packRoutes(Areas, area.id) do
			for _, p in route do
				table.insert(routePoints, p)
			end
		end

		local function add(sc: Scene, n: number, x: number, z: number, rot: number, variant: number): boolean
			local b = Kit.build(`Ground_{sc.kind}_{area.id}_{n}`, "ground", x, z, rot)
			sc.draw(b, function(lx: number, lz: number): number
				return Kit.gy(b, lx, lz)
			end, variant)
			local client = b.bp.detail + b.bp.fine
			if report.client + client > Grounds.BUDGET.client or report.shell + b.bp.shell > Grounds.BUDGET.shell then
				return false
			end
			report.client += client
			report.shell += b.bp.shell
			report.scenes += 1
			table.insert(plan.builds, b)
			table.insert(placed, { x, z, sc.r })
			table.insert(plan.clear, { x = x, z = z, r = sc.r + 2 })
			return true
		end

		local function inRect(x: number, z: number, r: number): boolean
			local m = r + Grounds.EDGE
			return x > rect[1] + m and x < rect[3] - m and z > rect[2] + m and z < rect[4] - m
		end

		for _, sc in scenes do
			local made = 0
			if sc.where == "fixed" then
				local site = sites[sc.site :: string]
				for i, p in (sc.at or {}) :: { { number } } do
					local x, z = site.x + p[1], site.z + p[2]
					if add(sc, i, x, z, p[3] or 0, 1) then
						made += 1
					end
				end
				continue
			end
			if sc.where == "cover" then
				-- between each ambush post and its road, off the road's surface
				for i, post in covers do
					if made >= sc.count then
						break
					end
					local x, z = post.x + post.dx * 5, post.z + post.dz * 5
					if MeadowsTerrain.roadDistance(x, z) > 1.5 and groundOk(x, z, 0) then
						local rot = math.deg(math.atan2(-post.dx, -post.dz))
						if add(sc, i, x, z, rot, (i - 1) % 2 + 1) then
							made += 1
							table.insert(posts, { x, z }) -- later scenes keep off the covers too
						end
					end
				end
				continue
			end
			local tries = 0
			local bestHigh: { number }? = nil
			while made < sc.count and tries < 400 do
				tries += 1
				Steps.pause()
				local x, z
				if sc.where == "route" and #routePoints > 0 then
					local p = routePoints[rng:int(1, #routePoints)]
					local a, d = rng:float(0, math.pi * 2), rng:float(sc.r + 8, sc.r + 22)
					x, z = p[1] + math.cos(a) * d, p[2] + math.sin(a) * d
				else
					x, z = rng:float(rect[1], rect[3]), rng:float(rect[2], rect[4])
				end
				if not inRect(x, z, sc.r) then
					continue
				end
				local road = MeadowsTerrain.roadDistance(x, z)
				local band = sc.band
				if sc.where == "road" and band then
					if road < band[1] + sc.r * 0.3 or road > band[2] + sc.r then
						continue
					end
				elseif road < Grounds.ROAD + sc.r then
					continue
				end
				if sc.where == "shore" and band then
					local d = MeadowsTerrain.lakeDistance(x, z)
					if d < band[1] or d > band[2] then
						continue
					end
				elseif sc.where == "brook" and band then
					local d = MeadowsTerrain.streamDistance(x, z)
					if d < band[1] or d > band[2] then
						continue
					end
				end
				local gap = Grounds.POST_GAP
				local extra = if sc.where == "road" then -2 else 0
				if not (Nature.isClear(x, z, sc.r + extra) and clearOf(x, z, sc.r, gap) and groundOk(x, z, sc.r)) then
					continue
				end
				if sc.where == "high" then
					local h = MeadowsTerrain.height(x, z)
					local best: { number } = bestHigh or { x, z, h }
					if h > best[3] then
						best = { x, z, h }
					end
					bestHigh = best
					if tries < 200 then
						continue
					end
					x, z = best[1], best[2]
				end
				local rot = if sc.face then faceRoad(x, z) else rng:float(0, 360)
				if add(sc, made + 1, x, z, rot, made % 3 + 1) then
					made += 1
				else
					break -- the ground's budget is spent
				end
				bestHigh = nil
			end
		end
	end
	cache = plan
	return plan
end

-- Adds the grounds' scenes to the Meadows' Builds and asks the trees to keep off them (nothing when `on` is false).
function Grounds.all(out: { Build }, on: boolean)
	local plan = Grounds.plan(on, out)
	for _, b in plan.builds do
		table.insert(out, b :: any)
	end
	for _, c in plan.clear do
		table.insert(Kit.keepClear, c)
	end
end

return Grounds
