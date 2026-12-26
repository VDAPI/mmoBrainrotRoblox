--!strict
-- 2026-12-24 (perf/budowa): how hard the server works on the world it builds in the background (World/WorldBuilder)
-- and which map comes next. Numbers: Config.WorldBuild. Pure (tests/buildpace.spec).
--
--   * mode: "empty" nobody plays (big slices), "play" somebody plays (small ones), "wanted" somebody waits for ground
--     that is not there yet: a character saved on an unbuilt map, a player by the closed edge of the built world;
--   * rest: a run longer than its slice (one engine call cannot be split) is paid back in idle frames, so the load per
--     second stays near slice x frames whatever the steps' sizes;
--   * next: the map a character waits for, then the one nearest to a player, then the plain order (nearest to the city
--     first). Only the order depends on the players: every map writes its own columns (tests/buildpace.spec), so the
--     finished world is the same in any order.

local BuildPace = {}

export type Mode = "empty" | "play" | "wanted"
export type Numbers = { slice: { empty: number, play: number, wanted: number }, maxRest: number }
export type Point = { x: number, z: number }
export type Rect = { x1: number, z1: number, x2: number, z2: number }

function BuildPace.mode(players: number, waiting: boolean, near: boolean): Mode
	-- 2026-12-26: nobody in the world yet and one waits at the loading screen (a fresh server's first player): full speed
	if players > 0 and (waiting or near) then
		return "wanted"
	end
	return if players > 0 then "play" else "empty"
end

-- Frames to rest after a run of `run` seconds with a slice of `slice` seconds.
function BuildPace.rest(run: number, slice: number, maxRest: number): number
	return math.clamp(math.floor(run / slice), 1, math.max(1, maxRest))
end

-- Distance from a point to a rectangle (0 inside).
function BuildPace.distance(p: Point, r: Rect): number
	local dx = math.max(r.x1 - p.x, 0, p.x - r.x2)
	local dz = math.max(r.z1 - p.z, 0, p.z - r.z2)
	return math.sqrt(dx * dx + dz * dz)
end

-- The map of `ids` to build next (nil: none left). `waiting`: characters waiting per map id. `home`: the point the
-- order starts from while no player stands in the world. A map without a rectangle comes last.
-- `wanted` (2026-12-26): maps somebody will walk into next (a player in one of their caves): before the merely near.
function BuildPace.next(
	ids: { string },
	rects: { [string]: Rect },
	waiting: { [string]: number },
	players: { Point },
	home: Point,
	wanted: { [string]: boolean }?
): string?
	local from: { Point } = if #players > 0 then players else { home }
	local best: string? = nil
	local bestWaiting, bestDistance = 0, math.huge
	for _, id in ids do
		local w = (waiting[id] or 0) + (if wanted and wanted[id] then 0.5 else 0)
		local rect = rects[id]
		local d = math.huge
		if rect then
			for _, p in from do
				d = math.min(d, BuildPace.distance(p, rect))
			end
		end
		local first = best == nil
			or w > bestWaiting
			or (w == bestWaiting and (d < bestDistance or (d == bestDistance and id < (best :: string))))
		if first then
			best, bestWaiting, bestDistance = id, w, d
		end
	end
	return best
end

-- Work per second of server time (0..1) and seconds a build of `work` seconds takes with slices of `slice` seconds,
-- when a frame without the build takes `frame` seconds of the server's thread and frames come at most every
-- `beat` seconds.
function BuildPace.forecast(work: number, slice: number, frame: number, beat: number): (number, number)
	local period = math.max(beat, frame + slice)
	return slice / period, work * period / slice
end

return BuildPace
