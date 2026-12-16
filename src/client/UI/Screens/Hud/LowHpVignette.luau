--!strict
-- Low health warning (S134f, DESIGN §23): a vignette pulsing with a heartbeat below Config.LowHp.onPct of max HP
-- (Logic/LowHp: hysteresis, stronger at lower HP), and the `ui.lowHp` heartbeat (silent until the owner picks an id).
-- Purely client side: reads `character.hp` and `derived.values.maxHp`, sends nothing. Off with the setting `lowHpWarn`,
-- while dead (death screen), in the arena stands as a spectator and with the HUD (cutscenes hide the whole HUD root).
-- Below windows and toasts (HUD ZIndex 1).
-- HUD R02 (hud.smierc P5): ONE oval mask instead of four edge bands (their corners overlapped twice and their red lay
-- over the minimap and the action bar): deep cherry going into navy at the screen's edges, the middle clear. The
-- hudfx atlas picture `vignette` once its sheet has an id; until then RINGS nested ovals (rounded frames whose wide
-- outer strokes stack towards the corners), drawn in code.
-- walka-E (SPOJNE 9), merged: the one "pain" layer under 25 % HP: while it shows, the local player's client-side
-- attribute "LowHpPain" is true and the short warm edges of a blow (CombatFxController) stay off; it is hidden while
-- the player's "SpawnProtected" attribute is set (the protection after a respawn, DeathService).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children = Fusion.Children
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>

local CFG = Config.LowHp
-- The code oval's rings: the share of the screen each rounded oval spans (smallest first, drawn first) and their
-- colours, deep cherry inside to navy outside; every ring darkens what lies outside it, so the corners get all of
-- them with the navy on top, the middle of each edge one or two cherry ones, the centre none.
local RINGS = { 0.8, 0.92, 1.05, 1.2 }
local CHERRY = Theme.mix(Theme.Resource.Hp, Theme.Shade, 0.6)
local NAVY = Theme.mix(Theme.Iron.Sunken, Theme.Shade, 0.4)
local RING_COLORS = {
	CHERRY,
	Theme.mix(CHERRY, NAVY, 0.35),
	Theme.mix(CHERRY, NAVY, 0.7),
	NAVY,
}
local OUTER = 4000 -- the stroke reaches past any screen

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

-- One oval ring of the code mask: a clear oval `share` of the screen, everything outside it tinted.
local function ring(scope: Scope, alpha: Fusion.Value<number>, share: number, color: Color3): Instance
	return scope:New("Frame")({
		Name = "Ring",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(share, share),
		BackgroundTransparency = 1,
		Active = false,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = color,
				Thickness = OUTER,
				-- the beat's transparency spread over the rings (four stacked rings reach about its peak)
				Transparency = scope:Computed(function(use): number
					local a: number = use(alpha)
					return 1 - (1 - a) * 0.45
				end),
			}),
		},
	})
end

-- The mask: the atlas oval stretched over the screen, or the code rings.
local function mask(scope: Scope, alpha: Fusion.Value<number>): { Instance }
	local id, r = UiArt.regionArt(UiArt.hudFx("vignette"))
	if id and r then
		return {
			scope:New("ImageLabel")({
				Name = "Oval",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Active = false,
				Image = id,
				ImageRectOffset = Vector2.new(r.x, r.y),
				ImageRectSize = Vector2.new(r.w, r.h),
				ImageColor3 = CHERRY,
				ImageTransparency = alpha,
				ScaleType = Enum.ScaleType.Stretch,
			}),
		}
	end
	local out = {}
	for i, share in RINGS do
		table.insert(out, ring(scope, alpha, share, RING_COLORS[i]))
	end
	return out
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

	-- The mask shares one transparency driven by the heartbeat tween.
	local alpha = scope:Value(1)
	local root = scope:New("Frame")({
		Name = "LowHpVignette",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = Scale.CoverSize,
		BackgroundTransparency = 1,
		Active = false,
		ZIndex = 1,
		Visible = shown,
		ClipsDescendants = true, -- the code rings' strokes reach far past the screen
		[Children] = mask(scope, alpha) :: any,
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
		pulse.Changed:Connect(function(value: number)
			alpha:set(value)
		end)
	)
	task.spawn(function()
		while alive do
			local strength = peek(intensity)
			local interval = LowHp.beatInterval(strength, CFG)
			if peek(shown) and onScreen(root) then
				local peak = 1 - CFG.maxAlpha * (0.45 + 0.55 * strength)
				local rest = 1 - CFG.maxAlpha * (0.2 + 0.3 * strength)
				pulse.Value = rest
				TweenService:Create(pulse, TweenInfo.new(interval * 0.18, Enum.EasingStyle.Quad), { Value = peak })
					:Play()
				task.delay(interval * 0.18, function()
					if alive then
						TweenService:Create(
							pulse,
							TweenInfo.new(interval * 0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.Out),
							{ Value = rest }
						):Play()
					end
				end)
				if focused then
					Sounds.key("ui.lowHp", 0.6 + 0.4 * strength)
				end
			else
				pulse.Value = 1
			end
			task.wait(interval)
		end
	end)

	return root
end

return LowHpVignette
