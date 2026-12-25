--!strict
-- The limbs of a rooted kind with a skeleton (the rot ent, 2026-12-23): Logic/RigidMotion's optional layer for a map
-- with `limbs` (Data/MonsterRigs/<model>) and a style with `limbs` (Data/MonsterStyles). RigidMotion moves the whole
-- look on its motor as before; this layer, run after it on the same controls, turns the bones:
-- * the trunk (a chain over a stump that never turns): sways with the steps and in the wind, each bone later than the
--   one under it; keyed lean, roll, twist, and the crown's own;
-- * two arms (three bones each): keyed raise, swing, chop and elbow, given for both (`a*`) and as the right's share over
--   the left's (`d*`), so a mirrored blow only flips the signs of the shares;
-- * branches (one bone each): springs on the trunk's lean (a blow makes them whip), the wind's tremble, the arms' pull;
-- * roots (two bones each, a closed-form reach): the tips stay on their ground points whatever the body does, and step in
--   turn while it moves, by the distance travelled (no sliding); `free` roots hang on the body;
-- * a felled trunk rests on its real bones (`kG`, `kS`), its branches laid out along the ground, not through it.
-- Controls (RigidMotion's `c`; radians but where noted, h = the look's height):
--   tP tR tY        the trunk: lean forward, roll right, twist left;  cP cR cY: the crown (its last bone) besides
--   aU aS aP aE aF  the arms: raise, swing forward, chop forward about the shoulder, elbow up, elbow forward;  dU .. dF
--   bO bQ           the branches spread up (+) or hang; more tremble (rad)
--   rF              0..1 the roots let go of the ground (they hang on the body)
--   rU rA rB        the roots' tips lifted (h): all, those in front, those behind;  rD: driven into the ground (h)
--   rR rW           the tips' distance out (share, + further); writhing (h)
--   gr_ (`droop`)   0..1 the arms, branches and free roots fall limp toward the ground
--   kG kS           0..1 the trunk never under the ground / lowered onto it;  up: lifted from there (h: a bounce)
-- Pure (Lune and Roblox); every table is made once per look.

local NpcPose = require("./NpcPose")
local Pace = require("../Util/Pace")

local RigidLimbs = {}

type Vec = { number }
type Mat = { number }
export type Controls = { [string]: number }

-- The skeleton map (studs of the model itself; the look's scale is found from its bones).
export type Map = {
	trunk: { names: { string }, top: Vec, radius: { number }, foot: Vec }, -- bottom up; `foot`: x y z r of the stump
	span: number, -- between the trunk's first and last joints in the model
	arms: { { names: { string }, on: number, tip: Vec } }, -- right, left; `on`: the trunk bone it grows from
	branches: { { name: string, on: number, tip: Vec, arm: number? } }, -- `arm`: goes along with it (1 right, 2 left, 0 none)
	roots: { { names: { string }, tip: Vec } },
}
export type GaitSpec = {
	duty: number, -- share of a cycle a root stands
	lift: number, -- h, how high it steps
	tuck: number, -- share the tips are drawn in while moving
	lean: number,
	pitch: number, -- the trunk's nod, roll and twist with the steps
	roll: number,
	twist: number,
	turns: number, -- sway cycles per step cycle
}
export type Spec = {
	phases: { number }, -- each root's place in the cycle
	lag: number, -- cycle the sway comes later per trunk bone
	gaits: { [string]: GaitSpec },
	wind: { roll: number, pitch: number, hz: number }, -- the idle sway
	tremble: number, -- rad of the branches
	spring: { hz: number, damp: number, gain: number, max: number },
	arms: { swing: number, raise: number }, -- the arms' share in the steps
	tap: { every: number, time: number, lift: number }?, -- a standing root feels about now and then
	flinch: number, -- rad the trunk gives to a blow
	stun: Controls,
	pull: number, -- the branches' share of their arm's move
}

type Bone = {
	name: string,
	rest: Mat,
	p: Vec, -- joint and end at rest (body frame, studs)
	e: Vec,
	turn: Mat, -- C: the turn in the look's axes, carried by the parent
	last: Mat, -- the turn written last frame
	R: Mat, -- the posed turn and joint in the body's frame
	P: Vec,
	r: number, -- radius
}
type Limb = { bones: { Bone }, on: number, arm: number, sx: number, vx: number, sz: number, vz: number, id: number }
type Root = { a: Bone, b: Bone, n: Vec, tuck: number } -- `tuck`: a short root is drawn in less
export type Limbs = {
	k: number,
	h: number,
	trunk: { Bone },
	foot: Vec,
	arms: { Limb },
	branches: { Limb },
	roots: { Root },
	sway: number,
	leanP: number,
	leanR: number,
	ready: boolean,
}
export type Frame = {
	now: number,
	dt: number,
	snap: boolean,
	phase: number, -- the gait's
	rate: number, -- cycles per second now
	v: number,
	yawRate: number,
	move: number,
	acting: number,
	stun: number,
	weights: { [string]: number },
	seed: number,
	m: { number }, -- the motor's transform (solved): its height changes with kG, kS
	bones: { [string]: Mat },
}

local TAU = 2 * math.pi
-- A dying limb turns at most this fast (rad/s).
local FLOP = 12
local hash01 = NpcPose.hash01

local function smooth(x: number): number
	local t = math.clamp(x, 0, 1)
	return t * t * (3 - 2 * t)
end

local function noise(t: number, seed: number, ch: number): number
	local i = math.floor(t)
	local a = hash01(i + ch * 7919, seed)
	local b = hash01(i + 1 + ch * 7919, seed)
	return (a + (b - a) * smooth(t - i)) * 2 - 1
end

---------------------------------------------------------------- small linear algebra (row-major, no new tables)

local function mul(out: Mat, a: Mat, b: Mat)
	local b1, b2, b3, b4, b5, b6, b7, b8, b9 = b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9]
	for r = 0, 6, 3 do
		local x, y, z = a[r + 1], a[r + 2], a[r + 3]
		out[r + 1] = x * b1 + y * b4 + z * b7
		out[r + 2] = x * b2 + y * b5 + z * b8
		out[r + 3] = x * b3 + y * b6 + z * b9
	end
end

-- a^T * b
local function tmul(out: Mat, a: Mat, b: Mat)
	local a1, a2, a3, a4, a5, a6, a7, a8, a9 = a[1], a[2], a[3], a[4], a[5], a[6], a[7], a[8], a[9]
	for c = 1, 3 do
		local x, y, z = b[c], b[c + 3], b[c + 6]
		out[c] = a1 * x + a4 * y + a7 * z
		out[c + 3] = a2 * x + a5 * y + a8 * z
		out[c + 6] = a3 * x + a6 * y + a9 * z
	end
end

local function apply(m: Mat, x: number, y: number, z: number): (number, number, number)
	return m[1] * x + m[2] * y + m[3] * z, m[4] * x + m[5] * y + m[6] * z, m[7] * x + m[8] * y + m[9] * z
end
local function applyT(m: Mat, x: number, y: number, z: number): (number, number, number)
	return m[1] * x + m[4] * y + m[7] * z, m[2] * x + m[5] * y + m[8] * z, m[3] * x + m[6] * y + m[9] * z
end

-- A turn of `a` rad about the unit axis (x, y, z).
local function axisAngle(out: Mat, x: number, y: number, z: number, a: number)
	local c, s = math.cos(a), math.sin(a)
	local t = 1 - c
	out[1], out[2], out[3] = t * x * x + c, t * x * y - s * z, t * x * z + s * y
	out[4], out[5], out[6] = t * x * y + s * z, t * y * y + c, t * y * z - s * x
	out[7], out[8], out[9] = t * x * z - s * y, t * y * z + s * x, t * z * z + c
end

-- The shortest turn taking direction a onto b, `share` of the way.
local function shortest(out: Mat, ax: number, ay: number, az: number, bx: number, by: number, bz: number, share: number)
	local x, y, z = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
	local s = math.sqrt(x * x + y * y + z * z)
	local angle = math.atan2(s, ax * bx + ay * by + az * bz)
	if s < 1e-9 then
		axisAngle(out, 1, 0, 0, 0)
	else
		axisAngle(out, x / s, y / s, z / s, angle * share)
	end
end

local A: Mat = table.create(9, 0)
local B: Mat = table.create(9, 0)
local C: Mat = table.create(9, 0)
local ONE: Mat = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }

-- turn = Y(yaw) * X(-forward) * Z(roll)
local function euler(out: Mat, forward: number, yaw: number, roll: number)
	axisAngle(A, 0, 1, 0, yaw)
	axisAngle(B, 1, 0, 0, -forward)
	mul(C, A, B)
	axisAngle(A, 0, 0, 1, roll)
	mul(out, C, A)
end

---------------------------------------------------------------- the skeleton

-- The limbs of a look from its map and its bones at rest in the look's frame (`frame(name)`: rotation, joint); nil when
-- a bone is missing (the old model without a skeleton).
function RigidLimbs.build(map: Map, h: number, frame: (string) -> (Mat?, Vec?)): Limbs?
	local missing = false
	local function joint(name: string): (Mat, Vec)
		local rest, p = frame(name)
		if not rest or not p then
			missing = true
			return ONE, { 0, 0, 0 }
		end
		return rest, p
	end
	local _, first = joint(map.trunk.names[1])
	local _, last = joint(map.trunk.names[#map.trunk.names])
	if missing then
		return nil
	end
	local k = math.sqrt((last[1] - first[1]) ^ 2 + (last[2] - first[2]) ^ 2 + (last[3] - first[3]) ^ 2) / map.span
	local function chain(names: { string }, tip: Vec, radius: { number }): { Bone }
		local out: { Bone } = {}
		for i, name in names do
			local rest, p = joint(name)
			out[i] = {
				name = name,
				rest = rest,
				p = p,
				e = { tip[1] * k, tip[2] * k, tip[3] * k },
				turn = table.clone(ONE),
				last = table.clone(ONE),
				R = table.clone(ONE),
				P = table.clone(p),
				r = (radius[i] or radius[#radius]) * k,
			}
			if i > 1 then
				out[i - 1].e = p
			end
		end
		return out
	end
	local count = 0
	local function limb(names: { string }, on: number, tip: Vec, radius: number, arm: number): Limb
		count += 1
		return {
			bones = chain(names, tip, { radius }),
			on = on,
			arm = arm,
			sx = 0,
			vx = 0,
			sz = 0,
			vz = 0,
			id = count,
		}
	end
	local arms, branches, roots = {}, {}, {}
	for i, a in map.arms do
		arms[i] = limb(a.names, a.on, a.tip, 0.12, i)
	end
	for i, b in map.branches do
		branches[i] = limb({ b.name }, b.on, b.tip, 0.18, b.arm or 0)
	end
	for i, r in map.roots do
		local bones = chain(r.names, r.tip, { 0.2, 0.05 })
		local a, b = bones[1], bones[2]
		-- the knee bends in the root's own upright plane, up
		local x, z = b.e[1] - a.p[1], b.e[3] - a.p[3]
		local d = math.max(1e-6, math.sqrt(x * x + z * z))
		roots[i] = { a = a, b = b, n = { z / d, 0, -x / d }, tuck = d }
	end
	local longest = 1e-6
	for _, root in roots do
		longest = math.max(longest, root.tuck)
	end
	for _, root in roots do
		root.tuck = (root.tuck / longest) ^ 1.5
	end
	local trunk = chain(map.trunk.names, map.trunk.top, map.trunk.radius)
	if missing then
		return nil
	end
	local f = map.trunk.foot
	return {
		k = k,
		h = h,
		trunk = trunk,
		foot = { f[1] * k, f[2] * k, f[3] * k, f[4] * k },
		arms = arms,
		branches = branches,
		roots = roots,
		sway = 0,
		leanP = 0,
		leanR = 0,
		ready = false,
	}
end

-- Places `bone` (its `turn` set) after its parent (nil: the stump, which never turns).
local function place(bone: Bone, parent: Bone?)
	if parent then
		local x, y, z = apply(parent.R, bone.p[1] - parent.p[1], bone.p[2] - parent.p[2], bone.p[3] - parent.p[3])
		bone.P[1], bone.P[2], bone.P[3] = parent.P[1] + x, parent.P[2] + y, parent.P[3] + z
		mul(bone.R, parent.R, bone.turn)
	else
		bone.P[1], bone.P[2], bone.P[3] = bone.p[1], bone.p[2], bone.p[3]
		for i = 1, 9 do
			bone.R[i] = bone.turn[i]
		end
	end
end

-- (`most`: rad it may have turned since the last frame: a limb caught under the falling trunk swings aside, it never
-- flips over in one frame)
local function write(bones: { [string]: Mat }, bone: Bone, most: number?)
	local turn, last = bone.turn, bone.last
	if most then
		-- turn * last^T
		for i = 0, 6, 3 do
			for j = 1, 3 do
				local jj = (j - 1) * 3
				B[i + j] = turn[i + 1] * last[jj + 1] + turn[i + 2] * last[jj + 2] + turn[i + 3] * last[jj + 3]
			end
		end
		local x, y, z = B[8] - B[6], B[3] - B[7], B[4] - B[2]
		local s = math.sqrt(x * x + y * y + z * z)
		local angle = math.atan2(s, B[1] + B[5] + B[9] - 1)
		if angle > most then
			if s < 1e-6 then
				x, y, z, s = 1, 0, 0, 1
			end
			axisAngle(B, x / s, y / s, z / s, most)
			mul(C, B, last)
			for i = 1, 9 do
				turn[i] = C[i]
			end
		end
	end
	for i = 1, 9 do
		last[i] = turn[i]
	end
	-- Transform = rest^-1 * turn * rest
	local out = bones[bone.name]
	if not out then
		out = table.create(9, 0)
		bones[bone.name] = out
	end
	mul(A, bone.turn, bone.rest)
	tmul(out, bone.rest, A)
end

---------------------------------------------------------------- the layers

-- Turns the placed `bone` so that its direction goes a `share` of the way to straight down (droop), then up again as far
-- as its end would go under the ground (the motor's transform `m`).
local function fall(bone: Bone, parent: Bone?, m: { number }, droop: number, floor: boolean)
	local ex, ey, ez = apply(bone.R, bone.e[1] - bone.p[1], bone.e[2] - bone.p[2], bone.e[3] - bone.p[3])
	local x, y, z = apply(m, ex, ey, ez)
	local L = math.max(1e-6, math.sqrt(x * x + y * y + z * z))
	x, y, z = x / L, y / L, z / L
	local flatLen = math.sqrt(x * x + z * z)
	local pitch = math.atan2(y, flatLen)
	local want = pitch + (-math.pi / 2 - pitch) * droop
	if floor then
		local at = m[4] * bone.P[1] + m[5] * bone.P[2] + m[6] * bone.P[3] + m[11]
		local least = math.asin(math.clamp((bone.r - at) / L, -1, 0.9))
		if want < least then
			want = least
		end
	end
	if math.abs(want - pitch) < 1e-5 then
		return
	end
	-- about the horizontal axis across it (a limb straight up or down: any)
	local ax, az = 1, 0
	if flatLen > 1e-3 then
		ax, az = -z / flatLen, x / flatLen
	end
	-- (a turn of +a about (-z, 0, x) lifts the direction)
	local bx, by, bz = applyT(m, ax, 0, az)
	axisAngle(B, bx, by, bz, want - pitch)
	mul(C, B, bone.R)
	for i = 1, 9 do
		bone.R[i] = C[i]
	end
	if parent then
		tmul(bone.turn, parent.R, C)
	else
		for i = 1, 9 do
			bone.turn[i] = C[i]
		end
	end
end

-- The two bones of a root reaching the point (x, y, z) of the body's frame: the knee opens or shuts to the distance,
-- then the whole turns the shortest way; at rest both are at rest.
local function reach(root: Root, x: number, y: number, z: number)
	local a, b, n = root.a, root.b, root.n
	local ux, uy, uz = b.p[1] - a.p[1], b.p[2] - a.p[2], b.p[3] - a.p[3]
	local wx, wy, wz = b.e[1] - b.p[1], b.e[2] - b.p[2], b.e[3] - b.p[3]
	x, y, z = x - a.p[1], y - a.p[2], z - a.p[3]
	local d2 = x * x + y * y + z * z
	-- |u + R(n, q) w|^2 = |u|^2 + |w|^2 + 2 (K + P cos q + Q sin q)
	local un, wn = ux * n[1] + uy * n[2] + uz * n[3], wx * n[1] + wy * n[2] + wz * n[3]
	local K = un * wn
	local P = ux * wx + uy * wy + uz * wz - K
	local cx, cy, cz = n[2] * wz - n[3] * wy, n[3] * wx - n[1] * wz, n[1] * wy - n[2] * wx
	local Q = ux * cx + uy * cy + uz * cz
	local uu, ww = ux * ux + uy * uy + uz * uz, wx * wx + wy * wy + wz * wz
	local top = math.sqrt(P * P + Q * Q)
	local rest = math.atan2(Q, P)
	-- (the knee never folds past 130 degrees; it bends up: the skeleton keeps it over the line from base to tip)
	local q = rest + math.acos(math.clamp(((d2 - uu - ww) / 2 - K) / math.max(top, 1e-9), -0.64, 1))
	axisAngle(b.turn, n[1], n[2], n[3], q)
	local rx, ry, rz = apply(b.turn, wx, wy, wz)
	local ex, ey, ez = ux + rx, uy + ry, uz + rz
	shortest(a.turn, ex, ey, ez, x, y, z, 1)
	place(a, nil)
	place(b, a)
end

-- One frame: turns every bone into `f.bones`; lifts or lowers `f.m` onto the ground where keyed.
function RigidLimbs.step(limbs: Limbs, spec: Spec, c: Controls, f: Frame)
	local h, now, dt, m = limbs.h, f.now, f.dt, f.m
	local move = f.move
	local still = 1 - move
	local calm = (1 - f.acting) * (1 - f.stun)
	local droop = math.clamp(c.droop or 0, 0, 1)
	local alive = 1 - droop
	if f.stun > 0.005 then
		for key, v in spec.stun do
			c[key] = (c[key] or 0) + v * f.stun
		end
	end
	-- the gaits' numbers by their weights
	local duty, lift, tuck, lean, pitch, roll, twist, turns = 0, 0, 0, 0, 0, 0, 0, 0
	for name, w in f.weights do
		local g = spec.gaits[name]
		if g and w > 0 then
			duty += g.duty * w
			lift += g.lift * w
			tuck += g.tuck * w
			lean += g.lean * w
			pitch += g.pitch * w
			roll += g.roll * w
			twist += g.twist * w
			turns += g.turns * w
		end
	end
	duty = math.clamp(duty, 0.2, 0.9)
	limbs.sway = (limbs.sway + dt * f.rate * turns) % 1
	local tt = now + f.seed * 5.1

	-- the trunk
	local trunk = limbs.trunk
	local n = #trunk
	local tP, tR, tY = c.tP or 0, c.tR or 0, c.tY or 0
	local under = 1 - 0.75 * f.acting
	for i, bone in trunk do
		local late = (i - 1) * spec.lag
		local s = TAU * (limbs.sway - late)
		local w = TAU * (spec.wind.hz * tt - late)
		local gait, wind = move * under * alive, (still * calm + 0.25 * f.acting) * alive
		local forward = (
			tP
			+ (lean + pitch * math.sin(2 * s + 0.6)) * gait
			+ spec.wind.pitch * math.sin(0.61 * w) * wind
		) / n
		local right = (tR + roll * math.sin(s) * gait + spec.wind.roll * math.sin(w) * wind) / n
		local left = (tY + twist * math.sin(s + 0.9) * gait) / n
		if i == n then
			forward += c.cP or 0
			right += c.cR or 0
			left += c.cY or 0
		end
		euler(bone.turn, forward, left, -right)
		place(bone, trunk[i - 1])
	end

	-- the branches' springs feel the trunk's middle lean (the motor's tilt and the bones')
	local mid = trunk[n]
	local ux, uy, uz = apply(m, mid.R[2], mid.R[5], mid.R[8])
	local leanP, leanR = math.atan2(-uz, math.max(uy, 0.2)), math.atan2(ux, math.max(uy, 0.2))
	local dP, dR = leanP - limbs.leanP, leanR - limbs.leanR
	limbs.leanP, limbs.leanR = leanP, leanR
	if f.snap or not limbs.ready then
		dP, dR = 0, 0
		limbs.ready = true
	end
	local sp = spec.spring
	local function spring(limb: Limb, gain: number, hz: number)
		if f.snap then
			limb.sx, limb.vx, limb.sz, limb.vz = 0, 0, 0, 0
			return
		end
		if dt <= 0 then
			return
		end
		local om = TAU * hz
		-- it stays behind by the trunk's move, then swings after it
		limb.sx = math.clamp(limb.sx - dP * gain, -sp.max, sp.max)
		limb.sz = math.clamp(limb.sz - dR * gain, -sp.max, sp.max)
		local left = dt
		while left > 1e-6 do
			local s = math.min(left, 1 / 60)
			limb.vx += (-om * om * limb.sx - 2 * sp.damp * om * limb.vx) * s
			limb.vz += (-om * om * limb.sz - 2 * sp.damp * om * limb.vz) * s
			limb.sx += limb.vx * s
			limb.sz += limb.vz * s
			left -= s
		end
	end

	-- a felled trunk rests on its bones: the lowest of the stump, the joints and the top
	local kG, kS = c.kG or 0, c.kS or 0
	if kG > 0 or kS > 0 then
		local foot = limbs.foot
		local low = m[4] * foot[1] + m[5] * foot[2] + m[6] * foot[3] + m[11] - foot[4]
		for i, bone in trunk do
			local P = bone.P
			low = math.min(low, m[4] * P[1] + m[5] * P[2] + m[6] * P[3] + m[11] - bone.r)
			if i == n then
				local x, y, z = apply(bone.R, bone.e[1] - bone.p[1], bone.e[2] - bone.p[2], bone.e[3] - bone.p[3])
				low = math.min(low, m[4] * (P[1] + x) + m[5] * (P[2] + y) + m[6] * (P[3] + z) + m[11] - bone.r)
			end
		end
		m[11] -= low * math.min(1, if low < 0 then math.max(kG, kS) else kS)
	end
	m[11] += (c.up or 0) * h

	-- the arms: chop * swing * raise at the shoulder, the elbow over the other two
	-- (dying: how far a limb may turn in this frame)
	local most: number? = if kG > 0 and not f.snap then FLOP * dt else nil
	local quake = spec.tremble * alive + (c.bQ or 0)
	for side, arm in limbs.arms do
		local s = if side == 1 then 1 else -1
		local U = (c.aU or 0) + s * (c.dU or 0)
		local S = (c.aS or 0) + s * (c.dS or 0)
		local P = (c.aP or 0) + s * (c.dP or 0)
		local E = (c.aE or 0) + s * (c.dE or 0)
		local F = (c.aF or 0) + s * (c.dF or 0)
		spring(arm, sp.gain * 0.6, sp.hz * 0.8)
		local step = TAU * (limbs.sway - 0.18)
		local gait = move * under * alive
		U += spec.arms.raise * math.sin(2 * step + side) * gait
		S += s * spec.arms.swing * math.sin(step) * gait
		local parent = trunk[arm.on]
		for i, bone in arm.bones do
			if i == 1 then
				axisAngle(A, 1, 0, 0, -(P + arm.sx))
				axisAngle(B, 0, 1, 0, s * S)
				mul(C, A, B)
				axisAngle(A, 0, 0, 1, s * U - arm.sz)
				mul(bone.turn, C, A)
			else
				local wob = quake * 0.5 * noise(tt * 1.7, f.seed, 40 + side * 3 + i)
				axisAngle(A, 0, 1, 0, s * F * 0.5)
				axisAngle(B, 0, 0, 1, s * (E * 0.5 + wob) - arm.sz * 0.5)
				mul(C, A, B)
				axisAngle(A, 1, 0, 0, -arm.sx * 0.5)
				mul(bone.turn, C, A)
			end
			place(bone, parent)
			fall(bone, parent, m, droop * 0.6, true)
			parent = bone
		end
	end
	for i, limb in limbs.branches do
		spring(limb, sp.gain, sp.hz * (0.85 + 0.3 * hash01(i, f.seed)))
		local bone = limb.bones[1]
		local forward, right = limb.sx, limb.sz
		forward += quake * noise(tt * 2.3, f.seed, 20 + i)
		right += quake * noise(tt * 2.1, f.seed, 30 + i)
		if limb.arm > 0 then
			-- goes along with its arm's blow
			local s = if limb.arm == 1 then 1 else -1
			forward += ((c.aP or 0) + s * (c.dP or 0) + 0.5 * ((c.aS or 0) + s * (c.dS or 0))) * spec.pull
		end
		-- spread: outward and up, about the axis across the branch
		local x, z = bone.e[1] - bone.p[1], bone.e[3] - bone.p[3]
		local d = math.max(1e-6, math.sqrt(x * x + z * z))
		euler(A, forward, 0, -right)
		for j = 1, 9 do
			bone.turn[j] = A[j]
		end
		local open = c.bO or 0
		if open ~= 0 then
			axisAngle(B, -z / d, 0, x / d, open)
			mul(C, bone.turn, B)
			for j = 1, 9 do
				bone.turn[j] = C[j]
			end
		end
		local parent = trunk[limb.on]
		place(bone, parent)
		fall(bone, parent, m, droop * 0.45, kG > 0)
		write(f.bones, bone, most)
	end
	for _, bone in trunk do
		write(f.bones, bone)
	end
	for _, arm in limbs.arms do
		for _, bone in arm.bones do
			write(f.bones, bone, most)
		end
	end

	-- the roots: each tip's point on the ground (the look's frame at rest), then in the body's frame
	local free = math.clamp(c.rF or 0, 0, 1)
	local rU, rA, rB, rD, rR, rW = c.rU or 0, c.rA or 0, c.rB or 0, c.rD or 0, c.rR or 0, c.rW or 0
	local perCycle = if f.rate > 1e-3 then f.v / f.rate else 0
	local turnCycle = if f.rate > 1e-3 then math.clamp(f.yawRate / f.rate, -0.7, 0.7) else 0
	local tap = spec.tap
	for i, root in limbs.roots do
		local e = root.b.e
		local r = math.max(1e-6, math.sqrt(e[1] * e[1] + e[3] * e[3]))
		local ahead = -e[3] / r -- 1 in front, -1 behind
		local out = 1 + rR - tuck * root.tuck * move
		local up = rU + rA * math.max(0, ahead) ^ 0.7 + rB * math.max(0, -ahead) ^ 0.7
		local x, z = e[1], e[3]
		if move > 0.002 then
			local u = (f.phase + (spec.phases[i] or 0)) % 1
			local s: number
			if u < duty then
				s = u / duty - 0.5
			else
				-- off the ground quickly, reaching forward, set down
				local q = (u - duty) / (1 - duty)
				s = 0.5 - smooth(q)
				local arch = math.sin(math.pi * q ^ 0.85)
				up += lift * arch * move
				out -= 0.12 * arch * move
			end
			local a = -s * duty * turnCycle * move
			local ca, sa = math.cos(a), math.sin(a)
			x, z = ca * x + sa * z, -sa * x + ca * z
			x, z = x * out, z * out + s * duty * perCycle * move
		else
			x, z = x * out, z * out
		end
		if tap and calm * still > 0.01 and droop == 0 then
			local t0 = tt + hash01(i, f.seed + 3) * tap.every
			local slot = math.floor(t0 / tap.every)
			local lt = (t0 - slot * tap.every) / tap.time
			if lt < 1 and hash01(slot * 13 + i, f.seed) < 0.55 then
				-- feels about: up, a little in and aside, down on its own place again
				local arch = math.sin(math.pi * lt) ^ 2 * calm * still
				local side = math.sin(TAU * lt) * 0.12 * arch
				up += tap.lift * arch
				x, z = x * (1 - 0.1 * arch) - z * side, z * (1 - 0.1 * arch) + x * side
			end
		end
		if rW ~= 0 then
			up += rW * (0.5 + 0.5 * noise(tt * 3, f.seed, 50 + i))
			x += rW * h * noise(tt * 2.6, f.seed, 60 + i)
			z += rW * h * noise(tt * 2.8, f.seed, 70 + i)
		end
		local y = e[2] + (up - rD) * h
		-- the body's frame: m^-1 of the ground point
		local gx, gy, gz = applyT(m, x - m[10], y - m[11], z - m[12])
		if free > 0 then
			-- hanging on the body, limp ones sagging to the ground
			local bx, by, bz = x, y, z
			if droop > 0 then
				local wx, wy, wz = apply(m, x, y, z)
				wx, wy, wz = wx + m[10], wy + m[11], wz + m[12]
				wy = math.max(e[2] * 0.6, wy - droop * 0.13 * h)
				bx, by, bz = applyT(m, wx - m[10], wy - m[11], wz - m[12])
			end
			gx, gy, gz = gx + (bx - gx) * free, gy + (by - gy) * free, gz + (bz - gz) * free
			-- (a limp root hangs out from the stump, it does not fold back into it)
			local p = root.a.p
			local dx, dy, dz = gx - p[1], gy - p[2], gz - p[3]
			local d = math.max(1e-6, math.sqrt(dx * dx + dy * dy + dz * dz))
			local least = 0.9 * free * droop * math.sqrt((e[1] - p[1]) ^ 2 + (e[2] - p[2]) ^ 2 + (e[3] - p[3]) ^ 2)
			if d < least then
				local f1 = least / d
				gx, gy, gz = p[1] + dx * f1, p[2] + dy * f1, p[3] + dz * f1
			end
		end
		reach(root, gx, gy, gz)
		if kG > 0 then
			fall(root.a, nil, m, 0, true)
			place(root.b, root.a)
			fall(root.b, root.a, m, 0, true)
		end
		write(f.bones, root.a, most)
		write(f.bones, root.b, most)
	end
end

Pace.tick()

return RigidLimbs
