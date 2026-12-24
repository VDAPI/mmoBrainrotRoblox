--!strict
-- Skill visuals (S05, rebuilt in S28). The server sends "SkillFx" to players within 120 studs of the caster:
--   v = "cast"  when the skill starts: every client plays the caster's animation (Data/SkillMotions) and the cast
--               pieces (SkillVfx castFx); the local caster also holds still for `lock` motions
--   no `v`      the impact (after the motion's hit time): pieces from Data/SkillVfx sized by the event
--               { s, c, t?, p?, cf?, r?, a?, l?, w?, d?, n?, path?, from? }
--   v = arc / lightningBurst / meteorImpact / trapSet / trapTrigger / lingering / pierce / splitImpact / echo /
--       splash / stunBurst / pull / fizzle  — extras of adaptive skills and breakpoints
--   v = aim / aimEnd (S76)  the red aiming line of castTime from the caster to the target / point, and its end
--   v = dieFace (S70)  a face of Fortune's dice on an ally (aura in the face's colour); angelSave (S70) the Guardian
--       Angel's save
--   v = falconStrike / falconDive / falconCircle / falconEnd (S77)  the Scout's falcon (one bird per caster id, kept
--       `d` seconds after each event; Hunter A P4: `b` = 2 the second bird); traps with a `trigger` list play it when they spring (S77)
--   v = detonate (S140) Combustion's blast of the target's burns; phoenixSave (S140) Phoenix Heart's save
--   v = shatter (S141) Shatter breaks a freeze (or a boss's Deep Chill) of the target
--   v = finale (S142) Ball Lightning's last wave bursts (knockback and stun around `p`, radius `r`)
--   v = furyConsume (S74)  the Fury a Warrior spent; impact events with `al` play the entry's `allies`
--       pieces on those allies (guard, shout); War Banner objects (Workspace.Vaelthorn_Banners) are drawn here
--   S80 (ROZWOJ 12.4, 12.5): a beam (Arcane Torrent) loops its motion for the cast event's `d`; each tick (impact with
--       `n`) draws a ray from the weapon's tip, wider every tick; v = beamEnd stops the loop and gives our walk back
--       (channelEnd the same for a channel cut short, fizzle also gives the walk back).
--       `ch` (Arcane Charges spent) grows Arcane Discharge's bolt by the entry's chargeSize; SkillVfx `everyWave`
--       picks the pieces of later waves, `waves` (Cataclysm) gets one event per wave; a pull raises dust. Arcane
--       Charges circle every player who has them (orbs from the "Effects" attribute).
-- Every active skill draws its own look (2026-12-23, docs/zespol/animacje/BRIEF-EFEKTY.md): Data/SkillVfx lists its pieces,
-- Vfx/LmPieces holds their code (client/Vfx/SkillFx/<id>) and hands each one context (Vfx/LmTypes.Ctx). castFx play when
-- the cast starts (following the gathering hand / tip until the release), releaseFx when the shot leaves (a projectile
-- skill's event, else the motion's release / hit), flight is the projectile's own flight, impact plays with the blow. Two
-- shared pieces stay here: the Scout's `falcon` and a trap's `snare`; the shared looks (Vfx/Library) draw the area ring,
-- the events a skill has no `extras` for (breakpoints: Vfx/SgExtra) and world objects (banner, runes). Pooled parts,
-- Config.Vfx.maxActive at once; effects of other players far away and low graphics quality use the simple versions. The
-- bodies stop at the "dmg" event (CombatFxController) and big skills shake the camera of players nearby (setting "Camera
-- shake"). S110: every delay of an effect runs on the effect clock (Vfx/Clock, AnimLab freezes it); only the local
-- movement lock stays on task.delay.
-- S111: the impact (the first wave / tick; a projectile when it leaves) plays the skill's Data/Sfx key through
-- Vfx/SkillSounds and SfxController (Logic/SfxRules.skillKey: SkillVfx.sound, skill.<id>, then the kind's default).
-- S114: what `n` of an impact means comes from Logic/SkillFxWave (a wave only for circleSelf and per-wave circleTarget; the
-- waves of a one-event circleTarget; the target of anything else, so a heal's second target and the chain of Heal 10B
-- play the full set, the chain's ray running from the previous target); coreDelay holds the shake and the sound back,
-- landsAfter waits the event's `d` (Hammer of Heaven; pieces marked `immediate` show at once); the cast event's `w`
-- (waves) and `mv` (walking) and the caster's weapon pick a motion variant (AnimationController.Skill, SkillPose.pick);
-- the cast plays skill.<id>.cast when it has a sound.
-- S115 (Hunter and Mage): a projectile leaves the hand or the weapon's tip (SkillVfx launch) at the server's speed and cap
-- (Offense: 90 studs/s up to Config.Vfx.shotMaxTime; Fireball's orb 140 up to 0.8 from the release); a trap lies on the
-- ground as `snare` until it springs (trapTrigger takes the nearest snare of that caster); the falcon's pieces and
-- skill.falcon.strike play with its strike event, when the server deals the damage; a storm's strikes play the entry's
-- `strike` pieces. Phase sounds skill.<id>.trigger, .wave (later waves, storm strikes) and skill.falcon.strike.
-- Owner 2026-11-10 (skill juice, Data/SkillJuice, Logic/SkillJuice, Vfx/Juice): on top of its own pieces every active
-- skill flares at the hand or the weapon (when the cast starts, a gathered spell when it is let go) with its cast voice
-- skill.<id>.voice (when it has no wind-up sound and the blow does not follow at once), and punches where the blow
-- lands (later waves, further targets and chain links one step lighter; a projectile on arrival with its spell's blow
-- sound skill.impact.<style>; trap triggers, storm strikes, detonations, shatters too). Our own blows kick the camera by
-- their weight (Logic/SkillJuice.ownShake, also projectiles on arrival); others' big skills nearby half as much.
-- Owner 2026-11-10, the juice gives way (Vfx/Juice keeps clear of a reserve of every pool): the first wave of a cast
-- punches fully, a later wave, storm strike or shot only flashes its core and ring; the flare plays after the cast's
-- own pieces. A cast cut short (a fizzle, the caster's death: castTokens) shows no release flare, its gathering goes
-- out without the pop; aimEnd cuts nothing (a shot that leaves sends it too). The punches of one cast landing together
-- (snares, chain links, further targets, a trap's springs) punch once in full, two more keep the beat, the rest only
-- show the skill's own pieces (punchMoments); a storm's opening only keeps the beat, its first strike (per caster and
-- skill: stormsAwaiting) punches in full.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local CameraShake = require(script.Parent.Parent.Vfx.CameraShake)
local Clock = require(script.Parent.Parent.Vfx.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Juice = require(script.Parent.Parent.Vfx.Juice)
local Library = require(script.Parent.Parent.Vfx.Library)
local LmPieces = require(script.Parent.Parent.Vfx.LmPieces)
local SgExtra = require(script.Parent.Parent.Vfx.SgExtra)
local SgVfxPieces = require(ReplicatedStorage.Shared.Data.SgVfxPieces)
local Net = require(ReplicatedStorage.Shared.Net)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local Pool = require(script.Parent.Parent.Vfx.Pool)
local SgKit = require(script.Parent.Parent.Vfx.SgKit)
local WeaponLooks = require(ReplicatedStorage.Shared.Data.WeaponLooks)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillMotions = require(ReplicatedStorage.Shared.Data.SkillMotions)
local SkillSounds = require(script.Parent.Parent.Vfx.SkillSounds)
local Sfx = require(ReplicatedStorage.Shared.Data.Sfx)
local SkillVfx = require(ReplicatedStorage.Shared.Data.SkillVfx)
local SkillFxWave = require(ReplicatedStorage.Shared.Logic.SkillFxWave)
local SkillGeom = require(ReplicatedStorage.Shared.Logic.SkillGeom)
local SkillJuice = require(ReplicatedStorage.Shared.Logic.SkillJuice)
local SkillJuiceData = require(ReplicatedStorage.Shared.Data.SkillJuice)
local Skills = require(ReplicatedStorage.Shared.Logic.Skills)
local State = require(script.Parent.Parent.UI.State)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local VfxController = {
	Name = "VfxController",
	Deps = { "AnimationController", "SfxController" },
}

local AnimationController: any
local SfxController: any
local player = Players.LocalPlayer

local STORM_VIOLET = Color3.fromHex("#B49BFF") -- the storm's violet (SkillFxKit), a chain preview's tint
-- (Studio rounds 11-14, 2026-12-09: the lightning element's yellow read cream in the storm's whites, and its projectile
-- trails and lights stayed yellow round violet bolts) a skill's lightning is drawn in the storm's violet; the element keeps its yellow in the UI (Data/Elements)
local ELEMENT_COLORS: { [string]: Color3 } = {
	fire = Color3.fromHex("#FF7A1A"),
	ice = Color3.fromHex("#9FE0FF"),
	lightning = Color3.fromHex("#9A7DFF"),
	poison = Color3.fromHex("#7ACB3A"),
}
local HOLY = Color3.fromHex("#FFE7A0")
local HEAL = Color3.fromHex("#4FD16B")
-- S70: colours of Fortune's dice faces (looks only; the faces are effects in Data/Skills/Cleric).
local FACE_COLORS: { [string]: Color3 } = {
	blade = Color3.fromHex("#FF8E3C"), -- ember, not red (2026-12-23)
	wind = Color3.fromHex("#9FE0FF"),
	spring = HEAL,
}

-- S76 (ROZWOJ 11.3): the aiming line (red, like the Mark), one per caster id; a new one takes the old one down.
local AIM_COLOR = Color3.fromHex("#E2483A")
local aimLines: { [string]: () -> () } = {}
-- S77: the Scout's falcon, one per caster id; it flies away by itself when events stop coming.
local falcons: { [string]: Library.Falcon } = {}
local PREVIEW_FALCON = "preview" -- falcon key of a preview model without an EntityId (skills window)

-- Camera shake handler (CombatFxController.Shake), set in Init.
local shakeCamera: ((strength: number, toward: Vector3?) -> ())? = nil
-- Local movement lock while our own `lock` motion plays (released by the motion's end).
local lockToken = 0
-- S80: the running lock (humanoid, speed before it, speed it set), so beamEnd can give the walk back at once.
local lockHumanoid: Humanoid? = nil
local lockSpeed = 0
local lockLocked = 0

-- S80: the beam's ray (looks only): width of the first tick and growth per tick; the Arcane Charge orbs' colour.
local BEAM_WIDTH = 0.25
local BEAM_WIDTH_STEP = 0.06
-- Preview (S28/S80): how long a beam / channel preview loops its motion.
local PREVIEW_BEAM_SECONDS = 2
local PREVIEW_CHANNEL_SECONDS = 2.5
-- 2026-12-09: how far ahead a preview without a target lands a ranged skill (studs, at most the skill's range)
local PREVIEW_REACH = 6
-- (Studio review 2026-12-09, round 6: Frost Nova's ring and Fireball's burst spilled out of the skills window's frame)
-- an area drawn in the skills window is at most this many studs across its radius
local PREVIEW_RADIUS = 4.5
local PREVIEW_TRAP = 2.5 -- seconds a trap lies in the window
local PREVIEW_STRIKES = 4 -- strikes of a storm the window shows
local CHARGE_COLOR = Color3.fromHex("#B07CFF")
-- S114: a chained heal's ray runs from the previous target of the same cast: the last target per caster, kept this long
-- (then dropped, so no destroyed model stays referenced).
local CHAIN_MEMORY = 0.5
local CHAIN_STEP = 0.06 -- seconds between two links of a chain (looks only)
local lastTargets: { [string]: { model: Model, at: number } } = {}
-- S115: the snares lying on the ground per caster id (a trapTrigger takes the nearest one away)
type Snare = { at: Vector3, stop: () -> (), ends: number }
local snares: { [string]: { Snare } } = {}
-- S115: the waves (`w`) of each caster's last cast, for impacts that do not carry them (Volley's arrows, Cataclysm's
-- circle); `move` = cast while walking (`mv`)
type CastInfo = { skill: string, w: number }
local castWaves: { [string]: CastInfo } = {}
-- Owner 2026-11-10 (skill juice, review: a skill cast before Meteor Storm's first rock landed replaced the last cast
-- above, so the rock played as a later one): the storms of each caster still waiting for their first strike, per
-- caster and skill (Logic/SkillJuice.stormCast / firstStrike: its full punch; with SkillVfx.leadStrike its sound and
-- shake)
local stormsAwaiting: SkillJuice.Storms = {}
-- Owner 2026-11-10 (skill juice; an aim cut short still burst its release flare at the hands): the cast token of each
-- caster id. A fizzle (an aim cut short by moving, a stun or an interrupt; a windup cut by death or a stun) and the
-- caster's death bump it (cutShort), so what a cast scheduled for its release (the juice flare, the gathering's pop)
-- does nothing once the cast was cut short. aimEnd bumps nothing: a shot that leaves sends it too.
local castTokens: { [string]: number } = {}
-- Owner 2026-11-10 (skill juice, review): the punches each caster's skill is landing now (punch: one in full, a few
-- beats, then none; Logic/SkillJuice.momentPunch forgets a moment once it passed)
local punchMoments: SkillJuice.Moments = {}
-- 2026-12-23: our own signature casts (Data/SkillJuice weight `zoom`) whose blow has not closed the camera in yet (punch)
local zoomsAwaiting: { [string]: boolean } = {}
-- S115: the per-wave event's `d` of Offense.circleTarget (Cataclysm: the rock lands with the wave's damage)
local WAVE_LAND = 0.2

-- Helpers ---------------------------------------------------------------------------------------------------

local function findModel(entityId: string?): Model?
	if not entityId then
		return nil
	end
	if string.sub(entityId, 1, 1) == "p" then
		for _, other in Players:GetPlayers() do
			local character = other.Character
			if character and character:GetAttribute("EntityId") == entityId then
				return character
			end
		end
		return nil
	end
	local monsters = Workspace:FindFirstChild("Monsters")
	if monsters then
		for _, child in monsters:GetChildren() do
			if child:GetAttribute("EntityId") == entityId then
				return child :: Model
			end
		end
	end
	return nil
end

-- Studio sweep 2026-12-09: Preview hands its models over as they are (AnimLab's actor and dummy have no EntityId, the
-- skills window's copy neither), so a preview's target skill, chain and beam land on the model they would hit.
local function modelOf(v: any): Model?
	if typeof(v) == "Instance" then
		return if v:IsA("Model") and v.Parent then v else nil
	end
	return findModel(if type(v) == "string" then v else nil)
end

local centre = Library.centre

-- S80: the tip of a model's weapon (VaelthornTip, EquipmentService), else half a stud above its centre.
local function weaponTip(model: Model): Vector3
	local weapon = model:FindFirstChild("VaelthornWeapon")
	local tip = weapon and weapon:FindFirstChild("VaelthornTip")
	if tip and tip:IsA("Attachment") then
		return tip.WorldPosition
	end
	return centre(model) + Vector3.new(0, 0.5, 0)
end

-- S115: a hand of a model (R15 LeftHand / RightHand), nil when missing.
local function handOf(model: Model, name: string): BasePart?
	local part = model:FindFirstChild(name, true)
	return if part and part:IsA("BasePart") then part else nil
end

-- S115: a point of the caster: "l" / "r" / "both" hands, else (also "weapon") the weapon's tip.
local function pointAt(caster: Model, where: string?): Vector3
	if where == "l" or where == "r" then
		local hand = handOf(caster, if where == "l" then "LeftHand" else "RightHand")
		if hand then
			return hand.Position
		end
	elseif where == "both" then
		local left, right = handOf(caster, "LeftHand"), handOf(caster, "RightHand")
		if left and right then
			return (left.Position + right.Position) / 2
		end
	end
	return weaponTip(caster)
end

-- (Studio review 2026-12-09, round 4: Arcane Torrent's rays all began 2.7 studs behind the caster, at a staff tip held
-- back over the shoulder by the channel's pose) Where a ray toward `toward` leaves the caster: the weapon's tip while it
-- is not behind the body, else the right hand, else in front of the chest.
local BEHIND = -0.3 -- studs along the flat direction to the target

local function rayFrom(model: Model, toward: Vector3): Vector3
	local root = centre(model)
	local flat = Vector3.new(toward.X - root.X, 0, toward.Z - root.Z)
	if flat.Magnitude < 0.05 then
		return weaponTip(model)
	end
	local dir = flat.Unit
	local function ahead(p: Vector3): boolean
		return Vector3.new(p.X - root.X, 0, p.Z - root.Z):Dot(dir) > BEHIND
	end
	local tip = weaponTip(model)
	if ahead(tip) then
		return tip
	end
	local hand = handOf(model, "RightHand")
	if hand and ahead(hand.Position) then
		return hand.Position
	end
	return root + dir * 1.6 + Vector3.new(0, 0.8, 0)
end

-- S115: where a projectile leaves the caster: SkillVfx launch, else the weapon's tip.
local function launchPoint(caster: Model, entry: SkillVfx.Entry?): Vector3
	return pointAt(caster, if entry then entry.launch else nil)
end

-- Pieces that already failed once (lmPiece warns once per name).
local pieceErrors: { [string]: boolean } = {}

-- 2026-12-23: the waves or shots of the cast an event belongs to (LmTypes ctx.waves): said by the cast event itself (`w`; a
-- line's `w` is its width) or by the one event of all the waves (`n`), else remembered from the cast.
local function wavesOf(data: { [string]: any }, skill: SkillData.SkillDef, entry: SkillVfx.Entry): number
	local cast = if type(data.c) == "string" then castWaves[data.c] else nil
	local said = if data.v == "cast" then tonumber(data.w) else nil
	local count = if data.v == nil then SkillFxWave.of(skill.type, entry.waves, tonumber(data.n)).count else nil
	return math.max(1, said or count or (if cast and cast.skill == skill.id then cast.w else nil) or skill.hits or 1)
end

-- W30: plays a registered piece (Vfx/LmPieces) of `phase` with its context; false when no such piece exists.
local function lmPiece(
	name: string,
	phase: string,
	skill: SkillData.SkillDef,
	entry: SkillVfx.Entry,
	data: { [string]: any },
	color: Color3,
	caster: Model?,
	target: Model?,
	simple: boolean,
	extra: { [string]: any }?
): boolean
	local fn = LmPieces.pieces[name]
	if not fn then
		return false
	end
	local x: { [string]: any } = extra or {}
	local scale = (entry.size or 1) + (entry.chargeSize or 0) * (tonumber(data.ch) or 0)
	local ctx: LmPieces.Ctx = {
		name = name,
		phase = phase,
		skill = skill,
		entry = entry,
		data = data,
		color = color,
		simple = simple,
		caster = caster,
		target = target,
		from = x.from,
		at = x.at,
		aim = x.aim,
		frame = x.frame,
		radius = tonumber(data.r) or skill.radius or (6 * scale),
		seconds = x.seconds or tonumber(data.d) or 1,
		scale = scale,
		wave = x.wave or 1,
		waves = wavesOf(data, skill, entry),
		launch = x.launch,
		cancelled = x.cancelled,
	}
	-- owner 2026-12-08 (skill signatures): one piece that fails never takes the rest of the skill's look (or its sound)
	-- with it; reported once per piece
	local ok, err = pcall(fn :: any, ctx)
	if not ok and not pieceErrors[name] then
		pieceErrors[name] = true
		warn(`[VfxController] {name}: {tostring(err)}`)
	end
	return true
end

-- The last walk speed the server set (StatService.applyWalkSpeed), else `fallback`.
local function serverSpeed(humanoid: Humanoid, fallback: number): number
	local value = humanoid:GetAttribute("ServerWalkSpeed")
	return if type(value) == "number" then value else fallback
end

-- S80: gives our walk back now (a beam ended early); a server change of the speed meanwhile is kept.
local function releaseLock()
	local humanoid = lockHumanoid
	lockToken += 1
	lockHumanoid = nil
	if humanoid and humanoid.Parent then
		humanoid.WalkSpeed = serverSpeed(humanoid, lockSpeed)
	end
end

-- The element of this cast: the event's (the weapon's for skills in its element), else the skill's own.
local function elementOf(data: { [string]: any }, skill: SkillData.SkillDef): string?
	return if type(data.el) == "string" then data.el else skill.element
end

local function colorOf(skill: SkillData.SkillDef, entry: SkillVfx.Entry?, element: any): Color3
	local kind = if entry then entry.color else "class"
	if kind == "element" then
		local el = if type(element) == "string" then element else skill.element
		if el and ELEMENT_COLORS[el] then
			return ELEMENT_COLORS[el]
		end
	elseif kind == "holy" then
		return HOLY
	elseif kind == "heal" then
		return HEAL
	elseif string.sub(kind, 1, 1) == "#" then
		return Color3.fromHex(kind)
	end
	if type(element) == "string" and ELEMENT_COLORS[element] then
		return ELEMENT_COLORS[element]
	end
	local class = Classes.get(skill.class)
	return if class then Color3.fromHex(class.color) else Color3.new(1, 1, 1)
end

-- Simple version: low graphics, or another player's effect far from the camera.
local function simpleAt(at: Vector3?, caster: Model?): boolean
	if State.Get({ "account", "settings", "quality" }) == "low" then
		return true
	end
	if caster == player.Character then
		return false
	end
	local camera = Workspace.CurrentCamera
	if not camera or not at then
		return false
	end
	return (camera.CFrame.Position - at).Magnitude > Config.Vfx.simpleBeyond
end

-- Owner 2026-11-10: whether a caster's effect is in the world (not the skills-window preview's ViewportFrame, whose
-- points are viewport coordinates); no caster counts as the world.
local function inWorld(caster: Model?): boolean
	return caster == nil or caster:IsDescendantOf(Workspace)
end

-- A blow of `strength` landing at `at` shakes our camera (Logic/SkillJuice.shakeAt: fading with the distance; our own
-- blows at least ownFloor of it wherever they land, others' half as much). 2026-12-23: it jolts the way the blow goes,
-- from the caster to `at`; a blow round the caster himself has no way of its own (CameraShake: up and down).
local function shakeNear(at: Vector3?, strength: number?, caster: Model?)
	if not strength or strength <= 0 or not shakeCamera or not at or not inWorld(caster) then
		return
	end
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local own = caster ~= nil and caster == character
	local kick = SkillJuice.shakeAt(strength, (root.Position - at).Magnitude, own)
	if kick > 0.01 then
		local way = if caster then Library.flat(at - centre(caster)) else Vector3.zero;
		(shakeCamera :: (number, Vector3?) -> ())(kick, if way.Magnitude > 1.5 then way.Unit else nil)
	end
end

local function casterKey(data: { [string]: any }): string?
	return if type(data.c) == "string" then data.c else nil
end

-- Hunter A P4: the falcon's key: the caster's id, ":2" for the second bird (`b` = 2: the Bow's Falcon beside the
-- permanent falcon, Skills/Companion)
local function birdKey(data: { [string]: any }): string?
	local id = casterKey(data)
	return if id and data.b == 2 then id .. ":2" else id
end

-- Owner 2026-11-10 (skill juice, Vfx/Juice): the shared punch of a skill's blow at `at` (one step lighter when
-- `lighter`; only its core and ring when `later`, a later wave of the same cast): the style and weight of
-- Logic/SkillJuice.plan, steel sparks flying on away from the caster. Owner 2026-11-10 (review: Snarefield's five
-- snares, a chain's links, a heal's further targets, the springs of one trap each punched in full at once): the
-- punches of one caster's skill landing together are one moment (punchMoments, Logic/SkillJuice.momentPunch): one
-- plays in full, the next Config.Vfx.juice.beats only their core and ring, the rest nothing.
local function punch(
	skill: SkillData.SkillDef,
	entry: SkillVfx.Entry?,
	data: { [string]: any },
	at: Vector3?,
	caster: Model?,
	color: Color3,
	simple: boolean,
	lighter: boolean?,
	later: boolean?
)
	if not at or not inWorld(caster) then
		return
	end
	local key = SkillJuice.momentKey(casterKey(data), skill.id)
	local verdict = SkillJuice.momentPunch(punchMoments, key, Clock.now(), later == true)
	if verdict == "none" then
		return
	end
	local plan = SkillJuice.plan(skill, entry, data.el)
	-- 2026-12-23: the first full punch of our own signature cast closes the camera in, once a cast
	local own = caster ~= nil and caster == player.Character
	if own and verdict == "full" and zoomsAwaiting[skill.id] then
		zoomsAwaiting[skill.id] = nil
		CameraShake.Zoom(SkillJuiceData.WEIGHTS[plan.weight].zoom or 0)
	end
	local origin = if caster then centre(caster) else nil
	local away = if origin and Library.flat(at - origin).Magnitude > 0.5
		then Library.flat(at - origin).Unit + Vector3.new(0, 0.5, 0)
		else nil
	Juice.punch(at, {
		style = plan.style,
		weight = if lighter then SkillJuice.lighter(plan.weight) else plan.weight,
		color = color,
		simple = simple,
		own = own,
		support = plan.support,
		radius = tonumber(data.r) or skill.radius,
		dir = away,
		later = verdict == "beat",
		bare = entry ~= nil and entry.sg == true, -- owner 2026-12-08: the skill's own signature replaces the spray
		lit = plan.lit, -- Studio round 15: its own lights instead of the juice's
	})
end

-- Cast ---------------------------------------------------------------------------------------------------------

-- The cast token of a caster id (castTokens; always 0 without an id: the skills-window preview).
local function tokenOf(id: string?): number
	return if id then castTokens[id] or 0 else 0
end

-- Owner 2026-11-10: the cast of a caster id was cut short (a fizzle or the caster's death): what it scheduled for its
-- release does nothing.
local function cutShort(id: string?)
	if not id then
		return
	end
	castTokens[id] = tokenOf(id) + 1
	local character = player.Character
	if character and character:GetAttribute("EntityId") == id then
		table.clear(zoomsAwaiting)
	end
end

-- S115: a snare lying at `at` for `seconds` (Library.snare), remembered under the caster's id.
local function laySnare(id: string?, at: Vector3, color: Color3, seconds: number, simple: boolean, key: string?)
	local stop = Library.snare(at, color, seconds, simple, key)
	if not id then
		return
	end
	local list = snares[id] or {}
	local now = Clock.now()
	for i = #list, 1, -1 do
		if list[i].ends <= now then
			table.remove(list, i)
		end
	end
	table.insert(list, { at = at, stop = stop, ends = now + seconds })
	snares[id] = list
end

-- S115: the trap of `id` nearest to `at` (within its radius + 2 studs) sprang: its snare goes.
local function springSnare(id: string?, at: Vector3, radius: number)
	local list = if id then snares[id] else nil
	if not list then
		return
	end
	local best, bestDistance = nil, radius + 2
	for i, snare in list do
		local distance = Library.flat(snare.at - at).Magnitude
		if distance <= bestDistance then
			best, bestDistance = i, distance
		end
	end
	if best then
		local snare = table.remove(list, best) :: Snare
		snare.stop()
	end
end

-- S77: the falcon of `casterId` kept for `seconds` (created when missing, e.g. a player who came later).
local function falconOf(
	casterId: string?,
	caster: Model?,
	color: Color3,
	simple: boolean,
	seconds: number
): Library.Falcon?
	if not casterId or not caster then
		return nil
	end
	local falcon: Library.Falcon? = falcons[casterId]
	if not falcon or not falcon.alive() then
		falcon = Library.falcon(caster, color, simple)
		falcons[casterId] = falcon :: any
	end
	if falcon then
		falcon.keep(seconds)
	end
	return falcon
end

local function onCast(data: { [string]: any }, skill: SkillData.SkillDef, caster: Model)
	local entry = SkillVfx[skill.id]
	local color = colorOf(skill, entry, data.el)
	-- S77: the aim of castTime (S76 `ct`) holds the draw loop as long as the aim lasts (Heartseeker); S80: a beam
	-- loops for its whole time (beamEnd stops it early)
	-- (Kapłan A pakiet B: `bm` = a skill the nodes hold as a beam, Zenith)
	local loopUntil = if skill.type == "channel"
			or skill.type == "beam"
			or data.bm
		then tonumber(data.d)
		else tonumber(data.ct)
	local motion = AnimationController.Skill(
		caster,
		skill.id,
		loopUntil,
		{ hits = tonumber(data.w), move = tonumber(data.mv) ~= nil }
	)
	local simple = simpleAt(centre(caster), caster)
	local firstAt = if motion then tonumber(data.ct) or motion.release or motion.hit else nil
	-- S115: the waves of this cast for impacts that do not carry them (Volley's fan)
	local id = casterKey(data)
	-- owner 2026-11-10: this cast's token; a fizzle or the caster's death bumps it (cutShort)
	local castToken = tokenOf(id)
	local function cutOff(): boolean
		return tokenOf(id) ~= castToken
	end
	-- S114, owner 2026-11-10, 2026-12-23: the wind-up in time with the blow (Vfx/SkillSounds)
	SkillSounds.cast(skill, entry, motion, caster, data, cutOff)
	if id then
		castWaves[id] = { skill = skill.id, w = tonumber(data.w) or skill.hits or 1 }
		if entry and entry.strike then
			SkillJuice.stormCast(stormsAwaiting, id, skill.id) -- owner 2026-11-10: its first strike is still to come
		end
	end
	if caster == player.Character and SkillJuiceData.WEIGHTS[SkillJuice.weightOf(skill.id)].zoom then
		zoomsAwaiting[skill.id] = true
	end
	if not Pool.take() then
		return
	end
	Pool.done(1.5)
	if entry and motion then
		-- W30: the gathering (castFx, until the release or the aim's end `ct`; owner 2026-11-10: a cast cut short puts
		-- it out without the release's pop) and the release (releaseFx; a projectile skill's release comes with its own
		-- event in onImpact)
		local releaseAt = motion.release or motion.hit or 0
		local aimTarget = findModel(data.t)
		local function aimPoint(): Vector3?
			if typeof(data.p) == "Vector3" then
				return data.p
			end
			return if aimTarget then centre(aimTarget) else nil
		end
		local gather = tonumber(data.ct) or releaseAt
		local castFx: { string } = entry.castFx or {}
		for _, name in castFx do
			lmPiece(name, "cast", skill, entry, data, color, caster, aimTarget, simple, {
				at = launchPoint(caster, entry),
				aim = aimPoint(),
				seconds = math.max(0.15, gather),
				launch = function(): Vector3
					return launchPoint(caster, entry)
				end,
				cancelled = cutOff,
			})
		end
		local releaseFx = entry.releaseFx
		if releaseFx and skill.type ~= "projectile" then
			Clock.after(releaseAt, function()
				if not caster.Parent then
					return
				end
				for _, name in releaseFx do
					lmPiece(name, "release", skill, entry, data, color, caster, aimTarget, simple, {
						at = launchPoint(caster, entry),
						aim = aimPoint(),
					})
				end
			end)
		end
		-- Projectile skills: the shot leaves the hands at the motion's release, when the server starts its flight
		-- (speed 140 and the 0.8 s cap match server/Skills/Types/Offense CIRCLE_PROJECTILE_*: the damage lands when
		-- the orb arrives; S115: from the hands / the weapon's tip, SkillVfx launch, not from the chest).
		if entry.projectile and skill.type == "circleTarget" and typeof(data.p) == "Vector3" then
			local release = motion.release or motion.hit or 0
			Clock.after(release, function()
				-- W30: a flight of its own (SkillVfx flight) at the same speed and cap
				local flight = if entry.flight then LmPieces.flights[entry.flight] else nil
				if flight then
					flight(launchPoint(caster, entry), data.p, color, {
						size = 1.2,
						simple = simple,
						maxTime = 0.8,
						speed = 140,
						el = elementOf(data, skill),
						onArrive = function() end,
					})
					return
				end
				Library.projectile(launchPoint(caster, entry), data.p, entry.projectile :: any, color, {
					size = 1.2,
					speed = 140,
					simple = simple,
				})
			end)
		end
	end
	-- owner 2026-11-10 (skill juice, Vfx/Juice): the flare at the hand or the weapon's tip, after the cast's own
	-- pieces, when the cast starts or (a gathered spell, SkillVfx castFx) when it is let go; nothing once the cast was
	-- cut short
	local plan = SkillJuice.plan(skill, entry, data.el)
	local flareDelay = if plan.flareAt == "release" and motion then firstAt or 0 else 0
	local function flare()
		if cutOff() or not caster.Parent or not inWorld(caster) then
			return
		end
		Juice.flare(pointAt(caster, plan.anchor), {
			style = plan.style,
			weight = plan.weight,
			color = color,
			simple = simple,
			own = caster == player.Character,
			support = plan.support,
			bare = entry ~= nil and entry.sg == true, -- owner 2026-12-08: the signature's own gathering instead
			lit = plan.lit, -- Studio round 15: its own lights instead of the juice's
		})
	end
	if flareDelay > 0 then
		Clock.after(flareDelay, flare)
	else
		flare()
	end
	-- Our own motion that holds the character still (unless a breakpoint lets it move).
	if caster == player.Character and motion and motion.lock then
		local move = tonumber(data.mv)
		local humanoid = caster:FindFirstChildOfClass("Humanoid")
		if humanoid then
			lockToken += 1
			local token = lockToken
			-- S80: a lock still running (a beam cast on top) keeps the speed from before it
			local speed = serverSpeed(
				humanoid,
				if lockHumanoid == humanoid and humanoid.WalkSpeed == lockLocked then lockSpeed else humanoid.WalkSpeed
			)
			local locked = if move then speed * move / 100 else 0
			humanoid.WalkSpeed = locked
			lockHumanoid = humanoid
			lockSpeed = speed
			lockLocked = locked
			local seconds = (motion.keys[#motion.keys].t + motion.recover * 0.5)
				+ (if loopUntil and motion.loop then math.max(0, loopUntil - motion.loop.to) else 0)
			-- S110: the movement lock stays on real time (it is gameplay, not an effect)
			task.delay(seconds, function()
				-- S63: the server may have changed the speed meanwhile (a slow, stun or root started or ended): restore
				-- the server's last value, not a comparison with `locked` (a stun's 0 equals a full lock's 0).
				if lockToken == token and humanoid.Parent then
					humanoid.WalkSpeed = serverSpeed(humanoid, speed)
				end
				if lockToken == token then
					lockHumanoid = nil
				end
			end)
		end
	end
end

-- Impact pieces ------------------------------------------------------------------------------------------------

local function impactPoint(data: { [string]: any }, caster: Model?, target: Model?): Vector3?
	if typeof(data.p) == "Vector3" then
		return data.p
	end
	if target then
		return centre(target)
	end
	if typeof(data.cf) == "CFrame" then
		-- S114: a cone's blow lands in front of the caster (halfway out), a line's at its start
		local radius = tonumber(data.r)
		if radius and data.a then
			return data.cf.Position + data.cf.LookVector * radius * 0.5
		end
		return data.cf.Position
	end
	return if caster then centre(caster) else nil
end

local function facing(caster: Model?, target: Model?, data: { [string]: any }): CFrame?
	if typeof(data.cf) == "CFrame" then
		return data.cf
	end
	if caster then
		local from = centre(caster)
		local to = if target then centre(target) else from + caster:GetPivot().LookVector
		local flat = Vector3.new(to.X, from.Y, to.Z)
		if (flat - from).Magnitude < 0.1 then
			flat = from + caster:GetPivot().LookVector
		end
		return CFrame.lookAt(from, flat)
	end
	return nil
end

-- S112: the circle texture of a skill: the rune of its class, else magicCircle.
local function circleOf(skill: SkillData.SkillDef): string
	return VfxTextures.runeOf(skill.class)
end

-- A piece of an entry's lists: one of the two shared ones (SkillVfx: falcon, snare) or the skill's own.
local function piece(
	name: string,
	skill: SkillData.SkillDef,
	entry: SkillVfx.Entry,
	data: { [string]: any },
	color: Color3,
	caster: Model?,
	target: Model?,
	simple: boolean,
	from: Model?
)
	local at = impactPoint(data, caster, target)
	if name == "snare" then
		if at then
			-- S114: its texture (SkillVfx.tex), else the snare's own default
			local key = if entry.tex then entry.tex.snare else nil
			laySnare(casterKey(data), at, color, tonumber(data.d) or 1, simple, key)
		end
	elseif name == "falcon" then
		falconOf(birdKey(data), caster, color, simple, tonumber(data.d) or 1)
	else
		-- W30: the skill's own piece (Vfx/LmPieces) with the blow's point, facing and wave
		lmPiece(name, "impact", skill, entry, data, color, caster, target, simple, {
			at = at,
			aim = at,
			frame = facing(caster, target, data),
			from = from,
			wave = SkillFxWave.of(skill.type, entry.waves, tonumber(data.n)).wave,
		})
	end
end

local TELEGRAPH_SECONDS = 0.5

local function onImpact(data: { [string]: any }, skill: SkillData.SkillDef, caster: Model?)
	local entry = SkillVfx[skill.id]
	if not entry then
		return
	end
	local color = colorOf(skill, entry, data.el)
	local target = modelOf(data.t)
	local at = impactPoint(data, caster, target)
	local simple = simpleAt(at, caster)
	if not Pool.take() then
		return
	end
	Pool.done(TELEGRAPH_SECONDS + 1)
	local kind = skill.type
	-- S80: a beam tick; every piece lives one tick
	if kind == "beam" then
		if caster and target then
			local n = tonumber(data.n) or 1
			-- W30: the entry's pieces every tick (the ray from the tip, wider every tick)
			for _, name in entry.impact do
				lmPiece(name, "impact", skill, entry, data, color, caster, target, simple, {
					at = centre(target),
					wave = n,
					launch = function(): Vector3
						return if target.Parent then rayFrom(caster, centre(target)) else weaponTip(caster)
					end,
				})
			end
			if n == 1 then
				SkillSounds.blow(skill, entry, at, caster, data)
				punch(skill, entry, data, centre(target), caster, color, simple, true) -- owner 2026-11-10
			end
		end
		return
	end
	-- Projectiles fly to the target; the pieces play on arrival.
	-- (S115: a preview's shot flies to the point in front, `p`, when there is no target model)
	local aimAt: (Model | Vector3)? = target or (if typeof(data.p) == "Vector3" then data.p else nil)
	if kind == "projectile" and caster and aimAt then
		-- S115: from the hand / the weapon's tip (SkillVfx launch) at the server's speed and cap, so the core lands
		-- with the damage (Offense.projectile: 90 studs/s, at most Config.Vfx.shotMaxTime)
		local from = launchPoint(caster, entry)
		-- S80: Arcane Discharge grows with the charges it spent
		local size = (entry.size or 1) + (entry.chargeSize or 0) * (tonumber(data.ch) or 0)
		local own = caster == player.Character
		-- owner 2026-11-10: the shots of one cast come one event each (Offense.projectile `n`); like later waves, a
		-- later shot's punch is one step lighter and only its core and ring
		local laterShot = (tonumber(data.n) or 1) > 1
		local function arrive()
			for _, name in entry.impact do
				piece(name, skill, entry, data, color, caster, target, simple)
			end
			-- owner 2026-11-10 (skill juice): the punch, the spell's blow sound and the camera kick where the shot lands
			local landAt = if target and target.Parent
				then centre(target)
				elseif typeof(aimAt) == "Vector3" then aimAt
				else nil
			punch(skill, entry, data, landAt, caster, color, simple, laterShot, laterShot)
			local plan = SkillJuice.plan(skill, entry, data.el)
			SkillSounds.arrive(skill, landAt, caster, data, laterShot)
			shakeNear(landAt, if own then plan.shake else entry.shake, caster)
		end
		-- W30: the release pieces where the shot leaves (SkillVfx releaseFx) and a flight of its own (flight): the
		-- same speed and cap as the server's (Offense.projectile), so the pieces land with the damage
		local aimPoint = if typeof(aimAt) == "Vector3" then aimAt else centre(aimAt :: Model)
		local releaseFx: { string } = entry.releaseFx or {}
		for _, name in releaseFx do
			lmPiece(name, "release", skill, entry, data, color, caster, target, simple, { at = from, aim = aimPoint })
		end
		local flight = if entry.flight then LmPieces.flights[entry.flight] else nil
		if flight then
			flight(from, aimAt, color, {
				size = size,
				simple = simple,
				maxTime = Config.Vfx.shotMaxTime,
				speed = 90,
				count = 3 + math.floor(tonumber(data.ch) or 0),
				n = tonumber(data.n) or 1,
				el = elementOf(data, skill),
				onArrive = function()
					arrive()
				end,
			})
		else
			Library.projectile(from, aimAt, entry.projectile or "orb", color, {
				size = size,
				simple = simple,
				maxTime = Config.Vfx.shotMaxTime,
				onArrive = function()
					arrive()
				end,
			})
		end
		-- the cast sound at the caster when the projectile leaves (the hit's material comes with its dmg event)
		SkillSounds.launch(skill, entry, nil, caster, data)
		return
	end
	if kind == "chain" then
		local path = data.path
		if type(path) == "table" then
			for i = 1, #path - 1 do
				-- (the first link leaves the caster: a preview's actor has no EntityId to find it by)
				local a = if i == 1 and caster then caster else modelOf(path[i])
				local b = modelOf(path[i + 1])
				if a and b then
					local function link()
						-- S115: the entry's pieces (core and trail) on every target of the chain
						for _, name in entry.impact do
							piece(name, skill, entry, data, color, a, b, simple)
						end
						-- owner 2026-11-10: the first link punches, the next keep the beat in its moment (punch)
						punch(skill, entry, data, centre(b), caster, color, simple, i > 1, i > 1)
					end
					-- (Studio review 2026-12-09, round 3: the first link on the hit's own frame, the next ones after it)
					if i == 1 then
						link()
					else
						Clock.after((i - 1) * 0.06, link)
					end
				end
			end
		end
		SkillSounds.blow(skill, entry, at, caster, data)
		return
	end
	-- S114 (Logic/SkillFxWave): `n` is a wave only for circleSelf and per-wave circleTarget; for the rest it counts
	-- the waves of one event or the cast's targets, and every target plays the full set.
	local info = SkillFxWave.of(kind, entry.waves, tonumber(data.n))
	local wave = info.wave
	-- S114: the ray of a chained target starts at the previous target of the same cast (known for CHAIN_MEMORY s)
	local id = casterKey(data)
	local previous: Model? = nil
	if id and target then
		local last = lastTargets[id]
		if info.target > 1 and last and Clock.now() - last.at <= CHAIN_MEMORY and last.model ~= target then
			previous = last.model
		end
		local mark = { model = target, at = Clock.now() }
		lastTargets[id] = mark
		Clock.after(CHAIN_MEMORY, function()
			if lastTargets[id] == mark then
				lastTargets[id] = nil
			end
		end)
	end
	local linkDelay = (info.target - 1) * CHAIN_STEP
	-- S114: the blow lands `d` s after the event (landsAfter: only the immediate pieces show at once); the shake and the
	-- sound wait coreDelay
	local landDelay = if entry.landsAfter then math.max(0, tonumber(data.d) or 0) else 0
	local coreDelay = entry.coreDelay or 0
	local everyWave: { string } = entry.everyWave or {} -- S80: the entry's pieces of later waves
	for _, name in entry.impact do
		if wave == 1 or table.find(everyWave, name) then
			local spec = SgVfxPieces[name]
			local wait = linkDelay + (if spec and spec.immediate then 0 else landDelay)
			if wait > 0 then
				Clock.after(wait, piece, name, skill, entry, data, color, caster, target, simple, previous)
			else
				piece(name, skill, entry, data, color, caster, target, simple, previous)
			end
		end
	end
	-- S74: pieces on the allies the skill covered (guard, shout, buff)
	local allies = entry.allies
	if allies and wave == 1 and type(data.al) == "table" then
		for _, ally in data.al do
			local model = findModel(ally)
			if model then
				for _, name in allies do
					piece(name, skill, entry, data, color, caster, model, simple)
				end
			end
		end
	end
	-- Owner 2026-11-10 (skill juice): the shared punch where the blow lands, with the core (coreDelay) and the landing
	-- (landsAfter); later waves and further targets one step lighter. The first wave punches fully, a later one only
	-- flashes its core and ring (Frozen Orb and Elemental Vortex send ten waves 0.4 s apart); so do further targets
	-- (a trap's snares, a heal's), at most a few in the moment of the first (punch). A storm's blows are its strikes
	-- (SkillVfx.strike), so its opening only keeps the beat and the first strike punches in full.
	if at then
		local punchWait = linkDelay + landDelay + coreDelay
		local lighter = wave > 1 or info.target > 1
		local later = lighter or entry.strike ~= nil
		if punchWait > 0 then
			Clock.after(punchWait, punch, skill, entry, data, at, caster, color, simple, lighter, later)
		else
			punch(skill, entry, data, at, caster, color, simple, lighter, later)
		end
	end
	-- A soft ring where a circle's blow lands. (Studio round 13, 2026-12-09: no cone or line outline, those read as wedges
	-- of neon blocks under the skill's own arcs, fans and beams)
	if entry.telegraph == "circle" and wave == 1 and at and data.r then
		Library.telegraph(at, tonumber(data.r) :: number, color)
	end
	-- Camera shake for big blows, when the blow lands: with the landing (landsAfter) and the core (coreDelay). The bodies'
	-- stop and lean come with the "dmg" event (2026-12-23: CombatFxController, Logic/SkillJuice.answer).
	-- S115: later waves shake half as hard (Logic/SkillJuice.waveShake: Titan's Wrath's last one in full); a storm with leadStrike shakes (and sounds) with its first strike. Owner
	-- 2026-11-10: our own blows kick by their weight (Logic/SkillJuice.ownShake); one kick per event, not per target
	local base = if caster ~= nil and caster == player.Character
		then SkillJuice.plan(skill, entry, data.el).shake
		else entry.shake
	local cast = if id then castWaves[id] else nil
	local waves = if cast and cast.skill == skill.id then cast.w else skill.hits
	local shake = if entry.leadStrike or info.target > 1 then nil else SkillJuice.waveShake(skill.id, base, wave, waves)
	if landDelay + coreDelay > 0 then
		Clock.after(landDelay + coreDelay, shakeNear, at, shake, caster)
	else
		shakeNear(at, shake, caster)
	end
	if wave > 1 then
		-- S115: a later wave's own sound (skill.<id>.wave), when it has one
		if landDelay > 0 then
			Clock.after(landDelay, SkillSounds.phase, skill, "wave", at, caster, data)
		else
			SkillSounds.phase(skill, "wave", at, caster, data)
		end
	end
	if wave == 1 and info.target == 1 and not entry.leadStrike then
		-- 2026-12-23: a shot is heard when the string lets go, not when its picture lands
		local soundDelay = if SkillSounds.released(skill) then 0 else landDelay + coreDelay
		if soundDelay > 0 then
			Clock.after(soundDelay, SkillSounds.blow, skill, entry, at, caster, data)
		else
			SkillSounds.blow(skill, entry, at, caster, data)
		end
		if info.count and not entry.strike then
			SkillSounds.waves(skill, info.count, soundDelay, at, caster, data)
		end
	end
end

-- Extras (adaptive skills, breakpoints) ---------------------------------------------------------------------------

-- Whether a storm's strike (one event per wave: Thunderstorm's and Tempest's bolts, Meteor Storm's rocks) is the first
-- of its cast; marks the cast struck. A strike of a cast whose start we did not see counts as a later one. Owner
-- 2026-11-10 (skill juice): the first strike punches fully, the later ones, like later waves, only flash their core
-- and ring; SkillVfx.leadStrike gives the first one the main sound and shake. Kept per caster and skill
-- (stormsAwaiting), so another skill cast while the storm gathers does not take it.
local function firstStrike(data: { [string]: any }, skill: SkillData.SkillDef): boolean
	return SkillJuice.firstStrike(stormsAwaiting, casterKey(data), skill.id)
end

-- Owner 2026-12-08 (skill signatures): plays the skill's own pieces of the extra event `v` (SkillVfx extras) on
-- `target` (else the event's point); false when the skill has none there, so the caller draws the shared stack.
local function ownExtra(
	v: string,
	skill: SkillData.SkillDef,
	entry: SkillVfx.Entry?,
	data: { [string]: any },
	color: Color3,
	caster: Model?,
	target: Model?,
	simple: boolean
): boolean
	local extras = if entry then entry.extras else nil
	local list = if extras then extras[v] else nil
	if not entry or not list then
		return false
	end
	for _, name in list do
		piece(name, skill, entry, data, color, caster, target, simple)
	end
	return true
end

-- 2026-12-09 (owner: "na jedno kopyto"): a signed skill's splash, echo, split blast, stun round and pull in its own
-- school (Vfx/SgExtra) instead of the shared shock ring; false when the skill has no signature (the shared look).
local function sgExtra(
	kind: string,
	skill: SkillData.SkillDef,
	entry: SkillVfx.Entry?,
	data: { [string]: any },
	at: Vector3?,
	radius: number,
	color: Color3,
	simple: boolean
): boolean
	if not entry or not at then
		return false
	end
	local element = if type(data.el) == "string" then data.el else skill.element
	local school = SgExtra.school(skill.class, element, entry.color, color)
	local ok, err = pcall((SgExtra :: any)[kind], at, radius, school, color, simple)
	if not ok and not pieceErrors["sgx:" .. kind] then
		pieceErrors["sgx:" .. kind] = true
		warn(`[VfxController] SgExtra.{kind}: {tostring(err)}`)
	end
	return true
end

local function onExtra(data: { [string]: any }, skill: SkillData.SkillDef, caster: Model?)
	local v = data.v
	local entry = SkillVfx[skill.id]
	local color = colorOf(skill, entry, data.el)
	local at = if typeof(data.p) == "Vector3" then data.p else nil
	local simple = simpleAt(at, caster)
	local radius = tonumber(data.r) or 6
	if v == "fizzle" or v == "beamEnd" or v == "channelEnd" then
		-- S80: stop the motion's loop and give our walk back: a beam's ray and aura go out by themselves within a
		-- tick (beamEnd), Evocation / Prayer cut short (channelEnd), a refused beam already locked us (fizzle)
		if v == "fizzle" then
			-- owner 2026-11-10: an aim or a windup cut short: no release flare, no pop
			cutShort(casterKey(data))
		end
		if caster then
			AnimationController.StopSkill(caster)
			if caster == player.Character then
				releaseLock()
			end
		end
	elseif v == "arc" or v == "pierce" then
		local path = data.path
		if type(path) == "table" then
			local a, b = findModel(path[1]), findModel(path[2])
			if a and b then
				if v == "arc" and entry then
					-- owner 2026-12-08: a jagged, forking bolt of textured lightning leaping body to body
					SgKit.bolt(centre(a), centre(b), ELEMENT_COLORS.lightning, {
						width = 1.2,
						seconds = 0.22,
						halo = 2.2,
						simple = simpleAt(centre(b), caster),
					})
				elseif v == "arc" then
					Library.lightning(centre(a), centre(b), ELEMENT_COLORS.lightning, 0.3, simple)
				else
					Library.projectile(
						centre(a),
						b,
						if entry then entry.projectile or "arrow" else "arrow",
						color,
						{ simple = simple }
					)
				end
			end
		end
	elseif v == "zenith" then
		-- Kapłan A (pakiet B, Zenith): one tick of the held ray from the weapon's tip to the target (`n` = the tick, it
		-- swells) and a thinner ray on to each enemy it jumps to (`j`). 2026-12-23: the entry's extras.zenith names the
		-- pieces, the held ray first, the jump second
		local target = findModel(data.t)
		if entry and caster and target then
			local wave = tonumber(data.n) or 1
			local s = simpleAt(centre(target), caster)
			local rays: { string } = (if entry.extras then entry.extras.zenith else nil) or {}
			local held, jump = rays[1], rays[2]
			if held then
				lmPiece(held, "impact", skill, entry, data, color, caster, target, s, {
					at = centre(target),
					wave = wave,
					launch = function(): Vector3
						return if target.Parent then rayFrom(caster, centre(target)) else weaponTip(caster)
					end,
				})
			end
			local jumps = data.j
			if jump and type(jumps) == "table" then
				for _, id in jumps do
					local other = findModel(id)
					if other then
						lmPiece(jump, "impact", skill, entry, data, color, caster, other, s, {
							from = target,
							at = centre(other),
							wave = wave,
						})
					end
				end
			end
			if wave == 1 then
				SkillSounds.blow(skill, entry, centre(target), caster, data)
			end
		end
	elseif v == "dieFace" then
		-- S70: the face an ally got from Fortune's dice
		local model = findModel(data.t)
		if model and not ownExtra("dieFace", skill, entry, data, color, caster, model, simple) then
			local faceColor = FACE_COLORS[tostring(data.k)] or color
			Library.aura(model, faceColor, math.min(tonumber(data.d) or 10, 20), simpleAt(centre(model), model))
			Library.sparkle(model, faceColor, simpleAt(centre(model), model))
		end
	elseif v == "aim" then
		-- S76: everyone nearby sees the line (the target in PvP too: time to step away)
		local id = tostring(data.c)
		local old = aimLines[id]
		if old then
			old()
			aimLines[id] = nil
		end
		if caster then
			local stop = Library.aimLine(caster, findModel(data.t), at, AIM_COLOR, tonumber(data.d) or 1.5)
			aimLines[id] = stop
			Clock.after((tonumber(data.d) or 1.5) + 0.5, function()
				if aimLines[id] == stop then
					aimLines[id] = nil
				end
			end)
		end
	elseif v == "aimEnd" then
		local id = tostring(data.c)
		local stop = aimLines[id]
		if stop then
			stop()
			aimLines[id] = nil
		end
	elseif v == "furyConsume" then
		-- S74 (ROZWOJ 10.4): the Fury spent by Rend / Carnage
		local model = findModel(data.t) or caster
		if model then
			ownExtra(v, skill, entry, data, color, caster, model, simpleAt(centre(model), model))
		end
	elseif v == "falconStrike" or v == "falconDive" then
		-- S77: the bird flies to the target and back (a dive starts high above it). S115: the server deals the damage
		-- with this event, so the core (flash, feathers, a ring for a dive) and skill.falcon.strike play now and the
		-- bird reaches the target within 0.06 s, its claws a trail
		local target = findModel(data.t)
		local dive = v == "falconDive"
		if target then
			local hit = centre(target) + Vector3.new(0, 1, 0)
			ownExtra(v, skill, entry, data, color, caster, target, simpleAt(hit, caster))
			SkillSounds.phase(skill, "strike", hit, caster, data)
		end
		local falcon = falconOf(birdKey(data), caster, color, simple, tonumber(data.d) or 4)
		if falcon then
			falcon.strike(target, dive)
		end
	elseif v == "falconCircle" then
		falconOf(birdKey(data), caster, color, simple, tonumber(data.d) or 4)
	elseif v == "falconEnd" then
		local id = birdKey(data)
		local falcon = if id then falcons[id] else nil
		if id and falcon then
			falcons[id] = nil
			falcon.stop()
		end
	elseif not at then
		return
	elseif v == "angelSave" then
		-- S70: Guardian Angel saved this ally from death. S114: wings on the saved one, a stronger pillar, its own sound
		local saved = findModel(data.t)
		ownExtra(v, skill, entry, data, HOLY, caster, saved, simple)
		if Sfx.playable("skill.guardianAngel.save") and (not caster or caster:IsDescendantOf(Workspace)) then
			SfxController.Play("skill.guardianAngel.save", at, SfxController.WhoOf(caster), casterKey(data))
		end
		punch(skill, entry, data, at, caster, HOLY, simple) -- owner 2026-11-10
	elseif v == "detonate" then
		-- S140 (Combustion): the caster's burns on the target burst, bigger with more stacks (`n`)
		local stacks = math.clamp(tonumber(data.n) or 1, 1, 5)
		ownExtra(v, skill, entry, data, color, caster, nil, simple)
		punch(skill, entry, data, at, caster, color, simple, stacks < 3) -- owner 2026-11-10: full from 3 stacks
		shakeNear(at, 0.15 + 0.1 * stacks, caster)
	elseif v == "phoenixSave" then
		-- S140 (Phoenix Heart): a fire pillar and ring on the saved Mage and the passive's own sound
		Library.burst(at, 6, color, nil, simple)
		Library.pillar(at, 3, 14, color, 0.8)
		Library.shockwave(at, radius, color, 0.5, simple)
		if Sfx.playable("skill.phoenixHeart") and (not caster or caster:IsDescendantOf(Workspace)) then
			SfxController.Play("skill.phoenixHeart", at, SfxController.WhoOf(caster), casterKey(data))
		end
		punch(skill, entry, data, at, caster, color, simple) -- owner 2026-11-10
	elseif v == "shatter" then
		-- S141 (Shatter): the freeze (or a boss's Deep Chill) breaks: ice sparks, cracks and a short ring
		if at then
			if not ownExtra(v, skill, entry, data, color, caster, findModel(data.t), simple) then
				Library.sparks(at, color, { simple = simple, count = 12 })
				Library.cracks(at, 4, color, 0.8, simple)
				Library.shockwave(at, 5, color, 0.3, simple)
			end
			punch(skill, entry, data, at, caster, color, simple) -- owner 2026-11-10
			shakeNear(at, 0.2, caster)
		end
	elseif v == "counter" then
		-- 2026-12-23 (Counterspell): the interrupt landed; only the skill's own pieces (extras.counter), its blow is out
		ownExtra(v, skill, entry, data, color, caster, findModel(data.t), simple)
	elseif v == "finale" then
		-- S142 (Ball Lightning): the ball bursts: a flash, a ring and sparks
		if at then
			ownExtra(v, skill, entry, data, color, caster, nil, simple)
			punch(skill, entry, data, at, caster, color, simple) -- owner 2026-11-10
			shakeNear(at, 0.25, caster)
		end
	elseif v == "lightningBurst" then
		local strike = entry and entry.strike
		if entry and strike then
			-- S115 (Thunderstorm): a bolt from the cloud, the entry's strike pieces and the bolt's own sound (a signed
			-- entry's strike pieces draw their own bolt, 2026-12-09)
			for _, name in strike do
				piece(name, skill, entry, data, color, caster, nil, simple)
			end
			-- owner 2026-11-10: every strike one step lighter, after the first one only its core and ring
			local opening = firstStrike(data, skill)
			punch(skill, entry, data, at, caster, color, simple, true, not opening)
			-- 2026-12-23: Tempest's first bolt brings its thunder (leadStrike: the opening plays none)
			if opening and entry.leadStrike then
				local own = caster ~= nil and caster == player.Character
				local lead = if own then SkillJuice.plan(skill, entry, data.el).shake else entry.shake
				shakeNear(at, lead or 0.3, caster)
				SkillSounds.blow(skill, entry, at, caster, data)
			else
				SkillSounds.phase(skill, "wave", at, caster, data)
			end
		elseif not ownExtra(v, skill, entry, data, color, caster, nil, simple) then
			Library.lightning(at + Vector3.new(0, 28, 0), at, ELEMENT_COLORS.lightning, 0.5, simple)
			Library.shockwave(at, radius, ELEMENT_COLORS.lightning, 0.35, simple)
		end
	elseif v == "meteorImpact" then
		local strike = entry and entry.strike
		if entry and strike then
			-- S115 (Wrath of Elements): the rock falls fast (the server's points are random: it lands just after the
			-- damage), then the entry's strike pieces and a shake; the cast's first strike (leadStrike) brings the main
			-- sound and the entry's shake, the later ones their own sound and a smaller shake
			local fall = Config.Vfx.stormFall
			local opening = firstStrike(data, skill)
			local first = entry.leadStrike == true and opening
			Library.meteor(at, radius, fall, color, simple, true)
			Clock.after(fall, function()
				for _, name in strike do
					piece(name, skill, entry, data, color, caster, nil, simple)
				end
				-- owner 2026-11-10: the first rock punches fully, the later ones lighter and only their core and ring
				punch(skill, entry, data, at, caster, color, simple, not opening, not opening)
				if first then
					local own = caster ~= nil and caster == player.Character
					local lead = if own then SkillJuice.plan(skill, entry, data.el).shake else entry.shake
					shakeNear(at, lead or 0.3, caster)
					SkillSounds.blow(skill, entry, at, caster, data)
				else
					shakeNear(at, 0.3, caster)
					SkillSounds.phase(skill, "wave", at, caster, data)
				end
			end)
		else
			Library.meteor(at, radius, 0.5, color, simple)
			shakeNear(at, 0.3, caster)
		end
	elseif v == "trapSet" then
		-- S115: the breakpoint trap of a blink (Disengage, Blink 10B) lies as a snare too
		local seconds = math.min(tonumber(data.d) or 8, 30)
		Library.rune(at, radius, color, seconds, simple, circleOf(skill))
		laySnare(casterKey(data), at, color, seconds, simple, nil)
	elseif v == "trapTrigger" then
		-- S115: the snare of this trap goes, the trap's own sound plays
		springSnare(casterKey(data), at, radius)
		SkillSounds.phase(skill, "trigger", at, caster, data)
		punch(skill, entry, data, at, caster, color, simple) -- owner 2026-11-10: the trap springs
		local trigger = entry and entry.trigger
		if entry and trigger then
			-- S77: the trap's own pieces (Venom Snare's cloud, Snarefield's cracks)
			for _, name in trigger do
				piece(name, skill, entry, data, color, caster, nil, simple)
			end
		else
			Library.shockwave(at, radius, color, 0.5, simple)
			Library.burst(at, 6, color, nil, simple)
		end
	elseif v == "lingering" then
		Library.lingering(at, radius, tostring(data.k or "burn"), color, tonumber(data.d) or 3, simple)
	elseif v == "splitImpact" then
		if not sgExtra("split", skill, entry, data, at, radius, color, simple) then
			Library.burst(at, 4, color, nil, simple)
			Library.shockwave(at, radius, color, 0.3, true)
		end
	elseif v == "echo" then
		if not sgExtra("echo", skill, entry, data, at, radius, color, simple) then
			Library.shockwave(at, radius, color, 0.5, simple)
			Library.cracks(at, radius * 0.6, color, 0.9, true)
		end
		shakeNear(at, 0.3, caster)
	elseif v == "splash" then
		if not sgExtra("splash", skill, entry, data, at, radius, color, simple) then
			Library.shockwave(at, radius, color, 0.3, true)
		end
	elseif v == "stunBurst" then
		if not sgExtra("stun", skill, entry, data, at, radius, color, simple) then
			Library.shockwave(at, radius, Color3.fromHex("#F2E85A"), 0.35, simple)
			Library.burst(at, 3, Color3.fromHex("#F2E85A"), nil, simple)
		end
	elseif v == "allyLeap" then
		-- Cleric A (pakiet H, Leap to the Wounded): a ring and a flash where the caster lands by the ally
		Library.ringWave(at, 3, color, { simple = simple })
		Library.burst(at, 4, color, nil, simple)
	elseif v == "pull" then
		if not sgExtra("pull", skill, entry, data, at, radius, color, simple) then
			Library.shockwave(at, radius, color, 0.35, simple)
			Library.rune(at, radius * 0.5, color, 0.5, true, circleOf(skill))
			Library.dust(at, 1, simple) -- S80 (ROZWOJ 12.4): dust of the dragged enemies
		end
	end
end

-- 2026-12-23: an extra event can carry the skill's own name (Shatter's `v = "shatter"`: the freeze breaks): when the
-- entry has pieces for it, it is that extra and not a second blow.
local function hasExtra(skill: SkillData.SkillDef, v: string): boolean
	local entry = SkillVfx[skill.id]
	return entry ~= nil and entry.extras ~= nil and entry.extras[v] ~= nil
end

local function handle(data: { [string]: any })
	local skill = SkillData.get(data.s or "")
	if not skill then
		return
	end
	local caster = findModel(data.c)
	local v = data.v
	if v == "cast" then
		if caster then
			onCast(data, skill, caster)
		end
	elseif v == nil or (v == skill.vfx and not hasExtra(skill, v)) then
		onImpact(data, skill, caster)
	else
		onExtra(data, skill, caster)
	end
end

-- Admin /skillpreview and the skill window preview (S28): the animation and the impact of a skill on a model,
-- without a server event (a self-centred impact for area skills, a point in front for the rest).
-- The def a preview plays. S56: the character's rank (base from the level, path skills from their node; a locked
-- skill previews at rank 1); always option A, no nodes (ROZWOJ 2.7)
local function previewDef(skill: SkillData.SkillDef): SkillData.SkillDef
	local rank = math.max(
		1,
		Paths.skillRank({
			class = State.Get({ "character", "class" }) or "",
			level = State.Get({ "character", "level" }) or 1,
			path = State.Get({ "character", "path" }),
			hotbar = State.Get({ "character", "hotbar" }),
			equipment = State.Get({ "character", "equipment" }),
			ranks = State.Get({ "character", "ranks" }), -- S137
		}, skill.id)
	)
	return (Skills.effective(skill, rank, nil, nil))
end

-- The loopUntil a preview's onCast hands AnimationController.Skill (beam / channel time, otherwise castTime).
local function previewLoop(skill: SkillData.SkillDef, def: SkillData.SkillDef): number?
	if skill.type == "beam" then
		return PREVIEW_BEAM_SECONDS
	elseif skill.type == "channel" then
		return PREVIEW_CHANNEL_SECONDS
	end
	return if (def.castTime or 0) > 0 then def.castTime else nil
end

-- Owner 2026-12-07: the colour a skill's effects take (lasting status auras, StatusAuraController); nil for an unknown id.
function VfxController.SkillColor(skillId: string): Color3?
	local skill = SkillData.get(skillId)
	if not skill then
		return nil
	end
	return colorOf(skill, SkillVfx[skill.id], nil)
end

-- AnimLab (S110): the loopUntil Preview plays the skill's motion with, for its control frames.
function VfxController.PreviewLoopUntil(skillId: string): number?
	local skill = SkillData.get(skillId)
	if not skill or skill.type == "passive" then
		return nil
	end
	return previewLoop(skill, previewDef(skill))
end

-- AnimLab (S115): the waves (`w`) Preview casts the skill with, for the variant's control frames.
function VfxController.PreviewHits(skillId: string): number?
	local skill = SkillData.get(skillId)
	if not skill or skill.type == "passive" then
		return nil
	end
	return previewDef(skill).hits
end

-- Studio sweep 2026-12-09: `target` (AnimLab's dummy, or the look standing in its place) is what the preview's blow
-- lands on: a target skill, a debuff, a projectile, a chain, a beam and a blow at a point hit it as they hit a monster
-- in the world, and the skill's own pieces on the hit body play. Without one (the skills window) a chain leaps through
-- points in front and the rest lands where it always did. Self skills play on the model itself.
local function previewHops(from: Vector3, forward: Vector3, color: Color3, hops: number, simple: boolean)
	local flat = Vector3.new(forward.X, 0, forward.Z)
	local ahead = if flat.Magnitude > 0.01 then flat.Unit else Vector3.zAxis
	local right = ahead:Cross(Vector3.yAxis)
	local at = from
	for i = 1, hops do
		local side = if i % 2 == 1 then 1 else -1
		-- (round 4: three hops of 3.5 studs ran out under the skills window's bottom edge)
		local nextAt = at + ahead * 2.6 + right * side * 2
		local a, b = at, nextAt
		Clock.after(i * CHAIN_STEP * 2, function()
			SgKit.bolt(a, b, color, { width = 1.3, seconds = 0.24, halo = 2.2, simple = simple })
		end)
		at = nextAt
	end
end

-- PROMO-AKTORZY 2026-12-15: `ally` (the film actors' heals, Admin/FilmActors) is who a heal, buff or shield lands on
-- instead of the model itself.
function VfxController.Preview(model: Model, skillId: string, target: Model?, ally: Model?)
	local skill = SkillData.get(skillId)
	if not skill or skill.type == "passive" then
		return
	end
	local entity = model:GetAttribute("EntityId")
	local id = if type(entity) == "string" then entity else nil
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	-- (Studio review 2026-12-09, round 4: 12 studs out put a landing up in the corner of the skills window)
	local ahead = if root
		then root.Position + root.CFrame.LookVector * math.min(skill.range or 10, PREVIEW_REACH)
		else nil
	local aim: Model? = if target and target.Parent and target ~= model then target else nil
	local aimRoot = if aim then aim:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
	local front = if aimRoot then aimRoot.Position elseif aim then centre(aim) else ahead
	local def = previewDef(skill)
	-- 2026-12-24: a skill of the weapon's element shows the staff's fire (it was a colourless violet)
	local entryNow = SkillVfx[skill.id]
	local el = if not skill.element and entryNow and entryNow.color == "element" then "fire" else nil
	local loopUntil = previewLoop(skill, def)
	local motion = SkillMotions.get(skillId)
	local hit = if motion then motion.hit or 0 else 0
	-- S80: a beam loops its motion for 2 s with three rays from the weapon's tip to a point 10 studs ahead; on a target
	-- (2026-12-09) its ticks play as the server's do, with the skill's own pieces
	if skill.type == "beam" then
		onCast({ s = skillId, c = id, d = loopUntil, el = el }, skill, model)
		if aim then
			local interval = skill.interval or 0.5
			local ticks = math.max(1, math.floor((loopUntil or PREVIEW_BEAM_SECONDS) / interval))
			for n = 1, ticks do
				Clock.after((n - 1) * interval + hit, function()
					if aim.Parent and model.Parent then
						onImpact({ s = skillId, c = id, t = aim, n = n, el = el }, skill, model)
					end
				end)
			end
			return
		end
		local color = colorOf(skill, SkillVfx[skill.id], nil)
		for i = 1, 3 do
			Clock.after((i - 1) * 0.5 + hit, function()
				local base = model:FindFirstChild("HumanoidRootPart") :: BasePart?
				if base then
					local point = base.Position + base.CFrame.LookVector * 10
					Library.beam(rayFrom(model, point), point, color, BEAM_WIDTH + BEAM_WIDTH_STEP * (i - 1), 0.55)
				end
			end)
		end
		return
	end
	-- S77: an aimed skill loops its draw for castTime and lands after it
	local castTime = if (def.castTime or 0) > 0 then def.castTime else nil
	onCast({
		s = skillId,
		c = id,
		p = front,
		d = if skill.type == "channel" then loopUntil else nil,
		ct = castTime,
		w = def.hits, -- S114: the motion's variant for the previewed rank
		el = el,
	}, skill, model)
	local delay = if castTime
		then castTime
		elseif motion then math.min(motion.hit or motion.release or 0, SkillMotions.MAX_HIT)
		else 0
	-- the skills window (its pieces go into a viewport) frames a smaller area; AnimLab keeps the real one
	local framed = Pool.inViewport()
	local function area(r: number?): number?
		return if r and framed then math.min(r, PREVIEW_RADIUS) else r
	end
	Clock.after(delay, function()
		local data: { [string]: any } =
			{ s = skillId, c = id, r = area(def.radius), a = def.angle, l = def.length, w = def.width, el = el }
		if skill.type == "projectile" then
			data.p = front -- S115: the shot flies from the hand to the point in front (AnimLab, skills window)
			data.t = aim
		elseif skill.type == "target" or skill.type == "debuff" then
			data.t = aim
			-- without a target (skills window) the blow lands where the target would stand, not on the caster
			data.p = if aim then nil else front
		elseif skill.type == "chain" then
			local entry = SkillVfx[skill.id]
			-- (the chain's links are violet-white bolts in the element's tint, SkillFx/chainLightning)
			local color = colorOf(skill, entry, nil):Lerp(STORM_VIOLET, 0.55)
			local simple = simpleAt(front or centre(model), model)
			local look = if root then root.CFrame.LookVector else model:GetPivot().LookVector
			if aim then
				local path: { any } = { id or "", aim }
				-- (the skills window has more dummies for the lightning to leap to)
				local others: { Instance } = if framed and aim.Parent then aim.Parent:GetChildren() else {}
				for _, other in others do
					if other ~= aim and other:IsA("Model") and other:GetAttribute("PreviewDummy") then
						table.insert(path, other)
					end
				end
				data.path = path
				onImpact(data, skill, model)
				if #path == 2 then
					previewHops(centre(aim), look, color, 1, simple)
				end
			else
				local from = if root then root.Position else centre(model)
				previewHops(from, look, color, 3, simple)
			end
			return
		elseif skill.type == "circleTarget" or skill.type == "trap" or skill.type == "healZone" then
			-- on the ground, as the server's aimed point is (a landing at hip height hung in the air)
			data.p = if front then Library.ground(front) else nil
			data.d = if framed and skill.type == "trap" then PREVIEW_TRAP else def.delay
			-- S115: an orb's flight from the release (Fireball), as the server's event says it; a per-wave skill's
			-- wave lands WAVE_LAND after its event (Cataclysm's rock)
			local entry = SkillVfx[skill.id]
			if entry and entry.projectile and skill.type == "circleTarget" and root and front then
				data.d = math.clamp((front - root.Position).Magnitude / 140, 0.05, 0.8)
			elseif entry and entry.waves and skill.type == "circleTarget" then
				data.d = WAVE_LAND
				data.n = 1
			end
			-- 2026-12-24: the window shows the first strikes of a storm (the server sends them one by one), its picture was
			-- an empty sky
			local storm = (def.hits or 1) > 1 and (def.delay or 0) > 0
			local at = data.p
			if framed and typeof(at) == "Vector3" and (def.randomTarget or storm) then
				local reach = area(def.radius) or PREVIEW_RADIUS
				for wave = 1, math.min(def.hits or 1, PREVIEW_STRIKES) do
					Clock.after((def.delay or 0) + (wave - 1) * (def.interval or 0.5), function()
						if not model.Parent then
							return
						end
						local turn = wave * 2.4 -- (the golden angle: spread, never twice in one place)
						local out = if wave == 1 then 0 else reach * 0.6
						onExtra({
							s = skillId,
							c = id,
							v = if def.randomTarget then "lightningBurst" else "meteorImpact",
							p = at + Vector3.new(math.cos(turn) * out, 0, math.sin(turn) * out),
							r = if def.randomTarget then 3 else math.max(2.5, reach / 2),
							el = el,
						}, skill, model)
					end)
				end
			end
		elseif skill.type == "cone" or skill.type == "line" then
			data.cf = if root then root.CFrame else nil
		elseif skill.type == "circleSelf" or skill.type == "groupHeal" or skill.type == "groupBuff" then
			data.p = if root then root.Position else nil
		elseif skill.type == "blink" then
			data.from = if root then root.Position else nil
			data.p = ahead
		elseif skill.type == "charge" then
			data.from = if root then root.Position else nil
			data.p = front
		elseif
			skill.type == "buff"
			or skill.type == "shield"
			or skill.type == "hot"
			or skill.type == "channel"
			or skill.type == "heal"
			or skill.type == "resurrect"
		then
			data.t = if ally and ally.Parent then ally else id or model
			data.d = 2
		elseif skill.type == "guard" then
			data.t = id or model
			data.from = if root then root.Position else nil
			data.p = ahead
			data.d = 2
		elseif skill.type == "shout" then
			data.p = if root then root.Position else nil
			data.r = area(def.hitRadius or def.radius)
			data.d = 2
		elseif skill.type == "banner" then
			data.p = ahead -- no object: the preview never plants one
			data.r = area(def.radius)
		elseif skill.type == "companion" then
			data.t = id -- S77: the falcon circles over the model for a while
			data.d = 4
			if not id then
				-- the skills window's copy has no EntityId: one falcon under a preview key, the previous one leaves
				local previous = falcons[PREVIEW_FALCON]
				if previous then
					falcons[PREVIEW_FALCON] = nil
					previous.stop()
				end
				data.c = PREVIEW_FALCON
			end
		end
		-- S115: a ring of traps (Snarefield) sets one trap per point of its ring, as Movement.trap does
		local count = math.floor((def.hits or 1) + 0.5)
		local ring = def.ringRadius or 0
		if skill.type == "trap" and count > 1 and ring > 0 and root and front then
			local angle = SkillGeom.angle(root.Position.X, root.Position.Z, front.X, front.Z)
			for i, point in SkillGeom.ringPoints(front.X, front.Z, ring, count, angle) do
				local one = table.clone(data)
				one.p = Vector3.new(point.x, front.Y, point.z)
				one.n = i
				onImpact(one, skill, model)
			end
			return
		end
		onImpact(data, skill, model)
	end)
end

-- S74 War Banner objects: draw each banner model (also ones planted before we came or streamed in later) until it
-- leaves the folder.
local function watchBanner(model: Instance)
	if not model:IsA("Model") then
		return
	end
	task.spawn(function()
		local anchor = model:WaitForChild("Anchor", 5)
		if not anchor or not anchor:IsA("BasePart") or not model.Parent then
			return
		end
		local skillId = model:GetAttribute("SkillId")
		local skill = SkillData.get(if type(skillId) == "string" then skillId else "")
		local radius = tonumber(model:GetAttribute("Radius")) or 15
		local color = if skill then colorOf(skill, SkillVfx[skill.id], nil) else Color3.new(1, 1, 1)
		local stop = Library.banner(anchor, WeaponLooks.BANNER, radius, color, simpleAt(anchor.Position, nil))
		local connection: RBXScriptConnection
		connection = model.AncestryChanged:Connect(function()
			if not model:IsDescendantOf(Workspace) then
				connection:Disconnect()
				stop()
			end
		end)
		if not model.Parent then
			connection:Disconnect()
			stop()
		end
	end)
end

-- drzewka 2.0 Mag (Runist, RuneService): every rune in Workspace.Vaelthorn_Runes until it leaves the folder: the
-- textured circle (magicCircle) at its radius and the Mage's glyph (runeMage) turning the other way inside, in the
-- colour of the rune's element (the cage and the small runes have no inner glyph).
local function watchRune(model: Instance)
	if not model:IsA("Model") then
		return
	end
	task.spawn(function()
		local anchor = model:WaitForChild("Anchor", 5)
		if not anchor or not anchor:IsA("BasePart") or not model.Parent then
			return
		end
		local skillId = model:GetAttribute("SkillId")
		local skill = SkillData.get(if type(skillId) == "string" then skillId else "weaveRune")
			or SkillData.get("weaveRune")
		local radius = tonumber(model:GetAttribute("Radius")) or 6
		local endsAt = tonumber(model:GetAttribute("EndsAt")) or 0
		local seconds = math.max(0.5, endsAt - Workspace:GetServerTimeNow())
		local element = model:GetAttribute("Element")
		local color = if skill then colorOf(skill, SkillVfx[skill.id], element) else Color3.new(1, 1, 1)
		local simple = simpleAt(anchor.Position, nil)
		local stops: { () -> () } = {}
		-- 2026-12-23: Sealing Cage draws its own floor and bars (SkillFx/sealCage)
		if model:GetAttribute("Kind") ~= "cage" then
			table.insert(
				stops,
				Library.magicCircle(
					anchor.Position,
					radius,
					color,
					seconds,
					{ key = "ring", spin = 0.4, simple = simple } -- (plain: squares and triangles in a circle read as occult)
				)
			)
		end
		if model:GetAttribute("Kind") == "weave" and not simple then
			table.insert(
				stops,
				Library.magicCircle(anchor.Position, radius * 0.92, color, seconds, { key = "swirl", spin = -0.8 })
			)
		end
		local function stop()
			for _, fn in stops do
				fn()
			end
		end
		local connection: RBXScriptConnection
		connection = model.AncestryChanged:Connect(function()
			if not model:IsDescendantOf(Workspace) then
				connection:Disconnect()
				stop()
			end
		end)
		if not model.Parent then
			connection:Disconnect()
			stop()
		end
	end)
end

-- S80 (ROZWOJ 12.5, 14.4): Arcane Charge orbs around every character with charges (the "Effects" attribute); none far
-- away or on low graphics.
local orbits: { [Model]: { count: number, stop: () -> () } } = {}

local function refreshOrbit(model: Model)
	local count = EffectStack.stacksOf(model:GetAttribute("Effects"), "arcaneCharge", Workspace:GetServerTimeNow())
	if model.Parent == nil then
		count = 0
	end
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if count > 0 and simpleAt(if root then root.Position else nil, model) then
		count = 0
	end
	local current = orbits[model]
	if current and current.count == count then
		return
	end
	if current then
		current.stop()
		orbits[model] = nil
	end
	if count > 0 then
		orbits[model] = { count = count, stop = Library.orbit(model, count, CHARGE_COLOR, false) }
	end
end

-- Owner 2026-11-10: a caster's death cuts its cast short like a fizzle (no release flare on the body). Health is
-- replicated to every client (the server sets 0 at death, DeathService), so this sees others' deaths too.
local function watchDeath(model: Model)
	task.spawn(function()
		local humanoid = model:FindFirstChildOfClass("Humanoid") or model:WaitForChild("Humanoid", 10)
		if not humanoid or not humanoid:IsA("Humanoid") then
			return
		end
		humanoid.HealthChanged:Connect(function(health: number)
			if health <= 0 then
				local id = model:GetAttribute("EntityId")
				cutShort(if type(id) == "string" then id else nil)
			end
		end)
	end)
end

local function watchCharacter(model: Model)
	watchDeath(model)
	refreshOrbit(model)
	model:GetAttributeChangedSignal("Effects"):Connect(function()
		refreshOrbit(model)
	end)
	model.AncestryChanged:Connect(function()
		if not model:IsDescendantOf(Workspace) then
			local current = orbits[model]
			if current then
				current.stop()
				orbits[model] = nil
			end
		end
	end)
end

local function watchPlayer(other: Player)
	if other.Character then
		watchCharacter(other.Character)
	end
	other.CharacterAdded:Connect(watchCharacter)
end

-- Hooked by CombatFxController (camera shake with the setting applied).
function VfxController.SetShake(fn: (strength: number, toward: Vector3?) -> ())
	shakeCamera = fn
end

function VfxController.Init(registry)
	AnimationController = registry.Get("AnimationController")
	SfxController = registry.Get("SfxController")
	SkillSounds.bind(SfxController)
end

function VfxController.Start()
	-- Admin /skillpreview <id> (S28): the skill on our own character.
	Net.On("AdminClient", function(action: any, arg: any)
		if action == "skillpreview" and type(arg) == "string" and player.Character then
			VfxController.Preview(player.Character, arg)
		end
	end)
	-- S80: Arcane Charge orbs
	for _, other in Players:GetPlayers() do
		watchPlayer(other)
	end
	Players.PlayerAdded:Connect(watchPlayer)
	task.spawn(function()
		-- The server creates this folder with the first War Banner, possibly never in a session.
		local folder = Workspace:FindFirstChild("Vaelthorn_Banners")
		while not folder do
			Workspace.ChildAdded:Wait()
			folder = Workspace:FindFirstChild("Vaelthorn_Banners")
		end
		folder.ChildAdded:Connect(watchBanner)
		for _, child in folder:GetChildren() do
			watchBanner(child)
		end
	end)
	task.spawn(function()
		-- drzewka 2.0 Mag: the Runist's runes (RuneService creates the folder with the first rune)
		local folder = Workspace:FindFirstChild("Vaelthorn_Runes")
		while not folder do
			Workspace.ChildAdded:Wait()
			folder = Workspace:FindFirstChild("Vaelthorn_Runes")
		end
		folder.ChildAdded:Connect(watchRune)
		for _, child in folder:GetChildren() do
			watchRune(child)
		end
	end)
	Net.On("SkillFx", function(data: any)
		if type(data) == "table" then
			local ok, err = pcall(handle :: any, data)
			if not ok then
				warn(`[VfxController] {tostring(err)}`)
			end
		end
	end)
end

return VfxController
