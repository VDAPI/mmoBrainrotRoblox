--!strict
-- Owner 2026-12-11: the Cloak of Luring is used, not left running: one use (key "lure" = V, the HUD button in the
-- Auto popover, the round touch button) asks LureUse, which pulls every ordinary monster around onto the player. The
-- server answers with a toast ("pulled N" / "nothing near"); an error (no time, a block, the cooldown) shows here.
-- The cooldown's end is the state branch `lure.readyAt` (os.time()).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local Net = require(ReplicatedStorage.Shared.Net)
local RequestGuard = require(ReplicatedStorage.Shared.Logic.RequestGuard)
local Sounds = require(script.Parent.Sounds)
local State = require(script.Parent.State)
local Text = require(script.Parent.Text)
local Toast = require(script.Parent.Components.Toast)

local LureUse = {}

local busy = false

-- Whether the account has cloak time now (the key does nothing without it, not even a toast).
function LureUse.has(): boolean
	local state = Fusion.peek(State.Value({ "account", "lure" }))
	return type(state) == "table" and Lure.left(state, Workspace:GetServerTimeNow()) > 0
end

-- Seconds until the next use may pull (0 = ready), from a state branch `lure` value and the server time.
function LureUse.wait(runtime: any, now: number): number
	local readyAt = if type(runtime) == "table" and type(runtime.readyAt) == "number" then runtime.readyAt else 0
	return math.max(0, math.ceil(readyAt - now))
end

function LureUse.use()
	if busy then
		return
	end
	busy = true
	task.spawn(function()
		local ok, err = Net.Invoke("LureUse")
		busy = false
		if ok then
			Sounds.play("levelUp")
		elseif not RequestGuard.isSilent(err) then
			Sounds.play("error")
			Toast.push(Text.now(err or "error.internal"), "error")
		end
	end)
end

return LureUse
