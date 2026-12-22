--!strict
-- Skill animations of characters (S28, DESIGN §14): one procedural motion per active skill, played by
-- AnimationController through Logic/SkillPose (Motor6D.Transform over the default animation, like the S22 attack
-- poses). Same joint frame as Data/AttackMotions — degrees, CFrame.fromEulerAnglesYXZ(x, y, z) in the torso frame:
--   arms (rShoulder, rElbow, rWrist, lShoulder, lElbow, lWrist): z tilts the hanging limb sideways (+ towards the
--     character's right), x lifts it forward / up, y turns the lifted limb to the left; elbows / wrists bend with +x;
--   waist: + x leans back, + y turns the upper body left;
--   root (whole body, the RootJoint; HumanoidRootPart is not moved): { pitch (+ leans back), yaw (+ left), roll,
--     lift in studs } — a visual jump or crouch only, the physics body stays where it is;
--   neck (2026-12-22): the head against the chest, x up, y left: keeps the face on the target while the body turns;
--   rHip, lHip: x lifts the leg forward, z sideways (+ right); rKnee, lKnee: { bend } (+ the shin folds back).
-- `keys` are { t, pose, ease } (t = seconds from the start, poses absolute; a joint missing from every key is left
-- to the default animation, so a motion without legs keeps walking); after the last key the pose returns to rest
-- over `recover`. Events: `hit` (melee blow, area burst — the server delays the damage by it, at most 0.6 s),
-- `release` (projectile leaves), `land` (end of a jump). `loop` repeats a stretch while a channel lasts; `lock`
-- holds the character still while the motion plays (unless a breakpoint lets it move, Data/Skills castMove);
-- `trail` shows the weapon trail from..to (seconds).
-- `clip` (S113): a real clip `{ id, hit = "Hit", speed?, hitTime? }` plays instead of the keys; its marker is fitted to
-- the motion's `hit` (or `release`) (Logic/ClipFit); the keys stay as the fallback. Never on a channel (`loop`).
-- `variants` (S114): other keys for a weapon family (Data/AttackMotions.byWeapon: "slash2h", "thrust", …), a number of
-- waves of the cast (the `w` of the cast event: breakpoints and nodes adding hits) or a cast while walking (castMove,
-- the `mv` of the cast event). A variant has no events: hit / release / land / loop / lock always come from the motion
-- itself, so the server's times never change (tests/fixtures/skill_timing). Logic/SkillPose.pick chooses the first
-- variant whose given conditions all hold (`hits` = at least that many waves); a clip plays only for the motion itself.

export type Joint = string
export type Pose = { [Joint]: { number } }
export type Ease = "linear" | "in" | "out" | "inOut" | "snap" | "back" -- snap / back: owner 2026-12-08 (Logic/SkillPose)
export type Key = { t: number, pose: Pose, ease: Ease? }
-- A real clip (same shape as Data/AttackMotions.Clip, Logic/ClipFit): "rbxassetid://<digits>", the marker name, the
-- speed without a marker time, the marker's time at speed 1.
export type Clip = { id: string, hit: string?, speed: number?, hitTime: number? }

-- S114: other keys of a motion under a condition (no events: those stay the motion's).
export type Variant = {
	weapon: string?, -- weapon family (AttackMotions.byWeapon value) of the caster's weapon
	hits: number?, -- at least this many waves (cast event `w`)
	move: boolean?, -- the cast lets the caster walk (cast event `mv`)
	keys: { Key },
	recover: number?,
	trail: { from: number, to: number }?,
}

export type Motion = {
	keys: { Key },
	recover: number,
	hit: number?,
	release: number?,
	land: number?,
	loop: { from: number, to: number }?,
	lock: boolean?,
	trail: { from: number, to: number }?,
	clip: Clip?, -- S113: e.g. clip = { id = "rbxassetid://1234567890", hit = "Hit", hitTime = 0.42 }
	variants: { Variant }?, -- S114
	-- 2026-12-12 (emotes): the keys are joined by a smooth curve (monotone cubic, Logic/SkillPose) instead of easing
	-- to a stop at every key; a key with its own `ease` still eases into itself (a clap, a snap).
	smooth: boolean?,
	-- 2026-12-22: a cast that may be made on the run: while the caster moves, the walk keeps the legs and the root and
	-- only the upper body plays the motion (standing still, the whole body does).
	run: boolean?,
}

local SkillMotions = {}

SkillMotions.ARM_JOINTS = { "rShoulder", "rElbow", "rWrist", "lShoulder", "lElbow", "lWrist" }
SkillMotions.JOINTS = {
	"rShoulder",
	"rElbow",
	"rWrist",
	"lShoulder",
	"lElbow",
	"lWrist",
	"waist",
	"root",
	"rHip",
	"lHip",
	"rKnee",
	"lKnee",
	"neck",
}
-- Values per joint (root has a lift, knees only bend).
SkillMotions.SIZE = { root = 4, rKnee = 1, lKnee = 1 }
SkillMotions.MAX_HIT = 0.6

-- Pose helpers -----------------------------------------------------------------------------------------------

local function merge(...: Pose): Pose
	local out: Pose = {}
	for i = 1, select("#", ...) do
		local pose = select(i, ...)
		for joint, value in pose do
			out[joint] = value
		end
	end
	return out
end

-- Knees bent and the body lowered (depth 0..1.5).
local function crouch(depth: number): Pose
	return {
		root = { 0, 0, 0, -0.9 * depth },
		rHip = { 38 * depth, 0, 2 },
		lHip = { 38 * depth, 0, -2 },
		rKnee = { 70 * depth },
		lKnee = { 70 * depth },
	}
end

-- Legs straight (back to the stance after a crouch / a jump).
local STAND: Pose = {
	root = { 0, 0, 0, 0 },
	rHip = { 0, 0, 0 },
	lHip = { 0, 0, 0 },
	rKnee = { 0 },
	lKnee = { 0 },
}

-- Airborne: the body up by `lift`, legs tucked.
local function air(lift: number, tuck: number?): Pose
	local k = tuck or 1
	return {
		root = { 0, 0, 0, lift },
		rHip = { 45 * k, 0, 4 },
		lHip = { 30 * k, 0, -4 },
		rKnee = { 70 * k },
		lKnee = { 55 * k },
	}
end

-- Lunge: right leg forward.
local function lunge(depth: number): Pose
	return {
		root = { -6 * depth, 0, 0, -0.5 * depth },
		rHip = { 50 * depth, 0, 4 },
		lHip = { -22 * depth, 0, -4 },
		rKnee = { 55 * depth },
		lKnee = { 20 * depth },
	}
end

-- Kneeling on the left knee.
local KNEEL: Pose = {
	root = { 0, 0, 0, -1.3 },
	rHip = { 80, 0, 6 },
	lHip = { -8, 0, -4 },
	rKnee = { 85 },
	lKnee = { 100 },
}

-- Both arms high over the head (two-handed grip).
local OVERHEAD: Pose = {
	rShoulder = { 172, 0, 12 },
	rElbow = { 45, 0, 0 },
	lShoulder = { 160, 0, 28 },
	lElbow = { 50, 0, 0 },
}

-- Both arms down in front (after a slam).
local SLAMMED: Pose = {
	rShoulder = { 25, 0, -6 },
	rElbow = { 6, 0, 0 },
	lShoulder = { 28, 0, 14 },
	lElbow = { 10, 0, 0 },
}

-- Warrior poses shared by several motions (S74).
-- Battle Cry: the weapon thrust up, the roar.
local ROAR: Pose = merge(STAND, {
	rShoulder = { 175, 0, 10 },
	rElbow = { 10, 0, 0 },
	lShoulder = { 60, 0, -40 },
	lElbow = { 90, 0, 0 },
	waist = { 18, 0, 0 },
	root = { 6, 0, 0, 0.2 },
})
-- Charge: bent forward, running.
local CHARGE_RUN: Pose = {
	root = { -22, 0, 0, -0.3 },
	waist = { -12, 0, 0 },
	rShoulder = { -35, 0, 10 },
	rElbow = { 40, 0, 0 },
	lShoulder = { 40, 0, -10 },
	lElbow = { 70, 0, 0 },
	rHip = { 45, 0, 0 },
	lHip = { -25, 0, 0 },
	rKnee = { 60 },
	lKnee = { 20 },
}
-- Bloodlust: the hunch before the roar.
local HUNCH: Pose = merge(crouch(0.4), {
	waist = { -22, 0, 0 },
	rShoulder = { 40, 0, 10 },
	rElbow = { 115, 0, 0 },
	lShoulder = { 40, 0, -10 },
	lElbow = { 115, 0, 0 },
})
-- Last Bastion guard: low stance, shield arm forward, weapon held back (shared by Intercept and Shield Wall).
local GUARD: Pose = merge(crouch(0.45), {
	lShoulder = { 88, 10, -22 },
	lElbow = { 72, 0, 0 },
	rShoulder = { 22, 0, 30 },
	rElbow = { 65, 0, 0 },
	waist = { -10, 10, 0 },
})

local function k(t: number, pose: Pose, ease: Ease?): Key
	return { t = t, pose = pose, ease = ease }
end

-- S114: a typed variant (the checker cannot unify table literals with different optional fields in one list).
local function variant(def: Variant): Variant
	return def
end

local motions: { [string]: Motion } = {}

-- Warrior ----------------------------------------------------------------------------------------------------
-- Motion pass (owner 2026-12-08, "animations weak — really try"): weight and fury. A blow loads the back leg and winds
-- the waist away (an "out" wind-up, a held coil), swings in fast with the hips, waist and off arm ("in"), lands on the
-- server's event with a root dip and a "snap" / "back" recoil, follows through and settles. Stomps bend the knees for
-- real, shield blows are driven from the legs, roars throw the chest open.

-- Lunge on the left leg (the mirror of `lunge`): blows driven from the left foot.
local function lungeLeft(depth: number): Pose
	return {
		root = { -6 * depth, 0, 0, -0.5 * depth },
		rHip = { -22 * depth, 0, 4 },
		lHip = { 50 * depth, 0, -4 },
		rKnee = { 20 * depth },
		lKnee = { 55 * depth },
	}
end

-- The weight on the back (left) leg, the front knee soft: the load before a blow.
local function loadBack(depth: number): Pose
	return {
		root = { 4 * depth, 0, 0, -0.35 * depth },
		rHip = { 10 * depth, 0, 6 },
		lHip = { -14 * depth, 0, -6 },
		rKnee = { 18 * depth },
		lKnee = { 45 * depth },
	}
end

-- Feet set wide and the knees bent: a braced stance.
local function braced(depth: number): Pose
	return {
		root = { 0, 0, 0, -0.6 * depth },
		rHip = { 24 * depth, 0, 12 },
		lHip = { 24 * depth, 0, -12 },
		rKnee = { 48 * depth },
		lKnee = { 48 * depth },
	}
end

-- Mighty Strike: the blade drawn up over the right shoulder with the waist wound away and the weight on the back leg,
-- coiled once more behind the head (the left hand reaching at the target), then a heavy diagonal cut with a lunge: the
-- arm crosses the shoulder line exactly at the hit (0.3) while the left arm pulls back, the blade runs on low to the
-- left hip and bounces back a little. S114: a two-handed weapon (slash2h) holds the hilt with both hands and winds up
-- a little longer.
local MIGHTY_DRAW: Pose = merge(loadBack(0.7), {
	root = { 3, -8, 0, -0.22 },
	rShoulder = { 150, 0, 38 },
	rElbow = { 75, 0, 0 },
	rWrist = { -20, 0, 0 },
	lShoulder = { 55, 20, -12 },
	lElbow = { 30, 0, 0 },
	waist = { 8, -22, 0 },
})
local MIGHTY_WINDUP: Pose = merge(loadBack(1), {
	root = { 5, -14, 0, -0.35 },
	rShoulder = { 172, 0, 28 },
	rElbow = { 95, 0, 0 },
	rWrist = { -30, 0, 0 },
	lShoulder = { 78, 25, -14 },
	lElbow = { 12, 0, 0 },
	waist = { 12, -30, 0 },
})
local MIGHTY_CUT: Pose = merge(lunge(1), {
	root = { -14, 10, 0, -0.55 },
	rShoulder = { 98, 0, -16 },
	rElbow = { 8, 0, 0 },
	rWrist = { 12, 0, 0 },
	lShoulder = { -18, 0, -24 },
	lElbow = { 40, 0, 0 },
	waist = { -14, 20, 0 },
})
local MIGHTY_LOW: Pose = merge(lunge(1.1), {
	root = { -16, 16, 0, -0.65 },
	rShoulder = { 22, 0, -44 },
	rElbow = { 4, 0, 0 },
	rWrist = { 24, 0, 0 },
	lShoulder = { -28, 0, -30 },
	lElbow = { 50, 0, 0 },
	waist = { -20, 30, 0 },
})
local MIGHTY_BOUNCE: Pose = merge(lunge(1), {
	root = { -10, 12, 0, -0.5 },
	rShoulder = { 32, 0, -32 },
	rElbow = { 14, 0, 0 },
	rWrist = { 14, 0, 0 },
	lShoulder = { -10, 0, -20 },
	lElbow = { 40, 0, 0 },
	waist = { -14, 22, 0 },
})
-- The left hand on the hilt of a two-handed weapon (S114 variant): the left arm follows the right one.
local function twoHanded(pose: Pose, left: { number }, elbow: number): Pose
	return merge(pose, { lShoulder = left, lElbow = { elbow, 0, 0 } })
end
motions.mightyStrike = {
	keys = {
		k(0.12, MIGHTY_DRAW, "out"),
		k(0.23, MIGHTY_WINDUP, "inOut"),
		k(0.3, MIGHTY_CUT, "in"),
		k(0.38, MIGHTY_LOW, "snap"),
		k(0.5, MIGHTY_BOUNCE, "inOut"),
	},
	recover = 0.3,
	hit = 0.3,
	trail = { from = 0.2, to = 0.4 },
	variants = {
		variant({
			weapon = "slash2h",
			keys = {
				k(0.12, twoHanded(MIGHTY_DRAW, { 138, 0, 40 }, 80), "out"),
				k(0.25, twoHanded(MIGHTY_WINDUP, { 160, 0, 36 }, 95), "inOut"),
				k(0.3, twoHanded(MIGHTY_CUT, { 92, 0, 16 }, 30), "in"),
				k(0.38, twoHanded(MIGHTY_LOW, { 28, 0, -10 }, 12), "snap"),
				k(0.5, twoHanded(MIGHTY_BOUNCE, { 36, 0, -6 }, 16), "inOut"),
			},
			trail = { from = 0.24, to = 0.4 },
		}),
	},
}

-- Battle Cry: the breath drawn in (hunched over the fists, the weapon low, the knees bent), then the cry bursts out at
-- the hit (0.3): the weapon thrust at the sky, the left fist flung back, the chest thrown open and the body up on wide
-- feet, held with a shudder of fury while the rings of the cry roll out.
local CRY_DRAW: Pose = merge(crouch(0.45), {
	root = { -8, 0, 0, -0.4 },
	rShoulder = { 20, 0, 22 },
	rElbow = { 85, 0, 0 },
	lShoulder = { 10, 0, -25 },
	lElbow = { 95, 0, 0 },
	waist = { -24, 0, 0 },
})
local CRY_ROAR: Pose = merge(braced(0.2), {
	root = { 10, 0, 0, 0.1 },
	rShoulder = { 165, 0, 14 },
	rElbow = { 8, 0, 0 },
	rWrist = { -10, 0, 0 },
	lShoulder = { 40, 0, -70 },
	lElbow = { 95, 0, 0 },
	waist = { 26, 0, 0 },
})
motions.battleCry = {
	keys = {
		k(0.14, CRY_DRAW, "out"),
		k(0.22, merge(CRY_DRAW, { waist = { -28, 0, 0 }, root = { -10, 0, 0, -0.45 } }), "inOut"),
		k(0.3, CRY_ROAR, "back"),
		k(
			0.45,
			merge(CRY_ROAR, {
				rShoulder = { 172, 0, 12 },
				lShoulder = { 46, 0, -76 },
				waist = { 30, 3, 0 },
				root = { 12, 0, 0, 0.16 },
			}),
			"inOut"
		),
		k(
			0.6,
			merge(CRY_ROAR, { rShoulder = { 170, 0, 14 }, waist = { 25, -3, 0 }, root = { 9, 0, 0, 0.1 } }),
			"inOut"
		),
		k(
			0.75,
			merge(CRY_ROAR, { rShoulder = { 172, 0, 14 }, waist = { 22, 0, 0 }, root = { 7, 0, 0, 0.05 } }),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.3,
	lock = true,
}

-- Charge: a lean into a sprint, the legs and arms pumping in long strides while the server dashes the body (0.15), the
-- shoulder dropped behind the shield arm and a slam at the server's damage (event + 0.15 = 0.30), the body jolted back
-- by the impact. S114: the hit stays 0.15 (the event).
local function stride(right: boolean, lean: number): Pose
	local s = if right then 1 else -1
	return {
		root = { -lean, 0, 0, -0.32 },
		waist = { -12, -8 * s, 0 },
		rHip = { if right then 50 else -26, 0, 2 },
		lHip = { if right then -26 else 50, 0, -2 },
		rKnee = { if right then 58 else 28 },
		lKnee = { if right then 28 else 58 },
		rShoulder = { if right then -38 else 48, 0, 10 },
		rElbow = { if right then 40 else 80, 0, 0 },
		lShoulder = { if right then 48 else -38, 0, -10 },
		lElbow = { if right then 80 else 40, 0, 0 },
	}
end
local CHARGE_BASH: Pose = {
	root = { -20, -30, 0, -0.3 },
	waist = { -8, -28, 0 },
	lShoulder = { 72, 35, -40 },
	lElbow = { 105, 0, 0 },
	rShoulder = { -30, 0, 25 },
	rElbow = { 40, 0, 0 },
	rHip = { -12, 0, 4 },
	lHip = { 40, 0, -4 },
	rKnee = { 30 },
	lKnee = { 50 },
}
motions.charge = {
	keys = {
		k(0.08, CHARGE_RUN, "out"),
		k(0.16, stride(false, 24), "linear"),
		k(
			0.24,
			merge(stride(true, 26), { waist = { -14, -16, 0 }, lShoulder = { 62, 22, -28 }, lElbow = { 100, 0, 0 } }),
			"linear"
		),
		k(0.3, CHARGE_BASH, "in"),
		k(
			0.38,
			merge(CHARGE_BASH, {
				root = { -9, -20, 0, -0.2 },
				waist = { 2, -18, 0 },
				lShoulder = { 58, 26, -30 },
				lElbow = { 92, 0, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(CHARGE_BASH, {
				root = { -6, -10, 0, -0.15 },
				waist = { -4, -10, 0 },
				lShoulder = { 45, 14, -20 },
				lElbow = { 80, 0, 0 },
				rShoulder = { 0, 0, 20 },
				rElbow = { 35, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.15,
}

-- Blade Whirl: wound up to the right in a low stance with the blade drawn back, then turns of the whole body leaning
-- into the spin with the blade held out at arm's length. S114: the blade (right arm out to the right) passes the front
-- (turn 90°) at every server wave (0.18 / 0.38 / 0.58, `interval` 0.2), one turn per wave, easing out to a stop at a
-- whole number of turns minus 20° in a deeper finishing crouch. Variants: 4 waves (10B, the 4th at 0.78), walking (5A
-- castMove: arms and turns only, the default animation walks the legs), two-handed (slash2h: both hands on the hilt,
-- the arms out to the right).
local WHIRL_STEP = 0.2 -- seconds between two waves (Data/Skills/Warrior bladeWhirl interval)
local WHIRL_ARMS: { [string]: { [string]: Pose } } = {
	one = {
		wind = { rShoulder = { 20, -40, 80 }, rElbow = { 30, 0, 0 }, lShoulder = { 60, -50, 0 }, lElbow = { 85, 0, 0 } },
		spin = { rShoulder = { 6, 0, 88 }, rElbow = { 4, 0, 0 }, lShoulder = { 18, 0, -62 }, lElbow = { 30, 0, 0 } },
		finish = { rShoulder = { 24, 0, 74 }, rElbow = { 12, 0, 0 }, lShoulder = { 30, 0, -48 }, lElbow = { 45, 0, 0 } },
	},
	two = {
		wind = {
			rShoulder = { 70, -80, 10 },
			rElbow = { 30, 0, 0 },
			lShoulder = { 75, -60, 10 },
			lElbow = { 55, 0, 0 },
		},
		spin = { rShoulder = { 72, -72, 0 }, rElbow = { 8, 0, 0 }, lShoulder = { 76, -55, 0 }, lElbow = { 40, 0, 0 } },
		finish = {
			rShoulder = { 60, -60, 0 },
			rElbow = { 14, 0, 0 },
			lShoulder = { 64, -50, 0 },
			lElbow = { 45, 0, 0 },
		},
	},
}
local function whirl(waves: number, legs: boolean, twoHands: boolean): { Key }
	local arms = WHIRL_ARMS[if twoHands then "two" else "one"]
	local function at(yaw: number, phase: string): Pose
		local wound, finish = phase == "wind", phase == "finish"
		local pose = merge(arms[phase], {
			rWrist = { 0, 0, 0 },
			waist = if wound then { -6, -32, 0 } elseif finish then { -12, -10, 0 } else { -10, -22, 0 },
			root = { if wound then 2 else -6, yaw, 0, if legs then (if finish then -0.55 else -0.45) else 0 },
		})
		return if legs then merge(crouch(if finish then 0.6 else 0.5), pose) else pose
	end
	local keys = { k(0.1, at(-35, "wind"), "out") }
	for wave = 1, waves do
		table.insert(
			keys,
			k(0.18 + (wave - 1) * WHIRL_STEP, at(90 + 360 * (wave - 1), "spin"), if wave == 1 then "in" else "linear")
		)
	end
	local last = 0.18 + (waves - 1) * WHIRL_STEP
	table.insert(keys, k(last + 0.12, at(360 * waves - 20, "finish"), "out"))
	return keys
end
motions.bladeWhirl = {
	keys = whirl(3, true, false),
	recover = 0.25,
	hit = 0.18,
	lock = true,
	trail = { from = 0.1, to = 0.7 },
	variants = {
		variant({ hits = 4, move = true, keys = whirl(4, false, false), trail = { from = 0.1, to = 0.9 } }),
		variant({ hits = 4, keys = whirl(4, true, false), trail = { from = 0.1, to = 0.9 } }),
		variant({ move = true, keys = whirl(3, false, false) }),
		variant({ weapon = "slash2h", keys = whirl(3, true, true) }),
	},
}

-- Cleave: a wide two-handed sweep from left to right (the Berserker's two-handed weapon is the base): the weapon drawn
-- far back past the left shoulder with the waist wound left and the weight on the left leg, then swept flat across with
-- a step of the right foot; the blade crosses the middle of the cone exactly at the hit (0.27), runs on far to the right
-- with the hips following and settles.
local CLEAVE_LOAD: Pose = {
	root = { 2, 18, 0, -0.32 },
	rHip = { 10, 0, 8 },
	lHip = { -12, 0, -8 },
	rKnee = { 15 },
	lKnee = { 42 },
	rShoulder = { 90, 62, 0 },
	rElbow = { 40, 0, 0 },
	lShoulder = { 84, 72, 0 },
	lElbow = { 65, 0, 0 },
	waist = { 6, 46, 0 },
}
motions.cleave = {
	keys = {
		k(
			0.12,
			merge(CLEAVE_LOAD, {
				root = { 0, 12, 0, -0.25 },
				rShoulder = { 88, 55, 0 },
				lShoulder = { 82, 64, 0 },
				waist = { 4, 36, 0 },
			}),
			"out"
		),
		k(0.2, CLEAVE_LOAD, "inOut"),
		k(
			0.27,
			merge(lunge(0.6), {
				root = { -8, 0, 0, -0.42 },
				rShoulder = { 86, -4, 0 },
				rElbow = { 6, 0, 0 },
				lShoulder = { 82, 6, 0 },
				lElbow = { 20, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"in"
		),
		k(
			0.36,
			merge(lunge(0.75), {
				root = { -8, -18, 0, -0.5 },
				rShoulder = { 78, -96, 0 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 72, -60, 0 },
				lElbow = { 30, 0, 0 },
				waist = { -8, -46, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(lunge(0.6), {
				root = { -4, -12, 0, -0.38 },
				rShoulder = { 58, -80, 10 },
				rElbow = { 14, 0, 0 },
				lShoulder = { 56, -55, 0 },
				lElbow = { 34, 0, 0 },
				waist = { -6, -36, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.27,
	trail = { from = 0.18, to = 0.36 },
}

-- Taunt: a breath in (the shoulders drawn back, the knees soft), then the arms thrown wide with the chest out at the hit
-- (0.2), a challenge; then both fists pounded on the chest twice with the body leaning in ("come on") while the red
-- rings sweep in to the Warrior.
local TAUNT_WIDE: Pose = merge(braced(0.25), {
	root = { 6, 0, 0, -0.1 },
	rShoulder = { 30, 0, 105 },
	rElbow = { 15, 0, 0 },
	lShoulder = { 30, 0, -105 },
	lElbow = { 15, 0, 0 },
	waist = { 20, 0, 0 },
})
local TAUNT_THUMP: Pose = merge(braced(0.35), {
	root = { -4, 0, 0, -0.22 },
	rShoulder = { 55, 40, 15 },
	rElbow = { 120, 0, 0 },
	lShoulder = { 55, -40, -15 },
	lElbow = { 120, 0, 0 },
	waist = { -10, 0, 0 },
})
motions.taunt = {
	keys = {
		k(
			0.1,
			merge(crouch(0.25), {
				root = { -4, 0, 0, -0.22 },
				rShoulder = { 15, 0, 35 },
				rElbow = { 75, 0, 0 },
				lShoulder = { 15, 0, -35 },
				lElbow = { 75, 0, 0 },
				waist = { -10, 0, 0 },
			}),
			"out"
		),
		k(0.2, TAUNT_WIDE, "back"),
		k(0.3, TAUNT_THUMP, "in"),
		k(
			0.38,
			merge(TAUNT_WIDE, {
				rShoulder = { 40, 0, 80 },
				rElbow = { 45, 0, 0 },
				lShoulder = { 40, 0, -80 },
				lElbow = { 45, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"out"
		),
		k(0.47, TAUNT_THUMP, "in"),
		k(0.55, merge(TAUNT_THUMP, { waist = { 4, 0, 0 }, root = { 2, 0, 0, -0.18 } }), "snap"),
	},
	recover = 0.3,
	hit = 0.2,
	lock = true,
}

-- Earthquake: a deep crouch with the arms swung down behind, a jump with the weapon raised behind the head and the back
-- arched (lift 2.4), a hang at the top, then the fall into a two-handed blow into the ground on bent knees (hit and land
-- 0.48), the body jolted by the impact.
motions.earthquake = {
	keys = {
		k(
			0.14,
			merge(crouch(1.1), {
				root = { -10, 0, 0, -1 },
				rShoulder = { -45, 0, 15 },
				rElbow = { 20, 0, 0 },
				lShoulder = { -45, 0, -15 },
				lElbow = { 20, 0, 0 },
				waist = { -20, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(air(2.4), {
				root = { 10, 0, 0, 2.4 },
				rShoulder = { 175, 0, 10 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 165, 0, 24 },
				lElbow = { 75, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"out"
		),
		k(
			0.38,
			merge(air(2.2), {
				root = { 12, 0, 0, 2.2 },
				rShoulder = { 178, 0, 10 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 170, 0, 24 },
				lElbow = { 100, 0, 0 },
				waist = { 22, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.48,
			merge(crouch(1.2), {
				root = { -14, 0, 0, -1.1 },
				rShoulder = { 18, 0, -4 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 20, 0, 12 },
				lElbow = { 8, 0, 0 },
				waist = { -32, 0, 0 },
			}),
			"in"
		),
		k(
			0.54,
			merge(crouch(1), {
				root = { -10, 0, 0, -0.88 },
				rShoulder = { 28, 0, -4 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 30, 0, 12 },
				lElbow = { 14, 0, 0 },
				waist = { -26, 0, 0 },
			}),
			"snap"
		),
		k(0.62, merge(crouch(0.9), SLAMMED, { waist = { -24, 0, 0 }, root = { -10, 0, 0, -0.8 } }), "inOut"),
	},
	recover = 0.35,
	hit = 0.48,
	land = 0.48,
	lock = true,
	trail = { from = 0.36, to = 0.5 },
}

-- Bloodlust: hunched over clenched fists, the rage building in a trembling crouch, then the body erupts upright at the
-- hit (0.4) into a roaring flex: the upper arms out with the fists up, the chest thrown open, the feet set wide; held
-- shaking while the aura flares.
local FLEX: Pose = merge(braced(0.3), {
	root = { 8, 0, 0, 0 },
	rShoulder = { 88, -80, 0 },
	rElbow = { 110, 0, 0 },
	lShoulder = { 88, 80, 0 },
	lElbow = { 110, 0, 0 },
	waist = { 24, 0, 0 },
})
motions.bloodlust = {
	keys = {
		k(0.14, HUNCH, "out"),
		k(
			0.27,
			merge(HUNCH, crouch(0.55), {
				root = { -6, 0, 0, -0.5 },
				rShoulder = { 48, 0, 14 },
				rElbow = { 125, 0, 0 },
				lShoulder = { 48, 0, -14 },
				lElbow = { 125, 0, 0 },
				waist = { -30, 3, 0 },
			}),
			"inOut"
		),
		k(
			0.34,
			merge(HUNCH, crouch(0.55), {
				root = { -5, 0, 0, -0.5 },
				rShoulder = { 46, 0, 12 },
				rElbow = { 125, 0, 0 },
				lShoulder = { 46, 0, -12 },
				lElbow = { 125, 0, 0 },
				waist = { -28, -3, 0 },
			}),
			"linear"
		),
		k(0.4, FLEX, "back"),
		k(
			0.55,
			merge(FLEX, {
				root = { 10, 0, 0, 0.05 },
				rElbow = { 120, 0, 0 },
				lElbow = { 120, 0, 0 },
				waist = { 28, 2, 0 },
			}),
			"inOut"
		),
		k(0.7, merge(FLEX, { rShoulder = { 80, -75, 0 }, lShoulder = { 80, 75, 0 }, waist = { 22, -2, 0 } }), "inOut"),
	},
	recover = 0.3,
	hit = 0.4,
	lock = true,
}

-- Crushing Blow: the weapon heaved up behind the head on bent knees, a hop forward with the back arched like a bow,
-- then the smash: both feet land in a deep squat as the weapon crashes down at the hit (0.4), jolting the body.
motions.crushingBlow = {
	keys = {
		k(
			0.12,
			merge(crouch(0.6), {
				root = { -4, 0, 0, -0.55 },
				rShoulder = { 150, 0, 20 },
				rElbow = { 90, 0, 0 },
				lShoulder = { 140, 0, 30 },
				lElbow = { 90, 0, 0 },
				waist = { 4, 0, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(air(0.8, 0.5), {
				root = { 10, 0, 0, 0.8 },
				rShoulder = { 178, 0, 12 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 170, 0, 26 },
				lElbow = { 110, 0, 0 },
				waist = { 22, 0, 0 },
			}),
			"out"
		),
		k(
			0.4,
			merge(crouch(1.1), {
				root = { -16, 0, 0, -1 },
				rShoulder = { 26, 0, -6 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 28, 0, 14 },
				lElbow = { 8, 0, 0 },
				waist = { -34, 0, 0 },
			}),
			"in"
		),
		k(
			0.47,
			merge(crouch(1), {
				root = { -12, 0, 0, -0.9 },
				rShoulder = { 40, 0, -6 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 42, 0, 14 },
				lElbow = { 16, 0, 0 },
				waist = { -28, 0, 0 },
			}),
			"snap"
		),
		k(0.6, merge(crouch(0.8), SLAMMED, { root = { -8, 0, 0, -0.72 }, waist = { -22, 0, 0 } }), "inOut"),
	},
	recover = 0.35,
	hit = 0.4,
	trail = { from = 0.28, to = 0.42 },
}

-- Last Bastion: the shield heaved up high on rising legs, then slammed down into a deep, wide, braced guard at the hit
-- (0.18) as the dome flares: the shield forward, the weapon drawn back; the stance settles and holds.
local BASTION: Pose = merge(braced(1), {
	root = { -6, 8, 0, -0.62 },
	lShoulder = { 90, 12, -22 },
	lElbow = { 70, 0, 0 },
	rShoulder = { 18, 0, 38 },
	rElbow = { 80, 0, 0 },
	waist = { -14, 12, 0 },
})
motions.lastBastion = {
	keys = {
		k(
			0.08,
			merge(STAND, {
				root = { 5, 0, 0, 0.15 },
				lShoulder = { 125, 10, -20 },
				lElbow = { 45, 0, 0 },
				rShoulder = { 50, 0, 30 },
				rElbow = { 70, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"out"
		),
		k(0.18, BASTION, "in"),
		k(0.26, merge(BASTION, { root = { -8, 8, 0, -0.7 }, waist = { -16, 12, 0 } }), "snap"),
		k(0.5, merge(BASTION, { root = { -5, 8, 0, -0.6 }, waist = { -12, 12, 0 } }), "inOut"),
		k(0.8, merge(GUARD, { waist = { -10, 10, 0 } }), "inOut"),
	},
	recover = 0.3,
	hit = 0.18,
}

-- Duel (Warrior tree A, Champion): the weapon drawn back over the shoulder, then thrust out at arm's length at the enemy
-- (the challenge, hit 0.22) with the free hand pulled back; a short hold, then the guard comes up.
local DUEL_POINT: Pose = merge(STAND, {
	root = { -3, 10, 0, -0.1 },
	rShoulder = { 92, 0, 6 },
	rElbow = { 6, 0, 0 },
	lShoulder = { 20, 0, -40 },
	lElbow = { 70, 0, 0 },
	waist = { -6, 14, 0 },
})
motions.duel = {
	keys = {
		k(
			0.1,
			merge(STAND, {
				root = { 2, -6, 0, 0 },
				rShoulder = { 130, 0, 30 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 40, 0, -20 },
				lElbow = { 60, 0, 0 },
				waist = { 6, -10, 0 },
			}),
			"out"
		),
		k(0.22, DUEL_POINT, "snap"),
		k(0.5, merge(DUEL_POINT, { rShoulder = { 88, 0, 6 }, waist = { -4, 12, 0 } }), "inOut"),
		k(0.75, GUARD, "inOut"),
	},
	recover = 0.3,
	hit = 0.22,
}

-- S74 (ROZWOJ 14.2): the six path skills.
-- Intercept: a quick crouch behind the shield, then a leaping dive to the ally (airborne with the shield forward at the
-- hit, 0.15, when the server moves the body), a heavy landing on bent knees and the guard taken over the ally.
motions.intercept = {
	keys = {
		k(
			0.07,
			merge(crouch(0.55), {
				root = { -12, 0, 0, -0.5 },
				lShoulder = { 60, 20, -20 },
				lElbow = { 95, 0, 0 },
				rShoulder = { 10, 0, 30 },
				rElbow = { 60, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"out"
		),
		k(
			0.15,
			merge(air(1, 0.8), {
				root = { -18, 0, 0, 1 },
				lShoulder = { 96, 10, -14 },
				lElbow = { 35, 0, 0 },
				rShoulder = { -25, 0, 30 },
				rElbow = { 40, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"out"
		),
		k(0.27, merge(GUARD, crouch(0.9), { root = { -8, 6, 0, -0.8 }, waist = { -14, 10, 0 } }), "in"),
		k(0.36, merge(GUARD, { root = { -4, 4, 0, -0.5 } }), "back"),
		k(0.7, GUARD, "inOut"),
	},
	recover = 0.3,
	hit = 0.15,
}

-- Shield Wall: the guard, the shield heaved high on rising legs, then its edge driven down into the ground in front in
-- a deep, wide crouch at the hit (0.46), the body leaning into it as the wall of light rises; held braced.
local WALL_DOWN: Pose = merge(braced(1.2), {
	root = { -12, 6, 0, -0.82 },
	lShoulder = { 38, 10, -12 },
	lElbow = { 8, 0, 0 },
	rShoulder = { 28, 0, 36 },
	rElbow = { 72, 0, 0 },
	waist = { -30, 10, 0 },
})
motions.shieldWall = {
	keys = {
		k(0.16, GUARD, "out"),
		k(
			0.34,
			merge(crouch(0.3), {
				root = { 6, 0, 0, -0.15 },
				lShoulder = { 140, 10, -18 },
				lElbow = { 40, 0, 0 },
				rShoulder = { 35, 0, 30 },
				rElbow = { 70, 0, 0 },
				waist = { 12, 10, 0 },
			}),
			"out"
		),
		k(0.46, WALL_DOWN, "in"),
		k(0.54, merge(WALL_DOWN, { root = { -14, 6, 0, -0.9 }, waist = { -33, 10, 0 } }), "snap"),
		k(0.9, merge(WALL_DOWN, { root = { -10, 6, 0, -0.78 }, waist = { -26, 10, 0 } }), "inOut"),
	},
	recover = 0.35,
	hit = 0.46,
	lock = true,
}

-- Rend: the weapon heaved over the right shoulder in both hands (the waist wound away, the weight back), a diagonal cut
-- down to the left with a lunge at the hit (0.32), then torn back up across to the right (the second streak of the
-- cross) with the body twisting after it.
local REND_LOAD: Pose = merge(loadBack(1), {
	root = { 5, -12, 0, -0.35 },
	rShoulder = { 170, -5, 30 },
	rElbow = { 100, 0, 0 },
	lShoulder = { 158, 0, 42 },
	lElbow = { 95, 0, 0 },
	waist = { 14, -34, 0 },
})
motions.rend = {
	keys = {
		k(
			0.12,
			merge(REND_LOAD, {
				root = { 3, -8, 0, -0.25 },
				rShoulder = { 150, -5, 32 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 140, 0, 42 },
				lElbow = { 80, 0, 0 },
				waist = { 10, -26, 0 },
			}),
			"out"
		),
		k(0.24, REND_LOAD, "inOut"),
		k(
			0.32,
			merge(lunge(1), {
				root = { -12, 10, 0, -0.55 },
				rShoulder = { 72, 20, -20 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 64, 10, 2 },
				lElbow = { 20, 0, 0 },
				waist = { -20, 22, 0 },
			}),
			"in"
		),
		k(
			0.37,
			merge(lunge(1.1), {
				root = { -14, 14, 0, -0.6 },
				rShoulder = { 36, 28, -34 },
				rElbow = { 6, 0, 0 },
				lShoulder = { 32, 18, -6 },
				lElbow = { 18, 0, 0 },
				waist = { -24, 28, 0 },
			}),
			"out"
		),
		k(
			0.46,
			merge(lunge(0.9), {
				root = { -8, -8, 0, -0.5 },
				rShoulder = { 100, -62, 20 },
				rElbow = { 18, 0, 0 },
				lShoulder = { 92, -52, 22 },
				lElbow = { 40, 0, 0 },
				waist = { -10, -28, 0 },
			}),
			"in"
		),
		k(
			0.58,
			merge(lunge(0.7), {
				root = { -5, -4, 0, -0.4 },
				rShoulder = { 72, -46, 20 },
				rElbow = { 22, 0, 0 },
				lShoulder = { 66, -45, 20 },
				lElbow = { 40, 0, 0 },
				waist = { -8, -18, 0 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.32,
	trail = { from = 0.18, to = 0.47 },
}

-- Carnage: the vortex drawn in: hunched over the weapon held across the body and sinking lower, then the dark pulse at
-- the hit (0.4): the weapon thrust up over the head in both hands, the feet wide, the back arched, roaring at the sky.
local CARNAGE_UP: Pose = merge(braced(0.35), {
	root = { 10, 0, 0, -0.05 },
	rShoulder = { 166, 0, 24 },
	rElbow = { 14, 0, 0 },
	lShoulder = { 166, 0, -24 },
	lElbow = { 14, 0, 0 },
	waist = { 26, 0, 0 },
})
motions.carnage = {
	keys = {
		k(
			0.14,
			merge(HUNCH, {
				rShoulder = { 35, 35, 0 },
				rElbow = { 90, 0, 0 },
				lShoulder = { 35, -35, 0 },
				lElbow = { 90, 0, 0 },
				waist = { -26, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(crouch(0.65), {
				root = { -8, 0, 0, -0.6 },
				rShoulder = { 30, 38, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 30, -38, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -32, 0, 0 },
			}),
			"inOut"
		),
		k(0.4, CARNAGE_UP, "back"),
		k(
			0.58,
			merge(CARNAGE_UP, {
				root = { 12, 0, 0, 0 },
				rShoulder = { 174, 0, 20 },
				lShoulder = { 174, 0, -20 },
				waist = { 30, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.75,
			merge(CARNAGE_UP, {
				root = { 6, 0, 0, -0.1 },
				rElbow = { 24, 0, 0 },
				lElbow = { 24, 0, 0 },
				waist = { 22, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.4,
	lock = true,
}

-- War Banner: the banner hoisted high in both hands with the body stretched up on the toes, then driven down into the
-- ground in front as the Warrior drops to one knee at the hit (0.4); held kneeling, looking up at it.
motions.warBanner = {
	keys = {
		k(
			0.16,
			merge(STAND, {
				root = { 6, 0, 0, 0.2 },
				rShoulder = { 172, 0, 10 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 150, 0, 22 },
				lElbow = { 40, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 8, 0, 0, 0.28 },
				rShoulder = { 176, 0, 8 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 160, 0, 20 },
				lElbow = { 30, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.4,
			merge(KNEEL, {
				root = { -8, 0, 0, -1.3 },
				rShoulder = { 62, 10, 6 },
				rElbow = { 22, 0, 0 },
				lShoulder = { 70, -10, 28 },
				lElbow = { 34, 0, 0 },
				waist = { -22, 0, 0 },
			}),
			"in"
		),
		k(
			0.48,
			merge(KNEEL, {
				root = { -10, 0, 0, -1.38 },
				rShoulder = { 58, 10, 6 },
				rElbow = { 18, 0, 0 },
				lShoulder = { 66, -10, 28 },
				lElbow = { 30, 0, 0 },
				waist = { -26, 0, 0 },
			}),
			"snap"
		),
		k(
			0.7,
			merge(KNEEL, {
				root = { -4, 0, 0, -1.28 },
				rShoulder = { 75, 10, 6 },
				rElbow = { 30, 0, 0 },
				lShoulder = { 80, -10, 26 },
				lElbow = { 40, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.4,
	lock = true,
}

-- Order to Advance: the war cry with the weapon raised (the call), the weapon drawn back over the shoulder with the
-- weight on the back leg, then levelled straight at the enemy in a long lunge at the hit (0.54) with the off arm swept
-- back ("forward!"), held pointing while the surge runs out.
motions.advanceOrder = {
	keys = {
		k(0.2, ROAR, "out"),
		k(
			0.38,
			merge(loadBack(1), {
				root = { 4, -10, 0, -0.32 },
				rShoulder = { 150, -20, 42 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 88, 12, -10 },
				lElbow = { 12, 0, 0 },
				waist = { 8, -26, 0 },
			}),
			"inOut"
		),
		k(
			0.54,
			merge(lunge(1.05), {
				root = { -12, 8, 0, -0.55 },
				rShoulder = { 94, 0, 2 },
				rElbow = { 2, 0, 0 },
				rWrist = { -15, 0, 0 },
				lShoulder = { 12, 0, -55 },
				lElbow = { 22, 0, 0 },
				waist = { -12, 16, 0 },
			}),
			"in"
		),
		k(
			0.62,
			merge(lunge(1.1), {
				root = { -14, 10, 0, -0.6 },
				rShoulder = { 98, 0, 2 },
				rElbow = { 0, 0, 0 },
				rWrist = { -18, 0, 0 },
				lShoulder = { 6, 0, -62 },
				lElbow = { 18, 0, 0 },
				waist = { -14, 18, 0 },
			}),
			"snap"
		),
		k(
			0.8,
			merge(lunge(0.9), {
				root = { -8, 6, 0, -0.45 },
				rShoulder = { 92, 0, 4 },
				rElbow = { 6, 0, 0 },
				rWrist = { -12, 0, 0 },
				lShoulder = { 14, 0, -50 },
				lElbow = { 26, 0, 0 },
				waist = { -8, 12, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.54,
	lock = true,
}

-- Titan's Wrath: three leaping blows, each landing with a wave (the server's waves 0.45 s apart): a crouch with the arms
-- swung back, a leap with the weapon raised behind the head and the back arched, a slam on bent knees turned to a new
-- side, the body jolted by every landing.
local function leap(base: number, yaw: number): { Key }
	return {
		k(
			base + 0.07,
			merge(crouch(0.9), {
				root = { -8, yaw, 0, -0.8 },
				rShoulder = { -40, 0, 14 },
				rElbow = { 20, 0, 0 },
				lShoulder = { -40, 0, -14 },
				lElbow = { 20, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"out"
		),
		k(
			base + 0.2,
			merge(air(2), {
				root = { 10, yaw, 0, 2 },
				rShoulder = { 176, 0, 10 },
				rElbow = { 95, 0, 0 },
				lShoulder = { 168, 0, 24 },
				lElbow = { 95, 0, 0 },
				waist = { 20, 0, 0 },
			}),
			"out"
		),
		k(
			base + 0.3,
			merge(crouch(1.05), {
				root = { -12, yaw, 0, -0.95 },
				rShoulder = { 22, 0, -6 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 24, 0, 14 },
				lElbow = { 8, 0, 0 },
				waist = { -30, 0, 0 },
			}),
			"in"
		),
		k(
			base + 0.36,
			merge(crouch(0.95), {
				root = { -9, yaw, 0, -0.82 },
				rShoulder = { 34, 0, -6 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 36, 0, 14 },
				lElbow = { 14, 0, 0 },
				waist = { -24, 0, 0 },
			}),
			"snap"
		),
	}
end
-- S114: 4 waves (10B) leap a fourth time straight ahead, landing at 1.65 (hit + 3 x interval).
local function leaps(yaws: { number }): { Key }
	local keys = {}
	for i, yaw in yaws do
		for _, key in leap((i - 1) * 0.45, yaw) do
			table.insert(keys, key)
		end
	end
	local last = (#yaws - 1) * 0.45 + 0.3
	table.insert(
		keys,
		k(last + 0.25, merge(crouch(0.8), SLAMMED, { root = { -6, 0, 0, -0.72 }, waist = { -20, 0, 0 } }), "inOut")
	)
	return keys
end
motions.titansWrath = {
	keys = leaps({ 0, 35, -35 }),
	recover = 0.35,
	hit = 0.3,
	land = 0.3,
	lock = true,
	trail = { from = 0.2, to = 1.2 },
	variants = { variant({ hits = 4, keys = leaps({ 0, 35, -35, 0 }), trail = { from = 0.2, to = 1.65 } }) },
}

-- S143 (DESIGN-18 §6.2): the Warrior pools' new skills, each with a motion of its own.
-- Shield Sweep: the shield drawn across the body to the right with the waist wound and the weight on the right leg,
-- then swept out flat to the left with a step of the left foot: the shield's face crosses the middle of the cone at the
-- hit (0.24) and runs on far to the left (the arc of light runs from right to left).
motions.shieldSweep = {
	keys = {
		k(0.14, {
			root = { 0, -14, 0, -0.4 },
			rHip = { 16, 0, 8 },
			lHip = { 6, 0, -8 },
			rKnee = { 45 },
			lKnee = { 22 },
			lShoulder = { 82, -58, 10 },
			lElbow = { 62, 0, 0 },
			rShoulder = { 18, 0, 36 },
			rElbow = { 75, 0, 0 },
			waist = { -6, -36, 0 },
		}, "out"),
		k(
			0.24,
			merge(lungeLeft(0.65), {
				root = { -8, 0, 0, -0.42 },
				lShoulder = { 90, 0, -10 },
				lElbow = { 18, 0, 0 },
				rShoulder = { 16, 0, 34 },
				rElbow = { 72, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"in"
		),
		k(
			0.33,
			merge(lungeLeft(0.75), {
				root = { -8, 16, 0, -0.48 },
				lShoulder = { 84, 72, -16 },
				lElbow = { 12, 0, 0 },
				rShoulder = { 24, 25, 25 },
				rElbow = { 80, 0, 0 },
				waist = { -6, 40, 0 },
			}),
			"snap"
		),
		k(
			0.46,
			merge(lungeLeft(0.6), {
				root = { -4, 10, 0, -0.38 },
				lShoulder = { 80, 54, -20 },
				lElbow = { 30, 0, 0 },
				rShoulder = { 20, 10, 30 },
				rElbow = { 75, 0, 0 },
				waist = { -4, 28, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.24,
}
-- Shield Bash: the shield pulled in to the chest with the left shoulder wound back and the weight on the back leg, then
-- driven straight into the target's face from the legs: a long step of the left foot, the hips and shoulders turning in
-- behind the shield at the hit (0.22), a jolt back from the impact and the guard again.
local BASH_OUT: Pose = merge(lungeLeft(1), {
	root = { -14, -12, 0, -0.55 },
	lShoulder = { 98, 0, -6 },
	lElbow = { 6, 0, 0 },
	rShoulder = { -15, 0, 30 },
	rElbow = { 55, 0, 0 },
	waist = { -14, -20, 0 },
})
motions.shieldBash = {
	keys = {
		k(
			0.12,
			merge(crouch(0.5), {
				root = { -2, 12, 0, -0.45 },
				rKnee = { 50 },
				lShoulder = { 58, 30, -25 },
				lElbow = { 100, 0, 0 },
				rShoulder = { 22, 0, 35 },
				rElbow = { 70, 0, 0 },
				waist = { -6, 24, 0 },
			}),
			"out"
		),
		k(0.22, BASH_OUT, "in"),
		k(
			0.3,
			merge(BASH_OUT, {
				root = { -8, -8, 0, -0.48 },
				lShoulder = { 90, 4, -8 },
				lElbow = { 22, 0, 0 },
				waist = { -10, -14, 0 },
			}),
			"back"
		),
		k(0.46, merge(GUARD, { waist = { -8, 4, 0 } }), "inOut"),
	},
	recover = 0.3,
	hit = 0.22,
}
-- Vindicate: the sword raised straight at the sky over the braced shield with the body rising on the toes, then a steep
-- chop down through the target as the light falls (the blade crosses the shoulder line at the hit, 0.3) with a lunge;
-- the shield stays up in the guard all along.
local SHIELD_UP: Pose = { lShoulder = { 85, 12, -20 }, lElbow = { 72, 0, 0 } }
motions.vindicate = {
	keys = {
		k(
			0.14,
			merge(STAND, SHIELD_UP, {
				root = { 5, -4, 0, 0.08 },
				rShoulder = { 160, 0, 16 },
				rElbow = { 40, 0, 0 },
				rWrist = { -10, 0, 0 },
				waist = { 10, -8, 0 },
			}),
			"out"
		),
		k(
			0.23,
			merge(STAND, SHIELD_UP, {
				root = { 8, -6, 0, 0.18 },
				rShoulder = { 178, 0, 10 },
				rElbow = { 25, 0, 0 },
				rWrist = { -25, 0, 0 },
				waist = { 14, -12, 0 },
			}),
			"inOut"
		),
		k(
			0.3,
			merge(lunge(0.9), SHIELD_UP, {
				root = { -12, 6, 0, -0.55 },
				rShoulder = { 88, 0, -6 },
				rElbow = { 6, 0, 0 },
				rWrist = { 14, 0, 0 },
				waist = { -18, 8, 0 },
			}),
			"in"
		),
		k(
			0.38,
			merge(lunge(1), SHIELD_UP, {
				root = { -15, 8, 0, -0.62 },
				rShoulder = { 30, 0, -20 },
				rElbow = { 4, 0, 0 },
				rWrist = { 24, 0, 0 },
				waist = { -24, 10, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(lunge(0.85), SHIELD_UP, {
				root = { -8, 4, 0, -0.45 },
				rShoulder = { 42, 0, -14 },
				rElbow = { 12, 0, 0 },
				rWrist = { 10, 0, 0 },
				waist = { -14, 6, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.3,
	trail = { from = 0.2, to = 0.4 },
}
-- Brutal Strike: the two-handed weapon heaved up over the LEFT shoulder with the waist wound far to the left and the
-- weight on the right leg, then a crushing diagonal down to the right through the target with a long step of the left
-- foot (the hit, 0.3), the weapon driven on low past the right hip.
local BRUTAL_LOAD: Pose = {
	root = { 4, 16, 0, -0.35 },
	rHip = { -14, 0, 6 },
	lHip = { 10, 0, -6 },
	rKnee = { 45 },
	lKnee = { 18 },
	rShoulder = { 160, 25, -34 },
	rElbow = { 95, 0, 0 },
	lShoulder = { 156, 0, -46 },
	lElbow = { 85, 0, 0 },
	waist = { 10, 36, 0 },
}
motions.brutalStrike = {
	keys = {
		k(
			0.12,
			merge(BRUTAL_LOAD, {
				root = { 2, 10, 0, -0.25 },
				rShoulder = { 140, 20, -30 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 140, 0, -40 },
				lElbow = { 75, 0, 0 },
				waist = { 8, 26, 0 },
			}),
			"out"
		),
		k(0.25, BRUTAL_LOAD, "inOut"),
		k(
			0.3,
			merge(lungeLeft(1), {
				root = { -14, -10, 0, -0.6 },
				rShoulder = { 94, -12, 10 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 88, -28, 20 },
				lElbow = { 20, 0, 0 },
				waist = { -16, -22, 0 },
			}),
			"in"
		),
		k(
			0.38,
			merge(lungeLeft(1.1), {
				root = { -16, -16, 0, -0.68 },
				rShoulder = { 30, -20, 36 },
				rElbow = { 6, 0, 0 },
				lShoulder = { 38, -40, 36 },
				lElbow = { 18, 0, 0 },
				waist = { -22, -34, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(lungeLeft(0.95), {
				root = { -10, -10, 0, -0.5 },
				rShoulder = { 38, -12, 28 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 44, -30, 28 },
				lElbow = { 22, 0, 0 },
				waist = { -16, -26, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.3,
	trail = { from = 0.24, to = 0.4 },
}
-- Sunder: the weapon heaved over the head in both hands, turned to the right and rising on the toes, then a heavy
-- slanting blow down across the target into the ground in front (the hit, 0.32) in a deep lunge that cracks the earth;
-- the weapon jolts on the stone and is wrenched free.
motions.sunder = {
	keys = {
		k(
			0.14,
			merge(loadBack(0.6), {
				root = { 4, -10, 0, -0.15 },
				rShoulder = { 160, -10, 26 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 150, -10, 36 },
				lElbow = { 75, 0, 0 },
				waist = { 12, -24, 0 },
			}),
			"out"
		),
		k(
			0.24,
			merge(STAND, {
				root = { 7, -14, 0, 0.12 },
				rShoulder = { 176, -10, 22 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 168, -10, 32 },
				lElbow = { 100, 0, 0 },
				waist = { 18, -30, 0 },
			}),
			"inOut"
		),
		k(
			0.32,
			merge(lunge(1.25), {
				root = { -18, 14, 0, -0.75 },
				rShoulder = { 34, 10, -14 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 38, 0, 10 },
				lElbow = { 10, 0, 0 },
				waist = { -30, 20, 0 },
			}),
			"in"
		),
		k(
			0.38,
			merge(lunge(1.3), {
				root = { -20, 16, 0, -0.82 },
				rShoulder = { 26, 10, -12 },
				rElbow = { 2, 0, 0 },
				lShoulder = { 30, 0, 10 },
				lElbow = { 8, 0, 0 },
				waist = { -34, 22, 0 },
			}),
			"snap"
		),
		k(
			0.52,
			merge(lunge(1), {
				root = { -10, 8, 0, -0.55 },
				rShoulder = { 48, 0, -8 },
				rElbow = { 14, 0, 0 },
				lShoulder = { 50, 0, 10 },
				lElbow = { 20, 0, 0 },
				waist = { -20, 12, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.32,
	trail = { from = 0.18, to = 0.36 },
}
-- War Stomp: the right knee pulled up high with the fists raised and the body rising on the standing leg, a hang at the
-- top, then the foot stamped down into a wide, deep crouch at the hit (0.3) with the fists driven down and the shock
-- jolting the body; held low while the cracks run out.
local STOMP_LOW: Pose = {
	root = { -10, 0, 0, -0.85 },
	rHip = { 34, 0, 12 },
	lHip = { 30, 0, -12 },
	rKnee = { 66 },
	lKnee = { 62 },
	rShoulder = { 12, 0, 42 },
	rElbow = { 25, 0, 0 },
	lShoulder = { 12, 0, -42 },
	lElbow = { 25, 0, 0 },
	waist = { -24, 0, 0 },
}
motions.warStomp = {
	keys = {
		k(0.16, {
			root = { 4, 0, 0, 0.12 },
			rHip = { 84, 0, 4 },
			lHip = { 4, 0, -4 },
			rKnee = { 95 },
			lKnee = { 12 },
			rShoulder = { 70, 0, 55 },
			rElbow = { 70, 0, 0 },
			lShoulder = { 70, 0, -55 },
			lElbow = { 70, 0, 0 },
			waist = { 10, 0, 0 },
		}, "out"),
		k(0.24, {
			root = { 6, 0, 0, 0.18 },
			rHip = { 92, 0, 4 },
			lHip = { 2, 0, -4 },
			rKnee = { 102 },
			lKnee = { 8 },
			rShoulder = { 88, 0, 52 },
			rElbow = { 80, 0, 0 },
			lShoulder = { 88, 0, -52 },
			lElbow = { 80, 0, 0 },
			waist = { 12, 0, 0 },
		}, "inOut"),
		k(0.3, STOMP_LOW, "in"),
		k(
			0.36,
			merge(STOMP_LOW, {
				root = { -12, 0, 0, -0.95 },
				rShoulder = { 8, 0, 46 },
				lShoulder = { 8, 0, -46 },
				waist = { -28, 0, 0 },
			}),
			"snap"
		),
		k(
			0.6,
			merge(STOMP_LOW, {
				root = { -7, 0, 0, -0.7 },
				rHip = { 28, 0, 12 },
				lHip = { 25, 0, -12 },
				rKnee = { 54 },
				lKnee = { 50 },
				waist = { -16, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.3,
	lock = true,
}
-- Execute: the two-handed weapon raised slowly high behind the head, rising on the toes with the back arched (a hang
-- that marks the doom), then a straight chop down with the whole body in a deep lunge: the blade passes through the
-- target at the hit (0.4) and is driven on towards the ground, then slowly drawn back.
motions.execute = {
	keys = {
		k(
			0.16,
			merge(STAND, {
				root = { 4, 0, 0, 0.05 },
				rShoulder = { 160, 0, 14 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 150, 0, 26 },
				lElbow = { 65, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"out"
		),
		k(
			0.31,
			merge(STAND, {
				root = { 9, 0, 0, 0.25 },
				rShoulder = { 178, 0, 10 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 172, 0, 22 },
				lElbow = { 110, 0, 0 },
				waist = { 24, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.4,
			merge(lunge(1.3), {
				root = { -16, 0, 0, -0.72 },
				rShoulder = { 64, 0, -4 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 66, 0, 12 },
				lElbow = { 8, 0, 0 },
				waist = { -32, 0, 0 },
			}),
			"in"
		),
		k(
			0.47,
			merge(lunge(1.35), {
				root = { -22, 0, 0, -0.88 },
				rShoulder = { 24, 0, -4 },
				rElbow = { 2, 0, 0 },
				lShoulder = { 26, 0, 12 },
				lElbow = { 6, 0, 0 },
				waist = { -40, 0, 0 },
			}),
			"snap"
		),
		k(
			0.62,
			merge(lunge(1.1), {
				root = { -14, 0, 0, -0.62 },
				rShoulder = { 32, 0, -4 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 34, 0, 12 },
				lElbow = { 14, 0, 0 },
				waist = { -28, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.4,
	trail = { from = 0.26, to = 0.42 },
}

-- Hunter -----------------------------------------------------------------------------------------------------

-- S115 (DESIGN-16 §6): every shot is built by one function from a shooting rig, so a crossbow plays the same shot with
-- its own hold (a `weapon = "crossbow"` variant, never a copy of the keys). The bow stands upright in the LEFT hand
-- (lWrist -60 as the basic attack, Data/AttackMotions bow): `nock` = the arrow set on the string at the grip, `aim` =
-- the string half drawn, `full` = drawn deep to the cheek, the elbow high, `loose` = the right hand snapped back past
-- the ear (the arrow leaves: a key exactly at the release), `after` = the string hand flung back and out behind the
-- head while the bow tips forward, `reach` = the right hand at the quiver over the right shoulder (the next arrow). The
-- crossbow (Data/AttackMotions crossbow): `nock` = brought up from the hip, the stock at the cheek, the left hand under
-- the fore-end, the right on the trigger (`aim` / `full`), `loose` = the kick (shoulders back, the bolt up), `reach` =
-- the right hand cranking at the stock. `yaw` = how far the upper body turns side-on. Owner 2026-12-08 ("a real
-- archer"): the feet planted side-on (`planted`), every shot a reach / nock / draw / loose / follow-through, the
-- release on a "snap" key.
export type ShotRig = { nock: Pose, aim: Pose, full: Pose, loose: Pose, after: Pose, reach: Pose, yaw: number }

local BOW: ShotRig = {
	nock = {
		lShoulder = { 60, 30, 0 },
		lElbow = { 20, 0, 0 },
		lWrist = { -60, 0, 0 },
		rShoulder = { 58, 38, 0 },
		rElbow = { 80, 0, 0 },
		rWrist = { -10, 0, 0 },
		waist = { 0, -28, 0 },
	},
	aim = {
		lShoulder = { 90, 28, 0 },
		lElbow = { 0, 0, 0 },
		lWrist = { -60, 0, 0 },
		rShoulder = { 90, -45, 0 },
		rElbow = { 120, 0, 0 },
		rWrist = { 0, 0, 0 },
		waist = { 0, -28, 0 },
	},
	full = {
		lShoulder = { 91, 28, 0 },
		lElbow = { 0, 0, 0 },
		lWrist = { -60, 0, 0 },
		rShoulder = { 95, -56, 0 },
		rElbow = { 146, 0, 0 },
		rWrist = { 0, 0, 0 },
		waist = { 0, -28, 0 },
	},
	loose = {
		lShoulder = { 96, 28, 0 },
		lElbow = { 0, 0, 0 },
		lWrist = { -60, 0, 0 },
		rShoulder = { 90, -80, 0 },
		rElbow = { 150, 0, 0 },
		rWrist = { 12, 0, 0 },
		waist = { 0, -28, 0 },
	},
	after = {
		lShoulder = { 90, 30, 0 },
		lElbow = { 4, 0, 0 },
		lWrist = { -46, 0, 0 },
		rShoulder = { 80, -102, 0 },
		rElbow = { 105, 0, 0 },
		rWrist = { 28, 0, 0 },
		waist = { 0, -28, 0 },
	},
	reach = {
		lShoulder = { 70, 28, 0 },
		lElbow = { 14, 0, 0 },
		lWrist = { -60, 0, 0 },
		rShoulder = { 155, -12, 25 },
		rElbow = { 125, 0, 0 },
		rWrist = { 0, 0, 0 },
		waist = { 0, -24, 0 },
	},
	yaw = -28,
}

local CROSSBOW: ShotRig = {
	nock = {
		rShoulder = { 30, 25, 0 },
		rElbow = { 75, 0, 0 },
		rWrist = { -30, 0, 0 },
		lShoulder = { 38, 12, 0 },
		lElbow = { 35, 0, 0 },
		lWrist = { -60, 0, 0 },
		waist = { -4, -8, 0 },
	},
	aim = {
		rShoulder = { 55, 30, 0 },
		rElbow = { 60, 0, 0 },
		rWrist = { -40, 0, 0 },
		lShoulder = { 60, 12, 0 },
		lElbow = { 10, 0, 0 },
		lWrist = { -60, 0, 0 },
		waist = { 0, -8, 0 },
	},
	full = {
		rShoulder = { 62, 30, 0 },
		rElbow = { 65, 0, 0 },
		rWrist = { -40, 0, 0 },
		lShoulder = { 66, 12, 0 },
		lElbow = { 10, 0, 0 },
		lWrist = { -60, 0, 0 },
		waist = { 0, -8, 0 },
	},
	loose = {
		rShoulder = { 72, 30, 0 },
		rElbow = { 62, 0, 0 },
		rWrist = { -40, 0, 0 },
		lShoulder = { 78, 12, 0 },
		lElbow = { 12, 0, 0 },
		lWrist = { -60, 0, 0 },
		waist = { 10, -8, 0 },
	},
	after = {
		rShoulder = { 66, 30, 0 },
		rElbow = { 65, 0, 0 },
		rWrist = { -40, 0, 0 },
		lShoulder = { 70, 12, 0 },
		lElbow = { 10, 0, 0 },
		lWrist = { -60, 0, 0 },
		waist = { 5, -8, 0 },
	},
	reach = {
		rShoulder = { 35, 10, 0 },
		rElbow = { 95, 0, 0 },
		rWrist = { 0, 0, 0 },
		lShoulder = { 50, 12, 0 },
		lElbow = { 20, 0, 0 },
		lWrist = { -60, 0, 0 },
		waist = { -6, -8, 0 },
	},
	yaw = -8,
}

-- The upper body of a shot: leaning back by `lean` (+ back) and turned `extra` degrees past the rig's side-on yaw.
local function body(rig: ShotRig, lean: number, extra: number?): Pose
	return { waist = { lean, rig.yaw + (extra or 0), 0 } }
end

-- Both arms raised by `deg` (a shot at the sky, a bow lifted to the clouds).
local function lifted(pose: Pose, deg: number): Pose
	local out = table.clone(pose)
	for _, joint in { "lShoulder", "rShoulder" } do
		local v = pose[joint]
		if v then
			out[joint] = { v[1] + deg, v[2], v[3] }
		end
	end
	return out
end

-- The drawing elbow a little tighter (the tremble of a held draw).
local function tremble(pose: Pose, deg: number): Pose
	local v = pose.rElbow or { 0, 0, 0 }
	return merge(pose, { rElbow = { v[1] + deg, v[2], v[3] } })
end

-- The crossbow variant of a shot built by `build` (and of its waves, `hits`).
local function crossbowOf(build: (ShotRig) -> { Key }, hits: number?): Variant
	return variant({ weapon = "crossbow", hits = hits, keys = build(CROSSBOW) })
end

-- The archer's planted feet (owner 2026-12-08): spread a little wider than the hips, the lead (left) leg forward, the
-- knees soft; the whole body turned `turn` degrees right (side-on to the target), sunk `sink` studs and pitched `pitch`
-- (+ back). `body(rig, lean, turn)` turns the chest back by the same angle, so the weapon still aims at the target.
local function planted(turn: number, sink: number, pitch: number?): Pose
	return {
		root = { pitch or 0, -turn, 0, -sink },
		rHip = { -6 + 30 * sink, 0, 10 },
		lHip = { 10 + 30 * sink, 0, -10 },
		rKnee = { 8 + 60 * sink },
		lKnee = { 4 + 60 * sink },
	}
end

-- Aimed Shot: the arrow taken from the quiver while the feet set side-on (0.1), nocked at the bow (0.22), the bow raised
-- over the line (0.32) and drawn down deep to the cheek (0.44); a held moment with the elbow trembling, the release
-- exactly at the server's release (0.58: the string hand snaps back past the ear, the body sinks into the stance), the
-- hand flung back and out while the bow tips forward (0.68), the follow-through held.
local function aimedShotKeys(rig: ShotRig): { Key }
	local turn = 32
	return {
		k(0.1, merge(rig.reach, planted(turn * 0.5, 0.08), body(rig, 2, turn * 0.5)), "out"),
		k(0.22, merge(rig.nock, planted(turn, 0.16), body(rig, 0, turn)), "inOut"),
		k(0.32, merge(lifted(rig.aim, 16), planted(turn, 0.18), body(rig, 6, turn)), "inOut"),
		k(0.44, merge(rig.full, planted(turn, 0.22), body(rig, 0, turn)), "out"),
		k(0.5, merge(tremble(rig.full, 3), planted(turn, 0.22), body(rig, 0, turn)), "inOut"),
		k(0.55, merge(tremble(rig.full, 1), planted(turn, 0.23), body(rig, -1, turn)), "inOut"),
		k(0.58, merge(rig.loose, planted(turn, 0.27, 2), body(rig, 4, turn)), "snap"),
		k(0.68, merge(rig.after, planted(turn, 0.24, 3), body(rig, 6, turn)), "out"),
		k(0.82, merge(lifted(rig.after, -12), planted(turn, 0.16, 1), body(rig, 3, turn)), "inOut"),
	}
end
motions.aimedShot = {
	keys = aimedShotKeys(BOW),
	recover = 0.3,
	release = 0.58,
	lock = true,
	variants = { crossbowOf(aimedShotKeys) },
}

-- Double Shot: snap shots from a low, forward-leaning stance without the full stretch; each arrow leaves at its server
-- shot (release 0.16, then every `interval` 0.15: 0.31, 0.46 with 5A) on a snap of the string hand, the chest a touch
-- further right each time (the twin stars side by side), the right hand at the quiver (a crossbow: the crank) between
-- two shots.
local DOUBLE_STEP = 0.15 -- seconds between two arrows (Data/Skills/Hunter doubleShot interval)
local function doubleShotKeys(shots: number): (ShotRig) -> { Key }
	return function(rig: ShotRig): { Key }
		-- square feet (the chest alone turns side-on): quicker than Aimed Shot's planted side-on stance
		local feet = planted(0, 0.3, -4)
		local keys = {
			k(0.07, merge(rig.aim, feet, body(rig, -8, 4)), "out"),
			k(0.13, merge(rig.full, feet, body(rig, -9, 4)), "in"),
			k(0.16, merge(rig.loose, feet, body(rig, -3, 4)), "snap"),
		}
		local last, turn = 0.16, 4
		for shot = 2, shots do
			last = 0.16 + (shot - 1) * DOUBLE_STEP
			turn = 4 - 4 * (shot - 1)
			table.insert(keys, k(last - 0.09, merge(rig.reach, feet, body(rig, -6, turn + 2)), "out"))
			table.insert(keys, k(last - 0.035, merge(rig.full, feet, body(rig, -9, turn)), "in"))
			table.insert(keys, k(last, merge(rig.loose, feet, body(rig, -3, turn)), "snap"))
		end
		-- (the settle stays clear of 0.46 with two shots: the third arrow's key is the 5A variant's own)
		table.insert(keys, k(last + 0.08, merge(rig.after, feet, body(rig, -1, turn)), "out"))
		table.insert(keys, k(last + 0.2, merge(lifted(rig.after, -16), planted(0, 0.16), body(rig, 0, turn)), "inOut"))
		return keys
	end
end
motions.doubleShot = {
	keys = doubleShotKeys(2)(BOW),
	recover = 0.25,
	release = 0.16,
	variants = {
		crossbowOf(doubleShotKeys(3), 3),
		crossbowOf(doubleShotKeys(2)),
		variant({ hits = 3, keys = doubleShotKeys(3)(BOW) }),
	},
}

-- Disengage: a snap crouch with the arms swung down and back (the kick-off at the event, 0.05; the server moves the body
-- back at once), the spring with the arms thrown over the head (0.13), upside down and tucked tight at the top of the
-- backflip (0.26), opening out with the arms spread (0.4) and the landing (0.5) in a low crouch, the right hand
-- brushing the ground and the bow already up at the enemy; the slide absorbed (0.6).
motions.disengage = {
	keys = {
		k(
			0.05,
			merge(crouch(0.7), {
				root = { -14, 0, 0, -0.63 },
				rShoulder = { -50, 0, 15 },
				rElbow = { 20, 0, 0 },
				lShoulder = { -50, 0, -15 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"snap"
		),
		k(
			0.13,
			merge(air(1.2, 0.2), {
				root = { 60, 0, 0, 1.2 },
				rShoulder = { 165, 0, 20 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 165, 0, -20 },
				lElbow = { 10, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"out"
		),
		k(
			0.26,
			merge(air(2.6, 1.5), {
				root = { 180, 0, 0, 2.6 },
				rShoulder = { 70, 0, 20 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 70, 0, -20 },
				lElbow = { 100, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -20, 0, 0 },
			}),
			"linear"
		),
		k(
			0.4,
			merge(air(1.1, 0.8), {
				root = { 315, 0, 0, 1.1 },
				rShoulder = { 90, 0, 70 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 90, 0, -70 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { 0, 0, 0 },
			}),
			"linear"
		),
		k(
			0.5,
			merge(crouch(1), {
				root = { 354, 0, 0, -0.85 },
				rShoulder = { 30, 0, 40 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 84, 26, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -12, -14, 0 },
			}),
			"out"
		),
		k(
			0.6,
			merge(crouch(0.8), {
				root = { 360, 0, 0, -0.72 },
				rShoulder = { 55, -20, 30 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 88, 26, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -4, -22, 0 },
			}),
			"out"
		),
	},
	recover = 0.25,
	hit = 0.05,
	land = 0.5,
}

-- Arrow Rain: a step back onto the right leg with a handful of arrows from the quiver (0.1), the bow raised high at the
-- sky with the whole body leaning back over the bent back knee (0.22), the release at the event (0.3) with the shoulders
-- jolted further back, the bow held high while the arrows climb (0.44), then lowered.
local SKY_STANCE: Pose = {
	root = { 8, -20, 0, -0.22 },
	rHip = { -14, 0, 10 },
	lHip = { 18, 0, -8 },
	rKnee = { 30 },
	lKnee = { 6 },
}
local function arrowRainKeys(rig: ShotRig): { Key }
	return {
		k(0.1, merge(rig.reach, planted(12, 0.1), body(rig, 4, 12)), "out"),
		k(0.22, merge(lifted(rig.aim, 62), SKY_STANCE, body(rig, 20, 20)), "out"),
		k(0.27, merge(lifted(rig.full, 70), SKY_STANCE, body(rig, 24, 20)), "in"),
		k(0.3, merge(lifted(rig.loose, 74), SKY_STANCE, body(rig, 30, 20)), "snap"),
		k(0.44, merge(lifted(rig.after, 66), SKY_STANCE, body(rig, 26, 20)), "out"),
		k(0.6, merge(lifted(rig.after, 30), planted(12, 0.1), body(rig, 10, 12)), "inOut"),
	}
end
motions.arrowRain = {
	keys = arrowRainKeys(BOW),
	recover = 0.3,
	release = 0.3,
	hit = 0.3,
	variants = { crossbowOf(arrowRainKeys) },
}

-- Venom Arrow: a drop into a low crouch with the arrowhead dipped in the venom pouch at the right hip, the eyes on it
-- (0.12), the coated arrow brought up to the bow (0.2), a low draw leaning over the front knee (0.3) and the release
-- (0.36), the crouch rising a little after the shot.
local function venomArrowKeys(rig: ShotRig): { Key }
	local low: Pose = merge(crouch(0.85), { root = { -6, -16, 0, -0.77 } })
	local rising: Pose = merge(crouch(0.55), { root = { -3, -16, 0, -0.5 } })
	return {
		k(
			0.12,
			merge(
				lifted(rig.nock, -25),
				low,
				{ rShoulder = { -28, 0, 22 }, rElbow = { 55, 0, 0 }, rWrist = { 30, 0, 0 } },
				body(rig, -18, -4)
			),
			"out"
		),
		k(0.2, merge(rig.nock, low, body(rig, -12, 16)), "inOut"),
		k(0.3, merge(rig.full, low, body(rig, -10, 16)), "out"),
		k(0.36, merge(rig.loose, low, body(rig, -5, 16)), "snap"),
		k(0.46, merge(rig.after, rising, body(rig, -3, 16)), "out"),
		k(0.58, merge(lifted(rig.after, -14), rising, body(rig, -1, 16)), "inOut"),
	}
end
motions.venomArrow = {
	keys = venomArrowKeys(BOW),
	recover = 0.3,
	release = 0.36,
	variants = { crossbowOf(venomArrowKeys) },
}

-- Frost Trap (set at the feet): a drop into a deep squat with the trap held up in the right hand (0.14), the hand raised
-- for the blow (0.27) and slapped flat on the ground at the set (0.35) with the whole body sinking, a small bounce, the
-- bow arm out behind for balance; then up out of the squat, the eyes on the trap.
motions.frostTrap = {
	keys = {
		k(
			0.14,
			merge(crouch(1), {
				rShoulder = { 70, 25, 10 },
				rElbow = { 100, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { -15, 0, -40 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -24, 10, 0 },
			}),
			"out"
		),
		k(
			0.27,
			merge(crouch(1.05), {
				rShoulder = { 120, 10, 15 },
				rElbow = { 70, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { -20, 0, -45 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -14, 14, 0 },
			}),
			"inOut"
		),
		k(
			0.35,
			merge(crouch(1.15), {
				rShoulder = { 28, 0, 8 },
				rElbow = { 8, 0, 0 },
				rWrist = { 35, 0, 0 },
				lShoulder = { -10, 0, -50 },
				lElbow = { 15, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -40, 4, 0 },
			}),
			"in"
		),
		k(
			0.43,
			merge(crouch(1.05), {
				rShoulder = { 36, 0, 10 },
				rElbow = { 16, 0, 0 },
				rWrist = { 25, 0, 0 },
				lShoulder = { -8, 0, -45 },
				lElbow = { 15, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -32, 4, 0 },
			}),
			"back"
		),
		k(
			0.62,
			merge(crouch(0.45), {
				rShoulder = { 30, 0, 25 },
				rElbow = { 30, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 30, 20, -20 },
				lElbow = { 15, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.35,
	lock = true,
}

-- Piercing Arrow (Marksman): a wide, low stance side-on, the bow raised high over the head while the body coils back
-- (0.22), the draw pulled down to the line with the whole back (0.34), a held instant and a heavy release (0.4): the
-- shoulders and the whole body kicked back, the right hand flung behind, the stance holding while the arrow tears away.
-- A heavy crossbow shoots kneeling.
local WIDE_STANCE: Pose = {
	root = { 0, -34, 0, -0.5 },
	rHip = { 12, 0, 20 },
	lHip = { 14, 0, -20 },
	rKnee = { 32 },
	lKnee = { 30 },
}
local WIDE_KICK: Pose = merge(WIDE_STANCE, { root = { 6, -34, 0, -0.6 }, rKnee = { 38 }, lKnee = { 26 } })
local KNEEL_KICK: Pose = merge(KNEEL, { root = { 6, 0, 0, -1.38 } })
local function piercingKeys(stance: Pose, kicked: Pose, turn: number): (ShotRig) -> { Key }
	-- `turn` = the chest turned back by the stance's own turn, so the weapon still aims at the target
	return function(rig: ShotRig): { Key }
		return {
			k(0.1, merge(rig.reach, stance, body(rig, 4, turn)), "out"),
			k(0.22, merge(lifted(rig.aim, 55), stance, body(rig, 14, turn)), "inOut"),
			k(0.34, merge(rig.full, stance, body(rig, -6, turn)), "in"),
			k(0.37, merge(tremble(rig.full, 2), stance, body(rig, -6, turn)), "inOut"),
			k(0.4, merge(rig.loose, kicked, body(rig, 12, turn)), "snap"),
			k(0.52, merge(rig.after, kicked, body(rig, 8, turn)), "out"),
			k(0.66, merge(lifted(rig.after, -14), stance, body(rig, 3, turn)), "inOut"),
		}
	end
end
motions.piercingArrow = {
	keys = piercingKeys(WIDE_STANCE, WIDE_KICK, 34)(BOW),
	recover = 0.35,
	hit = 0.4,
	release = 0.4,
	lock = true,
	variants = { crossbowOf(piercingKeys(KNEEL, KNEEL_KICK, 0)) },
}

-- Hunter's Mark (Scout): the left hand drawn back across the chest, the weight on the back leg (0.1), then the arm
-- snapped out straight at the prey with a step onto the left foot, the right hand's fingers at the eye (0.22: the mark),
-- a short nod (0.32), the point held.
local MARK_POINT: Pose = {
	root = { -6, -10, 0, -0.16 },
	rHip = { -12, 0, 6 },
	lHip = { 26, 0, -6 },
	rKnee = { 10 },
	lKnee = { 22 },
	lShoulder = { 106, 22, 0 },
	lElbow = { 0, 0, 0 },
	lWrist = { 0, 0, 0 },
	rShoulder = { 125, 25, 0 },
	rElbow = { 138, 0, 0 },
	waist = { -6, -12, 0 },
}
motions.huntersMark = {
	keys = {
		k(
			0.1,
			merge(MARK_POINT, {
				root = { 2, 8, 0, -0.1 },
				rHip = { 2, 0, 6 },
				lHip = { -6, 0, -6 },
				rKnee = { 16 },
				lKnee = { 6 },
				lShoulder = { 60, -45, 0 },
				lElbow = { 115, 0, 0 },
				rShoulder = { 90, 25, 0 },
				rElbow = { 120, 0, 0 },
				waist = { 4, 14, 0 },
			}),
			"out"
		),
		k(0.22, MARK_POINT, "snap"),
		k(0.32, merge(MARK_POINT, { waist = { -13, -12, 0 }, root = { -9, -10, 0, -0.19 } }), "inOut"),
		k(0.52, merge(MARK_POINT, { lShoulder = { 102, 22, 0 }, waist = { -5, -12, 0 } }), "inOut"),
	},
	recover = 0.25,
	hit = 0.22,
}

-- Volley: a handful of arrows from the quiver with the body coiled to the left (0.08), drawn at the left edge of the fan
-- (0.18), the first arrow at the event (0.22), then the string hand pumping while the whole body sweeps right over wide
-- feet with the arrows (the server's arrows every 0.06 s: the sweep ends with the last one, 0.64 for 7, 0.70 for 8 with
-- 5A), the hand flung back and the sweep run out.
local VOLLEY_STEP = 0.06 -- seconds between two arrows of the server (Offense.cone)
local function volleyKeys(arrows: number): (ShotRig) -> { Key }
	return function(rig: ShotRig): { Key }
		local first = 0.22
		local last = first + VOLLEY_STEP * arrows
		-- at time t of the sweep: the feet turn from 18° left to 18° right, the aim from 40° left to 47° right
		local function swept(t: number, pose: Pose, lean: number): Pose
			local u = math.clamp((t - first) / (last - first), 0, 1)
			local yaw = 18 - 36 * u
			local feet: Pose = {
				root = { 0, yaw, 0, -0.3 },
				rHip = { 4, 0, 16 },
				lHip = { 4, 0, -16 },
				rKnee = { 22 },
				lKnee = { 22 },
			}
			return merge(pose, feet, body(rig, lean, 22 - 51 * u))
		end
		local keys = {
			k(0.08, merge(swept(first, rig.reach, 4), { root = { 0, 22, 0, -0.2 } }), "out"),
			k(0.18, swept(first, rig.full, -2), "out"),
			k(first, swept(first, rig.loose, 2), "snap"),
		}
		local t, drawn = first + 0.12, true
		while t < last - 0.03 do
			table.insert(keys, k(t, swept(t, if drawn then rig.full else rig.loose, 0), "linear"))
			t += 0.12
			drawn = not drawn
		end
		table.insert(keys, k(last, swept(last, rig.loose, 2), "linear"))
		table.insert(keys, k(last + 0.1, merge(swept(last, rig.after, 4), { root = { 0, -22, 0, -0.26 } }), "out"))
		table.insert(
			keys,
			k(last + 0.24, merge(swept(last, lifted(rig.after, -16), 2), { root = { 0, -20, 0, -0.16 } }), "inOut")
		)
		return keys
	end
end
motions.volley = {
	keys = volleyKeys(7)(BOW),
	recover = 0.3,
	release = 0.22,
	hit = 0.22,
	variants = {
		crossbowOf(volleyKeys(8), 8),
		crossbowOf(volleyKeys(7)),
		variant({ hits = 8, keys = volleyKeys(8)(BOW) }),
	},
}

-- Camouflage: a quick rise on the toes and a glance aside with the cloak gathered in the right hand (0.08), then a sudden
-- drop into a deep crouch with the cloak swept across the face, the bow arm wrapped round the knees (the event, 0.2),
-- settling lower and still while the leaves swirl up.
local HIDDEN: Pose = merge(crouch(1), {
	root = { -4, 0, 0, -0.9 },
	rShoulder = { 75, 55, 0 },
	rElbow = { 120, 0, 0 },
	lShoulder = { 50, -50, 0 },
	lElbow = { 110, 0, 0 },
	lWrist = { -60, 0, 0 },
	waist = { -22, -10, 0 },
})
motions.camouflage = {
	keys = {
		k(
			0.08,
			merge(STAND, {
				root = { 0, 0, 0, 0.1 },
				rShoulder = { 100, 0, 40 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 20, 0, -20 },
				lElbow = { 10, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { 6, 25, 0 },
			}),
			"out"
		),
		k(0.2, HIDDEN, "snap"),
		k(0.32, merge(HIDDEN, { root = { -6, 0, 0, -0.95 }, waist = { -25, -8, 0 } }), "out"),
		k(
			0.6,
			merge(HIDDEN, { root = { -5, 0, 0, -0.93 }, rShoulder = { 77, 55, 0 }, waist = { -24, -6, 0 } }),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.2,
}

-- Storm Arrow (Marksman): the arrow taken (0.1) and the bow raised straight up to the sky on the toes, the body arched
-- back to catch the storm (0.28), held trembling while the bolts strike the arrow (0.4), then brought down hard into a
-- deep lunge and the full draw (0.5), a held breath and the release exactly at the server's release (0.58) with a jolt
-- through the shoulders.
local function stormArrowKeys(rig: ShotRig): { Key }
	local tall: Pose = merge(STAND, { root = { 6, -10, 0, 0.18 } })
	local low: Pose = merge(lunge(0.9), { root = { -6, -10, 0, -0.5 } })
	local kick: Pose = merge(lunge(0.9), { root = { -1, -10, 0, -0.56 } })
	return {
		k(0.1, merge(rig.reach, planted(10, 0.08), body(rig, 4, 10)), "out"),
		k(0.28, merge(lifted(rig.aim, 78), tall, body(rig, 22, 10)), "out"),
		k(0.4, merge(lifted(tremble(rig.aim, 4), 80), tall, body(rig, 24, 10)), "inOut"),
		k(0.5, merge(rig.full, low, body(rig, -6, 10)), "in"),
		k(0.55, merge(tremble(rig.full, 2), low, body(rig, -6, 10)), "inOut"),
		k(0.58, merge(rig.loose, kick, body(rig, 6, 10)), "snap"),
		k(0.7, merge(rig.after, kick, body(rig, 4, 10)), "out"),
		k(
			0.84,
			merge(lifted(rig.after, -14), merge(lunge(0.5), { root = { -2, -10, 0, -0.28 } }), body(rig, 2, 10)),
			"inOut"
		),
	}
end
motions.stormArrow = {
	keys = stormArrowKeys(BOW),
	recover = 0.35,
	release = 0.58,
	lock = true,
	variants = { crossbowOf(stormArrowKeys) },
}

-- S77 (ROZWOJ 11.3-11.5): path skills of the Hunter.
-- Draw a Bead (Marksman): the arrow nocked (0.12), the bow snapped level at the prey with the head and chest leaning into
-- the sight over bent knees (0.25: the mark), then a slow draw to the cheek held dead still (0.55-0.82). Unlike Hunter's
-- Mark the weapon aims (Mark: a bare pointing arm and a nod).
local function drawBeadKeys(rig: ShotRig): { Key }
	return {
		k(0.12, merge(rig.nock, planted(24, 0.12), body(rig, 0, 24)), "out"),
		k(0.25, merge(rig.aim, planted(24, 0.3, -4), body(rig, -10, 24)), "snap"),
		k(0.55, merge(rig.full, planted(24, 0.34, -4), body(rig, -8, 24)), "inOut"),
		k(0.7, merge(tremble(rig.full, 2), planted(24, 0.34, -4), body(rig, -8, 24)), "inOut"),
		k(0.82, merge(rig.full, planted(24, 0.3, -3), body(rig, -6, 24)), "inOut"),
	}
end
motions.drawBead = {
	keys = drawBeadKeys(BOW),
	recover = 0.3,
	hit = 0.25,
	variants = { crossbowOf(drawBeadKeys) },
}

-- Heartseeker (Marksman, capstone): an arrow taken on the way down (0.14), dropped onto the knee turned side-on with the
-- string half drawn (0.32), a full draw held for the whole aim (the loop lasts castTime, its ends the same pose so the
-- loop does not jump; a breath of the chest and the elbow in the middle), the release 0.02 s after the loop's end, when
-- the server's shot comes, the hand flung back. No hit, no release, no lock (moving cancels the aim; the pin and the S77
-- test).
local HEART_KNEEL: Pose = merge(KNEEL, { root = { 0, -20, 0, -1.3 } })
local function heartseekerKeys(rig: ShotRig): { Key }
	return {
		k(0.14, merge(rig.reach, crouch(0.8), { root = { 0, -10, 0, -0.72 } }, body(rig, -4, 10)), "out"),
		k(0.32, merge(rig.aim, HEART_KNEEL, body(rig, -4, 20)), "out"),
		k(0.5, merge(rig.full, HEART_KNEEL, body(rig, -6, 20)), "inOut"),
		k(0.65, merge(tremble(rig.full, 2), HEART_KNEEL, body(rig, -3, 20)), "inOut"),
		k(0.8, merge(rig.full, HEART_KNEEL, body(rig, -6, 20)), "inOut"),
		k(0.82, merge(rig.loose, HEART_KNEEL, body(rig, 8, 20)), "snap"),
		k(0.94, merge(rig.after, HEART_KNEEL, body(rig, 6, 20)), "out"),
		k(1.1, merge(lifted(rig.after, -16), HEART_KNEEL, body(rig, 2, 20)), "inOut"),
	}
end
motions.heartseeker = {
	keys = heartseekerKeys(BOW),
	recover = 0.4,
	loop = { from = 0.5, to = 0.8 },
	variants = { crossbowOf(heartseekerKeys) },
}

-- Venom Snare (Trapper): dropped into a long, low bowling stride, the snare swung back behind the right hip (0.08) and
-- slung underhand at the point (it leaves the hand at 0.14, SkillVfx toss), the arm following through high (0.24) and
-- pointing as it lands on the point (the set, 0.34), the bow arm out behind for balance.
local LOW_THROW: Pose = {
	root = { -8, 0, 0, -0.7 },
	rHip = { -24, 0, 8 },
	lHip = { 56, 0, -8 },
	rKnee = { 70 },
	lKnee = { 78 },
}
motions.venomSnare = {
	keys = {
		k(
			0.08,
			merge(LOW_THROW, {
				rShoulder = { -55, 0, 18 },
				rElbow = { 25, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 45, 10, -30 },
				lElbow = { 25, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -12, -28, 0 },
			}),
			"out"
		),
		k(
			0.14,
			merge(LOW_THROW, {
				rShoulder = { 60, 0, 6 },
				rElbow = { 8, 0, 0 },
				rWrist = { -35, 0, 0 },
				lShoulder = { 10, 0, -45 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -20, 12, 0 },
			}),
			"in"
		),
		k(
			0.24,
			merge(LOW_THROW, {
				root = { -4, 0, 0, -0.6 },
				rShoulder = { 115, -5, 6 },
				rElbow = { 10, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { -10, 0, -45 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -14, 20, 0 },
			}),
			"out"
		),
		k(
			0.34,
			merge(LOW_THROW, {
				root = { -6, 0, 0, -0.64 },
				rShoulder = { 92, 0, 6 },
				rElbow = { 6, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 0, 0, -40 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -16, 14, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(crouch(0.4), {
				rShoulder = { 50, 0, 15 },
				rElbow = { 20, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 20, 10, -25 },
				lElbow = { 15, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -10, 6, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.34,
	lock = true,
}

-- Snarefield (Trapper, capstone): a low crouch with the throwing arm cocked across the body and the chest coiled to the
-- left (0.12), then one wide backhand sweep scattering the snares (they leave the hand along it, SkillVfx toss 0.2-0.4)
-- as the whole body unwinds to the right, the arm flung out at its end; the snares land on the ring at the set (0.45)
-- as the hunter sinks with the bow hand down at the ground.
local function scatter(yaw: number, sink: number, arm: Pose, waist: number): Pose
	return merge(crouch(sink), { root = { 0, yaw, 0, -0.9 * sink }, waist = { -18, waist, 0 } }, arm)
end
motions.snarefield = {
	keys = {
		k(
			0.12,
			scatter(28, 0.85, {
				rShoulder = { 55, 70, 0 },
				rElbow = { 95, 0, 0 },
				lShoulder = { 20, 0, -30 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
			}, 32),
			"out"
		),
		k(
			0.2,
			scatter(22, 0.8, {
				rShoulder = { 70, 45, 5 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 18, 0, -32 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
			}, 24),
			"in"
		),
		k(
			0.3,
			scatter(0, 0.8, {
				rShoulder = { 82, -5, 10 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 15, 0, -35 },
				lElbow = { 20, 0, 0 },
				lWrist = { -60, 0, 0 },
			}, 0),
			"linear"
		),
		k(
			0.4,
			scatter(-24, 0.8, {
				rShoulder = { 75, -65, 20 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 25, 0, -25 },
				lElbow = { 15, 0, 0 },
				lWrist = { -60, 0, 0 },
			}, -36),
			"linear"
		),
		k(
			0.45,
			scatter(-28, 0.92, {
				rShoulder = { 66, -75, 25 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 40, 0, -10 },
				lElbow = { 8, 0, 0 },
				lWrist = { -60, 0, 0 },
			}, -40),
			"out"
		),
		k(
			0.62,
			scatter(-20, 0.5, {
				rShoulder = { 40, -40, 20 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 30, 10, -15 },
				lElbow = { 10, 0, 0 },
				lWrist = { -60, 0, 0 },
			}, -24),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.45,
	lock = true,
}

-- Falcon (Scout): the left forearm raised before the chest with the bird on it (0.12), a dip of the knees and the arm
-- (0.26), then the bird launched upwards (0.35): the arm thrown up to the sky on the toes, the body arching after it,
-- the right arm out for balance; the eyes follow it up.
motions.falcon = {
	keys = {
		k(
			0.12,
			merge(STAND, {
				lShoulder = { 70, 10, -10 },
				lElbow = { 95, 0, 0 },
				rShoulder = { 50, 30, 0 },
				rElbow = { 90, 0, 0 },
				waist = { 0, -10, 0 },
			}),
			"out"
		),
		k(
			0.26,
			merge(crouch(0.35), {
				lShoulder = { 55, 10, -10 },
				lElbow = { 105, 0, 0 },
				rShoulder = { 30, 10, 15 },
				rElbow = { 60, 0, 0 },
				waist = { -10, -10, 0 },
			}),
			"inOut"
		),
		k(
			0.35,
			merge(STAND, {
				root = { 6, 0, 0, 0.25 },
				lShoulder = { 170, 10, -10 },
				lElbow = { 5, 0, 0 },
				rShoulder = { 30, 0, 35 },
				rElbow = { 10, 0, 0 },
				waist = { 12, -10, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(STAND, {
				root = { 5, 0, 0, 0.12 },
				lShoulder = { 162, 10, -10 },
				lElbow = { 10, 0, 0 },
				rShoulder = { 24, 0, 30 },
				rElbow = { 10, 0, 0 },
				waist = { 16, -10, 0 },
			}),
			"out"
		),
		k(
			0.7,
			merge(STAND, {
				lShoulder = { 140, 10, -10 },
				lElbow = { 15, 0, 0 },
				rShoulder = { 20, 0, 20 },
				rElbow = { 10, 0, 0 },
				waist = { 10, -10, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.35,
}

-- The Drive (Scout, capstone): arrows from the quiver (0.1), the bow raised high and drawn at the far left over wide
-- feet (0.22), then the whole body sweeps across in an arc to the right, leaning back (an in-between key on the arc),
-- the release at the end of the sweep (0.38); the arrows land on the rim (SkillVfx rim). Unlike Arrow Rain the body
-- turns through the sweep.
local function driveKeys(rig: ShotRig): { Key }
	local function feet(yaw: number, sink: number): Pose
		return {
			root = { 6, yaw, 0, -sink },
			rHip = { 4, 0, 16 },
			lHip = { 4, 0, -16 },
			rKnee = { 10 + 60 * sink },
			lKnee = { 10 + 60 * sink },
		}
	end
	return {
		k(0.1, merge(rig.reach, feet(20, 0.12), body(rig, 6, 30)), "out"),
		k(0.22, merge(lifted(rig.full, 64), feet(26, 0.2), body(rig, 24, 36)), "out"),
		k(0.31, merge(lifted(rig.full, 68), feet(0, 0.26), body(rig, 26, 10)), "in"),
		k(0.38, merge(lifted(rig.loose, 72), feet(-26, 0.24), body(rig, 30, -16)), "snap"),
		k(0.48, merge(lifted(rig.after, 64), feet(-30, 0.2), body(rig, 24, -18)), "out"),
		k(0.62, merge(lifted(rig.after, 28), feet(-20, 0.1), body(rig, 10, -10)), "inOut"),
	}
end
motions.drive = {
	keys = driveKeys(BOW),
	recover = 0.3,
	release = 0.38,
	hit = 0.38,
	variants = { crossbowOf(driveKeys) },
}

-- Hunter A (seeds of P0; P3 and P4 own these): Hunter's Snare throws like Venom Snare, Dive is the Falcon's call.
motions.huntersSnare = motions.venomSnare
motions.falconDive = motions.falcon

-- S144 (DESIGN-18 §6.3): the Hunter pools' new skills from the shooting rigs (S115: one function per shot, the crossbow
-- variant through crossbowOf; the Crossbow's skills always play it, the Bow's with a crossbow only in AnimLab).
-- Heavy Bolt (the Crossbow's S1): the weapon brought up from the hip (0.12), braced with the left foot forward and the
-- weight leaning in (0.26), a slow full draw (0.36) and a heavy release (0.42, the server's release): the kick throws
-- the shoulders and the whole body back onto the bent back knee, the brace sinking.
local BRACED: Pose = {
	root = { 0, -14, 0, -0.25 },
	rHip = { -12, 0, 8 },
	lHip = { 22, 0, -8 },
	rKnee = { 22 },
	lKnee = { 22 },
}
local BRACED_KICK: Pose = {
	root = { 6, -14, 0, -0.42 },
	rHip = { -6, 0, 8 },
	lHip = { 16, 0, -8 },
	rKnee = { 40 },
	lKnee = { 14 },
}
local function heavyBoltKeys(rig: ShotRig): { Key }
	return {
		k(0.12, merge(rig.nock, planted(8, 0.1), body(rig, 2, 8)), "out"),
		k(0.26, merge(rig.aim, BRACED, body(rig, -4, 14)), "out"),
		k(0.36, merge(rig.full, BRACED, body(rig, -6, 14)), "inOut"),
		-- W30: the heavy kick throws the shoulders back and sinks the brace (its own silhouette against Double Shot)
		k(0.42, merge(rig.loose, BRACED_KICK, body(rig, 16, 14)), "snap"),
		k(0.54, merge(rig.after, BRACED_KICK, body(rig, 10, 14)), "out"),
		k(0.68, merge(lifted(rig.after, -20), BRACED, body(rig, 3, 14)), "inOut"),
	}
end
motions.heavyBolt = {
	keys = heavyBoltKeys(BOW),
	recover = 0.3,
	release = 0.42,
	lock = true,
	variants = { crossbowOf(heavyBoltKeys) },
}

-- Pinning Shot (the Bow's K1): a quick step in with the arrow nocked low (0.08), a lunge with the weapon aimed down at
-- the target's feet and drawn (0.2), the release at 0.28 with the bow hand driving down, the lunge held.
local function pinningShotKeys(rig: ShotRig): { Key }
	local step: Pose = merge(lunge(0.6), { root = { -8, -12, 0, -0.32 } })
	return {
		k(0.08, merge(lifted(rig.nock, -10), lunge(0.25), { root = { -3, -6, 0, -0.12 } }, body(rig, -4, 6)), "out"),
		k(0.2, merge(lifted(rig.full, -22), step, body(rig, -12, 12)), "out"),
		k(0.28, merge(lifted(rig.loose, -26), step, body(rig, -8, 12)), "snap"),
		k(0.38, merge(lifted(rig.after, -20), step, body(rig, -6, 12)), "out"),
		k(0.5, merge(lifted(rig.after, -34), lunge(0.3), { root = { -3, -12, 0, -0.16 } }, body(rig, -3, 12)), "inOut"),
	}
end
motions.pinningShot = {
	keys = pinningShotKeys(BOW),
	recover = 0.25,
	release = 0.28,
	variants = { crossbowOf(pinningShotKeys) },
}

-- Wind Step (the Bow's O1): a quick dip (0.06), a light push-off into a spinning hop to the left with the arms flung wide
-- (the buff at 0.15), a full turn in the air with the legs tucked and crossing (0.24), landing crouched and facing the
-- enemy again with the bow raised (0.32), then up.
motions.windstep = {
	keys = {
		k(
			0.06,
			merge(crouch(0.45), {
				root = { -6, 20, 0, -0.4 },
				rShoulder = { 20, 0, 25 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 40, 20, -15 },
				lElbow = { 10, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -10, -10, 0 },
			}),
			"out"
		),
		k(
			0.15,
			merge(air(0.7, 0.4), {
				root = { 0, 120, -14, 0.7 },
				rShoulder = { 80, 0, 75 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 80, 0, -75 },
				lElbow = { 10, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { 6, 15, 0 },
			}),
			"linear"
		),
		k(
			0.24,
			merge(air(1.25, 0.9), {
				root = { 0, 250, -8, 1.25 },
				lHip = { 40, 0, 10 },
				rShoulder = { 40, 0, 30 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 45, 0, -25 },
				lElbow = { 40, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { 0, 10, 0 },
			}),
			"linear"
		),
		k(
			0.32,
			merge(crouch(0.55), {
				root = { -4, 360, 6, -0.5 },
				rShoulder = { 25, 0, 40 },
				rElbow = { 30, 0, 0 },
				lShoulder = { 82, 24, 0 },
				lElbow = { 4, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { -6, -18, 0 },
			}),
			"linear"
		),
		k(
			0.46,
			merge(crouch(0.2), {
				root = { 0, 360, 0, -0.18 },
				rShoulder = { 20, 0, 25 },
				rElbow = { 25, 0, 0 },
				lShoulder = { 60, 20, -8 },
				lElbow = { 6, 0, 0 },
				lWrist = { -60, 0, 0 },
				waist = { 0, -14, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.15,
	land = 0.32,
}

-- Net Shot (the Crossbow's K2): the weapon brought up from the hip (0.1) and raised for a high arc of the net over set
-- feet (0.22), the release and the landing at 0.3 with a heavy thunk that rocks the whole body back, the weapon kicked
-- up; lower than Arrow Rain's shot at the sky.
local function netShotKeys(rig: ShotRig): { Key }
	return {
		k(0.1, merge(lifted(rig.nock, 10), planted(18, 0.1), body(rig, 2, 18)), "out"),
		k(0.22, merge(lifted(rig.full, 34), planted(18, 0.2, 4), body(rig, 8, 18)), "out"),
		k(0.3, merge(lifted(rig.loose, 44), planted(18, 0.3, 8), body(rig, 18, 18)), "snap"),
		k(0.42, merge(lifted(rig.after, 34), planted(18, 0.24, 5), body(rig, 12, 18)), "out"),
		k(0.56, merge(lifted(rig.after, 8), planted(18, 0.12, 2), body(rig, 4, 18)), "inOut"),
	}
end
motions.netShot = {
	keys = netShotKeys(BOW),
	recover = 0.3,
	release = 0.3,
	hit = 0.3,
	variants = { crossbowOf(netShotKeys) },
}

-- Executioner's Bolt (the Crossbow's S3): dropped heavily onto one knee with the bolt set (0.16), a deliberate aim
-- (0.3) held with the elbow trembling (0.44), the release at 0.5 with a hard recoil that rocks the kneeling body back,
-- the follow-through held over the knee.
local EXEC_KNEEL: Pose = merge(KNEEL, { root = { 0, -14, 0, -1.3 } })
local function deadlyBoltKeys(rig: ShotRig): { Key }
	return {
		k(0.16, merge(rig.nock, KNEEL, { root = { -8, -14, 0, -1.42 } }, body(rig, -8, 14)), "out"),
		k(0.3, merge(rig.aim, EXEC_KNEEL, body(rig, -4, 14)), "out"),
		k(0.44, merge(tremble(rig.full, 3), EXEC_KNEEL, body(rig, -6, 14)), "inOut"),
		k(0.5, merge(rig.loose, KNEEL, { root = { 7, -14, 0, -1.36 } }, body(rig, 14, 14)), "snap"),
		k(0.62, merge(rig.after, KNEEL, { root = { 4, -14, 0, -1.32 } }, body(rig, 9, 14)), "out"),
		k(0.78, merge(lifted(rig.after, -20), EXEC_KNEEL, body(rig, 2, 14)), "inOut"),
	}
end
motions.deadlyBolt = {
	keys = deadlyBoltKeys(BOW),
	recover = 0.35,
	release = 0.5,
	lock = true,
	variants = { crossbowOf(deadlyBoltKeys) },
}

-- Mage ---------------------------------------------------------------------------------------------------------

-- Owner 2026-12-08: every school its own gesture language. Fire pushes forward from the chest with a step, ice sweeps
-- both palms low and wide, lightning thrusts an arm to the sky and slams it down, arcane hands weave circles; the big
-- spells (Pyroblast, Meteor, Rain of Meteors, Cataclysm) rise through long whole-body build-ups. The hands match the
-- effects (Vfx/SgMage: HAND and the entries' `launch`).

-- S115: a bolt leaves the tip of the weapon pointed at the target. A wand (one hand, a flick of the wrist; the angles
-- of the basic attack, Data/AttackMotions wand: the tip at the target with the wrist at -60) or a staff upright in the
-- right hand, the left hand guiding the spell (Data/AttackMotions staff): `back` = the wind-up, `point` = the tip at the
-- target (the release), `after` = the wrist finishing.
export type CastRig = { back: Pose, point: Pose, after: Pose }

-- The wand drawn back by the right ear with the left palm cupping the flame at the chest, then pushed out from the
-- chest at the target, the left hand swept back.
local WAND: CastRig = {
	back = {
		rShoulder = { 62, 10, 30 },
		rElbow = { 100, 0, 0 },
		rWrist = { -15, 0, 0 },
		lShoulder = { 45, -35, 0 },
		lElbow = { 95, 0, 0 },
		waist = { 6, -20, 0 },
	},
	point = {
		rShoulder = { 86, 0, 0 },
		rElbow = { 0, 0, 0 },
		rWrist = { -60, 0, 0 },
		lShoulder = { 15, 0, -30 },
		lElbow = { 35, 0, 0 },
		waist = { -8, 16, 0 },
	},
	after = {
		rShoulder = { 82, -4, -2 },
		rElbow = { 4, 0, 0 },
		rWrist = { -50, 0, 0 },
		lShoulder = { 12, 0, -30 },
		lElbow = { 30, 0, 0 },
		waist = { -9, 18, 0 },
	},
}
local STAFF: CastRig = {
	back = {
		rShoulder = { 38, 0, 15 },
		rElbow = { 65, 0, 0 },
		rWrist = { -10, 0, 0 },
		lShoulder = { 30, 0, 20 },
		lElbow = { 75, 0, 0 },
		waist = { 4, -16, 0 },
	},
	point = {
		rShoulder = { 30, 0, 5 },
		rElbow = { 0, 0, 0 },
		rWrist = { -60, 0, 0 },
		lShoulder = { 22, 0, 25 },
		lElbow = { 30, 0, 0 },
		waist = { -8, 12, 0 },
	},
	after = {
		rShoulder = { 30, 0, 5 },
		rElbow = { 0, 0, 0 },
		rWrist = { -55, 0, 0 },
		lShoulder = { 22, 0, 25 },
		lElbow = { 30, 0, 0 },
		waist = { -9, 14, 0 },
	},
}

-- A bolt (Fire Bolt, Lightning Bolt): the wind-up 0.06 s before each release, the point exactly at it (0.16, then every
-- interval 0.15: 0.31 = release + interval with 10B), the follow-through and a settle. `ease` = how the weapon arrives at
-- the release ("snap": pushed, "in": chopped down). No legs: the quick bolts are cast on the move.
local BOLT_STEP = 0.15 -- seconds between two bolts (Offense.projectile default interval)
local function boltKeys(rig: CastRig, bolts: number, ease: Ease): { Key }
	local keys = { k(0.1, rig.back, "out"), k(0.16, rig.point, ease) }
	local last = 0.16
	for bolt = 2, bolts do
		last = 0.16 + (bolt - 1) * BOLT_STEP
		table.insert(keys, k(last - 0.07, rig.back, "out"))
		table.insert(keys, k(last, rig.point, ease))
	end
	table.insert(keys, k(last + 0.08, rig.after, "out"))
	return keys
end

-- Fire Bolt (firebolt; Arcane Bolt before S142): the wand drawn back by the ear, the left palm cupping the flame at the
-- chest, then pushed out from the chest at the target with a turn of the shoulders, the tip at the target at the
-- release (0.16); with 10B a second push for the second bolt (0.31). A staff pushes its tip instead.
motions.firebolt = {
	keys = boltKeys(WAND, 1, "snap"),
	recover = 0.22,
	release = 0.16,
	variants = {
		variant({ weapon = "staff", hits = 2, keys = boltKeys(STAFF, 2, "snap") }),
		variant({ weapon = "staff", keys = boltKeys(STAFF, 1, "snap") }),
		variant({ hits = 2, keys = boltKeys(WAND, 2, "snap") }),
	},
}
-- drzewka 2.0 (Arcanist): Counterspell is the bolt's quick flick (its own entry, so it may get its own keys later)
motions.counterspell = table.clone(motions.firebolt)

-- Ice Shard: both palms swept low and wide at the sides over bent knees (0.1), drawn in and up together before the chest
-- where the shard grows between them (0.2), then both pushed out at the release (0.26, launch "both") over wide, planted
-- feet, held a moment.
local ICE_STANCE: Pose =
	{ root = { 0, 0, 0, -0.3 }, rHip = { 6, 0, 16 }, lHip = { 6, 0, -16 }, rKnee = { 24 }, lKnee = { 24 } }
motions.iceShard = {
	keys = {
		k(
			0.1,
			merge(crouch(0.4), {
				rShoulder = { 22, 0, 48 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 22, 0, -48 },
				lElbow = { 10, 0, 0 },
				waist = { -10, 0, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(ICE_STANCE, {
				rShoulder = { 55, 40, 0 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 55, -40, 0 },
				lElbow = { 80, 0, 0 },
				waist = { 4, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.26,
			merge(ICE_STANCE, {
				rShoulder = { 70, 14, 0 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 70, -14, 0 },
				lElbow = { 0, 0, 0 },
				waist = { -10, 0, 0 },
			}),
			"snap"
		),
		k(
			0.36,
			merge(ICE_STANCE, {
				rShoulder = { 72, 16, 0 },
				rElbow = { 6, 0, 0 },
				lShoulder = { 72, -16, 0 },
				lElbow = { 6, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"out"
		),
		k(
			0.5,
			merge(crouch(0.15), {
				rShoulder = { 40, 10, 15 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 40, -10, -15 },
				lElbow = { 20, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	release = 0.26,
}

-- Blink: the hands snapped across the chest in a tense hunch as the body collapses into the rune (0.1, the vanish), then
-- appearing with the arms flung open and the chest forward on the toes (0.2), landing light (0.34).
motions.blink = {
	keys = {
		k(
			0.1,
			merge(crouch(0.5), {
				rShoulder = { 45, 45, 0 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 45, -45, 0 },
				lElbow = { 110, 0, 0 },
				waist = { -24, 0, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(STAND, {
				root = { -6, 0, 0, 0.15 },
				rShoulder = { 40, -20, 60 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 40, 20, -60 },
				lElbow = { 10, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"snap"
		),
		k(
			0.34,
			merge(crouch(0.2), {
				rShoulder = { 20, 0, 35 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 20, 0, -35 },
				lElbow = { 15, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"out"
		),
	},
	recover = 0.2,
	hit = 0.1,
}

-- Fireball: a step back with the hands drawn to the right hip (0.12), the fire gathered there between both hands with
-- the whole body coiled over the back leg (0.28), the hands swept up to the chest (0.34) and pushed out from it in a
-- deep lunge at the release (0.38), the orb leaving the hands; the body runs on after it. A staff keeps the staff upright
-- in the right hand and pushes its tip with the left palm.
local FIREBALL_GATHER: Pose = merge(crouch(0.35), {
	root = { 2, -14, 0, -0.32 },
	rShoulder = { 25, 20, 35 },
	rElbow = { 100, 0, 0 },
	lShoulder = { 35, -45, 10 },
	lElbow = { 100, 0, 0 },
	waist = { 2, -34, 0 },
})
local FIREBALL_CHEST: Pose = merge(crouch(0.3), {
	root = { -2, -6, 0, -0.27 },
	rShoulder = { 60, 30, 10 },
	rElbow = { 95, 0, 0 },
	lShoulder = { 60, -30, -10 },
	lElbow = { 95, 0, 0 },
	waist = { -2, -8, 0 },
})
local FIREBALL_PUSH: Pose = merge(lunge(0.9), {
	root = { -8, 4, 0, -0.5 },
	rShoulder = { 92, 5, 0 },
	rElbow = { 0, 0, 0 },
	lShoulder = { 92, -5, 0 },
	lElbow = { 0, 0, 0 },
	waist = { -10, 18, 0 },
})
local FIREBALL_AFTER: Pose = merge(lunge(0.95), {
	root = { -10, 6, 0, -0.52 },
	rShoulder = { 86, 6, 0 },
	rElbow = { 4, 0, 0 },
	lShoulder = { 86, -6, 0 },
	lElbow = { 4, 0, 0 },
	waist = { -12, 22, 0 },
})
local FIREBALL_SETTLE: Pose = merge(lunge(0.5), {
	root = { -4, 2, 0, -0.25 },
	rShoulder = { 50, 6, 10 },
	rElbow = { 20, 0, 0 },
	lShoulder = { 50, -6, -10 },
	lElbow = { 20, 0, 0 },
	waist = { -6, 10, 0 },
})
local STAFF_HOLD: Pose = { rShoulder = { 30, 0, 15 }, rElbow = { 60, 0, 0 }, rWrist = { -10, 0, 0 } }
local STAFF_TIP: Pose = { rShoulder = { 60, 0, 5 }, rElbow = { 0, 0, 0 }, rWrist = { -60, 0, 0 } }
motions.fireball = {
	keys = {
		k(0.12, merge(FIREBALL_GATHER, { root = { 0, -8, 0, -0.2 }, waist = { 0, -20, 0 } }), "out"),
		k(0.28, FIREBALL_GATHER, "inOut"),
		k(0.34, FIREBALL_CHEST, "in"),
		k(0.38, FIREBALL_PUSH, "snap"),
		k(0.48, FIREBALL_AFTER, "out"),
		k(0.62, FIREBALL_SETTLE, "inOut"),
	},
	recover = 0.3,
	release = 0.38,
	hit = 0.38,
	variants = {
		variant({
			weapon = "staff",
			keys = {
				k(
					0.12,
					merge(FIREBALL_GATHER, STAFF_HOLD, { root = { 0, -8, 0, -0.2 }, waist = { 0, -20, 0 } }),
					"out"
				),
				k(0.28, merge(FIREBALL_GATHER, STAFF_HOLD), "inOut"),
				k(0.34, merge(FIREBALL_CHEST, STAFF_HOLD), "in"),
				k(0.38, merge(FIREBALL_PUSH, STAFF_TIP), "snap"),
				k(0.48, merge(FIREBALL_AFTER, STAFF_TIP), "out"),
				k(0.62, merge(FIREBALL_SETTLE, STAFF_HOLD), "inOut"),
			},
		}),
	},
}

-- drzewka 2.0: Elemental Burst, Fireball's throw flung low from the hip with the body turned (a quick small blast)
local BURST_TURN: Pose = { waist = { 0, 35, 0 }, root = { 4, 12, 0, -0.1 }, rElbow = { 20, 0, 0 } }
motions.elementalBurst = {
	keys = {
		k(0.12, merge(FIREBALL_GATHER, BURST_TURN), "out"),
		k(0.28, merge(FIREBALL_GATHER, BURST_TURN), "inOut"),
		k(0.34, merge(FIREBALL_CHEST, BURST_TURN), "in"),
		k(0.38, merge(FIREBALL_PUSH, BURST_TURN), "snap"),
		k(0.48, merge(FIREBALL_AFTER, BURST_TURN), "out"),
		k(0.62, FIREBALL_SETTLE, "inOut"),
	},
	recover = 0.3,
	release = 0.38,
	hit = 0.38,
}

-- Chain Lightning: the right arm thrust up and back with the crackling ball, the body coiled over the back leg and the
-- left hand aiming (0.1), cocked at the top of the arc (0.2), then slammed forward and down like a pitch with a step at
-- the release (0.26), the arm running on down across the body.
local function pitch(arm: Pose, feet: Pose, waist: { number }): Pose
	return merge(feet, arm, { waist = waist })
end
local PITCH_BACK: Pose =
	{ root = { 2, -12, 0, -0.15 }, rHip = { -10, 0, 6 }, lHip = { 12, 0, -6 }, rKnee = { 22 }, lKnee = { 6 } }
local PITCH_STEP: Pose = merge(lunge(0.7), { root = { -8, 6, 0, -0.38 } })
motions.chainLightning = {
	keys = {
		k(
			0.1,
			pitch({
				rShoulder = { 150, -20, 40 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 80, 10, -10 },
				lElbow = { 10, 0, 0 },
			}, PITCH_BACK, { 8, -30, 0 }),
			"out"
		),
		k(
			0.2,
			pitch({
				rShoulder = { 168, 0, 30 },
				rElbow = { 45, 0, 0 },
				lShoulder = { 70, 10, -15 },
				lElbow = { 15, 0, 0 },
			}, PITCH_BACK, { 12, -34, 0 }),
			"inOut"
		),
		k(
			0.26,
			pitch({
				rShoulder = { 80, 15, 0 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 10, 0, -30 },
				lElbow = { 40, 0, 0 },
			}, PITCH_STEP, { -10, 26, 0 }),
			"in"
		),
		k(
			0.36,
			pitch({
				rShoulder = { 45, 30, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 0, 0, -30 },
				lElbow = { 40, 0, 0 },
			}, PITCH_STEP, { -16, 32, 0 }),
			"out"
		),
		k(
			0.5,
			pitch({
				rShoulder = { 30, 15, 10 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 10, 0, -20 },
				lElbow = { 25, 0, 0 },
			}, merge(lunge(0.35), { root = { -3, 3, 0, -0.18 } }), { -8, 16, 0 }),
			"inOut"
		),
	},
	recover = 0.3,
	release = 0.26,
	hit = 0.26,
}

-- Mana Shield: the hands weaving circles before the chest (0.1, 0.2), then swept up and open over the head on the toes
-- as the rune forms (0.28), tracing the sphere down the sides (0.45) and closing it round the body (0.62).
motions.manaShield = {
	keys = {
		k(
			0.1,
			merge(STAND, {
				rShoulder = { 75, 30, 0 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 35, -30, 0 },
				lElbow = { 90, 0, 0 },
				waist = { 0, 8, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(crouch(0.2), {
				rShoulder = { 35, 30, 0 },
				rElbow = { 90, 0, 0 },
				lShoulder = { 75, -30, 0 },
				lElbow = { 80, 0, 0 },
				waist = { -4, -8, 0 },
			}),
			"inOut"
		),
		k(
			0.28,
			merge(STAND, {
				root = { 4, 0, 0, 0.15 },
				rShoulder = { 165, 0, 35 },
				rElbow = { 25, 0, 0 },
				lShoulder = { 165, 0, -35 },
				lElbow = { 25, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"out"
		),
		k(
			0.45,
			merge(STAND, {
				root = { 2, 0, 0, 0.08 },
				rShoulder = { 20, 0, 85 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 20, 0, -85 },
				lElbow = { 15, 0, 0 },
				waist = { 6, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.62,
			merge(STAND, {
				rShoulder = { 25, 20, 45 },
				rElbow = { 30, 0, 0 },
				lShoulder = { 25, -20, -45 },
				lElbow = { 30, 0, 0 },
				waist = { 2, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.28,
}

-- Frost Nova: the arms raised drawing the frost on the toes (0.16), swept out and down the sides (0.27), then a deep
-- crouch with both palms slammed low and wide on the ground at the burst (0.34), a bounce, and up.
motions.frostNova = {
	keys = {
		k(
			0.16,
			merge(STAND, {
				root = { 4, 0, 0, 0.12 },
				rShoulder = { 150, 0, 30 },
				rElbow = { 20, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 150, 0, -30 },
				lElbow = { 20, 0, 0 },
				lWrist = { 0, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"out"
		),
		k(
			0.27,
			merge(crouch(0.5), {
				rShoulder = { 70, 0, 75 },
				rElbow = { 10, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 70, 0, -75 },
				lElbow = { 10, 0, 0 },
				lWrist = { 0, 0, 0 },
				waist = { -10, 0, 0 },
			}),
			"in"
		),
		k(
			0.34,
			merge(crouch(1.2), {
				rShoulder = { 35, 0, 55 },
				rElbow = { 5, 0, 0 },
				rWrist = { 30, 0, 0 },
				lShoulder = { 35, 0, -55 },
				lElbow = { 5, 0, 0 },
				lWrist = { 30, 0, 0 },
				waist = { -32, 0, 0 },
			}),
			"in"
		),
		k(
			0.44,
			merge(crouch(1.1), {
				rShoulder = { 40, 0, 58 },
				rElbow = { 8, 0, 0 },
				rWrist = { 20, 0, 0 },
				lShoulder = { 40, 0, -58 },
				lElbow = { 8, 0, 0 },
				lWrist = { 20, 0, 0 },
				waist = { -28, 0, 0 },
			}),
			"back"
		),
		k(
			0.62,
			merge(crouch(0.5), {
				rShoulder = { 30, 0, 40 },
				rElbow = { 10, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 30, 0, -40 },
				lElbow = { 10, 0, 0 },
				lWrist = { 0, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.34,
	lock = true,
}

-- Meteor (a big spell): a crouch with both hands cupping the fire low before the belly (0.14), the arms spiralling up
-- round the body as it rises and turns (0.32), up on the toes with both arms over the head leaning back (0.48), fully
-- stretched at the event (0.6: the rock starts falling for the event's `d`), then both arms driven down at the point
-- with a step (0.74) and held after the rock.
motions.meteor = {
	keys = {
		k(
			0.14,
			merge(crouch(0.55), {
				rShoulder = { 30, 25, 10 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 30, -25, -10 },
				lElbow = { 80, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(
			0.32,
			merge(crouch(0.15), {
				root = { 2, 10, 0, -0.14 },
				rShoulder = { 120, 30, 40 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 90, -10, -50 },
				lElbow = { 50, 0, 0 },
				waist = { 6, 26, 0 },
			}),
			"inOut"
		),
		k(
			0.48,
			merge(STAND, {
				root = { 4, 0, 0, 0.28 },
				rShoulder = { 172, 0, 20 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 172, 0, -20 },
				lElbow = { 15, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.6,
			merge(STAND, {
				root = { 6, 0, 0, 0.38 },
				rShoulder = { 178, 0, 25 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 178, 0, -25 },
				lElbow = { 4, 0, 0 },
				waist = { 26, 0, 0 },
			}),
			"out"
		),
		k(
			0.74,
			merge(lunge(0.8), {
				root = { -8, 0, 0, -0.42 },
				rShoulder = { 88, 0, 10 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 88, 0, -10 },
				lElbow = { 0, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"in"
		),
		k(
			0.88,
			merge(lunge(0.85), {
				root = { -10, 0, 0, -0.44 },
				rShoulder = { 72, 0, 12 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 72, 0, -12 },
				lElbow = { 4, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(
			1.04,
			merge(lunge(0.4), {
				root = { -4, 0, 0, -0.2 },
				rShoulder = { 40, 0, 15 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 40, 0, -15 },
				lElbow = { 15, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.6,
	lock = true,
}

-- Thunderstorm (firewall): a dip with the weapon low across the body (0.14), then thrust up to the clouds on the toes
-- with the left hand reaching up beside it (0.3), held crackling (0.36), and the left fist slammed down with a stamp
-- calling the bolts at the event (0.42) while the weapon stays up in the storm (HAND "tip").
local function stormCall(
	lift: number,
	knees: number,
	right: { number },
	left: { number },
	lElbow: number,
	waist: { number }
): Pose
	return {
		root = { 0, 0, 0, lift },
		rHip = { knees * 0.5, 0, 6 },
		lHip = { knees * 0.5, 0, -6 },
		rKnee = { knees },
		lKnee = { knees },
		rShoulder = right,
		rElbow = { 4, 0, 0 },
		rWrist = { -30, 0, 0 },
		lShoulder = left,
		lElbow = { lElbow, 0, 0 },
		waist = waist,
	}
end
motions.firewall = {
	keys = {
		k(0.14, stormCall(-0.25, 30, { 40, 40, 10 }, { 30, 0, -25 }, 60, { -10, 20, 0 }), "out"),
		k(0.3, stormCall(0.15, 0, { 178, 0, 10 }, { 150, 0, -35 }, 15, { 14, 0, 0 }), "out"),
		k(0.36, stormCall(0.18, 0, { 176, 0, 12 }, { 158, 0, -30 }, 10, { 16, 0, 0 }), "inOut"),
		k(0.42, stormCall(-0.28, 32, { 174, 0, 8 }, { 28, 0, -35 }, 25, { 0, 8, 0 }), "in"),
		k(0.54, stormCall(-0.22, 26, { 172, 0, 8 }, { 34, 0, -32 }, 22, { 2, 8, 0 }), "back"),
		k(0.72, stormCall(-0.05, 8, { 140, 0, 12 }, { 25, 0, -25 }, 20, { 4, 4, 0 }), "inOut"),
	},
	recover = 0.3,
	hit = 0.42,
}

-- Evocation (channel): a dip with the hands gathered at the chest (0.18), then risen off the ground, the legs loose, both
-- hands weaving circles before the body (each hand round its own circle, the left half a turn behind the right; eight
-- points a turn, the loop's ends the same pose) while the body bobs. S115: walking (5B channelMove, the cast event's `mv`)
-- keeps the hands weaving with the feet on the ground (no lift, no legs: the walk animation moves them).
local EVOKE_R: { { number } } = {
	{ 60, 0, 40, 60 },
	{ 88, 10, 30, 50 },
	{ 105, 20, 15, 40 },
	{ 88, 30, 5, 62 },
	{ 60, 35, 0, 90 },
	{ 42, 25, 10, 85 },
	{ 30, 10, 25, 70 },
	{ 42, 4, 36, 64 },
}
local function evocationKeys(airborne: boolean): { Key }
	local function at(lift: number, arms: Pose): Pose
		return if airborne then merge(air(lift, 0.4), arms) else arms
	end
	local keys = {
		k(
			0.18,
			merge(if airborne then crouch(0.35) else {}, {
				rShoulder = { 50, 35, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 50, -35, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"out"
		),
	}
	for i = 0, 8 do
		local r = EVOKE_R[i % 8 + 1]
		local l = EVOKE_R[(i + 4) % 8 + 1]
		local turn = (i % 8) / 8 * 2 * math.pi
		table.insert(
			keys,
			k(
				0.4 + 0.2 * i,
				at(1.15 - 0.15 * math.cos(turn), {
					rShoulder = { r[1], r[2], r[3] },
					rElbow = { r[4], 0, 0 },
					lShoulder = { l[1], -l[2], -l[3] },
					lElbow = { l[4], 0, 0 },
					waist = { 8, 6 * math.sin(turn), 0 },
				}),
				if i == 0 then "out" else "linear"
			)
		)
	end
	table.insert(
		keys,
		k(
			2.4,
			merge(if airborne then STAND else {}, {
				rShoulder = { 20, 0, 25 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 20, 0, -25 },
				lElbow = { 10, 0, 0 },
				waist = { 2, 0, 0 },
			}),
			"inOut"
		)
	)
	return keys
end
motions.evocation = {
	keys = evocationKeys(true),
	recover = 0.3,
	hit = 0.4,
	loop = { from = 0.4, to = 2 },
	lock = true,
	variants = { variant({ move = true, keys = evocationKeys(false) }) },
}

-- Rain of Meteors (meteorStorm, a big spell): a crouch with the arms crossed low before the hips (0.12), swept up and
-- out in a wide circle as the body rises (0.3), high and wide in a V on the toes leaning back (0.44), then swept down and
-- out across the area over wide, bent legs at the event (0.55), running on outwards. Unlike Meteor (straight arms, one
-- call at the sky) the arms open sideways and the feet stand wide.
local STORM_STANCE: Pose =
	{ root = { -6, 0, 0, -0.35 }, rHip = { 8, 0, 22 }, lHip = { 8, 0, -22 }, rKnee = { 24 }, lKnee = { 24 } }
motions.meteorStorm = {
	keys = {
		k(
			0.12,
			merge(crouch(0.5), {
				rShoulder = { 30, 40, 0 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 30, -40, 0 },
				lElbow = { 40, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 2, 0, 0, 0.05 },
				rShoulder = { 120, 0, 60 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 120, 0, -60 },
				lElbow = { 15, 0, 0 },
				waist = { 6, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.44,
			merge(STAND, {
				root = { 5, 0, 0, 0.32 },
				rShoulder = { 170, 0, 38 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 170, 0, -38 },
				lElbow = { 8, 0, 0 },
				waist = { 20, 0, 0 },
			}),
			"out"
		),
		k(
			0.55,
			merge(STORM_STANCE, {
				rShoulder = { 75, -50, 30 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 75, 50, -30 },
				lElbow = { 5, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"in"
		),
		k(
			0.68,
			merge(STORM_STANCE, {
				root = { -8, 0, 0, -0.4 },
				rShoulder = { 58, -58, 42 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 58, 58, -42 },
				lElbow = { 5, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		),
		k(
			0.86,
			merge(crouch(0.2), {
				rShoulder = { 35, -30, 30 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 35, 30, -30 },
				lElbow = { 10, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.55,
	lock = true,
}

-- S80 (ROZWOJ 12.4, 12.5): the four path skills of the Mage.
-- Elemental Vortex: both hands circling at the waist, the chest turning with them (0.1, 0.2), then flung up in a spiral
-- as the body unwinds at the event (0.3, the vortex winding up round the caster), circling down the other side. No legs
-- (the vortex follows the mage, who may walk).
motions.elementalVortex = {
	keys = {
		k(0.1, {
			rShoulder = { 45, 30, 35 },
			rElbow = { 75, 0, 0 },
			lShoulder = { 45, -30, -35 },
			lElbow = { 75, 0, 0 },
			waist = { -4, 28, 0 },
		}, "out"),
		k(0.2, {
			rShoulder = { 55, -25, 40 },
			rElbow = { 55, 0, 0 },
			lShoulder = { 55, 25, -40 },
			lElbow = { 55, 0, 0 },
			waist = { -4, -28, 0 },
		}, "inOut"),
		k(0.3, {
			rShoulder = { 150, 20, 30 },
			rElbow = { 30, 0, 0 },
			lShoulder = { 120, -20, -45 },
			lElbow = { 35, 0, 0 },
			waist = { 12, 22, 0 },
		}, "snap"),
		k(0.44, {
			rShoulder = { 120, -10, 45 },
			rElbow = { 35, 0, 0 },
			lShoulder = { 150, 10, -30 },
			lElbow = { 30, 0, 0 },
			waist = { 10, -16, 0 },
		}, "out"),
		k(0.6, {
			rShoulder = { 45, 0, 35 },
			rElbow = { 50, 0, 0 },
			lShoulder = { 45, 0, -35 },
			lElbow = { 50, 0, 0 },
			waist = { 2, 0, 0 },
		}, "inOut"),
	},
	recover = 0.3,
	hit = 0.3,
}

-- Cataclysm (a big spell): the arms flung wide to the sides over wide feet, reaching far for the element (0.14), swept up
-- over the head as the body rises (0.3), both hands high on the toes leaning back (0.46), a last coil (0.52), then slammed
-- down into a deep crouch as the circle strikes (0.6), a bounce, and up.
local CATA_WIDE: Pose =
	{ root = { 0, 0, 0, -0.3 }, rHip = { 6, 0, 22 }, lHip = { 6, 0, -22 }, rKnee = { 22 }, lKnee = { 22 } }
motions.cataclysm = {
	keys = {
		k(
			0.14,
			merge(CATA_WIDE, {
				rShoulder = { 20, 0, 85 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 20, 0, -85 },
				lElbow = { 10, 0, 0 },
				waist = { 6, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 3, 0, 0, 0.12 },
				rShoulder = { 120, 0, 60 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 120, 0, -60 },
				lElbow = { 20, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.46,
			merge(STAND, {
				root = { 5, 0, 0, 0.36 },
				rShoulder = { 176, 0, 14 },
				rElbow = { 30, 0, 0 },
				lShoulder = { 176, 0, -14 },
				lElbow = { 30, 0, 0 },
				waist = { 22, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.52,
			merge(STAND, {
				root = { 7, 0, 0, 0.42 },
				rShoulder = { 178, 0, 10 },
				rElbow = { 38, 0, 0 },
				lShoulder = { 178, 0, -10 },
				lElbow = { 38, 0, 0 },
				waist = { 28, 0, 0 },
			}),
			"out"
		),
		k(0.6, merge(crouch(0.95), SLAMMED, { root = { -10, 0, 0, -0.86 }, waist = { -26, 0, 0 } }), "in"),
		k(0.72, merge(crouch(0.85), SLAMMED, { root = { -8, 0, 0, -0.77 }, waist = { -22, 0, 0 } }), "back"),
		k(
			0.92,
			merge(crouch(0.35), {
				rShoulder = { 30, 0, 10 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 30, 0, -10 },
				lElbow = { 15, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.6,
	lock = true,
}

-- Arcane Discharge (S115, its own silhouette): the weapon held upright before the body in one hand while the left hand
-- circles round it, low (0.1) and over the top (0.2), drawing the orbiting charges to its tip (0.3), then the tip alone
-- thrust at the target with a turn of the upper body and a step at the release (0.4). No gathering at the hip (that is
-- Fireball). A staff is held in both hands, the tip at the target.
local DISCHARGE_DRAW: Pose = merge(STAND, {
	rShoulder = { 70, 0, 8 },
	rElbow = { 50, 0, 0 },
	rWrist = { 0, 0, 0 },
	lShoulder = { 95, -35, 0 },
	lElbow = { 40, 0, 0 },
	waist = { 0, -22, 0 },
	root = { 0, -6, 0, 0 },
})
local DISCHARGE_THRUST: Pose = merge(lunge(0.55), {
	rShoulder = { 90, 8, 0 },
	rElbow = { 0, 0, 0 },
	rWrist = { -60, 0, 0 },
	lShoulder = { 40, 0, -35 },
	lElbow = { 60, 0, 0 },
	waist = { -8, 30, 0 },
})
local DISCHARGE_AFTER: Pose = merge(lunge(0.6), {
	rShoulder = { 86, 10, 0 },
	rElbow = { 4, 0, 0 },
	rWrist = { -55, 0, 0 },
	lShoulder = { 35, 0, -35 },
	lElbow = { 60, 0, 0 },
	waist = { -10, 34, 0 },
})
local DISCHARGE_SETTLE: Pose = merge(lunge(0.2), {
	rShoulder = { 50, 5, 8 },
	rElbow = { 25, 0, 0 },
	rWrist = { -20, 0, 0 },
	lShoulder = { 25, 0, -25 },
	lElbow = { 35, 0, 0 },
	waist = { -4, 12, 0 },
})
local BOTH_ON_STAFF: Pose = { lShoulder = { 72, -20, 0 }, lElbow = { 40, 0, 0 } }
local DISCHARGE_LOW: Pose =
	merge(DISCHARGE_DRAW, { lShoulder = { 60, -60, 0 }, lElbow = { 80, 0, 0 }, waist = { 0, -14, 0 } })
local DISCHARGE_TOP: Pose =
	merge(DISCHARGE_DRAW, { lShoulder = { 125, -20, 0 }, lElbow = { 55, 0, 0 }, waist = { 2, -18, 0 } })
motions.arcaneDischarge = {
	keys = {
		k(0.1, DISCHARGE_LOW, "out"),
		k(0.2, DISCHARGE_TOP, "inOut"),
		k(0.3, DISCHARGE_DRAW, "inOut"),
		k(0.4, DISCHARGE_THRUST, "snap"),
		k(0.5, DISCHARGE_AFTER, "out"),
		k(0.64, DISCHARGE_SETTLE, "inOut"),
	},
	recover = 0.3,
	release = 0.4,
	hit = 0.4,
	variants = {
		variant({
			weapon = "staff",
			keys = {
				k(0.1, merge(DISCHARGE_LOW, { rWrist = { -10, 0, 0 } }), "out"),
				k(0.2, merge(DISCHARGE_TOP, { rWrist = { -10, 0, 0 } }), "inOut"),
				k(0.3, merge(DISCHARGE_DRAW, { rWrist = { -10, 0, 0 } }), "inOut"),
				k(
					0.4,
					merge(DISCHARGE_THRUST, { rShoulder = { 75, 10, 0 }, rElbow = { 20, 0, 0 } }, BOTH_ON_STAFF),
					"snap"
				),
				k(
					0.5,
					merge(DISCHARGE_AFTER, { rShoulder = { 73, 12, 0 }, rElbow = { 20, 0, 0 } }, BOTH_ON_STAFF),
					"out"
				),
				k(0.64, merge(DISCHARGE_SETTLE, BOTH_ON_STAFF), "inOut"),
			},
		}),
	},
}

-- Arcane Torrent: the hands drawn in to the chest (0.12), then the weapon thrust out in both hands as the beam starts
-- (0.25) and held before the chest for the whole beam, the hands weaving a slow circle round its line (no legs: with 5B
-- the mage walks). The loop (0.25-0.95) is pinned by the server's time, its ends the same pose; the ticks (every 0.5 s)
-- pulse in the ray, not in the arms.
local TORRENT: Pose = {
	rShoulder = { 85, 25, 0 },
	rElbow = { 30, 0, 0 },
	lShoulder = { 85, -25, 0 },
	lElbow = { 30, 0, 0 },
	waist = { -8, 0, 0 },
}
motions.arcaneTorrent = {
	keys = {
		k(0.12, {
			rShoulder = { 50, 30, 0 },
			rElbow = { 90, 0, 0 },
			lShoulder = { 50, -30, 0 },
			lElbow = { 90, 0, 0 },
			waist = { 4, 0, 0 },
		}, "out"),
		k(0.25, TORRENT, "snap"),
		k(0.48, {
			rShoulder = { 93, 30, 0 },
			rElbow = { 24, 0, 0 },
			lShoulder = { 91, -20, 0 },
			lElbow = { 26, 0, 0 },
			waist = { -10, 6, 0 },
		}, "inOut"),
		k(0.72, {
			rShoulder = { 80, 20, 0 },
			rElbow = { 34, 0, 0 },
			lShoulder = { 79, -30, 0 },
			lElbow = { 34, 0, 0 },
			waist = { -7, -6, 0 },
		}, "inOut"),
		k(0.95, TORRENT, "inOut"),
		k(1.3, {
			rShoulder = { 20, 0, 12 },
			rElbow = { 10, 0, 0 },
			lShoulder = { 20, 0, -12 },
			lElbow = { 10, 0, 0 },
			waist = { 0, 0, 0 },
		}, "inOut"),
	},
	recover = 0.3,
	hit = 0.25,
	loop = { from = 0.25, to = 0.95 },
	lock = true,
}

-- S140-S142 (DESIGN-18 §6.1) gave the fire, ice and lightning pools' new skills the S115 motions; W30 (walka-lm) gave
-- every one a body of its own; owner 2026-12-08: the schools' gestures, a wind-up, the blow on the event (the server's
-- hit / release / loop times unchanged, tests/fixtures/skill_timing), a follow-through and a settle.

-- Fire ------------------------------------------------------------------------------------------------------------
-- Flame Wave: a step back with the palms drawn to the shoulders (0.08), loaded burning beside the chest with the elbows
-- back (0.18), then both thrust out wide from the chest in a lunge at the release (0.26), the cone of fire leaving the
-- spread hands; the arms run on outwards.
motions.flameWave = {
	keys = {
		k(
			0.08,
			merge(crouch(0.25), {
				root = { 2, -6, 0, -0.22 },
				rShoulder = { 30, 20, 30 },
				rElbow = { 80, 0, 0 },
				lShoulder = { 30, -20, -30 },
				lElbow = { 80, 0, 0 },
				waist = { 2, -10, 0 },
			}),
			"out"
		),
		k(
			0.18,
			merge(crouch(0.35), {
				root = { 4, -8, 0, -0.32 },
				rShoulder = { 45, 35, 35 },
				rElbow = { 125, 0, 0 },
				lShoulder = { 45, -35, -35 },
				lElbow = { 125, 0, 0 },
				waist = { 8, -14, 0 },
			}),
			"inOut"
		),
		k(
			0.26,
			merge(lunge(0.75), {
				root = { -8, 4, 0, -0.42 },
				rShoulder = { 85, -28, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 85, 28, 0 },
				lElbow = { 5, 0, 0 },
				waist = { -12, 6, 0 },
			}),
			"snap"
		),
		k(
			0.36,
			merge(lunge(0.8), {
				root = { -9, 4, 0, -0.44 },
				rShoulder = { 80, -48, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 80, 48, 0 },
				lElbow = { 5, 0, 0 },
				waist = { -14, 6, 0 },
			}),
			"out"
		),
		k(
			0.5,
			merge(lunge(0.4), {
				root = { -4, 2, 0, -0.2 },
				rShoulder = { 40, -30, 15 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 40, 30, -15 },
				lElbow = { 15, 0, 0 },
				waist = { -6, 3, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	release = 0.26,
	hit = 0.26,
}
-- Ember Shield: the forearms crossed before the chest in a crouch (0.14), then flung apart and up as the embers burst
-- round (0.28), the chest open, risen on the toes, the body turning with the whirling ring (0.42).
motions.emberShield = {
	keys = {
		k(
			0.14,
			merge(crouch(0.4), {
				rShoulder = { 70, 60, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 70, -60, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(STAND, {
				root = { 6, 0, 0, 0.18 },
				rShoulder = { 70, -55, 45 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 70, 55, -45 },
				lElbow = { 10, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"snap"
		),
		k(
			0.42,
			merge(STAND, {
				root = { 3, 12, 0, 0.06 },
				rShoulder = { 60, -50, 40 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 60, 50, -40 },
				lElbow = { 15, 0, 0 },
				waist = { 8, 14, 0 },
			}),
			"out"
		),
		k(
			0.62,
			merge(STAND, {
				rShoulder = { 45, -40, 35 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 45, 40, -35 },
				lElbow = { 20, 0, 0 },
				waist = { 4, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.28,
}
-- Pyroblast (a big spell): a dip with both hands cupped at the chest (0.1), risen on the toes with the great orb held over
-- the head in both hands while focusing (the loop, castTime: the arms trembling with its weight, the ends the same pose),
-- then hurled down at the target in a deep lunge just after the loop's end (0.33, when the server's shot comes).
local PYRO_HOLD: Pose = merge(STAND, {
	root = { 5, 0, 0, 0.22 },
	rShoulder = { 165, 10, 20 },
	rElbow = { 60, 0, 0 },
	lShoulder = { 165, -10, -20 },
	lElbow = { 60, 0, 0 },
	waist = { 16, 0, 0 },
})
motions.pyroblast = {
	keys = {
		k(
			0.1,
			merge(crouch(0.45), {
				rShoulder = { 45, 35, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 45, -35, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"out"
		),
		k(0.2, PYRO_HOLD, "out"),
		k(
			0.24,
			merge(PYRO_HOLD, {
				root = { 6, 0, 0, 0.25 },
				rShoulder = { 169, 10, 23 },
				rElbow = { 56, 0, 0 },
				lShoulder = { 169, -10, -23 },
				lElbow = { 56, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"inOut"
		),
		k(0.28, PYRO_HOLD, "inOut"),
		k(
			0.33,
			merge(lunge(0.95), {
				root = { -12, 0, 0, -0.5 },
				rShoulder = { 72, 10, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 72, -10, 0 },
				lElbow = { 5, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"in"
		),
		k(
			0.44,
			merge(lunge(1), {
				root = { -14, 0, 0, -0.52 },
				rShoulder = { 55, 10, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 55, -10, 0 },
				lElbow = { 5, 0, 0 },
				waist = { -20, 0, 0 },
			}),
			"out"
		),
		k(
			0.6,
			merge(lunge(0.45), {
				root = { -5, 0, 0, -0.22 },
				rShoulder = { 35, 10, 10 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 35, -10, -10 },
				lElbow = { 15, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	loop = { from = 0.2, to = 0.28 },
}
-- Combustion: the right hand raised by the face, fingers ready to snap, the weight back (0.12), drawn back to the chest
-- (0.2), then thrust out from the chest with a step, the fist clenched at the event (0.26: the target's burns burst), the
-- left fist pulled back to the hip; the fist jolts back.
motions.combustion = {
	keys = {
		k(
			0.12,
			merge(PITCH_BACK, {
				rShoulder = { 120, -20, 0 },
				rElbow = { 110, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 30, 0, -15 },
				lElbow = { 20, 0, 0 },
				waist = { 4, -14, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(PITCH_BACK, {
				rShoulder = { 70, 10, 25 },
				rElbow = { 125, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 25, 0, -20 },
				lElbow = { 30, 0, 0 },
				waist = { 2, -22, 0 },
			}),
			"inOut"
		),
		k(
			0.26,
			merge(lunge(0.6), {
				root = { -8, 6, 0, -0.34 },
				rShoulder = { 88, 0, 0 },
				rElbow = { 10, 0, 0 },
				rWrist = { 30, 0, 0 },
				lShoulder = { -20, 0, -15 },
				lElbow = { 90, 0, 0 },
				waist = { -8, 26, 0 },
			}),
			"snap"
		),
		k(
			0.36,
			merge(lunge(0.6), {
				root = { -6, 6, 0, -0.32 },
				rShoulder = { 80, 0, 4 },
				rElbow = { 30, 0, 0 },
				rWrist = { 35, 0, 0 },
				lShoulder = { -15, 0, -15 },
				lElbow = { 85, 0, 0 },
				waist = { -6, 22, 0 },
			}),
			"back"
		),
		k(
			0.5,
			merge(lunge(0.25), {
				root = { -2, 2, 0, -0.14 },
				rShoulder = { 40, 0, 12 },
				rElbow = { 30, 0, 0 },
				rWrist = { 10, 0, 0 },
				lShoulder = { 10, 0, -15 },
				lElbow = { 40, 0, 0 },
				waist = { -3, 8, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.26,
}
-- Immolate: a dip with the weapon low behind the right hip (0.08), then swept up from below on the toes (0.16), the
-- flames rising round the target with it, held high a moment.
motions.immolate = {
	keys = {
		k(
			0.08,
			merge(crouch(0.4), {
				rShoulder = { 10, 0, 25 },
				rElbow = { 50, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 35, 0, -15 },
				lElbow = { 30, 0, 0 },
				waist = { -14, -16, 0 },
			}),
			"out"
		),
		k(
			0.16,
			merge(STAND, {
				root = { 4, 0, 0, 0.2 },
				rShoulder = { 150, 0, 10 },
				rElbow = { 10, 0, 0 },
				rWrist = { -50, 0, 0 },
				lShoulder = { 60, 0, -30 },
				lElbow = { 20, 0, 0 },
				waist = { 12, 14, 0 },
			}),
			"snap"
		),
		k(
			0.26,
			merge(STAND, {
				root = { 5, 0, 0, 0.12 },
				rShoulder = { 158, 0, 12 },
				rElbow = { 8, 0, 0 },
				rWrist = { -55, 0, 0 },
				lShoulder = { 55, 0, -30 },
				lElbow = { 20, 0, 0 },
				waist = { 14, 16, 0 },
			}),
			"out"
		),
		k(
			0.42,
			merge(crouch(0.1), {
				rShoulder = { 80, 0, 12 },
				rElbow = { 15, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 30, 0, -20 },
				lElbow = { 20, 0, 0 },
				waist = { 2, 6, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.22,
	hit = 0.16,
}

-- Ice -------------------------------------------------------------------------------------------------------------
-- The palms swept low and wide at the sides over bent knees: the gathering gesture of every ice spell.
local function palmsLow(depth: number, spread: number, lean: number): Pose
	return merge(crouch(depth), {
		rShoulder = { 22, 0, spread },
		rElbow = { 10, 0, 0 },
		lShoulder = { 22, 0, -spread },
		lElbow = { 10, 0, 0 },
		waist = { lean, 0, 0 },
	})
end
-- Hailstorm: the palms swept low and wide gathering the cold mist (0.14), then raised high with the fingers spread on
-- the toes (0.3), and flung down and apart over the circle in a crouch at the event (0.42).
motions.hailstorm = {
	keys = {
		k(0.14, palmsLow(0.35, 45, -12), "out"),
		k(
			0.3,
			merge(STAND, {
				root = { 4, 0, 0, 0.14 },
				rShoulder = { 165, 0, 35 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 165, 0, -35 },
				lElbow = { 15, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.42,
			merge(crouch(0.5), {
				rShoulder = { 30, 0, 65 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 30, 0, -65 },
				lElbow = { 8, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"in"
		),
		k(
			0.54,
			merge(crouch(0.55), {
				rShoulder = { 26, 0, 68 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 26, 0, -68 },
				lElbow = { 10, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(0.72, palmsLow(0.2, 35, -6), "inOut"),
	},
	recover = 0.3,
	hit = 0.42,
}
-- Ice Barrier: dropped low with the palms sweeping wide over the ground (0.12), drawing the frost up (0.2), then risen
-- with the forearms crossed before the face as the ice closes round (0.28), braced.
motions.iceBarrier = {
	keys = {
		k(0.12, palmsLow(0.85, 50, -28), "out"),
		k(
			0.2,
			merge(crouch(0.55), {
				rShoulder = { 60, 0, 25 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 60, 0, -25 },
				lElbow = { 60, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"in"
		),
		k(
			0.28,
			merge(crouch(0.2), {
				rShoulder = { 110, 40, 0 },
				rElbow = { 75, 0, 0 },
				lShoulder = { 110, -40, 0 },
				lElbow = { 75, 0, 0 },
				waist = { 4, 0, 0 },
			}),
			"snap"
		),
		k(
			0.44,
			merge(crouch(0.3), {
				rShoulder = { 106, 40, 0 },
				rElbow = { 78, 0, 0 },
				lShoulder = { 106, -40, 0 },
				lElbow = { 78, 0, 0 },
				waist = { 0, 0, 0 },
			}),
			"out"
		),
		k(
			0.66,
			merge(crouch(0.1), {
				rShoulder = { 60, 25, 0 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 60, -25, 0 },
				lElbow = { 60, 0, 0 },
				waist = { 2, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.28,
}
-- Glacial Spike: the palms swept low and wide (0.08), then the crystal cocked over the right shoulder in both hands like a
-- javelin, the weight on the back leg, held while focusing (the loop, castTime: trembling, the ends the same pose), and
-- thrown in a lunge just after the loop's end (0.31, launch "both").
local SPIKE_COCK: Pose = {
	root = { 2, -14, 0, -0.12 },
	rHip = { -12, 0, 6 },
	lHip = { 18, 0, -6 },
	rKnee = { 22 },
	lKnee = { 6 },
	rShoulder = { 150, -15, 35 },
	rElbow = { 85, 0, 0 },
	lShoulder = { 135, -45, 0 },
	lElbow = { 80, 0, 0 },
	waist = { 10, -32, 0 },
}
motions.glacialSpike = {
	keys = {
		k(0.08, palmsLow(0.3, 42, -10), "out"),
		k(0.18, SPIKE_COCK, "out"),
		k(
			0.22,
			merge(SPIKE_COCK, { rShoulder = { 154, -15, 37 }, lShoulder = { 139, -45, 0 }, waist = { 12, -34, 0 } }),
			"inOut"
		),
		k(0.26, SPIKE_COCK, "inOut"),
		k(
			0.31,
			merge(lunge(0.85), {
				root = { -10, 10, 0, -0.46 },
				rShoulder = { 82, 15, 0 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 78, -5, 0 },
				lElbow = { 5, 0, 0 },
				waist = { -14, 26, 0 },
			}),
			"in"
		),
		k(
			0.42,
			merge(lunge(0.9), {
				root = { -12, 12, 0, -0.48 },
				rShoulder = { 60, 25, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 40, -10, -20 },
				lElbow = { 15, 0, 0 },
				waist = { -16, 30, 0 },
			}),
			"out"
		),
		k(
			0.58,
			merge(lunge(0.4), {
				root = { -4, 4, 0, -0.2 },
				rShoulder = { 35, 10, 10 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 25, 0, -20 },
				lElbow = { 15, 0, 0 },
				waist = { -6, 12, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	loop = { from = 0.18, to = 0.26 },
}
-- Frozen Orb: the orb forming in the right hand low at the side while the left palm sweeps out low (0.14), swung back
-- behind the hip in a crouch (0.28) and bowled forward along the ground in a lunge (release 0.38), the arm following
-- through up.
motions.frozenOrb = {
	keys = {
		k(
			0.14,
			merge(crouch(0.3), {
				rShoulder = { 25, 0, 30 },
				rElbow = { 60, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 28, 0, -45 },
				lElbow = { 10, 0, 0 },
				waist = { -6, -14, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(crouch(0.55), {
				root = { 0, -10, 0, -0.5 },
				rShoulder = { -40, 0, 15 },
				rElbow = { 20, 0, 0 },
				rWrist = { 10, 0, 0 },
				lShoulder = { 50, 0, -25 },
				lElbow = { 30, 0, 0 },
				waist = { -14, -24, 0 },
			}),
			"inOut"
		),
		k(
			0.38,
			merge(lunge(0.9), {
				root = { -10, 6, 0, -0.5 },
				rShoulder = { 60, 0, 5 },
				rElbow = { 0, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 20, 0, -45 },
				lElbow = { 15, 0, 0 },
				waist = { -18, 12, 0 },
			}),
			"in"
		),
		k(
			0.48,
			merge(lunge(0.95), {
				root = { -8, 8, 0, -0.48 },
				rShoulder = { 98, 0, 5 },
				rElbow = { 5, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 15, 0, -45 },
				lElbow = { 15, 0, 0 },
				waist = { -12, 16, 0 },
			}),
			"out"
		),
		k(
			0.64,
			merge(lunge(0.4), {
				root = { -3, 3, 0, -0.2 },
				rShoulder = { 45, 0, 10 },
				rElbow = { 15, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 20, 0, -25 },
				lElbow = { 15, 0, 0 },
				waist = { -6, 6, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	release = 0.38,
	hit = 0.38,
}
-- Deep Freeze: the palms swept low and wide (0.12), both open hands reaching out wide at the target (0.24), then
-- clenched shut and pulled in to the chest in a crouch (0.34): the ice closes; held tight.
motions.deepFreeze = {
	keys = {
		k(0.12, merge(palmsLow(0.3, 45, -10), { rWrist = { 0, 0, 0 }, lWrist = { 0, 0, 0 } }), "out"),
		k(
			0.24,
			merge(STAND, {
				root = { -4, 0, 0, 0 },
				rShoulder = { 95, -35, 0 },
				rElbow = { 15, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 95, 35, 0 },
				lElbow = { 15, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.34,
			merge(crouch(0.4), {
				rShoulder = { 80, 10, 0 },
				rElbow = { 100, 0, 0 },
				rWrist = { 30, 0, 0 },
				lShoulder = { 80, -10, 0 },
				lElbow = { 100, 0, 0 },
				lWrist = { 30, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"snap"
		),
		k(
			0.44,
			merge(crouch(0.45), {
				rShoulder = { 78, 12, 0 },
				rElbow = { 104, 0, 0 },
				rWrist = { 32, 0, 0 },
				lShoulder = { 78, -12, 0 },
				lElbow = { 104, 0, 0 },
				lWrist = { 32, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"back"
		),
		k(
			0.62,
			merge(crouch(0.15), {
				rShoulder = { 40, 10, 10 },
				rElbow = { 50, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 40, -10, -10 },
				lElbow = { 50, 0, 0 },
				lWrist = { 0, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.34,
}
-- Shatter: the right fist drawn back by the hip in a crouch with the body coiled and the left hand aiming (0.16), then
-- punched straight at the frozen target in a lunge (0.26) while the left palm sweeps low and wide behind; a recoil.
motions.shatter = {
	keys = {
		k(
			0.16,
			merge(crouch(0.3), {
				root = { 2, -10, 0, -0.27 },
				rShoulder = { 20, 0, 25 },
				rElbow = { 130, 0, 0 },
				lShoulder = { 70, 0, -20 },
				lElbow = { 60, 0, 0 },
				waist = { 4, -30, 0 },
			}),
			"out"
		),
		k(
			0.26,
			merge(lunge(0.75), {
				root = { -8, 8, 0, -0.4 },
				rShoulder = { 90, 0, 0 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 20, 0, -55 },
				lElbow = { 10, 0, 0 },
				waist = { -10, 28, 0 },
			}),
			"snap"
		),
		k(
			0.34,
			merge(lunge(0.75), {
				root = { -6, 8, 0, -0.38 },
				rShoulder = { 86, 0, -2 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 22, 0, -52 },
				lElbow = { 12, 0, 0 },
				waist = { -10, 24, 0 },
			}),
			"back"
		),
		k(
			0.5,
			merge(lunge(0.3), {
				root = { -2, 2, 0, -0.15 },
				rShoulder = { 40, 0, 10 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 25, 0, -25 },
				lElbow = { 20, 0, 0 },
				waist = { -4, 8, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.26,
}
-- Blizzard: the palms swept low to the right (0.14), round in front to the left at shoulder height as the body turns
-- (0.28) and up over the head on the toes (0.42), one wide circle; then brought down and apart, low and wide across the
-- circle in a crouch (0.55).
motions.blizzard = {
	keys = {
		k(
			0.14,
			merge(crouch(0.35), {
				root = { 0, -14, 0, -0.32 },
				rShoulder = { 35, -40, 30 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 45, -50, 0 },
				lElbow = { 20, 0, 0 },
				waist = { -8, -24, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(crouch(0.15), {
				root = { 0, 12, 0, -0.14 },
				rShoulder = { 95, 50, 10 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 95, 40, -30 },
				lElbow = { 10, 0, 0 },
				waist = { 4, 26, 0 },
			}),
			"inOut"
		),
		k(
			0.42,
			merge(STAND, {
				root = { 4, 0, 0, 0.25 },
				rShoulder = { 172, 0, 25 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 172, 0, -25 },
				lElbow = { 10, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.55,
			merge(crouch(0.6), {
				rShoulder = { 50, -30, 55 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 50, 30, -55 },
				lElbow = { 5, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"in"
		),
		k(
			0.68,
			merge(crouch(0.65), {
				rShoulder = { 42, -35, 62 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 42, 35, -62 },
				lElbow = { 5, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"out"
		),
		k(
			0.86,
			merge(crouch(0.25), {
				rShoulder = { 25, -15, 35 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 25, 15, -35 },
				lElbow = { 12, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.55,
	lock = true,
}

-- Lightning ---------------------------------------------------------------------------------------------------------
-- Lightning Bolt: the right arm thrust up to the sky with two fingers out (0.1), then chopped down to point at the
-- target down the straight arm at the release (0.16), the left hand bracing the forearm; with 10B two chops. A staff is
-- raised to the sky and chopped down to push its tip the same way.
local JAB: CastRig = {
	back = {
		rShoulder = { 155, 0, 20 },
		rElbow = { 25, 0, 0 },
		rWrist = { -20, 0, 0 },
		lShoulder = { 50, 0, -10 },
		lElbow = { 90, 0, 0 },
		waist = { 8, -10, 0 },
	},
	point = {
		rShoulder = { 88, -5, 0 },
		rElbow = { 0, 0, 0 },
		rWrist = { -60, 0, 0 },
		lShoulder = { 70, -30, 0 },
		lElbow = { 60, 0, 0 },
		waist = { -10, 15, 0 },
	},
	after = {
		rShoulder = { 84, -5, 0 },
		rElbow = { 4, 0, 0 },
		rWrist = { -52, 0, 0 },
		lShoulder = { 66, -30, 0 },
		lElbow = { 62, 0, 0 },
		waist = { -11, 17, 0 },
	},
}
local STAFF_SKY: CastRig = {
	back = {
		rShoulder = { 150, 0, 15 },
		rElbow = { 25, 0, 0 },
		rWrist = { -20, 0, 0 },
		lShoulder = { 60, 0, 20 },
		lElbow = { 60, 0, 0 },
		waist = { 8, -10, 0 },
	},
	point = STAFF.point,
	after = STAFF.after,
}
motions.lightningBolt = {
	keys = boltKeys(JAB, 1, "in"),
	recover = 0.22,
	release = 0.16,
	variants = {
		variant({ weapon = "staff", hits = 2, keys = boltKeys(STAFF_SKY, 2, "in") }),
		variant({ weapon = "staff", keys = boltKeys(STAFF_SKY, 1, "in") }),
		variant({ hits = 2, keys = boltKeys(JAB, 2, "in") }),
	},
}
-- Static Shock: the left arm thrust up to the sky on the toes with the right hand charged at the hip (0.12), then the
-- left palm slammed down and out at the target in a short lunge (0.26); a jolt back.
motions.staticShock = {
	keys = {
		k(
			0.12,
			merge(STAND, {
				root = { 4, 0, 0, 0.12 },
				lShoulder = { 165, 0, -20 },
				lElbow = { 10, 0, 0 },
				lWrist = { 0, 0, 0 },
				rShoulder = { -10, 0, 25 },
				rElbow = { 90, 0, 0 },
				waist = { 8, 16, 0 },
			}),
			"out"
		),
		k(
			0.26,
			merge(lunge(0.5), {
				root = { -8, -6, 0, -0.3 },
				lShoulder = { 88, -20, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -50, 0, 0 },
				rShoulder = { 15, 0, 30 },
				rElbow = { 85, 0, 0 },
				waist = { -8, -22, 0 },
			}),
			"in"
		),
		k(
			0.34,
			merge(lunge(0.5), {
				root = { -6, -6, 0, -0.28 },
				lShoulder = { 84, -22, 0 },
				lElbow = { 6, 0, 0 },
				lWrist = { -45, 0, 0 },
				rShoulder = { 15, 0, 30 },
				rElbow = { 85, 0, 0 },
				waist = { -6, -20, 0 },
			}),
			"back"
		),
		k(
			0.5,
			merge(lunge(0.2), {
				root = { -2, -2, 0, -0.12 },
				lShoulder = { 40, -10, -10 },
				lElbow = { 20, 0, 0 },
				lWrist = { -20, 0, 0 },
				rShoulder = { 15, 0, 20 },
				rElbow = { 50, 0, 0 },
				waist = { -3, -8, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.26,
}
-- Storm Armor: a tense crouch with the fists at the chest (0.1), both fists thrust up to the sky (0.19), then slammed
-- down and back with the chest thrown out, the body jolted up on the toes as the storm takes it (0.28), landing in a
-- wide power stance.
motions.stormArmor = {
	keys = {
		k(
			0.1,
			merge(crouch(0.4), {
				rShoulder = { 20, 0, 20 },
				rElbow = { 125, 0, 0 },
				lShoulder = { 20, 0, -20 },
				lElbow = { 125, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		),
		k(
			0.19,
			merge(STAND, {
				root = { 2, 0, 0, 0.12 },
				rShoulder = { 170, 0, 15 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 170, 0, -15 },
				lElbow = { 10, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(STAND, {
				root = { 8, 0, 0, 0.3 },
				rShoulder = { -25, 0, 40 },
				rElbow = { 20, 0, 0 },
				lShoulder = { -25, 0, -40 },
				lElbow = { 20, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"in"
		),
		k(
			0.4,
			merge(crouch(0.3), {
				root = { 4, 0, 0, -0.27 },
				rShoulder = { -18, 0, 42 },
				rElbow = { 30, 0, 0 },
				lShoulder = { -18, 0, -42 },
				lElbow = { 30, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"back"
		),
		k(
			0.62,
			merge(STAND, {
				rShoulder = { -8, 0, 35 },
				rElbow = { 35, 0, 0 },
				lShoulder = { -8, 0, -35 },
				lElbow = { 35, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.28,
}
-- Thunder Strike: a dip with the weapon low at the right (0.12), then thrust straight up to the sky on the toes with the
-- left hand reaching up too (0.28), held crackling (0.36), and slammed down to point at the target in a deep lunge
-- (0.42), the bolt following the tip.
motions.thunderStrike = {
	keys = {
		k(
			0.12,
			merge(crouch(0.35), {
				rShoulder = { 25, 0, 30 },
				rElbow = { 40, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 30, 0, -20 },
				lElbow = { 30, 0, 0 },
				waist = { -10, -16, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(STAND, {
				root = { 4, 0, 0, 0.25 },
				rShoulder = { 178, 0, 12 },
				rElbow = { 0, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 140, 0, -30 },
				lElbow = { 20, 0, 0 },
				waist = { 16, -6, 0 },
			}),
			"out"
		),
		k(
			0.36,
			merge(STAND, {
				root = { 5, 0, 0, 0.28 },
				rShoulder = { 176, 0, 14 },
				rElbow = { 2, 0, 0 },
				rWrist = { -34, 0, 0 },
				lShoulder = { 146, 0, -28 },
				lElbow = { 16, 0, 0 },
				waist = { 18, -6, 0 },
			}),
			"inOut"
		),
		k(
			0.42,
			merge(lunge(0.85), {
				root = { -10, 4, 0, -0.46 },
				rShoulder = { 95, 0, 0 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, 0 },
				lShoulder = { 10, 0, -35 },
				lElbow = { 70, 0, 0 },
				waist = { -14, 12, 0 },
			}),
			"in"
		),
		k(
			0.52,
			merge(lunge(0.85), {
				root = { -8, 4, 0, -0.44 },
				rShoulder = { 90, 0, 0 },
				rElbow = { 4, 0, 0 },
				rWrist = { -58, 0, 0 },
				lShoulder = { 12, 0, -35 },
				lElbow = { 68, 0, 0 },
				waist = { -12, 12, 0 },
			}),
			"back"
		),
		k(
			0.68,
			merge(lunge(0.35), {
				root = { -3, 2, 0, -0.18 },
				rShoulder = { 50, 0, 10 },
				rElbow = { 15, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 20, 0, -25 },
				lElbow = { 30, 0, 0 },
				waist = { -5, 5, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.42,
}
-- Ball Lightning: the crackling ball spun between both hands at the right hip, the hands turning round it (0.12, 0.22,
-- 0.31), then slammed out low with both palms in a lunge (0.38), rolling away.
local BALL_SIDE: Pose = merge(crouch(0.3), { root = { 0, -12, 0, -0.27 } })
motions.ballLightning = {
	keys = {
		k(
			0.12,
			merge(BALL_SIDE, {
				rShoulder = { 50, -20, 30 },
				rElbow = { 100, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 30, -60, 0 },
				lElbow = { 80, 0, 0 },
				waist = { 0, -30, 0 },
			}),
			"out"
		),
		k(
			0.22,
			merge(BALL_SIDE, {
				rShoulder = { 25, -20, 35 },
				rElbow = { 70, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 62, -60, 0 },
				lElbow = { 100, 0, 0 },
				waist = { 0, -32, 0 },
			}),
			"inOut"
		),
		k(
			0.31,
			merge(BALL_SIDE, {
				rShoulder = { 52, -20, 30 },
				rElbow = { 100, 0, 0 },
				rWrist = { 0, 0, 0 },
				lShoulder = { 28, -60, 0 },
				lElbow = { 80, 0, 0 },
				waist = { 2, -34, 0 },
			}),
			"inOut"
		),
		k(
			0.38,
			merge(lunge(0.85), {
				root = { -10, 6, 0, -0.46 },
				rShoulder = { 50, -5, 0 },
				rElbow = { 15, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 50, 5, 0 },
				lElbow = { 15, 0, 0 },
				waist = { -16, 16, 0 },
			}),
			"in"
		),
		k(
			0.48,
			merge(lunge(0.9), {
				root = { -12, 8, 0, -0.48 },
				rShoulder = { 58, -5, 0 },
				rElbow = { 10, 0, 0 },
				rWrist = { -35, 0, 0 },
				lShoulder = { 58, 5, 0 },
				lElbow = { 10, 0, 0 },
				waist = { -18, 18, 0 },
			}),
			"out"
		),
		k(
			0.62,
			merge(lunge(0.35), {
				root = { -4, 3, 0, -0.18 },
				rShoulder = { 30, 0, 15 },
				rElbow = { 20, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 30, 0, -15 },
				lElbow = { 20, 0, 0 },
				waist = { -6, 6, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	release = 0.38,
	hit = 0.38,
}
-- Lightning Lance: both hands drawn back to the right hip in a coiled crouch (0.1), slid forward along the line (0.2),
-- then thrust straight ahead together in a long, deep lunge (0.26), the lance leaving both palms; the body drives on.
motions.lightningLance = {
	keys = {
		k(
			0.1,
			merge(crouch(0.4), {
				root = { 2, -16, 0, -0.36 },
				rShoulder = { -15, 0, 20 },
				rElbow = { 95, 0, 0 },
				lShoulder = { 25, -50, 0 },
				lElbow = { 90, 0, 0 },
				waist = { 0, -38, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(crouch(0.45), {
				root = { 0, -10, 0, -0.4 },
				rShoulder = { 40, 15, 10 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 45, -30, 0 },
				lElbow = { 70, 0, 0 },
				waist = { -4, -22, 0 },
			}),
			"in"
		),
		k(
			0.26,
			merge(lunge(1.05), {
				root = { -12, 0, 0, -0.55 },
				rShoulder = { 85, 8, 0 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 85, -8, 0 },
				lElbow = { 0, 0, 0 },
				waist = { -10, -4, 0 },
			}),
			"snap"
		),
		k(
			0.36,
			merge(lunge(1.1), {
				root = { -13, 0, 0, -0.57 },
				rShoulder = { 82, 8, 0 },
				rElbow = { 0, 0, 0 },
				lShoulder = { 82, -8, 0 },
				lElbow = { 0, 0, 0 },
				waist = { -12, -4, 0 },
			}),
			"out"
		),
		k(
			0.52,
			merge(lunge(0.4), {
				root = { -4, 0, 0, -0.2 },
				rShoulder = { 40, 5, 10 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 40, -5, -10 },
				lElbow = { 20, 0, 0 },
				waist = { -4, -2, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.26,
}
-- Tempest: a crouch with the fists crossed low (0.12), the arms thrown up wide to the sky on the toes while the body
-- whirls left (0.3) and right (0.44) with the wind, then the fists pulled down hard in a deep crouch at the event
-- (0.55), the storm's eye striking.
motions.tempest = {
	keys = {
		k(
			0.12,
			merge(crouch(0.45), {
				rShoulder = { 30, 40, 0 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 30, -40, 0 },
				lElbow = { 60, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 6, 14, 0, 0.3 },
				rShoulder = { 170, 0, 50 },
				rElbow = { 25, 0, 0 },
				lShoulder = { 170, 0, -50 },
				lElbow = { 25, 0, 0 },
				waist = { 18, 20, 0 },
			}),
			"out"
		),
		k(
			0.44,
			merge(STAND, {
				root = { 7, -14, 0, 0.36 },
				rShoulder = { 174, 0, 46 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 174, 0, -46 },
				lElbow = { 20, 0, 0 },
				waist = { 20, -20, 0 },
			}),
			"inOut"
		),
		k(
			0.55,
			merge(crouch(0.9), {
				root = { -8, 0, 0, -0.81 },
				rShoulder = { 40, 0, 40 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 40, 0, -40 },
				lElbow = { 110, 0, 0 },
				waist = { -22, 0, 0 },
			}),
			"in"
		),
		k(
			0.66,
			merge(crouch(0.85), {
				root = { -6, 0, 0, -0.77 },
				rShoulder = { 36, 0, 42 },
				rElbow = { 115, 0, 0 },
				lShoulder = { 36, 0, -42 },
				lElbow = { 115, 0, 0 },
				waist = { -20, 0, 0 },
			}),
			"back"
		),
		k(
			0.86,
			merge(crouch(0.3), {
				rShoulder = { 25, 0, 30 },
				rElbow = { 50, 0, 0 },
				lShoulder = { 25, 0, -30 },
				lElbow = { 50, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.55,
	lock = true,
}

-- Cleric -------------------------------------------------------------------------------------------------------
-- Motion pass (owner 2026-12-08): dignified and luminous. Heals lay the open palms forward or offer them up with a
-- gentle rise (soft "out" eases, never a snap), holy blows go two-handed over the head or end in a sharp forward
-- verdict, blessings open the arms wide to the sky, channels breathe slowly; every skill keeps its own gesture.

-- A small step of the left foot towards the target (the Cleric's gestures lean in with it).
local function stepIn(depth: number): Pose
	return {
		root = { -4 * depth, 0, 0, -0.25 * depth },
		rHip = { -14 * depth, 0, 4 },
		lHip = { 30 * depth, 0, -4 },
		rKnee = { 14 * depth },
		lKnee = { 30 * depth },
	}
end

-- Holy Strike: the mace drawn up over the right shoulder with the waist wound away and the left palm raised at the
-- target, then a diagonal blow down across it in a half lunge (the arm crosses the shoulder line at the hit, 0.25) as the
-- left hand opens out to the side; the mace runs on low to the left like the blade of light.
motions.holyStrike = {
	keys = {
		k(
			0.1,
			merge(loadBack(0.6), {
				root = { 2, -8, 0, -0.2 },
				rShoulder = { 150, 0, 32 },
				rElbow = { 80, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 70, 15, -10 },
				lElbow = { 20, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 6, -20, 0 },
			}),
			"out"
		),
		k(
			0.19,
			merge(loadBack(0.8), {
				root = { 4, -10, 0, -0.28 },
				rShoulder = { 168, 0, 26 },
				rElbow = { 100, 0, 0 },
				rWrist = { -28, 0, 0 },
				lShoulder = { 82, 18, -10 },
				lElbow = { 10, 0, 0 },
				lWrist = { -35, 0, 0 },
				waist = { 10, -26, 0 },
			}),
			"inOut"
		),
		k(
			0.25,
			merge(lunge(0.7), {
				root = { -10, 8, 0, -0.4 },
				rShoulder = { 88, 0, -18 },
				rElbow = { 6, 0, 0 },
				rWrist = { 10, 0, 0 },
				lShoulder = { 50, 0, -48 },
				lElbow = { 15, 0, 0 },
				lWrist = { -35, 0, 0 },
				waist = { -12, 18, 0 },
			}),
			"in"
		),
		k(
			0.32,
			merge(lunge(0.8), {
				root = { -12, 12, 0, -0.45 },
				rShoulder = { 26, 0, -40 },
				rElbow = { 4, 0, 0 },
				rWrist = { 22, 0, 0 },
				lShoulder = { 40, 0, -55 },
				lElbow = { 12, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { -16, 26, 0 },
			}),
			"snap"
		),
		k(
			0.45,
			merge(lunge(0.6), {
				root = { -6, 6, 0, -0.32 },
				rShoulder = { 36, 0, -28 },
				rElbow = { 12, 0, 0 },
				rWrist = { 12, 0, 0 },
				lShoulder = { 35, 0, -40 },
				lElbow = { 20, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { -8, 16, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.25,
	trail = { from = 0.16, to = 0.3 },
}

-- Heal: the light gathered in the left hand cupped at the chest with a small bow, then the open palm laid forward and up
-- to the ally with a step and a gentle rise at the hit (0.25), lifting a little higher as the motes spiral round it; the
-- mace stays quietly at the side.
motions.heal = {
	keys = {
		k(
			0.1,
			merge(crouch(0.2), {
				root = { -2, 0, 0, -0.18 },
				lShoulder = { 40, -35, 0 },
				lElbow = { 115, 0, 0 },
				lWrist = { -20, 0, 0 },
				rShoulder = { 15, 0, 18 },
				rElbow = { 35, 0, 0 },
				waist = { -8, -6, 0 },
			}),
			"out"
		),
		k(
			0.25,
			merge(stepIn(0.6), {
				root = { 3, 4, 0, 0.1 },
				lShoulder = { 108, 6, 0 },
				lElbow = { 6, 0, 0 },
				lWrist = { -50, 0, 0 },
				rShoulder = { 22, 0, 22 },
				rElbow = { 30, 0, 0 },
				waist = { 6, 10, 0 },
			}),
			"out"
		),
		k(
			0.38,
			merge(stepIn(0.5), {
				root = { 4, 4, 0, 0.16 },
				lShoulder = { 118, 6, 0 },
				lElbow = { 10, 0, 0 },
				lWrist = { -40, 0, 0 },
				rShoulder = { 28, 0, 26 },
				rElbow = { 28, 0, 0 },
				waist = { 9, 10, 0 },
			}),
			"inOut"
		),
		k(
			0.5,
			merge(stepIn(0.5), {
				root = { 3, 4, 0, 0.12 },
				lShoulder = { 112, 6, 0 },
				lElbow = { 12, 0, 0 },
				lWrist = { -34, 0, 0 },
				rShoulder = { 25, 0, 24 },
				rElbow = { 30, 0, 0 },
				waist = { 8, 10, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.25,
}

-- Renew: both hands cupped low before the body with a soft dip (the leaves of light gathered), lifted slowly up the
-- front, then the open palms offered up to the ally with a gentle rise at the hit (0.35); they keep lifting and opening
-- while the helix of leaves lingers.
motions.renew = {
	keys = {
		k(
			0.1,
			merge(crouch(0.3), {
				root = { -3, 0, 0, -0.27 },
				rShoulder = { 22, 25, 0 },
				rElbow = { 70, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 22, -25, 0 },
				lElbow = { 70, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		),
		k(
			0.24,
			merge(crouch(0.1), {
				root = { 0, 0, 0, -0.09 },
				rShoulder = { 60, 22, 0 },
				rElbow = { 60, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 60, -22, 0 },
				lElbow = { 60, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.35,
			merge(STAND, {
				root = { 4, 0, 0, 0.14 },
				rShoulder = { 118, 14, 0 },
				rElbow = { 22, 0, 0 },
				rWrist = { -35, 0, 0 },
				lShoulder = { 118, -14, 0 },
				lElbow = { 22, 0, 0 },
				lWrist = { -35, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"out"
		),
		k(
			0.55,
			merge(STAND, {
				root = { 5, 0, 0, 0.2 },
				rShoulder = { 135, 0, 22 },
				rElbow = { 16, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 135, 0, -22 },
				lElbow = { 16, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 13, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.35,
}

-- Radiance: the mace held low at the side and the left hand on the chest in a gathering crouch, then punched straight up
-- at the sun at the hit (0.3): the body rising on the toes, the chest opened, the left hand flung open out and down as
-- the sunburst runs over the ground; held a breath.
motions.radiance = {
	keys = {
		k(
			0.14,
			merge(crouch(0.4), {
				root = { -4, 0, 0, -0.36 },
				rShoulder = { 10, 0, 20 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 45, -40, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 7, 0, 0, 0.3 },
				rShoulder = { 166, 0, 12 },
				rElbow = { 6, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 35, 0, -78 },
				lElbow = { 12, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"snap"
		),
		k(
			0.42,
			merge(STAND, {
				root = { 8, 0, 0, 0.34 },
				rShoulder = { 172, 0, 12 },
				rElbow = { 4, 0, 0 },
				rWrist = { -12, 0, 0 },
				lShoulder = { 30, 0, -82 },
				lElbow = { 12, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 20, 0, 0 },
			}),
			"out"
		),
		k(
			0.56,
			merge(STAND, {
				root = { 5, 0, 0, 0.18 },
				rShoulder = { 165, 0, 14 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 28, 0, -70 },
				lElbow = { 20, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.3,
}

-- Circle of Light: the hands drawn in to the chest with a small dip, then one turn of the whole body as the arms open low
-- and wide with the palms up and the body rises (the ring of light grows as it turns; the hit, 0.5, falls late in the
-- turn), ending with the arms lifting. S114: low open arms, unlike Wheel of Fortune (both hands over the head).
motions.circleOfLight = {
	keys = {
		k(
			0.15,
			merge(crouch(0.25), {
				root = { 0, -15, 0, -0.22 },
				rShoulder = { 45, 40, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 45, -40, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 0, 90, 0, 0.08 },
				rShoulder = { 35, 0, 60 },
				rElbow = { 25, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 35, 0, -60 },
				lElbow = { 25, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 4, 0, 0 },
			}),
			"in"
		),
		k(
			0.5,
			merge(STAND, {
				root = { 0, 315, 0, 0.2 },
				rShoulder = { 45, 0, 78 },
				rElbow = { 8, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 45, 0, -78 },
				lElbow = { 8, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"linear"
		),
		k(
			0.6,
			merge(STAND, {
				root = { 0, 360, 0, 0.24 },
				rShoulder = { 62, 0, 80 },
				rElbow = { 6, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 62, 0, -80 },
				lElbow = { 6, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"out"
		),
	},
	recover = 0.25,
	hit = 0.5,
	lock = true,
}

-- Purify: the hands crossed tight at the chest in a small bow (the white light held in), then flung open wide with the
-- palms pushing outwards and a step forward at the hit (0.3), blowing the darkness away; the arms fly on and settle.
motions.purify = {
	keys = {
		k(
			0.16,
			merge(crouch(0.3), {
				root = { -3, 0, 0, -0.27 },
				rShoulder = { 72, 60, 0 },
				rElbow = { 112, 0, 0 },
				lShoulder = { 72, -60, 0 },
				lElbow = { 112, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"out"
		),
		k(
			0.24,
			merge(crouch(0.33), {
				root = { -4, 0, 0, -0.3 },
				rShoulder = { 76, 64, 0 },
				rElbow = { 120, 0, 0 },
				lShoulder = { 76, -64, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.3,
			merge(stepIn(0.5), {
				root = { 4, 0, 0, -0.05 },
				rShoulder = { 62, 0, 88 },
				rElbow = { 8, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 62, 0, -88 },
				lElbow = { 8, 0, 0 },
				lWrist = { -40, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"in"
		),
		k(
			0.38,
			merge(stepIn(0.5), {
				root = { 5, 0, 0, 0 },
				rShoulder = { 70, -12, 100 },
				rElbow = { 5, 0, 0 },
				rWrist = { -45, 0, 0 },
				lShoulder = { 70, 12, -100 },
				lElbow = { 5, 0, 0 },
				lWrist = { -45, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"snap"
		),
		k(
			0.52,
			merge(stepIn(0.4), {
				root = { 3, 0, 0, -0.05 },
				rShoulder = { 55, -6, 85 },
				rElbow = { 12, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 55, 6, -85 },
				lElbow = { 12, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.3,
}

-- Aura of Endurance: the fists crossed at the chest on a breath in, then pulled down and apart to the sides as the feet
-- set wide and the knees bend at the hit (0.4): a sturdy, braced stance while the amber ring settles round the Cleric;
-- the body then rises tall and steady with the arms kept out.
motions.auraOfEndurance = {
	keys = {
		k(
			0.16,
			merge(STAND, {
				root = { 2, 0, 0, 0.08 },
				rShoulder = { 70, 55, 0 },
				rElbow = { 115, 0, 0 },
				lShoulder = { 70, -55, 0 },
				lElbow = { 115, 0, 0 },
				waist = { 6, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 3, 0, 0, 0.12 },
				rShoulder = { 78, 58, 0 },
				rElbow = { 122, 0, 0 },
				lShoulder = { 78, -58, 0 },
				lElbow = { 122, 0, 0 },
				waist = { 9, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.4,
			merge(braced(0.85), {
				root = { -2, 0, 0, -0.5 },
				rShoulder = { 18, 0, 42 },
				rElbow = { 28, 0, 0 },
				lShoulder = { 18, 0, -42 },
				lElbow = { 28, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"in"
		),
		k(
			0.48,
			merge(braced(0.95), {
				root = { -3, 0, 0, -0.57 },
				rShoulder = { 14, 0, 44 },
				rElbow = { 24, 0, 0 },
				lShoulder = { 14, 0, -44 },
				lElbow = { 24, 0, 0 },
				waist = { 6, 0, 0 },
			}),
			"snap"
		),
		k(
			0.8,
			merge(braced(0.3), {
				root = { 3, 0, 0, -0.1 },
				rShoulder = { 24, 0, 40 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 24, 0, -40 },
				lElbow = { 20, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.4,
	lock = true,
}

-- Resurrection: the hands thrown up to the sky at once (S114: the server raises the fallen at 0, so the first 0.1 s is
-- the call), then down on one knee with the right hand reaching to the fallen and the left on the heart, the hand lifting
-- slowly as if raising them, then rising tall with both arms up as the column of light climbs.
motions.resurrection = {
	keys = {
		k(
			0.1,
			merge(STAND, {
				root = { 5, 0, 0, 0.15 },
				rShoulder = { 150, 0, 28 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 150, 0, -28 },
				lElbow = { 10, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(KNEEL, {
				root = { -6, 0, 0, -1.3 },
				rShoulder = { 50, 25, 0 },
				rElbow = { 12, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 45, -50, 0 },
				lElbow = { 115, 0, 0 },
				waist = { -26, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.62,
			merge(KNEEL, {
				root = { -3, 0, 0, -1.26 },
				rShoulder = { 78, 20, 0 },
				rElbow = { 10, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 48, -50, 0 },
				lElbow = { 115, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.95,
			merge(STAND, {
				root = { 5, 0, 0, 0.12 },
				rShoulder = { 155, 0, 26 },
				rElbow = { 10, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 155, 0, -26 },
				lElbow = { 10, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0,
	lock = true,
}

-- Shield of Faith: the arms opened wide and drawn back with the chest lifted (the stars gathering on the mace), then
-- swept forward and round as if wrapping the ally at the hit (0.2) with a small step in; the hands close a little more
-- as the ribbons wind round it, and hold.
motions.shieldOfFaith = {
	keys = {
		k(
			0.1,
			merge(STAND, {
				root = { 3, 0, 0, 0.06 },
				rShoulder = { 55, -20, 70 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 55, 20, -70 },
				lElbow = { 20, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(stepIn(0.5), {
				root = { -3, 0, 0, -0.12 },
				rShoulder = { 86, 32, 10 },
				rElbow = { 28, 0, 0 },
				lShoulder = { 86, -32, -10 },
				lElbow = { 28, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"in"
		),
		k(
			0.28,
			merge(stepIn(0.55), {
				root = { -4, 0, 0, -0.14 },
				rShoulder = { 88, 38, 8 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 88, -38, -8 },
				lElbow = { 40, 0, 0 },
				waist = { -8, 0, 0 },
			}),
			"snap"
		),
		k(
			0.45,
			merge(stepIn(0.4), {
				root = { 0, 0, 0, -0.06 },
				rShoulder = { 92, 36, 8 },
				rElbow = { 38, 0, 0 },
				lShoulder = { 92, -36, -8 },
				lElbow = { 38, 0, 0 },
				waist = { -2, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.2,
}

-- Judgement: the left hand points out the enemy while the mace is drawn up by the shoulder on bent knees, a short hop
-- with the mace raised straight at the sky, then the verdict: landing in a lunge with a sharp one-handed chop that ends
-- pointing the mace at the enemy at the hit (0.36) as the sword of light plunges; held a breath.
motions.judgement = {
	keys = {
		k(
			0.12,
			merge(crouch(0.5), {
				root = { -4, -6, 0, -0.45 },
				rShoulder = { 140, 0, 30 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 100, 10, -8 },
				lElbow = { 4, 0, 0 },
				lWrist = { -10, 0, 0 },
				waist = { 4, -10, 0 },
			}),
			"out"
		),
		k(
			0.26,
			merge(air(0.9, 0.5), {
				root = { 8, -4, 0, 0.9 },
				rShoulder = { 176, 0, 8 },
				rElbow = { 14, 0, 0 },
				rWrist = { -15, 0, 0 },
				lShoulder = { 110, 10, -10 },
				lElbow = { 4, 0, 0 },
				waist = { 16, -8, 0 },
			}),
			"out"
		),
		k(
			0.36,
			merge(lunge(0.9), {
				root = { -12, 6, 0, -0.55 },
				rShoulder = { 82, 0, -4 },
				rElbow = { 0, 0, 0 },
				rWrist = { -12, 0, 0 },
				lShoulder = { 40, -40, 0 },
				lElbow = { 105, 0, 0 },
				waist = { -16, 10, 0 },
			}),
			"in"
		),
		k(
			0.43,
			merge(lunge(1), {
				root = { -14, 7, 0, -0.62 },
				rShoulder = { 76, 0, -4 },
				rElbow = { 2, 0, 0 },
				rWrist = { -15, 0, 0 },
				lShoulder = { 38, -42, 0 },
				lElbow = { 110, 0, 0 },
				waist = { -18, 12, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(lunge(0.8), {
				root = { -9, 5, 0, -0.46 },
				rShoulder = { 72, 0, -2 },
				rElbow = { 8, 0, 0 },
				rWrist = { -10, 0, 0 },
				lShoulder = { 36, -38, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -12, 8, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.36,
	land = 0.36,
	lock = true,
	trail = { from = 0.24, to = 0.38 },
}

-- Prayer (channel): down on one knee with the hands joined at the chest, then a slow breathing loop for the channel
-- (0.4-2.0, both ends the same pose): breathing in, the body straightens and lifts a little; breathing out, it bows.
-- The Cleric rises at the end.
local PRAYING: Pose = merge(KNEEL, {
	rShoulder = { 60, 45, 0 },
	rElbow = { 120, 0, 0 },
	lShoulder = { 60, -45, 0 },
	lElbow = { 120, 0, 0 },
	waist = { -12, 0, 0 },
})
local PRAYER_BOW: Pose = merge(
	PRAYING,
	{ root = { 0, 0, 0, -1.33 }, rShoulder = { 58, 45, 0 }, lShoulder = { 58, -45, 0 }, waist = { -20, 0, 0 } }
)
motions.prayer = {
	keys = {
		k(
			0.2,
			merge(crouch(0.8), {
				root = { -4, 0, 0, -0.75 },
				rShoulder = { 45, 40, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 45, -40, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -10, 0, 0 },
			}),
			"out"
		),
		k(0.4, PRAYER_BOW, "inOut"),
		k(
			1.2,
			merge(PRAYING, {
				root = { 0, 0, 0, -1.24 },
				rShoulder = { 66, 45, 0 },
				lShoulder = { 66, -45, 0 },
				waist = { -4, 0, 0 },
			}),
			"inOut"
		),
		k(2, PRAYER_BOW, "inOut"),
		k(2.4, merge(STAND, { rShoulder = { 20, 0, 15 }, lShoulder = { 20, 0, -15 }, waist = { 4, 0, 0 } }), "inOut"),
	},
	recover = 0.3,
	hit = 0.4,
	loop = { from = 0.4, to = 2 },
	lock = true,
}

-- Divine Intervention: gathered low with the hands joined, then rising off the ground as the arms sweep up the front and
-- fly open wide to the sky at the hit (0.45) with the chest thrown back as the pillar of light falls on the Cleric; the
-- body hovers and drifts a little higher.
motions.divineIntervention = {
	keys = {
		k(
			0.2,
			merge(crouch(0.6), {
				root = { -4, 0, 0, -0.55 },
				rShoulder = { 30, 45, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 30, -45, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"out"
		),
		k(
			0.36,
			merge(air(0.7, 0.3), {
				root = { 4, 0, 0, 0.7 },
				rShoulder = { 130, 20, 10 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 130, -20, -10 },
				lElbow = { 20, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"in"
		),
		k(
			0.45,
			merge(air(1.2, 0.3), {
				root = { 8, 0, 0, 1.2 },
				rShoulder = { 150, 0, 55 },
				rElbow = { 6, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 150, 0, -55 },
				lElbow = { 6, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 20, 0, 0 },
			}),
			"out"
		),
		k(
			0.7,
			merge(air(1.35, 0.3), {
				root = { 9, 0, 0, 1.35 },
				rShoulder = { 155, 0, 58 },
				rElbow = { 8, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 155, 0, -58 },
				lElbow = { 8, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 22, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.9,
			merge(air(1.4, 0.3), {
				root = { 8, 0, 0, 1.4 },
				rShoulder = { 150, 0, 60 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 150, 0, -60 },
				lElbow = { 10, 0, 0 },
				waist = { 20, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.4,
	hit = 0.45,
	lock = true,
}

-- Sanctuary (S70): the open hands lifted up the front with the palms to the sky and the body rising, then both palms
-- pressed down to the ground ahead in a bow at the hit (0.4) to lay the rune; held while it starts to turn.
motions.sanctuary = {
	keys = {
		k(
			0.14,
			merge(STAND, {
				root = { 2, 0, 0, 0.06 },
				rShoulder = { 60, 25, 0 },
				rElbow = { 50, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 60, -25, 0 },
				lElbow = { 50, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 2, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 4, 0, 0, 0.16 },
				rShoulder = { 150, 10, 15 },
				rElbow = { 15, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 150, -10, -15 },
				lElbow = { 15, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.4,
			merge(crouch(0.6), {
				root = { -6, 0, 0, -0.55 },
				rShoulder = { 42, -8, 0 },
				rElbow = { 8, 0, 0 },
				rWrist = { -45, 0, 0 },
				lShoulder = { 42, 8, 0 },
				lElbow = { 8, 0, 0 },
				lWrist = { -45, 0, 0 },
				waist = { -24, 0, 0 },
			}),
			"in"
		),
		k(
			0.47,
			merge(crouch(0.65), {
				root = { -7, 0, 0, -0.6 },
				rShoulder = { 36, -8, 0 },
				rElbow = { 6, 0, 0 },
				rWrist = { -50, 0, 0 },
				lShoulder = { 36, 8, 0 },
				lElbow = { 6, 0, 0 },
				lWrist = { -50, 0, 0 },
				waist = { -27, 0, 0 },
			}),
			"snap"
		),
		k(
			0.62,
			merge(crouch(0.45), {
				root = { -4, 0, 0, -0.42 },
				rShoulder = { 40, -6, 0 },
				rElbow = { 10, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 40, 6, 0 },
				lElbow = { 10, 0, 0 },
				lWrist = { -40, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.4,
}

-- Guardian Angel (S70): kneeling with the hands joined (the feathers gathering), then rising tall as the arms sweep out
-- to the sides and back like opening wings at the hit (0.45), the chest thrust forward; the wings beat once and hold.
motions.guardianAngel = {
	keys = {
		k(0.2, merge(PRAYING, { root = { -2, 0, 0, -1.25 } }), "out"),
		k(
			0.36,
			merge(crouch(0.4), {
				root = { 0, 0, 0, -0.36 },
				rShoulder = { 80, 10, 40 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 80, -10, -40 },
				lElbow = { 40, 0, 0 },
				waist = { 2, 0, 0 },
			}),
			"in"
		),
		k(
			0.45,
			merge(STAND, {
				root = { 4, 0, 0, 0.12 },
				rShoulder = { 40, -28, 100 },
				rElbow = { 10, 0, 0 },
				rWrist = { -15, 0, 0 },
				lShoulder = { 40, 28, -100 },
				lElbow = { 10, 0, 0 },
				lWrist = { -15, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"out"
		),
		k(
			0.62,
			merge(STAND, {
				root = { 3, 0, 0, 0.18 },
				rShoulder = { 60, -20, 112 },
				rElbow = { 14, 0, 0 },
				lShoulder = { 60, 20, -112 },
				lElbow = { 14, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.78,
			merge(STAND, {
				root = { 4, 0, 0, 0.12 },
				rShoulder = { 35, -30, 98 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 35, 30, -98 },
				lElbow = { 10, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.9,
			merge(STAND, {
				root = { 3, 0, 0, 0.1 },
				rShoulder = { 42, -26, 102 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 42, 26, -102 },
				lElbow = { 12, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.35,
	hit = 0.45,
	lock = true,
}

-- Roll of the Dice (S70): the dice shaken in both hands at the chest, the right hand swung back low past the hip on
-- bent knees, then an underhand throw up and forward that lets go at the release (0.25) with a flick of the wrist, the
-- arm following through high and the left hand opening to the luck.
motions.fortuneDice = {
	keys = {
		k(
			0.06,
			merge(crouch(0.15), {
				root = { 0, 0, 0, -0.13 },
				rShoulder = { 55, 35, 0 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 55, -35, 0 },
				lElbow = { 110, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"out"
		),
		k(
			0.11,
			merge(crouch(0.15), {
				root = { 0, 0, 0, -0.13 },
				rShoulder = { 62, 35, 0 },
				rElbow = { 102, 0, 0 },
				lShoulder = { 62, -35, 0 },
				lElbow = { 102, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"linear"
		),
		k(
			0.17,
			merge(crouch(0.35), {
				root = { -2, -8, 0, -0.32 },
				rShoulder = { -40, 0, 12 },
				rElbow = { 15, 0, 0 },
				rWrist = { 10, 0, 0 },
				lShoulder = { 35, 0, -20 },
				lElbow = { 30, 0, 0 },
				waist = { -6, -14, 0 },
			}),
			"out"
		),
		k(
			0.25,
			merge(stepIn(0.5), {
				root = { -2, 4, 0, -0.12 },
				rShoulder = { 80, 0, 6 },
				rElbow = { 6, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 25, 0, -30 },
				lElbow = { 25, 0, 0 },
				waist = { -2, 8, 0 },
			}),
			"in"
		),
		k(
			0.34,
			merge(stepIn(0.4), {
				root = { 2, 6, 0, -0.05 },
				rShoulder = { 125, 0, 10 },
				rElbow = { 6, 0, 0 },
				rWrist = { 25, 0, 0 },
				lShoulder = { 40, 0, -45 },
				lElbow = { 15, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 4, 12, 0 },
			}),
			"snap"
		),
		k(
			0.48,
			merge(stepIn(0.3), {
				root = { 2, 4, 0, -0.05 },
				rShoulder = { 115, 0, 14 },
				rElbow = { 12, 0, 0 },
				rWrist = { 15, 0, 0 },
				lShoulder = { 45, 0, -50 },
				lElbow = { 15, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 4, 10, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	release = 0.25,
}

-- Wheel of Fortune (S70): both arms raised over the head with the hands apart, then one turn of the body up on its toes
-- as the hands open wide above the head (the wheel turning over it; the hit, 0.5, late in the turn), stopping with the
-- arms flung up and out in a burst.
motions.wheelOfFortune = {
	keys = {
		k(
			0.15,
			merge(STAND, {
				root = { 2, -15, 0, 0.05 },
				rShoulder = { 160, 0, 25 },
				rElbow = { 35, 0, 0 },
				lShoulder = { 160, 0, -25 },
				lElbow = { 35, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				root = { 3, 90, 0, 0.15 },
				rShoulder = { 165, 0, 30 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 165, 0, -30 },
				lElbow = { 20, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"in"
		),
		k(
			0.5,
			merge(STAND, {
				root = { 4, 315, 0, 0.22 },
				rShoulder = { 150, 0, 48 },
				rElbow = { 8, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 150, 0, -48 },
				lElbow = { 8, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"linear"
		),
		k(
			0.6,
			merge(STAND, {
				root = { 5, 360, 0, 0.25 },
				rShoulder = { 142, 0, 58 },
				rElbow = { 6, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 142, 0, -58 },
				lElbow = { 6, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 14, 0, 0 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.5,
	lock = true,
}

-- Brand of Light (S70): the mace drawn back by the right ear with the weight back (the embers gathering on it), then
-- thrust head first at the enemy like a brand in a lunge at the hit (0.25), the left hand pulled back to the hip; pressed
-- on with a tremor while the glyph burns.
motions.brandOfLight = {
	keys = {
		k(
			0.12,
			merge(loadBack(0.8), {
				root = { 3, -10, 0, -0.28 },
				rShoulder = { 120, -25, 30 },
				rElbow = { 115, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 60, 20, -10 },
				lElbow = { 40, 0, 0 },
				waist = { 6, -24, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(loadBack(0.9), {
				root = { 4, -12, 0, -0.32 },
				rShoulder = { 125, -30, 34 },
				rElbow = { 125, 0, 0 },
				rWrist = { -25, 0, 0 },
				lShoulder = { 66, 22, -10 },
				lElbow = { 30, 0, 0 },
				waist = { 8, -28, 0 },
			}),
			"inOut"
		),
		k(
			0.25,
			merge(lunge(0.8), {
				root = { -10, 8, 0, -0.45 },
				rShoulder = { 96, 6, -4 },
				rElbow = { 2, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 12, 0, -30 },
				lElbow = { 50, 0, 0 },
				waist = { -12, 16, 0 },
			}),
			"in"
		),
		k(
			0.32,
			merge(lunge(0.9), {
				root = { -12, 10, 0, -0.5 },
				rShoulder = { 100, 6, -4 },
				rElbow = { 0, 0, 0 },
				rWrist = { -34, 0, 0 },
				lShoulder = { 4, 0, -34 },
				lElbow = { 55, 0, 0 },
				waist = { -14, 18, 0 },
			}),
			"snap"
		),
		k(
			0.42,
			merge(lunge(0.9), {
				root = { -11, 9, 0, -0.47 },
				rShoulder = { 97, 7, -3 },
				rElbow = { 2, 0, 0 },
				rWrist = { -31, 0, 0 },
				lShoulder = { 6, 0, -33 },
				lElbow = { 52, 0, 0 },
				waist = { -13, 17, 0 },
			}),
			"linear"
		),
		k(
			0.54,
			merge(lunge(0.6), {
				root = { -6, 6, 0, -0.32 },
				rShoulder = { 80, 4, -2 },
				rElbow = { 14, 0, 0 },
				rWrist = { -15, 0, 0 },
				lShoulder = { 15, 0, -25 },
				lElbow = { 40, 0, 0 },
				waist = { -8, 10, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.25,
}

-- Hammer of Heaven (S70): a deep crouch with the arms swung down behind, a great leap with the mace raised behind the
-- head in both hands and the back arched, a hang at the top while the hammer of light forms, then the fall into a
-- two-handed slam on both feet at the hit and landing (0.5), the body jolted by the impact.
motions.hammerOfHeaven = {
	keys = {
		k(
			0.2,
			merge(crouch(0.9), {
				root = { -8, 0, 0, -0.8 },
				rShoulder = { -35, 0, 12 },
				rElbow = { 20, 0, 0 },
				lShoulder = { -35, 0, -12 },
				lElbow = { 20, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(
			0.36,
			merge(air(1.8), {
				root = { 10, 0, 0, 1.8 },
				rShoulder = { 176, 0, 10 },
				rElbow = { 90, 0, 0 },
				lShoulder = { 168, 0, 24 },
				lElbow = { 90, 0, 0 },
				waist = { 18, 0, 0 },
			}),
			"out"
		),
		k(
			0.42,
			merge(air(1.7), {
				root = { 12, 0, 0, 1.7 },
				rShoulder = { 178, 0, 10 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 172, 0, 24 },
				lElbow = { 110, 0, 0 },
				waist = { 24, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.5,
			merge(crouch(1.1), {
				root = { -14, 0, 0, -1 },
				rShoulder = { 22, 0, -6 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 24, 0, 14 },
				lElbow = { 8, 0, 0 },
				waist = { -32, 0, 0 },
			}),
			"in"
		),
		k(
			0.56,
			merge(crouch(0.95), {
				root = { -10, 0, 0, -0.85 },
				rShoulder = { 32, 0, -6 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 34, 0, 14 },
				lElbow = { 14, 0, 0 },
				waist = { -26, 0, 0 },
			}),
			"snap"
		),
		k(0.7, merge(crouch(0.8), SLAMMED, { root = { -8, 0, 0, -0.72 }, waist = { -20, 0, 0 } }), "inOut"),
	},
	recover = 0.35,
	hit = 0.5,
	land = 0.5,
	lock = true,
	trail = { from = 0.3, to = 0.52 },
}

-- S145 (DESIGN-18 §6.4): the Cleric pools' new skills.
-- Light Ray: the left palm drawn back past the right shoulder with the body wound up and the weight back, then thrust at
-- the target in a half lunge with the right arm pulled back; the ray leaves the palm at the release (0.25), the arm
-- overshoots and settles.
motions.lightRay = {
	keys = {
		k(
			0.12,
			merge(loadBack(0.5), {
				root = { 2, -10, 0, -0.18 },
				lShoulder = { 70, -62, 0 },
				lElbow = { 115, 0, 0 },
				lWrist = { 15, 0, 0 },
				rShoulder = { 35, 20, 12 },
				rElbow = { 65, 0, 0 },
				waist = { -2, -30, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(loadBack(0.6), {
				root = { 3, -12, 0, -0.21 },
				lShoulder = { 72, -66, 0 },
				lElbow = { 120, 0, 0 },
				lWrist = { 20, 0, 0 },
				rShoulder = { 38, 22, 12 },
				rElbow = { 70, 0, 0 },
				waist = { 0, -34, 0 },
			}),
			"inOut"
		),
		k(
			0.25,
			merge(lunge(0.55), {
				root = { -6, 8, 0, -0.3 },
				lShoulder = { 96, 8, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -55, 0, 0 },
				rShoulder = { 10, 0, 22 },
				rElbow = { 45, 0, 0 },
				waist = { -8, 20, 0 },
			}),
			"in"
		),
		k(
			0.33,
			merge(lunge(0.6), {
				root = { -8, 10, 0, -0.33 },
				lShoulder = { 100, 12, 0 },
				lElbow = { 4, 0, 0 },
				lWrist = { -62, 0, 0 },
				rShoulder = { 0, 0, 26 },
				rElbow = { 40, 0, 0 },
				waist = { -10, 24, 0 },
			}),
			"back"
		),
		k(
			0.5,
			merge(lunge(0.3), {
				root = { -3, 5, 0, -0.18 },
				lShoulder = { 80, 6, 0 },
				lElbow = { 15, 0, 0 },
				lWrist = { -35, 0, 0 },
				rShoulder = { 15, 0, 18 },
				rElbow = { 45, 0, 0 },
				waist = { -4, 12, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	release = 0.25,
}
-- Blinding Light: both hands gathered before the face in a small crouch, the body curled round the light, then thrown
-- forward and apart at the enemies at the hit (0.3) with the palms out, the chest opening and the body rising; the hands
-- hold out while the cone of rays fans ahead.
motions.blindingLight = {
	keys = {
		k(
			0.14,
			merge(crouch(0.35), {
				root = { -4, 0, 0, -0.32 },
				rShoulder = { 100, 50, 0 },
				rElbow = { 125, 0, 0 },
				lShoulder = { 100, -50, 0 },
				lElbow = { 125, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(
			0.22,
			merge(crouch(0.42), {
				root = { -5, 0, 0, -0.38 },
				rShoulder = { 105, 52, 0 },
				rElbow = { 132, 0, 0 },
				lShoulder = { 105, -52, 0 },
				lElbow = { 132, 0, 0 },
				waist = { -20, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.3,
			merge(stepIn(0.5), {
				root = { 2, 0, 0, -0.05 },
				rShoulder = { 118, -28, 0 },
				rElbow = { 6, 0, 0 },
				rWrist = { -45, 0, 0 },
				lShoulder = { 118, 28, 0 },
				lElbow = { 6, 0, 0 },
				lWrist = { -45, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"in"
		),
		k(
			0.37,
			merge(stepIn(0.5), {
				root = { 4, 0, 0, 0 },
				rShoulder = { 122, -34, 0 },
				rElbow = { 4, 0, 0 },
				rWrist = { -50, 0, 0 },
				lShoulder = { 122, 34, 0 },
				lElbow = { 4, 0, 0 },
				lWrist = { -50, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"snap"
		),
		k(
			0.5,
			merge(stepIn(0.4), {
				root = { 3, 0, 0, -0.04 },
				rShoulder = { 110, -30, 0 },
				rElbow = { 12, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 110, 30, 0 },
				lElbow = { 12, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 8, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.3,
}
-- Miracle: down on one knee with the hands joined, then both arms raised to the sky with open palms gathering the light;
-- while it is cast the raised arms strain and tremble a little (the loop 0.4-0.6, both ends the same pose), then the
-- Cleric rises and lays both palms out towards the healed as the light bursts on them.
local MIRACLE_RAISED: Pose = merge(KNEEL, {
	rShoulder = { 160, 0, 30 },
	rElbow = { 15, 0, 0 },
	rWrist = { -20, 0, 0 },
	lShoulder = { 160, 0, -30 },
	lElbow = { 15, 0, 0 },
	lWrist = { -20, 0, 0 },
	waist = { 16, 0, 0 },
})
motions.miracle = {
	keys = {
		k(0.2, merge(PRAYING, { waist = { -16, 0, 0 } }), "out"),
		k(0.4, MIRACLE_RAISED, "inOut"),
		k(
			0.5,
			merge(MIRACLE_RAISED, {
				root = { 0, 0, 0, -1.27 },
				rShoulder = { 163, 0, 32 },
				lShoulder = { 163, 0, -32 },
				waist = { 18, 0, 0 },
			}),
			"inOut"
		),
		k(0.6, MIRACLE_RAISED, "inOut"),
		k(
			0.7,
			merge(crouch(0.3), {
				root = { 0, 0, 0, -0.27 },
				rShoulder = { 150, 10, 20 },
				rElbow = { 15, 0, 0 },
				rWrist = { -20, 0, 0 },
				lShoulder = { 150, -10, -20 },
				lElbow = { 15, 0, 0 },
				lWrist = { -20, 0, 0 },
				waist = { 12, 0, 0 },
			}),
			"in"
		),
		k(
			0.82,
			merge(stepIn(0.5), {
				root = { 0, 0, 0, -0.08 },
				rShoulder = { 88, 22, 0 },
				rElbow = { 8, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 88, -22, 0 },
				lElbow = { 8, 0, 0 },
				lWrist = { -40, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"out"
		),
		k(
			0.95,
			merge(stepIn(0.4), {
				root = { 0, 0, 0, -0.06 },
				rShoulder = { 80, 22, 0 },
				rElbow = { 12, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { 80, -22, 0 },
				lElbow = { 12, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	loop = { from = 0.4, to = 0.6 },
}
-- Consecrate: a small dip with the mace at the chest, the mace swung up in both hands with the body rising on the toes,
-- then driven head down into the ground at the feet in a deep crouch at the hit (0.25); the Cleric stays down leaning
-- on the haft, breathing, while the waves of light run out, then rises.
local CONSECRATE_DOWN: Pose = merge(crouch(1), {
	rShoulder = { 40, 20, -10 },
	rElbow = { 20, 0, 0 },
	rWrist = { 40, 0, 0 },
	lShoulder = { 40, -20, 10 },
	lElbow = { 25, 0, 0 },
	waist = { -32, 0, 0 },
})
motions.consecrate = {
	keys = {
		k(
			0.06,
			merge(crouch(0.25), {
				root = { -2, 0, 0, -0.22 },
				rShoulder = { 70, 25, 10 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 70, -25, 20 },
				lElbow = { 70, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"out"
		),
		k(0.16, merge(STAND, OVERHEAD, { root = { 5, 0, 0, 0.3 }, waist = { 16, 0, 0 } }), "out"),
		k(0.25, CONSECRATE_DOWN, "in"),
		k(0.32, merge(CONSECRATE_DOWN, { root = { -6, 0, 0, -0.98 }, waist = { -36, 0, 0 } }), "snap"),
		k(0.55, merge(CONSECRATE_DOWN, { root = { -3, 0, 0, -0.86 }, waist = { -28, 0, 0 } }), "inOut"),
		k(0.75, CONSECRATE_DOWN, "inOut"),
		k(
			0.95,
			merge(crouch(0.3), { rShoulder = { 30, 10, 0 }, lShoulder = { 30, -10, 0 }, waist = { -8, 0, 0 } }),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.25,
	trail = { from = 0.1, to = 0.28 },
}
-- Holy Chains: the left arm wound across the body with the weight back (the links gathering), flung at the target like
-- a whip in a lunge at the hit (0.25), then the fist yanked back to the hip with the body leaning away on the back leg,
-- the chain pulled tight and held straining.
motions.holyChains = {
	keys = {
		k(
			0.12,
			merge(loadBack(0.6), {
				root = { 2, -10, 0, -0.21 },
				lShoulder = { 62, -60, 0 },
				lElbow = { 100, 0, 0 },
				rShoulder = { 40, 20, 0 },
				rElbow = { 80, 0, 0 },
				waist = { -4, -32, 0 },
			}),
			"out"
		),
		k(
			0.25,
			merge(lunge(0.7), {
				root = { -8, 8, 0, -0.35 },
				lShoulder = { 102, 10, -10 },
				lElbow = { 0, 0, 0 },
				lWrist = { 30, 0, 0 },
				rShoulder = { 15, 0, 22 },
				rElbow = { 50, 0, 0 },
				waist = { -10, 22, 0 },
			}),
			"in"
		),
		k(
			0.31,
			merge(lunge(0.75), {
				root = { -9, 9, 0, -0.38 },
				lShoulder = { 98, 12, -10 },
				lElbow = { 2, 0, 0 },
				lWrist = { 40, 0, 0 },
				rShoulder = { 12, 0, 24 },
				rElbow = { 48, 0, 0 },
				waist = { -11, 24, 0 },
			}),
			"out"
		),
		k(
			0.42,
			merge(loadBack(1), {
				root = { 8, -6, 0, -0.3 },
				lShoulder = { 25, 0, -30 },
				lElbow = { 85, 0, 0 },
				lWrist = { 20, 0, 0 },
				rShoulder = { 30, 0, 22 },
				rElbow = { 60, 0, 0 },
				waist = { 14, -12, 0 },
			}),
			"back"
		),
		k(
			0.55,
			merge(loadBack(0.9), {
				root = { 7, -6, 0, -0.3 },
				lShoulder = { 28, 0, -28 },
				lElbow = { 80, 0, 0 },
				lWrist = { 20, 0, 0 },
				rShoulder = { 28, 0, 20 },
				rElbow = { 60, 0, 0 },
				waist = { 12, -10, 0 },
			}),
			"inOut"
		),
		k(
			0.7,
			merge(STAND, {
				lShoulder = { 30, 0, -22 },
				lElbow = { 60, 0, 0 },
				rShoulder = { 22, 0, 15 },
				rElbow = { 45, 0, 0 },
				waist = { 6, -4, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0.25,
}
-- Holy Nova: crouched and curled round the fists at the chest (the light drawn in), sinking lower, then the burst at the
-- hit (0.3): the body leaves the ground with the arms and legs flung wide in a star and the chest open, then lands softly
-- on bent knees.
motions.holyNova = {
	keys = {
		k(
			0.14,
			merge(crouch(0.6), {
				root = { -6, 0, 0, -0.54 },
				rShoulder = { 70, 55, 0 },
				rElbow = { 130, 0, 0 },
				lShoulder = { 70, -55, 0 },
				lElbow = { 130, 0, 0 },
				waist = { -22, 0, 0 },
			}),
			"out"
		),
		k(
			0.24,
			merge(crouch(0.75), {
				root = { -8, 0, 0, -0.68 },
				rShoulder = { 66, 58, 0 },
				rElbow = { 138, 0, 0 },
				lShoulder = { 66, -58, 0 },
				lElbow = { 138, 0, 0 },
				waist = { -26, 0, 0 },
			}),
			"inOut"
		),
		k(
			0.3,
			merge(air(0.7, 0.2), {
				root = { 6, 0, 0, 0.7 },
				rShoulder = { 70, 0, 115 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 70, 0, -115 },
				lElbow = { 5, 0, 0 },
				waist = { 16, 0, 0 },
				rHip = { 0, 0, 20 },
				lHip = { 0, 0, -20 },
			}),
			"snap"
		),
		k(
			0.4,
			merge(air(0.5, 0.2), {
				root = { 5, 0, 0, 0.5 },
				rShoulder = { 60, 0, 108 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 60, 0, -108 },
				lElbow = { 8, 0, 0 },
				waist = { 12, 0, 0 },
				rHip = { 0, 0, 14 },
				lHip = { 0, 0, -14 },
			}),
			"out"
		),
		k(
			0.52,
			merge(crouch(0.45), {
				root = { -3, 0, 0, -0.4 },
				rShoulder = { 35, 0, 50 },
				rElbow = { 12, 0, 0 },
				lShoulder = { 35, 0, -50 },
				lElbow = { 12, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"in"
		),
		k(
			0.64,
			merge(crouch(0.2), {
				root = { 0, 0, 0, -0.18 },
				rShoulder = { 28, 0, 40 },
				rElbow = { 14, 0, 0 },
				lShoulder = { 28, 0, -40 },
				lElbow = { 14, 0, 0 },
				waist = { -2, 0, 0 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.3,
}
-- Rebuke: the mace pulled back to the right hip in both hands with the body turned away and the weight back, then
-- shoved straight ahead like a ram in a long lunge at the hit (0.2), the shoulders following through; the push holds a
-- breath.
motions.rebuke = {
	keys = {
		k(
			0.1,
			merge(loadBack(0.9), {
				root = { 2, -12, 0, -0.32 },
				rShoulder = { -15, 0, 20 },
				rElbow = { 85, 0, 0 },
				lShoulder = { 35, -45, 20 },
				lElbow = { 80, 0, 0 },
				waist = { -6, -35, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(lunge(1), {
				root = { -12, 6, 0, -0.5 },
				rShoulder = { 90, 10, 0 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 90, -10, 0 },
				lElbow = { 12, 0, 0 },
				waist = { -14, 12, 0 },
			}),
			"in"
		),
		k(
			0.28,
			merge(lunge(1.05), {
				root = { -14, 8, 0, -0.54 },
				rShoulder = { 94, 12, 0 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 94, -12, 0 },
				lElbow = { 8, 0, 0 },
				waist = { -18, 14, 0 },
			}),
			"back"
		),
		k(
			0.45,
			merge(lunge(0.5), {
				root = { -5, 3, 0, -0.25 },
				rShoulder = { 60, 10, 0 },
				rElbow = { 30, 0, 0 },
				lShoulder = { 60, -10, 0 },
				lElbow = { 35, 0, 0 },
				waist = { -8, 6, 0 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.2,
}

-- drzewka 2.0 Mag (Runist): the rune skills borrow the Mage's motions (Frost Nova's slam, Ice Barrier's shield)
motions.weaveRune = table.clone(motions.frostNova)
motions.sealCage = table.clone(motions.frostNova)
motions.wovenShields = table.clone(motions.iceBarrier)

SkillMotions.motions = motions

function SkillMotions.get(skillId: string): Motion?
	return motions[skillId]
end

-- Seconds from the cast until the blow lands (the server delays the damage by it; at most MAX_HIT).
function SkillMotions.hitDelay(skillId: string): number
	local m = motions[skillId]
	if not m then
		return 0
	end
	return math.clamp(m.hit or m.release or 0, 0, SkillMotions.MAX_HIT)
end

return SkillMotions
