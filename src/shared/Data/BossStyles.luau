--!strict
-- Template animation (owner 2026-10-26, "krecimy dzisiaj animacje do reszty"): the four humanoid bosses on the biped
-- template (Logic/BipedMotion, client/Anim/BipedRig) instead of their bone clips. Data/BipedStyles registers these
-- styles by the boss's id (Data/MonsterAssets `motion`); the conventions are that file's (keys in the segments A, S,
-- F, R of a timeline whose strike ends exactly on the server's hit, distances in leg lengths). What a boss adds:
-- * `boss` (Data/BipedStyles.BossLayer): the weight of its walk (the mocap walk at full weight however slow a giant's
--   stride, the pelvis dropping after each footfall onto planted feet), a stance never quite let go out of the fight,
--   a slow head scan, deep breathing, the enraged and shielded stances, how little a hit stirs a big cast, its roars;
-- * channels (`channel`): the blow held for the run's `hold` (keys in segment "H": a spiral pours out, a breath sweeps,
--   bombs and javelins fly one after another), the body turning with the cast (the run's `turn`);
-- * a leap (`leap`) flying the boss's own arc (Data/BossMotions arc) over its last part to where the server lands it;
-- * meta controls in keys: `tremble` (a gathering strain), `spin` (the whirlwind's turns), `air` (a hop).
-- Every attack of Data/Bosses and every pattern of Data/BossMotions maps to an action (`abilities`); a roar into each
-- phase, the rage, the stagger of a broken channel and a long death (the look's clone plays it on, MonsterViewController).
-- Locomotion is the bandit's Mixamo mocap (Data/BipedClips walk, run, idles; owner-approved) with the weight layer,
-- Morvane floats (Logic/SpiritMotion: her gown trails; her style: Data/MorvaneStyle). Weapons are part of each mesh: no grip is known, so the keys
-- swing the arms and wrists only (Data/MonsterAssets `grip` and bRx..bRz can aim a blade after the Studio pass).

local GrimrokStyle = require("./GrimrokStyle") -- his own file since 2026-12-23 (bossy.anim-grimrok)
local MorvaneStyle = require("./MorvaneStyle")
local AzgorStyle = require("./AzgorStyle")
local HrimvaldStyle = require("./HrimvaldStyle")

type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string?, pose: Pose }
type Action = {
	keys: { Key },
	strike: number,
	follow: number,
	recover: number,
	legs: boolean,
	hold: boolean?,
	travel: boolean?,
	full: boolean?,
	lag: { [string]: number }?,
	channel: boolean?,
	turnFeet: number?,
	leap: boolean?,
	clip: { [string]: any }?, -- Data/BipedStyles ClipRef: played from a mocap clip (2026-10-31)
}

local BossStyles = {}

-- A pose: the base with `over` laid on (absolute values).
local function from(base: Pose, over: Pose): Pose
	local out = table.clone(base)
	for k, v in over do
		out[k] = v
	end
	return out
end

local function key(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- The bandit's mocap (Data/BipedClips): walk and run phase-synced to the ground speed, the idles.
local CLIPS = { idle = { "idle", "idleShift", "idleLook" }, walk = "walk", run = "run" }

-- The flinch of a boss: a third of the bandit's (a heavy body; a big cast damps it further, `castDamp`).
local function flinch(k: number): { [string]: Pose }
	return {
		front = { spitch = -0.3 * k, hpitch = -0.25 * k, pz = 0.05 * k, aRo = 0.15 * k, aLo = 0.2 * k },
		back = { spitch = 0.32 * k, hpitch = 0.2 * k, pz = -0.04 * k, ppitch = 0.06 * k },
		left = { sroll = -0.28 * k, hroll = -0.2 * k, syaw = 0.12 * k, px = 0.04 * k },
		right = { sroll = 0.28 * k, hroll = 0.2 * k, syaw = -0.12 * k, px = -0.04 * k },
	}
end

-- the bosses' common stagger (a broken channel): thrown back with the arms flung, then bent over,
-- dazed and swaying, before he pulls himself together
local function staggerOf(guard: Pose, k: number): Action
	local reel = from(guard, {
		py = -0.08,
		pz = 0.14,
		ppitch = -0.18,
		spitch = -0.4,
		hpitch = -0.55,
		syaw = 0.15,
		cRu = 0.3,
		cLu = 0.3,
		aRp = 0.5,
		aRo = 1.0,
		eR = 0.4,
		aLp = 0.4,
		aLo = 1.1,
		eL = 0.5,
		fLz = 0.0,
		fRz = 0.25,
	})
	local daze = from(guard, {
		py = -0.24,
		pz = 0.06,
		ppitch = 0.3,
		spitch = 0.62,
		hpitch = 0.45,
		syaw = 0,
		sroll = 0.1,
		hroll = 0.2,
		cRu = 0,
		cLu = 0,
		aRp = 0.15,
		aRo = 0.3,
		eR = 0.4,
		aLp = 0.2,
		aLo = 0.3,
		eL = 0.4,
	})
	return {
		strike = 0.2,
		follow = 1.6 * k,
		recover = 1.0 * k,
		legs = true,
		lag = { head = 0.1, free = 0.08 },
		keys = {
			key("S", 1, "out", reel),
			key("F", 0.3, "inout", daze),
			key("F", 0.6, "inout", from(daze, { sroll = -0.1, hroll = -0.25, hyaw = 0.2, pyaw = 0.1 })),
			key("F", 1, "inout", from(daze, { sroll = 0.06, hroll = 0.12, spitch = 0.5, hpitch = 0.3 })),
			key("R", 1, "inout", guard),
		},
	}
end

---------------------------------------------------------------- Azgor

-- Azgor, Lord of Flames: Data/AzgorStyle (bossy.anim-azgor, 2026-12-23).

---------------------------------------------------------------- mocap (2026-10-31: the owner's Mixamo download)

-- `action` played from a mocap clip (Data/BipedStyles ClipRef, Logic/BipedMotion: the clip's contact on the server's
-- hit), `strike` the clip's part before its hit at its own pace, `follow` and `recover` how much of it plays after the
-- hit. The keys stay (the fallback, AnimLab's pose sheets). A boss keeps its own stance under them (`upper`: the clips'
-- steps and lunges would slide its feet off its wide guard and carry its body off its root; 2026-10-31 Studio review).
-- A giant's blow reaches down to a player (2026-10-31 Studio re-review: the cleaver passed 6-10 studs over the head,
-- Hrimvald's fist never came near the ground): its hit on the clip's lowest swing in front (`hit`, clip seconds), the
-- striking hand `low` studs over its feet there, the body bowed and crouched as far as it takes (Logic/BipedMotion).
-- Where the clips fit the bosses' own blows:
local function mocap(action: Action, clip: { [string]: any }, strike: number, follow: number, recover: number): Action
	local out = table.clone(action)
	out.clip = clip
	out.strike, out.follow, out.recover = strike, follow, recover
	return out
end

-- Azgor's greatsword: the hew a hauled two-handed diagonal, the flame cleave a full spin through the front; his roar.
ZA.hew = mocap(ZA.hew, { name = "greatSlash", upper = true, low = 3.5, out = 0.45 }, 0.25, 0.13, 0.45)
ZA.cleave = mocap(ZA.cleave, { name = "greatSpin", upper = true, low = 3.5 }, 0.2, 0.3, 0.38)
ZA.roar = mocap(ZA.roar, { name = "battlecry", upper = true }, 0.2, 1.0, 0.7)
-- Grimrok's cleaver: the diagonal chop, the rising backhand hack and the overhead on the sword set, the sweep the wide
-- horizontal one; his roar a battle cry (the breath before it held to its peak). The leap, the whirlwind, the throws,
-- the bombs, the rage, the stagger and his long death stay keyed.
GA.chop = mocap(GA.chop, { name = "swordSlash", upper = true, low = 3.5, hit = 0.66 }, 0.23, 0.35, 0.5)
GA.hack = mocap(GA.hack, { name = "swordBackhand", upper = true, low = 3.5, hit = 0.78 }, 0.23, 0.35, 0.47)
GA.overhead = mocap(GA.overhead, { name = "swordChop", upper = true, low = 3.5, hit = 0.88 }, 0.25, 0.4, 0.7)
GA.sweep = mocap(GA.sweep, { name = "swordSweep", upper = true, low = 3.5, hit = 0.91 }, 0.27, 0.45, 0.65)
GA.roar = mocap(GA.roar, { name = "battlecry", upper = true }, 0.2, 1.0, 0.7)
-- Hrimvald's fists: the hook and the backfist the mutant's swipe (mirrored for the right hand) swept low along the
-- ground, coming down where a player stands as he stops for the blow (his reach, 7 + half his root's depth, x
-- meleeApproach: about 8 studs ahead of the root at his clone's scale, 0.3 leg lengths); his roar.
HA.fist = mocap(
	HA.fist,
	{ name = "mutantSwipe", mirror = true, upper = true, low = 1.5, ahead = 0.3, hit = 1.35 },
	0.36,
	0.4,
	0.6
)
HA.backfist =
	mocap(HA.backfist, { name = "mutantSwipe", upper = true, low = 1.5, ahead = 0.3, hit = 1.35 }, 0.36, 0.4, 0.6)
HA.roar = mocap(HA.roar, { name = "battlecry", upper = true }, 0.2, 1.0, 0.7)
-- Azgor's greatsword: the hew a hauled two-handed diagonal, the flame cleave a full spin through the front; his roar.
ZA.hew = mocap(ZA.hew, { name = "greatSlash", upper = true, low = 3.5, out = 0.45 }, 0.25, 0.13, 0.45)
ZA.cleave = mocap(ZA.cleave, { name = "greatSpin", upper = true, low = 3.5 }, 0.2, 0.3, 0.38)
ZA.roar = mocap(ZA.roar, { name = "battlecry", upper = true }, 0.2, 1.0, 0.7)
-- Morvane's bolt from the sceptre and from the free hand: the one-handed cast, her body above the waist (she floats).
MA.bolt = mocap(MA.bolt, { name = "magic1h", upper = true }, 0.3, 0.4, 0.6)
MA.boltLeft = mocap(MA.boltLeft, { name = "magic1h", mirror = true, upper = true }, 0.3, 0.4, 0.6)

-- Owner 2026-11-01 (Studio: "Grimrok attacks with his right hand, the weapon is in the left"): the model's cleaver is in
-- its left hand and his blows were written for the right, so his whole style plays mirrored (clips with `mirror`, keys
-- with left and right swapped: the arms' controls keep their sense on either side, a sideways one changes sign).
local MIRROR_SIGN: { [string]: boolean } = {
	px = true,
	pyaw = true,
	proll = true,
	syaw = true,
	sroll = true,
	hyaw = true,
	hroll = true,
}

local function mirrorPose(pose: any): any
	local out = {}
	for key, value in pose do
		local head, side, tail = string.match(key, "^([acefwt])([LR])(.*)$")
		if head and tail then
			local other = if side == "L" then "R" else "L"
			local foot = head == "f" and (tail == "x" or tail == "yaw" or tail == "r")
			out[head .. other .. tail] = if foot then -value else value
		else
			out[key] = if MIRROR_SIGN[key] then -value else value
		end
	end
	return out
end

local function mirrorAction(action: any): any
	local out = table.clone(action)
	if action.lag then
		out.lag = { head = action.lag.head } -- (BipedMotion's free arm is the left, now the cleaver's)
	end
	if action.clip then
		out.clip = table.clone(action.clip)
		out.clip.mirror = not action.clip.mirror
	end
	if action.keys then
		out.keys = {}
		for i, k in action.keys do
			local key = table.clone(k)
			key.pose = mirrorPose(k.pose)
			out.keys[i] = key
		end
	end
	return out
end

local function mirrorStyle(style: any): any
	local out = table.clone(style)
	out.guard = mirrorPose(style.guard)
	out.boss = table.clone(style.boss)
	out.boss.rage = mirrorPose(style.boss.rage)
	out.boss.shield = mirrorPose(style.boss.shield)
	out.actions = {}
	for name, action in style.actions do
		out.actions[name] = mirrorAction(action)
	end
	return out
end

---------------------------------------------------------------- the registry

BossStyles.STYLES = {
	grimrok = GrimrokStyle :: any,
	morvane = MORVANE,
	grimrok = mirrorStyle(GRIMROK),
	morvane = MorvaneStyle,
	azgor = AZGOR,
	azgor = AzgorStyle,
	hrimvald = HRIMVALD,
	hrimvald = HrimvaldStyle, -- his own file (bossy.anim-hrimvald, 2026-12-23)
} :: { [string]: any }

-- The states AnimLab `mob <id> <state>` shows for a boss besides Data/BipedStyles' (`boss <id> <attack or pattern>`
-- shows the rest by their server timing).
BossStyles.LAB_STATES = {
	"chop",
	"hack",
	"overhead",
	"sweep",
	"whirlwind",
	"splitter",
	"boulder",
	"axeThrow",
	"axeFan",
	"bombs",
	"rage",
	"stagger",
	"dismiss",
	"soulOrbs",
	"soulVolley",
	"curse",
	"deathRing",
	"soulReap",
	"brand",
	"requiem",
	"spiral",
	"hew",
	"rend",
	"smash",
	"flameWall",
	"meteor",
	"inferno",
	"eruption",
	"volcano",
	"fireballs",
	"magma",
	"fist",
	"backfist",
	"hammer",
	"fistSlam",
	"stomp",
	"spikes",
	"avalanche",
	"shatter",
	"winter",
	"shardRain",
	"javelins",
	"walls",
	"leap",
	"enraged",
	"shielded",
}

return BossStyles
