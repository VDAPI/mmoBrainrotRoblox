--!strict
-- 2026-12-16: whole Blender buildings in the city (Logic/ModelFrame, Logic/TownModels, Data/Town/models.luau).

local ModelFrame = require("../src/shared/Logic/ModelFrame")
local SignSpots = require("../src/shared/Logic/SignSpots")
local Town = require("../src/shared/Data/Town")
local TownModels = require("../src/shared/Logic/TownModels")
local TownGeom = require("../src/shared/Logic/TownGeom")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function near(a: number, b: number): boolean
	return math.abs(a - b) < 1e-6
end

describe("Town models", function()
	it("turn Blender points into map points and back, the front facing the city's way", function()
		for _, rot in { 0, 90, 135, 180, 270 } do
			local place = { x = -100, z = 40, y = 5, rot = rot }
			local x, z = ModelFrame.point(place, 7, -12)
			local bx, by = ModelFrame.toLocal(place, x, z)
			expect(near(bx, 7) and near(by, -12)).toBe(true)
			-- Blender -Y is the front: a point ahead of the origin lies along (-sin rot, -cos rot)
			local fx, fz = ModelFrame.point(place, 0, -10)
			local r = math.rad(rot)
			expect(near(fx, place.x - 10 * math.sin(r)) and near(fz, place.z - 10 * math.cos(r))).toBe(true)
		end
	end)

	it("shape the ground: the grid's height inside, the plan's height again past the blend", function()
		for _, model in Town.models do
			local g = model.geo.grid
			-- the node nearest the middle that the model shapes (2026-12-16 miasto-R03: NONE nodes are the plan's), with
			-- its four cells the model's own
			local i, j = math.floor(g.nx / 2), math.floor(g.ny / 2)
			local function own(a: number, b: number): boolean
				for di = -1, 0 do
					for dj = -1, 0 do
						local v = g.h[(b + dj) * g.nx + a + di + 1]
						if v == nil or v <= -900 then
							return false
						end
					end
				end
				return true
			end
			local best = math.huge
			for a = 1, g.nx - 1 do
				for b = 1, g.ny - 1 do
					local d = (a - g.nx / 2) ^ 2 + (b - g.ny / 2) ^ 2
					if own(a, b) and own(a + 1, b + 1) and d < best then
						best, i, j = d, a, b
					end
				end
			end
			local x, z = ModelFrame.point(model, g.x0 + i * g.step, g.y0 + j * g.step)
			local h, inGrid = TownModels.ground(x, z, -50)
			expect(inGrid).toBe(true)
			expect(near(h :: number, model.y + g.h[j * g.nx + i + 1])).toBe(true)
			-- past the blend this model no longer shapes the ground (a neighbour's blend may: the arena's reaches the
			-- Champions' Square, 2026-12-16)
			local fx, fz = ModelFrame.point(model, g.x0 - g.step - model.blend - 4, g.y0 + j * g.step)
			-- (unless another model's grid reaches there: miasto-R03 has neighbours)
			local other = false
			for _, m2 in Town.models do
				local g2 = m2.geo.grid
				local bx, by = ModelFrame.toLocal(m2, fx, fz)
				local pad = g2.step + m2.blend
				if
					m2 ~= model
					and bx >= g2.x0 - pad
					and bx <= g2.x0 + (g2.nx - 1) * g2.step + pad
					and by >= g2.y0 - pad
					and by <= g2.y0 + (g2.ny - 1) * g2.step + pad
				then
					other = true
				end
			end
			if not other then
				local fh = TownModels.ground(fx, fz, -50)
				expect(fh == nil or fh == -50).toBe(true)
			end
		end
	end)

	it("keep the NPCs of their building on its floor and its sign and arrival in front of it", function()
		for _, model in Town.models do
			-- a model stands for a special building of the plan, or (miasto-R03) for a place of its own
			if model.special then
				expect(Town.special(model.id) ~= nil).toBe(true)
			end
			local ax, az = TownModels.arrive(model)
			expect(TownModels.inCore(ax, az)).toBe(false)
			local sx, sz = TownModels.sign(model)
			expect(TownModels.inCore(sx, sz)).toBe(false)
			-- 2026-12-16 (Studio, plan B): the sign stands beside the stairs, its board never in the way in
			if not model.noSign then
				local p = (model :: any).sign or model.geo.sign
				local r = TownModels.entranceLane(model)
				local half = SignSpots.BOARD_W / 2
				local inLane = p[1] + half > r[1] - 0.5
					and p[1] - half < r[3] + 0.5
					and p[2] > r[2] - 0.5
					and p[2] < r[4] + 0.5
				expect({ model.id, "sign in the way in", inLane }).toEqual({ model.id, "sign in the way in", false })
			end
			for _, spot in Town.city.npcs do
				if spot.at == model.id then
					expect(TownModels.inCore(spot.x, spot.z)).toBe(true)
				end
			end
		end
	end)
end)

-- R07 (2026-12-17): the town hall, the stable, the pawnshop and the Champions' Square (tools/kit/town_models.py), placed
-- or not (docs/miasto/tools/plan.py places them): what a plan entry relies on, and their walls closed but for the door.
local R07 = {
	-- band of a body standing on the floor `z`, a point inside, the door plugged for the second walk
	city_townhall_01 = { z = 0, inside = { 0, 0 }, door = { -3.5, -9, 3.5, -6 }, npcs = { "banker" } },
	city_stable_01 = {
		z = 0,
		inside = { -10, 2.5 },
		door = { -8.5, -2, -0.5, 0.5 },
		door2 = { 5, 0, 7.5, 5.2 },
		npcs = { "stablemaster", "trainer" },
	},
	city_pawnshop_01 = { z = 2.4, inside = { -2, -2 }, door = { -4.6, -8, 0, -6 }, npcs = { "fence" } },
	city_champions_01 = { z = 0.8, npcs = {} },
	-- 2026-12-17 (R08): the watermill, its door in the front wall (x -3.8..0.2) behind the porch
	city_watermill_01 = { z = 0, inside = { -5, 1 }, door = { -4.2, -6.4, 0.6, -3.8 }, npcs = { "miller_widow" } },
}

local function inRect(r: { number }, x: number, y: number, m: number?): boolean
	local g = m or 0
	return x >= r[1] - g and x <= r[3] + g and y >= r[2] - g and y <= r[4] + g
end

local function inCoreOf(geo: Town.TownModelGeo, x: number, y: number): boolean
	for _, r in geo.core do
		if inRect(r, x, y) then
			return true
		end
	end
	return false
end

-- does a collision box (turned about its centre by `yaw` degrees) cover the column (x, y) within z0..z1?
local function blocks(c: any, x: number, y: number, z0: number, z1: number): boolean
	if c.kind ~= "box" or c.z[1] >= z1 or c.z[2] <= z0 then
		return false
	end
	local cx, cy = (c.x[1] + c.x[2]) / 2, (c.y[1] + c.y[2]) / 2
	local r = math.rad(-(c.yaw or 0))
	local dx, dy = x - cx, y - cy
	local lx, ly = dx * math.cos(r) - dy * math.sin(r), dx * math.sin(r) + dy * math.cos(r)
	return math.abs(lx) <= (c.x[2] - c.x[1]) / 2 and math.abs(ly) <= (c.y[2] - c.y[1]) / 2
end

-- can a body (2 studs wide, 4 tall over the floor `z`) walk from outside the model's box to (x, y)? 0.5-stud cells
local function reachable(geo: Town.TownModelGeo, z: number, x: number, y: number, plugs: { { number } }): boolean
	local x0, y0 = geo.box.min[1] - 3, geo.box.min[2] - 3
	local nx = math.ceil((geo.box.max[1] + 3 - x0) * 2)
	local ny = math.ceil((geo.box.max[2] + 3 - y0) * 2)
	local wall: { [number]: boolean } = {}
	for i = 0, nx - 1 do
		for j = 0, ny - 1 do
			local px, py = x0 + (i + 0.5) / 2, y0 + (j + 0.5) / 2
			local hit = false
			for _, plug in plugs do
				hit = hit or inRect(plug, px, py)
			end
			for _, c in geo.collide do
				if hit then
					break
				end
				hit = blocks(c, px, py, z + 0.5, z + 4.5)
			end
			if hit then
				wall[i * ny + j] = true
			end
		end
	end
	local function free(i: number, j: number): boolean
		for di = -2, 2 do
			for dj = -2, 2 do
				if di * di + dj * dj <= 4 and wall[(i + di) * ny + j + dj] then
					return false
				end
			end
		end
		return true
	end
	local goal = math.floor((x - x0) * 2) * ny + math.floor((y - y0) * 2)
	local seen: { [number]: boolean } = { [0] = true }
	local stack = { 0 }
	while #stack > 0 do
		local c = table.remove(stack) :: number
		if c == goal then
			return true
		end
		local i, j = c // ny, c % ny
		for _, d in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
			local a, b = i + d[1], j + d[2]
			local k = a * ny + b
			if a >= 0 and a < nx and b >= 0 and b < ny and not seen[k] and free(a, b) then
				seen[k] = true
				table.insert(stack, k)
			end
		end
	end
	return false
end

describe("Town models of round R07", function()
	it("have their geometry for a plan entry: NPCs in the footprint, sign and arrival before it", function()
		for name, want in R07 do
			local geo = Town.geo(name)
			expect({ name, geo ~= nil }).toEqual({ name, true })
			local g = geo :: Town.TownModelGeo
			expect(g.model).toBe(name)
			for _, id in want.npcs do
				local spot = g.npcs[id]
				expect({ name, id, spot ~= nil }).toEqual({ name, id, true })
				expect({ name, id, inCoreOf(g, spot.p[1], spot.p[2]) }).toEqual({ name, id, true })
			end
			expect(inCoreOf(g, g.arrive[1], g.arrive[2])).toBe(false)
			expect(inCoreOf(g, g.sign[1], g.sign[2])).toBe(false)
			local lane = TownModels.entranceLane({ geo = g } :: any)
			local half = SignSpots.BOARD_W / 2
			local inLane = g.sign[1] + half > lane[1] - 0.5
				and g.sign[1] - half < lane[3] + 0.5
				and g.sign[2] > lane[2] - 0.5
				and g.sign[2] < lane[4] + 0.5
			expect({ name, "sign in the way in", inLane }).toEqual({ name, "sign in the way in", false })
			-- at most 8 lights, none glaring (the owner: the Cloth Hall's interior too bright)
			expect(#g.lights >= 1 and #g.lights <= 8).toBe(true)
			for _, l in g.lights do
				expect({ name, l.brightness <= 2.5 }).toEqual({ name, true })
			end
		end
	end)

	it("stand on their ground: the terrain under the whole footprint, up to the model's foot", function()
		for name in R07 do
			local g = Town.geo(name) :: Town.TownModelGeo
			local grid = g.grid
			for j = 0, grid.ny - 1 do
				for i = 0, grid.nx - 1 do
					local x, y = grid.x0 + i * grid.step, grid.y0 + j * grid.step
					if inCoreOf(g, x, y) then
						local h = grid.h[j * grid.nx + i + 1]
						-- shaped by the model (not the plan's), no lower than the model's foot (no gap under it)
						expect({ name, x, y, h > -900 and h >= g.box.min[3] - 0.5 }).toEqual({ name, x, y, true })
					end
				end
			end
		end
	end)

	it("close their walls: inside only through the door", function()
		for name, want in R07 do
			local inside = want.inside
			if inside then
				local g = Town.geo(name) :: Town.TownModelGeo
				expect({ name, "open", reachable(g, want.z, inside[1], inside[2], {}) }).toEqual({ name, "open", true })
				local plugs = { want.door }
				if want.door2 then
					table.insert(plugs, want.door2)
				end
				expect({ name, "shut", reachable(g, want.z, inside[1], inside[2], plugs) }).toEqual({
					name,
					"shut",
					false,
				})
			end
		end
	end)
end)

-- 2026-12-17 (R08): the watermill on the west bank, its wheel turned by the client (Util/TownModels `wheel`)
describe("The watermill", function()
	it("stands with its wheel over the river, its mirror on the city's water, Hanna on its porch", function()
		local mill = Town.model("mlyn")
		expect(mill ~= nil).toBe(true)
		local m = mill :: Town.TownModel
		expect(m.geo.model).toBe("city_watermill_01")
		local wheel = m.geo.wheel :: { p: { number }, r: number }
		expect(wheel ~= nil).toBe(true)
		-- the wheel's rim (inner and outer face, front and back of the axle) over the water, not on the bank
		for _, bx in { wheel.p[1] - 1.5, wheel.p[1] + 1.5 } do
			for _, by in { wheel.p[2] - wheel.r, wheel.p[2], wheel.p[2] + wheel.r } do
				local x, z = ModelFrame.point(m, bx, by)
				local e = TownTerrain.water(x, z)
				expect({ bx, by, e < 0 }).toEqual({ bx, by, true })
			end
		end
		-- the model's river mirror (Blender z -3.4) meets the water level 0 (a little over it, no z-fighting)
		expect(math.abs(m.y - 3.4 - 0) <= 0.2).toBe(true)
		local spot = Town.npcSpot("miller_widow")
		expect(spot ~= nil and spot.at == "mlyn").toBe(true)
		expect(TownModels.inCore((spot :: any).x, (spot :: any).z)).toBe(true)
	end)
end)

-- 2026-12-17 (R09): the Founder's Monument in the middle of the Rynek, in place of the generator's fountain
describe("The Founder's Monument", function()
	it("stands on the fountain's spot in the Rynek, its main stairs to the spawn, nothing of the plan on it", function()
		local found = Town.model("pomnik")
		expect(found ~= nil).toBe(true)
		local m = found :: Town.TownModel
		expect(m.geo.model).toBe("city_monument_01")
		local city = Town.city
		expect({ m.x, m.z }).toEqual({ city.fountain[1], city.fountain[2] })
		-- the generator's fountain is only its fallback (Util/TownModels.skip drops the "fountain" build)
		expect(table.find((m :: any).props or {}, "fountain") ~= nil).toBe(true)
		local rynek: any = nil
		for _, sq in city.squares do
			if sq.id == "rynek" then
				rynek = sq
			end
		end
		-- its paving with the compass rose's points (r 22) inside the square, the square's ground under it flat
		for k = 0, 15 do
			local a = k / 16 * math.pi * 2
			local x, z = m.x + math.cos(a) * 22, m.z + math.sin(a) * 22
			expect(TownGeom.inPoly(rynek.poly, x, z)).toBe(true)
		end
		-- the main stairs (Blender -Y, the arrival before them) face the spawn
		local ax, az = ModelFrame.point(m, m.geo.arrive[1], m.geo.arrive[2])
		local function toSpawn(x: number, z: number): number
			return math.sqrt((x - city.spawn.x) ^ 2 + (z - city.spawn.z) ^ 2)
		end
		expect(toSpawn(ax, az) < toSpawn(m.x, m.z) - 10).toBe(true)
		-- no bench, planter, lamp, stall, market piece or paving walk of the plan on its paving (r 22)
		local function off(what: string, x: number, z: number, r: number)
			local d = math.sqrt((x - m.x) ^ 2 + (z - m.z) ^ 2)
			expect({ what, d >= r }).toEqual({ what, true })
		end
		for _, p in city.plaza or {} do
			off(`plaza {p.kind}`, p.x, p.z, 24)
		end
		for _, l in city.lamps do
			off(`lamp {l.id}`, l.x, l.z, 24)
		end
		for _, st in city.stalls do
			off(`stall {st.id}`, st.x, st.z, 26)
		end
		for i, mk in city.market or {} do
			off(`market {i}`, mk.x, mk.z, 24)
		end
		-- 2026-12-25 (the owner): it stands where the ways of the square cross: every walk of the Rynek's paving comes
		-- to its middle, one from each side of the square at least
		local ways = 0
		for _, pv in city.paving do
			-- (a pavement of another quarter, as the one by the Cathedral, is not the Rynek's)
			if pv.pts and pv.mat == "Pavement" and TownGeom.lineDist(pv.pts, m.x, m.z) < 100 then
				expect(TownGeom.lineDist(pv.pts, m.x, m.z) < 0.1).toBe(true)
				ways += 1
			end
		end
		expect(ways >= 5).toBe(true)
	end)
end)

-- 2026-12-22 (R12): the guardhouse (miasto.wartownia v3) and the granary (miasto.spichlerz v3) in place of the
-- generator's specials: not to be entered (no way inside at all), their NPC before them in the model's footprint (its
-- yard), out of every collision piece of the model.
local R12 = {
	-- points inside: the tower and the watch room; the granary's ground floor
	city_guardhouse_01 = { id = "wartownia", inside = { { -5, 1 }, { 4, 2 } }, npc = "sergeant" },
	city_granary_01 = { id = "spichlerz", inside = { { 0, 6 }, { -5, 10 } }, npc = "granary_keeper" },
}

describe("Town models of round R12", function()
	it("stand on the plots of the specials they replace, their NPC before them out of the model", function()
		for name, want in R12 do
			local model = Town.model(want.id)
			expect({ name, model ~= nil }).toEqual({ name, true })
			local m = model :: Town.TownModel
			expect(m.geo.model).toBe(name)
			local special = Town.special(want.id) :: Town.Special
			expect({ name, special.x == m.x and special.z == m.z }).toEqual({ name, true })
			local spot = Town.npcSpot(want.npc) :: Town.Spot
			expect({ name, spot.at }).toEqual({ name, want.id })
			local bx, by = ModelFrame.toLocal(m, spot.x, spot.z)
			-- in the footprint and off every collision piece of the model (a body's band over the ground)
			expect({ name, inCoreOf(m.geo, bx, by) }).toEqual({ name, true })
			for _, c in m.geo.collide do
				for _, d in { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					expect({ name, blocks(c, bx + d[1], by + d[2], 0.5, 4.5) }).toEqual({ name, false })
				end
			end
			-- in front of the building (its front faces Blender -Y), out of the model's box or by its front edge
			expect({ name, by < m.geo.box.min[2] + 9 and by > m.geo.box.min[2] - 4 }).toEqual({ name, true })
		end
	end)

	it("cannot be entered", function()
		for name, want in R12 do
			local g = Town.geo(name) :: Town.TownModelGeo
			for _, p in want.inside do
				expect({ name, p[1], p[2], reachable(g, 0, p[1], p[2], {}) }).toEqual({ name, p[1], p[2], false })
			end
		end
	end)
end)

-- 2026-12-22 (R14): the Hourglass Scriptorium (miasto.skryptorium v3), the Courtyard of Banners (miasto.choragwie v2)
-- and the Well of Mist (miasto.kapliczka v3): new places with no generator building, each with its NPC moved onto the
-- model's spot (in the footprint, off every collision piece, before the front and reachable from outside); the
-- scriptorium cannot be entered; the ways round them stay open (streets, the hall's stairs, the squares' exits).
local R14 = {
	city_scriptorium_01 = { id = "skryptorium", npc = "teacher", inside = { { 0, 1.6 }, { -3, 3 } } },
	city_guildbanners_01 = { id = "choragwie", npc = "guildmaster", inside = {} },
	city_oblivionshrine_01 = { id = "kapliczka", npc = "oblivion_monk", inside = {} },
}

describe("Town models of round R14", function()
	it("are placed, their NPC on the model's spot: in the footprint, off the collision, before the front", function()
		for name, want in R14 do
			local model = Town.model(want.id)
			expect({ name, model ~= nil }).toEqual({ name, true })
			local m = model :: Town.TownModel
			expect(m.geo.model).toBe(name)
			expect({ name, Town.special(want.id) }).toEqual({ name, nil })
			local spot = Town.npcSpot(want.npc) :: Town.Spot
			expect({ name, spot.at }).toEqual({ name, want.id })
			local floor = m.geo.npcs[want.npc].p[3]
			local bx, by = ModelFrame.toLocal(m, spot.x, spot.z)
			expect({ name, inCoreOf(m.geo, bx, by) }).toEqual({ name, true })
			for _, c in m.geo.collide do
				for _, d in { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
					expect({ name, blocks(c, bx + d[1], by + d[2], floor + 0.5, floor + 4.5) }).toEqual({ name, false })
				end
			end
			expect({ name, by < m.geo.box.min[2] + 9 }).toEqual({ name, true })
			expect({ name, reachable(m.geo, floor, bx, by, {}) }).toEqual({ name, true })
			for _, p in want.inside do
				expect({ name, p[1], p[2], reachable(m.geo, 0, p[1], p[2], {}) }).toEqual({ name, p[1], p[2], false })
			end
		end
	end)

	it("take Varek out of the House of Companies, Eldwin from the Circle, Ignacy from the Merchants' Gate", function()
		expect((Town.npcSpot("guildmaster") :: Town.Spot).at).toBe("choragwie")
		expect((Town.npcSpot("teacher") :: Town.Spot).at).toBe("skryptorium")
		expect((Town.npcSpot("oblivion_monk") :: Town.Spot).at).toBe("kapliczka")
		-- each NPC spot of the city stands for one NPC (no two in one place)
		for id, s in Town.allNpcSpots() do
			for id2, s2 in Town.allNpcSpots() do
				if id < id2 then
					expect({ id, id2, (s.x - s2.x) ^ 2 + (s.z - s2.z) ^ 2 >= 4 }).toEqual({ id, id2, true })
				end
			end
		end
	end)

	it("leave the streets, the other buildings' ways in and the squares' exits open", function()
		for _, want in R14 do
			local m = Town.model(want.id) :: Town.TownModel
			-- no street's middle line through the footprint
			for _, st in Town.city.streets do
				for k = 1, #st.pts - 1 do
					local a, b = st.pts[k], st.pts[k + 1]
					local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
					for s = 0, len, 1 do
						local t = if len > 0 then s / len else 0
						local bx, by = ModelFrame.toLocal(m, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
						expect({ want.id, st.id, inCoreOf(m.geo, bx, by) }).toEqual({ want.id, st.id, false })
					end
				end
			end
			-- no other model's footprint, sign or arrival inside it (the hall's stairs, the square's north stairs)
			for _, other in Town.models do
				if other ~= m then
					for _, p in { other.geo.arrive, (other :: any).sign or other.geo.sign } do
						local x, z = ModelFrame.point(other, p[1], p[2])
						local bx, by = ModelFrame.toLocal(m, x, z)
						expect({ want.id, other.id, inCoreOf(m.geo, bx, by) }).toEqual({ want.id, other.id, false })
					end
					for _, poly in TownModels.corePolys(other) do
						for _, c in poly do
							local bx, by = ModelFrame.toLocal(m, c[1], c[2])
							expect({ want.id, other.id, inCoreOf(m.geo, bx, by) }).toEqual({ want.id, other.id, false })
						end
					end
				end
			end
			-- its own arrival point is open ground of the city
			local ax, az = ModelFrame.point(m, m.geo.arrive[1], m.geo.arrive[2])
			expect({ want.id, TownTerrain.isOpen(ax, az) }).toEqual({ want.id, true })
		end
	end)
end)

-- 2026-12-22 (R15): the Wagon Station (miasto.stacja-wozow v3) beside the Stable under the Horseshoe: Zoran
-- (stablemaster) out of the stable onto the station's spot (in the footprint, off the collision, before the front,
-- reachable), the trainer stays in the stable; the gate's passage walks through; no street, other model or arrival in it.
describe("Town model of round R15", function()
	it("places the Wagon Station by the stable with Zoran on its spot", function()
		local m = Town.model("stacja") :: Town.TownModel
		expect(m ~= nil).toBe(true)
		expect(m.geo.model).toBe("city_wagonstation_01")
		local stable = Town.model("stajnia") :: Town.TownModel
		expect(math.sqrt((m.x - stable.x) ^ 2 + (m.z - stable.z) ^ 2) < 45).toBe(true)
		local spot = Town.npcSpot("stablemaster") :: Town.Spot
		expect(spot.at).toBe("stacja")
		expect((Town.npcSpot("trainer") :: Town.Spot).at).toBe("stajnia")
		local floor = m.geo.npcs.stablemaster.p[3]
		local bx, by = ModelFrame.toLocal(m, spot.x, spot.z)
		expect(math.abs(bx - 8.0) < 0.1 and math.abs(by + 9.6) < 0.1).toBe(true)
		expect(inCoreOf(m.geo, bx, by)).toBe(true)
		for _, c in m.geo.collide do
			for _, d in { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
				expect({ c, blocks(c, bx + d[1], by + d[2], floor + 0.5, floor + 4.5) }).toEqual({ c, false })
			end
		end
		expect(by < m.geo.box.min[2] + 9).toBe(true)
		expect(reachable(m.geo, floor, bx, by, {})).toBe(true)
		-- the passage under the gate (between the pillars, x -1.5..3) walks through to the back
		expect(reachable(m.geo, 0, 0.7, 8, {})).toBe(true)
		for _, st in Town.city.streets do
			for k = 1, #st.pts - 1 do
				local a, b = st.pts[k], st.pts[k + 1]
				local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
				for s = 0, len, 1 do
					local t = if len > 0 then s / len else 0
					local px, py = ModelFrame.toLocal(m, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
					expect({ st.id, inCoreOf(m.geo, px, py) }).toEqual({ st.id, false })
				end
			end
		end
		for _, other in Town.models do
			if other ~= m then
				for _, poly in TownModels.corePolys(other) do
					for _, c in poly do
						local px, py = ModelFrame.toLocal(m, c[1], c[2])
						expect({ other.id, inCoreOf(m.geo, px, py) }).toEqual({ other.id, false })
					end
				end
			end
		end
		local ax, az = ModelFrame.point(m, m.geo.arrive[1], m.geo.arrive[2])
		expect(TownTerrain.isOpen(ax, az)).toBe(true)
	end)
end)

-- 2026-12-22 (R16): the Trial Yard (miasto.plac-proby v5) south-west of the Courtyard of the Iron Oath: an open yard on
-- level ground, off the streets, houses, gardens, lamps and other models, a walk from the Courtyard's stairs to its gate;
-- walked all over (the track, the platform), its turrets, palisade and masts solid.
describe("Town model of round R16", function()
	local m = Town.model("placProby") :: Town.TownModel
	local barracks = Town.model("donzon") :: Town.TownModel

	it("places the Trial Yard by the barracks, clear of everything of the city", function()
		expect(m ~= nil).toBe(true)
		expect(m.geo.model).toBe("city_trainingyard_01")
		local bx, bz = ModelFrame.point(barracks, barracks.geo.arrive[1], barracks.geo.arrive[2])
		local gx, gz = ModelFrame.point(m, m.geo.arrive[1], m.geo.arrive[2])
		expect(math.sqrt((bx - gx) ^ 2 + (bz - gz) ^ 2) < 45).toBe(true)
		local yard = TownModels.corePolys(m)[1]
		local function off(id: string, x: number, z: number)
			local px, py = ModelFrame.toLocal(m, x, z)
			expect({ id, inCoreOf(m.geo, px, py) }).toEqual({ id, false })
		end
		-- both ways: the other outline's points off the yard, the yard's points off the other outline
		local function apart(id: string, poly: { { number } })
			for i, p in poly do
				local q = poly[i % #poly + 1]
				for t = 0, 1, 0.05 do
					off(id, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t)
				end
			end
			for _, c in yard do
				expect({ id, TownGeom.inPoly(poly, c[1], c[2]) }).toEqual({ id, false })
			end
		end
		for _, st in Town.city.streets do
			for k = 1, #st.pts - 1 do
				local a, b = st.pts[k], st.pts[k + 1]
				local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
				local nx, nz = (b[2] - a[2]) / len * st.w / 2, -(b[1] - a[1]) / len * st.w / 2
				-- (the walk to its own gate ends at the threshold)
				for s = if st.id == "dojsciePlacuProby" and k == 1 then 1 else 0, len, 1 do
					local x, z = a[1] + (b[1] - a[1]) * s / len, a[2] + (b[2] - a[2]) * s / len
					for _, side in { -1, 0, 1 } do
						off(st.id, x + nx * side, z + nz * side)
					end
				end
			end
		end
		for _, lot in Town.city.lots do
			apart(lot.id, TownGeom.rect(lot.x, lot.z, lot.w, lot.d, lot.rot))
		end
		for _, g in Town.city.gardens do
			apart(g.id, g.poly)
		end
		for _, other in Town.models do
			if other ~= m then
				for _, poly in TownModels.corePolys(other) do
					apart(other.id, poly)
				end
				for _, p in { other.geo.arrive, (other :: any).sign or other.geo.sign } do
					off(other.id, ModelFrame.point(other, p[1], p[2]))
				end
			end
		end
		for _, w in Town.city.wells do
			off("well", w[1], w[2])
			expect(not TownModels.inEntrance(w[1], w[2], 3)).toBe(true)
		end
		for _, list in { Town.city.lamps :: any, Town.city.furniture, Town.city.fillers, Town.city.greens } do
			for _, o in list do
				off(o.id or o.kind, o.x, o.z)
			end
		end
	end)

	it("lies on level ground, its gate reached on foot from the Courtyard's stairs", function()
		-- the ground under and 6 studs round it: no hanging edge (the plinth sinks to -0.9), no bank over the wall
		for bx = m.geo.box.min[1] - 6, m.geo.box.max[1] + 6, 2 do
			for by = m.geo.box.min[2] - 6, m.geo.box.max[2] + 6, 2 do
				local x, z = ModelFrame.point(m, bx, by)
				local rel = TownTerrain.heightAt(x, z) - m.y
				local ok = rel <= 0.05 and rel >= -0.85
				expect({ bx, by, if ok then true else rel }).toEqual({ bx, by, true })
			end
		end
		-- barracks' arrival -> its walk -> Rycerska -> the yard's walk -> the gate -> the platform's steps
		local way = { { ModelFrame.point(barracks, barracks.geo.arrive[1], barracks.geo.arrive[2]) } }
		local walk
		for _, st in Town.city.streets do
			if st.id == "dojsciePlacuProby" then
				walk = st.pts
			end
		end
		for k = #walk, 1, -1 do
			table.insert(way, walk[k])
		end
		table.insert(way, { ModelFrame.point(m, 0, -10) })
		local last: number? = nil
		for k = 1, #way - 1 do
			local a, b = way[k], way[k + 1]
			local len = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
			for s = 0, len, 0.5 do
				local x, z = a[1] + (b[1] - a[1]) * s / len, a[2] + (b[2] - a[2]) * s / len
				local h = TownTerrain.heightAt(x, z)
				local _, py = ModelFrame.toLocal(m, x, z)
				if py > -22 then
					h = m.y -- the yard's floor
				elseif py < -25 then -- (isOpen keeps 1.5 off the footprint)
					expect({ k, s, TownTerrain.isOpen(x, z) }).toEqual({ k, s, true })
				end
				expect({ k, s, last == nil or math.abs(h - last) <= 0.4 }).toEqual({ k, s, true })
				last = h
				for _, lot in Town.city.lots do
					local poly = TownGeom.rect(lot.x, lot.z, lot.w, lot.d, lot.rot)
					expect({ lot.id, TownGeom.inPoly(poly, x, z) }).toEqual({ lot.id, false })
				end
				for _, lamp in Town.city.lamps do
					expect({ lamp.id, (lamp.x - x) ^ 2 + (lamp.z - z) ^ 2 > 4 }).toEqual({ lamp.id, true })
				end
			end
		end
	end)

	it("is walked all over; the turrets, the palisade and the masts are solid", function()
		-- the path, the track (between the hurdles, beside the ditch), the charge lane, the dummies, the shooting line
		for _, p in { { 0, -12 }, { -18.6, -12.9 }, { -15, 5 }, { 18.5, -11.5 }, { 18.2, 6 }, { 12.5, 3 } } do
			expect({ p[1], p[2], reachable(m.geo, 0, p[1], p[2], {}) }).toEqual({ p[1], p[2], true })
		end
		-- the platform: a ramp over its steps up to its top, the top clear
		local up = false
		local top = false
		for _, c in m.geo.collide :: { any } do
			if c.kind == "ramp" and near(c.z[1], 0) and near(c.z[2], 2.25) and c.y[1] < c.y[2] and c.y[2] >= -4.6 then
				up = true
			end
			top = top or (c.kind == "box" and near(c.z[2], 2.25) and blocks(c, 0, 4.6, 0, 2))
		end
		expect(up and top).toBe(true)
		expect(reachable(m.geo, 2.25, 0, 4.6, {})).toBe(true)
		local function solid(x: number, y: number, z0: number, z1: number): boolean
			for _, c in m.geo.collide do
				if blocks(c, x, y, z0, z1) then
					return true
				end
			end
			return false
		end
		for _, s in { -1, 1 } do
			for _, p in { { s * 10.2, -21 }, { s * 12.2, -3.4 }, { s * 12.6, 8.6 }, { s * 6, -22.8 } } do
				expect({ p[1], p[2], solid(p[1], p[2], 0.5, 3) }).toEqual({ p[1], p[2], true })
			end
			for x = 0, 23 do
				expect({ s * x, solid(s * x, 22.3, 0.5, 5) }).toEqual({ s * x, true })
			end
			-- the inside of a turret is shut
			expect(reachable(m.geo, 0, s * 10.2, -19.4, {})).toBe(false)
		end
		-- the banners on the masts let a body through
		for _, s in { -1, 1 } do
			expect(solid(s * 14.2, -3.4, 9.3, 14)).toBe(false)
		end
	end)

	it("lights its two fire baskets through the light budget", function()
		expect(#m.geo.lights).toBe(2)
		for _, l in m.geo.lights :: { any } do
			expect(TownModels.lightTag(l.color)).toBe("lamp")
			expect(math.abs(math.abs(l.p[1]) - 5.6) < 0.1 and math.abs(l.p[2] + 7.47) < 0.1).toBe(true)
		end
	end)
end)
