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

local HudMenu = require("./HudMenu")

local HudBar = {}

-- Every view the bar can hold: the six core buttons of Logic/HudMenu.BAR, every tile of the game menu and the
-- settings window (the dropdown lists the unpinned ones in this order).
local views: { string } = {}
for _, id in HudMenu.BAR do
	table.insert(views, id)
end
for _, id in HudMenu.TILES do
	table.insert(views, id)
end
table.insert(views, "settings")
HudBar.VIEWS = table.freeze(views)

-- The pinned views of an account without a saved bar (and after a reset): the most used windows first (the backpack
-- with the character's equipment and statistics, the skills, the journal, the world map), the party and the guild,
-- the Dragon Shop and the ☰. On a 1920-wide PC layer all eight stand on the bar beside the "⋯".
HudBar.DEFAULT = table.freeze({ "inventory", "skills", "quests", "map", "party", "guild", "premium", "menu" })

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
		for i = 1, math.min(#saved, HudBar.MAX) do
			local id = saved[i]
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

-- A new setting with `id` pinned (at the end of the bar) or unpinned. The last pinned view stays (an empty bar would
-- read as the default one); an unknown id changes nothing.
function HudBar.toggle(saved: any, id: string): { string }
	local list = HudBar.pinned(saved)
	if not HudBar.isView(id) then
		return list
	end
	local at = table.find(list, id)
	if at then
		if #list > 1 then
			table.remove(list, at)
		end
	else
		table.insert(list, id)
	end
	return list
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
