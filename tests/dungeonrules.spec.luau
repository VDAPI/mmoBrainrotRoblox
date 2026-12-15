--!strict
-- Audit lochy-R01 (owner 2026-12-15): the dungeon run's time limit and the gate queue (Logic/DungeonRules).
local Bosses = require("../src/shared/Data/Bosses")
local Config = require("../src/shared/Config")
local DungeonRules = require("../src/shared/Logic/DungeonRules")
local T = require("./Test")

local function always(_: number): boolean
	return true
end

T.describe("DungeonRules.timeLimit", function()
	T.it("ends at the fury's start plus the grace (about 10 min), never past the boss's own limit", function()
		for _, def in Bosses.list do
			if not def.world then
				local limit = DungeonRules.timeLimit(def)
				T.expect(limit)
					.toBe(math.min(def.timeLimit, def.enrageAfter + Bosses.FURY.after + Config.Boss.furyGrace))
				T.expect(limit <= def.timeLimit).toBe(true)
				T.expect(limit > def.enrageAfter + Bosses.FURY.after).toBe(true)
			end
		end
		T.expect(DungeonRules.timeLimit({ timeLimit = 900, enrageAfter = 480 })).toBe(600)
		T.expect(DungeonRules.timeLimit({ timeLimit = 300, enrageAfter = 480 })).toBe(300)
	end)
end)

T.describe("DungeonRules queue", function()
	T.it("keeps leaders in order, once each", function()
		local q = DungeonRules.newQueue()
		T.expect(DungeonRules.join(q, 1)).toBe(1)
		T.expect(DungeonRules.join(q, 2)).toBe(2)
		T.expect(DungeonRules.join(q, 1)).toBe(1)
		T.expect(DungeonRules.position(q, 2)).toBe(2)
		DungeonRules.leave(q, 1)
		T.expect(DungeonRules.position(q, 2)).toBe(1)
		T.expect(DungeonRules.position(q, 1)).toBe(nil)
	end)

	T.it("a free dungeon holds for the first online leader, then the next after the hold", function()
		local q = DungeonRules.newQueue()
		DungeonRules.join(q, 1)
		DungeonRules.join(q, 2)
		DungeonRules.join(q, 3)
		local offline = function(id: number): boolean
			return id ~= 1
		end
		T.expect(DungeonRules.advance(q, 0, 60, offline)).toBe(2)
		T.expect(DungeonRules.position(q, 2)).toBe(0)
		T.expect(DungeonRules.mayEnter(q, 2, 10)).toBe(true)
		T.expect(DungeonRules.mayEnter(q, 3, 10)).toBe(false)
		T.expect(DungeonRules.mayEnter(q, 99, 10)).toBe(false)
		T.expect(DungeonRules.advance(q, 30, 60, always)).toBe(nil) -- still held
		T.expect(DungeonRules.advance(q, 60, 60, always)).toBe(3) -- the hold ran out
		T.expect(DungeonRules.mayEnter(q, 2, 61)).toBe(false)
		DungeonRules.entered(q, 3)
		T.expect(DungeonRules.mayEnter(q, 99, 61)).toBe(true)
		T.expect(DungeonRules.advance(q, 62, 60, always)).toBe(nil)
	end)

	T.it("an expired hold lets anybody in", function()
		local q = DungeonRules.newQueue()
		DungeonRules.join(q, 5)
		DungeonRules.advance(q, 0, 60, always)
		T.expect(DungeonRules.mayEnter(q, 7, 59)).toBe(false)
		T.expect(DungeonRules.mayEnter(q, 7, 60)).toBe(true)
	end)
end)
