--!strict
-- Owner 2026-12-11: the Cloak of Luring key (Data/Keybinds "lure", V by default): one press pulls every ordinary
-- monster around onto the player (UI/LureUse, LureService). Without cloak time the key does nothing.

local UserInputService = game:GetService("UserInputService")

local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local LureUse = require(script.Parent.Parent.UI.LureUse)
local State = require(script.Parent.Parent.UI.State)

local LureController = {
	Name = "LureController",
	Deps = {},
}

function LureController.Init(_registry) end

function LureController.Start()
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed or State.Get({ "session", "phase" }) ~= "playing" then
			return
		end
		if Keybinds.is(input.KeyCode, "lure") and LureUse.has() then
			LureUse.use()
		end
	end)
end

return LureController
