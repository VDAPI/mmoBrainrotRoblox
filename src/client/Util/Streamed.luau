--!strict
-- 2026-12-25 (lagi, memory test on save 815): with streaming an instance that leaves the client loses its parent and the
-- same instance may come back later, with everything this client put into it. A controller that forgets such an instance
-- must take its own pieces and connections off it, or every visit leaves another set behind.

local Streamed = {}

-- Runs `gone` once when `instance` leaves the game, after disconnecting `links`. Returns the same clean up, to run it
-- sooner; it never runs twice.
function Streamed.untilGone(instance: Instance, links: { RBXScriptConnection }, gone: () -> ()): () -> ()
	local done = false
	local watches: { RBXScriptConnection } = {}
	local function finish()
		if done then
			return
		end
		done = true
		for _, watch in watches do
			watch:Disconnect()
		end
		for _, link in links do
			link:Disconnect()
		end
		gone()
	end
	watches[1] = instance.AncestryChanged:Connect(function()
		if not instance:IsDescendantOf(game) then
			finish()
		end
	end)
	watches[2] = instance.Destroying:Connect(finish)
	if not instance:IsDescendantOf(game) then
		finish() -- it left while its owner was still waiting for its parts
	end
	return finish
end

return Streamed
