--!strict
-- Open world S1 measurement (docs/zespol/swiat/S1-POMIAR.md): the pure part of the two dev measurements.
--   * startupLine: the one "[S1 pomiar]" summary World/WorldBuilder logs once every map stands (startup build,
--     background build, per-map seconds and parts, terrain work, the longest run without a pause, memory).
--   * walk: the client's walk sampler (Controllers/WalkPerfController, admin /walkperf): frame times, spikes over
--     SPIKE_MS with the position, one row per second (FPS, memory, parts streamed in), and the summary lines.
-- No Roblox API: the callers pass the numbers in.

local WorldPerf = {}

WorldPerf.PREFIX = "[S1 pomiar]"
WorldPerf.SPIKE_MS = 50 -- a frame longer than this is a spike (logged with the position)
WorldPerf.MAX_FRAMES = 60 * 60 * 15 -- frame times kept for the percentiles (15 min at 60 FPS); later frames only count
WorldPerf.MAX_SPIKES = 200 -- spikes kept with their position (the count goes on)
WorldPerf.SPIKES_SHOWN = 10 -- the worst spikes printed in the summary
WorldPerf.ROWS_EVERY = 5 -- the summary prints every n-th per-second row

-- Value at fraction `p` (0..1) of an ascending list (nearest rank); 0 for an empty list.
function WorldPerf.percentile(sorted: { number }, p: number): number
	local n = #sorted
	if n == 0 then
		return 0
	end
	local i = math.clamp(math.ceil(p * n), 1, n)
	return sorted[i]
end

local function s2(seconds: number): string
	return string.format("%.2f s", seconds)
end

-- Startup ----------------------------------------------------------------------------------------------------------

export type MapRow = {
	id: string,
	seconds: number, -- seconds of work of the map's build
	waited: number, -- seconds it waited for frames between its slices of work
	parts: number,
	terrain: number, -- terrain work seconds (World/TerrainWriter, without pauses)
	late: boolean, -- built in the background (Data/Maps buildLate)
}

-- What one step of the build (a map, the filler, the passes...) cost.
export type Work = {
	work: number, -- seconds the server worked on it
	waited: number, -- seconds the build waited for frames meanwhile
	pauses: number,
	longest: number, -- seconds of the longest run without a pause
	terrain: number, -- of `work`: terrain blocks (voxels and WriteVoxels)
	write: number, -- of `terrain`: WriteVoxels alone
	blocks: number,
}

-- "duskwood: 21.30 s of work + 64.10 s of waiting = 85.40 s (249 ms of work per second; terrain ...)".
function WorldPerf.workLine(name: string, w: Work): string
	local all = w.work + w.waited
	return string.format(
		"%s: %s of work + %s of waiting = %s (%d ms of work per second; terrain %s, WriteVoxels %s of it, %d blocks; %d pauses, longest run %.0f ms)",
		name,
		s2(w.work),
		s2(w.waited),
		s2(all),
		if all > 0 then math.floor(w.work / all * 1000 + 0.5) else 0,
		s2(w.terrain),
		s2(w.write),
		w.blocks,
		w.pauses,
		w.longest * 1000
	)
end

export type Startup = {
	proto: boolean, -- the open world (always true since 2026-12-17; kept for the log line's shape)
	mode: string, -- server mode (world, arena, ...)
	startup: number, -- seconds of WorldBuilder.build (before the services start)
	late: number, -- seconds of WorldBuilder.buildLate (in the background, pauses included)
	lateWork: number, -- the work among them
	ready: number, -- seconds from the start of build to the last map built
	terrain: number, -- terrain work seconds of every map
	blocks: number, -- terrain blocks written
	longest: { seconds: number, map: string }, -- longest run without a pause
	memory: number?, -- Stats:GetTotalMemoryUsageMb()
	tags: { { name: string, mb: number } }, -- Stats:GetMemoryUsageMbForTag, the tags that answered
	maps: { MapRow },
}

-- The one summary line (maps sorted by seconds, slowest first).
function WorldPerf.startupLine(r: Startup): string
	local parts = 0
	local maps = table.clone(r.maps)
	table.sort(maps, function(a, b)
		if a.seconds ~= b.seconds then
			return a.seconds > b.seconds
		end
		return a.id < b.id
	end)
	local rows = {}
	for _, m in maps do
		parts += m.parts
		table.insert(
			rows,
			string.format(
				"%s%s %.2f s work + %.2f s wait %d p (terrain %.2f s)",
				m.id,
				if m.late then "*" else "",
				m.seconds,
				m.waited,
				math.floor(m.parts),
				m.terrain
			)
		)
	end
	local memory = if r.memory then string.format("%d MB", math.floor(r.memory + 0.5)) else "?"
	local tags = {}
	for _, t in r.tags do
		table.insert(tags, string.format("%s %d", t.name, math.floor(t.mb + 0.5)))
	end
	if #tags > 0 then
		memory ..= ` ({table.concat(tags, ", ")})`
	end
	return string.format(
		"%s proto=%s mode=%s | startup %s, background %s (work %s), all built %s after start | terrain %s in %d blocks | longest run %s (%s) | memory %s | %d maps, %d parts | %s",
		WorldPerf.PREFIX,
		if r.proto then "on" else "off",
		r.mode,
		s2(r.startup),
		s2(r.late),
		s2(r.lateWork),
		s2(r.ready),
		s2(r.terrain),
		math.floor(r.blocks),
		s2(r.longest.seconds),
		if r.longest.map == "" then "-" else r.longest.map,
		memory,
		#maps,
		math.floor(parts),
		table.concat(rows, ", ")
	)
end

-- Walk sampler -----------------------------------------------------------------------------------------------------

export type Spike = { ms: number, t: number, x: number, y: number, z: number, who: string? }
export type Row = { t: number, fps: number, memory: number, parts: number, instances: number, x: number, z: number }

export type Walk = {
	frames: { number }, -- frame times (seconds), up to MAX_FRAMES
	count: number, -- every frame seen
	time: number, -- seconds of frames seen
	spikes: { Spike }, -- up to MAX_SPIKES
	spikeCount: number,
	rows: { Row },
	distance: number, -- studs between the per-second positions
}

function WorldPerf.newWalk(): Walk
	return { frames = {}, count = 0, time = 0, spikes = {}, spikeCount = 0, rows = {}, distance = 0 }
end

-- One frame of `dt` seconds at (x, y, z), `t` seconds since the start. True when it was kept as a spike.
function WorldPerf.frame(w: Walk, dt: number, t: number, x: number, y: number, z: number): boolean
	w.count += 1
	w.time += dt
	if #w.frames < WorldPerf.MAX_FRAMES then
		table.insert(w.frames, dt)
	end
	if dt * 1000 > WorldPerf.SPIKE_MS then
		w.spikeCount += 1
		if #w.spikes < WorldPerf.MAX_SPIKES then
			table.insert(w.spikes, { ms = dt * 1000, t = t, x = x, y = y, z = z })
			return true
		end
	end
	return false
end

-- What ran in the frame of the spike `frame` just kept (it returned true): client Util/FrameProbe's line,
-- "TownDetail.prepare 812 ms, Decor.update 4 ms"; the summary prints it after the spike.
function WorldPerf.blame(w: Walk, who: string)
	local last = w.spikes[#w.spikes]
	if last then
		last.who = who
	end
end

-- The per-second row.
function WorldPerf.row(w: Walk, row: Row)
	local last = w.rows[#w.rows]
	if last then
		w.distance += math.sqrt((row.x - last.x) ^ 2 + (row.z - last.z) ^ 2)
	end
	table.insert(w.rows, row)
end

local function range(rows: { Row }, key: string): (number, number, number)
	local lo, hi, last = math.huge, -math.huge, 0
	for _, r in rows do
		local v = (r :: any)[key] :: number
		lo, hi, last = math.min(lo, v), math.max(hi, v), v
	end
	if #rows == 0 then
		return 0, 0, 0
	end
	return math.floor(lo), math.floor(hi), math.floor(last)
end

-- The summary printed when the sampler stops: a headline, the worst spikes, every ROWS_EVERY-th second.
function WorldPerf.summary(w: Walk, proto: boolean): { string }
	local sorted = table.clone(w.frames)
	table.sort(sorted)
	-- FPS percentiles from frame times: p5 FPS is the frame time at p95
	local p50 = WorldPerf.percentile(sorted, 0.5)
	local p95 = WorldPerf.percentile(sorted, 0.95)
	local fps50 = if p50 > 0 then 1 / p50 else 0
	local fps5 = if p95 > 0 then 1 / p95 else 0
	local avg = if w.time > 0 then w.count / w.time else 0
	local memLo, memHi, memLast = range(w.rows, "memory")
	local partLo, partHi, partLast = range(w.rows, "parts")
	local lines = {
		string.format(
			"%s walk proto=%s: %.0f s, %d frames, %.0f studs walked | FPS p50 %.0f, p5 %.0f, mean %.0f | frame max %.0f ms | spikes > %d ms: %d",
			WorldPerf.PREFIX,
			if proto then "on" else "off",
			w.time,
			w.count,
			w.distance,
			fps50,
			fps5,
			avg,
			(sorted[#sorted] or 0) * 1000,
			WorldPerf.SPIKE_MS,
			w.spikeCount
		),
		string.format(
			"%s memory %d..%d MB (last %d) | parts streamed in %d..%d (last %d)",
			WorldPerf.PREFIX,
			memLo,
			memHi,
			memLast,
			partLo,
			partHi,
			partLast
		),
	}
	local worst = table.clone(w.spikes)
	table.sort(worst, function(a, b)
		return a.ms > b.ms
	end)
	for i = 1, math.min(#worst, WorldPerf.SPIKES_SHOWN) do
		local s = worst[i]
		table.insert(
			lines,
			string.format("%s spike %.0f ms at %.0f s, (%.0f, %.0f, %.0f)", WorldPerf.PREFIX, s.ms, s.t, s.x, s.y, s.z)
				.. (if s.who then ` | {s.who}` else "")
		)
	end
	for i, r in w.rows do
		if i % WorldPerf.ROWS_EVERY == 0 or i == #w.rows then
			table.insert(
				lines,
				string.format(
					"%s %4.0f s  fps %3.0f  mem %d MB  parts %d  instances %d  at (%.0f, %.0f)",
					WorldPerf.PREFIX,
					r.t,
					r.fps,
					math.floor(r.memory),
					math.floor(r.parts),
					math.floor(r.instances),
					r.x,
					r.z
				)
			)
		end
	end
	return lines
end

return table.freeze(WorldPerf)
