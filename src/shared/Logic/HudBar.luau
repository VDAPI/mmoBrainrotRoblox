--!strict
-- Owner 2026-12-07 ("you have to dig very deep to get anywhere; more icons, so skills or anything opens faster from
-- the main screen; they must not cover the boss's / monster's health bar; a dropdown can hold some views and the view
-- adjusts by itself"): the HUD bar over the minimap holds the player's pinned views (an ordered list of ids, saved per
-- account as `account.settings.hudBar` through SetSetting "hudBar"), then a "⋯" button whose dropdown lists the rest.
-- A right click (a long press on touch) on any icon, on the bar or in the dropdown, pins or unpins it. The pinned
-- icons that do not fit the bar's room (Logic/HudZones.menuSpace: from the target band's right edge to the screen's
-- margin, so the bar never meets the boss bar, the target frame or the minimap) move into the dropdown on their own.
-- Every view is still a tile of the game menu (Logic/HudMenu) or one of its six core buttons; nothing is hidden for
-- good. Pure (Lune): tests/hudbar.spec.
-- Owner 2026-12-09 ("zbyt duży limit ikonek i po dodawaniu kolejnych się nie dodają następne; zrób większy limit
-- i żeby sensownie się przesuwały"): the pinned views that pass the first row wrap into a second row under it, left of
-- the minimap (HudBar.rows; its room is Logic/HudZones.menuSpace2), and only what fits neither row goes behind the
-- "⋯". The gear ("menu") opens the settings window (the tile menu is gone), so "settings" is no view of its own.
-- Owner 2026-12-16 ("more than 6 slots, fold and unfold the icons, only the most useful on by default; now all are on
-- and only 6 show"): the setting is a versioned record `{ v = VERSION, pins, folded }` (HudBar.read); anything saved
-- before it (a bare list, often every view pinned by the old default) reads as DEFAULT until the player changes the
-- belt, which saves the record, so the migration runs once and the player's later choices stay. Up to BELT_MAX pins,
-- in as many as the screen's two rows hold (Logic/HudZones.beltRows); the chevron folds the belt to ☰ and the gear.

local HudMenu = require("./HudMenu")

local HudBar = {}

-- Every view the bar can hold: the six core buttons of Logic/HudMenu.BAR (the gear "menu" opens the settings) and every
-- tile of the game menu (the dropdown lists the unpinned ones in this order).
local views: { string } = {}
for _, id in HudMenu.BAR do
	table.insert(views, id)
end
for _, id in HudMenu.TILES do
	table.insert(views, id)
end
HudBar.VIEWS = table.freeze(views)

-- Ids a saved bar may still hold from before, read as today's view (2026-12-09: "settings" became the gear "menu").
local LEGACY: { [string]: string } = { settings = "menu" }

-- The pinned views of an account without a saved bar (and after a reset): the most used windows first (the backpack
-- with the character's equipment and statistics, the skills, the journal, the world map), the party and the guild.
-- HUD R02 (owner question 6, hud.minimapa P1): six views; the ☰ (every other view) and the gear stand after them on
-- their own, so neither the Dragon Shop nor the gear is a default pin any more (the shop is the ☰'s "Rewards" row).
-- Owner 2026-12-16 after testing R02 ("too many icons in the top right corner and I do not know how to hide some; I
-- want them bigger, the ones I do not need under the three dots"): four views by default (the backpack, the skills,
-- the journal, the world map), everything else under the ☰, where each row has a "show on the belt" switch.
HudBar.DEFAULT = table.freeze({ "inventory", "skills", "quests", "map" })
-- Owner 2026-12-16: at most this many pinned views stand on the belt (the ☰ and the gear besides; was 6 until the
-- belt wrapped into its second row); a pin past it, or past what the screen's rows hold, is refused (HudBar.toggle).
HudBar.BELT_MAX = 12

-- Owner 2026-12-16: the version of the saved record; a setting without it is from before (HudBar.read).
HudBar.VERSION = 2

export type Saved = { v: number, pins: { string }, folded: boolean? }

-- HUD R02 (P6): the gear (the settings window) always stands last on the belt, after the ☰; it is never a pin of its
-- own (a bar saved with it keeps it in the list, the belt skips it: HudBar.beltPins).
HudBar.GEAR = "menu"

-- HUD R02 (hud.minimapa, the ☰ list): its groups in order and the group of every view but the gear.
HudBar.GROUPS = table.freeze({ "character", "social", "rivalry", "rewards" })
HudBar.GROUP_OF = table.freeze({
	inventory = "character",
	skills = "character",
	quests = "character",
	map = "character",
	mounts = "character",
	wardrobe = "character",
	emotes = "character",
	guild = "social",
	party = "social",
	friends = "social",
	mail = "social",
	arena = "rivalry",
	rankings = "rivalry",
	bloodmoon = "rivalry",
	achievements = "rivalry",
	premium = "rewards",
	season = "rewards",
	login = "rewards",
	vip = "rewards",
	vipRecall = "rewards",
	whatsnew = "rewards",
} :: { [string]: string })

-- At most this many ids in a saved bar (every view fits).
HudBar.MAX = #views

-- A touch held this long (seconds) on an icon pins or unpins it instead of opening it.
HudBar.HOLD = 0.55

-- A phone's drawer (Hud/init, three icons to a row): at most this many cells, the "⋯" among them.
HudBar.PHONE_SLOTS = 9

local KNOWN: { [string]: boolean } = {}
for _, id in views do
	KNOWN[id] = true
end

function HudBar.isView(id: any): boolean
	return type(id) == "string" and KNOWN[id] == true
end

-- Server validator of the setting: an array of distinct known view ids, at most MAX ({} = the default bar).
function HudBar.valid(value: any): boolean
	if type(value) ~= "table" then
		return false
	end
	local n = #value
	if n > HudBar.MAX then
		return false
	end
	local seen: { [string]: boolean } = {}
	local count = 0
	for key, id in value do
		count += 1
		if type(key) ~= "number" or key ~= math.floor(key) or key < 1 or key > n then
			return false
		end
		if not HudBar.isView(id) or seen[id] then
			return false
		end
		seen[id] = true
	end
	return count == n
end

-- The pinned views of a saved setting in order: unknown and repeated ids are dropped; no setting, an empty list or
-- anything that is not a list reads as DEFAULT.
function HudBar.pinned(saved: any): { string }
	local out: { string } = {}
	if type(saved) == "table" then
		local seen: { [string]: boolean } = {}
		-- one more than MAX: a bar saved before 2026-12-09 may hold every view and "settings"
		for i = 1, math.min(#saved, HudBar.MAX + 1) do
			local id = saved[i]
			if type(id) == "string" and LEGACY[id] then
				id = LEGACY[id]
			end
			if HudBar.isView(id) and not seen[id] then
				seen[id] = true
				table.insert(out, id)
			end
		end
	end
	if #out == 0 then
		return table.clone(HudBar.DEFAULT :: { string })
	end
	return out
end

function HudBar.isPinned(saved: any, id: string): boolean
	return table.find(HudBar.pinned(saved), id) ~= nil
end

-- How many pins the belt takes: BELT_MAX, or fewer where the screen's rows hold fewer (`cap`).
function HudBar.limit(cap: number?): number
	return math.max(0, math.min(HudBar.BELT_MAX, cap or HudBar.BELT_MAX))
end

-- Owner 2026-12-16: the belt holds its limit of pinned views already (the gear not counted; `cap`: what the screen's
-- rows hold, HudBar.limit), so another pin is refused.
function HudBar.full(saved: any, cap: number?): boolean
	local n = 0
	for _, id in HudBar.pinned(saved) do
		if id ~= HudBar.GEAR then
			n += 1
		end
	end
	return n >= HudBar.limit(cap)
end

-- A new list with `id` pinned (at the end of the bar) or unpinned. The last pinned view stays (an empty bar would
-- read as the default one); an unknown id changes nothing, nor does a pin while the belt is full (HudBar.full).
function HudBar.toggle(saved: any, id: string, cap: number?): { string }
	local list = HudBar.pinned(saved)
	if not HudBar.isView(id) then
		return list
	end
	local at = table.find(list, id)
	if at then
		if #list > 1 then
			table.remove(list, at)
		end
	elseif not HudBar.full(list, cap) then
		table.insert(list, id)
	end
	return list
end

-- Owner 2026-12-16: the pinned views and the fold of the saved setting. Only a record of this VERSION counts; a bare
-- list (the bar saved before, when the default pinned everything), an older record or nothing reads as DEFAULT,
-- unfolded: the migration of HudBar.VERSION, done once, the first change saves the record.
function HudBar.read(saved: any): ({ string }, boolean)
	if type(saved) == "table" and saved.v == HudBar.VERSION and type(saved.pins) == "table" then
		return HudBar.pinned(saved.pins), saved.folded == true
	end
	return table.clone(HudBar.DEFAULT :: { string }), false
end

-- The record to save for `pins` (read like HudBar.pinned) and the fold.
function HudBar.record(pins: any, folded: boolean?): Saved
	return { v = HudBar.VERSION, pins = HudBar.pinned(pins), folded = folded == true }
end

-- Two saved settings read the same (the same pins in order and the same fold).
function HudBar.sameSaved(a: any, b: any): boolean
	local x, fx = HudBar.read(a)
	local y, fy = HudBar.read(b)
	return fx == fy and HudBar.same(x, y)
end

-- Server validator of the setting (SetSetting "hudBar"): a record of this VERSION, its pins a valid list
-- (HudBar.valid), its fold a boolean, nothing else.
function HudBar.validSaved(value: any): boolean
	if type(value) ~= "table" or value.v ~= HudBar.VERSION or not HudBar.valid(value.pins) then
		return false
	end
	if value.folded ~= nil and type(value.folded) ~= "boolean" then
		return false
	end
	for key in value do
		if key ~= "v" and key ~= "pins" and key ~= "folded" then
			return false
		end
	end
	return true
end

-- Owner 2026-12-16: the pinned views split by what the belt's rows hold now (`cap1`, `cap2`: Logic/HudZones.beltRows):
-- the first row's, the second row's and the rest (no room on this screen; the ☰ list shows them dimmed).
function HudBar.split(pinned: { string }, cap1: number, cap2: number): ({ string }, { string }, { string })
	local row1: { string } = {}
	local row2: { string } = {}
	local rest: { string } = {}
	for i, id in pinned do
		if i <= cap1 then
			table.insert(row1, id)
		elseif i <= cap1 + cap2 then
			table.insert(row2, id)
		else
			table.insert(rest, id)
		end
	end
	return row1, row2, rest
end

-- Two settings pin the same views in the same order.
function HudBar.same(a: any, b: any): boolean
	local x, y = HudBar.pinned(a), HudBar.pinned(b)
	if #x ~= #y then
		return false
	end
	for i, id in x do
		if y[i] ~= id then
			return false
		end
	end
	return true
end

-- How many icons of `icon` px, `gap` apart, fit `width` px (never below 0).
function HudBar.slots(width: number, icon: number, gap: number): number
	if width < icon then
		return 0
	end
	return math.floor((width + gap) / (icon + gap))
end

-- The bar in `width` px: `pinned` are the pinned views shown now (in order), `others` how many unpinned views show in
-- the dropdown. Returns the pinned views on the bar, the pinned views that move into the dropdown (no room) and
-- whether the "⋯" stands at the bar's end (a dropdown with anything in it). The "⋯" always gets its cell: with no room
-- for one icon the bar holds it alone.
function HudBar.fit(
	pinned: { string },
	width: number,
	icon: number,
	gap: number,
	others: number?
): ({ string }, { string }, boolean)
	local real = HudBar.slots(width, icon, gap)
	local slots = math.max(1, real)
	local more = (others or 0) > 0 or #pinned > real
	local room = if more then slots - 1 else #pinned
	local visible: { string } = {}
	local overflow: { string } = {}
	for i, id in pinned do
		if i <= room then
			table.insert(visible, id)
		else
			table.insert(overflow, id)
		end
	end
	return visible, overflow, more
end

-- Owner 2026-12-09: the bar in two rows. The first row (`width` px, over the minimap) ends with the "⋯" while the
-- dropdown has anything in it; the pinned views it has no room for go on in the second row (`width2` px, under the first,
-- left of the minimap; 0 = none), and only what fits neither row moves into the dropdown. Returns the first row's
-- pinned views, the second row's, the ones in the dropdown and whether the "⋯" shows (as HudBar.fit).
function HudBar.rows(
	pinned: { string },
	width: number,
	width2: number,
	icon: number,
	gap: number,
	others: number?
): ({ string }, { string }, { string }, boolean)
	local real = HudBar.slots(width, icon, gap)
	local real2 = HudBar.slots(width2, icon, gap)
	local more = (others or 0) > 0 or #pinned > real + real2
	local first = if more then math.max(1, real) - 1 else real
	local row1: { string } = {}
	local row2: { string } = {}
	local overflow: { string } = {}
	for i, id in pinned do
		if i <= first then
			table.insert(row1, id)
		elseif i <= first + real2 then
			table.insert(row2, id)
		else
			table.insert(overflow, id)
		end
	end
	return row1, row2, overflow, more
end

-- HUD R02 (P6): the pinned views a belt shows: the saved bar without the gear (it has its own fixed cell).
function HudBar.beltPins(pinned: { string }): { string }
	local out: { string } = {}
	for _, id in pinned do
		if id ~= HudBar.GEAR then
			table.insert(out, id)
		end
	end
	return out
end

-- HUD R02 (P6): the belt in `width` px: the pinned views, a separator `sep` px wide, then `fixed` cells that always
-- show (the ☰ and the gear), so they never wander into a second row or a dropdown. The pinned views the first row has
-- no room for go on in the second row (`width2`, 0 = none), and what fits neither is listed under the ☰. Returns the
-- first row's views, the second row's and the rest. Owner 2026-12-16: never more than BELT_MAX views on the belt.
function HudBar.belt(
	pinned: { string },
	width: number,
	width2: number,
	icon: number,
	gap: number,
	fixed: number,
	sep: number
): ({ string }, { string }, { string })
	local room = width - fixed * (icon + gap) - sep
	local real = math.min(HudBar.slots(room, icon, gap), HudBar.BELT_MAX)
	local real2 = math.min(HudBar.slots(width2, icon, gap), HudBar.BELT_MAX - real)
	local row1: { string } = {}
	local row2: { string } = {}
	local rest: { string } = {}
	for i, id in pinned do
		if i <= real then
			table.insert(row1, id)
		elseif i <= real + real2 then
			table.insert(row2, id)
		else
			table.insert(rest, id)
		end
	end
	return row1, row2, rest
end

-- The bar's width in px for `cells` icons (the "⋯" counted).
function HudBar.width(cells: number, icon: number, gap: number): number
	if cells <= 0 then
		return 0
	end
	return cells * icon + (cells - 1) * gap
end

-- The dropdown's rows: the pinned views without room first (in the bar's order), then the unpinned shown views in
-- VIEWS order. `shown` says whether a view shows now (the tutorial's reveal, the mounts' level, the world).
function HudBar.dropdown(overflow: { string }, pinned: { string }, shown: (id: string) -> boolean): { string }
	local out = table.clone(overflow)
	for _, id in views do
		if not table.find(pinned, id) and shown(id) then
			table.insert(out, id)
		end
	end
	return out
end

return HudBar
