--!strict
-- Gardens, yards and green plots between the houses (S21, MIASTO.md §8): orchards, vegetable beds, vineyards,
-- formal hedge gardens by the castle, paddocks, herb beds, training yards, meadows. One Build per plot, almost
-- everything "detail" (the client builds it near the camera); the terrain material under each plot comes from
-- MIASTO.md §3. Pure.

local Blueprint = require("./Blueprint")
local Fill = require("./Fill")
local Fillers = require("./Fillers")
local Furniture = require("./Furniture")
local GardenKit = require("./GardenKit")
local Greens = require("./Greens")
local KitSeat = require("../KitSeat")
local Palette = require("./Palette")
local Parterre = require("./Parterre")
local Parts = require("./Parts")
local Scarecrow = require("../Scarecrow")
local Structures = require("./Structures")
local Town = require("../../Data/Town")
local TownGeom = require("../TownGeom")
local TownModels = require("../TownModels")

type BP = Blueprint.Blueprint
type Build = Structures.Build
type Ground = (x: number, z: number) -> number
type Vec2 = { number }

local o = Parts.o

local Gardens = {}

local SOIL = { c = "#4A3A2A", m = "Ground" }

-- clear (miasto R10): circles { x, z, r } in the plot's local space where its planting stays off (the fillers)
-- add (2026-12-23): the Builds of the plot's big models (a coop, a washing line, a stone bench, beds, an apple tree, a
-- hedge), each its own like the plan's fillers, greens and street furniture, so they collide like those; `level`: the
-- drawn ground under a footprint varies by at most `rise` and nothing of it is `blocked` (a street's edge, a lamp)
type Ctx = {
	bp: BP,
	poly: { Vec2 },
	gy: (x: number, z: number) -> number,
	clear: { { number } },
	add: (kind: "filler" | "green" | "furniture" | "parterre", spec: any) -> (),
	vines: (modules: { { number } }) -> (),
	hedge: (modules: { { number } }) -> (),
	level: (box: GardenKit.Box, rise: number) -> (spot: GardenKit.Spot) -> boolean,
	blocked: (x: number, z: number) -> boolean,
}

local BENCH = Furniture.KINDS.bench.box
-- off a plot's edge: its own or its neighbour's fence and a step beside it
local OFF_FENCE = 1.2
-- off a formal garden's edge: its hedge
local OFF_HEDGE = GardenKit.INSET + GardenKit.HEDGE_HALF + 0.15

-- Fill.scatter inside the plot, without the points in its `clear` circles (the same random draws either way)
local function scatter(c: Ctx, rng: any, spacing: number, margin: number): { Vec2 }
	local pts = Fill.scatter(c.poly, rng, spacing, margin)
	if #c.clear == 0 then
		return pts
	end
	local out: { Vec2 } = {}
	for _, p in pts do
		local free = true
		for _, k in c.clear do
			if (p[1] - k[1]) ^ 2 + (p[2] - k[2]) ^ 2 < k[3] * k[3] then
				free = false
				break
			end
		end
		if free then
			table.insert(out, p)
		end
	end
	return out
end

-- R15 audit: every post on the plot's ground; miasto R23: one loop of sides (Parts.fences)
local function fenceAround(c: Ctx, kind: string, gap: boolean)
	local poly = c.poly
	local longest, best = 1, -1
	for i, a in poly do
		local b = poly[i % #poly + 1]
		local l = (b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2
		if l > best then
			best, longest = l, i
		end
	end
	local sides: { { number } } = {}
	for i, a in poly do
		local b = poly[i % #poly + 1]
		local ax, az, bx, bz = a[1], a[2], b[1], b[2]
		if gap and i == longest then
			-- leave a 4 stud opening in the middle of the longest side
			local mx, mz = (ax + bx) / 2, (az + bz) / 2
			local len = math.sqrt(best)
			local ux, uz = (bx - ax) / len, (bz - az) / len
			local ex, ez, fx, fz = mx - ux * 2, mz - uz * 2, mx + ux * 2, mz + uz * 2
			table.insert(sides, { ax, az, ex, ez })
			table.insert(sides, { fx, fz, bx, bz })
		else
			table.insert(sides, { ax, az, bx, bz })
		end
	end
	Parts.fences(c.bp, kind, c.gy, sides, c.clear)
end

-- A low bush with a few flowers of one colour.
local function bush(c: Ctx, x: number, z: number, s: number, flower: string?)
	local bp = c.bp
	local y = c.gy(x, z)
	-- miasto R31 (2026-12-24): the city's bush models (Data/Kit under:bush `town`); the ball read as an egg in the grass
	bp:beginKit("under:bush", x, y, z, s * 0.85, "detail")
	bp:add(
		"ball",
		2.2 * s,
		1.6 * s,
		2.2 * s,
		x,
		y + 0.6 * s,
		z,
		0,
		0,
		0,
		o({ c = bp:jitter("#46662F", 0.1), m = "LeafyGrass" })
	)
	if flower then
		for _ = 1, 3 do
			bp:add(
				"ball",
				0.5,
				0.5,
				0.5,
				x + bp.rng:float(-0.8, 0.8) * s,
				y + 1.2 * s,
				z + bp.rng:float(-0.8, 0.8) * s,
				0,
				0,
				0,
				{ c = flower, m = "SmoothPlastic", lod = "fine" }
			)
		end
	end
	bp:endKit()
end

local function orchard(c: Ctx)
	local bp = c.bp
	local pts = scatter(c, bp.rng, 8, 3)
	local shown = math.min(#pts, 10)
	-- 2026-12-23: up to two of its apple trees (the first and the last that fit) are the Blender one, off the others
	local along = Fill.longestEdge(c.poly)
	local mx, mz = Fill.centroid(c.poly)
	local big = 0
	local placed: { { number } } = {}
	local function swap(i: number): boolean
		if big >= Gardens.ORCHARD_TREES or i % 5 == 0 then
			return false
		end
		local keep = table.clone(c.clear)
		for j = 1, shown do
			if j ~= i then
				table.insert(keep, { pts[j][1], pts[j][2], 2.6 })
			end
		end
		for _, k in placed do
			table.insert(keep, k)
		end
		local box = GardenKit.APPLETREE
		local p = pts[i]
		local spot =
			GardenKit.nearest(c.poly, keep, box, p[1], p[2], 3, along, OFF_FENCE, { mx, mz }, c.level(box, 1.2))
		if not spot then
			return false
		end
		big += 1
		table.insert(placed, { spot.x, spot.z, 5 })
		c.add("green", { kind = "appletree", x = spot.x, z = spot.z, rot = spot.rot })
		return true
	end
	local model: { [number]: boolean } = {}
	for i = 1, shown do
		if swap(i) then
			model[i] = true
			break
		end
	end
	for i = shown, 1, -1 do
		if not model[i] and swap(i) then
			model[i] = true
			break
		end
	end
	for i = 1, shown do
		local p = pts[i]
		Parts.tree(bp, p[1], c.gy(p[1], p[2]), p[2], if i % 5 == 0 then "oak" else "apple", bp.rng:float(0.85, 1.1))
		if model[i] then
			bp:dropKit(#bp.kits) -- (drawn and dropped: the same random draws for the other trees)
		end
	end
	if c.bp.rng:chance(0.5) then
		fenceAround(c, "wattle", true)
	end
end

local function vegetables(c: Ctx)
	local bp = c.bp
	local deg = Fill.longestEdge(c.poly)
	local rows = Fill.rows(c.poly, deg, 3, 1.5)
	-- 2026-12-23: the wicker-fenced beds (the Blender model) where they fit, the plain rows beside them
	local beds = Gardens.beds(c.poly, c.clear, c.level(GardenKit.BEDS, 1))
	for _, b in beds do
		c.add("green", { kind = "beds", x = b.x, z = b.z, rot = b.rot })
	end
	local function free(x: number, z: number): boolean
		for _, b in beds do
			if GardenKit.boxDist(GardenKit.BEDS, b.x, b.z, b.rot, x, z) < 1 then
				return false
			end
		end
		for _, k in c.clear do
			if (x - k[1]) ^ 2 + (z - k[2]) ^ 2 < k[3] * k[3] then
				return false
			end
		end
		return true
	end
	local greens = { "#5E8A4A", "#6F9A50", "#4E7A3E", "#7A8A3E" }
	for i, r in rows do
		if i > 12 then
			break
		end
		for _, q in GardenKit.cut(r, 2, free) do
			local ya, yb = c.gy(q[1], q[2]), c.gy(q[3], q[4])
			bp:beam(q[1], ya + 0.2, q[2], q[3], yb + 0.2, q[4], 1.6, o(SOIL), 0.5)
			bp:beam(
				q[1],
				ya + 0.7,
				q[2],
				q[3],
				yb + 0.7,
				q[4],
				1,
				{ c = greens[i % #greens + 1], m = "LeafyGrass", lod = "detail" },
				0.7
			)
		end
	end
	-- scarecrow
	local pts: { Vec2 } = {}
	for _, p in scatter(c, bp.rng, 9, 3) do
		local off = true
		for _, b in beds do
			off = off and GardenKit.boxDist(GardenKit.BEDS, b.x, b.z, b.rot, p[1], p[2]) >= 2.5
		end
		if off then
			table.insert(pts, p)
		end
	end
	if #pts > 0 and bp.rng:chance(0.6) then
		local p = pts[bp.rng:int(1, #pts)]
		-- turned by its place (no extra draw)
		local turn = (p[1] * 7 + p[2] * 13) % 360
		Scarecrow.place(bp, p[1], c.gy(p[1], p[2]), p[2], { yaw = turn, simple = true, mirror = turn > 180 })
	end
	fenceAround(c, "wattle", true)
end

-- 2026-12-23 (miasto R22): the trellis rows (Parterre.vineRows), 4 studs apart, off the plot's fence, the kept circles
-- and the streets
local function vineyard(c: Ctx)
	local function free(x: number, z: number): boolean
		if TownGeom.edgeDist(c.poly, x, z) < Parterre.VINE_HALF + 0.6 or c.blocked(x, z) then
			return false
		end
		for _, k in c.clear do
			if (x - k[1]) ^ 2 + (z - k[2]) ^ 2 < (k[3] + Parterre.VINE_HALF) ^ 2 then
				return false
			end
		end
		return true
	end
	local modules: { { number } } = {}
	for i, r in Fill.rows(c.poly, Fill.longestEdge(c.poly), 4, 2) do
		if i > 10 then
			break
		end
		for _, q in GardenKit.cut(r, Parterre.VINE_LEAST, free) do
			for _, m in Parterre.vineModules(q) do
				table.insert(modules, m)
			end
		end
	end
	c.vines(modules)
end

Gardens.ORCHARD_TREES = 2 -- Blender apple trees in an orchard
Gardens.HERB_BEDS = 8 -- stone beds in a herb garden
Gardens.BEDS = 3 -- wicker-fenced beds in a vegetable garden

-- 2026-12-23: the stone benches of a formal garden: two facing each other over its middle (ox, oz), along one axis or
-- the other, off its hedge; one, when only one fits.
function Gardens.formalBenches(
	poly: { Vec2 },
	clear: { { number } },
	ox: number,
	oz: number,
	level: ((spot: GardenKit.Spot) -> boolean)?
): { GardenKit.Spot }
	local best: { GardenKit.Spot } = {}
	for _, off in { 4.5, 3.8 } do
		for _, axis in { 0, 90 } do
			local found: { GardenKit.Spot } = {}
			for _, a in { axis, axis + 180 } do
				-- the back away from the middle (local +Z out)
				local ra = math.rad(a)
				local spot = { x = ox + math.sin(ra) * off, z = oz + math.cos(ra) * off, rot = a }
				if GardenKit.fits(poly, clear, BENCH, spot.x, spot.z, a, OFF_HEDGE) and (not level or level(spot)) then
					table.insert(found, spot)
				end
			end
			if #found > #best then
				best = found
			end
		end
	end
	return best
end

-- 2026-12-23: the wicker-fenced beds of a vegetable garden: up to BEDS in rows along its longest edge, a path between
-- them, their way in to the garden's middle. (2026-12-23, miasto R22: `box`, `most`, `margin`: the herb gardens' beds.)
function Gardens.beds(
	poly: { Vec2 },
	clear: { { number } },
	level: ((spot: GardenKit.Spot) -> boolean)?,
	footprint: GardenKit.Box?,
	most: number?,
	margin: number?
): { GardenKit.Spot }
	local box = footprint or GardenKit.BEDS
	local rot = -Fill.longestEdge(poly)
	local mx, mz = Fill.centroid(poly)
	local reach = 0
	for _, p in poly do
		reach = math.max(reach, math.sqrt((p[1] - mx) ^ 2 + (p[2] - mz) ^ 2))
	end
	local out: { GardenKit.Spot } = {}
	local at: { Vec2 } = {}
	local n = math.ceil(reach)
	for v = -n, n, 1.5 do
		for u = -n, n, 1.5 do
			if #out >= (most or Gardens.BEDS) then
				return out
			end
			local near = false
			for _, k in at do
				near = near
					or (math.abs(k[1] - u) < box[2] - box[1] + 1.5 and math.abs(k[2] - v) < box[4] - box[3] + 1.5)
			end
			if near then
				continue
			end
			local x, z = GardenKit.point(mx, mz, rot, u, v)
			local fx, fz = TownGeom.front(rot)
			local turn = if fx * (mx - x) + fz * (mz - z) < 0 then 180 else 0
			local spot = { x = x, z = z, rot = (rot + turn) % 360 }
			if
				GardenKit.fits(poly, clear, box, x, z, spot.rot, margin or OFF_FENCE + 0.6)
				and (not level or level(spot))
			then
				table.insert(out, spot)
				table.insert(at, { u, v })
			end
		end
	end
	return out
end

local function formal(c: Ctx)
	local bp = c.bp
	-- clipped hedges just inside the plot border (2026-12-23: the Blender hedge, GardenKit.hedge)
	c.hedge(GardenKit.hedge(c.poly, c.clear, c.blocked))
	-- topiary on the quarters, a sundial or a statue in the middle (R15 audit: the middle is a point inside the plot,
	-- Fill.innerPoint; the benches beside it only where the whole bench lies inside, off the `clear` circles)
	local ox, oz = Fill.innerPoint(c.poly)
	local benches = Gardens.formalBenches(c.poly, c.clear, ox, oz, c.level(BENCH, 0.8))
	for _, b in benches do
		c.add("furniture", { kind = "bench", x = b.x, z = b.z, rot = b.rot })
	end
	local function offBenches(x: number, z: number): boolean
		for _, b in benches do
			if GardenKit.boxDist(BENCH, b.x, b.z, b.rot, x, z) < 1.5 then
				return false
			end
		end
		return true
	end
	local pts = scatter(c, bp.rng, 9, 4)
	local dial = bp.rng:chance(0.5)
	-- 2026-12-23 (miasto R22): the Blender sundial or stag in the middle, the clipped bushes round it, whole and off the
	-- hedge, the benches and each other (Parterre)
	local strip = TownGeom.edgeDist(c.poly, ox, oz) < GardenKit.NARROW
	local margin = if strip then GardenKit.NARROW_INSET + GardenKit.HEDGE_HALF + 0.15 else OFF_HEDGE
	local keep = table.clone(c.clear)
	local function place(kind: string, x: number, z: number, reach: number, rot: number, r: number): boolean
		local box = Parterre.KINDS[kind]
		local level = c.level(box, 0.8)
		local spot = GardenKit.nearest(c.poly, keep, box, x, z, reach, -rot, margin, { x, z }, function(at)
			for _, b in benches do
				for _, p in GardenKit.samples(box, at.x, at.z, at.rot) do
					if GardenKit.boxDist(BENCH, b.x, b.z, b.rot, p[1], p[2]) < 1.2 then
						return false
					end
				end
			end
			return level(at)
		end)
		if spot then
			table.insert(keep, { spot.x, spot.z, r })
			c.add("parterre", { kind = kind, x = spot.x, z = spot.z, rot = spot.rot })
		end
		return spot ~= nil
	end
	-- the stag's long side to the benches, the dial's face past them; without benches along the plot
	local along = if benches[1] then benches[1].rot else -Fill.longestEdge(c.poly)
	place(if dial then "sundial" else "stag", ox, oz, 1.5, if dial then along + 90 else along, 3)
	local n = 0
	for _, p in pts do
		if (p[1] - ox) ^ 2 + (p[2] - oz) ^ 2 > 16 and offBenches(p[1], p[2]) then
			if place(if n % 2 == 0 then "topiaryDouble" else "topiaryCone", p[1], p[2], 2, along, 3) then
				n += 1
			end
		end
	end
end

-- a yard's things: how far each reaches from its point (yardThings' picks: a woodpile with its stump, a cart, barrels
-- and a crate, a haystack, a coop, a washing line)
local YARD_R = { 3.8, 5, 3, 2.2, 3, 3.2 }
local COOP, WASHING = 5, 6

-- `plan`: what becomes of thing i: "model" or "gone" is drawn and dropped (the same random draws for the others)
local function yardThings(c: Ctx, plan: { [number]: string }?): { { number } }
	local bp = c.bp
	local rng = bp.rng
	local pts = scatter(c, rng, 7, 2.5)
	local picks: { { number } } = {}
	for i, p in pts do
		if i > 5 then
			break
		end
		local x, z = p[1], p[2]
		local y = c.gy(x, z)
		local pick = rng:int(1, 6)
		table.insert(picks, { x, z, YARD_R[pick], pick })
		local drop = plan ~= nil and plan[i] ~= nil
		if drop then
			bp:beginKit("gone", x, y, z, 1, "detail")
		end
		if pick == 1 then
			Parts.woodpile(bp, x, y, z, rng:float(0, 180), 4)
			bp:add("cyl", 1.2, 1.4, 1.4, x + 3, c.gy(x + 3, z) + 0.6, z, 0, 0, 90, o(Palette.timber[2]))
		elseif pick == 2 then
			Parts.cart(bp, x, y, z, rng:float(0, 360))
		elseif pick == 3 then
			-- R15 audit: each on the ground at its own point (the crate 2 studs off sank 2.1 on a slope)
			Parts.barrel(bp, x, y, z)
			Parts.barrel(bp, x + 2, c.gy(x + 2, z + 0.4), z + 0.4)
			Parts.crate(bp, x + 0.8, c.gy(x + 0.8, z - 2), z - 2, 1.6)
		elseif pick == 4 then
			Parts.haystack(bp, x, y, z, 1.8)
		elseif pick == 5 then
			-- chicken coop on legs
			bp:push(x, y, z, 0, rng:float(0, 360), 0)
			for _, s in { -1, 1 } do
				bp:box(0.3, 1.2, 0.3, s * 1.3, 0.6, -1, o(Palette.timber[1]))
				bp:box(0.3, 1.2, 0.3, s * 1.3, 0.6, 1, o(Palette.timber[1]))
			end
			bp:box(3, 1.8, 2.4, 0, 2.1, 0, o(Palette.pick(rng, Palette.planks)))
			bp:add("wedge", 3.2, 1, 1.4, 0, 3.5, -0.7, 0, 0, 0, o(Palette.pick(rng, Palette.shingles)))
			bp:add("wedge", 3.2, 1, 1.4, 0, 3.5, 0.7, 0, 180, 0, o(Palette.pick(rng, Palette.shingles)))
			bp:beam(0, 1.2, -1.2, 0, 0, -2.6, 0.8, o(Palette.planks[2]), 0.15)
			bp:pop()
		else
			-- washing line
			bp:push(x, y, z, 0, rng:float(0, 180), 0)
			bp:box(0.3, 4.4, 0.3, -3, 2.2, 0, o(Palette.timber[1]))
			bp:box(0.3, 4.4, 0.3, 3, 2.2, 0, o(Palette.timber[1]))
			bp:box(6, 0.08, 0.08, 0, 4.2, 0, { c = "#8A7A5A", m = "Fabric", lod = "fine" })
			for k = 0, 2 do
				local cloth = ({ "#E0D6C0", "#7A3B2E", "#3E5A7A", "#C8B890" })[rng:int(1, 4)]
				bp:box(1.2, 1.6, 0.08, -1.6 + k * 1.6, 3.4, 0, { c = cloth, m = "Fabric", lod = "detail" })
			end
			bp:pop()
		end
		if drop then
			bp:endKit()
			bp:dropKit(#bp.kits)
		end
	end
	return picks
end

-- 2026-12-23: a yard's coop and washing line are the Blender scenes (Fillers, bigger than the old bricks) on the
-- nearest spot where the whole patch fits off the plot's edges and its other things, one of a kind in a yard; a second
-- one or one that fits nowhere goes, unless the yard would stand empty.
local function yard(c: Ctx, seed: number)
	local trial = table.clone(c)
	trial.bp = Blueprint.new(seed)
	local things = yardThings(trial)
	local keep = table.clone(c.clear)
	local others = 0
	for _, t in things do
		if t[4] ~= COOP and t[4] ~= WASHING then
			table.insert(keep, { t[1], t[2], t[3] })
			others += 1
		end
	end
	local plan: { [number]: string } = {}
	local along = Fill.longestEdge(c.poly)
	local mx, mz = Fill.innerPoint(c.poly)
	local scenes: { [number]: boolean } = {}
	for i, t in things do
		local pick = t[4]
		if (pick == COOP or pick == WASHING) and not scenes[pick] then
			local box = if pick == COOP then GardenKit.HENHOUSE else GardenKit.WASHING
			local spot =
				GardenKit.nearest(c.poly, keep, box, t[1], t[2], 12, along, OFF_FENCE, { mx, mz }, c.level(box, 1))
			if spot then
				scenes[pick] = true
				plan[i] = "model"
				others += 1
				table.insert(keep, { spot.x, spot.z, 6.5 })
				c.add("filler", {
					kind = if pick == COOP then "henhouse" else "washing",
					x = spot.x,
					z = spot.z,
					rot = spot.rot,
				})
			end
		end
	end
	if others > 0 then
		for i, t in things do
			if (t[4] == COOP or t[4] == WASHING) and not plan[i] then
				plan[i] = "gone"
			end
		end
	end
	yardThings(c, plan)
end

local function backGarden(c: Ctx)
	local bp = c.bp
	local rng = bp.rng
	local pts = scatter(c, rng, 8, 2.5)
	for i, p in pts do
		if i > 6 then
			break
		end
		local x, z = p[1], p[2]
		local y = c.gy(x, z)
		if i <= 2 then
			Parts.tree(bp, x, y, z, if rng:chance(0.5) then "apple" else "birch", rng:float(0.8, 1))
		elseif i == 3 then
			local ry = rng:float(0, 180)
			bp:push(x, y, z, 0, ry, 0)
			bp:box(5, 0.8, 2.4, 0, 0.4, 0, o(Palette.planks[1]))
			bp:box(4.6, 0.3, 2, 0, 0.85, 0, o(SOIL))
			for k = 0, 3 do
				bp:add(
					"ball",
					0.9,
					0.7,
					0.9,
					-1.6 + k * 1.05,
					1.15,
					0,
					0,
					0,
					0,
					{ c = "#5E8A4A", m = "LeafyGrass", lod = "fine" }
				)
			end
			bp:pop()
		elseif i == 4 then
			-- 2026-12-23: the stone bench, facing the garden's middle, its back to the edge, where it fits
			Parts.bench(bp, x, y, z, rng:float(0, 360), 3.6)
			local keep = table.clone(c.clear)
			for j, q in pts do
				if j ~= i and j <= 6 then
					table.insert(keep, { q[1], q[2], if j == 3 then 2.9 else 1.6 })
				end
			end
			local spot = GardenKit.nearest(
				c.poly,
				keep,
				BENCH,
				x,
				z,
				9,
				Fill.longestEdge(c.poly),
				OFF_FENCE,
				{ Fill.innerPoint(c.poly) },
				c.level(BENCH, 0.8)
			)
			if spot then
				bp:dropKit(#bp.kits)
				c.add("furniture", { kind = "bench", x = spot.x, z = spot.z, rot = spot.rot })
			end
		else
			bush(c, x, z, rng:float(0.8, 1.2), ({ "#C8505A", "#E0C050", "#E8E0D0", "#9A60B0" })[rng:int(1, 4)])
		end
	end
end

local function paddock(c: Ctx)
	local bp = c.bp
	fenceAround(c, "rail", true)
	local pts = scatter(c, bp.rng, 9, 3)
	if #pts > 0 then
		local p = pts[1]
		local y = c.gy(p[1], p[2])
		local ry = bp.rng:float(0, 180)
		bp:push(p[1], y, p[2], 0, ry, 0)
		bp:box(5, 1.2, 1.4, 0, 0.6, 0, o(Palette.planks[1]))
		bp:box(4.4, 0.2, 0.9, 0, 1.15, 0, { c = "#3A5A6A", m = "Glass", lod = "detail" })
		bp:pop()
	end
	if #pts > 2 then
		local p = pts[#pts]
		Parts.haystack(bp, p[1], c.gy(p[1], p[2]), p[2], 2)
	end
end

local function herbs(c: Ctx)
	local bp = c.bp
	-- 2026-12-23 (miasto R22): the stone beds in rows along the plot, a path round each (a size smaller in a small plot);
	-- the old crates only where not one fits
	for _, size in { 1, 0.8 } do
		local box: GardenKit.Box = {}
		for i, v in Parterre.KINDS.herbbed do
			box[i] = v * size
		end
		local beds = Gardens.beds(c.poly, c.clear, c.level(box, 0.8), box, Gardens.HERB_BEDS, 1.5)
		for _, b in beds do
			c.add("parterre", { kind = "herbbed", x = b.x, z = b.z, rot = b.rot, s = size })
		end
		if #beds > 0 then
			fenceAround(c, "picket", true)
			return
		end
	end
	local cols = { "#8A6AB0", "#E0C050", "#E8E0D0", "#6A9A50", "#C8505A" }
	for i, p in scatter(c, bp.rng, 4, 2) do
		if i > 16 then
			break
		end
		local y = c.gy(p[1], p[2])
		bp:box(2.6, 0.5, 2.6, p[1], y + 0.25, p[2], o(Palette.planks[4]))
		bp:box(2.2, 0.8, 2.2, p[1], y + 0.8, p[2], { c = bp:jitter("#4F6B35", 0.1), m = "LeafyGrass", lod = "detail" })
		bp:box(1.8, 0.3, 1.8, p[1], y + 1.3, p[2], { c = cols[i % #cols + 1], m = "SmoothPlastic", lod = "fine" })
	end
	fenceAround(c, "picket", true)
end

local function trainingYard(c: Ctx)
	local bp = c.bp
	local rng = bp.rng
	for i, p in scatter(c, rng, 7, 3) do
		if i > 6 then
			break
		end
		local x, z = p[1], p[2]
		local y = c.gy(x, z)
		if i % 3 == 0 then
			-- archery target
			bp:push(x, y, z, 0, rng:float(-20, 20), 0)
			bp:beginProp("prop:archeryTarget", 0, 0, -0.3, 1, "detail") -- 2026-12-08: Blender target (Data/Kit)
			bp:beam(0, 0, 0.8, 0, 3.6, 0, 0.3, o(Palette.timber[1]))
			bp:beam(0, 0, -0.8, 0, 3.6, 0, 0.3, o(Palette.timber[1]))
			bp:add("cyl", 0.5, 3.4, 3.4, 0, 3.2, -0.3, 0, 90, 0, { c = "#C8B890", m = "Fabric", lod = "detail" })
			bp:add("cyl", 0.55, 2.2, 2.2, 0, 3.2, -0.32, 0, 90, 0, { c = "#8A2A22", m = "Fabric", lod = "detail" })
			bp:add("cyl", 0.6, 0.9, 0.9, 0, 3.2, -0.34, 0, 90, 0, { c = "#E0C050", m = "Fabric", lod = "fine" })
			bp:endKit()
			bp:pop()
		else
			-- straw dummy on a post; 2026-12-08: Blender dummy (Data/Kit), turned by its place (no extra draw)
			bp:push(x, y, z, 0, (x * 7 + z * 13) % 360, 0)
			bp:beginProp("prop:dummy", 0, 0, 0, 1, "detail")
			bp:pop()
			bp:box(0.4, 5.2, 0.4, x, y + 2.6, z, o(Palette.timber[1]))
			bp:box(3.4, 0.35, 0.35, x, y + 4, z, o(Palette.timber[1]))
			bp:add("cyl", 2.4, 1.6, 1.6, x, y + 3.6, z, 0, 0, 90, { c = "#B89A55", m = "Grass", lod = "detail" })
			bp:add("ball", 1.1, 1.1, 1.1, x, y + 5.4, z, 0, 0, 0, { c = "#9A8050", m = "Fabric", lod = "detail" })
			bp:endKit()
		end
	end
	local pts = scatter(c, rng, 11, 2)
	if #pts > 0 then
		local p = pts[#pts]
		local y = c.gy(p[1], p[2])
		bp:push(p[1], y, p[2], 0, rng:float(0, 360), 0)
		bp:beginProp("prop:weaponRack", 0, 0, 0.25, 1, "detail") -- 2026-12-08: Blender spear rack (Data/Kit)
		bp:box(4.4, 0.3, 0.3, 0, 3.2, 0, o(Palette.timber[1]))
		bp:box(4.4, 0.3, 0.3, 0, 0.8, 0.5, o(Palette.timber[1]))
		for k = 0, 3 do
			bp:rbox(0.2, 4.2, 0.2, -1.5 + k, 2.1, 0.2, 10, 0, 0, o(Palette.metal[1], "fine"))
		end
		bp:endKit()
		bp:pop()
	end
	fenceAround(c, "rail", true)
end

local MEADOW_BARE: { [number]: boolean } = { [5] = true, [10] = true }
local function meadow(c: Ctx, pasture: boolean)
	local bp = c.bp
	local rng = bp.rng
	-- 2026-12-16 (Studio, plan B: the meadows were sprinkled with grass cubes): clumps of wild flowers and low bushes
	-- (the kit's undergrowth on the detail level, a low leafy mound without the kit), fewer and farther apart
	for i, p in scatter(c, rng, 7, 1.5) do
		if i > 10 then
			break
		end
		local y = c.gy(p[1], p[2])
		local kind = if i % 3 == 0 then "bush" else "wildflowers"
		bp:beginKit(`under:{kind}`, p[1], y, p[2], 1, "detail")
		bp:add(
			"ball",
			if kind == "bush" then 2.6 else 1.8,
			if kind == "bush" then 1.8 else 0.9,
			if kind == "bush" then 2.6 else 1.8,
			p[1],
			y + 0.3,
			p[2],
			0,
			0,
			0,
			{ c = bp:jitter(if kind == "bush" then "#46662F" else "#6E8A3E", 0.1), m = "LeafyGrass", lod = "detail" }
		)
		-- R15 audit: the flower head in the clump's top (was y + 1.3: it hung 1.1 over the ground); miasto R23: in the
		-- slot, the models have flowers of their own
		if kind ~= "bush" and rng:chance(0.3) then
			bp:add("ball", 0.4, 0.4, 0.4, p[1] + 0.4, y + 0.8, p[2], 0, 0, 0, {
				c = ({ "#E8E0D0", "#E0C050", "#C8505A", "#7A8AD0" })[rng:int(1, 4)],
				m = "SmoothPlastic",
				lod = "fine",
			})
		end
		bp:endKit()
		-- miasto R23: the new clumps are fuller: two spots of a plot's ten stay grass (the city's budget of triangles,
		-- tests/townperf.spec); drawn first, so the plot's later draws do not change
		if MEADOW_BARE[i] then
			bp:dropKit(#bp.kits)
		end
	end
	local pts = scatter(c, rng, 14, 4)
	if #pts > 0 then
		local p = pts[1]
		Parts.tree(bp, p[1], c.gy(p[1], p[2]), p[2], if rng:chance(0.5) then "oak" else "willow", rng:float(1, 1.25))
	end
	if pasture then
		fenceAround(c, "rail", true)
		if #pts > 1 then
			local p = pts[#pts]
			Parts.haystack(bp, p[1], c.gy(p[1], p[2]), p[2], 2.2)
		end
	end
end

-- miasto R11: the layouts that do not draw through scatter (rows, hedges, fences, benches) still keep off `clear`:
-- a kit slot whose foot stands in a circle goes whole, a loose piece whose centre does goes alone.
local function inClear(clear: { { number } }, x: number, z: number): boolean
	for _, k in clear do
		if (x - k[1]) ^ 2 + (z - k[2]) ^ 2 < k[3] * k[3] then
			return true
		end
	end
	return false
end

local function prune(bp: BP, clear: { { number } })
	for i = #bp.kits, 1, -1 do
		local p = bp.kits[i].p
		if inClear(clear, p[1], p[3]) then
			bp:dropKit(i)
		end
	end
	local kept = {}
	for _, piece in bp.pieces do
		if piece.k == nil and inClear(clear, piece.p[1], piece.p[3]) then
			if piece.lod == "shell" then
				bp.shell -= 1
			elseif piece.lod == "fine" then
				bp.fine -= 1
			else
				bp.detail -= 1
			end
		else
			table.insert(kept, piece)
		end
	end
	bp.pieces = kept
	local lights = {}
	for _, l in bp.lights do
		if not inClear(clear, l.p[1], l.p[3]) then
			table.insert(lights, l)
		end
	end
	bp.lights = lights
end

-- `extra`: more circles { x, z, r } in map space the planting keeps off (miasto R13: the street furniture)
-- `taken` (2026-12-23): a map point the plot's big models keep off (`all`: streets, lamps). Second value: their Builds
-- (Ctx.add).
function Gardens.build(
	g: any,
	ground: Ground,
	extra: { { number } }?,
	taken: ((x: number, z: number) -> boolean)?
): (Build, { Build })
	local cx, cz = Fill.centroid(g.poly)
	local y0 = ground(cx, cz)
	local bp = Blueprint.new(g.seed)
	local clear: { { number } } = {}
	for _, k in g.clear or {} do
		table.insert(clear, { k[1] - cx, k[2] - cz, k[3] })
	end
	local more: { { number } } = extra or {}
	for _, k in more do
		table.insert(clear, { k[1] - cx, k[2] - cz, k[3] })
	end
	local models: { Build } = {}
	-- the ground at the drawn terrain's columns (KitSeat.drawn asks for nothing else), looked up once
	local columns: { [number]: number } = {}
	local function column(x: number, z: number): number
		local key = x * 65536 + z
		local h = columns[key]
		if not h then
			h = ground(x, z)
			columns[key] = h
		end
		return h
	end
	-- (a seed offset past the plan's own fillers, greens and furniture: Build seeds only jitter the stand-ins)
	local base = 1000 + g.seed % 1000
	local c: Ctx = {
		bp = bp,
		poly = Fill.localPoly(g.poly, cx, cz),
		gy = function(x: number, z: number): number
			return ground(cx + x, cz + z) - y0
		end,
		clear = clear,
		add = function(kind: "filler" | "green" | "furniture" | "parterre", spec: any)
			spec.id = `{g.id}_{#models + 1}`
			spec.x += cx
			spec.z += cz
			local make: any = if kind == "filler"
				then Fillers.build
				elseif kind == "green" then Greens.build
				elseif kind == "parterre" then Parterre.build
				else Furniture.build
			table.insert(models, make(spec, base + #models, ground))
		end,
		hedge = function(modules: { { number } })
			local moved: { { number } } = {}
			for _, m in modules do
				table.insert(moved, { m[1] + cx, m[2] + cz, m[3] + cx, m[4] + cz })
			end
			if #moved > 0 then
				table.insert(models, Greens.hedgeRow(g.id, moved, ground))
			end
		end,
		vines = function(modules: { { number } })
			local moved: { { number } } = {}
			for _, m in modules do
				table.insert(moved, { m[1] + cx, m[2] + cz, m[3] + cx, m[4] + cz })
			end
			if #moved > 0 then
				table.insert(models, Parterre.vineRows(g.id, moved, ground))
			end
		end,
		level = function(box: GardenKit.Box, rise: number): (GardenKit.Spot) -> boolean
			return function(spot: GardenKit.Spot): boolean
				local lo, hi = math.huge, -math.huge
				for _, p in GardenKit.samples(box, spot.x, spot.z, spot.rot) do
					if taken and taken(cx + p[1], cz + p[2]) then
						return false
					end
					local h = KitSeat.drawn(column, cx + p[1], cz + p[2])
					lo, hi = math.min(lo, h), math.max(hi, h)
				end
				return hi - lo <= rise
			end
		end,
		blocked = function(x: number, z: number): boolean
			return taken ~= nil and taken(cx + x, cz + z)
		end,
	}
	local kind = g.kind
	if kind == "orchard" then
		orchard(c)
	elseif kind == "vegetables" then
		vegetables(c)
	elseif kind == "vineyard" then
		vineyard(c)
	elseif kind == "formal" then
		formal(c)
	elseif kind == "yard" then
		yard(c, g.seed)
	elseif kind == "backGarden" then
		backGarden(c)
	elseif kind == "paddock" then
		paddock(c)
	elseif kind == "herbs" then
		herbs(c)
	elseif kind == "trainingYard" then
		trainingYard(c)
	else
		meadow(c, kind == "pasture")
	end
	if #clear > 0 then
		prune(bp, clear)
	end
	if #bp.pieces == 0 and #models == 0 then
		-- narrow leftover strips: a few shrubs so no garden is bare
		for i, p in scatter(c, bp.rng, 4.5, 1.4) do
			if i > 6 then
				break
			end
			bush(c, p[1], p[2], bp.rng:float(0.7, 1), if i % 2 == 0 then "#C9A0D8" else nil)
		end
	end
	return { name = g.id, bp = bp, at = { x = cx, y = y0, z = cz, rot = 0 }, tag = "garden" }, models
end

-- miasto R21 (2026-12-23): the studs from a map point to the nearest wall: a lot, a special building, a whole Blender
-- building or the inner face of the town wall (0 inside one)
function Gardens.room(city: any): (x: number, z: number) -> number
	local polys: { { Vec2 } } = {}
	for _, l in city.lots do
		table.insert(polys, TownGeom.rect(l.x, l.z, l.w, l.d, l.rot))
	end
	for _, s in city.specials do
		if not Town.model(s.id) then
			table.insert(polys, TownGeom.rect(s.x, s.z, s.w, s.d, s.rot))
		end
	end
	for _, m in Town.models do
		for _, poly in TownModels.corePolys(m) do
			table.insert(polys, poly)
		end
	end
	return function(x: number, z: number): number
		local near = math.max(0, TownGeom.edgeDist(city.wall, x, z) - Structures.WALL_THICK / 2)
		for _, poly in polys do
			if TownGeom.inPoly(poly, x, z) then
				return 0
			end
			near = math.min(near, TownGeom.edgeDist(poly, x, z))
		end
		return near
	end
end

function Gardens.all(city: any, ground: Ground): { Build }
	local room = Gardens.room(city)
	local out: { Build } = {}
	-- miasto R13: the street furniture's circles (Logic/TownGen/Furniture), for the gardens they reach into
	local furniture: { { number } } = {}
	for _, f in city.furniture or {} do
		local spec = Furniture.KINDS[f.kind]
		if spec then
			table.insert(furniture, { f.x, f.z, spec.r + 1.5 })
		end
	end
	for _, g in city.gardens do
		local extra: { { number } } = {}
		for _, k in furniture do
			if TownGeom.inPoly(g.poly, k[1], k[2]) or TownGeom.edgeDist(g.poly, k[1], k[2]) < k[3] + 3 then
				table.insert(extra, k)
			end
		end
		-- what the big models keep off where the plot reaches it: a street and its edge, a lamp's post
		local cx, cz = Fill.centroid(g.poly)
		local reach = 0
		for _, p in g.poly do
			reach = math.max(reach, math.sqrt((p[1] - cx) ^ 2 + (p[2] - cz) ^ 2))
		end
		local streets, lamps = {}, {}
		for _, st in city.streets or {} do
			if TownGeom.lineDist(st.pts, cx, cz) < st.w / 2 + 1.2 + reach then
				table.insert(streets, st)
			end
		end
		for _, l in city.lamps or {} do
			if (l.x - cx) ^ 2 + (l.z - cz) ^ 2 < (reach + 3) ^ 2 then
				table.insert(lamps, l)
			end
		end
		local function taken(x: number, z: number): boolean
			for _, st in streets do
				if TownGeom.lineDist(st.pts, x, z) < st.w / 2 + 1.2 then
					return true
				end
			end
			for _, l in lamps do
				if (x - l.x) ^ 2 + (z - l.z) ^ 2 < 7 then
					return true
				end
			end
			return false
		end
		local b, models = Gardens.build(g, ground, extra, taken)
		-- miasto R21: the trees and bushes know their room (Data/Kit `town` lists, Logic/KitPick)
		for _, slot in b.bp.kits do
			if string.sub(slot.key, 1, 5) == "tree:" or slot.key == "under:bush" then
				slot.room = room(b.at.x + slot.p[1], b.at.z + slot.p[3])
			end
		end
		-- miasto R11: a sliver under the wall's stairs keeps nothing of its own (all of it `clear`)
		if #b.bp.pieces > 0 then
			table.insert(out, b)
		end
		for _, m in models do
			table.insert(out, m :: any)
		end
	end
	return out
end

return Gardens
