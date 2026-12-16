--!strict
-- Cleric A, the Healer's trunk (package G1): Soothing Hand's relief below 35 % and the party frames' pulse, Calm
-- Breath's mana regeneration after 3 s without a cast, Steady Hand through damage and Rebuke, and Clean Touch's
-- limited cleanse (Logic/HealerTrunk, Logic/Channel.resists, Data/Skills.HEALER, Logic/Skills.effective merging it).

local Channel = require("../src/shared/Logic/Channel")
local HealerTrunk = require("../src/shared/Logic/HealerTrunk")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local HEALER = SkillData.HEALER

T.describe("Healer trunk: Soothing Hand (reliefHeal)", function()
	T.it("the numbers of the node: below 35 % of max HP, 3 s", function()
		T.expect(HEALER.reliefBelow).toBe(35)
		T.expect(HEALER.reliefDuration).toBe(3)
		T.expect(type(HEALER.reliefKey)).toBe("string")
	end)

	T.it("a heal on a target below the threshold gives the hook's reduction, above it nothing", function()
		T.expect(HealerTrunk.relief(15, 300, 1000)).toBe(15)
		T.expect(HealerTrunk.relief(15, 349, 1000)).toBe(15)
		T.expect(HealerTrunk.relief(15, 350, 1000)).toBe(0) -- exactly 35 % is not below
		T.expect(HealerTrunk.relief(15, 900, 1000)).toBe(0)
	end)

	T.it("no hook, a dead target or no max HP: nothing", function()
		T.expect(HealerTrunk.relief(0, 100, 1000)).toBe(0)
		T.expect(HealerTrunk.relief(15, 0, 1000)).toBe(0)
		T.expect(HealerTrunk.relief(15, 10, 0)).toBe(0)
	end)

	T.it("the party frame pulses for a living member below 35 % only", function()
		T.expect(HealerTrunk.dying(300, 1000, false)).toBe(true)
		T.expect(HealerTrunk.dying(300, 1000, nil)).toBe(true)
		T.expect(HealerTrunk.dying(400, 1000, false)).toBe(false)
		T.expect(HealerTrunk.dying(0, 1000, true)).toBe(false)
		T.expect(HealerTrunk.dying(100, 1000, true)).toBe(false)
	end)
end)

T.describe("Healer trunk: Calm Breath (idleRegen)", function()
	T.it("x2 mana regeneration (hook 100) after 3 s without a cast", function()
		T.expect(HEALER.idleSeconds).toBe(3)
		T.expect(HealerTrunk.manaRegenMul(100, 3, false)).toBe(2)
		T.expect(HealerTrunk.manaRegenMul(100, 10, false)).toBe(2)
		T.expect(HealerTrunk.manaRegenMul(100, nil, false)).toBe(2) -- never cast yet
		T.expect(HealerTrunk.manaRegenMul(50, 4, false)).toBe(1.5)
	end)

	T.it("a recent cast, a running channel or no hook: the plain rate", function()
		T.expect(HealerTrunk.manaRegenMul(100, 2.9, false)).toBe(1)
		T.expect(HealerTrunk.manaRegenMul(100, 10, true)).toBe(1)
		T.expect(HealerTrunk.manaRegenMul(0, 10, false)).toBe(1)
	end)
end)

T.describe("Healer trunk: Steady Hand (uninterruptible)", function()
	T.it("with the hook damage and Rebuke no longer end a channel", function()
		T.expect(Channel.resists("damage", 1)).toBe(true)
		T.expect(Channel.resists("interrupt", 1)).toBe(true)
		-- without it the old rules stand: both end a Prayer
		T.expect(Channel.resists("damage", 0)).toBe(false)
		T.expect((Channel.stops("channel", "damage", nil))).toBe(true)
		T.expect((Channel.stops("channel", "interrupt", nil))).toBe(true)
	end)

	T.it("moving, a stun, death and another cast still end it", function()
		for _, event in { "move", "disabled", "death", "cast", "knockback", "noMana" } do
			T.expect(Channel.resists(event :: any, 1)).toBe(false)
		end
	end)

	T.it("the hook names are the ones the nodes give", function()
		T.expect(HealerTrunk.HOOKS.relief).toBe("reliefHeal")
		T.expect(HealerTrunk.HOOKS.idleRegen).toBe("idleRegen")
		T.expect(HealerTrunk.HOOKS.uninterruptible).toBe("uninterruptible")
	end)
end)

T.describe("Healer crown: Clean Touch (bp.cleanse = n)", function()
	T.it("true cleanses everything, a number at most that many, nothing otherwise", function()
		local on, limit = HealerTrunk.cleanseLimit(true)
		T.expect(on).toBe(true)
		T.expect(limit).toBeNil()
		on, limit = HealerTrunk.cleanseLimit(1)
		T.expect(on).toBe(true)
		T.expect(limit).toBe(1)
		on = HealerTrunk.cleanseLimit(nil)
		T.expect(on).toBe(false)
		on = HealerTrunk.cleanseLimit(0)
		T.expect(on).toBe(false)
	end)

	T.it("a limited cleanse takes the harmful effect with the most time left, never a buff", function()
		local entries: { HealerTrunk.Entry } = {
			{ harmful = true, expiresAt = 5, appliedAt = 1 },
			{ harmful = false, expiresAt = 50, appliedAt = 1 }, -- a buff
			{ harmful = true, expiresAt = 12, appliedAt = 2 },
			{ harmful = true, expiresAt = 8, appliedAt = 3 },
		}
		T.expect(HealerTrunk.cleansePick(entries, 1)).toEqual({ 3 })
		T.expect(HealerTrunk.cleansePick(entries, 2)).toEqual({ 4, 3 }) -- descending: safe to remove one by one
		T.expect(HealerTrunk.cleansePick(entries, nil)).toEqual({ 4, 3, 1 })
		T.expect(HealerTrunk.cleansePick(entries, 9)).toEqual({ 4, 3, 1 })
		T.expect(HealerTrunk.cleansePick({ { harmful = false, expiresAt = 9 } }, 1)).toEqual({})
	end)

	T.it("ties on time left go to the newest effect", function()
		local entries: { HealerTrunk.Entry } = {
			{ harmful = true, expiresAt = 10, appliedAt = 1 },
			{ harmful = true, expiresAt = 10, appliedAt = 4 },
		}
		T.expect(HealerTrunk.cleansePick(entries, 1)).toEqual({ 2 })
	end)

	T.it("sources merge: counts add up, a full cleanse wins", function()
		T.expect(HealerTrunk.mergeCleanse(nil, 1)).toBe(1)
		T.expect(HealerTrunk.mergeCleanse(1, 1)).toBe(2)
		T.expect(HealerTrunk.mergeCleanse(true, 1)).toBe(true)
		T.expect(HealerTrunk.mergeCleanse(1, true)).toBe(true)
		T.expect(HealerTrunk.mergeCleanse(nil, nil)).toBeNil()
	end)

	T.it("a modify node's cleanse = 1 reaches the effective Heal; on Purify's full cleanse it stays full", function()
		local heal = SkillData.get("heal") :: SkillData.SkillDef
		local _, bp = Skills.effective(heal, 1, nil, { { cleanse = 1 } })
		T.expect(bp.cleanse).toBe(1)
		local _, plain = Skills.effective(heal, 1, nil, nil)
		T.expect(plain.cleanse).toBeNil()
		local _, both = Skills.effective(heal, 1, nil, { { cleanse = true }, { cleanse = 1 } })
		T.expect(both.cleanse).toBe(true)
	end)
end)
