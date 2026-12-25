--!strict
-- The motion of its kind (Data/BipedStyles, driven by Logic/SpiritMotion), 2026-12-25.
-- The ice wraith: the dead warden of the frozen keep. It has no legs and never steps: it hangs over the snow on its
-- robe, slowly rising and sinking, and everything it wears comes after it. At rest it turns its hooded head to look
-- over its ground and closes its claws, one hand, then the other. Walking it drifts upright; hunting it lies into the
-- way it goes with its arms swept back. It strikes from above: a long arm lifted high and brought down with all five
-- claws, or both arms torn across from the sides; to call the ice it rises with its hands over the crown and drags
-- them down. Killed, it shudders, the cold lets go of it and it comes down in its own robe, which spreads on the snow,
-- and falls over it on its face. It lies there.
-- The robe's own controls: `robe` swept back (+) or ahead, `flare` opened all round, `flareTip` more of it down each
-- strip. tR / tL: the claws, closed (-) or stretched (+) (Data/MonsterRigs/iceWraith).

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

-- The same on both arms: p, o, y as Logic/BipedPose reads them, `e` the elbow, `w` the wrist, `t` the claws.
local function arms(p: number, o: number, y: number, e: number, w: number?, t: number?): Pose
	local wrist, claws = w or 0, t or 0
	return {
		aRp = p,
		aLp = p,
		aRo = o,
		aLo = o,
		aRy = y,
		aLy = y,
		eR = e,
		eL = e,
		wRp = wrist,
		wLp = wrist,
		tR = claws,
		tL = claws,
	}
end

-- As it was made (art/zespol/potwory/iceWraith/build.py), a little bowed.
local REST: Pose = from(arms(-0.06, 0.32, 0.05, 0.74), { spitch = 0.10, hpitch = -0.12, cRu = 0.02, cLu = 0.02 })

-- Hunting: bowed over its claws, both lifted before it, the right one higher.
local GUARD: Pose = from(arms(0.62, 0.42, 0.10, 1.15, -0.25, 0.15), {
	spitch = 0.20,
	hpitch = -0.28,
	syaw = 0.12,
	hyaw = -0.12,
	cRu = 0.10,
	cLu = 0.08,
	aRp = 0.82,
	eR = 1.3,
})

local function g(over: Pose, spread: Pose?): Pose
	return from(if spread then from(GUARD, spread) else GUARD, over)
end

local function k(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- `pose` seen in a mirror.
local TURNS = { "px", "pyaw", "proll", "syaw", "sroll", "hyaw", "hroll" }
local function mirrored(pose: Pose): Pose
	local out: Pose = {}
	for key, v in pose do
		local side = string.sub(key, 2, 2)
		if side == "R" or side == "L" then
			out[string.sub(key, 1, 1) .. (if side == "R" then "L" else "R") .. string.sub(key, 3)] = v
		elseif table.find(TURNS, key) then
			out[key] = -v
		else
			out[key] = v
		end
	end
	return out
end

-- The claws from above, the right hand's (`mirror`: the left's): it draws up and back, the arm high over the hood and
-- the fingers stretched, hangs there an instant, and falls on its prey with the whole arm, the robe left behind.
local function rake(mirror: boolean): any
	local function p(over: Pose): Pose
		local pose = g(over)
		return if mirror then mirrored(pose) else pose
	end
	return {
		strike = 0.13,
		follow = 0.26,
		recover = 0.44,
		legs = true,
		lag = { head = 0.03 },
		keys = {
			k(
				"A",
				0.7,
				"out",
				p({
					py = 0.09,
					pz = 0.10,
					pyaw = -0.28,
					ppitch = -0.10,
					spitch = -0.10,
					syaw = -0.38,
					sroll = 0.14,
					hyaw = 0.55,
					hpitch = 0.02,
					cRu = 0.42,
					aRp = 2.50,
					aRo = 0.42,
					aRy = -0.10,
					eR = 0.70,
					wRp = 0.35,
					tR = 0.55,
					aLp = 0.70,
					aLo = 0.62,
					eL = 1.35,
					tL = -0.2,
					robe = -0.10,
				})
			),
			k(
				"A",
				1,
				"inout",
				p({
					py = 0.11,
					pz = 0.13,
					pyaw = -0.32,
					ppitch = -0.12,
					spitch = -0.15,
					syaw = -0.44,
					sroll = 0.16,
					hyaw = 0.62,
					hpitch = 0.05,
					cRu = 0.48,
					aRp = 2.62,
					aRo = 0.42,
					aRy = -0.14,
					eR = 0.80,
					wRp = 0.45,
					tR = 0.65,
					aLp = 0.72,
					aLo = 0.68,
					eL = 1.40,
					tL = -0.3,
					robe = -0.14,
				})
			),
			k(
				"S",
				1,
				"in",
				p({
					py = -0.10,
					pz = -0.36,
					pyaw = 0.26,
					ppitch = 0.30,
					spitch = 0.34,
					syaw = 0.34,
					sroll = -0.08,
					hyaw = -0.42,
					hpitch = -0.46,
					cRu = 0.10,
					cRf = 0.35,
					aRp = 1.62,
					aRo = 0.02,
					aRy = 0.18,
					eR = 0.12,
					wRp = -0.15,
					tR = 0.15,
					aLp = 0.10,
					aLo = 0.80,
					eL = 0.95,
					tL = 0.2,
					robe = 0.30,
				})
			),
			k(
				"F",
				0.5,
				"out",
				p({
					py = -0.15,
					pz = -0.38,
					pyaw = 0.36,
					ppitch = 0.36,
					spitch = 0.44,
					syaw = 0.50,
					sroll = -0.12,
					hyaw = -0.58,
					hpitch = -0.55,
					cRf = 0.35,
					aRp = 0.92,
					aRo = -0.02,
					aRy = 0.58,
					eR = 0.30,
					wRp = -0.40,
					tR = -0.55,
					aLp = -0.05,
					aLo = 0.85,
					eL = 0.85,
					tL = 0.2,
					robe = 0.25,
				})
			),
			k(
				"F",
				1,
				"inout",
				p({
					py = -0.12,
					pz = -0.32,
					pyaw = 0.32,
					ppitch = 0.30,
					spitch = 0.40,
					syaw = 0.44,
					hyaw = -0.5,
					hpitch = -0.48,
					aRp = 0.80,
					aRo = 0.05,
					aRy = 0.55,
					eR = 0.50,
					wRp = -0.35,
					tR = -0.60,
					aLp = 0.10,
					aLo = 0.75,
					eL = 0.95,
				})
			),
			k("R", 1, "inout", GUARD),
		},
	}
end

-- Both arms torn across from the sides: it opens itself wide, the robe with it, and closes on what stands before it.
local SWEEP = {
	strike = 0.14,
	follow = 0.30,
	recover = 0.5,
	legs = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			0.8,
			"out",
			g({
				py = 0.06,
				pz = 0.12,
				ppitch = -0.12,
				spitch = -0.22,
				hpitch = -0.12,
				cRu = 0.2,
				cLu = 0.2,
				flare = 0.30,
			}, arms(1.10, 1.30, -0.45, 0.55, 0.2, 0.6))
		),
		k(
			"A",
			1,
			"inout",
			g({
				py = 0.07,
				pz = 0.15,
				ppitch = -0.15,
				spitch = -0.28,
				hpitch = -0.10,
				cRu = 0.24,
				cLu = 0.24,
				cRf = -0.2,
				cLf = -0.2,
				flare = 0.36,
			}, arms(1.16, 1.40, -0.55, 0.60, 0.25, 0.7))
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.08,
				pz = -0.36,
				ppitch = 0.28,
				spitch = 0.32,
				hpitch = -0.42,
				cRf = 0.4,
				cLf = 0.4,
				robe = 0.30,
				flare = 0.05,
			}, arms(1.42, 0.10, 0.16, 0.25, -0.1, 0.1))
		),
		k(
			"F",
			0.5,
			"out",
			g({
				py = -0.12,
				pz = -0.38,
				ppitch = 0.34,
				spitch = 0.44,
				hpitch = -0.52,
				cRf = 0.4,
				cLf = 0.4,
				robe = 0.25,
			}, arms(1.12, -0.05, 0.72, 0.45, -0.3, -0.55))
		),
		k(
			"F",
			1,
			"inout",
			g({ py = -0.10, pz = -0.30, ppitch = 0.28, spitch = 0.38 }, arms(0.95, 0, 0.66, 0.7, -0.3, -0.6))
		),
		k("R", 1, "inout", GUARD),
	},
}

-- The heavy blow: both hands locked over the crown, a long shudder, and it drops with them on the ground before it.
local HEAVY = {
	strike = 0.18,
	follow = 0.38,
	recover = 0.6,
	legs = true,
	lag = { head = 0.04 },
	keys = {
		k(
			"A",
			0.3,
			"inout",
			g({ py = -0.10, spitch = 0.38, hpitch = 0.05, flare = 0.12 }, arms(0.95, 0.1, 0.5, 1.7, 0, -0.5))
		),
		k(
			"A",
			0.75,
			"inout",
			g(
				{ py = 0.16, pz = 0.12, ppitch = -0.14, spitch = -0.30, hpitch = 0.0, cRu = 0.5, cLu = 0.5 },
				arms(2.60, 0.12, 0.18, 0.50, 0.3, 0.4)
			)
		),
		k(
			"A",
			1,
			"inout",
			g({
				py = 0.20,
				pz = 0.16,
				ppitch = -0.18,
				spitch = -0.38,
				hpitch = 0.05,
				cRu = 0.55,
				cLu = 0.55,
				tremble = 0.02,
			}, arms(2.70, 0.10, 0.18, 0.62, 0.35, 0.5))
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.30,
				pz = -0.30,
				ppitch = 0.45,
				spitch = 0.50,
				hpitch = -0.75,
				cRf = 0.3,
				cLf = 0.3,
				robe = 0.20,
				flare = 0.35,
				flareTip = 0.25,
			}, arms(1.45, 0.05, 0.08, 0.15, -0.1, 0.1))
		),
		k(
			"F",
			0.5,
			"out",
			g({
				py = -0.33,
				pz = -0.30,
				ppitch = 0.48,
				spitch = 0.56,
				hpitch = -0.82,
				cRf = 0.3,
				cLf = 0.3,
				robe = 0.15,
				flare = 0.42,
				flareTip = 0.3,
			}, arms(1.30, 0.05, 0.12, 0.30, 0.1, 0.35))
		),
		k(
			"F",
			1,
			"inout",
			g(
				{ py = -0.24, pz = -0.24, ppitch = 0.38, spitch = 0.45, hpitch = -0.6, flare = 0.2 },
				arms(1.1, 0.1, 0.2, 0.6, 0, 0)
			)
		),
		k("R", 1, "inout", GUARD),
	},
}

-- The call of the ice (its frost nova): it folds over its closed hands, rises with them lifted over the crown, the
-- robe streaming down, shaking harder and harder, and tears them down as the spikes break out of the ground.
local HIGH: Pose = {
	py = 0.24,
	pz = 0.05,
	spitch = -0.32,
	hpitch = -0.42,
	cRu = 0.55,
	cLu = 0.55,
	flare = -0.06,
	flareTip = -0.05,
}
local CALL = {
	strike = 0.16,
	follow = 0.5,
	recover = 0.55,
	legs = true,
	lag = { head = 0.05 },
	keys = {
		k(
			"A",
			0.22,
			"inout",
			g({ py = -0.12, spitch = 0.45, hpitch = 0.2, flare = 0.15 }, arms(0.75, 0.05, 0.75, 1.85, -0.2, -0.8))
		),
		k("A", 0.62, "inout", g(HIGH, arms(2.50, 0.48, 0.05, 0.18, 0.4, 0.5))),
		k(
			"A",
			1,
			"lin",
			g(
				from(HIGH, { py = 0.29, spitch = -0.38, hpitch = -0.5, tremble = 0.03 }),
				arms(2.60, 0.40, 0.05, 0.14, 0.5, 0.7)
			)
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.10,
				ppitch = 0.10,
				spitch = 0.34,
				hpitch = -0.35,
				flare = 0.50,
				flareTip = 0.12,
				tremble = 0,
			}, arms(0.95, 1.05, 0.0, 0.25, -0.3, 0.7))
		),
		k(
			"F",
			0.6,
			"out",
			g(
				{ py = -0.13, ppitch = 0.10, spitch = 0.38, hpitch = -0.40, flare = 0.60, flareTip = 0.15 },
				arms(0.78, 1.15, 0.0, 0.25, -0.3, 0.7)
			)
		),
		k(
			"F",
			1,
			"inout",
			g({ py = -0.08, spitch = 0.32, hpitch = -0.3, flare = 0.3 }, arms(0.75, 0.9, 0.0, 0.5, -0.3, 0.3))
		),
		k("R", 1, "inout", GUARD),
	},
}

-- The throw: icicles gathered over the crown between both hands and flung with both at who runs away.
local HURL = {
	strike = 0.14,
	follow = 0.24,
	recover = 0.4,
	legs = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			1,
			"inout",
			g(
				{ py = 0.12, pz = 0.12, ppitch = -0.12, spitch = -0.30, hpitch = 0.05, cRu = 0.45, cLu = 0.45 },
				arms(2.55, 0.25, 0.1, 0.62, 0.4, 0.4)
			)
		),
		k(
			"S",
			1,
			"in",
			g({
				py = -0.03,
				pz = -0.24,
				ppitch = 0.24,
				spitch = 0.30,
				hpitch = -0.35,
				cRf = 0.3,
				cLf = 0.3,
				robe = 0.2,
			}, arms(1.72, 0.12, 0.1, 0.10, 0.1, 0.6))
		),
		k(
			"F",
			1,
			"out",
			g(
				{ py = -0.05, pz = -0.24, ppitch = 0.26, spitch = 0.38, hpitch = -0.38 },
				arms(1.15, 0.12, 0.2, 0.25, -0.2, 0.3)
			)
		),
		k("R", 1, "inout", GUARD),
	},
}

-- The swoop (Elite II's pounce, the server lands it on its target on the hit): it draws up, folds, and flies flat
-- over the snow with its claws ahead.
local SWOOP = {
	strike = 0.42,
	follow = 0.3,
	recover = 0.5,
	legs = true,
	travel = true,
	lag = { head = 0.03 },
	keys = {
		k(
			"A",
			1,
			"inout",
			g(
				{ py = 0.20, pz = 0.16, ppitch = -0.15, spitch = -0.22, hpitch = 0.0, cRu = 0.3, cLu = 0.3 },
				arms(2.2, 0.75, -0.2, 1.1, 0.3, 0.5)
			)
		),
		k(
			"S",
			0.55,
			"inout",
			from(
				g(
					{ py = -0.02, ppitch = 0.72, spitch = 0.10, hpitch = -0.65, robe = 0.55 },
					arms(1.9, 0.35, 0.0, 0.7, 0.2, 0.6)
				),
				{ travel = 0.55 }
			)
		),
		k(
			"S",
			1,
			"in",
			from(
				g(
					{ py = -0.10, ppitch = 0.50, spitch = 0.32, hpitch = -0.65, robe = 0.45 },
					arms(1.40, 0.10, 0.1, 0.15, -0.2, 0.1)
				),
				{ travel = 1 }
			)
		),
		k(
			"F",
			1,
			"out",
			from(
				g({ py = -0.12, ppitch = 0.32, spitch = 0.42, hpitch = -0.52 }, arms(0.95, 0.0, 0.6, 0.5, -0.3, -0.6)),
				{ travel = 1 }
			)
		),
		k("R", 1, "inout", from(GUARD, { travel = 1 })),
	},
}

-- It has seen you: the head first, then it rears up with its claws spread low and the robe opened, and howls.
local ALERT = {
	strike = 0.18,
	follow = 0.65,
	recover = 0.45,
	legs = true,
	keys = {
		k("A", 1, "out", from(REST, { hpitch = -0.12, spitch = 0.16, tR = -0.5, tL = -0.5 })),
		k(
			"S",
			1,
			"out",
			g(
				{ py = 0.14, spitch = -0.22, hpitch = -0.35, cRu = 0.3, cLu = 0.3, flare = 0.32, flareTip = 0.05 },
				arms(0.35, 1.05, -0.2, 0.75, 0.3, 0.7)
			)
		),
		k(
			"F",
			0.75,
			"inout",
			g({
				py = 0.16,
				spitch = -0.26,
				hpitch = -0.42,
				cRu = 0.34,
				cLu = 0.34,
				flare = 0.40,
				flareTip = 0.06,
				shiver = 0.5,
			}, arms(0.35, 1.15, -0.25, 0.8, 0.35, 0.8))
		),
		k(
			"F",
			1,
			"inout",
			g({ py = 0.08, spitch = 0, hpitch = -0.25, flare = 0.15, shiver = 0 }, arms(0.55, 0.8, 0, 1.0, 0, 0.3))
		),
		k("R", 1, "inout", GUARD),
	},
}

-- Down in its own robe on the snow, the strips spread all round it.
local HEAP: Pose = from(arms(1.35, 0.55, 0.05, 0.55, 0.4, 0.05), {
	py = -0.80,
	ppitch = 0.16,
	spitch = 0.62,
	hpitch = 0.45,
	flare = 1.02,
	flareTip = 0.10,
})
-- It rises out of such a heap (unseen until it lies in it): the hood lifts, then all of it is drawn up on nothing.
local SPAWN = {
	strike = 0.2,
	follow = 0.75,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		k("A", 0, "lin", from(HEAP, { fade = 1 })),
		k("A", 1, "lin", from(HEAP, { fade = 1 })),
		k("S", 0.5, "lin", from(HEAP, { fade = 0 })),
		k("S", 1, "inout", from(HEAP, { py = -0.78, hpitch = -0.35, spitch = 0.5 })),
		k(
			"F",
			0.75,
			"inout",
			g(
				{ py = 0.09, spitch = -0.12, hpitch = -0.35, flare = 0.2, cRu = 0.2, cLu = 0.2 },
				arms(0.45, 0.85, -0.1, 0.6, 0.2, 0.6)
			)
		),
		k("F", 1, "inout", g({ py = 0.07, hroll = -0.1, flare = 0.1 }, arms(0.5, 0.75, 0, 0.8, 0.1, 0.1))),
		k("R", 1, "inout", GUARD),
	},
}

-- The death: a jolt, the arms thrown out; it hangs shuddering as the ice in it cracks; then nothing holds it: it comes
-- down into its robe, sits there bowed for a breath, and goes over on its face. The head falls last.
local FALLEN: Pose = from(arms(2.72, 0.50, 0.0, 0.22, 0.10, -0.08), {
	py = -0.80,
	pz = -0.10,
	ppitch = 1.30,
	spitch = 0.16,
	hpitch = -0.55,
	hyaw = 0.5,
	hroll = 0.2,
	aLp = 2.62,
	aLo = 0.95,
	eL = 0.42,
	wLp = 0.12,
	tL = -0.10,
	flare = 0.80,
	flareTip = 0.05,
})
local DEATH = {
	strike = 0.16,
	follow = 1.35,
	recover = 0.45,
	legs = true,
	hold = true,
	full = true,
	lag = { head = 0.04 },
	keys = {
		k(
			"S",
			1,
			"out",
			g(
				{ py = 0.05, pz = 0.08, spitch = -0.32, hpitch = -0.45, flare = 0.25 },
				arms(0.55, 1.15, -0.3, 0.5, 0.2, 0.8)
			)
		),
		k(
			"F",
			0.22,
			"lin",
			g(
				{ py = 0.03, pz = 0.08, spitch = -0.26, hpitch = -0.38, flare = 0.12, tremble = 0.05 },
				arms(0.6, 0.95, -0.2, 0.7, 0.1, 0.4)
			)
		),
		k(
			"F",
			0.52,
			"in",
			from(
				HEAP,
				from(arms(1.1, 1.35, -0.1, 0.5, 0.4, 0.3), { py = -0.78, spitch = 0.30, hpitch = 0.10, tremble = 0 })
			)
		),
		k("F", 0.60, "out", from(HEAP, { py = -0.81, spitch = 0.66, hpitch = 0.50 })),
		k("F", 0.72, "inout", from(HEAP, { py = -0.80, spitch = 0.58, hpitch = 0.45 })),
		k("F", 1, "in", from(FALLEN, { hpitch = -0.70, hyaw = 0.3, hroll = 0 })),
		k("R", 0.3, "out", from(FALLEN, { ppitch = 1.25, py = -0.815, hpitch = -0.6 })),
		k("R", 0.65, "in", FALLEN),
		k("R", 1, "inout", FALLEN),
	},
}

local FLINCH = {
	front = { spitch = -0.20, hpitch = -0.22, pz = 0.06 },
	back = { spitch = 0.18, hpitch = 0.16, pz = -0.06 },
	left = { sroll = -0.17, hroll = -0.18, syaw = 0.12, px = 0.05 },
	right = { sroll = 0.17, hroll = 0.18, syaw = -0.12, px = -0.05 },
}

-- At rest: the hood turned slowly from side to side, the claws of one hand closed and let go, then the other's; now
-- and then it stops and looks somewhere for a while.
local ALIVE = {
	waves = {
		{ "hyaw", 0.34, 9.5 },
		{ "syaw", 0.09, 9.5, 0.06 },
		{ "hroll", 0.06, 7.1, 0.3 },
		{ "tR", 0.34, 4.7 },
		{ "tL", 0.34, 5.9, 0.4 },
		{ "wRp", 0.10, 4.7, 0.05 },
		{ "wLp", 0.10, 5.9, 0.45 },
		{ "eR", 0.07, 6.3 },
		{ "eL", 0.07, 6.9, 0.3 },
	} :: { { any } },
	glance = {
		every = 9,
		turn = 0.7,
		hold = 1.8,
		poses = {
			{ hyaw = 0.55, hpitch = 0.10, syaw = 0.15, tL = -0.4 },
			{ hyaw = -0.55, hpitch = 0.10, syaw = -0.15, tR = -0.4 },
			-- one hand lifted before the hood and closed
			{ aRp = 0.75, eR = 1.05, aRy = 0.25, hyaw = -0.2, hpitch = 0.22, tR = -0.5, wRp = 0.3 },
			{ hpitch = -0.35, spitch = -0.10 },
		} :: { Pose },
	},
}

-- Hunting speed: lying into the way it goes, the arms swept back along it, the claws half closed.
local GLIDE: Pose = from(arms(-0.62, 0.42, -0.1, 0.35, -0.2, -0.3), {})
-- (it never steps: with a cycle this long the gait's phase stands still)
local STILL = 1000

return {
	guard = GUARD,
	procedural = {
		rest = REST,
		runAt = 99,
		blend = 3.5,
		alive = ALIVE,
		walk = { k = STILL, duty = 1, lift = 0, bob = 0, sway = 0, yaw = 0, lean = 0 },
		run = { k = STILL, duty = 1, lift = 0, bob = 0, sway = 0, yaw = 0, lean = 0 },
		hop = { at = 2.2, k = STILL, duty = 1, lift = 0, height = 0, crouch = 0, lean = 0.22, up = GLIDE, down = GLIDE },
		flap = { rate = 1, out = 0.6, amp = 0.1, pitch = 0.1 },
	},
	spirit = {
		speed = 12,
		bob = 0.035,
		bobHz = 0.34,
		sway = 0.035,
		swayHz = 0.21,
		lean = 0.20,
		leanLag = 0.3,
		trail = {
			pitch = 0.62,
			lag = 0.2,
			lag2 = 0.52,
			flutter = 0.035,
			drag = 0.07,
			floor = 0.085,
			chains = {
				{ keys = { "RightUpLeg", "RightLeg", "RobeFR3" }, out = { 0.56, -0.83 }, gain = 0.8, phase = 0.0 },
				{ keys = { "LeftUpLeg", "LeftLeg", "RobeFL3" }, out = { -0.56, -0.83 }, gain = 0.8, phase = 0.37 },
				{ keys = { "RobeSR1", "RobeSR2" }, out = { 0.98, 0.17 }, gain = 1, phase = 0.15 },
				{ keys = { "RobeSL1", "RobeSL2" }, out = { -0.98, 0.17 }, gain = 1, phase = 0.55 },
				{ keys = { "RobeB1", "RobeB2", "RobeB3" }, out = { 0, 1 }, gain = 1.15, phase = 0.75 },
			},
		},
	},
	idleEvery = { 6, 10 },
	rate = 0.05,
	basic = { "clawR", "clawL", "clawR", "sweep" },
	abilities = {
		frostNova = "call",
		boneNova = "call",
		wail = "call",
		slam = "heavy",
		crush = "heavy",
		heavyBlow = "heavy",
		cleave = "sweep",
		pounce = "swoop",
		leap = "swoop",
		charge = "swoop",
	},
	throw = "hurl",
	death = { "deathFall" },
	aggro = "aggro",
	spawn = "spawn",
	flinch = FLINCH,
	actions = {
		clawR = rake(false),
		clawL = rake(true),
		sweep = SWEEP,
		heavy = HEAVY,
		call = CALL,
		hurl = HURL,
		swoop = SWOOP,
		aggro = ALERT,
		spawn = SPAWN,
		deathFall = DEATH,
	},
}
