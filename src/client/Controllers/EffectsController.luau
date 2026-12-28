--!strict
-- World effects drawn locally: the level-up effect (DESIGN §4.6); the golden glow of the respawn
-- protection (S22) on every character whose "Effects" attribute lists "respawnShield" (not on low quality).
-- S59 (ROZWOJ 4): after the local level-up toast, toasts for path points, skill ranks and new breakpoints to choose
-- (Logic/PathView.rankUps / newBreakpoints between LevelUp's fromLevel and the new level). S137 (DESIGN-18 §3): ranks
-- are bought now, so a level-up shows "+N skill points" (LevelUp's skillPoints) instead of rank toasts; the server
-- toasts a breakpoint reached by a bought rank.
-- S65: the lasting rune of a glowing Runic Seal ("runeSeal" in "Effects") under every such character.
-- S123: the level-up effect follows the player's CosmeticLevelUp attribute. 2026-12-23: every style is a scene of its own
-- (Logic/LevelUpScene), drawn by Vfx/LevelUpFx here and in the wardrobe's preview. LevelService is unchanged: the LevelUp
-- event already names the player.
-- start-R02 (owner 2026-12-15: one level-up card instead of 4-6 toasts): the local level up's toasts ("Poziom N", the
-- path points, the skill points) are one card at the top (UI/LevelUpCard, which also takes the level's gift and its
-- unlocks); the effect and the fanfare stay.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local CharacterPower = require(ReplicatedStorage.Shared.Logic.CharacterPower)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local LevelUpCard = require(script.Parent.Parent.UI.LevelUpCard)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local LevelUpFx = require(script.Parent.Parent.Vfx.LevelUpFx)
local Library = require(script.Parent.Parent.Vfx.Library)

local EffectsController = {
	Name = "EffectsController",
	Deps = { "UIController", "SfxController" },
}

local SfxController: any

local folder: Folder
local PREPARE = 10 -- seconds after the start: first the world loads

-- S123: the look of a player's level-up (their attribute CosmeticLevelUp; the plain one without it).
local function lookOf(player: Player): CosmeticRules.LevelUpLook
	local id = player:GetAttribute("CosmeticLevelUp")
	return CosmeticRules.levelUpStyle(if type(id) == "string" then Cosmetics.get(id) else nil)
end

function EffectsController.Init(registry: any)
	SfxController = registry.Get("SfxController")
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_Effects"
	folder.Parent = Workspace
end

-- Respawn protection glow (S22) ------------------------------------------------------------------------------

local GLOW = "VaelthornRespawnGlow"

local function hasEffect(model: Model, kind: string): boolean
	for _, entry in EffectStack.decode(model:GetAttribute("Effects"), Workspace:GetServerTimeNow()) do
		if entry.kind == kind then
			return true
		end
	end
	return false
end

local function hasShield(model: Model): boolean
	for _, entry in EffectStack.decode(model:GetAttribute("Effects"), Workspace:GetServerTimeNow()) do
		if entry.kind == "respawnShield" then
			return true
		end
	end
	return false
end

local function addGlow(model: Model, root: BasePart)
	local glow = Instance.new("Part")
	glow.Name = GLOW
	glow.Shape = Enum.PartType.Ball
	glow.Size = Vector3.one * 7
	glow.Color = Color3.fromHex("#FFD86E")
	glow.Material = Enum.Material.ForceField
	glow.Transparency = 0.2
	glow.CanCollide = false
	glow.CanQuery = false
	glow.CanTouch = false
	glow.CastShadow = false
	glow.Massless = true
	glow.CFrame = root.CFrame
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = glow
	weld.Parent = glow
	local light = Instance.new("PointLight")
	light.Color = glow.Color
	light.Range = 10
	light.Brightness = 0.8
	light.Parent = glow
	glow.Parent = model
	TweenService:Create(
		glow,
		TweenInfo.new(0.9, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Transparency = 0.55 }
	):Play()
end

-- S65: Runic Seal runes by character model (cleanup of Library.sealRune).
local SEAL_COLOR = Color3.fromHex("#8FB8FF")
local seals: { [Model]: () -> () } = {}

local function refreshSeals(low: boolean)
	local seen: { [Model]: boolean } = {}
	for _, player in Players:GetPlayers() do
		local model = player.Character
		if model and model.Parent and hasEffect(model, "runeSeal") then
			seen[model] = true
			if not seals[model] then
				seals[model] = Library.sealRune(model, SEAL_COLOR, low)
			end
		end
	end
	for model, cleanup in seals do
		if not seen[model] then
			cleanup()
			seals[model] = nil
		end
	end
end

local function refreshGlows()
	local low = State.Get({ "account", "settings", "quality" }) == "low"
	refreshSeals(low)
	for _, player in Players:GetPlayers() do
		local model = player.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if model and root then
			local glow = model:FindFirstChild(GLOW)
			local wanted = not low and hasShield(model)
			if wanted and not glow then
				addGlow(model, root)
			elseif not wanted and glow then
				glow:Destroy()
			end
		end
	end
end

function EffectsController.Start()
	local glowCheck = 0
	RunService.Heartbeat:Connect(function(dt: number)
		glowCheck += dt
		if glowCheck >= 0.25 then
			glowCheck = 0
			refreshGlows()
		end
	end)
	-- the player's own scene is ready before the level comes
	local function prepare()
		LevelUpFx.prepare(lookOf(Players.LocalPlayer))
	end
	Players.LocalPlayer:GetAttributeChangedSignal("CosmeticLevelUp"):Connect(prepare)
	task.delay(PREPARE, prepare)
	Net.On(
		"LevelUp",
		function(
			player: Player,
			level: number,
			statPoints: number,
			pathPoints: number?,
			fromLevel: number?,
			skillPoints: number?
		)
			if typeof(player) ~= "Instance" or not player:IsA("Player") then
				return
			end
			local model = player.Character
			if model then
				LevelUpFx.play(model, lookOf(player))
			end
			if player == Players.LocalPlayer then
				-- S111: ui.levelup, the old placeholder while it has no sound
				if not SfxController.Ui("ui.levelup") then
					Sounds.play("success")
				end
				-- audyt postac-okno P4: the server spent the points by the direction's plan (StatService.AutoAllocate);
				-- the card then shows no stat chip and one short toast says where they went
				local choice = State.Get({ "character", "autoStats" })
				local before = if type(fromLevel) == "number" then fromLevel else level - 1
				local auto = CharacterPower.autoStats(choice, level)
				LevelUpCard.show({
					level = level,
					from = if type(fromLevel) == "number" then fromLevel else level - 1,
					stat = if auto then 0 elseif type(statPoints) == "number" then statPoints else 0,
					path = if type(pathPoints) == "number" then pathPoints else 0,
					skill = if type(skillPoints) == "number" then skillPoints else 0,
				})
				if auto then
					Toast.push(Text.now("toast.levelUpAuto", { level = level, stat = statPoints }), "success", 5)
				elseif CharacterPower.autoStats(choice, before) then
					-- 2026-12-28: the first level without the plan says so (the points just piled up)
					Toast.push(Text.now("toast.levelUpManual", { level = level, stat = statPoints }), "info", 8)
				end
			end
		end
	)
end

return EffectsController
