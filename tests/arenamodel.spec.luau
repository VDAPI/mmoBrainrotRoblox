--!strict
-- 2026-12-16: the arena building from Blender (art/zespol/pvp/arena, tools/kit/arena_model.py) in the city and on the
-- arena server (Data/Town/models.luau "arena", World/Layouts/arena_pit). Until its meshes are uploaded the Ristalle
-- stays; these check the data the model brings with it.

local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Town = require("../src/shared/Data/Town")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local ArenaPit = require("../src/shared/Data/ArenaPit")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local SAND = 40 -- half the sand (80 studs)

local function arena(): any
	return assert(Town.model("arena"), "no arena model")
end

describe("Arena building (Blender model)", function()
	it("sits on the Ristalle's sand, the duel starts on the fighters' gate axis", function()
		local model = arena()
		expect(model.geo.model).toBe("city_arena_01")
		local a = Town.city.arena
		expect(a.x).toBe(model.x)
		expect(a.z).toBe(model.z)
		expect(a.half).toBe(SAND)
		for _, p in a.duel do
			local bx, by = ModelFrame.toLocal(model, p[1], p[2])
			-- Blender Y is the fighters' axis (the gates k=2,6), 25 studs from the centre
			expect(math.abs(bx) < 1e-6).toBe(true)
			expect(math.abs(math.abs(by) - 25) < 1e-6).toBe(true)
		end
		-- the arena server's starts are the same +-25 on its X
		for _, mode in { "arena", "tournament" } do
			for _, field in ArenaPit.layout(mode).fields do
				for _, s in field.starts do
					expect(math.abs(s[1])).toBe(25)
					expect(s[2]).toBe(0)
				end
			end
		end
	end)

	it("lets the way out and the arrival stand on open ground outside the building", function()
		local model = arena()
		local a = Town.city.arena
		expect(TownModels.inCore(a.exit[1], a.exit[2])).toBe(false)
		expect(TownTerrain.isOpen(a.exit[1], a.exit[2])).toBe(true)
		local ax, az = TownModels.arrive(model)
		expect(TownModels.inCore(ax, az)).toBe(false)
	end)

	it("collides with simple parts: the floor under the sand, four pillars as cover, the stands", function()
		local geo = arena().geo
		local floor, piers, ramps = false, 0, 0
		for _, c in geo.collide do
			expect(c.kind == "box" or c.kind == "ramp" or c.kind == "cyl").toBe(true)
			if c.kind == "box" and c.x[1] <= -SAND and c.x[2] >= SAND and c.y[1] <= -SAND and c.y[2] >= SAND then
				floor = floor or c.z[2] == 0
			elseif c.kind == "cyl" and c.r < 3 then
				expect(math.abs(c.c[1])).toBe(14)
				expect(math.abs(c.c[2])).toBe(9)
				expect(c.z[2] > 6).toBe(true) -- taller than a player: cover
				piers += 1
			elseif c.kind == "ramp" then
				ramps += 1
			end
		end
		expect(floor).toBe(true)
		expect(piers).toBe(4)
		expect(ramps >= 8).toBe(true) -- the stands, one wedge per side or more
		-- nothing solid on the starts or on the fighters' gate passages
		for _, c in geo.collide do
			if c.kind == "cyl" then
				for _, s in { { 0, 25 }, { 0, -25 } } do
					expect(math.sqrt((s[1] - c.c[1]) ^ 2 + (s[2] - c.c[2]) ^ 2) > c.r + 3).toBe(true)
				end
			end
		end
	end)

	it("leaves the arena server's ways out between the gate statues, off the building", function()
		local geo = arena().geo
		for _, mode in { "arena", "tournament" } do
			for _, field in ArenaPit.layout(mode).fields do
				-- the exit is field-relative; the arena server turns the model like the city (rot 270)
				local bx, by = ModelFrame.toLocal({ x = 0, z = 0, y = 0, rot = 270 }, field.exit[1], field.exit[2])
				for _, c in geo.collide do
					if c.kind == "box" and not c.yaw then
						local inside = bx > c.x[1] and bx < c.x[2] and by > c.y[1] and by < c.y[2] and c.z[2] > 0
						expect(inside).toBe(false)
					end
				end
				expect(math.abs(bx) > 70).toBe(true)
			end
		end
	end)

	it("keeps its lights within the budget", function()
		local geo = arena().geo
		expect(#geo.lights <= 8).toBe(true)
		for _, l in geo.lights do
			expect(l.range <= 24).toBe(true)
		end
	end)

	it("places its statues from one shared mesh per class", function()
		local geo = arena().geo
		local kinds = assert(geo.statueModels, "arena geometry has statue models")
		local statues = assert(geo.statues, "arena geometry has statues")
		expect(#statues).toBe(56)
		local used: { [string]: number } = {}
		for _, s in statues do
			local kind = assert(kinds[s.class], s.class)
			expect(string.match(kind.model, "^city_arena%l+_01$") ~= nil).toBe(true)
			expect(s.height > 0 and s.height <= kind.built).toBe(true)
			used[s.class] = (used[s.class] or 0) + 1
			-- 2026-12-23 (miasto-lzejsze): the eight figures before the gates are the full ones, the niches' the light ones
			local small = TownModels.smallStatue(kind, s.height)
			expect(small ~= nil).toBe(s.height < 5)
			if small then
				expect(small.model).toBe((string.gsub(kind.model, "_01$", "_lt_01")))
				expect(math.abs(small.height - kind.height) < 0.5).toBe(true)
			end
		end
		for _, cls in { "warrior", "mage", "hunter", "cleric" } do
			expect((used[cls] or 0) > 0).toBe(true)
		end
		expect(assert(geo.statueColors).posag_braz ~= nil).toBe(true)
	end)
end)
