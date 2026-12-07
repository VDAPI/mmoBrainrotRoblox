--!strict
-- Maths of the Blender skill-effect meshes (owner 2026-12-07, Data/VfxMeshes; client/Vfx/MeshFx plays them): the
-- part's size and its offset from the caller's frame for a size in studs (from the mesh's own size, so a mesh exported
-- at any scale fits), the life curve of a played mesh (scale, fade, sink), and the arcs that cover a sweep. Pure, so it
-- is tested in Lune.

local VfxMeshes = require("../Data/VfxMeshes")

export type Vec = { x: number, y: number, z: number }

local VfxMesh = {}

local function axisOf(v: Vec, axis: string): number
	return if axis == "z" then v.z elseif axis == "y" then v.y else v.x
end

-- The part's size and the offset of its centre from the caller's frame (in the frame's space) for `measure` studs of
-- the spec's measure (a radius, a length); `height` (studs) replaces the scaled height when given. A degenerate mesh
-- (no extent on the measured axis) keeps its own size.
function VfxMesh.fit(spec: VfxMeshes.Spec, native: Vec, measure: number, height: number?): (Vec, Vec)
	local along = axisOf(native, spec.axis)
	local k = if along > 1e-6 then math.max(0, measure) * spec.span / along else 1
	local size = { x = native.x * k, y = if height then math.max(0, height) else native.y * k, z = native.z * k }
	local offset = { x = 0, y = 0, z = 0 }
	if spec.anchor == "base" then
		offset.y = size.y / 2
	elseif spec.anchor == "front" then
		offset.z = -(math.max(0, measure) * (spec.front or 1) - size.z / 2)
	end
	return size, offset
end

-- A timing by name (Data/VfxMeshes.timing), else the table itself; nil names fall back to `hold`.
function VfxMesh.timing(t: (string | VfxMeshes.Timing)?): VfxMeshes.Timing
	if type(t) == "table" then
		return t
	end
	local named = if type(t) == "string" then VfxMeshes.timing[t] else nil
	return named or VfxMeshes.timing.hold
end

-- The state of a played mesh `t` seconds into a life of `life` seconds:
--   scale  of the full size (from -> 1 over `grow`, ease out; then towards endScale while fading)
--   fade   0 (shown at its own transparency) .. 1 (gone), quad in from `fadeAt`
--   sink   share of its height under the anchor (rising from 1 to 0 while it grows, back to 0.7 while fading; 0 when
--          the timing has no sink)
--   done   true at the end of the life
function VfxMesh.sample(timing: VfxMeshes.Timing, life: number, t: number): (number, number, number, boolean)
	local u = if life > 0 then math.clamp(t / life, 0, 1) else 1
	local g = if timing.grow > 0 then math.clamp(u / timing.grow, 0, 1) else 1
	local eased = 1 - (1 - g) * (1 - g)
	local scale = timing.from + (1 - timing.from) * eased
	local f = 0
	if u > timing.fadeAt then
		f = if timing.fadeAt < 1 then math.clamp((u - timing.fadeAt) / (1 - timing.fadeAt), 0, 1) else 1
		scale *= 1 + (timing.endScale - 1) * f
	end
	local sink = if timing.sink then math.max(1 - eased, 0.7 * f) else 0
	return scale, f * f, sink, u >= 1
end

-- The transparency between a mesh's own `base` (fade 0) and fully gone (fade 1).
function VfxMesh.alpha(base: number, fade: number): number
	local b = math.clamp(base, 0, 1)
	return b + (1 - b) * math.clamp(fade, 0, 1)
end

-- The arcs of `arc` degrees that cover a sweep from `from` to `to` degrees: their centre angles (degrees) and the
-- share of the sweep at which each one is drawn (its delay). One arc for a sweep up to 1.15 x `arc`.
function VfxMesh.arcs(from: number, to: number, arc: number): { { angle: number, at: number } }
	local span = math.abs(to - from)
	local n = if arc > 0 then math.max(1, math.ceil(span / arc - 0.15)) else 1
	local list = {}
	for i = 1, n do
		local share = (i - 0.5) / n
		table.insert(list, { angle = from + (to - from) * share, at = (i - 1) / n })
	end
	return list
end

return VfxMesh
