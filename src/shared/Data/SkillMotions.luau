--!strict
-- Skill animations of characters (S28, DESIGN §14): one procedural motion per active skill, played by
-- AnimationController through Logic/SkillPose (Motor6D.Transform over the default animation, like the S22 attack
-- poses). Same joint frame as Data/AttackMotions — degrees, CFrame.fromEulerAnglesYXZ(x, y, z) in the torso frame:
--   arms (rShoulder, rElbow, rWrist, lShoulder, lElbow, lWrist): z tilts the hanging limb sideways (+ towards the
--     character's right), x lifts it forward / up, y turns the lifted limb to the left; elbows / wrists bend with +x;
--   waist: + x leans back, + y turns the upper body left;
--   root (whole body, the RootJoint; HumanoidRootPart is not moved): { pitch (+ leans back), yaw (+ left), roll,
--     lift in studs } — a visual jump or crouch only, the physics body stays where it is;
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

-- Mighty Strike: the blade raised high over the right shoulder (weight on the back leg), a lunge and a heavy diagonal
-- cut: the arm crosses the shoulder line exactly at the hit (0.3), the blade runs on low to the left hip and bounces back
-- a little. S114: a two-handed weapon (slash2h) holds the hilt with both hands and winds up a little longer.
local MIGHTY_WINDUP: Pose = {
	root = { 4, -8, 0, -0.25 },
	rHip = { 8, 0, 4 },
	lHip = { -14, 0, -4 },
	rKnee = { 18 },
	lKnee = { 30 },
	rShoulder = { 170, 0, 25 },
	rElbow = { 60, 0, 0 },
	rWrist = { -20, 0, 0 },
	lShoulder = { 40, 0, -15 },
	waist = { 10, -18, 0 },
}
local MIGHTY_CUT: Pose = merge(lunge(0.9), {
	rShoulder = { 95, 0, -12 },
	rElbow = { 10, 0, 0 },
	rWrist = { 10, 0, 0 },
	lShoulder = { 0, 0, -12 },
	waist = { -10, 14, 0 },
})
local MIGHTY_LOW: Pose = merge(lunge(1), {
	rShoulder = { 20, 0, -40 },
	rElbow = { 4, 0, 0 },
	rWrist = { 22, 0, 0 },
	lShoulder = { -10, 0, -10 },
	waist = { -15, 24, 0 },
})
local MIGHTY_BOUNCE: Pose =
	merge(lunge(1), { rShoulder = { 28, 0, -30 }, rWrist = { 12, 0, 0 }, waist = { -12, 18, 0 } })
-- The left hand on the hilt of a two-handed weapon (S114 variant): the left arm follows the right one.
local function twoHanded(pose: Pose, left: { number }, elbow: number): Pose
	return merge(pose, { lShoulder = left, lElbow = { elbow, 0, 0 } })
end
motions.mightyStrike = {
	keys = {
		k(0.22, MIGHTY_WINDUP, "out"),
		k(0.3, MIGHTY_CUT, "in"),
		k(0.4, MIGHTY_LOW, "out"),
		k(0.46, MIGHTY_BOUNCE),
	},
	recover = 0.3,
	hit = 0.3,
	trail = { from = 0.2, to = 0.4 },
	variants = {
		variant({
			weapon = "slash2h",
			keys = {
				k(0.25, twoHanded(MIGHTY_WINDUP, { 158, 0, 34 }, 70), "out"),
				k(0.3, twoHanded(MIGHTY_CUT, { 88, 0, 14 }, 30), "in"),
				k(0.4, twoHanded(MIGHTY_LOW, { 26, 0, -14 }, 12), "out"),
				k(0.46, twoHanded(MIGHTY_BOUNCE, { 32, 0, -8 }, 14)),
			},
			trail = { from = 0.24, to = 0.4 },
		}),
	},
}

-- Battle Cry: weapon raised, the body arched back, a roar.
motions.battleCry = {
	keys = {
		k(
			0.12,
			merge(crouch(0.35), {
				rShoulder = { -25, 0, 20 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 20, 0, -20 },
				lElbow = { 80, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"out"
		), -- walka-wk: the breath drawn in, the weapon low
		k(0.25, ROAR, "out"),
		k(
			0.75,
			merge(STAND, {
				rShoulder = { 178, 0, 14 },
				rElbow = { 6, 0, 0 },
				lShoulder = { 70, 0, -55 },
				lElbow = { 85, 0, 0 },
				waist = { 22, 0, 0 },
				root = { 8, 0, 0, 0.2 },
			})
		),
	},
	recover = 0.3,
	hit = 0.3,
	lock = true,
}

-- Charge: bent forward running at the target (the server moves the body at 0.15), a shoulder bash at the end. S114:
-- the server deals the damage 0.15 s after the event (Movement.charge), so the bash peaks at 0.30 (the run held to
-- 0.27); the hit stays 0.15 (the event).
local BASH: Pose = {
	root = { -18, -28, 0, -0.2 },
	waist = { -6, -25, 0 },
	lShoulder = { 70, 30, -40 },
	lElbow = { 100, 0, 0 },
	rShoulder = { -20, 0, 20 },
	rElbow = { 30, 0, 0 },
	rHip = { 20, 0, 0 },
	lHip = { 10, 0, 0 },
	rKnee = { 25 },
	lKnee = { 30 },
}
motions.charge = {
	keys = {
		k(0.12, CHARGE_RUN, "out"),
		k(0.27, merge(CHARGE_RUN, { root = { -24, -8, 0, -0.35 }, waist = { -12, -10, 0 } })),
		k(0.3, BASH, "in"),
		k(0.4, merge(BASH, { root = { -8, -18, 0, -0.1 }, waist = { 0, -16, 0 }, lShoulder = { 55, 25, -30 } }), "out"),
	},
	recover = 0.3,
	hit = 0.15,
}

-- Blade Whirl: the blade out to the side, turns of the body in a low stance. S114: the blade (right arm out to the
-- right) passes the front (turn 90°) at every server wave (0.18 / 0.38 / 0.58, `interval` 0.2), one turn per wave,
-- easing out to a stop at a whole number of turns minus the 20° of the wind-up. Variants: 4 waves (10B, the 4th at
-- 0.78), walking (5A castMove: arms and turns only, the default animation walks the legs), two-handed (slash2h).
local WHIRL_STEP = 0.2 -- seconds between two waves (Data/Skills/Warrior bladeWhirl interval)
local function whirl(waves: number, legs: boolean, twoHands: boolean): { Key }
	local function at(yaw: number): Pose
		local pose: Pose = {
			rShoulder = { 10, 0, 92 },
			rElbow = { 5, 0, 0 },
			rWrist = { 0, 0, 0 },
			lShoulder = if twoHands then { 40, 60, 0 } else { 10, 0, -70 },
			lElbow = if twoHands then { 70, 0, 0 } else { 20, 0, 0 },
			waist = { -6, -25, 0 },
			root = { 0, yaw, 0, if legs then -0.35 else 0 },
		}
		return if legs then merge(crouch(0.35), pose) else pose
	end
	local keys = { k(0.1, at(-20), "out") }
	for wave = 1, waves do
		table.insert(
			keys,
			k(0.18 + (wave - 1) * WHIRL_STEP, at(90 + 360 * (wave - 1)), if wave == 1 then "in" else "linear")
		)
	end
	local last = 0.18 + (waves - 1) * WHIRL_STEP
	table.insert(keys, k(last + 0.12, at(360 * waves - 20), "out"))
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

-- Cleave: a wide two-handed horizontal sweep from left to right (the Berserker's two-handed weapon is the base). S114:
-- the blade crosses the middle of the cone exactly at the hit (0.27), runs on to the right and slows (0.36).
motions.cleave = {
	keys = {
		k(
			0.2,
			merge(STAND, {
				rShoulder = { 85, 65, 0 },
				rElbow = { 35, 0, 0 },
				lShoulder = { 80, 55, 0 },
				lElbow = { 45, 0, 0 },
				waist = { 0, 38, 0 },
				root = { 0, 10, 0, -0.2 },
			}),
			"out"
		),
		k(
			0.27,
			merge(lunge(0.4), {
				rShoulder = { 88, -8, 0 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 84, 2, 0 },
				lElbow = { 22, 0, 0 },
				waist = { -2, 0, 0 },
				root = { -2, 0, 0, -0.25 },
			}),
			"in"
		),
		k(
			0.36,
			merge(lunge(0.6), {
				rShoulder = { 82, -88, 0 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 76, -70, 0 },
				lElbow = { 20, 0, 0 },
				waist = { -4, -44, 0 },
				root = { -4, -12, 0, -0.3 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.27,
	trail = { from = 0.18, to = 0.36 },
}

-- Taunt: a breath in (S114: the upper body draws back for 0.1 s), then the arms thrown wide, chest out, a challenge
-- peaking at the hit (0.2).
motions.taunt = {
	keys = {
		k(
			0.1,
			merge(STAND, {
				rShoulder = { 35, 0, 30 },
				rElbow = { 50, 0, 0 },
				lShoulder = { 35, 0, -30 },
				lElbow = { 50, 0, 0 },
				waist = { -6, 0, 0 },
				root = { -3, 0, 0, -0.1 },
			}),
			"out"
		),
		k(
			0.2,
			merge(STAND, {
				rShoulder = { 20, 0, 100 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 20, 0, -100 },
				lElbow = { 20, 0, 0 },
				waist = { 16, 0, 0 },
				root = { 4, 0, 0, 0 },
			}),
			"in"
		),
		k(
			0.55,
			merge(STAND, {
				rShoulder = { 30, 0, 95 },
				lShoulder = { 30, 0, -95 },
				waist = { 20, 0, 0 },
			})
		),
	},
	recover = 0.3,
	hit = 0.2,
	lock = true,
}

-- Earthquake: crouch, a jump with the weapon over the head, a two-handed blow into the ground.
motions.earthquake = {
	keys = {
		k(
			0.16,
			merge(crouch(0.9), { rShoulder = { -30, 0, 10 }, lShoulder = { -30, 0, -10 }, waist = { -12, 0, 0 } }),
			"out"
		),
		k(0.36, merge(air(2.4), OVERHEAD, { waist = { 12, 0, 0 } }), "out"),
		k(0.48, merge(crouch(1.1), SLAMMED, { waist = { -28, 0, 0 }, root = { -12, 0, 0, -1 } }), "in"),
		k(0.62, merge(crouch(0.9), SLAMMED, { waist = { -24, 0, 0 }, root = { -10, 0, 0, -0.8 } })),
	},
	recover = 0.35,
	hit = 0.48,
	land = 0.48,
	lock = true,
	trail = { from = 0.36, to = 0.5 },
}

-- Bloodlust: hunched, fists clenched, then a roar with the arms out.
motions.bloodlust = {
	keys = {
		k(0.16, HUNCH, "out"),
		k(
			0.4,
			merge(STAND, {
				waist = { 26, 0, 0 },
				root = { 8, 0, 0, 0.2 },
				rShoulder = { 30, 0, 75 },
				rElbow = { 40, 0, 0 },
				lShoulder = { 30, 0, -75 },
				lElbow = { 40, 0, 0 },
			}),
			"out"
		),
		k(0.7, merge(STAND, { waist = { 22, 0, 0 }, rShoulder = { 25, 0, 70 }, lShoulder = { 25, 0, -70 } })),
	},
	recover = 0.3,
	hit = 0.4,
	lock = true,
}

-- Crushing Blow: both hands over the head, a hop forward and a crushing smash.
motions.crushingBlow = {
	keys = {
		k(0.28, merge(air(0.6, 0.4), OVERHEAD, { waist = { 15, 0, 0 }, root = { 8, 0, 0, 0.6 } }), "out"),
		k(0.4, merge(lunge(1.1), SLAMMED, { waist = { -30, 0, 0 }, root = { -15, 0, 0, -0.6 } }), "in"),
		k(0.55, merge(lunge(1), SLAMMED, { waist = { -26, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.4,
	trail = { from = 0.28, to = 0.42 },
}

-- Last Bastion: a low guard, shield arm forward, the weapon held back.
motions.lastBastion = {
	keys = {
		k(
			0.07,
			merge(STAND, {
				lShoulder = { 60, 10, -10 },
				lElbow = { 60, 0, 0 },
				rShoulder = { 40, 0, 20 },
				rElbow = { 50, 0, 0 },
				waist = { 6, 0, 0 },
				root = { 4, 0, 0, 0.15 },
			}),
			"out"
		), -- walka-wk: a rise before dropping into the guard
		k(
			0.18,
			merge(crouch(0.45), {
				lShoulder = { 85, 10, -20 },
				lElbow = { 70, 0, 0 },
				rShoulder = { 20, 0, 30 },
				rElbow = { 65, 0, 0 },
				waist = { -8, 10, 0 },
			}),
			"out"
		),
		k(0.8, GUARD),
	},
	recover = 0.3,
	hit = 0.18,
}

-- S74 (ROZWOJ 14.2): the six path skills, from the poses above.
-- Intercept: the Charge sprint to the ally (the server moves the body at the hit), ending in the guard.
motions.intercept = {
	keys = { k(0.12, CHARGE_RUN, "out"), k(0.26, GUARD, "in"), k(0.7, GUARD) },
	recover = 0.3,
	hit = 0.15,
}

-- Shield Wall: the guard, the shield raised, then its edge driven into the ground in a crouch.
local WALL_DOWN: Pose = merge(crouch(0.6), {
	lShoulder = { 35, 10, -14 },
	lElbow = { 10, 0, 0 },
	rShoulder = { 25, 0, 30 },
	rElbow = { 65, 0, 0 },
	waist = { -26, 10, 0 },
	root = { -10, 0, 0, -0.6 },
})
motions.shieldWall = {
	keys = {
		k(0.18, GUARD, "out"),
		k(
			0.34,
			merge(crouch(0.6), {
				lShoulder = { 125, 10, -18 },
				lElbow = { 35, 0, 0 },
				rShoulder = { 30, 0, 30 },
				rElbow = { 65, 0, 0 },
				waist = { 8, 10, 0 },
			}),
			"out"
		),
		k(0.46, WALL_DOWN, "in"),
		k(0.9, WALL_DOWN),
	},
	recover = 0.35,
	hit = 0.46,
	lock = true,
}

-- Rend: a two-handed swing over the head, a lunge and a diagonal cut down.
motions.rend = {
	keys = {
		k(0.2, merge(STAND, OVERHEAD, { waist = { 14, -10, 0 } }), "out"),
		k(0.32, merge(lunge(1), SLAMMED, { waist = { -24, 20, 0 }, root = { -10, 0, 0, -0.5 } }), "in"),
		k(0.46, merge(lunge(1), SLAMMED, { waist = { -20, 16, 0 } })),
	},
	recover = 0.3,
	hit = 0.32,
	trail = { from = 0.18, to = 0.36 },
}

-- Carnage: the Bloodlust hunch, then a roar with the weapon raised over the head in a wide stance (S114: unlike
-- Bloodlust the weapon goes up and the feet apart; the roar peaks at the hit, 0.4).
local WIDE: Pose = { rHip = { 0, 0, 16 }, lHip = { 0, 0, -16 } }
motions.carnage = {
	keys = {
		k(0.16, HUNCH, "out"),
		k(0.4, merge(STAND, OVERHEAD, WIDE, { waist = { 24, 0, 0 }, root = { 8, 0, 0, 0.1 } }), "out"),
		k(0.75, merge(STAND, OVERHEAD, WIDE, { waist = { 20, 0, 0 }, root = { 0, 0, 0, -0.1 } })),
	},
	recover = 0.3,
	hit = 0.4,
	lock = true,
}

-- War Banner: the haft raised, a kneel and the banner planted (Earthquake without the jump).
motions.warBanner = {
	keys = {
		k(0.18, merge(STAND, OVERHEAD, { waist = { 10, 0, 0 } }), "out"),
		k(0.4, merge(crouch(0.5), SLAMMED, { waist = { -24, 0, 0 }, root = { -8, 0, 0, -0.45 } }), "in"),
		k(0.7, merge(crouch(0.5), SLAMMED, { waist = { -18, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.4,
	lock = true,
}

-- Order to Advance: the Battle Cry roar, then a two-handed blow into the ground.
motions.advanceOrder = {
	keys = {
		k(0.22, ROAR, "out"),
		k(0.4, merge(STAND, OVERHEAD, { waist = { 14, 0, 0 }, root = { 4, 0, 0, 0.1 } }), "inOut"),
		k(0.54, merge(crouch(0.8), SLAMMED, { waist = { -26, 0, 0 }, root = { -10, 0, 0, -0.7 } }), "in"),
		k(0.8, merge(crouch(0.7), SLAMMED, { waist = { -20, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.54,
	lock = true,
}

-- Titan's Wrath: three leaping blows, each landing with a wave (the server's waves 0.45 s apart).
local function leap(base: number, yaw: number): { Key }
	return {
		k(
			base + 0.07,
			merge(crouch(0.8), { rShoulder = { -20, 0, 10 }, lShoulder = { -20, 0, -10 }, root = { 0, yaw, 0, -0.7 } }),
			"out"
		),
		k(base + 0.2, merge(air(1.8), OVERHEAD, { waist = { 10, 0, 0 }, root = { 0, yaw, 0, 1.8 } }), "out"),
		k(base + 0.3, merge(crouch(1), SLAMMED, { waist = { -26, 0, 0 }, root = { -10, yaw, 0, -0.9 } }), "in"),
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
	table.insert(keys, k(last + 0.25, merge(crouch(0.8), SLAMMED, { waist = { -20, 0, 0 } })))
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

-- S143 (DESIGN-18 §6.2): the Warrior pools' new skills from the poses above (the same rule as S140-S142); the look
-- apart is their SkillVfx. A full motion pass comes with W03-W07.
-- Shield Sweep: from the guard the shield arm sweeps from right to left across the cone; the shield's face crosses the
-- middle at the hit (0.24).
motions.shieldSweep = {
	keys = {
		k(0.14, merge(GUARD, { lShoulder = { 82, 70, -14 }, lElbow = { 40, 0, 0 }, waist = { -6, 32, 0 } }), "out"),
		k(
			0.24,
			merge(lunge(0.5), {
				lShoulder = { 88, 0, -10 },
				lElbow = { 18, 0, 0 },
				rShoulder = { 22, 0, 30 },
				rElbow = { 65, 0, 0 },
				waist = { -4, 0, 0 },
			}),
			"in"
		),
		k(
			0.36,
			merge(lunge(0.6), {
				lShoulder = { 80, -70, -10 },
				lElbow = { 14, 0, 0 },
				rShoulder = { 22, 0, 30 },
				rElbow = { 65, 0, 0 },
				waist = { -6, -34, 0 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.24,
}
-- Shield Bash: the guard, then the shield driven straight into the target's face with a short lunge (hit 0.22).
local BASH_OUT: Pose = merge(lunge(0.8), {
	lShoulder = { 96, 0, -4 },
	lElbow = { 4, 0, 0 },
	rShoulder = { 20, 0, 30 },
	rElbow = { 65, 0, 0 },
	waist = { -12, -16, 0 },
	root = { -6, -12, 0, -0.2 },
})
motions.shieldBash = {
	keys = { k(0.12, GUARD, "out"), k(0.22, BASH_OUT, "in"), k(0.42, merge(GUARD, { waist = { -8, 0, 0 } })) },
	recover = 0.3,
	hit = 0.22,
}
-- Vindicate: Mighty Strike's diagonal cut with the shield held up in the guard (the left arm stays on the shield).
local SHIELD_UP: Pose = { lShoulder = { 85, 10, -20 }, lElbow = { 70, 0, 0 } }
motions.vindicate = {
	keys = {
		k(0.22, merge(MIGHTY_WINDUP, SHIELD_UP), "out"),
		k(0.3, merge(MIGHTY_CUT, SHIELD_UP), "in"),
		k(0.4, merge(MIGHTY_LOW, SHIELD_UP), "out"),
		k(0.46, merge(MIGHTY_BOUNCE, SHIELD_UP)),
	},
	recover = 0.3,
	hit = 0.3,
	trail = { from = 0.2, to = 0.4 },
}
-- Brutal Strike: Mighty Strike's two-handed variant (both hands on the hilt, a longer wind-up).
motions.brutalStrike = {
	keys = {
		k(0.25, twoHanded(MIGHTY_WINDUP, { 158, 0, 34 }, 70), "out"),
		k(0.3, twoHanded(MIGHTY_CUT, { 88, 0, 14 }, 30), "in"),
		k(0.4, twoHanded(MIGHTY_LOW, { 26, 0, -14 }, 12), "out"),
		k(0.46, twoHanded(MIGHTY_BOUNCE, { 32, 0, -8 }, 14)),
	},
	recover = 0.3,
	hit = 0.3,
	trail = { from = 0.24, to = 0.4 },
}
-- Sunder: the weapon over the head turned to the right, a heavy slanting blow down across the target's armour (0.32).
motions.sunder = {
	keys = {
		k(0.2, merge(STAND, OVERHEAD, { waist = { 10, 26, 0 } }), "out"),
		k(0.32, merge(lunge(0.9), SLAMMED, { waist = { -20, -26, 0 }, root = { -8, -20, 0, -0.4 } }), "in"),
		k(0.46, merge(lunge(0.9), SLAMMED, { waist = { -16, -20, 0 } })),
	},
	recover = 0.3,
	hit = 0.32,
	trail = { from = 0.18, to = 0.36 },
}
-- War Stomp: the right knee pulled up with the arms out, the foot stamped down in a crouch (the ground shakes at 0.3).
motions.warStomp = {
	keys = {
		k(
			0.15,
			merge(STAND, {
				rHip = { 62, 0, 0 },
				rKnee = { 72 },
				waist = { 8, 0, 0 },
				rShoulder = { 40, 0, 45 },
				lShoulder = { 40, 0, -45 },
			}),
			"out"
		),
		k(
			0.3,
			merge(crouch(0.6), {
				rHip = { 12, 0, 0 },
				rKnee = { 22 },
				rShoulder = { 20, 0, 55 },
				lShoulder = { 20, 0, -55 },
				waist = { -14, 0, 0 },
			}),
			"in"
		),
		k(0.6, merge(crouch(0.5), { rShoulder = { 18, 0, 50 }, lShoulder = { 18, 0, -50 }, waist = { -10, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.3,
	lock = true,
}
-- Execute: the two-handed weapon raised high behind the head, a deep lunge and a chop straight down (0.4).
motions.execute = {
	keys = {
		k(0.28, merge(STAND, OVERHEAD, { waist = { 20, 0, 0 }, root = { 6, 0, 0, 0.2 } }), "out"),
		k(0.4, merge(lunge(1.2), SLAMMED, { waist = { -36, 0, 0 }, root = { -16, 0, 0, -0.7 } }), "in"),
		k(0.56, merge(lunge(1.1), SLAMMED, { waist = { -30, 0, 0 } })),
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
				rShoulder = { 12, 30, 30 },
				rElbow = { 110, 0, 0 },
				lShoulder = { 30, 60, 0 },
				lElbow = { 110, 0, 0 },
				waist = { 0, -38, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(crouch(0.45), {
				root = { 0, -10, 0, -0.4 },
				rShoulder = { 40, 25, 15 },
				rElbow = { 75, 0, 0 },
				lShoulder = { 45, 45, 0 },
				lElbow = { 75, 0, 0 },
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

-- Holy Strike: the mace raised high and brought down in a half lunge at the hit (0.25), the left palm opening towards
-- the target (S114), the mace running on low.
motions.holyStrike = {
	keys = {
		k(
			0.18,
			merge(
				STAND,
				{ rShoulder = { 168, 0, 15 }, rElbow = { 50, 0, 0 }, lShoulder = { 30, 0, -15 }, waist = { 10, -8, 0 } }
			),
			"out"
		),
		k(
			0.25,
			merge(lunge(0.5), {
				rShoulder = { 45, 0, -10 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 75, 0, -8 },
				lElbow = { 8, 0, 0 },
				lWrist = { -40, 0, 0 },
				waist = { -14, 8, 0 },
			}),
			"in"
		),
		k(
			0.33,
			merge(lunge(0.5), {
				rShoulder = { 22, 0, -14 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 80, 0, -8 },
				lElbow = { 6, 0, 0 },
				lWrist = { -45, 0, 0 },
				waist = { -16, 8, 0 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.25,
	trail = { from = 0.16, to = 0.3 },
}

-- Heal: the left hand stretched out towards the ally, the mace at the chest, a step towards the ally (S114).
motions.heal = {
	keys = {
		k(
			0.1,
			merge(crouch(0.2), {
				lShoulder = { 40, -30, 0 },
				lElbow = { 110, 0, 0 },
				rShoulder = { 40, 40, 0 },
				rElbow = { 100, 0, 0 },
				waist = { -6, -8, 0 },
			}),
			"out"
		), -- walka-wk: the hand gathers the light at the chest
		k(
			0.22,
			merge(lunge(0.3), {
				lShoulder = { 95, 10, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -30, 0, 0 },
				rShoulder = { 45, 40, 0 },
				rElbow = { 100, 0, 0 },
				waist = { 0, 10, 0 },
			}),
			"out"
		),
		k(
			0.5,
			merge(lunge(0.25), {
				lShoulder = { 100, 10, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -35, 0, 0 },
				rShoulder = { 45, 40, 0 },
				rElbow = { 100, 0, 0 },
				waist = { 2, 10, 0 },
			})
		),
	},
	recover = 0.25,
	hit = 0.25,
}

-- Renew: hands cupped low, then lifted as if pouring.
motions.renew = {
	keys = {
		k(
			0.08,
			merge(crouch(0.3), {
				rShoulder = { 20, 25, 0 },
				rElbow = { 70, 0, 0 },
				lShoulder = { 20, -25, 0 },
				lElbow = { 70, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		), -- walka-wk: a dip before the lift
		k(0.18, {
			rShoulder = { 40, 25, 0 },
			rElbow = { 80, 0, 0 },
			lShoulder = { 40, -25, 0 },
			lElbow = { 80, 0, 0 },
			waist = { -8, 0, 0 },
		}, "out"),
		k(0.4, {
			rShoulder = { 115, 20, 0 },
			rElbow = { 30, 0, 0 },
			lShoulder = { 115, -20, 0 },
			lElbow = { 30, 0, 0 },
			waist = { 8, 0, 0 },
		}, "inOut"),
		k(0.55, {
			rShoulder = { 128, 25, 0 },
			rElbow = { 20, 0, 0 },
			lShoulder = { 128, -25, 0 },
			lElbow = { 20, 0, 0 },
			waist = { 12, 0, 0 },
		}, "out"), -- walka-wk: the pour runs on
	},
	recover = 0.3,
	hit = 0.35,
}

-- Radiance: the mace raised high, the chest opened to the light.
motions.radiance = {
	keys = {
		k(
			0.2,
			merge(
				STAND,
				{ rShoulder = { 176, 0, 12 }, rElbow = { 10, 0, 0 }, lShoulder = { 40, 0, -60 }, waist = { 12, 0, 0 } }
			),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				rShoulder = { 178, 0, 15 },
				lShoulder = { 30, 0, -80 },
				waist = { 18, 0, 0 },
				root = { 5, 0, 0, 0.3 },
			}),
			"out"
		),
		k(0.42, merge(STAND, { rShoulder = { 172, 0, 14 }, lShoulder = { 34, 0, -72 }, waist = { 14, 0, 0 } })),
	},
	recover = 0.3,
	hit = 0.3,
}

-- Circle of Light: one slow turn of the body with the arms spread low (the mace in one hand), the circle growing as it
-- turns. S114: low open arms, unlike Wheel of Fortune (both hands over the head).
motions.circleOfLight = {
	keys = {
		k(
			0.15,
			merge(
				STAND,
				{ rShoulder = { 30, 0, 72 }, rElbow = { 12, 0, 0 }, lShoulder = { 30, 0, -72 }, waist = { 6, 0, 0 } }
			),
			"out"
		),
		k(
			0.6,
			merge(STAND, {
				rShoulder = { 40, 0, 78 },
				rElbow = { 8, 0, 0 },
				lShoulder = { 40, 0, -78 },
				waist = { 8, 0, 0 },
				root = { 0, 360, 0, 0.2 },
			}),
			"inOut"
		),
	},
	recover = 0.25,
	hit = 0.5,
	lock = true,
}

-- Purify: hands crossed at the chest, then thrown open.
motions.purify = {
	keys = {
		k(0.18, {
			rShoulder = { 70, 60, 0 },
			rElbow = { 110, 0, 0 },
			lShoulder = { 70, -60, 0 },
			lElbow = { 110, 0, 0 },
			waist = { -6, 0, 0 },
		}, "out"),
		k(0.3, {
			rShoulder = { 60, 0, 85 },
			rElbow = { 10, 0, 0 },
			lShoulder = { 60, 0, -85 },
			lElbow = { 10, 0, 0 },
			waist = { 10, 0, 0 },
		}, "out"),
		k(0.42, {
			rShoulder = { 70, -10, 98 },
			rElbow = { 6, 0, 0 },
			lShoulder = { 70, 10, -98 },
			lElbow = { 6, 0, 0 },
			waist = { 16, 0, 0 },
		}, "out"), -- walka-wk: the arms fly on
	},
	recover = 0.3,
	hit = 0.3,
}

-- Aura of Endurance: arms raised slowly, slightly apart, the head lifted.
motions.auraOfEndurance = {
	keys = {
		k(
			0.14,
			merge(crouch(0.3), {
				rShoulder = { 25, 30, 0 },
				rElbow = { 60, 0, 0 },
				lShoulder = { 25, -30, 0 },
				lElbow = { 60, 0, 0 },
				waist = { -10, 0, 0 },
			}),
			"out"
		), -- walka-wk: a breath in before the arms rise
		k(
			0.35,
			merge(STAND, {
				rShoulder = { 140, 0, 25 },
				rElbow = { 15, 0, 0 },
				lShoulder = { 140, 0, -25 },
				lElbow = { 15, 0, 0 },
				waist = { 10, 0, 0 },
			}),
			"inOut"
		),
		k(0.8, merge(STAND, { rShoulder = { 145, 0, 30 }, lShoulder = { 145, 0, -30 }, waist = { 12, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.4,
	lock = true,
}

-- Resurrection: the hands go up at once (S114: the server raises the fallen at 0, so the first 0.1 s is the call),
-- kneeling with a hand down to the fallen, then rising with the arms up.
motions.resurrection = {
	keys = {
		k(0.1, merge(STAND, { rShoulder = { 140, 0, 25 }, lShoulder = { 140, 0, -25 }, waist = { 8, 0, 0 } }), "out"),
		k(
			0.3,
			merge(KNEEL, {
				lShoulder = { 50, 0, -10 },
				lElbow = { 10, 0, 0 },
				rShoulder = { 60, 30, 0 },
				rElbow = { 90, 0, 0 },
				waist = { -25, 0, 0 },
			}),
			"out"
		),
		k(
			0.65,
			merge(
				KNEEL,
				{ lShoulder = { 45, 0, -10 }, rShoulder = { 60, 30, 0 }, rElbow = { 90, 0, 0 }, waist = { -28, 0, 0 } }
			)
		),
		k(
			0.95,
			merge(STAND, { rShoulder = { 150, 0, 25 }, lShoulder = { 150, 0, -25 }, waist = { 12, 0, 0 } }),
			"inOut"
		),
	},
	recover = 0.3,
	hit = 0,
	lock = true,
}

-- Shield of Faith: the mace upright, the left palm pushed forward.
motions.shieldOfFaith = {
	keys = {
		k(0.1, {
			rShoulder = { 60, 0, 10 },
			rElbow = { 95, 0, 0 },
			lShoulder = { 45, -40, 0 },
			lElbow = { 115, 0, 0 },
			lWrist = { 10, 0, 0 },
			waist = { -4, -18, 0 },
		}, "out"), -- walka-wk: the palm drawn back
		k(0.2, {
			rShoulder = { 70, 0, 10 },
			rElbow = { 90, 0, 0 },
			lShoulder = { 92, -10, 0 },
			lElbow = { 5, 0, 0 },
			lWrist = { -60, 0, 0 },
			waist = { -6, -10, 0 },
		}, "out"),
		k(0.45, {
			rShoulder = { 72, 0, 10 },
			rElbow = { 90, 0, 0 },
			lShoulder = { 95, -10, 0 },
			lElbow = { 0, 0, 0 },
			lWrist = { -65, 0, 0 },
			waist = { -8, -10, 0 },
		}),
	},
	recover = 0.25,
	hit = 0.2,
}

-- Judgement: a jump with the mace raised, a blow from above.
motions.judgement = {
	keys = {
		k(0.24, merge(air(1.5), OVERHEAD, { waist = { 14, 0, 0 } }), "out"),
		k(0.36, merge(crouch(1), SLAMMED, { waist = { -30, 0, 0 }, root = { -12, 0, 0, -0.8 } }), "in"),
		k(0.5, merge(crouch(0.8), SLAMMED, { waist = { -24, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.36,
	land = 0.36,
	lock = true,
	trail = { from = 0.24, to = 0.38 },
}

-- Prayer (channel): kneeling, the hands together at the chest, a slow bow.
motions.prayer = {
	keys = {
		k(
			0.4,
			merge(KNEEL, {
				rShoulder = { 60, 45, 0 },
				rElbow = { 120, 0, 0 },
				lShoulder = { 60, -45, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"inOut"
		),
		k(
			1.2,
			merge(KNEEL, {
				rShoulder = { 62, 45, 0 },
				rElbow = { 122, 0, 0 },
				lShoulder = { 62, -45, 0 },
				lElbow = { 122, 0, 0 },
				waist = { -22, 0, 0 },
			}),
			"inOut"
		),
		k(
			2,
			merge(KNEEL, {
				rShoulder = { 60, 45, 0 },
				rElbow = { 120, 0, 0 },
				lShoulder = { 60, -45, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"inOut"
		),
		k(2.4, merge(STAND, { rShoulder = { 20, 0, 15 }, lShoulder = { 20, 0, -15 } }), "inOut"),
	},
	recover = 0.3,
	hit = 0.4,
	loop = { from = 0.4, to = 2 },
	lock = true,
}

-- Divine Intervention: the arms spread wide and up, the body rising.
motions.divineIntervention = {
	keys = {
		k(
			0.2,
			merge(crouch(0.6), {
				rShoulder = { 30, 50, 0 },
				rElbow = { 100, 0, 0 },
				lShoulder = { 30, -50, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -18, 0, 0 },
			}),
			"out"
		), -- walka-wk: gathered low before the rise
		k(
			0.45,
			merge(air(1.2, 0.3), {
				rShoulder = { 120, 0, 75 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 120, 0, -75 },
				lElbow = { 5, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"inOut"
		),
		k(0.9, merge(air(1.4, 0.3), { rShoulder = { 125, 0, 80 }, lShoulder = { 125, 0, -80 }, waist = { 18, 0, 0 } })),
	},
	recover = 0.4,
	hit = 0.45,
	lock = true,
}

-- Sanctuary (S70): hands cupped low like Renew, lifted, then both palms pressed down to consecrate the ground.
motions.sanctuary = {
	keys = {
		k(0.18, {
			rShoulder = { 40, 25, 0 },
			rElbow = { 80, 0, 0 },
			lShoulder = { 40, -25, 0 },
			lElbow = { 80, 0, 0 },
			waist = { -8, 0, 0 },
		}, "out"),
		k(0.32, {
			rShoulder = { 115, 20, 0 },
			rElbow = { 30, 0, 0 },
			lShoulder = { 115, -20, 0 },
			lElbow = { 30, 0, 0 },
			waist = { 8, 0, 0 },
		}, "inOut"),
		k(
			0.45,
			merge(crouch(0.4), {
				rShoulder = { 40, -10, 0 },
				rElbow = { 10, 0, 0 },
				rWrist = { -40, 0, 0 },
				lShoulder = { 40, 10, 0 },
				lElbow = { 10, 0, 0 },
				lWrist = { -40, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"in"
		),
	},
	recover = 0.3,
	hit = 0.4,
}

-- Guardian Angel (S70): kneeling with the hands together, then rising with the arms spread wide and up.
motions.guardianAngel = {
	keys = {
		k(
			0.2,
			merge(KNEEL, {
				rShoulder = { 60, 45, 0 },
				rElbow = { 120, 0, 0 },
				lShoulder = { 60, -45, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -12, 0, 0 },
			}),
			"out"
		),
		k(
			0.5,
			merge(STAND, {
				rShoulder = { 120, 0, 75 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 120, 0, -75 },
				lElbow = { 5, 0, 0 },
				waist = { 16, 0, 0 },
			}),
			"inOut"
		),
		k(0.9, merge(STAND, { rShoulder = { 125, 0, 80 }, lShoulder = { 125, 0, -80 }, waist = { 18, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.45,
	lock = true,
}

-- Roll of the Dice (S70): the right hand swings back at the hip and throws the dice underhand, forward.
motions.fortuneDice = {
	keys = {
		k(
			0.15,
			merge(crouch(0.3), {
				rShoulder = { -40, 0, 10 },
				rElbow = { 20, 0, 0 },
				lShoulder = { 30, 0, -15 },
				waist = { -6, -12, 0 },
			}),
			"out"
		),
		k(
			0.28,
			merge(lunge(0.3), {
				rShoulder = { 110, 0, 10 },
				rElbow = { 10, 0, 0 },
				rWrist = { 20, 0, 0 },
				lShoulder = { 20, 0, -15 },
				waist = { -4, 10, 0 },
			}),
			"out"
		),
		k(
			0.42,
			merge(lunge(0.2), {
				rShoulder = { 128, 0, 12 },
				rElbow = { 5, 0, 0 },
				rWrist = { 30, 0, 0 },
				lShoulder = { 15, 0, -15 },
				waist = { -2, 14, 0 },
			}),
			"out"
		), -- walka-wk: the throw follows through
	},
	recover = 0.3,
	release = 0.25,
}

-- Wheel of Fortune (S70): both arms over the head, one slow turn of the body like Circle of Light.
motions.wheelOfFortune = {
	keys = {
		k(0.15, merge(STAND, OVERHEAD, { waist = { 10, 0, 0 } }), "out"),
		k(0.6, merge(STAND, OVERHEAD, { waist = { 12, 0, 0 }, root = { 0, 360, 0, 0.2 } }), "inOut"),
	},
	recover = 0.3,
	hit = 0.5,
	lock = true,
}

-- Brand of Light (S70): hands crossed at the chest like Purify, then the left palm thrust at the enemy.
motions.brandOfLight = {
	keys = {
		k(0.06, {
			rShoulder = { 30, 30, 0 },
			rElbow = { 60, 0, 0 },
			lShoulder = { 30, -30, 0 },
			lElbow = { 60, 0, 0 },
			waist = { -10, 0, 0 },
		}, "out"), -- walka-wk: the arms drawn in
		k(0.15, {
			rShoulder = { 70, 60, 0 },
			rElbow = { 110, 0, 0 },
			lShoulder = { 70, -60, 0 },
			lElbow = { 110, 0, 0 },
			waist = { -6, 0, 0 },
		}, "out"),
		k(0.25, {
			lShoulder = { 90, 0, -5 },
			lElbow = { 5, 0, 0 },
			lWrist = { -50, 0, 0 },
			rShoulder = { 50, 40, 0 },
			rElbow = { 100, 0, 0 },
			waist = { -6, 10, 0 },
		}, "out"),
		k(0.36, {
			lShoulder = { 96, 4, -5 },
			lElbow = { 0, 0, 0 },
			lWrist = { -58, 0, 0 },
			rShoulder = { 44, 40, 0 },
			rElbow = { 100, 0, 0 },
			waist = { -8, 14, 0 },
		}, "out"), -- walka-wk: the palm presses on
	},
	recover = 0.3,
	hit = 0.25,
}

-- Hammer of Heaven (S70): a leap like Judgement, the mace brought down from the sky at 0.5 s.
motions.hammerOfHeaven = {
	keys = {
		k(
			0.2,
			merge(crouch(0.8), { rShoulder = { -20, 0, 10 }, lShoulder = { -20, 0, -10 }, root = { 0, 0, 0, -0.7 } }),
			"out"
		),
		k(0.38, merge(air(1.8), OVERHEAD, { waist = { 10, 0, 0 }, root = { 0, 0, 0, 1.8 } }), "out"),
		k(0.5, merge(crouch(1), SLAMMED, { waist = { -26, 0, 0 }, root = { -10, 0, 0, -0.9 } }), "in"),
		k(0.7, merge(crouch(0.8), SLAMMED, { waist = { -20, 0, 0 } })),
	},
	recover = 0.35,
	hit = 0.5,
	land = 0.5,
	lock = true,
	trail = { from = 0.3, to = 0.52 },
}

-- S145 (DESIGN-18 §6.4): the Cleric pools' new skills. walka-wk: each has its own motion now (anticipation, the
-- action on the server's time, follow-through), no longer the keys of an S114 skill.
-- Light Ray: the left palm drawn back past the right shoulder with the body wound up, then thrust at the target in a
-- half lunge; the ray leaves the palm at the release (0.25), the arm overshoots and settles.
motions.lightRay = {
	keys = {
		k(
			0.12,
			merge(crouch(0.25), {
				lShoulder = { 70, -70, 0 },
				lElbow = { 110, 0, 0 },
				lWrist = { 10, 0, 0 },
				rShoulder = { 30, 20, 10 },
				rElbow = { 60, 0, 0 },
				waist = { -4, -28, 0 },
			}),
			"out"
		),
		k(
			0.25,
			merge(lunge(0.45), {
				lShoulder = { 96, 8, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -55, 0, 0 },
				rShoulder = { 20, 0, 18 },
				rElbow = { 40, 0, 0 },
				waist = { -8, 18, 0 },
			}),
			"in"
		),
		k(
			0.33,
			merge(lunge(0.5), {
				lShoulder = { 102, 12, 0 },
				lElbow = { 0, 0, 0 },
				lWrist = { -62, 0, 0 },
				rShoulder = { 14, 0, 22 },
				rElbow = { 35, 0, 0 },
				waist = { -10, 22, 0 },
			}),
			"out"
		),
		k(
			0.5,
			merge(lunge(0.25), {
				lShoulder = { 80, 6, 0 },
				lElbow = { 15, 0, 0 },
				lWrist = { -35, 0, 0 },
				rShoulder = { 20, 0, 15 },
				rElbow = { 45, 0, 0 },
				waist = { -4, 12, 0 },
			})
		),
	},
	recover = 0.25,
	release = 0.25,
}
-- Blinding Light: both hands gathered before the face in a small crouch (the light held in), then thrown up and out
-- with the body arched back at the flash (0.3), held a breath.
motions.blindingLight = {
	keys = {
		k(
			0.14,
			merge(crouch(0.35), {
				rShoulder = { 95, 50, 0 },
				rElbow = { 120, 0, 0 },
				lShoulder = { 95, -50, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -14, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(STAND, {
				rShoulder = { 150, -10, 35 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 150, 10, -35 },
				lElbow = { 10, 0, 0 },
				lWrist = { -30, 0, 0 },
				waist = { 18, 0, 0 },
				root = { 6, 0, 0, 0.25 },
			}),
			"in"
		),
		k(
			0.46,
			merge(STAND, {
				rShoulder = { 140, -10, 40 },
				rElbow = { 14, 0, 0 },
				lShoulder = { 140, 10, -40 },
				lElbow = { 14, 0, 0 },
				lWrist = { -25, 0, 0 },
				waist = { 14, 0, 0 },
				root = { 4, 0, 0, 0.1 },
			}),
			"out"
		),
	},
	recover = 0.3,
	hit = 0.3,
}
-- Miracle: kneeling, both arms raised to the sky with open palms gathering the light (the loop breathes between 0.4
-- and 0.6 for the cast time, both ends the same pose), then rising with the palms brought down towards the healed.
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
		k(
			0.2,
			merge(KNEEL, {
				rShoulder = { 60, 45, 0 },
				rElbow = { 120, 0, 0 },
				lShoulder = { 60, -45, 0 },
				lElbow = { 120, 0, 0 },
				waist = { -16, 0, 0 },
			}),
			"out"
		),
		k(0.4, MIRACLE_RAISED, "inOut"),
		k(
			0.5,
			merge(MIRACLE_RAISED, {
				rShoulder = { 166, 0, 36 },
				lShoulder = { 166, 0, -36 },
				waist = { 20, 0, 0 },
				root = { 0, 0, 0, -1.2 },
			}),
			"inOut"
		),
		k(0.6, MIRACLE_RAISED, "inOut"),
		k(
			0.82,
			merge(lunge(0.3), {
				rShoulder = { 85, 25, 0 },
				rElbow = { 10, 0, 0 },
				rWrist = { -35, 0, 0 },
				lShoulder = { 85, -25, 0 },
				lElbow = { 10, 0, 0 },
				lWrist = { -35, 0, 0 },
				waist = { -6, 0, 0 },
			}),
			"out"
		),
	},
	recover = 0.3,
	loop = { from = 0.4, to = 0.6 },
}
-- Consecrate: the mace swung up in both hands, rising on the toes, then driven head down into the ground at the feet
-- in a deep crouch (0.25); the Cleric stays down while the waves of light run out, then rises.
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
		k(0.12, merge(STAND, OVERHEAD, { waist = { 14, 0, 0 }, root = { 4, 0, 0, 0.3 } }), "out"),
		k(0.25, CONSECRATE_DOWN, "in"),
		k(0.34, merge(CONSECRATE_DOWN, { waist = { -36, 0, 0 }, root = { -6, 0, 0, -0.95 } }), "out"),
		k(0.75, CONSECRATE_DOWN),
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
-- Holy Chains: the left arm wound across the body, flung at the target like a whip in a lunge (0.25), then yanked
-- back to the hip with the body leaning away (the chain pulled tight).
motions.holyChains = {
	keys = {
		k(
			0.12,
			merge(crouch(0.2), {
				lShoulder = { 60, -80, 0 },
				lElbow = { 90, 0, 0 },
				rShoulder = { 40, 20, 0 },
				rElbow = { 80, 0, 0 },
				waist = { -6, -30, 0 },
			}),
			"out"
		),
		k(
			0.25,
			merge(lunge(0.6), {
				lShoulder = { 100, 10, -10 },
				lElbow = { 0, 0, 0 },
				lWrist = { 30, 0, 0 },
				rShoulder = { 20, 0, 20 },
				rElbow = { 50, 0, 0 },
				waist = { -10, 22, 0 },
			}),
			"in"
		),
		k(
			0.4,
			merge(lunge(0.2), {
				lShoulder = { 30, 0, -30 },
				lElbow = { 70, 0, 0 },
				lWrist = { 30, 0, 0 },
				rShoulder = { 30, 0, 20 },
				rElbow = { 60, 0, 0 },
				waist = { 14, -10, 0 },
				root = { 8, 0, 0, -0.2 },
			}),
			"out"
		),
		k(
			0.55,
			merge(STAND, {
				lShoulder = { 35, 0, -25 },
				lElbow = { 65, 0, 0 },
				rShoulder = { 25, 0, 15 },
				rElbow = { 50, 0, 0 },
				waist = { 8, -6, 0 },
			})
		),
	},
	recover = 0.3,
	hit = 0.25,
}
-- Holy Nova: crouched with both fists gathered at the chest (the light pressed in), then a burst upwards: the body
-- leaves the ground with the arms flung wide and down in a star at the hit (0.3), landing soft.
motions.holyNova = {
	keys = {
		k(
			0.16,
			merge(crouch(0.6), {
				rShoulder = { 70, 55, 0 },
				rElbow = { 130, 0, 0 },
				lShoulder = { 70, -55, 0 },
				lElbow = { 130, 0, 0 },
				waist = { -20, 0, 0 },
			}),
			"out"
		),
		k(
			0.3,
			merge(air(0.6, 0.2), {
				rShoulder = { 60, 0, 110 },
				rElbow = { 5, 0, 0 },
				lShoulder = { 60, 0, -110 },
				lElbow = { 5, 0, 0 },
				waist = { 14, 0, 0 },
				rHip = { 0, 0, 18 },
				lHip = { 0, 0, -18 },
			}),
			"in"
		),
		k(
			0.42,
			merge(air(0.3, 0.2), {
				rShoulder = { 50, 0, 100 },
				lShoulder = { 50, 0, -100 },
				waist = { 10, 0, 0 },
				rHip = { 0, 0, 12 },
				lHip = { 0, 0, -12 },
			}),
			"out"
		),
		k(0.55, merge(crouch(0.3), { rShoulder = { 30, 0, 40 }, lShoulder = { 30, 0, -40 }, waist = { -4, 0, 0 } })),
	},
	recover = 0.3,
	hit = 0.3,
}
-- Rebuke: the mace pulled back to the right hip with both hands and the body turned away, then shoved straight ahead
-- in a lunge (0.2) like a ram, the shoulders following through.
motions.rebuke = {
	keys = {
		k(
			0.1,
			merge(crouch(0.35), {
				rShoulder = { 10, 0, 30 },
				rElbow = { 90, 0, 0 },
				lShoulder = { 40, 60, 0 },
				lElbow = { 100, 0, 0 },
				waist = { -6, -35, 0 },
			}),
			"out"
		),
		k(
			0.2,
			merge(lunge(0.8), {
				rShoulder = { 88, 10, 0 },
				rElbow = { 10, 0, 0 },
				lShoulder = { 88, -10, 0 },
				lElbow = { 15, 0, 0 },
				waist = { -14, 10, 0 },
			}),
			"in"
		),
		k(
			0.3,
			merge(lunge(0.9), {
				rShoulder = { 92, 12, 0 },
				rElbow = { 4, 0, 0 },
				lShoulder = { 92, -12, 0 },
				lElbow = { 8, 0, 0 },
				waist = { -18, 14, 0 },
			}),
			"out"
		),
		k(
			0.45,
			merge(lunge(0.4), {
				rShoulder = { 60, 10, 0 },
				rElbow = { 30, 0, 0 },
				lShoulder = { 60, -10, 0 },
				lElbow = { 35, 0, 0 },
				waist = { -8, 6, 0 },
			})
		),
	},
	recover = 0.25,
	hit = 0.2,
}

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
