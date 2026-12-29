--!strict
-- Shop window (DESIGN §9, §18): Buy, Sell (click backpack items to select, total, confirmation for Epic and better)
-- and Buy back (last 10 sold). FIX 2026-10-15 (owner): on the Sell tab the items are marked right in the backpack
-- next to the shop (DragDrop.MarkHandler / Marked: a click or tap toggles the check mark); the tab lists what is
-- marked (a click removes it), the total and "Sell marked". No second copy of the backpack in the shop any more. Gold always visible. Prices come from ItemValue.buyPrice (S31; the tooltip shows the
-- same price).
-- FIX 2026-10-14 (owner): Buy is a grid of icons grouped by kind (Logic/ShopGroups: weapons, off-hand, armour
-- pieces, jewellery, potions, ...) with a small header per group; hovering an icon (PC) or tapping it (touch) shows
-- the item tooltip with its name and stats; a click / tap picks it for the buy bar under the grid (name, price,
-- quantity with −/+/Max, "Buy"). S95: a class vendor (shop.class) lists every tier (5, 15 ... 95, ascending in each
-- group); items above the character's level show an amber "From level N" in the bar (owner 2026-12-29: bought ahead), gear
-- another class wears "Only for: ..." (the server refuses it too); the icons of both are red. Another class's
-- vendor and the dealer (no entries: no Buy tab) show who sells the player's gear, with "Guide me".
-- 2026-10-21 (owner: too many detailed descriptions): short hints; the vendor bar names the vendor, where to find them
-- is behind its "i" (shop.vendor.otherClass).
-- Review 2026-11-11: on touch the "drop here to sell" strip shows only while a backpack item is picked (the shop and
-- the backpack swap places there); otherwise the Buy list and the buy bar take its room (Logic/GearLayout.npcShop).
-- Owner 2026-12-09 ("the same interface at every trader, the goods grouped by theme"): the Buy tab is drawn by
-- Components/VendorShop like every NPC that sells items: the same cards (the price under the icon, dimmed when it
-- cannot be bought now), the same bar (the reason in red, − n + Max, "Buy") and the wallet in place of the gold line.
-- Shops 2026-12-15 (audit of the class vendors, owner accepted): a class vendor shows by default only the player's tier
-- and the next one in each group ("All tiers ▼" shows the rest, kept while the client runs); a card has its level in a
-- corner and ▲ (better than worn) or = (as good); "Buy upgrades" (n pcs · sum beside it) buys the best ▲ per slot of the shown tiers
-- in one step after one question (remote BuySet); a line with its "i" says better gear comes from loot and the Great
-- Forge; a price the player cannot pay is red (and "Buy" is off).
-- Shop audit 2026-12-15 (Logic/ShopSell): two tabs. Sell has "Sell junk ▸" (a preview: Common / Unique gear and
-- sell-only parts as tiles to untick, upgraded and once-worn gear unticked), the marked tiles and, under them, "Recently
-- sold ↶ n/20" (buy back with one button; valuable items pinned first) with the purchases of the last 5 minutes that
-- can be returned ("Return"). Every price is the coin and the number. With the window open a right-click on a backpack
-- item sells it (DragDrop); on touch the backpack's action bar carries the sale of the marked items (BackpackPanel).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Device = require(script.Parent.Parent.Device)
local DragDrop = require(script.Parent.Parent.DragDrop)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemTooltip = require(script.Parent.Parent.Components.ItemTooltip)
local ItemText = require(script.Parent.Parent.ItemText)
local ItemValue = require(ReplicatedStorage.Shared.Logic.ItemValue)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Potions = require(ReplicatedStorage.Shared.Logic.Potions)
local SelectableSlot = require(script.Parent.Parent.Components.SelectableSlot)
local ShopGroups = require(ReplicatedStorage.Shared.Logic.ShopGroups)
local ShopPrice = require(ReplicatedStorage.Shared.Logic.ShopPrice)
local ShopSell = require(ReplicatedStorage.Shared.Logic.ShopSell)
local ShopStock = require(ReplicatedStorage.Shared.Logic.ShopStock)
local Shops = require(ReplicatedStorage.Shared.Data.Shops)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local TooltipModel = require(ReplicatedStorage.Shared.Logic.TooltipModel)
local Types = require(ReplicatedStorage.Shared.Types)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)
local ViewSize = require(script.Parent.Parent.ViewSize)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
	ShowModal: (spec: any) -> (),
	-- S95: leads the player to an NPC (NavController.GuideToNpc) and closes the window
	Guide: (npcId: string) -> (),
	OpenBackpack: (() -> ())?, -- a phone: the backpack lies behind the shop (WindowManager)
}

local TRADE_ROW = 60 -- the rows of "Recently sold" (buy back, return)
local TRADE_SLOT = 48
local TRAY = 80 -- the least height of the Sell tab's tray (one row of marked items)
local TRAY_TOP = 30 -- the tray's line over its slots
local CELL, CELL_GAP = 64, 4
local GHOST_COLUMNS = 13 -- a row of the NPC window on PC (one size for all of them)
local GHOST_ROWS = 6 -- rows of slots a PC's tray shows before anything is sold (one less under "Sell junk")
local TICK = 5 -- seconds between checks whether a buyback or a refund ran out
local FEW_GOODS = 8 -- a vendor with up to this many goods shows them in one group
local SELL_RETRY = 0.3 -- S134f: pause before a rate-limited single sale is retried as one batch (seconds)
-- FIX 2026-10-14: the buy bar under the Buy list.
local BUY_BAR = GearLayout.NPC_SHOP.buyBar

-- The (Common, +0) item an entry sells: the same instance the price and the tooltip are computed from.
local function preview(entry: Shops.Entry): Types.ItemInstance
	return ItemValue.entryItem(entry)
end

local invoke = NetCall.invoke

-- Shop audit 2026-12-15 (P6): a price is the coin and the number, whole up to 99 999, then short as on the shelf.
local function goldText(use: Fusion.Use, n: number): string
	if n < 100000 then
		return Format.number(n)
	end
	return Format.short(n, Text.get(use, "format.decimal"))
end

local function goldChip(
	s: Scope,
	amount: Fusion.UsedAs<number>,
	color: Fusion.UsedAs<Color3>?,
	position: UDim2?,
	order: number?
): Instance
	return s:New("Frame")({
		Name = "Price",
		LayoutOrder = order or 0,
		Position = position,
		Size = UDim2.fromOffset(0, 24),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 4),
			}),
			CurrencyIcon(s, { Currency = "gold", Size = UDim2.fromOffset(20, 20), LayoutOrder = 1 }),
			s:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = s:Computed(function(use): string
					return goldText(use, use(amount))
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = color or Theme.Paper.Heading,
			}),
		},
	})
end

-- One row of "Recently sold": the item, its name, the price (red when there is not enough gold) and the button
-- (Buy back / Return). A pinned (valuable) entry has a brass frame.
local function tradeRow(
	s: Scope,
	use: Fusion.Use,
	order: number,
	item: Types.ItemInstance,
	price: number,
	buttonKey: string,
	affordable: boolean,
	pinned: boolean,
	run: () -> ()
): Instance
	local name = ItemText.get(use, item.id, item.up, item.el)
	return s:New("Frame")({
		Name = "Trade",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, TRADE_ROW),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.4,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			(if pinned then s:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = 1 }) else nil) :: any,
			ItemSlot(s, {
				SlotId = `view:trade:{item.uid}`,
				Item = item,
				Size = TRADE_SLOT,
				Position = UDim2.fromOffset(6, (TRADE_ROW - TRADE_SLOT) / 2),
				TooltipCtx = { hints = false, merchantOpen = false },
			}),
			s:New("TextLabel")({
				Position = UDim2.fromOffset(TRADE_SLOT + 14, 6),
				Size = UDim2.new(1, -(TRADE_SLOT + 150), 0, 24),
				BackgroundTransparency = 1,
				Text = if item.n > 1 then `{name} ×{item.n}` else name,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = ItemText.rarityName(item.rarity, "paper"),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			goldChip(
				s,
				price,
				if affordable then Theme.Paper.Heading else Theme.Paper.Danger,
				UDim2.fromOffset(TRADE_SLOT + 14, 32)
			),
			Button(s, {
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Size = UDim2.fromOffset(124, Theme.Size.MinTouch),
				Text = Text.get(use, buttonKey),
				TextSize = Theme.TextSize.Small,
				Disabled = not affordable,
				OnClick = run,
			}),
		},
	})
end

-- S87: the entry's level or the potion's (Great 45, Mighty 70), the same expression as ShopService.buy.
local function requiredLevelOf(entry: Shops.Entry): number
	return math.max(entry.level or 1, Potions.requiredLevel(Items.get(entry.item)))
end

-- What a Buy card reads of the character (the buy list follows them).
type Buyer = { level: number, classId: string, gold: number, discount: number }

-- 2026-12-15: "All tiers ▼" at a class vendor (off: the player's tier and the next one); kept while the client runs.
local showAllTiers = false

-- One entry of the Buy tab as a card (Components/VendorShop): the item's slot (its tooltip with the name, the stats
-- and the price on hover, PC, or on a tap, touch), the unit price under it (ShopPrice.unit -> ItemValue.buyPrice, S31:
-- the tooltip shows the same price, ShopService charges it); dimmed, with the reason in red on the bar, when the
-- character cannot buy it: S95 gear another class wears ("Only for: ..."; the server refuses it too) or no gold for one.
-- Owner 2026-12-29: gear for a later level can be bought; the bar says from which level it is worn.
local function buyEntry(
	use: Fusion.Use,
	npcId: string,
	shop: Shops.ShopDef,
	entry: Shops.Entry,
	group: string,
	buyer: Buyer,
	mark: ShopGroups.Mark?,
	own: number? -- how many the character carries (general goods)
): VendorShop.Entry
	local def = Items.get(entry.item)
	local key = entry.key or entry.item
	local item = preview(entry)
	local maxStack = if def then def.maxStack else 1
	local price = ShopPrice.unit(entry, buyer.level, buyer.discount, shop)
	local requiredLevel = requiredLevelOf(entry)
	local classLocked = not ShopPrice.usableBy(entry, buyer.classId)
	local levelLocked = requiredLevel > buyer.level
	local afford = if price > 0 then math.floor(buyer.gold / price) else maxStack
	local note: string? = nil
	if classLocked then
		local names = {}
		local classes: { string } = entry.classes or {}
		for _, classId in classes do
			table.insert(names, Text.get(use, `class.{classId}.name`))
		end
		note = VendorShop.red(Text.get(use, "shop.onlyFor", { classes = table.concat(names, ", ") }))
	elseif afford < 1 then
		note = VendorShop.red(Text.get(use, "shop.error.gold"))
	elseif levelLocked then
		note = VendorShop.later(Text.get(use, "shop.fromLevel", { level = requiredLevel }))
	end
	local blocked = classLocked or afford < 1
	return {
		Key = key,
		Group = group,
		Name = ItemText.get(use, entry.item, nil, entry.el),
		-- a Common name is grey: on the shelf that read as "cannot be bought"
		NameColor = if item.rarity > 1 then ItemText.rarityName(item.rarity, "paper") else nil,
		Line = VendorShop.itemLine(use, item),
		More = if Locale.has(`shop.more.{entry.item}`) then Text.get(use, `shop.more.{entry.item}`) else nil,
		Own = own,
		Price = { currency = "gold", amount = price },
		Icon = function(s: Scope, size: number): Instance
			return ItemSlot(s, {
				SlotId = `view:shop:{key}`,
				Item = item,
				Size = size,
				Lit = true,
				-- another class's shop: the line over the shelf says it once, not a strip on every card
				NoReq = classLocked,
				TooltipCtx = function(): TooltipModel.Ctx?
					return {
						shop = shop,
						shopEntry = entry,
						potionDiscount = State.Get({ "derived", "values", "potionDiscount" }) or 0,
						merchantOpen = false,
						hints = false,
					}
				end,
			})
		end,
		-- an item above the character's level has its darker tile and strip already (ItemSlot "Lv 45")
		Dim = classLocked or (afford < 1 and not levelLocked),
		Short = afford < 1,
		Badge = if mark == "up" then "▲" elseif mark == "same" then "=" else nil,
		BadgeColor = if mark == "up" then Theme.Paper.Success else Theme.Paper.TextMuted,
		Note = note,
		Max = maxStack,
		Afford = math.clamp(afford, 1, maxStack),
		Actions = {
			{
				Text = Text.get(use, "shop.buy"),
				Disabled = blocked,
				Run = function(n: number)
					task.spawn(function()
						local ok, err = Net.Invoke("Buy", npcId, key, n)
						if ok then
							Sounds.play("click")
							Toast.push(
								Text.now("shop.bought", { name = ItemText.name(entry.item, nil, entry.el), n = n }),
								"success",
								2
							)
						else
							Sounds.play("error")
							Toast.push(Text.now(err or "error.internal", { level = requiredLevel }), "error")
						end
					end)
				end,
			},
		},
	}
end

-- S95: "Gear for your class is sold by X, where." with "Guide me", at another class's vendor and at the dealer;
-- nil at the player's own vendor or without a class.
local function vendorBar(
	s: Scope,
	use: Fusion.Use,
	shopId: string,
	guide: (npcId: string) -> (),
	order: number,
	tiers: Instance?, -- another class's shop: its "All tiers ▼" stands here, so the goods start one row higher
	note: string?, -- and what the shop sells, behind the same "i"
	class: string -- the class this shop sells for
): Instance?
	local vendorId = Shops.vendorOf(State.Get({ "character", "class" }))
	local vendor = vendorId and Npcs.get(vendorId)
	if not vendorId or not vendor or vendorId == shopId then
		return nil
	end
	return s:New("Frame")({
		Name = "VendorBar",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 48),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.3,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- who sells the player's gear, where they stand behind the "i"
			s:New("Frame")({
				Position = UDim2.fromOffset(10, 0),
				Size = UDim2.new(1, -(if tiers then 170 + 188 else 170), 1, 0),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					s:New("TextLabel")({
						LayoutOrder = 1,
						Size = UDim2.new(),
						AutomaticSize = Enum.AutomaticSize.XY,
						BackgroundTransparency = 1,
						Text = Text.get(use, "shop.vendor.otherClass.short", {
							class = Text.get(use, `class.{class}.name`),
							name = Text.get(use, vendor.nameKey),
						}),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextWrapped = true,
						TextXAlignment = Enum.TextXAlignment.Left,
						[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
					}),
					InfoTip.new(s, {
						Text = Text.get(use, "shop.vendor.otherClass", {
							class = Text.get(use, `class.{class}.name`),
							name = Text.get(use, vendor.nameKey),
							where = Text.get(use, `npc.{vendorId}.where`),
						}) .. (if note then `\n\n{note}` else ""),
						LayoutOrder = 2,
					}),
				},
			}),
			tiers :: any,
			Button(s, {
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -6, 0.5, 0),
				Size = UDim2.fromOffset(150, 40),
				Text = Text.get(use, "shop.vendor.guide"),
				TextSize = Theme.TextSize.Small,
				OnClick = function()
					guide(vendorId)
				end,
			}),
		},
	})
end

local function ShopWindow(scope: Scope, props: Props): Fusion.Child
	local openNpc = Fusion.peek(props.NpcId)
	local openNpcDef = openNpc and Npcs.get(openNpc)
	local openShop = openNpcDef and openNpcDef.shop and Shops.get(openNpcDef.shop)
	-- S95: the dealer sells nothing: no Buy tab, the window opens on Sell.
	local canBuy = not openShop or #openShop.entries > 0
	local tab = scope:Value(if canBuy then "buy" else "sell")
	local inventory = State.Value({ "character", "inventory" })
	local gold = State.Value({ "character", "gold" })
	local buyback = State.Value({ "character", "buyback" })
	local bought = State.Value({ "character", "bought" })
	-- the time "Recently sold" was last filtered at: moved on only when an entry ran out (no rebuild every tick)
	local now = scope:Value(os.time())
	-- the week of a weekly stock (Logic/ShopStock): an open window follows the change on Monday
	local week = scope:Value(Time.weekNumber(Clock.now()))
	local function liveCount(at: number): number
		return #ShopSell.live(Fusion.peek(buyback) or {}, at, Shops.BUYBACK_SECONDS)
			+ #ShopSell.live(Fusion.peek(bought) or {}, at, Shops.REFUND_SECONDS)
	end
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(TICK)
			local at = os.time()
			if alive and liveCount(at) ~= liveCount(Fusion.peek(now)) then
				now:set(at)
			end
			local current = Time.weekNumber(Clock.now())
			if alive and current ~= Fusion.peek(week) then
				week:set(current)
			end
		end
	end)
	-- the "Sell junk" preview is open (its tiles join the marked ones)
	local junkOpen = scope:Value(false)
	-- FIX 2026-10-15: the marks live on the backpack slots ("inv:N" -> uid), shared through DragDrop.
	local selected = DragDrop.Marked
	selected:set({})

	local npcId = scope:Computed(function(use): string?
		return use(props.NpcId)
	end)
	-- FIX 2026-10-14: the entry key picked in the Buy grid (the buy bar shows it) and the amount on the bar.
	local chosen = scope:Value(nil :: string?)
	local amount = scope:Value(1)
	scope:Observer(chosen):onChange(function()
		amount:set(1)
	end)
	local level = State.Value({ "character", "level" })
	local class = State.Value({ "character", "class" })
	local discount = State.Value({ "derived", "values", "potionDiscount" })
	local equipment = State.Value({ "character", "equipment" })
	local allTiers = scope:Value(showAllTiers)
	scope:Observer(allTiers):onChange(function()
		showAllTiers = Fusion.peek(allTiers)
	end)

	-- The Buy tab's groups and cards (Components/VendorShop): icons in groups by kind (Logic/ShopGroups), no list
	-- rows; the name and the stats are in the tooltip, the picked card in the buy bar. S95: a class vendor lists every
	-- tier of its gear (the tiers ascend inside each group), any other vendor what it offers the character's class.
	-- 2026-12-15: a class vendor's "Buy upgrades": the keys of the set (ShopGroups.upgrades) and their sum.
	type UpgradeSet = { keys: { string }, total: number }
	local buyShelf = scope:Computed(function(use): {
		groups: { VendorShop.Group },
		entries: { VendorShop.Entry },
		set: UpgradeSet,
	}
		local id = use(npcId)
		local npc = id and Npcs.get(id)
		local shop = if npc and npc.shop then Shops.get(npc.shop) else nil
		local out = {
			groups = {} :: { VendorShop.Group },
			entries = {} :: { VendorShop.Entry },
			set = { keys = {}, total = 0 } :: UpgradeSet,
		}
		if not id or not shop then
			return out
		end
		local buyer: Buyer = {
			level = use(level) or 1,
			classId = use(class) or "",
			gold = use(gold) or 0,
			discount = use(discount) or 0,
		}
		local entries: { Shops.Entry } = {}
		if shop.class then
			entries = shop.entries
		else
			for _, entry in ShopStock.forWeek(shop, use(week)) do
				if ShopPrice.offered(entry, buyer.classId) then
					table.insert(entries, entry)
				end
			end
		end
		local groups = ShopGroups.group(entries)
		-- a few goods stand under one title: a header over every single card is noise (2026-12-27)
		if not shop.class and #groups > 1 and #entries <= FEW_GOODS then
			local all: ShopGroups.Group = { id = "all", kind = "all", entries = {} }
			for _, group in groups do
				table.move(group.entries, 1, #group.entries, #all.entries + 1, all.entries)
			end
			groups = { all }
		end
		-- a class vendor: the player's tier and the next one per group (all with "All levels"), ▲ / = on the cards and
		-- the upgrade set from the player's tiers
		local marks: { [string]: ShopGroups.Mark } = {}
		if shop.class then
			use(equipment)
			local char = State.Get({ "character" })
			local near: { Shops.Entry } = {}
			for _, group in groups do
				group.entries = ShopGroups.near(group.entries, buyer.level)
				for _, entry in group.entries do
					table.insert(near, entry)
				end
			end
			local upgrades = ShopGroups.upgrades(near, char)
			marks = upgrades.marks
			for _, entry in upgrades.set do
				table.insert(out.set.keys, entry.key or entry.item)
				out.set.total += ShopPrice.unit(entry, buyer.level, buyer.discount, shop)
			end
			if use(allTiers) then
				groups = ShopGroups.group(entries)
				marks = ShopGroups.upgrades(entries, char).marks
			end
		end
		for _, group in groups do
			local key, args = ShopGroups.title(group)
			if args then
				local named = table.clone(args)
				for name, value in args do
					if name == "type" or name == "element" then
						named[name] = Text.get(use, value)
					end
				end
				args = named
			end
			local info = ShopGroups.info(group)
			local title = Text.get(use, key, args)
			-- a class vendor's groups under a few headers with short names ("Two-handed": Battleaxe, Spear, ...)
			local section: string? = nil
			if shop.class then
				if group.weaponType then
					title = Text.get(use, `itemBase.{group.weaponType}`)
					section =
						Text.get(use, if group.twoHanded then "shop.section.weapon2h" else "shop.section.weapon1h")
				elseif group.element then
					title = Text.get(use, `element.{group.element}`)
					section = Text.get(use, "shop.group.weapon")
				else
					section = Text.get(use, "shop.section.gear")
				end
			end
			table.insert(out.groups, {
				Id = group.id,
				Title = title,
				Info = if info then Text.get(use, info) else nil,
				Section = section,
			})
			for _, entry in group.entries do
				local own: number? = nil
				if not shop.class then
					own = 0
					for _, item in use(inventory) or {} do
						if item.id == entry.item then
							own = (own or 0) + item.n
						end
					end
				end
				table.insert(
					out.entries,
					buyEntry(use, id, shop, entry, group.id, buyer, marks[entry.key or entry.item], own)
				)
			end
		end
		return out
	end)

	VendorShop.preselect(scope, chosen, function(use): (string?, boolean)
		local shelf = use(buyShelf)
		-- another class's shop: its first card, not the first piece both classes wear (far down the shelf)
		local npc = Npcs.get(use(npcId) or "")
		local shop = if npc and npc.shop then Shops.get(npc.shop) else nil
		local other = shop ~= nil and shop.class ~= nil and shop.class ~= use(class)
		return VendorShop.first(shelf.groups, shelf.entries, nil, other),
			VendorShop.find(shelf.entries, use(chosen)) ~= nil
	end)

	-- 2026-12-15: buys the upgrade set after one question with the sum (all or nothing on the server).
	local function buyUpgrades()
		local id = Fusion.peek(npcId)
		local set = Fusion.peek(buyShelf).set
		if not id or #set.keys == 0 then
			return
		end
		local keys = table.clone(set.keys)
		props.ShowModal({
			Window = "shop",
			Title = Text.now("shop.upgrades.title"),
			Message = Text.now("shop.upgrades.message", { n = #keys, gold = Format.number(set.total) }),
			ConfirmText = Text.now("shop.buy"),
			CancelText = Text.now("common.cancel"),
			OnConfirm = function(): (boolean, string?)
				local ok, err = Net.Invoke("BuySet", id, keys)
				if ok then
					Sounds.play("click")
					Toast.push(Text.now("shop.upgrades.bought", { n = #keys }), "success", 2)
					return true, nil
				end
				Sounds.play("error")
				return false, Text.now(err or "error.internal")
			end,
		})
	end

	local sellTotal = scope:Computed(function(use): number
		local inv = use(inventory) or {}
		local total = 0
		for slotId, uid in use(selected) do
			local item = inv[string.sub(slotId, 5)]
			if item and item.uid == uid then
				total += ItemValue.sellPrice(item)
			end
		end
		return total
	end)
	local markedCount = scope:Computed(function(use): number
		local n = 0
		for _ in use(selected) do
			n += 1
		end
		return n
	end)

	-- S134f: items dropped faster than the Sell rate limit are queued (key -> uid), marked and sold as one batch
	-- after a short pause instead of bouncing back with "rate limited".
	local queued: { [string]: string } = {}
	local flushPending = false
	local sellKeys: (keys: { string }) -> ()
	local function queueSale(keys: { string })
		local inv = Fusion.peek(inventory) or {}
		local marks = table.clone(Fusion.peek(selected))
		for _, key in keys do
			local item = inv[key]
			if item then
				queued[key] = item.uid
				marks[`inv:{key}`] = item.uid
			end
		end
		selected:set(marks)
		if flushPending then
			return
		end
		flushPending = true
		task.delay(SELL_RETRY, function()
			flushPending = false
			local current = Fusion.peek(inventory) or {}
			local again = {}
			for key, uid in queued do
				local item = current[key]
				if item and item.uid == uid then
					table.insert(again, key)
				end
			end
			table.clear(queued)
			if #again > 0 then
				sellKeys(again)
			end
		end)
	end

	-- Sells backpack slots (keys "1".."N"): the selection, or one item dropped on the window (S17).
	function sellKeys(keys: { string })
		local id = Fusion.peek(npcId)
		local inv = Fusion.peek(inventory) or {}
		local indices = {}
		local valuable = false
		local total = 0
		for _, key in keys do
			local item = inv[key]
			if item then
				table.insert(indices, tonumber(key))
				total += ItemValue.sellPrice(item)
				if ShopSell.valuable(item) then
					valuable = true
				end
			end
		end
		if not id or #indices == 0 then
			Toast.push(Text.now("shop.error.nothing"), "warning")
			return
		end
		local function doSell(): (boolean, string?)
			local ok, err, total = Net.Invoke("Sell", id, indices)
			if not ok and err == "error.rateLimited" then
				queueSale(keys)
				return true, nil
			end
			if ok then
				selected:set({}) -- slots shift after a sale, so the old selection would be wrong
				Sounds.play("click")
				Toast.push(Text.now("shop.sold", { gold = Format.number(total or 0) }), "success")
				return true, nil
			end
			return false, Text.now(err or "error.internal")
		end
		if valuable and State.Get({ "account", "settings", "sellConfirm" }) ~= false then
			props.ShowModal({
				Window = "shop",
				Title = Text.now("shop.confirm.title"),
				Message = Text.now("shop.confirm.message", { gold = Format.number(total) }),
				ConfirmText = Text.now("shop.sell"),
				CancelText = Text.now("common.cancel"),
				Variant = "danger",
				OnConfirm = doSell,
			})
		else
			task.spawn(function()
				local ok, err = doSell()
				if not ok then
					Toast.push(err or "", "error")
				end
			end)
		end
	end

	local function sellSelected()
		local keys = {}
		for slotId in Fusion.peek(selected) do
			table.insert(keys, string.sub(slotId, 5))
		end
		sellKeys(keys)
	end

	-- Toggles the mark of a backpack slot ("inv:N"); locked items say why not. False when the slot is empty.
	local function toggleMark(slotId: string): boolean
		local inv = Fusion.peek(inventory) or {}
		local item = inv[string.sub(slotId, 5)]
		if not item then
			return false
		end
		local copy = table.clone(Fusion.peek(selected))
		if copy[slotId] then
			copy[slotId] = nil
		elseif item.locked then
			Toast.push(Text.now("shop.error.locked"), "warning")
			return true
		else
			copy[slotId] = item.uid
		end
		selected:set(copy)
		return true
	end

	-- Opens "Sell junk": its default tiles (not bound, not upgraded) are marked; closing keeps the marks.
	local function toggleJunk()
		local open = not Fusion.peek(junkOpen)
		junkOpen:set(open)
		if not open then
			return
		end
		local copy = table.clone(Fusion.peek(selected))
		for _, junk in ShopSell.junk(Fusion.peek(inventory) or {}, State.Get({ "character", "level" })) do
			if junk.on then
				copy[`inv:{junk.key}`] = junk.item.uid
			end
		end
		selected:set(copy)
	end

	-- A click on a backpack slot while the Sell tab is open toggles its mark.
	DragDrop.MarkHandler = function(slotId: string): boolean
		if Fusion.peek(tab) ~= "sell" then
			return false
		end
		return toggleMark(slotId)
	end
	-- Marks follow the items: a slot whose item changed (sold, moved, sorted) loses its mark; leaving Sell clears them.
	scope:Observer(inventory):onChange(function()
		local inv = Fusion.peek(inventory) or {}
		local copy = {}
		local changed = false
		for slotId, uid in Fusion.peek(selected) do
			local item = inv[string.sub(slotId, 5)]
			if item and item.uid == uid then
				copy[slotId] = uid
			else
				changed = true
			end
		end
		if changed then
			selected:set(copy)
		end
	end)
	scope:Observer(tab):onChange(function()
		if Fusion.peek(tab) ~= "sell" then
			selected:set({})
			junkOpen:set(false)
		end
	end)

	-- Dragging (or tapping, after selecting it) a backpack item onto the drop zone sells it; so does a right-click
	-- (DragDrop, shop audit 2026-12-15).
	DragDrop.SellHandler = function(index: number)
		local item = (Fusion.peek(inventory) or {})[tostring(index)]
		if item and item.locked then
			Toast.push(Text.now("shop.error.locked"), "warning")
			return
		end
		sellKeys({ tostring(index) })
	end
	-- the phone's sell bar under the backpack (BackpackPanel)
	DragDrop.SellMarked = sellSelected
	-- While the window is open, backpack tooltips add "Sells for: X gold" (S31).
	ItemTooltip.setMerchantOpen(true)
	table.insert(scope, function()
		DragDrop.SellHandler = nil
		DragDrop.SellMarked = nil
		DragDrop.MarkHandler = nil
		DragDrop.Marked:set({})
		ItemTooltip.setMerchantOpen(false)
	end)

	-- Review 2026-11-11: the drop strip on Buy, only while a backpack item is dragged or, on touch, picked (a tap in the
	-- backpack, then "‹ Sklep" and a tap on the strip sells it), so the Buy list keeps its rows.
	local dropShown = scope:Computed(function(use): boolean
		if use(tab) == "sell" then
			return false
		end
		if use(DragDrop.Dragging) ~= nil then
			return true
		elseif not use(Device.Touch) then
			return false
		end
		local picked = use(DragDrop.Selected)
		return picked ~= nil and string.sub(picked, 1, 4) == "inv:"
	end)
	local dropZone = scope:New("TextLabel")({
		Name = "SellDrop",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.new(1, 0, 0, GearLayout.NPC_SHOP.drop),
		Visible = dropShown,
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(DragDrop.Dragging) ~= nil then Theme.Paper.Rule else Theme.Paper.Surface
		end),
		BackgroundTransparency = 0.3,
		Text = Text.T(scope, "shop.dropToSell"),
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1, Transparency = 0.3 }),
		},
	})
	DragDrop.register(scope, dropZone :: any, "shopsell:zone")

	local function junkButton(s: Scope, order: number): Instance
		return Button(s, {
			LayoutOrder = order,
			Size = UDim2.fromOffset(220, Theme.Size.MinTouch),
			TextSize = Theme.TextSize.Small,
			Text = s:Computed(function(use): string
				return Text.get(use, if use(junkOpen) then "shop.junk.close" else "shop.junk.open")
			end),
			OnClick = toggleJunk,
		})
	end

	local content = scope:Computed(function(use, s: Scope): { Instance }
		local current = use(tab)
		local id = use(npcId)
		local npc = id and Npcs.get(id)
		local shop = npc and npc.shop and Shops.get(npc.shop)
		if current == "buy" then
			-- the cards of buyShelf (VendorShop.shelf); S95: a class vendor's "who sells your gear" bar
			-- stays on top
			local rows = {}
			if shop and id then
				if shop.class then
					local tiers = Button(s, {
						LayoutOrder = 6,
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -164, 0.5, 0), -- (only in the bar: the row below lays it out itself)
						Size = UDim2.fromOffset(180, 40),
						Variant = "secondary",
						Text = Text.get(use, if use(allTiers) then "shop.tier.near" else "shop.tier.all"),
						TextSize = Theme.TextSize.Small,
						OnClick = function()
							allTiers:set(not Fusion.peek(allTiers))
						end,
					})
					local common = `{Text.get(use, "shop.vendor.common")}\n{Text.get(use, "shop.vendor.common.info")}`
					local bar = vendorBar(s, use, shop.id, props.Guide, -3, tiers, common, shop.class)
					-- one row (2026-12-27): "Buy upgrades" with its sum (the player's own vendor), "Common only" with its
					-- "i", "All tiers ▼"
					local set = use(buyShelf).set
					local wallet = use(gold) or 0
					local own = shop.class == use(class)
					local sum = if own and #set.keys > 0
						then Text.get(use, "shop.upgrades.sum", { n = #set.keys, gold = Format.number(set.total) })
						else ""
					table.insert(rows, bar or s:New("Frame")({
						Name = "VendorTools",
						LayoutOrder = -1,
						Size = UDim2.new(1, 0, 0, 40),
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 8),
							}),
							if own and #set.keys > 0
								then Button(s, {
									LayoutOrder = 1,
									Size = UDim2.fromOffset(170, 40),
									Variant = "primary",
									Text = Text.get(use, "shop.upgrades.buy"),
									TextSize = Theme.TextSize.Small,
									Disabled = set.total > wallet,
									OnClick = buyUpgrades,
								})
								else nil :: any,
							-- the set's sum, red when the gold does not cover it
							if sum ~= ""
								then s:New("TextLabel")({
									Name = "UpgradeSum",
									LayoutOrder = 2,
									Size = UDim2.new(
										0,
										TextMeasure.width(use, sum, Theme.Fonts.BodyBold, Theme.TextSize.Small),
										1,
										0
									),
									BackgroundTransparency = 1,
									Text = sum,
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Small,
									TextColor3 = if set.total > wallet then Theme.Paper.Danger else Theme.Paper.Heading,
									TextXAlignment = Enum.TextXAlignment.Left,
								})
								else nil :: any,
							s:New("TextLabel")({
								Name = "VendorCommon",
								LayoutOrder = 3,
								Size = UDim2.fromScale(0, 1),
								AutomaticSize = Enum.AutomaticSize.X,
								BackgroundTransparency = 1,
								Text = Text.get(use, "shop.vendor.common"),
								FontFace = Theme.Fonts.BodyMedium,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Paper.TextMuted,
								TextWrapped = true,
								TextXAlignment = Enum.TextXAlignment.Left,
								[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Shrink }),
							}),
							InfoTip.new(s, { Text = Text.get(use, "shop.vendor.common.info"), LayoutOrder = 4 }),
							-- what is left pushes the button to the right end
							s:New("Frame")({
								Name = "Space",
								LayoutOrder = 5,
								Size = UDim2.new(),
								BackgroundTransparency = 1,
								[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Grow }),
							}),
							tiers,
						} :: any,
					}))
				end
				if shop.weekly then
					table.insert(
						rows,
						s:New("TextLabel")({
							Name = "WeeklyStock",
							LayoutOrder = -1,
							Size = UDim2.new(1, 0, 0, 24),
							BackgroundTransparency = 1,
							Text = Text.get(use, "shop.weekly"),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
						})
					)
				end
				local shelf = use(buyShelf)
				for _, group in VendorShop.shelf(s, use, shelf.groups, shelf.entries, chosen, nil) do
					table.insert(rows, group)
				end
			end
			return rows
		else
			local list: { Instance } = {}
			if canBuy then
				table.insert(list, junkButton(s, 0))
			end
			-- The marked items and, while "Sell junk" is open, its tiles (a click toggles the mark). S134f: the tab is
			-- built once; only this list follows the marks, through per-slot state values (not the whole backpack)
			-- unless the junk preview is open.
			local junkList = s:Computed(function(use2): { ShopSell.Junk }
				if not use2(junkOpen) then
					return {}
				end
				return ShopSell.junk(use2(inventory) or {}, State.Get({ "character", "level" }))
			end)
			local tiles = s:Computed(function(use2): { number }
				local out, seen = {}, {}
				for slotId, uid in use2(selected) do
					local key = string.sub(slotId, 5)
					local index = tonumber(key)
					local item = use2(State.Value({ "character", "inventory", key }))
					if index and item and item.uid == uid then
						table.insert(out, index)
						seen[index] = true
					end
				end
				for _, junk in use2(junkList) do
					local index = tonumber(junk.key)
					if index and not seen[index] then
						table.insert(out, index)
					end
				end
				table.sort(out)
				return out
			end)
			local ghosts = s:Computed(function(use2): number
				if use2(Device.Touch) then
					return 0
				end
				local sold = #ShopSell.live(use2(buyback) or {}, use2(now), Shops.BUYBACK_SECONDS)
				return GHOST_COLUMNS * (if sold > 0 then 1 elseif canBuy then GHOST_ROWS - 1 else GHOST_ROWS)
			end)
			local grid = s:Computed(function(use2, s2: Scope): { Instance }
				local cells: { Instance } = {}
				for _, index in use2(tiles) do
					local key = tostring(index)
					local slotId = `inv:{key}`
					table.insert(
						cells,
						SelectableSlot(s2, {
							Id = `sell:{key}`,
							LayoutOrder = index,
							TooltipCtx = { merchantOpen = true },
							Item = State.Value({ "character", "inventory", key }),
							Selected = s2:Computed(function(use3): boolean
								return use3(selected)[slotId] ~= nil
							end),
							OnToggle = function()
								toggleMark(slotId)
							end,
						})
					)
				end
				-- free slots after them, so the tray reads as the place the items go to
				for i = #cells + 1, use2(ghosts) do
					table.insert(
						cells,
						s2:New("Frame")({
							Name = "Free",
							LayoutOrder = 1000 + i,
							BackgroundColor3 = Theme.Paper.Sunken,
							BackgroundTransparency = 0.3,
							[Children] = {
								s2:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
								s2:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1, Transparency = 0.4 }),
							},
						})
					)
				end
				return cells
			end)
			-- the tray: one line where the items come from, the marked items and free slots; a phone, where the backpack
			-- lies behind the shop, has a button to it instead of the free slots
			local openBackpack = props.OpenBackpack
			local phonePick = s:Computed(function(use2): boolean
				return openBackpack ~= nil and use2(Device.Touch) == true and #use2(tiles) == 0
			end)
			table.insert(
				list,
				s:New("Frame")({
					Name = "Tray",
					LayoutOrder = 2,
					Size = UDim2.new(1, 0, 0, TRAY),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundColor3 = Theme.Paper.Sunken,
					BackgroundTransparency = 0.4,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = Theme.Stroke.Thin }),
						s:New("TextLabel")({
							Name = "Hint",
							Size = s:Computed(function(use2): UDim2
								return UDim2.new(1, 0, 0, if use2(phonePick) then 48 else TRAY_TOP)
							end),
							BackgroundTransparency = 1,
							Text = Text.get(use, "shop.sellHint"),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
						}),
						if openBackpack
							then Button(s, {
								Name = "PickFromBackpack",
								AnchorPoint = Vector2.new(0.5, 0),
								Position = UDim2.new(0.5, 0, 0, 48),
								Size = UDim2.fromOffset(240, Theme.Size.MinTouch),
								Variant = "secondary",
								TextSize = Theme.TextSize.Small,
								Text = Text.get(use, "shop.sellPick"),
								Visible = phonePick,
								OnClick = openBackpack,
							})
							else nil :: any,
						s:New("Frame")({
							Name = "Marked",
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIPadding")({
									PaddingTop = UDim.new(0, TRAY_TOP),
									PaddingBottom = s:Computed(function(use2): UDim
										return UDim.new(0, if use2(phonePick) then 72 else 8)
									end),
									PaddingLeft = UDim.new(0, 8),
									PaddingRight = UDim.new(0, 8),
								}),
								s:New("UIGridLayout")({
									CellSize = UDim2.fromOffset(CELL, CELL),
									CellPadding = UDim2.fromOffset(2 * CELL_GAP, CELL_GAP),
									SortOrder = Enum.SortOrder.LayoutOrder,
								}),
								grid :: any,
							},
						}),
					},
				})
			)
			-- P1 P3 P8: "Recently sold ↶ n/20": purchases that can still be returned, then the buyback list (valuable
			-- items pinned first). The price is red and the button off when the gold does not reach.
			local recent = s:Computed(
				function(
					use2
				): { sold: { ShopSell.Sold }, refunds: { { entry: ShopSell.Bought, item: Types.ItemInstance } } }
					local at = use2(now)
					local inv = use2(inventory) or {}
					local refunds = {}
					for _, entry in ShopSell.live(use2(bought) or {}, at, Shops.REFUND_SECONDS) do
						local key = ShopSell.refundable(entry, inv)
						local item = key and inv[key]
						if item then
							local shown = table.clone(item)
							shown.uid = entry.uid
							shown.n = entry.n
							table.insert(refunds, { entry = entry, item = shown })
						end
					end
					return {
						sold = ShopSell.ordered(ShopSell.live(use2(buyback) or {}, at, Shops.BUYBACK_SECONDS)),
						refunds = refunds,
					}
				end
			)
			table.insert(
				list,
				s:New("TextLabel")({
					LayoutOrder = 3,
					Size = UDim2.new(1, 0, 0, 30),
					BackgroundTransparency = 1,
					Text = s:Computed(function(use2): string
						return Text.get(use2, "shop.recent", { n = #use2(recent).sold, max = Shops.BUYBACK_SIZE })
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextYAlignment = Enum.TextYAlignment.Bottom,
					-- nothing sold yet: no heading over an empty list
					Visible = s:Computed(function(use2): boolean
						local data = use2(recent)
						return #data.sold + #data.refunds > 0
					end),
				})
			)
			local rows = s:Computed(function(use2, s2: Scope): { Instance }
				local data = use2(recent)
				local wallet = use2(gold) or 0
				local out = {}
				for i, refund in data.refunds do
					table.insert(
						out,
						tradeRow(s2, use2, i, refund.item, refund.entry.price, "shop.refund", true, false, function()
							task.spawn(function()
								if invoke("Refund", id, refund.entry.uid) then
									Sounds.play("click")
								end
							end)
						end)
					)
				end
				for i, entry in data.sold do
					table.insert(
						out,
						tradeRow(
							s2,
							use2,
							100 + i,
							entry.item,
							entry.price,
							"shop.buyback",
							wallet >= entry.price,
							ShopSell.valuable(entry.item),
							function()
								task.spawn(function()
									if invoke("Buyback", id, entry.item.uid) then
										Sounds.play("click")
									end
								end)
							end
						)
					)
				end
				return out
			end)
			table.insert(
				list,
				s:New("Frame")({
					Name = "Recent",
					LayoutOrder = 4,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 6),
						}),
						rows :: any,
					},
				})
			)
			return list
		end
	end)

	local listFrame = scope:New("ScrollingFrame")({
		Name = "List",
		Position = UDim2.fromOffset(0, GearLayout.NPC_SHOP.tabs),
		-- the tab row and the bars shown under the list (GearLayout.npcShop)
		Size = scope:Computed(function(use): UDim2
			local cut = GearLayout.npcShop(use(tab), use(dropShown))
			return UDim2.new(1, 0, 1, -cut)
		end),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
			}),
			content :: any,
		},
	}) :: ScrollingFrame

	-- the buy bar's own width (UI/ViewSize: without the window's opening motion), for GearLayout.vendorBar
	local barView = ViewSize.new(scope)
	local buyBar = scope:New("Frame")({
		Name = "BuyBar",
		AnchorPoint = Vector2.new(0, 1),
		Position = scope:Computed(function(use): UDim2
			local _, lift = GearLayout.npcShop(use(tab), use(dropShown))
			return UDim2.new(0, 0, 1, -lift)
		end),
		Size = UDim2.new(1, 0, 0, BUY_BAR),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.4,
		Visible = scope:Computed(function(use): boolean
			return use(tab) == "buy"
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			barView.ruler,
			scope:Computed(function(use, s: Scope): { Instance }
				if not use(npcId) then
					return {}
				end
				local size = use(barView.size)
				local list = use(buyShelf).entries
				return VendorShop.bar(
					s,
					use,
					VendorShop.find(list, use(chosen)),
					amount,
					if size then size.w else VendorShop.WIDTH,
					nil,
					#list
				)
			end) :: any,
		},
	})
	barView.watch(buyBar)

	return {
		-- a dealer who only buys: "Sell junk" in place of a single tab
		if canBuy
			then Tabs(scope, {
				Selected = tab,
				Tabs = {
					{ id = "buy", label = Text.T(scope, "shop.tab.buy") },
					{ id = "sell", label = Text.T(scope, "shop.tab.sell") },
				},
			})
			else junkButton(scope, 0),
		-- owner 2026-12-09: the wallet of every vendor (VendorShop.wallet) in place of the gold line
		VendorShop.wallet(
			scope,
			scope:Computed(function(use): { VendorShop.Price }
				return { { currency = "gold", amount = use(gold) or 0 } }
			end)
		),
		listFrame,
		-- FIX 2026-10-14: the picked item of the Buy grid (VendorShop.bar: name, price, amount, Buy).
		buyBar,
		dropZone,
		scope:New("Frame")({
			Name = "SellBar",
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			Size = UDim2.new(1, 0, 0, 52),
			BackgroundTransparency = 1,
			Visible = scope:Computed(function(use): boolean
				return use(tab) == "sell"
			end),
			[Children] = {
				scope:New("Frame")({
					Size = UDim2.fromScale(0.5, 1),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							VerticalAlignment = Enum.VerticalAlignment.Center,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 8),
						}),
						scope:New("TextLabel")({
							LayoutOrder = 1,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							Text = Text.T(scope, "shop.total"),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Heading,
						}),
						goldChip(scope, sellTotal, nil, nil, 2),
					},
				}),
				Button(scope, {
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(240, 50),
					Variant = "primary",
					Text = scope:Computed(function(use): string
						return Text.get(use, "shop.sellMarked", { n = use(markedCount) })
					end),
					Disabled = scope:Computed(function(use): boolean
						return next(use(selected)) == nil
					end),
					OnClick = sellSelected,
				}),
			},
		}),
	}
end

return ShopWindow
