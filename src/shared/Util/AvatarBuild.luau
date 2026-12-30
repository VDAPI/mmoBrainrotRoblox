--!strict
-- Class looks on a model (DESIGN-17 §9a, S132): the HumanoidDescription of a character (server: standard R15 body and
-- scales, no avatar animations, catalog clothing and accessories) and the procedural look drawn from parts over it
-- (body colours, garments, hairstyle, face) from a Logic/CharacterLook.LookSpec. Used by the server (CosmeticService on
-- the real character, the mannequin) and the client previews (creator, wardrobe, look window: a clone of the mannequin
-- or of the own character). Every apply first removes what it added before, so it can be called again at any time.
-- The Cloak of Luring (Util/CosmeticLook.applyLure) adds its cape over the outfit named by OUTFIT_ATTRIBUTE (wearOver).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")

local BodyB = require("./BodyB")
local BodyK = require("../Data/BodyK")
local BodyLooks = require("../Data/BodyLooks")
local CharacterLook = require("../Logic/CharacterLook")
local ClassKit = require("../Logic/ClassKit")
local ClassKits = require("../Data/ClassKits")
local ClothSway = require("../Logic/ClothSway")
local LayeredLook = require("../Logic/LayeredLook")
local LayeredLooks = require("../Data/LayeredLooks")
local ClassLooks = require("../Data/ClassLooks")
local FaceKit = require("../Data/FaceKit")
local FaceKitPieces = require("../Data/FaceKitPieces")
local FaceParts = require("../Data/FaceParts")
local HairTint = require("../Logic/HairTint")
local HeadB = require("../Data/HeadB")
local HeadPieces = require("../Logic/HeadPieces")
local LookBuild = require("./LookBuild")
local MarkerFrame = require("./MarkerFrame")
local OutfitsB = require("../Data/OutfitsB")
local OutfitsK = require("../Data/OutfitsK")
local WornLight = require("./WornLight")

local AvatarBuild = {}

-- ReplicatedStorage child the server builds (a standard R15 figure, anchored, no scripts) for the client previews.
AvatarBuild.MANNEQUIN = "VaelthornMannequin"
-- the classes' Shirt / Pants (s<id>, p<id>) and catalog pieces (a<id>) for the previews, from the server
AvatarBuild.CLOTHES = "VaelthornClothes"
-- Model attribute: the look key (Logic/CharacterLook.lookKey) of the description the character wears (the server sets
-- it, the wardrobe compares it).
AvatarBuild.LOOK_KEY = "VaelthornLookKey"
-- Attribute of the mesh that is the skin of a sculpted head (Data/HeadB), like a body part's for the statues.
AvatarBuild.HEAD_SKIN = "VaelthornHeadSkin"

local FOLDER = "VaelthornClassLook"
local HIDDEN = "VaelthornHiddenClothes"
local COLOR_ATTRIBUTE = "VaelthornColor"
local ALPHA_ATTRIBUTE = "VaelthornAlpha" -- the Head's own Transparency while a sculpted head (Data/HeadB) hides it
local ASSET_ATTRIBUTE = "VaelthornClassLook" -- an owner's accessory put on through Humanoid:AddAccessory
local OUTFIT_CAPE = "OutfitCape"
local OVER = 20 -- WrapLayer order of a layer over a whole outfit (wearOver): past the outfit's own layers
local CLOTH_TAG = ClothSway.TAG -- owner 2026-12-07: swinging kit pieces (Controllers/ClothController)
-- 2026-12-29: the body B outfit a model wears, and which of the outfit's rigid pieces a part is (CosmeticLook.applyLure)
AvatarBuild.OUTFIT_ATTRIBUTE = "VaelthornOutfitB"
AvatarBuild.PIECE_ATTRIBUTE = "OutfitPiece"
local QUIVER_GARMENTS = { quiver_back = true, ember_arrows = true }
-- W10: the face accessories of the dynamic heads by name (description: Eyebrows / Lashes, loaded asset: Brows / Lashes)
local FACE_ACCESSORY: { [string]: string } = { Eyebrows = "brows", Brows = "brows", Lashes = "lashes" }

-- R6 parts take the colour of their R15 counterpart (a game set to R6 still shows the outfit).
local R6_PART: { [string]: string } = {
	Torso = "UpperTorso",
	["Left Arm"] = "LeftUpperArm",
	["Right Arm"] = "RightUpperArm",
	["Left Leg"] = "LeftUpperLeg",
	["Right Leg"] = "RightUpperLeg",
}

-- Animation fields of a description: the game plays its own motions (S110-S117), never the avatar's.
local ANIMATIONS = {
	"IdleAnimation",
	"WalkAnimation",
	"RunAnimation",
	"JumpAnimation",
	"FallAnimation",
	"ClimbAnimation",
	"SwimAnimation",
	"MoodAnimation",
}
-- Rigid accessory fields of a description (comma-separated catalog ids).
local ACCESSORY_FIELDS = {
	"HatAccessory",
	"HairAccessory",
	"FaceAccessory",
	"NeckAccessory",
	"ShouldersAccessory",
	"FrontAccessory",
	"BackAccessory",
	"WaistAccessory",
}
local COLOR_FIELDS = { "HeadColor", "TorsoColor", "LeftArmColor", "RightArmColor", "LeftLegColor", "RightLegColor" }

local warned: { [string]: boolean } = {}
local function warnOnce(key: string, text: string)
	if not warned[key] then
		warned[key] = true
		warn(`[AvatarBuild] {text}`)
	end
end

-- The body B outfit the look wears now (Util/BodyB.ready: the body and the outfit in the place), nil = its kit.
local function outfitBOf(spec: CharacterLook.LookSpec): string?
	return if spec.mode == "class" and BodyB.ready(spec.bodyB) then spec.bodyB else nil
end

-- Description ---------------------------------------------------------------------------------------

-- The description of a character (server; the client never applies descriptions). Class mode: the game's body (W09,
-- Data/BodyLooks) in the skin colour, the catalog face, clothing and accessories of the spec and nothing else, scaled
-- by the body editor. Avatar mode (owner 2026-12-11: the player's own Roblox avatar or the game's outfit, never both): a
-- copy of `base` (the player's own description) with its own body, head, colours, clothing and accessories, its scales
-- clamped (Logic/CharacterLook.clampScales: the R15 hitbox stays standard). Both: a dev trial's body over it, no
-- animations. Catalog clothing 2026-11-01: every catalog item goes in with its own accessory type, layered clothing
-- with IsLayered and its layering order (fitted over the body), a rigid accessory on its attachment
-- (Logic/CharacterLook.accessoryList).
function AvatarBuild.description(spec: CharacterLook.LookSpec, base: HumanoidDescription?): HumanoidDescription
	local desc: any = if base and spec.mode == "avatar" then base:Clone() else Instance.new("HumanoidDescription")
	local style = BodyLooks.current() -- Studio test 2026-11-01 (Data/BodyLooks.styles)
	local scales: { [string]: number } = style.scales :: any
	if spec.mode == "avatar" and base then
		scales = CharacterLook.clampScales({
			height = base.HeightScale,
			width = base.WidthScale,
			depth = base.DepthScale,
			head = base.HeadScale,
			bodyType = base.BodyTypeScale,
			proportion = base.ProportionScale,
		})
		scales = table.clone(scales)
		scales.height *= style.scales.height
	end
	-- owner 2026-12-07: the body editor's scales (Logic/CharacterLook.bodyScales; all 1 in avatar mode)
	desc.HeightScale = scales.height * spec.build.height
	desc.WidthScale = scales.width * spec.build.width
	desc.DepthScale = scales.depth * spec.build.depth
	desc.HeadScale = scales.head * spec.build.head
	-- owner 2026-12-08: and its shape scales (Roblox's body type and slenderness; 0 in avatar mode)
	desc.BodyTypeScale = math.clamp(scales.bodyType + spec.build.bodyType, 0, 1)
	desc.ProportionScale = math.clamp(scales.proportion + spec.build.slender, 0, 1)
	if not (spec.mode == "avatar" and base) then
		for _, field in BodyLooks.PART_FIELDS do
			desc[field] = if style.blocky then 0 else BodyLooks.parts[field] or 0
		end
	end
	if spec.mode == "class" and spec.face and not style.blocky then
		desc.Head = spec.face.head -- W10: the face is a dynamic head
	end
	local trialBody = spec.bodyParts
	if trialBody then
		for _, field in BodyLooks.PART_FIELDS do
			local id = trialBody[field]
			if id then
				desc[field] = id
			end
		end
	end
	for _, field in ANIMATIONS do
		desc[field] = 0
	end
	if spec.mode == "class" then
		local skin = Color3.fromHex(spec.skin or ClassLooks.skinById[ClassLooks.DEFAULT_LOOK.skin].color)
		for _, field in COLOR_FIELDS do
			desc[field] = skin
		end
		-- a dynamic head draws its own face (a face decal would not show on it); a block head wears the style's decal
		desc.Face = style.face
		-- R10: a class outfit names the classic clothes of its kit; body B wears none (its own texture and layers)
		local bare = outfitBOf(spec) ~= nil
		desc.Shirt = if bare then 0 else spec.shirt
		desc.Pants = if bare then 0 else spec.pants
		desc.GraphicTShirt = 0
		for _, field in ACCESSORY_FIELDS do
			desc[field] = ""
		end
		pcall(function()
			-- layered clothing of a copied description never in the class look; the face's brows and lashes (W10)
			local list = {}
			local face = if style.blocky then nil else spec.face
			if face and face.browsId ~= 0 then
				table.insert(
					list,
					{ AssetId = face.browsId, AccessoryType = Enum.AccessoryType.Eyebrow, IsLayered = true, Order = 1 }
				)
			end
			if face then
				table.insert(
					list,
					{ AssetId = face.lashes, AccessoryType = Enum.AccessoryType.Eyelash, IsLayered = true, Order = 2 }
				)
			end
			desc:SetAccessories(list, true)
		end)
	else
		if spec.shirt ~= 0 then
			desc.Shirt = spec.shirt
		end
		if spec.pants ~= 0 then
			desc.Pants = spec.pants
		end
	end
	local accessories = spec.accessories
	if spec.kit and spec.kitDrop and (outfitBOf(spec) ~= nil or AvatarBuild.hasKit(spec.kit)) then
		-- owner 2026-12-07: the Blender kit replaces the garments' catalog pieces; the hair stays, unless the kit wears
		-- a piece on the head (the NPC kits' hats and hoods, ClassKit.coversHair)
		local hairId = if spec.hair and ClassKit.coversHair(spec.kit) then spec.hair.catalog else 0
		local kept = {}
		for _, piece in accessories do
			local hair = hairId ~= 0 and piece.id == hairId and piece.type == "Hair"
			if not spec.kitDrop[piece.id] and not hair then
				table.insert(kept, piece)
			end
		end
		accessories = kept
	end
	if #accessories > 0 then
		-- the description's own entries (the face's brows and lashes, an avatar's clothing) by type name, then every
		-- catalog item of the look; in avatar mode an outfit's layered item takes the place of the avatar's of its kind
		local ok, why = pcall(function()
			local existing: { CharacterLook.AccessoryEntry } = {}
			for _, entry in desc:GetAccessories(true) do
				local copy = table.clone(entry)
				local kind = entry.AccessoryType
				copy.AccessoryType = if typeof(kind) == "EnumItem" then kind.Name else tostring(kind)
				table.insert(existing, copy)
			end
			local list = {}
			for _, entry in CharacterLook.accessoryList(existing, accessories, spec.mode == "avatar") do
				local copy: any = table.clone(entry)
				copy.AccessoryType = (Enum.AccessoryType :: any)[entry.AccessoryType]
				table.insert(list, copy)
			end
			desc:SetAccessories(list, true)
		end)
		if not ok then
			-- rigid items through their accessory fields; layered clothing has no field
			warnOnce("accessories", `SetAccessories failed ({tostring(why)}): only the rigid catalog items`)
			for _, piece in accessories do
				local def = ClassLooks.CATALOG_TYPES[piece.type]
				local field = if def then def.field else nil
				if field then
					local now = desc[field]
					desc[field] = if now ~= "" then `{now},{piece.id}` else tostring(piece.id)
				end
			end
		end
	end
	return desc :: HumanoidDescription
end

-- Procedural look -----------------------------------------------------------------------------------

type Ctx = {
	model: Model,
	folder: Folder,
	color: Color3,
	head: BasePart?,
	torso: BasePart?,
	lower: BasePart?,
	part: (name: string) -> BasePart?,
}

local function weld(part: BasePart, to: BasePart, offset: CFrame)
	part.CFrame = to.CFrame * offset
	local w = Instance.new("WeldConstraint")
	w.Part0 = to
	w.Part1 = part
	w.Parent = part
end

local function piece(
	ctx: Ctx,
	to: BasePart?,
	size: Vector3,
	offset: CFrame,
	color: Color3?,
	material: Enum.Material?,
	shape: Enum.PartType?
): BasePart?
	if not to then
		return nil
	end
	local part = Instance.new("Part")
	part.Name = "Piece"
	part.Size = Vector3.new(math.max(size.X, 0.05), math.max(size.Y, 0.05), math.max(size.Z, 0.05))
	part.Shape = shape or Enum.PartType.Block
	part.Color = color or ctx.color
	part.Material = material or Enum.Material.SmoothPlastic
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	weld(part, to, offset)
	part.Parent = ctx.folder
	return part
end

-- Size and offset relative to a part's size (so pieces fit clamped avatar scales too).
local function rel(to: BasePart?, x: number, y: number, z: number): Vector3
	if not to then
		return Vector3.zero
	end
	return Vector3.new(to.Size.X * x, to.Size.Y * y, to.Size.Z * z)
end

local function at(to: BasePart?, x: number, y: number, z: number): CFrame
	if not to then
		return CFrame.identity
	end
	return CFrame.new(to.Size.X * x, to.Size.Y * y, to.Size.Z * z)
end

local function lighter(color: Color3, t: number): Color3
	return color:Lerp(Color3.new(1, 1, 1), t)
end

-- Both sides of the body: f(part, side) with side -1 = left, 1 = right.
local function pair(ctx: Ctx, left: string, right: string, fn: (part: BasePart?, side: number) -> ())
	fn(ctx.part(left), -1)
	fn(ctx.part(right), 1)
end

-- Owner 2026-10-21 ("the looks of our characters are awful"): garments that cover the body are drawn as shells, a copy
-- of the body part's own mesh a little larger in the garment's colour and material, so cloth and plate follow the
-- Dawson body (W09) instead of standing off it as blocks. `k` scales the part's size, `offset` is in its space. A body
-- without meshes (the block figure, R6) gets a block of the same size.
local function shell(
	ctx: Ctx,
	body: BasePart?,
	k: Vector3,
	offset: CFrame?,
	color: Color3?,
	material: Enum.Material?
): BasePart?
	if not body then
		return nil
	end
	local size = body.Size * k
	if not body:IsA("MeshPart") then
		return piece(ctx, body, size, offset or CFrame.identity, color, material)
	end
	local archivable = body.Archivable
	body.Archivable = true
	local part = body:Clone()
	body.Archivable = archivable
	if not part then
		return piece(ctx, body, size, offset or CFrame.identity, color, material)
	end
	part:ClearAllChildren()
	part.Name = "Piece"
	part.Size = size
	part.TextureID = ""
	part.Color = color or ctx.color
	part.Material = material or Enum.Material.Fabric
	part.Transparency = 0
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	weld(part, body, offset or CFrame.identity)
	part.Parent = ctx.folder
	return part
end

-- A round piece (a ball with a stretched sphere mesh), for pauldrons, hoods and collars.
local function blob(ctx: Ctx, to: BasePart?, size: Vector3, offset: CFrame, color: Color3?, material: Enum.Material?)
	local part = piece(ctx, to, Vector3.one * math.max(size.X, size.Y, size.Z), offset, color, material)
	if part then
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Scale = size / part.Size.X
		mesh.Parent = part
	end
	return part
end

-- A flared skirt from the waist to the ankles: `n` cloth panels round the hips, leaning outwards to the hem.
local function skirt(ctx: Ctx, n: number, material: Enum.Material?)
	local l = ctx.lower
	if not l then
		return
	end
	local upper = ctx.part("LeftUpperLeg")
	local lowerLeg = ctx.part("LeftLowerLeg")
	local length = ((if upper then upper.Size.Y else 1.2) + (if lowerLeg then lowerLeg.Size.Y else 1.2)) * 0.92
	local rx, rz = l.Size.X * 0.5, l.Size.Z * 0.62
	local flare = math.rad(9)
	for i = 0, n - 1 do
		local a = (i + 0.5) / n * math.pi * 2
		local x, z = math.sin(a) * rx, math.cos(a) * rz
		local width = 2 * math.pi * math.max(rx, rz) / n * 1.18
		-- the panel hangs from the hip ring, turned to face out and leaning out at the hem
		local cf = CFrame.new(x, l.Size.Y * 0.2, z)
			* CFrame.Angles(0, a, 0)
			* CFrame.Angles(flare, 0, 0)
			* CFrame.new(0, -length / 2, 0)
		piece(ctx, l, Vector3.new(width, length, 0.07), cf, nil, material or Enum.Material.Fabric)
	end
end

-- Shoes over both feet (the base body's bare feet read badly under every outfit).
local function shoes(ctx: Ctx)
	pair(ctx, "LeftFoot", "RightFoot", function(foot)
		blob(ctx, foot, rel(foot, 1.18, 1.45, 1.1), at(foot, 0, 0.1, -0.03), nil, Enum.Material.Leather)
	end)
end

local function cape(ctx: Ctx)
	local t = ctx.torso
	local part = piece(
		ctx,
		t,
		rel(t, 0.95, 1.65, 0.12),
		at(t, 0, -0.38, 0.6) * CFrame.Angles(0.12, 0, 0),
		nil,
		Enum.Material.Fabric
	)
	if part then
		part.Name = OUTFIT_CAPE
	end
end

local function belt(ctx: Ctx)
	local l = ctx.lower
	shell(ctx, l, Vector3.new(1.07, 0.34, 1.12), at(l, 0, 0.36, 0), nil, Enum.Material.Leather)
end

local function cap(ctx: Ctx, height: number)
	local h = ctx.head
	piece(ctx, h, rel(h, 1.06, height, 1.06), at(h, 0, 0.5 - height / 2 + 0.02, 0.05), nil, Enum.Material.Fabric)
end

-- One drawing per procedural garment of Logic/CharacterLook.GARMENTS (tests/classlooks.spec checks the names; the
-- number of parts drawn matches GARMENTS[g].pieces).
local DRAW: { [string]: (ctx: Ctx) -> () } = {
	-- a round hood over the back and the top of the head (the face stays free) and its tail down the neck
	hood = function(ctx)
		local h = ctx.head
		if not h then
			return
		end
		blob(ctx, h, rel(h, 1.16, 0.9, 1.06), at(h, 0, 0.2, 0.26), nil, Enum.Material.Fabric)
		piece(
			ctx,
			h,
			rel(h, 0.62, 0.55, 0.1),
			at(h, 0, -0.42, 0.42) * CFrame.Angles(-0.35, 0, 0),
			nil,
			Enum.Material.Fabric
		)
	end,
	crown = function(ctx)
		local h = ctx.head
		piece(
			ctx,
			h,
			Vector3.new(0.18, (h and h.Size.X or 1) * 0.92, (h and h.Size.Z or 1) * 0.92),
			at(h, 0, 0.42, 0.03) * CFrame.Angles(0, 0, math.rad(90)),
			nil,
			Enum.Material.Neon,
			Enum.PartType.Cylinder
		)
	end,
	mask = function(ctx)
		local h = ctx.head
		blob(ctx, h, rel(h, 0.8, 0.3, 0.3), at(h, 0, -0.18, -0.38), nil, Enum.Material.Fabric)
	end,
	cape = cape,
	pauldrons = function(ctx)
		local t = ctx.torso
		for _, side in { -1, 1 } do
			blob(ctx, t, rel(t, 0.42, 0.34, 1.0), at(t, 0.52 * side, 0.42, 0), nil, Enum.Material.Fabric)
		end
	end,
	-- plate over the chest and the hips
	breastplate = function(ctx)
		shell(ctx, ctx.torso, Vector3.new(1.07, 1.03, 1.12), nil, nil, Enum.Material.Metal)
		shell(
			ctx,
			ctx.lower,
			Vector3.new(1.09, 1.1, 1.14),
			nil,
			ctx.color:Lerp(Color3.new(), 0.15),
			Enum.Material.Metal
		)
	end,
	plate_pauldrons = function(ctx)
		local t = ctx.torso
		for _, side in { -1, 1 } do
			blob(
				ctx,
				t,
				rel(t, 0.5, 0.36, 1.08),
				at(t, 0.56 * side, 0.42, 0) * CFrame.Angles(0, 0, -0.2 * side),
				nil,
				Enum.Material.Metal
			)
		end
	end,
	gauntlets = function(ctx)
		pair(ctx, "LeftLowerArm", "RightLowerArm", function(arm)
			shell(ctx, arm, Vector3.new(1.16, 0.62, 1.16), at(arm, 0, -0.2, 0), nil, Enum.Material.Metal)
		end)
	end,
	greaves = function(ctx)
		pair(ctx, "LeftLowerLeg", "RightLowerLeg", function(leg)
			shell(ctx, leg, Vector3.new(1.12, 0.85, 1.14), at(leg, 0, -0.04, 0), nil, Enum.Material.Metal)
		end)
	end,
	belt = belt,
	-- the robe falls from the hips as a flared skirt of panels (the legs under it are in the robe's colour)
	robe_skirt = function(ctx)
		skirt(ctx, 8, Enum.Material.Fabric)
	end,
	holy_symbol = function(ctx)
		local t = ctx.torso
		piece(ctx, t, rel(t, 0.07, 0.38, 0.08), at(t, 0, 0.08, -0.56), nil, Enum.Material.Metal)
		piece(ctx, t, rel(t, 0.2, 0.06, 0.08), at(t, 0, 0.16, -0.56), nil, Enum.Material.Metal)
	end,
	-- a sash round the waist
	sash = function(ctx)
		shell(ctx, ctx.torso, Vector3.new(1.08, 0.2, 1.13), at(ctx.torso, 0, -0.38, 0), nil, Enum.Material.Fabric)
	end,
	stole = function(ctx)
		local t = ctx.torso
		for _, side in { -1, 1 } do
			piece(ctx, t, rel(t, 0.12, 1.05, 0.06), at(t, 0.2 * side, -0.08, -0.55), nil, Enum.Material.Fabric)
		end
	end,
	leather_vest = function(ctx)
		shell(ctx, ctx.torso, Vector3.new(1.06, 1.0, 1.1), nil, nil, Enum.Material.Leather)
	end,
	quiver_back = function(ctx)
		local t = ctx.torso
		local tilt = CFrame.Angles(0, 0, math.rad(90 - 25))
		local d = (t and t.Size.Z or 1) * 0.36
		piece(
			ctx,
			t,
			Vector3.new((t and t.Size.Y or 1.6) * 1.0, d, d),
			at(t, 0.18, 0.08, 0.64) * tilt,
			nil,
			Enum.Material.Leather,
			Enum.PartType.Cylinder
		)
		piece(
			ctx,
			t,
			Vector3.new(0.22, d * 0.8, d * 0.8),
			at(t, 0.38, 0.55, 0.64) * tilt,
			lighter(ctx.color, 0.55),
			Enum.Material.Fabric,
			Enum.PartType.Cylinder
		)
	end,
	bracers = function(ctx)
		pair(ctx, "LeftLowerArm", "RightLowerArm", function(arm)
			shell(ctx, arm, Vector3.new(1.14, 0.55, 1.14), at(arm, 0, -0.18, 0), nil, Enum.Material.Leather)
		end)
	end,
	-- shoes and leather cuffs up the shins
	boots = function(ctx)
		shoes(ctx)
		pair(ctx, "LeftLowerLeg", "RightLowerLeg", function(leg)
			shell(ctx, leg, Vector3.new(1.14, 0.55, 1.14), at(leg, 0, -0.24, 0), nil, Enum.Material.Leather)
		end)
	end,
	high_collar = function(ctx)
		local t = ctx.torso
		blob(ctx, t, rel(t, 0.7, 0.36, 0.8), at(t, 0, 0.5, 0.08), nil, Enum.Material.Fabric)
	end,
	belt_book = function(ctx)
		belt(ctx)
		local l = ctx.lower
		piece(ctx, l, rel(l, 0.22, 1.1, 0.42), at(l, 0.6, -0.3, -0.1), nil, Enum.Material.Fabric)
	end,
	-- a short cape over the shoulders, shaped like the chest
	shoulder_mantle = function(ctx)
		shell(ctx, ctx.torso, Vector3.new(1.13, 0.3, 1.18), at(ctx.torso, 0, 0.43, 0), nil, Enum.Material.Fabric)
	end,
	helm_crest = function(ctx)
		local h = ctx.head
		blob(ctx, h, rel(h, 1.12, 0.72, 1.14), at(h, 0, 0.2, 0.06), nil, Enum.Material.Metal)
		piece(ctx, h, rel(h, 0.1, 0.32, 0.86), at(h, 0, 0.56, 0.06), lighter(ctx.color, 0.15), Enum.Material.Metal)
	end,
	fur_mantle = function(ctx)
		shell(ctx, ctx.torso, Vector3.new(1.17, 0.32, 1.22), at(ctx.torso, 0, 0.42, 0.02), nil, Enum.Material.Fabric)
	end,
	fur_collar = function(ctx)
		local t = ctx.torso
		blob(ctx, t, rel(t, 0.78, 0.26, 1.08), at(t, 0, 0.5, 0), nil, Enum.Material.Fabric)
	end,
	spectacles = function(ctx)
		local h = ctx.head
		for _, side in { -1, 1 } do
			piece(
				ctx,
				h,
				Vector3.new(0.04, (h and h.Size.Y or 1.2) * 0.2, (h and h.Size.Y or 1.2) * 0.2),
				at(h, 0.2 * side, 0.06, -0.51) * CFrame.Angles(0, math.rad(90), 0),
				nil,
				Enum.Material.Glass,
				Enum.PartType.Cylinder
			)
		end
	end,
	wreath = function(ctx)
		local h = ctx.head
		piece(
			ctx,
			h,
			Vector3.new(0.12, (h and h.Size.X or 1.2) * 1.02, (h and h.Size.Z or 1.2) * 1.02),
			at(h, 0, 0.3, 0.02) * CFrame.Angles(0, 0, math.rad(90)),
			nil,
			Enum.Material.Grass,
			Enum.PartType.Cylinder
		)
	end,
	glow_seams = function(ctx)
		local t = ctx.torso
		piece(ctx, t, rel(t, 0.05, 0.86, 0.04), at(t, 0, 0, -0.56), nil, Enum.Material.Neon)
		piece(ctx, t, rel(t, 0.9, 0.05, 0.04), at(t, 0, -0.22, -0.56), nil, Enum.Material.Neon)
	end,
	ember_arrows = function(ctx)
		local t = ctx.torso
		piece(ctx, t, rel(t, 0.12, 0.14, 0.24), at(t, 0.42, 0.66, 0.64), nil, Enum.Material.Neon)
	end,
	amulet = function(ctx)
		local t = ctx.torso
		local d = (t and t.Size.X or 2) * 0.09
		piece(ctx, t, Vector3.new(d, d, d), at(t, 0, 0.18, -0.56), nil, Enum.Material.Neon, Enum.PartType.Ball)
	end,
	tabard = function(ctx)
		local t = ctx.torso
		piece(ctx, t, rel(t, 0.55, 1.45, 0.06), at(t, 0, -0.3, -0.57), nil, Enum.Material.Fabric)
	end,
	chain_mail = function(ctx)
		shell(ctx, ctx.torso, Vector3.new(1.05, 1.06, 1.1), at(ctx.torso, 0, -0.03, 0), nil, Enum.Material.DiamondPlate)
	end,
	hair_short = function(ctx)
		cap(ctx, 0.38)
	end,
	hair_long = function(ctx)
		cap(ctx, 0.38)
		local h = ctx.head
		piece(ctx, h, rel(h, 1.0, 1.1, 0.3), at(h, 0, -0.2, 0.45), nil, Enum.Material.Fabric)
	end,
	hair_ponytail = function(ctx)
		cap(ctx, 0.38)
		local h = ctx.head
		piece(
			ctx,
			h,
			rel(h, 0.22, 0.72, 0.2),
			at(h, 0, -0.12, 0.62) * CFrame.Angles(-0.3, 0, 0),
			nil,
			Enum.Material.Fabric
		)
	end,
	hair_braid = function(ctx)
		cap(ctx, 0.38)
		local h = ctx.head
		piece(ctx, h, rel(h, 0.18, 0.95, 0.18), at(h, 0, -0.35, 0.56), nil, Enum.Material.Fabric)
	end,
	hair_topknot = function(ctx)
		cap(ctx, 0.38)
		local h = ctx.head
		local d = (h and h.Size.X or 1.2) * 0.4
		piece(ctx, h, Vector3.new(d, d, d), at(h, 0, 0.6, 0.1), nil, Enum.Material.Fabric, Enum.PartType.Ball)
	end,
	hair_curly = function(ctx)
		local h = ctx.head
		piece(ctx, h, rel(h, 1.14, 0.5, 1.14), at(h, 0, 0.3, 0.05), nil, Enum.Material.Fabric)
		piece(ctx, h, rel(h, 1.1, 0.5, 0.4), at(h, 0, 0.05, 0.42), nil, Enum.Material.Fabric)
	end,
	hair_swept = function(ctx)
		cap(ctx, 0.38)
		local h = ctx.head
		piece(
			ctx,
			h,
			rel(h, 1.05, 0.2, 0.42),
			at(h, 0, 0.48, -0.28) * CFrame.Angles(0.4, 0, 0),
			nil,
			Enum.Material.Fabric
		)
	end,
	hair_shaved = function(ctx)
		local h = ctx.head
		if h and h:IsA("MeshPart") then
			return -- W09: the dynamic head is bare (a shadow box over a sculpted scalp looks like a cap)
		end
		local part = piece(ctx, h, rel(h, 1.01, 0.3, 1.01), at(h, 0, 0.36, 0.02), nil, Enum.Material.SmoothPlastic)
		if part then
			part.Transparency = 0.35
		end
	end,
}
AvatarBuild.DRAW = DRAW

-- Face ----------------------------------------------------------------------------------------------

-- W10: facial hair from parts; owner 2026-12-07: the head details and the paints drawn from parts (Data/FaceParts).
local BEARDS = FaceParts.BEARDS
AvatarBuild.BEARDS = BEARDS
local DETAIL_COLORS = FaceParts.DETAIL_COLORS
local DETAILS = FaceParts.DETAILS
AvatarBuild.DETAILS = DETAILS
local PAINT_SHAPES = FaceParts.PAINT_SHAPES
AvatarBuild.PAINT_SHAPES = PAINT_SHAPES

-- A part of a beard, a detail or a paint shape (see the tables above) on `head` at `offset`.
local function facePiece(
	ctx: Ctx,
	head: BasePart,
	size: Vector3,
	offset: CFrame,
	shape: any,
	color: Color3,
	material: Enum.Material,
	alpha: any
): BasePart?
	local part: BasePart?
	-- owner 2026-12-08: a Ball part is always a sphere (its size goes uniform), so "ball" is a stretched sphere too
	if shape == "round" or shape == "ball" then
		part = blob(ctx, head, size, offset, color, material)
	else
		part = piece(ctx, head, size, offset, color, material, Enum.PartType.Block)
	end
	if part then
		part.Name = "FacePiece"
		if type(alpha) == "number" and alpha > 0 then
			part.Transparency = alpha
		end
	end
	return part
end

-- Owner 2026-12-07: the parts of a DETAILS / PAINT_SHAPES list on the head (head-size units from its centre).
local function headParts(ctx: Ctx, head: BasePart, list: { { any } }, face: CharacterLook.FaceSpec)
	local hair = Color3.fromHex(face.hair)
	local paint = Color3.fromHex(face.paintColor)
	for _, p in list do
		local role = p[8]
		local color = if role == "hair"
			then hair
			elseif role == "paint" then paint
			else Color3.fromHex(DETAIL_COLORS[role] or DETAIL_COLORS.gold)
		local material = if role == "hair"
				or role == "cloth"
				or role == "quill"
				or role == "tip"
			then Enum.Material.Fabric
			elseif role == "leather" then Enum.Material.Leather
			elseif role == "lens" then Enum.Material.Glass
			elseif role == "paint" then Enum.Material.SmoothPlastic
			else Enum.Material.Metal
		local tilt = if type(p[10]) == "number" then p[10] else 0
		facePiece(
			ctx,
			head,
			rel(head, p[1], p[2], p[3]),
			at(head, p[4], p[5], p[6]) * CFrame.Angles(0, 0, tilt),
			p[7],
			color,
			material,
			p[9]
		)
	end
end

-- Owner 2026-11-01: the chosen face on the block head (Data/BodyLooks.blockFaces) without the face kit: a decal on the
-- head's mesh stretches over its texture map, so the texture goes and the image sits on an unseen sheet before the head.
local function blockFace(ctx: Ctx, face: CharacterLook.FaceSpec)
	local head = ctx.head
	local image = BodyLooks.blockFaces[face.id]
	if not head or not image then
		return
	end
	if head:IsA("MeshPart") then
		head.TextureID = ""
	end
	local sheet =
		piece(ctx, head, Vector3.new(head.Size.X * 0.92, head.Size.Y * 0.92, 0.05), CFrame.new(0, 0, -head.Size.Z / 2))
	if sheet then
		sheet.Name = "FaceSheet"
		sheet.Transparency = 1
		local decal = Instance.new("Decal")
		decal.Name = "face"
		decal.Face = Enum.NormalId.Front
		decal.Texture = `rbxassetid://{image}`
		decal.ZIndex = FaceKit.Z_FACE
		decal.Parent = sheet
		-- owner 2026-12-08: the irises in the eye colour under the face (its irises are see-through), the light
		-- accents of a dark skin over it
		local iris = BodyLooks.irises[face.id]
		if iris and iris ~= 0 then
			local under = Instance.new("Decal")
			under.Name = "Iris"
			under.Face = Enum.NormalId.Front
			under.Texture = `rbxassetid://{iris}`
			under.Color3 = Color3.fromHex(face.eyes)
			under.ZIndex = FaceKit.Z_IRIS
			under.Parent = sheet
		end
		local weight = FaceKit.lightWeight(head.Color.R, head.Color.G, head.Color.B)
		if BodyLooks.faceLight ~= 0 and weight > 0 then
			local over = Instance.new("Decal")
			over.Name = "FaceLight"
			over.Face = Enum.NormalId.Front
			over.Texture = `rbxassetid://{BodyLooks.faceLight}`
			over.Transparency = 1 - weight
			over.ZIndex = FaceKit.Z_LIGHT
			over.Parent = sheet
		end
	end
end

-- The beard and the face paint of the look on a dynamic head (its eyes, nose and mouth are its own).
local function drawFace(ctx: Ctx, face: CharacterLook.FaceSpec)
	local head = ctx.head
	local front = head and head:FindFirstChild("FaceFrontAttachment")
	if not head or not front or not front:IsA("Attachment") then
		return
	end
	local w = head.Size.X
	local hair = Color3.fromHex(face.hair)
	local beard: { { any } } = BEARDS[face.beard] or {}
	for _, p in beard do
		facePiece(
			ctx,
			head,
			Vector3.new(p[1] * w, p[2] * w, p[3] * w),
			front.CFrame * CFrame.new(p[4] * w, p[5] * w, p[6] * w),
			p[7],
			hair,
			Enum.Material.Fabric,
			p[8]
		)
	end
	-- owner 2026-12-07: the head detail and a paint drawn from parts
	local detail = DETAILS[face.detail]
	if detail then
		headParts(ctx, head, detail, face)
	end
	local image = BodyLooks.paints[face.paint]
	local shapes = PAINT_SHAPES[face.paint]
	if shapes and not (image and image ~= 0) then
		headParts(ctx, head, shapes, face)
	end
	if image and image ~= 0 then
		local decal = Instance.new("Decal")
		decal.Name = "FacePaint"
		decal.Face = Enum.NormalId.Front
		decal.Texture = `rbxassetid://{image}`
		decal.Color3 = Color3.fromHex(face.paintColor)
		decal.Transparency = 0.1
		decal.Parent = head
		-- the folder is destroyed on clear; the decal lives on the head, so a value in the folder points at it
		local ref = Instance.new("ObjectValue")
		ref.Name = "FacePaintRef"
		ref.Value = decal
		ref.Parent = ctx.folder
	end
end

-- Owner 2026-12-08: the face kit (Data/FaceKit) -----------------------------------------------------------------
-- Beards, head details and the face masks modelled on the block head in Blender and imported as one model. The pieces
-- of the look's choices are welded to the head where they sat on the modelled head (the markers give the frame back),
-- grown with the live head and moved with the face's features (Data/BodyLooks.faceLayout).

type KitItem = { item: BasePart, piece: FaceKitPieces.Piece, name: string }
type FaceKitModel = { frame: CFrame, scale: number, items: { KitItem }, groups: { [string]: boolean } }
local faceKits: { [Instance]: FaceKitModel } = setmetatable({}, { __mode = "k" }) :: any

-- A model of ReplicatedStorage.Assets.FaceLooks (the face kit, the models of head B).
local function faceLook(name: string): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild(FaceKit.FOLDER)
	return folder and folder:FindFirstChild(name)
end

local function faceKit(): FaceKitModel?
	local template = faceLook(FaceKit.MODEL)
	if not template then
		return nil
	end
	local known = faceKits[template]
	if known then
		return known
	end
	local frame, scale = MarkerFrame.read(template, FaceKit.MARKERS)
	if not frame then
		warnOnce("facekit", `Assets.{FaceKit.FOLDER}.{FaceKit.MODEL} has no markers: the face is drawn from parts`)
		return nil
	end
	local items: { KitItem } = {}
	local groups: { [string]: boolean } = {}
	for _, item in template:GetDescendants() do
		if item:IsA("BasePart") then
			local name = MarkerFrame.baseName(item.Name)
			local piece = FaceKitPieces[name]
			if piece then
				table.insert(items, { item = item, piece = piece, name = name })
				groups[piece.group] = true
			end
		end
	end
	local made: FaceKitModel = { frame = frame, scale = scale, items = items, groups = groups }
	faceKits[template] = made
	return made
end

-- Head B (Data/HeadB, docs/zespol/kreator/KONTRAKT-GLOWA.md): the meshes of its models by the choice they belong
-- to, each with its model's frame.
type HeadPiece = { item: BasePart, piece: HeadPieces.Piece, frame: CFrame, scale: number }
type HeadGroups = { [string]: { HeadPiece } }
local headModels: { [Instance]: HeadGroups } = setmetatable({}, { __mode = "k" }) :: any
local NO_GROUPS: HeadGroups = {}

local function headModel(name: string): HeadGroups
	local template = faceLook(name)
	if not template then
		return NO_GROUPS
	end
	local known = headModels[template]
	if known then
		return known
	end
	local frame, scale = MarkerFrame.read(template, HeadB.markers(name))
	if not frame then
		warnOnce(name, `Assets.{HeadB.FOLDER}.{name} has no markers: not worn`)
		return NO_GROUPS
	end
	local groups: HeadGroups = {}
	for _, item in template:GetDescendants() do
		if item:IsA("BasePart") then
			-- Import 3D may keep the name on the Model it wraps a mesh in
			local parent = item.Parent
			local holder = if parent and parent ~= template and parent:IsA("Model") then parent.Name else ""
			local piece = HeadPieces.parse(item.Name) or HeadPieces.parse(holder)
			if piece then
				local list = groups[piece.group]
				if not list then
					list = {}
					groups[piece.group] = list
				end
				table.insert(list, { item = item, piece = piece, frame = frame, scale = scale })
			end
		end
	end
	headModels[template] = groups
	return groups
end

local function headGroup(group: string): { HeadPiece }?
	for _, name in HeadB.MODELS do
		local list = headModel(name)[group]
		if list then
			return list
		end
	end
	return nil
end

local function headHas(group: string): boolean
	return headGroup(group) ~= nil
end

local function idsOf(list: { any }): { string }
	local out = {}
	for _, entry in list do
		table.insert(out, entry.id)
	end
	return out
end
local HAIR_IDS = idsOf(ClassLooks.HAIRS)
local BROW_IDS = idsOf(ClassLooks.BROWS)
local WOMEN_HAIR: { [string]: boolean } = {}
for _, entry in ClassLooks.HAIRS do
	if entry.sex == "f" then
		WOMEN_HAIR[entry.id] = true
	end
end

-- Whether the place has the sculpted head of `faceId` and hair to wear on it (without any the block head stays whole:
-- its own hair fits nothing else).
local function headReady(faceId: string): boolean
	local face = headGroup(faceId)
	if not face or HeadPieces.pick(HAIR_IDS[1], headHas, HAIR_IDS) == nil then
		return false
	end
	for _, entry in face do
		if entry.piece.role == HeadB.SKIN then
			return true
		end
	end
	return false
end

-- The face whose sculpted head a look of `faceId` wears: its own, else the closest one in the place (Data/HeadB.nearest:
-- the women's until their heads are imported), nil = none.
local function headFor(faceId: string): string?
	if headReady(faceId) then
		return faceId
	end
	local near: { string } = HeadB.nearest[faceId] or {}
	for _, other in near do
		if headReady(other) then
			return other
		end
	end
	return nil
end

-- (the men's: a woman's face not in the place wears the closest of them)
local function everyHeadReady(): boolean
	for _, face in ClassLooks.FACES do
		if face.sex == nil and not headReady(face.id) then
			return false
		end
	end
	return true
end

-- The hairstyles modelled only in the face kit (no Roblox hair of their own, Data/BodyLooks.hairStandIn).
local kitOnlyHairs: { [string]: boolean } = {}
for hairId in BodyLooks.hairStandIn do
	kitOnlyHairs[hairId] = true
end

-- Owner 2026-12-08 night: whether the creator offers a hairstyle. One modelled only in the face kit waits for a place
-- whose kit has its pieces (an older import wears a close Roblox hair in its stead, Data/BodyLooks.hairStandIn); every
-- other hairstyle is always there. With the sculpted heads in the place: the hairstyles modelled on them (a saved one
-- that is not wears its nearest, Data/HeadB.nearest). Owner 2026-12-25: a woman's hairstyle is always offered, on its
-- nearest until its own is in the place.
function AvatarBuild.hairAvailable(hairId: string): boolean
	if WOMEN_HAIR[hairId] then
		return true
	end
	if everyHeadReady() then
		return hairId == HeadB.BARE or headHas(hairId)
	end
	if not kitOnlyHairs[hairId] then
		return true
	end
	return AvatarBuild.kitHasHair(hairId)
end

-- Whether the place's face kit has the pieces of a hairstyle: a block head then wears the kit's own (kitHair), never
-- the Roblox hair.
function AvatarBuild.kitHasHair(hairId: string): boolean
	local kit = faceKit()
	return kit ~= nil and kit.groups[hairId] == true
end

-- 2026-12-09: whether the server loads a Roblox hairstyle into the look parts (CosmeticService): only while some figure
-- can wear it, i.e. on a body that is not the block one, or while the kit lacks the hairstyle or a kit-only one it
-- stands in for (Data/BodyLooks.hairStandIn). Never while every face has its sculpted head (Data/HeadB).
function AvatarBuild.robloxHairNeeded(hairId: string): boolean
	if BodyLooks.current().blocky and everyHeadReady() then
		return false
	end
	if not BodyLooks.current().blocky or not AvatarBuild.kitHasHair(hairId) then
		return true
	end
	for kitOnly, standIn in BodyLooks.hairStandIn do
		if standIn == hairId and not AvatarBuild.kitHasHair(kitOnly) then
			return true
		end
	end
	return false
end

-- The vertical shift (studs on the standard head) of a piece that follows a feature of the face.
local function featureShift(faceId: string, anchor: string): number
	local layout = BodyLooks.faceLayout[faceId]
	local value = if layout and anchor ~= "" then (layout :: any)[anchor] else nil
	return if type(value) == "number" then value else 0
end

local function roleColor(role: FaceKit.Role, hair: Color3, skin: Color3, eyes: Color3?): Color3
	if role.skin then
		return skin
	elseif role.eye and eyes then
		return eyes
	end
	local shade = role.hair
	if shade then
		if shade > 0 then
			return hair:Lerp(Color3.new(1, 1, 1), shade)
		elseif shade < 0 then
			return hair:Lerp(Color3.new(), -shade)
		end
		return hair
	end
	return Color3.fromHex(role.hex or "#808080")
end

local function roleMaterial(name: string, head: BasePart): Enum.Material
	if name == "" then
		return head.Material
	end
	local ok, material = pcall(function()
		return (Enum.Material :: any)[name]
	end)
	return if ok and material then material else Enum.Material.SmoothPlastic
end

-- A copy of `item`, a mesh modelled on a head of FaceKit.HEAD_SIZE (`frame`, `scale`: its model's MarkerFrame), sized
-- for `head`, and its place on it: `shift` studs (on the modelled head) from where it sat, grown with the head; `wide`
-- scales it across the face about the head's middle.
local function seatOnHead(
	item: BasePart,
	frame: CFrame,
	scale: number,
	head: BasePart,
	shift: Vector3,
	wide: number?
): (BasePart, CFrame)
	local grow = head.Size / FaceKit.HEAD_SIZE * Vector3.new(wide or 1, 1, 1)
	local local0 = frame:ToObjectSpace(item.CFrame)
	local turn = local0.Rotation
	local part = item:Clone()
	part.Size = item.Size
		* scale
		* Vector3.new((turn.XVector * grow).Magnitude, (turn.YVector * grow).Magnitude, (turn.ZVector * grow).Magnitude)
	part.Anchored = false
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	return part, CFrame.new((local0.Position * scale + shift) * grow) * turn
end

-- Wears every piece of the kit whose group is in `groups` on `head` (`hairHex` the hair colour, `faceId` the face whose
-- features the pieces follow); the placed parts by group.
local function placeFaceKit(
	ctx: Ctx,
	kit: FaceKitModel,
	head: BasePart,
	groups: { [string]: boolean },
	hairHex: string,
	faceId: string
): { [string]: { BasePart } }
	local hair = Color3.fromHex(hairHex)
	local skin = head.Color
	local out: { [string]: { BasePart } } = {}
	for _, entry in kit.items do
		local piece = entry.piece
		if not groups[piece.group] then
			continue
		end
		local role = FaceKit.ROLES[piece.role] or FaceKit.ROLES.hair
		-- the piece moved with its feature
		local shift = Vector3.new(0, featureShift(faceId, piece.anchor), 0)
		local part, seat = seatOnHead(entry.item, kit.frame, kit.scale, head, shift)
		part:ClearAllChildren()
		part.Name = `Face_{piece.group}`
		part.Color = roleColor(role, hair, skin)
		part.Material = roleMaterial(role.material, head)
		part.Transparency = FaceKit.TRANSPARENCY[entry.name]
			or FaceKit.TRANSPARENCY[piece.group]
			or role.transparency
			or 0
		part.CastShadow = not role.skin and part.Transparency == 0
		if part:IsA("MeshPart") then
			part.TextureID = ""
		end
		weld(part, head, seat)
		part.Parent = ctx.folder
		local list = out[piece.group]
		if not list then
			list = {}
			out[piece.group] = list
		end
		table.insert(list, part)
	end
	return out
end

-- The side of `part` that looks where the head looks (a decal on it faces out of the face).
local function frontOf(part: BasePart, head: BasePart): Enum.NormalId
	local v = part.CFrame:VectorToObjectSpace(head.CFrame.LookVector)
	local ax, ay, az = math.abs(v.X), math.abs(v.Y), math.abs(v.Z)
	if az >= ax and az >= ay then
		return if v.Z < 0 then Enum.NormalId.Front else Enum.NormalId.Back
	elseif ax >= ay then
		return if v.X > 0 then Enum.NormalId.Right else Enum.NormalId.Left
	end
	return if v.Y > 0 then Enum.NormalId.Top else Enum.NormalId.Bottom
end

local function decalOn(part: BasePart, head: BasePart, name: string, image: number, z: number): Decal
	local decal = Instance.new("Decal")
	decal.Name = name
	decal.Face = frontOf(part, head)
	decal.Texture = `rbxassetid://{image}`
	decal.ZIndex = z
	decal.Parent = part
	return decal
end

-- The whole face from the kit: the face mask with the face, the irises and the paint, the brows, the beard and the head
-- detail.
-- False when the kit or its face mask is missing (the face is drawn the old way).
local function kitFace(ctx: Ctx, face: CharacterLook.FaceSpec): boolean
	local head = ctx.head
	local kit = faceKit()
	local image = BodyLooks.blockFaces[face.id]
	if not head or not kit or not image then
		return false
	end
	local groups: { [string]: boolean } = { [FaceKit.MASK_FACE] = true }
	if face.beard ~= "beard_none" then
		groups[face.beard] = true
	end
	if face.detail ~= "detail_none" then
		groups[face.detail] = true
	end
	local layout = BodyLooks.faceLayout[face.id]
	local brows = FaceKit.BROWS[face.brows] or 0
	if brows ~= 0 and not (layout and layout.brows == false) then
		groups[FaceKit.MASK_BROWS] = true
	end
	local placed = placeFaceKit(ctx, kit, head, groups, face.hair, face.id)
	local masks = placed[FaceKit.MASK_FACE]
	local mask = masks and masks[1]
	if not mask then
		-- an old import without the mask: nothing of the kit stays, the old face is drawn
		for _, list in placed do
			for _, part in list do
				part:Destroy()
			end
		end
		return false
	end
	-- the head's own face texture goes (the mask covers the front), the chosen face lies on the mask
	if head:IsA("MeshPart") then
		head.TextureID = ""
	end
	decalOn(mask, head, "face", image, FaceKit.Z_FACE)
	-- owner 2026-12-08: the irises in the eye colour under the face (its irises are see-through), the light accents of
	-- a dark skin over it
	local iris = BodyLooks.irises[face.id]
	if iris and iris ~= 0 then
		local decal = decalOn(mask, head, "Iris", iris, FaceKit.Z_IRIS)
		decal.Color3 = Color3.fromHex(face.eyes)
	end
	local weight = FaceKit.lightWeight(head.Color.R, head.Color.G, head.Color.B)
	if BodyLooks.faceLight ~= 0 and weight > 0 then
		local decal = decalOn(mask, head, "FaceLight", BodyLooks.faceLight, FaceKit.Z_LIGHT)
		decal.Transparency = 1 - weight
	end
	local paint = BodyLooks.paints[face.paint]
	if paint and paint ~= 0 then
		local decal = decalOn(mask, head, "FacePaint", paint, FaceKit.Z_PAINT)
		decal.Color3 = Color3.fromHex(face.paintColor)
		decal.Transparency = 0.1
	elseif PAINT_SHAPES[face.paint] then
		headParts(ctx, head, PAINT_SHAPES[face.paint], face)
	end
	local strips: { BasePart } = placed[FaceKit.MASK_BROWS] or {}
	for _, strip in strips do
		strip.Transparency = 1
		strip.CastShadow = false
		local decal = decalOn(strip, head, "Brows", brows, 1)
		decal.Color3 = Color3.fromHex(face.hair)
	end
	return true
end

-- Owner 2026-12-08 night ("the character's look is better but still not it"): the hairstyles modelled on the block head
-- in the face kit (tools/faces/hair_kit.py: a group per hairstyle, its pieces in the hair colour, a shade darker under
-- and lighter on a few locks) instead of the classic Roblox hairs. False when the imported kit has no pieces of the
-- hairstyle (an older import): the Roblox hair is worn.
local function kitHair(ctx: Ctx, hairId: string, hairHex: string): boolean
	local head = ctx.head
	local kit = faceKit()
	if not head or not kit then
		return false
	end
	local placed = placeFaceKit(ctx, kit, head, { [hairId] = true }, hairHex, "")
	return placed[hairId] ~= nil
end

-- Takes a child off the model until clearProcedural puts it back.
local function park(model: Model, item: Instance)
	local hidden = model:FindFirstChild(HIDDEN)
	if not hidden then
		local folder = Instance.new("Folder")
		folder.Name = HIDDEN
		folder.Parent = model
		hidden = folder
	end
	item.Parent = hidden
end

-- Head B on a figure ------------------------------------------------------------------------------------------------

-- The colour head B's eyes get for a picked swatch: the eye texture's light and shadow grey the iris, so the paint is
-- richer than the swatch and the iris on the screen reads as the swatch (docs/zespol/kreator/okno/OKNO.md, "Oczy").
local EYE_SATURATION, EYE_VALUE = 1.35, 1.15
local function eyePaint(swatch: Color3): Color3
	local h, s, v = swatch:ToHSV()
	return Color3.fromHSV(h, math.min(1, s * EYE_SATURATION), math.min(1, v * EYE_VALUE))
end

-- Wears the meshes of `group` (a face, a hairstyle, brows, a beard, a detail of Data/HeadB) on `head` of the look's
-- `face`: the colour by role, the import's own texture (TextureID or SurfaceAppearance) left over it. `mode`: a
-- hairstyle's part under a hat; `beardId`: the choice whose mesh of this face `group` is (Data/HeadB.PER_FACE).
local function placeHeadGroup(
	ctx: Ctx,
	head: BasePart,
	face: CharacterLook.FaceSpec,
	group: string,
	mode: HeadB.HairMode?,
	beardId: string?
): { [string]: BasePart }
	local out: { [string]: BasePart } = {}
	local hair = Color3.fromHex(face.hair)
	local eyes = eyePaint(Color3.fromHex(face.eyes))
	local forward, up, wide = HeadPieces.shift(face.id, group)
	local painted = beardId ~= nil and HeadB.PER_FACE[beardId] == true
	local entries: { HeadPiece } = headGroup(group) or {}
	for _, entry in entries do
		local piece = entry.piece
		if mode and not HeadPieces.worn(piece.level, mode) then
			continue
		end
		local role = HeadB.ROLES[piece.role]
		if not role then
			warnOnce(`role:{piece.role}`, `{entry.item.Name}: no role {piece.role} in Data/HeadB, worn in grey`)
			role = { material = "SmoothPlastic" }
		end
		local part, seat = seatOnHead(entry.item, entry.frame, entry.scale, head, Vector3.new(0, up, -forward), wide)
		for _, child in part:GetChildren() do
			if not child:IsA("SurfaceAppearance") then
				child:Destroy()
			end
		end
		local textured = part:FindFirstChildOfClass("SurfaceAppearance") ~= nil
			or (part:IsA("MeshPart") and part.TextureID ~= "")
		if part:IsA("MeshPart") and part.TextureID ~= "" then
			warnOnce(
				`texture:{entry.item.Name}`,
				`{entry.item.Name}: its texture hides the look's colour, run tools/studio/sort_imports.luau`
			)
		end
		part.Name = `Face_{group}`
		part.Color = roleColor(role, hair, head.Color, eyes)
		part.Material = if textured then Enum.Material.SmoothPlastic else roleMaterial(role.material, head)
		part.Transparency = role.transparency or 0
		if painted then
			local look = part:FindFirstChildOfClass("SurfaceAppearance")
			if look then
				look.Color = part.Color -- see-through hair: the part's own colour does not show
			end
		end
		part.CastShadow = not role.eye and not painted and part.Transparency == 0
		weld(part, head, seat)
		part.Parent = ctx.folder
		if role.skin then
			-- the Head part stays the one place of the skin colour (a description, a dye trial, a statue sets it)
			part:SetAttribute(AvatarBuild.HEAD_SKIN, true)
			local link = head:GetPropertyChangedSignal("Color"):Connect(function()
				part.Color = head.Color
			end)
			part.Destroying:Once(function()
				link:Disconnect()
			end)
		end
		out[piece.role] = out[piece.role] or part
	end
	return out
end

-- The face of the look drawn on a sculpted head, with the head it wears as its `id` (headFor); nil = no sculpted head:
-- only the game's own look has one (never the player's Roblox avatar, nor a trial's head) and a face in the place.
local function sculptedFace(ctx: Ctx, spec: CharacterLook.LookSpec): CharacterLook.FaceSpec?
	local face = spec.face
	if spec.mode ~= "class" or not face or not ctx.head or not BodyLooks.current().blocky then
		return nil
	end
	local trialBody = spec.bodyParts
	local id = if trialBody and trialBody.Head then nil else headFor(face.id)
	if not id or id == face.id then
		return if id then face else nil
	end
	local worn = table.clone(face)
	worn.id = id
	return worn
end

-- The sculpted head over the Head part, which goes out of sight (clearProcedural brings it back) with the face decals
-- on it: the eyes, the brows, the beard, the head detail and the paint on the skin. `hairMode`: a detail on the crown
-- is not worn under a hat.
local function headFace(ctx: Ctx, face: CharacterLook.FaceSpec, hairMode: HeadB.HairMode)
	local head = ctx.head
	if not head then
		return
	end
	local skin = placeHeadGroup(ctx, head, face, face.id)[HeadB.SKIN]
	head:SetAttribute(ALPHA_ATTRIBUTE, head.Transparency)
	head.Transparency = 1
	for _, child in head:GetChildren() do
		if child:IsA("Decal") then
			park(ctx.model, child) -- a decal shows on an unseen part too
		end
	end
	local brows = HeadPieces.pick(face.brows, headHas, BROW_IDS)
	if brows then
		placeHeadGroup(ctx, head, face, brows)
	end
	local function has(id: string): boolean
		return headHas(HeadPieces.group(id, face.id))
	end
	local beard = if face.beard ~= "beard_none" then HeadPieces.pick(face.beard, has) else nil
	if beard then
		placeHeadGroup(ctx, head, face, HeadPieces.group(beard, face.id), nil, beard)
	end
	local detail = ClassLooks.detailById[face.detail]
	if detail and face.detail ~= "detail_none" and not (detail.top and hairMode ~= "all") then
		local kit = faceKit()
		if headHas(face.detail) then
			placeHeadGroup(ctx, head, face, face.detail)
		elseif kit and kit.groups[face.detail] then
			placeFaceKit(ctx, kit, head, { [face.detail] = true }, face.hair, face.id)
		elseif DETAILS[face.detail] then
			headParts(ctx, head, DETAILS[face.detail], face)
		end
	end
	local paint = BodyLooks.paints[face.paint]
	if skin and paint and paint ~= 0 then
		local decal = decalOn(skin, head, "FacePaint", paint, FaceKit.Z_PAINT)
		decal.Color3 = Color3.fromHex(face.paintColor)
		decal.Transparency = 0.1
	end
end

-- The look's hairstyle on a sculpted head, or the nearest one modelled; under a hat its part below the cut.
local function headHair(ctx: Ctx, face: CharacterLook.FaceSpec, hairId: string, hairMode: HeadB.HairMode)
	local head = ctx.head
	local group = if hairId == HeadB.BARE and not headHas(hairId)
		then nil
		else HeadPieces.pick(hairId, headHas, HAIR_IDS)
	if head and group then
		placeHeadGroup(ctx, head, face, group, hairMode)
	end
end

-- W10: a look part the server loaded into ReplicatedStorage (Data/BodyLooks.PARTS_FOLDER).
local function lookPart(name: string): Instance?
	local folder = ReplicatedStorage:FindFirstChild(BodyLooks.PARTS_FOLDER)
	return folder and folder:FindFirstChild(name)
end

-- W10: where a layered accessory (WrapLayer) sits on the head in a preview, in head sizes (x, y, z): a ViewportFrame
-- does not fit layered clothing to the body, so the raw mesh is placed and scaled like the fitted one on a live
-- character (measured in Studio on the base body: hair around the head's centre, brows and lashes on the face).
local LAYERED_AT: { [string]: Vector3 } = {
	hair = Vector3.new(0, 0, 0),
	brows = Vector3.new(0, 0.111, -0.21),
	lashes = Vector3.new(0, 0.058, -0.205),
}

-- Puts an accessory on: the handle on the matching attachment of the model first (a preview or the anchored mannequin
-- solves no weld outside the Workspace), then Humanoid:AddAccessory. Marked so clearProcedural removes it. `layered` =
-- the LAYERED_AT kind when a preview shows a layered accessory.
local function wear(ctx: Ctx, accessory: Accessory, layered: string?): boolean
	local humanoid = ctx.model:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		accessory:Destroy()
		return false
	end
	accessory:SetAttribute(ASSET_ATTRIBUTE, true)
	local handle = accessory:FindFirstChild("Handle")
	if handle and handle:IsA("BasePart") then
		handle.CanCollide = false
		handle.CanQuery = false
		handle.CanTouch = false
		handle.Massless = true
		local head = ctx.head
		local at = if layered and handle:FindFirstChildOfClass("WrapLayer") then LAYERED_AT[layered] else nil
		if at and head then
			-- the raw mesh at the size the fitted one has: the head's scale against its own original size
			local original = head:FindFirstChild("OriginalSize")
			local k = if original
					and original:IsA("Vector3Value")
					and original.Value.Y > 0
				then head.Size.Y / original.Value.Y
				else 1
			handle.Size *= k
			handle.CFrame = head.CFrame * CFrame.new(at * head.Size)
		end
		for _, att in (if at then {} else handle:GetChildren()) :: { Instance } do
			if att:IsA("Attachment") then
				local target: Instance? = nil
				for _, p in ctx.model:GetChildren() do
					if p:IsA("BasePart") and p ~= handle then
						target = p:FindFirstChild(att.Name)
						if target then
							break
						end
					end
				end
				if target and target:IsA("Attachment") then
					handle.CFrame = target.WorldCFrame * att.CFrame:Inverse()
					break
				end
			end
		end
		-- a part welded to the handle (the tint shell of a classic hair) follows it: nothing solves a weld in a preview
		for _, weld in accessory:GetDescendants() do
			if weld:IsA("Weld") and weld.Part0 == handle and weld.Part1 then
				weld.Part1.CFrame = handle.CFrame * weld.C0 * weld.C1:Inverse()
			end
		end
	end
	local ok = pcall(function()
		humanoid:AddAccessory(accessory)
	end)
	if not ok then
		accessory:Destroy()
	end
	return ok
end

-- One more layer over the body B outfit `model` wears, in the cut of its body; nil when it is not in the place or was
-- refused. It goes with the look (clearProcedural).
function AvatarBuild.wearOver(model: Model, asset: string): Accessory?
	local woman = BodyB.wornModel(model) == BodyB.WOMAN
	local template = (if woman then BodyB.layer(BodyB.womanName(asset)) else nil) or BodyB.layer(asset)
	if not template then
		return nil
	end
	local clone = template:Clone()
	LookBuild.stripScripts(clone)
	local handle = clone:FindFirstChild("Handle")
	local wrap = handle and handle:FindFirstChildOfClass("WrapLayer")
	if wrap then
		wrap.Order = LayeredLooks.ORDER + OVER
		pcall(function()
			(wrap :: any).AutoSkin = Enum.WrapLayerAutoSkin.Disabled
		end)
	end
	local ctx: Ctx = {
		model = model,
		folder = nil :: any, -- `wear` draws no parts
		color = Color3.new(1, 1, 1),
		head = nil,
		torso = nil,
		lower = nil,
		part = function()
			return nil
		end,
	}
	return if wear(ctx, clone) then clone else nil
end

-- Studio review 2026-10-31: Roblox now delivers every classic hair as a MeshPart handle with a TextureID and nothing
-- that tints it (MeshPart.Color does not tint a TextureID). The texture moves to a SpecialMesh (its VertexColor tints)
-- on a part welded to the handle, the handle hides. The server does it once on the loaded hair (CosmeticService,
-- MeshSize known there); a hair that has its shell, a layered one or one without a texture is left as it is. False
-- when nothing was made.
local HAIR_SHELL = "VaelthornHairShell"
function AvatarBuild.hairShell(accessory: Instance): boolean
	local handle = accessory:FindFirstChild("Handle")
	if not handle or not handle:IsA("MeshPart") or handle.TextureID == "" or handle:FindFirstChild(HAIR_SHELL) then
		return false
	end
	if handle:FindFirstChildWhichIsA("WrapLayer") or handle:FindFirstChildWhichIsA("SurfaceAppearance") then
		return false
	end
	local size = handle.MeshSize
	if size.X <= 0 or size.Y <= 0 or size.Z <= 0 then
		return false
	end
	local shell = Instance.new("Part")
	shell.Name = HAIR_SHELL
	shell.Size = handle.Size
	shell.CFrame = handle.CFrame
	shell.CanCollide = false
	shell.CanQuery = false
	shell.CanTouch = false
	shell.Massless = true
	shell.CastShadow = handle.CastShadow
	local mesh = Instance.new("SpecialMesh")
	mesh.MeshType = Enum.MeshType.FileMesh
	mesh.MeshId = handle.MeshId
	mesh.TextureId = handle.TextureID
	mesh.Scale = handle.Size / size
	mesh.Parent = shell
	local weld = Instance.new("Weld")
	weld.Part0 = handle
	weld.Part1 = shell
	weld.Parent = shell
	shell.Parent = handle
	handle.Transparency = 1
	handle.TextureID = ""
	return true
end

-- Tints the textures of an accessory with a hair colour (Logic/HairTint): SurfaceAppearance.Color on a light texture,
-- the plain colour for a light colour on a black one; a classic SpecialMesh takes the colour as its vertex colour.
-- Hair fixes 2026-10-31: a texture of known colour (`tone`) keeps its strands and only has its hue nudged.
local function tint(accessory: Instance, hex: string, light: boolean, tone: string?)
	local mode, rgb = HairTint.plan(hex, light, tone)
	local color = Color3.new(rgb[1], rgb[2], rgb[3])
	for _, item in accessory:GetDescendants() do
		if item:IsA("SurfaceAppearance") then
			if mode == "flat" then
				item:Destroy()
			else
				pcall(function()
					(item :: any).Color = color
				end)
			end
		elseif item:IsA("MeshPart") and mode == "flat" then
			item.TextureID = ""
			item.Color = color
			item.Material = Enum.Material.SmoothPlastic
		elseif item:IsA("SpecialMesh") then
			item.VertexColor = Vector3.new(rgb[1], rgb[2], rgb[3])
		end
	end
end

-- W10, previews only (the server swaps the head through the description): the dynamic head of `faceId` in place of the
-- figure's head, scaled like the head it replaces (its OriginalSize against its size) and set on the neck.
local function swapHead(model: Model, faceId: string)
	local old = model:FindFirstChild("Head")
	local template = lookPart(`head_{faceId}`)
	if not old or not old:IsA("BasePart") or old:GetAttribute("VaelthornFace") == faceId then
		return
	end
	if not template or not template:IsA("MeshPart") then
		return
	end
	local oldOriginal = old:FindFirstChild("OriginalSize")
	local newOriginal = template:FindFirstChild("OriginalSize")
	local factor = Vector3.one
	if oldOriginal and oldOriginal:IsA("Vector3Value") and oldOriginal.Value.Magnitude > 0 then
		factor = old.Size / oldOriginal.Value
	end
	local head = template:Clone()
	local base = if newOriginal and newOriginal:IsA("Vector3Value") then newOriginal.Value else head.Size
	head.Size = base * factor
	for _, att in head:GetChildren() do
		if att:IsA("Attachment") then
			att.Position *= factor
		end
	end
	local oldNeck = old:FindFirstChild("NeckRigAttachment")
	local newNeck = head:FindFirstChild("NeckRigAttachment")
	if oldNeck and oldNeck:IsA("Attachment") and newNeck and newNeck:IsA("Attachment") then
		head.CFrame = oldNeck.WorldCFrame * newNeck.CFrame:Inverse()
	else
		head.CFrame = old.CFrame
	end
	head.Anchored = old.Anchored
	head.CanCollide = false
	head.Color = old.Color
	head.Name = "Head"
	head:SetAttribute("VaelthornFace", faceId)
	head.Parent = model
	old:Destroy()
end

-- W10, previews only: the build's width and depth on the body parts (the server scales the real body through the
-- description). Each part keeps its size and its place against the root at scale 1 in attributes (its attachments
-- their positions). Owner 2026-12-07, the body editor: the height too (the feet stay on the ground: heights grow from
-- the lowest point of the figure) and the head (it grows by itself and stays on the neck), as a description scales
-- them on the server. Owner 2026-12-08: the shape scales (body type, slenderness) blend each part towards the
-- server's shape figures (AvatarBuild.SHAPES: the mannequin at body type 1, slenderness 0 and 1), as Roblox blends
-- the parts between their classic and their shaped sizes.
local REST_ATTACHMENT = "VaelthornAttachAt"
-- ReplicatedStorage folder the server fills with the shape figures ("type", "slender") for the previews.
AvatarBuild.SHAPES = "VaelthornMannequinShapes"

type Shape = { size: Vector3, at: Vector3 }
-- The size and place (against the root) of every part of a shape figure (`mannequin`: of the plain figure).
local function shapeOf(name: string): { [string]: Shape }?
	local folder = if name == "mannequin"
		then ReplicatedStorage
		else ReplicatedStorage:FindFirstChild(AvatarBuild.SHAPES)
	local figure = folder and folder:FindFirstChild(if name == "mannequin" then AvatarBuild.MANNEQUIN else name)
	local root = figure and figure:FindFirstChild("HumanoidRootPart")
	if not figure or not root or not root:IsA("BasePart") then
		return nil
	end
	local out: { [string]: Shape } = {}
	for _, p in figure:GetChildren() do
		if p:IsA("BasePart") and p ~= root then
			out[p.Name] = { size = p.Size, at = root.CFrame:PointToObjectSpace(p.Position) }
		end
	end
	return out
end

-- The parts `scaleBuild` scaled back at their own size and place (R10: before a figure changes its body, so the new
-- parts go on a figure at rest and the ones put away keep no scale).
local function unscale(model: Model)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	for _, p in model:GetChildren() do
		local size, at = p:GetAttribute("VaelthornSize"), p:GetAttribute("VaelthornAt")
		if p:IsA("BasePart") and typeof(size) == "Vector3" and typeof(at) == "CFrame" then
			p.Size = size
			p.CFrame = root.CFrame * at
			p:SetAttribute("VaelthornSize", nil)
			p:SetAttribute("VaelthornAt", nil)
			for _, att in p:GetChildren() do
				local home = att:GetAttribute(REST_ATTACHMENT)
				if att:IsA("Attachment") and typeof(home) == "Vector3" then
					att.Position = home
					att:SetAttribute(REST_ATTACHMENT, nil)
				end
			end
		end
	end
end

local function scaleBuild(model: Model, build: CharacterLook.BodyScales)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	type Rest = { part: BasePart, size: Vector3, at: CFrame, shapedSize: Vector3, shapedAt: Vector3 }
	local typed = if build.bodyType > 0 then shapeOf("type") else nil
	local slender = if build.bodyType > 0 and build.slender > 0 then shapeOf("slender") else nil
	-- R10: the shape figures are the block body: body B's parts take the change from the mannequin, not the block's size
	local plain = if typed and BodyB.worn(model) then shapeOf("mannequin") else nil
	local rests: { Rest } = {}
	local ground = math.huge
	for _, p in model:GetChildren() do
		if p:IsA("BasePart") and p ~= root then
			local size = p:GetAttribute("VaelthornSize")
			local at = p:GetAttribute("VaelthornAt")
			if typeof(size) ~= "Vector3" or typeof(at) ~= "CFrame" then
				size, at = p.Size, root.CFrame:ToObjectSpace(p.CFrame)
				p:SetAttribute("VaelthornSize", size)
				p:SetAttribute("VaelthornAt", at)
			end
			local restSize, restAt = size :: Vector3, at :: CFrame
			local shapedSize, shapedAt = restSize, restAt.Position
			local t = typed and typed[p.Name]
			if t then
				local s = slender and slender[p.Name]
				local targetSize = if s then t.size:Lerp(s.size, build.slender) else t.size
				local targetAt = if s then t.at:Lerp(s.at, build.slender) else t.at
				local block = plain and plain[p.Name]
				if block then
					targetSize = restSize * (targetSize / block.size)
					targetAt = restAt.Position + (targetAt - block.at)
				end
				shapedSize = restSize:Lerp(targetSize, build.bodyType)
				shapedAt = restAt.Position:Lerp(targetAt, build.bodyType)
			end
			local rest: Rest = { part = p, size = restSize, at = restAt, shapedSize = shapedSize, shapedAt = shapedAt }
			table.insert(rests, rest)
			ground = math.min(ground, shapedAt.Y - shapedSize.Y / 2)
		end
	end
	if ground == math.huge then
		return
	end
	local k = Vector3.new(build.width, build.height, build.depth)
	local function placed(pos: Vector3): Vector3
		return Vector3.new(pos.X * k.X, ground + (pos.Y - ground) * k.Y, pos.Z * k.Z)
	end
	for _, rest in rests do
		local p = rest.part
		local shapeK = rest.shapedSize / rest.size
		local partK = shapeK * k
		local position = placed(rest.shapedAt)
		if p.Name == "Head" then
			-- the head scales evenly by itself; its bottom stays on the scaled neck
			partK = shapeK * build.head
			local neck = placed(rest.shapedAt - Vector3.new(0, rest.shapedSize.Y / 2, 0))
			position = neck + Vector3.new(0, rest.shapedSize.Y * build.head / 2, 0)
		end
		p.Size = rest.size * partK
		p.CFrame = root.CFrame * (CFrame.new(position) * rest.at.Rotation)
		-- attachments (hair, hats) move with the part's surface
		for _, att in p:GetChildren() do
			if att:IsA("Attachment") then
				local home = att:GetAttribute(REST_ATTACHMENT)
				if typeof(home) ~= "Vector3" then
					home = att.Position
					att:SetAttribute(REST_ATTACHMENT, home)
				end
				att.Position = (home :: Vector3) * partK
			end
		end
	end
end

-- Owner's models (Data/ClassLooks.assets) ----------------------------------------------------------

local function assetTemplate(key: string): Instance?
	local def = ClassLooks.assets[key]
	if not def then
		return nil
	end
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("ClassLooks")
	return folder and folder:FindFirstChild(def.model)
end

-- Puts the owner's model of `key` on; false when there is none (the procedural garment is drawn instead).
local function placeAsset(ctx: Ctx, key: string, color: Color3): boolean
	local template = assetTemplate(key)
	local def = ClassLooks.assets[key]
	if not template or not def then
		warnOnce(`asset:{key}`, `no model Assets.ClassLooks.{def and def.model or key}: procedural look instead`)
		return false
	end
	local clone = template:Clone()
	if LookBuild.stripScripts(clone) > 0 then
		warnOnce(`scripts:{key}`, `removed scripts from Assets.ClassLooks.{def.model}`)
	end
	local humanoid = ctx.model:FindFirstChildOfClass("Humanoid")
	if clone:IsA("Accessory") then
		clone:SetAttribute(ASSET_ATTRIBUTE, true)
		if not humanoid then
			clone:Destroy()
			return false
		end
		local ok = pcall(function()
			humanoid:AddAccessory(clone)
		end)
		if not ok then
			clone:Destroy()
			return false
		end
		return true
	end
	local to = ctx.part(def.attach or "UpperTorso")
	if not to then
		clone:Destroy()
		return false
	end
	local offset = def.offset or { 0, 0, 0 }
	local placed = CFrame.new(offset[1] or 0, offset[2] or 0, offset[3] or 0)
	if clone:IsA("Model") then
		if def.scale then
			clone:ScaleTo(def.scale)
		end
		clone:PivotTo(to.CFrame * placed)
	elseif clone:IsA("BasePart") then
		clone.CFrame = to.CFrame * placed
	end
	for _, item in (if clone:IsA("BasePart") then { clone } else clone:GetDescendants()) :: { Instance } do
		if item:IsA("BasePart") then
			item.Anchored = false
			item.CanCollide = false
			item.CanQuery = false
			item.CanTouch = false
			item.Massless = true
			local w = Instance.new("WeldConstraint")
			w.Part0 = to
			w.Part1 = item
			w.Parent = item
			if item:GetAttribute("Tint") == true then
				item.Color = color -- an owner's part marked Tint takes the garment's colour
			end
		end
	end
	clone.Parent = ctx.folder
	return true
end

-- Blender class kits (owner 2026-12-07, Data/ClassKits) ------------------------------------------------------------

local function kitTemplate(kit: string): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild("ClassLooks")
	return folder and folder:FindFirstChild(kit)
end

-- Whether the model of `kit` is in the place (ReplicatedStorage.Assets.ClassLooks.<kit>) with its three markers, so
-- placeKit wears it (owner 2026-12-07, NPC kits: the description drops the hair under a head kit only then).
function AvatarBuild.hasKit(kit: string): boolean
	local template = kitTemplate(kit)
	return template ~= nil and MarkerFrame.has(template, ClassKits.MARKERS)
end

local function vec(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

-- Half the extent of a box (`size`, turned by `turn`) along the X, Y and Z axes of its part.
local function halfExtent(turn: CFrame, size: Vector3): Vector3
	local x, y, z = turn.XVector * size.X, turn.YVector * size.Y, turn.ZVector * size.Z
	return Vector3.new(
		math.abs(x.X) + math.abs(y.X) + math.abs(z.X),
		math.abs(x.Y) + math.abs(y.Y) + math.abs(z.Y),
		math.abs(x.Z) + math.abs(y.Z) + math.abs(z.Z)
	) / 2
end

-- Studio review 2026-12-09 (collars up to the mouth, pieces hanging off what they belong to): a piece worn lower,
-- shorter or moved from where it was modelled (Data/ClassKits.FIT), on the standard body: `offset` its place on its
-- part, `size` its size, `turn` its rotation in the kit.
local function fitPiece(offset: CFrame, size: Vector3, turn: CFrame, fit: ClassKits.Fit): (CFrame, Vector3)
	local squash = fit.squash
	if squash then
		-- the piece's own axis that stands most upright keeps `squash` of its length, the bottom where it was
		local ups = { math.abs(turn.XVector.Y), math.abs(turn.YVector.Y), math.abs(turn.ZVector.Y) }
		local k = if ups[1] >= ups[2] and ups[1] >= ups[3] then 1 elseif ups[2] >= ups[3] then 2 else 3
		local before = halfExtent(turn, size).Y
		size = Vector3.new(
			if k == 1 then size.X * squash else size.X,
			if k == 2 then size.Y * squash else size.Y,
			if k == 3 then size.Z * squash else size.Z
		)
		offset = offset - Vector3.new(0, before - halfExtent(turn, size).Y, 0)
	end
	local depth = fit.depth
	if depth then
		-- the piece's own axis that lies most front to back keeps `depth` of its length, the end nearer the body
		local fronts = { math.abs(turn.XVector.Z), math.abs(turn.YVector.Z), math.abs(turn.ZVector.Z) }
		local k = if fronts[1] >= fronts[2] and fronts[1] >= fronts[3] then 1 elseif fronts[2] >= fronts[3] then 2 else 3
		local before = halfExtent(turn, size).Z
		size = Vector3.new(
			if k == 1 then size.X * depth else size.X,
			if k == 2 then size.Y * depth else size.Y,
			if k == 3 then size.Z * depth else size.Z
		)
		local shrink = before - halfExtent(turn, size).Z
		offset = offset + Vector3.new(0, 0, if offset.Position.Z > 0 then -shrink else shrink)
	end
	if fit.drop then
		offset = offset - Vector3.new(0, fit.drop, 0)
	end
	local nudge = fit.nudge
	if nudge then
		offset = offset + Vector3.new(nudge[1] or 0, nudge[2] or 0, nudge[3] or 0)
	end
	return offset, size
end

-- Studio review 2026-12-09 (a big body: the fur collar up to the eyes): a chest piece in front of the neck keeps its
-- height over the shoulders as the head grows (Logic/ClassKit.neckDrop). `seat` is the piece's place on the live part,
-- `restTop` its top over the part's centre as modelled.
local function clearNeck(
	seat: CFrame,
	size: Vector3,
	restTop: number,
	rest: { size: { number } },
	to: BasePart,
	head: BasePart?
): CFrame
	local half = halfExtent(seat.Rotation, size)
	local at = seat.Position
	local headGrow = if head then head.Size.Y / ClassKits.REST.Head.size[2] else 1
	local drop = ClassKit.neckDrop(
		{ x = at.X, y = at.Y, z = at.Z, hx = half.X, hy = half.Y, hz = half.Z },
		restTop,
		rest.size[2] / 2,
		to.Size.Y / 2,
		headGrow
	)
	return if drop > 0 then seat - Vector3.new(0, drop, 0) else seat
end

-- Studio round 8 (2026-12-09): how far the kit's pieces on a leg reach round it (a robe's tube), as the leg's attributes
-- ClothSway.REACH_TOP / REACH_BOTTOM at its top and bottom end (ClassKit.legReach), so the hanging panels ride out over
-- the tube instead of through it (Controllers/ClothController). 2026-12-12: a Vector3 (across, in front, behind). Cleared
-- with the look (clearProcedural).
local function raiseReach(to: BasePart, name: string, reach: ClassKit.Reach?)
	if not reach then
		return
	end
	local old = to:GetAttribute(name)
	local x, front, back = reach.x, reach.z, reach.back
	if typeof(old) == "Vector3" then
		x, front, back = math.max(x, old.X), math.max(front, old.Y), math.max(back, old.Z)
	end
	to:SetAttribute(name, Vector3.new(x, front, back))
end

local function noteReach(to: BasePart, seat: CFrame, size: Vector3)
	local half = halfExtent(seat.Rotation, size)
	local c = seat.Position
	local box = { x = c.X, y = c.Y, z = c.Z, hx = half.X, hy = half.Y, hz = half.Z }
	local top, bottom = ClassKit.legReach(box, to.Size.Y / 2)
	raiseReach(to, ClothSway.REACH_TOP, top)
	raiseReach(to, ClothSway.REACH_BOTTOM, bottom)
	local past = ClassKit.legPast(box, to.Size.Y / 2)
	local old = to:GetAttribute(ClothSway.REACH_PAST)
	if past > 0 and (type(old) ~= "number" or past > old) then
		to:SetAttribute(ClothSway.REACH_PAST, past)
	end
end

-- One mesh of a kit model (`kit` lists it in Data/ClassKitPieces) welded to its part of `ctx.model`: the markers give
-- the model's frame and scale (whatever the import did), the piece keeps its offset from where its part stood in
-- Blender and grows with the part. False (the mesh destroyed) when it is not worn: a marker, a mesh without a listed
-- part, a cloth a layered piece wears instead.
local function wearKitPiece(
	ctx: Ctx,
	kit: string,
	item: BasePart,
	frame: CFrame,
	scale: number,
	colors: { [string]: string },
	layered: { string }?
): boolean
	local piece = ClassKit.piece(kit, item.Name)
	-- 2026-12-09: a segment of a panel cut at its folds (ClassKit.foldOf) swings, fits and takes colour as its piece
	local base, segment = ClassKit.foldOf(MarkerFrame.baseName(item.Name))
	local swing = ClassKits.SWAY[base]
	local rest = piece and ClassKits.REST[piece.attach]
	local to = piece and ctx.part(piece.attach)
	if not piece or not rest or not to then
		item:Destroy() -- a marker, or a mesh without a listed part
		return false
	end
	if layered and LayeredLook.covers(layered, base) then
		item:Destroy() -- owner 2026-12-07: a layered robe or cape wears this cloth instead
		return false
	end
	-- the piece in the kit's frame (studs), then relative to where its part stood
	local local0 = frame:ToObjectSpace(item.CFrame)
	local lift = if piece.attach == "Head" then ClassKits.HAT_LIFT[kit] or 0 else 0
	local offset = CFrame.new(local0.Position * scale - vec(rest.at) + Vector3.new(0, lift, 0)) * local0.Rotation
	local grow = to.Size / vec(rest.size)
	-- owner 2026-12-07 (body editor): a turned piece grows along its own axes as much as the part does along them
	local turn = local0.Rotation
	local along =
		Vector3.new((turn.XVector * grow).Magnitude, (turn.YVector * grow).Magnitude, (turn.ZVector * grow).Magnitude)
	local restSize = item.Size * scale
	local fit = ClassKits.FIT[base]
	if fit then
		offset, restSize = fitPiece(offset, restSize, turn, fit)
	end
	local restTop = offset.Position.Y + halfExtent(turn, restSize).Y
	item.Size = restSize * along
	item.Anchored = false
	item.CanCollide = false
	item.CanQuery = false
	item.CanTouch = false
	item.Massless = true
	item.CastShadow = true
	local roleName = ClassKits.RECOLOR[base] or piece.role
	local role = ClassKits.ROLES[roleName]
	item.Color = Color3.fromHex(colors[roleName] or "#808080")
	if role then
		local ok, material = pcall(function()
			return (Enum.Material :: any)[role.material]
		end)
		item.Material = if ok and material then material else Enum.Material.SmoothPlastic
	end
	if item:IsA("MeshPart") then
		item.TextureID = ""
	end
	for _, child in item:GetChildren() do
		if child:IsA("SurfaceAppearance") or child:IsA("Decal") or child:IsA("Texture") then
			child:Destroy()
		end
	end
	if string.find(item.Name, "cape", 1, true) then
		item.Name = OUTFIT_CAPE -- one name for every cape
	end
	item.Parent = ctx.folder
	local seat = CFrame.new(offset.Position * grow) * offset.Rotation
	if piece.attach == "UpperTorso" then
		seat = clearNeck(seat, item.Size, restTop, rest, to, ctx.head)
	end
	if swing then
		-- owner 2026-12-07: a hanging piece swings around its hinge (Controllers/ClothController moves C0)
		item.CFrame = to.CFrame * seat
		local joint = Instance.new("Weld")
		joint.Name = "ClothSway"
		joint.Part0 = to
		joint.Part1 = item
		joint.C0 = seat
		local hinge = (vec(swing.hinge) - vec(rest.at)) * grow
		joint:SetAttribute("Hinge", hinge)
		joint:SetAttribute("Side", swing.side)
		joint:SetAttribute("Amp", swing.amp)
		-- 2026-12-09: segment k >= 1 of a panel cut at its folds hangs from its fold (Logic/ClothSway.chain); its
		-- extent is measured from there
		local pivot = hinge
		local fold = piece.fold
		if segment and segment > 0 and fold then
			pivot = (Vector3.new(swing.hinge[1], fold[1], fold[2]) - vec(rest.at)) * grow
			joint:SetAttribute("Segment", segment)
			joint:SetAttribute("Fold", pivot)
		end
		-- owner 2026-12-08 ("stroje się bugują"): the piece's extent around its hinge, in the part's frame, so the
		-- legs never pass through it (Logic/ClothSway.bound): how far it hangs, its face towards the body, its width
		local half = item.Size / 2
		local low, near, x0, x1 = math.huge, nil :: number?, math.huge, -math.huge
		for _, sx in { -1, 1 } do
			for _, sy in { -1, 1 } do
				for _, sz in { -1, 1 } do
					local p = seat:PointToWorldSpace(Vector3.new(sx * half.X, sy * half.Y, sz * half.Z))
					low = math.min(low, p.Y)
					x0, x1 = math.min(x0, p.X), math.max(x1, p.X)
					local n = near
					near = if n == nil then p.Z elseif swing.side == "front" then math.max(n, p.Z) else math.min(n, p.Z)
				end
			end
		end
		-- 2026-12-12: a top segment lying forward over the shoulders gives its face below the hinge (ClassKits.Sway face)
		if swing.face and (segment == nil or segment == 0) then
			near = (swing.face - rest.at[3]) * grow.Z
		end
		joint:SetAttribute("Hem", math.max(0, pivot.Y - low))
		joint:SetAttribute("Inner", (near :: number) - pivot.Z)
		joint:SetAttribute("Span", Vector2.new(x0, x1))
		joint.Parent = item
		CollectionService:AddTag(joint, CLOTH_TAG)
	else
		weld(item, to, seat)
		local cap = ClassKits.CAP[base]
		if cap then
			local dome = Instance.new("Part")
			dome.Name = "HatCap"
			dome.Size = item.Size * vec(cap.size)
			dome.Color = item.Color
			dome.Material = item.Material
			dome.Anchored = false
			dome.CanCollide = false
			dome.CanQuery = false
			dome.CanTouch = false
			dome.Massless = true
			dome.CastShadow = false
			local shape = Instance.new("SpecialMesh")
			shape.MeshType = Enum.MeshType.Sphere
			shape.Parent = dome
			dome.Parent = ctx.folder
			weld(dome, to, seat * CFrame.new(0, item.Size.Y * cap.up, 0))
		end
		if string.find(piece.attach, "Leg", 1, true) then
			noteReach(to, seat, item.Size)
		end
	end
	return true
end

-- The pieces of the shared parts model by group (the name before the first "-"), kept while the model is (a place's
-- import does not change while it runs).
local partsIndex: { [Instance]: { [string]: { BasePart } } } = setmetatable({}, { __mode = "k" }) :: any

local function groupsOf(parts: Instance): { [string]: { BasePart } }
	local index = partsIndex[parts]
	if index then
		return index
	end
	local found: { [string]: { BasePart } } = {}
	for _, item in parts:GetDescendants() do
		if item:IsA("BasePart") then
			local group = string.match(MarkerFrame.baseName(item.Name), "^(.-)%-")
			if group then
				local list = found[group]
				if not list then
					list = {}
					found[group] = list
				end
				table.insert(list, item)
			end
		end
	end
	partsIndex[parts] = found
	return found
end

-- The shared parts `kit` wears instead of some of its own pieces: the groups of its patch (Data/ClassKits.PATCH, all or
-- none) and, 2026-12-09, the segments of its panels cut at their folds (ClassKit.foldGroup) in place of the whole
-- panels. The parts model, its frame and scale, the groups to wear and the kit's own pieces they replace; no model when
-- there is nothing to wear (the place lacks the parts model, its markers or a listed group).
local function kitPatch(kit: string): (Instance?, CFrame?, number, { [string]: boolean }, { [string]: boolean })
	local wanted: { [string]: boolean } = {}
	local hidden: { [string]: boolean } = {}
	local parts = kitTemplate(ClassKits.PARTS)
	if not parts then
		return nil, nil, 1, wanted, hidden
	end
	local frame, scale = MarkerFrame.read(parts, ClassKits.MARKERS)
	if not frame then
		return nil, nil, 1, wanted, hidden
	end
	local index = groupsOf(parts)
	local patch = ClassKits.PATCH[kit]
	if patch then
		local all = true
		for _, group in patch.add do
			if not index[group] then
				all = false
				break
			end
		end
		if all then
			for _, group in patch.add do
				wanted[group] = true
			end
			for _, name in patch.hide do
				hidden[name] = true
			end
		end
	end
	local folds = ClassKit.foldGroup(kit)
	local segments = index[folds]
	if segments then
		wanted[folds] = true
		for _, item in segments do
			hidden[(ClassKit.foldOf(MarkerFrame.baseName(item.Name)))] = true
		end
	end
	if next(wanted) == nil then
		return nil, nil, 1, wanted, hidden
	end
	return parts, frame, scale or 1, wanted, hidden
end

-- Welds every mesh of the kit to its part of `ctx.model` (wearKitPiece), the shared parts of its patch instead of the
-- pieces they replace. False when the model or its markers are missing (the procedural garments are drawn instead).
local function placeKit(ctx: Ctx, kit: string, colors: { [string]: string }, layered: { string }?): boolean
	local template = kitTemplate(kit)
	if not template then
		return false
	end
	local frame, scale = MarkerFrame.read(template, ClassKits.MARKERS)
	if not frame then
		warnOnce(`kit:{kit}`, `Assets.ClassLooks.{kit} has no __ref / __up / __fwd markers: procedural look instead`)
		return false
	end
	local parts, partsFrame, partsScale, wanted, hidden = kitPatch(kit)
	local clone = template:Clone()
	LookBuild.stripScripts(clone)
	local placed = 0
	for _, item in clone:GetDescendants() do
		if item:IsA("BasePart") then
			if hidden[MarkerFrame.baseName(item.Name)] then
				item:Destroy()
			elseif wearKitPiece(ctx, kit, item, frame, scale, colors, layered) then
				placed += 1
			end
		end
	end
	clone:Destroy()
	if parts and partsFrame then
		-- only the wanted pieces are copied (the parts model holds every kit's: 277 pieces)
		local index = groupsOf(parts)
		for group in wanted do
			local sources = index[group]
			if not sources then
				continue
			end
			for _, source in sources do
				local item = source:Clone()
				LookBuild.stripScripts(item)
				if wearKitPiece(ctx, ClassKits.PARTS, item, partsFrame, partsScale, colors, layered) then
					placed += 1
				end
			end
		end
	end
	return placed > 0
end

-- Owner 2026-12-11: a layer of a layered look (Data/LayeredLooks) in the place: ReplicatedStorage.Assets.Layered.<asset>,
-- an Accessory whose Handle carries a WrapLayer.
local function layeredTemplate(asset: string): Accessory?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild(LayeredLooks.FOLDER)
	local template = folder and folder:FindFirstChild(asset)
	local handle = template and template:FindFirstChild("Handle")
	if template and template:IsA("Accessory") and handle and handle:FindFirstChildOfClass("WrapLayer") then
		return template
	end
	return nil
end

-- Wears the layered looks over the body, layer on layer (Logic/LayeredLook.layers): each handle in the colour and
-- the material of its kit role, its WrapLayer in its order and skinned by its own weights (modelled in Blender: a robe's
-- skirt shares both legs, so it does not tear between them as the body's own skinning would make it).
local function placeLayered(ctx: Ctx, worn: { string }, colors: { [string]: string })
	for _, layer in LayeredLook.layers(worn) do
		local template = layeredTemplate(layer.asset)
		if template then
			local clone = template:Clone()
			LookBuild.stripScripts(clone)
			local handle = clone:FindFirstChild("Handle")
			if handle and handle:IsA("BasePart") then
				handle.Color = Color3.fromHex(colors[layer.role] or "#808080")
				local role = ClassKits.ROLES[layer.role]
				local material = role and (Enum.Material :: any)[role.material]
				if material then
					handle.Material = material
				end
				local wrap = handle:FindFirstChildOfClass("WrapLayer")
				if wrap then
					wrap.Order = layer.order
					pcall(function()
						(wrap :: any).AutoSkin = Enum.WrapLayerAutoSkin.Disabled
					end)
				end
			end
			wear(ctx, clone)
		end
	end
end

-- Owner 2026-12-16 (postac R02): a piece of a B outfit's kit by its exact name (Import 3D may wrap a piece in a Model
-- named after it, "<name>_Node").
local function kitPiece(kit: Instance, name: string): BasePart?
	for _, item in kit:GetDescendants() do
		if item:IsA("BasePart") then
			if MarkerFrame.baseName(item.Name) == name then
				return item
			end
			local parent = item.Parent
			if parent and parent ~= kit and parent:IsA("Model") then
				local node = string.gsub(MarkerFrame.baseName(parent.Name), "_Node$", "")
				if node == name then
					return item
				end
			end
		end
	end
	return nil
end

-- Postac R03 (2026-12-16): a rigid piece of a body B outfit on a bone of its own (a lantern, a scarf's end) swings round
-- its hinge (part-local, grown with the part) like a kit's cape: a tagged Weld whose C0 Controllers/ClothController
-- turns (Amp of Config.Cloth's pitch, at most Most radians either way). Its glow swings with it (the same hinge).
local function swingWeld(item: BasePart, to: BasePart, seat: CFrame, swing: OutfitsB.Swing, grow: Vector3)
	item.CFrame = to.CFrame * seat
	local joint = Instance.new("Weld")
	joint.Name = "ClothSway"
	joint.Part0 = to
	joint.Part1 = item
	joint.C0 = seat
	joint:SetAttribute("Hinge", vec(swing.hinge) * grow)
	joint:SetAttribute("Side", "back")
	joint:SetAttribute("Amp", swing.amp)
	if swing.most then
		joint:SetAttribute("Most", swing.most)
	end
	joint.Parent = item
	CollectionService:AddTag(joint, CLOTH_TAG)
end

-- Whether the character wears a quiver from its equipment: it replaces the one a look draws or an outfit has.
local function hasQuiver(model: Model): boolean
	for _, child in model:GetDescendants() do
		if child.Name == "VaelthornOffhand" and child:GetAttribute("WeaponType") == "quiver" then
			return true
		end
	end
	return false
end

-- Owner 2026-12-16: an outfit made on body B (Data/OutfitsB, tools/postac/roblox_b.py), the body already on. In the
-- game its layered layers (their own textures, one WrapLayer order after another from LayeredLooks.ORDER) and the
-- kit's rigid pieces; on a preview or a rigid figure (no layered clothing fits there) every piece of the kit, the
-- layers cut by body part. Each piece is welded where it stood on body B at rest, grown with its part (the sliders).
-- The lit gem: a Neon ball with a PointLight (R04: Neon only when the glow has no light). `tint`: the dye on the main
-- cloth (R11, BodyB.dye), the same on the layers and the pieces. On the woman's body: her cut of it, when there is one.
local function placeOutfitB(ctx: Ctx, id: string, standIns: boolean, tint: string?, bareHead: boolean?)
	local def = OutfitsB.outfits[id]
	local womanKit = if BodyB.wornModel(ctx.model) == BodyB.WOMAN then BodyB.womanKit(id) else nil
	local kit = womanKit or BodyB.kit(id)
	if not def or not kit then
		return
	end
	local cut: OutfitsK.Outfit = (if womanKit then OutfitsK.of(id) else nil) or def
	local parts = if womanKit then BodyK.parts else OutfitsB.parts
	local function named(name: string): string
		return if womanKit then BodyB.womanName(name) else name
	end
	local quiver = hasQuiver(ctx.model)
	if not standIns then
		for k, asset in def.layers do
			local template = if quiver and LookBuild.isQuiver(asset) then nil else BodyB.layer(named(asset))
			if template then
				local clone = template:Clone()
				LookBuild.stripScripts(clone)
				local handle = clone:FindFirstChild("Handle")
				local wrap = handle and handle:FindFirstChildOfClass("WrapLayer")
				if wrap then
					wrap.Order = LayeredLooks.ORDER + k - 1
					pcall(function()
						(wrap :: any).AutoSkin = Enum.WrapLayerAutoSkin.Disabled
					end)
				end
				if tint then
					BodyB.dye(id, clone, tint)
				end
				wear(ctx, clone)
			end
		end
	end
	type Source = { kit: Instance, frame: CFrame, scale: number, rests: { [string]: OutfitsB.Part } }
	-- a kit with its markers read, its pieces standing where they stood on the body `rests` measures
	local function sourceOf(from: Instance, rests: { [string]: OutfitsB.Part }): Source?
		local frame, scale = MarkerFrame.read(from, ClassKits.MARKERS)
		if not frame then
			warnOnce(
				`kitb:{from.Name}`,
				`Assets.BodyB.{from.Name} has no __ref / __up / __fwd markers: no rigid pieces`
			)
			return nil
		end
		return { kit = from, frame = frame, scale = scale, rests = rests }
	end
	local function place(from: Source, name: string, partName: string, color: string?, swing: OutfitsB.Swing?)
		local frame, scale = from.frame, from.scale
		local to = ctx.part(partName)
		local rest = from.rests[partName]
		local source = if to and rest then kitPiece(from.kit, name) else nil
		if not source or not to or not rest then
			return
		end
		local item = source:Clone()
		LookBuild.stripScripts(item)
		if color then
			BodyB.dye(id, item, color)
		end
		for _, child in item:GetChildren() do
			if child:IsA("JointInstance") or child:IsA("Constraint") then
				child:Destroy()
			end
		end
		local local0 = frame:ToObjectSpace(source.CFrame)
		local offset = CFrame.new(vec(rest.at)):Inverse() * (CFrame.new(local0.Position * scale) * local0.Rotation)
		local grow = to.Size / vec(rest.size)
		item.Size = item.Size * scale * grow
		item.Anchored = false
		item.CanCollide = false
		item.CanQuery = false
		item.CanTouch = false
		item.Massless = true
		item:SetAttribute(AvatarBuild.PIECE_ATTRIBUTE, name)
		item.Parent = ctx.folder
		local seat = CFrame.new(offset.Position * grow) * offset.Rotation
		if swing then
			swingWeld(item, to, seat, swing, grow)
		else
			weld(item, to, seat)
		end
	end
	local own = sourceOf(kit, parts)
	for name, partName in def.pieces do
		if (bareHead and partName == "Head") or (quiver and LookBuild.isQuiver(name)) then
			continue
		end
		if own and (standIns or def.rigid[name]) then
			place(own, named(name), partName, tint, cut.swing and cut.swing[name])
		end
	end
	-- a reward outfit's own piece: made on the man's body, in its own maps under any dye
	local ornament, ornamentKit = def.ornament, BodyB.ornamentKit(id)
	local extra = if ornamentKit then sourceOf(ornamentKit, OutfitsB.parts) else nil
	if ornament and extra then
		place(extra, ornament.piece, ornament.part, nil, nil)
	end
	local glows: { OutfitsB.Glow } = table.clone(cut.glows or {})
	if cut.glow then
		table.insert(glows, cut.glow)
	end
	for _, glow in glows do
		if bareHead and glow.part == "Head" then
			continue
		end
		local to = ctx.part(glow.part)
		local rest = parts[glow.part]
		if not to or not rest then
			continue
		end
		local grow = to.Size / vec(rest.size)
		local seat = CFrame.new(vec(glow.at) * grow)
		local ball = piece(
			ctx,
			to,
			Vector3.one * glow.size,
			seat,
			Color3.fromHex(glow.color),
			Enum.Material.Neon,
			Enum.PartType.Ball
		)
		if ball then
			ball.Name = "OutfitGlow"
			ball.Transparency = 0.35
			-- postac R04: a glow without `light` is Neon only (the Ashen Archmage's embers)
			if glow.light then
				local light = Instance.new("PointLight")
				light.Color = Color3.fromHex(glow.light)
				light.Range = glow.range or 0
				light.Brightness = glow.brightness or 0
				light.Shadows = false
				WornLight.mark(light, "outfit")
				light.Parent = ball
			end
			local swing = glow.swing
			if swing then
				for _, child in ball:GetChildren() do
					if child:IsA("WeldConstraint") then
						child:Destroy()
					end
				end
				swingWeld(ball, to, seat, swing, grow)
			end
		end
	end
end

-- The Roblox hairstyle of the look (Data/BodyLooks.hairs, loaded by the server), tinted with the hair colour; false
-- when there is none (the procedural hairstyle is drawn instead). A hairstyle modelled only in the face kit wears its
-- stand-in (Data/BodyLooks.hairStandIn) when the kit could not place it.
local function placeHair(ctx: Ctx, hairId: string, hex: string, preview: boolean?): boolean
	local id = if BodyLooks.hairs[hairId] then hairId else BodyLooks.hairStandIn[hairId] or hairId
	local def = BodyLooks.hairs[id]
	local template = lookPart(`hair_{id}`)
	if not def or not template or not template:IsA("Accessory") then
		return false
	end
	local clone = template:Clone()
	LookBuild.stripScripts(clone)
	AvatarBuild.hairShell(clone) -- already there on a hair the server loaded; nothing when the mesh size is unknown
	tint(clone, hex, def.light, def.tone)
	return wear(ctx, clone, if preview then "hair" else nil)
end

-- Apply / clear -------------------------------------------------------------------------------------

-- Removes everything applyProcedural added: colours (VaelthornColor), parked clothing and face decal, the parts folder
-- and the owner's accessories; the Head hidden under a sculpted one is seen again.
function AvatarBuild.clearProcedural(model: Model)
	local folder = model:FindFirstChild(FOLDER)
	if folder then
		for _, item in folder:GetChildren() do
			if item:IsA("ObjectValue") and item.Value then
				item.Value:Destroy() -- W10: the face paint decal on the head
			end
		end
		folder:Destroy()
	end
	for _, child in model:GetChildren() do
		if child:GetAttribute(ASSET_ATTRIBUTE) == true then
			child:Destroy()
		elseif child:IsA("BasePart") then
			local original = child:GetAttribute(COLOR_ATTRIBUTE)
			if typeof(original) == "Color3" then
				child.Color = original
				child:SetAttribute(COLOR_ATTRIBUTE, nil)
			end
			local alpha = child:GetAttribute(ALPHA_ATTRIBUTE)
			if type(alpha) == "number" then
				child.Transparency = alpha
				child:SetAttribute(ALPHA_ATTRIBUTE, nil)
			end
			if
				child:GetAttribute(ClothSway.REACH_TOP) ~= nil
				or child:GetAttribute(ClothSway.REACH_BOTTOM) ~= nil
				or child:GetAttribute(ClothSway.REACH_PAST) ~= nil
			then
				child:SetAttribute(ClothSway.REACH_TOP, nil)
				child:SetAttribute(ClothSway.REACH_BOTTOM, nil)
				child:SetAttribute(ClothSway.REACH_PAST, nil)
			end
		end
	end
	local hidden = model:FindFirstChild(HIDDEN)
	if hidden then
		local head = model:FindFirstChild("Head")
		for _, item in hidden:GetChildren() do
			item.Parent = if item:IsA("Decal") and head then head else model
		end
		hidden:Destroy()
	end
end

-- Draws the look `spec` (Logic/CharacterLook.resolve) on `model`: body colours, the procedural garments (or the
-- owner's models), the hairstyle and the face. Catalog pieces come from the description (server), so a preview shows
-- the procedural garment for them and for the garments they cover (`hidden`).
-- `rigid` (owner 2026-12-13, "another outfit on the statues' chest", the same in the wardrobe): the layered looks'
-- rigid stand-ins instead of the layers, for a figure no layered clothing fits on: a ViewportFrame never fits one
-- (the raw layers stood off the body in their rest pose) and neither does a statue without its Humanoid.
-- `bareHead` (2026-12-24, the look windows): a body B outfit without what it wears on the head, all of the hair seen.
function AvatarBuild.applyProcedural(
	model: Model,
	spec: CharacterLook.LookSpec,
	preview: boolean?,
	rigid: boolean?,
	bareHead: boolean?
): boolean
	AvatarBuild.clearProcedural(model)
	local blocky = BodyLooks.current().blocky -- Studio test 2026-11-01: a block head keeps its decal face
	-- owner 2026-12-16 (postac R02): an outfit made on body B wears body B once the body and the outfit are in the
	-- place; any other look the block body (Util/BodyB). True when the body changed (a live character's HipHeight too)
	local outfitB = outfitBOf(spec)
	if preview == true and BodyB.wornModel(model) ~= (if outfitB then BodyB.modelFor(spec.sex) else nil) then
		unscale(model)
	end
	local bodyChanged = if outfitB then BodyB.wear(model, spec.sex) else BodyB.remove(model)
	if outfitB and not BodyB.worn(model) then
		outfitB = nil -- Roblox refused the parts: the kit as before
	end
	model:SetAttribute(AvatarBuild.OUTFIT_ATTRIBUTE, outfitB)
	if preview == true and spec.mode == "class" then
		if spec.face and not blocky then
			swapHead(model, spec.face.id)
		end
		scaleBuild(model, spec.build)
	end
	local folder = Instance.new("Folder")
	folder.Name = FOLDER
	folder.Parent = model
	local parts: { [string]: BasePart } = {}
	for _, child in model:GetChildren() do
		if child:IsA("BasePart") then
			parts[child.Name] = child
		end
	end
	local function part(name: string): BasePart?
		return parts[name]
	end
	-- (a) body colours
	for name, p in parts do
		-- body B wears its base clothes in its texture; the rest of it is skin (the part's colour shows through)
		local hex = if outfitB and p:GetAttribute(BodyB.ATTRIBUTE) == true
			then spec.skin
			else spec.body[name] or spec.body[R6_PART[name] or ""]
		if hex then
			p:SetAttribute(COLOR_ATTRIBUTE, p.Color)
			p.Color = Color3.fromHex(hex)
		end
	end
	-- (b) clothing textures would cover the colours: parked while the look paints the body (restored on clear)
	local painted = next(spec.body) ~= nil
	if spec.mode == "class" or painted then
		for _, child in model:GetChildren() do
			local hideShirt = child:IsA("Shirt") and (spec.shirt == 0 or outfitB ~= nil)
			local hidePants = child:IsA("Pants") and (spec.pants == 0 or outfitB ~= nil)
			if hideShirt or hidePants or child:IsA("ShirtGraphic") then
				park(model, child)
			end
		end
	end
	-- owner 2026-11-01: a preview wears the classic clothes the server published (AvatarBuild.CLOTHES), and no stand-ins
	-- from parts for its catalog pieces (the mantle in the wrong colour over the robe)
	-- (R10: not on body B: its own texture and stand-ins, the hair from the look parts)
	local clothed = false
	if preview == true and not outfitB then
		local clothes = ReplicatedStorage:FindFirstChild(AvatarBuild.CLOTHES)
		for _, item in { `s{spec.shirt}`, `p{spec.pants}` } do
			local template = clothes and clothes:FindFirstChild(item)
			if template then
				local worn = template:Clone()
				worn:SetAttribute(ASSET_ATTRIBUTE, true)
				worn.Parent = model
				clothed = true
			end
		end
	end
	local ctx: Ctx = {
		model = model,
		folder = folder,
		color = Color3.new(1, 1, 1),
		head = part("Head"),
		torso = part("UpperTorso") or part("Torso"),
		lower = part("LowerTorso") or part("Torso"),
		part = part,
	}
	-- owner 2026-12-07: the outfit's Blender kit replaces its garments and their catalog pieces
	-- owner 2026-12-11: a base kit's layered look (Data/LayeredLooks) covers its rigid cloth pieces (never in a preview
	-- nor on a rigid figure)
	local layered = LayeredLook.worn(spec.kit, preview == true or rigid == true, function(asset: string): boolean
		return layeredTemplate(asset) ~= nil
	end)
	local kitWorn = outfitB == nil
		and spec.kit ~= nil
		and spec.kitColors ~= nil
		and placeKit(ctx, spec.kit, spec.kitColors, layered)
	if kitWorn and spec.kitColors and #layered > 0 then
		placeLayered(ctx, layered, spec.kitColors)
	end
	if outfitB then
		placeOutfitB(ctx, outfitB, preview == true or rigid == true, spec.bodyBTint, bareHead)
		kitWorn = true -- (the garments, shoes and catalog pieces it replaces stay off, as under a kit)
	end
	-- 2026-12-23 (head B): the hair under the headwear: a hairstyle cut at the hat's edge shows its lower part, the old
	-- ones (no cut) hide under any
	local hairMode: HeadB.HairMode = if outfitB and bareHead
		then "all"
		elseif outfitB then HeadPieces.hairMode(outfitB)
		elseif kitWorn and ClassKit.coversHair(spec.kit) then "none"
		else "all"
	local hatted = hairMode ~= "all"
	-- postac R14: a hairstyle this outfit has no room for hides or is drawn as another one (Data/HeadB.OUTFIT_STYLES);
	-- with the bare head of the look windows the chosen one is seen
	local lookHair = spec.hair
	if outfitB and not bareHead and lookHair then
		local def = ClassLooks.hairById[HeadPieces.wornHair(outfitB, lookHair.id) or ""]
		if not def then
			lookHair = nil
		elseif def.id ~= lookHair.id then
			local swapped = table.clone(lookHair)
			swapped.id, swapped.style, swapped.asset = def.id, def.style, def.asset
			lookHair = swapped
		end
	end
	local sculpted = sculptedFace(ctx, spec)
	-- owner 2026-11-01: and the look's catalog pieces (cape, pauldrons, hood), so a preview is the character in the game
	if clothed then
		local clothes = ReplicatedStorage:FindFirstChild(AvatarBuild.CLOTHES)
		for _, item in spec.accessories do
			local template = clothes and clothes:FindFirstChild(`a{item.id}`)
			local covered = (kitWorn and spec.kitDrop ~= nil and spec.kitDrop[item.id] == true)
				or (hatted and item.type == "Hair")
			if template and template:IsA("Accessory") and not covered then
				local worn = template:Clone()
				worn:SetAttribute(ASSET_ATTRIBUTE, true)
				wear(ctx, worn)
			end
		end
	end
	-- (c, d) garments; the quiver from the equipment replaces the procedural one
	local quiver = hasQuiver(model)
	local garments: { CharacterLook.GarmentSpec } = if kitWorn then {} else spec.garments
	for _, item in garments do
		local draw = DRAW[item.g]
		local worn = item.catalog == 0 and item.hidden ~= true
		local stand = preview == true and not clothed
		if (worn or stand) and draw and not (quiver and QUIVER_GARMENTS[item.g]) then
			ctx.color = Color3.fromHex(item.color)
			if not (item.asset and placeAsset(ctx, item.asset, ctx.color)) then
				draw(ctx)
			end
		end
	end
	-- owner 2026-10-21: no bare feet; a look without boots (or catalog shoes) wears plain shoes a shade darker than
	-- its feet
	local foot = part("LeftFoot")
	if spec.shoes and foot and not kitWorn then
		ctx.color = foot.Color:Lerp(Color3.new(), 0.45)
		shoes(ctx)
	end
	-- (f) hairstyle (owner 2026-12-07: not under a kit's hat or hood, ClassKit.coversHair); on the block head the face
	-- kit's own (owner 2026-12-08 night), else the Roblox hair; on a sculpted head the hair made on it (Data/HeadB)
	-- 2026-12-30: under a kit's open hat the sculpted head keeps its hair (ClassKit.hairUnder)
	local underId = if sculpted
			and lookHair
			and kitWorn
			and not outfitB
		then ClassKit.hairUnder(spec.kit, lookHair.id)
		else nil
	local bare = if sculpted then hairMode == "none" and not underId else hatted
	local hair = if bare or (lookHair and lookHair.hooded and not kitWorn) then nil else lookHair
	if hair and (hair.catalog == 0 or preview == true) then
		ctx.color = Color3.fromHex(hair.color)
		local draw = DRAW[`hair_{hair.style}`]
		local placed = hair.asset ~= nil and placeAsset(ctx, hair.asset, ctx.color)
		if not placed and sculpted then
			headHair(ctx, sculpted, underId or hair.id, if underId then "all" else hairMode)
			placed = true
		end
		-- owner 2026-12-25: the women's hairstyles are made for the sculpted head only
		local hairId = BodyLooks.womanStandIn[hair.id] or hair.id
		placed = placed
			or (blocky and kitHair(ctx, hairId, hair.color))
			or (ctx.head ~= nil and ctx.head:IsA("MeshPart") and placeHair(ctx, hairId, hair.color, preview))
		if draw and not placed then
			draw(ctx)
		end
	end
	-- (e) face (W10): brows and lashes (a preview puts on the chosen ones, the server has them from the description),
	-- the brows in the hair colour, the beard and the face paint
	local face = spec.face
	local head = ctx.head
	if face and head then
		for _, child in head:GetChildren() do
			if child:IsA("Decal") and child.Name == "face" and not blocky then
				park(model, child)
			end
		end
		if preview == true and not blocky then
			for _, child in model:GetChildren() do
				if child:IsA("Accessory") and FACE_ACCESSORY[child.Name] then
					park(model, child)
				end
			end
			local brows = lookPart(`brows_{face.brows}`)
			if brows and brows:IsA("Accessory") then
				wear(ctx, brows:Clone(), "brows")
			end
			local lashes = lookPart(`lashes_{face.id}`)
			if lashes and lashes:IsA("Accessory") then
				wear(ctx, lashes:Clone(), "lashes")
			end
		end
		for _, child in model:GetChildren() do
			if child:IsA("Accessory") and FACE_ACCESSORY[child.Name] == "brows" then
				tint(child, face.hair, false)
			end
		end
		-- 2026-12-23: the sculpted head when the face is in the place; owner 2026-12-08: else the face kit, else the face
		-- drawn the old way
		if sculpted then
			headFace(ctx, sculpted, hairMode)
		elseif not (blocky and kitFace(ctx, face)) then
			if blocky then
				blockFace(ctx, face)
			end
			drawFace(ctx, face)
		end
	end
	return bodyChanged
end

-- W09 (the mannequin), W31 (the NPCs): every part of a figure built outside the Workspace where its joint (Motor6D /
-- weld, or the AnimationConstraint of the body) puts it, from the root outwards. Outside the Workspace no joint is
-- solved: the dynamic head and the brows stay where they loaded, and pieces drawn on them would sit off the body.
function AvatarBuild.solveJoints(model: Model)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	type Link = { p0: Instance?, p1: Instance?, c0: CFrame, c1: CFrame }
	local links: { Link } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("JointInstance") and item.Part0 and item.Part1 then
			table.insert(
				links,
				{ p0 = item.Part0 :: Instance?, p1 = item.Part1 :: Instance?, c0 = item.C0, c1 = item.C1 }
			)
		elseif item:IsA("AnimationConstraint") and item.Attachment0 and item.Attachment1 then
			local a0, a1 = item.Attachment0 :: Attachment, item.Attachment1 :: Attachment
			table.insert(links, { p0 = a0.Parent, p1 = a1.Parent, c0 = a0.CFrame, c1 = a1.CFrame })
		end
	end
	local placed: { [Instance]: boolean } = { [root] = true }
	local moved = true
	while moved do
		moved = false
		for _, link in links do
			local p0, p1, c0, c1 = link.p0, link.p1, link.c0, link.c1
			if p0 and p1 and p0:IsA("BasePart") and p1:IsA("BasePart") then
				if placed[p0] and not placed[p1] then
					p1.CFrame = p0.CFrame * c0 * c1:Inverse()
					placed[p1], moved = true, true
				elseif placed[p1] and not placed[p0] then
					p0.CFrame = p1.CFrame * c1 * c0:Inverse()
					placed[p0], moved = true, true
				end
			end
		end
	end
end

-- Mannequin -----------------------------------------------------------------------------------------

local BLOCK_PARTS: { { name: string, size: Vector3, at: Vector3 } } = {
	{ name = "Head", size = Vector3.new(1.2, 1.2, 1.2), at = Vector3.new(0, 1.85, 0) },
	{ name = "UpperTorso", size = Vector3.new(2, 1.6, 1), at = Vector3.new(0, 0.45, 0) },
	{ name = "LowerTorso", size = Vector3.new(2, 0.4, 1), at = Vector3.new(0, -0.55, 0) },
	{ name = "LeftUpperArm", size = Vector3.new(1, 1.17, 1), at = Vector3.new(-1.5, 0.66, 0) },
	{ name = "RightUpperArm", size = Vector3.new(1, 1.17, 1), at = Vector3.new(1.5, 0.66, 0) },
	{ name = "LeftLowerArm", size = Vector3.new(1, 1.05, 1), at = Vector3.new(-1.5, -0.45, 0) },
	{ name = "RightLowerArm", size = Vector3.new(1, 1.05, 1), at = Vector3.new(1.5, -0.45, 0) },
	{ name = "LeftHand", size = Vector3.new(1, 0.3, 1), at = Vector3.new(-1.5, -1.12, 0) },
	{ name = "RightHand", size = Vector3.new(1, 0.3, 1), at = Vector3.new(1.5, -1.12, 0) },
	{ name = "LeftUpperLeg", size = Vector3.new(1, 1.2, 1), at = Vector3.new(-0.5, -1.35, 0) },
	{ name = "RightUpperLeg", size = Vector3.new(1, 1.2, 1), at = Vector3.new(0.5, -1.35, 0) },
	{ name = "LeftLowerLeg", size = Vector3.new(1, 1.2, 1), at = Vector3.new(-0.5, -2.55, 0) },
	{ name = "RightLowerLeg", size = Vector3.new(1, 1.2, 1), at = Vector3.new(0.5, -2.55, 0) },
	{ name = "LeftFoot", size = Vector3.new(1, 0.3, 1), at = Vector3.new(-0.5, -3.3, 0) },
	{ name = "RightFoot", size = Vector3.new(1, 0.3, 1), at = Vector3.new(0.5, -3.3, 0) },
}

-- A standard R15 figure of blocks named like R15 parts (root at the origin), anchored, without physics: the preview
-- fallback when the server's mannequin is missing.
function AvatarBuild.blockFigure(): Model
	local model = Instance.new("Model")
	model.Name = AvatarBuild.MANNEQUIN
	local root = Instance.new("Part")
	root.Name = "HumanoidRootPart"
	root.Size = Vector3.new(2, 2, 1)
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.Parent = model
	model.PrimaryPart = root
	local skin = Color3.fromHex(ClassLooks.skinById[ClassLooks.DEFAULT_LOOK.skin].color)
	for _, def in BLOCK_PARTS do
		local p = Instance.new("Part")
		p.Name = def.name
		p.Size = def.size
		p.CFrame = CFrame.new(def.at)
		p.Color = skin
		p.Anchored = true
		p.CanCollide = false
		p.TopSurface = Enum.SurfaceType.Smooth
		p.BottomSurface = Enum.SurfaceType.Smooth
		p.Parent = model
	end
	local humanoid = Instance.new("Humanoid")
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.Parent = model
	return model
end

-- A preview figure: a clone of the server's mannequin (anchored, at the origin), or the block figure.
function AvatarBuild.previewFigure(): Model
	local mannequin = ReplicatedStorage:FindFirstChild(AvatarBuild.MANNEQUIN)
	if mannequin and mannequin:IsA("Model") then
		local archivable = mannequin.Archivable
		mannequin.Archivable = true
		local clone = mannequin:Clone()
		mannequin.Archivable = archivable
		for _, item in clone:GetDescendants() do
			if item:IsA("BasePart") then
				item.Anchored = true
			end
		end
		clone:PivotTo(CFrame.new())
		return clone
	end
	return AvatarBuild.blockFigure()
end

return AvatarBuild
