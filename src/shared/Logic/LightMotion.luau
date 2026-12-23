--!strict
-- How the pieces of a worn light (Data/CosmeticLights) move, pure: the one function behind the game
-- (Controllers/CosmeticFxController), the wardrobe's preview (Vfx/PreviewFx) and the review renders, so the three never
-- drift apart. Everything is in the frame of the character's root: x right, y up, z back (the front is -z), studs and
-- degrees; `t` in seconds, any start.
--   orbit : circles the body at `radius` (dir -1 the other way), `dip` studs lower in front of it (past the face);
--           `lean` tips it back along its path, `outward` turns it to face away from the body instead
--   hover : floats at `at`, up and down by `bob`, rocking by `sway` degrees
--   swing : hangs `drop` studs under the point `at` (which floats like a hover) and swings by `angle` degrees
-- `follow` = studs the piece is left behind at a full run, `tilt` = degrees it leans back then (a hanging piece trails);
-- `inward`, `inwardTilt` = the most of each towards the body (a run sideways or back with the camera locked would push a
-- piece beside the shoulder into the outfit).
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
	inward: number?,
	inwardTilt: number?,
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

-- What a piece at `x`, `z` keeps of a run (`mx`, `mz`, the whole run = 1; it is dragged to the opposite side): of the part
-- that pushes it towards the body at most `limit` / `whole` (both ways together), of the rest all.
local function drag(mx: number, mz: number, x: number, z: number, whole: number, limit: number?): (number, number)
	if not limit or whole <= 0 then
		return mx, mz
	end
	local ix, iz = if mx * x > 0 then mx else 0, if mz * z > 0 then mz else 0
	local size = math.sqrt(ix * ix + iz * iz)
	local keep = if size > limit / whole then limit / whole / size else 1
	return if ix ~= 0 then mx * keep else mx, if iz ~= 0 then mz * keep else mz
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
	local restX, restZ = x, z
	local fx, fz = drag(mx, mz, restX, restZ, follow, motion.inward)
	x -= fx * follow
	z -= fz * follow
	if tilt ~= 0 then
		mx, mz = drag(mx, mz, restX, restZ, motion.tilt or 0, motion.inwardTilt)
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

-- The ribbon number `k` of a piece where none can be drawn (the preview): one long square from the piece back to where it
-- was a moment ago, turned to the camera by the caller. The first is the shorter one, so the two part like a torn end
-- on a bent way. Its new end, its old end and how much of it shows (0..1: nothing while the piece stands).
LightMotion.STREAK = table.freeze({ 0.6, 0.95 }) -- the share of the ribbon's life each reaches back
LightMotion.STREAK_FULL = 0.6 -- studs of length from which a streak shows wholly
function LightMotion.streak(
	motion: Motion,
	life: number,
	t: number,
	k: number
): (number, number, number, number, number, number, number)
	local ax, ay, az = LightMotion.at(motion, t)
	local bx, by, bz = LightMotion.at(motion, t - life * (LightMotion.STREAK[k] or 1))
	local long = math.sqrt((ax - bx) ^ 2 + (ay - by) ^ 2 + (az - bz) ^ 2)
	return ax, ay, az, bx, by, bz, smooth(long / LightMotion.STREAK_FULL)
end

-- How much of a ribbon that lies along `d` shows to an eye in the direction `e` (0..1). Seen end-on the engine folds it
-- into a scribble over the piece, so it is gone within AXIS_NONE degrees of the camera's axis and whole from AXIS_FULL.
LightMotion.AXIS_NONE = 20
LightMotion.AXIS_FULL = 40
function LightMotion.across(dx: number, dy: number, dz: number, ex: number, ey: number, ez: number): number
	local size = math.sqrt((dx * dx + dy * dy + dz * dz) * (ex * ex + ey * ey + ez * ez))
	if size < 1e-6 then
		return 0
	end
	local angle = math.deg(math.acos(math.min(1, math.abs(dx * ex + dy * ey + dz * ez) / size)))
	return smooth((angle - LightMotion.AXIS_NONE) / (LightMotion.AXIS_FULL - LightMotion.AXIS_NONE))
end

-- The same for the ribbon a piece really leaves in the world at `t` (the last WAY seconds of its path, `vx`, `vz` the
-- run in the root's frame), seen from the point `ex`, `ey`, `ez` of that frame.
LightMotion.WAY = 0.35
function LightMotion.tailShown(
	motion: Motion,
	t: number,
	vx: number,
	vz: number,
	ex: number,
	ey: number,
	ez: number
): number
	local x, y, z = LightMotion.at(motion, t, vx, vz)
	local ox, oy, oz = LightMotion.at(motion, t - LightMotion.WAY, vx, vz)
	return LightMotion.across(
		x - ox + vx * LightMotion.WAY,
		y - oy,
		z - oz + vz * LightMotion.WAY,
		ex - x,
		ey - y,
		ez - z
	)
end

return table.freeze(LightMotion)
