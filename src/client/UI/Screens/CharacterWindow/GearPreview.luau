--!strict
-- The own character in the middle of the equipment column (audit przedmioty-ekwipunek P1, owner 2026-12-15: "the 3D
-- character in the middle, the slots round it"). A copy of the character in the world, as the wardrobe shows it: the
-- held weapon and off-hand the server builds (EquipmentService), the look, the cloth at rest, the weapon's rest grip
-- (Anim/PreviewRig). Owner 2026-12-09: it never turns by itself; the player turns it (Components/PreviewTurn: drag,
-- ◀ ▶, the mouse wheel). The copy is made again after an equipment change, once the server has put the new weapon in
-- the hand (the held models' names below), and on a new body. Too narrow for a figure (a phone's narrow column), it
-- shows the class emblem instead and keeps no copy (nothing posed every frame).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewRig = require(script.Parent.Parent.Parent.Parent.Anim.PreviewRig)
local PreviewTurn = require(script.Parent.Parent.Parent.Components.PreviewTurn)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Position: Fusion.UsedAs<UDim2>?,
	Size: Fusion.UsedAs<UDim2>?,
}

local ORBIT = 11 -- the camera's distance at zoom 1 (the wardrobe's)
local MIN_WIDTH = 96 -- px: narrower, the class emblem stands here instead of the figure
local REBUILD_AFTER = 0.25 -- s: an equipment change waits for the held models the server builds
-- The held models EquipmentService puts on the character (HELD_NAMES there).
local HELD = { VaelthornWeapon = true, VaelthornOffhand = true } :: { [string]: boolean }

-- What a character in the world carries that is no part of its look (the wardrobe's list).
local NOT_LOOK_NAMES = {
	VaelthornRespawnGlow = true,
	VaelthornPickaxe = true,
	VaelthornRod = true,
	VaelthornAura = true,
	VaelthornTrail = true,
	VaelthornWeaponFx = true,
	VaelthornLight = true,
} :: { [string]: boolean }
local NOT_LOOK_CLASSES = {
	"LuaSourceContainer",
	"BillboardGui",
	"ProximityPrompt",
	"ClickDetector",
	"ForceField",
	"Highlight",
	"SelectionBox",
	"ParticleEmitter",
	"Trail",
	"Beam",
	"Fire",
	"Smoke",
	"Sparkles",
	"Light",
	"Sound",
}

local function notLook(item: Instance): boolean
	if NOT_LOOK_NAMES[item.Name] then
		return true
	end
	for _, class in NOT_LOOK_CLASSES do
		if item:IsA(class) then
			return true
		end
	end
	return false
end

-- A still copy of the local character (on foot, without the cloak of luring), every part anchored at the origin.
local function cloneCharacter(): Model?
	local character = Players.LocalPlayer.Character
	if not character then
		return nil
	end
	local archivable = character.Archivable
	character.Archivable = true
	local clone = character:Clone()
	character.Archivable = archivable
	if not clone then
		return nil
	end
	MountLook.strip(clone)
	CosmeticLook.applyLure(clone, false)
	for _, d in clone:GetDescendants() do
		if notLook(d) then
			d:Destroy()
		elseif d:IsA("BasePart") then
			d.Anchored = true
		end
	end
	clone:PivotTo(CFrame.new())
	return clone
end

local function GearPreview(scope: Scope, props: Props): Instance
	local classId = State.Value({ "character", "class" })
	local equipment = State.Value({ "character", "equipment" })
	local account = State.Value({ "account" })
	local charLook = State.Value({ "character", "look" })
	local wide = scope:Value(false)

	local viewport = scope:New("ViewportFrame")({
		Name = "Figure",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Paper.Sunken,
		Ambient = Color3.fromRGB(160, 150, 140),
		LightColor = Color3.fromRGB(255, 240, 220),
		LightDirection = Vector3.new(-1, -1, -1),
		Active = true, -- a drag here turns the figure, not the game's camera
		Visible = wide,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
		},
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = 40
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)

	local model: Model? = nil
	local rig: PreviewRig.Rig? = nil
	local function clear()
		if rig then
			rig.stop()
			rig = nil
		end
		if model then
			model:Destroy()
			model = nil
		end
	end
	table.insert(scope, clear)

	local function rebuild()
		clear()
		if not Fusion.peek(wide) then
			return
		end
		local clone = cloneCharacter()
		if not clone then
			return
		end
		local shown: Model = clone
		-- the wardrobe's rule: a copy wearing the character's own look keeps it (layered pieces as rigid stand-ins, a
		-- viewport fits no layered clothing); one still on another look shows the class look on the mannequin
		local acc = Fusion.peek(account)
		local class = Fusion.peek(classId)
		if type(acc) == "table" and type(class) == "string" then
			local equipped = if type(acc.cosmetics) == "table" then acc.cosmetics.equipped else nil
			local spec = CharacterLook.resolve({
				classId = class,
				look = Fusion.peek(charLook),
				outfitId = CharacterLook.outfitOf(acc, class),
				dye = if type(equipped) == "table" then equipped.dye else nil,
				robloxAvatar = type(acc.settings) == "table" and acc.settings.robloxAvatar == true,
			})
			local same = clone:GetAttribute(AvatarBuild.LOOK_KEY) == CharacterLook.lookKey(spec)
			if not same and spec.mode == "class" then
				clone:Destroy()
				shown = AvatarBuild.previewFigure()
				AvatarBuild.applyProcedural(shown, spec, true)
			else
				AvatarBuild.applyProcedural(clone, spec, not same, true)
			end
		end
		PreviewRig.prepare(shown)
		shown.Parent = viewport
		model = shown
		rig = PreviewRig.start(shown)
	end

	-- several changes in a row (a two-hander puts the off-hand away) make one copy
	local pending = false
	local function later()
		if pending then
			return
		end
		pending = true
		task.delay(REBUILD_AFTER, function()
			pending = false
			if viewport.Parent then
				rebuild()
			end
		end)
	end
	table.insert(scope, scope:Observer(equipment):onChange(later))
	table.insert(scope, scope:Observer(charLook):onChange(later))

	-- the held models the server builds after an equipment change, and a new body
	local watched: { RBXScriptConnection } = {}
	local function watch(character: Model?)
		for _, c in watched do
			c:Disconnect()
		end
		table.clear(watched)
		if not character then
			return
		end
		local function onChild(child: Instance)
			if HELD[child.Name] then
				later()
			end
		end
		table.insert(watched, character.ChildAdded:Connect(onChild))
		table.insert(watched, character.ChildRemoved:Connect(onChild))
	end
	watch(Players.LocalPlayer.Character)
	table.insert(
		scope,
		Players.LocalPlayer.CharacterAdded:Connect(function(character: Model)
			watch(character)
			later()
		end)
	)
	table.insert(scope, function()
		watch(nil)
	end)

	local area = scope:New("Frame")({
		Name = "GearPreview",
		Position = props.Position,
		Size = props.Size,
		BackgroundTransparency = 1,
		[Children] = {
			viewport :: any,
			-- too narrow for a figure: the faint class emblem (or its glyph) on the slot colour
			scope:New("Frame")({
				Name = "Emblem",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Paper.Raised,
				BackgroundTransparency = 0.5,
				Visible = scope:Computed(function(use): boolean
					return not use(wide)
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Large }),
					ArtIcon(scope, {
						Key = scope:Computed(function(use): string?
							local c = use(classId)
							return if type(c) == "string" and c ~= "" then UiArt.classEmblem(c) else nil
						end),
						Glyph = scope:Computed(function(use): string
							local class = Classes.get(use(classId) or "")
							return if class then class.icon else ""
						end),
						GlyphColor = Theme.Paper.Heading,
						Transparency = 0.8,
						ScaleType = Enum.ScaleType.Fit,
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromScale(0.8, 0.8),
						Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
						Children = scope:New("UIAspectRatioConstraint")({ AspectRatio = 1 }),
					}),
				},
			}),
		},
	}) :: Frame

	-- the figure in the player's hand (from the front, as the creator shows it)
	PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Yaw = PreviewOrbit.THREE_QUARTER,
		Surface = "paper",
		Aim = function(): (Vector3, number)
			return Vector3.new(0, 0.2, 0), ORBIT
		end,
	})

	local function measure()
		local now = area.AbsoluteSize.X >= MIN_WIDTH
		if now ~= Fusion.peek(wide) then
			wide:set(now)
			if now then
				rebuild()
			else
				clear()
			end
		end
	end
	table.insert(scope, area:GetPropertyChangedSignal("AbsoluteSize"):Connect(measure))
	task.defer(measure)
	return area
end

return GearPreview
