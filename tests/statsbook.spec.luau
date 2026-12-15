--!strict
-- Owner 2026-12-09 ("Do przebudowy jest mechanizm achievementów, na razie zakładamy że nic się nie dostaje, pokazywać
-- ma statystyki ogólne"): the achievements window as a book of statistics (Logic/StatsBook): the five tabs, the pages
-- built from the achievement counters and the character's PvP record, every label in both languages within its cap,
-- deaths and the players by class, the bestiary by map (Logic/Bestiary.places) and the pause.
-- powroty/bestiariusz 2026-12-15: the band of 4 large numbers on every page, the context lines, the records
-- (Logic/Records), the folded duels and classes with their summaries, the playtime, no character level.
local AccountSchema = require("../src/shared/Logic/AccountSchema")
local Achievements = require("../src/shared/Logic/Achievements")
local Bestiary = require("../src/shared/Logic/Bestiary")
local BestiaryData = require("../src/shared/Data/Bestiary")
local Bosses = require("../src/shared/Data/Bosses")
local Classes = require("../src/shared/Data/Classes")
local Config = require("../src/shared/Config")
local Records = require("../src/shared/Logic/Records")
local SectionFold = require("../src/shared/Logic/SectionFold")
local StatsBook = require("../src/shared/Logic/StatsBook")
local T = require("./Test")
local TextCaps = require("../src/shared/Logic/TextCaps")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")

local function fresh(): (any, any, Achievements.State)
	local account: any = AccountSchema.accountTemplate()
	local character: any = AccountSchema.characterTemplate()
	character.id = "c1"
	account.characters["1"] = character
	return account, character, Achievements.state(account, character)
end

-- The card `key` of the page of `tab` (nil when the page has none).
local function cardOf(tab: string, st: Achievements.State, character: any, key: string, now: number?): StatsBook.Card?
	local page = StatsBook.page(tab, st, character, { now = now or 0 })
	for _, card in page.hero do
		if card.key == key then
			return card
		end
	end
	for _, group in page.groups do
		for _, card in group.cards do
			if card.key == key then
				return card
			end
		end
	end
	return nil
end

-- Both languages have `key` and its text keeps the cap of `surface`.
local function text(key: string, surface: string, problems: { string })
	for lang, t in { pl = pl, en = en } :: { [string]: { [string]: string } } do
		local value = t[key]
		if value == nil then
			table.insert(problems, `{lang} {key}: missing`)
		else
			local ok, why = TextCaps.check(surface, value)
			if not ok then
				table.insert(problems, `{lang} {key} ({surface}): {why}`)
			end
		end
	end
end

T.describe("Statistics book (owner 2026-12-09)", function()
	T.it("five tabs in the owner's order, the bestiary chosen first; the bestiary has no page of numbers", function()
		local _, character, st = fresh()
		T.expect(StatsBook.TABS).toEqual({ "combat", "bestiary", "explore", "craft", "social" })
		T.expect(StatsBook.DEFAULT).toBe(StatsBook.BESTIARY)
		T.expect(#StatsBook.page(StatsBook.BESTIARY, st, character).groups).toBe(0)
		for _, tab in StatsBook.TABS do
			if tab ~= StatsBook.BESTIARY then
				T.expect({ tab, #StatsBook.page(tab, st, character).groups > 0 }).toEqual({ tab, true })
			end
		end
	end)

	T.it("every label is in both languages within its cap; no number shows twice", function()
		local _, character, st = fresh()
		local problems: { string } = {}
		local seen: { [string]: string } = {}
		for _, tab in StatsBook.TABS do
			text(`stats.tab.{tab}`, "tab", problems)
			local page = StatsBook.page(tab, st, character)
			if tab ~= StatsBook.BESTIARY and #page.hero ~= 4 then
				table.insert(problems, `{tab}: {#page.hero} large numbers`)
			end
			local all: { StatsBook.Card } = table.clone(page.hero)
			for _, group in page.groups do
				text(group.key, "sectionTitle", problems)
				if #group.cards == 0 then
					table.insert(problems, `{group.key}: no card`)
				end
				for _, card in group.cards do
					table.insert(all, card)
				end
			end
			do
				for _, card in all do
					text(card.key, "label", problems)
					if seen[card.key] then
						table.insert(problems, `{card.key} on {seen[card.key]} and {tab}`)
					end
					seen[card.key] = tab
				end
			end
		end
		text("stats.group.classes", "sectionTitle", problems)
		for _, key in { "stats.account", "stats.class", "stats.classKills", "stats.classDeaths" } do
			text(key, "label", problems)
		end
		for _, key in { "best.killed", "best.lockedLeft", "stats.empty", "ach.error.paused" } do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
		T.expect(problems).toEqual({})
	end)

	T.it("the numbers follow the counters: added, the largest, a set against its whole, the account's", function()
		local _, character, st = fresh()
		Achievements.applyAll(st, {
			{ counter = "kills", mode = "add", value = 5 },
			{ counter = "level", mode = "max", value = 12 },
			{ counter = "maps", mode = "set", value = 1, key = "meadows" },
			{ counter = "maps", mode = "set", value = 1, key = "duskwood" },
			{ counter = "bossKills", mode = "add", value = 2 },
		})
		local kills = cardOf("combat", st, character, "stats.kills") :: StatsBook.Card
		T.expect(kills.value).toBe(5)
		T.expect(kills.account).toBe(nil)
		-- owner (audit): the character's level is in the HUD, not here
		T.expect(cardOf("explore", st, character, "stats.level")).toBeNil()
		local maps = cardOf("explore", st, character, "stats.maps") :: StatsBook.Card
		T.expect(maps.value).toBe(2)
		T.expect(maps.max).toBe(Achievements.groupSize("world"))
		T.expect((maps.max :: number) > 2).toBe(true)
		local bosses = cardOf("combat", st, character, "stats.bossKills") :: StatsBook.Card
		T.expect(bosses.value).toBe(2)
		T.expect(bosses.account).toBe(true)
		T.expect((bosses.sub :: any).args).toEqual({ n = 0, max = #Bosses.list })
	end)

	T.it("deaths: every death counts (the event death); PvP from the record, by class in the classes' order", function()
		local _, character, st = fresh()
		Achievements.applyAll(st, Achievements.entriesFor("death", { source = "monster" }))
		Achievements.applyAll(st, Achievements.entriesFor("death", { source = "player" }))
		T.expect((cardOf("combat", st, character, "stats.deaths") :: StatsBook.Card).value).toBe(2)
		character.pvp = {
			kills = 3,
			deaths = 2,
			duelsWon = 1,
			duelsLost = 4,
			killsBy = { Mage = 2, Warrior = 1 },
			deathsBy = { Hunter = 2 },
		}
		T.expect((cardOf("combat", st, character, "stats.pvpKills") :: StatsBook.Card).value).toBe(3)
		T.expect((cardOf("combat", st, character, "stats.duelsLost") :: StatsBook.Card).value).toBe(4)
		local rows = StatsBook.page("combat", st, character).classes :: { StatsBook.ClassRow }
		T.expect(#rows).toBe(#Classes.order)
		for i, row in rows do
			T.expect(row.class).toBe(Classes.order[i])
			local kills = ({ Mage = 2, Warrior = 1 } :: { [string]: number })[row.class] or 0
			local deaths = ({ Hunter = 2 } :: { [string]: number })[row.class] or 0
			T.expect({ row.class, row.kills, row.deaths }).toEqual({ row.class, kills, deaths })
		end
		-- a broken record shows zeros
		character.pvp = { kills = -1, killsBy = "x" }
		T.expect((cardOf("combat", st, character, "stats.pvpKills") :: StatsBook.Card).value).toBe(0)
		for _, row in StatsBook.classes(character) do
			T.expect({ row.kills, row.deaths }).toEqual({ 0, 0 })
		end
		T.expect(#StatsBook.classes(nil)).toBe(#Classes.order)
	end)

	T.it("the context lines: 1 in N kills, today's kills, the playtime with the first day", function()
		local _, character, st = fresh()
		local now = 1800000000
		character.createdAt = now - 5 * 86400
		Achievements.applyAll(st, {
			{ counter = "kills", mode = "add", value = 260 },
			{ counter = "eliteKills", mode = "add", value = 10 },
			{ counter = "deaths", mode = "add", value = 4 },
		})
		local rec = Records.of(st.chr)
		Records.kill(rec, now, "normal", "wolf")
		Records.kill(rec, now, "elite2", "wolf")
		T.expect((cardOf("combat", st, character, "stats.eliteKills", now) :: any).sub)
			.toEqual({ key = "stats.sub.oneIn", args = { n = 26 } })
		T.expect((cardOf("combat", st, character, "stats.deaths", now) :: any).sub.args.n).toBe(65)
		T.expect((cardOf("combat", st, character, "stats.kills", now) :: any).sub)
			.toEqual({ key = "stats.sub.plusToday", args = { n = 2 } })
		T.expect((cardOf("combat", st, character, "stats.kills", now + 86400) :: any).sub).toBeNil()
		T.expect((cardOf("combat", st, character, "stats.elite2Kills", now) :: any).sub)
			.toEqual({ key = "stats.sub.last", keys = { name = "monster.wolf.elite2" } })
		local page = StatsBook.page("combat", st, character, { now = now, playtime = 3725 })
		T.expect({ page.hero[1].key, page.hero[1].value, page.hero[1].format })
			.toEqual({ "stats.playtime", 3725, "hours" })
		T.expect((page.hero[1].sub :: any).args.date).toBe(StatsBook.date(now - 5 * 86400))
		T.expect(StatsBook.date(0)).toBeNil()
		T.expect(StatsBook.date(86400 * 2)).toBe("3.1.1970")
	end)

	T.it(
		"records and deaths: the streak, the quickest fight, the strongest blow, who kills most, the last death",
		function()
			local _, character, st = fresh()
			local now = 1800000000
			local rec = Records.of(st.chr)
			for _ = 1, 5 do
				Records.kill(rec, now)
			end
			Records.death(rec, "meadows", now - 86400 * 3, "goblinShaman")
			Records.kill(rec, now)
			Records.death(rec, "duskwood", now - 86400, "goblinShaman")
			Records.death(rec, "duskwood", now - 86400, "wolf")
			Records.death(rec, "ashen", now - 3600, "pvp")
			Records.hit(rec, 1284, "frostpeak")
			Records.bossWin(rec, "grimrok", 134, 3)
			local function find(key: string): any
				return cardOf("combat", st, character, key, now)
			end
			T.expect({ find("stats.bestStreak").value, find("stats.bestStreak").sub.args.n }).toEqual({ 5, 0 })
			T.expect({ find("stats.fastest").value, find("stats.fastest").format }).toEqual({ 134, "clock" })
			T.expect(find("stats.fastest").sub).toEqual({
				key = "stats.sub.fastest",
				args = { n = 3 },
				keys = { boss = (Bosses.get("grimrok") :: any).nameKey },
			})
			T.expect({ find("stats.maxHit").value, find("stats.maxHit").sub.keys.map })
				.toEqual({ 1284, "map.frostpeak.name" })
			local top = find("stats.topKiller")
			T.expect({ top.name, top.value, top.format }).toEqual({ "monster.goblinShaman.normal", 2, "name" })
			local last = find("stats.lastDeath")
			T.expect({ last.name, last.sub.key }).toEqual({ "map.ashen.name", "stats.sub.today" })
			-- no records yet: dashes, no lines; a group of zeros is empty
			local _, character2, st2 = fresh()
			local page = StatsBook.page("combat", st2, character2, { now = now })
			for _, group in page.groups do
				if group.key == "stats.group.records" or group.key == "stats.group.deaths" then
					T.expect({ group.key, group.empty }).toEqual({ group.key, true })
				end
			end
		end
	)

	T.it("the duels and the players by class fold with their summary; their fold ids have defaults", function()
		local _, character, st = fresh()
		character.pvp = { kills = 3, duelsWon = 9, duelsLost = 6, killsBy = { Mage = 2 }, deathsBy = { Hunter = 5 } }
		local page = StatsBook.page("combat", st, character)
		local pvp: StatsBook.Group? = nil
		for _, group in page.groups do
			if group.key == "stats.group.pvp" then
				pvp = group
			end
		end
		T.expect(pvp and pvp.fold).toBe(StatsBook.FOLD_PVP)
		T.expect(pvp and pvp.summary).toEqual({ key = "stats.sum.duels", args = { won = 9, all = 15 } })
		T.expect(page.classesSummary).toEqual({ key = "stats.sum.classes", args = { kills = 2, deaths = 5 } })
		T.expect(SectionFold.known(StatsBook.FOLD_PVP)).toBe(true)
		T.expect(SectionFold.known(StatsBook.FOLD_CLASSES)).toBe(true)
		for _, region in BestiaryData.REGIONS do
			for _, place in Bestiary.places({}, region) do
				T.expect({ place.id, SectionFold.known(`best_{place.id}`) }).toEqual({ place.id, true })
			end
		end
		-- "a group" (UI-ZASADY §3), not "a full party"
		T.expect(string.find(pl["stats.fullParty"], "grupą", 1, true) ~= nil).toBe(true)
	end)

	T.it("the achievements are paused while the mechanism is rebuilt", function()
		T.expect(Config.Achievements.paused).toBe(true)
	end)
end)

T.describe("Bestiary by map (owner 2026-12-09)", function()
	T.it("every entry is on one map of its region in the world's order; the maps' names in both languages", function()
		local order = { open = 1, cave = 2, dungeon = 3 }
		for _, region in BestiaryData.REGIONS do
			local seen: { [string]: number } = {}
			local last = 0
			for _, place in Bestiary.places({}, region) do
				T.expect({ place.key, pl[place.key] ~= nil, en[place.key] ~= nil }).toEqual({ place.key, true, true })
				T.expect(order[place.place] > last).toBe(true)
				last = order[place.place]
				T.expect({ place.total, place.known }).toEqual({ #place.rows, 0 })
				for _, row in place.rows do
					seen[row.id] = (seen[row.id] or 0) + 1
					T.expect(Bestiary.placeKey(row.id)).toBe(place.key)
				end
			end
			for _, entry in BestiaryData.forRegion(region) do
				T.expect({ entry.id, seen[entry.id] }).toEqual({ entry.id, 1 })
				if entry.cave then
					T.expect(Bestiary.placeKey(entry.id)).toBe(`map.{region}_cave.name`)
				end
			end
			local dungeon = Bosses.forRegion(region)
			if dungeon then
				T.expect(Bestiary.placeKey(dungeon.id)).toBe(`map.dungeon_{region}.name`)
			end
		end
		for _, boss in Bosses.world do
			T.expect(Bestiary.placeKey(boss.id)).toBe(`map.{boss.region}.name`)
		end
		T.expect(Bestiary.placeKey("nobody")).toBe(nil)
	end)

	T.it("the first kill makes a creature known on its map, with its name and kills", function()
		local branch: any = { b = {}, bd = {} }
		local entry = BestiaryData.forRegion("meadows")[1]
		Bestiary.addKill(branch, entry.id, 3)
		local found: Bestiary.Row? = nil
		local known = 0
		for _, place in Bestiary.places(branch, "meadows") do
			known += place.known
			for _, row in place.rows do
				if row.id == entry.id then
					found = row
				end
			end
		end
		local row = found :: Bestiary.Row
		T.expect({ row.known, row.kills, row.nameKey }).toEqual({ true, 3, entry.nameKey })
		T.expect(known).toBe(1)
	end)
end)
