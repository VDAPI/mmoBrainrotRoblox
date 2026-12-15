--!strict
-- Hunter A (P6d): the Falconer's Guide and Skirmisher in pure logic (Logic/HunterScout), the hooked cooldown charges
-- (Logic/SkillCharges, on Logic/Roll's charges) and their numbers (Data/HunterRules/Scout): every rule is the identity
-- at hook 0.

local HunterRules = require("../src/shared/Data/HunterRules")
local HunterScout = require("../src/shared/Logic/HunterScout")
local Roll = require("../src/shared/Logic/Roll")
local SkillCharges = require("../src/shared/Logic/SkillCharges")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local S = HunterRules.Scout

T.describe("Hunter Scout: data (P6d)", function()
	T.it("the hooks belong to P6d and are /hook-safe ids", function()
		for _, id in
			{
				"vigilance",
				"warning",
				"woundedTrail",
				"nagCry",
				"markFast",
				"markDeep",
				"commander",
				"shadowStep",
				"decoy",
				"duel",
				"harass",
				"frailty",
				"disengageCharges",
			}
		do
			T.expect(HunterRules.HOOKS[id]).toBe("P6d")
			T.expect(string.match(id, "^%a+$") ~= nil).toBe(true)
		end
	end)

	T.it("names skills that exist, the O1 of each Hunter pool", function()
		T.expect(SkillData.get(S.MARK_SKILL) ~= nil).toBe(true)
		T.expect(SkillData.get(S.CRY_SKILL) ~= nil).toBe(true)
		for id in S.ESCAPE_SKILLS do
			local def = SkillData.get(id)
			T.expect(def ~= nil and def.role == "O1" and def.class == "Hunter").toBe(true)
		end
		for id in S.CHARGE_HOOKS do
			T.expect(SkillData.get(id) ~= nil).toBe(true)
		end
	end)

	T.it("Retreat and Elusive give 2 and 3 Disengage charges, together still 3", function()
		local hookName = SkillCharges.hookFor(S.CHARGE_HOOKS, "disengage") :: string
		T.expect(HunterRules.HOOKS[hookName]).toBe("P6d")
		T.expect(SkillCharges.count(nil, S.retreatCharges, S.maxDisengageCharges)).toBe(2)
		T.expect(SkillCharges.count(nil, S.elusiveCharges, S.maxDisengageCharges)).toBe(3)
		T.expect(SkillCharges.count(nil, S.retreatCharges + S.elusiveCharges, S.maxDisengageCharges)).toBe(3)
	end)
end)

T.describe("Hunter Scout: SkillCharges (P6d)", function()
	T.it("leaves every skill without a hook entry as it was", function()
		T.expect(SkillCharges.hookFor(S.CHARGE_HOOKS, "huntersMark")).toBe(nil)
		T.expect(SkillCharges.count(nil, 0, 3)).toBe(nil)
		T.expect(SkillCharges.count(2, 0, 3)).toBe(2)
		T.expect(SkillCharges.count(nil, nil, nil)).toBe(nil)
	end)

	T.it("adds whole charges, never below the skill's own, under the cap", function()
		T.expect(SkillCharges.count(nil, 1.7, nil)).toBe(2)
		T.expect(SkillCharges.count(2, 1, nil)).toBe(3)
		T.expect(SkillCharges.count(4, 2, 3)).toBe(4)
		T.expect(SkillCharges.count(nil, -2, 3)).toBe(nil)
	end)

	T.it("drives Roll's charges: two quick casts, then the cooldown", function()
		local max = SkillCharges.count(nil, S.retreatCharges, S.maxDisengageCharges) :: number
		local state = Roll.newCharges(max)
		T.expect(Roll.chargeCast(state, 0, 10, max)).toBe(true)
		T.expect(Roll.chargeCast(state, 0.5, 10, max)).toBe(true)
		T.expect(Roll.chargeCast(state, 1, 10, max)).toBe(false)
		T.expect(Roll.chargeCast(state, 10, 10, max)).toBe(true)
	end)
end)

T.describe("Hunter Scout: rules (P6d)", function()
	T.it("the Mark: Deep Mark adds and stays on monsters, Wounded Trail jumps", function()
		local base = { value = 6, duration = 10, jump = nil }
		local same = HunterScout.mark(base, 0, 0, false)
		T.expect(same.value).toBe(6)
		T.expect(same.duration).toBe(10)
		T.expect(same.jump).toBe(nil)
		local deep = HunterScout.mark(base, S.deepMark, 0, false)
		T.expect(deep.value).toBe(6 + S.deepMark)
		T.expect(deep.duration).toBe(S.deepMarkDuration)
		T.expect(HunterScout.mark(base, S.deepMark, 0, true).duration).toBe(10)
		T.expect(HunterScout.mark(base, 0, S.trailRadius, false).jump).toBe(S.trailRadius)
		T.expect(HunterScout.mark({ value = 6, duration = 10, jump = 30 }, 0, S.trailRadius, false).jump).toBe(30)
	end)

	T.it("Quick Mark halves the cooldown, capped", function()
		T.expect(HunterScout.markCooldown(25, 0)).toBe(25)
		T.expect(HunterScout.markCooldown(25, S.quickMarkCdr)).toBeNear(12.5, 1e-9)
		T.expect(HunterScout.markCooldown(20, 500)).toBeNear(20 * (1 - S.maxMarkCdr / 100), 1e-9)
	end)

	T.it("Harass strengthens slows", function()
		T.expect(HunterScout.slow(30, 0)).toBe(30)
		T.expect(HunterScout.slow(30, S.harassSlow)).toBeNear(45, 1e-9)
	end)

	T.it("Duel counts only one on one against a player", function()
		T.expect(HunterScout.duelMul(true, 0, 0)).toBe(1)
		T.expect(HunterScout.duelMul(false, 0, S.duelBonus)).toBe(1)
		T.expect(HunterScout.duelMul(true, 1, S.duelBonus)).toBe(1)
		T.expect(HunterScout.duelMul(true, 0, S.duelBonus)).toBeNear(1 + S.duelBonus / 100, 1e-9)
	end)

	T.it("Commander: the best ally's Mark counts, a stranger's does not", function()
		T.expect(HunterScout.commanderCrit({})).toBe(0)
		T.expect(HunterScout.commanderCrit({ { ally = false, commander = S.commanderCrit } })).toBe(0)
		T.expect(HunterScout.commanderCrit({
			{ ally = true, commander = 5 },
			{ ally = true, commander = S.commanderCrit },
		})).toBe(S.commanderCrit)
	end)

	T.it("Elusive's drawback takes max HP, capped", function()
		T.expect(HunterScout.frailtyPct(0)).toBe(0)
		T.expect(HunterScout.frailtyPct(S.elusiveFrailty)).toBe(-S.elusiveFrailty)
		T.expect(HunterScout.frailtyPct(500)).toBe(-S.maxFrailty)
	end)

	T.it("O1 is Wind Step or Camouflage", function()
		T.expect(HunterScout.isEscape("windstep")).toBe(true)
		T.expect(HunterScout.isEscape("camouflage")).toBe(true)
		T.expect(HunterScout.isEscape("disengage")).toBe(false)
	end)
end)
