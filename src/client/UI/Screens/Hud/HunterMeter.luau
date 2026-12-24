--!strict
-- Hunter A (Data/HunterRules): the Focus / Momentum meter over the cast line. It reads the stacks of the own effects
-- "focus" and "momentum" from the character's "Effects" attribute (Logic/EffectStack.stacksOf, like the Arcane
-- Charges) and draws nothing while both are 0, so no character without the Hunter's nodes ever sees it. One small
-- pill: the glyph, the effect's name (effect.focus / effect.momentum) and one pip per charge or stack it may hold
-- (Focus: the model's "FocusMax" from HunterFocusService, Momentum: HunterRules.Momentum.maxStacks); full = brass
-- pips, a brass name and a brass edge. P1 (Focus) owns the look; P2 (Momentum) feeds it through the same attribute.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Fusion.UsedAs<Model?>,
	Position: Fusion.UsedAs<UDim2>,
}

type Reading = { kind: string, stacks: number, max: number }

local NONE: Reading = { kind = "", stacks = 0, max = 0 }
local GLYPH: { [string]: string } = { focus = "◎", momentum = "»" }
local ART: { [string]: string } = { focus = "target", momentum = "cue_run" } -- hudicons
local PIPS = math.max(HunterRules.Momentum.maxStacks, HunterRules.Focus.longBreathCharges, 3) -- pips built once
local PIP = 8 -- px: a focus pip (few, round)
local PIP_THIN = 5 -- px wide: a momentum pip (ten in a row)

local function focusMax(model: Model): number
	local max = model:GetAttribute("FocusMax")
	return if type(max) == "number" and max >= 1 then math.floor(max) else HunterRules.Focus.maxCharges
end

local function read(model: Model?): Reading
	if not model then
		return NONE
	end
	local raw = model:GetAttribute("Effects")
	if raw == nil then
		return NONE
	end
	local now = Workspace:GetServerTimeNow()
	local focus = EffectStack.stacksOf(raw, "focus", now)
	if focus > 0 then
		local max = focusMax(model)
		return { kind = "focus", stacks = math.min(focus, max), max = max }
	end
	local momentum = EffectStack.stacksOf(raw, "momentum", now)
	if momentum > 0 then
		local max = HunterRules.Momentum.maxStacks
		return { kind = "momentum", stacks = math.min(momentum, max), max = max }
	end
	return NONE
end

local function HunterMeter(scope: Scope, props: Props): Instance
	local reading = scope:Value(NONE)
	local connections: { RBXScriptConnection } = {}
	local function unwatch()
		for _, c in connections do
			c:Disconnect()
		end
		table.clear(connections)
	end
	local function watch(model: Model?)
		unwatch()
		reading:set(read(model))
		if model then
			local function refresh()
				reading:set(read(model))
			end
			table.insert(connections, model:GetAttributeChangedSignal("Effects"):Connect(refresh))
			table.insert(connections, model:GetAttributeChangedSignal("FocusMax"):Connect(refresh))
		end
	end
	scope:Observer(props.Model):onBind(function()
		watch(Fusion.peek(props.Model))
	end)
	table.insert(scope, unwatch)

	local full = scope:Computed(function(use): boolean
		local r = use(reading)
		return r.max > 0 and r.stacks >= r.max
	end)

	local pips: { Instance } = {}
	for i = 1, PIPS do
		table.insert(
			pips,
			scope:New("Frame")({
				Name = `Pip{i}`,
				LayoutOrder = 10 + i,
				BorderSizePixel = 0,
				Visible = scope:Computed(function(use): boolean
					return i <= use(reading).max
				end),
				Size = scope:Computed(function(use): UDim2
					return if use(reading).kind == "momentum"
						then UDim2.fromOffset(PIP_THIN, PIP + 2)
						else UDim2.fromOffset(PIP, PIP)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					if i > use(reading).stacks then
						return Theme.Resource.Track
					end
					return if use(full) then Theme.Brass.Bright else Theme.Iron.Text
				end),
				[Children] = {
					scope:New("UICorner")({
						CornerRadius = scope:Computed(function(use): UDim
							return if use(reading).kind == "momentum" then UDim.new(0, 2) else Theme.Corner.Round
						end),
					}),
				},
			})
		)
	end

	return scope:New("Frame")({
		Name = "HunterMeter",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = props.Position,
		Size = UDim2.fromOffset(0, Theme.TextSize.Small + 8),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Visible = scope:Computed(function(use): boolean
			return use(reading).stacks > 0
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				Color = Theme.Brass.Bright,
				Thickness = 1,
				Transparency = scope:Computed(function(use): number
					return if use(full) then 0 else 1
				end),
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Small),
				PaddingRight = UDim.new(0, Theme.Padding.Small),
			}),
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 3),
			}),
			ArtIcon(scope, {
				Name = "Icon",
				LayoutOrder = 0,
				Key = scope:Computed(function(use): string?
					local icon = ART[use(reading).kind]
					return if icon then UiArt.hudIcon(icon) else nil
				end),
				Glyph = scope:Computed(function(use): string
					return GLYPH[use(reading).kind] or ""
				end),
				GlyphColor = Theme.Iron.Heading,
				Size = UDim2.fromOffset(18, 18),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
			}),
			scope:New("TextLabel")({
				Name = "Label",
				LayoutOrder = 1,
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(full) then Theme.Brass.Bright else Theme.Iron.Heading
				end),
				Text = scope:Computed(function(use): string
					local kind = use(reading).kind
					if kind == "" then
						return ""
					end
					return Text.get(use, `effect.{kind}`)
				end),
			}),
			scope:New("Frame")({
				Name = "Gap",
				LayoutOrder = 2,
				BackgroundTransparency = 1,
				Size = UDim2.fromOffset(2, 1),
			}),
			pips :: any, -- Fusion flattens a nested array of children
		},
	})
end

return HunterMeter
