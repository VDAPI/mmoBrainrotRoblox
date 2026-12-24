--!strict
-- 2026-12-24 (lagi): Packages' Fusion carries two patches of ours: a spring at rest sleeps (Animation/Spring), and
-- Memory/whichLivesLonger no longer searches whole scopes
-- on every use() (a debug warning that took 70% of the client's script time). A `wally install` brings the original back.
local FusionGraph = require("./FusionGraph")
local T = require("./Test")

local FUSION = "Packages/_Index/elttob_fusion@0.3.0/fusion/src"

T.describe("Fusion patch (lagi)", function()
	T.it("does not search the scopes for the possiblyOutlives warning", function()
		local graph = FusionGraph.new()
		local inner = graph.scope:innerScope()
		local value = inner:Value(1)
		-- the outer scope outlives the value: the original warns here
		local double = graph.scope:Computed(function(use): number
			return use(value) * 2
		end)
		T.expect(graph.Fusion.peek(double)).toBe(2)
		value:set(4)
		T.expect(graph.Fusion.peek(double)).toBe(8)
		T.expect(#graph.errors).toBe(0)
	end)

	T.it("still reports a destroyed object that is used", function()
		local graph = FusionGraph.new()
		local inner = graph.scope:innerScope()
		local value = inner:Value(1)
		inner:doCleanup()
		local reader = graph.scope:Computed(function(use): number
			return use(value)
		end)
		local ok = pcall(graph.Fusion.peek, reader)
		T.expect(not ok or #graph.errors > 0).toBe(true)
	end)

	T.it("a spring moves to its goal, sleeps there and wakes on a new goal, speed or push", function()
		local graph = FusionGraph.new()
		local External = graph.require(FUSION .. "/External")
		local Spring = graph.require(FUSION .. "/Animation/Spring")
		local peek = graph.Fusion.peek
		local now = 100
		External.performUpdateStep(now)
		local goal = graph.scope:Value(0)
		local doubled = graph.scope:Computed(function(use): number
			return use(goal) * 2
		end)
		local speed = graph.scope:Value(20)
		local spring = Spring(graph.scope, doubled, speed, 1)
		-- awake = it still waits for the clock
		local function awake(): boolean
			return next(spring._stopwatch.dependentSet) ~= nil
		end
		local function run(seconds: number)
			for _ = 1, seconds * 60 do
				now += 1 / 60
				External.performUpdateStep(now)
			end
		end
		run(0.1)
		T.expect(awake()).toBe(false)

		goal:set(5)
		run(0.05)
		local early = peek(spring)
		T.expect(early > 0 and early < 10).toBe(true)
		T.expect(awake()).toBe(true)
		run(3)
		T.expect(peek(spring)).toBe(10)
		T.expect(awake()).toBe(false)

		-- after a long rest it starts from where it stands, without a jump
		run(60)
		goal:set(0)
		T.expect(peek(spring)).toBe(10)
		run(0.05)
		local back = peek(spring)
		T.expect(back < 10 and back > 0).toBe(true)
		run(3)
		T.expect(peek(spring)).toBe(0)

		speed:set(5)
		goal:set(1)
		run(0.05)
		T.expect(peek(spring) > 0 and peek(spring) < 1).toBe(true)
		run(10)
		T.expect(peek(spring)).toBe(2)
		spring:addVelocity(10)
		run(0.05)
		T.expect(peek(spring) > 2).toBe(true)
		run(10)
		T.expect(peek(spring)).toBe(2)
		spring:setPosition(0)
		run(0.05)
		T.expect(peek(spring) < 2).toBe(true)
		run(10)
		T.expect(peek(spring)).toBe(2)
		T.expect(awake()).toBe(false)
		T.expect(#graph.errors).toBe(0)
	end)
end)
