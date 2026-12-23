--!strict
-- Skill animations of characters (S28, DESIGN §14): one procedural motion per active skill, played by
-- AnimationController through Logic/SkillPose (Motor6D.Transform over the default animation, like the S22 attack
-- poses). Same joint frame as Data/AttackMotions — degrees, CFrame.fromEulerAnglesYXZ(x, y, z) in the torso frame:
--   arms (rShoulder, rElbow, rWrist, lShoulder, lElbow, lWrist): z tilts the hanging limb sideways (+ towards the
--     character's right), x lifts it forward / up, y turns the lifted limb to the left; elbows / wrists bend with +x;
--   waist: + x leans back, + y turns the upper body left;
--   root (whole body, the RootJoint; HumanoidRootPart is not moved): { pitch (+ leans back), yaw (+ left), roll,
--     lift in studs } — a visual jump or crouch only, the physics body stays where it is;
--   neck (2026-12-22): the head against the chest, x up, y left: keeps the face on the target while the body turns;
--   rHip, lHip: x lifts the leg forward, z sideways (+ right); rKnee, lKnee: { bend } (+ the shin folds back).
-- `keys` are { t, pose, ease } (t = seconds from the start, poses absolute; a joint missing from every key is left
-- to the default animation, so a motion without legs keeps walking); after the last key the pose returns to rest
-- over `recover`. Events: `hit` (melee blow, area burst — the server delays the damage by it, at most 0.6 s),
-- `release` (projectile leaves), `land` (end of a jump). `loop` repeats a stretch while a channel lasts; `lock`
-- holds the character still while the motion plays (unless a breakpoint lets it move, Data/Skills castMove);
-- `trail` shows the weapon trail from..to (seconds).
-- `clip` (S113): a real clip `{ id, hit = "Hit", speed?, hitTime? }` plays instead of the keys; its marker is fitted to
-- the motion's `hit` (or `release`) (Logic/ClipFit); the keys stay as the fallback. Never on a channel (`loop`).
-- `variants` (S114): other keys for a weapon family (Data/AttackMotions.byWeapon: "slash2h", "thrust", …), a number of
-- waves of the cast (the `w` of the cast event: breakpoints and nodes adding hits) or a cast while walking (castMove,
-- the `mv` of the cast event). A variant has no events: hit / release / land / loop / lock always come from the motion
-- itself, so the server's times never change (tests/fixtures/skill_timing). Logic/SkillPose.pick chooses the first
-- variant whose given conditions all hold (`hits` = at least that many waves); a clip plays only for the motion itself.

local Types = require("./SkillMotionTypes")

export type Joint = Types.Joint
export type Pose = Types.Pose
export type Ease = Types.Ease
export type Key = Types.Key
export type Clip = Types.Clip
export type Variant = Types.Variant
export type Motion = Types.Motion

local SkillMotions = {}

SkillMotions.ARM_JOINTS = { "rShoulder", "rElbow", "rWrist", "lShoulder", "lElbow", "lWrist" }
SkillMotions.JOINTS = {
	"rShoulder",
	"rElbow",
	"rWrist",
	"lShoulder",
	"lElbow",
	"lWrist",
	"waist",
	"root",
	"rHip",
	"lHip",
	"rKnee",
	"lKnee",
	"neck",
}
-- Values per joint (root has a lift, knees only bend).
SkillMotions.SIZE = { root = 4, rKnee = 1, lKnee = 1 }
SkillMotions.MAX_HIT = 0.6

-- The motions themselves: one module per skill (2026-12-23, the reworked motions of every active skill), written by
-- tools/anim/film/kin.py from art/zespol/animacje/<id>/v1*.spec.py; docs/zespol/animacje/INTEGRACJA.md says which version.
local motions: { [string]: Motion } = {
	advanceOrder = require("./SkillKeys/advanceOrder"),
	aimedShot = require("./SkillKeys/aimedShot"),
	arcaneDischarge = require("./SkillKeys/arcaneDischarge"),
	arcaneTorrent = require("./SkillKeys/arcaneTorrent"),
	arrowRain = require("./SkillKeys/arrowRain"),
	auraOfEndurance = require("./SkillKeys/auraOfEndurance"),
	ballLightning = require("./SkillKeys/ballLightning"),
	battleCry = require("./SkillKeys/battleCry"),
	bladeWhirl = require("./SkillKeys/bladeWhirl"),
	blindingLight = require("./SkillKeys/blindingLight"),
	blink = require("./SkillKeys/blink"),
	blizzard = require("./SkillKeys/blizzard"),
	bloodlust = require("./SkillKeys/bloodlust"),
	brandOfLight = require("./SkillKeys/brandOfLight"),
	brutalStrike = require("./SkillKeys/brutalStrike"),
	camouflage = require("./SkillKeys/camouflage"),
	carnage = require("./SkillKeys/carnage"),
	cataclysm = require("./SkillKeys/cataclysm"),
	chainLightning = require("./SkillKeys/chainLightning"),
	charge = require("./SkillKeys/charge"),
	circleOfLight = require("./SkillKeys/circleOfLight"),
	cleave = require("./SkillKeys/cleave"),
	combustion = require("./SkillKeys/combustion"),
	consecrate = require("./SkillKeys/consecrate"),
	counterspell = require("./SkillKeys/counterspell"),
	crushingBlow = require("./SkillKeys/crushingBlow"),
	deadlyBolt = require("./SkillKeys/deadlyBolt"),
	deepFreeze = require("./SkillKeys/deepFreeze"),
	disengage = require("./SkillKeys/disengage"),
	divineIntervention = require("./SkillKeys/divineIntervention"),
	doubleShot = require("./SkillKeys/doubleShot"),
	drawBead = require("./SkillKeys/drawBead"),
	drive = require("./SkillKeys/drive"),
	duel = require("./SkillKeys/duel"),
	earthquake = require("./SkillKeys/earthquake"),
	elementalBurst = require("./SkillKeys/elementalBurst"),
	elementalVortex = require("./SkillKeys/elementalVortex"),
	emberShield = require("./SkillKeys/emberShield"),
	evocation = require("./SkillKeys/evocation"),
	execute = require("./SkillKeys/execute"),
	falcon = require("./SkillKeys/falcon"),
	falconDive = require("./SkillKeys/falconDive"),
	fireball = require("./SkillKeys/fireball"),
	firebolt = require("./SkillKeys/firebolt"),
	firewall = require("./SkillKeys/firewall"),
	flameWave = require("./SkillKeys/flameWave"),
	fortuneDice = require("./SkillKeys/fortuneDice"),
	frostNova = require("./SkillKeys/frostNova"),
	frostTrap = require("./SkillKeys/frostTrap"),
	frozenOrb = require("./SkillKeys/frozenOrb"),
	glacialSpike = require("./SkillKeys/glacialSpike"),
	guardianAngel = require("./SkillKeys/guardianAngel"),
	hailstorm = require("./SkillKeys/hailstorm"),
	hammerOfHeaven = require("./SkillKeys/hammerOfHeaven"),
	heal = require("./SkillKeys/heal"),
	heartseeker = require("./SkillKeys/heartseeker"),
	heavyBolt = require("./SkillKeys/heavyBolt"),
	holyChains = require("./SkillKeys/holyChains"),
	holyNova = require("./SkillKeys/holyNova"),
	holyStrike = require("./SkillKeys/holyStrike"),
	huntersMark = require("./SkillKeys/huntersMark"),
	huntersSnare = require("./SkillKeys/huntersSnare"),
	iceBarrier = require("./SkillKeys/iceBarrier"),
	iceShard = require("./SkillKeys/iceShard"),
	immolate = require("./SkillKeys/immolate"),
	intercept = require("./SkillKeys/intercept"),
	judgement = require("./SkillKeys/judgement"),
	lastBastion = require("./SkillKeys/lastBastion"),
	lightRay = require("./SkillKeys/lightRay"),
	lightningBolt = require("./SkillKeys/lightningBolt"),
	lightningLance = require("./SkillKeys/lightningLance"),
	manaShield = require("./SkillKeys/manaShield"),
	meteor = require("./SkillKeys/meteor"),
	meteorStorm = require("./SkillKeys/meteorStorm"),
	mightyStrike = require("./SkillKeys/mightyStrike"),
	miracle = require("./SkillKeys/miracle"),
	netShot = require("./SkillKeys/netShot"),
	piercingArrow = require("./SkillKeys/piercingArrow"),
	pinningShot = require("./SkillKeys/pinningShot"),
	prayer = require("./SkillKeys/prayer"),
	purify = require("./SkillKeys/purify"),
	pyroblast = require("./SkillKeys/pyroblast"),
	radiance = require("./SkillKeys/radiance"),
	rebuke = require("./SkillKeys/rebuke"),
	rend = require("./SkillKeys/rend"),
	renew = require("./SkillKeys/renew"),
	resurrection = require("./SkillKeys/resurrection"),
	sanctuary = require("./SkillKeys/sanctuary"),
	sealCage = require("./SkillKeys/sealCage"),
	shatter = require("./SkillKeys/shatter"),
	shieldBash = require("./SkillKeys/shieldBash"),
	shieldOfFaith = require("./SkillKeys/shieldOfFaith"),
	shieldSweep = require("./SkillKeys/shieldSweep"),
	shieldWall = require("./SkillKeys/shieldWall"),
	snarefield = require("./SkillKeys/snarefield"),
	staticShock = require("./SkillKeys/staticShock"),
	stormArmor = require("./SkillKeys/stormArmor"),
	stormArrow = require("./SkillKeys/stormArrow"),
	sunder = require("./SkillKeys/sunder"),
	taunt = require("./SkillKeys/taunt"),
	tempest = require("./SkillKeys/tempest"),
	thunderStrike = require("./SkillKeys/thunderStrike"),
	titansWrath = require("./SkillKeys/titansWrath"),
	venomArrow = require("./SkillKeys/venomArrow"),
	venomSnare = require("./SkillKeys/venomSnare"),
	vindicate = require("./SkillKeys/vindicate"),
	volley = require("./SkillKeys/volley"),
	warBanner = require("./SkillKeys/warBanner"),
	warStomp = require("./SkillKeys/warStomp"),
	weaveRune = require("./SkillKeys/weaveRune"),
	wheelOfFortune = require("./SkillKeys/wheelOfFortune"),
	windstep = require("./SkillKeys/windstep"),
	wovenShields = require("./SkillKeys/wovenShields"),
}

SkillMotions.motions = motions

function SkillMotions.get(skillId: string): Motion?
	return motions[skillId]
end

-- Seconds from the cast until the blow lands (the server delays the damage by it; at most MAX_HIT).
function SkillMotions.hitDelay(skillId: string): number
	local m = motions[skillId]
	if not m then
		return 0
	end
	return math.clamp(m.hit or m.release or 0, 0, SkillMotions.MAX_HIT)
end

return SkillMotions
