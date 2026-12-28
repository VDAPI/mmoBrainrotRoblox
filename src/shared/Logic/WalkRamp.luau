--!strict
-- 2026-12-28 (test of levels 1-20): which stair ramps of the models get a thin slab flush with their slope, so the
-- automatic walks find the way up them. A WedgePart that other collision pieces overlap (the low walls beside a stair)
-- is missing from the navmesh; a tilted Part in the same place is not. Plain numbers (runs in Lune); Util/TownModels
-- builds the slab.

local WalkRamp = {}

WalkRamp.THICK = 1
local MIN_WIDTH = 4 -- studs: the walks' agent (Config.Nav.agentRadius 2) does not fit on a narrower one
local MIN_RISE = 1 -- lower ones are a step the agent takes anyway
local MAX_SLOPE = 1.05 -- rise / run: steeper than 45 degrees is a wall, not a stair

function WalkRamp.needsSlab(width: number, rise: number, run: number): boolean
	return width >= MIN_WIDTH and rise >= MIN_RISE and run > 0 and rise / run <= MAX_SLOPE
end

-- The slope's angle (radians) and the slab's length along it (exactly the slope's: its ends make no lip to trip on).
function WalkRamp.slope(rise: number, run: number): (number, number)
	return math.atan2(rise, run), math.sqrt(rise * rise + run * run)
end

return WalkRamp
