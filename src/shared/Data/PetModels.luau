--!strict
-- Owner 2026-12-07: pets modelled in Blender (Graphics/blender/pety.blend, GLB from Downloads/do_wgrania/pety) and
-- imported as one Model per pet into ReplicatedStorage.Assets.Pets.<model>. Util/PetModel reads them:
--   * markers `<name>__ref` (a 1-stud cube on the ground under the pet), `<name>__up` (2 studs up) and `<name>__fwd`
--     (2 studs forward) give the import's scale and axes, the pet stands on the ref;
--   * every mesh is named `<piece>-<colour>[-<motion>]`: the colour is a key of the pet's look colours (base, accent,
--     detail, eye) or a fixed colour below, the motion one of Controllers/PetController's (tail, flapL, flapR, orbit);
--   * a moving piece has a marker `<piece>-pivot` (a small cube) where it turns.
-- A pet without a model of its own keeps its generated look (Logic/Anatomy).
-- Owner 2026-12-11: the pets remade in Blender (tools/pets) are skinned: one textured MeshPart on bones plus the same
-- three markers; Util/CosmeticLook keeps their texture and client/Anim/PetRig moves the bones (Data/PetRigs).

local PetModels = {}

PetModels.MARKERS = table.freeze({ ref = "__ref", up = "__up", fwd = "__fwd", pivot = "-pivot" })

-- Pet id -> model name in Assets.Pets (a pet not listed uses its own id). Owner 2026-12-11: the snow fox has its own
-- skinned model (tools/pets); until it is imported it wears the fox's (FALLBACK).
PetModels.MODEL = table.freeze({
	pet_s1_snowfox = "pet_snowfox",
	-- the season passes' pets (postac R09, 2026-12-23): their own models (FALLBACK until imported)
	pet_s1_snowpup = "pet_pup_snow",
	pet_s1_icewolf = "pet_wolf_ice",
	pet_s2_wolfpup = "pet_pup_wolf",
	pet_s2_duskwolf = "pet_wolf_dusk",
	pet_s2_nightowl = "pet_nightowl",
	pet_dragon = "pet_drake", -- postac.pet_smok (R15, 2026-12-24): the remade dragon
	pet_wisp = "pet_wraith", -- postac.pet_duszek (R16, 2026-12-24): the remade wisp
} :: { [string]: string })

-- A model name -> the model used while it is not in Assets.Pets.
-- The passes' wolves and pups have none since the hound carries a harness, a rope and a horn (postac.pet_ogar,
-- 2026-12-26): without their own model they keep their generated look (Logic/Anatomy), a wolf in its own colours.
PetModels.FALLBACK = table.freeze({
	pet_snowfox = "pet_fox",
	pet_nightowl = "pet_owl",
	pet_drake = "pet_dragon", -- the first dragon, with its own lids and no breath
	pet_wraith = "pet_wisp", -- the first wisp, with its own lids, its glassy body and its own motion
} :: { [string]: string })

-- Colours no look sets (look colours win when the look has the key).
PetModels.FIXED = table.freeze({
	eye = "#16120F",
	iris = "#D9B23A",
	pupil = "#100C0A",
	leather = "#6A4A30",
	nose = "#1E1714",
	claw = "#E8E0D0",
	horn = "#E8DCC8",
	tongue = "#B8545A",
	white = "#F2EEE6",
	gold = "#E8C25A",
} :: { [string]: string })

-- Material of a colour key when the look's `materials` does not name it.
PetModels.MATERIAL = table.freeze({
	eye = "Glass",
	nose = "SmoothPlastic",
	claw = "SmoothPlastic",
	horn = "SmoothPlastic",
	gold = "Metal",
} :: { [string]: string })

-- Motion name in the mesh name -> PetController role and side.
PetModels.MOTION = table.freeze({
	tail = { role = "tail", side = 0 },
	flapL = { role = "flap", side = 1 },
	flapR = { role = "flap", side = -1 },
	orbit = { role = "orbit", side = 0 },
} :: { [string]: { role: string, side: number } })

return PetModels
