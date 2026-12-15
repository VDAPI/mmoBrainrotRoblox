--!strict
-- Owner 2026-12-09 ("the achievements mechanism is to be rebuilt; for now nothing is received, it shows general
-- statistics"): the statistics book, the achievements window rebuilt. Five tabs on the left (TABS): Walka, Bestiariusz,
-- Odkrywanie, Rzemiosło, Społeczność. The bestiary has its own view (UI AchievementsWindow/BestiaryTab over
-- Logic/Bestiary); the other four are pages of numbers built here from the achievement counters (Data/Achievements
-- COUNTERS, which keep counting while Config.Achievements.paused stops the rewards) and the character's PvP record
-- (character.pvp: kills, deaths, duels, and since 2026-12-09 killsBy / deathsBy per class of the other player).
-- Pure: the window shows what this returns, tests/statsbook.spec checks it.
-- powroty/bestiariusz 2026-12-15 (owner accepted the audit docs/zespol/powroty/audyt/ksiega, makieta2): every page
-- opens with a band of 4 large numbers (`hero`), every card may carry a context line under its number (`sub`: "1 in 26
-- kills", "+312 today"), the combat page has the Records (the longest kill streak without a death, the quickest
-- dungeon boss fight, the strongest blow; Logic/Records) and the deaths' history (the creature that kills most often,
-- the last death); the playtime shows, the character's level does not (the HUD has it), the duels and the players by
-- class are folded (`fold`, Data/Folds) with a summary in the heading. A group of zeros is `empty` (one line instead).

local Achievements = require("./Achievements")
local BestiaryData = require("../Data/Bestiary")
local Bosses = require("../Data/Bosses")
local Classes = require("../Data/Classes")
local Monsters = require("../Data/Monsters")
local Records = require("./Records")

-- A text with its arguments; `keys` are arguments that are Locale keys themselves (translated by the window).
export type Line = { key: string, args: { [string]: any }?, keys: { [string]: string }? }
export type Card = {
	key: string, -- Locale key of the label (stats.<id>)
	value: number,
	max: number?, -- "x / max" (visited maps of all)
	account: boolean?, -- counted on the account (every character together)
	-- how the value shows: "number" (default), "hours" (seconds as "41 h 12 min"), "clock" (seconds as "2:14"),
	-- "name" (the Locale key `name`; "—" without one)
	format: string?,
	name: string?,
	sub: Line?, -- the context line under the value
}
export type Group = {
	key: string,
	cards: { Card },
	fold: string?, -- a Data/Folds id: the group folds (its summary in the heading)
	summary: Line?,
	empty: boolean?, -- every number is zero: one line instead of the cards
}
export type ClassRow = { class: string, kills: number, deaths: number }
export type Page = { hero: { Card }, groups: { Group }, classes: { ClassRow }?, classesSummary: Line? }
-- What the page needs besides the save: the time now and the character's playtime (seconds, the client adds the time
-- since the save replicated it).
export type Extra = { now: number?, playtime: number? }

local StatsBook = {}

-- The tabs, top to bottom (owner's order: combat, bestiary, then exploring, crafting, social).
StatsBook.TABS = table.freeze({ "combat", "bestiary", "explore", "craft", "social" })
StatsBook.BESTIARY = "bestiary"
-- The tab the window opens on (the owner's sketch shows the bestiary chosen).
StatsBook.DEFAULT = "bestiary"
-- The fold ids of the folded groups (Data/Folds/World).
StatsBook.FOLD_PVP = "statsPvp"
StatsBook.FOLD_CLASSES = "statsClasses"

local DAY = 86400

local function number(value: any): number
	if type(value) ~= "number" or value ~= value or value < 0 or value == math.huge then
		return 0
	end
	return math.floor(value)
end

-- A counter's card (`max`: the size of a group, e.g. every travel map).
local function counter(st: Achievements.State, id: string, maxGroup: string?): Card
	return {
		key = `stats.{id}`,
		value = Achievements.counterValue(st, id),
		max = if maxGroup then Achievements.groupSize(maxGroup) else nil,
		account = Achievements.scopeOf(id) == "account" or nil,
	}
end

local function pvpOf(character: any): { [string]: any }
	local pvp = if type(character) == "table" then character.pvp else nil
	return if type(pvp) == "table" then pvp else {}
end

-- A card of the character's PvP record (character.pvp[field]).
local function record(character: any, field: string, key: string): Card
	return { key = `stats.{key}`, value = number(pvpOf(character)[field]) }
end

local function recOf(st: Achievements.State): any
	local rec = (st.chr :: any).rec
	return if type(rec) == "table" then rec else {}
end

-- "1 in N kills" (nil while either is zero).
local function oneIn(kills: number, n: number): Line?
	if kills <= 0 or n <= 0 then
		return nil
	end
	return { key = "stats.sub.oneIn", args = { n = math.max(1, math.floor(kills / n + 0.5)) } }
end

-- "today", "yesterday", "N days ago" of a moment.
local function ago(at: number, now: number): Line
	local days = math.max(0, math.floor(now / DAY) - math.floor(at / DAY))
	if days == 0 then
		return { key = "stats.sub.today" }
	elseif days == 1 then
		return { key = "stats.sub.yesterday" }
	end
	return { key = "stats.sub.daysAgo", args = { n = days } }
end

local function entryName(id: string?): string?
	if not id then
		return nil
	end
	local entry = BestiaryData.get(id)
	return if entry then entry.nameKey else nil
end

local function group(key: string, cards: { Card }, fold: string?, summary: Line?): Group
	local empty = true
	for _, card in cards do
		if card.value > 0 or card.name ~= nil then
			empty = false
		end
	end
	return { key = key, cards = cards, fold = fold, summary = summary, empty = empty or nil }
end

-- Kills and deaths against every class (Data/Classes order), from character.pvp.killsBy / deathsBy.
function StatsBook.classes(character: any): { ClassRow }
	local pvp = pvpOf(character)
	local killsBy = if type(pvp.killsBy) == "table" then pvp.killsBy else {}
	local deathsBy = if type(pvp.deathsBy) == "table" then pvp.deathsBy else {}
	local out: { ClassRow } = {}
	for _, id in Classes.order do
		table.insert(out, { class = id, kills = number(killsBy[id]), deaths = number(deathsBy[id]) })
	end
	return out
end

-- The date of a moment as "3.10.2026" (UTC; nil for none).
function StatsBook.date(at: number): string?
	if at <= 0 then
		return nil
	end
	local t = os.date("!*t", math.floor(at)) :: any
	return `{t.day}.{t.month}.{t.year}`
end

local function combat(st: Achievements.State, character: any, now: number, playtime: number): Page
	local rec = recOf(st)
	local kills = Achievements.counterValue(st, "kills")
	local created = if type(character) == "table" then number(character.createdAt) else 0
	local since = StatsBook.date(created)
	local hero: { Card } = {
		{
			key = "stats.playtime",
			value = playtime,
			format = "hours",
			sub = if since then { key = "stats.sub.since", args = { date = since } } else nil,
		},
		counter(st, "kills"),
		counter(st, "bossKills"),
		counter(st, "deaths"),
	}
	local today = Records.today(rec, now)
	hero[2].sub = if today > 0 then { key = "stats.sub.plusToday", args = { n = today } } else nil
	local bosses = Achievements.counterValue(st, "bosses")
	hero[3].sub = { key = "stats.sub.distinct", args = { n = bosses, max = #Bosses.list } }
	hero[4].sub = oneIn(kills, hero[4].value)

	local elites = counter(st, "eliteKills")
	elites.sub = oneIn(kills, elites.value)
	local elite2 = counter(st, "elite2Kills")
	local last = if type(rec.lastElite2) == "string" then Monsters.get(rec.lastElite2) else nil
	elite2.sub = if last then { key = "stats.sub.last", keys = { name = last.nameKeys.elite2 } } else nil

	local best = number(rec.best)
	local streak: Card = {
		key = "stats.bestStreak",
		value = best,
		sub = if best > 0 then { key = "stats.sub.streakNow", args = { n = number(rec.streak) } } else nil,
	}
	local bossId, seconds, party = Records.fastest(rec)
	local fastBoss = if bossId then Bosses.get(bossId) else nil
	local fast: Card = {
		key = "stats.fastest",
		value = seconds,
		format = "clock",
		sub = if fastBoss
			then { key = "stats.sub.fastest", args = { n = party }, keys = { boss = fastBoss.nameKey } }
			else nil,
	}
	local hit = number(rec.hit)
	local strongest: Card = {
		key = "stats.maxHit",
		value = hit,
		sub = if hit > 0 and type(rec.hitMap) == "string"
			then { key = "stats.sub.map", keys = { map = `map.{rec.hitMap}.name` } }
			else nil,
	}

	local killer, times = Records.topKiller(rec)
	local killerName = entryName(killer)
	local top: Card = {
		key = "stats.topKiller",
		value = times,
		format = "name",
		name = killerName,
		sub = if killerName then { key = "stats.sub.times", args = { n = times } } else nil,
	}
	local lastDeath = if type(rec.lastDeath) == "table" then rec.lastDeath else nil
	local deathMap = if lastDeath
			and type(lastDeath.map) == "string"
			and lastDeath.map ~= ""
		then `map.{lastDeath.map}.name`
		else nil
	local lastCard: Card = {
		key = "stats.lastDeath",
		value = if lastDeath then 1 else 0,
		format = "name",
		name = deathMap,
		sub = if lastDeath then ago(number(lastDeath.at), now) else nil,
	}

	local duels = {
		record(character, "kills", "pvpKills"),
		record(character, "duelsWon", "duelsWon"),
		record(character, "duelsLost", "duelsLost"),
		counter(st, "arenaWins"),
	}
	local won, lost = duels[2].value, duels[3].value
	local classes = StatsBook.classes(character)
	local beaten, killedMe = 0, 0
	for _, row in classes do
		beaten += row.kills
		killedMe += row.deaths
	end
	return {
		hero = hero,
		groups = {
			group("stats.group.monsters", { elites, elite2, counter(st, "worldBoss"), counter(st, "dodged") }),
			group("stats.group.records", { streak, fast, strongest }),
			group("stats.group.deaths", { top, lastCard }),
			group(
				"stats.group.pvp",
				duels,
				StatsBook.FOLD_PVP,
				{ key = "stats.sum.duels", args = { won = won, all = won + lost } }
			),
		},
		classes = classes,
		classesSummary = { key = "stats.sum.classes", args = { kills = beaten, deaths = killedMe } },
	}
end

-- The page of a tab (the bestiary has none: an empty page). `extra`: the time now and the playtime.
function StatsBook.page(tab: string, st: Achievements.State, character: any, extra: Extra?): Page
	local now = if extra and extra.now then extra.now else 0
	local playtime = if extra and extra.playtime
		then number(extra.playtime)
		else number(if type(character) == "table" then character.playtime else 0)
	if tab == "combat" then
		return combat(st, character, now, playtime)
	elseif tab == "explore" then
		return {
			hero = {
				counter(st, "maps", "world"),
				counter(st, "caves", "caves"),
				counter(st, "lairs", "lairs"),
				counter(st, "mainDone"),
			},
			groups = {
				group("stats.group.quests", { counter(st, "sideDone"), counter(st, "contracts") }),
			},
		}
	elseif tab == "craft" then
		return {
			hero = {
				counter(st, "crafted"),
				counter(st, "upgraded7"),
				counter(st, "gathered"),
				counter(st, "fish"),
			},
			groups = {
				group(
					"stats.group.smith",
					{ counter(st, "upgraded9"), counter(st, "dismantled"), counter(st, "rerolled") }
				),
				group("stats.group.alchemy", { counter(st, "brewed") }),
			},
		}
	elseif tab == "social" then
		return {
			hero = {
				counter(st, "friends"),
				counter(st, "trades"),
				counter(st, "mailSent"),
				counter(st, "earnedCosmetics"),
			},
			groups = {
				group(
					"stats.group.together",
					{ counter(st, "fullParty"), counter(st, "invasions"), counter(st, "bloodMoon") }
				),
			},
		}
	end
	return { hero = {}, groups = {} }
end

return StatsBook
