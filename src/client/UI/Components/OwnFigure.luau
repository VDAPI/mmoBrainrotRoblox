--!strict
-- A still copy of the local character for a ViewportFrame (the equipment column's figure, the HUD portrait's bust):
-- cut out of CharacterWindow/GearPreview 2026-12-25.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CosmeticLook = require(ReplicatedStorage.Shared.Util.CosmeticLook)
local MountLook = require(ReplicatedStorage.Shared.Util.MountLook)

local OwnFigure = {}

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
function OwnFigure.clone(): Model?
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

return OwnFigure
