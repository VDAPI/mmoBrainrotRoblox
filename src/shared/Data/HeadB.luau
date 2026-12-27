--!strict
-- Head B (docs/zespol/kreator/KONTRAKT-GLOWA.md, owner 2026-12-23): the sculpted heads with their eyes, hairstyles,
-- brows, facial hair and head details that take the place of the block head's drawn face (Data/FaceKit). Five models of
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
-- the women's heads with their brows, and their hairstyles (owner 2026-12-25)
HeadB.WOMEN_HEADS = "face_b_heads_k"
HeadB.WOMEN_HAIR = "face_b_hair_k"
HeadB.MODELS = table.freeze({ HeadB.HEADS, HeadB.HAIR, HeadB.BEARDS, HeadB.WOMEN_HEADS, HeadB.WOMEN_HAIR })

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

export type Shift = { number } -- { forward, up, wide }: studs on the head of HEAD_SIZE, and a scale across the face
export type FaceShifts = { brow: Shift, mouth: Shift, chin: Shift }

-- How far each face's features stand from the ones the brows, the facial hair and the details were made on, and how wide
-- its jaw is: generated from the sculpted faces (tools/postac/glowa/eksport.py, headb_faces.luau).
HeadB.faces = table.freeze({
	face_calm = { brow = { 0.001, 0, 1 }, mouth = { 0, 0, 1 }, chin = { 0.001, -0.001, 1.003 } },
	face_stern = { brow = { 0.006, -0.002, 1 }, mouth = { 0, -0.001, 1 }, chin = { 0.001, -0.004, 1.011 } },
	face_young = { brow = { -0.004, 0.003, 1 }, mouth = { 0, 0.001, 1 }, chin = { 0, 0.006, 0.989 } },
	face_weary = { brow = { 0.003, -0.001, 1 }, mouth = { -0.001, 0, 1 }, chin = { 0.001, -0.005, 0.994 } },
	face_scarred = { brow = { 0, 0.001, 1 }, mouth = { 0, 0, 1 }, chin = { 0, 0, 1.001 } },
	face_bearded = { brow = { 0.002, 0, 1 }, mouth = { 0.001, -0.001, 1 }, chin = { 0.001, 0.001, 1.008 } },
	face_freckled = { brow = { -0.003, 0.002, 1 }, mouth = { 0.001, 0, 1 }, chin = { 0.001, 0.003, 0.996 } },
	face_sharp = { brow = { -0.002, 0.001, 1 }, mouth = { -0.001, 0.001, 1 }, chin = { 0, 0, 0.986 } },
	-- the women's (owner 2026-12-25)
	face_k_mila = { brow = { -0.005, 0.002, 1 }, mouth = { 0.007, 0.006, 1 }, chin = { -0.003, 0.006, 0.977 } },
	face_k_vera = { brow = { -0.004, 0.002, 1 }, mouth = { 0.006, 0.005, 1 }, chin = { -0.004, 0.004, 0.98 } },
	face_k_runa = { brow = { -0.004, 0.002, 1 }, mouth = { 0.006, 0.002, 1 }, chin = { -0.003, 0.007, 0.982 } },
	face_k_sana = { brow = { -0.004, 0.002, 1 }, mouth = { 0.005, 0.004, 1 }, chin = { -0.004, 0.001, 0.975 } },
} :: { [string]: FaceShifts })

-- Choices with a mesh of its own for every face (`<id>_<face>`), lying where that face lies: never moved. The stubble
-- is painted hair on a see-through skin, so its SurfaceAppearance (AlphaMode Transparency, tools/studio/sort_imports)
-- takes the colour, not the part.
HeadB.PER_FACE = table.freeze({
	beard_stubble = true,
} :: { [string]: boolean })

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
-- head only). A hairstyle none of whose stand-ins is there takes any other one, a beard none. The women's faces, brows
-- and hairstyles (owner 2026-12-25) wear the closest men's until their meshes are in the place.
HeadB.nearest = table.freeze({
	face_k_mila = { "face_young", "face_freckled", "face_calm" },
	face_k_vera = { "face_sharp", "face_calm" },
	face_k_runa = { "face_freckled", "face_young", "face_calm" },
	face_k_sana = { "face_calm", "face_young" },
	brows_k1 = { "brows_3", "brows_4" },
	brows_k2 = { "brows_5", "brows_3" },
	brows_k3 = { "brows_1", "brows_3" },
	brows_k4 = { "brows_4", "brows_3" },
	hair_k_pixie = { "hair_short", "hair_fringe" },
	hair_k_bob = { "hair_k_waves", "hair_bob", "hair_straight" },
	hair_k_curls = { "hair_k_waves", "hair_mane", "hair_long" },
	hair_k_waves = { "hair_k_curls", "hair_long", "hair_mane" },
	hair_k_fringe = { "hair_k_waves", "hair_straight", "hair_long" },
	hair_k_halfup = { "hair_k_waves", "hair_long", "hair_straight" },
	hair_k_highpony = { "hair_k_lowpony", "hair_ponytail", "hair_sidetail" },
	hair_k_lowpony = { "hair_k_highpony", "hair_ponytail", "hair_sidetail" },
	hair_k_sidebraid = { "hair_k_twinbraids", "hair_sidetail", "hair_braid" },
	hair_k_twinbraids = { "hair_k_sidebraid", "hair_twinbraids", "hair_braid" },
	hair_k_crown = { "hair_k_chignon", "hair_bun", "hair_ponytail" },
	hair_k_chignon = { "hair_k_crown", "hair_bun", "hair_ponytail" },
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
	wydmowy_biegacz = "low", -- the turban
	wedrowiec = "low", -- the hat
	mieszczanin = "low", -- the beret
	wyrocznia = "none", -- the cap under the veils
} :: { [string]: HairMode })

-- postac R14 (owner 2026-12-23): hairstyles a body B outfit does not take as they are, whatever its HairMode. Looks
-- only: the saved choice stays, and the look windows' face and hair tabs show it (AvatarBuild.applyProcedural
-- `bareHead`). Logic/HeadPieces.wornHair reads it.
-- `swap` (2026-12-25), looked at first: the hairstyle drawn in the listed one's stead, of the same set (men's, women's)
-- and one the outfit takes. `only`: the ones that fit (all others hide), `never`: the ones that do not. A hidden
-- hairstyle leaves the bare head, so every one but the shaved head has its swap (tests/headb.spec.luau).
export type HairRule = { only: { string }?, never: { string }?, swap: { [string]: string }? }

-- the women's hairstyles that hang to the shoulders or lower
local LONG_K = {
	"hair_k_curls",
	"hair_k_waves",
	"hair_k_fringe",
	"hair_k_halfup",
	"hair_k_highpony",
	"hair_k_lowpony",
	"hair_k_sidebraid",
	"hair_k_twinbraids",
}

-- `to` for every one of the women's long hairstyles and for `more`, then the swaps of `own` over them
local function longTo(to: string, more: { string }?, own: { [string]: string }?): { [string]: string }
	local out: { [string]: string } = {}
	for _, list in { LONG_K, more or {} } do
		for _, id in list do
			out[id] = to
		end
	end
	local rest: { [string]: string } = own or {}
	for id, other in rest do
		out[id] = other
	end
	return out
end

local BUNS_K = { "hair_k_crown", "hair_k_chignon" }

-- What the ornament of a reward outfit (Data/RewardOutfits) at the nape or on the shoulder goes through: the hairstyles
-- `ids` (without their `hair_`) drawn as the closest one that ends over it. `tail`: a man's long hair, tied up.
local function offNape(ids: string, tail: string?): { [string]: string }
	local own: { [string]: string } =
		{ bob = "hair_fringe", charmer = "hair_fringe", k_curls = "hair_k_bob", k_fringe = "hair_k_bob" }
	local out: { [string]: string } = {}
	for id in string.gmatch(ids, "%S+") do
		out[`hair_{id}`] = own[id] or (if string.sub(id, 1, 2) == "k_" then "hair_k_crown" else tail or "hair_ponytail")
	end
	return out
end

-- the thick hood on the shoulders; a high ponytail hangs over it
local PILGRIM_HOOD: HairRule = {
	swap = {
		hair_k_curls = "hair_k_bob",
		hair_k_fringe = "hair_k_bob",
		hair_k_waves = "hair_k_crown",
		hair_k_halfup = "hair_k_crown",
		hair_k_sidebraid = "hair_k_crown",
		hair_k_twinbraids = "hair_k_crown",
		hair_k_lowpony = "hair_k_highpony",
	},
}

-- Measured on the hair of face_b_hair and face_b_hair_k and seen in the women's fitting (K01, PROBA.md).
HeadB.OUTFIT_STYLES = table.freeze({
	-- the stiff high collar cuts through hair that hangs to the shoulders at the side or the back (men only)
	wladca_nocy = {
		never = { "hair_sidetail", "hair_twinbraids", "hair_mane" },
		swap = { hair_sidetail = "hair_ponytail", hair_twinbraids = "hair_braid", hair_mane = "hair_long" },
	},
	-- the straw hat and the rolled mat behind the neck
	wedrowiec_zmierzchu = {
		only = {
			"hair_short",
			"hair_ponytail",
			"hair_warrior",
			"hair_k_pixie",
			"hair_k_bob",
			"hair_k_crown",
			"hair_k_chignon",
		},
		swap = longTo("hair_k_crown", nil, {
			hair_k_curls = "hair_k_bob",
			hair_k_fringe = "hair_k_bob",
			hair_fringe = "hair_short",
			hair_charmer = "hair_short",
			hair_slicked = "hair_short",
			hair_curls = "hair_short",
			hair_bob = "hair_short",
			hair_long = "hair_ponytail",
			hair_straight = "hair_ponytail",
			hair_mane = "hair_ponytail",
			hair_sidetail = "hair_ponytail",
			hair_bun = "hair_ponytail",
			hair_braid = "hair_warrior",
			hair_twinbraids = "hair_warrior",
		}),
	},
	-- the collar as high as the ears: only hair that ends inside it
	popielny_arcymag = {
		swap = longTo("hair_k_bob", BUNS_K, {
			hair_charmer = "hair_fringe",
			hair_long = "hair_bob",
			hair_straight = "hair_bob",
			hair_mane = "hair_bob",
			hair_twinbraids = "hair_bob",
			hair_braid = "hair_bun",
			hair_ponytail = "hair_bun",
			hair_sidetail = "hair_bun",
			hair_warrior = "hair_bun",
		}),
	},
	pogromca = { swap = longTo("hair_k_bob", BUNS_K) }, -- the high collar under the hat
	lowca_nocy = { swap = longTo("hair_k_bob", BUNS_K) }, -- the scarf and its knot at the nape
	pielgrzym = PILGRIM_HOOD,
	nag_bor_kaplan = PILGRIM_HOOD, -- cut from it, the hood stays
	uczen_akademii = { swap = longTo("hair_k_crown") }, -- the scrolls on the back (the bob meets the quill)
	-- the sun disc behind the head
	kaplan_switu = {
		swap = {
			hair_k_highpony = "hair_k_crown",
			hair_k_lowpony = "hair_k_crown",
			hair_k_chignon = "hair_k_crown",
		},
	},
	tropiciel = { swap = { hair_k_waves = "hair_k_crown" } }, -- the arrows
	-- the thorns on the collar
	czarnoksieznik = {
		swap = {
			hair_k_waves = "hair_k_crown",
			hair_k_sidebraid = "hair_k_crown",
			hair_k_twinbraids = "hair_k_crown",
		},
	},
	-- a high ponytail is cut flat under the turban and the brim
	wydmowy_biegacz = { swap = { hair_k_highpony = "hair_k_lowpony" } },
	gwiezdny_mag = { swap = { hair_k_highpony = "hair_k_lowpony" } },
	-- the women's own outfits (K02)
	zelazna_pani = { swap = { hair_k_waves = "hair_k_chignon", hair_k_curls = "hair_k_crown" } },
	wiedzma_ksiezyca = {
		swap = { hair_k_highpony = "hair_k_lowpony", hair_k_curls = "hair_k_bob", hair_k_halfup = "hair_k_lowpony" },
	},
	strazniczka_plomienia = { swap = { hair_k_curls = "hair_k_waves" } },
	lowczyni_jelenia = { swap = { hair_k_highpony = "hair_k_lowpony" } },
	dama_dworu = {
		swap = { hair_k_curls = "hair_k_crown", hair_k_waves = "hair_k_chignon", hair_k_fringe = "hair_k_chignon" },
	},
	pani_nocy = {
		swap = { hair_k_curls = "hair_k_bob", hair_k_fringe = "hair_k_bob", hair_k_waves = "hair_k_crown" },
	},
	-- the reward outfits, by the crossings of the hair and the ornament at rest (2026-12-26, men's and women's)
	-- the fan of blades
	nag_popiol_wojownik = {
		swap = offNape(
			"braid charmer long mane sidetail straight twinbraids warrior k_curls k_fringe k_halfup k_sidebraid k_twinbraids k_waves"
		),
	},
	-- the lump of obsidian
	nag_popiol_mag = { swap = offNape("bob mane k_curls k_fringe k_sidebraid k_twinbraids k_waves") },
	-- the yoke of candles
	nag_popiol_kaplan = {
		swap = offNape(
			"braid charmer long mane ponytail sidetail twinbraids warrior k_curls k_fringe k_halfup k_highpony k_lowpony k_sidebraid k_twinbraids k_waves",
			"hair_bun"
		),
	},
	-- the salamander over the shoulder
	nag_popiol_lowca = {
		swap = offNape(
			"bob braid long mane straight twinbraids k_curls k_fringe k_halfup k_sidebraid k_twinbraids k_waves"
		),
	},
	-- the two boughs
	nag_bor_mag = { swap = offNape("mane k_curls") },
	-- the cape of leaves
	nag_bor_lowca = { swap = offNape("bob braid long straight warrior k_curls k_fringe k_halfup") },
	-- the snowflake on the back
	nag_szron = { swap = offNape("braid long mane straight twinbraids warrior k_fringe k_halfup k_waves") },
	-- the roll of fur with its fangs
	nag_alfa = {
		swap = offNape(
			"bob braid charmer long mane ponytail sidetail straight twinbraids warrior k_curls k_fringe k_halfup k_highpony k_lowpony k_sidebraid k_twinbraids k_waves",
			"hair_bun"
		),
	},
	-- the horn and the string of fangs
	nag_tropiciel = {
		swap = offNape(
			"braid long sidetail straight twinbraids k_fringe k_halfup k_lowpony k_sidebraid k_twinbraids k_waves"
		),
	},
	-- the crescent
	nag_wilcza_noc = { swap = offNape("braid long straight twinbraids warrior k_fringe") },
	-- the trumpet and its banner
	nag_herold = {
		swap = offNape(
			"braid long mane sidetail straight twinbraids warrior k_curls k_fringe k_halfup k_twinbraids k_waves"
		),
	},
	-- the rolled blanket
	nag_wedrowiec = {
		swap = offNape(
			"bob braid long mane sidetail straight twinbraids k_curls k_fringe k_halfup k_lowpony k_sidebraid k_twinbraids k_waves"
		),
	},
	-- the bosses' outfits (2026-12-27), measured the same way (from 60 crossings on); one without a line, or with an empty
	-- list, keeps every hairstyle
	-- the boar's skull on the shoulder and the chief's banner
	nag_wodz_wojownik = {
		swap = offNape("bob mane sidetail twinbraids k_curls k_fringe k_halfup k_lowpony k_sidebraid k_waves"),
	},
	-- the antlers behind the neck (the ponytail hangs into the skull too)
	nag_wodz_mag = {
		swap = offNape(
			"bob braid long mane ponytail sidetail straight twinbraids warrior k_curls k_fringe k_halfup k_highpony k_lowpony k_waves",
			"hair_bun"
		),
	},
	-- the tusks and the fur on the left shoulder
	nag_wodz_lowca = {
		swap = offNape(
			"bob braid long mane straight twinbraids warrior k_curls k_fringe k_halfup k_sidebraid k_twinbraids k_waves"
		),
	},
	-- the dragon's jaws and the ice along the spine
	nag_smok_wojownik = {
		swap = offNape("braid long mane straight twinbraids warrior k_curls k_fringe k_halfup k_waves"),
	},
	-- the mane of ice, as high as the head
	nag_smok_mag = {
		swap = offNape(
			"bob braid charmer long mane ponytail sidetail straight twinbraids warrior k_curls k_fringe k_halfup k_highpony k_lowpony k_sidebraid k_twinbraids k_waves",
			"hair_bun"
		),
	},
	-- the ring of claws
	nag_smok_kaplan = {
		swap = offNape(
			"bob braid long mane sidetail straight twinbraids warrior k_curls k_fringe k_halfup k_highpony k_lowpony k_sidebraid k_twinbraids k_waves"
		),
	},
	-- the folded wing
	nag_smok_lowca = { swap = offNape("mane k_fringe k_halfup k_sidebraid k_twinbraids k_waves") },
} :: { [string]: HairRule })

return table.freeze(HeadB)
