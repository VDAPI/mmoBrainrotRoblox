--!strict
-- Starting city plan (S21): the generated data in Data/Town must stay buildable and walkable (the plan's only
-- check; docs/miasto/tools/render_top.py draws it).

local Props = require("../src/shared/Logic/TownGen/Props")
local Spring = require("../src/shared/Logic/TownGen/Spring")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownGen = require("../src/shared/Logic/TownGen")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownModels = require("../src/shared/Logic/TownModels")
local TownSigns = require("../src/shared/Logic/TownSigns")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local city = Town.city

type Vec2 = { number }
type Box = { id: string, poly: { Vec2 }, model: boolean? }

-- S124: footprint of the Hall of Fame board (its stone step) and of a plinth's lowest step
local FAME_BOARD_W, FAME_BOARD_D = 15, 2.4
-- miasto R21: the pavilion by the town hall, its floor's middle PAVILION_OFF before the board
local PAVILION_W, PAVILION_D, PAVILION_OFF = 18.6, 6.35, 1.43
local FAME_PLINTH = 4.4

-- Footprints of everything solid on the ground: houses, special buildings (the arena only by its stands, which
-- leave 12-stud entrances in the middle of the north and south sides), stalls, the fountain and wells.
local function footprints(): { Box }
	local out: { Box } = {}
	for _, lot in city.lots do
		table.insert(out, { id = lot.id, poly = TownGeom.rect(lot.x, lot.z, lot.w, lot.d, lot.rot) })
	end
	for _, s in city.specials do
		if s.kind == "arena" then
			local a = city.arena
			local h, o = a.half, a.half + a.stands
			local x, z = a.x, a.z
			for _, r in
				{
					{ x - o, z - o, x - h, z + o },
					{ x + h, z - o, x + o, z + o },
					{ x - h, z - o, x - 6, z - h },
					{ x + 6, z - o, x + h, z - h },
					{ x - h, z + h, x - 6, z + o },
					{ x + 6, z + h, x + h, z + o },
				}
			do
				table.insert(out, {
					id = "arenaStand",
					poly = { { r[1], r[2] }, { r[3], r[2] }, { r[3], r[4] }, { r[1], r[4] } },
				})
			end
		elseif Town.model(s.id) then
			-- 2026-12-16: a whole Blender building: its footprint rects (walked into: its own floors, Logic/TownModels)
			for i, poly in TownModels.corePolys(assert(Town.model(s.id))) do
				table.insert(out, { id = `{s.id}#{i}`, poly = poly, model = true })
			end
		else
			table.insert(out, { id = s.id, poly = TownGeom.rect(s.x, s.z, s.w, s.d, s.rot) })
		end
	end
	-- 2026-12-16 (miasto-R03): the whole Blender places with no special building of the plan (the war table, ...)
	for _, m in Town.models do
		if not Town.special(m.id) then
			for i, poly in TownModels.corePolys(m) do
				table.insert(out, { id = `{m.id}#{i}`, poly = poly, model = true })
			end
		end
	end
	for _, s in city.stalls do
		table.insert(out, { id = s.id, poly = TownGeom.rect(s.x, s.z, 10, 5, s.rot) })
	end
	-- R06 follow-up: the market props round the stalls (Logic/TownGen/Props.marketProp)
	for i, m in city.market do
		table.insert(out, { id = `market{i}{m.kind}`, poly = TownGeom.rect(m.x, m.z, m.w, m.d, m.rot) })
	end
	-- S124: the Hall of Fame (Data/Town/fame, Logic/TownGen/Props fameHall): the board with its step and the plinths
	local fame = Town.fame
	table.insert(out, {
		id = "fameBoard",
		poly = TownGeom.rect(fame.board.x, fame.board.z + PAVILION_OFF, PAVILION_W, PAVILION_D, fame.board.facing),
	})
	for i, p in fame.plinths do
		table.insert(out, { id = `famePlinth{i}`, poly = TownGeom.rect(p.x, p.z, FAME_PLINTH, FAME_PLINTH, p.facing) })
	end
	-- S128: the arena Hall of Fame (the same build)
	local arenaFame = fame.arena
	table.insert(out, {
		id = "arenaFameBoard",
		poly = TownGeom.rect(arenaFame.board.x, arenaFame.board.z, FAME_BOARD_W, FAME_BOARD_D, arenaFame.board.facing),
	})
	for i, p in arenaFame.plinths do
		table.insert(
			out,
			{ id = `arenaFamePlinth{i}`, poly = TownGeom.rect(p.x, p.z, FAME_PLINTH, FAME_PLINTH, p.facing) }
		)
	end
	-- S130: the Champions of Vaelthorn (the same build)
	local tourneyFame = fame.tourney
	table.insert(out, {
		id = "tourneyFameBoard",
		poly = TownGeom.rect(
			tourneyFame.board.x,
			tourneyFame.board.z,
			FAME_BOARD_W,
			FAME_BOARD_D,
			tourneyFame.board.facing
		),
	})
	for i, p in tourneyFame.plinths do
		table.insert(
			out,
			{ id = `tourneyFamePlinth{i}`, poly = TownGeom.rect(p.x, p.z, FAME_PLINTH, FAME_PLINTH, p.facing) }
		)
	end
	return out
end

-- Separating axis test for two convex quads shrunk by `inset` studs (touching edges are fine).
local function overlaps(a: { Vec2 }, b: { Vec2 }, inset: number): boolean
	for _, poly in { a, b } do
		for i = 1, #poly do
			local p, q = poly[i], poly[i % #poly + 1]
			local ex, ez = q[1] - p[1], q[2] - p[2]
			local len = math.sqrt(ex * ex + ez * ez)
			local nx, nz = -ez / len, ex / len
			local minA, maxA, minB, maxB = math.huge, -math.huge, math.huge, -math.huge
			for _, v in a do
				local d = v[1] * nx + v[2] * nz
				minA, maxA = math.min(minA, d), math.max(maxA, d)
			end
			for _, v in b do
				local d = v[1] * nx + v[2] * nz
				minB, maxB = math.min(minB, d), math.max(maxB, d)
			end
			if maxA - inset <= minB + inset or maxB - inset <= minA + inset then
				return false
			end
		end
	end
	return true
end

local function inWallsBy(x: number, z: number, margin: number): boolean
	return TownGeom.inPoly(city.wall, x, z) and TownGeom.edgeDist(city.wall, x, z) >= margin
end

T.describe("Town plan", function()
	T.it("has unique ids", function()
		local seen = {}
		for _, list in { city.lots, city.specials, city.gardens, city.retaining, city.lamps, city.stalls } do
			for _, item in list :: { any } do
				T.expect(seen[item.id]).toBeNil()
				seen[item.id] = true
			end
		end
	end)

	T.it("keeps every footprint inside the walls and apart", function()
		local boxes = footprints()
		for _, b in boxes do
			if b.id ~= "arenaStand" then
				for _, v in b.poly do
					if not inWallsBy(v[1], v[2], 8) then
						error(`{b.id} sticks out of the walls`)
					end
				end
			end
		end
		for i = 1, #boxes do
			for j = i + 1, #boxes do
				local a, b = boxes[i], boxes[j]
				local sameModel = a.model and b.model and string.match(a.id, "^[^#]+") == string.match(b.id, "^[^#]+")
				-- 2026-12-16: a model stands in for generated props it lists (the Champions' Square for the two Hall of
				-- Fame props, which only stand while the model is not imported)
				local function standsFor(m, other): boolean
					local model = m.model and Town.model(string.match(m.id, "^[^#]+") or "")
					for _, tag in (model and model.props or {}) :: { string } do
						if string.sub(other.id, 1, #tag) == tag then
							return true
						end
					end
					return false
				end
				if
					not (a.id == "arenaStand" and b.id == "arenaStand")
					and not sameModel
					and not standsFor(a, b)
					and not standsFor(b, a)
					and overlaps(a.poly, b.poly, 0.3)
				then
					error(`{a.id} overlaps {b.id}`)
				end
			end
		end
	end)

	T.it("W28: lights every street evenly with tall lamps placed by rule", function()
		local TownLamps = require("../src/shared/Logic/TownLamps")
		-- the data is the generator's output (lune run tools/town_lamps.luau after a plan change)
		local placed = TownLamps.place(city)
		T.expect(#city.lamps).toBe(#placed)
		for i, l in placed do
			local d = city.lamps[i]
			T.expect({ d.id, d.kind, d.x, d.z, d.rot }).toEqual({ l.id, l.kind, l.x, l.z, l.rot })
		end
		-- no dark gap on any street centre line
		for _, p in TownLamps.samples(city) do
			local d = TownLamps.nearest(city.lamps, p[1], p[2])
			if d > TownLamps.COVER then
				error(`street point ({p[1]}, {p[2]}) is {d} studs from the nearest lamp`)
			end
		end
		-- on open ground, off the arena, the NPCs, the doors and each other
		local a = city.arena
		for _, l in city.lamps do
			T.expect({ l.id, TownTerrain.isOpen(l.x, l.z, 0.8) }).toEqual({ l.id, true })
			local inArena = math.abs(l.x - a.x) < a.half + a.stands + 5 and math.abs(l.z - a.z) < a.half + a.stands + 5
			T.expect({ l.id, inArena }).toEqual({ l.id, false })
			for id, spot in Town.allNpcSpots() do
				local d = math.sqrt((l.x - spot.x) ^ 2 + (l.z - spot.z) ^ 2)
				T.expect({ l.id, id, d >= 4 }).toEqual({ l.id, id, true })
			end
			for _, sp in city.specials do
				if sp.kind ~= "arena" then
					local dx, dz = TownGeom.door(sp.x, sp.z, sp.d, sp.rot)
					T.expect({ l.id, sp.id, math.sqrt((l.x - dx) ^ 2 + (l.z - dz) ^ 2) >= 5 }).toEqual({
						l.id,
						sp.id,
						true,
					})
				end
			end
		end
	end)

	T.it("puts NPCs next to their buildings", function()
		for id, spot in Town.allNpcSpots() do
			local at = spot.at
			if at and Town.model(at) then
				-- 2026-12-16: inside the whole Blender building (its hall, its arcade)
				if not TownModels.inCore(spot.x, spot.z) then
					error(`{id} stands outside the model of {at}`)
				end
			elseif at then
				local special = Town.special(at)
				if special then
					local dx, dz = TownGeom.door(special.x, special.z, special.d, special.rot)
					local dist = math.sqrt((dx - spot.x) ^ 2 + (dz - spot.z) ^ 2)
					if dist > 16 then
						error(`{id} is {dist} studs from the door of {at}`)
					end
				else
					local found = false
					for _, stall in city.stalls do
						if stall.id == at then
							found = true
							T.expect(math.sqrt((stall.x - spot.x) ^ 2 + (stall.z - spot.z) ^ 2) <= 9).toBe(true)
						end
					end
					T.expect(found).toBe(true)
				end
			end
		end
	end)

	T.it("keeps streets walkable and ramps gentle", function()
		local function onBridge(x: number, z: number): boolean
			for _, b in city.bridges do
				if TownGeom.inPoly(TownGeom.rect(b.x, b.z, b.w + 4, b.len + 4, b.rot), x, z) then
					return true
				end
			end
			return false
		end
		for _, street in city.streets do
			local pts = street.pts
			for i = 1, #pts - 1 do
				local ax, az, bx, bz = pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2]
				local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
				local prev: number? = nil
				for k = 0, math.floor(len / 2) do
					local t = k * 2 / len
					local x, z = ax + (bx - ax) * t, az + (bz - az) * t
					if onBridge(x, z) then
						prev = nil
					else
						local h = TownTerrain.heightAt(x, z)
						if prev and math.abs(h - prev) > 1 then
							error(`street {street.id} too steep at {x},{z}`)
						end
						prev = h
					end
				end
			end
		end
		for _, ramp in city.terrain.ramps do
			local pts = ramp.pts
			for i = 1, #pts - 1 do
				local a, b = pts[i], pts[i + 1]
				local grade = math.abs(b[3] - a[3]) / math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
				T.expect(grade <= (if ramp.stairs then 0.5 else 0.25) + 1e-6).toBe(true)
			end
			for _, ends in { { pts[1], pts[2] }, { pts[#pts], pts[#pts - 1] } } do
				local e, n = ends[1], ends[2]
				local dx, dz = e[1] - n[1], e[2] - n[2]
				local len = math.sqrt(dx * dx + dz * dz)
				local reach = ramp.w / 2 + 1.5
				local ground = TownTerrain.heightAt(e[1] + dx / len * reach, e[2] + dz / len * reach, true)
				if math.abs(ground - e[3]) > 0.8 then
					error(`ramp {ramp.id} end {e[1]},{e[2]} at {e[3]} but ground {ground}`)
				end
			end
		end
	end)

	T.it("lets a player walk from the spawn to every NPC, gate, door and duel spot", function()
		local CELL = 2
		local half = city.size / 2
		local n = city.size // CELL
		local function cellOf(x: number, z: number): number
			local i = math.floor((x + half) / CELL)
			local j = math.floor((z + half) / CELL)
			return i * n + j
		end
		local function centre(c: number): (number, number)
			return -half + (c // n + 0.5) * CELL, -half + (c % n + 0.5) * CELL
		end
		local blocked: { [number]: boolean } = {}
		local function rasterize(poly: { Vec2 })
			local minX, minZ, maxX, maxZ = math.huge, math.huge, -math.huge, -math.huge
			for _, v in poly do
				minX, maxX = math.min(minX, v[1]), math.max(maxX, v[1])
				minZ, maxZ = math.min(minZ, v[2]), math.max(maxZ, v[2])
			end
			for x = math.floor((minX + half) / CELL), math.floor((maxX + half) / CELL) do
				for z = math.floor((minZ + half) / CELL), math.floor((maxZ + half) / CELL) do
					local c = x * n + z
					local cx, cz = centre(c)
					if TownGeom.inPoly(poly, cx, cz) then
						blocked[c] = true
					end
				end
			end
		end
		local function disc(x: number, z: number, r: number)
			for i = math.floor((x - r + half) / CELL), math.floor((x + r + half) / CELL) do
				for j = math.floor((z - r + half) / CELL), math.floor((z + r + half) / CELL) do
					local c = i * n + j
					local cx, cz = centre(c)
					if (cx - x) ^ 2 + (cz - z) ^ 2 <= r * r then
						blocked[c] = true
					end
				end
			end
		end
		for _, b in footprints() do
			if not b.model then
				rasterize(b.poly)
			end
		end
		disc(city.fountain[1], city.fountain[2], 11)
		for _, w in city.wells do
			disc(w[1], w[2], 3.5)
		end
		-- miasto R10: the fillers' solid bodies (a well, a woodpile, a cart, a henhouse) block the middle of the patch
		for _, f in city.fillers or {} do
			disc(f.x, f.z, 4)
		end
		-- miasto R11: the hedges' modules and the stairs and guard posts at the wall
		for _, g in city.greens or {} do
			if g.kind == "hedge" then
				for _, spot in TownGen.Greens.spots(g) do
					disc(spot[1], spot[2], 3.5)
				end
			end
		end
		for _, site in city.wallStairs or {} do
			local spec = TownGen.Structures.WALL_SITE[site.kind]
			local face = TownGen.Structures.WALL_THICK / 2
			rasterize(TownGeom.rect(site.x, site.z, 2 * spec.half, 2 * (face + 2 * spec.face), site.rot))
		end
		for _, w in city.retaining do
			local ax, az, bx, bz = w.a[1], w.a[2], w.b[1], w.b[2]
			local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
			local ux, uz = (bx - ax) / len, (bz - az) / len
			rasterize({
				{ ax - uz * 1.25, az + ux * 1.25 },
				{ bx - uz * 1.25, bz + ux * 1.25 },
				{ bx + uz * 1.25, bz - ux * 1.25 },
				{ ax + uz * 1.25, az - ux * 1.25 },
			})
		end
		local bridges = {}
		for _, b in city.bridges do
			table.insert(bridges, { poly = TownGeom.rect(b.x, b.z, b.w, b.len, b.rot), b = b })
		end
		-- R06: a bridge's deck runs from y1 (local -Z end) to y2 (+Z end); without them it lies flat over the water
		local function deckAt(b: any, x: number, z: number, ground: number): number
			if b.y1 == nil or b.y2 == nil then
				return math.max(ground, 0.8)
			end
			local r = math.rad(b.rot)
			local t = math.clamp(((x - b.x) * math.sin(r) + (z - b.z) * math.cos(r)) / b.len + 0.5, 0, 1)
			return b.y1 + (b.y2 - b.y1) * t
		end
		local height: { [number]: number } = {}
		local function walkable(c: number): boolean
			if blocked[c] then
				return false
			end
			local h = height[c]
			if h then
				return true
			end
			local x, z = centre(c)
			if not inWallsBy(x, z, 8) then
				blocked[c] = true
				return false
			end
			local onBridge: any = nil
			for _, br in bridges do
				if TownGeom.inPoly(br.poly, x, z) then
					onBridge = br.b
				end
			end
			-- R06: the water of the channels and the pond (Logic/TownTerrain.water)
			if not onBridge and (TownTerrain.water(x, z)) < 1 then
				blocked[c] = true
				return false
			end
			local ground = TownTerrain.heightAt(x, z)
			height[c] = if onBridge then deckAt(onBridge, x, z, ground) else ground
			return true
		end
		local start = cellOf(city.spawn.x, city.spawn.z)
		T.expect(walkable(start)).toBe(true)
		local seen = { [start] = true }
		local queue = { start }
		local head = 1
		while head <= #queue do
			local c = queue[head]
			head += 1
			local i, j = c // n, c % n
			for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
				local ni, nj = i + d[1], j + d[2]
				if ni >= 0 and nj >= 0 and ni < n and nj < n then
					local nc = ni * n + nj
					if not seen[nc] and walkable(nc) and math.abs(height[nc] - height[c]) <= 1.9 then
						seen[nc] = true
						table.insert(queue, nc)
					end
				end
			end
		end
		local function reach(what: string, x: number, z: number)
			if not seen[cellOf(x, z)] then
				error(`{what} ({x}, {z}) cannot be reached from the spawn`)
			end
		end
		for id, spot in Town.allNpcSpots() do
			reach(`NPC {id}`, spot.x, spot.z)
		end
		for _, gate in city.gates do
			reach(`gate {gate.id} arrival`, gate.arrive[1], gate.arrive[2])
			reach(`gate {gate.id} passage`, gate.x - gate.out[1] * 14, gate.z - gate.out[2] * 14)
		end
		reach("arena exit", city.arena.exit[1], city.arena.exit[2])
		for _, spot in city.arena.duel do
			reach("duel spot", spot[1], spot[2])
		end
		for _, s in city.specials do
			if s.kind ~= "arena" and not Town.model(s.id) then
				local dx, dz = TownGeom.door(s.x, s.z, s.d, s.rot)
				reach(`door of {s.id}`, dx, dz)
			end
		end
		for _, lot in city.lots do
			local dx, dz = TownGeom.door(lot.x, lot.z, lot.d, lot.rot)
			reach(`door of {lot.id}`, dx, dz)
		end
		-- S124: the player walks up to the Hall of Fame board (its prompt opens the Rankings window)
		local board = Town.fame.board
		local fx, fz = TownGeom.front(board.facing)
		reach("the Hall of Fame board", board.x + fx * 4, board.z + fz * 4)
		-- R06 follow-up: the market's walkways stay open from end to end (aisle, cross passage, the bridge way)
		for _, way in city.marketWays do
			for k = 0, 8 do
				local t = k / 8
				reach(`market way {way.id}`, way.a[1] + (way.b[1] - way.a[1]) * t, way.a[2] + (way.b[2] - way.a[2]) * t)
			end
		end
	end)

	T.it("dresses the Rynek off its walks, the NPCs, the lamps, the signs and the buildings (2026-12-16)", function()
		local rynek
		for _, q in city.squares do
			if q.id == "rynek" then
				rynek = q
			end
		end
		assert(rynek, "no Rynek")
		local plaza = city.plaza or {}
		T.expect(#plaza >= 10).toBe(true)
		for i, p in plaza do
			local what = `plaza {i} {p.kind}`
			local w, d = TownTerrain.plazaSize(p.kind)
			-- miasto R21: a planter's bench is an octagon (the model's corners 3.15 off its middle)
			local reach = if p.kind == "planter" then 3.15 else math.sqrt(w * w + d * d) / 2
			-- (2026-12-24: or on the arena's paved forecourt)
			local on = TownGeom.inPoly(rynek.poly, p.x, p.z)
			for _, v in city.paving or {} do
				on = on or (v.poly ~= nil and TownGeom.inPoly(v.poly, p.x, p.z))
			end
			T.expect({ what, on }).toEqual({ what, true })
			T.expect({ what, TownModels.inCore(p.x, p.z, reach) }).toEqual({ what, false })
			for _, v in city.paving or {} do
				local pts, vw = v.pts, v.w
				if pts and vw then
					local gap = TownGeom.lineDist(pts, p.x, p.z) - vw / 2 - reach
					T.expect({ what, gap >= 1 }).toEqual({ what, true })
				end
			end
			local far = function(label: string, x: number, z: number, min: number)
				local dd = math.sqrt((p.x - x) ^ 2 + (p.z - z) ^ 2)
				T.expect({ what, label, dd >= min }).toEqual({ what, label, true })
			end
			for id, spot in Town.allNpcSpots() do
				far(`NPC {id}`, spot.x, spot.z, reach + 3)
			end
			for _, lamp in city.lamps do
				far(`lamp {lamp.id}`, lamp.x, lamp.z, reach + 1)
			end
			for _, sign in TownSigns.list() do
				far(`sign {sign.key}`, sign.x, sign.z, reach + 3)
			end
			far("fountain", city.fountain[1], city.fountain[2], reach + 12)
			far("spawn", city.spawn.x, city.spawn.z, reach + 6)
			for _, well in city.wells do
				far("well", well[1], well[2], reach + 5)
			end
		end
	end)

	T.it("sets the Isle's market dense round the Cloth Hall, its props off the stalls and the walkways", function()
		local isle, targ
		for _, d in city.districts do
			if d.id == "isle" then
				isle = d
			end
		end
		for _, q in city.squares do
			if q.id == "targ" then
				targ = q
			end
		end
		assert(isle and targ, "no isle district or market square")
		local kinds: { [string]: boolean } = {}
		for _, k in Props.MARKET_KINDS do
			kinds[k] = true
		end
		-- 2026-12-17 (owner): three rows with wide aisles instead of four tight ones
		T.expect(#city.stalls >= 12).toBe(true)
		T.expect(#city.market >= 10 and #city.market <= 16).toBe(true)
		local items: { { id: string, poly: { Vec2 } } } = {}
		for _, st in city.stalls do
			-- every stall has a kind of the Blender set, turned off the grid (the herringbone)
			T.expect({ st.id, Props.stallKey(st.id) ~= nil }).toEqual({ st.id, true })
			T.expect({ st.id, st.rot % 90 ~= 0 }).toEqual({ st.id, true })
			table.insert(items, { id = st.id, poly = TownGeom.rect(st.x, st.z, 10, 5, st.rot) })
		end
		for i, m in city.market do
			local w, d = Props.marketSize(m.kind)
			T.expect({ m.kind, kinds[m.kind], m.w, m.d }).toEqual({ m.kind, true, w, d })
			table.insert(items, { id = `market{i}{m.kind}`, poly = TownGeom.rect(m.x, m.z, m.w, m.d, m.rot) })
		end
		local seen: { [string]: boolean } = {}
		for _, k in Props.MARKET_KINDS do
			seen[k] = false
		end
		for _, m in city.market do
			seen[m.kind] = true
		end
		for k, used in seen do
			T.expect({ k, used }).toEqual({ k, true })
		end
		for _, it in items do
			for _, v in it.poly do
				-- on the Isle, on the market's paving, dry
				if not TownGeom.inPoly(isle.poly, v[1], v[2]) or not TownGeom.inPoly(targ.poly, v[1], v[2]) then
					error(`{it.id} sticks out of the Isle's market at ({v[1]}, {v[2]})`)
				end
				T.expect({ it.id, (TownTerrain.water(v[1], v[2])) >= 1 }).toEqual({ it.id, true })
				for _, street in city.streets do
					if TownGeom.lineDist(street.pts, v[1], v[2]) < street.w / 2 + 1 then
						error(`{it.id} stands on street {street.id}`)
					end
				end
			end
			-- off the walkways, the bridges and the NPCs
			for _, way in city.marketWays do
				local ax, az, bx, bz = way.a[1], way.a[2], way.b[1], way.b[2]
				local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
				local nx, nz = -(bz - az) / len * way.w / 2, (bx - ax) / len * way.w / 2
				local band = { { ax + nx, az + nz }, { bx + nx, bz + nz }, { bx - nx, bz - nz }, { ax - nx, az - nz } }
				if overlaps(it.poly, band, 0) then
					error(`{it.id} stands on the market way {way.id}`)
				end
			end
			for _, b in city.bridges do
				T.expect({ it.id, b.id, overlaps(it.poly, TownGeom.rect(b.x, b.z, b.w, b.len, b.rot), 0) }).toEqual({
					it.id,
					b.id,
					false,
				})
			end
			for id, spot in Town.allNpcSpots() do
				if TownGeom.inPoly(it.poly, spot.x, spot.z) or TownGeom.edgeDist(it.poly, spot.x, spot.z) < 1.5 then
					error(`{it.id} stands on NPC {id}`)
				end
			end
		end
		-- the stalls and the props keep a stud apart (the vendors' gaps, a walk round the props)
		for i = 1, #items do
			for j = i + 1, #items do
				if overlaps(items[i].poly, items[j].poly, -0.5) then
					error(`{items[i].id} is too close to {items[j].id}`)
				end
			end
		end
	end)

	T.it("puts the Hall of Fame on the south side of the Rynek on open market ground (S124)", function()
		local fame = Town.fame
		local rynek
		for _, q in city.squares do
			if q.id == "rynek" then
				rynek = q
			end
		end
		T.expect(rynek ~= nil).toBe(true)
		local function far(what: string, x: number, z: number, ox: number, oz: number, min: number)
			local d = math.sqrt((x - ox) ^ 2 + (z - oz) ^ 2)
			if d < min then
				error(`{what}: {d} studs at ({x}, {z}), needs {min}`)
			end
		end
		local points = { { what = "board", p = fame.board } }
		for i, p in fame.plinths do
			table.insert(points, { what = `plinth {i}`, p = p })
		end
		for _, item in points do
			local x, z, what = item.p.x, item.p.z, item.what
			T.expect({ what, TownGeom.inPoly((rynek :: any).poly, x, z) }).toEqual({ what, true })
			T.expect({ what, TownTerrain.isOpen(x, z, 2) }).toEqual({ what, true })
			for id, spot in Town.allNpcSpots() do
				far(`{what} by NPC {id}`, x, z, spot.x, spot.z, 4)
			end
			for _, sign in TownSigns.list() do
				far(`{what} by sign {sign.key}`, x, z, sign.x, sign.z, 3)
			end
			for _, lamp in city.lamps do
				far(`{what} by lamp {lamp.id}`, x, z, lamp.x, lamp.z, 4)
			end
			for _, sp in city.specials do
				local poly = TownGeom.rect(sp.x, sp.z, sp.w, sp.d, sp.rot)
				if TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) < 2 then
					error(`{what} touches {sp.id}`)
				end
			end
			for _, st in city.stalls do
				local poly = TownGeom.rect(st.x, st.z, 10, 5, st.rot)
				if TownGeom.inPoly(poly, x, z) or TownGeom.edgeDist(poly, x, z) < 2 then
					error(`{what} touches {st.id}`)
				end
			end
			far(`{what} by the maypole`, x, z, Spring.MAYPOLE.x, Spring.MAYPOLE.z, 8)
			far(`{what} by the fountain`, x, z, city.fountain[1], city.fountain[2], 10)
		end
		-- the board does not narrow a street
		local b = fame.board
		local corners = TownGeom.rect(b.x, b.z, FAME_BOARD_W, FAME_BOARD_D, b.facing)
		table.insert(corners, { b.x, b.z })
		for _, street in city.streets do
			for _, c in corners do
				local gap = TownGeom.lineDist(street.pts, c[1], c[2]) - street.w / 2
				if gap < 3 then
					error(`the Hall of Fame board is {gap} studs from street {street.id}`)
				end
			end
		end
		-- facing the market (from its south side, toward -z)
		local fx, fz = TownGeom.front(b.facing)
		T.expect(math.abs(fx) < 1e-6 and fz < -0.99).toBe(true)
	end)

	T.it("has sane gardens and retaining walls", function()
		for _, g in city.gardens do
			T.expect(#g.poly >= 3).toBe(true)
			for _, v in g.poly do
				T.expect(TownGeom.inPoly(city.wall, v[1], v[2])).toBe(true)
			end
		end
		for _, w in city.retaining do
			T.expect(w.top > w.bottom).toBe(true)
			T.expect(w.top - w.bottom <= 26).toBe(true)
		end
	end)
end)

T.describe("S128 arena Hall of Fame", function()
	local Arena = require("../src/shared/Data/Arena")

	for _, which in { "arena", "tourney" } do
		T.it(
			`{which}: stands on open ground by the Ristalle, off the arena, the streets and the NPCs, one plinth a bracket`,
			function()
				local spec = (Town.fame :: any)[which]
				T.expect(#spec.plinths).toBe(#Arena.BRACKETS)
				local a = city.arena
				local points = { { what = "board", p = spec.board } }
				for i, p in spec.plinths do
					table.insert(points, { what = `plinth {i}`, p = p })
				end
				-- 2026-12-16: the Champions' Square model stands for these props (`props`, Data/Town/models.luau): they are
				-- its fallback while it is not imported and stand inside its footprint, which is not open ground
				local squareModel = Town.model("placCzempionow")
				local replaced = squareModel ~= nil and table.find(squareModel.props or {}, `{which}Fame`) ~= nil
				T.expect(replaced).toBe(true)
				for _, item in points do
					local x, z, what = item.p.x, item.p.z, item.what
					local open = TownTerrain.isOpen(x, z, 2) or (replaced and TownModels.inCore(x, z))
					T.expect({ what, open }).toEqual({ what, true })
					local outside = math.abs(x - a.x) > a.half + a.stands + 3
						or math.abs(z - a.z) > a.half + a.stands + 3
					T.expect({ what, outside }).toEqual({ what, true })
					for id, spot in Town.allNpcSpots() do
						local d = math.sqrt((x - spot.x) ^ 2 + (z - spot.z) ^ 2)
						T.expect({ what, id, d >= 4 }).toEqual({ what, id, true })
					end
					for _, lamp in city.lamps do
						local d = math.sqrt((x - lamp.x) ^ 2 + (z - lamp.z) ^ 2)
						T.expect({ what, lamp.id, d >= 4 }).toEqual({ what, lamp.id, true })
					end
					for _, street in city.streets do
						local gap = TownGeom.lineDist(street.pts, x, z) - street.w / 2
						T.expect({ what, street.id, gap >= 3 }).toEqual({ what, street.id, true })
					end
				end
				-- 2026-12-10: on the Champions' Square before the Ristalle's north gate, every plinth and the board on the
				-- paving, no garden (fences, orchard trees) within reach of the dais
				local d = math.sqrt((spec.board.x - a.x) ^ 2 + (spec.board.z - (a.z - a.half - a.stands)) ^ 2)
				T.expect(d < 60).toBe(true)
				local square
				for _, q in city.squares do
					if q.id == "placCzempionow" then
						square = q
					end
				end
				T.expect(square ~= nil).toBe(true)
				for _, item in points do
					T.expect({ item.what, TownGeom.inPoly(square.poly, item.p.x, item.p.z) })
						.toEqual({ item.what, true })
					for _, g in city.gardens do
						local inside = TownGeom.inPoly(g.poly, item.p.x, item.p.z)
						local gap = TownGeom.edgeDist(g.poly, item.p.x, item.p.z)
						T.expect({ item.what, g.id, not inside and gap >= 4 }).toEqual({ item.what, g.id, true })
					end
				end
			end
		)
	end
end)
