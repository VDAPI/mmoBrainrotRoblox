--!strict
-- HUD R02 (package `pasek`, audit hud.pasek P1 + P2): what a skill slot shows (Logic/SkillSlotState): one state channel,
-- the own cooldown's dial over the global rim, the seconds and the two half discs of the dial.

local SkillData = require("../src/shared/Data/Skills")
local SkillSlotState = require("../src/shared/Logic/SkillSlotState")
local T = require("./Test")

T.describe("Skill slot state (HUD R02 pasek)", function()
	T.it("shows one channel: weapon over range over resource", function()
		T.expect(SkillSlotState.channel(true, true, true)).toBe(nil)
		T.expect(SkillSlotState.channel(false, false, false)).toBe("weapon")
		T.expect(SkillSlotState.channel(true, false, false)).toBe("range")
		T.expect(SkillSlotState.channel(true, true, false)).toBe("resource")
		T.expect(SkillSlotState.channel(false, true, true)).toBe("weapon")
	end)

	T.it("splits the own cooldown from the global one", function()
		local state = { cd = { a = 108 }, gcd = 100.5 }
		local own, gcd = SkillSlotState.remaining(state, "a", 100)
		T.expect({ own, gcd }).toEqual({ 8, 0.5 })
		own, gcd = SkillSlotState.remaining(state, "b", 100)
		T.expect({ own, gcd }).toEqual({ 0, 0.5 })
		own, gcd = SkillSlotState.remaining(nil, "a", 100)
		T.expect({ own, gcd }).toEqual({ 0, 0 })
		T.expect(SkillSlotState.busyUntil(state)).toBe(108)
		T.expect(SkillSlotState.busyUntil({ gcd = 3 })).toBe(3)
		T.expect(SkillSlotState.busyUntil(nil)).toBe(0)
	end)

	T.it("the own cooldown draws the dial, the global one only the rim", function()
		local v = SkillSlotState.view(true, 6, 0.5, 8)
		T.expect({ v.phase, v.fraction, v.globalFraction }).toEqual({ "cooldown", 0.75, 0 })
		v = SkillSlotState.view(true, 0, 0.25, 8)
		T.expect({ v.phase, v.fraction, v.globalFraction }).toEqual({ "global", 0, 0.25 / SkillData.GCD })
		-- an own cooldown shorter than the global one left: the global rim (the slot waits for the longer one)
		v = SkillSlotState.view(true, 0.2, 0.4, 8)
		T.expect(v.phase).toBe("global")
		T.expect(SkillSlotState.view(true, 0, 0, 8).phase).toBe("ready")
		T.expect(SkillSlotState.view(false, 5, 0.5, 8).phase).toBe("empty")
		T.expect(SkillSlotState.view(true, 20, 0, 8).fraction).toBe(1)
	end)

	T.it(
		"a slot at rest keeps the same frozen view, so the bar's clock redraws only the slots that cool down",
		function()
			for _, hasSkill in { true, false } do
				local v = SkillSlotState.view(hasSkill, 0, 0, 8)
				T.expect(table.isfrozen(v)).toBe(true)
				T.expect(v == SkillSlotState.view(hasSkill, 0, 0, 5)).toBe(true)
			end
		end
	)

	T.it("writes the seconds with the language's mark", function()
		T.expect(SkillSlotState.seconds(0, ",")).toBe("")
		T.expect(SkillSlotState.seconds(38.2, ",")).toBe("39")
		T.expect(SkillSlotState.seconds(10, ",")).toBe("10")
		T.expect(SkillSlotState.seconds(6.17, ",")).toBe("6,2")
		T.expect(SkillSlotState.seconds(2.5, ".")).toBe("2.5")
		T.expect(SkillSlotState.seconds(0.01, ",")).toBe("0,1")
	end)

	T.it("turns the two half discs so the wedge runs from the hand to 12 o'clock", function()
		local full = SkillSlotState.dial(1)
		T.expect({ full.hand, full.right, full.rightShown, full.left, full.leftShown }).toEqual({
			0,
			0,
			true,
			180,
			true,
		})
		local half = SkillSlotState.dial(0.5)
		T.expect({ half.hand, half.rightShown, half.left, half.leftShown }).toEqual({ 180, false, 180, true })
		local most = SkillSlotState.dial(0.75)
		T.expect({ most.hand, most.right, most.rightShown, most.left }).toEqual({ 90, 90, true, 180 })
		local little = SkillSlotState.dial(0.25)
		T.expect({ little.hand, little.rightShown, little.left, little.leftShown }).toEqual({ 270, false, 270, true })
		local none = SkillSlotState.dial(0)
		T.expect({ none.rightShown, none.leftShown }).toEqual({ false, false })
	end)

	T.it("flashes only after a real cooldown", function()
		T.expect(SkillSlotState.cooling(SkillData.GCD)).toBe(false)
		T.expect(SkillSlotState.cooling(2)).toBe(true)
	end)
end)
