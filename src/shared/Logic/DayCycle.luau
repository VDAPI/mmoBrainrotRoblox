--!strict
-- Day and night clock (S21). Pure: the client computes the time of day from the shared server time
-- (workspace:GetServerTimeNow() + the server's offset attribute), so every player sees the same sky.
-- A cycle starts at dawn (6:00). The day (6:00-19:00, 13 h) takes 1 - nightShare of the cycle and the night
-- (19:00-6:00, 11 h) the rest, so the night is short in real time although it covers 11 hours of the clock.

local DayCycle = {}

DayCycle.DAWN = 6
DayCycle.DUSK = 19
local DAY_HOURS = DayCycle.DUSK - DayCycle.DAWN
local NIGHT_HOURS = 24 - DAY_HOURS

-- Fraction of the cycle (0..1) at `seconds`.
function DayCycle.phase(seconds: number, length: number): number
	return (seconds / length) % 1
end

-- Clock time (0..24) at a cycle fraction.
function DayCycle.clockAt(fraction: number, nightShare: number): number
	local f = fraction % 1
	local dayShare = 1 - nightShare
	if f < dayShare then
		return DayCycle.DAWN + DAY_HOURS * f / dayShare
	end
	return (DayCycle.DUSK + NIGHT_HOURS * (f - dayShare) / nightShare) % 24
end

-- Clock time (0..24) at `seconds` of shared time.
function DayCycle.clock(seconds: number, length: number, nightShare: number): number
	return DayCycle.clockAt(DayCycle.phase(seconds, length), nightShare)
end

-- Cycle fraction at which the clock shows `clock` (inverse of clockAt).
function DayCycle.fractionOf(clock: number, nightShare: number): number
	local c = clock % 24
	local dayShare = 1 - nightShare
	if c >= DayCycle.DAWN and c < DayCycle.DUSK then
		return (c - DayCycle.DAWN) / DAY_HOURS * dayShare
	end
	return dayShare + ((c - DayCycle.DUSK) % 24) / NIGHT_HOURS * nightShare
end

-- Clock shown at `now` of shared time with the server's Workspace attributes: `hold` (an hour the admin froze the
-- day at, /daytime <hour> hold; 2026-12-09: Studio reviews held Lighting.ClockTime from a script, but the light, the
-- sky and the night life follow this clock, not ClockTime) wins over `offset` (/daytime <hour>, the clock runs on).
-- Values that are not numbers count as unset.
function DayCycle.shown(now: number, offset: any, hold: any, length: number, nightShare: number): number
	if type(hold) == "number" and hold == hold then
		return hold % 24
	end
	local extra = if type(offset) == "number" and offset == offset then offset else 0
	return DayCycle.clock(now + extra, length, nightShare)
end

-- Offset (seconds, 0..length) to add to `now` so that the clock shows `clock` (admin /daytime).
function DayCycle.offsetFor(now: number, clock: number, length: number, nightShare: number): number
	local want = DayCycle.fractionOf(clock, nightShare)
	return ((want - DayCycle.phase(now, length)) % 1) * length
end

-- S45: clock shown on a map of eternal dusk (Data/Maps dayClock = { from, to }): the day's hours (dawn..dusk)
-- run through `from`..`to` (a low sun that never climbs), the night keeps the real clock. While the light is
-- still mostly night (`night` >= 0.5, Logic/DayCycle.nightness) the real clock is kept too, so the jump from the
-- night clock to `from` happens in the middle of the dawn's light blend.
function DayCycle.duskClock(clock: number, night: number, from: number, to: number): number
	if night >= 0.5 or clock < DayCycle.DAWN or clock >= DayCycle.DUSK then
		return clock
	end
	return from + (to - from) * (clock - DayCycle.DAWN) / DAY_HOURS
end

-- Whether the lamps and the windows are lit: from the sunset to dawn.
function DayCycle.lampsLit(clock: number): boolean
	return clock < DayCycle.DAWN or clock >= DayCycle.SUNSET
end

function DayCycle.isNight(clock: number): boolean
	return clock < DayCycle.DAWN or clock >= DayCycle.DUSK
end

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

-- How dark it is: 0 in full day, 1 in full night, blending over 1.5 h around the sunset (17:00-18:30) and dawn
-- (5:15-6:45). Drives the lighting blend between a map's day and night presets.
-- 2026-12-29: round Roblox's sunset (its sun is gone by 18:00), not round DUSK: the city stood nearly black from 17:40
-- to 18:50, with the day's grading and the lamps still off.
DayCycle.SUNSET = 17.75
function DayCycle.nightness(clock: number): number
	local c = clock % 24
	if c >= 12 then
		return smooth((c - (DayCycle.SUNSET - 0.75)) / 1.5)
	end
	return smooth(((DayCycle.DAWN + 0.75) - c) / 1.5)
end

-- HUD R02 minimapa (Hud/GameClock): the part of the day the HUD clock names. Dawn and dusk are the light's blends
-- round DAWN and DUSK (DayCycle.nightness, widened to whole hours): dawn 5:00-7:00, day 7:00-18:00, dusk 18:00-20:00,
-- night 20:00-5:00.
export type Period = "dawn" | "day" | "dusk" | "night"

function DayCycle.period(clock: number): Period
	local c = clock % 24
	if c >= DayCycle.DAWN - 1 and c < DayCycle.DAWN + 1 then
		return "dawn"
	elseif c >= DayCycle.DAWN + 1 and c < DayCycle.DUSK - 1 then
		return "day"
	elseif c >= DayCycle.DUSK - 1 and c < DayCycle.DUSK + 1 then
		return "dusk"
	end
	return "night"
end

-- "21:40": the clock as hours and minutes, the minutes floored to `step` (default 10: the HUD clock is redrawn every
-- 10 s, so a finer minute would only flicker).
function DayCycle.hhmm(clock: number, step: number?): string
	local c = clock % 24
	local h = math.floor(c)
	local s = math.max(1, step or 10)
	local m = math.floor(math.floor((c - h) * 60 + 1e-6) / s) * s
	return string.format("%02d:%02d", h, m)
end

-- Real seconds from `now` (shared time, the Workspace attributes as in DayCycle.shown) to the next turn of the light:
-- dawn while it is night, dusk by day; the second value is true when that turn is the dusk. nil while an admin holds
-- the hour (the clock does not run).
function DayCycle.untilTurn(now: number, offset: any, hold: any, length: number, nightShare: number): (number?, boolean)
	if type(hold) == "number" and hold == hold then
		return nil, false
	end
	local extra = if type(offset) == "number" and offset == offset then offset else 0
	local phase = DayCycle.phase(now + extra, length)
	local clock = DayCycle.clockAt(phase, nightShare)
	local toDusk = not DayCycle.isNight(clock)
	local target = if toDusk then 1 - nightShare else 0
	return ((target - phase) % 1) * length, toDusk
end

-- Stable pseudo-random number 0..1 from a position (same window, same answer every night).
function DayCycle.hash(x: number, y: number, z: number): number
	local n = math.sin(math.floor(x * 2) * 12.9898 + math.floor(y * 2) * 78.233 + math.floor(z * 2) * 37.719)
		* 43758.5453
	return n - math.floor(n)
end

-- Whether a window at this position is lit at night (about `share` of all windows, 0.6 by default).
function DayCycle.windowLit(x: number, y: number, z: number, share: number?): boolean
	return DayCycle.hash(x, y, z) < (share or 0.6)
end

return DayCycle
