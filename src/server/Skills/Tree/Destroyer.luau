--!strict
-- Mage tree 2.0, Destroyer direction (drzewka 2.0, zespol/drzewka/mag/A/PROJEKT.md, WDROZENIE.md): the mechanics of the
-- destroyer_* nodes through TreeHooks (Skills/Tree). Pure rules in Logic/TreeDestroyer, numbers in the nodes (hooks
-- below) and Data/Paths/DestroyerRules. Hooks the nodes give (Paths.passiveTotals, 0 = node not active):
--   trunk: spillJumps / spillSlow (Spill, ELEMENT), hordes / hordesMin (Horde Breaker), focusRing (Focused Ring),
--     traceFreeze / traceBolt (Elemental Trail's ice / lightning on top of areaLingering), shards / shardsRadius (the
--     Arcanist's bridge: an Arcane Discharge kill splashes);
--   Doom: burden / burdenCast, gravity, rift, calm / calmWait / calmRadius, detonateBlast / detonateShatter /
--     detonateJumps (ELEMENT), bedrock, doomEcho, apocalypse / apocalypseCap / apocalypseMissiles / apocalypseLock,
--     skyfire (with its modify field), starCrater, doomStar;
--   Storm: chainCd / chainSlow / chainJumps (ELEMENT), tailwind, converge, wrath (other spells too), leap, deluge,
--     cycloneEye, stormBurn / stormGap (Endless Storm), stormHeart, livingBolt, anchoredVortex.
-- Lightning has no status of its own: an adaptive lightning hit of a Destroyer with Spill or Detonation leaves the
-- mark "shocked" (DestroyerRules.shocked s) that Spill, Detonation and Leap read.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Burn = require(Shared.Logic.Burn)
local Elements = require(script.Parent.Parent.Elements)
local Push = require(script.Parent.Parent.Push)
local SkillData = require(Shared.Data.Skills)
local Skills = require(Shared.Logic.Skills)
local TreeDestroyer = require(Shared.Logic.TreeDestroyer)
local Traits = require(Shared.Logic.Traits)

local Rules = TreeDestroyer.Rules
local TreeHooks: any -- Skills/Tree (set in init; requiring it here at load would be a cycle)

local Destroyer: any = { id = "destroyer" }

local VORTEX = "elementalVortex"
local CATACLYSM = "cataclysm"
local BURST = "elementalBurst"
local SHOCKED = "shocked"
local TAG = "destroyer" -- opts.tree of the hits this module deals
local VORTEX_FRESH = 1 -- s a Vortex wave counts as "the Vortex is here" (Cyclone's Eye, Living Bolt)

local ADAPTIVE_SPEC: Traits.ElementSpec = {
	burnPct = SkillData.ADAPTIVE.burnPct,
	burnDuration = SkillData.ADAPTIVE.burnDuration,
	slowPct = SkillData.ADAPTIVE.slowPct,
	slowDuration = SkillData.ADAPTIVE.slowDuration,
	arcPct = SkillData.ADAPTIVE.arcPct,
	arcRadius = SkillData.ADAPTIVE.arcRadius,
	exactTicks = SkillData.ADAPTIVE.exactTicks,
}

local services: any = nil

-- Per cast (weak keys: a ctx lives as long as its waves) ----------------------------------------------------------
type Cast = {
	hits: { [any]: boolean },
	count: number,
	calm: boolean,
	heavy: boolean,
	chained: boolean,
	wrath: number,
	eye: boolean,
	from: Vector3?,
	anchor: any?,
	star: any?,
	endless: boolean,
}
local casts: { [any]: Cast } = setmetatable({} :: any, { __mode = "k" })

local function castOf(ctx: any): Cast
	local c = casts[ctx]
	if not c then
		c = {
			hits = {},
			count = 0,
			calm = false,
			heavy = false,
			chained = false,
			wrath = 0,
			eye = false,
			endless = false,
		}
		casts[ctx] = c
	end
	return c :: Cast
end

-- Per player (TreeHooks.state) ------------------------------------------------------------------------------------
local function stateOf(player: Player): { [string]: any }
	return TreeHooks.state(player, Destroyer.id)
end

local function hook(player: Player, name: string): number
	return services.PassiveHook(player, name)
end

local function now(): number
	return os.clock()
end

-- The data definition's cooldown decides "heavy" (breakpoints and items do not take a spell out of it).
local function isHeavy(skill: any): boolean
	local base = SkillData.get(skill.id)
	return TreeDestroyer.isHeavy(base or skill)
end

local function baseCooldown(skill: any): number
	local base = SkillData.get(skill.id)
	return (base and base.cooldown) or skill.cooldown or 0
end

local function flatDistance(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function alive(player: Player, entity: any): boolean
	if not entity then
		return false
	end
	if entity.kind == "monster" then
		return entity.monster ~= nil and entity.monster:IsAlive() and not entity.monster:LockedFor(player)
	end
	local other = entity.player
	return other ~= nil
		and other ~= player
		and not services.Resource.IsDead(other)
		and (services.Pvp.CanAttack(player, other))
end

-- Enemies of `player` within `radius` (flat) of `at`, except those in `skip`.
local function enemiesNear(player: Player, at: Vector3, radius: number, skip: { [any]: boolean }?): { any }
	local out = {}
	for _, entity in services.Entity.QueryMonsters(at, radius + 2) do
		local p = services.Entity.Position(entity)
		if p and flatDistance(p, at) <= radius and alive(player, entity) and not (skip and skip[entity]) then
			table.insert(out, entity)
		end
	end
	for _, entity in services.Entity.QueryPlayers(at, radius + 2) do
		local p = services.Entity.Position(entity)
		if p and flatDistance(p, at) <= radius and alive(player, entity) and not (skip and skip[entity]) then
			table.insert(out, entity)
		end
	end
	return out
end

local function hpOf(entity: any): number
	if entity.kind == "monster" and entity.monster then
		return entity.monster.hp or 0
	elseif entity.player then
		return (services.Resource.Get(entity.player))
	end
	return 0
end

-- The next chain target from `from` (nearest, or with Converge the one with the most health).
local function pickNext(
	player: Player,
	from: Vector3,
	radius: number,
	skip: { [any]: boolean },
	converge: boolean
): any?
	local list = enemiesNear(player, from, radius, skip)
	local candidates: { TreeDestroyer.Candidate } = {}
	for _, entity in list do
		local p = services.Entity.Position(entity)
		table.insert(candidates, { x = p.X, z = p.Z, hp = hpOf(entity) })
	end
	local index = TreeDestroyer.chainPick({ x = from.X, z = from.Z }, candidates, radius, converge)
	return if index then list[index] else nil
end

-- A hit outside a cast (Spill, Leap): magic, no dodge, no on-hit procs.
local function strike(player: Player, entity: any, pct: number, element: string?): any?
	if pct <= 0 or not alive(player, entity) then
		return nil
	end
	return services.Combat.DealDamage(player, entity, {
		kind = "magic",
		multiplier = pct / 100,
		element = element :: any,
		canDodge = false,
		isSkill = true,
	}, nil, { consumeShot = false, noProc = true, area = true, delivery = "ranged" })
end

local function fx(player: Player, skillId: string, data: { [string]: any })
	local caster = services.Entity.GetPlayerEntity(player)
	data.s = data.s or skillId
	data.c = caster and caster.id
	services.Fx(player, data)
end

local function shock(player: Player, entity: any)
	services.StatusEffect.Apply(
		entity,
		SHOCKED,
		{ duration = Rules.shocked, source = player, skillId = "destroyer_shock" }
	)
end

-- The weapon element's status on `entity` from a hit of `amount` (Leap's blast).
local function elementStatus(player: Player, entity: any, element: string?, amount: number, key: string)
	if element == "lightning" then
		shock(player, entity)
		return
	end
	Elements.apply(services, {
		player = player,
		element = element,
		target = entity,
		hit = amount,
		spec = ADAPTIVE_SPEC,
		skillId = key,
		accumulate = true,
		jump = function(_other: any, _pct: number) end,
	})
end

-- Vortex: where it stands now (a wave in the last VORTEX_FRESH s), nil otherwise.
local function vortexNow(player: Player): { center: Vector3, radius: number, count: number }?
	local v = stateOf(player).vortex
	if v and now() - v.at <= VORTEX_FRESH then
		return v
	end
	return nil
end

-- Elemental Burst charges -------------------------------------------------------------------------------------------
local function burstMax(player: Player): number
	return TreeDestroyer.burstMax(hook(player, "deluge"))
end

local function burstRecharge(): number
	local def = SkillData.get(BURST)
	return (def and def.cooldown) or 4
end

local function burstCharges(player: Player): TreeDestroyer.Charges
	local st = stateOf(player)
	local c = st.burst
	if not c then
		c = TreeDestroyer.newCharges(burstMax(player))
		st.burst = c
	end
	return c
end

local function giveBurst(player: Player)
	local c = burstCharges(player)
	if TreeDestroyer.give(c, now(), burstMax(player), burstRecharge()) then
		services.ReduceCooldown(player, BURST, 1e6)
	end
end

-- Chains (Chain of Elements, Converge, Living Bolt, Storm Heart, Cyclone's Eye) -------------------------------------
local function smallVortex(ctx: any, at: Vector3, percent: number)
	local player = ctx.player
	for _, entity in enemiesNear(player, at, Rules.stormHeartRadius) do
		Push.pull(entity, at)
		ctx.damage(entity, percent * Rules.stormHeartPct / 100, { secondary = true, noAdaptive = true, tree = TAG })
	end
	ctx.fx({ v = "pull", p = at, r = Rules.stormHeartRadius })
end

local function chainFrom(ctx: any, cast: Cast, entity: any, hit: any)
	local player = ctx.player
	local element = ctx.element
	local jumps = math.max(1, math.floor(hook(player, "chainJumps") + 0.5))
	local converge = hook(player, "converge") > 0
	local vortex = vortexNow(player)
	local radius =
		TreeDestroyer.chainRadius(Rules.chainRadius, if vortex then vortex.count else 0, hook(player, "livingBolt"))
	local skip: { [any]: boolean } = table.clone(cast.hits)
	skip[entity] = true
	local current = entity
	local path = { entity.id }
	local st = stateOf(player)
	for _ = 1, jumps do
		local from = services.Entity.Position(current)
		if not from then
			break
		end
		local other = pickNext(player, from, radius, skip, converge)
		if not other then
			break
		end
		skip[other] = true
		table.insert(path, other.id)
		local result =
			ctx.damage(other, hit.percent * Rules.chainPct / 100, { secondary = true, noAdaptive = true, tree = TAG })
		if result and not result.dodged and result.amount > 0 then
			if element == "fire" then
				local tick = Burn.tick(
					result.dotBase or result.amount,
					Rules.chainBurnStacks,
					services.Combat.DotBonus(player, "burn")
				)
				services.Combat.ApplyBurn(player, other, tick, Rules.chainBurnStacks)
			elseif element == "ice" then
				local slow = hook(player, "chainSlow")
				if slow > 0 then
					services.StatusEffect.Apply(other, "slow", {
						duration = Rules.chainSlowDuration,
						value = slow,
						source = player,
						skillId = "destroyer_chain",
						category = "enemySlow",
					})
				end
			elseif element == "lightning" then
				shock(player, other)
			end
		end
		local at = services.Entity.Position(other)
		-- Cyclone's Eye: a jump through the Vortex gives back one Elemental Burst charge (once per cast)
		if at and vortex and not cast.eye and hook(player, "cycloneEye") > 0 then
			if flatDistance(at, vortex.center) <= vortex.radius + 1.5 then
				cast.eye = true
				giveBurst(player)
			end
		end
		-- Storm Heart: every stormHeart-th jump makes a small vortex that pulls
		local every = hook(player, "stormHeart")
		if at and every > 0 then
			local count, burst = TreeDestroyer.heartStep(st.heart or 0, every)
			st.heart = count
			if burst then
				smallVortex(ctx, at, hit.percent)
			end
		end
		current = other
	end
	if #path > 1 then
		ctx.fx({ v = "arc", path = path })
	end
end

-- Detonation (the end of Cataclysm) --------------------------------------------------------------------------------
local function detonate(ctx: any, center: Vector3)
	local player = ctx.player
	local status = services.StatusEffect
	local radius = (ctx.skill.radius or 12) + 2
	local percent = ctx.value("dmg")
	local element = ctx.element
	local inside = enemiesNear(player, center, radius)
	if element == "fire" then
		local blast = hook(player, "detonateBlast")
		if blast <= 0 then
			return
		end
		for _, entity in inside do
			if status.StacksFrom(entity, "burn", player, Burn.KEY) > 0 then
				local at = services.Entity.Position(entity)
				if at then
					ctx.fx({ v = "splash", p = at, r = Rules.detonationRadius })
					for _, other in enemiesNear(player, at, Rules.detonationRadius) do
						ctx.damage(other, percent * blast / 100, { secondary = true, noAdaptive = true, tree = TAG })
					end
				end
			end
		end
	elseif element == "ice" then
		local shatter = hook(player, "detonateShatter")
		if shatter <= 0 then
			return
		end
		for _, entity in inside do
			local frozen = status.Has(entity, "freeze")
			local deep = status.SourceValue(entity, "deepChill", player) > 0
			if frozen or deep then
				ctx.damage(entity, percent * shatter / 100, { secondary = true, noAdaptive = true, tree = TAG })
				if frozen then
					status.Remove(entity, "freeze")
				end
				ctx.fx({ v = "shatter", p = services.Entity.Position(entity), t = entity.id })
			end
		end
	elseif element == "lightning" then
		local jumps = math.floor(hook(player, "detonateJumps") + 0.5)
		if jumps <= 0 then
			return
		end
		local skip: { [any]: boolean } = {}
		for _, entity in inside do
			if not status.HasFrom(entity, SHOCKED, player) then
				skip[entity] = true
			end
		end
		local start: any = nil
		for _, entity in inside do
			if not skip[entity] then
				start = entity
				break
			end
		end
		local current = start
		local path = {}
		for _ = 1, jumps + 1 do
			if not current then
				break
			end
			skip[current] = true
			table.insert(path, current.id)
			ctx.damage(current, percent * Rules.chainPct / 100, { secondary = true, noAdaptive = true, tree = TAG })
			local from = services.Entity.Position(current)
			current = if from then pickNext(player, from, Rules.chainRadius, skip, false) else nil
			if current and not status.HasFrom(current, SHOCKED, player) then
				current = nil
			end
		end
		if #path > 1 then
			ctx.fx({ v = "arc", path = path })
		end
	end
end

-- Rift: a crater that holds the enemies in it ----------------------------------------------------------------------
local function rift(ctx: any, center: Vector3, seconds: number)
	local player = ctx.player
	local radius = ctx.skill.radius or 8
	ctx.fx({ v = "lingering", p = center, r = radius, d = seconds, k = Skills.zoneKind(ctx.element) })
	local checks = math.floor(seconds / Rules.riftTick)
	for i = 1, checks do
		task.delay(i * Rules.riftTick, function()
			if player.Parent == nil then
				return
			end
			for _, entity in enemiesNear(player, center, radius) do
				if services.StatusEffect.IsBossLike(entity) then
					services.StatusEffect.Apply(entity, "slow", {
						duration = Rules.riftTick + 0.2,
						value = Rules.riftBossSlow,
						source = player,
						skillId = "destroyer_rift",
						category = "enemySlow",
					})
				else
					services.StatusEffect.Apply(entity, "root", {
						duration = Rules.riftRoot,
						source = player,
						skillId = "destroyer_rift",
						notBoss = true,
					})
				end
			end
		end)
	end
end

-- Endless Storm: the Vortex goes on while it hits ------------------------------------------------------------------
local function endlessStorm(ctx: any, lastWave: number, startedAt: number)
	local player = ctx.player
	local st = stateOf(player)
	local token = (st.vortexToken or 0)
	local interval = ctx.skill.interval or 0.4
	local radius = ctx.skill.radius or 7
	local gap = hook(player, "stormGap")
	local burn = hook(player, "stormBurn")
	local n = lastWave
	task.spawn(function()
		while true do
			task.wait(interval)
			if player.Parent == nil or st.vortexToken ~= token then
				return
			end
			if services.Resource.IsDead(player) or services.StatusEffect.IsDisabled(ctx.caster) then
				return
			end
			if not TreeDestroyer.stormGoesOn(startedAt, st.vortexHitAt, now(), gap) then
				return
			end
			local mana = TreeDestroyer.stormBurn(services.Stat.GetValue(player, "maxMana"), burn, interval)
			if mana > 0 and not services.Resource.SpendMana(player, mana) then
				return
			end
			n += 1
			local center = Destroyer.waveCenter(ctx, n, ctx.root.Position) or ctx.root.Position
			ctx.fx({ p = center, r = radius, n = n })
			local enemies = ctx.enemiesInCircle(center, radius)
			for _, entity in enemies do
				ctx.damage(entity, ctx.value("dmg"), { areaHits = #enemies })
			end
			Destroyer.onWave(ctx, n, center, enemies, false)
		end
	end)
end

-- TreeHooks ---------------------------------------------------------------------------------------------------------

function Destroyer.init(bound: any)
	services = bound
	TreeHooks = require(script.Parent) :: any
end

function Destroyer.canCast(player: Player, _skill: any): (boolean, string?)
	local lock = stateOf(player).lockUntil
	if lock and now() < lock then
		return false, "cast.error.disabled" -- Apocalypse's drawback: no cast right after a heavy spell
	end
	return true, nil
end

function Destroyer.adjustSkill(player: Player, skill: any, behaviour: any): (any?, any?)
	local st = stateOf(player)
	local outSkill: any, outBp: any = nil, nil
	-- Calm before the Storm: after calmWait s without a cast the next area spell is wider (and stronger, damageMul)
	local wait = hook(player, "calmWait")
	st.calmPending = nil
	if
		wait > 0
		and Skills.tag(skill) == "area"
		and Skills.isSpell(skill)
		and TreeDestroyer.calmReady(st.lastCastAt, now(), wait)
	then
		st.calmPending = skill.id
		local grow = hook(player, "calmRadius")
		if grow > 0 and skill.radius then
			outSkill = table.clone(skill)
			outSkill.radius = skill.radius * (1 + grow / 100)
		end
	end
	-- Tailwind: every spell at full walking speed (castMove 100; channels and beams walk too)
	if hook(player, "tailwind") > 0 and skill.class == "Mage" then
		outBp = table.clone(behaviour)
		outBp.castMove = 100
		if skill.type == "channel" or skill.type == "beam" then
			outSkill = outSkill or table.clone(skill)
			outSkill.channelMove = 100
		end
	end
	return outSkill, outBp
end

function Destroyer.costHooks(player: Player, skill: any, hooks: { [string]: number }): { [string]: number }?
	-- Horde Breaker: the area cost cut only after an area cast that hit hordesMin+ enemies
	local cut = hooks.hordes or 0
	if cut == 0 or Skills.tag(skill) ~= "area" then
		return nil
	end
	local last = stateOf(player).lastArea
	local lastCast = if last then casts[last] else nil
	if not TreeDestroyer.hordesActive(if lastCast then lastCast.count else 0, hooks.hordesMin or 0) then
		return nil
	end
	local out = table.clone(hooks)
	out.areaCost = (out.areaCost or 0) + cut
	return out
end

function Destroyer.cooldown(player: Player, skill: any, seconds: number): number
	local st = stateOf(player)
	-- Elemental Burst: charges (0 while one is left)
	if skill.id == BURST then
		return TreeDestroyer.spend(burstCharges(player), now(), burstMax(player), burstRecharge())
	end
	-- Doom Echo: the next heavy spell after Cataclysm recovers doomEcho x faster
	if st.echo and skill.id ~= CATACLYSM and isHeavy(skill) then
		st.echo = nil
		return TreeDestroyer.echoCooldown(seconds, hook(player, "doomEcho"))
	end
	return seconds
end

function Destroyer.castTime(player: Player, skill: any, seconds: number): number
	-- Burden of Power: heavy spells take burdenCast s longer
	local extra = hook(player, "burdenCast")
	if extra > 0 and hook(player, "burden") > 0 and isHeavy(skill) then
		return seconds + extra
	end
	return seconds
end

function Destroyer.uninterruptible(player: Player, skill: any): boolean
	return hook(player, "bedrock") > 0 and isHeavy(skill)
end

function Destroyer.beforeCast(ctx: any)
	local player = ctx.player
	local st = stateOf(player)
	local cast = castOf(ctx)
	cast.heavy = isHeavy(ctx.skill)
	cast.calm = st.calmPending == ctx.skill.id
	st.calmPending = nil
	st.lastCastAt = now()
	if ctx.tag == "area" and Skills.isSpell(ctx.skill) then
		st.lastArea = ctx
	end
	if ctx.skill.id == VORTEX then
		st.vortexToken = (st.vortexToken or 0) + 1
		st.vortexHitAt = nil
	end
	if ctx.skill.type == "blink" then
		cast.from = ctx.root.Position
	end
end

function Destroyer.afterCast(ctx: any)
	local player = ctx.player
	local st = stateOf(player)
	local cast = castOf(ctx)
	if cast.heavy then
		-- Apocalypse's drawback: lockout s without casts after a heavy spell
		local lock = if hook(player, "apocalypse") > 0 then hook(player, "apocalypseLock") else 0
		if lock > 0 then
			st.lockUntil = now() + lock
		end
		-- Rift: a crater where the heavy spell landed
		local seconds = hook(player, "rift")
		if seconds > 0 and Skills.tag(ctx.skill) == "area" then
			rift(ctx, ctx.ground(ctx.point or ctx.root.Position), seconds)
		end
	end
	if ctx.skill.id == CATACLYSM and hook(player, "doomEcho") > 0 then
		st.echo = true
	end
	-- Leap: Blink through enemies leaves a blast of the weapon's status on each
	local leap = hook(player, "leap")
	local from = cast.from
	if leap > 0 and from and ctx.skill.type == "blink" then
		local to = ctx.root.Position
		local offset = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
		if offset.Magnitude > 1 then
			local origin = CFrame.lookAt(from, from + offset)
			local element = services.WeaponElement(player)
			for _, entity in ctx.enemiesInLine(origin, offset.Magnitude, Rules.leapWidth) do
				local result = strike(player, entity, leap, element)
				if result and not result.dodged and result.amount > 0 then
					elementStatus(player, entity, element, result.dotBase or result.amount, "destroyer_leap")
					fx(player, ctx.skill.id, { v = "splash", p = services.Entity.Position(entity), r = 3 })
				end
			end
		end
	end
end

function Destroyer.damageMul(ctx: any, _entity: any, opts: { [string]: any }): number
	local player = ctx.player
	local cast = castOf(ctx)
	local mul = 1
	if not opts.lingering then
		mul *= TreeDestroyer.powerMul({
			heavy = cast.heavy,
			calm = cast.calm and ctx.tag == "area",
			burden = hook(player, "burden"),
			calmPct = hook(player, "calm"),
			apocalypse = hook(player, "apocalypse"),
			apocalypseCap = hook(player, "apocalypseCap"),
		})
		mul *= TreeDestroyer.focusMul(
			ctx.tag,
			opts.areaHits or 1,
			opts.secondary == true,
			false,
			hook(player, "focusRing")
		)
	end
	if hook(player, "apocalypse") > 0 then
		mul *= TreeDestroyer.missileMul(ctx.skill.type, hook(player, "apocalypseMissiles"))
	end
	return mul
end

function Destroyer.onSpellHit(ctx: any, entity: any, hit: any, opts: { [string]: any })
	local player = ctx.player
	local st = stateOf(player)
	local cast = castOf(ctx)
	local first = not cast.hits[entity]
	if first then
		cast.hits[entity] = true
		if not opts.tree and not opts.lingering then
			cast.count += 1
		end
	end
	if ctx.skill.id == VORTEX then
		st.vortexHitAt = now()
	end
	-- the lightning mark of Spill / Detonation / Leap
	if
		ctx.element == "lightning"
		and ctx.skill.adaptive
		and not opts.noAdaptive
		and (hook(player, "spillJumps") > 0 or hook(player, "detonateJumps") > 0 or hook(player, "leap") > 0)
	then
		shock(player, entity)
	end
	if opts.tree == TAG then
		return
	end
	-- Elemental Trail on its zone ticks: ice counts seconds in the zone to a freeze, lightning strikes a bolt
	if opts.lingering and opts.noAdaptive then
		local need = hook(player, "traceFreeze")
		if need > 0 and ctx.element == "ice" then
			st.trace = st.trace or setmetatable({}, { __mode = "k" })
			local count, freezes = TreeDestroyer.traceTick(st.trace[entity], now(), need)
			st.trace[entity] = count
			if freezes then
				ctx.freeze(entity, Rules.traceFreeze)
			end
		end
		local every = hook(player, "traceBolt")
		if every > 0 and ctx.element == "lightning" and now() - (st.boltAt or -math.huge) >= every then
			st.boltAt = now()
			local at = services.Entity.Position(entity)
			ctx.fx({ v = "lightningBurst", p = at, r = 3 })
			ctx.damage(
				entity,
				hit.percent * Rules.traceBoltPct / 100,
				{ secondary = true, noAdaptive = true, tree = TAG }
			)
		end
		return
	end
	if opts.secondary then
		return
	end
	-- Gravity: a heavy spell pulls the enemies it hits gravity studs to its centre
	local gravity = hook(player, "gravity")
	if gravity > 0 and cast.heavy and first then
		local center = ctx.point or ctx.root.Position
		local at = services.Entity.Position(entity)
		if at and flatDistance(at, center) <= Rules.gravityRadius + (ctx.skill.radius or 0) then
			local offset = Vector3.new(center.X - at.X, 0, center.Z - at.Z)
			if offset.Magnitude > 1 then
				Push.pull(entity, at + offset.Unit * math.min(gravity, offset.Magnitude - 1))
			end
		end
	end
	-- Storm's Wrath (extension): hits of the other spells shorten the Vortex too
	local wrath = hook(player, "wrath")
	if wrath > 0 and ctx.skill.id ~= VORTEX and first and cast.wrath < 5 and Skills.isSpell(ctx.skill) then
		cast.wrath += 1
		services.ReduceCooldown(player, VORTEX, wrath)
	end
	-- Chain of Elements: a quick area spell jumps on (once per cast)
	local chainCd = hook(player, "chainCd")
	if
		not cast.chained
		and Skills.isSpell(ctx.skill)
		and TreeDestroyer.chains(ctx.tag, baseCooldown(ctx.skill), chainCd)
	then
		cast.chained = true
		chainFrom(ctx, cast, entity, hit)
	end
end

function Destroyer.onKill(ctx: any, entity: any, hit: any, opts: { [string]: any })
	-- Shards (the Arcanist's bridge): an Arcane Discharge kill splashes shards % of the hit on the enemies around
	local player = ctx.player
	local shards = hook(player, "shards")
	if shards <= 0 or ctx.skill.id ~= "arcaneDischarge" or opts.tree or opts.secondary then
		return
	end
	local at = services.Entity.Position(entity)
	if not at then
		return
	end
	local radius = hook(player, "shardsRadius")
	ctx.fx({ v = "splash", p = at, r = radius })
	for _, other in enemiesNear(player, at, radius, { [entity] = true }) do
		ctx.damage(other, hit.percent * shards / 100, { secondary = true, noAdaptive = true, tree = TAG })
	end
end

function Destroyer.waveCenter(ctx: any, wave: number, center: Vector3): Vector3?
	local player = ctx.player
	local cast = castOf(ctx)
	-- Anchored Vortex: the Vortex sticks to an elite or a boss in it and follows it
	if ctx.skill.id == VORTEX and hook(player, "anchoredVortex") > 0 then
		if wave == 1 then
			for _, entity in ctx.enemiesInCircle(center, ctx.skill.radius or 7) do
				if services.StatusEffect.IsBossLike(entity) then
					cast.anchor = entity
					break
				end
			end
		end
		local anchor = cast.anchor
		if anchor and ctx.isEnemy(anchor) then
			local at = services.Entity.Position(anchor)
			if at then
				return ctx.ground(at)
			end
		end
	end
	-- Doom Star: one enemy in Cataclysm's circle, every wave strikes it (follows it)
	if ctx.skill.id == CATACLYSM and hook(player, "doomStar") > 0 then
		if wave == 1 then
			local inside = ctx.enemiesInCircle(center, ctx.skill.radius or 12)
			if #inside == 1 then
				cast.star = inside[1]
			end
		end
		local star = cast.star
		if star and ctx.isEnemy(star) then
			local at = services.Entity.Position(star)
			if at then
				return ctx.ground(at)
			end
		end
	end
	return nil
end

function Destroyer.onWave(ctx: any, wave: number, center: Vector3, enemies: { any }, last: boolean)
	local player = ctx.player
	local st = stateOf(player)
	local id = ctx.skill.id
	if id == VORTEX then
		st.vortex = { center = center, radius = ctx.skill.radius or 7, count = #enemies, at = now() }
		local cast = castOf(ctx)
		if last and hook(player, "stormGap") > 0 and not cast.endless then
			cast.endless = true
			endlessStorm(ctx, wave, now() - wave * (ctx.skill.interval or 0.4))
		end
		return
	end
	if id ~= CATACLYSM then
		return
	end
	-- Star Crater: every wave of Cataclysm (past the first) leaves an Elemental Trail zone
	if wave > 1 and hook(player, "starCrater") > 0 then
		ctx.lingering(center, ctx.value("dmg"), 1, 0, true)
	end
	if last then
		detonate(ctx, center)
		-- Sky on Fire: the field pulls a second time half way through
		local skyfire = hook(player, "skyfire")
		if skyfire > 0 then
			task.delay(skyfire / 2, function()
				if player.Parent ~= nil then
					ctx.pull(center)
				end
			end)
		end
	end
end

-- Spill: a status of the Mage on a dying enemy goes on to the nearest ones -----------------------------------------
function Destroyer.onEnemyDeath(entity: any, position: Vector3?, _killer: Player?)
	if not entity or not position then
		return
	end
	local status = services.StatusEffect
	local seen: { [Player]: boolean } = {}
	for _, effect in status.Snapshot(entity) do
		local player = effect.source
		if player and not seen[player] and player.Parent ~= nil then
			seen[player] = true
			local jumps = math.floor(hook(player, "spillJumps") + 0.5)
			if jumps > 0 then
				Destroyer.spill(player, entity, position, jumps)
			end
		end
	end
end

function Destroyer.spill(player: Player, entity: any, position: Vector3, jumps: number)
	local status = services.StatusEffect
	local element = services.WeaponElement(player)
	local skip: { [any]: boolean } = { [entity] = true }
	if element == "fire" then
		local burn = status.FromSource(entity, "burn", player)
		if not burn then
			return
		end
		local stacks = math.min(Rules.spillBurnTicks, math.max(1, burn.stacks or 1))
		local tick = (burn.tickAmount or 0) / math.max(1, burn.stacks or 1)
		local path = { entity.id }
		for _ = 1, jumps do
			local other = pickNext(player, position, Rules.spillRadius, skip, false)
			if not other then
				break
			end
			skip[other] = true
			table.insert(path, other.id)
			services.Combat.ApplyBurn(player, other, math.max(1, tick), stacks)
			TreeHooks.emit("spill", player, entity, other, element)
			fx(player, VORTEX, { v = "arc", path = { entity.id, other.id }, el = element })
		end
	elseif element == "ice" then
		if not (status.HasFrom(entity, "slow", player) or status.Has(entity, "freeze")) then
			return
		end
		local slow = math.max(hook(player, "spillSlow"), SkillData.ADAPTIVE.slowPct)
		for _ = 1, jumps do
			local other = pickNext(player, position, Rules.spillRadius, skip, false)
			if not other then
				break
			end
			skip[other] = true
			local slowed = status.Apply(other, "slow", {
				duration = Rules.spillSlowDuration,
				value = slow,
				source = player,
				skillId = "destroyer_spill",
				category = "enemySlow",
			})
			if slowed then
				Elements.chill(services, player, other, Rules.spillSlowDuration, element)
			end
			TreeHooks.emit("spill", player, entity, other, element)
			fx(player, VORTEX, { v = "arc", path = { entity.id, other.id }, el = element })
		end
	elseif element == "lightning" then
		if not status.HasFrom(entity, SHOCKED, player) then
			return
		end
		local from = position
		local path = { entity.id }
		for _ = 1, jumps do
			local other = pickNext(player, from, Rules.spillRadius, skip, false)
			if not other then
				break
			end
			skip[other] = true
			table.insert(path, other.id)
			strike(player, other, Rules.spillArc, element)
			shock(player, other)
			TreeHooks.emit("spill", player, entity, other, element)
			from = services.Entity.Position(other) or from
		end
		if #path > 1 then
			fx(player, VORTEX, { v = "arc", path = path, el = element })
		end
	end
end

return Destroyer
