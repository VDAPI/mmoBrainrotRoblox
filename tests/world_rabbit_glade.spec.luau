--!strict
-- Prepared 2026-12-23 (not rated by the owner yet): the Rabbits' Glade of the Meadows (Data/WorldModels rabbit_glade), on
-- the game's first hunting ground. The common rules of a camp are checked by tests/worldmodels.spec.

local Areas = require("../src/shared/Data/Areas/meadows")
local ModelFloor = require("./ModelFloor")
local MonsterStats = require("../src/shared/Logic/MonsterStats")
local Monsters = require("../src/shared/Data/Monsters")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("the Rabbits' Glade (world_rabbit_glade_01, prepared)", function()
	local entry = ModelFloor.entry("rabbit_glade")
	local geo, at = entry.geo, entry.placement.at
	local SCALE = assert(entry.place.scale, "enlarged 2026-12-23")

	local function away(x: number, z: number): number
		return math.sqrt((x - at.x) ^ 2 + (z - at.z) ^ 2)
	end

	it("keeps its glade open and the great burrow at the hill's foot to walk in", function()
		expect(ModelFloor.open(geo, ModelFloor.art(entry, { { 0, -27, 14 } })[1])).toBe(true)
		local feet, why = ModelFloor.walk(geo, ModelFloor.art(entry, { { 0, -64 }, { 0, -10 }, { 0, 6 } }), 0)
		expect(why).toBe("walked")
		expect(math.abs(assert(feet, "the burrow's floor")) < 1).toBe(true)
	end)

	it("winds its path twice round the hill up to the crest", function()
		-- the art's own path (polana-krolikow/build.py ledge): every 15 degrees from its foot
		local way = { { 0, -27 }, { 14, -12 } }
		for k = 0, 48 do
			local a = math.rad(15 * k - 62)
			local r = (39 - 13.6 * 15 * k / 360) * (1 + 0.028 * math.sin(3 * a + 0.5) + 0.02 * math.sin(5 * a + 2))
			table.insert(way, { -2 + r * math.cos(a), 26 + 0.85 * r * math.sin(a) })
		end
		table.insert(way, { 2, 20 })
		local feet, why = ModelFloor.walk(geo, ModelFloor.art(entry, way), 0)
		expect(why).toBe("walked")
		expect((assert(feet, "the crest")) > 41.5 * SCALE).toBe(true)
	end)

	it(
		"lets a player through the gap in the garden's fence, not through its rails, and over the stones in the brook",
		function()
			local _, why = ModelFloor.walk(geo, ModelFloor.art(entry, { { 64, -31 }, { 57, -31 }, { 57, -28 } }), 0)
			expect(why).toBe("walked")
			_, why = ModelFloor.walk(geo, ModelFloor.art(entry, { { 64, -46 }, { 54, -46 } }), 0)
			expect(why ~= "walked").toBe(true)
			local feet
			feet, why = ModelFloor.walk(
				geo,
				ModelFloor.art(
					entry,
					{ { -22, -21 }, { -26.6, -21.2 }, { -29.6, -20.6 }, { -32.8, -21.2 }, { -36, -20.8 } }
				),
				0
			)
			expect(why).toBe("walked")
			expect(math.abs((assert(feet, "the last stone")) - 0.35 * SCALE) < 0.1).toBe(true)
		end
	)

	it(
		"stands off the first hour's places: the frosted carcass, the respawn point, the arrival and the road",
		function()
			for _, a in Areas.questAnchors :: { any } do
				if a.id == "frost_carcass" then
					expect(away(a.x, a.z) > 120).toBe(true)
				end
			end
			expect(away(-700, 30) > 160).toBe(true)
			for _, area in Areas.areas do
				if area.id == "meadows_rabbitfields" then
					expect(area.arrive.x).toBe(-672)
					expect(area.arrive.z).toBe(0)
					expect(away(area.arrive.x, area.arrive.z) > 180).toBe(true)
				end
			end
		end
	)

	it("is the seat of the King of the Rabbits, a real Elite that starts no fight (2026-12-26)", function()
		local king = nil
		for _, s in Spawns.byMap.meadows do
			if s.id == "rabbit_glade_elite" then
				king = s
			end
			-- nowhere else: a king leads no pack
			if s.variant ~= "normal" and s.id ~= "rabbit_glade_elite" then
				expect(`{s.id} {s.monster == "rabbit"}`).toBe(`{s.id} false`)
			end
		end
		local at = assert(king, "the king")
		expect(`{at.monster} {at.variant}`).toBe("rabbit elite")
		local def = assert(Monsters.get("rabbit"), "rabbit")
		expect(def.passive).toBe(true)
		expect(Monsters.variantsOf(def)).toEqual({ "normal", "elite" })
		local mine = MonsterStats.compute(def, at.level.max, "elite")
		local wolf = MonsterStats.compute(assert(Monsters.get("wolf"), "wolf"), at.level.max, "elite")
		expect(mine.maxHp).toBe(wolf.maxHp)
		expect(mine.attack < wolf.attack).toBe(true)
		-- about a player's height with his ears, not a rabbit a quarter larger
		expect(Monsters.sizeOf(def, "elite") / def.size > 2).toBe(true)
	end)

	it("is the rabbits' home; the ground has rabbits enough for the first hunt and its wolves", function()
		local kinds, camp = {}, nil
		for _, s in Spawns.byMap.meadows do
			if s.areaId == "meadows_rabbitfields" then
				if s.role == "camp" then
					camp = s
				end
				for _, kind in s.members do
					kinds[kind] = (kinds[kind] or 0) + 1
				end
			end
		end
		expect((assert(camp, "the camp") :: any).kind).toBe("rabbit")
		expect((kinds.rabbit or 0) >= 12).toBe(true)
		expect((kinds.wolf or 0) >= 12).toBe(true)
	end)
end)
