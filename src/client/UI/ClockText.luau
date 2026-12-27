--!strict
-- "18:50": a time of day as hours and minutes (S149b). In the player's own time by default (os.date: the client's
-- clock zone), in UTC with `utc`. The one helper for the tournament, the world boss's map, card and reward screen.

local ClockText = {}

local FAR = 20 * 3600 -- a start this far ahead shows its weekday

function ClockText.hhmm(t: number, utc: boolean?): string
	local d = os.date(if utc then "!*t" else "*t", math.floor(t))
	return string.format("%02d:%02d", d.hour, d.min)
end

-- "18:00", or "Tue 18:00" for a start far ahead of `now` (the world boss comes every other day); `T` gives the text of a
-- key (day.short.1 = Monday).
function ClockText.withDay(t: number, now: number, T: (key: string) -> string): string
	local clock = ClockText.hhmm(t)
	if t - now < FAR then
		return clock
	end
	local wday = (os.date("*t", math.floor(t)) :: any).wday :: number -- 1 = Sunday
	return `{T(`day.short.{(wday + 5) % 7 + 1}`)} {clock}`
end

return ClockText
