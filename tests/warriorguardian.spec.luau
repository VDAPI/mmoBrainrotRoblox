--!strict
-- Warrior tree, variant A, direction Strażnik (guardian: trunk, Bastion, Keeper, Standard): the hooks of
-- art/zespol/drzewka/wojownik/HAKI.md § "Strażnik" (Logic/WarriorHooks, Data/WarriorRules) and their nodes in
-- Data/Paths/Warrior (values from zespol/drzewka/wojownik/A/PROJEKT.md §3), plus Mobile Fortress's `restores`.

local Combat = require("../src/shared/Data/Combat")
local GamePaths = require("../src/shared/Logic/Paths")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")
local Traits = require("../src/shared/Logic/Traits")
local WarriorHooks = require("../src/shared/Logic/WarriorHooks")
local WarriorRules = require("../src/shared/Data/WarriorRules")

local function nodeOf(id: string): any
	return GamePaths.findNode(id) :: any
end

-- The node's value field at rank 1 and at its max rank.
local function ends(id: string, field: string): (number, number)
	local value = nodeOf(id).values[field]
	if type(value) == "number" then
		return value, value
	end
	return value[1], value[2]
end

local GUARDIAN_NODES = {
	"guardian_grit",
	"guardian_ironAnswer",
	"guardian_unyielding",
	"guardian_spikedShield",
	"guardian_livingFortress",
	"guardian_citadel",
	"guardian_ironWall",
	"guardian_mobileFortress",
	"guardian_lastRedoubt",
	"guardian_valor",
	"guardian_twoWards",
	"guardian_armorBond",
	"guardian_lastSacrifice",
	"guardian_legion",
	"guardian_standardSave",
}

T.describe("Strażnik: nodes", function()
	T.it("no Guardian node is `soon` any more", function()
		local tree = GamePaths.treeOf("Warrior") :: any
		for _, dir in tree.directions do
			if dir.id == "guardian" then
				for _, row in dir.rows do
					for _, n in row.nodes do
						T.expect({ n.id, n.soon == true }).toEqual({ n.id, false })
					end
				end
			end
		end
		for _, id in GUARDIAN_NODES do
			T.expect({ id, nodeOf(id) ~= nil }).toEqual({ id, true })
		end
	end)

	T.it("values follow the project (rank 1 -> max, linear)", function()
		T.expect({ ends("guardian_grit", "gritBastion") }).toEqual({ 6, 30 })
		T.expect({ ends("guardian_ironAnswer", "ironAnswer") }).toEqual({ 10, 30 })
		T.expect({ ends("guardian_spikedShield", "spiked") }).toEqual({ 20, 60 })
		T.expect({ ends("guardian_livingFortress", "fortressCap") }).toEqual({ 10, 10 })
		T.expect({ ends("guardian_livingFortress", "fortressZone") }).toEqual({ 50, 50 })
		T.expect({ ends("guardian_ironWall", "ironWall") }).toEqual({ 2, 5 })
		T.expect({ ends("guardian_citadel", "wallStance") }).toEqual({ 4, 4 })
		T.expect({ ends("guardian_valor", "valor") }).toEqual({ 0.2, 1 })
		T.expect({ ends("guardian_twoWards", "wardSecond") }).toEqual({ 10, 15 })
		T.expect({ ends("guardian_armorBond", "wardArmor") }).toEqual({ 20, 50 })
		T.expect({ ends("guardian_lastSacrifice", "wardSave") }).toEqual({ 90, 90 })
		T.expect({ ends("guardian_mobileFortress", "mobileCharge") }).toEqual({ 2, 1.5 })
	end)

	T.it("Mobile Fortress: Charge back with a longer cooldown, no hook", function()
		local n = nodeOf("guardian_mobileFortress")
		T.expect(n.restores.skills).toEqual({ "charge" })
		T.expect(n.modify.skill).toBe("charge")
		T.expect(n.modify.bp.mul.cooldown.ref).toBe("mobileCharge")
		T.expect(n.passive.hooks).toBeNil()
		T.expect(nodeOf("guardian_livingFortress").disables.skills).toEqual({ "charge" })
	end)

	T.it("a working `restores` node lifts the keystone's disables (Logic/Paths)", function()
		local weapons = GamePaths.weaponTypesOf({ weapon = { id = "sword1h_1" }, offhand = { id = "shield_1" } })
		local base = {
			guardian_frontline = 3,
			guardian_menace = 3,
			guardian_vow = 3,
			guardian_lastBastion = 1,
			guardian_block = 3,
			guardian_shieldMastery = 3,
			guardian_ironAnswer = 3,
			guardian_unyielding = 1,
			guardian_livingFortress = 1,
		}
		local c: any = {
			class = "Warrior",
			level = 90,
			path = { nodes = base, bp = {} },
			equipment = { weapon = { id = "sword1h_1" }, offhand = { id = "shield_1" } },
			ranks = { onehand = { charge = 1 } },
		}
		T.expect(GamePaths.disabledOf(c, weapons).skills.charge).toBe(true)
		local _, err = GamePaths.skillUsable(c, "charge", weapons)
		T.expect(err).toBe("cast.error.disabledByKeystone")
		local more = table.clone(base)
		more.guardian_mobileFortress = 1
		c.path = { nodes = more, bp = {} }
		T.expect(GamePaths.disabledOf(c, weapons).skills.charge).toBeNil()
		local _, after = GamePaths.skillUsable(c, "charge", weapons)
		T.expect(after).toBeNil()
	end)
end)

T.describe("Strażnik: Grit (gritBastion)", function()
	local below, gap = WarriorRules.grit.below, WarriorRules.grit.gap
	T.it("only the drop across the line, once per gap", function()
		T.expect(WarriorHooks.gritDrop(30, 0.35, 0.25, below, nil, 100, gap)).toBe(true)
		T.expect(WarriorHooks.gritDrop(30, 0.28, 0.2, below, nil, 100, gap)).toBe(false) -- already below
		T.expect(WarriorHooks.gritDrop(30, 0.5, 0.31, below, nil, 100, gap)).toBe(false) -- still above
		T.expect(WarriorHooks.gritDrop(30, 0.35, 0, below, nil, 100, gap)).toBe(false) -- dead: nothing to cut
		T.expect(WarriorHooks.gritDrop(0, 0.35, 0.25, below, nil, 100, gap)).toBe(false)
		T.expect(WarriorHooks.gritDrop(30, 0.35, 0.25, below, 50, 100, gap)).toBe(false)
		T.expect(WarriorHooks.gritDrop(30, 0.35, 0.25, below, 40, 100, gap)).toBe(true)
		T.expect(below).toBe(Combat.lowHpFraction)
		T.expect(WarriorRules.grit.skill).toBe("lastBastion")
	end)
end)

T.describe("Strażnik: block cap, zones and thorns", function()
	T.it("blockCap raises the shared cap, at most to the rule's max", function()
		local max = WarriorRules.blockCap.max
		T.expect(WarriorHooks.blockCap(Combat.blockCap, 0, max)).toBe(Combat.blockCap)
		T.expect(WarriorHooks.blockCap(Combat.blockCap, 10, max)).toBe(35) -- Living Fortress
		T.expect(WarriorHooks.blockCap(Combat.blockCap, 15, max)).toBe(40) -- + Iron Wall rank 3
		T.expect(WarriorHooks.blockCap(Combat.blockCap, 30, max)).toBe(max)
		T.expect(WarriorHooks.blockCap(Combat.blockCap, -5, max)).toBe(Combat.blockCap)
	end)

	T.it("guardChance = Traits.blockChance with the raised cap (PvP x0.5 after the cap)", function()
		T.expect(WarriorHooks.guardChance(20, 10, Combat.blockCap, false, Combat.pvp.block))
			.toBe(Traits.blockChance(30, false))
		T.expect(WarriorHooks.guardChance(20, 10, Combat.blockCap, true, Combat.pvp.block))
			.toBe(Traits.blockChance(30, true))
		T.expect(WarriorHooks.guardChance(25, 10, 35, false, Combat.pvp.block)).toBe(35)
		T.expect(WarriorHooks.guardChance(25, 10, 35, true, Combat.pvp.block)).toBe(35 * Combat.pvp.block)
	end)

	T.it("a guarded red zone loses the hook's %, never all", function()
		T.expect(WarriorHooks.zoneGuarded(1000, 50, WarriorRules.blockZone.zoneMax)).toBe(500)
		T.expect(WarriorHooks.zoneGuarded(1000, 90, WarriorRules.blockZone.zoneMax)).toBe(500)
		T.expect(WarriorHooks.zoneGuarded(1, 50, 50)).toBe(1)
		T.expect(WarriorHooks.zoneGuarded(0, 50, 50)).toBe(0)
	end)

	T.it("Spiked Shield returns the stopped part", function()
		T.expect(WarriorHooks.blockThorns(1000, 0, 60)).toBe(600) -- a block stops all
		T.expect(WarriorHooks.blockThorns(1000, 500, 20)).toBe(100) -- a parry or a zone guard stops half
		T.expect(WarriorHooks.blockThorns(1000, 0, 0)).toBe(0)
		T.expect(WarriorHooks.blockThorns(100, 300, 60)).toBe(0)
	end)
end)

T.describe("Strażnik: Iron Answer", function()
	T.it("primes for the window; only a single-target, non-proc hit spends it", function()
		local window = WarriorRules.ironAnswer.window
		local state = WarriorHooks.answerPrime(10, window)
		T.expect(state.readyUntil).toBe(10 + window)
		T.expect(WarriorHooks.answerSpends(state, 12, true, false)).toBe(true)
		T.expect(WarriorHooks.answerSpends(state, 12, false, false)).toBe(false) -- an area hit
		T.expect(WarriorHooks.answerSpends(state, 12, true, true)).toBe(false) -- a counter or a second hit
		T.expect(WarriorHooks.answerSpends(state, 10 + window + 0.1, true, false)).toBe(false)
		T.expect(WarriorHooks.answerSpends(nil, 12, true, false)).toBe(false)
		T.expect(WarriorRules.ironAnswer.threat).toBe(2)
	end)
end)

T.describe("Strażnik: Citadel (wallStance)", function()
	local minPct = WarriorRules.wallStance.minPct
	T.it("Shield Wall's stance counts without standing; at least Still Stance rank 1", function()
		T.expect(WarriorHooks.stancePct(10, true, nil, 5, minPct)).toBe(10)
		T.expect(WarriorHooks.stancePct(10, false, nil, 5, minPct)).toBe(0)
		T.expect(WarriorHooks.stancePct(10, false, 8, 5, minPct)).toBe(10)
		T.expect(WarriorHooks.stancePct(0, false, 8, 5, minPct)).toBe(minPct)
		T.expect(WarriorHooks.stancePct(0, false, 8, 9, minPct)).toBe(0) -- over
		T.expect(WarriorHooks.stancePct(0, true, nil, 5, minPct)).toBe(0)
		local still1 = ends("guardian_stance", "stillStance")
		T.expect(minPct).toBe(still1)
	end)
end)

T.describe("Strażnik: wards (Two Wards, Armour Bond, Last Sacrifice)", function()
	T.it("the newest selected first, at most max", function()
		T.expect(WarriorHooks.wardPick({}, "a", 2)).toEqual({ "a" })
		T.expect(WarriorHooks.wardPick({ "a" }, "b", 2)).toEqual({ "b", "a" })
		T.expect(WarriorHooks.wardPick({ "b", "a" }, "c", 2)).toEqual({ "c", "b" })
		T.expect(WarriorHooks.wardPick({ "b", "a" }, "a", 2)).toEqual({ "a", "b" })
		T.expect(WarriorHooks.wardPick({ "b", "a" }, "c", 1)).toEqual({ "c" })
		T.expect(WarriorRules.wardSecond.max).toBe(2)
	end)

	T.it("two wards take the Two Wards share each, one ward the keystone's", function()
		T.expect(WarriorHooks.wardShare(25, 0, 2)).toBe(25)
		T.expect(WarriorHooks.wardShare(25, 15, 1)).toBe(25)
		T.expect(WarriorHooks.wardShare(25, 15, 2)).toBe(15)
	end)

	T.it("Armour Bond gives a flat share of the armour", function()
		T.expect(WarriorHooks.wardArmor(1000, 50)).toBe(500)
		T.expect(WarriorHooks.wardArmor(1000, 0)).toBe(0)
		T.expect(WarriorHooks.wardArmor(0, 50)).toBe(0)
	end)

	T.it("Last Sacrifice moves only a lethal blow, once per its lock", function()
		T.expect(WarriorHooks.wardSaves(100, 150, 90, nil, 10)).toBe(true)
		T.expect(WarriorHooks.wardSaves(100, 100, 90, nil, 10)).toBe(true)
		T.expect(WarriorHooks.wardSaves(100, 99, 90, nil, 10)).toBe(false)
		T.expect(WarriorHooks.wardSaves(100, 150, 0, nil, 10)).toBe(false)
		T.expect(WarriorHooks.wardSaves(100, 150, 90, 50, 10)).toBe(false)
		T.expect(WarriorHooks.wardSaves(100, 150, 90, 50, 50)).toBe(true)
	end)
end)

T.describe("Strażnik: Standard Never Falls (allySave)", function()
	T.it("a lethal blow leaves 1 HP once per the ally's fight", function()
		T.expect({ WarriorHooks.allySave(100, 150, true, nil, 7) }).toEqual({ 99, true })
		T.expect({ WarriorHooks.allySave(100, 150, true, 7, 7) }).toEqual({ 150, false }) -- used in this fight
		T.expect({ WarriorHooks.allySave(100, 150, true, 3, 7) }).toEqual({ 99, true }) -- a new fight
		T.expect({ WarriorHooks.allySave(100, 50, true, nil, 7) }).toEqual({ 50, false })
		T.expect({ WarriorHooks.allySave(100, 150, false, nil, 7) }).toEqual({ 150, false })
		T.expect({ WarriorHooks.allySave(100, 150, true, nil, nil) }).toEqual({ 150, false })
		T.expect({ WarriorHooks.allySave(1, 150, true, nil, 7) }).toEqual({ 150, false })
	end)
end)

T.describe("Strażnik: Legion Bearer (legionOrder)", function()
	T.it("Order to Advance: +10 studs for allies, every duration x2, the data untouched", function()
		local rules = WarriorRules.legionOrder
		local def = SkillData.get(rules.skill) :: any
		local grown = WarriorHooks.legionOrder(def, rules.radius, rules.durationMul, 40)
		T.expect(grown.radius).toBe(def.radius + rules.radius)
		T.expect(grown.duration).toBe(def.duration * 2)
		T.expect(Skills.scaled(grown, grown.effects[1].duration, 1))
			.toBe(Skills.scaled(def, def.effects[1].duration, 1) * 2)
		T.expect(grown.hitRadius).toBe(def.hitRadius)
		T.expect(grown ~= def).toBe(true)
		T.expect(def.radius).toBe(30)
		-- the doubled buff still ends before the cooldown (ROZWOJ 7.3) with Glory (+6) and breakpoint 5A (+2)
		T.expect((def.effects[1].duration + 2 + 6) * rules.durationMul <= def.cooldown).toBe(true)
		-- scaled durations keep their shape; the radius never passes the cap
		local scaled = WarriorHooks.legionOrder({ radius = 35, duration = { 4, 8 } }, 10, 2, 40)
		T.expect(scaled.radius).toBe(40)
		T.expect(scaled.duration).toEqual({ 8, 16 })
	end)
end)
