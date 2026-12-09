--!strict
-- Owner 2026-12-09 ("Do przebudowy jest mechanizm achievementów, na razie zakładamy że nic się nie dostaje, pokazywać
-- ma statystyki ogólne"): the achievements window as a book of statistics (Logic/StatsBook): the five tabs, the pages
-- built from the achievement counters and the character's PvP record, every label in both languages within its cap,
-- deaths and the players by class, the bestiary by map (Logic/Bestiary.places) and the pause.
local AccountSchema = require("../src/shared/Logic/AccountSchema")
local Achievements = require("../src/shared/Logic/Achievements")
local Bestiary = require("../src/shared/Logic/Bestiary")
local BestiaryData = require("../src/shared/Data/Bestiary")
local Bosses = require("../src/shared/Data/Bosses")
local Classes = require("../src/shared/Data/Classes")
local Config = require("../src/shared/Config")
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
local function cardOf(tab: string, st: Achievements.State, character: any, key: string): StatsBook.Card?
	for _, group in StatsBook.page(tab, st, character).groups do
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
			for _, group in page.groups do
				text(group.key, "sectionTitle", problems)
				if #group.cards == 0 then
					table.insert(problems, `{group.key}: no card`)
				end
				for _, card in group.cards do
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
		for _, key in { "best.killed", "best.lockedAt", "best.empty", "ach.error.paused" } do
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
		T.expect((cardOf("explore", st, character, "stats.level") :: StatsBook.Card).value).toBe(12)
		local maps = cardOf("explore", st, character, "stats.maps") :: StatsBook.Card
		T.expect(maps.value).toBe(2)
		T.expect(maps.max).toBe(Achievements.groupSize("world"))
		T.expect((maps.max :: number) > 2).toBe(true)
		local bosses = cardOf("combat", st, character, "stats.bossKills") :: StatsBook.Card
		T.expect(bosses.value).toBe(2)
		T.expect(bosses.account).toBe(true)
		T.expect((cardOf("combat", st, character, "stats.bosses") :: StatsBook.Card).max).toBe(#Bosses.list)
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
		T.expect((cardOf("combat", st, character, "stats.pvpDeaths") :: StatsBook.Card).value).toBe(2)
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
