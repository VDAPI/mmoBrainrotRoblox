--!strict
-- Low health warning (S134f, DESIGN §23): a vignette pulsing with a heartbeat below Config.LowHp.onPct of max HP
-- (Logic/LowHp: hysteresis, stronger at lower HP), and the `ui.lowHp` heartbeat (silent until the owner picks an id).
-- Purely client side: reads `character.hp` and `derived.values.maxHp`, sends nothing. Off with the setting `lowHpWarn`,
-- while dead (death screen), in the arena stands as a spectator and with the HUD (cutscenes hide the whole HUD root).
-- Below windows and toasts (HUD ZIndex 1).
-- Owner 2026-12-29 ("light the whole screen's edge up when I am low on HP"): four red edges drawn in code. The atlas
-- picture used before is black, and a picture's tint multiplies its colours, so in the game it stayed a faint shadow.
-- On and off fade; on the low graphics level (no motion) the edges stay lit without beating.
-- walka-E (SPOJNE 9), merged: the one "pain" layer under 25 % HP: while it shows, the local player's client-side
-- attribute "LowHpPain" is true and the short warm edges of a blow (CombatFxController) stay off; it is hidden while
-- the player's "SpawnProtected" attribute is set (the protection after a respawn, DeathService).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>

local CFG = Config.LowHp
local RED = Theme.mix(Theme.Resource.Hp, Theme.Shade, 0.12)
-- How far an edge reaches into the screen (share of its height for the top and bottom, of its width for the sides).
local DEPTH_Y = 0.24
local DEPTH_X = 0.15
-- Clear inside, soft at first, red at the very edge.
local FALLOFF = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0),
	NumberSequenceKeypoint.new(0.3, 0.5),
	NumberSequenceKeypoint.new(0.65, 0.85),
	NumberSequenceKeypoint.new(1, 1),
})
local FADE = 0.4 -- seconds the light takes to come up or go out

-- Visible on screen: this frame and every GuiObject / ScreenGui above it is shown.
local function onScreen(instance: Instance): boolean
	local node: Instance? = instance
	while node do
		if node:IsA("GuiObject") and not node.Visible then
			return false
		elseif node:IsA("LayerCollector") then
			return node.Enabled
		end
		node = node.Parent
	end
	return false
end

-- One red edge: `rotation` turns the falloff so its strong end lies on the screen's edge.
local function edge(
	scope: Scope,
	alpha: Fusion.Value<number>,
	name: string,
	anchor: Vector2,
	size: UDim2,
	rotation: number
): Instance
	return scope:New("Frame")({
		Name = name,
		AnchorPoint = anchor,
		Position = UDim2.fromScale(anchor.X, anchor.Y),
		Size = size,
		BackgroundColor3 = RED,
		BackgroundTransparency = alpha,
		BorderSizePixel = 0,
		Active = false,
		[Children] = scope:New("UIGradient")({ Rotation = rotation, Transparency = FALLOFF }),
	})
end

local function edges(scope: Scope, alpha: Fusion.Value<number>): { Instance }
	local wide, tall = UDim2.fromScale(1, DEPTH_Y), UDim2.fromScale(DEPTH_X, 1)
	return {
		edge(scope, alpha, "Top", Vector2.new(0, 0), wide, 90),
		edge(scope, alpha, "Bottom", Vector2.new(0, 1), wide, -90),
		edge(scope, alpha, "Left", Vector2.new(0, 0), tall, 0),
		edge(scope, alpha, "Right", Vector2.new(1, 0), tall, 180),
	}
end

local function LowHpVignette(scope: Scope): Instance
	local hp = State.Value({ "character", "hp" })
	local maxHp = State.Value({ "derived", "values", "maxHp" })
	local enabled = State.Value({ "account", "settings", "lowHpWarn" })
	local death = State.Value({ "death" })
	local tourney = State.Value({ "tourney" })

	local on = scope:Value(false)
	local intensity = scope:Value(0)
	local function update()
		local isOn, strength = LowHp.state(peek(hp), peek(maxHp), peek(on), CFG)
		on:set(isOn)
		intensity:set(strength)
	end
	update()
	scope:Observer(hp):onChange(update)
	scope:Observer(maxHp):onChange(update)

	local spectator = scope:Computed(function(use): boolean
		local t = use(tourney)
		local me = type(t) == "table" and type(t.live) == "table" and t.live.me or nil
		return type(me) == "table" and me.state == "spectator"
	end)
	-- walka-E: no warning while the respawn protection lasts (the attribute of DeathService)
	local player = Players.LocalPlayer
	local protected = scope:Value(player:GetAttribute("SpawnProtected") == true)
	table.insert(
		scope,
		player:GetAttributeChangedSignal("SpawnProtected"):Connect(function()
			protected:set(player:GetAttribute("SpawnProtected") == true)
		end)
	)
	local shown = scope:Computed(function(use): boolean
		return use(on) and use(enabled) ~= false and use(death) == nil and not use(spectator) and not use(protected)
	end)
	-- walka-E: tell the hit effects that the vignette is the pain layer now (client side, not replicated)
	local function markPain()
		player:SetAttribute("LowHpPain", peek(shown) == true)
	end
	markPain()
	scope:Observer(shown):onChange(markPain)
	table.insert(scope, function()
		player:SetAttribute("LowHpPain", nil)
	end)

	-- The edges share one transparency driven by the heartbeat tween.
	local alpha = scope:Value(1)
	local lit = scope:Value(peek(shown)) -- stays true while the light fades out
	local root = scope:New("Frame")({
		Name = "LowHpVignette",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = Scale.CoverSize,
		BackgroundTransparency = 1,
		Active = false,
		ZIndex = 1,
		Visible = lit,
		[Children] = edges(scope, alpha) :: any,
	})
	local focused = true
	table.insert(
		scope,
		UserInputService.WindowFocused:Connect(function()
			focused = true
		end)
	)
	table.insert(
		scope,
		UserInputService.WindowFocusReleased:Connect(function()
			focused = false
		end)
	)

	-- Heartbeat: a quick rise to the strength of this beat and a slower fade, then the next beat.
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local pulse = Instance.new("NumberValue")
	pulse.Value = 1
	table.insert(scope, pulse)
	table.insert(
		scope,
		pulse:GetPropertyChangedSignal("Value"):Connect(function()
			alpha:set(pulse.Value)
		end)
	)
	local tween: Tween? = nil
	local function go(seconds: number, value: number, style: Enum.EasingStyle)
		if tween then
			tween:Cancel()
		end
		local new =
			TweenService:Create(pulse, TweenInfo.new(seconds, style, Enum.EasingDirection.Out), { Value = value })
		tween = new
		new:Play()
	end
	local quality = State.Value({ "account", "settings", "quality" })
	local function levels(): (number, number)
		local strength = peek(intensity)
		return 1 - CFG.maxAlpha * (0.3 + 0.3 * strength), 1 - CFG.maxAlpha * (0.55 + 0.45 * strength)
	end
	scope:Observer(shown):onChange(function()
		if peek(shown) then
			lit:set(true)
			go(FADE, (levels()), Enum.EasingStyle.Sine)
			return
		end
		go(FADE, 1, Enum.EasingStyle.Sine)
		task.delay(FADE, function()
			if alive and not peek(shown) then
				lit:set(false)
			end
		end)
	end)
	task.spawn(function()
		while alive do
			local strength = peek(intensity)
			local interval = LowHp.beatInterval(strength, CFG)
			if peek(shown) and onScreen(root) then
				local rest, peak = levels()
				if GraphicsLevel.get(peek(quality)).motion then
					go(interval * 0.25, peak, Enum.EasingStyle.Quad)
					task.delay(interval * 0.25, function()
						if alive and peek(shown) then
							go(interval * 0.7, rest, Enum.EasingStyle.Sine)
						end
					end)
				else
					go(FADE, (rest + peak) / 2, Enum.EasingStyle.Sine)
				end
				if focused then
					Sounds.key("ui.lowHp", 0.6 + 0.4 * strength)
				end
			end
			task.wait(interval)
		end
	end)

	return root
end

return LowHpVignette
