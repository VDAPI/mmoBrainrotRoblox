--!strict
-- Owner 2026-12-08 ("customising the look doesn't work: things don't sit on the face, beards are weird little
-- squares"): the face kit, every beard, head detail and the face masks modelled in Blender on the block head
-- (tools/faces/face_kit.py) and imported as one Model, ReplicatedStorage.Assets.FaceLooks.face_kit (GLB through
-- Import 3D, tools/studio/sort_imports.luau). Util/AvatarBuild wears the pieces of the look's beard and detail on the
-- head, and the face, the paint and the brows as decals on the masks (sheets that follow the curve of the head). Until
-- the model is in the place the old part-drawn look stays (Data/FaceParts). Pieces: Data/FaceKitPieces (generated).
-- Looks only.

local FaceKit = {}

-- where the model lives (ReplicatedStorage.Assets.<FOLDER>.<MODEL>)
FaceKit.FOLDER = "FaceLooks"
FaceKit.MODEL = "face_kit"

-- The three markers of the export (Util/MarkerFrame): a 1-stud cube at the head's centre, one 2 studs up, one 2
-- studs forward.
FaceKit.MARKERS = table.freeze({ ref = "face_kit__ref", up = "face_kit__up", fwd = "face_kit__fwd" })

-- The size of the head the kit was modelled on (the standard block head); every piece grows with the live head.
FaceKit.HEAD_SIZE = 1.2

export type Role = {
	hair: number?, -- the hair colour, shaded -1..1 (towards black / white)
	skin: boolean?, -- the head's own colour and material (the masks)
	eye: boolean?, -- the look's eye colour (a sculpted head's eyes, Data/HeadB)
	hex: string?, -- a fixed colour
	material: string, -- Enum.Material name ("" = the head's)
	transparency: number?,
}

-- Colour roles of the pieces (tools/faces/face_kit.py): beards in the hair colour (the shade a touch darker), the masks
-- in the skin, the details in their own colours.
FaceKit.ROLES = table.freeze({
	hair = { hair = 0, material = "Fabric" },
	hairdark = { hair = -0.3, material = "Fabric" },
	hairlight = { hair = 0.15, material = "Fabric" },
	skin = { skin = true, material = "" },
	gold = { hex = "#C9A45C", material = "Metal" },
	silver = { hex = "#B8BEC6", material = "Metal" },
	leather = { hex = "#3A2A1E", material = "Leather" },
	cloth = { hex = "#6E2E22", material = "Fabric" },
	gem = { hex = "#4A8FE7", material = "Glass", transparency = 0.1 },
	quill = { hex = "#E8E0CC", material = "Fabric" },
	tip = { hex = "#4A3A2A", material = "Fabric" },
	lens = { hex = "#E8F0F4", material = "Glass", transparency = 0.55 },
} :: { [string]: Role })

-- A look choice (a group) or one piece (`<group>-<part>`) that is see-through (stubble: a shadow over the skin; the
-- warrior's braid has its sides cut to stubble, owner 2026-12-08 night).
FaceKit.TRANSPARENCY = table.freeze({
	beard_stubble = 0.45,
	["hair_warrior-cap_dark"] = 0.5,
} :: { [string]: number })

-- The face masks (groups of FaceKitPieces): the face and the paint go on MASK_FACE (an opaque sheet in the skin
-- colour over the front of the head, its UVs span FACE_HALF x 2 studs like the old flat FaceSheet), the brows on
-- MASK_BROWS (a see-through strip over the brow line, moved with the face's brows, Data/BodyLooks.faceLayout).
FaceKit.MASK_FACE = "mask_face"
FaceKit.MASK_BROWS = "mask_brows"
FaceKit.FACE_HALF = 0.552

-- Decal order on the face mask (higher = over): the paint, the irises in the eye colour (owner 2026-12-08), the face
-- (its see-through irises show the iris image under it), the light accents of a dark skin over it.
FaceKit.Z_PAINT = 1
FaceKit.Z_IRIS = 2
FaceKit.Z_FACE = 3
FaceKit.Z_LIGHT = 4

-- Owner 2026-12-08 review ("on dark skin the nose, the mouth and the brows almost disappear"): the drawn lines sink into
-- a dark skin, so one image of light accents (Data/BodyLooks.faceLight: the lips, the nose, the brow bones, the
-- cheekbones) lies over the face, fully at LIGHT_FULL luminance and below, not at all from LIGHT_NONE up.
FaceKit.LIGHT_NONE = 0.5
FaceKit.LIGHT_FULL = 0.18

-- How much of the light accents a skin colour (r, g, b in 0..1) wears: 0..1, from its luminance.
function FaceKit.lightWeight(r: number, g: number, b: number): number
	local luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
	return math.clamp((FaceKit.LIGHT_NONE - luminance) / (FaceKit.LIGHT_NONE - FaceKit.LIGHT_FULL), 0, 1)
end

-- The brow images (Data/ClassLooks.BROWS id -> image: white on transparent, tinted with the hair colour; art/face,
-- tools/faces/make_face_art.py, uploaded through Studio MCP 2026-12-08). 0 = not uploaded: no brows drawn (the creator
-- hides the row while none is).
FaceKit.BROWS = table.freeze({
	brows_1 = 137196698789881, -- straight
	brows_2 = 86292857737998, -- thick
	brows_3 = 91225470560602, -- arched
	brows_4 = 134057681194671, -- thin
	brows_5 = 91388715850359, -- raised
	brows_6 = 127193504689635, -- bushy
	-- the women's (owner 2026-12-25) have meshes only (Data/HeadB); the block head wears the image of the nearest
	-- (Data/BodyLooks.womanStandIn)
	brows_k1 = 91225470560602, -- brows_3
	brows_k2 = 91388715850359, -- brows_5
	brows_k3 = 137196698789881, -- brows_1
	brows_k4 = 134057681194671, -- brows_4
} :: { [string]: number })

-- Whether any brow image is in (the creator shows the brows row only then).
function FaceKit.hasBrows(): boolean
	for _, id in FaceKit.BROWS do
		if id ~= 0 then
			return true
		end
	end
	return false
end

return table.freeze(FaceKit)
