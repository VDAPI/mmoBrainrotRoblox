--!strict
-- Loot bags (DESIGN §5.5). On MonsterKilled each credited player gets a bag visible only to them (LootSpawn).
-- The server keeps the contents; PickupLoot validates owner, distance and backpack room (partial pickups
-- leave the rest in the bag). Bags expire after Config.LootLifetime. Named boss items and every Mythic bind on pickup.
-- Equipment whose rarity announces (S30: Legendary, Mythic) is announced to the whole server and to other servers
-- (AnnounceService); Mythic has its own, stronger message (`loot.announceMythic`).
-- S20: the owner's loot filter hides weak equipment and limits Auto-loot (Logic/LootFilter); picked-up
-- equipment goes to the character's loot log (last 50, with source monster and map).
-- Audit 2026-10-21: FirstPicked fires when the first valuable drop (a `first` bag, S155b) reaches the backpack; the
-- tutorial marks it then, so a bag left to expire comes again on the next kill (HasFirstBag stops a second one meanwhile).
-- Audit przedmioty-lup 2026-12-15 (owner):
--   * a bag is only its owner's for Config.Loot.reserved s; then, until it expires, anyone near may take it
--     (Logic/LootBags): the server sends it (LootSpawn) to the players within Config.Loot.shareRange, once each, and
--     every change of it to everyone who has it; personal reward bags and the first drop stay the owner's. Binding on
--     pickup binds to whoever picks the item up. Two players on one bag: the server takes one request at a time, the
--     second gets what is left (or "loot.gone");
--   * "gather all" (PickupLootNear): one press takes every bag the player may take within Config.LootPickupRange, with
--     one LootPicked (one loot line); Auto Hunt gathers its own bags within Config.Loot.huntRange for free (S134d
--     changed: the Auto-loot pass stays as gathering without pressing), a full backpack says so once (toast);
--   * equipment the owner's filter hides turns into its trader's price in gold (ItemValue.sellPrice, LootGold);
--   * party loot: from Config.Loot.queueFrom (Heroic) by turns within the class (Logic/PartyLoot queue), a member
--     whose filter hides an item is passed over; the party chat names only those items.
-- Audit lochy-R01 (P1, P3, P6; owner 2026-12-15): a dungeon boss gives every winner a closed chest (SpawnChest) instead
-- of a bag: opened by holding E (the client's prompt; PickupLoot), announced only then with the boss's name (and the
-- Fortune priest's), and never lost: what does not fit a full backpack, a chest left closed when the dungeon is released
-- (MailChests), when its owner leaves or switches character, or when it expires goes by mail ("Loot from <boss>").

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Products = require(Shared.Data.Products)

local AreaProfiles = require(Shared.Data.AreaProfiles)
local Areas = require(Shared.Data.Areas)
local Binding = require(Shared.Logic.Binding)
local ChatLoot = require(Shared.Logic.ChatLoot)
local Config = require(Shared.Config)
local Inventory = require(Shared.Logic.Inventory)
local ItemRoll = require(Shared.Logic.ItemRoll)
local ItemValue = require(Shared.Logic.ItemValue)
local Items = require(Shared.Data.Items)
local Loot = require(Shared.Logic.Loot)
local LootBags = require(Shared.Logic.LootBags)
local LootFilter = require(Shared.Logic.LootFilter)
local Market = require(Shared.Data.Market)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local PartyLoot = require(Shared.Logic.PartyLoot)
local Rarities = require(Shared.Data.Rarities)
local Rng = require(Shared.Logic.Rng)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)

type ItemInstance = Types.ItemInstance

local LootService = {
	Name = "LootService",
	-- (player, items picked): the first valuable drop of a new character was picked up (TutorialService)
	FirstPicked = Signal.new(),
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"CombatService",
		"InventoryService",
		"StatService",
		"MonetizationService",
		"AnnounceService",
		"PartyService",
		"AutoGrindService",
	},
}

type Bag = {
	id: string,
	owner: Player,
	position: Vector3,
	items: { ItemInstance },
	expiresAt: number,
	legendary: boolean, -- holds equipment with a reveal (Legendary or Mythic)
	mythic: boolean, -- holds Mythic equipment
	best: number, -- best equipment rarity (bag colour)
	personal: boolean?, -- a boss's personal roll (S30)
	source: string?, -- monster kind (loot log)
	luckFrom: string?, -- S60: the priest whose Fortune counted on this boss roll
	first: boolean?, -- S155b: the first valuable drop of a new character (TutorialService; pillar and reveal)
	reservedUntil: number, -- os.clock() when anyone near may take it (Logic/LootBags; never for personal / first)
	seen: { [Player]: boolean }, -- who has it on screen (LootSpawn sent): its updates go to them
	autoRetryAt: number?, -- gathering by itself waits until then after a full backpack
	-- audit lochy-R01: a dungeon boss's chest (SpawnChest): its boss, the run it belongs to, its owner's account and
	-- character (the mail), whether its drops were announced
	chest: boolean?,
	bossId: string?,
	runKey: string?,
	userId: number?,
	charId: string?,
	announced: boolean?,
}

local LOOT_LOG_SIZE = 50

local PlayerStateService: any
local CharacterService: any
local CombatService: any
local InventoryService: any
local StatService: any
local MonetizationService: any
local AnnounceService: any
local PartyService: any
local AutoGrindService: any

local PICKUP_TOLERANCE = 4
local FULL_TOAST_GAP = 30 -- s between two "backpack full" toasts of gathering by itself

-- the party's turns for Heroic+ equipment (Logic/PartyLoot), as long as the party lives
local partyQueues: { [any]: PartyLoot.Queue } = setmetatable({}, { __mode = "k" }) :: any
local fullToastAt: { [Player]: number } = {}

local bags: { [string]: Bag } = {}
local rng = Rng.new()
local Registry: any
local MailService: any

local function rule(bag: Bag): LootBags.BagRule
	return {
		owner = bag.owner.UserId,
		personal = bag.personal == true or bag.first == true,
		reservedUntil = bag.reservedUntil,
	}
end

local function summary(bag: Bag): { [string]: any }
	local items = {}
	for _, item in bag.items do
		table.insert(items, item)
	end
	local now = os.clock()
	return {
		id = bag.id,
		position = bag.position,
		items = items,
		legendary = bag.legendary,
		mythic = bag.mythic,
		best = bag.best,
		personal = bag.personal == true or bag.first == true,
		first = bag.first == true,
		owner = bag.owner.UserId,
		expiresIn = bag.expiresAt - now,
		reservedIn = math.max(0, bag.reservedUntil - now),
		chest = bag.chest == true,
		boss = bag.bossId,
	}
end

-- Sends `name` to everyone who has the bag on screen.
local function fireSeen(bag: Bag, name: string, ...: any)
	for player in bag.seen do
		if player.Parent then
			Net.Fire(player, name, ...)
		end
	end
end

local function show(bag: Bag, player: Player)
	bag.seen[player] = true
	Net.Fire(player, "LootSpawn", summary(bag))
end

-- Announcements -------------------------------------------------------------------------------------------

local function isEquipment(item: ItemInstance): boolean
	local def = Items.get(item.id)
	return def ~= nil and def.category == "equipment"
end

-- Server-wide announcement of an equipment drop whose rarity announces (only `category == "equipment"`, so a
-- Mythic blessing never does). Returns whether it announced.
-- `luckFrom` (S60): the priest whose Fortune raised a boss's Legendary chance; named in the Legendary announcement.
-- Audit lochy-R01 (P6): `bossId` names the boss in the line ("⚜ Ala wins [Axe] from Grimrok!"); the priest's name
-- rides in its own line (the old luck line repeated the plain one and lost it).
local function announceDrop(
	player: Player,
	item: ItemInstance,
	luckFrom: string?,
	bossId: string?,
	name: string?
): boolean
	local kind = Rarities.get(item.rarity).announce
	if kind == nil or not isEquipment(item) then
		return false
	end
	if not name then
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		name = if character then character.name else player.Name
	end
	local args: { [string]: any } = { player = name, item = `#item:{item.id}:{item.up}`, rarity = item.rarity }
	local suffix = ""
	if bossId then
		args.from = `@boss.{bossId}.from`
		suffix = "Boss"
	end
	if kind == "mythic" then
		Analytics.custom(player, "MythicDrop", item.ilvl)
		AnnounceService.Global(`loot.announceMythic{suffix}`, `loot.announceMythic{suffix}Global`, args)
	else
		Analytics.custom(player, "LegendaryDrop", item.ilvl)
		if luckFrom then
			args.cleric = luckFrom
			AnnounceService.Global(`loot.announceLuck{suffix}`, `loot.announceLuck{suffix}Global`, args)
		else
			AnnounceService.Global(`loot.announce{suffix}`, `loot.announce{suffix}Global`, args)
		end
	end
	return true
end

-- Bags ----------------------------------------------------------------------------------------------------

local function settingsOf(player: Player): { [string]: any }
	local settings = PlayerStateService.Get(player, { "account", "settings" })
	return if type(settings) == "table" then settings else {}
end

local function biggerBackpack(player: Player): boolean
	local char = PlayerStateService.GetCharacter(player)
	local worn = char and char.equipment.backpack
	return char ~= nil and Inventory.biggerInside(char.inventory, worn and worn.id, char.level)
end

local function decision(player: Player, item: ItemInstance): LootFilter.Decision
	local def = Items.get(item.id)
	local settings = settingsOf(player)
	return LootFilter.decide(
		if def then def.category else "material",
		item.rarity,
		tonumber(settings.lootHideBelow),
		tonumber(settings.lootAutoFrom),
		MonetizationService.HasPass(player, "autoLoot")
	)
end

-- A new bag in the server's list (the caller tells the client).
local function newBag(
	owner: Player,
	position: Vector3,
	items: { ItemInstance },
	source: string?,
	personal: boolean?,
	luckFrom: string?,
	first: boolean?
): Bag
	local legendary, mythic, best = false, false, Rarities.COMMON
	for _, item in items do
		if isEquipment(item) then
			local rarity = Rarities.get(item.rarity)
			legendary = legendary or rarity.reveal
			mythic = mythic or rarity.id == Rarities.MYTHIC
			best = math.max(best, rarity.id)
		end
	end
	local now = os.clock()
	local bag: Bag = {
		id = HttpService:GenerateGUID(false),
		owner = owner,
		position = position,
		items = items,
		expiresAt = now + Config.LootLifetime,
		legendary = legendary,
		mythic = mythic,
		best = best,
		personal = personal,
		source = source,
		luckFrom = luckFrom,
		first = first,
		reservedUntil = now + Config.Loot.reserved,
		seen = {},
	}
	bags[bag.id] = bag
	return bag
end

-- Creates a bag for `owner` at `position` (also used by /legend). Returns the bag id. Items the owner's
-- loot filter hides are not dropped: they turn into their trader's price in gold (audit przedmioty-lup), except in
-- personal reward bags (dungeon/world boss, world event, tutorial): the reward card already lists those items, so the
-- filter never touches them (audit 2026-12-15).
-- `first` (S155b): the first valuable drop of a new character.
function LootService.SpawnBag(
	owner: Player,
	position: Vector3,
	items: { ItemInstance },
	source: string?,
	personal: boolean?,
	luckFrom: string?,
	first: boolean?
): string?
	if not personal then
		local kept = {}
		local gold = 0
		for _, item in items do
			if decision(owner, item) ~= "hide" then
				table.insert(kept, item)
			else
				gold += ItemValue.sellPrice(item)
			end
		end
		items = kept
		if gold > 0 then
			local balance = PlayerStateService.Update(owner, { "character", "gold" }, function(current: number)
				return current + gold
			end)
			if balance then
				Analytics.gold(owner, gold, balance, "lootFilter")
				Net.Fire(owner, "LootGold", gold)
			end
		end
	end
	if #items == 0 then
		return nil
	end
	local bag = newBag(owner, position, items, source, personal, luckFrom, first)
	show(bag, owner)
	for _, item in items do
		announceDrop(owner, item, luckFrom)
	end
	return bag.id
end

-- Audit lochy-R01 (P1): the closed chest of a dungeon boss's winner `owner` at `position` (always kept whole: the
-- reward card speaks of it, the loot filter never hides anything). Nothing is announced before it is opened (or
-- mailed). `runKey` ties it to the run whose release mails it (MailChests).
function LootService.SpawnChest(
	owner: Player,
	position: Vector3,
	items: { ItemInstance },
	bossId: string,
	luckFrom: string?,
	runKey: string
): string?
	if #items == 0 then
		return nil
	end
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(owner)
	local bag = newBag(owner, position, items, bossId, true, luckFrom, nil)
	bag.chest = true
	bag.bossId = bossId
	bag.runKey = runKey
	bag.userId = owner.UserId
	bag.charId = if character then character.id else nil
	show(bag, owner) -- personal: only its owner ever sees it (Logic/LootBags)
	return bag.id
end

-- Audit lochy-R01 (P6): a chest's drops are announced once, when it is opened or mailed.
local function announceChest(bag: Bag, items: { ItemInstance })
	if bag.announced then
		return
	end
	bag.announced = true
	local owner = bag.owner
	if owner.Parent == nil then
		return -- gone: the mail still brings it, the server line needs a player for its analytics
	end
	for _, item in items do
		announceDrop(owner, item, bag.luckFrom, bag.bossId)
	end
end

local function mailService(): any
	if MailService == nil and Registry then
		local ok, service = pcall(Registry.Get, "MailService")
		MailService = if ok and service then service else false
	end
	return MailService or nil
end

-- Audit lochy-R01 (P3): `items` of chest `bag` go to its owner's character by mail ("Loot from <boss>", parcels of
-- at most Market.Mail.maxItemsPerParcel items). Yields (the Mail DataStore); call in its own thread.
local function mailChest(bag: Bag, items: { ItemInstance })
	local mail = mailService()
	if #items == 0 then
		return
	end
	if not mail or not bag.userId then
		warn(`LootService: chest loot of {bag.userId} not mailed (no mail service)`)
		return
	end
	local per = Market.Mail.maxItemsPerParcel
	for first = 1, #items, per do
		local part = table.move(items, first, math.min(#items, first + per - 1), 1, {})
		local sent, err = mail.Send(bag.userId, {
			from = "system",
			subjectKey = "mail.subject.bossLoot",
			args = { from = `@boss.{bag.bossId or ""}.from` },
			items = part,
			charId = bag.charId,
		})
		if not sent then
			warn(`LootService: chest loot of {bag.userId} not mailed: {tostring(err)}`)
		end
	end
	local owner = bag.owner
	if owner.Parent ~= nil then
		mail.Refresh(owner)
		Net.Fire(owner, "Toast", "loot.chestMailed", { from = `@boss.{bag.bossId or ""}.from` }, "info")
	end
end

-- Removes chest `bag` and mails all it still holds (announced first, if it never was).
local function sendChest(bag: Bag)
	if bags[bag.id] ~= bag then
		return
	end
	bags[bag.id] = nil
	fireSeen(bag, "LootRemove", bag.id)
	announceChest(bag, bag.items)
	task.spawn(mailChest, bag, bag.items)
end

-- Audit lochy-R01 (P3): the dungeon run `runKey` is released: every chest of it still closed goes by mail.
function LootService.MailChests(runKey: string)
	for _, bag in table.clone(bags) do
		if bag.chest and bag.runKey == runKey then
			sendChest(bag)
		end
	end
end

-- Owner 2026-12-15 (the pet's Fetch, PetService): ids of `owner`'s bags within `radius` studs of `position` (never a
-- boss's closed chest).
function LootService.BagsNear(owner: Player, position: Vector3, radius: number): { string }
	local out: { string } = {}
	for id, bag in bags do
		if bag.owner == owner and not bag.chest and (bag.position - position).Magnitude <= radius then
			table.insert(out, id)
		end
	end
	return out
end

-- Whether `player` has a first valuable drop bag (S155b) lying on the ground.
function LootService.HasFirstBag(player: Player): boolean
	for _, bag in bags do
		if bag.owner == player and bag.first then
			return true
		end
	end
	return false
end

local function instancesFrom(loot: Loot.LootResult): { ItemInstance }
	local items: { ItemInstance } = {}
	for _, drop in loot.items do
		local uid = HttpService:GenerateGUID(false)
		-- S67: family lines take the dropping monster's family
		table.insert(
			items,
			ItemRoll.rollItem(drop.defId, drop.ilvl, drop.rarity, rng, uid, drop.forClass, { family = drop.family })
		)
	end
	for _, material in loot.materials do
		table.insert(items, ItemRoll.makeStack(material.id, material.n, HttpService:GenerateGUID(false)))
	end
	return items
end

-- Adds picked-up equipment to the character's loot log (newest first).
local function logLoot(player: Player, bag: Bag, picked: { ItemInstance })
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return
	end
	local log = table.clone(character.lootLog or {})
	for _, item in picked do
		local def = Items.get(item.id)
		if def and def.category == "equipment" then
			table.insert(log, 1, {
				id = item.id,
				rarity = item.rarity,
				ilvl = item.ilvl,
				el = item.el,
				at = os.time(),
				src = bag.source,
				map = character.location.map,
			})
		end
	end
	while #log > LOOT_LOG_SIZE do
		table.remove(log)
	end
	PlayerStateService.Set(player, { "character", "lootLog" }, log)
end

-- Takes as much of `bag` as fits into `player`'s backpack (only the items `only` accepts, when given) and tells everyone
-- who has the bag. Returns what went in, whether something stayed and whether that was for want of room. Never yields:
-- two requests for one bag are answered one after the other (the second one finds the rest, or no bag).
local function take(
	player: Player,
	bag: Bag,
	only: ((item: ItemInstance) -> boolean)?
): ({ ItemInstance }, boolean, boolean)
	local picked: { ItemInstance } = {}
	local remaining: { ItemInstance } = {}
	local full = false
	for _, item in bag.items do
		if only and not only(item) then
			table.insert(remaining, item)
			continue
		end
		-- named boss items and Mythics bind on pickup to whoever picks them up (Logic/Binding; boss and reward items
		-- came bound already)
		Binding.apply(item, "drop")
		local leftover = InventoryService.AddItem(player, item)
		if leftover <= 0 then
			table.insert(picked, item)
		else
			full = true
			local rest = table.clone(item)
			rest.n = leftover
			table.insert(remaining, rest)
			if leftover < item.n then
				local part = table.clone(item)
				part.n = item.n - leftover
				table.insert(picked, part)
			end
		end
	end
	-- audit lochy-R01 (P3): an opened chest never stays half full: the rest goes by mail at once
	if bag.chest then
		announceChest(bag, bag.items)
		if #remaining > 0 then
			task.spawn(mailChest, bag, remaining)
			remaining = {}
		end
	end
	if #picked > 0 then
		logLoot(player, bag, picked)
		if bag.first and player == bag.owner then
			LootService.FirstPicked:Fire(player, picked)
		end
	end
	if #remaining > 0 then
		bag.items = remaining
		if #picked > 0 then
			fireSeen(bag, "LootUpdate", bag.id, remaining)
		end
		return picked, true, full
	end
	bags[bag.id] = nil
	fireSeen(bag, "LootRemove", bag.id)
	return picked, false, false
end

local function rootOf(player: Player): BasePart?
	return player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- What the player got from one press: one LootPicked (one loot line) and one quest event.
local function delivered(player: Player, picked: { ItemInstance })
	if #picked > 0 then
		Net.Fire(player, "LootPicked", picked)
		QuestEvents.fire(player, "loot", nil)
	end
end

-- Picks up as much of the bag as fits (only the items `only` accepts, when given). Returns (ok, errorKey?).
function LootService.Pickup(
	player: Player,
	bagId: string,
	ignoreDistance: boolean?,
	only: ((item: ItemInstance) -> boolean)?
): (boolean, string?)
	local bag = bags[bagId]
	if not bag or not LootBags.canTake(rule(bag), player.UserId, os.clock()) then
		return false, "loot.gone"
	end
	if not ignoreDistance then
		local root = rootOf(player)
		if not root or (root.Position - bag.position).Magnitude > Config.LootPickupRange + PICKUP_TOLERANCE then
			return false, "loot.tooFar"
		end
	end
	local picked, left = take(player, bag, only)
	delivered(player, picked)
	if left then
		return false, "loot.partial"
	end
	return true, nil
end

-- "Gather all" (audit przedmioty-lup P1): every bag the player may take within Config.LootPickupRange, the nearest
-- first, in one LootPicked. Returns (ok, errorKey?): "loot.partial" when the backpack filled up on the way.
function LootService.PickupNear(player: Player): (boolean, string?)
	local root = rootOf(player)
	if not root then
		return false, "loot.tooFar"
	end
	local now = os.clock()
	local near: { { bag: Bag, distance: number } } = {}
	for _, bag in bags do
		local distance = (root.Position - bag.position).Magnitude
		if
			distance <= Config.LootPickupRange + PICKUP_TOLERANCE
			and not bag.chest -- a boss chest opens only by its own hold (audit lochy-R01 P1)
			and bag.seen[player]
			and LootBags.canTake(rule(bag), player.UserId, now)
		then
			table.insert(near, { bag = bag, distance = distance })
		end
	end
	if #near == 0 then
		return false, "loot.tooFar"
	end
	table.sort(near, function(a, b)
		return a.distance < b.distance
	end)
	local all: { ItemInstance } = {}
	local full = false
	for _, entry in near do
		local picked, left = take(player, entry.bag, nil)
		table.move(picked, 1, #picked, #all + 1, all)
		if left then
			full = true
			break
		end
	end
	delivered(player, all)
	if full then
		return false, "loot.partial"
	end
	return true, nil
end

-- Audit czat R01 P2 (owner 2026-12-15): party loot in the chat. Equipment of Unique or better gets its own line in its
-- rarity colour ("#item:<id>:<up>:<rarity>", UI/ItemText); lesser equipment of a member is counted and told once per
-- Config.Chat.lootSummarySeconds ("Ala: minor loot ×3"). Only members with settings.chatLoot on get the lines.
local lootBatches: { [any]: ChatLoot.Batch } = {}

local function memberName(player: Player): string
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	return if character then character.name else player.DisplayName
end

local function tellParty(party: any, key: string, args: { [string]: any })
	for _, member in party.members do
		if PlayerStateService.Get(member, { "account", "settings", "chatLoot" }) ~= false then
			Net.Fire(member, "SystemMessage", key, args)
		end
	end
end

local function partyLootLine(owner: Player, item: ItemInstance)
	local party = PartyService.Get(owner)
	if not party then
		return
	end
	if ChatLoot.ownLine(item.rarity, Config.Chat.lootLineFrom) then
		tellParty(party, "party.lootItem", {
			name = memberName(owner),
			item = `#item:{item.id}:{item.up}:{item.rarity}`,
		})
		return
	end
	local batch = lootBatches[party]
	if not batch then
		batch = ChatLoot.newBatch()
		lootBatches[party] = batch
	end
	if ChatLoot.add(batch, tostring(owner.UserId)) then
		task.delay(Config.Chat.lootSummarySeconds, function()
			local pending = lootBatches[party]
			lootBatches[party] = nil
			if not pending then
				return
			end
			for _, entry in ChatLoot.flush(pending) do
				local member = Players:GetPlayerByUserId(tonumber(entry.member) or 0)
				if member and PartyService.Get(member) == party then
					tellParty(party, "party.lootMinor", { name = memberName(member), n = entry.count })
				end
			end
		end)
	end
end

-- Splits `items` between party members (DESIGN §17) and drops one bag per member. Equipment is told
-- in the chat (partyLootLine).
function LootService.DistributeToParty(members: { Player }, position: Vector3, items: { ItemInstance }, source: string?)
	if #members == 0 or #items == 0 then
		return
	end
	if #members == 1 then
		LootService.SpawnBag(members[1], position, items, source)
		return
	end
	local candidates: { PartyLoot.Candidate } = {}
	local byId: { [number]: Player } = {}
	for _, member in members do
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(member)
		if character then
			table.insert(candidates, { id = member.UserId, classId = character.class :: string })
			byId[member.UserId] = member
		end
	end
	local lootItems: { PartyLoot.LootItem } = {}
	local byUid: { [string]: ItemInstance } = {}
	for _, item in items do
		local def = Items.get(item.id)
		local equipment = def ~= nil and def.category == "equipment"
		byUid[item.uid] = item
		table.insert(lootItems, {
			uid = item.uid,
			classes = if def then def.classes else nil,
			rarity = if equipment then item.rarity else nil,
		})
	end
	local party = PartyService.Get(members[1])
	local queue: PartyLoot.Queue? = nil
	if party then
		local own = partyQueues[party] or PartyLoot.newQueue()
		partyQueues[party] = own
		queue = own
	end
	local assigned = PartyLoot.distribute(lootItems, candidates, rng, {
		queue = queue,
		queueFrom = Config.Loot.queueFrom,
		hides = function(id: number, uid: string): boolean
			local member: Player?, item = byId[id], byUid[uid]
			return member ~= nil and item ~= nil and decision(member, item) == "hide"
		end,
	})
	local perMember: { [Player]: { ItemInstance } } = {}
	for _, item in items do
		local owner = byId[assigned[item.uid] or 0]
		if owner then
			local list = perMember[owner] or {}
			table.insert(list, item)
			perMember[owner] = list
			local def = Items.get(item.id)
			if def and def.category == "equipment" then
				partyLootLine(owner, item)
			end
		end
	end
	for member, list in perMember do
		LootService.SpawnBag(member, position, list, source)
	end
end

local function onMonsterKilled(info: any, credit: { Player }): ()
	if info.boss or info.noLoot or #credit == 0 then
		return
	end
	-- One roll per monster for the credited group (S60, ROZWOJ 6.1): the best dropBonus of the group plus Fortune
	-- under one cap (KillInfo.luck), the top damage dealer's class preference; parties share it (S18).
	-- 2026-12-25: on a party hunting ground every credited player has a roll of its own, nothing is shared out.
	local place = if info.areaId then Areas.areaById(info.areaId) else nil
	if place and place.party and #credit > 1 then
		for _, player in credit do
			onMonsterKilled(info, { player })
		end
		return
	end
	local killer = credit[1]
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(killer)
	if not character then
		return
	end
	-- S33: the hunting ground's profile (item chance, top rarity, materials).
	local area = AreaProfiles.modsOf(info.areaId)
	local loot = Loot.rollMonsterLoot(info.monsterId, info.variant, info.level, rng, {
		dropBonus = if info.luck then info.luck.itemBonus else StatService.GetValue(killer, "dropBonus"),
		classId = character.class :: string,
		dropLevel = info.dropLevel,
		itemChanceMul = area.itemChanceMul,
		-- Fortune raises the Legendary weight of Elite II together with the area profile.
		topTierMul = area.topTierMul * (if info.variant == "elite2" and info.luck then info.luck.elite2Mul else 1),
		materialMul = area.materialMul,
	})
	LootService.DistributeToParty(credit, info.position, instancesFrom(loot), info.monsterId)
	-- S151c: the bestiary's drops seen (the materials; equipment is not the kind's own), every credited player
	if #loot.materials > 0 then
		local ids: { string } = {}
		for _, material in loot.materials do
			table.insert(ids, material.id)
		end
		for _, player in credit do
			QuestEvents.fire(player, "drop", { monsterId = info.monsterId, ids = ids })
		end
	end
end

-- Rolls items for a loot result (used by DungeonService for boss loot).
function LootService.InstancesFrom(loot: Loot.LootResult): { ItemInstance }
	return instancesFrom(loot)
end

-- Admin: rolls a Legendary (or `rarity`) item for the player's class and drops it in front of them.
function LootService.DropLegendary(player: Player, rarity: number?): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local model = player.Character
	if not character or not model then
		return false
	end
	local level = character.level
	local defId: string? = nil
	for _ = 1, 20 do
		defId = Loot.pickItem(
			{ weapon = 4, offhand = 1, armor = 2, helmet = 1, necklace = 1, ring = 1 },
			level,
			1,
			character.class,
			rng
		)
		local def = defId and Items.get(defId)
		if def and (def.classes == nil or table.find(def.classes, character.class)) then
			break
		end
	end
	if not defId then
		return false
	end
	local item = ItemRoll.rollItem(defId, level, rarity or Rarities.LEGENDARY, rng, HttpService:GenerateGUID(false))
	local position = (model:GetPivot() * CFrame.new(0, -2.5, -8)).Position
	LootService.SpawnBag(player, position, { item })
	return true
end

-- Admin: n simulated kills (S33: in a hunting ground `areaId`, with its profile). Returns counts per rarity,
-- materials and gold (the area's gold multiplier included).
function LootService.Simulate(
	monsterId: string,
	variant: string,
	level: number,
	n: number,
	classId: string?,
	areaId: string?
)
	local area = AreaProfiles.modsOf(areaId)
	local counts = table.create(Rarities.MAX, 0)
	local items, mats, gold = 0, 0, 0
	for _ = 1, n do
		local loot = Loot.rollMonsterLoot(monsterId, variant, level, rng, {
			classId = classId,
			itemChanceMul = area.itemChanceMul,
			topTierMul = area.topTierMul,
			materialMul = area.materialMul,
		})
		for _, drop in loot.items do
			counts[drop.rarity] += 1
			items += 1
		end
		for _, material in loot.materials do
			mats += material.n
		end
		gold += loot.gold * area.goldMul
	end
	return counts, items, mats, math.floor(gold + 0.5)
end

-- Number of loot bags on the server (/perf).
function LootService.BagCount(): number
	local n = 0
	for _ in bags do
		n += 1
	end
	return n
end

function LootService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	CombatService = registry.Get("CombatService")
	InventoryService = registry.Get("InventoryService")
	StatService = registry.Get("StatService")
	MonetizationService = registry.Get("MonetizationService")
	AnnounceService = registry.Get("AnnounceService")
	PartyService = registry.Get("PartyService")
	AutoGrindService = registry.Get("AutoGrindService")
end

function LootService.Start()
	CombatService.MonsterKilled:Connect(onMonsterKilled)
	Net.Handle("PickupLoot", function(player: Player, bagId: string)
		return LootService.Pickup(player, bagId, false)
	end)
	Net.Handle("PickupLootNear", function(player: Player)
		return LootService.PickupNear(player)
	end)

	-- Bags belong to the character that earned them: switching characters or leaving drops them (and the bags the
	-- player saw are sent again on the way back).
	-- Audit lochy-R01 (P3): a boss chest goes by mail instead.
	local function dropBagsOf(player: Player)
		for id, bag in table.clone(bags) do
			if bag.owner == player then
				if bag.chest then
					sendChest(bag)
				else
					bags[id] = nil
					bag.seen[player] = nil
					fireSeen(bag, "LootRemove", id)
				end
			else
				bag.seen[player] = nil
			end
		end
		fullToastAt[player] = nil
	end
	CharacterService.CharacterLeaving:Connect(dropBagsOf)
	Players.PlayerRemoving:Connect(dropBagsOf)

	-- Gathering by itself: the "Auto-loot" pass takes the owner's bags within Products.AUTO_LOOT_RANGE (only what the
	-- loot filter lets it take), Auto Hunt every item of the owner's bags within Config.Loot.huntRange (free, audit
	-- przedmioty-lup P1). A full backpack leaves the rest in the bag, waits 5 s and says so once in a while.
	local function gather(bag: Bag)
		local owner = bag.owner
		-- a boss chest is opened by hand (audit lochy-R01 P1; never lost: it goes by mail)
		if bag.chest or not owner.Parent or os.clock() < (bag.autoRetryAt or 0) then
			return
		end
		local root = rootOf(owner)
		if not root then
			return
		end
		local distance = (root.Position - bag.position).Magnitude
		local hunting = AutoGrindService.IsActive(owner) and distance <= Config.Loot.huntRange
		local pass = not hunting
			and MonetizationService.HasPass(owner, "autoLoot")
			and distance <= Products.AUTO_LOOT_RANGE
		if not (hunting or pass) then
			return
		end
		local picked, _, full = take(
			owner,
			bag,
			if pass
				then function(item: ItemInstance): boolean
					return decision(owner, item) == "pickup"
				end
				else nil
		)
		delivered(owner, picked)
		if full then
			bag.autoRetryAt = os.clock() + 5 -- full backpack: do not spam
			local now = os.clock()
			if now >= (fullToastAt[owner] or 0) then
				fullToastAt[owner] = now + FULL_TOAST_GAP
				Net.Fire(
					owner,
					"Toast",
					if biggerBackpack(owner) then "loot.fullBigger" else "loot.full",
					nil,
					"warning"
				)
			end
		end
	end
	task.spawn(function()
		while true do
			task.wait(0.5)
			for _, bag in table.clone(bags) do
				if bags[bag.id] then
					gather(bag)
				end
			end
		end
	end)

	-- Every second: a bag past its reservation goes to the players near it (once each), an expired one goes away.
	task.spawn(function()
		while true do
			task.wait(1)
			local now = os.clock()
			local players = Players:GetPlayers()
			for id, bag in table.clone(bags) do
				if now >= bag.expiresAt and bag.chest then
					sendChest(bag) -- audit lochy-R01 (P3)
				elseif now >= bag.expiresAt then
					bags[id] = nil
					fireSeen(bag, "LootRemove", id)
				elseif LootBags.isFree(rule(bag), now) then
					for _, player in players do
						if not bag.seen[player] then
							local root = rootOf(player)
							if
								root
								and (root.Position - bag.position).Magnitude <= Config.Loot.shareRange
								and PlayerStateService.GetCharacter(player) ~= nil
							then
								show(bag, player)
							end
						end
					end
				end
			end
		end
	end)
end

return LootService
