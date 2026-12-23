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
	slash: { from: number, to: number, tilt: number?, radius: number? }?, -- the `slash` piece; sg Warrior swings too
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
	-- owner 2026-12-08: the skill's own pieces (impact phase) of an extra event `v` of the skill (falconStrike,
	-- falconDive, detonate, finale, shatter, angelSave, furyConsume) instead of the shared Library stack of that event;
	-- its sound, shake and punch stay (VfxController.onExtra)
	extras: { [string]: { string } }?,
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
	-- rage, golden light on the shield school, dark crimson energy on the two-handed school. The banner object stays on War
	-- Banner. (Studio round 13, 2026-12-09: the painted swoosh (slash) and the weapon's trail read as "a huge opaque red
	-- sheet" on Rend and Brutal Strike) Single blade blows draw their swing themselves (SgWarrior bladeSweep, beams bent
	-- like arcs along `slash`: from, to, tilt), without the swoosh or a weapon trail, like Blade Whirl.
	mightyStrike = e({
		color = "class",
		sound = "",
		sg = true,
		castFx = { "sgwMightyStrikeCast" },
		impact = { "sgwMightyStrikeCore", "sgwMightyStrikeArc", "sgwMightyStrikeShower" },
		slash = { from = 70, to = -70, tilt = 55, radius = 7 },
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
		-- Studio review 2026-12-09, round 11: no weapon trail. A Trail adds one point a frame, so a turn of the body in
		-- 0.2 s drew the blade's sweep as a polygon at 15-30 fps; the ring of steel (sgwBladeWhirlCast / Tornado) is
		-- drawn by bent beams round the body instead and is round at any frame rate.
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
	-- Warrior tree A: the Champion's Duel (a red-orange fury, never a dark red)
	duel = e({
		color = "#E2483A",
		sound = "",
		sg = true,
		castFx = { "sgwDuelCast" },
		impact = { "sgwDuelFlash", "sgwDuelRing", "sgwDuelEmbers" },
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
		sg = true,
		castFx = { "sgwRendCast" },
		impact = { "sgwRendCore", "sgwRendTear", "sgwRendMist" },
		slash = { from = 70, to = -70, tilt = 80, radius = 7 },
		shake = 0.3,
		hitstop = 0.08,
		extras = { furyConsume = { "sgwFuryDraw" } }, -- the Fury spent: crimson energy drawn into the blow
	}),
	carnage = e({
		color = "#8E1B1B",
		sound = "",
		sg = true,
		castFx = { "sgwCarnageCast" },
		impact = { "sgwCarnageCore", "sgwCarnageVortex", "sgwCarnageHaze" },
		extras = { furyConsume = { "sgwFuryDraw" } }, -- the Fury spent: crimson energy drawn into the blow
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
		sg = true,
		castFx = { "sgwVindicateCast" },
		impact = { "sgwVindicateCore", "sgwVindicateColumn", "sgwVindicateMotes" },
		slash = { from = 70, to = -70, tilt = 55, radius = 7 },
		shake = 0.35,
		hitstop = 0.08,
	}),
	brutalStrike = e({
		color = "class",
		sound = "",
		sg = true,
		castFx = { "sgwBrutalStrikeCast" },
		impact = { "sgwBrutalStrikeCore", "sgwBrutalStrikeShock", "sgwBrutalStrikeDebris" },
		slash = { from = 80, to = -60, tilt = 70, radius = 8 },
		shake = 0.3,
		hitstop = 0.08,
	}),
	sunder = e({
		color = "#8E6B4A",
		sound = "",
		sg = true,
		castFx = { "sgwSunderCast" },
		impact = { "sgwSunderCore", "sgwSunderShatter", "sgwSunderFissure" },
		slash = { from = 40, to = -80, tilt = 30, radius = 7 },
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
		sg = true,
		castFx = { "sgwExecuteCast" },
		impact = { "sgwExecuteCore", "sgwExecuteSlash", "sgwExecuteSmoke" },
		slash = { from = 90, to = -90, tilt = 85, radius = 8 },
		shake = 0.45,
		hitstop = 0.08,
		extras = { furyConsume = { "sgwFuryDraw" } }, -- the Fury spent: crimson energy drawn into the blow
	}),
	-- Hunter (S115): the class colour, forest green and brown; arrows with a thin bright streak (trailStreak), sparks,
	-- dust and feathers; magic light only on Storm Arrow and the marks. Arrows leave the bow in the left hand.
	-- Owner 2026-12-08 (skill signatures, Vfx/SgHunter, Data/SgVfxHunter): every skill draws its own wind-up, its
	-- shot's streak (a release piece riding the arrow's flight) and its blow from textured particles, beams, trails and
	-- ground images: wind, leaves, feathers, wood splinters; venom bubbles for the poison, iron and debris for the
	-- crossbow. The arrows (Vfx/Library.projectile, arrowRain, fan), the snares and the falcon stay; the old flashes,
	-- sparks, rings and the lm pieces of plain parts are gone.
	aimedShot = e({
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghAimedHit", "sghAimedSplinters" },
		tex = { projectile = "trailStreak" },
		size = 0.6,
		castFx = { "sghAimedDraw" },
		releaseFx = { "sghAimedRelease" },
		sg = true,
	}),
	doubleShot = e({
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghTwinHit", "sghTwinChips" },
		tex = { projectile = "trailStreak" },
		size = 0.4,
		releaseFx = { "sghTwinRelease" },
		sg = true,
	}),
	disengage = e({
		color = "class",
		sound = "",
		impact = { "sghLeapKick", "sghLeapArc", "sghLeapLand" },
		sg = true,
	}),
	arrowRain = e({
		color = "class",
		sound = "",
		impact = { "arrowRain", "sghRainBite", "sghRainShower" },
		coreDelay = 0.15, -- the first arrows reach the ground (Vfx/Library.projectile, ARROW_FALL)
		telegraph = "circle",
		releaseFx = { "sghRainLoose" },
		sg = true,
	}),
	venomArrow = e({
		color = "element",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghVenomPop", "sghVenomBubbles" },
		tex = { projectile = "beamPoison" },
		size = 0.6,
		releaseFx = { "sghVenomRelease" },
		sg = true,
	}),
	frostTrap = e({
		color = "element",
		sound = "",
		impact = { "snare", "sghFrostArm" },
		trigger = { "sghSnareCore", "sghFrostBloom", "sghFrostMist" },
		tex = { snare = "iceShard" },
		flash = 1.5,
		size = 0.5,
		sg = true,
	}),
	piercingArrow = e({
		color = "class",
		sound = "",
		impact = { "sghPierceFlash", "sghPierceTear", "sghPierceLeaves" },
		telegraph = "line",
		shake = 0.2,
		castFx = { "sghPierceDraw" },
		sg = true,
	}),
	huntersMark = e({
		color = "#E2483A",
		sound = "",
		impact = { "sghMarkFlash", "sghMarkReticle", "sghMarkMotes" },
		size = 0.5,
		sg = true,
	}),
	volley = e({
		color = "class",
		sound = "",
		impact = { "fan", "sghVolleyBurst", "sghVolleyStreaks", "sghVolleyDust" },
		coreDelay = 0.12, -- the first arrows reach the cone
		telegraph = "cone",
		sg = true,
	}),
	camouflage = e({
		color = "#5F7A4A",
		sound = "",
		impact = { "sghCamoSwirl", "sghCamoSmoke" },
		castFx = { "sghCamoGather" },
		sg = true,
	}),
	stormArrow = e({
		color = "element",
		sound = "",
		projectile = "arrow", -- owner 2026-12-08: an arrow wrapped in lightning (sghStormWrap), not a neon bar
		launch = "l",
		impact = { "sghStormBlast", "sghStormForks", "sghStormCrackle" },
		tex = { projectile = "beamLightning" },
		shake = 0.35,
		castFx = { "sghStormCall" },
		releaseFx = { "sghStormWrap" },
		sg = true,
	}),
	-- S77 (ROZWOJ 11.3-11.5): path skills of the Hunter
	drawBead = e({
		color = "#E2483A",
		sound = "",
		impact = { "sghBeadGlint", "sghBeadCross", "sghBeadMotes" },
		size = 0.5,
		castFx = { "sghBeadAim" },
		sg = true,
	}),
	heartseeker = e({
		color = "#E2483A",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghHeartBurst", "sghHeartRing", "sghHeartMotes" },
		tex = { projectile = "trailStreak" },
		shake = 0.3,
		size = 0.8,
		castFx = { "sghHeartFocus" },
		releaseFx = { "sghHeartSpiral" },
		sg = true,
	}),
	venomSnare = e({
		color = "element",
		sound = "",
		toss = { from = 0.14, to = 0.14 },
		impact = { "snare", "sghVenomArm" },
		trigger = { "sghSnareCore", "sghVenomGeyser", "sghVenomPool" },
		flash = 1.4,
		size = 0.5,
		sg = true,
	}),
	snarefield = e({
		color = "class",
		sound = "",
		toss = { from = 0.2, to = 0.4 },
		impact = { "snare", "sghFieldArm" },
		trigger = { "sghSnareCore", "sghFieldSnap", "sghFieldDust" },
		flash = 1.2,
		size = 0.4,
		sg = true,
	}),
	falcon = e({
		color = "#C8A060",
		sound = "",
		impact = { "falcon", "sghFalconLift", "sghFalconWake" },
		sparks = "feather", -- the strikes' feathers (VfxController falconStrike)
		flash = 1.2, -- the strikes' flash
		size = 0.6,
		castFx = { "sghFalconPerch" },
		sg = true,
		extras = { falconStrike = { "sghFalconStrike" }, falconDive = { "sghFalconStrike", "sghFalconDive" } },
	}),
	drive = e({
		color = "class",
		sound = "",
		rim = true,
		impact = { "arrowRain", "sghDriveFlashes", "sghDriveWall" },
		coreDelay = 0.15,
		telegraph = "circle",
		shake = 0.25,
		releaseFx = { "sghDriveLoose" },
		sg = true,
	}),
	-- Hunter A (P3 Hunter's Snare, P4 Dive): Hunter's Snare in amber (its steel jaws, the plate's teeth) with green
	-- leaves and vines (Vfx/SgHunter sghHunt*), never the Frost Trap's ice; Dive with the Royal Falcon's dive pieces
	huntersSnare = e({
		color = "#E0A232",
		sound = "",
		toss = { from = 0.14, to = 0.14 },
		impact = { "snare", "sghHuntArm" },
		trigger = { "sghSnareCore", "sghFieldSnap", "sghHuntSnap" },
		flash = 1.2,
		size = 0.5,
		sg = true,
	}),
	falconDive = e({
		color = "#C8A060",
		sound = "",
		impact = { "falcon", "sghFalconStrike", "sghFalconDive", "sghFalconWake" },
		sparks = "feather",
		flash = 1.2,
		size = 0.6,
		sg = true,
		-- P4: the cast sends only the bird's dive event (Skills/Companion.flyDive), which plays these
		extras = { falconDive = { "sghFalconStrike", "sghFalconDive", "sghFalconWake" } },
	}),
	-- S144 (DESIGN-18 §6.3): the Hunter pools' new skills: the Bow's in the class colour and the wind's pale green, the
	-- Crossbow's in iron brown and the poison's green
	heavyBolt = e({
		color = "#7A5C3A",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghHeavyThud", "sghHeavyDebris" },
		tex = { projectile = "trailStreak" },
		size = 0.7,
		shake = 0.15,
		castFx = { "sghHeavyBrace" },
		releaseFx = { "sghHeavyRecoil" },
		sg = true,
	}),
	pinningShot = e({
		color = "class",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghPinFlash", "sghPinStakes", "sghPinBind" },
		tex = { projectile = "trailStreak" },
		size = 0.5,
		releaseFx = { "sghPinRelease" },
		sg = true,
	}),
	windstep = e({
		color = "#A8D8C0",
		sound = "",
		impact = { "sghWindPush", "sghWindGust", "sghWindTrail" },
		sg = true,
	}),
	netShot = e({
		color = "#7A5C3A",
		sound = "",
		impact = { "sghNetCore", "sghNetMesh", "sghNetLand" },
		telegraph = "circle",
		shake = 0.1,
		releaseFx = { "sghNetThunk" },
		sg = true,
	}),
	deadlyBolt = e({
		color = "#5E8C2A",
		sound = "",
		projectile = "arrow",
		launch = "l",
		impact = { "sghDeadlyBurst", "sghDeadlySplash", "sghDeadlyFumes" },
		tex = { projectile = "beamPoison" },
		size = 0.7,
		shake = 0.3,
		castFx = { "sghDeadlyCoat" },
		releaseFx = { "sghDeadlyRelease" },
		sg = true,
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
	-- drzewka 2.0: Elemental Burst, a small Fireball-like blast in the weapon's element
	elementalBurst = e({
		color = "element",
		sound = "",
		projectile = "orb",
		launch = "weapon",
		impact = { "sgmElemCore", "sgmFireballBlast", "sgmElemAsh" },
		landsAfter = true,
		telegraph = "circle",
		shake = 0.2,
		size = 0.8,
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
		launch = "l",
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
		extras = { detonate = { "sgmCombustionBurst" } }, -- the burns on the target erupt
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
	-- drzewka 2.0 Mag (Runist): the runes themselves are server objects (RuneService, VfxController.watchRune); the cast
	-- shows the flash and the ring of the placement
	weaveRune = e({
		color = "element",
		sound = "",
		impact = { "impactFlash", "ringWave", "sparkle" },
		telegraph = "circle",
		shake = 0.1,
		castFx = { "sgmIceBarrierCast" },
		sg = true,
	}),
	wovenShields = e({
		color = "element",
		sound = "",
		impact = { "sgmArcaneCore", "sgmIceBarrier", "sgmRime" },
		allies = { "shield" },
		castFx = { "sgmIceBarrierCast" },
		sg = true,
	}),
	sealCage = e({
		color = "element",
		sound = "",
		impact = { "sgmArcaneCore", "sgmFrostNova", "ringWave", "sgmRime" },
		telegraph = "circle",
		shake = 0.3,
		castFx = { "sgmFrostNovaCast" },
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
		extras = { shatter = { "sgmShatterBreak" } }, -- the freeze (or the Deep Chill) breaks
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
		-- (Studio round 13, 2026-12-09: "violet slivers float 1-2 studs over the head": at the release the staff's tip
		-- points up over the shoulder) the bolt leaves the pointing hand
		launch = "r",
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
		extras = { finale = { "sgmBallFinale" } }, -- the ball bursts at the end of its roll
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
	-- drzewka 2.0 (Arcanist): Counterspell, a small arcane bolt that bursts on the caster it breaks
	counterspell = e({
		color = "#8FD3FF",
		sound = "",
		projectile = "orb",
		launch = "weapon",
		size = 0.55,
		impact = { "sgmArcaneCore", "sgmMotes" },
		castFx = { "sgmFireboltCast" },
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
		size = 0.8,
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
		extras = { angelSave = { "sgcAngelSave", "sgcAngelWings" } }, -- the angel catches a falling ally
	}),
	fortuneDice = e({
		launch = "l",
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
		-- Kapłan A (pakiet B): a tick of the ray held as a beam (Zenith; VfxController draws it from the event)
		extras = { zenith = { "sgcZenithBeam", "sgcZenithJump" } },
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
