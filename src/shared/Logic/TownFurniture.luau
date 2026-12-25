--!strict
-- miasto R13 (2026-12-22, art/zespol/miasto/meble-ulic v3, owner 100/100): where the street furniture stands, by rule
-- like the street lamps (Logic/TownLamps). `tools/town_furniture.luau` runs `place` on the finished plan and writes
-- Data/Town/furniture.luau, so the game only reads data (Logic/TownGen/Furniture builds it). In this order:
--   signpost:     on a corner of a crossing of streets near a gate or a square (the nearest first, SIGNPOSTS at most),
--   well:         near the middle of a square that has no well, fountain or monument of its own,
--   trough:       inside each gate near its arrival point and before the stable,
--   postercolumn: on the Rynek's edges and the paved squares round the Cloth Hall and the cathedral,
--   peddlercart:  on the edge of the Rynek and of the Cloth Hall's square (the markets),
--   bench:        back to a square's edge, facing in, a few per square,
--   rainbarrels:  back to a house's side wall where there is a gap, front to the lane, near a street.
-- Every piece stands on open ground (TownTerrain.isOpen: off the houses, specials, stalls, market props, the plaza's
-- furniture and the Blender buildings), off the streets' roadway, the ramps, retaining walls, bridges, water, gardens,
-- the paved walks and market ways, a gate's passage, the doors, the NPCs, the signs, the wells, the escort route, the
-- fillers, greens, quays and wall stairs, the Halls of Fame, and LAMP_KEEP past its radius off every street lamp (so
-- tools/town_lamps.luau, which keeps the lamps off the furniture, leaves them where they are); on level ground. Pure.

local Furniture = require("./TownGen/Furniture")
local Greens = require("./TownGen/Greens")
local Quays = require("./TownGen/Quays")
local Quests = require("../Data/Quests")
local Structures = require("./TownGen/Structures")
local Town = require("../Data/Town")
local TownGeom = require("./TownGeom")
local TownModels = require("./TownModels")
local TownSigns = require("./TownSigns")
local TownTerrain = require("./TownTerrain")

type Vec2 = { number }
export type Piece = { id: string, kind: string, x: number, z: number, rot: number }

local TownFurniture = {}

TownFurniture.LAMP_KEEP = 1.5 -- past a piece's radius, off a street lamp (TownLamps keeps its lamps radius + 1 off)
TownFurniture.SLOPE = 1.0 -- the most the ground varies under a piece
TownFurniture.GAP = 3 -- between two pieces' radii
TownFurniture.SIGNPOSTS = 12
TownFurniture.SIGN_NEAR = 110 -- a crossing at most this far from a gate's arrival point or a square
TownFurniture.SIGN_APART = 45
TownFurniture.WELLS = 5
TownFurniture.WELL_APART = 90
TownFurniture.BENCHES = 12
TownFurniture.BARRELS = 12
TownFurniture.BARREL_APART = 40
-- the squares of the Halls of Fame and the Isle's market keep their own furniture
TownFurniture.NO_SQUARE = table.freeze({ placCzempionow = true, targ = true }) :: { [string]: boolean }
-- the squares that get poster columns (a column at most on each) and the markets' carts
TownFurniture.POSTERS =
	table.freeze({ "rynek", "rynek", "placSukienniczy", "placKatedralny", "cyplSukienniczy" }) :: { string }
TownFurniture.CARTS = table.freeze({ "rynek", "placSukienniczy" }) :: { string }

-- miasto R26 (2026-12-24, the critic's review: "bare squares and lawns between strong buildings"): the big scenes stand
-- at these spots of their own (the rules below keep the rest off them): the inn's garden, the herald's stage by the town
-- hall, the merchant's wagon and the fruit stall on the Rynek; the Great Forge's yard and ore heap at its stairs; the
-- ticket booth on the arena's forecourt; the archery range north of the Hunters' Lodge.
TownFurniture.SCENES = table.freeze({
	{ "innGarden", 224, 113, 0 } :: { any },
	{ "herald", 250, -19, 90 },
	{ "wagon", 138, 112, 0 },
	{ "fruitStall", 112, 77, 270 },
	-- miasto R28: the minstrel and the flower shop north-west of the Founder's Monument, the cider cart by the inn, all
	-- facing it (2026-12-25: between the ways of the roundabout)
	{ "bard", 175, 6, 180 },
	{ "flowerShop", 156, -14, 180 },
	{ "ciderWagon", 210, 94, 90 },
	-- miasto R31: the puppets by the minstrel, the old linden by the flower shop, the baker by the way from the bridge (nothing
	-- before its stairs or on the line from the Rynek's corners); the fishers' corner on the quay by the
	-- Merchants' Bridge; the stall and the walls of shields before the arena
	-- (2026-12-25, the owner: the puppets stood on the way up to Captain Aldric; no scene may stand before a model's
	-- entrance, tests/townfurniture)
	{ "oldLinden", 138, -26, 0 },
	{ "puppetBooth", 125, 72, 0 },
	{ "baker", 122, 31, 180 },
	{ "quayMarket", 110, -12, 270 },
	{ "arenaStall", 232, -124, 180 },
	{ "arenaShields", 206, -124, 180 },
	{ "arenaShields", 296, -124, 180 },
	{ "forgeYard", -190, -345, 180 },
	{ "oreYard", -250, -350, 180 },
	{ "ticketBooth", 288, -92, 90 },
	{ "archeryRange", 298, 174, 90 },
	-- R32: a tree with its bench on the hunters' bare lawn, off the line from the street to the Lodge's gate
	{ "oldLinden", 293, 221, 90 },
	-- R34 (the critic: "the Inn's street has no inn"): the inn's second garden on Karczemna's bare side
	{ "innGarden", 333, 137, 270 },
	-- R35 (the critic: "few goods on Kupiecka"): a flower shop on its bare south side
	{ "flowerShop", 322, 73, 0 },
}) :: { any }

local function round1(v: number): number
	return math.floor(v * 10 + 0.5) / 10
end

-- rot (degrees, multiple of 5) whose local -Z points along (fx, fz)
local function rotFor(fx: number, fz: number): number
	return (math.floor(math.deg(math.atan2(-fx, -fz)) / 5 + 0.5) * 5) % 360
end

local function centroid(poly: { Vec2 }): (number, number)
	local x, z = 0, 0
	for _, p in poly do
		x += p[1]
		z += p[2]
	end
	return x / #poly, z / #poly
end

-- the world points of a piece's footprint (corners, edge middles, middle)
local function samples(kind: string, x: number, z: number, rot: number): { Vec2 }
	local b = Furniture.KINDS[kind].box
	local r = math.rad(rot)
	local c, s = math.cos(r), math.sin(r)
	local out: { Vec2 } = {}
	for _, lx in { b[1], (b[1] + b[2]) / 2, b[2] } do
		for _, lz in { b[3], (b[3] + b[4]) / 2, b[4] } do
			-- local (lx, lz) turned by rot (Roblox: +X -> (cos, -sin), +Z -> (sin, cos))
			table.insert(out, { x + lx * c + lz * s, z - lx * s + lz * c })
		end
	end
	return out
end
TownFurniture.samples = samples

-- The checker of a spot for a piece (the city's fixed things; the placed pieces are checked by `place`).
function TownFurniture.checker(city: any): (kind: string, x: number, z: number, rot: number) -> boolean
	local points: { { number } } = {} -- { x, z, min distance past the piece's radius }
	local function add(x: number, z: number, d: number)
		table.insert(points, { x, z, d })
	end
	for _, spot in Town.allNpcSpots() do
		add(spot.x, spot.z, 4)
	end
	for _, sign in TownSigns.list() do
		add(sign.x, sign.z, 3)
	end
	for _, w in city.wells do
		add(w[1], w[2], 5)
	end
	add(city.fountain[1], city.fountain[2], 12)
	add(city.spawn.x, city.spawn.z, 5)
	for _, lamp in city.lamps do
		-- miasto R19: a ramp's lantern is the fire on its balustrade's post, no pole of its own
		add(lamp.x, lamp.z, if lamp.kind == "rampLantern" then 0 else TownFurniture.LAMP_KEEP)
	end
	for _, f in city.fillers or {} do
		add(f.x, f.z, 8)
	end
	for _, g in city.greens or {} do
		for _, spot in Greens.spots(g) do
			add(spot[1], spot[2], (Greens.R[g.kind] or 4) + 1)
		end
	end
	for _, q in city.quays or {} do
		for _, part in q.parts do
			local x, z = Quays.point(q, part.x, math.max(part.z, 0))
			add(x, z, 7.5)
		end
	end
	for _, site in city.wallStairs or {} do
		local spec = Structures.WALL_SITE[site.kind]
		local r = math.rad(site.rot)
		for _, along in { -spec.half * 0.6, 0, spec.half * 0.6 } do
			local inward = Structures.WALL_THICK / 2 + spec.face
			add(
				site.x + math.cos(r) * along + math.sin(r) * inward,
				site.z - math.sin(r) * along + math.cos(r) * inward,
				spec.half * 0.45 + 3
			)
		end
	end
	for _, lot in city.lots do
		local dx, dz = TownGeom.door(lot.x, lot.z, lot.d, lot.rot)
		add(dx, dz, 3)
	end
	for _, sp in city.specials do
		if sp.kind ~= "arena" then
			local dx, dz = TownGeom.door(sp.x, sp.z, sp.d, sp.rot)
			add(dx, dz, 4)
		end
	end
	local fame: any = Town.fame
	for _, hall in { fame, fame.arena, fame.tourney } do
		if hall then
			add(hall.board.x, hall.board.z, 10)
			for _, p in hall.plinths do
				add(p.x, p.z, 6)
			end
		end
	end
	for _, q in Quests.Main.byId :: any do
		local c = q.companion
		if c and c.map == "city" and c.mode == "lead" then
			for _, obj in q.objectives do
				if obj.type == "escort" then
					for _, v in obj.via or {} do
						add(v.x, v.z, 5)
					end
					if obj.x and obj.z then
						add(obj.x, obj.z, 5)
					end
				end
			end
		end
	end
	local a = city.arena
	local arenaHalf = a.half + a.stands + 5
	-- whether a footprint point is on free, dry, unpaved-by-way ground
	local function freeAt(x: number, z: number): boolean
		if not TownTerrain.isOpen(x, z, 0.4) then
			return false
		end
		if math.abs(x - a.x) < arenaHalf and math.abs(z - a.z) < arenaHalf then
			return false
		end
		if TownModels.inCore(x, z, 1) or TownModels.inEntrance(x, z, 1) then
			return false
		end
		for _, street in city.streets do
			if TownGeom.lineDist(street.pts, x, z) < street.w / 2 + 0.4 then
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
			if TownGeom.segDist(w.a[1], w.a[2], w.b[1], w.b[2], x, z) < 2 then
				return false
			end
		end
		if (TownTerrain.water(x, z)) < 2 then
			return false
		end
		for _, b in city.bridges do
			local poly = TownGeom.rect(b.x, b.z, b.w + 4, b.len + 12, b.rot)
			if TownGeom.inPoly(poly, x, z) then
				return false
			end
		end
		for _, g in city.gardens do
			if TownGeom.inPoly(g.poly, x, z) then
				return false
			end
		end
		if TownGeom.inPoly(city.cemetery, x, z) or TownGeom.edgeDist(city.cemetery, x, z) < 1.5 then
			return false -- miasto R20: the graveyard and its wall
		end
		for _, v in city.paving or {} do
			if v.pts and TownGeom.lineDist(v.pts, x, z) < v.w / 2 + 0.4 then
				return false
			end
		end
		for _, way in city.marketWays do
			if TownGeom.segDist(way.a[1], way.a[2], way.b[1], way.b[2], x, z) < way.w / 2 + 0.4 then
				return false
			end
		end
		for _, g in city.gates do
			local gx, gz = g.arrive[1] - g.x, g.arrive[2] - g.z
			local len = math.sqrt(gx * gx + gz * gz)
			local ex, ez = g.arrive[1] + gx / len * 6, g.arrive[2] + gz / len * 6
			if TownGeom.segDist(g.x, g.z, ex, ez, x, z) < 10 then
				return false
			end
		end
		return true
	end
	return function(kind: string, x: number, z: number, rot: number): boolean
		local spec = Furniture.KINDS[kind]
		for _, p in points do
			local d = spec.r + p[3]
			if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < d * d then
				return false
			end
		end
		local lo, hi = math.huge, -math.huge
		for _, s in samples(kind, x, z, rot) do
			if not freeAt(s[1], s[2]) then
				return false
			end
			local h = TownTerrain.heightAt(s[1], s[2])
			lo, hi = math.min(lo, h), math.max(hi, h)
		end
		return hi - lo <= TownFurniture.SLOPE
	end
end

-- The crossings of the streets (a street's point on another street, or a point two streets share), de-duplicated,
-- with the widest street there. Only real streets (not the short walks to a building's door).
function TownFurniture.crossings(city: any): { { number } }
	local out: { { number } } = {}
	local function real(st: any): boolean
		return st.kind ~= "alley" or #st.pts > 2
	end
	for i, a in city.streets do
		if not real(a) then
			continue
		end
		for _, p in a.pts do
			local width = a.w
			local meets = 0
			for j, b in city.streets do
				if j ~= i and real(b) and TownGeom.lineDist(b.pts, p[1], p[2]) < 1.5 then
					meets += 1
					width = math.max(width, b.w)
				end
			end
			if meets > 0 then
				local dup = false
				for _, c in out do
					if (c[1] - p[1]) ^ 2 + (c[2] - p[2]) ^ 2 < 100 then
						dup = true
						c[3] = math.max(c[3], width)
					end
				end
				if not dup then
					table.insert(out, { p[1], p[2], width })
				end
			end
		end
	end
	return out
end

function TownFurniture.place(city: any): { Piece }
	local fits = TownFurniture.checker(city)
	local placed: { Piece } = {}
	local function clear(kind: string, x: number, z: number, apart: number?): boolean
		local r = Furniture.KINDS[kind].r
		for _, p in placed do
			local d = math.sqrt((x - p.x) ^ 2 + (z - p.z) ^ 2)
			if d < r + Furniture.KINDS[p.kind].r + TownFurniture.GAP or (apart and p.kind == kind and d < apart) then
				return false
			end
		end
		return true
	end
	local function put(kind: string, x: number, z: number, rot: number)
		table.insert(placed, { id = "", kind = kind, x = round1(x), z = round1(z), rot = rot })
	end
	for _, scene in TownFurniture.SCENES do
		put(scene[1], scene[2], scene[3], scene[4])
	end
	-- the front to the nearest point of a street (or the given point)
	local function nearestStreet(x: number, z: number): (number, number)
		local best, bx, bz = math.huge, x, z - 1
		for _, st in city.streets do
			for i = 1, #st.pts - 1 do
				local ax, az, cx, cz = st.pts[i][1], st.pts[i][2], st.pts[i + 1][1], st.pts[i + 1][2]
				local d, t = TownGeom.segDist(ax, az, cx, cz, x, z)
				if d < best then
					best, bx, bz = d, ax + (cx - ax) * t, az + (cz - az) * t
				end
			end
		end
		return bx, bz
	end
	local squares: { [string]: any } = {}
	for _, sq in city.squares do
		squares[sq.id] = sq
	end

	-- 1. signposts: the crossings near a gate's arrival point or a square, the nearest first
	local crossings = {}
	for _, c in TownFurniture.crossings(city) do
		local near = math.huge
		for _, g in city.gates do
			near = math.min(near, math.sqrt((c[1] - g.arrive[1]) ^ 2 + (c[2] - g.arrive[2]) ^ 2))
		end
		for _, sq in city.squares do
			local d = if TownGeom.inPoly(sq.poly, c[1], c[2]) then 0 else TownGeom.edgeDist(sq.poly, c[1], c[2])
			near = math.min(near, d)
		end
		if near <= TownFurniture.SIGN_NEAR then
			table.insert(crossings, { c[1], c[2], c[3], near })
		end
	end
	table.sort(crossings, function(p, q)
		if p[4] ~= q[4] then
			return p[4] < q[4]
		end
		return p[1] < q[1]
	end)
	local signs = 0
	for _, c in crossings do
		if signs >= TownFurniture.SIGNPOSTS then
			break
		end
		local done = false
		for d = c[3] / 2 + 2, c[3] / 2 + 9 do
			for k = 0, 23 do
				local ang = math.rad(k * 15 + 7.5)
				local x, z = c[1] + math.cos(ang) * d, c[2] + math.sin(ang) * d
				local rot = rotFor(c[1] - x, c[2] - z)
				if clear("signpost", x, z, TownFurniture.SIGN_APART) and fits("signpost", x, z, rot) then
					put("signpost", x, z, rot)
					signs += 1
					done = true
					break
				end
			end
			if done then
				break
			end
		end
	end

	-- a grid of a square's spots, nearest its middle first (or its edge first with `edge`)
	local function squareSpots(sq: any, step: number): { { number } }
		local x0, z0, x1, z1 = math.huge, math.huge, -math.huge, -math.huge
		for _, p in sq.poly do
			x0, z0, x1, z1 = math.min(x0, p[1]), math.min(z0, p[2]), math.max(x1, p[1]), math.max(z1, p[2])
		end
		local cx, cz = centroid(sq.poly)
		local out = {}
		local x = math.floor(x0 / step) * step
		while x <= x1 do
			local z = math.floor(z0 / step) * step
			while z <= z1 do
				if TownGeom.inPoly(sq.poly, x, z) then
					table.insert(
						out,
						{ x, z, math.sqrt((x - cx) ^ 2 + (z - cz) ^ 2), TownGeom.edgeDist(sq.poly, x, z) }
					)
				end
				z += step
			end
			x += step
		end
		return out
	end
	local function byMiddle(list: { { number } })
		table.sort(list, function(p, q)
			if p[3] ~= q[3] then
				return p[3] < q[3]
			end
			return p[1] * 1000 + p[2] < q[1] * 1000 + q[2]
		end)
	end
	local function hasWell(sq: any): boolean
		local cx, cz = centroid(sq.poly)
		local function near(x: number, z: number): boolean
			return TownGeom.inPoly(sq.poly, x, z) or math.sqrt((x - cx) ^ 2 + (z - cz) ^ 2) < 45
		end
		for _, w in city.wells do
			if near(w[1], w[2]) then
				return true
			end
		end
		for _, m in city.market or {} do
			if m.kind == "Well" and near(m.x, m.z) then
				return true
			end
		end
		return near(city.fountain[1], city.fountain[2])
	end

	-- 2. wells: in the middle of the squares without one, the biggest first
	local bySize = table.clone(city.squares)
	local function area(sq: any): number
		local a = 0
		for i, p in sq.poly do
			local q = sq.poly[i % #sq.poly + 1]
			a += p[1] * q[2] - q[1] * p[2]
		end
		return math.abs(a) / 2
	end
	table.sort(bySize, function(p, q)
		local ap, aq = area(p), area(q)
		if ap ~= aq then
			return ap > aq
		end
		return p.id < q.id
	end)
	local wells = 0
	for _, sq in bySize do
		if wells >= TownFurniture.WELLS or TownFurniture.NO_SQUARE[sq.id] or hasWell(sq) then
			continue
		end
		local spots = squareSpots(sq, 2)
		byMiddle(spots)
		for _, s in spots do
			local sx, sz = nearestStreet(s[1], s[2])
			local rot = rotFor(sx - s[1], sz - s[2])
			if clear("well", s[1], s[2], TownFurniture.WELL_APART) and fits("well", s[1], s[2], rot) then
				put("well", s[1], s[2], rot)
				wells += 1
				break
			end
		end
	end

	-- 3. troughs: inside each gate by its arrival point, and before the stable's way in
	local troughAt: { { number } } = {}
	for _, g in city.gates do
		table.insert(troughAt, { g.arrive[1], g.arrive[2], 10, 26 })
	end
	local stable = Town.model("stajnia")
	if stable then
		local ax, az = TownModels.arrive(stable :: any)
		table.insert(troughAt, { ax, az, 6, 20 })
	end
	for _, t in troughAt do
		local done = false
		for d = t[3], t[4], 2 do
			for k = 0, 23 do
				local ang = math.rad(k * 15)
				local x, z = t[1] + math.cos(ang) * d, t[2] + math.sin(ang) * d
				if not TownGeom.inPoly(city.wall, x, z) then
					continue
				end
				local sx, sz = nearestStreet(x, z)
				local rot = rotFor(sx - x, sz - z)
				if clear("trough", x, z, 40) and fits("trough", x, z, rot) then
					put("trough", x, z, rot)
					done = true
					break
				end
			end
			if done then
				break
			end
		end
	end

	-- the spots near a square's edge (EDGE_IN from it), its middle side first, facing in
	local function edgeSpots(sq: any, inset: number): { { number } }
		local cx, cz = centroid(sq.poly)
		local out = {}
		local n = #sq.poly
		for i, p in sq.poly do
			local q = sq.poly[i % n + 1]
			local len = math.sqrt((q[1] - p[1]) ^ 2 + (q[2] - p[2]) ^ 2)
			if len < 8 then
				continue
			end
			local ux, uz = (q[1] - p[1]) / len, (q[2] - p[2]) / len
			local nx, nz = -uz, ux
			local mx, mz = (p[1] + q[1]) / 2, (p[2] + q[2]) / 2
			if not TownGeom.inPoly(sq.poly, mx + nx * 2, mz + nz * 2) then
				nx, nz = -nx, -nz
			end
			local t = 4
			while t <= len - 4 do
				local x, z = p[1] + ux * t + nx * inset, p[2] + uz * t + nz * inset
				-- local -Z (front) into the square
				table.insert(
					out,
					{ x, z, math.abs(t - len / 2), rotFor(nx, nz), math.sqrt((x - cx) ^ 2 + (z - cz) ^ 2) }
				)
				t += 2
			end
		end
		byMiddle(out)
		return out
	end

	-- 4. poster columns and the peddlers' carts on the markets' squares
	type Row = { kind: string, squares: { string }, apart: number }
	local rows: { Row } = {
		{ kind = "postercolumn", squares = TownFurniture.POSTERS, apart = 34 },
		{ kind = "peddlercart", squares = TownFurniture.CARTS, apart = 60 },
	}
	for _, row in rows do
		local kind = row.kind
		for _, id in row.squares do
			local sq = squares[id]
			if not sq then
				continue
			end
			for _, s in edgeSpots(sq, Furniture.KINDS[kind].r + 1) do
				if clear(kind, s[1], s[2], row.apart) and fits(kind, s[1], s[2], s[4]) then
					put(kind, s[1], s[2], s[4])
					break
				end
			end
		end
	end

	-- 5. benches: back to a square's edge, facing in, two on a small square and three on a big one
	local benches = 0
	local order = {}
	for _, sq in city.squares do
		if not TownFurniture.NO_SQUARE[sq.id] then
			table.insert(order, sq)
		end
	end
	table.sort(order, function(p, q)
		return p.id < q.id
	end)
	for pass = 1, 3 do
		for _, sq in order do
			if benches >= TownFurniture.BENCHES then
				break
			end
			local x0, x1 = math.huge, -math.huge
			for _, p in sq.poly do
				x0, x1 = math.min(x0, p[1]), math.max(x1, p[1])
			end
			if pass == 3 and x1 - x0 < 60 then
				continue
			end
			local have = 0
			for _, p in placed do
				if p.kind == "bench" and TownGeom.inPoly(sq.poly, p.x, p.z) then
					have += 1
				end
			end
			if have >= pass then
				continue
			end
			for _, s in edgeSpots(sq, 1.6) do
				if clear("bench", s[1], s[2], 20) and fits("bench", s[1], s[2], s[4]) then
					put("bench", s[1], s[2], s[4])
					benches += 1
					break
				end
			end
		end
	end

	-- 6. rain barrels: back to a house's side wall, near a street
	local cands = {}
	for _, lot in city.lots do
		if lot.style == "patrician" then
			continue
		end
		local r = math.rad(lot.rot)
		local c, s = math.cos(r), math.sin(r)
		for _, side in { -1, 1 } do
			-- local x of the wall's outer face + the barrels' back (their +Z) against it
			local lx = side * (lot.w / 2 + 1.22 + 0.5)
			for _, lz in { -lot.d / 2 + 3, -lot.d / 2 + 6, 0 } do
				local x, z = lot.x + lx * c + lz * s, lot.z - lx * s + lz * c
				-- the barrels' front (local -Z) away from the wall: along the lot's local X, outwards
				local fx, fz = side * c, -side * s
				local sx, sz = nearestStreet(x, z)
				local d = math.sqrt((sx - x) ^ 2 + (sz - z) ^ 2)
				if d <= 16 then
					table.insert(cands, { x, z, d, rotFor(fx, fz) })
				end
			end
		end
	end
	byMiddle(cands)
	local barrels = 0
	for _, s in cands do
		if barrels >= TownFurniture.BARRELS then
			break
		end
		if clear("rainbarrels", s[1], s[2], TownFurniture.BARREL_APART) and fits("rainbarrels", s[1], s[2], s[4]) then
			put("rainbarrels", s[1], s[2], s[4])
			barrels += 1
		end
	end

	-- ids by kind and position (stable across runs)
	table.sort(placed, function(p, q)
		if p.kind ~= q.kind then
			return p.kind < q.kind
		end
		if p.x ~= q.x then
			return p.x < q.x
		end
		return p.z < q.z
	end)
	for i, p in placed do
		p.id = string.format("st%02d", i)
	end
	return placed
end

return TownFurniture
