--!strict
-- The Mage's skill signatures (owner 2026-12-08, Data/SgVfxPieces): the `sgm` pieces of client/Vfx/SgMage, one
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
	sgmHeatFlash = spec("core", "impact", c(3, 0, 1, 0)), -- the flash of a fire blow: a white-hot core, a puff of flame, its light
	sgmCinders = spec("trail", "impact", c(3, 0, 0, 0)), -- black smoke rolling up, embers drifting, small flames licking the ground
	sgmFrostFlash = spec("core", "impact", c(3, 0, 1, 0)), -- the flash of an ice blow: a pale core, star glints, a cold light
	sgmRime = spec("trail", "impact", c(2, 0, 0, 1)), -- low frost mist, snow glitter falling, a frost star on the ground
	sgmStormCore = spec("core", "impact", c(3, 0, 1, 0)), -- the flash of a lightning blow: a violet-white core, crackling sparks, a double flicker
	sgmStatic = spec("trail", "impact", c(3, 0, 0, 0)), -- sparks spinning a moment, violet motes, a late flicker of tiny crackles
	sgmArcaneCore = spec("core", "impact", c(3, 0, 1, 0)), -- the flash of an arcane blow: a violet core, a burst of stars, a light
	sgmMotes = spec("trail", "impact", c(2, 0, 0, 0)), -- stars and blue motes drifting up
	sgmElemCore = spec("core", "impact", c(3, 0, 1, 0)), -- the flash of an element-adaptive blow in the weapon's school
	sgmElemAsh = spec("trail", "impact", c(3, 0, 0, 1)), -- what an element-adaptive blow leaves, in the weapon's school
	sgmFireboltCast = spec("body", "cast", c(2, 0, 0, 0)), -- Fire Bolt: a flame licking the tip, sparks drawn in
	sgmFireboltShot = spec("body", "release", c(2, 0, 0, 0)), -- a small fire comet
	sgmFireboltHit = spec("body", "impact", c(3, 0, 0, 0)), -- a splash of fire, sparks, a wisp of smoke
	sgmFireballCast = spec("body", "cast", c(4, 0, 0, 1)), -- Fireball: fire gathered between the hands over a burning rune
	sgmFireballShot = spec("body", "release", c(3, 0, 0, 0)), -- a big flaming comet to the point
	sgmFireballBlast = spec("body", "impact", c(6, 0, 0, 1)), -- a fire mushroom: stem, cap of fire and smoke, fire and dust rolling out, a heat ring
	sgmMeteorCast = spec("body", "cast", c(3, 0, 0, 2)), -- Meteor: fire spiralling up round the caster, a rune at the feet, a circle on the target
	sgmMeteorRift = spec("body", "impact", c(3, 0, 1, 1), true), -- the burning rift in the sky the rock falls out of
	sgmMeteorCrash = spec("body", "impact", c(5, 0, 0, 1)), -- a crater of fire: flames, rocks, molten sparks, a dust ring, a heat ring
	sgmMeteorStormCast = spec("body", "cast", c(2, 0, 0, 1)), -- Rain of Meteors: burning hands, fire ribbons climbing into the sky
	sgmStormRift = spec("body", "impact", c(3, 0, 1, 2), true), -- a huge burning rift over the circle, the circle glowing red under it
	sgmStormRock = spec("body", "impact", c(4, 0, 0, 0)), -- every rock: a small crater of fire, rocks and dust
	sgmFlameWaveCast = spec("body", "cast", c(3, 0, 0, 0)), -- Flame Wave: both palms burning, heat drawn in
	sgmFlameWave = spec("body", "impact", c(4, 0, 0, 0)), -- a rolling wall of flame through the cone, smoke and embers behind it
	sgmEmberShieldCast = spec("body", "cast", c(2, 0, 0, 1)), -- Ember Shield: embers drawn round the crossed arms, fire at the feet
	sgmEmberRing = spec("body", "impact", c(5, 0, 0, 1)), -- a ring of fire whirling round the body, a fire ring thrown out
	sgmPyroblastCast = spec("body", "cast", c(6, 0, 1, 1)), -- Pyroblast: a sun swelling over the hands, a great rune at the feet
	sgmPyroblastShot = spec("body", "release", c(3, 0, 1, 0)), -- a heavy comet of fire trailing smoke
	sgmPyroblastBlast = spec("body", "impact", c(5, 0, 0, 2)), -- a great detonation: a fireball, a heat ring and rays, fire and smoke rolling out
	sgmCombustionCast = spec("body", "cast", c(3, 0, 0, 0)), -- Combustion: a flicker of flame at the snapping fingers, embers rising from the target
	sgmCombustion = spec("body", "impact", c(5, 0, 0, 1)), -- flames erupting from inside the target, licking up the body, a fire ring
	sgmImmolateCast = spec("body", "cast", c(2, 0, 0, 1)), -- Immolate: flame streaming off the weapon, a rune catching fire under the target
	sgmImmolatePillar = spec("body", "impact", c(4, 0, 1, 1)), -- a pillar of fire with a spiral of flame
	sgmIceShardCast = spec("body", "cast", c(3, 0, 0, 0)), -- Ice Shard: frost mist and little shards drawn between the hands
	sgmIceShardShot = spec("body", "release", c(3, 0, 0, 0)), -- a frosty shard shedding ice
	sgmIceShardBurst = spec("body", "impact", c(3, 0, 0, 0)), -- a small shard burst
	sgmGlacialSpikeCast = spec("body", "cast", c(5, 0, 0, 1)), -- Glacial Spike: a crystal swelling in the hands under falling snow
	sgmGlacialSpikeShot = spec("body", "release", c(4, 0, 0, 0)), -- a heavy trail of shards and mist
	sgmGlacialBurst = spec("body", "impact", c(5, 0, 0, 1)), -- a big shard burst with crystals jutting out of the ground
	sgmFrostNovaCast = spec("body", "cast", c(2, 0, 0, 1)), -- Frost Nova: frost in the raised hands, cold mist sucked to the feet
	sgmFrostNova = spec("body", "impact", c(3, 0, 0, 2)), -- a frost bloom over the ground with crystals on its rim
	sgmHailCast = spec("body", "cast", c(3, 0, 0, 0)), -- Hailstorm: mist rising from the hands into a grey cloud over the circle
	sgmHail = spec("body", "impact", c(5, 0, 0, 0)), -- hail falling out of the cloud, splintering on the ground (every wave)
	sgmBlizzardCast = spec("body", "cast", c(2, 0, 0, 1)), -- Blizzard: snow whirling round the caster, a frost circle forming
	sgmBlizzard = spec("body", "impact", c(8, 0, 0, 1)), -- a swirling snow storm over a turning ice spiral (every wave)
	sgmIceBarrierCast = spec("body", "cast", c(2, 0, 0, 1)), -- Ice Barrier: frost drawn up from the ground into the hands
	sgmIceBarrier = spec("body", "impact", c(5, 0, 0, 1)), -- ice crystals orbiting the body as the shell closes
	sgmFrozenOrbCast = spec("body", "cast", c(3, 0, 0, 0)), -- Frozen Orb: an icy orb forming in the swung hand
	sgmFrozenOrb = spec("body", "impact", c(8, 0, 0, 0)), -- a slowly spinning orb shedding shards (every wave)
	sgmDeepFreezeCast = spec("body", "cast", c(2, 0, 0, 0)), -- Deep Freeze: frost threads from the hands, mist closing round the target
	sgmDeepFreeze = spec("body", "impact", c(5, 0, 0, 1)), -- the target encased in big crystals that hold and melt
	sgmShatterCast = spec("body", "cast", c(3, 0, 0, 0)), -- Shatter: frost on the fist, the frozen target glinting
	sgmShatter = spec("body", "impact", c(5, 0, 0, 1)), -- the target exploding into glittering shards
	sgmLightningBoltCast = spec("body", "cast", c(2, 6, 0, 0)), -- Lightning Bolt: violet crackling arcs and a glow at the tip, at the hand while the tip is behind the body
	sgmLightningBoltShot = spec("body", "release", c(3, 8, 1, 0)), -- the bolt chased by lightning along its flight, a violet bolt stretched behind its head in a glow, a deep violet glow on its head
	sgmLightningBoltHit = spec("body", "impact", c(2, 8, 0, 1)), -- a crack down onto the struck, three forks into the ground, a scorch of cracks
	sgmChainLightningCast = spec("body", "cast", c(2, 6, 0, 0)), -- Chain Lightning: a crackling ball in the thrown-back hand
	sgmChainLink = spec("body", "impact", c(4, 8, 0, 0)), -- a thick violet bolt striking twice under a deep violet halo, body to body, crackle
	sgmStaticShockCast = spec("body", "cast", c(2, 4, 0, 0)), -- Static Shock: the charged hand, arcs round the palm
	sgmStaticShock = spec("body", "impact", c(1, 8, 1, 0)), -- zaps palm to target, small arcs crawling over the stunned body
	sgmStormArmorCast = spec("body", "cast", c(1, 4, 0, 1)), -- Storm Armor: static on the chest, arcs from the ground to the fists
	sgmStormArmor = spec("body", "impact", c(4, 8, 0, 1)), -- bolts leaping up into the body, electric ribbons winding round it
	sgmThunderStrikeCast = spec("body", "cast", c(2, 6, 0, 0)), -- Thunder Strike: arcs climbing from the raised tip, a dark cloud over the target
	sgmThunderMark = spec("body", "impact", c(1, 2, 0, 1), true), -- a crackling sigil under the target while the bolt is coming
	sgmThunderStrike = spec("body", "impact", c(5, 6, 1, 1)), -- a massive bolt from the sky, arcs running out over the ground
	sgmThunderstormCast = spec("body", "cast", c(2, 6, 0, 0)), -- Thunderstorm: arcs from the tip into the gathering cloud
	sgmThunderstormField = spec("body", "impact", c(1, 0, 0, 1)), -- rain and a faint sigil under the cloud
	sgmThunderstormBolt = spec("body", "impact", c(3, 8, 0, 0)), -- every bolt from the cloud, thick and forked, splashing sparks
	sgmBallLightningCast = spec("body", "cast", c(2, 4, 0, 0)), -- Ball Lightning: a crackling sphere spun between the hands
	sgmBallLightning = spec("body", "impact", c(4, 6, 1, 0)), -- a ball of light zapping the ground round it (every wave)
	sgmLightningLanceCast = spec("body", "cast", c(2, 4, 0, 0)), -- Lightning Lance: a lance of sparks forming along the aim
	sgmLightningLance = spec("body", "impact", c(3, 5, 1, 0)), -- a straight thick lance of lightning down the line
	sgmTempestCast = spec("body", "cast", c(4, 0, 0, 0)), -- Tempest: wind and static whirling round the caster, the sky darkening
	sgmTempestEye = spec("body", "impact", c(2, 0, 0, 1)), -- the eye of the storm turning on the ground, gusts and sleet
	sgmTempestBolt = spec("body", "impact", c(3, 6, 0, 1)), -- every bolt a violet double strike with a ring
	sgmBlinkCast = spec("body", "cast", c(1, 0, 0, 1)), -- Blink: motes collapsing onto the body over a flashing rune
	sgmBlink = spec("body", "impact", c(3, 2, 0, 2)), -- an arcane tear at both ends, a streak of stars between them
	sgmManaShieldCast = spec("body", "cast", c(2, 0, 0, 1)), -- Mana Shield: a rune forming overhead, stars drawn to the hands
	sgmManaShield = spec("body", "impact", c(2, 0, 0, 3)), -- a hex sphere of turning runes and stars round the body
	sgmEvocation = spec("body", "impact", c(5, 0, 0, 3)), -- runes orbiting, a magic circle, stars drawn into the chest every half second
	sgmArcaneDischargeCast = spec("body", "cast", c(2, 0, 0, 0)), -- Arcane Discharge: the charges orbiting the tip drawn in
	sgmArcaneMissiles = spec("body", "release", c(3, 0, 0, 0)), -- arcane missiles (more with every charge) curving to the target
	sgmArcaneBurst = spec("body", "impact", c(3, 0, 0, 1)), -- a nova of stars over a flashing rune, bigger with the charges
	sgmArcaneTorrent = spec("body", "impact", c(7, 5, 0, 0)), -- a thick arcane beam: soft violet glow, deep violet body, waves, pale core; stars spiralling round it, the tip aglow (every tick)
	sgmVortexCast = spec("body", "cast", c(1, 4, 0, 0)), -- Elemental Vortex: four-colour motes circling the hands (arcs of beams)
	sgmVortex = spec("body", "impact", c(5, 0, 0, 1)), -- a four-colour vortex winding up round the caster (every wave)
	sgmCataclysmCast = spec("body", "cast", c(1, 0, 0, 2)), -- Cataclysm: the element drawn in from far, a circle forming on the target
	sgmCataclysmRift = spec("body", "impact", c(3, 0, 1, 1), true), -- a low rift over the circle for the whole cataclysm
	sgmCataclysmBlow = spec("body", "impact", c(5, 4, 0, 1)), -- every wave a blow of the weapon's element with rock thrown out
	-- Extra events (SkillVfx extras)
	sgmCombustionBurst = spec("core", "impact", c(5, 0, 1, 0)), -- Combustion's detonate: the burns erupt, a fire ring, smoke
	sgmBallFinale = spec("core", "impact", c(4, 8, 1, 1)), -- Ball Lightning's finale: bolts lash the ground, sparks, static
	sgmShatterBreak = spec("core", "impact", c(4, 0, 1, 1)), -- Shatter's break: shards flung out, glitter, mist, rime
}

return table.freeze(list)
