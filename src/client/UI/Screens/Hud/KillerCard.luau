--!strict
-- "Defeated by a player" (audit pvp_strefy P7, 2026-12-15 pvp_list_gonczy): a small iron card on the death screen
-- (Hud/DeathScreen) after a PvP death, from the state branch `pvpDeath` (BountyService): the killer's name, level and
-- class, the last blow (skill and damage, when it was a direct hit), and two buttons: "Ignore" hides the card,
-- "Remember" marks the killer on our minimap and world map for Data/Bounty.rememberSeconds while we share a map
-- (PvpRemember). What "Remember" does sits behind the (i). Its height is fixed (HudZones.DEATH.card minus the list's
-- gap), so the death screen's content grows by exactly that much.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local Net = require(ReplicatedStorage.Shared.Net)
local Skills = require(ReplicatedStorage.Shared.Data.Skills)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local Types = require(ReplicatedStorage.Shared.Types)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local HEIGHT = 118 -- 8 + name 26 + 4 + blow 22 + 6 + buttons 44 + 8
local PAD = 8
local BUTTONS = Theme.Size.MinTouch

export type Props = {
	Card: Fusion.UsedAs<Types.PvpDeathCard?>,
	Shown: Fusion.UsedAs<boolean>,
	OnIgnore: () -> (),
	LayoutOrder: number?,
}

local function KillerCard(scope: Scope, props: Props): Instance
	local busy = scope:Value(false)
	local card = props.Card

	local who = scope:Computed(function(use): string
		local c: Types.PvpDeathCard? = use(card)
		if not c then
			return ""
		end
		local level = Text.get(use, "nameplate.level", { level = c.level })
		return `{c.name} · {level} · {Text.get(use, `class.{c.class}.name`)}`
	end)
	-- the last blow ("Cleave · 412", the swords before it), else the plain heading
	local blow = scope:Computed(function(use): string
		local c: Types.PvpDeathCard? = use(card)
		if not c or c.amount == nil then
			return Text.get(use, "bounty.card.title")
		end
		local def = if c.skill then Skills.get(c.skill) else nil
		local skill = if def then Text.get(use, def.nameKey) else Text.get(use, "bounty.card.basic")
		return `{skill} · {Format.number(c.amount)}`
	end)
	local remembered = scope:Computed(function(use): boolean
		local c: Types.PvpDeathCard? = use(card)
		return c ~= nil and c.remembered == true
	end)

	local function remember()
		if Fusion.peek(busy) or Fusion.peek(remembered) then
			return
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("PvpRemember")
			busy:set(false)
			if not ok then
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	return scope:New("Frame")({
		Name = "KillerCard",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.new(1, 0, 0, HEIGHT),
		Visible = props.Shown,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.08,
		BorderSizePixel = 0,
		ZIndex = 52,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Iron.Danger,
				Thickness = 1.5,
				Transparency = 0.2,
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 12),
				PaddingTop = UDim.new(0, PAD),
				PaddingBottom = UDim.new(0, PAD),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, 4),
			}),
			scope:New("TextLabel")({
				Name = "Who",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 26),
				BackgroundTransparency = 1,
				Text = who,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 53,
			}),
			scope:New("Frame")({
				Name = "BlowRow",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 22),
				BackgroundTransparency = 1,
				ZIndex = 53,
				[Children] = {
					ArtIcon(scope, {
						Key = UiArt.hudIcon("attack"),
						Glyph = "×",
						GlyphColor = Theme.Iron.TextMuted,
						Size = UDim2.fromOffset(22, 22),
						ZIndex = 53,
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
					}) :: any,
					InfoLine.new(scope, {
						Name = "Blow",
						Position = UDim2.fromOffset(24, 0),
						Size = UDim2.new(1, -24, 1, 0),
						Center = true,
						Text = blow,
						Info = Text.T(scope, "bounty.card.info"),
						Surface = "iron",
						Color = Theme.Iron.TextMuted,
						ZIndex = 53,
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, BUTTONS + 2),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Bottom,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					Button(scope, {
						Surface = "iron",
						Name = "KillerIgnore",
						LayoutOrder = 1,
						Size = UDim2.new(0.5, -4, 0, BUTTONS),
						Variant = "secondary",
						Text = Text.T(scope, "bounty.card.ignore"),
						OnClick = props.OnIgnore,
					}),
					Button(scope, {
						Surface = "iron",
						Name = "KillerRemember",
						LayoutOrder = 2,
						Size = UDim2.new(0.5, -4, 0, BUTTONS),
						Variant = "danger",
						Disabled = scope:Computed(function(use): boolean
							return use(busy) or use(remembered)
						end),
						Text = scope:Computed(function(use): string
							return Text.get(
								use,
								if use(remembered) then "bounty.card.remembered" else "bounty.card.remember"
							)
						end),
						OnClick = remember,
					}),
				},
			}),
		},
	})
end

return KillerCard
