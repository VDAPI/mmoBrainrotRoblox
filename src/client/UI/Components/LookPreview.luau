--!strict
-- The figure of the look windows (docs/zespol/kreator/okno/OKNO.md, "Kamera"): the one 3D view in them, on a round
-- dais in the light of the board, in the class look with the picked face, hair and body (Logic/CharacterLook.resolve
-- on the server's mannequin, Util/AvatarBuild.previewFigure), breathing (Anim/PreviewRig).
--   * every tab of the picker has its shot (Logic/LookShots): the head from the side that shows the hair, the chest for
--     a long beard, the whole figure for the body. The camera moves only when the tab changes, 0.35 s; it follows the
--     real head when the body's height or the head's size change;
--   * the outfit's headwear is off while the face, the hair, the beard or the extras are picked (Studio, 2026-12-24);
--   * nothing turns by itself (owner 2026-12-09): a drag turns, the wheel and a pinch bring the camera nearer, the
--     round arrow turns the figure half round (Components/PreviewTurn);
--   * the creator (`Hero`): the class's real starting weapon in hand, the player's own Roblox avatar when the switch
--     says so (the server's figure, CharacterService "AvatarPreview"; then the whole figure is in view on every tab),
--     and the round sword button: the class's first skill once, its motion on the rig and the skill's own effect in
--     the viewport (VfxController.Preview through Vfx/Pool's override). The camera goes back to the whole figure for
--     it and returns after.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.ArtIcon)
local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local LookShots = require(ReplicatedStorage.Shared.Logic.LookShots)
local Motion = require(script.Parent.Parent.Motion)
local Pool = require(script.Parent.Parent.Parent.Vfx.Pool)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewRig = require(script.Parent.Parent.Parent.Anim.PreviewRig)
local PreviewTurn = require(script.Parent.PreviewTurn)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local RectPlace = require(script.Parent.Parent.RectPlace)
local SkillMotions = require(ReplicatedStorage.Shared.Data.SkillMotions)
local Skills = require(ReplicatedStorage.Shared.Logic.Skills)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)
local WeaponBuild = require(ReplicatedStorage.Shared.Util.WeaponBuild)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

-- The creator's additions.
export type Hero = {
	Avatar: Fusion.StateObject<boolean>, -- "My avatar" is on
	AvatarFigure: Fusion.StateObject<Model?>, -- the server's figure of it (nil until it came)
	Preview: ((model: Model, skillId: string) -> ())?, -- VfxController.Preview
}

export type Props = {
	Window: Fusion.StateObject<LookLayout.Window>, -- where the preview and the tools over it stand
	Tab: Fusion.StateObject<string>, -- the picker's open tab (Logic/LookShots.TABS)
	ClassId: Fusion.StateObject<any>,
	Look: Fusion.StateObject<any>,
	OutfitId: UsedAs<string?>?,
	Dye: UsedAs<string?>?,
	Hero: Hero?,
}

local WEAPON = "VaelthornWeapon"
local ATTACK_SECONDS = 2.6 -- the attack's motion and effect
local REBUILD_EVERY = 0.12 -- seconds between two rebuilds of the figure (a body slider dragged)
local FOLLOW = 8 -- how fast the camera follows a new head height (per second)
local FADE = 110 -- the board's colour over a cut chest, under the tools
local DAIS = 1.8 -- its radius, studs
-- until the figure is measured
local STANDARD: LookShots.Figure = { head = 1.5, ground = PreviewOrbit.SOLE, top = 2.4, scale = 1 }

-- The class's starting weapon (Data/Items.startingGear), the item a new hero gets in hand.
local function startingWeapon(classId: string): Items.ItemDef?
	for _, id in (Items.startingGear[classId] or {}) :: { string } do
		local def = Items.get(id)
		if def and def.slot == "weapon" then
			return def
		end
	end
	return nil
end

-- Half the height of a part as it stands.
local function halfHeight(part: BasePart): number
	local cf, size = part.CFrame, part.Size
	return (math.abs(cf.RightVector.Y) * size.X + math.abs(cf.UpVector.Y) * size.Y + math.abs(cf.LookVector.Y) * size.Z)
		/ 2
end

-- What Logic/LookShots needs to know of the figure at rest.
local function measure(model: Model, scale: number): LookShots.Figure
	local head = model:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return STANDARD
	end
	local weapon = model:FindFirstChild(WEAPON)
	local y = head.Position.Y
	local ground, top = y, y + halfHeight(head)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 and not (weapon and part:IsDescendantOf(weapon)) then
			local half = halfHeight(part)
			top = math.max(top, part.Position.Y + half)
			if string.find(part.Name, "Foot") or string.find(part.Name, " Leg") then
				ground = math.min(ground, part.Position.Y - half)
			end
		end
	end
	if ground >= y then
		ground = PreviewOrbit.SOLE
	end
	return { head = y, ground = ground, top = math.min(top, y + 2 * scale), scale = scale }
end

-- The round dais; returns how to stand it under soles at a height.
local function dais(viewport: ViewportFrame): (ground: number) -> ()
	local plate = Theme.mix(Theme.Paper.Border, Theme.Paper.Surface, 0.55)
	local discs: { { part: Part, height: number, under: number } } = {}
	for _, d in
		{
			{ color = Theme.Paper.Sunken, radius = DAIS + 0.04, height = 0.22, under = 0.1 },
			{ color = Theme.Brass.Frame, radius = DAIS + 0.05, height = 0.05, under = 0.05 },
			{ color = plate, radius = DAIS, height = 0.06, under = 0.03 },
			{ color = Theme.mix(plate, Theme.Shade, 0.35), radius = DAIS * 0.62, height = 0.02, under = 0.015 },
		}
	do
		local part = Instance.new("Part")
		part.Name = "Dais"
		part.Shape = Enum.PartType.Cylinder
		part.Anchored = true
		part.Material = Enum.Material.SmoothPlastic
		part.Color = d.color
		part.Size = Vector3.new(d.height, d.radius * 2, d.radius * 2)
		part.Parent = viewport
		table.insert(discs, { part = part, height = d.height, under = d.under })
	end
	return function(ground: number)
		for _, d in discs do
			d.part.CFrame = CFrame.new(0, ground - d.under - d.height / 2, 0) * CFrame.Angles(0, 0, math.pi / 2)
		end
	end
end

-- A round button over the figure, at the right end of the tools' row (`place` 0 = the last one).
local function round(
	scope: Scope,
	props: Props,
	name: string,
	place: number,
	tip: string,
	onClick: () -> (),
	picture: Instance
): Instance
	local button = scope:New("TextButton")({
		Name = name,
		AnchorPoint = Vector2.new(1, 0),
		Position = scope:Computed(function(use): UDim2
			local w = use(props.Window)
			return UDim2.fromOffset(
				w.tools.right - w.preview.left - place * (w.hit + Theme.Padding.Small),
				w.tools.top - w.preview.top
			)
		end),
		Size = scope:Computed(function(use): UDim2
			local hit = use(props.Window).hit
			return UDim2.fromOffset(hit, hit)
		end),
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.15,
		AutoButtonColor = false,
		Text = "",
		ZIndex = 5,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			onClick()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Frame,
				Thickness = Theme.Stroke.Thin,
			}),
			picture,
		},
	}) :: TextButton
	Tooltip.attach(scope, button, Text.T(scope, tip))
	Motion.feedback(scope, button)
	return button
end

-- The round arrow, drawn: no such glyph in the game's fonts (the wardrobe's).
local function arrow(scope: Scope): Instance
	return scope:New("Frame")({
		Name = "Arc",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(18, 18),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				Color = Theme.Paper.Text,
				Thickness = 2.5,
				[Children] = scope:New("UIGradient")({
					Rotation = -45,
					Transparency = NumberSequence.new({
						NumberSequenceKeypoint.new(0, 0),
						NumberSequenceKeypoint.new(0.72, 0),
						NumberSequenceKeypoint.new(0.73, 1),
						NumberSequenceKeypoint.new(1, 1),
					}),
				}),
			}),
			scope:New("TextLabel")({
				Name = "Head",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5, 3, 0, -1),
				Size = UDim2.fromOffset(16, 16),
				BackgroundTransparency = 1,
				Text = "▶",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Paper.Text,
			}),
		},
	})
end

local function LookPreview(scope: Scope, props: Props): Instance
	local hero = props.Hero
	local viewport = scope:New("ViewportFrame")({
		Name = "View",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Ambient = Color3.fromRGB(140, 146, 160),
		LightColor = Color3.fromRGB(255, 226, 190),
		LightDirection = Vector3.new(-0.8, -0.6, -1),
		ZIndex = 2,
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = LookShots.FOV
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)
	-- the figure stands in a WorldModel: the skill's effect pieces go there too (Vfx/Pool.viewport finds the viewport)
	local world = Instance.new("WorldModel")
	world.Parent = viewport
	table.insert(scope, world)
	local stand = dais(viewport)

	-- the outfit's hat, hood or helmet would cover what is being picked: worn on the whole figure's tab only
	local bareHead = scope:Computed(function(use): boolean
		return LookShots.bareHead(use(props.Tab))
	end)
	local figure: Model? = nil
	local rig: PreviewRig.Rig? = nil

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
	local function avatarTemplate(): Model?
		local template = if hero and peek(hero.Avatar) then peek(hero.AvatarFigure) else nil
		return if template and template.Parent then template else nil
	end

	-- A new figure for everything picked now, standing at rest.
	local function rebuild()
		local classId = peek(props.ClassId)
		clear()
		if type(classId) ~= "string" then
			return
		end
		local model: Model
		local template = avatarTemplate()
		if template then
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
					look = peek(props.Look),
					outfitId = peek(props.OutfitId),
					dye = peek(props.Dye),
					robloxAvatar = false,
				}),
				true,
				nil,
				peek(bareHead)
			)
		end
		local weapon = if hero then startingWeapon(classId) else nil
		if weapon and weapon.type then
			local accent = Theme.tint(Rarities.get(Rarities.COMMON).hex)
			WeaponBuild.attach(model, weapon.type, accent, WEAPON, weapon)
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
	for _, source in
		{
			props.ClassId,
			props.Look,
			props.OutfitId or false,
			props.Dye or false,
			bareHead,
			if hero then hero.Avatar else false,
			if hero then hero.AvatarFigure else false,
		} :: { any }
	do
		if typeof(source) == "table" then
			scope:Observer(source):onChange(mark)
		end
	end

	-- the camera --------------------------------------------------------------------------------------------------------
	local attacking = scope:Value(false)
	local attackUntil = 0
	-- the shot of the open tab; the whole figure for the player's avatar (none of the choices shows on it) and the attack
	local shot = scope:Computed(function(use): string
		if use(attacking) or (hero and use(hero.Avatar)) then
			return "body"
		end
		return use(props.Tab)
	end)
	local target = table.clone(STANDARD)
	local shown = table.clone(STANDARD)
	local measureIn: number? = nil -- frames until the new figure stands (PreviewRig poses it once a frame)
	local measured = false

	local lastY, lastDistance = 0, LookShots.get("body").distance
	local movedAt = -math.huge
	local from = { y = 0, distance = 0, yaw = 0, pitch = 0 }
	local toYaw = LookShots.yaw(peek(props.Tab))
	local steering: number? = nil -- the turn the move set last; another one there = the player's hand took over
	local turn: PreviewTurn.Turn

	local function aspect(): number
		local size = viewport.AbsoluteSize
		return if size.Y > 0 then size.X / size.Y else 1
	end
	turn = PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Yaw = toYaw,
		Pitch = LookShots.PITCH,
		Buttons = false,
		Pinch = true,
		Aim = function(): (Vector3, number)
			local y, distance = LookShots.view(peek(shot), shown, aspect(), LookLayout.cover(peek(props.Window)))
			local share = LookShots.ease(os.clock() - movedAt)
			if share < 1 then
				y = from.y + (y - from.y) * share
				distance = from.distance + (distance - from.distance) * share
			end
			local state = turn and turn.state
			if state and steering then
				if state.yaw == steering then
					state.yaw = LookShots.turn(from.yaw, toYaw, share)
					state.goal = state.yaw
					state.pitch = from.pitch + (LookShots.PITCH - from.pitch) * share
					steering = if share < 1 then state.yaw else nil
				else
					steering = nil
				end
			end
			lastY, lastDistance = y, distance
			return Vector3.new(0, y, 0), distance
		end,
	})
	-- Moves the camera to the shot that `shot` names now, seen from `yaw`.
	local function move(yaw: number)
		local state = turn.state
		from = { y = lastY, distance = lastDistance, yaw = state.yaw, pitch = state.pitch }
		toYaw = yaw
		movedAt = os.clock()
		state.goal = state.yaw
		state.zoomGoal = 1
		steering = state.yaw
	end
	-- after an attack the camera comes back to the side it stood on, unless the tab changed meanwhile
	local backTo: number? = nil
	scope:Observer(props.Tab):onChange(function()
		if peek(attacking) then
			backTo = nil
		end
	end)
	local shotBefore = peek(shot)
	scope:Observer(shot):onChange(function()
		local now = peek(shot)
		if now == shotBefore then
			return
		end
		shotBefore = now
		local yaw = LookShots.yaw(now)
		if not peek(attacking) and backTo then
			yaw, backTo = backTo :: number, nil
		end
		move(yaw)
	end)

	-- the attack ---------------------------------------------------------------------------------------------------------
	local poolOwner = false
	local function endAttack()
		if poolOwner then
			poolOwner = false
			Pool.setOverride(nil)
		end
	end
	local function showAttack()
		local model, moving = figure, rig
		local classId = peek(props.ClassId)
		local skillId = if type(classId) == "string" then Skills.startingSkill(classId) else nil
		if not hero or not model or not moving or not skillId or peek(attacking) then
			return
		end
		local motion = SkillMotions.get(skillId)
		if motion then
			moving.playOnce(motion, classId :: any)
		end
		attackUntil = os.clock() + ATTACK_SECONDS
		backTo = turn.state.yaw
		local whole = peek(shot) == "body"
		attacking:set(true)
		if whole then
			move(LookShots.yaw("body")) -- the shot stays, the side does not
		end
		if hero.Preview then
			Pool.setOverride(world)
			poolOwner = true
			hero.Preview(model, skillId)
		end
	end

	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt: number)
			sinceBuild += dt
			if peek(attacking) then
				if os.clock() >= attackUntil then
					endAttack()
					local yaw = backTo
					attacking:set(false)
					if peek(shot) == "body" and yaw then
						backTo = nil
						move(yaw)
					end
				end
			elseif dirty and sinceBuild >= REBUILD_EVERY then
				dirty = false
				sinceBuild = 0
				rebuild()
				measureIn = 2
			end
			local wait = measureIn
			if wait then
				measureIn = if wait > 0 then wait - 1 else nil
				if wait == 0 and figure then
					local scale = if avatarTemplate()
						then 1
						else CharacterLook.bodyScales(CharacterLook.normalize(peek(props.Look)).body).head
					target = measure(figure, scale)
					if not measured then
						measured = true
						shown = table.clone(target)
					end
				end
			end
			local k = math.min(1, dt * FOLLOW)
			local eased = shown :: any
			for key, want in target :: any do
				local step = eased[key] + (want - eased[key]) * k
				eased[key] = if math.abs(want - step) < PreviewOrbit.SETTLED then want else step
			end
			stand(shown.ground)
		end)
	)
	table.insert(scope, function()
		endAttack()
		clear()
	end)

	local at, extent = RectPlace.new(scope, function(use)
		return use(props.Window).preview
	end)
	local glow = VfxTextures.get("glow")
	return scope:New("Frame")({
		Name = "LookPreview",
		Position = at,
		Size = extent,
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		ZIndex = 2,
		[Children] = {
			-- the light behind the figure
			scope:New("ImageLabel")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.42),
				Size = UDim2.fromScale(1.5, 1.2),
				BackgroundTransparency = 1,
				Image = if glow then glow.id else "",
				ImageColor3 = Theme.Paper.Border,
				ImageTransparency = 0.45,
				ZIndex = 1,
			}),
			viewport :: any,
			-- a chest cut by the frame fades into the board, so the tools read
			scope:New("Frame")({
				Name = "Fade",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, FADE),
				BackgroundColor3 = Theme.mix(Theme.Paper.Raised, Theme.Shade, 0.3),
				BackgroundTransparency = scope:Tween(
					scope:Computed(function(use): number
						return if use(shot) == "body" then 1 else 0
					end),
					TweenInfo.new(LookShots.TIME)
				),
				BorderSizePixel = 0,
				ZIndex = 3,
				[Children] = scope:New("UIGradient")({
					Rotation = 90,
					Transparency = NumberSequence.new({
						NumberSequenceKeypoint.new(0, 1),
						NumberSequenceKeypoint.new(0.7, 0.12),
						NumberSequenceKeypoint.new(1, 0.05),
					}),
				}),
			}),
			round(scope, props, "HalfTurn", 0, "look.turn", function()
				steering = nil
				PreviewOrbit.turn(turn.state, math.pi)
			end, arrow(scope)),
			(if hero
				then round(
					scope,
					props,
					"ShowAttack",
					1,
					"charSelect.create.showAttack",
					showAttack,
					ArtIcon(scope, {
						Key = UiArt.hudIcon("attack"),
						Glyph = "↑",
						GlyphColor = Theme.Paper.Heading,
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(28, 28),
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
					})
				)
				else nil) :: any,
		},
	})
end

return LookPreview
