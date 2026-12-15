--!strict
-- Audit "Jaskinie" P4 (owner 2026-12-15): the rope back in the deepest room of every cave (World/CaveLayout, tag
-- "CaveShortcut"): a prompt "Climb · Rope to the entrance" on it; the server (TravelService.useCaveShortcut) checks the
-- distance and the PvP fight and takes the player to the cave's respawn point by the entrance (one way).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CaveRooms = require(ReplicatedStorage.Shared.Logic.CaveRooms)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Text = require(script.Parent.Parent.UI.Text)

local CaveShortcutController = {
	Name = "CaveShortcutController",
}

local scope = Fusion.scoped(Fusion)
local busy = false

local function decorate(model: Instance)
	task.spawn(function()
		local rope = model:WaitForChild("Rope", 30)
		if not rope or not rope:IsA("BasePart") or rope:FindFirstChildOfClass("ProximityPrompt") then
			return
		end
		local prompt = Instance.new("ProximityPrompt")
		Keybinds.bindPrompt(prompt, "interact")
		prompt.HoldDuration = 0
		prompt.MaxActivationDistance = CaveRooms.SHORTCUT_RANGE
		prompt.RequiresLineOfSight = false
		local function refresh()
			prompt.ActionText = Text.now("caveshortcut.action")
			prompt.ObjectText = Text.now("caveshortcut.object")
		end
		refresh()
		local observer = scope:Observer(Text.Lang):onChange(refresh)
		model.Destroying:Connect(observer)
		prompt.Triggered:Connect(function()
			if busy then
				return
			end
			busy = true
			task.spawn(function()
				local ok, err = Net.Invoke("UseCaveShortcut")
				busy = false
				if not ok then
					NetCall.fail(err)
				end
			end)
		end)
		prompt.Parent = rope
	end)
end

function CaveShortcutController.Start()
	for _, model in CollectionService:GetTagged("CaveShortcut") do
		decorate(model)
	end
	CollectionService:GetInstanceAddedSignal("CaveShortcut"):Connect(decorate)
end

return CaveShortcutController
