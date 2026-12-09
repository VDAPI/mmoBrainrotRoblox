--!strict
-- The wandering merchant's goods (S159w, docs/DESIGN.md §8b, Logic/WanderingMerchant): the visit on top (where he stands
-- and how long he stays, or when and where he comes next), the gold and the Hunter's Marks, the groups (gear,
-- materials, the caravan dye, consumables) and every offer of the visit's stock with its icon, price, the visit's limit
-- "n/max" and why it cannot be bought now (Logic/WanderingMerchant.canBuy: the server's own rule, `wanderer.error.*`).
-- Gear shows its slot and rarity: the base for the character's class and the bonus lines are rolled on purchase (asked
-- first). Buying works only next to him (the window opens from his dialog and closes when the player walks away).
-- Owner 2026-12-09 ("the same interface at every trader, the goods grouped by theme"): drawn by Components/VendorShop
-- like every NPC that sells items.
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.ClockText)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Data = require(ReplicatedStorage.Shared.Data.WanderingMerchant)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)
local WanderingMerchant = require(ReplicatedStorage.Shared.Logic.WanderingMerchant)

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use
type Offer = WanderingMerchant.Offer
type Visit = WanderingMerchant.Visit

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	ShowModal: (spec: Modal.Spec) -> (),
}

local function slotKey(slot: string?): string
	return if slot == "ring" then "slot.ring1" else `slot.{slot or "weapon"}`
end

local function rarityKey(rarity: number?): string
	local def = Rarities.get(rarity or Rarities.UNIQUE)
	return def.nameKey
end

-- The shown name of an offer at a level ("Heroic: Helmet", "Large Healing Potion ×10", a dye's name).
local function offerName(use: Use, offer: Offer, level: number, classId: string): string
	if offer.kind == "gear" then
		return Text.get(
			use,
			"wanderer.gear",
			{ rarity = Text.get(use, rarityKey(offer.rarity)), slot = Text.get(use, slotKey(offer.slot)) }
		)
	elseif offer.kind == "dye" then
		local def = if offer.id then Cosmetics.get(offer.id) else nil
		return if def then Text.get(use, def.nameKey) else tostring(offer.id)
	end
	local grant = WanderingMerchant.grant(offer, level, classId)
	if not grant then
		return offer.key
	end
	local name = ItemText.get(use, grant.id)
	return if grant.n > 1 then Text.get(use, "huntshop.stack", { name = name, n = grant.n }) else name
end

-- The card's icon: a random piece of gear in its rarity's colour (rolled on purchase), the dye, or the granted item's
-- slot (its tooltip with the stats).
local function offerIcon(offer: Offer, level: number, classId: string): (s: Scope, size: number) -> Instance
	return function(s: Scope, size: number): Instance
		if offer.kind == "gear" then
			return s:New("TextLabel")({
				Size = UDim2.fromOffset(size, size),
				BackgroundTransparency = 1,
				Text = "▣",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Hero,
				TextColor3 = ItemText.rarityName(offer.rarity or Rarities.UNIQUE, "paper"),
			})
		elseif offer.kind == "dye" then
			local def = if offer.id then Cosmetics.get(offer.id) else nil
			return ArtIcon(s, {
				Key = UiArt.cosmetic(offer.id or ""),
				Glyph = if def then def.icon else "◐",
				GlyphColor = if def then Theme.readable(def.color, "paper") else Theme.Paper.Text,
				Size = UDim2.fromOffset(size, size),
			})
		end
		local grant = WanderingMerchant.grant(offer, level, classId)
		return ItemSlot(s, {
			SlotId = `view:wanderer:{offer.key}`,
			Item = if grant then ItemRoll.makeStack(grant.id, grant.n, `preview:{offer.key}`) else nil,
			Size = size,
			TooltipCtx = { merchantOpen = false, hints = false },
		})
	end
end

local function placeText(use: Use, visit: Visit): string
	local map = Maps.get(visit.spot.map)
	return Text.get(use, "wanderer.place", {
		place = Text.get(use, `wanderer.spot.{visit.spot.id}`),
		map = if map then Text.get(use, map.nameKey) else visit.spot.map,
	})
end

local function WanderingMerchantWindow(scope: Scope, props: Props): Fusion.Child
	local contract = State.Value({ "character", "quests", "contract" })
	local level = State.Value({ "character", "level" })
	local class = State.Value({ "character", "class" })
	local gold = State.Value({ "character", "gold" })
	local bought = State.Value({ "character", "wanderer" })
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local busy = scope:Value(false)
	-- a tick a second: the countdown, and the stock switching when a visit ends
	local tick = scope:Value(Clock.now())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			if alive then
				tick:set(Clock.now())
			end
		end
	end)
	local visitIndex = scope:Computed(function(use): number?
		local visit = WanderingMerchant.current(use(tick))
		return if visit then visit.index else nil
	end)

	local function buy(offer: Offer, name: string, price: number, visit: Visit)
		if Fusion.peek(busy) then
			return
		end
		local function send(): (boolean, string?)
			busy:set(true)
			local ok, err = Net.Invoke("WanderingMerchantBuy", offer.key, 1)
			busy:set(false)
			if ok then
				Sounds.play("levelUp")
				Toast.push(Text.now("wanderer.bought", { name = name }), "success")
				return true, nil
			end
			Sounds.play("error")
			return false, Text.now(err or "error.internal")
		end
		if offer.kind == "gear" or offer.currency == "marks" then
			local lvl = Fusion.peek(level) or 1
			-- 2026-10-21 (owner: too many detailed descriptions): the question, plus one line on gear only.
			-- owner 2026-11-10 (too much text): a modal body is at most 90 characters, so under the question the gear
			-- line keeps only the level and the binding (what changes the choice); the whole line (for the class,
			-- random bonuses) goes under the modal's "Więcej ›"
			local message =
				Text.now(if offer.currency == "marks" then "wanderer.confirmMarks" else "wanderer.confirm", {
					name = name,
					price = price,
				})
			local details: string? = nil
			if offer.kind == "gear" then
				-- owner 2026-10-31 (Data/Binding): gear for gold binds on equip, for marks on pickup
				local bound = offer.currency == "marks"
				local args = { level = WanderingMerchant.ilvlOf(visit.band, lvl) }
				message ..= "\n" .. Text.now(
					if bound then "wanderer.confirmGearBound.short" else "wanderer.confirmGear.short",
					args
				)
				details = Text.now(if bound then "wanderer.confirmGearBound" else "wanderer.confirmGear", args)
			end
			props.ShowModal({
				Title = Text.now(Npcs.WANDERER.nameKey),
				Message = message,
				Details = details,
				ConfirmText = Text.now("wanderer.buy"),
				CancelText = Text.now("quest.back"),
				OnConfirm = function(): (boolean, string?)
					return send()
				end,
			})
			return
		end
		task.spawn(function()
			local ok, err = send()
			if not ok then
				Toast.push(err or Text.now("error.internal"), "error")
			end
		end)
	end

	local header = scope:Computed(function(use): string
		local now = use(tick)
		local visit = WanderingMerchant.current(now)
		if visit then
			return Text.get(use, "wanderer.window.here", {
				place = placeText(use, visit),
				time = Time.format(math.max(0, visit.endsAt - now)),
			})
		end
		local nextVisit = WanderingMerchant.nextVisit(now)
		return Text.get(use, "wanderer.window.gone", {
			place = placeText(use, nextVisit),
			time = ClockText.hhmm(nextVisit.startsAt),
		})
	end)

	local groups = scope:Computed(function(use): { VendorShop.Group }
		local out: { VendorShop.Group } = {}
		for _, group in Data.groups do
			table.insert(out, { Id = group, Title = Text.get(use, `wanderer.group.{group}`) })
		end
		return out
	end)

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local index = use(visitIndex)
		local out: { VendorShop.Entry } = {}
		if index == nil then
			return out
		end
		local lvl = use(level) or 1
		local classId = use(class) or "Warrior"
		local ownedMap = use(owned)
		local ownedSet: { [string]: boolean } = if type(ownedMap) == "table" then ownedMap else {}
		local here = use(props.NpcId) == Npcs.WANDERER.id
		local waiting = use(busy)
		local visit = WanderingMerchant.visit(index)
		local buyer: WanderingMerchant.Buyer = {
			level = lvl,
			gold = use(gold) or 0,
			marks = Contracts.stateOf({ contract = use(contract) }).marks,
			bought = use(bought),
			owned = ownedSet,
		}
		for _, offer in WanderingMerchant.stock(index) do
			local price = WanderingMerchant.priceOf(offer, lvl, visit.band, classId)
			local name = offerName(use, offer, lvl, classId)
			local isOwned = offer.kind == "dye" and offer.id ~= nil and ownedSet[offer.id] == true
			local ok, err = WanderingMerchant.canBuy(offer, index, visit.band, buyer, classId, 1)
			local n = WanderingMerchant.boughtAt(buyer.bought, index, offer.key)
			local notes: { string } = { Text.get(use, "wanderer.limit", { n = n, max = offer.limit }) }
			local gearLine: string? = nil
			if offer.kind == "gear" then
				local line = Text.get(use, "wanderer.gearLevel", { level = WanderingMerchant.ilvlOf(visit.band, lvl) })
				gearLine = line
				table.insert(notes, line)
			end
			if isOwned then
				table.insert(notes, Text.get(use, "huntshop.owned"))
			elseif not ok and err then
				local key = if err == "wanderer.error.level" then "wanderer.fromLevel" else err
				table.insert(notes, VendorShop.red(Text.get(use, key, { level = offer.minLevel })))
			end
			local grant = if offer.kind == "gear" or offer.kind == "dye"
				then nil
				else WanderingMerchant.grant(offer, lvl, classId)
			table.insert(out, {
				Key = offer.key,
				Group = offer.group :: string,
				Name = name,
				NameColor = if offer.kind == "gear"
					then ItemText.rarityName(offer.rarity or Rarities.UNIQUE, "paper")
					else nil,
				Price = { currency = if offer.currency == "marks" then "huntmarks" else "gold", amount = price },
				Icon = offerIcon(offer, lvl, classId),
				Tip = if grant then nil else name,
				TipDetails = gearLine,
				Badge = if isOwned then "✓" else `{n}/{offer.limit}`,
				Dim = isOwned or not ok,
				Note = table.concat(notes, " · "),
				Actions = if isOwned
					then {}
					else {
						{
							Text = Text.get(use, "wanderer.buy"),
							Disabled = not ok or not here or waiting,
							Run = function()
								buy(offer, name, price, visit)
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
				{ currency = "huntmarks", amount = Contracts.stateOf({ contract = use(contract) }).marks },
			}
		end),
		-- where he stands and how long (or where next); away from him, that buying works only next to him
		Line = scope:Computed(function(use): string?
			if use(visitIndex) ~= nil and use(props.NpcId) ~= Npcs.WANDERER.id then
				return Text.get(use, "wanderer.window.atMerchant")
			end
			return use(header)
		end),
		LineColor = scope:Computed(function(use): Color3?
			local away = use(visitIndex) ~= nil and use(props.NpcId) ~= Npcs.WANDERER.id
			return if away then Theme.Paper.Warning else nil
		end),
		Empty = Text.T(scope, "wanderer.error.gone"),
	})
end

return WanderingMerchantWindow
