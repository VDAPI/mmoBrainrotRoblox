--!strict
-- Owner 2026-12-11 (pets remade in Blender, tools/pets): the skinned pets (one textured mesh on an armature per pet,
-- ReplicatedStorage.Assets.Pets.<model>) and how Logic/PetMotion moves their bones:
--   * `quad` (fox, snow fox, hound, cat): Logic/QuadMotion in the `style` of Data/QuadStyles on the role `map` (the
--     wolf's joints), a sit after `sitAfter` seconds standing (QuadPose controls `sit`, its feet planted);
--   * `owl` and `dragon`: they fly beside the owner: wings opened from their modelled pose and beating, legs tucked;
--   * `frog`: sits, hops along the ground while it travels, its throat pulsing;
--   * `wisp`: floats, its flames flicker, its arms wave, its crystals (Mote bones) orbit it;
--   * `wraith`: a hooded cloak that floats, its tatters wave and stream, its crystals (Mote bones) orbit it.
-- Every pet blinks: its Lid bones turn by `blink` radians about their side axis (`lids`, model axes at rest, the lid
-- bone's head to tail in the rig dump tools/anim/rigs/<model>.json; tests/petrigs.spec checks them).
-- Model axes are the pet root's (Roblox: +X right, +Y up, front -Z). Bone names are tools/pets' skeletons.

local QuadRigs = require("./QuadRigs")

export type Lids = { L: { number }, R: { number } }
-- A chain of bones (from its top joint down) that never sinks into the ground: when one of its joints after the first
-- or the last bone's `tip` (model frame, from its joint at rest: the bone's tail in the rig dump, tests/petrigs.spec
-- checks it) would go below `floor` studs, the chain turns about its first joint, the least turn that lifts it there.
export type Grounded = { chain: { string }, tip: { number }, floor: number }
-- A puff of breath now and then (postac.pet_smok v2: smoke from the dragon's nostrils): one emitter that only bursts
-- (Util/CosmeticLook.buildPet makes it, client/Vfx/PetBreath puts it at the bone and fires it; a preview draws squares).
export type Breath = {
	bone: string,
	at: { number }, -- from the bone's joint at rest (model frame, scale 1)
	toward: { number }, -- which way it blows (model frame)
	every: number, -- seconds between puffs
	count: number, -- particles of a puff
	low: number, -- of a puff on a phone, at low quality and in a preview
	far: number, -- studs from the camera beyond which it is not drawn
	texture: string, -- Data/VfxTextures
	color: string,
	size: { number }, -- studs, at birth and at the end
	life: { number },
	speed: { number },
	rise: number,
	alpha: number,
}
export type Rig = {
	kind: string, -- "quad" | "owl" | "dragon" | "frog" | "wisp" | "wraith"
	-- D1 (2026-12-22): how many times the imported model's size the pet stands in the game (Util/CosmeticLook builds it
	-- so, attribute PetScale). Every length of this table (`ground`, MOTION.wispBob) is the model's own, at scale 1.
	scale: number,
	-- A pet modelled at its game size: how many times a small pet's length it is, so it keeps a small pet's gap to its
	-- owner and its target (Logic/PetWander.room, attribute PetRoom); `scale` without it.
	room: number?,
	style: string?, -- quad: Data/QuadStyles
	map: QuadRigs.Rig?, -- quad: the bone roles
	sit: { [string]: number }?, -- quad: QuadPose controls of the sit (added with the sit's weight)
	sitAfter: number?, -- quad: seconds standing before it sits
	-- quad with hanging ears (postac.pet_ogar 2026-12-26): how far they fly back and out in a run and how much they beat
	-- with its bounds (radians); a trot lifts them a part of it
	earFly: { back: number, out: number, beat: number }?,
	lids: Lids,
	blink: number, -- radians the lids turn to close
	ground: { Grounded }?, -- chains kept out of the ground (a walker's tail, a frog's legs)
	transparency: number?, -- the mesh's (a spirit's glassy body)
	breath: Breath?,
	glowAt: { number }?, -- where its light and sparkles are (model frame, scale 1), else GLOW.at of its height
	glowRange: number?, -- studs its light reaches, else GLOW.range
	sparkle: boolean?, -- sparkles round the body in the look's glow colour (PetRigs.GLOW)
	-- the rig of the model this one replaced under the same name, worn while that one is still imported: it is the older
	-- one when `bone` stands lower than `below`, or higher than `above`, times the height of the Hips (PetRigs.fit)
	before: { bone: string, below: number?, above: number?, rig: Rig }?,
}

local PetRigs = {}

local function rad(d: number): number
	return math.rad(d)
end

-- The quadrupeds' skeleton (tools/pets/quad.py): Hips, Spine1, Spine2, Chest, Neck1, Neck2, Head, Jaw, ears, lids,
-- legs scapula / arm / forearm / wrist / paw and thigh / shin / hock / foot, Tail1..Tail5.
local function quadMap(): QuadRigs.Rig
	local function front(t: string): { QuadRigs.Joint }
		return {
			{ bone = "Scap" .. t, swing = 0.25 },
			{ bone = "Arm" .. t, swing = 0.75, fold = 0.35, spread = 1 },
			{ bone = "Fore" .. t, fold = -1 },
			{ bone = "Wrist" .. t, fold = 0.85 },
			{ bone = "Paw" .. t, paw = 1 },
		}
	end
	local function hind(t: string): { QuadRigs.Joint }
		return {
			{ bone = "Thigh" .. t, swing = 1, fold = 0.3, spread = 1 },
			{ bone = "Shin" .. t, fold = -1 },
			{ bone = "Hock" .. t, fold = 0.9 },
			{ bone = "Foot" .. t, paw = 1 },
		}
	end
	return {
		body = "Hips",
		spine = {
			{ bone = "Spine1", share = 0.3 },
			{ bone = "Spine2", share = 0.35 },
			{ bone = "Chest", share = 0.35 },
		},
		neck = { { bone = "Neck1", share = 0.55 }, { bone = "Neck2", share = 0.45 } },
		head = "Head",
		jaw = { bone = "Jaw", sign = 1 },
		ears = { L = "EarL", R = "EarR" },
		tail = { "Tail1", "Tail2", "Tail3", "Tail4", "Tail5" },
		legs = { FL = front("L"), FR = front("R"), HL = hind("L"), HR = hind("R") },
	}
end

-- The sit (QuadPose controls; leg lengths, radians): the body turns nose up about the shoulders, the hind feet come
-- forward under it and every foot stays planted, the paws curled to lie flat (the planted legs tilt them), the head a
-- little up (at its owner); the tail lies on the ground (its bones' line about its own radius up), per bone (tP / tY,
-- degrees Tail1..Tail5): the foxes and the cat wrap it round the right side to the front paws, the hound lays it out
-- behind. The tails and curls were fitted on the rig dumps (tests/petrigs.spec keeps the whole sit above the ground).
local function sitPose(
	tailPitch: { number },
	tailYaw: { number },
	frontPaw: number,
	hindPaw: number
): { [string]: number }
	local pose: { [string]: number } = {
		bpitch = rad(30),
		bpz = -1.15,
		bpy = -0.1,
		by = -0.06,
		FLk = 1,
		FRk = 1,
		FLz = 0.04,
		FRz = 0.04,
		HLk = 1,
		HRk = 1,
		HLz = -0.3,
		HRz = -0.3,
		FLp = rad(frontPaw),
		FRp = rad(frontPaw),
		HLp = rad(hindPaw),
		HRp = rad(hindPaw),
		npitch = rad(-4),
		hpitch = rad(14),
		earL = rad(-8),
		earR = rad(-8),
	}
	for i = 1, 5 do
		pose["tP" .. i] = rad(tailPitch[i])
		pose["tY" .. i] = rad(tailYaw[i])
	end
	return pose
end

local TAIL = { "Tail1", "Tail2", "Tail3", "Tail4", "Tail5" }

local function tailGround(tip: { number }, floor: number): { Grounded }
	return { { chain = TAIL, tip = tip, floor = floor } }
end

local function lids(x: number, z: number): Lids
	return { L = { x, 0, -z }, R = { x, 0, z } }
end

local QUAD_BLINK = rad(125)

-- (leg lengths from the paw's joint to where its toes meet the ground)
local WOLF_TOES = { front = { 0, -0.0312, -0.13 }, hind = { 0, -0.0312, -0.12 } }
-- The season passes' wolves (postac.pet_wilk, tools/pets/spec_wolf.py): one skeleton, two coats, modelled at its game
-- size. Its feet are planted at the toes and kept flat (style `wolf`), in the sit too.
local function wolf(): Rig
	local map = quadMap()
	for leg, joints in map.legs do
		local paw = joints[#joints]
		paw.level = true
		if string.sub(leg, 1, 1) == "F" then
			-- a folding foreleg shortens at once: the elbow bends the forearm forward, the wrist hangs back
			joints[2].fold, joints[3].fold, joints[4].fold = -0.45, 1, -1.1
		end
		paw.tip = if string.sub(leg, 1, 1) == "F" then WOLF_TOES.front else WOLF_TOES.hind
	end
	local sit = sitPose({ 41, 40, 11, -2, -8 }, { 12, 16, 20, 22, 22 }, -30, -30)
	sit.by = 0.02 -- longer, straighter front legs than the fox's: the chest stays higher
	return {
		kind = "quad",
		scale = 1,
		room = 1.8,
		style = "wolf",
		map = map,
		sit = sit,
		sitAfter = 7,
		ground = tailGround({ 0, -0.1931, 0.0966 }, 0.15),
		lids = lids(0.928, 0.371),
		blink = QUAD_BLINK,
	}
end

-- The wolf's pup (postac.pet_szczenie, tools/pets/spec_pup.py): the same bones and motion on short legs and big paws.
local PUP_TOES = { front = { 0, -0.0336, -0.219 }, hind = { 0, -0.0307, -0.231 } }
local function pup(): Rig
	local rig = wolf()
	for leg, joints in (rig.map :: QuadRigs.Rig).legs do
		joints[#joints].tip = if string.sub(leg, 1, 1) == "F" then PUP_TOES.front else PUP_TOES.hind
	end
	rig.room = 1.25
	local sit = sitPose({ 14, 32, 22, 2, -18 }, { 12, 18, 24, 24, 22 }, -30, -30)
	sit.by = 0.02
	rig.sit = sit
	rig.ground = tailGround({ 0, -0.0598, 0.0949 }, 0.12)
	rig.lids = lids(0.922, 0.388)
	return rig
end

-- The first cat, the bare tabby of 2026-12-11 (rig dump pet_cat_first.json): until the witch's cat is imported in its
-- place it moves just as it did.
local FIRST_CAT: Rig = {
	kind = "quad",
	scale = 1.4,
	style = "canine",
	map = quadMap(),
	sit = sitPose({ -16, -36, -60, -66, -63 }, { 61, 40, 30, 21, 18 }, 52, -33),
	sitAfter = 5,
	ground = tailGround({ 0, 0.095, -0.076 }, 0.03),
	lids = lids(0.972, 0.234),
	blink = QUAD_BLINK,
}

-- The witch's cat (postac.pet_kot, 2026-12-26; tools/pets/spec_cat.py): planted, level paws like the wolf's in a cat's
-- own style; its tail stands as a question mark and is laid down as one in the sit.
local CAT_TOES = { front = { 0, -0.0095, -0.0808 }, hind = { 0, -0.0095, -0.0807 } }
local function cat(): Rig
	local rig = wolf()
	for leg, joints in (rig.map :: QuadRigs.Rig).legs do
		joints[#joints].tip = if string.sub(leg, 1, 1) == "F" then CAT_TOES.front else CAT_TOES.hind
	end
	rig.scale = 1.4
	rig.room = nil
	rig.style = "housecat"
	rig.sitAfter = 5
	local sit = sitPose({ -82, 36, -2, -4, 0 }, { 4, 4, -11, -2, 2 }, -30, -30)
	sit.bpitch, sit.by = rad(34), 0.11 -- a cat sits up straight
	rig.sit = sit
	rig.ground = tailGround({ 0.1779, -0.0219, -0.0143 }, 0.075)
	rig.lids = lids(0.972, 0.234)
	rig.before = { bone = "Tail5", below = 2, rig = FIRST_CAT }
	return rig
end

-- The first hound, the bare beagle of 2026-12-11 (rig dump pet_hound_first.json): its tail stands up; until the
-- tracker's hound is imported in its place it moves as it did, its ears a little freer.
local FIRST_HOUND: Rig = {
	kind = "quad",
	scale = 1.5,
	style = "canine",
	map = quadMap(),
	sit = sitPose({ -54, -15, -4, -2, -2 }, { 19, 30, 30, 27, 25 }, 45, -35),
	sitAfter = 6,
	ground = tailGround({ 0, 0.09, -0.009 }, 0.03),
	earFly = { back = rad(38), out = rad(30), beat = rad(16) },
	lids = lids(0.968, 0.251),
	blink = QUAD_BLINK,
}

local RIGS: { [string]: Rig } = {
	pet_fox = {
		kind = "quad",
		scale = 1.5,
		style = "canine",
		map = quadMap(),
		sit = sitPose({ 30, 7, -8, -16, -17 }, { 52, 49, 46, 42, 40 }, 32, -35),
		sitAfter = 7,
		ground = tailGround({ 0, 0.06, 0.215 }, 0.04),
		lids = lids(0.941, 0.339),
		blink = QUAD_BLINK,
	},
	pet_snowfox = {
		kind = "quad",
		scale = 1.5,
		style = "canine",
		map = quadMap(),
		sit = sitPose({ 32, 7, -9, -16, -17 }, { 53, 49, 46, 42, 39 }, 34, -35),
		sitAfter = 7,
		ground = tailGround({ 0, 0.06, 0.215 }, 0.04),
		lids = lids(0.941, 0.339),
		blink = QUAD_BLINK,
	},
	-- postac.pet_ogar 2026-12-26: the tracker's hound (tools/pets/spec_hound.py): the first one's skeleton, its tail
	-- carried low behind it, clear of the back
	pet_hound = {
		kind = "quad",
		scale = 1.5,
		style = "hound",
		map = quadMap(),
		sit = sitPose({ -13, -2, 2, -6, 15 }, { 14, 18, 18, 16, 14 }, 45, -35),
		sitAfter = 6,
		ground = tailGround({ 0, 0.0765, 0.063 }, 0.1),
		earFly = { back = rad(38), out = rad(30), beat = rad(16) },
		before = { bone = "Tail5", above = 1.6, rig = FIRST_HOUND },
		lids = lids(0.968, 0.251),
		blink = QUAD_BLINK,
	},
	pet_cat = cat(),
	-- postac.pet_wilk 2026-12-23: the wolves of the season passes
	pet_wolf_ice = wolf(),
	pet_wolf_dusk = wolf(),
	-- postac.pet_szczenie 2026-12-23: and their pups
	pet_pup_snow = pup(),
	pet_pup_wolf = pup(),
	pet_owl = { kind = "owl", scale = 1.5, lids = lids(0.99, 0.139), blink = QUAD_BLINK },
	-- postac.pet_nocna_sowa 2026-12-23: the season pass's night owl (its lids rest a little closed)
	pet_nightowl = { kind = "owl", scale = 1.5, lids = lids(0.981, 0.196), blink = rad(104) },
	-- the first dragon: worn until pet_drake is imported (Data/PetModels.FALLBACK)
	pet_dragon = { kind = "dragon", scale = 1.75, lids = lids(0.947, 0.323), blink = QUAD_BLINK },
	-- postac.pet_smok (2026-12-24), the dragon pet's new model: its eyes look out to the sides, the lids rest a little
	-- closed
	pet_drake = {
		kind = "dragon",
		scale = 1.75,
		lids = lids(0.687, 0.727),
		blink = rad(106),
		breath = {
			bone = "Head",
			at = { 0, 0.066, -0.385 },
			toward = { 0, 0.45, -1 },
			every = 6,
			count = 6,
			low = 3,
			far = 60,
			texture = "smoke",
			color = "#A9A29C",
			size = { 0.12, 0.5 },
			life = { 0.9, 1.5 },
			speed = { 0.5, 1.1 },
			rise = 0.7,
			alpha = 0.45,
		},
	},
	pet_frog = {
		kind = "frog",
		scale = 1.2,
		lids = lids(0.671, 0.741),
		blink = QUAD_BLINK,
		ground = {
			{ chain = { "ThighL", "ShinL", "FootL", "ToesL" }, tip = { -0.073, -0.007, -0.159 }, floor = 0.02 },
			{ chain = { "ThighR", "ShinR", "FootR", "ToesR" }, tip = { 0.073, -0.007, -0.159 }, floor = 0.02 },
			{ chain = { "ArmL", "ForeL", "HandL" }, tip = { 0, -0.012, -0.098 }, floor = 0.02 },
			{ chain = { "ArmR", "ForeR", "HandR" }, tip = { 0, -0.012, -0.098 }, floor = 0.02 },
		},
	},
	-- the first wisp: worn until pet_wraith is imported (Data/PetModels.FALLBACK)
	pet_wisp = {
		kind = "wisp",
		scale = 1.5,
		lids = lids(0.972, 0.234),
		blink = QUAD_BLINK,
		transparency = 0.12,
		sparkle = true,
	},
	-- postac.pet_duszek (2026-12-24), the wisp pet's new model; opaque: its cloth lies in layers, and a see-through MeshPart
	-- draws its own far side over them
	pet_wraith = {
		kind = "wraith",
		scale = 1.5,
		lids = lids(0.981, 0.196),
		blink = rad(112),
		glowAt = { 0.03, 0.56, 0.58 }, -- behind the heart's rear end: the player mostly sees the pet from behind
		glowRange = 7,
		sparkle = true,
	},
}

-- A glowing pet (the look's `glow`): its light and (`sparkle`) its sparkles, at `at` of its height above the feet.
PetRigs.GLOW = table.freeze({
	range = 9,
	brightness = 1.4,
	at = 0.45,
	rate = 7,
	life = { 0.8, 1.5 },
	size = 0.16,
	speed = { 0.2, 0.7 },
})

-- How the motions move (seconds, studs per second, radians; the hop in the pet's own leg lengths).
PetRigs.MOTION = table.freeze({
	blinkEvery = { 2.4, 6.5 }, -- seconds between blinks (a double blink now and then)
	blinkTime = 0.18,
	quadSpeedCap = 16, -- leg lengths per second the gait is drawn at most (faster: the feet slide, the cadence holds)
	sitIn = 0.9, -- seconds to sit down / stand up
	sitOut = 0.3,
	-- flyers
	owlFlapHz = 2.6,
	owlFlapAmp = rad(38),
	owlGlide = 0.45, -- share of the time an owl on the move glides (wings held level)
	dragonFlapHz = 1.7,
	dragonFlapAmp = rad(34),
	-- frog
	hopTime = 0.42, -- seconds in the air
	hopHeight = 0.9, -- leg lengths at the top of a hop
	hopPitch = rad(18), -- nose up off the push, down into the landing
	frogThigh = rad(155), -- the thighs swing back (then in toward the body) to throw the legs out behind
	frogThighIn = rad(25),
	frogKnee = rad(135), -- how far the knee and the ankle open (nearly straight)
	frogAnkle = rad(140),
	frogTuck = rad(55), -- the front legs swept back in the air
	frogReach = rad(35), -- and reaching ahead for the landing
	croakEvery = { 3.5, 7 },
	-- wisp
	wispBob = 0.06, -- studs (at scale 1)
	moteSpeed = { 1.3, -0.95, 1.7 }, -- radians per second of each crystal round the body
})

function PetRigs.get(model: string): Rig?
	return RIGS[model]
end

-- The rig for the skeleton that is really there (joints in the model frame): the replaced model's while it is imported.
function PetRigs.fit(model: string, bones: { [string]: any }): Rig?
	local rig = RIGS[model]
	local before = if rig then rig.before else nil
	if before then
		local bone, hips = bones[before.bone], bones.Hips
		if bone and hips then
			local at = bone.pos[2] / hips.pos[2]
			if at < (before.below or -math.huge) or at > (before.above or math.huge) then
				return before.rig
			end
		end
	end
	return rig
end

function PetRigs.models(): { string }
	local out = {}
	for name in RIGS do
		table.insert(out, name)
	end
	table.sort(out)
	return out
end

return PetRigs
