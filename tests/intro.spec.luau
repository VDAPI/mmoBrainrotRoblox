--!strict
-- start-R02 sceny: the intro moments' rules (Logic/Cutscenes: fresh characters, the flight's path and legs, the omen's
-- spot) and data (Data/Cutscenes.INTRO).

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
