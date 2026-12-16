--!strict
local Guild = require("../src/shared/Logic/Guild")
local GuildSkills = require("../src/shared/Data/GuildSkills")
local Potions = require("../src/shared/Logic/Potions")
local ShopPrice = require("../src/shared/Logic/ShopPrice")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local T = require("./Test")

local function member(userId: number, name: string): Guild.Member
	return {
		userId = userId,
		charId = `c{userId}`,
		name = name,
		class = "Warrior",
		level = 30,
		rank = "member",
		joinedAt = 0,
		contributed = 0,
	}
end

local LEADER = Guild.memberKey(1, "c1")
local OFFICER = Guild.memberKey(2, "c2")
local MEMBER = Guild.memberKey(3, "c3")

local function sample(): Guild.GuildData
	local g = Guild.create({ id = "g1", name = "Order", tag = "ORD", founder = member(1, "Lead"), now = 100 })
	assert(Guild.join(g, member(2, "Off"), 200))
	assert(Guild.join(g, member(3, "Mem"), 300))
	assert(Guild.setRank(g, LEADER, OFFICER, "officer"))
	return g
end

T.describe("Guild permissions", function()
	T.it("ranks have the right actions", function()
		T.expect(Guild.can("leader", "disband")).toBe(true)
		T.expect(Guild.can("officer", "invite")).toBe(true)
		T.expect(Guild.can("officer", "upgrade")).toBe(true)
		T.expect(Guild.can("officer", "promote")).toBe(false)
		T.expect(Guild.can("officer", "disband")).toBe(false)
		T.expect(Guild.can("member", "invite")).toBe(false)
		T.expect(Guild.can("member", "deposit")).toBe(true)
		T.expect(Guild.can(nil, "deposit")).toBe(false)
	end)
end)

T.describe("Guild names and tags", function()
	T.it("validates names", function()
		T.expect((Guild.validateName("Zakon Świtu"))).toBe(true)
		T.expect((Guild.validateName("Ab"))).toBe(false)
		T.expect((Guild.validateName(string.rep("a", 21)))).toBe(false)
		T.expect((Guild.validateName(" Lead"))).toBe(false)
		T.expect((Guild.validateName("Two  spaces"))).toBe(false)
		T.expect((Guild.validateName("Bad_Name"))).toBe(false)
		T.expect((Guild.validateName("123"))).toBe(false)
	end)

	T.it("validates tags", function()
		T.expect((Guild.validateTag("ORD"))).toBe(true)
		T.expect((Guild.validateTag("A1"))).toBe(true)
		T.expect((Guild.validateTag("ord"))).toBe(false)
		T.expect((Guild.validateTag("A"))).toBe(false)
		T.expect((Guild.validateTag("ABCDE"))).toBe(false)
	end)

	T.it("uniqueness keys ignore case", function()
		T.expect(Guild.nameKey("Zakon ŚWITU")).toBe(Guild.nameKey("zakon świtu"))
		T.expect(Guild.tagKey("ord")).toBe(Guild.tagKey("ORD"))
	end)
end)

T.describe("Guild skills", function()
	T.it("five skills with five increasing costs and localization", function()
		T.expect(#GuildSkills.list).toBe(5)
		for _, def in GuildSkills.list do
			T.expect(#def.costs).toBe(GuildSkills.MAX_LEVEL)
			for i = 2, #def.costs do
				T.expect(def.costs[i] > def.costs[i - 1]).toBe(true)
			end
			for _, lang in { en, pl } do
				T.expect(lang[def.nameKey] ~= nil and lang[def.descKey] ~= nil).toBe(true)
			end
		end
	end)

	T.it("member limit goes from 20 to 45", function()
		T.expect(Guild.memberLimit({})).toBe(20)
		T.expect(Guild.memberLimit({ expansion = 5 })).toBe(45)
		T.expect(Guild.memberLimit({ expansion = 9 })).toBe(45)
	end)

	T.it("bonuses follow DESIGN §19", function()
		T.expect(Guild.bonuses({ wisdom = 5, fortune = 2, healer = 1, luck = 3, expansion = 4 })).toEqual({
			expBonus = 10,
			goldBonus = 6,
			potionHeal = 2,
			dropBonus = 3,
		})
	end)

	T.it("levels 6-10 add the higher step (2026-12-15, audyt-spolecznosc P4)", function()
		T.expect(Guild.skillEffect("wisdom", 5)).toBe(10)
		T.expect(Guild.skillEffect("wisdom", 6)).toBe(13)
		T.expect(Guild.skillEffect("wisdom", 10)).toBe(25)
		T.expect(Guild.skillEffect("fortune", 10)).toBe(35)
		T.expect(Guild.skillEffect("luck", 7)).toBe(9)
		T.expect(Guild.skillEffect("luck", 10)).toBe(15)
		T.expect(Guild.skillEffect("healer", 10)).toBe(20)
		T.expect(Guild.skillEffect("expansion", 10)).toBe(25)
		T.expect(Guild.skillEffect("wisdom", 99)).toBe(25)
	end)

	T.it("Healer's Grace raises potion healing (2026-12-15, audyt-spolecznosc P7)", function()
		T.expect(Potions.restored(200, 0)).toBe(200)
		T.expect(Potions.restored(200, Guild.skillEffect("healer", 10))).toBe(240)
		T.expect(Potions.restored(75, 2)).toBe(77)
		T.expect(Potions.restored(100, nil)).toBe(100)
	end)

	T.it("upgrade spends the treasury and needs permission", function()
		local g = sample()
		T.expect({ Guild.upgrade(g, OFFICER, "wisdom") }).toEqual({ false, "guild.error.treasury" })
		g.treasury = 1e7
		T.expect({ Guild.upgrade(g, MEMBER, "wisdom") }).toEqual({ false, "guild.error.permission" })
		T.expect((Guild.upgrade(g, OFFICER, "wisdom"))).toBe(true)
		T.expect(g.skills.wisdom).toBe(1)
		T.expect(g.treasury).toBe(1e7 - (GuildSkills.get("wisdom") :: any).costs[1])
		-- S159g: level 2 of a skill waits for guild level 2
		T.expect({ Guild.upgrade(g, LEADER, "wisdom") }).toEqual({ false, "guild.error.guildLevel" })
		g.exp = 1e9
		g.treasury = 1e9
		for _ = 2, GuildSkills.MAX_LEVEL do
			assert(Guild.upgrade(g, LEADER, "wisdom"))
		end
		T.expect({ Guild.upgrade(g, LEADER, "wisdom") }).toEqual({ false, "guild.error.maxLevel" })
		-- 2026-12-10: expansion stops at level 5 (45 members)
		for _ = 1, 5 do
			assert(Guild.upgrade(g, LEADER, "expansion"))
		end
		T.expect({ Guild.upgrade(g, LEADER, "expansion") }).toEqual({ false, "guild.error.maxLevel" })
		T.expect(Guild.memberLimit(g.skills)).toBe(45)
	end)

	T.it("feasts (2026-12-10): paid from the treasury, one of a kind at a time, bonus until the end", function()
		local g = sample()
		local def = GuildSkills.feastById.hunters
		local cost = Guild.feastCost("hunters", Guild.memberCount(g)) :: number
		T.expect(cost).toBe(def.cost + def.perMember * Guild.memberCount(g))
		T.expect({ Guild.feast(g, OFFICER, "hunters", 1000) }).toEqual({ false, "guild.error.guildLevel" })
		g.exp = 1e9
		T.expect({ Guild.feast(g, OFFICER, "hunters", 1000) }).toEqual({ false, "guild.error.treasury" })
		g.treasury = cost
		T.expect({ Guild.feast(g, MEMBER, "hunters", 1000) }).toEqual({ false, "guild.error.permission" })
		T.expect((Guild.feast(g, OFFICER, "hunters", 1000))).toBe(true)
		T.expect(g.treasury).toBe(0)
		T.expect(Guild.feastBonuses(g, 1001)).toEqual({ expBonus = def.value })
		g.treasury = 1e9
		T.expect({ Guild.feast(g, OFFICER, "hunters", 2000) }).toEqual({ false, "guild.error.feastRunning" })
		local ends = 1000 + Guild.feastMinutes("hunters", Guild.level(g)) * 60
		T.expect(Guild.feastLeft(g, "hunters", ends - 60)).toBe(60)
		T.expect(Guild.feastBonuses(g, ends)).toEqual({})
		T.expect((Guild.feast(g, OFFICER, "hunters", ends))).toBe(true)
	end)
end)

T.describe("Guild feasts (2026-12-15, audyt-spolecznosc P3/P5)", function()
	T.it("cost counts members seen in the last 7 days, at least 3", function()
		local g = sample()
		local day = 86400
		for i = 4, 12 do
			assert(Guild.join(g, member(i, `M{i}`), 0))
		end
		local now = 30 * day
		T.expect(Guild.activeCount(g, now)).toBe(0) -- nobody seen since joining (joinedAt 0..300)
		g.members[LEADER].lastSeen = now - 6 * day
		g.members[OFFICER].lastSeen = now - 8 * day
		g.members[Guild.memberKey(5, "c5")].lastSeen = now
		T.expect(Guild.activeCount(g, now)).toBe(2)
		local def = GuildSkills.feastById.merchants
		T.expect(Guild.feastCost("merchants", 2)).toBe(def.cost + def.perMember * 3)
		T.expect(Guild.feastCost("merchants", 10)).toBe(def.cost + def.perMember * 10)
		g.exp = 1e9
		g.treasury = 1e9
		T.expect((Guild.feast(g, OFFICER, "merchants", now))).toBe(true)
		T.expect(g.treasury).toBe(1e9 - (def.cost + def.perMember * 3))
	end)

	T.it("lastSeen falls back to joinedAt and is written at most every 10 min", function()
		local g = sample()
		T.expect(Guild.lastSeen(g.members[MEMBER])).toBe(300)
		T.expect((Guild.seen(g, MEMBER, 1000))).toBe(true)
		T.expect(Guild.lastSeen(g.members[MEMBER])).toBe(1000)
		T.expect({ Guild.seen(g, MEMBER, 1300) }).toEqual({ false, "unchanged" })
		T.expect((Guild.seen(g, MEMBER, 1600))).toBe(true)
		T.expect({ Guild.seen(g, "9:c9", 2000) }).toEqual({ false, "guild.error.notMember" })
	end)

	T.it("guild levels 11/13/17/19 lengthen feasts by 15 min each", function()
		local base = GuildSkills.feastById.hunters.hours * 60
		T.expect(Guild.feastMinutes("hunters", 10)).toBe(base)
		T.expect(Guild.feastMinutes("hunters", 11)).toBe(base + 15)
		T.expect(Guild.feastMinutes("hunters", 18)).toBe(base + 45)
		T.expect(Guild.feastMinutes("hunters", 20)).toBe(base + 60)
		T.expect(Guild.feastMinutes("nope", 20)).toBe(0)
	end)
end)

T.describe("Guild membership", function()
	T.it("join respects the member limit", function()
		local g = sample()
		for i = 4, 20 do
			assert(Guild.join(g, member(i, `M{i}`), 0))
		end
		T.expect(Guild.memberCount(g)).toBe(20)
		T.expect({ Guild.join(g, member(99, "Late"), 0) }).toEqual({ false, "guild.error.full" })
		T.expect({ Guild.join(g, member(5, "Again"), 0) }).toEqual({ false, "guild.error.alreadyMember" })
	end)

	T.it("leader cannot leave without handing over", function()
		local g = sample()
		T.expect({ Guild.leave(g, LEADER) }).toEqual({ false, "guild.error.leaderLeave" })
		T.expect((Guild.leave(g, MEMBER))).toBe(true)
		T.expect(g.members[MEMBER]).toBe(nil)
	end)

	T.it("kicking needs a higher rank", function()
		local g = sample()
		T.expect({ Guild.kick(g, MEMBER, OFFICER) }).toEqual({ false, "guild.error.permission" })
		T.expect({ Guild.kick(g, OFFICER, LEADER) }).toEqual({ false, "guild.error.rank" })
		T.expect((Guild.kick(g, OFFICER, MEMBER))).toBe(true)
	end)

	T.it("transfer makes the old leader an officer", function()
		local g = sample()
		T.expect({ Guild.transfer(g, OFFICER, MEMBER) }).toEqual({ false, "guild.error.permission" })
		T.expect((Guild.transfer(g, LEADER, MEMBER))).toBe(true)
		T.expect(g.leaderCharId).toBe(MEMBER)
		T.expect(g.members[LEADER].rank).toBe("officer")
		T.expect(g.members[MEMBER].rank).toBe("leader")
	end)

	T.it("forceRemove promotes the best successor or reports empty", function()
		local g = sample()
		T.expect((Guild.forceRemove(g, LEADER))).toBe(true)
		T.expect(g.leaderCharId).toBe(OFFICER)
		local solo = Guild.create({ id = "g2", name = "Solo", tag = "SO", founder = member(7, "Solo"), now = 0 })
		T.expect({ Guild.forceRemove(solo, Guild.memberKey(7, "c7")) }).toEqual({ true, "empty" })
	end)

	T.it("deposit tracks contributions and rejects bad amounts", function()
		local g = sample()
		T.expect((Guild.deposit(g, MEMBER, 500))).toBe(true)
		T.expect(g.treasury).toBe(500)
		T.expect(g.members[MEMBER].contributed).toBe(500)
		T.expect({ Guild.deposit(g, MEMBER, 0) }).toEqual({ false, "guild.error.amount" })
		T.expect({ Guild.deposit(g, MEMBER, 1.5) }).toEqual({ false, "guild.error.amount" })
	end)

	T.it("disbanded guilds reject every change", function()
		local g = sample()
		T.expect({ Guild.disband(g, OFFICER) }).toEqual({ false, "guild.error.permission" })
		T.expect((Guild.disband(g, LEADER))).toBe(true)
		T.expect({ Guild.deposit(g, MEMBER, 5) }).toEqual({ false, "guild.error.gone" })
		T.expect({ Guild.join(g, member(9, "X"), 0) }).toEqual({ false, "guild.error.gone" })
	end)

	T.it("a guild with items in the vault is not disbanded (admin force still is)", function()
		local g = sample()
		g.vault = { ["1"] = { id = "x", uid = "u1", n = 1 } }
		T.expect({ Guild.disband(g, LEADER) }).toEqual({ false, "guild.error.vaultNotEmpty" })
		T.expect(g.disbanded).toBeFalsy()
		g.vault = {}
		T.expect((Guild.disband(g, LEADER))).toBe(true)
		local h = sample()
		h.vault = { ["1"] = { id = "x", uid = "u1", n = 1 } }
		T.expect((Guild.disband(h, LEADER, true))).toBe(true)
	end)

	T.it("every change bumps the version", function()
		local g = sample()
		local before = g.version
		assert(Guild.setMotd(g, OFFICER, "Hello"))
		assert(Guild.setSetting(g, LEADER, "guildPvpProtection", false))
		T.expect(g.version).toBe(before + 2)
		T.expect({ Guild.setSetting(g, OFFICER, "guildPvpProtection", true) })
			.toEqual({ false, "guild.error.permission" })
		T.expect({ Guild.touchMember(g, MEMBER, "Mem", "Warrior", 30) }).toEqual({ false, "unchanged" })
	end)

	T.it("sorts members by rank, then level", function()
		local g = sample()
		g.members[MEMBER].level = 99
		T.expect(Guild.sortedKeys(g)).toEqual({ LEADER, OFFICER, MEMBER })
	end)
end)

T.describe("ShopPrice", function()
	T.it("discounts potions only", function()
		local potion = { item = "potion_hp_1" }
		local full = ShopPrice.unit(potion, 10, 0)
		T.expect(ShopPrice.unit(potion, 10, 20)).toBe(math.max(1, math.floor(full * 0.8 + 0.5)))
		local tool = { item = "pickaxe" }
		T.expect(ShopPrice.unit(tool, 10, 20)).toBe(ShopPrice.unit(tool, 10, 0))
		T.expect(ShopPrice.unit({ item = "scroll_oblivion", pricePerLevel = 500 }, 7, 20)).toBe(3500)
	end)
end)

-- powroty/rankingi 2026-12-15: the guilds' board counts the members' week points; the "Guild" filter of the week lists
-- the member accounts of the record GuildService writes.
T.describe("Guild week board (S125, powroty/rankingi)", function()
	local Leaderboard = require("../src/shared/Logic/Leaderboard")

	T.it("follows the record GuildService writes", function()
		local g = sample()
		assert(Guild.touchMember(g, MEMBER, "Mem", "Warrior", 45))
		local rows = Leaderboard.guildMemberRows(g.members, { ["3"] = 500, ["1"] = 200 }, 1)
		local got = {}
		for _, r in rows do
			table.insert(got, { r.n, r.l, r.s, r.mine or false })
		end
		T.expect(got).toEqual({ { "Mem", 45, 500, false }, { "Lead", 30, 200, true }, { "Off", 30, 0, false } })
		local members = {}
		for _, m in g.members do
			members[tostring(m.userId)] = true
		end
		local value = Leaderboard.mergeGuildWeek({ s = 0, m = {}, p = { ["9"] = 999 } }, 3, 500, {} :: any, members)
		T.expect((value :: any).p).toEqual({ ["3"] = 500 })
	end)
end)

T.describe("Guild recruitment and absent leader (2026-12-15, audyt-spolecznosc)", function()
	local function request(userId: number, level: number): Guild.Request
		return { userId = userId, charId = `c{userId}`, name = `R{userId}`, class = "Warrior", level = level, t = 0 }
	end

	T.it("asks respect the mode, the level and duplicates; answers need the invite right", function()
		local g = sample()
		T.expect(Guild.recruit(g).mode).toBe("ask")
		assert(Guild.setRecruit(g, OFFICER, "ask", 10, "Hi"))
		T.expect({ Guild.setRecruit(g, MEMBER, "open", 1, "") }).toEqual({ false, "guild.error.permission" })
		T.expect({ Guild.ask(g, request(10, 5), 1000) }).toEqual({ false, "guild.error.minLevel" })
		T.expect((Guild.ask(g, request(10, 12), 1000))).toBe(true)
		T.expect({ Guild.ask(g, request(10, 12), 1001) }).toEqual({ false, "guild.error.asked" })
		T.expect(#Guild.requestList(g, 1002)).toBe(1)
		local key = Guild.memberKey(10, "c10")
		T.expect({ Guild.answer(g, MEMBER, key, true, 1003) }).toEqual({ false, "guild.error.permission" })
		T.expect((Guild.answer(g, OFFICER, key, true, 1003))).toBe(true)
		T.expect(g.members[key].rank).toBe("member")
		T.expect(#Guild.requestList(g, 1004)).toBe(0)
		assert(Guild.setRecruit(g, LEADER, "closed", 1, ""))
		T.expect({ Guild.ask(g, request(11, 50), 1005) }).toEqual({ false, "guild.error.closed" })
	end)

	T.it("requests expire and a turned-down request is gone", function()
		local g = sample()
		assert(Guild.ask(g, request(10, 30), 0))
		T.expect(#Guild.requestList(g, 8 * 86400)).toBe(0)
		assert(Guild.ask(g, request(11, 30), 8 * 86400))
		local key = Guild.memberKey(11, "c11")
		assert(Guild.answer(g, LEADER, key, false, 8 * 86400))
		T.expect(g.members[key]).toBe(nil)
		T.expect({ Guild.answer(g, LEADER, key, true, 8 * 86400) }).toEqual({ false, "guild.error.requestGone" })
	end)

	T.it("the best active member takes over after 30 days of the leader's absence", function()
		local g = sample()
		local now = 40 * 86400
		g.members[LEADER].lastSeen = now - 29 * 86400
		g.members[OFFICER].lastSeen = now - 31 * 86400 -- away too
		g.members[MEMBER].lastSeen = now
		T.expect(Guild.claimCandidate(g, now)).toBe(nil)
		T.expect({ Guild.claim(g, MEMBER, now) }).toEqual({ false, "guild.error.claim" })
		g.members[LEADER].lastSeen = now - 30 * 86400
		T.expect(Guild.claimCandidate(g, now)).toBe(MEMBER)
		T.expect((Guild.claim(g, MEMBER, now))).toBe(true)
		T.expect(g.leaderCharId).toBe(MEMBER)
		T.expect(g.members[LEADER].rank).toBe("officer")
		local log = g.log :: { Guild.LogEntry }
		T.expect(log[#log].k).toBe("claim")
	end)

	T.it("last seen reads today, yesterday, days and the absence mark", function()
		T.expect({ Guild.seenText(1000, 1000 + 3600) }).toEqual({ "guild.seen.today", 0, false })
		T.expect({ Guild.seenText(0, 86400 + 5) }).toEqual({ "guild.seen.yesterday", 1, false })
		T.expect({ Guild.seenText(0, 30 * 86400) }).toEqual({ "guild.seen.days", 30, true })
	end)

	T.it("the hand-over is written in the log", function()
		local g = sample()
		assert(Guild.transfer(g, LEADER, OFFICER))
		local log = g.log :: { Guild.LogEntry }
		T.expect(log[#log].k).toBe("leader")
	end)
end)

return nil
