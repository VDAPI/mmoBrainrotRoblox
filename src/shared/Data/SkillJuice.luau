--!strict
-- Skill juice (owner 2026-11-10: "umiejętności każdej profesji mają mieć większą dynamikę: dźwięk, wybuch, partikle"):
-- one shared layer every active skill gets on top of its own pieces (Data/SkillVfx), played by VfxController through
-- Vfx/Juice: a flare at the hand or the weapon when the cast starts (or when a gathered spell is let go), a punch where
-- the blow lands (a spray of particles in the look of the class, a puff, a ground ring, a short fading light; heavy
-- blows throw chips too) and a camera kick for our own big blows (Vfx/CameraShake, option "Hit feel"). Which style,
-- weight, anchor and timing a skill gets is Logic/SkillJuice; its cast voice is the Data/Sfx key skill.<id>.voice
-- (VOICES below). Looks only. Texture keys are Data/VfxTextures keys (all uploaded).
--   styles   Warrior steel (sparks, dust, chips, dust ring), Cleric holy light (stars, motes rising, rays) and its
--            healing green, Hunter the wood (leaves, splinter sparks, dust) or the arrow's element (venom bubbles, ice,
--            lightning), Mage the element of the spell or the weapon (fire embers and flames, ice shards and mist,
--            lightning sparks and arcs) and arcane stars without one
--   motions  how particles of a layer move (speed, drag, gravity, life, size, facing)
--   weights  light, medium, heavy and signature (WEIGHT_OF names every skill's): sizes, particle counts on the high
--            graphics level (Logic/SkillJuice.count scales them down), light, chips, the own camera kick and zoom, and how
--            the struck body answers (stop, lean, a boss's flash; CombatFxController on the "dmg" event)

export type Motion = {
	speed: { number }, -- studs/s { min, max } at weight 1
	drag: number,
	accel: { number }, -- { x, y, z } studs/s²
	life: { number }, -- seconds { min, max }
	size: { number }, -- studs { start, end }
	spread: number, -- degrees around the emit direction (180 = every way)
	parallel: boolean?, -- particles face their flight (streaks)
	spin: number?, -- degrees/s of a random turn (shards, leaves)
	up: boolean?, -- emitted upwards (the default: every way from the point)
}

export type Style = {
	core: string, -- texture of the bright core of the flare and the punch
	motes: string, -- texture of the flare's particles
	moteMotion: string, -- MOTIONS key
	burst: string, -- texture of the punch's spray
	burstMotion: string,
	puff: string?, -- texture of the punch's second layer (dust, smoke, mist, bubbles); nil = none
	puffColor: string?, -- "#hex" of the puff; nil = the skill's colour, darkened
	ring: string?, -- ground ring texture of the punch; nil = none
	chips: boolean?, -- heavy blows throw chips (texture debris)
	arcs: boolean?, -- medium and heavy blows crackle with short lightning arcs
	rays: boolean?, -- the punch's core flares with rays of light (texture rays)
	white: number, -- share of white mixed into the core (white-hot steel and lightning, soft holy light)
	glow: string, -- "#hex" colour of the style (steel glints, holy gold, embers...)
	share: number, -- how much of the skill's own colour the particles, ring and light take over the style's (0..1)
}

export type Weight = {
	flare: number, -- size of the flare (1 = a 2.4-stud core)
	punch: number, -- size of the punch (1 = a 3-stud core, speeds x1)
	motes: number, -- flare particles on high
	burst: number, -- punch spray particles on high
	puff: number, -- punch puff particles on high
	chips: number, -- chips on high (only styles with chips)
	ring: number, -- ground ring radius in studs (also capped by the skill's own radius)
	light: number, -- PointLight range in studs (0 = none); brightness and time below
	shake: number, -- our own camera kick (0..1, the strength Vfx/CameraShake takes)
	stop: number, -- seconds the struck body stands still (Logic/HitFeel.hitstop: never under two frames of the device)
	lean: number, -- how hard it leans away from the blow (x the plan's flinch, like Data/HitFx.tiers.lean)
	bossFlash: number?, -- seconds a boss's flash fades (a boss never stands still); nil = the hit recipe's
	tail: number?, -- low quiet voices after our own blow (Data/Sfx skill.tail.<style>, Vfx/SkillSounds); nil = none
	zoom: number?, -- degrees our own camera closes in at the blow (Vfx/CameraShake.Zoom); nil = none
}

local MOTIONS: { [string]: Motion } = {
	-- steel glints and sparks: fast streaks thrown out, falling
	streak = {
		speed = { 14, 30 },
		drag = 3,
		accel = { 0, -45, 0 },
		life = { 0.25, 0.55 },
		size = { 0.32, 0.08 },
		spread = 180,
		parallel = true,
	},
	-- holy and healing motes: drifting up and out, slow
	rise = {
		speed = { 3, 9 },
		drag = 2.5,
		accel = { 0, 7, 0 },
		life = { 0.6, 1.1 },
		size = { 0.55, 0.05 },
		spread = 180,
	},
	-- leaves and feathers: thrown up, tumbling down slowly
	float = {
		speed = { 6, 14 },
		drag = 3,
		accel = { 0, -6, 0 },
		life = { 0.7, 1.2 },
		size = { 0.6, 0.35 },
		spread = 70,
		spin = 220,
		up = true,
	},
	-- ice shards: thrown out, spinning, falling fast
	shards = {
		speed = { 10, 22 },
		drag = 2,
		accel = { 0, -38, 0 },
		life = { 0.4, 0.75 },
		size = { 0.75, 0.35 },
		spread = 180,
		spin = 300,
	},
	-- fire embers: thrown out, then rising in the heat
	embers = {
		speed = { 12, 26 },
		drag = 4,
		accel = { 0, 10, 0 },
		life = { 0.45, 0.9 },
		size = { 0.26, 0.05 },
		spread = 180,
		parallel = true,
	},
	-- small flames licking up (the fire flare)
	flames = {
		speed = { 2, 6 },
		drag = 3,
		accel = { 0, 9, 0 },
		life = { 0.3, 0.55 },
		size = { 0.9, 0.2 },
		spread = 180,
		spin = 120,
	},
	-- lightning sparks: very fast, very short
	crackle = {
		speed = { 20, 40 },
		drag = 5,
		accel = { 0, -20, 0 },
		life = { 0.12, 0.3 },
		size = { 0.26, 0.04 },
		spread = 180,
		parallel = true,
	},
	-- arcane stars and venom bubbles: pushed out, slowing to a hover
	drift = {
		speed = { 6, 14 },
		drag = 5,
		accel = { 0, 2, 0 },
		life = { 0.5, 0.95 },
		size = { 0.5, 0.05 },
		spread = 180,
		spin = 90,
	},
	-- dust, smoke and mist: a low cloud rolling out and up
	cloud = {
		speed = { 3, 8 },
		drag = 2.5,
		accel = { 0, 1.5, 0 },
		life = { 0.9, 1.4 },
		size = { 1.4, 4 },
		spread = 80,
		spin = 40,
		up = true,
	},
	-- chips of rock and splinters: thrown up on arcs, falling hard
	chips = {
		speed = { 12, 24 },
		drag = 0.5,
		accel = { 0, -60, 0 },
		life = { 0.6, 1 },
		size = { 0.45, 0.35 },
		spread = 55,
		spin = 360,
		up = true,
	},
}

local STYLES: { [string]: Style } = {
	steel = {
		core = "hitStar",
		motes = "spark",
		moteMotion = "streak",
		burst = "spark",
		burstMotion = "streak",
		puff = "dust",
		puffColor = "#B8AA90",
		ring = "dustRing",
		chips = true,
		white = 0.55,
		glow = "#FFE2B0",
		share = 0.3,
	},
	holy = {
		core = "star",
		motes = "glow",
		moteMotion = "rise",
		burst = "glow",
		burstMotion = "rise",
		rays = true,
		ring = "ring",
		white = 0.4,
		glow = "#FFE7A0",
		share = 0.55,
	},
	heal = {
		core = "star",
		motes = "glow",
		moteMotion = "rise",
		burst = "star",
		burstMotion = "rise",
		ring = "ring",
		white = 0.35,
		glow = "#C8FFD0",
		share = 0.7,
	},
	hunt = {
		core = "star",
		motes = "leaf",
		moteMotion = "float",
		burst = "spark",
		burstMotion = "streak",
		puff = "dust",
		puffColor = "#A89A7C",
		ring = "dustRing",
		chips = true,
		white = 0.3,
		glow = "#E8F2C0",
		share = 0.45,
	},
	venom = {
		core = "glow",
		motes = "poisonBubble",
		moteMotion = "drift",
		burst = "poisonBubble",
		burstMotion = "drift",
		puff = "smoke",
		puffColor = "#4E7A2A",
		ring = "ring",
		white = 0.15,
		glow = "#B6F27A",
		share = 0.6,
	},
	fire = {
		core = "star",
		motes = "fire",
		moteMotion = "flames",
		burst = "spark",
		burstMotion = "embers",
		puff = "smoke",
		puffColor = "#3A2E2A",
		ring = "ring",
		chips = true,
		white = 0.35,
		glow = "#FFB25A",
		share = 0.7,
	},
	ice = {
		core = "star",
		motes = "iceShard",
		moteMotion = "shards",
		burst = "iceShard",
		burstMotion = "shards",
		puff = "smoke",
		puffColor = "#DDF4FF",
		ring = "ring",
		white = 0.45,
		glow = "#BFEFFF",
		share = 0.6,
	},
	lightning = {
		core = "hitStar",
		motes = "spark",
		moteMotion = "crackle",
		burst = "spark",
		burstMotion = "crackle",
		ring = "ring",
		arcs = true,
		white = 0.6,
		glow = "#F6F0A0",
		share = 0.5,
	},
	arcane = {
		core = "star",
		motes = "star",
		moteMotion = "drift",
		burst = "star",
		burstMotion = "drift",
		ring = "ring",
		white = 0.35,
		glow = "#D2B8FF",
		share = 0.8,
	},
}

-- Owner 2026-12-07 ("dynamiczne", hits barely visible on a mid graphics level): bigger and denser than the first pass
local WEIGHTS: { [string]: Weight } = {
	light = {
		flare = 0.95,
		punch = 0.85,
		motes = 9,
		burst = 14,
		puff = 4,
		chips = 0,
		ring = 5,
		light = 11,
		shake = 0,
		stop = 0.035,
		lean = 1,
	},
	medium = {
		flare = 1.15,
		punch = 1.15,
		motes = 13,
		burst = 22,
		puff = 6,
		chips = 0,
		ring = 7,
		light = 15,
		shake = 0.15,
		stop = 0.06,
		lean = 1.25,
	},
	heavy = {
		flare = 1.4,
		punch = 1.6,
		motes = 18,
		burst = 26,
		puff = 9,
		chips = 12,
		ring = 10,
		light = 22,
		shake = 0.45,
		stop = 0.085,
		lean = 1.6,
		tail = 1,
		bossFlash = 0.22,
	},
	-- the showpieces (14 skills): the heavy blow's particles, a little bigger, and the camera closes in
	signature = {
		flare = 1.5,
		punch = 1.75,
		motes = 18,
		burst = 26,
		puff = 9,
		chips = 12,
		ring = 12,
		light = 24,
		shake = 0.65,
		stop = 0.12,
		lean = 1.9,
		tail = 2,
		bossFlash = 0.22,
		zoom = 3,
	},
}

-- Skill kinds whose blow is help, not harm: the punch lifts (motes rise, no chips), the Cleric's turn green.
local SUPPORT: { [string]: boolean } = {
	heal = true,
	groupHeal = true,
	hot = true,
	healZone = true,
	resurrect = true,
	buff = true,
	shield = true,
	groupBuff = true,
	guard = true,
	channel = true,
}
local HEALS: { [string]: boolean } = { heal = true, groupHeal = true, hot = true, healZone = true, resurrect = true }

-- The weight of every active skill, set by hand (2026-12-23, docs/zespol/animacje/E00/uderzenie-i-dzwiek.md section 4):
-- one table feeds the flare and the punch, our camera's kick and zoom, and through the "dmg" event the struck body's
-- stop, lean and flash. A new active skill needs a row here (tests/skilljuice.spec).
local WEIGHT_OF: { [string]: string } = {
	-- Warrior
	mightyStrike = "medium",
	charge = "heavy",
	bladeWhirl = "medium",
	taunt = "light",
	bloodlust = "medium",
	earthquake = "heavy",
	intercept = "light",
	lastBastion = "heavy",
	shieldWall = "signature",
	cleave = "medium",
	rend = "heavy",
	titansWrath = "signature",
	carnage = "heavy",
	battleCry = "medium",
	warBanner = "heavy",
	crushingBlow = "heavy",
	advanceOrder = "signature",
	shieldSweep = "medium",
	shieldBash = "heavy",
	vindicate = "heavy",
	brutalStrike = "medium",
	sunder = "medium",
	warStomp = "heavy",
	execute = "heavy",
	duel = "light",
	-- Cleric
	holyStrike = "medium",
	heal = "light",
	radiance = "medium",
	circleOfLight = "medium",
	shieldOfFaith = "light",
	judgement = "heavy",
	renew = "light",
	sanctuary = "medium",
	divineIntervention = "signature",
	guardianAngel = "signature",
	resurrection = "heavy",
	fortuneDice = "light",
	prayer = "light",
	wheelOfFortune = "signature",
	purify = "light",
	brandOfLight = "light",
	auraOfEndurance = "medium",
	hammerOfHeaven = "signature",
	lightRay = "light",
	blindingLight = "medium",
	miracle = "heavy",
	consecrate = "medium",
	holyChains = "medium",
	holyNova = "heavy",
	rebuke = "heavy",
	-- Hunter
	aimedShot = "medium",
	doubleShot = "light",
	disengage = "light",
	arrowRain = "medium",
	venomArrow = "medium",
	volley = "medium",
	piercingArrow = "heavy",
	drawBead = "light",
	stormArrow = "heavy",
	heartseeker = "signature",
	frostTrap = "medium",
	venomSnare = "light",
	camouflage = "light",
	snarefield = "heavy",
	falcon = "medium",
	huntersMark = "light",
	drive = "signature",
	pinningShot = "medium",
	windstep = "light",
	heavyBolt = "medium",
	netShot = "medium",
	deadlyBolt = "heavy",
	huntersSnare = "light",
	falconDive = "medium",
	-- Mage
	firebolt = "light",
	fireball = "heavy",
	iceShard = "light",
	chainLightning = "medium",
	blink = "light",
	frostNova = "heavy",
	meteor = "signature",
	firewall = "heavy",
	flameWave = "heavy",
	emberShield = "light",
	pyroblast = "heavy",
	combustion = "heavy",
	immolate = "heavy",
	meteorStorm = "signature",
	elementalVortex = "medium",
	cataclysm = "signature",
	manaShield = "light",
	evocation = "medium",
	arcaneDischarge = "medium",
	arcaneTorrent = "medium",
	hailstorm = "medium",
	iceBarrier = "light",
	glacialSpike = "heavy",
	frozenOrb = "medium",
	deepFreeze = "heavy",
	shatter = "heavy",
	blizzard = "signature",
	lightningBolt = "light",
	staticShock = "medium",
	stormArmor = "light",
	thunderStrike = "heavy",
	ballLightning = "medium",
	lightningLance = "heavy",
	tempest = "signature",
	counterspell = "light",
	elementalBurst = "medium",
	weaveRune = "light",
	wovenShields = "light",
	sealCage = "heavy",
}

-- Skills whose last wave shakes our camera in full (later waves shake half as hard): the third blow is the finale.
local LAST_WAVE_FULL: { [string]: boolean } = { titansWrath = true }

-- The style of a skill of `class` of `kind` with `element` (the skill's, or the weapon's for adaptive looks).
local function styleOf(class: string?, kind: string, element: string?): string
	if class == "Warrior" then
		return "steel"
	elseif class == "Cleric" then
		return if HEALS[kind] then "heal" else "holy"
	elseif class == "Hunter" then
		if element == "poison" then
			return "venom"
		elseif element == "lightning" or element == "ice" or element == "fire" then
			return element
		end
		return "hunt"
	end
	if element == "fire" or element == "ice" or element == "lightning" then
		return element
	elseif element == "poison" then
		return "venom"
	end
	return "arcane"
end

-- Cast voices (Data/Sfx skill.<id>.voice): sound ids of the S111 list by name (Data/Sfx resolves them; docs/ASSETS.md),
-- the middle pitch (0.97..1.03, so every step of Data/Sfx VOICE_STEPS stays in the allowed 0.85..1.15; styles sharing a
-- file differ by other than a step, 0.025) and the volume of the style. The skills of a style take its ids in turn and move one pitch step after each round, so no two skills
-- of a class sound the same.
-- `lead` (2026-12-23): the voice starts this many seconds before the blow instead of at the cast's start (a Warrior's
-- shout or stance, a Hunter's trap or mark: their short files died out before the blow); nil = at the start (spells
-- gather from the first moment).
export type Voice = { ids: { string }, pitch: number, volume: number, hint: string, lead: number? }
local VOICES: { [string]: Voice } = {
	steel = {
		ids = { "UNSHEATH", "SWOOSH", "WHOOSH_01" },
		pitch = 1.02,
		volume = 0.42,
		hint = "steel ring blade gleam short",
		lead = 0.2,
	},
	holy = {
		ids = { "SELECT_02", "SELECT_01", "SWEEP" },
		pitch = 1.03,
		volume = 0.4,
		hint = "holy chime bright short",
	},
	heal = { ids = { "SELECT_01", "CUTE_GOODBYE" }, pitch = 1, volume = 0.4, hint = "soft healing chime" },
	hunt = {
		ids = { "SWITCH", "WHOOSH_02", "PAPER_SWIPE" },
		pitch = 1,
		volume = 0.4,
		hint = "arrow nock click quick",
		lead = 0.2,
	},
	venom = { ids = { "SWITCH", "SPLAT" }, pitch = 0.97, volume = 0.38, hint = "poison hiss click" },
	fire = { ids = { "WHOOSH_04", "SWEEP" }, pitch = 0.97, volume = 0.42, hint = "fire ignite whoosh" },
	ice = { ids = { "WHOOSH_04", "SNAP" }, pitch = 1.03, volume = 0.4, hint = "frost crackle cold whoosh" },
	lightning = { ids = { "SNAP", "PING" }, pitch = 1, volume = 0.38, hint = "electric crackle snap" },
	arcane = { ids = { "SWEEP", "WHOOSH_04" }, pitch = 0.985, volume = 0.4, hint = "arcane hum swell short" },
}

-- The blow of a projectile arriving (Data/Sfx skill.impact.<style>): spells sound where they land; arrows and steel
-- keep the hit material and the weapon's hit of their damage (CombatFxController).
local IMPACT_VOICES: { [string]: Voice } = {
	fire = { ids = { "BASS" }, pitch = 1.1, volume = 0.45, hint = "small fire explosion pop" },
	ice = { ids = { "SNAP" }, pitch = 1.12, volume = 0.42, hint = "ice shatter crack" },
	lightning = { ids = { "PING" }, pitch = 1.04, volume = 0.4, hint = "electric zap impact" },
	arcane = { ids = { "SELECT_02" }, pitch = 0.9, volume = 0.4, hint = "arcane pop impact" },
	holy = { ids = { "SELECT_02" }, pitch = 1.12, volume = 0.4, hint = "holy light impact chime" },
	venom = { ids = { "SPLAT" }, pitch = 0.95, volume = 0.42, hint = "poison splat burst" },
}
-- 2026-12-23: a second layer over that blow (a Data/Sfx key): the pack's magic hit under the chime of a landing arcane
-- or holy shot.
local IMPACT_LAYERS: { [string]: string } = { arcane = "weapon.wand.hit", holy = "weapon.wand.hit" }

return table.freeze({
	MOTIONS = table.freeze(MOTIONS),
	STYLES = table.freeze(STYLES),
	WEIGHTS = table.freeze(WEIGHTS),
	SUPPORT = table.freeze(SUPPORT),
	HEALS = table.freeze(HEALS),
	WEIGHT_OF = table.freeze(WEIGHT_OF),
	LAST_WAVE_FULL = table.freeze(LAST_WAVE_FULL),
	VOICES = table.freeze(VOICES),
	IMPACT_VOICES = table.freeze(IMPACT_VOICES),
	IMPACT_LAYERS = table.freeze(IMPACT_LAYERS),
	styleOf = styleOf,
})
