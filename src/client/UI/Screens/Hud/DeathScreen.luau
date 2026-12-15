--!strict
-- Death screen (DESIGN §3.4). Visible while the state branch `death` exists.
-- HUD R02 (hud.smierc, family A "iron and amber", owner 2026-12-15: smaller than the mock-up, no blood):
-- one card (~400x510) in the middle of the HUD layer: a lantern in a countdown ring that dims with the time left, the
-- countdown, "You have fallen" in silver, who killed the character and where (`death.killer`, `killerKind`,
-- `killerLv`, `mapId`; a death with no attacker names its cause), then an iron plate with four rivets: the cleric line
-- (`death.reviver`, a living ally with a ready resurrection nearby), the two place tiles City / Here picked AT ONCE
-- (P1: RespawnChoice during the countdown only picks, `death.pick`; the character rises at the pick when the countdown
-- ends, the city by default; after the countdown a tile rises at once), the paid skip "Rise now" with its Dragon
-- Shard price (W28; short: it opens the shop) or the free VIP respawn (S121) or the Blood Moon hint (S129), and the
-- footer (1 HP and protection behind an "i", what the player owns). Keys 1 / 2 pick the tiles (local to this screen).
-- On a short, wide layer (a phone held sideways) the head and the plate stand side by side; the card scales down to
-- fit the layer and never grows past its base size. While the player is dead the card is handed to UI/HudCover
-- (SetDeath): the message band keeps off it, and what waits comes after the screen closes.
-- The world is dimmed in cold navy (no red on this screen). The lantern is the hudfx atlas (lantern_lit / dim / out)
-- once its sheet has an id, else drawn in code.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Net = require(ReplicatedStorage.Shared.Net)
local Scale = require(script.Parent.Parent.Parent.Scale)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Vip = require(ReplicatedStorage.Shared.Logic.Vip)
local Wood = require(script.Parent.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

-- Base sizes (HUD units at the base resolution; the card's UIScale only shrinks them).
local CARD_W = 400
local HEAD_H = 232 -- ring, countdown, title, ornament, killer line
local PLATE_H = 270 -- the iron plate with the cleric line, tiles, skip button and footer
local GAP = 8
local SIDE_HEAD_W = 300 -- the head's width when it stands beside the plate
local EDGE = 8 -- from the HUD layer's edges
local RING = 116
local TILE_H = 64
local Z = 52

-- Family A colours of this screen (cold navy dusk, silver title, amber accents; no red).
local SILVER_TOP = Color3.fromHex("#F4F1EA")
local SILVER_LOW = Color3.fromHex("#AEB6CC")
local NAVY_SHADE = Color3.fromHex("#070A14")
local NAVY_MID = Color3.fromHex("#141B2E")
local RING_TRACK = Color3.fromHex("#2C3A5C")
local DOT = Color3.fromHex("#8A97B8")
local FOOT_TEXT = Color3.fromHex("#CDD3E1")

local function label(scope: Scope, props: { [any]: any }): Instance
	local base: { [any]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Iron.Text,
		ZIndex = Z,
	}
	for key, value in props do
		base[key] = value
	end
	return scope:New("TextLabel")(base :: any)
end

-- Escapes a name for a rich-text label (a player's display name).
local function escape(s: string): string
	local out = s:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;")
	return out
end

-- The card's scale on a HUD layer `w` x `h`: it fits inside the layer (EDGE px from its edges), at most 1.
local function fitScale(w: number, h: number, side: boolean): number
	local cw = if side then SIDE_HEAD_W + GAP + CARD_W else CARD_W
	local ch = if side then math.max(HEAD_H, PLATE_H) else HEAD_H + GAP + PLATE_H
	return math.clamp(math.min((w - 2 * EDGE) / cw, (h - 2 * EDGE) / ch), 0.5, 1)
end

-- Side by side when the stacked card would shrink below 0.8 and the row fits larger.
local function sideBySide(w: number, h: number): boolean
	local stacked = fitScale(w, h, false)
	return stacked < 0.8 and fitScale(w, h, true) > stacked
end

-- Countdown ring ------------------------------------------------------------------------------------------------

-- One half of the amber arc: a clipping half holding the full ring, whose stroke gradient shows a half-plane rotated
-- by `angle` (0 shows nothing of this half, 180 all of it).
local function halfArc(scope: Scope, right: boolean, angle: UsedAs<number>): Instance
	return scope:New("Frame")({
		Name = if right then "ArcRight" else "ArcLeft",
		Position = UDim2.fromScale(if right then 0.5 else 0, 0),
		Size = UDim2.fromScale(0.5, 1),
		BackgroundTransparency = 1,
		ClipsDescendants = true,
		ZIndex = Z,
		[Children] = {
			scope:New("Frame")({
				Position = UDim2.fromScale(if right then -1 else 0, 0),
				Size = UDim2.fromScale(2, 1),
				BackgroundTransparency = 1,
				ZIndex = Z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Accent.Glow,
						Thickness = 4,
						[Children] = {
							scope:New("UIGradient")({
								Rotation = angle,
								Transparency = if right
									then NumberSequence.new({
										NumberSequenceKeypoint.new(0, 0),
										NumberSequenceKeypoint.new(0.5, 0),
										NumberSequenceKeypoint.new(0.501, 1),
										NumberSequenceKeypoint.new(1, 1),
									})
									else NumberSequence.new({
										NumberSequenceKeypoint.new(0, 1),
										NumberSequenceKeypoint.new(0.5, 1),
										NumberSequenceKeypoint.new(0.501, 0),
										NumberSequenceKeypoint.new(1, 0),
									}),
							}),
						},
					}),
				},
			}),
		},
	})
end

-- The lantern drawn in code (the atlas picture's stand-in): iron hook, cap and base, a glass body lit by the flame.
local function codeLantern(scope: Scope, flame: UsedAs<number>): { Instance }
	local iron = Color3.fromHex("#4A5570")
	local ironDark = Color3.fromHex("#1A2033")
	local function piece(name: string, pos: UDim2, size: UDim2, color: Color3): Instance
		return scope:New("Frame")({
			Name = name,
			AnchorPoint = Vector2.new(0.5, 0),
			Position = pos,
			Size = size,
			BackgroundColor3 = color,
			BorderSizePixel = 0,
			ZIndex = Z + 1,
			[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
		})
	end
	return {
		scope:New("Frame")({
			Name = "Hook",
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.fromScale(0.5, 0),
			Size = UDim2.fromOffset(10, 10),
			BackgroundTransparency = 1,
			ZIndex = Z + 1,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({ Color = iron, Thickness = 2 }),
			},
		}),
		piece("Cap", UDim2.new(0.5, 0, 0, 10), UDim2.fromOffset(34, 7), iron),
		scope:New("Frame")({
			Name = "Glass",
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.new(0.5, 0, 0, 17),
			Size = UDim2.fromOffset(28, 34),
			BackgroundColor3 = Color3.new(1, 1, 1),
			BackgroundTransparency = scope:Computed(function(use): number
				return 0.85 - 0.6 * use(flame)
			end),
			BorderSizePixel = 0,
			ZIndex = Z + 1,
			[Children] = {
				scope:New("UIStroke")({ Color = ironDark, Thickness = 2 }),
				scope:New("UIGradient")({
					Rotation = 90,
					Color = ColorSequence.new(Theme.Accent.Hot, Theme.Accent.Deep),
				}),
				scope:New("Frame")({
					Name = "Bar",
					AnchorPoint = Vector2.new(0.5, 0),
					Position = UDim2.fromScale(0.5, 0),
					Size = UDim2.new(0, 2, 1, 0),
					BackgroundColor3 = iron,
					BorderSizePixel = 0,
					ZIndex = Z + 3,
				}),
			},
		}),
		scope:New("Frame")({
			Name = "Flame",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.new(0.5, 0, 0, 38),
			Size = scope:Computed(function(use): UDim2
				local f = use(flame)
				return UDim2.fromOffset(6 + 8 * f, 9 + 12 * f)
			end),
			BackgroundColor3 = Color3.fromHex("#FFF4D6"),
			BackgroundTransparency = scope:Computed(function(use): number
				return 0.15 + 0.85 * (1 - use(flame))
			end),
			BorderSizePixel = 0,
			ZIndex = Z + 2,
			[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
		}),
		piece("Base", UDim2.new(0.5, 0, 0, 51), UDim2.fromOffset(38, 6), iron),
		piece("Foot", UDim2.new(0.5, 0, 0, 57), UDim2.fromOffset(22, 4), ironDark),
	}
end

-- The lantern's atlas piece for a flame strength (lit / dim / out); nil while the sheet has no id.
local function lanternArt(f: number): (string?, any)
	local name = if f > 0.5 then "lantern_lit" elseif f > 0.02 then "lantern_dim" else "lantern_out"
	return UiArt.regionArt(UiArt.hudFx(name))
end

-- The lantern: the atlas picture or the code drawing.
local function lantern(scope: Scope, flame: UsedAs<number>): Instance
	if lanternArt(1) ~= nil then
		return scope:New("ImageLabel")({
			Name = "Lantern",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromOffset(72, 72),
			BackgroundTransparency = 1,
			ZIndex = Z + 1,
			Image = scope:Computed(function(use): string
				local id = lanternArt(use(flame))
				return id or ""
			end),
			ImageRectOffset = scope:Computed(function(use): Vector2
				local _, r = lanternArt(use(flame))
				return if r then Vector2.new(r.x, r.y) else Vector2.zero
			end),
			ImageRectSize = scope:Computed(function(use): Vector2
				local _, r = lanternArt(use(flame))
				return if r then Vector2.new(r.w, r.h) else Vector2.zero
			end),
		})
	end
	return scope:New("Frame")({
		Name = "Lantern",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(40, 62),
		BackgroundTransparency = 1,
		ZIndex = Z + 1,
		[Children] = codeLantern(scope, flame) :: any,
	})
end

-- The ring round the lantern: a dark track, 12 dots outside it, the amber arc of the time left (from the top,
-- clockwise) and a soft warm glow behind the lantern that fades with it.
local function countdownRing(scope: Scope, share: UsedAs<number>): Instance
	local dots = {}
	for i = 0, 11 do
		local a = i / 12 * 2 * math.pi
		local sx, cy = math.sin(a), math.cos(a)
		table.insert(
			dots,
			scope:New("Frame")({
				Name = `Dot{i}`,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(0.5 + sx * 0.5, sx * 8, 0.5 - cy * 0.5, -cy * 8),
				Size = UDim2.fromOffset(3, 3),
				BackgroundColor3 = DOT,
				BorderSizePixel = 0,
				ZIndex = Z,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			})
		)
	end
	return scope:New("Frame")({
		Name = "Ring",
		LayoutOrder = 1,
		Size = UDim2.fromOffset(RING, RING),
		BackgroundColor3 = NAVY_SHADE,
		BackgroundTransparency = 0.35,
		ZIndex = Z,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({ Color = RING_TRACK, Thickness = 4 }),
			scope:New("Frame")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.55),
				Size = UDim2.fromScale(0.62, 0.62),
				BackgroundColor3 = Theme.Accent.Glow,
				BackgroundTransparency = scope:Computed(function(use): number
					return 1 - 0.28 * use(share)
				end),
				BorderSizePixel = 0,
				ZIndex = Z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIGradient")({
						Transparency = NumberSequence.new({
							NumberSequenceKeypoint.new(0, 1),
							NumberSequenceKeypoint.new(0.5, 0),
							NumberSequenceKeypoint.new(1, 1),
						}),
					}),
				},
			}),
			halfArc(
				scope,
				true,
				scope:Computed(function(use): number
					local s: number = use(share)
					return math.clamp(s * 360, 0, 180)
				end)
			),
			halfArc(
				scope,
				false,
				scope:Computed(function(use): number
					local s: number = use(share)
					return math.clamp(s * 360 - 180, 0, 180)
				end)
			),
			lantern(scope, share),
			dots :: any,
		},
	})
end

-- Place tiles ---------------------------------------------------------------------------------------------------

type TileProps = {
	Name: string,
	Key: number,
	LayoutOrder: number,
	Title: UsedAs<string>,
	Sub: UsedAs<string>,
	SubShort: UsedAs<boolean>, -- the price is out of reach (red sub line)
	Selected: UsedAs<boolean>,
	Disabled: UsedAs<boolean>,
	OnClick: () -> (),
}

-- One place tile: an iron face with a brass rim, the picked one in amber with "picked"; the key badge only where a
-- keyboard is.
local function tile(scope: Scope, props: TileProps): Instance
	local hovered = scope:Value(false)
	return scope:New("TextButton")({
		Name = props.Name,
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.new(0.5, -4, 0, TILE_H),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(props.Selected) then
				return Theme.mix(Theme.Accent.Deep, NAVY_SHADE, 0.55)
			end
			return if use(hovered) and not use(props.Disabled) then Theme.Iron.Hover else NAVY_MID
		end),
		BorderSizePixel = 0,
		ZIndex = Z,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if not peek(props.Disabled) then
				Sounds.play("click")
				props.OnClick()
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(props.Selected) then 2 else 1
				end),
				Color = scope:Computed(function(use): Color3
					if use(props.Selected) then
						return Theme.Accent.Top
					end
					return if use(hovered) and not use(props.Disabled) then Theme.Accent.Base else Theme.Brass.Dark
				end),
			}),
			label(scope, {
				Name = "KeyHint",
				Visible = UserInputService.KeyboardEnabled,
				Position = UDim2.fromOffset(6, 6),
				Size = UDim2.fromOffset(18, 18),
				BackgroundTransparency = 0.1,
				BackgroundColor3 = NAVY_SHADE,
				Text = tostring(props.Key),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = FOOT_TEXT,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			}),
			label(scope, {
				Name = "Picked",
				Visible = props.Selected,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -6, 0, 5),
				Size = UDim2.fromOffset(80, 16),
				TextXAlignment = Enum.TextXAlignment.Right,
				Text = Text.T(scope, "death.tile.picked"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Accent.Top,
			}),
			label(scope, {
				Name = "Title",
				Position = UDim2.fromOffset(0, 14),
				Size = UDim2.new(1, 0, 0, 22),
				Text = props.Title,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					if use(props.Disabled) then
						return Theme.Iron.TextMuted
					end
					return if use(props.Selected) then Theme.Accent.Hot else Theme.Iron.Text
				end),
			}),
			label(scope, {
				Name = "Sub",
				Position = UDim2.fromOffset(0, 37),
				Size = UDim2.new(1, 0, 0, 18),
				Text = props.Sub,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(props.SubShort) then Theme.Iron.Danger else FOOT_TEXT
				end),
			}),
		},
	})
end

-- The screen ----------------------------------------------------------------------------------------------------

export type Props = {
	OpenShop: (() -> ())?, -- W28: the Dragon Shop on the currency tab (the skip without enough shards)
}

local function DeathScreen(scope: Scope, props: Props?): Instance
	local openShop = props and props.OpenShop
	local death = State.Value({ "death" })
	local shards = State.Value({ "account", "dragonShards" })
	local gold = State.Value({ "character", "gold" })
	local vipActive = State.Value({ "vip", "active" })
	local vipState = State.Value({ "account", "vip" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local busy = scope:Value(false)

	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			if peek(death) ~= nil then
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)

	local remaining = scope:Computed(function(use): number
		local d = use(death)
		return if d then math.max(0, d.respawnAt - use(now)) else 0
	end)
	-- the share of the countdown left (1 at death, 0 when it ends): the ring's arc and the lantern's flame
	local share = scope:Computed(function(use): number
		local d = use(death)
		if not d then
			return 0
		end
		local total = d.respawnAt - (d.diedAt or d.respawnAt)
		return if total > 0 then math.clamp(use(remaining) / total, 0, 1) else 0
	end)
	local counting = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and use(now) < d.respawnAt
	end)
	local untilCity = scope:Computed(function(use): number
		local d = use(death)
		return if d and d.deadline then math.max(0, d.deadline - use(now)) else 0
	end)
	local cost = scope:Computed(function(use): number
		local d = use(death)
		return if d then d.cost else 0
	end)
	local hereCost = scope:Computed(function(use): number
		local d = use(death)
		return if d and type(d.hereCost) == "number" then d.hereCost else 0
	end)
	local pick = scope:Computed(function(use): string
		local d = use(death)
		return if d and d.pick == "here" then "here" else "city"
	end)
	-- S129: a death on a Blood Moon map during the event: no paid or VIP skip (a hint instead)
	local moonBlocked = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and d.bloodMoon == true
	end)
	local canSkip = scope:Computed(function(use): boolean
		return use(counting) and not use(moonBlocked)
	end)
	local vipFree = scope:Computed(function(use): boolean
		use(now) -- re-read every tick: the day may change while dead
		return use(canSkip) and use(vipActive) == true and Vip.respawnLeft(use(vipState), Clock.now()) > 0
	end)
	local short = scope:Computed(function(use): boolean
		local owned = use(shards)
		return type(owned) ~= "number" or owned < use(cost)
	end)
	local goldShort = scope:Computed(function(use): boolean
		local owned = use(gold)
		return use(hereCost) > 0 and (type(owned) ~= "number" or owned < use(hereCost))
	end)
	local reviver = scope:Computed(function(use): any
		local d = use(death)
		local r = d and d.reviver
		return if type(r) == "table" and type(r.name) == "string" then r else nil
	end)

	local function invoke(name: string, ...: any)
		if peek(busy) then
			return
		end
		busy:set(true)
		local args = { ... }
		task.spawn(function()
			local ok, err = Net.Invoke(name, table.unpack(args))
			busy:set(false)
			if not ok then
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- P1: during the countdown a pick (no request when it already is the pick); afterwards a respawn at once.
	local function choose(choice: string)
		local d = peek(death)
		if d == nil then
			return
		end
		if choice == "here" and peek(goldShort) then
			Sounds.play("error")
			Toast.push(Text.now("death.error.gold"), "error")
			return
		end
		if peek(counting) and peek(pick) == choice and d.picked == true then
			return
		end
		invoke("RespawnChoice", choice)
	end

	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
			if processed or peek(death) == nil then
				return
			end
			if input.KeyCode == Enum.KeyCode.One or input.KeyCode == Enum.KeyCode.KeypadOne then
				choose("city")
			elseif input.KeyCode == Enum.KeyCode.Two or input.KeyCode == Enum.KeyCode.KeypadTwo then
				choose("here")
			end
		end)
	)

	local side = scope:Computed(function(use): boolean
		local size: Vector2 = use(Scale.HudSize)
		return sideBySide(size.X, size.Y)
	end)

	-- Head: ring, countdown, title, ornament, killer -----------------------------------------------------------
	local levelColor = Theme.Accent.Top:ToHex()
	local killerLine = scope:Computed(function(use): string
		local d = use(death)
		if not d or type(d.killer) ~= "string" then
			return ""
		end
		local mapDef = if type(d.mapId) == "string" then Maps.get(d.mapId) else nil
		local place = if mapDef then Text.get(use, mapDef.nameKey) else nil
		local line: string
		if d.killerKind == "cause" then
			line = Text.get(use, "death.cause", { cause = Text.get(use, d.killer) })
		else
			local name = if d.killerKind == "monster" then Text.get(use, d.killer) else d.killer
			line = Text.get(use, "death.killedBy", { name = `<b>{escape(name)}</b>` })
			if type(d.killerLv) == "number" then
				local lv = Text.get(use, "hud.level", { level = d.killerLv })
				line ..= `  <font color="#{levelColor}">{lv}</font>`
			end
		end
		return if place then `{line} · {escape(place)}` else line
	end)

	local head = scope:New("Frame")({
		Name = "Head",
		LayoutOrder = 1,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(if use(side) then SIDE_HEAD_W else CARD_W, HEAD_H)
		end),
		BackgroundTransparency = 1,
		ZIndex = Z,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 2),
			}),
			countdownRing(scope, share),
			label(scope, {
				Name = "Countdown",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 28),
				Text = scope:Computed(function(use): string
					if use(counting) then
						return Format.time(math.ceil(use(remaining)))
					end
					return Text.get(use, "death.autoCity", { time = Format.time(math.ceil(use(untilCity))) })
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = scope:Computed(function(use): number
					return if use(counting) then Theme.TextSize.Large else Theme.TextSize.Small
				end),
				TextColor3 = Theme.Accent.Top,
			}),
			label(scope, {
				Name = "Title",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, 44),
				Text = Text.T(scope, "death.fallen"),
				FontFace = Theme.Fonts.Display,
				TextSize = 40,
				TextColor3 = Color3.new(1, 1, 1),
				[Children] = {
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(SILVER_TOP, SILVER_LOW),
					}),
					scope:New("UIStroke")({ Color = NAVY_SHADE, Thickness = 2, Transparency = 0.3 }),
				},
			}),
			scope:New("Frame")({
				Name = "Ornament",
				LayoutOrder = 4,
				Size = UDim2.fromOffset(220, 10),
				BackgroundTransparency = 1,
				ZIndex = Z,
				[Children] = {
					scope:New("Frame")({
						Name = "Line",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.new(1, 0, 0, 1),
						BackgroundColor3 = Theme.Brass.Frame,
						BorderSizePixel = 0,
						ZIndex = Z,
						[Children] = scope:New("UIGradient")({
							Transparency = NumberSequence.new({
								NumberSequenceKeypoint.new(0, 1),
								NumberSequenceKeypoint.new(0.5, 0),
								NumberSequenceKeypoint.new(1, 1),
							}),
						}),
					}),
					scope:New("Frame")({
						Name = "Gem",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(7, 7),
						Rotation = 45,
						BackgroundColor3 = Theme.Accent.Top,
						BorderSizePixel = 0,
						ZIndex = Z + 1,
					}),
				},
			}),
			label(scope, {
				Name = "Killer",
				LayoutOrder = 5,
				Size = UDim2.new(1, 0, 0, 22),
				RichText = true,
				Text = killerLine,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = FOOT_TEXT,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Visible = scope:Computed(function(use): boolean
					return use(killerLine) ~= ""
				end),
			}),
		},
	})

	-- Plate: cleric, tiles, skip, footer -----------------------------------------------------------------------
	local reviverStrip = scope:New("Frame")({
		Name = "Reviver",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, 46),
		BackgroundColor3 = NAVY_MID,
		BackgroundTransparency = 0.1,
		Visible = scope:Computed(function(use): boolean
			return use(reviver) ~= nil
		end),
		ZIndex = Z,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Dark, Thickness = 1 }),
			scope:New("Frame")({
				Name = "Halo",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, 10, 0.5, 0),
				Size = UDim2.fromOffset(28, 28),
				BackgroundColor3 = Theme.Accent.Top,
				BorderSizePixel = 0,
				ZIndex = Z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Color = Theme.Accent.Hot, Thickness = 2, Transparency = 0.3 }),
					-- the cross drawn in two bars (no glyph)
					scope:New("Frame")({
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(4, 14),
						BackgroundColor3 = Theme.Accent.Text,
						BorderSizePixel = 0,
						ZIndex = Z + 1,
					}),
					scope:New("Frame")({
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(14, 4),
						BackgroundColor3 = Theme.Accent.Text,
						BorderSizePixel = 0,
						ZIndex = Z + 1,
					}),
				},
			}),
			label(scope, {
				Name = "Line",
				Position = UDim2.fromOffset(48, 5),
				Size = UDim2.new(1, -56, 0, 20),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = scope:Computed(function(use): string
					local r = use(reviver)
					return if r then Text.get(use, "death.revive") else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
			}),
			label(scope, {
				Name = "Near",
				Position = UDim2.fromOffset(48, 25),
				Size = UDim2.new(1, -56, 0, 16),
				TextXAlignment = Enum.TextXAlignment.Left,
				Text = scope:Computed(function(use): string
					local r = use(reviver)
					return if r then Text.get(use, "death.reviveNear", { name = r.name, n = r.dist }) else ""
				end),
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = FOOT_TEXT,
			}),
		},
	})

	local tiles = scope:New("Frame")({
		Name = "Tiles",
		LayoutOrder = 3,
		Size = UDim2.new(1, 0, 0, TILE_H),
		BackgroundTransparency = 1,
		ZIndex = Z,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 8),
			}),
			tile(scope, {
				Name = "RespawnCity",
				Key = 1,
				LayoutOrder = 1,
				Title = Text.T(scope, "death.tile.city"),
				Sub = Text.T(scope, "death.tile.free"),
				SubShort = false,
				Selected = scope:Computed(function(use): boolean
					return use(pick) == "city"
				end),
				Disabled = busy,
				OnClick = function()
					choose("city")
				end,
			}),
			tile(scope, {
				Name = "RespawnHere",
				Key = 2,
				LayoutOrder = 2,
				Title = scope:Computed(function(use): string
					local d = use(death)
					return Text.get(use, if d and d.dungeon then "death.tile.entrance" else "death.tile.here")
				end),
				Sub = scope:Computed(function(use): string
					local price = use(hereCost)
					if price > 0 then
						return Text.get(use, "death.tile.gold", { gold = Format.number(price) })
					end
					return Text.get(use, "death.tile.free")
				end),
				SubShort = goldShort,
				Selected = scope:Computed(function(use): boolean
					return use(pick) == "here"
				end),
				Disabled = busy,
				OnClick = function()
					choose("here")
				end,
			}),
		},
	})

	local skipButton = Button(scope, {
		Surface = "iron",
		Name = "RespawnNow",
		LayoutOrder = 4,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		Variant = "price",
		Visible = scope:Computed(function(use): boolean
			return use(canSkip) and not use(vipFree)
		end),
		Text = Text.T(scope, "death.riseNow"),
		Price = scope:Computed(function(use): string?
			return Format.number(use(cost))
		end),
		PriceCurrency = "dragon",
		PriceShort = short,
		Disabled = busy,
		OnClick = function()
			if peek(short) then
				-- W28: not enough shards: the shop on the currency tab (the server would refuse the same)
				if openShop then
					openShop()
				else
					Sounds.play("error")
					Toast.push(Text.now("death.error.noShards"), "error")
				end
				return
			end
			invoke("RespawnNow")
		end,
	})

	local vipButton = Button(scope, {
		Surface = "iron",
		Name = "VipRespawn",
		LayoutOrder = 4,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		Variant = "primary",
		Text = Text.T(scope, "death.vipRespawn"),
		Visible = vipFree,
		Disabled = busy,
		OnClick = function()
			invoke("VipRespawn")
		end,
	})

	local plate = scope:New("Frame")({
		Name = "Plate",
		LayoutOrder = 2,
		Size = UDim2.fromOffset(CARD_W, PLATE_H),
		BackgroundColor3 = Color3.new(1, 1, 1),
		BackgroundTransparency = 0.04,
		BorderSizePixel = 0,
		ZIndex = Z,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
			-- forged iron: a 3 px dark profile, a lighter top, a brass hairline inside, four rivets
			scope:New("UIStroke")({ Color = NAVY_SHADE, Thickness = 3 }),
			scope:New("UIGradient")({
				Rotation = 90,
				Color = ColorSequence.new(Theme.Iron.Raised, Theme.Iron.Surface),
			}),
			scope:New("Frame")({
				Name = "Hairline",
				Position = UDim2.fromOffset(4, 4),
				Size = UDim2.new(1, -8, 1, -8),
				BackgroundTransparency = 1,
				ZIndex = Z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
					scope:New("UIStroke")({ Color = Theme.Brass.Dark, Thickness = 1, Transparency = 0.2 }),
				},
			}),
			Wood.rivet(scope, { Position = UDim2.fromOffset(9, 9), Size = 7, ZIndex = Z + 1 }),
			Wood.rivet(scope, { Position = UDim2.new(1, -9, 0, 9), Size = 7, ZIndex = Z + 1 }),
			Wood.rivet(scope, { Position = UDim2.new(0, 9, 1, -9), Size = 7, ZIndex = Z + 1 }),
			Wood.rivet(scope, { Position = UDim2.new(1, -9, 1, -9), Size = 7, ZIndex = Z + 1 }),
			scope:New("Frame")({
				Name = "Body",
				Position = UDim2.fromOffset(16, 14),
				Size = UDim2.new(1, -32, 1, -26),
				BackgroundTransparency = 1,
				ZIndex = Z,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Bottom,
						Padding = UDim.new(0, 8),
					}),
					reviverStrip,
					label(scope, {
						Name = "Where",
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, 22),
						Text = Text.T(scope, "death.where"),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Heading,
					}),
					tiles,
					skipButton,
					vipButton,
					label(scope, {
						Name = "BloodMoonHint",
						LayoutOrder = 4,
						Size = UDim2.new(1, 0, 0, 20),
						Visible = scope:Computed(function(use): boolean
							return use(counting) and use(moonBlocked)
						end),
						Text = Text.T(scope, "death.bloodMoonHint"),
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = Theme.Accent.Top,
					}),
					scope:New("Frame")({
						Name = "Footer",
						LayoutOrder = 5,
						Size = UDim2.new(1, 0, 0, 24),
						BackgroundTransparency = 1,
						ZIndex = Z,
						[Children] = {
							InfoLine.new(scope, {
								Name = "Protection",
								Position = UDim2.fromOffset(0, 0),
								Size = UDim2.new(0.5, 0, 0, 24),
								Text = Text.T(scope, "death.protectionShort"),
								Info = Text.T(scope, "death.protectionNote.info"),
								Surface = "iron",
								TextSize = Theme.TextSize.Tiny,
								Color = FOOT_TEXT,
								ZIndex = Z,
							}),
							label(scope, {
								Name = "Owned",
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.fromScale(1, 0),
								Size = UDim2.new(0.5, 0, 0, 24),
								TextXAlignment = Enum.TextXAlignment.Right,
								Text = scope:Computed(function(use): string
									return Text.get(use, "death.owned", {
										shards = Format.number(use(shards) or 0),
										gold = Format.number(use(gold) or 0),
									})
								end),
								TextSize = Theme.TextSize.Tiny,
								TextColor3 = FOOT_TEXT,
							}),
						},
					}),
				},
			}),
		},
	})

	local content = scope:New("Frame")({
		Name = "Content",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			if use(side) then
				return UDim2.fromOffset(SIDE_HEAD_W + GAP + CARD_W, math.max(HEAD_H, PLATE_H))
			end
			return UDim2.fromOffset(CARD_W, HEAD_H + GAP + PLATE_H)
		end),
		BackgroundTransparency = 1,
		ZIndex = Z - 1,
		[Children] = {
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					local size: Vector2 = use(Scale.HudSize)
					return fitScale(size.X, size.Y, use(side))
				end),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(side) then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
				end),
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, GAP),
			}),
			head,
			plate,
		},
	}) :: Frame

	-- the band's messages keep off the content while it shows (UI/HudCover.SetDeath)
	scope:Observer(death):onBind(function()
		if peek(death) ~= nil then
			HudCover.SetDeath(content)
		else
			HudCover.ClearDeath(content)
		end
	end)
	table.insert(scope, function()
		HudCover.ClearDeath(content)
	end)

	return scope:New("Frame")({
		Name = "DeathScreen",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(death) ~= nil
		end),
		ZIndex = 50,
		[Children] = {
			-- P4: the world dimmed in cold navy, darker at the top and bottom (no red glow)
			scope:New("Frame")({
				Name = "Shade",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = Scale.CoverSize,
				BackgroundColor3 = Color3.new(1, 1, 1),
				BackgroundTransparency = 0.3,
				BorderSizePixel = 0,
				[Children] = {
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new({
							ColorSequenceKeypoint.new(0, NAVY_SHADE),
							ColorSequenceKeypoint.new(0.5, NAVY_MID),
							ColorSequenceKeypoint.new(1, NAVY_SHADE),
						}),
						Transparency = NumberSequence.new({
							NumberSequenceKeypoint.new(0, 0),
							NumberSequenceKeypoint.new(0.5, 0.35),
							NumberSequenceKeypoint.new(1, 0),
						}),
					}),
				},
			}),
			content,
		},
	})
end

return DeathScreen
