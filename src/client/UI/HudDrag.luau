--!strict
-- S156 / owner 2026-10-21: a HUD element the player moves and sizes (Logic/HudLayout, account.settings.hud.<id>).
-- `HudDrag.new` holds the saved entry, the one being dragged (`live`, until the save comes back) and the corner it
-- gives; a drag starts with `begin("move" | "size", input)` on a grip and follows the mouse or finger. A sized element
-- with `w` / `h` (the quest tracker) changes its size; a scaled one (the event panels, HudLayout `minS`) its UIScale.
-- `HudDrag.frame` wraps an event panel: the outer frame takes the saved place (or the built-in one), the scale and two
-- grips: "≡" on a tab at the side facing the middle of the screen, "↘" on the bottom-right corner.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): a moved element never stands in a reserved place
-- (Logic/HudLayout.reserved: the target band, the message zone and the card slot on PC and a tablet, the target with
-- its M zone and the thumb zone on a phone). A saved place there (saved on another screen, or before this rule) falls
-- back to the built-in place, and a drop there keeps the place the element had (HudLayout.valid() is unchanged: old
-- saves still read). While a drag runs the element follows the pointer anywhere, so the player sees what they do.
-- Final UI review 2026-11-10: an event panel steps out of sight while an open window covers it (UI/HudCover.bind).
-- HUD R02 (package `dostosowanie`): the entry is this device's one from UI/HudSlots.Layout (the layout editor's draft
-- while it is open, a layout just sent, else the saved one; Logic/HudLayout per device), a drop saves the whole
-- per-device value, the element registers with UI/HudSlots (the editor frames it, the player may hide it) and its own
-- grips step aside while the editor is open (UI/Screens/HudEditor moves it then).
-- Owner 2026-12-16 after testing R02 ("the move handle should be ON the element that moves, like in the Goals, not
-- beside it; it is a bit buggy and unintuitive"): the "≡" grip is a tab on the middle of the panel's top edge and the
-- "↘" its corner, both shown while the pointer is over the panel (PC) or a drag runs; a touch screen moves panels in
-- the "HUD layout" editor. A drag measures from the HUD's layer (UI/HudSlots.layer), not the panel's parent, so a
-- panel in a frame of the layer no longer jumps by that frame's offset when it is picked up.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Device = require(script.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.HudCover)
local HudLayout = require(ReplicatedStorage.Shared.Logic.HudLayout)
local HudSlots = require(script.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local Net = require(ReplicatedStorage.Shared.Net)
local PhoneLayout = require(script.Parent.PhoneLayout)
local Scale = require(script.Parent.Scale)
local Theme = require(script.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local HudDrag = {}

-- The top of the right column on PC (the quest tracker and the event panels): under the one row of menu buttons, the
-- minimap (UI plan phase 1 and 4).
-- Owner 2026-10-21: the column itself is Logic/HudStack (UI/HudSlots).
HudDrag.RIGHT_TOP = HudStack.RIGHT_TOP

local TAB_W, TAB_H = 44, 14 -- the "≡" tab on the top edge (half over it)
local CORNER = 18
local HIDE_AFTER = 0.4 -- seconds the grips stay after the pointer leaves the panel
local DEAD_ZONE = 6 -- screen pixels a grip's pointer moves before the element does

export type Handle = {
	id: string,
	entry: Fusion.Computed<HudLayout.Entry?>,
	-- the top-left corner in virtual pixels while the element has a saved place (nil: its built-in place)
	corner: Fusion.Computed<Vector2?>,
	scale: Fusion.Computed<number>,
	begin: (mode: string, input: InputObject) -> (),
	bind: (frame: GuiObject, hide: boolean?) -> (),
}

-- `width(use, entry)`: the element's own width (before its scale) for an entry. `height(use, entry, x, y)`: its own
-- height (before its scale) with its top-left corner at x, y and folded only as the player folded it. Package A
-- review (owner 2026-11-10, "things covering each other"): the height as drawn shrinks while the column folds the
-- element, so a saved place could look free only while it stood folded in the column, and the element would flip
-- between that place and the column; without `height` the drawn height is measured.
function HudDrag.new(
	scope: Scope,
	id: string,
	width: (use: Fusion.Use, entry: HudLayout.Entry?) -> number,
	height: ((use: Fusion.Use, entry: HudLayout.Entry, x: number, y: number) -> number)?
): Handle
	local scaled = HudLayout.canScale(id)
	local panel = HudLayout.isPanel(id)
	local drag: {
		mode: string,
		start: Vector2,
		x: number,
		y: number,
		w: number,
		h: number,
		s: number,
		moving: boolean,
	}? =
		nil
	local live = scope:Value(nil :: HudLayout.Entry?)
	scope:Observer(HudSlots.Layout):onChange(function()
		if not drag then
			live:set(nil)
		end
	end)
	local entry = scope:Computed(function(use): HudLayout.Entry?
		local now = use(live)
		if now then
			return now
		end
		return use(HudSlots.Layout)[id]
	end)
	local scale = scope:Computed(function(use): number
		return HudLayout.scaleOf(use(entry))
	end)
	-- the element's height as drawn (virtual px, with its scale): a sized one keeps its own, a scaled panel is measured
	local measured = scope:Value(0)
	-- the corner entry `e` gives on the screen now, and whether the element stands clear of the reserved places there
	local function placed(use: Fusion.Use, e: HudLayout.Entry): (Vector2, boolean, HudLayout.Rect)
		local screen = use(Scale.HudSize)
		local s = HudLayout.scaleOf(e)
		local w = width(use, e) * s
		local x, y = HudLayout.place(e, w, screen.X, screen.Y)
		-- Studio check of phase 4: whole on the screen, MARGIN from its edges (a place saved at a larger window ran
		-- past the right edge of a smaller one)
		x = HudStack.insideX(x, w, screen.X)
		-- Studio check 2026-10-31: never under the menu over the minimap (a phone keeps its own stack)
		local compact = use(PhoneLayout.Compact)
		if not compact then
			y = HudStack.belowMenu(x, x + w, y, use(HudSlots.Menu))
		end
		-- owner 2026-12-08 (POPRAWKI1 #8, sizing "did not stick"): the height as drawn at that place (a sized tracker's
		-- list stops at its floor), not the saved one: a tall saved size was refused where the drawn tracker fitted
		local h = if height then height(use, e, x, y) * s elseif e.w and e.h then e.h * s else use(measured)
		local rect = { left = x, top = y, right = x + w, bottom = y + h }
		local touch = use(Device.Touch) == true
		return Vector2.new(x, y), HudLayout.usable(rect, screen.X, screen.Y, touch, compact, panel), rect
	end
	local corner = scope:Computed(function(use): Vector2?
		local e = use(entry)
		if not e or e.x == nil or e.y == nil then
			return nil
		end
		local at, free = placed(use, e)
		-- a saved place in a reserved zone: the built-in place (a drag in progress follows the pointer)
		-- (HUD R02: the layout editor's draft stands where the player puts it; its drop slides off those places)
		if not free and use(live) == nil and not use(HudSlots.Editing) then
			return nil
		end
		return at
	end)

	local root: GuiObject? = nil
	local function begin(mode: string, input: InputObject)
		if Fusion.peek(HudSlots.Editing) then
			return
		end
		local kind = input.UserInputType
		if kind ~= Enum.UserInputType.MouseButton1 and kind ~= Enum.UserInputType.Touch then
			return
		end
		local frame = root
		local parent = frame and frame.Parent
		if not frame or not parent or not parent:IsA("GuiObject") then
			return
		end
		local k = Scale.get()
		local origin = HudSlots.layer() or parent
		local at = (frame.AbsolutePosition - origin.AbsolutePosition) / k
		local size = frame.AbsoluteSize / k
		drag = {
			mode = mode,
			start = Vector2.new(input.Position.X, input.Position.Y),
			x = at.X,
			y = at.Y,
			w = size.X,
			h = size.Y,
			s = Fusion.peek(scale),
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
			-- owner 2026-10-22: a click on a grip (or a wobble of a few pixels) moves nothing: the element keeps its
			-- built-in place in the column (a tracker "moved" 5 px up left its column and ran into the PvP toggle)
			if not d.moving and (pointer - d.start).Magnitude < DEAD_ZONE then
				return
			end
			d.moving = true
			local delta = (pointer - d.start) / Scale.get()
			local screen = Fusion.peek(Scale.HudSize)
			local e = Fusion.peek(entry)
			if d.mode == "size" and scaled then
				-- the panel grows with the corner: its new width over the width it had
				local s = HudLayout.clampScale(id, d.s * (d.w + delta.X) / math.max(1, d.w))
				live:set(HudLayout.entryAt(d.x, d.y, screen.X, screen.Y, nil, nil, s))
			elseif d.mode == "size" then
				local w, h = HudLayout.clampSize(id, d.w + delta.X, d.h + delta.Y)
				live:set(HudLayout.entryAt(d.x, d.y, screen.X, screen.Y, w, h))
			else
				local w = if e and e.w and e.h then e.w else nil
				local h = if e and e.w and e.h then e.h else nil
				local s = if e and e.s then e.s else nil
				live:set(HudLayout.entryAt(d.x + delta.X, d.y + delta.Y, screen.X, screen.Y, w, h, s))
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input)
			local kind = input.UserInputType
			if not drag or (kind ~= Enum.UserInputType.MouseButton1 and kind ~= Enum.UserInputType.Touch) then
				return
			end
			drag = nil
			local now = Fusion.peek(live)
			if now then
				local _, free, rect = placed(Fusion.peek, now)
				if not free then
					-- owner 2026-12-08 (POPRAWKI1 #8: "I cannot put it where I want"): dropped on a reserved place, it
					-- slides to the nearest free place next to the drop (Logic/HudLayout.nearestUsable); it went back
					-- where it stood before
					local screen = Fusion.peek(Scale.HudSize)
					local nx, ny = HudLayout.nearestUsable(
						rect,
						screen.X,
						screen.Y,
						Fusion.peek(Device.Touch) == true,
						Fusion.peek(PhoneLayout.Compact) == true,
						panel
					)
					if nx and ny then
						local slid = HudLayout.entryAt(nx, ny, screen.X, screen.Y, now.w, now.h, now.s)
						local _, fits = placed(Fusion.peek, slid)
						if fits then
							now = slid
							live:set(slid)
							free = true
						end
					end
				end
				if free then
					local value = HudLayout.setEntry(
						Fusion.peek(HudSlots.Value),
						Fusion.peek(HudSlots.DeviceKey),
						id,
						HudLayout.with(Fusion.peek(HudSlots.Layout), id, now)[id]
					)
					HudSlots.SetPending(value)
					Net.Send("SetSetting", "hud", value)
				else
					-- no free place near the drop: it goes back where it stood
					live:set(nil)
				end
			end
		end)
	)

	return {
		id = id,
		entry = entry,
		corner = corner,
		scale = scale,
		begin = begin,
		bind = function(frame: GuiObject, hide: boolean?)
			root = frame
			-- HUD R02: the layout editor frames it; hidden while the player hid it (HudDrag.frame hides through
			-- UI/HudCover instead)
			HudSlots.bind(scope, id, frame, { place = false, scale = false, hide = hide ~= false })
			local function measure()
				local k = Scale.get()
				if k > 0 then
					measured:set(frame.AbsoluteSize.Y / k)
				end
			end
			table.insert(scope, frame:GetPropertyChangedSignal("AbsoluteSize"):Connect(measure))
			task.defer(measure)
		end,
	}
end

export type FrameProps = {
	Name: string,
	-- the built-in place (used while the element has no saved one)
	AnchorPoint: Fusion.UsedAs<Vector2>,
	Position: Fusion.UsedAs<UDim2>,
	Size: Fusion.UsedAs<UDim2>, -- before the scale
	Visible: Fusion.UsedAs<boolean>,
	Content: Instance, -- fills the frame
}

-- The outer frame of a movable event panel (see the header).
function HudDrag.frame(scope: Scope, handle: Handle, props: FrameProps): Instance
	-- HUD R02: the panel's own grips step aside while the layout editor is open; owner 2026-12-16: on the panel, shown
	-- while the pointer is over it (PC) or a drag runs, never on touch (the layout editor moves panels there)
	local hovered = scope:Value(false)
	local leaveAt = 0
	local gripsShown = scope:Computed(function(use): boolean
		return not use(HudSlots.Editing) and use(Device.Touch) ~= true and use(hovered)
	end)
	local function enter()
		leaveAt = 0
		hovered:set(true)
	end
	local function leave()
		local mark = os.clock()
		leaveAt = mark
		task.delay(HIDE_AFTER, function()
			if leaveAt == mark then
				hovered:set(false)
			end
		end)
	end
	local frame = scope:New("Frame")({
		Name = props.Name,
		AnchorPoint = scope:Computed(function(use): Vector2
			return if use(handle.corner) then Vector2.zero else use(props.AnchorPoint)
		end),
		Position = scope:Computed(function(use): UDim2
			local at = use(handle.corner)
			return if at then UDim2.fromOffset(at.X, at.Y) else use(props.Position)
		end),
		Size = props.Size,
		BackgroundTransparency = 1,
		[OnEvent("MouseEnter")] = enter,
		[OnEvent("MouseLeave")] = leave,
		[Children] = {
			scope:New("UIScale")({ Scale = handle.scale }),
			props.Content,
			scope:New("TextButton")({
				Name = "MoveGrip",
				Visible = gripsShown,
				-- a tab on the middle of the top edge, half over it, so it covers neither the medallion nor the arrow
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0),
				Size = UDim2.fromOffset(TAB_W, TAB_H),
				BackgroundColor3 = Theme.Iron.Raised,
				BackgroundTransparency = 0.1,
				AutoButtonColor = true,
				Text = "≡",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Brass.Bright,
				ZIndex = 4,
				[OnEvent("MouseEnter")] = enter,
				[OnEvent("InputBegan")] = function(input: InputObject)
					handle.begin("move", input)
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Color = Theme.Brass.Line,
					}),
				},
			}),
			scope:New("TextButton")({
				Name = "SizeGrip",
				Visible = gripsShown,
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.fromScale(1, 1),
				Size = UDim2.fromOffset(CORNER, CORNER),
				[OnEvent("MouseEnter")] = enter,
				BackgroundTransparency = 1,
				AutoButtonColor = false,
				Text = "↘",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.TextMuted,
				ZIndex = 3,
				[OnEvent("InputBegan")] = function(input: InputObject)
					handle.begin("size", input)
				end,
			}),
		},
	}) :: Frame
	handle.bind(frame, false)
	-- final UI review 2026-11-10: out of sight while an open window covers it, keeping its slot in the column; HUD R02:
	-- and while the player hid it
	HudCover.bind(scope, frame, HudSlots.shown(scope, handle.id, props.Visible))
	return frame
end

return HudDrag
