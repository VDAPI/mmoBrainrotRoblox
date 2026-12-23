--!strict
-- Morvane, Queen of the Crypts (bossy.anim-morvane v1, 2026-12-23): her style on the biped template (Logic/BipedMotion
-- floated by Logic/SpiritMotion), registered as `morvane` by Data/BossStyles, whose conventions it keeps: keys in the
-- segments A, S, H, F, R of a timeline whose strike ends exactly on the server's hit, distances in leg lengths, pitch
-- > 0 forward / down, yaw > 0 to her left, an arm's p forward, o out, y across the body.
-- A dead queen: upright, unhurried, never on her feet. She spares every gesture and then strikes all at once. The model
-- has NO weapon in its hands (the real mesh, 2026-12-23): long bare claws and a gown whose train lies behind her. So a
-- blow is told by the line of both arms, by how high she floats and by the train, which follows her hips (`pyaw`,
-- `spin`, `ppitch`); the legs under the gown take no keys (Logic/SpiritMotion hangs them).
-- Each attack from the body alone, before its circle:
--   bolt        the right hand drawn back by her temple, a lunge of the open palm     (the regular blow)
--   dismiss     the right hand over the left shoulder, a backhand: "away"             (the other regular blow)
--   soulOrbs    a soul drawn up out of the low left palm by the right hand            (homing orbs)
--   soulVolley  the wrists crossed before her face, torn apart                        (the fan of three)
--   curse       risen, one claw straight up, then she stoops and presses it down      (cursed ground)
--   deathRing   sunk and wrapped in her own arms, then one whirl, the train a disc    (the ring)
--   soulReap    wound far to the right, both arms back like a scythe's haft, a glide  (the cone)
--   brand       stock still, the hand on her heart, then a single straight finger     (the mark)
--   requiem     lifted higher and higher, the arms to the vault, then she drops       (the channel)
--   spiral      one arm to the vault, one to the floor, turning as one with the souls (the turning stream)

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
	channel: boolean?,
	turnFeet: number?,
}

local TAU = 2 * math.pi

-- A pose: the base with every table of `...` laid on in turn (absolute values).
local function from(base: Pose, ...: Pose): Pose
	local out = table.clone(base)
	for _, over in { ... } do
		for k, v in over do
			out[k] = v
		end
	end
	return out
end

local function key(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- One arm: raised forward, out to the side, in across the body, the elbow, the wrist.
local function right(p: number, o: number, y: number, e: number, w: number?): Pose
	return { aRp = p, aRo = o, aRy = y, eR = e, wRp = w or 0 }
end
local function left(p: number, o: number, y: number, e: number, w: number?): Pose
	return { aLp = p, aLo = o, aLy = y, eL = e, wLp = w or 0 }
end
local function both(p: number, o: number, y: number, e: number, w: number?): Pose
	return from(right(p, o, y, e, w), left(p, o, y, e, w))
end

---------------------------------------------------------------- the stances

-- alone: the hands laid one over the other before her waist, the head high
local REST: Pose = from(
	{ py = 0.08, spitch = -0.03, hpitch = -0.02, aRt = 1.15, aLt = 1.15 },
	right(0.12, 0.3, 0, 1.35, 0.15),
	left(0.02, 0.3, 0, 1.3, 0.15)
)
-- in the fight: the right hand raised before her as if holding a court silent, the left held low and open, away
local GUARD: Pose = from(
	{ py = 0.13, pyaw = -0.12, syaw = 0.06, spitch = -0.02, hyaw = 0.06, hpitch = 0.02, cRu = 0.05, cLu = 0.05 },
	right(0.4, 0.4, -0.25, 1.95, 0.45),
	left(0.1, 0.62, -0.1, 0.4, -0.55)
)
local function g(...: Pose): Pose
	return from(GUARD, ...)
end
-- facing straight ahead (the poses both arms share)
local AHEAD: Pose = { pyaw = 0, syaw = 0, hyaw = 0 }

local A: { [string]: Action } = {}

---------------------------------------------------------------- the regular blows

-- the bolt: the hand rises back beside her temple, the other points the victim out, a breath of stillness; then the
-- whole figure glides in behind the open palm
do
	local out = g(
		{ py = 0.1, pz = -0.24, pyaw = 0.2, ppitch = 0.12, syaw = 0.34, spitch = 0.1, hyaw = -0.4, hpitch = -0.12 },
		{ cRf = 0.35 },
		right(1.35, 0.06, -0.55, 0.05, -0.75),
		left(-0.35, 0.5, -0.1, 0.35, -0.2)
	)
	A.bolt = {
		strike = 0.2,
		follow = 0.32,
		recover = 0.55,
		legs = true,
		lag = { head = 0.04 },
		keys = {
			key(
				"A",
				0.8,
				"inout",
				g(
					{ py = 0.18, pz = 0.08, pyaw = -0.3, syaw = -0.38, spitch = -0.1, hyaw = 0.6, cRu = 0.2 },
					right(1.35, 1.25, -0.5, 2.0, 0.5),
					left(1.2, 0.25, 0.2, 0.25, -0.3)
				)
			),
			key(
				"A",
				1,
				"out",
				g(
					{ py = 0.19, pz = 0.1, pyaw = -0.34, syaw = -0.44, spitch = -0.13, hyaw = 0.68, cRu = 0.24 },
					right(1.35, 1.35, -0.6, 2.1, 0.6),
					left(1.25, 0.25, 0.22, 0.18, -0.3)
				)
			),
			key("S", 1, "in", out),
			key("F", 1, "out", from(out, { pz = -0.29, syaw = 0.4 }, right(1.3, 0.1, -0.5, 0.12, -0.55))),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the dismissal: the back of the right hand laid over the left shoulder, the face turned away from him over it; then
-- the arm whips out flat before her, the way one sends a servant off
do
	local out = g(
		{ py = 0.12, pz = -0.1, pyaw = -0.16, syaw = -0.12, spitch = 0.06, hyaw = 0.25, hpitch = -0.1 },
		right(1.5, 0.22, -0.05, 0.08, -0.5),
		left(0.15, 0.35, 0.25, 0.9, 0)
	)
	A.dismiss = {
		strike = 0.2,
		follow = 0.38,
		recover = 0.55,
		legs = true,
		lag = { head = 0.05, free = 0.05 },
		keys = {
			key(
				"A",
				0.85,
				"inout",
				g(
					{ py = 0.16, pz = 0.05, pyaw = 0.38, syaw = 0.42, spitch = 0.02, sroll = -0.06, hyaw = -0.5 },
					{ hpitch = -0.12, cRf = 0.35 },
					right(1.45, 0.05, 1.05, 2.05, 0.4),
					left(-0.2, 0.45, 0, 0.5, -0.3)
				)
			),
			key(
				"A",
				1,
				"out",
				g(
					{ py = 0.17, pz = 0.06, pyaw = 0.44, syaw = 0.5, spitch = 0.02, sroll = -0.08, hyaw = -0.6 },
					{ hpitch = -0.15, cRf = 0.4 },
					right(1.5, 0.05, 1.12, 2.15, 0.5),
					left(-0.25, 0.45, 0, 0.5, -0.3)
				)
			),
			key("S", 1, "in", out),
			key(
				"F",
				0.55,
				"out",
				from(out, { pyaw = -0.42, syaw = -0.5, hyaw = 0.6 }, right(1.2, 1.25, -0.4, 0.12, -0.9))
			),
			key(
				"F",
				1,
				"inout",
				from(out, { pyaw = -0.4, syaw = -0.46, hyaw = 0.55 }, right(1.05, 1.15, -0.35, 0.25, -0.7))
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- the souls

-- the soul orbs (W 1.1): bent over the open left palm, low before her, the right claw closes on what lies in it and
-- draws it up, higher than her face; then both palms send it off
do
	local low = g(
		AHEAD,
		{ py = 0.08, spitch = 0.3, hpitch = 0.3 },
		left(0.75, 0.15, 0.4, 0.75, -0.5),
		right(1.0, 0.15, 0.5, 0.9, 0.5)
	)
	local high = g(
		AHEAD,
		{ py = 0.2, pz = 0.06, spitch = -0.14, hpitch = -0.12, cRu = 0.35 },
		left(0.7, 0.18, 0.45, 0.95, -0.7),
		right(2.45, 0.2, 0.25, 0.75, 0.9)
	)
	local out = g(
		AHEAD,
		{ py = 0.1, pz = -0.22, ppitch = 0.12, spitch = 0.16, hpitch = -0.15, cRf = 0.3, cLf = 0.3 },
		both(1.4, 0.1, -0.22, 0.1, -0.9)
	)
	A.soulOrbs = {
		strike = 0.2,
		follow = 0.45,
		recover = 0.6,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			key("A", 0.4, "inout", low),
			key("A", 0.92, "inout", high),
			key("A", 1, "lin", from(high, { py = 0.21, tremble = 0.012 })),
			key("S", 1, "in", out),
			key("F", 1, "out", from(out, { pz = -0.26, spitch = 0.12 }, both(1.3, 0.3, -0.4, 0.2, -0.6))),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the soul volley (W 0.8): the wrists crossed before her face, the claws up, the eyes over them; torn apart forward
do
	local crossed = g(
		AHEAD,
		{ py = 0.2, pz = 0.07, spitch = 0.05, hpitch = 0.18, cRf = 0.35, cLf = 0.35 },
		{ aRt = 0.75, aLt = 0.75 },
		right(0.95, 0.12, 0.15, 1.95, 0.2),
		left(0.75, 0.12, 0.15, 1.95, 0.2)
	)
	local out = g(
		AHEAD,
		{ py = 0.09, pz = -0.18, ppitch = 0.1, spitch = 0.14, hpitch = -0.22 },
		{ aRt = 0, aLt = 0 },
		both(1.45, 0.3, -0.5, 0.06, -0.7)
	)
	A.soulVolley = {
		strike = 0.17,
		follow = 0.4,
		recover = 0.55,
		legs = true,
		lag = { head = 0.04 },
		keys = {
			key("A", 0.75, "inout", crossed),
			key("A", 1, "out", from(crossed, { tremble = 0.015, py = 0.22, spitch = 0.1, hpitch = 0.24 })),
			key("S", 1, "in", out),
			key("F", 0.6, "out", from(out, { pz = -0.22, spitch = 0.06 }, both(1.0, 1.15, -0.35, 0.1, -0.6))),
			key("F", 1, "inout", from(out, { pz = -0.18, spitch = 0.04 }, both(0.8, 1.05, -0.3, 0.25, -0.5))),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- the ground

-- the curse (W 1.8): she lifts off the floor with one claw reaching straight up, looking down at the place she has
-- chosen; then the whole queen comes down on it, stooping, and holds the claw pressed over the ground
do
	local up = g(
		{ py = 0.4, pz = 0.12, pyaw = 0.16, syaw = 0.12, spitch = -0.1, sroll = 0.12, hyaw = -0.15, hpitch = 0.42 },
		{ cLu = 0.4 },
		left(2.95, 0.12, 0, 0.15, 0.7),
		right(0.0, 0.5, -0.2, 0.5, -0.4)
	)
	local press = g(
		{ py = 0.05, pz = -0.3, pyaw = -0.22, ppitch = 0.34, syaw = -0.3, spitch = 0.85, hyaw = 0.3, hpitch = -0.45 },
		{ cLf = 0.4 },
		left(1.0, 0.05, 0.1, 0.04, -0.95),
		right(-0.75, 0.75, -0.2, 0.35, -0.3)
	)
	A.curse = {
		strike = 0.24,
		follow = 0.75,
		recover = 0.65,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			key(
				"A",
				0.3,
				"inout",
				g(
					{ py = 0.08, pyaw = 0.05, spitch = 0.18, hpitch = 0.25 },
					left(0.6, 0.35, 0.3, 1.5, 0.4),
					right(0.4, 0.4, 0, 0.8, -0.2)
				)
			),
			key("A", 0.8, "inout", up),
			key("A", 1, "out", from(up, { py = 0.44, pz = 0.15, spitch = -0.16, tremble = 0.012 })),
			key("S", 1, "in", press),
			key("F", 0.2, "out", from(press, { py = 0.03, spitch = 0.95 })),
			key("F", 0.75, "inout", from(press, { py = 0.05, spitch = 0.9, tremble = 0.012 })),
			key("F", 1, "inout", from(press, { py = 0.07, spitch = 0.75, tremble = 0 })),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the death ring (W 2.5, safe under her hands): she sinks and folds up, wrapped in her own arms, winding round
-- against the whirl; then one turn on the spot with the arms flung out, the train sweeping a circle behind them
do
	local fold = g(
		AHEAD,
		{ py = 0.06, ppitch = 0.12, spitch = 0.5, hpitch = 0.6, cRf = 0.4, cLf = 0.4 },
		{ aRt = 1.3, aLt = 1.3 },
		right(0.12, 0.25, 0, 1.5, 0.3),
		left(0, 0.25, 0, 1.65, 0.3)
	)
	local wide = g(
		AHEAD,
		{ py = 0.3, ppitch = 0.06, spitch = -0.14, hpitch = -0.15, cRu = 0.1, cLu = 0.1 },
		{ aRt = 0, aLt = 0 },
		both(0.55, 1.5, -0.2, 0.05, -0.3)
	)
	A.deathRing = {
		strike = 0.7,
		follow = 1.05,
		recover = 0.75,
		legs = true,
		lag = { head = 0.04 },
		keys = {
			key("A", 0.35, "inout", from(fold, { spin = -0.25 })),
			key("A", 0.8, "inout", from(fold, { tremble = 0.014, spin = -0.7, spitch = 0.6, hpitch = 0.7 })),
			key("A", 1, "inout", from(fold, { tremble = 0.03, spin = -0.85, py = 0.05, spitch = 0.66, hpitch = 0.75 })),
			-- (one speed through the hit: 17.7 rad/s at the end of the first part, over the second, into the last turn)
			key(
				"S",
				0.64,
				"in",
				from(wide, { spin = 1.81, py = 0.16, spitch = 0.1, hpitch = 0.1 }, both(0.6, 0.9, 0.1, 0.8, 0))
			),
			key("S", 1, "lin", from(wide, { spin = TAU })),
			key("F", 1, "out", from(wide, { spin = 2 * TAU, py = 0.26 }, both(0.4, 1.15, -0.1, 0.2, -0.4))),
			key("R", 1, "inout", from(GUARD, { spin = 2 * TAU })),
		},
	}
end

-- the soul reap (W 1.8, a cone 26 studs long): the hands close on a haft that is not there and draw it far back to the
-- right, the train winding round, her eyes never leaving him; the blow glides in and cuts across from right to left,
-- the hands passing before her at the hit
do
	local wound = g(
		{ py = 0.18, pz = 0.16, pyaw = -0.75, ppitch = -0.02, syaw = -0.62, spitch = -0.05, sroll = -0.12 },
		{ hyaw = 1.15, hpitch = 0.05, cRu = 0.2, cLf = 0.4 },
		right(1.2, 1.2, -0.75, 0.45, 0.2),
		left(1.45, 0.02, 0.95, 0.55, 0.2)
	)
	local cut = g(
		{ py = 0.07, pz = -0.36, pyaw = 0.12, ppitch = 0.22, syaw = 0.2, spitch = 0.26, hyaw = -0.2, hpitch = -0.3 },
		{ cRf = 0.35, cLf = 0.2 },
		right(1.5, 0.05, -0.65, 0.06, -0.2),
		left(1.4, 0.3, 0.05, 0.3, -0.2)
	)
	local past = from(
		cut,
		{ pz = -0.42, pyaw = 0.8, syaw = 0.62, spitch = 0.22, hyaw = -0.8, sroll = 0.1 },
		right(1.15, 0.05, 0.85, 0.12, -0.1),
		left(1.1, 1.25, -0.5, 0.2, -0.2)
	)
	A.soulReap = {
		strike = 0.26,
		follow = 0.7,
		recover = 0.75,
		legs = true,
		lag = { head = 0.03 },
		keys = {
			key(
				"A",
				0.3,
				"inout",
				g(AHEAD, { py = 0.1, spitch = 0.12, hpitch = 0.1 }, both(1.05, 0.12, 0.35, 0.8, 0.2))
			),
			key("A", 0.8, "inout", wound),
			key("A", 1, "out", from(wound, { pyaw = -0.85, syaw = -0.7, hyaw = 1.3, py = 0.2, tremble = 0.008 })),
			key("S", 1, "in", cut),
			key("F", 0.4, "out", past),
			key("F", 1, "inout", from(past, { pyaw = 0.7, syaw = 0.5, hyaw = -0.6, pz = -0.3, py = 0.1 })),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the crypt brand (W 1.2): the sentence. She draws herself up, the right hand behind her back, the left laid on her
-- heart, the head bowed: nothing moves. Then one straight arm and a finger, the chin lifted
do
	local vow = g(
		{ py = 0.2, pz = 0.04, pyaw = 0.2, syaw = 0.14, spitch = -0.02, hyaw = -0.2, hpitch = 0.4 },
		{ aLt = 1.3 },
		left(0.35, 0.3, 0.1, 1.75, 0.2),
		right(-0.55, 0.25, 0.3, 1.0, 0)
	)
	local point = g(
		{ py = 0.24, pz = -0.06, pyaw = -0.34, syaw = -0.4, spitch = -0.08, hyaw = 0.62, hpitch = -0.18, cLf = 0.3 },
		{ aLt = 0 },
		left(1.45, 0.05, -1.0, 0.0, 0.05),
		right(-0.6, 0.25, 0.3, 1.0, 0)
	)
	A.brand = {
		strike = 0.16,
		follow = 0.65,
		recover = 0.6,
		legs = true,
		lag = { head = 0.06 },
		keys = {
			key("A", 0.55, "inout", vow),
			key("A", 1, "lin", from(vow, { py = 0.22, hpitch = 0.44 })),
			key("S", 1, "in", point),
			key("F", 0.55, "out", from(point, { py = 0.25 })),
			-- the hand turns over and closes on him
			key("F", 1, "inout", from(point, left(1.35, 0.05, -0.95, 0.4, 0.8))),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- the channels

-- the requiem (W 5, damage breaks it): from bowed with the palms at her sides she is lifted off the floor, the arms
-- opening to a cross and on up to the vault, the head falling back, the strain growing; at the end she drops out of the
-- air and the dirge breaks under her arms
do
	local cross =
		g(AHEAD, { py = 0.34, spitch = -0.1, hpitch = -0.2, cRu = 0.2, cLu = 0.2 }, both(0.5, 1.45, -0.1, 0.2, -0.5))
	local vault = g(
		AHEAD,
		{ py = 0.6, ppitch = -0.04, spitch = -0.28, hpitch = -0.55, cRu = 0.45, cLu = 0.45 },
		both(0.35, 2.55, 0, 0.12, -0.5)
	)
	local drop = g(
		AHEAD,
		{ py = 0.09, pz = -0.1, ppitch = 0.3, spitch = 0.7, hpitch = 0.1, cRf = -0.2, cLf = -0.2 },
		both(0.1, 1.25, -0.2, 0.06, -0.6)
	)
	A.requiem = {
		strike = 0.3,
		follow = 1.0,
		recover = 0.9,
		legs = true,
		full = true,
		lag = { head = 0.08 },
		keys = {
			key(
				"A",
				0.1,
				"inout",
				g(AHEAD, { py = 0.06, spitch = 0.22, hpitch = 0.45 }, both(0.15, 0.3, 0, 0.35, -0.6))
			),
			key("A", 0.36, "inout", cross),
			key("A", 0.66, "inout", from(vault, { py = 0.52, tremble = 0.006 })),
			key("A", 0.86, "inout", from(vault, { tremble = 0.016, sroll = 0.05 })),
			key("A", 1, "inout", from(vault, { tremble = 0.03, py = 0.66, spitch = -0.34, hpitch = -0.65 })),
			key("S", 1, "in", drop),
			key("F", 0.25, "out", from(drop, { py = 0.07, spitch = 0.82 })),
			key(
				"F",
				1,
				"inout",
				from(drop, { py = 0.1, ppitch = 0.2, spitch = 0.5, hpitch = 0.3 }, both(0.3, 0.7, 0, 0.25, -0.5))
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the spiral (W 1.2, then ten orbs a fifth of a second apart while she turns about 130 degrees to the right): wound up
-- with both arms round her left side, then one long line from the hand at the vault to the hand at the floor, the arms
-- trading places as she turns (`turnFeet` 1: she turns as one)
do
	local wound = g(
		{ py = 0.08, pyaw = 0.45, syaw = 0.4, spitch = 0.2, sroll = 0.12, hyaw = -0.4, hpitch = 0.2, cRf = 0.4 },
		right(0.9, 0.02, 1.15, 0.9, 0.2),
		left(-0.1, 0.6, -0.1, 0.7, 0)
	)
	local line = g(
		AHEAD,
		{ py = 0.3, spitch = -0.12, sroll = 0.2, hroll = -0.1, hpitch = -0.1, cRu = 0.35 },
		right(0.3, 2.45, 0, 0.08, -0.4),
		left(0.15, 0.85, -0.2, 0.08, -0.6)
	)
	A.spiral = {
		strike = 0.26,
		follow = 0.5,
		recover = 0.7,
		legs = true,
		channel = true,
		turnFeet = 1,
		lag = { head = 0.05 },
		keys = {
			key("A", 0.85, "inout", wound),
			key("A", 1, "out", from(wound, { tremble = 0.012, pyaw = 0.52, py = 0.06 })),
			key("S", 1, "in", line),
			key("H", 0.12, "out", from(line, { py = 0.33, sroll = 0.24 })),
			key(
				"H",
				0.5,
				"inout",
				from(
					line,
					{ py = 0.36, sroll = 0, hroll = 0, hyaw = -0.2, cRu = 0.1, cLu = 0.1 },
					both(0.3, 1.5, 0, 0.08, -0.5)
				)
			),
			key(
				"H",
				1,
				"inout",
				from(
					line,
					{ py = 0.32, sroll = -0.2, hroll = 0.1, hyaw = -0.1, cRu = 0, cLu = 0.35 },
					right(0.15, 0.85, -0.2, 0.08, -0.6),
					left(0.3, 2.45, 0, 0.08, -0.4)
				)
			),
			key("F", 1, "inout", g(AHEAD, { py = 0.2, spitch = 0.06 }, both(0.4, 0.8, 0, 0.3, -0.5))),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- the voice

-- the wail (the first sight of the fighters, the second phase): a long breath drawn in with the hands coming up to her
-- throat, the head back; then the scream, thrown forward over them with the arms streaming behind, swept from side to
-- side until the breath is spent
do
	local breath = g(
		AHEAD,
		{ py = 0.3, pz = 0.12, ppitch = -0.04, spitch = -0.3, hpitch = -0.5, cRu = 0.4, cLu = 0.4 },
		both(1.05, 0.25, 0.65, 2.1, 0.3)
	)
	local scream = g(
		AHEAD,
		{ py = 0.18, pz = -0.3, ppitch = 0.3, spitch = 0.34, hpitch = -0.6, cRf = -0.3, cLf = -0.3 },
		both(-0.7, 0.75, -0.3, 0.1, 0.3)
	)
	A.wail = {
		strike = 0.24,
		follow = 1.2,
		recover = 0.8,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			key("A", 0.85, "inout", breath),
			key("A", 1, "out", from(breath, { spitch = -0.35, hpitch = -0.58, py = 0.33 })),
			key("S", 1, "in", scream),
			key("F", 0.35, "inout", from(scream, { tremble = 0.022, hyaw = 0.4, syaw = 0.16, pz = -0.34 })),
			key("F", 0.75, "inout", from(scream, { tremble = 0.018, hyaw = -0.4, syaw = -0.16, pz = -0.32 })),
			key("F", 1, "inout", from(scream, { spitch = 0.45, hpitch = -0.05, pz = -0.2, py = 0.1, tremble = 0 })),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the rage (her last phase, the enrage): doubled over with the claws at her own head, shaking; then the dignity goes:
-- she bursts upright into the air with every finger spread, and comes down glaring over raised claws
do
	local claw = g(
		AHEAD,
		{ py = 0.04, ppitch = 0.1, spitch = 0.55, hpitch = 0.45, cRu = 0.4, cLu = 0.4, cRf = 0.2, cLf = 0.2 },
		both(1.95, 0.4, 0.35, 2.3, 0.4)
	)
	local burst = g(
		AHEAD,
		{ py = 0.5, pz = 0.05, ppitch = -0.02, spitch = -0.32, hpitch = -0.5, cRu = 0.4, cLu = 0.4 },
		both(0.45, 1.95, -0.1, 0.5, -0.4)
	)
	A.rage = {
		strike = 0.22,
		follow = 1.3,
		recover = 0.6,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			key("A", 0.6, "inout", claw),
			key("A", 1, "inout", from(claw, { tremble = 0.035, py = 0.0, spitch = 0.66, hyaw = 0.12 })),
			key("S", 1, "in", burst),
			key("F", 0.45, "out", from(burst, { tremble = 0.025, py = 0.56, spitch = -0.36 })),
			key(
				"F",
				1,
				"inout",
				g(
					AHEAD,
					{ py = 0.2, pz = -0.2, ppitch = 0.14, spitch = 0.3, hpitch = -0.15, tremble = 0.01 },
					both(1.3, 0.7, -0.05, 1.1, 0.4)
				)
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- broken, risen, ended

-- the stagger (the requiem broken, 3 s): struck out of the air, thrown back; then she hangs over herself with one hand
-- to her brow, the other arm dead, sways, and only slowly lifts the head: last of all the chin
do
	local sag = g(
		{ py = 0.0, pz = 0.02, pyaw = 0.12, ppitch = 0.14, syaw = 0.1, spitch = 0.62, sroll = 0.14 },
		{ hyaw = 0, hpitch = 0.6, hroll = 0.2, cRu = 0, cLu = 0 },
		right(0.95, 0.12, 0.5, 2.05, 0.4),
		left(0.55, 0.08, 0, 0.12, 0.3)
	)
	A.stagger = {
		strike = 0.24,
		follow = 1.7,
		recover = 1.1,
		legs = true,
		lag = { head = 0.1, free = 0.08 },
		keys = {
			key(
				"S",
				1,
				"out",
				g(
					AHEAD,
					{ py = 0.26, pz = 0.3, ppitch = -0.06, spitch = -0.45, sroll = 0.1, hpitch = -0.5, hroll = 0.15 },
					right(1.0, 1.05, -0.3, 0.5, -0.4),
					left(0.6, 1.3, -0.4, 0.35, -0.4)
				)
			),
			key("F", 0.32, "inout", sag),
			key("F", 0.68, "inout", from(sag, { sroll = -0.1, hroll = -0.12, pyaw = -0.02, spitch = 0.56, py = 0.03 })),
			key("F", 1, "inout", from(sag, { sroll = 0.04, hroll = 0.06, spitch = 0.46, hpitch = 0.5, py = 0.05 })),
			key("R", 0.6, "inout", g({ spitch = 0.08, hpitch = 0.32, py = 0.12 }, right(0.8, 0.25, 0.25, 1.6, 0.3))),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the entrance (its hit is the client's 0.5 s; the rising is the follow-through): a bowed shade over the floor, only
-- just there, that gathers itself (`fade`), rises unfolding with the arms carried up from her sides, and last of all
-- lifts its head and looks
do
	local bowed = g(
		AHEAD,
		{ py = 0.0, ppitch = 0.2, spitch = 0.75, hpitch = 0.75, cRf = 0.3, cLf = 0.3 },
		right(0.75, 0.02, 0.85, 1.4, 0.4),
		left(0.65, 0.02, 0.85, 1.4, 0.4)
	)
	A.spawn = {
		strike = 0.4,
		follow = 2.2,
		recover = 0.8,
		legs = true,
		full = true,
		lag = { head = 0.12 },
		keys = {
			key("A", 0, "lin", from(bowed, { fade = 1 })),
			key("S", 1, "inout", from(bowed, { fade = 0.75, py = 0.02 })),
			key("F", 0.2, "inout", from(bowed, { fade = 0.35, py = 0.04, tremble = 0.006 })),
			key(
				"F",
				0.62,
				"inout",
				g(
					AHEAD,
					{ fade = 0, tremble = 0, py = 0.42, spitch = 0.05, hpitch = 0.5, cRu = 0.15, cLu = 0.15 },
					both(0.4, 1.15, -0.1, 0.35, 0.5)
				)
			),
			key(
				"F",
				1,
				"inout",
				g(AHEAD, { fade = 0, py = 0.36, spitch = -0.12, hpitch = -0.15 }, both(0.6, 1.0, -0.1, 0.3, -0.5))
			),
			key("R", 1, "inout", from(GUARD, { fade = 0 })),
		},
	}
end

-- the death (about 5 s, the look's clone breaking up over it): the last blow bends her back; what held her up is drawn
-- out through her breast and lifts her with it, the arms hanging behind; it lets go, she sinks, reaches once more for
-- something before her, and folds down over her gown
do
	local torn = g(
		AHEAD,
		{ py = 0.5, pz = 0.02, ppitch = -0.04, spitch = -0.5, hpitch = -0.7, cRf = -0.3, cLf = -0.3 },
		both(-0.35, 0.65, -0.35, 0.1, 0.2)
	)
	local reach = g(
		AHEAD,
		{ py = 0.06, pz = -0.08, ppitch = 0.16, spitch = 0.45, hpitch = -0.1, sroll = 0.06, cRf = 0.4 },
		right(1.35, 0.1, 0.1, 0.2, -0.5),
		left(0.5, 0.1, 0.5, 1.2, 0.2)
	)
	A.death = {
		strike = 0.22,
		follow = 1.7,
		recover = 2.9,
		legs = true,
		hold = true,
		full = true,
		lag = { head = 0.12, free = 0.1 },
		keys = {
			key(
				"S",
				1,
				"out",
				g(
					AHEAD,
					{ py = 0.18, pz = 0.2, spitch = -0.4, hpitch = 0.15, sroll = -0.08 },
					right(0.9, 0.7, -0.1, 0.7, -0.3),
					left(0.6, 0.8, -0.1, 0.6, -0.3)
				)
			),
			key("F", 0.6, "inout", from(torn, { tremble = 0.03, py = 0.42 })),
			key("F", 1, "inout", from(torn, { tremble = 0.015, py = 0.54, spitch = -0.56, hpitch = -0.8 })),
			key("R", 0.34, "inout", reach),
			key("R", 0.52, "inout", from(reach, { py = 0.04, spitch = 0.52, hpitch = -0.05, tremble = 0.012 })),
			key(
				"R",
				1,
				"inout",
				from(
					reach,
					{ py = -0.3, pz = -0.05, ppitch = 0.75, spitch = 1.0, hpitch = 0.6, sroll = 0.12, hroll = 0.2 },
					{ tremble = 0, cRf = 0.2 },
					right(1.0, 0.1, 0.2, 0.25, 0.4),
					left(0.75, 0.05, 0.3, 0.6, 0.3)
				)
			),
		},
	}
end

---------------------------------------------------------------- the style

-- A blow stirs her a little: she rocks and gives way, the hands lift.
local FLINCH: { [string]: Pose } = {
	front = { spitch = -0.2, hpitch = -0.14, pz = 0.07, aRo = 0.12, aLo = 0.16, eR = -0.15 },
	back = { spitch = 0.2, hpitch = 0.14, pz = -0.06, ppitch = 0.05 },
	left = { sroll = -0.18, hroll = -0.12, syaw = 0.12, px = 0.06 },
	right = { sroll = 0.18, hroll = 0.12, syaw = -0.12, px = -0.06 },
}
local STILL = { k = 1, duty = 1, lift = 0, bob = 0, sway = 0, yaw = 0, lean = 0 }

return {
	guard = GUARD,
	procedural = { float = true, rest = REST, runAt = 99, walk = STILL, run = STILL },
	-- the drift: she tips into her way like a sail, the train lifting late behind her
	spirit = {
		speed = 12,
		bob = 0.032,
		bobHz = 0.28,
		sway = 0.04,
		swayHz = 0.19,
		lean = 0.19,
		leanLag = 0.5,
		trail = { pitch = 0.27, lag = 0.5, lag2 = 0.95, flutter = 0.06 },
	},
	idleEvery = { 6, 10 },
	rate = 0.04,
	basic = { "bolt", "dismiss" },
	throw = "bolt",
	abilities = {
		shadowBolt = "soulOrbs",
		shadowBoltFast = "soulVolley",
		curseField = "curse",
		deathRing = "deathRing",
		soulReap = "soulReap",
		cryptBrand = "brand",
		requiem = "requiem",
		mv_soulOrbs = "soulOrbs",
		mv_soulVolley = "soulVolley",
		mv_spiral = "spiral",
	},
	death = { "death" },
	aggro = "wail",
	spawn = "spawn",
	flinch = FLINCH,
	boss = {
		dip = 0,
		roll = 0,
		lean = 0,
		wide = 0,
		calm = 0.4,
		scan = 0.4,
		breath = { 4.2, 0.045 },
		castDamp = 0.85,
		-- enraged: higher, tipped toward her prey, both claws up before her, the head low between the shoulders
		rage = g(
			AHEAD,
			{ py = 0.26, ppitch = 0.12, spitch = 0.2, hpitch = -0.12, cRu = 0.35, cLu = 0.35 },
			right(0.85, 0.75, -0.5, 1.55, 0.6),
			left(0.6, 0.85, -0.5, 1.4, 0.6)
		),
		-- shielded by her dead: the arms opened to them, palms up, the face to the vault
		shield = g(
			AHEAD,
			{ py = 0.3, spitch = -0.12, hpitch = -0.3, cRu = 0.15, cLu = 0.15 },
			right(0.4, 1.75, -0.1, 0.45, -0.6),
			left(0.2, 1.05, -0.2, 0.3, -0.7)
		),
		roar = "wail",
		rageRoar = "rage",
		stagger = "stagger",
		roarHit = 0.9,
	},
	actions = A,
}
