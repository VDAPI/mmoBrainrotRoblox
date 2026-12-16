--!strict
-- How long the arena queue usually takes (audit arena_mecz P5, 2026-12-15), pure: the queue says "usually about N min"
-- instead of the rating window ("rating ±300" told the player nothing). ArenaService keeps one Samples table per
-- server: every offer (local or global) records how long its tickets waited; the estimate is the mean of the mode's
-- last Data/Arena.WAIT.samples waits not older than WAIT.maxAge s, or the mode's typical<mode> while this server has
-- fewer than WAIT.minSamples of them. Past WAIT.wideAfter s in the global queue the line says "searching wider".

local Arena = require("../Data/Arena")

local WAIT = Arena.WAIT

export type Sample = { at: number, wait: number }
export type Samples = { [string]: { Sample } } -- mode id -> the newest last

local ArenaWait = {}

function ArenaWait.new(): Samples
	return {}
end

-- The mode's fixed guess (s), from the means the queue had before (Data/Arena.WAIT.typical<mode>).
function ArenaWait.typical(mode: string): number
	local value = (WAIT :: any)[`typical{mode}`]
	return if type(value) == "number" then value else WAIT.typical1v1
end

-- Records one wait of `mode` (s) at `now`; keeps the newest WAIT.samples. Changes `samples` in place.
function ArenaWait.record(samples: Samples, mode: string, wait: number, now: number)
	if type(wait) ~= "number" or wait ~= wait or wait < 0 then
		return
	end
	local list = samples[mode]
	if not list then
		list = {}
		samples[mode] = list
	end
	table.insert(list, { at = now, wait = wait })
	while #list > WAIT.samples do
		table.remove(list, 1)
	end
end

-- The usual wait of `mode` now (s): the mean of the fresh samples, or the typical guess.
function ArenaWait.estimate(samples: Samples, mode: string, now: number): number
	local list = samples[mode]
	local sum, n = 0, 0
	if list then
		for _, s in list do
			if now - s.at <= WAIT.maxAge then
				sum += s.wait
				n += 1
			end
		end
	end
	if n < WAIT.minSamples then
		return ArenaWait.typical(mode)
	end
	return sum / n
end

-- Whole minutes for the line "usually about N min": rounded, at least 1.
function ArenaWait.minutes(seconds: number): number
	return math.max(1, math.floor(seconds / 60 + 0.5))
end

-- Whether a ticket that waited `waited` s in the global queue now searches wider (the line says so).
function ArenaWait.wide(waited: number): boolean
	return waited >= WAIT.wideAfter
end

return ArenaWait
