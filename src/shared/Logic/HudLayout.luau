--!strict
-- S156 (owner 2026-10-20: "let me move some HUD elements, the quests on the right, and make a long list scroll and the
-- window resizable"): the player's own HUD layout, saved in `account.settings.hud` (SetSetting "hud", SettingsService).
-- One entry per movable element: `x`, `y` = the top-left corner as a fraction of the screen (so a layout survives a
-- window resize), `w`, `h` = width and the highest height in virtual pixels (only for elements with `resize`). No entry
-- = the element's built-in place. Pure.
-- Owner 2026-10-21 ("the invasion covers the map, let me move it around the whole screen like the quests"): the event
-- panels (world event, world boss, Blood Moon, tournament) move the same way; their corner grip scales the whole panel
-- (`s`, a UIScale factor in the element's minS..maxS), since their height follows their content.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): a moved element never stands in the places the
-- HUD keeps for itself (`reserved`: the target band, the message zone, the PC card slot, a phone's M zone and thumb
-- zone, Logic/HudZones). A saved position whose rectangle meets one falls back to the built-in place (`usable`, read
-- by UI/HudDrag where it places a moved element and where a drag ends); `valid` does not change, so old saves load.

-- HUD R02 (owner 2026-12-15: "elementy przesuwne, da się różne rzeczy usuwać, zmniejszać, zwiększać, żeby każdy
-- dostosował GUI pod siebie"; docs/zespol/hud/R02-PLAN.md §5, package `dostosowanie`): EVERY HUD element is in
-- ELEMENTS (its default zone, whether it may hide, its scale range) and an entry may also carry `s` (a scale in
-- SCALE_MIN..SCALE_MAX, step SCALE_STEP) and `hidden` (only where `hide`), with or without a place (`x`, `y`). The
-- life bar (portrait), the action bar, the menu with ☰ and the phone's attack button never hide. The layout is kept
-- per device ("pc": PC and tablet, "phone": Logic/PhoneHud): `{ pc = { [id] = Entry }, phone = { ... } }`; an old
-- save (one flat `{ [id] = Entry }`) reads as both (`forDevice`, `normalize`) and is written back in the new form.
-- The layout editor (UI/Screens/HudEditor) keeps elements on the screen (`inside`), snaps them to the screen's edges
-- and to each other (`snap`, SNAP virtual pixels) and warns (never blocks) about elements over each other
-- (`overlaps`).

local HudStack = require("./HudStack")
local HudZones = require("./HudZones")
local PhoneHud = require("./PhoneHud")

local HudLayout = {}

export type Rect = { left: number, top: number, right: number, bottom: number }

export type Entry = { x: number?, y: number?, w: number?, h: number?, s: number?, hidden: boolean? }
export type Device = "pc" | "phone"
export type Layout = { pc: { [string]: Entry }, phone: { [string]: Entry } }
export type ElementDef = {
	resize: boolean, -- sized by `w` and `h` (the quest tracker)
	minW: number,
	maxW: number,
	minH: number,
	maxH: number,
	minS: number?, -- the scale range (`s`)
	maxS: number?,
	zone: string, -- the built-in place on PC (a Logic/HudZones place or a Logic/HudStack.ORDER id of the column)
	phone: string?, -- the built-in place on a phone (a Logic/PhoneHud place; nil: as `zone`)
	hide: boolean, -- the player may hide it
	only: Device?, -- shown on that device only
	order: number, -- the editor's lists (top down, left to right)
}

-- The scale a player gives an element (owner: 70–130%, step 5%).
HudLayout.SCALE_MIN = 0.7
HudLayout.SCALE_MAX = 1.3
HudLayout.SCALE_STEP = 0.05
-- Virtual pixels within which a dragged element snaps to an edge of the screen or of another element.
HudLayout.SNAP = 8
HudLayout.DEVICES = table.freeze({ "pc", "phone" } :: { Device })

type Spec = { zone: string, phone: string?, hide: boolean?, only: Device?, resize: boolean? }
-- A sized element (`resize`: the quest tracker) changes its width and height instead of a scale (minS = maxS = 1).
-- id -> spec, in the editor's order. `hide = false`: never hidden (life, actions, the way into the menu).
local SPECS: { { id: string, spec: Spec } } = {
	{ id = "portrait", spec = { zone = "portrait", hide = false } },
	{ id = "auto", spec = { zone = "auto" } },
	{ id = "effects", spec = { zone = "effects" } },
	{ id = "party", spec = { zone = "party", phone = "stack" } },
	{ id = "bark", spec = { zone = "bark" } },
	{ id = "target", spec = { zone = "target" } },
	{ id = "castBar", spec = { zone = "castLine", phone = "castBar" } },
	-- HUD R02 cel: the dungeon boss bar (Components/BossBar; a phone: the strip over M)
	{ id = "bossBar", spec = { zone = "bossBar", phone = "bossBar" } },
	{ id = "arena", spec = { zone = "arena", phone = "stack" } },
	{ id = "minimap", spec = { zone = "minimap" } },
	{ id = "menuBar", spec = { zone = "menuBar", phone = "menuToggle", hide = false } },
	{ id = "guide", spec = { zone = "guide", phone = "navBar" } },
	{ id = "waiting", spec = { zone = "waiting", only = "pc" } },
	{ id = "worldBoss", spec = { zone = "worldBoss", phone = "stack" } },
	{ id = "worldEvent", spec = { zone = "worldEvent", phone = "stack" } },
	{ id = "bloodMoon", spec = { zone = "bloodMoon", phone = "stack" } },
	{ id = "tourney", spec = { zone = "tourney", phone = "stack" } },
	{ id = "elite", spec = { zone = "elite", phone = "stack" } },
	{ id = "timers", spec = { zone = "timers", phone = "stack" } },
	{ id = "questTracker", spec = { zone = "questTracker", phone = "stack", resize = true } },
	{ id = "chip", spec = { zone = "chip", phone = "stack" } },
	{ id = "card", spec = { zone = "card", only = "pc" } },
	-- HUD R02 uklad-2 (WPISY komunikaty): the quiet loot feed over the card slot, for LootComfortController to bind
	-- (UI/HudSlots.bind); the editor shows only bound elements
	{ id = "lootFeed", spec = { zone = "card", only = "pc" } },
	{ id = "chat", spec = { zone = "chatEstimate" } },
	{ id = "actionBar", spec = { zone = "actionBar", phone = "skill1", hide = false } },
	{ id = "potions", spec = { zone = "actionBar", phone = "potions" } },
	{ id = "expBar", spec = { zone = "expBar" } },
	{ id = "mail", spec = { zone = "corner", phone = "mail" } },
	{ id = "pvp", spec = { zone = "corner", phone = "pvp" } },
	{ id = "attack", spec = { zone = "attack", phone = "attack", hide = false, only = "phone" } },
	{ id = "page", spec = { zone = "page", phone = "page", only = "phone" } },
	{ id = "targetButton", spec = { zone = "targetButton", phone = "targetButton", only = "phone" } },
	{ id = "sprint", spec = { zone = "sprint", phone = "sprint", only = "phone" } },
	{ id = "mount", spec = { zone = "mount", phone = "mount", only = "phone" } },
	{ id = "jump", spec = { zone = "jump", phone = "jump", only = "phone" } }, -- HUD R02 telefon: own jump button (Hud/JumpButton)
}

local elements: { [string]: ElementDef } = {}
local ids: { string } = {}
for i, item in SPECS do
	local spec = item.spec
	local resize = spec.resize == true
	elements[item.id] = table.freeze({
		resize = resize,
		-- S156: the quest tracker's size range (virtual pixels)
		minW = if resize then 240 else 0,
		maxW = if resize then 560 else 0,
		minH = if resize then 120 else 0,
		maxH = if resize then 1000 else 0,
		minS = if resize then 1 else HudLayout.SCALE_MIN,
		maxS = if resize then 1 else HudLayout.SCALE_MAX,
		zone = spec.zone,
		phone = spec.phone,
		hide = spec.hide ~= false,
		only = spec.only,
		order = i,
	} :: ElementDef)
	table.insert(ids, item.id)
end

-- Every HUD element by id (UI/HudSlots.bind, UI/HudDrag read their entries by it).
HudLayout.ELEMENTS = table.freeze(elements) :: { [string]: ElementDef }
-- The ids in the editor's order.
HudLayout.IDS = table.freeze(ids)

-- Part of an element (virtual pixels) that must stay on the screen when it is dragged off an edge.
HudLayout.KEEP = 60

local function finite(value: any): boolean
	return type(value) == "number" and value == value and value ~= math.huge and value ~= -math.huge
end

local ENTRY_KEYS = table.freeze({ x = true, y = true, w = true, h = true, s = true, hidden = true })

-- Whether `entry` is a valid entry of element `id`: a place as fractions in 0..1 (both or neither), a scale in the
-- element's range, a size only for a sized element (both, in range), `hidden` only `true` and only where it may hide.
function HudLayout.validEntry(id: any, entry: any): boolean
	local def = if type(id) == "string" then HudLayout.ELEMENTS[id] else nil
	if not def or type(entry) ~= "table" then
		return false
	end
	for key in entry do
		if not ENTRY_KEYS[key] then
			return false
		end
	end
	if (entry.x == nil) ~= (entry.y == nil) then
		return false
	end
	if entry.x ~= nil then
		if not finite(entry.x) or not finite(entry.y) or entry.x < 0 or entry.x > 1 or entry.y < 0 or entry.y > 1 then
			return false
		end
	end
	if entry.s ~= nil then
		local minS, maxS = def.minS, def.maxS
		if not minS or not maxS or not finite(entry.s) or entry.s < minS or entry.s > maxS then
			return false
		end
	end
	if entry.w ~= nil or entry.h ~= nil then
		if not def.resize or not finite(entry.w) or not finite(entry.h) then
			return false
		end
		if entry.w < def.minW or entry.w > def.maxW or entry.h < def.minH or entry.h > def.maxH then
			return false
		end
	end
	if entry.hidden ~= nil and (entry.hidden ~= true or not def.hide) then
		return false
	end
	return true
end

-- Whether `map` is a valid `{ [id] = Entry }` (known elements only, at most one entry each).
local function validMap(map: any): boolean
	if type(map) ~= "table" then
		return false
	end
	local count = 0
	for id, entry in map do
		count += 1
		if count > #HudLayout.IDS or not HudLayout.validEntry(id, entry) then
			return false
		end
	end
	return true
end

-- Whether a table is the per-device form (`pc` / `phone` keys) rather than an old flat save.
local function perDevice(value: { [any]: any }): boolean
	return value.pc ~= nil or value.phone ~= nil
end

-- Whether `value` is a layout a client may save (SettingsService "hud"): the per-device form `{ pc?, phone? }` with
-- valid entries, or an old flat `{ [id] = Entry }` (S156; still read and accepted).
function HudLayout.valid(value: any): boolean
	if type(value) ~= "table" then
		return false
	end
	if not perDevice(value) then
		return validMap(value)
	end
	for key, map in value do
		if (key ~= "pc" and key ~= "phone") or not validMap(map) then
			return false
		end
	end
	return true
end

-- The size of an element clamped to its range.
function HudLayout.clampSize(id: string, w: number, h: number): (number, number)
	local def = HudLayout.ELEMENTS[id]
	return math.clamp(w, def.minW, def.maxW), math.clamp(h, def.minH, def.maxH)
end

-- The scale of an element clamped to its range (1 for an unknown element or a scale that is no number).
function HudLayout.clampScale(id: string, s: number): number
	local def = HudLayout.ELEMENTS[id]
	if not def or not def.minS or not def.maxS or not finite(s) then
		return 1
	end
	return math.clamp(s, def.minS, def.maxS)
end

-- The scale an entry gives its element (1 without one; an old save's scale past SCALE_MIN..SCALE_MAX is clamped).
function HudLayout.scaleOf(entry: Entry?): number
	if entry and finite(entry.s) then
		return math.clamp(entry.s :: number, HudLayout.SCALE_MIN, HudLayout.SCALE_MAX)
	end
	return 1
end

-- The next scale one step up (`dir` 1) or down (-1) from `s`, on the SCALE_STEP grid, within the element's range.
function HudLayout.stepScale(id: string, s: number, dir: number): number
	local steps = math.floor((if finite(s) then s else 1) / HudLayout.SCALE_STEP + 0.5)
	local target = (steps + (if dir > 0 then 1 elseif dir < 0 then -1 else 0)) * HudLayout.SCALE_STEP
	return math.floor(HudLayout.clampScale(id, target) * 100 + 0.5) / 100
end

-- Whether the player may scale element `id` (a sized element changes its width and height instead).
function HudLayout.canScale(id: string): boolean
	local def = HudLayout.ELEMENTS[id]
	return def ~= nil and def.minS ~= nil and def.maxS ~= nil and def.maxS > def.minS
end

-- Whether the player may hide element `id`.
function HudLayout.canHide(id: string): boolean
	local def = HudLayout.ELEMENTS[id]
	return def ~= nil and def.hide
end

-- Whether element `id` shows on `device` at all (the phone's own buttons are not on a PC).
function HudLayout.onDevice(id: string, device: string): boolean
	local def = HudLayout.ELEMENTS[id]
	return def ~= nil and (def.only == nil or def.only == device)
end

-- The top-left corner (virtual pixels) of an element of width `w` on a screen of `screenW` x `screenH`, kept so that
-- at least HudLayout.KEEP pixels (and the header) stay on the screen.
function HudLayout.place(entry: Entry, w: number, screenW: number, screenH: number): (number, number)
	local x = (entry.x or 0) * screenW
	local y = (entry.y or 0) * screenH
	x = math.clamp(x, HudLayout.KEEP - w, math.max(0, screenW - HudLayout.KEEP))
	y = math.clamp(y, 0, math.max(0, screenH - HudLayout.KEEP))
	return x, y
end

-- The entry for a corner at (x, y) virtual pixels and an optional size (or scale, rounded to hundredths), as
-- fractions of the screen.
function HudLayout.entryAt(
	x: number,
	y: number,
	screenW: number,
	screenH: number,
	w: number?,
	h: number?,
	s: number?
): Entry
	local entry: Entry = {
		x = math.clamp(x / math.max(1, screenW), 0, 1),
		y = math.clamp(y / math.max(1, screenH), 0, 1),
	}
	if w and h then
		entry.w = math.floor(w + 0.5)
		entry.h = math.floor(h + 0.5)
	end
	if s then
		entry.s = math.floor(s * 100 + 0.5) / 100
	end
	return entry
end

-- Whether element `id` is a panel of the column (Logic/HudStack.ORDER), not a button or a bar.
function HudLayout.isPanel(id: string): boolean
	return table.find(HudStack.ORDER, id) ~= nil
end

-- The places of a w x h HUD layer no moved element may take, by name: PC and tablet the target band at its tallest (the
-- dungeon boss bar with an add and its effects), the message zone under it and, on PC, the card slot; a phone the target
-- frame with its M zone under it and the thumb zone.
-- Studio 2026-12-31 (a phone during an Invasion: its panel lay under the first skill and the attack button): an old
-- save, one layout for every device, gave a phone the PC's place. A `panel` (HudLayout.isPanel) also keeps off a
-- phone's right-hand buttons; the buttons themselves may stand there. Studio 2027-01-01: a tablet takes the PC's saved
-- layout, so its panels keep off its buttons too (the target button lay on the header of "Cele").
function HudLayout.reserved(w: number, h: number, touch: boolean, compact: boolean, panel: boolean?): { [string]: Rect }
	if compact then
		local left, top, right, bottom = PhoneHud.mZone(w, h)
		local target = PhoneHud.rect(PhoneHud.places(w, h).target, w, h)
		local thumb = HudZones.thumb(w, h)
		local out: { [string]: Rect } = {
			target = { left = target.left, top = target.top, right = target.right, bottom = target.bottom },
			messages = { left = left, top = top, right = right, bottom = bottom },
			thumb = { left = thumb.left, top = thumb.top, right = thumb.right, bottom = thumb.bottom },
		}
		if panel then
			local places = PhoneHud.places(w, h)
			local row, ring = PhoneHud.rect(places.targetButton, w, h), PhoneHud.rect(places.sprint, w, h)
			local half = PhoneHud.arc(h).skill / 2
			local left1 = PhoneHud.skillCenter(1, h)
			local _, top5 = PhoneHud.skillCenter(#PhoneHud.ANGLES, h)
			out.buttons = { left = row.left, top = ring.top, right = w, bottom = h }
			out.arc = { left = w + left1 - half, top = h + top5 - half, right = w, bottom = h }
		end
		return out
	end
	local out: { [string]: Rect } = {
		band = HudZones.targetBand(w, { touch = touch, bossBar = true, add = true }),
		messages = HudZones.messageZone(w, h, { touch = touch }),
	}
	if not touch then
		out.card = HudZones.cardSlot(w, h)
	elseif panel then
		local fixed = HudStack.fixed(true, w, h)
		out.buttons = { left = fixed.sprint.left, top = fixed.sprint.top, right = w, bottom = h }
		out.arc = { left = fixed.skill1.left, top = fixed.target.top, right = w, bottom = h }
	end
	return out
end

-- Whether a moved element may stand at `rect` on a w x h HUD layer: it meets none of the reserved places.
function HudLayout.usable(rect: Rect, w: number, h: number, touch: boolean, compact: boolean, panel: boolean?): boolean
	for _, r in HudLayout.reserved(w, h, touch, compact, panel) do
		local empty = r.right <= r.left or r.bottom <= r.top -- a short screen's message zone may have no height
		if
			not empty
			and rect.left < r.right
			and r.left < rect.right
			and rect.top < r.bottom
			and r.top < rect.bottom
		then
			return false
		end
	end
	return true
end

-- Owner 2026-12-08 (POPRAWKI1 #8: "moving the quests is buggy, I cannot put them where I want"): a drop on a reserved
-- place used to send the element back where it stood. It now goes to the nearest place next to the drop that meets
-- no reserved place and stays whole on the screen: the rectangle slid left, right, up or down off each place it meets
-- (two rounds, so it can clear two places), the shortest slide wins. Returns the new top-left corner, or nil when no
-- slide fits (then the element goes back). `rect` and the result are virtual pixels on a w x h layer.
HudLayout.NUDGE_GAP = 6
function HudLayout.nearestUsable(
	rect: Rect,
	w: number,
	h: number,
	touch: boolean,
	compact: boolean,
	panel: boolean?
): (number?, number?)
	if HudLayout.usable(rect, w, h, touch, compact, panel) then
		return rect.left, rect.top
	end
	local width = rect.right - rect.left
	local height = rect.bottom - rect.top
	local zones = HudLayout.reserved(w, h, touch, compact, panel)
	local gap = HudLayout.NUDGE_GAP
	local function at(x: number, y: number): Rect
		return { left = x, top = y, right = x + width, bottom = y + height }
	end
	local function onScreen(r: Rect): boolean
		return r.left >= 0 and r.top >= 0 and r.right <= w and r.bottom <= h
	end
	local best: Rect? = nil
	local bestDistance = math.huge
	local frontier: { Rect } = { rect }
	for _ = 1, 2 do
		local nextFrontier: { Rect } = {}
		for _, r in frontier do
			for _, z in zones do
				local empty = z.right <= z.left or z.bottom <= z.top
				local meets = not empty
					and r.left < z.right
					and z.left < r.right
					and r.top < z.bottom
					and z.top < r.bottom
				if meets then
					for _, moved in
						{
							at(z.left - gap - width, r.top),
							at(z.right + gap, r.top),
							at(r.left, z.top - gap - height),
							at(r.left, z.bottom + gap),
						}
					do
						local dx, dy = moved.left - rect.left, moved.top - rect.top
						local distance = math.sqrt(dx * dx + dy * dy)
						if onScreen(moved) and HudLayout.usable(moved, w, h, touch, compact, panel) then
							if distance < bestDistance then
								best, bestDistance = moved, distance
							end
						else
							table.insert(nextFrontier, moved)
						end
					end
				end
			end
		end
		frontier = nextFrontier
	end
	if best then
		return best.left, best.top
	end
	return nil, nil
end

-- One entry made valid for element `id` (nil when nothing is left of it or the element is unknown): unknown keys
-- dropped, the place clamped to 0..1 (half a place dropped), the scale clamped and rounded to hundredths (1 dropped),
-- a size clamped (only for a sized element, both or neither), `hidden` kept only where the element may hide.
function HudLayout.cleanEntry(id: string, entry: any): Entry?
	local def = HudLayout.ELEMENTS[id]
	if not def or type(entry) ~= "table" then
		return nil
	end
	local out: Entry = {}
	if finite(entry.x) and finite(entry.y) then
		out.x = math.clamp(entry.x, 0, 1)
		out.y = math.clamp(entry.y, 0, 1)
	end
	if finite(entry.s) then
		local s = math.floor(HudLayout.clampScale(id, entry.s) * 100 + 0.5) / 100
		if s ~= 1 then
			out.s = s
		end
	end
	if def.resize and finite(entry.w) and finite(entry.h) then
		local w, h = HudLayout.clampSize(id, entry.w, entry.h)
		out.w, out.h = math.floor(w + 0.5), math.floor(h + 0.5)
	end
	if entry.hidden == true and def.hide then
		out.hidden = true
	end
	return if next(out) then out else nil
end

local function cleanMap(map: any): { [string]: Entry }
	local out: { [string]: Entry } = {}
	if type(map) == "table" then
		for id, entry in map do
			if type(id) == "string" then
				(out :: any)[id] = HudLayout.cleanEntry(id, entry)
			end
		end
	end
	return out
end

-- Any saved value as the per-device form, every entry clean (HudLayout.valid of the result is always true). An old
-- flat save (S156: one layout for every device) becomes the layout of both devices.
function HudLayout.normalize(value: any): Layout
	if type(value) ~= "table" then
		return { pc = {}, phone = {} }
	end
	if not perDevice(value) then
		return { pc = cleanMap(value), phone = cleanMap(value) }
	end
	return { pc = cleanMap(value.pc), phone = cleanMap(value.phone) }
end

-- The device a HUD is laid out for: a phone (Logic/PhoneHud.compact) or anything else (PC, tablet).
function HudLayout.deviceOf(compact: boolean): Device
	return (if compact then "phone" else "pc") :: Device
end

-- The clean `{ [id] = Entry }` of `device` in a saved value.
function HudLayout.forDevice(value: any, device: string): { [string]: Entry }
	return (HudLayout.normalize(value) :: any)[device]
end

-- The clean entry of element `id` on `device` (nil: its built-in place, size and scale, shown).
function HudLayout.entryOf(value: any, device: string, id: string): Entry?
	return HudLayout.forDevice(value, device)[id]
end

-- A copy of a saved value (per-device form) with element `id` on `device` set to `entry` (nil, or an entry with
-- nothing left: back to its built-in place).
function HudLayout.setEntry(value: any, device: string, id: string, entry: Entry?): Layout
	local out = HudLayout.normalize(value)
	local map = (out :: any)[device] :: { [string]: Entry }
	(map :: any)[id] = if entry then HudLayout.cleanEntry(id, entry) else nil
	return out
end

-- A copy of a saved value with every element of `device` back to its built-in place (the other device kept).
function HudLayout.resetDevice(value: any, device: string): Layout
	local out = HudLayout.normalize(value);
	(out :: any)[device] = {}
	return out
end

-- The ids hidden on `device`, in the editor's order.
function HudLayout.hiddenIds(value: any, device: string): { string }
	local map = HudLayout.forDevice(value, device)
	local out: { string } = {}
	for _, id in HudLayout.IDS do
		local entry = map[id]
		if entry and entry.hidden then
			table.insert(out, id)
		end
	end
	return out
end

-- The top-left corner of a w x h element moved to (x, y), kept whole on a screenW x screenH layer (pinned to the
-- top-left edge when it is larger than the layer).
function HudLayout.inside(
	x: number,
	y: number,
	w: number,
	h: number,
	screenW: number,
	screenH: number
): (number, number)
	return math.clamp(x, 0, math.max(0, screenW - w)), math.clamp(y, 0, math.max(0, screenH - h))
end

-- Whether two rectangles overlap (touching edges do not).
function HudLayout.meets(a: Rect, b: Rect): boolean
	return a.left < b.right and b.left < a.right and a.top < b.bottom and b.top < a.bottom
end

-- The pairs of elements over each other, as { id, id } sorted (the editor's warning; it never blocks a save). With
-- `only`, just the pairs that hold one of those ids (the elements the player changed: the built-in HUD may stack a
-- frame in another's box).
function HudLayout.overlaps(rects: { [string]: Rect }, only: { [string]: boolean }?): { { string } }
	local list: { string } = {}
	for id in rects do
		table.insert(list, id)
	end
	table.sort(list)
	local out: { { string } } = {}
	for i = 1, #list do
		for j = i + 1, #list do
			local a, b = list[i], list[j]
			if (not only or only[a] or only[b]) and HudLayout.meets(rects[a], rects[b]) then
				table.insert(out, { a, b })
			end
		end
	end
	return out
end

-- One axis of `snap`: the shift (nearest within `threshold`) that puts the element's low edge, centre or high edge on
-- one of `lines`, and the line it lands on.
local function snapAxis(low: number, size: number, lines: { number }, threshold: number): (number, number?)
	local best, bestLine = 0, nil :: number?
	local bestDistance = threshold + 1e-6
	for _, line in lines do
		for _, edge in { low, low + size / 2, low + size } do
			local d = line - edge
			if math.abs(d) < bestDistance then
				best, bestLine, bestDistance = d, line, math.abs(d)
			end
		end
	end
	return best, bestLine
end

-- Where a dragged element whose rectangle is `rect` snaps on a screenW x screenH layer: its edges or centre within
-- `threshold` (HudLayout.SNAP) virtual pixels of the screen's edges, the HUD's margin (HudStack.MARGIN), the screen's
-- centre or the edges of `others` (touching, or HudStack.GAP apart) move onto them. Returns the new top-left corner
-- (kept whole on the screen) and the lines it snapped to (nil on an axis that did not snap), for the editor's guides.
function HudLayout.snap(
	rect: Rect,
	others: { Rect },
	screenW: number,
	screenH: number,
	threshold: number?
): (number, number, number?, number?)
	local limit = threshold or HudLayout.SNAP
	local margin, gap = HudStack.MARGIN, HudStack.GAP
	local xs = { 0, margin, screenW / 2, screenW - margin, screenW }
	local ys = { 0, margin, screenH / 2, screenH - margin, screenH }
	for _, o in others do
		for _, v in { o.left, o.right, o.left - gap, o.right + gap, (o.left + o.right) / 2 } do
			table.insert(xs, v)
		end
		for _, v in { o.top, o.bottom, o.top - gap, o.bottom + gap, (o.top + o.bottom) / 2 } do
			table.insert(ys, v)
		end
	end
	local w, h = rect.right - rect.left, rect.bottom - rect.top
	local dx, lineX = snapAxis(rect.left, w, xs, limit)
	local dy, lineY = snapAxis(rect.top, h, ys, limit)
	local x, y = HudLayout.inside(rect.left + dx, rect.top + dy, w, h, screenW, screenH)
	return x, y, lineX, lineY
end

-- A copy of a flat `{ [id] = Entry }` (one device's) with element `id` set to `entry` (nil = back to the built-in
-- place); unknown ids are dropped.
function HudLayout.with(layout: any, id: string, entry: Entry?): { [string]: Entry }
	local out: { [string]: Entry } = {}
	if type(layout) == "table" then
		for k, v in layout do
			if HudLayout.ELEMENTS[k] and type(v) == "table" then
				out[k] = table.clone(v)
			end
		end
	end
	(out :: any)[id] = entry
	return out
end

return HudLayout
