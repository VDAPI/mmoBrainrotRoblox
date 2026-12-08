--!strict
-- Walk-in caves (owner 2026-12-08: "the way into a cave without a portal at its mouth, the portal only inside... or
-- stairs down into a cave with a hall and the portal there"): every cave mouth of a region map opens on a passage
-- (Data/CaveTunnels, Logic/CaveTunnel) with rock over it (Logic/TunnelCover), a way in nothing blocks, even steps and
-- a hall at its end with the cave's portal (Data/Portals `hall`, World/Prefabs.caveEntrances).

local fs = require("@lune/fs")

local Areas = require("../src/shared/Data/Areas")
local CaveTunnel = require("../src/shared/Logic/CaveTunnel")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local MeadowsTerrain = require("../src/shared/Logic/MeadowsTerrain")
local PortalClearance = require("./PortalClearance")
local Portals = require("../src/shared/Data/Portals")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local Test = require("./Test")
local TunnelCover = require("../src/shared/Logic/TunnelCover")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

local MAPS = { "meadows", "duskwood", "ashen", "frostpeak" }
-- the lane a player walks in: this far each side of the passage's axis, from LANE_FLOOR over what one walks on (a
-- rail, a bone, a step's worn edge lie lower) to LANE_TOP
local LANE = 6
local LANE_FLOOR = 1.3
local LANE_TOP = 8.3

local function floorsOf(map: string): { [string]: number }
	if map == "meadows" then
		return MeadowsTerrain.tunnelFloors
	end
	return assert(RegionTerrain.get(map)).tunnelFloors
end

local function all(): { CaveTunnel.Tunnel }
	local out = {}
	for _, map in MAPS do
		for _, t in CaveTunnel.onMap(map) do
			table.insert(out, t)
		end
	end
	return out
end

-- Every piece of `map`'s Builds within `radius` of (x, z) that overlaps the box (half sizes `half`) centred at
-- (x, y, z) and turned by `rot` (degrees, the Build convention), unless `skip` says it may be there.
local function blocking(
	map: string,
	x: number,
	y: number,
	z: number,
	rot: number,
	half: { number },
	skip: (b: any, piece: any) -> boolean
): { string }
	local gen = assert(WorldGen.get(map))
	local inv = PortalClearance.transpose(PortalClearance.ry(rot))
	local out = {}
	for _, b in gen.all() do
		if (b.at.x - x) ^ 2 + (b.at.z - z) ^ 2 < 140 ^ 2 then
			local frame = PortalClearance.ry(b.at.rot)
			local rot2 = PortalClearance.mul(inv, frame)
			for k, piece in b.bp.pieces do
				if not skip(b, piece) then
					local world = PortalClearance.apply(frame, piece.p)
					local c = PortalClearance.apply(
						inv,
						{ b.at.x + world[1] - x, b.at.y + world[2] - y, b.at.z + world[3] - z }
					)
					local h = { piece.size[1] / 2, piece.size[2] / 2, piece.size[3] / 2 }
					local reach = math.sqrt(h[1] ^ 2 + h[2] ^ 2 + h[3] ^ 2)
					if
						math.abs(c[1]) < half[1] + reach
						and math.abs(c[2]) < half[2] + reach
						and math.abs(c[3]) < half[3] + reach
						and PortalClearance.overlaps(c, PortalClearance.mul(rot2, piece.r), h, { 0, 0, 0 }, half)
					then
						table.insert(
							out,
							string.format(
								"%s #%d (%s %.1f x %.1f x %.1f)",
								b.name,
								k,
								piece.m,
								piece.size[1],
								piece.size[2],
								piece.size[3]
							)
						)
					end
				end
			end
		end
	end
	return out
end

-- What may stand in the way: the tunnel's own dressing that does not collide, see-through water (the Moss Cave's
-- curtain) and nothing else.
local function allowed(t: CaveTunnel.Tunnel): (b: any, piece: any) -> boolean
	local own = { [`Tunnel_{t.cave}`] = true, [`TunnelHall_{t.cave}`] = true }
	return function(b: any, piece: any): boolean
		if piece.col then
			return false
		end
		return own[b.name] == true or (piece.t or 0) >= 0.5
	end
end

describe("Walk-in caves (owner 2026-12-08)", function()
	it("opens a passage and a hall behind every cave mouth of every region map", function()
		local n = 0
		for _, map in MAPS do
			for _, entrance in Areas.byMap[map].caves do
				local id = `{map}_{entrance.cave}`
				local t = CaveTunnel.get(id)
				if not t then
					error(`{id}: no passage (Data/CaveTunnels)`)
				end
				local p = assert(Portals.get(id))
				local hall = assert(p.hall, `{id}: the portal stands at the mouth`)
				expect(p.x == entrance.x and p.z == entrance.z and p.rot == entrance.rot).toBe(true)
				expect(math.abs(hall.x - t.portal.x) < 1e-9 and math.abs(hall.z - t.portal.z) < 1e-9).toBe(true)
				expect(hall.down).toBe(t.down)
				n += 1
			end
		end
		expect(n).toBe(12)
		-- the server carves them and stands the portal in the hall, the mouth keeps the sign and the icon
		local region = fs.readFile("src/server/World/RegionLayout.luau")
		local meadows = fs.readFile("src/server/World/Layouts/meadows.luau")
		local prefabs = fs.readFile("src/server/World/Prefabs.luau")
		for _, src in { region, meadows } do
			expect(string.find(src, "Build.tunnel(", 1, true) ~= nil).toBe(true)
			expect(string.find(src, "Build.tunnelWallBottom(", 1, true) ~= nil).toBe(true)
		end
		expect(string.find(prefabs, "icon = { entrance.x, entrance.z }", 1, true) ~= nil).toBe(true)
	end)

	it("reads the mouth's floor from the map's final ground (roads and water leave the mouths alone)", function()
		for _, t in all() do
			local y0 = floorsOf(t.map)[t.id]
			local h = assert(MapTerrain.height(t.map, t.mouth.x, t.mouth.z))
			if math.abs(h - y0) > 0.05 then
				error(string.format("%s: the cover's floor %.2f, the ground at the mouth %.2f", t.id, y0, h))
			end
		end
	end)

	it("keeps the threshold level: no lip and no dip across the way in", function()
		local bad = {}
		for _, t in all() do
			local y0 = floorsOf(t.map)[t.id]
			local worst = 0
			for lx = -t.w / 2 + 2, t.w / 2 - 2, 2 do
				for lz = -6, 2, 2 do
					local x, z = CaveTunnel.toWorld(t.mouth.x, t.mouth.z, t.mouth.rot, lx, lz)
					local h = assert(MapTerrain.height(t.map, x, z))
					worst = math.max(worst, math.abs(h - y0))
				end
			end
			if worst > 1.5 then
				table.insert(bad, string.format("%s: the ground before the mouth differs by %.1f", t.id, worst))
			end
		end
		if #bad > 0 then
			error(table.concat(bad, "\n"))
		end
	end)

	it("carves no air out of the mouth and lays a floor under all of it (Studio: a bowl before every mouth)", function()
		local bad = {}
		for _, t in all() do
			local worst = nil
			for _, b in CaveTunnel.air(t) do
				local reach = math.ceil(b.r)
				for dx = -reach, reach do
					for dz = -reach, reach do
						local d2 = dx * dx + dz * dz
						if d2 < b.r * b.r then
							local x, z = b.x + dx, b.z + dz
							local bottom = b.y - math.sqrt(b.r * b.r - d2)
							if CaveTunnel.floorOf(t, x, z) == nil then
								local _, s = CaveTunnel.distance(t, x, z)
								local inHall = (x - t.hall.x) ^ 2 + (z - t.hall.z) ^ 2 < (t.hall.r + 6) ^ 2
								local ref = if inHall then t.hall.y else CaveTunnel.floorAt(t, s)
								if bottom < ref - 0.5 and not worst then
									worst = string.format(
										"air below the floor at %.0f, %.0f (%.1f under)",
										x,
										z,
										ref - bottom
									)
								end
							end
						end
					end
				end
			end
			if worst then
				table.insert(bad, `{t.id}: {worst}`)
			end
		end
		if #bad > 0 then
			error(table.concat(bad, "\n"))
		end
	end)

	it("answers the floor over the passage and the hall, nothing before the mouth", function()
		for _, t in all() do
			local mid = CaveTunnel.at(t, t.len / 2)
			expect(math.abs((CaveTunnel.floorOf(t, mid.x, mid.z) or math.huge) - mid.y) < 1e-6).toBe(true)
			expect(CaveTunnel.floorOf(t, t.hall.x, t.hall.z)).toBe(t.hall.y)
			local bx, bz = CaveTunnel.toWorld(t.mouth.x, t.mouth.z, t.mouth.rot, 0, -2)
			expect(CaveTunnel.floorOf(t, bx, bz)).toBe(nil)
			local box = CaveTunnel.bounds(t)
			expect(t.hall.x - t.hall.r >= box[1] and t.hall.x + t.hall.r <= box[3]).toBe(true)
		end
	end)

	it("tells the floor under the rock inside every passage and hall (fall rescue, click-to-walk, snow)", function()
		for _, t in all() do
			local y0 = floorsOf(t.map)[t.id]
			local mid = CaveTunnel.at(t, t.len / 2)
			local f, roof = MapTerrain.tunnelFloor(t.map, mid.x, mid.z)
			expect(f ~= nil and math.abs(f - (y0 + mid.y)) < 1e-6).toBe(true)
			expect(roof).toBe(t.h)
			local hf, hroof = MapTerrain.tunnelFloor(t.map, t.hall.x, t.hall.z)
			expect(hf ~= nil and math.abs(hf - (y0 + t.hall.y)) < 1e-6).toBe(true)
			expect(hroof).toBe(t.hall.h)
			local bx, bz = CaveTunnel.toWorld(t.mouth.x, t.mouth.z, t.mouth.rot, 0, -4)
			expect((MapTerrain.tunnelFloor(t.map, bx, bz))).toBe(nil)
		end
		expect((MapTerrain.tunnelFloor("city", 0, 0))).toBe(nil)
	end)

	it("keeps rock over the passage and the hall", function()
		local least = TunnelCover.ROOF - TunnelCover.NOISE - 1.5
		local bad = {}
		for _, t in all() do
			local y0 = floorsOf(t.map)[t.id]
			local s = t.front + 8
			while s <= t.len do
				local p = CaveTunnel.at(t, s)
				local over = assert(MapTerrain.height(t.map, p.x, p.z)) - (y0 + p.y + t.h)
				if over < least then
					table.insert(bad, string.format("%s: %.1f of rock over the passage at %.0f", t.id, over, s))
				end
				s += 2
			end
			local hall = t.hall
			for a = 0, 330, 30 do
				for _, k in { 0, 0.45, 0.85 } do
					local d = hall.r * k
					local x, z = hall.x + math.cos(math.rad(a)) * d, hall.z + math.sin(math.rad(a)) * d
					local dome = (hall.h - hall.r) + math.sqrt(hall.r ^ 2 - d ^ 2)
					local over = assert(MapTerrain.height(t.map, x, z)) - (y0 + hall.y + dome)
					if over < least then
						table.insert(
							bad,
							string.format("%s: %.1f of rock over the hall at %d deg, %.0f", t.id, over, a, d)
						)
					end
				end
			end
		end
		if #bad > 0 then
			error(table.concat(bad, "\n"))
		end
	end)

	it("lays the way down evenly: an easy ramp, or steps of one rise inside it", function()
		for _, t in all() do
			local s = 0
			while s < t.len do
				local slope = math.abs(CaveTunnel.floorAt(t, s + 1) - CaveTunnel.floorAt(t, s))
				if slope > 0.5 and not t.stairs then
					error(string.format("%s: the floor falls %.2f per stud at %.0f", t.id, slope, s))
				end
				s += 1
			end
			local steps = CaveTunnel.steps(t)
			expect(#steps > 0).toBe(t.stairs)
			local prev = 0
			for i, st in steps do
				expect(st[1] >= t.ramp[1] - 1e-6 and st[1] <= t.ramp[2] + 1e-6).toBe(true)
				expect(prev - st[2] > 0.8 and prev - st[2] < 1.3).toBe(true)
				if i > 1 then
					expect(st[1] - steps[i - 1][1] > 1.5).toBe(true)
				end
				prev = st[2]
			end
			if #steps > 0 then
				expect(math.abs(steps[#steps][2] + t.down) < 1e-6).toBe(true)
			end
		end
	end)

	it("leaves the way in open from the mouth to the portal: nothing solid, nothing foreign in it", function()
		local bad = {}
		for _, t in all() do
			local y0 = floorsOf(t.map)[t.id]
			local skip = allowed(t)
			local half = { LANE, (LANE_TOP - LANE_FLOOR) / 2, 1 }
			-- along the passage, from before the mouth
			local s = -6
			while s <= t.len do
				local x, z = CaveTunnel.beside(t, math.max(s, 0), 0)
				local p = CaveTunnel.at(t, math.max(s, 0))
				if s < 0 then
					x, z = CaveTunnel.toWorld(t.mouth.x, t.mouth.z, t.mouth.rot, 0, s)
				end
				local y = y0 + CaveTunnel.walkAt(t, math.max(s, 0)) + (LANE_FLOOR + LANE_TOP) / 2
				for _, line in blocking(t.map, x, y, z, t.mouth.rot + p.heading, half, skip) do
					table.insert(bad, `{t.id} passage at {s}: {line}`)
				end
				s += 2
			end
			-- across the hall to the arch's view (Data/Portals.frameKeepOut keeps that and the arch free)
			local px, pz, prot, down = Portals.stand(assert(Portals.get(t.id)))
			local from, to = -t.hall.r * (0.75 + CaveTunnel.PORTAL_IN), -(Portals.ARCH.model.d / 2 + Portals.VIEW.front)
			local x, z = CaveTunnel.toWorld(px, pz, prot, 0, (from + to) / 2)
			for _, line in
				blocking(
					t.map,
					x,
					y0 - down + (LANE_FLOOR + LANE_TOP) / 2,
					z,
					prot,
					{ LANE, (LANE_TOP - LANE_FLOOR) / 2, (to - from) / 2 },
					skip
				)
			do
				table.insert(bad, `{t.id} hall: {line}`)
			end
		end
		if #bad > 0 then
			error(table.concat(bad, "\n"))
		end
	end)

	it("dresses every passage and hall: lights along the way, the hall round its portal", function()
		for _, map in MAPS do
			local gen = assert(WorldGen.get(map))
			local builds: { [string]: any } = {}
			for _, b in gen.all() do
				builds[b.name] = b
			end
			for _, t in CaveTunnel.onMap(map) do
				local passage = builds[`Tunnel_{t.cave}`]
				local hall = builds[`TunnelHall_{t.cave}`]
				if not passage or not hall then
					error(`{t.id}: no dressing (Logic/WorldGen/Tunnel)`)
				end
				expect(#passage.bp.lights >= math.floor((t.len - 13) / 11)).toBe(true)
				expect(#hall.bp.lights >= 4).toBe(true)
				expect(hall.frames).toBe(t.id)
				expect(passage.under and hall.under).toBe(true)
				-- the built steps collide
				local solid = 0
				for _, piece in passage.bp.pieces do
					if piece.col then
						solid += 1
					end
				end
				expect(solid >= #CaveTunnel.steps(t)).toBe(true)
			end
		end
	end)
end)

return nil
