--!strict
-- Procedural animation without animation assets (S17b):
--   * monsters: every "Gait_*" Motor6D of the look (S24: built on this client by MonsterViewController, joints
--     collected again whenever the full look appears) is posed each frame from Logic/Gait (walk cycle from the
--     replicated root velocity, idle breathing, attack windup and strike, hit flinch, death collapse). Real
--     models with `asset.rig = "animator"` play their clips instead (Logic/LookAnim). Only the nearest
--     Config.MonsterLook.maxAnimated monsters with a full look move; the rest hold still;
--   * characters (S22): basic attacks play a weapon-specific pose sequence (Logic/AttackPose: cut, two-handed
--     cut, thrust, smash, bow draw, crossbow, wand / staff push, punch) written to Motor6D.Transform in
--     PreSimulation, after the Animator, on top of the default animation (legs keep walking; the arms follow
--     the attack by its weight); a hit tilts the upper body back for a moment;
--   * skills (S28): every active skill plays its own motion (Data/SkillMotions through Logic/SkillPose) on the same
--     joints plus the whole body (RootJoint: turns, flips, visual jumps) and the legs; it wins over the basic attack,
--     stops on stun / death, freezes for a moment on a melee hit (hitstop) and may hold the character still while it
--     plays (`lock`, unless a breakpoint lets it move: castMove);
--   * mounts (S96): every model tagged "VaelthornMount" (Util/MountLook, welded under a rider) walks its Gait_* legs
--     in step with the rider's speed (stride x Data/Mounts.RIDER.stride), a real model with MountRig "animator"
--     plays its clips (Data/Mounts.assets anims) and "static" stands; the rider (character attribute Mount) sits
--     astride with the legs of Logic/RiderPose (the arms stay free for the basic attack);
--   AnimLab (S110): LabHold samples the attack and the skill of a preview model at a fixed time t and keeps them past
--     their end (a flinch at the same t), LabClear drops them; only models with the attribute VaelthornPreview;
--   S113 (DESIGN-16 §5): attacks within AttackMotions.COMBO_WINDOW play the next combo step (each client counts the
--     steps it sees; looks only), a step may hold its pose a moment at the hit (hitstop), a hit tilts the upper body away
--     from the attacker (AttackPose.flinch) and turns a generated monster's body away (MonsterState.hitDir, the base for
--     S117); real clips (AttackMotions clips / clipsByWeapon, SkillMotions clip) play through client/Anim/CharacterClips
--     instead of the poses when they loaded, fitted to the server's hit, and the poses stay the fallback.
--   S117 (DESIGN-16 §8): generated monsters attack in the style of their body plan (Data/MonsterMotions: by weapon for
--     humanoids, the Elite II special by its ability) and bosses with the pose of each attack (Data/BossMotions); a
--     telegraphed attack gathers over exactly the windup the telegraph fills over (Gait.charge, the blow peaks at its
--     end), a basic one peaks Gait.STRIKE_NOW_LEAD after its event; a hit or a hitstop never cuts the gather; Grimrok's
--     leap flies the last Config.MonsterLook.leapArc s to the area before the server's teleport; a new boss phase roars,
--     a summoned helper (attribute Summoned) climbs out of the ground, Vaelgrath's wings beat wide while Flying; deaths
--     by plan over Config.MonsterLook.deathSeconds; a hit pushes the body away from the attacker (Gait.hitLean, bosses
--     less). Real models keep their clips (S116 adds attack / roar clips); the new poses are the generator's.
--   S123: emotes (Data/Emotes) play through the skill motion path with a lower priority (Emote, EndEmote, StopEmote).
--     2026-11-01: an emote with a clip (Logic/EmoteClip: Roblox's R15 wave, point, cheer) plays its track on the
--     Animator instead (CharacterClips.gesture, loaded ahead by WarmEmotes); the joints are left to it while it plays,
--     and it ends when the character moves. Not loaded yet, failed, R6 or walking: the motion as before.
--   S159a: a boss pattern's gesture (MonsterAttack opts: its own style, a held blow for a channel, the follow-through,
--     a body turn with a breath or a spiral) and the roars (a style per phase, an intro roar at the first aggro) pose a
--     model with bone clips procedurally too: the attack clip is held back and client/Anim/BoneOverlay turns its arm
--     and head bones while the Gait_Body motor moves the whole body; a regular ranged draw picks its own style and the
--     "cast" clip for a spell.
--   Template animation (2026-10-26): the humanoid bosses on the biped template (Data/BossStyles): their keyed actions
--     strike at the server's blow (a channel's past the telegraph's clamp), hold a pattern's channel and turn with it,
--     fly a leap on the boss's arc; a phase, the enrage and the first aggro roar once the running blow ends, a broken
--     channel staggers at once, the enraged and shielded stances follow the attributes; the dead boss's look clone
--     (MonsterViewController.OnBossClone) plays the rest of its long death.
--   Owner 2026-12-10: a character holding the fishing rod (attributes RodOut / FishPhase, FishingService) poses its arms
--     and waist from Logic/FishPose (hold, cast, wait, bite, reel) like a skill motion, while no attack or skill plays;
--     a new phase blends in from the last pose, putting the rod away fades out.
-- Everything runs locally on every client, so other players see the same motion.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local STUDIO = RunService:IsStudio()
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArmFrames = require(ReplicatedStorage.Shared.Util.ArmFrames)
local Anatomy = require(ReplicatedStorage.Shared.Logic.Anatomy)
local AnatomyPlans = require(ReplicatedStorage.Shared.Logic.Anatomy.Plans)
local AttackMotions = require(ReplicatedStorage.Shared.Data.AttackMotions)
local AttackBody = require(ReplicatedStorage.Shared.Logic.AttackBody)
local AttackPose = require(ReplicatedStorage.Shared.Logic.AttackPose)
local BossMotions = require(ReplicatedStorage.Shared.Data.BossMotions)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local BipedRig = require(script.Parent.Parent.Anim.BipedRig)
local BipedStyles = require(ReplicatedStorage.Shared.Data.BipedStyles)
local QuadRig = require(script.Parent.Parent.Anim.QuadRig)
local QuadStyles = require(ReplicatedStorage.Shared.Data.QuadStyles)
local HandFit = require(ReplicatedStorage.Shared.Logic.HandFit)
local RigidRig = require(script.Parent.Parent.Anim.RigidRig)
local RigidStyles = require(ReplicatedStorage.Shared.Data.RigidStyles)
local FlyerRig = require(script.Parent.Parent.Anim.FlyerRig)
local FlyerStyles = require(ReplicatedStorage.Shared.Data.FlyerStyles)
local BoneClips = require(script.Parent.Parent.Anim.BoneClips)
local BoneGait = require(script.Parent.Parent.Anim.BoneGait)
local BoneOverlay = require(script.Parent.Parent.Anim.BoneOverlay)
local CharacterClips = require(script.Parent.Parent.Anim.CharacterClips)
local JointPose = require(script.Parent.Parent.Anim.JointPose)
local CharacterLife = require(ReplicatedStorage.Shared.Logic.CharacterLife)
local ClipFit = require(ReplicatedStorage.Shared.Logic.ClipFit)
local Clock = require(script.Parent.Parent.Vfx.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local EmoteClip = require(ReplicatedStorage.Shared.Logic.EmoteClip)
local Emotes = require(ReplicatedStorage.Shared.Data.Emotes)
local Gait = require(ReplicatedStorage.Shared.Logic.Gait)
local FilmShots = require(ReplicatedStorage.Shared.Data.FilmShots)
local Locomotion = require(ReplicatedStorage.Shared.Data.Locomotion)
local SkillMotions = require(ReplicatedStorage.Shared.Data.SkillMotions)
local SkillPose = require(ReplicatedStorage.Shared.Logic.SkillPose)
local Fish = require(ReplicatedStorage.Shared.Data.Fish)
local FishPose = require(ReplicatedStorage.Shared.Logic.FishPose)
local LookAnim = require(ReplicatedStorage.Shared.Logic.LookAnim)
local MonsterLooks = require(ReplicatedStorage.Shared.Data.MonsterLooks)
local MonsterMotions = require(ReplicatedStorage.Shared.Data.MonsterMotions)
local MountData = require(ReplicatedStorage.Shared.Data.Mounts)
local TwoHands = require(ReplicatedStorage.Shared.Logic.TwoHands)
local Skills = require(ReplicatedStorage.Shared.Data.Skills)
local WeaponLooks = require(ReplicatedStorage.Shared.Data.WeaponLooks)
local MotionFx = require(script.Parent.Parent.Vfx.MotionFx)
local Telegraph = require(ReplicatedStorage.Shared.Logic.Telegraph)
local Library = require(script.Parent.Parent.Vfx.Library)
local State = require(script.Parent.Parent.UI.State)
local HitFeel = require(ReplicatedStorage.Shared.Logic.HitFeel)
local RiderPose = require(ReplicatedStorage.Shared.Logic.RiderPose)
local UserInputService = game:GetService("UserInputService")

local AnimationController = {
	Name = "AnimationController",
	Deps = { "MonsterViewController" },
}

local MonsterView: any = nil
local HIT_SECONDS = Gait.HIT_SECONDS -- S110: shared with MobViz and AnimLab
local SPAWN_SECONDS = 1.2 -- window in which a real model plays its "spawn" clip (not Gait.SPAWN_SECONDS)
local PICK_EVERY = 0.25 -- seconds between choosing which monsters animate
local DEATH_SECONDS = Gait.DEATH_SECONDS
local LOOK = Config.MonsterLook
-- walka-B: the device's frame time, smoothed in step (Hitstop's floor of Data/HitFx.minFrames frames)
local frameSeconds = 1 / 60
-- S117: looks only.
local SAME_ATTACK = 0.1 -- seconds: more telegraphs of one attack (count, target "all") pose it once
local CHARGE_HIT = 0.3 -- a hit during a gather leans the body this much (it never restarts the gather)
local ROAR_YIELD = 0.15 -- seconds a roar takes to give way to an attack
local TELEPORT_JUMP = 4 -- studs the root jumps in one frame when the server teleports a leaping boss
-- template animation: a boss's roar waits this long at most for its running blow to end
local ROAR_WAIT = 3
-- template animation: the longest windup a boss's keyed action strikes after (the telegraph's fill stops at
-- Telegraph.WINDUP_MAX; Hrimvald's endless winter lands at 6 s)
local BOSS_WINDUP_MAX = 8
local LEAP_WAIT = 0.3 -- seconds after the windup a leap waits for the teleport, then its arc returns
local LEAP_BACK = 0.2 -- seconds the arc takes to return
local LAND_WIDE = 0.5 -- seconds the wings stay wide after a flight
local LAND_FADE = 0.2 -- then they settle over this
local DUST_TINT = Color3.fromHex("#6A5A48") -- the cracks a summon leaves

type JointState = { motor: Motor6D, joint: Gait.Joint, scale: number, body: boolean }

type Clips = {
	animator: Animator?,
	tracks: { [string]: AnimationTrack },
	mixer: BoneClips.Mixer?, -- W26: rig "bones" (the tracks are BoneClips tracks)
	attackAt: number?, -- W26: the attack start the bone clip attack was started for
	playing: AnimationTrack?,
	slot: string?,
	walkSpeed: number?,
	paused: boolean,
}

type MonsterState = {
	model: Model,
	root: BasePart,
	joints: { JointState },
	clips: Clips?,
	boneGait: BoneGait.Rig?, -- W26: bones of an imported model without clips
	overlay: BoneOverlay.Rig?, -- S159a: the procedural layer over bone clips
	overlayOn: boolean, -- S159a: the layer (or the body motor) was posed last frame
	spawnedAt: number,
	attackSlot: string,
	scale: number,
	seed: number,
	cycle: number,
	move: number,
	attackStart: number,
	attackWindup: number,
	hitAt: number,
	flinchAt: number, -- S117: the last flinch from a blow (MonsterHit's hitEvery gate; Hitstop leaves it)
	-- 2026-12-23: the body stands in its pose until then (Hitstop); bosses never, a telegraphed gather never
	holdUntil: number,
	hitDir: Vector3?, -- S113: flat unit direction of the last blow (from the attacker to the monster; S117 reads it)
	hitPower: number, -- walka-B: the lean of the last blow (Data/HitFx tier `lean`: 1, a critical 1.5, the kill 1.6)
	deadAt: number?,
	-- S117
	plan: string?,
	weapon: string?,
	bossId: string?,
	hover: number, -- studs at scale 1 the plan floats
	deathStyle: string?,
	deathSide: number,
	style: string?, -- the running attack's style
	charged: boolean, -- the running attack is telegraphed (Gait.charge)
	attackId: string?,
	leap: { offset: Vector3, height: number }?, -- Grimrok: the arc to the area (root frame)
	lastRoot: Vector3?,
	riseStart: number?,
	roarStart: number?,
	roarSeconds: number,
	roarStyle: string?, -- S159a: the running roar's style (by phase)
	introDone: boolean, -- S159a: the intro roar at the first aggro played
	hold: number, -- S159a: seconds the running attack holds its blow (a channel)
	turnFrom: number?, -- S159a: the body turn of the running gesture (Gait.turnOf)
	turnTo: number?,
	procedural: boolean, -- S159a: the running attack is a gesture posed procedurally (no attack clip)
	flying: boolean,
	landedAt: number?,
	phase: number,
	connection: RBXScriptConnection?,
	-- template animation (2026-10-25): an imported biped or quadruped animated by Logic/BipedMotion or Logic/QuadMotion
	-- (Data/MonsterAssets `motion`; client/Anim/BipedRig, QuadRig)
	biped: any,
	bipedAction: any, -- the running keyed action ({ name, start, hit, reach?, mirror?, hold?, turn?, arc?, ability? })
	bipedCount: number, -- regular blows so far (the style's blows take turns)
	bipedDead: boolean,
	bipedRoar: { name: string, untilAt: number }?, -- a boss's roar waiting for its running blow to end
	ghosted: boolean, -- a dead boss's look clone plays its death (the original's bones are left alone)
	combatUntil: number, -- the stance stays this long after the last blow given or taken
	lastYaw: number?,
	yawRate: number,
	renderSpeed: number?, -- (a quadruped with pinned feet) it is posed as this frame renders, at this speed
	renderSpent: number, -- ...and over these seconds
	beatWait: number?, -- 2026-12-24 (lagi): s since its last pose while it moves on a slower beat (beatOf)
	restUntil: number?, -- (os.clock) not posed: when it is looked after again
	quadShown: string?, -- (Studio) the gait and action last put on a quadruped's look
	quadYaw: number?, -- (Studio) the root's heading its pose was last put on the look for
}

local monsters: { [Model]: MonsterState } = {}
local animated: { [Model]: boolean } = {}
local animations: { [string]: Animation } = {} -- one Animation object per id
local pickClock = 0
local motion: Gait.Motion = { cycle = 0, move = 0, time = 0, raise = 0, strike = 0, hit = 0, dead = 0 }
-- The S117 fields of the shared motion, cleared for every monster and mount (Gait reads nil / 0 as "off").
local function clearExtra(m: Gait.Motion)
	m.style = nil
	m.tremble = 0
	m.hop = 0
	m.spin = 0
	m.follow = 0
	m.turn = 0
	m.roar = 0
	m.roarStyle = nil
	m.rise = nil
	m.deathStyle = nil
	m.deathSide = nil
	m.hover = nil
	m.hitX = 0
	m.hitZ = 0
	m.plan = nil
	m.flying = 0
end

-- Monsters --------------------------------------------------------------------------------------------------

local function collectJoints(model: Model): { JointState }
	local joints: { JointState } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("Motor6D") and string.sub(item.Name, 1, 5) == "Gait_" then
			local role = item:GetAttribute("Role")
			if type(role) ~= "string" then
				continue
			end
			table.insert(joints, {
				motor = item,
				joint = {
					role = role :: any,
					side = tonumber(item:GetAttribute("Side")) or 0,
					phase = tonumber(item:GetAttribute("Phase")) or 0,
					amp = tonumber(item:GetAttribute("Amp")) or 1,
					front = tonumber(item:GetAttribute("Front")) or 0,
				},
				scale = tonumber(item:GetAttribute("Scale")) or 1,
				body = role == "body",
			})
		end
	end
	return joints
end

-- Tracks of `anims` (slot -> animation id) on `animator` (S96: monsters and mounts).
local function clipsFrom(animator: Animator, anims: { [string]: string }, walkSpeed: number?): Clips
	local tracks: { [string]: AnimationTrack } = {}
	for slot, id in anims do
		local animation = animations[id]
		if not animation then
			local created = Instance.new("Animation")
			created.AnimationId = id
			animations[id] = created
			animation = created
		end
		local ok, loaded = pcall(function()
			return animator:LoadAnimation(animation :: Animation)
		end)
		if ok and loaded then
			tracks[slot] = loaded
		end
	end
	return {
		animator = animator,
		tracks = tracks,
		playing = nil,
		slot = nil,
		walkSpeed = walkSpeed,
		paused = false,
	}
end

-- Clips of a real model (asset.rig = "animator"), loaded once per look.
local function loadClips(model: Model): Clips?
	local lookId = model:GetAttribute("Look")
	local look = if type(lookId) == "string" then MonsterLooks.get(lookId) else nil
	local asset = look and look.asset
	if asset and asset.rig == "bones" then
		-- W26: imported clips played on the bones (client/Anim/BoneClips)
		local holder = model:FindFirstChild("Look")
		local mixer = if holder and holder:IsA("Model") then BoneClips.new(holder, asset.model) else nil
		if not mixer then
			return nil
		end
		return {
			animator = nil,
			tracks = mixer.tracks :: any,
			mixer = mixer,
			playing = nil,
			slot = nil,
			walkSpeed = asset.walkSpeed,
			paused = false,
		}
	end
	if not asset or asset.rig ~= "animator" or not asset.anims then
		return nil
	end
	local holder = model:FindFirstChild("Look")
	local animator = holder and holder:FindFirstChildWhichIsA("Animator", true)
	if not animator then
		return nil
	end
	return clipsFrom(animator :: Animator, asset.anims :: { [string]: string }, asset.walkSpeed)
end

-- (Re)collects the joints of a monster's look; called when the model arrives and when its look changes.
local function refresh(model: Model)
	local s = monsters[model]
	if not s then
		return
	end
	s.joints = collectJoints(model)
	local holder = model:FindFirstChild("Look")
	-- template animation: an imported biped with a style plays Logic/BipedMotion instead of its clips
	local lookId = model:GetAttribute("Look")
	local look = if type(lookId) == "string" then MonsterLooks.get(lookId) else nil
	-- (a kind's new model takes its own style by its bones: Data/MonsterAssets `remodel`)
	local motionStyle = look
		and look.asset
		and MonsterLooks.motionOf(look.asset, function(bone: string): boolean
			return holder ~= nil and holder:FindFirstChild(bone, true) ~= nil
		end)
	s.biped = nil
	if motionStyle and holder and holder:IsA("Model") and look and look.asset then
		if BipedStyles.get(motionStyle) then
			s.biped = BipedRig.new(holder, motionStyle, s.seed, look.asset.grip, look.asset.model)
		elseif QuadStyles.get(motionStyle) then
			s.biped = QuadRig.new(holder, motionStyle, s.seed, look.asset.model)
		elseif RigidStyles.get(motionStyle) then
			-- (a kind on both: the flyer template with its new export's wing bones, else the rigid recipe)
			s.biped = (FlyerStyles.get(motionStyle) and FlyerRig.new(holder, motionStyle, s.seed, look.asset.model))
				or RigidRig.new(holder, motionStyle, s.seed, look.asset.model, model)
		elseif FlyerStyles.get(motionStyle) then
			s.biped = FlyerRig.new(holder, motionStyle, s.seed, look.asset.model)
		end
	end
	-- the effects its actions release (Vfx/MotionFx: the breath from the jaw, the nova, the dust of a slam)
	if s.biped and motionStyle and holder and holder:IsA("Model") and look and look.asset then
		local kindId = model:GetAttribute("MonsterId")
		MotionFx.attach(
			model,
			holder,
			s.biped,
			motionStyle,
			look.asset.model,
			if type(kindId) == "string" then kindId elseif type(lookId) == "string" then lookId else nil
		)
	else
		MotionFx.detach(model)
	end
	if s.biped then
		s.clips = nil
		s.overlay = nil
		s.overlayOn = false
		s.boneGait = nil
		for _, j in s.joints do
			if j.joint.role == "body" then
				s.scale = j.scale
			end
		end
		return
	end
	s.clips = loadClips(model)
	local mixer = s.clips and s.clips.mixer
	s.overlay = if mixer and holder and holder:IsA("Model") then BoneOverlay.new(holder, mixer) else nil
	s.overlayOn = false
	s.boneGait = if s.clips == nil
			and holder
			and holder:IsA("Model")
			and holder:FindFirstChild("Gait_Body", true)
		then BoneGait.new(holder)
		else nil
	for _, j in s.joints do
		if j.joint.role == "body" then
			s.scale = j.scale
		end
	end
end

-- S117: the boss id of a monster model (a world boss: MonsterId; an AnimLab look: PreviewMonsterId), else nil.
local function bossIdOf(model: Model): string?
	local id = model:GetAttribute("MonsterId") or model:GetAttribute("PreviewMonsterId")
	return if type(id) == "string" and Bosses.get(id) then id else nil
end

-- S117: listeners of a phase roar (CombatFxController: the camera shake and the aura's flash).
-- S159a: `intro` = the roar at the first aggro (no new phase).
local roarListeners: { (model: Model, bossId: string?, intro: boolean?) -> () } = {}

function AnimationController.OnRoar(fn: (model: Model, bossId: string?, intro: boolean?) -> ())
	table.insert(roarListeners, fn)
end

-- S117: a phase roar starts (a new phase of a boss; AnimLab `boss <id> roar` calls it directly). S159a: the style of
-- the phase (BossMotions.roarStyle), `intro` = the first aggro.
local function startRoar(s: MonsterState, intro: boolean?)
	local def = if s.bossId then BossMotions.get(s.bossId) else nil
	s.roarStart = Clock.now()
	s.roarSeconds = if def then def.roar.seconds else LOOK.roarSeconds
	s.roarStyle = if s.bossId then BossMotions.roarStyle(s.bossId, if intro then nil else s.phase) else nil
	for _, fn in roarListeners do
		task.spawn(fn, s.model, s.bossId, intro)
	end
end

-- S117: the first Config.MonsterLook.summonFxMax helpers of a wave rise with dust and cracks, the rest only move.
local SUMMON_WAVE = 1 -- seconds: summons arriving within this belong to one wave
local wave = { at = -math.huge, count = 0 }

local function riseFx(s: MonsterState)
	local now = Clock.now()
	if now - wave.at > SUMMON_WAVE then
		wave.at, wave.count = now, 0
	end
	wave.count += 1
	if wave.count > LOOK.summonFxMax then
		return
	end
	local low = State.Get({ "account", "settings", "quality" }) == "low"
	local at = s.root.Position
	Library.dust(at, 1.3 * s.scale, low)
	if not low then
		Library.groundDecal(at, 2.4 * s.scale, "cracks", Library.crackTint(DUST_TINT), LOOK.summonRise + 1.2)
	end
end

-- 2026-12-23: whether the monster is a boss (its blows always come on time: it never stands still).
local function isBoss(s: MonsterState): boolean
	return s.bossId ~= nil or (s.biped ~= nil and s.biped.motion.style.boss ~= nil)
end

-- A model whose clips play on Roblox's Animator: its pose is not ours to hold.
local function trackClips(s: MonsterState): boolean
	return s.clips ~= nil and s.clips.mixer == nil
end

-- Lets a held body go now (a new attack, its death): the flinch that waited for the end starts here.
local function endHold(s: MonsterState, now: number)
	if now < s.holdUntil then
		s.holdUntil = now
		s.hitAt = math.min(s.hitAt, now)
	end
end

-- Whether the body stands in its pose at `now` (Hitstop): neither the clocks nor the pose move.
local function held(s: MonsterState, now: number): boolean
	if now >= s.holdUntil then
		return false
	end
	if s.deadAt then
		endHold(s, now)
		return false
	end
	s.lastYaw = nil -- (a turn meanwhile is no sudden twist after it)
	return true
end

-- template animation: the biped's keyed action still runs at `now`.
local function bipedBusy(s: MonsterState, rig: any, now: number): boolean
	local run = s.bipedAction
	local action = run and rig.motion.style.actions[run.name]
	return run ~= nil and action ~= nil and now - run.start < rig.mod.length(action, run.hit, run.hold)
end

-- template animation: a boss on the biped template roars `name` once its running blow ends (bipedStep).
local function bossRoar(s: MonsterState, name: string?)
	local rig = s.biped
	if rig and name and not s.bipedDead and rig.motion.style.boss then
		s.bipedRoar = { name = name, untilAt = Clock.now() + ROAR_WAIT }
	end
end

local function onAttribute(s: MonsterState, name: string)
	local model = s.model
	if name == "Phase" then
		local phase = tonumber(model:GetAttribute("Phase")) or 1
		local roars = phase > s.phase and model:GetAttribute("Dead") ~= true
		s.phase = phase
		if roars then
			startRoar(s)
			-- template animation: the boss roars into its phase (the last one in rage)
			local boss = s.biped and s.biped.motion.style.boss
			if boss then
				bossRoar(s, if phase >= 3 then boss.rageRoar else boss.roar)
			end
		end
	elseif name == "Enraged" then
		local boss = s.biped and s.biped.motion.style.boss
		if boss and model:GetAttribute("Enraged") == true and model:GetAttribute("Dead") ~= true then
			bossRoar(s, boss.rageRoar)
		end
	elseif name == "Staggered" then
		-- template animation: a broken channel staggers the boss at once
		local rig = s.biped
		local boss = rig and rig.motion.style.boss
		if boss and model:GetAttribute("Staggered") == true and not s.bipedDead then
			local action = rig.motion.style.actions[boss.stagger]
			s.bipedRoar = nil
			s.bipedAction = { name = boss.stagger, start = Clock.now(), hit = if action then action.strike else 0.2 }
		end
	elseif name == "AggroUserId" then
		-- template animation: a biped shouts at its new target unless it is busy; a boss roars at its first fighter
		local rig = s.biped
		local boss = rig and rig.motion.style.boss
		if boss then
			if not s.introDone and model:GetAttribute("AggroUserId") ~= nil and model:GetAttribute("Dead") ~= true then
				bossRoar(s, boss.roar)
			end
		elseif rig and model:GetAttribute("AggroUserId") ~= nil and not s.bipedDead and rig.motion.style.aggro then
			local now = Clock.now()
			if not bipedBusy(s, rig, now) then
				-- (a shout on mocap peaks at its own time: BipedMotion.ownHit)
				local name = rig.motion.style.aggro :: string
				local action = rig.motion.style.actions[name]
				local own = action and rig.mod.ownHit and rig.mod.ownHit(action)
				s.bipedAction = { name = name, start = now, hit = own or 0.45 }
			end
		end
		-- S159a: a boss roars when it first turns on a fighter (BossMotions roar.intro)
		if not s.introDone and model:GetAttribute("AggroUserId") ~= nil and model:GetAttribute("Dead") ~= true then
			s.introDone = true
			local def = if s.bossId then BossMotions.get(s.bossId) else nil
			if def and def.roar.intro and s.roarStart == nil then
				startRoar(s, true)
			end
		end
	elseif name == "Flying" then
		local flying = model:GetAttribute("Flying") == true
		if s.flying and not flying then
			s.landedAt = Clock.now()
		end
		s.flying = flying
	end
end

local function track(model: Instance)
	if not model:IsA("Model") or monsters[model] then
		return
	end
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return
	end
	local scale = model:GetAttribute("LookScale")
	local lookId = model:GetAttribute("Look")
	local region = model:GetAttribute("LookRegion")
	local look = if type(lookId) == "string"
		then MonsterLooks.get(lookId, if type(region) == "number" then region else nil)
		else nil
	local plan = if look then look.plan else nil
	local seed = math.random() * 100
	local s: MonsterState = {
		model = model,
		root = root,
		joints = {},
		clips = nil,
		boneGait = nil,
		spawnedAt = Clock.now(),
		attackSlot = "attack1",
		scale = if type(scale) == "number" then scale else 1,
		seed = seed,
		cycle = 0,
		move = 0,
		attackStart = -math.huge,
		attackWindup = Gait.DEFAULT_WINDUP,
		hitAt = -math.huge,
		flinchAt = -math.huge,
		holdUntil = -math.huge,
		hitDir = nil,
		hitPower = 1,
		deadAt = nil,
		plan = plan,
		weapon = if look then look.weapon else nil,
		bossId = bossIdOf(model),
		hover = if plan and AnatomyPlans.hovers(plan) then Anatomy.HOVER else 0,
		deathStyle = nil,
		deathSide = if seed % 2 < 1 then -1 else 1,
		style = nil,
		charged = false,
		attackId = nil,
		leap = nil,
		lastRoot = nil,
		-- a summoned helper of a boss climbs out of the ground once, when it arrives (DECYZJE S117)
		riseStart = if model:GetAttribute("Summoned") == true and model:GetAttribute("Dead") ~= true
			then Clock.now()
			else nil,
		roarStart = nil,
		roarSeconds = LOOK.roarSeconds,
		roarStyle = nil,
		introDone = false,
		hold = 0,
		turnFrom = nil,
		turnTo = nil,
		procedural = false,
		overlay = nil,
		overlayOn = false,
		flying = model:GetAttribute("Flying") == true,
		landedAt = nil,
		phase = tonumber(model:GetAttribute("Phase")) or 1,
		connection = nil,
		biped = nil,
		bipedAction = nil,
		bipedCount = 0,
		bipedDead = false,
		bipedRoar = nil,
		ghosted = false,
		combatUntil = -math.huge,
		lastYaw = nil,
		yawRate = 0,
		renderSpeed = nil,
		renderSpent = 0,
		quadShown = nil,
		quadYaw = nil,
	}
	local bossDef = if s.bossId then BossMotions.get(s.bossId) else nil
	s.deathStyle = if bossDef then bossDef.death.style elseif plan then MonsterMotions.deathFor(plan) else nil
	s.connection = model.AttributeChanged:Connect(function(name: string)
		onAttribute(s, name)
	end)
	s.introDone = model:GetAttribute("AggroUserId") ~= nil
	monsters[model] = s
	refresh(model)
	if s.riseStart then
		riseFx(s)
	end
	-- template animation: a biped that just came into the world (summoned, or spawned within the last second by the
	-- server's SpawnedAt) rises into its guard
	local rig = s.biped
	local spawnedAt = model:GetAttribute("SpawnedAt")
	local fresh = type(spawnedAt) == "number" and Workspace:GetServerTimeNow() - spawnedAt < 1
	if rig and rig.motion.style.spawn and (s.riseStart or fresh) and model:GetAttribute("Dead") ~= true then
		-- (a rigid kind's summoned helper climbs out with its own `summon`)
		local appear = if s.riseStart and rig.motion.style.summon
			then rig.motion.style.summon
			else rig.motion.style.spawn
		local action = rig.motion.style.actions[appear :: string]
		local own = action and rig.mod.ownHit and rig.mod.ownHit(action)
		s.bipedAction = { name = appear :: string, start = Clock.now(), hit = own or 0.5 }
	end
end

local function untrack(model: Model)
	local s = monsters[model]
	if s and s.connection then
		s.connection:Disconnect()
	end
	monsters[model] = nil
	animated[model] = nil
	MotionFx.detach(model)
end

-- The nearest monsters with a full look shown animate (Config.MonsterLook.maxAnimated).
local function pickAnimated()
	local list: { MonsterState } = {}
	for model, s in monsters do
		if MonsterView.IsFull(model) and (#s.joints > 0 or s.clips ~= nil or s.biped ~= nil) then
			table.insert(list, s)
		end
	end
	table.sort(list, function(a, b)
		return MonsterView.Distance(a.model) < MonsterView.Distance(b.model)
	end)
	local limits = Config.MonsterLook.maxAnimated
	local limit = if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
		then limits.touch
		else limits.desktop
	table.clear(animated)
	for i = 1, math.min(limit, #list) do
		animated[list[i].model] = true
	end
	for _, s in list do
		local clips = s.clips
		if clips then
			local on = animated[s.model] == true
			if clips.paused == on and clips.playing then
				clips.playing:AdjustSpeed(if on then 1 else 0)
			end
			clips.paused = not on
		end
	end
end

local BONE_ATTACKS: { [string]: boolean } = { attack1 = true, attack2 = true, cast = true }

local function stepClips(s: MonsterState, clips: Clips, now: number, speed: number)
	local raise, strike = Gait.attack(now - s.attackStart, s.attackWindup)
	local available: { [string]: boolean } = {}
	for slot in clips.tracks do
		available[slot] = true
	end
	-- S159a: a procedural gesture holds the attack clip back (BoneOverlay poses it over idle / walk)
	local attacking = (raise > 0 or strike > 0) and not s.procedural
	local attackSlot = s.attackSlot
	local restart = false
	local mixer = clips.mixer
	if mixer then
		-- W26: a bone clip attack plays to its end (a blow is not cut by the recovery) and a hit does not cut it; a
		-- new attack restarts it, its blow fitted to the server's hit (BoneClips.Track.lead)
		if attacking and clips.attackAt ~= s.attackStart then
			clips.attackAt = s.attackStart
			restart = true
		elseif not attacking and clips.slot and BONE_ATTACKS[clips.slot] and clips.playing then
			if BoneClips.running(clips.playing :: any) and s.deadAt == nil then
				attacking = true
				attackSlot = clips.slot :: string
			end
		end
	end
	local pick = LookAnim.pick({
		dead = s.deadAt ~= nil,
		hit = now - s.hitAt < HIT_SECONDS and not (mixer ~= nil and attacking),
		attack = if attacking then attackSlot :: any else nil,
		speed = speed,
		spawning = now - s.spawnedAt < SPAWN_SECONDS,
		walkSpeed = clips.walkSpeed,
	}, available)
	if not pick then
		return
	end
	local clip = clips.tracks[pick.slot]
	if clips.slot ~= pick.slot or not clips.playing or (restart and BONE_ATTACKS[pick.slot]) then
		if clips.playing and clips.playing ~= clip then
			clips.playing:Stop(pick.fade)
		end
		clip.Looped = pick.looped
		if mixer and BONE_ATTACKS[pick.slot] then
			(clip :: any).lead = s.attackStart + s.attackWindup - now
		end
		clip:Play(pick.fade)
		clips.playing = clip
		clips.slot = pick.slot
	end
	clip:AdjustSpeed(pick.speed)
end

-- S117: the push of the last blow in the root's frame (Gait.hitLean): unit, bosses Config.MonsterLook.bossHitScale;
-- 0, 0 without a direction. A gather's CHARGE_HIT scales motion.hit only (Gait.hitLean multiplies the two).
local function hitPush(s: MonsterState): (number, number)
	local dir = s.hitDir
	if not dir then
		return 0, 0
	end
	local into = s.root.CFrame:VectorToObjectSpace(dir)
	local k = (if s.bossId then LOOK.bossHitScale else 1) * s.hitPower
	return into.X * k, into.Z * k
end

-- S117: Grimrok's leap: the body flies the last leapArc s of the windup along an arc to the area (root frame), stays
-- there until the server's teleport moves the root (then the arc ends at once), else returns after LEAP_WAIT.
local function leapOffset(s: MonsterState, now: number): Vector3?
	local leap = s.leap
	if not leap then
		return nil
	end
	local t = now - s.attackStart
	local w = s.attackWindup
	local fly = math.min(LOOK.leapArc, w)
	if t < w - fly then
		return nil
	end
	local target = leap.offset
	if t <= w then
		local x, y, z = Gait.leapArc((t - (w - fly)) / fly, { 0, 0, 0 }, { target.X, target.Y, target.Z }, leap.height)
		return Vector3.new(x, y, z)
	end
	local back = (t - w - LEAP_WAIT) / LEAP_BACK
	if back >= 1 then
		s.leap = nil
		return nil
	end
	return target * (1 - math.clamp(back, 0, 1))
end

-- S117: the roar envelope now (an attack started after the roar makes it give way within ROAR_YIELD s).
local function roarOf(s: MonsterState, now: number): number
	local start = s.roarStart
	if not start then
		return 0
	end
	local value = Gait.roarEnvelope(now - start, s.roarSeconds)
	if value <= 0 and now - start >= s.roarSeconds then
		s.roarStart = nil
		return 0
	end
	if s.attackStart > start then
		value *= math.max(0, 1 - (now - s.attackStart) / ROAR_YIELD)
	end
	return value
end

-- S117: how much a dragon is in the air: 1 while Flying and LAND_WIDE s after it, then down over LAND_FADE s.
local function flyingOf(s: MonsterState, now: number): number
	if s.flying then
		return 1
	end
	local landed = s.landedAt
	if not landed then
		return 0
	end
	local t = now - landed - LAND_WIDE
	if t >= LAND_FADE then
		s.landedAt = nil
		return 0
	end
	return if t <= 0 then 1 else 1 - t / LAND_FADE
end

-- S159a: the running attack's held blow and body turn (shared, filled per monster).
local extra: Gait.AttackExtra = { hold = 0, turnFrom = nil, turnTo = nil }

-- The generated monster's Motion this frame (the shared `motion` table).
local function monsterMotion(s: MonsterState, now: number): Gait.Motion
	extra.hold = s.hold
	extra.turnFrom = s.turnFrom
	extra.turnTo = s.turnTo
	clearExtra(motion)
	local elapsed = now - s.attackStart
	Gait.attackMotion(motion, elapsed, s.attackWindup, s.charged, extra)
	if Gait.acting(motion) then
		motion.style = s.style
	end
	motion.cycle = s.cycle
	motion.move = s.move
	motion.time = now + s.seed
	motion.hit = math.max(0, 1 - (now - s.hitAt) / HIT_SECONDS)
	motion.dead = if s.deadAt then math.clamp((now - s.deadAt) / DEATH_SECONDS, 0, 1) else 0
	motion.plan = s.plan
	local gathering = s.charged and elapsed >= 0 and elapsed < s.attackWindup + s.hold
	if gathering then
		-- D3: a hit during the gather only leans the body a little; the gather goes on
		motion.hit *= CHARGE_HIT
	end
	motion.hitX, motion.hitZ = hitPush(s)
	if s.deadAt then
		motion.deathStyle = s.deathStyle
		motion.deathSide = s.deathSide
		motion.hover = s.hover
	end
	motion.roar = roarOf(s, now)
	if s.bossId then
		local def = BossMotions.get(s.bossId)
		motion.roarStyle = s.roarStyle or (if def then def.roar.style else nil)
	end
	local riseStart = s.riseStart
	if riseStart then
		local t = now - riseStart
		if t >= LOOK.summonRise then
			s.riseStart = nil
		else
			motion.rise = Gait.riseOf(t, LOOK.summonRise)
		end
	end
	motion.flying = flyingOf(s, now)
	return motion
end

-- S159a: the procedural layer of a model with bone clips: a gesture (not the clip attacks) and a roar turn its arm
-- and head bones (BoneOverlay) and move the whole body on its Gait_Body motor; nothing running = back to the clips.
local function overlayStep(s: MonsterState, mixer: BoneClips.Mixer, now: number)
	local m = monsterMotion(s, now)
	if not s.procedural then
		m.style = nil
		m.turn = 0
	end
	local active = m.style ~= nil or (m.roar or 0) > 0 or (m.turn or 0) ~= 0
	if active then
		s.overlayOn = true
		if s.overlay then
			BoneOverlay.apply(s.overlay, mixer, m)
		end
		for _, j in s.joints do
			if j.body then
				local p = Gait.overlay(j.joint, m)
				local k = j.scale
				j.motor.Transform = CFrame.new(p.x * k, p.y * k, p.z * k) * CFrame.Angles(p.rx, p.ry, p.rz)
			end
		end
	elseif s.overlayOn then
		s.overlayOn = false
		BoneOverlay.clear(mixer)
		for _, j in s.joints do
			if j.body then
				j.motor.Transform = CFrame.identity
			end
		end
	end
end

-- Template animation: the target a biped looks at (its aggro player's character), root-space direction or nil.
local function bipedLook(s: MonsterState): { number }?
	local id = s.model:GetAttribute("AggroUserId")
	if type(id) ~= "number" then
		return nil
	end
	local who = Players:GetPlayerByUserId(id)
	local character = who and who.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end
	local head = s.root.Position + Vector3.new(0, s.scale * 3, 0)
	local dir = s.root.CFrame:VectorToObjectSpace(root.Position - head)
	return { dir.X, dir.Y, dir.Z }
end

-- One frame of a biped (client/Anim/BipedRig, Logic/BipedMotion).
local function bipedStep(s: MonsterState, rig: any, now: number, frame: number, speed: number)
	local look = s.root.CFrame.LookVector
	local yaw = math.atan2(-look.X, -look.Z)
	if s.lastYaw and frame > 0 then
		local d = (yaw - s.lastYaw + math.pi) % (2 * math.pi) - math.pi
		s.yawRate += (d / frame - s.yawRate) * math.min(1, frame * 10)
	end
	s.lastYaw = yaw
	if s.deadAt and not s.bipedDead then
		s.bipedDead = true
		s.bipedRoar = nil
		-- the fall by the side the killing blow came from (a blow from the front throws it on its back)
		local side: string? = nil
		if s.hitDir and s.deadAt - s.hitAt < 1.5 then
			local d = s.root.CFrame:VectorToObjectSpace(s.hitDir)
			side = rig.mod.side({ d.X, d.Y, d.Z })
		end
		local name = rig.mod.death(rig.motion, side)
		local action = rig.motion.style.actions[name]
		local own = action and rig.mod.ownHit and rig.mod.ownHit(action)
		s.bipedAction = { name = name, start = s.deadAt, hit = own or (if action then action.strike else 0.2) }
	end
	-- a boss's roar once its running blow ends
	local boss = rig.motion.style.boss
	local roar = s.bipedRoar
	if roar and boss then
		if now > roar.untilAt then
			s.bipedRoar = nil
		elseif not bipedBusy(s, rig, now) then
			s.bipedRoar = nil
			local action = rig.motion.style.actions[roar.name]
			local own = action and rig.mod.ownHit and rig.mod.ownHit(action)
			s.bipedAction = { name = roar.name, start = now, hit = own or boss.roarHit }
		end
	end
	local hitSide: string? = nil
	if s.hitDir then
		local d = s.root.CFrame:VectorToObjectSpace(s.hitDir)
		hitSide = rig.mod.side({ d.X, d.Y, d.Z })
	end
	-- S162m: the server's gait intent ("run" = fighting) keeps the stance while it chases
	local fighting = s.model:GetAttribute("AggroUserId") ~= nil
		or s.model:GetAttribute("Gait") == "run"
		or now < s.combatUntil
	local posed = rig.mod.step(rig.motion, {
		now = now,
		dt = frame,
		speed = speed,
		yawRate = s.yawRate,
		combat = fighting and s.deadAt == nil,
		returning = s.model:GetAttribute("Returning") == true,
		flying = s.flying,
		action = s.bipedAction,
		hitAt = if s.deadAt then nil else s.hitAt,
		hitSide = hitSide,
		hitPower = s.hitPower,
		look = if s.deadAt then nil else bipedLook(s),
		-- a flyer paces its wings by the server's gait and flutters stunned / holds frozen (Logic/FlyerMotion)
		gait = s.model:GetAttribute("Gait"),
		effects = s.model:GetAttribute("Effects"),
		serverNow = Workspace:GetServerTimeNow(),
		-- a boss's stances: enraged (the attribute, or its last phase) and shielded by its helpers
		enraged = boss ~= nil and (s.phase >= 3 or s.model:GetAttribute("Enraged") == true),
		shielded = boss ~= nil and s.model:GetAttribute("Shielded") == true,
		-- a quadruped's pinned feet: where its look stands in the world (Anim/QuadRig.rootAt)
		rootAt = if rig.kind == "quad" then QuadRig.rootAt(rig) else nil,
	})
	if rig.kind == "quad" then
		QuadRig.apply(rig, posed)
		if STUDIO then
			-- (a diagnostic for Studio's measures, 2026-11-01) the gait it draws and the action it plays, on its look
			local gait = rig.mod.gaitOf(rig.motion)
			local action = if bipedBusy(s, rig, now) then s.bipedAction.name else ""
			local shown = gait .. "/" .. action
			if shown ~= s.quadShown then
				s.quadShown = shown
				rig.look:SetAttribute("QuadGait", gait)
				rig.look:SetAttribute("QuadAction", action)
			end
			-- (the look root's heading, degrees, this frame's pose was solved for: a read of the bones that finds the
			-- look at another heading reads a pose drawn for another frame)
			local yaw = math.deg(rig.motion.rootYaw)
			if s.quadYaw == nil or math.abs(yaw - s.quadYaw) > 0.05 then
				s.quadYaw = yaw
				rig.look:SetAttribute("QuadRootYaw", yaw)
			end
		end
	elseif rig.kind == "rigid" then
		RigidRig.apply(rig, posed)
	elseif rig.kind == "flyer" then
		FlyerRig.apply(rig, posed)
	else
		BipedRig.apply(rig, posed, now)
	end
	MotionFx.step(s.model, s.bipedAction, now, if s.deadAt then nil else s.hitAt)
end

-- (a quadruped with pinned feet; a real spawn's chase, 2026-11-01) posed as the frame renders, by where its look then
-- stands: posed before the simulation, its feet were pinned by the root as the last frame left it, which this frame's
-- then moved on under them (a frame's travel of slide at a run, more as the server turns it).
-- 2026-12-24 (lagi): on the beat of `beatOf` too, over the seconds it covers.
local function renderStep(_dt: number)
	local now = Clock.now()
	for model, s in monsters do
		local speed = s.renderSpeed
		local rig = s.biped
		if speed and rig and rig.kind == "quad" and model.Parent and s.root.Parent and not held(s, now) then
			bipedStep(s, rig, now, s.renderSpent, speed)
		end
	end
end

-- Template animation: the look clones of dead bosses playing the rest of their deaths (by the clone).
local ghosts: { [Model]: { rig: any, input: { [string]: any } } } = {}

-- A dead boss's look clone takes its rig over (MonsterViewController.OnBossClone): its death plays on.
local function ghostOf(model: Model, copy: Model)
	local s = monsters[model]
	local rig = s and s.biped
	if not s or not rig or rig.kind ~= "biped" or not s.bipedAction then
		return
	end
	local ghost = BipedRig.rebind(rig, copy)
	if ghost then
		s.ghosted = true
		ghosts[copy] = {
			rig = ghost,
			input = { now = 0, dt = 0, speed = 0, yawRate = 0, combat = false, action = s.bipedAction },
		}
	end
end

local function stepGhosts(now: number, frame: number)
	for copy, ghost in ghosts do
		if not copy.Parent then
			ghosts[copy] = nil
			continue
		end
		local input = ghost.input
		input.now, input.dt = now, frame
		BipedRig.apply(ghost.rig, ghost.rig.mod.step(ghost.rig.motion, input), now)
	end
end

local BEAT = LOOK.beat
-- Whether a biped look stands idle: nothing in it moves fast.
local function calm(s: MonsterState, now: number, speed: number): boolean
	local action = s.bipedAction
	return speed < 0.5
		and s.deadAt == nil
		and now >= s.combatUntil
		and now - s.hitAt > BEAT.calmAfter
		and (action == nil or now - action.start > action.hit + BEAT.calmAfter)
		and s.model:GetAttribute("AggroUserId") == nil
end

-- 2026-12-24 (lagi): the seconds this frame's pose of a biped look covers, nil while its beat has not come
-- (Config.MonsterLook.beat: far looks and those behind the camera move less often; the time waited is handed on, so
-- nothing slows down).
local function beatOf(s: MonsterState, now: number, speed: number, frame: number, eye: Vector3, look: Vector3): number?
	local waited = (s.beatWait or 0) + frame
	local offset = s.root.Position - eye
	local distance = offset.Magnitude
	local rate: number? = nil
	local hiddenFrom = if s.bossId then BEAT.hiddenFromBoss else BEAT.hiddenFrom
	if distance > hiddenFrom and offset:Dot(look) < distance * BEAT.hiddenDot then
		rate = BEAT.hiddenRate
	elseif s.bossId == nil and distance > BEAT.smooth then
		rate = if distance > BEAT.distant
			then BEAT.distantRate
			elseif distance > BEAT.mid then BEAT.farRate
			else BEAT.midRate
	end
	if
		s.bossId == nil
		and distance > BEAT.calmFrom
		and (rate == nil or rate > BEAT.calmRate)
		and calm(s, now, speed)
	then
		rate = BEAT.calmRate
	end
	-- (half a frame early rather than half a frame late)
	if rate and waited + frame / 2 < 1 / rate then
		s.beatWait = waited
		return nil
	end
	s.beatWait = 0
	return math.min(waited, 0.25)
end

local REST_EVERY = 0.2 -- seconds between two looks at a monster that is not posed

local function step(dt: number)
	-- walka-B: the device's frame, smoothed (Hitstop's floor of HitFx.minFrames frames)
	if dt > 0 and dt < 0.25 then
		frameSeconds += (dt - frameSeconds) * 0.1
	end
	local camera = Workspace.CurrentCamera
	if not camera then
		return
	end
	local now = Clock.now()
	if next(ghosts) then
		stepGhosts(now, Clock.dt(dt))
	end
	if os.clock() - pickClock >= PICK_EVERY then
		pickClock = os.clock()
		pickAnimated()
	end
	local eye, eyeLook = camera.CFrame.Position, camera.CFrame.LookVector
	local real = os.clock()
	for model, s in monsters do
		-- 2026-12-25 (lagi): one that is not posed is only looked after REST_EVERY s apart
		if not animated[model] then
			if real < (s.restUntil or 0) then
				continue
			end
			s.restUntil = real + REST_EVERY
		else
			s.restUntil = nil
		end
		if not model.Parent or not s.root.Parent then
			untrack(model)
			continue
		end
		if s.deadAt == nil and model:GetAttribute("Dead") == true then
			s.deadAt = now
		end
		-- the server's teleport of a leaping boss: the visual arc ends where the root lands
		local rootAt = s.root.Position
		if s.lastRoot and (rootAt - s.lastRoot).Magnitude > TELEPORT_JUMP then
			s.leap = nil
			-- template animation: a biped's flight to its target ends there too
			local run = s.bipedAction
			if run then
				run.reach = nil
			end
		end
		s.lastRoot = rootAt
		if not animated[model] or s.ghosted then
			MotionFx.pause(model)
			s.renderSpeed = nil
			continue
		end
		if held(s, now) then
			continue
		end
		local velocity = s.root.AssemblyLinearVelocity
		local speed = Vector3.new(velocity.X, 0, velocity.Z).Magnitude
		local target = math.clamp(speed / 3, 0, 1)
		local frame = Clock.dt(dt)
		s.move += (target - s.move) * math.min(1, frame * 8)
		s.cycle = Gait.advance(s.cycle, frame, speed, s.scale)
		local rig = s.biped
		if rig then
			local spent = beatOf(s, now, speed, frame, eye, eyeLook)
			s.renderSpeed = nil
			if spent and rig.kind == "quad" and rig.motion.style.pinFeet then
				-- (posed as the frame renders: renderStep)
				s.renderSpeed, s.renderSpent = speed, spent
			elseif spent then
				bipedStep(s, rig, now, spent, speed)
			end
			continue
		end
		local clips = s.clips
		if clips then
			stepClips(s, clips, now, speed)
			if clips.mixer then
				overlayStep(s, clips.mixer, now)
				BoneClips.step(clips.mixer, frame)
			end
			continue
		end

		local m = monsterMotion(s, now)
		local leap = leapOffset(s, now)
		for _, j in s.joints do
			local p = Gait.pose(j.joint, m)
			local k = j.scale
			local transform = CFrame.new(p.x * k, p.y * k, p.z * k) * CFrame.Angles(p.rx, p.ry, p.rz)
			if leap and j.body then
				transform = CFrame.new(leap) * transform
			end
			j.motor.Transform = transform
		end
		if s.boneGait then
			BoneGait.step(s.boneGait, m)
		end
	end
end

-- Starts an attack: the limbs rise for `windup` seconds and strike (S117: the blow peaks at the end of the windup).
-- With `strikeNow` (a basic attack: its event arrives with the damage) the blow peaks Gait.STRIKE_NOW_LEAD s from now.
-- S117: `attackId` (an Elite II ability or a boss attack, the "tele" event's `a`) picks the style and makes it a
-- telegraphed gather (Gait.charge) over the same clamped windup the telegraph fills over; `area` (the event's CFrame)
-- aims a boss leap. More telegraphs of one attack within SAME_ATTACK s pose it once.
-- S159a `opts`: `style` poses this style instead (a boss pattern's gesture, a ranged draw), `slot` picks the clip of a
-- real model, `hold` s the blow is held (a channel), `turnFrom` / `turnTo` turn the body over it (Gait.turnOf),
-- `procedural` poses a model with bone clips through BoneOverlay instead of its attack clip; `charged` forces the
-- telegraphed gather.
export type AttackOpts = {
	style: string?,
	slot: string?,
	hold: number?,
	turnFrom: number?,
	turnTo: number?,
	procedural: boolean?,
	charged: boolean?,
	shot: string?, -- template animation: the regular blow's kind ("melee", "arrow", "bolt", "throw")
}

function AnimationController.MonsterAttack(
	model: Model,
	windup: number?,
	strikeNow: boolean?,
	attackId: string?,
	area: CFrame?,
	opts: AttackOpts?
)
	local s = monsters[model]
	if not s then
		return
	end
	local now = Clock.now()
	if attackId and s.attackId == attackId and now - s.attackStart < SAME_ATTACK then
		return
	end
	endHold(s, now) -- a new blow is never late
	local w = if strikeNow
		then math.clamp(windup or Gait.DEFAULT_WINDUP, 0.05, 5)
		else Telegraph.windup(windup or Gait.DEFAULT_WINDUP)
	s.attackWindup = w
	-- Real models: long windups are spells and specials.
	s.attackSlot = (opts and opts.slot) or (if strikeNow then "attack1" elseif w > 1 then "cast" else "attack2")
	s.attackStart = now - (if strikeNow then math.max(0, w - Gait.STRIKE_NOW_LEAD) else 0)
	s.attackId = attackId
	s.charged = not strikeNow and (attackId ~= nil or (opts ~= nil and opts.charged == true))
	s.leap = nil
	s.hold = math.max(0, (opts and opts.hold) or 0)
	s.turnFrom = if opts then opts.turnFrom else nil
	s.turnTo = if opts then opts.turnTo else nil
	s.procedural = opts ~= nil and opts.procedural == true
	local own = opts and opts.style
	local bossMotion = if not own and s.bossId and attackId then BossMotions.attack(s.bossId, attackId) else nil
	if own then
		s.style = own
	elseif bossMotion then
		s.style = bossMotion.style
		local arc = bossMotion.arc
		local boss = Bosses.get(s.bossId :: string)
		local leaps = false
		if boss then
			for _, attack in boss.attacks do
				if attack.id == attackId and attack.leap then
					leaps = true
				end
			end
		end
		if leaps and arc and area then
			local offset = s.root.CFrame:PointToObjectSpace(area.Position)
			s.leap = { offset = Vector3.new(offset.X, 0, offset.Z), height = arc }
		end
	elseif s.plan then
		s.style = MonsterMotions.styleFor(s.plan, s.weapon, if s.charged then attackId else nil)
	else
		s.style = nil
	end
	-- template animation: a biped keys its own action, the strike ending on the server's hit
	local rig = s.biped
	if rig and not s.bipedDead then
		-- a boss pattern's gesture (opts.style) picks the action of that name when the style has one
		local ability = if attackId and not strikeNow
			then attackId
			elseif opts and opts.procedural then opts.style
			else nil
		if not ability then
			s.bipedCount += 1
		end
		local name = rig.mod.pick(rig.motion.style, ability, opts and opts.shot, s.bipedCount, s.seed)
		local reach: { number }? = nil
		-- S162m: a dash the server runs on the root itself ("move") needs no flight in the pose
		local moves = s.model:GetAttribute("DashId") == attackId and s.model:GetAttribute("DashMode") == "move"
		if area and not moves then
			local offset = s.root.CFrame:PointToObjectSpace(area.Position)
			reach = { offset.X, 0, offset.Z }
		end
		local mirror = if rig.mod.mirror then rig.mod.mirror(s.bipedCount) else nil
		local hit, hold, turn, arc = w + s.hold, nil, nil, nil
		local style = rig.motion.style
		local action = style.actions[name]
		if style.boss and not strikeNow then
			-- a boss strikes when the server's blow lands, a long channel too (past the telegraph's clamp); a pattern's
			-- channel holds its blow and turns the body with it; a leap flies the boss's own arc
			local raw = math.clamp(windup or w, Telegraph.WINDUP_MIN, BOSS_WINDUP_MAX)
			hit = raw + s.hold
			if action and action.channel then
				hit, hold = raw, s.hold
				if s.turnFrom and s.turnTo then
					turn = { s.turnFrom, s.turnTo }
				end
			end
			if action and action.leap and bossMotion and bossMotion.arc then
				arc = { bossMotion.arc, LOOK.leapArc }
			end
		end
		s.bipedAction = {
			name = name,
			start = s.attackStart,
			hit = hit,
			reach = reach,
			mirror = mirror,
			hold = hold,
			turn = turn,
			arc = arc,
			ability = ability, -- Vfx/MotionFx: the element and reach of the effect it releases
		}
		s.combatUntil = now + 6
	end
end

-- A monster was hit; `from` (the attacker's position) gives the direction of the blow (S113: MonsterState.hitDir).
-- S117: at most one flinch per Config.MonsterLook.hitEvery s (an area hitting many times does not shake it on and on).
-- walka-B: `power` the lean's strength (the hit recipe's `lean`: a critical 1.5, the killing blow 1.6; nil = 1); a
-- stronger blow (and the killing one) is never swallowed by the hitEvery gate. 2026-12-23: a body standing still
-- (Hitstop, called first) flinches when it moves again; `pull` = the blow drags it, so it leans towards `from`.
function AnimationController.MonsterHit(model: Model, from: Vector3?, power: number?, pull: boolean?)
	local s = monsters[model]
	if s then
		local now = Clock.now()
		local strength = power or 1
		if now - s.flinchAt < LOOK.hitEvery and strength <= s.hitPower then
			return
		end
		s.flinchAt = now
		s.hitPower = strength
		s.hitAt = math.max(now, s.holdUntil)
		s.combatUntil = now + 6
		local push = if from then s.root.Position - from else nil
		local flat = if push then Vector3.new(push.X, 0, push.Z) else nil
		s.hitDir = if flat and flat.Magnitude > 0.05 then (if pull then -flat.Unit else flat.Unit) else nil
	end
end

-- S117 AnimLab `boss <id> roar`: a monster roars now (the Phase attribute does the same in the game); a stage look
-- (not a world monster: AnimLab poses it itself) only gets the listeners' shake and flash.
function AnimationController.Roar(model: Model)
	local s = monsters[model]
	if s then
		startRoar(s)
		return
	end
	for _, fn in roarListeners do
		task.spawn(fn, model, bossIdOf(model))
	end
end

-- Mounts (S96) ------------------------------------------------------------------------------------------------

local MOUNT_TAG = "VaelthornMount"
local MOUNT_RUN_ABOVE = 20 -- speed from which a real mount model plays "run"

type MountState = {
	model: Model,
	joints: { JointState },
	clips: Clips?,
	scale: number,
	cycle: number,
	move: number,
	seed: number,
	quad: any?, -- rig "quad" (a Tripo mount, 2026-11-01): client/Anim/QuadRig, made once its bones have arrived
	quadStyle: string?,
	quadModel: string?,
	quadRetry: number,
	lastYaw: number?,
	pulled: number?, -- a horse before a wagon: its smoothed speed
	rider: MountData.Rider, -- the rider's fit on this model (Logic/RiderPose.rider)
	saddle: { number }?, -- rig "quad": the saddle's rise, pitch and roll this frame (Logic/QuadMotion.saddle)
}

local mounts: { [Model]: MountState } = {}

-- Clips of a real mount model (MountRig "animator", Data/Mounts.assets anims); a model without an Animator gets a
-- local one (the clips only play on this client, like every animation here).
local function mountClips(model: Model): Clips?
	local id = model:GetAttribute("MountId")
	local asset = if type(id) == "string" then MountData.assets[id] else nil
	if not asset or not asset.anims then
		return nil
	end
	local animator = model:FindFirstChildWhichIsA("Animator", true)
	if not animator then
		local controller = model:FindFirstChildWhichIsA("AnimationController", true)
		if not controller then
			local created = Instance.new("AnimationController")
			created.Parent = model
			controller = created
		end
		local created = Instance.new("Animator")
		created.Parent = controller
		animator = created
	end
	return clipsFrom(animator :: Animator, asset.anims, asset.walkSpeed)
end

local function trackMount(instance: Instance)
	if not instance:IsA("Model") or mounts[instance] then
		return
	end
	local rig = instance:GetAttribute("MountRig")
	local scale = instance:GetAttribute("LookScale")
	local id = instance:GetAttribute("MountId")
	local asset = if rig == "quad" and type(id) == "string" then MountData.assets[id] else nil
	mounts[instance] = {
		quadStyle = if asset then asset.style else nil,
		quadModel = if asset then asset.model else nil,
		quadRetry = 0,
		rider = RiderPose.rider(if asset then asset.rider else nil),
		model = instance,
		joints = if rig == "gait" then collectJoints(instance) else {},
		clips = if rig == "animator" then mountClips(instance) else nil,
		scale = if type(scale) == "number" then scale else 1,
		cycle = 0,
		move = 0,
		seed = math.random() * 100,
	}
end

local function riderRoot(model: Model): BasePart?
	local rider = model.Parent
	local root = rider and rider:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function stepMountClips(clips: Clips, speed: number)
	local available: { [string]: boolean } = {}
	for slot in clips.tracks do
		available[slot] = true
	end
	local pick = LookAnim.pick({ speed = speed, runAbove = MOUNT_RUN_ABOVE, walkSpeed = clips.walkSpeed }, available)
	if not pick then
		return
	end
	local clip = clips.tracks[pick.slot]
	if clips.slot ~= pick.slot or not clips.playing then
		if clips.playing then
			clips.playing:Stop(pick.fade)
		end
		clip.Looped = pick.looped
		clip:Play(pick.fade)
		clips.playing = clip
		clips.slot = pick.slot
	end
	clip:AdjustSpeed(pick.speed)
end

-- Walk cycle of every mount near the camera from its rider's speed; legs from Logic/Gait or the model's clips.
local function stepMounts(dt: number)
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local now = os.clock()
	for model, m in mounts do
		if not model.Parent then
			mounts[model] = nil
			continue
		end
		local root = riderRoot(model)
		-- 2026-12-31: a horse before a wagon (server/World/QuestWagon) has no rider: its root and the speed on it
		local drawn: number? = nil
		if not root then
			local pull = model.Parent:FindFirstChild("HorseRoot")
			if pull and pull:IsA("BasePart") then
				root = pull
				local wanted = tonumber(pull:GetAttribute("Speed")) or 0
				local before = m.pulled or 0
				drawn = before + (wanted - before) * math.min(1, dt * 6)
				m.pulled = drawn
			end
		end
		if not root or (root.Position - eye).Magnitude > Config.EffectRadius then
			continue
		end
		local velocity = root.AssemblyLinearVelocity
		local speed = drawn or Vector3.new(velocity.X, 0, velocity.Z).Magnitude
		local target = math.clamp(speed / 3, 0, 1)
		m.move += (target - m.move) * math.min(1, dt * 8)
		m.cycle = Gait.advance(m.cycle, dt, speed, m.scale * MountData.RIDER.stride)
		-- rig "quad": the bones walk by Logic/QuadMotion at the rider's speed
		if m.quadStyle and m.quadModel then
			if not m.quad and now >= m.quadRetry then
				m.quadRetry = now + 0.5
				m.quad = QuadRig.new(model, m.quadStyle, m.seed, m.quadModel)
			end
			local quad = m.quad
			if quad then
				local look = root.CFrame.LookVector
				local yaw = math.atan2(-look.X, -look.Z)
				local last = m.lastYaw or yaw
				m.lastYaw = yaw
				local turn = (yaw - last + math.pi) % (2 * math.pi) - math.pi
				QuadRig.apply(
					quad,
					quad.mod.step(quad.motion, {
						now = now,
						dt = dt,
						speed = speed,
						yawRate = if dt > 0 then turn / dt else 0,
						combat = false,
						rootAt = QuadRig.rootAt(quad),
					})
				)
				-- the rider sits on the saddle as the back moves (taken at the body bone: mid-back, where it turns least)
				local skel = quad.skel
				local rise, pitch, roll = quad.mod.saddle(quad.motion, skel.bones[skel.rig.body].pos)
				m.saddle = { rise, pitch, roll }
			end
			continue
		end
		local clips = m.clips
		if clips then
			stepMountClips(clips, speed)
			continue
		end
		clearExtra(motion)
		motion.cycle = m.cycle
		motion.move = m.move
		motion.time = now + m.seed
		motion.raise = 0
		motion.strike = 0
		motion.hit = 0
		motion.dead = 0
		for _, j in m.joints do
			local p = Gait.pose(j.joint, motion)
			local k = j.scale
			j.motor.Transform = CFrame.new(p.x * k, p.y * k, p.z * k) * CFrame.Angles(p.rx, p.ry, p.rz)
		end
	end
end

-- Rider pose of a character on a mount (nil on foot): the legs astride, lifted in step with the mount.
local function riderPose(model: Model): AttackPose.Pose?
	local id = model:GetAttribute("Mount")
	if type(id) ~= "string" or id == "" then
		return nil
	end
	local mount = model:FindFirstChild(MOUNT_TAG)
	local m = if mount and mount:IsA("Model") then mounts[mount] else nil
	if not m then
		return RiderPose.sample(0, 0)
	end
	return RiderPose.sample(m.cycle, m.move, m.rider, m.saddle)
end

-- Characters: attack poses (S22) --------------------------------------------------------------------------

-- A joint is a Motor6D or (avatar joint upgrade, S28) an AnimationConstraint: both take Transform.
type JointRef = { motor: any, rot: CFrame }
type Rig = {
	joints: { [AttackPose.Joint]: JointRef },
	r6: boolean,
	arms: TwoHands.Arms?, -- 2026-12-25: the arms' measures for the second hand, read at the arm size `armSize`
	armSize: Vector3?,
}
type Attack = {
	motion: AttackPose.MotionName,
	step: number, -- S113: combo step
	start: number,
	interval: number?,
	from: AttackPose.Pose?,
	fromGrip: boolean?, -- 2026-12-25: `from` is the rest grip the weapon was held in
	pose: AttackPose.Pose?,
	frozenAt: number?, -- S113 hitstop: the motion clock stands still since then
	clip: CharacterClips.Play?, -- S113: a real clip plays instead of the pose
}
-- S113: a hit reaction: when, the direction of the push in the character's frame, the strength (critical hits more).
type Flinch = { at: number, push: { x: number, z: number }, strength: number }

-- 2026-12-09: the joints and their transform live in Anim/JointPose (the wardrobe's preview figure poses with them too)
local JOINT_NAMES: { [AttackPose.Joint]: { string } } = JointPose.NAMES :: any
-- Joints the basic attack poses own (the skill motions add the rest).
local ATTACK_JOINTS = { "rShoulder", "rElbow", "rWrist", "lShoulder", "lElbow", "lWrist", "waist" }

type SkillPlay = {
	motion: SkillMotions.Motion,
	start: number,
	loopUntil: number?,
	from: AttackPose.Pose?,
	pose: AttackPose.Pose?,
	frozenUntil: number, -- hitstop: the motion clock stands still until then
	frozenAt: number?,
	clip: CharacterClips.Play?, -- S113: a real clip plays instead of the keys
	skill: string?, -- 2026-12-23: the skill of the motion (nil: an emote, a gesture)
	stopped: boolean?, -- the caster stood still with a blow of this cast already (CasterStop: once a cast)
	emote: boolean?, -- S123: an emote (any attack or skill replaces it; it never replaces a skill)
	fadeOut: number?, -- 2026-11-01: an emote clip's blend out (EmoteClip.plan)
}

local rigs: { [Model]: Rig } = {}
local attacks: { [Model]: Attack } = {}
local skills: { [Model]: SkillPlay } = {}
local EMOTE_CLIPS = EmoteClip.ids() -- 2026-11-01: the emote clips' asset ids (Data/Emotes `clip`)
local flinches: { [Model]: Flinch } = {}
-- S113: the last basic attack of every character as its combo remembers it (each client counts what it sees).
local combos: { [Model]: AttackPose.ComboState } = {}
-- S110 AnimLab: preview models held at a motion time (seconds from the start of their attack / skill).
local labHeld: { [Model]: number } = {}
-- 2026-12-07: how far a held weapon's rest grip is blended in (poseCharacter)
local restWeights: { [Model]: number } = {}
-- 2026-12-07: the living layer of each character (lean, bank, landing, combat stance, head; Logic/CharacterLife)
local lifeStates: { [Model]: CharacterLife.State } = {}
local labWarned = false
-- Guard against stacking: the last Transform we wrote and the animation's own value under it.
local written: { [any]: CFrame } = {}
local under: { [any]: CFrame } = {}

-- Every joint name of JOINT_NAMES.
local JOINT_NAME_SET: { [string]: boolean } = {}
for _, names in JOINT_NAMES do
	for _, name in names do
		JOINT_NAME_SET[name] = true
	end
end

-- How well an instance named like a joint serves as it: an enabled AnimationConstraint (the avatar joint upgrade, the
-- Animator drives it), an enabled Motor6D, then disabled ones; 0 = no joint (a part or attachment of the name).
local function jointRank(item: Instance): number
	if item:IsA("AnimationConstraint") then
		return if item.Enabled then 4 else 2
	elseif item:IsA("Motor6D") then
		return if item.Enabled then 3 else 1
	end
	return 0
end

-- Models whose joints are watched (a joint added or removed rebuilds the rig) and cleaned up on Destroying.
local rigWatched: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any

local function forgetRig(model: Model)
	local rig = rigs[model]
	if rig then
		for _, ref in rig.joints do
			written[ref.motor] = nil
			under[ref.motor] = nil
		end
	end
	rigs[model] = nil
end

-- Owner's review 2026-12-08, Studio 2026-12-09: the idle neck lift never reached a player's neck. The rig is found
-- again whenever a joint is added to or removed from the model (the description's body parts and the avatar joint
-- upgrade swap joints after spawn, which left the cached ones dead), and of several instances of one joint name the
-- one that moves the body is taken (jointRank), not the first found.
local function rigOf(model: Model): Rig?
	local rig = rigs[model]
	if rig then
		return rig
	end
	local found: { [string]: Instance } = {}
	local ranks: { [string]: number } = {}
	for _, item in model:GetDescendants() do
		local name = item.Name
		if JOINT_NAME_SET[name] then
			local rank = jointRank(item)
			if rank > (ranks[name] or 0) then
				found[name], ranks[name] = item, rank
			end
		end
	end
	local joints: { [AttackPose.Joint]: JointRef } = {}
	local r6 = model:FindFirstChild("Torso") ~= nil and model:FindFirstChild("UpperTorso") == nil
	for joint, names in JOINT_NAMES do
		for _, name in names do
			local motor = found[name]
			if motor and motor:IsA("Motor6D") then
				joints[joint] = { motor = motor, rot = motor.C0.Rotation }
				break
			elseif motor and motor:IsA("AnimationConstraint") then
				-- Player characters with the avatar joint upgrade (found in Studio, S28): the same Transform, the
				-- frame of Attachment0 instead of C0.
				local a0 = motor.Attachment0
				joints[joint] = { motor = motor, rot = if a0 then a0.CFrame.Rotation else CFrame.identity }
				break
			end
		end
	end
	if not rigWatched[model] then
		rigWatched[model] = true
		local function changed(item: Instance)
			if JOINT_NAME_SET[item.Name] and jointRank(item) > 0 then
				forgetRig(model)
			end
		end
		model.DescendantAdded:Connect(changed)
		model.DescendantRemoving:Connect(changed)
		model.Destroying:Connect(function()
			forgetRig(model)
			attacks[model] = nil
			flinches[model] = nil
			skills[model] = nil
			labHeld[model] = nil
			combos[model] = nil
			restWeights[model] = nil
			lifeStates[model] = nil
		end)
	end
	if not joints.rShoulder then
		return nil
	end
	local created: Rig = { joints = joints, r6 = r6 }
	rigs[model] = created
	return created
end

-- Hands the joints back to the default animation (once, after an attack or a flinch ends).
local function release(rig: Rig)
	for _, ref in rig.joints do
		local motor = ref.motor
		if written[motor] and motor.Transform == written[motor] then
			motor.Transform = under[motor] or CFrame.identity
		end
		written[motor] = nil
		under[motor] = nil
	end
end

-- Joint transform from pose degrees: torso-frame rotation q in the joint's own frame (rot = C0 rotation); knees bend
-- with + (the shin folds back), the root also lifts the body (studs).
local function jointTransform(joint: string, a: { number }, ref: JointRef, r6: boolean, pose: AttackPose.Pose?): CFrame
	return JointPose.transform(joint, a, ref.rot, r6, pose :: any)
end

-- S113: a clip track held at `t` seconds of the motion (AnimLab freeze) or playing on.
local function holdClip(play: CharacterClips.Play, t: number?)
	local track = play.track
	if t then
		track.TimePosition = math.clamp(t * play.speed, 0, math.max(0, track.Length - 1e-3))
		track:AdjustSpeed(0)
	elseif track.Speed == 0 then
		track:AdjustSpeed(play.speed)
	end
end

-- 2026-11-01: whether an emote's clip should blend out now: a short one its blend-out before the end of the track, a
-- looping one at Emotes.MAX_SECONDS (the motion's loopUntil).
local function emoteClipOver(play: SkillPlay, clip: CharacterClips.Play, now: number): boolean
	local track = clip.track
	if not track.IsPlaying then
		return false
	end
	if track.Looped then
		return play.loopUntil ~= nil and now - play.start >= play.loopUntil
	end
	return track.Length > 0 and track.TimePosition >= track.Length - (play.fadeOut or 0)
end

-- 2026-12-07: the rest grip of a held weapon (Data/WeaponLooks.REST_POSES) and how far it is blended in (0..1).
local RestShare = { rShoulder = 0.65, lShoulder = 0.65 } :: { [string]: number }
local LEFT_ARM = { lShoulder = true, lElbow = true, lWrist = true } :: { [string]: boolean }
-- 2026-12-22: the joints a cast on the run (Motion.run) leaves to the walk, from this speed on (studs/s) entirely.
local LEG_JOINTS = { root = true, rHip = true, lHip = true, rKnee = true, lKnee = true } :: { [string]: boolean }
local RUN_LEGS_SPEED = 6
local REST_BLEND = 0.3 -- seconds to settle into the grip after an attack, a skill or an emote
local NO_REST_STATES = {
	[Enum.HumanoidStateType.Climbing] = true,
	[Enum.HumanoidStateType.Swimming] = true,
	[Enum.HumanoidStateType.Seated] = true,
	[Enum.HumanoidStateType.Dead] = true,
	[Enum.HumanoidStateType.Ragdoll] = true,
	[Enum.HumanoidStateType.FallingDown] = true,
}

-- The weapon type a character holds in `slot`, or nil.
local function heldType(model: Model, slot: string): string?
	local held = model:FindFirstChild(slot)
	local kind = held and held:GetAttribute("WeaponType")
	return if type(kind) == "string" then kind else nil
end

-- The rest grip a character's held weapon and off-hand ask for now, or nil.
local function restPoseOf(model: Model, weapon: string?, offhand: string?): AttackPose.Pose?
	if not weapon and not offhand then
		return nil
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	if humanoid and NO_REST_STATES[humanoid:GetState()] then
		return nil
	end
	return WeaponLooks.hold(weapon, offhand) :: any
end

-- 2026-12-25: the other hand on a two-handed weapon, after every joint of the arms has its Transform: both arms move
-- to where the two fists close on the handle (Logic/TwoHands), `strength` 0..1 of the way.
local function holdWithBoth(model: Model, rig: Rig, kind: string, strength: number, heed: number)
	local upper = model:FindFirstChild("RightUpperArm")
	if rig.r6 or strength <= 0 or not upper or not upper:IsA("BasePart") then
		return
	end
	if rig.armSize ~= upper.Size then
		rig.arms, rig.armSize = ArmFrames.of(model), upper.Size
	end
	local arms = rig.arms
	if not arms then
		return
	end
	local pose, share = TwoHands.solve(kind, arms, function(joint: string): { number }
		local ref = rig.joints[joint :: any]
		if not ref then
			return HandFit.fromAngles({})
		end
		local _, _, _, a, b, c, d, e, f, g, h, i = (ref.rot * ref.motor.Transform.Rotation * ref.rot:Inverse()):GetComponents()
		return { a, b, c, d, e, f, g, h, i }
	end, heed)
	if not pose then
		return
	end
	for joint, a in pose do
		local ref = rig.joints[joint :: any]
		if ref then
			local motor = ref.motor
			local now = motor.Transform
			if written[motor] ~= now then
				under[motor] = now -- the animation's own value: nothing else posed this joint
			end
			local final = now:Lerp(JointPose.transform(joint, a, ref.rot, false, nil), share * strength)
			motor.Transform = final
			written[motor] = final
		end
	end
end

-- Owner 2026-12-10: the fishing poses of each character (the phase shown, when it began, the pose it began from, the
-- pose shown last); phase "off" = fading out after the rod went away.
type FishState = { phase: string, since: number, from: FishPose.Pose?, last: FishPose.Pose? }
local fishStates: { [Model]: FishState } = {}
local FISH_FADE = 0.25

-- The fishing pose of a character now and its weight, or nil.
local function fishPoseOf(model: Model, now: number): (FishPose.Pose?, number)
	local phase = model:GetAttribute("FishPhase")
	local name: string? = if type(phase) == "string"
		then phase
		elseif model:GetAttribute("RodOut") == true then "hold"
		else nil
	local st = fishStates[model]
	if not name then
		if not st then
			return nil, 0
		end
		local off: FishState = st
		if off.phase ~= "off" then
			off = { phase = "off", since = now, from = st.last, last = st.last }
			fishStates[model] = off
		end
		local u = (now - off.since) / FISH_FADE
		if u >= 1 or not off.from then
			fishStates[model] = nil
			return nil, 0
		end
		return off.from, 1 - u
	end
	local current: FishState
	if st and st.phase == name then
		current = st
	else
		current = { phase = name, since = now, from = if st then st.last else nil, last = nil }
		fishStates[model] = current
	end
	local pose = FishPose.sample(name, now - current.since, current.from, Fish.CAST_SECONDS, Fish.REEL_SECONDS)
	current.last = pose
	return pose, 1
end

local function releaseJoint(ref: JointRef)
	local motor = ref.motor
	if written[motor] and motor.Transform == written[motor] then
		motor.Transform = under[motor] or CFrame.identity
	end
	written[motor] = nil
	under[motor] = nil
end

-- 2026-12-07: the living layer this frame: the additive pose, the stance's arms and their weight (nil, nil, 0 for a
-- rider, an AnimLab hold, a preview copy or a character without a root).
local function lifeOf(
	model: Model,
	now: number,
	dt: number,
	busy: boolean,
	ride: AttackPose.Pose?,
	hold: number?,
	weapon: string?,
	offhand: string?
): (AttackPose.Pose?, AttackPose.Pose?, number)
	if hold or model:GetAttribute("VaelthornPreview") == true then
		lifeStates[model] = nil
		return nil, nil, 0
	end
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root or not root:IsA("BasePart") then
		return nil, nil, 0
	end
	local state = lifeStates[model]
	if not state then
		state = CharacterLife.new()
		lifeStates[model] = state
	end
	local free = ride == nil and humanoid.Health > 0 and not humanoid.Sit and not NO_REST_STATES[humanoid:GetState()]
	local cf = root.CFrame
	local look = Vector3.new(cf.LookVector.X, 0, cf.LookVector.Z)
	local facing = if look.Magnitude > 1e-3 then look.Unit else Vector3.new(0, 0, -1)
	local velocity = root.AssemblyLinearVelocity
	local flat = Vector3.new(velocity.X, 0, velocity.Z)
	local lookAngles: { number }? = nil
	local camera = Workspace.CurrentCamera
	if camera and model == Players.LocalPlayer.Character then
		local v = cf:VectorToObjectSpace(camera.CFrame.LookVector)
		lookAngles = { math.deg(math.atan2(-v.X, -v.Z)), math.deg(math.asin(math.clamp(v.Y, -1, 1))) }
	end
	local actionAt = model:GetAttribute("VaelthornActionAt")
	local life, arms, weight = CharacterLife.step(state, {
		now = now,
		dt = dt,
		forward = flat:Dot(facing),
		speed = flat.Magnitude,
		yaw = math.atan2(-facing.X, -facing.Z),
		vertical = velocity.Y,
		-- (a film figure's root is anchored and moved by hand: it always stands on the ground, client/Film/Stage)
		grounded = root.Anchored or humanoid.FloorMaterial ~= Enum.Material.Air,
		free = free,
		fightAgo = if type(actionAt) == "number" then now - actionAt else nil,
		busy = busy,
		look = lookAngles,
	}, CharacterLife.familyOf(weapon))
	-- 2026-12-25: the stance keeps what the left hand carries: the shield before the body, a book or an orb on the fist
	local off = offhand and WeaponLooks.restOf(offhand)
	if arms and off then
		for joint, a in (if off == "shield" then CharacterLife.SHIELD else WeaponLooks.REST_POSES[off]) :: any do
			arms[joint] = a
		end
	end
	return life, arms, weight
end

-- Owner's review 2026-12-08 (the head bowed at idle): the neck pitch the playing locomotion clips give back
-- (Data/Locomotion.neckPitch) by their weights, read a few times a second and eased so a blend never snaps the head.
type NeckFix = { at: number, target: number, value: number }
local neckFixes: { [Model]: NeckFix } = setmetatable({}, { __mode = "k" }) :: any
local NECK_FIX_EVERY = 0.15
local NECK_FIX_RATE = 8
-- by the clip's number (an AnimationId may read rbxassetid://<n> or an asset URL ending in it)
local neckPitchById: { [string]: number } = {}
for id, degrees in Locomotion.neckPitch do
	local number = string.match(id, "(%d+)%D*$")
	if number then
		neckPitchById[number] = degrees
	end
end

local function neckFixOf(model: Model, now: number, dt: number): number
	local fix = neckFixes[model]
	if not fix then
		fix = { at = -math.huge, target = 0, value = 0 }
		neckFixes[model] = fix
	end
	if now - fix.at >= NECK_FIX_EVERY then
		fix.at = now
		local target = 0
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
		if animator then
			for _, track in animator:GetPlayingAnimationTracks() do
				local animation = track.Animation
				local number = animation and string.match(animation.AnimationId, "(%d+)%D*$")
				local degrees = number and neckPitchById[number]
				if degrees then
					target += degrees * track.WeightCurrent
				end
			end
		end
		fix.target = target
	end
	fix.value += (fix.target - fix.value) * math.min(1, NECK_FIX_RATE * dt)
	return fix.value
end

local function poseCharacter(model: Model, rig: Rig, now: number, ride: AttackPose.Pose?, dt: number)
	-- A skill motion owns its joints; the basic attack the rest of the arms (S28).
	local skillPose: AttackPose.Pose? = nil
	local skillWeight = 0
	local skillClip = false
	local play = skills[model]
	local hold = labHeld[model] -- S110: AnimLab holds this model at a fixed motion time
	local weapon, offhand = heldType(model, "VaelthornWeapon"), heldType(model, "VaelthornOffhand")
	local wrist = if rig.r6 then nil else HandFit.joint(weapon)
	local line: HandFit.Line? = nil -- what the motion now playing was written for (nil: the weapon's own)
	if play then
		local clip = play.clip
		if clip then
			-- S113: a real clip owns the arms while its track plays
			if hold then
				holdClip(clip, hold)
			end
			if play.emote and not hold and emoteClipOver(play, clip, now) then
				-- 2026-11-01: an emote clip blends out into the idle (nothing poses the joints meanwhile)
				clip.stop(play.fadeOut)
				skills[model] = nil
			elseif clip.track.IsPlaying then
				skillClip = true
			elseif not hold then
				skills[model] = nil
			end
		else
			local t = hold or (play.frozenAt or now) - play.start
			local p, w, done = SkillPose.sample(play.motion, t, { from = play.from, loopUntil = play.loopUntil })
			if done then
				if not hold then
					skills[model] = nil
				end
			else
				skillPose, skillWeight = p, w
				play.pose = p
			end
		end
	end
	local attack = attacks[model]
	-- owner 2026-12-10: the fishing rod's poses play like a skill motion while nothing else does
	if not play and not attack and not hold then
		local fish, w = fishPoseOf(model, now)
		if fish then
			skillPose, skillWeight = fish :: any, w
			wrist = nil -- the rod is in the hand
		end
	end
	local pose: AttackPose.Pose? = nil
	local weight = 0
	local attackClip = false
	if attack then
		local clip = attack.clip
		if clip then
			if hold then
				holdClip(clip, hold)
			end
			if clip.track.IsPlaying then
				attackClip = true
			elseif not hold then
				attacks[model] = nil
			end
		else
			local t = hold or (attack.frozenAt or now) - attack.start
			local p, phase, w = AttackPose.sample(attack.motion, t, attack.interval, attack.from, attack.step)
			if phase == "rest" then
				if not hold then
					attacks[model] = nil
				end
			else
				pose, weight = p, w
				attack.pose = p
			end
		end
	end
	-- S113: the hit reaction leans away from the blow (AnimLab: sampled at the held time)
	local flinch = flinches[model]
	local flinchPose: AttackPose.Pose? = nil
	if flinch then
		local t = hold or (now - flinch.at)
		if t >= AttackMotions.FLINCH.seconds then
			if not hold then
				flinches[model] = nil
			end
		else
			flinchPose = AttackPose.flinch(flinch.push, flinch.strength, t)
		end
	end
	local busy = pose ~= nil or skillPose ~= nil or attackClip or skillClip
	-- 2026-12-07: the living layer (lean, bank, landing, combat stance, head; Logic/CharacterLife)
	local life, stanceArms, stanceWeight = lifeOf(model, now, dt, busy, ride, hold, weapon, offhand)
	-- the idle clip's bowed head lifted back (Data/Locomotion.neckPitch)
	local neckFix = if hold then 0 else neckFixOf(model, now, dt)
	if math.abs(neckFix) > 0.2 then
		local pose: CharacterLife.Pose = life or {}
		local neck = pose.neck
		if neck then
			neck[1] += neckFix
		else
			pose.neck = { neckFix, 0, 0, 0 }
		end
		life = pose
	end
	-- owner 2026-12-07: the whole body takes part in a basic attack (anticipation, lunge; Logic/AttackBody)
	if attack and pose and not ride then
		local t = hold or (attack.frozenAt or now) - attack.start
		local hrp = model:FindFirstChild("HumanoidRootPart")
		local v = if hrp and hrp:IsA("BasePart") then hrp.AssemblyLinearVelocity else Vector3.zero
		local share = AttackBody.scale(Vector3.new(v.X, 0, v.Z).Magnitude)
		local timing = AttackPose.timing(attack.motion, attack.interval, attack.step)
		life = AttackBody.add(life, AttackBody.pose(attack.motion, attack.step or 1, t, timing, share))
	end
	-- 2026-12-07: a held weapon's rest grip while nothing else poses the arm (blended in after a motion ends); the
	-- combat stance's arms blend over it (or stand alone, unarmed)
	-- (2026-12-22: under a skill too: the grip fades out of the skill's arm and back in, SkillPose.withGrip)
	local casting = play ~= nil and not play.emote and skillPose ~= nil and pose == nil and not skillClip
	-- (2026-12-25: and under a basic attack; the off-hand stays where it was meanwhile, the blow is the other arm's)
	local striking = attack ~= nil and pose ~= nil and skillPose == nil
	local grip = if hold or (busy and not casting and not striking) then nil else restPoseOf(model, weapon, offhand)
	local guard = striking and grip ~= nil and offhand ~= nil and WeaponLooks.restOf(offhand) ~= nil
	local rest = grip
	if stanceArms and stanceWeight > 0 and (grip or not busy) and not hold then
		rest = if grip then CharacterLife.blend(grip, stanceArms, stanceWeight) else stanceArms
	end
	local restWeight = 0
	if rest then
		restWeight = math.min(1, (restWeights[model] or 0) + dt / REST_BLEND)
		restWeights[model] = restWeight
		if not grip then
			restWeight = math.min(restWeight, stanceWeight)
		end
	else
		restWeights[model] = nil
	end
	if not busy and not flinchPose and not ride and not rest and not life then
		release(rig)
		return
	end
	if casting and play then
		local def = if play.skill then Skills.get(play.skill) else nil
		line = HandFit.skillLine(def and def.class)
	elseif striking and attack then
		line = HandFit.attackLine(attack.motion)
	end
	if grip and rest and (casting or striking) then
		local held = if weapon then HandFit.restIn(rest, weapon, line) else rest
		if casting and skillPose then
			skillPose = SkillPose.withGrip(skillPose, skillWeight, held :: any, restWeight)
		elseif pose and attack then
			-- the first blow winds up from the grip itself, not from hanging arms; only its share of the joints ramps
			local t = (attack.frozenAt or now) - attack.start
			local ramp = AttackPose.timing(attack.motion, attack.interval, attack.step).windup * 0.3
			if attack.fromGrip and t < ramp then
				weight = math.clamp(t / ramp, 0, 1)
			else
				pose = SkillPose.withGrip(pose, weight, held :: any, restWeight)
			end
			if not attack.from and restWeight >= 1 and t < ramp then
				attack.from, attack.fromGrip = held :: any, true
			end
		end
	end
	-- 2026-12-22: a cast on the run leaves the legs and the root to the walk (Motion.run)
	local legShare = 1
	if casting and play and play.motion.run then
		local hrp = model:FindFirstChild("HumanoidRootPart")
		local v = if hrp and hrp:IsA("BasePart") then hrp.AssemblyLinearVelocity else Vector3.zero
		legShare = 1 - math.clamp(Vector3.new(v.X, 0, v.Z).Magnitude / RUN_LEGS_SPEED, 0, 1)
	end
	local wristOwn = 0 -- how much of the weapon's wrist is posed
	for joint, ref in rig.joints do
		local fromRest = if rest then rest[joint] else nil
		local fromSkill = skillPose and skillPose[joint]
		if fromSkill and legShare < 1 and LEG_JOINTS[joint] then
			if legShare <= 0 then
				fromSkill = nil
			else
				local scaled = table.create(#fromSkill, 0)
				for i, x in fromSkill do
					scaled[i] = x * legShare
				end
				fromSkill = scaled
			end
		end
		-- the living layer adds to whatever else poses the joint (never under a skill's own motion of it)
		local lifeA = if life and not fromSkill then life[joint] else nil
		-- S96: the rider's legs and body lift (a skill dismounts, so the two meet only for a frame)
		local fromRide = if ride and not fromSkill and table.find(RiderPose.JOINTS, joint) then ride[joint] else nil
		local kept = guard and LEFT_ARM[joint] == true and fromRest ~= nil
		local a = fromSkill or fromRide or (if pose and not kept then pose[joint] else nil)
		local isAttackJoint = table.find(ATTACK_JOINTS, joint) ~= nil
		-- the flinch of this joint: the waist always, the shoulders only while nothing else poses the arms
		local f = flinchPose and flinchPose[joint]
		if f and joint ~= "waist" and busy then
			f = nil
		end
		local own: number
		if fromSkill then
			own = if joint == "waist" then skillWeight * 0.85 else skillWeight
			if fromRest then
				own += (1 - skillWeight) * restWeight * (RestShare[joint] or 1)
			elseif LEG_JOINTS[joint] then
				own *= legShare
			end
		elseif fromRide then
			own = 1
		elseif isAttackJoint and pose and not kept then
			own = if joint == "waist" then weight * 0.6 else weight
			if fromRest then
				own += (1 - weight) * restWeight * (RestShare[joint] or 1)
			end
		elseif fromRest then
			a = fromRest
			own = restWeight * (RestShare[joint] or 1)
		elseif f or lifeA then
			own = 0 -- on top of the default animation (or of a clip)
		else
			if rest or life then
				releaseJoint(ref) -- a joint the last motion left behind
			end
			continue -- not moved by anything now (legs and root outside skill motions; arms under a clip)
		end
		if (attackClip or skillClip) and isAttackJoint and not fromSkill and not f and not lifeA then
			continue -- S113: the clip's track poses these joints
		end
		local resting = fromRest ~= nil and a == fromRest
		if joint == wrist and weapon then
			-- the hand sits round the handle, the weapon points where the pose says (Logic/HandFit)
			wristOwn = own
			a = if resting then HandFit.wrist(weapon, a) else HandFit.wrist(weapon, a, own, line)
		end
		local q = if a then jointTransform(joint, a, ref, rig.r6, skillPose or pose) else CFrame.identity
		if resting and restWeight < 1 then
			q = CFrame.new():Lerp(q, restWeight)
		end
		if f then
			q = jointTransform(joint, f, ref, rig.r6, nil) * q
		end
		if lifeA then
			q = q * jointTransform(joint, lifeA, ref, rig.r6, nil)
		end
		local motor = ref.motor
		local anim = motor.Transform
		if written[motor] and anim == written[motor] then
			-- The Animator did not touch this joint since our last write: start from its own value again.
			anim = under[motor] or CFrame.identity
		end
		under[motor] = anim
		local final = anim:Lerp(CFrame.identity, own) * q
		motor.Transform = final
		written[motor] = final
	end
	if weapon and wristOwn > 0 and not (attackClip or skillClip) then
		-- (an emote keeps its own arms; a hand with a shield or a book in it does not leave it for the handle: only
		-- /weaponpreview gives a two-handed weapon an off-hand)
		local mount = WeaponLooks.MOUNTS[weapon]
		local carried = offhand ~= nil and WeaponLooks.restOf(offhand) ~= nil
		if mount and mount.second and not carried and not (play and play.emote) then
			holdWithBoth(model, rig, weapon, wristOwn, skillWeight)
		end
	end
end

-- S96: characters posed as riders last frame (released once when they dismount).
local riders: { [Model]: boolean } = {}

local function dropClips(model: Model)
	local attack = attacks[model]
	if attack and attack.clip then
		attack.clip.stop(0.1)
	end
	local play = skills[model]
	if play and play.clip then
		play.clip.stop(0.1)
	end
end

local function stepCharacters(dt: number)
	local camera = Workspace.CurrentCamera
	local eye = if camera then camera.CFrame.Position else Vector3.zero
	local now = os.clock()
	local active: { [Model]: boolean } = {}
	for model in attacks do
		active[model] = true
	end
	-- 2026-12-07: characters holding a weapon (the rest grip) and those that just put it away (released once)
	for model in restWeights do
		active[model] = true
	end
	-- 2026-12-07: every player character (the living layer), not only those holding a weapon
	for _, player in Players:GetPlayers() do
		local model = player.Character
		if model and rigOf(model) then
			active[model] = true
		end
	end
	-- PROMO-AKTORZY 2026-12-15: the film actors (Admin/FilmActors) live like player characters
	for _, item in CollectionService:GetTagged(FilmShots.ACTOR_TAG) do
		if item:IsA("Model") and rigOf(item) then
			active[item] = true
		end
	end
	-- S96: riders (the mount's parent) and riders who just dismounted
	for mount in mounts do
		local rider = mount.Parent
		if rider and rider:IsA("Model") and rigOf(rider) then
			active[rider] = true
		end
	end
	for model in riders do
		active[model] = true
	end
	for model in flinches do
		active[model] = true
	end
	for model in skills do
		active[model] = true
	end
	for model in active do
		local rig = rigs[model]
		local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not rig or not model.Parent or not root then
			attacks[model] = nil
			flinches[model] = nil
			skills[model] = nil
			riders[model] = nil
			restWeights[model] = nil
			fishStates[model] = nil
		elseif
			model:GetAttribute("VaelthornPreview") ~= true and (root.Position - eye).Magnitude > Config.EffectRadius
		then
			dropClips(model)
			attacks[model] = nil
			flinches[model] = nil
			skills[model] = nil
			riders[model] = nil
			restWeights[model] = nil
			lifeStates[model] = nil
			fishStates[model] = nil
			release(rig)
		else
			local ride = riderPose(model)
			if ride then
				riders[model] = true
			else
				riders[model] = nil
			end
			poseCharacter(model, rig, now, ride, dt)
		end
	end
end

-- Whether a character is near enough to animate (Config.EffectRadius; AnimLab and preview copies always).
local function nearCamera(model: Model): boolean
	if model:GetAttribute("VaelthornPreview") == true then
		return true
	end
	local camera = Workspace.CurrentCamera
	local root = model:FindFirstChild("HumanoidRootPart")
	if not camera or not root or not root:IsA("BasePart") then
		return false
	end
	return (root.Position - camera.CFrame.Position).Magnitude <= Config.EffectRadius
end

-- Plays the basic attack of `weaponType` (Items type, nil = fists) on a character. A running attack is
-- interrupted smoothly (the new one starts from the pose the old one had reached). Returns the timing (when
-- the blow lands / the shot leaves) even when the character is too far away to animate, and whether a real clip
-- plays. S113: the combo step follows the previous attack within AttackMotions.COMBO_WINDOW (`step` forces one,
-- AnimLab); `onHit` runs exactly once at the server's hit time: the clip's "Hit" marker, else Vfx/Clock after
-- timing.hitAt (AnimLab freezes it). A step's hitstop holds the pose there for a moment.
function AnimationController.Attack(
	model: Model,
	weaponType: string?,
	interval: number?,
	onHit: (() -> ())?,
	step: number?
): (AttackPose.Timing, boolean)
	local motion = AttackPose.motionFor(weaponType)
	local now = os.clock()
	model:SetAttribute("VaelthornActionAt", now) -- W08: Animate keeps the idle variants off in combat (local only)
	local count = AttackPose.stepCount(motion, weaponType)
	local chosen = step or AttackPose.nextStep(combos[model], motion, now, count)
	combos[model] = { motion = motion, step = chosen, at = now }
	local timing = AttackPose.timing(motion, interval, chosen)
	local stepDef = AttackPose.step(motion, chosen)
	local rig = rigOf(model)
	local running = attacks[model]
	if running and running.clip then
		running.clip.stop(0.08)
	end
	-- S123: an attack ends an emote (the joints go straight to the attack pose)
	local gesture = skills[model]
	if gesture and gesture.emote then
		if gesture.clip then
			gesture.clip.stop(0.08)
		end
		skills[model] = nil
	end
	local play: CharacterClips.Play? = nil
	if rig and not rig.r6 and nearCamera(model) then
		local clip = ClipFit.attackClip(weaponType, chosen)
		if clip then
			play = CharacterClips.play(model, clip, timing.hitAt, Enum.AnimationPriority.Action, onHit)
		end
	end
	if rig then
		attacks[model] = {
			motion = motion,
			step = chosen,
			start = now,
			interval = interval,
			from = if running and not running.clip then running.pose else nil,
			pose = nil,
			frozenAt = nil,
			clip = play,
		}
	end
	if not play then
		local hitstop = stepDef.hitstop
		Clock.after(timing.hitAt, function()
			if hitstop and rig and attacks[model] and attacks[model].start == now then
				AnimationController.Hitstop(model, hitstop)
			end
			if onHit then
				onHit()
			end
		end)
	end
	return timing, play ~= nil
end

-- Plays a skill's motion on a character (S28). `loopUntil`: seconds a channel lasts (its loop repeats till then).
-- Returns the motion (nil when the skill has none) so callers can time effects on its events. S113: a skill with a
-- real clip (SkillMotions `clip`, never with `loop`) plays it when it loaded, fitted to SkillMotions.hitDelay.
-- S114: `ctx` (waves `hits` and walking `move` of the cast event) and the family of the model's weapon (attribute
-- "WeaponType" of VaelthornWeapon, AttackMotions.byWeapon) pick a variant (SkillPose.pick); the returned motion is the
-- one that plays. A clip plays only when no variant was picked (a variant is always procedural).
function AnimationController.Skill(
	model: Model,
	skillId: string,
	loopUntil: number?,
	ctx: { hits: number?, move: boolean? }?
): SkillMotions.Motion?
	local base = SkillMotions.get(skillId)
	if not base then
		return nil
	end
	model:SetAttribute("VaelthornActionAt", os.clock()) -- W08
	local motion = base
	if base.variants then
		local weapon = model:FindFirstChild("VaelthornWeapon")
		local weaponType = if weapon then weapon:GetAttribute("WeaponType") else nil
		motion = SkillPose.pick(base, {
			weapon = if type(weaponType) == "string" then AttackMotions.byWeapon[weaponType] else nil,
			hits = ctx and ctx.hits,
			move = ctx and ctx.move,
		})
	end
	if monsters[model] then
		AnimationController.MonsterAttack(model, nil, true)
		return motion
	end
	local rig = rigOf(model)
	if not rig then
		return motion
	end
	local running = skills[model]
	local attack = attacks[model]
	if running and running.clip then
		running.clip.stop(0.08)
	end
	if attack and attack.clip then
		attack.clip.stop(0.08)
	end
	local play: CharacterClips.Play? = nil
	local clip = if motion == base then motion.clip else nil
	if clip and not motion.loop and not rig.r6 and nearCamera(model) then
		play = CharacterClips.play(
			model,
			ClipFit.normalize(clip),
			SkillMotions.hitDelay(skillId),
			Enum.AnimationPriority.Action2,
			nil
		)
	end
	-- A skill takes over from the basic attack, starting from the pose it reached.
	attacks[model] = nil
	skills[model] = {
		motion = motion,
		start = os.clock(),
		loopUntil = loopUntil,
		from = if running and not running.clip
			then running.pose
			elseif attack and not attack.clip then attack.pose
			else nil,
		pose = nil,
		frozenUntil = 0,
		frozenAt = nil,
		clip = play,
		skill = skillId,
	}
	return motion
end

-- Stops a skill motion at once (stun, death, interrupted channel); the joints go back to the default animation.
function AnimationController.StopSkill(model: Model)
	local play = skills[model]
	if play then
		if play.clip then
			play.clip.stop(0.1)
		end
		skills[model] = nil
		local rig = rigs[model]
		if rig then
			release(rig)
		end
	end
end

-- S123: plays an emote (Data/Emotes) on a character through the skill motion path, with a lower priority: a running
-- skill motion skips it (false), an attack or a skill replaces it. A looping emote holds for Emotes.MAX_SECONDS unless
-- EndEmote ends it earlier (the character moved). Characters too far away do not animate (like skills).
-- 2026-11-01: an emote with a clip (Logic/EmoteClip) plays the clip when its track has loaded on this character, the
-- rig is R15, the character is near and stands still (EmoteClip.useClip); otherwise the motion, as before.
function AnimationController.Emote(model: Model, emoteId: string): boolean
	local emote = Emotes.get(emoteId)
	if not emote or monsters[model] then
		return false
	end
	local rig = rigOf(model)
	if not rig then
		return false
	end
	local running = skills[model]
	if running and not running.emote then
		return false
	end
	if running and running.clip then
		running.clip.stop(0.1)
	end
	local attack = attacks[model]
	if attack and attack.clip then
		attack.clip.stop(0.08)
	end
	attacks[model] = nil
	local plan = EmoteClip.plan(emote)
	local play: CharacterClips.Play? = nil
	if plan then
		local root = model:FindFirstChild("HumanoidRootPart")
		local v = if root and root:IsA("BasePart") then root.AssemblyLinearVelocity else Vector3.zero
		if
			EmoteClip.useClip(
				plan,
				{ r15 = not rig.r6, near = nearCamera(model), moving = EmoteClip.moving(v.X, v.Y, v.Z) }
			)
		then
			play = CharacterClips.gesture(model, plan.id, Enum.AnimationPriority.Action, plan.looped, plan.fadeIn)
		end
	end
	skills[model] = {
		motion = emote.motion,
		start = os.clock(),
		loopUntil = if emote.motion.loop then Emotes.MAX_SECONDS else nil,
		from = if running and not running.clip
			then running.pose
			elseif attack and not attack.clip then attack.pose
			else nil,
		pose = nil,
		frozenUntil = 0,
		frozenAt = nil,
		clip = play,
		emote = true,
		fadeOut = if play and plan then plan.fadeOut else nil,
	}
	return true
end

-- 2026-11-01: loads the emote clips' tracks on a character's Animator ahead of its first emote (EmoteController, for
-- every player's character), so even the first one plays the clip.
function AnimationController.WarmEmotes(model: Model)
	CharacterClips.warm(model, EMOTE_CLIPS)
end

-- S123: whether `model` is playing an emote now.
function AnimationController.IsEmoting(model: Model): boolean
	local play = skills[model]
	return play ~= nil and play.emote == true
end

-- S123: a looping emote ends now (the motion runs out of its loop and recovers); a short one is left to finish.
-- 2026-11-01: an emote clip blends out now, short or looping (Roblox's own emotes end when the character moves; the
-- clip poses the whole body, the walk takes over).
function AnimationController.EndEmote(model: Model)
	local play = skills[model]
	if play and play.emote then
		if play.clip then
			play.clip.stop(play.fadeOut)
			skills[model] = nil
			return
		end
		local loop = play.motion.loop
		if loop then
			play.loopUntil = math.max(os.clock() - play.start, loop.to)
		end
	end
end

-- S123: stops an emote at once (a new model, the server cleared it); never a skill motion.
function AnimationController.StopEmote(model: Model)
	local play = skills[model]
	if play and play.emote then
		AnimationController.StopSkill(model)
	end
end

-- 2026-12-15 (gathering, Logic/GatherPose): plays `motion` on a character like an emote (a skill motion skips it,
-- an attack or a skill replaces it, StopEmote ends it); false when it could not start.
function AnimationController.Gesture(model: Model, motion: SkillMotions.Motion): boolean
	if monsters[model] or not rigOf(model) then
		return false
	end
	local running = skills[model]
	if running and not running.emote then
		return false
	end
	if running and running.clip then
		running.clip.stop(0.1)
	end
	local attack = attacks[model]
	if attack and attack.clip then
		attack.clip.stop(0.08)
	end
	attacks[model] = nil
	skills[model] = {
		motion = motion,
		start = os.clock(),
		loopUntil = nil,
		from = if running and not running.clip
			then running.pose
			elseif attack and not attack.clip then attack.pose
			else nil,
		pose = nil,
		frozenUntil = 0,
		frozenAt = nil,
		clip = nil,
		emote = true,
	}
	return true
end

-- Hitstop (S28): the skill motion of `model` (and a monster's body, 2026-12-23) stands still for `seconds`. S113: also the basic
-- attack (its pose, or its clip's track) and a skill's clip.
function AnimationController.Hitstop(model: Model, seconds: number)
	-- W01: the "Hit feel" option (settings.shake 0..1.5) also scales the hitstop; 0 = none. walka-B: never shorter than
	-- Data/HitFx.minFrames frames of this device (Logic/HitFeel), so a phone at 30 frames a second sees it.
	seconds = HitFeel.scaleHitstop(seconds, HitFeel.feel(State.Get({ "account", "settings", "shake" })), frameSeconds)
	if seconds <= 0 then
		return
	end
	local play = skills[model]
	local now = os.clock()
	if play and not play.frozenAt then
		play.frozenAt = now
		local clip = play.clip
		if clip then
			clip.track:AdjustSpeed(0)
		end
		task.delay(seconds, function()
			if skills[model] == play and play.frozenAt then
				play.start += os.clock() - (play.frozenAt :: number)
				play.frozenAt = nil
				if clip and labHeld[model] == nil then
					clip.track:AdjustSpeed(clip.speed)
				end
			end
		end)
	end
	local attack = attacks[model]
	if attack and not attack.frozenAt and not play then
		attack.frozenAt = now
		local clip = attack.clip
		if clip then
			clip.track:AdjustSpeed(0)
		end
		task.delay(seconds, function()
			if attacks[model] == attack and attack.frozenAt then
				attack.start += os.clock() - (attack.frozenAt :: number)
				attack.frozenAt = nil
				if clip and labHeld[model] == nil then
					clip.track:AdjustSpeed(clip.speed)
				end
			end
		end)
	end
	local s = monsters[model]
	if s then
		local clock = Clock.now()
		if trackClips(s) then
			-- S117 (D3): a telegraphed gather never moves (the server deals its damage on time); a basic attack does
			if not (s.charged and clock - s.attackStart < s.attackWindup) then
				s.attackStart += seconds
			end
			s.hitAt = clock
			return
		end
		-- 2026-12-23: the body really stands in its pose, then goes on from it. Never a boss, never a telegraphed gather
		-- (the whole channel), never after its death. A blow still to land keeps its time (the pose catches up), so only
		-- what comes after a blow moves by the stop.
		local landed = clock - s.attackStart >= s.attackWindup
		local gathering = s.charged and clock - s.attackStart < s.attackWindup + s.hold
		if isBoss(s) or gathering or s.deadAt or model:GetAttribute("Dead") == true then
			return
		end
		local untilAt = math.max(s.holdUntil, clock + seconds)
		local added = untilAt - math.max(s.holdUntil, clock)
		s.holdUntil = untilAt
		if landed then
			local clips = s.clips
			if clips and clips.attackAt == s.attackStart then
				clips.attackAt = s.attackStart + added -- (the bone clip goes on, it does not start again)
			end
			s.attackStart += added
		end
		-- (a keyed action keeps its `start`: the motions and Vfx/MotionFx know an action by it, a moved one would play its
		-- effects again; its follow-through catches up)
	end
end

-- 2026-12-23: the caster of the skill `skillId` stands still with its blow for `seconds`: once a cast, and only in a
-- motion that strikes (`hit`; a shot or a spell let go at `release` lands when he already does something else).
function AnimationController.CasterStop(model: Model, skillId: string, seconds: number)
	local play = skills[model]
	if seconds <= 0 or not play or play.skill ~= skillId or play.stopped or not play.motion.hit then
		return
	end
	play.stopped = true
	AnimationController.Hitstop(model, seconds)
end

-- The device's frame time, smoothed (Logic/HitFeel.hitstop: a stop is never shorter than two of its frames).
function AnimationController.FrameSeconds(): number
	return frameSeconds
end

-- A short lean of the upper body away from the blow when a character is hit (S113): `from` is the attacker's
-- position (nil: pushed straight back), `crit` a stronger lean (AttackPose.flinch).
function AnimationController.CharacterHit(model: Model, from: Vector3?, crit: boolean?)
	if not rigOf(model) then
		return
	end
	-- 2026-12-07: a hit raises the combat stance too (Logic/CharacterLife; W08 Animate reads the same attribute)
	model:SetAttribute("VaelthornActionAt", os.clock())
	local push = { x = 0, z = 1 }
	local root = model:FindFirstChild("HumanoidRootPart")
	if from and root and root:IsA("BasePart") then
		local world = root.Position - from
		local flat = Vector3.new(world.X, 0, world.Z)
		if flat.Magnitude > 0.05 then
			local localDir = root.CFrame:VectorToObjectSpace(flat.Unit)
			local planar = Vector3.new(localDir.X, 0, localDir.Z)
			if planar.Magnitude > 0.05 then
				planar = planar.Unit
				push = { x = planar.X, z = planar.Z }
			end
		end
	end
	flinches[model] = { at = os.clock(), push = push, strength = AttackPose.flinchStrength(crit) }
end

-- S110 AnimLab: holds the attack and the skill motion of a preview model (attribute VaelthornPreview) at `t` seconds
-- from their start, also past their end; nil lets them play on from there (their start moves by the time held).
-- S113: a clip track is held through its TimePosition, a flinch at the same t.
function AnimationController.LabHold(model: Model, t: number?)
	if model:GetAttribute("VaelthornPreview") ~= true then
		if not labWarned then
			labWarned = true
			warn("[AnimationController] LabHold works only on preview models (VaelthornPreview)")
		end
		return
	end
	if t then
		labHeld[model] = math.max(0, t)
		rigOf(model)
		return
	end
	local held = labHeld[model]
	labHeld[model] = nil
	if held then
		local now = os.clock()
		local attack = attacks[model]
		if attack then
			attack.start = now - held
			attack.frozenAt = nil
			if attack.clip then
				holdClip(attack.clip, nil)
			end
		end
		local play = skills[model]
		if play then
			play.start = now - held
			play.frozenAt = nil
			if play.clip then
				holdClip(play.clip, nil)
			end
		end
		local flinch = flinches[model]
		if flinch then
			flinch.at = now - held
		end
	end
end

-- S110 AnimLab: drops every motion of a preview model and gives its joints back to the default animation.
function AnimationController.LabClear(model: Model)
	dropClips(model)
	labHeld[model] = nil
	attacks[model] = nil
	skills[model] = nil
	flinches[model] = nil
	local rig = rigs[model]
	if rig then
		release(rig)
	end
end

-- S113 AnimLab: forgets a model's combo, so its next attack is step 1.
function AnimationController.ResetCombo(model: Model)
	combos[model] = nil
end

-- Motion names (for /anim).
AnimationController.MOTIONS = AttackMotions.byWeapon

-- Monsters animated right now (/lookstats).
function AnimationController.AnimatedCount(): number
	local n = 0
	for _ in animated do
		n += 1
	end
	return n
end

function AnimationController.Init(registry: any)
	MonsterView = registry.Get("MonsterViewController")
end

function AnimationController.Start()
	-- S113: an Animation object for every clip id in the data (none until the owner adds clips)
	local skillClips: { [string]: ClipFit.Clip } = {}
	for id, m in SkillMotions.motions do
		if m.clip then
			skillClips[id] = m.clip
		end
	end
	CharacterClips.preload(ClipFit.allIds(skillClips))
	-- 2026-11-01: the emote clips (Roblox's R15 emotes; a failure falls back to the motion without a warning)
	CharacterClips.preload(EMOTE_CLIPS, true)
	MonsterView.Changed:Connect(function(model: Model)
		if monsters[model] then
			refresh(model)
		else
			track(model)
		end
	end)
	MonsterView.OnBossClone(ghostOf)
	RunService.PreSimulation:Connect(function(dt: number)
		step(dt)
		stepMounts(dt)
		stepCharacters(dt)
	end)
	RunService.PreRender:Connect(renderStep)
	-- S96: mounts arrive with their rider (one frame lets the attributes settle)
	for _, instance in CollectionService:GetTagged(MOUNT_TAG) do
		trackMount(instance)
	end
	CollectionService:GetInstanceAddedSignal(MOUNT_TAG):Connect(function(instance)
		task.defer(trackMount, instance)
	end)
	CollectionService:GetInstanceRemovedSignal(MOUNT_TAG):Connect(function(instance)
		mounts[instance :: Model] = nil
	end)
	local folder = Workspace:WaitForChild("Monsters", Config.FolderWait)
	if not folder then
		return
	end
	for _, child in folder:GetChildren() do
		track(child)
	end
	folder.ChildAdded:Connect(function(child)
		-- Atomic streaming delivers the whole model at once; one frame lets attributes settle.
		task.defer(track, child)
	end)
	folder.ChildRemoved:Connect(function(child)
		if child:IsA("Model") then
			untrack(child)
		end
	end)
end

return AnimationController
