--!strict
-- Account vault (DESIGN §5.7): 60 slots shared by all characters of the account (+60 with the "Vault"
-- gamepass; audyt-plecak2: +4 x 10 for gold, the account's gold with no fee, "Add to stacks", part of a stack; the
-- rules in Logic/Deposit). Bound items are allowed. Uses the banker NPC; contents replicate under account.deposit.items.
-- Owner 2026-12-08 (POPRAWKI1 #6): teleport stones, the everlasting ones too, go through the deposit to another
-- character of the account (an everlasting stone keeps its place and its rest, Logic/TeleportStone); the Portal Master
-- binds them on pickup, so they never trade. (2026-11-01 to 12-08 an everlasting stone could not go in.)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Config = require(Shared.Config)
local Deposit = require(Shared.Logic.Deposit)
local Inventory = require(Shared.Logic.Inventory)
local Net = require(Shared.Net)
local Types = require(Shared.Types)

local DepositService = {
	Name = "DepositService",
	Deps = { "PlayerStateService", "DataService", "InventoryService", "NpcService", "MonetizationService" },
}

local PlayerStateService: any
local DataService: any
local InventoryService: any
local NpcService: any
local MonetizationService: any

local function account(player: Player): Types.AccountData?
	return DataService.GetData(player)
end

function DepositService.Size(player: Player): number
	local data = account(player)
	return Deposit.size(if data then data.deposit.size else nil, MonetizationService.HasPass(player, "vault"))
end

local function syncSlots(player: Player, indices: { number })
	local data = account(player)
	if not data then
		return
	end
	for _, index in indices do
		local key = tostring(index)
		PlayerStateService.Set(player, { "account", "deposit", "items", key }, data.deposit.items[key])
	end
end

local function nearBanker(player: Player): boolean
	return NpcService.NearService(player, "deposit") ~= nil
end

-- The banker's checks shared by every call: no trade open (gold and items are offered there), an account and a
-- character, standing at the banker.
local function ready(player: Player, tradeCheck: boolean): (Types.AccountData?, Types.CharacterData?, string?)
	if tradeCheck and InventoryService.IsTradeLocked(player) then
		return nil, nil, "trade.error.locked"
	end
	local data = account(player)
	local char = PlayerStateService.GetCharacter(player)
	if not data or not char then
		return nil, nil, "error.wrongPhase"
	end
	if not nearBanker(player) then
		return nil, nil, "npc.error.tooFar"
	end
	return data, char, nil
end

-- Mirrors backpack slots changed in place by Logic/Deposit (one sync, one InventoryService.Changed).
local function syncInventory(player: Player, char: Types.CharacterData, indices: { number })
	local slots: { [number]: Types.ItemInstance | false } = {}
	for _, index in indices do
		slots[index] = char.inventory[tostring(index)] or false
	end
	InventoryService.SetSlots(player, slots)
end

-- audyt-plecak2: `amount` moves part of a stack (the plecak lane's "Do depozytu" menu and Shift+click use nil).
local function deposit(player: Player, invIndex: number, depIndex: number?, amount: number?): (boolean, string?)
	local data, char, err = ready(player, true)
	if not data or not char then
		return false, err
	end
	if not InventoryService.ValidTakeIndex(player, invIndex) then
		return false, "error.stale"
	end
	local fail, invChanged, depChanged = Deposit.transfer(
		char.inventory,
		invIndex,
		data.deposit.items,
		DepositService.Size(player),
		depIndex,
		amount,
		"deposit.full",
		InventoryService.NewUid
	)
	if fail then
		return false, fail
	end
	syncInventory(player, char, invChanged)
	syncSlots(player, depChanged)
	return true, nil
end

-- Items above the size (the pass lost) can still be taken out: the vault index is not checked against the size.
local function withdraw(player: Player, depIndex: number, invIndex: number?, amount: number?): (boolean, string?)
	local data, char, err = ready(player, false)
	if not data or not char then
		return false, err
	end
	local fail, depChanged, invChanged = Deposit.transfer(
		data.deposit.items,
		depIndex,
		char.inventory,
		InventoryService.CapacityOf(char, player),
		invIndex,
		amount,
		"inventory.full",
		InventoryService.NewUid
	)
	if fail then
		return false, fail
	end
	syncSlots(player, depChanged)
	syncInventory(player, char, invChanged)
	return true, nil
end

-- "Add to stacks": everything in the backpack whose item already lies in the vault goes on top of it.
local function stackAll(player: Player): (boolean, string?, number?)
	local data, char, err = ready(player, true)
	if not data or not char then
		return false, err, nil
	end
	local invChanged, depChanged, units =
		Deposit.stackAll(char.inventory, data.deposit.items, DepositService.Size(player), InventoryService.NewUid)
	if units <= 0 then
		return false,
			if #Deposit.stackTargets(char.inventory, data.deposit.items, DepositService.Size(player)) > 0
				then "deposit.full"
				else "deposit.error.noStacks",
			nil
	end
	syncInventory(player, char, invChanged)
	syncSlots(player, depChanged)
	return true, nil, units
end

-- +Config.Deposit.upgradeSlots for the character's gold (the account keeps it for every character).
local function upgrade(player: Player): (boolean, string?)
	local data, char, err = ready(player, true)
	if not data or not char then
		return false, err
	end
	local price = Deposit.nextPrice(data.deposit.size)
	if not price then
		return false, "deposit.error.maxSize"
	end
	if char.gold < price then
		return false, "shop.error.gold"
	end
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold - price
	end)
	-- the next step from the bought count, so an odd saved size never sells more than #upgradePrices steps
	local size = Config.Deposit.baseSize + (Deposit.upgrades(data.deposit.size) + 1) * Config.Deposit.upgradeSlots
	PlayerStateService.Set(player, { "account", "deposit", "size" }, math.max(size, data.deposit.size))
	Analytics.gold(player, -price, balance, "depositUpgrade")
	return true, nil
end

-- Gold between the character and the account's vault, no fee. One synchronous step (no yield between the check and
-- both writes), and the account and its characters are one profile saved together, so gold is never doubled or lost.
local function moveGold(player: Player, amount: number?, toBank: boolean): (boolean, string?)
	local data, char, err = ready(player, toBank)
	if not data or not char then
		return false, err
	end
	local fail, charGold, bankGold = Deposit.moveGold(char.gold, data.deposit.gold or 0, amount, toBank)
	if fail then
		return false, fail
	end
	PlayerStateService.Set(player, { "character", "gold" }, charGold)
	PlayerStateService.Set(player, { "account", "deposit", "gold" }, bankGold)
	return true, nil
end

local function move(player: Player, from: number, to: number): (boolean, string?)
	local data = account(player)
	if not data or not nearBanker(player) then
		return false, "npc.error.tooFar"
	end
	local changed = Inventory.move(data.deposit.items, DepositService.Size(player), from, to)
	if not changed then
		-- W28: a drag from a slot the click before already emptied is stale, not a bad request
		return false,
			if from ~= to
					and from >= 1
					and data.deposit.items[tostring(from)] == nil
				then "error.stale"
				else "error.badRequest"
	end
	syncSlots(player, changed)
	return true, nil
end

local function sort(player: Player): (boolean, string?)
	local data = account(player)
	if not data or not nearBanker(player) then
		return false, "npc.error.tooFar"
	end
	Inventory.sort(data.deposit.items, DepositService.Size(player), InventoryService.NewUid)
	PlayerStateService.Set(player, { "account", "deposit", "items" }, data.deposit.items)
	return true, nil
end

-- przedmioty/plecak (audit 2026-12-15, depozyt P1 "Wyjmij część"): `amount` units of a deposit stack into the backpack
-- (stacking there first); the rest stays in the deposit.
local function withdrawPart(player: Player, depIndex: number, amount: number): (boolean, string?)
	local data = account(player)
	if not data or not PlayerStateService.GetCharacter(player) then
		return false, "error.wrongPhase"
	end
	if not nearBanker(player) then
		return false, "npc.error.tooFar"
	end
	local key = tostring(depIndex)
	local item = data.deposit.items[key]
	if not item then
		return false, "error.stale"
	end
	if amount < 1 or amount >= item.n then
		return withdraw(player, depIndex, nil)
	end
	local part = table.clone(item)
	part.uid = InventoryService.NewUid()
	part.n = amount
	local leftover = InventoryService.AddItem(player, part)
	local moved = amount - leftover
	if moved <= 0 then
		return false, "inventory.full"
	end
	item.n -= moved
	syncSlots(player, { depIndex })
	return true, nil
end

function DepositService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	DataService = registry.Get("DataService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	MonetizationService = registry.Get("MonetizationService")
end

function DepositService.Start()
	Net.Handle("DepositItem", deposit)
	Net.Handle("WithdrawItem", withdraw)
	Net.Handle("WithdrawPart", withdrawPart)
	Net.Handle("MoveDeposit", move)
	Net.Handle("SortDeposit", sort)
	Net.Handle("DepositStackAll", stackAll)
	Net.Handle("DepositUpgrade", upgrade)
	Net.Handle("DepositGold", function(player: Player, amount: number?)
		return moveGold(player, amount, true)
	end)
	Net.Handle("WithdrawGold", function(player: Player, amount: number?)
		return moveGold(player, amount, false)
	end)
end

return DepositService
