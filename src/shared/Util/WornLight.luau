--!strict
-- Marks a PointLight a player carries (worn light, outfit, aura, weapon, pet, mount) for the one limit of them all
-- (Logic/WornLights, applied on every client by Controllers/CosmeticFxController). Every new light on a character or
-- its pet or mount goes through `mark`.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local WornLight = {}

WornLight.TAG = "VaelthornWornLight"
WornLight.SLOT = "LightSlot"

-- `slot`: Logic/WornLights.ORDER.
function WornLight.mark(light: PointLight, slot: string)
	light:SetAttribute(WornLight.SLOT, slot)
	CollectionService:AddTag(light, WornLight.TAG)
end

-- The character that carries `item`: the one a pet belongs to (OwnerId on its model), else the model with a root over it
-- (a weapon's own model is skipped, and so are a mount and its gear, whose imports bring a root of their own).
function WornLight.carrier(item: Instance): Instance?
	local at = item.Parent
	while at and at ~= Workspace do
		if at:IsA("Model") then
			local owner = at:GetAttribute("OwnerId")
			if type(owner) == "number" then
				local player = Players:GetPlayerByUserId(owner)
				return if player and player.Character then player.Character else at
			elseif
				at:FindFirstChild("HumanoidRootPart")
				and not at:GetAttribute("MountId")
				and not at:GetAttribute("VaelthornGear")
			then
				return at
			end
		end
		at = at.Parent
	end
	return nil
end

-- How many of the lights `character` carries shine now (on the client: after the limit).
function WornLight.shining(character: Instance): number
	local n = 0
	for _, item in CollectionService:GetTagged(WornLight.TAG) do
		if item:IsA("PointLight") and item.Enabled and WornLight.carrier(item) == character then
			n += 1
		end
	end
	return n
end

return WornLight
