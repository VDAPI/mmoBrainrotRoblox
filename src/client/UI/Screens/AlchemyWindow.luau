--!strict
-- Alchemist window (DESIGN §10): recipes grouped by tab, locked ones show the required level, each row shows the
-- ingredients owned / needed, gold and brewing time with "Order". On the right the queue: 3 (VIP 4) slots with
-- progress bars, countdowns, "Collect all".
-- Owner 2026-11-10 (UI plan L10): the queue scrolls between its title and "Odbierz wszystko" pinned to the bottom, so
-- on a phone the button no longer covers the third slot; the parts stand where Logic/GearLayout.alchemy puts them,
-- from the window content's measured size (UI/ViewSize: without the window's opening motion, review 2026-11-10).
-- Adoption stage (UI package D after C, 2026-11-10): "Odbierz wszystko" stands in the window's Footer (pinned under
-- the content, outside its scroll) under the queue, and the orders are list rows (Components/ListRow `Tall`: the name
-- over the time left, a progress line along the bottom) instead of 84-px cards, so a phone shows two of them.
-- Review 2026-11-11: the orders' names are Small 17 (ListRow `Dense`; at Body 20 every blessing read
-- "Błogosławieństw…") in a queue 300 px wide where the recipes keep their room (Logic/GearLayout.alchemy).
-- ALCH-1 (alchemia wariant B, owner 2026-12-15): three alchemists, one window. It shows the groups of the NPC it was
-- opened at (Data/Recipes.groupsOf) as its tabs; Ysolde's blessings are five line tiles, the tier pills I..V (like the
-- forge's rarity pills), the effect in short with the full numbers under (i) and the chosen blessing's row (audit P1).
-- Rows show their ingredients as chips with the item's icon (audit P8, like GearLayout.CRAFT). The footer holds the
-- order size x1 / x3 / x5 (audit P3: one queue place, cost, time and result x n) and "Tylko gotowe" (audit P6).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Blessings = require(ReplicatedStorage.Shared.Data.Blessings)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local ListRow = require(script.Parent.Parent.Components.ListRow)
local NetCall = require(script.Parent.Parent.NetCall)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Recipes = require(ReplicatedStorage.Shared.Data.Recipes)
local Segmented = require(script.Parent.Parent.Components.Segmented)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Stats = require(ReplicatedStorage.Shared.Data.Stats)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Toggle = require(script.Parent.Parent.Components.Toggle)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ViewSize = require(script.Parent.Parent.ViewSize)
local Window = require(script.Parent.Parent.Components.Window)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
}

-- the body's size on PC (1000 x 680, above the footer) until it is measured
local AREA_PC = { w = 956, h = 524 }
-- an order's icon in its list row (ListRow `Tall`, 64 high), with room on its left for the row's bar
local ICON = 44
-- the tier pills' labels (a blessing's tier is its rarity, 1..5)
local ROMAN = { "I", "II", "III", "IV", "V" }

type Layout = Fusion.Computed<GearLayout.Alchemy>

-- What the rows read; they are rebuilt with it (the forge's crafting list does the same).
type Ctx = {
	level: number,
	inventory: any,
	gold: number,
	size: number, -- the order size chosen in the footer (Data/Recipes.ORDER_SIZES)
	width: number, -- the rows' width (the list's, less its scroll bar's padding)
}

-- Final UI review 2026-11-11: an order's name in the queue. A resistance elixir has a short one ("Eliksir na ogień",
-- whole in a phone's 270-px queue, where the four full names all read "Eliksir Odporności …"); its icon's tooltip keeps
-- the full name.
local function orderName(use: Fusion.Use, recipe: Recipes.Recipe): string
	-- 2026-12-10: the everlasting dungeon stones too ("Wieczny: Jaskinia Mchów")
	return if recipe.group == "elixir" or recipe.short
		then Text.get(use, `alchemy.queue.{recipe.id}`)
		else ItemText.get(use, recipe.result.id)
end

-- The position and the size of one of the layout's rects, following it.
local function placed(
	scope: Scope,
	layout: Layout,
	pick: (GearLayout.Alchemy) -> GearLayout.Rect
): (Fusion.Computed<UDim2>, Fusion.Computed<UDim2>)
	return scope:Computed(function(use): UDim2
		local r = pick(use(layout))
		return UDim2.fromOffset(r.left, r.top)
	end),
		scope:Computed(function(use): UDim2
			local r = pick(use(layout))
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end)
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

local invoke = NetCall.invokeExtra

-- Whether the character can order `recipe` now at the order size `n`: its level, every ingredient and the gold.
local function canBrew(ctx: Ctx, recipe: Recipes.Recipe, n: number): boolean
	if ctx.level < recipe.level or ctx.gold < recipe.gold * n then
		return false
	end
	for _, ingredient in recipe.ingredients do
		-- owner 2026-12-15: a stand-in (fishing find) counts too, up to its cap x n
		local have = count(ctx.inventory, ingredient.id)
		if ingredient.alt then
			have += math.min(count(ctx.inventory, ingredient.alt), (ingredient.altMax or 0) * n)
		end
		if have < ingredient.n * n then
			return false
		end
	end
	return true
end

-- The brewing time in words where it is whole minutes ("15 min"; "15:00" read as an hour of the day).
local function duration(seconds: number): string
	if seconds >= 60 and seconds < 3600 and seconds % 60 == 0 then
		return Text.now("hud.fx.min", { n = seconds // 60 })
	end
	return Time.format(seconds)
end

-- An ingredient chip (audit P8): the item's small slot (its tooltip says where it comes from) and "have/need" in green
-- or red; the count shows at most what is needed, so three chips keep one line on a phone.
local function chip(
	s: Scope,
	recipe: Recipes.Recipe,
	order: number,
	itemId: string,
	have: number,
	need: number,
	icon: number
): Instance
	return s:New("Frame")({
		Name = itemId,
		LayoutOrder = order,
		Size = UDim2.fromScale(0, 1),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		[Children] = {
			ItemSlot(s, {
				SlotId = `view:alchemymat:{recipe.id}:{itemId}`,
				Item = ItemRoll.makeStack(itemId, 1, `alchemymat:{itemId}`),
				Size = icon,
				Position = UDim2.new(0, 0, 0.5, -icon / 2),
			}),
			s:New("TextLabel")({
				Position = UDim2.fromOffset(icon + 3, 0),
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = `{Format.number(math.min(have, need))}/{Format.number(need)}`,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = if have >= need then Theme.Paper.Success else Theme.Paper.Danger,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
		},
	})
end

-- "Zleć" of a row or of the footer: orders `recipe` x n at the NPC the window is open at.
local function startOrder(props: Props, recipe: Recipes.Recipe, n: number)
	local npcId = Fusion.peek(props.NpcId)
	if not npcId then
		return
	end
	task.spawn(function()
		if invoke("StartRecipe", npcId, recipe.id, n) then
			Sounds.play("click")
			Toast.push(Text.now("alchemy.started", { name = ItemText.name(recipe.result.id) }), "success")
		end
	end)
end

-- How much of `ingredient` the character has for an order of `n` (its stand-in counted up to its share).
local function haveOf(ctx: Ctx, ingredient: Recipes.Ingredient, n: number): number
	return count(ctx.inventory, ingredient.id)
		+ (if ingredient.alt then math.min(count(ctx.inventory, ingredient.alt), (ingredient.altMax or 0) * n) else 0)
end

-- "Wymaga poziomu 60" in place of a locked recipe's ingredients.
local function lockedLine(s: Scope, recipe: Recipes.Recipe): Instance
	return s:New("TextLabel")({
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = Text.now("tooltip.requiresLevel", { level = recipe.level }),
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Danger,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

local function ingredientChips(s: Scope, ctx: Ctx, recipe: Recipes.Recipe, n: number, icon: number): { Instance }
	if ctx.level < recipe.level then
		return { lockedLine(s, recipe) }
	end
	local out: { Instance } = {}
	for i, ingredient in recipe.ingredients do
		table.insert(out, chip(s, recipe, i, ingredient.id, haveOf(ctx, ingredient, n), ingredient.n * n, icon))
	end
	return out
end

-- One recipe row (ALCH-1, GearLayout.alchemyRow): the result, its name and the brewing time, the ingredient chips
-- under them (the required level instead while locked), the gold over "Zleć" on the right; everything x the order size.
local function recipeRow(s: Scope, props: Props, ctx: Ctx, recipe: Recipes.Recipe, order: number): Instance
	local A = GearLayout.ALCHEMY
	local R = GearLayout.alchemyRow(ctx.width)
	local height, icon = A.row, A.icon
	local n = Recipes.orderSize(recipe, ctx.size)
	local locked = ctx.level < recipe.level
	local ready = canBrew(ctx, recipe, n)
	local amount = recipe.result.n * n
	local pad = (height - icon) / 2
	local x = R.x
	local top = 6 -- the name's line

	local chips = ingredientChips(s, ctx, recipe, n, R.chip)
	local name = ItemText.name(recipe.result.id)
	if amount > 1 then
		name ..= ` ×{amount}`
	end
	return s:New("Frame")({
		Name = recipe.id,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, height),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if locked then 0.75 else 0.4,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			ItemSlot(s, {
				SlotId = `view:alchemy:{recipe.id}`,
				Item = ItemRoll.makeStack(recipe.result.id, amount, `preview:{recipe.id}`),
				Size = icon,
				Position = UDim2.fromOffset(pad, pad),
			}),
			s:New("TextLabel")({
				Name = "Name",
				Position = UDim2.fromOffset(x, top),
				Size = UDim2.fromOffset(R.name, 26),
				BackgroundTransparency = 1,
				Text = name,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = if locked then Theme.Paper.TextMuted else Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			s:New("TextLabel")({
				Name = "Time",
				Position = UDim2.fromOffset(x + R.name, top),
				Size = UDim2.fromOffset(A.time, 26),
				BackgroundTransparency = 1,
				Text = duration(recipe.time * n),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			s:New("Frame")({
				Name = "Ingredients",
				Position = UDim2.fromOffset(x, top + 30),
				Size = UDim2.fromOffset(R.chips, height - 36 - pad),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, A.chipGap),
					}),
					chips :: any,
				},
			}),
			LeadIcon(
				s,
				s:New("TextLabel")({
					Name = "Gold",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -A.edge, 0, top - 2),
					Size = UDim2.fromOffset(A.order, 24),
					BackgroundTransparency = 1,
					Text = Format.number(recipe.gold * n),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if ctx.gold >= recipe.gold * n then Theme.Paper.Heading else Theme.Paper.Danger,
					TextXAlignment = Enum.TextXAlignment.Right,
				}),
				{ Currency = "gold" }
			),
			Button(s, {
				AnchorPoint = Vector2.new(1, 1),
				Position = UDim2.new(1, -A.edge, 1, -4),
				Size = UDim2.fromOffset(A.order, A.orderButton),
				Variant = "primary",
				Text = Text.T(s, "alchemy.order"),
				Disabled = not ready,
				OnClick = function()
					startOrder(props, recipe, n)
				end,
			}),
		},
	})
end

-- A blessing's stats in Data/Stats order.
local function sortedStats(def: Blessings.BlessingDef): { string }
	local keys = {}
	for stat in def.stats do
		table.insert(keys, stat)
	end
	table.sort(keys, function(a, b)
		local da, db = Stats.get(a), Stats.get(b)
		local oa, ob = if da then da.order else 0, if db then db.order else 0
		if oa ~= ob then
			return oa < ob
		end
		return a < b
	end)
	return keys
end

local function suffix(stat: string): string
	local def = Stats.get(stat)
	return if (def and def.format == "pct") or stat == "atkSpeed" then "%" else ""
end

-- "+500 HP · +16 SIŁ · +6% szyb." (audit P1): the effect in short, on the line over the row.
local function effectShort(use: Fusion.Use, def: Blessings.BlessingDef): string
	local parts = {}
	for _, stat in sortedStats(def) do
		table.insert(parts, `+{def.stats[stat]}{suffix(stat)} {Text.get(use, `alchemy.stat.{stat}`)}`)
	end
	return table.concat(parts, " · ")
end

-- The full numbers under (i): every stat with its name (Data/Stats), the duration and the one-at-a-time rule.
local function effectLong(use: Fusion.Use, def: Blessings.BlessingDef): string
	local parts = {}
	for _, stat in sortedStats(def) do
		local meta = Stats.get(stat)
		local label = if meta then Text.get(use, meta.nameKey) else Text.get(use, `alchemy.stat.{stat}`)
		table.insert(parts, `+{def.stats[stat]}{suffix(stat)} {label}`)
	end
	return Text.get(use, "alchemy.bless.info", { stats = table.concat(parts, ", "), min = Blessings.DURATION // 60 })
end

-- Ysolde's chosen blessing (GearLayout.alchemyBless): what it is, how long it brews and what it gives; under it the
-- ingredients, one in a line with their names where there is room (`tall`), else chips. "Zleć" is in the footer.
local function blessCard(
	s: Scope,
	use: Fusion.Use,
	ctx: Ctx,
	recipe: Recipes.Recipe,
	def: Blessings.BlessingDef,
	layout: GearLayout.AlchemyBless
): Instance
	local A = GearLayout.ALCHEMY
	local tall = layout.tall
	local height = layout.row.bottom - layout.row.top
	local locked = ctx.level < recipe.level
	local n = Recipes.orderSize(recipe, ctx.size)
	local amount = recipe.result.n * n
	local icon = if tall then A.tallIcon else A.icon
	local pad = if tall then A.tallPad else (height - icon) / 2
	local x = A.tallPad + icon + (if tall then 16 else 12)
	local top = if tall then A.tallPad + 8 else 6
	local name = ItemText.name(recipe.result.id)
	if amount > 1 then
		name ..= ` ×{amount}`
	end
	local parts: { Instance } = {
		s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
		ItemSlot(s, {
			SlotId = `view:alchemy:{recipe.id}`,
			Item = ItemRoll.makeStack(recipe.result.id, amount, `preview:{recipe.id}`),
			Size = icon,
			Position = UDim2.fromOffset(A.tallPad, pad),
		}),
		s:New("TextLabel")({
			Name = "Name",
			Position = UDim2.fromOffset(x, top),
			Size = UDim2.new(1, -x - A.timeShort - A.edge, 0, 28),
			BackgroundTransparency = 1,
			Text = name,
			FontFace = if tall then Theme.Fonts.Display else Theme.Fonts.BodyBold,
			TextSize = if tall then Theme.TextSize.Large else Theme.TextSize.Body,
			TextColor3 = if locked then Theme.Paper.TextMuted elseif tall then Theme.Paper.Heading else Theme.Paper.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
		s:New("TextLabel")({
			Name = "Time",
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.new(1, -A.edge, 0, top),
			Size = UDim2.fromOffset(A.timeShort, 28),
			BackgroundTransparency = 1,
			Text = duration(recipe.time * n),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.TextMuted,
			TextXAlignment = Enum.TextXAlignment.Right,
		}),
		s:New("TextLabel")({
			Name = "Effect",
			Position = UDim2.fromOffset(x, top + (if tall then 38 else 27)),
			Size = UDim2.new(1, -x - A.edge - 36, 0, A.effect),
			BackgroundTransparency = 1,
			Text = effectShort(use, def),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = if tall then Theme.TextSize.Body else Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Success,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
		InfoTip.new(s, {
			Text = effectLong(use, def),
			Title = Text.get(use, def.nameKey),
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.new(1, -A.edge, 0, top + (if tall then 38 else 29)),
		}),
	}
	local below = if tall then 2 * A.tallPad + A.tallIcon else 60
	local list: { Instance }
	if tall and not locked then
		list = {}
		for i, ingredient in recipe.ingredients do
			local have, need = haveOf(ctx, ingredient, n), ingredient.n * n
			table.insert(
				list,
				s:New("Frame")({
					Name = ingredient.id,
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, A.tallLine),
					BackgroundColor3 = Theme.Paper.Sunken,
					BackgroundTransparency = 0.35,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						ItemSlot(s, {
							SlotId = `view:alchemymat:{recipe.id}:{ingredient.id}`,
							Item = ItemRoll.makeStack(ingredient.id, 1, `alchemymat:{ingredient.id}`),
							Size = A.tallSlot,
							Position = UDim2.fromOffset(7, (A.tallLine - A.tallSlot) / 2),
						}),
						s:New("TextLabel")({
							Name = "Name",
							Position = UDim2.fromOffset(A.tallSlot + 20, 0),
							Size = UDim2.new(1, -A.tallSlot - 20 - A.time - 12, 1, 0),
							BackgroundTransparency = 1,
							Text = ItemText.name(ingredient.id),
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						s:New("TextLabel")({
							Name = "Count",
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, -12, 0, 0),
							Size = UDim2.new(0, A.time, 1, 0),
							BackgroundTransparency = 1,
							Text = `{Format.number(math.min(have, need))}/{Format.number(need)}`,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = if have >= need then Theme.Paper.Success else Theme.Paper.Danger,
							TextXAlignment = Enum.TextXAlignment.Right,
						}),
					},
				})
			)
		end
	else
		list = ingredientChips(s, ctx, recipe, n, layout.chip)
	end
	table.insert(
		parts,
		s:New("Frame")({
			Name = "Ingredients",
			Position = UDim2.fromOffset(if tall then pad else x, below),
			Size = UDim2.new(1, if tall then -2 * pad else -x, 1, -below - (if tall then pad else 6)),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = if tall then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, if tall then GearLayout.GAP else A.chipGap),
				}),
				list :: any,
			},
		})
	)
	return s:New("Frame")({
		Name = "Row",
		Position = UDim2.fromOffset(Theme.Stroke.Room, layout.row.top + Theme.Stroke.Room),
		Size = UDim2.new(1, -2 * Theme.Stroke.Room, 0, height - 2 * Theme.Stroke.Room),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if locked then 0.75 else 0.4,
		[Children] = parts,
	})
end

-- A strip of equal buttons in `rect` (the lines' tiles, the tier pills).
local function strip(s: Scope, name: string, rect: GearLayout.Rect, children: { Instance }): Instance
	return s:New("Frame")({
		Name = name,
		Position = UDim2.fromOffset(Theme.Stroke.Room, rect.top + Theme.Stroke.Room),
		Size = UDim2.new(1, GearLayout.GAP - 2 * Theme.Stroke.Room, 0, rect.bottom - rect.top),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GearLayout.GAP),
			}),
			children :: any,
		},
	})
end

-- The order size x1 / x3 / x5: beside "Zleć" in Ysolde's row or in the footer, the same quiet strip in both.
local function sizeStrip(s: Scope, size: Fusion.Value<number>, position: UDim2, anchor: Vector2): Instance
	local options: { Segmented.Option } = {}
	for _, n in Recipes.ORDER_SIZES do
		table.insert(options, { value = tostring(n), label = `×{n}` })
	end
	return Segmented(s, {
		Name = "Sizes",
		AnchorPoint = anchor,
		Position = position,
		Size = UDim2.fromOffset(GearLayout.ALCHEMY.sizeSeg, GearLayout.ALCHEMY.orderButton),
		Options = options,
		Selected = s:Computed(function(use): string
			return tostring(use(size))
		end),
		OnChange = function(value: string)
			size:set(tonumber(value) or 1)
		end,
	})
end

-- Ysolde (audit P1): the five lines as tiles, the tier pills under them, the effect in short (the numbers under (i))
-- and the chosen blessing's row.
local function blessView(
	scope: Scope,
	ctxOf: (use: Fusion.Use) -> Ctx,
	line: Fusion.Value<string>,
	tier: Fusion.Value<number>
): Instance
	-- start at the highest tier the character may order
	do
		local current = Fusion.peek(State.Value({ "character", "level" })) or 1
		for t = 1, #ROMAN do
			local recipe = Recipes.get(`blessing_{Blessings.lines[1]}_{t}`)
			if recipe and recipe.level <= current then
				tier:set(t)
			end
		end
	end
	local view = ViewSize.new(scope)
	local parts = scope:Computed(function(use): GearLayout.AlchemyBless
		local area = use(view.size)
		return GearLayout.alchemyBless(area or { w = 640, h = AREA_PC.h })
	end)
	local content = scope:Computed(function(use, s: Scope): { Instance }
		local ctx = ctxOf(use)
		local P = use(parts)
		local chosenLine, chosenTier = use(line), use(tier)
		local out: { Instance } = {}

		local tiles: { Instance } = {}
		for i, id in Blessings.lines do
			local item = Items.get(`blessing_{id}_1`)
			local color = if item then Theme.tint(item.icon.color) else Theme.Paper.Accent
			local chosen = id == chosenLine
			table.insert(
				tiles,
				s:New("TextButton")({
					Name = id,
					LayoutOrder = i,
					Size = UDim2.new(1 / #Blessings.lines, -GearLayout.GAP, 1, 0),
					AutoButtonColor = true,
					BackgroundColor3 = if chosen then Theme.Paper.Selected else Theme.Paper.Raised,
					BackgroundTransparency = if chosen then 0.1 else 0.4,
					Text = "",
					[Fusion.OnEvent("Activated")] = function()
						Sounds.play("click")
						line:set(id)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						-- gold for the choice, like the tier pills under them (the line's own red read as an error)
						s:New("UIStroke")({
							Color = if chosen then Theme.Brass.Bright else color,
							Thickness = if chosen then 2 else 1,
							Transparency = if chosen then 0 else 0.5,
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						}),
						-- the line's blessing itself (the item's own picture, its glyph without the atlas)
						ItemIcon(s, {
							Def = item,
							AnchorPoint = Vector2.new(0.5, 0),
							Position = UDim2.new(0.5, 0, 0, 1),
							Size = UDim2.fromOffset(28, 28),
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(2, 28),
							Size = UDim2.new(1, -4, 0, 24),
							BackgroundTransparency = 1,
							Text = Text.get(use, `alchemy.line.{id}`),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if chosen then Theme.Paper.Heading else Theme.Paper.Text,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
					},
				})
			)
		end
		table.insert(out, strip(s, "Lines", P.tiles, tiles))

		-- the tier pills (the forge's rarity pills, owner 2026-12-11): a locked tier says its level
		local pills: { Instance } = {}
		for t, label in ROMAN do
			local look = Rarities.get(t)
			local recipe = Recipes.get(`blessing_{chosenLine}_{t}`)
			local open = recipe ~= nil and recipe.level <= ctx.level
			local chosen = t == chosenTier
			local pill = s:New("TextButton")({
				Name = `Tier{t}`,
				LayoutOrder = t,
				Size = UDim2.new(1 / #ROMAN, -GearLayout.GAP, 1, 0),
				AutoButtonColor = true,
				BackgroundColor3 = look.color,
				BackgroundTransparency = if chosen then 0.65 elseif open then 0.85 else 0.94,
				Text = if open
					then label
					else Text.get(
						use,
						"alchemy.tier.locked",
						{ tier = label, level = if recipe then recipe.level else 0 }
					),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				-- the tier's colour is on the pill; a grey "I" read as locked
				TextColor3 = if chosen
					then Theme.Paper.Heading
					elseif open then Theme.Paper.Text
					else Theme.mix(Theme.Paper.Text, Theme.Paper.TextMuted, 0.4),
				[Fusion.OnEvent("Activated")] = function()
					Sounds.play("click")
					tier:set(t)
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					s:New("UIStroke")({
						Color = if chosen then Theme.Brass.Bright else look.color,
						Thickness = if chosen then 2 else 1,
						-- the rare pill's own yellow read as a second gold choice
						Transparency = if chosen then 0 else 0.6,
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					}),
				},
			})
			table.insert(
				pills,
				if open
					then pill
					else LeadIcon(
						s,
						pill,
						{ Key = UiArt.hud("lock"), Glyph = "■", Color = Theme.Paper.TextMuted, Side = 14 }
					)
			)
		end
		table.insert(out, strip(s, "Tiers", P.pills, pills))

		local def = Blessings.of(chosenLine, chosenTier)
		local recipe = Recipes.get(`blessing_{chosenLine}_{chosenTier}`)
		if recipe and def then
			table.insert(out, blessCard(s, use, ctx, recipe, def, P))
		end
		return out
	end)
	local root = scope:New("Frame")({
		Name = "Blessings",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = { view.ruler, content :: any },
	})
	view.watch(root)
	return root
end

-- Fabian and Orvel: their group tabs over the scrolling list of rows ("Tylko gotowe" keeps only what can be ordered
-- now at the chosen size).
local function listView(
	scope: Scope,
	props: Props,
	groups: { Recipes.Group },
	onlyReady: Fusion.Value<boolean>,
	ctxOf: (use: Fusion.Use) -> Ctx
): Instance
	local group = scope:Value(groups[1] :: string)
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local ctx = ctxOf(use)
		local selected = use(group)
		local filter = use(onlyReady)
		local recipes = {}
		for _, recipe in Recipes.list do
			if recipe.group == selected then
				if not filter or canBrew(ctx, recipe, Recipes.orderSize(recipe, ctx.size)) then
					table.insert(recipes, recipe)
				end
			end
		end
		table.sort(recipes, function(a, b)
			if a.level ~= b.level then
				return a.level < b.level
			end
			return a.id < b.id
		end)
		local list = {}
		for i, recipe in recipes do
			table.insert(list, recipeRow(s, props, ctx, recipe, i))
		end
		if #list == 0 then
			table.insert(
				list,
				s:New("TextLabel")({
					Name = "Empty",
					Size = UDim2.new(1, 0, 0, 60),
					BackgroundTransparency = 1,
					Text = Text.get(use, "alchemy.empty.ready"),
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.TextMuted,
				})
			)
		end
		return list
	end)
	local tabs = {}
	for _, id in groups do
		table.insert(tabs, { id = id :: string, label = Text.T(scope, `alchemy.group.{id}`) })
	end
	return scope:New("Frame")({
		Name = "List",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			Tabs(scope, {
				Selected = group,
				Tabs = tabs,
			}),
			-- the group tabs fit or scroll sideways (Components/Tabs; tests/gearlayout.spec checks the strip)
			scope:New("ScrollingFrame")({
				Position = UDim2.fromOffset(0, GearLayout.tabsTop()),
				Size = UDim2.new(1, 0, 1, -GearLayout.tabsTop()),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, GearLayout.ALCHEMY.gap),
					}),
					scope:New("UIPadding")({
						PaddingRight = UDim.new(0, GearLayout.ALCHEMY.inset),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
					}),
					rows :: any,
				},
			}),
		},
	})
end

-- The queue's title and rows, and "Odbierz wszystko" for the window's footer.
local function queuePanel(scope: Scope, props: Props, layout: Layout): ({ Instance }, Instance)
	local queue = State.Value({ "character", "alchemy" })
	local now = scope:Value(Clock.now())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= 0.25 then
				accumulator = 0
				now:set(Clock.now())
			end
		end)
	)

	local function collect()
		local npcId = Fusion.peek(props.NpcId)
		if not npcId then
			return
		end
		task.spawn(function()
			local ok, n = invoke("CollectAlchemy", npcId)
			if ok then
				Sounds.play("potion")
				Toast.push(Text.now("alchemy.collected", { n = n or 1 }), "success")
			end
		end)
	end

	local slots = scope:Computed(function(use, s: Scope): { Instance }
		local list = {}
		local orders = use(queue) or {}
		for index = 1, Recipes.QUEUE_SLOTS_VIP do
			local order = orders[index]
			local recipe = order and Recipes.get(order.recipeId)
			if recipe and order then
				local readyAt = order.readyAt
				-- ALCH-1: an order of n takes n times the time and gives n times the result
				local n = Recipes.orderSize(recipe, order.n)
				local progress = s:Computed(function(use2): number
					return Time.progress(order, recipe.time * n, use2(now))
				end)
				local ready = s:Computed(function(use2): boolean
					return readyAt <= use2(now)
				end)
				local sub = s:Computed(function(use2): string
					if use2(ready) then
						return `<font color="{Theme.hex(Theme.Paper.Success)}">{Text.get(use2, "alchemy.ready.short")}</font>`
					end
					return Time.format(Time.remaining(readyAt, use2(now)))
				end)
				table.insert(
					list,
					ListRow(s, {
						Name = `Order{index}`,
						LayoutOrder = index,
						Index = index,
						Tall = true,
						Dense = true,
						Inset = ICON + 4,
						RichText = true,
						Text = orderName(use, recipe),
						Sub = sub,
						[Children] = {
							ItemSlot(s, {
								SlotId = `view:queue:{index}`,
								Item = ItemRoll.makeStack(recipe.result.id, recipe.result.n * n, `queue:{index}`),
								Size = ICON,
								Position = UDim2.fromOffset(Theme.Padding.Small + 4, (GearLayout.ROW_TALL - ICON) / 2),
							}),
							-- the progress line along the row's bottom, under the time left
							s:New("Frame")({
								Name = "Progress",
								AnchorPoint = Vector2.new(0, 1),
								Position = UDim2.new(0, ICON + 16, 1, -4),
								Size = UDim2.new(1, -(ICON + 24), 0, 4),
								BackgroundColor3 = Theme.Paper.Rule,
								BorderSizePixel = 0,
								[Children] = s:New("Frame")({
									Size = s:Computed(function(use2): UDim2
										return UDim2.fromScale(use2(progress), 1)
									end),
									BackgroundColor3 = s:Computed(function(use2): Color3
										return if use2(ready) then Theme.Paper.Success else Theme.Paper.Accent
									end),
									BorderSizePixel = 0,
								}),
							}),
						},
					})
				)
			elseif index <= Recipes.QUEUE_SLOTS or orders[index] ~= nil then
				table.insert(
					list,
					ListRow(s, {
						Name = `Order{index}`,
						LayoutOrder = index,
						Index = 2, -- the free places look the same
						Tall = true,
						Dense = true,
						Muted = true,
						Text = Text.get(use, "alchemy.emptySlot"),
					})
				)
			end
		end
		return list
	end)

	local anyReady = scope:Computed(function(use): boolean
		return #Time.readyItems(use(queue) or {}, use(now)) > 0
	end)

	local titleAt, titleSize = placed(scope, layout, function(l)
		return l.title
	end)
	local queueAt, queueSize = placed(scope, layout, function(l)
		return l.queue
	end)
	-- in the window's footer, under the queue (GearLayout.alchemy: the queue's width, the row's height)
	local collectAt, collectSize = placed(scope, layout, function(l)
		return l.collect
	end)
	local collectButton = Button(scope, {
		Name = "CollectAll",
		Position = collectAt,
		Size = collectSize,
		Variant = "primary",
		Text = Text.T(scope, "alchemy.collectAll"),
		-- with no order there is nothing to collect: the largest button of the window stood there dead
		Visible = scope:Computed(function(use): boolean
			return next(use(queue) or {}) ~= nil
		end),
		Disabled = scope:Computed(function(use): boolean
			return not use(anyReady)
		end),
		OnClick = collect,
	})
	return {
		scope:New("TextLabel")({
			Name = "QueueTitle",
			Position = titleAt,
			Size = titleSize,
			BackgroundTransparency = 1,
			Text = Text.T(scope, "alchemy.queue"),
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		-- the orders scroll; "Odbierz wszystko" stands in the window's footer under them
		scope:New("ScrollingFrame")({
			Name = "Queue",
			Position = queueAt,
			Size = queueSize,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, GearLayout.ALCHEMY.gap),
				}),
				scope:New("UIPadding")({ PaddingRight = UDim.new(0, 8) }),
				slots :: any,
			},
		}),
	},
		collectButton
end

local function AlchemyWindow(scope: Scope, props: Props): Window.Parts
	local level = State.Value({ "character", "level" })
	local inventory = State.Value({ "character", "inventory" })
	local gold = State.Value({ "character", "gold" })
	local size = scope:Value(1)
	local onlyReady = scope:Value(false)
	-- Ysolde's choice (blessView; the footer's "Zleć" on a phone orders it)
	local line = scope:Value(Blessings.lines[1])
	local tier = scope:Value(1)

	-- the recipes and the queue (GearLayout.alchemy) from the body's own size, above the footer
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): GearLayout.Alchemy
		return GearLayout.alchemy(use(view.size) or AREA_PC)
	end)
	local recipesAt, recipesSize = placed(scope, layout, function(l)
		return l.recipes
	end)
	local function ctxOf(use: Fusion.Use): Ctx
		local recipes = use(layout).recipes
		return {
			level = use(level) or 1,
			inventory = use(inventory),
			gold = use(gold) or 0,
			size = use(size),
			width = recipes.right - recipes.left - GearLayout.ALCHEMY.inset - Theme.Stroke.Room,
		}
	end

	-- ALCH-1: the groups of the NPC the window is open at (Data/Recipes.groupsOf); its view is rebuilt for another
	local groups = scope:Computed(function(use): { Recipes.Group }
		return Recipes.groupsOf(use(props.NpcId))
	end)
	local blessing = scope:Computed(function(use): boolean
		local list = use(groups)
		return #list == 1 and list[1] == "blessing"
	end)
	local content = scope:Computed(function(use, s: Scope): Instance?
		local list = use(groups)
		if #list == 0 then
			return nil
		elseif use(blessing) then
			return blessView(s, ctxOf, line, tier)
		end
		return listView(s, props, list, onlyReady, ctxOf)
	end)

	local queueParts, collectButton = queuePanel(scope, props, layout)
	local root = scope:New("Frame")({
		Name = "Alchemy",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			scope:New("Frame")({
				Name = "Recipes",
				Position = recipesAt,
				Size = recipesSize,
				BackgroundTransparency = 1,
				[Children] = content :: any,
			}),
			queueParts :: any,
		},
	})
	view.watch(root)

	-- the footer (GearLayout.alchemy): the order size, "Tylko gotowe" (not at Ysolde) and "Odbierz wszystko"
	local picked = scope:Computed(function(use): Recipes.Recipe?
		return Recipes.get(`blessing_{use(line)}_{use(tier)}`)
	end)
	local sizesAt, sizesSize = placed(scope, layout, function(l)
		return l.sizes
	end)
	local filterAt, filterSize = placed(scope, layout, function(l)
		return l.filter
	end)
	local footer = scope:New("Frame")({
		Name = "AlchemyFooter",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Sizes",
				Position = sizesAt,
				Size = sizesSize,
				BackgroundTransparency = 1,
				[Children] = sizeStrip(scope, size, UDim2.fromScale(0, 0.5), Vector2.new(0, 0.5)),
			}),
			Button(scope, {
				Name = "Order",
				-- at the end of the card over it, the price on it
				AnchorPoint = Vector2.new(1, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(layout).recipes.right, 0.5, 0)
				end),
				Size = UDim2.fromOffset(GearLayout.ALCHEMY.orderPrice, GearLayout.ALCHEMY.orderButton),
				Variant = "price",
				Visible = blessing,
				Text = Text.T(scope, "alchemy.order"),
				Price = scope:Computed(function(use): string?
					local recipe = use(picked)
					return if recipe then Format.number(recipe.gold * Recipes.orderSize(recipe, use(size))) else nil
				end),
				PriceCurrency = "gold",
				PriceShort = scope:Computed(function(use): boolean
					local recipe = use(picked)
					return recipe ~= nil and (use(gold) or 0) < recipe.gold * Recipes.orderSize(recipe, use(size))
				end),
				Disabled = scope:Computed(function(use): boolean
					local recipe = use(picked)
					local ctx = ctxOf(use)
					return recipe == nil or not canBrew(ctx, recipe, Recipes.orderSize(recipe, ctx.size))
				end),
				OnClick = function()
					local recipe = Fusion.peek(picked)
					if recipe then
						startOrder(props, recipe, Recipes.orderSize(recipe, Fusion.peek(size)))
					end
				end,
			}),
			scope:New("Frame")({
				Name = "Filter",
				Position = filterAt,
				Size = filterSize,
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(blessing)
				end),
				[Children] = Toggle(scope, {
					Value = onlyReady,
					Label = Text.T(scope, "alchemy.filter.ready"),
					Size = UDim2.fromScale(1, 1),
				}),
			}),
			collectButton,
		},
	})
	return { Content = root, Footer = footer }
end

return AlchemyWindow
