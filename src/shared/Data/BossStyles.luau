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

---------------------------------------------------------------- Hrimvald

-- Hrimvald, the frost giant of the barrow (the world boss: a colossus of ice and stone fighting with his bare
-- fists): slow and enormous. His stride takes seconds and the ground takes his weight at every step; he stands a
-- little hunched with the head lowered, glowering, the huge fists hanging forward and apart. His blows are long hauls
-- of the whole body, his calls of ice raised to the sky; he moves like a landslide.
local HV_GUARD: Pose = {
	py = -0.06,
	ppitch = 0.05,
	pyaw = -0.06,
	syaw = 0.04,
	spitch = 0.2,
	hpitch = 0.06,
	cRu = 0.2,
	cLu = 0.2,
	cRf = 0.15,
	cLf = 0.15,
	aRp = 0.35,
	aRo = 0.45,
	aRy = 0.1,
	eR = 0.75,
	wRp = -0.1,
	aLp = 0.35,
	aLo = 0.45,
	aLy = 0.1,
	eL = 0.75,
	wLp = -0.1,
	fLz = -0.1,
	fLx = -0.1,
	fRz = 0.08,
	fRx = 0.1,
	fRyaw = -0.15,
	fLyaw = 0.1,
}
local function hv(over: Pose): Pose
	return from(HV_GUARD, over)
end

local HRIMVALD = {
	clips = CLIPS,
	guard = HV_GUARD,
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
	flinch = flinch(0.25),
	boss = {
		dip = 0.06,
		roll = 0.05,
		lean = 0.08,
		wide = 0.05,
		calm = 0.5,
		scan = 0.35,
		breath = { 4.2, 0.04 },
		castDamp = 0.92,
		-- enraged: the shoulders hunched up, the fists raised before the chest, the head pushed forward
		rage = hv({
			py = -0.1,
			spitch = 0.3,
			hpitch = -0.15,
			cRu = 0.35,
			cLu = 0.35,
			aRp = 0.95,
			aRo = 0.55,
			aRy = 0.3,
			eR = 1.55,
			aLp = 0.95,
			aLo = 0.55,
			aLy = 0.3,
			eL = 1.55,
			fLx = -0.13,
			fRx = 0.13,
		}),
		roar = "roar",
		rageRoar = "rage",
		stagger = "stagger",
		roarHit = 1.2,
	},
	actions = {} :: { [string]: Action },
}
local HA = HRIMVALD.actions

-- the fist (the regular blow): the right fist hauled back past the hip with the shoulder turned away, then a huge
-- hook through the target with the body wrung after it
local function hook(side: string): Action
	local s = side
	local o = if s == "R" then "L" else "R"
	local sign = if s == "R" then 1 else -1
	local back: Pose = hv({
		py = -0.1,
		pz = 0.04,
		pyaw = -0.35 * sign,
		syaw = -0.42 * sign,
		spitch = 0.18,
		hyaw = 0.35 * sign,
	})
	back["a" .. s .. "p"] = 0.6
	back["a" .. s .. "o"] = 0.75
	back["a" .. s .. "y"] = -0.45
	back["e" .. s] = 1.6
	back["c" .. s .. "u"] = 0.35
	back["a" .. o .. "p"] = 0.9
	back["a" .. o .. "o"] = 0.35
	back["a" .. o .. "y"] = 0.55
	back["e" .. o] = 1.2
	local hit: Pose = hv({
		py = -0.18,
		pz = -0.1,
		pyaw = 0.32 * sign,
		syaw = 0.45 * sign,
		spitch = 0.32,
		hyaw = -0.2 * sign,
		fLz = -0.24,
	})
	hit["a" .. s .. "p"] = 1.4
	hit["a" .. s .. "o"] = 0.35
	hit["a" .. s .. "y"] = 0.9
	hit["e" .. s] = 0.55
	hit["c" .. s .. "f"] = 0.35
	hit["a" .. o .. "p"] = 0.2
	hit["a" .. o .. "o"] = 0.6
	hit["a" .. o .. "y"] = 0
	hit["e" .. o] = 1.0
	local after = table.clone(hit)
	after.pyaw = 0.4 * sign
	after.syaw = 0.55 * sign
	after["a" .. s .. "y"] = 1.1
	after["e" .. s] = 0.75
	return {
		strike = 0.17,
		follow = 0.38,
		recover = 0.5,
		legs = true,
		lag = { head = 0.07, free = 0.07 },
		keys = {
			key("A", 1, "inout", back),
			key("S", 1, "in", hit),
			key("F", 1, "out", after),
			key("R", 1, "inout", HV_GUARD),
		},
	}
end
HA.fist = hook("R")
-- the backfist (the second regular blow): the left fist swung back across the body, then a hook with the left
HA.backfist = hook("L")

-- the hammer (the fourth regular blow): both fists locked together high over the head, then brought down like a
-- hammer onto the target
local HV_LOCK_UP: Pose = hv({
	py = -0.02,
	pz = 0.05,
	pyaw = 0,
	syaw = 0,
	spitch = -0.2,
	hpitch = -0.2,
	cRu = 0.5,
	cLu = 0.5,
	aRp = 2.75,
	aRo = 0.15,
	aRy = 0.45,
	eR = 1.3,
	wRp = 0.3,
	aLp = 2.75,
	aLo = 0.15,
	aLy = 0.45,
	eL = 1.3,
	wLp = 0.3,
})
local HV_LOCK_DOWN: Pose = hv({
	py = -0.28,
	pz = -0.14,
	pyaw = 0,
	ppitch = 0.25,
	syaw = 0,
	spitch = 0.62,
	hpitch = 0.2,
	cRu = 0.1,
	cLu = 0.1,
	cRf = 0.35,
	cLf = 0.35,
	aRp = 0.75,
	aRo = 0.1,
	aRy = 0.55,
	eR = 0.2,
	wRp = -0.3,
	aLp = 0.75,
	aLo = 0.1,
	aLy = 0.55,
	eL = 0.2,
	wLp = -0.3,
	fLz = -0.3,
	fRz = 0.12,
})
HA.hammer = {
	strike = 0.18,
	follow = 0.45,
	recover = 0.55,
	legs = true,
	lag = { head = 0.07 },
	keys = {
		key("A", 1, "out", HV_LOCK_UP),
		key("S", 1, "in", HV_LOCK_DOWN),
		key("F", 0.5, "out", from(HV_LOCK_DOWN, { py = -0.3, spitch = 0.66 })),
		key("F", 1, "inout", from(HV_LOCK_DOWN, { py = -0.24, spitch = 0.52 })),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the fist slam (an 80 degree cone, W 1.4): the right fist raised high behind his head with the left reaching for
-- the target, then the fist driven down into the ground before him, the body bowing after it
HA.fistSlam = {
	strike = 0.2,
	follow = 0.5,
	recover = 0.6,
	legs = true,
	lag = { head = 0.07, free = 0.08 },
	keys = {
		key(
			"A",
			0.6,
			"inout",
			hv({
				py = -0.06,
				pz = 0.05,
				pyaw = -0.3,
				syaw = -0.3,
				spitch = -0.1,
				hyaw = 0.3,
				hpitch = -0.1,
				cRu = 0.5,
				aRp = 2.6,
				aRo = 0.7,
				aRy = -0.15,
				eR = 1.6,
				wRp = 0.3,
				aLp = 1.3,
				aLo = 0.3,
				aLy = 0.45,
				eL = 0.3,
			})
		),
		key(
			"A",
			1,
			"out",
			hv({
				tremble = 0.012,
				py = -0.04,
				pz = 0.06,
				pyaw = -0.35,
				syaw = -0.35,
				spitch = -0.16,
				hyaw = 0.35,
				hpitch = -0.12,
				cRu = 0.55,
				aRp = 2.8,
				aRo = 0.7,
				aRy = -0.2,
				eR = 1.7,
				wRp = 0.35,
				aLp = 1.35,
				aLo = 0.3,
				aLy = 0.5,
				eL = 0.25,
			})
		),
		key(
			"S",
			1,
			"in",
			hv({
				py = -0.34,
				pz = -0.16,
				pyaw = 0.15,
				ppitch = 0.3,
				syaw = 0.25,
				spitch = 0.7,
				hyaw = -0.1,
				hpitch = 0.15,
				cRu = 0.1,
				cRf = 0.4,
				aRp = 0.85,
				aRo = 0.15,
				aRy = 0.4,
				eR = 0.1,
				wRp = -0.3,
				aLp = 0.2,
				aLo = 0.75,
				aLy = 0,
				eL = 0.6,
				fLz = -0.34,
				fRz = 0.14,
			})
		),
		key(
			"F",
			0.6,
			"out",
			hv({
				py = -0.36,
				pz = -0.16,
				pyaw = 0.15,
				ppitch = 0.32,
				syaw = 0.25,
				spitch = 0.74,
				hyaw = -0.1,
				hpitch = 0.1,
				cRf = 0.4,
				aRp = 0.8,
				aRo = 0.15,
				aRy = 0.4,
				eR = 0.12,
				aLp = 0.2,
				aLo = 0.75,
				eL = 0.6,
				fLz = -0.34,
				fRz = 0.14,
			})
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the boulder (W about 0.85 to the release, the rock landing at the cast's 1.6 s): he digs both hands under a block of
-- ice and stone, heaves it over his head and hurls it, the body following through
HA.boulder = {
	strike = 0.2,
	follow = 0.45,
	recover = 0.6,
	legs = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			0.35,
			"inout",
			hv({
				py = -0.38,
				ppitch = 0.5,
				spitch = 0.55,
				hpitch = -0.1,
				aRp = 0.6,
				aRo = 0.35,
				aRy = 0.35,
				eR = 0.4,
				aLp = 0.6,
				aLo = 0.35,
				aLy = 0.35,
				eL = 0.4,
				fLx = -0.14,
				fRx = 0.14,
			})
		),
		key(
			"A",
			1,
			"out",
			hv({
				tremble = 0.02,
				py = -0.08,
				pz = 0.08,
				ppitch = -0.08,
				spitch = -0.38,
				hpitch = -0.3,
				cRu = 0.55,
				cLu = 0.55,
				aRp = 2.95,
				aRo = 0.5,
				aRy = 0.15,
				eR = 1.35,
				wRp = 0.4,
				aLp = 2.95,
				aLo = 0.5,
				aLy = 0.15,
				eL = 1.35,
				wLp = 0.4,
				fLz = -0.15,
				fRz = 0.3,
			})
		),
		key(
			"S",
			1,
			"in",
			hv({
				py = -0.22,
				pz = -0.18,
				ppitch = 0.25,
				spitch = 0.5,
				hpitch = -0.15,
				cRf = 0.3,
				cLf = 0.3,
				aRp = 1.3,
				aRo = 0.25,
				aRy = 0.2,
				eR = 0.15,
				wRp = -0.3,
				aLp = 1.3,
				aLo = 0.25,
				aLy = 0.2,
				eL = 0.15,
				wLp = -0.3,
				fLz = -0.42,
				fRz = 0.3,
			})
		),
		key(
			"F",
			1,
			"out",
			hv({
				py = -0.24,
				pz = -0.18,
				ppitch = 0.3,
				spitch = 0.58,
				hpitch = -0.2,
				cRf = 0.3,
				cLf = 0.3,
				aRp = 0.8,
				aRo = 0.3,
				aRy = 0.25,
				eR = 0.3,
				aLp = 0.8,
				aLo = 0.3,
				aLy = 0.25,
				eL = 0.3,
				fLz = -0.42,
				fRz = 0.3,
			})
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the glacier stomp (W 2.2, a circle around him; the stomp ring rides it): the right knee drawn up high, the arms
-- raised for balance, the body leaning back and shaking under its own weight, then the foot and both fists come down
-- together, the whole body dropping into the shock
local HV_KNEE_UP: Pose = hv({
	py = 0.0,
	pz = 0.06,
	pyaw = 0.05,
	ppitch = -0.12,
	proll = 0.08,
	syaw = 0,
	spitch = -0.12,
	sroll = -0.05,
	hpitch = -0.25,
	cRu = 0.45,
	cLu = 0.45,
	aRp = 1.3,
	aRo = 1.0,
	aRy = -0.2,
	eR = 1.3,
	wRp = 0.2,
	aLp = 1.3,
	aLo = 1.0,
	aLy = -0.2,
	eL = 1.3,
	wLp = 0.2,
	fLz = 0.02,
	fLx = -0.06,
	fRz = -0.3,
	fRx = 0.06,
	fRy = 0.55,
	fRp = 0.25,
	fRyaw = 0,
})
local HV_STOMP: Pose = hv({
	py = -0.3,
	pz = -0.06,
	pyaw = 0,
	ppitch = 0.28,
	syaw = 0,
	spitch = 0.55,
	hpitch = 0.1,
	cRu = 0.1,
	cLu = 0.1,
	cRf = 0.35,
	cLf = 0.35,
	aRp = 0.5,
	aRo = 0.4,
	aRy = 0.35,
	eR = 0.4,
	wRp = -0.3,
	aLp = 0.5,
	aLo = 0.4,
	aLy = 0.35,
	eL = 0.4,
	wLp = -0.3,
	fLz = 0.05,
	fLx = -0.12,
	fRz = -0.3,
	fRx = 0.14,
	fRyaw = 0,
})
HA.stomp = {
	strike = 0.2,
	follow = 0.6,
	recover = 0.7,
	legs = true,
	full = true,
	lag = { head = 0.06, free = 0.03 },
	keys = {
		key("A", 0.45, "inout", HV_KNEE_UP),
		key("A", 0.8, "inout", from(HV_KNEE_UP, { tremble = 0.012, fRy = 0.6, py = 0.02 })),
		key("A", 1, "out", from(HV_KNEE_UP, { tremble = 0.022, fRy = 0.62, py = 0.03, spitch = -0.16 })),
		key("S", 1, "in", HV_STOMP),
		key("F", 0.5, "out", from(HV_STOMP, { py = -0.33, spitch = 0.6, tremble = 0.006 })),
		key("F", 1, "inout", from(HV_STOMP, { py = -0.24, spitch = 0.42 })),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the ice spikes (W 2.0, spikes running down a 50 stud line): the right fist raised high, the body turned away and
-- shaking, then punched down into the ground on one knee; the spikes burst out along the line while he holds it there
HA.spikes = {
	strike = 0.2,
	follow = 0.6,
	recover = 0.65,
	legs = true,
	full = true,
	lag = { head = 0.06, free = 0.07 },
	keys = {
		key(
			"A",
			0.6,
			"inout",
			hv({
				py = -0.1,
				pz = 0.06,
				pyaw = -0.35,
				syaw = -0.35,
				spitch = -0.05,
				hyaw = 0.35,
				cRu = 0.5,
				aRp = 2.7,
				aRo = 0.5,
				aRy = -0.1,
				eR = 1.2,
				wRp = 0.3,
				aLp = 0.8,
				aLo = 0.6,
				aLy = 0.3,
				eL = 0.6,
				fLz = -0.25,
				fRz = 0.2,
			})
		),
		key(
			"A",
			1,
			"out",
			hv({
				tremble = 0.018,
				py = -0.08,
				pz = 0.07,
				pyaw = -0.4,
				syaw = -0.4,
				spitch = -0.12,
				hyaw = 0.4,
				cRu = 0.55,
				aRp = 2.9,
				aRo = 0.5,
				aRy = -0.15,
				eR = 1.0,
				wRp = 0.35,
				aLp = 0.85,
				aLo = 0.6,
				aLy = 0.3,
				eL = 0.55,
				fLz = -0.25,
				fRz = 0.2,
			})
		),
		key(
			"S",
			1,
			"in",
			hv({
				py = -0.5,
				pz = -0.1,
				pyaw = 0.1,
				ppitch = 0.35,
				syaw = 0.15,
				spitch = 0.6,
				hyaw = -0.1,
				hpitch = -0.1,
				cRu = 0.1,
				cRf = 0.4,
				aRp = 0.75,
				aRo = 0.1,
				aRy = 0.3,
				eR = 0.08,
				wRp = -0.5,
				aLp = 0.4,
				aLo = 0.75,
				aLy = 0,
				eL = 0.6,
				fLz = -0.42,
				fLx = -0.14,
				fRz = 0.42,
				fRx = 0.14,
				fRy = 0.08,
				fRp = -0.9,
			})
		),
		key(
			"F",
			0.7,
			"inout",
			hv({
				tremble = 0.006,
				py = -0.5,
				pz = -0.1,
				pyaw = 0.1,
				ppitch = 0.35,
				syaw = 0.15,
				spitch = 0.62,
				hyaw = -0.1,
				hpitch = -0.2,
				cRf = 0.4,
				aRp = 0.72,
				aRo = 0.1,
				aRy = 0.3,
				eR = 0.1,
				wRp = -0.5,
				aLp = 0.4,
				aLo = 0.75,
				eL = 0.6,
				fLz = -0.42,
				fLx = -0.14,
				fRz = 0.42,
				fRx = 0.14,
				fRy = 0.08,
				fRp = -0.9,
			})
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the avalanche and the ice blocks (W 2.2, blocks falling from the sky): both arms raised to the sky with the head
-- thrown back, calling the ice down, then the arms dragged down as it lands
local HV_SKY: Pose = hv({
	py = -0.04,
	pz = 0.05,
	pyaw = 0,
	syaw = 0,
	spitch = -0.3,
	hpitch = -0.6,
	cRu = 0.55,
	cLu = 0.55,
	aRp = 2.85,
	aRo = 0.6,
	aRy = -0.05,
	eR = 0.3,
	wRp = 0.4,
	aLp = 2.85,
	aLo = 0.6,
	aLy = -0.05,
	eL = 0.3,
	wLp = 0.4,
})
HA.avalanche = {
	strike = 0.24,
	follow = 0.5,
	recover = 0.6,
	legs = true,
	lag = { head = 0.07 },
	keys = {
		key("A", 0.4, "inout", HV_SKY),
		key("A", 1, "inout", from(HV_SKY, { tremble = 0.018, spitch = -0.34, hpitch = -0.65 })),
		key("S", 1, "in", from(HV_LOCK_DOWN, { aRo = 0.5, aLo = 0.5, aRy = 0.2, aLy = 0.2, eR = 0.3, eL = 0.3 })),
		key(
			"F",
			1,
			"out",
			from(HV_LOCK_DOWN, { py = -0.24, spitch = 0.5, aRo = 0.5, aLo = 0.5, aRy = 0.2, aLy = 0.2 })
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the shatter stone (W 3.5, a blow the party shares in one circle): a deep crouch, a ponderous jump with both fists
-- locked over his head, and the landing slam that shatters the ground under the circle
HA.shatter = {
	strike = 0.45,
	follow = 0.6,
	recover = 0.8,
	legs = true,
	full = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			0.5,
			"inout",
			hv({
				py = -0.38,
				ppitch = 0.45,
				spitch = 0.45,
				hpitch = -0.3,
				aRp = -0.5,
				aRo = 0.45,
				aRy = 0,
				eR = 0.5,
				aLp = -0.5,
				aLo = 0.45,
				aLy = 0,
				eL = 0.5,
				fLz = -0.08,
				fRz = 0.08,
				fLx = -0.14,
				fRx = 0.14,
			})
		),
		key(
			"A",
			1,
			"out",
			hv({
				tremble = 0.022,
				py = -0.44,
				ppitch = 0.5,
				spitch = 0.48,
				hpitch = -0.38,
				aRp = -0.7,
				aRo = 0.45,
				aRy = 0,
				eR = 0.45,
				aLp = -0.7,
				aLo = 0.45,
				aLy = 0,
				eL = 0.45,
				fLz = -0.08,
				fRz = 0.08,
				fLx = -0.14,
				fRx = 0.14,
			})
		),
		key(
			"S",
			0.5,
			"out",
			from(HV_LOCK_UP, { air = 0.55, py = 0.0, fLy = 0.12, fRy = 0.16, fLp = -0.4, fRp = -0.45 })
		),
		key("S", 1, "in", from(HV_LOCK_DOWN, { py = -0.42, ppitch = 0.4, spitch = 0.7, fLx = -0.14, fRx = 0.14 })),
		key(
			"F",
			0.6,
			"out",
			from(HV_LOCK_DOWN, { tremble = 0.008, py = -0.44, ppitch = 0.42, spitch = 0.72, fLx = -0.14, fRx = 0.14 })
		),
		key("F", 1, "inout", from(HV_LOCK_DOWN, { py = -0.3, spitch = 0.5 })),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the frost brand (W 1.2, a mark on one fighter): the left hand pointing at the marked one, a fist of frost
-- gathered in the right
HA.brand = {
	strike = 0.16,
	follow = 0.5,
	recover = 0.5,
	legs = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			1,
			"inout",
			hv({
				pyaw = 0.25,
				syaw = 0.25,
				spitch = 0.1,
				hyaw = -0.2,
				aLp = 1.6,
				aLo = 0.4,
				aLy = 0.8,
				eL = 1.9,
				wLp = 0.2,
				aRp = 0.9,
				aRo = 0.5,
				aRy = 0.4,
				eR = 1.7,
			})
		),
		key(
			"S",
			1,
			"in",
			hv({
				py = -0.1,
				pz = -0.06,
				pyaw = -0.2,
				syaw = -0.25,
				spitch = 0.16,
				hyaw = 0.15,
				cLf = 0.35,
				aLp = 1.5,
				aLo = 0.1,
				aLy = 0.2,
				eL = 0.05,
				wLp = -0.4,
				aRp = 0.6,
				aRo = 0.5,
				aRy = 0.3,
				eR = 1.8,
				fLz = -0.2,
			})
		),
		key(
			"F",
			1,
			"inout",
			hv({
				py = -0.1,
				pz = -0.06,
				pyaw = -0.18,
				syaw = -0.22,
				spitch = 0.16,
				hyaw = 0.12,
				cLf = 0.35,
				aLp = 1.45,
				aLo = 0.12,
				aLy = 0.2,
				eL = 0.1,
				aRp = 0.6,
				aRo = 0.5,
				aRy = 0.3,
				eR = 1.7,
				fLz = -0.2,
			})
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the endless winter (a 6 s channel: damage breaks it, then he staggers 4 s): he sinks onto one knee with the arms
-- crossed over the chest and the head bowed, the frost gathering in him (the shaking grows over the long cast), then
-- rises and flings the arms wide, the nova bursting from him
local HV_HUDDLE: Pose = hv({
	py = -0.48,
	pz = -0.04,
	pyaw = 0,
	ppitch = 0.25,
	syaw = 0,
	spitch = 0.55,
	hpitch = 0.55,
	cRu = 0,
	cLu = 0,
	cRf = 0.4,
	cLf = 0.4,
	aRp = 1.0,
	aRo = 0.05,
	aRy = 1.4,
	eR = 1.95,
	wRp = 0.2,
	aLp = 1.0,
	aLo = 0.05,
	aLy = 1.4,
	eL = 1.95,
	wLp = 0.2,
	fLz = -0.42,
	fLx = -0.14,
	fRz = 0.42,
	fRx = 0.14,
	fRy = 0.08,
	fRp = -0.9,
})
local HV_NOVA: Pose = hv({
	py = -0.04,
	pz = -0.03,
	pyaw = 0,
	ppitch = -0.05,
	syaw = 0,
	spitch = -0.3,
	hpitch = -0.55,
	cRu = 0.45,
	cLu = 0.45,
	cRf = -0.35,
	cLf = -0.35,
	aRp = 0.6,
	aRo = 1.45,
	aRy = -0.3,
	eR = 0.15,
	wRp = 0.25,
	aLp = 0.6,
	aLo = 1.45,
	aLy = -0.3,
	eL = 0.15,
	wLp = 0.25,
	fLx = -0.15,
	fRx = 0.15,
})
HA.winter = {
	strike = 0.3,
	follow = 0.8,
	recover = 0.7,
	legs = true,
	full = true,
	lag = { head = 0.08 },
	keys = {
		key("A", 0.15, "inout", HV_HUDDLE),
		key("A", 0.5, "inout", from(HV_HUDDLE, { tremble = 0.006 })),
		key("A", 0.8, "inout", from(HV_HUDDLE, { tremble = 0.014, spitch = 0.6, hpitch = 0.6 })),
		key("A", 1, "in", from(HV_HUDDLE, { tremble = 0.026, py = -0.5, spitch = 0.62, hpitch = 0.62 })),
		key("S", 1, "out", HV_NOVA),
		key("F", 0.7, "inout", from(HV_NOVA, { tremble = 0.012 })),
		key(
			"F",
			1,
			"inout",
			from(HV_NOVA, { spitch = -0.1, hpitch = -0.25, aRo = 1.15, aLo = 1.15, aRp = 0.45, aLp = 0.45 })
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the shard rain (W 1.1, then shards falling for about a second): the right fist thrust up at the sky and held there
-- while the shards come down, the head thrown back, the left arm wide
local HV_FIST_SKY: Pose = hv({
	py = -0.06,
	pz = 0.03,
	pyaw = 0.1,
	syaw = 0.1,
	spitch = -0.22,
	hpitch = -0.55,
	cRu = 0.6,
	aRp = 2.95,
	aRo = 0.35,
	aRy = 0.05,
	eR = 0.15,
	wRp = 0.2,
	aLp = 0.5,
	aLo = 1.1,
	aLy = -0.1,
	eL = 0.5,
})
HA.shardRain = {
	strike = 0.18,
	follow = 0.35,
	recover = 0.55,
	legs = true,
	channel = true,
	lag = { head = 0.07, free = 0.06 },
	keys = {
		key(
			"A",
			1,
			"inout",
			hv({
				py = -0.2,
				ppitch = 0.2,
				spitch = 0.35,
				hpitch = 0.1,
				cRf = 0.3,
				aRp = 0.6,
				aRo = 0.2,
				aRy = 0.6,
				eR = 1.9,
				wRp = 0.3,
				aLp = 0.3,
				aLo = 0.6,
				eL = 0.8,
			})
		),
		key("S", 1, "out", HV_FIST_SKY),
		key("H", 0.5, "inout", from(HV_FIST_SKY, { tremble = 0.01, hpitch = -0.5 })),
		key("H", 1, "inout", from(HV_FIST_SKY, { tremble = 0.006, hpitch = -0.45, spitch = -0.18 })),
		key("F", 1, "inout", from(HV_FIST_SKY, { spitch = 0.05, hpitch = -0.1, aRp = 2.0, eR = 0.8 })),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the frost breath (W 1.5, then a cone of frost sweeping 120 degrees for 2.4 s): he draws a long breath, rearing back
-- with the chest swelling and the arms drawn back, then leans forward and breathes, the head and the chest turning
-- with the cone (`turn`; the feet take a fifth of it), the arms braced
local HV_BREATHE: Pose = hv({
	py = -0.16,
	pz = -0.08,
	pyaw = 0,
	ppitch = 0.15,
	syaw = 0,
	spitch = 0.38,
	hpitch = -0.35,
	cRu = 0.35,
	cLu = 0.35,
	aRp = 0.25,
	aRo = 0.8,
	aRy = -0.1,
	eR = 1.1,
	wRp = 0.2,
	aLp = 0.25,
	aLo = 0.8,
	aLy = -0.1,
	eL = 1.1,
	wLp = 0.2,
	fLz = -0.24,
	fRz = 0.16,
})
HA.breath = {
	strike = 0.2,
	follow = 0.4,
	recover = 0.6,
	legs = true,
	channel = true,
	turnFeet = 0.2,
	lag = { head = 0.05 },
	keys = {
		key(
			"A",
			0.7,
			"inout",
			hv({
				py = -0.04,
				pz = 0.08,
				pyaw = 0,
				ppitch = -0.12,
				syaw = 0,
				spitch = -0.35,
				hpitch = -0.6,
				cRu = 0.5,
				cLu = 0.5,
				cRf = -0.3,
				cLf = -0.3,
				aRp = -0.35,
				aRo = 0.6,
				aRy = -0.2,
				eR = 0.8,
				aLp = -0.35,
				aLo = 0.6,
				aLy = -0.2,
				eL = 0.8,
				fLz = -0.16,
				fRz = 0.16,
			})
		),
		key(
			"A",
			1,
			"out",
			hv({
				tremble = 0.01,
				py = -0.02,
				pz = 0.09,
				pyaw = 0,
				ppitch = -0.14,
				syaw = 0,
				spitch = -0.4,
				hpitch = -0.65,
				cRu = 0.55,
				cLu = 0.55,
				cRf = -0.35,
				cLf = -0.35,
				aRp = -0.4,
				aRo = 0.6,
				aRy = -0.2,
				eR = 0.75,
				aLp = -0.4,
				aLo = 0.6,
				aLy = -0.2,
				eL = 0.75,
				fLz = -0.16,
				fRz = 0.16,
			})
		),
		key("S", 1, "in", HV_BREATHE),
		key("H", 0.5, "inout", from(HV_BREATHE, { tremble = 0.008, hpitch = -0.32 })),
		key("H", 1, "inout", from(HV_BREATHE, { tremble = 0.008, hpitch = -0.3, spitch = 0.36 })),
		key("F", 1, "out", from(HV_BREATHE, { py = -0.12, spitch = 0.25, hpitch = -0.1 })),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the javelins (W 1.1, seven icicles in a fan at a fighter): an icicle formed in the right hand cocked far back over
-- the shoulder, the left arm pointing the way, then hurled with a step and the whole body
HA.javelins = {
	strike = 0.17,
	follow = 0.4,
	recover = 0.5,
	legs = true,
	lag = { head = 0.05, free = 0.07 },
	keys = {
		key(
			"A",
			1,
			"inout",
			hv({
				py = -0.1,
				pz = 0.08,
				pyaw = -0.45,
				syaw = -0.4,
				spitch = -0.05,
				hyaw = 0.45,
				cRu = 0.45,
				aRp = 2.2,
				aRo = 0.9,
				aRy = -0.6,
				eR = 1.6,
				wRp = 0.4,
				aLp = 1.45,
				aLo = 0.3,
				aLy = 0.45,
				eL = 0.15,
				fLz = -0.28,
				fRz = 0.28,
			})
		),
		key(
			"S",
			1,
			"in",
			hv({
				py = -0.2,
				pz = -0.16,
				pyaw = 0.35,
				syaw = 0.45,
				spitch = 0.38,
				hyaw = -0.2,
				cRf = 0.35,
				aRp = 1.35,
				aRo = 0.2,
				aRy = 0.6,
				eR = 0.1,
				wRp = -0.4,
				aLp = 0.1,
				aLo = 0.7,
				aLy = -0.2,
				eL = 0.8,
				fLz = -0.44,
				fRz = 0.28,
			})
		),
		key(
			"F",
			1,
			"out",
			hv({
				py = -0.2,
				pz = -0.16,
				pyaw = 0.42,
				syaw = 0.55,
				spitch = 0.42,
				hyaw = -0.25,
				cRf = 0.35,
				aRp = 0.9,
				aRo = 0.2,
				aRy = 1.0,
				eR = 0.3,
				aLp = 0,
				aLo = 0.75,
				eL = 0.9,
				fLz = -0.44,
				fRz = 0.28,
			})
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the glacier walls (W 2.2, walls of ice rising and sliding across the barrow): crouched with both palms turned up
-- under the ground, he heaves them up with a straining lift of the whole body, the arms rising to the head
HA.walls = {
	strike = 0.3,
	follow = 0.55,
	recover = 0.6,
	legs = true,
	full = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			0.5,
			"inout",
			hv({
				py = -0.42,
				ppitch = 0.4,
				spitch = 0.55,
				hpitch = -0.2,
				cRf = 0.2,
				cLf = 0.2,
				aRp = 0.55,
				aRo = 0.55,
				aRy = 0.05,
				eR = 0.4,
				wRp = -0.7,
				aLp = 0.55,
				aLo = 0.55,
				aLy = 0.05,
				eL = 0.4,
				wLp = -0.7,
				fLx = -0.16,
				fRx = 0.16,
				fLz = -0.06,
				fRz = 0.06,
			})
		),
		key(
			"A",
			1,
			"in",
			hv({
				tremble = 0.022,
				py = -0.4,
				ppitch = 0.35,
				spitch = 0.45,
				hpitch = -0.35,
				cRu = 0.3,
				cLu = 0.3,
				aRp = 0.75,
				aRo = 0.6,
				aRy = 0.05,
				eR = 0.7,
				wRp = -0.8,
				aLp = 0.75,
				aLo = 0.6,
				aLy = 0.05,
				eL = 0.7,
				wLp = -0.8,
				fLx = -0.16,
				fRx = 0.16,
				fLz = -0.06,
				fRz = 0.06,
			})
		),
		key(
			"S",
			1,
			"out",
			hv({
				py = -0.02,
				ppitch = -0.05,
				spitch = -0.25,
				hpitch = -0.45,
				cRu = 0.55,
				cLu = 0.55,
				aRp = 2.3,
				aRo = 0.75,
				aRy = 0.05,
				eR = 1.2,
				wRp = -0.5,
				aLp = 2.3,
				aLo = 0.75,
				aLy = 0.05,
				eL = 1.2,
				wLp = -0.5,
				fLx = -0.14,
				fRx = 0.14,
			})
		),
		key(
			"F",
			0.7,
			"inout",
			hv({
				tremble = 0.008,
				py = -0.02,
				spitch = -0.22,
				hpitch = -0.4,
				cRu = 0.55,
				cLu = 0.55,
				aRp = 2.35,
				aRo = 0.8,
				eR = 1.1,
				wRp = -0.5,
				aLp = 2.35,
				aLo = 0.8,
				eL = 1.1,
				wLp = -0.5,
				fLx = -0.14,
				fRx = 0.14,
			})
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the roar (the first aggro and the second phase): he beats his chest with both fists in turn, then throws the head
-- back and the arms wide in a bellow that shakes the barrow
local HV_BEAT_R: Pose = hv({
	spitch = -0.05,
	hpitch = -0.2,
	cRf = 0.3,
	aRp = 1.3,
	aRo = 0.15,
	aRy = 1.2,
	eR = 2.1,
	wRp = 0.2,
	aLp = 0.8,
	aLo = 0.6,
	aLy = 0.3,
	eL = 1.4,
})
local HV_BEAT_L: Pose = hv({
	spitch = -0.05,
	hpitch = -0.2,
	cLf = 0.3,
	aLp = 1.3,
	aLo = 0.15,
	aLy = 1.2,
	eL = 2.1,
	wLp = 0.2,
	aRp = 0.8,
	aRo = 0.6,
	aRy = 0.3,
	eR = 1.4,
})
HA.roar = {
	strike = 0.24,
	follow = 1.0,
	recover = 0.6,
	legs = true,
	lag = { head = 0.07 },
	keys = {
		key("A", 0.3, "in", HV_BEAT_R),
		key("A", 0.55, "in", HV_BEAT_L),
		key("A", 0.8, "in", HV_BEAT_R),
		key("A", 1, "in", HV_BEAT_L),
		key("S", 1, "out", HV_NOVA),
		key("F", 0.85, "inout", from(HV_NOVA, { tremble = 0.018, hpitch = -0.6 })),
		key(
			"F",
			1,
			"inout",
			from(HV_NOVA, { spitch = -0.1, hpitch = -0.3, aRp = 0.4, aLp = 0.4, aRo = 1.1, aLo = 1.1 })
		),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the rage (his last phase, the enrage): two heavy stamps, then a roar hunched at the fighters with both fists raised
-- and shaking
local HV_FURY: Pose = hv({
	py = -0.16,
	pz = -0.06,
	spitch = 0.38,
	hpitch = -0.45,
	cRu = 0.5,
	cLu = 0.5,
	aRp = 1.4,
	aRo = 0.85,
	aRy = 0,
	eR = 1.6,
	wRp = 0.2,
	aLp = 1.4,
	aLo = 0.85,
	aLy = 0,
	eL = 1.6,
	wLp = 0.2,
	fLx = -0.14,
	fRx = 0.14,
})
HA.rage = {
	strike = 0.2,
	follow = 0.9,
	recover = 0.6,
	legs = true,
	full = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			0.2,
			"out",
			hv({ py = -0.02, proll = -0.06, fLy = 0.3, fLz = -0.2, spitch = 0.1, aRo = 0.7, aLo = 0.7 })
		),
		key("A", 0.4, "in", hv({ py = -0.16, spitch = 0.3, fLz = -0.2, aRo = 0.6, aLo = 0.6 })),
		key(
			"A",
			0.65,
			"out",
			hv({ py = -0.02, proll = 0.06, fRy = 0.3, fRz = -0.1, fLz = -0.2, spitch = 0.1, aRo = 0.7, aLo = 0.7 })
		),
		key("A", 0.85, "in", hv({ py = -0.18, spitch = 0.32, fLz = -0.2, fRz = -0.05, aRo = 0.6, aLo = 0.6 })),
		key("A", 1, "inout", hv({ py = -0.1, spitch = 0.2, hpitch = 0.1, fLz = -0.2, fRz = -0.05 })),
		key("S", 1, "out", HV_FURY),
		key("F", 0.85, "inout", from(HV_FURY, { tremble = 0.024 })),
		key("F", 1, "inout", from(HV_FURY, { hpitch = -0.3, spitch = 0.3 })),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the stagger (the endless winter broken, 4 s): thrown back, then bent over, dazed, swaying on his feet
HA.stagger = staggerOf(HV_GUARD, 1.45)

HA.spawn = {
	strike = 0.4,
	follow = 0.4,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		key("A", 0, "lin", from(HV_HUDDLE, { hpitch = 0.6 })),
		key("S", 1, "out", from(HV_NOVA, { hpitch = -0.3 })),
		key("F", 1, "inout", HV_GUARD),
		key("R", 1, "inout", HV_GUARD),
	},
}

-- the death (about 6.5 s: a mountain falling, the look's clone fading over it): the last blow rocks him back with the
-- arms flung wide and the head back; he sways forward and back on failing legs, sinks onto both knees with the arms
-- hanging, holds there swaying, then topples forward like a felled tree onto his face
HA.death = {
	strike = 0.3,
	follow = 2.6,
	recover = 3.6,
	legs = true,
	hold = true,
	full = true,
	lag = { head = 0.14, free = 0.14 },
	keys = {
		key("S", 1, "out", from(HV_NOVA, { py = -0.05, pz = 0.1, spitch = -0.4, hpitch = -0.65, fRz = 0.25 })),
		key(
			"F",
			0.3,
			"inout",
			hv({
				py = -0.12,
				pz = -0.06,
				ppitch = 0.15,
				spitch = 0.35,
				hpitch = 0.3,
				sroll = 0.06,
				cRu = 0,
				cLu = 0,
				aRp = 0.25,
				aRo = 0.35,
				aRy = 0.1,
				eR = 0.4,
				aLp = 0.2,
				aLo = 0.35,
				aLy = 0.1,
				eL = 0.4,
				fLz = -0.25,
				fRz = 0.15,
			})
		),
		key(
			"F",
			0.55,
			"inout",
			hv({
				py = -0.16,
				pz = 0.06,
				ppitch = -0.05,
				spitch = 0.1,
				hpitch = 0.0,
				sroll = -0.08,
				hroll = -0.15,
				cRu = 0,
				cLu = 0,
				aRp = 0.1,
				aRo = 0.45,
				aRy = 0.05,
				eR = 0.3,
				aLp = 0.15,
				aLo = 0.45,
				aLy = 0.05,
				eL = 0.35,
				fLz = -0.2,
				fRz = 0.18,
			})
		),
		-- on both knees, the arms hanging
		key("F", 1, "in", {
			py = -0.57,
			pz = 0.06,
			ppitch = 0.12,
			proll = -0.04,
			spitch = 0.42,
			sroll = 0.06,
			hpitch = 0.6,
			hroll = 0.15,
			aRp = 0.1,
			aRo = 0.3,
			aRy = 0.15,
			eR = 0.3,
			wRp = 0.3,
			aLp = 0.05,
			aLo = 0.3,
			aLy = 0.15,
			eL = 0.35,
			fLz = 0.48,
			fRz = 0.55,
			fLx = -0.08,
			fRx = 0.1,
			fLy = 0.08,
			fRy = 0.08,
			fLp = -0.9,
			fRp = -0.9,
		}),
		key("R", 0.3, "inout", {
			py = -0.55,
			pz = 0.08,
			ppitch = 0.05,
			proll = 0.06,
			spitch = 0.3,
			sroll = -0.08,
			hpitch = 0.75,
			hroll = -0.25,
			hyaw = 0.15,
			aRp = 0.05,
			aRo = 0.25,
			aRy = 0.1,
			eR = 0.25,
			wRp = 0.3,
			aLp = 0,
			aLo = 0.25,
			aLy = 0.1,
			eL = 0.3,
			fLz = 0.48,
			fRz = 0.55,
			fLx = -0.08,
			fRx = 0.1,
			fLy = 0.08,
			fRy = 0.08,
			fLp = -0.9,
			fRp = -0.9,
		}),
		-- felled: face down, the arms thrown out to the sides
		key("R", 0.72, "in", {
			py = -0.84,
			pz = -0.42,
			ppitch = 1.42,
			proll = 0.05,
			spitch = 0.1,
			hpitch = -0.2,
			hyaw = -0.8,
			aRp = 0,
			aRo = 1.3,
			aRy = 0,
			eR = 0.35,
			aLp = 0,
			aLo = 1.3,
			aLy = 0,
			eL = 0.4,
			fLz = 0.55,
			fRz = 0.6,
			fLx = -0.06,
			fRx = 0.08,
			fLy = 0.02,
			fRy = 0.02,
			fLp = -1.3,
			fRp = -1.35,
		}),
		key("R", 0.86, "out", {
			py = -0.81,
			pz = -0.42,
			ppitch = 1.38,
			proll = 0.05,
			spitch = 0.08,
			hpitch = -0.25,
			hyaw = -0.85,
			aRp = 0.05,
			aRo = 1.3,
			aRy = 0,
			eR = 0.3,
			aLp = 0.05,
			aLo = 1.3,
			aLy = 0,
			eL = 0.35,
			fLz = 0.55,
			fRz = 0.6,
			fLx = -0.06,
			fRx = 0.08,
			fLy = 0.02,
			fRy = 0.02,
			fLp = -1.35,
			fRp = -1.4,
		}),
		key("R", 1, "inout", {
			py = -0.86,
			pz = -0.41,
			ppitch = 1.46,
			proll = 0.05,
			spitch = 0.05,
			hpitch = -0.25,
			hyaw = -0.85,
			aRp = 0,
			aRo = 1.3,
			aRy = 0,
			eR = 0.3,
			aLp = 0,
			aLo = 1.3,
			aLy = 0,
			eL = 0.35,
			fLz = 0.55,
			fRz = 0.6,
			fLx = -0.06,
			fRx = 0.08,
			fLy = 0.02,
			fRy = 0.02,
			fLp = -1.35,
			fRp = -1.4,
		}),
	},
}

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

---------------------------------------------------------------- the registry

BossStyles.STYLES = {
	grimrok = GrimrokStyle :: any,
	morvane = MORVANE,
	grimrok = mirrorStyle(GRIMROK),
	morvane = MorvaneStyle,
	azgor = AZGOR,
	azgor = AzgorStyle,
	hrimvald = HRIMVALD,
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
