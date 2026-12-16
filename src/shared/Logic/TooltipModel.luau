--!strict
-- Item tooltip content (S31, DESIGN §5, §23) as a pure list of lines, so every category can be tested in Lune.
-- `UI/Components/ItemTooltip` only draws the lines. S134g (owner 2026-10-15): every item gets the same header (name in
-- the rarity colour, the head line "Kind · Category · Level N · Classes" with the unmet part in red, the rarity and
-- upgrade in small type), then its main value, the statistics in small type in fixed groups, the trait, the skill
-- effects, the description and the value line ("Value: X gold") with the context price. Owner 2026-10-31 (replaces the
-- S134g second panel with the worn item): with ctx.compare the tooltip writes the change against what the equip takes
-- off right after each number it shows (green "(+2)", red "(-2)", grey "(=)"), and every base stat or line only the worn
-- item has comes as a red "lost" row ("-5 Siły") in its group; "Replaces: <name>" and the two-hander note stay.
--
-- ctx (every field optional):
--   lang: string           -- "pl" | "en" (default: Locale's current language)
--   level: number          -- character level (the level in the head line turns red when higher; nil = met)
--   class: string          -- character class id (classes in the head line; effects of another class say so)
--   equipped: ItemInstance -- the equipped item it would replace ("Replaces: <name>")
--   compare: {ItemInstance} -- 2026-10-31: what equipping it takes off (Logic/ItemCompare.replaced): the changes
--   shop: Shops.ShopDef    -- shop the item is offered in
--   shopEntry: Shops.Entry -- the offered entry: adds "Price: X gold" (ShopPrice.unit, the same as the row)
--   potionDiscount: number -- guild potion discount (derived stat), for the shop price
--   merchantOpen: boolean  -- a merchant window is open: backpack items add "Sells for: X gold"
--   hints: boolean         -- false hides the "double click: equip/use" hint (default: shown outside shops)
--   pathId: string         -- S68: the main path; S138: the leading direction (Logic/Paths.mainOf)
--   nodes: {[id]: number}  -- S68: character.path.nodes (owned nodes are marked in trait details)
--   mainHand: ItemInstance -- S68: equipped weapon (Full Draw details; an off-hand against a two-hander)
--   offhand: ItemInstance  -- S68: equipped off-hand (a two-handed candidate also replaces it)
--   input: "mouse"|"touch" -- S68: picks the details hint; nil = no hint (tests, admin dump)
--   detailsKey: string     -- S68: label of the details key on PC (Keybinds.label("item_details"))
--   view: "compact"|"more"|"full" -- 2026-10-21: "compact" = the short tooltip (TooltipModel.compactOf); nil = the full
--                          one; 2026-12-09: "more" = the compact one with what it lacks (Alt held, "More ›" on touch)
--
-- 2026-10-21 (owner: descriptions too long, the game unreadable): the item tooltip opens compact (name, head, rarity,
-- the main value in one line, at most COMPACT_STATS + 1 stat rows, the trait in one line, the skill effects by name in
-- one line (2026-10-31; what they do is in the full view), a price
-- only in a shop or at a merchant, the "Alt: details" / "More ›" line). Holding the details key (PC) or "More ›"
-- (touch) shows the full tooltip below; the compact one only leaves lines out, every one stays in the full view.
-- Owner 2026-11-10 ("bardzo dużo napisów, zbyt szczegółowe opisy"; UI plan, tooltip content): every line of the
-- compact view is at most COMPACT_LINE characters and the view at most COMPACT_MAX_OTHER lines besides its statistics.
-- A longer line carries `short`, the text the compact view shows (an effect's `<key>.short`, the head without the
-- item's kind, a material's uses cut to the names that fit); the full view keeps the whole line.
-- Owner 2026-12-09 ("show all the stats"; "Alt shows nothing new, it even confuses"): the compact view shows every
-- statistic and effect row with its change, never "+N more"; Alt / "More ›" shows the "more" view (TooltipModel.compactOf
-- with `more`): the compact lines and, in place, only what they lack (ranges, the DPS's make-up, what the trait and the
-- effects do, the full view's own lines). No details panels any more; no hint where the more view adds nothing.
--
-- HUD R02 dymki (owner 2026-12-15, R01/PYTANIA P5, P14): `Model.verdict` ("better" / "worse" / "same") is the plaque
-- on the tooltip's top edge: ItemScore.isUpgrade against the item of the slot, the same call as the "Better item" card
-- (LootComfortController), so the two never disagree (TooltipModel.verdict). The change column is the rows' own
-- (`delta` + `deltaTone`, przedmioty/opisy 2026-12-15) in the navy tooltip's colours (UiPalette.itemTip.delta); the HUD
-- R02 draft of a separate { text "▲12", tone } field gave way to it in the HUD R02 merge.
--
-- Line fields: `text` (may hold rich text), `role` (what the line is, for tests and the admin dump), `tone`
-- (colour role), `hex` (explicit colour, overrides tone), `size`, `font`; bonus rows have `kind = "bonus"`,
-- `quality` 0..1, `tier` (Data/Bonuses) and `legendary` / `mythic` from it. S62: weapons and off-hands get a "Trait"
-- section (name + line, Data/ItemTraits colour), only for live traits. S134g roles: `head`, `rarity`,
-- `gap` (a thin space between stat groups), `fxTitle` / `fx` / `fxClass` (skill effects), `replaces`, `compareNote`;
-- 2026-10-31: `lost` (a stat or line of the worn item this one lacks, among the statistics).
-- Owner 2026-12-15: every number is a `kind = "row"` line (`label`, `value`, `delta`, `deltaTone`; roles `stat`, `bonus`,
-- `lost`, the weapon's `speed` / `dps`, the more view's `after`), one row per stat; `compareWith` names what the changes
-- are against. The full view's rows keep a `detail` reference for `TooltipModel.details` (the admin dump and the wiki).

local Binding = require("./Binding")
local Blessings = require("../Data/Blessings")
local Experiments = require("../Data/Experiments")
local Bonuses = require("../Data/Bonuses")
local Classes = require("../Data/Classes")
local Combat = require("../Data/Combat")
local Damage = require("./Damage")
local Config = require("../Config")
local Crafting = require("../Data/Crafting")
local Elements = require("../Data/Elements")
local Families = require("../Data/Families")
local Format = require("../Util/Format")
local GatherNodes = require("../Data/GatherNodes")
local ItemName = require("./ItemName")
local BuffCategories = require("../Data/BuffCategories")
local ItemRoll = require("./ItemRoll")
local ItemCompare = require("./ItemCompare")
local ItemScore = require("./ItemScore")
local ItemEffects = require("./ItemEffects")
local ItemTraits = require("../Data/ItemTraits")
local ItemValue = require("./ItemValue")
local ItemWeights = require("../Data/ItemWeights")
local Items = require("../Data/Items")
local Locale = require("../Util/Locale")
local Luck = require("../Data/Luck")
local PathData = require("../Data/Paths")
local Potions = require("./Potions")
local Quests = require("../Data/Quests")
local Rarities = require("../Data/Rarities")
local Recipes = require("../Data/Recipes")
local Reroll = require("./Reroll")
local ShopPrice = require("./ShopPrice")
local Shops = require("../Data/Shops")
local SkillData = require("../Data/Skills")
local StatCalc = require("./StatCalc")
local StatGroups = require("./StatGroups")
local StonePlaces = require("./StonePlaces")
local TeleportStone = require("./TeleportStone")
local Stats = require("../Data/Stats")
local Traits = require("./Traits")
local Transmog = require("./Transmog")
local Types = require("../Types")
local UiPalette = require("../Data/UiPalette")
local Upgrade = require("./Upgrade")

type ItemInstance = Types.ItemInstance
type ItemDef = Items.ItemDef

export type Tone = "dark" | "muted" | "good" | "bad" | "rarity" | "bonus" | "legendary" | "trait"
export type Tier = "regular" | "legendary" | "mythic"

-- S68: what a row's details panel describes (a bonus line of this item, or the item's trait).
-- S134g: or a skill effect of the item (Data/ItemEffects id).
export type DetailRef =
	{ kind: "bonus", id: string, v: number, quality: number?, rerolled: boolean? }
	| { kind: "trait", id: string }
	| { kind: "effect", id: string }
export type DetailRow = { role: string, text: string, tone: Tone? }
export type Details = { title: string, tier: Tier | "trait", rows: { DetailRow } }
export type TraitNode = { path: string, node: string, nodeId: string, owned: boolean }

export type Line = {
	kind: "text" | "bonus" | "row",
	role: string,
	text: string,
	tone: Tone,
	hex: string?,
	size: ("large" | "body" | "small")?,
	font: ("heading" | "bold" | "medium")?,
	quality: number?,
	legendary: boolean?,
	mythic: boolean?, -- line from the mythic pool (FIX 2026-10-09)
	tier: Tier?, -- Bonuses tier of a bonus row (S62)
	detail: DetailRef?, -- S68: rows that open a details panel
	rerolled: boolean?, -- S134j: the item's locked reroll line (ItemTooltip adds TooltipModel.REROLL_MARK)
	main: boolean?, -- 2026-10-21: the main value (damage, magic damage, armour), not a grouped statistic
	short: string?, -- owner 2026-11-10: the compact view's text of a line over COMPACT_LINE (the full view keeps `text`)
	split: string?, -- owner 2026-12-09: a base row joined with rolled lines: its split, shown by the "more" view
	-- owner 2026-12-15, kind "row": the three columns of a statistic ("Życie" · "112 +1,4%" · "(−15 · −0,9%)")
	label: string?,
	value: string?,
	delta: string?, -- rich text; nil without a comparison
	deltaTone: DeltaTone?,
	lost: boolean?, -- only the worn items have it: the name struck through, the value "—"
	statKey: string?, -- the row's key (StatGroups.readKey)
	refs: { DetailRef }?, -- the rolled lines summed in the row
	hooks: { string }?, -- its hook lines (the more view writes what each does)
	column: "after"?, -- rows measured as their own columns (the "After equipping" box)
}

export type Ctx = {
	lang: string?,
	level: number?,
	class: string?,
	equipped: ItemInstance?,
	compare: { ItemInstance }?,
	shop: Shops.ShopDef?,
	shopEntry: Shops.Entry?,
	potionDiscount: number?,
	merchantOpen: boolean?,
	hints: boolean?,
	pathId: string?,
	nodes: { [string]: number }?,
	mainHand: ItemInstance?,
	offhand: ItemInstance?,
	input: ("mouse" | "touch")?,
	detailsKey: string?,
	view: ("compact" | "more" | "full")?,
	now: number?, -- owner 2026-11-01: server time (os.time seconds) for the rest of an everlasting stone
	derived: Derived?, -- owner 2026-12-15: the character's numbers for "After equipping" (the more view)
	score: ItemScore.Context?, -- HUD R02 dymki: the verdict's score context (ItemScore.contextFor; default: class, level, pathId)
}

-- What StatCalc needs to recompute the character (the client's State "derived": the summed modifiers and the weapon,
-- with the character's level and allocated stats).
export type Derived = {
	level: number,
	stats: Types.Stats,
	mods: { flat: { [string]: number }?, pct: { [string]: number }? },
	weapon: StatCalc.Weapon?,
}

-- HUD R02 dymki: the plaque on the tooltip's top edge (TooltipModel.verdict).
export type Verdict = "better" | "worse" | "same"

export type Model = { lines: { Line }, verdict: Verdict? }

local TooltipModel = {}

-- S134j: the mark of the locked reroll line (tooltip row, the smith's Transmute tab, the admin dump).
TooltipModel.REROLL_MARK = "⇄"

-- S68 (STATY 11): the order of the line tiers (S134g: rows sort by STAT_GROUPS; the tier styles legacy lines).
TooltipModel.TIER_ORDER = table.freeze({ regular = 1, legendary = 2, mythic = 3 })

-- Formatting ----------------------------------------------------------------------------------------------

local ALIASES: { [string]: string } = StatGroups.ALIASES

-- Decimal number in the language's style ("1,20" in Polish, "1.20" in English).
local function decimal(value: number, places: number, lang: string): string
	local text = string.format(`%.{places}f`, value)
	return if lang == "pl" then (string.gsub(text, "%.", ",")) else text
end
TooltipModel.decimal = decimal

-- Owner 2026-11-10: the most characters of a compact line (TextCaps tooltipCompact), as the player reads it.
TooltipModel.COMPACT_LINE = 60

-- The characters of a line as shown: rich text tags left out.
function TooltipModel.visible(text: string): number
	local plain = string.gsub(text, "<[^>]+>", "")
	return utf8.len(plain) or #plain
end

local function statName(lang: string, key: string): string
	local id = ItemRoll.baseKey(key)
	return Locale.T(`stat.{ALIASES[id] or id}`, nil, lang)
end

local function formatStat(key: string, value: number, lang: string): string
	local id, isPct = ItemRoll.baseKey(key)
	if isPct then
		return decimal(value, if value % 1 == 0 then 0 else 1, lang) .. "%"
	end
	local def = Stats.get(ALIASES[id] or id)
	local places = if def then def.decimals else (if value % 1 == 0 then 0 else 1)
	local text = if places == 0 then Format.number(value) else decimal(value, places, lang)
	return if def and def.format == "pct" then text .. "%" else text
end

local function bonusText(lang: string, id: string, value: number): string
	local def = Bonuses.get(id)
	local places = if def then def.decimals else 0
	local v = if places == 0 then tostring(math.floor(value + 0.5)) else decimal(value, places, lang)
	return Locale.T(`bonus.{id}`, { v = v }, lang)
end

-- S134j: the text of a line (the smith's Transmute tab draws the same rows as the tooltip).
function TooltipModel.bonusText(lang: string, id: string, value: number): string
	return bonusText(lang, id, value)
end

-- S134j: a line (or a pool marker "@vsFamily": its variants' text) with a value range ("+3–7 Siły").
function TooltipModel.rangeText(lang: string, id: string, low: number, high: number): string
	local marker = Bonuses.isParam(id)
	local def = Bonuses.get(if marker then Bonuses.variants(id)[1] or id else id)
	local places = if def then def.decimals else 0
	local function f(value: number): string
		return if places == 0 then tostring(math.floor(value + 0.5)) else decimal(value, places, lang)
	end
	local key = if marker then `bonusParam.{string.sub(id, 2)}` else `bonus.{id}`
	return Locale.T(key, { v = Locale.T("smith.reroll.range", { min = f(low), max = f(high) }, lang) }, lang)
end

-- Trait numbers: whole when within 0.05 of an integer, else one decimal (language style).
local function traitNumber(value: number, lang: string): string
	local whole = math.floor(value + 0.5)
	if math.abs(value - whole) < 0.05 then
		return tostring(whole)
	end
	return decimal(value, 1, lang)
end

-- Placeholders of a trait line: {v} = grown value (value x power), every params field unchanged, language style.
function TooltipModel.traitArgs(traitId: string, power: number, lang: string): { [string]: string }
	local def = ItemTraits.get(traitId)
	local args: { [string]: string } = {}
	if not def then
		return args
	end
	local params: { [string]: number } = def.params or {}
	for key, value in params do
		args[key] = traitNumber(value, lang)
	end
	local grown = def.value * power
	-- S65: a grown chance shows at most the on-hit chance cap (Elemental Spark, Harrying, Concussion).
	args.v = traitNumber(if def.chanceCap then math.min(grown, Combat.onHitChanceCap) else grown, lang)
	-- S63: fixed numbers of an on-hit trait (Data/ItemTraits onHit), styled like {v}.
	local onHit = def.onHit
	if onHit then
		args.s = traitNumber(onHit.duration, lang)
		if onHit.chance then
			args.chance = traitNumber(onHit.chance, lang)
		end
		if onHit.slow then
			args.slow = traitNumber(onHit.slow, lang)
		end
		if onHit.effect == "armorBreak" then
			args.max = traitNumber(Traits.armorBreakCap(grown, onHit.maxStacks or 1), lang)
			args.pvpStacks = traitNumber(Combat.pvp.armorBreakStacks, lang)
		end
		-- S68: the rest of the on-hit numbers for the details texts (trait.<id>.info / .pvp).
		if onHit.maxStacks then
			args.stacks = traitNumber(onHit.maxStacks, lang)
		end
		if onHit.attackSlow then
			args.attackSlow = traitNumber(onHit.attackSlow, lang)
		end
		if onHit.healCut then
			args.healCut = traitNumber(onHit.healCut, lang)
		end
		if onHit.gap then
			args.gap = traitNumber(onHit.gap, lang)
		end
	end
	-- S68: fixed hooks (Frostbite of ice weapons), the grown value against players and the PvP control multiplier.
	local fixedHooks: { [string]: number } = def.fixedHooks or {}
	for key, value in fixedHooks do
		if args[key] == nil then
			args[key] = traitNumber(value, lang)
		end
	end
	args.pvpV = traitNumber(grown * def.pvp, lang)
	args.cc = traitNumber(Config.PvpCcMultiplier, lang)
	return args
end

function TooltipModel.traitLine(traitId: string, power: number, lang: string): string
	local def = ItemTraits.get(traitId)
	if not def then
		return ""
	end
	return Locale.T(def.lineKey, TooltipModel.traitArgs(traitId, power, lang), lang)
end

local function gold(n: number): string
	return Format.number(n)
end

-- Comparison (owner 2026-10-31) ------------------------------------------------------------------------------

-- Colours of the change next to a value (HUD R02 dymki: the navy tooltip's comparison roles, UiPalette.itemTip.delta,
-- drawn by ItemTooltip as they are).
TooltipModel.DELTA_HEX = table.freeze({
	good = UiPalette.itemTip.delta.better,
	bad = UiPalette.itemTip.delta.worse,
	same = UiPalette.itemTip.delta.same,
})

-- 2026-10-31 (Studio check): an item of another class than the viewer's (ctx.class) is compared with nothing: no
-- changes, no "Replaces", no two-hander note. A too high level is red in the head line and still compared.
local function classFits(d: ItemDef, c: Ctx): boolean
	return c.class == nil or d.classes == nil or table.find(d.classes, c.class) ~= nil
end

-- What the tooltip compares with (ctx.compare summed, Logic/ItemCompare); nil without a comparison, for items that are
-- neither equipment nor a backpack, of another class, and for an item compared with itself.
local function wornOf(item: ItemInstance, d: ItemDef, c: Ctx): ItemCompare.Worn?
	local list = c.compare
	if not list or #list == 0 or (d.category ~= "equipment" and d.category ~= "backpack") or not classFits(d, c) then
		return nil
	end
	for _, other in list do
		if other.uid == item.uid then
			return nil
		end
	end
	return ItemCompare.worn(list)
end

-- " (+2)" green, " (-2)" red or " (=)" grey after a value (the backpack's capacity line); `write` writes the size of the
-- change the way the value is written (decimals, "%"). A change too small to show is "=".
local function changeText(value: number, worn: number, places: number, write: (number) -> string): string
	local change = ItemCompare.change(value, worn, places)
	local size = write(math.abs(change))
	if change == 0 or string.find(size, "[1-9]") == nil then
		return ` <font color="{TooltipModel.DELTA_HEX.same}">(=)</font>`
	end
	local hex = if change > 0 then TooltipModel.DELTA_HEX.good else TooltipModel.DELTA_HEX.bad
	return ` <font color="{hex}">({if change > 0 then "+" else "-"}{size})</font>`
end

local function wholeNumber(value: number): string
	return tostring(math.floor(value + 0.5))
end

-- Rows in columns (owner 2026-12-15) ---------------------------------------------------------------------------
-- Every number of an item reads as one row "Name · value · (change)": the name on the left, the value in a column
-- aligned right, the change in a column of its own (ItemTooltip measures both columns per tooltip). One row per stat:
-- the base stat, the rolled lines of any tier and the % part of the same stat join ("Życie 112 +1,4%"); a part with a
-- base number shows without a sign, a part made only of rolled lines with "+". What only the worn items have is a
-- lost row in its place: the name struck through, "—" for the value, the change red. A stat the worn items lack has
-- "new" in the change column instead of repeating its value.

TooltipModel.MINUS = "−"
TooltipModel.LOST_VALUE = "—"
TooltipModel.ARROW = "→"

export type DeltaTone = "good" | "bad" | "same" | "new" | "mixed"

-- A number written with `places` decimals in the language's style; whole numbers grouped ("1 234").
local function num(value: number, places: number, lang: string): string
	local scale = 10 ^ places
	local rounded = math.floor(value * scale + 0.5) / scale
	return if places == 0 then Format.number(rounded) else decimal(rounded, places, lang)
end

local function tint(hex: string, text: string): string
	return `<font color="{hex}">{text}</font>`
end

-- One part of a change (a row has a flat and a % part): the change and its size as the value writes it.
type DeltaPart = { change: number, size: string }

local function deltaPart(value: number, worn: number, places: number, suffix: string, lang: string): DeltaPart
	local change = ItemCompare.change(value, worn, places)
	return { change = change, size = num(math.abs(change), places, lang) .. suffix }
end

-- The change column of a row: "(+2)" green, "(−2)" red, "(=)" grey, "(+15 · −0,9%)" with each part in its colour, or
-- "new" (TooltipModel's text, ItemTooltip draws it as a badge).
local function deltaOf(parts: { DeltaPart }, new: boolean, lang: string): (string, DeltaTone)
	if new then
		return Locale.T("tooltip.delta.new", nil, lang), "new"
	end
	local shown: { DeltaPart } = {}
	local up, down = false, false
	for _, part in parts do
		if part.change ~= 0 and string.find(part.size, "[1-9]") ~= nil then
			table.insert(shown, part)
			up = up or part.change > 0
			down = down or part.change < 0
		end
	end
	local hex = TooltipModel.DELTA_HEX
	if #shown == 0 then
		return tint(hex.same, "(=)"), "same"
	end
	local function signed(part: DeltaPart): string
		return (if part.change > 0 then "+" else TooltipModel.MINUS) .. part.size
	end
	if not (up and down) then
		local texts: { string } = {}
		for _, part in shown do
			table.insert(texts, signed(part))
		end
		return tint(if up then hex.good else hex.bad, `({table.concat(texts, " · ")})`), if up then "good" else "bad"
	end
	local texts: { string } = {}
	for _, part in shown do
		table.insert(texts, tint(if part.change > 0 then hex.good else hex.bad, signed(part)))
	end
	return tint(hex.same, "(") .. table.concat(texts, tint(hex.same, " · ")) .. tint(hex.same, ")"), "mixed"
end

-- The short name of a row (`tipStat.<key>`: a StatCalc stat, a hook or a variant line), else the stat's long name.
local function rowName(key: string, lang: string): string
	local short = `tipStat.{key}`
	if Locale.has(short, lang) then
		return Locale.T(short, nil, lang)
	end
	return Locale.T(`stat.{key}`, nil, lang)
end
TooltipModel.rowName = rowName

-- A row line: `text` joins the three cells for tests and the admin dump; ItemTooltip draws `label`, `value`, `delta`.
local function rowLine(
	role: string,
	label: string,
	value: string,
	delta: string,
	tone: string?,
	extra: { [string]: any }?
): Line
	local entry: any = {
		kind = "row",
		role = role,
		text = if delta ~= "" then `{label} {value} {delta}` else `{label} {value}`,
		tone = "dark",
		size = "small",
		label = label,
		value = value,
		delta = if delta ~= "" then delta else nil,
		deltaTone = tone,
	}
	if extra then
		for k, v in extra do
			entry[k] = v
		end
	end
	return entry :: Line
end

-- Category ------------------------------------------------------------------------------------------------

-- Locale key of the item's category ("itemCat.<id>"): weapon kind, slot or consumable kind.
function TooltipModel.categoryKey(def: ItemDef): string
	if def.category == "equipment" then
		if def.slot == "weapon" then
			-- S134g (owner 2026-10-15): the grip is always said, ranged weapons too
			local weapon = def.weapon
			if weapon and weapon.ranged then
				return if weapon.twoHanded then "itemCat.weaponRanged2h" else "itemCat.weaponRanged1h"
			elseif weapon and weapon.twoHanded then
				return "itemCat.weapon2h"
			end
			return "itemCat.weapon1h"
		end
		return `itemCat.{def.slot or "equipment"}`
	elseif def.category == "consumable" then
		local kind = if def.use then def.use.kind else "potion"
		if kind == "blessing" or kind == "elixir" or kind == "fullElixir" or kind == "oil" then -- S122, ALCH-1
			return `itemCat.{kind}`
		end
		return "itemCat.potion"
	end
	return `itemCat.{def.category}`
end

-- S134g (F1): red of an unmet part of the head line (the ItemTooltip BAD colour).
TooltipModel.BAD_HEX = "#B8423A"

-- The kind of the item (Miecz, Kurta ...) and its category (Broń jednoręczna, Zbroja ...); the kind is left out when it
-- says the same as the category (Pierścień · Pierścień) and for everything but equipment.
function TooltipModel.kindParts(d: ItemDef, lang: string): { string }
	local parts: { string } = {}
	local category = Locale.T(TooltipModel.categoryKey(d), nil, lang)
	local baseKey = if d.category == "equipment" and d.type then `itemBase.{d.type}` else nil
	if baseKey and Locale.has(baseKey, lang) then
		local base = Locale.T(baseKey, nil, lang)
		if string.lower(base) ~= string.lower(category) then
			table.insert(parts, base)
		end
	end
	table.insert(parts, category)
	return parts
end

-- S134g (F1, owner 2026-10-15): the second line of every tooltip. Owner 2026-12-08 (POPRAWKI1 #10, #12, the tooltip
-- of his reference): "Type: Kind · Category" alone; the level and the classes the item needs moved to their own lines
-- at the bottom (TooltipModel.requirements), the level on every piece of gear, level 1 too.
function TooltipModel.headLine(_item: ItemInstance, d: ItemDef, _c: Ctx, lang: string, noKind: boolean?): string
	local parts = TooltipModel.kindParts(d, lang)
	if noKind and #parts > 1 then
		table.remove(parts, 1)
	end
	return Locale.T("tooltip.head.type", { kind = table.concat(parts, " · ") }, lang)
end

-- Owner 2026-12-08 (POPRAWKI1 #10: "some items do not say their level, let every item have it, even level 1"): the
-- requirement lines at the bottom of the tooltip, each red when the character does not meet it (`level` / `class` of
-- the context; nil = met): "Required class: …" for an item with classes, "Required level: N" for everything worn
-- (ItemRoll.requiredLevel) and every potion (Logic/Potions.requiredLevel). Returns (class line?, level line?).
function TooltipModel.requirements(item: ItemInstance, d: ItemDef, c: Ctx, lang: string): (string?, string?)
	local function red(text: string, met: boolean): string
		return if met then text else `<font color="{TooltipModel.BAD_HEX}">{text}</font>`
	end
	local classLine: string? = nil
	if d.classes and #d.classes > 0 then
		local names = {}
		for _, id in d.classes do
			local class = Classes.get(id)
			table.insert(names, if class then Locale.T(class.nameKey, nil, lang) else id)
		end
		local met = c.class == nil or table.find(d.classes, c.class) ~= nil
		classLine = red(Locale.T("tooltip.req.class", { classes = table.concat(names, ", ") }, lang), met)
	end
	local required: number? = nil
	if d.slot or d.category == "equipment" then
		required = ItemRoll.requiredLevel(item)
	elseif d.use and d.use.kind == "potion" then
		required = Potions.requiredLevel(d)
	end
	local levelLine: string? = nil
	if required then
		local met = c.level == nil or c.level >= required
		levelLine = red(Locale.T("tooltip.req.level", { level = required }, lang), met)
	end
	return classLine, levelLine
end

-- S134g (F1): the rarity in its colour ("Legendarny"; owner 2026-12-15: the upgrade only in the name).
function TooltipModel.rarityLine(item: ItemInstance, _d: ItemDef, lang: string): string
	local rarity = Rarities.get(item.rarity)
	-- owner 2026-12-15: the upgrade "+N" stands in the name only (it was here a second time)
	return `<font color="{rarity.textHex}"><b>{Locale.T(rarity.nameKey, nil, lang)}</b></font>`
end

-- Weapon damage per second: the higher of physical / magic damage times attacks per second.
function TooltipModel.dps(weapon: { dmg: number, mdmg: number, speed: number }): number
	return math.max(weapon.dmg, weapon.mdmg) * weapon.speed
end

-- Material usage (reverse index computed from the data) -----------------------------------------------------

type Usage = {
	upgrade: { from: number, to: number, rarities: { number }? }?,
	alchemy: { string }, -- result item ids (unique, data order)
	crafting: { from: number, to: number }?,
	quests: { string }, -- main quest ids gathering it
}

local usageIndex: { [string]: Usage }? = nil

local function usageOf(index: { [string]: Usage }, id: string): Usage
	local usage = index[id]
	if not usage then
		usage = { alchemy = {}, quests = {} }
		index[id] = usage
	end
	return usage
end

local function buildUsage(): { [string]: Usage }
	local index: { [string]: Usage } = {}
	-- Upgrades: every target level for every rarity.
	local needs: { [string]: { levels: { [number]: boolean }, rarities: { [number]: boolean } } } = {}
	for _, rarity in Rarities.list do
		local probe: ItemInstance =
			{ uid = "", id = "", rarity = rarity.id, ilvl = 1, bonuses = {}, up = 0, bound = false, n = 1 }
		for level = 1, Upgrade.MAX do
			for _, material in Upgrade.cost(probe, level).materials do
				local need = needs[material.id] or { levels = {}, rarities = {} }
				needs[material.id] = need
				need.levels[level] = true
				need.rarities[rarity.id] = true
			end
		end
	end
	for id, need in needs do
		local from, to = math.huge, 0
		for level in need.levels do
			from = math.min(from, level)
			to = math.max(to, level)
		end
		local rarities: { number } = {}
		for _, rarity in Rarities.list do
			if need.rarities[rarity.id] then
				table.insert(rarities, rarity.id)
			end
		end
		usageOf(index, id).upgrade =
			{ from = from, to = to, rarities = if #rarities < #Rarities.list then rarities else nil }
	end
	-- Alchemy: ingredient -> results.
	for _, recipe in Recipes.list do
		for _, ingredient in recipe.ingredients do
			local list = usageOf(index, ingredient.id).alchemy
			if not table.find(list, recipe.result.id) then
				table.insert(list, recipe.result.id)
			end
		end
	end
	-- Blacksmith crafting: material -> tier range.
	for _, recipe in Crafting.list do
		for _, material in recipe.materials do
			local usage = usageOf(index, material.id)
			local range = usage.crafting
			usage.crafting = {
				from = math.min(if range then range.from else recipe.level, recipe.level),
				to = math.max(if range then range.to else recipe.level, recipe.level),
			}
		end
	end
	-- Main quests that gather it from a node.
	for _, quest in Quests.Main.list do
		for _, objective in (quest :: any).objectives do
			local node = if objective.type == "gather" and objective.node then GatherNodes.get(objective.node) else nil
			if node then
				for _, loot in node.loot do
					if loot.chance >= 1 then
						local list = usageOf(index, loot.id).quests
						if not table.find(list, quest.id) then
							table.insert(list, quest.id)
						end
					end
				end
			end
		end
	end
	return index
end

function TooltipModel.usage(itemId: string): Usage?
	if usageIndex == nil then
		usageIndex = buildUsage()
	end
	return (usageIndex :: { [string]: Usage })[itemId]
end

local MAX_NAMES = 4

local function nameList(lang: string, all: { string }): string
	-- Blessings of one line share a name across rarities: list each name once.
	local names: { string } = {}
	for _, name in all do
		if not table.find(names, name) then
			table.insert(names, name)
		end
	end
	if #names <= MAX_NAMES + 1 then
		return table.concat(names, ", ")
	end
	local shown = table.move(names, 1, MAX_NAMES, 1, {})
	return Locale.T("tooltip.use.andMore", { names = table.concat(shown, ", "), n = #names - MAX_NAMES }, lang)
end

-- Owner 2026-11-10: the line of `key` with as many of `names` as fit COMPACT_LINE, the rest counted
-- (tooltip.use.andMore); nil when the whole list already fits.
local function fitNames(lang: string, key: string, all: { string }): string?
	local names: { string } = {}
	for _, name in all do
		if not table.find(names, name) then
			table.insert(names, name)
		end
	end
	if TooltipModel.visible(Locale.T(key, { names = nameList(lang, all) }, lang)) <= TooltipModel.COMPACT_LINE then
		return nil
	end
	for shown = math.min(#names - 1, MAX_NAMES), 1, -1 do
		local list = table.concat(table.move(names, 1, shown, 1, {}), ", ")
		local text =
			Locale.T(key, { names = Locale.T("tooltip.use.andMore", { names = list, n = #names - shown }, lang) }, lang)
		if TooltipModel.visible(text) <= TooltipModel.COMPACT_LINE or shown == 1 then
			return text
		end
	end
	return nil
end

-- Builder ---------------------------------------------------------------------------------------------------

type Builder = {
	lines: { Line },
	add: (role: string, text: string, tone: Tone?, extra: { [string]: any }?) -> (),
}

local function builder(): Builder
	local lines: { Line } = {}
	return {
		lines = lines,
		add = function(role: string, text: string, tone: Tone?, extra: { [string]: any }?)
			local entry: any = { kind = "text", role = role, text = text, tone = tone or "dark" }
			if extra then
				for k, v in extra do
					entry[k] = v
				end
			end
			table.insert(lines, entry :: Line)
		end,
	}
end

-- S134g (F1): the fixed groups of the statistics block (S134j: moved to Logic/StatGroups, shared with Logic/Reroll).
TooltipModel.STAT_GROUPS = StatGroups.LIST

-- S134g: (group index, place in the group) of a line id or base key; nil when no group lists it.
TooltipModel.groupOf = StatGroups.groupOf

-- The main value of a non-weapon item: its armour; everything else goes to the grouped statistics.
local MAIN_BASE = "armor"

-- What one row sums: the base stat and the rolled lines of one key (StatGroups.readKey: the StatCalc stat, the hook or
-- the variant line), split into the flat part and the % part (a "pct" line or a "<stat>Pct" base key).
type Acc = {
	key: string,
	flat: number,
	pct: number,
	hasFlat: boolean,
	hasPct: boolean,
	baseFlat: boolean, -- the flat part has a base number (no "+" before it)
	basePct: boolean,
	flatLines: number, -- what the rolled lines add to each part (the more view's split)
	pctLines: number,
	flatPlaces: number,
	pctPlaces: number,
	flatPercent: boolean, -- the flat part is written with "%" (a chance, a resistance)
	refs: { DetailRef }, -- the rolled lines in the row (the more view's ranges)
	qualities: { number },
	tier: Tier,
	rerolled: boolean,
	hooks: { string }, -- the hook lines in the row (the more view writes what they do)
}
type Accs = { byKey: { [string]: Acc }, order: { string } }

local function accs(): Accs
	return { byKey = {}, order = {} }
end

local function accOf(set: Accs, key: string): Acc
	local acc = set.byKey[key]
	if not acc then
		acc = {
			key = key,
			flat = 0,
			pct = 0,
			hasFlat = false,
			hasPct = false,
			baseFlat = false,
			basePct = false,
			flatLines = 0,
			pctLines = 0,
			flatPlaces = 0,
			pctPlaces = 0,
			flatPercent = false,
			refs = {},
			qualities = {},
			tier = "regular",
			rerolled = false,
			hooks = {},
		}
		set.byKey[key] = acc
		table.insert(set.order, key)
	end
	return acc
end

local function addBase(set: Accs, baseKey: string, value: number)
	local _, isPct = ItemRoll.baseKey(baseKey)
	local acc = accOf(set, StatGroups.readKey(baseKey))
	local places = if value % 1 == 0 then 0 else 1
	if isPct then
		acc.pct += value
		acc.hasPct = true
		acc.basePct = true
		acc.pctPlaces = math.max(acc.pctPlaces, places)
	else
		local def = Stats.get(acc.key)
		acc.flat += value
		acc.hasFlat = true
		acc.baseFlat = true
		acc.flatPlaces = math.max(acc.flatPlaces, if def then def.decimals else places)
		acc.flatPercent = acc.flatPercent or (def ~= nil and def.format == "pct")
	end
end

local function addLine(set: Accs, id: string, value: number): Acc
	local acc = accOf(set, StatGroups.readKey(id))
	local own = Bonuses.get(id)
	local def = if own and own.replacedBy then Bonuses.get(own.replacedBy) or own else own
	if def and def.hook == nil and def.mode == "pct" then
		acc.pct += value
		acc.pctLines += value
		acc.hasPct = true
		acc.pctPlaces = math.max(acc.pctPlaces, def.decimals)
	else
		acc.flat += value
		acc.flatLines += value
		acc.hasFlat = true
		acc.flatPlaces = math.max(acc.flatPlaces, if def then def.decimals else 0)
		acc.flatPercent = acc.flatPercent or (def ~= nil and def.percent)
	end
	if def and def.hook then
		table.insert(acc.hooks, id)
	end
	local tier: Tier = if def then def.tier else "regular"
	if TooltipModel.TIER_ORDER[tier] > TooltipModel.TIER_ORDER[acc.tier] then
		acc.tier = tier
	end
	return acc
end

-- The value cell of a row: "112", "+11%", "4,9%", "112 +1,4%".
local function accValue(acc: Acc, lang: string): string
	local parts: { string } = {}
	if acc.hasFlat then
		local text = num(acc.flat, acc.flatPlaces, lang) .. (if acc.flatPercent then "%" else "")
		table.insert(parts, if acc.baseFlat then text else "+" .. text)
	end
	if acc.hasPct then
		local text = num(acc.pct, acc.pctPlaces, lang) .. "%"
		table.insert(parts, if acc.basePct and not acc.hasFlat then text else "+" .. text)
	end
	return table.concat(parts, " ")
end

-- The change of a row against the worn row (nil mine = lost, nil worn = new).
local function accDelta(mine: Acc?, worn: Acc?, lang: string): (string, DeltaTone)
	if not worn then
		return deltaOf({}, true, lang)
	end
	local parts: { DeltaPart } = {}
	if (mine and mine.hasFlat) or worn.hasFlat then
		local places = math.max(if mine then mine.flatPlaces else 0, worn.flatPlaces)
		local percent = (mine ~= nil and mine.flatPercent) or worn.flatPercent
		table.insert(
			parts,
			deltaPart(if mine then mine.flat else 0, worn.flat, places, if percent then "%" else "", lang)
		)
	end
	if (mine and mine.hasPct) or worn.hasPct then
		local places = math.max(if mine then mine.pctPlaces else 0, worn.pctPlaces)
		table.insert(parts, deltaPart(if mine then mine.pct else 0, worn.pct, places, "%", lang))
	end
	return deltaOf(parts, false, lang)
end

-- The more view's split of a row whose part joins a base number and rolled lines ("89 bazowo, +11 z losowania").
local function accSplit(acc: Acc, lang: string): string?
	local texts: { string } = {}
	local function split(total: number, lines: number, places: number, suffix: string)
		table.insert(
			texts,
			Locale.T("tooltip.more.split", {
				base = num(total - lines, places, lang) .. suffix,
				lines = (if lines >= 0 then "+" else TooltipModel.MINUS)
					.. num(math.abs(lines), places, lang)
					.. suffix,
			}, lang)
		)
	end
	if acc.baseFlat and acc.flatLines ~= 0 then
		split(acc.flat, acc.flatLines, acc.flatPlaces, if acc.flatPercent then "%" else "")
	end
	if acc.basePct and acc.pctLines ~= 0 then
		split(acc.pct, acc.pctLines, acc.pctPlaces, "%")
	end
	return if #texts > 0 then table.concat(texts, " · ") else nil
end

-- The item's rows (its base stats and lines) and the worn items' rows, each summed by key.
local function itemAccs(item: ItemInstance, stats: ItemRoll.ItemStats): Accs
	local set = accs()
	local keys: { string } = {}
	for key in stats.base do
		table.insert(keys, key)
	end
	table.sort(keys)
	for _, key in keys do
		addBase(set, key, stats.base[key])
	end
	local itemDef = Items.get(item.id)
	local named = itemDef ~= nil and itemDef.fixedBonuses ~= nil
	-- S134j: the locked reroll line (rolled items only; named boss items never reroll)
	local rerolledAt = if itemDef and not named then Reroll.state(item).line else nil
	for _, bonus in stats.bonuses do
		local acc = addLine(set, bonus.id, bonus.v)
		local rerolled = rerolledAt ~= nil and bonus.at == rerolledAt
		table.insert(
			acc.refs,
			{
				kind = "bonus",
				id = bonus.id,
				v = bonus.v,
				quality = bonus.quality,
				rerolled = if rerolled then true else nil,
			} :: DetailRef
		)
		acc.rerolled = acc.rerolled or rerolled
		if not named and Bonuses.get(bonus.id) then
			local lineMul = ItemRoll.lineMultiplier(item, bonus.id)
			local q = bonus.quality or ItemRoll.bonusQuality(bonus.id, bonus.v / lineMul, item.ilvl, item.rarity)
			table.insert(acc.qualities, math.clamp(q, 0, 1))
		end
	end
	return set
end

local function wornAccs(worn: ItemCompare.Worn): Accs
	local set = accs()
	local keys: { string } = {}
	for key in worn.base do
		table.insert(keys, key)
	end
	table.sort(keys)
	for _, key in keys do
		addBase(set, key, worn.base[key])
	end
	for _, id in worn.lineOrder do
		for _, v in worn.lines[id] do
			addLine(set, id, v)
		end
	end
	return set
end

-- The row of one key: this item's numbers against the worn ones (`worn` nil = no comparison).
local function accRow(key: string, mine: Acc?, wornSet: Accs?, lang: string, main: boolean?): Line
	local worn = if wornSet then wornSet.byKey[key] else nil
	local label = rowName(key, lang)
	local delta: string, tone: DeltaTone? = "", nil
	if wornSet then
		delta, tone = accDelta(mine, worn, lang)
	end
	if not mine then
		return rowLine("lost", label, TooltipModel.LOST_VALUE, delta, tone, { lost = true, statKey = key })
	end
	local quality: number? = nil
	if #mine.qualities > 0 then
		local sum = 0
		for _, q in mine.qualities do
			sum += q
		end
		quality = sum / #mine.qualities
	end
	return rowLine(
		if mine.baseFlat or mine.basePct then "stat" else "bonus",
		label,
		accValue(mine, lang),
		delta,
		tone,
		{
			statKey = key,
			quality = quality,
			tier = mine.tier,
			legendary = mine.tier == "legendary",
			mythic = mine.tier == "mythic",
			rerolled = if mine.rerolled then true else nil,
			refs = if #mine.refs > 0 then mine.refs else nil,
			detail = mine.refs[1],
			hooks = if #mine.hooks > 0 then mine.hooks else nil,
			split = accSplit(mine, lang),
			main = if main then true else nil,
			size = if main then "body" else "small",
			font = if main then "bold" else nil,
		}
	)
end

-- The weapon's rows: damage and magic damage (bold), attacks per second, DPS; each with its change against the worn
-- weapon; a damage kind only the worn weapon deals is a lost row.
local function weaponRows(
	b: Builder,
	w: { dmg: number, mdmg: number, speed: number },
	worn: ItemCompare.Worn?,
	lang: string
)
	local was = if worn then worn.weapon else nil
	local compared = worn ~= nil
	for _, kind in { { key = "dmg", label = "tipStat.damage" }, { key = "mdmg", label = "tipStat.magicDamage" } } do
		local value: number = (w :: any)[kind.key]
		local old: number = if was then (was :: any)[kind.key] else 0
		local label = Locale.T(kind.label, nil, lang)
		local delta: string, tone: DeltaTone? = "", nil
		if compared then
			delta, tone = deltaOf({ deltaPart(value, old, 0, "", lang) }, false, lang)
		end
		if value > 0 then
			table.insert(
				b.lines,
				rowLine("stat", label, Format.number(value), delta, tone, { main = true, size = "body", font = "bold" })
			)
		elseif compared and old > 0 then
			table.insert(
				b.lines,
				rowLine("lost", label, TooltipModel.LOST_VALUE, delta, tone, { lost = true, main = true })
			)
		end
	end
	local function change(value: number, old: number?, places: number, suffix: string): (string, DeltaTone?)
		if not compared then
			return "", nil
		end
		return deltaOf({ deltaPart(value, old or 0, places, suffix, lang) }, false, lang)
	end
	local speedDelta, speedTone = change(w.speed, if was then was.speed else nil, 2, "")
	table.insert(
		b.lines,
		rowLine(
			"speed",
			Locale.T("tipStat.weaponSpeed", nil, lang),
			decimal(w.speed, 2, lang) .. "/s",
			speedDelta,
			speedTone,
			{ main = true }
		)
	)
	-- both rounded to the one decimal the tooltip writes, so the change matches the two numbers on screen
	local function one(value: number): number
		return math.floor(value * 10 + 0.5) / 10
	end
	local dps = TooltipModel.dps(w)
	local dpsDelta, dpsTone = change(one(dps), if was then one(was.dps) else nil, 1, "")
	table.insert(
		b.lines,
		rowLine("dps", Locale.T("tipStat.dps", nil, lang), decimal(dps, 1, lang), dpsDelta, dpsTone, { main = true })
	)
end

-- Equipment's statistics: the element, the main value (the weapon's rows or the armour, bold), then one row per stat
-- in the fixed groups (TooltipModel.STAT_GROUPS) with a thin gap between groups, lost rows in their place; the rarity
-- bonus last.
local function statBlock(
	b: Builder,
	item: ItemInstance,
	stats: ItemRoll.ItemStats,
	lang: string,
	worn: ItemCompare.Worn?
)
	local element = ItemRoll.elementOf(item)
	if element then
		b.add(
			"element",
			Locale.T("tooltip.element", { element = Locale.T(`element.{element}`, nil, lang) }, lang),
			"dark",
			{ hex = Elements.COLORS[element] or "#FFFFFF" }
		)
	end
	local mine = itemAccs(item, stats)
	local theirs = if worn then wornAccs(worn) else nil
	local used: { [string]: boolean } = {}
	if stats.weapon then
		weaponRows(b, stats.weapon, worn, lang)
	elseif mine.byKey[MAIN_BASE] and mine.byKey[MAIN_BASE].baseFlat then
		table.insert(b.lines, accRow(MAIN_BASE, mine.byKey[MAIN_BASE], theirs, lang, true))
		used[MAIN_BASE] = true
	end
	type Row = { group: number, place: number, key: string, line: Line }
	local rows: { Row } = {}
	local others = #TooltipModel.STAT_GROUPS + 1
	local function add(key: string, line: Line)
		local group, place = TooltipModel.groupOf(key)
		table.insert(rows, { group = group or others, place = place or 0, key = key, line = line })
	end
	for _, key in mine.order do
		if not used[key] then
			add(key, accRow(key, mine.byKey[key], theirs, lang))
		end
	end
	if theirs then
		for _, key in theirs.order do
			if not used[key] and not mine.byKey[key] then
				add(key, accRow(key, nil, theirs, lang))
			end
		end
	end
	table.sort(rows, function(x: Row, y: Row): boolean
		if x.group ~= y.group then
			return x.group < y.group
		elseif x.place ~= y.place then
			return x.place < y.place
		end
		return x.key < y.key
	end)
	local last: number? = nil
	for _, row in rows do
		if last ~= nil and row.group ~= last then
			b.add("gap", "", "muted")
		end
		last = row.group
		table.insert(b.lines, row.line)
	end
	-- FIX 2026-10-15 (owner): what the rarity adds, said outright (base x Rarities.baseMul, already inside the numbers
	-- above); named boss items carry their own fixed numbers.
	local def = Items.get(item.id)
	local rarity = Rarities.get(item.rarity)
	if def and def.fixedBonuses == nil and rarity.baseMul > 1 then
		local pct = math.floor((rarity.baseMul - 1) * 100 + 0.5)
		b.add("rarityBonus", Locale.T("tooltip.rarityBonus", { pct = pct }, lang), "muted", { size = "small" })
	end
end

-- "After equipping" (owner 2026-12-15, the more view): two to four of the character's totals before and after the
-- swap, computed by StatCalc (the server's StatService) from the character's summed modifiers less what the equip
-- takes off plus the item, with the item's weapon when it is one. Only totals that change show.
TooltipModel.AFTER_MAX = 4
local AFTER_STATS = { "maxHp", "armor", "mres", "maxMana", "maxEnergy", "critChance", "atkSpeed", "dodge", "accuracy" }

function TooltipModel.afterRows(
	item: ItemInstance,
	d: ItemDef,
	worn: ItemCompare.Worn,
	derived: Derived,
	lang: string
): { Line }
	local out: { Line } = {}
	if d.category ~= "equipment" or d.slot == "backpack" then
		return out
	end
	local mods = derived.mods
	local function sources(add: boolean): { StatCalc.Source }
		local flat: { [string]: number } = table.clone(mods.flat or {})
		local pct: { [string]: number } = table.clone(mods.pct or {})
		if add then
			local function shift(stats: ItemRoll.ItemStats, sign: number)
				for key, v in stats.flat do
					flat[key] = (flat[key] or 0) + sign * v
				end
				for key, v in stats.pct do
					pct[key] = (pct[key] or 0) + sign * v
				end
			end
			for _, other in worn.items do
				shift(ItemRoll.itemStats(other), -1)
			end
			shift(ItemRoll.itemStats(item), 1)
		end
		return { { key = "source.total", flat = flat, pct = pct } }
	end
	local weaponBefore = derived.weapon
	local weaponAfter = weaponBefore
	local w = ItemRoll.itemStats(item).weapon
	if d.slot == "weapon" and w then
		weaponAfter = { dmg = w.dmg, mdmg = w.mdmg, speed = w.speed, ranged = w.ranged, element = w.element }
	end
	local before = StatCalc.compute({
		level = derived.level,
		stats = derived.stats,
		sources = sources(false),
		weapon = weaponBefore,
	}).values
	local after = StatCalc.compute({
		level = derived.level,
		stats = derived.stats,
		sources = sources(true),
		weapon = weaponAfter,
	}).values
	local attack = if weaponAfter and weaponAfter.mdmg > weaponAfter.dmg then "magAtk" else "physAtk"
	local list = { attack }
	for _, id in AFTER_STATS do
		table.insert(list, id)
	end
	for _, id in list do
		local def = Stats.get(id)
		local places = if def then def.decimals else 0
		local suffix = if def and def.format == "pct" then "%" else ""
		local was, now = before[id] or 0, after[id] or 0
		local part = deltaPart(now, was, places, suffix, lang)
		if part.change ~= 0 and string.find(part.size, "[1-9]") ~= nil then
			local delta, tone = deltaOf({ part }, false, lang)
			local value = `{num(was, places, lang)}{suffix} {TooltipModel.ARROW} {num(now, places, lang)}{suffix}`
			table.insert(out, rowLine("after", rowName(id, lang), value, delta, tone, { column = "after" }))
			if #out >= TooltipModel.AFTER_MAX then
				break
			end
		end
	end
	return out
end

-- S62 (STATY 11): the trait section, after the statistics and before the effects.
local function traitLines(b: Builder, stats: ItemRoll.ItemStats, lang: string)
	if not stats.trait then
		return
	end
	local t = stats.trait :: ItemRoll.TraitRoll
	local detail: DetailRef = { kind = "trait", id = t.id }
	b.add(
		"traitName",
		`{ItemTraits.ICON} {Locale.T("tooltip.trait", { name = Locale.T(t.def.nameKey, nil, lang) }, lang)}`,
		"trait",
		{ hex = ItemTraits.COLOR, font = "bold", detail = detail }
	)
	b.add("trait", TooltipModel.traitLine(t.id, t.power, lang), "trait", { hex = ItemTraits.COLOR, detail = detail })
end

local function className(classId: string, lang: string): string
	local class = Classes.get(classId)
	return if class then Locale.T(class.nameKey, nil, lang) else classId
end

-- S134g (F1): the skill effects after the trait: a title in the tier's colour ("Efekt legendarny: <name>") and the
-- effect's line; an effect of another class than the viewer's says whom it works for. S137 (DESIGN-18 §0.9): an effect
-- on a skill of one weapon pool (SkillDef.pool other than "common") names that pool: it works only with its weapon.
local function effectLines(b: Builder, item: ItemInstance, c: Ctx, lang: string)
	for _, effect in ItemEffects.ofItem(item, c.class) do
		local detail: DetailRef = { kind = "effect", id = effect.id }
		local hex = Rarities.get(if effect.tier == "mythic" then Rarities.MYTHIC else Rarities.LEGENDARY).textHex
		b.add(
			"fxTitle",
			Locale.T(`tooltip.fx.{effect.tier}`, { name = Locale.T(effect.nameKey, nil, lang) }, lang),
			"legendary",
			{ hex = hex, font = "bold", detail = detail, tier = effect.tier }
		)
		b.add("fx", ItemEffects.line(effect, lang), "dark", { detail = detail, tier = effect.tier })
		local skill = SkillData.get(effect.skill)
		local pool = skill and skill.pool
		if pool and pool ~= "common" then
			b.add(
				"fxPool",
				Locale.T("tooltip.fx.pool", { pool = Locale.T(`skills.pool.{pool}`, nil, lang) }, lang),
				"muted",
				{ size = "small" }
			)
		end
		if c.class ~= nil and effect.class ~= c.class then
			b.add(
				"fxClass",
				Locale.T("tooltip.fx.otherClass", { class = className(effect.class, lang) }, lang),
				"muted",
				{ size = "small" }
			)
		end
	end
end

local function blessingLines(b: Builder, def: ItemDef, lang: string)
	local blessing = def.use and def.use.target and Blessings.get(def.use.target)
	if not blessing then
		return
	end
	local ids = {}
	for stat in blessing.stats do
		table.insert(ids, stat)
	end
	table.sort(ids)
	for _, stat in ids do
		b.add("effect", `{statName(lang, stat)}: <b>+{formatStat(stat, blessing.stats[stat], lang)}</b>`)
	end
	b.add("duration", Locale.T("tooltip.blessingDuration", { minutes = Blessings.DURATION // 60 }, lang), "muted")
end

local function elixirLines(b: Builder, def: ItemDef, lang: string)
	local stat = def.use and def.use.target
	if not stat then
		return
	end
	b.add(
		"effect",
		Locale.T("tooltip.elixir", { stat = statName(lang, stat), value = Blessings.ELIXIR_VALUE }, lang),
		"dark",
		{ font = "bold" }
	)
	b.add(
		"duration",
		Locale.T("tooltip.blessingDuration", { minutes = Blessings.ELIXIR_DURATION // 60 }, lang),
		"muted"
	)
end

-- ALCH-1: a weapon oil (Data/Blessings.OILS): the bonus against its family and how long it lasts.
local function oilEffect(lang: string, family: string): string
	local def = Families.get(family)
	local name = if def then Locale.T(def.nameKey, nil, lang) else family
	return Locale.T("tooltip.oil", { pct = Blessings.OIL_VALUE, family = name }, lang)
end

local function oilLines(b: Builder, def: ItemDef, lang: string)
	local family = def.use and def.use.target
	if not family then
		return
	end
	b.add("effect", oilEffect(lang, family), "dark", { font = "bold" })
	b.add("rules", Locale.T("tooltip.oil.rules", { min = Blessings.OIL_DURATION // 60 }, lang), "muted")
end

-- Stones and scrolls: what they do (regional dungeon stones use their own description).
local function useEffectLines(b: Builder, def: ItemDef, lang: string): boolean
	local use = def.use
	local target = use and use.target
	if not use or not target then
		return false
	end
	local key = if use.kind == "teleport"
			and string.sub(target, 1, 8) == "dungeon:"
			and def.descKey
		then def.descKey
		elseif use.kind == "teleport" then `tooltip.effect.teleport.{target}`
		else `tooltip.effect.{target}`
	if not Locale.has(key, lang) then
		return false
	end
	-- owner 2026-11-10: a long effect (an everlasting dungeon stone, the Scroll of Protection) has its compact line
	-- `<key>.short` (item.<id>.desc -> item.<id>.short); the full view keeps the whole text
	local shortKey = if string.sub(key, -5) == ".desc" then string.sub(key, 1, -6) .. ".short" else key .. ".short"
	b.add(
		"effect",
		Locale.T(key, nil, lang),
		nil,
		{ short = if Locale.has(shortKey, lang) then Locale.T(shortKey, nil, lang) else nil }
	)
	return true
end

-- alchemia: kociol (2026-12-15): a Strange Potion: its effect (cauldron.fx.<id>) and how long it lasts.
local function strangeLines(b: Builder, def: ItemDef, lang: string)
	local recipe = def.use and def.use.target and Experiments.get(def.use.target)
	if not recipe then
		return
	end
	b.add("effect", Locale.T(`cauldron.fx.{recipe.id}`, nil, lang), "dark", { font = "bold" })
	b.add("duration", Locale.T("tooltip.blessingDuration", { minutes = recipe.minutes }, lang), "muted")
end

-- Tools: which gathering they allow (from GatherNodes.tool).
local function toolLines(b: Builder, def: ItemDef, lang: string): boolean
	local categories: { string } = {}
	for _, node in GatherNodes.list do
		if node.tool == def.id and not table.find(categories, node.category) then
			table.insert(categories, node.category)
		end
	end
	table.sort(categories)
	for _, category in categories do
		b.add("effect", Locale.T(`tooltip.effect.tool.{category}`, nil, lang))
	end
	return #categories > 0
end

local function materialLines(b: Builder, def: ItemDef, lang: string)
	b.add("usedFor", Locale.T("tooltip.usedFor", nil, lang), "muted")
	local usage = TooltipModel.usage(def.id)
	local any = false
	if usage then
		local upgrade = usage.upgrade
		if upgrade then
			any = true
			local args: { [string]: any } = { from = upgrade.from, to = upgrade.to }
			if upgrade.rarities then
				local names = {}
				for _, id in upgrade.rarities do
					table.insert(names, Locale.T(Rarities.get(id).nameKey, nil, lang))
				end
				args.rarities = table.concat(names, ", ")
				b.add("use", Locale.T("tooltip.use.upgradeOnly", args, lang))
			else
				b.add("use", Locale.T("tooltip.use.upgrade", args, lang))
			end
		end
		if #usage.alchemy > 0 then
			any = true
			local names = {}
			for _, id in usage.alchemy do
				table.insert(names, ItemName.get(lang, id))
			end
			b.add(
				"use",
				Locale.T("tooltip.use.alchemy", { names = nameList(lang, names) }, lang),
				nil,
				{ short = fitNames(lang, "tooltip.use.alchemy", names) }
			)
		end
		if usage.crafting then
			any = true
			b.add("use", Locale.T("tooltip.use.crafting", { from = usage.crafting.from, to = usage.crafting.to }, lang))
		end
		if #usage.quests > 0 then
			any = true
			local names = {}
			for _, id in usage.quests do
				table.insert(names, Locale.T(`quest.{id}.title`, nil, lang))
			end
			b.add(
				"use",
				Locale.T("tooltip.use.quest", { names = nameList(lang, names) }, lang),
				nil,
				{ short = fitNames(lang, "tooltip.use.quest", names) }
			)
		end
	end
	if not any then
		b.add("use", Locale.T("tooltip.use.sell", nil, lang))
	end
	if def.tier then
		b.add("materialLevel", Locale.T("tooltip.materialLevel", { level = def.tier }, lang), "muted")
	end
end

local function isTwoHanded(item: ItemInstance): boolean
	local weapon = ItemRoll.itemStats(item).weapon
	return weapon ~= nil and weapon.twoHanded
end

-- S134g (F2, owner 2026-10-15): that an off-hand cannot go next to a two-hander (red) and what the item would replace
-- ("Replaces: <name>", a two-hander also the off-hand). 2026-10-31: the numbers of the comparison stand next to the
-- values above (ctx.compare); this line says what they are compared with.
local function replaceNotes(b: Builder, item: ItemInstance, d: ItemDef, c: Ctx, lang: string, compared: boolean)
	local equipped = c.equipped
	if (equipped and equipped.uid == item.uid) or not classFits(d, c) then
		return
	end
	if d.slot == "offhand" and c.mainHand and isTwoHanded(c.mainHand) then
		b.add("compareNote", Locale.T("equip.error.twoHanded", nil, lang), "bad")
		return
	end
	local names: { string } = {}
	if equipped then
		table.insert(names, ItemName.get(lang, equipped.id, equipped.up, ItemRoll.elementOf(equipped)))
	end
	local offhand = c.offhand
	if d.slot == "weapon" and offhand and offhand.uid ~= item.uid and isTwoHanded(item) then
		table.insert(names, ItemName.get(lang, offhand.id, offhand.up, ItemRoll.elementOf(offhand)))
	end
	-- owner 2026-12-15: with a comparison "Compared with: …" over the statistics says it
	if #names > 0 and not compared then
		b.add("replaces", Locale.T("tooltip.replaces", { item = table.concat(names, ", ") }, lang), "muted")
	end
end

-- Owner 2026-12-15: what the numbers are compared with, over the statistics in every view (touch too): "Compared
-- with: <name>", a ring "(the weaker of two)" (ItemCompare compares a ring only when both ring slots are worn), a
-- two-hander the weapon and the off-hand.
local function compareWith(b: Builder, d: ItemDef, worn: ItemCompare.Worn, lang: string)
	local names: { string } = {}
	for _, other in worn.items do
		table.insert(names, ItemName.get(lang, other.id, other.up, ItemRoll.elementOf(other)))
	end
	local text = table.concat(names, ", ")
	if d.slot == "ring" then
		text ..= " " .. Locale.T("tooltip.compare.weaker", nil, lang)
	end
	b.add("compareWith", Locale.T("tooltip.compare.with", { item = text }, lang), "muted", { size = "small" })
end

-- The full tooltip of `item` (def defaults to Items.get(item.id)). S134g (F1, docs/DESIGN.md §23): name, head
-- ("Kind · Category · Level N · Classes"), rarity (small), the main value, the statistics in small type in fixed
-- groups, the rarity bonus, the trait, the skill effects, the description, the replace notes, binding, stack, item
-- level, value / price, the details hint and the action hint. Every category has the same first three lines.
local function buildFull(item: ItemInstance, def: ItemDef?, c: Ctx, lang: string): Model
	local b = builder()
	local itemDef = def or Items.get(item.id)
	if not itemDef then
		b.add("name", Locale.T("item.unknown", nil, lang))
		return { lines = b.lines }
	end
	local d = itemDef :: ItemDef
	local worn = wornOf(item, d, c) -- 2026-10-31: the changes against what the equip takes off

	-- Header
	local rarity = Rarities.get(item.rarity)
	local element = ItemRoll.elementOf(item)
	b.add(
		"name",
		ItemName.get(lang, item.id, item.up, element),
		"rarity",
		{ hex = rarity.textHex, size = "large", font = "heading" }
	)
	local head = TooltipModel.headLine(item, d, c, lang)
	b.add("head", head, "dark", {
		size = "body",
		font = "bold",
		-- owner 2026-11-10: over COMPACT_LINE the compact view leaves the kind out (the name above says it)
		short = if TooltipModel.visible(head) > TooltipModel.COMPACT_LINE
			then TooltipModel.headLine(item, d, c, lang, true)
			else nil,
	})
	b.add("rarity", TooltipModel.rarityLine(item, d, lang), "muted", { size = "small" })

	-- Statistics / effect
	local described = false
	local use = d.use
	if d.category == "equipment" then
		local stats = ItemRoll.itemStats(item)
		if worn then
			compareWith(b, d, worn, lang)
		end
		statBlock(b, item, stats, lang, worn)
		if worn and c.derived then
			local rows = TooltipModel.afterRows(item, d, worn, c.derived, lang)
			if #rows > 0 then
				b.add(
					"afterTitle",
					Locale.T("tooltip.after.title", nil, lang),
					"dark",
					{ size = "small", font = "bold" }
				)
				for _, row in rows do
					table.insert(b.lines, row)
				end
			end
		end
		traitLines(b, stats, lang)
		effectLines(b, item, c, lang)
	elseif d.category == "backpack" then
		local capacity = d.capacity or 0
		local text = Locale.T("tooltip.capacity", { capacity = capacity }, lang)
		if worn and worn.capacity then
			text ..= changeText(capacity, worn.capacity, 0, wholeNumber)
		end
		b.add("effect", text, "dark", { font = "bold" })
	elseif d.category == "material" then
		materialLines(b, d, lang)
		described = true
	elseif d.category == "tool" then
		described = toolLines(b, d, lang)
	elseif use and use.kind == "potion" and use.resource then
		b.add(
			"effect",
			Locale.T(`tooltip.restores.{use.resource}`, { amount = Format.number(use.amount or 0) }, lang),
			"dark",
			{ font = "bold" }
		)
	elseif use and use.kind == "fullElixir" then
		-- S122 (DESIGN-17 §3): what it does, its limits and where it does not work (Logic/UseBlocks.LISTS.fullElixir)
		b.add("effect", Locale.T("tooltip.fullElixir.effect", nil, lang), "dark", { font = "bold" })
		b.add(
			"rules",
			Locale.T(
				"tooltip.fullElixir.rules",
				{ min = Config.FullElixir.cooldown // 60, n = Config.FullElixir.dailyLimit },
				lang
			),
			"dark"
		)
		b.add("blocked", Locale.T("tooltip.fullElixir.blocked", { s = Config.PvpCombatLock }, lang), "bad")
	elseif use and use.kind == "blessing" then
		blessingLines(b, d, lang)
	elseif use and use.kind == "elixir" then
		elixirLines(b, d, lang)
	elseif use and use.kind == "oil" then
		oilLines(b, d, lang)
	elseif use and use.kind == "strange" then
		strangeLines(b, d, lang)
	else
		described = useEffectLines(b, d, lang)
	end
	if d.descKey and not described then
		b.add("desc", `<i>{Locale.T(d.descKey, nil, lang)}</i>`, "muted")
	end

	if d.slot and d.slot ~= "backpack" then
		replaceNotes(b, item, d, c, lang, worn ~= nil)
	end

	-- Binding (owner 2026-10-31, Logic/Binding): one short line, "bound" or "binds when equipped"; nothing for what
	-- trades freely (potions, materials, backpacks). Bound stacks too (S122: the Elixir of Wholeness).
	-- (owner 2026-11-01, Logic/TeleportStone) an everlasting stone: the place it is set to (a map or a boss dungeon), the
	-- rest left at `c.now` (without it, os.time); both stay in the compact view
	-- (owner 2026-12-09, Logic/StonePlaces) the Map Stone's place on its map ("<map> · <place>"); one set to a map before
	-- the places came says it asks for its place at the next use
	local placeText = TeleportStone.placeText(item, d)
	if placeText then
		local where = StonePlaces.render(placeText, function(key: string, args: { [string]: any }?): string
			return Locale.T(key, args, lang)
		end)
		b.add("stoneAt", Locale.T("tooltip.stoneAt", { map = where }, lang), "muted")
		if TeleportStone.needsPlace(item, d) then
			b.add("stonePick", Locale.T("tooltip.stonePick", nil, lang), "muted")
		end
	end
	local restMinutes = TeleportStone.minutesLeft(item, c.now or os.time())
	if restMinutes > 0 then
		b.add("stoneRest", Locale.T("tooltip.stoneRest", { minutes = restMinutes }, lang), "bad")
	end
	local bindKey = Binding.tooltipKey(item, d)
	if bindKey then
		b.add("bind", Locale.T(bindKey, nil, lang), if bindKey == "tooltip.bound" then "bad" else "muted")
	end
	if item.n > 1 then
		b.add("stack", Locale.T("tooltip.stack", { n = item.n }, lang), "muted")
	end
	-- owner 2026-12-08: what the item needs, in the footer by its value (red when not met)
	local classLine, levelLine = TooltipModel.requirements(item, d, c, lang)
	if classLine then
		b.add("reqClass", classLine, "dark")
	end
	if levelLine then
		b.add("reqLevel", levelLine, "dark")
	end
	-- FIX 2026-10-15: the item level is a detail (the requirement above says what matters): footer, small.
	if d.category == "equipment" then
		-- owner 2026-12-15: no "(=)" after it (the requirement says what matters)
		b.add("ilvl", Locale.T("tooltip.ilvl", { ilvl = item.ilvl }, lang), "muted", { size = "small" })
		-- S134j: how many times the item was rerolled at the smith (the cost of the next one grows with it)
		local rerolls = Reroll.state(item).n
		if rerolls > 0 then
			b.add("rerollCount", Locale.T("tooltip.reroll.count", { n = rerolls }, lang), "muted", { size = "small" })
		end
		-- S154: the worn look (Logic/Transmog); the name and every line above stay the item's own
		local look = Transmog.current(item)
		local lookDef = if look then Transmog.lookDef(look) else nil
		if lookDef then
			b.add(
				"transmog",
				Locale.T("tooltip.transmog", { name = ItemName.get(lang, lookDef.id) }, lang),
				"muted",
				{ size = "small" }
			)
		end
	end

	-- Value and context price. Owner 2026-12-15: one price only: a shop's price or a merchant's offer stands in place
	-- of the value (the same number twice read as two prices).
	local value = ItemValue.value(item, d)
	local valueText = Locale.T("tooltip.value", { price = gold(value) }, lang)
	if item.n > 1 then
		valueText ..= " " .. Locale.T("tooltip.valueEach", { price = gold(value // item.n) }, lang)
	end
	if c.shopEntry then
		local price = ShopPrice.unit(c.shopEntry, c.level or 1, c.potionDiscount, c.shop)
		b.add("price", Locale.T("tooltip.buyPrice", { price = gold(price) }, lang), "dark", { font = "bold" })
	elseif not ItemValue.canSell(item, d) then
		b.add("value", valueText, "dark", { font = "bold" })
		b.add("noSell", Locale.T("tooltip.noSell", nil, lang), "bad")
	elseif c.merchantOpen then
		b.add("sellFor", Locale.T("tooltip.sellFor", { price = gold(ItemValue.sellPrice(item, d)) }, lang), "good")
	else
		b.add("value", valueText, "dark", { font = "bold" })
	end

	-- Action hint
	local hints = if c.hints ~= nil then c.hints else c.shopEntry == nil
	if hints then
		if d.slot then
			b.add("hint", Locale.T("tooltip.hintEquip", nil, lang), "muted")
		elseif use and use.kind ~= "none" then
			b.add("hint", Locale.T("tooltip.hintUse", nil, lang), "muted")
		end
	end
	return { lines = b.lines }
end

-- A multiplier like "0,6" (at most two decimals, trailing zeros dropped).
local function fraction(value: number, lang: string): string
	local text = string.format("%.2f", value)
	text = string.gsub(text, "0+$", "")
	text = string.gsub(text, "%.$", "")
	return if lang == "pl" then (string.gsub(text, "%.", ",")) else text
end

-- 2026-12-15 pvp_balans (audit P5): a PvP multiplier `base` of hits or ticks with the level multiplier of
-- Combat.pvp, as the range from levelFrom to levelTo ("0,75–0,35").
local function pvpRange(base: number, lang: string): string
	local P = Combat.pvp
	return `{fraction(base * Damage.pvpLevelMul(P.levelFrom), lang)}–{fraction(
		base * Damage.pvpLevelMul(P.levelTo),
		lang
	)}`
end

-- Compact view (2026-10-21) --------------------------------------------------------------------------------------

-- The most lines of a compact tooltip besides its statistics (tests/tooltip.spec: every item with the hint line; a
-- mythic one with two effects may need one more). Owner 2026-12-09 ("show all the stats"): every statistic shows with
-- its change, so the statistic rows are not counted (until then they got what the other lines left of 13, the rest
-- "+N more").
TooltipModel.COMPACT_MAX_OTHER = 11
-- Material uses shown before "+N more".
TooltipModel.COMPACT_USES = 2

-- Roles of the full tooltip the compact one keeps as they are.
local COMPACT_KEEP: { [string]: boolean } = {
	name = true,
	head = true,
	rarity = true,
	effect = true, -- what a potion, elixir, blessing, stone, tool or backpack does
	duration = true,
	usedFor = true,
	compareNote = true, -- red: an off-hand next to a two-hander
	compareWith = true, -- owner 2026-12-15: what the changes are against, in every view
	price = true, -- shop price
	sellFor = true, -- a merchant is open
	stoneAt = true, -- owner 2026-11-01: the place an everlasting stone is set to
	stoneRest = true, -- and the minutes it still rests
	stonePick = true, -- owner 2026-12-09: a Map Stone that still picks its place on its map
	-- owner 2026-12-08 (his reference tooltip): the requirements and the value close every tooltip
	reqClass = true,
	reqLevel = true,
	value = true,
}

-- Roles folded into one compact line (traitShort, fxShort) or counted in "+N more".
local STAT_ROLES: { [string]: boolean } = { stat = true, bonus = true, gap = true, lost = true }
-- The skill effect lines of the full view (folded into one compact line of names).
local STAT_FX: { [string]: boolean } = { fxTitle = true, fx = true, fxPool = true, fxClass = true }

local function moreLine(b: Builder, n: number, lang: string)
	b.add("more", Locale.T("tooltip.compact.more", { n = n }, lang), "muted", { size = "small" })
end

-- Owner 2026-12-09 ("Alt shows nothing new, it even confuses"): what the "more" view (Alt held, "More ›" on touch)
-- adds to the compact one, and nothing else: each rolled line's range and quality, how the DPS is made, what the
-- trait and every skill effect do, and the full view's lines the compact one leaves out (the element, what the rarity
-- adds, the description, "Replaces", the item level, the rerolls, the look; the whole text of a shortened line, every
-- material use). Action hints and the stack count stay out: they are not about the item. A tooltip with none of it has
-- no "Alt: details" hint at all.
local MORE_SKIP: { [string]: boolean } = { hint = true, stack = true, detailsHint = true }

-- Rows whose short name leaves out what the line does (a hook): the more view writes the line's sentence under them.
local LINE_INFO: { [string]: boolean } = {
	resourceOnHit = true,
	dotPower = true,
	killHeal = true,
	thorns = true,
	manaOnHit = true,
	executioner = true,
	lastStand = true,
	cooldownReduction = true,
	vs_humanoid = true,
	vs_elemental = true,
	res_humanoid = true,
	res_elemental = true,
}

-- "5,0–8,0%": the range of a line in the number style of its text (`bonus.<id>` says whether a "%" follows).
local function rangeOf(lang: string, id: string, low: number, high: number): string
	local def = Bonuses.get(id)
	local places = if def then def.decimals else 0
	local function f(value: number): string
		return if places == 0 then tostring(math.floor(value + 0.5)) else decimal(value, places, lang)
	end
	local probe = Locale.T(`bonus.{id}`, { v = "\u{1}" }, lang)
	local pct = string.find(probe, "\u{1}%", 1, true) ~= nil
	return `{f(low)}–{f(high)}{if pct then "%" else ""}`
end

-- The range line under a rolled line: "range 5,0–8,0% · quality 73%" (nil for a named item's fixed lines).
local function rangeLine(item: ItemInstance, ref: DetailRef, lang: string): string?
	if ref.kind ~= "bonus" then
		return nil
	end
	local bonus = ref :: { kind: "bonus", id: string, v: number, quality: number?, rerolled: boolean? }
	local itemDef = Items.get(item.id)
	if not itemDef or itemDef.fixedBonuses then
		return nil
	end
	local low, high = ItemRoll.bonusRange(bonus.id, item.ilvl, item.rarity)
	-- S87: the range of a two-handed line as its shown value (x twoHandedBonusMul), as the details panel did
	local lineMul = ItemRoll.lineMultiplier(item, bonus.id)
	local q = bonus.quality or ItemRoll.bonusQuality(bonus.id, bonus.v / lineMul, item.ilvl, item.rarity)
	return Locale.T("tooltip.more.range", {
		range = rangeOf(lang, bonus.id, low * lineMul, high * lineMul),
		q = math.floor(math.clamp(q, 0, 1) * 100 + 0.5),
	}, lang)
end

-- "DPS 43,4 = damage 31 × speed 1,40/s (−0,10)": how the weapon's DPS is made (TooltipModel.dps: the higher damage
-- kind times the attacks per second), the speed with its change against the worn weapon.
local function dpsLine(
	weapon: { dmg: number, mdmg: number, speed: number },
	worn: ItemCompare.Worn?,
	lang: string
): string
	local magic = weapon.mdmg > weapon.dmg
	local was = if worn then worn.weapon else nil
	local change = ""
	if was then
		local delta = deltaOf({ deltaPart(weapon.speed, was.speed, 2, "", lang) }, false, lang)
		change = " " .. delta
	end
	return Locale.T(if magic then "tooltip.more.dpsMagic" else "tooltip.more.dps", {
		dps = decimal(TooltipModel.dps(weapon), 1, lang),
		dmg = if magic then weapon.mdmg else weapon.dmg,
		speed = decimal(weapon.speed, 2, lang),
		change = change,
	}, lang)
end

-- What the trait does, in full (`trait.<id>.info`, the details panel's text), with the item's power.
local function traitInfo(item: ItemInstance, traitId: string, lang: string): string?
	local key = `trait.{traitId}.info`
	if not ItemTraits.get(traitId) or not Locale.has(key, lang) then
		return nil
	end
	local roll = ItemRoll.trait(item)
	local power = if roll and roll.id == traitId then roll.power else ItemRoll.traitPower(item.rarity, item.up)
	local args: { [string]: any } = TooltipModel.traitArgs(traitId, power, lang)
	args.dot = pvpRange(Combat.pvp.dot, lang)
	args.frost = fraction(Combat.pvp.frostbite, lang)
	return Locale.T(key, args, lang)
end

-- The compact tooltip made from the full one (`full` = buildFull's lines): it keeps COMPACT_KEEP and every statistic
-- with its change (owner 2026-12-09: never "+N more"), folds the weapon's main value and the trait into one line each
-- and the skill effects into one line of names, and cuts the material uses. With `more` it is the "more" view: the
-- same lines, each followed by what MORE_SKIP's note lists, and the whole text of shortened lines. The hint line
-- ("Alt: details" / "More ›"; "Less ▼" ends the more view on touch) shows only when the more view adds something and
-- the caller says the input.
function TooltipModel.compactOf(full: { Line }, item: ItemInstance, c: Ctx, lang: string, more: boolean?): { Line }
	local b = builder()
	local extra = false -- the more view adds a line
	local itemDef = Items.get(item.id)
	local worn = if itemDef then wornOf(item, itemDef, c) else nil
	local i = 1
	-- a line only the more view shows: added there, here it only says that there is more
	local function moreOnly(role: string, text: string, tone: Tone?, opts: { [string]: any }?)
		extra = true
		if more then
			b.add(role, text, tone or "muted", opts or { size = "small" })
		end
	end
	-- owner 2026-11-10: a line over COMPACT_LINE shows its `short` text here, the whole one in the more view
	local function shortened(line: Line): Line
		if not line.short then
			return line
		end
		extra = true
		local copy = table.clone(line)
		if not more then
			copy.text = line.short :: string
		end
		copy.short = nil
		return copy
	end
	local function plainCopy(line: Line): Line
		local copy = table.clone(line)
		copy.detail = nil -- 2026-12-09: no details panels, the more view says it in place
		copy.split = nil
		copy.refs = nil
		copy.hooks = nil
		return copy
	end
	while i <= #full do
		local line = full[i]
		local role = line.role
		-- "cannot be sold" only matters at a merchant or in a shop (red)
		if COMPACT_KEEP[role] or (role == "noSell" and (c.merchantOpen or c.shopEntry ~= nil)) then
			table.insert(b.lines, plainCopy(shortened(line)))
		elseif role == "bind" then
			-- owner 2026-10-31: bound / binds when equipped joins the rarity line ("Heroiczny · +3 · Wiąże się po
			-- założeniu"), so the short view keeps its line count
			local merged = false
			for n = #b.lines, 1, -1 do
				if b.lines[n].role == "rarity" then
					local copy = table.clone(b.lines[n])
					copy.text ..= ` · {line.text}`
					b.lines[n] = copy
					merged = true
					break
				end
			end
			if not merged then
				table.insert(b.lines, line)
			end
		elseif line.main then
			-- owner 2026-12-15: the main rows (damage, armour, DPS) in the same columns as the statistics; the attacks per
			-- second only in the more view's DPS line
			if role ~= "speed" then
				table.insert(b.lines, plainCopy(line))
				if line.split then
					moreOnly("split", line.split)
				end
				local weapon = if role == "dps" then ItemRoll.itemStats(item).weapon else nil
				if weapon then
					moreOnly("dpsBreak", dpsLine(weapon, worn, lang))
				end
			end
		elseif STAT_ROLES[role] then
			-- every statistic with its change, in the full order (owner 2026-12-09: "show all the stats"); the more
			-- view puts under each row its split, each rolled line's range and what a hook line does
			while i <= #full and STAT_ROLES[full[i].role] and not full[i].main do
				local row = full[i]
				if row.role ~= "gap" then
					table.insert(b.lines, plainCopy(row))
					if row.split then
						moreOnly("split", row.split)
					end
					for _, ref in (row.refs or {}) :: { DetailRef } do
						local range = rangeLine(item, ref, lang)
						if range then
							moreOnly("range", range)
						end
						local bonus =
							ref :: { kind: "bonus", id: string, v: number, quality: number?, rerolled: boolean? }
						if LINE_INFO[row.statKey or ""] and bonus.kind == "bonus" then
							moreOnly("lineInfo", bonusText(lang, bonus.id, bonus.v))
						end
					end
				end
				i += 1
			end
			i -= 1
			if itemDef and itemDef.fixedBonuses then
				moreOnly("fixedNote", Locale.T("tooltip.more.fixed", nil, lang))
			end
		elseif role == "traitName" then
			-- "◆ Fencing · 10%: counter after a blow"
			local ref = line.detail
			local def = if ref and ref.kind == "trait" then ItemTraits.get(ref.id) else nil
			local nextLine = full[i + 1]
			local text = if nextLine and nextLine.role == "trait" then nextLine.text else ""
			local name = if def then Locale.T(def.nameKey, nil, lang) else TooltipModel.plain(line.text)
			b.add(
				"traitShort",
				if text ~= "" then `{ItemTraits.ICON} <b>{name}</b> · {text}` else `{ItemTraits.ICON} <b>{name}</b>`,
				"trait",
				{ hex = ItemTraits.COLOR }
			)
			if nextLine and nextLine.role == "trait" then
				i += 1
			end
			local info = if def and ref then traitInfo(item, ref.id, lang) else nil
			if info then
				moreOnly("traitInfo", info)
			end
		elseif role == "fxTitle" then
			-- 2026-10-31 (Studio check: a mythic tooltip ran past 14 lines): every skill effect in one line, by name in
			-- its tier's colour ("Lodowe Odpryski · Lodowy Wir"), another class's muted with "(works for: Mage)"; what
			-- each does follows in the more view
			local parts: { string } = {}
			local infos: { string } = {}
			local tier: Tier? = nil
			while i <= #full and STAT_FX[full[i].role] do
				local title = full[i]
				if title.role == "fxTitle" then
					local ref = title.detail
					local def = if ref and ref.kind == "effect" then ItemEffects.resolve(ref.id) else nil
					local name = if def then Locale.T(def.nameKey, nil, lang) else TooltipModel.plain(title.text)
					local hex = title.hex or Rarities.get(Rarities.LEGENDARY).textHex
					local other: string? = nil
					local does: { string } = {}
					local j = i + 1
					while
						j <= #full and (full[j].role == "fx" or full[j].role == "fxPool" or full[j].role == "fxClass")
					do
						if full[j].role == "fxClass" then
							other = full[j].text
						elseif full[j].role == "fx" then
							table.insert(does, full[j].text)
						end
						j += 1
					end
					i = j - 1
					table.insert(
						parts,
						if other
							then `<font color="{UiPalette.paper.textMuted}"><b>{name}</b> {other}</font>`
							else `<font color="{hex}"><b>{name}</b></font>`
					)
					if #does > 0 then
						table.insert(infos, `<b>{name}</b>: {table.concat(does, " ")}`)
					end
					tier = if title.tier == "mythic" or tier == "mythic" then "mythic" else title.tier :: Tier?
				end
				i += 1
			end
			i -= 1
			b.add("fxShort", table.concat(parts, " · "), "dark", { tier = tier })
			for _, info in infos do
				moreOnly("fxInfo", info)
			end
		elseif role == "use" then
			-- material uses: the first ones, the rest counted (all of them in the more view)
			local uses: { Line } = {}
			while i <= #full and full[i].role == "use" do
				table.insert(uses, full[i])
				i += 1
			end
			i -= 1
			local shown = if #uses <= TooltipModel.COMPACT_USES + 1 or more then #uses else TooltipModel.COMPACT_USES
			for n = 1, shown do
				table.insert(b.lines, plainCopy(shortened(uses[n])))
			end
			if shown < #uses then
				moreLine(b, #uses - shown, lang)
				extra = true
			end
		elseif not MORE_SKIP[role] then
			-- the full view's own lines (element, rarity bonus, description, "Replaces", item level, rerolls, look)
			extra = true
			if more then
				table.insert(b.lines, plainCopy(line))
			end
		end
		i += 1
	end
	if extra and c.input then
		if not more then
			local text = if c.input == "touch"
				then Locale.T("ui.details.more", nil, lang)
				else Locale.T("tooltip.more.mouse", { key = c.detailsKey or "Alt" }, lang)
			b.add("moreHint", text, if c.input == "touch" then "bonus" else "muted", { size = "small" })
		elseif c.input == "touch" then
			b.add("lessHint", Locale.T("ui.details.less", nil, lang), "bonus", { size = "small" })
		end
	end
	return b.lines
end

-- HUD R02 dymki (R01 audit P2): the verdict on the tooltip's top edge, from the same call as the "Better item" card
-- (LootComfortController: ItemScore.isUpgrade against ItemScore.replaced, i.e. the item of the slot; a two-hander
-- against the weapon, not the off-hand it also takes off). "better" = that card would show it; "worse" = the worn item
-- scores more than UPGRADE_MARGIN over it; "same" in between. nil: no comparison (ctx.compare empty, another class,
-- not equipment, the item itself) or a level the character does not have yet (the card skips those too).
local function verdictOf(item: ItemInstance, def: ItemDef?, ctx: Ctx?): Verdict?
	local c: Ctx = ctx or {}
	local d = def or Items.get(item.id)
	if not d or d.category ~= "equipment" or not d.slot or not c.class then
		return nil
	end
	if not wornOf(item, d, c) then
		return nil
	end
	local level = c.level or math.huge
	if ItemRoll.requiredLevel(item) > level then
		return nil
	end
	local equipped: ItemInstance? = nil
	local compare: { ItemInstance } = c.compare or {}
	for _, other in compare do
		local otherDef = Items.get(other.id)
		if otherDef and otherDef.slot == d.slot then
			equipped = other
			break
		end
	end
	local score: ItemScore.Context = c.score or { classId = c.class :: string, level = c.level, pathId = c.pathId }
	if ItemScore.isUpgrade(item, equipped, score, level) then
		return "better"
	end
	if equipped and ItemScore.score(equipped, score) > ItemScore.score(item, score) * ItemWeights.UPGRADE_MARGIN then
		return "worse"
	end
	return "same"
end
TooltipModel.verdict = verdictOf

-- Builds the tooltip lines of `item` (def defaults to Items.get(item.id)): the full view, or with ctx.view "compact"
-- the short one and with "more" the short one with what it lacks (TooltipModel.compactOf; the client's two views since
-- 2026-12-09). ctx.view "full" on touch ends with "Less ▼" (role lessHint) too (tests, the admin dump).
function TooltipModel.build(item: ItemInstance, def: ItemDef?, ctx: Ctx?): Model
	local c: Ctx = ctx or {}
	local lang = c.lang or Locale.getLanguage()
	local model = buildFull(item, def, c, lang)
	local verdict: Verdict? = verdictOf(item, def, c)
	if c.view == "compact" or c.view == "more" then
		return { lines = TooltipModel.compactOf(model.lines, item, c, lang, c.view == "more"), verdict = verdict }
	end
	model.verdict = verdict
	if c.view == "full" and c.input == "touch" and #model.lines > 3 then
		table.insert(model.lines, {
			kind = "text",
			role = "lessHint",
			text = Locale.T("ui.details.less", nil, lang),
			tone = "bonus",
			size = "small",
		})
	end
	return model
end

-- Details panel (S68, STATY 11) ------------------------------------------------------------------------------

-- The number behind a cap reference; nil when the key is unknown (tooltip.spec keeps every reference resolvable).
function TooltipModel.capValue(ref: Types.CapRef): number?
	local value: any = nil
	if ref.source == "stat" then
		local def = Stats.get(ref.key)
		value = def and def.cap
	elseif ref.source == "combat" then
		value = (Combat :: any)[ref.key]
	elseif ref.source == "category" then
		value = BuffCategories.caps[ref.key]
	elseif ref.source == "luck" then
		value = (Luck :: any)[ref.key]
	end
	return if type(value) == "number" then value else nil
end

-- Cap text: stats format like the Character window, everything else as a percentage.
local function capText(ref: Types.CapRef, lang: string): string?
	local cap = TooltipModel.capValue(ref)
	if not cap then
		return nil
	end
	if ref.source == "stat" then
		return formatStat(ref.key, cap, lang)
	end
	return traitNumber(cap, lang) .. "%"
end

-- The cap of a bonus line: its capRef, else the cap of its stat in Data/Stats.
local function bonusCap(def: Bonuses.BonusDef, lang: string): string?
	if def.capRef then
		return capText(def.capRef, lang)
	end
	local stat = def.stat and (ALIASES[def.stat] or def.stat)
	local statDef = stat and Stats.get(stat)
	if statDef and statDef.cap then
		return formatStat(statDef.id, statDef.cap, lang)
	end
	return nil
end

local function effectOf(def: Bonuses.BonusDef): string
	local effect = def.hook or def.stat or def.id
	return ALIASES[effect] or effect
end

-- "Better item" counts the line at half (Data/ItemWeights: situational hook or prefix).
local function situational(def: Bonuses.BonusDef): boolean
	local hook = def.hook
	if not hook then
		return false
	end
	local weight = ItemWeights.hooks[hook]
	if weight then
		return weight.situational == true
	end
	for prefix, w in ItemWeights.prefixHooks do
		if string.sub(hook, 1, #prefix) == prefix then
			return w.situational == true
		end
	end
	return false
end

local function valueText(def: Bonuses.BonusDef, value: number, lang: string): string
	return if def.decimals == 0 then tostring(math.floor(value + 0.5)) else decimal(value, def.decimals, lang)
end

local function bonusDetails(item: ItemInstance, id: string, v: number, quality: number?, lang: string): Details
	local def = Bonuses.get(id)
	if not def then
		return { title = id, tier = "regular", rows = {} }
	end
	local rows: { DetailRow } = {}
	local cap = bonusCap(def, lang)
	local mode = def.pvp or "same"
	-- 2026-12-15 pvp_balans: hits and ticks show the range by level (Combat.pvp level multiplier), halves their own
	local pvpText = if mode == "ticks"
		then pvpRange(Combat.pvp.dot, lang)
		elseif mode == "half" then fraction((Combat.pvp :: any)[effectOf(def)] or Combat.pvpModifier, lang)
		else pvpRange(Combat.pvpModifier, lang)
	local args: { [string]: any } = {
		cap = cap or "",
		pvp = pvpText,
		threshold = math.floor(Combat.lowHpFraction * 100 + 0.5),
		gap = traitNumber(Combat.resourceOnHitGap, lang),
	}

	-- does
	local param = def.param and Bonuses.params[def.param]
	local does: string
	if param and def.of then
		local key = if param.over == "family"
			then (if param.prefix == "vs_" then "bonusInfo.vsFamily" else "bonusInfo.resFamily")
			else (if param.prefix == "vs_" then "bonusInfo.vsClass" else "bonusInfo.resClass")
		args.family = if param.over == "family" then Locale.T(`family.{def.of}`, nil, lang) else nil
		args.class = if param.over == "class" then className(def.of, lang) else nil
		does = Locale.T(key, args, lang)
	else
		local key = `bonusInfo.{effectOf(def)}`
		if Locale.has(key, lang) then
			does = Locale.T(key, args, lang)
		else
			local stat = statName(lang, def.stat or def.id)
			local shown = valueText(def, v, lang)
			if def.mode == "pct" then
				does = Locale.T("tooltip.detail.statPct", { stat = stat, v = shown }, lang)
			else
				does = Locale.T(
					"tooltip.detail.statAdd",
					{ stat = stat, v = if def.percent then shown .. "%" else shown },
					lang
				)
			end
		end
	end
	table.insert(rows, { role = "does", text = does, tone = "dark" })

	-- range
	local itemDef = Items.get(item.id)
	if itemDef and itemDef.fixedBonuses then
		table.insert(rows, { role = "range", text = Locale.T("tooltip.detail.fixed", nil, lang), tone = "muted" })
	else
		local low, high = ItemRoll.bonusRange(id, item.ilvl, item.rarity)
		-- S87: the range of a two-handed line as its shown value (x twoHandedBonusMul); quality from the saved roll
		local lineMul = ItemRoll.lineMultiplier(item, id)
		low, high = low * lineMul, high * lineMul
		local q = quality or ItemRoll.bonusQuality(id, v / lineMul, item.ilvl, item.rarity)
		table.insert(rows, {
			role = "range",
			text = Locale.T("tooltip.detail.range", {
				min = valueText(def, low, lang),
				max = valueText(def, high, lang),
				q = math.floor(math.clamp(q, 0, 1) * 100 + 0.5),
			}, lang),
			tone = "muted",
		})
	end

	if cap then
		table.insert(rows, { role = "cap", text = Locale.T("tooltip.detail.cap", { cap = cap }, lang), tone = "muted" })
	end
	table.insert(
		rows,
		{ role = "pvp", text = Locale.T(`tooltip.detail.pvp.{mode}`, { pvp = args.pvp }, lang), tone = "muted" }
	)
	if situational(def) then
		table.insert(
			rows,
			{ role = "situational", text = Locale.T("tooltip.detail.situational", nil, lang), tone = "muted" }
		)
	end
	return { title = bonusText(lang, id, v), tier = def.tier, rows = rows }
end

-- Path nodes whose passive hooks strengthen a trait (ItemTraits nodeHooks), in path and row order. `paths` is
-- Data/Paths.list in the game (tests pass their own).
function TooltipModel.traitNodes(
	traitId: string,
	paths: { any },
	owned: { [string]: number }?,
	lang: string
): { TraitNode }
	local def = ItemTraits.get(traitId)
	local hooks: { string } = if def and def.nodeHooks then def.nodeHooks else {}
	local out: { TraitNode } = {}
	if #hooks == 0 then
		return out
	end
	local have: { [string]: number } = owned or {}
	for _, path in paths do
		for _, row in path.rows or {} do
			for _, node in row.nodes or {} do
				local nodeHooks = node.passive and node.passive.hooks
				local match = false
				if nodeHooks then
					for _, hook in hooks do
						if nodeHooks[hook] ~= nil then
							match = true
							break
						end
					end
				end
				if match then
					table.insert(out, {
						path = Locale.T(path.nameKey, nil, lang),
						node = Locale.T(node.nameKey, nil, lang),
						nodeId = node.id,
						owned = (have[node.id] or 0) > 0,
					})
				end
			end
		end
	end
	return out
end

local function traitDetails(item: ItemInstance, traitId: string, c: Ctx, lang: string): Details
	local def = ItemTraits.get(traitId)
	if not def then
		return { title = traitId, tier = "trait", rows = {} }
	end
	local roll = ItemRoll.trait(item)
	local power = if roll and roll.id == traitId then roll.power else ItemRoll.traitPower(item.rarity, item.up)
	local args: { [string]: any } = TooltipModel.traitArgs(traitId, power, lang)
	args.dot = pvpRange(Combat.pvp.dot, lang)
	args.frost = fraction(Combat.pvp.frostbite, lang)
	local rows: { DetailRow } = {}
	table.insert(rows, { role = "does", text = Locale.T(`trait.{traitId}.info`, args, lang), tone = "dark" })
	table.insert(
		rows,
		{ role = "growth", text = Locale.T("tooltip.detail.traitPower", { power = decimal(power, 2, lang) }, lang) }
	)
	-- Full Draw: the bonus with the equipped weapon's speed (the server uses the same Traits.drawBonus).
	local main = c.mainHand
	local weapon = main and ItemRoll.itemStats(main).weapon
	if def.hook == "traitFullDraw" and main and weapon then
		local bonus = Traits.drawBonus(def.value * power, weapon.speed)
		table.insert(rows, {
			role = "weapon",
			text = Locale.T("tooltip.detail.quiverMain", {
				weapon = ItemName.get(lang, main.id, main.up, ItemRoll.elementOf(main)),
				v = traitNumber(bonus, lang),
			}, lang),
		})
	end
	local cap = def.capRef and capText(def.capRef, lang)
	if cap then
		table.insert(rows, { role = "cap", text = Locale.T("tooltip.detail.cap", { cap = cap }, lang), tone = "muted" })
	end
	local pvpKey = `trait.{traitId}.pvp`
	local pvp = if Locale.has(pvpKey, lang)
		then Locale.T(pvpKey, args, lang)
		elseif def.pvp <= 0 then Locale.T("tooltip.detail.pvp.none", nil, lang)
		elseif def.pvp >= 1 then Locale.T(
			"tooltip.detail.pvp.same",
			{ pvp = pvpRange(Combat.pvpModifier, lang) },
			lang
		)
		else Locale.T("tooltip.detail.pvp.mul", { mul = fraction(def.pvp, lang) }, lang)
	table.insert(rows, { role = "pvp", text = pvp, tone = "muted" })
	local nodes = TooltipModel.traitNodes(traitId, PathData.list, c.nodes, lang)
	if #nodes > 0 then
		local names: { string } = {}
		for _, node in nodes do
			local text = `{node.node} ({node.path})`
			table.insert(names, if node.owned then `<b>{text}</b>` else text)
		end
		table.insert(
			rows,
			{ role = "nodes", text = Locale.T("tooltip.detail.nodes", { list = table.concat(names, ", ") }, lang) }
		)
	end
	return { title = Locale.T(def.nameKey, nil, lang), tier = "trait", rows = rows }
end

-- S134g (F1): the details of a skill effect: what it does, the skill it changes, that it works with breakpoints and
-- nodes, that the same effect from two items works once, and the class it works for.
local function effectDetails(id: string, lang: string): Details
	local def = ItemEffects.resolve(id)
	if not def then
		return { title = id, tier = "legendary", rows = {} }
	end
	local args = ItemEffects.lineArgs(def, lang)
	return {
		title = Locale.T(def.nameKey, nil, lang),
		tier = def.tier,
		rows = {
			{ role = "does", text = ItemEffects.line(def, lang), tone = "dark" },
			{
				role = "skill",
				text = Locale.T("tooltip.details.fx.skill", { skill = args.skill }, lang),
				tone = "dark",
			},
			{ role = "works", text = Locale.T("tooltip.details.fx.works", nil, lang), tone = "muted" },
			{ role = "once", text = Locale.T("tooltip.details.fx.once", nil, lang), tone = "muted" },
			{
				role = "class",
				text = Locale.T("tooltip.details.fx.class", { class = className(def.class, lang) }, lang),
				tone = "muted",
			},
		},
	}
end

-- The details of one row of `item`'s tooltip (a bonus line, the trait or a skill effect): what it does, its range, cap
-- and PvP rule.
function TooltipModel.details(item: ItemInstance, ref: DetailRef, ctx: Ctx?): Details
	local c: Ctx = ctx or {}
	local lang = c.lang or Locale.getLanguage()
	if ref.kind == "trait" then
		return traitDetails(item, ref.id, c, lang)
	elseif ref.kind == "effect" then
		return effectDetails(ref.id, lang)
	end
	local bonus = ref :: { kind: "bonus", id: string, v: number, quality: number?, rerolled: boolean? }
	local details = bonusDetails(item, bonus.id, bonus.v, bonus.quality, lang)
	if bonus.rerolled then
		-- S134j: the locked reroll line says where it changes
		table.insert(
			details.rows,
			{ role = "reroll", text = Locale.T("tooltip.details.reroll", nil, lang), tone = "muted" }
		)
	end
	return details
end

-- Compact one-line summary for shop rows (S31 C.2), e.g. "Poz. 15 · Obr. 39 · 1,20/s · DPS 46,8".
-- Weapons: level, damage, speed, DPS; other equipment: level + main base stats; backpacks: slots + level;
-- potions / elixirs: their effect. nil when there is nothing short to say.
function TooltipModel.statLine(item: ItemInstance, def: ItemDef?, lang: string?): string?
	local language = lang or Locale.getLanguage()
	local d = def or Items.get(item.id)
	if not d then
		return nil
	end
	local parts: { string } = {}
	local required = ItemRoll.requiredLevel(item)
	if d.category == "equipment" then
		table.insert(parts, Locale.T("itemLine.level", { level = required }, language))
		local stats = ItemRoll.itemStats(item)
		local w = stats.weapon
		if w then
			if w.dmg > 0 then
				table.insert(parts, Locale.T("itemLine.dmg", { dmg = w.dmg }, language))
			end
			if w.mdmg > 0 then
				table.insert(parts, Locale.T("itemLine.mdmg", { mdmg = w.mdmg }, language))
			end
			table.insert(parts, Locale.T("itemLine.speed", { speed = decimal(w.speed, 2, language) }, language))
			table.insert(parts, Locale.T("itemLine.dps", { dps = decimal(TooltipModel.dps(w), 1, language) }, language))
		else
			local keys = {}
			for stat in stats.base do
				table.insert(keys, stat)
			end
			table.sort(keys)
			for _, stat in keys do
				table.insert(
					parts,
					Locale.T(
						"itemLine.stat",
						{ stat = statName(language, stat), value = formatStat(stat, stats.base[stat], language) },
						language
					)
				)
			end
		end
	elseif d.category == "backpack" then
		table.insert(parts, Locale.T("itemLine.capacity", { capacity = d.capacity or 0 }, language))
		if required > 1 then
			table.insert(parts, Locale.T("itemLine.level", { level = required }, language))
		end
	else
		local use = d.use
		if use and use.kind == "potion" and use.resource then
			return Locale.T(`tooltip.restores.{use.resource}`, { amount = Format.number(use.amount or 0) }, language)
		elseif use and use.kind == "fullElixir" then
			return Locale.T("tooltip.fullElixir.effect", nil, language)
		elseif use and use.kind == "strange" and use.target and Experiments.get(use.target) then
			return Locale.T(`cauldron.fx.{use.target}`, nil, language)
		elseif use and use.kind == "elixir" and use.target then
			return Locale.T(
				"tooltip.elixir",
				{ stat = statName(language, use.target), value = Blessings.ELIXIR_VALUE },
				language
			)
		elseif use and use.kind == "oil" and use.target then
			return oilEffect(language, use.target)
		end
		return nil
	end
	return table.concat(parts, " · ")
end

-- Plain text of a line (rich text tags removed), for the admin dump and tests.
function TooltipModel.plain(text: string): string
	return (string.gsub(text, "<[^>]+>", ""))
end

return TooltipModel
