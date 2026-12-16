--!strict
-- drzewka 2.0 Mag, Runist (zespol/drzewka/mag/WDROZENIE.md "Runy"): runes on the ground. Pure rules in Logic/Runes,
-- numbers in Data/Skills.RUNE, the skills' values and the nodes' hooks (SkillService.PassiveHook).
--   * Weave Rune (Skills/Types/Rune): at most Runes.limit per Mage (a new one pushes out the oldest), for the skill's
--     duration. Every RUNE.pulse s allies inside get the skill's allyEffects and enemies inside a values.dmg % tick of
--     the cast (the adaptive status of the weapon's element). Lone Warden: alone, the effects x Runes.strength.
--   * Nodes on the runes: Cleanse (an ally stepping in loses one harmful effect), Anchor (slow + "anchor": no dash),
--     Rune Circle (wider; RUNE wait in a rune = control by element), Ward Field (shields every N s), Rune Web (lines
--     between runes slow and carry the status), Rune Burst / Wybuchowe Runy (a fading rune bursts its status and slows).
--   * Seal Cage (cage = true): a blow at the cast, then every enemy inside stays inside until it ends (pulled back to
--     the rim; bosses and Elite II only slowed); Silence, Stillness, Cell and Pen act on it.
--   * Small runes (Spill Rune at a dying enemy, Focus Rune at Evocation) slow enemies / give allies mana.
--   * Without runes: Last Breath and Unbroken Circle watch the allies within the party aura radius (AURA.radius).
-- Each rune is a replicated anchor in Workspace.Vaelthorn_Runes (attributes Owner, SkillId, Kind, Radius, EndsAt,
-- Element); clients draw the circle and the glyph (VfxController). Control on bosses: Traits.bossStun (Control).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Context = require(script.Parent.Parent.Skills.Context)
local Log = require(Shared.Util.Log)
local PathData = require(Shared.Data.Paths)
local Push = require(script.Parent.Parent.Skills.Push)
local Runes = require(Shared.Logic.Runes)
local SkillData = require(Shared.Data.Skills)
local Traits = require(Shared.Logic.Traits)

local log = Log.new("Runes")

local RUNE = SkillData.RUNE
local FOLDER = "Vaelthorn_Runes"

local RuneService = {
	Name = "RuneService",
	Deps = {
		"EntityService",
		"StatusEffectService",
		"ResourceService",
		"StatService",
		"PvpService",
		"SkillService",
		"CharacterService",
	},
}

local EntityService: any
local StatusEffectService: any
local ResourceService: any
local StatService: any
local PvpService: any
local SkillService: any

export type Kind = "weave" | "cage" | "spill" | "focus"

type Rec = {
	id: number,
	x: number,
	z: number,
	radius: number,
	placedAt: number,
	endsAt: number,
	y: number,
	owner: Player,
	kind: Kind,
	skillId: string,
	element: string?,
	ctx: any?, -- the cast's Skills/Context ctx (damage, effects); small runes of hooks may have none
	dmg: number, -- % tick of the weave rune
	nextPulse: number,
	model: Model?,
	entered: { [any]: number }, -- enemy entity -> when it stepped in (Rune Circle)
	allies: { [Player]: boolean }, -- allies inside at the last pulse (Cleanse on stepping in)
	caged: { [any]: boolean }, -- Seal Cage: enemies locked in
}

type Gates = {
	ward: number?,
	angel: number?,
	great: number?,
	still: number?,
	web: number?,
	breath: { [Player]: number },
	cleanse: { [Player]: number },
}

local weave: { [Player]: { Rec } } = {} -- Weave Runes (limited)
local others: { [Player]: { Rec } } = {} -- the cage and the small runes
local gates: { [Player]: Gates } = {}
local lastCtx: { [Player]: any } = {} -- the latest rune / shield cast (status of Shield Retort)
local nextId = 0
local bound: any = nil -- Skills/Context services (Runist.init): Interrupt, Fx

-- Control kinds (WDROZENIE "Kontrola Runisty"): any of them from a player = the target is under that player's control.
local CONTROL: { string } = { "stun", "freeze", "root", "fear", "silence", "slow" }
-- Harmful kinds a Cleanse takes off, the worst first (one per stepping in).
local CLEANSE_ORDER: { string } =
	{ "stun", "freeze", "fear", "silence", "root", "anchor", "slow", "poison", "bleed", "burn", "weaken", "attackSlow" }
local TICK_OPTS = { lingering = true, plain = true, consumeShot = false, tree = "runist" }
local BURST_OPTS = { secondary = true, plain = true, consumeShot = false, tree = "runist" }

local function hook(player: Player, id: string): number
	return SkillService.PassiveHook(player, id)
end

local function gatesOf(player: Player): Gates
	local g = gates[player]
	if not g then
		g = { breath = {}, cleanse = {} }
		gates[player] = g
	end
	return g :: Gates
end

local function flat(v: Vector3): Runes.Flat
	return { x = v.X, z = v.Z }
end

local function folder(): Folder
	local existing = Workspace:FindFirstChild(FOLDER)
	if existing and existing:IsA("Folder") then
		return existing
	end
	local made = Instance.new("Folder")
	made.Name = FOLDER
	made.Parent = Workspace
	return made
end

local function spawnModel(rec: Rec): Model
	local model = Instance.new("Model")
	model.Name = `Rune_{rec.owner.UserId}_{rec.id}`
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local anchor = Instance.new("Part")
	anchor.Name = "Anchor"
	anchor.Size = Vector3.new(0.4, 0.4, 0.4)
	anchor.Transparency = 1
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.CanTouch = false
	anchor.CFrame = CFrame.new(rec.x, rec.y, rec.z)
	anchor.Parent = model
	model.PrimaryPart = anchor
	model:SetAttribute("Owner", rec.owner.UserId)
	model:SetAttribute("SkillId", rec.skillId)
	model:SetAttribute("Kind", rec.kind)
	model:SetAttribute("Radius", rec.radius)
	model:SetAttribute("EndsAt", Workspace:GetServerTimeNow() + (rec.endsAt - os.clock()))
	model:SetAttribute("Element", rec.element)
	model.Parent = folder()
	return model
end

local function removeModel(rec: Rec)
	local model = rec.model
	rec.model = nil
	if model and model.Parent ~= nil then
		model:Destroy()
	end
end

local function alive(entity: any): boolean
	if entity.kind == "monster" then
		return entity.monster ~= nil and entity.monster:IsAlive()
	end
	return entity.player ~= nil and entity.player.Parent ~= nil and not ResourceService.IsDead(entity.player)
end

local function isEnemy(owner: Player, entity: any): boolean
	if entity.kind == "monster" then
		return entity.monster ~= nil and entity.monster:IsAlive() and not entity.monster:LockedFor(owner)
	end
	local other = entity.player
	return other ~= nil and other ~= owner and (PvpService.CanAttack(owner, other)) == true
end

-- Enemies of `owner` within `radius` (flat for players, body edge for monsters).
local function enemiesIn(owner: Player, center: Vector3, radius: number): { any }
	local out = {}
	for _, entity in EntityService.QueryMonsterBodies(center, radius) do
		if isEnemy(owner, entity) then
			table.insert(out, entity)
		end
	end
	for _, entity in EntityService.QueryPlayers(center, radius + 4) do
		local p = EntityService.Position(entity)
		local d = p and Vector3.new(p.X - center.X, 0, p.Z - center.Z).Magnitude
		if d and d <= radius + 1.5 and isEnemy(owner, entity) then
			table.insert(out, entity)
		end
	end
	return out
end

local function alliesIn(owner: Player, center: Vector3, radius: number): { Player }
	return Context.alliesInCircle(owner, center, radius)
end

-- Distance from `player` to its nearest living ally (nil: none in the help group).
local function nearestAlly(player: Player): number?
	local entity = EntityService.GetPlayerEntity(player)
	local at = entity and EntityService.Position(entity)
	if not at then
		return nil
	end
	local best: number? = nil
	for _, ally in alliesIn(player, at, 1000) do
		if ally ~= player then
			local other = EntityService.GetPlayerEntity(ally)
			local p = other and EntityService.Position(other)
			if p then
				local d = (Vector3.new(p.X, 0, p.Z) - Vector3.new(at.X, 0, at.Z)).Magnitude
				if best == nil or d < best then
					best = d
				end
			end
		end
	end
	return best
end

-- Lone Warden: true while the player has the node and no ally within its radius.
function RuneService.Alone(player: Player): boolean
	local lone = hook(player, "loneRunes")
	if lone <= 0 then
		return false
	end
	return Runes.lone(lone, nearestAlly(player), hook(player, "loneRadius"))
end

-- Whether `entity` is under `player`'s control (a control effect of theirs or locked in their Seal Cage).
function RuneService.UnderControl(entity: any, player: Player): boolean
	for _, kind in CONTROL do
		if StatusEffectService.FromSource(entity, kind, player) then
			return true
		end
	end
	for _, rec in (others[player] or {}) :: { Rec } do
		if rec.kind == "cage" and rec.caged[entity] then
			return true
		end
	end
	return false
end

-- Whether `position` stands in one of `player`'s runes (any kind); for other directions' nodes (Runa Przerwania).
function RuneService.InRuneOf(player: Player, position: Vector3): boolean
	local p = flat(position)
	for _, list in { weave[player] or {}, others[player] or {} } :: { { Rec } } do
		for _, rec in list do
			if Runes.inside(rec, p) then
				return true
			end
		end
	end
	return false
end

-- Control of `kind` for `duration` s from `owner`; lightning's stun also breaks a player's channel. Bosses and Elite II
-- resist it like a player's stun: Traits.bossStun of the time (StatusEffectService.Apply shortens a stun itself; players
-- get Config.PvpCcMultiplier there too). Field Lord, Bonds and Bond Chain hang on StatusEffectService.Apply
-- (Skills/Tree/Runist).
function RuneService.Control(owner: Player, entity: any, kind: string, duration: number, skillId: string): boolean
	if duration <= 0 or not alive(entity) then
		return false
	end
	if kind ~= "stun" and StatusEffectService.IsBossLike(entity) then
		duration = Traits.bossStun(duration)
	end
	local applied = StatusEffectService.Apply(entity, kind, {
		duration = duration,
		source = owner,
		skillId = skillId,
	})
	if applied and kind == "stun" and entity.kind == "player" and entity.player and bound then
		bound.Interrupt(entity.player)
	end
	return applied
end

local function slow(owner: Player, entity: any, pct: number, duration: number, skillId: string)
	if pct > 0 then
		StatusEffectService.Apply(entity, "slow", {
			duration = duration,
			value = pct,
			source = owner,
			skillId = skillId,
			category = "enemySlow",
		})
	end
end

-- Shield Retort (a broken shield bursts its status around the bearer) and Mana Gift (a shield that lasted gives the
-- ally mana): the end callback of every Runist shield. `remaining` <= 0 = broken.
local function shieldEnd(owner: Player): (bearer: any, initial: number, remaining: number?) -> ()
	return function(bearer: any, _initial: number, remaining: number?)
		if owner.Parent == nil then
			return
		end
		local at = EntityService.Position(bearer)
		if (remaining or 0) <= 0 then
			local ctx = lastCtx[owner]
			if ctx and at and hook(owner, "retort") > 0 then
				ctx.fx({ v = "splash", p = at, r = RUNE.retortRadius })
				for _, enemy in enemiesIn(owner, at, RUNE.retortRadius) do
					ctx.damage(enemy, RUNE.retortPct, BURST_OPTS)
				end
			end
		else
			local gift = hook(owner, "manaGift")
			local ally = bearer.player
			if gift > 0 and ally and ally ~= owner and not ResourceService.IsDead(ally) then
				ResourceService.Add(ally, "mana", StatService.GetValue(ally, "maxMana") * gift / 100)
			end
		end
	end
end

-- A Runist shield of `value` on `entity`: through `ctx.shield` (heal bonuses, support lock) when there is a cast.
function RuneService.Shield(owner: Player, entity: any, value: number, duration: number, skillId: string, ctx: any?)
	if value <= 0 or duration <= 0 then
		return
	end
	local opts = { onEnd = shieldEnd(owner), skillId = skillId }
	if ctx then
		ctx.shield(entity, value, duration, opts)
	else
		StatusEffectService.Apply(entity, "shield", {
			duration = duration,
			value = value,
			source = owner,
			skillId = skillId,
			onEnd = opts.onEnd,
		})
	end
end

-- Removes the worst harmful effect from `entity` (Cleanse); true when one went.
local function cleanseOne(entity: any): boolean
	for _, kind in CLEANSE_ORDER do
		if StatusEffectService.Has(entity, kind) then
			StatusEffectService.Remove(entity, kind)
			return true
		end
	end
	return false
end

local function center(rec: Rec): Vector3
	return Vector3.new(rec.x, rec.y, rec.z)
end

-- A rune ends (expired or pushed out): Rune Burst on a weave rune, then the model goes.
local function fade(rec: Rec, expired: boolean)
	removeModel(rec)
	local owner = rec.owner
	if rec.kind ~= "weave" or owner.Parent == nil or ResourceService.IsDead(owner) then
		return
	end
	local burst = hook(owner, "runeBurst")
	if burst <= 0 or not expired then
		return
	end
	local blast = hook(owner, "blastRunes")
	local radius = rec.radius * (if blast > 0 then blast else 1)
	local ctx = rec.ctx
	if ctx then
		ctx.fx({ v = "splash", p = center(rec), r = radius })
	end
	for _, enemy in enemiesIn(owner, center(rec), radius) do
		slow(owner, enemy, burst, RUNE.burstSlowFor, "runist_runeBurst")
		if ctx then
			-- the status of the weapon's element (with Wybuchowe Runy it spreads over the larger circle)
			ctx.damage(enemy, rec.dmg, BURST_OPTS)
		end
	end
end

local function newRec(owner: Player, kind: Kind, skillId: string, at: Vector3, radius: number, duration: number): Rec
	nextId += 1
	local t = os.clock()
	return {
		id = nextId,
		x = at.X,
		z = at.Z,
		y = at.Y,
		radius = radius,
		placedAt = t,
		endsAt = t + duration,
		owner = owner,
		kind = kind,
		skillId = skillId,
		element = nil,
		ctx = nil,
		dmg = 0,
		nextPulse = t,
		model = nil,
		entered = {},
		allies = {},
		caged = {},
	}
end

-- Seal Cage at the cast: the blow, then the enemies inside are locked in (Silence, Stillness, Cell).
local function closeCage(rec: Rec)
	local ctx = rec.ctx
	local owner = rec.owner
	local found = enemiesIn(owner, center(rec), rec.radius)
	local duration = rec.endsAt - rec.placedAt
	local locked = 0
	for _, enemy in found do
		if ctx then
			ctx.damage(enemy, rec.dmg, { areaHits = #found, primary = true })
		end
		if StatusEffectService.IsBossLike(enemy) then
			slow(owner, enemy, RUNE.cageBossSlow, duration, "sealCage")
		else
			rec.caged[enemy] = true
			locked += 1
		end
	end
	local silence = hook(owner, "silence")
	local cell = hook(owner, "cell")
	local stillMin = hook(owner, "stillnessMin")
	local g = gatesOf(owner)
	local still = stillMin > 0 and locked >= stillMin and Runes.off(g.still, rec.placedAt, hook(owner, "stillnessCd"))
	if still then
		g.still = rec.placedAt
	end
	for enemy in rec.caged do
		if silence > 0 then
			RuneService.Control(owner, enemy, "silence", silence, "runist_silence")
		end
		if still then
			RuneService.Control(owner, enemy, "root", hook(owner, "stillness"), "runist_stillness")
		end
		if cell > 0 then
			StatusEffectService.Apply(enemy, "cell", {
				duration = duration,
				source = owner,
				skillId = "runist_cell",
				healCut = cell,
				notBoss = true,
			})
		end
	end
end

-- Places a rune of a cast (Skills/Types/Rune): a Weave Rune or the Seal Cage. Returns the rune's radius.
function RuneService.Place(ctx: any, at: Vector3, radius: number, duration: number): number
	local owner: Player = ctx.player
	local cage = ctx.skill.cage == true
	lastCtx[owner] = ctx
	local size = if cage
		then radius * math.max(1, hook(owner, "pen"))
		else Runes.radius(radius, hook(owner, "runeCircle"))
	local rec = newRec(owner, if cage then "cage" else "weave", ctx.skill.id, at, size, duration)
	rec.element = ctx.element
	rec.ctx = ctx
	rec.dmg = ctx.value("dmg")
	rec.model = spawnModel(rec)
	if cage then
		local list: { Rec } = others[owner] or {}
		others[owner] = list
		for i = #list, 1, -1 do
			if list[i].kind == "cage" then
				fade(table.remove(list, i) :: Rec, false)
			end
		end
		table.insert(list, rec)
		closeCage(rec)
		return size
	end
	local list = weave[owner] or {}
	weave[owner] = list
	for _, old in Runes.place(list :: any, rec :: any, Runes.limit(hook(owner, "fieldRunes"))) do
		fade(old :: any, false)
	end
	-- Repel / Pull (modify nodes on the skill's breakpoints)
	local push = ctx.bp.knockback
	local pull = ctx.bp.pull
	if push or pull then
		for _, enemy in enemiesIn(owner, at, size) do
			if pull then
				Push.pull(enemy, at)
			elseif type(push) == "number" then
				Push.knockback(enemy, at, push)
			end
		end
	end
	return size
end

-- A small rune of a node (Spill Rune: "spill", Focus Rune: "focus") at `at` for `duration` s.
function RuneService.PlaceSmall(owner: Player, at: Vector3, kind: Kind, duration: number, ctx: any?)
	if duration <= 0 then
		return
	end
	local skillId = if kind == "focus" then "runist_focusRune" else "runist_spillRune"
	local rec = newRec(owner, kind, skillId, at, RUNE.smallRadius, duration)
	rec.ctx = ctx
	rec.element = if ctx then ctx.element else nil
	rec.model = spawnModel(rec)
	local list: { Rec } = others[owner] or {}
	others[owner] = list
	-- small runes keep the same limit apart from the weave runes
	local small = 0
	for _, r in list do
		if r.kind == kind then
			small += 1
		end
	end
	if small >= RUNE.max then
		for i, r in list do
			if r.kind == kind then
				fade(table.remove(list, i) :: Rec, false)
				break
			end
		end
	end
	table.insert(list, rec)
end

-- Every RUNE.pulse s: a weave rune's allies and enemies.
local function pulseWeave(rec: Rec, t: number, strength: number)
	local owner = rec.owner
	local ctx = rec.ctx
	local at = center(rec)
	local cleanse = hook(owner, "cleanse")
	local g = gatesOf(owner)
	local ward = hook(owner, "wardField")
	local wardNow = ward > 0 and Runes.off(g.ward, t, ward)
	local inside: { [Player]: boolean } = {}
	for _, ally in alliesIn(owner, at, rec.radius) do
		inside[ally] = true
		local entity = EntityService.GetPlayerEntity(ally)
		if not entity then
			continue
		end
		if ctx then
			for _, effect in ctx.skill.allyEffects or {} do
				ctx.applyEffect(entity, effect, { scale = strength })
			end
		end
		if cleanse > 0 and not rec.allies[ally] and Runes.off(g.cleanse[ally], t, cleanse) then
			if cleanseOne(entity) then
				g.cleanse[ally] = t
			end
		end
		if wardNow then
			local value = StatService.GetValue(ally, "maxHp") * RUNE.wardPct / 100 * strength
			RuneService.Shield(owner, entity, value, RUNE.wardFor, "runist_wardField", nil)
		end
	end
	if wardNow then
		g.ward = t
	end
	rec.allies = inside
	local anchor = hook(owner, "anchor")
	local circle = hook(owner, "runeCircleWait")
	local seen: { [any]: boolean } = {}
	for _, enemy in enemiesIn(owner, at, rec.radius) do
		seen[enemy] = true
		rec.entered[enemy] = rec.entered[enemy] or t
		if ctx and rec.dmg > 0 then
			ctx.damage(enemy, rec.dmg * strength, TICK_OPTS)
		end
		if anchor > 0 then
			slow(owner, enemy, anchor, RUNE.pulse + 0.5, "runist_anchor")
			StatusEffectService.Apply(enemy, "anchor", {
				duration = RUNE.pulse + 0.5,
				source = owner,
				skillId = "runist_anchor",
			})
		end
		if circle > 0 and Runes.ready(rec.entered[enemy], t, circle) then
			local kind = Runes.circleKind(rec.element)
			local seconds = Runes.circleDuration(rec.element, hook(owner, "runeCircleCc"))
			if kind == "freeze" and ctx then
				ctx.freeze(enemy, seconds) -- bosses and Elite II: Deep Chill (Logic/Chill)
			else
				RuneService.Control(owner, enemy, kind, seconds, "runist_runeCircle")
			end
			rec.entered[enemy] = t -- the next control after another full wait
		end
	end
	for enemy in rec.entered do
		if not seen[enemy] then
			rec.entered[enemy] = nil
		end
	end
end

local function pulseSmall(rec: Rec)
	local owner = rec.owner
	local at = center(rec)
	if rec.kind == "focus" then
		for _, ally in alliesIn(owner, at, rec.radius) do
			ResourceService.Add(ally, "mana", StatService.GetValue(ally, "maxMana") * RUNE.focusMana / 100)
		end
	elseif rec.kind == "spill" then
		for _, enemy in enemiesIn(owner, at, rec.radius) do
			slow(owner, enemy, RUNE.spillSlow, RUNE.pulse + 0.5, "runist_spillRune")
		end
	end
end

-- Seal Cage every tick: new enemies inside are locked too; locked ones outside go back to the rim.
local function holdCage(rec: Rec)
	local at = center(rec)
	for _, enemy in enemiesIn(rec.owner, at, rec.radius) do
		if not rec.caged[enemy] and not StatusEffectService.IsBossLike(enemy) then
			rec.caged[enemy] = true
		end
	end
	for enemy in rec.caged do
		if not alive(enemy) then
			rec.caged[enemy] = nil
			continue
		end
		local p = EntityService.Position(enemy)
		local back = p and Runes.cageClamp(flat(at), math.max(1, rec.radius - 1), flat(p))
		if p and back then
			Push.pull(enemy, Vector3.new(back.x, p.Y, back.z))
		end
	end
end

-- Rune Web: once a pulse, lines between the owner's weave runes slow and carry the status.
local function web(owner: Player, list: { Rec }, t: number)
	if #list < 2 or hook(owner, "runeWeb") <= 0 then
		return
	end
	local g = gatesOf(owner)
	if not Runes.off(g.web, t, RUNE.pulse) then
		return
	end
	g.web = t
	for _, pair in Runes.webPairs(#list) do
		local a, b = list[pair[1]], list[pair[2]]
		local mid = Vector3.new((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2)
		local half = math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) / 2
		for _, enemy in enemiesIn(owner, mid, half + RUNE.webWidth) do
			local p = EntityService.Position(enemy)
			if p and Runes.segmentDistance({ x = a.x, z = a.z }, { x = b.x, z = b.z }, flat(p)) <= RUNE.webWidth then
				slow(owner, enemy, RUNE.webSlow, RUNE.pulse + 0.5, "runist_runeWeb")
				local ctx = b.ctx or a.ctx
				if ctx then
					ctx.damage(enemy, b.dmg / 2, TICK_OPTS)
				end
			end
		end
	end
end

-- Last Breath and Unbroken Circle: allies within the party aura radius of the Runist.
local function guard(owner: Player, t: number)
	local breathHp = hook(owner, "lastBreathHp")
	local angel = hook(owner, "unbrokenCircle")
	if breathHp <= 0 and angel <= 0 then
		return
	end
	local entity = EntityService.GetPlayerEntity(owner)
	local at = entity and EntityService.Position(entity)
	if not at or ResourceService.IsDead(owner) then
		return
	end
	local g = gatesOf(owner)
	local angelReady = angel > 0 and Runes.off(g.angel, t, angel)
	for _, ally in alliesIn(owner, at, PathData.AURA.radius) do
		local allyEntity = EntityService.GetPlayerEntity(ally)
		if not allyEntity then
			continue
		end
		if breathHp > 0 and Runes.off(g.breath[ally], t, hook(owner, "lastBreathCd")) then
			local hp = ResourceService.Get(ally)
			local maxHp = StatService.GetValue(ally, "maxHp")
			if maxHp > 0 and hp / maxHp * 100 < breathHp then
				g.breath[ally] = t
				RuneService.Shield(owner, allyEntity, maxHp * RUNE.breathPct / 100, RUNE.breathFor, "runist_lastBreath")
			end
		end
		if angelReady then
			StatusEffectService.Apply(allyEntity, "guardianAngel", {
				duration = RUNE.angelFor,
				value = RUNE.angelHeal,
				source = owner,
				skillId = "runist_unbrokenCircle",
			})
		end
	end
end

local function ownerGone(owner: Player): boolean
	return owner.Parent == nil or ResourceService.IsDead(owner)
end

local pulseAt = 0

local function step()
	local t = os.clock()
	local pulse = t >= pulseAt
	if pulse then
		pulseAt = t + RUNE.pulse
	end
	for owner, list in weave do
		if ownerGone(owner) then
			for _, rec in list do
				fade(rec, false)
			end
			weave[owner] = nil
			continue
		end
		for _, rec in Runes.expire(list :: any, t) do
			fade(rec :: any, true)
		end
		if pulse and #list > 0 then
			local strength = Runes.strength(RuneService.Alone(owner), hook(owner, "loneRunes"))
			for _, rec in list do
				pulseWeave(rec, t, strength)
			end
			web(owner, list, t)
		end
	end
	for owner, list in others do
		if ownerGone(owner) then
			for _, rec in list do
				fade(rec, false)
			end
			others[owner] = nil
			continue
		end
		for _, rec in Runes.expire(list :: any, t) do
			fade(rec :: any, true)
		end
		for _, rec in list do
			if rec.kind == "cage" then
				holdCage(rec)
			elseif pulse then
				pulseSmall(rec)
			end
		end
	end
	if pulse then
		for _, player in Players:GetPlayers() do
			guard(player, t)
		end
	end
end

-- Runist.init (TreeHooks): the Skills/Context services (Interrupt).
function RuneService.Bind(services: any)
	bound = services
end

-- The latest rune / shield cast of the player (Shield Retort's status).
function RuneService.NoteCast(ctx: any)
	lastCtx[ctx.player] = ctx
end

-- Great Shield's gate: true (and the gate starts) when its cooldown has passed.
function RuneService.TakeGreat(player: Player, gap: number): boolean
	local g = gatesOf(player)
	local t = os.clock()
	if Runes.off(g.great, t, gap) then
		g.great = t
		return true
	end
	return false
end

local function clear(player: Player)
	for _, list in { weave[player] or {}, others[player] or {} } :: { { Rec } } do
		for _, rec in list do
			removeModel(rec)
		end
	end
	weave[player] = nil
	others[player] = nil
	gates[player] = nil
	lastCtx[player] = nil
end

function RuneService.Init(registry)
	EntityService = registry.Get("EntityService")
	StatusEffectService = registry.Get("StatusEffectService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	PvpService = registry.Get("PvpService")
	SkillService = registry.Get("SkillService")
	local CharacterService = registry.Get("CharacterService")
	CharacterService.CharacterLeaving:Connect(clear)
end

function RuneService.Start()
	Players.PlayerRemoving:Connect(clear)
	ResourceService.Died:Connect(function(player: Player)
		-- the runes fall with their Mage; a dead ally's gates stay (cooldowns)
		for _, list in { weave[player] or {}, others[player] or {} } :: { { Rec } } do
			for _, rec in list do
				removeModel(rec)
			end
		end
		weave[player] = nil
		others[player] = nil
	end)
	-- Unbroken Circle: a save starts the gate and the other angels of that Runist go
	StatusEffectService.AngelSaved:Connect(function(_saved: Player, caster: Player?)
		if not caster or hook(caster, "unbrokenCircle") <= 0 then
			return
		end
		gatesOf(caster).angel = os.clock()
		for _, other in Players:GetPlayers() do
			local entity = EntityService.GetPlayerEntity(other)
			if entity then
				StatusEffectService.Remove(entity, "guardianAngel", "runist_unbrokenCircle")
			end
		end
	end)
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator < RUNE.tick then
			return
		end
		accumulator = 0
		local ok, err = pcall(function()
			step()
		end)
		if not ok then
			log:error("rune step failed: %s", tostring(err))
		end
	end)
end

return RuneService
