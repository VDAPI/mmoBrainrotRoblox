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
	-- owner 2026-12-08 (skill signatures, Vfx/SgWarrior, Data/SgVfxWarrior): every Warrior skill draws its own wind-up
	-- (castFx) and its own core, body and trail (sgw pieces: textured particles, beams, trails and ground images; the
	-- wk pieces' neon spikes, chunks and force spheres, the force-field shields and the shared flash, sparks and dust
	-- are gone from the class). Steel and white-hot sparks on blade hits, dust and stone on slams, heat and embers on
	-- rage, golden light on the shield school, dark crimson energy on the two-handed school. The painted swoosh (slash)
	-- stays on single blade blows, the banner object on War Banner.
	mightyStrike = e({
		color = "class",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwMightyStrikeCast" },
		impact = { "sgwMightyStrikeCore", "slash", "sgwMightyStrikeArc", "sgwMightyStrikeShower" },
		slash = { from = 70, to = -70, tilt = 55, radius = 7 },
		tex = { slash = "slashBoldNarrow" },
		shake = 0.25,
		hitstop = 0.07,
	}),
	battleCry = e({
		color = "#FF6A3A",
		sound = "",
		sg = true,
		castFx = { "sgwBattleCryCast" },
		impact = { "sgwBattleCryCore", "sgwBattleCryRings", "sgwBattleCryHeat" }, -- the rage loop lasts with the buff (StatusAuras)
		shake = 0.2,
	}),
	charge = e({
		color = "class",
		sound = "",
		sg = true,
		castFx = { "sgwChargeCast" },
		impact = { "sgwChargeRush", "sgwChargeImpact", "sgwChargeDust" },
		coreDelay = 0.15,
		shake = 0.35,
		hitstop = 0.06,
	}),
	bladeWhirl = e({
		color = "class",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwBladeWhirlCast" },
		impact = { "sgwBladeWhirlCore", "sgwBladeWhirlTornado", "sgwBladeWhirlDust" },
		everyWave = { "sgwBladeWhirlTornado", "sgwBladeWhirlDust" },
		hitstop = 0.04,
	}),
	cleave = e({
		color = "class",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwCleaveCast" },
		impact = { "sgwCleaveCore", "sgwCleaveFan", "sgwCleaveDust" },
		telegraph = "cone",
		hitstop = 0.06,
	}),
	taunt = e({
		color = "#E2483A",
		sound = "",
		sg = true,
		castFx = { "sgwTauntCast" },
		impact = { "sgwTauntPulse", "sgwTauntPull", "sgwTauntEmbers" },
		telegraph = "circle",
	}),
	earthquake = e({
		color = "#C08A4A",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwEarthquakeCast" },
		impact = { "sgwEarthquakeCore", "sgwEarthquakeRoll", "sgwEarthquakeSettle" },
		telegraph = "circle",
		shake = 0.6,
		hitstop = 0.08,
	}),
	bloodlust = e({
		color = "#C21F2A",
		sound = "",
		sg = true,
		castFx = { "sgwBloodlustCast" },
		impact = { "sgwBloodlustFlare", "sgwBloodlustMist", "sgwBloodlustEmbers" },
	}),
	crushingBlow = e({
		color = "class",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwCrushingBlowCast" },
		impact = { "sgwCrushingBlowCore", "sgwCrushingBlowImpact", "sgwCrushingBlowDust" },
		shake = 0.5,
		hitstop = 0.08,
	}),
	lastBastion = e({
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "sgwLastBastionCast" },
		impact = { "sgwLastBastionFlare", "sgwLastBastionDome", "sgwLastBastionMotes" },
		allies = { "sgwLastBastionMotes" }, -- S73 bastionCover: allies behind the back (al of the buff event)
	}),
	titansWrath = e({
		color = "#E8C25A",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwTitansWrathCast" },
		impact = { "sgwTitansWrathCore", "sgwTitansWrathWave", "sgwTitansWrathEmbers" },
		everyWave = { "sgwTitansWrathCore", "sgwTitansWrathWave" },
		telegraph = "circle",
		shake = 0.7,
		hitstop = 0.06,
	}),
	-- S74 path skills (ROZWOJ 10.3-10.5)
	intercept = e({
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "sgwInterceptCast" },
		-- the ward on `t`: the protected ally (the Warrior himself in the self variant); 10A: the second ally's own
		impact = { "sgwInterceptLeap", "sgwInterceptLand", "sgwInterceptWard" },
		allies = { "sgwInterceptWard" },
	}),
	shieldWall = e({
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "sgwShieldWallCast" },
		impact = { "sgwShieldWallFlash", "sgwShieldWallPlates", "sgwShieldWallDust" },
		allies = { "sgwShieldWallAlly" },
		telegraph = "circle",
		shake = 0.35,
	}),
	rend = e({
		color = "#C21F2A",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwRendCast" },
		impact = { "sgwRendCore", "slash", "sgwRendTear", "sgwRendMist" },
		slash = { from = 70, to = -70, tilt = 80, radius = 7 },
		tex = { slash = "slashBoldNarrow" },
		shake = 0.3,
		hitstop = 0.08,
	}),
	carnage = e({
		color = "#8E1B1B",
		sound = "",
		sg = true,
		castFx = { "sgwCarnageCast" },
		impact = { "sgwCarnageCore", "sgwCarnageVortex", "sgwCarnageHaze" },
	}),
	warBanner = e({
		color = "class",
		sound = "",
		sg = true,
		castFx = { "sgwWarBannerCast" },
		impact = { "sgwWarBannerCore", "sgwWarBannerColumn", "sgwWarBannerMotes" },
		object = "banner",
		shake = 0.25,
	}),
	advanceOrder = e({
		color = "class",
		sound = "",
		sg = true,
		castFx = { "sgwAdvanceOrderCast" },
		impact = { "sgwAdvanceOrderCore", "sgwAdvanceOrderSurge", "sgwAdvanceOrderEmbers" },
		allies = { "sgwAdvanceOrderAlly" },
		telegraph = "circle",
		shake = 0.4,
	}),
	-- S143 (DESIGN-18 §6.2): the Warrior pools' new skills: the shield school gold (the Guardian's colour), the
	-- two-handed school dark red and steel
	shieldSweep = e({
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "sgwShieldSweepCast" },
		impact = { "sgwShieldSweepCore", "sgwShieldSweepArc", "sgwShieldSweepDust" },
		telegraph = "cone",
		shake = 0.2,
		hitstop = 0.05,
	}),
	shieldBash = e({
		color = "#E8C25A",
		sound = "",
		sg = true,
		castFx = { "sgwShieldBashCast" },
		impact = { "sgwShieldBashCore", "sgwShieldBashBurst", "sgwShieldBashStun" },
		shake = 0.3,
		hitstop = 0.08,
	}),
	vindicate = e({
		color = "#E8C25A",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwVindicateCast" },
		impact = { "sgwVindicateCore", "slash", "sgwVindicateColumn", "sgwVindicateMotes" },
		slash = { from = 70, to = -70, tilt = 55, radius = 7 },
		tex = { slash = "slashBoldNarrow" },
		shake = 0.35,
		hitstop = 0.08,
	}),
	brutalStrike = e({
		color = "class",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwBrutalStrikeCast" },
		impact = { "sgwBrutalStrikeCore", "slash", "sgwBrutalStrikeShock", "sgwBrutalStrikeDebris" },
		slash = { from = 80, to = -60, tilt = 70, radius = 8 },
		tex = { slash = "slashBold" },
		shake = 0.3,
		hitstop = 0.08,
	}),
	sunder = e({
		color = "#8E6B4A",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwSunderCast" },
		impact = { "sgwSunderCore", "slash", "sgwSunderShatter", "sgwSunderFissure" },
		slash = { from = 40, to = -80, tilt = 30, radius = 7 },
		tex = { slash = "slashBoldNarrow" },
		shake = 0.3,
		hitstop = 0.07,
	}),
	warStomp = e({
		color = "#C08A4A",
		sound = "",
		sg = true,
		castFx = { "sgwWarStompCast" },
		impact = { "sgwWarStompCore", "sgwWarStompStar", "sgwWarStompEmbers" },
		telegraph = "circle",
		shake = 0.5,
		hitstop = 0.06,
	}),
	execute = e({
		color = "#8E1B1B",
		sound = "",
		trail = true,
		sg = true,
		castFx = { "sgwExecuteCast" },
		impact = { "sgwExecuteCore", "slash", "sgwExecuteSlash", "sgwExecuteSmoke" },
		slash = { from = 90, to = -90, tilt = 85, radius = 8 },
		tex = { slash = "slashBold" },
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
	-- at the weapon's tip and the bolt leaves from there
	firebolt = e({
		color = "element",
		sound = "",
		glow = { hand = "weapon", dur = 0.18 },
		projectile = "orb",
		launch = "weapon",
		impact = { "impactFlash", "fireBlast", "lmEmbers" },
		flash = 2,
		size = 0.7,
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmEmbers = { count = 10 } }, -- W30
	}),
	iceShard = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.28 },
		projectile = "shard",
		launch = "both",
		impact = { "impactFlash", "frostBlast", "groundDecal", "lmIceSpikes" },
		sparks = "iceShard",
		markRadius = 2,
		flash = 2,
		size = 0.7,
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = { lmIceSpikes = { mode = "cluster", size = 0.6, count = 5 } }, -- W30
	}),
	blink = e({
		color = "#B07CFF",
		sound = "",
		impact = { "dash", "impactFlash", "sparks", "smokePuff", "lmRift", "lmAfterimage" },
		tex = { dash = "beamArcane" },
		flash = 2,
	}),
	fireball = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.4 },
		projectile = "orb",
		launch = "both",
		-- W03: the ball of flame (fireBlast) is the body of the blow, the smoke and the embers its trail
		impact = { "impactFlash", "lmExplosion", "fireBlast", "ringWave", "groundDecal", "lmEmbers", "lmDebris" },
		landsAfter = true, -- the orb flies the event's `d` (Offense.circleTarget, CIRCLE_PROJECTILE_SPEED)
		telegraph = "circle",
		flash = 4,
		shake = 0.35,
		size = 1.4,
		castFx = { "lmCharge" }, -- W30
		lmOpts = { lmCharge = { count = 4, size = 1.1 }, lmExplosion = { size = 0.8 }, lmDebris = { count = 6 } }, -- W30
	}),
	-- the body is the lightning of every link (VfxController chain branch); these pieces play on every target
	chainLightning = e({
		color = "element",
		sound = "",
		glow = { hand = "r", dur = 0.27 },
		impact = { "impactFlash", "sparks", "lmForkBolt", "lmArcCrawl" },
		castFx = { "lmCharge" }, -- W30
		lmOpts = { lmCharge = { crackle = true, count = 2, size = 0.7 }, lmForkBolt = { mode = "link", width = 0.18 } }, -- W30
	}),
	manaShield = e({
		color = "#6FA8FF",
		sound = "",
		impact = { "impactFlash", "shield", "sparkle", "lmBubble" },
		flash = 2,
	}),
	frostNova = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "frostBlast", "ringWave", "groundDecal", "lmIceSpikes" },
		sparks = "iceShard",
		telegraph = "circle",
		flash = 3,
		shake = 0.3,
		lmOpts = { lmIceSpikes = { mode = "ring" } }, -- W30
	}),
	meteor = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.9 },
		impact = {
			"magicCircle",
			"lmSkyRift",
			"meteor",
			"lmExplosion",
			"fireBlast",
			"ringWave",
			"groundDecal",
			"lmDebris",
		},
		landsAfter = true, -- the rock falls the event's `d` (1 s, 0.5 s with 5A): the blow, the shake and the sound then
		telegraph = "circle",
		flash = 5,
		shake = 0.8,
		lmOpts = { lmExplosion = { size = 1.6 }, lmDebris = { count = 12, size = 1.3, molten = 0.5 } }, -- W30
	}),
	firewall = e({
		color = "element",
		sound = "",
		glow = { hand = "weapon", dur = 0.4 },
		impact = { "stormCloud", "magicCircle" },
		strike = { "impactFlash", "groundDecal", "sparks", "lmForkBolt" },
		telegraph = "circle",
		markRadius = 2.5,
		flash = 2,
		castFx = { "lmCharge" }, -- W30
		lmOpts = { lmCharge = { crackle = true }, lmForkBolt = { mode = "cloud", forks = 1 } }, -- W30
	}),
	evocation = e({
		color = "#6FA8FF",
		sound = "",
		impact = { "impactFlash", "magicCircle", "aura", "sparkle", "lmRuneRings" },
		flash = 1.5,
	}),
	meteorStorm = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.55 },
		impact = { "magicCircle", "lmSkyRift" },
		strike = { "lmExplosion", "fireBlast", "ringWave", "groundDecal", "lmDebris" },
		leadStrike = true,
		telegraph = "circle",
		flash = 3,
		shake = 0.5,
		castFx = { "lmCharge" }, -- W30
		lmOpts = {
			lmSkyRift = { overhead = true, size = 1.6, seconds = 3 },
			lmExplosion = { size = 0.8 },
			lmDebris = { count = 5 },
		}, -- W30
	}),
	-- S140 (DESIGN-18 §6.1, docs/WYGLAD.md §3): the fire pool's new skills from the existing pieces in the fire colour
	-- (Elements.COLORS.fire through color "element"); a full review in W03-W07
	flameWave = e({
		color = "element",
		sound = "",
		glow = { hand = "r", dur = 0.25 },
		impact = { "impactFlash", "lmFlameJet", "groundDecal", "lmEmbers" },
		telegraph = "cone",
		flash = 2.5,
		shake = 0.2,
	}),
	emberShield = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "shield", "aura", "sparks", "lmBubble" },
		flash = 2,
	}),
	pyroblast = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 1 },
		projectile = "orb",
		launch = "both",
		impact = { "lmExplosion", "fireBlast", "ringWave", "groundDecal", "lmDebris", "lmEmbers" },
		flash = 4.5,
		shake = 0.4,
		size = 1.7,
		castFx = { "lmCharge" }, -- W30
		releaseFx = { "lmMuzzle" }, -- W30
		lmOpts = {
			lmCharge = { count = 6, size = 1.6, reach = 2.4 },
			lmMuzzle = { size = 1.6 },
			lmExplosion = { size = 1.3 },
		}, -- W30
	}),
	combustion = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.25 },
		impact = { "fireBlast", "ringWave", "cracks", "impactFlash", "lmExplosion" },
		markRadius = 3,
		shake = 0.3,
		lmOpts = { lmExplosion = { size = 0.7 } }, -- W30
	}),
	immolate = e({
		color = "element",
		sound = "",
		glow = { hand = "weapon", dur = 0.16 },
		impact = { "impactFlash", "pillar", "fireBlast", "groundDecal", "lmEmbers" },
		pillar = { radius = 1.4, height = 10 },
		markRadius = 2.5,
		flash = 2.5,
	}),
	-- S141 (DESIGN-18 §6.1, docs/WYGLAD.md §3): the ice pool's new skills from the existing pieces in the ice colour
	-- (Elements.COLORS.ice through color "element", ice splinters `sparks = "iceShard"`); a full review in W03-W07
	hailstorm = e({
		color = "element",
		sound = "",
		glow = { hand = "weapon", dur = 0.42 },
		impact = { "impactFlash", "frostBlast", "shockwave", "groundDecal", "sparks", "lmHail" },
		everyWave = { "shockwave", "sparks", "lmHail" },
		waves = true,
		sparks = "iceShard",
		telegraph = "circle",
		flash = 2,
		shake = 0.15,
	}),
	iceBarrier = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "shield", "aura", "sparkle", "lmBubble", "lmIceSpikes" },
		flash = 2,
		lmOpts = { lmIceSpikes = { mode = "encase", size = 0.7, count = 6 } }, -- W30
	}),
	glacialSpike = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.8 },
		projectile = "shard",
		launch = "both",
		impact = { "impactFlash", "frostBlast", "ringWave", "cracks", "lmIceSpikes" },
		sparks = "iceShard",
		markRadius = 2.5,
		flash = 4,
		shake = 0.35,
		size = 1.6,
		castFx = { "lmCharge" }, -- W30
		lmOpts = { lmCharge = { count = 5, size = 1.4 }, lmIceSpikes = { mode = "cluster", size = 1.4, count = 9 } }, -- W30
	}),
	frozenOrb = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.38 },
		impact = { "impactFlash", "frostBlast", "ringWave", "sparks", "lmOrbPulse" },
		everyWave = { "ringWave", "sparks", "lmOrbPulse" },
		waves = true,
		sparks = "iceShard",
		telegraph = "circle",
		flash = 2,
		size = 0.8,
	}),
	deepFreeze = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.34 },
		impact = { "impactFlash", "pillar", "frostBlast", "cracks", "lmIceSpikes" },
		pillar = { radius = 1.6, height = 7 },
		sparks = "iceShard",
		markRadius = 2.5,
		flash = 3,
		shake = 0.2,
		lmOpts = { lmIceSpikes = { mode = "encase", hold = 0.9 } }, -- W30
	}),
	shatter = e({
		color = "element",
		sound = "",
		glow = { hand = "r", dur = 0.26 },
		impact = { "frostBlast", "shockwave", "cracks", "impactFlash", "lmIceSpikes" },
		sparks = "iceShard",
		markRadius = 2.5,
		flash = 3,
		shake = 0.3,
		lmOpts = { lmIceSpikes = { mode = "burst", count = 9 } }, -- W30
	}),
	blizzard = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.55 },
		impact = { "magicCircle", "impactFlash", "frostBlast", "ringWave", "groundDecal", "sparks", "lmHail" },
		everyWave = { "ringWave", "sparks", "lmHail" },
		waves = true,
		sparks = "iceShard",
		telegraph = "circle",
		flash = 3,
		shake = 0.4,
		lmOpts = { lmHail = { count = 10 } }, -- W30
	}),
	-- S142 (DESIGN-18 §6.1, docs/WYGLAD.md §3): the lightning pool's new skills from the existing pieces in the lightning
	-- colour (Elements.COLORS.lightning through color "element"); a full review in W03-W07
	lightningBolt = e({
		color = "element",
		sound = "",
		glow = { hand = "weapon", dur = 0.18 },
		projectile = "bolt",
		launch = "weapon",
		impact = { "impactFlash", "arcBurst", "cracks", "lmArcCrawl" },
		markRadius = 1.5,
		flash = 2,
		size = 0.6,
		releaseFx = { "lmMuzzle" }, -- W30
	}),
	staticShock = e({
		color = "element",
		sound = "",
		glow = { hand = "r", dur = 0.26 },
		impact = { "impactFlash", "tether", "arcBurst", "sparks", "lmArcCrawl", "lmForkBolt" },
		tex = { tether = "beamLightning" },
		flash = 2,
		shake = 0.15,
		lmOpts = { lmForkBolt = { mode = "link", width = 0.16, forks = 1 } }, -- W30
	}),
	stormArmor = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "aura", "arcBurst", "sparks", "lmArcCrawl" },
		flash = 2,
		lmOpts = { lmArcCrawl = { seconds = 1.5, every = 0.1 } }, -- W30
	}),
	thunderStrike = e({
		color = "element",
		sound = "",
		glow = { hand = "weapon", dur = 0.42 },
		impact = { "magicCircle", "lmForkBolt", "impactFlash", "arcBurst", "groundDecal" },
		landsAfter = true, -- the bolt falls the event's `d` (0.5 s): the blow, the shake and the sound then
		markRadius = 3,
		flash = 4,
		shake = 0.45,
		castFx = { "lmCharge" }, -- W30
		lmOpts = { lmCharge = { crackle = true }, lmForkBolt = { mode = "sky", width = 0.45, forks = 3 } }, -- W30
	}),
	ballLightning = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.38 },
		impact = { "impactFlash", "arcBurst", "shockwave", "sparks", "lmOrbPulse" },
		everyWave = { "shockwave", "sparks", "lmOrbPulse" },
		waves = true,
		telegraph = "circle",
		size = 0.7,
		lmOpts = { lmOrbPulse = { arcs = true, size = 2.6 } }, -- W30
	}),
	lightningLance = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.26 },
		impact = { "impactFlash", "lmForkBolt", "lmShockRings", "arcBurst", "cracks" },
		telegraph = "line",
		flash = 3,
		shake = 0.35,
		lmOpts = { lmForkBolt = { mode = "line", width = 0.35, forks = 3 } }, -- W30
	}),
	tempest = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.55 },
		impact = { "stormCloud", "ringWave" },
		strike = { "impactFlash", "lmForkBolt", "groundDecal", "sparks" },
		leadStrike = true,
		telegraph = "circle",
		markRadius = 2.5,
		flash = 2.5,
		shake = 0.5,
		lmOpts = { lmForkBolt = { mode = "cloud" } }, -- W30
	}),
	-- S80 (ROZWOJ 12.4, 12.5)
	elementalVortex = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "whirl", "aura", "sparks", "lmVortex" },
		everyWave = { "whirl", "sparks" },
		tex = { whirl = "slashBold" },
		flash = 2,
	}),
	cataclysm = e({
		color = "element",
		sound = "",
		glow = { hand = "both", dur = 0.8 },
		impact = { "magicCircle", "lmSkyRift", "meteor", "impactFlash", "ringWave", "cracks", "smokePuff", "lmDebris" },
		everyWave = { "ringWave", "cracks", "lmDebris" },
		telegraph = "circle",
		waves = true,
		landsAfter = true, -- every wave's rock falls the wave event's `d` (0.2 s)
		flash = 5,
		shake = 0.7,
		lmOpts = { lmSkyRift = { low = true }, lmDebris = { count = 6 } }, -- W30
	}),
	arcaneDischarge = e({
		color = "#B07CFF",
		sound = "",
		glow = { hand = "weapon", dur = 0.4 },
		projectile = "orb",
		launch = "weapon",
		size = 0.8,
		chargeSize = 0.15,
		impact = { "impactFlash", "ringWave", "sparks", "lmExplosion" },
		flash = 2.4,
		releaseFx = { "lmMuzzle" }, -- W30
		flight = "lmMissiles", -- W30
		lmOpts = { lmExplosion = { size = 0.6 } }, -- W30
	}),
	arcaneTorrent = e({
		color = "#B07CFF",
		sound = "",
		impact = { "impactFlash", "beam", "sparkle", "sparks", "lmHelix" },
		tex = { beam = "beamArcane" },
		flash = 0.9,
	}),
	-- Cleric (S114): light from above and from the hands, little dust; holy gold, heal green, white light.
	-- Owner 2026-12-08 (skill signatures, Vfx/SgCleric, Data/SgVfxCleric): every skill gathers with a cast piece of
	-- its own (castFx) and lands as its own shape (a blade of light, spirals of motes, a falling sword, a pillar from
	-- the sky, a hammer of light, chains of light beads, a wheel of runes...) over a shared core (sgcFlare sharp star
	-- for offensive light, sgcBloom soft bloom for heals and blessings, sgcSunFlash rays for areas) and trail (motes,
	-- feathers, embers, dust of light). The old neon-part pieces (Vfx/WkFx swords, hammers, chains, domes) are gone.
	holyStrike = e({
		color = "holy",
		sound = "",
		trail = true,
		castFx = { "sgcHolyStrikeCast" },
		impact = { "sgcFlare", "sgcHolyStrike", "sgcEmbers" },
		hitstop = 0.06,
		size = 0.5,
		sg = true,
	}),
	heal = e({
		color = "heal",
		sound = "",
		castFx = { "sgcHealCast" },
		impact = { "sgcBloom", "sgcHeal", "sgcMotes" },
		size = 0.6,
		sg = true,
	}),
	renew = e({
		color = "heal",
		sound = "",
		castFx = { "sgcRenewCast" },
		impact = { "sgcBloom", "sgcRenew", "sgcMotes" },
		size = 0.5,
		sg = true,
	}),
	radiance = e({
		color = "holy",
		sound = "",
		castFx = { "sgcRadianceCast" },
		impact = { "sgcSunFlash", "sgcRadiance", "sgcLightDust" },
		telegraph = "circle",
		sg = true,
	}),
	circleOfLight = e({
		color = "heal",
		sound = "",
		castFx = { "sgcCircleOfLightCast" },
		impact = { "sgcBloom", "sgcCircleOfLight", "sgcMotes" },
		sg = true,
	}),
	purify = e({
		color = "#F4F1E0",
		sound = "",
		castFx = { "sgcPurifyCast" },
		impact = { "sgcSunFlash", "sgcPurify", "sgcMotes" },
		size = 0.5,
		sg = true,
	}),
	auraOfEndurance = e({
		color = "holy",
		sound = "",
		castFx = { "sgcAuraOfEnduranceCast" },
		impact = { "sgcBloom", "sgcAuraOfEndurance", "sgcLightDust" },
		allies = { "sgcEnduranceMark" }, -- a small amber ring at every ally of the groupBuff event's `al`
		sg = true,
	}),
	resurrection = e({
		color = "holy",
		sound = "",
		castFx = { "sgcResurrectionCast" },
		impact = { "sgcSunFlash", "sgcResurrection", "sgcFeathers" },
		size = 1.4,
		sg = true,
	}),
	shieldOfFaith = e({
		color = "holy",
		sound = "",
		castFx = { "sgcShieldOfFaithCast" },
		impact = { "sgcFlare", "sgcShieldOfFaith", "sgcMotes" },
		size = 0.6,
		sg = true,
	}),
	judgement = e({
		color = "holy",
		sound = "",
		trail = true,
		castFx = { "sgcJudgementCast" },
		impact = { "sgcFlare", "sgcJudgement", "sgcEmbers" },
		land = { "dust" },
		shake = 0.5,
		hitstop = 0.08,
		size = 0.6,
		sg = true,
	}),
	prayer = e({
		color = "holy",
		sound = "",
		impact = { "sgcBloom", "sgcPrayer", "sgcMotes" }, -- a channel: no castFx, the piece lasts the event's `d`
		size = 0.6,
		sg = true,
	}), -- W07
	divineIntervention = e({
		color = "holy",
		sound = "",
		castFx = { "sgcDivineInterventionCast" },
		impact = { "sgcSunFlash", "sgcDivineIntervention", "sgcMotes" },
		allies = { "sgcDivineWard" }, -- a ray from the sky on every ally of the groupBuff event's `al`
		shake = 0.3,
		size = 2,
		sg = true,
	}),
	-- S70 (ROZWOJ 9.3–9.5)
	sanctuary = e({
		color = "heal",
		sound = "",
		castFx = { "sgcSanctuaryCast" },
		impact = { "sgcBloom", "sgcSanctuary", "sgcLightDust" },
		telegraph = "circle",
		sg = true,
	}),
	guardianAngel = e({
		color = "holy",
		sound = "",
		castFx = { "sgcGuardianAngelCast" },
		impact = { "sgcBloom", "sgcGuardianAngel", "sgcFeathers" },
		allies = { "sgcAngelWings" }, -- behind every ally of the groupBuff event's `al`
		size = 1.6,
		sg = true,
	}),
	fortuneDice = e({
		color = "#E8C25A",
		sound = "",
		projectile = "die",
		castFx = { "sgcFortuneDiceCast" },
		impact = { "sgcFlare", "sgcFortuneDice", "sgcLightDust" },
		allies = { "sgcLuckSpark" },
		size = 0.6,
		sg = true,
	}),
	wheelOfFortune = e({
		color = "#E8C25A",
		sound = "",
		castFx = { "sgcWheelOfFortuneCast" },
		impact = { "sgcFlare", "sgcWheelOfFortune", "sgcLightDust" },
		shake = 0.3,
		size = 2.2,
		sg = true,
	}),
	brandOfLight = e({
		color = "holy",
		sound = "",
		castFx = { "sgcBrandOfLightCast" },
		impact = { "sgcFlare", "sgcBrandOfLight", "sgcEmbers" },
		size = 0.5,
		sg = true,
	}),
	hammerOfHeaven = e({
		color = "holy",
		sound = "",
		trail = true,
		castFx = { "sgcHammerCast" },
		-- sgcHammer is immediate: the mark and the hammer forming show at once, it slams at the event's `d`
		impact = { "sgcSunFlash", "sgcHammer", "sgcEmbers" },
		landsAfter = true,
		land = { "dust" },
		telegraph = "circle",
		shake = 0.6,
		hitstop = 0.08,
		size = 0.9,
		sg = true,
	}),
	-- S145 (DESIGN-18 §6.4): the Cleric pools' new skills
	lightRay = e({
		color = "holy",
		sound = "",
		projectile = "orb",
		launch = "l",
		castFx = { "sgcLightRayCast" },
		releaseFx = { "sgcLightRayShot" },
		impact = { "sgcFlare", "sgcLightRayHit", "sgcEmbers" },
		tex = { projectile = "beamHoly" },
		flash = 1.4,
		size = 0.5,
		sg = true,
	}),
	blindingLight = e({
		color = "#FFF6D0",
		sound = "",
		castFx = { "sgcBlindingLightCast" },
		impact = { "sgcSunFlash", "sgcBlindingLight", "sgcMotes" },
		telegraph = "cone",
		sg = true,
	}),
	miracle = e({
		color = "heal",
		sound = "",
		castFx = { "sgcMiracleCast" },
		impact = { "sgcBloom", "sgcMiracle", "sgcFeathers" },
		size = 1.2,
		sg = true,
	}),
	consecrate = e({
		color = "holy",
		sound = "",
		trail = true,
		castFx = { "sgcConsecrateCast" },
		impact = { "sgcFlare", "sgcConsecrate", "sgcConsecratePulse" },
		everyWave = { "sgcConsecratePulse" },
		telegraph = "circle",
		sg = true,
	}),
	holyChains = e({
		color = "holy",
		sound = "",
		castFx = { "sgcHolyChainsCast" },
		impact = { "sgcFlare", "sgcHolyChains", "sgcEmbers" },
		size = 0.6,
		sg = true,
	}),
	holyNova = e({
		color = "holy",
		sound = "",
		castFx = { "sgcHolyNovaCast" },
		impact = { "sgcFlare", "sgcHolyNova", "sgcLightDust" },
		telegraph = "circle",
		shake = 0.2,
		sg = true,
	}),
	rebuke = e({
		color = "#F4F1E0",
		sound = "",
		castFx = { "sgcRebukeCast" },
		impact = { "sgcFlare", "sgcRebuke", "sgcLightDust" },
		telegraph = "cone",
		shake = 0.2,
		sg = true,
	}),
}

return table.freeze(SkillVfx)
