--!strict
-- Death screen (DESIGN §3.4). Visible while the state branch `death` exists.
-- HUD R02 (hud.smierc, family A "iron and amber", owner 2026-12-15: smaller than the mock-up, no blood):
-- one card (400 wide, Logic/HudZones.DEATH high) in the middle of the HUD layer: a lantern in a countdown ring that dims with the time left, the
-- countdown, "You have fallen" in silver, who killed the character and where (`death.killer`, `killerKind`,
-- `killerLv`, `mapId`; a death with no attacker names its cause), then an iron plate with four rivets: the cleric line
-- (`death.reviver`, a living ally with a ready resurrection nearby), the two place tiles City / Here picked AT ONCE
-- (P1: RespawnChoice during the countdown only picks, `death.pick`; the character rises at the pick when the countdown
-- ends; without a pick the screen waits, owner 2026-12-29; after the countdown a tile rises at once), the paid skip "Rise now" with its Dragon
-- Shard price (W28; short: it opens the shop) or the free VIP respawn (S121) or the Blood Moon hint (S129), and the
-- footer (1 HP and protection behind an "i", what the player owns). Keys 1 / 2 pick the tiles (local to this screen).
-- The content is the HudZones.DEATH rectangle (scaled by HudZones.deathScale on a short layer), so the message band's
-- zone tests see the real card. While the player is dead the card is handed to UI/HudCover
-- (SetDeath): the message band keeps off it, and what waits comes after the screen closes.
-- The world is dimmed in cold navy (no red on this screen). The lantern is the hudfx atlas (lantern_lit / dim / out)
-- once its sheet has an id, else drawn in code.

-- Audit lochy-R01 P1 (owner 2026-12-15; merged 2026-12-16): in a running boss fight with comebacks left the dungeon
-- tile reads "Back to the fight (2)" (the live count of the boss branch); without any, the entrance as before.
-- 2026-12-15 pvp_list_gonczy (audit pvp_strefy P7): after a PvP death the "Defeated by a player" card (Hud/KillerCard,
-- state `pvpDeath`) stands between the head and the plate; the content is HudZones.DEATH.card taller while it shows
-- ("Ignore" hides it).
-- HUD R02 merge with walka-F (audyt walka-smierc, 2026-12-16): the server's model is walka-F's. The screen comes
-- Config.DeathRecap.screenDelay s after death (the body falls first) with the world greying and the low bell; the
-- killer line is the recap's "who" (`death.recap`, Logic/DeathRecap: name, rank badge, level), the next line its
-- finishing blow, the last blows and the tip behind an (i) in the footer. One step: a tile picked during the countdown
-- (`death.chosen`) acts when it ends; "Here" says where you really stand up (`death.place`); a party
-- Cleric near the body (`death.cleric`) shows in the cleric strip with "Wait" (DeathWait). Keys 1 / 2 only once the
-- countdown is over (a skill key pressed a moment before death never picks a place).
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local CurrencyIcon = require(script.Parent.Parent.Parent.Components.CurrencyIcon)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local KillerCard = require(script.Parent.KillerCard)
local InfoLine = require(script.Parent.Parent.Parent.Components.InfoLine)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local Net = require(ReplicatedStorage.Shared.Net)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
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

-- Base sizes (HUD units at the base resolution): head + GAP + plate fit HudZones.DEATH.h. UI review 2: the plate is as
-- tall as what it shows (`plateH`); a phone draws two columns (HudZones.deathPhone: the head left, the plate right)
-- with taller tiles, so its texts keep their size.
local CARD_W = 400
local HEAD_H = 196 -- ring, countdown, title, ornament, killer line, finishing blow
local GAP = 8
local RING = 80 -- merge: 96 before the finishing blow's line
local TILE_H = 58
local TILE_PHONE = 64 -- >= 44 pt at HudZones.deathPhone's smallest scale
local PLATE_PAD = 14 -- the plate's body from its edges
local PLATE_ROW = 8 -- between its rows
local WHERE_H, FOOTER_H, REVIVER_H, HINT_H = 20, 24, 42, 20
local Z = 52

-- Family A colours of this screen (cold navy dusk, silver title, amber accents; no red), from Theme roles.
local SILVER_TOP = Theme.Iron.Text
local SILVER_LOW = Theme.Iron.TextMuted
local NAVY_SHADE = Theme.mix(Theme.Iron.Sunken, Theme.Shade, 0.5)
local NAVY_MID = Theme.Iron.Sunken
local COLD = Theme.mix(Theme.Resource.Shield, Theme.Plain, 0.35) -- the light round the lantern
local RING_TRACK = Theme.Iron.Selected
local DOT = Theme.Iron.TextMuted
local COIN = 16 -- the coin beside a price
local FOOT_TEXT = Theme.mix(Theme.Iron.Text, Theme.Iron.TextMuted, 0.5)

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

local function hex(color: Color3): string
	return "#" .. color:ToHex()
end

local RECAP = Config.DeathRecap

-- walka-F: the world greys while dead (a grade of its own; WorldController keeps the map's grade).
local GREY_NAME = "DeathGrey"
local function greyWorld(on: boolean)
	local grade = Lighting:FindFirstChild(GREY_NAME) :: ColorCorrectionEffect?
	if on and not grade then
		local fresh = Instance.new("ColorCorrectionEffect")
		fresh.Name = GREY_NAME
		fresh.Parent = Lighting
		grade = fresh
	end
	if not grade then
		return
	end
	local tween = TweenService:Create(
		grade,
		TweenInfo.new(if on then 0.6 else 0.4, Enum.EasingStyle.Quad),
		{ Saturation = if on then -0.85 else 0, Brightness = if on then -0.06 else 0 }
	)
	tween:Play()
	if not on then
		local done = grade
		tween.Completed:Once(function()
			if done.Saturation > -0.01 then
				done:Destroy()
			end
		end)
	end
end

-- The dimmed world's shade (P4): cold navy, darker at the top and bottom.
local SHADE = 0.2
local function shadeGradient(scope: Scope): Instance
	return scope:New("UIGradient")({
		Rotation = 90,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, NAVY_SHADE),
			ColorSequenceKeypoint.new(0.5, NAVY_MID),
			ColorSequenceKeypoint.new(1, NAVY_SHADE),
		}),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.5, 0.12), -- the HUD under the content stays in the dark
			NumberSequenceKeypoint.new(1, 0),
		}),
	})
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
	local iron = Theme.Iron.Selected
	local ironDark = Theme.Iron.Sunken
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
			BackgroundColor3 = Theme.Plain,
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
			BackgroundColor3 = Theme.Accent.EdgeLight,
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

-- One disc of the cold light behind the lantern.
local function coldDisc(scope: Scope, share: number, transparency: number): Instance
	return scope:New("Frame")({
		Name = "Cold",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(share, share),
		BackgroundColor3 = COLD,
		BackgroundTransparency = transparency,
		BorderSizePixel = 0,
		ZIndex = Z,
		[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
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
		BackgroundColor3 = Theme.mix(NAVY_MID, COLD, 0.3),
		BackgroundTransparency = 0.1,
		ZIndex = Z,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({ Color = Theme.mix(RING_TRACK, COLD, 0.35), Thickness = 4 }),
			-- round 4: a cold light behind the lantern (its dark iron drowned in the dimmed world)
			coldDisc(scope, 0.8, 0.72),
			coldDisc(scope, 0.56, 0.6),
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

-- A price line: the coin's picture beside its text (UI review 2, round 3: it was the glyph "◉"); no currency, no coin.
local function coinLine(
	scope: Scope,
	props: {
		Name: string,
		AnchorPoint: Vector2?,
		Position: UDim2,
		Size: UDim2,
		Align: Enum.HorizontalAlignment,
		Text: UsedAs<string>,
		Currency: UsedAs<string>,
		Color: UsedAs<Color3>,
		Visible: UsedAs<boolean>?,
	}
): Instance
	local function coin(currency: "gold" | "dragon"): Instance
		return CurrencyIcon(scope, {
			Currency = currency,
			LayoutOrder = 1,
			Size = UDim2.fromOffset(COIN, COIN),
			Surface = "iron",
			ZIndex = Z,
			Visible = scope:Computed(function(use): boolean
				return use(props.Currency) == currency
			end),
		})
	end
	return scope:New("Frame")({
		Name = props.Name,
		AnchorPoint = props.AnchorPoint,
		Position = props.Position,
		Size = props.Size,
		BackgroundTransparency = 1,
		Visible = props.Visible,
		ZIndex = Z,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = props.Align,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 4),
			}),
			coin("gold"),
			coin("dragon"),
			label(scope, {
				Name = "Text",
				LayoutOrder = 2,
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				Text = props.Text,
				TextSize = scope:Computed(function(use): number
					return Scale.text(use, Theme.TextSize.Tiny)
				end),
				TextColor3 = props.Color,
			}),
		},
	})
end

type TileProps = {
	Name: string,
	Key: number,
	LayoutOrder: number,
	Title: UsedAs<string>,
	Sub: UsedAs<string>,
	SubShort: UsedAs<boolean>, -- the price is out of reach (red sub line)
	Coin: UsedAs<boolean>, -- the sub line is a price in gold
	Selected: UsedAs<boolean>,
	Share: UsedAs<number>?, -- the countdown left (1..0): it runs along the foot of the picked tile
	Disabled: UsedAs<boolean>,
	OnClick: () -> (),
}

-- One place tile: an iron face with a brass rim, the picked one in amber with a tick; the key badge only where a
-- keyboard is.
local function tile(scope: Scope, props: TileProps): Instance
	local hovered = scope:Value(false)
	return scope:New("TextButton")({
		Name = props.Name,
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.new(0.5, -4, 1, 0),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(props.Selected) then
				return Theme.mix(Theme.Accent.Deep, NAVY_SHADE, 0.55)
			end
			-- round 3: a raised iron face, so the other place reads as a button too
			return if use(hovered) and not use(props.Disabled) then Theme.Iron.Hover else Theme.Iron.Raised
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
					return if use(hovered) and not use(props.Disabled) then Theme.Accent.Base else Theme.Brass.Line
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
				-- UI review 2: a small tick in the corner (the word crowded the title)
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -6, 0, 6),
				Size = UDim2.fromOffset(18, 18),
				BackgroundTransparency = 0,
				BackgroundColor3 = Theme.Accent.Top,
				Text = "✓",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = NAVY_SHADE,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			}),
			label(scope, {
				Name = "Title",
				Position = UDim2.new(0, 0, 0.5, -19),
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
			coinLine(scope, {
				Name = "Sub",
				Position = UDim2.new(0, 0, 0.5, 4),
				Size = UDim2.new(1, 0, 0, 18),
				Align = Enum.HorizontalAlignment.Center,
				Text = props.Sub,
				Currency = scope:Computed(function(use): string
					return if use(props.Coin) then "gold" else ""
				end),
				Color = scope:Computed(function(use): Color3
					return if use(props.SubShort) then Theme.Iron.Danger else Theme.Iron.Text
				end),
			}),
			-- the countdown on the place that acts when it ends
			scope:New("Frame")({
				Name = "Timer",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 6, 1, -1),
				Size = scope:Computed(function(use): UDim2
					local s: number = if props.Share ~= nil then use(props.Share) else 0
					return UDim2.new(s, -12 * s, 0, 3)
				end),
				BackgroundColor3 = Theme.Accent.Top,
				BorderSizePixel = 0,
				Visible = props.Selected,
				ZIndex = Z,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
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
	local compact = PhoneLayout.Compact
	local death = State.Value({ "death" })
	local shards = State.Value({ "account", "dragonShards" })
	local gold = State.Value({ "character", "gold" })
	local vipActive = State.Value({ "vip", "active" })
	local vipState = State.Value({ "account", "vip" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local busy = scope:Value(false)
	local boss = State.Value({ "boss" })
	-- P7: the killer's card, until "Ignore" (a new PvP death shows it again)
	local pvpDeath = State.Value({ "pvpDeath" })
	local ignored = scope:Value(false)
	scope:Observer(pvpDeath):onChange(function()
		local card = Fusion.peek(pvpDeath)
		if card == nil or card.remembered ~= true then
			ignored:set(false)
		end
	end)
	local hasCard = scope:Computed(function(use): boolean
		return use(death) ~= nil and use(pvpDeath) ~= nil and not use(ignored)
	end)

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
	-- the city by itself (only who may be away: `death.deadline`)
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
	-- walka-F: the place picked during the countdown (nil: none yet)
	local chosen = scope:Computed(function(use): string?
		local d = use(death)
		return if d and type(d.chosen) == "string" then d.chosen else nil
	end)
	-- the marked tile: the pick, or the city where it acts by itself
	local pick = scope:Computed(function(use): string?
		local d = use(death)
		return use(chosen) or (if d and d.deadline then "city" else nil)
	end)
	-- walka-F: what "here" really is ("here" | "spawnPoint" | "entrance")
	local place = scope:Computed(function(use): string
		local d = use(death)
		return if d and type(d.place) == "string" then d.place else "here"
	end)
	local recap = scope:Computed(function(use): any
		local d = use(death)
		return if d then d.recap else nil
	end)
	local waiting = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and d.waiting == true
	end)
	-- walka-F: the screen waits for the fall (screenDelay after death)
	local shown = scope:Computed(function(use): boolean
		local d = use(death)
		return d ~= nil and use(now) >= (d.diedAt or 0) + RECAP.screenDelay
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
	-- what is left until the picked place acts: the countdown, then the wait for the city
	local tileShare = scope:Computed(function(use): number
		local d = use(death)
		if use(counting) then
			return use(share)
		end
		local whole = if d and d.deadline then d.deadline - d.respawnAt else 0
		return if whole > 0 then math.clamp(use(untilCity) / whole, 0, 1) else 0
	end)
	-- UI review 2: only the currency a price on the screen asks for
	local asked = scope:Computed(function(use): string
		if use(canSkip) and not use(vipFree) and use(cost) > 0 then
			return "dragon"
		end
		return if use(hereCost) > 0 then "gold" else ""
	end)
	-- walka-F: a party Cleric with Resurrection near the body (his name)
	local cleric = scope:Computed(function(use): string?
		local d = use(death)
		return if d and type(d.cleric) == "string" then d.cleric else nil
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
		if d == nil or not peek(shown) then
			return
		end
		if choice == "here" and peek(goldShort) then
			Sounds.play("error")
			Toast.push(Text.now("death.error.gold"), "error")
			return
		end
		if peek(counting) and peek(chosen) == choice then
			return
		end
		invoke("RespawnChoice", choice)
	end

	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
			-- walka-F: the keys only once the countdown is over (a click picks during it)
			if processed or peek(death) == nil or not peek(shown) or peek(counting) then
				return
			end
			if input.KeyCode == Enum.KeyCode.One or input.KeyCode == Enum.KeyCode.KeypadOne then
				choose("city")
			elseif input.KeyCode == Enum.KeyCode.Two or input.KeyCode == Enum.KeyCode.KeypadTwo then
				choose("here")
			end
		end)
	)

	-- Head: ring, countdown, title, ornament, killer -----------------------------------------------------------
	-- walka-F: the recap's "who" (name, the rank's badge, rank and level; a fall names itself)
	local killerLine = scope:Computed(function(use): string
		local r = use(recap)
		if not r or use(hasCard) then
			return "" -- the killer's card names a player killer itself
		end
		if r.kind == "fall" then
			return `<b>{escape(Text.get(use, "death.cause.fall"))}</b>`
		end
		if r.nameKey == nil and r.name == nil and r.blowKey == nil then
			return ""
		end
		local name = if r.nameKey
			then Text.get(use, r.nameKey)
			elseif r.name then r.name
			else Text.get(use, "death.cause.effect")
		local line = `<b>{escape(name)}</b>`
		-- elites audit 2026-12-15: the one mark of a rank (Logic/Nameplate.badge)
		local star = if r.rank then Nameplate.badge(r.rank) else nil
		if star then
			line ..= ` <font color="{hex(Theme.Brass.Bright)}">{star}</font>`
		end
		local parts: { string } = {}
		if r.rank and r.rank ~= "normal" then
			table.insert(parts, Text.get(use, `death.rank.{r.rank}`))
		end
		if type(r.level) == "number" then
			local level = Text.get(use, "death.whoLevel", { level = r.level })
			if type(r.gap) == "number" and r.gap > 0 then
				level ..= ` (+{r.gap})`
			end
			table.insert(parts, level)
		end
		if #parts > 0 then
			local color = if type(r.gap) == "number" and r.gap > 0 then Theme.Accent.Top else FOOT_TEXT
			line ..= ` <font color="{hex(color)}">· {escape(table.concat(parts, ", "))}</font>`
		end
		return line
	end)
	-- walka-F: the finishing blow and its damage
	local blowText = scope:Computed(function(use): string
		local r = use(recap)
		if not r or r.kind == "fall" or use(hasCard) or use(killerLine) == "" then
			return ""
		end
		local head = if r.blowKey
			then Text.get(use, "death.finisher", { blow = Text.get(use, r.blowKey) })
			else Text.get(use, "death.finisherPlain")
		return `{escape(head)} <font color="{hex(Theme.Iron.Danger)}"><b>{Format.number(r.amount or 0)}</b></font>`
	end)
	local hasHits = scope:Computed(function(use): boolean
		local r = use(recap)
		return r ~= nil and type(r.hits) == "table" and #r.hits > 0
	end)
	-- walka-F: the last blows (newest first) and the tip, behind the footer's (i)
	local hitsText = scope:Computed(function(use): string
		local r = use(recap)
		if not r or type(r.hits) ~= "table" then
			return ""
		end
		local rows: { string } = {}
		if type(r.tip) == "string" and r.tip ~= "" then
			table.insert(rows, Text.get(use, r.tip, r.tipArgs))
		end
		for i = #r.hits, 1, -1 do
			local hit = r.hits[i]
			local who = if hit.k
				then Text.get(use, hit.k)
				elseif hit.n then hit.n
				else Text.get(use, "death.lastHits.unknown")
			table.insert(
				rows,
				Text.get(use, "death.lastHits.row", {
					s = (string.gsub(string.format("%.1f", hit.s or 0), "%.", Text.get(use, "format.decimal"))),
					who = who,
					amount = Format.number(hit.a or 0),
				})
			)
		end
		return table.concat(rows, "\n")
	end)

	local head = scope:New("Frame")({
		Name = "Head",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, HEAD_H),
		BackgroundTransparency = 1,
		ZIndex = Z,
		[Children] = {
			scope:New("UISizeConstraint")({ MaxSize = Vector2.new(CARD_W, math.huge) }),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 2),
			}),
			countdownRing(scope, share),
			label(scope, {
				Name = "Countdown",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, 24),
				Text = scope:Computed(function(use): string
					if use(waiting) then
						return Text.get(use, "death.waiting")
					end
					if use(counting) then
						return Format.time(math.ceil(use(remaining)))
					end
					local d = use(death)
					if d and d.deadline then
						return Text.get(use, "death.autoCity", { time = Format.time(math.ceil(use(untilCity))) })
					end
					return Text.get(use, "death.choose")
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = scope:Computed(function(use): number
					return if use(counting) then Theme.TextSize.Large else Theme.TextSize.Small
				end),
				TextColor3 = Theme.Accent.Top,
			}),
			label(scope, {
				Name = "Title",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 36),
				Text = Text.T(scope, "death.fallen"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Title,
				TextColor3 = Theme.Plain,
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
				Size = UDim2.new(1, 0, 0, 20),
				RichText = true,
				Text = killerLine,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = FOOT_TEXT,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Visible = scope:Computed(function(use): boolean
					return use(killerLine) ~= ""
				end),
			}),
			label(scope, {
				Name = "Blow",
				LayoutOrder = 6,
				Size = UDim2.new(1, 0, 0, 18),
				RichText = true,
				Text = blowText,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = FOOT_TEXT,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Visible = scope:Computed(function(use): boolean
					return use(blowText) ~= ""
				end),
			}),
		},
	})

	-- Plate: cleric, tiles, skip, footer -----------------------------------------------------------------------
	local reviverStrip = scope:New("Frame")({
		Name = "Reviver",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, REVIVER_H),
		BackgroundColor3 = NAVY_MID,
		BackgroundTransparency = 0.1,
		Visible = scope:Computed(function(use): boolean
			return use(cleric) ~= nil
		end),
		ZIndex = Z,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Dark, Thickness = 1 }),
			scope:New("Frame")({
				Name = "Halo",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, 10, 0.5, 0),
				Size = UDim2.fromOffset(26, 26),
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
				Position = UDim2.fromOffset(46, 3),
				Size = UDim2.new(1, -154, 0, 20),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = scope:Computed(function(use): string
					return use(cleric) or ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
			}),
			label(scope, {
				Name = "Near",
				Position = UDim2.fromOffset(46, 22),
				Size = UDim2.new(1, -154, 0, 16),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = Text.T(scope, "death.cleric"),
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = FOOT_TEXT,
			}),
			-- walka-F: "Wait" for the Cleric (DeathWait: no place acts by itself, the auto return moves later)
			Button(scope, {
				Surface = "iron",
				Name = "Wait",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -5, 0.5, 0),
				Size = UDim2.fromOffset(100, 32),
				TextSize = Theme.TextSize.Small,
				Variant = "secondary",
				Disabled = scope:Computed(function(use): boolean
					return use(busy) or use(waiting)
				end),
				Text = Text.T(scope, "death.wait"),
				OnClick = function()
					invoke("DeathWait")
				end,
			}),
		},
	})

	local hereTitle = scope:Computed(function(use): string
		local where = use(place)
		if where == "entrance" then
			-- P1: the party's comebacks left (live while the fight runs)
			local b = use(boss)
			local left = if type(b) == "table" and type(b.returns) == "number" then b.returns else nil
			if left and left > 0 then
				return Text.get(use, "death.backToFight", { n = left })
			end
			return Text.get(use, "death.tile.entrance")
		elseif where == "spawnPoint" then
			return Text.get(use, "death.respawnNearest")
		end
		return Text.get(use, "death.tile.here")
	end)

	local tiles = scope:New("Frame")({
		Name = "Tiles",
		LayoutOrder = 3,
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, if use(compact) then TILE_PHONE else TILE_H)
		end),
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
				-- walka-F: 1 HP only at the paid death spot, full health elsewhere (round 4: on the place's own tile)
				Sub = scope:Computed(function(use): string
					return Text.get(use, "death.tile.full", { sub = Text.get(use, "death.tile.free") })
				end),
				SubShort = false,
				Coin = false,
				Share = tileShare,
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
				Title = hereTitle,
				Sub = scope:Computed(function(use): string
					local price = use(hereCost)
					local sub = if price > 0
						then Text.get(use, "death.tile.gold", { gold = Format.number(price) })
						else Text.get(use, "death.tile.free")
					return Text.get(
						use,
						if use(place) == "here" then "death.tile.one" else "death.tile.full",
						{ sub = sub }
					)
				end),
				SubShort = goldShort,
				Coin = scope:Computed(function(use): boolean
					return use(hereCost) > 0
				end),
				Share = tileShare,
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

	-- the plate's height: its rows on the screen now
	local plateH = scope:Computed(function(use): number
		local h = 2 * PLATE_PAD
			+ WHERE_H
			+ PLATE_ROW
			+ (if use(compact) then TILE_PHONE else TILE_H)
			+ PLATE_ROW
			+ FOOTER_H
		if use(cleric) ~= nil then
			h += REVIVER_H + PLATE_ROW
		end
		if use(canSkip) then
			h += Theme.Size.MinTouch + PLATE_ROW -- "Rise now" or the VIP's free one
		elseif use(counting) and use(moonBlocked) then
			h += HINT_H + PLATE_ROW
		end
		return h
	end)
	local plate = scope:New("Frame")({
		Name = "Plate",
		LayoutOrder = 3,
		Size = scope:Computed(function(use): UDim2
			local h = use(plateH)
			local P = HudZones.DEATH_PHONE
			return if use(compact) then UDim2.new(1 - P.split, -P.gap, 0, h) else UDim2.new(1, 0, 0, h)
		end),
		BackgroundColor3 = Theme.Plain,
		BackgroundTransparency = 0.04,
		BorderSizePixel = 0,
		ZIndex = Z,
		[Children] = {
			scope:New("UISizeConstraint")({ MaxSize = Vector2.new(CARD_W, math.huge) }),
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
				Position = UDim2.fromOffset(16, PLATE_PAD),
				Size = UDim2.new(1, -32, 1, -2 * PLATE_PAD),
				BackgroundTransparency = 1,
				ZIndex = Z,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, PLATE_ROW),
					}),
					reviverStrip,
					label(scope, {
						Name = "Where",
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, WHERE_H),
						-- owner 2026-12-29: a pick made during the countdown is said in words
						Text = scope:Computed(function(use): string
							local picked = use(chosen)
							if not picked then
								return Text.get(use, "death.where")
							end
							return Text.get(use, "death.riseAt", {
								place = if picked == "city" then Text.get(use, "death.tile.city") else use(hereTitle),
							})
						end),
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
						Size = UDim2.new(1, 0, 0, HINT_H),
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
						Size = UDim2.new(1, 0, 0, FOOTER_H),
						BackgroundTransparency = 1,
						ZIndex = Z,
						[Children] = {
							InfoLine.new(scope, {
								Name = "Protection",
								Position = UDim2.fromOffset(0, 0),
								Size = UDim2.new(0.5, 0, 0, 24),
								Text = Text.T(scope, "death.protection"),
								Info = Text.T(scope, "death.protectionNote.info"),
								Surface = "iron",
								TextSize = Theme.TextSize.Caption,
								Color = FOOT_TEXT,
								ZIndex = Z,
							}),
							-- walka-F: the tip and the last blows behind an (i) (instead of what the player owns)
							InfoLine.new(scope, {
								Name = "LastHits",
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.fromScale(1, 0),
								Size = UDim2.new(0.5, 0, 0, 24),
								Visible = hasHits,
								Text = Text.T(scope, "death.lastHits"),
								InfoTitle = Text.T(scope, "death.lastHits"),
								Info = hitsText,
								Surface = "iron",
								TextSize = Theme.TextSize.Caption,
								Color = FOOT_TEXT,
								ZIndex = Z,
							}),
							coinLine(scope, {
								Name = "Owned",
								Visible = scope:Computed(function(use): boolean
									return not use(hasHits) and use(asked) ~= ""
								end),
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.fromScale(1, 0),
								Size = UDim2.new(0.5, 0, 0, 24),
								Align = Enum.HorizontalAlignment.Right,
								Text = scope:Computed(function(use): string
									if use(asked) == "dragon" then
										return Text.get(
											use,
											"death.owned.shards",
											{ shards = Format.number(use(shards) or 0) }
										)
									end
									return Text.get(use, "death.owned.gold", { gold = Format.number(use(gold) or 0) })
								end),
								Currency = asked,
								Color = FOOT_TEXT,
							}),
						},
					}),
				},
			}),
		},
	})

	local DEATH = HudZones.DEATH

	local content = scope:New("Frame")({
		Name = "Content",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		-- phones: 92% of the width, at most DEATH.w; P7: taller by the killer's card
		Size = scope:Computed(function(use): UDim2
			if use(compact) then
				return UDim2.fromOffset(HudZones.DEATH_PHONE.w, HudZones.DEATH_PHONE.h)
			end
			return UDim2.new(DEATH.share, 0, 0, HudZones.deathHeight(use(hasCard)))
		end),
		BackgroundTransparency = 1,
		ZIndex = Z - 1,
		[Children] = {
			scope:New("UISizeConstraint")({
				MaxSize = scope:Computed(function(use): Vector2
					return Vector2.new(if use(compact) then HudZones.DEATH_PHONE.w else DEATH.w, math.huge)
				end),
			}),
			-- inside the layer, DEATH.edge px from its edges, shrinking on a short one
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					local size: Vector2 = use(Scale.HudSize)
					if use(compact) then
						local _, _, _, k = HudZones.deathPhone(size.X, size.Y)
						return k
					end
					return HudZones.deathScale(size.Y, use(hasCard))
				end),
			}),
			scope:New("UIListLayout")({
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(compact) then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical
				end),
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = scope:Computed(function(use): UDim
					return UDim.new(0, if use(compact) then HudZones.DEATH_PHONE.gap else GAP)
				end),
			}),
			-- the head and, after a PvP death, the killer's card: over the plate, on a phone its left column
			scope:New("Frame")({
				Name = "Who",
				LayoutOrder = 1,
				Size = scope:Computed(function(use): UDim2
					local h = HEAD_H + (if use(hasCard) then DEATH.card else 0)
					return UDim2.new(if use(compact) then HudZones.DEATH_PHONE.split else 1, 0, 0, h)
				end),
				BackgroundTransparency = 1,
				ZIndex = Z - 1,
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						Padding = UDim.new(0, GAP),
					}),
					head,
					KillerCard(scope, {
						LayoutOrder = 2,
						Card = pvpDeath,
						Shown = hasCard,
						OnIgnore = function()
							ignored:set(true)
						end,
					}),
				},
			}),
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
	-- walka-F: the grey world and the bell come with the screen (after the fall), and leave with it
	local greyed = false
	scope:Observer(shown):onBind(function()
		local on = peek(shown)
		if on ~= greyed then
			greyed = on
			greyWorld(on)
			if on then
				Sounds.key("ui.death")
			end
		end
	end)
	table.insert(scope, function()
		HudCover.ClearDeath(content)
		if greyed then
			greyWorld(false)
		end
	end)

	-- UI review 2: a phone's layer ends at its notch, top bar and home bar, the world stayed bright beside it: the same
	-- shade over what is left, in a gui of its own over the whole screen. The side strips are as tall as the layer's
	-- shade, so their gradients meet without a seam; above and below it lie flat strips in the gradient's end colour.
	local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
	-- the layer's shade on the screen, as shares of it (offsets are whole pixels: a bright line stayed at the seam)
	local from = scope:Value(Vector2.zero)
	local to = scope:Value(Vector2.zero)
	local function edge(right: boolean): Instance
		return scope:New("Frame")({
			Name = if right then "Right" else "Left",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromScale(if right then use(to).X else 0, use(from).Y)
			end),
			Size = scope:Computed(function(use): UDim2
				local w = if right then 1 - use(to).X else use(from).X
				return UDim2.fromScale(math.max(0, w), math.max(0, use(to).Y - use(from).Y))
			end),
			BackgroundColor3 = Theme.Plain,
			BackgroundTransparency = SHADE,
			BorderSizePixel = 0,
			[Children] = shadeGradient(scope),
		})
	end
	local function strip(bottom: boolean): Instance
		return scope:New("Frame")({
			Name = if bottom then "Bottom" else "Top",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromScale(0, if bottom then use(to).Y else 0)
			end),
			Size = scope:Computed(function(use): UDim2
				local h = if bottom then 1 - use(to).Y else use(from).Y
				return UDim2.fromScale(1, math.max(0, h))
			end),
			BackgroundColor3 = NAVY_SHADE,
			BackgroundTransparency = SHADE,
			BorderSizePixel = 0,
		})
	end
	local shade = scope:New("Frame")({
		Name = "Shade",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = Scale.CoverSize,
		BackgroundColor3 = Theme.Plain,
		BackgroundTransparency = SHADE,
		BorderSizePixel = 0,
		[Children] = shadeGradient(scope),
	}) :: Frame
	local layer: GuiObject
	local edges: ScreenGui
	local function measure()
		if layer and edges then
			local all = edges.AbsoluteSize
			if all.X > 0 and all.Y > 0 then
				local a = shade.AbsolutePosition - edges.AbsolutePosition
				from:set(a / all)
				to:set((a + shade.AbsoluteSize) / all)
			end
		end
	end
	edges = scope:New("ScreenGui")({
		Name = "Vaelthorn_DeathEdges",
		Parent = playerGui,
		DisplayOrder = 1, -- the HUD's (Controllers/UIController)
		IgnoreGuiInset = true,
		ScreenInsets = Enum.ScreenInsets.None,
		ResetOnSpawn = false,
		Enabled = scope:Computed(function(use): boolean
			return use(shown) and use(compact)
		end),
		[Children] = { edge(false), edge(true), strip(false), strip(true) },
	}) :: ScreenGui

	layer = scope:New("Frame")({
		Name = "DeathScreen",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = shown,
		ZIndex = 50,
		[Children] = {
			-- P4: the world dimmed in cold navy, darker at the top and bottom (no red glow)
			shade,
			content,
		},
	}) :: GuiObject
	for _, property in { "AbsolutePosition", "AbsoluteSize" } do
		table.insert(scope, shade:GetPropertyChangedSignal(property):Connect(measure))
	end
	measure()
	scope:Observer(shown):onChange(measure)
	return layer
end

return DeathScreen
