--!strict
-- The motion of its kind (Data/BipedStyles; `a` in the game, `b` the other version for rating), 2026-12-23.
-- The fire salamander: a small raptor of a lizard, bent forward over quick short legs with the long tail held out behind
-- as its counterweight. It treads warily and looks about, runs low and nimble, opens with a whirl of the burning tail,
-- darts in to bite and rakes with either claw; killed, it pitches onto its chest and chin. The fire is drawn in with
-- the body reared up on the tail, then thrown out of the neck. The ears and the burning tail end come after the body
-- everywhere. The tail and the ears are driven by the pose keys this body has no use for
-- (Data/MonsterRigs/salamander.luau): cLf the whole tail to the left, tL the tail down, cRf / cRu its end to the right /
-- the flame tipped to the left, tR the ears back.
-- `b`: hunts in low bounds on both feet, fights with its claws first, and dies on its side, the tail curled behind it.

local MotionTimeline = require("../../Logic/MotionTimeline")

type Pose = { [string]: number }
type Key = MotionTimeline.Key

local function from(base: Pose, over: Pose): Pose
	local out = table.clone(base)
	for k, v in over do
		out[k] = v
	end
	return out
end

-- The model stands with its right foot ahead and the left one behind, both turned out: the feet's places under the
-- hips, from which every pose steps (leg lengths).
local RX, LX = -0.1, 0.1
local RZ, LZ = 0.06, -0.44
local HOME: { [string]: { at: string, from: number } } = {
	rz = { at = "fRz", from = RZ },
	lz = { at = "fLz", from = LZ },
	rx = { at = "fRx", from = RX },
	lx = { at = "fLx", from = LX },
}

-- `base` with `over` laid on; `rz` `lz` (`rx` `lx`) step the feet from their places, + back (+ to the right).
local function posed(base: Pose, over: Pose): Pose
	local out = from(base, over)
	for key, home in HOME do
		local step = over[key]
		if step then
			out[home.at] = home.from + step
			out[key] = nil :: any
		end
	end
	return out
end

-- At ease: half upright, the small hands held before the chest, the tail in a low easy bow.
local REST: Pose = {
	ppitch = 0.24,
	spitch = 0.1,
	hpitch = -0.32,
	aRp = 0.35,
	aLp = 0.35,
	aRo = 0.3,
	aLo = 0.3,
	aRy = 0.15,
	aLy = 0.15,
	eR = 1.35,
	eL = 1.35,
	wRp = -0.2,
	wLp = -0.2,
	fRx = RX,
	fLx = LX,
	fRz = RZ,
	fLz = LZ,
	fRyaw = 0.3,
	fLyaw = -0.7,
	cLf = 0.12,
	tL = 0.02,
}

-- On its guard: low on bent legs, the neck drawn in over them, the claws open, the tail lifted.
local GUARD = posed(REST, {
	py = -0.1,
	ppitch = 0.42,
	spitch = 0.16,
	hpitch = -0.55,
	aRp = 0.85,
	aLp = 0.85,
	aRo = 0.45,
	aLo = 0.45,
	eR = 1.5,
	eL = 1.5,
	rz = 0.16,
	lz = -0.14,
	rx = 0.05,
	lx = -0.05,
	tR = 0.12,
	tL = -0.04,
	cRu = 0.1,
})

local function g(over: Pose): Pose
	return posed(GUARD, over)
end

local function k(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- `pose` seen in a mirror: the arms, the turns and the tail change sides; the feet keep theirs (`rz` / `lz` are given
-- by the caller).
local function mirrored(pose: Pose): Pose
	local out: Pose = {}
	for key, v in pose do
		local first, side = string.sub(key, 1, 1), string.sub(key, 2, 2)
		if (first == "a" or first == "w" or first == "e") and (side == "R" or side == "L") then
			out[first .. (if side == "R" then "L" else "R") .. string.sub(key, 3)] = v
		elseif key == "rz" then
			out.lz = v
		elseif key == "lz" then
			out.rz = v
		elseif key == "fRy" then
			out.fLy = v
		elseif key == "fLy" then
			out.fRy = v
		elseif
			table.find({ "px", "pyaw", "proll", "syaw", "sroll", "hyaw", "hroll", "cLf", "cRf", "cRu", "cLu" }, key)
		then
			out[key] = -v
		else
			out[key] = v
		end
	end
	return out
end

-- A rake of the right claw (`mirror`: the left's): the body coils away with the arm cocked high, the weight on the
-- back leg; a quick step in and the claw comes across and down; the tail lashes the other way after it.
local function rake(mirror: boolean): any
	local function p(over: Pose): Pose
		return g(if mirror then mirrored(over) else over)
	end
	return {
		strike = 0.11,
		follow = 0.2,
		recover = 0.34,
		legs = true,
		keys = {
			k(
				"A",
				0.7,
				"inout",
				p({
					py = -0.2,
					pz = 0.2,
					pyaw = -0.35,
					ppitch = 0.22,
					spitch = -0.05,
					syaw = -0.5,
					hyaw = 0.7,
					hpitch = -0.25,
					aRp = 1.8,
					aRo = -0.1,
					aRy = -0.4,
					eR = 1.1,
					wRp = 0.5,
					aLp = 0.9,
					aLy = 0.5,
					rz = 0.2,
					lz = -0.1,
					cLf = 0.4,
					cRf = -0.2,
					tR = 0.45,
				})
			),
			k(
				"A",
				1,
				"out",
				p({
					py = -0.22,
					pz = 0.24,
					pyaw = -0.42,
					ppitch = 0.18,
					spitch = -0.1,
					syaw = -0.6,
					hyaw = 0.8,
					hpitch = -0.2,
					aRp = 2.15,
					aRo = -0.35,
					aRy = -0.55,
					eR = 1.0,
					wRp = 0.6,
					aLp = 1.0,
					aLy = 0.6,
					rz = 0.2,
					lz = -0.1,
					cLf = 0.5,
					cRf = -0.35,
					tR = 0.5,
				})
			),
			k(
				"S",
				1,
				"in",
				p({
					py = -0.22,
					pz = -0.55,
					pyaw = 0.2,
					ppitch = 0.5,
					spitch = 0.16,
					syaw = 0.3,
					hyaw = -0.5,
					hpitch = -0.45,
					aRp = 2.1,
					aRo = 0.05,
					aRy = 0.35,
					eR = 0.15,
					wRp = -0.3,
					aLp = -0.1,
					aLo = 0.7,
					eL = 1.2,
					rz = 0.2,
					lz = -0.85,
					cLf = 0.35,
					cRf = -0.5,
					tR = 0.5,
					tL = -0.15,
				})
			),
			k(
				"F",
				0.45,
				"out",
				p({
					py = -0.25,
					pz = -0.6,
					pyaw = 0.32,
					ppitch = 0.56,
					spitch = 0.24,
					syaw = 0.5,
					hyaw = -0.8,
					hpitch = -0.55,
					aRp = 1.35,
					aRo = 0.1,
					aRy = 0.95,
					eR = 0.5,
					wRp = -0.6,
					aLp = -0.3,
					aLo = 0.75,
					eL = 1.1,
					rz = 0.2,
					lz = -0.85,
					cLf = -0.35,
					cRf = -0.1,
					tR = 0.1,
					tL = -0.2,
				})
			),
			k(
				"F",
				1,
				"inout",
				p({
					py = -0.24,
					pz = -0.5,
					pyaw = 0.28,
					ppitch = 0.55,
					spitch = 0.25,
					syaw = 0.42,
					hyaw = -0.65,
					hpitch = -0.55,
					aRp = 0.9,
					aRo = 0.2,
					aRy = 0.8,
					eR = 0.9,
					aLp = 0.1,
					aLo = 0.6,
					rz = 0.2,
					lz = -0.85,
					cLf = -0.4,
					cRf = 0.45,
					tR = -0.05,
				})
			),
			k(
				"R",
				0.4,
				"inout",
				p({
					py = -0.12,
					pz = -0.15,
					rz = 0.2,
					lz = -0.5,
					fLy = 0.22,
					syaw = 0.2,
					cLf = -0.05,
					cRf = 0.25,
				})
			),
			k("R", 1, "inout", GUARD),
		},
	}
end

-- The bite: down on its haunches with the neck drawn back in an S, a dart in (both feet off the ground) with the jaw
-- first, a shake of the held prey, and a hop back.
local BITE = {
	strike = 0.16,
	follow = 0.26,
	recover = 0.42,
	legs = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			0.75,
			"inout",
			g({
				py = -0.3,
				pz = 0.24,
				ppitch = 0.3,
				spitch = -0.12,
				hpitch = -0.2,
				aRp = 0.2,
				aLp = 0.2,
				eR = 1.9,
				eL = 1.9,
				tR = 0.55,
				tL = 0.02,
				cLf = 0.2,
			})
		),
		k(
			"A",
			1,
			"out",
			g({
				py = -0.34,
				pz = 0.3,
				ppitch = 0.28,
				spitch = -0.2,
				hpitch = -0.15,
				aRp = 0.1,
				aLp = 0.1,
				eR = 2.0,
				eL = 2.0,
				tR = 0.65,
				tL = 0.04,
				cLf = 0.25,
			})
		),
		k(
			"S",
			0.5,
			"in",
			g({
				py = 0.0,
				pz = -0.45,
				ppitch = 0.72,
				spitch = 0.2,
				hpitch = -0.85,
				aRp = -0.2,
				aLp = -0.2,
				aRo = 0.7,
				aLo = 0.7,
				eR = 1.0,
				eL = 1.0,
				rz = 0.1,
				fRy = 0.12,
				lz = -0.6,
				fLy = 0.25,
				tR = 0.7,
				tL = -0.05,
			})
		),
		k(
			"S",
			1,
			"out",
			g({
				py = -0.2,
				pz = -1.05,
				ppitch = 0.85,
				spitch = 0.35,
				hpitch = -0.95,
				aRp = -0.3,
				aLp = -0.3,
				aRo = 0.8,
				aLo = 0.8,
				eR = 0.8,
				eL = 0.8,
				rz = -0.45,
				lz = -1.3,
				tR = 0.75,
				tL = -0.1,
				cRu = 0.0,
			})
		),
		k(
			"F",
			0.35,
			"inout",
			g({
				py = -0.24,
				pz = -1.05,
				ppitch = 0.8,
				spitch = 0.3,
				hpitch = -0.8,
				hyaw = 0.35,
				hroll = 0.3,
				aRp = 0.0,
				aLp = 0.0,
				rz = -0.45,
				lz = -1.3,
				tR = 0.2,
				tL = -0.35,
				cLf = -0.25,
				cRf = -0.3,
			})
		),
		k(
			"F",
			0.75,
			"inout",
			g({
				py = -0.24,
				pz = -1.02,
				ppitch = 0.78,
				spitch = 0.26,
				hpitch = -0.8,
				hyaw = -0.35,
				hroll = -0.3,
				rz = -0.45,
				lz = -1.3,
				tR = -0.1,
				tL = -0.22,
				cLf = 0.4,
				cRf = 0.35,
			})
		),
		k(
			"F",
			1,
			"inout",
			g({
				py = -0.24,
				pz = -0.95,
				ppitch = 0.7,
				hyaw = 0.05,
				rz = -0.45,
				lz = -1.3,
				tL = -0.05,
				cLf = 0.2,
			})
		),
		k(
			"R",
			0.45,
			"inout",
			g({
				py = 0.05,
				pz = -0.35,
				ppitch = 0.3,
				hpitch = -0.45,
				rz = 0.0,
				fRy = 0.2,
				lz = -0.6,
				fLy = 0.25,
				tR = -0.05,
				tL = 0.1,
				cLf = 0.0,
			})
		),
		k("R", 0.7, "in", g({ py = -0.2, pz = 0.05, tR = 0.3, tL = 0.05 })),
		k("R", 1, "inout", GUARD),
	},
}

-- The fire breath (and the venom kinds' pool, W 1.3): it sinks and gathers, then draws the air in, reared up tall on
-- legs and tail with the chest out and the arms spread; the whole body whips forward and the fire streams from the
-- neck held low, the head passing over the cone; the ears and the flame of the tail are blown back a beat later. It
-- ends out of breath.
local function breath(follow: number): any
	local function blow(over: Pose): Pose
		return g(from({
			py = -0.28,
			pz = -0.3,
			ppitch = 0.62,
			spitch = 0.3,
			hpitch = -0.72,
			aRp = -0.45,
			aLp = -0.45,
			aRo = 0.75,
			aLo = 0.75,
			eR = 0.7,
			eL = 0.7,
			rz = 0.3,
			lz = -0.6,
			tremble = 0.02,
		}, over))
	end
	return {
		strike = 0.18,
		follow = follow,
		recover = 0.55,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			k(
				"A",
				0.28,
				"inout",
				g({
					py = -0.32,
					ppitch = 0.55,
					spitch = 0.35,
					hpitch = -0.55,
					aRy = 0.5,
					aLy = 0.5,
					tR = -0.1,
					tL = 0.0,
				})
			),
			k(
				"A",
				0.8,
				"inout",
				g({
					py = 0.0,
					pz = 0.2,
					ppitch = -0.02,
					spitch = -0.5,
					hpitch = -0.2,
					aRp = 0.3,
					aLp = 0.3,
					aRo = 1.1,
					aLo = 1.1,
					eR = 1.2,
					eL = 1.2,
					tR = -0.25,
					tL = -0.12,
					cRu = 0.35,
				})
			),
			k(
				"A",
				1,
				"out",
				g({
					py = 0.03,
					pz = 0.26,
					ppitch = -0.08,
					spitch = -0.62,
					hpitch = -0.25,
					aRp = 0.2,
					aLp = 0.2,
					aRo = 1.25,
					aLo = 1.25,
					eR = 1.1,
					eL = 1.1,
					tR = 0.1,
					tL = -0.1,
					cRu = 0.45,
					tremble = 0.015,
				})
			),
			k("S", 1, "in", blow({ tR = 0.0, tL = 0.12, cRu = 0.3, hyaw = 0.25, syaw = 0.12 })),
			k("F", 0.16, "out", blow({ tR = 0.85, tL = -0.4, cRu = -0.25, hyaw = 0.3, syaw = 0.15 })),
			k("F", 0.5, "inout", blow({ tR = 0.7, tL = -0.28, cRu = 0.15, cLf = 0.3, hyaw = 0.0 })),
			k("F", 0.82, "inout", blow({ tR = 0.75, tL = -0.34, cLf = -0.1, hyaw = -0.3, syaw = -0.15 })),
			k("F", 1, "inout", blow({ pz = -0.2, tR = 0.4, tL = -0.1, hyaw = -0.2, hpitch = -0.55, tremble = 0 })),
			-- spent: the head sinks, a breath, back on its guard
			k(
				"R",
				0.45,
				"inout",
				g({
					py = -0.18,
					ppitch = 0.5,
					spitch = 0.32,
					hpitch = -0.4,
					aRp = 0.3,
					aLp = 0.3,
					eR = 1.0,
					eL = 1.0,
					rz = 0.16,
					lz = -0.35,
					fLy = 0.15,
					tR = 0.25,
					tL = 0.06,
				})
			),
			k("R", 1, "inout", GUARD),
		},
	}
end

-- The spit: a short gulp up and a snap of the neck, the shot leaving the mouth on the hit.
local function spit(): any
	return {
		strike = 0.12,
		follow = 0.18,
		recover = 0.36,
		legs = true,
		lag = { head = 0.03 },
		keys = {
			k(
				"A",
				1,
				"inout",
				g({
					py = -0.04,
					pz = 0.16,
					ppitch = 0.1,
					spitch = -0.35,
					hpitch = -0.2,
					aRo = 0.8,
					aLo = 0.8,
					tR = -0.1,
					tL = -0.1,
				})
			),
			k(
				"S",
				1,
				"in",
				g({
					py = -0.2,
					pz = -0.2,
					ppitch = 0.62,
					spitch = 0.3,
					hpitch = -0.75,
					aRp = 0,
					aLp = 0,
					lz = -0.45,
					tR = 0.2,
					tL = 0.05,
				})
			),
			k(
				"F",
				1,
				"out",
				g({
					py = -0.14,
					pz = -0.05,
					ppitch = 0.45,
					hpitch = -0.6,
					lz = -0.45,
					tR = 0.6,
					tL = -0.25,
				})
			),
			k("R", 1, "inout", GUARD),
		},
	}
end

-- The heavy blow (Elite II, W 1.8): it turns its back half round with the tail drawn far aside, shivering, then the
-- body unwinds and the burning tail comes over with both claws after it.
local HEAVY = {
	strike = 0.16,
	follow = 0.3,
	recover = 0.5,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		k(
			"A",
			0.45,
			"inout",
			g({
				py = -0.28,
				pz = 0.2,
				ppitch = 0.3,
				syaw = -0.55,
				pyaw = -0.4,
				hyaw = 0.8,
				aRp = 1.7,
				aLp = 1.3,
				aRo = 0.9,
				aLo = 0.4,
				cLf = 0.6,
				tR = 0.5,
				tL = -0.2,
			})
		),
		k(
			"A",
			1,
			"inout",
			g({
				py = 0.0,
				pz = 0.22,
				ppitch = -0.05,
				spitch = -0.4,
				syaw = -0.5,
				pyaw = -0.4,
				hyaw = 0.8,
				hpitch = -0.1,
				aRp = 2.6,
				aLp = 2.4,
				aRo = -0.3,
				aLo = -0.2,
				eR = 1.3,
				eL = 1.3,
				cLf = 0.7,
				cRf = -0.4,
				tR = 0.6,
				tL = -0.05,
				tremble = 0.03,
			})
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.31,
				pz = -0.65,
				pyaw = 0.2,
				ppitch = 0.8,
				spitch = 0.45,
				syaw = 0.3,
				hyaw = -0.3,
				hpitch = -0.9,
				aRp = 2.2,
				aLp = 2.1,
				aRo = 0.15,
				aLo = 0.2,
				eR = 0.2,
				eL = 0.3,
				rz = 0.1,
				lz = -0.95,
				cLf = -0.1,
				tR = 0.1,
				tL = -0.35,
			})
		),
		k(
			"F",
			0.4,
			"out",
			g({
				py = -0.33,
				pz = -0.65,
				pyaw = 0.25,
				ppitch = 0.8,
				spitch = 0.5,
				syaw = 0.4,
				hyaw = -0.4,
				hpitch = -0.9,
				aRp = 1.5,
				aLp = 1.5,
				aRy = 0.6,
				rz = 0.1,
				lz = -0.95,
				cLf = -0.6,
				cRf = 0.3,
				tR = 0.75,
				tL = -0.5,
			})
		),
		k(
			"F",
			1,
			"inout",
			g({
				py = -0.35,
				pz = -0.55,
				ppitch = 0.7,
				spitch = 0.35,
				syaw = 0.2,
				hpitch = -0.75,
				rz = 0.1,
				lz = -0.95,
				cLf = -0.2,
				tR = 0.2,
				tL = -0.05,
			})
		),
		k("R", 0.45, "inout", g({ py = -0.1, pz = -0.2, lz = -0.5, fLy = 0.2 })),
		k("R", 1, "inout", GUARD),
	},
}

-- The crush (Elite II, W 2.2): up on its toes with the claws over its head, a jump, and down with everything.
local CRUSH = {
	strike = 0.3,
	follow = 0.35,
	recover = 0.5,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		k("A", 0.35, "inout", g({ py = -0.34, ppitch = 0.5, spitch = 0.3, aRp = 0.1, aLp = 0.1, tR = 0.5 })),
		k(
			"A",
			1,
			"inout",
			g({
				py = 0.08,
				pz = 0.15,
				ppitch = -0.08,
				spitch = -0.5,
				hpitch = -0.1,
				aRp = 2.7,
				aLp = 2.7,
				aRo = -0.3,
				aLo = -0.3,
				eR = 0.9,
				eL = 0.9,
				tR = -0.2,
				tL = -0.08,
				tremble = 0.03,
			})
		),
		k(
			"S",
			0.5,
			"out",
			g({
				air = 0.55,
				py = 0.05,
				pz = -0.1,
				ppitch = 0.15,
				spitch = -0.35,
				hpitch = -0.2,
				aRp = 2.8,
				aLp = 2.8,
				aRo = -0.3,
				aLo = -0.3,
				eR = 0.7,
				eL = 0.7,
				tR = 0.6,
				tL = 0.2,
			})
		),
		k(
			"S",
			1,
			"in",
			g({
				air = 0,
				py = -0.37,
				pz = -0.35,
				ppitch = 0.8,
				spitch = 0.55,
				hpitch = -0.8,
				aRp = 2.5,
				aLp = 2.5,
				aRo = 0.0,
				aLo = 0.0,
				eR = 0.2,
				eL = 0.2,
				rz = -0.05,
				lz = -0.35,
				tR = -0.2,
				tL = -0.4,
			})
		),
		k(
			"F",
			0.4,
			"out",
			g({
				py = -0.35,
				pz = -0.32,
				ppitch = 0.75,
				spitch = 0.5,
				hpitch = -0.75,
				aRp = 2.1,
				aLp = 2.1,
				rz = -0.05,
				lz = -0.35,
				tR = 0.8,
				tL = -0.02,
			})
		),
		k("F", 1, "inout", g({ py = -0.3, pz = -0.2, ppitch = 0.6, spitch = 0.3, rz = -0.05, lz = -0.35, tR = 0.3 })),
		k("R", 1, "inout", GUARD),
	},
}

-- The pounce (Elite II, W 1.4: the server lands it on its target on the hit): a wriggle of the haunches, then a long
-- flat spring with the claws and the feet ahead and the tail streaming.
local POUNCE = {
	strike = 0.42,
	follow = 0.28,
	recover = 0.45,
	legs = true,
	travel = true,
	lag = { head = 0.04 },
	keys = {
		k(
			"A",
			0.5,
			"inout",
			g({ py = -0.4, pz = 0.2, ppitch = 0.5, hpitch = -0.6, cLf = 0.45, pyaw = 0.12, tR = 0.5 })
		),
		k(
			"A",
			0.75,
			"inout",
			g({ py = -0.42, pz = 0.24, ppitch = 0.5, hpitch = -0.6, cLf = -0.25, pyaw = -0.12, tR = 0.6 })
		),
		k("A", 1, "inout", g({ py = -0.44, pz = 0.28, ppitch = 0.5, hpitch = -0.6, cLf = 0.12, tR = 0.7 })),
		k(
			"S",
			0.5,
			"out",
			from(
				g({
					py = 0.75,
					pz = -0.2,
					ppitch = 0.55,
					spitch = -0.1,
					hpitch = -0.5,
					aRp = 2.2,
					aLp = 2.2,
					aRo = 0.0,
					aLo = 0.0,
					eR = 0.7,
					eL = 0.7,
					rz = 0.35,
					lz = 0.25,
					fRy = 0.8,
					fLy = 0.8,
					tR = 0.8,
					tL = 0.1,
				}),
				{ travel = 0.55 }
			)
		),
		k(
			"S",
			1,
			"in",
			from(
				g({
					py = -0.36,
					pz = -0.2,
					ppitch = 0.7,
					spitch = 0.3,
					hpitch = -0.75,
					aRp = 2.0,
					aLp = 2.0,
					aRo = 0.2,
					aLo = 0.2,
					eR = 0.3,
					eL = 0.3,
					rz = -0.2,
					lz = -0.4,
					tR = 0.1,
					tL = -0.4,
				}),
				{ travel = 1 }
			)
		),
		k(
			"F",
			1,
			"out",
			from(
				g({ py = -0.3, pz = -0.15, ppitch = 0.6, spitch = 0.25, rz = -0.2, lz = -0.4, tR = 0.6, tL = 0.05 }),
				{ travel = 1 }
			)
		),
		k("R", 1, "inout", from(GUARD, { travel = 1 })),
	},
}

-- The alert: it shoots up tall with the ears pricked, freezes a moment, then drops onto its guard and hisses.
local ALERT = {
	strike = 0.16,
	follow = 0.55,
	recover = 0.35,
	legs = true,
	lag = { head = 0.02 },
	keys = {
		k(
			"A",
			1,
			"out",
			g({
				py = 0.1,
				pz = 0.1,
				ppitch = 0.0,
				spitch = -0.25,
				hpitch = 0.05,
				eR = 1.8,
				eL = 1.8,
				tR = -0.35,
				tL = -0.08,
				cRu = 0.3,
			})
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.26,
				pz = -0.3,
				ppitch = 0.6,
				spitch = 0.25,
				hpitch = -0.8,
				aRo = 1.0,
				aLo = 1.0,
				aRp = 0.7,
				aLp = 0.7,
				eR = 1.0,
				eL = 1.0,
				lz = -0.45,
				tR = -0.2,
				tL = 0.1,
			})
		),
		k(
			"F",
			0.35,
			"out",
			g({
				py = -0.28,
				pz = -0.32,
				ppitch = 0.6,
				spitch = 0.25,
				hpitch = -0.8,
				hyaw = 0.15,
				aRo = 1.05,
				aLo = 1.05,
				eR = 1.0,
				eL = 1.0,
				lz = -0.45,
				tR = 0.7,
				tL = -0.4,
				cLf = 0.35,
				tremble = 0.025,
			})
		),
		k(
			"F",
			1,
			"inout",
			g({
				py = -0.24,
				pz = -0.25,
				ppitch = 0.55,
				hpitch = -0.7,
				hyaw = -0.15,
				aRo = 0.9,
				aLo = 0.9,
				lz = -0.45,
				tR = 0.5,
				tL = -0.2,
				cLf = -0.15,
				tremble = 0,
			})
		),
		k("R", 1, "inout", GUARD),
	},
}

-- It uncurls from a crouch over its own tail, stretches and shakes the ears loose.
local SPAWN = {
	strike = 0.35,
	follow = 0.35,
	recover = 0.3,
	legs = true,
	full = true,
	lag = { head = 0.06 },
	keys = {
		k(
			"A",
			0,
			"lin",
			posed(REST, {
				py = -0.5,
				ppitch = 0.6,
				spitch = 0.7,
				hpitch = 0.35,
				aRy = 0.7,
				aLy = 0.7,
				eR = 2.0,
				eL = 2.0,
				tR = 0.9,
				tL = -0.4,
				cLf = 0.6,
				cRf = 0.5,
			})
		),
		k(
			"S",
			1,
			"out",
			posed(REST, {
				py = 0.08,
				ppitch = -0.02,
				spitch = -0.3,
				hpitch = -0.35,
				aRo = 1.0,
				aLo = 1.0,
				eR = 0.8,
				eL = 0.8,
				tR = 0.4,
				tL = -0.1,
			})
		),
		k("F", 0.5, "inout", g({ hroll = 0.2, tR = -0.2, cLf = -0.15 })),
		k("F", 1, "inout", g({ hroll = -0.15, tR = 0.2, cLf = 0.3 })),
		k("R", 1, "inout", GUARD),
	},
}

-- `b`'s death: struck, it staggers half a step; the knees give and the body sinks, tips onto its left side and rolls out
-- its breath; the head drops after the body, the tail comes down last, its flame end lying over.
local LYING: Pose = {
	py = -0.42,
	px = -0.35,
	pz = -0.05,
	proll = 1.4,
	ppitch = 0.1,
	spitch = 0.2,
	sroll = 0.05,
	hpitch = 0.05,
	hroll = 0.2,
	aRp = 0.8,
	aRo = -1.1,
	aRy = 0.2,
	eR = 0.7,
	aLp = 1.0,
	aLo = -0.35,
	eL = 0.3,
	fLx = 0.95,
	fLy = 0.2,
	fLz = -0.85,
	fRx = 0.45,
	fRy = -0.5,
	fRz = 0.35,
	fRr = 1.25,
	fLr = 0.5,
	fRyaw = 0.2,
	fLyaw = -0.6,
	tR = 1.5,
	tL = -0.35,
	cLf = 0.8,
	cRf = 0.5,
	cRu = 0.5,
}
local function lie(over: Pose): Pose
	return from(LYING, over)
end
local DEATH_SIDE = {
	strike = 0.16,
	follow = 0.8,
	recover = 0.46,
	legs = true,
	hold = true,
	full = true,
	lag = { head = 0.08 },
	keys = {
		k(
			"S",
			1,
			"out",
			g({
				py = -0.08,
				pz = 0.25,
				ppitch = 0.05,
				spitch = -0.4,
				hpitch = -0.4,
				sroll = 0.15,
				aRo = 0.9,
				aLo = 0.9,
				eR = 0.8,
				eL = 0.8,
				tR = -0.2,
				tL = -0.1,
			})
		),
		k(
			"F",
			0.3,
			"in",
			g({
				py = -0.5,
				pz = 0.1,
				px = -0.08,
				ppitch = 0.5,
				spitch = 0.35,
				hpitch = -0.1,
				proll = 0.25,
				aRp = 0.9,
				aLp = 1.2,
				eR = 1.1,
				eL = 1.2,
				tR = 0.4,
				tL = -0.45,
			})
		),
		k(
			"F",
			0.62,
			"in",
			lie({
				py = -0.42,
				proll = 1.36,
				sroll = -0.05,
				hroll = -0.3,
				aRo = 0.1,
				eR = 1.1,
				fRy = 0.1,
				tL = -0.5,
				cLf = -0.4,
				cRf = 0.2,
				cRu = 0.0,
				tR = 0.0,
			})
		),
		k(
			"F",
			0.75,
			"out",
			lie({
				py = -0.38,
				proll = 1.3,
				sroll = 0.08,
				hroll = 0.0,
				aRo = -0.2,
				eR = 1.0,
				fRy = 0.0,
				tL = -0.45,
				cLf = -0.3,
				cRf = 0.0,
				cRu = 0.1,
				tR = 0.9,
			})
		),
		k("F", 1, "in", lie({ tL = -0.4, cLf = 0.8, cRf = 0.1, cRu = 0.3 })),
		k("R", 0.35, "out", lie({ cLf = 0.7, cRf = 0.45 })),
		k("R", 0.65, "in", lie({})),
		k("R", 1, "inout", lie({})),
	},
}

-- The whirl (`a`'s first blow): it winds up against the turn, then spins once round to the left on a hop, low and
-- stretched, the burning tail end sweeping past the front on the hit, and stops facing its prey, the tail swinging on.
local WHIRL = {
	strike = 0.24,
	follow = 0.28,
	recover = 0.36,
	legs = true,
	lag = { head = 0.02 },
	keys = {
		k(
			"A",
			1,
			"inout",
			g({
				spin = -0.55,
				py = -0.32,
				pz = 0.05,
				ppitch = 0.4,
				syaw = -0.35,
				hyaw = 0.8,
				hpitch = -0.5,
				aRp = 1.2,
				aLp = 1.2,
				aRo = 0.8,
				aLo = 0.8,
				cLf = 0.55,
				cRf = -0.3,
				tL = 0.0,
				tR = 0.5,
			})
		),
		k(
			"S",
			0.45,
			"in",
			g({
				spin = 1.0,
				air = 0.18,
				py = -0.18,
				pz = -0.2,
				ppitch = 0.4,
				spitch = 0.3,
				syaw = 0.4,
				hyaw = 0.5,
				hpitch = -0.6,
				aRo = 1.1,
				aLo = 1.1,
				cLf = -0.35,
				cRf = 0.4,
				tL = 0.12,
				tR = 0.7,
			})
		),
		k(
			"S",
			1,
			"lin",
			g({
				spin = 2.75,
				air = 0.12,
				py = -0.2,
				pz = -0.6,
				ppitch = 0.35,
				spitch = 0.35,
				syaw = 0.4,
				hyaw = 0.6,
				hpitch = -0.6,
				aRo = 1.2,
				aLo = 1.2,
				cLf = -0.45,
				cRf = 0.55,
				tL = 0.15,
				tR = 0.7,
			})
		),
		k(
			"F",
			0.75,
			"out",
			g({
				spin = 2 * math.pi,
				air = 0,
				py = -0.26,
				pz = -0.35,
				syaw = 0.25,
				hyaw = -0.1,
				aRo = 0.9,
				aLo = 0.9,
				cLf = -0.1,
				cRf = 0.3,
				tR = 0.2,
			})
		),
		k(
			"F",
			1,
			"inout",
			g({
				spin = 2 * math.pi,
				py = -0.28,
				pz = -0.3,
				cLf = 0.6,
				cRf = -0.2,
				tR = -0.1,
			})
		),
		k("R", 0.5, "inout", g({ spin = 2 * math.pi, py = -0.12, pz = -0.1, cLf = 0.0, cRf = -0.2 })),
		k("R", 1, "inout", from(GUARD, { spin = 2 * math.pi })),
	},
}

-- `a`'s death: the blow lifts its head, the legs run out from under it and it pitches onto its chest and chin, skids
-- to a stop; the tail, thrown up over it, comes down last.
local PRONE: Pose = {
	py = -0.6,
	pz = -0.55,
	ppitch = 0.42,
	spitch = 1.6,
	hpitch = -1.6,
	hroll = 0.16,
	hyaw = 0.12,
	aRp = 3.2,
	aLp = 3.22,
	aRo = -0.45,
	aRy = 0,
	aLo = -0.45,
	aLy = 0,
	eR = 0.2,
	eL = 0.1,
	fRx = 0.3,
	fRz = 0.75,
	fLx = -0.1,
	fLz = 0.25,
	fRyaw = 0.0,
	fLyaw = -0.2,
	tR = 0.95,
	tL = 0.5,
	cLf = 0.2,
	cRf = 0.2,
	cRu = -0.9,
}
local function prone(over: Pose): Pose
	return from(PRONE, over)
end
local DEATH_PRONE = {
	strike = 0.16,
	follow = 0.78,
	recover = 0.5,
	legs = true,
	hold = true,
	full = true,
	lag = { head = 0.06 },
	keys = {
		k(
			"S",
			1,
			"out",
			g({
				py = 0.05,
				pz = 0.1,
				ppitch = 0.1,
				spitch = -0.35,
				hpitch = -0.45,
				aRo = 1.0,
				aLo = 1.0,
				tR = 0.3,
				tL = 0.0,
			})
		),
		k(
			"F",
			0.45,
			"in",
			prone({
				py = -0.36,
				pz = -0.45,
				ppitch = 0.7,
				spitch = 0.7,
				hpitch = -0.95,
				fRz = 0.35,
				tR = -0.1,
				tL = -0.3,
				cRu = 0.2,
			})
		),
		k("F", 0.6, "out", prone({ py = -0.42, pz = -0.7, spitch = 1.25, tR = 0.8, tL = -0.45, cRu = 0.3 })),
		k("F", 1, "in", prone({ pz = -0.8, tL = 0.52, cRu = 0.1 })),
		k("R", 0.3, "out", prone({ pz = -0.8, tL = 0.4, cRu = -0.3 })),
		k("R", 0.7, "in", prone({ pz = -0.8 })),
		k("R", 1, "inout", prone({ pz = -0.8 })),
	},
}

local FLINCH = {
	front = { spitch = -0.38, hpitch = -0.2, pz = 0.12 },
	back = { spitch = 0.32, hpitch = 0.2, pz = -0.08 },
	left = { sroll = -0.32, hroll = -0.25, syaw = 0.18, px = 0.08 },
	right = { sroll = 0.32, hroll = 0.25, syaw = -0.18, px = -0.08 },
}

local ACTIONS = {
	clawR = rake(false),
	clawL = rake(true),
	bite = BITE,
	breath = breath(0.95),
	spit = breath(0.4),
	spitShot = spit(),
	heavy = HEAVY,
	crush = CRUSH,
	pounce = POUNCE,
	alert = ALERT,
	spawn = SPAWN,
	deathSide = DEATH_SIDE,
	whirl = WHIRL,
	deathProne = DEATH_PRONE,
}

-- The gaits stand on half the cycle (`duty` 0.5: the planted foot then goes back exactly at the ground's speed); at a
-- run the stride is longer than the leg reaches, so the foot leaves the ground behind by itself.
-- At rest the burning tail end wavers after the tail, the weight goes from foot to foot, the ears turn; every few
-- seconds it looks quickly to a side with the ears pricked, cocks its head or sniffs low.
local WAVES: { { any } } = {
	{ "cLf", 0.16, 4.6 },
	{ "cRf", -0.34, 4.6, -0.17 },
	{ "cRu", 0.13, 2.3 },
	{ "tL", 0.05, 3.7 },
	{ "tR", 0.09, 3.1 },
	{ "px", 0.045, 5.9 },
	{ "proll", 0.05, 5.9 },
	{ "sroll", -0.05, 5.9 },
	{ "hpitch", 0.04, 4.3 },
	{ "aRp", 0.07, 3.3 },
	{ "aLp", 0.07, 3.3, 0.35 },
}
local GLANCES: { Pose } = {
	{ hyaw = 0.75, hroll = 0.1, syaw = 0.16, hpitch = 0.06, tR = -0.3, cLf = -0.3, cRf = 0.2 },
	{ hyaw = -0.75, hroll = -0.1, syaw = -0.16, hpitch = 0.06, tR = -0.3, cLf = 0.3, cRf = -0.2 },
	{ hyaw = 0.3, hroll = 0.4, tR = -0.35, cLf = 0.2 },
	{ py = -0.12, ppitch = 0.22, spitch = 0.2, hpitch = 0.1, hyaw = -0.35, tR = 0.25, tL = -0.1 },
}
local ALIVE = {
	waves = WAVES,
	glance = { every = 3.8, turn = 0.2, hold = 1.1, poses = GLANCES },
}

local A = {
	guard = GUARD,
	procedural = {
		rest = REST,
		runAt = 6.6,
		toeRoll = true,
		alive = ALIVE,
		blend = 10,
		walk = { k = 2.1, duty = 0.5, lift = 0.34, bob = 0.03, sway = 0.07, yaw = 0.16, lean = 0.1 },
		run = { k = 3.5, duty = 0.5, lift = 0.42, bob = -0.05, sway = 0.035, yaw = 0.13, lean = 0.5 },
		flap = { rate = 1, out = 0.6, amp = 0.2, pitch = 0.3 },
	},
	idleEvery = { 6, 10 },
	rate = 0.05,
	basic = { "whirl", "bite", "clawR", "clawL" },
	abilities = {
		poisonPool = "spit",
		fireBreath = "breath",
		heavyBlow = "heavy",
		crush = "crush",
		pounce = "pounce",
	},
	throw = "spitShot",
	death = { "deathProne" },
	aggro = "alert",
	spawn = "spawn",
	flinch = FLINCH,
	actions = ACTIONS,
}

-- The bound of `b`: both feet together, the body rocking against the tail, which beats up at the push-off and down in
-- the flight.
local B = table.clone(A)
B.procedural = table.clone(A.procedural) :: any
(B.procedural :: any).hop = {
	at = 9,
	k = 5.4,
	duty = 0.24,
	lift = 0.5,
	height = 0.3,
	crouch = 0.16,
	lean = 0.34,
	up = { tL = -0.32, tR = 0.6, aRp = 0.5, aLp = 0.5, cRu = -0.2 },
	down = { tL = 0.12, tR = -0.1, aRp = 1.2, aLp = 1.2, cRu = 0.25 },
}
B.basic = { "clawR", "clawL", "bite" }
B.death = { "deathSide" }

return { a = A, b = B } :: { a: any?, b: any? }
