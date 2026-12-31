--!strict
-- Window registry and stack (ARCHITECTURE §9).
--   WindowManager.Register({ id, titleKey, size, hotkey?, build })
--   Open / Close / Toggle / CloseAll / IsOpen(id) -> Fusion Value<boolean>
--   ShowModal(spec): one modal at a time, later ones wait in a queue.
-- Esc closes the modal, then the top window, and otherwise opens the game menu (while playing).
-- One window at a time (S18, DESIGN §23): opening a window closes the others. Service windows open together
-- with the companion backpack, side by side on desktop. S29: the pairing rules (what closes with what, the
-- B alias of the backpack window "character") live in Shared/Logic/WindowRules; every way of closing goes through them.
-- Owner 2026-11-10 ("things covering each other"), UI package C: a pair stands where Logic/WindowFrame.pair puts it
-- (a service steps aside when the backpack opens next to it); on a touch screen, where every window covers the
-- screen, a service and its backpack swap places from their title bars ("Plecak" / "‹ <service>",
-- WindowRules.partner). A build function may return Components/Window's Parts (content, Footer, Scroll,
-- HeaderAction) instead of its bare content.
-- Owner 2026-12-07 ("NPC windows jump and keep changing size"): every NPC window (WindowRules.NPC) has one size
-- (UI/NpcWindow). Owner 2026-12-09 ("menus from NPCs don't show in the centre"): on desktop one without the backpack
-- opens in the centre (WindowFrame.npcPlace); a service that brings the backpack stands on its side of the centred
-- pair and, when it replaces a centred NPC window (the dialogue's "Trade"), slides there from the centre.
-- Hotkeys only work while enabled (ScreenController enables them in the "playing" phase).
-- S23: `overlay` windows (the dev panel) neither close other windows nor get closed by them; on desktop they
-- open at the right edge. Esc closes the normal windows first and overlays last. Overlay hotkeys win over
-- the other windows' keys; `enabled` hides a window's hotkey from players who may not use it.
-- HUD R02 (okno): three window sizes (WindowManager.Size("S" | "M" | "L"), Logic/WindowFrame.SIZES; content scrolls
-- inside them) and a (?) in the title bar's left corner for the main windows (HELP: ui.help.<window>, 1-2 sentences);
-- a window's own Parts.Help wins over it.
-- Owner 2026-12-27 ("in first person the mouse is stuck in the middle, I can't leave the NPC talk"): while any window or
-- modal is open, a GuiButton with Modal = true releases the cursor that first person and the shift lock hold.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.UI.HudCover)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local ItemTooltip = require(script.Parent.Parent.UI.Components.ItemTooltip)
local KeybindData = require(ReplicatedStorage.Shared.Data.Keybinds)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Log = require(ReplicatedStorage.Shared.Util.Log)
local Modal = require(script.Parent.Parent.UI.Components.Modal)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local Text = require(script.Parent.Parent.UI.Text)
local Tooltip = require(script.Parent.Parent.UI.Components.Tooltip)
local UiWindows = require(ReplicatedStorage.Shared.Data.UiWindows)
local Device = require(script.Parent.Parent.UI.Device)
local Scale = require(script.Parent.Parent.UI.Scale)
local Window = require(script.Parent.Parent.UI.Components.Window)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local WindowRules = require(ReplicatedStorage.Shared.Logic.WindowRules)
local State = require(script.Parent.Parent.UI.State)
local Theme = require(script.Parent.Parent.UI.Theme)

local log = Log.new("WindowManager")

type Scope = Fusion.Scope<typeof(Fusion)>

export type WindowDef = {
	id: string,
	titleKey: string,
	-- shop audit 2026-12-15: a title that follows the state (the NPC shop named by its goods); default titleKey
	title: ((use: Fusion.Use) -> string)?,
	size: Vector2,
	hotkey: Enum.KeyCode?,
	-- Builds the window content (or Window.Parts: the content with a pinned Footer, a Scroll body, a HeaderAction).
	-- `close` closes this window.
	build: (scope: Scope, close: () -> ()) -> Fusion.Child | Window.Parts,
	overlay: boolean?, -- S23: stays open next to other windows
	enabled: (() -> boolean)?, -- S23: hotkey only while this returns true
	-- review 7 (2026-12-31): its pair with the backpack stands in the middle of the screen, not left of the minimap's
	-- column (a covered minimap hides whole, UI/HudCover)
	centred: boolean?,
	-- HUD R02 modal: builds the window's own root instead of Components/Window (the NPC talk band, UI/NpcWindow.frame);
	-- it places itself, the rules, Esc and HudCover treat it as any window
	frame: ((scope: Scope, props: FrameProps) -> GuiObject)?,
}

export type FrameProps = {
	Content: Fusion.Child,
	Close: () -> (),
	Closing: Fusion.Value<boolean>,
	ZIndex: Fusion.UsedAs<number>,
	OnFocus: () -> (),
}

type OpenWindow = {
	scope: Scope,
	z: Fusion.Value<number>,
	closing: Fusion.Value<boolean>, -- W28: drives the closing motion of Window
	place: Fusion.Value<Vector2>, -- the desktop offset from the screen centre (a pair moves it)
	root: GuiObject?,
}

local WindowManager = {
	Name = "WindowManager",
	Deps = { "UIController" },
	-- Window id opened by Esc when nothing else is open (owner 2026-12-09: the settings; the tile menu is gone).
	MenuWindowId = "settings",
}

local INVENTORY = WindowRules.INVENTORY

local UIController: any
local rootScope: Scope
-- Bumped on every change of the open windows and their order: the phone switch in the title bars follows it.
local changed: Fusion.Value<number>? = nil
local defs: { [string]: WindowDef } = {}
local open: { [string]: OpenWindow } = {}
local stack: { string } = {} -- open window ids (overlays included), top last
local rules = WindowRules.new() -- pairing state of the non-overlay windows (S29)
local openValues: { [string]: Fusion.Value<boolean> } = {}
local hotkeysEnabled = false
local zCounter = 1

local modalQueue: { Modal.Spec } = {}
local modalScope: Scope? = nil
local modalWindow: string? = nil -- the window the visible modal belongs to (Modal.Spec.Window)
local modalCancel: (() -> ())? = nil -- Escape action for the visible modal (nil = cannot be dismissed)

local function openValue(id: string): Fusion.Value<boolean>
	local value = openValues[id]
	if not value then
		value = rootScope:Value(false)
		openValues[id] = value
	end
	return value
end

local function isOverlay(id: string): boolean
	local def = defs[id]
	return def ~= nil and def.overlay == true
end

local function bump()
	if changed then
		changed:set(Fusion.peek(changed) + 1)
	end
end

-- Roblox locks the cursor to the screen centre in first person unless a visible GuiButton has Modal = true.
local cursorRelease: TextButton? = nil

local function updateCursor()
	if cursorRelease then
		cursorRelease.Visible = #stack > 0 or modalScope ~= nil
	end
end

-- UI plan phase 2: the HUD parts under the open normal windows step out of sight (UI/HudCover).
local function reportCover()
	bump()
	updateCursor()
	local roots: { GuiObject } = {}
	for _, id in stack do
		local window = open[id]
		if window and window.root and not isOverlay(id) then
			table.insert(roots, window.root)
		end
	end
	HudCover.SetWindows(roots)
end

local function bringToFront(id: string)
	local window = open[id]
	if not window then
		return
	end
	local index = table.find(stack, id)
	if index then
		table.remove(stack, index)
	end
	table.insert(stack, id)
	if not isOverlay(id) then
		WindowRules.onFocus(rules, id)
	end
	zCounter += 1
	window.z:set(zCounter)
	bump()
end

-- HUD R02: the size of a window class (Logic/WindowFrame.SIZES), for `size` in a Register call.
function WindowManager.Size(class: WindowFrame.SizeClass): Vector2
	local size = WindowFrame.size(class)
	return Vector2.new(size.w, size.h)
end

-- HUD R02 (okno, audit P3): the (?) help of the main windows, by window id (InfoTip, at most 240 characters).
local HELP: { [string]: string } = {
	character = "ui.help.character",
	inventory = "ui.help.inventory",
	skills = "ui.help.skills",
	quests = "ui.help.quests",
	map = "ui.help.map",
	shop = "ui.help.shop",
	blacksmith = "ui.help.forge",
	weaponsmith = "ui.help.forge",
	armorer = "ui.help.forge",
	jeweler = "ui.help.forge",
	achievements = "ui.help.achievements",
	auction = "ui.help.auction",
	deposit = "ui.help.deposit",
	alchemy = "ui.help.alchemy",
	mail = "ui.help.mail",
}

function WindowManager.Register(def: WindowDef)
	assert(defs[def.id] == nil, `WindowManager: window '{def.id}' registered twice`)
	defs[def.id] = def
end

-- Studio review 2026-10-21 (UiDevController, `/ui list`): the registered window ids and the open ones, sorted.
function WindowManager.Ids(): ({ string }, { string })
	local all, shown = {}, {}
	for id in defs do
		table.insert(all, id)
		if open[id] then
			table.insert(shown, id)
		end
	end
	table.sort(all)
	table.sort(shown)
	return all, shown
end

function WindowManager.IsOpen(id: string): Fusion.Value<boolean>
	return openValue(id)
end

-- W28: plays the closing motion of a window or dialog that already left the bookkeeping (no clicks reach it),
-- then cleans it up.
-- Returns what removes it at once.
local function closeLater(scope: Scope, closing: Fusion.Value<boolean>, root: GuiObject?): () -> ()
	if root then
		root.Interactable = false
	end
	closing:set(true)
	local gone = false
	local function remove()
		if not gone then
			gone = true
			Fusion.doCleanup(scope)
		end
	end
	task.delay(Theme.Anim.WindowCloseTime, remove)
	return remove
end

-- Owner 2026-12-29 ("the windows jump while I talk to an NPC"): the NPC window that closed a moment ago. The next one
-- of the same talk takes its place at once: the old one goes without its closing motion, the new one stands still.
local SWAP_TIME = 0.15
local npcLeft: { at: number, centred: boolean, remove: () -> () }? = nil

-- Removes one window from the screen (no pairing rules). W28: with the closing motion unless `instant`.
local dropModalsOf: (id: string) -> ()

local function destroyWindow(id: string, instant: boolean?)
	local window = open[id]
	if not window then
		return
	end
	open[id] = nil
	local index = table.find(stack, id)
	if index then
		table.remove(stack, index)
	end
	if instant then
		Fusion.doCleanup(window.scope)
	else
		local remove = closeLater(window.scope, window.closing, window.root)
		if WindowRules.isNpc(id) then
			npcLeft = { at = os.clock(), centred = not WindowRules.bringsBackpack(id), remove = remove }
		end
		Sounds.play("close") -- audit R01 P2 (ui.close; several at once play once, the repeat window)
	end
	openValue(id):set(false)
	reportCover()
	dropModalsOf(id)
end

local function destroyAll(ids: { string })
	for _, id in ids do
		destroyWindow(id)
	end
end

-- Closes a window and whatever closes with it (the companion backpack after the last service, S29).
function WindowManager.Close(id: string)
	if not open[id] then
		return
	end
	if isOverlay(id) then
		destroyWindow(id)
		return
	end
	local closing = WindowRules.onClose(rules, id)
	if #closing == 0 then
		closing = { id } -- out of sync: close it anyway
	end
	destroyAll(closing)
end

-- Closes several windows through the pairing rules (walking away from an NPC, death, map change).
function WindowManager.CloseMany(ids: { string })
	destroyAll(WindowRules.onCloseMany(rules, ids))
end

-- Closes every service window and its companion backpack.
function WindowManager.CloseServices()
	WindowManager.CloseMany(WindowRules.openServices(rules))
end

local openWindow: (id: string, offset: Vector2?, still: boolean?) -> ()

-- The portrait's right edge and the line under it (its bars and level badge) in the windows' layer.
local function portraitEdges(screen: Vector2): (number, number)
	local k = HudZones.frameScale(screen.X, false)
	local size = HudZones.FRAME_PC.portrait
	return HudStack.MARGIN + size.w * k,
		Fusion.peek(Scale.TopBar) / Scale.get() + HudStack.MARGIN + size.h * k + HudStack.GAP
end

-- Desktop offsets of a backpack + service pair (Logic/WindowFrame.pair: backpack on the left, service on the right).
-- UI review 2: on a laptop the pair starts under the portrait, so its bars and level badge stay in sight.
local function pairOffsets(serviceId: string): (Vector2, Vector2)
	local inventory = defs[INVENTORY]
	local service = defs[serviceId]
	local bag = if inventory then inventory.size else Vector2.zero
	local other = if service then service.size else Vector2.zero
	local screen = Fusion.peek(Scale.VirtualSize)
	local _, under = portraitEdges(screen)
	local left, right = WindowFrame.pair(
		{ w = other.X, h = other.Y },
		{ w = bag.X, h = bag.Y },
		if service and service.centred then nil else screen.X,
		screen.Y,
		under
	)
	return Vector2.new(left.x, left.y), Vector2.new(right.x, right.y)
end

-- The desktop offset of an NPC window without the backpack (Logic/WindowFrame.npcPlace): the centre (owner 2026-12-09).
local function npcOffset(): Vector2
	local inventory = defs[INVENTORY]
	local bag = if inventory then inventory.size else Vector2.zero
	local place = WindowFrame.npcPlace({ w = bag.X, h = bag.Y }, false)
	return Vector2.new(place.x, place.y)
end

-- Owner 2026-12-09: a service opening beside the backpack where a centred NPC window stood (the dialogue's "Trade")
-- glides from the centre to its side of the pair instead of appearing 286 px to the right. A drag ends the glide.
local SLIDE_TIME = 0.25
local function slide(entry: OpenWindow, from: Vector2, to: Vector2)
	if (to - from).Magnitude < 1 then
		return
	end
	entry.place:set(from)
	local started = os.clock()
	local last = from
	local connection: RBXScriptConnection
	connection = RunService.RenderStepped:Connect(function()
		if Fusion.peek(entry.place) ~= last then
			connection:Disconnect() -- dragged meanwhile
			return
		end
		local t = math.min(1, (os.clock() - started) / SLIDE_TIME)
		last = from:Lerp(to, 1 - (1 - t) ^ 3)
		entry.place:set(last)
		if t >= 1 then
			connection:Disconnect()
		end
	end)
	table.insert(entry.scope, connection)
end

local function topService(): string?
	for i = #rules.open, 1, -1 do
		local id = rules.open[i]
		if WindowRules.isService(id) and open[id] then
			return id
		end
	end
	return nil
end

function WindowManager.Open(id: string)
	if not defs[id] then
		log:warn("unknown window '%s'", id)
		return
	end
	if isOverlay(id) then
		if open[id] then
			bringToFront(id)
			return
		end
		-- Overlay (dev panel): at the right edge on desktop, nothing else closes.
		local def = defs[id]
		local screen = Fusion.peek(Scale.VirtualSize)
		local desktop = not Fusion.peek(Device.Touch)
		openWindow(id, if desktop then Vector2.new(math.max(0, screen.X / 2 - def.size.X / 2 - 16), 0) else nil)
		return
	end
	local plan = WindowRules.onOpen(rules, id)
	-- a centred NPC window (no backpack beside it) closing for the one opening now
	local fromCentre = false
	destroyAll(plan.close)
	local left = npcLeft
	npcLeft = nil
	local swap = left ~= nil
		and os.clock() - left.at < SWAP_TIME
		and WindowRules.isNpc((WindowRules.resolve(rules, id)))
	if left and swap then
		left.remove()
		fromCentre = left.centred
	end
	if #plan.open == 0 then
		local target = WindowRules.resolve(rules, id)
		bringToFront(target)
		return
	end
	local desktop = not Fusion.peek(Device.Touch)
	for _, openId in plan.open do
		if not defs[openId] then
			log:warn("unknown window '%s'", openId)
			WindowRules.onClose(rules, openId)
			continue
		end
		local offset: Vector2? = nil
		local glide = false
		local backpack = open[INVENTORY]
		if desktop and WindowRules.bringsBackpack(openId) then
			local invOffset, serviceOffset = pairOffsets(openId)
			if backpack and not table.find(plan.open, INVENTORY) then
				-- The backpack was already open: it moves next to the new service.
				backpack.place:set(invOffset)
			end
			offset = serviceOffset
			glide = fromCentre
		elseif desktop and WindowRules.isNpc(openId) then
			-- Owner 2026-12-09: the NPC windows without the backpack (the dialogue, a quest page, the vault, the
			-- Huntmaster's shop) stand in the centre of the screen.
			offset = npcOffset()
		elseif desktop and openId == INVENTORY then
			-- Next to the service opening with it, else next to the open one, which steps aside to make room.
			local service: string? = nil
			for _, other in plan.open do
				if WindowRules.bringsBackpack(other) then
					service = other
				end
			end
			if not service then
				service = topService()
				local window = if service then open[service] else nil
				if service and window then
					local _, serviceOffset = pairOffsets(service)
					window.place:set(serviceOffset)
				end
			end
			if service then
				offset = (pairOffsets(service))
			end
		end
		openWindow(openId, offset, swap and WindowRules.isNpc(openId))
		local entry = open[openId]
		if glide and entry and offset then
			slide(entry, Vector2.zero, offset)
		end
	end
end

-- A build function's result: its bare content, or Window.Parts.
local function partsOf(built: any): Window.Parts
	if type(built) == "table" and built.Content ~= nil then
		return built :: Window.Parts
	end
	return { Content = built }
end

-- UI package C: on a touch screen every window covers the whole screen, so a service and the backpack next to it
-- swap places from their title bars: "Plecak" on the service, "‹ <service>" on the backpack (WindowRules.partner;
-- both stay open). While it shows, the switch takes the place of the window's own header action.
local function headerAction(scope: Scope, id: string, own: Window.HeaderAction?): Window.HeaderAction?
	if id ~= INVENTORY and not WindowRules.bringsBackpack(id) then
		return own
	end
	local partner = scope:Computed(function(use): string?
		if changed then
			use(changed)
		end
		if not use(Device.Touch) then
			return nil
		end
		local other = WindowRules.partner(rules, id)
		return if other and defs[other] then other else nil
	end)
	return {
		Name = "Switch",
		Text = scope:Computed(function(use): string
			local other = use(partner)
			if other == INVENTORY then
				return Text.get(use, "ui.window.backpack")
			elseif other then
				local def = defs[other]
				local name = if def.title then def.title(use) else Text.get(use, def.titleKey)
				return Text.get(use, "ui.window.back", { window = name })
			end
			return if own then use(own.Text) else ""
		end),
		Visible = scope:Computed(function(use): boolean
			if use(partner) then
				return true
			end
			return own ~= nil and (own.Visible == nil or use(own.Visible) == true)
		end),
		OnClick = function()
			local other = Fusion.peek(partner)
			if other then
				WindowManager.Open(other)
			elseif own then
				own.OnClick()
			end
		end,
	}
end

openWindow = function(id: string, offset: Vector2?, still: boolean?)
	local def = defs[id]
	local scope = rootScope:innerScope()
	local z = scope:Value(zCounter)
	local closing = scope:Value(false)
	local place = scope:Value(offset or Vector2.zero)
	local entry: OpenWindow = { scope = scope, z = z, closing = closing, place = place }
	open[id] = entry
	local function close()
		WindowManager.Close(id)
	end
	local parts = partsOf(def.build(scope, close))
	if not offset and not def.frame and not parts.Zoom and not Fusion.peek(Device.Touch) then
		-- UI review 2: a wide window alone on a laptop leaves the portrait's bars in sight
		local screen = Fusion.peek(Scale.VirtualSize)
		local right, under = portraitEdges(screen)
		local at = WindowFrame.solo({ w = def.size.X, h = def.size.Y }, { w = screen.X, h = screen.Y }, right, under)
		place:set(Vector2.new(at.x, at.y))
	end
	local root = if def.frame
		then def.frame(scope, {
			Content = parts.Content,
			Close = close,
			Closing = closing,
			ZIndex = z,
			OnFocus = function()
				bringToFront(id)
			end,
		})
		else Window(scope, {
				Name = `Window_{id}`,
				Title = parts.Title or (if def.title then scope:Computed(def.title) else Text.T(scope, def.titleKey)),
				Size = def.size,
				Place = place,
				Surface = UiWindows.surface(id), -- S135/S136: parchment and iron (Data/UiWindows)
				ZIndex = z,
				Closing = closing,
				Still = still,
				OnClose = close,
				OnFocus = function()
					bringToFront(id)
				end,
				Footer = parts.Footer,
				Scroll = parts.Scroll,
				HeaderAction = headerAction(scope, id, parts.HeaderAction),
				Help = parts.Help or (if HELP[id] then Text.T(scope, HELP[id]) else nil),
				Corner = parts.Corner,
				CornerRoom = parts.CornerRoom,
				Scene = parts.Scene,
				Zoom = parts.Zoom,
				[Fusion.Children] = parts.Content,
			}) :: GuiObject
	entry.root = root
	root.Parent = UIController.GetLayer("Windows")
	bringToFront(id)
	openValue(id):set(true)
	reportCover()
	Sounds.play("open")
end

-- Toggle with the backpack alias (S29): B toggles the character window. Owner 2026-11-10: the window has no tabs any
-- more (its secondary parts fold, UI/Components/Section), so B on the open window always closes it.
function WindowManager.Toggle(id: string)
	if isOverlay(id) then
		if open[id] then
			WindowManager.Close(id)
		else
			WindowManager.Open(id)
		end
		return
	end
	local target = WindowRules.resolve(rules, id)
	if open[target] then
		WindowManager.Close(target)
	else
		WindowManager.Open(id)
	end
end

function WindowManager.CloseAll()
	WindowRules.closeAll(rules)
	for id in open do
		destroyWindow(id)
	end
end

-- Closes the top-most window (normal windows before overlays; a service together with its companion
-- backpack). Returns false when none was open.
function WindowManager.CloseTop(): boolean
	local closing = WindowRules.onEscape(rules)
	if #closing > 0 then
		destroyAll(closing)
		return true
	end
	for i = #stack, 1, -1 do
		local id = stack[i]
		if not isOverlay(id) then
			-- Not tracked by the rules (should not happen): close it directly.
			destroyWindow(id)
			return true
		end
	end
	local top = stack[#stack]
	if top then
		destroyWindow(top)
		return true
	end
	return false
end

-- S100: a normal (non-overlay) window is open (windows that open on their own wait until the player closes it).
function WindowManager.AnyOpen(): boolean
	for _, id in stack do
		if not isOverlay(id) then
			return true
		end
	end
	return false
end

function WindowManager.HasModal(): boolean
	return modalScope ~= nil
end

local function showNextModal()
	if modalScope then
		return
	end
	if #modalQueue == 0 then
		ItemTooltip.setBlocked(false)
		Tooltip.hide()
		return
	end
	-- The question must not sit under an item tooltip (FIX 2026-10-15).
	ItemTooltip.setBlocked(true)
	Tooltip.hide()
	local spec = table.remove(modalQueue, 1) :: Modal.Spec
	local scope = rootScope:innerScope()
	modalScope = scope
	modalWindow = spec.Window
	updateCursor()
	local closing = scope:Value(false)
	local root: GuiObject? = nil
	local props = table.clone(spec) :: any
	props.Closing = closing
	props.Close = function()
		if modalScope == scope then
			modalScope = nil
			modalCancel = nil
			updateCursor()
			-- W28: the dialog shrinks away first; the next one in the queue follows once it is gone
			closeLater(scope, closing, root)
			task.delay(Theme.Anim.WindowCloseTime, showNextModal)
		end
	end
	if spec.CancelText then
		modalCancel = function()
			if spec.OnCancel then
				spec.OnCancel()
			end
			props.Close()
		end
	end
	local dialog = Modal(scope, props) :: GuiObject
	root = dialog
	dialog.Parent = UIController.GetLayer("Modals")
	HudCover.SetModal(dialog) -- package B: the band's messages keep off the dialog (UI/Notify)
	Sounds.play("open")
end

function WindowManager.ShowModal(spec: Modal.Spec)
	table.insert(modalQueue, spec)
	showNextModal()
end

-- A closed window's questions: the waiting ones go, the visible one is cancelled.
function dropModalsOf(id: string)
	for i = #modalQueue, 1, -1 do
		if modalQueue[i].Window == id then
			table.remove(modalQueue, i)
		end
	end
	if modalScope and modalWindow == id and modalCancel then
		modalCancel()
	end
end

-- Cancels the visible modal (as if Cancel was pressed) and drops queued ones.
function WindowManager.DismissModals()
	table.clear(modalQueue)
	local scope = modalScope
	if scope then
		modalScope = nil
		modalCancel = nil
		updateCursor()
		Fusion.doCleanup(scope)
	end
	ItemTooltip.setBlocked(false)
end

function WindowManager.SetHotkeysEnabled(enabled: boolean)
	hotkeysEnabled = enabled
end

-- S102: for CutsceneController: whether window hotkeys work now.
function WindowManager.HotkeysEnabled(): boolean
	return hotkeysEnabled
end

-- S102: for CutsceneController: an Escape action that wins over everything else while set (skipping a cutscene).
local escapeOverride: (() -> ())? = nil

function WindowManager.SetEscapeOverride(handler: (() -> ())?)
	escapeOverride = handler
end

-- Extra Escape steps between "close the top window" and "open the menu" (e.g. clear the combat target); the first one
-- that returns true consumed the key. Owner 2026-12-07: several (the guide's walk stops before the target clears);
-- `first` puts a step ahead of the others.
local escapeHandlers: { () -> boolean } = {}

function WindowManager.AddEscapeHandler(handler: () -> boolean, first: boolean?)
	if first then
		table.insert(escapeHandlers, 1, handler)
	else
		table.insert(escapeHandlers, handler)
	end
end

local function onEscape()
	local override = escapeOverride
	if override then
		override()
		return
	end
	if modalScope then
		-- Escape on a modal behaves like Cancel; a modal without Cancel stays.
		if modalCancel then
			modalCancel()
		end
		return
	end
	if WindowManager.CloseTop() then
		return
	end
	for _, handler in escapeHandlers do
		if handler() then
			return
		end
	end
	if hotkeysEnabled and defs[WindowManager.MenuWindowId] then
		WindowManager.Open(WindowManager.MenuWindowId)
	end
end

function WindowManager.Init(registry)
	UIController = registry.Get("UIController")
	rootScope = UIController.Scope
	changed = rootScope:Value(0)
end

function WindowManager.Start()
	-- in the Modals layer: a scene hides the Windows layer, and a hidden button releases nothing
	cursorRelease = rootScope:New("TextButton")({
		Name = "CursorRelease",
		Modal = true,
		Visible = #stack > 0 or modalScope ~= nil,
		Size = UDim2.fromOffset(1, 1),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		Selectable = false,
		Parent = UIController.GetLayer("Modals"),
	}) :: TextButton
	-- Death and map changes end every service (and take the companion backpack along).
	rootScope:Observer(State.Value({ "death" })):onChange(function()
		if State.Get({ "death" }) ~= nil then
			WindowManager.CloseServices()
		end
	end)
	rootScope:Observer(State.Value({ "character", "location", "map" })):onChange(function()
		WindowManager.CloseServices()
	end)
	UserInputService.InputBegan:Connect(function(input, gameProcessed)
		if input.UserInputType ~= Enum.UserInputType.Keyboard then
			return
		end
		if Keybinds.isCapturing() then
			return -- the options window is waiting for a new key (Esc there only cancels)
		end
		if input.KeyCode == Enum.KeyCode.Escape then
			onEscape()
			return
		end
		if gameProcessed or not hotkeysEnabled or modalScope then
			return
		end
		-- Overlay keys first (the dev panel's F8 wins over a player's own binding of F8).
		for id, def in defs do
			if def.overlay and def.hotkey == input.KeyCode and (def.enabled == nil or def.enabled()) then
				WindowManager.Toggle(id)
				return
			end
		end
		for id, def in defs do
			if def.overlay or (def.enabled and not def.enabled()) then
				continue
			end
			-- Rebindable windows (S17) follow Data/Keybinds; others keep their registered key.
			local action = `win_{id}`
			local matches = if KeybindData.get(action)
				then Keybinds.is(input.KeyCode, action)
				else def.hotkey == input.KeyCode
			if matches then
				WindowManager.Toggle(id)
				return
			end
		end
	end)
end

return WindowManager
