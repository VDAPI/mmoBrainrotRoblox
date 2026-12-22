--!strict
-- W28: street lamps of the city, placed by rule instead of by hand (owner 2026-10-20: the old lamps were low, few
-- and scattered, the town dark and patchy at night). `tools/town_lamps.luau` runs `place` and writes the result into
-- Data/Town/city.luau (`lamps`), so the game only reads data. Order of the passes: the old ramp lanterns stay, then
-- a pair at each gate, at the entrances of the special buildings, at both ends of every bridge, between the market
-- stalls and in the corners of the squares, then along every street (alternating sides every SPACING studs, the
-- arm over the road), and last a fill pass that adds a lamp wherever a point of a street centre line is still
-- farther than COVER studs from the nearest lamp. Every lamp stands on open ground (TownTerrain.isOpen), beside the
-- streets and ramps, off doors, NPCs, escort waypoints, signs, wells, the fountain, the spawn, the arena (another session rebuilds
-- it) and the Halls of Fame. Pure; tests/town.spec checks the coverage on the data.

local Quests = require("../Data/Quests")
local Town = require("../Data/Town")
local Furniture = require("./TownGen/Furniture")
local Greens = require("./TownGen/Greens")
local Quays = require("./TownGen/Quays")
local Structures = require("./TownGen/Structures")
local TownGeom = require("./TownGeom")
local TownModels = require("./TownModels")
local TownSigns = require("./TownSigns")
local TownTerrain = require("./TownTerrain")

type Vec2 = { number }
export type Lamp = { id: string, kind: "post" | "rampLantern", x: number, z: number, rot: number? }

local TownLamps = {}

-- 2026-12-16 (Studio, plan B: 256 lamps, 1280 server parts, a forest of posts on the squares): sparser along the
-- streets (was 24 / 18), squares lit from their edge only, nothing in a model's way in, a gate's passage or by a
-- bridge's end (the Blender bridges carry their own lamps)
TownLamps.SPACING = 36 -- along a street, alternating sides
TownLamps.COVER = 26 -- no point of a street centre line farther than this from a lamp
TownLamps.MIN_GAP = 10 -- between two lamps
TownLamps.STEP = 2 -- sampling step of the street centre lines
TownLamps.MODEL_MARGIN = 6 -- studs a lamp keeps from a Blender building's core rects
TownLamps.ENTRANCE_MARGIN = 2 -- studs a lamp keeps from a model's way in (Logic/TownModels.entranceLane)
TownLamps.BRIDGE_END = 8 -- studs a lamp keeps from a bridge's end (its own lamps stand there)
TownLamps.GATE_THROAT = 9 -- half width of a gate's passage (the gate to 8 studs past its arrival point) kept clear
TownLamps.SQUARE_EDGE = 4 -- a lamp on a square stands within this many studs of its edge
-- the most lamps on (or within SQUARE_EDGE of) a square, by its area
function TownLamps.squareCap(area: number): number
	return if area < 1500 then 2 elseif area < 10000 then 4 else 8
end

-- Sample points of every street centre line (x, z), STEP studs apart, ends included.
function TownLamps.samples(city: any): { Vec2 }
	local out: { Vec2 } = {}
	for _, street in city.streets do
		local pts = street.pts
		for i = 1, #pts - 1 do
			local ax, az, bx, bz = pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2]
			local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
			local n = math.max(1, math.ceil(len / TownLamps.STEP))
			for k = 0, n do
				local t = k / n
				table.insert(out, { ax + (bx - ax) * t, az + (bz - az) * t })
			end
		end
	end
	return out
end

-- Distance from (x, z) to the nearest lamp of `lamps`.
function TownLamps.nearest(lamps: { Lamp }, x: number, z: number): number
	local best = math.huge
	for _, l in lamps do
		local d = (l.x - x) ^ 2 + (l.z - z) ^ 2
		if d < best then
			best = d
		end
	end
	return math.sqrt(best)
end

-- Rotation of a lamp whose arm (local +X) points from (x, z) toward (tx, tz).
local function aim(x: number, z: number, tx: number, tz: number): number
	local dx, dz = tx - x, tz - z
	if dx * dx + dz * dz < 1e-6 then
		return 0
	end
	local r = math.deg(math.atan2(-dz, dx)) % 360
	return math.floor(r * 10 + 0.5) / 10
end

-- Nearest point of any street centre line to (x, z).
local function nearestStreetPoint(city: any, x: number, z: number): (number, number)
	local best, bx, bz = math.huge, x, z
	for _, street in city.streets do
		local pts = street.pts
		for i = 1, #pts - 1 do
			local ax, az, cx, cz = pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2]
			local ex, ez = cx - ax, cz - az
			local len2 = ex * ex + ez * ez
			local t = if len2 > 0 then math.clamp(((x - ax) * ex + (z - az) * ez) / len2, 0, 1) else 0
			local px, pz = ax + ex * t, az + ez * t
			local d = (px - x) ^ 2 + (pz - z) ^ 2
			if d < best then
				best, bx, bz = d, px, pz
			end
		end
	end
	return bx, bz
end

local function round1(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end

-- Everything a lamp must keep clear of, built once per `place` call.
-- the closest a lamp stands to a channel's or the pond's edge
TownLamps.WATER_MARGIN = 5

local function makeChecker(city: any)
	local points: { { number } } = {} -- { x, z, min distance }
	for _, spot in Town.allNpcSpots() do
		table.insert(points, { spot.x, spot.z, 5 })
	end
	for _, sign in TownSigns.list() do
		table.insert(points, { sign.x, sign.z, 4 })
	end
	for _, w in city.wells do
		table.insert(points, { w[1], w[2], 5 })
	end
	-- miasto R10: the fillers' patches in the gardens
	local fillers: { any } = city.fillers or {}
	for _, f in fillers do
		table.insert(points, { f.x, f.z, 8 })
	end
	-- miasto R11: the greens (each hedge module), the quay sets' parts and the stairs and guard posts at the wall
	local greens: { any } = city.greens or {}
	for _, g in greens do
		for _, spot in Greens.spots(g) do
			table.insert(points, { spot[1], spot[2], (Greens.R[g.kind] or 4) + 1.5 })
		end
	end
	local quays: { any } = city.quays or {}
	for _, q in quays do
		for _, part in q.parts do
			local x, z = Quays.point(q, part.x, math.max(part.z, 0))
			table.insert(points, { x, z, 7.5 })
		end
	end
	local sites: { any } = city.wallStairs or {}
	for _, site in sites do
		local spec = Structures.WALL_SITE[site.kind]
		local r = math.rad(site.rot)
		for _, along in { -spec.half * 0.6, 0, spec.half * 0.6 } do
			local inward = Structures.WALL_THICK / 2 + spec.face
			table.insert(points, {
				site.x + math.cos(r) * along + math.sin(r) * inward,
				site.z - math.sin(r) * along + math.cos(r) * inward,
				spec.half * 0.45 + 4,
			})
		end
	end
	-- miasto R13: the street furniture (Logic/TownFurniture keeps it LAMP_KEEP past its radius off the lamps, so they stay put)
	for _, f in city.furniture or {} do
		local spec = Furniture.KINDS[f.kind]
		if spec then
			table.insert(points, { f.x, f.z, spec.r + 1 })
		end
	end
	table.insert(points, { city.fountain[1], city.fountain[2], 13 })
	-- 2026-12-16: the Rynek's furniture (planters, benches, the cart)
	for _, p in city.plaza or {} do
		table.insert(points, { p.x, p.z, if p.kind == "Cart" then 8 else 4.5 })
	end
	table.insert(points, { city.spawn.x, city.spawn.z, 6 })
	for _, lot in city.lots do
		local dx, dz = TownGeom.door(lot.x, lot.z, lot.d, lot.rot)
		table.insert(points, { dx, dz, 4.5 })
	end
	for _, sp in city.specials do
		if sp.kind ~= "arena" then
			local dx, dz = TownGeom.door(sp.x, sp.z, sp.d, sp.rot)
			table.insert(points, { dx, dz, 5 })
		end
	end
	for _, g in city.gates do
		table.insert(points, { g.x, g.z, 9 })
		table.insert(points, { g.arrive[1], g.arrive[2], 5 })
	end
	-- the Halls of Fame (another session owns their statues): the boards and plinths with a wide berth
	local fame: any = Town.fame
	for _, hall in { fame, fame.arena, fame.tourney } do
		if hall then
			table.insert(points, { hall.board.x, hall.board.z, 11 })
			for _, p in hall.plinths do
				table.insert(points, { p.x, p.z, 7 })
			end
		end
	end
	-- the escort routes through the city (Dobiesław's frostSign walk): every waypoint stays free (tests/companion.spec)
	for _, q in Quests.Main.byId :: any do
		local c = q.companion
		if c and c.map == "city" and c.mode == "lead" then
			for _, obj in q.objectives do
				if obj.type == "escort" then
					for _, v in obj.via or {} do
						table.insert(points, { v.x, v.z, 6 })
					end
					if obj.x and obj.z then
						table.insert(points, { obj.x, obj.z, 6 })
					end
				end
			end
		end
	end
	local a = city.arena
	local arenaHalf = a.half + a.stands + 5
	-- `tight`: the fallback for streets lined by house fronts: the lamp may stand on the edge of the road itself
	-- (up to 1.2 studs in from its side) and 0.8 studs from a wall
	return function(x: number, z: number, tight: boolean?): boolean
		if not TownTerrain.isOpen(x, z, if tight then 0.8 else 1.5) then
			return false
		end
		if math.abs(x - a.x) < arenaHalf and math.abs(z - a.z) < arenaHalf then
			return false
		end
		-- the whole Blender buildings (Town/models): their terraces and stair feet reach a few studs past the core rects
		-- (2026-12-16 Studio: the tavern's door pair stood in its terrace); the tight fallback keeps 1 stud off the core
		if TownModels.inCore(x, z, if tight then 1 else TownLamps.MODEL_MARGIN) then
			return false
		end
		if TownModels.inEntrance(x, z, TownLamps.ENTRANCE_MARGIN) then
			return false
		end
		for _, g in city.gates do
			local gx, gz = g.arrive[1] - g.x, g.arrive[2] - g.z
			local len = math.sqrt(gx * gx + gz * gz)
			local ex, ez = g.arrive[1] + gx / len * 8, g.arrive[2] + gz / len * 8
			if TownGeom.segDist(g.x, g.z, ex, ez, x, z) < TownLamps.GATE_THROAT then
				return false
			end
		end
		for _, b in city.bridges do
			local fx, fz = TownGeom.front(b.rot)
			local rx, rz = -fz, fx
			for _, e in { -1, 1 } do
				local ex, ez = b.x + fx * e * b.len / 2, b.z + fz * e * b.len / 2
				local hw = b.w / 2
				if
					TownGeom.segDist(ex - rx * hw, ez - rz * hw, ex + rx * hw, ez + rz * hw, x, z)
					< TownLamps.BRIDGE_END
				then
					return false
				end
			end
		end
		for _, sq in city.squares do
			if TownGeom.inPoly(sq.poly, x, z) and TownGeom.edgeDist(sq.poly, x, z) > TownLamps.SQUARE_EDGE then
				return false
			end
		end
		for _, p in points do
			if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < p[3] * p[3] then
				return false
			end
		end
		for _, street in city.streets do
			if TownGeom.lineDist(street.pts, x, z) < street.w / 2 + (if tight then -1.2 else 0.8) then
				return false
			end
		end
		for _, ramp in city.terrain.ramps do
			local pts = {}
			for _, p in ramp.pts do
				table.insert(pts, { p[1], p[2] })
			end
			if TownGeom.lineDist(pts, x, z) < ramp.w / 2 + 1.5 then
				return false
			end
		end
		for _, w in city.retaining do
			local d = TownGeom.segDist(w.a[1], w.a[2], w.b[1], w.b[2], x, z)
			if d < 2.5 then
				return false
			end
		end
		-- R06 (plan B): off the quays' edge (the drawn voxels of the bank fall off under a post closer than this)
		if (TownTerrain.water(x, z)) < TownLamps.WATER_MARGIN then
			return false
		end
		for _, b in city.bridges do
			local poly = TownGeom.rect(b.x, b.z, b.w, b.len, b.rot)
			if TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) < 1 then
				return false
			end
		end
		for _, st in city.stalls do
			local poly = TownGeom.rect(st.x, st.z, 10, 5, st.rot)
			if TownGeom.edgeDist(poly, x, z) < 2.5 then
				return false
			end
		end
		-- R06 follow-up: the market props round the stalls (Logic/TownGen/Props.marketProp)
		for _, m in city.market or {} do
			local poly = TownGeom.rect(m.x, m.z, m.w, m.d, m.rot)
			if TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) < 2 then
				return false
			end
		end
		return true
	end
end

-- 2026-12-22 (R15 audit): where a ramp lantern of the plan (at a ramp's end, beside it) stands: off every street but
-- the ramp's own, slid up its ramp by 2 studs at a time (up to 10) when it stood in one (l001 at the Royal Ramp's foot
-- stood in the Herbalists' Lane); nil when no spot is free.
function TownLamps.rampLanternSpot(city: any, x: number, z: number): (number?, number?)
	local ramp, best = nil, math.huge
	for _, r in city.terrain.ramps do
		local pts = {}
		for _, p in r.pts do
			table.insert(pts, { p[1], p[2] })
		end
		local d = TownGeom.lineDist(pts, x, z)
		if d < best then
			ramp, best = r, d
		end
	end
	if not ramp then
		return x, z
	end
	local a, b = ramp.pts[1], ramp.pts[#ramp.pts]
	local mx, mz = (a[1] + b[1]) / 2, (a[2] + b[2]) / 2
	-- up the ramp: from its end nearer the lantern toward the other
	local da = (x - a[1]) ^ 2 + (z - a[2]) ^ 2
	local db = (x - b[1]) ^ 2 + (z - b[2]) ^ 2
	local from, to = if da <= db then a else b, if da <= db then b else a
	local ux, uz = to[1] - from[1], to[2] - from[2]
	local len = math.sqrt(ux * ux + uz * uz)
	ux, uz = ux / len, uz / len
	local function inStreet(px: number, pz: number): boolean
		for _, street in city.streets do
			local own = TownGeom.lineDist(street.pts, mx, mz) < street.w / 2
			if not own and TownGeom.lineDist(street.pts, px, pz) < street.w / 2 + 0.8 then
				return true
			end
		end
		return false
	end
	for s = 0, 10, 2 do
		local px, pz = x + ux * s, z + uz * s
		if not inStreet(px, pz) then
			return round1(px), round1(pz)
		end
	end
	return nil, nil
end

function TownLamps.place(city: any): { Lamp }
	local free = makeChecker(city)
	local lamps: { Lamp } = {}
	-- the squares with their lamp caps (TownLamps.squareCap)
	local squares = {}
	for _, sq in city.squares do
		local area = 0
		local poly = sq.poly
		for i = 1, #poly do
			local a, b = poly[i], poly[i % #poly + 1]
			area += a[1] * b[2] - b[1] * a[2]
		end
		table.insert(squares, { poly = poly, cap = TownLamps.squareCap(math.abs(area) / 2) })
	end
	local function onSquare(poly: { Vec2 }, x: number, z: number): boolean
		return TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) <= TownLamps.SQUARE_EDGE
	end
	local function spaced(x: number, z: number, gap: number): boolean
		if TownLamps.nearest(lamps, x, z) < gap then
			return false
		end
		for _, sq in squares do
			if onSquare(sq.poly, x, z) then
				local n = 0
				for _, l in lamps do
					if onSquare(sq.poly, l.x, l.z) then
						n += 1
					end
				end
				if n >= sq.cap then
					return false
				end
			end
		end
		return true
	end
	local function add(x: number, z: number, kind: "post" | "rampLantern", rot: number)
		table.insert(lamps, { id = "", kind = kind, x = round1(x), z = round1(z), rot = rot })
	end
	-- Tries (x, z), then shifts along (ux, uz) by up to `reach` studs; the arm points to (tx, tz) or the street.
	local function try(
		x: number,
		z: number,
		ux: number,
		uz: number,
		reach: number,
		gap: number,
		tx: number?,
		tz: number?,
		tight: boolean?
	): boolean
		for _, s in { 0, 2, -2, 4, -4, 6, -6, 8, -8, 10, -10 } do
			if math.abs(s) <= reach then
				local px, pz = x + ux * s, z + uz * s
				if free(px, pz, tight) and spaced(px, pz, gap) then
					local ax, az = tx, tz
					if ax == nil or az == nil then
						ax, az = nearestStreetPoint(city, px, pz)
					end
					add(px, pz, "post", aim(px, pz, ax :: number, az :: number))
					return true
				end
			end
		end
		return false
	end

	-- 1. the ramp lanterns of the plan stay as they were (low lanterns at the ends of the ramps), off the streets
	for _, l in city.lamps do
		if l.kind == "rampLantern" then
			local x, z = TownLamps.rampLanternSpot(city, l.x, l.z)
			if x and z then
				table.insert(lamps, { id = "", kind = "rampLantern", x = x, z = z, rot = l.rot or 0 })
			end
		end
	end
	-- 2. gates: a lamp on each side of the way in, a little inside the wall
	for _, g in city.gates do
		local ux, uz = g.arrive[1] - g.x, g.arrive[2] - g.z
		local len = math.sqrt(ux * ux + uz * uz)
		ux, uz = ux / len, uz / len
		for _, side in { -1, 1 } do
			for _, off in { 11, 13, 15 } do
				local x, z = g.x + ux * 12 - uz * side * off, g.z + uz * 12 + ux * side * off
				if try(x, z, ux, uz, 6, TownLamps.MIN_GAP, g.arrive[1], g.arrive[2]) then
					break
				end
			end
		end
	end
	-- 3. entrances of the special buildings (temple, keep, town hall, guild, tavern...): one lamp each side
	for _, sp in city.specials do
		if sp.kind ~= "arena" then
			local fx, fz = TownGeom.front(sp.rot)
			local dx, dz = TownGeom.door(sp.x, sp.z, sp.d, sp.rot)
			for _, side in { -1, 1 } do
				for _, off in { 6, 8, 10 } do
					local x, z = dx + fx * 3 - fz * side * off, dz + fz * 3 + fx * side * off
					if try(x, z, fx, fz, 2, TownLamps.MIN_GAP, dx + fx * 6, dz + fz * 6) then
						break
					end
				end
			end
		end
	end
	-- 4. (2026-12-16: none at the bridges' ends any more, the Blender bridges carry their own lamps there)
	-- 5. the stall rows (R06 follow-up: the herringbone rows of the Isle run north-south, a row = the stalls of one x
	-- or one z, turned alike): a lamp on the row's line in every gap wider than 14 studs (the cross passages), none at the row ends
	-- (the aisles and the bridge way stay clear)
	for _, st in city.stalls do
		local best: any, bestGap = nil, math.huge
		for _, other in city.stalls do
			local sameX, sameZ = math.abs(other.x - st.x) < 1, math.abs(other.z - st.z) < 1
			local gap = if other.rot ~= st.rot
				then -1
				elseif sameX then other.z - st.z
				elseif sameZ then other.x - st.x
				else -1
			if gap > 0 and gap < bestGap then
				best, bestGap = other, gap
			end
		end
		if best and bestGap > 14 and bestGap < 30 then
			local fx, fz = TownGeom.front(st.rot)
			local mx, mz = (st.x + best.x) / 2, (st.z + best.z) / 2
			try(mx, mz, fx, fz, 2, TownLamps.MIN_GAP, mx + fx * 6, mz + fz * 6)
		end
	end
	-- 6. corners of the squares without a street across them (the market), 3 studs in toward the middle; a square a
	-- street crosses gets its lamps on its edge from the street passes below (2026-12-16: Plac Katedralny had 8)
	for _, sq in city.squares do
		local crossed = false
		for _, street in city.streets do
			for _, p in street.pts do
				if TownGeom.inPoly(sq.poly, p[1], p[2]) and TownGeom.edgeDist(sq.poly, p[1], p[2]) > 2 then
					crossed = true
				end
			end
			local pts = street.pts
			for i = 1, #pts - 1 do
				local mx, mz = (pts[i][1] + pts[i + 1][1]) / 2, (pts[i][2] + pts[i + 1][2]) / 2
				if TownGeom.inPoly(sq.poly, mx, mz) and TownGeom.edgeDist(sq.poly, mx, mz) > 2 then
					crossed = true
				end
			end
		end
		if crossed then
			continue
		end
		local cx, cz = 0, 0
		for _, v in sq.poly do
			cx += v[1] / #sq.poly
			cz += v[2] / #sq.poly
		end
		for _, v in sq.poly do
			local dx, dz = cx - v[1], cz - v[2]
			local len = math.sqrt(dx * dx + dz * dz)
			if len > 8 then
				try(v[1] + dx / len * 3, v[2] + dz / len * 3, dx / len, dz / len, 2, 14, cx, cz)
			end
		end
	end
	-- 7. along the streets: every SPACING studs, alternating sides, the arm over the road
	for _, street in city.streets do
		local pts = street.pts
		local side = 1
		local carry = TownLamps.SPACING / 2
		for i = 1, #pts - 1 do
			local ax, az, bx, bz = pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2]
			local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
			local ux, uz = (bx - ax) / len, (bz - az) / len
			local k = carry
			while k < len do
				local px, pz = ax + ux * k, az + uz * k
				if TownLamps.nearest(lamps, px, pz) > TownLamps.SPACING / 2 then
					local off = street.w / 2 + 1.5
					local placed = false
					for _, s in { side, -side } do
						for _, extra in { 0, 1.5, 3 } do
							local x, z = px - uz * s * (off + extra), pz + ux * s * (off + extra)
							if try(x, z, ux, uz, 6, TownLamps.MIN_GAP, px, pz) then
								placed = true
								break
							end
						end
						if placed then
							break
						end
					end
				end
				side = -side
				k += TownLamps.SPACING
			end
			carry = k - len
		end
	end
	-- 8. fill: wherever a street point is still dark, the nearest free spot beside the road
	for _ = 1, 3 do
		for _, p in TownLamps.samples(city) do
			if TownLamps.nearest(lamps, p[1], p[2]) > TownLamps.COVER - 1 then
				local done = false
				for _, street in city.streets do
					if done then
						break
					end
					if TownGeom.lineDist(street.pts, p[1], p[2]) < 0.5 then
						-- the direction of the street here: from the nearest segment
						local pts = street.pts
						for i = 1, #pts - 1 do
							local d = TownGeom.segDist(pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2], p[1], p[2])
							if d < 0.5 then
								local ux, uz = pts[i + 1][1] - pts[i][1], pts[i + 1][2] - pts[i][2]
								local len = math.sqrt(ux * ux + uz * uz)
								ux, uz = ux / len, uz / len
								for _, extra in { 1.5, 3, 5, 8, -0.4, -1 } do
									for _, s in { 1, -1 } do
										local off = street.w / 2 + extra
										local x, z = p[1] - uz * s * off, p[2] + ux * s * off
										if try(x, z, ux, uz, 10, 8, p[1], p[2], extra < 0) then
											done = true
											break
										end
									end
									if done then
										break
									end
								end
								break
							end
						end
					end
				end
			end
		end
	end
	for i, l in lamps do
		l.id = string.format("l%03d", i)
	end
	return lamps
end

return TownLamps
