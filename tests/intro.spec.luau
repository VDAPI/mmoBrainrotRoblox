--!strict
-- start-R02 sceny: the intro moments' rules (Logic/Cutscenes: fresh characters, the flight's path and legs, the omen's
-- spot) and data (Data/Cutscenes.INTRO).

local Areas = require("../src/shared/Data/Areas")
local CutsceneData = require("../src/shared/Data/Cutscenes")
local Cutscenes = require("../src/shared/Logic/Cutscenes")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("intro moments", function()
	it("owes the intro only to a character that has not played", function()
		expect(Cutscenes.isFresh({ level = 1, exp = 0, quests = { mainDone = 0 } })).toBe(true)
		expect(Cutscenes.isFresh({ level = 1, exp = 5, quests = {} })).toBe(false)
		expect(Cutscenes.isFresh({ level = 2, exp = 0, quests = {} })).toBe(false)
		expect(Cutscenes.isFresh({ level = 1, exp = 0, quests = { mainLast = "arrival" } })).toBe(false)
		expect(Cutscenes.isFresh(nil)).toBe(false)
	end)

	it("runs the path through its keys and holds the ends", function()
		local points = { { x = 0, y = 0, z = 0 }, { x = 10, y = 0, z = 0 }, { x = 20, y = 10, z = 0 } }
		local times = { 0, 0.5, 1 }
		expect(Cutscenes.path(points, times, -1)).toEqual(points[1])
		expect(Cutscenes.path(points, times, 2)).toEqual(points[3])
		local mid = Cutscenes.path(points, times, 0.5)
		expect(math.abs(mid.x - 10) < 1e-6 and math.abs(mid.y) < 1e-6).toBe(true)
		local quarter = Cutscenes.path(points, times, 0.25)
		expect(quarter.x > 0 and quarter.x < 10).toBe(true)
		expect(Cutscenes.ease(0)).toBe(0)
		expect(Cutscenes.ease(1)).toBe(1)
		expect(Cutscenes.ease(0.5)).toBe(0.5)
	end)

	it("finds the leg of a moment and keeps the arrival within 15-20 s", function()
		local flight = CutsceneData.INTRO.arrival
		local total = Cutscenes.flightSeconds(flight)
		expect(total >= 15 and total <= 20).toBe(true)
		local first = flight.legs[1].seconds
		local i, s = Cutscenes.legAt(flight, first + 1)
		expect(i).toBe(2)
		expect(math.abs(s - 1) < 1e-6).toBe(true)
		local last, held = Cutscenes.legAt(flight, total + 50)
		expect(last).toBe(#flight.legs)
		expect(held).toBe(flight.legs[#flight.legs].seconds)
	end)

	it("flies from the Meadows to the city, with no snow in summer", function()
		-- 2026-12-29 (owner: white snow in the first scene looks odd)
		local legs = CutsceneData.INTRO.arrival.legs
		expect(#legs).toBe(2)
		expect(legs[1].map).toBe("meadows")
		expect(legs[2].map).toBe("city")
		expect(legs[2].toPlayer).toBe(true)
		local kinds = {}
		for _, leg in legs do
			for _, e in leg.events or {} do
				expect(e.at < leg.seconds).toBe(true)
				table.insert(kinds, e.kind)
			end
		end
		expect(kinds).toEqual({ "title", "gust", "dragon", "bell" })
	end)

	it("keeps the snow under the frosted wolf out of the first leg's picture", function()
		local snow = nil
		for _, a in (Areas.byMap :: any).meadows.questAnchors do
			if a.id == "frost_carcass" then
				snow = a
			end
		end
		assert(snow, "frost_carcass")
		local eyes, looks, times = {}, {}, {}
		for _, k in CutsceneData.INTRO.arrival.legs[1].keys do
			table.insert(eyes, { x = k.x, y = 0, z = k.z })
			table.insert(looks, { x = k.lx, y = 0, z = k.lz })
			table.insert(times, k.t)
		end
		for i = 0, 20 do
			local eye = Cutscenes.path(eyes, times, i / 20)
			local look = Cutscenes.path(looks, times, i / 20)
			local ax, az, bx, bz = look.x - eye.x, look.z - eye.z, snow.x - eye.x, snow.z - eye.z
			local cos = (ax * bx + az * bz) / (math.sqrt(ax * ax + az * az) * math.sqrt(bx * bx + bz * bz))
			-- half of a wide screen's view is ~55 degrees
			expect(math.deg(math.acos(math.clamp(cos, -1, 1))) > 58).toBe(true)
		end
	end)

	it("puts the omen on the highest visible ground", function()
		expect(Cutscenes.omenPick({
			{ height = 9, distance = 40, angle = 30, visible = false },
			{ height = 4, distance = 40, angle = 0, visible = true },
			{ height = 6, distance = 50, angle = -30, visible = true },
		})).toBe(3)
		expect(Cutscenes.omenPick({ { height = 9, distance = 40, angle = 0, visible = false } })).toBe(nil)
	end)

	it("keeps the intro flags apart from story scene ids", function()
		for _, flag in CutsceneData.INTRO.flags do
			expect(CutsceneData.get(flag)).toBe(nil)
		end
	end)
end)
