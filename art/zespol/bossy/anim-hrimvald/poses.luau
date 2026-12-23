--!nocheck
-- bossy.anim-hrimvald: Hrimvald's poses as written, built into src/shared/Data/HrimvaldStyle.luau by build.luau.
-- A key: { segment, place, ease, pose }. A pose: controls of Logic/BipedPose over the guard's (leg lengths and radians),
-- R / L the point of that wrist in studs (x + his right, y up, z - ahead), Re / Le where its elbow points (x + outward).
-- His size: shoulders at (+-14.5, 47), wrists at rest at y 22, the crown at 68, the chest 12 deep and 12 to a side, an
-- arm 26 to the wrist and 8 more to the knuckles. The feet of the guard stay put unless he steps.

local M = {}

local function over(base, ...)
	local out = table.clone(base)
	for _, o in { ... } do
		for k, v in o do
			out[k] = v
		end
	end
	return out
end

M.guard = {
	py = -0.1,
	pyaw = -0.08,
	ppitch = 0.04,
	syaw = -0.04,
	spitch = 0.17,
	hpitch = 0.08,
	cRu = 0.08,
	cLu = 0.08,
	wRp = -0.1,
	wLp = -0.1,
	R = { 25, 42, -25 },
	L = { -22, 39, -26 },
	fLz = -0.16,
	fLx = -0.1,
	fRz = 0.12,
	fRx = 0.12,
	fRyaw = -0.3,
	fLyaw = 0.12,
}
M.rest = over(M.guard, {
	py = -0.03,
	ppitch = 0.02,
	pyaw = 0,
	syaw = 0,
	spitch = 0.03,
	hpitch = 0.06,
	R = { 22.5, 22.5, -3 },
	L = { -22.5, 22.5, -4 },
})
M.rage = {
	py = -0.22,
	pz = -0.05,
	ppitch = 0.14,
	spitch = 0.4,
	hpitch = -0.34,
	cRu = 0.3,
	cLu = 0.3,
	cRf = 0.2,
	cLf = 0.2,
	R = { 38, 39, -17 },
	L = { -38, 43, -17 },
	fLx = -0.18,
	fRx = 0.18,
}

M.head = [==[
--!strict
-- Hrimvald, the frost giant king of the barrow (the world boss; bossy.anim-hrimvald v1, 2026-12-23): his style on the
-- biped template, registered by Data/BossStyles under his id (its conventions: keys in the segments A, S, H, F, R of a
-- timeline whose strike ends exactly on the server's hit, distances in leg lengths).
-- GENERATED from art/zespol/bossy/anim-hrimvald/poses.luau by build.luau beside it: change the poses there.
-- An ancient king, 68 studs tall, fought by a crowd: he stands upright and unhurried, every blow is hauled in from far
-- outside his outline and every attack is told apart by it before its circle shows:
--   fist        the right fist hauled back low, a hook down in front     hammer   both fists over the crown, down
--   backfist    the left fist drawn over the right shoulder, thrown out  fistSlam one fist up, the other hand aiming
--   stomp       a knee drawn up, the arms wide                           spikes   low, the fist dragged up from behind
--   boulder     dug from the ground by his right side, hurled two-handed avalanche the arms a V to the sky, torn down
--   shatter     both fists hauled round to his right, lower, a jump      brand    the left hand raised, then pointing
--   winter      on one knee, both palms on the ground                    walls    crouched, then all heaved overhead
--   shardRain   coiled low, the right fist thrust at the sky             javelins one hand cocked by the head
--   breath      reared back, bowed over the cone                         roar / rage  see below
-- No mocap: his legs take part in every blow, and his walk is the template's planted one (`procedural`).

type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string?, pose: Pose }
type Action = {
	keys: { Key },
	strike: number,
	follow: number,
	recover: number,
	legs: boolean,
	hold: boolean?,
	full: boolean?,
	lag: { [string]: number }?,
	channel: boolean?,
	turnFeet: number?,
}

local function key(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- The stance: upright over wide-set feet, bowed a little at the fighters, the fists raised before him.]==]

M.style = [==[
local HRIMVALD = {
	guard = GUARD,
	-- the walk: a step takes over a second and a half; the body drops onto each footfall and leans over the standing leg.
	-- `duty` stays near a half: a planted foot covers half the cycle, a longer stance would slide it.
	procedural = {
		rest = REST,
		runAt = 0.2, -- (from a stand to his chase the "run" fades in: with it the stance lets the chest move)
		walk = { k = 1.5, duty = 0.52, lift = 0.2, bob = 0.045, sway = 0.19, yaw = 0.14, lean = 0.05 },
		run = { k = 1.75, duty = 0.52, lift = 0.24, bob = 0.055, sway = 0.24, yaw = 0.34, lean = 0.1 },
		-- a mountain that breathes: the weight goes from leg to leg, the shoulders and the arms ride on it, each at its
		-- own pace; out of the fight he looks about, or lifts his head to the peaks
		alive = {
			waves = {
				{ "px", 0.03, 7.4, 0 },
				{ "proll", 0.03, 7.4, 0 },
				{ "sroll", 0.05, 7.4, 0.42 },
				{ "syaw", 0.07, 9.1, 0.2 },
				{ "hyaw", 0.05, 9.1, 0.05 },
				{ "spitch", 0.035, 4.6, 0 },
				{ "py", 0.014, 4.6, 0.25 },
				{ "cRu", 0.07, 4.6, 0.08 },
				{ "cLu", 0.07, 4.6, 0.14 },
				{ "aRp", 0.1, 5.3, 0.3 },
				{ "aLp", 0.1, 6.1, 0.75 },
				{ "eR", 0.09, 4.6, 0.4 },
				{ "eL", 0.09, 5.3, 0.1 },
			},
			glance = {
				every = 11,
				hold = 1.8,
				turn = 0.9,
				poses = {
					{ hyaw = 0.5, syaw = 0.16, hpitch = 0.06 },
					{ hyaw = -0.5, syaw = -0.16, hpitch = 0.06 },
					{ hpitch = -0.34, spitch = -0.1, cRu = 0.15, cLu = 0.15 },
				},
			},
		},
	},
	idleEvery = { 8, 13 },
	rate = 0.03,
	basic = { "fist", "backfist", "fist", "hammer" },
	abilities = {
		fistSlam = "fistSlam",
		boulderToss = "boulder",
		glacierStomp = "stomp",
		iceSpikes = "spikes",
		avalanche = "avalanche",
		shatterStone = "shatter",
		frostBrand = "brand",
		endlessWinter = "winter",
		hv_boulder = "boulder",
		hv_spikeWave = "spikes",
		hv_iceBlocks = "avalanche",
		hv_shardRain = "shardRain",
		hv_frostBreath = "breath",
		hv_iceVolley = "javelins",
		hv_glacierWalls = "walls",
		hv_stompRing = "stomp",
	},
	death = { "death" },
	aggro = "roar",
	spawn = "spawn",
	-- (half a bandit's: a hit rocks the shoulders and the head, never the stance)
	flinch = {
		front = { spitch = -0.27, hpitch = -0.22, pz = 0.05, syaw = -0.08, aRo = 0.12, aLo = 0.16 },
		back = { spitch = 0.27, hpitch = 0.18, pz = -0.03, ppitch = 0.04 },
		left = { sroll = -0.23, hroll = -0.18, syaw = 0.09, px = 0.03 },
		right = { sroll = 0.23, hroll = 0.18, syaw = -0.09, px = -0.03 },
	},
	boss = {
		dip = 0.06,
		roll = 0.05,
		lean = 0.06,
		wide = 0.05,
		calm = 0.35,
		scan = 0.35,
		breath = { 4.6, 0.055 },
		castDamp = 0.92,
		rage = {} :: Pose,
		roar = "roar",
		rageRoar = "rage",
		stagger = "stagger",
		roarHit = 1.2,
	},
	actions = {} :: { [string]: Action },
}]==]

M.tail = [==[
-- No foot slides from one key to the next: a foot that goes farther than STEP is lifted over (both going: the farther
-- one first), the way between the two keys cut into PIECES short straight ones, the body still on the key's own curve
-- (Logic/BipedMotion ease).
local STEP = 0.05
local PIECES = 6
local FOOT = { "x", "y", "z", "p", "yaw" }

local function curve(kind: string?, t: number): number
	if kind == "in" then
		return t * t * t
	elseif kind == "out" then
		return 1 - (1 - t) ^ 3
	elseif kind == "lin" then
		return t
	end
	return t * t * t * (t * (t * 6 - 15) + 10)
end

local function steps(from: Pose, to: Key, u0: number, out: { Key })
	local pose = to.pose
	local far: { { side: string, d: number } } = {}
	for _, side in { "R", "L" } do
		local dx = (from[`f{side}x`] or 0) - (pose[`f{side}x`] or 0)
		local dz = (from[`f{side}z`] or 0) - (pose[`f{side}z`] or 0)
		local d = math.sqrt(dx * dx + dz * dz)
		if d > STEP then
			table.insert(far, { side = side, d = d })
		end
	end
	-- (in the air of a jump the feet are free)
	if #far > 0 and to.u > u0 and not from.air and not pose.air then
		table.sort(far, function(a, b)
			return a.d > b.d
		end)
		for i = 1, PIECES do
			local t = i / PIECES
			local k = curve(to.ease, t)
			local p: Pose = {}
			for name, v in from do
				p[name] = v * (1 - k)
			end
			for name, v in pose do
				p[name] = (p[name] or 0) + v * k
			end
			for j, foot in far do
				local q = if #far == 1 then t else math.clamp(t * 2 - (j - 1), 0, 1)
				local e = q * q * (3 - 2 * q)
				for _, part in FOOT do
					local name = `f{foot.side}{part}`
					local a, b = from[name] or 0, pose[name] or 0
					p[name] = a + (b - a) * e
				end
				local y = `f{foot.side}y`
				p[y] += math.min(0.09, 0.05 + 0.2 * foot.d) * math.sin(math.pi * q)
			end
			table.insert(out, key(to.seg, u0 + (to.u - u0) * t, "lin", if i == PIECES then pose else p))
		end
	else
		table.insert(out, to)
	end
end

for _, action in A do
	local out: { Key } = {}
	local from, seg, u = GUARD, "A", 0
	for _, k in action.keys do
		steps(from, k, if k.seg == seg then u else 0, out)
		from, seg, u = k.pose, k.seg, k.u
	end
	action.keys = out
end

return HRIMVALD
]==]

local actions = {}
M.actions = actions
local function act(def)
	table.insert(actions, def)
end

-- both arms alike: the right one's point, the left one's its mirror
local function both(x, y, z, elbow)
	return { R = { x, y, z }, L = { -x, y, z }, Re = elbow, Le = elbow }
end

---------------------------------------------------------------- the regular blows

local fistHit = {
	py = -0.24,
	pz = -0.16,
	pyaw = 0.3,
	ppitch = 0.24,
	syaw = 0.42,
	spitch = 0.5,
	hyaw = -0.35,
	hpitch = 0.0,
	cRf = 0.3,
	R = { 5, 13, -25 },
	L = { -28, 26, 6 },
	wRp = -0.3,
	fLz = -0.36,
}
act({
	name = "fist",
	what = "the fist (the regular blow): the right fist hauled back low behind him with the weight on the back leg, then a step\nand a huge hook down where the fighter stands, the body wrung after it",
	strike = 0.2,
	follow = 0.42,
	recover = 0.62,
	legs = true,
	lag = { head = 0.05, free = 0.06 },
	keys = {
		{
			"A",
			1,
			"out",
			{
				py = -0.12,
				pz = 0.1,
				pyaw = -0.38,
				syaw = -0.48,
				spitch = 0.12,
				sroll = -0.1,
				hyaw = 0.6,
				cRu = 0.25,
				R = { 28, 36, 26 },
				L = { -12, 38, -28 },
				fLy = 0.09,
				fLz = -0.36,
			},
		},
		{ "S", 1, "in", fistHit },
		{
			"F",
			0.45,
			"out",
			over(
				fistHit,
				{ pyaw = 0.5, syaw = 0.84, hyaw = -0.6, py = -0.28, R = { -21, 19, -20 }, L = { -26, 27, 12 } }
			),
		},
		{
			"F",
			1,
			"inout",
			over(fistHit, {
				pyaw = 0.42,
				syaw = 0.72,
				hyaw = -0.55,
				py = -0.22,
				spitch = 0.38,
				R = { -20, 24, -21 },
				L = { -26, 28, 8 },
			}),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local backHit = {
	py = -0.2,
	pz = -0.14,
	pyaw = -0.12,
	ppitch = 0.14,
	syaw = -0.2,
	spitch = 0.3,
	sroll = 0.1,
	hyaw = 0.3,
	hpitch = 0.12,
	cLf = 0.3,
	L = { -8, 27, -45 },
	Le = { 0.6, 0.6, 0.2 },
	R = { 25, 31, -6 },
	wLp = 0.1,
	fLz = -0.36,
}
act({
	name = "backfist",
	what = "the backfist (the second regular blow): the left fist drawn up over the right shoulder, the back half turned, then\nthrown out straight at the fighter and on past him to the side",
	strike = 0.2,
	follow = 0.42,
	recover = 0.62,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		{
			"A",
			0.6,
			"out",
			{
				py = -0.08,
				pz = 0.06,
				pyaw = -0.38,
				syaw = -0.46,
				spitch = 0.02,
				hyaw = 0.6,
				hpitch = 0.2,
				cLu = 0.4,
				cLf = 0.45,
				L = { 13, 65, -25 },
				Le = { 0.4, 0.6, -0.6 },
				R = { 27, 32, -2 },
				fLz = -0.36,
				fLy = 0.06,
			},
		},
		{
			"A",
			1,
			"inout",
			{
				py = -0.06,
				pz = 0.09,
				pyaw = -0.46,
				syaw = -0.58,
				spitch = -0.04,
				hyaw = 0.7,
				hpitch = 0.22,
				cLu = 0.45,
				cLf = 0.5,
				L = { 15, 69, -21 },
				Le = { 0.4, 0.6, -0.6 },
				R = { 26, 32, 0 },
				fLz = -0.36,
				fLy = 0.1,
			},
		},
		{ "S", 1, "in", backHit },
		{
			"F",
			0.45,
			"out",
			over(
				backHit,
				{ pyaw = 0.28, syaw = 0.42, sroll = 0.14, hyaw = -0.3, L = { -42, 32, -18 }, R = { 23, 30, -14 } }
			),
		},
		{
			"F",
			1,
			"inout",
			over(backHit, {
				pyaw = 0.32,
				syaw = 0.5,
				spitch = 0.22,
				py = -0.16,
				hyaw = -0.35,
				L = { -43, 35, -8 },
				R = { 23, 30, -14 },
			}),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local fistsUp = over({
	py = 0.0,
	pz = 0.06,
	pyaw = 0,
	ppitch = -0.06,
	syaw = 0,
	spitch = -0.18,
	hpitch = 0.12,
	cRu = 0.5,
	cLu = 0.5,
}, both(6, 73, 4, { 0.8, 0.2, -0.4 }))
local fistsDown = over({
	py = -0.3,
	pz = -0.16,
	pyaw = 0,
	ppitch = 0.34,
	syaw = 0,
	spitch = 0.66,
	hpitch = -0.15,
	cRf = 0.35,
	cLf = 0.35,
	wRp = -0.3,
	wLp = -0.3,
	fLz = -0.34,
}, both(5.5, 9, -27, { 0.9, 0.1, 0.3 }))
act({
	name = "hammer",
	what = "the hammer (the fourth regular blow): both fists together over the crown, brought down before his feet",
	strike = 0.2,
	follow = 0.55,
	recover = 0.7,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		{ "A", 1, "out", fistsUp },
		{ "S", 1, "in", fistsDown },
		{ "F", 0.3, "out", over(fistsDown, { py = -0.26, spitch = 0.6 }, both(6, 12, -27)) },
		{ "F", 1, "inout", over(fistsDown, { py = -0.29, spitch = 0.64 }, both(6, 10, -27)) },
		{ "R", 1, "inout", "guard" },
	},
})

---------------------------------------------------------------- the attacks

local slam = {
	py = -0.36,
	pz = -0.22,
	pyaw = 0.22,
	ppitch = 0.34,
	syaw = 0.36,
	spitch = 0.7,
	hyaw = -0.3,
	hpitch = -0.2,
	cRf = 0.35,
	R = { 6, 8, -30 },
	L = { -32, 27, 6 },
	wRp = -0.3,
	fLz = -0.42,
	fRz = 0.2,
}
act({
	name = "fistSlam",
	what = "the fist slam (a cone, W 1.4): the left hand reaches out over the marked ground while the right fist climbs high\nbehind the crown, the front foot leaves the ground, and foot and fist come down together",
	strike = 0.22,
	follow = 0.6,
	recover = 0.75,
	legs = true,
	lag = { head = 0.06, free = 0.06 },
	keys = {
		{
			"A",
			0.35,
			"inout",
			{
				py = -0.14,
				pz = 0.06,
				pyaw = -0.28,
				syaw = -0.3,
				spitch = 0.16,
				hyaw = 0.4,
				cRu = 0.2,
				R = { 31, 38, 16 },
				L = { -16, 38, -27 },
			},
		},
		{
			"A",
			0.75,
			"inout",
			{
				py = -0.02,
				pz = 0.1,
				pyaw = -0.36,
				ppitch = -0.06,
				syaw = -0.36,
				spitch = -0.1,
				hyaw = 0.6,
				hpitch = 0.2,
				cRu = 0.5,
				R = { 23, 72, 8 },
				Re = { 0.9, 0.1, -0.3 },
				L = { -10, 45, -32 },
				fLy = 0.08,
				fLz = -0.3,
			},
		},
		{
			"A",
			1,
			"inout",
			{
				tremble = 0.01,
				py = 0.0,
				pz = 0.13,
				pyaw = -0.4,
				ppitch = -0.08,
				syaw = -0.4,
				spitch = -0.16,
				hyaw = 0.65,
				hpitch = 0.22,
				cRu = 0.55,
				R = { 21, 74, 13 },
				Re = { 0.9, 0.1, -0.3 },
				L = { -9, 46, -32 },
				fLy = 0.18,
				fLz = -0.42,
				fLp = 0.15,
			},
		},
		{ "S", 1, "in", slam },
		{ "F", 0.25, "out", over(slam, { py = -0.33, spitch = 0.66, R = { 6, 10.5, -30 } }) },
		{ "F", 1, "inout", over(slam, { py = -0.35, spitch = 0.68, R = { 7, 9, -30 } }) },
		{
			"R",
			0.5,
			"inout",
			{
				py = -0.14,
				pz = -0.04,
				pyaw = 0.08,
				syaw = 0.14,
				spitch = 0.3,
				R = { 20, 22, -22 },
				fLz = -0.24,
			},
		},
		{ "R", 1, "inout", "guard" },
	},
})

act({
	name = "boulder",
	what = "the boulder (W 0.85 to the release, too short for a lift and a throw apart): both hands dug in by his right foot,\nthe whole back turned, then one long heave up and over the front leg",
	strike = 0.55,
	follow = 0.75,
	recover = 0.8,
	legs = true,
	lag = { head = 0.04 },
	keys = {
		{
			"A",
			0.72,
			"out",
			{
				py = -0.36,
				pz = 0.08,
				pyaw = -0.42,
				ppitch = 0.24,
				syaw = -0.45,
				spitch = 0.5,
				hyaw = 0.5,
				hpitch = -0.3,
				R = { 34, 12, -4 },
				L = { 15, 13, -22 },
				fRx = 0.2,
				fLx = -0.14,
			},
		},
		{
			"A",
			1,
			"inout",
			{
				tremble = 0.02,
				py = -0.38,
				pz = 0.09,
				pyaw = -0.46,
				ppitch = 0.24,
				syaw = -0.5,
				spitch = 0.5,
				hyaw = 0.55,
				hpitch = -0.3,
				R = { 35, 13, 0 },
				L = { 16, 13, -20 },
				fRx = 0.2,
				fLx = -0.14,
			},
		},
		{
			"S",
			0.3,
			"inout",
			{
				py = -0.27,
				pz = 0.07,
				pyaw = -0.36,
				ppitch = 0.14,
				syaw = -0.4,
				spitch = 0.26,
				hyaw = 0.5,
				hpitch = -0.15,
				cRu = 0.2,
				cLu = 0.2,
				R = { 30, 27, -12 },
				L = { 10, 29, -30 },
				fRx = 0.2,
				fLx = -0.14,
			},
		},
		{
			"S",
			0.68,
			"lin",
			{
				py = -0.08,
				pz = 0.08,
				pyaw = -0.22,
				ppitch = -0.04,
				syaw = -0.26,
				spitch = -0.16,
				hyaw = 0.4,
				hpitch = 0,
				cRu = 0.45,
				cLu = 0.4,
				R = { 25, 64, -4 },
				L = { 2, 64, -16 },
				fRx = 0.2,
				fLx = -0.14,
				fLy = 0.1,
				fLz = -0.3,
			},
		},
		{
			"S",
			1,
			"lin",
			{
				py = -0.14,
				pz = -0.22,
				pyaw = 0.22,
				ppitch = 0.12,
				syaw = 0.25,
				spitch = 0.24,
				hyaw = -0.1,
				hpitch = -0.2,
				cRu = 0.4,
				cLu = 0.3,
				cRf = 0.3,
				cLf = 0.2,
				R = { 8, 62, -36 },
				L = { -14, 58, -32 },
				fRx = 0.2,
				fLx = -0.14,
				fLz = -0.46,
				fRz = 0.2,
			},
		},
		{
			"F",
			0.4,
			"out",
			{
				py = -0.26,
				pz = -0.28,
				pyaw = 0.36,
				ppitch = 0.28,
				syaw = 0.44,
				spitch = 0.5,
				hyaw = -0.35,
				hpitch = -0.35,
				cRf = 0.3,
				R = { -2, 30, -42 },
				L = { -32, 28, -20 },
				fRx = 0.2,
				fLx = -0.14,
				fLz = -0.46,
				fRz = 0.2,
				fRp = -0.4,
				fRy = 0.05,
			},
		},
		{
			"F",
			1,
			"inout",
			{
				py = -0.24,
				pz = -0.22,
				pyaw = 0.26,
				ppitch = 0.22,
				syaw = 0.3,
				spitch = 0.42,
				hyaw = -0.2,
				hpitch = -0.35,
				R = { 8, 24, -36 },
				L = { -32, 26, -14 },
				fRx = 0.2,
				fLx = -0.14,
				fLz = -0.46,
				fRz = 0.2,
			},
		},
		{ "R", 1, "inout", "guard" },
	},
})

local knee = {
	px = -0.16,
	py = 0.0,
	pz = 0.0,
	pyaw = 0,
	ppitch = -0.1,
	proll = 0.1,
	syaw = 0,
	spitch = -0.1,
	sroll = 0.06,
	hpitch = 0.25,
	cRu = 0.35,
	cLu = 0.35,
	R = { 37, 50, -6 },
	L = { -39, 46, -4 },
	Re = { 0.4, -0.8, 0.2 },
	Le = { 0.4, -0.8, 0.2 },
	fRz = -0.4,
	fRx = 0.1,
	fRy = 0.66,
	fRp = 0.25,
	fRyaw = 0,
}
local stomped = {
	px = 0.04,
	py = -0.32,
	pz = -0.12,
	pyaw = 0.05,
	ppitch = 0.22,
	syaw = 0,
	spitch = 0.42,
	hpitch = 0.05,
	R = { 33, 20, -12 },
	L = { -32, 20, -10 },
	fRz = -0.34,
	fRx = 0.16,
	fRyaw = 0,
}
act({
	name = "stomp",
	what = "the glacier stomp (W 2.2, a circle round him; the stomp ring rides it): the weight goes over the left leg, the right\nknee climbs to the belt with the arms wide for balance, hangs there higher and higher, then the whole body drops on it",
	strike = 0.2,
	follow = 0.8,
	recover = 0.85,
	legs = true,
	full = true,
	lag = { head = 0.05, free = 0.03 },
	keys = {
		{
			"A",
			0.18,
			"inout",
			{
				px = -0.12,
				py = -0.12,
				spitch = 0.2,
				sroll = 0.06,
				R = { 30, 28, -6 },
				L = { -30, 28, -6 },
			},
		},
		{ "A", 0.55, "inout", knee },
		{
			"A",
			0.85,
			"inout",
			over(knee, { tremble = 0.01, fRy = 0.78, fRz = -0.42, py = 0.01, R = { 37, 54, -3 }, L = { -39, 51, -2 } }),
		},
		{
			"A",
			1,
			"out",
			over(knee, {
				tremble = 0.018,
				fRy = 0.88,
				fRz = -0.42,
				py = 0.03,
				spitch = -0.2,
				R = { 36, 57, 0 },
				L = { -38, 54, 0 },
			}),
		},
		{ "S", 1, "in", stomped },
		{ "F", 0.2, "out", over(stomped, { py = -0.36, spitch = 0.48, R = { 34, 17, -13 }, L = { -33, 17, -11 } }) },
		{ "F", 1, "inout", over(stomped, { py = -0.24, spitch = 0.32, R = { 32, 23, -11 }, L = { -31, 23, -10 } }) },
		{ "R", 0.45, "inout", { px = -0.03, py = -0.12, fRy = 0.1, fRz = -0.08, fRyaw = -0.15, spitch = 0.2 } },
		{ "R", 1, "inout", "guard" },
	},
})

local low = {
	py = -0.38,
	pz = 0.04,
	pyaw = -0.42,
	ppitch = 0.26,
	syaw = -0.44,
	spitch = 0.46,
	hyaw = 0.72,
	hpitch = -0.3,
	cRu = 0.05,
	R = { 33, 13, 17 },
	L = { -8, 32, -34 },
	fLz = -0.44,
	fLx = -0.14,
	fRz = 0.42,
	fRx = 0.18,
	fRy = 0.05,
	fRp = -0.5,
}
local reap = {
	py = -0.16,
	pz = -0.24,
	pyaw = 0.26,
	ppitch = 0.08,
	syaw = 0.35,
	spitch = 0.12,
	hyaw = -0.4,
	hpitch = 0.12,
	cRu = 0.3,
	cRf = 0.35,
	R = { 3, 46, -44 },
	L = { -33, 27, 10 },
	wRp = 0.5,
	fLz = -0.44,
	fLx = -0.14,
	fRz = 0.36,
	fRx = 0.18,
	fRy = 0.08,
	fRp = -0.6,
}
act({
	name = "spikes",
	what = "the ice spikes (W 2, spikes running down a line): a deep lunge with the left hand laid along the line and the right\nfist dragged on the ground far behind him, then ripped forward and up: the ice bursts out along its way",
	strike = 0.28,
	follow = 0.85,
	recover = 0.8,
	legs = true,
	full = true,
	lag = { head = 0.05, free = 0.05 },
	keys = {
		{
			"A",
			0.22,
			"inout",
			{
				py = -0.1,
				pz = 0.04,
				pyaw = -0.25,
				syaw = -0.25,
				spitch = 0.12,
				hyaw = 0.4,
				R = { 34, 34, 10 },
				L = { -14, 40, -28 },
				fLy = 0.1,
				fLz = -0.32,
				fLx = -0.14,
				fRx = 0.16,
				fRz = 0.2,
			},
		},
		{ "A", 0.55, "inout", low },
		{
			"A",
			0.85,
			"inout",
			over(low, { tremble = 0.008, py = -0.47, pz = 0.08, syaw = -0.6, R = { 31, 12, 27 }, L = { -5, 34, -34 } }),
		},
		{
			"A",
			1,
			"inout",
			over(low, {
				tremble = 0.018,
				py = -0.53,
				pz = 0.11,
				syaw = -0.7,
				hyaw = 0.8,
				R = { 28, 15, 32 },
				L = { -2, 37, -33 },
			}),
		},
		{
			"S",
			0.55,
			"in",
			{
				py = -0.4,
				pz = -0.1,
				pyaw = -0.02,
				ppitch = 0.3,
				syaw = -0.02,
				spitch = 0.62,
				hyaw = 0.1,
				hpitch = -0.35,
				cRf = 0.2,
				R = { 20, 9, -20 },
				L = { -30, 28, -16 },
				fLz = -0.44,
				fLx = -0.14,
				fRz = 0.42,
				fRx = 0.18,
				fRy = 0.05,
				fRp = -0.5,
			},
		},
		{ "S", 1, "lin", reap },
		{ "F", 0.3, "out", over(reap, { py = -0.1, spitch = 0.0, hpitch = 0.2, syaw = 0.42, R = { 0, 60, -38 } }) },
		{
			"F",
			1,
			"inout",
			over(reap, { py = -0.2, spitch = 0.18, syaw = 0.3, R = { 6, 48, -42 }, tremble = 0.006 }),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local sky = over({
	py = 0.0,
	pz = 0.04,
	pyaw = 0,
	ppitch = -0.05,
	syaw = 0,
	spitch = -0.22,
	hpitch = -0.4,
	cRu = 0.5,
	cLu = 0.5,
	wRp = 0.3,
	wLp = 0.3,
}, both(28, 70, -6, { 0.7, -0.5, 0.3 }))
local torn = over({
	py = -0.34,
	pz = -0.12,
	pyaw = 0,
	ppitch = 0.3,
	syaw = 0,
	spitch = 0.52,
	hpitch = -0.2,
	cRf = 0.2,
	cLf = 0.2,
	wRp = -0.2,
	wLp = -0.2,
}, both(25, 11, -24, { 0.9, 0.2, 0.3 }))
act({
	name = "avalanche",
	what = "the avalanche and the ice blocks (W 2.2, blocks falling from the sky): the hands rise from his knees into a great V,\nthe head goes back, he pulls: once, twice, and tears the sky down to the ground on both sides",
	strike = 0.3,
	follow = 0.65,
	recover = 0.8,
	legs = true,
	lag = { head = 0.06 },
	keys = {
		{ "A", 0.18, "inout", over({ py = -0.18, ppitch = 0.1, spitch = 0.32 }, both(26, 22, -18)) },
		{ "A", 0.55, "inout", sky },
		{
			"A",
			0.7,
			"inout",
			over(sky, { py = -0.07, spitch = -0.12, hpitch = -0.45 }, both(30, 63, -8, { 0.7, -0.6, 0.3 })),
		},
		{ "A", 0.82, "inout", over(sky, { tremble = 0.01, spitch = -0.26 }, both(27, 72, -4, { 0.7, -0.5, 0.3 })) },
		{
			"A",
			1,
			"inout",
			over(sky, { tremble = 0.018, py = 0.02, spitch = -0.3 }, both(24, 74, 0, { 0.7, -0.4, 0.3 })),
		},
		{ "S", 1, "in", torn },
		{ "F", 0.25, "out", over(torn, { py = -0.31, spitch = 0.48 }, both(26, 13.5, -23)) },
		{ "F", 1, "inout", over(torn, { py = -0.3, spitch = 0.46 }, both(26, 14, -22)) },
		{ "R", 1, "inout", "guard" },
	},
})

-- the haul: one path cut into short straight keys (no stop between them, only the last of it slows into a tremble)
local function haul(k)
	local function m(a, b)
		return a + (b - a) * k
	end
	return {
		tremble = 0.02 * k * k,
		py = m(-0.24, -0.54),
		pz = m(0, 0.1),
		pyaw = m(-0.16, -0.52),
		ppitch = 0.18,
		syaw = m(-0.18, -0.68),
		spitch = m(0.28, 0.44),
		sroll = m(0, -0.13),
		hyaw = m(0.25, 0.9),
		hpitch = m(-0.05, -0.2),
		cLf = 0.3 * k,
		-- (down past the knee, then back and up behind him)
		R = { m(30, 33) + 5 * math.sin(math.pi * k), m(30, 47) - 12 * math.sin(math.pi * k), m(-18, 26) },
		Re = { 0.6, -0.2, 0.6 },
		L = { m(-8, 18), m(27, 30) - 5 * math.sin(math.pi * k), m(-31, -19) },
		Le = { 0.5, 0.3, -0.6 },
		fLx = -0.18,
		fRx = 0.18,
	}
end
local crash = over(fistsDown, {
	py = -0.46,
	pz = -0.1,
	pyaw = 0.14,
	ppitch = 0.4,
	syaw = 0.24,
	spitch = 0.68,
	hyaw = -0.2,
	fLx = -0.18,
	fRx = 0.18,
	fLz = -0.16,
	R = { 6, 8, -27 },
	L = { -14, 9, -24 },
	Re = { 0.9, 0.1, 0.3 },
	Le = { 0.9, 0.1, 0.3 },
})
act({
	name = "shatter",
	what = "the shatter stone (W 3.5, a blow the party shares in one circle): one long haul, never\nstopping: both fists drawn round to his right, lower and farther back, then a ponderous jump\nwith the back still wrung, and both fists come round and down from his right as he lands",
	strike = 0.6,
	follow = 0.9,
	recover = 1.0,
	legs = true,
	full = true,
	lag = { head = 0.05 },
	keys = {
		{ "A", 0.16, "in", haul(0) },
		{ "A", 0.32, "lin", haul(0.24) },
		{ "A", 0.48, "lin", haul(0.46) },
		{ "A", 0.64, "lin", haul(0.66) },
		{ "A", 0.8, "lin", haul(0.83) },
		{ "A", 0.92, "lin", haul(0.94) },
		{ "A", 1, "lin", haul(1) },
		{
			-- (in the air the fists stay high beside his right shoulder, the back still wrung: no hammer over the crown)
			"S",
			0.45,
			"out",
			{
				air = 0.6,
				py = 0.0,
				pz = 0.04,
				pyaw = -0.42,
				ppitch = -0.02,
				syaw = -0.55,
				spitch = -0.02,
				sroll = -0.14,
				hyaw = 0.75,
				hpitch = 0.1,
				cRu = 0.35,
				cLu = 0.35,
				cLf = 0.35,
				R = { 33, 60, 14 },
				Re = { 0.8, -0.3, 0.3 },
				L = { 20, 60, -12 },
				Le = { 0.4, 0.5, -0.6 },
				fLx = -0.18,
				fRx = 0.18,
				fLy = 0.14,
				fRy = 0.2,
				fLp = -0.4,
				fRp = -0.45,
			},
		},
		{ "S", 1, "in", crash },
		{ "F", 0.2, "out", over(crash, { py = -0.54, spitch = 0.8, hpitch = -0.3 }) },
		{ "F", 0.6, "inout", over(crash, { py = -0.4, spitch = 0.48, sroll = -0.08, hpitch = 0.15, tremble = 0.008 }) },
		{ "F", 1, "inout", over(crash, { py = -0.42, spitch = 0.6, R = { 7, 12, -27 }, L = { -13, 13, -24 } }) },
		{
			"R",
			0.55,
			"inout",
			over({ py = -0.16, ppitch = 0.1, spitch = 0.28, fLx = -0.16, fRx = 0.16 }, both(23, 22, -20)),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local point = {
	py = -0.12,
	pz = -0.12,
	pyaw = -0.22,
	ppitch = 0.06,
	syaw = -0.34,
	spitch = 0.12,
	hyaw = 0.42,
	hpitch = 0.14,
	cLf = 0.45,
	L = { -10, 45, -48 },
	R = { 27, 28, 8 },
	Re = { 1, 0, 0.4 },
	wLp = 0.1,
	fLz = -0.3,
}
act({
	name = "brand",
	what = "the frost brand (W 1.2, a mark on fighters): a king's sentence: the left hand raised slowly to the side of the crown,\nthe right fist on the hip, then the arm falls straight at the condemned and stays there",
	strike = 0.2,
	follow = 0.9,
	recover = 0.7,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		{
			"A",
			0.58,
			"inout",
			{
				py = -0.02,
				pz = 0.05,
				pyaw = 0.2,
				ppitch = -0.04,
				syaw = 0.3,
				spitch = -0.04,
				hyaw = -0.4,
				hpitch = 0.2,
				cLu = 0.45,
				L = { -27, 70, -4 },
				Le = { 0.9, -0.2, 0.2 },
				R = { 26, 29, 2 },
				Re = { 1, 0, 0.4 },
				wLp = 0.2,
			},
		},
		{
			"A",
			1,
			"inout",
			{
				py = 0.0,
				pz = 0.08,
				pyaw = 0.26,
				ppitch = -0.06,
				syaw = 0.38,
				spitch = -0.1,
				hyaw = -0.5,
				hpitch = 0.22,
				cLu = 0.5,
				L = { -26, 73, 3 },
				Le = { 0.9, -0.2, 0.2 },
				R = { 26, 29, 2 },
				Re = { 1, 0, 0.4 },
				wLp = 0.3,
			},
		},
		{ "S", 1, "in", point },
		{ "F", 0.2, "out", over(point, { spitch = 0.2, L = { -9, 41, -49 } }) },
		{
			"F",
			1,
			"inout",
			over(point, { tremble = 0.006, py = -0.18, pz = -0.18, spitch = 0.22, syaw = -0.44, L = { -8, 43, -50 } }),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local kneel = over({
	py = -0.5,
	pz = -0.06,
	pyaw = 0,
	ppitch = 0.34,
	syaw = 0,
	spitch = 0.62,
	hpitch = 0.1,
	cRf = 0.2,
	cLf = 0.2,
	wRp = -0.4,
	wLp = -0.4,
	fLz = -0.42,
	fLx = -0.16,
	fRz = 0.46,
	fRx = 0.16,
	fRy = 0.1,
	fRp = -0.8,
}, both(17, 8, -27, { 1, 0.3, 0.2 }))
local flung = over({
	py = 0.0,
	pz = -0.04,
	pyaw = 0,
	ppitch = -0.06,
	syaw = 0,
	spitch = -0.28,
	hpitch = -0.3,
	cRu = 0.3,
	cLu = 0.3,
	cRf = -0.3,
	cLf = -0.3,
	fLx = -0.18,
	fRx = 0.18,
}, both(39, 47, 6, { 0.2, -0.8, 0.3 }))
act({
	name = "winter",
	what = "the endless winter (a 6 s channel: damage breaks it, then he staggers): he goes down on one knee and lays both palms\non the ground, draws breath after breath out of it, each deeper, then drags the cold up between his hands, tighter and\ntighter, and stands up flinging it out",
	strike = 0.36,
	follow = 1.0,
	recover = 0.9,
	legs = true,
	full = true,
	lag = { head = 0.08 },
	keys = {
		{
			"A",
			0.05,
			"inout",
			over({ py = -0.2, ppitch = 0.12, spitch = 0.3, fLz = -0.3, fRy = 0.06, fRz = 0.26 }, both(26, 28, -22)),
		},
		{ "A", 0.13, "inout", kneel },
		{
			"A",
			0.25,
			"inout",
			over(
				kneel,
				{ py = -0.43, spitch = 0.38, sroll = 0.08, syaw = 0.1, hpitch = -0.15, cRu = 0.35, cLu = 0.35 }
			),
		},
		{ "A", 0.36, "inout", over(kneel, { tremble = 0.004, py = -0.54, spitch = 0.72, hpitch = 0.25 }) },
		{
			"A",
			0.48,
			"inout",
			over(kneel, {
				tremble = 0.006,
				py = -0.41,
				spitch = 0.32,
				sroll = -0.1,
				syaw = -0.12,
				hpitch = -0.2,
				cRu = 0.45,
				cLu = 0.45,
			}),
		},
		{ "A", 0.58, "inout", over(kneel, { tremble = 0.01, py = -0.56, spitch = 0.76, hpitch = 0.28 }) },
		{
			"A",
			0.76,
			"inout",
			over(
				kneel,
				{ tremble = 0.012, py = -0.46, ppitch = 0.2, spitch = 0.34, hpitch = 0.2, wRp = 0.2, wLp = 0.2 },
				both(16, 30, -34, { 1, -0.2, 0.2 })
			),
		},
		{
			"A",
			0.9,
			"inout",
			over(
				kneel,
				{ tremble = 0.02, py = -0.46, ppitch = 0.18, spitch = 0.28, hpitch = 0.2, wRp = 0.3, wLp = 0.3 },
				both(12, 37, -33, { 1, -0.2, 0.2 })
			),
		},
		{
			"A",
			1,
			"inout",
			over(
				kneel,
				{ tremble = 0.028, py = -0.52, ppitch = 0.26, spitch = 0.46, hpitch = 0.2, wRp = 0.3, wLp = 0.3 },
				both(8, 30, -32, { 1, -0.2, 0.2 })
			),
		},
		{ "S", 1, "out", flung },
		{
			"F",
			0.7,
			"inout",
			over(
				flung,
				{ tremble = 0.012, py = 0.03, spitch = -0.42, hpitch = -0.38 },
				both(36, 58, 11, { 0.2, -0.8, 0.3 })
			),
		},
		{ "F", 1, "inout", over(flung, { py = -0.02, spitch = -0.12, hpitch = -0.1 }, both(37, 40, 2)) },
		{ "R", 1, "inout", "guard" },
	},
})

local call = {
	py = 0.01,
	pz = 0.0,
	pyaw = 0.16,
	ppitch = -0.04,
	syaw = 0.22,
	spitch = -0.18,
	sroll = 0.1,
	hyaw = -0.2,
	hpitch = -0.4,
	cRu = 0.6,
	R = { 16, 76, -6 },
	Re = { 0.9, 0, 0.2 },
	L = { -31, 24, 8 },
	fRy = 0.02,
}
act({
	name = "shardRain",
	what = "the shard rain (W 1.1, then shards for a second): coiled down on the right with the fist by the knee, then up from the\nlegs, the fist thrust at the sky; it pumps while the shards come down",
	strike = 0.24,
	follow = 0.45,
	recover = 0.7,
	legs = true,
	channel = true,
	lag = { head = 0.06, free = 0.05 },
	keys = {
		{
			"A",
			0.62,
			"inout",
			{
				py = -0.26,
				pz = 0.03,
				pyaw = -0.26,
				ppitch = 0.16,
				syaw = -0.32,
				spitch = 0.38,
				sroll = -0.12,
				hyaw = 0.4,
				hpitch = -0.3,
				R = { 30, 13, -4 },
				L = { -20, 36, -26 },
			},
		},
		{
			"A",
			1,
			"inout",
			{
				tremble = 0.015,
				py = -0.42,
				pz = 0.05,
				pyaw = -0.38,
				ppitch = 0.2,
				syaw = -0.44,
				spitch = 0.46,
				sroll = -0.14,
				hyaw = 0.44,
				hpitch = -0.3,
				R = { 30, 11, 0 },
				L = { -20, 36, -26 },
			},
		},
		{ "S", 1, "out", call },
		{
			"H",
			0.25,
			"inout",
			over(call, { py = -0.12, spitch = 0.0, syaw = 0.08, hpitch = -0.3, R = { 25, 58, -12 } }),
		},
		{ "H", 0.5, "inout", over(call, { tremble = 0.01 }) },
		{
			"H",
			0.75,
			"inout",
			over(call, { py = -0.12, spitch = 0.0, syaw = 0.08, hpitch = -0.3, R = { 25, 58, -12 } }),
		},
		{ "H", 1, "inout", over(call, { tremble = 0.01 }) },
		{ "F", 1, "inout", over(call, { py = -0.08, spitch = 0.08, hpitch = 0.05, R = { 27, 46, -18 } }) },
		{ "R", 1, "inout", "guard" },
	},
})

local breathe = over({
	py = -0.24,
	pz = -0.14,
	pyaw = -0.16, -- (the chest stays nearer the fighters than the cone's first edge, the head on it)
	ppitch = 0.24,
	syaw = -0.4,
	hyaw = 0.08,
	spitch = 0.5,
	hpitch = -0.12,
	cRu = 0.2,
	cLu = 0.2,
	cRf = -0.2,
	cLf = -0.2,
	fLz = -0.3,
	fRz = 0.2,
	fLx = -0.16,
	fRx = 0.18,
}, both(25, 20, -13, { 1, 0.1, 0.4 }))
act({
	name = "breath",
	what = "the frost breath (W 1.5, then a cone of frost swept across the front for 2.4 s): the chest swells and rears back with\nthe elbows drawn behind him, then he bows low over the fighters, the hands braced by his knees, and the breath pours out, turning with the cone",
	strike = 0.24,
	follow = 0.5,
	recover = 0.8,
	legs = true,
	channel = true,
	turnFeet = 0,
	keys = {
		{ "A", 0.25, "inout", over({ py = -0.12, spitch = 0.26, hpitch = 0.2 }, both(24, 24, -14)) },
		{
			"A",
			0.75,
			"inout",
			over({
				py = -0.02,
				pz = 0.08,
				pyaw = -0.14,
				ppitch = -0.1,
				syaw = -0.34,
				spitch = -0.22,
				hyaw = 0.06,
				hpitch = -0.24,
				cRu = 0.5,
				cLu = 0.5,
				cRf = -0.3,
				cLf = -0.3,
			}, both(33, 38, 15, { 0.7, 0, 0.7 })),
		},
		{
			"A",
			1,
			"inout",
			over({
				tremble = 0.008,
				py = 0.02,
				pz = 0.13,
				pyaw = -0.16,
				ppitch = -0.15,
				syaw = -0.4,
				spitch = -0.38,
				hyaw = 0.06,
				hpitch = -0.38,
				cRu = 0.6,
				cLu = 0.6,
				cRf = -0.35,
				cLf = -0.35,
			}, both(33, 40, 18, { 0.7, 0, 0.7 })),
		},
		{ "S", 1, "in", breathe },
		{
			"H",
			0.25,
			"inout",
			over(breathe, { tremble = 0.012, py = -0.28, spitch = 0.6, pyaw = -0.08, syaw = -0.2, hyaw = 0.04 }),
		},
		{
			"H",
			0.6,
			"inout",
			over(breathe, { tremble = 0.012, py = -0.22, spitch = 0.46, pyaw = 0, syaw = 0, hyaw = 0 }),
		},
		{
			"H",
			1,
			"inout",
			over(
				breathe,
				{ tremble = 0.012, py = -0.32, spitch = 0.64, hpitch = -0.1, pyaw = 0.1, syaw = 0.24, hyaw = -0.04 }
			),
		},
		{
			"F",
			1,
			"inout",
			over(
				breathe,
				{ py = -0.2, spitch = 0.4, hpitch = 0.1, pyaw = 0.06, syaw = 0.14, hyaw = 0 },
				both(25, 22, -14)
			),
		},
		{ "R", 1, "inout", "guard" },
	},
})

act({
	name = "javelins",
	what = "the javelins (W 1.1, a fan of icicles): the body side-on, the right hand cocked by the crown, the left arm laid at the\nfighter, then a long step and the throw, the arm falling across the front knee",
	strike = 0.2,
	follow = 0.55,
	recover = 0.7,
	legs = true,
	lag = { head = 0.05, free = 0.05 },
	keys = {
		{
			"A",
			0.6,
			"inout",
			{
				py = -0.08,
				pz = 0.12,
				pyaw = -0.5,
				ppitch = -0.04,
				syaw = -0.55,
				spitch = -0.06,
				hyaw = 0.85,
				hpitch = 0.12,
				cRu = 0.35,
				R = { 32, 54, 10 },
				Re = { 0.9, -0.3, 0 },
				L = { -4, 46, -33 },
				fLy = 0.08,
				fLz = -0.36,
				fRz = 0.24,
			},
		},
		{
			"A",
			1,
			"inout",
			{
				tremble = 0.01,
				py = -0.1,
				pz = 0.16,
				pyaw = -0.54,
				ppitch = -0.06,
				syaw = -0.6,
				spitch = -0.2,
				hyaw = 0.95,
				hpitch = 0.14,
				cRu = 0.45,
				R = { 24, 62, 27 },
				Re = { 0.9, -0.3, 0 },
				L = { -3, 48, -33 },
				fLy = 0.16,
				fLz = -0.48,
				fRz = 0.24,
			},
		},
		{
			"S",
			1,
			"in",
			{
				py = -0.2,
				pz = -0.2,
				pyaw = 0.32,
				ppitch = 0.12,
				syaw = 0.42,
				spitch = 0.3,
				hyaw = -0.4,
				hpitch = 0.02,
				cRf = 0.35,
				cRu = 0.2,
				R = { 4, 46, -42 },
				L = { -32, 30, 4 },
				wRp = -0.3,
				fLz = -0.48,
				fRz = 0.24,
				fRy = 0.05,
				fRp = -0.4,
			},
		},
		{
			"F",
			0.4,
			"out",
			{
				py = -0.28,
				pz = -0.24,
				pyaw = 0.44,
				ppitch = 0.22,
				syaw = 0.6,
				spitch = 0.46,
				hyaw = -0.6,
				hpitch = -0.1,
				cRf = 0.35,
				R = { -18, 19, -32 },
				L = { -34, 28, 12 },
				fLz = -0.48,
				fRz = 0.24,
				fRy = 0.08,
				fRp = -0.6,
			},
		},
		{
			"F",
			1,
			"inout",
			{
				py = -0.24,
				pz = -0.2,
				pyaw = 0.36,
				ppitch = 0.16,
				syaw = 0.42,
				spitch = 0.3,
				hyaw = -0.45,
				hpitch = -0.05,
				R = { -10, 21, -32 },
				L = { -33, 27, 6 },
				fLz = -0.48,
				fRz = 0.24,
				fRy = 0.04,
				fRp = -0.4,
			},
		},
		{ "R", 1, "inout", "guard" },
	},
})

local dig = over({
	py = -0.46,
	pz = 0.0,
	pyaw = 0,
	ppitch = 0.34,
	syaw = 0,
	spitch = 0.52,
	hpitch = -0.35,
	cRf = 0.1,
	cLf = 0.1,
	wRp = 0.4,
	wLp = 0.4,
	fLx = -0.2,
	fRx = 0.2,
	fLz = -0.12,
	fRz = 0.1,
}, both(22, 8, -22, { 1, 0, 0.3 }))
local heave = over({
	py = 0.02,
	pz = 0.02,
	pyaw = 0,
	ppitch = -0.06,
	syaw = 0,
	spitch = -0.2,
	hpitch = -0.1,
	cRu = 0.6,
	cLu = 0.6,
	wRp = -0.5,
	wLp = -0.5,
	fLx = -0.18,
	fRx = 0.18,
	fLz = -0.12,
	fRz = 0.1,
}, both(20, 74, -6, { 0.9, -0.2, 0.1 }))
act({
	name = "walls",
	what = "the glacier walls (W 2.2, walls of ice rising and sliding across the barrow): crouched with both hands dug under the\nground, he strains at it, it gives a little, then he heaves it all up over his head and thrusts it apart",
	strike = 0.42,
	follow = 0.95,
	recover = 0.85,
	legs = true,
	full = true,
	lag = { head = 0.05 },
	keys = {
		{ "A", 0.4, "inout", dig },
		{
			"A",
			0.62,
			"inout",
			over(dig, { tremble = 0.014, py = -0.33, spitch = 0.3, hpitch = -0.2 }, both(25, 20, -24, { 1, 0, 0.3 })),
		},
		{ "A", 0.78, "inout", over(dig, { tremble = 0.01, py = -0.46, spitch = 0.52, sroll = 0.06 }) },
		{ "A", 1, "inout", over(dig, { tremble = 0.024, py = -0.54, spitch = 0.64, hpitch = -0.45 }) },
		{ "S", 1, "in", heave },
		{ "F", 0.22, "out", over(heave, { py = 0.03, spitch = -0.26 }, both(23, 75, -2, { 0.9, -0.2, 0.1 })) },
		{
			"F",
			0.7,
			"inout",
			over(
				heave,
				{ tremble = 0.01, py = -0.04, spitch = -0.12, hpitch = 0.1, wRp = 0.4, wLp = 0.4 },
				both(38, 54, -8, { 0.3, -0.8, 0.2 })
			),
		},
		{
			"F",
			1,
			"inout",
			over(
				heave,
				{ tremble = 0.008, py = -0.11, spitch = 0.04, hpitch = 0.12, wRp = 0.3, wLp = 0.3 },
				both(40, 41, -14, { 0.3, -0.8, 0.2 })
			),
		},
		{ "R", 1, "inout", "guard" },
	},
})

---------------------------------------------------------------- roars, stagger, entrance, death

local bellow = over({
	py = -0.1,
	pz = -0.14,
	pyaw = 0,
	ppitch = 0.02,
	syaw = 0,
	spitch = -0.12,
	hpitch = -0.5,
	cRu = 0.4,
	cLu = 0.4,
	cRf = -0.2,
	cLf = -0.2,
	wRp = 0.3,
	wLp = 0.3,
	fLz = -0.34,
	fRz = 0.2,
	fLx = -0.18,
	fRx = 0.2,
}, both(41, 46, -9, { 0.3, -0.7, 0.4 }))
act({
	name = "roar",
	what = "the roar (the first aggro and the second phase): he gathers himself, the fists drawn\nin before the chest, then steps into a bellow, the head thrown up and the arms flung wide open at the fighters",
	strike = 0.24,
	follow = 1.2,
	recover = 0.8,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		{
			"A",
			0.55,
			"inout",
			over({
				py = -0.2,
				pz = 0.03,
				pyaw = 0,
				ppitch = 0.12,
				syaw = 0,
				spitch = 0.34,
				hpitch = 0.2,
				cRf = 0.3,
				cLf = 0.3,
			}, both(11, 34, -30, { 1, 0.2, 0 })),
		},
		{
			"A",
			1,
			"inout",
			over({
				tremble = 0.014,
				py = -0.27,
				pz = 0.06,
				pyaw = 0,
				ppitch = 0.14,
				syaw = 0,
				spitch = 0.44,
				hpitch = 0.26,
				cRf = 0.4,
				cLf = 0.4,
				fLy = 0.06,
				fLz = -0.2,
			}, both(8, 32, -29, { 1, 0.2, 0 })),
		},
		{ "S", 1, "out", bellow },
		{
			"F",
			0.35,
			"inout",
			over(
				bellow,
				{ tremble = 0.018, py = -0.05, spitch = -0.22, hpitch = -0.55, hyaw = 0.2, hroll = 0.06 },
				both(41, 52, -6, { 0.3, -0.7, 0.4 })
			),
		},
		{
			"F",
			0.75,
			"inout",
			over(
				bellow,
				{ tremble = 0.018, py = -0.12, spitch = -0.1, hpitch = -0.5, hyaw = -0.2, hroll = -0.06 },
				both(42, 45, -12, { 0.3, -0.7, 0.4 })
			),
		},
		{ "F", 1, "inout", over(bellow, { py = -0.12, spitch = 0.12, hpitch = -0.14 }, both(35, 32, -16)) },
		{ "R", 1, "inout", "guard" },
	},
})

local crowned = over({
	py = -0.02,
	pz = 0.02,
	pyaw = 0,
	ppitch = -0.06,
	syaw = 0,
	spitch = -0.24,
	hpitch = -0.34,
	cRu = 0.5,
	cLu = 0.5,
	fLx = -0.2,
	fRx = 0.2,
}, both(36, 62, 0, { 0.6, -0.8, 0 }))
act({
	name = "rage",
	what = "the rage (his last phase, the enrage): both fists over the crown, slammed into the ground, and out of the crouch he\nrises to a bellow at the sky with the fists clenched wide beside his head",
	strike = 0.3,
	follow = 1.3,
	recover = 0.8,
	legs = true,
	full = true,
	lag = { head = 0.05 },
	keys = {
		{ "A", 0.5, "inout", over(fistsUp, { fLx = -0.2, fRx = 0.2 }, both(14, 73, 2, { 0.9, 0, 0 })) },
		{
			"A",
			0.75,
			"in",
			over(
				fistsDown,
				{ py = -0.42, pz = -0.08, fLz = -0.16, fLx = -0.2, fRx = 0.2 },
				both(17, 9, -25, { 1, 0.2, 0.2 })
			),
		},
		{
			"A",
			1,
			"out",
			over(
				fistsDown,
				{ tremble = 0.02, py = -0.52, spitch = 0.78, pz = -0.08, fLz = -0.16, fLx = -0.2, fRx = 0.2 },
				both(17, 9, -25, { 1, 0.2, 0.2 })
			),
		},
		{ "S", 1, "inout", crowned },
		{
			"F",
			0.45,
			"inout",
			over(
				crowned,
				{ tremble = 0.026, py = 0.03, spitch = -0.36, hyaw = 0.24 },
				both(32, 70, 2, { 0.6, -0.8, 0 })
			),
		},
		{
			"F",
			0.8,
			"inout",
			over(
				crowned,
				{ tremble = 0.026, py = -0.09, spitch = -0.2, hyaw = -0.24 },
				both(37, 58, -3, { 0.6, -0.8, 0 })
			),
		},
		{
			"F",
			1,
			"inout",
			over(crowned, { py = -0.08, spitch = 0.02, hpitch = -0.1 }, both(34, 46, -8, { 0.6, -0.8, 0 })),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local sunk = {
	py = -0.5,
	pz = -0.06,
	pyaw = 0.1,
	ppitch = 0.3,
	syaw = 0.12,
	spitch = 0.58,
	sroll = -0.08,
	hpitch = 0.35,
	hroll = 0.12,
	R = { 17, 8, -26 },
	Re = { 1, 0.2, 0.2 },
	L = { -23, 25, -16 },
	fLz = -0.42,
	fLx = -0.16,
	fRz = 0.46,
	fRx = 0.16,
	fRy = 0.1,
	fRp = -0.8,
}
act({
	name = "stagger",
	what = "the stagger (the endless winter broken, 4 s): his knees give at once and the head drops, a hand to the\nchest, he goes down on one knee, props himself on the right fist with the head hanging, sways there, and pushes himself up",
	strike = 0.2,
	follow = 2.7,
	recover = 1.1,
	legs = true,
	full = true,
	lag = { head = 0.1, free = 0.08 },
	keys = {
		{
			"S",
			1,
			"out",
			{
				py = -0.26,
				pz = 0.08,
				pyaw = 0.14,
				ppitch = 0.12,
				syaw = 0.22,
				spitch = 0.36,
				sroll = 0.16,
				hpitch = 0.5,
				hroll = 0.2,
				R = { 27, 20, -10 },
				L = { -11, 33, -25 },
				fRz = 0.36,
				fRx = 0.16,
			},
		},
		{ "F", 0.24, "in", sunk },
		{ "F", 0.3, "out", over(sunk, { py = -0.53, spitch = 0.66, hpitch = 0.45 }) },
		{
			"F",
			0.55,
			"inout",
			over(
				sunk,
				{ py = -0.48, spitch = 0.54, hpitch = 0.3, hyaw = 0.2, hroll = -0.16, sroll = 0.1, syaw = 0.02 }
			),
		},
		{ "F", 0.8, "inout", over(sunk, { py = -0.54, spitch = 0.68, hpitch = 0.46, hyaw = -0.2, sroll = -0.16 }) },
		{ "F", 1, "inout", over(sunk, { py = -0.48, spitch = 0.52, hpitch = 0.1, hroll = 0 }) },
		{
			"R",
			0.5,
			"inout",
			{
				py = -0.22,
				ppitch = 0.16,
				spitch = 0.34,
				R = { 22, 19, -24 },
				L = { -25, 23, -18 },
				fLz = -0.34,
				fRz = 0.26,
				fRy = 0.06,
			},
		},
		{ "R", 1, "inout", "guard" },
	},
})

local bowed = over(sunk, {
	pyaw = 0,
	syaw = 0,
	sroll = 0,
	hroll = 0,
	hpitch = 0.55,
	py = -0.53,
	L = { -19, 20, -20 },
	Le = { 1, 0, 0.2 },
})
act({
	name = "spawn",
	what = "the entrance: he kneels bowed on his fist as he kneels in his barrow; the head comes up first, then he pushes himself\nup, straightens to his full height with the arms opening, and settles",
	strike = 0.4,
	follow = 2.3,
	recover = 1.0,
	legs = true,
	full = true,
	keys = {
		{ "A", 0, "lin", bowed },
		{ "S", 1, "inout", over(bowed, { py = -0.51, spitch = 0.5, hpitch = -0.2 }) },
		{ "F", 0.18, "inout", over(bowed, { py = -0.52, spitch = 0.54, hpitch = -0.3 }) },
		{
			"F",
			0.5,
			"inout",
			{
				py = -0.24,
				pz = -0.06,
				ppitch = 0.16,
				spitch = 0.36,
				hpitch = -0.1,
				R = { 21, 19, -24 },
				L = { -24, 24, -18 },
				fLz = -0.38,
				fRz = 0.3,
				fRy = 0.12,
				fRp = -0.2,
			},
		},
		{
			"F",
			0.82,
			"inout",
			over({
				py = 0.0,
				pz = 0.02,
				pyaw = 0,
				ppitch = -0.06,
				syaw = 0,
				spitch = -0.2,
				hpitch = 0.12,
				cRu = 0.3,
				cLu = 0.3,
			}, both(34, 32, -4, { 0.8, -0.3, 0.4 })),
		},
		{
			"F",
			1,
			"inout",
			over({
				py = 0.0,
				pz = 0.02,
				pyaw = 0,
				ppitch = -0.06,
				syaw = 0,
				spitch = -0.22,
				hpitch = 0.16,
				cRu = 0.35,
				cLu = 0.35,
			}, both(34, 33, -3, { 0.8, -0.3, 0.4 })),
		},
		{ "R", 1, "inout", "guard" },
	},
})

local knees = {
	py = -0.52,
	pz = 0.06,
	pyaw = 0,
	ppitch = 0.1,
	proll = -0.04,
	syaw = 0,
	spitch = 0.36,
	sroll = 0.05,
	hpitch = 0.5,
	hroll = 0.12,
	cRu = 0,
	cLu = 0,
	R = { 24, 11, -10 },
	L = { -25, 11, -8 },
	fLz = 0.46,
	fRz = 0.52,
	fLx = -0.1,
	fRx = 0.1,
	fLy = 0.14,
	fRy = 0.14,
	fLyaw = 0.05,
	fRyaw = -0.05,
	fLp = -0.9,
	fRp = -0.9,
}
local fallen = {
	py = -0.76,
	pz = -0.42,
	pyaw = 0,
	ppitch = 1.42,
	proll = 0.05,
	syaw = 0,
	spitch = 0.08,
	hpitch = -0.2,
	hyaw = -0.8,
	cRu = 0,
	cLu = 0,
	aRp = 0,
	aRo = 1.3,
	aRy = 0,
	eR = 0.35,
	aLp = 0,
	aLo = 1.3,
	aLy = 0,
	eL = 0.4,
	wRp = 0,
	wLp = 0,
	fLz = 0.55,
	fRz = 0.6,
	fLx = -0.08,
	fRx = 0.1,
	fLy = 0.1,
	fRy = 0.1,
	fLyaw = 0,
	fRyaw = 0,
	fLp = -1.3,
	fRp = -1.35,
}
act({
	name = "death",
	what = "the death (6.5 s: a mountain falling, the look's clone breaking up over it): rocked back with the arms wide, he takes a\nstep to hold himself, sinks on both knees with the arms hanging, reaches once more for the ground before him, and\ntopples forward on his face",
	strike = 0.3,
	follow = 2.6,
	recover = 3.6,
	legs = true,
	hold = true,
	full = true,
	lag = { head = 0.14, free = 0.1 },
	keys = {
		{
			"S",
			1,
			"out",
			{
				py = -0.04,
				pz = 0.14,
				pyaw = 0,
				ppitch = -0.12,
				syaw = -0.1,
				spitch = -0.34,
				hpitch = -0.45,
				cRu = 0.3,
				cLu = 0.3,
				R = { 38, 46, 2 },
				L = { -37, 41, 4 },
				fRz = 0.3,
			},
		},
		{
			"F",
			0.32,
			"inout",
			{
				py = -0.16,
				pz = -0.1,
				ppitch = 0.16,
				spitch = 0.36,
				sroll = 0.08,
				hpitch = 0.3,
				R = { 24, 23, -20 },
				L = { -26, 24, -18 },
				fLz = -0.34,
				fRz = 0.2,
			},
		},
		{
			"F",
			0.58,
			"inout",
			{
				py = -0.36,
				pz = -0.03,
				ppitch = 0.18,
				spitch = 0.42,
				sroll = -0.1,
				hpitch = 0.42,
				hroll = -0.15,
				R = { 25, 16, -17 },
				L = { -25, 16, -16 },
				fLz = -0.22,
				fRz = 0.24,
			},
		},
		{ "F", 1, "in", knees },
		{ "R", 0.06, "out", over(knees, { py = -0.55, spitch = 0.46, hpitch = 0.62 }) },
		{
			"R",
			0.32,
			"inout",
			over(knees, {
				proll = 0.05,
				spitch = 0.36,
				sroll = -0.1,
				hpitch = 0.45,
				hroll = -0.2,
				R = { 21, 26, -26 },
				L = { -25, 11, -8 },
			}),
		},
		{ "R", 0.45, "inout", over(knees, { ppitch = 0.25, spitch = 0.42, hpitch = 0.6, R = { 20, 16, -26 } }) },
		{ "R", 0.72, "in", fallen },
		{ "R", 0.8, "out", over(fallen, { py = -0.72, ppitch = 1.37, hyaw = -0.85 }) },
		{ "R", 1, "inout", over(fallen, { py = -0.77, ppitch = 1.45, hyaw = -0.85, spitch = 0.05 }) },
	},
})

return M
