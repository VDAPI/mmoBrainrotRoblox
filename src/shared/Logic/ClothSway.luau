--!strict
-- Owner 2026-12-07: the swing of the hanging pieces of a class kit (Data/ClassKits.SWAY) from the character's motion.
-- Pure: speeds in the character's frame (forward = -Z), angles in radians; Controllers/ClothController applies them.

local Config = require("../Config")

local ClothSway = {}

local C = Config.Cloth

-- Target (pitch, roll) of a piece: pitch < 0 swings the bottom backwards (around the torso's X axis), roll tilts it
-- sideways. `forward`, `right` and `up` are the root's velocity in its own frame (studs/s), `t` the clock, `phase` a
-- per-panel offset (every piece of one panel shares it, so trims stay on their cloth).
function ClothSway.target(
	side: string,
	amp: number,
	forward: number,
	right: number,
	up: number,
	t: number,
	phase: number
): (number, number)
	local run = math.clamp(forward / C.runSpeed, -0.4, 1)
	local fall = math.clamp(-up / C.fallSpeed, 0, 1)
	local share = if side == "front" then C.front else 1
	local speed = math.clamp(math.sqrt(forward * forward + right * right) / C.runSpeed, 0, 1)
	local flutter = math.sin(t * C.flutterHz * math.pi * 2 + phase) * C.flutter * (0.4 + speed)
	local pitch = -(run * C.pitch + fall * C.fall) * share * amp + flutter * amp
	local roll = -math.clamp(right / C.runSpeed, -1, 1) * C.roll * amp -- trails the side move
	return pitch, roll
end

-- One spring step from `current` towards `target` over `dt` seconds.
function ClothSway.step(current: number, target: number, dt: number): number
	return current + (target - current) * math.min(1, dt * C.stiffness)
end

-- Owner 2026-12-08 ("stroje się bugują"): a rigid tabard, skirt or cape must not let the legs through when they swing.
-- A panel hangs `hem` studs below its hinge (y, z) in the frame of the part it hangs on (+Y up, -Z forward), its face
-- towards the body `inner` studs (z) from the hinge, across x0..x1. A limb is a segment a -> b along its axis, `w` half
-- its width (x) and `r` half its depth (z) at a, `wb` and `rb` at b (a robe's tube widening down the leg; nil = as at a).
export type Panel = { y: number, z: number, hem: number, inner: number, x0: number, x1: number }
export type Limb = {
	ax: number,
	ay: number,
	az: number,
	bx: number,
	by: number,
	bz: number,
	w: number,
	r: number,
	wb: number?,
	rb: number?,
}

local SAMPLES = 6

-- Studio round 8 (2026-12-09): attributes of a leg (Vector2: half width across, half depth front to back) when kit
-- pieces round it reach further than the leg itself, at its top and bottom end (Util/AvatarBuild, Logic/ClassKit.legReach):
-- a limb's w, r and wb, rb (Controllers/ClothController).
ClothSway.REACH_TOP = "ClothReachTop"
ClothSway.REACH_BOTTOM = "ClothReachBottom"

-- The pitch limit that keeps the panel off every limb (Config.Cloth.margin): a front panel needs pitch >= the bound
-- (it swings forward, out of the way of a thigh coming up), a back panel pitch <= the bound (a cape stops at the
-- calves and the back instead of passing through them). No limb under the panel = no limit (the widest swing).
function ClothSway.bound(side: string, panel: Panel, limbs: { Limb }): number
	local front = side == "front"
	local top = panel.y - 0.05
	local bottom = panel.y - panel.hem
	local face = panel.z + panel.inner
	local limit = if front then -C.maxSwing else C.maxSwing
	for _, limb in limbs do
		-- the part of the limb between the hinge and the hem
		local ay, by = limb.ay, limb.by
		local lo, hi = math.min(ay, by), math.max(ay, by)
		if hi < bottom or lo > top then
			continue
		end
		local from, to = math.max(lo, bottom), math.min(hi, top)
		local span = by - ay
		for i = 0, SAMPLES do
			local y = from + (to - from) * i / SAMPLES
			local t = if math.abs(span) > 1e-6 then (y - ay) / span else 0
			local x = limb.ax + (limb.bx - limb.ax) * t
			local z = limb.az + (limb.bz - limb.az) * t
			local w = limb.w + ((limb.wb or limb.w) - limb.w) * t
			local r = limb.r + ((limb.rb or limb.r) - limb.r) * t
			if x + w < panel.x0 - C.margin or x - w > panel.x1 + C.margin then
				continue
			end
			local dy = panel.y - y
			if dy <= 0.05 then
				continue
			end
			if front then
				-- the face must stay in front of the limb's front: face - dy * tan(pitch) <= z - r - margin
				local need = math.atan2(face - (z - r) + C.margin, dy)
				limit = math.max(limit, need)
			else
				-- behind the limb's back: face + dy * tan(-pitch) >= z + r + margin
				local need = -math.atan2((z + r) + C.margin - face, dy)
				limit = math.min(limit, need)
			end
		end
	end
	return math.clamp(limit, -C.maxSwing, C.maxSwing)
end

-- The pitch a panel takes: its spring value, kept off the limbs by `bound`.
function ClothSway.keep(side: string, pitch: number, bound: number): number
	if side == "front" then
		return math.max(pitch, bound)
	end
	return math.min(pitch, bound)
end

return ClothSway
