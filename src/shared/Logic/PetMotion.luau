--!strict
-- Owner 2026-12-11 (pets remade in Blender, tools/pets): the motion of a skinned pet's bones (Data/PetRigs). Pure (runs
-- in Lune): client/Anim/PetRig reads every bone's rest turn, position and parent in the pet root's space (front -Z, up
-- +Y, the feet at y = 0) and writes the Transforms returned here each frame.
--   * quad (fox, snow fox, hound, cat): Logic/QuadMotion (gaits by speed, idle, fidgets) and, standing long enough, the
--     sit of Data/PetRigs (QuadPose controls with the feet planted) eased in and out;
--   * owl and dragon: in the air beside the owner: the wings (modelled half spread) beating (the owl glides now and
--     then on the move), the body leaning into the flight, legs tucked, head looking about;
--   * frog: sits; on the move it hops (a fixed time in the air, the hop as long as the pace needs), the hind legs
--     pushing off and thrown back, the front legs swept back then reaching for the landing, none of them sinking into
--     the ground (Data/PetRigs `tips`); the throat pulses when it sits;
--   * wisp: floats, the flames flicker and trail behind on the move, the arms wave, the tail curls, the crystals orbit;
--   * wraith (postac.pet_duszek: a hooded cloak): floats, the hood looks about, its peak (Flame bones) sways after it, the
--     sleeves (Arm) close round the heart, the tatters (Lick at the sides, Tail behind) wave and trail (in a run further
--     back and longer), the crystals orbit.
-- Every pet blinks (its Lid bones about their side axis, Data/PetRigs `lids`).
-- A turn is in model axes at rest and composes on the parent's (world = parent * local); a bone's Transform is
-- rest^-1 * local * rest (Logic/QuadPose's convention). Pitch: rx(+) lifts the front (-Z); rz(+) lifts the right (+X)
-- side; ry(+) turns the front toward -X (left).

local NpcPose = require("./NpcPose")
local PetRigs = require("../Data/PetRigs")
local QuadMotion = require("./QuadMotion")
local QuadPose = require("./QuadPose")

local PetMotion = {}

type Vec = { number }
type Mat = { number }

export type Input = {
	now: number,
	dt: number,
	speed: number, -- ground speed, studs per second
	yawRate: number, -- radians per second, + turns left
	still: number, -- seconds it has stood (or hovered) in one place
	snap: boolean?, -- a pose set at once (no easing)
}

export type Instance = {
	model: string,
	rig: PetRigs.Rig,
	bones: { [string]: QuadPose.Bone },
	seed: number,
	quad: QuadMotion.Instance?,
	skel: QuadPose.Skeleton?,
	scale: number, -- the bones' scale against the lengths of Data/PetRigs (the model's own)
	unit: number, -- the pet's size: the hind hip's height (quad), the hind leg's reach (frog), the body's height
	sit: number, -- 0..1 (quad)
	nextBlink: number,
	blinkAt: number,
	double: boolean,
	phase: number, -- wingbeat, hop or (wraith) flutter phase
	move: number, -- 0..1 eased "on the move"
	air: number, -- frog: 0..1 through the current hop, -1 on the ground
	hopLength: number, -- frog: studs of the current hop
	nextCroak: number,
	croakAt: number,
	look: number, -- head yaw it eases to
	lookTarget: number,
	nextLook: number,
	glide: number, -- owl: 0..1
	rush: number, -- wraith: 0..1 eased from a walk's pace to a run's
	nextYawn: number,
	yawnAt: number,
	lastNow: number,
}

local IDENTITY = NpcPose.IDENTITY
local mul, transpose, apply, axisAngle = NpcPose.mul, NpcPose.transpose, NpcPose.apply, NpcPose.axisAngle
local M = PetRigs.MOTION

local function rx(a: number): Mat
	return if a == 0 then IDENTITY else axisAngle({ 1, 0, 0 }, a)
end
local function ry(a: number): Mat
	return if a == 0 then IDENTITY else axisAngle({ 0, 1, 0 }, a)
end
local function rz(a: number): Mat
	return if a == 0 then IDENTITY else axisAngle({ 0, 0, 1 }, a)
end

local function hash01(n: number, seed: number): number
	local x = math.sin(n * 12.9898 + seed * 78.233) * 43758.5453
	return x - math.floor(x)
end

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

local function approach(v: number, target: number, rate: number, dt: number): number
	return v + (target - v) * math.min(1, rate * dt)
end

local function sub(a: Vec, b: Vec): Vec
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end

local function len(a: Vec): number
	return math.sqrt(a[1] * a[1] + a[2] * a[2] + a[3] * a[3])
end

local function cross(a: Vec, b: Vec): Vec
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end

-- The Transform of a turn (model axes, on the parent's) and a shift (model axes) of a bone.
local function entry(bone: QuadPose.Bone, turn: Mat, shift: Vec?): { rot: Mat, offset: Vec? }
	local rest = bone.rest
	return {
		rot = mul(mul(transpose(rest), turn), rest),
		offset = if shift then apply(transpose(rest), shift) else nil,
	}
end

local function put(inst: Instance, out: QuadPose.Posed, name: string, turn: Mat, shift: Vec?)
	local bone = inst.bones[name]
	if bone then
		out[name] = entry(bone, turn, shift)
	end
end

-- How far the lids are closed (0 open .. 1 shut): a blink every few seconds, now and then a double one.
local function blinkAmount(inst: Instance, now: number): number
	if now >= inst.nextBlink or now < inst.blinkAt then
		local n = math.floor(now * 7)
		inst.blinkAt = now
		inst.double = hash01(n, inst.seed) < 0.18
		local every = M.blinkEvery
		inst.nextBlink = now + every[1] + hash01(n + 5, inst.seed) * (every[2] - every[1])
	end
	local T = M.blinkTime
	local function one(t: number): number
		if t < 0 or t > T then
			return 0
		end
		return math.sin(t / T * math.pi)
	end
	local t = now - inst.blinkAt
	local v = one(t)
	if inst.double then
		v = math.max(v, one(t - T * 1.5))
	end
	return v
end

local function lids(inst: Instance, out: QuadPose.Posed, now: number)
	local k = blinkAmount(inst, now)
	local axes = inst.rig.lids
	put(inst, out, "LidL", if k > 0 then axisAngle(axes.L, -inst.rig.blink * k) else IDENTITY)
	put(inst, out, "LidR", if k > 0 then axisAngle(axes.R, -inst.rig.blink * k) else IDENTITY)
end

-- The head's lazy look about: a new yaw every few seconds, eased to.
local function lookAbout(inst: Instance, now: number, dt: number, range: number, every: number): number
	if now >= inst.nextLook or now < inst.lastNow then
		local n = math.floor(now * 3)
		inst.lookTarget = if hash01(n + 11, inst.seed) < 0.35 then 0 else (hash01(n + 17, inst.seed) * 2 - 1) * range
		inst.nextLook = now + every * (0.6 + 0.8 * hash01(n + 23, inst.seed))
	end
	inst.look = approach(inst.look, inst.lookTarget, 3.5, dt)
	return inst.look
end

-- The turn about the joint b that opens (amount > 0) the angle between the segments a->b and b->c.
local function unfold(a: Vec, b: Vec, c: Vec, amount: number): Mat
	local n = cross(sub(b, a), sub(c, b))
	local l = len(n)
	if l < 1e-6 or amount == 0 then
		return IDENTITY
	end
	return axisAngle({ n[1] / l, n[2] / l, n[3] / l }, -amount)
end

local function pos(inst: Instance, name: string): Vec?
	local bone = inst.bones[name]
	return if bone then bone.pos else nil
end

---------------------------------------------------------------- the ground

-- Where a bone's joint is (model frame) and its world turn in a posed frame (`memo` keeps the bones placed).
type Placed = { [string]: { at: Vec, w: Mat } }
local function place(inst: Instance, out: QuadPose.Posed, name: string, memo: Placed): (Vec, Mat)
	local done = memo[name]
	if done then
		return done.at, done.w
	end
	local bone = inst.bones[name]
	local p = bone.parent
	local at: Vec = bone.pos
	local pw = IDENTITY
	if p and inst.bones[p] then
		local pat: Vec
		pat, pw = place(inst, out, p, memo)
		local d = apply(pw, sub(bone.pos, inst.bones[p].pos))
		at = { pat[1] + d[1], pat[2] + d[2], pat[3] + d[3] }
	end
	local e = out[name]
	local w = pw
	if e then
		-- Transform = rest^-1 * turn * rest
		w = mul(pw, mul(mul(bone.rest, e.rot), transpose(bone.rest)))
		if e.offset then
			local d = apply(pw, apply(bone.rest, e.offset))
			at = { at[1] + d[1], at[2] + d[2], at[3] + d[3] }
		end
	end
	memo[name] = { at = at, w = w }
	return at, w
end

-- The chains of Data/PetRigs `ground` turned up about their first joint where a joint or the tip would sink below
-- their floor: the least turn (in the upright plane through the lowest point) that lifts that point onto it, so the
-- pose stays continuous (a foot still down pushes, a tail sways along the ground).
local UP: Vec = { 0, 1, 0 }
local function keepOffGround(inst: Instance, out: QuadPose.Posed)
	local ground = inst.rig.ground
	if not ground then
		return
	end
	for _, g in ground do
		local chain = g.chain
		local floor = g.floor * inst.scale
		local reach: Vec = { g.tip[1] * inst.scale, g.tip[2] * inst.scale, g.tip[3] * inst.scale }
		local top = chain[1]
		if not inst.bones[top] or not inst.bones[chain[#chain]] then
			continue
		end
		for _ = 1, 3 do
			local memo: Placed = {}
			local pivot, w0 = place(inst, out, top, memo)
			local low, lowY = nil :: Vec?, floor
			for i = 2, #chain do
				local at = place(inst, out, chain[i], memo)
				if at[2] < lowY then
					low, lowY = at, at[2]
				end
			end
			local last, lw = place(inst, out, chain[#chain], memo)
			local d = apply(lw, reach)
			local tip = { last[1] + d[1], last[2] + d[2], last[3] + d[3] }
			if tip[2] < lowY then
				low, lowY = tip, tip[2]
			end
			if not low then
				break
			end
			local v = sub(low, pivot)
			local r = len(v)
			local axis = cross(v, UP)
			local n = len(axis)
			if r < 1e-6 or n < 1e-6 * r then
				break
			end
			local from = math.asin(math.clamp(v[2] / r, -1, 1))
			local to = math.asin(math.clamp((floor - pivot[2]) / r, -1, 1))
			-- the turn in model axes on the top bone's own: world' = R * world, so local' = parent^-1 * R * world
			local bone = inst.bones[top]
			local p = bone.parent
			local pw = if p and memo[p] then memo[p].w else IDENTITY
			local lift = axisAngle({ axis[1] / n, axis[2] / n, axis[3] / n }, to - from)
			local turn = mul(transpose(pw), mul(lift, w0))
			local e = out[top]
			out[top] = { rot = mul(mul(transpose(bone.rest), turn), bone.rest), offset = if e then e.offset else nil }
		end
	end
end

---------------------------------------------------------------- quadrupeds

-- Hanging ears (Data/PetRigs `earFly`): in a run the air carries them back and out, and they beat once a bound, a little
-- behind the body; a trot lifts them less, once a step.
local function earFly(inst: Instance, out: QuadPose.Posed)
	local fly = inst.rig.earFly
	local quad = inst.quad
	if not fly or not quad or quad.move < 0.005 then
		return
	end
	local run = quad.weights.gallop or 0
	local trot = quad.weights.trot or 0
	local lift = quad.move * (run + 0.4 * trot)
	local w = 2 * math.pi * quad.phase
	local beat = quad.move * fly.beat * (run * math.cos(w - 1.2) + 0.4 * trot * math.cos(2 * w - 1.2))
	for _, side in { -1, 1 } do
		local name = if side < 0 then "EarL" else "EarR"
		local bone, e = inst.bones[name], out[name]
		if bone then
			local turn = mul(rz(side * (fly.out * lift + 0.7 * beat)), rx(-fly.back * lift - beat))
			local own = entry(bone, turn)
			out[name] = if e then { rot = mul(own.rot, e.rot), offset = e.offset } else own
		end
	end
end

local function quadStep(inst: Instance, input: Input): QuadPose.Posed
	local rig = inst.rig
	local skel = inst.skel :: QuadPose.Skeleton
	local dt = input.dt
	local wantSit = if input.speed < 0.3 and input.still >= (rig.sitAfter or math.huge) then 1 else 0
	if input.snap then
		inst.sit = wantSit
	elseif wantSit > inst.sit then
		inst.sit = math.min(1, inst.sit + dt / M.sitIn)
	elseif wantSit < inst.sit then
		inst.sit = math.max(0, inst.sit - dt / M.sitOut)
	end
	local w = smooth(inst.sit)
	local speed = math.min(input.speed, M.quadSpeedCap * skel.L)
	local posed = QuadMotion.step(inst.quad :: QuadMotion.Instance, {
		now = input.now,
		dt = dt,
		speed = speed,
		yawRate = input.yawRate,
		combat = false,
		snap = input.snap,
		pose = if w > 0.001 then rig.sit else nil,
		poseWeight = w,
	})
	local out: QuadPose.Posed = table.clone(posed)
	earFly(inst, out)
	lids(inst, out, input.now)
	keepOffGround(inst, out)
	return out
end

---------------------------------------------------------------- flyers

local function wingbeat(inst: Instance, input: Input, hz: number): number
	inst.phase = (inst.phase + input.dt * hz * (1 + 0.25 * inst.move) * 2 * math.pi) % (2 * math.pi)
	return inst.phase
end

local function owlStep(inst: Instance, input: Input): QuadPose.Posed
	local out: QuadPose.Posed = {}
	local now, dt = input.now, input.dt
	inst.move = if input.snap
		then math.clamp(input.speed / 8, 0, 1)
		else approach(inst.move, math.clamp(input.speed / 8, 0, 1), 3, dt)
	local phase = wingbeat(inst, input, M.owlFlapHz)
	-- on the move it glides now and then: a few beats, then the wings held level
	local cycle = (now * 0.45 + hash01(1, inst.seed)) % 1
	local wantGlide = if inst.move > 0.5 and cycle < M.owlGlide then 1 else 0
	inst.glide = if input.snap then wantGlide else approach(inst.glide, wantGlide, 4, dt)
	local beat = 1 - inst.glide
	local flap = (math.sin(phase) * M.owlFlapAmp + math.rad(4)) * beat - math.rad(10) * inst.glide
	local lag = math.cos(phase) * beat
	local lean = math.rad(28) + math.rad(30) * inst.move
	local u = inst.unit
	put(inst, out, "Hips", rx(-lean), { 0, -0.025 * u * math.sin(phase) * beat, 0 })
	put(inst, out, "Chest", rx(-math.rad(6) * inst.move))
	local yaw = lookAbout(inst, now, dt, math.rad(100), 3.2) * (1 - 0.7 * inst.move)
	put(inst, out, "Neck", mul(ry(yaw * 0.5), rx(lean * 0.55)))
	put(inst, out, "Head", mul(ry(yaw * 0.5), rx(lean * 0.4 + math.rad(4) * math.sin(phase + 1) * beat)))
	put(inst, out, "EarL", rx(-math.rad(8) * inst.move))
	put(inst, out, "EarR", rx(-math.rad(8) * inst.move))
	for _, side in { -1, 1 } do
		local t = if side < 0 then "L" else "R"
		-- (modelled half spread and raised: the beat turns them about the body's length)
		put(inst, out, "Wing1" .. t, rz(side * (flap - math.rad(14))))
		put(inst, out, "Wing2" .. t, rz(-side * math.rad(18) * lag))
		put(inst, out, "Thigh" .. t, rx(-math.rad(35)))
		put(inst, out, "Shin" .. t, rx(math.rad(30)))
		put(inst, out, "Foot" .. t, rx(-math.rad(25)))
	end
	put(inst, out, "Tail1", rx(math.rad(10) + math.rad(5) * math.sin(phase - 0.8) * beat))
	lids(inst, out, now)
	return out
end

local function dragonStep(inst: Instance, input: Input): QuadPose.Posed
	local out: QuadPose.Posed = {}
	local now, dt = input.now, input.dt
	inst.move = if input.snap
		then math.clamp(input.speed / 8, 0, 1)
		else approach(inst.move, math.clamp(input.speed / 8, 0, 1), 3, dt)
	local phase = wingbeat(inst, input, M.dragonFlapHz)
	local flap = math.sin(phase) * M.dragonFlapAmp - math.rad(16)
	local lag = math.cos(phase)
	local u = inst.unit
	local t0 = now + inst.seed % 17
	-- the body dips on the downstroke, leans into the flight
	put(
		inst,
		out,
		"Hips",
		rx(-math.rad(10) * inst.move + math.rad(3) * math.cos(phase)),
		{ 0, 0.04 * u * math.sin(phase), 0 }
	)
	put(inst, out, "Spine1", rx(math.rad(3) * math.sin(phase - 0.6)))
	put(inst, out, "Chest", rx(math.rad(3) * math.sin(phase - 1.0)))
	-- a yawn now and then (the jaw)
	if now >= inst.nextYawn or now < inst.lastNow then
		inst.yawnAt = now
		inst.nextYawn = now + 9 + 7 * hash01(math.floor(now), inst.seed)
	end
	local yawnT = now - inst.yawnAt
	local yawn = if yawnT > 0 and yawnT < 1.6 then math.sin(yawnT / 1.6 * math.pi) else 0
	local yaw = lookAbout(inst, now, dt, math.rad(45), 4) * (1 - 0.6 * inst.move)
	put(inst, out, "Neck1", mul(ry(yaw * 0.4), rx(math.rad(4) * math.sin(phase - 1.4) + math.rad(8) * yawn)))
	put(inst, out, "Neck2", mul(ry(yaw * 0.3), rx(math.rad(3) * math.sin(phase - 1.8))))
	put(inst, out, "Head", mul(ry(yaw * 0.3), rx(math.rad(10) * inst.move - math.rad(6) * yawn)))
	put(inst, out, "Jaw", rx(-math.rad(32) * yawn - math.rad(3) * (0.5 + 0.5 * math.sin(t0 * 1.3))))
	put(inst, out, "EarL", rx(-math.rad(10) * inst.move + math.rad(6) * math.sin(t0 * 2.1)))
	put(inst, out, "EarR", rx(-math.rad(10) * inst.move + math.rad(6) * math.sin(t0 * 2.3 + 1)))
	for _, side in { -1, 1 } do
		local t = if side < 0 then "L" else "R"
		put(inst, out, "WingA1" .. t, rz(side * flap))
		put(inst, out, "WingA2" .. t, rz(-side * math.rad(14) * lag))
		put(inst, out, "WingF1" .. t, rz(-side * math.rad(10) * lag))
		put(inst, out, "WingF2" .. t, rz(-side * math.rad(12) * lag))
		put(inst, out, "WingF3" .. t, rz(-side * math.rad(14) * lag))
		-- forelegs tucked to the chest, hind legs trailing
		put(inst, out, "Arm" .. t, rx(-math.rad(20)))
		put(inst, out, "Fore" .. t, rx(math.rad(70)))
		put(inst, out, "Paw" .. t, rx(math.rad(40)))
		put(inst, out, "Thigh" .. t, rx(-math.rad(35) - math.rad(15) * inst.move))
		put(inst, out, "Shin" .. t, rx(-math.rad(20)))
		put(inst, out, "Foot" .. t, rx(-math.rad(30)))
	end
	for i = 1, 5 do
		local k = i / 5
		put(
			inst,
			out,
			"Tail" .. i,
			mul(
				ry(math.rad(9) * math.sin(t0 * 1.2 - i * 0.7) * (1 - 0.5 * inst.move)),
				rx(math.rad(4) * math.sin(phase - i * 0.6) + math.rad(3) * k)
			)
		)
	end
	lids(inst, out, now)
	return out
end

---------------------------------------------------------------- frog

local function frogStep(inst: Instance, input: Input): QuadPose.Posed
	local out: QuadPose.Posed = {}
	local now, dt = input.now, input.dt
	local u = inst.unit
	-- a hop starts while it travels; one under way always lands, the next follows on at once while it travels
	if inst.air < 0 and input.speed > 0.5 then
		inst.air = 0
		inst.hopLength = math.max(input.speed * M.hopTime, 0.4 * u)
	elseif inst.air >= 0 then
		inst.air += dt / M.hopTime
		if inst.air >= 1 then
			inst.air = if input.speed > 0.5 then math.min(inst.air - 1, 0.5) else -1
			inst.hopLength = math.max(input.speed * M.hopTime, 0.4 * u)
		end
	end
	local a = inst.air
	-- every curve of the hop starts and ends at rest (no jump between hops)
	local lift, pitch, ext, tuck, reach = 0, 0, 0, 0, 0
	if a >= 0 then
		local height = math.clamp(0.25 * u + 0.12 * inst.hopLength, 0.3 * u, M.hopHeight * u)
		lift = math.sin(a * math.pi) * height
		-- nose up off the push, nose down into the landing
		pitch = M.hopPitch * math.sin(a * 2 * math.pi)
		-- the hind legs thrown out behind, then drawn back under for the landing
		ext = if a < 0.2 then smooth(a / 0.2) elseif a < 0.55 then 1 else 1 - smooth((a - 0.55) / 0.4)
		-- the front legs swept back along the body, then reaching ahead for the ground
		tuck = if a < 0.45 then math.sin(a / 0.45 * math.pi) else 0
		reach = if a < 0.45 then 0 elseif a < 0.8 then smooth((a - 0.45) / 0.35) else 1 - smooth((a - 0.8) / 0.2)
	end
	local turns: { [string]: Mat } = {}
	local shifts: { [string]: Vec } = {}
	turns.Hips = rx(pitch)
	shifts.Hips = { 0, lift, 0 }
	turns.Spine = rx(-pitch * 0.3)
	-- the throat pulses while it sits: two quick pulses every few seconds (one under way ends as it began)
	if a < 0 and (now >= inst.nextCroak or now < inst.lastNow) then
		inst.croakAt = now
		local every = M.croakEvery
		inst.nextCroak = now + every[1] + hash01(math.floor(now), inst.seed) * (every[2] - every[1])
	end
	local ct = now - inst.croakAt
	local pulse = 0
	if ct >= 0 and ct < 0.45 then
		pulse = math.sin(ct / 0.45 * math.pi)
	elseif ct >= 0.6 and ct < 1.05 then
		pulse = math.sin((ct - 0.6) / 0.45 * math.pi)
	end
	turns.Throat = IDENTITY
	shifts.Throat = { 0, -0.07 * u * pulse, -0.03 * u * pulse }
	turns.Jaw = rx(-math.rad(2) * pulse)
	-- the head looks about while it sits, eased back ahead for a hop
	local yaw
	if a >= 0 then
		inst.look = approach(inst.look, 0, 8, dt)
		yaw = inst.look
	else
		yaw = lookAbout(inst, now, dt, math.rad(16), 4.5)
	end
	turns.Head = mul(ry(yaw), rx(-pitch * 0.2))
	for _, side in { -1, 1 } do
		local t = if side < 0 then "L" else "R"
		local hip, knee, ankle, ball =
			pos(inst, "Thigh" .. t), pos(inst, "Shin" .. t), pos(inst, "Foot" .. t), pos(inst, "Toes" .. t)
		if hip and knee and ankle and ball then
			turns["Thigh" .. t] = mul(ry(-side * M.frogThighIn * ext), rx(-M.frogThigh * ext))
			turns["Shin" .. t] = unfold(hip, knee, ankle, M.frogKnee * ext)
			turns["Foot" .. t] = unfold(knee, ankle, ball, M.frogAnkle * ext)
			turns["Toes" .. t] = rx(-math.rad(10) * ext)
		end
		turns["Arm" .. t] = rx(M.frogReach * reach - M.frogTuck * tuck)
		turns["Fore" .. t] = rx(-math.rad(20) * reach + math.rad(25) * tuck)
		turns["Hand" .. t] = rx(math.rad(15) * reach + math.rad(30) * tuck)
	end
	for name, turn in turns do
		put(inst, out, name, turn, shifts[name])
	end
	-- a foot still down pushes off (the leg turns up about the hip as the body rises), a hand meets the ground
	keepOffGround(inst, out)
	lids(inst, out, now)
	return out
end

---------------------------------------------------------------- wisp

local function wispStep(inst: Instance, input: Input): QuadPose.Posed
	local out: QuadPose.Posed = {}
	local now, dt = input.now, input.dt
	inst.move = if input.snap
		then math.clamp(input.speed / 8, 0, 1)
		else approach(inst.move, math.clamp(input.speed / 8, 0, 1), 3, dt)
	local t = now + (inst.seed % 31)
	local mv = inst.move
	put(
		inst,
		out,
		"Body",
		mul(rz(math.rad(5) * math.sin(t * 1.3)), rx(-math.rad(18) * mv + math.rad(4) * math.sin(t * 1.7))),
		{ 0, M.wispBob * inst.scale * math.sin(t * 2.1), 0 }
	)
	put(inst, out, "Crown", rx(math.rad(4) * math.sin(t * 2.6)))
	-- the flames flicker, the tip most, and stream back on the move
	for i = 1, 3 do
		local k = i / 3
		put(
			inst,
			out,
			"Flame" .. i,
			mul(
				rz(math.rad(7 + 6 * k) * math.sin(t * (3.1 + i * 0.7) + i)),
				rx(math.rad(5 + 5 * k) * math.sin(t * (2.3 + i * 0.9) + i * 2) + math.rad(14) * mv * k)
			)
		)
	end
	put(inst, out, "LickL", rz(math.rad(10) * math.sin(t * 3.4)))
	put(inst, out, "LickR", rz(-math.rad(10) * math.sin(t * 3.1 + 1)))
	-- little arms wave, out of step
	put(inst, out, "ArmL", mul(rz(math.rad(14) * math.sin(t * 2.0)), rx(math.rad(12) * mv)))
	put(inst, out, "ArmR", mul(rz(-math.rad(14) * math.sin(t * 2.0 + 1.3)), rx(math.rad(12) * mv)))
	put(inst, out, "Tail1", mul(ry(math.rad(16) * math.sin(t * 1.6)), rx(math.rad(10) * mv)))
	put(inst, out, "Tail2", mul(ry(math.rad(22) * math.sin(t * 1.6 - 0.9)), rx(math.rad(14) * mv)))
	-- the crystals orbit, each at its own pace and tilt
	local speeds = M.moteSpeed
	for i = 1, 3 do
		local turn = ((t * speeds[i]) % (2 * math.pi))
		put(inst, out, "Mote" .. i, mul(ry(turn), rx(math.rad(10) * math.sin(t * 1.1 + i * 2))))
	end
	lids(inst, out, now)
	return out
end

local function wraithStep(inst: Instance, input: Input): QuadPose.Posed
	local out: QuadPose.Posed = {}
	local now, dt = input.now, input.dt
	inst.move = if input.snap
		then math.clamp(input.speed / 8, 0, 1)
		else approach(inst.move, math.clamp(input.speed / 8, 0, 1), 3, dt)
	local hurry = math.clamp((input.speed - 8) / 8, 0, 1)
	inst.rush = if input.snap then hurry else approach(inst.rush, hurry, 3, dt)
	local t = now + (inst.seed % 31)
	local mv, run = inst.move, inst.rush
	put(
		inst,
		out,
		"Body",
		mul(rz(math.rad(5) * math.sin(t * 1.3)), rx(-math.rad(18 * mv + 9 * run) + math.rad(4) * math.sin(t * 1.7))),
		{ 0, M.wispBob * inst.scale * math.sin(t * 2.1), 0 }
	)
	-- the hood looks about, a little up (the player's camera is above it), and up again out of the lean when it travels
	local look = lookAbout(inst, now, dt, math.rad(26) * (1 - 0.7 * mv), 2.6)
	put(inst, out, "Crown", mul(ry(look), rx(math.rad(7 + 8 * mv + 7 * run) + math.rad(4) * math.sin(t * 1.7 - 0.8))))
	-- its peak sways after it, the point most, and streams back on the move
	for i = 1, 3 do
		local k = i / 3
		put(
			inst,
			out,
			"Flame" .. i,
			mul(
				ry(math.rad(5 + 6 * k) * math.sin(t * 1.9 - i * 0.7)),
				rx(math.rad(3 + 4 * k) * math.sin(t * 2.3 - i * 0.8) + math.rad(12 * mv + 10 * run) * k)
			)
		)
	end
	-- the tatters at its sides breathe out and in, one after the other, and trail behind it
	inst.phase += (2.2 + 2.6 * mv + 3.4 * run) * dt -- (quicker on the move; summed, so that a change of pace never jumps it)
	local flutter = inst.phase
	put(
		inst,
		out,
		"LickL",
		mul(
			rz(-math.rad(3 + 6 * math.sin(t * 1.6))),
			rx(-math.rad(15 * mv + 17 * run) + math.rad(5) * math.sin(flutter))
		)
	)
	put(
		inst,
		out,
		"LickR",
		mul(
			rz(math.rad(3 + 6 * math.sin(t * 1.6 + 1.1))),
			rx(-math.rad(15 * mv + 17 * run) + math.rad(5) * math.sin(flutter + 1.7))
		)
	)
	-- the empty sleeves close round the heart and open; on the move they fall back
	put(
		inst,
		out,
		"ArmL",
		mul(
			ry(-math.rad(4 + 7 * math.sin(t * 1.3))),
			rx(-math.rad(14 * mv + 16 * run) + math.rad(4) * math.sin(t * 1.9))
		)
	)
	put(
		inst,
		out,
		"ArmR",
		mul(
			ry(math.rad(4 + 7 * math.sin(t * 1.3 + 0.5))),
			rx(-math.rad(14 * mv + 16 * run) + math.rad(4) * math.sin(t * 1.9 + 0.9))
		)
	)
	-- the train behind: a wave running down it; in a run it streams out longer
	local reach = 0.08 * inst.scale * run
	put(
		inst,
		out,
		"Tail1",
		mul(
			rz(math.rad(7) * math.sin(t * 1.5)),
			rx(-math.rad(5 * mv + 3 * run) + math.rad(5) * math.sin(flutter - 0.6))
		)
	)
	put(
		inst,
		out,
		"Tail2",
		mul(
			rz(math.rad(12) * math.sin(t * 1.5 - 1)),
			rx(-math.rad(9 * mv + 3 * run) + math.rad(9) * math.sin(flutter - 1.7))
		),
		{ 0, -0.7 * reach, 0.7 * reach }
	)
	-- the crystals orbit, each at its own pace; their rings tilt little, so that they never touch the peak or the train
	local speeds = M.moteSpeed
	for i = 1, 3 do
		local turn = ((t * speeds[i]) % (2 * math.pi))
		put(inst, out, "Mote" .. i, mul(ry(turn), rx(math.rad(5) * math.sin(t * 1.1 + i * 2))))
	end
	lids(inst, out, now)
	return out
end

---------------------------------------------------------------- the game's calls

-- The bones every kind needs (a model without them keeps its rigid look).
local NEEDS: { [string]: { string } } = {
	owl = { "Hips", "Head", "Wing1L", "Wing1R", "LidL", "LidR" },
	dragon = { "Hips", "Head", "WingA1L", "WingA1R", "LidL", "LidR" },
	frog = { "Hips", "Head", "ThighL", "ThighR", "ShinL", "ShinR", "FootL", "FootR", "ToesL", "ToesR", "LidL", "LidR" },
	wisp = { "Body", "LidL", "LidR", "Mote1" },
	wraith = { "Body", "LidL", "LidR", "Mote1" },
}

-- The motion of pet model `model` on its bones (rest turns and positions in the root's space, feet at y = 0), nil
-- when Data/PetRigs has no rig for it or a bone it needs is missing. `scale`: how many times the model's own size the
-- bones were read at (the attribute PetScale; default 1).
function PetMotion.new(bones: { [string]: QuadPose.Bone }, model: string, seed: number, scale: number?): Instance?
	local rig = PetRigs.fit(model, bones)
	if not rig then
		return nil
	end
	local inst: Instance = {
		model = model,
		rig = rig,
		bones = bones,
		seed = seed % 1000,
		quad = nil,
		skel = nil,
		scale = scale or 1,
		unit = 1,
		sit = 0,
		nextBlink = 0,
		blinkAt = -math.huge,
		double = false,
		phase = hash01(3, seed) * 2 * math.pi,
		move = 0,
		air = -1,
		hopLength = 0,
		nextCroak = 2,
		croakAt = -math.huge,
		look = 0,
		lookTarget = 0,
		nextLook = 0,
		glide = 0,
		rush = 0,
		nextYawn = 6,
		yawnAt = -math.huge,
		lastNow = 0,
	}
	if rig.kind == "quad" then
		local map = rig.map
		local skel = if map then QuadPose.skeleton(bones, map) else nil
		local quad = if skel and rig.style then QuadMotion.new(skel, rig.style, seed) else nil
		if not skel or not quad then
			return nil
		end
		inst.skel, inst.quad, inst.unit = skel, quad, skel.L
		return inst
	end
	local needs: { string } = NEEDS[rig.kind] or {}
	for _, name in needs do
		if not bones[name] then
			return nil
		end
	end
	if rig.kind == "frog" then
		local hip, knee, ankle, ball = bones.ThighL.pos, bones.ShinL.pos, bones.FootL.pos, bones.ToesL.pos
		inst.unit = len(sub(knee, hip)) + len(sub(ankle, knee)) + len(sub(ball, ankle))
	else
		local top = 0
		for _, bone in bones do
			top = math.max(top, bone.pos[2])
		end
		inst.unit = math.max(top, 0.1)
	end
	return inst
end

-- One frame: the Transforms of the bones it moves.
function PetMotion.step(inst: Instance, input: Input): QuadPose.Posed
	local kind = inst.rig.kind
	local out: QuadPose.Posed
	if kind == "quad" then
		out = quadStep(inst, input)
	elseif kind == "owl" then
		out = owlStep(inst, input)
	elseif kind == "dragon" then
		out = dragonStep(inst, input)
	elseif kind == "frog" then
		out = frogStep(inst, input)
	elseif kind == "wraith" then
		out = wraithStep(inst, input)
	else
		out = wispStep(inst, input)
	end
	inst.lastNow = input.now
	return out
end

-- Where a bone's joint is (the pet root's space) in a frame `posed` by step, nil for a bone it has not.
function PetMotion.jointAt(inst: Instance, posed: QuadPose.Posed, name: string): Vec?
	if not inst.bones[name] then
		return nil
	end
	return (place(inst, posed, name, {}))
end

-- Whether the motion lifts the pet off the ground itself (it flies: the client hovers it).
function PetMotion.flies(inst: Instance): boolean
	local kind = inst.rig.kind
	return kind == "owl" or kind == "dragon" or kind == "wisp" or kind == "wraith"
end

return PetMotion
