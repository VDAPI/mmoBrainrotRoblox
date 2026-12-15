--!strict
-- Owner 2026-12-15 (audit R01 powtarzalne): the notice board's "Today's route" (Logic/DayRoute) and the daily notices
-- paying by difficulty (Data/Quests/Daily tiers, Hunter's Marks), and nothing on the daily list that waits for the world.

local DayRoute = require("../src/shared/Logic/DayRoute")
local Prey = require("../src/shared/Logic/Prey")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local Quests = require("../src/shared/Data/Quests")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local Daily = Quests.Daily

-- A ground of the pool and one of its kinds.
local function groundAt(level: number): (Prey.Ground, string)
	local ground = Prey.grounds(level)[1]
	return ground, ground.area.kinds[1]
end

describe("DayRoute: today's route", function()
	it("picks the ground where most open kill goals meet", function()
		local ground, kind = groundAt(30)
		local quests = {
			daily = {
				list = {
					{
						template = "prey",
						objective = { type = "kill", n = 12, monster = kind, area = ground.area.id },
						progress = 3,
						claimed = false,
					},
					{
						template = "hunt",
						objective = { type = "kill", n = 30, lvMin = 25 },
						progress = 0,
						claimed = false,
					},
					{
						template = "herbs",
						objective = { type = "gather", n = 10, category = "herb" },
						progress = 0,
						claimed = false,
					},
					-- done and claimed goals never count
					{
						template = "elites",
						objective = { type = "kill", n = 5, variant = "elite", lvMin = 25 },
						progress = 5,
						claimed = true,
					},
				},
			},
			weekly = {
				list = {
					{
						template = "prey",
						objective = { type = "kill", n = 40, monster = kind, area = ground.area.id },
						progress = 0,
						claimed = false,
					},
				},
			},
		}
		local goals = DayRoute.goalsOf(quests)
		expect(#goals).toBe(3)
		local route = DayRoute.of(quests, 30)
		assert(route, "a route")
		expect(route.area).toBe(ground.area.id)
		expect(route.map).toBe(ground.map)
		expect(#route.goals).toBe(3)
		expect(DayRoute.kindOf(route.goals[1])).toBe(kind)
	end)

	it("no kill goal: no route; a lone open hunt: a ground in the level range", function()
		expect(DayRoute.of({ daily = { list = {} } }, 30)).toBeNil()
		expect(DayRoute.of(nil, 30)).toBeNil()
		local route = DayRoute.of({
			daily = {
				list = { { template = "hunt", objective = { type = "kill", n = 30, lvMin = 45 }, progress = 0 } },
			},
		}, 50)
		assert(route, "a route")
		local found = false
		for _, ground in Prey.allGrounds() do
			if ground.area.id == route.area then
				found = true
				expect(ground.area.lv[2] >= 45).toBe(true)
				expect(ground.area.lv[1] <= 50).toBe(true)
			end
		end
		expect(found).toBe(true)
	end)

	it("an active hunting contract joins the route on its ground", function()
		local contract = Quests.Contracts.forLevel(20)
		assert(contract, "contract 20")
		local route = DayRoute.of({
			contract = { done = 19, extra = {}, active = { { level = 20, progress = { 0 } } }, marks = 0 },
		}, 20)
		assert(route, "a route")
		expect(route.area).toBe(contract.area)
		expect(route.goals[1].source).toBe("contract")
	end)
end)

describe("Daily notices: tiers (owner 2026-12-15)", function()
	it("pay 4 / 6 / 8 % of the level by difficulty and a few Hunter's Marks", function()
		for _, template in Daily.templates do
			local tier = Daily.tierOf(template.id)
			expect(tier >= 1 and tier <= 3).toBe(true)
		end
		expect(Daily.TIER_EXP[1]).toBe(0.04)
		expect(Daily.TIER_EXP[2]).toBe(0.06)
		expect(Daily.TIER_EXP[3]).toBe(0.08)
		expect(Daily.tierOf("fish")).toBe(1)
		expect(Daily.tierOf("boss")).toBe(3)
		expect(Daily.tierOf("nope")).toBe(2)
		expect(Daily.reward(40, "boss").exp > Daily.reward(40, "hunt").exp).toBe(true)
		expect(Daily.reward(40, "hunt").exp > Daily.reward(40, "fish").exp).toBe(true)
		expect((Daily.reward(40, "fish").marks or 0) >= 1).toBe(true)
		expect((Daily.bonus(40, 3).marks or 0) >= 1).toBe(true)
		expect((Quests.Weekly.reward(40).marks or 0) >= 1).toBe(true)
		expect((Quests.Weekly.bonus(40).marks or 0) >= 1).toBe(true)
	end)

	it("never draws a world event (nothing that waits for the world)", function()
		for day = 20000, 20400 do
			for _, entry in QuestLogic.dailyFor(99, "c", day, 40) do
				expect(entry.objective.type ~= "event").toBe(true)
			end
		end
	end)
end)

return nil
