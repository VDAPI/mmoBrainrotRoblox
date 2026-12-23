--!strict
-- Lasting auras of status effects (owner 2026-12-07: "w aurze wzmacniającej podczas jej trwania faktycznie widać, że
-- jest użyta i jest wizualnie fajna" — every buff and debuff should look like that while it lasts). The client
-- (Controllers/StatusAuraController, Vfx/StatusAura) reads a model's "Effects" and "EffectSources" attributes
-- (Logic/EffectStack) and keeps one aura per shown kind on it, up to `maxPerModel` by priority, for exactly as long
-- as the effect is listed: on the caster, on every buffed ally and on every debuffed monster alike.
--
-- `kinds[kind]`: the style, the priority (higher first) and the colour when no skill names one (debuffs keep their
-- own: fire burns orange whoever cast it). `skills[skillId]`: a style that skill's effects use instead of the kind's
-- (the Warrior's and Cleric's loops, whose looks the owner liked, now last as long as the buff on everyone it reaches).
-- A kind missing from `kinds` has no aura (respawn glow, Runic Seal and Arcane Charges have their own looks; Fury is
-- a counter; bleeding is never drawn).
--
-- Styles (`styles[name]`), all parts optional; sizes are studs on a standard character (monsters scale by height):
--   ground  a rune under the feet: Blender fx_rune, else the texture `rune`; radius, spin (rad/s), pulse (Hz, 0 = steady)
--   shell   a Blender mesh round the body (fx_flames, fx_spiral, fx_shield, fx_ring): radius, height, spin
--   motes   particle emitters: texture key, rate (per s), motion (rise | fall | swirl | mist | drip | spark), where
--           (body | feet | head), size, life {min, max}, speed {min, max}, white (share of white in the start colour)
--   orbit   pooled neon pieces circling: count, shape (ball | shard | plate | star), size, radius, height (studs over the
--           root), turn (s per turn, < 0 the other way), bob (studs)
--   crackle short arcs flicking round the body every `every` s, `length` studs
--   light   a point light: range, beat (breath | heart | flicker | steady), brightness
-- `color` on a style fixes its colour (debuffs of the elements); without it the skill's colour, else the kind's.
-- Looks only.

local StatusAuras = {}

export type Ground = { mesh: boolean?, rune: string, radius: number, spin: number, pulse: number? }
export type Shell = { mesh: string, radius: number, height: number?, spin: number, transparency: number? }
export type Motes = {
	key: string,
	rate: number,
	motion: string,
	where: string,
	size: number,
	life: { number },
	speed: { number },
	white: number?,
}
export type Orbit = {
	count: number,
	shape: string,
	size: number,
	radius: number,
	height: number,
	turn: number,
	bob: number?,
}
export type Style = {
	color: string?,
	ground: Ground?,
	shell: Shell?,
	motes: { Motes }?,
	orbit: Orbit?,
	crackle: { every: number, length: number }?,
	light: { range: number, beat: string, brightness: number }?,
	wk: string?, -- "rage" | "holy" | "guard": the Warrior / Cleric loop of client/Vfx/WkFx
}
-- ownOnly: shown on the local character only (a hidden player must not be given away by its aura)
export type Kind = { style: string, priority: number, color: string, ownOnly: boolean? }

-- How many auras one model shows at once (the strongest by priority), and on how many models in all (the nearest
-- first; the local character always counts). Low quality: one aura per model, a third of the models.
StatusAuras.maxPerModel = 2
StatusAuras.maxModels = 18
StatusAuras.lowShare = 1 / 3
-- Studs from the camera past which a model shows no aura (Config.EffectRadius is the hard limit above it).
StatusAuras.radius = 140
-- Seconds between re-checks of who is near (attribute changes apply at once).
StatusAuras.recheck = 0.5
-- Seconds of the fade in and the fade out.
StatusAuras.fadeIn = 0.35
StatusAuras.fadeOut = 0.4
-- Owner 2026-12-07 ("światła / partikle najważniejsze"): every aura's light this much brighter and wider than its
-- style's own numbers.
StatusAuras.lightGain = 1.6
StatusAuras.lightReach = 1.3

StatusAuras.styles = table.freeze({
	-- the Warrior's war cry, bloodlust, carnage (WkFx: flames, a red rune, a heartbeat light)
	rage = { wk = "rage" },
	-- the Cleric's renewal and auras (WkFx: a turning spiral and rune, motes of light)
	holy = { wk = "holy" },
	-- last bastion, shield of faith (WkFx: a dome and plates circling the body)
	guard = { wk = "guard" },
	-- a buff of the stats from anyone else: a turning rune and light rising slowly
	empower = {
		ground = { mesh = true, rune = "magicCircle", radius = 2.2, spin = 0.6, pulse = 0.5 },
		motes = {
			{
				key = "glow",
				rate = 8,
				motion = "rise",
				where = "feet",
				size = 0.4,
				life = { 1, 1.6 },
				speed = { 1.5, 3 },
				white = 0.35,
			},
		},
		light = { range = 10, beat = "breath", brightness = 1 },
	},
	-- damage reduction: two plates circling, a faint dome
	ward = {
		shell = { mesh = "fx_shield", radius = 2.5, spin = 0, transparency = 0.55 },
		orbit = { count = 2, shape = "plate", size = 1.4, radius = 2.4, height = 0.4, turn = 2.6, bob = 0.25 },
		light = { range = 7, beat = "breath", brightness = 0.7 },
	},
	-- an absorb shield: the dome brighter, motes sliding over it
	barrier = {
		shell = { mesh = "fx_shield", radius = 2.7, spin = 0.3, transparency = 0.35 },
		motes = {
			{
				key = "glow",
				rate = 5,
				motion = "swirl",
				where = "body",
				size = 0.35,
				life = { 0.7, 1.1 },
				speed = { 0.5, 1.5 },
				white = 0.4,
			},
		},
		light = { range = 9, beat = "breath", brightness = 1 },
	},
	-- untouchable: a golden dome, rays and a strong light
	invuln = {
		color = "#FFD86B",
		shell = { mesh = "fx_shield", radius = 2.9, spin = 0.4, transparency = 0.25 },
		ground = { mesh = true, rune = "magicCircle", radius = 2.6, spin = 0.9, pulse = 1 },
		motes = {
			{
				key = "rays",
				rate = 3,
				motion = "mist",
				where = "body",
				size = 3,
				life = { 0.6, 0.9 },
				speed = { 0, 0.2 },
				white = 0.5,
			},
		},
		light = { range = 14, beat = "breath", brightness = 2 },
	},
	-- Aura of Endurance (2026-12-23): amber sparks round the waist and a heartbeat of light, no rune
	endurance = {
		color = "#FFB24A",
		motes = {
			{
				key = "glow",
				rate = 7,
				motion = "swirl",
				where = "body",
				size = 0.38,
				life = { 0.9, 1.4 },
				speed = { 0.4, 1 },
				white = 0.25,
			},
		},
		light = { range = 9, beat = "heart", brightness = 1.2 },
	},
	-- healing over time: green-gold motes and leaves rising, a soft light
	regen = {
		motes = {
			{
				key = "glow",
				rate = 9,
				motion = "rise",
				where = "feet",
				size = 0.35,
				life = { 1, 1.5 },
				speed = { 1.5, 2.8 },
				white = 0.3,
			},
			{
				key = "leaf",
				rate = 2,
				motion = "rise",
				where = "body",
				size = 0.45,
				life = { 1.2, 1.8 },
				white = 0,
				speed = { 0.8, 1.6 },
			},
		},
		light = { range = 8, beat = "breath", brightness = 0.8 },
	},
	-- hidden: smoke curling round the legs, no light
	veil = {
		color = "#8A93A0",
		motes = {
			{
				key = "smoke",
				rate = 7,
				motion = "mist",
				where = "feet",
				size = 2.2,
				life = { 1.2, 1.8 },
				white = 0,
				speed = { 0.3, 0.8 },
			},
		},
	},
	-- a charged next attack or a sure crit: sparks and a glow at the hands
	focus = {
		motes = {
			{
				key = "spark",
				rate = 10,
				motion = "spark",
				where = "hands",
				size = 0.2,
				life = { 0.3, 0.5 },
				speed = { 2, 4 },
				white = 0.4,
			},
			{
				key = "glow",
				rate = 6,
				motion = "mist",
				where = "hands",
				size = 0.9,
				life = { 0.25, 0.4 },
				speed = { 0, 0.2 },
				white = 0.3,
			},
		},
		light = { range = 6, beat = "flicker", brightness = 1 },
	},
	-- the mage's mana shield: arcane dome and runes circling
	arcane = {
		shell = { mesh = "fx_shield", radius = 2.7, spin = -0.4, transparency = 0.4 },
		orbit = { count = 3, shape = "star", size = 0.45, radius = 2.2, height = 0.8, turn = 3, bob = 0.3 },
		light = { range = 9, beat = "breath", brightness = 1 },
	},
	-- an ember shield: low flames and embers
	ember = {
		color = "#FF7A2E",
		shell = { mesh = "fx_flames", radius = 1.9, height = 1.6, spin = 1.1, transparency = 0.45 },
		motes = {
			{
				key = "spark",
				rate = 14,
				motion = "rise",
				where = "body",
				size = 0.18,
				life = { 0.5, 0.9 },
				speed = { 2.5, 5 },
				white = 0.3,
			},
		},
		light = { range = 10, beat = "flicker", brightness = 1.2 },
	},
	-- an ice barrier: shards circling, frost mist
	frostward = {
		color = "#9FDcFF",
		orbit = { count = 4, shape = "shard", size = 0.9, radius = 2.4, height = 0.3, turn = 3.4, bob = 0.35 },
		motes = {
			{
				key = "smoke",
				rate = 4,
				motion = "mist",
				where = "feet",
				size = 1.6,
				life = { 1, 1.5 },
				speed = { 0.2, 0.6 },
				white = 0.5,
			},
		},
		light = { range = 8, beat = "breath", brightness = 0.8 },
	},
	-- storm armour: arcs flicking over the body, sparks
	storm = {
		color = "#8FD3FF",
		crackle = { every = 0.22, length = 2.2 },
		motes = {
			{
				key = "spark",
				rate = 8,
				motion = "spark",
				where = "body",
				size = 0.15,
				life = { 0.2, 0.35 },
				speed = { 4, 8 },
				white = 0.5,
			},
		},
		light = { range = 9, beat = "flicker", brightness = 1.2 },
	},
	-- a guard standing in for the bearer: one plate on the side
	guarded = {
		orbit = { count = 1, shape = "plate", size = 1.3, radius = 2, height = 0.5, turn = 4, bob = 0.15 },
	},
	-- a last stand (guardian angel): feathers falling, a faint halo light
	angel = {
		color = "#FFF1C4",
		motes = {
			{
				key = "feather",
				rate = 2,
				motion = "fall",
				where = "head",
				size = 0.5,
				life = { 1.4, 2 },
				white = 0,
				speed = { 0.5, 1 },
			},
		},
		light = { range = 7, beat = "breath", brightness = 0.8 },
	},
	-- Carnage (the Warrior's fury held): rage without the rune
	carnage = { wk = "rage" },
	-- debuffs ------------------------------------------------------------------------------------------------------
	burn = {
		color = "#FF6A1F",
		motes = {
			{
				key = "fire",
				rate = 14,
				motion = "rise",
				where = "body",
				size = 1.6,
				life = { 0.35, 0.6 },
				white = 0,
				speed = { 2, 4 },
			},
			{
				key = "spark",
				rate = 6,
				motion = "rise",
				where = "body",
				size = 0.15,
				life = { 0.5, 0.9 },
				speed = { 3, 6 },
				white = 0.3,
			},
		},
		light = { range = 8, beat = "flicker", brightness = 1.2 },
	},
	poison = {
		color = "#7BD23A",
		motes = {
			{
				key = "poisonBubble",
				rate = 6,
				motion = "rise",
				where = "body",
				size = 0.45,
				life = { 0.8, 1.2 },
				white = 0,
				speed = { 0.8, 1.6 },
			},
			{
				key = "smoke",
				rate = 3,
				motion = "mist",
				where = "feet",
				size = 1.6,
				life = { 1, 1.5 },
				white = 0,
				speed = { 0.2, 0.5 },
			},
		},
	},
	frozen = {
		color = "#A8E2FF",
		ground = { mesh = false, rune = "cracks", radius = 2.4, spin = 0 },
		orbit = { count = 3, shape = "shard", size = 0.8, radius = 1.4, height = -1.6, turn = 0, bob = 0 },
		motes = {
			{
				key = "smoke",
				rate = 4,
				motion = "mist",
				where = "feet",
				size = 1.8,
				life = { 1, 1.5 },
				speed = { 0.2, 0.5 },
				white = 0.5,
			},
		},
	},
	chilled = {
		color = "#A8E2FF",
		motes = {
			{
				key = "star",
				rate = 5,
				motion = "fall",
				where = "body",
				size = 0.25,
				life = { 0.8, 1.2 },
				speed = { 0.4, 1 },
				white = 0.4,
			},
			{
				key = "smoke",
				rate = 3,
				motion = "mist",
				where = "feet",
				size = 1.4,
				life = { 0.9, 1.3 },
				speed = { 0.2, 0.5 },
				white = 0.5,
			},
		},
	},
	stunned = {
		color = "#FFE27A",
		orbit = { count = 3, shape = "star", size = 0.45, radius = 0.9, height = 2.4, turn = 1.1, bob = 0.08 },
	},
	rooted = {
		color = "#7A9B4E",
		ground = { mesh = false, rune = "dustRing", radius = 1.8, spin = 0 },
		orbit = { count = 4, shape = "shard", size = 0.7, radius = 1.1, height = -2.2, turn = 0, bob = 0 },
	},
	slowed = {
		color = "#7FA7D9",
		motes = {
			{
				key = "dust",
				rate = 4,
				motion = "mist",
				where = "feet",
				size = 1.4,
				life = { 0.8, 1.2 },
				white = 0,
				speed = { 0.1, 0.4 },
			},
		},
		ground = { mesh = false, rune = "dustRing", radius = 1.6, spin = -0.4 },
	},
	-- a mark over the head (vulnerable, sighted, weakened, broken armour, misfortune, taunted)
	marked = {
		color = "#E0533D",
		orbit = { count = 1, shape = "star", size = 0.6, radius = 0, height = 3.2, turn = 2.2, bob = 0.15 },
		motes = {
			{
				key = "glow",
				rate = 3,
				motion = "fall",
				where = "head",
				size = 0.35,
				life = { 0.6, 0.9 },
				white = 0,
				speed = { 0.5, 1 },
			},
		},
	},
	-- walka-C (audit walka-statusy P7): soft violet glows sinking, no dark drops (they read as blood)
	weakened = {
		color = "#8E6BC9",
		motes = {
			{
				key = "glow",
				rate = 4,
				motion = "fall",
				where = "body",
				size = 0.3,
				life = { 0.7, 1.1 },
				white = 0.2,
				speed = { 0.4, 0.8 },
			},
		},
	},
	-- Elites audit 2026-12-15 (P1, Controllers/EliteMarkController): the lasting mark of an Elite under its feet on any
	-- model (generated or a real one), next to the gold / purple ring: gold sparks rising; an Elite II a slow purple
	-- rune and soft motes. Cool colours, never red.
	eliteMark = {
		color = "#FFC94D",
		motes = {
			{
				key = "spark",
				rate = 7,
				motion = "rise",
				where = "feet",
				size = 0.22,
				life = { 0.7, 1.2 },
				speed = { 1.5, 3 },
				white = 0.35,
			},
		},
		light = { range = 7, beat = "breath", brightness = 0.7 },
	},
	elite2Mark = {
		color = "#C77BFF",
		ground = { mesh = true, rune = "magicCircle", radius = 2.6, spin = 0.25, pulse = 0.3 },
		motes = {
			{
				key = "glow",
				rate = 8,
				motion = "rise",
				where = "feet",
				size = 0.35,
				life = { 1, 1.6 },
				speed = { 1, 2.2 },
				white = 0.3,
			},
			{
				key = "spark",
				rate = 4,
				motion = "rise",
				where = "feet",
				size = 0.2,
				life = { 0.7, 1.1 },
				speed = { 1.5, 3 },
				white = 0.45,
			},
		},
		light = { range = 10, beat = "breath", brightness = 1 },
	},
} :: any) :: { [string]: Style }

-- Elites audit 2026-12-15: the elite marks (EliteMarkController) are shown this far from the camera (an Elite reads
-- from ~40 m), on at most this many models (the nearest; low quality: a third, the simple look).
StatusAuras.eliteRadius = 160
StatusAuras.eliteMax = 8
-- the crisp ring on the ground round an Elite (studs past its body's half-width, thickness, pulse in Hz)
StatusAuras.eliteRing = table.freeze({ gap = 2, width = 0.55, pulse = 0.5 })

-- Kinds that show an aura. Priorities: the protecting buffs over the empowering ones, the hard controls over marks.
StatusAuras.kinds = table.freeze({
	-- good
	invuln = { style = "invuln", priority = 100, color = "#FFD86B" },
	guardianAngel = { style = "angel", priority = 70, color = "#FFF1C4" },
	manaShield = { style = "arcane", priority = 60, color = "#7FA8FF" },
	emberShield = { style = "ember", priority = 60, color = "#FF7A2E" },
	iceBarrier = { style = "frostward", priority = 60, color = "#9FDCFF" },
	stormArmor = { style = "storm", priority = 60, color = "#8FD3FF" },
	shield = { style = "barrier", priority = 55, color = "#9FD0FF" },
	damageReduction = { style = "ward", priority = 50, color = "#C9D2DE" },
	carnage = { style = "carnage", priority = 48, color = "#E8662A" }, -- walka-C: a fury orange, no blood red
	statBuff = { style = "empower", priority = 45, color = "#FFC857" },
	hot = { style = "regen", priority = 40, color = "#8FE388" },
	camouflage = { style = "veil", priority = 35, color = "#8A93A0", ownOnly = true },
	intercept = { style = "guarded", priority = 30, color = "#C9D2DE" },
	empowered = { style = "focus", priority = 25, color = "#B98CFF" },
	guaranteedCrit = { style = "focus", priority = 24, color = "#FFE27A" },
	nextShot = { style = "focus", priority = 22, color = "#FFE27A" },
	nextBasic = { style = "focus", priority = 22, color = "#FFE27A" },
	-- Hunter A P1: charged Focus, sparks and a flicker at the hands (the bow / crossbow) while a charge waits
	focus = { style = "focus", priority = 23, color = "#FFE27A" },
	-- bad
	stun = { style = "stunned", priority = 95, color = "#FFE27A" },
	freeze = { style = "frozen", priority = 92, color = "#A8E2FF" },
	root = { style = "rooted", priority = 85, color = "#7A9B4E" },
	burn = { style = "burn", priority = 65, color = "#FF6A1F" },
	poison = { style = "poison", priority = 62, color = "#7BD23A" },
	slow = { style = "slowed", priority = 45, color = "#7FA7D9" },
	frostbite = { style = "chilled", priority = 44, color = "#A8E2FF" },
	deepChill = { style = "chilled", priority = 44, color = "#A8E2FF" },
	taunt = { style = "marked", priority = 40, color = "#FF9A3C" }, -- walka-C: orange, apart from the red marks
	vulnerability = { style = "marked", priority = 38, color = "#E0533D" },
	sighted = { style = "marked", priority = 38, color = "#FFB347" },
	armorBreak = { style = "marked", priority = 36, color = "#C9A26B" },
	weaken = { style = "weakened", priority = 34, color = "#8E6BC9" },
	attackSlow = { style = "weakened", priority = 33, color = "#8E6BC9" },
	misfortune = { style = "weakened", priority = 32, color = "#6F6A8F" },
	exposedCrit = { style = "marked", priority = 37, color = "#9B6FD6" }, -- Kapłan A (pakiet J): Doom
} :: { [string]: Kind })

-- Skills whose effects take another style than their kind's (the loops the cast used to play once on the caster).
StatusAuras.skills = table.freeze({
	battleCry = "rage",
	bloodlust = "rage",
	carnage = "rage",
	lastBastion = "guard",
	shieldOfFaith = "guard",
	renew = "holy",
	auraOfEndurance = "endurance",
} :: { [string]: string })

-- 2026-12-23: kinds that take no aura when this skill put them on, because the skill's own pieces already show the whole
-- effect on everyone it reaches, for as long as it lasts (Woven Shields' crossed threads instead of the glass dome).
StatusAuras.own = table.freeze({
	wovenShields = { shield = true },
	emberShield = { emberShield = true, shield = true },
	iceBarrier = { iceBarrier = true, shield = true },
	stormArmor = { stormArmor = true, damageReduction = true },
	manaShield = { manaShield = true },
	windstep = { statBuff = true },
	camouflage = { camouflage = true },
	drawBead = { sighted = true },
	renew = { hot = true },
	deepFreeze = { freeze = true },
	lastBastion = { damageReduction = true },
	shieldOfFaith = { shield = true },
	guardianAngel = { guardianAngel = true },
} :: { [string]: { [string]: boolean } })

return StatusAuras
