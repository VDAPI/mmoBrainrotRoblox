--!strict
-- HUD R02 (owner 2026-12-15: "elementy przesuwne, da się różne rzeczy usuwać, zmniejszać, zwiększać"): the
-- "Układ HUD" mode where the player moves, hides and scales every HUD element (package `dostosowanie`,
-- docs/zespol/hud/R02-PLAN.md §5). Entry points (the ☰ menu, Settings) call `HudEditor.open()`; ScreenController
-- mounts the overlay once with the HUD (`HudEditor.mount`).
-- While it is open the HUD shows the editor's draft (UI/HudSlots.Draft, a whole per-device value of Logic/HudLayout):
-- every element registered with UI/HudSlots (`bind`, `register`, UI/HudDrag) gets a frame with its name; a drag moves
-- it (kept whole on the screen, snapped to the screen's edges, the HUD's margin and other elements within
-- HudLayout.SNAP px, with guide lines), a click selects it and its toolbar scales it (−/+, 70–130% by 5%), hides it
-- (not life, the action bar, the menu) or puts it back; the quest tracker takes a size grip instead of a scale.
-- A drop on the HUD's own places (Logic/HudLayout.reserved) slides to the nearest free place, as UI/HudDrag does.
-- Elements over each other turn red and the panel warns, never blocks. "Gotowe" saves (SetSetting "hud", at most
-- twice a second), "Anuluj" and Esc drop the draft. Touch: grips and buttons at least 52 px. Family A, iron surface.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Button = require(script.Parent.Parent.Components.Button)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudLayout = require(ReplicatedStorage.Shared.Logic.HudLayout)
local HudSlots = require(script.Parent.Parent.HudSlots)
local Net = require(ReplicatedStorage.Shared.Net)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Scale = require(script.Parent.Parent.Scale)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local HudEditor = {}

local opened = false
local listeners: { (boolean) -> () } = {}

local function emit()
	for _, fn in listeners do
		task.spawn(fn, opened)
	end
end

-- Opens the layout mode (does nothing while it is already open).
function HudEditor.open()
	if opened then
		return
	end
	opened = true
	emit()
end

function HudEditor.close()
	if not opened then
		return
	end
	opened = false
	emit()
end

function HudEditor.isOpen(): boolean
	return opened
end

-- `fn(open)` after every change; returns a function that stops listening.
function HudEditor.onChanged(fn: (boolean) -> ()): () -> ()
	table.insert(listeners, fn)
	return function()
		local i = table.find(listeners, fn)
		if i then
			table.remove(listeners, i)
		end
	end
end

-- The least time between two saves (SetSetting allows 2 a second, Net/Definitions).
local SAVE_GAP = 0.5
local DEAD_ZONE = 6 -- screen pixels the pointer moves before a press becomes a drag
local GRIP, GRIP_TOUCH = 28, 52 -- toolbar buttons and the size grip (touch: at least 52)
local TAG_H = 20 -- the name tag over a frame
local SCALE_LABEL_W = 46
local SHOW_W = 100
local PANEL_W, PANEL_W_TOUCH = 380, 440
local HIDDEN_ROWS = 4 -- rows of the hidden list before it scrolls

local lastSave = -math.huge
local queued: any = nil
-- Sends `value` now, or once SAVE_GAP has passed since the last save (only the newest value goes).
local function save(value: any)
	local wait = lastSave + SAVE_GAP - os.clock()
	if wait <= 0 and queued == nil then
		lastSave = os.clock()
		Net.Send("SetSetting", "hud", value)
		return
	end
	local first = queued == nil
	queued = value
	if first then
		task.delay(math.max(0, wait), function()
			local now = queued
			queued = nil
			lastSave = os.clock()
			Net.Send("SetSetting", "hud", now)
		end)
	end
end

local function sameEntry(a: HudLayout.Entry?, b: HudLayout.Entry?): boolean
	if a == nil or b == nil then
		return a == b
	end
	return a.x == b.x and a.y == b.y and a.w == b.w and a.h == b.h and a.s == b.s and a.hidden == b.hidden
end

local function sameMap(a: { [string]: HudLayout.Entry }, b: { [string]: HudLayout.Entry }): boolean
	for id, e in a do
		if not sameEntry(e, b[id]) then
			return false
		end
	end
	for id, e in b do
		if not sameEntry(e, a[id]) then
			return false
		end
	end
	return true
end

-- Whether `item` is drawn now: it and every frame above it are visible and its ScreenGui is on.
local function drawn(item: GuiObject): boolean
	if not item:IsDescendantOf(game) or item.AbsoluteSize.X <= 0 or item.AbsoluteSize.Y <= 0 then
		return false
	end
	local node: Instance? = item
	while node do
		if node:IsA("GuiObject") and not node.Visible then
			return false
		elseif node:IsA("LayerCollector") then
			return node.Enabled
		end
		node = node.Parent
	end
	return false
end

export type MountProps = {
	CloseWindows: (() -> ())?, -- WindowManager.CloseAll: no window covers the HUD while it is laid out
	SetEscape: ((handler: (() -> ())?) -> ())?, -- WindowManager.SetEscapeOverride: Esc cancels
	SetHotkeys: ((enabled: boolean) -> ())?, -- WindowManager.SetHotkeysEnabled: no window opens meanwhile
}

type Geom = { rect: HudLayout.Rect, shown: boolean }
type Drag = {
	id: string,
	mode: string, -- "move" | "size"
	start: Vector2,
	rect: HudLayout.Rect,
	moving: boolean,
}
type Guides = { x: number?, y: number? }

-- The overlay of the layout mode, made once in `parent` (the Modals layer's Root); it shows while the mode is open.
function HudEditor.mount(scope: Scope, parent: Instance, props: MountProps?): Instance
	local p: MountProps = props or {}
	local isOpen = scope:Value(false)
	local selected = scope:Value(nil :: string?)
	local guides = scope:Value({} :: Guides)
	local tick = scope:Value(0)
	local touch = Device.Touch
	local overlay: Frame? = nil
	local drag: Drag? = nil

	local function draft(): any
		return Fusion.peek(HudSlots.Draft)
	end
	local function device(): string
		return Fusion.peek(HudSlots.DeviceKey)
	end
	local function entryNow(id: string): HudLayout.Entry?
		return HudLayout.entryOf(draft(), device(), id)
	end
	local function setEntry(id: string, entry: HudLayout.Entry?)
		HudSlots.Draft:set(HudLayout.setEntry(draft(), device(), id, entry))
	end
	-- element `id`'s entry with `change` laid over it (a field set to false is dropped)
	local function patch(id: string, change: { [string]: any })
		local now: { [string]: any } = table.clone((entryNow(id) or {}) :: any)
		for key, value in change do
			now[key] = if value == false then nil else value
		end
		setEntry(id, now :: any)
	end

	local function finish(keep: boolean)
		if not Fusion.peek(isOpen) then
			return
		end
		local value = draft()
		if keep and value ~= nil then
			local clean = HudLayout.normalize(value)
			local before = HudLayout.normalize(Fusion.peek(HudSlots.Saved))
			if not (sameMap(clean.pc, before.pc) and sameMap(clean.phone, before.phone)) then
				HudSlots.SetPending(clean)
				save(clean)
			end
		end
		drag = nil
		HudEditor.close()
	end

	local function onOpen(open: boolean)
		if open == Fusion.peek(isOpen) then
			return
		end
		if open then
			if p.CloseWindows then
				p.CloseWindows()
			end
			HudSlots.Draft:set(HudLayout.normalize(Fusion.peek(HudSlots.Value)))
			HudSlots.Editing:set(true)
			selected:set(nil)
			if p.SetEscape then
				p.SetEscape(function()
					finish(false)
				end)
			end
			if p.SetHotkeys then
				p.SetHotkeys(false)
			end
		else
			HudSlots.Draft:set(nil)
			HudSlots.Editing:set(false)
			guides:set({})
			drag = nil
			if p.SetEscape then
				p.SetEscape(nil)
			end
			if p.SetHotkeys then
				p.SetHotkeys(true)
			end
		end
		isOpen:set(open)
	end
	table.insert(scope, HudEditor.onChanged(onOpen))
	table.insert(scope, function()
		-- the HUD went away (the select screen): nothing stays half-edited
		if Fusion.peek(isOpen) then
			onOpen(false)
		end
		opened = false
	end)
	if opened then
		task.defer(onOpen, true)
	end

	-- the elements' rectangles are measured again every frame while the mode is open
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function()
			if Fusion.peek(isOpen) then
				tick:set(Fusion.peek(tick) + 1)
			end
		end)
	)
	-- id -> its rectangle (virtual px of the HUD's layer) and whether it is drawn now
	local geom = scope:Computed(function(use): { [string]: Geom }
		use(tick)
		local out: { [string]: Geom } = {}
		local dev = use(HudSlots.DeviceKey)
		for id, item in use(HudSlots.Bound) do
			local rect = HudSlots.rectOf(item)
			if rect and HudLayout.onDevice(id, dev) then
				out[id] = { rect = rect, shown = drawn(item) }
			end
		end
		return out
	end)
	-- the layer's corner in the overlay's virtual px (the Modals layer and the HUD's layer keep other safe insets)
	local offset = scope:Computed(function(use): Vector2
		use(tick)
		local layer = HudSlots.layer()
		local frame = overlay
		local k = Scale.get()
		if not layer or not frame or k <= 0 then
			return Vector2.zero
		end
		return (layer.AbsolutePosition - frame.AbsolutePosition) / k
	end)
	-- the ids the player changed in this draft (the overlap warning names only those)
	local changed = scope:Computed(function(use): { [string]: boolean }
		local out: { [string]: boolean } = {}
		local value = use(HudSlots.Draft)
		if value == nil then
			return out
		end
		local dev = use(HudSlots.DeviceKey)
		local now = HudLayout.forDevice(value, dev)
		local before = HudLayout.forDevice(use(HudSlots.Saved), dev)
		for _, id in HudLayout.IDS do
			if not sameEntry(now[id], before[id]) then
				out[id] = true
			end
		end
		return out
	end)
	local overlapping = scope:Computed(function(use): { [string]: boolean }
		local rects: { [string]: HudLayout.Rect } = {}
		for id, g in use(geom) do
			if g.shown then
				rects[id] = g.rect
			end
		end
		local out: { [string]: boolean } = {}
		for _, pair in HudLayout.overlaps(rects, use(changed)) do
			out[pair[1]] = true
			out[pair[2]] = true
		end
		return out
	end)
	local overlapCount = scope:Computed(function(use): number
		local n = 0
		for _ in use(overlapping) do
			n += 1
		end
		return n
	end)
	local hiddenIds = scope:Computed(function(use): { string }
		local value = use(HudSlots.Draft)
		local dev = use(HudSlots.DeviceKey)
		local out: { string } = {}
		for _, id in HudLayout.hiddenIds(value, dev) do
			if HudLayout.onDevice(id, dev) then
				table.insert(out, id)
			end
		end
		return out
	end)
	local grip = scope:Computed(function(use): number
		return if use(touch) then GRIP_TOUCH else GRIP
	end)

	-- owner 2026-12-08 rule kept (Logic/HudLayout.reserved): a drop on the HUD's own places (the target band, the
	-- message zone, the PC card slot; a phone's target, M and thumb zones) slides to the nearest free place
	local function settle(id: string)
		local e = entryNow(id)
		local g = Fusion.peek(geom)[id]
		if not e or e.x == nil or e.y == nil or not g then
			return
		end
		local screen = Fusion.peek(Scale.HudSize)
		local w, h = g.rect.right - g.rect.left, g.rect.bottom - g.rect.top
		local x, y = (e.x :: number) * screen.X, (e.y :: number) * screen.Y
		local rect = { left = x, top = y, right = x + w, bottom = y + h }
		local touchNow = Fusion.peek(touch) == true
		local compact = Fusion.peek(PhoneLayout.Compact) == true
		local panel = HudLayout.isPanel(id)
		if HudLayout.usable(rect, screen.X, screen.Y, touchNow, compact, panel) then
			return
		end
		local nx, ny = HudLayout.nearestUsable(rect, screen.X, screen.Y, touchNow, compact, panel)
		if nx and ny then
			local entry = HudLayout.entryAt(nx, ny, screen.X, screen.Y)
			patch(id, { x = entry.x, y = entry.y })
		end
	end

	local function begin(id: string, mode: string, input: InputObject)
		local kind = input.UserInputType
		if kind ~= Enum.UserInputType.MouseButton1 and kind ~= Enum.UserInputType.Touch then
			return
		end
		local g = Fusion.peek(geom)[id]
		if not g then
			return
		end
		selected:set(id)
		drag = {
			id = id,
			mode = mode,
			start = Vector2.new(input.Position.X, input.Position.Y),
			rect = g.rect,
			moving = false,
		}
	end
	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input)
			local d = drag
			local kind = input.UserInputType
			if not d or (kind ~= Enum.UserInputType.MouseMovement and kind ~= Enum.UserInputType.Touch) then
				return
			end
			local pointer = Vector2.new(input.Position.X, input.Position.Y)
			if not d.moving and (pointer - d.start).Magnitude < DEAD_ZONE then
				return
			end
			d.moving = true
			local k = Scale.get()
			if k <= 0 then
				return
			end
			local delta = (pointer - d.start) / k
			local screen = Fusion.peek(Scale.HudSize)
			local r = d.rect
			local w, h = r.right - r.left, r.bottom - r.top
			if d.mode == "size" then
				-- the quest tracker: its own width and height (its scale stays 1)
				local nw, nh = HudLayout.clampSize(d.id, w + delta.X, h + delta.Y)
				local entry = HudLayout.entryAt(r.left, r.top, screen.X, screen.Y, nw, nh)
				patch(d.id, { x = entry.x, y = entry.y, w = entry.w, h = entry.h })
				return
			end
			local moved = {
				left = r.left + delta.X,
				top = r.top + delta.Y,
				right = r.right + delta.X,
				bottom = r.bottom + delta.Y,
			}
			local others: { HudLayout.Rect } = {}
			for id, g in Fusion.peek(geom) do
				if id ~= d.id and g.shown then
					table.insert(others, g.rect)
				end
			end
			local x, y, lineX, lineY = HudLayout.snap(moved, others, screen.X, screen.Y)
			guides:set({ x = lineX, y = lineY })
			local entry = HudLayout.entryAt(x, y, screen.X, screen.Y)
			patch(d.id, { x = entry.x, y = entry.y })
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input)
			local kind = input.UserInputType
			local d = drag
			if d and (kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch) then
				drag = nil
				guides:set({})
				if d.moving then
					settle(d.id)
				end
			end
		end)
	)

	-- a small iron button of an element's toolbar
	local function toolButton(s: Scope, text: Fusion.UsedAs<string>, order: number, onClick: () -> ()): Instance
		return s:New("TextButton")({
			Name = "Tool",
			LayoutOrder = order,
			Size = s:Computed(function(use): UDim2
				local label: string = use(text)
				local g = use(grip)
				local w = math.max(g, TextMeasure.width(use, label, Theme.Fonts.BodyBold, Theme.TextSize.Caption) + 16)
				return UDim2.fromOffset(w, g)
			end),
			BackgroundColor3 = Theme.Iron.Raised,
			AutoButtonColor = true,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Iron.Text,
			ZIndex = 4,
			[OnEvent("Activated")] = onClick,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					Color = Theme.Iron.Border,
					Thickness = Theme.Stroke.Thin,
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				}),
			},
		})
	end

	-- one element's frame: its box (drag to move, click to select), its name and, when selected, its toolbar
	local function elementFrame(s: Scope, id: string): Instance
		local def = HudLayout.ELEMENTS[id]
		local g = s:Computed(function(use): Geom?
			return use(geom)[id]
		end)
		local isSelected = s:Computed(function(use): boolean
			return use(selected) == id
		end)
		local scaleText = s:Computed(function(use): string
			local e = HudLayout.entryOf(use(HudSlots.Draft), use(HudSlots.DeviceKey), id)
			return Text.get(use, "hud.layout.scale", { n = math.floor(HudLayout.scaleOf(e) * 100 + 0.5) })
		end)
		local function step(dir: number)
			local s2 = HudLayout.stepScale(id, HudLayout.scaleOf(entryNow(id)), dir)
			patch(id, { s = if s2 == 1 then false else s2 })
		end
		-- the toolbar stands over the frame, or under it near the top of the screen
		local barAbove = s:Computed(function(use): boolean
			local now = use(g)
			return now ~= nil and now.rect.top > use(grip) + TAG_H + 16
		end)
		local tools: { Instance } = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				Padding = UDim.new(0, 4),
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
			}),
		}
		if HudLayout.canScale(id) then
			table.insert(
				tools,
				toolButton(s, "−", 1, function()
					step(-1)
				end)
			)
			table.insert(
				tools,
				s:New("TextLabel")({
					LayoutOrder = 2,
					Size = s:Computed(function(use): UDim2
						return UDim2.fromOffset(SCALE_LABEL_W, use(grip))
					end),
					BackgroundTransparency = 1,
					Text = scaleText,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Iron.Text,
					ZIndex = 4,
				})
			)
			table.insert(
				tools,
				toolButton(s, "+", 3, function()
					step(1)
				end)
			)
		end
		if def.hide then
			table.insert(
				tools,
				toolButton(s, Text.T(s, "hud.layout.hide"), 4, function()
					patch(id, { hidden = true })
					selected:set(nil)
				end)
			)
		else
			local locked = Text.T(s, "hud.layout.locked")
			table.insert(
				tools,
				s:New("TextLabel")({
					LayoutOrder = 4,
					Size = s:Computed(function(use): UDim2
						local label: string = use(locked)
						local w = TextMeasure.width(use, label, Theme.Fonts.Body, Theme.TextSize.Tiny) + 8
						return UDim2.fromOffset(w, use(grip))
					end),
					BackgroundTransparency = 1,
					Text = locked,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Tiny,
					TextColor3 = Theme.Iron.TextMuted,
					ZIndex = 4,
				})
			)
		end
		table.insert(
			tools,
			toolButton(s, Text.T(s, "hud.layout.resetOne"), 5, function()
				setEntry(id, nil)
			end)
		)

		local name = Text.T(s, `hud.layout.el.{id}`)
		local children: { Instance } = {
			s:New("UIStroke")({
				Color = s:Computed(function(use): Color3
					if use(overlapping)[id] then
						return Theme.Iron.Danger
					end
					return if use(isSelected) then Theme.Accent.Hot else Theme.Brass.Frame
				end),
				Thickness = s:Computed(function(use): number
					return if use(isSelected) then Theme.Stroke.Thick else Theme.Stroke.Normal
				end),
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
			}),
			-- the name over the frame
			s:New("TextLabel")({
				Name = "Tag",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromOffset(0, -2),
				Size = s:Computed(function(use): UDim2
					local label: string = use(name)
					local w = TextMeasure.width(use, label, Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + 12
					return UDim2.fromOffset(w, TAG_H)
				end),
				BackgroundColor3 = Theme.Iron.Surface,
				BackgroundTransparency = Theme.HudAlpha,
				Text = name,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Heading,
				ZIndex = 3,
			}),
			s:New("Frame")({
				Name = "Toolbar",
				Visible = isSelected,
				AnchorPoint = s:Computed(function(use): Vector2
					return if use(barAbove) then Vector2.new(0, 1) else Vector2.zero
				end),
				Position = s:Computed(function(use): UDim2
					return if use(barAbove) then UDim2.fromOffset(0, -TAG_H - 6) else UDim2.new(0, 0, 1, 6)
				end),
				AutomaticSize = Enum.AutomaticSize.XY,
				BackgroundColor3 = Theme.Iron.Surface,
				ZIndex = 4,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, 4),
						PaddingRight = UDim.new(0, 4),
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
					}),
					tools :: any,
				},
			}),
		}
		-- owner 2026-12-16 after testing R02 ("the move handle should be on the element"): a "≡" tab on the middle of the
		-- box's top edge says where to take it (the whole box drags too)
		table.insert(
			children,
			s:New("TextButton")({
				Name = "MoveGrip",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0),
				Size = s:Computed(function(use): UDim2
					local g = use(grip)
					return UDim2.fromOffset(math.floor(g * 1.6), math.floor(g * 0.6))
				end),
				BackgroundColor3 = Theme.Iron.Raised,
				BackgroundTransparency = 0.1,
				AutoButtonColor = true,
				Text = "≡",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Brass.Bright,
				ZIndex = 3,
				[OnEvent("InputBegan")] = function(input: InputObject)
					begin(id, "move", input)
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Color = Theme.Brass.Line,
					}),
				},
			})
		)
		if def.resize then
			-- the size grip on the bottom-right corner (the quest tracker's width and height)
			table.insert(
				children,
				s:New("TextButton")({
					Name = "SizeGrip",
					AnchorPoint = Vector2.new(1, 1),
					Position = UDim2.fromScale(1, 1),
					Size = s:Computed(function(use): UDim2
						local side = use(grip)
						return UDim2.fromOffset(side, side)
					end),
					BackgroundColor3 = Theme.Iron.Raised,
					BackgroundTransparency = Theme.HudAlpha,
					AutoButtonColor = false,
					Text = "↘",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Iron.Text,
					ZIndex = 3,
					[OnEvent("InputBegan")] = function(input: InputObject)
						begin(id, "size", input)
					end,
				})
			)
		end
		return s:New("TextButton")({
			Name = id,
			Visible = s:Computed(function(use): boolean
				local now = use(g)
				return now ~= nil and now.shown
			end),
			Position = s:Computed(function(use): UDim2
				local now = use(g)
				local o = use(offset)
				if not now then
					return UDim2.new()
				end
				return UDim2.fromOffset(now.rect.left + o.X, now.rect.top + o.Y)
			end),
			Size = s:Computed(function(use): UDim2
				local now = use(g)
				if not now then
					return UDim2.new()
				end
				return UDim2.fromOffset(now.rect.right - now.rect.left, now.rect.bottom - now.rect.top)
			end),
			BackgroundColor3 = Theme.Accent.Base,
			BackgroundTransparency = s:Computed(function(use): number
				return if use(isSelected) then 0.8 else 0.9
			end),
			AutoButtonColor = false,
			Text = "",
			ZIndex = s:Computed(function(use): number
				return if use(isSelected) then 5 else 2
			end),
			[OnEvent("InputBegan")] = function(input: InputObject)
				begin(id, "move", input)
			end,
			[Children] = children :: any,
		})
	end

	-- the registered elements in the editor's order
	local boundIds = scope:Computed(function(use): { string }
		local out: { string } = {}
		local bound = use(HudSlots.Bound)
		for _, id in HudLayout.IDS do
			if bound[id] then
				table.insert(out, id)
			end
		end
		return out
	end)
	local frames = scope:ForValues(boundIds, function(_, s: Scope, id: string): Instance
		return elementFrame(s, id)
	end)

	-- a guide line of a snap (overlay virtual px)
	local function guide(axis: string): Instance
		return scope:New("Frame")({
			Name = `Guide{axis}`,
			Visible = scope:Computed(function(use): boolean
				local at: Guides = use(guides)
				return (if axis == "x" then at.x else at.y) ~= nil
			end),
			Position = scope:Computed(function(use): UDim2
				local o = use(offset)
				local at: Guides = use(guides)
				return if axis == "x"
					then UDim2.fromOffset((at.x or 0) + o.X, 0)
					else UDim2.fromOffset(0, (at.y or 0) + o.Y)
			end),
			Size = if axis == "x" then UDim2.new(0, 1, 1, 0) else UDim2.new(1, 0, 0, 1),
			BackgroundColor3 = Theme.Accent.Hot,
			BorderSizePixel = 0,
			ZIndex = 6,
		})
	end

	-- one row of the hidden list: the name and "Pokaż"
	local hiddenRows = scope:ForValues(hiddenIds, function(_, s: Scope, id: string): Instance
		return s:New("Frame")({
			Name = id,
			LayoutOrder = HudLayout.ELEMENTS[id].order,
			Size = s:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(grip))
			end),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("TextLabel")({
					Size = UDim2.new(1, -(SHOW_W + 8), 1, 0),
					BackgroundTransparency = 1,
					Text = Text.T(s, `hud.layout.el.{id}`),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Iron.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextWrapped = true,
				}),
				s:New("TextButton")({
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.fromScale(1, 0.5),
					Size = s:Computed(function(use): UDim2
						return UDim2.fromOffset(SHOW_W, use(grip))
					end),
					BackgroundColor3 = Theme.Iron.Raised,
					Text = Text.T(s, "hud.layout.show"),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Iron.Text,
					[OnEvent("Activated")] = function()
						patch(id, { hidden = false })
					end,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				}),
			},
		})
	end)

	local panelWidth = scope:Computed(function(use): number
		return if use(touch) then PANEL_W_TOUCH else PANEL_W
	end)
	local buttonHeight = scope:Computed(function(use): number
		return if use(touch) then Theme.Size.ButtonHeight else Theme.Size.ButtonHeightSmall
	end)
	local function panelButton(key: string, variant: Button.Variant, order: number, onClick: () -> ()): Instance
		local label = Text.T(scope, key)
		return Button(scope, {
			Name = key,
			Text = label,
			Variant = variant,
			Surface = "iron",
			LayoutOrder = order,
			OnClick = onClick,
			TextSize = Theme.TextSize.Small,
			Size = scope:Computed(function(use): UDim2
				local text: string = use(label)
				local w = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small) + 32
				return UDim2.fromOffset(math.max(96, w), use(buttonHeight))
			end),
		})
	end

	local panel = scope:New("Frame")({
		Name = "Panel",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(panelWidth), 0)
		end),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Iron.Surface,
		Active = true,
		ZIndex = 10,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				Color = Theme.Brass.Frame,
				Thickness = Theme.Stroke.Normal,
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
				PaddingTop = UDim.new(0, Theme.Padding.Medium),
				PaddingBottom = UDim.new(0, Theme.Padding.Medium),
			}),
			scope:New("UIListLayout")({
				Padding = UDim.new(0, Theme.Padding.Small),
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
			}),
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Large + 4),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "hud.layout.title"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Iron.Heading,
				ZIndex = 10,
			}),
			scope:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, if use(touch) then "hud.layout.hintTouch" else "hud.layout.hint")
				end),
				TextWrapped = true,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.TextMuted,
				ZIndex = 10,
			}),
			scope:New("TextLabel")({
				LayoutOrder = 3,
				Visible = scope:Computed(function(use): boolean
					return use(overlapCount) > 0
				end),
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 6),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return Text.get(use, "hud.layout.overlap", { n = use(overlapCount) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Warning,
				ZIndex = 10,
			}),
			scope:New("TextLabel")({
				LayoutOrder = 4,
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 6),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local n = #use(hiddenIds)
					return if n > 0
						then Text.get(use, "hud.layout.hidden", { n = n })
						else Text.get(use, "hud.layout.hiddenNone")
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
				ZIndex = 10,
			}),
			scope:New("ScrollingFrame")({
				LayoutOrder = 5,
				Visible = scope:Computed(function(use): boolean
					return #use(hiddenIds) > 0
				end),
				Size = scope:Computed(function(use): UDim2
					local rows = math.min(#use(hiddenIds), HIDDEN_ROWS)
					return UDim2.new(1, 0, 0, rows * (use(grip) + 4))
				end),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollBarThickness = 4,
				ScrollBarImageColor3 = Theme.Iron.Border,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ZIndex = 10,
				[Children] = {
					scope:New("UIListLayout")({
						Padding = UDim.new(0, 4),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					hiddenRows :: any,
				},
			}),
			scope:New("Frame")({
				LayoutOrder = 6,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				ZIndex = 10,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						Padding = UDim.new(0, Theme.Padding.Small),
						SortOrder = Enum.SortOrder.LayoutOrder,
						Wraps = true,
					}),
					panelButton("hud.layout.resetAll", "secondary", 1, function()
						HudSlots.Draft:set(HudLayout.resetDevice(draft(), device()))
						selected:set(nil)
					end),
					panelButton("hud.layout.cancel", "secondary", 2, function()
						finish(false)
					end),
					panelButton("hud.layout.done", "primary", 3, function()
						finish(true)
					end),
				},
			}),
		} :: any,
	})

	local root = scope:New("Frame")({
		Name = "HudEditor",
		Parent = parent,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = isOpen,
		[Children] = {
			-- catches the clicks that miss every frame (the world is not clicked meanwhile) and clears the selection
			scope:New("TextButton")({
				Name = "Catcher",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = 0.85,
				AutoButtonColor = false,
				Text = "",
				ZIndex = 1,
				[OnEvent("Activated")] = function()
					selected:set(nil)
				end,
			}),
			frames :: any,
			guide("x"),
			guide("y"),
			panel,
		} :: any,
	}) :: Frame
	overlay = root
	return root
end

return HudEditor
