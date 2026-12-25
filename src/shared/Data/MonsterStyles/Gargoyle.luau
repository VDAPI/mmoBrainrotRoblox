--!strict
-- The motion of its kind (Data/BipedStyles), 2026-12-25.
-- The gargoyle: a squat block of old stone on two bowed legs, its fists nearly on the ground, the wings folded over its
-- back. It does not fly. At rest it is a statue: nothing stirs, then the head snaps round to look and is stone again.
-- It walks slowly, the weight thrown from leg to leg; its blows are the brute's (rakes of either claw, a wide one with
-- the wings flung open, the double hammer, the leap into the ground) with a long still coil and a sudden fall. Killed, it
-- seizes up, cracks, drops to its knees and goes over on its face like a toppled block, and lies there.
-- The wings are driven by the pose keys this body has no use for (Data/MonsterRigs/gargoyle).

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

-- Both wings: `open` 0 folded .. 1 spread wide (over 1: beaten on to the front), `up` raises them upright (- tips
-- their tops outward), `fan` how far the fingers open (default as far as the wing does).
local function wings(open: number, up: number?, fan: number?): Pose
	local swing, rise, spread = 1.15 * open, up or -0.35 * open, -0.95 * math.min(fan or open, 1.15)
	return { cRf = swing, cLf = swing, cRu = rise, cLu = rise, tR = spread, tL = spread }
end

-- As it was made (art/zespol/potwory/gargoyle/build.py): the arms hanging bent before the knees. At rest it sits a
-- little lower still, drawn into itself.
local REST: Pose = from({
	py = -0.06,
	ppitch = 0.05,
	spitch = 0.08,
	hpitch = -0.02,
	aRp = -0.02,
	aLp = -0.02,
	aRo = 0.26,
	aLo = 0.26,
	eR = 1.1,
	eL = 1.1,
}, wings(0))

-- On its guard: the left foot ahead, low, the claws lifted, the wings half open behind the shoulders.
local GUARD: Pose = from({
	py = -0.12,
	pz = 0.02,
	ppitch = 0.12,
	spitch = 0.12,
	hpitch = -0.2,
	aRp = 0.5,
	aLp = 0.6,
	aRo = 0.5,
	aLo = 0.45,
	aRy = 0.1,
	aLy = 0.15,
	eR = 1.15,
	eL = 1.15,
	fRz = 0.16,
	fLz = -0.18,
	fRyaw = -0.2,
}, wings(0.35))

local function g(over: Pose, spread: Pose?): Pose
	return from(if spread then from(GUARD, spread) else GUARD, over)
end

local function k(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- `pose` seen in a mirror: the arms, the wings and the turns change sides; the feet keep theirs.
local TURNS = { "px", "pyaw", "proll", "syaw", "sroll", "hyaw", "hroll" }
local function mirrored(pose: Pose): Pose
	local out: Pose = {}
	for key, v in pose do
		local first, side = string.sub(key, 1, 1), string.sub(key, 2, 2)
		if
			(first == "a" or first == "w" or first == "e" or first == "c" or first == "t")
			and (side == "R" or side == "L")
		then
			out[first .. (if side == "R" then "L" else "R") .. string.sub(key, 3)] = v
		elseif table.find(TURNS, key) then
			out[key] = -v
		else
			out[key] = v
		end
	end
	return out
end

-- A rake of the right claw (`mirror`: the left's): the trunk coils away and stops dead with the arm cocked high, then
-- the whole weight falls after the claw, over and across, the wing of that side swung out for balance.
local function rake(mirror: boolean): any
	local function p(over: Pose, spread: Pose): Pose
		local pose = from(spread, over)
		return g(if mirror then mirrored(pose) else pose)
	end
	return {
		strike = 0.13,
		follow = 0.24,
		recover = 0.42,
		legs = true,
		lag = { head = 0.03 },
		keys = {
			k(
				"A",
				0.72,
				"out",
				p({
					py = -0.1,
					pz = 0.14,
					pyaw = -0.3,
					ppitch = 0.02,
					spitch = -0.05,
					syaw = -0.42,
					sroll = 0.1,
					hyaw = 0.65,
					hpitch = -0.1,
					aRp = 2.3,
					aRo = 0.55,
					aRy = -0.3,
					eR = 1.25,
					wRp = 0.3,
					aLp = 0.75,
					aLy = 0.4,
				}, from(wings(0.35), { cRf = 0.75, tR = -0.6 }))
			),
			k(
				"A",
				1,
				"inout",
				p({
					py = -0.11,
					pz = 0.17,
					pyaw = -0.34,
					spitch = -0.09,
					syaw = -0.48,
					sroll = 0.12,
					hyaw = 0.7,
					hpitch = -0.08,
					aRp = 2.45,
					aRo = 0.55,
					aRy = -0.35,
					eR = 1.35,
					wRp = 0.4,
					aLp = 0.8,
					aLy = 0.45,
				}, from(wings(0.35), { cRf = 0.85, tR = -0.7 }))
			),
			k(
				"S",
				1,
				"in",
				p({
					py = -0.24,
					pz = -0.42,
					pyaw = 0.26,
					ppitch = 0.34,
					spitch = 0.3,
					syaw = 0.36,
					sroll = -0.06,
					hyaw = -0.45,
					hpitch = -0.45,
					aRp = 2.0,
					aRo = 0.05,
					aRy = 0.35,
					eR = 0.15,
					wRp = -0.25,
					aLp = 1.05,
					aLo = 0.6,
					eL = 1.35,
					fLz = -0.62,
					fRz = 0.2,
				}, from(wings(0.6), { cLf = 0.95, tL = -0.75 }))
			),
			k(
				"F",
				0.45,
				"out",
				p({
					py = -0.28,
					pz = -0.45,
					pyaw = 0.36,
					ppitch = 0.4,
					spitch = 0.38,
					syaw = 0.52,
					sroll = -0.1,
					hyaw = -0.6,
					hpitch = -0.5,
					aRp = 1.5,
					aRo = 0.0,
					aRy = 0.75,
					eR = 0.35,
					wRp = -0.4,
					aLp = 1.05,
					aLo = 0.65,
					eL = 1.35,
					fLz = -0.62,
					fRz = 0.2,
				}, from(wings(0.5), { cLf = 0.8, tL = -0.6 }))
			),
			k(
				"F",
				1,
				"inout",
				p({
					py = -0.26,
					pz = -0.4,
					pyaw = 0.32,
					ppitch = 0.38,
					spitch = 0.36,
					syaw = 0.48,
					hyaw = -0.55,
					hpitch = -0.46,
					aRp = 1.4,
					aRo = 0.05,
					aRy = 0.72,
					eR = 0.55,
					fLz = -0.62,
					fRz = 0.2,
				}, wings(0.35))
			),
			k("R", 0.5, "inout", p({ py = -0.14, pz = -0.12, syaw = 0.14, fLz = -0.4, fLy = 0.12 }, wings(0.3))),
			k("R", 1, "inout", GUARD),
		},
	}
end

-- The wide blow: it folds itself up small, rears with the wings torn open to their full span and both arms flung out,
-- and claps all of it shut on what stands before it: the claws from both sides, the wings beaten on past them.
local BUFFET = {
	strike = 0.14,
	follow = 0.28,
	recover = 0.5,
	legs = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			0.3,
			"out",
			g({ py = -0.26, ppitch = 0.3, spitch = 0.3, hpitch = -0.35, aRy = 0.6, aLy = 0.6 }, wings(0))
		),
		k(
			"A",
			0.85,
			"inout",
			g({
				py = 0.03,
				pz = 0.12,
				ppitch = -0.12,
				spitch = -0.3,
				hpitch = -0.1,
				aRp = 0.9,
				aLp = 0.9,
				aRo = 1.25,
				aLo = 1.25,
				aRy = -0.35,
				aLy = -0.35,
				eR = 0.85,
				eL = 0.85,
				wRp = 0.3,
				wLp = 0.3,
			}, wings(1))
		),
		k(
			"A",
			1,
			"out",
			g({
				py = 0.04,
				pz = 0.15,
				ppitch = -0.15,
				spitch = -0.36,
				hpitch = -0.08,
				aRp = 0.95,
				aLp = 0.95,
				aRo = 1.35,
				aLo = 1.35,
				aRy = -0.45,
				aLy = -0.45,
				eR = 0.8,
				eL = 0.8,
				wRp = 0.35,
				wLp = 0.35,
			}, wings(1.05, -0.3))
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.22,
				pz = -0.4,
				ppitch = 0.36,
				spitch = 0.32,
				hpitch = -0.5,
				aRp = 1.95,
				aLp = 1.95,
				aRo = 0.1,
				aLo = 0.1,
				aRy = 0.3,
				aLy = 0.3,
				eR = 0.35,
				eL = 0.35,
				wRp = -0.2,
				wLp = -0.2,
				fLz = -0.58,
				fRz = 0.2,
			}, wings(1.75, -0.1, 0.9))
		),
		k(
			"F",
			0.5,
			"out",
			g({
				py = -0.26,
				pz = -0.42,
				ppitch = 0.42,
				spitch = 0.4,
				hpitch = -0.55,
				aRp = 1.75,
				aLp = 1.75,
				aRo = 0.0,
				aLo = 0.0,
				aRy = 0.6,
				aLy = 0.6,
				eR = 0.6,
				eL = 0.6,
				fLz = -0.58,
				fRz = 0.2,
			}, wings(1.95, -0.05, 0.8))
		),
		k(
			"F",
			1,
			"inout",
			g({
				py = -0.24,
				pz = -0.36,
				ppitch = 0.38,
				spitch = 0.35,
				hpitch = -0.48,
				aRp = 1.2,
				aLp = 1.2,
				fLz = -0.58,
				fRz = 0.2,
			}, wings(1.2, -0.2, 0.7))
		),
		k("R", 0.5, "inout", g({ py = -0.14, pz = -0.12, fLz = -0.38, fLy = 0.12 }, wings(0.6))),
		k("R", 1, "inout", GUARD),
	},
}

-- The heavy blow: both fists go up over the horns, the wings rise with them, it hangs there shaking, then the hammer
-- comes straight down before it.
local HEAVY = {
	strike = 0.17,
	follow = 0.35,
	recover = 0.55,
	legs = true,
	lag = { head = 0.04 },
	keys = {
		k(
			"A",
			0.35,
			"inout",
			g({ py = -0.26, ppitch = 0.26, spitch = 0.26, aRp = 0.95, aLp = 0.95, eR = 1.35, eL = 1.35 }, wings(0.1))
		),
		k(
			"A",
			0.8,
			"inout",
			g({
				py = 0.05,
				pz = 0.14,
				ppitch = -0.12,
				spitch = -0.34,
				hpitch = -0.05,
				aRp = 2.75,
				aLp = 2.75,
				aRo = 0.1,
				aLo = 0.1,
				aRy = 0.15,
				aLy = 0.15,
				eR = 0.9,
				eL = 0.9,
			}, wings(0.7, 0.1))
		),
		k(
			"A",
			1,
			"inout",
			g({
				py = 0.07,
				pz = 0.18,
				ppitch = -0.16,
				spitch = -0.42,
				hpitch = -0.02,
				aRp = 2.9,
				aLp = 2.9,
				aRo = 0.08,
				aLo = 0.08,
				aRy = 0.15,
				aLy = 0.15,
				eR = 1.05,
				eL = 1.05,
				tremble = 0.018,
			}, wings(0.8, 0.12))
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.3,
				pz = -0.36,
				ppitch = 0.55,
				spitch = 0.5,
				hpitch = -0.75,
				aRp = 2.15,
				aLp = 2.15,
				aRo = 0.0,
				aLo = 0.0,
				aRy = 0.2,
				aLy = 0.2,
				eR = 0.2,
				eL = 0.2,
				fLz = -0.6,
				fRz = 0.24,
			}, wings(0.9, -0.4))
		),
		k(
			"F",
			0.4,
			"out",
			g({
				py = -0.33,
				pz = -0.36,
				ppitch = 0.58,
				spitch = 0.54,
				hpitch = -0.8,
				aRp = 2.12,
				aLp = 2.12,
				aRy = 0.2,
				aLy = 0.2,
				aRo = 0.0,
				aLo = 0.0,
				eR = 0.5,
				eL = 0.45,
				fLz = -0.6,
				fRz = 0.24,
			}, wings(1.0, -0.45))
		),
		k(
			"F",
			1,
			"inout",
			g({
				py = -0.3,
				pz = -0.3,
				ppitch = 0.48,
				spitch = 0.42,
				hpitch = -0.66,
				aRp = 1.4,
				aLp = 1.4,
				fLz = -0.6,
				fRz = 0.24,
			}, wings(0.5))
		),
		k("R", 0.5, "inout", g({ py = -0.18, pz = -0.1, fLz = -0.4, fLy = 0.12 }, wings(0.4))),
		k("R", 1, "inout", GUARD),
	},
}

-- Down on all fours after a leap, the fists in the ground.
local POUNDED: Pose = {
	py = -0.36,
	pz = -0.2,
	ppitch = 0.7,
	spitch = 0.52,
	hpitch = -0.95,
	aRp = 2.03,
	aLp = 2.03,
	aRo = 0.3,
	aLo = 0.3,
	aRy = 0.0,
	aLy = 0.0,
	eR = 0.8,
	eL = 0.8,
	fRz = 0.2,
	fLz = -0.1,
	fRx = 0.05,
	fLx = -0.05,
}

-- The blow into the ground (its own slam, Elite II's crush): down on its haunches, up with the wings beaten once, and
-- the whole block falls with both fists first.
local CRUSH = {
	strike = 0.32,
	follow = 0.4,
	recover = 0.6,
	legs = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			0.4,
			"inout",
			g({
				py = -0.3,
				ppitch = 0.36,
				spitch = 0.26,
				hpitch = -0.45,
				aRp = -0.6,
				aLp = -0.6,
				aRo = 0.6,
				aLo = 0.6,
				eR = 1.75,
				eL = 1.75,
			}, wings(0.5))
		),
		k(
			"A",
			1,
			"inout",
			g({
				py = -0.02,
				pz = 0.12,
				ppitch = -0.1,
				spitch = -0.38,
				hpitch = -0.1,
				aRp = 2.8,
				aLp = 2.8,
				aRo = 0.2,
				aLo = 0.2,
				eR = 0.9,
				eL = 0.9,
				tremble = 0.015,
			}, wings(1.05, 0.1))
		),
		k(
			"S",
			0.45,
			"out",
			g({
				air = 0.5,
				py = 0.02,
				pz = -0.05,
				ppitch = 0.1,
				spitch = -0.3,
				hpitch = -0.2,
				aRp = 2.9,
				aLp = 2.9,
				aRo = 0.2,
				aLo = 0.2,
				eR = 0.8,
				eL = 0.8,
				fRz = 0.2,
				fLz = -0.1,
			}, wings(0.9, -0.75))
		),
		k("S", 1, "in", from(POUNDED, from(wings(0.8, 0.2), { air = 0 }))),
		k("F", 0.35, "out", from(POUNDED, from(wings(1.0, -0.5), { py = -0.38, spitch = 0.56, hpitch = -1.0 }))),
		k("F", 1, "inout", from(POUNDED, from(wings(0.45), { py = -0.34, spitch = 0.5 }))),
		k(
			"R",
			0.55,
			"inout",
			g(
				{ py = -0.22, ppitch = 0.3, spitch = 0.25, hpitch = -0.45, aRp = 0.95, aLp = 0.95, fLy = 0.08 },
				wings(0.4)
			)
		),
		k("R", 1, "inout", GUARD),
	},
}

-- The pounce (Elite II, the server lands it on its target on the hit): a short crouch, a leap with the wings held wide
-- like a falling slab, not flown, and down on its prey with claws and feet.
local POUNCE = {
	strike = 0.44,
	follow = 0.32,
	recover = 0.5,
	legs = true,
	travel = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			1,
			"inout",
			g({
				py = -0.3,
				pz = 0.1,
				ppitch = 0.42,
				spitch = 0.26,
				hpitch = -0.55,
				aRp = -0.85,
				aLp = -0.85,
				aRo = 0.6,
				aLo = 0.6,
				eR = 1.75,
				eL = 1.75,
			}, wings(0.2, 0.15))
		),
		k(
			"S",
			0.5,
			"out",
			from(
				g({
					py = 0.55,
					pz = -0.1,
					ppitch = 0.35,
					spitch = -0.1,
					hpitch = -0.4,
					aRp = 2.4,
					aLp = 2.4,
					aRo = 0.4,
					aLo = 0.4,
					eR = 0.7,
					eL = 0.7,
					fRz = 0.3,
					fLz = 0.1,
					fRy = 0.62,
					fLy = 0.62,
				}, wings(1, -0.1)),
				{ travel = 0.55 }
			)
		),
		k("S", 1, "in", from(POUNDED, from(wings(0.9, 0.25), { travel = 1 }))),
		k("F", 1, "out", from(POUNDED, from(wings(0.6, -0.4), { travel = 1, py = -0.35 }))),
		k("R", 1, "inout", from(GUARD, { travel = 1 })),
	},
}

-- The throw: a lump of rock in the left hand, swung over from far behind.
local THROW = {
	strike = 0.16,
	follow = 0.24,
	recover = 0.4,
	legs = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			0.35,
			"inout",
			g({ py = -0.26, ppitch = 0.32, spitch = 0.3, aLp = 1.0, aLo = 0.3, eL = 1.3, aRp = 0.8 }, wings(0.2))
		),
		k(
			"A",
			1,
			"inout",
			g({
				py = -0.06,
				pz = 0.16,
				pyaw = 0.4,
				ppitch = -0.05,
				spitch = -0.2,
				syaw = 0.5,
				hyaw = -0.8,
				aLp = 2.5,
				aLo = 0.6,
				aLy = -0.4,
				eL = 1.3,
				aRp = 1.2,
				aRy = 0.2,
				eR = 0.5,
			}, wings(0.6))
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.2,
				pz = -0.3,
				pyaw = -0.25,
				ppitch = 0.3,
				spitch = 0.3,
				syaw = -0.35,
				hyaw = 0.45,
				hpitch = -0.4,
				aLp = 2.2,
				aLo = 0.1,
				aLy = 0.1,
				eL = 0.15,
				aRp = 0.7,
				aRo = 0.6,
				fLz = -0.45,
			}, wings(0.7))
		),
		k(
			"F",
			1,
			"out",
			g({
				py = -0.24,
				pz = -0.32,
				pyaw = -0.32,
				ppitch = 0.36,
				spitch = 0.36,
				syaw = -0.48,
				hyaw = 0.55,
				hpitch = -0.42,
				aLp = 1.5,
				aLy = 0.6,
				eL = 0.4,
				fLz = -0.45,
			}, wings(0.4))
		),
		k("R", 1, "inout", GUARD),
	},
}

-- It wakes: the statue's head jerks up first, the stone holds a moment, then the wings crack open and it roars low over
-- its fists.
local ALERT = {
	strike = 0.14,
	follow = 0.6,
	recover = 0.45,
	legs = true,
	keys = {
		k("A", 0.25, "out", from(REST, { hpitch = -0.4, hyaw = 0.1 })),
		k("A", 1, "lin", from(REST, from(wings(0.05), { py = -0.16, spitch = 0.16, hpitch = -0.42, hyaw = 0.1 }))),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.16,
				pz = -0.12,
				ppitch = 0.2,
				spitch = 0.05,
				hpitch = -0.62,
				aRp = 0.3,
				aLp = 0.3,
				aRo = 1.0,
				aLo = 1.0,
				eR = 1.0,
				eL = 1.0,
			}, wings(1.05))
		),
		k(
			"F",
			0.7,
			"out",
			g({
				py = -0.19,
				pz = -0.14,
				ppitch = 0.24,
				spitch = 0.08,
				hpitch = -0.66,
				hyaw = -0.1,
				aRp = 0.25,
				aLp = 0.25,
				aRo = 1.05,
				aLo = 1.05,
				eR = 1.05,
				eL = 1.05,
				tremble = 0.02,
			}, wings(1.1, -0.45))
		),
		k(
			"F",
			1,
			"inout",
			g({ py = -0.18, ppitch = 0.2, hpitch = -0.5, aRo = 0.9, aLo = 0.9, tremble = 0 }, wings(0.95))
		),
		k("R", 1, "inout", GUARD),
	},
}

-- It comes to life out of a crouch with the wings drawn round it, breaks loose with a shudder and rises.
local HUDDLED: Pose = from({
	py = -0.4,
	ppitch = 0.42,
	spitch = 0.5,
	hpitch = 0.2,
	aRp = 0.95,
	aLp = 0.95,
	aRo = 0.1,
	aLo = 0.1,
	aRy = 0.5,
	aLy = 0.5,
	eR = 1.6,
	eL = 1.6,
}, wings(0.25, 0.2, -0.25))
local SPAWN = {
	strike = 0.3,
	follow = 0.4,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		k("A", 0, "lin", HUDDLED),
		k("A", 1, "lin", from(HUDDLED, { py = -0.38, tremble = 0.03 })),
		k(
			"S",
			1,
			"out",
			from(
				g({ py = -0.05, ppitch = 0, spitch = -0.2, hpitch = -0.45, aRo = 0.9, aLo = 0.9 }, wings(0.95)),
				{ tremble = 0 }
			)
		),
		k("F", 0.5, "inout", g({ hroll = 0.2, sroll = 0.08 }, wings(0.7))),
		k("F", 1, "inout", g({ hroll = -0.12 }, wings(0.45))),
		k("R", 1, "inout", GUARD),
	},
}

-- The death: the blow stops it dead, upright, shivering as the cracks run; one knee gives, then the other, it stands a
-- moment on both, and goes over on its face all of a piece; the wings come down on it last. It lies still.
local KNELT: Pose = {
	py = -0.52,
	pz = -0.1,
	ppitch = 0.05,
	spitch = 0.2,
	hpitch = 0.25,
	aRp = 0.75,
	aLp = 0.85,
	aRo = 0.3,
	aLo = 0.3,
	eR = 1.35,
	eL = 1.4,
	fRz = 0.62,
	fLz = 0.55,
	fRp = -1.0,
	fLp = -1.0,
	fRy = 0.38,
	fLy = 0.38,
}
local FALLEN: Pose = from({
	py = -0.57,
	pz = -0.75,
	ppitch = 1.1,
	spitch = 0.0,
	hpitch = -0.98,
	hroll = 0.25,
	hyaw = 0.2,
	aRp = 2.5,
	aLp = 2.4,
	aRo = 0.55,
	aLo = 0.4,
	eR = 0.25,
	eL = 0.35,
	fRz = 0.35,
	fLz = 0.28,
	fRp = -1.85,
	fLp = -1.75,
	fRy = 0.31,
	fLy = 0.33,
}, wings(1.25, -0.15, 0.6))
local DEATH = {
	strike = 0.16,
	follow = 0.95,
	recover = 0.5,
	legs = true,
	hold = true,
	full = true,
	keys = {
		k(
			"S",
			1,
			"out",
			g({ py = 0.02, pz = 0.1, ppitch = -0.02, spitch = -0.25, hpitch = -0.35, aRo = 0.8, aLo = 0.8 }, wings(0.7))
		),
		k(
			"F",
			0.22,
			"lin",
			g({ py = 0.0, pz = 0.1, spitch = -0.2, hpitch = -0.3, aRo = 0.75, aLo = 0.75, tremble = 0.03 }, wings(0.68))
		),
		k(
			"F",
			0.4,
			"in",
			from(KNELT, from(wings(0.5), { py = -0.36, proll = 0.14, sroll = -0.1, fLz = 0.05, fLp = 0, fLy = 0 }))
		),
		k("F", 0.55, "in", from(KNELT, wings(0.4))),
		k("F", 0.68, "inout", from(KNELT, from(wings(0.42), { ppitch = 0.12, tremble = 0.015 }))),
		k("F", 1, "in", from(FALLEN, from(wings(0.35, 0.1), { tremble = 0 }))),
		k("R", 0.22, "out", from(FALLEN, from(wings(0.7, 0.0), { py = -0.54, ppitch = 1.07 }))),
		k("R", 0.45, "in", FALLEN),
		k("R", 1, "inout", FALLEN),
	},
}

local FLINCH = {
	front = { spitch = -0.16, hpitch = -0.18, pz = 0.05 },
	back = { spitch = 0.16, hpitch = 0.14, pz = -0.05 },
	left = { sroll = -0.15, hroll = -0.16, syaw = 0.1, px = 0.04 },
	right = { sroll = 0.15, hroll = 0.16, syaw = -0.1, px = -0.04 },
}

-- The living statue: no weight shifted, no wing stirred; every few seconds the head is suddenly turned somewhere else,
-- stays there, and is back.
local GLANCES: { Pose } = {
	{ hyaw = 0.95, hroll = 0.12, hpitch = 0.05, syaw = 0.1 },
	{ hyaw = -0.95, hroll = -0.12, hpitch = 0.05, syaw = -0.1 },
	{ hyaw = -0.35, hroll = 0.38, hpitch = -0.1 },
	{ hyaw = 0.3, hpitch = 0.4, spitch = 0.06 },
	{ hpitch = -0.35, cRf = 0.4, cLf = 0.4, tR = -0.35, tL = -0.35, cRu = -0.1, cLu = -0.1 },
}

return {
	guard = GUARD,
	-- (duty 0.5: the planted foot goes back exactly at the ground's speed)
	procedural = {
		rest = REST,
		runAt = 3.4,
		blend = 5,
		alive = { waves = {}, glance = { every = 4.6, turn = 0.11, hold = 1.5, poses = GLANCES } },
		walk = { k = 1.9, duty = 0.5, lift = 0.17, bob = 0.05, sway = 0.13, yaw = 0.2, lean = 0.06 },
		run = { k = 3.0, duty = 0.5, lift = 0.24, bob = 0.07, sway = 0.1, yaw = 0.18, lean = 0.13 },
		flap = { rate = 1, out = 0.6, amp = 0.2, pitch = 0.3 },
	},
	idleEvery = { 6, 10 },
	rate = 0.05,
	basic = { "clawR", "clawL", "clawR", "buffet" },
	abilities = {
		slam = "crush",
		crush = "crush",
		cleave = "buffet",
		heavyBlow = "heavy",
		pounce = "pounce",
		leap = "pounce",
	},
	throw = "throw",
	death = { "deathFwd" },
	aggro = "aggro",
	spawn = "spawn",
	flinch = FLINCH,
	actions = {
		clawR = rake(false),
		clawL = rake(true),
		buffet = BUFFET,
		heavy = HEAVY,
		crush = CRUSH,
		pounce = POUNCE,
		throw = THROW,
		aggro = ALERT,
		spawn = SPAWN,
		deathFwd = DEATH,
	},
}
