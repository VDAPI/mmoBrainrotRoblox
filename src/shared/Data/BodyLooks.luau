--!strict
-- W09: the body every character wears (docs/WYGLAD.md §3, docs/WYGLAD-KLAS.md "Ciało"): one free Roblox base body with
-- human proportions and a dynamic head (Roblox bundle "Base Body - Dawson"), the same for everybody (equal silhouettes
-- in PvP; build choices come with the creator, W10), scaled to the height of the old standard R15 figure, and the free
-- Roblox hairstyles drawn instead of the procedural hair. Util/AvatarBuild puts it in the description of the character
-- (server) and the hair on the model (server and previews); a part that fails to load falls back to the standard R15
-- part (Roblox does that itself), a missing hairstyle to the procedural one. Looks only.

export type Hair = {
	id: number, -- Roblox catalog accessory (layered or classic hair, Roblox, free)
	-- true: the texture is light (blond), the hair colour tints it (Logic/HairTint.plan); false: see `tone`
	light: boolean,
	-- hair fixes 2026-10-31, every hair that is not light: the average colour of its texture (dark, red, pink, golden),
	-- read off Studio screenshots. The hair colour only nudges its hue (Logic/HairTint.nudge), so the creator offers such a
	-- hair in the colours its texture reaches (Logic/CharacterLook.hairColors).
	tone: string?,
}

local BodyLooks = {}

-- Owner 2026-12-25 (the man / woman switch): the closest men's choice of every women's one, worn on the block head (the
-- images, the dynamic heads and the hairstyles of the face kit and of Roblox below exist for the men's set only). On the
-- sculpted head the women have meshes of their own (Data/HeadB).
BodyLooks.womanStandIn = table.freeze({
	face_k_mila = "face_young",
	face_k_vera = "face_sharp",
	face_k_runa = "face_freckled",
	face_k_sana = "face_calm",
	brows_k1 = "brows_3",
	brows_k2 = "brows_5",
	brows_k3 = "brows_1",
	brows_k4 = "brows_4",
	hair_k_pixie = "hair_short",
	hair_k_bob = "hair_bob",
	hair_k_curls = "hair_mane",
	hair_k_waves = "hair_long",
	hair_k_fringe = "hair_straight",
	hair_k_halfup = "hair_long",
	hair_k_highpony = "hair_ponytail",
	hair_k_lowpony = "hair_ponytail",
	hair_k_sidebraid = "hair_sidetail",
	hair_k_twinbraids = "hair_twinbraids",
	hair_k_crown = "hair_bun",
	hair_k_chignon = "hair_bun",
} :: { [string]: string })

-- A table of the men's faces or brows with every women's one in the values of its stand-in, frozen.
local function forBoth<T>(map: { [string]: T }): { [string]: T }
	for id, near in BodyLooks.womanStandIn do
		if map[near] ~= nil then
			map[id] = map[near]
		end
	end
	return table.freeze(map)
end

-- The Roblox bundle the parts come from (docs/ASSETS.md "Ciało").
BodyLooks.bundle = 991

-- HumanoidDescription body part fields -> catalog ids (Base Body - Dawson).
BodyLooks.parts = table.freeze({
	Head = 11709871094,
	Torso = 11709869073,
	LeftArm = 11709862883,
	RightArm = 11709865568,
	LeftLeg = 11709864101,
	RightLeg = 11709867346,
} :: { [string]: number })

-- The body part fields of a HumanoidDescription, in this order wherever they are listed.
BodyLooks.PART_FIELDS = table.freeze({ "Head", "Torso", "LeftArm", "RightArm", "LeftLeg", "RightLeg" })

-- Catalog clothing 2026-11-01: the other free base bodies to compare on the live character (dev /trylook body <name>,
-- docs/WYGLAD-KLAS.md §3): the parts below the head (the head stays the character's face) or only the bundle, whose
-- parts the server looks up (AssetService:GetBundleDetailsAsync). From the owner's catalog search (1.11), not tried on.
BodyLooks.trialBodies = table.freeze({
	dawson = { bundle = 991 }, -- the game's body (`parts` above)
	addison = {
		bundle = 988,
		parts = {
			Torso = 11702287641,
			LeftArm = 11702279057,
			RightArm = 11702284438,
			LeftLeg = 11702282072,
			RightLeg = 11702286099,
		},
	},
	jordan = {
		bundle = 994,
		parts = {
			Torso = 11740060397,
			LeftArm = 11740050465,
			RightArm = 11740055375,
			LeftLeg = 11740052832,
			RightLeg = 11740057815,
		},
	},
	robin = {
		bundle = 990,
		parts = {
			Torso = 11709146274,
			LeftArm = 11709138329,
			RightArm = 11709143116,
			LeftLeg = 11709141448,
			RightLeg = 11709144753,
		},
	},
	rene = {
		bundle = 992,
		parts = {
			Torso = 11714041015,
			LeftArm = 11714033534,
			RightArm = 11714037276,
			LeftLeg = 11714035598,
			RightLeg = 11714039415,
		},
	},
	billie = { bundle = 995 },
	harper = { bundle = 989 },
	glenn = { bundle = 984 },
	andi = { bundle = 993 },
} :: { [string]: { bundle: number, parts: { [string]: number }? } })

-- Heights of the whole figure at scale 1 (Studio, W09): the old standard R15 figure and this body. The class look
-- scales the body to the standard height (hitboxes, camera and the nameplate stay where they were, within 10%).
BodyLooks.STANDARD_HEIGHT = 5.46
BodyLooks.bodyHeight = 6.16

-- The scales of the class look on this body (the avatar mode multiplies its clamped height by `height`).
BodyLooks.scales = table.freeze({
	height = 0.9,
	width = 1,
	depth = 1,
	head = 1,
	bodyType = 0,
	proportion = 0,
} :: { [string]: number })

-- W10: the face choices (Data/ClassLooks.FACES id) -> the dynamic head and its lashes, from the free Roblox base body
-- bundles (Dawson, Jordan, Billie, Rene, Andi, Robin, Harper, Addison). Every head fits the neck of the body above.
BodyLooks.heads = forBoth({
	face_calm = { head = 11709871094, lashes = 11709884954 },
	face_stern = { head = 11740063830, lashes = 11740069153 },
	face_young = { head = 11748988354, lashes = 11748991080 },
	face_weary = { head = 11714044513, lashes = 11714050380 },
	face_scarred = { head = 11715265417, lashes = 11715268504 },
	face_bearded = { head = 11709148634, lashes = 11709152004 },
	face_freckled = { head = 11702751287, lashes = 11702757409 },
	face_sharp = { head = 11702291006, lashes = 11702297008 },
} :: { [string]: { head: number, lashes: number } })

-- W10: the brow choices (Data/ClassLooks.BROWS id) -> the brows of a base body bundle, tinted with the hair colour.
BodyLooks.brows = forBoth({
	brows_1 = 11709883139, -- Dawson
	brows_2 = 11740066767, -- Jordan
	brows_3 = 11702755085, -- Harper
	brows_4 = 11715267394, -- Andi
	brows_5 = 11714047676, -- Rene
	brows_6 = 11709149939, -- Robin
} :: { [string]: number })

-- Hairstyle (Data/ClassLooks.HAIRS id) -> the free Roblox hair drawn for it; a hairstyle without an entry is drawn from
-- parts ("hair_shaved" is the bare head). Hair fixes 2026-10-31 (tester: "most hairstyles are poorly made"): the
-- modern / anime ones gave way to the plainer cuts of the same free pool, light textures wherever Roblox has one (they
-- keep their strands in every colour). Tones read off Studio screenshots (review 2026-10-31); a colour cast = adjust
-- the tone. Side Part - Black was the same mesh as hair_short and left (hair_swept -> hair_short).
-- Owner 2026-11-01, the block body: a layered hair wraps round the square head into a box, every hair here is a rigid
-- classic one (read off Studio screenshots on the block body).
BodyLooks.hairs = table.freeze({
	hair_short = { id = 62743701, light = false, tone = "#6B4426" }, -- Stylish Brown Hair (classic)
	hair_fringe = { id = 62234425, light = false, tone = "#5C3A21" }, -- Brown Hair (classic)
	hair_charmer = { id = 376548738, light = false, tone = "#7A3A22" }, -- Brown Charmer Hair (classic, red-brown)
	hair_slicked = { id = 376524487, light = false, tone = "#D8BE45" }, -- Blonde Spiked Hair (classic)
	hair_bob = { id = 323476364, light = false, tone = "#4E3324" }, -- Brown Scene Hair (classic)
	hair_long = { id = 13745548, light = false, tone = "#8A4A26" }, -- Cinnamon Hair (classic)
	hair_straight = { id = 376526888, light = false, tone = "#D8BE45" }, -- Straight Blonde Hair (classic, golden)
	hair_ponytail = { id = 26658141, light = false, tone = "#4A3224" }, -- Messy Hair (classic)
	hair_sidetail = { id = 376527350, light = false, tone = "#1E1F2A" }, -- Black Side Ponytail (classic, blue-black)
	hair_braid = { id = 2956239660, light = false, tone = "#C23A1C" }, -- Belle Of Belfast (red, braided crown)
	hair_bun = { id = 451220849, light = false, tone = "#E2A6DC" }, -- Lavender Updo (classic messy bun, pink)
} :: { [string]: Hair })

-- Owner 2026-12-08 night ("the character's look is better but still not it"): on the block head every hairstyle is the
-- face kit's own (tools/faces/hair_kit.py, Util/AvatarBuild kitHair) and takes any hair colour, so every hairstyle
-- offers the whole palette (Logic/CharacterLook.hairColors). The Roblox hairs above stay for a place whose face kit has
-- no hair yet; false = back to their textures' limits.
BodyLooks.kitHair = true

-- Owner 2026-12-16 (postac R02, the slim body B accepted): where body B (Util/BodyB, Data/OutfitsB) is worn. "outfits":
-- with the wardrobe outfits made on it (OutfitSpec.bodyB), once the body and the outfit are in the place; the older
-- outfits keep the block body their kits were fitted to. "off": never.
BodyLooks.BODY_B = "outfits" :: "outfits" | "off"

-- Owner 2026-12-08 night: the hairstyles modelled only in the face kit (no Roblox hair of their own) wear the Roblox hair
-- of a close one while the place's kit has no pieces of them (an older import); the creator offers them only once it
-- has (Util/AvatarBuild.hairAvailable).
BodyLooks.hairStandIn = table.freeze({
	hair_curls = "hair_fringe",
	hair_mane = "hair_long",
	hair_twinbraids = "hair_braid",
	hair_warrior = "hair_slicked",
} :: { [string]: string })

-- W10: build (Data/ClassLooks.BUILDS id) -> width and depth scale of the body (height and hitbox unchanged, within 5%).
-- Owner 2026-12-07: Logic/CharacterLook.normalize folds a build into the body notches (`sliders`), the creator sets
-- the body only.
BodyLooks.builds = table.freeze({
	build_slim = { width = 0.95, depth = 0.96 },
	build_medium = { width = 1, depth = 1 },
	build_strong = { width = 1.05, depth = 1.04 },
} :: { [string]: { width: number, depth: number } })

-- Owner 2026-12-07, the body editor (Roblox's own body sliders, the outfit keeps fitting): a look's body is a list of
-- notches (Logic/CharacterLook.body), each `min`..`max` (default -BODY_STEPS..BODY_STEPS); a two-sided notch n is a
-- scale of 1 + n x range / BODY_STEPS, a one-sided one (`min` = 0: body type, slenderness) the Roblox scale
-- n x range / BODY_STEPS. Order = the order of the stored code. `proportion` = slim <-> broad: width and depth
-- together. Owner 2026-12-08 ("the editor is too minimal, more height, thinness"): finer notches (20 a side), wider
-- ranges (height 15%, width and depth 20%: 1% a notch, so an old build folds in exactly; head 15%, proportion 15%)
-- and two Roblox shape scales: `bodyType` (BodyTypeScale: longer
-- limbs, a leaner frame) and `slender` (ProportionScale, with a body type only: slimmer still). Hitboxes, the nameplate
-- and the camera read the live body.
BodyLooks.BODY_STEPS = 20
export type Slider = { key: string, range: number, min: number?, max: number? }
BodyLooks.sliders = table.freeze({
	table.freeze({ key = "height", range = 0.15 }),
	table.freeze({ key = "width", range = 0.2 }),
	table.freeze({ key = "depth", range = 0.2 }),
	table.freeze({ key = "head", range = 0.15 }),
	table.freeze({ key = "proportion", range = 0.15 }),
	table.freeze({ key = "bodyType", range = 1, min = 0 }),
	table.freeze({ key = "slender", range = 1, min = 0 }),
} :: { Slider })
-- A body code from before 2026-12-08: five notches of -10..10 over these ranges (height, width, depth, head,
-- proportion); Logic/CharacterLook turns it into today's notches with the same scales (to the nearest notch).
BodyLooks.LEGACY_BODY = table.freeze({ steps = 10, ranges = table.freeze({ 0.08, 0.10, 0.10, 0.10, 0.05 }) })
-- The final width and depth (width x proportion, depth x proportion) stay inside these.
BodyLooks.limits = table.freeze({
	width = table.freeze({ 0.75, 1.3 }),
	depth = table.freeze({ 0.75, 1.3 }),
} :: { [string]: { number } })

-- One-click silhouettes of the creator (notches in the order of `sliders`).
BodyLooks.presets = table.freeze({
	table.freeze({ id = "body_slim", notches = table.freeze({ 3, -10, -8, 0, -8, 6, 12 }) }),
	table.freeze({ id = "body_average", notches = table.freeze({ 0, 0, 0, 0, 0, 0, 0 }) }),
	table.freeze({ id = "body_broad", notches = table.freeze({ 0, 12, 8, 0, 8, 0, 0 }) }),
	table.freeze({ id = "body_tall", notches = table.freeze({ 16, -3, -3, -4, 0, 8, 4 }) }),
	table.freeze({ id = "body_stocky", notches = table.freeze({ -14, 10, 12, 4, 8, 0, 0 }) }),
	table.freeze({ id = "body_heroic", notches = table.freeze({ 10, 8, 4, -4, 4, 14, 0 }) }),
} :: { { id: string, notches: { number } } })

-- W10: face paint (Data/ClassLooks.PAINTS id) -> image of a decal on the front of the head (white on transparent,
-- tinted with the paint colour; art/paint, tools/paint/make_paints.py, uploaded through Studio MCP); 0 = no image
-- (nothing drawn). Owner 2026-12-08: with the face kit (Data/FaceKit) the paint lies on the face mask under the face;
-- the four paints drawn from parts until 2026-12-08 (Data/FaceParts.PAINT_SHAPES) are images too, drawn from parts
-- only while their image is 0. Since 2026-12-08 every image is laid out for the block faces on the face mask (art/face,
-- tools/faces/make_face_art.py; the W10 ones in art/paint were laid out for the dynamic head).
BodyLooks.paints = table.freeze({
	-- 2026-12-23: painted for the sculpted head (art/zespol/kreator/malunki, tools/postac/glowa/malunki.py)
	paint_freckles = 112282326311420,
	paint_stripes = 114467035442000,
	paint_rune = 93785335777191,
	paint_tribal = 105775823901432,
	paint_ash = 85723075725391,
	paint_band = 135324554211227,
	paint_cheeks = 125291106900253,
	paint_chin = 120045187474958,
	paint_half = 107852174254668,
} :: { [string]: number })

-- ReplicatedStorage folder the server fills (W10) with the look parts the client previews need and the server puts on:
-- `hair_<id>` / `brows_<id>` / `lashes_<face>` accessories and `head_<face>` heads.
BodyLooks.PARTS_FOLDER = "VaelthornLookParts"

export type Style = {
	id: string,
	scales: { [string]: number },
	blocky: boolean, -- the classic block R15 (no body parts, no dynamic head): a decal face, classic shirts and pants show
	face: number, -- the decal face of a blocky body (the one tried in Studio 2026-11-01)
}

-- Owner 2026-11-01, after trying the styles in Studio: every character and the creator's mannequin wear the classic
-- block R15 (BodyLooks.parts, the dynamic heads and `scales` above are what a character wore before, kept for the
-- previews of old saves until the creator is rebuilt on it).
-- Owner 2026-11-01: the faces on the block head (Data/ClassLooks.FACES id -> its image). The engine ignores a
-- description's Face on the block head (a dynamic one, its own eyes and mouth), so Util/AvatarBuild clears the head's
-- texture and shows the image on the face kit's mask (or, without the kit, on a sheet before the head).
-- Owner 2026-12-08 ("the character's look is better but still not it"): our own faces in one serious style instead of
-- the classic Roblox ones (Smile, Chill, Stitchface...): art/face/face_<id>.png, drawn by tools/faces/make_faces.py in
-- the mask's frame (eyes, nose and mouth where the face kit's anchors are, so `faceLayout` stays empty), uploaded
-- through Studio MCP. The classic ones were 144080495, 7074749, 7317606, 7131482, 8329438, 83017053, 7699086, 31117192.
BodyLooks.blockFaces = forBoth({
	face_calm = 103823761026098,
	face_stern = 95358783327450,
	face_young = 78376590377486,
	face_weary = 115284237231981,
	face_scarred = 78917813716802,
	face_bearded = 113348804467997, -- redrawn without the stubble 2026-12-08 (uploaded 12-09)
	face_freckled = 92705744727183,
	face_sharp = 82152652777273,
} :: { [string]: number })

-- Owner 2026-12-08: each face's iris image (art/face/iris_<id>.png: white irises on transparent, with darker streaks
-- and a rim), laid under the face image (which leaves the irises see-through) and tinted with the look's eye colour
-- (Data/ClassLooks.EYE_COLORS). 0 = none (a face drawn with its own irises).
BodyLooks.irises = forBoth({
	face_calm = 118388010492043,
	face_stern = 75744352745978,
	face_young = 81790984978608,
	face_weary = 140625433342628,
	face_scarred = 78404899446462,
	face_bearded = 116032186974435, -- redrawn 2026-12-08 (uploaded 12-09)
	face_freckled = 91112808687178,
	face_sharp = 136499423401705,
} :: { [string]: number })

-- Owner 2026-12-08 review: the light accents laid over every face on a dark skin (art/face/face_light.png, drawn by
-- tools/faces/make_faces.py on the same anchors as the faces; Data/FaceKit.lightWeight says how much). 0 = none.
BodyLooks.faceLight = 86133227064934 -- uploaded 2026-12-09

-- Owner 2026-12-08: where each block face draws its features, as a vertical shift in studs (head of 1.2, + up) from
-- the place the face kit was modelled for (tools/faces/face_kit.py: eyes 0.09, mouth -0.16, brows 0.21 over the
-- head's centre): moustaches follow the mouth, the eyepatch and the monocle the eyes, the brows their own line.
-- `brows = false`: the face draws its own brows (the brow choice is not worn on it). Missing = 0 everywhere.
export type FaceLayout = { eyes: number?, mouth: number?, brows: (number | boolean)? }
BodyLooks.faceLayout = forBoth({
	face_calm = {},
	face_stern = {},
	face_young = {},
	face_weary = {},
	face_scarred = {},
	face_bearded = {},
	face_freckled = {},
	face_sharp = {},
} :: { [string]: FaceLayout })

local BLOCKY: Style = table.freeze({
	id = "blocky",
	scales = table.freeze({ height = 1, width = 1, depth = 1, head = 1, bodyType = 0, proportion = 0 }),
	blocky = true,
	face = 86487700,
})

function BodyLooks.current(): Style
	return BLOCKY
end

return table.freeze(BodyLooks)
