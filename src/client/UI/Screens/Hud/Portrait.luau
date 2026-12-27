--!strict
-- The HUD's portrait (HUD R02 postac, audit hud.postac P1-P5; cut out of Hud/init by package uklad): a forged medallion
-- with the character's bust (owner 2026-12-25, Hud/Bust; the class emblem is a badge) and the level plate, the PvP shield on its top left, and behind it an iron wedge with the name
-- (a VIP plaque after it) and the bars. Drawn at PC's portrait size (Logic/HudZones.FRAME_PC.portrait, 300 x
-- 94 on PC, about 85% of the mock-up) instead of a 340 x 110 tile under a UIScale; a phone and a tablet scale it to
-- their place.
-- Life first (P2): a 22-px bar with its number on a dark pill (the maximum dimmed) and no "HP" word, mana and energy
-- 14 px under it (the colour says which is which). P3: the absorb shield (the strongest "shield" effect on the
-- character, Logic/EffectStack, read on the client: no new remote) as a pale segment after the life; on low health
-- (Logic/LowHp, setting `lowHpWarn`) the wedge and the ring redden and a red glow breathes round the life bar, on top
-- of the bar's own pulse (WPISY smierc: the life bar pulses with the vignette). Mild on purpose: the vignette is red too.
-- P4: the Auto button stands in the medallion's lower right (Hud/AutoGroup). P5: PvP is a shield 32 px to click (critic
-- R01: >= 32) instead of a 14-px dot.

local Players = game:GetService("Players")
-- Merged with main 2026-12-16: 2026-12-15 pvp_ochrona (P2) the shield is blue while the novice shield holds and a click
-- asks to take it off for good (UI/NoviceShield, WindowManager.ShowModal); owner 2026-12-15 (pets variant A) the pet's
-- medallion (Hud/PetRing), since 2026-12-27 in the wedge's arrow, in the place of its rivet.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Bust = require(script.Parent.Bust)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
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
-- Layout inside it (px). The medallion: a 49-px tile in the ring (ring = tile x 128 / 70, so 90). The Auto button
-- (HudZones.FRAME_PC.autoAt, 36) covers the ring's lower right; the bars start right of it (`content.x`) and end
-- before the wedge's arrow (`wedge.cut`: the px of the atlas wedge kept for the body, before its brass mark).
local P = table.freeze({
	medallion = { x = 47, y = 47, tile = 49 },
	badge = { x = 78, y = 15, side = 28, face = 24 }, -- the class emblem on the ring's upper right (PvP, Auto, level: the others)
	level = { x = 40, y = 85, h = 18, min = 44, pad = 18 },
	pvp = { x = 0, y = 0, side = 32, w = 24, h = 28 },
	wedge = { x = 52, h = 82, cut = 200, edge = 2, rivet = 13 },
	content = { x = 106, w = 140 },
	name = { y = 10, h = 18 },
	hp = { y = 30, h = 22 },
	-- walka-E (merged): one class resource bar (a class has mana or energy, never both) in the mana bar's place
	resource = { y = 55, h = 14 },
	pet = { x = 267, y = 47 }, -- the pet's medallion in the arrow, right of the bars
	rest = 16, -- walka-E's ⚔ / ☾ mark after the name (Hud/RestMark)
	vip = { h = 16, pad = 10, gap = 6 },
})

-- the wedge on low health (an image multiply on the atlas piece) and the red of its edge and of the life's glow
local WARN_TINT = Theme.mix(Theme.Plain, Theme.Zone.Red, 0.45)
local WARN_EDGE = Theme.Zone.Red
local GLOW_PEAK = 0.35 -- the red glow round the life bar at the top of a breath
local GLOW_BREATH = TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)

-- Stacking inside the frame (siblings): the wedge, the glow, the bars, the medallion, the plates over it.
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

-- The forged iron wedge behind the bars: its body is the atlas wedge's body (9-slice, cut before the piece's brass
-- arrow mark and its tip, which a 9-slice would stretch tall at this height), its arrow a square turned 45 degrees in
-- the same iron; all in code until the sheet has an id. The piece's body is 40 of its 64 px (12 transparent rows above
-- and below), so the image stands taller than the body.
local function wedge(scope: Scope, warn: Fusion.Computed<boolean>, pet: Fusion.Computed<boolean>): Instance
	local w = PORTRAIT.w - P.wedge.x
	local tipSide = math.floor(P.wedge.h / math.sqrt(2) + 0.5)
	local bodyW = w - P.wedge.h / 2 -- the body ends under the arrow's middle
	local function iron(rotation: number): Instance
		return scope:New("UIGradient")({
			Rotation = rotation,
			Color = scope:Computed(function(use): ColorSequence
				local hot = use(warn)
				local top = if hot then Theme.mix(Theme.Zone.Red, Theme.Shade, 0.45) else Theme.Iron.Selected
				local bottom = if hot then Theme.mix(Theme.Zone.Red, Theme.Shade, 0.88) else Theme.Iron.Sunken
				return ColorSequence.new({
					ColorSequenceKeypoint.new(0, top:Lerp(Theme.Plain, 0.4)),
					ColorSequenceKeypoint.new(0.06, top),
					ColorSequenceKeypoint.new(1, bottom),
				})
			end),
		})
	end
	local edge = scope:Computed(function(use): Color3
		return if use(warn) then WARN_EDGE else Theme.Brass.Line
	end)
	local tip = scope:New("Frame")({
		Name = "Tip",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.new(0, bodyW, 0.5, 0),
		Size = UDim2.fromOffset(tipSide, tipSide),
		Rotation = 45,
		BackgroundColor3 = Theme.Plain,
		ZIndex = 0,
		[Children] = {
			iron(45),
			scope:New("UIStroke")({ Thickness = P.wedge.edge, Color = edge }),
		},
	})
	local body: Instance
	local id, region = UiArt.regionArt(UiArt.hudFrame("wedge"))
	if id and region and region.slice then
		local cut = math.min(region.w, P.wedge.cut)
		body = scope:New("ImageLabel")({
			Name = "Body",
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.fromScale(0, 0.5),
			Size = UDim2.new(0, bodyW, 1, 24),
			BackgroundTransparency = 1,
			Image = id,
			ImageRectOffset = Vector2.new(region.x, region.y),
			ImageRectSize = Vector2.new(cut, region.h),
			ScaleType = Enum.ScaleType.Slice,
			SliceCenter = Rect.new(
				region.slice[1],
				region.slice[2],
				math.min(region.slice[3], cut - 1),
				region.slice[4]
			),
			ImageColor3 = scope:Computed(function(use): Color3
				return if use(warn) then WARN_TINT else Theme.Plain
			end),
			ZIndex = 1,
		})
	else
		body = scope:New("Frame")({
			Name = "Body",
			Size = UDim2.new(0, bodyW, 1, 0),
			BackgroundColor3 = Theme.Plain,
			ZIndex = 1,
			[Children] = {
				iron(90),
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
				scope:New("UIStroke")({ Thickness = P.wedge.edge, Color = edge }),
			},
		})
	end
	return scope:New("Frame")({
		Name = "Wedge",
		Position = UDim2.fromOffset(P.wedge.x, (PORTRAIT.h - P.wedge.h) / 2),
		Size = UDim2.fromOffset(w, P.wedge.h),
		BackgroundTransparency = 1,
		[Children] = {
			tip,
			body,
			-- the brass rivet at the arrow's point (kit .pf-tip)
			scope:New("Frame")({
				Name = "TipRivet",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(1, -P.wedge.rivet, 0.5, 0),
				Size = UDim2.fromOffset(7, 7),
				Visible = scope:Computed(function(use): boolean
					return not use(pet) -- the pet's medallion sits there
				end),
				BackgroundColor3 = Theme.Brass.Bright,
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIGradient")({
						Rotation = 45,
						Color = ColorSequence.new(Theme.Brass.Light, Theme.Brass.Dark),
					}),
					scope:New("UIStroke")({ Thickness = 1, Color = Theme.Shade }),
				},
			}),
		},
	})
end

-- P5 (critic R01: a target of at least 32 px): the PvP shield on the medallion's top left. Its colour is the zone's
-- (green safe, amber where a click switches, red always on; orange while switching, grey locked); the crossed swords
-- light up while PvP is on and stay dim and struck through while off. UI plan phase 2: a click in a yellow zone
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
	local dim = scope:Computed(function(use): number
		return if use(on) then 0 else 0.45
	end)
	local iconKey = UiArt.hudIcon("pvp")
	local iconShown = ArtIcon.Shown(scope, iconKey)
	-- the swords drawn in code until the icon loads: two crossed blades
	local function blade(rotation: number): Instance
		return scope:New("Frame")({
			Name = "Blade",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.45),
			Size = UDim2.fromOffset(3, 16),
			Rotation = rotation,
			BackgroundColor3 = Theme.Iron.Text,
			BackgroundTransparency = dim,
			Visible = scope:Computed(function(use): boolean
				return not use(iconShown)
			end),
			ZIndex = 7,
			[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 1) }),
		})
	end
	local pressedAt: number? = nil
	local button = scope:New("TextButton")({
		Name = "PvpSwitch",
		Position = UDim2.fromOffset(P.pvp.x, P.pvp.y),
		Size = UDim2.fromOffset(P.pvp.side, P.pvp.side),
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
		[Children] = scope:New("Frame")({
			Name = "Shield",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromOffset(P.pvp.w, P.pvp.h),
			BackgroundColor3 = color,
			ZIndex = 6,
			[Children] = {
				-- a shield: a flat top over a rounded bottom
				scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				scope:New("UIGradient")({
					Rotation = 90,
					Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.55)),
				}),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = 1.5,
					Color = Theme.Shade,
				}),
				scope:New("Frame")({
					Name = "Top",
					Size = UDim2.fromScale(1, 0.5),
					BackgroundColor3 = color,
					BorderSizePixel = 0,
					ZIndex = 6,
					[Children] = scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(
							Theme.mix(Theme.Plain, Theme.Brass.Light, 0.2),
							Theme.mix(Theme.Plain, Theme.Shade, 0.27)
						),
					}),
				}),
				ArtIcon.Image(scope, {
					Name = "Swords",
					Key = iconKey,
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.45),
					Size = UDim2.fromOffset(18, 18),
					Transparency = dim,
					ZIndex = 7,
				}),
				blade(45),
				blade(-45),
				-- off: struck through
				scope:New("Frame")({
					Name = "Off",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.45),
					Size = UDim2.fromOffset(20, 2),
					Rotation = -35,
					BackgroundColor3 = Theme.Iron.Text,
					BorderSizePixel = 0,
					Visible = scope:Computed(function(use): boolean
						return not use(on)
					end),
					ZIndex = 8,
					[Children] = scope:New("UIStroke")({ Thickness = 1, Color = Theme.Shade }),
				}),
			},
		}),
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

-- The level plate on the medallion's lower edge: a forged plate with two rivets, measured to its text.
local function levelPlate(scope: Scope, level: Fusion.Computed<number>): Instance
	local text = Text.T(scope, "hud.level", { level = level })
	local function rivet(x: number, ax: number): Instance
		return scope:New("Frame")({
			Name = "Rivet",
			AnchorPoint = Vector2.new(ax, 0.5),
			Position = UDim2.new(x, if ax == 0 then 5 else -5, 0.5, 0),
			Size = UDim2.fromOffset(4, 4),
			BackgroundColor3 = Theme.Brass.Light,
			ZIndex = 9,
			[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
		})
	end
	-- the text stands on the plate as its own label: a gradient tints its instance's text too (it was dark on dark)
	return scope:New("Frame")({
		Name = "Level",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.level.x, P.level.y),
		Size = scope:Computed(function(use): UDim2
			local width = TextMeasure.width(use, use(text), Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
			return UDim2.fromOffset(math.max(P.level.min, width + P.level.pad), P.level.h)
		end),
		BackgroundColor3 = Theme.Plain,
		ZIndex = 8,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			scope:New("UIGradient")({
				Rotation = 90,
				Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, Theme.Iron.Selected:Lerp(Theme.Plain, 0.3)),
					ColorSequenceKeypoint.new(0.12, Theme.Iron.Raised),
					ColorSequenceKeypoint.new(1, Theme.Iron.Sunken),
				}),
			}),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
			rivet(0, 0),
			rivet(1, 1),
			scope:New("TextLabel")({
				Name = "Text",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Heading,
				TextStrokeColor3 = Theme.Shade,
				TextStrokeTransparency = 0.4,
				ZIndex = 9,
			}),
		},
	})
end

-- P2: the life's number on a dark pill over the bar (over the ghost and the shield too): the value in 15 px, the
-- maximum dimmed in 13 px, no "HP" word.
local function lifeNumber(scope: Scope, hp: Fusion.Computed<number>, maxHp: Fusion.Computed<number>): Instance
	local current = scope:Computed(function(use): string
		return Format.number(use(hp))
	end)
	local maximum = scope:Computed(function(use): string
		return `/ {Format.number(use(maxHp))}`
	end)
	return scope:New("TextLabel")({
		Name = "Number",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			local a = TextMeasure.width(use, use(current), Theme.Fonts.BodyBold, Theme.TextSize.Caption)
			local b = TextMeasure.width(use, use(maximum), Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
			return UDim2.new(0, math.min(P.content.w - 4, a + b + 4 + 2 * Theme.Padding.Small), 1, -4)
		end),
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = 0.4,
		RichText = true,
		Text = scope:Computed(function(use): string
			return `{use(current)} <font size="{Theme.TextSize.Tiny}" transparency="0.25">{use(maximum)}</font>`
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Iron.Text,
		TextStrokeColor3 = Theme.Shade,
		TextStrokeTransparency = 0.4,
		ZIndex = 6,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Shade,
				Transparency = 0.2,
			}),
		},
	})
end

-- P3: the red glow round the life bar that breathes while low health is on (an engine tween, no per-frame work).
local function lifeGlow(scope: Scope, pulse: Fusion.Computed<boolean>): Instance
	local frame = scope:New("Frame")({
		Name = "LowGlow",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.content.x + P.content.w / 2, P.hp.y + P.hp.h / 2),
		Size = UDim2.fromOffset(P.content.w + 6, P.hp.h + 6),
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
	local label = scope:New("TextLabel")({
		Name = "CharName",
		LayoutOrder = 1,
		Size = scope:Computed(function(use): UDim2
			local room = P.content.w - (if use(vip) then use(vipWidth) + P.vip.gap else 0) - (P.rest + P.vip.gap)
			local width = TextMeasure.width(use, use(nameText), Theme.Fonts.Display, Theme.TextSize.Caption)
			return UDim2.new(0, math.min(width, room), 1, 0)
		end),
		BackgroundTransparency = 1,
		Text = nameText,
		FontFace = Theme.Fonts.Display,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Iron.Heading,
		TextStrokeColor3 = Theme.Shade,
		TextStrokeTransparency = 0.35,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
		ZIndex = 5,
	})
	Tooltip.attach(scope, label :: GuiObject, nameText)
	return scope:New("Frame")({
		Name = "NameRow",
		Position = UDim2.fromOffset(P.content.x, P.name.y),
		Size = UDim2.fromOffset(P.content.w, P.name.h),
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

-- The class's small brass badge on the ring (owner 2026-12-27: finer, a sibling of the pet's medallion) while the medallion shows the character itself.
local function classBadge(
	scope: Scope,
	class: Fusion.Computed<Classes.ClassDef?>,
	color: Fusion.Computed<Color3>,
	visible: Fusion.Value<boolean>
): Instance
	return scope:New("Frame")({
		Name = "ClassBadge",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.badge.x, P.badge.y),
		Size = UDim2.fromOffset(P.badge.side, P.badge.side),
		BackgroundColor3 = Theme.Plain,
		Visible = visible,
		ZIndex = 5,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({ Thickness = Theme.Stroke.Thin, Color = Theme.Shade }),
			scope:New("UIGradient")({
				Rotation = 45,
				Color = ColorSequence.new({
					ColorSequenceKeypoint.new(0, Theme.Brass.Light),
					ColorSequenceKeypoint.new(0.5, Theme.Brass.Frame),
					ColorSequenceKeypoint.new(1, Theme.Brass.Dark),
				}),
			}),
			scope:New("Frame")({
				Name = "Face",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(P.badge.face, P.badge.face),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return Theme.mix(use(color), Theme.Iron.Sunken, 0.8)
				end),
				ZIndex = 2,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			}),
			classEmblem(scope, class, {
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(P.badge.face, P.badge.face),
				ZIndex = 3,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Tiny },
			}),
		},
	})
end

export type Props = {
	ShowModal: ((spec: any) -> ())?, -- pvp_ochrona P2: the novice shield's question
	OpenPet: (() -> ())?, -- the pet ring's click (the pet window)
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
	-- walka-E: only the class's own resource (a class has mana or energy, never both)
	local energyClass = scope:Computed(function(use): boolean
		local c = use(class)
		return c ~= nil and c.resource == "energy"
	end)
	local mana = number(scope, { "character", "mana" })
	local maxMana = number(scope, { "derived", "values", "maxMana" })
	local energy = number(scope, { "character", "energy" })
	local maxEnergy = number(scope, { "derived", "values", "maxEnergy" })
	local shield = shieldPoints(scope, myCharacter(scope))
	local shieldTip = scope:Computed(function(use): string?
		local points = use(shield)
		return if points > 0 then Text.get(use, "hud.portrait.shield", { value = Format.number(points) }) else nil
	end)

	local hpBar = Bar(scope, {
		Name = "Hp",
		Position = UDim2.fromOffset(P.content.x, P.hp.y),
		Size = UDim2.fromOffset(P.content.w, P.hp.h),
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
			wedge(scope, low, petShown),
			lifeGlow(scope, low),
			nameRow(scope),
			hpBar,
			-- walka-E (merged): the class's own resource bar (mana or energy)
			z(
				Bar(scope, {
					Name = "Resource",
					Position = UDim2.fromOffset(P.content.x, P.resource.y),
					Size = UDim2.fromOffset(P.content.w, P.resource.h),
					Value = scope:Computed(function(use): number
						return if use(energyClass) then use(energy) else use(mana)
					end),
					Max = scope:Computed(function(use): number
						return if use(energyClass) then use(maxEnergy) else use(maxMana)
					end),
					Color = scope:Computed(function(use): Color3
						return if use(energyClass) then Theme.Resource.Energy else Theme.Resource.Mana
					end),
					ShowNumbers = true,
					Pill = true,
				}),
				3
			),
			-- walka-E: a potion's flash and "+N" over the bars
			z(
				DrinkPop(scope, {
					Position = UDim2.fromOffset(P.content.x, P.hp.y),
					Size = UDim2.fromOffset(P.content.w, P.resource.y + P.resource.h - P.hp.y),
					HpRect = { y = 0, h = P.hp.h },
					ResRect = { y = P.resource.y - P.hp.y, h = P.resource.h },
				}),
				4
			),
			-- P1 / S123: the medallion: the character's bust in the iron ring; a frame cosmetic replaces the ring
			-- (Components/PortraitFrame)
			z(
				PortraitFrame(scope, {
					Name = "Emblem",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromOffset(P.medallion.x, P.medallion.y),
					Size = P.medallion.tile,
					FrameId = State.Value({ "account", "cosmetics", "equipped", "frame" }),
					Ring = true,
					Warn = low,
					ClassColor = classColor,
					-- the emblem stands in until the bust is there
					Content = {
						classEmblem(scope, class, {
							Visible = scope:Computed(function(use): boolean
								return not use(bustShown)
							end),
							ImageScale = 0.86,
							Size = UDim2.fromScale(1, 1),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
						}),
						Bust(scope, { Shown = bustShown, ClassColor = classColor }),
					},
				}),
				4
			),
			levelPlate(scope, level),
			classBadge(scope, class, classColor, bustShown),
			pvpSwitch(scope, props and props.ShowModal),
			-- owner 2026-12-15 (pets variant A), 2026-12-27: the pet's face, level and PD in the wedge's arrow
			PetRing.new(scope, {
				Position = UDim2.fromOffset(P.pet.x, P.pet.y),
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
	HudSlots.bind(scope, "portrait", root)
	return root
end

return Portrait
