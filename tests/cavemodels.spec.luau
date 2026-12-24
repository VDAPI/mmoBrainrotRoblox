--!strict
-- jaskinie-R01: the caves' Blender rooms (Data/CaveModels, Logic/CaveModels): the frame of a placement (never a mirror
-- image), the Builds they replace, what the players and monsters need kept free, the light and the number of meshes.

local fs = require("@lune/fs")

local CaveKit = require("../src/shared/Logic/CaveDress/Kit")
local CaveModels = require("../src/shared/Logic/CaveModels")
local CavePlan = require("../src/shared/Logic/CavePlan")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local Caves = require("../src/shared/Data/Areas/Caves")
local Data = require("../src/shared/Data/CaveModels")
local Maps = require("../src/shared/Data/Maps")
local MapLooks = require("../src/shared/Data/MapLooks")
local Test = require("./Test")
local WorldGen = require("../src/shared/Logic/WorldGen")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- Meshes a cave may hold: all of them, and at low detail (without `fine`)
local MESHES, MESHES_LOW = 500, 495

local function close(a: number, b: number)
	if math.abs(a - b) > 0.01 then
		error(`{a} is not {b}`, 2)
	end
end

local function luminance(hex: string): number
	local function linear(at: number): number
		local c = (tonumber(string.sub(hex, at, at + 1), 16) or 0) / 255
		return if c <= 0.04045 then c / 12.92 else ((c + 0.055) / 1.055) ^ 2.4
	end
	return 0.2126 * linear(2) + 0.7152 * linear(4) + 0.0722 * linear(6)
end

describe("Cave models: the frame", function()
	it("turns a model point as the preview did (known points)", function()
		local place = { model = "x", p = { 10, 1, 20 }, rot = 0, s = { 1, 2, 3 } } :: any
		-- Blender x stays the map's x, z is up, y goes to -z
		local x, y, z = CaveModels.point(place, { 1, 1, 1 })
		close(x, 11)
		close(y, 4)
		close(z, 18)
		-- a quarter turn as CFrame.Angles(0, 90, 0): map x -> -z, map z -> x
		place.rot = 90
		x, y, z = CaveModels.point(place, { 1, 1, 1 })
		close(x, 8)
		close(z, 19)
	end)

	it("agrees with the frame of Util/TownModels: pos() turned by yaw, no mirror image", function()
		for _, map in Data.maps do
			for _, place in map.place do
				local a = math.rad(CaveModels.yaw(place))
				local c, s = math.cos(a), math.sin(a)
				for _, p in { { 3, 0, 0 }, { 0, 5, 0 }, { -2, 7, 4 } } do
					-- TownModels.pos of the scaled point, then CFrame.Angles(0, yaw, 0)
					local px, py, pz = -p[1] * place.s[1], p[3] * place.s[3], p[2] * place.s[2]
					local x, y, z = CaveModels.point(place, p)
					close(x, place.p[1] + px * c + pz * s)
					close(y, place.p[2] + py)
					close(z, place.p[3] - px * s + pz * c)
				end
			end
		end
	end)

	it("faces the hideout's gate into its room (its lanterns nearer the middle than its back)", function()
		local map = Data.maps.meadows_hideout
		local gate = map.place[1]
		expect(gate.model).toBe("cave_smugglers_gate_01")
		local room = assert(CaveTerrain.get("meadows_hideout")).rooms[1]
		local function far(p: { number }): number
			local x, _, z = CaveModels.point(gate, p)
			return math.sqrt((x - room.x) ^ 2 + (z - room.z) ^ 2)
		end
		expect(far({ 0, -6, 0 }) < far({ 0, 6, 0 })).toBe(true)
	end)

	it("scales a mesh along its own axes", function()
		local place = { model = "x", p = { 0, 0, 0 }, rot = 30, s = { 2, 3, 4 } } :: any
		local x, y, z = CaveModels.size(place, { s = { 1, 10, 100 } } :: any)
		close(x, 2)
		close(y, 400)
		close(z, 30)
	end)
end)

describe("Cave models: the data", function()
	it("knows every model and paint, and names every mesh once", function()
		local seen: { [string]: boolean } = {}
		for name, model in Data.models do
			for _, mesh in model.meshes do
				expect(seen[mesh.n]).toBe(nil)
				seen[mesh.n] = true
				expect(string.sub(mesh.n, 1, #name + 1)).toBe(`{name}_`)
			end
		end
		for id, map in Data.maps do
			for _, place in map.place do
				if not Data.models[place.model] then
					error(`{id}: no model {place.model}`)
				end
				expect(place.paint == nil or map.paints[place.paint] ~= nil).toBe(true)
			end
		end
	end)

	it("tells the meshes of a map apart by the 50 characters the 3D import leaves of a name", function()
		for id, map in Data.maps do
			local whole: { [string]: string } = {}
			for _, place in map.place do
				for _, mesh in CaveModels.model(place.model).meshes do
					local short = string.sub(mesh.n, 1, 50)
					if whole[short] and whole[short] ~= mesh.n then
						error(`{id}: {mesh.n} and {whole[short]} are one name after the import`)
					end
					whole[short] = mesh.n
				end
			end
		end
	end)

	it("paints a rock's layers in the cave's colours, the rest in its own", function()
		local map = Data.maps.meadows_cave
		for _, place in map.place do
			local rock = string.find(place.model, "cave_rock_", 1, true) ~= nil
			for _, mesh in CaveModels.model(place.model).meshes do
				local look = CaveModels.look(map, place, mesh)
				if rock then
					expect(look).toEqual((map.paints[place.paint :: number] :: any)[mesh.part])
				else
					expect(look.color).toBe(mesh.color)
				end
			end
		end
	end)

	it("gives bare bones and paper a grain and dims only what is bright", function()
		expect(CaveModels.material("bone", "SmoothPlastic")).toBe("Limestone")
		expect(CaveModels.material("beast_bone", "SmoothPlastic")).toBe("Limestone")
		expect(CaveModels.material("hole", "SmoothPlastic")).toBe("SmoothPlastic")
		expect(CaveModels.material("bone", "Neon")).toBe("Neon")
		local r, g, b = CaveModels.tone(0.8, 0.7, 0.6, "Limestone")
		expect(r < 0.65 and r > 0.6).toBe(true)
		expect(math.abs(g / r - 0.7 / 0.8) < 1e-6 and math.abs(b / r - 0.6 / 0.8) < 1e-6).toBe(true)
		expect((CaveModels.tone(0.4, 0.3, 0.2, "Slate"))).toBe(0.4)
		expect((CaveModels.tone(1, 0.9, 0.5, "Neon"))).toBe(1)
	end)

	it("replaces Builds that exist, by every name of the list", function()
		local source = ""
		-- one a line: every cave's commit goes in alone
		local themes = {
			"Smugglers",
			"Grotto",
			"Warren",
			"Moss",
			"Den",
			"Barrow",
			"Crypt",
			"Heart",
			"Hold",
			"Mine",
			"Lair",
			"Forge",
		}
		for _, theme in themes do
			source ..= fs.readFile(`src/shared/Logic/CaveDress/{theme}.luau`)
		end
		for id, map in Data.maps do
			local gen = assert(WorldGen.get(id))
			local all = gen.all()
			for _, entry in map.replaces do
				local found = false
				for _, build in all do
					found = found or CaveModels.replaces({ replaces = { entry } } :: any, build.name)
				end
				-- (a lantern the theme leaves out where the floor is taken still has its name in the source)
				if not found and not string.find(source, `"{entry}"`, 1, true) then
					error(`{id}: no Build {entry}`)
				end
			end
			local left: { [string]: boolean } = {}
			for _, build in CaveModels.skip(id, all) do
				left[build.name] = true
			end
			-- (the boss halls have no veins: tests/bosshalls.spec)
			expect(left.OreVeins).toBe(if Caves.get(id) then true else nil)
			expect(#CaveModels.skip("duskwood", all)).toBe(#all)
		end
	end)

	it("keeps the number of meshes within the budget", function()
		for id, map in Data.maps do
			local all, low = 0, 0
			for _, place in map.place do
				local n = #CaveModels.model(place.model).meshes
				all += n
				low += if place.fine then 0 else n
			end
			if all > MESHES or low > MESHES_LOW then
				error(`{id}: {all} meshes, {low} at low detail`)
			end
		end
	end)

	it("keeps the cave readable in the models' light and names real ground colours", function()
		for id, map in Data.maps do
			local l = CaveModels.lighting(id, assert(Maps.get(id)).lighting)
			expect(l.brightness >= 0.8).toBe(true)
			expect(luminance(l.ambient) >= 0.10).toBe(true)
			expect(luminance(l.outdoorAmbient) >= 0.06).toBe(true)
			expect(l.fogEnd >= 380).toBe(true)
			expect(l.atmosphere.density <= 0.42 and l.atmosphere.haze <= 0.4).toBe(true)
			for name in map.terrainColors do
				-- a colour the next map puts back (WorldController.applyTerrainColors)
				expect(MapLooks.TERRAIN_COLORS[name] ~= nil).toBe(true)
			end
		end
	end)
end)

describe("Cave models: the rooms' soft lights", function()
	it("hang in the open air over the middle of every room of the caves that ask for them", function()
		local n = 0
		for id, map in Data.maps do
			local T = assert(CaveTerrain.get(id))
			local fills = CaveModels.fills(id)
			local want = 0
			for _, room in T.rooms do
				want += if room.role ~= "niche" and room.r >= CaveModels.FILL.great then 3 else 1
			end
			expect(`{id} {#fills}`).toBe(`{id} {if map.fill then want else 0}`)
			for _, l in fills do
				n += 1
				local c = T.column(l.p[1], l.p[3])
				expect(`{id} {c.open and l.p[2] > c.floor + 5 and l.p[2] < c.ceiling}`).toBe(`{id} true`)
				expect(l.range <= 60).toBe(true)
			end
		end
		expect(n > 40).toBe(true)
	end)
end)

describe("Cave models: the collision", function()
	it("leaves the fighting cores, spawners, exits, gates and ore veins free", function()
		local bad = {}
		for id in Data.maps do
			local T = assert(CaveTerrain.get(id))
			local env = CaveKit.env(id)
			local nodes = assert(WorldGen.get(id)).nodes()
			for _, box in CaveModels.solids(id) do
				local function check(what: string, x: number, z: number, r: number)
					if CaveModels.distance(box, x, z) < r then
						table.insert(bad, `{id} {box.model} at {box.x // 1}, {box.z // 1}: {what}`)
					end
				end
				for i, room in T.rooms do
					-- (Vaelgrath's braziers are part of his fight: tests/bosshalls.spec)
					if room.core > 0 and box.model ~= "cave_vaelgrath_kosz_01" then
						check(`core {i}`, room.x, room.z, room.core - 0.5)
					end
				end
				for _, q in env.spawners :: { any } do
					check("spawner", q.x, q.z, q.r)
				end
				for _, q in env.keep :: { any } do
					check("exit, respawn or gate", q.x, q.z, q.r - 0.5)
				end
				for _, node in nodes do
					check("ore vein", node.x, node.z, 2.5)
				end
			end
		end
		if #bad > 0 then
			error(table.concat(bad, "; "))
		end
	end)

	-- A walk over the floor in 2-stud steps from the exit, with room for a big monster (3 studs to every box); to the
	-- ore veins, in nooks behind the huts, with room for a player.
	it("leaves a way from the exit to every spawner, gate, vein and quest anchor", function()
		local STEP, MONSTER, PLAYER = 2, 3, 1.6
		for id in Data.maps do
			if not Caves.get(id) then
				continue -- a boss hall: one open arena (tests/bosshalls.spec)
			end
			local T = assert(CaveTerrain.get(id))
			local half = T.HALF
			local n = math.floor(half * 2 / STEP)
			local function blockedFor(room: number): { [number]: boolean }
				local blocked: { [number]: boolean } = {}
				for _, box in CaveModels.solids(id) do
					local reach = math.sqrt(box.sx ^ 2 + box.sz ^ 2) / 2 + room
					for i = math.floor((box.x - reach + half) / STEP), math.ceil((box.x + reach + half) / STEP) do
						for j = math.floor((box.z - reach + half) / STEP), math.ceil((box.z + reach + half) / STEP) do
							if CaveModels.distance(box, i * STEP - half, j * STEP - half) < room then
								blocked[i * (n + 1) + j] = true
							end
						end
					end
				end
				return blocked
			end
			local function walk(blocked: { [number]: boolean }): { [number]: boolean }
				local env = CaveKit.env(id)
				local start = (env.keep :: { any })[1]
				local si, sj = math.floor((start.x + half) / STEP + 0.5), math.floor((start.z + half) / STEP + 0.5)
				local seen: { [number]: boolean } = {}
				local todo = {}
				for di = -4, 4 do
					for dj = -4, 4 do
						table.insert(todo, (si + di) * (n + 1) + sj + dj)
					end
				end
				while #todo > 0 do
					local key = table.remove(todo) :: number
					if seen[key] or blocked[key] then
						continue
					end
					local i, j = key // (n + 1), key % (n + 1)
					if i < 0 or i > n or j < 0 or j > n or not T.floor(i * STEP - half, j * STEP - half) then
						continue
					end
					seen[key] = true
					table.insert(todo, key + 1)
					table.insert(todo, key - 1)
					table.insert(todo, key + n + 1)
					table.insert(todo, key - n - 1)
				end
				return seen
			end
			local free, monster, player = walk({}), walk(blockedFor(MONSTER)), walk(blockedFor(PLAYER))
			local function near(seen: { [number]: boolean }, x: number, z: number): boolean
				local pi, pj = math.floor((x + half) / STEP + 0.5), math.floor((z + half) / STEP + 0.5)
				for di = -3, 3 do
					for dj = -3, 3 do
						if seen[(pi + di) * (n + 1) + pj + dj] then
							return true
						end
					end
				end
				return false
			end
			local env = CaveKit.env(id)
			local goals: { { x: number, z: number, what: string } } = {}
			for _, q in env.spawners :: { any } do
				table.insert(goals, { x = q.x, z = q.z, what = "spawner" })
			end
			for _, q in env.keep :: { any } do
				table.insert(goals, { x = q.x, z = q.z, what = "exit, respawn or gate" })
			end
			for _, node in assert(WorldGen.get(id)).nodes() do
				table.insert(goals, { x = node.x, z = node.z, what = "ore vein" })
			end
			for _, a in CavePlan.anchors(assert(Caves.get(id))) do
				table.insert(goals, { x = a.x, z = a.z, what = `anchor {a.id}` })
			end
			expect(#goals > 5).toBe(true)
			for _, g in goals do
				if near(free, g.x, g.z) and not near(if g.what == "ore vein" then player else monster, g.x, g.z) then
					error(`{id}: no way to the {g.what} at {g.x // 1}, {g.z // 1}`)
				end
			end
		end
	end)
end)
