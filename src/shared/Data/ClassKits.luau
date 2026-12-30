--!strict
-- Owner 2026-12-07: class outfits modelled in Blender (Graphics/blender/stroje_klas.blend) and imported as one Model
-- per kit into ReplicatedStorage.Assets.ClassLooks.<kit> (GLB from Downloads/do_wgrania/stroje). A look whose outfit
-- names a kit (Data/ClassLooks `kit`) wears it instead of its procedural garments and their catalog pieces, as soon as
-- the model is in the place; until then nothing changes. Pieces and their parts: Data/ClassKitPieces (generated).
-- The kit was modelled on the block R15 figure below (Roblox axes, the root at the origin) with three markers:
-- `<name>__ref` (a 1-stud cube at the origin), `<name>__up` (2 studs up) and `<name>__fwd` (2 studs forward), so
-- the import's scale and axes do not matter (Util/AvatarBuild.placeKit).

export type Role = {
	from: string?, -- colour role of the outfit (ClassLooks.Colors key); nil = `hex`
	hex: string?,
	shade: number?, -- -1..1: towards black / white
	material: string, -- Enum.Material name
}

local LayeredKitSway = require("./LayeredKitSway")

local ClassKits = {}

-- Colour roles of the kit pieces: they follow the outfit's colours (and its dye), metal stays metal.
ClassKits.ROLES = table.freeze({
	metal = { from = "metal", material = "Metal" },
	steel = { from = "metal", shade = 0.3, material = "Metal" },
	dark = { from = "metal", shade = -0.55, material = "Metal" },
	-- owner 2026-12-11 ("the same outfits 1:1 in the same colours"): two outfits on one kit differed only in a few
	-- small pieces while the gilding (the most pieces of many kits) was the same gold; an outfit may give its own
	-- (its colours' `gilt`)
	gold = { from = "gilt", hex = "#C9A04A", material = "Metal" },
	gem = { from = "trim", shade = 0.15, material = "Glass" },
	leather = { from = "leather", material = "Leather" },
	darkleather = { from = "leather", shade = -0.4, material = "Leather" },
	cloth = { from = "trim", material = "Fabric" },
	cloth2 = { from = "main", material = "Fabric" },
	cloth3 = { from = "second", material = "Fabric" },
	-- the inside of a robe, in its shadow (tools/kits/parts_kit.py: the caps under the leg tubes)
	lining = { from = "main", shade = -0.45, material = "Fabric" },
	fur = { hex = "#7A6650", material = "Fabric" },
	furdark = { hex = "#5A4A3B", material = "Fabric" },
	furlight = { hex = "#968469", material = "Fabric" },
	wood = { hex = "#6B4A2B", material = "Wood" },
	-- owner 2026-12-12 (the pattern sheet's ermine stoles and fur trims): a light fur in the outfit's `fur` colour
	-- (ClassLooks.Colors), white when it has none, and its shaded under layer
	ermine = { from = "fur", hex = "#EEE9E0", material = "Fabric" },
	erminedark = { from = "fur", hex = "#EEE9E0", shade = -0.22, material = "Fabric" },
} :: { [string]: Role })

-- Where each part of the block R15 figure stood in Blender (studs from the root, Util/AvatarBuild BLOCK_PARTS) and its
-- size: a piece keeps its place on its part and grows with the part (the creator's build).
ClassKits.REST = table.freeze({
	Head = { at = { 0, 1.85, 0 }, size = { 1.2, 1.2, 1.2 } },
	UpperTorso = { at = { 0, 0.45, 0 }, size = { 2, 1.6, 1 } },
	LowerTorso = { at = { 0, -0.55, 0 }, size = { 2, 0.4, 1 } },
	LeftUpperArm = { at = { -1.5, 0.66, 0 }, size = { 1, 1.17, 1 } },
	RightUpperArm = { at = { 1.5, 0.66, 0 }, size = { 1, 1.17, 1 } },
	LeftLowerArm = { at = { -1.5, -0.45, 0 }, size = { 1, 1.05, 1 } },
	RightLowerArm = { at = { 1.5, -0.45, 0 }, size = { 1, 1.05, 1 } },
	LeftHand = { at = { -1.5, -1.12, 0 }, size = { 1, 0.3, 1 } },
	RightHand = { at = { 1.5, -1.12, 0 }, size = { 1, 0.3, 1 } },
	LeftUpperLeg = { at = { -0.5, -1.35, 0 }, size = { 1, 1.2, 1 } },
	RightUpperLeg = { at = { 0.5, -1.35, 0 }, size = { 1, 1.2, 1 } },
	LeftLowerLeg = { at = { -0.5, -2.55, 0 }, size = { 1, 1.2, 1 } },
	RightLowerLeg = { at = { 0.5, -2.55, 0 }, size = { 1, 1.2, 1 } },
	LeftFoot = { at = { -0.5, -3.3, 0 }, size = { 1, 0.3, 1 } },
	RightFoot = { at = { 0.5, -3.3, 0 }, size = { 1, 0.3, 1 } },
} :: { [string]: { at: { number }, size: { number } } })

-- Pieces that swing with the character's motion (Controllers/ClothController, Logic/ClothSway): the hinge in the kit's
-- frame (studs from the root, like REST), `back` = hangs behind the body (swings out backwards when running), `front` =
-- hangs in front (pushed back gently), `amp` scales the swing. Pieces of one panel share one hinge.
-- `folds` (owner 2026-12-09, Studio round 9: the tabards and stoles swung "like a stiff plank", the capes stood off the
-- back like boards): the heights (kit frame, top to bottom) where the panel bends. tools/kits/fold_parts.py cuts its
-- pieces there into the parts kit's group fold_<kit> (pieces fold_<kit>-<piece>_<k>, ClassKitPieces giving each
-- segment below a fold the fold's {y, z}); a kit whose fold group is imported wears the segments, each swinging round
-- its fold from the end of the one above (Controllers/ClothController, Logic/ClothSway.chain).
-- `face` (2026-12-12, owner: the layered outfits' capes stood off the back like boards): the z (kit frame) of the top
-- segment's face below the hinge, for a panel whose top lies forward over the shoulders (its box reaches the neck, so
-- its face would be taken inside the torso and the panel always pushed out; Util/AvatarBuild.wearKitPiece).
export type Sway = { hinge: { number }, side: string, amp: number, folds: { number }?, face: number? }
local function sway(hinge: { number }, side: string, amp: number, folds: { number }?, face: number?): Sway
	return { hinge = hinge, side = side, amp = amp, folds = folds, face = face }
end
-- the knee (the block leg's knee at -1.95): a front panel bends over a thigh coming up and hangs from the knee
local KNEE = { -1.95 }
-- a long gown or scapular: at the knee and over the shin
local SHIN = { -1.9, -2.6 }
-- a cape from the shoulders: at the hips and at the thighs, so it curves out behind a runner
local CAPE_FOLDS = { -0.45, -1.65 }
local CAPE = sway({ 0, 1.28, 0.76 }, "back", 1, CAPE_FOLDS)
local TABARD_F = sway({ 0, -0.55, -0.89 }, "front", 0.8, KNEE)
local TABARD_B = sway({ 0, -0.55, 0.89 }, "back", 0.8, KNEE)
local STOLE_R = sway({ 0.38, -0.4, -0.75 }, "front", 0.7, KNEE)
local STOLE_L = sway({ -0.38, -0.4, -0.75 }, "front", 0.7, KNEE)
local HOOD = sway({ 0, 1.55, 0.74 }, "back", 0.35)
local PHOOD = sway({ 0, 1.6, 1.0 }, "back", 0.35)
local TEMPLAR_F = sway({ 0, -0.55, -0.8 }, "front", 0.8, KNEE)
local TEMPLAR_B = sway({ 0, -0.55, 0.8 }, "back", 0.8, KNEE)
local TCAPE = sway({ 0, 1.36, 0.94 }, "back", 1, { -0.3 })
local COAT_F = sway({ 0, -0.35, -0.8 }, "front", 0.7, KNEE)
local COAT_B = sway({ 0, -0.35, 0.8 }, "back", 0.8, KNEE)
local SHOOD = sway({ 0, 1.7, 0.84 }, "back", 0.35)
local SCARF = sway({ 0.35, 1.35, 0.7 }, "back", 0.9)
local GOWN_B = sway({ 0, -0.35, 0.78 }, "back", 0.8, SHIN)
local GOWN_F = sway({ 0, -0.35, -0.78 }, "front", 0.6, SHIN)
local NPC_APRON = sway({ 0, -0.4, -0.76 }, "front", 0.5, KNEE)
local NPC_SKIRT_F = sway({ 0, -0.3, -0.66 }, "front", 0.5)
local NPC_SKIRT_B = sway({ 0, -0.3, 0.66 }, "back", 0.6)
local NPC_SCAP_F = sway({ 0, -0.4, -0.78 }, "front", 0.7, SHIN)
local NPC_SCAP_B = sway({ 0, -0.4, 0.78 }, "back", 0.8, SHIN)
local NPC_CAPE = sway({ -0.65, 1.4, 0.8 }, "back", 1, { -0.3 })
local NPC_SASH = sway({ -0.62, -0.6, -0.82 }, "front", 1)
local NPC_TAILS = sway({ 0, 2.0, 0.72 }, "back", 0.6)
local CORD = sway({ 0.57, -0.6, -0.72 }, "front", 1)
local MAIL_F = sway({ 0, -0.55, -0.74 }, "front", 0.8)
local MAIL_B = sway({ 0, -0.55, 0.74 }, "back", 0.8)
local KNIGHT_F = sway({ 0, -0.45, -0.86 }, "front", 0.8, KNEE)
-- owner 2026-12-12 (the outfits of the pattern sheet): the swinging panels of the layered outfits' kits (capes, coat
-- tails, tabards; generated by tools/layered/build.py into Data/LayeredKitSway) join the table
local function withLayered(base: { [string]: Sway }): { [string]: Sway }
	local out = table.clone(base)
	for name, entry in LayeredKitSway do
		out[name] = sway(entry.hinge, entry.side, entry.amp, if #entry.folds > 0 then entry.folds else nil, entry.face)
	end
	return table.freeze(out)
end
ClassKits.SWAY = withLayered({
	wm_tabard_f = MAIL_F,
	wm_tabard_hem_f = MAIL_F,
	wm_tabard_f_det = MAIL_F,
	wm_tabard_b = MAIL_B,
	wm_tabard_hem_b = MAIL_B,
	wm_tabard_b_det = MAIL_B,
	w_cape = CAPE,
	w_cape_hem = CAPE,
	w_cape_det = CAPE,
	wd_cape = CAPE,
	wd_cape_hem = CAPE,
	wd_cape_det_gold = CAPE,
	wd_cape_det_cloth = CAPE,
	m_tabard_f = TABARD_F,
	m_tabard_f_hem = TABARD_F,
	m_tabard_f_det_gold = TABARD_F,
	m_tabard_f_det_gem = TABARD_F,
	m_tabard_b = TABARD_B,
	m_tabard_b_hem = TABARD_B,
	m_tabard_b_det_gold = TABARD_B,
	m_tabard_b_det_gem = TABARD_B,
	m_sash_tail = sway({ 0.35, -0.6, -0.74 }, "front", 1),
	c_stole_lo_R = STOLE_R,
	c_stole_end_R = STOLE_R,
	c_stole_sun_R = STOLE_R,
	c_stole_lo_det_R = STOLE_R,
	c_stole_lo_L = STOLE_L,
	c_stole_end_L = STOLE_L,
	c_stole_sun_L = STOLE_L,
	c_stole_lo_det_L = STOLE_L,
	c_cord1 = CORD,
	c_cord2 = CORD,
	c_hood_back = HOOD,
	ct_tabard_f = TEMPLAR_F,
	ct_tabard_f_det = TEMPLAR_F,
	ct_tabard_b = TEMPLAR_B,
	ct_tabard_b_det = TEMPLAR_B,
	ct_cape = TCAPE,
	ct_cape_det_gold = TCAPE,
	ct_cape_det_gem = TCAPE,
	cp_cord1 = CORD,
	cp_cord2 = CORD,
	cp_hood = PHOOD,
	cp_hood_det = PHOOD,
	-- the parts kit's pilgrim hood (tools/kits/parts_kit.py), lying on the cape from the nape
	["mantle_pilgrim-hood"] = sway({ 0, 1.42, 0.7 }, "back", 0.3),
	-- the scholar's stole fringes, from the stole's ends
	["stole_scholar-tassel_L"] = sway({ -0.335, -0.3, -0.77 }, "front", 1),
	["stole_scholar-tassel_R"] = sway({ 0.335, -0.3, -0.77 }, "front", 1),
	c_hood_back_det_gold = HOOD,
	c_hood_back_det_gem = HOOD,
	h_skirt_f = sway({ 0, -0.3, -0.67 }, "front", 0.5),
	h_skirt_b = sway({ 0, -0.3, 0.67 }, "back", 0.6),
	hs_tail_fR = COAT_F,
	hs_tail_fR_det = COAT_F,
	hs_tail_fL = COAT_F,
	hs_tail_fL_det = COAT_F,
	hs_tail_bR = COAT_B,
	hs_tail_bR_det = COAT_B,
	hs_tail_bL = COAT_B,
	hs_tail_bL_det = COAT_B,
	hs_hood = SHOOD,
	hs_scarf_tail = SCARF,
	hs_scarf_fringe = SCARF,
	ms_sash_tail = sway({ 0.35, -0.6, -0.74 }, "front", 1),
	ms_gown_b = GOWN_B,
	ms_gown_b_det = GOWN_B,
	ms_gown_fR = GOWN_F,
	ms_gown_fR_det = GOWN_F,
	ms_gown_fL = GOWN_F,
	ms_gown_fL_det = GOWN_F,
	ma_sash_tail = sway({ 0.35, -0.6, -0.74 }, "front", 1),
	ma_tabard_f = TABARD_F,
	ma_tabard_f_hem = TABARD_F,
	ma_tabard_b = TABARD_B,
	ma_tabard_b_hem = TABARD_B,
	ma_tabard_f_det_gold = TABARD_F,
	ma_tabard_f_det_gem = TABARD_F,
	ma_tabard_b_det_gold = TABARD_B,
	ma_tabard_b_det_gem = TABARD_B,
	ng_tabard_f = MAIL_F,
	ng_tabard_hem_f = MAIL_F,
	ng_tabard_f_det_gold = MAIL_F,
	ng_tabard_f_det_dark = MAIL_F,
	ng_tabard_b = MAIL_B,
	ng_tabard_hem_b = MAIL_B,
	ng_tabard_b_det_gold = MAIL_B,
	ng_tabard_b_det_dark = MAIL_B,
	nm_tail_fR = COAT_F,
	nm_tail_fR_det_cloth = COAT_F,
	nm_tail_fR_det_fur = COAT_F,
	nm_tail_fL = COAT_F,
	nm_tail_fL_det_cloth = COAT_F,
	nm_tail_fL_det_fur = COAT_F,
	nm_tail_b = COAT_B,
	nm_tail_b_det = COAT_B,
	nm_sash_end = NPC_SASH,
	nm_sash_fringe = NPC_SASH,
	nn_cape = NPC_CAPE,
	nn_cape_det = NPC_CAPE,
	nsm_apron = NPC_APRON,
	nsm_apron_det = NPC_APRON,
	nd_apron = NPC_APRON,
	nd_apron_det = NPC_APRON,
	nsm_knottails = NPC_TAILS,
	nd_coifflap = NPC_TAILS,
	nw_tskirt_f = NPC_SKIRT_F,
	nw_tskirt_f_det = NPC_SKIRT_F,
	nw_tskirt_b = NPC_SKIRT_B,
	nw_tskirt_b_det = NPC_SKIRT_B,
	nmo_scap_f = NPC_SCAP_F,
	nmo_scap_f_det = NPC_SCAP_F,
	nmo_scap_b = NPC_SCAP_B,
	nmo_scap_b_det = NPC_SCAP_B,
	nmo_cord1 = CORD,
	nmo_cord2 = CORD,
	nsh_sash_tail = sway({ 0.35, -0.6, -0.74 }, "front", 1),
	hf_skirt_f = sway({ 0, -0.3, -0.67 }, "front", 0.5),
	hf_skirtfur_f = sway({ 0, -0.3, -0.67 }, "front", 0.5),
	hf_skirt_b = sway({ 0, -0.3, 0.67 }, "back", 0.6),
	hf_skirtfur_b = sway({ 0, -0.3, 0.67 }, "back", 0.6),
	-- owner 2026-12-07: the shop kits
	wk_cape = CAPE,
	wk_cape_hem = CAPE,
	wk_cape_det = CAPE,
	wk_tabard_f = KNIGHT_F,
	wk_tabard_f_det = KNIGHT_F,
	cw_tabard_f = TEMPLAR_F,
	cw_tabard_f_det = TEMPLAR_F,
	cw_tabard_b = TEMPLAR_B,
	cw_tabard_b_det = TEMPLAR_B,
	hx_halfcape = NPC_CAPE,
	hx_halfcape_det = NPC_CAPE,
	hx_scarf_tail = SCARF,
	hx_scarf_fringe = SCARF,
	mw_cape = CAPE,
	mw_tabard_f = TABARD_F,
	mw_tabard_f_hem = TABARD_F,
	mw_tabard_f_det_gold = TABARD_F,
	mw_tabard_f_det_gem = TABARD_F,
	mw_tabard_b = TABARD_B,
	mw_tabard_b_hem = TABARD_B,
	mw_tabard_b_det_gold = TABARD_B,
	mw_tabard_b_det_gem = TABARD_B,
	mw_sash_tail = sway({ 0.35, -0.6, -0.74 }, "front", 1),
	md_tabard_f = TABARD_F,
	md_tabard_f_hem = TABARD_F,
	md_tabard_f_det_gold = TABARD_F,
	md_tabard_f_det_gem = TABARD_F,
	md_tabard_b = TABARD_B,
	md_tabard_b_hem = TABARD_B,
	md_tabard_b_det_gold = TABARD_B,
	md_tabard_b_det_gem = TABARD_B,
	md_sash_tail = sway({ 0.35, -0.6, -0.74 }, "front", 1),
} :: { [string]: Sway })

-- Studio review 2026-12-09: a piece worn in another colour role than its kit's export gives it (until the kit is
-- exported again with it): the mail's rows of rings took the outfit's metal over the lighter steel of the mail and read
-- as a striped sailor's shirt (now one steel, the rows only in relief); the shadow hunter's gold buckle read as a
-- yellow square at the crotch.
ClassKits.RECOLOR = table.freeze({
	wm_mailrows = "steel",
	wm_skirtrows_L = "steel",
	wm_skirtrows_R = "steel",
	wm_sleeverows_L = "steel",
	wm_sleeverows_R = "steel",
	hs_buckle = "metal",
} :: { [string]: string })

-- Owner's review 2026-12-08 ("the NPCs' hats cover their eyes"), measured in Studio 2026-12-09: the brims of these
-- kits' hats sat 0.06-0.12 studs over the face's centre, on the eye line. Every Head piece of the kit is worn this many
-- studs higher (on the standard head; it grows with the head), the brim above the brows. The second Studio check
-- (eye rays at +0.06..+0.18 over the face's centre): the guard's helmet brim reached down to -0.10, the healer's coif
-- edge (npc_dress) to +0.09, the noble's beret to -0.06 on one side, the smith's scarf band to +0.13.
ClassKits.HAT_LIFT = table.freeze({
	npc_worker = 0.26,
	npc_merchant = 0.24,
	npc_guard = 0.26,
	npc_noble = 0.2,
	npc_dress = 0.16,
	npc_smith = 0.13,
} :: { [string]: number })

-- 2026-12-29 (the owner's screenshot of Dorgan): the smith's scarf is open on top and the scalp showed through. A flat
-- dome in the piece's colour closes it: `size` and `up` (its centre over the piece's) as shares of the piece's size.
export type Cap = { size: { number }, up: number }
ClassKits.CAP = table.freeze({
	nsm_scarf = { size = { 0.565, 0.36, 0.565 }, up = 0.3 },
} :: { [string]: Cap })

-- 2026-12-30 (Farmer Bartosz bald at the back under his straw hat): the kits whose headwear is a hat, a beret, a coif or
-- a scarf over an open nape. The sculpted head keeps its hairstyle under them (every one but the bun fits inside the
-- crown, measured in Studio); a helmet with a mail coif and a hood still hide it.
ClassKits.HAIR_UNDER = table.freeze({
	npc_worker = true,
	npc_merchant = true,
	npc_noble = true,
	npc_dress = true,
	npc_smith = true,
} :: { [string]: boolean })
-- The hairstyles worn as another one under those: they would stick out of the crown.
ClassKits.HAIR_UNDER_SWAP = table.freeze({
	hair_bun = "hair_bob",
	hair_k_chignon = "hair_k_bob",
	hair_k_highpony = "hair_k_lowpony",
} :: { [string]: string })

ClassKits.MARKERS = table.freeze({ ref = "__ref", up = "__up", fwd = "__fwd" })

-- Studio review 2026-12-09 ("the collar covers the mouth and the face is drawn on it"): pieces worn lower than
-- modelled. Measured on the kit models, their highest point in front of the face stood 1.56-1.77 studs over the root
-- (the mouth at 1.69, the chin's mark under it); `drop` moves the piece down by so many studs, `squash` keeps that
-- share of its height from its bottom, both on the standard body (they grow with the part). The pieces of one garment
-- move together (a mantle with its trim, studs and clasp). Front tops after: about 1.48-1.5.
-- Later in the same review, pieces that hung off what they belong to: `nudge` moves a piece by so many studs along the
-- kit's axes (x to the right, y up, z backwards), `depth` keeps that share of its depth front to back, its end nearer
-- the body where it was.
export type Fit = { drop: number?, squash: number?, nudge: { number }?, depth: number? }
ClassKits.FIT = table.freeze({
	-- the shadow hunter's high collar (1.77)
	hs_collar = { drop = 0.27 },
	-- the dark warrior's gorget spikes (1.67): shorter spikes on the same gorget
	wd_gspikes = { squash = 0.4 },
	-- the cowls of the cleric and the monk (1.60)
	c_cowl = { drop = 0.11 },
	nmo_cowl = { drop = 0.11 },
	-- the pilgrim's mantle (1.64; it lies over the arms too, so less)
	cp_mantle = { drop = 0.09 },
	cp_mantle_studs = { drop = 0.09 },
	cp_mantle_trim = { drop = 0.09 },
	cp_mclasp = { drop = 0.09 },
	-- the pilgrim's satchel strap rose to 1.59 over the right shoulder; under the parts kit's cape (its top 1.38..1.44)
	-- it keeps 0.885 of its height, the satchel end at the hip where it was
	cp_strap = { squash = 0.885 },
	cp_strapbuckle = { squash = 0.885 },
	-- the noble's collar (1.62)
	nn_collar = { drop = 0.12 },
	nn_collartrim = { drop = 0.12 },
	-- the warlock's hip chains hung 0.12 in front of the sash they hang from (its front at z -0.72); Studio round 8:
	-- the torn strips of the parts kit (tatters_warlock) lie on the thighs' tubes under them, the chains on the strips
	mw_chains = { nudge = { 0, 0, 0.07 } },
	mw_chainlinks = { nudge = { 0, 0, 0.07 } },
	-- and the book (left hip) and the vials (right hip) over the strips instead of through them, the sash's tail in
	-- front of them
	mw_book = { nudge = { -0.12, 0, 0 } },
	mw_book_gem = { nudge = { -0.12, 0, 0 } },
	mw_book_pages = { nudge = { -0.12, 0, 0 } },
	mw_bookcaps = { nudge = { -0.12, 0, 0 } },
	mw_bookchain = { nudge = { -0.12, 0, 0 } },
	mw_bookstrap = { nudge = { -0.12, 0, 0 } },
	mw_vials = { nudge = { 0.12, 0, 0 } },
	mw_vialnecks = { nudge = { 0.12, 0, 0 } },
	mw_vialcorks = { nudge = { 0.12, 0, 0 } },
	mw_vialstraps = { nudge = { 0.12, 0, 0 } },
	mw_sash_tail = { nudge = { 0, 0, -0.04 } },
	-- the arcane mage's halo stood half a stud off the back (z 1.15 behind a back at 0.66), held by a long strut;
	-- Studio round 8: 0.25 nearer, its runes (z 1.08..1.22) touched the high collar's back (0.85): 0.2 nearer
	ma_halo = { nudge = { 0, 0, -0.2 } },
	ma_halorunes = { nudge = { 0, 0, -0.2 } },
	ma_halostrut = { depth = 0.63 },
} :: { [string]: Fit })

-- Owner 2026-12-08 ("the outfits are nice though they glitch too, not all are nice"), Studio review 2026-12-09 (the
-- fur collars of the wolf pelt and the berserker stood up to the mouth and the face was drawn on the fur): pieces worn
-- from the shared parts kit (ReplicatedStorage.Assets.ClassLooks.kit_parts, modelled by tools/kits/parts_kit.py, its
-- pieces named `<group>-<part>`) instead of some of a kit's own: the kit's `hide` pieces are left out and the parts'
-- `add` groups worn. Only once the parts model is in the place with every listed group; until then the kit as modelled.
ClassKits.PARTS = "kit_parts"
export type Patch = { add: { string }, hide: { string } }
ClassKits.PATCH = table.freeze({
	-- the wolf pelt: a mantle open at the throat and low under the chin, fur over the pauldrons (on the arms, so they
	-- swing with them), a thong with a toggle across the throat instead of the old fur's toggle, the quiver free
	kit_hunter_fur = {
		add = { "fur_wolf" },
		hide = { "hf_fur1", "hf_fur2", "hf_fur3", "hf_furtips", "hf_toggle", "hf_thong" },
	},
	-- the chainmail warrior's fur collar was a flat, even band: a ring of fur clumps like the others, low in front
	kit_warrior_mail = { add = { "fur_mail" }, hide = { "wm_furcollar", "wm_furtufts" } },
	-- Studio review 2026-12-09 (the robes part like trousers in a stride, a dark crease between the legs, the druid's
	-- "hole", the scholar's dark diamond): the kits model a robe's skirt as a tube round each leg, so these wear a robe
	-- core between them (the skirt's middle on the LowerTorso, in line with the legs' hem, piping and underskirt) and a
	-- lining in the tubes' open ends (under the hem, at the knee), seen when a stride lifts them
	kit_cleric = { add = { "robe_cleric" }, hide = {} },
	-- the pilgrim's mantle rose round the lower head like a plate the head sat on, and its hood was a flat board: a
	-- shoulder cape to the elbows (lining, hem band with studs, a buttoned placket, a clasp at the throat) with the
	-- hood thrown back over it (a rolled rim round the neck, the hood lying down the back); the shoulder pads and the
	-- pendant it covers are left out
	kit_cleric_pilgrim = {
		add = { "robe_cleric", "mantle_pilgrim" },
		hide = {
			"cp_mantle",
			"cp_mantle_trim",
			"cp_mantle_studs",
			"cp_mclasp",
			"cp_hood",
			"cp_hood_det",
			"cp_shoulder_L",
			"cp_shoulder_R",
			"cp_shclasp_gem_L",
			"cp_shclasp_gem_R",
			"cp_shclasp_gold_L",
			"cp_shclasp_gold_R",
			"cp_pendant",
			"cp_pendant_g",
			"cp_pendant_w",
		},
	},
	kit_cleric_templar = { add = { "robe_cleric" }, hide = {} },
	kit_cleric_warden = { add = { "robe_cleric" }, hide = {} },
	npc_dress = { add = { "robe_plain" }, hide = {} },
	npc_monk = { add = { "robe_plain" }, hide = {} },
	kit_mage = { add = { "robe_mage" }, hide = {} },
	kit_mage_arcane = { add = { "robe_mage" }, hide = {} },
	kit_mage_druid = { add = { "robe_mage" }, hide = {} },
	-- the scholar's stole was two flat boards 0.15 off the chest, through the brooch and the pocket, and the scroll case
	-- crossed its own strap on the back (an X): a stole round the back of the neck lying on the chest (gold piping,
	-- stars, fringes) and the case upright on the left of the back on its own strap; the brooch the stole covers is
	-- left out
	kit_mage_scholar = {
		add = { "robe_mage", "stole_scholar" },
		hide = {
			"ms_stoleL",
			"ms_stoleR",
			"ms_stolestarL",
			"ms_stolestarR",
			"ms_tasselL",
			"ms_tasselR",
			"ms_brooch",
			"ms_brooch_gem",
			"ms_scrollcase",
			"ms_scrollcaps_gold",
			"ms_scrollstrap",
		},
	},
	-- the warlock: torn strips in two layers on the thighs' robe tubes, moving with the legs, instead of ten flat sticks
	-- rigid on the hips (half inside the sleeves, the forward leg passing through them; Studio round 8)
	kit_mage_warlock = { add = { "robe_mage", "tatters_warlock" }, hide = { "mw_tatters_cloth2", "mw_tatters_cloth3" } },
	npc_shaman = { add = { "robe_mage" }, hide = {} },
} :: { [string]: Patch })

return table.freeze(ClassKits)
