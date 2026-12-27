--!strict
-- Text button with variants (primary / secondary / danger / ghost), hover/press/disabled states and a
-- click sound. Works with mouse and touch (Activated). S135: colours from the roles of its `Surface`; owner 2026-12-09:
-- in windows green (primary), stone (secondary) and deep red (danger), each with its edge.
-- Owner 2026-11-10 ("too much text"), UI package C: the label stays on one line (a label of at most 18 characters,
-- Logic/TextCaps "button"; tests/uifit.spec checks the literal ones). A label that does not fit with the usual side
-- padding takes the tiny one; '…' at its end is the last resort. The text size never shrinks (docs/UI-ZASADY.md §8:
-- no scaled text; owner 2026-10-22: the heads of one row stood in three sizes).
-- R02 F0b-2 (hud.kontrolki P4, family A): primary = amber face (lamp-hot top to deep amber) in a brass rim with dark
-- text, secondary = cold stone in a dark brass rim, danger = deep red, ghost = link text with a thin brass line under
-- it. Hover lights the rim amber; disabled is grey for every variant. `Reason` writes why it is disabled in one red
-- line UNDER the button (outside its box: the caller leaves Theme.TextSize.Tiny + 6 px below it). `Price` makes the
-- price variant: the action on the left, the price (currency icon + amount) in its own dark compartment on the right
-- (UI review 2: gold coins vanished on the amber face), red while `PriceShort`; the label is centred in its part. Variant
-- "price" is the primary look with a price.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Sounds = require(script.Parent.Parent.Sounds)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type UsedAs<T> = Fusion.UsedAs<T>

export type Variant = "primary" | "secondary" | "danger" | "ghost" | "price"

export type Props = {
	Text: UsedAs<string>,
	OnClick: (() -> ())?,
	Variant: UsedAs<Variant>?,
	Disabled: UsedAs<boolean>?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: UsedAs<number>?,
	TextSize: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	Name: string?,
	Surface: Theme.SurfaceName?, -- S135: the background it stands on (default "paper"; HUD and overlays "iron")
	-- R02: why the button is disabled (shown under it while Disabled), the price variant
	Reason: UsedAs<string?>?,
	Price: UsedAs<string?>?, -- the amount, already formatted (Util/Format.number)
	PriceCurrency: CurrencyIcon.Currency?, -- default "gold"
	PriceShort: UsedAs<boolean>?, -- not enough of the currency: the price turns red
}

-- Owner 2026-10-22 (Studio: the quest journal's 36 px "▶" left 8 px for its glyph): a button narrower than NARROW
-- (a glyph: "▶", "+", "−") keeps a tiny side padding, so the glyph has the button's width (tests/uifit.spec).
local NARROW = 64

type Palette = {
	base: Color3,
	hover: Color3,
	pressed: Color3,
	text: Color3,
	stroke: Color3,
	strokeT: number,
	clear: boolean?, -- ghost: no background until hovered
	face: ColorSequence?, -- R02: the face's light (multiplies the base; default a soft top light)
	rim: ColorSequence?, -- R02: the rim's ramp (multiplies `stroke`)
}

-- R02: a ramp of `colors` relative to `base` (a UIGradient multiplies the base colour): the face shows exactly these
-- colours from top to bottom while its BackgroundColor3 is `base`.
local function ramp(base: Color3, points: { { number | Color3 } }): ColorSequence
	local keys = {}
	for _, point in points do
		local at, color = point[1] :: number, point[2] :: Color3
		local function ch(a: number, b: number): number
			return if b <= 0 then 1 else math.clamp(a / b, 0, 1)
		end
		table.insert(
			keys,
			ColorSequenceKeypoint.new(at, Color3.new(ch(color.R, base.R), ch(color.G, base.G), ch(color.B, base.B)))
		)
	end
	return ColorSequence.new(keys)
end

local SOFT_LIGHT = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.18))
local BRASS_RIM = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Theme.Accent.EdgeLight),
	ColorSequenceKeypoint.new(0.4, Theme.Brass.Frame),
	ColorSequenceKeypoint.new(1, Theme.Accent.EdgeDark),
})
local DARK_RIM = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Theme.Brass.Frame),
	ColorSequenceKeypoint.new(0.55, Theme.Brass.Dark),
	ColorSequenceKeypoint.new(1, Theme.Stone.Edge),
})
local HOT_RIM = ColorSequence.new({
	ColorSequenceKeypoint.new(0, Theme.Accent.Hot),
	ColorSequenceKeypoint.new(0.5, Theme.Accent.Top),
	ColorSequenceKeypoint.new(1, Theme.Accent.Deep),
})
-- R02: the amber face: lamp-hot at the top, amber, deep amber at the bottom (kit .kb.p)
local AMBER_FACE = ramp(Theme.Accent.Hot, {
	{ 0, Theme.Accent.Hot },
	{ 0.3, Theme.Accent.Top },
	{ 0.75, Theme.Accent.Base },
	{ 1, Theme.Accent.Deep },
})
-- R02: disabled, every variant: grey stone, muted text, a dim rim
local DISABLED_BASE = Theme.mix(Theme.Stone.Face, Theme.Shade, 0.15)
local DISABLED_TEXT = Theme.mix(Theme.Stone.TextMuted, Theme.Shade, 0.15)

-- S135: palettes per surface from the roles (Data/UiPalette); hover / pressed are the base mixed towards black.
local function palettes(r: Theme.Roles, stroke: Color3): { [string]: Palette }
	return {
		primary = {
			base = r.Accent,
			hover = Theme.mix(r.Accent, Theme.Shade, 0.12),
			pressed = Theme.mix(r.Accent, Theme.Shade, 0.25),
			text = r.AccentText,
			stroke = Theme.Brass.Line,
			strokeT = 0,
		},
		secondary = {
			base = r.Raised,
			hover = r.Hover,
			pressed = r.Selected,
			text = r.Text,
			stroke = stroke,
			strokeT = 0,
		},
		danger = {
			base = r.Danger,
			hover = Theme.mix(r.Danger, Theme.Shade, 0.12),
			pressed = Theme.mix(r.Danger, Theme.Shade, 0.25),
			text = r.DangerText,
			stroke = stroke,
			strokeT = 0.3,
		},
		ghost = {
			base = r.Surface,
			hover = r.Hover,
			pressed = r.Selected,
			text = r.Link,
			stroke = stroke,
			strokeT = 1,
			clear = true,
		},
	}
end

-- Owner 2026-12-09 (the wooden board, UI/Wood): in windows a primary button is the reference's green with a light
-- edge, a plain one stone with a dark outline (like the tabs), a danger one deep red with a light edge; white text on
-- all three.
local function board(): { [string]: Palette }
	local set = palettes(Theme.Paper, Theme.Paper.Border)
	set.primary.stroke = Theme.Wood.PrimaryEdge
	set.secondary = {
		base = Theme.Stone.Face,
		hover = Theme.Stone.Hover,
		pressed = Theme.Stone.Selected,
		text = Theme.Stone.Text,
		stroke = Theme.Stone.Edge,
		strokeT = 0,
	}
	set.danger = {
		base = Theme.Wood.Danger,
		hover = Theme.mix(Theme.Wood.Danger, Theme.Shade, 0.12),
		pressed = Theme.mix(Theme.Wood.Danger, Theme.Shade, 0.25),
		text = Theme.Wood.DangerText,
		stroke = Theme.Wood.CloseEdge,
		strokeT = 0,
	}
	return set
end

-- R02 F0b-2 (family A): the amber primary in a brass rim, the stone plain button in a dark brass rim, the deep red
-- danger, on both surfaces.
local function familyA(set: { [string]: Palette }): { [string]: Palette }
	set.primary = {
		base = Theme.Accent.Hot,
		hover = Theme.Accent.Hot,
		pressed = Theme.mix(Theme.Accent.Hot, Theme.Shade, 0.14),
		text = Theme.Accent.Text,
		stroke = Theme.Plain,
		strokeT = 0,
		face = AMBER_FACE,
		rim = BRASS_RIM,
	}
	set.price = set.primary
	set.secondary = {
		base = Theme.Stone.Top,
		hover = Theme.Stone.Hover,
		pressed = Theme.Stone.Face,
		text = Theme.Stone.Text,
		stroke = Theme.Plain,
		strokeT = 0,
		face = ramp(Theme.Stone.Top, { { 0, Theme.Stone.Top }, { 1, Theme.Stone.Face } }),
		rim = DARK_RIM,
	}
	set.danger.rim = nil
	set.danger.face = SOFT_LIGHT
	set.ghost.text = Theme.Paper.Link
	return set
end

local PALETTES: { [string]: { [string]: Palette } } = {
	paper = familyA(board()),
	iron = familyA(palettes(Theme.Iron, Theme.Iron.Border)),
}
PALETTES.iron.ghost.text = Theme.Iron.Link
PALETTES.iron.danger = PALETTES.paper.danger

local function Button(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local hovered = scope:Value(false)
	local pressed = scope:Value(false)

	local surface = props.Surface or "paper"
	local set = PALETTES[surface] or PALETTES.paper
	local roles = Theme.surface(surface)
	local palette = scope:Computed(function(use): Palette
		local variant: string = use(props.Variant) or "secondary"
		return set[variant] or set.secondary
	end)
	local disabled = scope:Computed(function(use): boolean
		return use(props.Disabled) == true
	end)

	local background = scope:Computed(function(use): Color3
		local p = use(palette)
		if use(disabled) then
			return if p.clear then roles.Surface else DISABLED_BASE
		elseif use(pressed) then
			return p.pressed
		elseif use(hovered) then
			return p.hover
		end
		return p.base
	end)

	-- R02: the price compartment's width (icon + gap + measured amount + padding), 0 without a price
	local priceText = scope:Computed(function(use): string
		return if props.Price ~= nil then use(props.Price) or "" else ""
	end)
	local priceWidth = scope:Computed(function(use): number
		local amount = use(priceText)
		if amount == "" then
			return 0
		end
		local textSize: number = use(props.TextSize) or Theme.TextSize.Body
		local icon = textSize
		return icon
			+ Theme.Padding.Tiny
			+ TextMeasure.width(use, amount, Theme.Fonts.BodyBold, textSize)
			+ 2 * Theme.Padding.Small
	end)

	-- A label that did not fit with the usual padding keeps the tiny one until the label changes (switching back
	-- would make it fit again and swing between the two).
	local fits = scope:Value(true)
	local tight = scope:Value(false)
	local label = scope:Computed(function(use): string
		return use(props.Text)
	end)
	scope:Observer(label):onChange(function()
		tight:set(false)
	end)
	scope:Observer(fits):onChange(function()
		if not Fusion.peek(fits) then
			tight:set(true)
		end
	end)
	local side = scope:Computed(function(use): UDim
		local size: UDim2? = use(props.Size)
		local narrow = size ~= nil and size.X.Scale == 0 and size.X.Offset < NARROW
		-- owner 2026-12-09 ("..."): Roblox's TextFits says true for a label the UI scale's rounding cuts by a pixel, so
		-- a button of a set width also measures its label (UI/TextMeasure, with its slack) and takes the tiny padding
		-- when the usual one leaves it less
		local short = false
		if size ~= nil and size.X.Scale == 0 then
			local textSize: number = use(props.TextSize) or Theme.TextSize.Body
			local need = TextMeasure.width(use, use(label), Theme.Fonts.BodyBold, textSize)
			short = need + 2 * Theme.Padding.Medium > size.X.Offset - use(priceWidth)
		end
		return UDim.new(0, if narrow or short or use(tight) then Theme.Padding.Tiny else Theme.Padding.Medium)
	end)

	local short = scope:Computed(function(use): boolean
		return props.PriceShort ~= nil and use(props.PriceShort) == true
	end)
	local reason = scope:Computed(function(use): string
		if not use(disabled) or props.Reason == nil then
			return ""
		end
		return use(props.Reason) or ""
	end)

	return scope:New("TextButton")({
		Name = props.Name or "Button",
		AutoButtonColor = false,
		Size = props.Size or UDim2.fromOffset(220, Theme.Size.ButtonHeight),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		BackgroundColor3 = scope:Tween(background, Theme.Anim.Fast),
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(palette).clear and not (use(hovered) and not use(disabled)) then 1 else 0
		end),
		Text = props.Text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = props.TextSize or Theme.TextSize.Body,
		TextColor3 = scope:Computed(function(use): Color3
			local p = use(palette)
			if use(disabled) then
				return if p.clear then Theme.mix(p.text, roles.TextMuted, 0.6) else DISABLED_TEXT
			end
			-- a lone sign ("×") is no link: the text's colour
			return if p.clear and (utf8.len(use(props.Text)) or 0) <= 1 then roles.Text else p.text
		end),
		TextWrapped = false,
		TextTruncate = Enum.TextTruncate.AtEnd,
		TextXAlignment = Enum.TextXAlignment.Center,
		[Out("TextFits")] = fits,

		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
			pressed:set(false)
		end,
		[OnEvent("MouseButton1Down")] = function()
			pressed:set(true)
		end,
		[OnEvent("MouseButton1Up")] = function()
			pressed:set(false)
		end,
		[OnEvent("Activated")] = function()
			if Fusion.peek(disabled) then
				return
			end
			Sounds.play("click")
			if props.OnClick then
				props.OnClick()
			end
		end,

		[Children] = {
			-- W28: the button sinks a little while held
			scope:New("UIScale")({
				Scale = scope:Spring(
					scope:Computed(function(use): number
						return if use(pressed) and not use(disabled) then Theme.Anim.PressScale else 1
					end),
					Theme.Anim.PressSpeed,
					1
				),
			}),
			scope:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Padding.Tiny) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					local p = use(palette)
					if use(disabled) and not p.clear then
						return Theme.Stone.Edge
					end
					if p.clear then
						return p.stroke
					end
					-- a gradient (the rim, or the hot rim while hovered) carries the colour
					return if use(hovered) or p.rim then Theme.Plain else p.stroke
				end),
				Transparency = scope:Computed(function(use): number
					return if use(hovered) and not use(disabled) then 0 else use(palette).strokeT
				end),
				-- R02: the brass rim (amber while hovered)
				[Children] = scope:Computed(function(use, s: Fusion.Scope<typeof(Fusion)>): Instance?
					local p = use(palette)
					if use(disabled) or p.clear then
						return nil
					end
					if use(hovered) then
						return s:New("UIGradient")({ Rotation = 90, Color = HOT_RIM })
					end
					return if p.rim then s:New("UIGradient")({ Rotation = 90, Color = p.rim }) else nil
				end) :: any,
			}),
			-- the light from above (owner 2026-12-09: a little stronger, the buttons stand out of the board); R02: the
			-- amber / stone face ramps
			scope:New("UIGradient")({
				Rotation = 90,
				Color = scope:Computed(function(use): ColorSequence
					local p = use(palette)
					return if use(disabled) then SOFT_LIGHT else (p.face or SOFT_LIGHT)
				end),
			}),
			scope:New("UIPadding")({
				PaddingLeft = side,
				PaddingRight = scope:Computed(function(use): UDim
					local width = use(priceWidth)
					local base = use(side)
					return if width > 0 then UDim.new(0, base.Offset + width) else base
				end),
			}),
			-- R02 ghost: a thin brass line under the text
			scope:New("Frame")({
				Name = "Underline",
				AnchorPoint = Vector2.new(0.5, 1),
				Position = UDim2.new(0.5, 0, 1, -Theme.Padding.Small),
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = Theme.Brass.Frame,
				BorderSizePixel = 0,
				Visible = scope:Computed(function(use): boolean
					-- not under a lone sign ("×"): it read as a stray line
					local sign = (utf8.len(use(props.Text)) or 0) <= 1
					return use(palette).clear == true and not use(disabled) and not sign
				end),
				[Children] = scope:New("UIGradient")({
					Transparency = NumberSequence.new({
						NumberSequenceKeypoint.new(0, 1),
						NumberSequenceKeypoint.new(0.5, 0.3),
						NumberSequenceKeypoint.new(1, 1),
					}),
				}),
			}),
			-- R02 price variant: the price compartment at the right edge (outside the padded label box)
			scope:New("Frame")({
				Name = "Price",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(1, Theme.Padding.Tiny, 0.5, 0),
				Size = scope:Computed(function(use): UDim2
					-- from the label box's edge to 2 px before the button's right edge
					return UDim2.new(0, use(priceWidth) - Theme.Padding.Tiny + use(side).Offset - 2, 1, -4)
				end),
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(disabled) then 0.7 else 0.25
				end),
				Visible = scope:Computed(function(use): boolean
					return use(priceWidth) > 0
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Padding.Tiny - 1) }),
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, Theme.Padding.Tiny),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					CurrencyIcon(scope, {
						Currency = props.PriceCurrency or "gold",
						LayoutOrder = 1,
						Size = scope:Computed(function(use): UDim2
							local textSize: number = use(props.TextSize) or Theme.TextSize.Body
							return UDim2.fromOffset(textSize, textSize)
						end),
						Surface = surface,
					}),
					scope:New("TextLabel")({
						Name = "Amount",
						LayoutOrder = 2,
						BackgroundTransparency = 1,
						Size = scope:Computed(function(use): UDim2
							local textSize: number = use(props.TextSize) or Theme.TextSize.Body
							return UDim2.new(
								0,
								TextMeasure.width(use, use(priceText), Theme.Fonts.BodyBold, textSize),
								1,
								0
							)
						end),
						Text = priceText,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = props.TextSize or Theme.TextSize.Body,
						TextColor3 = scope:Computed(function(use): Color3
							if use(short) then
								return roles.Danger
							end
							return if use(disabled) then DISABLED_TEXT else Theme.Stone.Text
						end),
					}),
				},
			}),
			-- R02: why it is disabled, one red line under the button
			scope:New("Frame")({
				Name = "Reason",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 1, Theme.Padding.Tiny),
				Size = UDim2.new(1, 2 * Theme.Padding.Large, 0, Theme.TextSize.Tiny + 2),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(reason) ~= ""
				end),
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, Theme.Padding.Tiny),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					ArtIcon.Image(scope, {
						Key = UiArt.hud("lock"),
						Tint = roles.Danger,
						Size = UDim2.fromOffset(Theme.TextSize.Tiny, Theme.TextSize.Tiny),
						LayoutOrder = 1,
					}),
					scope:New("TextLabel")({
						Name = "Text",
						LayoutOrder = 2,
						BackgroundTransparency = 1,
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(
								0,
								TextMeasure.width(use, use(reason), Theme.Fonts.BodyBold, Theme.TextSize.Tiny),
								1,
								0
							)
						end),
						Text = reason,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = roles.Danger,
						TextStrokeColor3 = Theme.Shade,
						TextStrokeTransparency = 0.5,
					}),
				},
			}),
		},
	})
end

return Button
