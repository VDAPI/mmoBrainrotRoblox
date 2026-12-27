--!strict
-- HUD R02 (package `pasek`, audit hud.pasek P4 + owner's answer R01/PYTANIA 7): the Cloak of Luring as the third flask
-- of the action bar's potion group (Hud/PotionBar), right of the two potions, on its key V. Shown only while the account
-- has cloak time (never a dead button). A press uses it (UI/LureUse, as the key and Hud/LureButton in the Auto popover);
-- its cooldown is the same round clock dial as a potion's (Hud/CooldownDial) with the seconds; on = a brass rim, off =
-- grey, paused (`lure.blocked`) = amber and dimmed, the block's sentence in the tooltip's details. The time left only in
-- the tooltip (audit: "2 h" off the bar).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Config = require(ReplicatedStorage.Shared.Config)
local CooldownDial = require(script.Parent.CooldownDial)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Keybinds = require(script.Parent.Parent.Parent.Keybinds)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local LureUse = require(script.Parent.Parent.Parent.LureUse)
local Motion = require(script.Parent.Parent.Parent.Motion)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Size: number, -- the flask's side (Hud/PotionBar's SIZE)
	LayoutOrder: number?,
	PlateText: number, -- the key plate's text size
}

local LureSlot = {}

-- Whether the account has cloak time now (the slot shows; Hud/PotionBar widens its group by it).
function LureSlot.owned(scope: Scope): Fusion.Computed<boolean>
	local lure = State.Value({ "account", "lure" })
	return scope:Computed(function(use): boolean
		local state = use(lure)
		return type(state) == "table" and Lure.left(state, Workspace:GetServerTimeNow()) > 0
	end)
end

function LureSlot.new(scope: Scope, props: Props): Instance
	local size = props.Size
	local lure = State.Value({ "account", "lure" })
	local runtime = State.Value({ "lure" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	-- the clock ticks once a second while the account has cloak time, ten times a second while the dial turns
	task.spawn(function()
		while alive do
			local rt = Fusion.peek(runtime)
			local turning = LureUse.wait(rt, Fusion.peek(now)) > 0
			task.wait(if turning then 0.1 else 1)
			local state = Fusion.peek(lure)
			if alive and type(state) == "table" and (state.untilTs or 0) > Fusion.peek(now) then
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)

	local left = scope:Computed(function(use): number
		local state = use(lure)
		return Lure.left(if type(state) == "table" then state else nil, use(now))
	end)
	local on = scope:Computed(function(use): boolean
		local state = use(lure)
		return type(state) == "table" and state.on == true
	end)
	local blocked = scope:Computed(function(use): string?
		local rt = use(runtime)
		return if use(on) and type(rt) == "table" and type(rt.blocked) == "string" then rt.blocked else nil
	end)
	local readyIn = scope:Computed(function(use): number
		local rt = use(runtime)
		local readyAt = if type(rt) == "table" and type(rt.readyAt) == "number" then rt.readyAt else 0
		return math.max(0, readyAt - use(now))
	end)
	local fraction = scope:Computed(function(use): number
		return math.clamp(use(readyIn) / math.max(1, Config.Lure.cooldown), 0, 1)
	end)
	local timeText = scope:Computed(function(use): string
		local key, args = Lure.timeKey(use(left))
		return Text.get(use, key, args)
	end)
	local keyLabel = Keybinds.Label(scope, "lure")

	local pressedAt: number? = nil
	local button = scope:New("TextButton")({
		Name = "LureSlot",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(size, size),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = Theme.HudAlpha,
		Text = "",
		Visible = scope:Computed(function(use): boolean
			return use(left) > 0
		end),
		[OnEvent("InputBegan")] = function(input: InputObject)
			pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
		end,
		[OnEvent("Activated")] = function()
			local heldFor = if pressedAt then os.clock() - pressedAt else 0
			pressedAt = nil
			if heldFor >= PotionPress.TIP_HOLD then
				return
			end
			LureUse.use()
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = scope:Computed(function(use): Color3
					if use(blocked) ~= nil then
						return Theme.Glyph.Amber
					end
					return if use(on) then Theme.Brass.Bright else Theme.Iron.TextMuted
				end),
			}),
			-- the cloak: the HUD icon sheet's picture, the old glyph until it is uploaded
			ArtIcon(scope, {
				Name = "Icon",
				Key = UiArt.hudIcon("lure"),
				Glyph = "◎",
				GlyphColor = scope:Computed(function(use): Color3
					return if use(on) then Theme.Glyph.Lure else Theme.Iron.TextMuted
				end),
				ImageScale = 0.7,
				Disabled = scope:Computed(function(use): boolean
					return not use(on)
				end),
				Transparency = scope:Computed(function(use): number
					return if use(blocked) ~= nil then 0.45 else 0
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
			}),
			CooldownDial(scope, { Fraction = fraction, Round = true, ZIndex = 3 }),
			scope:New("TextLabel")({
				Name = "Seconds",
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(1, 1),
				Text = scope:Computed(function(use): string
					local w = use(readyIn)
					return if w > 0 then tostring(math.ceil(w)) else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.1,
				ZIndex = 5,
			}),
			scope:New("TextLabel")({
				Name = "Key",
				Visible = scope:Computed(function(use): boolean
					return use(Device.Touch) ~= true
				end),
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 1),
				Size = UDim2.fromOffset(props.PlateText + 4, props.PlateText + 4),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = Theme.BadgeAlpha,
				Text = keyLabel,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = props.PlateText,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 6,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 3), PaddingRight = UDim.new(0, 3) }),
				},
			}),
		},
	})
	Motion.feedback(scope, button :: GuiButton, UDim.new(0.5, 0))
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			local state = if use(blocked) ~= nil
				then Text.get(use, "hud.lure.paused")
				elseif use(on) then Text.get(use, "hud.lure.on")
				else Text.get(use, "hud.lure.off")
			return Text.get(use, "hud.lure", { state = state, time = use(timeText) })
		end),
		scope:Computed(function(use): string?
			local reason = use(blocked)
			return if reason then Text.get(use, reason) else nil
		end)
	)
	return button
end

return LureSlot
