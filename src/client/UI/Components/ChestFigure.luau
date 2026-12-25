--!strict
-- One Dragon Shop chest in 3D (Data/Chests; the loot chest's model in the chest's colours, Vfx/LootModel.chest). It
-- stands still; its lid follows `Open` (0 closed .. 1 thrown open).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Chests = require(ReplicatedStorage.Shared.Data.Chests)
local FigureLight = require(script.Parent.FigureLight)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LootLook = require(ReplicatedStorage.Shared.Logic.LootLook)
local LootModel = require(script.Parent.Parent.Parent.Vfx.LootModel)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Chest: Chests.Chest,
	Open: UsedAs<number>?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
}

local FOV = 30
local CENTRE = Vector3.new(0, 0.8, 0)
local DISTANCE = 5.6
-- farther when the lid opens: it swings up
local OPEN_CENTRE = Vector3.new(0, 1.05, 0)
local OPEN_DISTANCE = 6.8
-- three quarters from the front (the chest's front looks at -Z)
local YAW = math.pi + math.rad(28)
local PITCH = math.rad(18)

local function ChestFigure(scope: Scope, props: Props): ViewportFrame
	local viewport = scope:New("ViewportFrame")({
		Name = "Chest",
		Size = props.Size or UDim2.fromScale(1, 1),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		BackgroundTransparency = 1,
		Ambient = FigureLight.AMBIENT,
		LightColor = FigureLight.COLOR,
	}) :: ViewportFrame
	local built = LootModel.chest(Rarities.get(props.Chest.tier).color, props.Chest.paint, props.Chest.trim)
	built.model.Parent = viewport
	local camera = Instance.new("Camera")
	camera.FieldOfView = FOV
	camera.Parent = viewport
	viewport.CurrentCamera = camera

	local open = props.Open
	if open ~= nil then
		local angle = scope:Computed(function(use): number
			return (use(open) :: number) * LootLook.LID.boss
		end)
		scope:Observer(angle):onBind(function()
			built.setOpen(Fusion.peek(angle))
		end)
	end
	local from = CFrame.fromEulerAnglesYXZ(-PITCH, YAW, 0)
		:VectorToWorldSpace(Vector3.new(0, 0, if open ~= nil then OPEN_DISTANCE else DISTANCE))
	local centre = if open ~= nil then OPEN_CENTRE else CENTRE
	camera.CFrame = CFrame.lookAt(centre + from, centre)
	viewport.LightDirection = FigureLight.direction(camera.CFrame)
	return viewport
end

return ChestFigure
