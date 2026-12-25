--!strict
-- 2026-12-25 (the client of a loaded laptop died at 95 % of the loading screen: "Script timeout: exhausted allowed
-- execution time"): the game's start in short slices. Some 1800 modules load at the start, and Roblox kills a script
-- that runs too long without a pause. `Pace.tick()` gives the frame away once BUDGET seconds of work have piled up
-- since the last pause: Util/Loader calls it after every module and Init, and the modules that hold up the longest
-- chains (MODULES of tests/pace.spec) call it before they return. A module may pause while it loads: whoever requires
-- it waits. Outside Roblox (Lune) it does nothing.

local Pace = {}

Pace.BUDGET = 0.05

-- Called after every pause with the number of pauses so far (the client tells the loading screen that it lives).
Pace.onPause = nil :: ((count: number) -> ())?

local wait: (() -> ())? = if type(task) == "table" then task.wait :: any else nil
local last = os.clock()
local count = 0

-- A pause when more than `budget` (default BUDGET) seconds passed since the last one.
function Pace.tick(budget: number?)
	if not wait or os.clock() - last < (budget or Pace.BUDGET) or not coroutine.isyieldable() then
		return
	end
	wait()
	last = os.clock()
	count += 1
	if Pace.onPause then
		Pace.onPause(count)
	end
end

return Pace
