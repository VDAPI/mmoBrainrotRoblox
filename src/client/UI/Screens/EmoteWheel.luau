--!strict
-- Emote wheel (S123, DESIGN-17 §4): an overlay in the middle of the screen (not a window: it closes after a choice)
-- with the owned emotes on a ring, "◀ ▶" when there are more, a click outside closing it. An emote that cannot start
-- now (dead, riding, a skill being cast; the server checks combat and the cooldown too) is dimmed; picking it shows
-- the reason instead of asking the server.
-- Owner 2026-11-10 (UI plan E, Logic/WorldLayout.emoteWheel): the circle's size comes from the screen's height under
-- Roblox's top bar (the wheel is in the Windows layer, which reaches under it): a short screen gets a smaller circle,
-- no title and the arrows at its sides, so no button stands under the top bar or past the bottom edge.
-- Owner 2026-12-12 (a nicer wheel): a dark ring with a gilt rim behind round glyph buttons (10 a page when they fit,
-- WorldLayout `page`), each with its number key (1–9, 0) in a corner; the button under the pointer grows and glows and
-- its name shows in the centre disc (no other text); the number keys pick, the mouse wheel turns the page;
-- the wheel springs open (UI/Motion). While it is open the local player's attribute EmoteWheelOpen holds the number
-- keys back from the skill bar (SkillController).

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local CosmeticRules = require(ReplicatedStorage.Shared.Logic.CosmeticRules)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Motion = require(script.Parent.Parent.Motion)
local Scale = require(script.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Play: (cosmeticId: string) -> (),
	Close: () -> (),
	-- why no emote can start now (an error key of emote.error.*), nil = free
	Blocked: Fusion.UsedAs<string?>,
}

local CENTER = WorldLayout.EMOTE.close
local OPEN_ATTRIBUTE = "EmoteWheelOpen"
local WHEEL_ACTION = "VaelthornEmoteWheelScroll"
local GROW = 1.14 -- scale of the button under the pointer
local HOVER = TweenInfo.new(0.12, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

-- The number keys of the slots of a page: 1..9, then 0 for the tenth.
local NUMBER_KEYS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.One] = 1,
	[Enum.KeyCode.Two] = 2,
	[Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.Four] = 4,
	[Enum.KeyCode.Five] = 5,
	[Enum.KeyCode.Six] = 6,
	[Enum.KeyCode.Seven] = 7,
	[Enum.KeyCode.Eight] = 8,
	[Enum.KeyCode.Nine] = 9,
	[Enum.KeyCode.Zero] = 10,
	[Enum.KeyCode.KeypadOne] = 1,
	[Enum.KeyCode.KeypadTwo] = 2,
	[Enum.KeyCode.KeypadThree] = 3,
	[Enum.KeyCode.KeypadFour] = 4,
	[Enum.KeyCode.KeypadFive] = 5,
	[Enum.KeyCode.KeypadSix] = 6,
	[Enum.KeyCode.KeypadSeven] = 7,
	[Enum.KeyCode.KeypadEight] = 8,
	[Enum.KeyCode.KeypadNine] = 9,
	[Enum.KeyCode.KeypadZero] = 10,
}

local function EmoteWheel(scope: Scope, props: Props): Instance
	local account = State.Value({ "account" })
	local page = scope:Value(1)
	local hovered = scope:Value(nil :: string?)
	local progress = Motion.progress(scope)
	-- The Windows layer is the device's safe area (UIController: DeviceSafeInsets): the HUD's layer (Scale.HudSize, the
	-- same safe area under Roblox's top bar) with the top bar (Scale.TopBar, screen px) over it, not the whole screen.
	local wheel = scope:Computed(function(use): WorldLayout.EmoteWheel
		local hud: Vector2 = use(Scale.HudSize)
		local bar = use(Scale.TopBar) / use(Scale.Value)
		return WorldLayout.emoteWheel({ w = hud.X, h = hud.Y + bar }, bar)
	end)
	local owned = scope:Computed(function(use): { string }
		return CosmeticRules.ownedEmotes(use(account))
	end)
	local perPage = scope:Computed(function(use): number
		return use(wheel).page
	end)
	local pages = scope:Computed(function(use): number
		return math.max(1, math.ceil(#use(owned) / use(perPage)))
	end)
	-- the emotes of the page shown now
	local shown = scope:Computed(function(use): { string }
		local list = use(owned)
		local n = use(perPage)
		local p = math.clamp(use(page), 1, use(pages))
		local out = {}
		for i = (p - 1) * n + 1, math.min(#list, p * n) do
			table.insert(out, list[i])
		end
		return out
	end)

	local function pick(id: string)
		local why = Fusion.peek(props.Blocked)
		if why then
			Sounds.play("error")
			Toast.push(Text.now(why), "error")
			return
		end
		Sounds.play("click")
		props.Play(id)
	end

	local function turn(delta: number)
		local n = Fusion.peek(pages)
		if n <= 1 then
			return
		end
		Sounds.play("click")
		hovered:set(nil)
		page:set((Fusion.peek(page) - 1 + delta) % n + 1)
	end

	-- number keys pick, the mouse wheel turns the page; the skill bar leaves the number keys alone meanwhile
	Players.LocalPlayer:SetAttribute(OPEN_ATTRIBUTE, true)
	table.insert(scope, function()
		Players.LocalPlayer:SetAttribute(OPEN_ATTRIBUTE, nil)
	end)
	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
			if processed or input.UserInputType ~= Enum.UserInputType.Keyboard then
				return
			end
			local slot = NUMBER_KEYS[input.KeyCode]
			if slot then
				local id = Fusion.peek(shown)[slot]
				if id then
					pick(id)
				end
			end
		end)
	)
	-- Audit R01 (sterowanie P3): the wheel takes the mouse wheel for itself; the Roblox camera's zoom (a ContextAction
	-- binding at the default priority) gets it no more while the wheel is open (the top camera checks the attribute)
	ContextActionService:BindActionAtPriority(WHEEL_ACTION, function(_, state: Enum.UserInputState, input: InputObject)
		if state == Enum.UserInputState.Change and input.Position.Z ~= 0 then
			turn(if input.Position.Z > 0 then -1 else 1)
		end
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value, Enum.UserInputType.MouseWheel)
	table.insert(scope, function()
		ContextActionService:UnbindAction(WHEEL_ACTION)
	end)

	local buttons = scope:Computed(function(use, s: Scope): { Instance }
		local list = use(shown)
		local w = use(wheel)
		local count = #list
		local out: { Instance } = {}
		if count == 0 then
			return out
		end
		local blocked = s:Computed(function(use2): string?
			return use2(props.Blocked)
		end)
		for i, id in list do
			local def = Cosmetics.get(id) :: Cosmetics.Def
			local x, y = WorldLayout.emoteSpot(w, i, count)
			local over = s:Computed(function(use2): boolean
				return use2(hovered) == id
			end)
			local tint = Theme.tint(def.color)
			local button = s:New("TextButton")({
				Name = id,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5, x, 0.5, w.centerY + y),
				Size = UDim2.fromOffset(w.button.w, w.button.h),
				AutoButtonColor = false,
				BackgroundColor3 = s:Computed(function(use2): Color3
					return if use2(over) then Theme.Iron.Hover else Theme.Iron.Raised
				end),
				BackgroundTransparency = s:Computed(function(use2): number
					return if use2(blocked) then 0.5 else 0.05
				end),
				Text = "",
				ZIndex = 3,
				[OnEvent("Activated")] = function()
					pick(id)
				end,
				[OnEvent("MouseEnter")] = function()
					hovered:set(id)
				end,
				[OnEvent("MouseLeave")] = function()
					if Fusion.peek(hovered) == id then
						hovered:set(nil)
					end
				end,
				[OnEvent("SelectionGained")] = function()
					hovered:set(id)
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					s:New("UIScale")({
						Scale = s:Tween(
							s:Computed(function(use2): number
								return if use2(over) then GROW else 1
							end),
							HOVER
						),
					}),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = s:Computed(function(use2): Color3
							return if use2(over) then Theme.Brass.Bright else tint
						end),
						Thickness = s:Computed(function(use2): number
							return if use2(over) then 3 else Theme.Stroke.Normal
						end),
					}),
					-- R02b (owner: no colour emoji): the emote's shop picture over its plain glyph
					ArtIcon(s, {
						Key = UiArt.cosmetic(def.id),
						Glyph = def.icon,
						GlyphColor = s:Computed(function(use2): Color3
							return if use2(blocked) then Theme.Iron.TextMuted else tint
						end),
						Disabled = s:Computed(function(use2): boolean
							return use2(blocked) ~= nil
						end),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromScale(0.72, 0.72),
						ZIndex = 4,
						Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
					}),
					-- the number key of the slot
					s:New("TextLabel")({
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.new(1, -8, 1, -8),
						Size = UDim2.fromOffset(22, 22),
						BackgroundColor3 = Theme.Iron.Sunken,
						BackgroundTransparency = 0.15,
						Text = if i == 10 then "0" else tostring(i),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Iron.Label,
						ZIndex = 5,
						[Children] = { s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }) },
					}),
				},
			})
			table.insert(out, button)
		end
		return out
	end)

	-- side: -1 = "◀", 1 = "▶"
	local function arrow(text: string, side: number, delta: number): Instance
		return scope:New("TextButton")({
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local w = use(wheel)
				return UDim2.new(0.5, side * w.arrowX, 0.5, w.centerY + w.arrowY)
			end),
			Size = UDim2.fromOffset(WorldLayout.EMOTE.arrow, WorldLayout.EMOTE.arrow),
			Visible = scope:Computed(function(use): boolean
				return use(pages) > 1
			end),
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = Theme.HudAlpha,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Iron.Heading,
			ZIndex = 3,
			[OnEvent("Activated")] = function()
				turn(delta)
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Theme.Brass.Line,
					Thickness = Theme.Stroke.Normal,
				}),
			},
		})
	end

	-- the name (and glyph) of the emote under the pointer, else the page "2 / 3" (or nothing on one page)
	local centreGlyph = scope:Computed(function(use): string
		local id = use(hovered)
		local def = if id then Cosmetics.get(id) else nil
		return if def then def.icon else ""
	end)
	local centreName = scope:Computed(function(use): string
		local id = use(hovered)
		local def = if id then Cosmetics.get(id) else nil
		if def then
			return Text.get(use, def.nameKey)
		end
		local n = use(pages)
		return if n > 1 then `{math.clamp(use(page), 1, n)} / {n}` else ""
	end)

	-- the dark ring behind the buttons (an ellipse when the screen is short)
	local ring = scope:New("Frame")({
		Name = "Ring",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = scope:Computed(function(use): UDim2
			return UDim2.new(0.5, 0, 0.5, use(wheel).centerY)
		end),
		Size = scope:Computed(function(use): UDim2
			local w = use(wheel)
			return UDim2.fromOffset(2 * w.radiusX + w.button.w + 24, 2 * w.radius + w.button.h + 24)
		end),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.25,
		Active = true, -- a click on the ring between the buttons does not close the wheel
		ZIndex = 1,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Frame,
				Thickness = 3,
			}),
			-- the inner rim: a thin gilt line inside the ring of buttons
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					local w = use(wheel)
					return UDim2.fromOffset(2 * w.radiusX - w.button.w - 12, 2 * w.radius - w.button.h - 12)
				end),
				BackgroundTransparency = 1,
				ZIndex = 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Line,
						Thickness = 1,
						Transparency = 0.35,
					}),
				},
			}),
		},
	})

	return scope:New("TextButton")({
		Name = "EmoteWheel",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = scope:Computed(function(use): number
			return 1 - 0.45 * math.clamp(use(progress), 0, 1)
		end),
		AutoButtonColor = false,
		Text = "",
		-- a click outside the buttons closes the wheel
		[OnEvent("Activated")] = function()
			props.Close()
		end,
		[Children] = {
			scope:New("Frame")({
				Name = "Wheel",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					Motion.scale(scope, progress),
					ring,
					scope:New("TextLabel")({
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = scope:Computed(function(use): UDim2
							local w = use(wheel)
							return UDim2.new(0.5, 0, 0.5, w.centerY + w.titleY)
						end),
						Size = UDim2.fromOffset(300, 36),
						Visible = scope:Computed(function(use): boolean
							return use(wheel).title
						end),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return if #use(owned) == 0
								then Text.get(use, "emote.wheel.empty")
								else Text.get(use, "emote.wheel")
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Large,
						TextColor3 = Theme.Iron.Heading,
						TextStrokeTransparency = 0.6,
						ZIndex = 3,
					}),
					-- the centre disc: the emote under the pointer; a click closes the wheel
					scope:New("TextButton")({
						Name = "Close",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = scope:Computed(function(use): UDim2
							return UDim2.new(0.5, 0, 0.5, use(wheel).centerY)
						end),
						Size = UDim2.fromOffset(CENTER, CENTER),
						BackgroundColor3 = Theme.Iron.Surface,
						BackgroundTransparency = 0.1,
						AutoButtonColor = false,
						Text = "",
						ZIndex = 3,
						[OnEvent("Activated")] = function()
							Sounds.play("click")
							props.Close()
						end,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Color = Theme.Brass.Frame,
								Thickness = 2,
							}),
							scope:New("TextLabel")({
								AnchorPoint = Vector2.new(0.5, 0),
								Position = UDim2.new(0.5, 0, 0, 14),
								Size = UDim2.fromOffset(50, 46),
								BackgroundTransparency = 1,
								Text = centreGlyph,
								FontFace = Theme.Fonts.BodyBold,
								TextScaled = true,
								TextColor3 = Theme.Iron.Heading,
								ZIndex = 4,
							}),
							scope:New("TextLabel")({
								AnchorPoint = Vector2.new(0.5, 0.5),
								Position = scope:Computed(function(use): UDim2
									return UDim2.new(0.5, 0, 0.5, if use(centreGlyph) ~= "" then 28 else 0)
								end),
								Size = UDim2.new(1, -16, 0, 40),
								BackgroundTransparency = 1,
								Text = centreName,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Small,
								TextWrapped = true,
								TextColor3 = Theme.Iron.Text,
								ZIndex = 4,
							}),
						},
					}),
					buttons :: any,
					arrow("◀", -1, -1),
					arrow("▶", 1, 1),
				},
			}),
		},
	})
end

return EmoteWheel
