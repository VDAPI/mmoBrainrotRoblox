--!strict
-- The HUD's portrait (cut out of Hud/init, HUD R02 uklad, no change of look): the class emblem with the level, the
-- PvP dot that is the switch on PC, the name and the HP / mana / energy bars.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Bar = require(script.Parent.Parent.Parent.Components.Bar)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local LowHp = require(ReplicatedStorage.Shared.Logic.LowHp)
local PortraitFrame = require(script.Parent.Parent.Parent.Components.PortraitFrame)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local PotionPress = require(ReplicatedStorage.Shared.Logic.PotionPress)
local PvpDot = require(script.Parent.Parent.Parent.Components.PvpDot)
local PvpState = require(script.Parent.Parent.Parent.PvpState)
local PvpSwitch = require(script.Parent.Parent.Parent.PvpSwitch)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- UI plan phase 4: the portrait is 340 x 110 (Logic/HudStack.PORTRAIT; it was 400 x 136): the emblem (68) with the
-- level on its lower edge, the PvP dot and the name in the top row, the three bars (20 tall, 4 apart) under the name.
local PORTRAIT = HudStack.PORTRAIT
local P = table.freeze({
	pad = 10,
	emblem = 68,
	level = { x = 44, y = 88, w = 56, h = 22 },
	dot = { x = 96, y = 18 },
	name = { x = 114, y = 4, h = 28 },
	bars = { x = 88, y = 36, h = 20, gap = 4 },
})

local function number(scope: Scope, path: { string }): Fusion.Computed<number>
	local value = State.Value(path)
	return scope:Computed(function(use): number
		local v = use(value)
		return if type(v) == "number" then v else 0
	end)
end

-- W28: the HP bar breathes on low health, on and off with the red vignette (Logic/LowHp, the same hysteresis and
-- the same setting `lowHpWarn`)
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

-- UI plan phase 2 (plan §3 #2): the PvP dot on the portrait is the switch (a click in a yellow zone; UI/PvpSwitch, the
-- same request as the touch screens' toggle). Owner 2026-11-10 ("too much text"; UI plan package A): its tooltip is one
-- line, the state or the countdown ("Switching PvP: 7 s"); the zone's rules and, in a yellow zone, that the dot is the
-- switch are its details (the details key or a longer press). Package A review: a touch held for that tooltip
-- (Logic/PotionPress.TIP_HOLD) was reading it, so its release does not start a switch.
local function pvpSwitch(scope: Scope): Instance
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
	local pressedAt: number? = nil
	local button = scope:New("TextButton")({
		Name = "PvpSwitch",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(P.dot.x, P.dot.y),
		Size = UDim2.fromOffset(28, 28),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = 2,
		[OnEvent("InputBegan")] = function(input: InputObject)
			pressedAt = if input.UserInputType == Enum.UserInputType.Touch then os.clock() else nil
		end,
		[OnEvent("Activated")] = function()
			local heldFor = if pressedAt then os.clock() - pressedAt else 0
			pressedAt = nil
			if Fusion.peek(zoneType) == "yellow" and heldFor < PotionPress.TIP_HOLD then
				PvpSwitch.request()
			end
		end,
		[Children] = PvpDot(scope, {
			State = state,
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
			Size = 14,
			Tooltip = false,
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
			return Text.get(use, `pvp.dot.{use(state)}`)
		end),
		scope:Computed(function(use): string
			local z = use(zoneType)
			if z == "yellow" then
				return `{Text.get(use, "pvp.rules.yellow")}\n{Text.get(use, "pvp.dot.toggle")}`
			end
			return Text.get(use, `pvp.rules.{z}`)
		end)
	)
	return button
end

local function Portrait(scope: Scope, _props: {}?): Instance
	local name = State.Value({ "character", "name" })
	local hp = number(scope, { "character", "hp" })
	local maxHp = number(scope, { "derived", "values", "maxHp" })
	local level = number(scope, { "character", "level" })
	local classId = State.Value({ "character", "class" })
	local class = scope:Computed(function(use): Classes.ClassDef?
		return Classes.get(use(classId) or "")
	end)

	return scope:New("Frame")({
		Name = "Portrait",
		-- W29: scaled down in the corner on a phone in landscape (Logic/PhoneHud)
		Position = PhoneLayout.Position(scope, "portrait", HudSlots.at(scope, "portrait")),
		Size = UDim2.fromOffset(PORTRAIT.w, PORTRAIT.h),
		-- S136: an iron HUD tile with a 1 px brass edge
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		[Children] = {
			-- a phone's scale (Logic/PhoneHud); HUD R02: on PC the console's portrait place is smaller than the frame's
			-- drawing (HudZones.CONSOLE.portrait, ~85% of it), so it fits that place until package postac redraws it
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					if use(PhoneLayout.Compact) then
						local place = use(PhoneLayout.Places).portrait
						return if place and place.scale then place.scale else 1
					end
					local rect = use(HudSlots.Zones).portrait
					return math.min(1, (rect.right - rect.left) / PORTRAIT.w, (rect.bottom - rect.top) / PORTRAIT.h)
				end),
			}),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
			-- S123: the portrait frame cosmetic (UI/Components/PortraitFrame; the class stroke without one)
			PortraitFrame(scope, {
				Name = "Emblem",
				Position = UDim2.fromOffset(P.pad, P.pad),
				Size = P.emblem,
				FrameId = State.Value({ "account", "cosmetics", "equipped", "frame" }),
				ClassColor = scope:Computed(function(use): Color3
					local c = use(class)
					return if c then Theme.tint(c.color) else Theme.Brass.Bright
				end),
				-- S119: the class emblem (medallion) once loaded, the glyph otherwise.
				Content = ArtIcon(scope, {
					Key = scope:Computed(function(use): string?
						local c = use(class)
						return if c then UiArt.classEmblem(c.id) else nil
					end),
					Glyph = scope:Computed(function(use): string
						local c = use(class)
						return if c then c.icon else ""
					end),
					GlyphColor = scope:Computed(function(use): Color3
						local c = use(class)
						return if c then Theme.tint(c.color) else Theme.Brass.Bright
					end),
					ImageScale = 0.8,
					Size = UDim2.fromScale(1, 1),
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Hero },
				}),
			}),
			scope:New("TextLabel")({
				Name = "Level",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromOffset(P.level.x, P.level.y),
				Size = UDim2.fromOffset(P.level.w, P.level.h),
				BackgroundColor3 = Theme.Iron.Raised,
				Text = Text.T(scope, "hud.level", { level = level }),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				ZIndex = 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Line,
					}),
				},
			}),
			pvpSwitch(scope),
			-- Name row (S29): the name, then the active blessing's ★ with its countdown.
			scope:New("Frame")({
				Name = "NameRow",
				Position = UDim2.fromOffset(P.name.x, P.name.y),
				Size = UDim2.new(1, -P.name.x - P.pad, 0, P.name.h),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					scope:New("TextLabel")({
						Name = "CharName",
						LayoutOrder = 1,
						-- measured (UI/TextMeasure): AutomaticSize rounded it short under the UI scale ("…")
						Size = scope:Computed(function(use): UDim2
							local width =
								TextMeasure.width(use, use(name) or "", Theme.Fonts.Display, Theme.TextSize.Large)
							return UDim2.new(0, width, 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return use(name) or ""
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Large,
						TextColor3 = Theme.Iron.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[Children] = scope:New("UISizeConstraint")({ MaxSize = Vector2.new(170, 28) }),
					}),
					-- UI plan package A: a phone too shows the blessing first in the effects row (no slot by the name)
				},
			}),
			scope:New("Frame")({
				Name = "Bars",
				Position = UDim2.fromOffset(P.bars.x, P.bars.y),
				Size = UDim2.new(1, -P.bars.x - P.pad, 0, 3 * P.bars.h + 2 * P.bars.gap),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, P.bars.gap),
					}),
					Bar(scope, {
						Name = "Hp",
						Size = UDim2.new(1, 0, 0, P.bars.h),
						LayoutOrder = 1,
						Value = hp,
						Max = maxHp,
						Color = Theme.Resource.Hp,
						Label = Text.T(scope, "hud.hp"),
						ShowNumbers = true,
						Ghost = true, -- W28
						Pulse = lowHpPulse(scope, hp, maxHp),
					}),
					Bar(scope, {
						Name = "Mana",
						Size = UDim2.new(1, 0, 0, P.bars.h),
						LayoutOrder = 2,
						Value = number(scope, { "character", "mana" }),
						Max = number(scope, { "derived", "values", "maxMana" }),
						Color = Theme.Resource.Mana,
						Label = Text.T(scope, "hud.mana"),
						ShowNumbers = true,
					}),
					Bar(scope, {
						Name = "Energy",
						Size = UDim2.new(1, 0, 0, P.bars.h),
						LayoutOrder = 3,
						Value = number(scope, { "character", "energy" }),
						Max = number(scope, { "derived", "values", "maxEnergy" }),
						Color = Theme.Resource.Energy,
						Label = Text.T(scope, "hud.energy"),
						ShowNumbers = true,
					}),
				},
			}),
		},
	})
end

return Portrait
