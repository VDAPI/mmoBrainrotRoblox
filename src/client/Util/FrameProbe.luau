--!strict
-- Dev-only frame blame for the open world walk (docs/zespol/swiat/S1-POMIAR.md, admin /walkperf): the heavy client
-- steps (a controller's tick, a builder's slice, a first-time generation) time themselves here, and on a spike
-- Controllers/WalkPerfController asks which of them ran inside that frame. Off (always, except while /walkperf runs):
-- `start` returns 0 and `stop` returns at once, nothing is kept.
--
--   local t0 = FrameProbe.start()
--   ... the work ...
--   FrameProbe.stop("TownDetail.prepare", t0)

local FrameProbe = {}

FrameProbe.on = false

local CAP = 1024 -- records kept (a ring); a frame never holds this many
local MIN_MS = 1 -- steps shorter than this are left out of the blame line
local SHOWN = 4 -- names in the blame line

local names: { string } = table.create(CAP, "")
local ends: { number } = table.create(CAP, 0)
local costs: { number } = table.create(CAP, 0)
local head = 0

-- os.clock() while on, 0 while off (pass it back to `stop`).
function FrameProbe.start(): number
	return if FrameProbe.on then os.clock() else 0
end

-- Records the step `name` that began at `started` (from `start`).
function FrameProbe.stop(name: string, started: number)
	if started == 0 or not FrameProbe.on then
		return
	end
	local now = os.clock()
	head = head % CAP + 1
	names[head], ends[head], costs[head] = name, now, now - started
end

function FrameProbe.setOn(on: boolean)
	FrameProbe.on = on
	head = 0
	table.clear(names)
	table.clear(ends)
	table.clear(costs)
end

-- The steps that ended within the last `window` seconds, summed per name, the costliest first:
-- "TownDetail.prepare 812 ms, Decor.update 4 ms", nil when nothing above MIN_MS ran.
function FrameProbe.blame(window: number): string?
	local since = os.clock() - window
	local sums: { [string]: number } = {}
	for i = 1, CAP do
		local at = ends[i]
		if at and at >= since then
			local name = names[i]
			sums[name] = (sums[name] or 0) + costs[i]
		end
	end
	local list: { { name: string, ms: number } } = {}
	for name, seconds in sums do
		local ms = seconds * 1000
		if ms >= MIN_MS then
			table.insert(list, { name = name, ms = ms })
		end
	end
	if #list == 0 then
		return nil
	end
	table.sort(list, function(a, b)
		return a.ms > b.ms
	end)
	local parts = {}
	for i = 1, math.min(#list, SHOWN) do
		table.insert(parts, string.format("%s %.0f ms", list[i].name, list[i].ms))
	end
	return table.concat(parts, ", ")
end

return FrameProbe
