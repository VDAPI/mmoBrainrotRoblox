--!strict
-- Template animation (owner 2026-10-25, docs/ANIM-WZORCE.md F2): the bone roles of each imported quadruped model
-- (ReplicatedStorage.Assets.Monsters.<model>, Tripo Auto Rig, no clips) that Logic/QuadMotion drives. Tripo rigs differ
-- per model (bone names, missing lower legs), so the map is written per model after the rig audit (§1.9).
-- * `body`: the bone that carries the whole model (bob, pitch, roll, the death roll);
-- * `spine`: bones from the pelvis to the chest with their share of the flex and the side bend;
-- * `neck` and `head`: shares of the neck's pitch / yaw, then the head's own turn; `jaw`, `ears` if they exist;
-- * `tail`: from the base out (the wave runs down it with a lag);
-- * `legs` FL FR HL HR: each joint of the leg with the motion it takes: `swing` share of the leg's forward swing,
--   `fold` sign and share of the leg's fold (the joints of a front leg fold back, a hind knee back and the hock forward;
--   the signs follow the export's rest bends so a positive fold lifts the foot: the bear's and the boar's elbows are
--   the wolf's reversed),
--   `paw` share of the paw's curl. A leg with fewer joints (a hind leg cut short by the export) simply has fewer rows.
--   `level`: the foot of a plantigrade leg, kept flat on the ground in stance (Logic/QuadPose control <leg>l);
--   `tip` on the last bone when it carries the foot below its joint (a forearm without a paw bone): the foot's point
--   for planted feet;
-- * `trunk` (a mammoth's): from the root to the tip; `ears.axis` "yaw": ears that flap out instead of folding back;
-- * no `neck` rows: the head bone takes the neck's turn too.
-- * `wings` L / R (a dragon's, 2026-10-31): `clav` (optional shoulder blade), `humerus`, `forearm`, `hand`, `primaries`
--   (optional), `tip` (the wing's last joint: the span runs from the shoulder to it) and `dorsal` (the top side of the
--   membrane at rest, root axes, from the mesh): Logic/QuadPose fits each wing's plane once, so the wing poses
--   (folded, spread, the beat) read the same whatever pose the export rests in;
-- * `muzzle` (optional): the mouth, a point `at` (leg lengths, model axes at rest) from the joint of `bone`: the root's
--   Muzzle and Vfx/MotionFx's breath leave from it.
-- Pitch is a turn about the model's side axis, + swings a limb forward (its lower end toward the front).
-- The models after the wolf were mapped from the Studio rig dump (tools/anim/rigs/<model>.json, 2026-10-26; positions
-- in the model frame, feet at y = 0) and checked by forward kinematics in tests/quadheavy.spec.luau.

export type Joint = {
	bone: string,
	swing: number?,
	fold: number?,
	paw: number?,
	spread: number?,
	level: boolean?,
	tip: { number }?, -- the last bone only: where its tip (the foot) is from its joint, in leg lengths
}
export type Wing = {
	clav: string?,
	humerus: string,
	forearm: string,
	hand: string,
	primaries: string?,
	tip: string,
	dorsal: { number },
}
export type Rig = {
	body: string,
	spine: { { bone: string, share: number } },
	neck: { { bone: string, share: number } },
	head: string,
	jaw: { bone: string, sign: number }?,
	ears: { L: string?, R: string?, axis: string? }?,
	tail: { string },
	trunk: { string }?,
	legs: { [string]: { Joint } },
	wings: { [string]: Wing }?,
	muzzle: { bone: string, at: { number } }?,
	-- steady planted feet (Logic/QuadPose; the dragon, 2026-10-31): the leg also swings out about its top joint
	-- (`spread`) to keep the foot put when the body shifts sideways, and a foot partly planted aims between its keyed
	-- and planted points
	steady: boolean?,
	-- per leg: where the planted foot stands off its bind place, leg lengths, model axes (a model exported mid-stride)
	footShift: { [string]: { number } }?,
	-- radians a 60th of a second any bone turns at most (client/Anim/QuadRig.apply)
	maxTurn: number?,
}

local RIGS: { [string]: Rig } = {
	-- wolf (also iceWolf): front legs scapula / shoulder / elbow / wrist / paw; the left hind leg hip / knee / hock,
	-- the right hind leg only hip / knee (the export dropped its lower bones: the mesh below follows the knee)
	wolf = {
		body = "tripo::Root",
		spine = {
			{ bone = "tripo::Spine_0", share = 0.3 },
			{ bone = "tripo::Spine_1", share = 0.35 },
			{ bone = "tripo::Spine_2", share = 0.35 },
		},
		neck = { { bone = "tripo::Head_0", share = 0.55 }, { bone = "tripo::Head_1", share = 0.45 } },
		head = "tripo::Head_2",
		jaw = { bone = "bone_13", sign = 1 },
		ears = { L = "bone_11", R = "bone_12" },
		tail = { "bone_1", "bone_2", "tripo::Tail_0", "tripo::Tail_1" },
		legs = {
			FL = {
				{ bone = "bone_16", swing = 0.25 },
				{ bone = "tripo::0_Left_Limb_0", swing = 0.75, fold = 0.35, spread = 1 },
				{ bone = "tripo::0_Left_Limb_1", fold = -1 },
				{ bone = "tripo::0_Left_Limb_2", fold = 0.85 },
				{ bone = "tripo::0_Left_Limb_3", paw = 1 },
			},
			FR = {
				{ bone = "bone_21", swing = 0.25 },
				{ bone = "tripo::0_Right_Limb_0", swing = 0.75, fold = 0.35, spread = 1 },
				{ bone = "tripo::0_Right_Limb_1", fold = -1 },
				{ bone = "tripo::0_Right_Limb_2", fold = 0.85 },
				{ bone = "tripo::0_Right_Limb_3", paw = 1 },
			},
			HL = {
				{ bone = "bone_28", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "bone_29", fold = -1 },
				{ bone = "bone_30", fold = 0.9, paw = 1 },
			},
			HR = {
				{ bone = "tripo::1_Right_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::1_Right_Limb_1", fold = -0.45, paw = 0.5 },
			},
		},
	},
	-- waste hyena: the export named the bones oddly (the chest chain is 0_Right_Limb_0..3, the rear chain Spine_0..1);
	-- front legs from the neck's base, hind legs from the rear spine, the right hind leg without its paw bone
	wasteHyena = {
		body = "tripo::Root",
		spine = {
			{ bone = "tripo::0_Right_Limb_0", share = 0.25 },
			{ bone = "tripo::0_Right_Limb_1", share = 0.25 },
			{ bone = "tripo::0_Right_Limb_2", share = 0.25 },
			{ bone = "tripo::0_Right_Limb_3", share = 0.25 },
		},
		neck = { { bone = "tripo::Head_0", share = 0.5 }, { bone = "tripo::Head_1", share = 0.5 } },
		head = "tripo::Head_2",
		jaw = { bone = "tripo::Head_3", sign = 1 },
		ears = { L = "bone_9", R = "bone_10" },
		tail = { "tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2", "tripo::Tail_3" },
		legs = {
			FL = {
				{ bone = "bone_11", swing = 0.25 },
				{ bone = "bone_12", swing = 0.75, fold = 0.35, spread = 1 },
				{ bone = "bone_13", fold = -1 },
				{ bone = "bone_14", fold = 0.85 },
				{ bone = "bone_15", paw = 1 },
			},
			FR = {
				{ bone = "bone_16", swing = 0.25 },
				{ bone = "bone_17", swing = 0.75, fold = 0.35, spread = 1 },
				{ bone = "bone_18", fold = -1 },
				{ bone = "bone_19", fold = 0.85 },
				{ bone = "bone_20", paw = 1 },
			},
			HL = {
				{ bone = "bone_27", swing = 0.3 },
				{ bone = "tripo::0_Left_Limb_0", swing = 0.7, fold = 0.3, spread = 1 },
				{ bone = "tripo::0_Left_Limb_1", fold = -1 },
				{ bone = "tripo::0_Left_Limb_2", fold = 0.9 },
				{ bone = "tripo::0_Left_Limb_3", paw = 1 },
			},
			HR = {
				{ bone = "bone_32", swing = 0.3 },
				{ bone = "tripo::1_Left_Limb_0", swing = 0.7, fold = 0.3, spread = 1 },
				{ bone = "tripo::1_Left_Limb_1", fold = -1 },
				{ bone = "tripo::1_Left_Limb_2", fold = 0.9, paw = 0.5 },
			},
		},
	},
	-- brown bear (also blackBear): the pelvis bone carries the hind legs and the stub tail, the spine runs to the chest
	-- bone that carries the head (one bone: no neck chain, no jaw, no ears) and both fore legs; the left fore leg is
	-- shoulder / elbow, the right one hangs from a scapula bone (left still) with shoulder / elbow; the forearms carry
	-- the fore paws (no wrist bones). Hind legs hip / knee / ankle / toes, the foot kept flat (plantigrade).
	-- The skeleton's front half sits ~13 degrees to its left in the file (head and shoulders turned).
	brownBear = {
		body = "tripo::Root",
		spine = { { bone = "tripo::Spine_0", share = 0.55 }, { bone = "tripo::Head_0", share = 0.45 } },
		neck = {},
		head = "bone_13",
		tail = { "bone_10" },
		legs = {
			-- the paw's tip on the forearms is a guess from the elbows' height (Studio: tune it so the planted paws
			-- stay put)
			FL = {
				{ bone = "bone_14", swing = 1, fold = -0.5, spread = 1 },
				{ bone = "tripo::0_Left_Limb_0", fold = 1, tip = { 0, -0.51, -0.12 } },
			},
			FR = {
				{ bone = "tripo::Head_2", swing = 1, fold = -0.5, spread = 1 },
				{ bone = "tripo::0_Right_Limb_0", fold = 1, tip = { 0, -0.57, -0.12 } },
			},
			HL = {
				{ bone = "tripo::1_Left_Limb_0", swing = 1, fold = 0.35, spread = 1 },
				{ bone = "tripo::1_Left_Limb_1", fold = -1 },
				{ bone = "tripo::1_Left_Limb_2", fold = 0.65, level = true },
				{ bone = "tripo::1_Left_Limb_3", paw = 1 },
			},
			HR = {
				{ bone = "tripo::1_Right_Limb_0", swing = 1, fold = 0.35, spread = 1 },
				{ bone = "tripo::1_Right_Limb_1", fold = -1 },
				{ bone = "tripo::1_Right_Limb_2", fold = 0.65, level = true },
				{ bone = "tripo::1_Right_Limb_3", paw = 1 },
			},
		},
	},
	-- boar: the export named the back chain Head_0..2 (Head_0 carries the hind legs, Head_2 at the withers the fore
	-- legs through two collar bones), Head_3 is the head with the snout (Head_4) on it: no neck chain, no jaw, no ears.
	-- Fore legs collar / shoulder / elbow / knee / hoof, hind legs hip / stifle / hock / fetlock / hoof; the tail hangs
	-- from a rump chain (Spine_0..1, still)
	boar = {
		body = "tripo::Root",
		spine = { { bone = "tripo::Head_1", share = 0.5 }, { bone = "tripo::Head_2", share = 0.5 } },
		neck = {},
		head = "tripo::Head_3",
		tail = { "tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2", "tripo::Tail_3" },
		legs = {
			FL = {
				{ bone = "bone_6", swing = 0.2 },
				{ bone = "tripo::0_Left_Limb_0", swing = 0.8, fold = -0.3, spread = 1 },
				{ bone = "tripo::0_Left_Limb_1", fold = 1 },
				{ bone = "tripo::0_Left_Limb_2", fold = -1 },
				{ bone = "tripo::0_Left_Limb_3", paw = 1 },
			},
			FR = {
				{ bone = "bone_11", swing = 0.2 },
				{ bone = "tripo::0_Right_Limb_0", swing = 0.8, fold = -0.3, spread = 1 },
				{ bone = "tripo::0_Right_Limb_1", fold = 1 },
				{ bone = "tripo::0_Right_Limb_2", fold = -1 },
				{ bone = "tripo::0_Right_Limb_3", paw = 1 },
			},
			HL = {
				{ bone = "tripo::1_Left_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::1_Left_Limb_1", fold = -1 },
				{ bone = "tripo::1_Left_Limb_2", fold = 0.9 },
				{ bone = "tripo::1_Left_Limb_3", fold = -0.2 },
				{ bone = "tripo::1_Left_Limb_4", paw = 1 },
			},
			HR = {
				{ bone = "tripo::1_Right_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::1_Right_Limb_1", fold = -1 },
				{ bone = "tripo::1_Right_Limb_2", fold = 0.9 },
				{ bone = "tripo::1_Right_Limb_3", fold = -0.2 },
				{ bone = "tripo::1_Right_Limb_4", paw = 1 },
			},
		},
	},
	-- ice mammoth: spine Spine_0..1 to the withers (Head_0, which carries the fore legs), neck Head_1, head Head_2, the
	-- trunk Head_3..9 hanging from the face, one ear bone (the left; the right ear is skinned to the head), two stub
	-- tail bones on the root, the hind legs on the root. Pillar legs shoulder / elbow / wrist / foot and hip / knee /
	-- hock / foot, the feet kept flat.
	iceMammoth = {
		body = "tripo::Root",
		spine = {
			{ bone = "tripo::Spine_0", share = 0.35 },
			{ bone = "tripo::Spine_1", share = 0.35 },
			{ bone = "tripo::Head_0", share = 0.3 },
		},
		neck = { { bone = "tripo::Head_1", share = 1 } },
		head = "tripo::Head_2",
		ears = { L = "bone_13", axis = "yaw" },
		tail = { "bone_23", "bone_32" },
		trunk = {
			"tripo::Head_3",
			"tripo::Head_4",
			"tripo::Head_5",
			"tripo::Head_6",
			"tripo::Head_7",
			"tripo::Head_8",
			"tripo::Head_9",
		},
		legs = {
			FL = {
				{ bone = "tripo::0_Left_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::0_Left_Limb_1", fold = -0.6 },
				{ bone = "tripo::0_Left_Limb_2", fold = -0.4, level = true },
				{ bone = "tripo::0_Left_Limb_3", paw = 1 },
			},
			FR = {
				{ bone = "tripo::0_Right_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::0_Right_Limb_1", fold = -0.6 },
				{ bone = "tripo::0_Right_Limb_2", fold = -0.4, level = true },
				{ bone = "tripo::0_Right_Limb_3", paw = 1 },
			},
			HL = {
				{ bone = "tripo::1_Left_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::1_Left_Limb_1", fold = -1 },
				{ bone = "tripo::1_Left_Limb_2", fold = 0.7, level = true },
				{ bone = "tripo::1_Left_Limb_3", paw = 1 },
			},
			HR = {
				{ bone = "tripo::1_Right_Limb_0", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "tripo::1_Right_Limb_1", fold = -1 },
				{ bone = "tripo::1_Right_Limb_2", fold = 0.7, level = true },
				{ bone = "tripo::1_Right_Limb_3", paw = 1 },
			},
		},
	},
	-- young frost dragon, the new model (2026-10-31, Tripo export with wing chains; dump tools/anim/rigs/
	-- youngFrostDragon_v2.json from its FBX): the root carries the hind legs, the tail chain (bone_31, bone_32,
	-- Tail_0..3) and a pelvis leaf (bone_46, still); Spine_0..2 run to the withers (Spine_2 carries the fore legs),
	-- Spine_3 is the chest with the neck Head_0..2, the head Head_3 (its snout Head_4 follows: no jaw bone) and both
	-- wings. Fore legs upper arm / forearm / wrist / toes, hind legs thigh / shin (it runs back to the hock) /
	-- metatarsus / toes (the right toes in two bones); the feet are planted at the balls, the toes kept flat. Wings:
	-- shoulder blade (the left one named Spine_4) / humerus / forearm (up to the wrist, the wing's high point) / three
	-- finger bones out to the tip; bone_22 hangs from the right hand into the membrane (it follows). The wings rest
	-- spread and raised, the membrane hanging below the arm (its top side faces back and up).
	youngFrostDragon = {
		body = "tripo::Root",
		steady = true,
		spine = {
			{ bone = "tripo::Spine_0", share = 0.2 },
			{ bone = "tripo::Spine_1", share = 0.3 },
			{ bone = "tripo::Spine_2", share = 0.3 },
			{ bone = "tripo::Spine_3", share = 0.2 },
		},
		neck = {
			{ bone = "tripo::Head_0", share = 0.3 },
			{ bone = "tripo::Head_1", share = 0.35 },
			{ bone = "tripo::Head_2", share = 0.35 },
		},
		head = "tripo::Head_3",
		tail = { "bone_31", "bone_32", "tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2", "tripo::Tail_3" },
		legs = {
			FL = {
				{ bone = "bone_23", swing = 1, fold = 0.35, spread = 1 },
				{ bone = "bone_24", fold = -1 },
				{ bone = "bone_25", fold = 0.85 },
				{ bone = "bone_26", paw = 1, level = true },
			},
			FR = {
				{ bone = "bone_27", swing = 1, fold = 0.35, spread = 1 },
				{ bone = "bone_28", fold = -1 },
				{ bone = "bone_29", fold = 0.85 },
				{ bone = "bone_30", paw = 1, level = true },
			},
			HL = {
				{ bone = "bone_37", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "bone_38", fold = -1 },
				{ bone = "bone_39", fold = 0.9 },
				{ bone = "bone_40", paw = 1, level = true },
			},
			HR = {
				{ bone = "bone_41", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "bone_42", fold = -1 },
				{ bone = "bone_43", fold = 0.9 },
				{ bone = "bone_44", paw = 1, level = true },
			},
		},
		wings = {
			L = {
				clav = "tripo::Spine_4",
				humerus = "bone_11",
				forearm = "bone_12",
				hand = "bone_13",
				primaries = "bone_14",
				tip = "bone_15",
				dorsal = { 0.27, 0.47, 0.84 },
			},
			R = {
				clav = "bone_16",
				humerus = "bone_17",
				forearm = "bone_18",
				hand = "bone_19",
				primaries = "bone_20",
				tip = "bone_21",
				dorsal = { -0.27, 0.47, 0.84 },
			},
		},
		-- the front of the jaws, under and ahead of the snout bone
		muzzle = { bone = "tripo::Head_4", at = { 0, -0.17, -0.16 } },
	},
}

local QuadRigs = {}

function QuadRigs.get(model: string): Rig?
	return RIGS[model]
end

-- A kind's new model on the old model's id (owner 2026-11-01, the old one kept in ServerStorage until it is approved)
-- and the mounts: the map of the model whose bones include `marker`. From the Tripo skeletons in Studio; L = the
-- creature's left.
local function hoofed(collarL: string, collarR: string): { [string]: { Joint } }
	local function fore(collar: string, side: string): { Joint }
		return {
			{ bone = collar, swing = 0.2 },
			{ bone = `tripo::0_{side}_Limb_0`, swing = 0.8, fold = -0.3, spread = 1 },
			{ bone = `tripo::0_{side}_Limb_1`, fold = 1 },
			{ bone = `tripo::0_{side}_Limb_2`, fold = -1 },
			{ bone = `tripo::0_{side}_Limb_3`, paw = 1 },
		}
	end
	local function hind(side: string): { Joint }
		return {
			{ bone = `tripo::1_{side}_Limb_0`, swing = 1, fold = 0.3, spread = 1 },
			{ bone = `tripo::1_{side}_Limb_1`, fold = -1 },
			{ bone = `tripo::1_{side}_Limb_2`, fold = 0.9 },
			{ bone = `tripo::1_{side}_Limb_3`, fold = -0.2 },
			{ bone = `tripo::1_{side}_Limb_4`, paw = 1 },
		}
	end
	return { FL = fore(collarL, "Left"), FR = fore(collarR, "Right"), HL = hind("Left"), HR = hind("Right") }
end

local REMODELS: { [string]: { marker: { string }, rig: Rig } } = {
	lynx = {
		marker = { "HR_Hock", "FR_Elbow" },
		rig = {
			body = "Root",
			spine = {
				{ bone = "Pelvis", share = 0.3 },
				{ bone = "Spine", share = 0.35 },
				{ bone = "Chest", share = 0.35 },
			},
			neck = { { bone = "Neck", share = 1 } },
			head = "Head",
			tail = { "Tail1" },
			legs = {
			FL = {
				{ bone = "FL_Shoulder", swing = 1, fold = 0.35, spread = 1 },
				{ bone = "FL_Elbow", fold = -1 },
				{ bone = "FL_Paw", paw = 1 },
			},
			FR = {
				{ bone = "FR_Shoulder", swing = 1, fold = 0.35, spread = 1 },
				{ bone = "FR_Elbow", fold = -1 },
				{ bone = "FR_Paw", paw = 1 },
			},
			HL = {
				{ bone = "HL_Hip", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "HL_Knee", fold = -1 },
				{ bone = "HL_Hock", fold = 0.9 },
				{ bone = "HL_Paw", paw = 1 },
			},
			HR = {
				{ bone = "HR_Hip", swing = 1, fold = 0.3, spread = 1 },
				{ bone = "HR_Knee", fold = -1 },
				{ bone = "HR_Hock", fold = 0.9 },
				{ bone = "HR_Paw", paw = 1 },
			},
			},
		},
	},
	-- the walking bear of 2026-11-01: Head_0 and Spine_0..1 are the back, bone_4..6 the neck and head, the left fore leg
	-- hangs on Spine_2..3 with the export's "right" names, the right one is the export's "left"; the hind legs on the root
	brownBear = {
		marker = { "tripo::Spine_3", "bone_27" },
		rig = {
			body = "tripo::Root",
			footShift = { FL = { 0, -0.22, 0.12 } }, -- the left fore paw is lifted forward in the export
			maxTurn = math.rad(11),
			spine = {
				{ bone = "tripo::Head_0", share = 0.4 },
				{ bone = "tripo::Spine_0", share = 0.3 },
				{ bone = "tripo::Spine_1", share = 0.3 },
			},
			neck = { { bone = "bone_4", share = 0.6 }, { bone = "bone_5", share = 0.4 } },
			head = "bone_6",
			tail = { "bone_27", "bone_28" },
			legs = {
				FL = {
					{ bone = "tripo::Spine_2", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::Spine_3", fold = 1 },
					{ bone = "tripo::1_Right_Limb_0", fold = -0.5 },
					{ bone = "tripo::1_Right_Limb_1", paw = 1, level = true },
				},
				FR = {
					{ bone = "tripo::1_Left_Limb_0", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::1_Left_Limb_1", fold = 1 },
					{ bone = "tripo::1_Left_Limb_2", fold = -0.5 },
					{ bone = "tripo::1_Left_Limb_3", paw = 1, level = true },
				},
				HL = {
					{ bone = "tripo::0_Right_Limb_0", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::0_Right_Limb_1", fold = -1 },
					{ bone = "tripo::0_Right_Limb_2", fold = 0.65, level = true },
					{ bone = "tripo::0_Right_Limb_3", paw = 1 },
				},
				HR = {
					{ bone = "bone_22", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::0_Left_Limb_0", fold = -1 },
					{ bone = "tripo::0_Left_Limb_1", fold = 0.65, level = true },
					{ bone = "tripo::0_Left_Limb_2", paw = 1 },
				},
			},
		},
	},
	-- the mounts (Data/Mounts.assets rig "quad"): the bay horse, front along its root's -Z
	mount_horse = {
		marker = { "tripo::Spine_4" },
		rig = {
			body = "tripo::Root",
			maxTurn = math.rad(11),
			spine = {
				{ bone = "tripo::Spine_0", share = 0.2 },
				{ bone = "tripo::Spine_1", share = 0.3 },
				{ bone = "tripo::Spine_2", share = 0.3 },
				{ bone = "tripo::Spine_3", share = 0.2 },
			},
			neck = { { bone = "tripo::Head_0", share = 0.5 }, { bone = "tripo::Head_1", share = 0.5 } },
			head = "tripo::Head_2",
			tail = { "tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2", "tripo::Tail_3", "bone_32" },
			legs = hoofed("tripo::Spine_4", "bone_13"),
		},
	},
	-- the ember lion: Head_0..1 run on from the spine and carry the fore legs, Head_2 is the head; no tail bones; the
	-- right hind leg stops at the hock (the mesh below follows it)
	mount_azgor = {
		marker = { "tripo::Head_2" },
		rig = {
			body = "tripo::Root",
			maxTurn = math.rad(11),
			spine = { { bone = "tripo::Spine_0", share = 0.5 }, { bone = "tripo::Head_0", share = 0.5 } },
			neck = {},
			head = "tripo::Head_2",
			tail = {},
			legs = {
				FL = {
					{ bone = "bone_5", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::0_Left_Limb_0", fold = 1 },
					{ bone = "tripo::0_Left_Limb_1", paw = 1, level = true },
				},
				FR = {
					{ bone = "bone_8", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::0_Right_Limb_0", fold = 1 },
					{ bone = "tripo::0_Right_Limb_1", paw = 1, level = true },
				},
				HL = {
					{ bone = "bone_11", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::1_Left_Limb_0", fold = -1 },
					{ bone = "tripo::1_Left_Limb_1", fold = 0.65, level = true },
					{ bone = "tripo::1_Left_Limb_2", paw = 1 },
				},
				HR = {
					{ bone = "bone_15", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::1_Right_Limb_0", fold = -1 },
					{ bone = "tripo::1_Right_Limb_1", fold = 0.65, level = true, tip = { 0, -0.31, -0.08 } },
				},
			},
		},
	},
	-- the armoured warg: a plain canine rig, front along -Z
	mount_grimrok = {
		marker = { "tripo::Spine_2", "bone_18" },
		rig = {
			body = "tripo::Root",
			maxTurn = math.rad(11),
			spine = { { bone = "tripo::Spine_0", share = 0.5 }, { bone = "tripo::Spine_1", share = 0.5 } },
			neck = { { bone = "tripo::Head_0", share = 1 } },
			head = "tripo::Head_1",
			tail = { "bone_23", "tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2", "tripo::Tail_3" },
			legs = {
				FL = {
					{ bone = "tripo::Spine_2", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::0_Left_Limb_0", fold = 1 },
					{ bone = "tripo::0_Left_Limb_1", fold = -0.5 },
					{ bone = "tripo::0_Left_Limb_2", paw = 1, level = true },
				},
				FR = {
					{ bone = "bone_9", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::0_Right_Limb_0", fold = 1 },
					{ bone = "tripo::0_Right_Limb_1", fold = -0.5 },
					{ bone = "tripo::0_Right_Limb_2", paw = 1, level = true },
				},
				HL = {
					{ bone = "bone_13", swing = 1, fold = 0.3, spread = 1 },
					{ bone = "tripo::1_Left_Limb_0", fold = -1 },
					{ bone = "tripo::1_Left_Limb_1", fold = 0.9 },
					{ bone = "tripo::1_Left_Limb_2", fold = -0.2 },
					{ bone = "tripo::1_Left_Limb_3", paw = 1 },
				},
				HR = {
					{ bone = "bone_18", swing = 1, fold = 0.3, spread = 1 },
					{ bone = "tripo::1_Right_Limb_0", fold = -1 },
					{ bone = "tripo::1_Right_Limb_1", fold = 0.9 },
					{ bone = "tripo::1_Right_Limb_2", fold = -0.2 },
					{ bone = "tripo::1_Right_Limb_3", paw = 1 },
				},
			},
		},
	},
	-- the spectral stag: a long back Spine_1..6 carrying the fore legs through Spine_7..8 and bone_21..22; the right hind
	-- leg stops at the knee (the mesh below follows it)
	mount_morvane = {
		marker = { "tripo::Spine_8", "bone_33" },
		rig = {
			body = "tripo::Root",
			maxTurn = math.rad(11),
			spine = {
				{ bone = "tripo::Spine_1", share = 0.15 },
				{ bone = "tripo::Spine_2", share = 0.2 },
				{ bone = "tripo::Spine_3", share = 0.2 },
				{ bone = "tripo::Spine_4", share = 0.2 },
				{ bone = "tripo::Spine_5", share = 0.15 },
				{ bone = "tripo::Spine_6", share = 0.1 },
			},
			neck = { { bone = "tripo::Head_0", share = 1 } },
			head = "tripo::Head_1",
			tail = { "bone_2", "bone_3" },
			legs = {
				FL = {
					{ bone = "tripo::Spine_7", swing = 0.2 },
					{ bone = "tripo::Spine_8", swing = 0.8, fold = -0.3, spread = 1 },
					{ bone = "tripo::0_Left_Limb_0", fold = 1 },
					{ bone = "tripo::0_Left_Limb_1", fold = -1 },
					{ bone = "tripo::0_Left_Limb_2", paw = 1 },
				},
				FR = {
					{ bone = "bone_21", swing = 0.2 },
					{ bone = "bone_22", swing = 0.8, fold = -0.3, spread = 1 },
					{ bone = "tripo::0_Right_Limb_0", fold = 1 },
					{ bone = "tripo::0_Right_Limb_1", fold = -1 },
					{ bone = "tripo::0_Right_Limb_2", paw = 1 },
				},
				HL = {
					{ bone = "bone_28", swing = 0.2 },
					{ bone = "tripo::1_Left_Limb_0", swing = 0.8, fold = 0.3, spread = 1 },
					{ bone = "tripo::1_Left_Limb_1", fold = -1 },
					{ bone = "tripo::1_Left_Limb_2", fold = 0.9 },
					{ bone = "tripo::1_Left_Limb_3", paw = 1 },
				},
				HR = {
					{ bone = "bone_33", swing = 0.2 },
					{ bone = "tripo::1_Right_Limb_0", swing = 0.8, fold = 0.3, spread = 1 },
					{ bone = "tripo::1_Right_Limb_1", fold = -1, tip = { 0, -0.52, 0.25 } },
				},
			},
		},
	},
	-- the wingless frost drake: Spine_0 carries the hind legs, Spine_3 the fore legs and the neck; the fore legs end at
	-- the wrist (the paw follows it); the stray bones on the back stay
	mount_vaelgrath = {
		marker = { "tripo::Spine_3", "bone_29" },
		rig = {
			body = "tripo::Root",
			maxTurn = math.rad(11),
			spine = {
				{ bone = "tripo::Spine_0", share = 0.25 },
				{ bone = "tripo::Spine_1", share = 0.25 },
				{ bone = "tripo::Spine_2", share = 0.25 },
				{ bone = "tripo::Spine_3", share = 0.25 },
			},
			neck = { { bone = "tripo::Head_0", share = 0.5 }, { bone = "tripo::Head_1", share = 0.5 } },
			head = "tripo::Head_2",
			tail = { "bone_22", "bone_23", "tripo::Tail_0" },
			legs = {
				FL = {
					{ bone = "tripo::0_Left_Limb_0", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::0_Left_Limb_1", fold = 1 },
					{ bone = "tripo::0_Left_Limb_2", paw = 1, level = true, tip = { 0, -0.2, -0.03 } },
				},
				FR = {
					{ bone = "tripo::0_Right_Limb_0", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "tripo::0_Right_Limb_1", fold = 1 },
					{ bone = "tripo::0_Right_Limb_2", paw = 1, level = true, tip = { 0, -0.1, -0.03 } },
				},
				HL = {
					{ bone = "tripo::1_Left_Limb_0", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::1_Left_Limb_1", fold = -1 },
					{ bone = "tripo::1_Left_Limb_2", fold = 0.65, level = true },
					{ bone = "tripo::1_Left_Limb_3", paw = 1 },
				},
				HR = {
					{ bone = "tripo::1_Right_Limb_0", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::1_Right_Limb_1", fold = -1 },
					{ bone = "tripo::1_Right_Limb_2", fold = 0.65, level = true },
					{ bone = "tripo::1_Right_Limb_3", paw = 1 },
				},
			},
		},
	},
	-- the royal griffin: the export's "1_Left" is the right hind leg and "0_Left" the left one; the fore legs and the
	-- neck hang on Head_0; the folded wings (bone_29..32) stay
	mount_royal = {
		marker = { "tripo::Head_3", "bone_32" },
		rig = {
			body = "tripo::Root",
			maxTurn = math.rad(11),
			spine = {
				{ bone = "tripo::Spine_0", share = 0.35 },
				{ bone = "tripo::Spine_1", share = 0.35 },
				{ bone = "tripo::0_Right_Limb_0", share = 0.3 },
			},
			neck = { { bone = "tripo::Head_1", share = 0.5 }, { bone = "tripo::Head_2", share = 0.5 } },
			head = "tripo::Head_3",
			tail = {
				"bone_2",
				"bone_3",
				"bone_4",
				"tripo::Tail_0",
				"tripo::Tail_1",
				"tripo::Tail_2",
				"tripo::Tail_3",
			},
			legs = {
				FL = {
					{ bone = "bone_21", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "bone_22", fold = 1 },
					{ bone = "bone_23", fold = -0.5 },
					{ bone = "bone_24", paw = 1, level = true },
				},
				FR = {
					{ bone = "bone_25", swing = 1, fold = -0.5, spread = 1 },
					{ bone = "bone_26", fold = 1 },
					{ bone = "bone_27", fold = -0.5 },
					{ bone = "bone_28", paw = 1, level = true },
				},
				HL = {
					{ bone = "tripo::0_Left_Limb_0", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::0_Left_Limb_1", fold = -1 },
					{ bone = "tripo::0_Left_Limb_2", fold = 0.65, level = true },
					{ bone = "tripo::0_Left_Limb_3", paw = 1 },
				},
				HR = {
					{ bone = "tripo::1_Left_Limb_0", swing = 1, fold = 0.35, spread = 1 },
					{ bone = "tripo::1_Left_Limb_1", fold = -1 },
					{ bone = "tripo::1_Left_Limb_2", fold = 0.65, level = true },
					{ bone = "tripo::1_Left_Limb_3", paw = 1 },
				},
			},
		},
	},
}

-- The map of `model` for a look with these bones: its new model's when `has` finds the marker, else QuadRigs.get.
function QuadRigs.find(model: string, has: (string) -> boolean): Rig?
	local remodel = REMODELS[model]
	if remodel then
		local all = true
		for _, name in remodel.marker do
			all = all and has(name)
		end
		if all then
			return remodel.rig
		end
	end
	return RIGS[model]
end

return QuadRigs
