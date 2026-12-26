--!strict
-- 2026-12-26: the landmark models are placed while the regions are still being built (Logic/ModelOrder,
-- World/WorldModelWriter.run, World/WorldBuilder.buildLate).

local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect

local Maps = require("../src/shared/Data/Maps")
local ModelOrder = require("../src/shared/Logic/ModelOrder")
local RegionTerrain = require("../src/shared/Logic/RegionTerrain")
local TunnelWay = require("../src/shared/Logic/TunnelWay")
local WorldLayout = require("../src/shared/Data/WorldLayout")
local WorldModels = require("../src/shared/Logic/WorldModels")

local HOME = { { x = 0, z = 0 } }

describe("ModelOrder", function()
	it("takes the nearest whose ground is done, and keeps the order of those that share ground", function()
		local spots = { { x = 100, z = 0, r = 20 }, { x = 110, z = 0, r = 20 }, { x = 30, z = 0, r = 10 } }
		local after = ModelOrder.after(spots)
		expect(#after[1]).toBe(0)
		expect(after[2][1]).toBe(1)
		expect(#after[3]).toBe(0)
		local i, d = ModelOrder.next(spots, after, {}, {}, HOME)
		expect(i).toBe(3)
		expect(d).toBe(20)
		-- the second is nearer to a player behind it, but stands on what the first leaves
		expect((ModelOrder.next(spots, after, {}, {}, { { x = 200, z = 0 } }))).toBe(1)
		expect((ModelOrder.next(spots, after, { true }, {}, { { x = 200, z = 0 } }))).toBe(2)
		-- a step still to come over the first keeps both back
		local unbuilt = { { x1 = 60, z1 = -10, x2 = 85, z2 = 10 } }
		expect((ModelOrder.next(spots, after, { [3] = true }, unbuilt, HOME))).toBe(nil)
	end)

	it("places every model of the world, most of them before the last region stands", function()
		local entries = WorldModels.active(true)
		local spots = {}
		for i, entry in entries do
			spots[i] = ModelOrder.spot(entry)
			expect(spots[i].r > 12 and spots[i].r < 1100).toBe(true) -- (the volcano on the horizon is the largest)
		end
		local after = ModelOrder.after(spots)
		local left: { { id: string, rect: ModelOrder.Rect } } = {}
		for _, id in WorldLayout.PROTO_OPEN do
			local map, at, T = assert(Maps.get(id)), Maps.origin(id) :: any, RegionTerrain.get(id) :: any
			if map.buildLate then
				local half = math.max(map.size.x / 2, if T.rim then T.HALF else 0) + T.shape.writer.margin
				table.insert(
					left,
					{ id = id, rect = { x1 = at.x - half, z1 = at.z - half, x2 = at.x + half, z2 = at.z + half } }
				)
			end
		end
		expect(#left > 0).toBe(true)
		local done: { [number]: boolean } = {}
		local count = 0
		local function place(unbuilt: { ModelOrder.Rect })
			while true do
				local i = ModelOrder.next(spots, after, done, unbuilt, HOME)
				if not i then
					break
				end
				for _, j in after[i] do
					expect(done[j]).toBe(true)
				end
				done[i] = true
				count += 1
			end
		end
		local stages = {}
		while true do
			local unbuilt = table.clone(TunnelWay.grounds(true)) :: { ModelOrder.Rect }
			for _, l in left do
				table.insert(unbuilt, l.rect)
			end
			place(unbuilt)
			table.insert(stages, count)
			if #left == 0 then
				break
			end
			table.remove(left, 1)
		end
		expect(stages[1] >= #entries * 0.4).toBe(true) -- before the first late region
		expect(count >= #entries * 0.9).toBe(true)
		place({})
		expect(count).toBe(#entries)
	end)
end)
