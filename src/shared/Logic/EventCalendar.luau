--!strict
-- The event calendar (audit R01 P1/P2, owner 2026-12-15): every wall-clock event of the world in one sorted list,
-- computed from the clock alone (Util/Clock.now passed in), the same on every server and client:
--   * world events (S101): at Data/WorldEvents.schedule.minute of the hours each kind has (`schedule.hours`, owner
--     2026-12-27: the Invasion every 4 h; `kindOf`), a start whose window (warning + the longest kind) meets the world boss
--     (startsAt - its last warning .. endsAt) or a wall-clock event that blocks world events (the Blood Moon with its
--     quiet time, Logic/Schedule.blocking) is skipped; WorldEventService runs exactly these starts;
--   * the world boss (Logic/WorldBoss), the Blood Moon and the Champion's Tournament (Logic/Schedule over
--     Data/ScheduledEvents), the wandering merchant (Logic/WanderingMerchant).
-- Audit R01 P8: a world boss occurrence that already ended on this server (killed or gone: `done[id]`) no longer
-- blocks the world events after it (WorldBossService passes its own `finished`, the HUD the ones it saw end).
-- Pure (Lune): tests/eventcalendar.spec.

local Data = require("../Data/WorldEvents")
local Schedule = require("./Schedule")
local ScheduledEvents = require("../Data/ScheduledEvents")
local WanderingMerchant = require("./WanderingMerchant")
local WorldBoss = require("./WorldBoss")
local WorldEvents = require("./WorldEvents")

local HOUR = 3600
local DAY = 86400

export type Key = "invasion" | "champion" | "worldboss" | "bloodmoon" | "tourney" | "merchant"

-- One calendar line. `map` / `x` / `z` (map-relative) where the place is known in advance (the boss's barrow, the
-- merchant's spot), `placeKey` the Locale key of the place; a world event's ground is picked at its warning, so the
-- HUD adds it from the `worldEvent` branch. `slot` = the world event's hour index (EventCalendar.slotStart).
export type Entry = {
	key: Key,
	glyph: string,
	nameKey: string,
	startsAt: number,
	endsAt: number,
	map: string?,
	x: number?,
	z: number?,
	placeKey: string?,
	slot: number?,
}

local EventCalendar = {}

-- Glyphs of the lines (the world event kinds carry their own in Data/WorldEvents).
EventCalendar.GLYPH = table.freeze({ worldboss = "❖", bloodmoon = "◐", tourney = "★", merchant = "◉" })

-- 2026-12-24: the hudicons name (Logic/UiArt.hudIcon) of a line by its key; the glyphs above stand in for it.
EventCalendar.ART = table.freeze({
	worldboss = "md_boss",
	bloodmoon = "md_moon",
	tourney = "md_tourney",
	merchant = "wagon",
	invasion = "md_event",
	champion = "hunt",
} :: { [string]: string })

-- World event slots (audit R01 P2) -------------------------------------------------------------------------------

-- The start of slot `index` (one per UTC hour, at schedule.minute).
function EventCalendar.slotStart(index: number): number
	return index * HOUR + Data.schedule.minute * 60
end

-- The slot whose start is at or before `t`.
function EventCalendar.slotAt(t: number): number
	return math.floor((t - Data.schedule.minute * 60) / HOUR)
end

-- The kind of slot `index` by its local hour, nil when nothing starts in it; the same everywhere.
function EventCalendar.kindOf(index: number): WorldEvents.KindId?
	local s = Data.schedule
	local t = EventCalendar.slotStart(index)
	local hour = math.floor((t + Schedule.utcOffset(t, s.tz) * HOUR) / HOUR) % 24
	for _, kind in Data.order do
		local h = (s.hours :: any)[kind]
		if h and hour % h.every == h.from then
			return kind :: any
		end
	end
	return nil
end

-- Whether a world boss occurrence's window [startsAt - last warning, endsAt] meets [from, to); one ended on this
-- server (`done[id]`) never does (audit R01 P8).
function EventCalendar.bossBlocks(from: number, to: number, done: { [string]: boolean }?): boolean
	local s = WorldBoss.Data.schedule
	local near = s.warn[#s.warn] or 0
	local timeLimit = WorldBoss.def().timeLimit
	for _, occ in WorldBoss.list(from - timeLimit - 1, to + near + 1) do
		if not (done and done[occ.id]) and occ.startsAt - near < to and occ.endsAt > from then
			return true
		end
	end
	return false
end

-- The window a start at `startsAt` needs free: from its warning to the end of the longest kind.
function EventCalendar.slotWindow(startsAt: number): (number, number)
	local from = startsAt - Data.schedule.warn
	return from, from + WorldEvents.window(true)
end

-- Whether slot `index` is skipped: its window meets the world boss or a wall-clock event that blocks world events.
function EventCalendar.slotBlocked(index: number, done: { [string]: boolean }?): boolean
	local from, to = EventCalendar.slotWindow(EventCalendar.slotStart(index))
	if Schedule.blocking(ScheduledEvents.list, from, to) then
		return true
	end
	return EventCalendar.bossBlocks(from, to, done)
end

-- The first slot from `index` on in which a kind starts.
function EventCalendar.withKind(index: number): number
	for i = index, index + 48 do
		if EventCalendar.kindOf(i) then
			return i
		end
	end
	return index
end

-- The first slot from `t` on (its start not passed) that is not skipped: the server's next start (WorldEventService
-- runs the same rule with its live blockers).
function EventCalendar.nextSlot(t: number, done: { [string]: boolean }?): number
	local index = EventCalendar.slotAt(t)
	if EventCalendar.slotStart(index) < t then
		index += 1
	end
	for _ = 1, 24 * 8 do
		if EventCalendar.kindOf(index) and not EventCalendar.slotBlocked(index, done) then
			return index
		end
		index += 1
	end
	return index
end

-- The list ------------------------------------------------------------------------------------------------------

local function worldEventEntries(out: { Entry }, from: number, to: number, done: { [string]: boolean }?)
	local longest = WorldEvents.window(false)
	for index = EventCalendar.slotAt(from - longest), EventCalendar.slotAt(to) do
		local startsAt = EventCalendar.slotStart(index)
		local kind = EventCalendar.kindOf(index)
		local def = if kind then WorldEvents.kindOf(kind) else nil
		if def and startsAt < to and startsAt + def.duration > from and not EventCalendar.slotBlocked(index, done) then
			table.insert(out, {
				key = def.id,
				glyph = def.glyph,
				nameKey = def.nameKey,
				startsAt = startsAt,
				endsAt = startsAt + def.duration,
				slot = index,
			})
		end
	end
end

local function worldBossEntries(out: { Entry }, from: number, to: number, done: { [string]: boolean }?)
	local spot = WorldBoss.spot()
	for _, occ in WorldBoss.list(from - WorldBoss.def().timeLimit, to) do
		if occ.endsAt > from and not (done and done[occ.id]) then
			table.insert(out, {
				key = "worldboss",
				glyph = EventCalendar.GLYPH.worldboss,
				nameKey = "worldboss.name",
				startsAt = occ.startsAt,
				endsAt = occ.endsAt,
				map = WorldBoss.Data.map,
				x = spot.x,
				z = spot.z,
				placeKey = spot.nameKey,
			})
		end
	end
end

local function scheduledEntries(out: { Entry }, from: number, to: number)
	for _, def in ScheduledEvents.list do
		local occ = Schedule.current(def, from) or Schedule.next(def, from)
		local guard = 0
		while occ and occ.startsAt < to and guard < 64 do
			guard += 1
			local key: Key = if def.key == "bloodmoon" then "bloodmoon" else "tourney"
			table.insert(out, {
				key = key,
				glyph = (EventCalendar.GLYPH :: any)[key],
				nameKey = def.nameKey,
				startsAt = occ.startsAt,
				endsAt = occ.endsAt,
				placeKey = `calendar.place.{key}`,
			})
			occ = Schedule.next(def, occ.startsAt)
		end
	end
end

local function merchantEntries(out: { Entry }, from: number, to: number)
	local visit = WanderingMerchant.shown(from)
	local guard = 0
	while visit.startsAt < to and guard < 64 do
		guard += 1
		table.insert(out, {
			key = "merchant",
			glyph = EventCalendar.GLYPH.merchant,
			nameKey = "calendar.merchant",
			startsAt = visit.startsAt,
			endsAt = visit.endsAt,
			map = visit.spot.map,
			x = visit.spot.x,
			z = visit.spot.z,
			placeKey = `wanderer.spot.{visit.spot.id}`,
		})
		visit = WanderingMerchant.visit(visit.index + 1)
	end
end

-- Every event running at `t` or starting before `t + horizon`, by start (ties: the list order above).
function EventCalendar.list(t: number, horizon: number, done: { [string]: boolean }?): { Entry }
	local out: { Entry } = {}
	local to = t + horizon
	worldEventEntries(out, t, to, done)
	worldBossEntries(out, t, to, done)
	scheduledEntries(out, t, to)
	merchantEntries(out, t, to)
	local order: { [Entry]: number } = {}
	for i, e in out do
		order[e] = i
	end
	table.sort(out, function(a: Entry, b: Entry): boolean
		if a.startsAt ~= b.startsAt then
			return a.startsAt < b.startsAt
		end
		return order[a] < order[b]
	end)
	return out
end

-- The first `n` lines of the next two days (the Timers panel).
function EventCalendar.upcoming(t: number, n: number, done: { [string]: boolean }?): { Entry }
	local all = EventCalendar.list(t, 2 * DAY, done)
	local out: { Entry } = {}
	for i = 1, math.min(n, #all) do
		out[i] = all[i]
	end
	return out
end

-- The whole week ahead without the world events and merchant visits (the (i) of the panel: the big ones).
function EventCalendar.week(t: number, done: { [string]: boolean }?): { Entry }
	local out: { Entry } = {}
	for _, e in EventCalendar.list(t, 7 * DAY, done) do
		if e.key == "worldboss" or e.key == "bloodmoon" or e.key == "tourney" then
			table.insert(out, e)
		end
	end
	return out
end

return EventCalendar
