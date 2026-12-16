--!strict
-- HUD R02 hud.cel (P2, P13): the cast line of a target or a boss, under its frame or its bar. One strip: the name left
-- (cut with an ellipsis), the seconds right and, for a channel the party breaks with damage, "BREAK IT" by them.
--   kind "avoid"    a blow to get out of (amber): fills with the time gone
--   kind "channel"  a channel to break (purple): fills with the share of the damage dealt (Components/ChannelBar)
--   kind "plain"    a cast nobody can stop (grey): fills with the time gone
-- `Cast` is nil (hidden) or { name, kind, start, seconds } / { name, kind = "channel", endsAt, need, done }, every time
-- in server time (Workspace:GetServerTimeNow). The line runs its own clock only while a cast shows (one Heartbeat per
-- running line, none while idle; a caller's `Now` instead, when it has one). Logic/TargetHud.castShare gives the fill and the seconds left.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local TargetHud = require(ReplicatedStorage.Shared.Logic.TargetHud)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children
local peek = Fusion.peek

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Cast = {
	name: string,
	kind: "avoid" | "channel" | "plain",
	start: number?,
	seconds: number?,
	endsAt: number?,
	need: number?,
	done: number?,
}

export type Props = {
	Cast: Fusion.StateObject<Cast?>,
	-- the clock the cast's times are in, when the caller already runs one (default: server time, own Heartbeat)
	Now: UsedAs<number>?,
	Position: UsedAs<UDim2>?,
	Size: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	LayoutOrder: number?,
	Name: string?,
	ZIndex: number?,
	Visible: UsedAs<boolean>?, -- shown only while this is true too
	TextSize: number?, -- default Theme.TextSize.Tiny (13)
}

local PAD = 6
local TAG_PAD = 5

local PURPLE = Theme.Plate.Elite2
local KIND_FILL: { [string]: Color3 } = {
	avoid = Theme.Accent.base,
	channel = Theme.mix(PURPLE, Theme.Shade, 0.4),
	plain = Theme.mix(Theme.Iron.TextMuted, Theme.Shade, 0.35),
}
local KIND_EDGE: { [string]: Color3 } = {
	avoid = Theme.Glow.lamp,
	channel = PURPLE,
	plain = Theme.Iron.TextMuted,
}

-- "2,4" in Polish (format.decimal), as the skill bar's cooldowns
local function seconds(use: Fusion.Use, left: number): string
	local text = string.gsub(string.format("%.1f", left), "%.", Text.get(use, "format.decimal"))
	return Text.get(use, "hud.castLine.seconds", { time = text })
end

local function CastLine(scope: Scope, props: Props): Instance
	local size = props.TextSize or Theme.TextSize.Tiny
	local now: UsedAs<number>
	if props.Now ~= nil then
		now = props.Now
	else
		local own = scope:Value(Workspace:GetServerTimeNow())
		now = own
		local connection: RBXScriptConnection? = nil
		local function stop()
			if connection then
				connection:Disconnect()
				connection = nil
			end
		end
		table.insert(scope, stop)
		scope:Observer(props.Cast):onBind(function()
			if peek(props.Cast) ~= nil then
				own:set(Workspace:GetServerTimeNow())
				if not connection then
					connection = RunService.Heartbeat:Connect(function()
						own:set(Workspace:GetServerTimeNow())
					end)
				end
			else
				stop()
			end
		end)
	end

	local kind = scope:Computed(function(use): string
		local c = use(props.Cast)
		return if c then c.kind else "avoid"
	end)
	local share = scope:Computed(function(use): number
		local fill = TargetHud.castShare(use(props.Cast), use(now))
		return fill
	end)
	local timeText = scope:Computed(function(use): string
		local c = use(props.Cast)
		if not c then
			return ""
		end
		local _, left = TargetHud.castShare(c, use(now))
		return seconds(use, left)
	end)
	local tagText = scope:Computed(function(use): string
		return if use(kind) == "channel" then Text.get(use, "hud.cast.interrupt") else ""
	end)
	local tagW = scope:Computed(function(use): number
		local t = use(tagText)
		return if t == "" then 0 else TextMeasure.width(use, t, Theme.Fonts.BodyBold, size) + 2 * TAG_PAD
	end)
	-- the seconds' room: "10,0 s" at most, so the name does not move while the time runs down
	local timeW = scope:Computed(function(use): number
		return TextMeasure.width(use, seconds(use, 10), Theme.Fonts.BodyBold, size) + 2
	end)

	return scope:New("Frame")({
		Name = props.Name or "CastLine",
		Position = props.Position,
		Size = props.Size or UDim2.new(1, 0, 0, TargetHud.CAST_H),
		AnchorPoint = props.AnchorPoint,
		LayoutOrder = props.LayoutOrder,
		ZIndex = props.ZIndex,
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.1,
		ClipsDescendants = true,
		Visible = scope:Computed(function(use): boolean
			if use(props.Cast) == nil then
				return false
			end
			return props.Visible == nil or use(props.Visible :: any) == true
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = scope:Computed(function(use): Color3
					return KIND_EDGE[use(kind)] or Theme.Brass.Line
				end),
			}),
			scope:New("Frame")({
				Name = "Fill",
				BorderSizePixel = 0,
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromScale(use(share), 1)
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return KIND_FILL[use(kind)] or KIND_FILL.plain
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.3)),
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Spell",
				Position = UDim2.fromOffset(PAD, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(2 * PAD + use(tagW) + use(timeW) + 4), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local c = use(props.Cast)
					return if c then c.name else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = size,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.3,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = 2,
			}),
			scope:New("TextLabel")({
				Name = "Interrupt",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(PAD + use(timeW) + 2), 0.5, 0)
				end),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(tagW), 1, -4)
				end),
				Visible = scope:Computed(function(use): boolean
					return use(tagText) ~= ""
				end),
				BackgroundColor3 = Theme.Accent.base,
				Text = tagText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = size,
				TextColor3 = Theme.Accent.text,
				ZIndex = 2,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			}),
			scope:New("TextLabel")({
				Name = "Time",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -PAD, 0, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(timeW), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = timeText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = size,
				TextColor3 = Theme.Iron.Text,
				TextStrokeColor3 = Theme.Iron.Surface,
				TextStrokeTransparency = 0.3,
				TextXAlignment = Enum.TextXAlignment.Right,
				ZIndex = 2,
			}),
		},
	})
end

return CastLine
