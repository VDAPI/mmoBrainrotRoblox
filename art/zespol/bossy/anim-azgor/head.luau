--!strict
-- Azgor, Lord of Flames (bossy.anim-azgor v1, 2026-12-23): his own style on the biped template (Logic/BipedMotion),
-- registered by Data/BossStyles (its conventions: keys in the segments A, S, F, R of a timeline whose strike ends exactly
-- on the server's hit, distances in leg lengths, pitch > 0 forward / down, yaw > 0 left).
-- A colossus out of a furnace: everything starts in the legs and the hips, the weapon comes last, and every blow is
-- held in the floor a moment before he hauls himself up. His weapon (measured on the mesh) is a broad blade on a long
-- shaft in his RIGHT hand, 0.91 leg lengths ahead of the fist and 0.49 behind it: both fists carry it, and the left one
-- lets go only to throw fire. Every attack has a shape of its own before its circle shows:
--   hew        the blade back over the right shoulder, a leg lifted        (a diagonal cut)
--   rend       wound round to the left, his back to the target             (a flat backhand)
--   smash      upright on his toes, the blade down his back                (straight down)
--   cleave     sunk low, wrung to the right, the blade behind him          (the cone)
--   flameWall  the left hand along the line, the blade dragged behind      (the line)
--   brand      a javelin over the shoulder, then the point held on the one (the mark)
--   fireballs  the left claw digs fire out of the floor, cocks it back     (the fan)
--   meteor     the left claw high in the sky, closing, torn down           (the rocks)
--   eruption   the blade point down over the brow, then through the floor  (the pillars)
--   magma      a deep squat, then the giant leaves the floor               (the slam)
--   volcano    the shaft pressed over the head like a bar                  (the shared circle)
--   inferno    folded over his core, three breaths, then flung open        (the ring)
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

-- The stance: wide and low, the blade held out low before him in both fists.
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
	clips = { idle = { "mutantIdle" }, walk = "mutantWalk", run = "run" },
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
	-- a hit barely moves him: the trunk gives, the feet do not
	flinch = {
		front = { spitch = -0.12, hpitch = -0.1, pz = 0.02 },
		back = { spitch = 0.12, hpitch = 0.08, pz = -0.015, ppitch = 0.02 },
		left = { sroll = -0.1, hroll = -0.08, syaw = 0.05, px = 0.015 },
		right = { sroll = 0.1, hroll = 0.08, syaw = -0.05, px = -0.015 },
	},
	boss = {
		dip = 0.07,
		roll = 0.07,
		lean = 0.1,
		wide = 0.04,
		calm = 1, -- (between the walk's hanging arm and the shaft a part weight turns the left wrist round)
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
