--!strict
-- Warrior tree A, the Champion direction (champion: trunk, Slayer, Gladiator): the hooks of its former `soon` nodes
-- (art/zespol/drzewka/wojownik/BRAKI-HAKOW.md, HAKI.md; zespol/drzewka/wojownik/A/PROJEKT.md §5, §7). Pure rules in
-- Logic/WarriorHooks ("Czempion"), fixed numbers in Data/WarriorRules.champion, the server in WarriorService.

local fs = require("@lune/fs")

local Combat = require("../src/shared/Data/Combat")
local Config = require("../src/shared/Config")
local GamePaths = require("../src/shared/Logic/Paths")
local PathData = require("../src/shared/Data/Paths")
local T = require("./Test")
local WarriorHooks = require("../src/shared/Logic/WarriorHooks")
local WarriorRules = require("../src/shared/Data/WarriorRules")

local CHAMPION = WarriorRules.champion

local function nodeOf(id: string): any
	return GamePaths.findNode(id) :: any
end

-- Every node of the Champion direction (trunk and both branches).
local function championNodes(): { any }
	local out = {}
	local dir = PathData.get("champion") :: any
	for _, row in dir.rows do
		for _, n in row.nodes do
			table.insert(out, n)
		end
	end
	return out
end

local function sources(dir: string, out: { string })
	for _, name in fs.readDir(dir) do
		local path = `{dir}/{name}`
		if fs.isDir(path) then
			sources(path, out)
		elseif string.sub(name, -5) == ".luau" then
			table.insert(out, fs.readFile(path))
		end
	end
end

T.describe("Warrior Champion: data", function()
	T.it("no Champion node is `soon` any more and every hook of its nodes has a receiver in the code", function()
		local texts: { string } = {}
		sources("src/server", texts)
		sources("src/shared/Logic", texts)
		local function received(hook: string): boolean
			for _, text in texts do
				if string.find(text, `"{hook}"`, 1, true) then
					return true
				end
			end
			return false
		end
		local count = 0
		for _, n in championNodes() do
			count += 1
			T.expect({ n.id, n.soon }).toEqual({ n.id, nil })
			local parts: { any } = { n.passive }
			for _, variant in n.variants or {} do
				table.insert(parts, variant.passive)
			end
			for _, passive in parts do
				for hook in (passive and passive.hooks) or {} do
					T.expect({ n.id, hook, received(hook) }).toEqual({ n.id, hook, true })
				end
			end
		end
		T.expect(count).toBe(6 + 12 + 12)
	end)

	T.it("the node values the rules read (ranks linear, PROJEKT §5)", function()
		T.expect(nodeOf("champion_quickFeet").values.quickFeet).toEqual({ 1, 3 })
		T.expect(nodeOf("champion_giantSlayer").values.bossRamp).toBe(1)
		T.expect(nodeOf("champion_titanslayer").values)
			.toEqual({ titanRamp = 4, titanCap = 40, offTarget = 40, areaNoFury = 1 })
		T.expect(nodeOf("champion_bigCap").values.bigCap).toEqual({ 3.3, 10 })
		T.expect(nodeOf("champion_quickRamp").values.quickRamp).toEqual({ 0.33, 1 })
		T.expect(nodeOf("champion_shieldReflect").values.shieldReflect).toEqual({ 16, 10 })
		T.expect(nodeOf("champion_shieldReflect").weapon ~= nil).toBe(true) -- shield only
		T.expect(nodeOf("champion_lastWord").values.lastWordCd).toBe(WarriorRules.lastStand.lock)
	end)

	T.it("the rule numbers match the node texts (8 s and 5 stacks, 4 s, 5 s)", function()
		T.expect({ CHAMPION.weakSpot.duration, CHAMPION.weakSpot.maxStacks }).toEqual({ 8, 5 })
		T.expect(CHAMPION.vengeance.duration).toBe(4)
		T.expect(CHAMPION.titan.interval).toBe(5)
		T.expect({ CHAMPION.bossRamp.interval, CHAMPION.bossRamp.max }).toEqual({ 10, 5 })
		T.expect(CHAMPION.counterStun.gap).toBe(8)
		T.expect(CHAMPION.sidestep.leap).toBe(10)
		-- Weak Spot at its full stacks fills Sunder's 40 % up to the armour break cap
		T.expect(5 * 2 + 40 <= 50).toBe(true)
	end)
end)

T.describe("Warrior Champion: Challenged tracking", function()
	T.it("any hook that reads the Challenged one makes single-target hits mark it", function()
		local function hooks(map: { [string]: number }): (id: string) -> number
			return function(id: string): number
				return map[id] or 0
			end
		end
		T.expect(WarriorHooks.tracksChallenge(hooks({}), CHAMPION.trackHooks)).toBe(false)
		T.expect(WarriorHooks.tracksChallenge(hooks({ challenged = 3 }), CHAMPION.trackHooks)).toBe(true)
		T.expect(WarriorHooks.tracksChallenge(hooks({ titanRamp = 4 }), CHAMPION.trackHooks)).toBe(true)
		T.expect(WarriorHooks.tracksChallenge(hooks({ challengedHealCut = 15 }), CHAMPION.trackHooks)).toBe(true)
		T.expect(WarriorHooks.tracksChallenge(hooks({ bossRamp = 1 }), CHAMPION.trackHooks)).toBe(false)
	end)

	T.it("once per gap", function()
		T.expect(WarriorHooks.gapReady(nil, 0, 8)).toBe(true)
		T.expect(WarriorHooks.gapReady(10, 17.9, 8)).toBe(false)
		T.expect(WarriorHooks.gapReady(10, 18, 8)).toBe(true)
	end)
end)

T.describe("Warrior Champion: ramps (Giant Slayer, Titanslayer)", function()
	T.it("Giant Slayer: +1 % every 10 s of the same boss, at most 5 %; a break or another boss starts anew", function()
		local rules = CHAMPION.bossRamp
		local r = WarriorHooks.rampStep(nil, "boss", 0, rules.gap)
		local function at(t: number, id: string?): number
			return WarriorHooks.rampBonus(r, id or "boss", t, rules.gap, rules.interval, 1, rules.max)
		end
		T.expect(at(0)).toBe(0)
		r = WarriorHooks.rampStep(r, "boss", 9, rules.gap)
		T.expect(at(9.9)).toBe(0)
		r = WarriorHooks.rampStep(r, "boss", 19, rules.gap)
		T.expect(at(19)).toBe(1)
		for t = 25, 80, 5 do
			r = WarriorHooks.rampStep(r, "boss", t, rules.gap)
		end
		T.expect(at(80)).toBe(rules.max)
		T.expect(at(80, "other")).toBe(0)
		T.expect(at(80 + rules.gap + 0.1)).toBe(0) -- the fight ended
		r = WarriorHooks.rampStep(r, "boss", 80 + rules.gap + 0.1, rules.gap)
		T.expect(at(80 + rules.gap + 0.1)).toBe(0)
	end)

	T.it(
		"Titanslayer: +4 % every 5 s up to 40 %, Quick Ramp 5 -> 4 s, Higher Cap +10, Duel Rhythm stretches the break",
		function()
			local rules = CHAMPION.titan
			T.expect(WarriorHooks.titanInterval(rules.interval, 0, rules.minInterval)).toBe(5)
			T.expect(WarriorHooks.titanInterval(rules.interval, 1, rules.minInterval)).toBe(4)
			T.expect(WarriorHooks.titanInterval(rules.interval, 0.33, rules.minInterval)).toBeNear(4.67, 1e-9)
			T.expect(WarriorHooks.titanInterval(rules.interval, 99, rules.minInterval)).toBe(rules.minInterval)
			local r: WarriorHooks.Ramp = { id = "t", since = 0, last = 0 }
			for t = 1, 60 do
				r = WarriorHooks.rampStep(r, "t", t, rules.gap)
			end
			T.expect(WarriorHooks.rampBonus(r, "t", 24.9, rules.gap, 5, 4, 40)).toBe(16)
			T.expect(WarriorHooks.rampBonus(r, "t", 60, rules.gap, 5, 4, 40)).toBe(40)
			T.expect(WarriorHooks.rampBonus(r, "t", 60, rules.gap, 4, 4, 50)).toBe(50)
			T.expect(WarriorHooks.rampFull(40, 40)).toBe(true)
			T.expect(WarriorHooks.rampFull(36, 40)).toBe(false)
			T.expect(WarriorHooks.rampFull(0, 0)).toBe(false)
			-- a 5 s pause: over without Duel Rhythm (gap 3), kept with it (gap 3 + 6)
			T.expect(WarriorHooks.rampBonus(r, "t", 65, rules.gap, 5, 4, 40)).toBe(0)
			T.expect(WarriorHooks.rampBonus(r, "t", 65, rules.gap + 6, 5, 4, 40)).toBe(40)
			local kept = WarriorHooks.rampStep(r, "t", 65, rules.gap + 6)
			T.expect(kept.since).toBe(0)
			local lost = WarriorHooks.rampStep(r, "t", 65, rules.gap)
			T.expect(lost.since).toBe(65)
			-- another Challenged one starts anew
			T.expect(WarriorHooks.rampStep(r, "u", 61, rules.gap).since).toBe(61)
		end
	)
end)

T.describe("Warrior Champion: Fate's Verdict", function()
	T.it("a finisher under its threshold (Execute 30 %, Last Cut 31 -> 35 %)", function()
		T.expect(WarriorHooks.belowFinisher(0.29, 30)).toBe(true)
		T.expect(WarriorHooks.belowFinisher(0.30, 30)).toBe(false)
		T.expect(WarriorHooks.belowFinisher(0.34, 35)).toBe(true)
		T.expect(WarriorHooks.belowFinisher(nil, 30)).toBe(false)
		T.expect(CHAMPION.fatesVerdict.skills.execute and CHAMPION.fatesVerdict.skills.vindicate).toBe(true)
		T.expect(Combat.lowHpFraction * 100).toBe(30)
	end)
end)

T.describe("Warrior Champion: crowd control on the Warrior", function()
	local pvpMul = Config.PvpCcMultiplier
	local maxCut = CHAMPION.cc.maxCut

	T.it("Will to Fight 8 -> 20 %: shorter control; with the PvP rule at most -60 % together", function()
		T.expect(WarriorHooks.ccDuration(2, false, pvpMul, 0, maxCut)).toBe(2)
		T.expect(WarriorHooks.ccDuration(2, false, pvpMul, 20, maxCut)).toBeNear(1.6, 1e-9)
		T.expect(WarriorHooks.ccDuration(2, false, pvpMul, 8, maxCut)).toBeNear(1.84, 1e-9)
		-- PvP: Apply already halved a 2 s stun to 1 s; 20 % more makes it 0.8 s = -60 % of 2 s
		T.expect(WarriorHooks.ccDuration(2 * pvpMul, true, pvpMul, 20, maxCut)).toBeNear(2 * (1 - maxCut / 100), 1e-9)
		-- Will to Fight 20 + Unbending 15: still -60 % in PvP, -35 % against monsters
		T.expect(WarriorHooks.ccDuration(2 * pvpMul, true, pvpMul, 35, maxCut)).toBeNear(0.8, 1e-9)
		T.expect(WarriorHooks.ccDuration(2, false, pvpMul, 35, maxCut)).toBeNear(1.3, 1e-9)
		-- never longer than the PvP rule alone
		T.expect(WarriorHooks.ccDuration(1, true, 0.3, 5, maxCut) <= 1).toBe(true)
		T.expect(WarriorHooks.ccDuration(0, false, pvpMul, 20, maxCut)).toBe(0)
	end)

	T.it("the control kinds and the ones a shield reflects", function()
		for _, kind in { "stun", "root", "freeze", "slow" } do
			T.expect({ kind, CHAMPION.cc.kinds[kind] }).toEqual({ kind, true })
		end
		T.expect(CHAMPION.reflect.kinds.slow).toBeNil()
		T.expect(CHAMPION.reflect.kinds.stun).toBe(true)
	end)

	T.it("Sidestep: a Charge leaps away only from a target already close", function()
		T.expect(WarriorHooks.sidesteps(1, 3, CHAMPION.sidestep.near)).toBe(true)
		T.expect(WarriorHooks.sidesteps(1, CHAMPION.sidestep.near + 0.1, CHAMPION.sidestep.near)).toBe(false)
		T.expect(WarriorHooks.sidesteps(0, 1, CHAMPION.sidestep.near)).toBe(false)
		T.expect(CHAMPION.sidestep.skill).toBe("charge")
	end)
end)

T.describe("Warrior Champion: Gladiator against healers and on the sand", function()
	T.it("Bloody Duel 15 -> 30 %, at most 40 %", function()
		T.expect(WarriorHooks.healCutPct(15, CHAMPION.healCut.cap)).toBe(15)
		T.expect(WarriorHooks.healCutPct(30, CHAMPION.healCut.cap)).toBe(30)
		T.expect(WarriorHooks.healCutPct(55, CHAMPION.healCut.cap)).toBe(40)
		T.expect(WarriorHooks.healCutPct(0, CHAMPION.healCut.cap)).toBe(0)
	end)

	T.it("Blood on Sand 1 -> 5 % max HP, x0.7 on players", function()
		T.expect(WarriorHooks.ccHeal(1000, 5, false, Combat.pvp.heal)).toBe(50)
		T.expect(WarriorHooks.ccHeal(1000, 5, true, Combat.pvp.heal)).toBeNear(50 * Combat.pvp.heal, 1e-9)
		T.expect(Combat.pvp.heal).toBe(0.7)
		T.expect(WarriorHooks.ccHeal(1000, 0, false, Combat.pvp.heal)).toBe(0)
	end)

	T.it("Arena Master and Lone Wolf; the plain keystone (and the Cleric's) stays as it was", function()
		local crowd, penalty = WarriorRules.soloArena.crowd, WarriorRules.soloArena.penalty
		-- plain
		T.expect({ WarriorHooks.soloArena(12, 2, crowd, penalty) }).toEqual({ 0, 0, 0 })
		T.expect({ WarriorHooks.soloArena(12, 2, crowd, penalty, 0, 0) }).toEqual({ 0, 0, 0 })
		-- Arena Master x0.6 -> x0.8 with two enemies, one enemy keeps the full 12
		local dealt, less, more = WarriorHooks.soloArena(12, 2, crowd, penalty, 0.8, 0)
		T.expect(dealt).toBeNear(9.6, 1e-9)
		T.expect(less).toBeNear(9.6, 1e-9)
		T.expect(more).toBe(0)
		T.expect({ WarriorHooks.soloArena(12, 1, crowd, penalty, 0.8, 0) }).toEqual({ 12, 12, 0 })
		-- Lone Wolf: +20 -> +10 % with 3+ enemies
		T.expect({ WarriorHooks.soloArena(12, 3, crowd, penalty, 0, 10) }).toEqual({ 0, 0, 10 })
		T.expect({ WarriorHooks.soloArena(12, 5, crowd, penalty, 0.6, 4) }).toEqual({ 0, 0, 16 })
		T.expect({ WarriorHooks.soloArena(12, 5, crowd, penalty, 0, 99) }).toEqual({ 0, 0, 0 })
		-- no keystone: nothing at all
		T.expect({ WarriorHooks.soloArena(0, 2, crowd, penalty, 0.8, 10) }).toEqual({ 0, 0, 0 })
	end)
end)
