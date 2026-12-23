--!strict
-- Mage tree 2.0, the Arcanist direction (Data/Paths/MageTree `arcanist_*`, zespol/drzewka/mag/WDROZENIE.md): every
-- node mechanic that is not an older hook, as a TreeHooks module (Skills/Tree/init). A node is active when its passive
-- hook is not 0 (`ctx.hook` / TreeHooks.hook); the numbers are the nodes' values; pure rules: Logic/TreeArcanist.
-- Trunk: Recoup (mana of the spells that built a full Discharge back), Overflow (chargeMax: SkillService's charge cap),
--   Brand (Discharge marks the target; fire: your burn on it never ends, ice: attack slow, lightning: the bolt jumps),
--   Arcane Ward (Mana Shield shrugs off a control once per arcaneWard s), bridges Arcane Shard and Break Rune
--   (Runist's RuneService.InRuneOf; inactive until that service is in the game).
-- Duelist: Mirror Shield (PvP: a spell within `mirror` s of Mana Shield goes back to its caster), Shadow Step (Blink
--   uses), Blink Trail (a slowing trail), Power Window (spells on a target you control give 2 charges), Counterspell
--   (the skill: breaks a player's channel / aim / beam or a monster's cast and locks it), Mage Hunter, Escapist,
--   Counter Master, Duel Oath (keystone: Discharge challenges its target), Duel's End, No Escape, Read Moves
--   (a cue when the challenged starts a cast; the early preview over its head needs the client).
-- Executor: Mana Well's guard (one blow does not break Evocation), Stacking, Pierce (a full Discharge: vulnerability),
--   Split, Fuel, Last Drop (keystone: the Torrent runs while there is mana; no mana regeneration in combat), Torrent
--   Echo, Decay, Torrent's Gift.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Shared = ReplicatedStorage.Shared

local Burn = require(Shared.Logic.Burn)
local SkillData = require(Shared.Data.Skills)
local Skills = require(Shared.Logic.Skills)
local TreeArcanist = require(Shared.Logic.TreeArcanist)
local TreeHooks: any -- Skills/Tree (set in init; requiring it here at load would be a cycle)

local ID = "arcanist"
local CHARGES = SkillData.ARCANE_CHARGES

-- Kinds Arcane Ward keeps off, Power Window counts and No Escape blocks.
local CONTROL: { [string]: boolean } = { stun = true, freeze = true, root = true, fear = true, silence = true }
local ESCAPE_TYPES: { [string]: boolean } = { blink = true, charge = true }
local JUMP_RADIUS = 12 -- studs: Brand's lightning jump and Split look this far for the next enemy
local GIFT_RADIUS = 30 -- studs: Torrent's Gift's ally
local BREAK_RADIUS = 60 -- studs around the Mage where Break Rune looks for casting enemies (runes stay near)
local TRAIL = { seconds = 3, width = 5, pulse = 0.5 } -- Blink Trail's strip behind the blink

local Arcanist: any = { id = ID }

local services: any = nil

-- Per-cast data (weak keys: a ctx lives as long as its cast).
local stackBonus: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any
local torrentTicks: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any
local torrentOffset: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any
local torrentGathered: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any
local areaHit: { [any]: { [any]: boolean } } = setmetatable({}, { __mode = "k" }) :: any
local shardDone: { [any]: boolean } = setmetatable({}, { __mode = "k" }) :: any

-- Per target player: the skill Counterspell locked and No Escape (written by the caster, read by the target's casts).
local locks: { [Player]: { skill: string, untilAt: number } } = {}
local noEscape: { [Player]: number } = {}
-- Players with something the watch loop follows (a challenge, a brand, Escapist, Blink Trail).
local watched: { [Player]: boolean } = {}

local function now(): number
	return TreeHooks.now()
end

local function hook(player: Player, name: string): number
	return TreeHooks.hook(player, name)
end

local function st(player: Player): { [string]: any }
	return TreeHooks.state(player, ID)
end

local function maxMana(player: Player): number
	return services.Stat.GetValue(player, "maxMana")
end

local function isDischarge(skill: any): boolean
	return Skills.consumesCharges(skill)
end

local function mainHit(opts: { [string]: any }): boolean
	return not (opts.plain or opts.secondary or opts.lingering or opts.tree)
end

local function alive(entity: any): boolean
	if not entity then
		return false
	end
	if entity.kind == "monster" then
		return entity.monster ~= nil and entity.monster:IsAlive()
	end
	return entity.player ~= nil and entity.player.Parent ~= nil and not services.Resource.IsDead(entity.player)
end

-- Nearest enemy of `ctx` within `radius` of `at`, not in `except`.
local function nearestEnemy(ctx: any, at: Vector3, radius: number, except: { [any]: boolean }): any?
	local best, bestDistance = nil, math.huge
	for _, other in ctx.enemiesInCircle(at, radius) do
		local p = services.Entity.Position(other)
		if not except[other] and p then
			local d = Vector3.new(p.X - at.X, 0, p.Z - at.Z).Magnitude
			if d < bestDistance then
				best, bestDistance = other, d
			end
		end
	end
	return best
end

local function oathValues(player: Player): TreeArcanist.OathValues
	return {
		oathDmg = hook(player, "oathDmg"),
		oathGuard = hook(player, "oathGuard"),
		oathPvpDmg = hook(player, "oathPvpDmg"),
		oathPvpGuard = hook(player, "oathPvpGuard"),
	}
end

-- The running challenge of `player` (Duel Oath), nil when none.
local function challenged(player: Player): any?
	local s = st(player)
	local oath = s.oath
	if oath and now() < oath.untilAt and alive(oath.entity) then
		return oath.entity
	end
	return nil
end

local function challenge(player: Player, entity: any)
	st(player).oath = { entity = entity, untilAt = now() + hook(player, "oathTime") }
	watched[player] = true
	services.Toast(player, "path.arcanist.duelOath.started", nil, "info")
end

-- Counterspell's landed interrupt on `entity` (a player's channel / aim / beam, a monster's cast): true when it broke one.
local function counter(ctx: any, entity: any): boolean
	local lock = TreeArcanist.counterLock(services.StatusEffect.IsBossLike(entity), ctx.value("counterLock"))
	if entity.kind == "player" and entity.player then
		local victim: Player = entity.player
		local skillId = services.Casting(victim)
		if not skillId or not services.Interrupt(victim) then
			return false
		end
		if lock > 0 then
			locks[victim] = { skill = skillId, untilAt = now() + lock }
		end
		return true
	end
	local monster = entity.monster
	if not monster or not monster.InterruptCast then
		return false
	end
	local broke, ability = monster:InterruptCast(lock)
	if broke and ability then
		services.Combat.MonsterTelegraphCancel(monster, ability, nil)
	end
	return broke
end

local function landedCounter(ctx: any, entity: any)
	local player = ctx.player
	services.Toast(player, "skill.counterspell.landed", nil, "info")
	ctx.fx({ v = "counter", t = entity.id, p = services.Entity.Position(entity) }) -- the clients: its own pieces
	-- 10B: a landed counter gives part of the cooldown back
	local refund = ctx.skill.values.counterRefund
	if refund ~= nil and ctx.cooldown > 0 then
		services.ReduceCooldown(player, ctx.skill.id, ctx.cooldown * ctx.value("counterRefund") / 100)
	end
	-- Counter Master
	local gain = hook(player, "counterCharges")
	if gain > 0 then
		services.GiveCharges(player, gain)
	end
	local blink = hook(player, "counterBlink")
	if blink > 0 then
		services.ReduceCooldown(player, "blink", blink)
	end
	-- No Escape: the challenged cannot Blink or dash (a monster is rooted)
	local seconds = hook(player, "noEscape")
	if seconds > 0 and challenged(player) == entity then
		if entity.kind == "player" and entity.player then
			noEscape[entity.player] = now() + seconds
		else
			services.StatusEffect.Apply(
				entity,
				"root",
				{ duration = seconds, source = player, skillId = "arcanist_noEscape", notBoss = true }
			)
		end
	end
end

-- Blink Trail: enemies in the strip from `from` to `to` are slowed for TRAIL.seconds.
local function trail(ctx: any, from: Vector3, to: Vector3, slow: number)
	local offset = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	if offset.Magnitude < 1 then
		return
	end
	local origin = CFrame.lookAt(from, from + offset)
	ctx.fx({ v = "lingering", p = from:Lerp(to, 0.5), r = offset.Magnitude / 2, d = TRAIL.seconds, k = "frost" })
	local pulses = math.floor(TRAIL.seconds / TRAIL.pulse)
	for i = 0, pulses - 1 do
		task.delay(i * TRAIL.pulse, function()
			for _, entity in ctx.enemiesInLine(origin, offset.Magnitude, TRAIL.width) do
				services.StatusEffect.Apply(entity, "slow", {
					duration = TRAIL.pulse + 0.7,
					value = slow,
					source = ctx.player,
					skillId = "arcanist_blinkTrail",
					category = "enemySlow",
				})
			end
		end)
	end
end

-- Break Rune (bridge from the Runist): Runist's RuneService (InRuneOf), loaded lazily; nil while it is not in the game.
local runeService: any = false
local function runes(): any?
	if runeService == false then
		local folder = ServerScriptService:FindFirstChild("Server")
		local svc = folder and folder:FindFirstChild("Services")
		local module = svc and svc:FindFirstChild("RuneService")
		local ok, loaded = pcall(function()
			return if module and module:IsA("ModuleScript") then (require :: any)(module) else nil
		end)
		runeService = if ok and loaded and loaded.InRuneOf then loaded else nil
	end
	return runeService
end

-- Break Rune: an enemy casting in one of `player`'s runes is interrupted (once per breakRune s per enemy). Polled at
-- 4 Hz, so a cast is caught within 0.25 s of its start; a boss's attacks are not casts (Monster.InterruptCast).
local function breakRune(player: Player, gap: number)
	local service = runes()
	local me = services.Entity.GetPlayerEntity(player)
	local at = me and services.Entity.Position(me)
	if not service or not at then
		return
	end
	local s = st(player)
	local gate = s.breakGate or setmetatable({}, { __mode = "k" })
	s.breakGate = gate
	local t = now()
	local function ready(key: any, position: Vector3?): boolean
		return position ~= nil and t >= (gate[key] or 0) and service.InRuneOf(player, position)
	end
	for _, entity in services.Entity.QueryMonsters(at, BREAK_RADIUS) do
		local monster = entity.monster
		if
			monster
			and monster.state == "cast"
			and monster.InterruptCast
			and ready(entity, services.Entity.Position(entity))
		then
			local broke, ability = monster:InterruptCast(0)
			if broke then
				gate[entity] = t + gap
				if ability then
					services.Combat.MonsterTelegraphCancel(monster, ability, nil)
				end
			end
		end
	end
	for _, other in Players:GetPlayers() do
		if other ~= player and services.Casting(other) and services.Pvp.CanAttack(player, other) then
			local entity = services.Entity.GetPlayerEntity(other)
			local position = entity and services.Entity.Position(entity)
			if position and (position - at).Magnitude <= BREAK_RADIUS and ready(other, position) then
				if services.Interrupt(other) then
					gate[other] = t + gap
				end
			end
		end
	end
end

-- Hooks ----------------------------------------------------------------------------------------------------------

function Arcanist.init(bound: any)
	services = bound
	TreeHooks = require(script.Parent) :: any
	-- Last Drop: no mana regeneration in combat
	services.Resource.SetManaRegenBlock(function(player: Player): boolean
		return hook(player, "lastDrop") > 0
	end)
	-- Duel Oath: the challenged hits you for oathGuard % less (PvP oathPvpGuard)
	services.StatusEffect.RegisterReductionProvider(function(player: Player, source: string, attacker: any?): number
		local entity = if hook(player, "oathTime") > 0 then challenged(player) else nil
		if not entity or attacker == nil then
			return 0
		end
		local from = if source == "pvp" then attacker == entity.player else attacker == entity.monster
		if not from then
			return 0
		end
		local _, guard = TreeArcanist.oath(source == "pvp", oathValues(player))
		return guard
	end)
	task.spawn(function()
		while true do
			task.wait(0.25)
			for player in watched do
				local ok, err = pcall(Arcanist.watch, player)
				if not ok then
					warn(`Arcanist.watch: {err}`)
				end
			end
		end
	end)
	Players.PlayerAdded:Connect(function(player: Player)
		watched[player] = true -- Escapist is polled for everyone with the node
	end)
	for _, player in Players:GetPlayers() do
		watched[player] = true
	end
end

-- The 4 Hz watch: the challenge (fled, dead: Duel's End), Brand's endless burn, Break Rune, Escapist.
function Arcanist.watch(player: Player)
	if player.Parent == nil then
		watched[player] = nil
		return
	end
	local s = st(player)
	local t = now()
	-- Duel Oath
	local oath = s.oath
	if oath then
		local entity = oath.entity
		if not alive(entity) then
			s.oath = nil
			if hook(player, "duelEnd") > 0 and not services.Resource.IsDead(player) then
				local me = services.Entity.GetPlayerEntity(player)
				local at = me and services.Entity.Position(me)
				local range = hook(player, "oathRange")
				local nextOne: any = nil
				if at then
					local best = math.huge
					for _, other in services.Entity.QueryMonsters(at, range) do
						local p = services.Entity.Position(other)
						local ok = other.monster ~= nil
							and other.monster:IsAlive()
							and not other.monster:LockedFor(player)
						if ok and p and (p - at).Magnitude < best then
							nextOne, best = other, (p - at).Magnitude
						end
					end
				end
				services.Resource.Add(player, "mana", maxMana(player) * hook(player, "duelEndMana") / 100)
				if nextOne then
					challenge(player, nextOne)
				end
			end
		elseif t >= oath.untilAt then
			s.oath = nil
		else
			-- Read Moves: a cue the moment the challenged starts a cast (a player's channel / aim / beam, a monster's
			-- ability; a boss's attacks run on the Boss script and are not seen here)
			if hook(player, "readMoves") > 0 then
				local cast: any = if entity.kind == "player" and entity.player
					then services.Casting(entity.player)
					elseif entity.monster and entity.monster.state == "cast" then entity.monster.castAbility
					else nil
				if cast ~= nil and cast ~= oath.seen then
					services.Toast(player, "path.arcanist.readMoves.cast", nil, "warning")
				end
				oath.seen = cast
			end
			local me = services.Entity.GetPlayerEntity(player)
			local at = me and services.Entity.Position(me)
			local distance = if at then services.Entity.BodyDistance(entity, at) else nil
			if TreeArcanist.oathFled(distance, hook(player, "oathRange")) then
				-- the drawback: the challenged got away, you lose oathMana % of your max mana
				local _, mana = services.Resource.Get(player)
				local loss = math.min(mana, maxMana(player) * hook(player, "oathMana") / 100)
				if loss > 0 then
					services.Resource.SpendMana(player, loss)
				end
				s.oath = nil
				services.Toast(player, "path.arcanist.duelOath.fled", nil, "warning")
			end
		end
	end
	-- Brand (fire): your burn on a branded target does not run out. It is topped up only in its last second: pushing it
	-- 1 s further every second kept its unpaid rest at the full duration, so every new burn (EffectStack.accumulate)
	-- added its whole total for good and the burn grew without a limit (balance model, drzewka 2.0)
	local brands = s.brands
	if brands then
		for entity, untilAt in brands do
			if t >= untilAt or not alive(entity) then
				brands[entity] = nil
			elseif (s.brandTick or 0) <= t and hook(player, "brandBurn") > 0 then
				local burn = services.StatusEffect.FromSource(entity, "burn", player)
				if burn and burn.expiresAt - t <= 1 then
					services.StatusEffect.Extend(entity, player, Burn.KEY, 1)
				end
			end
		end
		if (s.brandTick or 0) <= t then
			s.brandTick = t + 1
		end
	end
	-- Break Rune
	local gap = hook(player, "breakRune")
	if gap > 0 then
		breakRune(player, gap)
	end
	-- Escapist: low health recovers Blink (once per escapistCd s)
	local threshold = hook(player, "escapistHp")
	if threshold > 0 then
		local hp = services.Resource.Get(player)
		local maxHp = services.Stat.GetValue(player, "maxHp")
		local fraction = if maxHp > 0 then hp / maxHp else nil
		if
			TreeArcanist.escapist(fraction, threshold, s.escapistAt or 0, t) and not services.Resource.IsDead(player)
		then
			s.escapistAt = t + hook(player, "escapistCd")
			services.ReduceCooldown(player, "blink", 1e6)
			if s.blink then
				s.blink = { left = math.max(1, s.blink.left), nextAt = s.blink.nextAt }
			end
			services.Toast(player, "path.arcanist.escapist.ready", nil, "info")
		end
	end
end

function Arcanist.canCast(player: Player, skill: any): (boolean, string?)
	local lock = locks[player]
	if lock and lock.skill == skill.id then
		if now() < lock.untilAt then
			return false, "cast.error.countered"
		end
		locks[player] = nil
	end
	if ESCAPE_TYPES[skill.type] then
		local blockedUntil = noEscape[player]
		if blockedUntil and now() < blockedUntil then
			return false, "cast.error.noEscape"
		end
		-- Duel Oath's drawback: no Blink while the challenge runs
		if skill.type == "blink" and hook(player, "oathTime") > 0 and challenged(player) then
			return false, "cast.error.oathBlink"
		end
	end
	return true, nil
end

-- Last Drop: the Torrent runs (lastDropMax s at most) until the mana is gone.
function Arcanist.adjustSkill(player: Player, skill: any, _behaviour: any): any?
	if skill.type == "beam" then
		local seconds = hook(player, "lastDropMax")
		if seconds > 0 and (skill.duration or 0) < seconds then
			local copy = table.clone(skill)
			copy.duration = seconds
			return copy
		end
	end
	return nil
end

-- Shadow Step: the Blink cooldown of a use when another use is left (or the earliest refill).
function Arcanist.cooldown(player: Player, skill: any, seconds: number): number
	if skill.type ~= "blink" then
		return seconds
	end
	local uses = math.floor(hook(player, "shadowStep"))
	if uses <= 1 then
		return seconds
	end
	local s = st(player)
	local state, wait = TreeArcanist.blinkUse(s.blink or { left = uses, nextAt = nil }, now(), seconds, uses)
	s.blink = state
	return wait
end

function Arcanist.beforeCast(ctx: any)
	local player = ctx.player
	local skill = ctx.skill
	local s = st(player)
	local t = now()
	if skill.type == "blink" then
		s.blinkFrom = ctx.root.Position
	end
	if not Skills.isSpell(skill) then
		return
	end
	local target = ctx.target
	-- Stacking: the bonus of this cast on its target
	local per = hook(player, "stacking")
	if per > 0 and target then
		local bonus, nextState = TreeArcanist.stack(s.stack, target.id, per, hook(player, "stackingMax"))
		s.stack = nextState
		if bonus > 0 then
			stackBonus[ctx] = bonus
		end
	end
	if isDischarge(skill) then
		-- Fuel: a Discharge right after the Torrent
		local fuel = hook(player, "fuel")
		if fuel > 0 and TreeArcanist.recent(s.torrentAt, t, hook(player, "fuelWindow")) then
			ctx.castMul *= 1 + fuel / 100
			s.torrentAt = nil
		end
	else
		-- Recoup: the mana of the spells that build the charges
		if hook(player, "recoup") > 0 then
			s.spent = (s.spent or 0)
				+ Skills.cost(skill, ctx.rank, ctx.character.level, ctx.character.class, ctx.costMods)
		end
	end
	if skill.type == "beam" then
		torrentTicks[ctx] = 0
		torrentGathered[ctx] = 0
		local window = hook(player, "torrentEcho")
		local start = if window > 0 then TreeArcanist.echoStart(s.echoTick, s.echoAt, t, window) else 1
		if start > 1 then
			torrentOffset[ctx] = start - 1
		end
		s.echoTick, s.echoAt = nil, nil
	end
end

function Arcanist.afterCast(ctx: any)
	local player = ctx.player
	local skill = ctx.skill
	local s = st(player)
	local t = now()
	if skill.id == "manaShield" then
		s.mirrorAt = t
		s.wellBlows = nil
	elseif skill.id == "evocation" then
		-- Mana Well's guard: one blow does not break this Evocation
		s.wellBlows = if hook(player, "manaWellGuard") > 0 then 1 else nil
	elseif skill.type == "blink" then
		local slow = hook(player, "blinkTrail")
		local from = s.blinkFrom
		if slow > 0 and from then
			trail(ctx, from, ctx.root.Position, slow)
		end
		s.blinkFrom = nil
	end
	if isDischarge(skill) then
		local spent = ctx.chargesSpent or 0
		local back = TreeArcanist.recoup(s.spent or 0, spent, hook(player, "recoupCharges"), hook(player, "recoup"))
		if back > 0 then
			services.Resource.Add(player, "mana", back)
		end
		s.spent = 0
	elseif Skills.isSpell(skill) then
		-- Power Window: a spell on a target under (or just out of) your control gives a second charge
		local target = ctx.target
		local windows = s.windows
		local windowEnd = if target and windows then windows[target] else nil
		if windowEnd and t <= windowEnd then
			services.GiveCharges(player, 1)
		end
	end
end

-- Mana Well: the guarded Evocation survives one blow.
function Arcanist.uninterruptible(player: Player, skill: any): boolean
	if skill.id ~= "evocation" then
		return false
	end
	local s = st(player)
	local blows = s.wellBlows
	if blows and blows > 0 then
		s.wellBlows = blows - 1
		return true
	end
	return false
end

function Arcanist.damageMul(ctx: any, entity: any, opts: { [string]: any }): number
	local player = ctx.player
	local mul = 1
	if opts.lingering then
		return mul
	end
	-- Mirror Shield (PvP): a main spell hit within `mirror` s of the target's Mana Shield goes back to its caster
	local victim: Player? = if entity.kind == "player" then entity.player else nil
	if victim and mainHit(opts) and Skills.isSpell(ctx.skill) then
		local window = hook(victim, "mirror")
		local vs = st(victim)
		if window > 0 and TreeArcanist.recent(vs.mirrorAt, now(), window) then
			vs.mirrorAt = nil
			local percent = ctx.value("dmg")
			task.defer(function()
				services.Combat.DealDamage(victim, ctx.caster, {
					kind = "magic",
					multiplier = percent / 100,
					isSkill = true,
					canDodge = false,
				}, nil, { noProc = true, consumeShot = false })
			end)
			services.Toast(victim, "path.arcanist.mirror.reflected", nil, "info")
			return 0
		end
	end
	-- Stacking
	local bonus = stackBonus[ctx]
	if bonus and ctx.target == entity then
		mul *= 1 + bonus / 100
	end
	-- Duel Oath
	if hook(player, "oathTime") > 0 and challenged(player) == entity then
		local dmg = TreeArcanist.oath(entity.kind == "player", oathValues(player))
		mul *= dmg
	end
	-- Mage Hunter: a target casting or wearing a shield
	local hunter = hook(player, "mageHunter")
	if hunter > 0 then
		local casting = if victim
			then services.Casting(victim) ~= nil
			else entity.monster ~= nil and entity.monster.state == "cast"
		local status = services.StatusEffect
		local shielded = status.Has(entity, "shield") or status.Has(entity, "manaShield")
		mul *= TreeArcanist.mageHunter(casting, shielded, hunter)
	end
	-- Torrent Echo: the restarted Torrent's ticks count from its offset
	if ctx.skill.type == "beam" and opts.primary then
		local offset = torrentOffset[ctx]
		if offset then
			local n = (torrentTicks[ctx] or 0) + 1
			local dmg, growth = ctx.value("dmg"), ctx.value("growth")
			local base = Skills.beamTickPct(dmg, growth, n)
			if base > 0 then
				mul *= Skills.beamTickPct(dmg, growth, n + offset) / base
			end
		end
	end
	return mul
end

-- The Torrent's tick n (a main beam hit): Split, Fuel, Decay, Torrent's Gift and Echo's count.
local function torrentTick(ctx: any, entity: any, hit: any)
	local player = ctx.player
	local s = st(player)
	local n = (torrentTicks[ctx] or 0) + 1
	torrentTicks[ctx] = n
	s.torrentAt = now()
	s.echoTick, s.echoAt = n + (torrentOffset[ctx] or 0), now()
	local interval = ctx.skill.interval or 0.5
	local perSecond = math.max(1, math.floor(1 / interval + 0.5))
	-- Fuel: a charge every second of the beam
	if hook(player, "fuel") > 0 and n % perSecond == 0 then
		services.GiveCharges(player, 1)
	end
	-- Split: the beam jumps to a second target
	local split = hook(player, "split")
	local at = services.Entity.Position(entity)
	if split > 0 and at then
		local other = nearestEnemy(ctx, at, JUMP_RADIUS, { [entity] = true })
		if other then
			ctx.fx({ v = "arc", path = { entity.id, other.id } })
			ctx.damage(other, hit.percent * split / 100, { secondary = true, consumeShot = false, tree = ID })
		end
	end
	-- Decay: every `decay` s of the beam a burst of decayShare % of what it gathered
	local every = hook(player, "decay")
	if every > 0 then
		torrentGathered[ctx] = (torrentGathered[ctx] or 0) + hit.percent
		local ticks = math.max(1, math.floor(every / interval + 0.5))
		if n % ticks == 0 then
			local burst = TreeArcanist.decay(torrentGathered[ctx], hook(player, "decayShare"))
			torrentGathered[ctx] = 0
			if burst > 0 and at then
				ctx.fx({ v = "splash", p = at, r = 4 })
				ctx.damage(entity, burst, { consumeShot = false, noProc = true, tree = ID })
			end
		end
	end
	-- Torrent's Gift: a share of the tick's mana to the nearest ally
	local gift = hook(player, "torrentGift")
	if gift > 0 then
		local drain = Skills.drain(ctx.skill, ctx.rank, maxMana(player), ctx.costMods, ctx.character.level)
		local from = ctx.root.Position
		local best, bestDistance = nil, math.huge
		for _, ally in ctx.alliesInCircle(from, GIFT_RADIUS) do
			local e = if ally ~= player then services.Entity.GetPlayerEntity(ally) else nil
			local p = e and services.Entity.Position(e)
			if p and (p - from).Magnitude < bestDistance then
				best, bestDistance = ally, (p - from).Magnitude
			end
		end
		if best and drain > 0 then
			services.Resource.Add(best, "mana", drain * gift / 100)
		end
	end
end

function Arcanist.onSpellHit(ctx: any, entity: any, hit: any, opts: { [string]: any })
	if opts.tree == ID then
		return
	end
	local player = ctx.player
	local skill = ctx.skill
	-- Arcane Shard (bridge): an area spell that hits shardMin+ enemies gives a charge (once per cast)
	local shardMin = hook(player, "shardMin")
	if shardMin > 0 and ctx.tag == "area" and not opts.lingering then
		local seen = areaHit[ctx]
		if not seen then
			seen = {}
			areaHit[ctx] = seen
		end
		if not shardDone[ctx] and not seen[entity] then
			seen[entity] = true
			local count = 0
			for _ in seen do
				count += 1
			end
			if count >= shardMin then
				shardDone[ctx] = true
				services.GiveCharges(player, 1)
			end
		end
	end
	if not opts.primary then
		return
	end
	if skill.type == "beam" then
		torrentTick(ctx, entity, hit)
		return
	end
	if skill.values.counterLock ~= nil then
		if counter(ctx, entity) then
			landedCounter(ctx, entity)
		end
		return
	end
	if not isDischarge(skill) then
		return
	end
	local spent = ctx.chargesSpent or 0
	local t = now()
	local s = st(player)
	-- Duel Oath: Discharge challenges its target
	if hook(player, "oathTime") > 0 and challenged(player) ~= entity then
		challenge(player, entity)
	elseif hook(player, "oathTime") > 0 then
		s.oath.untilAt = t + hook(player, "oathTime")
	end
	-- Brand: the mark and its element
	local brand = hook(player, "brand")
	if brand > 0 then
		local brands = s.brands or {}
		s.brands = brands
		brands[entity] = t + brand
		watched[player] = true
		local slow = hook(player, "brandCastSlow")
		if slow > 0 then
			services.StatusEffect.Apply(entity, "attackSlow", {
				duration = brand,
				value = slow,
				source = player,
				skillId = "arcanist_brand",
				category = "enemyAttackSlow",
			})
		end
		local jumps = math.floor(hook(player, "brandJumps"))
		local at = services.Entity.Position(entity)
		if jumps > 0 and at then
			local hitSet: { [any]: boolean } = { [entity] = true }
			local from = entity
			for _ = 1, jumps do
				local p = services.Entity.Position(from)
				local other = p and nearestEnemy(ctx, p, JUMP_RADIUS, hitSet)
				if not other then
					break
				end
				hitSet[other] = true
				ctx.fx({ v = "arc", path = { from.id, other.id } })
				ctx.damage(
					other,
					hit.percent * hook(player, "brandJumpPct") / 100,
					{ secondary = true, consumeShot = false, tree = ID }
				)
				from = other
			end
		end
	end
	-- Pierce: a full Discharge leaves the target open to the whole party
	local pierce = hook(player, "pierce")
	if pierce > 0 and spent >= CHARGES.max then
		services.StatusEffect.Apply(entity, "vulnerability", {
			duration = hook(player, "pierceTime"),
			value = pierce,
			source = player,
			skillId = "arcanist_pierce",
		})
	end
	-- Arcane Shard (bridge): a full Discharge bursts around the target
	local radius = hook(player, "shardRadius")
	local at = services.Entity.Position(entity)
	if radius > 0 and spent >= CHARGES.max and at then
		ctx.fx({ v = "splash", p = at, r = radius })
		for _, other in ctx.enemiesInCircle(at, radius) do
			if other ~= entity then
				ctx.damage(other, hit.percent * hook(player, "shardPct") / 100, {
					secondary = true,
					consumeShot = false,
					tree = ID,
				})
			end
		end
	end
end

-- Arcane Ward: Mana Shield shrugs off one control (once per arcaneWard s). Power Window: your control on a target
-- opens its window (the control's time + powerWindow s).
function Arcanist.onStatusApplied(entity: any, kind: string, options: { [string]: any }, source: Player?)
	if not CONTROL[kind] then
		return
	end
	if source then
		local window = hook(source, "powerWindow")
		if window > 0 then
			local s = st(source)
			local windows = s.windows or setmetatable({}, { __mode = "k" })
			s.windows = windows
			windows[entity] = now() + (options.duration or 0) + window
		end
	end
	local victim: Player? = if entity.kind == "player" then entity.player else nil
	if not victim or source == victim then
		return
	end
	local rest = hook(victim, "arcaneWard")
	if rest <= 0 or not services.StatusEffect.Has(entity, "manaShield") then
		return
	end
	local s = st(victim)
	if now() < (s.wardAt or 0) then
		return
	end
	s.wardAt = now() + rest
	services.StatusEffect.Remove(entity, kind, options.skillId)
	services.Toast(victim, "path.arcanist.arcaneWard.absorbed", nil, "info")
end

function Arcanist.onPlayerRemoving(player: Player)
	locks[player] = nil
	noEscape[player] = nil
	watched[player] = nil
end

return Arcanist
