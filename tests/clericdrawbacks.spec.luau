--!strict
-- Kapłan A, package Z: keystone drawbacks. modify.bp `scale` (Logic/Skills.effective), the hooks noCrit (Logic/Damage
-- params.noCrit), noHealCrit, noSelfHeal and uncappedArea, and a skill's maxTargets (Logic/Drawbacks).

local Damage = require("../src/shared/Logic/Damage")
local Drawbacks = require("../src/shared/Logic/Drawbacks")
local Rng = require("../src/shared/Logic/Rng")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local function heal(): SkillData.SkillDef
	return SkillData.get("heal") :: SkillData.SkillDef
end

T.describe("Cleric drawbacks (Kapłan A, Z)", function()
	T.it("scale 0.6 on Heal: both heal fields x0.6 at every rank, the amount too", function()
		local skill = heal()
		local mod: any = { scale = { healHp = 0.6, healMag = 0.6 } }
		for _, rank in { 1, 5, skill.maxLevel } do
			local def = Skills.effective(skill, rank, nil, { mod }, false)
			T.expect(Skills.valueAt(def, "healHp", rank)).toBeNear(Skills.valueAt(skill, "healHp", rank) * 0.6, 1e-9)
			T.expect(Skills.valueAt(def, "healMag", rank)).toBeNear(Skills.valueAt(skill, "healMag", rank) * 0.6, 1e-9)
			local base = Skills.healAmount(skill, rank, "heal", 1000, 200, 40)
			T.expect(Skills.healAmount(def, rank, "heal", 1000, 200, 40)).toBeNear(base * 0.6, 1e-6)
		end
		-- the data stays as it was
		T.expect(Skills.valueAt(skill, "healHp", 1)).toBe(Skills.valueAt(heal(), "healHp", 1))
	end)

	T.it("scale comes after additions, factors multiply, a missing field stays missing, no behaviour key", function()
		local skill = heal()
		local rank = skill.maxLevel
		local mods: { any } = {
			{ scale = { healHp = 0.5 } },
			{ values = { healHp = 4 } },
			{ scale = { healHp = 0.5, noSuchField = 2 } },
		}
		local def, behaviour = Skills.effective(skill, rank, nil, mods, false)
		T.expect(Skills.valueAt(def, "healHp", rank)).toBeNear((Skills.valueAt(skill, "healHp", rank) + 4) * 0.25, 1e-9)
		T.expect(def.values.noSuchField).toBeNil()
		T.expect((behaviour :: any).scale).toBeNil()
		-- Living Fortress: Circle of Light heals half
		local circle = SkillData.get("circleOfLight") :: SkillData.SkillDef
		local half = Skills.effective(circle, 1, nil, { { scale = { healHp = 0.5 } } :: any }, false)
		T.expect(Skills.valueAt(half, "healHp", 1)).toBeNear(Skills.valueAt(circle, "healHp", 1) * 0.5, 1e-9)
	end)

	T.it("noCrit: no crit at 100 % chance nor a forced one; without it the hit crits", function()
		local attacker: Damage.Attacker =
			{ level = 10, physAtk = 100, magAtk = 0, critChance = 100, critDmg = 200, accuracy = 0 }
		local defender: Damage.Defender = { armor = 0, mres = 0, dodge = 0, res = {} }
		T.expect(Damage.computeDamage(attacker, defender, { kind = "phys" }, Rng.new(3)).crit).toBe(true)
		for seed = 1, 20 do
			local hit = Damage.computeDamage(attacker, defender, { kind = "phys", noCrit = true }, Rng.new(seed))
			T.expect(hit.crit).toBe(false)
		end
		local forced =
			Damage.computeDamage(attacker, defender, { kind = "phys", forceCrit = true, noCrit = true }, Rng.new(5))
		T.expect(forced.crit).toBe(false)
	end)

	T.it("noHealCrit: the heal crit chance drops to 0 only with the hook", function()
		local chance = Skills.healCritChance(40, 50)
		T.expect(chance > 0).toBe(true)
		T.expect(Drawbacks.healCritChance(chance, 0)).toBe(chance)
		T.expect(Drawbacks.healCritChance(chance, 1)).toBe(0)
	end)

	T.it("noSelfHeal: no heal on yourself; allies and shields are untouched", function()
		T.expect(Drawbacks.healLands(true, false, 1)).toBe(false)
		T.expect(Drawbacks.healLands(false, false, 1)).toBe(true)
		T.expect(Drawbacks.healLands(true, true, 1)).toBe(true)
		T.expect(Drawbacks.healLands(true, false, 0)).toBe(true)
		T.expect(Drawbacks.healLands(true, false, nil)).toBe(true)
	end)

	T.it("areaCap: skill cap, a node's cap over it, uncappedArea (field or hook) lifts it", function()
		T.expect(Drawbacks.areaCap(nil, nil, 0)).toBeNil()
		T.expect(Drawbacks.areaCap(5, nil, 0)).toBe(5)
		T.expect(Drawbacks.areaCap(5, { maxTargets = 3 }, 0)).toBe(3)
		T.expect(Drawbacks.areaCap(nil, { maxTargets = 0 }, 0)).toBe(1)
		T.expect(Drawbacks.areaCap(5, { uncappedArea = true }, 0)).toBeNil()
		T.expect(Drawbacks.areaCap(5, { maxTargets = 3 }, 1)).toBeNil()
	end)

	T.it("nearest: keeps the nearest under the cap in their order, everyone without a cap", function()
		local d = { 9, 2, 5, 2, 1 }
		T.expect(Drawbacks.nearest(d, nil)).toEqual({ 1, 2, 3, 4, 5 })
		T.expect(Drawbacks.nearest(d, 5)).toEqual({ 1, 2, 3, 4, 5 })
		T.expect(Drawbacks.nearest(d, 3)).toEqual({ 2, 4, 5 })
		T.expect(Drawbacks.nearest(d, 1)).toEqual({ 5 })
		T.expect(Drawbacks.nearest({}, 2)).toEqual({})
	end)
end)
