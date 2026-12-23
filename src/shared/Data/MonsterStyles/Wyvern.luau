--!strict
-- 2026-12-23, the regular wyvern: the walk and the trot, and the death. Built on the style in Data/BipedStyles (`base`),
-- which stays as it is: the young frost dragon shares it.
-- * The feet do not slide: the engine moves a planted foot over half a cycle's distance (`k` / 2), so only a stance of
--   half the cycle (`duty` 0.5) keeps it on the ground's pace; the strides are as long as the legs reach, which slows
--   the steps to a heavy beast's (about a second a cycle, not 0.5).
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

-- Dead, fitted to the mesh: toppled onto its right side, the lowest points on the ground, the neck stretched ahead, the
-- head on its cheek, a wing spread flat beside it.
local ON_SIDE: Pose = {
	py = -0.51,
	proll = -0.83,
	ppitch = 0.13,
	spitch = 0.75,
	sroll = 0.78,
	hpitch = 1.3,
	hroll = 0.32,
	hyaw = -0.66,
	aRp = 0.05,
	aRo = 0.54,
	aRy = -0.42,
	aRt = 0.94,
	eR = -0.49,
	wRp = -0.14,
	wRy = 0.34,
	wRr = 0.45,
	aLp = -0.16,
	aLo = 0.45,
	aLy = 0.91,
	aLt = 1.54,
	eL = -0.13,
	wLp = 1.8,
	wLy = 0.81,
	wLr = -2.13,
	fLx = 0.44,
	fLy = -0.04,
	fLz = -0.2,
	fRx = 0.28,
	fRy = -0.15,
	fRz = -0.6,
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

-- `from` toward `to` by `k`, the controls picked by `only`.
local function toward(from: Pose, to: Pose, k: number, only: (string) -> boolean): Pose
	local out = table.clone(from)
	for key, value in to do
		if only(key) then
			local at = from[key] or 0
			out[key] = at + (value - at) * k
		end
	end
	return out
end

-- A wing's control (a / e / w + side: aRp, eL, wRy).
local function isWing(key: string): boolean
	return string.match(key, "^[aew][RL]") ~= nil
end
local function isBody(key: string): boolean
	return not isWing(key)
end

-- The death in 1.45 s, down onto `lying`: the base's last rear and buckling legs, the breast hits the ground at 0.95 s
-- with the wings still up, they and the head come down 0.1-0.15 s after it, and the body settles. `step`: the feet half
-- way down.
local function death(base: Style, lying: Pose, step: Pose?): Style
	local out = table.clone(base.actions.deathDragon)
	out.follow, out.recover = 0.75, 0.45
	local rear, buckle = out.keys[1], out.keys[2].pose
	local falling = with(toward(toward(buckle, lying, 0.55, isBody), lying, 0.1, isWing), step or {})
	falling.py += 0.1
	local crash = toward(toward(buckle, lying, 1, isBody), lying, 0.4, isWing)
	crash.hpitch = lying.hpitch * 0.55
	local wingsDown = with(lying, { py = lying.py + 0.035, spitch = lying.spitch - 0.05 })
	out.keys = {
		rear,
		{ seg = "F", u = 0.4, ease = "in", pose = buckle },
		{ seg = "F", u = 0.7, ease = "lin", pose = falling },
		{ seg = "F", u = 0.95, ease = "lin", pose = crash },
		{ seg = "R", u = 0.35, ease = "inout", pose = wingsDown },
		{ seg = "R", u = 0.7, ease = "inout", pose = lying },
		{ seg = "R", u = 1, ease = "lin", pose = lying },
	}
	return out
end

return function(base: Style): Style
	local style = table.clone(base)
	style.actions = table.clone(base.actions)
	-- (the feet half way down slide out from under the hip: straight to where they lie, the thigh would turn over)
	style.actions.deathDragon =
		death(base, ON_SIDE, { fRx = 0.15, fRy = 0.07, fRz = -0.11, fLx = 0.19, fLy = -0.03, fLz = -0.17 })
	-- The stalker: the neck stretched along the ground, short winding steps from side to side; the trot is another gait:
	-- long steps, the body thrown forward, the tail almost still.
	style.procedural = gaits(base, { py = -0.05, spitch = 0.8, hpitch = -0.62 }, {
		footZ = -0.27,
		walk = { k = 2.3, duty = 0.5, lift = 0.18, bob = 0.04, sway = -0.09, yaw = 0.28, lean = 0.03 },
		run = { k = 2.7, duty = 0.5, lift = 0.32, bob = 0.09, sway = -0.07, yaw = 0.07, lean = 0.15 },
	})
	return style
end
