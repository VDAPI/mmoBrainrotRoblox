--!strict
-- S134 (bosses 2.0): the pure rules of the boss mechanics (Logic/BossMechanics), read by the server and the model.

local BossMechanics = require("../src/shared/Logic/BossMechanics")
local T = require("./Test")

T.describe("BossMechanics (S134)", function()
	T.it(
		"splitPct: the golden circle rule (Data/Bosses.SPLIT), the same share for 1-5 inside, nobody = empty",
		function()
			local Bosses = require("../src/shared/Data/Bosses")
			local rule = Bosses.SPLIT
			for inside = 1, 5 do
				T.expect(BossMechanics.splitPct(inside, rule)).toBe(rule.inside)
			end
			T.expect(BossMechanics.splitPct(0, rule)).toBe(rule.empty)
			-- dungeon audit 2026-12-15: ~40 % of the own max HP inside (survived, also solo), ~120 % on everyone if empty
			T.expect(rule.inside >= 0.3 and rule.inside <= 0.5).toBe(true)
			T.expect(rule.empty >= 1).toBe(true)
		end
	)

	T.it("markDamage: the marked one takes damage x self, the others the whole damage", function()
		local spec = { seconds = 5, self = 0.4 }
		T.expect(BossMechanics.markDamage(true, 10, spec)).toBeNear(4, 1e-9)
		T.expect(BossMechanics.markDamage(false, 10, spec)).toBe(10)
	end)

	T.it(
		"channelBroken: the share of the max HP taken off since the start; healing the boss never breaks it",
		function()
			T.expect(BossMechanics.channelBroken(10000, 9600, 10000, 0.04)).toBe(true)
			T.expect(BossMechanics.channelBroken(10000, 9601, 10000, 0.04)).toBe(false)
			-- the boss healed above its start: nothing done, not broken
			T.expect(BossMechanics.channelBroken(5000, 5600, 10000, 0.04)).toBe(false)
			T.expect(BossMechanics.channelDone(5000, 5600, 10000)).toBe(0)
			T.expect(BossMechanics.channelDone(5000, 4500, 10000)).toBeNear(0.05, 1e-9)
			-- an already broken share stays broken however low the boss is
			T.expect(BossMechanics.channelBroken(800, 0, 10000, 0.04)).toBe(true)
		end
	)

	T.it("breakSeconds: breakPct x max HP / dps", function()
		T.expect(BossMechanics.breakSeconds(0.012, 100000, 400)).toBeNear(3, 1e-9)
		T.expect(BossMechanics.breakSeconds(0.012, 100000, 0) > 1e6).toBe(true)
	end)

	T.it(
		"aimPoints: every `self` attack of every boss gets one area, at the boss; the others aim at fighters",
		function()
			local Bosses = require("../src/shared/Data/Bosses")
			local selfAttacks = 0
			for _, def in Bosses.all do
				for _, attack in def.attacks do
					local areas = 0
					for _, point in BossMechanics.aimPoints(attack.target, "boss", { "a", "b" }) do
						areas += 1
						T.expect(point == "boss").toBe(attack.target == "self")
					end
					T.expect({ attack.id, areas }).toEqual({ attack.id, if attack.target == "self" then 1 else 2 })
					selfAttacks += if attack.target == "self" then 1 else 0
				end
			end
			T.expect(selfAttacks >= 6).toBe(true) -- the whirlwind, the rings, the wings, the stomp, the channels
			T.expect(#BossMechanics.aimPoints("threat", "boss", {})).toBe(0)
		end
	)

	T.it("isAvoidable: only `avoid` attacks without a mechanic", function()
		T.expect(BossMechanics.isAvoidable({ avoid = true })).toBe(true)
		T.expect(BossMechanics.isAvoidable({})).toBe(false)
		T.expect(BossMechanics.isAvoidable({ avoid = true, mechanic = "split" })).toBe(false)
		T.expect(BossMechanics.isAvoidable({ mechanic = "channel" })).toBe(false)
	end)
end)

-- S149: a mark brands `count` fighters at once (the world boss: three).
T.describe("BossMechanics: marks with count (S149)", function()
	local Rng = require("../src/shared/Logic/Rng")

	local function roller(seed: number): (number, number) -> number
		local rng = Rng.new(seed)
		return function(lo: number, hi: number): number
			return rng:int(lo, hi)
		end
	end

	T.it("count defaults to 1; pickMarked picks min(count, fighters) without repeats", function()
		T.expect(BossMechanics.markCount({ seconds = 5, self = 0.4 })).toBe(1)
		T.expect(BossMechanics.markCount({ seconds = 5, self = 0.4, count = 3 })).toBe(3)
		for seed = 1, 50 do
			for fighters = 1, 12 do
				local picks = BossMechanics.pickMarked(fighters, 3, roller(seed))
				T.expect(#picks).toBe(math.min(3, fighters))
				local seen: { [number]: boolean } = {}
				for _, i in picks do
					T.expect(i >= 1 and i <= fighters and not seen[i]).toBe(true)
					seen[i] = true
				end
			end
		end
		-- count 1 rolls exactly once (the S134 boss's choice and Random use are unchanged)
		local calls = 0
		local picks = BossMechanics.pickMarked(5, 1, function(lo: number, hi: number): number
			calls += 1
			T.expect({ lo, hi }).toEqual({ 1, 5 })
			return 4
		end)
		T.expect(picks).toEqual({ 4 })
		T.expect(calls).toBe(1)
	end)

	T.it("markTaken: the own circle x self, every other branded circle the whole blow (overlaps add up)", function()
		local spec = { seconds = 5, self = 0.43, count = 3 }
		T.expect(BossMechanics.markTaken(true, 0, 10, spec)).toBeNear(4.3, 1e-9)
		T.expect(BossMechanics.markTaken(false, 1, 10, spec)).toBe(10)
		T.expect(BossMechanics.markTaken(false, 0, 10, spec)).toBe(0)
		-- a branded one inside another branded one's circle: its own share and the other's full blow
		T.expect(BossMechanics.markTaken(true, 1, 10, spec)).toBeNear(14.3, 1e-9)
		T.expect(BossMechanics.markTaken(true, 2, 10, spec)).toBeNear(24.3, 1e-9)
	end)
end)
