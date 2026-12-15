--!strict
-- Cleric A, the Bastion road (package E): Twin Shield's extra targets, Passing Shield's rest, Warden's save, Last
-- Ward's threshold and 60 s cooldown, Living Fortress's fuse and its 50 % cap (Logic/Bastion, Data/Skills.BASTION),
-- and the breakpoint fields reaching the effective skill (Logic/Skills.effective, as a modify node gives them).

local Bastion = require("../src/shared/Logic/Bastion")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local BASTION = SkillData.BASTION

T.describe("Bastion: Twin Shield (extraTargets)", function()
	T.it("one extra target: the most wounded ally without a shield", function()
		local picked = Bastion.extraTargets({
			{ fraction = 0.3, shielded = true }, -- the main target, already shielded
			{ fraction = 0.8, shielded = false },
			{ fraction = 0.5, shielded = false },
			{ fraction = 0.2, shielded = true },
		}, 1)
		T.expect(picked).toEqual({ 3 })
	end)

	T.it("2 targets in total with extraTargets 1; more only when asked, never a shielded one twice", function()
		local list = {
			{ fraction = 1, shielded = false },
			{ fraction = 0.9, shielded = false },
			{ fraction = 0.4, shielded = true },
		}
		T.expect(Bastion.extraTargets(list, 1)).toEqual({ 2 })
		T.expect(Bastion.extraTargets(list, 2)).toEqual({ 2, 1 }) -- full HP counts: the shield comes before the blow
		T.expect(Bastion.extraTargets(list, 5)).toEqual({ 2, 1 })
		T.expect(Bastion.extraTargets(list, 0)).toEqual({})
		T.expect(Bastion.extraTargets({}, 1)).toEqual({})
	end)

	T.it("ties go to the first ally", function()
		T.expect(Bastion.extraTargets({
			{ fraction = 0.5, shielded = false },
			{ fraction = 0.5, shielded = false },
		}, 1)).toEqual({ 1 })
	end)

	T.it("a modify node's extraTargets / shieldPass reach the effective Shield of Faith", function()
		local shield = SkillData.get("shieldOfFaith") :: SkillData.SkillDef
		local _, bp = Skills.effective(shield, 1, nil, { { extraTargets = 1 }, { shieldPass = true } })
		T.expect(bp.extraTargets).toBe(1)
		T.expect(bp.shieldPass).toBe(true)
		local _, plain = Skills.effective(shield, 1, nil, nil)
		T.expect(plain.extraTargets).toBeNil()
	end)
end)

T.describe("Bastion: Passing Shield (shieldPass)", function()
	T.it("the rest of an expiring shield moves on; a broken or already passed one gives nothing", function()
		T.expect(Bastion.passRest(140, false)).toBe(140)
		T.expect(Bastion.passRest(0, false)).toBe(0) -- broke
		T.expect(Bastion.passRest(0.4, false)).toBe(0)
		T.expect(Bastion.passRest(140, true)).toBe(0) -- once per cast
	end)

	T.it("goes to the most wounded ally without a shield, nobody when all are full or shielded", function()
		T.expect(Bastion.passTarget({
			{ fraction = 0.7, shielded = false },
			{ fraction = 0.2, shielded = true },
			{ fraction = 0.4, shielded = false },
		})).toBe(3)
		T.expect(Bastion.passTarget({ { fraction = 1, shielded = false }, { fraction = 0.1, shielded = true } }))
			.toBeNil()
		T.expect(Bastion.passTarget({})).toBeNil()
		T.expect(BASTION.passRadius).toBe(30)
	end)
end)

T.describe("Bastion: Warden (wardenSave)", function()
	T.it("a shield saved the bearer only when the blow was lethal without it and is not after it", function()
		T.expect(Bastion.lethalSaved(100, 150, 60)).toBe(true)
		T.expect(Bastion.lethalSaved(100, 100, 0)).toBe(true)
		T.expect(Bastion.lethalSaved(100, 150, 100)).toBe(false) -- still lethal
		T.expect(Bastion.lethalSaved(100, 80, 0)).toBe(false) -- never was lethal
		T.expect(Bastion.lethalSaved(0, 10, 0)).toBe(false)
	end)

	T.it("the shield: the hook % of the saved ally's max HP, for 6 s", function()
		T.expect(Bastion.wardenShield(2000, 20)).toBe(400)
		T.expect(Bastion.wardenShield(2000, 0)).toBe(0)
		T.expect(Bastion.wardenShield(0, 20)).toBe(0)
		T.expect(BASTION.wardenDuration).toBe(6)
		T.expect(BASTION.shields[BASTION.wardenKey]).toBeNil() -- Warden's own shield never triggers Warden
		T.expect(BASTION.shields.shieldOfFaith).toBe(true)
	end)
end)

T.describe("Bastion: Last Ward (autoShield)", function()
	T.it("below the hook % of max HP, alive", function()
		T.expect(Bastion.autoShieldDue(190, 1000, 20, nil, 0)).toBe(true)
		T.expect(Bastion.autoShieldDue(200, 1000, 20, nil, 0)).toBe(false)
		T.expect(Bastion.autoShieldDue(0, 1000, 20, nil, 0)).toBe(false) -- dead
		T.expect(Bastion.autoShieldDue(100, 1000, 0, nil, 0)).toBe(false) -- no node
	end)

	T.it("cooldown 60 s per Cleric", function()
		T.expect(BASTION.autoCooldown).toBe(60)
		local ready = Bastion.autoShieldReadyAt(100)
		T.expect(ready).toBe(160)
		T.expect(Bastion.autoShieldDue(50, 1000, 20, ready, 159.9)).toBe(false)
		T.expect(Bastion.autoShieldDue(50, 1000, 20, ready, 160)).toBe(true)
		T.expect(BASTION.autoRadius).toBe(30)
		T.expect(BASTION.autoSkill).toBe("shieldOfFaith")
		T.expect(SkillData.get(BASTION.autoSkill)).toBeTruthy()
	end)
end)

T.describe("Bastion: Living Fortress (fortressShield)", function()
	T.it("Bastion shields have no time but the 60 s fuse; other shields and no keystone keep theirs", function()
		T.expect(Bastion.shieldDuration("shieldOfFaith", 8, 50)).toBe(BASTION.fortressFuse)
		T.expect(BASTION.fortressFuse).toBe(60)
		T.expect(Bastion.shieldDuration("shieldOfFaith", 8, 0)).toBe(8)
		T.expect(Bastion.shieldDuration("emberShield", 8, 50)).toBe(8)
	end)

	T.it("overheal grows the shield up to 50 % of max HP, never shrinks it", function()
		T.expect(Bastion.fortressGrow(100, 150, 1000, 50)).toBe(150)
		T.expect(Bastion.fortressGrow(400, 300, 1000, 50)).toBe(100) -- capped at 500
		T.expect(Bastion.fortressGrow(500, 300, 1000, 50)).toBe(0)
		T.expect(Bastion.fortressGrow(600, 300, 1000, 50)).toBe(0) -- already above: stays as it is
		T.expect(Bastion.fortressGrow(100, 0, 1000, 50)).toBe(0)
		T.expect(Bastion.fortressGrow(100, 50, 1000, 0)).toBe(0)
	end)
end)
