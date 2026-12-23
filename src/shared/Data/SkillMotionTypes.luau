--!strict
-- Types of the skill motions (Data/SkillMotions explains the fields), apart so that Data/SkillKeys/<id> can use them.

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

return {}
