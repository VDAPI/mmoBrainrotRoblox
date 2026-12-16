--!strict
-- Hunter A P6c, the Trapper's venom (lowca/A/PROJEKT.md §2): Logic/HunterVenom and its numbers in
-- Data/HunterRules.Trapper. Every hook works only above 0: a character without the nodes plays as before.

local HunterRules = require("../src/shared/Data/HunterRules")
local HunterVenom = require("../src/shared/Logic/HunterVenom")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local RULES = HunterRules.Trapper
local HOOKS = {
	"venomTips",
	"contagion",
	"huntingGround",
	"thrift",
	"toxicologist",
	"poisonCap",
	"venomBurst",
	"paralysis",
	"toxicCloud",
	"epidemic",
	"basilisk",
	"corrosive",
	"reaper",
	"forestCure",
	"plague",
}

local function role(id: string): string?
	local def = SkillData.get(id) :: any
	return def and def.role
end

T.describe("Trapper's venom: the hooks and numbers (Hunter A P6c)", function()
	T.it("reserves every hook for P6c", function()
		for _, id in HOOKS do
			T.expect({ id, HunterRules.HOOKS[id] }).toEqual({ id, "P6c" })
		end
	end)
	T.it("keeps the project's numbers", function()
		T.expect(RULES.crossbowStacks).toBe(2)
		T.expect(RULES.bowStacks).toBe(1)
		T.expect(SkillData.CROSSBOW.tipStacks).toBe(5)
		T.expect(RULES.capVirulent).toBe(8)
		T.expect(HunterRules.Snare.huntingGroundSlow).toBe(30)
		T.expect(RULES.toxicologistGuard).toBe(15)
		T.expect(RULES.paralysisStacks).toBe(5)
		T.expect(RULES.paralysisSlow).toBe(30)
		T.expect(RULES.epidemicTargets).toBe(3)
		T.expect(RULES.corrosiveArmor).toBe(15)
		T.expect(RULES.reaperBelow).toBe(25)
		T.expect(RULES.reaperMul).toBe(3) -- Hunter A P8 (was 2)
		T.expect(RULES.forestCureHeal).toBe(3)
		T.expect(RULES.plagueInterval).toBe(2)
		T.expect(RULES.plagueDirectPenalty).toBe(10) -- Hunter A P8 (was 35)
	end)
	T.it("A1 / A2 / S3 are the roles of both pools' skills", function()
		T.expect(role("arrowRain")).toBe("A1")
		T.expect(role("volley")).toBe("A2")
		T.expect(role("piercingArrow")).toBe("A1")
		T.expect(role("venomSnare")).toBe("A2")
		T.expect(role("heartseeker")).toBe(RULES.BURST_ROLE)
		T.expect(role("deadlyBolt")).toBe(RULES.BURST_ROLE)
	end)
end)

T.describe("Trapper's venom: Venom Tips and the stack limit", function()
	T.it("tips A1 and A2 only, a crossbow skill with 2 stacks", function()
		T.expect({ HunterVenom.tip("A1", "bow", 1) }).toEqual({ RULES.tipPct, 1 })
		T.expect({ HunterVenom.tip("A2", "crossbow", 1) }).toEqual({ RULES.tipPct, 2 })
		T.expect({ HunterVenom.tip("S1", "bow", 1) }).toEqual({ 0, 0 })
		T.expect({ HunterVenom.tip(nil, "bow", 1) }).toEqual({ 0, 0 })
	end)
	T.it("does nothing without the hook", function()
		T.expect({ HunterVenom.tip("A1", "crossbow", 0) }).toEqual({ 0, 0 })
		T.expect(HunterVenom.snareStacks(0, true)).toBe(0)
	end)
	T.it("your snares tip by the main weapon", function()
		T.expect(HunterVenom.snareStacks(1, false)).toBe(1)
		T.expect(HunterVenom.snareStacks(1, true)).toBe(2)
	end)
	T.it("the limit is 5, Virulent Venom 8", function()
		T.expect(HunterVenom.cap(0)).toBe(5)
		T.expect(HunterVenom.cap(1)).toBe(8)
		T.expect(HunterVenom.addStacks(0, 1, 5)).toBe(1)
		T.expect(HunterVenom.addStacks(4, 2, 5)).toBe(5)
		T.expect(HunterVenom.addStacks(4, 2, 8)).toBe(6)
		T.expect(HunterVenom.addStacks(3, 0, 5)).toBe(4) -- at least one
	end)
end)

T.describe("Trapper's venom: the trunk's choices", function()
	T.it("Contagion passes to 1, Epidemic to 3, nothing without them", function()
		T.expect(HunterVenom.spreadCount(0, 0)).toBe(0)
		T.expect(HunterVenom.spreadCount(1, 0)).toBe(1)
		T.expect(HunterVenom.spreadCount(1, 1)).toBe(3)
		T.expect(HunterVenom.spreadCount(0, 1)).toBe(3)
	end)
	T.it("Thrift pays per caught enemy, capped", function()
		T.expect(HunterVenom.thriftEnergy(0, 3)).toBe(0)
		T.expect(HunterVenom.thriftEnergy(1, 0)).toBe(0)
		T.expect(HunterVenom.thriftEnergy(1, 2)).toBe(2 * HunterRules.Snare.thriftEnergy)
		T.expect(HunterVenom.thriftEnergy(1, 99)).toBe(RULES.thriftMax * HunterRules.Snare.thriftEnergy)
	end)
	T.it("Toxicologist guards only against a poisoned attacker", function()
		T.expect(HunterVenom.guard(1, true)).toBe(15)
		T.expect(HunterVenom.guard(1, false)).toBe(0)
		T.expect(HunterVenom.guard(0, true)).toBe(0)
	end)
	T.it("Hunting Ground's circles", function()
		local circles = { { x = 0, z = 0, radius = 5 } }
		T.expect(HunterVenom.inCircle(3, 4, circles)).toBe(true)
		T.expect(HunterVenom.inCircle(4, 4, circles)).toBe(false)
		T.expect(HunterVenom.inCircle(0, 0, {})).toBe(false)
	end)
end)

T.describe("Trapper's venom: the Poisoner", function()
	T.it("Venom Burst: S3 only, more per stack, capped", function()
		T.expect(HunterVenom.bursts(1, "S3")).toBe(true)
		T.expect(HunterVenom.bursts(1, "A1")).toBe(false)
		T.expect(HunterVenom.bursts(0, "S3")).toBe(false)
		T.expect(HunterVenom.burstMul(0)).toBe(1)
		T.expect(HunterVenom.burstMul(5)).toBe(1 + 5 * RULES.burstPerStack / 100)
		T.expect(HunterVenom.burstMul(99)).toBe(HunterVenom.burstMul(RULES.burstMaxStacks))
	end)
	T.it("Paralysis from 5 stacks", function()
		T.expect(HunterVenom.paralyzed(1, 4)).toBe(false)
		T.expect(HunterVenom.paralyzed(1, 5)).toBe(true)
		T.expect(HunterVenom.paralyzed(0, 8)).toBe(false)
	end)
	T.it("Toxic Cloud: A1 and A2, one cloud per cast", function()
		T.expect(HunterVenom.leavesCloud(1, "A1")).toBe(true)
		T.expect(HunterVenom.leavesCloud(1, "A2")).toBe(true)
		T.expect(HunterVenom.leavesCloud(1, "S3")).toBe(false)
		T.expect(HunterVenom.leavesCloud(0, "A1")).toBe(false)
		local last = { skill = "arrowRain", at = 10 }
		T.expect(HunterVenom.sameCast(last, "arrowRain", 10.2)).toBe(true)
		T.expect(HunterVenom.sameCast(last, "arrowRain", 11)).toBe(false)
		T.expect(HunterVenom.sameCast(last, "volley", 10.1)).toBe(false)
		T.expect(HunterVenom.sameCast(nil, "volley", 10.1)).toBe(false)
	end)
	T.it("Basilisk holds on a boss in range only", function()
		T.expect(HunterVenom.basiliskHolds(1, true, 20)).toBe(true)
		T.expect(HunterVenom.basiliskHolds(1, false, 20)).toBe(false)
		T.expect(HunterVenom.basiliskHolds(1, true, RULES.basiliskRange + 1)).toBe(false)
		T.expect(HunterVenom.basiliskHolds(1, true, nil)).toBe(false)
		T.expect(HunterVenom.basiliskHolds(0, true, 5)).toBe(false)
	end)
	T.it("Reaper multiplies a tick under 25% HP (reaperMul)", function()
		T.expect(HunterVenom.reaperExtra(1, 0.2, 10)).toBe(10 * (RULES.reaperMul - 1))
		T.expect(HunterVenom.reaperExtra(1, 0.25, 10)).toBe(0)
		T.expect(HunterVenom.reaperExtra(0, 0.1, 10)).toBe(0)
		T.expect(HunterVenom.reaperExtra(1, nil, 10)).toBe(0)
	end)
	T.it("Forest Cure heals 3% of max HP", function()
		T.expect(HunterVenom.forestHeal(1, 1000)).toBe(30)
		T.expect(HunterVenom.forestHeal(0, 1000)).toBe(0)
	end)
	T.it(
		"Plague: direct hits -plagueDirectPenalty %, jumps carry at most plagueStacks up to the bearer limit",
		function()
			T.expect(HunterVenom.plagueMul(0)).toBe(1)
			T.expect(HunterVenom.plagueMul(1)).toBeNear(1 - RULES.plagueDirectPenalty / 100, 1e-9)
			T.expect(HunterVenom.plagueJump(5, 1)).toBe(RULES.plagueStacks)
			T.expect(HunterVenom.plagueJump(1, 1)).toBe(1)
			T.expect(HunterVenom.plagueJump(0, 1)).toBe(0)
			T.expect(HunterVenom.plagueJump(5, RULES.plagueBearers)).toBe(0)
		end
	)
end)
