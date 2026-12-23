--!strict
-- The sounds of one skill (2026-12-23, docs/zespol/animacje/E00/uderzenie-i-dzwiek.md P5), played by VfxController through
-- SfxController; which key and when is Logic/SfxRules, the keys are Data/Sfx, the times Config.Sfx.skill.
--   cast()     the wind-up. A Warrior's blow: the weapon in hand swings just before it lands. A Hunter's shot: the bow
--              is drawn (a crossbow cranked) from the start. Everything else: skill.<id>.cast or the style's voice, at
--              the start or `lead` s before the blow. A long focus repeats it until it ends. Nothing more sounds once
--              the cast was cut short (`cutOff`).
--   blow()     skill.<id> where it lands and the tail of our own heavy blows
--   launch()   skill.<id> when a projectile leaves (a shot: the release of the weapon in hand)
--   arrive()   a projectile's blow: skill.impact.<style>, its second layer and the tail
--   phase()    skill.<id>.<phase> (cast, voice, trigger, wave, strike)
--   waves()    the later waves of a skill whose waves come in one event (Arrow Rain)
-- A caster outside Workspace (the skills-window preview) is silent: its points are viewport coordinates.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Clock = require(script.Parent.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Pool = require(script.Parent.Pool)
local Sfx = require(ReplicatedStorage.Shared.Data.Sfx)
local SfxRules = require(ReplicatedStorage.Shared.Logic.SfxRules)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillJuice = require(ReplicatedStorage.Shared.Logic.SkillJuice)
local SkillJuiceData = require(ReplicatedStorage.Shared.Data.SkillJuice)
local SkillMotions = require(ReplicatedStorage.Shared.Data.SkillMotions)
local SkillVfx = require(ReplicatedStorage.Shared.Data.SkillVfx)

local SkillSounds = {}

type Skill = SkillData.SkillDef
type Entry = SkillVfx.Entry
type Data = { [string]: any }

local CFG = Config.Sfx.skill
local playable = Sfx.playable

local SfxController: any = nil

-- Called once by VfxController.Init.
function SkillSounds.bind(controller: any)
	SfxController = controller
end

local function weaponType(model: Model?): string?
	local weapon = if model then model:FindFirstChild("VaelthornWeapon") else nil
	local kind = if weapon then weapon:GetAttribute("WeaponType") else nil
	return if type(kind) == "string" then kind else nil
end

local function play(key: string, at: Vector3?, caster: Model?, data: Data, volumeMul: number?)
	if caster and not caster:IsDescendantOf(Workspace) then
		return
	end
	local where: (Vector3 | Model)? = at or caster
	if where and playable(key) then
		local source = if type(data.c) == "string" then data.c else nil
		SfxController.Play(key, where, SfxController.WhoOf(caster), source, volumeMul)
	end
end

local function styleOf(skill: Skill, data: Data): string
	local element = if type(data.el) == "string" then data.el else skill.element
	return SkillJuiceData.styleOf(skill.class, skill.type, element)
end

function SkillSounds.phase(skill: Skill, phase: string, at: Vector3?, caster: Model?, data: Data)
	play(`skill.{skill.id}.{phase}`, at, caster, data)
end

-- Whether the skill's own sound is the release of the weapon in hand (it plays the moment the shot leaves).
function SkillSounds.released(skill: Skill): boolean
	return playable(`skill.{skill.id}.crossbow`)
end

function SkillSounds.launch(skill: Skill, entry: Entry?, at: Vector3?, caster: Model?, data: Data)
	local key = SfxRules.skillKey(skill, if entry then entry.sound else nil, playable)
	if key then
		play(SfxRules.heldKey(key, weaponType(caster), playable), at, caster, data)
	end
end

-- The tail after our own heavy blow (Data/SkillJuice.WEIGHTS `tail`): low, quiet, the first to lose its voice; a phone
-- has ten voices and plays at most one.
local function tail(skill: Skill, at: Vector3?, caster: Model?, data: Data)
	local weight = SkillJuiceData.WEIGHTS[SkillJuice.weightOf(skill.id)]
	local count = if weight then weight.tail or 0 else 0
	if count <= 0 or not caster or SfxController.WhoOf(caster) ~= "own" then
		return
	end
	local key = `skill.tail.{styleOf(skill, data)}`
	for i = 1, if Pool.isTouch() then 1 else count do
		Clock.after(
			CFG.tailDelay + (i - 1) * CFG.tailGap,
			play,
			key,
			at,
			caster,
			data,
			if i > 1 then CFG.tailSecond else 1
		)
	end
end

function SkillSounds.blow(skill: Skill, entry: Entry?, at: Vector3?, caster: Model?, data: Data)
	SkillSounds.launch(skill, entry, at, caster, data)
	tail(skill, at, caster, data)
end

-- `later`: a further shot of the same cast (no tail of its own).
function SkillSounds.arrive(skill: Skill, at: Vector3?, caster: Model?, data: Data, later: boolean)
	if not at then
		return
	end
	local style = styleOf(skill, data)
	local key = SkillJuice.impactKey(style, playable)
	if key then
		play(key, at, caster, data)
	end
	local layer = SkillJuiceData.IMPACT_LAYERS[style]
	if layer then
		play(layer, at, caster, data)
	end
	if not later then
		tail(skill, at, caster, data)
	end
end

function SkillSounds.waves(skill: Skill, count: number, first: number, at: Vector3?, caster: Model?, data: Data)
	if not playable(`skill.{skill.id}.wave`) then
		return
	end
	for wave = 2, count do
		Clock.after(first + (wave - 1) * (skill.interval or 0.5), SkillSounds.phase, skill, "wave", at, caster, data)
	end
end

function SkillSounds.cast(
	skill: Skill,
	entry: Entry?,
	motion: SkillMotions.Motion?,
	caster: Model,
	data: Data,
	cutOff: () -> boolean
)
	local castTime = tonumber(data.ct)
	local firstAt = if motion then castTime or motion.release or motion.hit else nil
	local own = `skill.{skill.id}.cast`
	local held = weaponType(caster)
	local use = SfxRules.weaponUse(skill)
	local function at(seconds: number, key: string, volumeMul: number?)
		if seconds <= 0 then
			play(key, nil, caster, data, volumeMul)
			return
		end
		Clock.after(seconds, function()
			if not cutOff() and caster.Parent then
				play(key, nil, caster, data, volumeMul)
			end
		end)
	end
	local function focus(every: number, key: string, volumeMul: number?)
		for _, seconds in SfxRules.focusTimes(castTime, every, CFG.focusRest) do
			at(seconds, key, volumeMul)
		end
	end

	if use == "shot" then
		if playable(own .. ".crossbow") then
			-- the long shots have a deeper draw of their own
			focus(CFG.drawEvery, SfxRules.heldKey(own, held, playable))
		else
			at(0, own)
			local draw = SfxRules.skillWeaponKey(skill, held, "start", playable) or "bow.draw"
			focus(CFG.drawEvery, draw, CFG.drawVolume)
		end
		if firstAt and not SkillSounds.released(skill) then
			-- arrows sent up, a horn, a thunderbolt: the string or the trigger under the skill's own sound
			local release = SfxRules.skillWeaponKey(skill, held, "release", playable)
			if release then
				at(firstAt, release)
			end
		end
		return
	end

	local voice = if playable(own) then own else `skill.{skill.id}.voice`
	local voiced = playable(own) or SkillJuice.voiced(skill.id, firstAt, playable)
	if use == "strike" and firstAt then
		local swing = SfxRules.skillWeaponKey(skill, held, "swing", playable)
		if swing then
			at(0, own) -- the leap of Earthquake and Titan's Wrath
			at(math.max(0, firstAt + (if entry then entry.coreDelay or 0 else 0) - CFG.swingLead), swing)
			return
		end
	end
	if not voiced then
		return
	end
	local lead = SkillJuiceData.VOICES[styleOf(skill, data)].lead
	if castTime then
		focus(CFG.focusEvery, voice)
	elseif lead and firstAt and voice ~= own then
		at(math.max(0, firstAt - lead), voice)
	else
		at(0, voice)
	end
end

return SkillSounds
