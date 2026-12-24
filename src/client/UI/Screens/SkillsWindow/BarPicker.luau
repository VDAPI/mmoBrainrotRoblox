--!strict
-- Slot picker for a full bar (S56, moved in S59): two rows of cells (HOTBAR_SLOTS) with the key and the skill on
-- it over the whole window content (also over the phone sheet); the chosen slot is replaced (PutOnBar with a slot).
-- On touch the cancel button is MinTouch high (S59 F).
-- S139: the bar of the pool being edited (`ctx.picking.poolId`: the active pool's hotbar or another pool's bar).
-- Audit R01 P3 (2026-12-16): on the phone "To bar" always opens it ("pick a slot", `picking.choose`): the first free
-- slot was the only place a skill could go there. 2 x 5 cells (HOTBAR_SLOTS 10).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Actions = require(script.Parent.Actions)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Context = require(script.Parent.Context)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)
local SkillPoints = require(ReplicatedStorage.Shared.Logic.SkillPoints)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local CELL = 64
local GAP = 8
local COLUMNS = math.ceil(SkillData.HOTBAR_SLOTS / 2) -- two rows

local function BarPicker(
	scope: Scope,
	ctx: Context.Ctx,
	actions: Actions.Actions,
	touch: Fusion.UsedAs<boolean>
): Instance
	local cancelHeight = scope:Computed(function(use): number
		return if use(touch) then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
	end)
	-- the bar of the pool being edited
	local function barOf(use: Fusion.Use): { [string]: string }
		local picking = use(ctx.picking)
		local character = use(ctx.character)
		if not picking or not character then
			return {}
		end
		return SkillPoints.barOf(character, picking.poolId)
	end
	local cells: { Instance } = {}
	for index = 1, SkillData.HOTBAR_SLOTS do
		local key = tostring(index % 10)
		local glyph = scope:Computed(function(use): string
			local id = barOf(use)[tostring(index)]
			local skill = id and SkillData.get(id)
			return if skill then skill.glyph else ""
		end)
		-- S119: the picture of the skill on that slot once loaded (the glyph otherwise).
		local artKey = scope:Computed(function(use): string?
			local id = barOf(use)[tostring(index)]
			return if id and SkillData.get(id) then UiArt.skill(id) else nil
		end)
		local artShown = scope:Computed(function(use): boolean -- drawn, or about to be
			local key = use(artKey)
			return UiArtState.ready(use, key) or UiArtState.waiting(use, key)
		end)
		table.insert(
			cells,
			scope:New("TextButton")({
				Name = `Slot{index}`,
				LayoutOrder = index,
				AutoButtonColor = true,
				BackgroundColor3 = Theme.Paper.Raised,
				Text = "",
				[OnEvent("Activated")] = function()
					actions.place(index)
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 2,
						Color = Theme.Paper.Rule,
					}),
					ArtIcon.Image(scope, {
						Key = artKey,
						Size = UDim2.fromScale(0.8, 0.8),
						Position = UDim2.fromScale(0.5, 0.5),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Corner = Theme.Corner.Small,
					}),
					scope:New("TextLabel")({
						BackgroundTransparency = 1,
						Size = UDim2.fromScale(1, 1),
						Text = scope:Computed(function(use): string
							return if use(artShown) then "" else use(glyph)
						end),
						TextScaled = true,
						FontFace = Theme.Fonts.BodyBold,
						TextColor3 = Theme.Paper.Text,
						[Children] = scope:New("UIPadding")({
							PaddingTop = UDim.new(0.2, 0),
							PaddingBottom = UDim.new(0.2, 0),
							PaddingLeft = UDim.new(0.2, 0),
							PaddingRight = UDim.new(0.2, 0),
						}),
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(4, 2),
						Size = UDim2.fromOffset(20, 18),
						BackgroundTransparency = 1,
						Text = key,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
				},
			})
		)
	end
	local gridWidth = COLUMNS * CELL + (COLUMNS - 1) * GAP
	return scope:New("TextButton")({
		Name = "Picker",
		Size = UDim2.fromScale(1, 1),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.25,
		Text = "",
		ZIndex = 20,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.picking) ~= nil
		end),
		[Children] = {
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(gridWidth + 32, 2 * CELL + GAP + 40 + use(cancelHeight) + 48)
				end),
				BackgroundColor3 = Theme.Paper.Raised,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					scope:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 2 }),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(16, 12),
						Size = UDim2.new(1, -32, 0, 32),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local picking = use(ctx.picking)
							return Text.get(
								use,
								if picking and picking.choose then "skills.pick.choose" else "skills.pick.title"
							)
						end),
						TextWrapped = true,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Heading,
					}),
					scope:New("Frame")({
						Position = UDim2.fromOffset(16, 52),
						Size = UDim2.fromOffset(gridWidth, 2 * CELL + GAP),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIGridLayout")({
								CellSize = UDim2.fromOffset(CELL, CELL),
								CellPadding = UDim2.fromOffset(GAP, GAP),
								FillDirectionMaxCells = COLUMNS,
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							cells :: any,
						},
					}),
					Button(scope, {
						AnchorPoint = Vector2.new(0.5, 1),
						Position = UDim2.new(0.5, 0, 1, -12),
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(160, use(cancelHeight))
						end),
						Variant = "ghost",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "common.cancel"),
						OnClick = function()
							ctx.picking:set(nil)
						end,
					}),
				},
			}),
		},
	})
end

return BarPicker
