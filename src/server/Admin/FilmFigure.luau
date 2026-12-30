--!strict
-- A figure built like a player's character for the promo films: the body and outfit of Util/AvatarBuild, the held weapon
-- and off-hand of Util/WeaponBuild with the rarity's colour and an optional weapon effect, the attributes the name
-- plates read (CharName, Level, ClassId). Used by the actors of /film actors (Admin/FilmActors) and by the film scenes
-- (Admin/FilmStage, 2026-12-25). Only the server may build a body (CreateHumanoidModelFromDescription). The root is
-- anchored, nothing of it collides or takes rays; the caller sets the figure free if it is to walk by itself.

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage").Shared

local AvatarBuild = require(Shared.Util.AvatarBuild)
local BodyB = require(Shared.Util.BodyB)
local BodyGroups = require(Shared.Data.BodyGroups)
local CharacterLook = require(Shared.Logic.CharacterLook)
local Config = require(Shared.Config)
local CosmeticLook = require(Shared.Util.CosmeticLook)
local Cosmetics = require(Shared.Data.Cosmetics)
local FilmScenes = require(Shared.Data.FilmScenes)
local Items = require(Shared.Data.Items)
local HeadPieces = require(Shared.Logic.HeadPieces)
local LookBuild = require(Shared.Util.LookBuild)
local Rarities = require(Shared.Data.Rarities)
local RigJoints = require(Shared.Util.RigJoints)
local WeaponBuild = require(Shared.Util.WeaponBuild)

local Context = require(script.Parent.Context)

local FilmFigure = {}

-- The best real model of a weapon type at `level`'s tier (the nearest lower tier present), like the fame statues.
local function weaponDef(weaponType: string, level: number): any
	local ok, def = pcall(function()
		return Items.get(`{weaponType}_{Items.generate.tierFor(level)}`)
	end)
	return if ok then def else nil
end

-- The figure of `kit` (unparented), or nil when Roblox could not build the body. Yields.
function FilmFigure.build(kit: FilmScenes.Kit): Model?
	local hero = FilmScenes.HEROES[kit.class]
	local look = FilmScenes.look(kit.face or hero.face)
	local outfitId = kit.outfit or hero.outfit
	local outfit = if outfitId then Cosmetics.get(outfitId) else nil
	local spec = CharacterLook.resolve({
		classId = kit.class,
		look = look,
		outfitId = outfitId,
		sex = if outfit then outfit.body else nil, -- a film shows any outfit
		robloxAvatar = false,
	})
	local ok, built = pcall(function()
		return Players:CreateHumanoidModelFromDescription(AvatarBuild.description(spec, nil), Enum.HumanoidRigType.R15)
	end)
	if not ok or not built then
		Context.log:warn("film figure %s: no body (%s)", kit.class, tostring(built))
		return nil
	end
	local model = built :: Model
	AvatarBuild.solveJoints(model)
	-- the class look first: body B swaps the hands, and what was held in the old ones went with them (2026-12-25)
	AvatarBuild.applyProcedural(model, spec)
	-- one rigid body the clips still move (NpcService.Figure): the avatar joints hold the limbs as loose bodies
	RigJoints.motorize(model, Instance.new)
	-- the held models of a player (EquipmentService): the type's best model, the rarity colour on its accents and the
	-- light of a valuable rarity
	local level = kit.level or Config.MaxLevel
	local rarity = kit.rarity or Rarities.MYTHIC
	local accent = Color3.fromHex(Rarities.get(rarity).hex)
	local held = WeaponBuild.attach(model, kit.weapon, accent, "VaelthornWeapon", weaponDef(kit.weapon, level), rarity)
	if held and rarity >= Rarities.HEROIC then
		local light = Instance.new("PointLight")
		light.Color = accent
		light.Range = 6
		light.Brightness = 1
		light.Parent = held
	end
	if kit.offhand then
		WeaponBuild.attach(model, kit.offhand, accent, "VaelthornOffhand", weaponDef(kit.offhand, level), rarity)
	end
	AvatarBuild.solveJoints(model) -- the weapons into the hands, then the effect on them
	CosmeticLook.applyWeapon(model, kit.fx)
	CosmeticLook.applyAura(model, kit.aura)
	LookBuild.stripScripts(model)
	RigJoints.freeze(model, Instance.new)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not humanoid or not root then
		model:Destroy()
		return nil
	end
	local loose = RigJoints.loose(model, root)
	for _, part in loose do
		Context.log:warn("film figure %s: %s is not held by the body", kit.class, part:GetFullName())
	end
	local head = model:FindFirstChild("Head") :: BasePart?
	if not head or table.find(loose, head) or not HeadPieces.seen(model, AvatarBuild.HEAD_SKIN) then
		Context.log:warn("film figure %s (%s): no head, left out", kit.class, tostring(kit.outfit))
		model:Destroy()
		return nil
	end
	model.PrimaryPart = root
	-- R10: a class outfit on body B stands on that body's legs (the joints are Motor6Ds now)
	local hip = if BodyB.worn(model) then BodyB.hipHeight(model) else nil
	if hip then
		humanoid.HipHeight = hip
	end
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = part == root
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false -- never in the way of a click or a target ray
			part.Massless = part ~= root
			part.CollisionGroup = BodyGroups.COMPANIONS
		end
	end
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	model:SetAttribute("CharName", kit.name)
	model:SetAttribute("Level", level)
	model:SetAttribute("ClassId", kit.class)
	return model
end

return FilmFigure
