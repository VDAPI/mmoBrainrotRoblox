--!strict
-- The Hunter's falcon (S77, ROZWOJ 11.5): a damage loop scheduled with task.delay and guarded by a token, so a stopped
-- or replaced falcon never strikes again. Royal Falcon (keystone hook `royalFalcon`) stays until the fight is over.
-- Not a character: it cannot be hit, has no HP and draws no attention by itself; clients draw the bird from the
-- events (falconStrike / falconDive / falconCircle / falconEnd, each with `d` = seconds to keep it, `b` = 2 for the
-- second bird).
-- Hunter A P4 (lowca/A/PROJEKT §3, Logic/Falcon, Data/HunterRules.Falcon): up to two birds per player, in slots:
--   "cast"   the Bow's Falcon (K2) as before (no falconCompanion hook)
--   "perm"   the Falconer's permanent falcon (hook falconCompanion; Services/HunterFalconService releases it in combat
--            and it flies away RULES.linger s out of combat or when the hook is gone)
--   "second" the Bow's Falcon while the permanent one is on: a second bird for RULES.secondBirdDuration s (b = 2)
-- Leaks: the only places that schedule are `begin` (the first strike) and `tick` (the next one), always with the
-- slot's token; `stop` / stopSlot and a new start of the slot drop the state, so a pending tick returns at once. No
-- while loops: task.delay(tick, player, slot, token). Died, CharacterLeaving and PlayerRemoving (SkillService) call
-- `stop`. A tick schedules the next one before it strikes, so an error in a strike never breaks the chain without a
-- stop.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Context = require(script.Parent.Context)
local Falcon = require(ReplicatedStorage.Shared.Logic.Falcon)
local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local PathData = require(ReplicatedStorage.Shared.Data.Paths)

local RULES = HunterRules.Falcon

type Slot = string -- "cast" | "perm" | "second" (a string: the slots table is indexed by field and by key)

type State = {
	token: number, -- bumped on every start; a scheduled tick with an old token returns at once
	slot: Slot,
	ctx: Context.Ctx, -- the Falcon (the cast's effective def and rank; the permanent falcon: SkillService.ContextFor)
	endsAt: number, -- os.clock() of the normal end (the permanent falcon: its start, it ends by lingering)
	interval: number,
	keep: number, -- seconds clients keep the bird after an event
	calmSince: number?, -- Royal Falcon / the permanent falcon: when the hunter left combat
	basePct: number?, -- the permanent falcon: % of a strike before Talons (Logic/Falcon.strikePct)
	bird: number, -- 1 or 2 (the client's bird key)
}

local Companion = {}

local active: { [Player]: { [Slot]: State } } = {}
local nextToken = 0
-- Marked Prey (Logic/Falcon marks): target entity id -> hunter -> expiresAt
local marks: Falcon.Marks = {}
-- Services/HunterFalconService: releases the permanent falcon now (Dive out of combat); nil until it registers
local summoner: ((player: Player) -> boolean)? = nil

local function hook(ctx: Context.Ctx, id: string): number
	return ctx.services.Combat.Hook(ctx.player, id)
end

local function flatDistance(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function birdArg(state: State): number?
	return if state.bird == 2 then 2 else nil
end

-- ROZWOJ 11.5: the hunter's current target within `range`, read on every strike; without one the nearest monster
-- within `radius` that the hunter or the party is already fighting (threat table), so the falcon never starts a
-- fight by itself. A player is a target only when selected (isEnemy checks Pvp.CanAttack).
local function pickTarget(state: State): any
	local ctx = state.ctx
	local origin = ctx.root.Position
	local Entity = ctx.services.Entity
	local selected = ctx.services.Combat.GetTarget(ctx.player)
	local at = selected and Entity.Position(selected)
	if at and ctx.isEnemy(selected) and flatDistance(at, origin) <= (ctx.skill.range or 0) then
		return selected
	end
	local party = ctx.services.Party.Allies(ctx.player) -- S126: the help group
	local best, bestDistance = nil, math.huge
	for _, entity in Entity.QueryMonsters(origin, ctx.skill.radius or 0) do
		local position = Entity.Position(entity)
		local monster = entity.monster
		if not position or not monster or not ctx.isEnemy(entity) then
			continue
		end
		local fighting = false
		for _, member in party do
			if monster.threat[member] ~= nil then
				fighting = true
				break
			end
		end
		local distance = flatDistance(position, origin)
		if
			fighting
			and distance <= (ctx.skill.radius or 0)
			and (distance < bestDistance or (distance == bestDistance and best and entity.id < best.id))
		then
			best, bestDistance = entity, distance
		end
	end
	return best
end

-- Hunter A: what a falcon's touch leaves on an enemy it reached (not dodged): Marked Prey's mark and, for a dive,
-- Blinding (misfortune), Torment (heal cut on a player) and, from the Dive skill only (`interrupt`), Whistle (breaks a
-- player's channel like Rebuke; monsters have no casts to break). `ctx` is the cast that reached it.
function Companion.touch(ctx: Context.Ctx, target: any, dive: boolean, interrupt: boolean)
	if hook(ctx, "falconMark") > 0 then
		Falcon.mark(marks, target.id, ctx.player, os.clock())
	end
	if not dive then
		return
	end
	if hook(ctx, "diveBlind") > 0 then
		ctx.applyEffect(target, {
			kind = "misfortune",
			duration = RULES.blindDuration,
			value = RULES.blindMiss,
			category = "enemyMiss",
		})
	end
	if hook(ctx, "diveHealCut") > 0 and target.kind == "player" then
		-- a marker that only cuts heals and shields (StatusEffectService.HealCut); a cleansable debuff
		ctx.services.StatusEffect.Apply(target, "torment", {
			duration = RULES.healCutDuration,
			value = RULES.healCut,
			healCut = RULES.healCut,
			source = ctx.player,
			skillId = "falconDive",
		})
	end
	if interrupt and hook(ctx, "diveInterrupt") > 0 and target.kind == "player" and target.player then
		ctx.services.Interrupt(target.player)
	end
end

local function strike(state: State, target: any, pct: number, dive: boolean, royalStun: boolean)
	local ctx = state.ctx
	-- consumeShot = false: Camouflage's / Draw a Bead's guaranteed crit and Disengage's next shot stay for the hunter;
	-- primary: 10B splash (onHit); noProc: not a weapon (no item on-hit effects, no Weak Spot)
	local result = ctx.damage(target, pct, { consumeShot = false, primary = true, noProc = true })
	if result and not result.dodged then
		ctx.applyEffects(target, "enemy") -- 5B: the slow
		if hook(ctx, "royalFalcon") > 0 then
			ctx.services.Combat.Spot(ctx.player, target) -- the Royal Falcon spots
		end
		if royalStun and target.kind == "monster" then
			ctx.services.StatusEffect.Apply(target, "stun", {
				duration = PathData.HOOK_RULES.royalFalcon.stun,
				source = ctx.player,
				skillId = ctx.skill.id,
				notBoss = true,
			})
		end
		Companion.touch(ctx, target, dive, false)
	end
	-- 11.5: in PvP a strike (even a dodged one: the bird has seen them) ends Camouflage
	if result and target.kind == "player" then
		ctx.services.StatusEffect.Remove(target, "camouflage")
	end
	ctx.fx({ v = if dive then "falconDive" else "falconStrike", t = target.id, d = state.keep, b = birdArg(state) })
end

-- % of one strike of `state`, read on every tick (nodes may change mid-fight). Talons on every bird.
local function strikePct(state: State): number
	local ctx = state.ctx
	local talons = if hook(ctx, "falconTalons") > 0 then RULES.talonsMul else 1
	local base = state.basePct
	if base then
		return base * talons
	end
	return ctx.value("dmg") * (1 + hook(ctx, "falconDamage") / 100) * talons
end

local function stopSlot(player: Player, slot: Slot, silent: boolean?)
	local slots = active[player]
	local state = slots and slots[slot]
	if not slots or not state then
		return
	end
	slots[slot] = nil
	if next(slots) == nil then
		active[player] = nil
	end
	-- bird 1 is shared by "perm" and "cast": it stays while the other one still flies
	if not silent and (state.bird == 2 or not (slots.perm or slots.cast)) then
		state.ctx.fx({ v = "falconEnd", b = birdArg(state) })
	end
end

local function tick(player: Player, slot: Slot, token: number)
	local slots = active[player]
	local state = slots and slots[slot]
	if not state or state.token ~= token then
		return
	end
	local ctx = state.ctx
	if not player.Parent or not ctx.root.Parent or ctx.services.Resource.IsDead(player) then
		Companion.stop(player)
		return
	end
	local now = os.clock()
	local permanent = slot == "perm"
	-- read on every tick: the keystone or the node may have been refunded
	if permanent and hook(ctx, "falconCompanion") <= 0 then
		stopSlot(player, slot)
		return
	end
	if permanent or (slot == "cast" and hook(ctx, "royalFalcon") > 0) then
		if ctx.services.Resource.InCombat(player) then
			state.calmSince = nil
		else
			state.calmSince = state.calmSince or now
		end
		local calm = state.calmSince
		local linger = if permanent then RULES.linger else PathData.HOOK_RULES.royalFalcon.linger
		if now >= state.endsAt and calm ~= nil and now - calm >= linger then
			stopSlot(player, slot)
			return
		end
	elseif now >= state.endsAt then
		stopSlot(player, slot)
		return
	end
	-- Lord of the Hunt: the permanent falcon dives every RULES.sovereignDive s (read on every tick)
	local sovereign = if permanent then hook(ctx, "sovereign") else 0
	local interval = if permanent then Falcon.interval(sovereign) else state.interval
	-- at most one pending tick per slot, scheduled before the strike (see the header)
	task.delay(interval, tick, player, slot, token)
	local target = if ctx.services.Zone.GetPvpZone(player) == "green" then nil else pickTarget(state)
	if target then
		local dive = Falcon.strikeIsDive(sovereign)
		strike(state, target, strikePct(state) * (if dive then RULES.autoDiveMul else 1), dive, false)
	else
		ctx.fx({ v = "falconCircle", d = state.keep, b = birdArg(state) })
	end
end

local function begin(ctx: Context.Ctx, slot: Slot, duration: number, interval: number, delay: number, basePct: number?)
	local player = ctx.player
	nextToken += 1
	local state: State = {
		token = nextToken,
		slot = slot,
		ctx = ctx,
		endsAt = os.clock() + duration,
		interval = interval,
		keep = delay + interval + 1,
		calmSince = nil,
		basePct = basePct,
		bird = if slot == "second" then 2 else 1,
	}
	local slots = active[player]
	if not slots then
		slots = {}
		active[player] = slots
	end
	slots[slot] = state
	ctx.fx({ t = ctx.caster.id, d = state.keep, b = birdArg(state) })
	task.delay(delay, tick, player, slot, state.token)
end

-- Releases the falcon of this cast of the Bow's Falcon (a new cast replaces the running one; the client keeps its
-- bird). With the permanent falcon's node it is the second bird for RULES.secondBirdDuration s.
function Companion.start(ctx: Context.Ctx)
	local rules = PathData.HOOK_RULES.royalFalcon
	local interval = math.max(rules.minInterval, (ctx.skill.interval or 2) * (1 - hook(ctx, "falconInterval") / 100))
	local delay = ctx.skill.delay or 1
	local second = Falcon.secondBird(hook(ctx, "falconCompanion"))
	if second then
		begin(ctx, "second", second, interval, delay, nil)
		return
	end
	local royal = hook(ctx, "royalFalcon") > 0
	local duration = ctx.scaled(ctx.skill.duration) + (if royal then 0 else hook(ctx, "falconBond"))
	begin(ctx, "cast", duration, interval, delay, nil)
end

-- The permanent falcon (Services/HunterFalconService): `ctx` of the Falcon at the falcon's rank, `basePct` its strike %
-- before Talons. Nothing when one already flies.
function Companion.startPermanent(ctx: Context.Ctx, basePct: number)
	local slots = active[ctx.player]
	if slots and slots.perm then
		return
	end
	local interval = Falcon.interval(hook(ctx, "sovereign"))
	begin(ctx, "perm", 0, interval, math.min(1, interval), basePct)
end

-- Ends every falcon of the player; `silent` skips the fly-away events (the player is gone).
function Companion.stop(player: Player, silent: boolean?)
	local slots = active[player]
	if slots then
		for _, slot in { "second", "cast", "perm" } :: { Slot } do
			stopSlot(player, slot, silent)
		end
	end
	Falcon.unmark(marks, player)
end

-- The bird that answers a dive: the permanent falcon, else the cast's, else the second bird.
local function birdOf(player: Player): State?
	local slots = active[player]
	if not slots then
		return nil
	end
	return slots.perm or slots.cast or slots.second
end

-- Royal Falcon (ROZWOJ 11.5): Hunter's Mark sends it diving on the marked target, rules.dive % (+ bondDive points
-- per falconBond second) and a stun on monsters (not bosses). Never moves the strike schedule.
function Companion.dive(player: Player, target: any)
	local slots = active[player]
	local state = slots and slots.cast
	if not state or not target or hook(state.ctx, "royalFalcon") <= 0 then
		return
	end
	local rules = PathData.HOOK_RULES.royalFalcon
	local ctx = state.ctx
	local pct = (rules.dive + hook(ctx, "falconBond") * rules.bondDive) * (1 + hook(ctx, "falconDamage") / 100)
	strike(state, target, pct, true, true)
end

-- Hunter A (Perfect Duet): a dive of the player's bird outside its schedule, a strike x RULES.autoDiveMul with the
-- dive's touch (no Whistle). False without a bird or an enemy target.
function Companion.autoDive(player: Player, target: any): boolean
	local state = birdOf(player)
	if not state or not target or not state.ctx.isEnemy(target) then
		return false
	end
	if state.ctx.services.Zone.GetPvpZone(player) == "green" then
		return false
	end
	strike(state, target, strikePct(state) * RULES.autoDiveMul, true, false)
	return true
end

-- Hunter A: Dive's flight (Types/Support.falconDive deals the damage with its own cast): the event of the bird that
-- answers it, drawn with `ctx`'s skill (the Dive cast). False without a bird.
function Companion.flyDive(ctx: Context.Ctx, target: any): boolean
	local state = birdOf(ctx.player)
	if not state then
		return false
	end
	ctx.fx({ v = "falconDive", t = target.id, d = state.keep, b = birdArg(state) })
	return true
end

-- Whether the player has a falcon now; with `summon` the permanent falcon is released at once when its node is on
-- (Dive out of combat: the hunter is just starting the fight).
function Companion.ready(player: Player, summon: boolean?): boolean
	if active[player] ~= nil then
		return true
	end
	local fn = summoner
	if summon and fn then
		return fn(player)
	end
	return false
end

-- Services/HunterFalconService: who releases the permanent falcon on demand.
function Companion.setSummoner(fn: (player: Player) -> boolean)
	summoner = fn
end

function Companion.active(player: Player): boolean
	return active[player] ~= nil
end

function Companion.hasPermanent(player: Player): boolean
	local slots = active[player]
	return slots ~= nil and slots.perm ~= nil
end

-- Marked Prey: drops the marks on a target that is gone (a killed monster) / every expired mark (Falcon.sweep).
function Companion.forgetTarget(targetId: string)
	marks[targetId] = nil
end

function Companion.sweepMarks()
	Falcon.sweep(marks, os.clock())
end

-- Marked Prey: the hunters whose falcon marked `targetId` (entity id) and whose mark still lasts.
function Companion.markers(targetId: string): { Player }
	if marks[targetId] == nil then
		return {}
	end
	return Falcon.markers(marks, targetId, os.clock()) :: any
end

return Companion
