--!strict
-- Skill juice (owner 2026-11-10, Data/SkillJuice): the pure choices behind Vfx/Juice. For every active skill: its style
-- (class and element), weight (light / medium / heavy / signature), whether its blow helps (support: the punch lifts), where its
-- flare shows (a hand or the weapon's tip) and when (the cast's start, or the release of a gathered spell), our own
-- camera kick; how many particles a layer gets on this device and graphics level, whether a light may show, how much a
-- blow shakes a camera at a distance, and whether the cast voice (Data/Sfx skill.<id>.voice) plays.
-- Owner 2026-11-10 (DECYZJE: fewer particles on lower graphics, on a phone and for other players; in group fights on a
-- phone the juice took the shared effect pools, so skill pieces, hit sparks and boss breaths were dropped): which
-- layers a flare and a punch play (flareLayers / punchLayers: the extras only for our own skills near the camera, a
-- later wave of the same cast only its core and ring) and whether a layer may take one more of a pool (room: never the
-- reserve of the device's limit, Config.Vfx.juice.reserve); which strike of a storm is its first (stormCast /
-- firstStrike, per caster and skill); what each of the punches one cast lands at once plays (momentPunch: one in full,
-- a few beats, then none).

local Config = require("../Config")
local GraphicsLevel = require("./GraphicsLevel")
local HitFx = require("../Data/HitFx")
local SgVfxPieces = require("../Data/SgVfxPieces")
local SkillJuiceData = require("../Data/SkillJuice")
local SkillTypes = require("../Data/Skills/Types")
local SkillVfx = require("../Data/SkillVfx")

local SkillJuice = {}

-- A skill (Data/Skills SkillDef) and its look (Data/SkillVfx entry); tests pass the real ones.
export type SkillLike = SkillTypes.SkillDef
export type EntryLike = SkillVfx.Entry

export type Plan = {
	style: string, -- Data/SkillJuice.STYLES key
	weight: string, -- Data/SkillJuice.WEIGHTS key
	support: boolean, -- the blow helps: the punch lifts (motes rise; no puff, chips or kick of its own)
	anchor: string, -- "l" | "r" | "both" | "weapon": where the flare shows
	flareAt: string, -- "start" (the cast event) | "release" (a gathered spell: when it is let go)
	shake: number, -- our own camera kick when the blow lands (0 = none)
	lit: boolean, -- the skill's own pieces flash lights of their own: the juice adds none (SkillJuice.ownLight)
}

local LIGHTER: { [string]: string } = { signature = "heavy", heavy = "medium", medium = "light", light = "light" }

-- The weight of a skill (2026-12-23: Data/SkillJuice.WEIGHT_OF names every active one); medium for one it does not know.
function SkillJuice.weightOf(skillId: string): string
	return SkillJuiceData.WEIGHT_OF[skillId] or "medium"
end

-- Whether a weight is one of the big blows (heavy, signature).
function SkillJuice.isBig(weight: string): boolean
	return weight == "heavy" or weight == "signature"
end

-- (Studio round 15, 2026-12-09: under Rend three warm lights stacked, the juice's flare and punch over the heart's
-- own, and lit the floor coral) whether a skill drawing its own look (`sg`) flashes lights of its own: any piece of
-- its gathering, release or blow with a light in its cost (Data/SgVfxPieces). Such a skill gets no juice light; one
-- whose pieces have none (an archer's shot) keeps it.
local function anyLit(list: { string }?): boolean
	if not list then
		return false
	end
	for _, name in list do
		local spec = SgVfxPieces[name]
		if spec and spec.cost.lights > 0 then
			return true
		end
	end
	return false
end

function SkillJuice.ownLight(entry: EntryLike?): boolean
	if not entry or entry.sg ~= true then
		return false
	end
	return anyLit(entry.castFx)
		or anyLit(entry.releaseFx)
		or anyLit(entry.impact)
		or anyLit(entry.strike)
		or anyLit(entry.land)
end

-- One step lighter (later waves, further targets, later links of a chain).
function SkillJuice.lighter(weight: string): string
	return LIGHTER[weight] or "light"
end

-- Where the flare shows: SkillVfx.launch, else the glowing hand, else by class (the Hunter's bow is in the left hand,
-- a trap leaves the right one; the Cleric heals from the left hand; everything else from the weapon's tip).
function SkillJuice.anchorOf(skill: SkillLike, entry: EntryLike?): string
	if entry then
		if entry.launch then
			return entry.launch
		end
		if entry.glow then
			return entry.glow.hand
		end
	end
	if skill.class == "Hunter" then
		return if skill.type == "trap" then "r" else "l"
	end
	if skill.class == "Cleric" and SkillJuiceData.HEALS[skill.type] then
		return "l"
	end
	return "weapon"
end

-- Our own camera kick of a skill: its SkillVfx.shake, at least the weight's (support blows: only their own).
function SkillJuice.ownShake(weight: string, support: boolean, entryShake: number?): number
	local own = entryShake or 0
	if support then
		return own
	end
	local w = SkillJuiceData.WEIGHTS[weight]
	return math.max(own, if w then w.shake else 0)
end

-- The whole juice of a skill whose look takes `element` (the event's weapon element of an adaptive skill, else nil =
-- the skill's own).
function SkillJuice.plan(skill: SkillLike, entry: EntryLike?, element: any): Plan
	local el = if type(element) == "string" then element else skill.element
	local weight = SkillJuice.weightOf(skill.id)
	local support = SkillJuiceData.SUPPORT[skill.type] == true
	local castFx = if entry then entry.castFx else nil
	return {
		style = SkillJuiceData.styleOf(skill.class, skill.type, el),
		weight = weight,
		support = support,
		anchor = SkillJuice.anchorOf(skill, entry),
		flareAt = if castFx and #castFx > 0 then "release" else "start",
		shake = SkillJuice.ownShake(weight, support, if entry then entry.shake else nil),
		lit = SkillJuice.ownLight(entry),
	}
end

-- Particle layers a cast may go without (owner 2026-11-10, the juice gives way): the "extra" ones (the flare's motes,
-- the punch's puff and chips) play only for our own skills near the camera, the "spray" (the punch's burst) also for
-- others' skills near the camera and our own far / low ones; a far skill of another player shows its core and ring.
local OPTIONAL: { [string]: string } = { motes = "extra", puff = "extra", chips = "extra", burst = "spray" }

-- Whether the particle `layer` (a Data/SkillJuice weight field: motes, burst, puff, chips) plays for a cast that is
-- `simple` (far away or low graphics) and `own` (ours); nil and unknown layers always do.
function SkillJuice.layerOn(layer: string?, simple: boolean, own: boolean): boolean
	local kind = if layer then OPTIONAL[layer] else nil
	if kind == "extra" then
		return own and not simple
	elseif kind == "spray" then
		return own or not simple
	end
	return true
end

-- Particles of a layer: `base` (the count on high) x the graphics level's particle share (W29), half when `simple` (far
-- away or low graphics), x othersShare for another player's skill, x touchShare on a phone; at least 1 when base > 0,
-- at most maxParticles and `cap` (the device's Config.Vfx.maxBurst). A `layer` the cast goes without (layerOn) gets 0,
-- so it takes no holder at all.
function SkillJuice.count(
	base: number,
	quality: any,
	simple: boolean,
	own: boolean,
	touch: boolean,
	cap: number?,
	layer: string?
): number
	if base <= 0 or not SkillJuice.layerOn(layer, simple, own) then
		return 0
	end
	local cfg = Config.Vfx.juice
	local share = GraphicsLevel.get(quality).particles
	if simple then
		share *= 0.5
	end
	if not own then
		share *= cfg.othersShare
	end
	if touch then
		share *= cfg.touchShare
	end
	local limit = math.min(cfg.maxParticles, cap or cfg.maxParticles)
	return math.clamp(math.floor(base * share + 0.5), 1, limit)
end

-- Whether a juice light may show: never simple or on low graphics; our own skills always, others' only big ones.
function SkillJuice.lightOn(quality: any, simple: boolean, own: boolean, weight: string): boolean
	if simple or quality == "low" then
		return false
	end
	return own or SkillJuice.isBig(weight)
end

-- What a flare or a punch plays besides its core, which always plays (Vfx/Juice draws exactly this; tests/SkillLooks
-- counts the holders). A particle count of 0 is no layer.
export type Layers = {
	motes: number, -- the flare's particles
	rays: boolean, -- the punch's rays of light round the core (holy)
	spray: number, -- the punch's spray of the style's particles
	puff: number, -- the punch's puff of dust, smoke or mist
	ring: boolean, -- the punch's ring on the ground (a ground image)
	chips: number, -- the punch's chips of rock or wood (heavy blows)
	arcs: number, -- the punch's short lightning arcs (beams)
	light: boolean, -- the fading PointLight
}

-- How this client sees a block: settings.quality, far away or low graphics, our own skill, a phone and the device's
-- particles per Emit (Config.Vfx.maxBurst).
export type View = { quality: any, simple: boolean, own: boolean, touch: boolean, cap: number? }

local function noLayers(): Layers
	return { motes = 0, rays = false, spray = 0, puff = 0, ring = false, chips = 0, arcs = 0, light = false }
end

local function layerCount(base: number, view: View, layer: string): number
	return SkillJuice.count(base, view.quality, view.simple, view.own, view.touch, view.cap, layer)
end

-- The flare of a cast of `weight`: its core, the motes of our own skill near the camera, a light (lightOn).
function SkillJuice.flareLayers(weight: string, view: View): Layers
	local w = SkillJuiceData.WEIGHTS[weight] or SkillJuiceData.WEIGHTS.medium
	local out = noLayers()
	out.motes = layerCount(w.motes, view, "motes")
	out.light = SkillJuice.lightOn(view.quality, view.simple, view.own, weight)
	return out
end

-- The punch of a blow of `style` and `weight` (`support`: a helping blow, no puff, chips or arcs). Owner 2026-11-10
-- (the juice gives way): a `later` wave of the same cast (circleSelf and per-wave circleTarget waves, a storm's later
-- strikes, a second shot) keeps the beat with its core and ring only; the first one punches fully.
function SkillJuice.punchLayers(style: string, weight: string, view: View, support: boolean, later: boolean): Layers
	local s = SkillJuiceData.STYLES[style] or SkillJuiceData.STYLES.arcane
	local w = SkillJuiceData.WEIGHTS[weight] or SkillJuiceData.WEIGHTS.medium
	local out = noLayers()
	out.ring = s.ring ~= nil
	if later then
		return out
	end
	out.rays = s.rays == true and not view.simple
	out.spray = layerCount(w.burst, view, "burst")
	if not support then
		out.puff = if s.puff then layerCount(w.puff, view, "puff") else 0
		out.chips = if s.chips then layerCount(w.chips, view, "chips") else 0
		if s.arcs and not view.simple and weight ~= "light" then
			out.arcs = if SkillJuice.isBig(weight) then 2 else 1
		end
	end
	out.light = SkillJuice.lightOn(view.quality, view.simple, view.own, weight)
	return out
end

-- Holders or lights of a device `limit` the juice never takes: `share` of it, rounded up (Config.Vfx.juice.reserve).
function SkillJuice.reserve(limit: number, share: number): number
	return math.clamp(math.ceil(limit * share - 1e-9), 0, math.max(0, limit))
end

-- Whether a juice layer may take one more of a pool with `used` of `limit` live: only while the reserve stays free for
-- the skills' own pieces, hit sparks, boss breath layers and telegraph lights (the juice is what gives way).
function SkillJuice.room(used: number, limit: number, share: number): boolean
	return used < limit - SkillJuice.reserve(limit, share)
end

-- The key of one caster's skill in the ledgers below.
local function castKey(casterId: string, skillId: string): string
	return casterId .. "|" .. skillId
end

-- Owner 2026-11-10 (skill juice; review: a skill cast before a storm's first strike landed made that strike a later
-- one, so it lost its full punch and the lead sound and shake): the storms (SkillVfx.strike: Thunderstorm's and
-- Tempest's bolts, Meteor Storm's rocks) still waiting for their first strike, kept per caster and skill in the
-- caller's ledger. A cast of another skill in between neither hides nor resets it (the GCD is 0.5 s, Meteor Storm's
-- first rock lands about 1.35 s after its cast); the first strike takes the entry out.
export type Storms = { [string]: boolean }

-- `casterId` cast the storm `skillId`: its next strike is its first.
function SkillJuice.stormCast(storms: Storms, casterId: string, skillId: string)
	storms[castKey(casterId, skillId)] = true
end

-- Whether a strike of the storm `skillId` by `casterId` is the first of its cast (and marks the cast struck). A strike
-- of a cast whose start this client did not see, or without a caster, counts as a later one.
function SkillJuice.firstStrike(storms: Storms, casterId: string?, skillId: string): boolean
	if not casterId then
		return false
	end
	local key = castKey(casterId, skillId)
	if storms[key] then
		storms[key] = nil
		return true
	end
	return false
end

-- Owner 2026-11-10 (skill juice; review: Snarefield's five snares, a chain's links, a heal's further targets, the
-- springs of one trap, a storm's opening with its first bolt and Shatter's shatter with its hit each punched in full
-- at once, far over the budget of one cast): the punches of one caster's skill that land together, each within
-- Config.Vfx.juice.together s of the one before, are one moment. Its first punch that is not `later` (a later wave,
-- strike or shot, which only keeps the beat) plays in full, the next Config.Vfx.juice.beats only their core and ring
-- (a beat), the rest nothing: the skill's own pieces still play on every target. `moments` is the caller's ledger
-- (momentKey), `now` its clock; moments that passed are forgotten.
export type Moment = { last: number, full: boolean, beats: number }
export type Moments = { [string]: Moment }
export type MomentPunch = "full" | "beat" | "none"

-- The ledger key of `casterId`'s skill `skillId` (no caster: one shared moment per skill, the skills-window preview).
function SkillJuice.momentKey(casterId: string?, skillId: string): string
	return castKey(casterId or "", skillId)
end

-- What the punch landing `now` plays: "full", "beat" (its core and ring) or "none".
function SkillJuice.momentPunch(moments: Moments, key: string, now: number, later: boolean): MomentPunch
	local cfg = Config.Vfx.juice
	for other, m in moments do
		if now - m.last > cfg.together then
			moments[other] = nil
		end
	end
	local m = moments[key]
	if not m then
		m = { last = now, full = false, beats = 0 }
		moments[key] = m
	end
	m.last = now
	if not later and not m.full then
		m.full = true
		return "full"
	end
	if m.beats >= cfg.beats then
		return "none"
	end
	m.beats += 1
	return "beat"
end

-- How hard a blow of `strength` landing `distance` studs away shakes our camera: fading to nothing at shakeRange;
-- others' skills x othersShake, our own at least ownFloor of the strength wherever they land.
function SkillJuice.shakeAt(strength: number?, distance: number, own: boolean): number
	local s = strength or 0
	if s <= 0 then
		return 0
	end
	local cfg = Config.Vfx.juice
	local k = math.max(0, 1 - distance / cfg.shakeRange)
	if own then
		return s * math.max(k, cfg.ownFloor)
	end
	return s * k * cfg.othersShake
end

-- 2026-12-23 (one weight per skill): how the body struck by a skill answers ("dmg" event, CombatFxController). `stop` s
-- it stands still and `lean` x its flinch: the weight's, by the skill's element (Data/HitFx.byElement) and by a throw;
-- `pull` = the skill drags it, so it leans towards the caster. `flash` = the element's flash (nil: the hit recipe's).
-- A boss (`boss`) is neither thrown nor pulled. nil for a skill that has no weight of its own (a passive's proc).
export type Answer = { stop: number, lean: number, pull: boolean, flash: HitFx.ElementFlash?, bossFlash: number? }

function SkillJuice.answer(skill: SkillLike, boss: boolean): Answer?
	local weight = SkillJuiceData.WEIGHT_OF[skill.id]
	if not weight then
		return nil
	end
	local w = SkillJuiceData.WEIGHTS[weight]
	local element = if skill.element
		then HitFx.byElement[skill.element]
		elseif skill.class == "Cleric" then HitFx.byElement.light
		else nil
	-- a helping skill's own damage neither stops the body nor adds to its lean
	local support = SkillJuiceData.SUPPORT[skill.type] == true
	local lean = if support then 1 else w.lean * (if element then element.lean else 1)
	if not boss and skill.knockback then
		lean *= HitFx.throwLean
	end
	return {
		stop = if support then 0 else w.stop * (if element then element.stop else 1),
		lean = math.min(lean, HitFx.leanMax),
		pull = not boss and skill.pull ~= nil and skill.pull ~= false,
		flash = element,
		bossFlash = w.bossFlash,
	}
end

-- Seconds the stop of the CASTER's body lasts when his blow stops a target for `stop` s: a skill of several waves only a
-- light one's, so its motion does not drift behind the server's later waves.
function SkillJuice.casterStop(skill: SkillLike, stop: number): number
	return if (skill.hits or 1) > 1 then math.min(stop, SkillJuiceData.WEIGHTS.light.stop) else stop
end

-- Seconds between the damage of a skill and the moment its picture lands (SkillVfx.coreDelay: Judgement's sword is still
-- falling for 0.13 s), so the body answers the picture. 0 where the server's damage itself comes later: a charge deals
-- it on arrival, a pull after the drag, a landsAfter blow when it lands.
function SkillJuice.answerDelay(skill: SkillLike, entry: EntryLike?): number
	if not entry or entry.landsAfter or skill.type == "charge" or skill.pull then
		return 0
	end
	return entry.coreDelay or 0
end

-- The camera kick of wave `wave` of `waves` whose first one kicks with `base` (nil = none): later waves half, the last one
-- of a Data/SkillJuice.LAST_WAVE_FULL skill in full (an unknown `waves` counts as not the last).
function SkillJuice.waveShake(skillId: string, base: number?, wave: number, waves: number?): number?
	local lastFull = SkillJuiceData.LAST_WAVE_FULL[skillId]
	if not base or (wave <= 1 and not lastFull) then
		return base
	end
	if lastFull and wave == waves then
		return base
	end
	-- (2026-12-23: a skill saving itself for the last blow opens lightest)
	return base * (if wave <= 1 then 0.375 else 0.5)
end

-- Whether the cast voice skill.<id>.voice plays: it has an id, the skill has no wind-up sound of its own
-- (skill.<id>.cast with an id) and the first blow or shot comes at least voiceGap s after the cast (`firstAt`).
-- `playable` is Data/Sfx.playable (injected for tests).
function SkillJuice.voiced(skillId: string, firstAt: number?, playable: (string) -> boolean): boolean
	if playable(`skill.{skillId}.cast`) or not playable(`skill.{skillId}.voice`) then
		return false
	end
	return (firstAt or 0) >= Config.Vfx.juice.voiceGap
end

-- The sound of a projectile of `style` arriving (Data/Sfx skill.impact.<style>), nil when the style has none.
function SkillJuice.impactKey(style: string, playable: (string) -> boolean): string?
	local key = `skill.impact.{style}`
	return if playable(key) then key else nil
end

return SkillJuice
