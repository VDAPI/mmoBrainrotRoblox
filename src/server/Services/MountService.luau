--!strict
-- Mounts (S96, docs/DESIGN-15.md §2): mounting with a short channel, riding and dismounting, server-side.
--   * SetMounted(true): Logic/Mounts.canMount (level, owned mount, alive, out of combat, allowed place, not busy),
--     then a Mounts.mountTime(lvl) channel standing still (state branch `mountCast`); moving more than
--     Config.Mount.moveLimit studs, taking damage or using a skill interrupts it. SetMounted(false) dismounts.
--   * riding: the mount model (Util/MountLook) is welded under the rider's HumanoidRootPart, HipHeight is raised to
--     the saddle, the character model gets the attribute Mount = id (clients pose the rider), character.mounts.riding
--     = true and the walk speed follows the mount rule (StatService.SetMountProvider -> Logic/Mounts.walkSpeed).
--   * dismounting: a skill that is cast (SkillService), a forbidden place (zone change, teleport to a cave or
--     dungeon), death, respawn, gathering / fishing / quest interactions, the client in water, logout and switching
--     characters. Riding never survives entering the world.
-- Other services call Interrupt / Dismount / IsRiding; quests give mounts through Grant; admins use Ride / SetLevel /
-- Take (/mount).
-- start-R02 (audit "pierwsza godzina" P5): Lend gives the borrowed horse of the level 10 gift (TutorialService):
-- character.mounts.loan = { id, left }, ridden below the mount level through Logic/Mounts.loanView; `left` counts down
-- by LOAN_TICK while the character is in the world, and at 0 the loan goes back (a dismount if it is ridden) with a
-- toast that says how many levels to a mount of one's own.
-- S97: upgrades at the stablemaster (MountUpgrade: Logic/Mounts.canUpgrade, gold and parts taken in one step), the
-- active mount (MountSetActive), the boss roll of every winner (RollBossDrop, DungeonService), the account's mount
-- skin on the ridden model (RefreshLook after CosmeticService equips one) and the premium mounts (a product handler
-- per Data/Products.mounts entry; sold only while enabled).
-- Owner 2026-12-15 (tiers): the ridden mount gathers Condition from the distance ridden (a RIDE_TICK sample of the root,
-- jumps faster than the walk speed allows count nothing; flushed every RIDE_FLUSH points and on dismounting), MountFeed
-- feeds oats for gold (Logic/Mounts.canFeed / feed), the shoeing needs the Condition, the boss mount is sure after
-- MountState.pity kills (Logic/Mounts.pityKills) and the refund of the tier migration is paid on entering the world.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Bosses = require(Shared.Data.Bosses)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local Log = require(Shared.Util.Log)
local MountData = require(Shared.Data.Mounts)
local MountLook = require(Shared.Util.MountLook)
local Mounts = require(Shared.Logic.Mounts)
local Net = require(Shared.Net)
local Products = require(Shared.Data.Products)
local Rng = require(Shared.Logic.Rng)
local Time = require(Shared.Logic.Time)
local Types = require(Shared.Types)
local UseGuards = require(script.Parent.Parent.UseGuards)

local log = Log.new("MountService")

local MountService = {
	Name = "MountService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"StatService",
		"ResourceService",
		"ZoneService",
		-- S97: none of these depends on this service, directly or further on (CosmeticService takes it lazily)
		"DataService",
		"InventoryService",
		"NpcService",
		"CosmeticService",
		"MonetizationService",
		"AnnounceService",
	},
}

local PlayerStateService: any
local CharacterService: any
local StatService: any
local ResourceService: any
local ZoneService: any
local DataService: any
local InventoryService: any
local NpcService: any
local CosmeticService: any
local MonetizationService: any
local AnnounceService: any

type Casting = { token: number, start: Vector3 }
type Riding = { model: Model, hipHeight: number, id: string, humanoid: Humanoid }

local casting: { [Player]: Casting } = {}
local riding: { [Player]: Riding } = {}
local counter = 0
local busyRequest: { [Player]: boolean } = {} -- S97: one upgrade / choice at a time
-- 2026-12-15: the riding distance not yet turned into Condition (studs) and the last sampled root position
type Track = { pos: Vector3, studs: number }
local tracks: { [Player]: Track } = {}
local RIDE_TICK = 1
local RIDE_FLUSH = 5 -- Condition points gathered before they are written to the state
local RIDE_SLACK = 1.5 -- a sample may cover WalkSpeed x tick x this (more = a teleport, not riding)

local CHECK_EVERY = 0.1
local LOAN_TICK = 10 -- start-R02: seconds between two count-downs of the borrowed horses
-- State branches of channels that keep the character busy (no mounting meanwhile).
local BUSY_BRANCHES: { { string } } = {
	{ "travel" },
	{ "gather" },
	{ "fishing" },
	{ "questUse" },
	{ "skills", "channel" },
}

local function stateOf(player: Player): Types.MountState?
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	return if character then character.mounts else nil
end

local function setRidingFlag(player: Player, on: boolean)
	if not PlayerStateService.HasState(player) or not PlayerStateService.GetCharacter(player) then
		return
	end
	local state = stateOf(player)
	if state and state.riding ~= on then
		PlayerStateService.Set(player, { "character", "mounts", "riding" }, on)
	end
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function busy(player: Player): boolean
	for _, path in BUSY_BRANCHES do
		if PlayerStateService.Get(player, path) ~= nil then
			return true
		end
	end
	return false
end

-- Map and zone name the character is in now (ZoneService; without a zone the saved map).
local function placeOf(player: Player, character: Types.CharacterData): (string, string?)
	local zone = ZoneService.GetZone(player)
	if zone then
		return zone.map, zone.nameKey
	end
	return character.location.map, nil
end

local function check(player: Player): Mounts.Reason?
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return "none"
	end
	local mapId, zoneKey = placeOf(player, character)
	local mounts, level = Mounts.loanView(character.mounts, character.level)
	return Mounts.canMount({
		level = level,
		mounts = mounts,
		dead = ResourceService.IsDead(player),
		inCombat = ResourceService.InCombat(player),
		mapId = mapId,
		zoneKey = zoneKey,
		busy = busy(player),
	})
end

local function clearCast(player: Player)
	casting[player] = nil
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "mountCast" }, nil)
	end
end

-- Stops mounting (no message; callers that want one send it).
function MountService.Interrupt(player: Player)
	if casting[player] then
		counter += 1
		clearCast(player)
	end
end

local function interruptLoud(player: Player)
	if casting[player] then
		MountService.Interrupt(player)
		Net.Fire(player, "Toast", "mount.interrupted", nil, "warning")
	end
end

function MountService.IsRiding(player: Player): boolean
	return riding[player] ~= nil
end

-- Level and id of the mount ridden now (StatService walk speed), nil on foot.
local function ridingLevel(player: Player): (number?, string?)
	local ride = riding[player]
	if not ride then
		return nil, nil
	end
	local state = stateOf(player)
	local entry = state and state.owned[ride.id]
	return if entry then math.clamp(entry.lvl, 1, Config.Mount.maxLevel) else 1, ride.id
end

local function today(): number
	return Time.dayNumber(Clock.now())
end

-- Turns the whole RIDE points of the tracked distance into Condition of `mountId` (all whole points when `all`, else
-- only from RIDE_FLUSH on). A toast when the next level's Condition is full.
local function flushRide(player: Player, mountId: string, all: boolean)
	local track = tracks[player]
	local per = MountData.CONDITION.ridePerStuds
	if not track or track.studs < per * (if all then 1 else RIDE_FLUSH) then
		return
	end
	local points = math.floor(track.studs / per)
	track.studs -= points * per
	local state = stateOf(player)
	if not state or not state.owned[mountId] then
		return
	end
	local copy = Mounts.copy(state)
	if Mounts.ride(copy, mountId, points, today()) <= 0 then
		return
	end
	PlayerStateService.Set(player, { "character", "mounts" }, copy)
	local entry = copy.owned[mountId]
	local need = Mounts.condNeed(entry.lvl)
	local def = MountData.get(mountId)
	if need and Mounts.condOf(entry) >= need and def then
		Net.Fire(player, "Toast", "mount.condReady", { mount = `@{def.nameKey}` }, "success")
	end
end

-- One sample of every rider: the flat distance since the last one, if a horse could have covered it.
local function sampleRiders()
	for player, ride in riding do
		local root = rootOf(player)
		local track = tracks[player]
		if not root then
			continue
		end
		local pos = root.Position
		if track then
			local moved = ((pos - track.pos) * Vector3.new(1, 0, 1)).Magnitude
			if moved <= ride.humanoid.WalkSpeed * RIDE_TICK * RIDE_SLACK + 1 then
				track.studs += moved
			end
			track.pos = pos
		else
			tracks[player] = { pos = pos, studs = 0 }
		end
		flushRide(player, ride.id, false)
	end
end

-- Removes the mount model and restores the rider (quiet unless reason == "place").
function MountService.Dismount(player: Player, reason: string?)
	local ride = riding[player]
	if not ride then
		return
	end
	if PlayerStateService.HasState(player) and PlayerStateService.GetCharacter(player) then
		flushRide(player, ride.id, true)
	end
	tracks[player] = nil
	riding[player] = nil
	if ride.model.Parent then
		ride.model:Destroy()
	end
	if ride.humanoid.Parent then
		ride.humanoid.HipHeight = ride.hipHeight
	end
	local model = player.Character
	if model then
		model:SetAttribute("Mount", nil)
	end
	setRidingFlag(player, false)
	StatService.RefreshWalkSpeed(player)
	if reason == "place" then
		Net.Fire(player, "Toast", "mount.dismount.place", nil, "warning")
	end
end

-- Mounts at once (after the channel; `force`: an admin, without level and combat checks; the place still counts).
function MountService.Ride(player: Player, force: boolean?): (boolean, string?)
	if riding[player] then
		return true, nil
	end
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local id = Mounts.activeOf(if character then (Mounts.loanView(character.mounts, character.level)) else nil)
	if not character or not id then
		return false, "mount.error.none"
	end
	local mapId, zoneKey = placeOf(player, character)
	if not Mounts.allowedAt(mapId, zoneKey) then
		return false, "mount.error.place"
	end
	if not force then
		local reason = check(player)
		if reason and reason ~= "riding" then
			return false, `mount.error.{reason}`
		end
	elseif ResourceService.IsDead(player) then
		return false, "mount.error.dead"
	end
	local model = player.Character
	local root = rootOf(player)
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if not model or not root or not humanoid then
		return false, "error.wrongPhase"
	end
	-- R6 measures HipHeight from the bottom of the legs (2 studs below the root's bottom).
	local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else 0
	local account: Types.AccountData? = DataService.GetData(player)
	-- owner 2026-12-13: the look worn on this mount (account.cosmetics.mountSkins), only when owned and made for it
	local worn = if account and type(account.cosmetics.mountSkins) == "table"
		then account.cosmetics.mountSkins[id]
		else nil
	local skin = if account and Mounts.skinFits(worn, id, account.cosmetics.owned) then worn else nil
	local mount, seat = MountLook.build(id, root.Size.Y / 2 + legs, { skin = skin })
	if not mount or not seat then
		return false, "mount.error.none"
	end
	MountService.Interrupt(player)
	local primary = mount.PrimaryPart :: BasePart
	local offset = CFrame.new(seat.offset[1], seat.offset[2], seat.offset[3])
	mount:PivotTo(root.CFrame * offset)
	if mount:GetAttribute("MountRig") == "static" then
		-- A static real model may be loose parts: hold them on its primary part.
		for _, part in mount:GetDescendants() do
			if part:IsA("BasePart") and part ~= primary then
				local hold = Instance.new("WeldConstraint")
				hold.Part0 = primary
				hold.Part1 = part
				hold.Parent = part
			end
		end
	end
	local weld = Instance.new("Weld")
	weld.Name = "MountWeld"
	weld.Part0 = root
	weld.Part1 = primary
	weld.C0 = root.CFrame:ToObjectSpace(primary.CFrame)
	weld.Parent = mount
	mount.Parent = model
	riding[player] = { model = mount, hipHeight = humanoid.HipHeight, id = id, humanoid = humanoid }
	tracks[player] = { pos = root.Position, studs = 0 }
	humanoid.HipHeight = seat.hipHeight
	model:SetAttribute("Mount", id)
	setRidingFlag(player, true)
	StatService.SetSprint(player, false)
	StatService.RefreshWalkSpeed(player)
	return true, nil
end

-- SetMounted remote: true starts mounting (a channel), false dismounts or stops mounting.
function MountService.Request(player: Player, on: boolean): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	if not on then
		MountService.Interrupt(player)
		MountService.Dismount(player, "manual")
		return true, nil
	end
	if riding[player] or casting[player] then
		return true, nil
	end
	local reason = check(player)
	if reason == "riding" then
		return true, nil
	elseif reason then
		return false, `mount.error.{reason}`
	end
	local root = rootOf(player)
	if not root then
		return false, "error.wrongPhase"
	end
	local _, lvl = Mounts.activeOf((Mounts.loanView(character.mounts, character.level)))
	local duration = Mounts.mountTime(lvl)
	counter += 1
	local token = counter
	casting[player] = { token = token, start = root.Position }
	PlayerStateService.Set(player, { "mountCast" }, {
		endsAt = Workspace:GetServerTimeNow() + duration,
		duration = duration,
		label = "mount.casting",
	})
	StatService.SetSprint(player, false)
	task.spawn(function()
		local finishAt = os.clock() + duration
		while os.clock() < finishAt do
			task.wait(CHECK_EVERY)
			local current = casting[player]
			if not current or current.token ~= token then
				return
			end
			local now = rootOf(player)
			if
				not now
				or ResourceService.IsDead(player)
				or ((now.Position - current.start) * Vector3.new(1, 0, 1)).Magnitude > Config.Mount.moveLimit
			then
				interruptLoud(player)
				return
			end
		end
		local current = casting[player]
		if not current or current.token ~= token then
			return
		end
		clearCast(player)
		-- Combat and the place may have changed during the channel (a basic attack meanwhile is combat).
		local ok, err = MountService.Ride(player, false)
		if not ok and err then
			Net.Fire(player, "Toast", err, { level = Config.Mount.minLevel }, "warning")
		end
	end)
	return true, nil
end

-- Gives a mount to the active character (quest reward, admin). False when unknown or already owned.
function MountService.Grant(player: Player, id: string, source: string): boolean
	local state = stateOf(player)
	if not state then
		return false
	end
	local copy = Mounts.copy(state)
	copy.riding = state.riding == true
	if not Mounts.grant(copy, id) then
		return false
	end
	PlayerStateService.Set(player, { "character", "mounts" }, copy)
	local def = MountData.get(id)
	if def then
		Net.Fire(player, "Toast", "mount.got", { name = `@{def.nameKey}` }, "success")
	end
	Analytics.custom(player, "MountGot_" .. source, 1)
	DataService.Save(player)
	log:info("%s got mount %s (%s)", player.Name, id, source)
	return true
end

-- Admin: sets the level of an owned mount (1..maxLevel). False when not owned.
function MountService.SetLevel(player: Player, id: string, lvl: number): boolean
	local state = stateOf(player)
	if not state or not state.owned[id] then
		return false
	end
	local level = math.clamp(math.floor(lvl), 1, Config.Mount.maxLevel)
	PlayerStateService.Set(player, { "character", "mounts", "owned", id }, { lvl = level, cond = 0 })
	StatService.RefreshWalkSpeed(player)
	return true
end

-- Admin: takes an owned mount away (dismounts when it is ridden; another owned mount becomes active).
function MountService.Take(player: Player, id: string): boolean
	local state = stateOf(player)
	if not state or not state.owned[id] then
		return false
	end
	local ride = riding[player]
	if ride and ride.id == id then
		MountService.Dismount(player, "admin")
	end
	MountService.Interrupt(player)
	local copy = Mounts.copy(state)
	copy.owned[id] = nil
	copy.riding = riding[player] ~= nil
	copy.active = if state.active ~= id then state.active else nil
	copy.active = Mounts.activeOf(copy)
	PlayerStateService.Set(player, { "character", "mounts" }, copy)
	return true
end

-- start-R02: lends mount `id` to the active character for `seconds` of play (the level 10 gift). False without a
-- character, for an unknown mount or while a loan still runs.
function MountService.Lend(player: Player, id: string, seconds: number): boolean
	local state = stateOf(player)
	local def = MountData.get(id)
	if not state or not def or seconds <= 0 or Mounts.hasLoan(state) then
		return false
	end
	PlayerStateService.Set(player, { "character", "mounts", "loan" }, { id = id, left = math.floor(seconds) })
	log:info("%s borrows mount %s for %d s", player.Name, id, seconds)
	return true
end

-- Counts the running loans down by `dt` seconds; a loan at 0 goes back (dismount when ridden on it) with a toast.
local function tickLoans(dt: number)
	for _, player in Players:GetPlayers() do
		local character: Types.CharacterData? = if PlayerStateService.HasState(player)
			then PlayerStateService.GetCharacter(player)
			else nil
		local state = if character then character.mounts else nil
		local loan = if state then state.loan else nil
		if character and state and type(loan) == "table" then
			local left = (tonumber(loan.left) or 0) - dt
			if left > 0 then
				PlayerStateService.Set(player, { "character", "mounts", "loan", "left" }, math.floor(left))
			else
				local ride = riding[player]
				if ride and ride.id == loan.id and not state.owned[loan.id] then
					MountService.Interrupt(player)
					MountService.Dismount(player, "loan")
				end
				PlayerStateService.Set(player, { "character", "mounts", "loan" }, nil)
				local levels = math.max(0, Config.Mount.minLevel - character.level)
				Net.Fire(
					player,
					"Toast",
					if levels > 0 then "mount.loan.ended" else "mount.loan.endedNow",
					{ n = levels },
					"info"
				)
			end
		end
	end
end

-- S97 ---------------------------------------------------------------------------------------------------------------

-- MountUpgrade: raises an owned mount by one level at the stablemaster. The check (Logic/Mounts.canUpgrade) and the
-- payment (gold, parts) happen in one step without yielding.
local function upgrade(player: Player, mountId: string): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	if not NpcService.NearService(player, "mounts") then
		return false, "mount.error.notNear"
	end
	local entry = character.mounts and character.mounts.owned[mountId]
	local nextStep = if entry then Mounts.upgradeCost(mountId, entry.lvl + 1) else nil
	local inv: { [string]: number } = {}
	if nextStep then
		for _, m in nextStep.materials do
			inv[m.id] = InventoryService.Count(player, m.id)
		end
	end
	local ok, err, step = Mounts.canUpgrade(character, mountId, inv)
	if not ok or not step or not entry then
		return false, err
	end
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold - step.gold
	end)
	Analytics.gold(player, -step.gold, balance, "mount")
	for _, m in step.materials do
		InventoryService.Remove(player, m.id, m.n)
	end
	local lvl = math.clamp(entry.lvl + 1, 1, Config.Mount.maxLevel)
	-- SetLevel spends the Condition and refreshes the walk speed (StatService asks Logic/Mounts.walkSpeed through the
	-- mount provider).
	MountService.SetLevel(player, mountId, lvl)
	local def = MountData.get(mountId)
	Net.Fire(
		player,
		"Toast",
		"mount.upgraded",
		{ mount = if def then `@{def.nameKey}` else mountId, lvl = lvl },
		"success"
	)
	Analytics.custom(player, "MountUpgrade", lvl)
	DataService.Save(player)
	return true, nil
end

-- MountFeed (2026-12-15): oats for gold, anywhere (Logic/Mounts.canFeed / feed; checked and paid without yielding).
local function feed(player: Player, mountId: string): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	local day = today()
	local ok, err, cost = Mounts.canFeed(character, mountId, day)
	if not ok then
		return false, err
	end
	local copy = Mounts.copy(character.mounts)
	local gain = Mounts.feed(copy, mountId, day)
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold - cost
	end)
	Analytics.gold(player, -cost, balance, "mountFeed")
	PlayerStateService.Set(player, { "character", "mounts" }, copy)
	Net.Fire(player, "Toast", "mount.fed", { n = gain }, "success")
	return true, nil
end

-- MountSetActive: picks the owned mount used for riding (out of combat; while riding it dismounts first, the next
-- mounting takes the new mount's time).
local function setActive(player: Player, mountId: string): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	local state = character.mounts
	if not state or not state.owned[mountId] or not MountData.get(mountId) then
		return false, "mount.error.notOwned"
	end
	if state.active == mountId then
		return true, nil
	end
	if ResourceService.InCombat(player) then
		return false, "mount.error.combat"
	end
	MountService.Interrupt(player)
	MountService.Dismount(player, "manual")
	PlayerStateService.Set(player, { "character", "mounts", "active" }, mountId)
	return true, nil
end

local function lockedRequest(fn: (Player, string) -> (boolean, string?)): (Player, string) -> (boolean, string?)
	return function(player: Player, arg: string)
		if busyRequest[player] then
			return false, "error.busy"
		end
		busyRequest[player] = true
		local ok, result, err = pcall(fn, player, arg)
		busyRequest[player] = nil
		if not ok then
			log:error("mount request failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, err
	end
end

-- The personal mount roll of a boss winner (DungeonService, after every item roll). Grants what dropped: the mount to
-- the character (with a server and cross-server announcement), the skin to the account (a toast). Returns the result
-- for the reward card.
function MountService.RollBossDrop(player: Player, bossId: string, rng: Rng.Rng): Mounts.BossRoll
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local account: Types.AccountData? = DataService.GetData(player)
	if not character or not account then
		return {}
	end
	local owned: { [string]: any } = if character.mounts then character.mounts.owned else {}
	local wanted = Mounts.bossMountOf(bossId)
	local pity = character.mounts and character.mounts.pity
	local kills = if wanted and type(pity) == "table" then tonumber(pity[bossId]) or 0 else 0
	local result = Mounts.rollBossDrop(bossId, owned, account.cosmetics.owned, rng, kills)
	-- 2026-12-15: count the kills without the mount (a Grant below copies the state, so the counter goes first)
	if wanted and owned[wanted] == nil and character.mounts then
		local counter = if type(pity) == "table" then table.clone(pity) else {}
		counter[bossId] = if result.mount then nil else kills + 1
		PlayerStateService.Set(player, { "character", "mounts", "pity" }, counter)
	end
	local out: Mounts.BossRoll = {}
	if result.mount and MountService.Grant(player, result.mount, "boss") then
		out.mount = result.mount
		local def = MountData.get(result.mount)
		local boss = Bosses.get(bossId)
		AnnounceService.Global("loot.announceMount", "loot.announceMountGlobal", {
			player = character.name,
			mount = if def then `@{def.nameKey}` else result.mount,
			boss = if boss then `@{boss.nameKey}` else bossId,
		})
	end
	if result.skin and CosmeticService.Grant(player, result.skin) then
		out.skin = result.skin
	end
	return out
end

-- Rebuilds the ridden mount's model (the account's mount skin changed): dismounts quietly and mounts again at once
-- (the place was allowed a moment ago). Nothing on foot.
function MountService.RefreshLook(player: Player)
	if not riding[player] then
		return
	end
	MountService.Dismount(player, "skin")
	MountService.Ride(player, true)
end

-- 2026-12-15: pays what the tier migration owes (MountState.refund): the gold at once, the parts as far as the backpack
-- takes them (the rest waits for the next entering).
local function payRefund(player: Player)
	local state = stateOf(player)
	local refund = state and state.refund
	if type(refund) ~= "table" then
		return
	end
	local gold = math.max(0, math.floor(tonumber(refund.gold) or 0))
	if gold > 0 then
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(have: number)
			return have + gold
		end)
		Analytics.gold(player, gold, balance, "mountRefund")
	end
	local left: { [string]: number } = {}
	local parts = 0
	for id, n in (refund.materials or {}) :: { [string]: number } do
		local leftover = InventoryService.GiveNew(player, id, n)
		parts += n - leftover
		if leftover > 0 then
			left[id] = leftover
		end
	end
	PlayerStateService.Set(
		player,
		{ "character", "mounts", "refund" },
		if next(left) ~= nil then { gold = 0, materials = left } else nil
	)
	Net.Fire(player, "Toast", "mount.refund", { gold = gold, n = parts }, "success")
	if next(left) ~= nil then
		Net.Fire(player, "Toast", "inventory.full", nil, "warning")
	end
	DataService.Save(player)
	log:info("%s got the mount tier refund: %d gold, %d parts", player.Name, gold, parts)
end

-- Forgets the riding state without touching a model that is gone (respawn, leaving).
local function reset(player: Player)
	if casting[player] then
		counter += 1
		clearCast(player)
	end
	local ride = riding[player]
	riding[player] = nil
	tracks[player] = nil
	if ride and ride.model.Parent then
		ride.model:Destroy()
	end
	setRidingFlag(player, false)
end

function MountService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	StatService = registry.Get("StatService")
	ResourceService = registry.Get("ResourceService")
	ZoneService = registry.Get("ZoneService")
	DataService = registry.Get("DataService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	CosmeticService = registry.Get("CosmeticService")
	MonetizationService = registry.Get("MonetizationService")
	AnnounceService = registry.Get("AnnounceService")
	StatService.SetMountProvider(ridingLevel)
end

function MountService.Start()
	UseGuards.register("mounted", MountService.IsRiding, "MountService") -- S122 Logic/UseBlocks
	Net.Handle("SetMounted", MountService.Request)
	Net.Handle("MountUpgrade", lockedRequest(upgrade))
	Net.Handle("MountSetActive", lockedRequest(setActive))
	Net.Handle("MountFeed", lockedRequest(feed))
	task.spawn(function()
		while true do
			task.wait(RIDE_TICK)
			local ok, err = pcall(function()
				sampleRiders()
			end)
			if not ok then
				log:error("riding Condition failed: %s", tostring(err))
			end
		end
	end)
	-- S97: premium mounts. Registering never puts one on sale: MonetizationService sells a mount product only while
	-- it is enabled (Logic/Premium.canBuyMount). Without an active character Grant is false, so the receipt waits
	-- (NotProcessedYet) until the player enters the world with a character.
	for _, entry in Products.mounts do
		MonetizationService.RegisterProduct(entry.key, function(player: Player): boolean
			return MountService.Grant(player, entry.mount, "premium")
		end)
	end

	task.spawn(function()
		while true do
			task.wait(LOAN_TICK)
			local ok, err = pcall(function()
				tickLoans(LOAN_TICK)
			end)
			if not ok then
				log:warn("mount loans: %s", tostring(err))
			end
		end
	end)

	ResourceService.Damaged:Connect(function(player: Player, amount: number)
		if amount > 0 then
			interruptLoud(player)
		end
	end)
	ResourceService.Died:Connect(function(player: Player)
		MountService.Interrupt(player)
		MountService.Dismount(player, "death")
	end)
	ZoneService.ZoneChanged:Connect(function(player: Player, zone: Types.ZoneState)
		if (riding[player] or casting[player]) and not Mounts.allowedAt(zone.map, zone.nameKey) then
			MountService.Interrupt(player)
			MountService.Dismount(player, "place")
		end
	end)
	CharacterService.ModelSpawned:Connect(function(player: Player)
		reset(player)
		StatService.RefreshWalkSpeed(player)
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		reset(player)
		payRefund(player)
	end)
	CharacterService.CharacterLeaving:Connect(reset)
	Players.PlayerRemoving:Connect(function(player: Player)
		task.defer(function()
			casting[player] = nil
			riding[player] = nil
			tracks[player] = nil
			busyRequest[player] = nil
		end)
	end)
end

return MountService
