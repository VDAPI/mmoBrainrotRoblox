--!nocheck
-- Party hunting grounds (2026-12-25): the area record `party` makes the ground (no live area has one yet: FIXTURE is
-- known only to this test, put among the Duskwood's areas for one case at a time).

local AreaAdvice = require("../src/shared/Logic/AreaAdvice")
local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local AutoGrind = require("../src/shared/Logic/AutoGrind")
local B = require("./Balance")
local F = require("../src/shared/Logic/FightSim")
local LevelLock = require("../src/shared/Logic/LevelLock")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local Maps = require("../src/shared/Data/Maps")
local MonsterAbilities = require("../src/shared/Data/MonsterAbilities")
local MonsterStats = require("../src/shared/Logic/MonsterStats")
local Monsters = require("../src/shared/Data/Monsters")
local PartyGround = require("../src/shared/Logic/PartyGround")
local PartyGrounds = require("../src/shared/Data/PartyGrounds")
local PartyLoot = require("../src/shared/Logic/PartyLoot")
local SpawnPlaces = require("../src/shared/Logic/SpawnPlaces")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Test = require("./Test")
local pl = require("../src/shared/Data/Localization/pl")
local en = require("../src/shared/Data/Localization/en")

local describe, it, expect = Test.describe, Test.it, Test.expect

local FIXTURE = {
	id = "fixture_party",
	nameKey = "area.duskwood_cultvillage",
	lv = { 35, 40 },
	kinds = { "darkCultist", "skeletonGuard", "necromancer" },
	rect = { -2000, -2000, -1700, -1700 },
	groups = 0,
	party = {
		min = 2,
		max = 4,
		roles = { guard = "skeletonGuard", shooter = "darkCultist", healer = "necromancer" },
		courtyards = {
			{ x = -1950, z = -1950, r = 30, groups = 1 },
			{ x = -1850, z = -1850, r = 45, groups = 2 },
			{ x = -1750, z = -1750, r = 50, groups = 3 },
		},
		elite = { kind = "necromancer", x = -1740, z = -1740 },
	},
}

-- `fn` with the fixture among the Duskwood's areas
local function placed(fn: () -> ())
	local list = Areas.byMap.duskwood.areas
	table.insert(list, FIXTURE)
	local ok, err = pcall(fn)
	table.remove(list)
	if not ok then
		error(err, 0)
	end
end

local function dist(a, b): number
	return math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2)
end

local function count(list, value): number
	local n = 0
	for _, v in list do
		n += if v == value then 1 else 0
	end
	return n
end

-- the rules a party area of the live data must keep too
local function check(mapId: string, area)
	local party = area.party
	expect(party.min >= 1 and party.min <= party.max).toBe(true)
	expect(area.groups).toBe(0)
	for _, kind in party.roles do
		expect(Monsters.get(kind) ~= nil and table.find(area.kinds, kind) ~= nil).toBe(true)
	end
	expect(Monsters.get(party.roles.guard).attack).toBe("melee")
	expect(Monsters.get(party.roles.shooter).attack).toBe("ranged")
	expect(Monsters.get(party.roles.healer).attack).toBe("ranged")
	expect(Monsters.get(party.elite.kind).elites ~= false).toBe(true)
	local list = AreaSpawns.partyGround(mapId, area)
	local groups = 0
	for _, yard in party.courtyards do
		groups += yard.groups
	end
	expect(#list).toBe(groups + 1)
	for i, a in list do
		expect(MapTerrain.walkable(mapId, a.position.x, a.position.z, 4)).toBe(true)
		if a.court == 0 then
			continue
		end
		expect(dist(a.position, party.courtyards[a.court]) <= party.courtyards[a.court].r).toBe(true)
		local mine = SpawnPlaces.shape(a.members, a.count, area.lv[2])
		for j = i + 1, #list do
			local b = list[j]
			if b.court ~= 0 then
				local need = SpawnPlaces.apart(mine, SpawnPlaces.shape(b.members, b.count, area.lv[2]))
				expect(`{a.id} {b.id} {dist(a.position, b.position) + 1.5 >= need}`).toBe(`{a.id} {b.id} true`)
			end
		end
	end
end

describe("Party hunting grounds: the ground from data", function()
	it("every live party area and the fixture keep the rules", function()
		check("fixture", FIXTURE)
		for mapId, def in Areas.byMap do
			for _, area in def.areas do
				if area.party then
					check(mapId, area)
				end
			end
		end
	end)

	it("a group of 5-6 has two defenders, one healer and shooters", function()
		for _, s in AreaSpawns.partyGround("fixture", FIXTURE) do
			if s.court == 0 then
				expect(s.variant).toBe("elite")
				expect(s.members).toEqual({ "necromancer" })
				expect(s.healer).toBeNil()
				continue
			end
			expect(s.count == 5 or s.count == 6).toBe(true)
			expect(#s.members).toBe(s.count)
			expect(count(s.members, "skeletonGuard")).toBe(2)
			expect(count(s.members, "necromancer")).toBe(1)
			expect(count(s.members, "darkCultist")).toBe(s.count - 3)
			expect(s.healer).toBe("necromancer")
			expect(s.level).toEqual({ min = 35, max = 40 })
			expect(s.respawn).toEqual(AreaProfiles.PARTY.respawn)
		end
	end)

	it("the server runs the groups whole: over the pull limit, never divided, copied or led", function()
		placed(function()
			local list = {}
			for _, s in AreaSpawns.partyGrounds(Areas.byMap.duskwood) do
				if s.areaId == FIXTURE.id then -- (the Duskwood has a live one too: Twierdza Kultu)
					table.insert(list, s)
				end
			end
			expect(#list).toBe(7)
			local entries = SpawnerPlan.map("duskwood", list)
			expect(#entries).toBe(#list)
			for i, e in entries do
				expect(e.data.id).toBe(list[i].id)
				expect(e.kinds).toEqual(list[i].members)
				expect(e.maxSize).toBe(list[i].count)
				expect(e.leader).toBeNil()
				expect(e.area).toBeNil()
			end
		end)
	end)

	it("the ordinary groups, Auto Hunt and the advice leave it alone", function()
		placed(function()
			local def = Areas.byMap.duskwood
			local map = Maps.get("duskwood")
			for _, s in
				AreaSpawns.region(
					{ map = "fixture", roads = {}, lakes = {}, avoid = {}, caves = {}, areas = { FIXTURE } },
					{ x = 5000, z = 5000 }
				)
			do
				error(`{s.id} was generated in a party ground`)
			end
			local yards = 0
			for _, c in AreaSpawns.reservedCircles(def) do
				yards += if c.x == -1850 and c.r == 45 + AreaSpawns.LAIR_CLEARANCE then 1 else 0
			end
			expect(yards).toBe(1)
			expect((AutoGrind.groundAt("duskwood", map.offset.x - 1850, map.offset.z - 1850))).toBeNil()
			expect(AreaAdvice.isRecommended(FIXTURE, 37)).toBe(false)
		end)
	end)

	it("its monsters get twice the HP through the area's multipliers; other areas keep theirs", function()
		expect(AreaProfiles.byId.party).toBeNil()
		placed(function()
			expect(AreaProfiles.ofArea("fixture_party")).toBe(AreaProfiles.PARTY)
			local mods = AreaProfiles.modsOf("fixture_party")
			local def = Monsters.get("skeletonGuard")
			local plain = MonsterStats.compute(def, 37, "normal", 5).maxHp
			local strong = MonsterStats.compute(def, 37, "normal", 5, mods).maxHp
			expect(math.abs(strong / plain - 2) < 0.01).toBe(true)
		end)
		for _, area in Areas.byMap.duskwood.areas do
			local own = if area.party then AreaProfiles.PARTY else AreaProfiles.get(area.profile)
			expect(AreaProfiles.modsOf(area.id)).toBe(own or AreaProfiles.NEUTRAL)
		end
	end)

	it("a player 10 levels above the ground may still fight its Elite", function()
		local elite = AreaSpawns.partyGround("fixture", FIXTURE)[7]
		local level = MonsterStats.compute(Monsters.get(elite.monster), elite.level.max, "elite").level
		expect(LevelLock.over(FIXTURE.lv[2] + 10, LevelLock.capOf({ variant = "elite" }, level))).toBe(false)
	end)

	it("warns in both languages and names the heal", function()
		for _, t in { pl, en } do
			expect(string.find(t["area.party.warn"], "{min}–{max}", 1, true) ~= nil).toBe(true)
			expect(t[`ability.{PartyGrounds.MEND.id}.name`] ~= nil).toBe(true)
		end
	end)
end)

describe("Party hunting grounds: courtyards and the Elite", function()
	local IDS = { "a", "b", "c" }
	local W = PartyGrounds.WINDOW
	local function step(s, now, busy): boolean
		return PartyGround.step(s, IDS, now, W, busy == true)
	end

	it("comes when every group fell within the window, in any order, and goes with its death", function()
		local s = PartyGround.new()
		expect(step(s, 0)).toBe(false)
		PartyGround.killed(s, "b", 10)
		PartyGround.killed(s, "a", 20)
		expect(step(s, 30)).toBe(false)
		PartyGround.killed(s, "c", 40)
		expect(PartyGround.called(s)).toBe(false)
		expect(step(s, 41)).toBe(true)
		expect(PartyGround.called(s)).toBe(true)
		PartyGround.killed(s, "a", 50) -- a group that came back counts for nothing while the Elite is there
		PartyGround.reset(s)
		expect(step(s, 60)).toBe(false)
		PartyGround.killed(s, "b", 61)
		PartyGround.killed(s, "c", 62)
		expect(step(s, 63)).toBe(false)
	end)

	it("an abandoned ground runs out: an old kill counts no more until it is made again", function()
		local s = PartyGround.new()
		PartyGround.killed(s, "a", 0)
		PartyGround.killed(s, "b", W - 10)
		PartyGround.killed(s, "c", W + 1)
		expect(step(s, W + 1)).toBe(false)
		PartyGround.killed(s, "a", W + 60)
		expect(step(s, W + 61)).toBe(true)
	end)

	it("an Elite nobody fights leaves after the window, one in a fight stays", function()
		local s = PartyGround.new()
		for _, id in IDS do
			PartyGround.killed(s, id, 0)
		end
		expect(step(s, 1)).toBe(true)
		expect(step(s, W)).toBe(true)
		expect(step(s, W + 5, true)).toBe(true)
		expect(step(s, W + 6)).toBe(false)
		expect(step(s, W + 7)).toBe(false)
	end)

	it("a ground without groups never calls", function()
		expect(PartyGround.step(PartyGround.new(), {}, 1, W, false)).toBe(false)
	end)
end)

describe("Party hunting grounds: the healer", function()
	local HEAL = PartyGrounds.MEND.heal
	local function member(share: number, x: number?)
		return { hp = share * 200, stats = { maxHp = 200 }, root = { Position = { X = x or 0, Y = 0, Z = 0 } } }
	end
	-- the pure rule only subtracts positions
	local mt = {}
	mt.__sub = function(a, b)
		return { X = a.X - b.X, Y = a.Y - b.Y, Z = a.Z - b.Z }
	end
	local function group(...)
		local list = { ... }
		for _, m in list do
			setmetatable(m.root.Position, mt)
		end
		return list
	end

	it("picks the most wounded living ally in range, never itself", function()
		local own, hurt, worse, dead, far =
			member(0.1), member(0.7), member(0.4), member(0), member(0.2, HEAL.range + 1)
		expect(PartyGround.wounded(group(own, hurt, worse, dead, far), own, HEAL)).toBe(worse)
		expect(PartyGround.wounded(group(own), own, HEAL)).toBeNil()
		expect(PartyGround.wounded(group(own, member(HEAL.below)), own, HEAL)).toBeNil()
		expect(PartyGround.wounded(group(own, dead, far), own, HEAL)).toBeNil()
	end)

	it("is a cast long enough to break, and no Elite II ability", function()
		expect(PartyGrounds.MEND.windup >= 2).toBe(true)
		expect(PartyGrounds.MEND.cooldown >= 4 * PartyGrounds.MEND.windup).toBe(true)
		expect(MonsterAbilities.get(PartyGrounds.MEND.id)).toBeNil()
	end)

	it("never makes a group unkillable: under a sixth of the damage of the weakest pair of the level", function()
		local classes = { "Warrior", "Mage", "Hunter", "Cleric" }
		for _, level in { 35, 37, 40 } do
			local worst = 0
			for _, kind in { "skeletonGuard", "darkCultist" } do
				local def = Monsters.get(kind)
				local m = table.clone(MonsterStats.compute(def, level, "normal", 6, AreaProfiles.PARTY))
				m.delivery, m.kind = def.attack, def
				local hps = m.maxHp * HEAL.pct / (PartyGrounds.MEND.windup + PartyGrounds.MEND.cooldown)
				local least = math.huge
				for _, class in classes do
					least = math.min(least, F.dps(B.player(class, level), m, 1.2))
				end
				worst = math.max(worst, hps / (2 * least))
			end
			print(string.format("  L%d: unbroken heals = %.1f%% of the weakest pair's damage", level, worst * 100))
			expect(worst < 1 / 6).toBe(true)
		end
	end)
end)

describe("Party hunting grounds: rewards", function()
	it("own rolls for up to four do not outgrow the drop of an ordinary ground by more than x1.6 a kill", function()
		local p = AreaProfiles.PARTY
		expect(p.itemChanceMul * 4 <= 1.6 and p.materialMul * 4 <= 1.6).toBe(true)
		expect(p.itemChanceMul * 2 <= 1).toBe(true)
		expect(p.topTierMul > 1 and p.goldMul <= 1).toBe(true)
	end)

	it("the EXP pays the time of twice the HP; the party's pool is the old one", function()
		expect(AreaProfiles.PARTY.expMul > 1 and AreaProfiles.PARTY.expMul < AreaProfiles.PARTY.hpMul).toBe(true)
		expect(PartyLoot.poolMul(2)).toBe(1.5)
		expect(PartyLoot.poolMul(3)).toBe(2)
		expect(PartyLoot.poolMul(4)).toBe(2.5)
	end)
end)
