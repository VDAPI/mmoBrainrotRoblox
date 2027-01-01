--!strict
-- alchemia: kociol (2026-12-15): the Cauldron of Experiments' window (Data/Experiments, Logic/Experiment), two tabs:
--   * Kocioł: three ingredient slots over the cost and "Warz", the ingredients of the backpack beside them (a click
--     puts one in, a click on a filled slot takes it out). While the cauldron bubbles a bar runs; then the result:
--     the discovery in the potion's colour, or the Murky Brew. The rules are behind one (i).
--   * Księga: the 30 pages of the Book of Alchemy in order. A found page: the potion, its ingredients and "Uwarz"
--     (the server picks the ingredients); an empty page: its hint (the second one once the day gave it, ★ for today's).
-- The server checks everything (ExperimentService); the window only asks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local CauldronState = require(script.Parent.Parent.CauldronState)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Experiment = require(ReplicatedStorage.Shared.Logic.Experiment)
local Experiments = require(ReplicatedStorage.Shared.Data.Experiments)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemRoll = require(ReplicatedStorage.Shared.Logic.ItemRoll)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ViewSize = require(script.Parent.Parent.ViewSize)
local Window = require(script.Parent.Parent.Components.Window)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	-- asks the server to brew `ids` (or the found recipe `known`); the controller keeps the result back
	Brew: (ids: { string }?, known: string?) -> (),
}

local SLOT = 96 -- an ingredient slot of the cauldron
local PICK = 64 -- an ingredient of the backpack
local PICK_GAP = 8
local ROW = 72 -- a page of the book

local function count(inv: any, itemId: string): number
	local n = 0
	for _, item in inv or {} do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

local function label(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for k, v in props do
		base[k] = v
	end
	return scope:New("TextLabel")(base)
end

local function preview(itemId: string, key: string): any
	return ItemRoll.makeStack(itemId, 1, `preview:cauldron:{key}`)
end

-- The brew tab -------------------------------------------------------------------------------------------------------

local function ingredientSlot(scope: Scope, index: number): Instance
	local picked = scope:Computed(function(use): string?
		return use(CauldronState.Picked)[index]
	end)
	-- the third ingredient is optional: its empty slot stands back
	local optional = scope:Computed(function(use): boolean
		return index > Experiments.MIN_INGREDIENTS and use(picked) == nil
	end)
	return scope:New("Frame")({
		Name = `Slot{index}`,
		LayoutOrder = index,
		Size = UDim2.fromOffset(SLOT, SLOT),
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({
				Color = scope:Computed(function(use): Color3
					return if use(optional) then Theme.Paper.Border else Theme.Brass.Frame
				end),
				Thickness = scope:Computed(function(use): number
					return if use(optional) then Theme.Stroke.Thin else Theme.Stroke.Normal
				end),
				Transparency = scope:Computed(function(use): number
					return if use(optional) then 0.4 else 0
				end),
			}),
			label(scope, {
				Size = UDim2.fromScale(1, 1),
				Text = "+",
				TextSize = Theme.TextSize.Title,
				TextColor3 = Theme.Paper.TextMuted,
				TextTransparency = if index > Experiments.MIN_INGREDIENTS then 0.4 else 0,
				TextXAlignment = Enum.TextXAlignment.Center,
				Visible = scope:Computed(function(use): boolean
					return use(picked) == nil
				end),
			}),
			scope:Computed(function(use, s: Scope): Instance?
				local id = use(picked)
				if not id then
					return nil
				end
				return ItemSlot(s, {
					SlotId = `view:cauldron:slot{index}`,
					Item = preview(id, `slot{index}`),
					Size = SLOT - 16,
					Position = UDim2.fromOffset(8, 8),
				})
			end) :: any,
			scope:New("TextButton")({
				Name = "Take",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = "",
				ZIndex = 5,
				[OnEvent("Activated")] = function()
					if Fusion.peek(CauldronState.Brewing) then
						return
					end
					local list = table.clone(Fusion.peek(CauldronState.Picked))
					if list[index] then
						table.remove(list, index)
						CauldronState.Picked:set(list)
					end
				end,
			}),
		},
	})
end

-- The brewing column's height: the head, the slots, the status, the bar and the button.
local HEAD_TOP = 6 -- as the backpack panel's heading
local BREW_H = 52 + SLOT + 90 + Theme.Size.ButtonHeight + 6
local FLASK, FLASK_ROOM = 148, 172 -- where the window is high enough (PC): the flask over its fire, under the slots

local function pickList(scope: Scope): Instance
	local inventory = State.Value({ "character", "inventory" })
	local tiles = scope:Computed(function(use, s: Scope): { Instance }
		local counts: { [string]: number } = {}
		for _, item in use(inventory) or {} do
			if Experiment.isIngredient(item.id) then
				counts[item.id] = (counts[item.id] or 0) + item.n
			end
		end
		local ids: { string } = {}
		for id in counts do
			table.insert(ids, id)
		end
		table.sort(ids, function(a, b): boolean
			local da, db = Items.get(a), Items.get(b)
			local ta, tb = if da then da.type else "", if db then db.type else ""
			if ta ~= tb then
				return ta < tb
			end
			local la, lb = if da then da.tier or 0 else 0, if db then db.tier or 0 else 0
			if la ~= lb then
				return la < lb
			end
			return a < b
		end)
		local out: { Instance } = {}
		for i, id in ids do
			local chosen = s:Computed(function(use2): boolean
				return table.find(use2(CauldronState.Picked), id) ~= nil
			end)
			table.insert(
				out,
				s:New("Frame")({
					Name = id,
					LayoutOrder = i,
					BackgroundTransparency = 1,
					[Children] = {
						ItemSlot(s, {
							SlotId = `view:cauldron:{id}`,
							Item = ItemRoll.makeStack(id, counts[id], `preview:cauldron:pick:{id}`),
							Size = PICK,
						}),
						s:New("Frame")({
							Name = "Chosen",
							Size = UDim2.fromScale(1, 1),
							BackgroundColor3 = Theme.Shade,
							BackgroundTransparency = 0.45,
							Visible = chosen,
							ZIndex = 4,
							[Children] = {
								s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
								s:New("UIStroke")({ Color = Theme.Paper.Success, Thickness = 2 }),
								label(s, {
									Size = UDim2.fromScale(1, 1),
									Text = "✓",
									TextSize = Theme.TextSize.Title,
									TextColor3 = Theme.Paper.Success,
									TextXAlignment = Enum.TextXAlignment.Center,
									ZIndex = 5,
								}),
							},
						}),
						s:New("TextButton")({
							Name = "Pick",
							Size = UDim2.fromScale(1, 1),
							BackgroundTransparency = 1,
							Text = "",
							ZIndex = 6,
							[OnEvent("Activated")] = function()
								if Fusion.peek(CauldronState.Brewing) then
									return
								end
								local list = table.clone(Fusion.peek(CauldronState.Picked))
								local at = table.find(list, id)
								if at then
									table.remove(list, at)
								elseif #list < Experiments.MAX_INGREDIENTS then
									table.insert(list, id)
								end
								CauldronState.Picked:set(list)
							end,
						}),
					},
				})
			)
		end
		return out
	end)
	-- the grid stands in the middle of the panel: as many whole columns as fit, the rest shared by both sides (a
	-- UIGridLayout alone would centre a short last row on its own)
	local view = ViewSize.new(scope)
	local side = scope:Computed(function(use): UDim
		local size = use(view.size)
		local w = if size then size.w else 0
		local columns = math.max(1, math.floor((w - 2 * Theme.Padding.Medium + PICK_GAP) / (PICK + PICK_GAP)))
		return UDim.new(0, math.max(Theme.Stroke.Room, math.floor((w - columns * (PICK + PICK_GAP) + PICK_GAP) / 2)))
	end)
	local panel = scope:New("Frame")({
		Name = "Backpack",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromScale(0.5, 1),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = 0.3,
		[Children] = {
			view.ruler,
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			label(scope, {
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(use(side), UDim.new(0, 6))
				end),
				Size = UDim2.new(1, -28, 0, 32),
				Text = Text.T(scope, "cauldron.backpack"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
			}),
			label(scope, {
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(use(side), UDim.new(0, 44))
				end),
				Size = UDim2.new(1, -28, 0, 28),
				Text = Text.T(scope, "cauldron.noIngredients"),
				TextColor3 = Theme.Paper.TextMuted,
				Visible = scope:Computed(function(use): boolean
					return #use(tiles) == 0
				end),
			}),
			scope:New("ScrollingFrame")({
				Position = UDim2.fromOffset(0, 44),
				Size = UDim2.new(1, 0, 1, -52),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				ScrollBarImageColor3 = Theme.Brass.Frame,
				[Children] = {
					scope:New("UIGridLayout")({
						CellSize = UDim2.fromOffset(PICK, PICK),
						CellPadding = UDim2.fromOffset(PICK_GAP, PICK_GAP),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					scope:New("UIPadding")({ PaddingTop = UDim.new(0, 4), PaddingLeft = side }),
					tiles :: any,
				},
			}),
		},
	})
	view.watch(panel)
	return panel
end

local function brewTab(scope: Scope, props: Props, visible: Fusion.UsedAs<boolean>): Instance
	local level = State.Value({ "character", "level" })
	local gold = State.Value({ "character", "gold" })
	local cost = scope:Computed(function(use): number
		return Experiment.goldCost(use(level) or 1)
	end)
	local progress = scope:Value(0)
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			local brewing = Fusion.peek(CauldronState.Brewing)
			if brewing then
				progress:set(math.clamp(1 - (brewing.endsAt - os.clock()) / brewing.seconds, 0, 1))
			end
		end)
	)
	local slots: { Instance } = {}
	for i = 1, Experiments.MAX_INGREDIENTS do
		table.insert(slots, ingredientSlot(scope, i))
	end
	local status = scope:Computed(function(use): string
		if use(CauldronState.Brewing) then
			return Text.get(use, "cauldron.bubbling")
		end
		local result = use(CauldronState.Result)
		if result then
			if result.found and result.id then
				local recipe = Experiments.get(result.id)
				local name = if recipe then ItemText.get(use, recipe.itemId) else ""
				local color = if recipe then recipe.color else Theme.hex(Theme.Paper.Text)
				local key = if result.page then "cauldron.result.found" else "cauldron.result.again"
				return `<font color="{color}">{Text.get(use, key, { name = name })}</font>`
			end
			return Text.get(use, "cauldron.result.murky")
		end
		return Text.get(use, "cauldron.pick")
	end)
	local view = ViewSize.new(scope)
	local lift = scope:Computed(function(use): number
		local size = use(view.size)
		return if size and size.h >= BREW_H + HEAD_TOP + FLASK_ROOM then FLASK_ROOM else 0
	end)
	local root = scope:New("Frame")({
		Name = "Brew",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = {
			view.ruler,
			scope:New("Frame")({
				Name = "Cauldron",
				-- from the top: its heading in line with the backpack's
				Position = UDim2.fromOffset(0, HEAD_TOP),
				Size = UDim2.new(0.5, -14, 1, -HEAD_TOP),
				BackgroundTransparency = 1,
				[Children] = {
					-- a tall window: the group keeps together
					scope:New("UISizeConstraint")({
						MaxSize = scope:Computed(function(use): Vector2
							return Vector2.new(math.huge, BREW_H + use(lift))
						end),
					}),
					ArtIcon(scope, {
						Name = "Flask",
						Key = UiArt.hudIcon("alchemy"),
						Glyph = "",
						AnchorPoint = Vector2.new(0.5, 0),
						Position = UDim2.new(0.5, 0, 0, 52 + SLOT + 18),
						Size = UDim2.fromOffset(FLASK, FLASK),
						Visible = scope:Computed(function(use): boolean
							return use(lift) > 0
						end),
					}) :: any,
					scope:New("Frame")({
						Name = "Head",
						Size = UDim2.new(1, 0, 0, 32),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Center,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								Padding = UDim.new(0, 8),
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							label(scope, {
								LayoutOrder = 1,
								Size = UDim2.fromScale(0, 1),
								AutomaticSize = Enum.AutomaticSize.X,
								Text = Text.T(scope, "cauldron.ingredients"),
								FontFace = Theme.Fonts.Display,
								TextSize = Theme.TextSize.Large,
								TextColor3 = Theme.Paper.Heading,
							}),
							InfoTip.new(scope, {
								LayoutOrder = 2,
								Text = Text.T(scope, "cauldron.info", {
									min = Experiments.MIN_INGREDIENTS,
									max = Experiments.MAX_INGREDIENTS,
									gold = Experiments.GOLD_PER_LEVEL,
								}),
							}),
						},
					}),
					scope:New("Frame")({
						Name = "Slots",
						Position = UDim2.fromOffset(0, 52),
						Size = UDim2.new(1, 0, 0, SLOT),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Center,
								Padding = UDim.new(0, 18),
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							slots :: any,
						},
					}),
					label(scope, {
						Name = "Status",
						Position = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(0, 52 + SLOT + 22 + use(lift))
						end),
						Size = UDim2.new(1, 0, 0, 28),
						RichText = true,
						Text = status,
						FontFace = Theme.Fonts.BodyBold,
						TextXAlignment = Enum.TextXAlignment.Center,
					}),
					scope:New("Frame")({
						Name = "Bar",
						Position = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(24, 52 + SLOT + 56 + use(lift))
						end),
						Size = UDim2.new(1, -48, 0, 10),
						BackgroundColor3 = Theme.Paper.Sunken,
						Visible = scope:Computed(function(use): boolean
							return use(CauldronState.Brewing) ~= nil
						end),
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("Frame")({
								Size = scope:Computed(function(use): UDim2
									return UDim2.fromScale(use(progress), 1)
								end),
								BackgroundColor3 = Theme.Paper.Success,
								[Children] = {
									scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
								},
							}),
						},
					}),
					Button(scope, {
						Name = "BrewButton",
						AnchorPoint = Vector2.new(0.5, 1),
						Position = UDim2.new(0.5, 0, 1, -6),
						Size = UDim2.fromOffset(240, Theme.Size.ButtonHeight),
						-- the cost stands on the button (on a phone its own line lay over the status)
						Variant = "price",
						Text = Text.T(scope, "cauldron.brew"),
						Price = scope:Computed(function(use): string?
							return Format.number(use(cost))
						end),
						PriceCurrency = "gold",
						PriceShort = scope:Computed(function(use): boolean
							return (use(gold) or 0) < use(cost)
						end),
						Disabled = scope:Computed(function(use): boolean
							return use(CauldronState.Brewing) ~= nil
								or #use(CauldronState.Picked) < Experiments.MIN_INGREDIENTS
								or (use(gold) or 0) < use(cost)
						end),
						OnClick = function()
							local list = Fusion.peek(CauldronState.Picked)
							if #list >= Experiments.MIN_INGREDIENTS then
								props.Brew(table.clone(list), nil)
							end
						end,
					}),
				},
			}),
			pickList(scope),
		},
	})
	view.watch(root)
	return root
end

-- The book tab ---------------------------------------------------------------------------------------------------------

local function pageRow(scope: Scope, props: Props, page: Experiment.Page, number: number): Instance
	local recipe = Experiments.get(page.id) :: Experiments.Recipe
	local inventory = State.Value({ "character", "inventory" })
	local gold = State.Value({ "character", "gold" })
	local level = State.Value({ "character", "level" })
	local focus = scope:Computed(function(use): boolean
		return use(CauldronState.Focus) == page.id
	end)
	local icon: Instance
	if page.found then
		icon = ItemSlot(scope, {
			SlotId = `view:cauldron:page:{page.id}`,
			Item = preview(recipe.itemId, `page:{page.id}`),
			Size = 52,
			Position = UDim2.fromOffset(10, 10),
		})
	else
		icon = scope:New("Frame")({
			Position = UDim2.fromOffset(10, 10),
			Size = UDim2.fromOffset(52, 52),
			BackgroundColor3 = Theme.Paper.Sunken,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1 }),
				label(scope, {
					Size = UDim2.fromScale(1, 1),
					Text = "?",
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Title,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Center,
				}),
			},
		})
	end
	local title = scope:Computed(function(use): string
		if page.found then
			return `<font color="{recipe.color}">{ItemText.get(use, recipe.itemId)}</font>`
		end
		return Text.get(use, "cauldron.page", { n = number })
	end)
	local line = scope:Computed(function(use): string
		if page.found then
			local inv = use(inventory)
			local parts: { string } = {}
			for _, id in recipe.ingredients do
				local color = if count(inv, id) > 0 then Theme.Paper.Success else Theme.Paper.Danger
				table.insert(parts, `<font color="{Theme.hex(color)}">{ItemText.get(use, id)}</font>`)
			end
			return table.concat(parts, " + ")
		end
		local hint = Text.get(use, `cauldron.hint.{page.id}.{page.hint}`)
		return hint
	end)
	local canBrew = scope:Computed(function(use): boolean
		if not page.found or use(CauldronState.Brewing) then
			return false
		end
		local inv = use(inventory)
		for _, id in recipe.ingredients do
			if count(inv, id) < 1 then
				return false
			end
		end
		return (use(gold) or 0) >= Experiment.goldCost(use(level) or 1)
	end)
	local brew: any = nil
	if page.found then
		brew = Button(scope, {
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.new(1, -12, 0.5, 0),
			Size = UDim2.fromOffset(136, 48),
			Variant = "primary",
			Text = Text.T(scope, "cauldron.brewKnown"),
			Disabled = scope:Computed(function(use): boolean
				return not use(canBrew)
			end),
			OnClick = function()
				props.Brew(nil, page.id)
			end,
		})
	end
	return scope:New("Frame")({
		Name = page.id,
		LayoutOrder = number,
		Size = UDim2.new(1, 0, 0, ROW),
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(focus) then Theme.Paper.Selected else Theme.Paper.Raised
		end),
		BackgroundTransparency = if page.found then 0.25 else 0.55,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			icon,
			label(scope, {
				Position = UDim2.fromOffset(74, 8),
				Size = UDim2.new(1, -(74 + 160), 0, 26),
				RichText = true,
				Text = title,
				FontFace = Theme.Fonts.BodyBold,
				TextColor3 = if page.found then Theme.Paper.Text else Theme.Paper.TextMuted,
			}),
			label(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -12, 0, 8),
				Size = UDim2.fromOffset(60, 26),
				Text = `Lv {recipe.level}`,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Right,
				Visible = not page.found,
			}),
			LeadIcon(
				scope,
				label(scope, {
					Position = UDim2.fromOffset(74, 36),
					Size = UDim2.new(1, -(74 + 160), 0, 26),
					RichText = true,
					Text = line,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if page.found then Theme.Paper.Text else Theme.Paper.Label,
				}),
				{ Key = if page.fresh and not page.found then UiArt.hudIcon("st_new") else nil, Glyph = "★" }
			),
			brew,
		} :: any,
	})
end

local function bookTab(scope: Scope, props: Props, visible: Fusion.UsedAs<boolean>): Instance
	local cauldron = State.Value({ "character", "cauldron" })
	local state = scope:Computed(function(use): Experiment.State
		return Experiment.sanitize(use(cauldron))
	end)
	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local now = Clock.now()
		local out: { Instance } = {}
		for i, page in Experiment.pages(use(state), Time.dayNumber(now)) do
			table.insert(out, pageRow(s, props, page, i))
		end
		return out
	end)
	return scope:New("Frame")({
		Name = "Book",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = {
			scope:New("Frame")({
				Name = "Head",
				Size = UDim2.new(1, 0, 0, 32),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 8),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					label(scope, {
						LayoutOrder = 1,
						Size = UDim2.fromOffset(300, 32),
						Text = scope:Computed(function(use): string
							return Text.get(
								use,
								"cauldron.found",
								{ n = Experiment.foundCount(use(state)), total = #Experiments.list }
							)
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Large,
						TextColor3 = Theme.Paper.Heading,
					}),
					InfoTip.new(scope, {
						LayoutOrder = 2,
						Text = Text.T(scope, "cauldron.bookInfo"),
					}),
				},
			}),
			scope:New("ScrollingFrame")({
				Name = "Pages",
				Position = UDim2.fromOffset(Theme.Stroke.Room, 44),
				Size = UDim2.new(1, -Theme.Stroke.Room, 1, -44),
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
					scope:New("UIPadding")({ PaddingRight = UDim.new(0, 10) }),
					rows :: any,
				},
			}),
		},
	})
end

local function CauldronWindow(scope: Scope, props: Props): Window.Parts
	local tab = CauldronState.Tab
	local root = scope:New("Frame")({
		Name = "Cauldron",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			Tabs(scope, {
				Selected = tab,
				Tabs = {
					{ id = "brew", label = Text.T(scope, "cauldron.tab.brew") },
					{ id = "book", label = Text.T(scope, "cauldron.tab.book") },
				},
			}),
			scope:New("Frame")({
				Name = "Body",
				Position = UDim2.fromOffset(0, GearLayout.tabsTop()),
				Size = UDim2.new(1, 0, 1, -GearLayout.tabsTop()),
				BackgroundTransparency = 1,
				[Children] = {
					brewTab(
						scope,
						props,
						scope:Computed(function(use): boolean
							return use(tab) == "brew"
						end)
					),
					bookTab(
						scope,
						props,
						scope:Computed(function(use): boolean
							return use(tab) == "book"
						end)
					),
				},
			}),
		},
	})
	return { Content = root }
end

return CauldronWindow
