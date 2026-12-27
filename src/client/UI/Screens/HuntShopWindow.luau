--!strict
-- The Huntmaster's shop (S134k, docs/DESIGN-15.md §3.3, Data/HuntShop): the Hunter's Marks on top, the groups
-- (supplies, essence, chests, cosmetics), every entry with its icon, price, the weekly limit "n/max" and why it cannot
-- be bought now (Logic/HuntShop.canBuy: the server's own rule, `huntshop.error.*`). Buying works only at the
-- Huntmaster (the window opens from his dialog and closes when the player walks away); a chest asks first. Chests and
-- essence come bound, potions, stones and blessings free (owner 2026-10-31, Data/Binding).
-- Owner 2026-12-09 ("the same interface at every trader, the goods grouped by theme"): drawn by Components/VendorShop
-- like every NPC that sells items (the groups one under another, no tabs; a card's bar under them).
-- Hunter A P5: the Trophy entries (cosmetics and untradeable dyes) are priced in Trophies (character.hunt,
-- Logic/Trophies); the wallet shows both currencies and the line the Trophies gained this week out of the cap.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Data = require(ReplicatedStorage.Shared.Data.HuntShop)
local DyeLook = require(script.Parent.Parent.DyeLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HuntShop = require(ReplicatedStorage.Shared.Logic.HuntShop)
local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local RarityFrame = require(script.Parent.Parent.Components.RarityFrame)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Trophies = require(ReplicatedStorage.Shared.Logic.Trophies)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local VendorShop = require(script.Parent.Parent.Components.VendorShop)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	NpcId: Fusion.UsedAs<string?>, -- the NPC the player talks to (NpcController.Current)
	ShowModal: (spec: Modal.Spec) -> (),
}

-- The shown name of an entry at a level ("Large Healing Potion ×5", "Hunter's Chest", a cosmetic's name).
local function entryName(use: Use, entry: Data.Entry, level: number, classId: string): string
	local grant = HuntShop.grant(entry, level, classId)
	if grant then
		local name = ItemText.get(use, grant.id)
		return if grant.n > 1 then Text.get(use, "huntshop.stack", { name = name, n = grant.n }) else name
	elseif entry.kind == "chest" then
		return Text.get(use, `item.{entry.key}.name`)
	end
	local def = Cosmetics.get(entry.id)
	return if def then Text.get(use, def.nameKey) else entry.id
end

-- The card's icon: the granted item's slot (its tooltip with the stats), a chest in its rarity's colour, a cosmetic (a
-- dye in the colour it has on the worn outfit: UI/DyeLook).
local function entryIcon(
	entry: Data.Entry,
	level: number,
	classId: string
): (s: Fusion.Scope<typeof(Fusion)>, size: number) -> Instance
	return function(s: Scope, size: number): Instance
		local grant = HuntShop.grant(entry, level, classId)
		if grant then
			return ItemSlot(s, {
				SlotId = `view:huntshop:{entry.key}`,
				Item = ItemRoll.makeStack(grant.id, grant.n, `preview:{entry.key}`),
				Size = size,
				TooltipCtx = { merchantOpen = false, hints = false },
			})
		elseif entry.kind == "chest" then
			local rarity = HuntShop.chestRarity(entry) or Rarities.UNIQUE
			-- both chests share the picture: the frame of what is inside tells them apart
			return s:New("Frame")({
				Name = "Chest",
				Size = UDim2.fromOffset(size, size),
				BackgroundColor3 = Theme.Paper.Raised,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					RarityFrame.back(s, { Rarity = rarity, Size = size, Surface = "paper" }),
					RarityFrame.stroke(s, {
						Rarity = rarity,
						Size = size,
						EmptyColor = Theme.Paper.Border,
						EmptyTransparency = 0.2,
					}),
					RarityFrame.front(s, { Rarity = rarity, Size = size, Surface = "paper" }),
					ArtIcon(s, {
						Size = UDim2.fromOffset(size, size),
						Key = UiArt.hudIcon("login"), -- the treasure chest
						ImageScale = 0.8,
						Glyph = "▣",
						GlyphColor = ItemText.rarityName(rarity, "paper"),
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Hero },
					}),
				} :: any,
			})
		end
		return DyeLook.icon(s, assert(Cosmetics.get(entry.id)), size)
	end
end

-- The rules' wallet: the marks and weekly counter of the contracts and the Trophies (Logic/HuntShop.Wallet).
local function walletOf(contract: any, hunt: any): HuntShop.Wallet
	local state = Contracts.stateOf({ contract = contract })
	return { marks = state.marks, shopWeek = state.shopWeek, trophies = Trophies.normalize(hunt).trophies }
end

local function priceOf(entry: Data.Entry, amount: number): VendorShop.Price
	return { currency = if HuntShop.currencyOf(entry) == "trophy" then "trophy" else "huntmarks", amount = amount }
end

local function HuntShopWindow(scope: Scope, props: Props): Fusion.Child
	local contract = State.Value({ "character", "quests", "contract" })
	local hunt = State.Value({ "character", "hunt" })
	local level = State.Value({ "character", "level" })
	local class = State.Value({ "character", "class" })
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local busy = scope:Value(false)

	local function buy(entry: Data.Entry, name: string, price: number)
		local npcId = Fusion.peek(props.NpcId)
		if not npcId or Fusion.peek(busy) then
			return
		end
		local function send(): (boolean, string?)
			busy:set(true)
			local ok, err = Net.Invoke("HuntShopBuy", npcId, entry.key, 1)
			busy:set(false)
			if ok then
				Sounds.play("buy")
				Toast.push(Text.now("huntshop.bought", { name = name }), "success")
				return true, nil
			end
			Sounds.play("error")
			return false, Text.now(err or "error.internal")
		end
		if entry.kind == "chest" then
			local marks = Contracts.stateOf({ contract = Fusion.peek(contract) }).marks
			-- owner 2026-11-10 (too much text): the question and the price stay on top, what the chest holds goes
			-- under the modal's "Więcej ›" (a modal body is at most 90 characters, its details 240)
			props.ShowModal({
				Title = Text.now("huntshop.title"),
				Message = Text.now("huntshop.confirm", { name = name, price = price, left = marks - price }),
				Details = Text.now(`item.{entry.key}.desc`),
				ConfirmText = Text.now("huntshop.buy"),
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

	local groups = scope:Computed(function(use): { VendorShop.Group }
		local out: { VendorShop.Group } = {}
		for _, group in Data.GROUPS do
			table.insert(out, { Id = group, Title = Text.get(use, `huntshop.group.{group}`) })
		end
		return out
	end)

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local state = walletOf(use(contract), use(hunt))
		local lvl = use(level) or 1
		local classId = use(class) or "Warrior"
		local ownedMap = use(owned)
		local ownedSet: { [string]: boolean } = if type(ownedMap) == "table" then ownedMap else {}
		local here = use(props.NpcId) == Contracts.HUNTMASTER
		local waiting = use(busy)
		local week = Time.weekNumber(Clock.now())
		local out: { VendorShop.Entry } = {}
		for _, entry in Data.ENTRIES do
			if not HuntShop.offered(entry, lvl) then
				continue
			end
			local price = HuntShop.priceAt(entry, lvl)
			local name = entryName(use, entry, lvl, classId)
			local isOwned = entry.kind == "cosmetic" and ownedSet[entry.id] == true
			local ok, err = HuntShop.canBuy(entry, state, lvl, week, 1, ownedSet)
			local notes: { string } = {}
			local badge: string? = nil
			if entry.weeklyLimit then
				-- shop audit 2026-12-15: one counter everywhere, what is left (the arena shop's too)
				local n = math.max(0, entry.weeklyLimit - HuntShop.boughtThisWeek(entry, state, week))
				badge = `{n}/{entry.weeklyLimit}`
				table.insert(notes, Text.get(use, "huntshop.weekly", { n = n, max = entry.weeklyLimit }))
			end
			if isOwned then
				badge = "✓"
				table.insert(notes, Text.get(use, "huntshop.owned"))
			elseif not ok and err then
				local key = if err == "huntshop.error.level" then "huntshop.fromLevel" else err
				table.insert(notes, VendorShop.red(Text.get(use, key, { level = entry.minLevel or 1 })))
			end
			local grant = HuntShop.grant(entry, lvl, classId)
			table.insert(out, {
				Key = entry.key,
				Group = entry.group :: string,
				Name = name,
				NameColor = if entry.kind == "chest"
					then ItemText.rarityName(HuntShop.chestRarity(entry) or Rarities.UNIQUE, "paper")
					else nil,
				Price = priceOf(entry, price),
				Icon = entryIcon(entry, lvl, classId),
				Tip = if grant then nil else name,
				TipDetails = if entry.kind == "chest" then Text.get(use, `item.{entry.key}.desc`) else nil,
				Badge = badge,
				Dim = isOwned or not ok,
				Note = table.concat(notes, " · "),
				Actions = if isOwned
					then {}
					else {
						{
							Text = Text.get(use, "huntshop.buy"),
							Disabled = not ok or not here or waiting,
							Run = function()
								buy(entry, name, price)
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
			local wallet = walletOf(use(contract), use(hunt))
			return {
				{ currency = "huntmarks", amount = wallet.marks },
				{ currency = "trophy", amount = wallet.trophies or 0 },
			}
		end),
		Line = scope:Computed(function(use): string?
			if use(props.NpcId) ~= Contracts.HUNTMASTER then
				return Text.get(use, "huntshop.atHuntmaster")
			end
			local got = Trophies.weekGot(use(hunt), Clock.now())
			return Text.get(use, "huntshop.trophies", { n = got, cap = HunterRules.Trophies.weeklyCap })
		end),
		LineColor = scope:Computed(function(use): Color3?
			return if use(props.NpcId) == Contracts.HUNTMASTER then nil else Theme.Paper.Warning
		end),
	})
end

return HuntShopWindow
