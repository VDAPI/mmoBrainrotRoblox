--!strict
-- How the pieces of a worn light (Data/CosmeticLights) move, pure: the one function behind the game
-- (Controllers/CosmeticFxController), the wardrobe's preview (Vfx/PreviewFx) and the review renders, so the three never
-- drift apart. Everything is in the frame of the character's root: x right, y up, z back (the front is -z), studs and
-- degrees; `t` in seconds, any start.
--   orbit : circles the body at `radius` (dir -1 the other way), `dip` studs lower in front of it (past the face);
--           `lean` tips it back along its path, `outward` turns it to face away from the body instead
--   hover : floats at `at`, up and down by `bob`, rocking by `sway` degrees
--   swing : hangs `drop` studs under the point `at` (which floats like a hover) and swings by `angle` degrees
-- `follow` = studs the piece is left behind at a full run, `tilt` = degrees it leans back then (a hanging piece trails).
-- `beat`: every `every` seconds something happens to one of `of` pieces in turn (this one is number `turn`, from 0):
-- for `hold` seconds it glows up (`glow` 1) or down (below 0); an orbiting one stops meanwhile and catches up over the
-- next `catchUp` seconds.

local LightMotion = {}

export type Beat = {
	every: number,
	of: number?,
	turn: number?,
	hold: number,
	catchUp: number?,
	glow: number, -- 1 = flares, -0.6 = dims to 40 %
}

export type Motion = {
	kind: "orbit" | "hover" | "swing",
	period: number, -- seconds of a turn (orbit) or of a sway / swing there and back
	phase: number?, -- 0..1 of the period
	bob: number?,
	bobPeriod: number?,
	follow: number?,
	tilt: number?,
	beat: Beat?,
	-- orbit
	radius: number?,
	height: number?,
	dir: number?,
	dip: number?,
	lean: number?,
	outward: boolean?,
	-- hover, swing
	at: { number }?,
	yaw: number?,
	sway: number?,
	drop: number?,
	angle: number?,
}

-- Studs per second at which `follow` and `tilt` are whole (a running character).
LightMotion.RUN = 20
local EASE = 0.25 -- seconds an orbiting piece takes to stop
local DIP = 0.8 -- how far behind the shoulders' line (share of the radius) a piece starts to go down
local TAU = math.pi * 2

local function smooth(u: number): number
	local v = math.clamp(u, 0, 1)
	return v * v * (3 - 2 * v)
end

-- Seconds since this piece's last beat began (nil before its first turn and in the turns of the others).
local function sinceBeat(beat: Beat, t: number): number?
	local of = beat.of or 1
	if math.floor(t / beat.every) % of ~= (beat.turn or 0) then
		return nil
	end
	return t % beat.every
end

-- How far (seconds) an orbiting piece is behind its even pace, and its pace now (1 = even, 0 = stopped, over 1 while it
-- catches up). Smooth: it brakes, stands, sets off and is back on its place when the beat ends.
local function lag(beat: Beat?, t: number): (number, number)
	local u = if beat then sinceBeat(beat, t) else nil
	if not beat or not u then
		return 0, 1
	end
	local hold, catchUp = beat.hold, beat.catchUp or 1
	if u < EASE then
		return u * u / (2 * EASE), 1 - u / EASE
	elseif u < hold then
		return u - EASE / 2, 0
	elseif u < hold + catchUp then
		-- a cubic from the lag of the stop (still falling behind) to none (at the even pace)
		local s, from = (u - hold) / catchUp, hold - EASE / 2
		local s2, s3 = s * s, s * s * s
		local value = (2 * s3 - 3 * s2 + 1) * from + (s3 - 2 * s2 + s) * catchUp
		local slope = (6 * s2 - 6 * s) * from / catchUp + (3 * s2 - 4 * s + 1)
		return value, 1 - slope
	end
	return 0, 1
end

-- The piece's glow at `t`: 0 = as it is, 1 = a full flare, below 0 = dimmed.
function LightMotion.glow(motion: Motion, t: number): number
	local beat = motion.beat
	local u = if beat then sinceBeat(beat, t) else nil
	if not beat or not u or u >= beat.hold then
		return 0
	end
	return beat.glow * math.sin(math.pi * u / beat.hold) ^ 2
end

-- A halo of a piece (Data/CosmeticLights.Halo) at glow `amount`: its size in studs and its transparency.
function LightMotion.halo(size: number, alpha: number, flare: number, flash: number?, amount: number): (number, number)
	return size * math.max(0.1, 1 + flare * amount), math.clamp(alpha - (flash or 0.3) * amount, 0, 1)
end

-- Where the piece is at `t` on a character moving with `vx`, `vz` studs per second in its own frame (0, 0 = standing):
-- its position (x, y, z) and its turn (pitch, yaw, roll in radians, applied yaw first).
function LightMotion.at(
	motion: Motion,
	t: number,
	vx: number?,
	vz: number?
): (number, number, number, number, number, number)
	local phase = motion.phase or 0
	local bob = (motion.bob or 0) * math.sin(TAU * (t / (motion.bobPeriod or motion.period) + phase))
	local x, y, z, pitch, yaw, roll
	if motion.kind == "orbit" then
		local late, pace = lag(motion.beat, t)
		local dir = motion.dir or 1
		local r = motion.radius or 2
		local a = TAU * (phase + dir * (t - late) / motion.period)
		local c, s = math.cos(a), math.sin(a)
		x, z = r * c, r * s
		-- wholly dipped from the shoulders' line forwards
		y = (motion.height or 0) + bob - (motion.dip or 0) * smooth((DIP - s) / DIP)
		if motion.outward then
			pitch, yaw = 0, math.atan2(-c, -s)
		else
			pitch, yaw = math.rad(motion.lean or 0) * math.min(pace, 1.6), math.atan2(dir * s, -dir * c)
		end
		roll = 0
	else
		local at = motion.at or { 0, 0, 0 }
		local wave = math.sin(TAU * (t / motion.period + phase))
		x, y, z = at[1], at[2] + bob, at[3]
		pitch, yaw, roll = 0, math.rad(motion.yaw or 0), 0
		if motion.kind == "swing" then
			-- a pendulum: a wide slow swing sideways and a smaller one forwards that never meets it in step
			roll = math.rad(motion.angle or 0) * wave
			pitch = math.rad(motion.angle or 0) * 0.45 * math.sin(TAU * (t / (motion.period * 1.37) + phase))
		else
			roll = math.rad(motion.sway or 0) * wave
		end
	end
	-- left behind and leaning back while the character moves
	local mx, mz = (vx or 0) / LightMotion.RUN, (vz or 0) / LightMotion.RUN
	local speed = math.sqrt(mx * mx + mz * mz)
	if speed > 1 then
		mx, mz = mx / speed, mz / speed
	end
	local follow, tilt = motion.follow or 0, math.rad(motion.tilt or 0)
	x -= mx * follow
	z -= mz * follow
	if tilt ~= 0 then
		-- the way of the run in the piece's own turn; the lower end of a hanging piece trails, the tip of a floating one
		local cy, sy = math.cos(yaw), math.sin(yaw)
		local lx, lz = mx * cy - mz * sy, mx * sy + mz * cy
		local sign = if motion.kind == "swing" then -1 else 1
		pitch -= sign * lz * tilt
		roll += sign * lx * tilt
	end
	local drop = if motion.kind == "swing" then motion.drop or 0 else 0
	if drop ~= 0 then
		-- the hanging end: (0, -drop, 0) turned by yaw, then pitch, then roll
		local cr, sr = math.cos(roll), math.sin(roll)
		local ox, oy = sr * drop, -cr * drop
		local cp, sp = math.cos(pitch), math.sin(pitch)
		local py, pz = oy * cp, oy * sp
		local cy, sy = math.cos(yaw), math.sin(yaw)
		x += ox * cy + pz * sy
		y += py
		z += pz * cy - ox * sy
	end
	return x, y, z, pitch, yaw, roll
end

-- The ribbon of a piece where none can be drawn (the preview): shred `k` of SHREDS along the way the piece has just come,
-- the older the thinner and the farther off the line, so the end is torn. Its centre, the direction it lies in, its
-- length and thickness in studs and its transparency; the length shrinks to 0 while the piece stands.
LightMotion.SHREDS = 7
function LightMotion.shred(
	motion: Motion,
	life: number,
	width: number,
	t: number,
	k: number
): (number, number, number, number, number, number, number, number, number)
	local u = k / (LightMotion.SHREDS + 1)
	local half = 0.62 / (LightMotion.SHREDS + 1)
	local ax, ay, az = LightMotion.at(motion, t - life * (u - half))
	local bx, by, bz = LightMotion.at(motion, t - life * (u + half))
	local dx, dy, dz = ax - bx, ay - by, az - bz
	local long = math.sqrt(dx * dx + dy * dy + dz * dz)
	local even = k % 2 == 0
	local side = (if even then -1 else 1) * width * (0.12 + 0.4 * u) * math.min(1, long / 0.05)
	local wave = 1 + 0.35 * math.sin(t * 5 + k * 2.1)
	local scale = if long > 1e-4 then 1 / long else 0
	return (ax + bx) / 2,
		(ay + by) / 2 + side * wave,
		(az + bz) / 2,
		dx * scale,
		if long > 1e-4 then dy * scale else 1,
		dz * scale,
		long * (if even then 1.5 else 1.15),
		width * (1 - u) ^ 0.8 * (if even then 0.32 else 0.6),
		0.3 + 0.6 * u
end

return table.freeze(LightMotion)
