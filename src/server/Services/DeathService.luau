--!strict
-- Death and respawn (DESIGN §3.4). Nothing is lost. Respawn delay = RespawnBase + RespawnPerLevel x level
-- (halved by the "Fast Return" gamepass). "Respawn now" (Dragon Shards or Robux) skips the countdown.
-- S22: after the countdown the player chooses (RespawnChoice): "city" (the capital's spawn) or "here" (where
-- they fell; Logic/Respawn handles dungeons, falls under the map and blocked spots). No choice within
-- Config.DeathChoiceTimeout seconds = the city. The character comes back with 1 HP, full mana and energy and
-- the respawn protection (StatusEffectService "respawnShield"). Death clears harmful effects.
-- S129: a death on a Blood Moon map during the event (Logic/BloodMoon.paidRespawnBlocked) has no paid (shards) or free
-- VIP skip and no "Fast Return" shortcut; a Robux respawn bought anyway is still honoured (the receipt never hangs).
-- BloodMoonService is taken lazily from the registry (S60 pattern; it does not depend on this service).
-- Audit lochy-R01 P1 (owner 2026-12-15): a death in a running boss fight offers "Back to the fight" in place of the
-- dungeon entrance while the party has comebacks left (DungeonService.ReturnsLeft / TakeReturn, taken lazily): the
-- character stands up at the arena's entry with Config.Boss.returnHp of its health.
-- walka-F (audyt walka-smierc): the `death` branch carries `recap` (Logic/DeathRecap: who, the finishing blow, one tip,
-- the last blows, from a small ring of the last Config.DeathRecap.hits blows fed by ResourceService.Damaged and the
-- named blow of CombatService.CurrentBlow). One step: the place can be picked during the countdown (`chosen`) and acts
-- when it ends; no pick = the city then too (Logic/Respawn.atCountdownEnd, as the screen shows), or at `deadline` where
-- the choice stays open (`stays`: a Cleric near the body, a boss fight one may return to, a paid or VIP skip).
-- The city and the dungeon entrance give full health, only
-- the paid death spot 1 HP; `place` tells what "here" really is. A party Cleric with Resurrection on the bar near the
-- body = `cleric` (his name) and "Wait" (DeathWait: no auto return for Config.DeathRecap.waitSeconds). The body falls
-- (CharacterService.PlayDeathFall). After a respawn the Player attribute "SpawnProtected" (true) marks the protection
-- window (Config.RespawnShieldSeconds): the low-health warning stays quiet meanwhile.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local BloodMoon = require(ReplicatedStorage.Shared.Logic.BloodMoon)

local BossCast = require(Shared.Logic.BossCast)
local Config = require(Shared.Config)
local DeathRecap = require(Shared.Logic.DeathRecap)
local Locale = require(Shared.Util.Locale)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Respawn = require(Shared.Logic.Respawn)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)

local log = Log.new("DeathService")

local DeathService = {
	Name = "DeathService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ResourceService",
		"ZoneService",
		"WorldService",
		"MonetizationService",
		"StatusEffectService",
		"PartyService",
	},
	-- (player) after the character respawned.
	Respawned = Signal.new(),
}

local SPAWN_TAG = "SpawnPoint"

local PlayerStateService: any
local CharacterService: any
local ResourceService: any
local ZoneService: any
local WorldService: any
local MonetizationService: any
local StatusEffectService: any
local PartyService: any
local Registry: any
local BloodMoonService: any
local DungeonService: any
local CombatService: any

type Pending = {
	token: number,
	mapId: string,
	position: Vector3?,
	respawnAt: number, -- server time the choice opens
	deadline: number, -- server time the choice defaults to the city
	busy: boolean, -- a respawn is running
	bloodMoon: boolean, -- S129: died on a Blood Moon map during the event
	place: Respawn.Place, -- walka-F: what "here" really is ("here" | "spawnPoint" | "entrance")
	chosen: Respawn.Choice?, -- walka-F: picked during the countdown, acts when it ends
	stays: boolean, -- the choice stays open after the countdown (Logic/Respawn.staysOpen), else the city acts then
	waiting: boolean, -- walka-F: waits for a Cleric (no auto return until `deadline`)
	cleric: string?, -- walka-F: the party Cleric near the body (his name)
}

local RECAP = Config.DeathRecap
-- walka-F: true on the Player while the respawn protection lasts (pas E: the low-health vignette stays quiet).
local PROTECTED_ATTRIBUTE = "SpawnProtected"
local protectToken: { [Player]: number } = {}

local function setProtected(player: Player, on: boolean)
	local token = (protectToken[player] or 0) + 1
	protectToken[player] = token
	player:SetAttribute(PROTECTED_ATTRIBUTE, if on then true else nil)
	if on then
		task.delay(Config.RespawnShieldSeconds, function()
			if protectToken[player] == token and player.Parent then
				player:SetAttribute(PROTECTED_ATTRIBUTE, nil)
			end
		end)
	end
end
-- walka-F: the last blows each player took (Logic/DeathRecap ring)
local rings: { [Player]: { DeathRecap.Hit } } = {}

local pending: { [Player]: Pending } = {}
local tokenCounter = 0

-- S129: lazily (never in Init).
local function bloodMoonService(): any
	if BloodMoonService == nil and Registry then
		local ok, service = pcall(Registry.Get, "BloodMoonService")
		BloodMoonService = if ok and service then service else false
	end
	return BloodMoonService or nil
end

-- Audit lochy-R01 P1: lazily (DungeonService never depends on this service).
local function dungeonService(): any
	if DungeonService == nil and Registry then
		local ok, service = pcall(Registry.Get, "DungeonService")
		DungeonService = if ok and service then service else false
	end
	return DungeonService or nil
end

-- P1: the party's comebacks left when `player` fell in a running boss fight on `mapId` (nil: none such fight).
local function returnsLeft(player: Player, mapId: string): number?
	local map = Maps.get(mapId)
	local service = if map and map.biome == "dungeon" then dungeonService() else nil
	return if service then service.ReturnsLeft(player) else nil
end

-- walka-F: lazily (CombatService depends on services that depend on this one).
local function combatService(): any
	if CombatService == nil and Registry then
		local ok, service = pcall(Registry.Get, "CombatService")
		CombatService = if ok and service then service else false
	end
	return CombatService or nil
end

-- S129: whether a death on `mapId` now falls under the Blood Moon blocks.
local function bloodMoonDeath(mapId: string): boolean
	local service = bloodMoonService()
	return service ~= nil and BloodMoon.paidRespawnBlocked(service.IsActive(), mapId)
end

-- S129: `ignorePass` = the Blood Moon (the pass does not shorten the countdown).
function DeathService.RespawnDelay(player: Player, level: number, ignorePass: boolean?): number
	local delay = Config.RespawnBase + Config.RespawnPerLevel * level
	if not ignorePass and MonetizationService.HasPass(player, "fastRespawn") then
		delay *= Config.FastRespawnMultiplier
	end
	return delay
end

function DeathService.IsDead(player: Player): boolean
	return pending[player] ~= nil
end

-- Nearest spawn point of the map to `position` (falls back to the map's default spawn).
function DeathService.SpawnCFrame(mapId: string, position: Vector3?): CFrame
	-- Death in a boss dungeon: back in front of the dungeon entrance (DESIGN §3.4, §16).
	local map = Maps.get(mapId)
	if map and map.biome == "dungeon" then
		return WorldService.ResolveLocation(mapId, 0, 0, 0)
	end
	local best: BasePart? = nil
	local bestDistance = math.huge
	for _, instance in CollectionService:GetTagged(SPAWN_TAG) do
		if instance:IsA("BasePart") and instance:GetAttribute("MapId") == mapId then
			local distance = if position then (instance.Position - position).Magnitude else 0
			if distance < bestDistance then
				best = instance
				bestDistance = distance
			end
		end
	end
	if best then
		local spot = best.Position + Vector3.new(0, 3, 0)
		return CFrame.new(spot) * best.CFrame.Rotation
	end
	return WorldService.GetSpawnCFrame(mapId)
end

-- "Here" -------------------------------------------------------------------------------------------------

local function overlapParams(): OverlapParams
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local world = Workspace:FindFirstChild("World")
	params.FilterDescendantsInstances = if world then { world } else {}
	params.RespectCanCollide = true
	return params
end

-- Whether a character can stand at this ground CFrame (from WorldService.GroundCFrame, 4 studs over the
-- ground): no water under the feet, no colliding map geometry in the body.
local function standable(at: CFrame): boolean
	local feet = at.Position - Vector3.new(0, 4, 0)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { Workspace.Terrain }
	params.IgnoreWater = false
	local hit = Workspace:Raycast(feet + Vector3.new(0, 6, 0), Vector3.new(0, -12, 0), params)
	if hit and hit.Material == Enum.Material.Water then
		return false
	end
	local body = CFrame.new(feet + Vector3.new(0, 3, 0))
	return #Workspace:GetPartBoundsInBox(body, Vector3.new(2, 4.5, 2), overlapParams()) == 0
end

-- Ground CFrame where the character fell, or a free spot within Config.RespawnSearchRadius, or nil when the
-- death spot is unusable (Logic/Respawn decides what that means).
local function placeHere(state: Pending): (Respawn.Place, CFrame?)
	local map = Maps.get(state.mapId)
	local position = state.position
	if not map or not position then
		return "spawnPoint", nil
	end
	local lx, lz = position.X - map.offset.x, position.Z - map.offset.z
	local inside = WorldService.IsInsideRegion(state.mapId, position)
	local ground = WorldService.GroundCFrame(state.mapId, lx, lz)
	local belowFloor = position.Y < ground.Position.Y - 4 - 12
	local blocked = not standable(ground)
	local free: CFrame? = nil
	if inside and not belowFloor and blocked then
		for _, offset in Respawn.searchOffsets(Config.RespawnSearchRadius) do
			local candidate = WorldService.GroundCFrame(state.mapId, lx + offset[1], lz + offset[2])
			if
				WorldService.IsInsideRegion(state.mapId, candidate.Position)
				and math.abs(candidate.Position.Y - ground.Position.Y) < 12
				and standable(candidate)
			then
				free = candidate
				break
			end
		end
	end
	local place: Respawn.Place = Respawn.place(map.biome, "here", {
		inside = inside,
		belowFloor = belowFloor,
		blocked = blocked,
		freeNearby = free ~= nil,
	})
	if place == "here" then
		return "here", free or ground
	end
	return place, nil
end

-- (map, CFrame, true when it is the death spot itself: the only paid place)
local function respawnCFrame(player: Player, state: Pending, choice: Respawn.Choice): (string, CFrame, boolean)
	if choice == "city" and not ServerMode.isWorld() then
		-- S127: no capital on an arena server: the own start point (ArenaHost through CharacterService)
		local at, map = CharacterService.SpawnOverride(player)
		if at then
			return map or ServerMode.homeMap(), at, false
		end
		return ServerMode.homeMap(), WorldService.GetSpawnCFrame(ServerMode.homeMap()), false
	end
	if choice == "city" then
		return Config.StartingMap, WorldService.GetSpawnCFrame(Config.StartingMap), false
	end
	local place, at = placeHere(state)
	if place == "here" and at then
		return state.mapId, at, true
	end
	-- Dungeons (entrance) and unusable spots (nearest spawn point) both come from SpawnCFrame.
	return state.mapId, DeathService.SpawnCFrame(state.mapId, state.position), false
end

-- Respawn ------------------------------------------------------------------------------------------------

local function respawn(player: Player, token: number, choice: Respawn.Choice, price: number?)
	local state = pending[player]
	if not state or state.token ~= token or state.busy then
		return
	end
	state.busy = true
	-- P1: "Back to the fight" in a running boss fight (one of the party's comebacks), else as before
	local comeback: CFrame? = nil
	if choice == "here" and returnsLeft(player, state.mapId) then
		comeback = dungeonService().TakeReturn(player)
	end
	local mapId, at, deathSpot = respawnCFrame(player, state, choice)
	if comeback then
		mapId, at, deathSpot = state.mapId, comeback, false
	end
	-- "Here" is paid only when it really is the death spot (respawnCFrame falls back to free places).
	if deathSpot and price and price > 0 then
		local paid = false
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			if gold >= price then
				paid = true
				return gold - price
			end
			return gold
		end)
		if paid then
			Analytics.gold(player, -price, balance, "respawnHere")
		else
			-- Spent meanwhile (trade, auction): the free city instead.
			mapId, at = Config.StartingMap, WorldService.GetSpawnCFrame(Config.StartingMap)
			deathSpot = false
		end
	end
	pending[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "death" }, nil)
	end
	if PlayerStateService.GetPhase(player) ~= "playing" then
		return
	end
	-- walka-F: full health in the city, at a dungeon entrance or a spawn point; 1 HP only at the paid death spot. Full
	-- mana and energy; the protection comes once the new model stands in the world.
	ResourceService.Revive(player)
	if comeback then
		local full = ResourceService.Get(player) -- Revive restored it
		ResourceService.SetHp(player, math.max(1, math.floor(full * Config.Boss.returnHp)))
	elseif deathSpot then
		ResourceService.SetHp(player, 1)
	end
	CharacterService.Respawn(player, at, mapId)
	StatusEffectService.ApplyRespawnShield(player)
	setProtected(player, true)
	log:info("%s respawned (%s) on %s", player.Name, choice, mapId)
	DeathService.Respawned:Fire(player)
end

-- No choice in time: the city.
local function onDeadline(player: Player, token: number)
	local state = pending[player]
	if not state or state.token ~= token then
		return
	end
	local left = state.deadline - Workspace:GetServerTimeNow()
	if left > 0.05 then
		task.delay(left, onDeadline, player, token)
		return
	end
	respawn(player, token, "city")
end

-- walka-F: the countdown ended: a place picked during it acts now (unless the player waits for a Cleric).
local function onCountdown(player: Player, token: number)
	local state = pending[player]
	if not state or state.token ~= token or state.busy then
		return
	end
	local left = state.respawnAt - Workspace:GetServerTimeNow()
	if left > 0.05 then
		task.delay(left, onCountdown, player, token) -- moved (never later today, kept for safety)
		return
	end
	local chosen: Respawn.Choice? = state.chosen
	if not chosen and Respawn.atCountdownEnd(false, state.stays) == "rise" then
		chosen = "city"
	end
	if chosen and not state.waiting then
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		local price = if chosen == "here" and state.place == "here"
			then Respawn.hereCost(if character then character.level else 1, nil)
			else 0
		if price > 0 and (not character or (character.gold or 0) < price) then
			chosen, price = "city" :: Respawn.Choice, 0 -- spent meanwhile: the free city
		end
		task.spawn(respawn, player, token, chosen, price)
	end
end

-- Opens the choice now (paid respawn) and moves the deadline; walka-F: a place picked before acts at once.
local function openChoice(player: Player, state: Pending)
	local now = Workspace:GetServerTimeNow()
	state.stays = true -- paid for (or the VIP's): time to choose
	PlayerStateService.Set(player, { "death", "stays" }, true)
	state.respawnAt = math.min(state.respawnAt, now)
	state.deadline = now + Config.DeathChoiceTimeout
	PlayerStateService.Set(player, { "death", "respawnAt" }, state.respawnAt)
	PlayerStateService.Set(player, { "death", "deadline" }, state.deadline)
	onCountdown(player, state.token)
end

-- walka-F: a party ally with Resurrection on the skill bar, alive and within Config.DeathRecap.clericRange of the body.
local function clericNear(player: Player, state: Pending): string?
	local position = state.position
	if not position then
		return nil
	end
	for _, member in PartyService.Allies(player) do
		local model = member.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		local char: Types.CharacterData? = if member ~= player
				and pending[member] == nil
				and root
			then PlayerStateService.GetCharacter(member)
			else nil
		if char and root and (root.Position - position).Magnitude <= RECAP.clericRange then
			local hotbar: { [string]: string } = char.hotbar or {}
			for _, skillId in hotbar do
				if skillId == "resurrection" then
					return char.name
				end
			end
		end
	end
	return nil
end

-- Whether the choice stays open after the countdown, kept current until it ends (the screen marks the city otherwise).
local function setStays(player: Player, state: Pending)
	if Workspace:GetServerTimeNow() >= state.respawnAt then
		return
	end
	local stays = Respawn.staysOpen(state.cleric ~= nil, returnsLeft(player, state.mapId))
	if stays ~= state.stays then
		state.stays = stays
		PlayerStateService.Set(player, { "death", "stays" }, stays)
	end
end

-- walka-F: while dead, once a second: is a Cleric near? (party allies only, at most a few per dead player)
local function watchCleric(player: Player, token: number)
	while true do
		local state = pending[player]
		if not state or state.token ~= token or state.busy then
			return
		end
		local name = clericNear(player, state)
		if name ~= state.cleric then
			state.cleric = name
			PlayerStateService.Set(player, { "death", "cleric" }, name)
		end
		setStays(player, state)
		task.wait(1)
	end
end

-- walka-F: one blow taken, for the death recap.
local function blowKey(monster: any, blowId: string): string?
	local bossId = if type(monster) == "table" and monster.isBoss and monster.def then monster.def.id else nil
	for _, key in BossCast.nameKeys(bossId, blowId, nil) do
		if Locale.has(key, "en") then
			return key
		end
	end
	return nil
end

local function onDamaged(player: Player, amount: number, source: string, attacker: any?)
	if amount <= 0 or pending[player] then
		return
	end
	local hit: DeathRecap.Hit = { at = Workspace:GetServerTimeNow(), amount = amount, kind = "other" }
	if source == "monster" and type(attacker) == "table" and attacker.def then
		hit.kind = "monster"
		hit.who = if attacker.entity then attacker.entity.id else tostring(attacker)
		local ok, nameKey = pcall(function()
			return attacker:Name()
		end)
		hit.nameKey = if ok and type(nameKey) == "string" then nameKey else nil
		hit.level = if attacker.stats then attacker.stats.level else nil
		hit.rank = if attacker.isBoss then "boss" else (attacker.variant or "normal")
		local combat = combatService()
		local blow = combat and combat.CurrentBlow()
		if blow then
			hit.blowKey = blowKey(attacker, blow.id)
			hit.area = blow.area
		end
	elseif source == "pvp" and typeof(attacker) == "Instance" and attacker:IsA("Player") then
		local char: Types.CharacterData? = PlayerStateService.GetCharacter(attacker)
		hit.kind = "player"
		hit.who = tostring(attacker.UserId)
		hit.name = if char then char.name else attacker.DisplayName
		hit.level = if char then char.level else nil
	elseif source ~= "admin" and source ~= "world" and source ~= "unknown" and source ~= "intercept" then
		-- a lasting effect (poison, burn, bleed...): StatusEffectService passes its kind as the source
		hit.kind = "effect"
		hit.blowKey = if Locale.has(`effect.{source}`, "en") then `effect.{source}` else nil
	end
	local ring = rings[player]
	if not ring then
		ring = {}
		rings[player] = ring
	end
	DeathRecap.push(ring, hit, RECAP)
end

local function onDied(player: Player, source: string)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character or pending[player] then
		return
	end
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.Health > 0 then
		humanoid.Health = 0
	end
	StatusEffectService.CleanseOnDeath(player)
	CharacterService.PlayDeathFall(player) -- walka-F: the body falls (no broken joints)
	setProtected(player, false)

	tokenCounter += 1
	local token = tokenCounter
	local zone = ZoneService.GetZone(player)
	local mapId = if zone then zone.map else character.location.map
	local blocked = bloodMoonDeath(mapId)
	local delay = DeathService.RespawnDelay(player, character.level, blocked)
	local now = Workspace:GetServerTimeNow()
	local state: Pending = {
		token = token,
		mapId = mapId,
		position = if root then root.Position else nil,
		respawnAt = now + delay,
		deadline = now + delay + Config.DeathChoiceTimeout,
		busy = false,
		bloodMoon = blocked,
		place = "here",
		chosen = nil,
		stays = false,
		waiting = false,
		cleric = nil,
	}
	-- walka-F: what "here" really is, measured once (the respawn measures again and charges only the real death spot)
	local map = Maps.get(mapId)
	state.place = if map and map.biome == "dungeon" then "entrance" else (placeHere(state))
	state.cleric = clericNear(player, state)
	state.stays = Respawn.staysOpen(state.cleric ~= nil, returnsLeft(player, mapId))
	local recap = DeathRecap.build(rings[player] or {}, now, source, character.level, RECAP)
	rings[player] = nil
	pending[player] = state
	PlayerStateService.Set(player, { "death" }, {
		diedAt = now,
		respawnAt = state.respawnAt,
		deadline = state.deadline,
		cost = Config.RespawnNowCost,
		dungeon = (map or {} :: any).biome == "dungeon",
		hereCost = if state.place == "here" then Respawn.hereCost(character.level, nil) else 0,
		bloodMoon = if blocked then true else nil,
		place = state.place,
		cleric = state.cleric,
		stays = state.stays,
		recap = recap,
	})
	log:info("%s died (%s), choice in %.1f s", player.Name, source, delay)
	QuestEvents.fire(player, "death", { source = source }) -- owner 2026-12-09: the statistics book counts deaths
	task.delay(delay, onCountdown, player, token)
	task.delay(delay + Config.DeathChoiceTimeout, onDeadline, player, token)
	task.spawn(watchCleric, player, token)
end

-- RespawnChoice(choice): after the countdown (or a paid skip) the player picks "city" or "here".
local function onChoice(player: Player, choice: string): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if choice ~= "city" and choice ~= "here" then
		return false, "error.badRequest"
	end
	if state.busy then
		return false, "error.wrongPhase"
	end
	local price = 0
	if choice == "here" and state.place == "here" then
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		price = Respawn.hereCost(if character then character.level else 1, nil)
		if price > 0 and (not character or (character.gold or 0) < price) then
			return false, "death.error.gold"
		end
	end
	if Workspace:GetServerTimeNow() < state.respawnAt - 0.25 then
		-- walka-F (one step): picked during the countdown, acts when it ends; a pick ends waiting for a Cleric
		state.chosen = choice :: Respawn.Choice
		state.waiting = false
		PlayerStateService.Set(player, { "death", "chosen" }, choice)
		PlayerStateService.Set(player, { "death", "waiting" }, nil)
		return true, nil
	end
	task.spawn(respawn, player, state.token, choice :: Respawn.Choice, price)
	return true, nil
end

-- walka-F: "Wait" for the Cleric: no place acts by itself, the auto return to the city moves to waitSeconds from now.
local function onWait(player: Player): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if state.busy then
		return false, "error.wrongPhase"
	end
	if state.cleric == nil then
		return false, "death.error.noCleric"
	end
	if state.waiting then
		return true, nil -- the wait extends the deadline once, not on every press
	end
	state.waiting = true
	state.chosen = nil
	state.deadline = math.max(state.deadline, Workspace:GetServerTimeNow() + RECAP.waitSeconds)
	PlayerStateService.Set(player, { "death", "waiting" }, true)
	PlayerStateService.Set(player, { "death", "chosen" }, nil)
	PlayerStateService.Set(player, { "death", "deadline" }, state.deadline)
	return true, nil
end

-- Revives a dead player where they fell with `hpPct` % health (Cleric Resurrection). Skips the timer and the
-- choice; the resurrected player gets the same respawn protection.
function DeathService.Revive(player: Player, hpPct: number): boolean
	local state = pending[player]
	if not state or state.busy then
		return false
	end
	state.busy = true
	pending[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "death" }, nil)
	end
	ResourceService.Revive(player)
	local at = if state.position then CFrame.new(state.position + Vector3.new(0, 3, 0)) else nil
	task.spawn(function()
		local maxHp = ResourceService.Get(player)
		ResourceService.SetHp(player, maxHp * math.clamp(hpPct, 1, 100) / 100)
		CharacterService.Respawn(player, at or DeathService.SpawnCFrame(state.mapId, nil), state.mapId)
		StatusEffectService.ApplyRespawnShield(player)
		setProtected(player, true)
		DeathService.Respawned:Fire(player)
	end)
	return true
end

-- S126: brings a dead player back at once at `at` on `mapId` with full health (a ranked arena fighter who died past
-- the 1 HP filter: a reset, a fall into the void). No timer, no choice and no respawn protection (the match decides).
function DeathService.Recall(player: Player, mapId: string, at: CFrame): boolean
	local state = pending[player]
	if not state or state.busy then
		return false
	end
	state.busy = true
	pending[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "death" }, nil)
	end
	ResourceService.Revive(player)
	task.spawn(function()
		CharacterService.Respawn(player, at, mapId)
		DeathService.Respawned:Fire(player)
	end)
	return true
end

-- Kills the active character through the normal death flow (/kill me, /die). Removes the respawn protection
-- first, otherwise the damage filter would stop it. S61: math.huge, so reductions and shields cannot leave HP (they
-- subtract or multiply by at most 0.25..1, never 0 x inf); a duel still leaves its duelist 1 HP.
function DeathService.Kill(player: Player)
	StatusEffectService.BreakRespawnShield(player)
	local wasGod = ResourceService.IsGod(player)
	ResourceService.SetGod(player, false)
	ResourceService.Damage(player, math.huge, "admin")
	ResourceService.SetGod(player, wasGod)
end

local function respawnNow(player: Player): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if Workspace:GetServerTimeNow() >= state.respawnAt then
		return false, "death.error.alreadyOpen"
	end
	if state.bloodMoon then
		return false, "death.error.bloodMoon"
	end
	local account: Types.AccountData? = PlayerStateService.Get(player, { "account" })
	if not account or account.dragonShards < Config.RespawnNowCost then
		return false, "death.error.noShards" -- W28: the death screen offers "Top up" next to it
	end
	-- W28: checked and paid in one step (no yield between), the only respawn skip for a price
	local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(shards: number)
		return shards - Config.RespawnNowCost
	end)
	Analytics.shards(player, -Config.RespawnNowCost, total, "respawn")
	openChoice(player, state)
	return true, nil
end

-- S121: the VIP free instant respawn (VipService): opens the choice like RespawnNow, refusing like
-- RespawnNow (not dead, countdown already over). S129: refused for a Blood Moon death before VipService spends the day's
-- respawn.
function DeathService.SkipCountdown(player: Player): (boolean, string?)
	local state = pending[player]
	if not state then
		return false, "death.error.notDead"
	end
	if Workspace:GetServerTimeNow() >= state.respawnAt then
		return false, "death.error.alreadyOpen"
	end
	if state.bloodMoon then
		return false, "death.error.bloodMoon"
	end
	openChoice(player, state)
	return true, nil
end

function DeathService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ResourceService = registry.Get("ResourceService")
	ZoneService = registry.Get("ZoneService")
	WorldService = registry.Get("WorldService")
	MonetizationService = registry.Get("MonetizationService")
	StatusEffectService = registry.Get("StatusEffectService")
	PartyService = registry.Get("PartyService")
end

function DeathService.Start()
	ResourceService.Died:Connect(onDied)
	Net.Handle("RespawnNow", respawnNow)
	Net.Handle("RespawnChoice", onChoice)
	Net.Handle("DeathWait", onWait)
	ResourceService.Damaged:Connect(onDamaged)

	CharacterService.CharacterLeaving:Connect(function(player: Player)
		pending[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "death" }, nil)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		pending[player] = nil
		rings[player] = nil
		protectToken[player] = nil
	end)
end

return DeathService
