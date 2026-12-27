--!strict
-- The wardrobe's preview (UI/Screens/Wardrobe, mock-up R03): the player's own character on a round dais, in the light of
-- the window's scene (the view has no box of its own), wearing the tried-on thing or the picked set.
--   * it stands still until the player turns it (owner 2026-12-09): a drag, the mouse wheel, the half-turn button
--     (Components/PreviewTurn); a gesture or a level-up plays when tried and on "Play";
--   * its soles stand on the dais in every outfit, and no gesture sinks into it (Anim/PreviewRig, Logic/PreviewStand);
--     under a gesture that sits or kneels the dais is a drum, so a cloak or a skirt that reaches lower is hidden in it;
--   * a pet or a mount stands alone and close on a wider dais, every paw on it; the pet is alive (Anim/PetActor);
--   * a high headgear, a mount, a circling light and the ribbons of an aura or a level-up move the camera back (Logic/PreviewOrbit
--     `stand`), nothing is cut;
--   * a title shows over the head, a portrait frame round the class emblem as the HUD draws it;
--   * another class's outfit shows on the mannequin with the character's face, skin and hair (S132).
-- A viewport draws no particles or trails: Vfx/PreviewFx draws the aura, the light, the trail and the weapon effect.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local BodyB = require(ReplicatedStorage.Shared.Util.BodyB)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local CosmeticStyles = require(ReplicatedStorage.Shared.Data.CosmeticStyles)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local FigureLight = require(script.Parent.Parent.Parent.Components.FigureLight)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local LevelUpScene = require(ReplicatedStorage.Shared.Logic.LevelUpScene)
local LightLook = require(ReplicatedStorage.Shared.Util.LightLook)
local Model = require(script.Parent.Model)
local Motion = require(script.Parent.Parent.Parent.Motion)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)
local OutfitDyes = require(ReplicatedStorage.Shared.Data.OutfitDyes)
local PetActor = require(script.Parent.Parent.Parent.Parent.Anim.PetActor)
local PortraitFrame = require(script.Parent.Parent.Parent.Components.PortraitFrame)
local Premium = require(ReplicatedStorage.Shared.Logic.Premium)
local PreviewFx = require(script.Parent.Parent.Parent.Parent.Vfx.PreviewFx)
local PreviewOrbit = require(ReplicatedStorage.Shared.Logic.PreviewOrbit)
local PreviewRig = require(script.Parent.Parent.Parent.Parent.Anim.PreviewRig)
local PreviewTurn = require(script.Parent.Parent.Parent.Components.PreviewTurn)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Model.Model,
	Layout: Fusion.StateObject<GearLayout.Wardrobe>,
}

local FOV = 40
-- studs kept free on both sides of the figure's middle: the body with its cloak, a light circling round it, the
-- ribbons of an aura lying round the feet
local HALF = 2.1
local HALF_LIGHT = 3.2
local HALF_RIBBONS = 3.7
local AURA_TOP = 4.6 -- studs over the root: the top of an aura's sign (Data/CosmeticStyles, 2026-12-27)
local DAIS = 1.8 -- the radius under a figure
local DRUM = 3 -- studs: the dais's height under a tried gesture (its foot is out of the frame)
local GROUND = PreviewOrbit.SOLE
local AWAIT = 0.25 -- s between two looks for a character that is not there yet
local PET_PLACE = CFrame.new(0, GROUND, 0) * CFrame.Angles(0, math.rad(15), 0)

-- What a character in the world carries that is no part of its look (2026-12-09): the respawn protection's glowing
-- ball (EffectsController), the gathering pickaxe (GatherController), and whatever a viewport draws wrong or not at
-- all.
local NOT_LOOK_NAMES = {
	VaelthornRespawnGlow = true,
	VaelthornPickaxe = true,
	VaelthornRod = true,
	-- the effects in the world (the aura's shell, the trail's attachments): PreviewFx draws them here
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

-- The local character once its body is there.
local function ownCharacter(): Model?
	local character = Players.LocalPlayer.Character
	local whole = character and character:FindFirstChild("Head") and character:FindFirstChild("HumanoidRootPart")
	return if whole then character else nil
end

-- Clone of the local character without scripts, for the viewport: on foot, without the cloak of luring, nothing but
-- its look (the pose and the cloth: PreviewRig). Nil while the character is not there yet or still has no body.
local function cloneCharacter(): Model?
	local character = ownCharacter()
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

-- The corners of everything visible in `model`, in the viewport's space.
local function bounds(model: Instance): (Vector3, Vector3)
	local low = Vector3.one * math.huge
	local high = -low
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			local cf, half = part.CFrame, part.Size / 2
			local reach = Vector3.new(
				math.abs(cf.XVector.X) * half.X + math.abs(cf.YVector.X) * half.Y + math.abs(cf.ZVector.X) * half.Z,
				math.abs(cf.XVector.Y) * half.X + math.abs(cf.YVector.Y) * half.Y + math.abs(cf.ZVector.Y) * half.Z,
				math.abs(cf.XVector.Z) * half.X + math.abs(cf.YVector.Z) * half.Y + math.abs(cf.ZVector.Z) * half.Z
			)
			low = low:Min(cf.Position - reach)
			high = high:Max(cf.Position + reach)
		end
	end
	if high.X < low.X then
		return Vector3.new(-1, GROUND, -1), Vector3.new(1, 2.4, 1)
	end
	return low, high
end

-- The dais: a slate disc in a brass ring with a soft dark spot under the feet, its top just under the soles.
local function dais(
	viewport: ViewportFrame
): { set: (radius: number, spot: number, deep: number?) -> (), folder: Folder }
	local folder = Instance.new("Folder")
	folder.Name = "Dais"
	local function disc(name: string, color: Color3, transparency: number): Part
		local part = Instance.new("Part")
		part.Name = name
		part.Shape = Enum.PartType.Cylinder
		part.Anchored = true
		part.Material = Enum.Material.SmoothPlastic
		part.Color = color
		part.Transparency = transparency
		part.Parent = folder
		return part
	end
	local plate = Theme.mix(Theme.Paper.Border, Theme.Paper.Surface, 0.55)
	local base = disc("Base", Theme.Paper.Sunken, 0)
	local ring = disc("Ring", Theme.Brass.Frame, 0)
	local top = disc("Top", plate, 0)
	local spot = disc("Spot", Theme.mix(plate, Theme.Shade, 0.55), 0.35)
	folder.Parent = viewport
	local function lay(part: Part, radius: number, height: number, under: number)
		part.Size = Vector3.new(height, radius * 2, radius * 2)
		part.CFrame = CFrame.new(0, GROUND - under - height / 2, 0) * CFrame.Angles(0, 0, math.pi / 2)
	end
	return {
		folder = folder,
		set = function(radius: number, dark: number, deep: number?)
			lay(base, radius + 0.04, deep or 0.22, 0.1)
			lay(ring, radius + 0.05, 0.05, 0.05)
			lay(top, radius, 0.06, 0.03)
			lay(spot, dark, 0.02, 0.015)
		end,
	}
end

local function Preview(scope: Scope, props: Props): Instance
	local m = props.Model
	local layout = props.Layout

	local viewport = scope:New("ViewportFrame")({
		Name = "View",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Ambient = FigureLight.AMBIENT,
		LightColor = FigureLight.COLOR,
		Visible = scope:Computed(function(use): boolean
			return use(m.kind) ~= "frame" or use(m.set) ~= nil
		end),
		ZIndex = 2,
	}) :: ViewportFrame
	local camera = Instance.new("Camera")
	camera.FieldOfView = FOV
	camera.Parent = viewport
	viewport.CurrentCamera = camera
	table.insert(scope, camera)
	local floor = dais(viewport)

	local model: Instance? = nil
	local rig: PreviewRig.Rig? = nil
	local fx: PreviewFx.Handle? = nil
	local pet: PetActor.Actor? = nil
	local petShown: string? = nil
	local turn: PreviewTurn.Turn? = nil
	local onMount = false
	local behind = false -- a tried dye on an outfit whose dyed cloth hangs on the back (Data/OutfitDyes.back)
	-- what the camera frames: the middle, the highest point and the room at the sides
	local aim = { x = 0, z = 0, top = PreviewOrbit.HEAD, half = HALF, near = 0, whole = false }

	local function aspect(): number
		local size = viewport.AbsoluteSize
		return if size.Y > 0 then size.X / size.Y else 0.8
	end
	local function startYaw(): number
		return if onMount then PreviewOrbit.SIDE else PreviewOrbit.THREE_QUARTER + (if behind then math.pi else 0)
	end
	-- the view starts anew when the preview changes between a figure, a pet and a mount
	local function subject(kind: string)
		local mount = kind == "mount"
		if kind ~= "figure" then
			behind = false
		end
		if mount ~= onMount or (kind == "pet") ~= (pet ~= nil) then
			onMount = mount
			local t = turn
			if t then
				t.front(startYaw())
				t.state.yaw = t.state.goal
			end
		end
	end
	local function clear()
		if rig then
			rig.stop()
			rig = nil
		end
		if fx then
			fx.stop()
			fx = nil
		end
		if model then
			model:Destroy()
			model = nil
		end
	end
	local function clearPet()
		if pet then
			pet.stop()
			pet = nil
		end
		petShown = nil
	end
	m.replay.run = function(def: Cosmetics.Def)
		if def.kind == "emote" and rig then
			rig.play(def.emote, true)
		elseif def.kind == "levelup" and fx then
			fx.replay()
		end
	end

	-- a mount in its tried or worn look
	local function showMount(skinId: string?)
		local mount = MountLook.preview(peek(m.mountShown), skinId)
		if not mount then
			return
		end
		mount:PivotTo(CFrame.new(0, GROUND, 0) * mount:GetPivot())
		mount.Parent = viewport
		model = mount
		local low, high = bounds(mount)
		-- its middle over the dais, its hooves on it
		mount:PivotTo(CFrame.new(-(low.X + high.X) / 2, GROUND - low.Y, -(low.Z + high.Z) / 2) * mount:GetPivot())
		local wide, deep = math.max(high.X - low.X, high.Z - low.Z), math.min(high.X - low.X, high.Z - low.Z)
		aim.top, aim.half, aim.near, aim.whole = high.Y + GROUND - low.Y, wide / 2 + 0.25, deep / 2, true
		floor.set(wide / 2 * 0.86, wide / 2 * 0.6)
	end

	-- the figure: the character's look with the tried thing or the picked set over it
	local function showFigure(acc: any)
		local mine = m.myClass()
		local set = peek(m.set)
		local entry = if set then Model.setAt(peek(m.saved), set) else nil
		local tried = peek(m.tried)
		local def = if tried and not entry then Cosmetics.get(tried) else nil
		local k = peek(m.kind)
		local look: { [string]: string } = table.clone(acc.cosmetics.equipped)
		local sex = peek(m.sex)
		local outfitId = CharacterLook.outfitOf(acc, mine, sex)
		local avatar = m.onAvatar(acc)
		local other: string? = nil -- the class of the figure when this one cannot wear the outfit
		if entry and mine then
			local looks, _, outfit = Premium.applySet(entry, mine, acc.cosmetics.owned, acc.pets.owned, sex)
			look, outfitId, avatar = looks, outfit or outfitId, false
		else
			local kept = Cosmetics.get(peek(m.keptOutfit) or "")
			local outfit = if def and def.kind == "outfit" then def elseif k == "outfit" or k == "dye" then kept else nil
			local plain = peek(m.keptOutfit) == Model.CLASS_DEFAULT and (k == "outfit" or k == "dye")
			if tried == Model.CLASS_DEFAULT or plain then
				outfitId, avatar = nil, false
			elseif outfit then
				outfitId, avatar = outfit.id, false
				if not CharacterLook.allowed(outfit, mine, sex) then
					other = outfit.class or mine
				end
				sex = outfit.body or sex -- tried on as it is, the other sex's too
			end
			if k == "dye" or k == "look" then
				avatar = false -- they show on the game's outfit
			end
			local dye = peek(m.keptDye)
			if dye and (k == "outfit" or k == "dye") then
				look.dye = dye
			end
			if
				def
				and def.kind ~= "outfit"
				and def.kind ~= "look"
				and def.kind ~= "mountskin"
				and def.kind ~= "pet"
			then
				look[def.kind] = def.id
			end
		end
		-- owner 2026-12-07: a tried feature of the creator: its choice over the character's look
		local shownLook: any = peek(m.charLook)
		if def and def.kind == "look" and def.unlock then
			local withChoice = table.clone(CharacterLook.normalize(shownLook)) :: any
			withChoice[def.unlock.field] = def.unlock.choice
			withChoice.hairColor = CharacterLook.fitHairColor(withChoice.hair, withChoice.hairColor)
			shownLook = withChoice
			avatar = false
		end

		local figure: Model
		if other then
			figure = AvatarBuild.previewFigure()
			AvatarBuild.applyProcedural(
				figure,
				CharacterLook.resolve({
					classId = other,
					look = shownLook,
					outfitId = outfitId,
					sex = sex,
					dye = look.dye,
					robloxAvatar = false,
				}),
				true
			)
		else
			-- 2026-12-27: opened right after entering the world, the window had no character to copy and stayed empty: the
			-- mannequin stands in until the character comes (`awaitCharacter`)
			local copy = cloneCharacter()
			local clone = copy or AvatarBuild.previewFigure()
			figure = clone
			if mine then
				local spec = CharacterLook.resolve({
					classId = mine,
					look = shownLook,
					outfitId = outfitId,
					sex = sex,
					dye = look.dye,
					robloxAvatar = avatar,
				})
				-- catalog clothing 2026-11-01: the clone wears the catalog items of the character's description; another
				-- set (a tried outfit with other items) shows the procedural stand-ins, on the mannequin in the class look
				local same = clone:GetAttribute(AvatarBuild.LOOK_KEY) == CharacterLook.lookKey(spec)
				if not copy then
					AvatarBuild.applyProcedural(clone, spec, true)
				elseif not same and spec.mode == "class" then
					clone:Destroy()
					figure = AvatarBuild.previewFigure()
					AvatarBuild.applyProcedural(figure, spec, true)
				else
					-- owner 2026-12-13: a viewport fits no layered clothing (its raw layers stood off the body): the
					-- layered looks' rigid stand-ins, as on the mannequin
					AvatarBuild.applyProcedural(clone, spec, not same, true)
				end
			end
		end
		model = figure
		PreviewRig.prepare(figure)
		figure.Parent = viewport
		rig = PreviewRig.start(figure, GROUND)
		if rig and def and def.kind == "emote" and def.emote then
			rig.play(def.emote)
		end
		fx = PreviewFx.start(viewport, figure, look, if def and def.kind == "levelup" then def.id else nil)

		local _, high = bounds(figure)
		local aura = CosmeticStyles.list[look.aura or ""]
		aim.x, aim.z, aim.top, aim.near, aim.whole = 0, 0, high.Y, 0, false
		aim.half = if aura and aura.ribbons
			then HALF_RIBBONS
			elseif aura or (look.light and LightLook.ready(look.light)) then HALF_LIGHT
			else HALF
		if aura then
			aim.top = math.max(aim.top, AURA_TOP)
		end
		if def and def.kind == "levelup" then
			-- a level-up reaches far over the head: the whole scene stays in the frame
			local room = LevelUpScene.VIEW
			aim.top, aim.half, aim.whole = GROUND + room.top, room.half, true
		end
		floor.set(DAIS, 1.15, if def and def.kind == "emote" then DRUM else nil)
		-- the figure turns only when this changes: after that it stays as the player turned it
		local worn = if avatar then nil else CharacterLook.bodyBOf(outfitId, other or mine)
		local back = entry == nil
			and peek(m.keptDye) ~= nil
			and worn ~= nil
			and OutfitDyes.back[worn] == true
			and BodyB.ready(worn)
			and BodyB.dyeMap(worn) ~= nil
		if back ~= behind then
			behind = back
			if turn then
				turn.front(startYaw())
			end
		end
	end

	local function rebuild()
		local acc = peek(m.account)
		clear()
		if type(acc) ~= "table" then
			clearPet()
			return
		end
		local k = if peek(m.set) then "outfit" else peek(m.kind)
		local def = Cosmetics.get(peek(m.tried) or "")
		if k == "mountskin" then
			subject("mount")
			clearPet()
			showMount(peek(m.pickedKey))
			return
		end
		local petId = if k ~= "pet" then nil elseif def and def.kind == "pet" then def.id else acc.pets.equipped
		if petId then
			subject("pet")
			if petShown ~= petId then
				clearPet()
				pet = PetActor.new(viewport, petId, PET_PLACE)
				petShown = petId
			end
			local shown = pet
			if shown then
				local size = shown.model:GetAttribute("PetSize")
				local box = if typeof(size) == "Vector3" then size else shown.model:GetExtentsSize()
				local reach = math.max(box.X, box.Z) / 2
				floor.set(math.max(0.9, reach * 1.15), math.max(0.6, reach * 0.8))
				return
			end
		end
		subject("figure")
		clearPet()
		showFigure(acc)
	end

	-- one rebuild for all that changed in a step
	local alive, queued = true, false
	local function queue()
		if not queued then
			queued = true
			task.defer(function()
				queued = false
				if alive then
					rebuild()
				end
			end)
		end
	end
	rebuild()
	for _, source in
		{
			m.tried,
			m.keptOutfit,
			m.keptDye,
			m.kind,
			m.set,
			m.mountShown,
			m.account,
			m.charLook,
			m.classId,
		} :: { any }
	do
		scope:Observer(source):onChange(queue)
	end
	-- the character that comes while the window is open takes the mannequin's place
	local awaitCharacter: thread? = nil
	if not ownCharacter() then
		awaitCharacter = task.spawn(function()
			repeat
				task.wait(AWAIT)
			until ownCharacter()
			awaitCharacter = nil
			queue()
		end)
	end
	table.insert(scope, function()
		alive = false
		if awaitCharacter then
			task.cancel(awaitCharacter)
		end
		clear()
		clearPet()
	end)

	-- ------------------------------------------------------------------------------------------ over the view
	local level = State.Value({ "character", "level" })
	local shownTitle = scope:Computed(function(use): any
		if use(m.kind) ~= "title" or use(m.set) then
			return nil
		end
		local def = Cosmetics.get(use(m.pickedKey) or "")
		return if def and def.title then TitleData.get(def.title) else nil
	end)
	local function caption(name: string, y: UDim, text: any, size: number, color: any, visible: any): Instance
		return scope:New("TextLabel")({
			Name = name,
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.new(0.5, 0, y.Scale, y.Offset),
			Size = UDim2.new(1, -16, 0, size + 6),
			BackgroundTransparency = 1,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = size,
			TextColor3 = color,
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = 0.4,
			Visible = visible,
			ZIndex = 4,
		})
	end
	local titled = scope:Computed(function(use): boolean
		return use(shownTitle) ~= nil
	end)
	local framed = scope:Computed(function(use): boolean
		return use(m.kind) == "frame" and use(m.set) == nil
	end)
	local overlay = scope:New("Frame")({
		Name = "Overlay",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		ZIndex = 3,
		[Children] = {
			caption(
				"OwnName",
				UDim.new(0, 4),
				Players.LocalPlayer.DisplayName,
				Theme.TextSize.Body,
				Theme.Paper.Text,
				titled
			),
			caption(
				"TitlePreview",
				UDim.new(0, 28),
				scope:Computed(function(use): string
					local title = use(shownTitle)
					return if title then Text.get(use, title.nameKey) else ""
				end),
				Theme.TextSize.Small,
				scope:Computed(function(use): Color3
					local title = use(shownTitle)
					return if title then Theme.readable(title.color, "paper") else Theme.Paper.Text
				end),
				titled
			),
			-- the portrait in its frame, as the HUD draws it
			PortraitFrame(scope, {
				Name = "FramePreview",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.4),
				Size = 120,
				FrameId = scope:Computed(function(use): string?
					return if use(m.kind) == "frame" then use(m.pickedKey) else nil
				end),
				ClassColor = Theme.Paper.Heading,
				Visible = framed,
				Content = ArtIcon(scope, {
					Key = scope:Computed(function(use): string?
						local id = use(m.classId)
						return if type(id) == "string" then UiArt.classEmblem(id) else nil
					end),
					Glyph = scope:Computed(function(use): string
						local class = Classes.get(use(m.classId) or "")
						return if class then class.icon else ""
					end),
					GlyphColor = Theme.Paper.Heading,
					Size = UDim2.fromScale(1, 1),
					ImageScale = 0.72,
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Hero },
				}),
			}),
			caption(
				"FrameName",
				UDim.new(0.72, 0),
				Players.LocalPlayer.DisplayName,
				Theme.TextSize.Large,
				Theme.Paper.Text,
				framed
			),
			caption(
				"FrameLevel",
				UDim.new(0.72, 34),
				scope:Computed(function(use): string
					return `Lv {use(level) or 1}`
				end),
				Theme.TextSize.Small,
				Theme.Paper.TextMuted,
				framed
			),
			-- owner 2026-12-12: the tried outfit and dye together, × back to the worn ones, (i) what a dye is
			scope:New("Frame")({
				Name = "TryOn",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 6),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -16, 0, use(layout).hit)
				end),
				BackgroundColor3 = Theme.Paper.Sunken,
				BackgroundTransparency = 0.25,
				ZIndex = 5,
				Visible = scope:Computed(function(use): boolean
					return use(m.combo) ~= nil and use(m.set) == nil
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("TextLabel")({
						Name = "Combo",
						Position = UDim2.fromOffset(10, 0),
						Size = UDim2.new(1, -90, 1, 0),
						BackgroundTransparency = 1,
						TextXAlignment = Enum.TextXAlignment.Left,
						Text = scope:Computed(function(use): string
							return use(m.combo) or ""
						end),
						TextWrapped = true,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Paper.Text,
					}),
					InfoTip.new(scope, {
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.new(1, -62, 0.5, 0),
						Title = Text.T(scope, "wardrobe.try.title"),
						Text = Text.T(scope, "wardrobe.try.info"),
					}),
					scope:New("TextButton")({
						Name = "Reset",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.new(0, 40, 1, 0),
						BackgroundTransparency = 1,
						Text = "×",
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Large,
						TextColor3 = Theme.Paper.Text,
						Visible = scope:Computed(function(use): boolean
							return use(m.keptOutfit) ~= nil or use(m.keptDye) ~= nil
						end),
						[OnEvent("Activated")] = function()
							Sounds.play("click")
							m.reset()
						end,
					}),
				},
			}),
		},
	}) :: Frame

	turn = PreviewTurn(scope, {
		Viewport = viewport,
		Camera = camera,
		Lit = true,
		Parent = overlay,
		Buttons = false,
		Yaw = startYaw(),
		Aim = function(): (Vector3, number)
			local actor = pet
			if actor then
				return actor.aim("whole", FOV, aspect())
			end
			local y, distance = PreviewOrbit.stand(aim.top, aim.half, math.rad(FOV), aspect(), aim.whole)
			return Vector3.new(aim.x, y, aim.z), distance + aim.near
		end,
		Spin = function(): ((radians: number) -> ())?
			return if pet then pet.turn else nil
		end,
	})

	-- a place of the layout inside the preview (its rects are the window's)
	local function inside(
		pick: (GearLayout.Wardrobe) -> GearLayout.Rect
	): (Fusion.Computed<UDim2>, Fusion.Computed<UDim2>)
		return scope:Computed(function(use): UDim2
			local l = use(layout)
			local r = pick(l)
			return UDim2.fromOffset(r.left - l.preview.left, r.top - l.preview.top)
		end),
			scope:Computed(function(use): UDim2
				local r = pick(use(layout))
				return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
			end)
	end
	local turnAt, turnSize = inside(function(l): GearLayout.Rect
		return l.turn
	end)
	local half = scope:New("TextButton")({
		Name = "HalfTurn",
		Position = turnAt,
		Size = turnSize,
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.15,
		AutoButtonColor = false,
		Text = "",
		ZIndex = 6,
		Visible = scope:Computed(function(use): boolean
			return not use(framed)
		end),
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			local t = turn
			if t then
				PreviewOrbit.turn(t.state, math.pi)
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Frame,
				Thickness = Theme.Stroke.Thin,
			}),
			-- a round arrow, drawn: no such glyph in the game's fonts
			scope:New("Frame")({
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
			}),
		},
	}) :: TextButton
	Motion.feedback(scope, half)

	-- the dyes of the shown outfit (Model.tones): discs one under another, more than fit scroll; a dye the player does not
	-- have is a smaller disc
	local swatchAt, swatchSize = inside(function(l): GearLayout.Rect
		return l.swatches
	end)
	local swatches = scope:New("ScrollingFrame")({
		Name = "Swatches",
		Position = swatchAt,
		Size = swatchSize,
		BackgroundTransparency = 1,
		ZIndex = 6,
		Visible = scope:Computed(function(use): boolean
			return use(m.kind) == "outfit" and use(m.set) == nil and #use(m.tones) > 0
		end),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 3,
		ScrollBarImageColor3 = Theme.Paper.Border,
		BorderSizePixel = 0,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
			scope:Computed(function(use, s: Scope): { Instance }
				local out: { Instance } = {}
				for i, tone in use(m.tones) do
					table.insert(
						out,
						s:New("TextButton")({
							Name = tone.id,
							LayoutOrder = i,
							Size = UDim2.fromOffset(use(layout).hit, use(layout).hit),
							BackgroundTransparency = 1,
							Text = "",
							[OnEvent("Activated")] = function()
								Sounds.play("click")
								m.pickTone(tone.id)
							end,
							[Children] = s:New("Frame")({
								AnchorPoint = Vector2.new(0.5, 0.5),
								Position = UDim2.fromScale(0.5, 0.5),
								Size = if tone.owned then UDim2.fromOffset(30, 30) else UDim2.fromOffset(20, 20),
								BackgroundColor3 = tone.color,
								[Children] = {
									s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
									s:New("UIStroke")({
										Color = s:Computed(function(use2): Color3
											return if use2(m.tone) == tone.id
												then Theme.Accent.Top
												else Theme.Paper.Border
										end),
										Thickness = Theme.Stroke.Normal,
									}),
								},
							}),
						})
					)
				end
				return out
			end) :: any,
		},
	})

	local glow = VfxTextures.get("glow")
	return scope:New("Frame")({
		Name = "Preview",
		Position = scope:Computed(function(use): UDim2
			local r = use(layout).preview
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(layout).preview
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		[Children] = {
			-- the light behind the figure
			scope:New("ImageLabel")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.44),
				Size = UDim2.fromScale(1.5, 1.2),
				BackgroundTransparency = 1,
				Image = if glow then glow.id else "",
				ImageColor3 = Theme.Paper.Border,
				ImageTransparency = 0.45,
				ZIndex = 1,
			}),
			viewport,
			overlay,
			swatches,
			half,
		},
	})
end

return Preview
