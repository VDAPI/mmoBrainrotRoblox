--!strict
-- Pointer gestures of the world map (S20, S25): drag to pan (after a few pixels, so taps stay taps), wheel and
-- pinch to zoom at the pointer, taps on icons (their buttons call `buttonTap`), a tap on empty ground, and a double
-- tap / long press (touch) that opens the ground menu at that point. Presses that start on a panel drawn over the
-- map (card, legend, chips) are left to that panel. InputObject.Position and AbsolutePosition share one space, so
-- the canvas pixel under a press is (position - canvas.AbsolutePosition) / scale.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Canvas = require(script.Parent.Canvas)
local Fusion = require(ReplicatedStorage.Packages.Fusion)

type Scope = Fusion.Scope<typeof(Fusion)>

local Gestures = {}

local TAP_MOVE = 8 -- pixels a press may move and still be a tap
local DOUBLE_TAP = 0.35 -- seconds between the taps of a double tap
local DOUBLE_DISTANCE = 24 -- pixels between the taps of a double tap
local LONG_PRESS = 0.55 -- seconds of a long press (touch)

export type Selection = { kind: string, id: string, extra: any? }

export type Props = {
	View: Frame,
	Canvas: () -> Canvas.Cached?,
	Pan: (delta: Vector2) -> (), -- in canvas pixels (zoom 1)
	Zoom: (delta: number, at: Vector2) -> (), -- wheel notches (+ in, - out) at a screen position
	PinchStart: (at: Vector2) -> (), -- two fingers down, their middle
	PinchSet: (factor: number, at: Vector2) -> (), -- times closer than at the start, the middle now
	Select: (entry: Selection) -> (),
	Ground: () -> (), -- a plain tap on empty ground
	Menu: (pixel: Vector2) -> (), -- double tap / long press at a canvas pixel
	-- Audit R01 P8: while the window waits for a mark's spot, a tap on the ground (or an area) goes here; true = taken
	Place: ((pixel: Vector2) -> boolean)?,
}

export type Api = {
	-- Icon, area and marker buttons call this from Activated.
	buttonTap: (input: InputObject, entry: Selection) -> (),
	-- A button that is not a map object (menu, card) took the press.
	consume: () -> (),
}

function Gestures.new(scope: Scope, props: Props): Api
	local view = props.View
	local dragging = false
	local pinching = false -- two fingers: the pinch moves the map, not each finger's drag
	local moved = 0
	local started = 0
	local consumed = false
	local longPressed = false
	local lastPosition = Vector2.zero
	local pressPosition = Vector2.zero
	local lastTap = { at = -math.huge, position = Vector2.zero }

	-- What lies under a point: "map" (the view or anything inside it: areas, zones, icons, markers),
	-- "overlay" (a panel or button drawn above the map view: card, legend, chips, search) or "none" (outside the
	-- map). GetGuiObjectsAtPosition lists objects topmost first, so the walk ends at the first map object: whatever
	-- follows it is drawn under the map. The wooden window board and its seams lie under the view as siblings of
	-- the window content, and counting them blocked every drag (2026-12-09); the window and frames holding the
	-- view are skipped too (counting them blocked every drag, 2026-10-10).
	local function hitTest(position: Vector2): string
		local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
		if not playerGui then
			return "none"
		end
		local corner = view.AbsolutePosition
		local size = view.AbsoluteSize
		local inside = position.X >= corner.X
			and position.Y >= corner.Y
			and position.X <= corner.X + size.X
			and position.Y <= corner.Y + size.Y
		for _, object in playerGui:GetGuiObjectsAtPosition(position.X, position.Y) do
			if object == view or object:IsDescendantOf(view) then
				return if inside then "map" else "none"
			end
			if object.Visible and not view:IsDescendantOf(object) then
				if
					object:IsA("GuiButton")
					or object:IsA("TextBox")
					or object:IsA("ScrollingFrame")
					or object.BackgroundTransparency < 0.95
				then
					return "overlay"
				end
			end
		end
		return "none"
	end

	local function overOverlay(position: Vector2): boolean
		return hitTest(position) ~= "map"
	end

	local function scaleOf(cached: Canvas.Cached): number
		return cached.canvas.AbsoluteSize.X / math.max(1, cached.canvas.Size.X.Offset)
	end

	local function canvasPoint(position: Vector2): Vector2?
		local cached = props.Canvas()
		if not cached then
			return nil
		end
		local factor = scaleOf(cached)
		if factor <= 0 then
			return nil
		end
		return (position - cached.canvas.AbsolutePosition) / factor
	end

	-- A tap on a map object or on the ground. Two quick taps at one spot open the ground menu (also over an
	-- area: areas cover most of a region map).
	local function tap(position: Vector2, entry: Selection?)
		if props.Place and (entry == nil or entry.kind == "area") then
			local pixel = canvasPoint(position)
			if pixel and props.Place(pixel) then
				lastTap = { at = -math.huge, position = position }
				return
			end
		end
		local now = os.clock()
		local double = now - lastTap.at < DOUBLE_TAP and (position - lastTap.position).Magnitude < DOUBLE_DISTANCE
		lastTap = { at = now, position = position }
		if double and (entry == nil or entry.kind == "area") then
			local pixel = canvasPoint(position)
			if pixel then
				props.Menu(pixel)
			end
			return
		end
		if entry then
			props.Select(entry)
		else
			props.Ground()
		end
	end

	table.insert(
		scope,
		-- Presses are read from UserInputService, not view.InputBegan: areas, EXP zones and icons are buttons inside
		-- the view and a button sinks the press, so a drag that started over a zone never reached the view (owner
		-- 2026-12-09). Taps on them still work: their Activated calls buttonTap, which ignores a press that moved.
		UserInputService.InputBegan:Connect(function(input)
			if
				input.UserInputType ~= Enum.UserInputType.MouseButton1
				and input.UserInputType ~= Enum.UserInputType.Touch
			then
				return
			end
			local position = Vector2.new(input.Position.X, input.Position.Y)
			if pinching or hitTest(position) ~= "map" then
				return
			end
			dragging = true
			lastPosition = position
			pressPosition = position
			moved = 0
			consumed = false
			longPressed = false
			started = os.clock()
			local mine = started
			if input.UserInputType == Enum.UserInputType.Touch then
				task.delay(LONG_PRESS, function()
					if dragging and started == mine and moved <= TAP_MOVE then
						local pixel = canvasPoint(pressPosition)
						if pixel then
							longPressed = true
							props.Menu(pixel)
						end
					end
				end)
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input)
			if input.UserInputType ~= Enum.UserInputType.MouseWheel then
				return
			end
			local position = Vector2.new(input.Position.X, input.Position.Y)
			if hitTest(position) == "map" then
				props.Zoom(if input.Position.Z > 0 then 1 else -1, position)
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input)
			if
				not dragging
				or (
					input.UserInputType ~= Enum.UserInputType.MouseMovement
					and input.UserInputType ~= Enum.UserInputType.Touch
				)
			then
				return
			end
			local position = Vector2.new(input.Position.X, input.Position.Y)
			local delta = position - lastPosition
			lastPosition = position
			moved = math.max(moved, (position - pressPosition).Magnitude)
			local cached = props.Canvas()
			if moved <= TAP_MOVE or pinching or not cached then
				return
			end
			local factor = scaleOf(cached)
			if factor > 0 then
				props.Pan(delta / factor)
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input)
			if
				not dragging
				or (
					input.UserInputType ~= Enum.UserInputType.MouseButton1
					and input.UserInputType ~= Enum.UserInputType.Touch
				)
			then
				return
			end
			dragging = false
			-- Buttons read the gesture in this frame; forget it shortly after.
			task.delay(0.08, function()
				if not dragging then
					moved = 0
					longPressed = false
				end
			end)
			if moved > TAP_MOVE or longPressed then
				return
			end
			local position = pressPosition
			-- Buttons answer in the same frame; a tap no icon, area or panel took is a tap on the ground.
			task.delay(0.03, function()
				if consumed or overOverlay(position) then
					return
				end
				tap(position, nil)
			end)
		end)
	)
	table.insert(
		scope,
		UserInputService.TouchPinch:Connect(function(positions, scaleFactor, _, state)
			local first: Vector2?, second: Vector2? = positions[1], positions[2]
			if state == Enum.UserInputState.End or state == Enum.UserInputState.Cancel then
				pinching = false
				dragging = false -- a finger left on the glass does not drag from where the pinch began
			elseif first and second then
				local middle = (first + second) / 2
				if state == Enum.UserInputState.Begin and hitTest(middle) == "map" then
					pinching = true
					moved = math.huge
					props.PinchStart(middle)
				elseif state == Enum.UserInputState.Change and pinching then
					props.PinchSet(scaleFactor, middle)
				end
			end
		end)
	)

	return {
		buttonTap = function(input: InputObject, entry: Selection)
			if moved > TAP_MOVE or longPressed then
				return
			end
			consumed = true
			tap(Vector2.new(input.Position.X, input.Position.Y), entry)
		end,
		consume = function()
			consumed = true
		end,
	}
end

return Gestures
