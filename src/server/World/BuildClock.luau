--!strict
-- 2026-12-24 (perf/budowa): the clock of the world build. The build waits for frames between its slices of work, so
-- `os.clock` counts mostly waiting; `BuildClock.now` stands still during those waits: a difference of two readings is
-- the work done between them. The writers and layouts time themselves with it; World/WorldBuilder logs both numbers.
-- One build runs at a time (WorldBuilder.rebuild refuses while the background build runs), so one clock is enough.

local BuildClock = {}

BuildClock.waited = 0 -- seconds waited for frames since the server started
BuildClock.pauses = 0 -- pauses made

function BuildClock.now(): number
	return os.clock() - BuildClock.waited
end

-- Waits `frames` frames.
function BuildClock.rest(frames: number)
	local from = os.clock()
	for _ = 1, frames do
		task.wait()
	end
	BuildClock.waited += os.clock() - from
	BuildClock.pauses += 1
end

return BuildClock
