--!strict
-- 2026-12-23, the regular wyvern: the walk and the trot, and the death. Built on the style in Data/BipedStyles (`base`),
-- which stays as it is (the young frost dragon shares it): `a` goes to the game, `b` is the other version shown for
-- rating.
-- * The feet do not slide: the engine moves a planted foot over half a cycle's distance (`k` / 2), so only a stance of
--   half the cycle (`duty` 0.5) keeps it on the ground's pace; the strides are as long as the legs reach, which slows
--   the steps to a heavy beast's (walk 0.8 s a cycle, not 0.5).
-- * The weight: `sway` below zero brings the pelvis over the standing leg and drops the hip of the swinging one.
type Style = { [string]: any }
type Pose = { [string]: number }

-- The wings shut along the back, the tips to the tail (fitted to the mesh).
local FOLDED: Pose = {
	aRp = -1.51,
	aRo = 1.48,
	aRy = -1.3,
	aRt = 1.27,
	eR = 1.59,
	wRp = -0.27,
	wRy = 0.01,
	wRr = 0.48,
	aLp = -1.05,
	aLo = 1.39,
	aLy = -1.66,
	aLt = 1.15,
	eL = 1.41,
	wLp = -0.29,
	wLy = 0.06,
	wLr = 0.85,
}
-- The right foot of this export rests 0.2 studs over the ground, the left on it; the claws a little up, so the toes'
-- roll at the push-off does not press them into the ground.
local FEET: Pose = { fRy = -0.118, tR = 0.15, tL = 0.15 }

-- Dead on its left side, the lower wing spread under it (fitted to the mesh: the lowest points on the ground).
local LYING: Pose = {
	py = -0.6,
	proll = 0.83,
	ppitch = 0.2,
	spitch = 0.69,
	sroll = -0.84,
	hpitch = 1.58,
	hroll = 0.79,
	hyaw = -0.58,
	aLo = -1.19,
	aLp = 1.69,
	aLt = 0.7,
	aLy = 0.93,
	aRo = 0.37,
	aRp = 0.15,
	aRt = 0.55,
	aRy = 0.59,
	eL = 3.09,
	eR = 0.13,
	wLp = 0.79,
	wLr = -1.01,
	wLy = -2.08,
	wRp = -1.45,
	wRr = -0.46,
	wRy = -0.3,
	fLx = -0.36,
	fLy = 0.12,
	fLz = -0.95,
	fRx = -0.56,
	fRy = -0.1,
	fRz = -0.67,
}

local function with(pose: Pose, ...: Pose): Pose
	local out = table.clone(pose)
	for _, over in { ... } do
		for key, value in over do
			out[key] = value
		end
	end
	return out
end

-- The base's gaits with `over` its own and the rest pose under `posture`.
local function gaits(base: Style, posture: Pose, over: Style): Style
	local out = table.clone(base.procedural)
	out.rest = with(out.rest, FOLDED, FEET, posture)
	for key, value in over do
		out[key] = value
	end
	return out
end

-- The base's death in 1.45 s, down onto LYING (the base's body lay 0.9 studs in the ground).
local function death(base: Style): Style
	local out = table.clone(base.actions.deathDragon)
	out.follow, out.recover = 0.75, 0.45
	local keys = table.clone(out.keys)
	local n = #keys
	local function pose(i: number, value: Pose)
		keys[i] = table.clone(keys[i])
		keys[i].pose = value
	end
	-- (half way down the lower wing is shut already: spread, it would sweep a stud and a half through the ground)
	local falling = with(keys[2].pose, {
		py = -0.36,
		proll = 0.5,
		spitch = 0.3,
		hpitch = 0.9,
		fLx = -0.32,
		fLy = 0.10,
		fLz = -0.82,
		fRx = -0.46,
		fRy = -0.09,
		fRz = -0.55,
		fLp = 0.05,
		fRp = 0.05,
	})
	for key, value in LYING do
		if string.match(key, "^[aw]L") or key == "eL" then
			falling[key] = value
		end
	end
	pose(n - 2, with(LYING, { py = LYING.py + 0.01 }))
	pose(n - 1, with(LYING, { py = LYING.py + 0.05, hpitch = LYING.hpitch - 0.15 }))
	pose(n, LYING)
	table.insert(keys, 3, { seg = "F", u = 0.65, ease = "lin", pose = falling })
	out.keys = keys
	return out
end

return function(base: Style, _mirrored: (any) -> any): { a: Style, b: Style }
	local actions = table.clone(base.actions)
	actions.deathDragon = death(base)

	-- a: the great predator: the chest carried forward over the legs, the head up, the tail out behind; long steps, the
	-- whole body rolling onto each
	local a = table.clone(base)
	a.actions = actions
	a.procedural = gaits(base, { py = -0.08, spitch = 0.5, hpitch = -0.45 }, {
		footZ = -0.25,
		walk = { k = 2.5, duty = 0.5, lift = 0.26, bob = 0.055, sway = -0.13, yaw = 0.13, lean = 0.06 },
		run = { k = 2.7, duty = 0.5, lift = 0.3, bob = 0.075, sway = -0.1, yaw = 0.1, lean = 0.16 },
	})

	-- b: the stalker: low on bent legs, the neck stretched along the ground, shorter and quicker steps, winding from
	-- side to side
	local b = table.clone(base)
	b.actions = actions
	b.procedural = gaits(base, { py = -0.16, spitch = 0.8, hpitch = -0.62 }, {
		footZ = -0.27,
		walk = { k = 2.1, duty = 0.5, lift = 0.18, bob = 0.025, sway = -0.07, yaw = 0.28, lean = 0.03 },
		run = { k = 2.6, duty = 0.5, lift = 0.24, bob = 0.05, sway = -0.06, yaw = 0.17, lean = 0.1 },
	})
	return { a = a, b = b }
end
