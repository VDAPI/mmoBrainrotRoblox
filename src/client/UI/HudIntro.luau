--!strict
-- start-R02 (audit "start_systemy" P3, owner 2026-12-15): a HUD button that just appeared (Logic/HudReveal: the end of
-- the tutorial, a level) pulses for PULSE seconds with a bubble of one sentence under it (Locale `hud.intro.<id>`),
-- one button at a time, so the player sees what is new and what it is for. ScreenController queues the new ids;
-- Hud/init's bar buttons wear the pulse (`attach`).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Text = require(script.Parent.Text)
local Theme = require(script.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local HudIntro = {}

HudIntro.PULSE = 3
local BEAT = 0.4
local BUBBLE_W = 230

local scope = Fusion.scoped(Fusion)
-- the button pulsing now and the beat of its pulse
HudIntro.Current = scope:Value(nil :: string?)
local beat = scope:Value(false)

local waiting: { string } = {}
local running = false

local function run()
	if running then
		return
	end
	running = true
	task.spawn(function()
		while #waiting > 0 do
			local id = table.remove(waiting, 1) :: string
			HudIntro.Current:set(id)
			local t = 0
			while t < HudIntro.PULSE do
				beat:set(not Fusion.peek(beat))
				task.wait(BEAT)
				t += BEAT
			end
			HudIntro.Current:set(nil)
			task.wait(0.2)
		end
		running = false
	end)
end

-- Queues the buttons that just appeared (each once).
function HudIntro.queue(ids: { string })
	for _, id in ids do
		if not table.find(waiting, id) and Fusion.peek(HudIntro.Current) ~= id then
			table.insert(waiting, id)
		end
	end
	run()
end

-- Drops what waits (a character switch).
function HudIntro.reset()
	table.clear(waiting)
end

-- Gives a bar button `button` of view `id` its pulse and its bubble.
function HudIntro.attach(s: Scope, button: Instance, id: string)
	local on = s:Computed(function(use): boolean
		return use(HudIntro.Current) == id
	end)
	s:New("UIStroke")({
		Name = "IntroPulse",
		Parent = button,
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		Color = Theme.Brass.Bright,
		Thickness = s:Tween(
			s:Computed(function(use): number
				if not use(on) then
					return 0
				end
				return if use(beat) then 4 else 2
			end),
			TweenInfo.new(BEAT, Enum.EasingStyle.Sine)
		),
		Transparency = s:Computed(function(use): number
			return if use(on) then 0 else 1
		end),
	})
	local key = `hud.intro.{id}`
	if not Locale.has(key) then
		return
	end
	s:New("TextLabel")({
		Name = "IntroBubble",
		Parent = button,
		AnchorPoint = Vector2.new(0.5, 0),
		Position = UDim2.new(0.5, 0, 1, 10),
		Size = UDim2.fromOffset(BUBBLE_W, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.05,
		Text = Text.T(s, key),
		TextWrapped = true,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Iron.Text,
		ZIndex = 30,
		Visible = on,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Bright,
				Thickness = Theme.Stroke.Normal,
			}),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
			}),
		},
	})
end

return HudIntro
