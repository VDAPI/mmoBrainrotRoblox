--!strict
-- How every active skill looks (S28): VfxController plays these pieces (client/Vfx/Library) on the skill's events —
-- `cast` when the animation starts (weapon trail over the motion's trail window, glowing hands while charging), the
-- impact pieces when the server reports the blow (SkillFx without `v`), `land` when a jump lands. Sizes come from the
-- server event (radius, angle, length, width), so breakpoints that grow an area grow the effect too.
--   color: "class" | "element" (weapon element for adaptive skills, else the skill's) | "holy" | "heal" | "#hex"
--   impact pieces: slash, whirl, shockwave, cracks, burst, pillar, sparkle, aura, shield, beam, dash, dust, rune,
--     arrowRain, fan, lineBeam, skyBolt, meteor, smoke, cloud, tether (S74: a line from the caster to the target),
--     falcon (S77: the Scout's bird over the caster, Vfx/Library.falcon)
--   trigger (S77, traps only): pieces when a trap springs instead of the default shockwave + burst
--   allies (S74): pieces played on every ally of the event's `al` list, in allyColor (default: color)
--   object (S74): "banner" = the skill leaves a server object the client draws (Vfx/Library.banner)
--   shake: camera shake strength (0..1) for players near the impact (setting "Camera shake"), hitstop: melee freeze
--   sound (S111): Data/Sfx key ("skill.<id>" or a "skill.default.*" key) or "" (= "skill.<id>" when playable, else
--     the default of the skill's kind, Logic/SfxRules.skillKey)
--   S80: everyWave = impact pieces every wave plays (default: shockwave, whirl, cracks, pillar; the first wave plays
--     all); waves = circleTarget sends one impact event per wave (`n` = the wave) instead of one at the start;
--     chargeSize = the projectile grows by this much per Arcane Charge spent (`ch` of the event)
--   S112 (Data/VfxTextures): impact pieces impactFlash, sparks, groundDecal, smokePuff, magicCircle, ringWave (the new
--     Vfx/Library pieces); decal = texture key of groundDecal (default cracks), circle = texture key of magicCircle and
--     rune (default the rune of the skill's class for every color, VfxTextures.runeOf(skill.class), magicCircle when
--     the class has none), sparks = texture key of sparks (default spark)
--   S114 (Warrior and Cleric, DESIGN-16 §2.6): every skill shows three layers (core: impactFlash / burst; body: the
--     shape; trail: sparks, dust, smoke, cracks, sparkle; tests/SkillLooks); tex = { [piece] = Data/VfxTextures key }
--     (slash, whirl, impactFlash, sparks, groundDecal, smokePuff, magicCircle, rune, ringWave, aura, beam, dash, tether,
--     skyBolt: a straight textured ray instead of lightning); flash = impactFlash size; pillar = { radius, height };
--     coreDelay = seconds the core, the hitstop and the sound wait after the event (Charge: the server deals the
--     damage 0.15 s after it); landsAfter = circleTarget whose blow lands the event's `d` later (Hammer of Heaven: only
--     magicCircle / rune show at once); markRadius = the size of groundDecal / cracks instead of the event's radius (a
--     mark at the pole or the shield, not over the whole area); new pieces shieldArc (a half ring of shields on the radius) and wings (wings of
--     light behind the target); projectile "die" (two dice). The sound stays "" = skill.<id> (Data/Sfx, S114 keys).
--   S115 (Hunter and Mage): launch = where a projectile leaves ("l" / "r" / "both" hands, "weapon" = the weapon's tip;
--     default the glow's hand, else the tip); tex.projectile = the texture of its trail (default trailSoft);
--     strike = pieces of every storm strike (the lightningBurst / meteorImpact events of Thunderstorm and Wrath of
--     Elements); toss = { from, to } seconds after the cast when the snares leave the hand (they fly to the trap
--     points and land at the motion's hit); rim = arrowRain lands on the circle's rim (The Drive) instead of inside;
--     new pieces snare (a trap on the ground for the event's `d`, gone when it springs; tex.snare = iceShard for a
--     crystal) and stormCloud (a dark cloud over the circle for the event's `d`); meteor is now only the falling rock
--     (its entry lists the landing pieces and has landsAfter). Phase sounds skill.<id>.cast /
--     .trigger / .wave and skill.falcon.strike (Data/Sfx) play when they have an id. leadStrike = the main sound and
--     the shake (`shake`) play with the first strike of the cast, later strikes shake 0.3 (Wrath of Elements).

export type Entry = {
	color: string,
	sound: string,
	trail: boolean?,
	glow: { hand: "r" | "l" | "both" | "weapon", dur: number }?,
	projectile: ("orb" | "arrow" | "shard" | "bolt" | "rock" | "die")?,
	impact: { string },
	land: { string }?,
	slash: { from: number, to: number, tilt: number?, radius: number? }?,
	telegraph: ("circle" | "cone" | "line")?,
	shake: number?,
	hitstop: number?,
	size: number?,
	allies: { string }?,
	allyColor: string?,
	object: "banner"?,
	trigger: { string }?, -- S77: pieces of a trap's trapTrigger event (default: shockwave + burst)
	everyWave: { string }?, -- S80: pieces of every wave (subset of impact)
	waves: boolean?, -- S80: circleTarget, one impact event per wave
	chargeSize: number?, -- S80: projectile size per Arcane Charge spent
	decal: string?, -- S112: Data/VfxTextures key of groundDecal (kind decal)
	circle: string?, -- S112: Data/VfxTextures key of magicCircle / rune (kind beam)
	sparks: string?, -- S112: Data/VfxTextures key of sparks (kind particle)
	tex: { [string]: string }?, -- S114: piece -> Data/VfxTextures key
	flash: number?, -- S114: impactFlash size (default 3 x size)
	pillar: { radius: number, height: number }?, -- S114: the light pillar's size (default 1.5 / 14 x size)
	coreDelay: number?, -- S114: core pieces, hitstop and sound wait this long after the event
	landsAfter: boolean?, -- S114: circleTarget, the blow (all but magicCircle / rune, the shake and the sound) waits `d`
	markRadius: number?, -- S114: groundDecal / cracks size (a local mark) instead of the event's radius
	launch: ("l" | "r" | "both" | "weapon")?, -- S115: where a projectile leaves (default the glow's hand, else the tip)
	strike: { string }?, -- S115: pieces of every storm strike (lightningBurst / meteorImpact)
	leadStrike: boolean?, -- S115: the main sound and the shake wait the first strike instead of the event
	toss: { from: number, to: number }?, -- S115: snares leave the hand between these seconds, land at the hit
	rim: boolean?, -- S115: arrowRain lands on the rim of the circle (The Drive)
	-- lm: W30 (Hunter and Mage, Data/LmVfxPieces, Vfx/LmHunterMage): pieces of the gathering (castFx, from the cast's
	-- start until the release) and of the release (releaseFx, where the shot leaves), a projectile's own flight
	-- (flight) and the options of each lm piece (lmOpts[piece])
	castFx: { string }?,
	releaseFx: { string }?,
	flight: string?,
	lmOpts: { [string]: { [string]: any } }?,
	-- owner 2026-12-08 (skill signatures, Data/SgVfxPieces, Vfx/SgKit): the skill's own sg pieces draw its gathering
	-- and its blow, so the shared juice (Vfx/Juice) keeps only its light there; the camera kick and the sound stay
	sg: boolean?,
}

local function e(def: Entry): Entry
	return def
end

local SkillVfx: { [string]: Entry } = {
	-- Warrior (S114): steel and dust near the weapon and the ground, the class colour. W05: painted swooshes with a glint
	-- (slashBold / slashBoldNarrow), a jagged impact star on every blade hit (hitStar), blows into the ground throw rock
	-- chips and a rolling dust ring (rockBurst), shouts flare and send two rings out (warCry)
	-- walka-wk (Vfx/WkFx): heavy blows raise a ring of force at the target (wkShockRing), slams erupt rock spikes, throw
	-- chunks that bounce and crack the ground in a star (wkSlam, wkFissureStar), charges leave dust, scuffs and speed
	-- lines (wkChargeTrail), shields punch a disc of force (wkShieldBash), whirls drag blade streaks round the body
	-- (wkVortex), shouts expand spheres of force (wkShout), buffs keep a loop for their whole time (owner 2026-12-07:
	-- Data/StatusAuras plays it on everyone the buff reaches while it lasts), finishers show the critical star (wkCrit)
	mightyStrike = e({
		color = "class",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "wkShockRing", "sparks", "dust" },
		slash = { from = 70, to = -70, tilt = 55, radius = 7 },
		tex = { slash = "slashBoldNarrow", impactFlash = "hitStar" },
		shake = 0.25,
		hitstop = 0.07,
	}),
	battleCry = e({
		color = "#FF6A3A",
		sound = "",
		impact = { "impactFlash", "warCry", "wkShout", "sparks" }, -- the flare; the rage loop lasts with the buff (StatusAuras)
		flash = 4,
		shake = 0.2,
	}),
	charge = e({
		color = "class",
		sound = "",
		impact = { "dash", "impactFlash", "wkChargeTrail", "wkShockRing", "dust" },
		tex = { dash = "trailStreak", impactFlash = "hitStar" },
		coreDelay = 0.15,
		shake = 0.35,
		hitstop = 0.06,
	}),
	bladeWhirl = e({
		color = "class",
		sound = "",
		trail = true,
		impact = { "impactFlash", "whirl", "wkVortex", "sparks", "dust" },
		everyWave = { "whirl", "wkVortex", "sparks" },
		tex = { whirl = "slashBold", impactFlash = "hitStar" },
		hitstop = 0.04,
	}),
	cleave = e({
		color = "class",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "wkShockRing", "sparks", "dust" },
		slash = { from = 60, to = -60, tilt = 0 },
		tex = { slash = "slashBold", impactFlash = "hitStar" },
		sparks = "darkSpark",
		telegraph = "cone",
		hitstop = 0.06,
	}),
	taunt = e({
		color = "#E2483A",
		sound = "",
		impact = { "impactFlash", "warCry", "wkShout", "dust" },
		telegraph = "circle",
	}),
	earthquake = e({
		color = "#C08A4A",
		sound = "",
		trail = true,
		impact = { "impactFlash", "wkSlam", "wkFissureStar", "groundDecal", "sparks" }, -- wk: spikes, chunks, cracks
		land = { "dust" },
		telegraph = "circle",
		shake = 0.6,
		hitstop = 0.08,
	}),
	bloodlust = e({ color = "#C21F2A", sound = "", impact = { "burst", "wkShockRing", "smokePuff" }, size = 0.8 }),
	crushingBlow = e({
		color = "class",
		sound = "",
		trail = true,
		impact = { "impactFlash", "wkSlam", "groundDecal", "sparks" },
		markRadius = 3,
		tex = { impactFlash = "hitStar" },
		flash = 5,
		shake = 0.5,
		hitstop = 0.08,
		size = 0.6,
	}),
	lastBastion = e({
		color = "#E8C25A",
		sound = "",
		impact = { "impactFlash", "shield", "wkShockRing", "dust", "groundDecal" },
		allies = { "shield" }, -- S73 bastionCover: allies behind the back (al of the buff event)
		size = 0.5,
	}),
	titansWrath = e({
		color = "#E8C25A",
		sound = "",
		trail = true,
		impact = { "impactFlash", "wkSlam", "wkFissureStar", "groundDecal", "dust" },
		everyWave = { "impactFlash", "wkSlam", "wkFissureStar", "groundDecal" },
		land = { "dust" },
		telegraph = "circle",
		shake = 0.7,
		hitstop = 0.06,
	}),
	-- S74 path skills (ROZWOJ 10.3-10.5)
	intercept = e({
		color = "#E8C25A",
		sound = "",
		-- shield on `t`: the protected ally (the Warrior himself in the self variant); 10A: the second ally's own line
		impact = { "dash", "tether", "shield", "impactFlash", "wkChargeTrail", "dust" },
		tex = { dash = "trailStreak", tether = "beamHoly", impactFlash = "hitStar" },
		allies = { "shield", "tether" },
	}),
	shieldWall = e({
		color = "#E8C25A",
		sound = "",
		impact = { "impactFlash", "shieldArc", "wkShout", "dust", "cracks" },
		allies = { "shield" },
		markRadius = 3,
		telegraph = "circle",
		shake = 0.35,
	}),
	rend = e({
		color = "#C21F2A",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "wkShockRing", "wkCrit", "sparks" },
		slash = { from = 70, to = -70, tilt = 80, radius = 7 },
		tex = { slash = "slashBoldNarrow", impactFlash = "hitStar" },
		sparks = "darkSpark",
		shake = 0.3,
		hitstop = 0.08,
	}),
	carnage = e({
		color = "#8E1B1B",
		sound = "",
		impact = { "burst", "wkShockRing", "smokePuff", "sparks" },
		sparks = "darkSpark",
	}),
	warBanner = e({
		color = "class",
		sound = "",
		impact = { "impactFlash", "wkShout", "dust", "groundDecal" },
		markRadius = 2.5,
		object = "banner",
		shake = 0.25,
	}),
	advanceOrder = e({
		color = "class",
		sound = "",
		impact = { "impactFlash", "warCry", "wkFissureStar", "sparks" },
		allies = { "aura" },
		allyColor = "#E8C25A",
		telegraph = "circle",
		shake = 0.4,
	}),
	-- S143 (DESIGN-18 §6.2): the Warrior pools' new skills from the existing pieces: the shield school gold (the
	-- Guardian's colour), the two-handed school dark red and steel
	shieldSweep = e({
		color = "#E8C25A",
		sound = "",
		impact = { "impactFlash", "shieldArc", "wkShieldBash", "sparks" },
		tex = { impactFlash = "hitStar" },
		markRadius = 3,
		telegraph = "cone",
		shake = 0.2,
		hitstop = 0.05,
	}),
	shieldBash = e({
		color = "#E8C25A",
		sound = "",
		impact = { "impactFlash", "wkShieldBash", "wkShockRing", "sparks" },
		tex = { impactFlash = "hitStar" },
		flash = 4,
		size = 0.6,
		shake = 0.3,
		hitstop = 0.08,
	}),
	vindicate = e({
		color = "#E8C25A",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "pillar", "wkShockRing", "sparks" },
		slash = { from = 70, to = -70, tilt = 55, radius = 7 },
		tex = { slash = "slashBoldNarrow", impactFlash = "hitStar" },
		pillar = { radius = 1.5, height = 8 },
		shake = 0.35,
		hitstop = 0.08,
	}),
	brutalStrike = e({
		color = "class",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "wkShockRing", "wkDebris", "dust", "smokePuff" },
		slash = { from = 80, to = -60, tilt = 70, radius = 8 },
		tex = { slash = "slashBold", impactFlash = "hitStar" },
		shake = 0.3,
		hitstop = 0.08,
	}),
	sunder = e({
		color = "#8E6B4A",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "wkFissure", "rockBurst", "sparks" },
		slash = { from = 40, to = -80, tilt = 30, radius = 7 },
		tex = { slash = "slashBoldNarrow", impactFlash = "hitStar" },
		sparks = "darkSpark",
		markRadius = 2.5,
		shake = 0.3,
		hitstop = 0.07,
	}),
	warStomp = e({
		color = "#C08A4A",
		sound = "",
		impact = { "impactFlash", "wkSlam", "wkFissureStar", "cracks" },
		land = { "dust" },
		telegraph = "circle",
		shake = 0.5,
		hitstop = 0.06,
	}),
	execute = e({
		color = "#8E1B1B",
		sound = "",
		trail = true,
		impact = { "impactFlash", "slash", "wkCrit", "smokePuff", "sparks" },
		flash = 5,
		slash = { from = 90, to = -90, tilt = 85, radius = 8 },
		tex = { slash = "slashBold", impactFlash = "hitStar" },
		sparks = "darkSpark",
		shake = 0.45,
		hitstop = 0.08,
	}),
	-- Hunter (S115): the class colour, forest green and brown; arrows with a thin bright streak (trailStreak), sparks,
	-- dust and feathers; magic light only on Storm Arrow and the marks. Arrows leave the bow in the left hand.
	-- W06: arrows are wooden shafts with a glowing head and vanes (Vfx/Library), every arrow and bolt hit shows the
	-- jagged impact star, the woodland skills whirl leaves up (leafBurst), heavy bolts bite the ground (rockBurst)
	aimedShot = e({
		color = "class",
		sound = "",
		glow = { hand = "l", dur = 0.55 },
		projectile = "arrow",
		launch = "l",
		impact = { "impactFlash", "sparks", "dust", "lmStuckArrow", "lmSplinters" },
		tex = { projectile = "trailStreak", impactFlash = "hitStar" },
		flash = 1.8,
		size = 0.6,
		castFx = { "lmCharge" }, -- W30
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmCharge = { count = 3, size = 0.7, reach = 1.4 }, lmMuzzle = { size = 1.2, puff = true } }, -- W30
	}),
	doubleShot = e({
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "impactFlash", "sparks", "lmSplinters" },
		tex = { projectile = "trailStreak", impactFlash = "hitStar" },
		flash = 1.2,
		size = 0.4,
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmMuzzle = { size = 0.8 }, lmSplinters = { count = 4 } }, -- W30
	}),
	disengage = e({
		color = "class",
		sound = "",
		impact = { "dash", "impactFlash", "sparks", "leafBurst", "lmAfterimage" },
		land = { "dust" },
		tex = { dash = "trailStreak" },
		sparks = "feather",
		flash = 1.5,
	}),
	arrowRain = e({
		color = "class",
		sound = "",
		impact = { "arrowRain", "impactFlash", "dust", "leafBurst", "lmRainShadow" },
		tex = { impactFlash = "hitStar" },
		coreDelay = 0.15, -- the first arrows reach the ground (Vfx/Library.projectile, ARROW_FALL)
		telegraph = "circle",
		flash = 2,
		releaseFx = { "lmSkyVolley" }, -- W30
	}),
	venomArrow = e({
		color = "element",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "impactFlash", "cloud", "lmVenomSplash" },
		tex = { projectile = "beamPoison" },
		flash = 1.6,
		size = 0.6,
		releaseFx = { "lmMuzzle" }, -- W30
	}),
	frostTrap = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "snare", "rune", "lmTrapArm" },
		trigger = { "impactFlash", "ringWave", "sparks", "groundDecal", "lmIceSpikes" },
		tex = { snare = "iceShard" },
		sparks = "iceShard",
		flash = 1.5,
		size = 0.5,
		lmOpts = { lmIceSpikes = { mode = "cluster", size = 0.8 } }, -- W30
	}),
	piercingArrow = e({
		color = "class",
		sound = "",
		glow = { hand = "l", dur = 0.4 },
		impact = { "impactFlash", "lineBeam", "groundDecal", "sparks", "lmShockRings" },
		tex = { lineBeam = "trailStreak", impactFlash = "hitStar" },
		telegraph = "line",
		markRadius = 2.5,
		flash = 2,
		shake = 0.2,
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmMuzzle = { size = 1.3 } }, -- W30
	}),
	huntersMark = e({
		color = "#E2483A",
		sound = "",
		impact = { "impactFlash", "pillar", "sparkle", "lmReticle" },
		pillar = { radius = 0.5, height = 10 },
		flash = 1.5,
		size = 0.5,
		lmOpts = { lmReticle = { seconds = 2.5 } }, -- W30
	}),
	volley = e({
		color = "class",
		sound = "",
		impact = { "fan", "impactFlash", "sparks", "lmGust" },
		tex = { impactFlash = "hitStar" },
		coreDelay = 0.12, -- the first arrows reach the cone
		telegraph = "cone",
		flash = 1.6,
		releaseFx = { "lmMuzzle" }, -- W30
	}),
	camouflage = e({
		color = "#5F7A4A",
		sound = "",
		impact = { "smokePuff", "aura", "leafBurst", "lmAfterimage" },
		tex = { aura = "smoke" },
		lmOpts = { lmAfterimage = { count = 1 } }, -- W30
	}),
	stormArrow = e({
		color = "element",
		sound = "",
		glow = { hand = "l", dur = 0.6 },
		projectile = "bolt",
		launch = "l",
		impact = { "impactFlash", "sparks", "lmForkBolt", "lmArcCrawl" },
		tex = { projectile = "beamLightning" },
		flash = 2.4,
		shake = 0.35,
		castFx = { "lmCharge" }, -- W30
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmCharge = { crackle = true, size = 0.8 }, lmForkBolt = { mode = "sky", width = 0.32, forks = 3 } }, -- W30
	}),
	-- S77 (ROZWOJ 11.3-11.5): path skills of the Hunter
	drawBead = e({
		color = "#E2483A",
		sound = "",
		impact = { "impactFlash", "rune", "sparkle", "lmReticle" },
		flash = 1.2,
		size = 0.5,
		lmOpts = { lmReticle = { reach = 6, seconds = 1.2 } }, -- W30
	}),
	heartseeker = e({
		color = "#E2483A",
		sound = "",
		glow = { hand = "l", dur = 1.5 }, -- an aimed cast lasts the event's `ct` instead
		projectile = "arrow",
		launch = "l",
		impact = { "impactFlash", "beam", "sparks", "lmStuckArrow", "lmShockRings" },
		tex = { projectile = "trailStreak", beam = "trailStreak", impactFlash = "hitStar" },
		sparks = "darkSpark",
		flash = 3,
		shake = 0.3,
		size = 0.8,
		castFx = { "lmCharge" }, -- W30
		releaseFx = { "lmSpiral", "lmMuzzle" }, -- W30
		lmOpts = {
			lmCharge = { count = 5, reach = 2.2 },
			lmMuzzle = { size = 1.4 },
			lmStuckArrow = { size = 1.2, seconds = 1.6 },
		}, -- W30
	}),
	venomSnare = e({
		color = "element",
		sound = "",
		toss = { from = 0.14, to = 0.14 },
		impact = { "impactFlash", "snare", "rune", "lmTrapArm" },
		trigger = { "impactFlash", "cloud", "sparks", "lmVenomSplash" },
		flash = 1.4,
		size = 0.5,
	}),
	snarefield = e({
		color = "class",
		sound = "",
		toss = { from = 0.2, to = 0.4 },
		impact = { "impactFlash", "snare", "rune", "lmTrapArm" },
		trigger = { "impactFlash", "groundDecal", "sparks", "leafBurst", "lmSpringJaws" },
		flash = 1.2,
		size = 0.4,
		lmOpts = { lmTrapArm = { reach = 2 } }, -- W30
	}),
	falcon = e({
		color = "#C8A060",
		sound = "",
		impact = { "impactFlash", "falcon", "sparks", "leafBurst", "lmWindRibbons" },
		sparks = "feather",
		flash = 1.2,
		size = 0.6,
		lmOpts = { lmWindRibbons = { feathers = true, height = 6 } }, -- W30
	}),
	drive = e({
		color = "class",
		sound = "",
		rim = true,
		impact = { "arrowRain", "impactFlash", "ringWave", "dust", "lmRainShadow" },
		tex = { impactFlash = "hitStar" },
		coreDelay = 0.15,
		telegraph = "circle",
		flash = 2.4,
		shake = 0.25,
		releaseFx = { "lmSkyVolley" }, -- W30
		lmOpts = { lmSkyVolley = { count = 8 } }, -- W30
	}),
	-- S144 (DESIGN-18 §6.3): the Hunter pools' new skills from the existing pieces: the Bow's in the class colour and the
	-- wind's pale green, the Crossbow's in iron brown and the poison's green
	heavyBolt = e({
		color = "#7A5C3A",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "impactFlash", "sparks", "rockBurst", "lmShockRings", "lmSplinters" },
		tex = { projectile = "trailStreak", impactFlash = "hitStar" },
		markRadius = 1.5,
		flash = 2.2,
		size = 0.7,
		shake = 0.15,
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = {
			lmMuzzle = { size = 1.4, puff = true },
			lmShockRings = { count = 3, size = 0.8 },
			lmSplinters = { metal = true },
		}, -- W30
	}),
	pinningShot = e({
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "impactFlash", "groundDecal", "sparks", "leafBurst", "lmPinRing", "lmStuckArrow" },
		tex = { projectile = "trailStreak", impactFlash = "hitStar" },
		markRadius = 1.5,
		flash = 1.4,
		size = 0.5,
		releaseFx = { "lmMuzzle" }, -- W30
	}),
	windstep = e({
		color = "#A8D8C0",
		sound = "",
		impact = { "impactFlash", "dash", "smokePuff", "leafBurst", "lmWindRibbons", "lmAfterimage" },
		land = { "dust" },
		tex = { dash = "trailStreak" },
		flash = 1.2,
		lmOpts = { lmAfterimage = { count = 2 } }, -- W30
	}),
	netShot = e({
		color = "#7A5C3A",
		sound = "",
		impact = { "impactFlash", "ringWave", "groundDecal", "lmNet" },
		tex = { impactFlash = "hitStar" },
		telegraph = "circle",
		flash = 1.6,
		shake = 0.1,
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmMuzzle = { puff = true } }, -- W30
	}),
	deadlyBolt = e({
		color = "#5E8C2A",
		sound = "",
		glow = { hand = "l", dur = 0.45 },
		projectile = "arrow",
		launch = "l",
		impact = { "burst", "cloud", "sparks", "lmVenomSplash", "lmStuckArrow" },
		tex = { projectile = "beamPoison" },
		sparks = "darkSpark",
		flash = 2.6,
		size = 0.7,
		shake = 0.3,
		castFx = { "lmCharge" }, -- W30
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmCharge = { count = 3, size = 0.8 }, lmStuckArrow = { bolt = true } }, -- W30
	}),
	-- Mage (S115): the weapon's element (adaptive) or the skill's, arcane violet and blue; energy gathers in the hands or
	-- at the weapon's tip and the bolt leaves from there. Owner 2026-12-08 (skill signatures, Vfx/SgMage, Data/SgVfxMage):
	-- every skill gathers in its own way (castFx) and lands its own shape; four schools that read at a glance: fire
	-- (flames, embers, black smoke: sgmHeatFlash / sgmCinders), ice (shards, frost mist, crystals: sgmFrostFlash /
	-- sgmRime), lightning (textured bolts, sparks, violet-white flashes: sgmStormCore / sgmStatic), arcane (stars, runes,
	-- magic circles: sgmArcaneCore / sgmMotes); element-adaptive skills take the weapon's school (sgmElemCore /
	-- sgmElemAsh). The old neon-part lm pieces and the glowing hand orbs gave way (the gathering hand of a cast: SgMage.HAND).
	firebolt = e({
		color = "element",
		sound = "",
		projectile = "orb",
		launch = "weapon",
		impact = { "sgmHeatFlash", "sgmFireboltHit", "sgmCinders" },
		size = 0.7,
		castFx = { "sgmFireboltCast" },
		releaseFx = { "sgmFireboltShot" },
		sg = true,
	}),
	iceShard = e({
		color = "element",
		sound = "",
		projectile = "shard",
		launch = "both",
		impact = { "sgmFrostFlash", "sgmIceShardBurst", "sgmRime" },
		size = 0.7,
		castFx = { "sgmIceShardCast" },
		releaseFx = { "sgmIceShardShot" },
		sg = true,
	}),
	blink = e({
		color = "#B07CFF",
		sound = "",
		impact = { "sgmArcaneCore", "sgmBlink", "sgmMotes" },
		castFx = { "sgmBlinkCast" },
		sg = true,
	}),
	fireball = e({
		color = "element",
		sound = "",
		projectile = "orb",
		launch = "both",
		impact = { "sgmHeatFlash", "sgmFireballBlast", "sgmCinders" },
		landsAfter = true, -- the orb flies the event's `d` (Offense.circleTarget, CIRCLE_PROJECTILE_SPEED)
		telegraph = "circle",
		shake = 0.35,
		size = 1.4,
		castFx = { "sgmFireballCast" },
		releaseFx = { "sgmFireballShot" },
		sg = true,
	}),
	-- the link's lightning comes from the VfxController chain branch; these pieces play on every target
	chainLightning = e({
		color = "element",
		sound = "",
		impact = { "sgmStormCore", "sgmChainLink", "sgmStatic" },
		castFx = { "sgmChainLightningCast" },
		sg = true,
	}),
	manaShield = e({
		color = "#6FA8FF",
		sound = "",
		impact = { "sgmArcaneCore", "sgmManaShield", "sgmMotes" },
		castFx = { "sgmManaShieldCast" },
		sg = true,
	}),
	frostNova = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmFrostNova", "sgmRime" },
		telegraph = "circle",
		shake = 0.3,
		castFx = { "sgmFrostNovaCast" },
		sg = true,
	}),
	meteor = e({
		color = "element",
		sound = "",
		impact = { "sgmMeteorRift", "meteor", "sgmHeatFlash", "sgmMeteorCrash", "sgmCinders" },
		landsAfter = true, -- the rock falls the event's `d` (1 s, 0.5 s with 5A): the blow, the shake and the sound then
		telegraph = "circle",
		shake = 0.8,
		castFx = { "sgmMeteorCast" },
		sg = true,
	}),
	-- Thunderstorm (id firewall): the cloud over the circle, a bolt from it on a random enemy every wave (strike)
	firewall = e({
		color = "element",
		sound = "",
		impact = { "stormCloud", "sgmThunderstormField" },
		strike = { "sgmStormCore", "sgmThunderstormBolt", "sgmStatic" },
		telegraph = "circle",
		castFx = { "sgmThunderstormCast" },
		sg = true,
	}),
	evocation = e({
		color = "#6FA8FF",
		sound = "",
		impact = { "sgmArcaneCore", "sgmEvocation", "sgmMotes" },
		sg = true,
	}),
	meteorStorm = e({
		color = "element",
		sound = "",
		impact = { "sgmStormRift" },
		strike = { "sgmHeatFlash", "sgmStormRock", "sgmCinders" },
		leadStrike = true,
		telegraph = "circle",
		shake = 0.5,
		castFx = { "sgmMeteorStormCast" },
		sg = true,
	}),
	-- S140 (DESIGN-18 §6.1, docs/WYGLAD.md §3): the fire pool's new skills in the fire colour (Elements.COLORS.fire
	-- through color "element")
	flameWave = e({
		color = "element",
		sound = "",
		impact = { "sgmHeatFlash", "sgmFlameWave", "sgmCinders" },
		telegraph = "cone",
		shake = 0.2,
		castFx = { "sgmFlameWaveCast" },
		sg = true,
	}),
	emberShield = e({
		color = "element",
		sound = "",
		impact = { "sgmHeatFlash", "sgmEmberRing", "sgmCinders" },
		castFx = { "sgmEmberShieldCast" },
		sg = true,
	}),
	pyroblast = e({
		color = "element",
		sound = "",
		projectile = "orb",
		launch = "both",
		impact = { "sgmHeatFlash", "sgmPyroblastBlast", "sgmCinders" },
		shake = 0.4,
		size = 1.7,
		castFx = { "sgmPyroblastCast" },
		releaseFx = { "sgmPyroblastShot" },
		sg = true,
	}),
	combustion = e({
		color = "element",
		sound = "",
		impact = { "sgmHeatFlash", "sgmCombustion", "sgmCinders" },
		shake = 0.3,
		castFx = { "sgmCombustionCast" },
		sg = true,
	}),
	immolate = e({
		color = "element",
		sound = "",
		impact = { "sgmHeatFlash", "sgmImmolatePillar", "sgmCinders" },
		castFx = { "sgmImmolateCast" },
		sg = true,
	}),
	-- S141 (DESIGN-18 §6.1, docs/WYGLAD.md §3): the ice pool's new skills in the ice colour (Elements.COLORS.ice through
	-- color "element")
	hailstorm = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmHail", "sgmRime" },
		everyWave = { "sgmHail" },
		waves = true,
		telegraph = "circle",
		shake = 0.15,
		castFx = { "sgmHailCast" },
		sg = true,
	}),
	iceBarrier = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmIceBarrier", "sgmRime" },
		castFx = { "sgmIceBarrierCast" },
		sg = true,
	}),
	glacialSpike = e({
		color = "element",
		sound = "",
		projectile = "shard",
		launch = "both",
		impact = { "sgmFrostFlash", "sgmGlacialBurst", "sgmRime" },
		shake = 0.35,
		size = 1.6,
		castFx = { "sgmGlacialSpikeCast" },
		releaseFx = { "sgmGlacialSpikeShot" },
		sg = true,
	}),
	frozenOrb = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmFrozenOrb", "sgmRime" },
		everyWave = { "sgmFrozenOrb" },
		waves = true,
		telegraph = "circle",
		size = 0.8,
		castFx = { "sgmFrozenOrbCast" },
		sg = true,
	}),
	deepFreeze = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmDeepFreeze", "sgmRime" },
		shake = 0.2,
		castFx = { "sgmDeepFreezeCast" },
		sg = true,
	}),
	shatter = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmShatter", "sgmRime" },
		shake = 0.3,
		castFx = { "sgmShatterCast" },
		sg = true,
	}),
	blizzard = e({
		color = "element",
		sound = "",
		impact = { "sgmFrostFlash", "sgmBlizzard", "sgmRime" },
		everyWave = { "sgmBlizzard" },
		waves = true,
		telegraph = "circle",
		shake = 0.4,
		castFx = { "sgmBlizzardCast" },
		sg = true,
	}),
	-- S142 (DESIGN-18 §6.1, docs/WYGLAD.md §3): the lightning pool's new skills in the lightning colour
	-- (Elements.COLORS.lightning through color "element")
	lightningBolt = e({
		color = "element",
		sound = "",
		projectile = "bolt",
		launch = "weapon",
		impact = { "sgmStormCore", "sgmLightningBoltHit", "sgmStatic" },
		size = 0.6,
		castFx = { "sgmLightningBoltCast" },
		releaseFx = { "sgmLightningBoltShot" },
		sg = true,
	}),
	staticShock = e({
		color = "element",
		sound = "",
		impact = { "sgmStormCore", "sgmStaticShock", "sgmStatic" },
		shake = 0.15,
		castFx = { "sgmStaticShockCast" },
		sg = true,
	}),
	stormArmor = e({
		color = "element",
		sound = "",
		impact = { "sgmStormCore", "sgmStormArmor", "sgmStatic" },
		castFx = { "sgmStormArmorCast" },
		sg = true,
	}),
	thunderStrike = e({
		color = "element",
		sound = "",
		impact = { "sgmThunderMark", "sgmStormCore", "sgmThunderStrike", "sgmStatic" },
		landsAfter = true, -- the bolt falls the event's `d` (0.5 s): the blow, the shake and the sound then
		shake = 0.45,
		castFx = { "sgmThunderStrikeCast" },
		sg = true,
	}),
	ballLightning = e({
		color = "element",
		sound = "",
		impact = { "sgmStormCore", "sgmBallLightning", "sgmStatic" },
		everyWave = { "sgmBallLightning" },
		waves = true,
		telegraph = "circle",
		size = 0.7,
		castFx = { "sgmBallLightningCast" },
		sg = true,
	}),
	lightningLance = e({
		color = "element",
		sound = "",
		impact = { "sgmStormCore", "sgmLightningLance", "sgmStatic" },
		telegraph = "line",
		shake = 0.35,
		castFx = { "sgmLightningLanceCast" },
		sg = true,
	}),
	tempest = e({
		color = "element",
		sound = "",
		impact = { "stormCloud", "sgmTempestEye" },
		strike = { "sgmStormCore", "sgmTempestBolt", "sgmStatic" },
		leadStrike = true,
		telegraph = "circle",
		shake = 0.5,
		castFx = { "sgmTempestCast" },
		sg = true,
	}),
	-- S80 (ROZWOJ 12.4, 12.5)
	elementalVortex = e({
		color = "element",
		sound = "",
		impact = { "sgmElemCore", "sgmVortex", "sgmElemAsh" },
		everyWave = { "sgmVortex" },
		castFx = { "sgmVortexCast" },
		sg = true,
	}),
	cataclysm = e({
		color = "element",
		sound = "",
		impact = { "sgmCataclysmRift", "meteor", "sgmElemCore", "sgmCataclysmBlow", "sgmElemAsh" },
		everyWave = { "meteor", "sgmElemCore", "sgmCataclysmBlow", "sgmElemAsh" },
		telegraph = "circle",
		waves = true,
		landsAfter = true, -- every wave's rock falls the wave event's `d` (0.2 s)
		shake = 0.7,
		castFx = { "sgmCataclysmCast" },
		sg = true,
	}),
	arcaneDischarge = e({
		color = "#B07CFF",
		sound = "",
		projectile = "orb",
		launch = "weapon",
		size = 0.8,
		chargeSize = 0.15,
		impact = { "sgmArcaneCore", "sgmArcaneBurst", "sgmMotes" },
		castFx = { "sgmArcaneDischargeCast" },
		releaseFx = { "sgmArcaneMissiles" },
		sg = true,
	}),
	-- the ray itself comes from the VfxController beam branch (tex.beam); the sg pieces play every tick
	arcaneTorrent = e({
		color = "#B07CFF",
		sound = "",
		impact = { "sgmArcaneCore", "beam", "sgmArcaneTorrent", "sgmMotes" },
		tex = { beam = "beamArcane" },
		sg = true,
	}),
	-- Cleric (S114): light from above and from the hands, little dust; holy gold, heal green, the Cleric's rune
	-- walka-wk (Vfx/WkFx): columns of light from the sky (wkHolyBeam), heals raise a halo with motes spiralling up
	-- (wkHealBurst), blessings and channels keep the turning rune and rising motes (wkHolyLoop, wkGuardLoop), domes of
	-- light (wkNova), a sword and a hammer of light fall from the sky (wkSkySword, wkSkyHammer), chains of light
	-- (wkChains), feathers of light (wkFeathers), sanctified ground (wkGroundGlow)
	holyStrike = e({
		color = "holy",
		sound = "",
		trail = true,
		impact = { "impactFlash", "wkHolyBeam", "wkShockRing", "sparks" },
		tex = { impactFlash = "hitStar" },
		hitstop = 0.06,
		size = 0.5,
	}),
	heal = e({
		color = "heal",
		sound = "",
		glow = { hand = "l", dur = 0.3 },
		impact = { "impactFlash", "beam", "wkHealBurst", "sparkle" },
		size = 0.6,
	}),
	renew = e({
		color = "heal",
		sound = "",
		glow = { hand = "both", dur = 0.35 },
		impact = { "impactFlash", "wkHealBurst", "sparkle" },
		size = 0.5,
	}),
	radiance = e({
		color = "holy",
		sound = "",
		glow = { hand = "weapon", dur = 0.3 },
		impact = { "impactFlash", "wkNova", "ringWave", "sparks" },
		pillar = { radius = 2.4, height = 9 },
		telegraph = "circle",
	}),
	circleOfLight = e({
		color = "heal",
		sound = "",
		impact = { "impactFlash", "magicCircle", "wkHealBurst", "sparkle" },
	}),
	purify = e({
		color = "#F4F1E0",
		sound = "",
		impact = { "impactFlash", "wkHealBurst", "sparks", "smokePuff" },
		tex = { impactFlash = "rays" },
		size = 0.5,
	}),
	auraOfEndurance = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "wkHealBurst", "sparks" },
	}),
	resurrection = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "wkHolyBeam", "wkHealBurst", "wkFeathers" },
		tex = { impactFlash = "glow" },
		size = 1.4,
	}),
	shieldOfFaith = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "shield", "wkHealBurst", "sparkle" },
		size = 0.6,
	}),
	judgement = e({
		color = "holy",
		sound = "",
		trail = true,
		impact = { "impactFlash", "wkSkySword", "wkSlam", "groundDecal" },
		markRadius = 2.5,
		land = { "dust" },
		shake = 0.5,
		hitstop = 0.08,
		size = 0.6,
	}),
	prayer = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "magicCircle", "holyBurst", "wkHolyLoop", "sparkle" },
		size = 0.6,
	}), -- W07
	divineIntervention = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "wkHolyBeam", "holyBurst", "sparkle" },
		flash = 6,
		shake = 0.3,
		size = 2,
	}),
	-- S70 (ROZWOJ 9.3–9.5)
	sanctuary = e({
		color = "heal",
		sound = "",
		impact = { "impactFlash", "magicCircle", "wkGroundGlow", "sparkle" },
		telegraph = "circle",
	}),
	guardianAngel = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "wings", "wkFeathers", "sparkle" },
		allies = { "wings" }, -- behind every ally of the groupBuff event's `al`
		size = 1.6,
	}),
	fortuneDice = e({
		color = "#E8C25A",
		sound = "",
		projectile = "die",
		impact = { "burst", "rune", "wkNova", "sparkle" },
		size = 0.6,
	}),
	wheelOfFortune = e({
		color = "#E8C25A",
		sound = "",
		impact = { "impactFlash", "magicCircle", "wkHolyBeam", "sparks" },
		circle = "magicCircle",
		flash = 5,
		shake = 0.3,
		size = 2.2,
	}),
	brandOfLight = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "rune", "wkShockRing", "sparks" },
		size = 0.5,
	}),
	hammerOfHeaven = e({
		color = "holy",
		sound = "",
		trail = true,
		impact = { "magicCircle", "impactFlash", "wkSkyHammer", "wkSlam", "dust" },
		landsAfter = true,
		land = { "dust" },
		telegraph = "circle",
		flash = 6,
		shake = 0.6,
		hitstop = 0.08,
		size = 0.9,
	}),
	-- S145 (DESIGN-18 §6.4): the Cleric pools' new skills from the existing pieces (holy gold, heal green, white light)
	-- W07: heals and blessings open rays of light with rising motes (holyBurst), hammer blows show the impact star,
	-- blows from the sky break the ground (rockBurst), blinding light flashes as rays
	lightRay = e({
		color = "holy",
		sound = "",
		glow = { hand = "l", dur = 0.25 },
		projectile = "orb",
		launch = "l",
		impact = { "impactFlash", "wkShockRing", "sparks", "sparkle" },
		tex = { projectile = "beamHoly" },
		flash = 1.4,
		size = 0.5,
	}),
	blindingLight = e({
		color = "#FFF6D0",
		sound = "",
		impact = { "impactFlash", "fan", "wkShockRing", "sparkle" },
		tex = { impactFlash = "rays" },
		telegraph = "cone",
		flash = 4,
	}),
	miracle = e({
		color = "heal",
		sound = "",
		glow = { hand = "both", dur = 1.2 },
		impact = { "impactFlash", "wkHolyBeam", "wkHealBurst", "sparks" },
		flash = 4,
		size = 1.2,
	}),
	consecrate = e({
		color = "holy",
		sound = "",
		trail = true,
		impact = { "impactFlash", "wkNova", "ringWave", "groundDecal", "sparks" },
		everyWave = { "ringWave", "sparks" },
		telegraph = "circle",
		flash = 2,
	}),
	holyChains = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "wkChains", "sparks" },
		flash = 1.6,
		size = 0.6,
	}),
	holyNova = e({
		color = "holy",
		sound = "",
		impact = { "impactFlash", "wkNova", "holyBurst", "sparkle" },
		telegraph = "circle",
		flash = 5,
		shake = 0.2,
	}),
	rebuke = e({
		color = "#F4F1E0",
		sound = "",
		impact = { "impactFlash", "fan", "wkShockRing", "smokePuff" },
		tex = { impactFlash = "hitStar" },
		telegraph = "cone",
		flash = 2.4,
		shake = 0.2,
	}),
}

return table.freeze(SkillVfx)
