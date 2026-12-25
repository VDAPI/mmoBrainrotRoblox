--!strict
-- Template animation (owner 2026-10-31, docs/ANIM-WZORCE.md §6.6): the legs of a many-legged crawler whose model has a
-- skeleton (Tripo "Octopod" rig, Studio names = FBX names), walked by Logic/OctoMotion on top of its rigid recipe
-- (Data/RigidStyles: the body still moves whole on its motor, the legs plant their feet under it). One model id may
-- have several maps (the old rigid model and the new rigged one share the id until the owner swaps them): the first map
-- whose bones all exist in the look is used, none = the look stays rigid (client/Anim/RigidRig).
-- Legs are named by where they stand, not by the export's names (Tripo names them mirrored and gave some legs
-- `Spine_0` / `bone_N`): L = the creature's left (-X), R = its right (+X), 1 the front pair .. 4 the hind pair, P the
-- pedipalps.
-- * `bones`: the leg's joints from the hip (the bone on the body) to the last one (its foot is found where the last
--   segment, carried on, meets the ground);
-- * `group`: the tetrad (0 or 1: L1 R2 L3 R4 step together, R1 L2 R3 L4 half a cycle later), `rank` the leg's place
--   from the front (a ripple runs back through the tetrad: each rank lifts a little later);
-- * `front`: how high the leg is raised (0: it never is, it stands; the front pair and the palps are held up and wave
--   in a rear-up and strike in a bite);
-- * `palp`: a pedipalp (taps the ground in the idle, held up in a fight);
-- * `fangs`: chelicerae chains (the joint first) with the side they open to (-1 left, 1 right, 0 forward);
-- * `abdomen`: bones that pump with the venom (the `gr` control of the recipe) and breathe;
-- * `arms`, `tail` (a scorpion's pincers and sting, when its model gets a skeleton): chains raised / curled by the
--   recipe's `raise` / `stab` (arms) and `dip` (the tail goes up and over), see Logic/OctoMotion;
-- * `axes` (optional): bones of `fangs`, `abdomen` or `tail` turned about an axis of their own { x, y, z, share } (the
--   model's axes; `share` of the chain's angle) instead of the one Logic/OctoPose gives their kind: a beetle's wing
--   covers opening out to their sides on the abdomen's pump, mandibles swinging level.
-- The legs bend in the plane through the hip and the foot; the knee is the joint highest at rest (Logic/OctoPose).

local OctoRigs = {}

export type Leg = {
	name: string,
	bones: { string },
	group: number,
	rank: number,
	front: number,
	palp: boolean?,
}
export type Chain = { bones: { string }, side: number }
export type Rig = {
	body: string, -- the bone the legs hang on (not driven: the whole look moves on its motor)
	legs: { Leg },
	fangs: { Chain }?,
	abdomen: { string }?,
	arms: { Chain }?,
	tail: { string }?,
	axes: { [string]: { number } }?,
}

local function limb(prefix: string, n: number): { string }
	local out = {}
	for i = 0, n - 1 do
		table.insert(out, prefix .. i)
	end
	return out
end

local RIGS: { [string]: { Rig } } = {
	-- caveSpider, the Tripo model of 2026-10-31 (tools/anim/rigs/caveSpider_v2.json, plot rigs_v2/caveSpider.png): the
	-- mesh has seven legs (no third leg on its right) and two pedipalps long enough to reach the ground; the chelicerae
	-- hang under the face (bone_55..57 left, bone_58..59 and bone_60..63 by the middle; the right one has no bones of
	-- its own); bone_54 carries the front of the abdomen. Tetrads: L1 R2 L3 R4 + the right palp, R1 L2 L4 + the left.
	-- The old model (one rigid mesh, no bones) matches no map and keeps Data/RigidStyles `spider` with its MeshFold death.
	caveSpider = {
		{
			body = "tripo::Root",
			legs = {
				{ name = "PL", bones = limb("tripo::2_Right_Limb_", 5), group = 1, rank = 0, front = 0.8, palp = true },
				{ name = "L1", bones = limb("tripo::1_Right_Limb_", 6), group = 0, rank = 1, front = 1 },
				{ name = "L2", bones = limb("tripo::0_Right_Limb_", 6), group = 1, rank = 2, front = 0 },
				{ name = "L3", bones = limb("tripo::3_Left_Limb_", 6), group = 0, rank = 3, front = 0 },
				{ name = "L4", bones = limb("tripo::3_Right_Limb_", 6), group = 1, rank = 4, front = 0 },
				{ name = "PR", bones = limb("tripo::1_Left_Limb_", 5), group = 0, rank = 0, front = 0.8, palp = true },
				{ name = "R1", bones = limb("tripo::2_Left_Limb_", 6), group = 1, rank = 1, front = 1 },
				{
					name = "R2",
					bones = { "tripo::Spine_0", "bone_13", "bone_14", "bone_15", "bone_16", "bone_17" },
					group = 0,
					rank = 2.5,
					front = 0,
				},
				{
					name = "R4",
					bones = { "bone_18", "bone_19", "bone_20", "bone_21", "bone_22", "bone_23" },
					group = 0,
					rank = 4,
					front = 0,
				},
			},
			fangs = {
				{ bones = { "bone_55", "bone_56" }, side = -1 },
				{ bones = { "bone_58" }, side = 0 },
				{ bones = { "bone_60", "bone_61" }, side = 1 },
			},
			abdomen = { "bone_54" },
		},
	},
	-- desertScorpion, the Tripo model of 2026-11-01 (weights read in Studio; the old rigid model matches no map): three
	-- legs a side, the left hind leg doubled by the export (bone_23.. and bone_27..: both skinned, both step), the right
	-- pincer skinned on two chains (bone_2.. and bone_47..), the mouth parts on Spine_0 stay. Data/RigidStyles `scorpion`
	-- keys the legs.
	desertScorpion = {
		{
			body = "tripo::Root",
			legs = {
				{ name = "L1", bones = { "bone_15", "bone_16", "bone_17", "bone_18" }, group = 0, rank = 1, front = 0 },
				{ name = "L2", bones = { "bone_19", "bone_20", "bone_21", "bone_22" }, group = 1, rank = 2, front = 0 },
				{ name = "L3", bones = { "bone_23", "bone_24", "bone_25" }, group = 0, rank = 3, front = 0 },
				{ name = "L3b", bones = { "bone_27", "bone_28", "bone_29" }, group = 0, rank = 3, front = 0 },
				{ name = "R1", bones = { "bone_5", "bone_6" }, group = 1, rank = 1, front = 0 },
				{ name = "R2", bones = { "bone_7", "bone_8", "bone_9" }, group = 0, rank = 2, front = 0 },
				{ name = "R3", bones = { "bone_10", "bone_11" }, group = 1, rank = 3, front = 0 },
			},
			arms = {
				{ bones = { "bone_12", "bone_13", "bone_14" }, side = -1 },
				{ bones = { "bone_2", "bone_3", "bone_4" }, side = 1 },
				{ bones = { "bone_47", "bone_48", "bone_49", "bone_50" }, side = 1 },
			},
			tail = {
				"bone_30",
				"tripo::Tail_0",
				"tripo::Tail_1",
				"bone_33",
				"bone_34",
				"bone_35",
				"bone_36",
				"bone_37",
			},
		},
	},
	-- shoreCrab, made in Blender with its skeleton (2026-12-25, art/zespol/potwory/shoreCrab/build.py: 30 bones, dump
	-- tools/anim/rigs/shoreCrab.json): four legs a side of three bones (the ankle on the straight line from the knee to the
	-- tip, so the last segment carried on meets the ground at the tip), the great crusher on its right, the small cutter
	-- on its left. The eight legs all bear it (front = 0): the pincers do the raising and the striking. The crusher's
	-- upper finger is hinged like a fang: open as the pincers rise, shut on the hit, a click now and then in the idle;
	-- the pincer points in to the left (side -1), so the hinge lies across it.
	shoreCrab = {
		{
			body = "Body",
			legs = {
				{ name = "L1", bones = { "L1_Hip", "L1_Knee", "L1_Ankle" }, group = 0, rank = 1, front = 0 },
				{ name = "L2", bones = { "L2_Hip", "L2_Knee", "L2_Ankle" }, group = 1, rank = 2, front = 0 },
				{ name = "L3", bones = { "L3_Hip", "L3_Knee", "L3_Ankle" }, group = 0, rank = 3, front = 0 },
				{ name = "L4", bones = { "L4_Hip", "L4_Knee", "L4_Ankle" }, group = 1, rank = 4, front = 0 },
				{ name = "R1", bones = { "R1_Hip", "R1_Knee", "R1_Ankle" }, group = 1, rank = 1, front = 0 },
				{ name = "R2", bones = { "R2_Hip", "R2_Knee", "R2_Ankle" }, group = 0, rank = 2, front = 0 },
				{ name = "R3", bones = { "R3_Hip", "R3_Knee", "R3_Ankle" }, group = 1, rank = 3, front = 0 },
				{ name = "R4", bones = { "R4_Hip", "R4_Knee", "R4_Ankle" }, group = 0, rank = 4, front = 0 },
			},
			fangs = {
				{ bones = { "ClawR_Finger" }, side = -1 },
			},
			arms = {
				{ bones = { "ArmL", "ClawL" }, side = -1 },
				{ bones = { "ArmR", "ClawR" }, side = 1 },
			},
		},
	},
	-- tombScarab, made in Blender with its skeleton (2026-12-25, art/zespol/potwory/tombScarab/build.py: 25 bones, dump
	-- tools/anim/rigs/tombScarab.json; not in the game yet): three legs a side of three bones walking in two tripods (the ranks
	-- drawn together: a tripod is down before the other leaves), the
	-- front pair raised in a rear-up and striking the ground in a slam (`front`). The horned head on its neck is an arm:
	-- `raise` heaves the horn up, `stab` thrusts it ahead. The mandibles are the fangs (level: `axes`), the wing covers
	-- the abdomen's two halves: the recipe's `gr` lifts them up and out from their hinges.
	tombScarab = {
		{
			body = "Body",
			legs = {
				{ name = "L1", bones = { "L1_Hip", "L1_Knee", "L1_Ankle" }, group = 0, rank = 1.5, front = 0.7 },
				{ name = "L2", bones = { "L2_Hip", "L2_Knee", "L2_Ankle" }, group = 1, rank = 2.25, front = 0 },
				{ name = "L3", bones = { "L3_Hip", "L3_Knee", "L3_Ankle" }, group = 0, rank = 3, front = 0 },
				{ name = "R1", bones = { "R1_Hip", "R1_Knee", "R1_Ankle" }, group = 1, rank = 1.5, front = 0.7 },
				{ name = "R2", bones = { "R2_Hip", "R2_Knee", "R2_Ankle" }, group = 0, rank = 2.25, front = 0 },
				{ name = "R3", bones = { "R3_Hip", "R3_Knee", "R3_Ankle" }, group = 1, rank = 3, front = 0 },
			},
			fangs = {
				{ bones = { "JawL" }, side = -1 },
				{ bones = { "JawR" }, side = 1 },
			},
			arms = {
				{ bones = { "Neck", "Head" }, side = 1 },
			},
			abdomen = { "CoverL", "CoverR" },
			axes = {
				JawL = { 0, 1, 0, 1 },
				JawR = { 0, -1, 0, 1 },
				CoverL = { -0.84, -0.42, 0.34, 1 },
				CoverR = { -0.84, 0.42, -0.34, 1 },
			},
		},
	},
}

-- The first map of `model` whose bones `has` all.
function OctoRigs.find(model: string, has: (string) -> boolean): Rig?
	local list = RIGS[model]
	if not list then
		return nil
	end
	for _, rig in list do
		local ok = has(rig.body)
		for _, leg in rig.legs do
			for _, name in leg.bones do
				ok = ok and has(name)
			end
		end
		local fangs: { Chain } = rig.fangs or {}
		local arms: { Chain } = rig.arms or {}
		local abdomen: { string } = rig.abdomen or {}
		local tail: { string } = rig.tail or {}
		for _, chains in { fangs, arms } do
			for _, chain in chains do
				for _, name in chain.bones do
					ok = ok and has(name)
				end
			end
		end
		for _, names in { abdomen, tail } do
			for _, name in names do
				ok = ok and has(name)
			end
		end
		if ok then
			return rig
		end
	end
	return nil
end

-- Every map of `model` (the specs).
function OctoRigs.all(model: string): { Rig }
	return RIGS[model] or {}
end

-- The models that have a map.
function OctoRigs.models(): { string }
	local out = {}
	for id in RIGS do
		table.insert(out, id)
	end
	table.sort(out)
	return out
end

return OctoRigs
