--!strict
-- Warrior tree, variant A (art/zespol/drzewka/wojownik/HAKI.md): the new path hooks of the Warrior (Logic/WarriorHooks,
-- Logic/Fury.cap furyAny, Data/WarriorRules) and the Champion's Duel. Numbers of the nodes from the variant's project
-- (zespol/drzewka/wojownik/A/PROJEKT.md §3-§5, §7).

local Combat = require("../src/shared/Data/Combat")
local Config = require("../src/shared/Config")
local Fury = require("../src/shared/Logic/Fury")
local Paths = require("../src/shared/Data/Paths")
local SkillData = require("../src/shared/Data/Skills")
local Skills = require("../src/shared/Logic/Skills")
local T = require("./Test")
local Traits = require("../src/shared/Logic/Traits")
local WarriorHooks = require("../src/shared/Logic/WarriorHooks")
local WarriorRules = require("../src/shared/Data/WarriorRules")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local MAX_FURY = Paths.HOOK_RULES.fury.maxStacks

T.describe("Warrior hooks: parry", function()
	T.it("parry joins the block chance under the one cap (Block / Parry 4 -> 10 %, Shield Master +15)", function()
		T.expect(WarriorHooks.blockChance(0, 4)).toBe(4)
		T.expect(WarriorHooks.blockChance(15, 10)).toBe(25)
		T.expect(Traits.blockChance(WarriorHooks.blockChance(20, 10), false)).toBe(Combat.blockCap)
		-- PvP: half after the cap
		T.expect(Traits.blockChance(WarriorHooks.blockChance(0, 10), true)).toBe(10 * Combat.pvp.block)
		T.expect(WarriorHooks.blockChance(-5, -1)).toBe(0)
	end)

	T.it("a block roll is a parry only with a two-handed weapon and no shield", function()
		T.expect(WarriorHooks.parries(10, true, false)).toBe(true)
		T.expect(WarriorHooks.parries(10, false, true)).toBe(false) -- sword and shield: a plain block
		T.expect(WarriorHooks.parries(10, false, false)).toBe(false)
		T.expect(WarriorHooks.parries(0, true, false)).toBe(false)
		for _, id in { "sword2h", "axe2h", "hammer2h", "spear2h" } do
			T.expect({ id, WarriorRules.parry.twoHanded[id] }).toEqual({ id, true })
		end
		T.expect(WarriorRules.parry.twoHanded.sword1h).toBeNil()
	end)

	T.it("a parried blow lands at half its damage (at least 1)", function()
		T.expect(WarriorRules.parry.mul).toBe(0.5)
		T.expect(WarriorHooks.parried(200, WarriorRules.parry.mul)).toBe(100)
		T.expect(WarriorHooks.parried(1, WarriorRules.parry.mul)).toBe(1)
		T.expect(WarriorHooks.parried(0, WarriorRules.parry.mul)).toBe(0)
		T.expect(WarriorHooks.parried(101, WarriorRules.parry.mul)).toBe(50)
	end)
end)

T.describe("Warrior hooks: furyAny (Call of Blood)", function()
	T.it("Fury without Rage up to the hook (3 -> 5 stacks), never above maxStacks", function()
		T.expect(Fury.cap(0, 0, MAX_FURY, 3)).toBe(3)
		T.expect(Fury.cap(0, 0, MAX_FURY, 5)).toBe(5)
		T.expect(Fury.cap(0, 0, MAX_FURY, 99)).toBe(MAX_FURY)
		T.expect(Fury.cap(0, 0, MAX_FURY, 4.9)).toBe(4)
		T.expect(Fury.cap(0, 0, MAX_FURY)).toBe(0) -- no hook, no Rage: no Fury as before
		T.expect(Fury.cap(0, 0, MAX_FURY, 0)).toBe(0)
	end)

	T.it("with Rage the furyMax hook rules alone (Call of Blood's +1 -> +3 come through furyMax)", function()
		T.expect(Fury.cap(9, 6, MAX_FURY, 5)).toBe(9)
		T.expect(Fury.cap(6 + 3, 6, MAX_FURY, 0)).toBe(9)
	end)

	T.it("a small Fury gains and decays by the usual rules", function()
		local rules = Paths.HOOK_RULES.fury
		local max = Fury.cap(0, 0, MAX_FURY, 5)
		local s = Fury.new()
		for i = 1, 8 do
			s = Fury.gain(s, i, max, 1, rules)
		end
		T.expect(s.stacks).toBe(5)
		s = Fury.step(s, 8 + rules.decayAfter + 1, max, true, false, rules)
		T.expect(s.stacks).toBe(5 - rules.decayPerSecond)
	end)
end)

T.describe("Warrior hooks: challenged", function()
	local memory = WarriorRules.challenged.memory

	T.it("the last single-target hit is challenged for `memory` seconds", function()
		local s = WarriorHooks.markHit(WarriorHooks.newChallenge(), "m1", 10)
		T.expect(WarriorHooks.challenged(s, 10, memory)).toBe("m1")
		T.expect(WarriorHooks.challenged(s, 10 + memory, memory)).toBe("m1")
		T.expect(WarriorHooks.challenged(s, 10 + memory + 0.01, memory)).toBeNil()
		s = WarriorHooks.markHit(s, "m2", 12)
		T.expect(WarriorHooks.challenged(s, 12, memory)).toBe("m2")
		T.expect(WarriorHooks.challenged(nil, 0, memory)).toBeNil()
	end)

	T.it("the Duel holds its target over other hits while it lasts", function()
		local s = WarriorHooks.markDuel(WarriorHooks.newChallenge(), "boss", 6)
		s = WarriorHooks.markHit(s, "add", 2)
		T.expect(WarriorHooks.challenged(s, 2, memory)).toBe("boss")
		T.expect(WarriorHooks.inDuel(s, "boss", 5.9)).toBe(true)
		T.expect(WarriorHooks.inDuel(s, "add", 5.9)).toBe(false)
		T.expect(WarriorHooks.inDuel(s, "boss", 6)).toBe(false)
		-- after the Duel: the last hit again
		T.expect(WarriorHooks.challenged(s, 7, memory)).toBe("add")
	end)

	T.it("Eye to Eye 3 -> 8 % both ways on the challenged one only, at most the cap", function()
		T.expect(WarriorHooks.challengedPct(3, true, WarriorRules.challenged.cap)).toBe(3)
		T.expect(WarriorHooks.challengedPct(8, true, WarriorRules.challenged.cap)).toBe(8)
		T.expect(WarriorHooks.challengedPct(8, false, WarriorRules.challenged.cap)).toBe(0)
		T.expect(WarriorHooks.challengedPct(0, true, WarriorRules.challenged.cap)).toBe(0)
		T.expect(WarriorHooks.challengedPct(99, true, WarriorRules.challenged.cap)).toBe(WarriorRules.challenged.cap)
	end)
end)

T.describe("Warrior hooks: bleeds", function()
	local max = WarriorRules.bleedStacks.max

	T.it("bleedStacks: Blood Bath's 3 (Infection 4) instead of a refresh, never below the skill's own", function()
		T.expect(WarriorHooks.bleedMaxStacks(nil, 0, max)).toBe(1)
		T.expect(WarriorHooks.bleedMaxStacks(nil, 3, max)).toBe(3)
		T.expect(WarriorHooks.bleedMaxStacks(1, 4, max)).toBe(4)
		T.expect(WarriorHooks.bleedMaxStacks(3, 2, max)).toBe(3) -- a skill breakpoint's 3 stays
		T.expect(WarriorHooks.bleedMaxStacks(nil, 50, max)).toBe(max)
	end)

	T.it("bleedBurst: at the hook's stacks, once per gap per target", function()
		local gap = WarriorRules.bleedBurst.gap
		T.expect(WarriorHooks.burstReady(2, 3, nil, 0, gap)).toBe(false)
		T.expect(WarriorHooks.burstReady(3, 3, nil, 0, gap)).toBe(true)
		T.expect(WarriorHooks.burstReady(4, 3, 10, 10 + gap - 0.1, gap)).toBe(false)
		T.expect(WarriorHooks.burstReady(4, 3, 10, 10 + gap, gap)).toBe(true)
		T.expect(WarriorHooks.burstReady(9, 0, nil, 0, gap)).toBe(false) -- no hook
	end)

	T.it("the unpaid rest of a bleed: every tick from the next one to the end", function()
		-- 3 stacks of 20 a tick, next tick at 11, ends at 15: ticks 11, 12, 13, 14, 15
		T.expect(WarriorHooks.restOf(60, 11, 15, 1)).toBe(300)
		T.expect(WarriorHooks.restOf(60, 15, 15, 1)).toBe(60)
		T.expect(WarriorHooks.restOf(60, 16, 15, 1)).toBe(0)
		T.expect(WarriorHooks.restOf(0, 11, 15, 1)).toBe(0)
	end)

	T.it("the burst: all of it on the target, the splash share on the others", function()
		local main, side = WarriorHooks.burstAmounts(300.7, WarriorRules.bleedBurst.splash)
		T.expect(main).toBe(300)
		T.expect(side).toBe(150)
		local none, zero = WarriorHooks.burstAmounts(0, 0.5)
		T.expect({ none, zero }).toEqual({ 0, 0 })
	end)
end)

T.describe("Warrior hooks: interruptLock", function()
	T.it("Interrupt 1 -> 3 s, half on players (at most 1.5 s), never above maxLock", function()
		local max = WarriorRules.interrupt.maxLock
		local pvp = Config.PvpCcMultiplier
		T.expect(WarriorHooks.lockSeconds(1, false, pvp, max)).toBe(1)
		T.expect(WarriorHooks.lockSeconds(3, false, pvp, max)).toBe(3)
		T.expect(WarriorHooks.lockSeconds(3, true, pvp, max)).toBe(1.5)
		T.expect(WarriorHooks.lockSeconds(10, false, pvp, max)).toBe(max)
		T.expect(WarriorHooks.lockSeconds(0, true, pvp, max)).toBe(0)
	end)

	T.it("Shield Bash, War Stomp and Charge interrupt; they are Warrior skills", function()
		for id in WarriorRules.interrupt.skills do
			local def = SkillData.get(id)
			T.expect({ id, def ~= nil and def.class == "Warrior" }).toEqual({ id, true })
		end
	end)
end)

T.describe("Warrior hooks: exposed", function()
	T.it("the finishers are Warrior single-target skills; the mark is one short vulnerability", function()
		for id in WarriorRules.exposed.skills do
			local def = SkillData.get(id)
			T.expect({ id, def ~= nil and def.class == "Warrior" and Skills.tag(def :: any) == "single" })
				.toEqual({ id, true })
		end
		T.expect(WarriorRules.exposed.duration > 0).toBe(true)
		T.expect(type(WarriorRules.exposed.skillKey)).toBe("string")
	end)
end)

T.describe("Warrior hooks: soloArena", function()
	local crowd, penalty = WarriorRules.soloArena.crowd, WarriorRules.soloArena.penalty

	T.it("Arena Law 12 %: one enemy +12 % dealt and -12 % taken, 3+ enemies +20 % taken", function()
		T.expect({ WarriorHooks.soloArena(12, 1, crowd, penalty) }).toEqual({ 12, 12, 0 })
		T.expect({ WarriorHooks.soloArena(12, 2, crowd, penalty) }).toEqual({ 0, 0, 0 })
		T.expect({ WarriorHooks.soloArena(12, 3, crowd, penalty) }).toEqual({ 0, 0, 20 })
		T.expect({ WarriorHooks.soloArena(12, 7, crowd, penalty) }).toEqual({ 0, 0, 20 })
		T.expect({ WarriorHooks.soloArena(12, 0, crowd, penalty) }).toEqual({ 0, 0, 0 })
		T.expect({ WarriorHooks.soloArena(0, 1, crowd, penalty) }).toEqual({ 0, 0, 0 })
	end)
end)

T.describe("Warrior hooks: stillStance", function()
	local rules = WarriorRules.stillStance

	T.it("after 1 s without a step; a step restarts the clock, a sway within the tolerance does not", function()
		local s = WarriorHooks.stanceStep(nil, 0, 0, 0, rules.tolerance)
		T.expect(WarriorHooks.stanceHeld(s, 0.9, rules.after)).toBe(false)
		s = WarriorHooks.stanceStep(s, 0.3, 0.2, 0.5, rules.tolerance)
		T.expect(WarriorHooks.stanceHeld(s, 1, rules.after)).toBe(true)
		s = WarriorHooks.stanceStep(s, 2, 0, 1.2, rules.tolerance)
		T.expect(WarriorHooks.stanceHeld(s, 1.2, rules.after)).toBe(false)
		T.expect(WarriorHooks.stanceHeld(s, 2.2, rules.after)).toBe(true)
		T.expect(WarriorHooks.stanceHeld(nil, 99, rules.after)).toBe(false)
	end)
end)

T.describe("Warrior hooks: ward", function()
	T.it("Oath Guardian: the ward's share is an intercept within range, the Warrior pays for it", function()
		local rules = WarriorRules.ward
		T.expect(rules.range).toBe(20)
		T.expect(rules.takenPct).toBe(10)
		T.expect(rules.lossPct).toBe(30)
		T.expect(rules.lossDuration).toBe(10)
		-- the intercept is refreshed before it runs out
		T.expect(rules.refresh > rules.tick).toBe(true)
	end)
end)

T.describe("Warrior hooks: lastStandShared", function()
	local lock = WarriorRules.lastStand.lock

	T.it("a lethal blow leaves 1 HP, then every such node waits the shared lock", function()
		local through, saved, untilAt = WarriorHooks.lastStand(100, 500, "monster", true, nil, 10, lock)
		T.expect({ through, saved, untilAt }).toEqual({ 99, true, 10 + lock })
		-- a second node (or the same) within the lock: no save
		local again, saved2 = WarriorHooks.lastStand(1 + 50, 500, "pvp", true, untilAt, 10 + lock - 1, lock)
		T.expect({ again, saved2 }).toEqual({ 500, false })
		local _, saved3 = WarriorHooks.lastStand(100, 500, "intercept", true, untilAt, 10 + lock, lock)
		T.expect(saved3).toBe(true)
	end)

	T.it("no save from a blow that does not kill, without the hook, or from ticks and world damage", function()
		T.expect({ WarriorHooks.lastStand(100, 50, "monster", true, nil, 0, lock) }).toEqual({ 50, false })
		T.expect({ WarriorHooks.lastStand(100, 500, "monster", false, nil, 0, lock) }).toEqual({ 500, false })
		T.expect({ WarriorHooks.lastStand(100, 500, "bleed", true, nil, 0, lock) }).toEqual({ 500, false })
		T.expect({ WarriorHooks.lastStand(100, 500, "world", true, nil, 0, lock) }).toEqual({ 500, false })
		T.expect({ WarriorHooks.lastStand(1, 500, "monster", true, nil, 0, lock) }).toEqual({ 500, false })
	end)
end)

T.describe("Champion's Duel (skill duel)", function()
	local def = SkillData.get("duel") :: any

	T.it("a Champion trunk skill at 26: one target, the challenged mark and a taunt", function()
		T.expect(def ~= nil).toBe(true)
		T.expect(def.class).toBe("Warrior")
		T.expect(def.path).toBe("champion")
		T.expect(def.unlock).toBe(26)
		T.expect(def.type).toBe("debuff")
		T.expect(def.radius).toBeNil() -- a debuff with a radius would mark every enemy around (Support.debuff)
		T.expect(def.cooldown).toBe(30)
		T.expect(def.cost).toBe(25)
		local kinds = {}
		for _, effect in def.effects do
			kinds[effect.kind] = effect.duration
		end
		T.expect(kinds).toEqual({ challenged = 6, taunt = 6 })
	end)

	T.it("+15 -> +20 % both ways, others -20 -> -25 %, the circle 12 studs, a slow of 30 %", function()
		T.expect(Skills.valueAt(def, "duel", 1)).toBe(15)
		T.expect(Skills.valueAt(def, "duel", 10)).toBe(20)
		T.expect(Skills.valueAt(def, "others", 1)).toBe(20)
		T.expect(Skills.valueAt(def, "others", 10)).toBe(25)
		T.expect(Skills.valueAt(def, "circle", 1)).toBe(WarriorRules.duel.radius)
		T.expect(Skills.valueAt(def, "slow", 1)).toBe(30)
		-- breakpoints: A at 5 the circle +4 (16 studs), B at 5 two seconds longer
		T.expect(def.breakpoints[5].a.values.circle).toBe(4)
		T.expect(def.breakpoints[5].b.add.effectDuration).toBe(2)
	end)

	T.it("has its texts in both languages", function()
		for _, key in { "name", "desc", "short", "bp5", "bp5b", "bp10", "bp10b" } do
			local full = `skill.duel.{key}`
			T.expect({ full, (pl :: any)[full] ~= nil, (en :: any)[full] ~= nil }).toEqual({ full, true, true })
		end
		T.expect({ (pl :: any)["effect.challenged"] ~= nil, (en :: any)["effect.challenged"] ~= nil })
			.toEqual({ true, true })
	end)
end)
