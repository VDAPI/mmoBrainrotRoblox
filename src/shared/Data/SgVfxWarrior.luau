--!strict
-- The Warrior's skill signatures (owner 2026-12-08, Data/SgVfxPieces): the `sgw` pieces of client/Vfx/SgWarrior, one
-- look of its own per active skill. Columns as Data/LmVfxPieces: layer (core / body / trail), phase (impact / cast /
-- release), cost at the peak (emitter / beam / light / ground-image holders, each 0..8), immediate (impact pieces that
-- play with the event even when the blow lands `d` later). Looks only.

local LmVfxPieces = require("./LmVfxPieces")

type Spec = LmVfxPieces.Spec
type Cost = LmVfxPieces.Cost

local function c(emitters: number, beams: number, lights: number, decals: number): Cost
	return { emitters = emitters, beams = beams, lights = lights, decals = decals }
end

local function spec(layer: LmVfxPieces.Layer, phase: LmVfxPieces.Phase, cost: Cost, immediate: boolean?): Spec
	return { layer = layer, phase = phase, cost = cost, immediate = immediate }
end

local list: { [string]: Spec } = {
	-- MightyStrike
	sgwMightyStrikeCast = spec("body", "cast", c(2, 0, 0, 0)), -- steel glints streaming off the raised blade, white-hot glints converging on its tip
	sgwMightyStrikeCore = spec("core", "impact", c(3, 0, 1, 0)), -- a white-hot impact star over a soft core, a light
	sgwMightyStrikeArc = spec("body", "impact", c(3, 6, 0, 0)), -- a crescent of blue steel along the swing with a white-hot edge throwing sparks (arcs of beams), sparks flung along it, a shock puff
	sgwMightyStrikeShower = spec("trail", "impact", c(3, 0, 0, 0)), -- a shower of falling sparks, embers, a small dust ring at the feet
	-- Charge
	sgwChargeCast = spec("body", "cast", c(2, 0, 0, 0)), -- dust kicked from the feet, speed streaks whipping back off the body
	sgwChargeRush = spec("body", "impact", c(2, 0, 0, 0)), -- speed streaks along the path, a dust trail and scraping sparks poured along it
	sgwChargeImpact = spec("core", "impact", c(4, 0, 1, 0)), -- (after coreDelay) an impact star, core and light, sparks forward
	sgwChargeDust = spec("trail", "impact", c(2, 0, 0, 1)), -- (after coreDelay) dust thrown forward, stone chips, a dust ring on the ground
	-- BladeWhirl
	sgwBladeWhirlCast = spec("body", "cast", c(1, 8, 0, 0)), -- two steel streaks winding in round the body, dust lifting at the feet
	sgwBladeWhirlCore = spec("core", "impact", c(3, 0, 1, 0)), -- a shell of steel glints round the body, a core, a light (first wave)
	sgwBladeWhirlTornado = spec("body", "impact", c(2, 8, 0, 2)), -- a ring of steel drawn by arcs of beams (body and core, round at any frame rate) throwing sparks under a soft glow, a thinner ring half a turn behind, a whirling disc of blue steel at the blades' height, wind winding up, a ground swirl (every wave)
	sgwBladeWhirlDust = spec("trail", "impact", c(2, 0, 0, 0)), -- dust thrown outward in a ring, sparks skidding out (every wave)
	-- Taunt
	sgwTauntCast = spec("body", "cast", c(2, 0, 0, 0)), -- red sparks converging on the chest over a pulsing red glow
	sgwTauntPulse = spec("core", "impact", c(3, 0, 1, 0)), -- a red burst of rays at the chest, a light
	sgwTauntPull = spec("body", "impact", c(2, 0, 0, 2)), -- two red rings sweeping in from the edge, embers and dark smoke drawn to the caster
	sgwTauntEmbers = spec("trail", "impact", c(2, 0, 0, 0)), -- red embers rising round the caster, a red haze
	-- Bloodlust
	sgwBloodlustCast = spec("body", "cast", c(2, 0, 0, 0)), -- a glow of fury (red toward ember) drawn into the chest, embers rising at the feet
	sgwBloodlustFlare = spec("core", "impact", c(3, 0, 1, 0)), -- a red star over a smaller red-orange core, a warm orange light
	sgwBloodlustMist = spec("body", "impact", c(3, 0, 0, 1)), -- a burst of glowing heat out of the body, a ring of charcoal smoke rolling, a rising column of fury, a ring
	sgwBloodlustEmbers = spec("trail", "impact", c(2, 0, 0, 0)), -- red-orange embers and motes of fury rising
	-- Earthquake
	sgwEarthquakeCast = spec("body", "cast", c(2, 0, 0, 0)), -- pebbles hopping and dust trickling round the feet
	sgwEarthquakeCore = spec("core", "impact", c(3, 0, 1, 0)), -- a burst of rays low over the ground, a core, a light
	sgwEarthquakeRoll = spec("body", "impact", c(3, 0, 0, 2)), -- two rolling rings of dust, stone chips thrown out to the edge, a dust ring and cracks on the ground
	sgwEarthquakeSettle = spec("trail", "impact", c(2, 0, 0, 0)), -- pebbles raining back over the area, a dust haze hanging
	-- Intercept
	sgwInterceptCast = spec("body", "cast", c(2, 0, 0, 0)), -- golden glints off the shield hand, dust at the feet
	sgwInterceptLeap = spec("body", "impact", c(1, 0, 0, 0)), -- a golden streak arcing from the start to the ally, stars shed along it
	sgwInterceptLand = spec("core", "impact", c(4, 0, 1, 0)), -- a golden impact star, core and light where the Warrior lands, a dust ring
	sgwInterceptWard = spec("trail", "impact", c(2, 1, 0, 1)), -- on the guarded ally: a tether of light from the Warrior, a golden spiral, glints, falling motes, a ring
	-- Duel (Warrior tree A)
	sgwDuelCast = spec("body", "cast", c(2, 0, 0, 0)), -- fury-red sparks running up the raised blade, a red-orange glow at the chest
	sgwDuelFlash = spec("core", "impact", c(2, 0, 1, 0)), -- a red-orange burst of rays on the challenged enemy, a light
	sgwDuelRing = spec("body", "impact", c(1, 0, 0, 2)), -- two rings of red-orange light closing on the enemy's feet, a ring of sparks
	sgwDuelEmbers = spec("trail", "impact", c(1, 0, 0, 0)), -- embers rising round the challenged enemy
	-- LastBastion
	sgwLastBastionCast = spec("body", "cast", c(1, 0, 0, 1)), -- gold converging on the shield arm, a rune forming under the feet
	sgwLastBastionFlare = spec("core", "impact", c(3, 0, 1, 0)), -- a golden star over a core, a light
	sgwLastBastionDome = spec("body", "impact", c(3, 0, 0, 1)), -- a dome of golden glints and glow, sparks up from its rim, a ring of light
	sgwLastBastionMotes = spec("trail", "impact", c(1, 0, 0, 1)), -- golden motes settling over the body, a small rune fading (the Warrior and every covered ally)
	-- ShieldWall
	sgwShieldWallCast = spec("body", "cast", c(2, 0, 0, 0)), -- gold streaming off the braced shield, dust at the feet
	sgwShieldWallFlash = spec("core", "impact", c(3, 0, 1, 0)), -- a golden impact star before the shield, a light
	sgwShieldWallPlates = spec("body", "impact", c(1, 4, 0, 0)), -- four plates of light rising in an arc in front, glints over the wall
	sgwShieldWallDust = spec("trail", "impact", c(2, 0, 0, 0)), -- dust shoved forward, golden motes rising from the wall's line
	sgwShieldWallAlly = spec("trail", "impact", c(2, 0, 0, 1)), -- on every covered ally: glints round the body, a flash, a ring
	-- Cleave
	sgwCleaveCast = spec("body", "cast", c(2, 0, 0, 0)), -- steel streaks streaming off the drawn blade, dust at the feet
	sgwCleaveCore = spec("core", "impact", c(3, 0, 1, 0)), -- a steel impact star in the cone, a light
	sgwCleaveFan = spec("body", "impact", c(1, 6, 0, 0)), -- a fan of steel streaks across the cone, a wide crescent of blue steel caught up to the blade (two arcs of beams), its white-hot edge throwing sparks
	sgwCleaveDust = spec("trail", "impact", c(2, 0, 0, 0)), -- dust kicked across the cone, dark stone chips
	-- Rend
	sgwRendCast = spec("body", "cast", c(2, 0, 0, 0)), -- a glow of fury and rising sparks creeping off the blade
	sgwRendCore = spec("core", "impact", c(3, 0, 1, 0)), -- a rage-orange impact star, a soft orange light
	sgwRendTear = spec("body", "impact", c(3, 6, 0, 0)), -- a narrow band of glowing rage with a hot orange edge along the swing (arcs of beams), two crossing streaks of glowing rage shedding hot sparks, a burst of sparks
	sgwRendMist = spec("trail", "impact", c(2, 0, 0, 0)), -- charcoal smoke smouldering off the struck, glowing embers rising
	-- TitansWrath
	sgwTitansWrathCast = spec("body", "cast", c(1, 6, 0, 1)), -- golden ribbons spiralling up the body (arcs of beams), dust, a rune under the feet
	sgwTitansWrathCore = spec("core", "impact", c(3, 0, 1, 0)), -- a golden burst of rays over the ground, a light (every wave)
	sgwTitansWrathWave = spec("body", "impact", c(5, 0, 0, 1)), -- a giant ring of light, a rolling dust ring, four pillars of dust rising on the ring (every wave)
	sgwTitansWrathEmbers = spec("trail", "impact", c(2, 0, 0, 0)), -- golden embers rising over the area, stone chips (first wave)
	-- Carnage
	sgwCarnageCast = spec("body", "cast", c(2, 0, 0, 1)), -- a glowing red swirl waking under the feet, charcoal smoke curling, sparks rising
	sgwCarnageVortex = spec("body", "impact", c(1, 8, 0, 1)), -- a vortex inhaling: fiery spirals into the chest (beams), sparks of rage drawn in, a swirl closing
	sgwCarnageCore = spec("core", "impact", c(3, 0, 1, 0)), -- (as the vortex closes) a burning red star over a smaller red-orange core, a warm orange light
	sgwCarnageHaze = spec("trail", "impact", c(2, 0, 0, 0)), -- charcoal smoke round the body, glowing sparks rising
	-- BattleCry
	sgwBattleCryCast = spec("body", "cast", c(2, 0, 0, 0)), -- heat sparks drawn to the head over a glow in the chest
	sgwBattleCryCore = spec("core", "impact", c(3, 0, 1, 0)), -- a burst of rays at the head, a light
	sgwBattleCryRings = spec("body", "impact", c(3, 0, 0, 3)), -- three rings of heat and smoke rolling out from the head one after another
	sgwBattleCryHeat = spec("trail", "impact", c(2, 0, 0, 0)), -- embers drifting up, a heat haze
	-- WarBanner
	sgwWarBannerCast = spec("body", "cast", c(2, 0, 0, 0)), -- golden stars converging on the raised hand, dust
	sgwWarBannerCore = spec("core", "impact", c(3, 0, 1, 0)), -- a golden star where the banner is planted, a light
	sgwWarBannerColumn = spec("body", "impact", c(1, 2, 0, 1)), -- a column of light (a wide and a white beam) over a turning rune, a dust ring
	sgwWarBannerMotes = spec("trail", "impact", c(2, 0, 0, 0)), -- motes rising in the column, sparks thrown out over the ground
	-- CrushingBlow
	sgwCrushingBlowCast = spec("body", "cast", c(2, 0, 0, 0)), -- hot sparks converging on the raised weapon's glowing tip
	sgwCrushingBlowCore = spec("core", "impact", c(3, 0, 1, 0)), -- a white-hot impact star, a light
	sgwCrushingBlowImpact = spec("body", "impact", c(2, 0, 0, 1)), -- streaks driving down into the target, stone chips and sparks bursting from the ground, cracks
	sgwCrushingBlowDust = spec("trail", "impact", c(2, 0, 0, 0)), -- a dust ring, pebbles hopping
	-- AdvanceOrder
	sgwAdvanceOrderCast = spec("body", "cast", c(1, 0, 0, 1)), -- golden stars streaming off the levelled weapon, a war rune under the feet
	sgwAdvanceOrderCore = spec("core", "impact", c(3, 0, 1, 0)), -- a golden star before the Warrior, a light
	sgwAdvanceOrderSurge = spec("body", "impact", c(1, 0, 0, 1)), -- a forward surge of golden streaks, a dust wave rolling forward, a ring
	sgwAdvanceOrderEmbers = spec("trail", "impact", c(1, 0, 0, 0)), -- embers swirling up round the Warrior
	sgwAdvanceOrderAlly = spec("trail", "impact", c(1, 0, 0, 1)), -- on every ally reached: an updraft of golden motes, a ring at the feet
	-- ShieldSweep
	sgwShieldSweepCast = spec("body", "cast", c(2, 0, 0, 0)), -- gold glow and stars streaming off the shield
	sgwShieldSweepCore = spec("core", "impact", c(3, 0, 1, 0)), -- an amber-gold impact star in the cone, a dim light
	sgwShieldSweepArc = spec("body", "impact", c(2, 7, 0, 0)), -- one band of deep gold caught up to the shield (beams), a bright rim over it shedding stars, a thin echo under it, sparks at its end
	sgwShieldSweepDust = spec("trail", "impact", c(2, 0, 0, 0)), -- dust pushed over the cone, golden motes hanging on the arc
	-- ShieldBash
	sgwShieldBashCast = spec("body", "cast", c(2, 0, 0, 0)), -- gold converging on the braced shield, dust at the feet
	sgwShieldBashCore = spec("core", "impact", c(3, 0, 1, 0)), -- a pale gold impact star, a light
	sgwShieldBashBurst = spec("body", "impact", c(2, 0, 0, 1)), -- a forward cone of golden light and sparks, a standing ring of light, streaks through the target
	sgwShieldBashStun = spec("trail", "impact", c(1, 0, 0, 0)), -- golden stars circling over the target's head
	-- Vindicate
	sgwVindicateCast = spec("body", "cast", c(1, 0, 0, 1)), -- golden stars rising off the blade, a rune under the feet
	sgwVindicateCore = spec("core", "impact", c(3, 0, 1, 0)), -- a golden star, a light
	sgwVindicateColumn = spec("body", "impact", c(1, 3, 0, 1)), -- a column of light falling on the target, a crescent of golden sparks along the swing, a ring
	sgwVindicateMotes = spec("trail", "impact", c(1, 0, 0, 1)), -- golden motes rising from the ground, a small rune fading
	-- BrutalStrike
	sgwBrutalStrikeCast = spec("body", "cast", c(1, 4, 0, 0)), -- fiery red ribbons coiling round the weapon's tip (arcs of beams), rising sparks
	sgwBrutalStrikeCore = spec("core", "impact", c(3, 0, 1, 0)), -- a rage-orange impact star, a soft orange light
	sgwBrutalStrikeShock = spec("body", "impact", c(3, 6, 0, 1)), -- a standing red shock ring, hot sparks and a red glow driven through the target, a band of glowing rage along the swing with a hot edge throwing sparks (arcs of beams)
	sgwBrutalStrikeDebris = spec("trail", "impact", c(2, 0, 0, 0)), -- stone chips and a dust puff at the target's feet
	-- Sunder
	sgwSunderCast = spec("body", "cast", c(2, 0, 0, 0)), -- steel glints at the tip, dust drawn to the feet
	sgwSunderCore = spec("core", "impact", c(3, 0, 1, 0)), -- a steel impact star, a light
	sgwSunderShatter = spec("body", "impact", c(2, 6, 0, 0)), -- a crescent of blue steel along the swing with a white-hot edge (arcs of beams), steel shards of the armour flung out, white-hot sparks
	sgwSunderFissure = spec("trail", "impact", c(2, 0, 0, 1)), -- a glowing crack running from the Warrior to the target, embers and dust along it, cracks
	-- WarStomp
	sgwWarStompCast = spec("body", "cast", c(2, 0, 0, 0)), -- heat sparks sinking into the feet, dust swirling
	sgwWarStompCore = spec("core", "impact", c(3, 0, 1, 0)), -- a burst of rays low over the ground, a light
	sgwWarStompStar = spec("body", "impact", c(1, 0, 0, 2)), -- a star of glowing cracks running out over the ground, rays and cracks images, sparks skidding
	sgwWarStompEmbers = spec("trail", "impact", c(2, 0, 0, 0)), -- embers rising from the cracks, a dust ring
	-- Execute
	sgwExecuteCast = spec("body", "cast", c(3, 0, 0, 0)), -- glowing embers gathering on the blade, charcoal smoke curling off it, over a glow of fury
	sgwExecuteCore = spec("core", "impact", c(3, 0, 1, 0)), -- a rage-orange impact star, a soft orange light
	sgwExecuteSlash = spec("body", "impact", c(3, 6, 0, 0)), -- a charcoal band along the downward swing with a fiery edge throwing sparks (arcs of beams), a heavy burst of hot sparks, a dark smoke ring
	sgwExecuteSmoke = spec("trail", "impact", c(2, 0, 0, 0)), -- dark smoke rising, glowing embers
	-- Fury spent (furyConsume of Rend, Carnage, Execute: SkillVfx extras)
	sgwFuryDraw = spec("body", "impact", c(5, 0, 0, 1)), -- glowing fury heating up as it is drawn into the chest, a pulse ring, a puff of charcoal smoke
}

return table.freeze(list)
