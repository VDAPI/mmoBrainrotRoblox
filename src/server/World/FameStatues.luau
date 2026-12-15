--!strict
-- The marble statues on the Hall of Fame plinths (owner 2026-12-12, Logic/FameStatue): a figure of the game's own
-- characters on each plinth, built like a dressed NPC (Services/NpcService: the class body and outfit from
-- Util/AvatarBuild), with the class weapon and an off-hand (Util/WeaponBuild), posed, scaled and turned to stone:
-- marble skin, a slightly darker marble for the garments and hair, a warmer one for armour, gilt for gems and weapons. No textures, decals,
-- clothing, lights, effects or swaying cloth. The root is anchored and the rest hangs on rigid Motor6Ds, nothing
-- collides (the plinth does) and nothing is a Humanoid any more (no NPC, target or click-to-move ever takes it).

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local AvatarBuild = require(Shared.Util.AvatarBuild)
local CharacterLook = require(Shared.Logic.CharacterLook)
local ClassLooks = require(Shared.Data.ClassLooks)
local Config = require(Shared.Config)
local FameStatue = require(Shared.Logic.FameStatue)
local Items = require(Shared.Data.Items)
local LookBuild = require(Shared.Util.LookBuild)
local Log = require(Shared.Util.Log)
local RigJoints = require(Shared.Util.RigJoints)
local StatueLook = require(Shared.Logic.StatueLook)
local WeaponBuild = require(Shared.Util.WeaponBuild)

local log = Log.new("FameStatues")

local FameStatues = {}

local MARBLE = Color3.fromHex("#EEEAE0")
local MARBLE_SHADE = Color3.fromHex("#D8D1C2")
local MARBLE_ARMOUR = Color3.fromHex("#CDC4B2")
local GILT = Color3.fromHex("#D4AE52")
-- Studio check 2026-12-12: the warrior's plate is ~80 metal pieces, gilt it read as a golden knight; armour stays stone
-- (a third, warmer marble) and only the gems, the glow pieces and the weapons are gilt
local ARMOUR: { [Enum.Material]: boolean } = {
	[Enum.Material.Metal] = true,
	[Enum.Material.DiamondPlate] = true,
	[Enum.Material.CorrodedMetal] = true,
	[Enum.Material.Foil] = true,
}
local GEMS: { [Enum.Material]: boolean } = {
	[Enum.Material.Neon] = true,
	[Enum.Material.Glass] = true,
	[Enum.Material.ForceField] = true,
}
local BODY: { [string]: boolean } = {}
for _, name in
	{
		"Head",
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
	}
do
	BODY[name] = true
end
local WEAPON = "VaelthornWeapon"
local OFFHAND = "VaelthornOffhand"
local JOINTS: { [string]: string } = {
	rShoulder = "RightShoulder",
	rElbow = "RightElbow",
	rWrist = "RightWrist",
	lShoulder = "LeftShoulder",
	lElbow = "LeftElbow",
	lWrist = "LeftWrist",
	waist = "Waist",
	neck = "Neck",
}

-- The best real model of a weapon type (the nearest lower tier present), else its Part look (like AnimLab).
-- 2026-12-15 plac_czempionow: a champion's own weapon (`id`, Logic/StatueLook) when its definition is known.
local function weaponDef(weaponType: string, id: string?): any
	local own = StatueLook.itemDef(id)
	if own and own.type == weaponType then
		return own
	end
	local ok, def = pcall(function()
		return Items.get(`{weaponType}_{Items.generate.tierFor(Config.MaxLevel)}`)
	end)
	return if ok then def else nil
end

-- The class body dressed like an NPC: the class's default outfit, or (2026-12-15 plac_czempionow, audit arena_wyglad
-- P7) a champion's own look, outfit and dye; nil when Roblox could not build it. Yields.
local function figure(statue: FameStatue.Statue): Model?
	local class = statue.class
	local own = statue.look
	local look = if own then table.clone(own.l) :: any else table.clone(ClassLooks.DEFAULT_LOOK) :: any
	local spec = CharacterLook.resolve({
		classId = class,
		look = look,
		outfitId = if own then own.o else nil,
		dye = if own then own.d else nil,
		robloxAvatar = false,
	})
	local ok, model = pcall(function()
		return Players:CreateHumanoidModelFromDescription(AvatarBuild.description(spec, nil), Enum.HumanoidRigType.R15)
	end)
	if not ok or not model then
		log:warn("no %s statue: %s", class, tostring(model))
		return nil
	end
	local npc = model :: Model
	for _, child in npc:GetChildren() do
		if child:IsA("Accessory") and child.AccessoryType == Enum.AccessoryType.Eyelash then
			child:Destroy()
		end
	end
	AvatarBuild.solveJoints(npc)
	-- owner 2026-12-13: stone keeps no layered clothing (it stood off the chest, unfitted): the rigid stand-ins
	AvatarBuild.applyProcedural(npc, spec, nil, true)
	return npc
end

-- Everything turned to stone: the body marble, garments / hair a shade darker, armour warmer, gems and weapons gilt.
local function petrify(model: Model)
	local weapon = model:FindFirstChild(WEAPON)
	local offhand = model:FindFirstChild(OFFHAND)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local metal = GEMS[item.Material]
				or (weapon ~= nil and item:IsDescendantOf(weapon))
				or (offhand ~= nil and item:IsDescendantOf(offhand))
				or item == weapon
				or item == offhand
			if metal then
				item.Material = Enum.Material.Metal
				item.Color = GILT
			else
				item.Color = if BODY[item.Name] and item.Parent == model
					then MARBLE
					elseif ARMOUR[item.Material] then MARBLE_ARMOUR
					else MARBLE_SHADE
				item.Material = Enum.Material.Marble
			end
			item.Transparency = if item.Name == "HumanoidRootPart" then 1 else item.Transparency
			item.Reflectance = 0
			item.CanCollide = false
			item.CanQuery = false
			item.CanTouch = false
			item.Massless = true
			if item:IsA("MeshPart") then
				item.TextureID = ""
			end
		elseif item:IsA("SpecialMesh") then
			item.TextureId = ""
			item.VertexColor = Vector3.one
		elseif
			item:IsA("Decal")
			or item:IsA("SurfaceAppearance")
			or item:IsA("Clothing")
			or item:IsA("ShirtGraphic")
			or item:IsA("Light")
			or item:IsA("ParticleEmitter")
			or item:IsA("Beam")
			or item:IsA("Trail")
			or item:IsA("Highlight")
			or item:IsA("BillboardGui")
			or item:IsA("SurfaceGui")
		then
			item:Destroy()
		end
	end
	-- no swaying cloth (Controllers/ClothController) or any other client behaviour on a statue
	for _, item in model:GetDescendants() do
		for _, tag in CollectionService:GetTags(item) do
			CollectionService:RemoveTag(item, tag)
		end
	end
	for _, tag in CollectionService:GetTags(model) do
		CollectionService:RemoveTag(model, tag)
	end
end

-- Joint angles (degrees, Logic/FameStatue) as the Motor6D's rest: C0 * the Transform client Anim/JointPose would give.
local function pose(model: Model, angles: FameStatue.Pose)
	local motors: { [string]: Motor6D } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("Motor6D") then
			motors[item.Name] = item
		end
	end
	for joint, a in angles do
		local motor = motors[JOINTS[joint] or ""]
		if motor then
			local rot = motor.C0.Rotation
			local q = CFrame.fromEulerAnglesYXZ(math.rad(a[1] or 0), math.rad(a[2] or 0), math.rad(a[3] or 0))
			motor.C0 = motor.C0 * (rot:Inverse() * q * rot)
		end
	end
end

-- The lowest point of the feet under the root, in studs (after the joints are solved).
local function footDrop(model: Model, root: BasePart): number
	local low = math.huge
	for _, name in { "LeftFoot", "RightFoot" } do
		local foot = model:FindFirstChild(name)
		if foot and foot:IsA("BasePart") then
			low = math.min(low, foot.Position.Y - foot.Size.Y / 2)
		end
	end
	return if low == math.huge then 3 else root.Position.Y - low
end

local function build(plaque: BasePart, hall: string, i: number, statue: FameStatue.Statue): Model?
	local size = FameStatue.size(hall)
	local model = figure(statue)
	if not model then
		return nil
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		model:Destroy()
		return nil
	end
	if humanoid then
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	end
	WeaponBuild.attach(model, statue.weapon, GILT, WEAPON, weaponDef(statue.weapon, statue.weaponId))
	if statue.offhand then
		WeaponBuild.attach(model, statue.offhand, GILT, OFFHAND, weaponDef(statue.offhand, statue.offhandId))
	end
	LookBuild.stripScripts(model)
	RigJoints.motorize(model, Instance.new)
	petrify(model)
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if animator then
		animator:Destroy()
	end
	if humanoid then
		humanoid:Destroy()
	end
	model.PrimaryPart = root
	model:ScaleTo(size.scale)
	AvatarBuild.solveJoints(model)
	-- the feet on the cornice, facing the plinth's front (the plaque's -Z), the plinth's centre under the root; the
	-- plaque's centre is 1.8 over the plinth's base and `face` before the plinth's centre (Logic/TownGen/Props: fameHall
	-- and championHall build their plaques so)
	local drop = footDrop(model, root)
	local top = plaque.CFrame * CFrame.new(0, size.top - 1.8, size.face)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = part == root
		end
	end
	model:PivotTo(top.Rotation + top.Position + Vector3.new(0, drop, 0))
	model.Name = `FameStatue_{i}`
	model:SetAttribute("FameStatue", statue.class)
	model:SetAttribute("Champion", statue.look ~= nil)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	model.Parent = plaque.Parent
	-- posed in the Workspace: there the joints carry the welded garments and the weapons with the limbs (the legs and
	-- the feet stay as they were, so the drop above holds)
	pose(model, statue.pose)
	-- a part no rigid joint holds to the root (a loose garment piece) stays where it is
	local held: { [BasePart]: boolean } = { [root] = true }
	for _, part in root:GetConnectedParts(true) do
		held[part] = true
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and not held[part] then
			part.Anchored = true
		end
	end
	return model
end

-- What a plinth shows: its champion's look or class (attributes `Statue` and `ClassKey`, set by ArenaService and
-- TourneyService), or nothing (the hall's own figure). Equal texts = the same statue.
local function wanted(plaque: BasePart): (any, any, string)
	local json = plaque:GetAttribute("Statue")
	local classKey = plaque:GetAttribute("ClassKey")
	local look: any = nil
	if type(json) == "string" and json ~= "" then
		local ok, decoded = pcall(HttpService.JSONDecode, HttpService, json)
		look = if ok then decoded else nil
	end
	return look, classKey, `{if type(json) == "string" then json else ""}|{tostring(classKey)}`
end

-- Puts the statue of plinth `i` of the hall `hall` on the plinth whose plaque is `plaque` (World/Layouts/city). Runs
-- in its own thread: the figure yields while Roblox builds the body. 2026-12-15 plac_czempionow (audit arena_wyglad
-- P7): on the Champions' Square the statue is the real champion of its plinth, built again whenever the server names
-- another one (the plaque's `Statue` / `ClassKey`); until the first season the hall's own figure stands there.
function FameStatues.place(plaque: BasePart, hall: string, i: number)
	local current: Model? = nil
	local shown: string? = nil
	local busy = false
	local again = false
	local function refresh()
		if busy then
			again = true
			return
		end
		busy = true
		repeat
			again = false
			local look, classKey, key = wanted(plaque)
			if key ~= shown then
				local statue = FameStatue.forPlinth(hall, i, look, classKey)
				local ok, result = pcall(build, plaque, hall, i, statue)
				if not ok then
					log:warn("statue %s %d failed: %s", hall, i, tostring(result))
				elseif result then
					if current then
						current:Destroy()
					end
					current = result
					shown = key
				end
			end
		until not again or not plaque.Parent
		busy = false
	end
	task.spawn(refresh)
	if hall == "ArenaFame" or hall == "TourneyFame" then
		plaque:GetAttributeChangedSignal("Statue"):Connect(function()
			task.defer(refresh)
		end)
		plaque:GetAttributeChangedSignal("ClassKey"):Connect(function()
			task.defer(refresh)
		end)
	end
end

return FameStatues
