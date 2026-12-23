--!strict
-- Azgor, Lord of Flames (bossy.anim-azgor v2, 2026-12-23): his own style on the biped template (Logic/BipedMotion),
-- registered by Data/BossStyles (its conventions: keys in the segments A, S, F, R of a timeline whose strike ends exactly
-- on the server's hit, distances in leg lengths, pitch > 0 forward / down, yaw > 0 left).
-- A colossus out of a furnace: everything starts in the legs and the hips, the weapon comes last, and every blow is
-- held in the floor a moment before he hauls himself up. His weapon (measured on the mesh) is a broad blade on a long
-- shaft in his RIGHT hand, 0.91 leg lengths ahead of the fist and 0.49 behind it: he stands and walks with it low in one
-- hand, the left claw open before him, and takes it in both fists for the blows. Every attack has a shape of its own before its circle shows:
--   hew        the blade back over the right shoulder, a leg lifted        (slantwise, out past his left)
--   rend       wound round to the left, his back to the target             (a flat backhand)
--   smash      upright on his toes, the blade down his back                (straight down)
--   cleave     sunk low, wrung to the right, the blade behind him          (the cone)
--   flameWall  the left hand along the line, the blade dragged behind      (the line)
--   brand      a javelin over the shoulder, then the point held on the one (the mark)
--   fireballs  the left claw digs fire out of the floor, cocks it back     (the fan)
--   meteor     the left claw high in the sky, closing, torn down           (the rocks)
--   eruption   the blade point down over the brow, then through the floor  (the pillars)
--   magma      the shaft crosswise over the head, a knee up, a low ram      (the slam)
--   volcano    the blade straight up at the sky, then upright in the floor (the shared circle)
--   inferno    sinking under the blade over his head, then flung open      (the ring)
-- The arms are solved, not guessed: art/zespol/bossy/anim-azgor/spec.py says where the hands and the blade go, build.py
-- writes this file (change the spec, then build and stylua). Entries for the shared tables are in WPISY.md there.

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
}

local function key(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- The stance: broad and hunched, the blade low out on his right in one hand, the left claw open ahead of him.
local GUARD: Pose = --GUARD--

-- A pose: the stance with `over` laid on (absolute values).
local function az(over: Pose): Pose
	local out = table.clone(GUARD)
	for k, v in over do
		out[k] = v
	end
	return out
end

local actions: { [string]: Action } = {}

--ACTIONS--

return {
	-- the blade's direction in the right hand at rest (measured on the mesh, the corrected root frame): the keys aim it
	grip = { 0.811, -0.23, -0.539 },
	-- the colossus's tread (Logic/BipedMotion procedural) instead of the mocap walk, which rolled his toes into the floor
	-- and could not move the shoulders under the guard: flat feet planted by leg IK, the shoulders rolling over the
	-- standing leg (`sway`, 8 deg), the trunk thrown forward in the chase. `runAt`: under his chase (1.25 leg lengths a
	-- second), over his wandering (0.5), so in a fight two thirds of the tread's own trunk show through the stance
	procedural = {
		rest = GUARD,
		runAt = 0.88,
		toeRoll = true,
		walk = { k = 1.25, duty = 0.54, lift = 0.15, bob = 0.03, sway = -0.18, yaw = 0.24, lean = 0.04 },
		run = { k = 1.95, duty = 0.5, lift = 0.2, bob = 0.05, sway = -0.3, yaw = 0.36, lean = 0.2 },
		-- standing: the weight goes from leg to leg, the trunk turns after it, the blade and the claw drift
		alive = {
			waves = {
				{ "px", 0.03, 5.7 },
				{ "proll", -0.04, 5.7 },
				{ "syaw", 0.07, 7.1, 0.2 },
				{ "sroll", 0.035, 5.7, 0.1 },
				{ "hyaw", 0.05, 4.7, 0.6 },
				{ "spitch", 0.03, 3.6, 0.05 },
				{ "cRu", 0.05, 3.6, 0.1 },
				{ "cLu", 0.05, 3.6, 0.15 },
				{ "aRp", 0.08, 4.4, 0.3 },
				{ "aLp", 0.12, 4.9, 0.7 },
				{ "aLo", 0.07, 3.9 },
				{ "eL", 0.12, 4.9, 0.9 },
				{ "bRy", 0.09, 4.4, 0.35 },
				{ "bRx", 0.1, 6.3 },
			},
			-- out of the fight, once in a while: the shoulders rolled back, a look over the blade, a look to the left
			glance = {
				every = 9,
				turn = 0.7,
				hold = 1.1,
				poses = {
					{ spitch = -0.22, hpitch = 0.1, cRu = 0.25, cLu = 0.25, cRf = -0.25, cLf = -0.25, py = 0.05 },
					{ syaw = -0.25, hyaw = -0.35, aRp = 0.25, bRy = 0.3, px = 0.03 },
					{ syaw = 0.22, hyaw = 0.4, aLp = -0.25, eL = 0.35, px = -0.03 },
				},
			},
		},
	},
	guard = GUARD,
	idleEvery = { 7, 11 },
	rate = 0.03,
	basic = { "hew", "rend", "hew", "smash" },
	abilities = {
		fireWave = "flameWall",
		flameCleave = "cleave",
		meteor = "meteor",
		inferno = "inferno",
		eruption = "eruption",
		volcanoHeart = "volcano",
		cinderBrand = "brand",
		az_flameWall = "flameWall",
		az_meteor = "meteor",
		az_fireballs = "fireballs",
		az_magma = "magma",
	},
	death = { "death" },
	aggro = "roar",
	spawn = "spawn",
	-- a hit knocks the trunk back and the head after it, the feet stay
	flinch = {
		front = { spitch = -0.42, hpitch = -0.34, syaw = -0.18, pz = 0.05 },
		back = { spitch = 0.38, hpitch = 0.3, pz = -0.05 },
		left = { sroll = -0.34, hroll = -0.28, syaw = 0.22, px = 0.05 },
		right = { sroll = 0.34, hroll = 0.28, syaw = -0.22, px = -0.05 },
	},
	boss = {
		dip = 0, -- (the mocap walk's: the tread above carries its own)
		roll = 0,
		lean = 0.08,
		wide = 0,
		calm = 0, -- (the tread stands in the stance already)
		scan = 0.3,
		breath = { 3.6, 0.055 },
		castDamp = 0.9,
		rage = az(--RAGE--),
		shield = az(--SHIELD--),
		roar = "roar",
		rageRoar = "rage",
		stagger = "stagger",
		roarHit = 1.0,
	},
	actions = actions,
}
