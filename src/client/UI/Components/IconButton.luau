--!strict
-- Square button with a glyph icon (placeholder until real icons exist), optional hotkey badge and
-- tooltip text. Minimum size respects the 44 px touch target. S59: optional "!" badge in the top-right corner.
-- S119: optional `ArtKey` (Logic/UiArt): the white silhouette in the glyph colour replaces the glyph once loaded.
-- R02 F0b-2 (family A, hud.minimapa): navy iron with an amber rim that lights up on hover; `Active` (its window is
-- open) adds the glow of readiness. One mark in the top-right corner, by priority: `Urgent` / `Badge` a red "!",
-- `Count` a number on an amber badge (something waits: 9+ above nine), `Spark` an amber ✽ (something new).
-- `KeyInTip` moves the hotkey from the corner plaque into the tooltip ("Backpack (B)").

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local LongPress = require(script.Parent.Parent.LongPress)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local Tooltip = require(script.Parent.Tooltip)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Icon: UsedAs<string>,
	OnClick: (() -> ())?,
	Hotkey: UsedAs<string>?,
	Tooltip: UsedAs<string>?,
	Size: UsedAs<UDim2>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: UsedAs<number>?,
	Active: UsedAs<boolean>?, -- highlighted (e.g. window open)
	Badge: UsedAs<boolean>?, -- S59: red "!" in the corner (something waits in the window)
	Visible: UsedAs<boolean>?, -- S97: hidden while false (the mounts entry below the mount level)
	Name: string?,
	ArtKey: UsedAs<string?>?, -- S119
	-- owner 2026-12-07 (Logic/HudBar): a right click, or a touch held SecondaryHold seconds, runs this instead of a click
	OnSecondary: (() -> ())?,
	SecondaryHold: number?,
	-- R02: the corner mark (Urgent > Count > Spark; Badge = Urgent) and the hotkey in the tooltip
	Urgent: UsedAs<boolean>?,
	Count: UsedAs<number?>?,
	Spark: UsedAs<boolean>?,
	KeyInTip: boolean?,
}

local MARK = 16 -- the corner mark's side (px)
local MARK_WIDE = 22 -- "9+"

-- The corner mark now: "urgent", "count", "spark" or nil.
local function markOf(use: Fusion.Use, props: Props): string?
	if (props.Urgent ~= nil and use(props.Urgent) == true) or (props.Badge ~= nil and use(props.Badge) == true) then
		return "urgent"
	end
	local count = if props.Count ~= nil then use(props.Count) else nil
	if count ~= nil and count > 0 then
		return "count"
	end
	if props.Spark ~= nil and use(props.Spark) == true then
		return "spark"
	end
	return nil
end

local function IconButton(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local hovered = scope:Value(false)
	local pressed = scope:Value(false)
	local size = Theme.Size.IconButton
	local artShown = ArtIcon.Shown(scope, props.ArtKey)
	local swallow: (() -> boolean)? = nil

	local button = scope:New("TextButton")({
		Name = props.Name or "IconButton",
		AutoButtonColor = false,
		Size = props.Size or UDim2.fromOffset(size, size),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		Visible = if props.Visible ~= nil then props.Visible else true,
		BackgroundColor3 = scope:Tween(
			scope:Computed(function(use): Color3
				if use(pressed) then
					return Theme.Iron.Selected
				elseif use(props.Active) == true then
					return Theme.Iron.Hover
				end
				return if use(hovered) then Theme.Iron.Raised else Theme.Iron.Surface
			end),
			Theme.Anim.Fast
		),
		BackgroundTransparency = 0.05,
		Text = scope:Computed(function(use): string
			return if use(artShown) or UiArtState.waiting(use, use(props.ArtKey)) then "" else use(props.Icon)
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Large,
		TextColor3 = Theme.Iron.Heading,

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
			if swallow and swallow() then
				return
			end
			Sounds.play("click")
			if props.OnClick then
				props.OnClick()
			end
		end,

		[Children] = {
			-- W28: pressed, the tile sinks (a short spring back on release)
			scope:New("UIScale")({
				Scale = scope:Spring(
					scope:Computed(function(use): number
						return if use(pressed) then Theme.Anim.PressScaleIcon else 1
					end),
					Theme.Anim.PressSpeed,
					1
				),
			}),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				-- R02: the amber rim, lit while hovered or active
				Color = scope:Computed(function(use): Color3
					return if use(hovered) or use(props.Active) == true then Theme.Accent.Top else Theme.Iron.Border
				end),
				Transparency = scope:Computed(function(use): number
					return if use(hovered) or use(props.Active) == true then 0 else 0.25
				end),
			}),
			-- R02: the glow of readiness round an active button (its window is open)
			scope:New("Frame")({
				Name = "Glow",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(props.Active) == true
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 3,
						Color = Theme.Glow.Ready,
						Transparency = 0.6,
					}),
				},
			}),
			scope:New("UISizeConstraint")({
				MinSize = Vector2.new(Theme.Size.MinTouch, Theme.Size.MinTouch),
			}),
			ArtIcon.Image(scope, {
				Key = props.ArtKey,
				Tint = Theme.Iron.Heading,
				Size = UDim2.fromScale(0.62, 0.62),
				Position = UDim2.fromScale(0.5, 0.5),
				AnchorPoint = Vector2.new(0.5, 0.5),
			}),
			if props.Hotkey and not props.KeyInTip
				then scope:New("TextLabel")({
						Name = "Hotkey",
						-- S136: the key on a small iron plaque in the corner
						BackgroundColor3 = Theme.Iron.Sunken,
						BackgroundTransparency = Theme.BadgeAlpha,
						AnchorPoint = Vector2.new(1, 1),
						Position = UDim2.new(1, -2, 1, -2),
						Size = UDim2.fromOffset(Theme.Size.KeyHint, Theme.Size.KeyHint),
						AutomaticSize = Enum.AutomaticSize.X,
						Text = props.Hotkey,
						Visible = scope:Computed(function(use): boolean
							return (use(props.Hotkey) or "") ~= ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = Theme.Iron.Text,
						[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
					}) :: any
				else nil,
			-- R02: one corner mark (urgent "!", a count, a spark)
			scope:New("TextLabel")({
				Name = "Badge",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 4, 0, -4),
				-- a two-character count ("9+") gets a wider plate
				Size = scope:Computed(function(use): UDim2
					local count = if markOf(use, props) == "count" and props.Count ~= nil then use(props.Count) else nil
					return UDim2.fromOffset(if (count or 0) > 9 then MARK_WIDE else MARK, MARK)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if markOf(use, props) == "count" then Theme.Badge.Waiting else Theme.Badge.Urgent
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					return if markOf(use, props) == "spark" then 1 else 0
				end),
				Text = scope:Computed(function(use): string
					local mark = markOf(use, props)
					if mark == "count" then
						local count: number = (if props.Count ~= nil then use(props.Count) else nil) or 0
						return if count > 9 then "9+" else tostring(count)
					end
					return if mark == "spark" then "" else "!"
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = scope:Computed(function(use): Color3
					local mark = markOf(use, props)
					if mark == "count" then
						return Theme.Badge.WaitingText
					end
					return if mark == "spark" then Theme.Badge.New else Theme.Badge.UrgentText
				end),
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = scope:Computed(function(use): number
					return if markOf(use, props) == "spark" then 0.2 else 1
				end),
				ZIndex = 3,
				Visible = scope:Computed(function(use): boolean
					return markOf(use, props) ~= nil
				end),
				[Children] = {
					-- something new: a spark, a picture (2026-12-24)
					ArtIcon(scope, {
						Name = "Spark",
						Key = UiArt.hudIcon("fx_sparkle"),
						Glyph = "✽",
						GlyphColor = Theme.Badge.New,
						GlyphStroke = 0.2,
						Size = UDim2.fromScale(1, 1),
						Visible = scope:Computed(function(use): boolean
							return markOf(use, props) == "spark"
						end),
						ZIndex = 3,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Tiny },
					}) :: any,
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Color = Theme.Shade,
						Transparency = scope:Computed(function(use): number
							return if markOf(use, props) == "spark" then 1 else 0
						end),
					}),
				},
			}),
		},
	})

	local onSecondary = props.OnSecondary
	if onSecondary then
		swallow = LongPress.bind(scope, button :: GuiButton, props.SecondaryHold or 0.55, onSecondary)
	end
	local tip = props.Tooltip
	if tip ~= nil then
		local hotkey = props.Hotkey
		if props.KeyInTip and hotkey ~= nil then
			-- R02: the key in the tooltip, not on the button
			Tooltip.attach(
				scope,
				button :: GuiObject,
				scope:Computed(function(use): string
					local key = use(hotkey) or ""
					local text = use(tip)
					return if key ~= "" then `{text} ({key})` else text
				end)
			)
		else
			Tooltip.attach(scope, button :: GuiObject, tip)
		end
	end
	return button
end

return IconButton
