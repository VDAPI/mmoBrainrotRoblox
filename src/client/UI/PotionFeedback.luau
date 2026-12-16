--!strict
-- walka-E: what the HUD shows after a potion (ItemController hears the server's "PotionDrunk"): the slot's flash and
-- small "A" (Hud/PotionBar), the bar's flash and "+N" by the portrait (Hud/init). One signal, no loop.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local PotionFeedback = {
	-- (resource: "hp" | "mana" | "energy", restored: number, auto: boolean)
	Drunk = Signal.new(),
}

-- Listens to `Drunk`; returns a function that stops listening. Put THAT function in a Fusion scope, never the
-- Signal's connection: Fusion 0.3 (whichLivesLonger) reads `[1]` of every table in a scope, and a Signal connection
-- errors on unknown keys ("Attempt to get Connection::1"), which broke the whole HUD build (2026-12-16).
function PotionFeedback.onDrunk(fn: (resource: string, restored: number, auto: boolean) -> ()): () -> ()
	local connection = PotionFeedback.Drunk:Connect(fn)
	return function()
		connection:Disconnect()
	end
end

return PotionFeedback
