--!strict
-- The Hunter's skill signatures (owner 2026-12-08, Data/SgVfxPieces): the `sgh` pieces of client/Vfx/SgHunter, one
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
	-- Aimed Shot
	sghAimedDraw = spec("body", "cast", c(4, 0, 0, 0)), -- wind and leaves gathering into the bow, dust at the feet
	sghAimedRelease = spec("body", "release", c(3, 0, 0, 0)), -- a ring of wind round the shot, the streak riding it
	sghAimedHit = spec("core", "impact", c(4, 0, 1, 0)), -- a crisp white star, sparks through the target
	sghAimedSplinters = spec("trail", "impact", c(3, 0, 0, 0)), -- wood splinters, leaves, a dust puff
	-- Double Shot
	sghTwinRelease = spec("body", "release", c(1, 0, 0, 0)), -- a thin quick streak per shot
	sghTwinHit = spec("core", "impact", c(4, 0, 0, 1)), -- a small star, one side then the other, streaks running on through, a ring facing the bow
	sghTwinChips = spec("trail", "impact", c(3, 0, 0, 0)), -- splinters, a little dust and a feather of the fletching
	-- Disengage
	sghLeapKick = spec("core", "impact", c(4, 0, 0, 0)), -- leaves and dust bursting where the leap starts
	sghLeapArc = spec("body", "impact", c(1, 0, 0, 0)), -- wind and leaf ribbons along the backflip
	sghLeapLand = spec("trail", "impact", c(2, 0, 0, 1)), -- a dust ring and a ring of wind where it lands
	-- Arrow Rain
	sghRainLoose = spec("body", "release", c(2, 0, 0, 0)), -- streaks shot up into the sky
	sghRainBite = spec("core", "impact", c(2, 0, 0, 0)), -- glints where every wave's arrows bite
	sghRainShower = spec("trail", "impact", c(6, 0, 0, 1)), -- dust and leaves thrown up every wave, a dusty ring
	-- Venom Arrow
	sghVenomRelease = spec("body", "release", c(1, 0, 0, 0)), -- a green streak dripping venom
	sghVenomPop = spec("core", "impact", c(5, 0, 1, 1)), -- a small green pop of bubbles, venom drops arcing to the ground, a toxic swirl under the enemy
	sghVenomBubbles = spec("trail", "impact", c(2, 0, 0, 0)), -- bubbles rising from the struck, green mist
	-- Volley
	sghVolleyBurst = spec("core", "impact", c(3, 0, 1, 0)), -- a burst of wind at the bow
	sghVolleyStreaks = spec("body", "impact", c(0, 0, 0, 0)), -- a fan of streaks with the arrows
	sghVolleyDust = spec("trail", "impact", c(4, 0, 0, 0)), -- dust and leaves kicked up on the far arc
	-- Piercing Arrow
	sghPierceDraw = spec("body", "cast", c(1, 3, 0, 0)), -- a helix of wind round the drawing bow (arcs of beams)
	sghPierceFlash = spec("core", "impact", c(3, 0, 1, 0)), -- a ring of wind bursting at the bow
	sghPierceTear = spec("body", "impact", c(3, 0, 0, 0)), -- the arrow, a line of wind, rings along it
	sghPierceLeaves = spec("trail", "impact", c(2, 0, 0, 0)), -- leaves and dust sucked after the shot
	-- Draw a Bead
	sghBeadAim = spec("body", "cast", c(1, 0, 0, 0)), -- wind gathering at the bow
	sghBeadCross = spec("body", "impact", c(1, 4, 0, 0)), -- a crosshair of wind narrowing on the prey
	sghBeadGlint = spec("core", "impact", c(2, 0, 1, 0)), -- the sighted prey glints
	sghBeadMotes = spec("trail", "impact", c(1, 0, 0, 0)), -- motes circling the prey
	-- Storm Arrow
	sghStormCall = spec("body", "cast", c(2, 3, 0, 0)), -- bolts from the sky into the raised arrow
	sghStormWrap = spec("body", "release", c(1, 4, 0, 0)), -- lightning crawling round the flying arrow
	sghStormBlast = spec("core", "impact", c(3, 0, 1, 0)), -- a blue-white core
	sghStormForks = spec("body", "impact", c(2, 8, 0, 0)), -- a bolt from the sky, two forks over the ground
	sghStormCrackle = spec("trail", "impact", c(1, 0, 0, 1)), -- sparks crackling on a scorched ring
	-- Heartseeker
	sghHeartFocus = spec("body", "cast", c(3, 0, 0, 0)), -- red-gold motes, a heartbeat in the hand, a gold thread
	sghHeartSpiral = spec("body", "release", c(0, 0, 0, 0)), -- red and gold ribbons spiralling round the shot
	sghHeartBurst = spec("core", "impact", c(3, 0, 1, 0)), -- a heart of light with gold rays
	sghHeartRing = spec("body", "impact", c(2, 0, 0, 1)), -- a ring of gold sparks, rays on the ground
	sghHeartMotes = spec("trail", "impact", c(2, 0, 0, 0)), -- gold motes rising, red mist
	-- Frost Trap
	sghSnareCore = spec("core", "impact", c(2, 0, 1, 0)), -- trigger of every trap: a core and a star at the plate, a light
	sghFrostArm = spec("trail", "impact", c(2, 0, 0, 1)), -- frost settling, three blinks, a cold ring
	sghFrostBloom = spec("body", "impact", c(3, 0, 0, 1)), -- trigger: ice crystals blooming, shards flying out
	sghFrostMist = spec("trail", "impact", c(2, 0, 0, 0)), -- trigger: cold mist rolling, glints
	-- Venom Snare
	sghVenomArm = spec("trail", "impact", c(1, 0, 0, 1)), -- venom welling up over a green glow
	sghVenomGeyser = spec("body", "impact", c(3, 0, 0, 0)), -- trigger: a geyser of venom, a mist ring
	sghVenomPool = spec("trail", "impact", c(1, 0, 0, 1)), -- trigger: a bubbling, swirling pool
	-- Snarefield
	sghFieldArm = spec("trail", "impact", c(3, 0, 0, 0)), -- a snare glinting twice as it lands
	sghFieldSnap = spec("body", "impact", c(2, 2, 0, 0)), -- trigger: steel jaws snapping, sparks
	sghFieldDust = spec("trail", "impact", c(3, 0, 0, 0)), -- trigger: dust, leaves and chips kicked up
	-- Hunter's Snare (Hunter A, the Trapper): green and amber, never the Frost Trap's ice
	sghHuntArm = spec("trail", "impact", c(2, 0, 0, 1)), -- an amber ring of the catch, leaves curling in, amber glints
	sghHuntSnap = spec("body", "impact", c(3, 0, 0, 1)), -- trigger: green vines whipping in, amber sparks, a closing swirl
	-- Camouflage
	sghCamoGather = spec("body", "cast", c(1, 0, 0, 0)), -- leaves drawn to the crouching hunter
	sghCamoSwirl = spec("body", "impact", c(3, 0, 0, 0)), -- leaves swirling up round the body
	sghCamoSmoke = spec("trail", "impact", c(2, 0, 0, 0)), -- a puff of forest smoke hiding it
	-- Falcon
	sghFalconPerch = spec("body", "cast", c(2, 0, 0, 0)), -- wind and feathers on the raised forearm
	sghFalconLift = spec("core", "impact", c(4, 0, 0, 0)), -- a gust ring and feathers as the bird leaves
	sghFalconWake = spec("trail", "impact", c(1, 0, 0, 0)), -- wind spiralling up after it, feathers drifting
	-- Hunter's Mark
	sghMarkFlash = spec("core", "impact", c(4, 0, 1, 0)), -- a red flash on the prey, glints thrown out
	sghMarkReticle = spec("body", "impact", c(1, 0, 0, 2)), -- a closing ring over the rune, a star over the head
	sghMarkMotes = spec("trail", "impact", c(1, 0, 0, 0)), -- red motes sinking round it
	-- The Drive
	sghDriveLoose = spec("body", "release", c(2, 0, 0, 0)), -- streaks shot up in a sweep
	sghDriveFlashes = spec("core", "impact", c(2, 0, 1, 0)), -- stars flashing round the rim in order
	sghDriveWall = spec("trail", "impact", c(3, 0, 0, 1)), -- a wall of dust and leaves running round the rim
	-- Pinning Shot
	sghPinRelease = spec("body", "release", c(1, 0, 0, 0)), -- a low streak, a downward gust
	sghPinFlash = spec("core", "impact", c(3, 0, 1, 0)), -- a flash at the prey's feet
	sghPinStakes = spec("body", "impact", c(1, 4, 0, 0)), -- stakes of light driven round the feet
	sghPinBind = spec("trail", "impact", c(1, 0, 0, 1)), -- a binding ring tightening, leaves pressed flat
	-- Wind Step
	sghWindPush = spec("core", "impact", c(3, 0, 0, 0)), -- a push-off throwing a ring of wind
	sghWindGust = spec("body", "impact", c(0, 0, 0, 1)), -- gust ribbons round the hunter, wind rushing past, a whirl underfoot
	sghWindTrail = spec("trail", "impact", c(2, 0, 0, 0)), -- wind motes and leaves after the feet
	-- Heavy Bolt
	sghHeavyBrace = spec("body", "cast", c(2, 0, 0, 0)), -- dust at the braced feet, iron glints
	sghHeavyRecoil = spec("body", "release", c(2, 0, 0, 0)), -- a smoky recoil, a dark heavy streak
	sghHeavyThud = spec("core", "impact", c(5, 0, 1, 1)), -- a dull heavy star, a dust shock ring, a snapping ring, cracks
	sghHeavyDebris = spec("trail", "impact", c(2, 0, 0, 1)), -- rock debris, a dust crater
	-- Net Shot
	sghNetThunk = spec("body", "release", c(1, 0, 0, 0)), -- a thunk, a puff, the net's arc
	sghNetMesh = spec("body", "impact", c(0, 6, 0, 0)), -- strands spreading as they drop
	sghNetCore = spec("core", "impact", c(2, 0, 0, 0)), -- a glint where the net lands
	sghNetLand = spec("trail", "impact", c(2, 0, 0, 0)), -- dust and fibres where it lands
	-- Executioner's Bolt
	sghDeadlyCoat = spec("body", "cast", c(2, 0, 0, 0)), -- venom dripping off the bolt
	sghDeadlyRelease = spec("body", "release", c(2, 0, 0, 0)), -- a heavy green streak dripping venom
	sghDeadlyBurst = spec("core", "impact", c(3, 0, 1, 0)), -- a dark-green flash with rays
	sghDeadlySplash = spec("body", "impact", c(2, 0, 0, 1)), -- a crown splash of venom, a pool
	sghDeadlyFumes = spec("trail", "impact", c(2, 0, 0, 0)), -- toxic fumes rising
	-- Falcon strikes (falconStrike / falconDive: SkillVfx extras)
	sghFalconStrike = spec("core", "impact", c(4, 3, 0, 0)), -- a gust snap, three claw streaks, feathers bursting
	sghFalconDive = spec("body", "impact", c(1, 1, 0, 1)), -- the stoop's streak from above, a gust ring, dust
}

return table.freeze(list)
