--!strict
-- walka-E: what the HUD shows after a potion (ItemController hears the server's "PotionDrunk"): the slot's flash and
-- small "A" (Hud/PotionBar), the bar's flash and "+N" by the portrait (Hud/init). One signal, no loop.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local PotionFeedback = {
	-- (resource: "hp" | "mana" | "energy", restored: number, auto: boolean)
	Drunk = Signal.new(),
}

return PotionFeedback
