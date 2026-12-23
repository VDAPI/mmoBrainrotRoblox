--!strict
-- Sound effect rules (S111, DESIGN-16 §3): which Data/Sfx key an event plays and how the client mixes them. Pure
-- (Lune): random numbers come in as u in [0, 1) from the caller (SfxController uses client randomness, not Logic/Rng),
-- times as seconds, the config as Config.Sfx.

local AttackMotions = require("../Data/AttackMotions")
local Sfx = require("../Data/Sfx")
local SkillTypes = require("../Data/Skills/Types")

local SfxRules = {}

export type Who = "own" | "party" | "other"
-- One positional voice of the pool (SfxController keeps its Sound beside it).
export type Voice = { busy: boolean, priority: number, startedAt: number }
export type AttackKeys = { start: string?, swing: string?, release: string? }
-- A skill as far as its sound goes (Data/Skills SkillDef fits).
export type SkillLike = { id: string, type: SkillTypes.SkillType, delivery: ("melee" | "ranged")? }
-- The part of Config.Sfx the volume reads.
export type MixConfig = { priorityVolume: { [string]: number }, lowQualityOther: number }

-- Priority of a sound by who caused it: our own beats the party's, the party's beats everyone else's.
SfxRules.PRIORITY = table.freeze({ own = 3, party = 2, other = 1 }) :: { [string]: number }

-- The weapon key of a slot ("start" | "swing" | "release" | "hit") of `weaponType` when it can play (owner
-- 2026-12-08: a crossbow sounds like a crossbow), else nil. `playable` is Sfx.playable (injected for tests).
function SfxRules.weaponKey(weaponType: string?, slot: string, playable: (string) -> boolean): string?
	local group = if weaponType then Sfx.WEAPON_GROUP[weaponType] else nil
	if not group then
		return nil
	end
	local key = `weapon.{group}.{slot}`
	return if playable(key) then key else nil
end

-- Keys of a basic attack (S113: one source, Data/AttackMotions.SFX, a combo step's `sfx` over it): `start` at the
-- start of the windup, `swing` at the start of the blow (windup end), `release` when the arrow / bolt / spell leaves
-- (SERVER_HIT). An unknown motion sounds like fists. Owner 2026-12-08: with `weaponType` (and `playable`) the weapon
-- group's own keys (Data/Sfx.WEAPON_GROUP) win over the motion's and the step's, slot by slot, when they can play.
function SfxRules.attackKeys(
	motion: string,
	step: number?,
	weaponType: string?,
	playable: ((string) -> boolean)?
): AttackKeys
	local base = AttackMotions.SFX[motion] or AttackMotions.SFX.unarmed
	local def = AttackMotions.motions[motion]
	local own = if def and step then def.steps[((math.max(1, math.floor(step)) - 1) % #def.steps) + 1].sfx else nil
	local o: AttackKeys = own or {}
	local keys: AttackKeys =
		{ start = o.start or base.start, swing = o.swing or base.swing, release = o.release or base.release }
	if weaponType and playable then
		keys.start = SfxRules.weaponKey(weaponType, "start", playable) or keys.start
		keys.swing = SfxRules.weaponKey(weaponType, "swing", playable) or keys.swing
		keys.release = SfxRules.weaponKey(weaponType, "release", playable) or keys.release
	end
	return keys
end

-- 2026-12-23 (docs/zespol/animacje/E00 P5): how a skill uses the weapon in hand: "strike" (a Warrior's damaging blow: a
-- swing before it, the weapon's hit on what it strikes), "shot" (a Hunter's arrow or bolt: a draw, a release, a hit),
-- nil for spells, shouts, stances, traps and the falcon.
export type WeaponUser = { id: string, class: string, type: SkillTypes.SkillType, values: { [string]: any } }
local STRIKES: { [string]: boolean } = { target = true, cone = true, circleSelf = true, charge = true }
local SHOTS: { [string]: boolean } = { projectile = true, line = true, cone = true, circleTarget = true }
function SfxRules.weaponUse(skill: WeaponUser): ("strike" | "shot")?
	if skill.class == "Warrior" and STRIKES[skill.type] and skill.values.dmg ~= nil then
		return "strike"
	elseif skill.class == "Hunter" and SHOTS[skill.type] then
		return "shot"
	end
	return nil
end

-- The weapon key of `slot` a skill plays with `weaponType` in hand (Sfx.SKILL_GROUP over the weapon's own group).
function SfxRules.skillWeaponKey(
	skill: WeaponUser,
	weaponType: string?,
	slot: string,
	playable: (string) -> boolean
): string?
	if SfxRules.weaponUse(skill) == nil then
		return nil
	end
	local group = Sfx.SKILL_GROUP[skill.id]
	if group then
		local key = `weapon.{group}.{slot}`
		return if playable(key) then key else nil
	end
	return SfxRules.weaponKey(weaponType, slot, playable)
end

-- `key`, or its crossbow take `<key>.crossbow` when a crossbow is in hand and it can play.
function SfxRules.heldKey(key: string, weaponType: string?, playable: (string) -> boolean): string
	local crossbow = key .. ".crossbow"
	local held = weaponType ~= nil and Sfx.WEAPON_GROUP[weaponType] == "crossbow"
	return if held and playable(crossbow) then crossbow else key
end

-- When the voice of a long focus of `castTime` s sounds: at 0, then every `every` s, never in the last `rest` s.
function SfxRules.focusTimes(castTime: number?, every: number, rest: number): { number }
	local times = { 0 }
	local at = every
	while castTime and every > 0 and at <= castTime - rest + 1e-6 do
		table.insert(times, at)
		at += every
	end
	return times
end

-- Material of a monster hit: the look's hitSound, else the family's, else "flesh".
function SfxRules.material(familyId: string?, hitSound: string?): string
	if hitSound and table.find(Sfx.MATERIALS, hitSound) then
		return hitSound
	end
	local byFamily = if familyId then Sfx.FAMILY_MATERIAL[familyId] else nil
	return byFamily or "flesh"
end

-- The hit key of a material: hit.<material> when it has a sound, else hit.flesh (a silent material still sounds like a
-- hit). `playable` is Sfx.playable (injected for tests).
function SfxRules.hitKey(material: string, playable: (string) -> boolean): string
	local key = "hit." .. material
	return if playable(key) then key else "hit.flesh"
end

-- Default sound of every skill kind (Data/Skills/Types SkillType); `passive` has none. `target` and `charge` depend on
-- the delivery (kindDefault).
SfxRules.KIND_DEFAULT = table.freeze({
	target = "skill.default.strike",
	charge = "skill.default.strike",
	projectile = "skill.default.cast",
	chain = "skill.default.cast",
	beam = "skill.default.cast",
	debuff = "skill.default.cast",
	circleSelf = "skill.default.blast",
	circleTarget = "skill.default.blast",
	cone = "skill.default.blast",
	line = "skill.default.blast",
	heal = "skill.default.heal",
	groupHeal = "skill.default.heal",
	hot = "skill.default.heal",
	healZone = "skill.default.heal",
	rune = "skill.default.cast", -- drzewka 2.0 Mag (Runist)
	resurrect = "skill.default.heal",
	buff = "skill.default.buff",
	shield = "skill.default.buff",
	groupBuff = "skill.default.buff",
	shout = "skill.default.buff",
	guard = "skill.default.buff",
	banner = "skill.default.buff",
	channel = "skill.default.buff",
	blink = "skill.default.dash",
	trap = "skill.default.trap",
	companion = "skill.default.call",
}) :: { [string]: string }

local UNKNOWN_KIND = "skill.default.cast"

-- The default key of a skill's kind; nil for passives. A ranged single-target hit is a cast, a charge that is not a
-- melee blow is a dash.
function SfxRules.kindDefault(skill: SkillLike): string?
	if skill.type == "passive" then
		return nil
	end
	if skill.type == "target" and skill.delivery ~= "melee" then
		return "skill.default.cast"
	end
	if skill.type == "charge" and skill.delivery ~= "melee" then
		return "skill.default.dash"
	end
	return SfxRules.KIND_DEFAULT[skill.type] or UNKNOWN_KIND
end

-- The key a skill impact plays: SkillVfx.sound when it is a playable key, else "skill.<id>" when playable, else the
-- default of the skill's kind; nil for passives. `playable` is Sfx.playable (injected for tests). The default may
-- itself be silent (empty ids): then nothing plays.
function SfxRules.skillKey(skill: SkillLike, vfxSound: string?, playable: (string) -> boolean): string?
	if skill.type == "passive" then
		return nil
	end
	if vfxSound and vfxSound ~= "" and playable(vfxSound) then
		return vfxSound
	end
	local own = "skill." .. skill.id
	if playable(own) then
		return own
	end
	return SfxRules.kindDefault(skill)
end

-- Index of the voice to use: a free one, else the one easiest to lose (lowest priority, then oldest) when its
-- priority is <= the new one's; nil = drop the new sound. The pool never grows.
function SfxRules.pickVoice(voices: { Voice }, priority: number): number?
	local best: number? = nil
	for i, voice in voices do
		if not voice.busy then
			return i
		end
		if voice.priority <= priority then
			local current = if best then voices[best] else nil
			if
				current == nil
				or voice.priority < current.priority
				or (voice.priority == current.priority and voice.startedAt < current.startedAt)
			then
				best = i
			end
		end
	end
	return best
end

-- Key of the per-source cooldown record of `key` (lastBySource).
function SfxRules.sourceKey(key: string, source: string): string
	return source .. "|" .. key
end

-- Whether `key` may play now: not within `window` seconds of the same key, and (keys with a cooldown) not within the
-- cooldown of the same key from the same source. The caller records the times (lastByKey[key],
-- lastBySource[sourceKey(key, source)]) when the sound plays.
function SfxRules.allowed(
	lastByKey: { [string]: number },
	lastBySource: { [string]: number },
	key: string,
	source: string?,
	now: number,
	def: Sfx.Def,
	window: number
): boolean
	local last = lastByKey[key]
	if last and now - last < window then
		return false
	end
	local cooldown = def.cooldown
	if cooldown and source then
		local lastFrom = lastBySource[SfxRules.sourceKey(key, source)]
		if lastFrom and now - lastFrom < cooldown then
			return false
		end
	end
	return true
end

-- PlaybackSpeed for u in [0, 1): min + (max - min) * u.
function SfxRules.pitch(def: Sfx.Def, u: number): number
	local low, high = def.pitch[1], def.pitch[2]
	return low + (high - low) * math.clamp(u, 0, 1)
end

-- PlaybackSpeed of the `n`-th play (1, 2, ...) of a key with `turns` (in turn), nil for the others.
function SfxRules.turn(def: Sfx.Def, n: number): number?
	local turns = def.turns
	return if turns and #turns > 0 then turns[(n - 1) % #turns + 1] else nil
end

-- Priority of a play: by who caused it, a `low` key (a blow's tail) under everything.
function SfxRules.priorityOf(def: Sfx.Def, who: Who): number
	return if def.low then 0 else SfxRules.PRIORITY[who] or 1
end

-- Variant index 1..#ids for u in [0, 1), nil when there are no ids.
function SfxRules.variant(def: Sfx.Def, u: number): number?
	local n = #def.ids
	if n == 0 then
		return nil
	end
	return math.clamp(math.floor(u * n) + 1, 1, n)
end

-- Final volume: def.volume * priorityVolume[who] (* lowQualityOther for "other" on low quality).
function SfxRules.volume(def: Sfx.Def, who: Who, lowQuality: boolean, cfg: MixConfig): number
	local factor = cfg.priorityVolume[who] or cfg.priorityVolume.other
	if who == "other" and lowQuality then
		factor *= cfg.lowQualityOther
	end
	return def.volume * factor
end

-- The higher of two priorities (a hit on us is ours even when someone else struck it).
function SfxRules.higher(a: Who, b: Who): Who
	return if (SfxRules.PRIORITY[a] or 1) >= (SfxRules.PRIORITY[b] or 1) then a else b
end

-- Audit R01 P7: the music's volume factor while ducking: 1 before `from`, down to 1 - amount over cfg.fadeIn, held
-- until `untilAt`, back to 1 over cfg.fadeOut.
export type DuckConfig = { amount: number, hold: number, fadeIn: number, fadeOut: number }
function SfxRules.duckFactor(now: number, from: number, untilAt: number, cfg: DuckConfig): number
	if now < from then
		return 1
	end
	local low = 1 - cfg.amount
	if now <= untilAt then
		local t = if cfg.fadeIn > 0 then math.clamp((now - from) / cfg.fadeIn, 0, 1) else 1
		return 1 - cfg.amount * t
	end
	local t = if cfg.fadeOut > 0 then math.clamp((now - untilAt) / cfg.fadeOut, 0, 1) else 1
	return low + cfg.amount * t
end

-- Audit R01 P2: the hoofbeat key of the ground under a mount (Enum.Material name): hard ground clops, the rest is
-- soft; water and air (jumping, swimming) are silent.
SfxRules.HOOF_HARD = table.freeze({
	Asphalt = true,
	Basalt = true,
	Brick = true,
	Cobblestone = true,
	Concrete = true,
	CorrodedMetal = true,
	CrackedLava = true,
	DiamondPlate = true,
	Glacier = true,
	Granite = true,
	Ice = true,
	Limestone = true,
	Marble = true,
	Metal = true,
	Pavement = true,
	Rock = true,
	Salt = true,
	Slate = true,
	Wood = true,
	WoodPlanks = true,
} :: { [string]: boolean })
function SfxRules.hoofKey(material: string?): string?
	if material == nil or material == "Air" or material == "Water" then
		return nil
	end
	return if SfxRules.HOOF_HARD[material] then "mount.hoof.stone" else "mount.hoof.grass"
end

-- Seconds between two hoofbeats at `speed` studs/s (one per cfg.stride studs, at least cfg.minStep), nil when
-- slower than cfg.minSpeed (standing, turning on the spot).
export type HoofConfig = { stride: number, minSpeed: number, minStep: number }
function SfxRules.hoofInterval(speed: number, cfg: HoofConfig): number?
	if speed ~= speed or speed < cfg.minSpeed then
		return nil
	end
	return math.max(cfg.stride / speed, cfg.minStep)
end

return SfxRules
