--!strict
-- Owner 2026-12-15 (round lowienie-R01, AnglerService): the Master Angler's rods. One card per rod (Data/Rods): not
-- carried = "Buy" (its level, gold and, for the Leviathan rod, Master +5 and a legendary fish), carried = "Upgrade
-- +N" with its cost (gold and fish). The bar's second line is the rod's fishing numbers; the rules sit behind the "i".
-- Drawn by Components/VendorShop like every NPC that sells items. Works only at the Master Angler.
-- Owner 2026-12-16 (lowienie-R02): two tabs, "Wędki" (the rods) and "Zamówienia" (UI/Screens/AnglerOrders, with a
-- counter of the orders ready to hand in).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Angler = require(ReplicatedStorage.Shared.Logic.Angler)
local AnglerOrders = require(script.Parent.AnglerOrders)
local FishOrders = require(ReplicatedStorage.Shared.Logic.FishOrders)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemBadge = require(ReplicatedStorage.Shared.Logic.ItemBadge)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Rods = require(ReplicatedStorage.Shared.Data.Rods)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
}

local function count(inv: any, itemId: string): number
	local n = 0
	for _, item in inv or {} do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

local function isAngler(npcId: string?): boolean
	local def = npcId and Npcs.get(npcId)
	return def ~= nil and table.find(def.services, "angler" :: any) ~= nil
end

local GREEN = Theme.hex(Theme.Paper.Success)

-- "+10%", "−8%", "±0%"
local function signed(percent: number): string
	local n = math.floor(math.abs(percent) + 0.5)
	local sign = if n == 0 then "±" elseif percent > 0 then "+" else "−"
	return `{sign}{n}%`
end

local function rodIcon(itemId: string): (s: Scope, size: number) -> Instance
	return function(s: Scope, size: number): Instance
		return ItemSlot(s, {
			SlotId = `view:angler:{itemId}`,
			Item = ItemRoll.makeStack(itemId, 1, `preview:{itemId}`),
			Size = size,
			Lit = true,
			TooltipCtx = { merchantOpen = false, hints = false },
		})
	end
end

local function AnglerWindow(scope: Scope, props: Props): Fusion.Child
	local gold = State.Value({ "character", "gold" })
	local level = State.Value({ "character", "level" })
	local inventory = State.Value({ "character", "inventory" })
	local angler = State.Value({ "character", "angler" })
	local busy = scope:Value(false)

	local function call(remote: string, rodId: string, okKey: string)
		if Fusion.peek(busy) then
			return
		end
		local npcId = Fusion.peek(props.NpcId)
		if not npcId or not isAngler(npcId) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err, plus = Net.Invoke(remote, npcId, rodId)
			busy:set(false)
			if ok then
				Sounds.play("craft")
				Toast.push(Text.now(okKey, { name = ItemText.name(rodId), plus = plus or 0 }), "success")
			else
				NetCall.fail(err)
			end
		end)
	end

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local inv = use(inventory)
		local state = use(angler)
		local purse = use(gold) or 0
		local lvl = use(level) or 1
		local locked = use(busy) or not isAngler(use(props.NpcId))
		local function owns(id: string): boolean
			return count(inv, id) > 0
		end
		local function have(id: string): number
			return count(inv, id)
		end
		local trophies = if Angler.trophyOf(have) then 1 else 0
		-- the best of each number among the carried rods: what beats it is green
		local best: { range: number, zone: number, bite: number, luck: number }? = nil
		for _, rod in Rods.list do
			local own = if owns(rod.id) then Angler.stats(rod.id, Angler.plusOf(state, rod.id)) else nil
			if own then
				best = if best
					then {
						range = math.max(best.range, own.range),
						zone = math.max(best.zone, own.zone),
						bite = math.min(best.bite, own.bite),
						luck = math.max(best.luck, own.luck),
					}
					else { range = own.range, zone = own.zone, bite = own.bite, luck = own.luck }
			end
		end
		local out: { VendorShop.Entry } = {}
		for index, rod in Rods.list do
			local tier = ItemBadge.ROMAN[index] -- the rods share one picture
			local plus = Angler.plusOf(state, rod.id)
			local stats = Angler.stats(rod.id, plus) :: Angler.Stats
			local name = ItemText.get(use, rod.id) .. (if plus > 0 then ` +{plus}` else "")
			local numbers: { VendorShop.Stat } = {
				{
					Label = Text.get(use, "angler.stat.range"),
					Value = Text.get(use, "angler.studs", { n = stats.range }),
					Better = best ~= nil and stats.range > best.range,
				},
				{
					Label = Text.get(use, "angler.stat.zone"),
					Value = `{math.floor(stats.zone * 100 + 0.5)}%`,
					Better = best ~= nil and stats.zone > best.zone,
				},
				{
					Label = Text.get(use, "angler.stat.bite"),
					-- shorter is better: written as what a bite takes less than with the simple rod
					Value = signed((stats.bite - 1) * 100),
					Better = best ~= nil and stats.bite < best.bite,
				},
				{
					Label = Text.get(use, "angler.stat.luck"),
					Value = `+{stats.luck}`,
					Better = best ~= nil and stats.luck > best.luck,
				},
			}
			-- what this rod adds to the best one carried
			local gains: { string } = {}
			local function gain(key: string, value: string, better: boolean)
				if better then
					table.insert(gains, `{Text.get(use, key)} <font color="{GREEN}">{value}</font>`)
				end
			end
			if best then
				local range = Text.get(use, "angler.studs", { n = stats.range - best.range })
				gain("angler.stat.range", `+{range}`, stats.range > best.range)
				gain("angler.stat.zone", signed((stats.zone - best.zone) * 100), stats.zone > best.zone)
				gain("angler.stat.bite", signed((stats.bite - best.bite) * 100), stats.bite < best.bite)
				gain("angler.stat.luck", `+{stats.luck - best.luck}`, stats.luck > best.luck)
			end
			local entry: VendorShop.Entry
			if owns(rod.id) then
				local ok, err, cost = Angler.canUpgrade(rod.id, state, purse, owns, have)
				local notes: { string } = {}
				if cost then
					table.insert(
						notes,
						Text.get(use, "angler.upCost", {
							gold = Format.number(cost.gold),
							n = cost.n,
							fish = ItemText.get(use, cost.fish),
						})
					)
				end
				if not ok and err and err ~= "angler.maxPlus" then
					table.insert(notes, VendorShop.red(Text.get(use, err)))
				end
				entry = {
					Key = rod.id,
					Group = "rods",
					Name = name,
					Stats = numbers,
					Icon = rodIcon(rod.id),
					Badge = if tier then `✓ {tier}` else "✓",
					Note = if #notes > 0 then table.concat(notes, "  ") else nil,
					Actions = {
						{
							Text = if err == "angler.maxPlus"
								then Text.get(use, "angler.max")
								else Text.get(use, "angler.upgrade", { plus = plus + 1 }),
							Disabled = not ok or locked,
							Run = function()
								call("AnglerUpgrade", rod.id, "angler.upgraded")
							end,
						},
					},
				}
			else
				local ok, err = Angler.canBuy(rod.id, lvl, purse, state, owns, trophies)
				entry = {
					Key = rod.id,
					Group = "rods",
					Name = name,
					Stats = numbers,
					Price = { currency = "gold", amount = rod.price },
					Icon = rodIcon(rod.id),
					Badge = tier,
					Dim = not ok,
					Lock = if err == "angler.level"
						then Text.get(use, "hud.level", { level = rod.level })
						elseif err == "angler.needMaster" or err == "angler.needTrophy" then Text.get(
							use,
							"angler.lock"
						)
						else nil,
					Note = if not ok and err
						then VendorShop.red(Text.get(use, err, { level = rod.level }))
						elseif #gains > 0 then table.concat(gains, " · ")
						elseif not best then Text.get(use, "angler.first")
						else nil,
					Actions = {
						{
							Text = Text.get(use, "shop.buy"),
							Disabled = not ok or locked,
							Run = function()
								call("AnglerBuy", rod.id, "angler.bought")
							end,
						},
					},
				}
			end
			table.insert(out, entry)
		end
		return out
	end)

	local shop = VendorShop.new(scope, {
		Groups = scope:Computed(function(use): { VendorShop.Group }
			return { { Id = "rods", Title = Text.get(use, "angler.group.rods") } }
		end),
		Entries = entries,
		Wallet = scope:Computed(function(use): { VendorShop.Price }
			return { { currency = "gold", amount = use(gold) or 0 } }
		end),
		Line = scope:Computed(function(use): string?
			return Text.get(use, if isAngler(use(props.NpcId)) then "angler.intro.short" else "angler.atMaster")
		end),
		LineColor = scope:Computed(function(use): Color3?
			return if isAngler(use(props.NpcId)) then nil else Theme.Paper.Warning
		end),
		Info = scope:Computed(function(use): string?
			return Text.get(use, "angler.intro")
		end),
	})

	local tab = scope:Value("rods")
	local ready = scope:Computed(function(use): number
		local inv = use(inventory)
		local state = use(angler)
		local _, n = FishOrders.summary(state and state.orders, function(id: string): number
			return count(inv, id)
		end)
		return n
	end)
	return scope:New("Frame")({
		Name = "Angler",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			Tabs(scope, {
				Selected = tab,
				Tabs = {
					{ id = "rods", label = Text.T(scope, "angler.tab.rods") },
					{ id = "orders", label = Text.T(scope, "angler.tab.orders"), count = ready },
				},
			}),
			scope:New("Frame")({
				Position = UDim2.fromOffset(0, Theme.Size.TabHeight + 6),
				Size = UDim2.new(1, 0, 1, -(Theme.Size.TabHeight + 6)),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(tab) == "rods"
				end),
				[Children] = shop,
			}),
			scope:New("Frame")({
				Position = UDim2.fromOffset(0, Theme.Size.TabHeight + 6),
				Size = UDim2.new(1, 0, 1, -(Theme.Size.TabHeight + 6)),
				BackgroundTransparency = 1,
				[Children] = AnglerOrders(scope, {
					NpcId = props.NpcId,
					Busy = busy,
					Visible = scope:Computed(function(use): boolean
						return use(tab) == "orders" and isAngler(use(props.NpcId))
					end),
				}),
			}),
		},
	})
end

return AnglerWindow
