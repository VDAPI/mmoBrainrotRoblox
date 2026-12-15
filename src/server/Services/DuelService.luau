--!strict
-- Duels (S10). A player challenges another (context menu); the other accepts within Config.DuelInviteSeconds.
-- 2026-12-15 pvp_pojedynek (audit pvp_strefy P4, owner "akceptuję wszystkie zmiany"): the duel happens in place. The
-- challenge puts a ring (Config.DuelRing.radius) with a banner on the ground between the two players (World/DuelRing),
-- no teleport, no queue: any number of duels run on a server at once as long as their rings keep apart. The place
-- must be a yellow or red zone outside the city, the dungeons, the world boss's circle and Ristalle's sand
-- (Logic/DuelSpot.placeReason / ringReason); the city refuses with a short reason (Ristalle's sand stays the ranked
-- arena's, the owner's answer to the audit's question 3). A 3-2-1 countdown runs, then only the two can hit each other
-- (PvpService fight rule); nobody else can hit them, help them (PartyService ally override) or stand in the ring
-- (pushed out). A blow that would kill leaves 1 HP and ends the duel; stepping out of the ring forfeits; after
-- Config.DuelTimeLimit seconds it is a draw. Both are fully restored afterwards; the result reaches only the players
-- within Config.DuelRing.hear studs of the ring and the friends and guild mates of both (no longer the whole server),
-- and is counted in the characters' PvP statistics. The invitation shows the challenger's level, class and duel
-- record; the account setting `duels` ("all" | "friends" | "none") says who may challenge.
-- S126: a player in a ranked match or with a match offer cannot duel (ArenaService, taken lazily: it depends on this
-- service). Review 2026-11-10: while a duel runs (the countdown too) both duelists' character models carry the same
-- DuelId attribute, so every client knows the pair the duel rule lets fight whatever party or guild
-- (Logic/PvpRules.hostile: duelists are enemies to each other and to nobody else).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Config = require(Shared.Config)
local DuelRing = require(script.Parent.Parent.World.DuelRing)
local DuelSpot = require(Shared.Logic.DuelSpot)
local Ignores = require(script.Parent.Parent.Social.Ignores) -- S133
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Social = require(Shared.Logic.Social)
local Types = require(Shared.Types)
local UseGuards = require(script.Parent.Parent.UseGuards)

local log = Log.new("DuelService")

local DuelService = {
	Name = "DuelService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ResourceService",
		"PvpService",
		"ZoneService",
		"WorldService",
		"PartyService",
	},
}

type Duel = {
	id: string,
	a: Player,
	b: Player,
	phase: "countdown" | "fight" | "done",
	startedAt: number,
	map: string,
	circle: DuelSpot.Circle,
	groundY: number, -- the world Y of the ground under the ring's centre
	ring: Model?,
}

local PlayerStateService: any
local CharacterService: any
local ResourceService: any
local PvpService: any
local ZoneService: any
local WorldService: any
local PartyService: any
local Registry: any
local ArenaService: any

local HIP = 3 -- a character's root over its feet
local PUSH_TOAST_GAP = 5 -- seconds between two "the ring is closed" toasts to one bystander

-- S126 (S60 pattern): ArenaService depends on this service; never called during Init.
local function arenaService(): any
	if ArenaService == nil and Registry then
		local ok, service = pcall(Registry.Get, "ArenaService")
		ArenaService = if ok then service else false
	end
	return ArenaService or nil
end

local invites: { [Player]: { from: Player, expiresAt: number } } = {}
local duels: { [string]: Duel } = {}
local byPlayer: { [Player]: Duel } = {}
local pushToast: { [Player]: number } = {}
local nextId = 0

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function nameOf(player: Player): string
	local char = character(player)
	return if char then char.name else player.DisplayName
end

local function running(player: Player): Duel?
	local duel = byPlayer[player]
	return if duel and duel.phase ~= "done" then duel else nil
end

local function inDuel(player: Player): boolean
	return running(player) ~= nil
end

function DuelService.InDuel(player: Player): boolean
	return inDuel(player)
end

local function opponent(duel: Duel, player: Player): Player?
	return if duel.a == player then duel.b elseif duel.b == player then duel.a else nil
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

-- Review 2026-11-10: the duel's id on the duelist's character model (nil clears it), read by the clients.
local function mark(player: Player, id: string?)
	local model = player.Character
	if model then
		model:SetAttribute("DuelId", id)
	end
end

local function both(duel: Duel, key: string, args: { [string]: any }?)
	for _, player in { duel.a, duel.b } do
		if player.Parent then
			Net.Fire(player, "BossAnnounce", key, args)
		end
	end
end

local function restore(player: Player)
	if player.Parent and PlayerStateService.HasState(player) then
		if ResourceService.IsDead(player) then
			ResourceService.Revive(player)
		end
		ResourceService.Restore(player)
	end
end

-- Whether `other` is on `fighter`'s friends list (friendship is written on both accounts).
local function friendOf(fighter: Player, other: Player): boolean
	if not PlayerStateService.HasState(fighter) then
		return false
	end
	return Social.isFriend(PlayerStateService.Get(fighter, { "account", "social" }), other.UserId)
end

local function guildOf(fighter: Player, other: Player): boolean
	local a, b = character(fighter), character(other)
	return a ~= nil and b ~= nil and a.guildId ~= nil and a.guildId == b.guildId
end

-- The result to the players near the ring and the friends and guild mates of both (Logic/DuelSpot.hears).
local function announce(duel: Duel, winner: Player, loser: Player)
	local args = { winner = nameOf(winner), loser = nameOf(loser) }
	for _, player in Players:GetPlayers() do
		if player ~= duel.a and player ~= duel.b and PlayerStateService.HasState(player) then
			local char = character(player)
			local root = rootOf(player)
			local distance: number? = nil
			if char and root and char.location.map == duel.map then
				distance = Vector2.new(root.Position.X - duel.circle.x, root.Position.Z - duel.circle.z).Magnitude
			end
			local friend = friendOf(duel.a, player) or friendOf(duel.b, player)
			local guild = guildOf(duel.a, player) or guildOf(duel.b, player)
			if DuelSpot.hears(distance, friend, guild) then
				Net.Fire(player, "Announce", "duel.result", args)
			end
		end
	end
end

local function finish(duel: Duel, winner: Player?, reason: string)
	if duel.phase == "done" then
		return
	end
	duel.phase = "done"
	-- the duel rule stops deciding at once (phase "done"), so the clients drop the pair now, not after the restore
	mark(duel.a, nil)
	mark(duel.b, nil)
	local loser = if winner then opponent(duel, winner) else nil
	for _, fighter in { duel.a, duel.b } do
		if fighter.Parent then
			local opponent = if fighter == duel.a then duel.b else duel.a
			QuestEvents.fire(fighter, "duel", { won = fighter == winner, with = opponent.UserId }) -- 2026-12-15: recently met
		end
	end
	if winner and loser then
		PvpService.CountDuel(winner, loser)
		announce(duel, winner, loser)
		both(duel, "duel.won", { name = nameOf(winner) })
	else
		both(duel, "duel.draw", nil)
	end
	log:info("duel %s: %s vs %s ended (%s)", duel.id, duel.a.Name, duel.b.Name, reason)
	local ringModel = duel.ring
	duel.ring = nil
	if ringModel then
		DuelRing.fade(ringModel, 1.4)
	end
	task.delay(1.5, function()
		restore(duel.a)
		restore(duel.b)
		duels[duel.id] = nil
		for _, fighter in { duel.a, duel.b } do
			if byPlayer[fighter] == duel then
				byPlayer[fighter] = nil
			end
		end
	end)
end

-- The place of a duel between `a` and `b` where they stand now: (reason?, circle?, mapId?, ground Y?).
local function place(a: Player, b: Player): (string?, DuelSpot.Circle?, string?, number?)
	local ca, cb = character(a), character(b)
	local ra, rb = rootOf(a), rootOf(b)
	if not ca or not cb or not ra or not rb then
		return "duel.error.state", nil, nil, nil
	end
	local mapId = ca.location.map
	local map = Maps.get(mapId)
	local za, zb = ZoneService.GetZone(a), ZoneService.GetZone(b)
	local pa, pb = ra.Position, rb.Position
	local reason = DuelSpot.placeReason({
		sameMap = mapId == cb.location.map and map ~= nil,
		biome = if map then map.biome else nil,
		zones = { ZoneService.GetPvpZone(a), ZoneService.GetPvpZone(b) },
		zoneNames = { if za then za.nameKey else "", if zb then zb.nameKey else "" },
		distance = Vector2.new(pa.X - pb.X, pa.Z - pb.Z).Magnitude,
	})
	if reason or not map then
		return reason or "duel.error.state", nil, nil, nil
	end
	local circle = DuelSpot.circle(pa.X, pa.Z, pb.X, pb.Z)
	local rings: { DuelSpot.Circle } = {}
	for _, other in duels do
		if other.phase ~= "done" and other.map == mapId then
			table.insert(rings, other.circle)
		end
	end
	reason = DuelSpot.ringReason(circle, rings, DuelSpot.worldBossCircles(mapId, map.offset.x, map.offset.z))
	if reason then
		return reason, nil, nil, nil
	end
	-- the ground under the centre, the ray from a little over the lower fighter's feet (a cave's ceiling stays above)
	local feet = math.min(pa.Y, pb.Y) - HIP
	local ground =
		WorldService.FloorAt(mapId, circle.x - map.offset.x, circle.z - map.offset.z, feet - map.offset.y + 6)
	return nil, circle, mapId, ground.Y
end

local function buildRing(duel: Duel)
	local map = Maps.get(duel.map)
	local ra, rb = rootOf(duel.a), rootOf(duel.b)
	if not map then
		return
	end
	local c = duel.circle
	local fromY = duel.groundY - map.offset.y + 6
	local function floorAt(dx: number, dz: number): Vector3
		return WorldService.FloorAt(duel.map, c.x - map.offset.x + dx, c.z - map.offset.z + dz, fromY)
	end
	local ax, az = if ra then ra.Position.X else c.x - 1, if ra then ra.Position.Z else c.z
	local bx, bz = if rb then rb.Position.X else c.x + 1, if rb then rb.Position.Z else c.z
	local px, pz = DuelSpot.bannerSpot(c, ax, az, bx, bz)
	-- the banner a stud outside the edge, so the dashes run in front of it
	local ox, oz = (px - c.x) / c.r, (pz - c.z) / c.r
	local bannerAt = floorAt(px - c.x + ox, pz - c.z + oz)
	duel.ring = DuelRing.build(`Duel_{duel.id}`, Vector3.new(c.x, duel.groundY, c.z), c.r, floorAt, bannerAt)
end

local function start(a: Player, b: Player, circle: DuelSpot.Circle, mapId: string, groundY: number)
	nextId += 1
	local duel: Duel = {
		id = `duel{nextId}`,
		a = a,
		b = b,
		phase = "countdown",
		startedAt = os.clock(),
		map = mapId,
		circle = circle,
		groundY = groundY,
	}
	duels[duel.id] = duel
	byPlayer[a] = duel
	byPlayer[b] = duel
	-- from the countdown on, as the duel rule: nobody else may hit them (the id is unique per duel)
	mark(a, duel.id)
	mark(b, duel.id)
	restore(a)
	restore(b)
	local ok, err = pcall(function()
		buildRing(duel)
	end)
	if not ok then
		log:warn("duel ring failed: %s", tostring(err))
	end
	task.spawn(function()
		task.wait(0.6) -- the ring rises
		for n = Config.DuelCountdown, 1, -1 do
			if duel.phase == "done" then
				return
			end
			both(duel, "duel.count", { n = n })
			task.wait(1)
		end
		if duel.phase == "countdown" then
			duel.phase = "fight"
			duel.startedAt = os.clock()
			both(duel, "duel.fight", nil)
			local ringModel = duel.ring
			if ringModel then
				DuelRing.flare(ringModel)
			end
		end
	end)
end

-- A duel heals, so it must not rescue anyone from a fight (S14 security pass).
local function blockedReason(player: Player): string?
	local char = character(player)
	if not char or ResourceService.IsDead(player) then
		return "duel.error.state"
	end
	if ResourceService.InCombat(player) then
		return "duel.error.combat"
	end
	-- S126: not during a ranked match or while a match offer waits
	local arena = arenaService()
	if arena and (arena.InMatch(player) or arena.HasOffer(player)) then
		return "arena.error.inMatch"
	end
	return nil
end

-- What the invitation shows of the challenger: level, class and duel record (character.pvp).
local function inviteInfo(player: Player): { [string]: any }
	local char = character(player)
	if not char then
		return {}
	end
	local pvp = char.pvp
	return {
		level = char.level,
		class = char.class,
		won = if pvp then pvp.duelsWon or 0 else 0,
		lost = if pvp then pvp.duelsLost or 0 else 0,
	}
end

local function challenge(player: Player, userId: number): (boolean, string?)
	if not ServerMode.isWorld() then
		return false, "arena.net.error.notHere" -- S127: no duels on arena/tournament servers
	end
	local target = Players:GetPlayerByUserId(userId)
	if not target or target == player or PlayerStateService.GetPhase(target) ~= "playing" then
		return false, "party.error.notFound"
	end
	local ignored = Ignores.check(player, target) -- S133
	if ignored then
		return false, ignored
	end
	if inDuel(player) or inDuel(target) then
		return false, "duel.error.busy"
	end
	local setting = PlayerStateService.Get(target, { "account", "settings", "duels" })
	local refused = DuelSpot.settingReason(setting, friendOf(target, player), guildOf(target, player))
	if refused then
		return false, refused
	end
	local blocked = blockedReason(player) or place(player, target)
	if blocked then
		return false, blocked
	end
	local pending = invites[target]
	if pending and pending.expiresAt > os.clock() then
		return false, "party.error.pending"
	end
	invites[target] = { from = player, expiresAt = os.clock() + Config.DuelInviteSeconds }
	Net.Fire(target, "DuelInvited", nameOf(player), Config.DuelInviteSeconds, inviteInfo(player))
	return true, nil
end

local function respond(player: Player, accept: boolean): (boolean, string?)
	local pending = invites[player]
	invites[player] = nil
	if not pending or pending.expiresAt < os.clock() or pending.from.Parent == nil then
		return false, "party.error.expired"
	end
	local challenger = pending.from
	if not accept then
		Net.Fire(challenger, "Toast", "duel.declined", { name = nameOf(player) }, "info")
		return true, nil
	end
	if inDuel(player) or inDuel(challenger) then
		return false, "duel.error.busy"
	end
	local blocked = blockedReason(player) or blockedReason(challenger)
	if blocked then
		return false, blocked
	end
	-- where they stand now (they may have walked during the invitation)
	local reason, circle, mapId, groundY = place(challenger, player)
	if reason or not circle or not mapId or not groundY then
		local key = reason or "duel.error.state"
		Net.Fire(challenger, "Toast", key, nil, "warning")
		return false, key
	end
	start(challenger, player, circle, mapId, groundY)
	return true, nil
end

-- A bystander in a ring is put just outside its edge, facing away from it.
local function pushOut(duel: Duel, player: Player, root: BasePart)
	local map = Maps.get(duel.map)
	local model = player.Character
	if not map or not model then
		return
	end
	local x, z = DuelSpot.pushOut(duel.circle, root.Position.X, root.Position.Z)
	local floor = WorldService.FloorAt(duel.map, x - map.offset.x, z - map.offset.z, root.Position.Y - map.offset.y + 4)
	local at = floor + Vector3.new(0, HIP + 0.5, 0)
	local away = Vector3.new(x - duel.circle.x, 0, z - duel.circle.z)
	model:PivotTo(CFrame.lookAt(at, at + (if away.Magnitude > 0.01 then away.Unit else Vector3.xAxis)))
	local last = pushToast[player]
	if not last or os.clock() - last > PUSH_TOAST_GAP then
		pushToast[player] = os.clock()
		Net.Fire(player, "Toast", "duel.ringClosed", nil, "info")
	end
end

-- Whether a duelist is out of the ring: no character root, another map, or past the edge (Logic/DuelSpot.left).
local function outOfRing(duel: Duel, player: Player): boolean
	local root = rootOf(player)
	local char = character(player)
	if not root or not char or char.location.map ~= duel.map then
		return true
	end
	local p = root.Position
	return DuelSpot.left(duel.circle, p.X, p.Z, p.Y - HIP - duel.groundY)
end

-- Keeps one duel alive: forfeits, timeout and the ring kept clear of bystanders.
local function watchOne(duel: Duel)
	for _, player in { duel.a, duel.b } do
		if player.Parent == nil or not character(player) then
			finish(duel, opponent(duel, player), "left")
			return
		end
	end
	if duel.phase == "fight" then
		for _, player in { duel.a, duel.b } do
			if outOfRing(duel, player) then
				finish(duel, opponent(duel, player), "forfeit")
				return
			end
		end
		if os.clock() - duel.startedAt > Config.DuelTimeLimit then
			finish(duel, nil, "timeout")
			return
		end
	end
	for _, player in Players:GetPlayers() do
		if not inDuel(player) then
			local root = rootOf(player)
			local char = character(player)
			if
				root
				and char
				and char.location.map == duel.map
				and math.abs(root.Position.Y - HIP - duel.groundY) <= Config.DuelRing.rise
				and DuelSpot.inside(duel.circle, root.Position.X, root.Position.Z)
			then
				pushOut(duel, player, root)
			end
		end
	end
end

local function watch()
	for _, duel in duels do
		if duel.phase ~= "done" then
			local ok, err = pcall(function()
				watchOne(duel)
			end)
			if not ok then
				log:error("duel %s watch failed: %s", duel.id, tostring(err))
			end
		end
	end
end

function DuelService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ResourceService = registry.Get("ResourceService")
	PvpService = registry.Get("PvpService")
	ZoneService = registry.Get("ZoneService")
	WorldService = registry.Get("WorldService")
	PartyService = registry.Get("PartyService")

	-- Duelists may only hit each other (and only once the fight started); nobody else may hit them, and they hit
	-- nobody else.
	PvpService.SetDuelRule(function(attacker: Player, target: Player): string?
		local mine, theirs = running(attacker), running(target)
		if mine == nil and theirs == nil then
			return nil
		end
		if mine ~= nil and mine == theirs then
			return if mine.phase == "fight" then "allow" else "deny"
		end
		return "deny"
	end)

	-- A blow that would kill a duelist leaves 1 HP and ends the duel. Runs last (FilterPriority.duel): the knockout must
	-- see the amount after reductions and shields, or a blow a shield would soak ends the duel.
	ResourceService.SetDamageFilter(function(player: Player, amount: number, _source: string, _attacker: any?): number
		local duel = running(player)
		if not duel or duel.phase ~= "fight" then
			return amount
		end
		local hp = ResourceService.Get(player)
		if amount >= hp then
			finish(duel, opponent(duel, player), "knockout")
			return math.max(0, hp - 1)
		end
		return amount
	end, ResourceService.FilterPriority.duel)
end

function DuelService.Start()
	UseGuards.register("duel", DuelService.InDuel, "DuelService") -- S122 Logic/UseBlocks
	-- nobody outside helps a duelist and a duelist helps nobody (heals, shields, auras go by PartyService.Allies)
	PartyService.SetAllyOverride(function(player: Player): { Player }?
		return if inDuel(player) then { player } else nil
	end)
	Net.Handle("DuelChallenge", challenge)
	Net.Handle("DuelRespond", respond)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		invites[player] = nil
	end)
	-- review 2026-11-10: a model built anew during the duel (a new look) carries its id again
	CharacterService.ModelSpawned:Connect(function(player: Player)
		local duel = running(player)
		if duel then
			mark(player, duel.id)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		invites[player] = nil
		pushToast[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(0.5)
			watch()
		end
	end)
end

return DuelService
