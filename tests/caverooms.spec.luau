--!strict
-- Audit "Jaskinie" (owner 2026-12-15): the rooms of the caves as the player sees them (Logic/CaveRooms: names in both
-- languages, ★★ only in the two Elite II rooms, the same rooms as the spawners), the rope back from the deepest room
-- (P4), one loop corridor in every generated cave (P4), even monster density (P5), the PvP level gap in red zones (P3)
-- and the renamed Elite II (no "bloody" names).

local fs = require("@lune/fs")

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local CaveGen = require("../src/shared/Logic/CaveGen")
local CaveRooms = require("../src/shared/Logic/CaveRooms")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local PvpRules = require("../src/shared/Logic/PvpRules")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local pl = fs.readFile("src/shared/Data/Localization/pl.luau")
local en = fs.readFile("src/shared/Data/Localization/en.luau")
local function has(text: string, key: string): boolean
	return string.find(text, `["{key}"]`, 1, true) ~= nil
end

describe("Cave rooms (audit Jaskinie P1)", function()
	it("names every room of every cave in both languages", function()
		for _, cave in Areas.caves.list do
			for _, room in CaveRooms.list(cave) do
				if not has(pl, room.nameKey) or not has(en, room.nameKey) then
					error(`missing {room.nameKey}`)
				end
			end
		end
	end)

	it("marks ★★ exactly the rooms of the two Elite II spawners", function()
		for _, cave in Areas.caves.list do
			local marked = 0
			for _, room in CaveRooms.list(cave) do
				marked += if room.elite2 then 1 else 0
			end
			expect(`{cave.id} {marked}`).toBe(`{cave.id} 2`)
			for _, s in AreaSpawns.cave(cave) do
				if s.variant == "elite2" then
					local room = CaveRooms.at(cave, s.position.x, s.position.z)
					expect(room ~= nil and room.elite2).toBe(true)
				end
			end
		end
	end)

	it("finds the room of a point and nothing in the rock", function()
		local cave = assert(Areas.caves.get("meadows_hideout"))
		local first = CaveRooms.list(cave)[1]
		expect((CaveRooms.at(cave, first.x, first.z) :: any).index).toBe(1)
		expect(CaveRooms.at(cave, 10000, 10000)).toBeNil()
	end)
end)

describe("Cave rooms after a teleport", function()
	it("leaves the old room at once when the player lands in another one", function()
		for _, cave in Areas.caves.list do
			local rooms = CaveRooms.list(cave)
			local first, last = rooms[1], rooms[#rooms]
			expect(CaveRooms.within(first, first.x, first.z, 10)).toBe(true)
			expect(CaveRooms.within(first, first.x + first.r + 9, first.z, 10)).toBe(true)
			expect(CaveRooms.within(first, last.x, last.z, 10)).toBe(false)
			expect(assert(CaveRooms.at(cave, last.x, last.z)).index).toBe(last.index)
		end
	end)
end)

describe("Cave ways (audit Jaskinie P4)", function()
	it("hangs the rope back on open floor in the deepest fighting room of every cave", function()
		for _, cave in Areas.caves.list do
			local spot = CaveRooms.shortcut(cave)
			if not spot then
				error(`no rope in {cave.id}`)
			end
			local deepest = AreaSpawns.elite2Rooms(cave)
			local d = math.sqrt((spot.x - deepest.x) ^ 2 + (spot.z - deepest.z) ^ 2)
			expect(d < deepest.r).toBe(true)
			expect(MapTerrain.walkable(cave.id, spot.x, spot.z, 4)).toBe(true)
		end
	end)

	it("closes one loop in every generated cave without touching its rooms", function()
		for _, cave in Areas.caves.list do
			if cave.seed then
				local plan = CaveGen.generate(cave.seed)
				-- a tree of n rooms has n - 1 corridors: one more is the loop
				expect(`{cave.id} {#plan.corridors}`).toBe(`{cave.id} {#plan.rooms}`)
				local loop = plan.corridors[#plan.corridors]
				expect(plan.rooms[1].x ~= loop.ax or plan.rooms[1].z ~= loop.az).toBe(true)
			end
		end
	end)
end)

describe("Cave density (audit Jaskinie P5)", function()
	it("keeps 0.35-0.45 normal monsters per 1000 studs² of fighting rooms in every cave", function()
		for _, cave in Areas.caves.list do
			local rooms = AreaSpawns.caveRooms(cave)
			local last = if cave.boss then #rooms - 1 else #rooms
			local area = 0
			for i = 2, last do
				area += math.pi * rooms[i].r ^ 2
			end
			local n = 0
			for _, s in AreaSpawns.cave(cave) do
				n += if s.variant == "normal" then s.count else 0
			end
			local density = n / (area / 1000)
			if density < 0.35 or density > 0.45 then
				error(`{cave.id}: {density}`)
			end
		end
	end)
end)

describe("Red zone level gap (audit Jaskinie P3)", function()
	it("keeps players 15+ levels apart from fighting in a red zone, both ways; near levels still fight", function()
		local strong = { pvpEnabled = false, level = 40 }
		local weak = { pvpEnabled = false, level = 25 }
		local near = { pvpEnabled = false, level = 26 }
		local ok, reason = PvpRules.canAttack(strong, weak, { zone = "red" })
		expect(ok).toBe(false)
		expect(reason).toBe("pvp.deny.levelGap")
		expect((PvpRules.canAttack(weak, strong, { zone = "red" }))).toBe(false)
		expect((PvpRules.canAttack(strong, near, { zone = "red" }))).toBe(true)
		-- unknown levels: no check (as before)
		expect((PvpRules.canAttack({ pvpEnabled = false }, weak, { zone = "red" }))).toBe(true)
		-- yellow zones keep their own rule (both toggles)
		expect((PvpRules.canAttack({ pvpEnabled = true, level = 90 }, { pvpEnabled = true, level = 10 }, {
			zone = "yellow",
		}))).toBe(true)
		expect(has(pl, "pvp.deny.levelGap") and has(en, "pvp.deny.levelGap")).toBe(true)
	end)

	it("the client's enemy test reads the same gap", function()
		local seen = { zone = "red", pvpEnabled = false, myPvp = false, level = 10, myLevel = 60 }
		expect(PvpRules.hostile(seen :: any)).toBe(false)
		-- 2026-12-15 pvp_ochrona: 10+ levels below is out of reach anyway (Config.PvpProtection.gap) unless provoked
		seen.level = 52
		expect(PvpRules.hostile(seen :: any)).toBe(true)
	end)
end)

describe("Elite II names (audit Jaskinie)", function()
	it("calls the smugglers' Elite II Ruben Szrama / Ruben the Scar", function()
		expect(string.find(pl, `["monster.bandit.elite2"] = "Ruben Szrama"`, 1, true) ~= nil).toBe(true)
		expect(string.find(en, `["monster.bandit.elite2"] = "Ruben the Scar"`, 1, true) ~= nil).toBe(true)
	end)
end)
