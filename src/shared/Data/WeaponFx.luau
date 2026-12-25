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
--               burst apart, turn over once in the air and slam shut (on a bow: one on each limb's end, one at the riser)
--   spines    : crystals along the cutting edge (round a head, on the limbs) grow one after another from the grip to the
--               tip, stand, and snap: stubs stay, big pieces fly
--   wings     : two wings of three feathers at the guard: half open, folded shut, thrown wide open in a beat
--   slabs     : six blocks of old ice shut round the weapon into one great cleaver; they grind apart in three jerks over the
--               light inside, slam shut, and lumps break off
--   crescents : two great bronze blades and two small ones stand at both sides of the weapon like duellists: they circle
--               half a turn and strike together in a flash, hot scraps flying
--   flakes    : a great snowflake in two layers that turn against each other and lock, and two small ones up the weapon;
--               in a swing they lie in its plane like saws; a ring of rime bursts off the lock
-- `loose` = pieces that leave the weapon: after their release they fly in the world, not with the hand.

local WeaponFx = {}

-- One part of a piece's model: a mesh `<model>_<mesh>` in the file. Without `color` it keeps its painted texture.
export type Mesh = { mesh: string, material: string, color: string?, alpha: number? }
export type Model = { name: string, parts: { Mesh } }

-- The ribbon: `at` = studs up the piece, `across` = studs along its X (the end of a bent feather). `trim` = it ends, thinned
-- to nothing, where the weapon turned back. `sheet`, `sheetAlpha` = the colour and transparency of the weapon's own ribbon.
export type Tail = {
	color: string,
	width: number,
	at: number,
	across: number?,
	trim: boolean?,
	sheet: string?,
	sheetAlpha: number?,
}

-- `count` pieces of `model`, the first released at `from` of the round, the others `step` later each.
export type Loose = {
	model: string,
	count: number,
	from: number,
	step: number,
	life: number,
	throw: number, -- studs per second away from the weapon
	fall: number, -- studs per second squared
	drag: number, -- share of its fall lost a second (a feather sinks, a stone does not)
	spin: number, -- degrees per second
	size: number, -- of its model against the seat's size
}

export type Broadhead = {
	kind: "broadhead",
	every: number, -- seconds of a round
	still: number, -- the moment (seconds) it stands at while nobody moves it
	loose: Loose?,
	tails: { number }, -- the pieces that leave a ribbon behind in a swing
	tail: Tail,
	model: string,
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
	foot: number, -- studs of the model under its origin
	over: number, -- studs its foot stands over a wide head
	sunk: { [string]: number }, -- ... and studs it stands lower on some weapons (Seat.kind)
	small: number, -- its share of the size there
	limb: { number }, -- on a bow: their sizes, at the limbs' ends and at the riser
	near: number, -- studs it leaves a bow's wood when it bursts
}

export type Spines = {
	kind: "spines",
	every: number,
	still: number,
	loose: Loose?,
	tails: { number },
	tail: Tail,
	models: { string }, -- in turn
	sizes: { number }, -- share of the model's size; as many as there are crystals
	grow: number, -- seconds one grows
	step: number, -- seconds between two
	fall: number, -- seconds from the first snap to the end of the round
	snap: number, -- seconds one takes to break
	stub: number, -- share of its size it never goes under
	rake: number, -- degrees they lean towards the tip
	last: number, -- more of `rake` for the two at the tip: away from the wearer's head
	fan: number, -- degrees they turn off the edge, in turn to both sides
	lay: number, -- more degrees of `rake` in a swing
}

export type Wings = {
	kind: "wings",
	every: number,
	still: number,
	loose: Loose?,
	tails: { number },
	tail: Tail,
	models: { string }, -- the feathers of a wing, the longest first
	open: { number }, -- degrees off the axis, spread
	shut: { number }, -- folded
	rest: number, -- the share of the spread they stand at between two beats
	beat: { number }, -- seconds of the folding, of the folded pose, of the blow and of the open pose
	round: number, -- degrees the pair is turned round the weapon, so that both show from the side and from behind
	breath: number, -- share of the spread the breathing takes
	breathe: number, -- seconds of a breath
	scale: number, -- of the feathers against the seat's size
	out: number, -- studs of the roots off the weapon's axis
}

export type Slabs = {
	kind: "slabs",
	every: number,
	still: number,
	loose: Loose?,
	tails: { number },
	tail: Tail,
	models: { string },
	sizes: { number },
	shut: number, -- seconds it stands whole
	jerk: number, -- seconds of each of the three jerks
	hold: number, -- seconds it stands open
	slam: number, -- seconds of the way back: the end of the round
	apart: number, -- studs from the weapon, open
	slide: number, -- studs along it, in turn up and down
	drag: number,
}

export type Crescents = {
	kind: "crescents",
	every: number,
	still: number,
	loose: Loose?,
	tails: { number },
	tail: Tail,
	models: { string }, -- the great one, the small one, the flash of the blow
	sizes: { number },
	circle: number, -- seconds of the half turn
	wind: number, -- seconds of the drawing back, the end of the circle
	strike: number, -- seconds of the blow: the end of the round
	flash: number, -- seconds the star of the blow burns
	gap: number, -- studs off the weapon at rest
	touch: number, -- studs off it in the blow: the two never close into a ring
	back: number, -- studs more, drawn back
	round: number, -- degrees the pair is turned round the weapon
	sway: number, -- degrees they sway at rest
	drag: number,
	close: { [string]: number }, -- the share of their distance the great pair keeps on some weapons (Seat.kind)
	lift: { [string]: number }, -- studs the small pair stands higher on some weapons, off the wearer's forearm
}

export type Flakes = {
	kind: "flakes",
	every: number,
	still: number,
	loose: Loose?,
	tails: { number },
	tail: Tail,
	models: { string }, -- the great one's two layers, the small one twice, the ring
	sizes: { number },
	turn: number, -- degrees of a round (a whole number of sixths, so the layers lock)
	spin: number, -- seconds they turn; locked for the rest of the round
	round: number, -- degrees their planes are turned round the weapon
	lean: number, -- degrees they lean over the tip
	kick: number, -- share of its size it jumps by when it locks
	burst: number, -- seconds the ring takes to fly out and fade
	whirl: number, -- more degrees in a swing
	slide: number, -- share of the weapon they fly up in a swing
}

export type Sign = Broadhead | Spines | Wings | Slabs | Crescents | Flakes

-- How a type of weapon carries a signature. `form` = where the pieces go (Logic/WeaponFxMotion), `size` = their size
-- of a usual weapon of the type. Logic/WeaponWork makes the seat of one held weapon out of it.
export type Base = { form: string, size: number }

-- The working part of one held weapon, in its frame, studs: its ends `from` and `to` along Y (`to` = the tip), half of it
-- along X and Z (on a bow and a crossbow `wide` = their front / top from the palm), its middle line at `x`, `z`; a bow's
-- lower limb is `low` long and its ends bend `sag` back. `kind` = the item type its rules come from (a wide spear's is
-- "halberd"); `out` = on a weapon the wearer's pauldron hides (Data/WeaponWork.HIDDEN), the way along Z away from the body.
export type Seat = {
	form: string,
	size: number,
	wide: number,
	deep: number,
	from: number,
	to: number,
	x: number,
	z: number,
	low: number,
	sag: number,
	kind: string,
	out: number?,
}

WeaponFx.FOLDER = "CosmeticWeapons" -- under ReplicatedStorage.Assets
WeaponFx.MAX_PIECES = 10 -- the loose ones too
WeaponFx.MAX_TAILS = 3
WeaponFx.MAX_TRIANGLES = 1500 -- a whole signature
WeaponFx.MAX_NEON = 15 -- glowing parts, the copies of the weapon too (DODATKI.md §2)
WeaponFx.MAX_ALIVE = 25 -- particles of the whole effect

-- The characters whose signatures move: the nearest `count` within `radius` studs of the camera; the others stand.
WeaponFx.MOVING = table.freeze({ count = 16, countLow = 5, radius = 110 })
-- A swing: the tip's speed in studs per second against the character, from which the pieces feel it and at which wholly;
-- how fast they take it up and let go (share per second); the ribbons show from the share `tails`.
WeaponFx.SWING = table.freeze({ from = 14, full = 42, take = 22, letGo = 5, tails = 0.3 })
-- The ribbons of a swing (Controllers/CosmeticFxController): `beams` curved beams (Logic/WeaponFxMotion.arc) laid through
-- where a piece has been for `life` seconds, so they stay round at any frame rate. `sheet` = the one the weapon itself
-- leaves at the end of its working part (Logic/WeaponWork.sheet): narrow, so it never covers the wearer's helmet; `plain` =
-- the only one of an effect without a signature, with a bright `line` along its outer rim: `width` studs, `white` = how far
-- its colour goes to white.
WeaponFx.RIBBON = table.freeze({
	life = 0.2,
	beams = 6,
	segments = 16,
	alpha = 0.3,
	emission = 0.6,
	sheet = table.freeze({ width = 0.5, alpha = 0.6 }),
	plain = table.freeze({
		width = 0.5,
		alpha = 0.3,
		line = table.freeze({ width = 0.14, alpha = 0.12, white = 0.8 }),
	}),
})
-- The burning edge of a weapon (Data/CosmeticStyles Glow.edge): a second, opaque Neon copy of it, thinner through its sides
-- (`thin` of them, so it hides inside the weapon) and wider in its plane by `out` studs, at most by the share `most`; `tip` =
-- studs longer. Only its rim is seen.
WeaponFx.EDGE = table.freeze({ out = 0.2, most = 0.3, thin = 0.6, tip = 0.1 })

local MODELS: { [string]: Model } = {
	wfx_grot = {
		name = "wfx_grot",
		parts = {
			{ mesh = "lod", material = "SmoothPlastic" },
			{ mesh = "zyla", material = "Neon", color = "#E8C25A" },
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
-- `name`: painted `mesh`es and glowing ones with their colours.
local function model(name: string, painted: string, lights: { { string } })
	local parts: { Mesh } = { { mesh = painted, material = "SmoothPlastic" } }
	for _, l in lights do
		table.insert(parts, { mesh = l[1], material = "Neon", color = l[2] })
	end
	MODELS[name] = { name = name, parts = parts }
end
model("wfx_odlam", "lod", { { "rdzen", "#7FD6FF" } })
for _, name in { "wfx_pioro_a", "wfx_pioro_b" } do
	model(name, "pioro", { { "blask", "#FFE7AC" }, { "brzeg", "#FFB53A" } })
end
model("wfx_pioro_c", "pioro", { { "blask", "#FFE0A0" } })
model("wfx_pioro_d", "pioro", { { "blask", "#FFF0CC" } })
-- a cut of light with a white core and a deep blue lip; the lumps have none (MAX_NEON)
for _, name in { "wfx_bryla_a", "wfx_bryla_b", "wfx_bryla_c" } do
	model(name, "lod", { { "szczelina", "#1E9EFA" }, { "rdzen", "#EFFBFF" } })
end
model("wfx_kra", "lod", {})
model("wfx_sierp", "braz", { { "zar", "#FFC45A" }, { "odblask", "#FFE9B4" } })
for _, name in { "wfx_sierp_maly", "wfx_zuzel" } do
	model(name, "braz", { { "zar", "#FFC45A" } })
end
for _, name in { "wfx_platek_a", "wfx_platek_b", "wfx_platek_maly" } do
	model(name, "szron", { { "swiatlo", "#8FF0FF" } })
end
MODELS.wfx_blysk = { name = "wfx_blysk", parts = { { mesh = "zar", material = "Neon", color = "#FFF1CC" } :: Mesh } }
MODELS.wfx_krag = { name = "wfx_krag", parts = { { mesh = "blysk", material = "Neon", color = "#E4FCFF" } :: Mesh } }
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
		foot = 0.52,
		over = 0.05,
		sunk = { axe2h = 0.3, hammer2h = 0.3 },
		small = 0.8,
		limb = { 0.7, 0.7, 0.42 },
		near = 0.12,
		still = 0.5,
		tails = { 1, 2 },
		tail = { color = "#6FB0FF", width = 0.14, at = 0.1, trim = true },
	},
	-- the Ice Edge: a comb of crystals on one edge
	weapon_s2_iceedge = {
		kind = "spines",
		models = { "wfx_sopel_a", "wfx_sopel_b" },
		sizes = { 0.72, 0.95, 1.12, 1.2, 1.25, 0.98 },
		every = 4.8,
		grow = 0.55,
		step = 0.2,
		fall = 0.75,
		snap = 0.13,
		stub = 0.3,
		rake = 38,
		last = 16,
		fan = 48,
		lay = 26,
		still = 3,
		loose = {
			model = "wfx_odlam",
			count = 4,
			from = 4.05,
			step = 0.05,
			life = 0.75,
			throw = 1.5,
			fall = 5,
			drag = 0,
			spin = 260,
			size = 1.15,
		},
		tails = { 5 },
		tail = { color = "#DDF2FF", width = 0.16, at = 0.6, trim = true },
	},
	-- the Holy Weapon: a pair of wings that folds and beats
	weapon_holy = {
		kind = "wings",
		models = { "wfx_pioro_a", "wfx_pioro_b", "wfx_pioro_c" },
		open = { 32, 52, 72 },
		shut = { 2, 8, 14 },
		every = 4.2,
		beat = { 0.45, 0.4, 0.16, 1.2 },
		rest = 0.6,
		round = 40,
		breath = 0.1,
		breathe = 2.1,
		scale = 0.9,
		out = 0.26,
		still = 3.2,
		loose = {
			model = "wfx_pioro_d",
			count = 3,
			from = 0.95,
			step = 0.07,
			life = 1.5,
			throw = 1.1,
			fall = 4,
			drag = 3,
			spin = 70,
			size = 0.8,
		},
		tails = { 1, 4 }, -- the longest feathers
		tail = {
			color = "#FFD27A",
			width = 0.18,
			at = 2.05,
			across = 0.28,
			trim = true,
			sheet = "#FFE7AC",
			sheetAlpha = 0.4,
		},
	},
	-- the Glacier Edge: the weapon stands in a glacier, a cleaver of blocks over a blue light
	weapon_s1_glacier = {
		kind = "slabs",
		models = { "wfx_bryla_a", "wfx_bryla_b", "wfx_bryla_c" },
		sizes = { 1, 1.08, 1.05, 0.95, 1.12, 1 },
		every = 3.8,
		shut = 1.1,
		jerk = 0.4,
		hold = 0.45,
		slam = 0.14,
		apart = 0.34,
		slide = 0.13,
		drag = 0.3,
		still = 0.6,
		loose = {
			model = "wfx_kra",
			count = 4,
			from = 0,
			step = 0.05,
			life = 0.8,
			throw = 1.6,
			fall = 9,
			drag = 0,
			spin = 220,
			size = 1,
		},
		tails = { 5, 6 },
		tail = { color = "#35A8FF", width = 0.2, at = 0.5, trim = true },
	},
	-- the Gladiator's Edge: a duel of bronze blades at white heat
	weapon_gladiator = {
		kind = "crescents",
		models = { "wfx_sierp", "wfx_sierp_maly", "wfx_blysk" },
		sizes = { 1.1, 1.1, 0.7, 0.7, 1.15 },
		flash = 0.12,
		every = 2.8,
		circle = 1.1,
		wind = 0.45,
		strike = 0.12,
		gap = 0.4,
		touch = 0.14,
		back = 0.34,
		round = -50,
		sway = 9,
		drag = 0.4,
		close = { axe2h = 0.75, hammer2h = 0.75, halberd = 0.75, spear2h = 0.75, axe1h = 0.8, wand = 0.8 },
		lift = { wand = 0.3, axe1h = 0.3 },
		still = 0.9,
		loose = {
			model = "wfx_zuzel",
			count = 4,
			from = 0,
			step = 0,
			life = 0.55,
			throw = 4,
			fall = 14,
			drag = 0,
			spin = 500,
			size = 1,
		},
		tails = { 1, 2 },
		tail = { color = "#FFC45A", width = 0.2, at = 0.6, trim = true },
	},
	-- the Frozen Weapon: a great snowflake that turns and locks
	weapon_frost = {
		kind = "flakes",
		models = { "wfx_platek_a", "wfx_platek_b", "wfx_platek_maly", "wfx_platek_maly", "wfx_krag" },
		sizes = { 1.12, 1.12, 0.77, 0.85, 1.34 },
		every = 3.6,
		turn = 120,
		spin = 2.3,
		round = -50,
		lean = -30,
		kick = 0.3,
		burst = 0.42,
		whirl = 260,
		slide = 0.22,
		still = 2.9,
		tails = { 4 },
		tail = { color = "#C9F6FF", width = 0.18, at = 0, trim = true },
	},
}
WeaponFx.list = table.freeze(SIGNS)

local function seat(form: string, size: number): Base
	return table.freeze({ form = form, size = size })
end

WeaponFx.SEATS = table.freeze({
	sword1h = seat("blade", 0.9),
	saber1h = seat("blade", 0.88),
	dagger = seat("blade", 0.95),
	sword2h = seat("blade", 1.15),
	spear2h = seat("spear", 1),
	axe1h = seat("head", 0.85),
	mace1h = seat("head", 0.85),
	flail1h = seat("head", 0.8),
	scepter = seat("head", 0.75),
	wand = seat("head", 0.75),
	axe2h = seat("head", 1.15),
	halberd = seat("head", 1.15),
	hammer2h = seat("head", 1.15),
	staff = seat("staff", 1),
	runestaff = seat("staff", 1.05),
	holystaff = seat("staff", 1),
	shortbow = seat("bow", 0.8),
	bow = seat("bow", 0.95),
	longbow = seat("bow", 1.1),
	crossbow = seat("crossbow", 0.85),
	heavycrossbow = seat("crossbow", 1),
} :: { [string]: Base })

function WeaponFx.get(id: string): Sign?
	return SIGNS[id]
end

function WeaponFx.seatOf(weaponType: string?): Base
	return (if weaponType then WeaponFx.SEATS[weaponType] else nil) or WeaponFx.SEATS.sword1h
end

-- The models of the pieces that stay on the weapon, in their order.
local function fixed(sign: Sign): { string }
	if sign.kind == "broadhead" then
		return { sign.model, sign.model, sign.model }
	elseif sign.kind == "wings" then
		local out = {}
		for side = 0, 1 do
			for i, name in sign.models do
				out[side * #sign.models + i] = name
			end
		end
		return out
	elseif sign.kind == "crescents" then
		return { sign.models[1], sign.models[1], sign.models[2], sign.models[2], sign.models[3] }
	end
	local out = {}
	local sizes: { number } = sign.sizes
	for i in sizes do
		out[i] = sign.models[(i - 1) % #sign.models + 1]
	end
	return out
end

-- How many pieces stay on the weapon: the loose ones have the numbers after them.
function WeaponFx.fixedOf(sign: Sign): number
	return #fixed(sign)
end

-- The model of every piece of a signature, in the order of its pieces.
function WeaponFx.modelsOf(sign: Sign): { string }
	local out = fixed(sign)
	local loose = sign.loose
	for _ = 1, if loose then loose.count else 0 do
		table.insert(out, (loose :: Loose).model)
	end
	return out
end

return WeaponFx
