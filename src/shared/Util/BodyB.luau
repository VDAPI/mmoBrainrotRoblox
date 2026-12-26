--!strict
-- Body B (owner 2026-12-16, docs/zespol/postac/KARTA.md: the slim stylised R15 body, accepted at 100) on a model, and
-- what its outfits need from the place. The body is ReplicatedStorage.Assets.BodyB.body_b (Studio Import 3D of
-- body_b.fbx from tools/postac/roblox_b.py, sorted by tools/studio/sort_imports.luau): 15 MeshParts, each with its
-- WrapTarget cage (layered clothing fits on it) and its attachments. A live character gets the parts through
-- Humanoid:ReplaceBodyPartR15 (Roblox scales them with the body sliders and joins them by their rig attachments), then
-- a HipHeight measured down its legs; a figure outside the Workspace (a preview, a film actor before it is placed)
-- gets them placed by hand and joined by their rig attachments (R10: Anim/PreviewRig poses it like any other).
-- The head is never swapped (the block head keeps the faces and the hair). Every block part taken off is kept per
-- model, so the look can go back to the block body; a model without them takes the mannequin's. Without the asset
-- (or a part of it) nothing is swapped. Looks only.
-- Owner 2026-12-25: a woman wears body_k (Data/BodyK, the same bones and heights, other widths), a man body_b; while
-- body_k is not in the place a woman wears body_b too. An outfit is sewn on body_b; on body_k it is worn in its woman's
-- cut (Data/OutfitsK, lbk_* / kbk_*: a layer sewn on body_b hardly narrows on her cage), the man's when it has none.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local BodyK = require("../Data/BodyK")
local BodyLooks = require("../Data/BodyLooks")
local OutfitDye = require("../Logic/OutfitDye")
local OutfitDyes = require("../Data/OutfitDyes")
local OutfitsB = require("../Data/OutfitsB")
local OutfitsK = require("../Data/OutfitsK")

local BodyB = {}

-- ReplicatedStorage.Assets.<FOLDER>: the body model and the outfits' kits (kb_<outfit>)
BodyB.FOLDER = "BodyB"
BodyB.MODEL = "body_b"
BodyB.WOMAN = "body_k"
-- attribute on every part of body B worn by a model
BodyB.ATTRIBUTE = "VaelthornBodyB"
-- and which of the two models the part is of (missing = body_b)
BodyB.MODEL_ATTRIBUTE = "VaelthornBodyModel"

-- the parts' middles and attachments of each model
type Measures = {
	parts: { [string]: OutfitsB.Part },
	attachments: { [string]: { [string]: OutfitsB.Vec } },
}
local MEASURES: { [string]: Measures } = {
	[BodyB.MODEL] = OutfitsB :: any,
	[BodyB.WOMAN] = BodyK :: any,
}

-- The parts swapped (all but the head), with their Enum.BodyPartR15 names.
BodyB.PARTS = table.freeze({
	"UpperTorso",
	"LowerTorso",
	"LeftUpperArm",
	"LeftLowerArm",
	"LeftHand",
	"RightUpperArm",
	"RightLowerArm",
	"RightHand",
	"LeftUpperLeg",
	"LeftLowerLeg",
	"LeftFoot",
	"RightUpperLeg",
	"RightLowerLeg",
	"RightFoot",
})

-- the standard R15 block figure's parts relative to its root (Util/AvatarBuild BLOCK_PARTS): a preview's way back
local BLOCK_AT: { [string]: Vector3 } = {
	UpperTorso = Vector3.new(0, 0.45, 0),
	LowerTorso = Vector3.new(0, -0.55, 0),
	LeftUpperArm = Vector3.new(-1.5, 0.66, 0),
	RightUpperArm = Vector3.new(1.5, 0.66, 0),
	LeftLowerArm = Vector3.new(-1.5, -0.45, 0),
	RightLowerArm = Vector3.new(1.5, -0.45, 0),
	LeftHand = Vector3.new(-1.5, -1.12, 0),
	RightHand = Vector3.new(1.5, -1.12, 0),
	LeftUpperLeg = Vector3.new(-0.5, -1.35, 0),
	RightUpperLeg = Vector3.new(0.5, -1.35, 0),
	LeftLowerLeg = Vector3.new(-0.5, -2.55, 0),
	RightLowerLeg = Vector3.new(0.5, -2.55, 0),
	LeftFoot = Vector3.new(-0.5, -3.3, 0),
	RightFoot = Vector3.new(0.5, -3.3, 0),
}

-- the legs' joints, top down (the part holding the Motor6D)
local LEG_CHAIN = {
	{ "LowerTorso", "Root" },
	{ "LeftUpperLeg", "LeftHip" },
	{ "LeftLowerLeg", "LeftKnee" },
	{
		"LeftFoot",
		"LeftAnkle",
	},
}

-- R10: the joints of a figure outside the Workspace, from the root outwards (each held by its child part, named as
-- Roblox names them: Anim/JointPose.NAMES)
local RIG: { { joint: string, from: string, to: string, at: string } } = {
	{ joint = "Root", from = "HumanoidRootPart", to = "LowerTorso", at = "RootRigAttachment" },
	{ joint = "Waist", from = "LowerTorso", to = "UpperTorso", at = "WaistRigAttachment" },
	{ joint = "Neck", from = "UpperTorso", to = "Head", at = "NeckRigAttachment" },
	{ joint = "LeftShoulder", from = "UpperTorso", to = "LeftUpperArm", at = "LeftShoulderRigAttachment" },
	{ joint = "LeftElbow", from = "LeftUpperArm", to = "LeftLowerArm", at = "LeftElbowRigAttachment" },
	{ joint = "LeftWrist", from = "LeftLowerArm", to = "LeftHand", at = "LeftWristRigAttachment" },
	{ joint = "RightShoulder", from = "UpperTorso", to = "RightUpperArm", at = "RightShoulderRigAttachment" },
	{ joint = "RightElbow", from = "RightUpperArm", to = "RightLowerArm", at = "RightElbowRigAttachment" },
	{ joint = "RightWrist", from = "RightLowerArm", to = "RightHand", at = "RightWristRigAttachment" },
	{ joint = "LeftHip", from = "LowerTorso", to = "LeftUpperLeg", at = "LeftHipRigAttachment" },
	{ joint = "LeftKnee", from = "LeftUpperLeg", to = "LeftLowerLeg", at = "LeftKneeRigAttachment" },
	{ joint = "LeftAnkle", from = "LeftLowerLeg", to = "LeftFoot", at = "LeftAnkleRigAttachment" },
	{ joint = "RightHip", from = "LowerTorso", to = "RightUpperLeg", at = "RightHipRigAttachment" },
	{ joint = "RightKnee", from = "RightUpperLeg", to = "RightLowerLeg", at = "RightKneeRigAttachment" },
	{ joint = "RightAnkle", from = "RightLowerLeg", to = "RightFoot", at = "RightAnkleRigAttachment" },
}

local warned: { [string]: boolean } = {}
local function warnOnce(key: string, text: string)
	if not warned[key] then
		warned[key] = true
		warn(`[BodyB] {text}`)
	end
end

local function vec(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

local function folder(): Instance?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	return assets and assets:FindFirstChild(BodyB.FOLDER)
end

-- A part of the body model by its R15 name (Import 3D may keep the mesh's "<Part>_Geo").
local function templatePart(model: Instance, name: string): MeshPart?
	for _, candidate in { name, name .. "_Geo" } do
		local found = model:FindFirstChild(candidate, true)
		if found and found:IsA("MeshPart") then
			return found
		end
	end
	return nil
end

local function bodyModel(which: string): Instance?
	local f = folder()
	return f and f:FindFirstChild(which)
end

-- Whether a whole body is in the place (`which`: BodyB.MODEL or BodyB.WOMAN; nil = the man's, which the woman's falls
-- back to).
function BodyB.available(which: string?): boolean
	local id = which or BodyB.MODEL
	local model = bodyModel(id)
	if not model then
		return false
	end
	for _, name in BodyB.PARTS do
		if not templatePart(model, name) then
			warnOnce(
				`part:{id}:{name}`,
				`Assets.BodyB.{id} has no {name}: {if id == BodyB.MODEL then "the block body" else BodyB.MODEL} stays`
			)
			return false
		end
	end
	return true
end

-- The body B model a look of `sex` ("f" = a woman) wears in this place.
function BodyB.modelFor(sex: string?): string
	return if sex == "f" and BodyB.available(BodyB.WOMAN) then BodyB.WOMAN else BodyB.MODEL
end

-- The outfit's kit of stand-ins and rigid pieces (Assets.BodyB.kb_<outfit>).
function BodyB.kit(outfit: string): Instance?
	local def = OutfitsB.outfits[outfit]
	local f = folder()
	return if def and f then f:FindFirstChild(def.kit) else nil
end

-- A layer of a B outfit: Assets.Layered.<asset>, an Accessory whose Handle carries a WrapLayer.
function BodyB.layer(asset: string): Accessory?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local layered = assets and assets:FindFirstChild("Layered")
	local template = layered and layered:FindFirstChild(asset)
	local handle = template and template:FindFirstChild("Handle")
	if template and template:IsA("Accessory") and handle and handle:FindFirstChildOfClass("WrapLayer") then
		return template
	end
	return nil
end

-- The name of a layer, a kit or a kit's piece in the woman's cut ("lb_x" -> "lbk_x", "kb_x" -> "kbk_x").
function BodyB.womanName(name: string): string
	return (string.gsub(name, "^([lk]b)_", "%1k_", 1))
end

-- The woman's kit of an outfit when all of her cut is in the place (nil: she wears the man's cut).
function BodyB.womanKit(outfit: string): Instance?
	local def = OutfitsB.outfits[outfit]
	local f = folder()
	local kit = if def and f and OutfitsK.of(outfit) then f:FindFirstChild(BodyB.womanName(def.kit)) else nil
	if not def or not kit then
		return nil
	end
	for _, asset in def.layers do
		if not BodyB.layer(BodyB.womanName(asset)) then
			warnOnce(`cut:{outfit}`, `no {BodyB.womanName(asset)}: a woman wears the man's cut of {outfit}`)
			return nil
		end
	end
	return kit
end

-- Whether a B outfit can be worn: the body, its kit and every layer in the place (a missing layer would leave the
-- body bare there), and body B allowed (Data/BodyLooks.BODY_B). A reward outfit (Data/RewardOutfits) also needs its
-- ornament and its colour map: without the map it would be the shop outfit it is cut from.
function BodyB.ready(outfit: string?): boolean
	if outfit == nil or BodyLooks.BODY_B == "off" then
		return false
	end
	local def = OutfitsB.outfits[outfit]
	if not def or not BodyB.available() or not BodyB.kit(outfit) then
		return false
	end
	for _, asset in def.layers do
		if not BodyB.layer(asset) then
			return false
		end
	end
	return def.ornament == nil or (BodyB.ornamentKit(outfit) ~= nil and BodyB.dyeMap(outfit) ~= nil)
end

-- The kit of a reward outfit's own piece (Data/OutfitsB `ornament`), the same for a man and a woman; nil until it is in the
-- place, and for an outfit without one.
function BodyB.ornamentKit(outfit: string): Instance?
	local def = OutfitsB.outfits[outfit]
	local f = folder()
	return if def and def.ornament and f then f:FindFirstChild(def.ornament.kit) else nil
end

-- The dye map of a body B outfit (Data/OutfitDyes): the SurfaceAppearance Assets.BodyB.dye_<outfit>, nil until it is in
-- the place. Its picture is not checked: a game script may not read ColorMap (Plugin capability, it throws), and
-- tools/studio/import_dyes.luau makes no map without one.
function BodyB.dyeMap(outfit: string?): SurfaceAppearance?
	local f = if outfit then folder() else nil
	local map = f and f:FindFirstChild(OutfitDyes.PREFIX .. outfit :: string)
	return if map and map:IsA("SurfaceAppearance") then map else nil
end

-- Whether a look takes a dye: asked before one is bought or put on (CosmeticService.DyeRefusal) and by the wardrobe (the
-- discs beside the figure, the dye's card, the line of what is tried on). Only a body B outfit that is worn as such and
-- has no dye map in the place refuses; a look of the kits takes every dye, and so does the kit that stands in for an
-- outfit whose models are not in the place yet.
function BodyB.takesDye(outfit: string?): boolean
	return not BodyB.ready(outfit) or BodyB.dyeMap(outfit) ~= nil
end

-- The colour (hex) a dye (Data/Cosmetics `dye`) has on a look: its own on a body B outfit drawn as such, its main colour
-- on a kit, on the kit that stands in for an outfit and without an outfit.
function BodyB.dyeColor(outfit: string?, dye: { main: string, bodyB: string? }): string
	return if BodyB.ready(outfit) then OutfitDye.colorOf(dye) else dye.main
end

-- Dyes the pieces of a body B outfit (a layer's Handle, a rigid piece): their painted look gives way to the dye map in
-- the colour `tint` (Logic/OutfitDye.tint). A piece without a painted look of its own (Neon) is left.
function BodyB.dye(outfit: string, item: Instance, tint: string)
	local map = BodyB.dyeMap(outfit)
	if not map then
		return
	end
	local parts: { Instance } = item:GetDescendants()
	table.insert(parts, item)
	for _, part in parts do
		local look = if part:IsA("MeshPart") then part:FindFirstChildOfClass("SurfaceAppearance") else nil
		if look then
			look:Destroy()
			local dyed = map:Clone()
			dyed.Color = Color3.fromHex(tint)
			dyed.Parent = part
		end
	end
end

-- Whether `model` wears body B now.
function BodyB.worn(model: Model): boolean
	local torso = model:FindFirstChild("UpperTorso")
	return torso ~= nil and torso:GetAttribute(BodyB.ATTRIBUTE) == true
end

-- Which body B `model` wears now (BodyB.MODEL, BodyB.WOMAN), nil on the block body.
function BodyB.wornModel(model: Model): string?
	local torso = model:FindFirstChild("UpperTorso")
	if not torso or torso:GetAttribute(BodyB.ATTRIBUTE) ~= true then
		return nil
	end
	return if torso:GetAttribute(BodyB.MODEL_ATTRIBUTE) == BodyB.WOMAN then BodyB.WOMAN else BodyB.MODEL
end

-- the block parts a model took off (weak: they go with the model)
local stash: { [Model]: { [string]: BasePart } } = setmetatable({}, { __mode = "k" }) :: any

local function clean(part: BasePart)
	for _, child in part:GetChildren() do
		if child:IsA("JointInstance") or child:IsA("Constraint") or child:IsA("LuaSourceContainer") then
			child:Destroy()
		end
	end
end

-- A part of body B `which` ready to go on: its attachments complete (an import that made none, MEASURES), the physics
-- and colour of the part it replaces. The accessory attachments always stand where MEASURES puts them: Import 3D of a
-- rig puts them at the model's origin (Studio R02); the rig attachments the import made are kept (they join the
-- parts).
local function bodyPart(which: string, name: string, old: BasePart?): MeshPart?
	local model = bodyModel(which)
	local source = model and templatePart(model, name)
	if not source then
		return nil
	end
	local part = source:Clone()
	part.Name = name
	clean(part)
	local at: { [string]: OutfitsB.Vec } = MEASURES[which].attachments[name] or {}
	for attachment, position in at do
		local found = part:FindFirstChild(attachment)
		if not found then
			local a = Instance.new("Attachment")
			a.Name = attachment
			a.Position = vec(position)
			a.Parent = part
		elseif found:IsA("Attachment") and not string.find(attachment, "RigAttachment$") then
			found.Position = vec(position)
		end
	end
	part.Anchored = if old then old.Anchored else false
	part.CanCollide = if old then old.CanCollide else false
	part.CanQuery = if old then old.CanQuery else true
	part.CanTouch = if old then old.CanTouch else true
	part.Massless = if old then old.Massless else false
	part.CollisionGroup = if old then old.CollisionGroup else part.CollisionGroup
	part.Color = if old then old.Color else part.Color
	part:SetAttribute(BodyB.ATTRIBUTE, true)
	part:SetAttribute(BodyB.MODEL_ATTRIBUTE, which)
	return part
end

local function live(model: Model): Humanoid?
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid and model:IsDescendantOf(Workspace) and model:FindFirstChild("HumanoidRootPart") then
		return humanoid
	end
	return nil
end

-- The rest CFrame of a joint's child from its parent (Motor6D: C0 * C1^-1, the animation left out).
local function restStep(part: Instance?, joint: string): CFrame?
	local motor = part and part:FindFirstChild(joint)
	if motor and motor:IsA("Motor6D") then
		return motor.C0 * motor.C1:Inverse()
	end
	return nil
end

-- HipHeight of a live R15 character: from the root's bottom down the left leg's joints to the sole.
function BodyB.hipHeight(model: Model): number?
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end
	local at = CFrame.identity
	local last: BasePart? = nil
	for _, step in LEG_CHAIN do
		local part = model:FindFirstChild(step[1])
		local rest = restStep(part, step[2])
		if not rest or not part or not part:IsA("BasePart") then
			return nil
		end
		at *= rest
		last = part
	end
	local foot = last :: BasePart
	local sole = (at * CFrame.new(0, -foot.Size.Y / 2, 0)).Position.Y
	local hip = -root.Size.Y / 2 - sole
	return if hip > 0.1 and hip < 20 then hip else nil
end

local function enumPart(name: string): Enum.BodyPartR15?
	local ok, item = pcall(function()
		return (Enum.BodyPartR15 :: any)[name]
	end)
	return if ok then item else nil
end

-- Puts `parts` (name -> part) on a live character through Humanoid:ReplaceBodyPartR15; the old ones go to the stash
-- when `keep`. False when Roblox refused one (the rest stays swapped: the next apply tries again).
local function replaceLive(humanoid: Humanoid, model: Model, parts: { [string]: BasePart }, keep: boolean): boolean
	local all = true
	local kept = stash[model] or {}
	for name, part in parts do
		local old = model:FindFirstChild(name)
		local which = enumPart(name)
		if not which then
			part:Destroy()
			all = false
			continue
		end
		if keep and old and old:IsA("BasePart") and old:GetAttribute(BodyB.ATTRIBUTE) ~= true and not kept[name] then
			local archivable = old.Archivable
			old.Archivable = true
			local copy = old:Clone()
			old.Archivable = archivable
			clean(copy)
			kept[name] = copy
		end
		local ok, done = pcall(function()
			return humanoid:ReplaceBodyPartR15(which :: Enum.BodyPartR15, part)
		end)
		if not ok or done ~= true then
			warnOnce(`replace:{name}`, `ReplaceBodyPartR15({name}) failed: {tostring(done)}`)
			part:Destroy()
			all = false
		end
	end
	stash[model] = kept
	return all
end

-- R10: the swapped parts of a figure outside the Workspace joined like the ones they replaced (without joints
-- PreviewRig left the figure stiff: no weapon grip, breath, gesture or skill). An AnimationConstraint as on the
-- avatar's own rig: it follows the attachments when the preview sliders scale the parts. A part without its rig
-- attachment (the block fallback figure) stays where it was put.
local function join(model: Model)
	for _, def in RIG do
		local from, to = model:FindFirstChild(def.from), model:FindFirstChild(def.to)
		local a0 = from and from:FindFirstChild(def.at)
		local a1 = to and to:FindFirstChild(def.at)
		if
			not (from and from:IsA("BasePart") and to and to:IsA("BasePart"))
			or not (a0 and a0:IsA("Attachment") and a1 and a1:IsA("Attachment"))
		then
			continue
		end
		-- the head keeps its part, not its neck on the torso taken off
		for _, child in to:GetChildren() do
			if child.Name == def.joint and (child:IsA("JointInstance") or child:IsA("Constraint")) then
				child:Destroy()
			end
		end
		to.CFrame = from.CFrame * a0.CFrame * a1.CFrame:Inverse()
		local constraint = Instance.new("AnimationConstraint")
		constraint.Name = def.joint
		constraint.Attachment0 = a0
		constraint.Attachment1 = a1
		constraint.Parent = to
	end
end

-- A figure outside the Workspace: the parts placed by hand from where the lower torso stands, then joined. `which`:
-- the body B model the parts are of (nil: block parts, at `blockFrame`).
local function replacePreview(model: Model, parts: { [string]: BasePart }, which: string?, blockFrame: CFrame?)
	local lower = model:FindFirstChild("LowerTorso")
	local measures = MEASURES[which or BodyB.MODEL]
	-- the new lower torso where the old one stands (the block's and both bodies' are centred alike on the hips)
	local base = if lower and lower:IsA("BasePart")
		then lower.CFrame * CFrame.new(-vec(measures.parts.LowerTorso.at))
		else CFrame.identity
	local kept = stash[model] or {}
	for name, part in parts do
		local old = model:FindFirstChild(name)
		if old and old:IsA("BasePart") then
			if old:GetAttribute(BodyB.ATTRIBUTE) ~= true and not kept[name] then
				kept[name] = old
				old.Parent = nil
			else
				old:Destroy()
			end
		end
		if part:GetAttribute(BodyB.ATTRIBUTE) == true then
			local at: { [string]: OutfitsB.Vec } = measures.attachments[name] or {}
			for attachment, position in at do
				local found = part:FindFirstChild(attachment)
				if found and found:IsA("Attachment") then
					found.CFrame = CFrame.new(vec(position))
				end
			end
			part.CFrame = base * CFrame.new(vec(measures.parts[name].at))
		elseif blockFrame then
			part.CFrame = blockFrame * CFrame.new(BLOCK_AT[name])
		end
		part.Parent = model
	end
	stash[model] = kept
	join(model)
end

-- Body B on `model` (true when a part changed), the woman's for `sex` "f": also over the other one, whose parts are
-- thrown away (the block parts put away first stay). Never the head; nothing without the asset.
function BodyB.wear(model: Model, sex: string?): boolean
	local which = BodyB.modelFor(sex)
	if BodyB.wornModel(model) == which then
		-- a description applied over it (the sliders) rescales the parts and resets HipHeight: measured again
		local humanoid = live(model)
		local hip = if humanoid then BodyB.hipHeight(model) else nil
		if humanoid and hip and math.abs(humanoid.HipHeight - hip) > 0.01 then
			humanoid.HipHeight = hip
			return true
		end
		return false
	end
	if not BodyB.available() then
		return false
	end
	local parts: { [string]: BasePart } = {}
	for _, name in BodyB.PARTS do
		local old = model:FindFirstChild(name)
		local part = bodyPart(which, name, if old and old:IsA("BasePart") then old else nil)
		if not part then
			for _, made in parts do
				made:Destroy()
			end
			return false
		end
		parts[name] = part
	end
	local humanoid = live(model)
	if humanoid then
		replaceLive(humanoid, model, parts, true)
		local hip = BodyB.hipHeight(model)
		if hip then
			humanoid.HipHeight = hip
		end
	else
		replacePreview(model, parts, which, nil)
	end
	return true
end

-- The block body back on `model` (true when a part changed): the parts it took off, or the mannequin's.
function BodyB.remove(model: Model): boolean
	if not BodyB.worn(model) then
		return false
	end
	local kept = stash[model] or {}
	local mannequin = ReplicatedStorage:FindFirstChild("VaelthornMannequin")
	local parts: { [string]: BasePart } = {}
	for _, name in BodyB.PARTS do
		local source: Instance? = kept[name]
		if not source and mannequin then
			source = mannequin:FindFirstChild(name)
		end
		if not source or not source:IsA("BasePart") then
			warnOnce("restore", "no block part to put back (no stash, no mannequin): body B stays")
			return false
		end
		local current = model:FindFirstChild(name)
		local part = source:Clone()
		clean(part)
		part:SetAttribute(BodyB.ATTRIBUTE, nil)
		part:SetAttribute(BodyB.MODEL_ATTRIBUTE, nil)
		if current and current:IsA("BasePart") then
			part.Color = current.Color
		end
		parts[name] = part
	end
	stash[model] = nil
	local humanoid = live(model)
	if humanoid then
		replaceLive(humanoid, model, parts, false)
		local hip = BodyB.hipHeight(model)
		if hip then
			humanoid.HipHeight = hip
		end
	else
		local root = model:FindFirstChild("HumanoidRootPart")
		replacePreview(model, parts, nil, if root and root:IsA("BasePart") then root.CFrame else nil)
	end
	return true
end

return BodyB
