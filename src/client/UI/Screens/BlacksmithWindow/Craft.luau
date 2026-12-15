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
-- Owner 2026-12-10: recipes make Unique or Heroic items with random bonuses (Data/Crafting); the footer's rarity
-- button switches between the two lists, the name takes the rarity's colour.
-- Owner 2026-12-11 ("Heroic and Legendary at the smith too, make it nicer, expensive"): four rarity pills under the
-- slot tabs (Unique, Heroic, Legendary, Mythic) in their frame colours replace the footer toggle; a row wears its
-- rarity (accent bar, tinted gradient, stroke from Legendary up, the name in the rarity's bright colour on the dark
-- board); material chips size to their text (up to four on a row); an empty list says why (Legendary from level 10,
-- Mythic only chest armour from level 20).
<<<<<<< HEAD
-- Owner 2026-12-15: the forge's crafters each show only their slots (Data/Crafting.CRAFTERS: the weaponsmith weapons
-- and off-hands, the armourer helmet / chest / gloves / boots, the jeweller necklace / ring / talisman) as the slot
-- tabs, and only the rarity pills their slots have recipes of (the Mythic pill only at the armourer).
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Bases = require(ReplicatedStorage.Shared.Data.Items.Bases)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Crafting = require(ReplicatedStorage.Shared.Data.Crafting)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local ItemSlot = require(script.Parent.Parent.Parent.Components.ItemSlot)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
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
-- the rarity pills' strip under the slot tabs (GearLayout.smithCraft puts the list under it; on a low phone no strip
-- and the footer's button cycles the rarity)
local STRIP = GearLayout.CRAFT.strip
local PILL_W = 132

<<<<<<< HEAD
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

-- the rarities the crafter has any recipe of, in Crafting.RARITIES order
local function raritiesOf(groups: { SlotGroup }): { number }
	local has: { [number]: boolean } = {}
	for _, recipe in Crafting.list do
		for _, group in groups do
			if group.slots[recipe.slot] then
				has[recipe.rarity] = true
			end
		end
	end
	local out = {}
	for _, r in Crafting.RARITIES do
		if has[r] then
			table.insert(out, r)
		end
	end
	return out
end
=======
local SLOT_GROUPS: { { id: string, slots: { [string]: boolean } } } = {
	{ id = "weapon", slots = { weapon = true } },
	{ id = "offhand", slots = { offhand = true } },
	{ id = "armor", slots = { helmet = true, armor = true, gloves = true, boots = true } },
	{ id = "jewelry", slots = { necklace = true, ring = true, talisman = true } },
}
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)

local function count(inv: any, itemId: string): number
	local n = 0
	for _, item in inv or {} do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

<<<<<<< HEAD
local function Craft(scope: Scope, crafter: string): { View: Instance, Footer: Fusion.Child }
	local SLOT_GROUPS = groupsOf(crafter)
	local RARITIES = raritiesOf(SLOT_GROUPS)
=======
local function Craft(scope: Scope): { View: Instance, Footer: Fusion.Child }
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	local classId = State.Value({ "character", "class" })
	local level = State.Value({ "character", "level" })
	local inventory = State.Value({ "character", "inventory" })
	local gold = State.Value({ "character", "gold" })
	local mine = scope:Value(true)
<<<<<<< HEAD
	local group = scope:Value(SLOT_GROUPS[1].id)
=======
	local group = scope:Value("weapon")
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	local tierIndex = scope:Value(1)
	local rarity = scope:Value(Rarities.UNIQUE)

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
		local list = {}
		local order = 0
		for _, recipe in Crafting.list do
			local fits = recipe.level == use(tier) and slots[recipe.slot] == true and recipe.rarity == use(rarity)
			if fits and use(mine) and recipe.classes then
				fits = table.find(recipe.classes, use(classId) or "") ~= nil
			end
			if fits then
				order += 1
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
				local poor = (use(gold) or 0) < recipe.gold
				local missing = poor
				local inv = use(inventory)
				for i, material in recipe.materials do
					local have = count(inv, material.id)
					if have < material.n then
						missing = true
					end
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
									Text = `{Format.number(have)}/{Format.number(material.n)}`,
									FontFace = Theme.Fonts.BodyMedium,
									TextSize = Theme.TextSize.Small,
									TextColor3 = if have >= material.n then Theme.Paper.Success else Theme.Paper.Danger,
									TextXAlignment = Enum.TextXAlignment.Left,
								}),
							},
						})
					)
				end
				table.insert(
					list,
					s:New("Frame")({
						Name = recipe.id,
						LayoutOrder = order,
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
							s:New("TextLabel")({
								Name = "Gold",
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.new(1, -right, 0, top),
								Size = UDim2.fromOffset(C.gold, 26),
								BackgroundTransparency = 1,
								Text = `◉ {Format.number(recipe.gold)}`,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Body,
								TextColor3 = if poor then Theme.Paper.Danger else Theme.Paper.Heading,
								TextXAlignment = Enum.TextXAlignment.Right,
							}),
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
											Sounds.play("levelUp")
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
			local r = use(rarity)
			local key = if r == Rarities.MYTHIC
				then "smith.empty.mythic"
				elseif r == Rarities.LEGENDARY then "smith.empty.legendary"
				else "smith.empty"
			table.insert(
				list,
				s:New("TextLabel")({
					Name = "Empty",
					Size = UDim2.new(1, 0, 0, 60),
					BackgroundTransparency = 1,
					Text = Text.get(use, key),
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.TextMuted,
				})
			)
		end
		return list
	end)

	-- the rarity pills (owner 2026-12-11): each in its frame colour, the chosen one filled
	local pills: { Instance } = {}
<<<<<<< HEAD
	for i, r in RARITIES do
=======
	for i, r in Crafting.RARITIES do
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
		local look = Rarities.get(r)
		local chosen = scope:Computed(function(use): boolean
			return use(rarity) == r
		end)
		table.insert(
			pills,
			scope:New("TextButton")({
				Name = look.key,
				LayoutOrder = i,
				Size = UDim2.new(0, PILL_W, 1, 0),
				AutoButtonColor = true,
				BackgroundColor3 = look.color,
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(chosen) then 0.15 else 0.85
				end),
				Text = Text.T(scope, look.nameKey),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(chosen) then Theme.Paper.DangerText else look.nightColor
				end),
				[Fusion.OnEvent("Activated")] = function()
					Sounds.play("click")
					rarity:set(r)
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({
						Color = look.color,
						Thickness = scope:Computed(function(use): number
							return if use(chosen) then 2 else 1
						end),
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					}),
				},
			})
		)
	end

<<<<<<< HEAD
	local tabs = {}
	for _, g in SLOT_GROUPS do
		table.insert(tabs, { id = g.id, label = Text.T(scope, `slot.{g.id}`) })
	end
=======
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
	local root = scope:New("Frame")({
		Name = "Craft",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			view.ruler,
			Tabs(scope, {
				Selected = group,
<<<<<<< HEAD
				Tabs = tabs,
=======
				Tabs = {
					{ id = "weapon", label = Text.T(scope, "slot.weapon") },
					{ id = "offhand", label = Text.T(scope, "slot.offhand") },
					{ id = "armor", label = Text.T(scope, "slot.armor") },
					{ id = "jewelry", label = Text.T(scope, "slot.necklace") },
				},
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
			}),
			scope:New("Frame")({
				Name = "Rarities",
				Position = UDim2.fromOffset(Theme.Stroke.Room, GearLayout.tabsTop()),
				Size = UDim2.new(1, -2 * Theme.Stroke.Room, 0, STRIP - 8),
				Visible = scope:Computed(function(use): boolean
					return use(layout).strip > 0
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					pills :: any,
				},
			}),
			scope:New("ScrollingFrame")({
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
			}),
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
				-- a low phone: no pills, this button cycles the four rarities (owner 2026-12-11)
				Button(scope, {
					LayoutOrder = 5,
					Size = UDim2.new(0, 130, 1, 0),
					TextSize = Theme.TextSize.Small,
					Variant = "secondary",
					Visible = scope:Computed(function(use): boolean
						return use(layout).strip == 0
					end),
					Text = scope:Computed(function(use): string
						return Text.get(use, Rarities.get(use(rarity)).nameKey)
					end),
					OnClick = function()
<<<<<<< HEAD
						local list = RARITIES
=======
						local list = Crafting.RARITIES
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
						local i = table.find(list, Fusion.peek(rarity)) or 1
						rarity:set(list[i % #list + 1])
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
