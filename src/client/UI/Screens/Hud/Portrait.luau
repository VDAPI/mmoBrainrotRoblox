--!strict
-- The HUD's portrait. Owner 2026-12-27 ("I just don't like it", picked variant A "no panel" of
-- art/zespol/hud/ramka): the forged medallion and the iron wedge are gone. On the open picture of the game float the
-- character's bust (Hud/Bust) in a thin brass ring, the name, the life bar with a brass end cap and the pointed
-- resource bar coming out from under the bust, and one row of discs: PvP, Auto (Hud/AutoGroup, in its zone) and the pet
-- (Hud/PetRing); the class emblem and the level share a capsule on the bust's lower edge. A dark contour round every
-- piece, not a panel, keeps it readable on a bright sky. Drawn at PC's size (Logic/HudZones.FRAME_PC.portrait) under
-- a UIScale; a phone and a tablet scale it to their place. All in code: no picture of its own.
-- Life first (P2): a 22-px bar with its number on a dark pill (the maximum dimmed) and no "HP" word, mana and energy
-- 14 px under it (the colour says which is which). P3: the absorb shield (the strongest "shield" effect on the
-- character, Logic/EffectStack, read on the client: no new remote) as a pale segment after the life; on low health
-- (Logic/LowHp, setting `lowHpWarn`) the ring, the bust and the bar's cap redden and a red glow breathes round the life bar, on top
-- of the bar's own pulse (WPISY smierc: the life bar pulses with the vignette). Mild on purpose: the vignette is red too.
-- P4: the Auto button stands in the portrait (Hud/AutoGroup). P5: PvP is a shield on a disc 36 px to click (critic
-- R01: >= 32) instead of a 14-px dot.

local Players = game:GetService("Players")
-- Merged with main 2026-12-16: 2026-12-15 pvp_ochrona (P2) the shield is blue while the novice shield holds and a click
-- asks to take it off for good (UI/NoviceShield, WindowManager.ShowModal); owner 2026-12-15 (pets variant A) the pet's
-- disc (Hud/PetRing).
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Bust = require(script.Parent.Bust)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local NoviceShield = require(script.Parent.Parent.Parent.NoviceShield)
local PetRing = require(script.Parent.PetRing)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local PortraitFrame = require(script.Parent.Parent.Parent.Components.PortraitFrame)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local PvpState = require(script.Parent.Parent.Parent.PvpState)
local PvpSwitch = require(script.Parent.Parent.Parent.PvpSwitch)
local DrinkPop = require(script.Parent.DrinkPop)
local RestMark = require(script.Parent.RestMark)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- The frame's own size: PC's portrait place (HUD R02 uklad; top left since owner 2026-12-16), so PC draws it 1:1.
local PORTRAIT = HudZones.FRAME_PC.portrait
-- Layout inside it (px). The bars start under the bust: `under` px of them are hidden, their 0..100 % runs over the rest.
local P = table.freeze({
	bust = { x = 44, y = 44, tile = 79 },
	class = { x = 15, y = 75, w = 58, h = 21, emblem = 24 }, -- the capsule: the class emblem and the level
	name = { x = 90, y = 0, w = 188, h = 18 },
	bar = { x = 64, under = 23 },
	hp = { y = 19, h = 22, w = 205 },
	cap = { w = 5, h = 26, boss = 9 }, -- the brass end of the life bar
	-- walka-E (merged): one class resource bar (a class has mana or energy, never both)
	resource = { y = 44, h = 14, w = 168 }, -- without its point (half its height)
	row = 79, -- the middle of the discs
	disc = 36,
	pvp = { x = 101, sign = 23 },
	pet = 143,
	auto = 197, -- the last of the row (owner 2026-12-27): the middle of HudZones.FRAME_PC.autoAt + autoW
	rest = 16, -- walka-E's mark after the name (Hud/RestMark)
	vip = { h = 16, pad = 10, gap = 6 },
})
local NUMBER_GROUND = 0.6 -- the soft dark ground under the life's digits (the fill's edge must show through it)
local WINDOW_OVER = 12 -- screen px of the life bar a window may touch before the portrait steps out of sight
local OUTLINE = 1.5 -- the dark outline of a text without a panel
-- A worn frame cosmetic (Components/PortraitFrame draws it 1.4 times its tile) is scaled to the bust's place.
local FRAMED = 2 * P.bust.x / (P.bust.tile * CosmeticRules.FRAME_ART)

-- the red of the low health
local INK = Theme.Resource.Track
local WARN_EDGE = Theme.Zone.Red
local GLOW_PEAK = 0.35 -- the red glow round the life bar at the top of a breath
local GLOW_BREATH = TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)

-- Stacking inside the frame (siblings): the glow, the bars, the bust, the capsule and the discs over it.
local function z(instance: Instance, index: number): Instance
	(instance :: GuiObject).ZIndex = index
	return instance
end

local function number(scope: Scope, path: { string }): Fusion.Computed<number>
	local value = State.Value(path)
	return scope:Computed(function(use): number
		local v = use(value)
		return if type(v) == "number" then v else 0
	end)
end

-- W28: low health on and off with the red vignette (Logic/LowHp, the same hysteresis and the same setting
-- `lowHpWarn`)
local function lowHpPulse(
	scope: Scope,
	hp: Fusion.Computed<number>,
	maxHp: Fusion.Computed<number>
): Fusion.Computed<boolean>
	local on = scope:Value(false)
	local function update()
		on:set((LowHp.state(Fusion.peek(hp), Fusion.peek(maxHp), Fusion.peek(on), Config.LowHp)))
	end
	update()
	scope:Observer(hp):onChange(update)
	scope:Observer(maxHp):onChange(update)
	local enabled = State.Value({ "account", "settings", "lowHpWarn" })
	return scope:Computed(function(use): boolean
		return use(on) and use(enabled) ~= false
	end)
end

-- The local character (its "Effects" attribute carries the absorb shield's points).
local function myCharacter(scope: Scope): Fusion.Value<Model?>
	local player = Players.LocalPlayer
	local model = scope:Value(player.Character :: Model?)
	table.insert(
		scope,
		player.CharacterAdded:Connect(function(m)
			model:set(m)
		end)
	)
	table.insert(
		scope,
		player.CharacterRemoving:Connect(function(m)
			if Fusion.peek(model) == m then
				model:set(nil)
			end
		end)
	)
	return model
end

-- P3: the points of the strongest absorb shield on the character now (0 without one). The attribute changes when a
-- shield is cast, takes a hit or breaks; a shield that runs out of time is dropped by a check each second while one is
-- shown.
local function shieldPoints(scope: Scope, model: Fusion.Value<Model?>): Fusion.Value<number>
	local points = scope:Value(0)
	local function read()
		local m = Fusion.peek(model)
		local best = 0
		if m then
			for _, shown in EffectStack.decode(m:GetAttribute("Effects"), Workspace:GetServerTimeNow()) do
				if shown.kind == "shield" and type(shown.value) == "number" and shown.left > 0 then
					best = math.max(best, shown.value)
				end
			end
		end
		if best ~= Fusion.peek(points) then
			points:set(best)
		end
	end
	local watch: RBXScriptConnection? = nil
	table.insert(scope, function()
		if watch then
			watch:Disconnect()
		end
	end)
	scope:Observer(model):onBind(function()
		if watch then
			watch:Disconnect()
			watch = nil
		end
		local m = Fusion.peek(model)
		if m then
			watch = m:GetAttributeChangedSignal("Effects"):Connect(read)
		end
		read()
	end)
	local since = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			if Fusion.peek(points) <= 0 then
				return
			end
			since += dt
			if since >= 1 then
				since = 0
				read()
			end
		end)
	)
	return points
end

-- The discs' and the capsule's face: dark iron lit from above, a thin brass rim in a dark contour.
local function face(scope: Scope): { Instance }
	return {
		scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
		scope:New("UIGradient")({
			Rotation = 90,
			Color = ColorSequence.new(Theme.Iron.Selected, Theme.Iron.Sunken),
		}),
	}
end

local function plate(
	scope: Scope,
	name: string,
	at: UDim2,
	size: UDim2,
	rim: any,
	index: number,
	visible: any?
): Instance
	return scope:New("Frame")({
		Name = name,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = at,
		Size = size,
		BackgroundColor3 = INK,
		Visible = visible,
		ZIndex = index,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("Frame")({
				Name = "Face",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, -5, 1, -5),
				BackgroundColor3 = Theme.Plain,
				[Children] = {
					face(scope) :: any,
					scope:New("UIStroke")({ Thickness = 1.2, Color = rim }),
				},
			}),
		},
	})
end

-- The brass collar that ends the life bar: a post with a pointed boss and a garnet in it (it glows on low health).
local function endCap(scope: Scope, warn: Fusion.Computed<boolean>): Instance
	local function metal(rotation: number): Instance
		return scope:New("UIGradient")({
			Rotation = rotation,
			Color = ColorSequence.new({
				ColorSequenceKeypoint.new(0, Theme.Brass.Light),
				ColorSequenceKeypoint.new(0.5, Theme.Brass.Frame),
				ColorSequenceKeypoint.new(1, Theme.Brass.Dark),
			}),
		})
	end
	local function diamond(name: string, x: number, side: number, index: number, color: any, inside: any): Instance
		return scope:New("Frame")({
			Name = name,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.new(0, x, 0.5, 0),
			Size = UDim2.fromOffset(side, side),
			Rotation = 45,
			BackgroundColor3 = color,
			ZIndex = index,
			[Children] = inside,
		})
	end
	local function contour(): Instance
		return scope:New("UIStroke")({ Thickness = 1.7, Color = INK })
	end
	return scope:New("Frame")({
		Name = "EndCap",
		AnchorPoint = Vector2.new(0, 0.5),
		Position = UDim2.fromOffset(P.bar.x + P.hp.w, P.hp.y + P.hp.h / 2),
		Size = UDim2.fromOffset(P.cap.w, P.cap.h),
		BackgroundTransparency = 1,
		ZIndex = 4,
		[Children] = {
			diamond("BossEdge", P.cap.w - 1, P.cap.boss, 1, INK, contour()),
			scope:New("Frame")({
				Name = "Post",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Plain,
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 1) }),
					metal(70),
					contour(),
				},
			}),
			diamond("Boss", P.cap.w - 1, P.cap.boss, 3, Theme.Plain, metal(45)),
			diamond(
				"Garnet",
				P.cap.w - 1,
				4,
				4,
				scope:Computed(function(use): Color3
					return if use(warn)
						then Theme.mix(WARN_EDGE, Theme.Plain, 0.25)
						else Theme.mix(Theme.Resource.Hp, Theme.Shade, 0.45)
				end),
				nil
			),
		},
	})
end

-- The resource bar's pointed end: a square turned 45 degrees under the bar's right edge, lit only by a full bar.
local function point(scope: Scope, full: Fusion.Computed<boolean>, color: Fusion.Computed<Color3>): { Instance }
	local side = P.resource.h / math.sqrt(2)
	local shade = ColorSequence.new({
		ColorSequenceKeypoint.new(0, Theme.Plain),
		ColorSequenceKeypoint.new(0.6, Theme.mix(Theme.Plain, Theme.Shade, 0.12)),
		ColorSequenceKeypoint.new(1, Theme.mix(Theme.Plain, Theme.Shade, 0.5)),
	})
	local lit = scope:Computed(function(use): Color3
		return if use(full) then use(color) else Theme.Iron.Surface
	end)
	local x, y = P.bar.x + P.resource.w, P.resource.y + P.resource.h / 2
	return {
		scope:New("Frame")({
			Name = "Point",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromOffset(x, y),
			Size = UDim2.fromOffset(side, side),
			Rotation = 45,
			BackgroundColor3 = lit,
			ZIndex = 2,
			[Children] = {
				-- turned back: its light falls from above like the bar's (Components/Bar `Under`)
				scope:New("UIGradient")({ Rotation = 45, Color = shade }),
				scope:New("UIStroke")({ Thickness = Theme.Stroke.Normal, Color = INK }),
			},
		}),
		-- over the bar's own contour, so the point grows out of the bar
		scope:New("Frame")({
			Name = "PointJoin",
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.fromOffset(x, y),
			Size = UDim2.fromOffset(Theme.Stroke.Normal, P.resource.h - 3),
			BackgroundColor3 = lit,
			ZIndex = 4,
			[Children] = scope:New("UIGradient")({ Rotation = 90, Color = shade }),
		}),
	}
end

-- P5 (critic R01: a target of at least 32 px): the PvP sign, the first disc of the row. Its colour is the zone's
-- (green safe, amber where a click switches, red always on; orange while switching, grey locked); owner 2026-12-27: crossed
-- swords = ready to fight (PvP on, a red rim), a plain shield = not (off, in the zone's colour). UI plan phase 2: a click in a yellow zone
-- switches (UI/PvpSwitch, the same request as the touch screens' toggle). Owner 2026-11-10 ("too much text"): its
-- tooltip is one line, the state or the countdown ("Switching PvP: 7 s"); the zone's rules and, in a yellow zone,
-- that the shield is the switch are its details. Package A review: a touch held for that tooltip
-- (Logic/PotionPress.TIP_HOLD) was reading it, so its release does not start a switch.
local function pvpSwitch(scope: Scope, showModal: ((spec: any) -> ())?): Instance
	local state = PvpState.indicator(scope)
	local zone = State.Value({ "zone" })
	local pvp = State.Value({ "pvp" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator >= 0.25 and Fusion.peek(state) == "switching" then
				accumulator = 0
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)
	local zoneType = scope:Computed(function(use): string
		local z = use(zone)
		return if type(z) == "table" and type(z.pvp) == "string" then z.pvp else "green"
	end)
	local color = scope:Computed(function(use): Color3
		local s = use(state)
		if s == "switching" then
			return Theme.Pvp.Switching
		elseif s == "novice" then
			return Theme.Pvp.Novice
		elseif s == "locked" then
			return Theme.Pvp.Locked
		end
		local z = use(zoneType)
		return if z == "red" then Theme.Zone.Red elseif z == "yellow" then Theme.Zone.Yellow else Theme.Zone.Green
	end)
	local on = scope:Computed(function(use): boolean
		local s = use(state)
		return s == "on" or s == "forced"
	end)
	local pressedAt: number? = nil
	local button = scope:New("TextButton")({
		Name = "PvpSwitch",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.pvp.x, P.row),
		Size = UDim2.fromOffset(P.disc, P.disc),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = 6,
		[OnEvent("InputBegan")] = function(input: InputObject)
			pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
		end,
		[OnEvent("Activated")] = function()
			local heldFor = if pressedAt then os.clock() - pressedAt else 0
			pressedAt = nil
			if heldFor >= PotionPress.TIP_HOLD then
				return
			end
			if Fusion.peek(state) == "novice" then
				NoviceShield.confirm(showModal)
			elseif Fusion.peek(zoneType) == "yellow" then
				PvpSwitch.request()
			end
		end,
		[Children] = {
			plate(
				scope,
				"Disc",
				UDim2.fromScale(0.5, 0.5),
				UDim2.fromScale(1, 1),
				scope:Computed(function(use): Color3
					return if use(on) then WARN_EDGE else Theme.Brass.Frame
				end),
				5
			),
			ArtIcon(scope, {
				Name = "Sign",
				Key = scope:Computed(function(use): string?
					return UiArt.hud(if use(on) then "pvp" else "slot_offhand")
				end),
				Glyph = scope:Computed(function(use): string
					return if use(on) then "×" else "⬢"
				end),
				GlyphColor = scope:Computed(function(use): Color3
					return if use(on) then Theme.Iron.Text else use(color)
				end),
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(P.pvp.sign, P.pvp.sign),
				ZIndex = 7,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
			}),
		} :: any,
	})
	Tooltip.attach(
		scope,
		button :: GuiObject,
		scope:Computed(function(use): string
			local p = use(pvp)
			if type(p) == "table" and type(p.switchAt) == "number" and p.pendingTarget ~= nil then
				local left = math.ceil(math.max(0, p.switchAt - use(now)))
				return Text.get(use, "pvp.dot.switchingIn", { seconds = left })
			end
			return Text.get(use, `pvp.dot.{use(state)}`, { level = Config.PvpProtection.noviceLevel })
		end),
		scope:Computed(function(use): string
			local z = use(zoneType)
			if use(state) == "novice" then
				return Text.get(use, "pvp.novice.info")
			elseif z == "yellow" then
				return `{Text.get(use, "pvp.rules.yellow")}\n{Text.get(use, "pvp.shield.toggle")}`
			end
			return Text.get(use, `pvp.rules.{z}`)
		end)
	)
	return button
end

-- P2: the life's number over the bar (over the ghost and the shield too): the value in 17 px, the maximum in 13 px, no
-- "HP" word; a dark outline instead of the pill it had on the panel.
local function lifeNumber(scope: Scope, hp: Fusion.Computed<number>, maxHp: Fusion.Computed<number>): Instance
	-- UI review 2, round 3: a soft dark ground under the digits alone (the fill's edge runs across them)
	local function ground(use: Fusion.Use): number
		return TextMeasure.width(use, Format.number(use(hp)), Theme.Fonts.BodyBold, Theme.TextSize.Small)
			+ TextMeasure.width(use, ` / {Format.number(use(maxHp))}`, Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
			+ 14
	end
	return scope:New("TextLabel")({
		Name = "Number",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0.5, P.bar.under / 2, 0.5, 0),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(0, ground(use), 1, -4)
		end),
		BackgroundColor3 = INK,
		BackgroundTransparency = NUMBER_GROUND,
		RichText = true,
		Text = scope:Computed(function(use): string
			return `{Format.number(use(hp))} <font size="{Theme.TextSize.Tiny}">/ {Format.number(use(maxHp))}</font>`
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Iron.Text,
		ZIndex = 6,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Thickness = OUTLINE, Color = INK }),
		},
	})
end

-- P3: the red glow round the life bar that breathes while low health is on (an engine tween, no per-frame work).
local function lifeGlow(scope: Scope, pulse: Fusion.Computed<boolean>): Instance
	local frame = scope:New("Frame")({
		Name = "LowGlow",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.bar.x + P.hp.w / 2, P.hp.y + P.hp.h / 2),
		Size = UDim2.fromOffset(P.hp.w + 8, P.hp.h + 8),
		BackgroundColor3 = WARN_EDGE,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ZIndex = 2,
		[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
	}) :: Frame
	local tween: Tween? = nil
	table.insert(scope, function()
		if tween then
			tween:Cancel()
		end
	end)
	scope:Observer(pulse):onBind(function()
		if tween then
			tween:Cancel()
			tween = nil
		end
		frame.BackgroundTransparency = 1
		if Fusion.peek(pulse) then
			frame.BackgroundTransparency = 0.8
			local breath = TweenService:Create(frame, GLOW_BREATH, { BackgroundTransparency = GLOW_PEAK })
			breath:Play()
			tween = breath
		end
	end)
	return frame
end

-- The name row: the name (Display, measured, cut with "..." past its room; the whole name in its tooltip) and the
-- VIP plaque after it while the player has VIP (player attribute Vip, as the nameplates).
local function nameRow(scope: Scope): Instance
	local name = State.Value({ "character", "name" })
	local player = Players.LocalPlayer
	local vip = scope:Value(player:GetAttribute("Vip") == true)
	table.insert(
		scope,
		player:GetAttributeChangedSignal("Vip"):Connect(function()
			vip:set(player:GetAttribute("Vip") == true)
		end)
	)
	local vipText = Text.T(scope, "hud.vip")
	local vipWidth = scope:Computed(function(use): number
		if not use(vip) then
			return 0
		end
		return TextMeasure.width(use, use(vipText), Theme.Fonts.BodyBold, Theme.TextSize.Tiny) + P.vip.pad
	end)
	local nameText = scope:Computed(function(use): string
		local n = use(name)
		return if type(n) == "string" then n else ""
	end)
	local room = scope:Computed(function(use): number
		return P.name.w - (if use(vip) then use(vipWidth) + P.vip.gap else 0) - (P.rest + P.vip.gap)
	end)
	-- a long name is written smaller before it is cut
	local nameSize = scope:Computed(function(use): number
		local width = TextMeasure.width(use, use(nameText), Theme.Fonts.Display, Theme.TextSize.Caption)
		return if width <= use(room) then Theme.TextSize.Caption else Theme.TextSize.Tiny
	end)
	local label = scope:New("TextLabel")({
		Name = "CharName",
		LayoutOrder = 1,
		Size = scope:Computed(function(use): UDim2
			local width = TextMeasure.width(use, use(nameText), Theme.Fonts.Display, use(nameSize))
			return UDim2.new(0, math.min(width, use(room)), 1, 0)
		end),
		BackgroundTransparency = 1,
		Text = nameText,
		FontFace = Theme.Fonts.Display,
		TextSize = nameSize,
		TextColor3 = Theme.Iron.Heading,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
		ZIndex = 5,
		[Children] = scope:New("UIStroke")({ Thickness = OUTLINE, Color = INK }),
	})
	Tooltip.attach(scope, label :: GuiObject, nameText)
	return scope:New("Frame")({
		Name = "NameRow",
		Position = UDim2.fromOffset(P.name.x, P.name.y),
		Size = UDim2.fromOffset(P.name.w, P.name.h),
		BackgroundTransparency = 1,
		ZIndex = 5,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, P.vip.gap),
			}),
			label,
			scope:New("TextLabel")({
				Name = "Vip",
				LayoutOrder = 2,
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(vipWidth), P.vip.h)
				end),
				Visible = vip,
				BackgroundColor3 = Theme.Plain,
				Text = vipText,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Accent.Text,
				ZIndex = 5,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new({
							ColorSequenceKeypoint.new(0, Theme.Brass.Light),
							ColorSequenceKeypoint.new(0.55, Theme.Brass.Bright),
							ColorSequenceKeypoint.new(1, Theme.Brass.Dark),
						}),
					}),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Shade,
					}),
				},
			}),
			RestMark(scope, { LayoutOrder = 3, Size = P.rest }), -- walka-E: ⚔ in a fight, ☾ while resting
		},
	})
end

-- The class emblem (S119) once loaded, its glyph otherwise.
local function classEmblem(scope: Scope, class: Fusion.Computed<Classes.ClassDef?>, props: { [string]: any }): Instance
	props.Key = scope:Computed(function(use): string?
		local c = use(class)
		return if c then UiArt.classEmblem(c.id) else nil
	end)
	props.Glyph = scope:Computed(function(use): string
		local c = use(class)
		return if c then c.icon else ""
	end)
	props.GlyphColor = scope:Computed(function(use): Color3
		local c = use(class)
		return if c then Theme.tint(c.color) else Theme.Brass.Bright
	end)
	return ArtIcon(scope, props :: any)
end

-- The capsule on the bust's lower edge: the class emblem and the character's level.
local function classLevel(
	scope: Scope,
	class: Fusion.Computed<Classes.ClassDef?>,
	level: Fusion.Computed<number>,
	bustShown: Fusion.Value<boolean>
): Instance
	local c = P.class
	local capsule = plate(
		scope,
		"ClassLevel",
		UDim2.fromOffset(c.x + c.w / 2, c.y + c.h / 2),
		UDim2.fromOffset(c.w, c.h),
		Theme.Brass.Frame,
		6
	)
	classEmblem(scope, class, {
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0, c.h / 2, 0.5, 0),
		Size = UDim2.fromOffset(c.emblem, c.emblem),
		ZIndex = 3,
		Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Tiny },
		-- until the bust loads the big emblem stands over the capsule: the level alone
		Visible = bustShown,
	}).Parent =
		capsule
	scope:New("TextLabel")({
		Name = "Level",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(if use(bustShown) then c.emblem - 2 else 0, 0)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, if use(bustShown) then -c.emblem - 2 else 0, 1, 0)
		end),
		BackgroundTransparency = 1,
		Text = scope:Computed(function(use): string
			return tostring(use(level))
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Iron.Heading,
		ZIndex = 3,
	}).Parent =
		capsule
	return capsule
end

export type Props = {
	ShowModal: ((spec: any) -> ())?, -- pvp_ochrona P2: the novice shield's question
	OpenPet: (() -> ())?, -- the pet ring's click (the pet window)
	AutoShown: Fusion.Value<boolean>?, -- Hud/AutoGroup's button shows
}

local function Portrait(scope: Scope, props: Props?): Instance
	local hp = number(scope, { "character", "hp" })
	local maxHp = number(scope, { "derived", "values", "maxHp" })
	local level = number(scope, { "character", "level" })
	local classId = State.Value({ "character", "class" })
	local class = scope:Computed(function(use): Classes.ClassDef?
		return Classes.get(use(classId) or "")
	end)
	local classColor = scope:Computed(function(use): Color3
		local c = use(class)
		return if c then Theme.tint(c.color) else Theme.Brass.Bright
	end)
	local bustShown = scope:Value(false)
	local petShown = PetRing.shown(scope)
	local low = lowHpPulse(scope, hp, maxHp)
	local frameId = State.Value({ "account", "cosmetics", "equipped", "frame" })
	-- the Auto button stands in the row only on PC, while it shows and the player did not move or hide it
	local autoEntry = HudSlots.entry(scope, "auto")
	local autoHere = scope:Computed(function(use): boolean
		local entry = use(autoEntry)
		if entry and (entry.x ~= nil or entry.hidden) then
			return false
		end
		local shown = props and props.AutoShown
		return shown ~= nil and use(shown) and not use(PhoneLayout.Compact) and use(HudSlots.Zones).topLeft == true
	end)
	-- walka-E: only the class's own resource (a class has mana or energy, never both)
	local energyClass = scope:Computed(function(use): boolean
		local c = use(class)
		return c ~= nil and c.resource == "energy"
	end)
	local mana = number(scope, { "character", "mana" })
	local maxMana = number(scope, { "derived", "values", "maxMana" })
	local energy = number(scope, { "character", "energy" })
	local maxEnergy = number(scope, { "derived", "values", "maxEnergy" })
	local resource = scope:Computed(function(use): number
		return if use(energyClass) then use(energy) else use(mana)
	end)
	local maxResource = scope:Computed(function(use): number
		return if use(energyClass) then use(maxEnergy) else use(maxMana)
	end)
	local resourceColor = scope:Computed(function(use): Color3
		return if use(energyClass) then Theme.Resource.Energy else Theme.Resource.Mana
	end)
	local resourceFull = scope:Computed(function(use): boolean
		return use(maxResource) > 0 and use(resource) >= use(maxResource)
	end)
	local shield = shieldPoints(scope, myCharacter(scope))
	local shieldTip = scope:Computed(function(use): string?
		local points = use(shield)
		return if points > 0 then Text.get(use, "hud.portrait.shield", { value = Format.number(points) }) else nil
	end)

	local hpBar = Bar(scope, {
		Name = "Hp",
		Position = UDim2.fromOffset(P.bar.x, P.hp.y),
		Size = UDim2.fromOffset(P.hp.w, P.hp.h),
		Under = P.bar.under,
		Value = hp,
		Max = maxHp,
		Color = Theme.Resource.Hp,
		ShowNumbers = false,
		Ghost = true, -- W28
		Pulse = low,
		Shield = shield,
	}) :: GuiObject
	z(hpBar, 3)
	lifeNumber(scope, hp, maxHp).Parent = hpBar
	Tooltip.attach(scope, hpBar, Text.T(scope, "hud.portrait.hp"), shieldTip)

	local root = scope:New("Frame")({
		Name = "Portrait",
		-- W29: scaled down in the corner on a phone in landscape (Logic/PhoneHud)
		Position = PhoneLayout.Position(scope, "portrait", HudSlots.at(scope, "portrait")),
		Size = UDim2.fromOffset(PORTRAIT.w, PORTRAIT.h),
		BackgroundTransparency = 1,
		[Children] = {
			-- a phone's place and a tablet's zone are not the frame's size: it scales to fit them (PC draws it 1:1)
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					if use(PhoneLayout.Compact) then
						local place = use(PhoneLayout.Places).portrait
						return if place then math.min(place.w / PORTRAIT.w, place.h / PORTRAIT.h) else 1
					end
					local zones = use(HudSlots.Zones)
					local rect = zones.portrait
					local fit = math.min((rect.right - rect.left) / PORTRAIT.w, (rect.bottom - rect.top) / PORTRAIT.h)
					-- owner 2026-12-16 ("very small"): PC's corner grows to its zone (HudZones.frameScale)
					return if zones.topLeft == true then fit else math.min(1, fit)
				end),
			}),
			lifeGlow(scope, low),
			nameRow(scope),
			hpBar,
			endCap(scope, low),
			point(scope, resourceFull, resourceColor) :: any,
			-- walka-E (merged): the class's own resource bar (mana or energy)
			z(
				Bar(scope, {
					Name = "Resource",
					Position = UDim2.fromOffset(P.bar.x, P.resource.y),
					Size = UDim2.fromOffset(P.resource.w, P.resource.h),
					Value = resource,
					Max = maxResource,
					Color = resourceColor,
					ShowNumbers = true,
					Pill = true,
					Under = P.bar.under,
				}),
				3
			),
			-- walka-E: a potion's flash and "+N" over the bars
			z(
				DrinkPop(scope, {
					Position = UDim2.fromOffset(P.bar.x + P.bar.under, P.hp.y),
					Size = UDim2.fromOffset(P.hp.w - P.bar.under, P.resource.y + P.resource.h - P.hp.y),
					HpRect = { y = 0, h = P.hp.h },
					ResRect = { y = P.resource.y - P.hp.y, h = P.resource.h },
				}),
				4
			),
			-- P1 / S123: the character's bust in its thin ring; a frame cosmetic replaces the ring
			-- (Components/PortraitFrame) and is scaled to the same place
			scope:New("Frame")({
				Name = "BustPlace",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromOffset(P.bust.x, P.bust.y),
				Size = UDim2.fromOffset(P.bust.tile, P.bust.tile),
				BackgroundTransparency = 1,
				ZIndex = 5,
				[Children] = {
					scope:New("UIScale")({
						Scale = scope:Computed(function(use): number
							return if CosmeticRules.frameOf(use(frameId)) then FRAMED else 1
						end),
					}),
					PortraitFrame(scope, {
						Name = "Emblem",
						Size = P.bust.tile,
						FrameId = frameId,
						Slim = true,
						Warn = low,
						ClassColor = classColor,
						Content = {
							-- the emblem stands in until the bust is there
							classEmblem(scope, class, {
								Visible = scope:Computed(function(use): boolean
									return not use(bustShown)
								end),
								ImageScale = 0.86,
								Size = UDim2.fromScale(1, 1),
								Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
							}),
							Bust(scope, { Shown = bustShown, ClassColor = classColor }),
							-- low health: a red veil, deeper at the bottom
							scope:New("Frame")({
								Name = "Warn",
								Size = UDim2.fromScale(1, 1),
								BackgroundColor3 = WARN_EDGE,
								Visible = low,
								ZIndex = 2,
								[Children] = {
									scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
									scope:New("UIGradient")({
										Rotation = 90,
										Transparency = NumberSequence.new(0.85, 0.45),
									}),
								},
							}),
						},
					}),
				},
			}),
			classLevel(scope, class, level, bustShown),
			-- the dark contour under the Auto button (Hud/AutoGroup draws the button itself, over the portrait)
			scope:New("Frame")({
				Name = "AutoEdge",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(P.auto - (if use(petShown) then 0 else HudZones.FRAME_PC.autoNoPet), P.row)
				end),
				Size = UDim2.fromOffset(HudZones.FRAME_PC.autoW + 7, HudZones.FRAME_PC.auto + 7),
				BackgroundColor3 = INK,
				Visible = autoHere,
				ZIndex = 4,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			}),
			pvpSwitch(scope, props and props.ShowModal),
			-- owner 2026-12-15 (pets variant A), 2026-12-27: the pet's face, level and PD at the end of the row
			PetRing.new(scope, {
				Position = UDim2.fromOffset(P.pet, P.row),
				Visible = petShown,
				Open = function()
					local open = props and props.OpenPet
					if open then
						open()
					end
				end,
			}),
		} :: any,
	}) :: GuiObject
	-- HUD R02 dostosowanie: the player may move and scale it (never hide it: Logic/HudLayout SPECS)
	-- round 4: a window that has no room beside the bars hides the whole portrait (their cut ends looked out of it)
	local over = HudCover.covered(scope, hpBar, WINDOW_OVER)
	scope:Observer(over):onBind(function()
		root.Visible = not Fusion.peek(over)
	end)
	HudSlots.bind(scope, "portrait", root)
	return root
end

return Portrait
