--!strict
-- The worn lights (cosmetic kind "light", owner 2026-12-22: "additions to the aura, some lights"; plan and technique in
-- docs/zespol/postac/DODATKI.md §4): solid things that float round the character next to its aura. Pure data, no Roblox
-- API; the id is the cosmetic's (Data/Cosmetics). Util/LightLook builds the pieces, Logic/LightMotion moves them, the same
-- in the game and in the wardrobe's preview (a viewport draws no particles or lights, so the idea is always a solid).
--
-- A light = up to MAX_PIECES pieces, each with its motion and either
--   parts : plain parts (at most MAX_PARTS), placed round the piece's own centre, or
--   model : a model in ReplicatedStorage.Assets.CosmeticLights with the __ref / __up / __fwd markers (Util/MarkerFrame);
--           its __ref stands on the piece's centre (the hook of a hanging one, motion "swing"). A mesh or part whose
--           name has "glow" in it flares with the beat. Without the model in the place the whole light is not offered and
--           nothing is drawn (LightLook.ready).
-- `halos` = up to MAX_HALOS soft lights at the piece (a BillboardGui in the world, a square turned to the camera in the
-- preview). `tails` = up to MAX_TAILS ribbons behind the piece (off at low quality; in the preview each is one square
-- with the texture PREVIEW_TAIL, LightMotion.streak). `flame` = the place in a piece (from its centre; for a hanging one
-- from its hook) where its light burns: the PointLight and the `at = "core"` particles put on that piece sit there and
-- swing with it (LightLook.source). `layers` = particles in the format of
-- Data/CosmeticStyles, round the root or, with `layersOn`, at that piece (`at = "core"`). `light` = the one PointLight,
-- in the cosmetic's colour 1 or 2, at piece `on` or on the root; only a piece outside the body carries it well (from the
-- root it shines out of the seams of the outfit). The limit of all worn lights: Logic/WornLights.

local CosmeticStyles = require("./CosmeticStyles")
local LightMotion = require("../Logic/LightMotion")

local CosmeticLights = {}

export type Part = {
	shape: "ball" | "block" | "cylinder", -- a ball with unequal sides is an ellipsoid
	size: { number },
	material: string, -- Enum.Material name
	color: string,
	alpha: number?,
	at: { number }?, -- its place in the piece
	turn: { number }?, -- degrees
	glow: number?, -- the share it grows by at a full flare of the beat
}

-- A soft light round a piece, always turned to the camera and lit by nothing: `size` studs across at rest, `toward` studs
-- nearer to the camera than the piece's centre (below 0 = behind it) and `up` higher on the screen. At a full flare it
-- grows by the share `flare` and its transparency falls by `flash` (0.3 unless given; `alpha` 1 = seen only in a flare).
-- `upright` = it flares only as far as the piece stands upright (an image with a top beside a lying flame is a second one).
export type Halo = {
	texture: string,
	size: number,
	color: string,
	alpha: number,
	toward: number,
	up: number?,
	flare: number,
	flash: number?,
	upright: boolean?,
}

-- `taper` = the width at its old end (share of `width`), `most` = its greatest length in studs, `up` = how high in the
-- piece it starts (in the flame, not in the ember: a ribbon seen end-on would scribble over the bright spot);
-- it grows and fades in over its first TAIL_IN, so it has no cut edge there.
export type Tail = {
	up: number?,
	life: number,
	width: number,
	taper: number,
	most: number,
	texture: string,
	color: string,
	alpha: number,
}

export type Piece = {
	model: string?,
	parts: { Part }?,
	halos: { Halo }?,
	tails: { Tail }?,
	flame: { number }?,
	motion: LightMotion.Motion,
}

export type Light = {
	pieces: { Piece },
	layers: { CosmeticStyles.Layer }?,
	layersOn: number?,
	light: { brightness: number, range: number, color: number, on: number? }?,
}

CosmeticLights.FOLDER = "CosmeticLights" -- under ReplicatedStorage.Assets
CosmeticLights.MAX_PIECES = 5
CosmeticLights.MAX_PARTS = 4
-- Neon parts of a whole light, so of one player: every one blooms and the see-through ones are drawn over each other.
CosmeticLights.MAX_NEON = 15
CosmeticLights.MAX_HALOS = 4
CosmeticLights.MAX_TAILS = 2
CosmeticLights.MAX_BRIGHTNESS = 2
CosmeticLights.MAX_RANGE = 12
-- The glowing meshes of a model grow by this share at a full flare (and shrink as much when dimmed).
CosmeticLights.FLARE = 0.35
CosmeticLights.TAIL_EMISSION = 0.3 -- LightEmission of the ribbons: low, so they still show on a white robe
CosmeticLights.TAIL_IN = 0.18 -- share of a ribbon's length
CosmeticLights.PREVIEW_TAIL = "trailStreak" -- the ribbon's image in the preview
CosmeticLights.HALO_DISTANCE = 120 -- studs from the camera beyond which a halo is not drawn

-- A will-o'-wisp: one burning drop, a warm ember that runs up through a warm root into a flame of pale marsh green and a
-- thin lick. All flat Neon (Glass takes highlights and reads as gel), and all of it lighter than the grass and a night
-- sky: a darker flame reads as a separate leaf behind a light bulb, in grey too. Its dark edge (what shows it on a white
-- robe) is only the soft halo behind it, never a solid (a see-through ball reads as a hard shell); in front a warm one
-- keeps the ember the brightest spot. Flying, on its circle or with a runner, the flame lies back along its way and a soft
-- ribbon and a torn one go on from the lick in the same line; standing in its beat, it burns upright, with a torn tongue of
-- flame that shows only then.
local function wisp(motion: LightMotion.Motion): Piece
	return {
		parts = {
			{
				shape = "ball",
				size = { 0.25, 0.25, 0.25 },
				material = "Neon",
				color = "#FFE3A0",
				glow = 0.5,
			},
			{
				shape = "ball",
				size = { 0.22, 0.5, 0.22 },
				material = "Neon",
				color = "#E0CF8C",
				alpha = 0.4,
				at = { 0, 0.14, 0.01 },
				turn = { 4, 0, 0 },
				glow = 0.35,
			},
			{
				shape = "ball",
				size = { 0.32, 0.92, 0.32 },
				material = "Neon",
				color = "#B4B878",
				alpha = 0.35,
				at = { 0, 0.26, 0.02 },
				turn = { 4, 0, 0 },
				glow = 0.2,
			},
			{
				shape = "ball",
				size = { 0.14, 1, 0.14 },
				material = "Neon",
				color = "#ACB475",
				alpha = 0.4,
				at = { 0, 0.38, 0.03 },
				turn = { 3, 0, -2 },
				glow = 0.3,
			},
		} :: { any },
		halos = {
			{ texture = "glow", size = 1.2, color = "#465938", alpha = 0.12, toward = -0.45, flare = 0.9, flash = 0.1 },
			{
				texture = "flame",
				size = 1.15,
				color = "#B4B878",
				alpha = 1,
				toward = -0.3,
				up = 0.3,
				flare = 0.25,
				flash = 0.75,
				upright = true,
			},
			{ texture = "glow", size = 0.8, color = "#FFE3A0", alpha = 0.1, toward = 0.45, flare = 0.8, flash = 0.3 },
		},
		tails = {
			{
				life = 0.85,
				up = 0.3,
				width = 0.25,
				taper = 0.15,
				most = 2.3,
				texture = "trailSoft",
				color = "#A9B87C",
				alpha = 0.1,
			},
			{
				life = 0.95,
				up = 0.3,
				width = 0.28,
				taper = 0.7,
				most = 2.6,
				texture = "trailStreak",
				color = "#A9B87C",
				alpha = 0.1,
			},
		},
		motion = motion,
	}
end

local LIGHTS: { [string]: Light } = {
	-- Three wisps at the knee, the hip and the shoulder (the middle one so low that no two ever hang level, like a pair of
	-- eyes), each at its own pace, the middle one the other way; every five
	-- seconds one stops, flares and catches up. In front none rises over the breastbone.
	light_ogniki = {
		pieces = {
			wisp({
				kind = "orbit",
				radius = 2.2,
				height = -1.7,
				period = 7.4,
				phase = 0,
				bob = 0.16,
				bobPeriod = 2.6,
				reach = 0.5,
				lift = 7,
				follow = 0.5,
				beat = { every = 5, of = 3, turn = 0, hold = 0.95, catchUp = 1.5, glow = 1 },
			}),
			wisp({
				kind = "orbit",
				radius = 1.95,
				height = -0.55,
				period = 5.8,
				phase = 0.75,
				dir = -1,
				bob = 0.2,
				bobPeriod = 3.1,
				reach = 0.5,
				lift = 7,
				follow = 0.4,
				beat = { every = 5, of = 3, turn = 1, hold = 0.95, catchUp = 1.5, glow = 1 },
			}),
			wisp({
				kind = "orbit",
				radius = 2.4,
				height = 1.62,
				period = 9.2,
				phase = 0.2,
				dip = 1.25,
				bob = 0.12,
				bobPeriod = 2.2,
				reach = 0.5,
				lift = 7,
				follow = 0.6,
				beat = { every = 5, of = 3, turn = 2, hold = 0.95, catchUp = 1.5, glow = 1 },
			}),
		},
		-- in the lowest wisp, the ember's warm light: always outside the body, on the ground and the legs
		light = { brightness = 0.7, range = 6.5, color = 2, on = 1 },
	},
	-- The Guide's Lantern: the shape of a light made of an imported model (postac.swiatlo_latarnia makes it). It hangs
	-- behind and a little over the left shoulder, comes after the player and swings; the flame sinks now and then.
	light_latarnia = {
		pieces = {
			{
				model = "light_latarnia",
				flame = { 0, -0.59, 0 }, -- inside the panes, not at the hook over its roof
				motion = {
					kind = "swing",
					at = { -2.2, 2.45, 1.2 },
					yaw = -15,
					period = 3.4,
					angle = 5,
					bob = 0.14,
					bobPeriod = 4.1,
					follow = 0.9,
					tilt = 24,
					inward = 0.15,
					inwardTilt = 8,
					beat = { every = 5, hold = 1.2, glow = -0.6 },
				},
			},
		},
		layers = CosmeticStyles.style({
			layers = {
				{
					at = "core",
					texture = "spark",
					rate = 0.6,
					life = { 0.7, 1.1 },
					speed = 0.4,
					dir = "down",
					spread = 25,
					size = { 0.16, 0 },
					rise = -2,
					color = 1,
				},
			} :: { any },
		}).layers,
		layersOn = 1,
		light = { brightness = 1.6, range = 11, color = 1, on = 1 },
	},
}

CosmeticLights.list = table.freeze(LIGHTS)

function CosmeticLights.get(id: string): Light?
	return LIGHTS[id]
end

-- The models a light needs, each once (empty: plain parts only).
function CosmeticLights.models(light: Light): { string }
	local out: { string } = {}
	for _, piece in light.pieces do
		if piece.model and not table.find(out, piece.model) then
			table.insert(out, piece.model)
		end
	end
	return out
end

return CosmeticLights
