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
-- Owner 2026-12-07 (look shop): a premium choice (Data/ClassLooks `paid`) the account does not own may be picked and
-- previewed; it shows a lock and its price (a skin tile a lock), and a row under the tabs names the first locked choice
-- of the look with "Buy" (UI/PremiumConfirm, PremiumBuyCosmetic at the price of the week). The creator and the look
-- window refuse to send a look with a locked choice (the server refuses it too: look.error.locked). `Keep` (the look
-- window: the character's look) = choices the character wears already, never locked.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AvatarBuild = require(ReplicatedStorage.Shared.Util.AvatarBuild)
local BodyLooks = require(ReplicatedStorage.Shared.Data.BodyLooks)
local Button = require(script.Parent.Button)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local FaceKit = require(ReplicatedStorage.Shared.Data.FaceKit)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.InfoTip)
local PremiumConfirm = require(script.Parent.Parent.PremiumConfirm)
local Rng = require(ReplicatedStorage.Shared.Logic.Rng)
local Slider = require(script.Parent.Slider)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Tooltip)
local WeeklyClock = require(script.Parent.Parent.WeeklyClock)
local WeeklyOffer = require(ReplicatedStorage.Shared.Logic.WeeklyOffer)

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
	Keep: Fusion.UsedAs<any>?, -- owner 2026-12-07: the character's look (its premium choices are never locked)
	-- owner 2026-12-11: the body silhouettes, sliders and reset greyed out (the Roblox avatar is worn: they would not
	-- change it), with one short line saying why
	BodyLocked: Fusion.UsedAs<boolean>?,
	-- start-R02 kreator (P9): what "Default" brings back (the creator: the class's starting look; default the game's)
	Default: Fusion.UsedAs<any>?,
}

local TILE = Theme.Size.MinTouch
local LABEL = 112
local ROW = Theme.Size.MinTouch

local TABS = { "face", "hair", "body", "paint" }

-- The hairstyles the creator offers (Util/AvatarBuild.hairAvailable), in their order.
local function availableHairs(): { any }
	local list = {}
	for _, hair in ClassLooks.HAIRS do
		if AvatarBuild.hairAvailable(hair.id) then
			table.insert(list, hair)
		end
	end
	return list
end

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

-- Owner 2026-12-07 (look shop): the "look" cosmetic of a choice the account does not own (nil = free, owned or worn).
type LockOf = (use: Fusion.Use, field: string, id: string) -> Cosmetics.Def?

local LOCK = "■" -- R02b: no colour emoji

-- The price of a cosmetic this week (Logic/WeeklyOffer).
local function priceOf(use: Fusion.Use, def: Cosmetics.Def): number
	return WeeklyOffer.priceOf(def.id, use(WeeklyClock.WeekStart)) or def.price
end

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
	lockOf: LockOf,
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
					local name = Text.get(use, `look.{field}.{id}`)
					local def = lockOf(use, field, id)
					if def then
						name = `{LOCK} {name}  ◆ {Format.number(priceOf(use, def))}`
					end
					return `{name}  {indexOf(list, id)}/{#list}`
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
local function tiles(
	scope: Scope,
	order: number,
	props: Props,
	memory: Memory,
	lockOf: LockOf,
	field: string,
	list: { any }
): Instance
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
				-- owner 2026-12-07: a premium colour the account does not own
				scope:New("TextLabel")({
					Name = "Lock",
					Size = UDim2.fromScale(1, 1),
					BackgroundTransparency = 1,
					Text = LOCK,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Plain,
					TextStrokeTransparency = 0.4,
					Visible = scope:Computed(function(use): boolean
						return lockOf(use, field, entry.id) ~= nil
					end),
				}),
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
		local name: any = if field == "skin" and i <= CharacterLook.NATURAL_SKINS
			then Text.T(scope, "look.skin.n", { n = i })
			elseif field == "hairColor" then scope:Computed(function(use): string
				local own = Text.get(use, `look.hairColor.{entry.id}`)
				return if use(available) then own else `{own} ({Text.get(use, "look.hairColor.notOffered")})`
			end)
			else Text.T(scope, `look.{field}.{entry.id}`)
		if entry.cosmetic then
			-- owner 2026-12-07: the name of a premium colour with its price while it is locked
			local own = name
			name = scope:Computed(function(use): string
				local text = use(own) :: string
				local def = lockOf(use, field, entry.id)
				return if def then `{LOCK} {text} · ◆ {Format.number(priceOf(use, def))}` else text
			end)
		end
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

-- Owner 2026-12-11: whether the body editor is greyed out (Props.BodyLocked).
local function bodyLocked(scope: Scope, props: Props): Fusion.Computed<boolean>
	return scope:Computed(function(use): boolean
		return if props.BodyLocked ~= nil then use(props.BodyLocked) == true else false
	end)
end

-- Owner 2026-12-11: the line over the body editor while it is greyed out.
local function bodyLockNote(scope: Scope, order: number, props: Props): Instance
	return scope:New("TextLabel")({
		Name = "bodyLocked",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = bodyLocked(scope, props),
		Text = Text.T(scope, "look.bodyLocked"),
		TextWrapped = true,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.TextMuted,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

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
				Disabled = bodyLocked(scope, props),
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

local VALUE = 52 -- the "+3%" after a slider

-- One body slider: its name, the track, the change in per cent (owner 2026-12-08: a one-sided slider, the body type
-- and slenderness, starts at 0 on the left).
local function bodySlider(scope: Scope, order: number, props: Props, index: number): Instance
	local steps = BodyLooks.BODY_STEPS
	local slider = BodyLooks.sliders[index]
	local key = slider.key
	local low, high = slider.min or -steps, slider.max or steps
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
				Min = low,
				Max = high,
				Mid = if low < 0 then 0 else nil,
				Disabled = bodyLocked(scope, props),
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
					local n = CharacterLook.notchPercent(index, use(notch))
					if low >= 0 then
						return `{n}%`
					end
					return if n > 0 then `+{n}%` else `{n}%`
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
				Disabled = bodyLocked(scope, props),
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

-- Owner 2026-12-07 (look shop): the first locked choice of the look, its price and "Buy" (hidden while none).
local function buyRow(scope: Scope, order: number, props: Props, owned: Fusion.Value<any>): Instance
	local shards = State.Value({ "account", "dragonShards" })
	local first = scope:Computed(function(use): Cosmetics.Def?
		local keep = if props.Keep ~= nil then use(props.Keep) else nil
		local locked = CharacterLook.locked(use(props.Look), use(owned) or {}, keep)
		return if locked[1] then Cosmetics.get(locked[1].cosmetic) else nil
	end)
	return scope:New("Frame")({
		Name = "Locked",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, ROW),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(first) ~= nil
		end),
		[Children] = {
			scope:New("TextLabel")({
				Size = UDim2.new(1, -(150 + 8), 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local def = use(first)
					if not def then
						return ""
					end
					return Text.get(use, "look.locked", { name = Text.get(use, def.nameKey) })
						.. `  ◆ {Format.number(priceOf(use, def))}`
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextWrapped = true,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			Button(scope, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(150, ROW),
				Variant = "primary",
				Surface = props.Surface,
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "wardrobe.buy"),
				OnClick = function()
					local def = Fusion.peek(first)
					if not def then
						return
					end
					local price = WeeklyOffer.priceOf(def.id, Fusion.peek(WeeklyClock.WeekStart)) or def.price
					PremiumConfirm.ask({
						name = Text.now(def.nameKey),
						desc = Text.now("wardrobe.kind.look"),
						price = price,
						shards = Fusion.peek(shards) or 0,
						remote = "PremiumBuyCosmetic",
						arg = def.id,
						arg2 = price,
					})
				end,
			}),
		},
	})
end

local function LookPicker(scope: Scope, props: Props): Instance
	local tab: Fusion.Value<string> = props.Tab or scope:Value("face")
	local memory: Memory = {}
	-- owner 2026-12-07 (look shop): what the account owns, and the lock of a choice
	local owned = State.Value({ "account", "cosmetics", "owned" })
	local function lockOf(use: Fusion.Use, field: string, id: string): Cosmetics.Def?
		local def = CharacterLook.choiceCosmetic(field, id)
		if not def then
			return nil
		end
		local keep = if props.Keep ~= nil then use(props.Keep) else nil
		if type(keep) == "table" and (CharacterLook.normalize(keep) :: any)[field] == id then
			return nil
		end
		local map = use(owned)
		return if CosmeticRules.ownsIn(def, if type(map) == "table" then map else nil) then nil else def
	end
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
			page(
				scope,
				tab,
				"face",
				(function(): { Instance }
					local rows = {
						stepper(scope, 1, props, memory, lockOf, "face", ClassLooks.FACES),
						-- owner 2026-12-08: the eye colour (the faces' irises, Data/BodyLooks.irises)
						tiles(scope, 2, props, memory, lockOf, "eyes", ClassLooks.EYE_COLORS),
					}
					-- owner 2026-12-08: the brows are worn on the block faces once their images are in (Data/FaceKit)
					if FaceKit.hasBrows() then
						table.insert(rows, stepper(scope, 3, props, memory, lockOf, "brows", ClassLooks.BROWS))
					end
					table.insert(rows, stepper(scope, 4, props, memory, lockOf, "beard", ClassLooks.BEARDS))
					table.insert(rows, stepper(scope, 5, props, memory, lockOf, "detail", ClassLooks.DETAILS))
					return rows
				end)()
			),
			page(scope, tab, "hair", {
				-- owner 2026-12-08 night: the face kit's own hairstyles once the place has their pieces
				stepper(scope, 1, props, memory, lockOf, "hair", availableHairs()),
				tiles(scope, 2, props, memory, lockOf, "hairColor", ClassLooks.HAIR_COLORS),
			}),
			page(
				scope,
				tab,
				"body",
				(function(): { Instance }
					local rows = {
						tiles(scope, 1, props, memory, lockOf, "skin", ClassLooks.SKINS),
						bodyLockNote(scope, 2, props),
						bodyPresets(scope, 3, props),
					}
					for i in BodyLooks.sliders do
						table.insert(rows, bodySlider(scope, 3 + i, props, i))
					end
					table.insert(rows, bodyReset(scope, 4 + #BodyLooks.sliders, props))
					return rows
				end)()
			),
			page(scope, tab, "paint", {
				stepper(scope, 1, props, memory, lockOf, "paint", ClassLooks.PAINTS),
				tiles(scope, 2, props, memory, lockOf, "paintColor", ClassLooks.PAINT_COLORS),
			}),
			buyRow(scope, 3, props, owned),
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 4,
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
							end, function(field: string, id: string): boolean
								return field ~= "hair" or AvatarBuild.hairAvailable(id)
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
							local default = if props.Default ~= nil then Fusion.peek(props.Default) else nil
							props.Look:set(CharacterLook.normalize(default or ClassLooks.DEFAULT_LOOK))
						end,
					}),
				},
			}),
		},
	})
end

return LookPicker
