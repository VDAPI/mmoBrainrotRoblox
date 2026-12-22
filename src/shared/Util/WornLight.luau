--!strict
-- Marks a PointLight a player carries (worn light, outfit, aura, weapon, pet) for the one limit of them all
-- (Logic/WornLights, applied on every client by Controllers/CosmeticFxController). Every new light on a character or
-- its pet goes through `mark`.

local CollectionService = game:GetService("CollectionService")

local WornLight = {}

WornLight.TAG = "VaelthornWornLight"
WornLight.SLOT = "LightSlot"

-- `slot`: Logic/WornLights.ORDER.
function WornLight.mark(light: PointLight, slot: string)
	light:SetAttribute(WornLight.SLOT, slot)
	CollectionService:AddTag(light, WornLight.TAG)
end

return WornLight
