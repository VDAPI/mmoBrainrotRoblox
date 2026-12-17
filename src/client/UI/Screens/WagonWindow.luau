--!strict
-- Open world S2: the wagon's destinations at an outpost (Data/Outposts, Logic/Wagon), opened by the NPC service "wagon"
-- (the stablemaster in the city, the outposts' wagoners). A plain working list on Components/VendorShop like every NPC
-- window: one card per other outpost with its fare; a closed one says so (its wagoner's quest "Oczyść szlak wozu"
-- opens it). "Jedź" asks the server (WagonRide), which checks everything again and runs the 3 s fade. The map thread
-- ("Ulepsz mapę świata i minimapę") owns the real travel window and may replace this one (WagonService header: API).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)
local Wagon = require(ReplicatedStorage.Shared.Logic.Wagon)

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	Ride: (outpostId: string) -> (), -- WagonRide through UI/NetCall
}

local function icon(s: Scope, size: number): Instance
	return ArtIcon(s, {
		Key = UiArt.hudIcon("map"),
		Glyph = "Ω",
		GlyphColor = Theme.Paper.Heading,
		Size = UDim2.fromOffset(size, size),
	})
end

local function WagonWindow(scope: Scope, props: Props): Fusion.Child
	local quests = State.Value({ "character", "quests" })
	local gold = State.Value({ "character", "gold" })

	local here = scope:Computed(function(use): string?
		local npcId = use(props.NpcId)
		local outpost = if npcId then Wagon.atNpc(npcId) else nil
		return if outpost then outpost.id else nil
	end)

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local from = use(here)
		local out: { VendorShop.Entry } = {}
		if not from then
			return out
		end
		local purse = use(gold) or 0
		for _, offer in Wagon.offers(from, use(quests), purse) do
			local map = Maps.get(offer.map)
			local mapName = if map then Text.get(use, map.nameKey) else ""
			local note = if offer.ok then mapName else VendorShop.red(Text.get(use, offer.err or "error.internal"))
			table.insert(out, {
				Key = offer.id,
				Group = if offer.open then "open" else "closed",
				Name = Text.get(use, offer.nameKey),
				Price = { currency = "gold", amount = offer.price },
				Icon = icon,
				Dim = not offer.ok,
				Short = offer.err == "shop.error.gold",
				Note = note,
				Actions = {
					{
						Text = Text.get(use, "wagon.ride"),
						Disabled = not offer.ok,
						Run = function()
							props.Ride(offer.id)
						end,
					},
				},
			})
		end
		return out
	end)

	return VendorShop.new(scope, {
		Groups = scope:Computed(function(use): { VendorShop.Group }
			return {
				{ Id = "open", Title = Text.get(use, "wagon.group.open") },
				{
					Id = "closed",
					Title = Text.get(use, "wagon.group.closed"),
					Info = Text.get(use, "wagon.closedInfo"),
				},
			}
		end),
		Entries = entries,
		Wallet = scope:Computed(function(use): { VendorShop.Price }
			return { { currency = "gold", amount = use(gold) or 0 } }
		end),
		Line = scope:Computed(function(use): string?
			local from = use(here)
			local outpost = if from then Wagon.get(from) else nil
			return if outpost
				then Text.get(use, "wagon.line", { place = Text.get(use, outpost.nameKey) })
				else Text.get(use, "wagon.atWagon")
		end),
		LineColor = scope:Computed(function(use): Color3?
			return if use(here) then nil else Theme.Paper.Warning
		end),
		Info = scope:Computed(function(use): string?
			return Text.get(use, "wagon.info")
		end),
		Empty = scope:Computed(function(use): string?
			return Text.get(use, "wagon.atWagon")
		end),
	})
end

return WagonWindow
