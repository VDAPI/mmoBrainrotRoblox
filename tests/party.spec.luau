--!strict
-- S09: party loot, gold/EXP sharing, boss scaling and boss data.

local BossScaling = require("../src/shared/Logic/BossScaling")
local Config = require("../src/shared/Config")
local BossTuning = require("../src/shared/Data/BossTuning")
local Bosses = require("../src/shared/Data/Bosses")
local Exp = require("../src/shared/Logic/Exp")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local Loot = require("../src/shared/Logic/Loot")
local LootTables = require("../src/shared/Data/LootTables")
local Maps = require("../src/shared/Data/Maps")
local Monsters = require("../src/shared/Data/Monsters")
local Progression = require("../src/shared/Data/Progression")
local PartyLoot = require("../src/shared/Logic/PartyLoot")
local PartyState = require("../src/shared/Logic/PartyState")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local WARRIOR = { id = 1, classId = "Warrior" }
local WARRIOR2 = { id = 2, classId = "Warrior" }
local MAGE = { id = 3, classId = "Mage" }
local HUNTER = { id = 4, classId = "Hunter" }

describe("PartyLoot.distribute", function()
	it("gives everything to a single member", function()
		local result = PartyLoot.distribute({
			{ uid = "a", classes = { "Mage" } },
			{ uid = "b", classes = nil },
		}, { WARRIOR }, Rng.new(1))
		expect(result.a).toBe(1)
		expect(result.b).toBe(1)
	end)

	it("gives a class item to the only member of that class", function()
		for seed = 1, 30 do
			local result = PartyLoot.distribute(
				{ { uid = "staff", classes = { "Mage" } } },
				{ WARRIOR, MAGE, HUNTER },
				Rng.new(seed)
			)
			expect(result.staff).toBe(3)
		end
	end)

	it("rolls between several members of the class", function()
		local seen = {}
		local rng = Rng.new(12345)
		for _ = 1, 60 do
			local result = PartyLoot.distribute(
				{ { uid = "axe", classes = { "Warrior" } } },
				{ WARRIOR, WARRIOR2, MAGE },
				rng
			)
			expect(result.axe == 1 or result.axe == 2).toBe(true)
			seen[result.axe] = true
		end
		expect(seen[1] and seen[2]).toBe(true)
	end)

	it("rolls between everybody when nobody has the class", function()
		local seen = {}
		local rng = Rng.new(12345)
		for _ = 1, 80 do
			local result = PartyLoot.distribute({ { uid = "bow", classes = { "Hunter" } } }, { WARRIOR, MAGE }, rng)
			seen[result.bow] = true
		end
		expect(seen[1] and seen[3]).toBe(true)
	end)

	it("rolls jewellery and materials between everybody", function()
		local seen = {}
		local rng = Rng.new(12345)
		for _ = 1, 120 do
			local result = PartyLoot.distribute({ { uid = "ring" } }, { WARRIOR, MAGE, HUNTER }, rng)
			seen[result.ring] = true
		end
		expect(seen[1] and seen[3] and seen[4]).toBe(true)
	end)

	it("assigns every item and nothing without candidates", function()
		local items = { { uid = "1" }, { uid = "2", classes = { "Mage" } }, { uid = "3", classes = { "Warrior" } } }
		local result = PartyLoot.distribute(items, { WARRIOR, MAGE }, Rng.new(5))
		expect(result["1"] ~= nil and result["2"] == 3 and result["3"] == 1).toBe(true)
		expect(next(PartyLoot.distribute(items, {}, Rng.new(5)))).toBeNil()
	end)
end)

describe("PartyLoot sharing", function()
	-- S134b: the pool grows by Progression.partyPoolPerMember % per extra counted member, split equally
	it("grows the pool by 50 % per extra member", function()
		expect(Progression.partyPoolPerMember).toBe(50)
		expect(PartyLoot.poolMul(0)).toBe(1)
		expect(PartyLoot.poolMul(1)).toBe(1)
		expect(PartyLoot.poolMul(2)).toBe(1.5)
		expect(PartyLoot.poolMul(3)).toBe(2)
		expect(PartyLoot.poolMul(4)).toBe(2.5)
		expect(PartyLoot.poolMul(5)).toBe(3)
	end)

	it("splits the pooled gold evenly with the remainder to one member", function()
		local shares = PartyLoot.splitGold(103, 4, Rng.new(3))
		local total, max, min = 0, 0, math.huge
		for _, share in shares do
			total += share
			max = math.max(max, share)
			min = math.min(min, share)
		end
		expect(#shares).toBe(4)
		expect(total).toBe(math.floor(103 * PartyLoot.poolMul(4))) -- 257
		expect(min).toBe(64)
		expect(max).toBe(65)
	end)

	it("sums the gold shares to the floored pool", function()
		for n = 1, 5 do
			local shares = PartyLoot.splitGold(77, n, Rng.new(n))
			local total = 0
			for _, share in shares do
				total += share
			end
			expect(#shares).toBe(n)
			expect(total).toBe(math.floor(77 * PartyLoot.poolMul(n)))
		end
	end)

	it("keeps solo gold intact", function()
		expect(PartyLoot.splitGold(77, 1, Rng.new(1))[1]).toBe(77)
		expect(PartyLoot.splitGold(77, 0, Rng.new(1))[1]).toBe(77)
	end)

	it("splits the pooled EXP evenly", function()
		expect(PartyLoot.splitExp(100, 1)).toBe(100)
		expect(PartyLoot.splitExp(100, 2)).toBe(75)
		expect(PartyLoot.splitExp(100, 3)).toBe(66)
		expect(PartyLoot.splitExp(100, 4)).toBe(62)
		expect(PartyLoot.splitExp(100, 5)).toBe(60)
		expect(PartyLoot.splitExp(100, 0)).toBe(100)
		expect(PartyLoot.splitExp(37.8, 1)).toBe(37)
	end)

	it("keeps a carried member out of the pool", function()
		-- monster 40, partyCarryGap 10: level 25 is carried, 30 is not
		expect(Progression.partyCarryGap).toBe(10)
		local shares = PartyLoot.expShares(100, {
			{ level = 40, active = true },
			{ level = 38, active = true },
			{ level = 25, active = true },
		}, 40)
		-- two counted: pool 150 % over 3 credited
		expect(shares[1]).toBe(50)
		expect(shares[2]).toBe(50)
		expect(shares[3]).toBe(33) -- total / n, no pool bonus
		local edge = PartyLoot.expShares(100, { { level = 40, active = true }, { level = 30, active = true } }, 40)
		expect(edge[1]).toBe(75)
		expect(edge[2]).toBe(75)
	end)

	it("keeps a passive member out of the pool", function()
		local shares = PartyLoot.expShares(100, {
			{ level = 40, active = true },
			{ level = 40, active = false },
		}, 40)
		expect(shares[1]).toBe(50)
		expect(shares[2]).toBe(50)
		local three = PartyLoot.expShares(
			100,
			{ { level = 40, active = true }, { level = 40, active = true }, { level = 40, active = false } },
			40
		)
		expect(three[1]).toBe(50)
		expect(three[3]).toBe(33)
	end)

	it("gives no pool bonus when everyone is carried", function()
		local shares = PartyLoot.expShares(90, {
			{ level = 10, active = true },
			{ level = 12, active = true },
			{ level = 5, active = true },
		}, 40)
		for _, share in shares do
			expect(share).toBe(30)
		end
	end)

	it("keeps a carried or passive solo player at 100 %", function()
		expect(PartyLoot.expShares(100, { { level = 5, active = true } }, 40)[1]).toBe(100)
		expect(PartyLoot.expShares(100, { { level = 40, active = false } }, 40)[1]).toBe(100)
		expect(PartyLoot.goldShares(77, { { level = 5, active = false } }, 40, Rng.new(2))[1]).toBe(77)
	end)

	it("pays gold with the same factors as EXP", function()
		local members = {
			{ level = 40, active = true },
			{ level = 40, active = true },
			{ level = 25, active = true },
		}
		local gold = PartyLoot.goldShares(90, members, 40, Rng.new(4))
		local total = 0
		for _, share in gold do
			total += share
		end
		-- 90 x (1.5 + 1.5 + 1) / 3 = 120
		expect(total).toBe(120)
		local exp = PartyLoot.expShares(90, members, 40)
		expect(exp[1]).toBe(45)
		expect(exp[3]).toBe(30)
	end)
end)

describe("BossScaling", function()
	-- S134: a boss never scales with the party (the old 30 x (1 + 0.6 x (players - 1)) for 4 players)
	it("keeps the boss HP the same for every party", function()
		expect(BossScaling.hpMultiplier()).toBe(Bosses.HP_BASE)
		expect(Bosses.HP_BASE).toBe(84)
		expect((Bosses :: any).SUMMON_PER_PLAYER).toBeNil()
	end)

	it("picks phases by HP", function()
		local t = { 0.7, 0.35 }
		expect(BossScaling.phaseFor(1, t)).toBe(1)
		expect(BossScaling.phaseFor(0.7, t)).toBe(2)
		expect(BossScaling.phaseFor(0.5, t)).toBe(2)
		expect(BossScaling.phaseFor(0.35, t)).toBe(3)
		expect(BossScaling.phaseFor(0.01, t)).toBe(3)
	end)

	it("locks after the daily runs for the rest of the UTC day (S30 bossRuns)", function()
		local day = 20000
		local now = day * 86400 + 3600
		expect(BossScaling.isLocked({ grimrok = { day = day, n = 3 } }, "grimrok", now, 3)).toBe(true)
		expect(BossScaling.isLocked({ grimrok = { day = day, n = 2 } }, "grimrok", now, 3)).toBe(false)
		expect(BossScaling.isLocked({ grimrok = { day = day, n = 1 } }, "grimrok", now, 1)).toBe(true)
		expect(BossScaling.isLocked({ grimrok = { day = day - 1, n = 3 } }, "grimrok", now, 3)).toBe(false)
		expect(BossScaling.isLocked({}, "grimrok", now)).toBe(false)
		expect(BossScaling.isLocked(nil, "grimrok", now)).toBe(false)
		expect(BossScaling.runsToday({ grimrok = { day = day, n = 2 } }, "grimrok", now)).toBe(2)
		expect(BossScaling.runsToday({ grimrok = { day = day - 1, n = 2 } }, "grimrok", now)).toBe(0)
		expect(BossScaling.addRun({ grimrok = { day = day, n = 2 } }, "grimrok", now)).toEqual({
			day = day,
			n = 3,
			k = 3,
		})
		expect(BossScaling.addRun({ grimrok = { day = day - 1, n = 3 } }, "grimrok", now)).toEqual({
			day = day,
			n = 1,
			k = 1,
		})
		-- A failed attempt uses the limit but adds no kill.
		local failed = BossScaling.addRun({ grimrok = { day = day, n = 1, k = 1 } }, "grimrok", now, false)
		expect(failed).toEqual({ day = day, n = 2, k = 1 })
		expect(BossScaling.killsToday({ grimrok = failed }, "grimrok", now)).toBe(1)
		expect(BossScaling.runsToday({ grimrok = failed }, "grimrok", now)).toBe(2)
		expect(BossScaling.isLocked({ grimrok = { day = day, n = 2 } }, "grimrok", now)).toBe(
			Config.Boss.dailyRuns <= 2
		)
		expect(BossScaling.untilReset(now)).toBe(86400 - 3600)
	end)

	-- S134c: the dungeon opens at boss level - 10 (owner 2026-10-15); the boss quest and the weekly contract stay at
	-- boss level - 5 (the S98 quest budget bands)
	it("S134c: enter from boss level - 10, the quest and the weekly contract from boss level - 5", function()
		expect(BossScaling.requiredLevel(20)).toBe(10)
		expect(BossScaling.requiredLevel(45)).toBe(35)
		expect(BossScaling.requiredLevel(70)).toBe(60)
		expect(BossScaling.requiredLevel(100)).toBe(90)
		expect(BossScaling.questLevel(20)).toBe(15)
		expect(QuestLogic.bossContractFor(14)).toBeNil()
		expect(QuestLogic.bossContractFor(15)).toBe("grimrok")
		for _, def in Bosses.list do
			local map = Maps.get(`dungeon_{def.region}`)
			assert(map, def.region)
			expect({ def.id, map.minLevel }).toEqual({ def.id, BossScaling.requiredLevel(def.level) })
		end
	end)

	it("S134c: a lower winner gets the share of its level a winner on the old entry level would", function()
		local share = Exp.monsterExp(20, "boss") * 0.6
		-- at the old entry level and above: exactly the old rule
		for _, level in { 15, 16, 20, 23, 30 } do
			expect({ level, Exp.bossExpFor(level, 20, share) }).toEqual({
				level,
				share * Exp.levelDiffMultiplier(level, 20),
			})
		end
		-- below it: the same fraction of the own level as at L15
		local ref = Exp.bossExpFor(15, 20, share) / Exp.expToNext(15)
		for _, level in { 10, 12, 14 } do
			local fraction = Exp.bossExpFor(level, 20, share) / Exp.expToNext(level)
			expect({ level, math.abs(fraction / ref - 1) <= 0.01 }).toEqual({ level, true })
		end
		-- continuous on the old entry level, and below it never more than the old rule
		local at14 = Exp.bossExpFor(14, 20, share)
		expect(at14 <= share * Exp.levelDiffMultiplier(14, 20)).toBe(true)
		expect(at14 < Exp.bossExpFor(15, 20, share)).toBe(true)
		expect(Exp.bossExpFor(10, 20, share) < at14).toBe(true)
	end)

	-- S134c: Loot.rollBossItem never gets the character's level: a Legendary / Mythic is at the boss level, a Unique /
	-- Heroic in the boss level's drop range (ItemRoll.dropLevelRange), for a winner of any level
	it(
		"S134c: the boss item is at the boss level whatever the winner's level (no character level in the roll)",
		function()
			local boss = LootTables.bosses.grimrok
			local low, high = ItemRoll.dropLevelRange(boss.level)
			local luck: Loot.BossLuck = { legendaryMul = 8, upgrade = 0, extra = 0 }
			local rng = Rng.new(134)
			local top = 0
			for _ = 1, 400 do
				local drop = Loot.rollBossItem(boss, 0, "Mage", rng, luck)
				if drop then
					if drop.rarity >= 4 then
						top += 1
						expect(drop.ilvl).toBe(boss.level)
					else
						expect(drop.ilvl >= low and drop.ilvl <= high).toBe(true)
					end
				end
			end
			expect(top > 0).toBe(true)
		end
	)
end)

describe("Boss data", function()
	it("has the four bosses with loot tables and dungeon maps", function()
		for _, id in { "grimrok", "morvane", "azgor", "vaelgrath" } do
			local def = Bosses.get(id)
			assert(def, id)
			expect(LootTables.bosses[id] ~= nil).toBe(true)
			expect(Maps.get(`dungeon_{def.region}`) ~= nil).toBe(true)
			expect(Bosses.forRegion(def.region)).toBe(def)
		end
	end)

	it("matches the DESIGN §16 rules", function()
		for _, def in Bosses.list do
			expect(def.timeLimit).toBe(900)
			expect(def.enrageAfter).toBe(480) -- owner 2026-12-09: 10 -> 8 min
			expect(#def.phases).toBe(2)
			expect(def.phases[1]).toBe(0.7)
			expect(def.phases[2]).toBe(0.35)
		end
	end)

	it("has valid attacks and summons", function()
		for _, def in Bosses.list do
			local usedPhases = {}
			for _, attack in def.attacks do
				-- S134: a split winds up to 3.2 s, a channel's windup is its spell (5 s)
				local most = if attack.mechanic == "channel" then 5 elseif attack.mechanic then 3.5 else 2.5
				expect({ attack.id, attack.windup >= 0.8 and attack.windup <= most }).toEqual({ attack.id, true })
				expect(attack.cooldown > attack.windup).toBe(true)
				expect(attack.damage > 0).toBe(true)
				if attack.shape == "ring" then
					expect((attack.inner or 0) > 0 and (attack.inner or 0) < (attack.radius or 0)).toBe(true)
				end
				for _, phase in attack.phases do
					usedPhases[phase] = true
				end
			end
			expect(usedPhases[1] and usedPhases[2] and usedPhases[3]).toBe(true)
			for _, summon in def.summons do
				expect(Monsters.get(summon.monster) ~= nil).toBe(true)
				expect(summon.phase >= 2 and summon.phase <= 3).toBe(true)
			end
		end
	end)

	-- lochy-R01: the school's hints and the finale exist in both languages; the finale's numbers
	it("the school of bosses has its hints and Morvane's finale its texts", function()
		local pl = require("../src/shared/Data/Localization/pl") :: any
		local en = require("../src/shared/Data/Localization/en") :: any
		local grimrok = Bosses.get("grimrok") :: any
		expect(grimrok.farFrom).toBe(2)
		for _, key in grimrok.school do
			local id = `boss.grimrok.hint.{key}`
			expect({ id, pl[id] ~= nil, en[id] ~= nil }).toEqual({ id, true, true })
		end
		for _, attack in grimrok.attacks do
			if attack.id == "sweep" or attack.id == "leap" then
				expect(table.find(attack.phases, 1) ~= nil).toBe(true)
			else
				expect({ attack.id, table.find(attack.phases, 1) }).toEqual({ attack.id, nil })
			end
		end
		local morvane = Bosses.get("morvane") :: any
		local finale = nil
		for _, attack in morvane.attacks do
			finale = finale or (attack.channel and attack.channel.finale)
			if attack.id == "curseField" then
				expect(attack.avoid).toBe(true)
				expect(attack.linger).toBe(8)
				expect(attack.damage <= 11.5 * 0.55).toBe(true)
			end
		end
		expect(finale and finale.phase).toBe(3)
		expect(finale and finale.stagger).toBe(6)
		expect(finale and finale.taken).toBe(1.25)
		for _, id in { "boss.morvane.falter", "boss.speakName", "story.morvane.spoken", "monster.cryptWarden" } do
			expect({ id, pl[id] ~= nil, en[id] ~= nil }).toEqual({ id, true, true })
		end
	end)

	it("Grimrok and Morvane follow their scripts", function()
		local grimrok = Bosses.get("grimrok")
		local morvane = Bosses.get("morvane")
		assert(grimrok and morvane, "bosses")
		expect((grimrok.haste or {})[3]).toBe(1.25)
		-- 2026-10-10: every boss calls two waves (phases 2 and 3); S134: 8 helpers for every party; audit lochy
		-- 2026-12-15: Azgor 4 at his level, Vaelgrath's phase 2 spawn fight beside the flying dragon (no shield)
		-- lochy-R01: Grimrok's waves are 4 solo, 8 from two (Summon.byParty), Morvane has one wave of two Crypt
		-- Wardens (bigger, named, at two sarcophagi) and none in phase 3.
		for _, def in Bosses.list do
			if def.id == "morvane" then
				continue
			end
			expect(#def.summons).toBe(2)
			for _, summon in def.summons do
				if summon.drums then
					continue
				end
				expect(summon.count).toBe(if def.id == "azgor" then 4 else 8)
				expect(summon.shield).toBe(if def.id == "vaelgrath" and summon.phase == 2 then nil else true)
				expect(summon.every).toBe(nil)
			end
		end
		for i, wave in { { 4, 8, 8, 8 }, { 2, 4, 4, 4 } } do
			for k, party in { 1, 2, 3, 5 } do
				expect(BossScaling.summonCount(grimrok.summons[i], party)).toBe(wave[k])
			end
		end
		-- bossy.pomysly B4: phase 3 has the war drums instead of a second shield wave; every call has helpers at both
		-- drums, and the drums stand at the foot of the galleries they come from
		local drums = grimrok.summons[2]
		expect({ drums.drums, drums.shield, drums.every }).toEqual({ true, nil, 8 })
		for i, anchor in drums.anchors or {} do
			expect(math.abs(anchor[1])).toBe(BossTuning.drums.out)
			expect(anchor[1] < 0).toBe(i % 2 == 1)
		end
		expect(#morvane.summons).toBe(1)
		local wardens = morvane.summons[1]
		expect(wardens.phase).toBe(2)
		expect(wardens.count).toBe(2)
		expect(wardens.shield).toBe(true)
		expect(wardens.variant).toBe("elite")
		expect(wardens.nameKey).toBe("monster.cryptWarden")
		expect(#(wardens.anchors or {})).toBe(2)
		local ring = nil
		for _, attack in morvane.attacks do
			if attack.shape == "ring" then
				ring = attack
			end
		end
		assert(ring, "ring")
		expect(ring.cooldown).toBe(16) -- S134: 15 -> 16 (G11 with the new attacks)
	end)
end)

-- HUD R02 grupa: the party rows' extra fields and the diff the refresh sends.
describe("PartyState", function()
	it("lists at most six effects, harmful first, then the soonest end", function()
		local list = {
			{ kind = "statBuff", expiresAt = 105.2 },
			{ kind = "poison", expiresAt = 120 },
			{ kind = "shield", expiresAt = 110, value = 300 },
			{ kind = "slow", expiresAt = 103 },
			{ kind = "hot", expiresAt = 108 },
			{ kind = "statBuff", expiresAt = 109.5 },
			{ kind = "gone", expiresAt = 99 },
			{ kind = "invuln", expiresAt = 130 },
			{ kind = "camouflage", expiresAt = 140 },
			{ kind = "nextShot", expiresAt = 150 },
		}
		local fx = PartyState.effects(list, 100)
		expect(#fx).toBe(6)
		expect(fx[1].k).toBe("slow")
		expect(fx[1].b).toBe(true)
		expect(fx[2].k).toBe("poison")
		expect(fx[3].k).toBe("hot")
		expect(fx[3].b).toBeNil()
		expect(fx[4].k).toBe("statBuff")
		expect(fx[4].t).toBe(110) -- the latest end of the kind, whole seconds up
		for _, entry in fx do
			expect(entry.k ~= "shield" and entry.k ~= "gone").toBe(true)
		end
		expect(#PartyState.effects(list, 100, 2)).toBe(2)
	end)

	it("keeps the harmful list equal to StatusEffectService DEBUFFS", function()
		local fs = require("@lune/fs")
		local source = fs.readFile("src/server/Services/StatusEffectService.luau")
		local body = string.match(source, "local DEBUFFS = (%b{})")
		assert(body, "DEBUFFS table")
		local server: { [string]: boolean } = {}
		for kind in string.gmatch(body, "([%w_]+) = true") do
			server[kind] = true
		end
		for kind in server do
			expect(PartyState.HARMFUL[kind]).toBe(true)
		end
		for kind in PartyState.HARMFUL do
			expect(server[kind]).toBe(true)
		end
	end)

	it("adds what heals over time still give, and the strongest shield", function()
		local list = {
			{ kind = "hot", expiresAt = 105, nextTick = 101, tickAmount = 20 }, -- ticks at 101..104
			{ kind = "hot", expiresAt = 103, nextTick = 102, tickAmount = 10.5 }, -- 102
			{ kind = "hot", expiresAt = 99, nextTick = 98, tickAmount = 50 }, -- over
			{ kind = "shield", expiresAt = 110, value = 120.7 },
			{ kind = "shield", expiresAt = 110, value = 80 },
		}
		expect(PartyState.hotLeft(list, 100, 1)).toBe(90)
		expect(PartyState.strongest(list, "shield", 100)).toBe(120)
		expect(PartyState.strongest(list, "shield", 111)).toBe(0)
	end)

	local function party(hp: number, extra: { [string]: any }?): any
		local a = { id = 1, name = "A", hp = 100, maxHp = 100 }
		local b = { id = 2, name = "B", hp = hp, maxHp = 100 }
		for key, value in extra or {} do
			b[key] = value
		end
		return { leader = 1, members = { a, b } }
	end

	it("sends only changed fields, the whole branch on a new roster", function()
		expect(#PartyState.diff(nil, nil)).toBe(0)
		local first = PartyState.diff(nil, party(50))
		expect(#first).toBe(1)
		expect(#first[1].path).toBe(0)
		expect(#PartyState.diff(party(50), party(50))).toBe(0)
		local hit = PartyState.diff(party(50), party(40))
		expect(#hit).toBe(1)
		expect(hit[1].path[1]).toBe("members")
		expect(hit[1].path[2]).toBe(2)
		expect(hit[1].path[3]).toBe("hp")
		expect(hit[1].value).toBe(40)
		-- a field that appears, changes inside or goes
		local fx = { { k = "poison", t = 120, b = true } }
		local appear = PartyState.diff(party(50), party(50, { effects = fx }))
		expect(#appear).toBe(1)
		expect(appear[1].path[3]).toBe("effects")
		expect(#PartyState.diff(party(50, { effects = fx }), party(50, { effects = PartyState.copy(fx) }))).toBe(0)
		local gone = PartyState.diff(party(50, { shield = 30 }), party(50))
		expect(#gone).toBe(1)
		expect(gone[1].path[3]).toBe("shield")
		expect(gone[1].value).toBeNil()
		-- a new leader or roster: the whole branch
		local promoted = party(50)
		promoted.leader = 2
		expect(#PartyState.diff(party(50), promoted)[1].path).toBe(0)
		local swapped = party(50)
		swapped.members[2].id = 3
		expect(#PartyState.diff(party(50), swapped)[1].path).toBe(0)
		local left = PartyState.diff(party(50), nil)
		expect(#left).toBe(1)
		expect(left[1].value).toBeNil()
		-- luck on its own path
		local lucky = party(50)
		lucky.luck = { extra = 1 }
		local luck = PartyState.diff(party(50), lucky)
		expect(#luck).toBe(1)
		expect(luck[1].path[1]).toBe("luck")
	end)

	it("copies deeply", function()
		local value = party(50, { effects = { { k = "slow", t = 1 } } })
		local copy = PartyState.copy(value)
		copy.members[2].effects[1].t = 9
		expect(value.members[2].effects[1].t).toBe(1)
	end)

	it("reads life, low health and the countdown", function()
		expect(PartyState.percent(0, 100)).toBe(0)
		expect(PartyState.percent(0.2, 100)).toBe(1)
		expect(PartyState.percent(99.8, 100)).toBe(99)
		expect(PartyState.percent(100, 100)).toBe(100)
		expect(PartyState.percent(31, 0)).toBe(0)
		expect(PartyState.low(30, 100)).toBe(true)
		expect(PartyState.low(35, 100)).toBe(false)
		expect(PartyState.low(0, 100)).toBe(false)
		expect(PartyState.low(10, 100, true)).toBe(false)
		expect(PartyState.respawnLeft(114, 100)).toBe(14)
		expect(PartyState.respawnLeft(100, 100)).toBeNil()
		expect(PartyState.respawnLeft(nil, 100)).toBeNil()
		expect(PartyState.clock(14)).toBe("0:14")
		expect(PartyState.clock(75)).toBe("1:15")
	end)

	it("orders the others, places them and points at them", function()
		local p = { leader = 1, members = { { id = 1 }, { id = 2, map = "a", x = 0, z = 0 }, { id = 3, map = "b" } } }
		local others = PartyState.others(p, 1)
		expect(#others).toBe(2)
		expect(PartyState.nth(p, 1, 2).id).toBe(3)
		expect(PartyState.nth(p, 1, 3)).toBeNil()
		expect(#PartyState.others(nil, 1)).toBe(0)
		expect(PartyState.place(p.members[2], "a", 10, 10)).toBe("near")
		expect(PartyState.place(p.members[2], "a", 100, 0)).toBe("far")
		expect(PartyState.place(p.members[3], "a", 0, 0)).toBe("map")
		expect(PartyState.place(p.members[2], "a", nil, nil)).toBe("near")
		expect(PartyState.distance(p.members[2], 30, 40)).toBe(50)
		-- facing north (-Z): east is right (90), south behind (180)
		expect(math.floor(PartyState.bearing(10, 0, 0, -1) + 0.5)).toBe(90)
		expect(math.floor(PartyState.bearing(0, 10, 0, -1) + 0.5)).toBe(180)
		expect(math.floor(PartyState.bearing(0, -10, 0, -1) + 0.5) % 360).toBe(0)
		-- facing east: north is on the left (270)
		expect(math.floor(PartyState.bearing(0, -10, 1, 0) + 0.5)).toBe(270)
	end)

	it("reads the ready check", function()
		local check = { members = { { id = 1, answer = true }, { id = 2, answer = false }, { id = 3 } } }
		expect(PartyState.readyOf(check, 1)).toBe(true)
		expect(PartyState.readyOf(check, 2)).toBe(false)
		expect(PartyState.readyOf(check, 3)).toBe("waiting")
		expect(PartyState.readyOf(check, 4)).toBeNil()
		expect(PartyState.readyOf(nil, 1)).toBeNil()
	end)
end)
