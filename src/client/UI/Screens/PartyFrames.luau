--!strict
-- Party member frames (DESIGN §17, left side under the portrait): name, class glyph, level, HP and mana,
-- leader crown. Clicking a frame targets the member (heals).
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): on a phone the party is one item of the stack
-- ("party", UI/HudSlots, Logic/PhoneHud). Final UI review 2026-11-10 (a service window with its backpack left the rows'
-- left 112 px in sight): the rows step out of sight while an open window covers them (UI/HudCover.bind).
-- audyt-spolecznosc 2026-12-15 (druzyna P2, P5; Logic/PartyView):
--   PC: a frame says how the member stands now: the status at the right of the name line ("nie żyje" red, "daleko"
--   past the kill range or on another map, "rozłączony m:ss" while the place is kept), a grey edge past the Cleric's
--   heal range, the frame dimmed when far or away; under the bars a row of the member's effect icons (Hud/EffectIcons,
--   their buffs incl. the class auras, and debuffs) while their character is streamed in.
--   Phone (owner's answer: "4 kafelki 2x2"): the four others as 2 x 2 touch tiles (PhoneHud.PARTY_TILE): the class
--   sign (a skull when dead), HP and a thin mana line, dimmed when far or away, a grey edge past the heal range.
-- Cleric A (package G1, Soothing Hand; re-added in G2 after the rewrite): with the reliefHeal hook a living member below
-- HEALER.reliefBelow % gets a red veil breathing over the HP bar (a phone's tile: over the tile),
-- Logic/HealerTrunk.dying (an engine tween per frame, cancelled with the frame's scope).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local EffectIcons = require(script.Parent.Hud.EffectIcons)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HealerTrunk = require(ReplicatedStorage.Shared.Logic.HealerTrunk)
local HudCover = require(script.Parent.Parent.HudCover)
local HudSlots = require(script.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local PartyView = require(ReplicatedStorage.Shared.Logic.PartyView)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local PathBadge = require(script.Parent.Parent.Components.PathBadge)
local SkillInfo = require(script.Parent.Parent.SkillInfo)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local WIDTH = 260
local HEIGHT = 58
local ICON = 14 -- the effect icons under the bars
-- a phone's 2 x 2 tiles (Logic/PhoneHud)
local TILES = PhoneHud.PARTY_TILES
local TILE = PhoneHud.PARTY_TILE
local STRIP = PhoneHud.PARTY_WIDTH
local STRIP_H = PhoneHud.PARTY_HEIGHT

local LEADER_ART = UiArt.hud("party_leader") -- S119
local DEAD_ART = UiArt.hud("dead")
local GREY = Theme.Iron.TextMuted -- out of range / away (no colour literal: S136 G2)

-- One row of the list: an online member or a kept place (P5).
type Row = { member: any, away: boolean }

local PULSE_PEAK = 0.35 -- G1: transparency of the red veil at the top of a breath

-- G1 (Soothing Hand): a red veil over its parent that breathes while `on` (the tween ends with the frame's scope).
local function dyingVeil(s: Scope, on: boolean): Instance?
	if not on then
		return nil
	end
	local veil = s:New("Frame")({
		Name = "Dying",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Danger,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ZIndex = 2,
		[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
	})
	local breath = TweenService:Create(veil, Theme.Anim.BarPulse, { BackgroundTransparency = PULSE_PEAK })
	breath:Play()
	table.insert(s, function()
		breath:Cancel()
	end)
	return veil
end

-- G1: does this row pulse? Only with the local character's reliefHeal hook, a living, present member below the line.
local function dying(watch: boolean, row: Row, status: string): boolean
	return watch and not row.away and HealerTrunk.dying(row.member.hp, row.member.maxHp, status == "dead")
end

local function clockText(seconds: number): string
	return string.format("%d:%02d", seconds // 60, seconds % 60)
end

local function PartyFrames(scope: Scope, onSelect: (userId: number) -> ()): Instance
	local party = State.Value({ "party" })
	local myMap = State.Value({ "character", "location", "map" })
	local me = Players.LocalPlayer
	-- G1: the local character has Soothing Hand (the hook as the server counts it)
	local relief = scope:Computed(function(use): boolean
		return (SkillInfo.hooks(use)[HealerTrunk.HOOKS.relief] or 0) > 0
	end)
	-- ticks once a second for the countdown of a kept place
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(1)
			local p = Fusion.peek(party)
			if type(p) == "table" and type(p.away) == "table" and #p.away > 0 then
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)

	local function rowsOf(p: any): { Row }
		local rows: { Row } = {}
		for _, member in p.members do
			if member.id ~= me.UserId then
				table.insert(rows, { member = member, away = false })
			end
		end
		for _, member in (if type(p.away) == "table" then p.away else {}) :: { any } do
			table.insert(rows, { member = member, away = true })
		end
		return rows
	end

	local function myPlace(use: Fusion.Use): PartyView.Place
		local root = me.Character and me.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		return {
			map = use(myMap),
			x = if root then root.Position.X else nil,
			z = if root then root.Position.Z else nil,
		}
	end

	-- a phone: the 2 x 2 tiles
	local tiles = scope:Computed(function(use, s: Scope): { Instance }
		local p = use(party)
		if type(p) ~= "table" or not use(PhoneLayout.Compact) then
			return {}
		end
		local place = myPlace(use)
		local watch = use(relief)
		local list = {}
		for i, row in rowsOf(p) do
			if i > TILES then
				break
			end
			local member = row.member
			local status = PartyView.status(place, member, row.away)
			local class = Classes.get(member.class)
			local dim = status == "far" or status == "away"
			local hpRatio = if row.away then 0 else math.clamp(member.hp / math.max(1, member.maxHp), 0, 1)
			local manaRatio = if row.away then 0 else math.clamp(member.mana / math.max(1, member.maxMana), 0, 1)
			table.insert(
				list,
				s:New("TextButton")({
					Name = member.name,
					LayoutOrder = i,
					BackgroundColor3 = Theme.Iron.Surface,
					BackgroundTransparency = if dim then 0.6 else Theme.HudAlpha,
					AutoButtonColor = not row.away,
					Text = if status == "dead" then "☠" elseif class then class.icon else "◆",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextTransparency = if dim then 0.5 else 0,
					TextColor3 = if status == "dead"
						then Theme.Iron.Danger
						elseif class then Theme.tint(class.color)
						else Theme.Iron.Text,
					[OnEvent("Activated")] = function()
						if not row.away then
							onSelect(member.id)
						end
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = if status == "dead"
								then Theme.Iron.Danger
								elseif member.id == p.leader then Theme.Brass.Bright
								elseif status ~= "near" then GREY
								else Theme.Brass.Line,
							Thickness = Theme.Stroke.Thin,
						}),
						s:New("Frame")({
							Name = "Hp",
							AnchorPoint = Vector2.new(0, 1),
							Position = UDim2.new(0, 4, 1, -6),
							Size = UDim2.new(hpRatio, -8 * hpRatio, 0, 4),
							BackgroundColor3 = Theme.Resource.Hp,
							BorderSizePixel = 0,
						}),
						s:New("Frame")({
							Name = "Mana",
							AnchorPoint = Vector2.new(0, 1),
							Position = UDim2.new(0, 4, 1, -3),
							Size = UDim2.new(manaRatio, -8 * manaRatio, 0, 2),
							BackgroundColor3 = Theme.Resource.Mana,
							BorderSizePixel = 0,
						}),
						dyingVeil(s, dying(watch, row, status)) :: any,
					},
				})
			)
		end
		return list
	end)

	-- PC and a tablet: the frames
	local frames = scope:Computed(function(use, s: Scope): { Instance }
		local p = use(party)
		local list = {}
		if type(p) ~= "table" or use(PhoneLayout.Compact) then
			return list
		end
		local place = myPlace(use)
		local leaderArt = UiArtState.ready(use, LEADER_ART)
		local deadArt = UiArtState.ready(use, DEAD_ART)
		local watch = use(relief)
		for order, row in rowsOf(p) do
			local member = row.member
			local status = PartyView.status(place, member, row.away)
			local class = Classes.get(member.class)
			local dim = status == "far" or status == "away"
			local hpRatio = if row.away then 0 else math.clamp(member.hp / math.max(1, member.maxHp), 0, 1)
			local manaRatio = if row.away then 0 else math.clamp(member.mana / math.max(1, member.maxMana), 0, 1)
			local statusText = if status == "dead"
				then (if deadArt then "" else "☠ ") .. Text.get(use, "party.status.dead")
				elseif status == "away" then Text.get(use, "party.status.away", {
					time = clockText(PartyView.awayLeft(member.back, use(now))),
				})
				elseif status == "far" then Text.get(use, "party.far")
				else ""
			local player = if row.away then nil else Players:GetPlayerByUserId(member.id)
			table.insert(
				list,
				s:New("TextButton")({
					Name = member.name,
					LayoutOrder = order,
					Size = UDim2.fromOffset(WIDTH, HEIGHT),
					BackgroundColor3 = Theme.Iron.Surface,
					BackgroundTransparency = if dim then 0.55 else Theme.HudAlpha,
					AutoButtonColor = not row.away,
					Text = "",
					[OnEvent("Activated")] = function()
						if not row.away then
							onSelect(member.id)
						end
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = if status == "dead"
								then Theme.Iron.Danger
								elseif member.id == p.leader then Theme.Brass.Bright
								elseif status ~= "near" then GREY
								else Theme.Brass.Line,
							Thickness = Theme.Stroke.Thin,
						}),
						-- S119: class emblem once loaded (glyph otherwise).
						ArtIcon(s, {
							Key = if class then UiArt.classEmblem(class.id) else nil,
							Glyph = if class then class.icon else "?",
							GlyphColor = Theme.Brass.Bright,
							Position = UDim2.fromOffset(6, 6),
							Size = UDim2.fromOffset(28, 28),
							Transparency = if dim then 0.5 else 0,
							Label = { TextScaled = true, FontFace = Theme.Fonts.BodyBold },
						}),
						PathBadge.new(s, use, member.path, 14, UDim2.fromOffset(22, 22)) :: any,
						-- S119: leader crown and death skull as badges on the class emblem once loaded
						if member.id == p.leader and leaderArt
							then ArtIcon.Image(s, {
								Key = LEADER_ART,
								Tint = Theme.Brass.Bright,
								Size = UDim2.fromOffset(14, 14),
								Position = UDim2.fromOffset(2, 2),
								ZIndex = 3,
							}) :: any
							else nil,
						if status == "dead" and deadArt
							then ArtIcon.Image(s, {
								Key = DEAD_ART,
								Tint = Theme.Iron.Danger,
								Size = UDim2.fromOffset(22, 22),
								Position = UDim2.fromOffset(9, 9),
								ZIndex = 3,
							}) :: any
							else nil,
						s:New("TextLabel")({
							Name = "Name",
							Position = UDim2.fromOffset(40, 3),
							Size = UDim2.new(1, -(46 + 84), 0, 18),
							BackgroundTransparency = 1,
							Text = `{if member.id == p.leader and not leaderArt then "👑 " else ""}{member.name} · {member.level}`,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if status == "dead" then Theme.Iron.Danger else Theme.Iron.Text,
							TextTransparency = if dim then 0.35 else 0,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						s:New("TextLabel")({
							Name = "Status",
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.new(1, -6, 0, 3),
							Size = UDim2.fromOffset(84, 18),
							BackgroundTransparency = 1,
							Text = statusText,
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = if status == "dead" then Theme.Iron.Danger else Theme.Iron.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Right,
							TextTruncate = Enum.TextTruncate.AtEnd,
						}),
						s:New("Frame")({
							Position = UDim2.fromOffset(40, 23),
							Size = UDim2.new(1, -48, 0, 9),
							BackgroundColor3 = Theme.Iron.Sunken,
							[Children] = {
								s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
								s:New("Frame")({
									Size = UDim2.fromScale(hpRatio, 1),
									BackgroundColor3 = Theme.Resource.Hp,
									[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
								}),
								dyingVeil(s, dying(watch, row, status)) :: any,
							},
						}),
						s:New("Frame")({
							Position = UDim2.fromOffset(40, 35),
							Size = UDim2.new(1, -48, 0, 4),
							BackgroundColor3 = Theme.Iron.Sunken,
							[Children] = {
								s:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
								s:New("Frame")({
									Size = UDim2.fromScale(manaRatio, 1),
									BackgroundColor3 = Theme.Resource.Mana,
									[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
								}),
							},
						}),
						-- P2: the member's buffs (the class auras too) and debuffs, while streamed in
						if player and not dim
							then EffectIcons(s, {
								Model = player.Character,
								Position = UDim2.fromOffset(40, 41),
								Size = ICON,
								Max = 6,
								Caption = false,
							}) :: any
							else nil,
					},
				})
			)
		end
		return list
	end)

	-- package A: a phone's tiles are an item of the stack (two tiles tall, the first row its line)
	local others = PhoneLayout.Others
	local slot = HudSlots.join(
		scope,
		"party",
		scope:Computed(function(use): HudSlots.Box
			return { shown = use(PhoneLayout.Compact) and use(others) > 0, w = STRIP, h = STRIP_H, line = TILE }
		end)
	)
	local stripAt = HudSlots.position(scope, slot)
	local root = scope:New("Frame")({
		Name = "PartyFrames",
		Position = PhoneLayout.Pick(
			scope,
			stripAt,
			-- UI plan phase 4: where Logic/HudStack's touch column makes room for them, under the portrait's effects
			UDim2.fromOffset(HudStack.MARGIN, HudStack.PARTY_TOP)
		),
		Size = PhoneLayout.Pick(scope, UDim2.fromOffset(STRIP, STRIP_H), UDim2.fromOffset(WIDTH, 4 * (HEIGHT + 6))),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Tiles",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = PhoneLayout.Compact,
				[Children] = {
					scope:New("UIGridLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						CellSize = UDim2.fromOffset(TILE, TILE),
						CellPadding = UDim2.fromOffset(PhoneHud.PARTY_GAP, PhoneHud.PARTY_GAP),
						FillDirectionMaxCells = PhoneHud.PARTY_COLS,
					}),
					tiles :: any,
				},
			}),
			scope:New("Frame")({
				Name = "Frames",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return not use(PhoneLayout.Compact)
				end),
				[Children] = {
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						FillDirection = Enum.FillDirection.Vertical,
						Padding = UDim.new(0, 6),
					}),
					frames :: any,
				},
			}),
		},
	}) :: Frame
	HudCover.bind(
		scope,
		root,
		scope:Computed(function(use): boolean
			return not use(PhoneLayout.Compact) or use(slot) ~= nil
		end)
	)
	return root
end

return PartyFrames
