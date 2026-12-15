--!strict
-- The creator's class scene (audit start-R01 "kreator", P1/P6/P9; owner 2026-12-15): a large preview of the new hero
-- on a backdrop in the class's colour, standing as in the game with the class's real starting weapon in hand and
-- breathing (Anim/PreviewRig, the wardrobe's rig), in the picked look or (the "My avatar" switch) the player's own
-- Roblox avatar as the server dressed it (CharacterService "AvatarPreview"). Nothing moves by itself: the figure turns
-- only by hand (Components/PreviewTurn), and "▶ Show attack" plays the class's first skill once: its motion on the rig
-- and the skill's own effect in the viewport (VfxController.Preview through Vfx/Pool's override, as the skills window).
-- The Face and Paint tabs bring the camera to the head; the attack moves it back and a little to the side.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassIntro = require(ReplicatedStorage.Shared.Data.ClassIntro)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Pool = require(script.Parent.Parent.Parent.Parent.Vfx.Pool)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewRig = require(script.Parent.Parent.Parent.Parent.Anim.PreviewRig)
local PreviewTurn = require(script.Parent.Parent.Parent.Components.PreviewTurn)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local SkillMotions = require(ReplicatedStorage.Shared.Data.SkillMotions)
local Skills = require(ReplicatedStorage.Shared.Logic.Skills)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local WeaponBuild = require(ReplicatedStorage.Shared.Util.WeaponBuild)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	ClassId: UsedAs<string>,
	Look: UsedAs<any>,
	Avatar: UsedAs<boolean>, -- the "My avatar" switch is on
	AvatarFigure: UsedAs<Model?>, -- the server's figure of the player's avatar (nil until it came)
	Focus: UsedAs<string?>, -- "face": the camera close on the head
	Preview: ((model: Model, skillId: string) -> ())?, -- VfxController.Preview
	Phone: UsedAs<boolean>,
	Size: UsedAs<UDim2>,
	Position: UsedAs<UDim2>,
}

local ORBIT = 11 -- the camera's distance at zoom 1 for the whole figure
local FACE_ORBIT = 3.6 -- close on the head
local ATTACK_ORBIT = 15 -- further out while the attack plays, so its effect fits
local ATTACK_SECONDS = 2.6 -- the attack's motion and effect, then the camera and the rest pose come back
local REBUILD_EVERY = 0.12 -- seconds between two rebuilds of the figure (a body slider dragged)
local BUTTON_H = 44 -- Theme.Size.MinTouch: a touch target on a phone too

-- The class's starting weapon (Data/Items.startingGear), the item the new hero gets in hand.
local function startingWeapon(classId: string): Items.ItemDef?
	for _, id in (Items.startingGear[classId] or {}) :: { string } do
		local def = Items.get(id)
		if def and def.slot == "weapon" then
			return def
		end
	end
	return nil
end

local function backdropOf(classId: string): Color3
	local intro = ClassIntro.get(classId)
	local tint = if intro then Theme.tint(intro.backdrop) else Theme.Iron.Surface
	return Theme.mix(Theme.Iron.Sunken, tint, 0.55)
end

local function ClassScene(scope: Scope, props: Props): Instance
	local viewport = scope:New("ViewportFrame")({
		Name = "Scene",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = scope:Computed(function(use): Color3
			return backdropOf(use(props.ClassId))
		end),
		Active = true,
		Ambient = Color3.fromRGB(140, 146, 160),
		LightColor = Color3.fromRGB(255, 226, 190),
		LightDirection = Vector3.new(-0.8, -0.6, -1),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Wood.Edge, Thickness = Theme.Stroke.Normal }),
			-- the backdrop's light: brighter round the figure, dark at the floor and the top
			scope:New("UIGradient")({
				Rotation = 90,
				Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, Color3.fromRGB(150, 150, 165)),
					ColorSequenceKeypoint.new(0.45, Color3.new(1, 1, 1)),
					ColorSequenceKeypoint.new(1, Color3.fromRGB(90, 90, 100)),
				}),
			}),
		},
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = 40
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)
	-- the figure stands in a WorldModel: the skill's effect pieces go there too (Vfx/Pool.viewport finds the viewport)
	local world = Instance.new("WorldModel")
	world.Parent = viewport
	table.insert(scope, world)

	local figure: Model? = nil
	local rig: PreviewRig.Rig? = nil
	local alive = true
	local attackUntil = 0
	local poolOwner = false

	local function clear()
		if rig then
			rig.stop()
			rig = nil
		end
		if figure then
			figure:Destroy()
			figure = nil
		end
	end

	-- A new figure for the class, the look and the avatar switch now, the starting weapon in hand, standing at rest.
	local function rebuild()
		clear()
		local classId = Fusion.peek(props.ClassId)
		local model: Model
		local template = if Fusion.peek(props.Avatar) then Fusion.peek(props.AvatarFigure) else nil
		if template and template.Parent then
			local archivable = template.Archivable
			template.Archivable = true
			model = template:Clone()
			template.Archivable = archivable
			for _, item in model:GetDescendants() do
				if item:IsA("BasePart") then
					item.Anchored = true
				end
			end
			model:PivotTo(CFrame.new())
		else
			model = AvatarBuild.previewFigure()
			AvatarBuild.applyProcedural(
				model,
				CharacterLook.resolve({
					classId = classId,
					look = Fusion.peek(props.Look),
					outfitId = nil,
					dye = nil,
					robloxAvatar = false,
				}),
				true
			)
		end
		local weapon = startingWeapon(classId)
		if weapon and weapon.type then
			local accent = Theme.tint(Rarities.get(Rarities.COMMON).hex)
			WeaponBuild.attach(model, weapon.type, accent, "VaelthornWeapon", weapon)
		end
		PreviewRig.prepare(model)
		model.Parent = world
		figure = model
		rig = PreviewRig.start(model)
	end

	local dirty = true
	local sinceBuild = math.huge
	local function mark()
		dirty = true
	end
	for _, source in { props.ClassId, props.Look, props.Avatar, props.AvatarFigure } :: { any } do
		if typeof(source) == "table" then
			scope:Observer(source):onChange(mark)
		end
	end

	local function attacking(): boolean
		return os.clock() < attackUntil
	end

	-- the camera: turned by hand, close on the head for the Face tab, further out during the attack
	local zoom = 0 -- 0 = whole figure, 1 = the face
	local wide = 0 -- 1 = the attack's distance
	local turn = PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Yaw = PreviewOrbit.FRONT,
		Surface = "iron",
		Aim = function(): (Vector3, number)
			local model = figure
			local head = if model then model:FindFirstChild("Head") else nil
			local headY = if head and head:IsA("BasePart") then head.Position.Y else 1.6
			local far = ORBIT + (ATTACK_ORBIT - ORBIT) * wide
			return Vector3.new(0, 0.2 + (headY - 0.2) * zoom, 0), far + (FACE_ORBIT - far) * zoom
		end,
	})

	local onFace = false
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt: number)
			sinceBuild += dt
			if dirty and sinceBuild >= REBUILD_EVERY and not attacking() then
				dirty = false
				sinceBuild = 0
				rebuild()
			end
			local face = Fusion.peek(props.Focus) == "face" and not attacking()
			if face and not onFace then
				turn.front(PreviewOrbit.FRONT)
			end
			onFace = face
			local want = if face then 1 else 0
			zoom += (want - zoom) * math.min(1, dt * 6)
			if math.abs(want - zoom) < PreviewOrbit.SETTLED then
				zoom = want
			end
			local wantWide = if attacking() then 1 else 0
			wide += (wantWide - wide) * math.min(1, dt * 5)
			if math.abs(wantWide - wide) < PreviewOrbit.SETTLED then
				wide = wantWide
			end
			if poolOwner and not attacking() then
				poolOwner = false
				Pool.setOverride(nil)
			end
		end)
	)
	table.insert(scope, function()
		alive = false
		if poolOwner then
			Pool.setOverride(nil)
		end
		clear()
	end)

	-- "▶ Show attack": the class's first skill once, its motion on the rig and its own effect in the viewport
	local function showAttack()
		local model = figure
		local classId = Fusion.peek(props.ClassId)
		local skillId = Skills.startingSkill(classId)
		if not alive or not model or not rig or not skillId or attacking() then
			return
		end
		Sounds.play("click")
		local motion = SkillMotions.get(skillId)
		if motion then
			rig.playOnce(motion)
		end
		attackUntil = os.clock() + ATTACK_SECONDS
		turn.front(PreviewOrbit.SIDE)
		local preview = props.Preview
		if preview then
			Pool.setOverride(world)
			poolOwner = true
			preview(model, skillId)
		end
	end

	local class = scope:Computed(function(use): Classes.ClassDef?
		return Classes.get(use(props.ClassId))
	end)

	return scope:New("Frame")({
		Name = "ClassScene",
		Size = props.Size,
		Position = props.Position,
		BackgroundTransparency = 1,
		[Children] = {
			viewport :: any,
			Button(scope, {
				Name = "ShowAttack",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -8),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(if use(props.Phone) then 150 else 190, BUTTON_H)
				end),
				Variant = "primary",
				Surface = "iron",
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "charSelect.create.showAttack"),
				Disabled = scope:Computed(function(use): boolean
					return use(class) == nil
				end),
				OnClick = showAttack,
			}),
		},
	})
end

return ClassScene
