--!strict
-- Backpack merchant (DESIGN §5.7): every backpack with capacity, level and price; "Buy and equip" puts the
-- old backpack into the new one. S121: with Merchant's Pockets the line adds "(n with Merchant's Pockets)".
-- Owner 2026-12-09 ("the same interface at every trader, the goods grouped by theme"): drawn by Components/VendorShop
-- like every NPC that sells items: the backpacks as cards (the slot's tooltip with the price), the picked one's bar
-- with its capacity, the level it needs and "Buy and equip".
-- Audit 2026-12-15 (przedmioty-plecak P4): each card says what it gives, "+N miejsc" over the worn backpack
-- (Logic/BackpackPages.offer); a backpack not bigger than the worn one is not sold ("Mniejszy", the server refuses it
-- too); buying keeps the items in their places (ShopService.buyBackpack).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BackpackPages = require(ReplicatedStorage.Shared.Logic.BackpackPages)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Inventory = require(ReplicatedStorage.Shared.Logic.Inventory)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)

type Scope = Fusion.Scope<typeof(Fusion)>

-- "Buy and equip" in Body with the button's padding (tests/gearlayout.spec: every vendor's label fits its button)
local BUTTON = 176

local function BackpackShop(scope: Scope, npcId: Fusion.UsedAs<string?>): Fusion.Child
	local backpack = State.Value({ "character", "equipment", "backpack" })
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })
	local pockets = State.Value({ "passes", "pockets" })

	local defs = {}
	for _, def in Items.byId do
		if def.category == "backpack" and (def.buyPrice or 0) > 0 then
			table.insert(defs, def)
		end
	end
	table.sort(defs, function(a, b)
		return (a.capacity or 0) < (b.capacity or 0)
	end)

	local function buy(id: string, need: number)
		local at = Fusion.peek(npcId)
		if not at then
			return
		end
		task.spawn(function()
			local ok, err = Net.Invoke("BuyBackpack", at, id)
			if ok then
				Sounds.play("buy")
				Toast.push(Text.now("backpacks.bought"), "success")
			else
				Sounds.play("error")
				Toast.push(Text.now(err or "error.internal", { level = need }), "error")
			end
		end)
	end

	local groups = scope:Computed(function(use): { VendorShop.Group }
		return { { Id = "backpack", Title = Text.get(use, "shop.group.backpack") } }
	end)

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local worn = use(backpack)
		local lvl = use(level) or 1
		local purse = use(gold) or 0
		local withPockets = use(pockets) == true
		local wornDef = if worn then Items.get(worn.id) else nil
		local wornCapacity = if wornDef and wornDef.capacity then wornDef.capacity else Inventory.capacityOf(nil, false)
		local out: { VendorShop.Entry } = {}
		for _, def in defs do
			local price = def.buyPrice or 0
			local offer = BackpackPages.offer(def, if worn then worn.id else nil, wornCapacity)
			local isCurrent = offer.state == "current"
			local smaller = offer.state == "smaller"
			local levelOk = lvl >= def.level
			local goldOk = purse >= price
			local capacity = Text.get(use, "backpacks.capacity", { capacity = def.capacity or 0 })
			if withPockets then
				capacity ..= " " .. Text.get(use, "backpacks.withPockets", { n = Inventory.capacityOf(def.id, true) })
			end
			local notes = { capacity }
			if offer.state == "bigger" then
				local more = Text.get(use, "backpacks.more", { n = offer.more })
				table.insert(notes, 1, `<font color="{Theme.hex(Theme.Paper.Success)}">{more}</font>`)
			end
			-- a smaller backpack is only dimmed, without a red note
			if not smaller and not levelOk then
				table.insert(notes, VendorShop.red(Text.get(use, "tooltip.requiresLevel", { level = def.level })))
			elseif not smaller and not goldOk and not isCurrent then
				table.insert(notes, VendorShop.red(Text.get(use, "shop.error.gold")))
			end
			table.insert(out, {
				Key = def.id,
				Group = "backpack",
				Name = ItemText.get(use, def.id),
				Price = { currency = "gold", amount = price },
				Icon = function(s: Scope, size: number): Instance
					return ItemSlot(s, {
						SlotId = `view:backpack:{def.id}`,
						Item = ItemRoll.makeStack(def.id, 1, `preview:{def.id}`),
						Size = size,
						Lit = true,
						-- S31: "Price" in the tooltip = the card's price (ItemValue.buyPrice -> the backpack's buyPrice)
						TooltipCtx = { shopEntry = { item = def.id }, merchantOpen = false, hints = false },
					})
				end,
				Badge = if isCurrent then "✓" elseif offer.state == "bigger" then `+{offer.more}` else nil,
				BadgeColor = if isCurrent then nil else Theme.Paper.Success,
				Dim = isCurrent or smaller or (levelOk and not goldOk),
				Note = table.concat(notes, " · "),
				Actions = {
					{
						Text = Text.get(
							use,
							if isCurrent
								then "backpacks.current"
								elseif smaller then "backpacks.smaller"
								else "backpacks.buy"
						),
						Width = BUTTON,
						Disabled = isCurrent or smaller or not levelOk or not goldOk,
						Run = function()
							buy(def.id, def.level)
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
			return { { currency = "gold", amount = use(gold) or 0 } }
		end),
		Line = scope:Computed(function(use): string?
			return Text.get(use, "backpacks.line")
		end),
	})
end

return BackpackShop
