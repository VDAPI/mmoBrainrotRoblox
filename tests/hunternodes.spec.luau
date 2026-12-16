--!strict
-- Hunter A (P6e): the last five node hooks of the Hunter's tree in pure logic: Hunter's Eye (Logic/HunterMarksman),
-- Thorn Rain and Exposed (Logic/HunterSnare), Guardian Falcon (Logic/Falcon) and Snare Master's charges
-- (Logic/SkillCharges, HunterRules.Snare.CHARGE_HOOKS). Every rule is the identity at hook 0.

local Falcon = require("../src/shared/Logic/Falcon")
local GamePaths = require("../src/shared/Data/Paths")
local HunterMarksman = require("../src/shared/Logic/HunterMarksman")
local HunterRules = require("../src/shared/Data/HunterRules")
local HunterSnare = require("../src/shared/Logic/HunterSnare")
local SkillCharges = require("../src/shared/Logic/SkillCharges")
local SkillData = require("../src/shared/Data/Skills")
local T = require("./Test")

local SNARE = HunterRules.Snare
local HOOKS = { "hunterEye", "thornRain", "snareExposed", "falconGuard", "huntersSnareCharges" }

-- The value a node of the Hunter's tree gives `hook` (nil = no node has it).
local function nodeValue(hook: string): number?
	for _, dir in (GamePaths.treeOf("Hunter") :: any).directions do
		for _, row in dir.rows do
			for _, node in row.nodes do
				local field = node.passive and node.passive.hooks and node.passive.hooks[hook]
				if field then
					return node.values[field]
				end
			end
		end
	end
	return nil
end

T.describe("Hunter nodes: data (P6e)", function()
	T.it("the hooks belong to P6e", function()
		for _, id in HOOKS do
			T.expect({ id, HunterRules.HOOKS[id] }).toEqual({ id, "P6e" })
		end
		for _, owner in HunterRules.HOOKS do
			T.expect(owner ~= "P6a").toBe(true)
		end
	end)

	T.it("the nodes carry the numbers of the rules", function()
		T.expect(nodeValue("thornRain")).toBe(SNARE.thornSlow)
		T.expect(nodeValue("snareExposed")).toBe(SNARE.exposedVuln)
		T.expect(nodeValue("falconGuard")).toBe(HunterRules.Falcon.guardFalcon)
		T.expect(nodeValue("huntersSnareCharges")).toBe(SNARE.masterCharges - 1)
		T.expect(nodeValue("hunterEye")).toBe(1)
	end)
end)

T.describe("Hunter nodes: Snare Master (P6e)", function()
	T.it("Hunter's Snare gets 2 charges with the node, 1 without", function()
		local hookName = SkillCharges.hookFor(SNARE.CHARGE_HOOKS, "huntersSnare") :: string
		T.expect(hookName).toBe("huntersSnareCharges")
		T.expect(SkillData.get("huntersSnare") ~= nil).toBe(true)
		T.expect(SkillCharges.count(nil, 1, SNARE.masterCharges)).toBe(2)
		T.expect(SkillCharges.count(nil, 3, SNARE.masterCharges)).toBe(2)
		T.expect(SkillCharges.count(nil, 0, SNARE.masterCharges)).toBe(nil)
		T.expect(SkillCharges.hookFor(SNARE.CHARGE_HOOKS, "frostTrap")).toBe(nil)
		T.expect(SkillCharges.hookFor(HunterRules.Scout.CHARGE_HOOKS, "huntersSnare")).toBe(nil)
	end)
end)

T.describe("Hunter nodes: Thorn Rain and Exposed (P6e)", function()
	T.it("thorns only from an A1 cast with the hook", function()
		T.expect(HunterSnare.thornSlow(30, "A1")).toBe(30)
		T.expect(HunterSnare.thornSlow(0, "A1")).toBe(0)
		T.expect(HunterSnare.thornSlow(30, "A2")).toBe(0)
		T.expect(HunterSnare.thornSlow(30, nil)).toBe(0)
		for _, id in { "arrowRain", "piercingArrow" } do
			T.expect({ id, (SkillData.get(id) :: any).role }).toEqual({ id, "A1" })
		end
		T.expect(SNARE.thornDuration > 0 and SNARE.thornLife > 0 and SNARE.thornRadius > 0).toBe(true)
	end)

	T.it("Exposed: the hunter and its allies, while the mark runs", function()
		T.expect(HunterSnare.exposedMul(15, true, 1)).toBe(1.15)
		T.expect(HunterSnare.exposedMul(15, false, 1)).toBe(1)
		T.expect(HunterSnare.exposedMul(15, true, 0)).toBe(1)
		T.expect(HunterSnare.exposedMul(0, true, 1)).toBe(1)
		T.expect(SNARE.exposedDuration >= SNARE.root).toBe(true)
	end)
end)

T.describe("Hunter nodes: Guardian Falcon (P6e)", function()
	T.it("guards the lowest share of max HP among the living", function()
		local allies = {
			{ key = "a", hp = 500, maxHp = 1000 },
			{ key = "b", hp = 300, maxHp = 400 },
			{ key = "c", hp = 200, maxHp = 1000 },
			{ key = "dead", hp = 0, maxHp = 1000 },
		}
		T.expect(Falcon.guardPick(15, allies)).toBe("c")
		T.expect(Falcon.guardPick(0, allies)).toBe(nil)
		T.expect(Falcon.guardPick(15, {})).toBe(nil)
		T.expect(Falcon.guardPick(15, { { key = "x", hp = 10, maxHp = 0 } })).toBe(nil)
	end)

	T.it("several guards: the largest counts, never above 100", function()
		T.expect(Falcon.guardPct({ 15, 10 })).toBe(15)
		T.expect(Falcon.guardPct({})).toBe(0)
		T.expect(Falcon.guardPct({ 150 })).toBe(100)
	end)
end)

T.describe("Hunter nodes: Hunter's Eye (P6e)", function()
	T.it("a boss first, then the most max HP; nothing when it already carries the Mark", function()
		local list = {
			{ key = "wolf", maxHp = 800, boss = false, marked = false },
			{ key = "bear", maxHp = 2000, boss = false, marked = false },
			{ key = "elite", maxHp = 1500, boss = true, marked = false },
		}
		T.expect(HunterMarksman.eyePick(1, list)).toBe("elite")
		T.expect(HunterMarksman.eyePick(0, list)).toBe(nil)
		list[3].marked = true
		T.expect(HunterMarksman.eyePick(1, list)).toBe(nil)
		T.expect(HunterMarksman.eyePick(1, { list[1], list[2] })).toBe("bear")
		T.expect(HunterMarksman.eyePick(1, {})).toBe(nil)
		T.expect(HunterRules.Marksman.eyeRadius > 0 and HunterRules.Marksman.eyeCheck > 0).toBe(true)
	end)
end)
