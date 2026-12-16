--!strict
-- Kapłan A, Fortune, Enemy's Misfortune road (drzewka/kaplan pakiet J): Evil Eye (misfortuneOnSkill), Black Cat
-- (blackCat), Ill Omen (illOmen), Doom (exposedCrit) and Cursed Chance (cursedChance). Pure logic (Logic/Hex,
-- Logic/EffectStack, Logic/Damage); the node numbers come from fixture nodes (hooks summed like
-- Logic/Paths.passiveTotals), not from Data/Paths/Cleric. SPEC limits: misses in PvP at most 25%, Misfortune x0.5.

local BuffCategories = require("../src/shared/Data/BuffCategories")
local Combat = require("../src/shared/Data/Combat")
local Damage = require("../src/shared/Logic/Damage")
local EffectStack = require("../src/shared/Logic/EffectStack")
local Hex = require("../src/shared/Logic/Hex")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")

local HEX = SkillData.HEX

-- Fixture nodes of SPEC §2.3 (Pech Wroga): Złe Oko 5% per stack, Czarny Kot, Zła Wróżba, Fatum +10%, Przeklęta Szansa.
local NODES: { [string]: any } = {
	evilEye = { values = { miss = 5 }, passive = { hooks = { misfortuneOnSkill = "miss" } } },
	blackCat = { values = { on = 1 }, passive = { hooks = { blackCat = "on" } } },
	illOmen = { values = { on = 1 }, passive = { hooks = { illOmen = "on" } } },
	doom = { values = { crit = 10 }, passive = { hooks = { exposedCrit = "crit" } } },
	cursed = { values = { on = 1 }, passive = { hooks = { cursedChance = "on", noCrit = "on" } } },
}

local function hooksOf(ids: { string }): { [string]: number }
	local totals = { flat = {}, pct = {}, hooks = {} }
	for _, id in ids do
		Skills.addPassive(totals :: any, NODES[id], 1)
	end
	return totals.hooks
end

-- The stacks of one player's Misfortune after `hits` skill casts (StatusEffectService.Apply's restack, maxStacks).
local function stacksAfter(hits: number, unit: number): EffectStack.Stack
	local state: EffectStack.Stack? = nil
	for i = 1, hits do
		state = EffectStack.restack(state, {
			unit = unit,
			maxStacks = Hex.MAX,
			duration = HEX.duration,
			now = i,
			tickInterval = 1,
		})
	end
	return state :: EffectStack.Stack
end

T.describe("Enemy's Misfortune road (Kapłan A, J)", function()
	T.it("the node hooks sum to the numbers the logic reads", function()
		local hooks = hooksOf({ "evilEye", "blackCat", "illOmen", "doom", "cursed" })
		T.expect(hooks[Hex.HOOKS.onSkill]).toBe(5)
		T.expect(hooks[Hex.HOOKS.blackCat]).toBe(1)
		T.expect(hooks[Hex.HOOKS.illOmen]).toBe(1)
		T.expect(hooks[Hex.HOOKS.exposedCrit]).toBe(10)
		T.expect(hooks[Hex.HOOKS.cursed]).toBe(1)
		T.expect(hooks.noCrit).toBe(1) -- the keystone's drawback (pakiet Z)
		T.expect(hooksOf({})[Hex.HOOKS.onSkill]).toBeNil()
	end)

	T.it("Evil Eye: 5% per stack, at most 3 stacks for 6 s; half on bosses unless Cursed Chance", function()
		T.expect(HEX.maxStacks).toBe(3)
		T.expect(HEX.duration).toBe(6)
		T.expect(Hex.unit(5, false, false)).toBe(5)
		T.expect(Hex.unit(5, true, false)).toBeNear(2.5, 1e-9)
		T.expect(Hex.unit(5, true, true)).toBe(5) -- Cursed Chance: in full on bosses
		T.expect(Hex.unit(0, false, false)).toBe(0)
		T.expect(stacksAfter(1, 5).value).toBe(5)
		T.expect(stacksAfter(2, 5).value).toBe(10)
		local full = stacksAfter(5, 5)
		T.expect(full.stacks).toBe(3)
		T.expect(full.value).toBe(15)
		-- the enemyMiss cap holds the stacks: never more than the category allows
		T.expect(full.value <= BuffCategories.caps.enemyMiss).toBe(true)
	end)

	T.it("PvP: Misfortune x0.5 and at most 25% misses", function()
		T.expect(Combat.pvp.misfortune).toBe(0.5)
		T.expect(Combat.pvp.missCap).toBe(25)
		T.expect(Hex.pvpMiss(15)).toBeNear(7.5, 1e-9)
		T.expect(Hex.pvpMiss(0)).toBe(0)
		T.expect(Hex.pvpMiss(80)).toBe(25) -- whatever the category cap becomes, the PvP cap holds
		T.expect(Hex.pvpMiss(-5)).toBe(0)
		-- full stacks (capped like CombatService) through Damage.avoidance: a player misses 7.5% of regular blows
		local miss = Hex.pvpMiss(math.min(stacksAfter(3, 5).value, BuffCategories.caps.enemyMiss))
		local _, m = Damage.avoidance(0, 0, miss)
		T.expect(m).toBeNear(0.075, 1e-9)
		T.expect(m <= 0.25).toBe(true)
	end)

	T.it("Black Cat: the nearest other enemy within 8 studs that is not full", function()
		local r = HEX.catRadius
		T.expect(r).toBe(8)
		local list: { Hex.Candidate } = {
			{ id = "self", x = 0, z = 0, stacks = 1 },
			{ id = "far", x = r + 0.5, z = 0, stacks = 0 },
			{ id = "edge", x = r, z = 0, stacks = 0 },
			{ id = "near", x = 3, z = 4, stacks = 2 }, -- 5 studs
			{ id = "full", x = 1, z = 0, stacks = 3 },
		}
		T.expect(Hex.catTarget("self", 0, 0, list)).toBe("near")
		T.expect(Hex.catTarget("self", 0, 0, { list[1], list[2], list[3] })).toBe("edge")
		T.expect(Hex.catTarget("self", 0, 0, { list[1], list[2], list[5] })).toBeNil()
		T.expect(Hex.catTarget("self", 0, 0, {})).toBeNil()
	end)

	T.it("Ill Omen: full stacks trip once per 6 s per enemy; bosses lose only the blow", function()
		T.expect(Hex.omenFires(true, 3, nil, 10)).toBe(true)
		T.expect(Hex.omenFires(true, 2, nil, 10)).toBe(false)
		T.expect(Hex.omenFires(false, 3, nil, 10)).toBe(false)
		T.expect(Hex.omenFires(true, 3, 10, 10 + HEX.omenGap - 0.1)).toBe(false)
		T.expect(Hex.omenFires(true, 3, 10, 10 + HEX.omenGap)).toBe(true)
		local stun, interrupt = Hex.omenOutcome(false)
		T.expect(stun).toBe(0.5)
		T.expect(interrupt).toBe(true)
		local bossStun, bossInterrupt = Hex.omenOutcome(true)
		T.expect(bossStun).toBe(0)
		T.expect(bossInterrupt).toBe(true)
	end)

	T.it("Doom: full stacks give every attacker +10% crit, x0.5 on a player", function()
		T.expect(Hex.doomOn(3, 10)).toBe(true)
		T.expect(Hex.doomOn(2, 10)).toBe(false)
		T.expect(Hex.doomOn(3, 0)).toBe(false)
		T.expect(Hex.critBonus(10, false)).toBe(10)
		T.expect(Hex.critBonus(10, true)).toBe(5)
		T.expect(Hex.critBonus(0, true)).toBe(0)
		-- through Damage.critChance: Doom is critAdd, the same field as Draw a Bead
		local attacker: Damage.Attacker = {
			level = 10,
			physAtk = 100,
			magAtk = 80,
			critChance = 20,
			critDmg = 150,
			accuracy = 0,
			lifesteal = 0,
		} :: any
		local base = Damage.critChance(attacker, { kind = "phys" }, 0)
		local doomed = Damage.critChance(attacker, { kind = "phys", critAdd = Hex.critBonus(10, false) }, 0)
		T.expect(doomed - base).toBe(10)
	end)

	T.it("Cursed Chance: enemies in combat within 30 studs hold full stacks", function()
		T.expect(HEX.cursedRadius).toBe(30)
		T.expect(Hex.cursedHolds(true, true, 30)).toBe(true)
		T.expect(Hex.cursedHolds(true, true, 30.5)).toBe(false)
		T.expect(Hex.cursedHolds(true, false, 5)).toBe(false) -- not in combat
		T.expect(Hex.cursedHolds(false, true, 5)).toBe(false)
		-- the hold starts at full stacks (EffectStack spec.stacks) and lasts longer than its poll
		local held = EffectStack.restack(nil, {
			unit = Hex.unit(5, true, true),
			maxStacks = Hex.MAX,
			stacks = Hex.MAX,
			duration = HEX.cursedHold,
			now = 0,
			tickInterval = 1,
		})
		T.expect(held.stacks).toBe(3)
		T.expect(held.value).toBe(15)
		T.expect(HEX.cursedHold > HEX.cursedTick).toBe(true)
	end)
end)

return nil
