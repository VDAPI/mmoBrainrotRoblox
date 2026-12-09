--!strict
-- Look preview (S132, DESIGN-17 §9a): a rotating figure in a ViewportFrame (the camera orbit of the wardrobe) wearing a
-- class look: a clone of the server's mannequin (Util/AvatarBuild.previewFigure; the block figure without it) with the
-- procedural look of Logic/CharacterLook.resolve for the given class, face / skin / hair, outfit, dye and mode.
-- Catalog pieces show their procedural garment here (a description can only be applied on the server).
-- W10: dragging (mouse or finger) turns the figure; `Focus` = "face" brings the camera to the head (the creator's Face
-- and Paint tabs) and the face to the front; warm key light over a cool fill. Owner 2026-12-09: nothing turns by itself
-- (Components/PreviewTurn: drag, ◀ ▶, the mouse wheel).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewTurn = require(script.Parent.PreviewTurn)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	ClassId: UsedAs<string?>,
	Look: UsedAs<any>,
	OutfitId: UsedAs<string?>?,
	Dye: UsedAs<string?>?,
	Avatar: UsedAs<boolean>?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
	Visible: UsedAs<boolean>?,
	Focus: UsedAs<string?>?, -- W10: "face" = close on the head, else the whole figure
	Scrolling: boolean?, -- 2026-12-09: the preview sits in a scrolling list (Components/PreviewTurn)
}

local ORBIT = 11 -- the camera's distance at zoom 1 (PreviewTurn's wheel brings it nearer or further)
local FACE_ORBIT = 3.6 -- W10: the camera close on the head

local function LookPreview(scope: Scope, props: Props): Instance
	local viewport = scope:New("ViewportFrame")({
		Name = "LookPreview",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = props.Size or UDim2.fromOffset(330, 370),
		Visible = props.Visible,
		BackgroundColor3 = Theme.Iron.Sunken,
		Active = true, -- W10: a drag on the preview turns the figure, not the camera
		Ambient = Color3.fromRGB(140, 146, 160),
		LightColor = Color3.fromRGB(255, 226, 190),
		LightDirection = Vector3.new(-0.8, -0.6, -1),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Iron.Rule }),
		},
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = 40
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)

	local figure = AvatarBuild.previewFigure()
	figure.Parent = viewport
	table.insert(scope, figure)

	local spec = scope:Computed(function(use): CharacterLook.LookSpec?
		local classId = use(props.ClassId)
		if type(classId) ~= "string" then
			return nil
		end
		return CharacterLook.resolve({
			classId = classId,
			look = use(props.Look),
			outfitId = use(props.OutfitId),
			dye = use(props.Dye),
			robloxAvatar = use(props.Avatar) == true,
		})
	end)
	local function redraw()
		local s = Fusion.peek(spec)
		if s then
			AvatarBuild.applyProcedural(figure, s, true)
		else
			AvatarBuild.clearProcedural(figure)
		end
	end
	redraw()
	scope:Observer(spec):onChange(redraw)

	-- owner 2026-12-09 (the wardrobe: "it turns by itself and I can do nothing"): the figure turns only by the player's
	-- hand (Components/PreviewTurn: drag, ◀ ▶, the mouse wheel); a Focus of "face" brings the camera to the head and
	-- the face round to the front (owner 2026-12-08: the creator showed the back of the head while the face was picked)
	local zoom = 0 -- 0 = whole figure, 1 = the face
	local turn = PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Yaw = PreviewOrbit.FRONT,
		Surface = "iron",
		Scrolling = props.Scrolling,
		Aim = function(): (Vector3, number)
			local head = figure:FindFirstChild("Head")
			local headY = if head and head:IsA("BasePart") then head.Position.Y else 1.6
			return Vector3.new(0, 0.2 + (headY - 0.2) * zoom, 0), ORBIT + (FACE_ORBIT - ORBIT) * zoom
		end,
	})
	local onFace = false
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt: number)
			local face = Fusion.peek(props.Focus :: any) == "face"
			if face and not onFace then
				turn.front()
			end
			onFace = face
			local want = if face then 1 else 0
			zoom += (want - zoom) * math.min(1, dt * 6)
			if math.abs(want - zoom) < PreviewOrbit.SETTLED then
				zoom = want -- settled: the still figure is not drawn again
			end
		end)
	)
	return viewport
end

return LookPreview
