--!strict
-- S155b: what a level up unlocks (pure). The levels come from the systems themselves, so the list never disagrees
-- with the game.
-- start-R02 (audit "start_systemy" P1/P4/P6, owner 2026-12-15): the full list, from the directions of level 10 to the
-- world boss's reward at 70, plus the warning one level before the free rank refunds end. A level up that crosses an
-- entry's level puts its "Nowe!" card in the queue (UnlockController: an icon, one line, "Pokaż" that opens its window
-- or the world map on its place) and its chip on the level-up card (UI/LevelUpCard); an entry with a `mark` lights
-- the "!" of that HUD view until its window is first opened (UI/MenuAttention, saved on the account). Fishing has no
-- level: its card comes once, with the first rod in the backpack (`item`). `Unlocks.nextReward` is the "next reward"
-- line under the EXP bar (the nearest level with an unlock or a level gift).

local Arena = require("../Data/Arena")
local Bosses = require("../Data/Bosses")
local Config = require("../Config")
local GuildSkills = require("../Data/GuildSkills")
local Paths = require("../Data/Paths")
local Progression = require("../Data/Progression")
local TutorialData = require("../Data/Tutorial")
local WorldBoss = require("./WorldBoss")

local Unlocks = {}

-- What "Pokaż" does: opens the window `window`, or the world map on the first dungeon or the world boss.
export type Show = "window" | "dungeon" | "worldboss"

export type Entry = {
	id: string,
	level: number, -- 0: not a level (fishing: `item`)
	icon: string, -- the glyph of its chip and card (R02b: a plain glyph, no colour emoji)
	art: string?, -- R02b: the hudicons picture (Logic/UiArt.hudIcon) drawn over the glyph on its chip once loaded
	window: string?, -- the window "Pokaż" opens (Show "window")
	show: Show?, -- nil: no "Pokaż"
	mark: string?, -- the HUD view whose "!" it lights until its window is opened
	warn: boolean, -- a warning, not something new (the end of the free rank refunds)
	item: string?, -- the item whose first copy in the backpack unlocks it (fishing)
	textKey: string, -- unlock.<id>: the card's line
	nameKey: string, -- unlock.<id>.name: its short name (the chip, the "next reward" line)
}

type Spec = {
	icon: string,
	art: string?,
	window: string?,
	show: Show?,
	mark: string?,
	warn: boolean?,
	item: string?,
}

local function entry(id: string, level: number, spec: Spec): Entry
	return table.freeze({
		id = id,
		level = level,
		icon = spec.icon,
		art = spec.art,
		window = spec.window,
		show = spec.show or (if spec.window then "window" :: Show else nil),
		mark = spec.mark,
		warn = spec.warn == true,
		item = spec.item,
		textKey = `unlock.{id}`,
		nameKey = `unlock.{id}.name`,
	})
end

-- The lowest entry level of a dungeon (the first boss of Data/Bosses.list) and that boss.
local function firstDungeon(): (number, any)
	local lowest, first = math.huge, nil
	for _, boss in Bosses.list do
		local at = boss.level - Bosses.ENTRY_GAP
		if at < lowest then
			lowest, first = at, boss
		end
	end
	return (if lowest == math.huge then 0 else lowest), first
end

local dungeonLevel, dungeonBoss = firstDungeon()

-- The first dungeon's boss (its region names the map card "Pokaż" opens); nil without dungeons.
Unlocks.FIRST_DUNGEON = dungeonBoss

-- The level the dungeon card recommends (audit "start_godzina" P6: "zalecany poz. 18, najlepiej w drużynie"): the
-- boss's level less this. Not a balance number: the dungeon opens at `dungeonLevel`, this is advice.
Unlocks.DUNGEON_ADVICE_GAP = 2

function Unlocks.dungeonAdvice(): number
	return if dungeonBoss then dungeonBoss.level - Unlocks.DUNGEON_ADVICE_GAP else dungeonLevel
end

-- The first level gift that holds a blessing (Data/Tutorial.GIFTS: an item "blessing_*" or a class blessing); 0
-- without one.
local function firstBlessing(): number
	local lowest = math.huge
	for _, gift in TutorialData.GIFTS do
		local has = gift.blessing ~= nil
		for _, item in gift.items do
			has = has or string.sub(item.id, 1, 9) == "blessing_"
		end
		if has then
			lowest = math.min(lowest, gift.level)
		end
	end
	return if lowest == math.huge then 0 else lowest
end

-- The level the directions open at (the trees' `layout.chooseLevel`; 2026-12-28: the card came at level 2, with the
-- first point, and its window said "from level 10").
local function pathsLevel(): number
	local lowest = math.huge
	for _, tree in Paths.trees do
		lowest = math.min(lowest, tree.layout.chooseLevel)
	end
	return if lowest == math.huge then Progression.pathPointsEvery else lowest
end

local function sorted(list: { Entry }): { Entry }
	-- start-R02 merge: the level gifts hold no blessing any more (3 milestones), so the blessing card only comes back
	-- with a gift that holds one
	local first = firstBlessing()
	if first > 0 then
		table.insert(list, entry("blessing", first, { icon = "☆", art = "glory", window = "inventory" }))
	end
	table.sort(list, function(a: Entry, b: Entry): boolean
		if a.level ~= b.level then
			return a.level < b.level
		end
		return a.id < b.id
	end)
	return list
end

Unlocks.LIST = table.freeze(sorted({
	entry("paths", pathsLevel(), { icon = "★", art = "star", window = "skills" }),
	entry("mail", Config.PlayerMail.minLevel, { icon = "≡", art = "mail", window = "mail", mark = "mail" }),
	entry("dungeon", dungeonLevel, { icon = "▼", art = "md_boss", show = "dungeon" }),
	entry("guild", Config.Onboarding.hud.guild, { icon = "▲", art = "guild", window = "guild", mark = "guild" }),
	entry("refund", Progression.freeRespecLevel - 1, { icon = "!", art = "st_warn", window = "skills", warn = true }),
	entry(
		"guildFound",
		GuildSkills.Rules.createLevel,
		{ icon = "▲", art = "guild", window = "guild", mark = "guild" }
	),
	entry("mounts", Config.Mount.minLevel, { icon = "»", art = "mount", window = "mounts", mark = "mounts" }),
	entry("arena", Arena.MIN_LEVEL, { icon = "×", art = "arena", window = "arena", mark = "arena" }),
	entry("worldboss", WorldBoss.minLevel(), { icon = "❖", art = "crown", show = "worldboss" }),
	entry("fishing", 0, { icon = "≈", art = "fishing", item = "fishing_rod" }),
} :: { Entry }))

local BY_ID: { [string]: Entry } = {}
for _, e in Unlocks.LIST do
	BY_ID[e.id] = e
end

function Unlocks.get(id: string): Entry?
	return BY_ID[id]
end

-- The level of an entry (0: none or not a level).
function Unlocks.levelOf(id: string): number
	local e = BY_ID[id]
	return if e then e.level else 0
end

-- The entries a level up from `from` to `to` unlocks (from < level <= to), in LIST order (by level).
function Unlocks.crossed(from: number, to: number): { Entry }
	local out: { Entry } = {}
	for _, e in Unlocks.LIST do
		if e.level > 0 and from < e.level and e.level <= to then
			table.insert(out, e)
		end
	end
	return out
end

-- The entry an item unlocks the first time it is in the backpack (fishing), or nil.
function Unlocks.byItem(itemId: string): Entry?
	for _, e in Unlocks.LIST do
		if e.item == itemId then
			return e
		end
	end
	return nil
end

-- Whether `id` is an entry that lights a HUD "!" (the setting's validator).
function Unlocks.isMarkable(id: any): boolean
	if type(id) ~= "string" then
		return false
	end
	for _, e in Unlocks.LIST do
		if e.mark == id then
			return true
		end
	end
	return false
end

export type Next = { level: number, ids: { string }, gift: boolean }

-- The "next reward" line (audit "start_wow" P5): the nearest level above `level` with an unlock (not a warning) or a
-- level gift (`giftLevels`, Data/Tutorial.GIFTS by default); nil when nothing lies ahead.
function Unlocks.nextReward(level: number, giftLevels: { number }?): Next?
	local best = math.huge
	for _, e in Unlocks.LIST do
		if e.level > level and not e.warn then
			best = math.min(best, e.level)
		end
	end
	local gifts: { number } = giftLevels or {}
	if giftLevels == nil then
		for _, gift in TutorialData.GIFTS do
			table.insert(gifts, gift.level)
		end
	end
	for _, at in gifts do
		if at > level then
			best = math.min(best, at)
		end
	end
	if best == math.huge then
		return nil
	end
	local ids: { string } = {}
	for _, e in Unlocks.LIST do
		if e.level == best and not e.warn then
			table.insert(ids, e.id)
		end
	end
	return { level = best, ids = ids, gift = table.find(gifts, best) ~= nil }
end

return Unlocks
