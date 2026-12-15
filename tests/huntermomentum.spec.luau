--!strict
-- Hunter A (P2): Momentum in pure logic (Logic/HunterMomentum) and its numbers (Data/HunterRules/Momentum): net
-- displacement charges it, circling, jitter, teleports and mounts do not, it falls when the hunter stops, the
-- full-Momentum shot spends every stack, Binding Shot, Light Foot and Elusive.

local Config = require("../src/shared/Config")
local HunterMomentum = require("../src/shared/Logic/HunterMomentum")
local HunterRules = require("../src/shared/Data/HunterRules")
local T = require("./Test")

local R = HunterRules.Momentum
local DT = R.sample

-- Walks `samples` samples along a path given by `at(i) -> x, z` from `state`; returns the stacks and the clock.
local function walk(
	state: HunterMomentum.State,
	t: number,
	samples: number,
	at: (number) -> (number, number),
	riding: boolean?
)
	local stacks = state.stacks
	for i = 1, samples do
		t += DT
		local x, z = at(i)
		stacks = HunterMomentum.step(state, x, z, t, riding == true)
	end
	return stacks, t
end

-- A straight line at `speed` studs/s.
local function line(speed: number): (number) -> (number, number)
	return function(i: number)
		return i * speed * DT, 0
	end
end

T.describe("Hunter Momentum: data (P2)", function()
	T.it("has sane numbers", function()
		T.expect(R.maxStacks > 0).toBe(true)
		T.expect(R.studsPerStack > 0).toBe(true)
		T.expect(R.maxStep > R.studsPerStack).toBe(true)
		T.expect(R.minStep < R.studsPerStack).toBe(true)
		T.expect(R.straightness > 0 and R.straightness < 1).toBe(true)
		T.expect(R.window >= R.sample).toBe(true)
		T.expect(R.dodgeStacks < R.maxStacks).toBe(true)
	end)

	T.it("Binding Shot's PvP root is the root under the crowd-control rule", function()
		T.expect(R.rootDuration * Config.PvpCcMultiplier).toBeNear(R.rootDurationPvp, 1e-9)
	end)

	T.it("the hooks belong to P2", function()
		for _, id in { "momentum", "momentumRoot", "momentumOnDodge", "momentumElusive" } do
			T.expect(HunterRules.HOOKS[id]).toBe("P2")
		end
	end)
end)

T.describe("Hunter Momentum: charging (P2)", function()
	T.it("walking straight fills it in a few seconds", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks, t = walk(state, 0, 4, line(16))
		T.expect(stacks).toBe(4) -- 16 studs = 4 stacks
		stacks, t = walk(state, t, 40, function(i)
			return 16 + i * 16 * DT, 0
		end)
		T.expect(stacks).toBe(R.maxStacks)
		T.expect(HunterMomentum.isFull(state)).toBe(true)
		T.expect(t > 0).toBe(true)
	end)

	T.it("a wide arc (kiting) still charges", function()
		local state = HunterMomentum.new(30, 0, 0)
		local stacks = walk(state, 0, 12, function(i)
			local angle = i * 16 * DT / 30
			return 30 * math.cos(angle), 30 * math.sin(angle)
		end)
		T.expect(stacks >= 8).toBe(true)
	end)

	T.it("circling in place charges nothing", function()
		local radius = 6 -- a loop of ~38 studs at walk speed
		local state = HunterMomentum.new(radius, 0, 0)
		local stacks = walk(state, 0, 40, function(i)
			local angle = i * 16 * DT / radius
			return radius * math.cos(angle), radius * math.sin(angle)
		end)
		T.expect(stacks <= 1).toBe(true) -- at most the first sample before the look-back fills
	end)

	T.it("dancing back and forth charges nothing", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks = walk(state, 0, 40, function(i)
			return if i % 2 == 0 then 0 else 4, 0
		end)
		T.expect(stacks <= 1).toBe(true)
	end)

	T.it("jitter while standing charges nothing", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks = walk(state, 0, 40, function(i)
			return (i % 3) * 0.1, 0
		end)
		T.expect(stacks).toBe(0)
	end)

	T.it("a teleport or a knockback gives no stacks", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks = HunterMomentum.step(state, R.maxStep + 1, 0, DT, false)
		T.expect(stacks).toBe(0)
		stacks = HunterMomentum.step(state, 200, 0, DT * 2, false)
		T.expect(stacks).toBe(0)
	end)

	T.it("a mount charges nothing", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks = walk(state, 0, 20, line(24), true)
		T.expect(stacks).toBe(0)
	end)
end)

T.describe("Hunter Momentum: falling (P2)", function()
	T.it("stopping keeps it for decayAfter, then it falls to 0", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks, t = walk(state, 0, 12, line(16))
		T.expect(stacks).toBe(R.maxStacks)
		local x = 12 * 16 * DT
		local still = function()
			return x, 0
		end
		local kept = math.floor(R.decayAfter / DT) - 1
		stacks, t = walk(state, t, kept, still)
		T.expect(stacks).toBe(R.maxStacks)
		local fall = math.ceil(R.maxStacks / R.decayPerSecond / DT) + 2
		stacks = walk(state, t, fall, still)
		T.expect(stacks).toBe(0)
	end)

	T.it("circling after a run lets it fall", function()
		local state = HunterMomentum.new(0, 0, 0)
		local stacks, t = walk(state, 0, 12, line(16))
		T.expect(stacks).toBe(R.maxStacks)
		local cx = 12 * 16 * DT
		local radius = 2
		stacks = walk(state, t, 40, function(i)
			local angle = i * 16 * DT / radius
			return cx - radius + radius * math.cos(angle), radius * math.sin(angle)
		end)
		T.expect(stacks < R.maxStacks).toBe(true)
	end)
end)

T.describe("Hunter Momentum: the shot (P2)", function()
	T.it("only basic attacks and skill hits count, never noProc", function()
		T.expect(HunterMomentum.shotCounts({ basic = true })).toBe(true)
		T.expect(HunterMomentum.shotCounts({ skill = "aimedShot" })).toBe(true)
		T.expect(HunterMomentum.shotCounts({ skill = "aimedShot", noProc = true })).toBe(false)
		T.expect(HunterMomentum.shotCounts({})).toBe(false)
		T.expect(HunterMomentum.shotCounts(nil)).toBe(false)
	end)

	T.it("a full shot spends every stack once; a partial one spends nothing", function()
		local state = HunterMomentum.new(0, 0, 0)
		walk(state, 0, 4, line(16))
		T.expect(HunterMomentum.spend(state)).toBe(false)
		T.expect(state.stacks).toBe(4)
		HunterMomentum.fill(state, 1)
		T.expect(HunterMomentum.spend(state)).toBe(true)
		T.expect(state.stacks).toBe(0)
		T.expect(HunterMomentum.spend(state)).toBe(false)
		T.expect(HunterMomentum.spend(nil)).toBe(false)
	end)

	T.it("the bonus and Binding Shot", function()
		T.expect(HunterMomentum.shotMul(R.bonus)).toBeNear(1.4, 1e-9)
		T.expect(HunterMomentum.shotMul(0)).toBe(1)
		T.expect(HunterMomentum.rootFor(R.rootDuration, false)).toBe(R.rootDuration)
		T.expect(HunterMomentum.rootFor(R.rootDuration, true)).toBe(0) -- a boss is only slowed
		T.expect(HunterMomentum.rootFor(0, false)).toBe(0)
	end)
end)

T.describe("Hunter Momentum: Light Foot and Elusive (P2)", function()
	T.it("a dodge adds stacks up to full and holds the fall off", function()
		local state = HunterMomentum.new(0, 0, 0)
		T.expect(HunterMomentum.add(state, R.dodgeStacks, 0)).toBe(R.dodgeStacks)
		for _ = 1, 10 do
			HunterMomentum.add(state, R.dodgeStacks, 0)
		end
		T.expect(state.stacks).toBe(R.maxStacks)
		-- standing right after the gain: kept for decayAfter
		local stacks = walk(state, 0, math.floor(R.decayAfter / DT) - 1, function()
			return 0, 0
		end)
		T.expect(stacks).toBe(R.maxStacks)
	end)

	T.it("Elusive fills it at once", function()
		local state = HunterMomentum.new(0, 0, 0)
		T.expect(HunterMomentum.fill(state, 0)).toBe(R.maxStacks)
		T.expect(HunterMomentum.isFull(state)).toBe(true)
	end)
end)
