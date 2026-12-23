--!strict
-- Lightning of the skill effects (2026-12-23): hard kinks with a pale heart and a violet glow on both sides, the same bolt
-- for every storm skill (Vfx/SkillFx/lightningBolt, chainLightning, firewall, tempest, cataclysm...). Three kinks cost one
-- beam (two on full graphics: glow and heart).

local SgKit = require(script.Parent.SgKit)

local UP = Vector3.yAxis
local EDGE = Color3.fromHex("#6A3FE8") -- the cold violet rim
local HEART = Color3.fromHex("#F4F0FF")

local rng = SgKit.rng

local SkillBolt = {}

SkillBolt.EDGE = EDGE
SkillBolt.HEART = HEART

-- The side a bolt's kinks lie to: across the way and the camera's view, so that they show from anywhere.
function SkillBolt.sideOf(a: Vector3, b: Vector3): (Vector3, Vector3)
	local camera = workspace.CurrentCamera
	local dir = (b - a).Unit
	local eye = if camera then camera.CFrame.Position - a:Lerp(b, 0.5) else UP
	local side = eye:Cross(dir)
	side = if side.Magnitude > 0.1 then side.Unit else dir:Cross(Vector3.zAxis).Unit
	return side, eye.Unit
end

-- One beam from a to b with two hard kinks, `throw` studs to one side and to the other: three straight segments of an S
-- (the beam bends along its holder's X, so the holder is rolled round the way until that is `side`).
function SkillBolt.shard(
	a: Vector3,
	b: Vector3,
	side: Vector3,
	throw: number,
	w0: number,
	w1: number,
	seconds: number,
	color: Color3,
	emission: number,
	alpha: number,
	hold: number?
)
	if (b - a).Magnitude < 0.3 then
		return
	end
	local bend = throw / 0.222
	local holder = SgKit.beam(a, b, "trailSoft", color, {
		core = true,
		segments = 3,
		curve0 = bend,
		curve1 = bend,
		width = w0,
		width1 = w1,
		seconds = seconds,
		hold = hold or 0.6,
		alpha = alpha,
		brightness = 1.25,
		emission = emission,
	})
	if holder then
		local dir = (b - a).Unit
		local x = side - dir * side:Dot(dir)
		if x.Magnitude > 0.05 then
			holder.CFrame = CFrame.fromMatrix(a, x.Unit, x.Unit:Cross(dir).Unit * -1, -dir)
		end
	end
end

-- A whole bolt a -> b of `beams` pieces (3 kinks each but the last, 2): a violet glow on both sides of a thin pale heart,
-- narrowing to `tip` of its width.
function SkillBolt.stroke(
	a: Vector3,
	b: Vector3,
	beams: number,
	throw: number,
	width: number,
	seconds: number,
	simple: boolean,
	tip: number?,
	hold: number? -- share of the life at full light (0.6)
)
	if (b - a).Magnitude < 0.3 then
		return
	end
	local side, eye = SkillBolt.sideOf(a, b)
	local sign = if rng:NextNumber() < 0.5 then -1 else 1
	local from = a
	local last = tip or 0.35
	for i = 1, beams do
		local to = if i == beams
			then b
			else a:Lerp(b, (i + rng:NextNumber(-0.12, 0.12)) / beams) + side * sign * throw * rng:NextNumber(
				0.1,
				0.4
			)
		local w0 = width * (1 - (1 - last) * (i - 1) / beams)
		local w1 = width * (1 - (1 - last) * i / beams)
		local t = throw * sign * rng:NextNumber(0.75, 1.15)
		if not simple then
			SkillBolt.shard(from, to, side, t, w0, w1, seconds, EDGE, 0.4, 0.25, hold)
		end
		local near = eye * 0.15
		SkillBolt.shard(from + near, to + near, side, t, w0 * 0.36, w1 * 0.36, seconds, HEART, 0.9, 0, hold)
		from = to
	end
end

return SkillBolt
