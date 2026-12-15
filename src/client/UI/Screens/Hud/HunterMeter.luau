--!strict
-- Hunter A (Data/HunterRules): the Focus / Momentum meter over the cast line. A seed of P0: it reads the stacks of the
-- own effects "focus" and "momentum" from the character's "Effects" attribute (Logic/EffectStack.stacksOf, like the
-- Arcane Charges) and draws nothing while both are 0, so no character without the Hunter's nodes ever sees it. P1
-- (Focus) owns this file and gives it its look; P2 (Momentum) feeds it through the same attribute.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Fusion.UsedAs<Model?>,
	Position: Fusion.UsedAs<UDim2>,
}

type Reading = { kind: string, stacks: number }

local NONE: Reading = { kind = "", stacks = 0 }

local function read(model: Model?): Reading
	if not model then
		return NONE
	end
	local raw = model:GetAttribute("Effects")
	if raw == nil then
		return NONE
	end
	local now = Workspace:GetServerTimeNow()
	for _, kind in { "focus", "momentum" } do
		local stacks = EffectStack.stacksOf(raw, kind, now)
		if stacks > 0 then
			return { kind = kind, stacks = stacks }
		end
	end
	return NONE
end

local function HunterMeter(scope: Scope, props: Props): Instance
	local reading = scope:Value(NONE)
	local connection: RBXScriptConnection? = nil
	local function watch(model: Model?)
		if connection then
			connection:Disconnect()
			connection = nil
		end
		reading:set(read(model))
		if model then
			connection = model:GetAttributeChangedSignal("Effects"):Connect(function()
				reading:set(read(model))
			end)
		end
	end
	scope:Observer(props.Model):onBind(function()
		watch(Fusion.peek(props.Model))
	end)
	table.insert(scope, function()
		if connection then
			connection:Disconnect()
		end
	end)
	return scope:New("TextLabel")({
		Name = "HunterMeter",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = props.Position,
		Size = UDim2.fromOffset(0, Theme.TextSize.Small + 8),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Iron.Heading,
		Visible = scope:Computed(function(use): boolean
			return use(reading).stacks > 0
		end),
		Text = scope:Computed(function(use): string
			local r = use(reading)
			if r.kind == "momentum" then
				return `» {r.stacks}/{HunterRules.Momentum.maxStacks}`
			end
			return `◎ {r.stacks}`
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, Theme.Padding.Small),
				PaddingRight = UDim.new(0, Theme.Padding.Small),
			}),
		},
	})
end

return HunterMeter
