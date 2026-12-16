--!strict
-- The character card on top of the statistics (audyt R01 postac-okno P1, P5; owner 2026-12-15): the character power
-- with its label against the norm of the level (Logic/CharacterPower, the server's `derived.power`), then four tiles:
-- the damage of the class's attack, the defence as "−21%" of a monster's blow of the character's level, life with its
-- regeneration and the crit chance with its damage. Always shown, above the folding statistics. While stat points are
-- reserved, a tile's number shows the preview in green (StatPreview).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CharacterPower = require(ReplicatedStorage.Shared.Logic.CharacterPower)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local StatInsight = require(ReplicatedStorage.Shared.Logic.StatInsight)
local StatPreview = require(script.Parent.StatPreview)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Values = { [string]: number }

export type Props = {
	Preview: StatPreview.Preview,
	Compact: boolean?, -- a narrow column: taller tiles (their small line may wrap)
	LayoutOrder: number?,
}

local POWER_HEIGHT = 64
local POWER_HEIGHT_COMPACT = 84 -- the label wraps to a second line
local VALUE_WIDTH = 120
local VALUE_WIDTH_COMPACT = 84
local TILE_HEIGHT = 84
local TILE_HEIGHT_COMPACT = 100
local GAP = 8

-- What a tile shows: its title key, its number and its small line, from the values (current or previewed).
type TileDef = {
	name: string,
	title: string,
	value: (values: Values, level: number, magic: boolean, mark: string) -> string,
	sub: (use: Fusion.Use, values: Values, level: number, magic: boolean, mark: string) -> string,
}

local TILES: { TileDef } = {
	{
		name = "Damage",
		title = "character.card.damage",
		value = function(values, _level, magic)
			return StatInsight.whole(values[StatInsight.attackId(if magic then "magic" else "phys")] or 0)
		end,
		sub = function(use, _values, _level, magic)
			return Text.get(use, if magic then "character.card.attack.magic" else "character.card.attack.phys")
		end,
	},
	{
		name = "Defense",
		title = "character.card.defense",
		-- armour: most monster hits are physical (magic resistance has its own row and the folded defence line)
		value = function(values, level, _magic, mark)
			return `−{StatInsight.short(CharacterPower.reduction("armor", values.armor or 0, level), mark)}%`
		end,
		sub = function(use, _values, level)
			return Text.get(use, "character.card.defense.sub", { level = level })
		end,
	},
	{
		name = "Life",
		title = "character.card.life",
		value = function(values)
			return StatInsight.whole(values.maxHp or 0)
		end,
		sub = function(use, values, _level, _magic, mark)
			return Text.get(use, "character.card.life.sub", { regen = StatInsight.short(values.hpRegen or 0, mark) })
		end,
	},
	{
		name = "Crit",
		title = "character.card.crit",
		value = function(values, _level, _magic, mark)
			return `{StatInsight.short(values.critChance or 0, mark)}%`
		end,
		sub = function(use, values, _level, _magic, mark)
			return Text.get(
				use,
				"character.card.crit.sub",
				{ mul = StatInsight.short((values.critDmg or 150) / 100, mark) }
			)
		end,
	},
}

local function label(scope: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base)
end

local function box(
	scope: Scope,
	name: string,
	order: number,
	accent: boolean,
	size: UDim2?,
	children: { any }
): Instance
	return scope:New("Frame")({
		Name = name,
		LayoutOrder = order,
		Size = size,
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.35,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if accent then Theme.Paper.Accent else Theme.Paper.Rule,
				Thickness = if accent then 2 else 1,
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
			}),
			children :: any,
		},
	})
end

local function PowerCard(scope: Scope, props: Props): Instance
	local derived = State.Value({ "derived" })
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })

	local levelNow = scope:Computed(function(use): number
		local L = use(level)
		return if type(L) == "number" then L else 1
	end)
	local magic = scope:Computed(function(use): boolean
		local class = Classes.get(use(classId) or "")
		return class ~= nil and class.basicAttack.kind == "magic"
	end)
	local values = scope:Computed(function(use): Values
		local d = use(derived)
		return if type(d) == "table" and type(d.values) == "table" then d.values else {}
	end)
	local power = scope:Computed(function(use): number
		local d = use(derived)
		return if type(d) == "table" and type(d.power) == "number" then d.power else 0
	end)

	-- a narrow column: a smaller title, the label on two lines beside a narrower number
	local compact = props.Compact == true
	local valueWidth = if compact then VALUE_WIDTH_COMPACT else VALUE_WIDTH
	local powerHeight = if compact then POWER_HEIGHT_COMPACT else POWER_HEIGHT
	local powerBox = box(scope, "Power", 1, true, UDim2.new(1, 0, 0, powerHeight), {
		scope:New("Frame")({
			Name = "Head",
			Size = UDim2.new(1, -valueWidth, 0, 24),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 6),
				}),
				label(scope, {
					Name = "Title",
					LayoutOrder = 1,
					Size = UDim2.fromScale(0, 1),
					AutomaticSize = Enum.AutomaticSize.X,
					Text = Text.T(scope, "character.power"),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = if compact then Theme.TextSize.Small else Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
				}),
				InfoTip.new(scope, {
					LayoutOrder = 2,
					Title = Text.T(scope, "character.power"),
					Text = Text.T(scope, "character.power.info"),
				}),
			},
		}),
		label(scope, {
			Name = "Rating",
			Position = UDim2.fromOffset(0, 26),
			Size = UDim2.new(1, -valueWidth, 0, powerHeight - 12 - 26),
			Text = scope:Computed(function(use): string
				local L = use(levelNow)
				return Text.get(use, `character.power.{CharacterPower.rating(use(power), L)}`, { level = L })
			end),
			TextColor3 = Theme.Paper.TextMuted,
			TextWrapped = true,
			TextYAlignment = Enum.TextYAlignment.Top,
		}),
		label(scope, {
			Name = "Value",
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.fromScale(1, 0.5),
			Size = UDim2.new(0, valueWidth, 1, 0),
			Text = scope:Computed(function(use): string
				return StatInsight.whole(use(power))
			end),
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Title,
			TextColor3 = Theme.Paper.Accent,
			TextXAlignment = Enum.TextXAlignment.Right,
		}),
	})

	local tiles: { Instance } = {}
	for index, def in TILES do
		table.insert(
			tiles,
			box(scope, def.name, index, false, nil, {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 0),
				}),
				label(scope, {
					Name = "Title",
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 20),
					Text = Text.T(scope, def.title),
					TextColor3 = Theme.Paper.Label,
				}),
				label(scope, {
					Name = "Value",
					LayoutOrder = 2,
					Size = UDim2.new(1, 0, 0, 30),
					RichText = true,
					Text = scope:Computed(function(use): string
						local mark = Text.get(use, "format.decimal")
						local L, m = use(levelNow), use(magic)
						local now = def.value(use(values), L, m, mark)
						local p = use(props.Preview)
						if p then
							local after = def.value(p, L, m, mark)
							if after ~= now then
								return `<font color="{Theme.hex(Theme.Paper.Success)}">{after}</font>`
							end
						end
						return now
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Paper.Heading,
				}),
				label(scope, {
					Name = "Sub",
					LayoutOrder = 3,
					Size = UDim2.new(1, 0, 0, 18),
					AutomaticSize = Enum.AutomaticSize.Y,
					Text = scope:Computed(function(use): string
						local mark = Text.get(use, "format.decimal")
						return def.sub(use, use(values), use(levelNow), use(magic), mark)
					end),
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.TextMuted,
					TextWrapped = true,
				}),
			})
		)
	end

	return scope:New("Frame")({
		Name = "PowerCard",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			powerBox,
			scope:New("Frame")({
				Name = "Tiles",
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIGridLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						CellPadding = UDim2.fromOffset(GAP, GAP),
						CellSize = UDim2.new(
							0.5,
							-GAP / 2,
							0,
							if props.Compact then TILE_HEIGHT_COMPACT else TILE_HEIGHT
						),
					}),
					tiles :: any,
				},
			}),
		},
	})
end

return PowerCard
