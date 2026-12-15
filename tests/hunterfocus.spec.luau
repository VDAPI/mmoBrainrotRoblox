--!strict
-- Hunter A P1: the Marksman's Focus (Logic/HunterFocus, Data/HunterRules/Focus).
local Focus = require("../src/shared/Data/HunterRules/Focus")
local HunterFocus = require("../src/shared/Logic/HunterFocus")
local HunterRules = require("../src/shared/Data/HunterRules")
local T = require("./Test")

-- Stands at (0, 0) for `seconds` in 0.1 s samples from a fresh state; returns the charges gained in all.
local function stand(seconds: number, speed: number, max: number, start: number?): number
	local state, _ = HunterFocus.step(nil, 0, 0, 0, speed, 0, max)
	local charges = start or 0
	local steps = math.floor(seconds / Focus.tick + 0.5)
	for _ = 1, steps do
		local gain
		state, gain = HunterFocus.step(state, 0, 0, Focus.tick, speed, charges, max)
		charges += gain
	end
	return charges - (start or 0)
end

T.describe("HunterFocus: data", function()
	T.it("matches lowca/A/PROJEKT §1 and its hooks belong to P1", function()
		T.expect(Focus.chargeTime).toBe(1)
		T.expect(Focus.bonus).toBe(30)
		T.expect(Focus.crossbowBonus).toBe(50)
		T.expect(Focus.longBreathCharges).toBe(3)
		T.expect(Focus.bossChargeMul).toBe(2)
		for _, id in { "focus", "focusCharges", "focusBoss", "focusOnDisengage" } do
			T.expect({ id, HunterRules.HOOKS[id] }).toEqual({ id, "P1" })
		end
	end)
end)

T.describe("HunterFocus: charging", function()
	T.it("one second of standing gives one charge, not before", function()
		T.expect(stand(0.9, 1, 1)).toBe(0)
		T.expect(stand(1, 1, 1)).toBe(1)
		T.expect(stand(5, 1, 1)).toBe(1) -- full: no more
	end)

	T.it("Long Breath holds three charges, one per second", function()
		local max = HunterFocus.maxCharges(1)
		T.expect(max).toBe(3)
		T.expect(HunterFocus.maxCharges(0)).toBe(1)
		T.expect(HunterFocus.maxCharges(4)).toBe(4)
		T.expect(stand(2, 1, max)).toBe(2)
		T.expect(stand(10, 1, max)).toBe(3)
	end)

	T.it("the Slayer charges twice as fast on a boss only", function()
		T.expect(HunterFocus.chargeSpeed(1, true)).toBe(2)
		T.expect(HunterFocus.chargeSpeed(1, false)).toBe(1)
		T.expect(HunterFocus.chargeSpeed(0, true)).toBe(1)
		T.expect(HunterFocus.chargeSpeed(3, true)).toBe(3)
		T.expect(stand(0.5, 2, 1)).toBe(1)
		T.expect(stand(0.4, 2, 1)).toBe(0)
	end)

	T.it("a move starts the count again; small sway does not", function()
		local state = HunterFocus.step(nil, 0, 0, 0, 1, 0, 1)
		local gain
		for _ = 1, 9 do
			state, gain = HunterFocus.step(state, 0, 0, 0.1, 1, 0, 1)
			T.expect(gain).toBe(0)
		end
		state, gain = HunterFocus.step(state, 2, 0, 0.1, 1, 0, 1) -- stepped away at 1 s
		T.expect(gain).toBe(0)
		T.expect(state.still).toBe(0)
		for _ = 1, 9 do
			state, gain = HunterFocus.step(state, 2 + Focus.stillTolerance * 0.5, 0, 0.1, 1, 0, 1)
			T.expect(gain).toBe(0)
		end
		state, gain = HunterFocus.step(state, 2 + Focus.stillTolerance * 0.5, 0, 0.1, 1, 0, 1)
		T.expect(gain).toBe(1)
	end)

	T.it("a spent charge needs a full second again, nothing banked while full", function()
		local state = HunterFocus.step(nil, 0, 0, 0, 1, 1, 1)
		local gain
		for _ = 1, 30 do
			state, gain = HunterFocus.step(state, 0, 0, 0.1, 1, 1, 1) -- full for 3 s
			T.expect(gain).toBe(0)
		end
		state, gain = HunterFocus.step(state, 0, 0, 0.5, 1, 0, 1) -- shot: 0 charges
		T.expect(gain).toBe(0)
		state, gain = HunterFocus.step(state, 0, 0, 0.5, 1, 0, 1)
		T.expect(gain).toBe(1)
	end)

	T.it("a long gap never gives more than the room left", function()
		local state = HunterFocus.step(nil, 0, 0, 0, 1, 0, 3)
		local _, gain = HunterFocus.step(state, 0, 0, 10, 1, 1, 3)
		T.expect(gain).toBe(2)
	end)
end)

T.describe("HunterFocus: the shot", function()
	T.it("bow +30%, crossbow +50%, both pierce", function()
		local mul, pierce = HunterFocus.shot(false)
		T.expect(math.abs(mul - 1.3) < 1e-9).toBe(true)
		T.expect(pierce).toBe(Focus.pierce)
		mul = HunterFocus.shot(true)
		T.expect(math.abs(mul - 1.5) < 1e-9).toBe(true)
		T.expect(HunterFocus.isCrossbow("crossbow")).toBe(true)
		T.expect(HunterFocus.isCrossbow("heavycrossbow")).toBe(true)
		T.expect(HunterFocus.isCrossbow("longbow")).toBe(false)
		T.expect(HunterFocus.isCrossbow(nil)).toBe(false)
	end)

	T.it("spends on a basic attack or a skill's own hit only", function()
		T.expect(HunterFocus.spends({ basic = true })).toBe(true)
		T.expect(HunterFocus.spends({ skill = "aimedShot" })).toBe(true)
		T.expect(HunterFocus.spends(nil)).toBe(false)
		T.expect(HunterFocus.spends({})).toBe(false)
		T.expect(HunterFocus.spends({ basic = true, noProc = true })).toBe(false) -- second hit, pierce
		T.expect(HunterFocus.spends({ skill = "volley", consumeShot = false })).toBe(false) -- later arrows
	end)

	T.it("one charge per cast: the other targets of an area cast share it", function()
		local last = { skill = "volley", at = 10 }
		T.expect(HunterFocus.sameCast(last, { skill = "volley" }, 10 + Focus.castWindow * 0.5)).toBe(true)
		T.expect(HunterFocus.sameCast(last, { skill = "volley" }, 10 + Focus.castWindow + 0.1)).toBe(false)
		T.expect(HunterFocus.sameCast(last, { skill = "aimedShot" }, 10.1)).toBe(false)
		T.expect(HunterFocus.sameCast(last, { basic = true }, 10.1)).toBe(false)
		T.expect(HunterFocus.sameCast(nil, { skill = "volley" }, 10.1)).toBe(false)
	end)
end)
