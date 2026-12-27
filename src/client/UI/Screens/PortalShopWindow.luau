--!strict
-- S160k (owner 2026-10-21): the Portal Master's shop (Data/PortalShop): every teleport stone of the game. Logic/
-- PortalShop.canBuy (the server's own rule) says why a button is off. Buying works only at the Portal Master (the
-- window opens from his dialog and closes when the player walks away).
-- Owner 2026-12-09 ("the same interface at every trader, the goods grouped by theme"): drawn by Components/VendorShop
-- like every NPC that sells items: the stones and the everlasting stones in their own groups; a card's bar takes the
-- amount (− n + Max); shards are spent only after a question with the total. Owner 2026-12-15 (audit R01 teleporty P2):
-- two stones (Return, Travel) and their everlasting copies, a boss dungeon is a Travel place.
-- Shop audit 2026-12-15 (P4, owner): one card per stone and a switch in the bar, "By the piece / Everlasting": the
-- whole shelf shows the stones by the piece (gold, bought at once) or their everlasting copies (Dragon Shards, one at a
-- time, asks first). Shards never buy a stone by the piece any more.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Data = require(ReplicatedStorage.Shared.Data.PortalShop)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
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

-- The shelf's one group: the stones (the bar's switch shows them by the piece or everlasting).
local GROUPS = { "travel" }

-- owner 2026-10-22 (Studio: a price label wrapped): wide enough for the longest label ("Kup na stałe", "Na sztuki ›")
-- in Small with the button's padding, at every scale (tests/uifit.spec); two of them and the amount leave a phone's
-- bar its name (GearLayout.vendorBar, tests/gearlayout.spec)
local BUTTON_WIDTH = 170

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
			Lit = true,
			TooltipCtx = { merchantOpen = false, hints = false },
		})
	end
end

local function PortalShopWindow(scope: Scope, props: Props): Fusion.Child
	local shards = State.Value({ "account", "dragonShards" })
	local gold = State.Value({ "character", "gold" })
	local inventory = State.Value({ "character", "inventory" })
	local busy = scope:Value(false)
	-- the bar's switch: "gold" (stones by the piece) or "perm" (their everlasting copies)
	local mode = scope:Value("gold")

	local function wallet(): PortalShop.Wallet
		return { dragonShards = Fusion.peek(shards) or 0, gold = Fusion.peek(gold) or 0 }
	end

	local function send(entry: Data.Entry, how: string, n: number, name: string): (boolean, string?)
		busy:set(true)
		local ok, err = Net.Invoke("PortalShopBuy", entry.itemId, how, n)
		busy:set(false)
		if ok then
			Sounds.play("buy")
			local key = if how == "perm" then "portalshop.boughtPerm" else "portalshop.bought"
			Toast.push(Text.now(key, { name = name, n = n }), "success")
			return true, nil
		end
		Sounds.play("error")
		return false, Text.now(err or "error.internal")
	end

	-- gold buys at once (like any shop), the everlasting stone asks first with its price in shards
	local function buy(entry: Data.Entry, how: string, n: number, name: string)
		if Fusion.peek(busy) or Fusion.peek(props.NpcId) ~= Data.NPC then
			return
		end
		local ok, err = PortalShop.canBuy(entry, how, n, wallet())
		if not ok then
			NetCall.fail(err)
			return
		end
		if how == "gold" then
			task.spawn(function()
				local done, why = send(entry, how, n, name)
				if not done then
					Toast.push(why or Text.now("error.internal"), "error")
				end
			end)
			return
		end
		props.ShowModal({
			Title = Text.now("portalshop.permTitle"),
			Message = Text.now("portalshop.permConfirm", { name = name, price = entry.perm }),
			ConfirmText = Text.now("portalshop.buyPerm"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				return send(entry, how, 1, name)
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

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local purse = { dragonShards = use(shards) or 0, gold = use(gold) or 0 }
		local inv = use(inventory)
		local locked = use(busy) or use(props.NpcId) ~= Data.NPC
		local perm = use(mode) == "perm"
		-- the switch: the bar's first button shows the other way of buying with its price (the picked card stays, its key
		-- is the stone)
		local function switch(entry: Data.Entry): VendorShop.Action
			return {
				Text = Text.get(use, if perm then "portalshop.toPiece" else "portalshop.toPerm"),
				Variant = "secondary",
				Width = BUTTON_WIDTH,
				TextSize = Theme.TextSize.Small,
				Cost = if perm
					then { currency = "gold", amount = entry.gold }
					else { currency = "dragon", amount = entry.perm },
				Run = function()
					mode:set(if Fusion.peek(mode) == "perm" then "gold" else "perm")
				end,
			}
		end
		local out: { VendorShop.Entry } = {}
		for _, entry in Data.list do
			local itemId = if perm then entry.permId else entry.itemId
			local name = ItemText.get(use, itemId)
			local carried = count(inv, itemId)
			local how = if perm then "perm" else "gold"
			local can = PortalShop.canBuy(entry, how, 1, purse)
			table.insert(out, {
				Key = entry.itemId,
				Group = "travel",
				Name = name,
				Price = if perm
					then { currency = "dragon", amount = entry.perm }
					else { currency = "gold", amount = entry.gold },
				Icon = stoneIcon(itemId),
				Dim = not can,
				Line = VendorShop.itemLine(use, ItemRoll.makeStack(itemId, 1, `preview:{itemId}`)),
				Own = carried,
				Max = if perm then nil else Data.MAX_PIECES,
				Afford = if perm then nil else math.clamp(math.floor(purse.gold / entry.gold), 1, Data.MAX_PIECES),
				Actions = {
					switch(entry),
					{
						Text = Text.get(use, if perm then "portalshop.buyPerm" else "shop.buy"),
						Width = BUTTON_WIDTH,
						TextSize = Theme.TextSize.Small,
						Disabled = not can or locked,
						Run = function(n: number)
							buy(entry, how, if perm then 1 else n, name)
						end,
					},
				},
			})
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
			if use(props.NpcId) ~= Data.NPC then
				return Text.get(use, "portalshop.atMaster")
			end
			return Text.get(use, if use(mode) == "perm" then "portalshop.intro.perm" else "portalshop.intro.short")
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
