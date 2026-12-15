--!strict
-- Hunter A P5 (lowca/A/PROJEKT.md §1, §6): Trophies and the Bounty Hunter (Logic/Trophies, Data/HunterRules/Trophies):
-- the bound weekly currency (40 a week, a new week starts over, spending never frees the cap), who earns it (own hook,
-- Party Spoils for the whole credit of any class), Trophy Seal by itself, the keystone Contract, Headhunter's buffs,
-- Pursuit and the minimap's spots (Quarry Trail, Sighting).

local Rules = require("../src/shared/Data/HunterRules/Trophies")
local Time = require("../src/shared/Logic/Time")
local Trophies = require("../src/shared/Logic/Trophies")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local WEEK = 2900
local NOW = Time.weekStart(WEEK) + 3600 -- Monday 01:00 UTC of a week
local NEXT = Time.weekStart(WEEK + 1) + 60

describe("Trophies: the weekly currency (P5)", function()
	it("the rules: bound, 40 a week, Elite 1 / Elite II 2", function()
		expect(Rules.bound).toBe(true)
		expect(Rules.weeklyCap).toBe(40)
		expect(Trophies.perKill("elite")).toBe(1)
		expect(Trophies.perKill("elite2")).toBe(2)
		expect(Trophies.perKill("normal")).toBe(0)
		expect(Trophies.perKill("boss")).toBe(0)
		expect(Trophies.perKill(nil)).toBe(0)
		expect(Trophies.isElite("elite2")).toBe(true)
		expect(Trophies.isElite("normal")).toBe(false)
	end)

	it("normalize reads a missing or broken state as 0", function()
		expect(Trophies.normalize(nil)).toEqual({ trophies = 0, week = 0, weekGot = 0 })
		expect(Trophies.normalize({ trophies = -3, week = "x", weekGot = 0 / 0 })).toEqual({
			trophies = 0,
			week = 0,
			weekGot = 0,
		})
	end)

	it("gains up to the cap, then 'capped'; a new week starts over", function()
		local state = Trophies.normalize(nil)
		local total = 0
		for _ = 1, 25 do
			local gain, reason = Trophies.gainFor(state, Trophies.perKill("elite2"), NOW)
			if gain > 0 then
				expect(reason).toBe("trophy.gained")
				state, total = Trophies.add(state, gain, NOW)
			end
		end
		expect(total).toBe(40)
		expect(Trophies.weekGot(state, NOW)).toBe(40)
		expect(Trophies.room(state, NOW)).toBe(0)
		expect({ Trophies.gainFor(state, 2, NOW) }).toEqual({ 0, "trophy.capped" })
		-- a partial gain at the edge
		local edge = { trophies = 39, week = WEEK, weekGot = 39 }
		expect({ Trophies.gainFor(edge, 2, NOW) }).toEqual({ 1, "trophy.gained" })
		-- the next Monday: room again, the balance stays
		expect(Trophies.room(state, NEXT)).toBe(40)
		local after, balance = Trophies.add(state, 2, NEXT)
		expect(balance).toBe(42)
		expect(after.weekGot).toBe(2)
		expect(after.week).toBe(WEEK + 1)
		expect({ Trophies.gainFor(state, 0, NOW) }).toEqual({ 0 })
	end)

	it("spending takes the balance, never below 0, and never frees the week's cap", function()
		local state = { trophies = 40, week = WEEK, weekGot = 40 }
		expect(Trophies.canSpend(state, 30)).toBe(true)
		expect(Trophies.canSpend(state, 41)).toBe(false)
		local spent = Trophies.spend(state, 30)
		expect(spent.trophies).toBe(10)
		expect(spent.weekGot).toBe(40)
		expect(Trophies.room(spent, NOW)).toBe(0)
		expect(Trophies.spend(state, 99).trophies).toBe(0)
		expect(state.trophies).toBe(40) -- a copy
	end)
end)

describe("Trophies: who earns (P5)", function()
	local function hooksOf(map: { [string]: { trophies: number, trophyParty: number } })
		return function(id: string): Trophies.Hooks
			return map[id] or { trophies = 0, trophyParty = 0 }
		end
	end

	it("only Elite kills, only characters with the hook", function()
		local hooks = hooksOf({ hunter = { trophies = 1, trophyParty = 0 } })
		expect(Trophies.earners({ "hunter", "mage" }, "elite", hooks)).toEqual({ { id = "hunter", n = 1 } })
		expect(Trophies.earners({ "hunter", "mage" }, "elite2", hooks)).toEqual({ { id = "hunter", n = 2 } })
		expect(Trophies.earners({ "hunter" }, "normal", hooks)).toEqual({})
		expect(Trophies.earners({ "mage" }, "elite", hooks)).toEqual({})
	end)

	it("Party Spoils: every credited character of any class earns, in credit order", function()
		local hooks = hooksOf({ hunter = { trophies = 1, trophyParty = 1 } })
		expect(Trophies.earners({ "warrior", "hunter", "priest" }, "elite2", hooks)).toEqual({
			{ id = "warrior", n = 2 },
			{ id = "hunter", n = 2 },
			{ id = "priest", n = 2 },
		})
	end)
end)

describe("Trophies: the Bounty Hunter's buffs (P5)", function()
	it("Trophy Seal works by itself on an Elite kill, only with the hook", function()
		expect({ Trophies.sealFor("elite", 1) }).toEqual({ Rules.sealBonus, Rules.sealDuration })
		expect({ Trophies.sealFor("elite2", 1) }).toEqual({ 15, 30 })
		expect({ Trophies.sealFor("normal", 1) }).toEqual({ 0, 0 })
		expect({ Trophies.sealFor("elite", 0) }).toEqual({ 0, 0 })
	end)

	it("Headhunter: +5 % a stack, at most 5, 60 s; the seal and Headhunter multiply", function()
		expect(Rules.headhunterBonus).toBe(5)
		expect(Rules.headhunterMax).toBe(5)
		expect(Rules.headhunterDuration).toBe(60)
		expect(Trophies.buffMul(0, 0)).toBe(1)
		expect(Trophies.buffMul(15, 0)).toBeNear(1.15)
		expect(Trophies.buffMul(15, Rules.headhunterBonus * Rules.headhunterMax)).toBeNear(1.15 * 1.25)
		expect(Trophies.buffMul(-10, -5)).toBe(1)
	end)

	it("Contract: the first Elite / boss +40 %, anything else -40 %, a new fight takes the next", function()
		local alive = function(_id: string): boolean
			return true
		end
		-- without the hook nothing
		expect({ Trophies.contractHit(0, nil, "m1", true, 0) }).toEqual({ 1 })
		-- a normal monster first: the penalty, no contract
		local mul, contract = Trophies.contractHit(1, nil, "m0", false, 0)
		expect(mul).toBeNear(0.6)
		expect(contract).toBeNil()
		-- the first Elite takes the contract
		mul, contract = Trophies.contractHit(1, nil, "m1", true, 1)
		expect(mul).toBeNear(1.4)
		expect(contract).toEqual({ target = "m1", lastHit = 1 })
		-- another Elite while it runs: the penalty, the contract stays
		local running = Trophies.contractOf(contract, 2, alive)
		mul, contract = Trophies.contractHit(1, running, "m2", true, 2)
		expect(mul).toBeNear(0.6)
		expect(contract).toEqual({ target = "m1", lastHit = 1 })
		-- the contracted target again: the bonus, the time restarts
		mul, contract = Trophies.contractHit(1, Trophies.contractOf(contract, 3, alive), "m1", true, 3)
		expect(mul).toBeNear(1.4)
		expect(contract).toEqual({ target = "m1", lastHit = 3 })
		-- dead or lapsed: a new fight
		expect(Trophies.contractOf(contract, 4, function(_id: string): boolean
			return false
		end)).toBeNil()
		expect(Trophies.contractOf(contract, 3 + Rules.contractLapse + 1, alive)).toBeNil()
		expect(Trophies.contractOf(contract, 3 + Rules.contractLapse, alive)).toEqual(contract)
	end)

	it("Pursuit: a living Elite within range", function()
		expect(Rules.pursuitMove).toBe(40)
		expect(Trophies.pursuing({})).toBe(false)
		expect(Trophies.pursuing({ Rules.pursuitRange + 1, 50 })).toBe(false)
		expect(Trophies.pursuing({ 99, Rules.pursuitRange })).toBe(true)
	end)
end)

describe("Trophies: the party's minimaps (P5)", function()
	local candidates: { Trophies.Spot } = {
		{ x = 10.7, z = 5.2, kind = "elite", d = 50 },
		{ x = 20, z = 20, kind = "elite2", d = 30 },
		{ x = 30, z = 30, kind = "boss", d = 400 },
		{ x = 40, z = 40, kind = "normal", d = 5 },
		{ x = 50, z = 50, kind = "boss", d = Rules.spotRange + 1 },
	}

	it("Quarry Trail: Elites; Sighting: Elites, Elite II and bosses (the world's rare monsters)", function()
		expect(Trophies.spots(candidates, true, false)).toEqual({ { x = 10, z = 5, kind = "elite" } })
		expect(Trophies.spots(candidates, false, true)).toEqual({
			{ x = 20, z = 20, kind = "elite2" },
			{ x = 10, z = 5, kind = "elite" },
			{ x = 30, z = 30, kind = "boss" },
		})
		expect(Trophies.spots(candidates, false, false)).toEqual({})
	end)

	it("at most spotMax markers, nearest first", function()
		local many: { Trophies.Spot } = {}
		for i = 1, Rules.spotMax + 4 do
			table.insert(many, { x = i, z = 0, kind = "elite", d = 100 - i })
		end
		local out = Trophies.spots(many, true, false)
		expect(#out).toBe(Rules.spotMax)
		expect(out[1].x).toBe(Rules.spotMax + 4)
	end)
end)

return nil
