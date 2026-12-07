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

local ClassKits = {}

-- Colour roles of the kit pieces: they follow the outfit's colours (and its dye), metal stays metal.
ClassKits.ROLES = table.freeze({
	metal = { from = "metal", material = "Metal" },
	steel = { from = "metal", shade = 0.3, material = "Metal" },
	dark = { from = "metal", shade = -0.55, material = "Metal" },
	gold = { hex = "#C9A04A", material = "Metal" },
	gem = { from = "trim", shade = 0.15, material = "Glass" },
	leather = { from = "leather", material = "Leather" },
	darkleather = { from = "leather", shade = -0.4, material = "Leather" },
	cloth = { from = "trim", material = "Fabric" },
	cloth2 = { from = "main", material = "Fabric" },
	cloth3 = { from = "second", material = "Fabric" },
	fur = { hex = "#7A6650", material = "Fabric" },
	wood = { hex = "#6B4A2B", material = "Wood" },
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
export type Sway = { hinge: { number }, side: string, amp: number }
local function sway(hinge: { number }, side: string, amp: number): Sway
	return { hinge = hinge, side = side, amp = amp }
end
local CAPE = sway({ 0, 1.28, 0.76 }, "back", 1)
local TABARD_F = sway({ 0, -0.55, -0.89 }, "front", 0.8)
local TABARD_B = sway({ 0, -0.55, 0.89 }, "back", 0.8)
local STOLE_R = sway({ 0.38, -0.4, -0.75 }, "front", 0.7)
local STOLE_L = sway({ -0.38, -0.4, -0.75 }, "front", 0.7)
local HOOD = sway({ 0, 1.55, 0.74 }, "back", 0.35)
local CORD = sway({ 0.57, -0.6, -0.72 }, "front", 1)
ClassKits.SWAY = table.freeze({
	w_cape = CAPE,
	w_cape_hem = CAPE,
	w_cape_det = CAPE,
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
	c_hood_back_det_gold = HOOD,
	c_hood_back_det_gem = HOOD,
	h_skirt_f = sway({ 0, -0.3, -0.67 }, "front", 0.5),
	h_skirt_b = sway({ 0, -0.3, 0.67 }, "back", 0.6),
} :: { [string]: Sway })

ClassKits.MARKERS = table.freeze({ ref = "__ref", up = "__up", fwd = "__fwd" })

return table.freeze(ClassKits)
