--!strict
-- Kronika Czynów (powroty/kronika 2026-12-15, replaces S151's achievements): the deeds' data, the account totals over
-- every character, the feats of a finished fight, the secrets, Glory and its milestones, the view model (closest
-- deeds, the HUD suggestion, folded series, hidden secrets) and the quiet catch-up of old progress.

local AccountSchema = require("../src/shared/Logic/AccountSchema")
local AchData = require("../src/shared/Data/Achievements")
local AchievementView = require("../src/shared/Logic/AchievementView")
local Achievements = require("../src/shared/Logic/Achievements")
local Bosses = require("../src/shared/Data/Bosses")
local Cosmetics = require("../src/shared/Data/Cosmetics")
local FightStats = require("../src/shared/Logic/FightStats")
local T = require("./Test")
local TitleData = require("../src/shared/Data/Titles")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function fresh(): (any, any, Achievements.State)
	local account: any = AccountSchema.accountTemplate()
	local character: any = AccountSchema.characterTemplate()
	character.id = "c1"
	account.characters["1"] = character
	return account, character, Achievements.state(account, character)
end

local function contains(list: { string }, id: string): boolean
	return table.find(list, id) ~= nil
end

local function event(st: Achievements.State, kind: string, data: { [string]: any }?): { string }
	local newly: { string } = {}
	for _, e in Achievements.entriesFor(kind, data) do
		for _, id in Achievements.apply(st, e.counter, e.mode, e.value, e.key, e.only).newly do
			table.insert(newly, id)
		end
	end
	return newly
end

-- A won fight of one participant (FightStats.deedView's shape).
local function fight(over: { [string]: any }): { [string]: any }
	local f: { [string]: any } = {
		kind = "boss",
		key = "meadows",
		outcome = "win",
		time = 400,
		party = 3,
		everyone = 3,
		partyDeaths = 1,
		deadOthers = 1,
		deaths = 0,
		taken = 500,
		dmg = 1000,
		dodged = 0,
		aimed = 0,
		share = 0.3,
		at = 1765800000, -- noon UTC
	}
	for k, v in over do
		f[k] = v
	end
	return f
end

-- S151 ids kept on purpose (they give the S151 rewards); any other S151 id must not come back with a new meaning.
local KEPT = {
	"slayer4",
	"elite3",
	"dodge3",
	"boss_grimrok",
	"boss_morvane",
	"boss_azgor",
	"boss_vaelgrath",
	"bossAll",
	"worldBoss1",
	"worldBoss3",
	"maps2",
	"lairs2",
	"upgrade9",
	"gather3",
	-- merged from main (2026-12-15): the series of days (powtarzalne) and the boss mastery feats (lochy)
	"streak7",
	"streak14",
	"streak30",
	"streak60",
	"feat_az_coolhead",
	"feat_vg_warm",
	"feat_vg_zero",
	"feat_vg_swift",
}
local OLD = {
	-- merge with powroty/bestiariusz: the region deeds are master_<region>; the old ids keep only their legacy titles
	"bestiary_meadows",
	"bestiary_duskwood",
	"bestiary_ashen",
	"bestiary_frostpeak",
	"slayer1",
	"slayer2",
	"slayer3",
	"slayer5",
	"elite1",
	"elite2",
	"elite2_1",
	"elite2_2",
	"elite2_3",
	"dodge1",
	"dodge2",
	"pvp1",
	"pvp2",
	"duel1",
	"duel2",
	"arena1",
	"arena2",
	"bossKills1",
	"bossKills2",
	"bossKills3",
	"worldBoss2",
	"fullParty1",
	"maps1",
	"caves1",
	"lairs1",
	"bloodMoon1",
	"bloodMoon2",
	"invasion1",
	"invasion2",
	"craft1",
	"craft2",
	"craft3",
	"upgrade7",
	"dismantle1",
	"dismantle2",
	"reroll1",
	"reroll2",
	"brew1",
	"brew2",
	"gather1",
	"gather2",
	"fish1",
	"fish2",
	"friends1",
	"friends2",
	"guild1",
	"trade1",
	"trade2",
	"mail1",
	"level10",
	"level25",
	"level50",
	"level75",
	"level100",
	"story1",
	"story2",
	"story3",
	"story4",
	"story5",
	"side1",
	"side2",
	"contract1",
	"contract2",
	"collector1",
	"collector2",
}

T.describe("Kronika data", function()
	T.it("every deed: known counter, category and rank, texts in both languages, a goal", function()
		for _, def in AchData.list do
			T.expect({ def.id, AchData.COUNTERS[def.counter] ~= nil }).toEqual({ def.id, true })
			T.expect({ def.id, table.find(AchData.CATEGORIES, def.cat) ~= nil }).toEqual({ def.id, true })
			T.expect({ def.id, AchData.RANKS[def.rank] == def.points }).toEqual({ def.id, true })
			for _, key in { `ach.{def.id}.name`, `ach.{def.id}.desc` } do
				T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
			end
			T.expect({ def.id, Achievements.goalOf(def) > 0 }).toEqual({ def.id, true })
		end
		for _, cat in AchData.CATEGORIES do
			T.expect({ cat, pl[`ach.cat.{cat}`] ~= nil, en[`ach.cat.{cat}`] ~= nil }).toEqual({ cat, true, true })
			T.expect({ cat, #AchData.forCategory(cat) > 0 }).toEqual({ cat, true })
		end
		for _, rank in AchData.RANK_ORDER do
			T.expect({ rank, pl[`ach.rank.{rank}`] ~= nil, en[`ach.rank.{rank}`] ~= nil }).toEqual({ rank, true, true })
		end
		local n = #AchData.list
		-- about 120 at powroty, + Pets A (2) and the Cauldron (4) merged from main
		T.expect(n >= 100 and n <= 140).toBe(true)
	end)

	T.it("about 110 deeds: thresholds, feats and secrets", function()
		local feats, secrets = 0, 0
		for _, def in AchData.list do
			if def.secret then
				secrets += 1
			elseif def.feat then
				feats += 1
			end
		end
		T.expect(feats >= 15).toBe(true)
		T.expect(secrets >= 10).toBe(true)
	end)

	T.it("every deed gives exactly one existing reward, every reward once", function()
		local seen: { [string]: string } = {}
		local function check(id: string, r: AchData.Reward)
			local key = if r.title then `t:{r.title}` else `c:{r.cosmetic}`
			T.expect({ id, seen[key] }).toEqual({ id, nil })
			seen[key] = id
			if r.title then
				local title = TitleData.get(r.title) :: any
				local def = AchData.get(id)
				-- merge with powroty/bestiariusz: a bestiary deed gives the bestiary's own title of the same region
				local own = title ~= nil and title.req.kind == "achievement" and title.req.id == id
				local bestiary = title ~= nil
					and title.req.kind == "bestiary"
					and def ~= nil
					and def.counter == "bestiaryRegions"
					and title.req.region == def.key
				T.expect({ id, own or bestiary }).toEqual({ id, true })
			else
				T.expect({ id, Cosmetics.get(r.cosmetic :: string) ~= nil }).toEqual({ id, true })
			end
		end
		for _, def in AchData.list do
			check(def.id, def.reward)
		end
		for _, m in AchData.GLORY do
			check(m.id, m.reward)
		end
	end)

	T.it("a series step follows a lower step of the same counter", function()
		for _, def in AchData.list do
			if def.after then
				local prev = AchData.get(def.after) :: any
				T.expect({ def.id, prev ~= nil and prev.counter == def.counter }).toEqual({ def.id, true })
				T.expect({ def.id, Achievements.goalOf(prev) < Achievements.goalOf(def) }).toEqual({ def.id, true })
			end
		end
	end)

	T.it("S151 ids come back only as the deeds that keep their rewards; no lower meaning for an old id", function()
		for _, id in KEPT do
			T.expect({ id, AchData.get(id) ~= nil }).toEqual({ id, true })
		end
		for _, id in OLD do
			T.expect({ id, AchData.get(id) }).toEqual({ id, nil })
		end
		-- the kept goals are never above S151's (who had it then meets it now)
		T.expect((AchData.get("slayer4") :: any).goal <= 50000).toBe(true)
		T.expect((AchData.get("elite3") :: any).goal <= 2500).toBe(true)
		T.expect((AchData.get("dodge3") :: any).goal <= 1000).toBe(true)
		T.expect((AchData.get("worldBoss3") :: any).goal <= 50).toBe(true)
		T.expect((AchData.get("gather3") :: any).goal <= 5000).toBe(true)
	end)

	T.it("Glory milestones every step, below the Glory there is, rewards without power", function()
		local last = 0
		for _, m in AchData.GLORY do
			T.expect(m.glory % AchData.GLORY_STEP).toBe(0)
			T.expect(m.glory > last).toBe(true)
			last = m.glory
		end
		T.expect(#AchData.GLORY >= 10).toBe(true)
		T.expect(last <= Achievements.gloryMax()).toBe(true)
	end)

	T.it("the swift and solo feats name dungeon bosses", function()
		for boss in AchData.FEATS.swift do
			T.expect({ boss, Bosses.byId[boss] ~= nil }).toEqual({ boss, true })
			T.expect({ boss, AchData.get(`swift_{boss}`) ~= nil }).toEqual({ boss, true })
		end
		for boss in AchData.FEATS.solo do
			T.expect({ boss, AchData.get(`solo_{boss}`) ~= nil }).toEqual({ boss, true })
		end
	end)
end)

T.describe("Kronika counting (the whole account)", function()
	T.it("a character counter counts on the character and in the account total", function()
		local _, character, st = fresh()
		local newly = event(st, "kill", {})
		T.expect(character.ach.c.kills).toBe(1)
		T.expect(st.acc.c.kills).toBe(1)
		T.expect(contains(newly, "kills_1")).toBe(true)
		-- an account counter only on the account
		event(st, "worldboss", {})
		T.expect(st.acc.c.worldBoss).toBe(1)
		T.expect(character.ach.c.worldBoss).toBeNil()
	end)

	T.it("a second character adds to the same total; the statistics stay per character", function()
		local account, _, st = fresh()
		for _ = 1, 600 do
			event(st, "kill", {})
		end
		local second: any = AccountSchema.characterTemplate()
		account.characters["2"] = second
		local st2 = Achievements.state(account, second)
		local newly: { string } = {}
		for _ = 1, 400 do
			for _, id in event(st2, "kill", {}) do
				table.insert(newly, id)
			end
		end
		T.expect(Achievements.counterValue(st2, "kills")).toBe(400)
		T.expect(Achievements.totalValue(st2, "kills")).toBe(1000)
		T.expect(contains(newly, "kills_1k")).toBe(true)
	end)

	T.it("level and story count the best character", function()
		local account, _, st = fresh()
		event(st, "level", { level = 30 })
		local second: any = AccountSchema.characterTemplate()
		account.characters["2"] = second
		local st2 = Achievements.state(account, second)
		event(st2, "level", { level = 12 })
		T.expect(Achievements.totalValue(st2, "level")).toBe(30)
		T.expect(Achievements.counterValue(st2, "level")).toBe(12)
	end)

	T.it("secrets: a fall into the void, the goldfin; every fish species is a set", function()
		local _, _, st = fresh()
		T.expect(contains(event(st, "death", { source = "world" }), "void")).toBe(true)
		T.expect(contains(event(st, "death", { source = "monster" }), "void")).toBe(false)
		T.expect(contains(event(st, "fish", { fishId = "fish_goldfin" }), "goldfin")).toBe(true)
		event(st, "fish", { fishId = "fish_goldfin" })
		T.expect(st.acc.c.fishKinds).toBe(1)
		T.expect(st.acc.c.fish).toBe(2)
		event(st, "fish", { fishId = "not_a_fish" })
		T.expect(st.acc.c.fishKinds).toBe(1)
	end)
end)

T.describe("Kronika feats", function()
	T.it("only a win proves anything", function()
		T.expect(Achievements.featsOf(fight({ outcome = "fail", partyDeaths = 0 }))).toEqual({})
		T.expect(Achievements.featsOf(fight({ outcome = "wipe" }))).toEqual({})
	end)

	T.it("a dungeon boss: no losses, against the clock, alone, at night", function()
		local feats = Achievements.featsOf(fight({ partyDeaths = 0, time = 120 }))
		T.expect(contains(feats, "flawless_grimrok")).toBe(true)
		T.expect(contains(feats, "swift_grimrok")).toBe(true)
		T.expect(contains(feats, "solo_grimrok")).toBe(false)
		T.expect(contains(Achievements.featsOf(fight({ everyone = 1, party = 1 })), "solo_grimrok")).toBe(true)
		-- 1:00 UTC in winter is 2:00 in Poland
		T.expect(Achievements.localHour(1765760400)).toBe(2)
		T.expect(contains(Achievements.featsOf(fight({ at = 1765760400 })), "night")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({})), "night")).toBe(false)
		-- another region's boss
		T.expect(contains(Achievements.featsOf(fight({ key = "ashen", partyDeaths = 0 })), "flawless_azgor")).toBe(true)
	end)

	T.it("a full party: the five without a death, the party's blade", function()
		local feats = Achievements.featsOf(fight({ party = 5, everyone = 5, partyDeaths = 0, share = 0.45 }))
		T.expect(contains(feats, "five_flawless")).toBe(true)
		T.expect(contains(feats, "carry")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({ party = 4, share = 0.9 })), "carry")).toBe(false)
	end)

	T.it("boss secrets: the dance, the phoenix, the last one standing, untouchable", function()
		T.expect(contains(Achievements.featsOf(fight({ aimed = 12, dodged = 12 })), "dance")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({ aimed = 12, dodged = 11 })), "dance")).toBe(false)
		T.expect(contains(Achievements.featsOf(fight({ deaths = 3 })), "phoenix")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({ party = 3, deadOthers = 2 })), "laststand")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({ party = 3, deadOthers = 1 })), "laststand")).toBe(false)
		T.expect(contains(Achievements.featsOf(fight({ taken = 0 })), "untouched")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({ taken = 0, dmg = 0 })), "untouched")).toBe(false)
	end)

	T.it("Elite II, the world boss and an invasion", function()
		local e2 = Achievements.featsOf(fight({ kind = "elite2", key = "e1", everyone = 1, time = 8 }))
		T.expect(contains(e2, "e2_solo") and contains(e2, "e2_swift") and contains(e2, "e2_flash")).toBe(true)
		local wb = Achievements.featsOf(fight({ kind = "worldboss", key = "wb", place = 1, of = 12 }))
		T.expect(contains(wb, "wb_top") and contains(wb, "wb_flawless")).toBe(true)
		T.expect(contains(Achievements.featsOf(fight({ kind = "worldboss", place = 1, of = 2 })), "wb_top")).toBe(false)
		local inv = Achievements.featsOf(fight({ kind = "invasion", key = "inv", partyDeaths = 0 }))
		T.expect(inv).toEqual({ "inv_flawless" })
	end)

	T.it("the fight event counts the wins without a death", function()
		local _, _, st = fresh()
		event(st, "fight", fight({ partyDeaths = 0 }))
		event(st, "fight", fight({ kind = "elite2", key = "x", deaths = 0 }))
		event(st, "fight", fight({ kind = "elite2", key = "x", deaths = 1 }))
		T.expect(st.acc.c.flawlessBoss).toBe(1)
		T.expect(st.acc.c.flawlessElite).toBe(1)
		T.expect(st.acc.s.feats.flawless_grimrok).toBe(true)
	end)

	T.it("FightStats.deedView reads the party, the deaths and the share from the meter", function()
		local f = FightStats.new("boss", "meadows", 0)
		for _, id in { 1, 2, 3 } do
			FightStats.join(f, id)
		end
		FightStats.add(f, 1, "dmg", 600)
		FightStats.add(f, 2, "dmg", 400)
		FightStats.death(f, 2, "B", 10)
		FightStats.death(f, 2, "B", 20)
		FightStats.finish(f, 150, "win")
		local view = FightStats.deedView(f, { 1, 2 }, 1, 1765800000)
		T.expect({ view.party, view.everyone, view.partyDeaths, view.deadOthers, view.deaths, view.time })
			.toEqual({ 2, 3, 2, 1, 0, 150 })
		T.expect(math.abs(view.share - 0.6) < 1e-9).toBe(true)
	end)
end)

T.describe("Kronika Glory", function()
	T.it("Glory sums the deeds done; milestones come due once", function()
		local _, _, st = fresh()
		T.expect(Achievements.glory(st)).toBe(0)
		local total = 0
		for _, def in AchData.list do
			if total >= AchData.GLORY_STEP then
				break
			end
			Achievements.markDone(st, def.id, 1)
			total += def.points
		end
		T.expect(Achievements.glory(st)).toBe(total)
		local due = Achievements.milestonesDue(st)
		T.expect(#due).toBe(1)
		T.expect(due[1].glory).toBe(AchData.GLORY_STEP)
		Achievements.markDone(st, due[1].id, 2)
		T.expect(#Achievements.milestonesDue(st)).toBe(0)
		T.expect((Achievements.nextMilestone(st) :: any).glory).toBe(AchData.GLORY_STEP * 2)
		-- a milestone is not a deed: Glory stays
		T.expect(Achievements.glory(st)).toBe(total)
	end)
end)

T.describe("Kronika view", function()
	T.it("the closest deeds: started, not done, never a secret, the highest share first", function()
		local _, _, st = fresh()
		for _ = 1, 40 do
			event(st, "fish", {})
		end
		for _ = 1, 30 do
			event(st, "gather", { n = 1 })
		end
		Achievements.markDone(st, "fish_25", 1)
		local near = AchievementView.nearest(st, 3)
		T.expect(near[1].id).toBe("gather_100")
		T.expect(contains({ near[1].id, near[2] and near[2].id or "" }, "fish_250")).toBe(true)
		for _, row in near do
			T.expect({ row.id, row.secret }).toEqual({ row.id, false })
		end
	end)

	T.it("the HUD suggests a counter deed from 90% only", function()
		local _, _, st = fresh()
		for _ = 1, 89 do
			event(st, "gather", { n = 1 })
		end
		T.expect(AchievementView.suggestion(st, 0.9)).toBeNil()
		event(st, "gather", { n = 1 })
		T.expect((AchievementView.suggestion(st, 0.9) :: any).id).toBe("gather_100")
	end)

	T.it("a series shows its current step; a secret not earned is hidden", function()
		local _, _, st = fresh()
		Achievements.markDone(st, "kills_1", 1)
		local rows = AchievementView.rows(st, "combat", "all")
		local ids: { string } = {}
		local hidden = 0
		for _, row in rows do
			table.insert(ids, row.id)
			if row.hidden then
				hidden += 1
				T.expect({ row.nameKey, row.descKey, #row.reward }).toEqual({ AchievementView.SECRET_NAME, nil, 0 })
			end
		end
		T.expect(contains(ids, "kills_1k")).toBe(true)
		T.expect(contains(ids, "kills_1")).toBe(false)
		T.expect(hidden > 0).toBe(true)
		local summary = AchievementView.summary(st)
		T.expect({ summary.done, summary.glory, summary.total }).toEqual({ 1, 10, #AchData.list })
	end)

	T.it("the next deed of a counter (the statistics book) and the profile's proudest", function()
		local _, _, st = fresh()
		T.expect((AchievementView.nextFor(st, "kills") :: any).id).toBe("kills_1")
		Achievements.markDone(st, "kills_1", 5)
		Achievements.markDone(st, "slayer4", 3)
		T.expect((AchievementView.nextFor(st, "kills") :: any).id).toBe("kills_1k")
		local show = AchievementView.showcase(st, 3)
		T.expect({ show[1].id, show[2].id }).toEqual({ "slayer4", "kills_1" })
		T.expect(AchievementView.recent(st, 1)[1].id).toBe("kills_1")
	end)
end)

T.describe("Kronika catch-up", function()
	T.it("the account totals over every character, applied twice change nothing", function()
		local account, character, st = fresh()
		character.ach.c.kills = 700
		character.level = 26
		local second: any = AccountSchema.characterTemplate()
		second.ach.c.kills = 500
		second.level = 40
		second.ach.s.maps = { meadows = true }
		account.characters["2"] = second
		local pending = Achievements.applyAll(st, Achievements.backfill(account, character))
		T.expect(st.acc.c.kills).toBe(1200)
		T.expect(st.acc.c.level).toBe(40)
		T.expect(character.ach.c.level).toBe(26)
		T.expect(st.acc.s.maps.meadows).toBe(true)
		T.expect((character.ach.s.maps or {}).meadows).toBeNil()
		T.expect(contains(pending, "kills_1k")).toBe(true)
		T.expect(contains(pending, "level_25")).toBe(true)
		for _, id in pending do
			Achievements.markDone(st, id, 1)
		end
		T.expect(Achievements.applyAll(st, Achievements.backfill(account, character))).toEqual({})
		T.expect(st.acc.c.kills).toBe(1200)
	end)

	T.it("the account template carries the deeds' branch; old fields stay unread", function()
		local account: any = AccountSchema.accountTemplate()
		T.expect(account.ach).toEqual({ c = {}, s = {}, done = {} })
		account.ach.paid = { slayer3 = true }
		account.ach.done.slayer3 = 5
		local st = Achievements.state(account, nil)
		T.expect(Achievements.glory(st)).toBe(0)
	end)
end)

T.describe("Merged from main (2026-12-15): the series of days and the boss mastery feats as Chronicle deeds", function()
	T.it("one deed per series milestone (Data/Quests/Daily.STREAK_MILESTONES), the old ids and titles", function()
		local Daily = require("../src/shared/Data/Quests/Daily")
		for _, days in Daily.STREAK_MILESTONES do
			local def = AchData.get(`streak{days}`) :: any
			T.expect({ days, def ~= nil and def.counter == "dayStreak" and def.goal == days }).toEqual({ days, true })
			T.expect({ days, pl[`ach.streak{days}.name`] ~= nil, en[`ach.streak{days}.name`] ~= nil })
				.toEqual({ days, true, true })
		end
		T.expect((AchData.get("streak7") :: any).reward.title).toBe("ach_steadfast")
		T.expect((AchData.get("streak60") :: any).reward.title).toBe("ach_unbroken")
		T.expect(Achievements.scopeOf("dayStreak")).toBe("account")
	end)

	T.it("the streak event and the catch-up from account.dayStreak earn the series deeds", function()
		local _, _, st = fresh()
		local newly = event(st, "streak", { best = 14 })
		T.expect({ contains(newly, "streak7"), contains(newly, "streak14"), contains(newly, "streak30") })
			.toEqual({ true, true, false })
		local account, character = fresh()
		account.dayStreak = { count = 3, best = 31 }
		local st2 = Achievements.state(account, character)
		local pending = Achievements.applyAll(st2, Achievements.backfill(account, character))
		T.expect({ contains(pending, "streak30"), contains(pending, "streak60") }).toEqual({ true, false })
	end)

	T.it("the boss mastery feats are feats of the Chronicle with their lochy titles", function()
		local BossFeats = require("../src/shared/Logic/BossFeats")
		local titles = {
			az_coolhead = "ach_coolhead",
			vg_warm = "ach_hearthkeeper",
			vg_zero = "ach_frostbreaker",
			vg_swift = "ach_dragonsbane",
		}
		for _, key in BossFeats.ids do
			local def = AchData.get(`feat_{key}`) :: any
			T.expect({ key, def ~= nil and def.feat == true and def.counter == "bossFeats" and def.key == key })
				.toEqual({ key, true })
			T.expect({ key, def and def.reward.title }).toEqual({ key, titles[key] })
		end
		local _, _, st = fresh()
		local newly = event(st, "boss", { bossId = "vaelgrath", party = 2, feats = { "vg_warm", "nope" } })
		T.expect({ contains(newly, "feat_vg_warm"), contains(newly, "feat_vg_zero") }).toEqual({ true, false })
	end)
end)
