--!strict
-- The signatures of the weapon effects (cosmetic kind "weapon", docs/zespol/postac/DODATKI.md §2 and D5, 2026-12-23): solid
-- things that live round the held weapon next to its glow and particles (Data/CosmeticStyles), so an effect has a shape
-- of its own from the player's camera. Pure data, no Roblox API; the id is the cosmetic's (Data/Cosmetics).
-- Util/WeaponFxLook builds the pieces, Logic/WeaponFxMotion moves them: the same function in the game, in the wardrobe
-- and in the review renders (tools/postac/bron).
--
-- The weapon's frame (Logic/WeaponMount, the Grip frame): the origin in the palm, +Y towards the tip, the head or the
-- upper limb, +X the cutting edge / the front of a bow or a staff / the top of a crossbow, Z its two sides; studs.
-- The frame of a piece: +Y its own length (from its root at the origin), Z square to its flat face.
--
-- kind:
--   broadhead : three shards round one axis make a huge three-bladed spearhead over the tip; every `every` seconds they
--               burst apart, turn over once in the air and slam shut
--   spines    : crystals along the cutting edge (round a head, on the limbs) grow one after another from the grip to the
--               tip, stand, and break off
--   wings     : two wings of three feathers at the guard, breathing, with one strong beat every `every` seconds

local WeaponFx = {}

-- One part of a piece's model: a mesh `<model>_<mesh>` in the file. Without `color` it keeps its painted texture.
export type Mesh = { mesh: string, material: string, color: string?, alpha: number? }
export type Model = { name: string, parts: { Mesh } }

-- The ribbon: `at` = studs up the piece.
export type Tail = { color: string, width: number, at: number }

export type Broadhead = {
	kind: "broadhead",
	model: string,
	every: number,
	shut: number, -- seconds it stands whole
	burst: number, -- seconds of the burst
	slam: number, -- seconds of the way back
	apart: number, -- studs the shards fly out
	ahead: number, -- studs of the middle one's lead along the axis
	lean: number, -- degrees they tilt outwards
	turn: number, -- degrees per second round the axis
	stagger: number, -- seconds between the shards
	drag: number, -- studs they stay behind a swing
	past: number, -- studs of the axis' origin over the weapon's tip
	still: number, -- the moment (seconds) it stands at while nobody moves it
	tails: { number }, -- the pieces that leave a ribbon behind in a swing
	tail: Tail,
}

export type Spines = {
	kind: "spines",
	models: { string }, -- in turn
	sizes: { number }, -- share of the model's size; as many as there are crystals
	every: number,
	grow: number, -- seconds one grows
	step: number, -- seconds between two
	fall: number, -- seconds of the breaking off, the end of `every`
	stub: number, -- share of its size it never goes under
	fly: number, -- studs it is thrown out
	rake: number, -- degrees they lean towards the tip
	fan: number, -- degrees they turn off the edge, in turn to both sides
	lay: number, -- more degrees of `rake` in a swing
	still: number, -- the moment (seconds) it stands at while nobody moves it
	tails: { number }, -- the pieces that leave a ribbon behind in a swing
	tail: Tail,
}

export type Wings = {
	kind: "wings",
	models: { string }, -- the feathers of a wing, the longest first
	open: { number }, -- degrees off the axis, spread
	shut: { number }, -- folded
	every: number,
	beat: number, -- seconds of the strong beat
	rise: number, -- degrees the wings are lifted off the flat of the two sides
	breath: number, -- share of the spread the breathing takes
	breathe: number, -- seconds of a breath
	scale: number, -- of the feathers against the seat's size
	still: number, -- the moment (seconds) it stands at while nobody moves it
	tails: { number }, -- the pieces that leave a ribbon behind in a swing
	tail: Tail,
}

export type Sign = Broadhead | Spines | Wings

-- How a type of weapon carries a signature. `form` = where the pieces go (Logic/WeaponFxMotion), `size` = their size, `wide`
-- / `deep` = half of the weapon there along X / Z, studs (Data/WeaponLooks).
export type Seat = { form: string, size: number, wide: number, deep: number }

WeaponFx.FOLDER = "CosmeticWeapons" -- under ReplicatedStorage.Assets
WeaponFx.MAX_PIECES = 6
WeaponFx.MAX_TAILS = 3
WeaponFx.MAX_TRIANGLES = 1500 -- a whole signature
WeaponFx.MAX_ALIVE = 25 -- particles of the whole effect

-- The characters whose signatures move: the nearest `count` within `radius` studs of the camera; the others stand.
WeaponFx.MOVING = table.freeze({ count = 16, countLow = 5, radius = 110 })
-- A swing: the tip's speed in studs per second against the character, from which the pieces feel it and at which wholly;
-- how fast they take it up and let go (share per second); the ribbons show from the share `tails`.
WeaponFx.SWING = table.freeze({ from = 14, full = 42, take = 22, letGo = 5, tails = 0.3 })
WeaponFx.TAIL = table.freeze({ life = 0.24, alpha = 0.25, emission = 0.6 })

-- The weapon's own ribbon (Util/CosmeticLook SWING) under a signature: thin, or a sheet of colour hides the fight.
WeaponFx.SHEET_ALPHA = 0.7

local MODELS: { [string]: Model } = {
	wfx_grot = {
		name = "wfx_grot",
		parts = {
			{ mesh = "lod", material = "SmoothPlastic" },
			{ mesh = "zyla", material = "Neon", color = "#F0B23C" },
			{ mesh = "brzeg", material = "Neon", color = "#8FC4FF" },
		},
	},
	wfx_sopel_a = {
		name = "wfx_sopel_a",
		parts = {
			{ mesh = "lod", material = "SmoothPlastic" },
			{ mesh = "rdzen", material = "Neon", color = "#7FD6FF" },
		},
	},
	wfx_sopel_b = {
		name = "wfx_sopel_b",
		parts = {
			{ mesh = "lod", material = "SmoothPlastic" },
			{ mesh = "rdzen", material = "Neon", color = "#7FD6FF" },
		},
	},
}
for _, name in { "wfx_pioro_a", "wfx_pioro_b", "wfx_pioro_c" } do
	MODELS[name] = {
		name = name,
		parts = {
			{ mesh = "pioro", material = "SmoothPlastic" },
			{ mesh = "blask", material = "Neon", color = "#FFE7AC" },
			{ mesh = "brzeg", material = "Neon", color = "#FFB53A" },
		},
	}
end
WeaponFx.models = table.freeze(MODELS)

local SIGNS: { [string]: Sign } = {
	-- the Spearhead of the Thorn: cold blue ice with a gold vein, breaking and closing
	weapon_thorn_head = {
		kind = "broadhead",
		model = "wfx_grot",
		every = 2.6,
		shut = 1,
		burst = 0.22,
		slam = 0.2,
		apart = 0.5,
		ahead = 0.3,
		lean = 20,
		turn = 26,
		stagger = 0.07,
		drag = 0.7,
		past = 0.42,
		still = 0.5,
		tails = { 1, 2, 3 },
		tail = { color = "#6FB0FF", width = 0.2, at = 0.1 },
	},
	weapon_s2_iceedge = {
		kind = "spines",
		models = { "wfx_sopel_a", "wfx_sopel_b" },
		sizes = { 0.72, 0.95, 1.12, 1.2, 1, 0.78 },
		every = 4.8,
		grow = 0.55,
		step = 0.2,
		fall = 0.5,
		stub = 0.42,
		fly = 0.7,
		rake = 38,
		fan = 48,
		lay = 26,
		still = 3,
		tails = { 3, 5 },
		tail = { color = "#DDF2FF", width = 0.24, at = 0.6 },
	},
	weapon_holy = {
		kind = "wings",
		models = { "wfx_pioro_a", "wfx_pioro_b", "wfx_pioro_c" },
		open = { 27, 54, 82 },
		shut = { 7, 13, 20 },
		every = 4.2,
		beat = 0.9,
		rise = 26,
		breath = 0.14,
		breathe = 2.1,
		scale = 1.2,
		still = 2.2,
		tails = { 1, 4 },
		tail = { color = "#FFE08A", width = 0.24, at = 1.3 },
	},
}
WeaponFx.list = table.freeze(SIGNS)

local function seat(form: string, size: number, wide: number, deep: number): Seat
	return table.freeze({ form = form, size = size, wide = wide, deep = deep })
end

WeaponFx.SEATS = table.freeze({
	sword1h = seat("blade", 0.9, 0.16, 0.07),
	saber1h = seat("blade", 0.88, 0.16, 0.06),
	sword2h = seat("blade", 1.15, 0.22, 0.08),
	spear2h = seat("spear", 1, 0.2, 0.08),
	axe1h = seat("head", 0.85, 0.5, 0.14),
	mace1h = seat("head", 0.85, 0.42, 0.42),
	flail1h = seat("head", 0.8, 0.4, 0.4),
	scepter = seat("head", 0.75, 0.26, 0.26),
	wand = seat("head", 0.6, 0.18, 0.18),
	axe2h = seat("head", 1.15, 0.85, 0.2),
	hammer2h = seat("head", 1.15, 0.72, 0.5),
	staff = seat("staff", 1, 0.42, 0.42),
	runestaff = seat("staff", 1.05, 0.4, 0.4),
	holystaff = seat("staff", 1, 0.46, 0.46),
	shortbow = seat("bow", 0.8, 0.14, 0.1),
	bow = seat("bow", 0.95, 0.16, 0.11),
	longbow = seat("bow", 1.1, 0.18, 0.12),
	crossbow = seat("crossbow", 0.85, 0.16, 1),
	heavycrossbow = seat("crossbow", 1, 0.2, 1.25),
} :: { [string]: Seat })

function WeaponFx.get(id: string): Sign?
	return SIGNS[id]
end

function WeaponFx.seatOf(weaponType: string?): Seat
	return (if weaponType then WeaponFx.SEATS[weaponType] else nil) or WeaponFx.SEATS.sword1h
end

-- The model of every piece of a signature, in the order of its pieces.
function WeaponFx.modelsOf(sign: Sign): { string }
	if sign.kind == "broadhead" then
		return { sign.model, sign.model, sign.model }
	elseif sign.kind == "spines" then
		local out = {}
		for i in sign.sizes do
			out[i] = sign.models[(i - 1) % #sign.models + 1]
		end
		return out
	end
	local out = {}
	for side = 0, 1 do
		for i, name in sign.models do
			out[side * #sign.models + i] = name
		end
	end
	return out
end

return WeaponFx
