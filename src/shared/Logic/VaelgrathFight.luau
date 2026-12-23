--!strict
-- Vaelgrath's own fight rules (audit lochy 2026-12-15, Entities/BossScripts/vaelgrath). Pure (Lune):
--   * the frost storm of phase 3 chills before it freezes: every storm tick outside a brazier's warmth adds one of
--     `pips` marks (shown over the character); only the last one hits, and every tick out there after it. Warmth
--     clears the marks at once,
--   * the flight of phase 2: the dragon circles the arena, makes `passes` breath runs across it along a strip through a
--     fighter, then lands on a random spot with a shock wave. `flightPlan` gives the times from the take-off,
--   * the finisher: at `finisherAt` of its health the dragon falls and the Thorn of Vael can be driven in.

local VaelgrathFight = {}

-- The next chill of a fighter: `warm` clears it, else one more mark (at most `pips`); `hit` = the freezing blow lands.
function VaelgrathFight.chill(marks: number, warm: boolean, pips: number): (number, boolean)
	if warm then
		return 0, false
	end
	local next = math.min(pips, marks + 1)
	return next, next >= pips
end

-- The braziers of the storm, `elapsed` s into it: `slot` (0-based, in the order round the hall) of `n` burns, and
-- whether it is about to go out (the last `fade` s of its turn). `lit` neighbours burn; every `every` s the turn moves on.
function VaelgrathFight.brazier(
	slot: number,
	n: number,
	elapsed: number,
	rule: { lit: number, every: number, fade: number }
): (boolean, boolean)
	local turn = math.floor(elapsed / rule.every)
	local place = (slot - turn) % n
	return place < rule.lit, place == 0 and rule.every - elapsed % rule.every <= rule.fade
end

export type FlightPlan = {
	rise: number, -- seconds to the full height
	passes: { number }, -- the start of each pass's warning
	hails: { number }, -- bossy.pomysly B3: the hail of ice in the lap after each pass
	land: number, -- the start of the landing's warning
	total: number, -- touchdown
}

-- The flight's beats: the rise, `passes` runs `gap` seconds apart after a lap, the landing `warn` seconds long.
function VaelgrathFight.flightPlan(passes: number, gap: number, warn: number): FlightPlan
	local rise = 2
	local list, hails = {}, {}
	for i = 1, passes do
		table.insert(list, rise + 3 + (i - 1) * gap)
		table.insert(hails, list[i] + gap / 2)
	end
	local last = list[#list] or rise
	local land = last + gap
	return { rise = rise, passes = list, hails = hails, land = land, total = land + warn }
end

export type Spot = { x: number, z: number }

-- The strip of a pass: it enters the arena at `angle` (radians) on the circle of `radius` and leaves 2 x `radius`
-- further on, aimed through `through` (an offset from the centre; nil = the centre), but ends where it leaves the circle
-- of `edge` (>= radius; nil = never). Returns the start and end offsets.
function VaelgrathFight.passLine(radius: number, angle: number, through: Spot?, edge: number?): (Spot, Spot)
	local fx, fz = math.cos(angle) * radius, math.sin(angle) * radius
	local aim = through or { x = 0, z = 0 }
	local dx, dz = aim.x - fx, aim.z - fz
	local len = math.sqrt(dx * dx + dz * dz)
	if len < 1 then
		dx, dz, len = -fx, -fz, radius
	end
	local ux, uz = dx / len, dz / len
	local run = radius * 2
	if edge then
		local along = fx * ux + fz * uz
		run = math.min(run, -along + math.sqrt(math.max(0, along * along - radius * radius + edge * edge)))
	end
	return { x = fx, z = fz }, { x = fx + ux * run, z = fz + uz * run }
end

-- The flight path's waypoint `step` of `steps` on the circle of `radius` (offset from the centre).
function VaelgrathFight.lapPoint(radius: number, step: number, steps: number): Spot
	local a = step / steps * math.pi * 2
	return { x = math.cos(a) * radius, z = math.sin(a) * radius }
end

-- Whether the finisher starts now: at or under `at` of the max HP, once.
function VaelgrathFight.finisherDue(hp: number, at: number, done: boolean): boolean
	return not done and hp > 0 and hp <= at
end

return VaelgrathFight
