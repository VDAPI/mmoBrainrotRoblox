--!strict
-- The camera of a 3D preview in the player's hand (owner 2026-12-09, the wardrobe: "it turns by itself and I can do
-- nothing"): nothing turns by itself. Dragging over the preview (mouse or finger) turns the model round and tilts the
-- view, the mouse wheel brings the camera nearer or further, and the ◀ ▶ buttons at its sides turn it an eighth of a
-- turn (Logic/PreviewOrbit). The caller says every frame where the camera looks and from how far at zoom 1 (Aim).
-- The drag area and the buttons go into Parent (default: the viewport; a preview under an overlay passes the overlay,
-- so the overlay's own buttons stay above the drag area). A preview inside a scrolling list (Scrolling) only turns:
-- vertical drags and the wheel stay the list's (PreviewOrbit.IN_LIST).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Button = require(script.Parent.Button)
local FigureLight = require(script.Parent.FigureLight)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local Theme = require(script.Parent.Parent.Theme)
local TouchPad = require(script.Parent.TouchPad)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Viewport: ViewportFrame,
	Camera: Camera,
	Aim: () -> (Vector3, number), -- the point looked at and the distance at zoom 1, read every frame
	Yaw: number?, -- the starting turn (default PreviewOrbit.THREE_QUARTER)
	Pitch: number?, -- the starting tilt (default PreviewOrbit.PITCH)
	Parent: GuiObject?,
	Scrolling: boolean?, -- true: the preview sits in a scrolling list
	Surface: Theme.SurfaceName?, -- the buttons' background
	Lit: boolean?, -- true: a character's light, from the camera's side as it goes round (Components/FigureLight)
	Pinch: boolean?, -- two fingers bring the camera nearer or further, as the wheel does
	Buttons: boolean?, -- false: no ◀ ▶ (a tile too small for them; it still turns by a drag)
	-- while it returns a function, the player's hand turns the model by it (radians round the up axis) and the camera
	-- keeps its starting side: a pet in front of its owner (Anim/PetActor.closeUp)
	Spin: (() -> ((radians: number) -> ())?)?,
}

export type Turn = {
	state: PreviewOrbit.State,
	front: (yaw: number?) -> (), -- eases back to the starting view (or to `yaw`, which then becomes the start)
}

local BUTTON = 34 -- px, the ◀ ▶ buttons
local EDGE = 6 -- px from the preview's side

local function PreviewTurn(scope: Scope, props: Props): Turn
	local viewport = props.Viewport
	local parent: GuiObject = props.Parent or viewport
	local limits = if props.Scrolling then PreviewOrbit.IN_LIST else PreviewOrbit.LIMITS
	local start = props.Yaw or PreviewOrbit.THREE_QUARTER
	local state = PreviewOrbit.new(start, props.Pitch or PreviewOrbit.PITCH)

	-- the drag area under everything else in `parent` (Active: a drag here never turns the game's camera)
	local area = scope:New("Frame")({
		Name = "TurnArea",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Active = true,
		ZIndex = 0,
		Parent = parent,
	}) :: Frame
	local sides: { number } = if props.Buttons == false then {} else { -1, 1 }
	for _, side in sides do
		local function turn()
			-- ◀ turns the model's front towards the left
			PreviewOrbit.turn(state, -side * PreviewOrbit.STEP)
		end
		local button = Button(scope, {
			Name = if side < 0 then "TurnLeft" else "TurnRight",
			Text = if side < 0 then "◀" else "▶",
			Variant = "secondary",
			Surface = props.Surface,
			Size = UDim2.fromOffset(BUTTON, BUTTON),
			AnchorPoint = Vector2.new(if side < 0 then 0 else 1, 0.5),
			Position = UDim2.new(if side < 0 then 0 else 1, -side * EDGE, 0.5, 0),
			OnClick = turn,
		}) :: GuiObject
		TouchPad.attach(scope, button, turn)
		button.ZIndex = 3
		button.Parent = parent
	end

	local dragging: InputObject? = nil
	local last = Vector3.zero
	table.insert(
		scope,
		area.InputBegan:Connect(function(input: InputObject)
			local kind = input.UserInputType
			if dragging == nil and (kind == Enum.UserInputType.MouseButton1 or kind == Enum.UserInputType.Touch) then
				dragging = input
				last = input.Position
			end
		end)
	)
	table.insert(
		scope,
		area.InputChanged:Connect(function(input: InputObject)
			if input.UserInputType == Enum.UserInputType.MouseWheel then
				PreviewOrbit.wheel(state, input.Position.Z, limits)
			end
		end)
	)
	if props.Pinch then
		local zoom = state.zoomGoal
		table.insert(
			scope,
			area.TouchPinch:Connect(
				function(_touches: { Vector2 }, spread: number, _speed: number, phase: Enum.UserInputState)
					if phase == Enum.UserInputState.Begin then
						zoom = state.zoomGoal
					end
					dragging = nil -- the first finger no longer turns the model
					state.zoomGoal = math.clamp(zoom / math.max(spread, 0.05), limits.zoomMin, limits.zoomMax)
				end
			)
		)
	end
	table.insert(
		scope,
		UserInputService.InputChanged:Connect(function(input: InputObject)
			local held = dragging
			if not held then
				return
			end
			local mouse = held.UserInputType == Enum.UserInputType.MouseButton1
				and input.UserInputType == Enum.UserInputType.MouseMovement
			if mouse or input == held then
				local delta = input.Position - last
				last = input.Position
				PreviewOrbit.drag(state, delta.X, delta.Y, limits)
			end
		end)
	)
	table.insert(
		scope,
		UserInputService.InputEnded:Connect(function(input: InputObject)
			local held = dragging
			if not held then
				return
			end
			if
				input == held
				or (
					held.UserInputType == Enum.UserInputType.MouseButton1
					and input.UserInputType == Enum.UserInputType.MouseButton1
				)
			then
				dragging = nil
			end
		end)
	)
	-- the camera is written only when it moves: a still viewport is not drawn again every frame
	local shot: CFrame? = nil
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt: number)
			PreviewOrbit.step(state, dt)
			local spin = if props.Spin then props.Spin() else nil
			if spin then
				spin(start - state.yaw) -- the camera going round one way is the model turning the other
			end
			local target, distance = props.Aim()
			local x, y, z = PreviewOrbit.eye(state, distance, if spin then start else nil)
			local cf = CFrame.lookAt(target + Vector3.new(x, y, z), target)
			if cf ~= shot then
				shot = cf
				props.Camera.CFrame = cf
				if props.Lit then
					viewport.LightDirection = FigureLight.direction(cf)
				end
			end
		end)
	)

	return {
		state = state,
		front = function(yaw: number?)
			start = yaw or start
			PreviewOrbit.front(state, start)
		end,
	}
end

return PreviewTurn
