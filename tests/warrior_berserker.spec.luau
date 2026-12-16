--!strict
-- Warrior tree, variant A, the Berserker direction (art/zespol/drzewka/wojownik/BRAKI-HAKOW.md, PROJEKT A §4): the
-- pure rules of the Berserker's hooks (Logic/WarriorHooks "Berserker", Data/WarriorRules.berserker) and the nodes
-- that carry them (Data/Paths/Warrior: no `soon` left in the direction, every hook has a receiver).

local Fury = require("../src/shared/Logic/Fury")
local GamePaths = require("../src/shared/Logic/Paths")
local Knockback = require("../src/shared/Logic/Knockback")
local PathData = require("../src/shared/Data/Paths")
local T = require("./Test")
local Traits = require("../src/shared/Logic/Traits")
local WarriorHooks = require("../src/shared/Logic/WarriorHooks")
local WarriorRules = require("../src/shared/Data/WarriorRules")
local fs = require("@lune/fs")

local FURY = PathData.HOOK_RULES.fury
local B = WarriorRules.berserker

local function nodeOf(id: string): any
	return GamePaths.findNode(id) :: any
end

-- The rank-r value of a node field (linear between rank 1 and the last rank, like Logic/Paths).
local function valueAt(id: string, field: string, rank: number): number
	local n = nodeOf(id)
	local v = n.values[field]
	if type(v) == "number" then
		return v
	end
	if n.maxRank <= 1 then
		return v[1]
	end
	return v[1] + (v[2] - v[1]) * (rank - 1) / (n.maxRank - 1)
end

T.describe("Berserker: the nodes", function()
	-- the direction's nodes and the hooks the hooks agent wrote (BRAKI-HAKOW.md, Berserker sections)
	local HOOKS: { [string]: string } = {
		berserker_amok = "furyDecay",
		berserker_bloodWave = "killFury",
		berserker_wideSwing = "areaFury",
		berserker_centrifugal = "areaPull",
		berserker_laceration = "areaBleed",
		berserker_furyWhirl = "furyCleave",
		berserker_eternalWhirl = "furyHold",
		berserker_eyeOfStorm = "loneTargetRelief",
		berserker_steelHurricane = "furyWave",
		berserker_rendingCuts = "bleedDuration",
		berserker_bloodPlague = "bleedSpread",
		berserker_tasteOfBlood = "bleedLifesteal",
		berserker_bloodthirsty = "bleedBurstHeal",
		berserker_deepWound = "bleedBurstRebleed",
		berserker_bloodbath = "bleedFury",
		berserker_bloodthirst = "bleedStackDamage",
		berserker_infection = "bleedExtraChance",
		berserker_bloodletting = "healTakenRelief",
		berserker_riverOfBlood = "bleedBurstStun",
	}

	T.it("no Berserker node is `soon` any more", function()
		local path = PathData.get("berserker") :: any
		local count = 0
		for _, row in path.rows do
			for _, n in row.nodes do
				count += 1
				T.expect({ n.id, n.soon }).toEqual({ n.id, nil })
			end
		end
		T.expect(count).toBe(6 + 12 + 12)
		for id, hook in HOOKS do
			local n = nodeOf(id)
			T.expect({ id, n.passive.hooks[hook] ~= nil }).toEqual({ id, true })
		end
	end)

	T.it("every hook of a Berserker node has a receiver in the code", function()
		local texts: { string } = {}
		local function walk(dir: string)
			for _, name in fs.readDir(dir) do
				local path = `{dir}/{name}`
				if fs.isDir(path) then
					walk(path)
				elseif string.sub(name, -5) == ".luau" then
					table.insert(texts, fs.readFile(path))
				end
			end
		end
		walk("src/server")
		walk("src/shared/Logic")
		local function received(hook: string): boolean
			for _, text in texts do
				if string.find(text, `"{hook}"`, 1, true) then
					return true
				end
			end
			return false
		end
		local path = PathData.get("berserker") :: any
		for _, row in path.rows do
			for _, n in row.nodes do
				for hook in (n.passive and n.passive.hooks) or {} do
					T.expect({ n.id, hook, received(hook) }).toEqual({ n.id, hook, true })
				end
			end
		end
	end)

	T.it("an active Amok gives the furyDecay hook (rank 3 = 3 s)", function()
		local c: any = {
			class = "Warrior",
			level = 30,
			path = { nodes = {}, bp = {} },
			treeVersion = { Warrior = (GamePaths.treeOf("Warrior") :: any).version },
		}
		for _, id in { "berserker_bloodCall", "berserker_bloodCall", "berserker_wounds", "berserker_wounds" } do
			c.path = GamePaths.buy(c, id)
		end
		for _ = 1, 3 do
			c.path = GamePaths.buy(c, "berserker_amok")
		end
		T.expect(c.path.nodes.berserker_amok).toBe(3)
		local hooks = GamePaths.passiveTotals(c, { main = "axe2h" }).hooks
		T.expect(hooks.furyDecay).toBe(3)
	end)
end)

T.describe("Berserker: Fury (Amok, Blood Wave, Eternal Whirl, Fury Whirl, Steel Hurricane)", function()
	T.it("Amok starts the decay later; without the hook the rules stay the same table", function()
		T.expect(WarriorHooks.furyRules(FURY, 0)).toBe(FURY)
		local rules = WarriorHooks.furyRules(FURY, valueAt("berserker_amok", "amok", 3))
		T.expect(rules.decayAfter).toBe(FURY.decayAfter + 3)
		T.expect(rules.decayPerSecond).toBe(FURY.decayPerSecond)
		-- PROJEKT: Fury falls after 5 -> 7 s without a hit (the base 4 s)
		T.expect(WarriorHooks.furyRules(FURY, valueAt("berserker_amok", "amok", 1)).decayAfter).toBe(5)
		local state = Fury.set(Fury.new(), 0, 6, 10)
		local plain = Fury.step(state, FURY.decayAfter + 1, 10, true, false, FURY)
		local amok = Fury.step(state, FURY.decayAfter + 1, 10, true, false, rules)
		T.expect(plain.stacks < 6).toBe(true)
		T.expect(amok.stacks).toBe(6)
	end)

	T.it("full Fury needs a cap above 0", function()
		T.expect(WarriorHooks.fullFury(5, 5)).toBe(true)
		T.expect(WarriorHooks.fullFury(4, 5)).toBe(false)
		T.expect(WarriorHooks.fullFury(0, 0)).toBe(false)
	end)

	T.it("Eternal Whirl holds Fury only with an enemy near", function()
		T.expect(WarriorHooks.furyHeld(1, 1)).toBe(true)
		T.expect(WarriorHooks.furyHeld(1, 0)).toBe(false)
		T.expect(WarriorHooks.furyHeld(0, 4)).toBe(false)
		-- a held Fury (frozen) does not fall
		local state = Fury.set(Fury.new(), 0, 6, 10)
		T.expect(Fury.step(state, 30, 10, true, true, FURY).stacks).toBe(6)
	end)

	T.it("Eternal Whirl's drawback with exactly one enemy, eased by Eye of the Storm, never below 0", function()
		local penalty = valueAt("berserker_eternalWhirl", "lonePenalty", 1)
		-- 2026-12-16 (merge with the Guardian and the Champion): 20 -> 5, R7 Hunter / Hurricane at 69-70
		T.expect(penalty).toBe(5)
		T.expect(WarriorHooks.loneTarget(penalty, 0, 1)).toBe(5)
		T.expect(WarriorHooks.loneTarget(penalty, 0, 2)).toBe(0)
		T.expect(WarriorHooks.loneTarget(penalty, 0, 0)).toBe(0)
		-- 2026-12-16: Eye of the Storm 2 -> 5, rank 3 lifts the whole drawback
		T.expect(WarriorHooks.loneTarget(penalty, valueAt("berserker_eyeOfStorm", "eyeOfStorm", 1), 1)).toBe(3)
		T.expect(WarriorHooks.loneTarget(penalty, valueAt("berserker_eyeOfStorm", "eyeOfStorm", 3), 1)).toBe(0)
		T.expect(WarriorHooks.loneTarget(penalty, 50, 1)).toBe(0)
		T.expect(WarriorHooks.loneTarget(0, 5, 1)).toBe(0)
	end)

	T.it("periodic effects are due after their interval (Steel Hurricane 3 s, Bloodbath 2 s)", function()
		T.expect(WarriorHooks.due(nil, 0, B.waveInterval)).toBe(true)
		T.expect(WarriorHooks.due(10, 12.5, B.waveInterval)).toBe(false)
		T.expect(WarriorHooks.due(10, 13, B.waveInterval)).toBe(true)
		T.expect(WarriorHooks.due(10, 12, valueAt("berserker_bloodbath", "bloodbathFury", 1))).toBe(true)
		T.expect(WarriorHooks.due(nil, 0, 0)).toBe(false)
		T.expect({ B.waveInterval, B.waveRadius, B.cleaveRadius, B.holdRadius }).toEqual({ 3, 8, 6, 10 })
	end)
end)

T.describe("Berserker: area skills (Wide Swing, Centrifugal, Laceration)", function()
	T.it("Wide Swing pays once per cast at the third different enemy", function()
		local need, window = B.areaTargets, B.areaWindow
		local s, hit = WarriorHooks.areaHit(nil, "whirlwind", "a", 0, window, need)
		T.expect(hit).toBe(false)
		s, hit = WarriorHooks.areaHit(s, "whirlwind", "a", 0.01, window, need)
		T.expect({ s.count, hit }).toEqual({ 1, false })
		s, hit = WarriorHooks.areaHit(s, "whirlwind", "b", 0.02, window, need)
		T.expect(hit).toBe(false)
		s, hit = WarriorHooks.areaHit(s, "whirlwind", "c", 0.03, window, need)
		T.expect({ s.count, hit }).toEqual({ 3, true })
		s, hit = WarriorHooks.areaHit(s, "whirlwind", "d", 0.04, window, need)
		T.expect({ s.count, hit }).toEqual({ 4, false })
		-- a new cast (after the window, or another skill) counts again
		local later, again = WarriorHooks.areaHit(s, "whirlwind", "a", 1, window, need)
		T.expect({ later.count, again }).toEqual({ 1, false })
		local other = WarriorHooks.areaHit(s, "warStomp", "a", 0.05, window, need)
		T.expect(other.count).toBe(1)
	end)

	T.it("Centrifugal pulls the hook's studs towards the player, never past the pull's gap", function()
		local gap = Knockback.PULL_GAP
		-- an enemy 10 studs east of the player at the origin, a pull of 4 studs: Push.pull lands it at 6
		local x, z = WarriorHooks.pullPoint(10, 0, 0, 0, valueAt("berserker_centrifugal", "centrifugal", 3), gap)
		T.expect(math.abs(Knockback.pullDistance(10, 0, x, z) - 4) < 1e-9).toBe(true)
		T.expect(math.abs(z) < 1e-9).toBe(true)
		-- close to the player: only up to the gap
		local x2 = WarriorHooks.pullPoint(4, 0, 0, 0, 4, gap)
		T.expect(math.abs(Knockback.pullDistance(4, 0, x2, 0) - 1) < 1e-9).toBe(true)
		local x3 = WarriorHooks.pullPoint(2, 0, 0, 0, 4, gap)
		T.expect(Knockback.pullDistance(2, 0, x3, 0)).toBe(0)
		T.expect({ WarriorHooks.pullPoint(5, 5, 5, 5, 4, gap) }).toEqual({ 5, 5 })
	end)

	T.it("Laceration: hook % of attack over its seconds, as the skills' bleeds (Traits.dotTick)", function()
		local pct = valueAt("berserker_laceration", "laceration", 3)
		T.expect(pct).toBe(50)
		T.expect(B.laceration).toBe(4)
		-- 200 attack, 50 % over 4 s = 100 over 3 ticks
		T.expect(math.abs(Traits.dotTick(200, pct, B.laceration, 0) - 100 / 3) < 1e-9).toBe(true)
	end)
end)

T.describe("Berserker: bleeds (Rending Cuts, Blood Plague, Taste of Blood, Bloodthirst, Infection)", function()
	T.it("Bloodthirst: hook % per stack of the player's bleeds, at most stackDamageMax stacks", function()
		local per = valueAt("berserker_bloodthirst", "bloodthirst", 5)
		T.expect(per).toBe(3)
		T.expect(WarriorHooks.stackDamage(per, 2, B.stackDamageMax)).toBe(6)
		T.expect(WarriorHooks.stackDamage(per, 9, B.stackDamageMax)).toBe(3 * B.stackDamageMax)
		T.expect(WarriorHooks.stackDamage(per, 0, B.stackDamageMax)).toBe(0)
		T.expect(WarriorHooks.stackDamage(0, 3, B.stackDamageMax)).toBe(0)
	end)

	T.it("Blood Plague jumps to the hook's enemies, Infection adds one by its chance", function()
		T.expect(WarriorHooks.spreadCount(1, 0, 0)).toBe(1)
		T.expect(WarriorHooks.spreadCount(2, 100, 0.99)).toBe(3) -- PROJEKT: 3 enemies with Plague 3 + Infection 3
		T.expect(WarriorHooks.spreadCount(2, 33, 0.5)).toBe(2)
		T.expect(WarriorHooks.spreadCount(2, 33, 0.2)).toBe(3)
		T.expect(WarriorHooks.spreadCount(0, 100, 0)).toBe(0)
		T.expect(B.spreadRadius).toBe(8)
	end)

	T.it("Bloodbath + Infection: one stack over the limit, its step by chance, kept once there", function()
		local hook = valueAt("berserker_bloodbath", "bloodbath", 1)
		local max = WarriorRules.bleedStacks.max
		T.expect(hook).toBe(3)
		-- without Infection the bleedStacks limit
		T.expect(WarriorHooks.bleedLimit(nil, hook, 0, 0, 3, max)).toBe(3)
		-- below the limit nothing to roll
		T.expect(WarriorHooks.bleedLimit(nil, hook, 33, 0.9, 1, max)).toBe(4)
		-- the step 3 -> 4 by chance
		T.expect(WarriorHooks.bleedLimit(nil, hook, 33, 0.9, 3, max)).toBe(3)
		T.expect(WarriorHooks.bleedLimit(nil, hook, 33, 0.1, 3, max)).toBe(4)
		T.expect(WarriorHooks.bleedLimit(nil, hook, 100, 0.99, 3, max)).toBe(4) -- PROJEKT: 4 stacks at rank 3
		-- a bleed already on the extra stack keeps it
		T.expect(WarriorHooks.bleedLimit(nil, hook, 33, 0.9, 4, max)).toBe(4)
		-- never over WarriorRules.bleedStacks.max; no bleedStacks = no extra stack
		T.expect(WarriorHooks.bleedLimit(nil, max, 100, 0, max, max)).toBe(max)
		T.expect(WarriorHooks.bleedLimit(nil, 0, 100, 0, 1, max)).toBe(1)
	end)

	T.it("Taste of Blood: points per bleeding enemy near, at most lifestealMax", function()
		local per = valueAt("berserker_tasteOfBlood", "tasteOfBlood", 3)
		T.expect(per).toBe(2)
		T.expect(WarriorHooks.bleedLifesteal(per, 3, B.lifestealMax)).toBe(6)
		T.expect(WarriorHooks.bleedLifesteal(per, 9, B.lifestealMax)).toBe(10)
		T.expect(WarriorHooks.bleedLifesteal(per, 0, B.lifestealMax)).toBe(0)
		T.expect({ B.lifestealRadius, B.lifestealMax }).toEqual({ 10, 5 })
	end)

	-- 2026-12-16: 1 s at every rank (bleeds tick every second; +2 / +3 s broke R4 and rendingGash, Data/Paths/Warrior)
	T.it("Rending Cuts adds a whole second", function()
		T.expect({
			valueAt("berserker_rendingCuts", "rendingCuts", 1),
			valueAt("berserker_rendingCuts", "rendingCuts", 3),
		}).toEqual({ 1, 1 })
	end)
end)

T.describe("Berserker: Bleed Burst (Bloodthirsty, Deep Wound, River of Blood) and Bloodbath's drawback", function()
	T.it("Bloodthirsty heals a share of everything the burst dealt", function()
		T.expect(WarriorHooks.burstHeal(300, valueAt("berserker_bloodthirsty", "bloodthirsty", 1))).toBe(30)
		T.expect(WarriorHooks.burstHeal(300, valueAt("berserker_bloodthirsty", "bloodthirsty", 3))).toBe(90)
		T.expect(WarriorHooks.burstHeal(0, 30)).toBe(0)
	end)

	T.it("Deep Wound: a new bleed of hook % of the burst over its seconds", function()
		local pct = valueAt("berserker_deepWound", "deepWound", 3)
		T.expect(pct).toBe(50)
		T.expect(math.abs(Traits.dotTick(300, pct, B.rebleed, 0) - 50) < 1e-9).toBe(true)
	end)

	T.it("River of Blood stuns for the hook's seconds at 3+ stacks, never a boss", function()
		local seconds = valueAt("berserker_riverOfBlood", "riverOfBlood", 1)
		T.expect(seconds).toBe(1)
		T.expect(WarriorHooks.burstStuns(seconds, 3, B.stunStacks, false)).toBe(true)
		T.expect(WarriorHooks.burstStuns(seconds, 2, B.stunStacks, false)).toBe(false)
		T.expect(WarriorHooks.burstStuns(seconds, 5, B.stunStacks, true)).toBe(false)
		T.expect(WarriorHooks.burstStuns(0, 5, B.stunStacks, false)).toBe(false)
		-- the burst falls at Outpour's stacks, which reach River of Blood's
		T.expect(nodeOf("berserker_outpour").values.outpour >= B.stunStacks).toBe(true)
	end)

	T.it("Bloodbath's heal cut, eased by Bloodletting, 0..100", function()
		local penalty = valueAt("berserker_bloodbath", "bloodbathHeal", 1)
		T.expect(penalty).toBe(30)
		T.expect(WarriorHooks.healTakenPct(penalty, 0)).toBe(30)
		T.expect(WarriorHooks.healTakenPct(penalty, valueAt("berserker_bloodletting", "bloodletting", 3))).toBe(15)
		T.expect(WarriorHooks.healTakenPct(penalty, 40)).toBe(0)
		T.expect(WarriorHooks.healTakenPct(0, 5)).toBe(0)
	end)
end)
