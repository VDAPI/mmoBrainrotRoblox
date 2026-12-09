--!strict
-- Owner 2026-12-09 ("the achievements mechanism is to be rebuilt; for now nothing is received, it shows general
-- statistics"): the statistics book, the achievements window rebuilt. Five tabs on the left (TABS): Walka, Bestiariusz,
-- Odkrywanie, Rzemiosło, Społeczność. The bestiary has its own view (UI AchievementsWindow/BestiaryTab over
-- Logic/Bestiary); the other four are pages of numbers built here from the achievement counters (Data/Achievements
-- COUNTERS, which keep counting while Config.Achievements.paused stops the rewards) and the character's PvP record
-- (character.pvp: kills, deaths, duels, and since 2026-12-09 killsBy / deathsBy per class of the other player).
-- Pure: the window shows what this returns, tests/statsbook.spec checks it.

local Achievements = require("./Achievements")
local Classes = require("../Data/Classes")

export type Card = {
	key: string, -- Locale key of the label (stats.<id>)
	value: number,
	max: number?, -- "x / max" (visited maps of all)
	account: boolean?, -- counted on the account (every character together)
}
export type Group = { key: string, cards: { Card } }
export type ClassRow = { class: string, kills: number, deaths: number }
export type Page = { groups: { Group }, classes: { ClassRow }? }

local StatsBook = {}

-- The tabs, top to bottom (owner's order: combat, bestiary, then exploring, crafting, social).
StatsBook.TABS = table.freeze({ "combat", "bestiary", "explore", "craft", "social" })
StatsBook.BESTIARY = "bestiary"
-- The tab the window opens on (the owner's sketch shows the bestiary chosen).
StatsBook.DEFAULT = "bestiary"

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

-- The page of a tab (the bestiary has none: an empty page).
function StatsBook.page(tab: string, st: Achievements.State, character: any): Page
	if tab == "combat" then
		return {
			groups = {
				{
					key = "stats.group.monsters",
					cards = {
						counter(st, "kills"),
						counter(st, "eliteKills"),
						counter(st, "elite2Kills"),
						counter(st, "bossKills"),
						counter(st, "bosses", "dungeonBosses"),
						counter(st, "worldBoss"),
						counter(st, "dodged"),
					},
				},
				{
					key = "stats.group.deaths",
					cards = { counter(st, "deaths"), record(character, "deaths", "pvpDeaths") },
				},
				{
					key = "stats.group.pvp",
					cards = {
						record(character, "kills", "pvpKills"),
						record(character, "duelsWon", "duelsWon"),
						record(character, "duelsLost", "duelsLost"),
						counter(st, "arenaWins"),
					},
				},
			},
			classes = StatsBook.classes(character),
		}
	elseif tab == "explore" then
		return {
			groups = {
				{
					key = "stats.group.world",
					cards = {
						counter(st, "maps", "world"),
						counter(st, "caves", "caves"),
						counter(st, "lairs", "lairs"),
					},
				},
				{
					key = "stats.group.quests",
					cards = { counter(st, "mainDone"), counter(st, "sideDone"), counter(st, "contracts") },
				},
				{ key = "stats.group.hero", cards = { counter(st, "level") } },
			},
		}
	elseif tab == "craft" then
		return {
			groups = {
				{
					key = "stats.group.smith",
					cards = {
						counter(st, "crafted"),
						counter(st, "upgraded7"),
						counter(st, "upgraded9"),
						counter(st, "dismantled"),
						counter(st, "rerolled"),
					},
				},
				{
					key = "stats.group.gather",
					cards = { counter(st, "gathered"), counter(st, "fish"), counter(st, "brewed") },
				},
			},
		}
	elseif tab == "social" then
		return {
			groups = {
				{
					key = "stats.group.people",
					cards = { counter(st, "friends"), counter(st, "trades"), counter(st, "mailSent") },
				},
				{
					key = "stats.group.together",
					cards = {
						counter(st, "fullParty"),
						counter(st, "invasions"),
						counter(st, "bloodMoon"),
						counter(st, "earnedCosmetics"),
					},
				},
			},
		}
	end
	return { groups = {} }
end

return StatsBook
