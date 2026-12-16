--!strict
-- Mail (DESIGN §18): parcels with gold and items for an account, optionally for one character, kept in the
-- Mail DataStore ("Mail_<userId>") for 30 days, so they reach players who are offline or on another
-- server. Senders: the auction (payments, returned items), the system (refunds) and admins (/mail).
--
-- Claiming is atomic: the parcel is removed from the mailbox in UpdateAsync first, then put into the
-- character; whatever no longer fits is mailed back as a new parcel, so nothing is lost or duplicated.
-- Claiming happens at the mailbox (the Auctioneer); the list (state branch `mail`) is visible anywhere.
-- S125: system and admin parcels may carry Dragon Shards (account) and a timed title (character, TitleService.GrantTimed);
-- the weekly ranking sends them (LeaderboardService), S128-S130 too. TitleService is taken lazily (S60 pattern).
-- S129: they may also carry Arena Tokens (character, ArenaService.AddTokens outside the weekly cap) and cosmetics earned
-- in the game (account, CosmeticService.Grant); ArenaService depends on mail and CosmeticService is taken lazily too.

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Binding = require(Shared.Logic.Binding)
local BindingData = require(Shared.Data.Binding)
local Config = require(Shared.Config)
local Inventory = require(Shared.Logic.Inventory)
local KeyStore = require(script.Parent.Parent.Market.KeyStore)
local MailboxModel = require(script.Parent.Parent.Market.MailboxModel)
local Mailboxes = require(Shared.Data.Mailboxes)
local Maps = require(Shared.Data.Maps)
local Npcs = require(Shared.Data.Npcs)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Log = require(Shared.Util.Log)
local PaidGold = require(Shared.Logic.PaidGold)
local Mail = require(Shared.Logic.Mail)
local Net = require(Shared.Net)
local Notify = require(script.Parent.Parent.Market.Notify)
local Social = require(Shared.Logic.Social)
local Types = require(Shared.Types)

local log = Log.new("MailService")

type ItemInstance = Types.ItemInstance

local MailService = {
	Name = "MailService",
	-- S133: NameService (recipient by character name) and SocialService (ignored senders)
	Deps = {
		"DataService",
		"PlayerStateService",
		"CharacterService",
		"InventoryService",
		"NpcService",
		"NameService",
		"SocialService",
		"WorldService", -- P3: the mailboxes stand on the built maps
		"PlayerPolicyService",
	},
}

export type Outgoing = {
	from: string,
	fromName: string?,
	subjectKey: string,
	args: { [string]: any }?,
	gold: number?,
	items: { ItemInstance }?,
	charId: string?,
	shards: number?, -- S125: Dragon Shards for the account (system / admin only, Logic/Mail.add)
	timedTitle: { id: string, untilTs: number }?, -- S125: a timed title for `charId`
	once: string?, -- S128: an idempotency key: sent once per mailbox, a repeated Send succeeds without a second parcel
	tokens: number?, -- S129: Arena Tokens for `charId` (system / admin only), outside the weekly cap
	cosmetics: { string }?, -- S129: cosmetics never sold (obtain), for the account (system / admin only)
	-- S133: a letter from a player (from = "player"): filtered subject and body, the sender's account and character
	subject: string?,
	body: string?,
	fromId: number?,
	fromChar: string?,
	worldBoss: Mail.WorldBossPart?, -- S149c: an absent world boss winner's EXP and pity (system only, with charId)
}

local Registry: any
local TitleService: any
local ArenaService: any
local CosmeticService: any
local DataService: any
local PlayerStateService: any
local CharacterService: any
local InventoryService: any
local NpcService: any
local NameService: any
local SocialService: any
local WorldService: any
local PlayerPolicyService: any

local store: KeyStore.KeyStore
local boxes: { [Player]: Mail.Box } = {}
local busy: { [Player]: boolean } = {}
-- audyt-spolecznosc 2026-12-15 (P4): parcels opened in the window, written to the store together a moment later
local readQueue: { [Player]: { [string]: boolean } } = {}
-- P2: the login notice about parcels near their term is shown once a session
local warned: { [Player]: boolean } = {}

-- S125: lazily (TitleService does not depend on mail; nothing here needs it at Init time).
local function titleService(): any
	if TitleService == nil and Registry then
		local ok, service = pcall(Registry.Get, "TitleService")
		TitleService = if ok then service else false
	end
	return TitleService or nil
end

-- S129: lazily as well (ArenaService lists MailService in its Deps; CosmeticService knows nothing about mail).
local function lazy(name: string, cached: any): any
	if cached == nil and Registry then
		local ok, service = pcall(Registry.Get, name)
		return if ok and service then service else false
	end
	return cached
end

local WorldBossService: any

local function worldBossService(): any
	WorldBossService = lazy("WorldBossService", WorldBossService)
	return WorldBossService or nil
end

-- P7: lazily too (GuildService mails its members).
local GuildService: any

local function guildService(): any
	GuildService = lazy("GuildService", GuildService)
	return GuildService or nil
end

local function arenaService(): any
	ArenaService = lazy("ArenaService", ArenaService)
	return ArenaService or nil
end

local function cosmeticService(): any
	CosmeticService = lazy("CosmeticService", CosmeticService)
	return CosmeticService or nil
end

-- P3 (audyt-spolecznosc 2026-12-15): the world positions of the built mailboxes (Data/Mailboxes).
local mailboxAt: { Vector3 } = {}
local MAILBOX_REACH = Npcs.INTERACT_RANGE + 4

-- Whether the player stands at a mailbox: the Auctioneer's (service "mail") or one of Data/Mailboxes.
local function atMailbox(player: Player): boolean
	if NpcService.NearService(player, "mail") then
		return true
	end
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false
	end
	for _, at in mailboxAt do
		local offset = root.Position - at
		if Vector3.new(offset.X, 0, offset.Z).Magnitude <= MAILBOX_REACH and math.abs(offset.Y) < 30 then
			return true
		end
	end
	return false
end

MailService.AtMailbox = atMailbox

-- Stands the mailboxes of Data/Mailboxes (not the NPCs') on their maps, each once its map is built. Yields per map.
local function buildMailboxes()
	local world = workspace:WaitForChild("World")
	local folder = Instance.new("Folder")
	folder.Name = "Mailboxes"
	folder.Parent = world
	for _, box in Mailboxes.built() do
		if not Maps.get(box.map) then
			continue
		end
		task.spawn(function()
			if WorldService.IsBuilding(box.map) and not WorldService.WaitBuilt(box.map, 900) then
				log:warn("map %s not built, mailbox %s placed anyway", box.map, box.id)
			end
			local feet = WorldService.FloorAt(box.map, box.x, box.z)
			MailboxModel.build(box.id, feet, 90, folder)
			table.insert(mailboxAt, feet)
		end)
	end
end

local function key(userId: number): string
	return `Mail_{userId}`
end

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

-- S134g: the class Logic/Mail.box converts a parcel's Legendary / Mythic items for: the active character's when the
-- parcel is addressed to it (or to the whole account), else nil (the item's own classes).
local function classOf(player: Player): (charId: string?) -> string?
	return function(charId: string?): string?
		local char = character(player)
		if char and (charId == nil or charId == char.id) then
			return char.class
		end
		return nil
	end
end

-- The ids of the account's characters (Logic/Mail: a parcel of a deleted character is the account's).
local function liveIds(player: Player): { [string]: boolean }?
	local data = DataService.GetData(player)
	if type(data) ~= "table" or type(data.characters) ~= "table" then
		return nil
	end
	local ids: { [string]: boolean } = {}
	for _, char in data.characters do
		if type(char) == "table" and type(char.id) == "string" then
			ids[char.id] = true
		end
	end
	return ids
end

local function publish(player: Player)
	if not PlayerStateService.HasState(player) then
		return
	end
	local char = character(player)
	local box = boxes[player]
	if not char or not box then
		PlayerStateService.Set(player, { "mail" }, nil)
		return
	end
	local list = Mail.visible(box, char.id, os.time(), liveIds(player))
	-- audyt-spolecznosc 2026-12-15: `unread` (P4, the envelope's number), `claimable` (something to collect) and
	-- `sent` (P7, letters the whole account sent today, for the compose window)
	local unread, claimable = Mail.counts(list)
	PlayerStateService.Set(player, { "mail" }, {
		list = list,
		count = #list,
		unread = unread,
		claimable = claimable,
		sent = MailService.SentToday(player),
	})
end

-- P7: the letters every character of the account sent today (one daily limit for the account).
function MailService.SentToday(player: Player): number
	local data = DataService.GetData(player)
	local counters = {}
	if type(data) == "table" and type(data.characters) == "table" then
		for _, char in data.characters do
			if type(char) == "table" then
				table.insert(counters, char.mailSent)
			end
		end
	end
	return Mail.sentToday(counters, os.time())
end

-- S149c: the world boss parts (an absent winner's EXP and pity) waiting for the active character: marked applied in
-- the store first (so no other read or server applies them again), then given (WorldBossService.ApplyPending); a part
-- of an occurrence the account was already rewarded for (account.worldBoss.last: it won on another server meanwhile)
-- takes its whole parcel away. Yields.
local function applyWorldBoss(player: Player, box: Mail.Box)
	local char = character(player)
	if not char or next(Mail.pendingWorldBoss(box, char.id)) == nil then
		return
	end
	local service = worldBossService()
	if not service then
		return
	end
	local account = PlayerStateService.Get(player, { "account" })
	local last = if account and type(account.worldBoss) == "table" then account.worldBoss.last else nil
	local taken: { Mail.WorldBossPart } = {}
	local dropped = 0
	local ok, newBox = store:update(key(player.UserId), function(current: any?)
		taken, dropped = {}, 0
		local b = Mail.box(current, classOf(player))
		for id, part in Mail.pendingWorldBoss(b, char.id) do
			if part.occ == last then
				b.parcels[id] = nil
				dropped += 1
			else
				part.applied = true
				table.insert(taken, part)
			end
		end
		if #taken == 0 and dropped == 0 then
			return nil, "none"
		end
		return b, nil
	end)
	if not ok or player.Parent ~= Players then
		return
	end
	boxes[player] = Mail.box(newBox, classOf(player))
	if dropped > 0 then
		log:info("%s: %d world boss parcel(s) dropped (rewarded elsewhere)", player.Name, dropped)
	end
	if #taken > 0 then
		if character(player) == char then
			service.ApplyPending(player, taken)
		else
			-- the character switched while the store yielded: unmark them for the next read of that character
			store:update(key(player.UserId), function(current: any?)
				local b = Mail.box(current, classOf(player))
				for _, parcel in b.parcels do
					local part = parcel.worldBoss
					if type(part) == "table" and parcel.charId == char.id then
						for _, mine in taken do
							if mine.occ == part.occ then
								part.applied = nil
							end
						end
					end
				end
				return b, nil
			end)
		end
	end
end

-- P2 (audyt-spolecznosc 2026-12-15): letters from players with gold or items past their term go back to their
-- senders (taken from the store first; a refused send puts the letter back, where it waits, as it never expires).
-- Yields.
local function bounceExpired(player: Player)
	local box = boxes[player]
	if not box then
		return
	end
	for _, id in Mail.expiredLetters(box, os.time()) do
		local taken: Mail.Parcel? = nil
		local ok, newBox = store:update(key(player.UserId), function(current: any?)
			taken = nil
			local b = Mail.box(current, classOf(player))
			local parcel = b.parcels[id]
			if not parcel or parcel.expiresAt > os.time() or not Mail.returnable(parcel) then
				return nil, "mail.error.gone"
			end
			b.parcels[id] = nil
			taken = parcel
			return b, nil
		end)
		if not ok or not taken or player.Parent ~= Players then
			continue
		end
		boxes[player] = Mail.box(newBox, classOf(player))
		local parcel = taken :: Mail.Parcel
		local sent = MailService.Send(parcel.fromId :: number, {
			from = "system",
			subjectKey = "mail.subject.expiredBack",
			gold = parcel.gold,
			items = parcel.items,
			charId = parcel.fromChar,
		})
		if sent then
			log:info("letter %s to %s went back to %d (term over)", id, player.Name, parcel.fromId or 0)
		else
			local putOk, putBox = store:update(key(player.UserId), function(current: any?)
				local b = Mail.box(current, classOf(player))
				b.parcels[parcel.id] = parcel -- back as it was (no prune, no limit: it was there a moment ago)
				return b, nil
			end)
			if putOk then
				boxes[player] = Mail.box(putBox, classOf(player))
			end
			log:warn("letter %s to %s could not go back to %d, kept", id, player.Name, parcel.fromId or 0)
		end
	end
end

-- P2: once a session, a notice when something will go back or vanish within Market.Mail.warnDays.
local function warnTerms(player: Player)
	local char = character(player)
	local box = boxes[player]
	if warned[player] or not char or not box then
		return
	end
	local now, soon = os.time(), 0
	for _, parcel in Mail.visible(box, char.id, now, liveIds(player)) do
		local kind, _, near = Mail.term(parcel, now)
		if near and kind == "returns" then
			soon += 1
		end
	end
	if soon > 0 then
		warned[player] = true
		Net.Fire(player, "Toast", "mail.warn.soon", { n = soon }, "warning")
	end
end

-- Re-reads the player's mailbox. Yields.
function MailService.Refresh(player: Player)
	local ok, value = store:get(key(player.UserId))
	if ok and player.Parent == Players then
		boxes[player] = Mail.box(value, classOf(player))
		applyWorldBoss(player, boxes[player])
		bounceExpired(player)
		publish(player)
		warnTerms(player)
	end
end

-- P4: writes the parcels opened in the window as read (one store write for a burst of clicks). Yields.
local function flushRead(player: Player)
	local ids = readQueue[player]
	readQueue[player] = nil
	local char = character(player)
	if not ids or not char or player.Parent ~= Players then
		return
	end
	local live = liveIds(player)
	local ok, newBox = store:update(key(player.UserId), function(current: any?)
		local b = Mail.box(current, classOf(player))
		local changed = false
		for id in ids do
			changed = Mail.markRead(b, id, char.id, os.time(), live) or changed
		end
		if not changed then
			return nil, "none"
		end
		return b, nil
	end)
	if ok and player.Parent == Players then
		boxes[player] = Mail.box(newBox, classOf(player))
		publish(player)
	end
end

local function markRead(player: Player, id: string)
	local char = character(player)
	local box = boxes[player]
	local parcel = box and box.parcels[id]
	if not char or not parcel or parcel.read == true then
		return
	end
	-- shown at once (the envelope drops), written a moment later with the rest of the burst
	parcel.read = true
	publish(player)
	local queue = readQueue[player]
	if queue then
		queue[id] = true
		return
	end
	readQueue[player] = { [id] = true }
	task.delay(3, flushRead, player)
end

-- Sends a parcel to an account (online or not, any server). Yields. Returns (ok, errorKey?).
function MailService.Send(userId: number, outgoing: Outgoing): (boolean, string?)
	local now = os.time()
	local parcel: Mail.Parcel = {
		id = string.gsub(HttpService:GenerateGUID(false), "-", ""),
		from = outgoing.from,
		fromName = outgoing.fromName,
		subjectKey = outgoing.subjectKey,
		args = outgoing.args,
		gold = math.max(0, math.floor(outgoing.gold or 0)),
		items = outgoing.items or {},
		createdAt = now,
		expiresAt = now + Mail.LIFETIME,
		charId = outgoing.charId,
		shards = if outgoing.shards and outgoing.shards > 0 then math.max(0, math.floor(outgoing.shards)) else nil,
		timedTitle = outgoing.timedTitle,
		once = outgoing.once,
		tokens = if outgoing.tokens and outgoing.tokens > 0 then math.floor(outgoing.tokens) else nil,
		cosmetics = if outgoing.cosmetics and #outgoing.cosmetics > 0 then outgoing.cosmetics else nil,
		subject = outgoing.subject,
		body = outgoing.body,
		fromId = outgoing.fromId,
		fromChar = outgoing.fromChar,
		worldBoss = if outgoing.from == "system" and outgoing.charId then outgoing.worldBoss else nil,
		bv = BindingData.VERSION,
	}
	local ok, _, err = store:update(key(userId), function(current: any?)
		local box = Mail.box(current)
		local added, reason = Mail.add(box, parcel, now)
		if not added then
			return nil, reason
		end
		return box, nil
	end)
	if not ok then
		log:warn(
			"parcel to %d rejected (%s): %d gold, %d items, %d shards, subject %s",
			userId,
			tostring(err),
			parcel.gold,
			#parcel.items,
			parcel.shards or 0,
			parcel.subjectKey
		)
		return false, err
	end
	-- S133: a letter from a player names its sender in the notice ("New letter from <name>"); P8 (audyt-spolecznosc
	-- 2026-12-15): any other parcel says what came (Logic/Mail.notice of its subject)
	Notify.send(
		userId,
		"mail",
		if parcel.from == "player" then { name = parcel.fromName } else { subject = parcel.subjectKey }
	)
	return true, nil
end

-- S131: readable economy reasons of the reward parcels that carry Dragon Shards (Analytics.shards); others stay
-- "mail_<from>".
local SHARD_REASONS: { [string]: string } = {
	["mail.subject.weeklyRank"] = "exp_week",
	["mail.subject.arenaSeason"] = "arena_season",
	["mail.subject.bloodMoon"] = "event_bloodmoon",
	["mail.subject.tourney"] = "event_tourney",
}

-- Puts a parcel's contents into the character; returns items that did not fit.
local function deliver(player: Player, parcel: Mail.Parcel): { ItemInstance }
	if parcel.gold > 0 then
		PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return gold + parcel.gold
		end)
	end
	-- S125: shards for the account (MonetizationService.addShards pattern) and a timed title (an expired term gives
	-- nothing; the parcel is still taken)
	local shards = parcel.shards
	if shards and shards > 0 then
		local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(n: number)
			return (n or 0) + shards
		end)
		Analytics.shards(player, shards, total, SHARD_REASONS[parcel.subjectKey] or `mail_{parcel.from}`)
	end
	local timed = parcel.timedTitle
	if timed then
		local titles = titleService()
		if titles then
			titles.GrantTimed(player, timed.id, timed.untilTs)
		end
	end
	-- S129: Arena Tokens (never counted to the weekly cap of matches) and cosmetics (an owned one gives nothing)
	local tokens = parcel.tokens
	if tokens and tokens > 0 then
		local arena = arenaService()
		if arena then
			arena.AddTokens(player, tokens, nil, { uncapped = true })
		end
	end
	if parcel.cosmetics then
		local cosmetics = cosmeticService()
		if cosmetics then
			for _, id in parcel.cosmetics do
				cosmetics.Grant(player, id)
			end
		end
	end
	local leftovers = {}
	for _, item in parcel.items do
		local rest = InventoryService.AddItem(player, item)
		if rest > 0 then
			local copy = table.clone(item)
			copy.n = rest
			table.insert(leftovers, copy)
		end
	end
	return leftovers
end

local function claim(player: Player, id: string): (boolean, string?)
	local char = character(player)
	local box = boxes[player]
	if not char or not box then
		return false, "error.wrongPhase"
	end
	local cached = box.parcels[id]
	if not cached then
		return false, "mail.error.gone"
	end
	-- S133: a letter with nothing to take (text only) is read and thrown away anywhere
	if not Mail.isEmpty(cached) and not atMailbox(player) then
		return false, "mail.error.tooFar"
	end
	if
		#cached.items > 0
		and not Inventory.canFit(char.inventory, InventoryService.CapacityOf(char, player), cached.items)
	then
		return false, "inventory.full"
	end
	local taken: Mail.Parcel? = nil
	local live = liveIds(player)
	local ok, newBox, err = store:update(key(player.UserId), function(current: any?)
		local b = Mail.box(current, classOf(player))
		taken = Mail.take(b, id, char.id, os.time(), live)
		if not taken then
			return nil, "mail.error.gone"
		end
		return b, nil
	end)
	if not ok or not taken then
		MailService.Refresh(player)
		return false, err
	end
	boxes[player] = Mail.box(newBox, classOf(player))
	local parcel = taken :: Mail.Parcel
	if (parcel.bv or 0) < BindingData.VERSION then
		Binding.migrateAll(parcel.items) -- owner 2026-10-31: sent under the old rules (a bound potion comes free)
	end
	-- The character may have switched while the store yielded: deliver to whoever is active, else re-mail (S125: the
	-- shards and the title go back in the same parcel).
	local same = character(player) == char
	local leftovers = if same then deliver(player, parcel) else parcel.items
	local missedGold = if same then 0 else parcel.gold
	local missedShards = if same then nil else parcel.shards
	local missedTitle = if same then nil else parcel.timedTitle
	local missedTokens = if same then nil else parcel.tokens
	local missedCosmetics = if same then nil else parcel.cosmetics
	if
		#leftovers > 0
		or missedGold > 0
		or (missedShards or 0) > 0
		or missedTitle ~= nil
		or (missedTokens or 0) > 0
		or missedCosmetics ~= nil
	then
		MailService.Send(player.UserId, {
			from = "system",
			subjectKey = "mail.subject.returned",
			gold = missedGold,
			items = leftovers,
			charId = char.id,
			shards = missedShards,
			timedTitle = missedTitle,
			tokens = missedTokens,
			cosmetics = missedCosmetics,
		})
	end
	DataService.Save(player)
	publish(player)
	log:info(
		"%s claimed parcel %s (%d gold, %d items, %d shards)",
		player.Name,
		id,
		parcel.gold,
		#parcel.items,
		parcel.shards or 0
	)
	return true, nil
end

local function withLock(player: Player, fn: () -> (boolean, string?)): (boolean, string?)
	if busy[player] then
		return false, "error.busy"
	end
	busy[player] = true
	local ok, result, err = pcall(fn)
	busy[player] = nil
	if not ok then
		log:error("mail request failed for %s: %s", player.Name, tostring(result))
		return false, "error.internal"
	end
	return result, err
end

local function claimAll(player: Player): (boolean, string?, number?)
	local char = character(player)
	local box = boxes[player]
	if not char or not box then
		return false, "error.wrongPhase"
	end
	local claimed = 0
	local lastErr: string? = nil
	for _, parcel in Mail.visible(box, char.id, os.time(), liveIds(player)) do
		-- 2026-12-15: "take all" takes only parcels with something in them; a text-only letter stays until it is read
		-- audyt-spolecznosc 2026-12-15: nor a letter from a player (its gold or items may be sent back instead)
		if Mail.isEmpty(parcel) or parcel.from == "player" then
			continue
		end
		local ok, err = claim(player, parcel.id)
		if ok then
			claimed += 1
		else
			lastErr = err
			if err ~= "mail.error.gone" then
				break
			end
		end
	end
	if claimed == 0 then
		return false, lastErr or "mail.error.empty"
	end
	return true, nil, claimed
end

-- S133: letters between players ---------------------------------------------------------------------------------

-- The Roblox filter for text from `fromId` to `toId` (private context): the recipient's own view when they are on this
-- server, else the broadcast version (the strictest). Yields. Returns the filtered text or nil when the filter failed.
local function filterText(text: string, fromId: number, toId: number): string?
	if text == "" then
		return ""
	end
	local ok, result = pcall(function(): string
		local filtered = TextService:FilterStringAsync(text, fromId, Enum.TextFilterContext.PrivateChat)
		if Players:GetPlayerByUserId(toId) then
			return filtered:GetNonChatStringForUserAsync(toId)
		end
		return filtered:GetNonChatStringForBroadcastAsync()
	end)
	if not ok then
		log:warn("text filter failed for a letter from %d: %s", fromId, tostring(result))
		return nil
	end
	return result
end

local function isWhole(value: any, min: number, max: number): boolean
	return type(value) == "number" and value == math.floor(value) and value >= min and value <= max
end

-- Backpack slots of the letter's items, checked: distinct, takeable, mailable. Returns (uids by slot?, errorKey?).
local function letterItems(player: Player, slots: { number }): ({ [number]: string }?, string?)
	local uids: { [number]: string } = {}
	for _, slot in slots do
		if uids[slot] or not InventoryService.ValidTakeIndex(player, slot) then
			return nil, "error.badRequest"
		end
		local item = InventoryService.Get(player, slot)
		local ok, err = Social.mailableItem(item)
		if not ok or not item then
			return nil, err
		end
		uids[slot] = item.uid
	end
	return uids, nil
end

-- Sends a letter to a character by name. Order: checks, recipient (NameService), ignore, filter (all yield), checks
-- again, then gold, postage and items leave the character before the parcel is written; a failed write gives them
-- back. Returns (ok, errorKey?).
-- AUD-sklep (2026-12-15): gold bought in the Dragon Shop goes to another account only where PolicyService allows
-- trading paid items (Logic/PaidGold); the own account's other characters may always get it.
local function paidGoldOk(player: Player, char: Types.CharacterData, gold: number, userId: number): (boolean, string?)
	if userId == player.UserId then
		return true, nil
	end
	return PaidGold.canGive(
		gold,
		char.gold,
		char.paidGold,
		PlayerPolicyService.PaidTradingAllowed(player),
		"mail.error.paidGold"
	)
end

local function sendLetter(player: Player, letter: any): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local rules = Config.PlayerMail
	if
		type(letter) ~= "table"
		or type(letter.to) ~= "string"
		or #letter.to > 64
		or type(letter.subject) ~= "string"
		or #letter.subject > rules.subjectMax * 4
		or type(letter.body) ~= "string"
		or #letter.body > rules.bodyMax * 4
		or not isWhole(letter.gold, 0, 1e12)
		or type(letter.items) ~= "table"
		or #letter.items > rules.maxItems
	then
		return false, "error.badRequest"
	end
	local slots: { number } = {}
	for i, slot in letter.items do
		if i ~= #slots + 1 or not isWhole(slot, 1, 10000) then
			return false, "error.badRequest"
		end
		table.insert(slots, slot)
	end
	local to: string = letter.to
	local gold: number = letter.gold
	local subject = Social.cleanText(letter.subject, false)
	local body = Social.cleanText(letter.body, true)
	if char.level < rules.minLevel then
		return false, "mail.error.level"
	end
	local valid, invalid = Social.validateLetter({ subject = subject, body = body, gold = gold, itemCount = #slots })
	if not valid then
		return false, invalid
	end
	-- P7 (audyt-spolecznosc 2026-12-15): one daily limit for the whole account
	if MailService.SentToday(player) >= rules.perDay then
		return false, "mail.error.dailyLimit"
	end
	if Social.needsMailbox(gold, #slots) and not atMailbox(player) then
		return false, "mail.error.sendAtMailbox"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "mail.error.trading"
	end
	local fee = Mail.postage(char.level, #slots) -- P7: grows with the level
	if char.gold < gold + fee then
		return false, "mail.error.gold"
	end
	local uids, itemErr = letterItems(player, slots)
	if not uids then
		return false, itemErr
	end

	-- Recipient, ignore and filter (yields)
	local found, userId, charId = NameService.Lookup(to)
	if not found then
		return false, "mail.error.store"
	end
	if not userId or not charId then
		return false, "mail.error.noRecipient"
	end
	if userId == player.UserId and charId == char.id then
		return false, "mail.error.self"
	end
	-- P7: a stranger (not a friend, not a guild mate, not the own account) only from Config.PlayerMail.strangerLevel
	local social = PlayerStateService.Get(player, { "account", "social" })
	local guilds = guildService()
	local guild = if guilds then guilds.Data(player) else nil
	local known = userId == player.UserId
		or (type(social) == "table" and type(social.friends) == "table" and social.friends[tostring(userId)] ~= nil)
		or (guild ~= nil and guild.members[charId] ~= nil)
	local mayWrite, strangerErr = Mail.mayWrite(char.level, known)
	if not mayWrite then
		return false, strangerErr
	end
	local paidOk, paidErr = paidGoldOk(player, char, gold, userId)
	if not paidOk then
		return false, paidErr
	end
	if SocialService.IgnoresUser(player, userId) then
		return false, "social.error.youIgnore"
	end
	local readOk, ignored = SocialService.Ignores(userId, player.UserId)
	if not readOk then
		return false, "mail.error.store"
	end
	if ignored then
		return false, "mail.error.unavailable"
	end
	local cleanSubject = filterText(subject, player.UserId, userId)
	local cleanBody = filterText(body, player.UserId, userId)
	if cleanSubject == nil or cleanBody == nil then
		return false, "mail.error.filter"
	end

	-- The world may have moved while we waited: same character, same items, enough gold.
	if character(player) ~= char or player.Parent ~= Players then
		return false, "error.wrongPhase"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "mail.error.trading"
	end
	if char.gold < gold + fee then
		return false, "mail.error.gold"
	end
	local stillOk, stillErr = paidGoldOk(player, char, gold, userId)
	if not stillOk then
		return false, stillErr
	end
	for slot, uid in uids do
		local item = InventoryService.Get(player, slot)
		if not item or item.uid ~= uid or not Social.mailableItem(item) then
			return false, "mail.error.changed"
		end
	end

	-- Take first, then write; a failed write gives everything back.
	local items: { ItemInstance } = {}
	for _, slot in slots do
		local item = InventoryService.Get(player, slot) :: ItemInstance
		table.insert(items, table.clone(item))
		InventoryService.SetSlot(player, slot, nil)
	end
	PlayerStateService.Update(player, { "character", "gold" }, function(g: number)
		return g - gold - fee
	end)
	local sent, err = MailService.Send(userId, {
		from = "player",
		fromName = char.name,
		fromId = player.UserId,
		fromChar = char.id,
		subjectKey = "mail.player.subject",
		args = { name = char.name },
		subject = cleanSubject,
		body = cleanBody,
		gold = gold,
		items = items,
		charId = charId,
	})
	if not sent then
		PlayerStateService.Update(player, { "character", "gold" }, function(g: number)
			return g + gold + fee
		end)
		local back: { ItemInstance } = {}
		for _, item in items do
			local rest = InventoryService.AddItem(player, item)
			if rest > 0 then
				local copy = table.clone(item)
				copy.n = rest
				table.insert(back, copy)
			end
		end
		if #back > 0 then
			MailService.Send(player.UserId, {
				from = "system",
				subjectKey = "mail.subject.returned",
				items = back,
				charId = char.id,
			})
		end
		return false, if err == "mail.error.full" then "mail.error.recipientFull" else (err or "mail.error.store")
	end
	PlayerStateService.Set(player, { "character", "mailSent" }, Social.countSent(char.mailSent, os.time()))
	QuestEvents.fire(player, "mail", nil) -- S151: a letter to a player (achievements)
	DataService.Save(player)
	publish(player) -- the account's letters today
	log:info("%s sent a letter to %s (%d): %d gold, %d items, fee %d", player.Name, to, userId, gold, #items, fee)
	return true, nil
end

-- Sends a letter from a player with gold or items back to its sender (no postage). Yields. Returns (ok, errorKey?).
local function sendBack(player: Player, id: string): (boolean, string?)
	local char = character(player)
	local box = boxes[player]
	if not char or not box then
		return false, "error.wrongPhase"
	end
	local cached = box.parcels[id]
	if not cached then
		return false, "mail.error.gone"
	end
	if not Mail.returnable(cached) then
		return false, "mail.error.notReturnable"
	end
	local taken: Mail.Parcel? = nil
	local live = liveIds(player)
	local ok, newBox, err = store:update(key(player.UserId), function(current: any?)
		local b = Mail.box(current, classOf(player))
		local parcel = b.parcels[id]
		if not parcel or not Mail.returnable(parcel) then
			return nil, "mail.error.gone"
		end
		taken = Mail.take(b, id, char.id, os.time(), live)
		if not taken then
			return nil, "mail.error.gone"
		end
		return b, nil
	end)
	if not ok or not taken then
		MailService.Refresh(player)
		return false, err
	end
	boxes[player] = Mail.box(newBox, classOf(player))
	local parcel = taken :: Mail.Parcel
	local sent = MailService.Send(parcel.fromId :: number, {
		from = "system",
		subjectKey = "mail.subject.bounced",
		args = { name = char.name },
		gold = parcel.gold,
		items = parcel.items,
		charId = parcel.fromChar,
	})
	if not sent then
		-- the sender's mailbox refused it: the letter goes back where it was
		store:update(key(player.UserId), function(current: any?)
			local b = Mail.box(current, classOf(player))
			local added, reason = Mail.add(b, parcel, os.time())
			if not added then
				return nil, reason
			end
			return b, nil
		end)
		MailService.Refresh(player)
		return false, "mail.error.returnFailed"
	end
	publish(player)
	return true, nil
end

function MailService.Init(registry)
	Registry = registry
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	NameService = registry.Get("NameService")
	SocialService = registry.Get("SocialService")
	WorldService = registry.Get("WorldService")
	PlayerPolicyService = registry.Get("PlayerPolicyService")
	store = KeyStore.new(Config.MailStoreName, DataService.HasDataStoreAccess)
end

function MailService.Start()
	task.spawn(Notify.start)
	if ServerMode.isWorld() then
		task.spawn(buildMailboxes) -- P3: no mailboxes on arena / tournament servers
	end
	Notify.on("mail", function(player: Player, args: { [string]: any })
		if character(player) then
			MailService.Refresh(player)
			-- S133: a letter from a player names its sender; P8: anything else says what came
			if type(args) == "table" and type(args.name) == "string" then
				Net.Fire(player, "Toast", "mail.arrivedFrom", { name = args.name }, "info")
			else
				local subject = if type(args) == "table" and type(args.subject) == "string" then args.subject else ""
				Net.Fire(player, "Toast", Mail.notice(subject), nil, "info")
			end
		end
	end)
	-- S133: letters between players and sending one back
	Net.Handle("MailSend", function(player: Player, letter: any)
		return withLock(player, function()
			return sendLetter(player, letter)
		end)
	end)
	Net.Handle("MailReturn", function(player: Player, id: string)
		return withLock(player, function()
			return sendBack(player, id)
		end)
	end)

	-- audyt-spolecznosc 2026-12-15: P4 read marks and P7 reports
	Net.On("MailRead", function(player: Player, id: string)
		markRead(player, id)
	end)
	Net.Handle("MailReport", function(player: Player, id: string)
		local box = boxes[player]
		local parcel = box and box.parcels[id]
		if not parcel or parcel.from ~= "player" then
			return false, "mail.error.gone"
		end
		log:warn(
			"REPORT by %s (%d): letter %s from %s (%s, char %s): %q / %q",
			player.Name,
			player.UserId,
			id,
			tostring(parcel.fromName),
			tostring(parcel.fromId),
			tostring(parcel.fromChar),
			parcel.subject or "",
			parcel.body or ""
		)
		Analytics.custom(player, "MailReport", 1)
		return true, nil
	end)
	Net.Handle("MailClaim", function(player: Player, id: string)
		return withLock(player, function()
			return claim(player, id)
		end)
	end)
	Net.Handle("MailClaimAll", function(player: Player)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, err, count = pcall(claimAll, player)
		busy[player] = nil
		if not ok then
			log:error("claim all failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, err, count
	end)
	Net.Handle("MailRefresh", function(player: Player)
		MailService.Refresh(player)
		return true, nil
	end)

	CharacterService.CharacterEntered:Connect(function(player: Player)
		task.spawn(MailService.Refresh, player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "mail" }, nil)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		boxes[player] = nil
		busy[player] = nil
		readQueue[player] = nil
		warned[player] = nil
	end)
end

return MailService
