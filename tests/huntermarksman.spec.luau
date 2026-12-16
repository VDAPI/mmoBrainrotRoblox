--!strict
-- Hunter A (P6b): the Marksman's node rules in pure logic (Logic/HunterMarksman) and their numbers
-- (Data/HunterRules/Marksman): pool roles for both weapons, Weak Spot, Finisher, Deadly Arrow, One Shot, Lone Wolf,
-- King's Arrow's aim, Verdict, Countdown (other skills only, once per cast, once per gap, off with One Shot), Unmoved.

local HunterMarksman = require("../src/shared/Logic/HunterMarksman")
local HunterRules = require("../src/shared/Data/HunterRules")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local R = HunterRules.Marksman

T.describe("Hunter Marksman: data and hooks (P6b)", function()
	T.it("matches PROJEKT §1 (Hunter A P8 retune: Weak Spot, Lone Wolf, Finisher, Deadly Arrow, One Shot)", function()
		T.expect(R.weakSpotPerStack).toBe(1)
		T.expect(R.weakSpotMax).toBe(5)
		T.expect(R.countdownCrits).toBe(3)
		T.expect(R.countdownGap).toBe(12)
		T.expect(R.verdictHp).toBe(20)
		T.expect(R.splitArmor).toBe(10)
		T.expect(R.sharedCrit).toBe(10)
		T.expect(R.sharedDuration).toBe(5)
		T.expect(R.loneBonus).toBe(5)
		T.expect(R.finisherHp).toBe(30)
		T.expect(R.finisherMul).toBe(1.15)
		T.expect(R.kingsAim).toBe(0.5)
		T.expect(R.deadlyHp).toBe(35)
		T.expect(R.deadlyMul).toBe(1.2)
		T.expect(R.oneShotMul).toBe(1)
		T.expect(R.oneShotOthers).toBe(2)
	end)
	T.it("reserves every marks* hook for P6b, none taken by older hooks", function()
		local ids = {
			"marksWeakSpot",
			"marksPatience",
			"marksExecutioner",
			"marksKingsArrow",
			"marksDeadlyArrow",
			"marksFinisher",
			"marksSplitArmor",
			"marksCountdown",
			"marksVerdict",
			"marksUnmoved",
			"marksSharedTarget",
			"marksLoneWolf",
			"marksOneShot",
		}
		for _, id in ids do
			T.expect(HunterRules.HOOKS[id]).toBe("P6b")
		end
	end)
	T.it("finds S1 / S2 / S3 of both pools by role", function()
		local s1 = HunterMarksman.roleSkills("S1")
		local s3 = HunterMarksman.roleSkills("S3")
		T.expect(table.find(s1, "aimedShot") ~= nil).toBe(true)
		T.expect(table.find(s1, "heavyBolt") ~= nil).toBe(true)
		T.expect(table.find(s3, "heartseeker") ~= nil).toBe(true)
		T.expect(table.find(s3, "deadlyBolt") ~= nil).toBe(true)
		for _, id in s3 do
			T.expect((SkillData.get(id) :: any).class).toBe("Hunter")
		end
		T.expect(HunterMarksman.roleOf("doubleShot")).toBe("S2")
		T.expect(HunterMarksman.roleOf("venomArrow")).toBe("S2")
		T.expect(HunterMarksman.roleOf(nil)).toBeNil()
		T.expect(HunterMarksman.ownFinisherHp("heartseeker")).toBe(20)
		T.expect(HunterMarksman.ownFinisherHp("deadlyBolt")).toBeNil()
	end)
end)

T.describe("Hunter Marksman: damage rules (P6b)", function()
	T.it("Weak Spot builds on the selected target up to weakSpotMax stacks", function()
		local state: HunterMarksman.WeakState = { stacks = 0 }
		T.expect(HunterMarksman.weakSpot(state, "m1", "m1", false)).toBe(1)
		T.expect(HunterMarksman.weakSpot(state, "m1", "m1", false)).toBeNear(1 + R.weakSpotPerStack / 100, 1e-9)
		for _ = 1, 20 do
			HunterMarksman.weakSpot(state, "m1", "m1", false)
		end
		T.expect(state.stacks).toBe(R.weakSpotMax)
		T.expect(HunterMarksman.weakSpot(state, "m1", "m1", false))
			.toBeNear(1 + R.weakSpotMax * R.weakSpotPerStack / 100, 1e-9)
		-- another enemy (not selected) and noProc hits neither build nor reset
		T.expect(HunterMarksman.weakSpot(state, "m2", "m1", false)).toBe(1)
		T.expect(HunterMarksman.weakSpot(state, "m1", "m1", true)).toBe(1)
		T.expect(state.stacks).toBe(R.weakSpotMax)
		-- a new selected target starts again
		T.expect(HunterMarksman.weakSpot(state, "m2", "m2", false)).toBe(1)
		T.expect(state.stacks).toBe(1)
	end)
	T.it("Finisher: S1 and S2 under 30 % only", function()
		T.expect(HunterMarksman.finisherMul("S1", 29)).toBe(R.finisherMul)
		T.expect(HunterMarksman.finisherMul("S2", 10)).toBe(R.finisherMul)
		T.expect(HunterMarksman.finisherMul("S1", 30)).toBe(1)
		T.expect(HunterMarksman.finisherMul("S3", 10)).toBe(1)
		T.expect(HunterMarksman.finisherMul(nil, 10)).toBe(1)
	end)
	T.it("Deadly Arrow: S3 x deadlyMul under 35 %, never on top of the skill's own finisher", function()
		T.expect(HunterMarksman.deadlyMul("S3", 34, nil)).toBe(R.deadlyMul)
		T.expect(HunterMarksman.deadlyMul("S3", 35, nil)).toBe(1)
		T.expect(HunterMarksman.deadlyMul("S1", 10, nil)).toBe(1)
		T.expect(HunterMarksman.deadlyMul("S3", 30, 20)).toBe(R.deadlyMul) -- Heartseeker between its line and 35 %
		T.expect(HunterMarksman.deadlyMul("S3", 15, 20)).toBe(1) -- its own x2 works there
	end)
	T.it("One Shot: S3 x oneShotMul and a sure crit, everything else -oneShotOthers %", function()
		local mul, crit = HunterMarksman.oneShot("S3")
		T.expect(mul).toBe(R.oneShotMul)
		T.expect(crit).toBe(true)
		local other, sure = HunterMarksman.oneShot("S1")
		T.expect(other).toBeNear(1 - R.oneShotOthers / 100, 1e-9)
		T.expect(sure).toBe(false)
		T.expect((HunterMarksman.oneShot(nil))).toBeNear(1 - R.oneShotOthers / 100, 1e-9) -- basic attacks too
	end)
	T.it("Lone Wolf: +loneBonus % only with nobody near", function()
		T.expect(HunterMarksman.loneMul(0)).toBeNear(1 + R.loneBonus / 100, 1e-9)
		T.expect(HunterMarksman.loneMul(1)).toBe(1)
	end)
	T.it("hpPct clamps and treats unknown as full", function()
		T.expect(HunterMarksman.hpPct(25, 100)).toBe(25)
		T.expect(HunterMarksman.hpPct(nil, 100)).toBe(100)
		T.expect(HunterMarksman.hpPct(150, 100)).toBe(100)
	end)
end)

T.describe("Hunter Marksman: cooldown rules (P6b)", function()
	T.it("King's Arrow aims 0.5 s shorter, never below its floor", function()
		T.expect(HunterMarksman.aimTime(1.5)).toBe(1)
		T.expect(HunterMarksman.aimTime(0.6)).toBe(R.kingsAimMin)
		T.expect(HunterMarksman.aimTime(0.2)).toBe(0.2)
		T.expect(HunterMarksman.aimTime(0)).toBe(0)
	end)
	T.it("Verdict: an S3 kill under 20 %", function()
		T.expect(HunterMarksman.verdict("S3", 19)).toBe(true)
		T.expect(HunterMarksman.verdict("S3", 20)).toBe(false)
		T.expect(HunterMarksman.verdict("S1", 5)).toBe(false)
	end)
	T.it("Countdown counts crits of other skills once per cast", function()
		local state: HunterMarksman.CountdownState = { count = 0 }
		T.expect(HunterMarksman.countCrit(state, "heartseeker", false, 0)).toBe(false) -- the S3 itself
		T.expect(HunterMarksman.countCrit(state, "deadlyBolt", false, 0)).toBe(false)
		T.expect(HunterMarksman.countCrit(state, nil, false, 0)).toBe(false) -- a basic attack
		T.expect(HunterMarksman.countCrit(state, "arrowRain", true, 0)).toBe(false) -- noProc
		T.expect(HunterMarksman.countCrit(state, "arrowRain", false, 1)).toBe(true)
		T.expect(HunterMarksman.countCrit(state, "arrowRain", false, 1.1)).toBe(false) -- the same cast's next target
		T.expect(state.count).toBe(1)
		T.expect(HunterMarksman.countCrit(state, "arrowRain", false, 3)).toBe(true)
		T.expect(HunterMarksman.countdownReady(state, 3, false)).toBe(false)
		HunterMarksman.countCrit(state, "aimedShot", false, 4)
		T.expect(state.count).toBe(3)
		T.expect(HunterMarksman.countdownReady(state, 4, true)).toBe(false) -- One Shot turns it off
		T.expect(HunterMarksman.countdownReady(state, 4, false)).toBe(true)
		HunterMarksman.countdownSpent(state, 4)
		T.expect(state.count).toBe(0)
	end)
	T.it("Countdown resets at most once per 12 s", function()
		local state: HunterMarksman.CountdownState = { count = 0, resetAt = 0 }
		for i = 1, 3 do
			HunterMarksman.countCrit(state, "doubleShot", false, i)
		end
		T.expect(HunterMarksman.countdownReady(state, 11.9, false)).toBe(false)
		T.expect(HunterMarksman.countdownReady(state, 12, false)).toBe(true)
		-- crits beyond the need wait at the cap
		HunterMarksman.countCrit(state, "volley", false, 6)
		T.expect(state.count).toBe(3)
	end)
	T.it("Unmoved needs full Focus", function()
		T.expect(HunterMarksman.unmoved(1, 1)).toBe(true)
		T.expect(HunterMarksman.unmoved(2, 3)).toBe(false)
		T.expect(HunterMarksman.unmoved(0, 0)).toBe(false)
	end)
end)
