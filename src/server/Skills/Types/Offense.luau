--!strict
-- Damage skill types: target, projectile, cone, circleSelf, circleTarget, line, chain.
-- Each handler gets a resolved Context and returns (ok, errorKey?). Areas use the skill's radius / angle /
-- length; multi-hit skills use `hits` and `interval`; DESIGN numbers live in Data/Skills.
-- S28 breakpoints (ctx.bp): pull at the start, pierce (projectiles), lingering areas, echo waves, the last wave /
-- jump stuns, split impacts; on-hit ones (knockback, splash, stun near, lifesteal, execute) live in Context.damage.
-- S71: Final Verdict (stunSplash) in `target`; Divine Wrath's heal moved to Context (onHit).
-- S73 (ROZWOJ 10.4, 14.2): `target` with furyConsume spends the caster's Fury for x Skills.furyMultiplier (the splash
-- too, it counts from the same percent); circleSelf with shieldPerHit shields the caster per taunted monster.
-- S76 (ROZWOJ 11.4, 16.5): pulls go through ctx.pull (circleSelf to the caster, circleTarget to the point before the
-- first wave, which waits Push.DURATION); firstWave makes circleTarget's first wave stronger.
-- S79 (ROZWOJ 12.3, 14.4): every hit carries areaHits (enemies hit in its wave; Thunderstorm counts its circle) and
-- secondary hits (pierce, splashes, splits) say so; zones come from ctx.lingering on every wave (Skills.castZones
-- keeps the first); a chain decides its path first (Logic/Chain.path, flat distance).
-- S80 (ROZWOJ 12.4, 12.5): `beam` (Arcane Torrent) starts a beam channel through services.Beam; circleTarget with
-- SkillVfx `waves` (Cataclysm) sends one impact event per wave instead of one at the start.
-- S140 (Logic/Burn): `target` with values.detonate (Combustion) consumes the caster's burn stacks on the target after the
-- hit for a blast of detonate % per stack within the skill's radius, stunning from BURN.stunAt stacks (never bosses).
-- S141 (Logic/Chill): circleTarget with `travel` (Frozen Orb) flies from the caster toward the aim, wave n centred at
-- Chill.orbAt; `waveEffects` applies the enemy effects on every wave; from `freezeWave` (Blizzard) every enemy in the
-- circle freezes once per cast for values.freeze s through ctx.freeze (bosses: Deep Chill).
-- S142 (Logic/Shock): `target` with `delay` (Thunder Strike) lands that many seconds after the cast (the event first, its
-- `d` = the delay); circleTarget with `finale` (Ball Lightning) knocks back and stuns what its last wave hits.
-- S145 (Logic/Faith, DESIGN-18 §6.4): `target` of a brand skill with the Inquisitor's Wandering Brand lands the burn on
-- the nearest other enemy too (brandJump % of it); circleSelf with values.healHp / healMag (Holy Nova) heals the allies
-- in the circle their own heal of the skill on its first wave (ctx.healAmount, ctx.heal).
-- Kapłan A (pakiet C, Logic/Hammer): circleSelf with the breakpoint's pullReach (Pull) waits Push.DURATION after the
-- pull before its first wave.
-- Kapłan A (pakiet B, Logic/Sun): projectile with the breakpoint's pierceMarked (Pierce) goes on behind a target the
-- caster marked; rampSameTarget (Scorch) grows the main hit on the same target; circleSelf with centerOnTarget (Flare)
-- strikes around the aimed point; cone with selfRing (Blinding Ring) strikes a ring around the caster with shorter
-- effects; `beam` with the breakpoint's beam (Zenith, Logic/Sun.asBeam) grows to a cap and jumps to nearby enemies.
-- Cleric A (pakiet H, Logic/Frontline): `target` with the breakpoint's allyLeap on an allied player leaps to them and
-- heals them instead of striking; circleSelf with a breakpoint healZone (Hallowed Ground) leaves a healing field.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Burn = require(ReplicatedStorage.Shared.Logic.Burn)
local Chain = require(ReplicatedStorage.Shared.Logic.Chain)
local Chill = require(ReplicatedStorage.Shared.Logic.Chill)
local Context = require(script.Parent.Parent.Context)
local TreeHooks = require(script.Parent.Parent.Tree) -- drzewka 2.0
local Faith = require(ReplicatedStorage.Shared.Logic.Faith)
local Mark = require(ReplicatedStorage.Shared.Logic.Mark)
local Frontline = require(ReplicatedStorage.Shared.Logic.Frontline)
local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local HunterScout = require(script.Parent.Parent.HunterScout)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local Push = require(script.Parent.Parent.Push)
local Shock = require(ReplicatedStorage.Shared.Logic.Shock)
local SkillVfx = require(ReplicatedStorage.Shared.Data.SkillVfx)
local Skills = require(ReplicatedStorage.Shared.Logic.Skills)
local Sun = require(ReplicatedStorage.Shared.Logic.Sun)
local Workspace = game:GetService("Workspace")

type Ctx = Context.Ctx
type Handler = (ctx: Ctx) -> (boolean, string?)

local Offense: { [string]: Handler } = {}

local PROJECTILE_SPEED = 90 -- studs per second (visual travel time before the hit lands)
-- FIX 2026-10-09: circle skills with a projectile (fireball) land when the orb arrives; same speed and cap as
-- client/Controllers/VfxController ("Projectile skills").
local CIRCLE_PROJECTILE_SPEED = 140
local CIRCLE_PROJECTILE_MAX = 0.8
local PIERCE_REACH = 16 -- studs behind the target a piercing projectile looks for the next enemy
local PIERCE_WIDTH = 3

-- S79: `extra.areaHits` defaults to #list (the enemies hit together), `extra.secondary` marks a secondary hit.
type HitExtra = { from: Vector3?, areaHits: number?, secondary: boolean? }

local function hitAll(ctx: Ctx, list: { any }, percent: number, withEffects: boolean, extra: HitExtra?)
	local from = if extra then extra.from else nil
	local areaHits = if extra and extra.areaHits then extra.areaHits else #list
	local secondary = if extra then extra.secondary else nil
	for _, entity in list do
		local result = ctx.damage(entity, percent, { from = from, areaHits = areaHits, secondary = secondary })
		if withEffects and result and not result.dodged then
			ctx.applyEffects(entity, "enemy")
		end
	end
end

-- Breakpoint: the last wave stuns what it hits.
local function stunLast(ctx: Ctx, list: { any })
	local seconds = ctx.bp.stunLast
	if not seconds then
		return
	end
	for _, entity in list do
		ctx.services.StatusEffect.Apply(
			entity,
			"stun",
			{ duration = seconds, source = ctx.player, skillId = ctx.skill.id }
		)
	end
end

-- S71 Final Verdict (stunSplash): a hit on a stunned target (also stunned by this cast) bursts around it for
-- values.stunSplash % of the skill's damage; bosses too (ROZWOJ 15.2.7).
local function stunSplash(ctx: Ctx, target: any)
	local spec = ctx.bp.stunSplash
	if not spec or not ctx.services.StatusEffect.Has(target, "stun") then
		return
	end
	local at = ctx.services.Entity.Position(target)
	if not at then
		return
	end
	local percent = ctx.value("dmg") * ctx.value("stunSplash") / 100
	for _, other in ctx.enemiesInCircle(at, spec.radius) do
		if other ~= target then
			ctx.damage(other, percent, { plain = true, consumeShot = false })
		end
	end
	ctx.fx({ v = "splash", p = at, r = spec.radius })
end

-- S140 Combustion: the caster's burn on `target` turns into a blast (Logic/Burn.detonate); nothing without stacks.
local function detonate(ctx: Ctx, target: any)
	local services = ctx.services
	local at = services.Entity.Position(target)
	local stacks = services.StatusEffect.TakeStacks(target, "burn", ctx.player, Burn.KEY)
	local percent, stuns = Burn.detonate(stacks, ctx.value("detonate"))
	if percent <= 0 or not at then
		return
	end
	local radius = ctx.skill.radius or 6
	local list = ctx.enemiesInCircle(at, radius)
	ctx.fx({ v = "detonate", p = at, r = radius, n = stacks })
	hitAll(ctx, list, percent, false, { from = at })
	if stuns then
		for _, entity in list do
			services.StatusEffect.Apply(entity, "stun", {
				duration = ctx.value("stun"),
				source = ctx.player,
				skillId = ctx.skill.id,
				notBoss = true,
			})
		end
	end
end

-- S145 Wandering Brand (Logic/Faith.brandShare): the burn of a brand skill's main hit lands on the nearest other enemy
-- within FAITH.brandRadius for brandJump % of its value (nothing without the keystone or another enemy).
local function brandJump(ctx: Ctx, target: any)
	local share = Faith.brandShare(ctx.skill.id, ctx.hook("brandJump"))
	local Entity = ctx.services.Entity
	local at = if share > 0 then Entity.Position(target) else nil
	if not at then
		return
	end
	local best, bestDistance = nil, math.huge
	for _, other in ctx.enemiesInCircle(at, SkillData.FAITH.brandRadius) do
		local p = Entity.Position(other)
		if other ~= target and p then
			local d = Vector3.new(p.X - at.X, 0, p.Z - at.Z).Magnitude
			if d < bestDistance then
				best, bestDistance = other, d
			end
		end
	end
	if not best then
		return
	end
	ctx.fx({ v = "pierce", path = { target.id, best.id } })
	local effects: { any } = ctx.skill.effects or {}
	for _, effect in effects do
		if effect.kind == "burn" then
			ctx.applyEffect(best, effect, { scale = share / 100 })
		end
	end
end

-- Cleric A (H, Leap to the Wounded, Logic/Frontline): a cast SkillService let through on an allied player leaps the
-- caster before them (Push.leapTo) and heals them allyLeap.pct % of the skill's hit; no damage, no enemy effects.
local function allyLeap(ctx: Ctx, target: any): boolean
	local spec = ctx.bp.allyLeap
	local ally = target.player
	if not spec or target.kind ~= "player" or not ally or ally == ctx.player or ctx.isEnemy(target) then
		return false
	end
	local at = ctx.services.Entity.Position(target)
	if not at then
		return false
	end
	local from = ctx.root.Position
	local landed = Push.leapTo(ctx.player, ctx.root, at)
	ctx.fx({ v = "allyLeap", t = target.id, p = landed, from = from })
	ctx.heal(ally, Frontline.leapHeal(ctx.attack(), ctx.value("dmg"), spec.pct))
	return true
end

Offense.target = function(ctx)
	local target = ctx.target
	if not target then
		return false, "cast.error.noTarget"
	end
	if allyLeap(ctx, target) then
		return true, nil
	end
	local delay = ctx.skill.delay or 0
	-- 2026-12-23, looks only: the blocks behind Vindicate (`bl`) and a finisher on a target under its threshold (`fin`)
	local finisher: any = ctx.skill.finisher
	local fraction = if finisher then Context.hpFraction(target) else nil
	ctx.fx({
		t = target.id,
		d = if delay > 0 then delay else nil,
		bl = if ctx.skill.values.perBlock ~= nil then ctx.services.Combat.RecentBlocks(ctx.player) else nil,
		fin = if fraction and fraction * 100 < finisher.hp then true else nil,
	})
	local percent = ctx.value("dmg")
	if ctx.skill.furyConsume then
		-- spent even when the blow is dodged (the cast happened)
		percent *= Skills.furyMultiplier(ctx.value(ctx.skill.furyConsume), ctx.consumeFury())
	end
	local function strike()
		local result = ctx.damage(target, percent, { primary = true })
		if result and not result.dodged then
			ctx.applyEffects(target, "enemy")
			brandJump(ctx, target)
			stunSplash(ctx, target)
			if ctx.skill.values.detonate ~= nil then
				detonate(ctx, target)
			end
		end
	end
	if delay > 0 then
		-- S142 Thunder Strike: the bolt falls on the target where it stands then (gone or dead: nothing)
		task.delay(delay, function()
			if ctx.isEnemy(target) then
				strike()
			end
		end)
	else
		strike()
	end
	return true, nil
end

-- S142 Ball Lightning (Logic/Shock.finale): the last wave knocks the enemies it hit back from the impact and stuns them
-- (notBoss; Push.knockback keeps bosses in place and halves players).
local function finale(ctx: Ctx, list: { any }, from: Vector3)
	local spec = ctx.skill.finale
	if not spec then
		return
	end
	for _, entity in list do
		-- S143: an Unstoppable player (full Fury) is not pushed
		local steady = entity.kind == "player"
			and entity.player
			and ctx.services.StatusEffect.Unstoppable(entity.player)
		if spec.knockback > 0 and not steady then
			Push.knockback(entity, from, spec.knockback)
		end
		if spec.stun > 0 then
			ctx.services.StatusEffect.Apply(entity, "stun", {
				duration = spec.stun,
				source = ctx.player,
				skillId = ctx.skill.id,
				notBoss = true,
			})
		end
	end
	ctx.fx({ v = "finale", p = from, r = ctx.skill.radius or 4 })
end

-- Breakpoint: a projectile goes on to the next enemy behind the target. Hunter A P1: a charged shot (Focus,
-- HunterFocusService) pierces too: `shotPierce` = CombatService.ShotPierce read right after the main hit; the larger
-- share wins.
local function pierce(ctx: Ctx, target: any, percent: number, shotPierce: number?)
	local own = ctx.bp.pierce or 0
	local share = math.max(own, shotPierce or 0)
	local Entity = ctx.services.Entity
	local at = Entity.Position(target)
	if share <= 0 or not at then
		return
	end
	local from = ctx.root.Position
	local flat = Vector3.new(at.X - from.X, 0, at.Z - from.Z)
	if flat.Magnitude < 0.5 then
		return
	end
	local direction = flat.Unit
	local best, bestDistance = nil, math.huge
	for _, entity in ctx.enemiesInCircle(at, PIERCE_REACH) do
		local p = Entity.Position(entity)
		if entity ~= target and p then
			local offset = Vector3.new(p.X - at.X, 0, p.Z - at.Z)
			local along = offset:Dot(direction)
			local side = (offset - direction * along).Magnitude
			if along > 0 and side <= PIERCE_WIDTH and along < bestDistance then
				best, bestDistance = entity, along
			end
		end
	end
	if best then
		ctx.fx({ v = "pierce", path = { target.id, best.id } })
		ctx.damage(best, percent * share / 100, { consumeShot = false, noProc = true, secondary = true })
	end
end

-- Kapłan A (pakiet B) -------------------------------------------------------------------------------------------

-- Scorch (Logic/Sun.rampBonus): each caster's run of main hits on one target (weak keys: a player who left goes).
local ramps: { [Player]: Sun.Ramp } = setmetatable({}, { __mode = "k" }) :: any

-- x the Scorch bonus of the next main hit of this cast on `target` (1 without the breakpoint).
local function rampMul(ctx: Ctx, target: any): number
	local spec = ctx.bp.rampSameTarget
	if not spec then
		return 1
	end
	return 1 + Sun.rampBonus(ramps[ctx.player], tostring(target.id), os.clock(), spec) / 100
end

-- A landed main hit on `target` carries the run on (or starts a new one).
local function rampHit(ctx: Ctx, target: any)
	if ctx.bp.rampSameTarget then
		ramps[ctx.player] = Sun.rampAfter(ramps[ctx.player], tostring(target.id), os.clock())
	end
end

-- Whether the caster's mark (Logic/Mark) is on `target` now.
local function markedBy(ctx: Ctx, target: any): boolean
	local live = Mark.current(ctx.services.StatusEffect.Active(target, "vulnerability"), Workspace:GetServerTimeNow())
	return live ~= nil and live.source == ctx.player
end

-- Enemies near `at` as Logic/Sun candidates (flat positions).
local function candidates(ctx: Ctx, at: Vector3, radius: number): ({ Sun.Candidate }, { [string]: any })
	local list: { Sun.Candidate } = {}
	local byId: { [string]: any } = {}
	for _, entity in ctx.enemiesInCircle(at, radius) do
		local p = ctx.services.Entity.Position(entity)
		if p then
			local id = tostring(entity.id)
			table.insert(list, { id = id, x = p.X, z = p.Z })
			byId[id] = entity
		end
	end
	return list, byId
end

-- Pierce: the ray on a target the caster marked goes on to the enemy behind it for `share` % of `percent`.
local function pierceMarked(ctx: Ctx, target: any, percent: number, share: number)
	local spec = ctx.bp.pierceMarked
	local at = ctx.services.Entity.Position(target)
	if not spec or share <= 0 or not at then
		return
	end
	local from = ctx.root.Position
	local list, byId = candidates(ctx, at, spec.reach + SkillData.SUN.pierceWidth)
	local id = Sun.pierceTarget(
		{ x = from.X, z = from.Z },
		{ x = at.X, z = at.Z },
		tostring(target.id),
		spec.reach,
		list
	)
	local best = if id then byId[id] else nil
	if best then
		ctx.fx({ v = "pierce", path = { target.id, best.id } })
		ctx.damage(best, percent * share / 100, { consumeShot = false, noProc = true, secondary = true })
	end
end

Offense.projectile = function(ctx)
	local target = ctx.target
	if not target then
		return false, "cast.error.noTarget"
	end
	local Entity = ctx.services.Entity
	local hits = ctx.skill.hits or 1
	local interval = ctx.skill.interval or 0.15
	for shot = 1, hits do
		task.delay((shot - 1) * interval, function()
			local position = Entity.Position(target)
			if not position then
				return
			end
			ctx.fx({ t = target.id, n = shot })
			local travel = math.clamp((position - ctx.root.Position).Magnitude / PROJECTILE_SPEED, 0.05, 0.6)
			task.delay(travel, function()
				if not ctx.isEnemy(target) then
					return
				end
				-- Only the first arrow consumes "next shot" buffs.
				local percent = ctx.value("dmg")
				-- Kapłan A (B): Pierce asks for the mark before this hit; Scorch grows the main hit
				local markShare = 0
				if shot == 1 then
					markShare = Sun.pierceShare(ctx.bp.pierceMarked, markedBy(ctx, target))
					percent *= rampMul(ctx, target)
				end
				local result = ctx.damage(target, percent, { consumeShot = shot == 1, primary = shot == 1 })
				-- Hunter A P1: the Focus pierce of this hit (0 without a charged shot or a missed hit)
				local shotPierce = if result and shot == 1 then ctx.services.Combat.ShotPierce(ctx.player) else 0
				if result and not result.dodged then
					ctx.applyEffects(target, "enemy")
				end
				if shot == 1 then
					if result and not result.dodged then
						rampHit(ctx, target)
					end
					pierce(ctx, target, percent, shotPierce)
					pierceMarked(ctx, target, percent, markShare)
				end
				-- Storm Arrow: lightning splash around the target.
				local splash = ctx.skill.values.splash
				local radius = ctx.skill.radius
				local at = Entity.Position(target)
				if splash and radius and at then
					local others = {}
					for _, entity in ctx.enemiesInCircle(at, radius) do
						if entity ~= target then
							table.insert(others, entity)
						end
					end
					hitAll(ctx, others, ctx.value("splash"), false, { secondary = true })
					ctx.fx({ v = "lightningBurst", p = at, r = radius })
				end
			end)
		end)
	end
	return true, nil
end

-- Kapłan A (B, Blinding Ring): the cone strikes every enemy within ring.radius around the caster instead, its enemy
-- effects lasting x ring.duration.
local function selfRing(ctx: Ctx, ring: { radius: number, duration: number }): (boolean, string?)
	local origin = ctx.facing()
	ctx.fx({ cf = origin, r = ring.radius, a = 360 })
	local enemies = ctx.enemiesInCircle(origin.Position, ring.radius)
	local skillEffects: { any } = ctx.skill.effects or {}
	for _, entity in enemies do
		local result = ctx.damage(entity, ctx.value("dmg"), { areaHits = #enemies })
		if result and not result.dodged then
			for _, effect in skillEffects do
				if Skills.effectSide(ctx.skill, effect) == "enemy" and not effect.face then
					ctx.applyEffect(entity, effect, { durationMul = ring.duration })
				end
			end
		end
	end
	return true, nil
end

Offense.cone = function(ctx)
	local ring = ctx.bp.selfRing
	if ring then
		return selfRing(ctx, ring)
	end
	local origin = ctx.facing()
	local radius = ctx.skill.radius or 10
	local angle = ctx.skill.angle or 90
	ctx.fx({ cf = origin, r = radius, a = angle })
	local enemies = ctx.enemiesInCone(origin, radius, angle)
	local hits = ctx.skill.hits
	if hits and #enemies > 0 then
		-- Volley: N arrows spread over the enemies in the cone.
		for i = 1, hits do
			local entity = enemies[(i - 1) % #enemies + 1]
			task.delay(i * 0.06, function()
				local result = ctx.damage(entity, ctx.value("dmg"), { consumeShot = i == 1, areaHits = #enemies })
				if result and not result.dodged and i <= #enemies then
					ctx.applyEffects(entity, "enemy")
				end
			end)
		end
	else
		hitAll(ctx, enemies, ctx.value("dmg"), true)
	end
	-- S134g (Volley's item effect, Data/ItemEffects): the cone strikes again after echo.delay for echo.pct % (the
	-- enemies in the same cone then; a volley shoots its arrows again), like the echo of circleSelf / circleTarget
	local echo = ctx.bp.echo
	if echo then
		task.delay(echo.delay, function()
			local again = ctx.enemiesInCone(origin, radius, angle)
			if #again == 0 then
				return
			end
			ctx.fx({ cf = origin, r = radius, a = angle })
			local percent = ctx.value("dmg") * echo.pct / 100
			if hits then
				for i = 1, hits do
					ctx.damage(again[(i - 1) % #again + 1], percent, { consumeShot = false, areaHits = #again })
				end
			else
				hitAll(ctx, again, percent, false)
			end
		end)
	end
	return true, nil
end

-- S73 shieldPerHit (Defender's Oath, S75): a shield on the caster, hpPct % of its max HP per monster in the first wave
-- (taunt works on monsters only), at most `max` of them.
local function shieldPerHit(ctx: Ctx, enemies: { any })
	local spec = ctx.bp.shieldPerHit
	if not spec then
		return
	end
	local count = 0
	for _, entity in enemies do
		if entity.kind == "monster" then
			count += 1
		end
	end
	if count > 0 then
		local maxHp = ctx.services.Stat.GetValue(ctx.player, "maxHp")
		ctx.shield(ctx.caster, maxHp * ctx.resolve(spec.hpPct) / 100 * math.min(count, spec.max), spec.duration)
	end
end

Offense.circleSelf = function(ctx)
	local radius = ctx.skill.radius or 8
	local hasDamage = ctx.skill.values.dmg ~= nil
	local hits = ctx.skill.hits or 1
	local interval = ctx.skill.interval or 0.4
	-- Kapłan A (pakiet C, Pull): with pullReach the waves wait for the pulled enemies (Push.DURATION)
	-- Kapłan A (pakiet B, Flare): with centerOnTarget the circle stands on the aimed point (fixed for every wave)
	local reach = ctx.bp.centerOnTarget
	local aimed = ctx.point
	local fixed: Vector3? = nil
	if reach and aimed then
		local from = ctx.root.Position
		local spot = Sun.center({ x = from.X, z = from.Z }, { x = aimed.X, z = aimed.Z }, reach)
		fixed = ctx.ground(Vector3.new(spot.x, aimed.Y, spot.z))
	end
	local pulled = ctx.pull(fixed or ctx.root.Position)
	local start = if pulled and ctx.bp.pullReach then Push.DURATION else 0
	local function wave(n: number, percent: number, last: boolean)
		local center = TreeHooks.waveCenter(ctx, n, fixed or ctx.root.Position) -- drzewka 2.0 (Anchored Vortex); Kapłan A Flare
		ctx.fx({ p = center, r = radius, n = n })
		local enemies = ctx.enemiesInCircle(center, radius)
		if hasDamage then
			hitAll(ctx, enemies, percent, n == 1)
		elseif n == 1 then
			for _, entity in enemies do
				ctx.applyEffects(entity, "enemy")
			end
		end
		if last then
			stunLast(ctx, enemies)
		end
		if n == 1 then
			shieldPerHit(ctx, enemies)
			-- Radiance: allies are healed for a share of the damage value.
			local healShare = ctx.skill.values.heal
			if healShare and hasDamage then
				local amount = ctx.attack() * ctx.value("dmg") / 100 * ctx.value("heal") / 100 * ctx.healMul()
				for _, ally in ctx.alliesInCircle(center, radius) do
					ctx.heal(ally, amount)
				end
			elseif ctx.skill.values.healHp ~= nil then
				-- S145 Holy Nova: every ally in the circle heals its own heal of the skill (target max HP + magic part)
				for _, ally in ctx.alliesInCircle(center, radius) do
					ctx.heal(ally, ctx.healAmount(ally, "heal"))
				end
			end
		end
		-- S79: every wave asks; Skills.castZones makes the zones on the first one only (the echo has none)
		if hasDamage then
			ctx.lingering(center, percent, n)
		end
		TreeHooks.onWave(ctx, n, center, enemies, last) -- drzewka 2.0
	end
	for n = 1, hits do
		task.delay(start + (n - 1) * interval, wave, n, ctx.value("dmg"), n == hits)
	end
	-- Breakpoint: one more wave later (Earthquake's aftershock).
	local echo = ctx.bp.echo
	if echo and hasDamage then
		task.delay(start + (hits - 1) * interval + echo.delay, wave, hits + 1, ctx.value("dmg") * echo.pct / 100, false)
	end
	-- Cleric A (H, Hallowed Ground): a breakpoint healZone heals the allies in the circle every second (a skill without
	-- a heal of its own: % of their max HP, Logic/Frontline.zoneHeal); followZone moves it with the caster
	local zone = ctx.bp.healZone
	if zone then
		ctx.healZone(ctx.root.Position, radius, zone.duration, zone.pct)
	end
	-- Self effects (Taunt's armor buff).
	ctx.applyEffects(ctx.caster, "self")
	return true, nil
end

Offense.circleTarget = function(ctx)
	local point = ctx.point
	if not point then
		return false, "cast.error.noTarget"
	end
	local radius = ctx.skill.radius or 8
	local hits = ctx.skill.hits or 1
	local interval = ctx.skill.interval or 0.5
	local delay = ctx.skill.delay or 0
	local storm = hits > 1 and (ctx.skill.delay or 0) > 0 -- meteor storm: separate small impacts
	local vfx = SkillVfx[ctx.skill.id]
	-- S141: a flying circle (Frozen Orb) starts at the caster and moves toward the aim
	local travel = ctx.skill.travel
	local start = ctx.root.Position
	local flatAim = Vector3.new(point.X - start.X, 0, point.Z - start.Z)
	local heading = if flatAim.Magnitude > 0.1
		then flatAim.Unit
		else Vector3.new(ctx.root.CFrame.LookVector.X, 0, ctx.root.CFrame.LookVector.Z).Unit
	local frozen: { [any]: boolean } = {}
	if vfx and vfx.projectile and not travel then
		delay += math.clamp(
			(point - ctx.root.Position).Magnitude / CIRCLE_PROJECTILE_SPEED,
			0.05,
			CIRCLE_PROJECTILE_MAX
		)
	end
	-- S76: pulled enemies reach the point before the first wave
	if ctx.pull(point) then
		delay = math.max(delay, Push.DURATION)
	end
	-- S76 (Biting Arrows): firstWave % more on the first wave only (lingering, echo and later waves from dmg)
	local firstPercent = ctx.value("dmg") * (1 + (ctx.bp.firstWave or 0) / 100)
	local impactRadius = if storm then math.max(4, radius / 3) else radius
	local random = Random.new()
	-- S80: `waves` (Cataclysm) sends one event per wave below; others one event at the start
	local perWave = vfx ~= nil and vfx.waves == true
	if not perWave then
		ctx.fx({ p = point, r = radius, d = delay + (hits - 1) * interval, n = hits })
	end
	for wave = 1, hits do
		local at = point
		if storm then
			local angle = random:NextNumber() * math.pi * 2
			local distance = random:NextNumber() * (radius - impactRadius)
			at = ctx.ground(point + Vector3.new(math.cos(angle) * distance, 0, math.sin(angle) * distance))
		end
		if travel then
			at = ctx.ground(start + heading * Chill.orbAt(travel, wave, hits))
		end
		local impactAt = at
		local last = wave == hits
		task.delay(delay + (wave - 1) * interval, function()
			if ctx.skill.randomTarget then
				-- Thunderstorm: one bolt per wave on a random enemy inside the circle.
				local enemies = ctx.enemiesInCircle(impactAt, impactRadius)
				if #enemies > 0 then
					local chosen = enemies[random:NextInteger(1, #enemies)]
					local target = ctx.services.Entity.Position(chosen)
					if target then
						ctx.fx({ v = "lightningBurst", p = target, r = 3 })
					end
					-- S79 (ROZWOJ 12.3): the bolt counts the enemies in the circle
					hitAll(
						ctx,
						{ chosen },
						if wave == 1 then firstPercent else ctx.value("dmg"),
						true,
						{ areaHits = Skills.areaCount(ctx.skill, #enemies, 1) }
					)
				end
				-- S79: the areaLingering zone splits among the enemies in the circle (none without enemies)
				ctx.lingering(impactAt, ctx.value("dmg"), wave, #enemies)
				return
			end
			if storm then
				ctx.fx({ v = "meteorImpact", p = impactAt, r = impactRadius })
			end
			impactAt = TreeHooks.waveCenter(ctx, wave, impactAt) -- drzewka 2.0 (Doom Star)
			if perWave then
				-- d: the falling pieces (meteor) land with this wave's damage, not a second later
				ctx.fx({ p = impactAt, r = radius, n = wave, d = 0.2 })
			end
			local enemies = ctx.enemiesInCircle(impactAt, impactRadius)
			local withEffects = wave == 1 or ctx.skill.waveEffects == true
			hitAll(ctx, enemies, if wave == 1 then firstPercent else ctx.value("dmg"), withEffects, { from = impactAt })
			-- S141 Blizzard: every enemy in the circle freezes once from freezeWave on
			if ctx.skill.freezeWave then
				for _, entity in enemies do
					if Chill.waveFreezes(wave, ctx.skill.freezeWave, frozen[entity] == true) then
						frozen[entity] = true
						ctx.freeze(entity, ctx.value("freeze"))
					end
				end
			end

			if last then
				stunLast(ctx, enemies)
			end
			if Shock.finale(ctx.skill.finale ~= nil, wave, hits) then
				finale(ctx, enemies, impactAt)
			end
			-- S79: Skills.castZones keeps the zones of the first wave
			ctx.lingering(impactAt, ctx.value("dmg"), wave, 0)
			TreeHooks.onWave(ctx, wave, impactAt, enemies, last) -- drzewka 2.0
			if wave == 1 then
				-- Breakpoint: the blast splits into small ones around the point.
				local split = ctx.bp.split
				if split then
					for i = 1, split.count do
						local angle = (i / split.count) * math.pi * 2 + random:NextNumber() * 0.6
						local spot = ctx.ground(
							impactAt + Vector3.new(math.cos(angle) * split.radius, 0, math.sin(angle) * split.radius)
						)
						task.delay(0.15 + i * 0.08, function()
							ctx.fx({ v = "splitImpact", p = spot, r = 3.5 })
							hitAll(
								ctx,
								ctx.enemiesInCircle(spot, 3.5),
								ctx.value("dmg") * split.pct / 100,
								false,
								{ from = spot, secondary = true }
							)
						end)
					end
				end
			end
		end)
	end
	local echo = ctx.bp.echo
	if echo then
		task.delay(delay + (hits - 1) * interval + echo.delay, function()
			ctx.fx({ v = "echo", p = point, r = radius })
			hitAll(ctx, ctx.enemiesInCircle(point, radius), ctx.value("dmg") * echo.pct / 100, false, { from = point })
		end)
	end
	-- Hunter A P6d: Rallying Cry (nagCry) keeps the Drive's circle as a party zone
	if ctx.skill.id == HunterRules.Scout.CRY_SKILL then
		HunterScout.cry(ctx, point, radius)
	end
	return true, nil
end

Offense.line = function(ctx)
	local origin = ctx.facing()
	local length = ctx.skill.length or 20
	local width = ctx.skill.width or 4
	local duration = ctx.scaled(ctx.skill.duration)
	ctx.fx({ cf = origin, l = length, w = width, d = duration })
	if duration > 0 then
		-- Firewall: a lasting area ticking every `interval`.
		local interval = ctx.skill.interval or 0.5
		local ticks = math.floor(duration / interval)
		for i = 1, ticks do
			task.delay(i * interval, function()
				hitAll(ctx, ctx.enemiesInLine(origin, length, width), ctx.value("dmg"), false)
			end)
		end
	else
		hitAll(ctx, ctx.enemiesInLine(origin, length, width), ctx.value("dmg"), true)
	end
	return true, nil
end

-- S79 (ROZWOJ 12.3, 14.4): the path first (Logic/Chain.path: nearest not yet hit enemy within the radius of the
-- last one, flat distance), so every hit knows how many enemies the chain hits (areaHits).
Offense.chain = function(ctx)
	local first = ctx.target
	if not first then
		return false, "cast.error.noTarget"
	end
	local Entity = ctx.services.Entity
	local jumps = math.floor(ctx.value("jumps") + 0.5)
	local radius = ctx.skill.radius or 12
	local percent = ctx.value("dmg")
	local targets: { any } = { first }
	local order: { number } = { 1 }
	local start = Entity.Position(first)
	if start then
		-- 1.5: the margin of enemiesInCircle
		local reach = (radius + 1.5) * math.max(1, jumps - 1)
		local points: { Chain.Point } = { { x = start.X, z = start.Z } }
		for _, entity in ctx.enemiesInCircle(start, reach) do
			local p = Entity.Position(entity)
			if entity ~= first and p then
				table.insert(targets, entity)
				table.insert(points, { x = p.X, z = p.Z })
			end
		end
		order = Chain.path(points, 1, radius + 1.5, jumps)
	end
	local path = { ctx.caster.id }
	for i, index in order do
		local current = targets[index]
		table.insert(path, current.id)
		local result = ctx.damage(
			current,
			percent * (1 - 0.1 * (i - 1)),
			{ consumeShot = i == 1, primary = i == 1, areaHits = #order }
		)
		if result and not result.dodged then
			ctx.applyEffects(current, "enemy")
		end
		if i == #order then
			-- Breakpoint: the last jump stuns.
			stunLast(ctx, { current })
		end
	end
	ctx.fx({ path = path })
	return true, nil
end

-- Kapłan A (pakiet B, Zenith, Logic/Sun): the held ray. Each tick deals Sun.beamTickPct of the dmg (x Scorch's bonus
-- of this cast, which counts as one hit) and jumps to the nearest enemies around the target; the clients draw it from
-- the `zenith` extra event (VfxController, SkillFx/lightRay: lightRay_held, lightRay_leap).
local function zenithBeam(ctx: Ctx, target: any, spec: any): (boolean, string?)
	local dmg = ctx.value("dmg") * rampMul(ctx, target)
	local interval = ctx.skill.interval or SkillData.SUN.beamInterval
	return ctx.services.Beam(ctx, target, function(n: number)
		local percent = Sun.beamTickPct(dmg, spec, n, interval)
		local at = ctx.services.Entity.Position(target)
		local jumps: { any } = {}
		if at and spec.jumps > 0 then
			local list, byId = candidates(ctx, at, spec.radius)
			for _, id in Sun.beamJumps(tostring(target.id), { x = at.X, z = at.Z }, spec, list) do
				table.insert(jumps, byId[id])
			end
		end
		local ids = {}
		for _, other in jumps do
			table.insert(ids, other.id)
		end
		ctx.fx({ v = "zenith", t = target.id, n = n, j = if #ids > 0 then ids else nil })
		local result = ctx.damage(target, percent, { primary = true, consumeShot = n == 1 })
		if n == 1 and result and not result.dodged then
			rampHit(ctx, target)
		end
		for _, other in jumps do
			ctx.damage(
				other,
				Sun.jumpPct(percent),
				{ consumeShot = false, noProc = true, secondary = true, areaHits = #jumps + 1 }
			)
		end
	end)
end

-- S80 (ROZWOJ 12.5): Arcane Torrent. Starts a beam channel on the target (SkillService owns the loop and every way
-- it ends, Logic/Channel kind "beam"); each tick deals dmg x (1 + growth% x (n - 1)) and may splash (10B).
Offense.beam = function(ctx)
	local target = ctx.target
	if not target or not ctx.isEnemy(target) then
		return false, "cast.error.noTarget"
	end
	local zenith = ctx.bp.beam
	if zenith then
		return zenithBeam(ctx, target, zenith)
	end
	local dmg, growth = ctx.value("dmg"), ctx.value("growth")
	return ctx.services.Beam(ctx, target, function(n: number)
		ctx.fx({ t = target.id, n = n })
		ctx.damage(target, Skills.beamTickPct(dmg, growth, n), { primary = true, consumeShot = n == 1 })
	end)
end

return Offense
