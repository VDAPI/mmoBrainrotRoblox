--!strict
-- Head B (docs/zespol/kreator/KONTRAKT-GLOWA.md, owner 2026-12-23): the sculpted heads with their eyes, hairstyles,
-- brows, facial hair and head details that take the place of the block head's drawn face (Data/FaceKit). Three models of
-- tools/postac/glowa in ReplicatedStorage.Assets.FaceLooks (GLB through Import 3D, tools/studio/sort_imports.luau). A
-- mesh is named `<group>-<role>[_dol|_gora]` (Logic/HeadPieces.parse): the group is the saved choice of
-- Data/ClassLooks, so no save changes. Util/AvatarBuild welds them to the Head part, which stays (hitbox, cage,
-- attachments) but is not seen; until the models are in the place the old look stays. Looks only.

local FaceKit = require("./FaceKit")

local HeadB = {}

-- where the models live (ReplicatedStorage.Assets.<FOLDER>.<name>), in the order a group is looked for
HeadB.FOLDER = FaceKit.FOLDER
HeadB.HEADS = "face_b_heads" -- heads and eyes
HeadB.HAIR = "face_b_hair" -- hairstyles
HeadB.BEARDS = "face_b_beards" -- brows, facial hair, head details
HeadB.MODELS = table.freeze({ HeadB.HEADS, HeadB.HAIR, HeadB.BEARDS })

-- The three markers of a model (Util/MarkerFrame), the same frame as the face kit's: the centre of the Head part.
function HeadB.markers(model: string): { ref: string, up: string, fwd: string }
	return { ref = `{model}__ref`, up = `{model}__up`, fwd = `{model}__fwd` }
end

-- The size of the Head the models were made on; every piece grows with the live head.
HeadB.HEAD_SIZE = FaceKit.HEAD_SIZE

-- A hairstyle is cut at this height over the head's centre (studs on the head of HEAD_SIZE): under a hat only the part
-- below it is worn. The suffixes of the two halves in a mesh's name:
HeadB.CUT_HEIGHT = 0.14
HeadB.LOW = "dol"
HeadB.TOP = "gora"

-- Colour roles: the face kit's and the eyes. A texture of the import is a half-transparent painting over the colour (such
-- a mesh is SmoothPlastic); the skin keeps the Head part's colour when it changes later.
local roles: { [string]: FaceKit.Role } = {
	eye = { eye = true, material = "SmoothPlastic" },
}
for name, role in FaceKit.ROLES do
	roles[name] = role
end
HeadB.ROLES = table.freeze(roles)
HeadB.SKIN = "skin" -- the role of the head's mesh (the paint's decal goes on it; no head without it)

-- A choice that is see-through (stubble: a shadow over the skin).
HeadB.TRANSPARENCY = table.freeze({
	beard_stubble = 0.45,
} :: { [string]: number })

export type Shift = { number } -- { forward, up }: studs on the head of HEAD_SIZE
export type FaceShifts = { brow: Shift, mouth: Shift, chin: Shift }

-- How far each face's features stand from the ones the brows, the facial hair and the details were made on.
-- To be generated from the sculpted faces by tools/postac/glowa; zeros until then.
local function still(): FaceShifts
	return table.freeze({
		brow = table.freeze({ 0, 0 }),
		mouth = table.freeze({ 0, 0 }),
		chin = table.freeze({ 0, 0 }),
	})
end
HeadB.faces = table.freeze({
	face_calm = still(),
	face_stern = still(),
	face_young = still(),
	face_weary = still(),
	face_scarred = still(),
	face_bearded = still(),
	face_freckled = still(),
	face_sharp = still(),
} :: { [string]: FaceShifts })

-- The feature a choice moves with (Logic/HeadPieces.follow): brows the brow and beards the chin unless listed here; the
-- hairstyles and the other details sit on the skull, the same under every face.
HeadB.FOLLOWS = table.freeze({
	beard_moustache = "mouth",
	beard_handlebar = "mouth",
	detail_eyepatch = "brow",
	detail_monocle = "brow",
} :: { [string]: string })

-- The hairstyle that is the bare head: no mesh needed.
HeadB.BARE = "hair_shaved"

-- The closest choices worn on a sculpted head while its own is not modelled yet, best first (the old ones fit the block
-- head only). A hairstyle none of whose stand-ins is there takes any other one, a beard none.
HeadB.nearest = table.freeze({
	hair_short = { "hair_fringe", "hair_charmer", "hair_slicked" },
	hair_fringe = { "hair_charmer", "hair_curls", "hair_short" },
	hair_charmer = { "hair_fringe", "hair_slicked", "hair_short" },
	hair_slicked = { "hair_charmer", "hair_short" },
	hair_curls = { "hair_fringe", "hair_charmer", "hair_short" },
	hair_bob = { "hair_straight", "hair_long" },
	hair_long = { "hair_straight", "hair_mane", "hair_bob" },
	hair_straight = { "hair_long", "hair_bob" },
	hair_mane = { "hair_long", "hair_straight" },
	hair_ponytail = { "hair_sidetail", "hair_braid", "hair_long" },
	hair_sidetail = { "hair_ponytail", "hair_long" },
	hair_braid = { "hair_twinbraids", "hair_ponytail", "hair_long" },
	hair_twinbraids = { "hair_braid", "hair_ponytail", "hair_long" },
	hair_warrior = { "hair_slicked", "hair_braid", "hair_short" },
	hair_bun = { "hair_ponytail", "hair_slicked", "hair_short" },
	beard_stubble = { "beard_short" },
	beard_moustache = { "beard_handlebar", "beard_vandyke" },
	beard_goatee = { "beard_vandyke", "beard_short" },
	beard_vandyke = { "beard_goatee", "beard_moustache", "beard_short" },
	beard_chinstrap = { "beard_short", "beard_stubble" },
	beard_short = { "beard_full", "beard_stubble" },
	beard_full = { "beard_bushy", "beard_short" },
	beard_bushy = { "beard_full", "beard_long" },
	beard_long = { "beard_bushy", "beard_full" },
	beard_handlebar = { "beard_moustache" },
	beard_muttonchops = { "beard_chinstrap", "beard_short" },
	beard_forked = { "beard_long", "beard_bushy", "beard_full" },
	beard_braided = { "beard_long", "beard_bushy", "beard_full" },
	beard_sage = { "beard_long", "beard_bushy", "beard_full" },
	beard_twinbraids = { "beard_braided", "beard_long", "beard_full" },
} :: { [string]: { string } })

-- The hair drawn under an outfit's headwear: all of it, the part below the cut, or none. An outfit made on body B
-- (Data/OutfitsB) says it itself (`hair`); these are the values of the outfits that do not yet. Not listed: "none" with
-- a `hood`, "all" without. The old hairstyles have no cut: "low" hides them, as the hood did.
export type HairMode = "all" | "low" | "none"
HeadB.OUTFIT_HAIR = table.freeze({
	zelazny_lord = "low", -- the helmet
	popielny_arcymag = "low", -- the mask
	wydmowy_biegacz = "low", -- the turban
	wedrowiec = "low", -- the hat
	mieszczanin = "low", -- the beret
	wyrocznia = "none", -- the cap under the veils
} :: { [string]: HairMode })

return table.freeze(HeadB)
