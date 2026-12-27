--!strict
-- The arena window's "Arena shop" tab (S128; a module of its own since the shop audit 2026-12-15): Data/Arena.SHOP drawn
-- by Components/VendorShop like every NPC that sells items, with the server's own check (Logic/ArenaRules.canBuyShop).
-- Shop audit 2026-12-15 (owner accepted):
--   * one counter: a card with a weekly limit says what is left ("2/2" on its corner and "2/2 left this week" on the
--     bar), the same as the Huntmaster;
--   * the shelf: the blessings are one card per line, its rarity picked by the bar's buttons; the essences outside the
--     character's level band are hidden (like the Huntmaster's);
--   * a week line over the shelf: the tokens of the week against the cap, the daily bonus left and when the limits
--     start over (Monday 00:00 UTC);
--   * a goal: one arena look (the cheapest one not owned until the player picks another with "Goal") with a bar of the
--     tokens against its price; the pick lasts the play session;
--   * "Preview" on a look opens the wardrobe with it tried on (props.Preview, UI/WardrobeStart.try).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local ArenaRules = require(ReplicatedStorage.Shared.Logic.ArenaRules)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Blessings = require(ReplicatedStorage.Shared.Data.Blessings)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local DyeLook = require(script.Parent.Parent.Parent.DyeLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TimeText = require(script.Parent.Parent.Parent.TimeText)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local VendorShop = require(script.Parent.Parent.Parent.Components.VendorShop)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use
type Entry = Arena.ArenaShopEntry

export type Props = {
	Arena: Fusion.UsedAs<any>, -- character.arena (never nil)
	Clock: Fusion.UsedAs<number>,
	Owned: Fusion.UsedAs<any>, -- account.cosmetics.owned
	Level: Fusion.UsedAs<number>,
	AtMaster: Fusion.UsedAs<boolean>,
	Buy: (entry: Entry, name: string) -> (),
	ErrorText: (key: string) -> string,
	Preview: ((cosmeticId: string) -> ())?,
	Low: Fusion.UsedAs<boolean>, -- a phone: no goal row (the card keeps its star), so the shelf shows a row of cards
}

local WEEK_LINE = 22 -- the week line's height
local GOAL_ROW = 26 -- the goal row's height
local GAP = 6
local SMALL_BUTTON = 120 -- the bar's buttons of a blessing's rarity, the goal and the preview

-- the goal picked in this play session (a look's key; nil: the cheapest one not owned)
local pickedGoal: string? = nil

-- The shown name of an entry (items through ItemText, cosmetics their name key).
local function shopName(use: Use, entry: Entry): string
	if entry.kind == "item" then
		local name = ItemText.get(use, entry.id)
		local n = entry.n or 1
		return if n > 1 then Text.get(use, "arena.shop.stack", { name = name, n = n }) else name
	end
	local def = Cosmetics.get(entry.id)
	return if def then Text.get(use, def.nameKey) else entry.id
end

-- The card's icon: an item's slot (its tooltip with the stats), a cosmetic's picture.
local function shopIcon(entry: Entry): (s: Scope, size: number) -> Instance
	return function(s: Scope, size: number): Instance
		if entry.kind == "item" then
			return ItemSlot(s, {
				SlotId = `view:arenashop:{entry.key}`,
				Item = ItemRoll.makeStack(entry.id, entry.n or 1, `preview:{entry.key}`),
				Size = size,
				TooltipCtx = { merchantOpen = false, hints = false },
			})
		end
		local def = Cosmetics.get(entry.id)
		if def and def.dye then
			return DyeLook.icon(s, def, size) -- in the colour it has on the worn outfit
		end
		return ArtIcon(s, {
			Key = s:Computed(function(use): string?
				return UiArtState.cosmetic(use, entry.id)
			end),
			Glyph = if def then def.icon else "?",
			GlyphColor = if def then Theme.readable(def.color, "paper", 3) else Theme.Paper.Text,
			Size = UDim2.fromOffset(size, size),
		})
	end
end

-- Whether an entry belongs on the shelf at `level`: an essence only inside its level band.
local function offered(entry: Entry, level: number): boolean
	if entry.level ~= nil and level < entry.level then
		return false
	end
	return entry.maxLevel == nil or level <= entry.maxLevel
end

-- The blessings of one line, index = rarity (Data/Arena keys "blessing_<line>_<rarity>", all up to the shop's top).
local function blessingsOf(line: string): { Entry }
	local out: { Entry } = {}
	for rarity = 1, Arena.SHOP_MAX_BLESSING_RARITY do
		local entry = Arena.shopOf(`blessing_{line}_{rarity}`)
		if entry == nil then
			break
		end
		out[rarity] = entry
	end
	return out
end

-- The goal: the picked look while it is not owned, else the cheapest look not owned (nil when all are owned).
local function goalOf(owned: { [string]: boolean }, picked: string?): Entry?
	local best: Entry? = nil
	for _, entry in Arena.SHOP do
		if entry.group == "look" and owned[entry.id] ~= true then
			if entry.key == picked then
				return entry
			end
			if best == nil or entry.price < (best :: Entry).price then
				best = entry
			end
		end
	end
	return best
end

local ArenaShop = {}

-- the most the week line and the goal row take over the vendor (the arena window's least page height)
ArenaShop.HEAD = WEEK_LINE + GOAL_ROW + 2 * GAP

function ArenaShop.new(scope: Scope, props: Props): { Instance }
	local goalKey = scope:Value(pickedGoal)
	local function setGoal(key: string)
		pickedGoal = key
		goalKey:set(key)
	end
	local ownedSet = scope:Computed(function(use): { [string]: boolean }
		local value = use(props.Owned)
		return if type(value) == "table" then value else {}
	end)
	local goal = scope:Computed(function(use): Entry?
		return goalOf(use(ownedSet), use(goalKey))
	end)
	local head = scope:Computed(function(use): number
		return WEEK_LINE + GAP + (if use(goal) and not use(props.Low) then GOAL_ROW + GAP else 0)
	end)
	-- the week changes once a week, so the shelf is not rebuilt by the clock
	local week = scope:Computed(function(use): number
		return ArenaRules.weekOf(use(props.Clock))
	end)

	local groups = scope:Computed(function(use): { VendorShop.Group }
		local out: { VendorShop.Group } = {}
		for _, group in Arena.SHOP_GROUPS do
			-- 2026-12-09: the new groups say what they are behind an "i"
			local info = if group == "upgrade" or group == "look" then Text.get(use, `arena.shop.info.{group}`) else nil
			table.insert(out, { Id = group, Title = Text.get(use, `arena.shop.group.{group}`), Info = info })
		end
		return out
	end)

	local entries = scope:Computed(function(use): { VendorShop.Entry }
		local w = use(week)
		local t = Fusion.peek(props.Clock)
		local a = use(props.Arena)
		local owned = use(ownedSet)
		local level = use(props.Level)
		local char = { level = level, arena = a }
		local atMaster = use(props.AtMaster)
		local goalEntry = use(goal)
		local out: { VendorShop.Entry } = {}
		local blessingsDone = false
		for _, entry in Arena.SHOP do
			if entry.group == "blessing" then
				-- one card per line, built once for all lines
				if not blessingsDone then
					blessingsDone = true
					for _, line in Blessings.lines do
						local list = blessingsOf(line)
						local first = list[1]
						if first == nil then
							continue
						end
						local actions: { VendorShop.Action } = {}
						local anyOk = false
						local firstErr: string? = nil
						for rarity, b in list do
							local ok, err = ArenaRules.canBuyShop(b, char, owned, t)
							anyOk = anyOk or ok
							if not ok and firstErr == nil then
								firstErr = err
							end
							local def = Rarities.list[rarity]
							local bName = shopName(use, b)
							table.insert(actions, {
								Text = Text.get(use, "arena.shop.rarityBuy", {
									rarity = if def then Text.get(use, def.nameKey) else "",
									price = b.price,
								}),
								Width = SMALL_BUTTON,
								Disabled = not ok or not atMaster,
								Run = function()
									props.Buy(b, bName)
								end,
							})
						end
						table.insert(out, {
							Key = `blessing:{line}`,
							Group = "blessing",
							Name = Text.get(use, `blessing.{line}`),
							Price = { currency = "token", amount = first.price },
							Icon = shopIcon(first),
							Dim = not anyOk,
							Note = if anyOk or firstErr == nil
								then Text.get(use, "arena.shop.pickRarity")
								else VendorShop.red(props.ErrorText(firstErr :: string)),
							Actions = actions,
						})
					end
				end
				continue
			end
			if not offered(entry, level) then
				continue
			end
			local name = shopName(use, entry)
			local isOwned = entry.kind == "cosmetic" and owned[entry.id] == true
			local ok, err = ArenaRules.canBuyShop(entry, char, owned, t)
			local badge: string? = nil
			local notes: { string } = {}
			if isOwned then
				badge = "✓"
				table.insert(notes, Text.get(use, "arena.shop.owned"))
			else
				-- one counter everywhere: what is left of the weekly limit, on the corner and on the bar
				if entry.weeklyLimit then
					local left = ArenaRules.shopLeft(a, entry, w)
					badge = `{left}/{entry.weeklyLimit}`
					table.insert(notes, Text.get(use, "arena.shop.weekly", { left = left, limit = entry.weeklyLimit }))
				end
				if not ok and err and err ~= "arena.shop.error.weekly" then
					table.insert(notes, VendorShop.red(props.ErrorText(err)))
				end
			end
			local isGoal = goalEntry ~= nil and goalEntry.key == entry.key
			if isGoal then
				badge = "★"
			end
			local actions: { VendorShop.Action } = {}
			if not isOwned then
				table.insert(actions, {
					Text = Text.get(use, "arena.shop.buy"),
					Disabled = not ok or not atMaster,
					Run = function()
						props.Buy(entry, name)
					end,
				})
			end
			if entry.group == "look" and not isOwned then
				local preview = props.Preview
				if preview then
					table.insert(actions, {
						Text = Text.get(use, "arena.shop.preview"),
						Variant = "secondary",
						Width = SMALL_BUTTON,
						Run = function()
							preview(entry.id)
						end,
					})
				end
				table.insert(actions, {
					Text = Text.get(use, "arena.shop.setGoal"),
					Variant = "secondary",
					Width = SMALL_BUTTON,
					Disabled = isGoal,
					Run = function()
						setGoal(entry.key)
					end,
				})
			end
			table.insert(out, {
				Key = entry.key,
				Group = entry.group :: string,
				Name = name,
				Price = { currency = "token", amount = entry.price },
				Icon = shopIcon(entry),
				Tip = if entry.kind == "item" then nil else name,
				Badge = badge,
				Dim = isOwned or not ok,
				Note = if #notes > 0 then table.concat(notes, " · ") else nil,
				Actions = actions,
			})
		end
		return out
	end)

	-- the week line: the tokens of the week, the daily bonus left, when the limits start over
	local weekLine = scope:New("TextLabel")({
		Name = "Week",
		Size = UDim2.new(1, -110, 0, WEEK_LINE), -- the wallet stands at its right end
		BackgroundTransparency = 1,
		RichText = true,
		TextTruncate = Enum.TextTruncate.AtEnd,
		Text = scope:Computed(function(use): string
			if not use(props.AtMaster) then
				return Text.get(use, "arena.shop.atMaster")
			end
			local a = use(props.Arena)
			local t = use(props.Clock)
			local parts = {
				`<b>{Text.get(use, "arena.tokens.week", { n = ArenaRules.weekTokens(a, t), cap = Arena.tokensWeekCap })}</b>`,
			}
			local dailyLeft = math.max(0, Arena.TOKENS.firstMatches - ArenaRules.dailyCount(a, Time.dayNumber(t)))
			if dailyLeft > 0 then
				table.insert(parts, Text.get(use, "arena.tokens.bonusLeft", { n = dailyLeft }))
			end
			local left = Time.weekStart(ArenaRules.weekOf(t) + 1) - t
			table.insert(parts, Text.get(use, "arena.shop.reset", { time = TimeText.left(use, left) }))
			return table.concat(parts, " · ")
		end),
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(props.AtMaster) then Theme.Paper.Text else Theme.Paper.Warning
		end),
		TextXAlignment = Enum.TextXAlignment.Left,
	})

	-- the goal row: the look, a bar of the tokens against its price
	local goalRow = scope:Computed(function(use, s: Scope): Instance?
		local entry = use(goal)
		if entry == nil or use(props.Low) then
			return nil
		end
		local e = entry :: Entry
		local tokens = tonumber(use(props.Arena).tokens) or 0
		local missing = math.max(0, e.price - tokens)
		local label = Text.get(use, "arena.shop.goal", { name = shopName(use, e) })
		return s:New("Frame")({
			Name = "Goal",
			Position = UDim2.fromOffset(0, WEEK_LINE + GAP),
			Size = UDim2.new(1, 0, 0, GOAL_ROW),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					Padding = UDim.new(0, 10),
				}),
				s:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.fromScale(0, 1),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundTransparency = 1,
					Text = label,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Heading,
				}),
				Bar(s, {
					LayoutOrder = 2,
					Value = math.min(tokens, e.price),
					Max = e.price,
					Color = Theme.Paper.Success,
					ShowNumbers = true,
					Size = UDim2.new(0.35, 0, 0, 18),
					Name = "Progress",
				}),
				s:New("TextLabel")({
					LayoutOrder = 3,
					Size = UDim2.fromScale(0, 1),
					AutomaticSize = Enum.AutomaticSize.X,
					BackgroundTransparency = 1,
					Text = Text.get(use, "arena.shop.goalReady"),
					Visible = missing == 0, -- before it the bar's "0 / 1 000" says it
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Success,
				}),
			},
		})
	end)

	local wallet = scope:Computed(function(use): { VendorShop.Price }
		return { { currency = "token", amount = tonumber(use(props.Arena).tokens) or 0 } }
	end)
	return {
		weekLine,
		VendorShop.wallet(scope, wallet, {
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, 0, 0, WEEK_LINE / 2),
		}),
		goalRow :: any,
		scope:New("Frame")({
			Name = "Vendor",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(head))
			end),
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 1, -use(head))
			end),
			BackgroundTransparency = 1,
			[Children] = VendorShop.new(scope, {
				Groups = groups,
				Entries = entries,
				Wallet = wallet,
				Bare = true,
			}),
		}),
	}
end

return ArenaShop
