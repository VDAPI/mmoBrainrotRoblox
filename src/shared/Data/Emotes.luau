--!strict
-- Emotes (S123, DESIGN-17 §4): procedural gestures in the format of Data/SkillMotions (Motion: keys, recover,
-- loop?), played by AnimationController.Emote on every client. `aliases` are what "/e <alias>" accepts (ASCII,
-- lower case, unique across emotes). `loop` emotes hold until the character moves, attacks or casts. `clip` (2026-11-01,
-- Logic/EmoteClip) is an R15 animation id played instead of the motion when it loaded (nil / 0 = procedural); the
-- motion stays the fallback. wave, point, cheer, laugh and the three dances play Roblox's own R15 emotes of the default
-- Animate script (owned by Roblox, so every experience may play them); the other emotes have no matching Roblox emote.
-- Joint angles follow the header of Data/SkillMotions (degrees in the torso frame; root = { pitch, yaw, roll, lift }),
-- plus the neck (2026-12-12: + x tilts the head back, + y turns it left, + z tilts it left, as Logic/CharacterLife).
-- An emote never has combat events (hit, release, land) nor `lock`: it does not hold the character in place.
-- Cosmetics of kind "emote" point at these ids (Data/Cosmetics `emote`); one cosmetic per emote (tests/cosmetics2).
-- Owner 2026-12-12 ("emotki są słabe"): every motion was redone `smooth` (Logic/SkillPose: the keys flow into each
-- other instead of stopping on each), with the head, the waist and the legs taking part (anticipation, overshoot,
-- weight), and new emotes joined; `fx` (EmoteController) floats a picture over the head while the emote plays.

local SkillMotions = require("./SkillMotions")

type Pose = SkillMotions.Pose
type Key = SkillMotions.Key
type Ease = SkillMotions.Ease

-- A picture (hudicons/fx_<art>; the plain `glyph` in `color` until its sheet loads) floating up over the head
-- (EmoteController): every `every` seconds from `from`, `count` times at most
-- (nil = while the emote plays); `size` in studs (default 1.2).
export type Fx =
	{ art: string, glyph: string, color: string, from: number, every: number, count: number?, size: number? }

export type Emote = { id: string, aliases: { string }, motion: SkillMotions.Motion, clip: number?, fx: Fx? }

local function k(t: number, pose: Pose, ease: Ease?): Key
	return { t = t, pose = pose, ease = ease }
end

local function merge(...: Pose): Pose
	local out: Pose = {}
	for i = 1, select("#", ...) do
		local pose = select(i, ...)
		for joint, value in pose do
			out[joint] = value
		end
	end
	return out
end

-- The pose seen in a mirror: right and left swap, every turn and side tilt flips.
local SWAP = {
	rShoulder = "lShoulder",
	lShoulder = "rShoulder",
	rElbow = "lElbow",
	lElbow = "rElbow",
	rWrist = "lWrist",
	lWrist = "rWrist",
	rHip = "lHip",
	lHip = "rHip",
	rKnee = "lKnee",
	lKnee = "rKnee",
}
local function mirror(pose: Pose): Pose
	local out: Pose = {}
	for joint, v in pose do
		local to = SWAP[joint] or joint
		if joint == "rKnee" or joint == "lKnee" then
			out[to] = { v[1] }
		elseif joint == "root" then
			out[to] = { v[1], -v[2], -v[3], v[4] }
		else
			out[to] = { v[1], -v[2], -v[3] }
		end
	end
	return out
end

-- Both arms: `right` and its mirror image on the left.
local function both(right: Pose): Pose
	return merge(right, mirror(right))
end

-- The legs and the body lowered into a knee bend (depth 0..1).
local function bend(depth: number): Pose
	return {
		root = { 0, 0, 0, -0.55 * depth },
		rHip = { 34 * depth, 0, 2 },
		lHip = { 34 * depth, 0, -2 },
		rKnee = { 62 * depth },
		lKnee = { 62 * depth },
	}
end

-- Kneeling on the left knee. 2026-12-27: this pose, SIT and CROSSED are measured on the slim bodies: the knee, the seat
-- and both soles are on the ground together (before, the feet hung up to a stud under it).
local KNEEL: Pose = {
	root = { 0, 0, 0, -1.1 },
	rHip = { 99, 0, 6 },
	lHip = { -8, 0, -4 },
	rKnee = { 95 },
	lKnee = { 95 },
}

-- Sitting on the ground, the knees up and the soles down, leaning on the hands behind.
local SIT: Pose = {
	root = { 0, 0, 0, -2 },
	rHip = { 120, 0, 6 },
	lHip = { 128, 0, -6 },
	rKnee = { 50 },
	lKnee = { 62 },
	waist = { 12, 0, 0 },
	rShoulder = { -32, 0, 16 },
	rElbow = { 8, 0, 0 },
	lShoulder = { -32, 0, -16 },
	lElbow = { 8, 0, 0 },
}

-- The legs crossed on the ground, the knees out to the sides.
local CROSSED: Pose = {
	root = { 0, 0, 0, -2.02 },
	rHip = { 0, -120, -105 },
	lHip = { 0, 120, 105 },
	rKnee = { 120 },
	lKnee = { 120 },
}

-- The right hand to the chin, the left arm across the chest under the right elbow.
local PONDER: Pose = {
	rShoulder = { 48, 30, 0 },
	rElbow = { 138, 0, 0 },
	rWrist = { 10, 0, 0 },
	lShoulder = { 38, -38, 0 },
	lElbow = { 100, 0, 0 },
	waist = { -4, 0, 5 },
	neck = { -6, 4, 8 },
}

-- The upper arms out to the sides, the forearms up (a strongman's flex, a victory "V").
local FLEX_R: Pose = { rShoulder = { 90, -95, 0 }, rElbow = { 115, 0, 0 }, rWrist = { 20, 0, 0 } }

-- Hands on the hips (knuckles on the waist, elbows out).
local HIPS_R: Pose = { rShoulder = { -50, 40, 0 }, rElbow = { 100, 0, 0 }, rWrist = { -10, 0, 0 } }

-- Repeats `pose(i)` for i = 0..n-1 at `start + i * step` seconds (a rhythm: waves, claps, nods, bounces).
-- `easeOf(i)` (optional) eases into a key of its own (a clap snapping shut), nil = the smooth curve.
local function beat(
	start: number,
	step: number,
	n: number,
	pose: (i: number) -> Pose,
	easeOf: ((i: number) -> Ease?)?
): { Key }
	local out: { Key } = {}
	for i = 0, n - 1 do
		table.insert(out, k(start + i * step, pose(i), if easeOf then easeOf(i) else nil))
	end
	return out
end

-- Keys in one list (`parts` are keys or lists of keys, in time order).
local function keys(...: any): { Key }
	local out: { Key } = {}
	for i = 1, select("#", ...) do
		local part = select(i, ...)
		if part.t then
			table.insert(out, part)
		else
			for _, key in part do
				table.insert(out, key)
			end
		end
	end
	return out
end

local list: { Emote } = {
	{
		-- A greeting: the hand rises past the head and waves from the elbow, the head tilts towards it.
		id = "wave",
		clip = 507770239, -- Roblox's R15 "wave" (default Animate emote)
		aliases = { "wave", "machaj" },
		motion = {
			smooth = true,
			keys = keys(
				k(0.22, {
					rShoulder = { 70, 0, 22 },
					rElbow = { 70, 0, 0 },
					rWrist = { 10, 0, 0 },
					waist = { 0, 0, 2 },
					neck = { 2, 0, 0 },
				}),
				k(0.45, {
					rShoulder = { 150, 0, 40 },
					rElbow = { 38, 0, 0 },
					rWrist = { -10, 0, 0 },
					waist = { 3, -6, -4 },
					neck = { 6, -6, -8 },
					lShoulder = { 4, 0, -5 },
				}),
				beat(0.72, 0.27, 5, function(i: number): Pose
					local out = i % 2 == 0
					return {
						rShoulder = { 150, 0, if out then 54 else 30 },
						rElbow = { if out then 58 else 24, 0, 0 },
						rWrist = { if out then 14 else -14, 0, 0 },
						waist = { 3, -6, if out then -5 else -3 },
						neck = { 6, -6, if out then -9 else -6 },
						lShoulder = { 4, 0, -5 },
					}
				end),
				k(2.05, {
					rShoulder = { 105, 0, 30 },
					rElbow = { 60, 0, 0 },
					rWrist = { 0, 0, 0 },
					waist = { 1, -2, -1 },
					neck = { 2, -2, -2 },
					lShoulder = { 2, 0, -3 },
				})
			),
			recover = 0.45,
		},
	},
	{
		-- Pointing the way: a short wind-up, the arm shoots out and the whole body follows the line of the finger.
		id = "point",
		clip = 507770453, -- Roblox's R15 "point" (default Animate emote)
		aliases = { "point", "wskaz" },
		motion = {
			smooth = true,
			keys = {
				k(0.2, { rShoulder = { 34, -6, 12 }, rElbow = { 70, 0, 0 }, waist = { 0, 8, 0 }, neck = { 0, 6, 0 } }),
				k(0.42, {
					rShoulder = { 94, 8, 0 },
					rElbow = { 2, 0, 0 },
					rWrist = { -8, 0, 0 },
					waist = { -4, -12, 0 },
					neck = { 2, -10, 0 },
					lShoulder = { 12, 0, -10 },
					lElbow = { 34, 0, 0 },
				}, "back"),
				k(1.1, {
					rShoulder = { 91, 10, 0 },
					rElbow = { 4, 0, 0 },
					rWrist = { -6, 0, 0 },
					waist = { -3, -11, 0 },
					neck = { 3, -12, 2 },
					lShoulder = { 10, 0, -9 },
					lElbow = { 30, 0, 0 },
				}),
				k(1.7, {
					rShoulder = { 92, 9, 0 },
					rElbow = { 3, 0, 0 },
					rWrist = { -8, 0, 0 },
					waist = { -4, -12, 0 },
					neck = { 1, -9, 0 },
					lShoulder = { 12, 0, -10 },
					lElbow = { 32, 0, 0 },
				}),
			},
			recover = 0.45,
		},
	},
	{
		-- A court bow: the left foot steps back, the right hand to the heart, the left arm swept back; a slow bow and
		-- a flourish of the hand on the way up.
		id = "bow",
		aliases = { "bow", "uklon" },
		motion = {
			smooth = true,
			keys = {
				k(0.3, {
					rShoulder = { 45, 40, 0 },
					rElbow = { 112, 0, 0 },
					lShoulder = { -20, 0, -12 },
					lElbow = { 18, 0, 0 },
					lHip = { -14, 0, -2 },
					lKnee = { 12 },
					rHip = { 4, 0, 0 },
					rKnee = { 4 },
					waist = { 3, 0, 0 },
					neck = { 4, 0, 0 },
				}),
				k(0.85, {
					rShoulder = { 55, 42, 0 },
					rElbow = { 115, 0, 0 },
					lShoulder = { -34, 0, -16 },
					lElbow = { 10, 0, 0 },
					lHip = { -16, 0, -2 },
					lKnee = { 22 },
					rHip = { 12, 0, 0 },
					rKnee = { 14 },
					root = { -4, 0, 0, -0.12 },
					waist = { -44, 0, 0 },
					neck = { -16, 0, 0 },
				}),
				k(1.45, {
					rShoulder = { 56, 42, 0 },
					rElbow = { 116, 0, 0 },
					lShoulder = { -36, 0, -17 },
					lElbow = { 8, 0, 0 },
					lHip = { -16, 0, -2 },
					lKnee = { 24 },
					rHip = { 13, 0, 0 },
					rKnee = { 16 },
					root = { -4, 0, 0, -0.14 },
					waist = { -47, 0, 0 },
					neck = { -19, 0, 0 },
				}),
				k(1.95, {
					rShoulder = { 70, -20, 42 },
					rElbow = { 28, 0, 0 },
					rWrist = { -20, 0, 0 },
					lShoulder = { -12, 0, -8 },
					lElbow = { 14, 0, 0 },
					lHip = { -6, 0, -1 },
					lKnee = { 6 },
					rHip = { 2, 0, 0 },
					rKnee = { 2 },
					root = { 0, 0, 0, 0 },
					waist = { 5, 0, 0 },
					neck = { 6, 0, 0 },
				}),
				k(2.25, {
					rShoulder = { 26, 0, 16 },
					rElbow = { 22, 0, 0 },
					rWrist = { 0, 0, 0 },
					lShoulder = { -4, 0, -4 },
					lElbow = { 8, 0, 0 },
					lHip = { 0, 0, 0 },
					lKnee = { 0 },
					rHip = { 0, 0, 0 },
					rKnee = { 0 },
					root = { 0, 0, 0, 0 },
					waist = { 2, 0, 0 },
					neck = { 2, 0, 0 },
				}),
			},
			recover = 0.4,
		},
	},
	{
		-- A soldier's salute: the body draws up, the hand snaps to the brow, holds, and cuts away.
		id = "salute",
		aliases = { "salute", "salut" },
		motion = {
			smooth = true,
			keys = {
				k(0.16, {
					root = { 0, 0, 0, 0.06 },
					waist = { 5, 0, 0 },
					neck = { 4, 0, 0 },
					rShoulder = { 40, 10, 20 },
					rElbow = { 90, 0, 0 },
					lShoulder = { 0, 0, -2 },
				}),
				k(0.36, {
					root = { 0, 0, 0, 0.08 },
					waist = { 6, 0, 0 },
					neck = { 5, 0, 0 },
					rShoulder = { 112, 30, 42 },
					rElbow = { 130, 0, 0 },
					rWrist = { -12, 0, 0 },
					lShoulder = { 0, 0, -2 },
				}, "back"),
				k(1.4, {
					root = { 0, 0, 0, 0.08 },
					waist = { 6, 0, 0 },
					neck = { 6, 0, 0 },
					rShoulder = { 113, 30, 42 },
					rElbow = { 131, 0, 0 },
					rWrist = { -12, 0, 0 },
					lShoulder = { 0, 0, -2 },
				}),
				k(1.62, {
					root = { 0, 0, 0, 0.03 },
					waist = { 3, 0, 0 },
					neck = { 2, 0, 0 },
					rShoulder = { 72, 12, 24 },
					rElbow = { 40, 0, 0 },
					rWrist = { 0, 0, 0 },
					lShoulder = { 0, 0, -2 },
				}, "snap"),
			},
			recover = 0.35,
		},
	},
	{
		-- Kneeling on one knee, the right forearm on the knee, the head bowed; a slow breath while held.
		id = "kneel",
		aliases = { "kneel", "kleknij" },
		motion = {
			smooth = true,
			keys = {
				k(0.4, {
					root = { 0, 0, 0, -0.45 },
					rHip = { 48, 0, 4 },
					rKnee = { 50 },
					lHip = { -4, 0, -2 },
					lKnee = { 40 },
					waist = { -8, 0, 0 },
					neck = { -6, 0, 0 },
					rShoulder = { 20, 0, 6 },
					rElbow = { 30, 0, 0 },
					lShoulder = { 6, 0, -6 },
				}),
				k(
					0.95,
					merge(KNEEL, {
						rShoulder = { 34, 0, 4 },
						rElbow = { 44, 0, 0 },
						lShoulder = { 8, 0, -6 },
						lElbow = { 10, 0, 0 },
						waist = { -12, 0, 0 },
						neck = { -20, 0, 0 },
					})
				),
				k(
					2.45,
					merge(KNEEL, {
						root = { 0, 0, 0, -1.13 },
						rShoulder = { 35, 0, 4 },
						rElbow = { 46, 0, 0 },
						lShoulder = { 9, 0, -6 },
						lElbow = { 12, 0, 0 },
						waist = { -15, 0, 0 },
						neck = { -24, 0, 0 },
					})
				),
				k(
					3.95,
					merge(KNEEL, {
						rShoulder = { 34, 0, 4 },
						rElbow = { 44, 0, 0 },
						lShoulder = { 8, 0, -6 },
						lElbow = { 10, 0, 0 },
						waist = { -12, 0, 0 },
						neck = { -20, 0, 0 },
					})
				),
			},
			recover = 0.7,
			loop = { from = 0.95, to = 3.95 },
		},
	},
	{
		-- A cheer: a dip into the knees, a hop with both fists up and two pumps.
		id = "cheer",
		clip = 507770677, -- Roblox's R15 "cheer" (default Animate emote)
		aliases = { "cheer", "wiwat" },
		motion = {
			smooth = true,
			keys = keys(
				k(
					0.22,
					merge(
						bend(0.5),
						both({ rShoulder = { 30, 0, 18 }, rElbow = { 100, 0, 0 } }),
						{ waist = { -8, 0, 0 }, neck = { -4, 0, 0 } }
					)
				),
				k(
					0.45,
					merge(
						bend(-0.15),
						both({ rShoulder = { 172, 0, 14 }, rElbow = { 8, 0, 0 } }),
						{ waist = { 10, 0, 0 }, neck = { 16, 0, 0 } }
					),
					"out"
				),
				beat(0.72, 0.26, 4, function(i: number): Pose
					local down = i % 2 == 0
					return merge(
						bend(if down then 0.18 else 0),
						both({
							rShoulder = { if down then 150 else 170, 0, 16 },
							rElbow = { if down then 52 else 10, 0, 0 },
						}),
						{ waist = { if down then 6 else 11, 0, 0 }, neck = { if down then 10 else 15, 0, 0 } }
					)
				end),
				k(
					1.7,
					merge(
						bend(0),
						both({ rShoulder = { 160, 0, 14 }, rElbow = { 24, 0, 0 } }),
						{ waist = { 8, 0, 0 }, neck = { 10, 0, 0 } }
					)
				)
			),
			recover = 0.45,
		},
	},
	{
		-- Deep in thought: the hand at the chin, the head tilting from side to side, a finger tapping the chin.
		id = "ponder",
		aliases = { "ponder", "mysl" },
		motion = {
			smooth = true,
			keys = {
				k(0.5, PONDER),
				k(1.4, merge(PONDER, { rWrist = { 22, 0, 0 }, neck = { -2, -6, -6 }, waist = { -5, 0, -3 } })),
				k(1.7, merge(PONDER, { rWrist = { 4, 0, 0 }, neck = { -2, -6, -6 }, waist = { -5, 0, -3 } })),
				k(2.0, merge(PONDER, { rWrist = { 22, 0, 0 }, neck = { -3, -6, -6 }, waist = { -5, 0, -3 } })),
				k(3.0, merge(PONDER, { neck = { 4, 10, 6 }, waist = { -3, 2, 4 } })),
				k(4.5, PONDER),
			},
			recover = 0.5,
			loop = { from = 0.5, to = 4.5 },
		},
	},
	{
		-- Sitting down on the ground, then resting there and looking around (held until the character moves).
		id = "sit",
		aliases = { "sit", "siad" },
		motion = {
			smooth = true,
			keys = {
				k(
					0.35,
					merge(bend(1.1), {
						waist = { -14, 0, 0 },
						neck = { 4, 0, 0 },
						rShoulder = { 30, 0, 10 },
						lShoulder = { 30, 0, -10 },
					})
				),
				k(0.75, merge(SIT, { root = { 0, 0, 0, -2.1 }, waist = { 6, 0, 0 }, neck = { -2, 0, 0 } })),
				k(0.95, merge(SIT, { neck = { 0, 0, 0 } })),
				k(2.4, merge(SIT, { waist = { 15, 6, 0 }, neck = { 4, 26, 0 } })),
				k(3.9, merge(SIT, { waist = { 13, 0, 0 }, neck = { 10, 0, 0 } })),
				k(5.4, merge(SIT, { waist = { 15, -6, 0 }, neck = { 4, -24, 0 } })),
				k(6.9, merge(SIT, { neck = { 0, 0, 0 } })),
			},
			recover = 0.7,
			loop = { from = 0.95, to = 6.9 },
		},
	},
	{
		-- S152 (season pass 1, free track): both cupped hands to the mouth, breathing on them against the cold, the
		-- shoulders hunched and shivering.
		id = "breath",
		aliases = { "breath", "chuchaj" },
		fx = { art = "puff", glyph = "○", color = "#E8F4FF", from = 0.7, every = 0.55, count = 3, size = 1 },
		motion = {
			smooth = true,
			keys = keys(
				k(
					0.35,
					merge(
						both({ rShoulder = { 55, 30, 0 }, rElbow = { 138, 0, 0 } }),
						{ waist = { -8, 0, 0 }, neck = { -6, 0, 0 }, root = { 0, 0, 0, -0.08 } }
					)
				),
				beat(0.65, 0.18, 8, function(i: number): Pose
					local blow = math.floor(i / 2) % 2 == 0
					local shiver = if i % 2 == 0 then 3 else -3
					return merge(
						both({
							rShoulder = { if blow then 58 else 52, if blow then 26 else 33, 0 },
							rElbow = { if blow then 142 else 134, 0, 0 },
						}),
						{
							waist = { if blow then -12 else -7, 0, shiver },
							neck = { if blow then -10 else -4, 0, -shiver },
							root = { 0, 0, 0, -0.08 },
						}
					)
				end),
				k(
					2.2,
					merge(
						both({ rShoulder = { 50, 30, 0 }, rElbow = { 130, 0, 0 } }),
						{ waist = { -6, 0, 0 }, neck = { -2, 0, 0 }, root = { 0, 0, 0, -0.04 } }
					)
				)
			),
			recover = 0.5,
		},
	},
	{
		-- S152 (season pass 1, premium track): brushing the frost off one shoulder, then off the other, the head
		-- turning to look at each.
		id = "brushfrost",
		aliases = { "brushfrost", "otrzep" },
		fx = { art = "snow", glyph = "✽", color = "#DDEFFF", from = 0.35, every = 0.4, count = 4, size = 0.9 },
		motion = {
			smooth = true,
			keys = keys(
				k(0.25, {
					rShoulder = { 62, 44, 0 },
					rElbow = { 112, 0, 0 },
					waist = { 0, -10, 2 },
					neck = { -8, -26, 4 },
					lShoulder = { 4, 0, -4 },
				}),
				beat(0.45, 0.2, 4, function(i: number): Pose
					local sweep = i % 2 == 0
					return {
						rShoulder = { if sweep then 46 else 64, if sweep then 54 else 42, 0 },
						rElbow = { if sweep then 94 else 114, 0, 0 },
						waist = { 0, -12, 2 },
						neck = { -8, -28, 4 },
						lShoulder = { 4, 0, -4 },
					}
				end),
				k(1.4, {
					lShoulder = { 62, -44, 0 },
					lElbow = { 112, 0, 0 },
					waist = { 0, 10, -2 },
					neck = { -8, 26, -4 },
					rShoulder = { 4, 0, 4 },
					rElbow = { 10, 0, 0 },
				}),
				beat(1.6, 0.2, 4, function(i: number): Pose
					local sweep = i % 2 == 0
					return {
						lShoulder = { if sweep then 46 else 64, if sweep then -54 else -42, 0 },
						lElbow = { if sweep then 94 else 114, 0, 0 },
						waist = { 0, 12, -2 },
						neck = { -8, 28, -4 },
						rShoulder = { 4, 0, 4 },
						rElbow = { 10, 0, 0 },
					}
				end),
				k(2.5, {
					lShoulder = { 10, 0, -4 },
					lElbow = { 20, 0, 0 },
					waist = { 2, 0, 0 },
					neck = { 4, 0, 0 },
					rShoulder = { 4, 0, 4 },
					rElbow = { 10, 0, 0 },
				})
			),
			recover = 0.4,
		},
	},
	-- powroty/przepustka 2026-12-15 (season pass 2 "Wolf Night", free track): a wolf's howl at the moon: a crouch, then
	-- the chest and the head thrown back, the hands cupped at the mouth, held, the voice fading.
	{
		id = "howl",
		aliases = { "howl", "wyj" },
		fx = { art = "moon", glyph = "◐", color = "#E8E8FF", from = 0.6, every = 0.6, count = 3, size = 1.1 },
		motion = {
			smooth = true,
			keys = keys(
				k(
					0.3,
					merge(
						bend(0.35),
						both({ rShoulder = { 20, 10, 0 }, rElbow = { 40, 0, 0 } }),
						{ waist = { -14, 0, 0 }, neck = { -10, 0, 0 } }
					)
				),
				k(
					0.7,
					merge(
						both({ rShoulder = { 70, 24, 0 }, rElbow = { 120, 0, 0 } }),
						{ waist = { 16, 0, 0 }, neck = { 38, 0, 0 }, root = { 0, 0, 0, 0.05 } }
					)
				),
				beat(1, 0.4, 4, function(i: number): Pose
					local swell = i % 2 == 0
					return merge(
						both({ rShoulder = { if swell then 74 else 68, 24, 0 }, rElbow = { 124, 0, 0 } }),
						{ waist = { if swell then 18 else 14, 0, 0 }, neck = { if swell then 42 else 36, 0, 0 } }
					)
				end),
				k(
					2.8,
					merge(
						both({ rShoulder = { 10, 6, 0 }, rElbow = { 16, 0, 0 } }),
						{ waist = { 2, 0, 0 }, neck = { 4, 0, 0 } }
					)
				)
			),
			recover = 0.5,
		},
	},
	{
		-- powroty/przepustka 2026-12-15 (season pass 2, premium track): the wolf's bow: the right hand on the chest, a
		-- deep bow with the head low, a slow rise looking up.
		id = "wolfbow",
		aliases = { "wolfbow", "poklonwilka" },
		fx = { art = "wolf", glyph = "▲", color = "#D8D4F0", from = 0.5, every = 0.8, count = 1, size = 1.2 },
		motion = {
			smooth = true,
			keys = keys(
				k(0.3, { rShoulder = { 40, 40, 0 }, rElbow = { 110, 0, 0 }, lShoulder = { 6, 0, -12 } }),
				k(0.9, {
					rShoulder = { 46, 44, 0 },
					rElbow = { 116, 0, 0 },
					lShoulder = { -10, 0, -20 },
					waist = { -44, 0, 0 },
					neck = { -24, 0, 0 },
					rHip = { 10, 0, 2 },
					lHip = { -6, 0, -2 },
				}),
				k(1.6, {
					rShoulder = { 46, 44, 0 },
					rElbow = { 116, 0, 0 },
					lShoulder = { -10, 0, -20 },
					waist = { -46, 0, 0 },
					neck = { -26, 0, 0 },
					rHip = { 10, 0, 2 },
					lHip = { -6, 0, -2 },
				}),
				k(2.4, { rShoulder = { 20, 20, 0 }, rElbow = { 50, 0, 0 }, waist = { 0, 0, 0 }, neck = { 12, 0, 0 } })
			),
			recover = 0.5,
		},
	},
	-- 2026-12-12 (owner: better emotes): new gestures ----------------------------------------------------------------
	{
		-- A belly laugh: hands on the belly, the body rocking back and forth, the head thrown back.
		id = "laugh",
		clip = 507770818, -- Roblox's R15 "laugh" (default Animate emote)
		aliases = { "laugh", "smiech" },
		fx = { art = "laugh", glyph = "●", color = "#FFFFFF", from = 0.3, every = 0.6, count = 3 },
		motion = {
			smooth = true,
			keys = keys(
				k(
					0.25,
					merge(
						both({ rShoulder = { 30, 34, 0 }, rElbow = { 80, 0, 0 } }),
						{ waist = { 10, 0, 0 }, neck = { 14, 0, 0 } }
					)
				),
				beat(0.45, 0.2, 9, function(i: number): Pose
					local back = i % 2 == 0
					local fold = i >= 6
					return merge(
						both({ rShoulder = { 30, 34, 0 }, rElbow = { if back then 76 else 86, 0, 0 } }),
						bend(if back then 0.05 else 0.2),
						{
							waist = { if fold then (if back then -18 else -26) else (if back then 14 else 4), 0, 0 },
							neck = { if fold then -4 else (if back then 22 else 8), 0, if back then 4 else -4 },
						}
					)
				end),
				k(
					2.5,
					merge(
						both({ rShoulder = { 20, 20, 0 }, rElbow = { 50, 0, 0 } }),
						bend(0),
						{ waist = { 2, 0, 0 }, neck = { 4, 0, 0 } }
					)
				)
			),
			recover = 0.45,
		},
	},
	{
		-- Applause: the hands meet in front of the chest in a quick rhythm, the head nodding along.
		id = "clap",
		aliases = { "clap", "brawo" },
		fx = { art = "clap", glyph = "✽", color = "#FFFFFF", from = 0.45, every = 0.6, count = 3, size = 1 },
		motion = {
			smooth = true,
			keys = keys(
				k(
					0.25,
					merge(
						both({ rShoulder = { 58, 20, 0 }, rElbow = { 80, 0, 0 } }),
						{ waist = { 2, 0, 0 }, neck = { 4, 0, 0 } }
					)
				),
				beat(0.4, 0.15, 12, function(i: number): Pose
					local shut = i % 2 == 1
					return merge(
						both({
							rShoulder = { if shut then 60 else 58, if shut then 42 else 20, 0 },
							rElbow = { if shut then 68 else 82, 0, 0 },
						}),
						{ waist = { if shut then 1 else 3, 0, 0 }, neck = { if shut then 2 else 6, 0, 0 } }
					)
				end, function(i: number): Ease?
					return if i % 2 == 1 then "in" else nil
				end),
				k(
					2.3,
					merge(
						both({ rShoulder = { 30, 20, 0 }, rElbow = { 60, 0, 0 } }),
						{ waist = { 2, 0, 0 }, neck = { 2, 0, 0 } }
					)
				)
			),
			recover = 0.4,
		},
	},
	{
		-- A shrug: the palms out at the sides, the head tilted, "who knows?".
		id = "shrug",
		aliases = { "shrug", "niewiem" },
		motion = {
			smooth = true,
			keys = {
				k(0.2, merge(both({ rShoulder = { 14, 0, 18 }, rElbow = { 50, 0, 0 } }), { neck = { 0, 0, 0 } })),
				k(
					0.45,
					merge(
						both({ rShoulder = { 26, -20, 36 }, rElbow = { 88, 0, 0 }, rWrist = { -24, 0, 0 } }),
						{ root = { 0, 0, 0, 0.1 }, waist = { 4, 0, -2 }, neck = { 4, 0, 14 } }
					),
					"back"
				),
				k(
					1.2,
					merge(
						both({ rShoulder = { 28, -22, 38 }, rElbow = { 90, 0, 0 }, rWrist = { -26, 0, 0 } }),
						{ root = { 0, 0, 0, 0.1 }, waist = { 4, 0, -3 }, neck = { 5, 4, 16 } }
					)
				),
				k(
					1.5,
					merge(
						both({ rShoulder = { 8, 0, 10 }, rElbow = { 20, 0, 0 }, rWrist = { 0, 0, 0 } }),
						{ root = { 0, 0, 0, 0 }, waist = { 0, 0, 0 }, neck = { 0, 0, 4 } }
					)
				),
			},
			recover = 0.4,
		},
	},
	{
		-- Yes: a few firm nods, the body leaning in.
		id = "nod",
		aliases = { "nod", "tak" },
		motion = {
			smooth = true,
			keys = keys(
				beat(0.2, 0.24, 6, function(i: number): Pose
					local down = i % 2 == 0
					return { neck = { if down then -20 else 6, 0, 0 }, waist = { if down then -6 else -2, 0, 0 } }
				end),
				k(1.6, { neck = { 0, 0, 0 }, waist = { -1, 0, 0 } })
			),
			recover = 0.3,
		},
	},
	{
		-- No: the head shakes, a hand waves the idea away.
		id = "headshake",
		aliases = { "headshake", "nie" },
		motion = {
			smooth = true,
			keys = keys(
				k(0.2, { neck = { -4, 0, 0 }, rShoulder = { 50, 30, 0 }, rElbow = { 100, 0, 0 } }),
				beat(0.4, 0.2, 6, function(i: number): Pose
					local left = i % 2 == 0
					return {
						neck = { -4, if left then 28 else -28, 0 },
						waist = { 0, if left then 5 else -5, 0 },
						rShoulder = { 56, if left then 44 else 16, 0 },
						rElbow = { 104, 0, 0 },
						rWrist = { 0, 0, 0 },
					}
				end),
				k(1.75, { neck = { 0, 0, 0 }, waist = { 0, 0, 0 }, rShoulder = { 20, 10, 6 }, rElbow = { 40, 0, 0 } })
			),
			recover = 0.35,
		},
	},
	{
		-- A facepalm: the hand comes up to the face, the head drops into it and slowly shakes.
		id = "facepalm",
		aliases = { "facepalm", "zalamka" },
		motion = {
			smooth = true,
			keys = {
				k(0.3, { rShoulder = { 60, 30, 0 }, rElbow = { 120, 0, 0 }, neck = { 6, 0, 0 }, waist = { 4, 0, 0 } }),
				k(0.55, {
					rShoulder = { 70, 35, 0 },
					rElbow = { 150, 0, 0 },
					rWrist = { 10, 0, 0 },
					neck = { -22, 0, 0 },
					waist = { -12, 0, 0 },
					lShoulder = { 10, 0, -6 },
				}, "snap"),
				k(1.1, {
					rShoulder = { 70, 35, 0 },
					rElbow = { 150, 0, 0 },
					rWrist = { 10, 0, 0 },
					neck = { -22, 10, 0 },
					waist = { -12, 2, 0 },
					lShoulder = { 10, 0, -6 },
				}),
				k(1.6, {
					rShoulder = { 70, 35, 0 },
					rElbow = { 150, 0, 0 },
					rWrist = { 10, 0, 0 },
					neck = { -22, -10, 0 },
					waist = { -12, -2, 0 },
					lShoulder = { 10, 0, -6 },
				}),
				k(2.1, {
					rShoulder = { 70, 35, 0 },
					rElbow = { 150, 0, 0 },
					rWrist = { 10, 0, 0 },
					neck = { -20, 0, 0 },
					waist = { -10, 0, 0 },
					lShoulder = { 10, 0, -6 },
				}),
				k(2.45, {
					rShoulder = { 30, 10, 8 },
					rElbow = { 50, 0, 0 },
					rWrist = { 0, 0, 0 },
					neck = { -4, 0, 0 },
					waist = { -2, 0, 0 },
					lShoulder = { 2, 0, -2 },
				}),
			},
			recover = 0.45,
		},
	},
	{
		-- Showing off: a double biceps flex, then a turn to show the other side.
		id = "flex",
		aliases = { "flex", "sila" },
		fx = { art = "flex", glyph = "▲", color = "#FFFFFF", from = 0.5, every = 0.9, count = 2 },
		motion = {
			smooth = true,
			keys = {
				k(
					0.25,
					merge(
						both({ rShoulder = { 50, -40, 30 }, rElbow = { 90, 0, 0 } }),
						bend(0.25),
						{ waist = { -6, 0, 0 }, neck = { -4, 0, 0 } }
					)
				),
				k(0.5, merge(both(FLEX_R), bend(0.1), { waist = { 8, 0, 0 }, neck = { 8, 0, 0 } }), "back"),
				k(
					1.0,
					merge(
						both(merge(FLEX_R, { rElbow = { 125, 0, 0 } })),
						bend(0.15),
						{ waist = { 10, 0, 0 }, neck = { 10, 0, 0 } }
					)
				),
				k(
					1.4,
					merge(
						FLEX_R,
						{ lShoulder = { 40, 50, 0 }, lElbow = { 110, 0, 0 } },
						bend(0.2),
						{ waist = { 4, -24, 0 }, neck = { 4, 20, 0 }, root = { 0, -10, 0, -0.1 } }
					)
				),
				k(
					2.0,
					merge(
						FLEX_R,
						{ rElbow = { 128, 0, 0 }, lShoulder = { 42, 50, 0 }, lElbow = { 112, 0, 0 } },
						bend(0.2),
						{ waist = { 5, -26, 0 }, neck = { 6, 22, 0 }, root = { 0, -10, 0, -0.1 } }
					)
				),
				k(
					2.3,
					merge(
						both({ rShoulder = { 20, 0, 14 }, rElbow = { 40, 0, 0 }, rWrist = { 0, 0, 0 } }),
						bend(0),
						{ waist = { 2, 0, 0 }, neck = { 2, 0, 0 }, root = { 0, 0, 0, 0 } }
					)
				),
			},
			recover = 0.4,
		},
	},
	{
		-- A big yawn and a stretch: the arms up, a lean to each side, the head back.
		id = "stretch",
		aliases = { "stretch", "przeciagnij" },
		motion = {
			smooth = true,
			keys = {
				k(
					0.4,
					merge(
						both({ rShoulder = { 120, 20, 10 }, rElbow = { 90, 0, 0 } }),
						{ waist = { 6, 0, 0 }, neck = { 10, 0, 0 } }
					)
				),
				k(
					0.9,
					merge(
						both({ rShoulder = { 172, 14, 6 }, rElbow = { 20, 0, 0 }, rWrist = { -20, 0, 0 } }),
						{ root = { 0, 0, 0, 0.14 }, waist = { 14, 0, 0 }, neck = { 24, 0, 0 } }
					)
				),
				k(
					1.6,
					merge(
						both({ rShoulder = { 172, 14, 6 }, rElbow = { 16, 0, 0 }, rWrist = { -20, 0, 0 } }),
						{ root = { 0, 0, 0, 0.1 }, waist = { 10, 0, 16 }, neck = { 18, 0, 8 } }
					)
				),
				k(
					2.3,
					merge(
						both({ rShoulder = { 172, 14, 6 }, rElbow = { 16, 0, 0 }, rWrist = { -20, 0, 0 } }),
						{ root = { 0, 0, 0, 0.1 }, waist = { 10, 0, -16 }, neck = { 18, 0, -8 } }
					)
				),
				k(
					2.8,
					merge(
						both({ rShoulder = { 100, 0, 30 }, rElbow = { 40, 0, 0 }, rWrist = { 0, 0, 0 } }),
						{ root = { 0, 0, 0, 0 }, waist = { 2, 0, 0 }, neck = { 0, 0, 0 } }
					)
				),
			},
			recover = 0.5,
		},
	},
	{
		-- Looking into the distance: a hand shading the eyes, the body turning slowly to one side and the other.
		id = "lookout",
		aliases = { "lookout", "rozgladaj" },
		motion = {
			smooth = true,
			keys = {
				k(0.35, {
					rShoulder = { 120, 30, 30 },
					rElbow = { 120, 0, 0 },
					rWrist = { -20, 0, 0 },
					neck = { 6, 0, 0 },
					waist = { 2, 0, 0 },
					lShoulder = { 6, 0, -6 },
				}),
				k(1.3, {
					rShoulder = { 120, 30, 30 },
					rElbow = { 120, 0, 0 },
					rWrist = { -20, 0, 0 },
					neck = { 6, 22, 0 },
					waist = { 2, 16, 0 },
					lShoulder = { 6, 0, -6 },
				}),
				k(1.8, {
					rShoulder = { 120, 30, 30 },
					rElbow = { 120, 0, 0 },
					rWrist = { -20, 0, 0 },
					neck = { 6, 22, 0 },
					waist = { 2, 16, 0 },
					lShoulder = { 6, 0, -6 },
				}),
				k(2.9, {
					rShoulder = { 120, 30, 30 },
					rElbow = { 120, 0, 0 },
					rWrist = { -20, 0, 0 },
					neck = { 6, -22, 0 },
					waist = { 2, -16, 0 },
					lShoulder = { 6, 0, -6 },
				}),
				k(3.4, {
					rShoulder = { 120, 30, 30 },
					rElbow = { 120, 0, 0 },
					rWrist = { -20, 0, 0 },
					neck = { 6, -22, 0 },
					waist = { 2, -16, 0 },
					lShoulder = { 6, 0, -6 },
				}),
				k(4.0, {
					rShoulder = { 120, 30, 30 },
					rElbow = { 120, 0, 0 },
					rWrist = { -20, 0, 0 },
					neck = { 4, 0, 0 },
					waist = { 2, 0, 0 },
					lShoulder = { 6, 0, -6 },
				}),
			},
			recover = 0.45,
		},
	},
	{
		-- Come here: the palm up, the fingers curling twice, the head tipping.
		id = "beckon",
		aliases = { "beckon", "chodz" },
		motion = {
			smooth = true,
			keys = keys(
				k(0.25, { rShoulder = { 50, 0, 10 }, rElbow = { 50, 0, 0 }, waist = { 0, -6, 0 }, neck = { 0, -4, 4 } }),
				beat(0.45, 0.24, 6, function(i: number): Pose
					local curl = i % 2 == 1
					return {
						rShoulder = { 54, 4, 10 },
						rElbow = { if curl then 112 else 50, 0, 0 },
						rWrist = { if curl then 30 else -10, 0, 0 },
						waist = { 0, -6, 0 },
						neck = { if curl then 6 else 0, -4, if curl then 8 else 4 },
					}
				end),
				k(1.8, {
					rShoulder = { 24, 0, 6 },
					rElbow = { 30, 0, 0 },
					rWrist = { 0, 0, 0 },
					waist = { 0, 0, 0 },
					neck = { 0, 0, 0 },
				})
			),
			recover = 0.35,
		},
	},
	{
		-- A heart: both hands to the chest, a little sway, hearts float up.
		id = "heart",
		aliases = { "heart", "serce" },
		fx = { art = "heart", glyph = "●", color = "#FF5C7A", from = 0.4, every = 0.45, count = 4, size = 1.1 },
		motion = {
			smooth = true,
			keys = {
				k(
					0.3,
					merge(
						both({ rShoulder = { 46, 44, 0 }, rElbow = { 120, 0, 0 } }),
						{ waist = { 2, 0, 0 }, neck = { 4, 0, 0 } }
					)
				),
				k(
					0.9,
					merge(
						both({ rShoulder = { 48, 46, 0 }, rElbow = { 124, 0, 0 } }),
						{ waist = { 3, 0, 5 }, neck = { 6, 0, 12 }, root = { 0, 0, 0, 0.04 } }
					)
				),
				k(
					1.5,
					merge(
						both({ rShoulder = { 48, 46, 0 }, rElbow = { 124, 0, 0 } }),
						{ waist = { 3, 0, -5 }, neck = { 6, 0, -12 }, root = { 0, 0, 0, 0 } }
					)
				),
				k(
					2.1,
					merge(
						both({ rShoulder = { 48, 46, 0 }, rElbow = { 124, 0, 0 } }),
						{ waist = { 3, 0, 4 }, neck = { 6, 0, 10 }, root = { 0, 0, 0, 0.04 } }
					)
				),
				k(
					2.45,
					merge(
						both({ rShoulder = { 20, 20, 6 }, rElbow = { 50, 0, 0 } }),
						{ waist = { 1, 0, 0 }, neck = { 2, 0, 0 }, root = { 0, 0, 0, 0 } }
					)
				),
			},
			recover = 0.45,
		},
	},
	{
		-- Sad: the head hangs, a hand wipes the eye, the shoulders drop.
		id = "sad",
		aliases = { "sad", "smutek" },
		fx = { art = "tear", glyph = "●", color = "#8FCBFF", from = 0.8, every = 0.7, count = 3, size = 0.8 },
		motion = {
			smooth = true,
			keys = {
				k(0.5, {
					neck = { -24, 0, 6 },
					waist = { -12, 0, 0 },
					root = { 0, 0, 0, -0.08 },
					rShoulder = { 4, 10, 2 },
					lShoulder = { 4, -10, -2 },
				}),
				k(1.0, {
					neck = { -20, 0, 6 },
					waist = { -12, 0, 0 },
					root = { 0, 0, 0, -0.08 },
					rShoulder = { 74, 34, 0 },
					rElbow = { 150, 0, 0 },
					rWrist = { 14, 0, 0 },
					lShoulder = { 4, -10, -2 },
				}),
				k(1.35, {
					neck = { -20, 6, 6 },
					waist = { -12, 0, 0 },
					root = { 0, 0, 0, -0.08 },
					rShoulder = { 78, 30, 0 },
					rElbow = { 148, 0, 0 },
					rWrist = { 0, 0, 0 },
					lShoulder = { 4, -10, -2 },
				}),
				k(1.7, {
					neck = { -20, 0, 6 },
					waist = { -12, 0, 0 },
					root = { 0, 0, 0, -0.08 },
					rShoulder = { 74, 34, 0 },
					rElbow = { 150, 0, 0 },
					rWrist = { 14, 0, 0 },
					lShoulder = { 4, -10, -2 },
				}),
				k(2.3, {
					neck = { -26, 0, 4 },
					waist = { -14, 0, 0 },
					root = { 0, 0, 0, -0.1 },
					rShoulder = { 6, 10, 2 },
					rElbow = { 10, 0, 0 },
					rWrist = { 0, 0, 0 },
					lShoulder = { 4, -10, -2 },
				}),
				k(2.9, {
					neck = { -24, 0, 4 },
					waist = { -13, 0, 0 },
					root = { 0, 0, 0, -0.1 },
					rShoulder = { 4, 10, 2 },
					rElbow = { 8, 0, 0 },
					rWrist = { 0, 0, 0 },
					lShoulder = { 4, -10, -2 },
				}),
			},
			recover = 0.6,
		},
	},
	{
		-- A jump for joy: two hops with the arms flung up.
		id = "joy",
		aliases = { "joy", "radosc" },
		fx = { art = "sparkle", glyph = "✽", color = "#FFE38A", from = 0.4, every = 0.5, count = 3 },
		motion = {
			smooth = true,
			keys = {
				k(
					0.22,
					merge(
						bend(0.7),
						both({ rShoulder = { -20, 0, 14 }, rElbow = { 30, 0, 0 } }),
						{ waist = { -14, 0, 0 }, neck = { -6, 0, 0 } }
					)
				),
				k(
					0.45,
					merge(
						{
							root = { 4, 0, 0, 1.1 },
							rHip = { 30, 0, 6 },
							lHip = { 10, 0, -6 },
							rKnee = { 60 },
							lKnee = { 30 },
						},
						both({ rShoulder = { 168, 0, 30 }, rElbow = { 10, 0, 0 } }),
						{ waist = { 12, 0, 0 }, neck = { 18, 0, 0 } }
					),
					"out"
				),
				k(
					0.7,
					merge(
						bend(0.55),
						both({ rShoulder = { 110, 0, 40 }, rElbow = { 30, 0, 0 } }),
						{ waist = { -6, 0, 0 }, neck = { 4, 0, 0 } }
					),
					"in"
				),
				k(
					0.95,
					merge(
						{
							root = { 4, 0, 0, 0.9 },
							rHip = { 10, 0, 6 },
							lHip = { 30, 0, -6 },
							rKnee = { 30 },
							lKnee = { 60 },
						},
						both({ rShoulder = { 168, 0, 30 }, rElbow = { 10, 0, 0 } }),
						{ waist = { 12, 0, 0 }, neck = { 18, 0, 0 } }
					),
					"out"
				),
				k(
					1.2,
					merge(
						bend(0.45),
						both({ rShoulder = { 120, 0, 36 }, rElbow = { 26, 0, 0 } }),
						{ waist = { -4, 0, 0 }, neck = { 6, 0, 0 } }
					),
					"in"
				),
				k(
					1.55,
					merge(
						bend(0),
						both({ rShoulder = { 60, 0, 30 }, rElbow = { 30, 0, 0 } }),
						{ waist = { 4, 0, 0 }, neck = { 6, 0, 0 } }
					)
				),
			},
			recover = 0.4,
		},
	},
	{
		-- A nap: sitting down, the arms folded, the head nodding off and jerking awake (held until the character moves).
		id = "nap",
		aliases = { "nap", "drzemka" },
		fx = { art = "sleep", glyph = "◐", color = "#CFE0FF", from = 1.6, every = 1.1 },
		motion = {
			smooth = true,
			keys = {
				k(0.35, merge(bend(1.1), { waist = { -14, 0, 0 }, neck = { 4, 0, 0 } })),
				k(
					0.8,
					merge(
						SIT,
						both({ rShoulder = { 40, 50, 0 }, rElbow = { 110, 0, 0 } }),
						{ root = { 0, 0, 0, -2.1 }, waist = { 4, 0, 0 }, neck = { 0, 0, 0 } }
					)
				),
				k(
					1.4,
					merge(
						SIT,
						both({ rShoulder = { 40, 50, 0 }, rElbow = { 110, 0, 0 } }),
						{ waist = { 6, 0, 0 }, neck = { -10, 0, 6 } }
					)
				),
				k(
					3.2,
					merge(
						SIT,
						both({ rShoulder = { 40, 50, 0 }, rElbow = { 110, 0, 0 } }),
						{ waist = { 2, 0, 0 }, neck = { -32, 0, 10 } }
					)
				),
				k(
					3.45,
					merge(
						SIT,
						both({ rShoulder = { 40, 50, 0 }, rElbow = { 110, 0, 0 } }),
						{ waist = { 8, 0, 0 }, neck = { 4, 0, 0 } }
					),
					"snap"
				),
				k(
					5.0,
					merge(
						SIT,
						both({ rShoulder = { 40, 50, 0 }, rElbow = { 110, 0, 0 } }),
						{ waist = { 6, 0, 0 }, neck = { -10, 0, 6 } }
					)
				),
			},
			recover = 0.8,
			loop = { from = 1.4, to = 5.0 },
		},
	},
	{
		-- Meditation: sitting cross-legged, the hands on the knees, a slow deep breath (held until the character moves).
		id = "meditate",
		aliases = { "meditate", "medytuj" },
		fx = { art = "moon", glyph = "◐", color = "#B8E0FF", from = 1.5, every = 1.4, size = 0.9 },
		motion = {
			smooth = true,
			keys = {
				k(0.45, merge(bend(1.2), { waist = { -12, 0, 0 } })),
				k(
					1.0,
					merge(CROSSED, {
						rShoulder = { 26, 0, 12 },
						rElbow = { 34, 0, 0 },
						lShoulder = { 26, 0, -12 },
						lElbow = { 34, 0, 0 },
						waist = { 2, 0, 0 },
						neck = { -6, 0, 0 },
					})
				),
				k(
					2.5,
					merge(CROSSED, {
						rShoulder = { 28, 0, 14 },
						rElbow = { 32, 0, 0 },
						lShoulder = { 28, 0, -14 },
						lElbow = { 32, 0, 0 },
						waist = { 6, 0, 0 },
						neck = { -2, 0, 0 },
					})
				),
				k(
					4.0,
					merge(CROSSED, {
						rShoulder = { 26, 0, 12 },
						rElbow = { 34, 0, 0 },
						lShoulder = { 26, 0, -12 },
						lElbow = { 34, 0, 0 },
						waist = { 2, 0, 0 },
						neck = { -6, 0, 0 },
					})
				),
			},
			recover = 0.8,
			loop = { from = 1.0, to = 4.0 },
		},
	},
	{
		-- A tavern jig: hands on the hips, hopping from foot to foot, kicking the heels (held until the character moves).
		id = "jig",
		aliases = { "jig", "hopsa" },
		fx = { art = "note", glyph = "♪", color = "#FFE38A", from = 0.5, every = 0.6 },
		motion = {
			smooth = true,
			keys = keys(
				k(0.3, merge(both(HIPS_R), bend(0.3), { waist = { 2, 0, 0 }, neck = { 4, 0, 0 } })),
				beat(0.6, 0.3, 9, function(i: number): Pose
					local phase = i % 4
					local up = phase == 1 or phase == 3
					local kick = phase == 1
					local legs: Pose = if not up
						then bend(0.3)
						else {
							root = { 0, 0, 0, 0.18 },
							rHip = { if kick then 50 else 4, 0, 4 },
							lHip = { if kick then 4 else 50, 0, -4 },
							rKnee = { if kick then 70 else 6 },
							lKnee = { if kick then 6 else 70 },
						}
					return merge(both(HIPS_R), legs, {
						waist = {
							2,
							if kick then 10 else (if up then -10 else 0),
							if kick then -4 else (if up then 4 else 0),
						},
						neck = { 6, if kick then -8 else (if up then 8 else 0), 0 },
					})
				end)
			),
			recover = 0.5,
			loop = { from = 0.6, to = 0.6 + 8 * 0.3 },
		},
	},
	{
		-- A dance: Roblox's R15 "dance" (default Animate); the procedural fallback sways and swings the arms.
		id = "dance",
		clip = 507771019,
		aliases = { "dance", "tancz" },
		motion = {
			smooth = true,
			keys = keys(
				k(0.3, merge(bend(0.2), both({ rShoulder = { 40, 0, 20 }, rElbow = { 90, 0, 0 } }))),
				beat(0.6, 0.35, 5, function(i: number): Pose
					local right = i % 2 == 0
					return merge(bend(if i % 2 == 0 then 0.35 else 0.1), {
						rShoulder = { if right then 110 else 40, 0, if right then 40 else 20 },
						rElbow = { if right then 40 else 95, 0, 0 },
						lShoulder = { if right then 40 else 110, 0, if right then -20 else -40 },
						lElbow = { if right then 95 else 40, 0, 0 },
						waist = { 2, if right then -14 else 14, if right then -6 else 6 },
						neck = { 4, if right then 10 else -10, if right then 6 else -6 },
						root = { 0, 0, if right then -3 else 3, if i % 2 == 0 then -0.2 else -0.05 },
					})
				end)
			),
			recover = 0.5,
			loop = { from = 0.6, to = 0.6 + 4 * 0.35 },
		},
	},
	{
		-- A second dance: Roblox's R15 "dance2"; the fallback pumps both fists overhead in time.
		id = "dance2",
		clip = 507776043,
		aliases = { "groove", "bujaj" },
		motion = {
			smooth = true,
			keys = keys(
				k(0.3, merge(bend(0.25), both({ rShoulder = { 120, 0, 20 }, rElbow = { 60, 0, 0 } }))),
				beat(0.6, 0.3, 5, function(i: number): Pose
					local up = i % 2 == 1
					return merge(
						bend(if up then 0.05 else 0.4),
						both({
							rShoulder = { if up then 170 else 120, 0, if up then 12 else 26 },
							rElbow = { if up then 10 else 70, 0, 0 },
						}),
						{ waist = { if up then 8 else -4, 0, 0 }, neck = { if up then 12 else -6, 0, 0 } }
					)
				end)
			),
			recover = 0.5,
			loop = { from = 0.6, to = 0.6 + 4 * 0.3 },
		},
	},
	{
		-- A third dance: Roblox's R15 "dance3"; the fallback steps side to side with rolling arms.
		id = "dance3",
		clip = 507777268,
		aliases = { "sway", "kolysz" },
		motion = {
			smooth = true,
			keys = keys(
				k(0.3, merge(bend(0.2), both({ rShoulder = { 70, 20, 0 }, rElbow = { 100, 0, 0 } }))),
				beat(0.6, 0.4, 5, function(i: number): Pose
					local side = if i % 2 == 0 then 1 else -1
					return merge(
						{
							root = { 0, 6 * side, -4 * side, -0.15 },
							rHip = { 20, 0, if side > 0 then 12 else 0 },
							lHip = { 20, 0, if side > 0 then 0 else -12 },
							rKnee = { if side > 0 then 20 else 40 },
							lKnee = { if side > 0 then 40 else 20 },
						},
						both({ rShoulder = { 70, 20, 0 }, rElbow = { 100, 0, 0 } }),
						{
							rShoulder = { if side > 0 then 90 else 60, 30, 0 },
							lShoulder = { if side > 0 then 60 else 90, -30, 0 },
							waist = { 0, -10 * side, 6 * side },
							neck = { 4, 6 * side, -8 * side },
						}
					)
				end)
			),
			recover = 0.5,
			loop = { from = 0.6, to = 0.6 + 4 * 0.4 },
		},
	},
}

local byId: { [string]: Emote } = {}
local byAlias: { [string]: Emote } = {}
for _, emote in list do
	assert(byId[emote.id] == nil, `Emotes: duplicate id {emote.id}`)
	byId[emote.id] = emote
	for _, alias in emote.aliases do
		assert(byAlias[alias] == nil, `Emotes: duplicate alias {alias}`)
		byAlias[alias] = emote
	end
end

return table.freeze({
	list = list,
	get = function(id: string): Emote?
		return byId[id]
	end,
	-- Case-insensitive.
	byAlias = function(alias: string): Emote?
		return byAlias[string.lower(alias)]
	end,
	COOLDOWN = 3, -- seconds between two emotes of one player (server)
	MAX_SECONDS = 30, -- a looping emote ends by itself after this long
})
