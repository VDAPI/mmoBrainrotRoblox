--!strict
-- Owner 2026-10-21 (Studio: "the world boss panel covers the tracker's first line, the mail button touches the
-- tracker"): the client side of Logic/HudStack. The column's elements (the event panels, the Elite II timers and the
-- quest tracker) tell it whether they show, their size and the place the player moved them to (UI/HudDrag), and read
-- back their built-in place: top down in HudSlots.ORDER, round every moved element and the bottom-right corner's
-- buttons, so nothing covers anything. Replaces the S101 / S149b offsets the panels passed each other.
-- Owner 2026-11-10 ("things covering each other, nothing folds"; UI plan package A): nothing of the column passes its
-- floor (Logic/HudStack.place): a panel the column has no room for shows its header line (`forced`), and what has no
-- room even then waits behind the '+N' chip (`Hidden`, `Chip`, Hud/StackChip), whose list brings one back first
-- (`bring`). Several elements may join one id (the arena's queue pill, its team list and, on a phone, its match and
-- return panels share "arena"): the column places their shown ones as one item, one under another in the order they
-- joined, and while it folds that item only the first one shows its line. `Zones` are the PC zone map's places
-- (Logic/HudZones) the HUD's elements of HudZones.ELEMENTS stand in.

-- HUD R02 (owner 2026-12-15, package `dostosowanie`): the player's own layout (Logic/HudLayout) reaches every HUD
-- element here. `Layout` is this device's `{ [id] = Entry }` (the editor's draft while UI/Screens/HudEditor is open, a
-- layout just sent until the server's copy comes back, else the saved one); an element registers with `bind(s, id,
-- root)` (it takes its place, scale and hiding from the layout) or reads `entry`, `scale`, `hidden`, `shown` itself.
-- A hidden element of the column leaves it (`boxes`). The editor finds every bound element in `Bound`.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Device = require(script.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudLayout = require(ReplicatedStorage.Shared.Logic.HudLayout)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local NavTarget = require(script.Parent.NavTarget)
local PhoneLayout = require(script.Parent.PhoneLayout)
local Scale = require(script.Parent.Scale)
local State = require(script.Parent.State)

type Scope = Fusion.Scope<typeof(Fusion)>

local HudSlots = {}

-- What an element tells the column (Logic/HudStack.Box): shown, its size and the place the player moved it to.
export type Box = HudStack.Box

-- The order of the stack, top down (Logic/HudStack.ORDER).
HudSlots.ORDER = HudStack.ORDER

local scope = Fusion.scoped(Fusion)
-- id -> joiner -> its box and the order it joined in (HudSlots.join)
type Joiner = { order: number, box: Box }
local joined = scope:Value({} :: { [string]: { [any]: Joiner } })
local joins = 0

-- The shown joiners of one id in the order they joined.
local function shownOf(by: { [any]: Joiner }): { Joiner }
	local list: { Joiner } = {}
	for _, joiner in by do
		if joiner.box.shown then
			table.insert(list, joiner)
		end
	end
	table.sort(list, function(a, b)
		return a.order < b.order
	end)
	return list
end

-- HUD R02 (dostosowanie): the saved layout, the editor's draft (a whole saved value, nil while the editor is shut) and
-- a layout sent to the server until its copy comes back (HudSlots.SetPending).
local saved = State.Value({ "account", "settings", "hud" })
HudSlots.Saved = saved
HudSlots.Draft = scope:Value(nil :: any)
HudSlots.Pending = scope:Value(nil :: any)
-- The layout editor is open (UI/Screens/HudEditor): the elements' own grips (UI/HudDrag) step aside.
HudSlots.Editing = scope:Value(false)
-- "pc" (PC, tablet) or "phone" (Logic/HudLayout.Device): each keeps its own layout.
HudSlots.DeviceKey = scope:Computed(function(use): string
	return HudLayout.deviceOf(use(PhoneLayout.Compact) == true)
end)
-- The whole layout value now (draft > pending > saved), and this device's entries by id.
HudSlots.Value = scope:Computed(function(use): any
	local draft = use(HudSlots.Draft)
	if draft ~= nil then
		return draft
	end
	local pending = use(HudSlots.Pending)
	if pending ~= nil then
		return pending
	end
	return use(saved)
end)
HudSlots.Layout = scope:Computed(function(use): { [string]: HudLayout.Entry }
	return HudLayout.forDevice(use(HudSlots.Value), use(HudSlots.DeviceKey))
end)
scope:Observer(saved):onChange(function()
	HudSlots.Pending:set(nil)
end)

-- A layout was sent (UI/HudDrag.save): it shows until the server's copy comes back (or PENDING_FOR s, when the
-- server refused it).
local PENDING_FOR = 5
function HudSlots.SetPending(value: any)
	HudSlots.Pending:set(value)
	task.delay(PENDING_FOR, function()
		if Fusion.peek(HudSlots.Pending) == value then
			HudSlots.Pending:set(nil)
		end
	end)
end

-- id -> the one box the column places: the shown joiner's, several shown ones as one (their heights one under another,
-- the first one's line), else any of them (not shown)
local boxes = scope:Computed(function(use): { [string]: Box }
	local out: { [string]: Box } = {}
	local layout = use(HudSlots.Layout)
	for id, by in use(joined) do
		-- HUD R02: an element the player hid leaves the column (it reads as not shown)
		local entry = layout[id]
		if entry and entry.hidden then
			for _, joiner in by do
				local box = table.clone(joiner.box)
				box.shown = false
				out[id] = box
				break
			end
			continue
		end
		local list = shownOf(by)
		if #list == 1 then
			out[id] = list[1].box
		elseif #list > 1 then
			local first = list[1].box
			local w, h = 0, -HudStack.GAP
			for _, joiner in list do
				w = math.max(w, joiner.box.w)
				h += joiner.box.h + HudStack.GAP
			end
			out[id] = { shown = true, w = w, h = h, line = first.line or first.h, custom = first.custom }
		else
			for _, joiner in by do
				out[id] = joiner.box
				break
			end
		end
	end
	return out
end)
-- The element the player picked from the '+N' list (Hud/StackChip): it folds and hides after the others.
HudSlots.Front = scope:Value(nil :: string?)

-- Owner 2026-10-22 (Studio 1462 x 793: the tracker still ran 22 px into the PvP toggle; the layer's height from the
-- formula did not match the screen): the corner's buttons as they really stand. Each one joins with `corner`; its
-- AbsolutePosition and AbsoluteSize, in the virtual pixels of the frame the column's panels live in (`SetHost`,
-- UI/HudGate), are measured again whenever they, the frame or the UI scale change, and HudStack.layout keeps the
-- column's floor (and the PC Elite II timers, Hud/Elite2Timer) above them.
local host: GuiObject? = nil
local watched: { [GuiObject]: boolean } = {}
local measured = scope:Value({} :: { HudStack.Rect })
HudSlots.Measured = measured

-- UI plan phase 2: the row of "something waits" buttons under the minimap shows (Hud/WaitingRow sets it); on PC the
-- column starts under it (Logic/HudStack.WAITING).
HudSlots.Waiting = scope:Value(false)
-- Studio check 2026-10-31 (the row stood in the tracker: the column had not stepped down): the menu over the minimap's
-- real bottom edge (virtual pixels of the host), measured on screen; the PC column never starts above it
-- (HudStack.column `menuBottom`). 0 while unknown.
HudSlots.MenuBottom = scope:Value(0)
-- Studio check 2026-10-31 (a tracker the player had moved stood under the row): the menu's whole rectangle (virtual
-- pixels of the host), nil while unknown; an element the player moved never stands in it (UI/HudDrag,
-- Logic/HudStack.belowMenu).
HudSlots.Menu = scope:Value(nil :: HudStack.Rect?)
local menuFrame: GuiObject? = nil
-- Which rows say "something waits" (HudSlots.SetWaiting), so a rebuilt row's cleanup cannot switch off a new one.
local waitingBy: { [any]: boolean } = {}

local function same(a: { HudStack.Rect }, b: { HudStack.Rect }): boolean
	if #a ~= #b then
		return false
	end
	for i, r in a do
		local o = b[i]
		if
			math.abs(r.left - o.left) > 0.5
			or math.abs(r.top - o.top) > 0.5
			or math.abs(r.right - o.right) > 0.5
			or math.abs(r.bottom - o.bottom) > 0.5
		then
			return false
		end
	end
	return true
end

local function measure()
	local frame = host
	local k = Scale.get()
	if not frame or k <= 0 then
		return
	end
	local origin = frame.AbsolutePosition
	local out: { HudStack.Rect } = {}
	for item in watched do
		local at, size = item.AbsolutePosition, item.AbsoluteSize
		if item.Visible and item:IsDescendantOf(game) and size.X > 0 and size.Y > 0 then
			table.insert(out, HudStack.fromScreen(at.X, at.Y, size.X, size.Y, origin.X, origin.Y, k))
		end
	end
	table.sort(out, function(a, b)
		return if a.top == b.top then a.left < b.left else a.top < b.top
	end)
	if not same(out, Fusion.peek(measured)) then
		measured:set(out)
	end
end

local function measureMenu()
	local frame, root = menuFrame, host
	local k = Scale.get()
	if not frame or not root or k <= 0 or not frame:IsDescendantOf(game) then
		return
	end
	local at, size, origin = frame.AbsolutePosition, frame.AbsoluteSize, root.AbsolutePosition
	local rect = HudStack.fromScreen(at.X, at.Y, size.X, size.Y, origin.X, origin.Y, k)
	if math.abs(rect.bottom - Fusion.peek(HudSlots.MenuBottom)) > 0.5 then
		HudSlots.MenuBottom:set(rect.bottom)
	end
	local last = Fusion.peek(HudSlots.Menu)
	if not last or not same({ last }, { rect }) then
		HudSlots.Menu:set(rect)
	end
end

scope:Observer(Scale.Value):onChange(function()
	task.defer(measure)
	task.defer(measureMenu)
end)

-- The menu over the minimap (PC) for the life of `s`: HudSlots.MenuBottom follows its bottom edge.
function HudSlots.SetMenu(s: Scope, frame: GuiObject)
	menuFrame = frame
	for _, property in { "AbsolutePosition", "AbsoluteSize" } do
		table.insert(s, frame:GetPropertyChangedSignal(property):Connect(measureMenu))
	end
	table.insert(s, function()
		if menuFrame == frame then
			menuFrame = nil
			HudSlots.MenuBottom:set(0)
			HudSlots.Menu:set(nil)
		end
	end)
	task.defer(measureMenu)
end

-- The row of "something waits" buttons shows (`on`) or not, for its `owner` (nil: gone).
function HudSlots.SetWaiting(owner: any, on: boolean?)
	if on then
		waitingBy[owner] = true
	else
		waitingBy[owner] = nil
	end
	HudSlots.Waiting:set(next(waitingBy) ~= nil)
end

-- The frame the column's panels are placed in (UI/HudGate's): the origin of the measured rectangles.
function HudSlots.SetHost(frame: GuiObject)
	if host == frame then
		return
	end
	host = frame
	for _, property in { "AbsolutePosition", "AbsoluteSize" } do
		table.insert(scope, frame:GetPropertyChangedSignal(property):Connect(measure))
		table.insert(scope, frame:GetPropertyChangedSignal(property):Connect(measureMenu))
	end
	task.defer(measure)
	task.defer(measureMenu)
end

-- A button of the bottom-right corner (the PvP toggle, its badge, the mail) for the life of `s`: the column stays
-- above where it really stands.
function HudSlots.corner(s: Scope, item: GuiObject)
	watched[item] = true
	for _, property in { "AbsolutePosition", "AbsoluteSize", "Visible" } do
		table.insert(s, item:GetPropertyChangedSignal(property):Connect(measure))
	end
	table.insert(s, function()
		watched[item] = nil
		measure()
	end)
	task.defer(measure)
end

-- The corner's buttons a moved element stops above (HudStack.floorUnder): computed and measured; none on a phone
-- (Logic/PhoneHud keeps its places apart).
HudSlots.Corner = scope:Computed(function(use): { HudStack.Rect }
	if use(PhoneLayout.Compact) then
		return {}
	end
	local screen: Vector2 = use(Scale.HudSize)
	local out: { HudStack.Rect } = table.clone(use(measured))
	for _, rect in HudStack.fixed(use(Device.Touch) == true, screen.X, screen.Y) do
		table.insert(out, rect)
	end
	return out
end)

-- UI plan package A: the HUD's state as Logic/HudZones reads it (`Zones` below). Every optional place is asked for (a
-- player target, the Auto popover, the arena panel), so an element finds its place whenever it shows; the dungeon's
-- boss bar (state `boss`, DungeonController) moves the target frame under it (`addFrame`) and the band down.
-- 2026-12-25: a boolean of its own; the state is a new table at every blow, and each one laid the whole HUD out again.
local bossState = State.Value({ "boss" })
local bossShown = scope:Computed(function(use): boolean
	return type(use(bossState)) == "table"
end)
-- Owner 2026-12-16 (Hud/MenuBelt): the belt's shown pins and fold now, so its places (menuBar, menuBar2) are its own.
export type BeltState = { pins: number?, folded: boolean }
HudSlots.Belt = scope:Value({ folded = false } :: BeltState)

local function zoneState(use: Fusion.Use): HudZones.State
	local bossBar = use(bossShown)
	local belt = use(HudSlots.Belt)
	return {
		pins = belt.pins,
		beltFolded = belt.folded,
		touch = use(Device.Touch) == true,
		party = use(PhoneLayout.Others),
		guide = use(NavTarget.Shown),
		autoPopover = true,
		target = "player",
		bossBar = bossBar,
		add = bossBar,
		arena = "match",
	}
end

-- Where the column stands now (Logic/HudStack.arrange): every shown element without a place of its own, by id, its
-- folded and hidden ids and the '+N' chip. UI plan phase 1: on PC the column starts right under the minimap's area line; phase 2: under the row of "something waits" buttons while it
-- shows.
HudSlots.Arranged = scope:Computed(function(use): HudStack.Placed
	local screen: Vector2 = use(Scale.HudSize)
	local front = use(HudSlots.Front)
	local now: { [string]: Box } = use(boxes)
	if front and now[front] then
		now = table.clone(now)
		local kept = table.clone(now[front])
		kept.keep = true
		now[front] = kept
	end
	return HudStack.arrange(
		use(Device.Touch) == true,
		use(PhoneLayout.Compact),
		screen.X,
		screen.Y,
		use(PhoneLayout.Others),
		now,
		use(measured),
		use(HudSlots.Waiting),
		use(HudSlots.MenuBottom),
		HudZones.targetBand(screen.X, zoneState(use)).bottom
	)
end)

-- The built-in place of every shown element that has none of its own, by id (a folded one its line).
HudSlots.Places = scope:Computed(function(use): { [string]: HudStack.Rect }
	return use(HudSlots.Arranged).rects
end)

-- The ids behind the '+N' chip (top down) and the chip (nil while nothing is hidden).
HudSlots.Hidden = scope:Computed(function(use): { string }
	return use(HudSlots.Arranged).hidden
end)
HudSlots.Chip = scope:Computed(function(use): HudStack.Rect?
	return use(HudSlots.Arranged).chip
end)

-- The player picked `id` from the '+N' list: it stands in the column first (the others fold and hide before it).
function HudSlots.bring(id: string?)
	HudSlots.Front:set(id)
end

-- Joins element `id` (HudSlots.ORDER) to the column for the life of `s`; its built-in place (nil while hidden or
-- moved by the player, or while it waits behind the '+N' chip; a later joiner of the same id under the earlier shown
-- ones, nil while the column folds the id to its line).
-- Package A review (owner 2026-11-10): `box` never reads the column (`forced`, `Arranged`, a slot): it tells the
-- element's height as the player folded it, and the column folds it to its `line` itself. `put` sets `joined` while
-- the Observer runs, so a box that read the column fed the column back: Fusion stopped that loop ("infinite loop")
-- before the column saw the new height (tests/hudslots.spec).
function HudSlots.join(s: Scope, id: string, box: Fusion.UsedAs<Box>): Fusion.Computed<HudStack.Rect?>
	local token = {}
	joins += 1
	local order = joins
	local function put(value: Box?)
		local now: { [string]: { [any]: Joiner } } = table.clone(Fusion.peek(joined))
		local by: { [any]: Joiner } = table.clone(now[id] or {})
		if value then
			by[token] = { order = order, box = value }
		else
			by[token] = nil
		end
		if next(by) then
			now[id] = by
		else
			now[id] = nil
		end
		joined:set(now)
	end
	local current = s:Computed(function(use): Box
		return use(box)
	end)
	s:Observer(current):onBind(function()
		put(Fusion.peek(current))
	end)
	table.insert(s, function()
		put(nil)
	end)
	return s:Computed(function(use): HudStack.Rect?
		local rect = use(HudSlots.Places)[id]
		local by = use(joined)[id]
		if not rect or not by then
			return nil
		end
		local list = shownOf(by)
		if #list <= 1 then
			return if by[token] and by[token].box.shown then rect else nil
		end
		local folded = table.find(use(HudSlots.Arranged).folded, id) ~= nil
		local top = rect.top
		for i, joiner in list do
			if joiner.order == order then
				if folded then
					-- the first one shows the id's line (a box keeps its open height while the column folds it)
					return if i == 1 then rect else nil
				end
				return { left = rect.left, top = top, right = rect.left + joiner.box.w, bottom = top + joiner.box.h }
			end
			top += joiner.box.h + HudStack.GAP
		end
		return nil
	end)
end

-- Whether an element that joined the column shows: shown, and at a place (its built-in one, or one the player moved it
-- to: `moved`); an element waiting behind the '+N' chip has none.
function HudSlots.visible(
	s: Scope,
	slot: Fusion.Computed<HudStack.Rect?>,
	shown: Fusion.UsedAs<boolean>,
	moved: Fusion.UsedAs<any>?
): Fusion.Computed<boolean>
	return s:Computed(function(use): boolean
		if not use(shown) then
			return false
		end
		return use(slot) ~= nil or (moved ~= nil and use(moved) ~= nil)
	end)
end

-- Whether the column folded element `id` to its line now (no room for it open; the player's own fold stays as saved).
function HudSlots.forced(s: Scope, id: string): Fusion.Computed<boolean>
	return s:Computed(function(use): boolean
		return table.find(use(HudSlots.Arranged).folded, id) ~= nil
	end)
end

-- UI plan package A: the PC zone map of the layer as it is now (Logic/HudZones.pc of `zoneState`), for the elements of
-- HudZones.ELEMENTS: they stand at a place of it (`at`, `point`) and take its size (`sizeOf`).
HudSlots.Zones = scope:Computed(function(use): HudZones.Zones
	local screen: Vector2 = use(Scale.HudSize)
	return HudZones.pc(screen.X, screen.Y, zoneState(use))
end)

-- The top-left corner of zone place `name` as a position (anchor point 0, 0).
function HudSlots.at(s: Scope, name: string): Fusion.Computed<UDim2>
	return s:Computed(function(use): UDim2
		local rect: HudStack.Rect? = (use(HudSlots.Zones) :: any)[name]
		return if rect then UDim2.fromOffset(rect.left, rect.top) else UDim2.new()
	end)
end

-- The point of zone place `name` at fractions `ax`, `ay` of its width and height (0.5, 1: its bottom centre), for an
-- element with that anchor point.
function HudSlots.point(s: Scope, name: string, ax: number, ay: number): Fusion.Computed<UDim2>
	return s:Computed(function(use): UDim2
		local rect: HudStack.Rect? = (use(HudSlots.Zones) :: any)[name]
		if not rect then
			return UDim2.new()
		end
		return UDim2.fromOffset(rect.left + (rect.right - rect.left) * ax, rect.top + (rect.bottom - rect.top) * ay)
	end)
end

-- The top centre of what stands over the action bar (the guide bar while it shows, else the cast line), for what stands
-- on it (Hud/RewardTicker, Hud/HunterMeter).
function HudSlots.overCast(s: Scope): Fusion.Computed<UDim2>
	return s:Computed(function(use): UDim2
		local zones = use(HudSlots.Zones)
		local rect = zones.guide or zones.castLine
		return UDim2.fromOffset((rect.left + rect.right) / 2, rect.top)
	end)
end

-- The size of zone place `name`.
function HudSlots.sizeOf(s: Scope, name: string): Fusion.Computed<UDim2>
	return s:Computed(function(use): UDim2
		local rect: HudStack.Rect? = (use(HudSlots.Zones) :: any)[name]
		return if rect then UDim2.fromOffset(rect.right - rect.left, rect.bottom - rect.top) else UDim2.new()
	end)
end

-- The top-left corner of a slot as a position (anchor point 0, 0); a hidden element keeps its last one.
function HudSlots.position(s: Scope, slot: Fusion.Computed<HudStack.Rect?>): Fusion.Computed<UDim2>
	local last = UDim2.new()
	return s:Computed(function(use): UDim2
		local at = use(slot)
		if at then
			last = UDim2.fromOffset(at.left, at.top)
		end
		return last
	end)
end

-- The rectangle (virtual pixels) of an element the player moved: its corner and its size times its scale; nil at its
-- built-in place.
function HudSlots.moved(corner: Vector2?, w: number, h: number, scale: number): HudStack.Rect?
	if not corner then
		return nil
	end
	return { left = corner.X, top = corner.Y, right = corner.X + w * scale, bottom = corner.Y + h * scale }
end

-- HUD R02 (package `dostosowanie`): the player's own layout per element (Logic/HudLayout.ELEMENTS ids).

-- The entry of element `id` on this device now (nil: built-in place, size and scale, shown).
function HudSlots.entry(s: Scope, id: string): Fusion.Computed<HudLayout.Entry?>
	return s:Computed(function(use): HudLayout.Entry?
		return use(HudSlots.Layout)[id]
	end)
end

-- The player's scale of element `id` (1 by default).
function HudSlots.scale(s: Scope, id: string): Fusion.Computed<number>
	return s:Computed(function(use): number
		return HudLayout.scaleOf(use(HudSlots.Layout)[id])
	end)
end

-- Whether the player hid element `id`.
function HudSlots.hidden(s: Scope, id: string): Fusion.Computed<boolean>
	return s:Computed(function(use): boolean
		local entry = use(HudSlots.Layout)[id]
		return entry ~= nil and entry.hidden == true
	end)
end

-- `own` (the element's own reason to show) and not hidden by the player: an element's Visible.
function HudSlots.shown(s: Scope, id: string, own: Fusion.UsedAs<boolean>?): Fusion.Computed<boolean>
	return s:Computed(function(use): boolean
		local entry = use(HudSlots.Layout)[id]
		if entry and entry.hidden then
			return false
		end
		return own == nil or use(own) == true
	end)
end

-- The registered roots by id (the layout editor draws a frame over each one that shows).
HudSlots.Bound = scope:Value({} :: { [string]: GuiObject })
-- The frame the HUD's elements stand in (the Screens layer's Root, set by HudEditor.mount): the origin of the layout.
local layerRoot: GuiObject? = nil
function HudSlots.SetLayer(frame: GuiObject)
	layerRoot = frame
end
function HudSlots.layer(): GuiObject?
	return layerRoot or host
end

-- The rectangle of `item` in virtual pixels of the HUD's layer (nil while it is not on the screen).
function HudSlots.rectOf(item: GuiObject): HudStack.Rect?
	local origin = HudSlots.layer()
	local k = Scale.get()
	if not origin or k <= 0 or not item:IsDescendantOf(game) then
		return nil
	end
	local at, size, o = item.AbsolutePosition, item.AbsoluteSize, origin.AbsolutePosition
	return HudStack.fromScreen(at.X, at.Y, size.X, size.Y, o.X, o.Y, k)
end

-- Registers `root` as element `id` for the life of `s`, for the layout editor only (an element that applies its
-- entry itself, like UI/HudDrag's).
function HudSlots.register(s: Scope, id: string, root: GuiObject)
	assert(HudLayout.ELEMENTS[id], `HudSlots: unknown HUD element {id}`)
	local now = table.clone(Fusion.peek(HudSlots.Bound))
	now[id] = root
	HudSlots.Bound:set(now)
	table.insert(s, function()
		local list = table.clone(Fusion.peek(HudSlots.Bound))
		if list[id] == root then
			list[id] = nil
			HudSlots.Bound:set(list)
		end
	end)
end

export type BindOptions = {
	place: boolean?, -- take the player's place (default true)
	scale: boolean?, -- take the player's scale through a UIScale (default true)
	hide: boolean?, -- hide while the player hid it (default true)
}

-- One property of a bound element: `built` = the element's own value, `written` = what the property held when we last
-- looked. Boss test 2026-12-24 (the boss bar stood off the screen): with deferred signals a "this write is ours" flag is
-- already down when the change is heard, and a write of the element's not heard yet was undone with its old value. So a
-- value that differs from `written` is the element's own, whenever it is seen.
type Kept = { built: any, written: any }

local function keep(item: Instance, property: string): Kept
	local value = (item :: any)[property]
	return { built = value, written = value }
end

-- Takes over a value the element set itself; whether there was one.
local function absorb(item: Instance, property: string, kept: Kept): boolean
	local value = (item :: any)[property]
	if value == kept.written then
		return false
	end
	kept.built, kept.written = value, value
	return true
end

local function put(item: Instance, property: string, kept: Kept, value: any)
	local target = item :: any
	target[property] = value
	kept.written = target[property] -- as the engine rounded it
end

-- Element `id` (Logic/HudLayout.ELEMENTS) applies the player's layout to `root` for the life of `s`, and the layout
-- editor shows it. The element keeps setting its own Position, AnchorPoint and Visible as usual: those values are
-- its built-in ones, and the player's place (top-left corner, kept whole on the screen) and hiding win over them.
-- The scale goes to a UIScale of `root` (an existing one is multiplied). `root` stands in the HUD's layer or a frame
-- of it without its own UIScale.
function HudSlots.bind(s: Scope, id: string, root: GuiObject, options: BindOptions?)
	local opts: BindOptions = options or {}
	HudSlots.register(s, id, root)
	local entry = HudSlots.entry(s, id)

	if opts.hide ~= false then
		local visible = keep(root, "Visible")
		local hidden = HudSlots.hidden(s, id)
		local function apply()
			absorb(root, "Visible", visible)
			put(root, "Visible", visible, visible.built and not Fusion.peek(hidden))
		end
		table.insert(
			s,
			root:GetPropertyChangedSignal("Visible"):Connect(function()
				if absorb(root, "Visible", visible) and Fusion.peek(hidden) then
					apply()
				end
			end)
		)
		s:Observer(hidden):onBind(apply)
	end

	if opts.scale ~= false then
		local own = root:FindFirstChildOfClass("UIScale")
		local uiScale: UIScale
		if own then
			uiScale = own
		else
			uiScale = Instance.new("UIScale")
			uiScale.Name = "HudLayoutScale"
			uiScale.Parent = root
			table.insert(s, uiScale)
		end
		local base = keep(uiScale, "Scale")
		local scale = HudSlots.scale(s, id)
		local function apply()
			absorb(uiScale, "Scale", base)
			put(uiScale, "Scale", base, base.built * Fusion.peek(scale))
		end
		table.insert(
			s,
			uiScale:GetPropertyChangedSignal("Scale"):Connect(function()
				if absorb(uiScale, "Scale", base) then
					apply()
				end
			end)
		)
		s:Observer(scale):onBind(apply)
	end

	if opts.place ~= false then
		local position, anchor = keep(root, "Position"), keep(root, "AnchorPoint")
		local function apply()
			absorb(root, "Position", position)
			absorb(root, "AnchorPoint", anchor)
			local e = Fusion.peek(entry)
			local k = Scale.get()
			local parent = root.Parent
			local origin = HudSlots.layer()
			if not e or e.x == nil or e.y == nil or k <= 0 or not parent or not parent:IsA("GuiObject") then
				put(root, "AnchorPoint", anchor, anchor.built)
				put(root, "Position", position, position.built)
				return
			end
			local screen = Fusion.peek(Scale.HudSize)
			local size = root.AbsoluteSize / k
			local x, y = HudLayout.inside(
				(e.x :: number) * screen.X,
				(e.y :: number) * screen.Y,
				size.X,
				size.Y,
				screen.X,
				screen.Y
			)
			-- the parent's corner in the layer (a frame of the layer that does not start at its corner)
			local px, py = 0, 0
			if origin and parent ~= origin then
				local d = (parent.AbsolutePosition - origin.AbsolutePosition) / k
				px, py = d.X, d.Y
			end
			put(root, "AnchorPoint", anchor, Vector2.zero)
			put(root, "Position", position, UDim2.fromOffset(x - px, y - py))
		end
		for property, kept in { Position = position, AnchorPoint = anchor } :: { [string]: Kept } do
			table.insert(
				s,
				root:GetPropertyChangedSignal(property):Connect(function()
					local changed = absorb(root, property, kept)
					local e = Fusion.peek(entry)
					if changed and e and e.x ~= nil then
						apply()
					end
				end)
			)
		end
		table.insert(
			s,
			root:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
				local e = Fusion.peek(entry)
				if e and e.x ~= nil then
					apply()
				end
			end)
		)
		s:Observer(entry):onBind(apply)
		s:Observer(Scale.HudSize):onChange(apply)
	end
end

return HudSlots
