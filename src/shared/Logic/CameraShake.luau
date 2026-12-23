--!strict
-- The camera kick in numbers (owner 2026-11-10, skill juice): how far and how long a shake of a strength moves the
-- camera, scaled by the "Hit feel" option (settings.shake 0..Data/HitFx.feelMax, 0 = none) and the graphics level, and
-- the offset of all running kicks at a moment. walka-B (audit walka-trafienia P5): a kick is one jolt along its
-- direction (the blow's, in the root's frame; without one a mostly vertical jolt of its seed) with a springy return at
-- Config.Vfx.shake.hz (readable at 30 frames a second), fading as (1 - u)² over its time, instead of fast noise; the sum
-- is capped. Pure (Vfx/CameraShake writes it into Humanoid.CameraOffset). Tuning in Config.Vfx.shake.

local Config = require("../Config")
local HitFeel = require("./HitFeel")

local CameraShake = {}

-- `dx`, `dz`: the jolt's flat direction in the root's frame (unit; nil = a jolt of the seed's own direction)
export type Kick = { amp: number, start: number, seconds: number, seed: number, dx: number?, dz: number? }

local TAU = 2 * math.pi
local LIFT = 0.35 -- a directional jolt also dips the camera this share

-- The strength of a kick as given (bosses 0.3-1, our big blows 0.3-0.8), clamped.
local function clampStrength(strength: number): number
	return math.clamp(strength, 0, Config.Vfx.shake.maxStrength)
end

-- Studs a kick of `strength` moves the camera at most, with the "Hit feel" option `setting` (0..HitFx.feelMax; nil or
-- not a number = 1) at the graphics level `quality` (low / medium / high; unknown = high). 0 = no kick.
function CameraShake.amp(strength: number, setting: any, quality: any): number
	local cfg = Config.Vfx.shake
	local feel = HitFeel.feel(setting)
	local level = (if type(quality) == "string" then cfg.level[quality] else nil) or cfg.level.high
	return clampStrength(strength) * cfg.studs * feel * level
end

-- Seconds a kick of `strength` lasts (a bigger blow rings longer).
function CameraShake.seconds(strength: number): number
	local cfg = Config.Vfx.shake
	return cfg.base + cfg.per * clampStrength(strength)
end

-- How much of a kick is left `t` seconds after its start (1 at the start, 0 at its end and after).
function CameraShake.envelope(kick: Kick, t: number): number
	if t < 0 or kick.seconds <= 0 or t >= kick.seconds then
		return 0
	end
	local u = 1 - t / kick.seconds
	return u * u
end

-- The direction of a kick in the root's frame (x, y, z; length about 1).
local function directionOf(kick: Kick): (number, number, number)
	if kick.dx and kick.dz then
		return kick.dx, -LIFT, kick.dz
	end
	local s = kick.seed
	return 0.6 * math.cos(s), if math.sin(s) >= 0 then 0.8 else -0.8, 0
end

-- The camera offset (x, y, z in studs, the root's frame) of every kick at `now`; each axis capped at
-- Config.Vfx.shake.maxStuds. A kick snaps towards its direction in the first quarter of a swing and springs back
-- past zero, its swings fading with the envelope.
function CameraShake.offset(kicks: { Kick }, now: number): (number, number, number)
	local x, y, z = 0, 0, 0
	local hz = Config.Vfx.shake.hz
	for _, kick in kicks do
		local t = now - kick.start
		local e = CameraShake.envelope(kick, t)
		if e > 0 then
			local a = kick.amp * e * math.sin(TAU * hz * t)
			local dx, dy, dz = directionOf(kick)
			x += a * dx
			y += a * dy
			z += a * dz
		end
	end
	local cap = Config.Vfx.shake.maxStuds
	return math.clamp(x, -cap, cap), math.clamp(y, -cap, cap), math.clamp(z, -cap, cap)
end

-- 2026-12-23 (the zoom of our own signature blow): the degrees the camera closes in at most for a weight's `degrees`
-- with the "Hit feel" option `setting` (0 = none; over 1 no further than Config.Vfx.shake.zoomMax).
function CameraShake.zoomSize(degrees: number, setting: any): number
	return math.clamp(degrees * HitFeel.feel(setting), 0, Config.Vfx.shake.zoomMax)
end

-- How much of a zoom shows `t` seconds after its start (0..1): in fast, back slowly; nil once it is over.
function CameraShake.zoomEnvelope(t: number): number?
	local cfg = Config.Vfx.shake
	if t < cfg.zoomIn then
		return math.clamp(t / cfg.zoomIn, 0, 1)
	end
	local u = (t - cfg.zoomIn) / cfg.zoomOut
	if u >= 1 then
		return nil
	end
	local left = 1 - u
	return left * left * (3 - 2 * left)
end

-- Drops the kicks that ended by `now` (in place); returns how many are left.
function CameraShake.prune(kicks: { Kick }, now: number): number
	for i = #kicks, 1, -1 do
		local kick = kicks[i]
		if now - kick.start >= kick.seconds then
			table.remove(kicks, i)
		end
	end
	return #kicks
end

return CameraShake
