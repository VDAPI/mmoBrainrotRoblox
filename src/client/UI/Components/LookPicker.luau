--!strict
-- Look picker (S132, DESIGN-17 §9a; W10: the character creator's tabs). Four tabs: Face (face, brows, facial hair),
-- Hair (hairstyle, hair colour), Body (skin, build), Paint (face paint, its colour); a list choice is "◀ name ▶", a
-- colour choice a grid of tiles (they wrap on a narrow frame). "Random" (Logic/CharacterLook.random) and "Default"
-- under the tabs. Owner 2026-12-07, the body editor: the Body tab has one-click silhouettes, a slider per body notch
-- (Data/BodyLooks.sliders: height, width, depth, head, slim <-> broad) and a reset; the old build stepper is gone (a
-- build is folded into the notches, Logic/CharacterLook.normalize). It only sets props.Look (and props.Tab, which the preview follows); the creator and the look window
-- send the look to the server. Every target is at least 44 px. Hair fixes 2026-10-31: a hairstyle with its own colour
-- range (Logic/CharacterLook.hairColors) dims the colours it does not offer and shows the nearest one it does; the
-- colour picked last comes back on the next hairstyle that has it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BodyLooks = require(ReplicatedStorage.Shared.Data.BodyLooks)
local Button = require(script.Parent.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.InfoTip)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)
local Slider = require(script.Parent.Slider)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
export type Look = ClassLooks.Look

export type Props = {
	Look: Fusion.Value<Look>,
	-- W10: the open tab ("face" | "hair" | "body" | "paint"); the preview zooms on the face for "face" and "paint"
	Tab: Fusion.Value<string>?,
	Size: Fusion.UsedAs<UDim2>?,
	Position: Fusion.UsedAs<UDim2>?,
	LayoutOrder: number?,
	Surface: Theme.SurfaceName?, -- S135: the background its buttons stand on (default "paper")
}

local TILE = Theme.Size.MinTouch
local LABEL = 112
local ROW = Theme.Size.MinTouch

local TABS = { "face", "hair", "body", "paint" }

local function indexOf(list: { any }, id: string): number
	for i, entry in list do
		if entry.id == id then
			return i
		end
	end
	return 1
end

-- What one picker remembers between clicks: the hair colour the player picked last.
type Memory = { hairColor: string? }

-- The look with `field` set to `id`. A new hairstyle takes the remembered hair colour, or the nearest one it offers.
local function with(look: Look, field: string, id: string, memory: Memory): Look
	local out = table.clone(CharacterLook.normalize(look)) :: any
	if field == "hair" then
		-- the remembered colour holds while the look still shows it (Random, Default or a reset replace it)
		local wanted = memory.hairColor
		if not wanted or CharacterLook.fitHairColor(out.hair, wanted) ~= out.hairColor then
			wanted = out.hairColor
		end
		memory.hairColor = wanted
		out.hairColor = CharacterLook.fitHairColor(id, wanted :: string)
	elseif field == "hairColor" then
		memory.hairColor = id
	end
	out[field] = id
	return out
end

-- Whether the look's hairstyle offers the hair colour `id`.
local function offered(look: Look, id: string): boolean
	return table.find(CharacterLook.hairColors(CharacterLook.normalize(look).hair), id) ~= nil
end

local function label(scope: Scope, key: string): Instance
	return scope:New("TextLabel")({
		Name = "Label",
		Size = UDim2.fromOffset(LABEL, ROW),
		BackgroundTransparency = 1,
		Text = Text.T(scope, key),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextWrapped = true,
	})
end

-- "◀ name ▶" over a list of ids.
local function stepper(
	scope: Scope,
	order: number,
	props: Props,
	memory: Memory,
	field: string,
	list: { any }
): Instance
	local function step(delta: number)
		Sounds.play("click")
		local look = Fusion.peek(props.Look)
		local i = indexOf(list, (CharacterLook.normalize(look) :: any)[field])
		local n = #list
		props.Look:set(with(look, field, list[(i - 1 + delta) % n + 1].id, memory))
	end
	return scope:New("Frame")({
		Name = field,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, ROW),
		BackgroundTransparency = 1,
		[Children] = {
			label(scope, `look.row.{field}`),
			Button(scope, {
				Position = UDim2.fromOffset(LABEL, 0),
				Size = UDim2.fromOffset(TILE, ROW),
				Variant = "secondary",
				Surface = props.Surface,
				Text = "◀",
				OnClick = function()
					step(-1)
				end,
			}),
			scope:New("TextLabel")({
				Position = UDim2.fromOffset(LABEL + TILE + 4, 0),
				Size = UDim2.new(1, -(LABEL + 2 * TILE + 8), 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local id = (CharacterLook.normalize(use(props.Look)) :: any)[field]
					return `{Text.get(use, `look.{field}.{id}`)}  {indexOf(list, id)}/{#list}`
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(TILE, ROW),
				Variant = "secondary",
				Surface = props.Surface,
				Text = "▶",
				OnClick = function()
					step(1)
				end,
			}),
		},
	})
end

-- A grid of colour tiles over a list of { id, color }; the tooltip names the colour. Hair colours the hairstyle does
-- not offer are dimmed and say so.
local function tiles(scope: Scope, order: number, props: Props, memory: Memory, field: string, list: { any }): Instance
	local cells: { any } = {
		scope:New("UIGridLayout")({
			CellSize = UDim2.fromOffset(TILE, TILE),
			CellPadding = UDim2.fromOffset(6, 6),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	}
	for i, entry in list do
		local selected = scope:Computed(function(use): boolean
			return (CharacterLook.normalize(use(props.Look)) :: any)[field] == entry.id
		end)
		local available = scope:Computed(function(use): boolean
			return field ~= "hairColor" or offered(use(props.Look), entry.id)
		end)
		local tile = scope:New("TextButton")({
			Name = entry.id,
			LayoutOrder = i,
			AutoButtonColor = false,
			Text = "",
			BackgroundColor3 = Theme.tint(entry.color),
			BackgroundTransparency = scope:Computed(function(use): number
				return if use(available) then 0 else 0.7
			end),
			[OnEvent("Activated")] = function()
				if not Fusion.peek(available) then
					Sounds.play("error")
					return
				end
				Sounds.play("click")
				props.Look:set(with(Fusion.peek(props.Look), field, entry.id, memory))
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = scope:Computed(function(use): Color3
						return if use(selected) then Theme.Brass.Frame else Theme.Paper.Rule
					end),
					Thickness = scope:Computed(function(use): number
						return if use(selected) then Theme.Stroke.Thick else Theme.Stroke.Thin
					end),
				}),
			},
		}) :: GuiObject
		-- natural skin tones are numbered, every other colour has a name
		local name = if field == "skin" and i <= CharacterLook.NATURAL_SKINS
			then Text.T(scope, "look.skin.n", { n = i })
			elseif field == "hairColor" then scope:Computed(function(use): string
				local own = Text.get(use, `look.hairColor.{entry.id}`)
				return if use(available) then own else `{own} ({Text.get(use, "look.hairColor.notOffered")})`
			end)
			else Text.T(scope, `look.{field}.{entry.id}`)
		Tooltip.attach(scope, tile, name)
		table.insert(cells, tile)
	end
	return scope:New("Frame")({
		Name = field,
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			label(scope, `look.row.{field}`),
			scope:New("Frame")({
				Name = "Tiles",
				Position = UDim2.fromOffset(LABEL, 0),
				Size = UDim2.new(1, -LABEL, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = cells :: any,
			}),
		},
	})
end

-- Owner 2026-12-07, the body editor ------------------------------------------------------------------------------

local function bodyOf(look: Look): { number }
	return CharacterLook.bodyNotches(CharacterLook.normalize(look).body)
end

local function withBody(look: Look, notches: { number }): Look
	local out = table.clone(CharacterLook.normalize(look)) :: any
	out.body = CharacterLook.bodyCode(notches)
	return out
end

-- The silhouettes and the reset under the sliders' row label.
local function bodyPresets(scope: Scope, order: number, props: Props): Instance
	local cells: { any } = {
		scope:New("UIGridLayout")({
			CellSize = UDim2.new(1 / 3, -4, 0, ROW),
			CellPadding = UDim2.fromOffset(6, 6),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	}
	for i, preset in BodyLooks.presets do
		table.insert(
			cells,
			Button(scope, {
				LayoutOrder = i,
				Variant = scope:Computed(function(use): Button.Variant
					return if CharacterLook.normalize(use(props.Look)).body
							== CharacterLook.bodyCode(preset.notches)
						then "primary"
						else "secondary"
				end) :: any,
				Surface = props.Surface,
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, `look.body.{preset.id}`),
				OnClick = function()
					Sounds.play("click")
					props.Look:set(withBody(Fusion.peek(props.Look), table.clone(preset.notches)))
				end,
			})
		)
	end
	return scope:New("Frame")({
		Name = "bodyPresets",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			label(scope, "look.row.bodyPreset"),
			scope:New("Frame")({
				Name = "Presets",
				Position = UDim2.fromOffset(LABEL, 0),
				Size = UDim2.new(1, -LABEL, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = cells :: any,
			}),
		},
	})
end

local VALUE = 40 -- the "+3" after a slider

-- One body slider: its name, the track, the notch.
local function bodySlider(scope: Scope, order: number, props: Props, index: number): Instance
	local steps = BodyLooks.BODY_STEPS
	local key = BodyLooks.sliders[index].key
	local notch = scope:Computed(function(use): number
		return bodyOf(use(props.Look))[index]
	end)
	return scope:New("Frame")({
		Name = `body_{key}`,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, ROW),
		BackgroundTransparency = 1,
		[Children] = {
			label(scope, `look.row.body.{key}`),
			Slider(scope, {
				Position = UDim2.fromOffset(LABEL, 0),
				Size = UDim2.new(1, -(LABEL + VALUE + 8), 1, 0),
				Value = notch,
				Min = -steps,
				Max = steps,
				Mid = 0,
				OnChange = function(value: number)
					local notches = bodyOf(Fusion.peek(props.Look))
					notches[index] = value
					props.Look:set(withBody(Fusion.peek(props.Look), notches))
				end,
			}),
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(VALUE, ROW),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local n = use(notch)
					return if n > 0 then `+{n}` else tostring(n)
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
		},
	})
end

-- "Reset body" and the "i" with the ranges.
local function bodyReset(scope: Scope, order: number, props: Props): Instance
	local percent: { [string]: number } = {}
	for _, slider in BodyLooks.sliders do
		percent[slider.key] = math.round(slider.range * 100)
	end
	return scope:New("Frame")({
		Name = "bodyReset",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, ROW),
		BackgroundTransparency = 1,
		[Children] = {
			Button(scope, {
				Position = UDim2.fromOffset(LABEL, 0),
				Size = UDim2.new(1, -(LABEL + ROW + 8), 1, 0),
				Variant = "ghost",
				Surface = props.Surface,
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "look.body.reset"),
				OnClick = function()
					Sounds.play("click")
					props.Look:set(withBody(Fusion.peek(props.Look), {}))
				end,
			}),
			scope:New("Frame")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(ROW, ROW),
				BackgroundTransparency = 1,
				[Children] = {
					InfoTip.new(scope, {
						Text = Text.T(scope, "look.bodyInfo", {
							h = percent.height,
							w = percent.width,
							d = percent.depth,
							e = percent.head,
						}),
						Surface = props.Surface,
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
					}),
				},
			}),
		},
	})
end

local function page(scope: Scope, tab: Fusion.Value<string>, id: string, rows: { Instance }): Instance
	local children: { any } = {
		scope:New("UIListLayout")({
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, Theme.Padding.Small),
		}),
	}
	for _, row in rows do
		table.insert(children, row)
	end
	return scope:New("Frame")({
		Name = id,
		LayoutOrder = 2,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(tab) == id
		end),
		[Children] = children :: any,
	})
end

local function LookPicker(scope: Scope, props: Props): Instance
	local tab: Fusion.Value<string> = props.Tab or scope:Value("face")
	local memory: Memory = {}
	local tabButtons: { any } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 4),
		}),
	}
	for i, id in TABS do
		table.insert(
			tabButtons,
			Button(scope, {
				LayoutOrder = i,
				Size = UDim2.new(1 / #TABS, -3, 1, 0),
				Variant = scope:Computed(function(use): Button.Variant
					return if use(tab) == id then "primary" else "secondary"
				end) :: any,
				Surface = props.Surface,
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, `look.tab.{id}`),
				OnClick = function()
					Sounds.play("click")
					tab:set(id)
				end,
			})
		)
	end
	return scope:New("Frame")({
		Name = "LookPicker",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		Size = props.Size or UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Medium),
			}),
			scope:New("Frame")({
				Name = "Tabs",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, ROW),
				BackgroundTransparency = 1,
				[Children] = tabButtons :: any,
			}),
			page(scope, tab, "face", {
				stepper(scope, 1, props, memory, "face", ClassLooks.FACES),
				stepper(scope, 2, props, memory, "brows", ClassLooks.BROWS),
				stepper(scope, 3, props, memory, "beard", ClassLooks.BEARDS),
			}),
			page(scope, tab, "hair", {
				stepper(scope, 1, props, memory, "hair", ClassLooks.HAIRS),
				tiles(scope, 2, props, memory, "hairColor", ClassLooks.HAIR_COLORS),
			}),
			page(
				scope,
				tab,
				"body",
				(function(): { Instance }
					local rows = {
						tiles(scope, 1, props, memory, "skin", ClassLooks.SKINS),
						bodyPresets(scope, 2, props),
					}
					for i in BodyLooks.sliders do
						table.insert(rows, bodySlider(scope, 2 + i, props, i))
					end
					table.insert(rows, bodyReset(scope, 3 + #BodyLooks.sliders, props))
					return rows
				end)()
			),
			page(scope, tab, "paint", {
				stepper(scope, 1, props, memory, "paint", ClassLooks.PAINTS),
				tiles(scope, 2, props, memory, "paintColor", ClassLooks.PAINT_COLORS),
			}),
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, ROW),
				BackgroundTransparency = 1,
				[Children] = {
					Button(scope, {
						Size = UDim2.new(0.5, -4, 1, 0),
						Variant = "secondary",
						Surface = props.Surface,
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "look.random"),
						OnClick = function()
							Sounds.play("click")
							local rng = Rng.new(math.floor(os.clock() * 1000) % 2147483647)
							memory.hairColor = nil
							props.Look:set(CharacterLook.random(function()
								return rng:next()
							end))
						end,
					}),
					Button(scope, {
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.new(0.5, -4, 1, 0),
						Variant = "ghost",
						Surface = props.Surface,
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "look.default"),
						OnClick = function()
							memory.hairColor = nil
							props.Look:set(CharacterLook.normalize(ClassLooks.DEFAULT_LOOK))
						end,
					}),
				},
			}),
		},
	})
end

return LookPicker
