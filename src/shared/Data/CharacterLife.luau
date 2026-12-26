--!strict
-- The living layer of player characters (owner 2026-12-07: "animacje są nudne", "dynamiczne"): on top of the
-- locomotion clips (Data/Locomotion) the body leans into speed and starts, banks into turns, dips on a hard landing,
-- takes a combat stance with its weapon for a while after a fight and (the local character) turns its head where the
-- camera looks. Logic/CharacterLife computes it, client AnimationController writes it. Degrees like Data/AttackMotions
-- (x lifts / + leans back, y turns left, z tilts; root: { pitch, yaw, roll, lift in studs }; knees + bend). Looks only.

export type Pose = { [string]: { number } }

local CharacterLife = {}

-- Lean: forward at a run (degrees at Locomotion.blend.runFrom studs/s and faster), into a start / a stop (degrees per
-- stud/s² of forward acceleration, capped), banked into a turn (degrees per rad/s x stud/s, capped); `rate` 1/s of
-- the smoothing (higher = snappier); the waist gives back `waistShare` of the pitch so the head stays steadier.
CharacterLife.lean = table.freeze({
	run = 7,
	runFrom = 12,
	accel = 0.35,
	accelMax = 9,
	bank = 0.55,
	bankMax = 11,
	rate = 7,
	waistShare = 0.35,
})

-- Landing: from a fall of at least `minSpeed` studs/s, full at `fullSpeed`; the dip lasts `seconds`, at its deepest
-- (share `peak` of the time) the body lowers `drop` studs, knees bend `knee`, hips `hip`, the waist leans `waist`.
CharacterLife.land = table.freeze({
	minSpeed = 22,
	fullSpeed = 60,
	minShare = 0.3,
	seconds = 0.42,
	peak = 0.3,
	drop = 0.45,
	knee = 34,
	hip = 18,
	waist = -10,
})

-- Combat stance: shown for `seconds` after the character's own attack, skill or hit, faded in over `fadeIn` and out
-- over `fadeOut`; standing only (above `moveSpeed` studs/s the legs stand up again, the arms keep `moveArms` of it);
-- the body breathes `breath` studs at `breathHz`.
CharacterLife.stance = table.freeze({
	seconds = 7,
	fadeIn = 0.25,
	fadeOut = 0.6,
	moveSpeed = 2,
	moveArms = 0.7,
	breath = 0.06,
	breathHz = 0.9,
})

-- Head: the local character turns its head where the camera looks, up to `yaw` degrees, `share` of the way, smoothed
-- at `rate`; turned away more than `back` degrees it eases back to the front. `pitch` 0: the third-person camera
-- looks down at the character, so following its pitch bowed every head (seen in Play 2026-12-07).
CharacterLife.head = table.freeze({ yaw = 55, pitch = 0, share = 0.6, rate = 6, back = 120 })

-- The stance family of a held weapon type (the main hand's VaelthornWeapon; nil = unarmed).
CharacterLife.FAMILY = table.freeze({
	sword1h = "blade",
	saber1h = "blade",
	axe1h = "blade",
	mace1h = "blade",
	flail1h = "blade",
	scepter = "blade",
	sword2h = "heavy",
	axe2h = "haft",
	hammer2h = "haft",
	spear2h = "spear",
	staff = "staff",
	runestaff = "staff",
	holystaff = "staff",
	wand = "wand",
	bow = "bow",
	shortbow = "bow",
	longbow = "bow",
	crossbow = "crossbow",
	heavycrossbow = "crossbow",
} :: { [string]: string })

-- Stances (absolute arm poses, additive legs / root / waist). The arms replace the weapon's rest grip
-- (Data/WeaponLooks.REST_POSES) while the stance is up.
local LEGS_LOW = { rHip = { 10, 0, 0 }, lHip = { 14, 0, 0 }, rKnee = { 16, 0, 0 }, lKnee = { 20, 0, 0 } }

local function with(base: Pose, extra: Pose): Pose
	local out: Pose = table.clone(base)
	for k, v in extra do
		out[k] = v
	end
	return table.freeze(out)
end

CharacterLife.STANCES = table.freeze({
	-- one-handed: side-on, blade forward and up, the free hand up as a guard
	blade = with(LEGS_LOW, {
		root = { 0, 14, 0, -0.22 },
		waist = { 4, -10, 0 },
		rShoulder = { 30, 0, 10 },
		rElbow = { 60, 0, 0 },
		rWrist = { -30, 0, 0 },
		lShoulder = { 38, 0, -14 },
		lElbow = { 72, 0, 0 },
	}),
	-- two-handed: the weapon across the body at the shoulder, both hands on the grip
	heavy = with(LEGS_LOW, {
		root = { 0, 22, 0, -0.28 },
		waist = { 2, -16, 0 },
		rShoulder = { 17, 49, 17 },
		rElbow = { 89, 0, 0 },
		rWrist = { -32, -54, 26 },
	}),
	-- axes and hammers: across the chest, the head high at the left (the left hand: Logic/TwoHands)
	haft = with(LEGS_LOW, {
		root = { 0, 10, 0, -0.28 },
		waist = { 2, -14, 0 },
		rShoulder = { -9, 43, 16 },
		rElbow = { 101, 0, 0 },
		rWrist = { -42, -3, 12 },
	}),
	-- spear: low and long, the left shoulder forward and the point to the enemy
	spear = with(LEGS_LOW, {
		root = { 0, -36, 0, -0.3 },
		waist = { 4, -14, 0 },
		rShoulder = { -20, 40, 16 },
		rElbow = { 104, 0, 0 },
		rWrist = { -72, 0, -8 },
	}),
	-- staff: upright before the body, the free hand open and raised a little (a spell ready)
	staff = with(LEGS_LOW, {
		root = { 0, 8, 0, -0.15 },
		waist = { 2, -6, 0 },
		rShoulder = { 20, 0, 12 },
		rElbow = { 66, 0, 0 },
		rWrist = { -92, 0, 0 },
		lShoulder = { 46, 0, -18 },
		lElbow = { 44, 0, 0 },
		lWrist = { -20, 0, 0 },
	}),
	-- wand: pointed forward low, the free hand raised with the palm out
	wand = with(LEGS_LOW, {
		root = { 0, 10, 0, -0.15 },
		waist = { 2, -8, 0 },
		rShoulder = { 42, 0, 8 },
		rElbow = { 38, 0, 0 },
		rWrist = { -14, 0, 0 },
		lShoulder = { 50, 0, -20 },
		lElbow = { 58, 0, 0 },
		lWrist = { -26, 0, 0 },
	}),
	-- bow: held low in the left hand, the right hand at the string, side-on
	bow = with(LEGS_LOW, {
		root = { 0, 26, 0, -0.18 },
		waist = { 0, -20, 0 },
		lShoulder = { 40, 14, -8 },
		lElbow = { 26, 0, 0 },
		lWrist = { -96, 0, 0 },
		rShoulder = { 30, 30, 6 },
		rElbow = { 70, 0, 0 },
	}),
	-- crossbow: both hands on it at the hip, the stock forward
	crossbow = with(LEGS_LOW, {
		root = { 0, 12, 0, -0.18 },
		waist = { 2, -10, 0 },
		lShoulder = { 34, -26, -8 },
		lElbow = { 54, 0, 0 },
		lWrist = { -88, 0, 0 },
		rShoulder = { 28, 0, 10 },
		rElbow = { 76, 0, 0 },
	}),
	-- unarmed: fists up
	unarmed = with(LEGS_LOW, {
		root = { 0, 16, 0, -0.22 },
		waist = { 4, -12, 0 },
		rShoulder = { 40, 0, 16 },
		rElbow = { 110, 0, 0 },
		lShoulder = { 52, 0, -16 },
		lElbow = { 116, 0, 0 },
	}),
} :: { [string]: Pose })

-- The left arm of a stance with a shield: the forearm across the body, the shield's face to the enemy.
CharacterLife.SHIELD = table.freeze({
	lShoulder = { 8, -44, -12 },
	lElbow = { 62, 0, 0 },
	lWrist = { 0, 0, 0 },
} :: Pose)

-- Joints of a stance that are arms (absolute, instead of the rest grip); the rest add to the clip.
CharacterLife.ARM_JOINTS = table.freeze({
	rShoulder = true,
	rElbow = true,
	rWrist = true,
	lShoulder = true,
	lElbow = true,
	lWrist = true,
} :: { [string]: boolean })

return CharacterLife
