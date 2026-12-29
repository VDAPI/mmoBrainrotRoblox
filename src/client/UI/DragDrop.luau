--!strict
-- Item slot interaction shared by the backpack, equipment and potion bar (DESIGN §23):
--   mouse : click selects, drag & drop moves, double-click activates (equip / use / unequip)
--   touch : tap selects, tap another slot moves there, tap the selected slot again activates,
--           press and hold (S29) opens the slot's action menu (equip / unequip / sell ...); on PC a right-click does too
--           (with a trader open a right-click on a backpack item sells it, shop audit 2026-12-15)
--   audit 2026-12-15: Shift + click runs the owner's quick move (`quick`: into the open deposit and out of it)
-- Slots register with an id ("inv:5", "eq:weapon", "pot:hp"); ItemController sets the drop/activate handlers.
-- S31: "view:*" slots (shop rows, buyback, crafting, mail, auction, quest rewards ...) are owned here: no drag,
-- drop or activation. On touch a tap selects the slot (ItemTooltip shows the selected slot's tooltip); a second
-- tap on it or a tap anywhere else hides it again. The mouse only hovers them (tooltip on hover).
-- S68: a blocker (ItemTooltip: its panels) swallows touches on top of slots, so a tap on an open tooltip line never
-- selects, activates, moves or opens the menu of the slot under it.
-- FIX 2026-10-15 (owner): while a shop's Sell tab is open (`MarkHandler` set) a click / tap on a backpack slot marks
-- it for selling (`Marked`, a check mark on the slot) instead of selecting or activating it; dragging still works.
-- Owner 2026-11-10 (a potion drunk at full is used up): `PressDropped(slotId)` tells a slot whether its latest press
-- dropped an item onto it, so the potion bar never drinks the potion that press assigned, however long it lasted.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Keybinds = require(script.Parent.Keybinds)
local Sounds = require(script.Parent.Sounds)

local DragDrop = {}

local DRAG_THRESHOLD = 6
local DOUBLE_CLICK = 0.35
local LONG_PRESS = 0.5 -- seconds a finger rests on a slot before its action menu opens
local LONG_PRESS_SLOP = 12 -- pixels the finger may move meanwhile

local scope = Fusion.scoped(Fusion)
-- Currently selected slot id (highlighted; the inventory action bar acts on it).
DragDrop.Selected = scope:Value(nil :: string?)
-- Pixels a touch may move and still count as a tap (FIX 2026-10-14: shop grid picks on a tap, not on a scroll).
DragDrop.TAP_SLOP = LONG_PRESS_SLOP
-- Set by an open shop window (S17): a backpack item dropped on "shopsell:*" is sold through it.
DragDrop.SellHandler = nil :: ((index: number) -> ())?
-- 2026-12-15 (audyt-spolecznosc, skarbiec P8): set by the guild window's Bank tab while it is open; a touch menu of a
-- backpack item offers "Put in the stash" through it (ItemController).
DragDrop.VaultHandler = nil :: ((index: number) -> ())?
-- FIX 2026-10-15: backpack slots marked for selling ("inv:N" -> the item's uid, so a moved item drops its mark) and
-- the open shop's toggle (returns true when it took the click).
DragDrop.Marked = scope:Value({} :: { [string]: string })
DragDrop.MarkHandler = nil :: ((slotId: string) -> boolean)?
-- Shop audit 2026-12-15 (P4): the open shop sells the marked slots (the phone's sell bar under the backpack).
DragDrop.SellMarked = nil :: (() -> ())?
-- Audit czat 2026-12-15: a Shift+click on a slot shows its item in the chat (ItemController sets it; true = handled).
DragDrop.LinkHandler = nil :: ((slotId: string) -> boolean)?
-- Slot id being dragged and the pointer position for the drag preview, in GUI space (InputObject.Position); the
-- ghost converts it into its layer with Scale.toLayer (FIX 2026-10-14: the layers ignore the top bar inset).
DragDrop.Dragging = scope:Value(nil :: string?)
-- Audit 2026-12-15: the service the backpack works with now ("shop" or "deposit"; ItemController follows the windows):
-- the backpack's main action, its "Porządki" menu and the quick gestures follow it.
DragDrop.Service = scope:Value(nil :: string?)
DragDrop.GhostPosition = scope:Value(Vector2.zero)

export type Handlers = {
	-- Whether this handler set owns a slot id (by prefix, e.g. "inv:" / "eq:").
	owns: (slotId: string) -> boolean,
	drop: (from: string, to: string) -> (),
	activate: (slotId: string) -> (),
	hasItem: (slotId: string) -> boolean,
	-- S29: action menu for a held slot (touch) or a right-clicked one (PC); nil = no menu. `at`: the pointer (PC).
	menu: ((slotId: string, at: Vector2?) -> ())?,
	-- Audit 2026-12-15: Shift + click on PC; true when it did something (else the click selects as usual).
	quick: ((slotId: string) -> boolean)?,
	-- Audit R01 (sterowanie P3): a mouse drag from this set's slot let go over no slot (the skill bar clears its slot).
	dropOutside: ((from: string) -> ())?,
}

local handlerSets: { Handlers } = {}

-- S68: screen points (pixels) covered by something drawn above the slots that takes touches itself.
local blocker: ((screenPosition: Vector2) -> boolean)? = nil

function DragDrop.SetBlocker(fn: ((screenPosition: Vector2) -> boolean)?)
	blocker = fn
end

local function blocked(position: Vector2): boolean
	local fn = blocker
	return fn ~= nil and fn(position)
end

-- FIX 2026-10-14: for views that pick a slot on their own (the shop's Buy grid): a touch on an open tooltip.
function DragDrop.IsBlocked(position: Vector2): boolean
	return blocked(position)
end

-- Item getters of registered slots (ItemSlot passes the same getter as its tooltip), for the view slots.
local itemGetters: { [string]: () -> any } = {}

local function isView(slotId: string): boolean
	return string.sub(slotId, 1, 5) == "view:"
end

table.insert(handlerSets, {
	owns = isView,
	drop = function() end,
	activate = function() end,
	hasItem = function(slotId: string): boolean
		local getter = itemGetters[slotId]
		return getter ~= nil and getter() ~= nil
	end,
})

local function ownerOf(slotId: string): Handlers?
	for _, set in handlerSets do
		if set.owns(slotId) then
			return set
		end
	end
	return nil
end
local slots: { [GuiObject]: string } = {}
-- Owner 2026-12-29: whole parts of a window that take a backpack item let go beside their slots (the character:
-- "eq:*"; ItemController finds the slot).
local areas: { [GuiObject]: string } = {}
local pressed: { slotId: string, at: Vector2 }? = nil
local lastClick: { slotId: string, time: number }? = nil

-- Adds a handler set (ItemController: items; SkillController: skills and the hotbar).
function DragDrop.AddHandlers(h: Handlers)
	table.insert(handlerSets, h)
end

local function slotAt(position: Vector2): string?
	local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	if not playerGui then
		return nil
	end
	for _, object in playerGui:GetGuiObjectsAtPosition(position.X, position.Y) do
		local id = slots[object]
		if id then
			return id
		end
	end
	return nil
end

function DragDrop.registerArea(ownerScope: Fusion.Scope<any>, object: GuiObject, areaId: string)
	areas[object] = areaId
	table.insert(ownerScope, function()
		areas[object] = nil
	end)
end

-- The area under `position` for what is dragged from (or selected in) backpack slot `from`.
local function areaAt(position: Vector2, from: string): string?
	local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	if not playerGui or string.sub(from, 1, 4) ~= "inv:" then
		return nil
	end
	for _, object in playerGui:GetGuiObjectsAtPosition(position.X, position.Y) do
		local id = areas[object]
		if id then
			return id
		end
	end
	return nil
end

-- A click / tap that marks a backpack slot for selling (FIX 2026-10-15).
local function mark(slotId: string): boolean
	local handler = DragDrop.MarkHandler
	if not handler or string.sub(slotId, 1, 4) ~= "inv:" then
		return false
	end
	if handler(slotId) then
		Sounds.play("click")
		return true
	end
	return false
end

local function activate(slotId: string)
	local owner = ownerOf(slotId)
	if owner then
		Sounds.play("click")
		owner.activate(slotId)
	end
end

-- os.clock() of the last drop, so a slot's own click handler can ignore the tap that completed a drop.
DragDrop.LastDropAt = 0

-- Owner 2026-11-10: slot ids whose latest press dropped an item onto them. A drop marks its target (a tap there with
-- an item selected, or a drag released over it) and the target's next press clears the mark, so the mark belongs to
-- one press however long it lasts. Read it on the release (Activated), never in InputBegan: the slot's own InputBegan
-- handler may run before the one below.
local pressDropped: { [string]: boolean } = {}

function DragDrop.PressDropped(slotId: string): boolean
	return pressDropped[slotId] == true
end

-- The handler owning the source slot decides what a drop means.
local function drop(from: string, to: string)
	local owner = ownerOf(from)
	if owner and from ~= to then
		DragDrop.LastDropAt = os.clock()
		pressDropped[to] = true
		owner.drop(from, to)
	end
end

local function hasItem(slotId: string): boolean
	local owner = ownerOf(slotId)
	return owner ~= nil and owner.hasItem(slotId)
end

-- Called by ItemSlot. The registration lives as long as `ownerScope`. `getItem` (the tooltip's getter) tells
-- whether a view slot holds anything.
function DragDrop.register(ownerScope: Fusion.Scope<any>, object: GuiObject, slotId: string, getItem: (() -> any)?)
	slots[object] = slotId
	if getItem then
		itemGetters[slotId] = getItem
	end
	table.insert(ownerScope, function()
		slots[object] = nil
		if getItem and itemGetters[slotId] == getItem then
			itemGetters[slotId] = nil
		end
		if Fusion.peek(DragDrop.Selected) == slotId then
			DragDrop.Selected:set(nil)
		end
	end)

	table.insert(
		ownerScope,
		object.InputBegan:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.MouseButton1 then
				pressDropped[slotId] = nil -- a new press (PressDropped)
				if not isView(slotId) then
					pressed = { slotId = slotId, at = Vector2.new(input.Position.X, input.Position.Y) }
				end
			elseif input.UserInputType == Enum.UserInputType.MouseButton2 then
				-- PC (audit 2026-12-15): right-click opens the same action menu as a held slot on touch.
				if
					isView(slotId)
					or not hasItem(slotId)
					or blocked(Vector2.new(input.Position.X, input.Position.Y))
				then
					return
				end
				-- shop audit 2026-12-15 (P4): with a trader open a right-click on a backpack item sells it (valuable ones
				-- ask first, the rest can be bought back)
				local sell = DragDrop.SellHandler
				local index = string.match(slotId, "^inv:(%d+)$")
				if sell and index then
					pressed = nil
					sell(tonumber(index) :: number)
					return
				end
				local owner = ownerOf(slotId)
				if owner and owner.menu then
					pressed = nil
					Sounds.play("click")
					owner.menu(slotId, Vector2.new(input.Position.X, input.Position.Y))
				end
			elseif input.UserInputType == Enum.UserInputType.Touch then
				pressDropped[slotId] = nil -- a new press: only its own drop below marks the slot again
				if blocked(Vector2.new(input.Position.X, input.Position.Y)) then
					return
				end
				if mark(slotId) then
					return
				end
				local selected = Fusion.peek(DragDrop.Selected)
				if selected == slotId then
					DragDrop.Selected:set(nil)
					if not isView(slotId) then
						activate(slotId)
					end
				elseif isView(slotId) then
					-- Look only: the tap shows this slot's tooltip (and drops any other selection).
					DragDrop.Selected:set(if hasItem(slotId) then slotId else nil)
				elseif selected and not isView(selected) and hasItem(selected) then
					DragDrop.Selected:set(nil)
					drop(selected, slotId)
				elseif hasItem(slotId) then
					DragDrop.Selected:set(slotId)
					-- Held long enough without moving: the action menu.
					local start = Vector2.new(input.Position.X, input.Position.Y)
					task.delay(LONG_PRESS, function()
						local moved = (Vector2.new(input.Position.X, input.Position.Y) - start).Magnitude
						if
							input.UserInputState ~= Enum.UserInputState.End
							and input.UserInputState ~= Enum.UserInputState.Cancel
							and moved <= LONG_PRESS_SLOP
							and slots[object] == slotId
						then
							local owner = ownerOf(slotId)
							if owner and owner.menu then
								Sounds.play("click")
								owner.menu(slotId)
							end
						end
					end)
				end
			end
		end)
	)
end

function DragDrop.Clear()
	DragDrop.Selected:set(nil)
	DragDrop.Dragging:set(nil)
	pressed = nil
end

UserInputService.InputChanged:Connect(function(input)
	if input.UserInputType ~= Enum.UserInputType.MouseMovement then
		return
	end
	local position = Vector2.new(input.Position.X, input.Position.Y)
	local press = pressed
	if press and Fusion.peek(DragDrop.Dragging) == nil then
		if (position - press.at).Magnitude >= DRAG_THRESHOLD and hasItem(press.slotId) then
			-- Position first: the ghost appears under the pointer, not where the last drag ended.
			DragDrop.GhostPosition:set(position)
			DragDrop.Dragging:set(press.slotId)
		end
	end
	if Fusion.peek(DragDrop.Dragging) then
		DragDrop.GhostPosition:set(position)
	end
end)

-- Touch: a tap that ends away from the selected view slot hides its tooltip (a drag / scroll does not).
local touchStart: Vector2? = nil
UserInputService.InputBegan:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.Touch then
		touchStart = Vector2.new(input.Position.X, input.Position.Y)
	end
end)

UserInputService.InputEnded:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.Touch then
		local position = Vector2.new(input.Position.X, input.Position.Y)
		local start = touchStart
		touchStart = nil
		local selected = Fusion.peek(DragDrop.Selected)
		if
			selected
			and isView(selected)
			and start
			and (position - start).Magnitude <= LONG_PRESS_SLOP
			and slotAt(position) ~= selected
			and not blocked(start)
			and not blocked(position)
		then
			DragDrop.Selected:set(nil)
		elseif
			selected
			and start
			and (position - start).Magnitude <= LONG_PRESS_SLOP
			and slotAt(position) == nil
			and hasItem(selected)
			and not blocked(start)
			and not blocked(position)
		then
			-- a tap on the figure between the slots puts the picked backpack item on
			local area = areaAt(position, selected)
			if area then
				DragDrop.Selected:set(nil)
				drop(selected, area)
			end
		end
		return
	end
	if input.UserInputType ~= Enum.UserInputType.MouseButton1 then
		return
	end
	local position = Vector2.new(input.Position.X, input.Position.Y)
	local dragging = Fusion.peek(DragDrop.Dragging)
	local press = pressed
	pressed = nil
	if dragging then
		DragDrop.Dragging:set(nil)
		local target = slotAt(position) or areaAt(position, dragging)
		if target then
			drop(dragging, target)
		else
			local owner = ownerOf(dragging)
			if owner and owner.dropOutside then
				DragDrop.LastDropAt = os.clock()
				owner.dropOutside(dragging)
			end
		end
		return
	end
	if not press then
		return
	end
	-- A click: show in the chat (Shift), mark for selling (shop open), select, or activate on double click.
	local link = DragDrop.LinkHandler
	if link and Keybinds.shiftHeld() and link(press.slotId) then
		lastClick = nil
		Sounds.play("click")
		return
	end
	if mark(press.slotId) then
		lastClick = nil
		return
	end
	-- Audit 2026-12-15: Shift + click = the quick move (into the open deposit, out of it)
	if Keybinds.shiftHeld() then
		local owner = ownerOf(press.slotId)
		if owner and owner.quick and hasItem(press.slotId) and owner.quick(press.slotId) then
			Sounds.play("click")
			lastClick = nil
			return
		end
	end
	local now = os.clock()
	local last = lastClick
	if last and last.slotId == press.slotId and now - last.time <= DOUBLE_CLICK then
		lastClick = nil
		activate(press.slotId)
		return
	end
	lastClick = { slotId = press.slotId, time = now }
	if hasItem(press.slotId) then
		DragDrop.Selected:set(press.slotId)
	end
end)

return DragDrop
