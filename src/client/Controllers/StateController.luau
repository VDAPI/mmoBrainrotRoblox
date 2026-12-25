--!strict
-- Receives the replicated player state (snapshot + batched diffs) and feeds UI/State.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Log = require(ReplicatedStorage.Shared.Util.Log)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)

local log = Log.new("StateController")

local StateController = {
	Name = "StateController",
	Last = true, -- the snapshot comes in once every other controller listens (Util/Loader)
}

-- If no snapshot arrived by then (e.g. it was fired before we listened, or the server was still building the
-- world and had no profile for us yet), ask again, every few seconds until one arrives. A long server start
-- (big city, open world prototype) can take well over 30 s, so a single retry is not enough.
local SNAPSHOT_RETRY_SECONDS = 5
local SNAPSHOT_RETRY_MAX_SECONDS = 10

function StateController.Start()
	Net.On("StateSnapshot", function(snapshot: any)
		State.ApplySnapshot(snapshot)
		log:debug("snapshot received (phase %s)", tostring(State.Get({ "session", "phase" })))
	end)
	Net.On("StateDiff", function(diffs: any)
		if not State.HasSnapshot() then
			return -- diffs before the first snapshot are meaningless; the snapshot carries them
		end
		local ok, err = pcall(function()
			State.ApplyDiffs(diffs)
		end)
		if not ok then
			log:warn("failed to apply diffs (%s), requesting a snapshot", tostring(err))
			Net.Send("RequestSnapshot")
		end
	end)

	task.spawn(function()
		local wait = SNAPSHOT_RETRY_SECONDS
		while true do
			task.wait(wait)
			if State.HasSnapshot() then
				return
			end
			Net.Send("RequestSnapshot")
			wait = math.min(wait + 1, SNAPSHOT_RETRY_MAX_SECONDS)
		end
	end)
end

return StateController
