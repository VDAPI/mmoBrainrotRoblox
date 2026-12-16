--!strict
-- 1-on-1 trade (DESIGN §18, S10). A player invites another within Config.TradeRange studs (both alive, not
-- in combat, not trading). Each side puts up to 12 unbound items and gold on the table; every change resets
-- both acceptances. When both accept, a 3 s countdown starts and then both must press Confirm. The exchange
-- itself is Logic/Trade.exchange on copies of both backpacks — all checks first, then both backpacks and
-- gold are swapped in without yielding, then both profiles are saved. Walking away, dying, leaving or
-- closing the window cancels. While a trade is open, items cannot leave the backpack (InventoryService
-- trade lock). State branch `trade` = { partner, mine = { items, gold, accepted, confirmed }, theirs = …,
-- phase = "edit" | "countdown" | "confirm", confirmAt }.
-- Audit 2026-12-15 (audyt-spolecznosc, handel; owner: from level 5, no tax, the last 20 trades, one setting):
--   * both sides need Config.Trade.minLevel; the target's account.settings.tradeFrom (all / friends and guild / none)
--     and 60 s after a refusal (Config.Trade.declineCooldown) stop an invitation; a partner still loading says so,
--   * a part of a stack goes on the table (TradeAddItem's count; the count is stored, so loot stacked onto the same
--     stack does not change the offer),
--   * acceptances reset only when an offer really changes (its items, counts, gold; an item that got bound or
--     padlocked leaves the table) or the exchange stops fitting, not on every backpack change,
--   * each side remembers the partner's offer from its last "Accept": `theirs` carries what changed since then
--     (fresh uids, the items taken off, the gold of then; Logic/Trade.diff), and after a change the countdown is
--     Config.Trade.changedDelay,
--   * a finished trade writes one record with a shared id into both characters (`character.trades`, newest first,
--     Config.Trade.historyMax; the uids that moved, so a duplicate after a crash between the two saves can be found)
--     and into the staff's DataStore Config.Trade.logStore.

local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Config = require(Shared.Config)
local Log = require(Shared.Util.Log)
local PaidGold = require(Shared.Logic.PaidGold)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Social = require(Shared.Logic.Social)
local Trade = require(Shared.Logic.Trade)
local Ignores = require(script.Parent.Parent.Social.Ignores) -- S133
local UseGuards = require(script.Parent.Parent.UseGuards) -- S150
local Types = require(Shared.Types)

local log = Log.new("TradeService")

local TradeService = {
	Name = "TradeService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ResourceService",
		"InventoryService",
		"DataService",
		"PlayerPolicyService",
	},
}

type ItemInstance = Types.ItemInstance

type Offer = {
	uids: { string },
	counts: { [string]: number }, -- uid -> how many of that stack go (stored when it is put on the table)
	gold: number,
	accepted: boolean,
	confirmed: boolean,
	items: { ItemInstance }, -- the offer as last published (copies, `n` = the count on the table)
	mark: string?, -- a fingerprint of `items` and `gold`: a different one means the offer changed
	seen: Trade.Snapshot?, -- the partner's offer when this side last accepted (Logic/Trade.diff)
}

type Session = {
	a: Player,
	b: Player?, -- nil = preview (admin /tradetest)
	offers: { [Player]: Offer },
	phase: "edit" | "countdown" | "confirm",
	confirmAt: number?,
	token: number,
	slow: boolean, -- an offer changed after an acceptance: the countdown is Config.Trade.changedDelay
}

local PlayerStateService: any
local CharacterService: any
local ResourceService: any
local InventoryService: any
local DataService: any
local PlayerPolicyService: any

local sessions: { [Player]: Session } = {}
local invites: { [Player]: { from: Player, expiresAt: number } } = {}
-- "<target userId>:<inviter userId>" -> os.clock() until the inviter may ask the same player again (after a refusal)
local declines: { [string]: number } = {}

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function nameOf(player: Player): string
	local char = character(player)
	return if char then char.name else player.DisplayName
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function close(player: Player): boolean
	return rootOf(player) ~= nil
end

local function inRange(a: Player, b: Player): boolean
	local ra, rb = rootOf(a), rootOf(b)
	return ra ~= nil and rb ~= nil and (ra.Position - rb.Position).Magnitude <= Config.TradeRange
end

local function partnerOf(session: Session, player: Player): Player?
	return if session.a == player then session.b else session.a
end

local function playersOf(session: Session): { Player }
	local players: { Player } = { session.a }
	if session.b then
		table.insert(players, session.b)
	end
	return players
end

-- Brings an offer up to date with its owner's backpack: drops uids that left it or can no longer be offered (bound,
-- padlocked), clamps the counts to the stacks, stores the copies in `offer.items`. Returns whether the offer changed
-- since the last refresh (its fingerprint).
local function refresh(player: Player, offer: Offer): boolean
	local char = character(player)
	local list: { ItemInstance } = {}
	local kept: { string } = {}
	local counts: { [string]: number } = {}
	local parts: { string } = {}
	if char then
		for _, uid in offer.uids do
			for _, item in char.inventory do
				if item.uid == uid then
					if Trade.canOffer(item) then
						local copy = table.clone(item)
						copy.n = Trade.countOf(item, offer.counts[uid])
						table.insert(list, copy)
						table.insert(kept, uid)
						counts[uid] = copy.n
						table.insert(parts, `{uid}:{copy.n}:{copy.up}:{copy.id}`)
					end
					break
				end
			end
		end
	end
	offer.uids, offer.counts, offer.items = kept, counts, list
	local mark = `{table.concat(parts, ",")}|{offer.gold}`
	local changed = offer.mark ~= nil and offer.mark ~= mark
	offer.mark = mark
	return changed
end

local function snapshot(offer: Offer): Trade.Snapshot
	return { items = offer.items, gold = offer.gold }
end

-- The `theirs` branch for `player`: the partner's offer plus what changed since `player` last accepted.
local function theirsFor(mine: Offer, theirs: Offer): { [string]: any }
	local diff = Trade.diff(mine.seen, theirs.items, theirs.gold)
	local fresh: { string } = {}
	for uid in diff.fresh do
		table.insert(fresh, uid)
	end
	return {
		items = theirs.items,
		gold = theirs.gold,
		accepted = theirs.accepted,
		confirmed = theirs.confirmed,
		fresh = fresh,
		gone = diff.gone,
		goldWas = diff.goldWas,
		changed = diff.changed,
	}
end

local function publish(session: Session)
	for _, player in playersOf(session) do
		refresh(player, session.offers[player])
	end
	for _, player in playersOf(session) do
		local partner = partnerOf(session, player)
		local mine = session.offers[player]
		local theirs = if partner then session.offers[partner] else nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "trade" }, {
				partner = if partner then nameOf(partner) else "—",
				preview = session.b == nil,
				phase = session.phase,
				confirmAt = session.confirmAt,
				mine = {
					items = mine.items,
					gold = mine.gold,
					accepted = mine.accepted,
					confirmed = mine.confirmed,
				},
				theirs = if theirs
					then theirsFor(mine, theirs)
					else { items = {}, gold = 0, accepted = false, confirmed = false, fresh = {}, gone = {} },
			})
		end
	end
end

local function endSession(session: Session, key: string?)
	session.token += 1
	for _, player in playersOf(session) do
		sessions[player] = nil
		InventoryService.SetTradeLock(player, false)
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "trade" }, nil)
		end
		if key and player.Parent then
			Net.Fire(player, "Toast", key, nil, if key == "trade.done" then "success" else "warning")
		end
	end
end

local function resetAccepts(session: Session)
	session.phase = "edit"
	session.confirmAt = nil
	session.token += 1
	for _, offer in session.offers do
		if offer.accepted then
			session.slow = true -- a change after an acceptance: the next countdown is longer
		end
		offer.accepted = false
		offer.confirmed = false
	end
end

local function newOffer(): Offer
	return { uids = {}, counts = {}, gold = 0, accepted = false, confirmed = false, items = {} }
end

local function begin(a: Player, b: Player?)
	local session: Session = { a = a, b = b, offers = { [a] = newOffer() }, phase = "edit", token = 0, slow = false }
	if b then
		session.offers[b] = newOffer()
		sessions[b] = session
		InventoryService.SetTradeLock(b, true)
	end
	sessions[a] = session
	InventoryService.SetTradeLock(a, true)
	publish(session)
end

-- Why `player` cannot trade right now (nil = ok).
local function blocker(player: Player): string?
	local char = character(player)
	if PlayerStateService.GetPhase(player) ~= "playing" or not char then
		return "trade.error.loading"
	end
	if char.level < Config.Trade.minLevel then
		return "trade.error.level"
	end
	if ResourceService.IsDead(player) then
		return "trade.error.dead"
	end
	if ResourceService.InCombat(player) then
		return "trade.error.combat"
	end
	if sessions[player] then
		return "trade.error.busy"
	end
	return nil
end

-- Whether `target`'s "Trade from" setting lets `from` invite.
local function welcome(target: Player, from: Player): boolean
	local setting = PlayerStateService.Get(target, { "account", "settings", "tradeFrom" })
	if setting == "all" or setting == nil then
		return true
	end
	local social = PlayerStateService.Get(target, { "account", "social" })
	local friend = Social.isFriend(if type(social) == "table" then social else nil, from.UserId)
	local ct, cf = character(target), character(from)
	local guild = ct ~= nil and cf ~= nil and ct.guildId ~= nil and ct.guildId == cf.guildId
	return Trade.allowed(if type(setting) == "string" then setting else nil, friend, guild)
end

local function declineKey(target: Player, from: Player): string
	return `{target.UserId}:{from.UserId}`
end

local function request(player: Player, userId: number): (boolean, string?)
	local target = Players:GetPlayerByUserId(userId)
	if not target or target == player then
		return false, "party.error.notFound"
	end
	local why = Ignores.check(player, target) or blocker(player) or blocker(target)
	if why then
		return false, why
	end
	if not welcome(target, player) then
		return false, "trade.error.closed"
	end
	if (declines[declineKey(target, player)] or 0) > os.clock() then
		return false, "trade.error.cooldown"
	end
	if not inRange(player, target) then
		return false, "trade.error.far"
	end
	local pending = invites[target]
	if pending and pending.expiresAt > os.clock() then
		return false, "party.error.pending"
	end
	invites[target] = { from = player, expiresAt = os.clock() + Config.TradeInviteSeconds }
	Net.Fire(target, "TradeInvited", nameOf(player), Config.TradeInviteSeconds)
	return true, nil
end

local function respond(player: Player, accept: boolean): (boolean, string?)
	local pending = invites[player]
	invites[player] = nil
	if not pending or pending.expiresAt < os.clock() or pending.from.Parent == nil then
		return false, "party.error.expired"
	end
	local from = pending.from
	if not accept then
		declines[declineKey(player, from)] = os.clock() + Config.Trade.declineCooldown
		Net.Fire(from, "Toast", "trade.declined", { name = nameOf(player) }, "info")
		return true, nil
	end
	local why = blocker(player) or blocker(from)
	if why then
		return false, why
	end
	if not inRange(player, from) then
		return false, "trade.error.far"
	end
	begin(from, player)
	return true, nil
end

local function editable(player: Player): (Session?, string?)
	local session = sessions[player]
	if not session then
		return nil, "trade.error.none"
	end
	return session, nil
end

-- Puts the item at backpack `index` on the table: `count` of its stack (nil = all of it). An item already on the
-- table gets the new count.
local function addItem(player: Player, index: number, count: number?): (boolean, string?)
	local session, err = editable(player)
	if not session then
		return false, err
	end
	local item = InventoryService.Get(player, index)
	local ok, why = Trade.canOffer(item)
	if not ok or not item then
		return false, why
	end
	local offer = session.offers[player]
	local n = Trade.countOf(item, count)
	if table.find(offer.uids, item.uid) then
		if offer.counts[item.uid] == n then
			return true, nil
		end
	elseif #offer.uids >= Trade.MAX_ITEMS then
		return false, "trade.error.tooMany"
	else
		table.insert(offer.uids, item.uid)
	end
	offer.counts[item.uid] = n
	resetAccepts(session)
	publish(session)
	return true, nil
end

local function removeItem(player: Player, uid: string): (boolean, string?)
	local session, err = editable(player)
	if not session then
		return false, err
	end
	local offer = session.offers[player]
	local index = table.find(offer.uids, uid)
	if index then
		table.remove(offer.uids, index)
		offer.counts[uid] = nil
		resetAccepts(session)
		publish(session)
	end
	return true, nil
end

-- AUD-sklep (2026-12-15): gold bought in the Dragon Shop stays with a player whose PolicyService forbids trading paid
-- items (Logic/PaidGold); what the Dragon Shop sells is bound and never reaches the table.
local function paidGoldOk(player: Player, char: Types.CharacterData, amount: number): (boolean, string?)
	return PaidGold.canGive(
		amount,
		char.gold,
		char.paidGold,
		PlayerPolicyService.PaidTradingAllowed(player),
		"trade.error.paidGold"
	)
end

local function setGold(player: Player, amount: number): (boolean, string?)
	local session, err = editable(player)
	if not session then
		return false, err
	end
	local char = character(player)
	if not char or amount ~= amount or amount < 0 then
		return false, "trade.error.gold"
	end
	if amount > char.gold then
		publish(session) -- the window's field goes back to the gold on the table
		return false, "trade.error.gold"
	end
	local offer = session.offers[player]
	if offer.gold == math.floor(amount) then
		return true, nil
	end
	local free, why = paidGoldOk(player, char, math.floor(amount))
	if not free then
		return false, why
	end
	offer.gold = math.floor(amount)
	resetAccepts(session)
	publish(session)
	return true, nil
end

-- Both sides of the exchange as Logic/Trade sees them (nil when a character is missing or this is a preview).
local function sides(session: Session): (Trade.Side?, Trade.Side?)
	local a, b = session.a, session.b
	if not b then
		return nil, nil
	end
	local charA, charB = character(a), character(b)
	if not charA or not charB then
		return nil, nil
	end
	local offerA, offerB = session.offers[a], session.offers[b]
	return {
		inventory = charA.inventory,
		capacity = InventoryService.CapacityOf(charA, a),
		gold = charA.gold,
		offerUids = offerA.uids,
		offerGold = offerA.gold,
		offerCounts = offerA.counts,
	}, {
		inventory = charB.inventory,
		capacity = InventoryService.CapacityOf(charB, b),
		gold = charB.gold,
		offerUids = offerB.uids,
		offerGold = offerB.gold,
		offerCounts = offerB.counts,
	}
end

local function newUid(): string
	return HttpService:GenerateGUID(false)
end

-- The staff's copy of a finished trade (reports of scams): one key per trade id. Yields; never blocks the trade.
local function logForStaff(record: Types.TradeRecord, giver: number)
	if not DataService.HasDataStoreAccess() then
		return
	end
	local ok, err = pcall(function()
		DataStoreService:GetDataStore(Config.Trade.logStore):SetAsync(record.id, { by = giver, record = record })
	end)
	if not ok then
		log:warn("trade log %s not written: %s", record.id, tostring(err))
	end
end

local function execute(session: Session): (boolean, string?)
	local a, b = session.a, session.b
	if not b then
		return false, "trade.error.preview"
	end
	local sideA, sideB = sides(session)
	local charA, charB = character(a), character(b)
	if not sideA or not sideB or not charA or not charB then
		return false, "trade.error.changed"
	end
	local offerA, offerB = session.offers[a], session.offers[b]
	-- the purse may have changed since the gold was put up (a vendor, a gold pack)
	local freeA, whyA = paidGoldOk(a, charA, offerA.gold)
	if not freeA then
		return false, whyA
	end
	local freeB, whyB = paidGoldOk(b, charB, offerB.gold)
	if not freeB then
		return false, whyB
	end
	-- No yields from here until both sides are written.
	local result, err = Trade.exchange(sideA, sideB, newUid)
	if not result then
		return false, err
	end
	local id, at = newUid(), os.time()
	local recordA = Trade.record(id, at, nameOf(b), b.UserId, result.movedA, result.movedB, offerA.gold, offerB.gold)
	local recordB = Trade.record(id, at, nameOf(a), a.UserId, result.movedB, result.movedA, offerB.gold, offerA.gold)
	PlayerStateService.Set(a, { "character", "inventory" }, result.inventoryA)
	PlayerStateService.Set(b, { "character", "inventory" }, result.inventoryB)
	PlayerStateService.Set(a, { "character", "gold" }, result.goldA)
	PlayerStateService.Set(b, { "character", "gold" }, result.goldB)
	-- P8: the same trade id (and the uids that moved) in both profiles
	PlayerStateService.Set(
		a,
		{ "character", "trades" },
		Trade.pushHistory(charA.trades, recordA, Config.Trade.historyMax)
	)
	PlayerStateService.Set(
		b,
		{ "character", "trades" },
		Trade.pushHistory(charB.trades, recordB, Config.Trade.historyMax)
	)
	InventoryService.SyncAll(a)
	InventoryService.SyncAll(b)
	log:info(
		"trade %s %s -> %s: %d item(s) + %d gold; %s -> %s: %d item(s) + %d gold",
		id,
		a.Name,
		b.Name,
		#result.movedA,
		offerA.gold,
		b.Name,
		a.Name,
		#result.movedB,
		offerB.gold
	)
	task.spawn(DataService.Save, a)
	task.spawn(DataService.Save, b)
	task.spawn(logForStaff, recordA, a.UserId)
	-- S151: a finished trade that moved something counts for both sides (achievements)
	if #result.movedA + #result.movedB > 0 or offerA.gold + offerB.gold > 0 then
		QuestEvents.fire(a, "trade", { with = b.UserId }) -- 2026-12-15: `with` for the recently met (SocialService)
		QuestEvents.fire(b, "trade", { with = a.UserId })
	end
	return true, nil
end
local function accept(player: Player, value: boolean): (boolean, string?)
	local session, err = editable(player)
	if not session then
		return false, err
	end
	if session.phase ~= "edit" and not value then
		resetAccepts(session)
		publish(session)
		return true, nil
	end
	local offer = session.offers[player]
	local partner = partnerOf(session, player)
	if value and partner then
		-- what this side accepts: the partner's offer now (a later change is marked against it, Logic/Trade.diff)
		if refresh(partner, session.offers[partner]) then
			resetAccepts(session)
		end
		offer.seen = snapshot(session.offers[partner])
	end
	offer.accepted = value
	if value and partner and session.offers[partner].accepted then
		local delay = if session.slow then Config.Trade.changedDelay else Config.TradeConfirmDelay
		session.phase = "countdown"
		session.confirmAt = Workspace:GetServerTimeNow() + delay
		session.token += 1
		local token = session.token
		task.delay(delay, function()
			if session.token == token and session.phase == "countdown" then
				session.phase = "confirm"
				publish(session)
			end
		end)
	end
	publish(session)
	return true, nil
end

local function confirm(player: Player): (boolean, string?)
	local session, err = editable(player)
	if not session then
		return false, err
	end
	if session.phase ~= "confirm" then
		return false, "trade.error.notReady"
	end
	session.offers[player].confirmed = true
	local partner = partnerOf(session, player)
	if partner and session.offers[partner].confirmed then
		if session.b and not inRange(session.a, session.b) then
			endSession(session, "trade.cancelled")
			return false, "trade.error.far"
		end
		local ok, why = execute(session)
		if ok then
			endSession(session, "trade.done")
			return true, nil
		end
		endSession(session, "trade.cancelled")
		return false, why
	end
	publish(session)
	return true, nil
end

local function cancel(player: Player, key: string?)
	local session = sessions[player]
	if session then
		endSession(session, key)
	end
end

-- Admin /tradetest: opens the window with an empty partner side (no exchange possible).
function TradeService.Preview(player: Player): boolean
	if sessions[player] then
		return false
	end
	begin(player, nil)
	return true
end

-- The refusal texts that name a number get it from Config (audit 2026-12-15 P8: not written into the text).
local ERROR_ARGS: { [string]: () -> { [string]: any } } = {
	["trade.error.far"] = function()
		return { n = Config.TradeRange }
	end,
	["trade.error.level"] = function()
		return { level = Config.Trade.minLevel }
	end,
	["trade.error.tooMany"] = function()
		return { n = Trade.MAX_ITEMS }
	end,
}

local function withArgs(handler: (Player, ...any) -> (boolean, string?)): (Player, ...any) -> (boolean, string?, any)
	return function(player: Player, ...: any): (boolean, string?, any)
		local ok, err = handler(player, ...)
		local args = if err and ERROR_ARGS[err] then ERROR_ARGS[err]() else nil
		return ok, err, args
	end
end

function TradeService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ResourceService = registry.Get("ResourceService")
	InventoryService = registry.Get("InventoryService")
	DataService = registry.Get("DataService")
	PlayerPolicyService = registry.Get("PlayerPolicyService")
end

function TradeService.Start()
	UseGuards.register("trade", function(player: Player): boolean
		return sessions[player] ~= nil
	end, "TradeService") -- S150 Logic/UseBlocks (friendJoin: no teleport with an open trade)
	Net.Handle("TradeRequest", withArgs(request))
	Net.Handle("TradeRespond", withArgs(respond))
	Net.Handle("TradeAddItem", withArgs(addItem))
	Net.Handle("TradeRemoveItem", withArgs(removeItem))
	Net.Handle("TradeSetGold", withArgs(setGold))
	Net.Handle("TradeAccept", withArgs(accept))
	Net.Handle("TradeConfirm", withArgs(confirm))
	Net.On("TradeCancel", function(player: Player)
		cancel(player, "trade.cancelled")
	end)

	-- A backpack change while trading (S14 security pass; audit 2026-12-15 P4): the acceptances reset only when an
	-- offer changed (an offered stack shrank, an item left, got bound or padlocked) or the exchange no longer works
	-- (no room for what comes in); loot picked up beside the offer keeps them.
	InventoryService.Changed:Connect(function(player: Player)
		local session = sessions[player]
		if not session then
			return
		end
		local changed = false
		for _, p in playersOf(session) do
			if refresh(p, session.offers[p]) then
				changed = true
			end
		end
		local anyAccepted = false
		for _, offer in session.offers do
			anyAccepted = anyAccepted or offer.accepted
		end
		if not changed and anyAccepted then
			local sideA, sideB = sides(session)
			if sideA and sideB and not Trade.exchange(sideA, sideB, newUid) then
				changed = true
			end
		end
		if changed then
			resetAccepts(session)
		end
		publish(session)
	end)

	ResourceService.Died:Connect(function(player: Player)
		cancel(player, "trade.cancelled")
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		invites[player] = nil
		cancel(player, "trade.cancelled")
	end)
	Players.PlayerRemoving:Connect(function(player)
		invites[player] = nil
		cancel(player, "trade.cancelled")
		local id = tostring(player.UserId)
		for key in declines do
			local target, from = string.match(key, "^(%d+):(%d+)$")
			if target == id or from == id then
				declines[key] = nil
			end
		end
	end)

	-- Walking away cancels.
	task.spawn(function()
		while true do
			task.wait(1)
			for player, session in sessions do
				if session.a == player and session.b then
					local b = session.b :: Player
					if not close(player) or not close(b) or not inRange(player, b) then
						endSession(session, "trade.cancelledFar")
					end
				end
			end
		end
	end)
end

return TradeService
