--!strict
-- Forge → Crafting (DESIGN §8): filter by class (mine / all), slot and level tier; each recipe shows the item
-- (tooltip with its fixed stats), gold and materials owned / needed (red when missing) and "Forge".
-- Adoption stage (UI package D after C, 2026-11-10; owner 2026-11-10: "things covering each other"): the class and
-- level filters stand in the window's Footer (the view gives them to BlacksmithWindow), so the recipes take the rest
-- of the body under the slot tabs (Logic/GearLayout.tabsTop) on a phone too.
-- Review 2026-11-11 (UI plan L10: two rows of a list on a phone): a list lower than two 70-px rows (a phone under
-- Roblox's 58-px top bar showed 1.8) takes compact 58-px rows, a 44-px item and a 44-px "Wykuj"
-- (Logic/GearLayout.smithCraft from the view's measured size, UI/ViewSize). The gold stands left of "Wykuj" on the
-- name's line (red when short, like a missing material), so the materials keep one line on a 667-px phone.
-- Owner 2026-12-10: recipes make Unique, Heroic (12-11: Legendary, Mythic) items with random bonuses (Data/Crafting).
-- Owner 2026-12-11: a row wears its rarity (accent bar, tinted gradient, stroke from Legendary up, the name in the
-- rarity's bright colour on the dark board); material chips size to their text (up to four on a row).
-- Owner 2026-12-27 ("no switching between unique / heroic / legendary, all at once, sorted in the view"): one list, the
-- recipes of the level under a header per rarity, lowest first; a rarity without recipes there has no header. Gold and
-- materials recolour in place, so forging never rebuilds the longer list or moves its scroll.
-- Owner 2026-12-15: the forge's crafters each show only their slots (Data/Crafting.CRAFTERS: the weaponsmith weapons
-- and off-hands, the armourer helmet / chest / gloves / boots, the jeweller necklace / ring / talisman) as the slot
-- tabs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Bases = require(ReplicatedStorage.Shared.Data.Items.Bases)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Crafting = require(ReplicatedStorage.Shared.Data.Crafting)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Ingredients = require(ReplicatedStorage.Shared.Logic.Ingredients)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Types = require(ReplicatedStorage.Shared.Types)
local ViewSize = require(script.Parent.Parent.Parent.ViewSize)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- the smith's view on PC (under its tabs, above its footer) until it is measured
local AREA_PC = { w = 816, h = 448 }

type SlotGroup = { id: string, slots: { [string]: boolean } }

-- the crafter's slot tabs as sets
local function groupsOf(crafter: string): { SlotGroup }
	local out: { SlotGroup } = {}
	for _, group in Crafting.CRAFTERS[crafter] or Crafting.CRAFTERS.weaponsmith do
		local set: { [string]: boolean } = {}
		for _, slot in group.slots do
			set[slot] = true
		end
		table.insert(out, { id = group.id, slots = set })
	end
	return out
end

-- the locale key of a slot tab's name (the ring group reads as one ring: slot.ring1)
local function slotKey(group: string): string
	return if group == "ring" then "slot.ring1" else `slot.{group}`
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

-- a rarity's header over its recipes: the name and a rule in its colour
local function header(scope: Scope, rarity: number, order: number): Instance
	local look = Rarities.get(rarity)
	return scope:New("Frame")({
		Name = `Header_{look.key}`,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, GearLayout.CRAFT.header),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 10),
			}),
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = Text.T(scope, look.shortKey),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = look.nightColor,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.None }),
			}),
			scope:New("Frame")({
				Name = "Rule",
				LayoutOrder = 2,
				Size = UDim2.fromOffset(0, 1),
				BackgroundColor3 = look.color,
				BackgroundTransparency = 0.5,
				BorderSizePixel = 0,
				[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
			}),
		},
	})
end

local function Craft(scope: Scope, crafter: string): { View: Instance, Footer: Fusion.Child }
	local SLOT_GROUPS = groupsOf(crafter)
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local inventory = State.Value({ "character", "inventory" })
	local gold = State.Value({ "character", "gold" })
	local mine = scope:Value(true)
	local group = scope:Value(SLOT_GROUPS[1].id)
	local tierIndex = scope:Value(1)

	-- Start at the highest tier the character can use.
	do
		local current = Fusion.peek(level) or 1
		local best = 1
		for i, tier in Bases.tiers do
			if tier <= current then
				best = i
			end
		end
		tierIndex:set(best)
	end

	local tier = scope:Computed(function(use): number
		return Bases.tiers[use(tierIndex)] or 1
	end)

	-- the rows' height from the view's own size (GearLayout.smithCraft): compact while the list is low
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): GearLayout.SmithCraft
		return GearLayout.smithCraft(use(view.size) or AREA_PC)
	end)

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		-- one row: the item `pad` in from the row's edges; from L.x the name with the gold at its end and under them
		-- the materials, up to "Wykuj" (`right` from the row's right end)
		local C = GearLayout.CRAFT
		local L = use(layout)
		local pad = (L.row - L.icon) / 2
		local right = C.forge + 2 * C.edge
		local top = if L.compact then 3 else 6
		local slots: { [string]: boolean } = {}
		for _, g in SLOT_GROUPS do
			if g.id == use(group) then
				slots = g.slots
			end
		end
		-- the level's recipes by rarity
		local found: { [number]: { Crafting.Recipe } } = {}
		for _, recipe in Crafting.list do
			local fits = recipe.level == use(tier) and slots[recipe.slot] == true
			if fits and use(mine) and recipe.classes then
				fits = table.find(recipe.classes, use(classId) or "") ~= nil
			end
			if fits then
				found[recipe.rarity] = found[recipe.rarity] or {}
				table.insert(found[recipe.rarity], recipe)
			end
		end
		local list = {}
		for _, rarity in Crafting.RARITIES do
			if found[rarity] then
				table.insert(list, header(s, rarity, #list + 1))
			end
			for _, recipe in found[rarity] or ({} :: { Crafting.Recipe }) do
				local preview: Types.ItemInstance = {
					uid = `craft:{recipe.id}`,
					id = recipe.item,
					rarity = recipe.rarity,
					ilvl = recipe.level,
					bonuses = {},
					up = 0,
					bound = false,
					n = 1,
					el = recipe.el,
				}
				-- 2026-12-10: each material is a chip (its small slot with the name on hover, then "have/need" in green or
				-- red), so three long names never wrap the row on a phone
				local look = Rarities.get(recipe.rarity)
				local top3 = recipe.rarity >= Rarities.LEGENDARY
				local chips: { Instance } = {}
				local poor = s:Computed(function(use): boolean
					return (use(gold) or 0) < recipe.gold
				end)
				local haves: { Fusion.UsedAs<number> } = {}
				for i, material in recipe.materials do
					-- owner 2026-12-15: pearls (fishing finds) count toward jewellery parts (Logic/Ingredients)
					local have = s:Computed(function(use): number
						local inv = use(inventory)
						return Ingredients.have(material, function(id: string): number
							return count(inv, id)
						end)
					end)
					haves[i] = have
					table.insert(
						chips,
						s:New("Frame")({
							Name = material.id,
							LayoutOrder = i,
							Size = UDim2.fromScale(0, 1),
							AutomaticSize = Enum.AutomaticSize.X,
							BackgroundTransparency = 1,
							[Children] = {
								ItemSlot(s, {
									SlotId = `view:craftmat:{recipe.id}:{material.id}`,
									Item = {
										uid = `craftmat:{material.id}`,
										id = material.id,
										rarity = 1,
										ilvl = 1,
										bonuses = {},
										up = 0,
										bound = false,
										n = 1,
									} :: Types.ItemInstance,
									Size = C.chipIcon,
									Position = UDim2.new(0, 0, 0.5, -C.chipIcon / 2),
								}),
								s:New("TextLabel")({
									Position = UDim2.fromOffset(C.chipIcon + 3, 0),
									Size = UDim2.fromScale(0, 1),
									AutomaticSize = Enum.AutomaticSize.X,
									BackgroundTransparency = 1,
									Text = s:Computed(function(use): string
										return `{Format.number(use(have))}/{Format.number(material.n)}`
									end),
									FontFace = Theme.Fonts.BodyMedium,
									TextSize = Theme.TextSize.Small,
									TextColor3 = s:Computed(function(use): Color3
										return if use(have) >= material.n
											then Theme.Paper.Success
											else Theme.Paper.Danger
									end),
									TextXAlignment = Enum.TextXAlignment.Left,
								}),
							},
						})
					)
				end
				local missing = s:Computed(function(use): boolean
					local short = use(poor)
					for i, material in recipe.materials do
						short = short or use(haves[i]) < material.n
					end
					return short
				end)
				table.insert(
					list,
					s:New("Frame")({
						Name = recipe.id,
						LayoutOrder = #list + 1,
						Size = UDim2.new(1, 0, 0, L.row),
						BackgroundColor3 = Theme.Paper.Raised,
						BackgroundTransparency = 0.25,
						[Children] = {
							s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							-- the rarity's tint from the left, its bar on the edge, a stroke from Legendary up
							s:New("UIGradient")({
								Color = ColorSequence.new(look.color, Theme.Paper.Raised),
								Transparency = NumberSequence.new({
									NumberSequenceKeypoint.new(0, if top3 then 0.55 else 0.75),
									NumberSequenceKeypoint.new(0.45, 0.9),
									NumberSequenceKeypoint.new(1, 1),
								}),
							}),
							s:New("Frame")({
								Name = "RarityBar",
								Size = UDim2.new(0, 4, 1, -8),
								Position = UDim2.fromOffset(0, 4),
								BackgroundColor3 = look.color,
								BorderSizePixel = 0,
							}),
							if top3
								then s:New("UIStroke")({
									Color = look.color,
									Thickness = 1.5,
									Transparency = 0.25,
									ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								})
								else nil :: any,
							ItemSlot(s, {
								SlotId = `view:craft:{recipe.id}`,
								Item = preview,
								Size = L.icon,
								Position = UDim2.fromOffset(pad, pad),
							}),
							s:New("TextLabel")({
								Position = UDim2.fromOffset(L.x, top),
								Size = UDim2.new(1, -(L.x + right + C.gold + C.edge), 0, 26),
								BackgroundTransparency = 1,
								Text = ItemText.get(use, recipe.item, nil, recipe.el),
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Body,
								TextColor3 = look.nightColor, -- bright on the dark board
								TextXAlignment = Enum.TextXAlignment.Left,
								TextTruncate = Enum.TextTruncate.AtEnd,
							}),
							LeadIcon(
								s,
								s:New("TextLabel")({
									Name = "Gold",
									AnchorPoint = Vector2.new(1, 0),
									Position = UDim2.new(1, -right, 0, top),
									Size = UDim2.fromOffset(C.gold, 26),
									BackgroundTransparency = 1,
									Text = Format.number(recipe.gold),
									FontFace = Theme.Fonts.BodyBold,
									TextSize = Theme.TextSize.Body,
									TextColor3 = s:Computed(function(use): Color3
										return if use(poor) then Theme.Paper.Danger else Theme.Paper.Heading
									end),
									TextXAlignment = Enum.TextXAlignment.Right,
								}),
								{ Currency = "gold" }
							),
							s:New("Frame")({
								Name = "Materials",
								Position = UDim2.fromOffset(L.x, top + 28),
								Size = UDim2.new(1, -(L.x + right), 0, L.row - 2 * top - 28),
								BackgroundTransparency = 1,
								[Children] = {
									s:New("UIListLayout")({
										FillDirection = Enum.FillDirection.Horizontal,
										SortOrder = Enum.SortOrder.LayoutOrder,
										Padding = UDim.new(0, C.chipGap),
									}),
									chips :: any,
								},
							}),
							Button(s, {
								AnchorPoint = Vector2.new(1, 0.5),
								Position = UDim2.new(1, -C.edge, 0.5, 0),
								Size = UDim2.fromOffset(C.forge, if L.compact then GearLayout.TOUCH else C.button),
								Variant = "primary",
								Text = Text.T(s, "smith.craft"),
								Disabled = missing,
								OnClick = function()
									task.spawn(function()
										local ok, err = Net.Invoke("Craft", recipe.id)
										if ok then
											Sounds.play("craft")
											Toast.push(
												Text.now(
													"smith.crafted",
													{ name = ItemText.name(recipe.item, nil, recipe.el) }
												),
												"success"
											)
										else
											NetCall.fail(err)
										end
									end)
								end,
							}),
						},
					})
				)
			end
		end
		if #list == 0 then
			table.insert(
				list,
				s:New("TextLabel")({
					Name = "Empty",
					Size = UDim2.new(1, 0, 0, 60),
					BackgroundTransparency = 1,
					Text = Text.get(use, "smith.empty"),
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
	for _, g in SLOT_GROUPS do
		table.insert(tabs, { id = g.id, label = Text.T(scope, slotKey(g.id)) })
	end
	local scroll = scope:New("ScrollingFrame")({
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(layout).list.top)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 1, -use(layout).list.top)
		end),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Rule,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GearLayout.CRAFT.gap),
			}),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, GearLayout.CRAFT.inset),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
				PaddingTop = UDim.new(0, Theme.Stroke.Room),
			}),
			rows :: any,
		},
	}) :: ScrollingFrame
	-- another slot, level or class filter is another list: from its top
	for _, filter in { group, tierIndex, mine } :: { any } do
		scope:Observer(filter):onChange(function()
			scroll.CanvasPosition = Vector2.zero
		end)
	end
	local root = scope:New("Frame")({
		Name = "Craft",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			Tabs(scope, {
				Selected = group,
				Tabs = tabs,
			}),
			scroll,
		},
	})
	view.watch(root)
	return {
		View = root,
		-- the footer's row: the filters, from its left end
		Footer = scope:New("Frame")({
			Name = "Filters",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 8),
				}),
				Button(scope, {
					LayoutOrder = 1,
					Size = UDim2.new(0, 150, 1, 0),
					TextSize = Theme.TextSize.Small,
					Variant = scope:Computed(function(use): any
						return if use(mine) then "primary" else "secondary"
					end),
					Text = scope:Computed(function(use): string
						return Text.get(use, if use(mine) then "smith.filter.mine" else "smith.filter.all")
					end),
					OnClick = function()
						mine:set(not Fusion.peek(mine))
					end,
				}),
				Button(scope, {
					LayoutOrder = 2,
					Size = UDim2.new(0, GearLayout.TOUCH, 1, 0),
					Text = "−",
					OnClick = function()
						tierIndex:set(math.max(1, Fusion.peek(tierIndex) - 1))
					end,
				}),
				scope:New("TextLabel")({
					LayoutOrder = 3,
					Size = UDim2.new(0, 110, 1, 0),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						return Text.get(use, "smith.tier", { level = use(tier) })
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
				}),
				Button(scope, {
					LayoutOrder = 4,
					Size = UDim2.new(0, GearLayout.TOUCH, 1, 0),
					Text = "+",
					OnClick = function()
						tierIndex:set(math.min(#Bases.tiers, Fusion.peek(tierIndex) + 1))
					end,
				}),
			},
		}),
	}
end

return Craft
