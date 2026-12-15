--!strict
-- Hunter A P4, the Falconer (lowca/A/PROJEKT.md §3): Logic/Falcon and its numbers in Data/HunterRules.Falcon. The
-- server (Skills/Companion, Services/HunterFalconService, Skills/Types/Support.falconDive) applies these rules.

local Falcon = require("../src/shared/Logic/Falcon")
local HunterRules = require("../src/shared/Data/HunterRules")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local RULES = HunterRules.Falcon

T.describe("hunterfalcon: the permanent falcon", function()
	T.it("strikes at the bought rank, else the level's rank, at least 1", function()
		T.expect(Falcon.rank(4, 7)).toBe(4)
		T.expect(Falcon.rank(0, 7)).toBe(7)
		T.expect(Falcon.rank(0, 0)).toBe(1) -- the Falconer from level 10, before the Falcon's unlock (33)
	end)

	T.it("grows its strike like the Falcon's dmg and doubles it with Talons", function()
		T.expect(Falcon.strikePct(30, 30, 0)).toBeNear(RULES.strikePct, 1e-9)
		T.expect(Falcon.strikePct(60, 30, 0)).toBeNear(RULES.strikePct * 2, 1e-9)
		T.expect(Falcon.strikePct(30, 30, 1)).toBeNear(RULES.strikePct * RULES.talonsMul, 1e-9)
		T.expect(Falcon.strikePct(30, 0, 0)).toBeNear(RULES.strikePct, 1e-9)
	end)

	T.it("keeps its cadence, Lord of the Hunt dives every sovereignDive s", function()
		T.expect(Falcon.interval(0)).toBe(RULES.interval)
		T.expect(Falcon.interval(1)).toBe(RULES.sovereignDive)
		T.expect(Falcon.strikeIsDive(0)).toBe(false)
		T.expect(Falcon.strikeIsDive(1)).toBe(true)
	end)

	T.it("makes the Bow's Falcon a second bird only with the node", function()
		T.expect(Falcon.secondBird(0)).toBeNil()
		T.expect(Falcon.secondBird(1)).toBe(RULES.secondBirdDuration)
		T.expect(RULES.secondBirdDuration).toBe(20)
	end)
end)

T.describe("hunterfalcon: Marked Prey and Lord of the Hunt", function()
	T.it("gives the party markedParty % on the falcon's target, + sovereignMark with the keystone", function()
		T.expect(Falcon.markPct(0, 0)).toBe(0)
		T.expect(Falcon.markPct(0, 1)).toBe(0)
		T.expect(Falcon.markPct(1, 0)).toBe(6)
		T.expect(Falcon.markPct(1, 1)).toBe(6 + 15)
	end)

	T.it("cuts the hunter's own hits by sovereignShots %, never the falcon's", function()
		T.expect(Falcon.shotMul(0, false)).toBe(1)
		T.expect(Falcon.shotMul(1, false)).toBeNear(0.7, 1e-9)
		T.expect(Falcon.shotMul(1, true)).toBe(1)
		T.expect(Falcon.isFalconSkill("falcon")).toBe(true)
		T.expect(Falcon.isFalconSkill("falconDive")).toBe(true)
		T.expect(Falcon.isFalconSkill("huntersMark")).toBe(false)
		T.expect(Falcon.isFalconSkill(nil)).toBe(false)
	end)

	T.it("keeps marks markDuration s and forgets expired ones and a hunter who left", function()
		local marks: Falcon.Marks = {}
		Falcon.mark(marks, "m1", "a", 10)
		Falcon.mark(marks, "m1", "b", 12)
		Falcon.mark(marks, "m2", "a", 10)
		T.expect(#Falcon.markers(marks, "m1", 10 + RULES.markDuration - 0.1)).toBe(2)
		local late = Falcon.markers(marks, "m1", 10 + RULES.markDuration + 0.1)
		T.expect(late).toEqual({ "b" })
		T.expect(#Falcon.markers(marks, "m1", 12 + RULES.markDuration + 0.1)).toBe(0)
		T.expect(marks["m1"]).toBeNil()
		T.expect(#Falcon.markers(marks, "none", 0)).toBe(0)
		Falcon.unmark(marks, "a")
		T.expect(marks["m2"]).toBeNil()
	end)

	T.it("refreshes a mark on a new strike", function()
		local marks: Falcon.Marks = {}
		Falcon.mark(marks, "m1", "a", 0)
		Falcon.mark(marks, "m1", "a", 3)
		T.expect(#Falcon.markers(marks, "m1", RULES.markDuration + 1)).toBe(1)
	end)
end)

T.describe("hunterfalcon: Perfect Duet", function()
	T.it("sends at most one crit-dive every duetGap s", function()
		T.expect(Falcon.duetReady(nil, 0)).toBe(true)
		T.expect(Falcon.duetReady(10, 10 + RULES.duetGap - 0.01)).toBe(false)
		T.expect(Falcon.duetReady(10, 10 + RULES.duetGap)).toBe(true)
	end)
end)

T.describe("hunterfalcon: data", function()
	T.it("has the owner's numbers (PROJEKT §3)", function()
		T.expect(RULES.markedParty).toBe(6)
		T.expect(RULES.blindMiss).toBe(20)
		T.expect(RULES.talonsMul).toBe(2)
		T.expect(RULES.diveShieldPct).toBe(10)
		T.expect(RULES.healCut).toBe(20)
		T.expect(RULES.sovereignMark).toBe(15)
		T.expect(RULES.sovereignDive).toBe(2)
		T.expect(RULES.sovereignShots).toBe(30)
	end)

	T.it("reserves every P4 hook for P4", function()
		for _, id in { "falconCompanion", "falconMark", "falconTalons", "diveBlind", "diveInterrupt", "diveShield" } do
			T.expect(HunterRules.HOOKS[id]).toBe("P4")
		end
		T.expect(HunterRules.HOOKS.diveHealCut).toBe("P4")
		T.expect(HunterRules.HOOKS.duetDive).toBe("P4")
		T.expect(HunterRules.HOOKS.sovereign).toBe("P4")
	end)

	T.it("keeps Dive a falcon skill of both weapons with the texts it needs", function()
		local dive = SkillData.get("falconDive")
		T.expect(dive ~= nil).toBe(true)
		if dive then
			T.expect(dive.needsFalcon).toBe(true)
			T.expect(dive.pool).toBeNil()
		end
		local falcon = SkillData.get("falcon")
		T.expect(falcon ~= nil and falcon.type == "companion").toBe(true)
		for _, key in { "cast.error.noFalcon", "effect.torment", "skill.falconDive.name" } do
			T.expect(pl[key] ~= nil).toBe(true)
			T.expect(en[key] ~= nil).toBe(true)
		end
	end)
end)
