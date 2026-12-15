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
local Binding = require(Shared.Logic.Binding)
local ChatLoot = require(Shared.Logic.ChatLoot)
local Config = require(Shared.Config)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Items = require(Shared.Data.Items)
local Loot = require(Shared.Logic.Loot)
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

local PICKUP_TOLERANCE = 4

local bags: { [string]: Bag } = {}
local rng = Rng.new()
local Registry: any
local MailService: any

local function summary(bag: Bag): { [string]: any }
	local items = {}
	for _, item in bag.items do
		table.insert(items, item)
	end
	return {
		id = bag.id,
		position = bag.position,
		items = items,
		legendary = bag.legendary,
		mythic = bag.mythic,
		best = bag.best,
		personal = bag.personal == true,
		first = bag.first == true,
		chest = bag.chest == true,
		boss = bag.bossId,
		expiresIn = bag.expiresAt - os.clock(),
	}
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
	local bag: Bag = {
		id = HttpService:GenerateGUID(false),
		owner = owner,
		position = position,
		items = items,
		expiresAt = os.clock() + Config.LootLifetime,
		legendary = legendary,
		mythic = mythic,
		best = best,
		personal = personal,
		source = source,
		luckFrom = luckFrom,
		first = first,
	}
	bags[bag.id] = bag
	return bag
end

-- Creates a bag for `owner` at `position` (also used by /legend). Returns the bag id. Items the owner's
-- loot filter hides are not dropped at all, except in personal reward bags (dungeon/world boss, world event,
-- tutorial): the reward card already lists those items, so the filter never deletes them (audit 2026-12-15).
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
		for _, item in items do
			if decision(owner, item) ~= "hide" then
				table.insert(kept, item)
			end
		end
		items = kept
	end
	if #items == 0 then
		return nil
	end
	local bag = newBag(owner, position, items, source, personal, luckFrom, first)
	Net.Fire(owner, "LootSpawn", summary(bag))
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
	Net.Fire(owner, "LootSpawn", summary(bag))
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
	if bag.owner.Parent ~= nil then
		Net.Fire(bag.owner, "LootRemove", bag.id)
	end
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

-- Picks up as much of the bag as fits (only the items `only` accepts, when given). Returns (ok, errorKey?).
function LootService.Pickup(
	player: Player,
	bagId: string,
	ignoreDistance: boolean?,
	only: ((item: ItemInstance) -> boolean)?
): (boolean, string?)
	local bag = bags[bagId]
	if not bag or bag.owner ~= player then
		return false, "loot.gone"
	end
	if not ignoreDistance then
		local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not root or (root.Position - bag.position).Magnitude > Config.LootPickupRange + PICKUP_TOLERANCE then
			return false, "loot.tooFar"
		end
	end
	local picked: { ItemInstance } = {}
	local remaining: { ItemInstance } = {}
	for _, item in bag.items do
		if only and not only(item) then
			table.insert(remaining, item)
			continue
		end
		-- named boss items and Mythics bind on pickup (Logic/Binding; boss and reward items came bound already)
		Binding.apply(item, "drop")
		local leftover = InventoryService.AddItem(player, item)
		if leftover <= 0 then
			table.insert(picked, item)
		else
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
		bags[bagId] = nil
		announceChest(bag, bag.items)
		if #remaining > 0 then
			task.spawn(mailChest, bag, remaining)
			remaining = {}
		end
	end
	if #picked > 0 then
		Net.Fire(player, "LootPicked", picked)
		QuestEvents.fire(player, "loot", nil)
		logLoot(player, bag, picked)
		if bag.first then
			LootService.FirstPicked:Fire(player, picked)
		end
	end
	if #remaining > 0 then
		bag.items = remaining
		Net.Fire(player, "LootUpdate", bag.id, remaining)
		return false, "loot.partial"
	end
	bags[bagId] = nil
	Net.Fire(player, "LootRemove", bagId)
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
	for _, item in items do
		local def = Items.get(item.id)
		table.insert(lootItems, { uid = item.uid, classes = if def then def.classes else nil })
	end
	local assigned = PartyLoot.distribute(lootItems, candidates, rng)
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

local function onMonsterKilled(info: any, credit: { Player })
	if info.boss or info.noLoot or #credit == 0 then
		return
	end
	-- One roll per monster for the credited group (S60, ROZWOJ 6.1): the best dropBonus of the group plus Fortune
	-- under one cap (KillInfo.luck), the top damage dealer's class preference; parties share it (S18).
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
end

function LootService.Start()
	CombatService.MonsterKilled:Connect(onMonsterKilled)
	Net.Handle("PickupLoot", function(player: Player, bagId: string)
		return LootService.Pickup(player, bagId, false)
	end)

	-- Bags belong to the character that earned them: switching characters or leaving drops them.
	-- Audit lochy-R01 (P3): a boss chest goes by mail instead.
	local function dropBagsOf(player: Player)
		for id, bag in table.clone(bags) do
			if bag.owner == player then
				if bag.chest then
					sendChest(bag)
				else
					bags[id] = nil
				end
			end
		end
	end
	CharacterService.CharacterLeaving:Connect(dropBagsOf)
	Players.PlayerRemoving:Connect(dropBagsOf)

	-- "Auto-loot" gamepass: bags within Products.AUTO_LOOT_RANGE studs are picked up on their own
	-- (as much as fits; a full backpack leaves the rest in the bag).
	task.spawn(function()
		while true do
			task.wait(0.5)
			for _, bag in table.clone(bags) do
				local owner = bag.owner
				-- a boss chest is opened by hand (audit lochy-R01 P1; never lost: it goes by mail)
				if not bag.chest and owner.Parent and MonetizationService.HasPass(owner, "autoLoot") then
					local root = owner.Character and owner.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
					local retryAt = (bag :: any).autoRetryAt or 0
					if
						root
						and os.clock() >= retryAt
						and (root.Position - bag.position).Magnitude <= Products.AUTO_LOOT_RANGE
					then
						-- Only what the loot filter lets Auto-loot take; the rest waits in the bag.
						local _, err = LootService.Pickup(owner, bag.id, true, function(item)
							return decision(owner, item) == "pickup"
						end)
						if err == "loot.partial" then
							(bag :: any).autoRetryAt = os.clock() + 5 -- full backpack: do not spam
						end
					end
				end
			end
		end
	end)

	task.spawn(function()
		while true do
			task.wait(5)
			local now = os.clock()
			for id, bag in table.clone(bags) do
				if now >= bag.expiresAt and bag.chest then
					sendChest(bag) -- audit lochy-R01 (P3)
				elseif now >= bag.expiresAt then
					bags[id] = nil
					if bag.owner.Parent then
						Net.Fire(bag.owner, "LootRemove", id)
					end
				end
			end
		end
	end)
end

return LootService
