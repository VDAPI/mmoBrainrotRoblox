--!strict
-- How the pieces of a worn light (Data/CosmeticLights) move, pure: the one function behind the game
-- (Controllers/CosmeticFxController), the wardrobe's preview (Vfx/PreviewFx) and the review renders, so the three never
-- drift apart. Everything is in the frame of the character's root: x right, y up, z back (the front is -z), studs and
-- degrees; `t` in seconds, any start.
--   orbit : circles the body at `radius` (dir -1 the other way), `dip` studs lower in front of it (past the face);
--           `outward` turns it to face away from the body. `reach` makes it a flame that flies: its tip, that many studs
--           over its centre at rest, lies back on the way it really came, orbit and run together, `lift` degrees over it
--           (LightMotion.axis); standing in its beat on a character who stands, it is upright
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
	outward: boolean?,
	reach: number?,
	lift: number?,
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
local DIP = math.pi / 2 -- how far behind the shoulders' line (radians of the circle) a piece starts to go down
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

-- How upright a piece stands, from the height of its unit axis (0..1: whole within about 25 degrees, nothing from 60).
function LightMotion.upright(ay: number): number
	return smooth((ay - 0.5) / 0.4)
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

-- The way of an orbiting piece on a standing character: its place at `t`, and its pace there (LightMotion.lag).
local function circle(motion: Motion, t: number): (number, number, number, number)
	local phase = motion.phase or 0
	local late, pace = lag(motion.beat, t)
	local r = motion.radius or 2
	local a = TAU * (phase + (motion.dir or 1) * (t - late) / motion.period)
	local s = math.sin(a)
	local bob = (motion.bob or 0) * math.sin(TAU * (t / (motion.bobPeriod or motion.period) + phase))
	-- wholly dipped from the shoulders' line forwards
	return r * math.cos(a),
		(motion.height or 0) + bob - (motion.dip or 0) * smooth((DIP - math.asin(s)) / DIP),
		r * s,
		pace
end

local function between(ax: number, ay: number, az: number, bx: number, by: number, bz: number): number?
	local size = math.sqrt((ax * ax + ay * ay + az * az) * (bx * bx + by * by + bz * bz))
	return if size < 1e-6 then nil else math.deg(math.acos(math.clamp((ax * bx + ay * by + az * bz) / size, -1, 1)))
end

-- How much of a ribbon that lies along `d` shows to an eye in the direction `e` (0..1). Seen end-on the engine folds it
-- into a scribble over the piece, so it is gone within AXIS_NONE degrees of the camera's axis and whole from AXIS_FULL.
LightMotion.AXIS_NONE = 20
LightMotion.AXIS_FULL = 40
function LightMotion.across(dx: number, dy: number, dz: number, ex: number, ey: number, ez: number): number
	local angle = between(dx, dy, dz, ex, ey, ez)
	if not angle then
		return 0
	end
	return smooth(
		(math.min(angle, 180 - angle) - LightMotion.AXIS_NONE) / (LightMotion.AXIS_FULL - LightMotion.AXIS_NONE)
	)
end

-- The run counts wholly for the axis of a flying piece from this share of a full one.
LightMotion.LIE = 0.68
local BEND = 2.2 -- how much farther back than its tip a piece aims: its ribbon goes on round the circle
local MOVING = 0.9 -- share of `reach` flown in the time an even pace takes for all of it, from which it lies wholly

-- The lean (degrees towards x and z, 0 = upright) that lays a tip back along `x`, `y`, `z`, `lift` degrees over it; a way of
-- fewer than `whole` studs over the ground is no slope, so the bob alone tips nothing.
local function leanBack(x: number, y: number, z: number, lift: number, whole: number): (number, number)
	local flat = math.sqrt(x * x + z * z)
	if flat < 1e-6 then
		return 0, 0
	end
	local tilt = math.max(0, 90 - lift - math.deg(math.atan2(y, math.max(flat, whole))))
	return tilt * x / flat, tilt * z / flat
end

-- The way from the ember to the tip of a flying piece (`reach`), unit length. The tip lies where the piece was a moment
-- ago, so the ribbon that starts there goes on in one line with it, on the circle too. Between standing and running it
-- turns by the lean and not by the direction: an orbit against the run brings it over the upright, never through a jump.
-- With the eye `ex`, `ey`, `ez` (in the root's frame) a flame that would be seen end-on, a disc of rings, stands up by
-- RISE degrees; its ribbon is gone there anyway (LightMotion.across).
LightMotion.RISE = 70
local RISE_FROM, RISE_TO = 5, 55 -- degrees from the eye's line: all of it, none of it
local RISE_LEVEL, RISE_EYE = 20, 36 -- degrees the eye is over the piece: all of it, none (it would rise into the line)
function LightMotion.axis(
	motion: Motion,
	t: number,
	vx: number,
	vz: number,
	ex: number?,
	ey: number?,
	ez: number?
): (number, number, number)
	local reach, lift = motion.reach or 0.5, motion.lift or 0
	local x, y, z = circle(motion, t)
	local cruise = TAU * (motion.radius or 2) / motion.period
	local nx, _, nz = circle(motion, t - reach / cruise)
	local lie = smooth(math.sqrt((nx - x) ^ 2 + (nz - z) ^ 2) / (MOVING * reach))
	local bx, by, bz = circle(motion, t - BEND * reach / cruise)
	local tx, tz = leanBack(bx - x, by - y, bz - z, lift, reach)
	tx, tz = tx * lie, tz * lie
	local run = math.sqrt(vx * vx + vz * vz)
	local share = smooth(run / (LightMotion.LIE * LightMotion.RUN))
	if share > 0 then
		local ago = reach / (cruise + run)
		bx, by, bz = circle(motion, t - ago)
		-- a slow run against the circle would cancel it: the circle counts only beside a quicker one
		local part = smooth(run / (3 * cruise))
		local rx, rz = leanBack((bx - x) * part - vx * ago, by - y, (bz - z) * part - vz * ago, lift, reach / 2)
		tx, tz = tx + (rx - tx) * share, tz + (rz - tz) * share
	end
	local tilt = math.sqrt(tx * tx + tz * tz)
	if tilt < 1e-6 then
		return 0, 1, 0
	end
	local s = math.sin(math.rad(tilt)) / tilt
	if ex and ey and ez then
		local off = between(tx * s, math.cos(math.rad(tilt)), tz * s, ex - x, ey - y, ez - z) or 90
		local seen = smooth((math.min(off, 180 - off) - RISE_FROM) / (RISE_TO - RISE_FROM))
		local high = math.deg(math.atan2(math.abs(ey - y), math.sqrt((ex - x) ^ 2 + (ez - z) ^ 2)))
		local level = smooth((RISE_EYE - high) / (RISE_EYE - RISE_LEVEL))
		local rise = math.min(1, LightMotion.RISE * (1 - seen) * level / tilt)
		tx, tz, tilt = tx * (1 - rise), tz * (1 - rise), tilt * (1 - rise)
		s = if tilt < 1e-6 then 0 else math.sin(math.rad(tilt)) / tilt
	end
	return tx * s, math.cos(math.rad(tilt)), tz * s
end

-- Where the piece is at `t` on a character moving with `vx`, `vz` studs per second in its own frame (0, 0 = standing):
-- its position (x, y, z) and its turn (pitch, yaw, roll in radians, applied yaw first). The eye: LightMotion.axis.
function LightMotion.at(
	motion: Motion,
	t: number,
	vx: number?,
	vz: number?,
	ex: number?,
	ey: number?,
	ez: number?
): (number, number, number, number, number, number)
	local x, y, z, pitch, yaw, roll
	local flies = motion.kind == "orbit" and motion.reach ~= nil
	if motion.kind == "orbit" then
		x, y, z = circle(motion, t)
		if flies then
			-- the shortest turn from upright to its axis: no spin round itself
			local ax, ay, az = LightMotion.axis(motion, t, vx or 0, vz or 0, ex, ey, ez)
			local k = 1 / math.max(1e-3, 1 + ay)
			pitch, yaw, roll =
				math.asin(math.clamp(az, -1, 1)), math.atan2(-ax * az * k, 1 - az * az * k), math.atan2(-ax, ay)
		elseif motion.outward then
			pitch, yaw, roll = 0, math.atan2(-x, -z), 0
		else
			local dir = (motion.dir or 1) / (motion.radius or 2)
			pitch, yaw, roll = 0, math.atan2(dir * z, -dir * x), 0
		end
	else
		local phase = motion.phase or 0
		local at = motion.at or { 0, 0, 0 }
		local wave = math.sin(TAU * (t / motion.period + phase))
		x, z = at[1], at[3]
		y = at[2] + (motion.bob or 0) * math.sin(TAU * (t / (motion.bobPeriod or motion.period) + phase))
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
	if flies then
		-- never nearer to the body than its circle, else its flame would lie in the chest of a runner
		local r = motion.radius or 2
		local nx, nz = x / r, z / r
		local inward = math.max(0, mx * nx + mz * nz)
		x -= (mx - nx * inward) * follow
		z -= (mz - nz * inward) * follow
	else
		local fx, fz = drag(mx, mz, restX, restZ, follow, motion.inward)
		x -= fx * follow
		z -= fz * follow
	end
	if tilt ~= 0 and not flies then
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

-- The upward axis of a piece turned by `pitch`, `yaw`, `roll` (yaw first).
function LightMotion.up(pitch: number, yaw: number, roll: number): (number, number, number)
	local cr, sr, cp, sp = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch)
	local cy, sy = math.cos(yaw), math.sin(yaw)
	return cr * sp * sy - sr * cy, cr * cp, cr * sp * cy + sr * sy
end

-- The last ROPE studs of the line that a ribbon draws, as a rope behind its start `x`, `y`, `z`: where the other end `r`
-- lies after the start came there.
LightMotion.ROPE = 0.5
function LightMotion.rope(x: number, y: number, z: number, rx: number, ry: number, rz: number): (number, number, number)
	local dx, dy, dz = rx - x, ry - y, rz - z
	local k = math.min(1, LightMotion.ROPE / math.max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz)))
	return x + dx * k, y + dy * k, z + dz * k
end

-- How much of a ribbon shows behind a piece with the axis `a` when `w` is its newest piece, from the rope's end to the
-- start (0..1): whole while the two go on in one line, gone from KINK_NONE degrees between them (a turn, a start, a stop,
-- an upright flame) and where it is folded up.
LightMotion.KINK_FULL = 19
LightMotion.KINK_NONE = 25
function LightMotion.straight(ax: number, ay: number, az: number, wx: number, wy: number, wz: number): number
	local angle = between(ax, ay, az, -wx, -wy, -wz)
	if not angle then
		return 0
	end
	return smooth((LightMotion.KINK_NONE - angle) / (LightMotion.KINK_NONE - LightMotion.KINK_FULL))
		* smooth(math.sqrt(wx * wx + wy * wy + wz * wz) * 2 / LightMotion.ROPE - 0.8)
end

-- One step of `dt` seconds of how much of a ribbon shows towards `want`: it goes quickly (a broken line is what one sees)
-- and comes back softly, when the bend it was drawn with has been left behind.
LightMotion.HIDE, LightMotion.SHOW = 25, 5 -- share per second
function LightMotion.show(shown: number, want: number, dt: number): number
	local rate = if want < shown then LightMotion.HIDE else LightMotion.SHOW
	return shown + (want - shown) * (1 - math.exp(-rate * dt))
end

-- Where the ribbon of a piece starts, `up` studs along its axis, in the root's frame, and that axis.
function LightMotion.tip(
	motion: Motion,
	t: number,
	up: number,
	vx: number?,
	vz: number?,
	ex: number?,
	ey: number?,
	ez: number?
): (number, number, number, number, number, number)
	local x, y, z, pitch, yaw, roll = LightMotion.at(motion, t, vx, vz, ex, ey, ez)
	local ax, ay, az = LightMotion.up(pitch, yaw, roll)
	return x + ax * up, y + ay * up, z + az * up, ax, ay, az
end

-- The ribbon number `k` of a piece where none can be drawn (the preview): one long square from the piece's tip (`up`)
-- towards where that was a moment ago, turned to the camera by the caller. A square cannot bend with the circle, so it
-- leaves the flame's own line by at most STREAK_BEND degrees; the first is the shorter and straighter one, so the two
-- part like a torn end. Its new end, its old end and how much of it shows (0..1: nothing while the piece stands).
LightMotion.STREAK = table.freeze({ 0.6, 0.95 }) -- the share of the ribbon's life each reaches back
LightMotion.STREAK_BEND = table.freeze({ 4, 13 })
LightMotion.STREAK_FULL = 0.6 -- studs of length from which a streak shows wholly
function LightMotion.streak(
	motion: Motion,
	life: number,
	t: number,
	k: number,
	up: number?,
	ex: number?,
	ey: number?,
	ez: number?
): (number, number, number, number, number, number, number)
	local high = up or 0
	local x, y, z, ax, ay, az = LightMotion.tip(motion, t, high, 0, 0, ex, ey, ez)
	local ox, oy, oz = LightMotion.tip(motion, t - life * (LightMotion.STREAK[k] or 1), high)
	local px, py, pz =
		LightMotion.tip(motion, t - LightMotion.ROPE * motion.period / (TAU * (motion.radius or 2)), high)
	local dx, dy, dz = ox - x, oy - y, oz - z
	local long = math.sqrt(dx * dx + dy * dy + dz * dz)
	local shown = smooth(long / LightMotion.STREAK_FULL) * LightMotion.straight(ax, ay, az, x - px, y - py, z - pz)
	local angle, most = between(ax, ay, az, dx, dy, dz), LightMotion.STREAK_BEND[k] or 0
	if angle and angle > most then
		-- turned from the flame's line towards the way it came by `most` degrees, in the plane of the two
		local along = (ax * dx + ay * dy + az * dz)
		local sx, sy, sz = dx - ax * along, dy - ay * along, dz - az * along
		local side = math.sqrt(sx * sx + sy * sy + sz * sz)
		local c, s = math.cos(math.rad(most)) * long, if side > 1e-6 then math.sin(math.rad(most)) * long / side else 0
		dx, dy, dz = ax * c + sx * s, ay * c + sy * s, az * c + sz * s
	end
	return x, y, z, x + dx, y + dy, z + dz, shown
end

-- One step of `dt` seconds of the run that a flying piece feels (`x`, `z`: what it felt, `sx`, `sz`: a middle value that
-- goes ahead of it) towards the real one: from rest and back to rest it sets off softly, so a start, a stop or a turn
-- swings the flame over instead of throwing it.
LightMotion.SETTLE = 7
function LightMotion.settle(
	x: number,
	z: number,
	sx: number,
	sz: number,
	vx: number,
	vz: number,
	dt: number
): (number, number, number, number)
	local k = 1 - math.exp(-LightMotion.SETTLE * dt)
	sx, sz = sx + (vx - sx) * k, sz + (vz - sz) * k
	return x + (sx - x) * k, z + (sz - z) * k, sx, sz
end

return table.freeze(LightMotion)
