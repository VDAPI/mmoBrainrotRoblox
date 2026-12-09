--!strict
-- S160k (owner 2026-10-21): the Portal Master's shop (Data/PortalShop): every teleport stone of the game. Logic/
-- PortalShop.canBuy (the server's own rule) says why a button is off. Buying works only at the Portal Master (the
-- window opens from his dialog and closes when the player walks away).
-- Owner 2026-12-08 (POPRAWKI1 #6): three ways to buy: for gold and for Dragon Shards (the price of one on the button,
-- the amount picked by the player), and for good for shards (asks first). No free copy for another character: an
-- everlasting stone moves to another character through the deposit.
-- Owner 2026-12-09 ("the same interface at every trader, the goods grouped by theme"): drawn by Components/VendorShop
-- like every NPC that sells items: travel stones, dungeon stones and the everlasting stones in their own groups; a
-- card's bar takes the amount (− n + Max); shards are spent only after a question with the total.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Data = require(ReplicatedStorage.Shared.Data.PortalShop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local PortalShop = require(ReplicatedStorage.Shared.Logic.PortalShop)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	ShowModal: (spec: Modal.Spec) -> (),
}

-- The shelf's groups in their order: stones that take the player somewhere, stones to a dungeon's door, the
-- everlasting copies of both.
local GROUPS = { "travel", "dungeon", "perm" }

local function groupOf(entry: Data.Entry): string
	return if string.sub(entry.itemId, 1, 13) == "stone_dungeon" then "dungeon" else "travel"
end

local function count(inv: any, itemId: string): number
	local n = 0
	for _, item in inv or {} do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

-- The card's icon: the stone's item slot (its tooltip: what it is and where it leads).
local function stoneIcon(itemId: string): (s: Scope, size: number) -> Instance
	return function(s: Scope, size: number): Instance
		return ItemSlot(s, {
			SlotId = `view:portalshop:{itemId}`,
			Item = ItemRoll.makeStack(itemId, 1, `preview:{itemId}`),
			Size = size,
			TooltipCtx = { merchantOpen = false, hints = false },
		})
	end
end

local function PortalShopWindow(scope: Scope, props: Props): Fusion.Child
	local shards = State.Value({ "account", "dragonShards" })
	local gold = State.Value({ "character", "gold" })
	local inventory = State.Value({ "character", "inventory" })
	local busy = scope:Value(false)

	local function wallet(): PortalShop.Wallet
		return { dragonShards = Fusion.peek(shards) or 0, gold = Fusion.peek(gold) or 0 }
	end

	local function send(entry: Data.Entry, mode: string, n: number, name: string): (boolean, string?)
		busy:set(true)
		local ok, err = Net.Invoke("PortalShopBuy", entry.itemId, mode, n)
		busy:set(false)
		if ok then
			Sounds.play("levelUp")
			local key = if mode == "perm" then "portalshop.boughtPerm" else "portalshop.bought"
			Toast.push(Text.now(key, { name = name, n = n }), "success")
			return true, nil
		end
		Sounds.play("error")
		return false, Text.now(err or "error.internal")
	end

	-- gold buys at once (like any shop), Dragon Shards and the everlasting stone ask first with the total
	local function buy(entry: Data.Entry, mode: string, n: number, name: string)
		if Fusion.peek(busy) or Fusion.peek(props.NpcId) ~= Data.NPC then
			return
		end
		local ok, err = PortalShop.canBuy(entry, mode, n, wallet())
		if not ok then
			Sounds.play("error")
			Toast.push(Text.now(err or "error.internal"), "error")
			return
		end
		if mode == "gold" then
			task.spawn(function()
				local done, why = send(entry, mode, n, name)
				if not done then
					Toast.push(why or Text.now("error.internal"), "error")
				end
			end)
			return
		end
		local perm = mode == "perm"
		props.ShowModal({
			Title = Text.now(if perm then "portalshop.permTitle" else "portalshop.shardsTitle"),
			Message = if perm
				then Text.now("portalshop.permConfirm", { name = name, price = entry.perm })
				else Text.now(
					"portalshop.amountShards",
					{ name = name, n = n, price = PortalShop.price(entry, mode, n) or 0 }
				),
			ConfirmText = Text.now(if perm then "portalshop.buyPerm" else "shop.buy"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				return send(entry, mode, n, name)
			end,
		})
	end

	local groups = scope:Computed(function(use): { VendorShop.Group }
		local out: { VendorShop.Group } = {}
		for _, group in GROUPS do
			table.insert(out, { Id = group, Title = Text.get(use, `portalshop.group.{group}`) })
		end
		return out
	end)

	-- owner 2026-10-22 (Studio: "10 szt. · 100 ◆" wrapped, the ◆ alone on a second line): wide enough for the longest
	-- label ("600 złota/szt.", "Kup na stałe") in Small with the button's padding, at every scale (tests/uifit.spec);
	-- two of them and the amount leave a phone's bar its name (GearLayout.vendorBar, tests/gearlayout.spec)
	local buttonWidth = 176

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local purse = { dragonShards = use(shards) or 0, gold = use(gold) or 0 }
		local inv = use(inventory)
		local locked = use(busy) or use(props.NpcId) ~= Data.NPC
		local out: { VendorShop.Entry } = {}
		local perms: { VendorShop.Entry } = {}
		for _, entry in Data.list do
			-- the stone by the piece: gold or shards, as many as the amount
			local name = ItemText.get(use, entry.itemId)
			local carried = count(inv, entry.itemId)
			local byGold = PortalShop.canBuy(entry, "gold", 1, purse)
			local byShards = PortalShop.canBuy(entry, "piece", 1, purse)
			local afford = math.max(math.floor(purse.gold / entry.gold), math.floor(purse.dragonShards / entry.piece))
			table.insert(out, {
				Key = entry.itemId,
				Group = groupOf(entry),
				Name = name,
				Price = { currency = "gold", amount = entry.gold },
				Icon = stoneIcon(entry.itemId),
				Badge = if carried > 0 then `×{carried}` else nil,
				Dim = not byGold and not byShards,
				Note = Text.get(use, "portalshop.carry", { n = carried }),
				Max = Data.MAX_PIECES,
				Afford = math.clamp(afford, 1, Data.MAX_PIECES),
				Actions = {
					{
						Text = Text.get(use, "portalshop.buyGold", { price = entry.gold }),
						Variant = "secondary",
						Width = buttonWidth,
						TextSize = Theme.TextSize.Small,
						Disabled = not byGold or locked,
						Run = function(n: number)
							buy(entry, "gold", n, name)
						end,
					},
					{
						Text = Text.get(use, "portalshop.buyShards", { price = entry.piece }),
						Variant = "secondary",
						Width = buttonWidth,
						TextSize = Theme.TextSize.Small,
						Disabled = not byShards or locked,
						Run = function(n: number)
							buy(entry, "piece", n, name)
						end,
					},
				},
			})
			-- its everlasting copy: one at a time, for shards
			local permName = ItemText.get(use, entry.permId)
			local permCarried = count(inv, entry.permId)
			local byPerm = PortalShop.canBuy(entry, "perm", 1, purse)
			table.insert(perms, {
				Key = entry.permId,
				Group = "perm",
				Name = permName,
				Price = { currency = "dragon", amount = entry.perm },
				Icon = stoneIcon(entry.permId),
				Badge = if permCarried > 0 then `×{permCarried}` else nil,
				Dim = not byPerm,
				Note = Text.get(use, "portalshop.carry", { n = permCarried }),
				Actions = {
					{
						Text = Text.get(use, "portalshop.buyPerm"),
						Width = buttonWidth,
						TextSize = Theme.TextSize.Small,
						Disabled = not byPerm or locked,
						Run = function()
							buy(entry, "perm", 1, permName)
						end,
					},
				},
			})
		end
		for _, entry in perms do
			table.insert(out, entry)
		end
		return out
	end)

	return VendorShop.new(scope, {
		Groups = groups,
		Entries = entries,
		Wallet = scope:Computed(function(use): { VendorShop.Price }
			return {
				{ currency = "gold", amount = use(gold) or 0 },
				{ currency = "dragon", amount = use(shards) or 0 },
			}
		end),
		-- one short line (the rules of the pieces and the everlasting stone behind its "i"); away from the Portal
		-- Master: where to buy
		Line = scope:Computed(function(use): string?
			return Text.get(
				use,
				if use(props.NpcId) == Data.NPC then "portalshop.intro.short" else "portalshop.atMaster"
			)
		end),
		LineColor = scope:Computed(function(use): Color3?
			return if use(props.NpcId) == Data.NPC then nil else Theme.Paper.Warning
		end),
		Info = scope:Computed(function(use): string?
			return Text.get(use, "portalshop.intro")
		end),
	})
end

return PortalShopWindow
