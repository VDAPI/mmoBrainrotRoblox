--!strict
-- HUD R02 (hud.minimapa P4): the game clock, a small iron capsule under the minimap: the part of the day as a drawn
-- sign (dawn, sun, dusk, moon; Logic/DayCycle.period) and the hour "21:40" (DayCycle.hhmm, 10-minute steps). The
-- tooltip names the part of the day and the real minutes to the next dawn or dusk ("Night · dawn in 6 min";
-- DayCycle.untilTurn). Redrawn every REFRESH seconds (no Heartbeat), at once when the map or the server's /daytime
-- attributes change. Shown only on a map with the day and night cycle (a fixed-hour map or a dungeon has no clock to
-- read). A click does nothing. The capsule is one root of a fixed height; its width follows the hour's measured line.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local DayCycle = require(ReplicatedStorage.Shared.Logic.DayCycle)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MapLooks = require(ReplicatedStorage.Shared.Data.MapLooks)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Bare: Fusion.UsedAs<boolean>?, -- no plate of its own (it stands on the area's, Hud/Minimap)
	Position: Fusion.UsedAs<UDim2>?,
	AnchorPoint: Fusion.UsedAs<Vector2>?,
	ZIndex: number?,
	Height: Fusion.UsedAs<number>?, -- default GameClock.HEIGHT
	Hidden: Fusion.UsedAs<boolean>?, -- e.g. while an open window covers the minimap
}

local GameClock = {}

GameClock.REFRESH = 10 -- seconds between redraws
GameClock.HEIGHT = 26 -- the capsule's height (virtual px)
local SIGN = 12 -- the sign of the part of the day
local PAD = 6
local FONT, SIZE = Theme.Fonts.BodyBold, Theme.TextSize.Caption
local SAMPLE = "00:00" -- the widest hour line (the label keeps one width all day)

type Now = { clock: number, period: DayCycle.Period, left: number?, toDusk: boolean }

local function readNow(): Now
	local now = workspace:GetServerTimeNow()
	local offset, hold = workspace:GetAttribute("DayOffset"), workspace:GetAttribute("DayHold")
	local clock = DayCycle.shown(now, offset, hold, Config.DayLength, Config.DayNightShare)
	local left, toDusk = DayCycle.untilTurn(now, offset, hold, Config.DayLength, Config.DayNightShare)
	return { clock = clock, period = DayCycle.period(clock), left = left, toDusk = toDusk }
end

-- Whether the map runs the day and night cycle (Controllers/WorldController.HasDayNight without the controller).
local function cycles(mapId: any): boolean
	local map = if type(mapId) == "string" then Maps.get(mapId) else nil
	return map ~= nil and map.dayNight == true and MapLooks.of(map.id).clock == nil
end

-- The sign of the part of the day, drawn in code: a disc (dawn pale, the sun gold, dusk amber), a crescent at night
-- (the moon's disc with a disc of the capsule's colour over it).
local function sign(scope: Scope, period: Fusion.UsedAs<string>): Instance
	local color = scope:Computed(function(use): Color3
		local p = use(period)
		if p == "dawn" then
			return Theme.Accent.Hot
		elseif p == "day" then
			return Theme.Brass.Bright
		elseif p == "dusk" then
			return Theme.Glow.Lamp
		end
		return Theme.Brass.Light
	end)
	return scope:New("Frame")({
		Name = "Sign",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.new(0, PAD, 0.5, 0),
		Size = UDim2.fromOffset(SIGN, SIGN),
		BackgroundColor3 = color,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({
				Thickness = 1,
				Color = Theme.Shade,
				Transparency = 0.4,
			}),
			-- the night's crescent
			scope:New("Frame")({
				Name = "Shadow",
				Position = UDim2.fromOffset(4, -2),
				Size = UDim2.fromOffset(SIGN - 1, SIGN - 1),
				BackgroundColor3 = Theme.Iron.Sunken,
				Visible = scope:Computed(function(use): boolean
					return use(period) == "night"
				end),
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			}),
		},
	})
end

-- The capsule's width now, 0 on a map without the cycle (Hud/Minimap centres it with the area's plate).
function GameClock.width(use: Fusion.Use, mapId: any): number
	return if cycles(mapId) then PAD + SIGN + 4 + TextMeasure.width(use, SAMPLE, FONT, SIZE) + PAD else 0
end

function GameClock.new(scope: Scope, props: Props?): Instance
	local p: Props = props or {}
	local mapId = State.Value({ "character", "location", "map" })
	local now = scope:Value(readNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local function refresh()
		if alive then
			now:set(readNow())
		end
	end
	task.spawn(function()
		while alive do
			task.wait(GameClock.REFRESH)
			refresh()
		end
	end)
	scope:Observer(mapId):onChange(refresh)
	table.insert(scope, workspace:GetAttributeChangedSignal("DayOffset"):Connect(refresh))
	table.insert(scope, workspace:GetAttributeChangedSignal("DayHold"):Connect(refresh))

	local period = scope:Computed(function(use): string
		return use(now).period
	end)
	local font, size = FONT, SIZE
	local bare = scope:Computed(function(use): boolean
		return p.Bare ~= nil and use(p.Bare) == true
	end)
	local textW = scope:Computed(function(use): number
		return TextMeasure.width(use, SAMPLE, font, size)
	end)
	local root = scope:New("Frame")({
		Name = "GameClock",
		AnchorPoint = p.AnchorPoint,
		Position = p.Position,
		ZIndex = p.ZIndex,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(
				PAD + SIGN + 4 + use(textW) + PAD,
				if p.Height ~= nil then use(p.Height) else GameClock.HEIGHT
			)
		end),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(bare) then 1 else Theme.HudAlpha
		end),
		Visible = scope:Computed(function(use): boolean
			return cycles(use(mapId)) and not (p.Hidden ~= nil and use(p.Hidden) == true)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
				Enabled = scope:Computed(function(use): boolean
					return not use(bare)
				end),
			}),
			sign(scope, period),
			scope:New("TextLabel")({
				Name = "Time",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(PAD + SIGN, 0),
				Size = UDim2.new(1, -(PAD + SIGN), 1, 0),
				Text = scope:Computed(function(use): string
					return DayCycle.hhmm(use(now).clock)
				end),
				FontFace = font,
				TextSize = size,
				TextColor3 = Theme.Iron.Heading,
				TextXAlignment = Enum.TextXAlignment.Center, -- in what the sign leaves
			}),
		},
	})
	Tooltip.attach(
		scope,
		root :: GuiObject,
		scope:Computed(function(use): string
			local n = use(now)
			local name = Text.get(use, `hud.clock.{n.period}`)
			local left = n.left
			if left == nil then
				return name
			end
			local minutes = math.max(1, math.ceil(left / 60))
			return Text.get(use, if n.toDusk then "hud.clock.toDusk" else "hud.clock.toDawn", {
				part = name,
				n = minutes,
			})
		end)
	)
	return root
end

return GameClock
