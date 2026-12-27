--!strict
-- Player profile (S15): name, class, level, guild, PvP kills/deaths and duels won/lost, and the equipped
-- items with tooltips (inspect). Opened from the player menu (right click or the "⋯" button by the target).
-- UI review 2 (2026-12-27): two columns: the gear with the framed portrait on the left (always whole, on a phone too),
-- the name, power, numbers and achievements scroll on the right.
-- S123: a 64 px portrait tile with the player's portrait frame (`frame` of the profile) and the class emblem, left of
-- the name and the level / class / title line.
-- S151b, powroty-kronika: the Kronika section (Glory, deeds earned / total, the proudest deeds in their rank's colour
-- with their dates; nothing in progress) and, in the own profile, "All" opening the book. The body scrolls.
-- AUD-postac2 (audyt R01 postac-okno P6; owner 2026-12-15): a profile to compare. Under the name the leading direction,
-- then the character power with its label against the norm of the level and three tiles (damage, armour as "−21%",
-- life; Logic/ProfileCompare), the equipment in the same layout as the own window (Logic/GearSlots: five slots on each
-- side of the class emblem, the backpack under it; the same plain slot glyphs, no skate or kimono any more). Another
-- player's profile has "Compare with me": ▲ / ▼ by each tile (with the own number under it) and on each slot (each item
-- scored for its wearer's class). A player on another server shows his last saved state, "State from 14:20".

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AchData = require(ReplicatedStorage.Shared.Data.Achievements)
local CharacterPower = require(ReplicatedStorage.Shared.Logic.CharacterPower)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local GearSlots = require(ReplicatedStorage.Shared.Logic.GearSlots)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local PathData = require(ReplicatedStorage.Shared.Data.Paths)
local ProfileCompare = require(ReplicatedStorage.Shared.Logic.ProfileCompare)
local State = require(script.Parent.Parent.State)
local StatInsight = require(ReplicatedStorage.Shared.Logic.StatInsight)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemSlot = require(script.Parent.Parent.Components.ItemSlot)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local PortraitFrame = require(script.Parent.Parent.Components.PortraitFrame)
local SectionLabel = require(script.Parent.Parent.Components.SectionLabel)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local TitleText = require(script.Parent.Parent.TitleText)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local TILE = 64
local SLOT = 53
local SLOT_GAP = 9 -- the rarity frames stand apart
local DOLL_MIDDLE = 120 -- the portrait (class emblem in the player's frame) between the two slot columns
local DOLL_WIDTH = 2 * SLOT + 2 * SLOT_GAP + DOLL_MIDDLE
local DOLL_HEIGHT = GearSlots.ROWS * SLOT + (GearSlots.ROWS - 1) * SLOT_GAP
local COLUMN_GAP = 16
local POWER_HEIGHT = 64
local CARD_HEIGHT = 62
local CARD_HEIGHT_COMPARE = 80 -- with the own number under the tile's
local TOGGLE_WIDTH = 220

-- The glyph of an empty slot until its picture loads: the plain shapes of the own window (CharacterWindow/Equipment;
-- audit P6: the skate and the kimono are gone).
local GLYPHS: { [string]: string } = {
	necklace = "▽",
	helmet = "∩",
	talisman = "☆",
	weapon = "↑",
	armor = "■",
	offhand = "◊",
	ring1 = "○",
	ring2 = "○",
	gloves = "∏",
	backpack = "▣",
	boots = "∟",
}

-- S151b: what the profile may open.
export type Props = { OpenAchievements: (() -> ())? }

local function num(value: any): number
	return if type(value) == "number" and value == value and value >= 0 then math.floor(value) else 0
end

-- S151b: the achievements section (from the profile's `ach`; nothing when it is missing).
local function achievements(s: Scope, use: Fusion.Use, p: any, order: number, props: Props?): { Instance }
	local ach = p.ach
	if type(ach) ~= "table" then
		return {}
	end
	local out: { Instance } = {}
	local function label(text: string, font: Font, color: Color3, art: string?)
		table.insert(
			out,
			s:New("TextLabel")({
				LayoutOrder = order + #out,
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Body + 8),
				BackgroundTransparency = 1,
				Text = text,
				FontFace = font,
				TextSize = Theme.TextSize.Body,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		)
		if art then
			LeadIcon(s, out[#out], { Key = art, Color = color })
		end
	end
	table.insert(out, SectionLabel(s, { LayoutOrder = order, Text = Text.get(use, "profile.ach") }))
	label(
		Text.get(use, "profile.ach.points", { glory = num(ach.glory), done = num(ach.done), total = num(ach.total) }),
		Theme.Fonts.BodyBold,
		Theme.Paper.Heading
	)
	local any = false
	for _, entry in (if type(ach.show) == "table" then ach.show else {}) :: { any } do
		local def = if type(entry) == "table" and type(entry.id) == "string" then AchData.get(entry.id) else nil
		if def then
			any = true
			local date = if type(entry.at) == "number" then os.date("%d.%m.%Y", entry.at) :: string else ""
			local color = Theme.readable(UiPalette.deedRank[def.rank] or UiPalette.deedRank.bronze, "paper")
			-- the trophy in the rank's colour
			label(
				`{Text.get(use, `ach.{def.id}.name`)}  ·  {date}`,
				Theme.Fonts.BodyMedium,
				color,
				UiArt.hud("menu_achievements")
			)
		end
	end
	if not any then
		label(Text.get(use, "profile.ach.none"), Theme.Fonts.Body, Theme.Paper.TextMuted)
	end
	local open = props and props.OpenAchievements
	if open and p.userId == Players.LocalPlayer.UserId then
		table.insert(
			out,
			Button(s, {
				LayoutOrder = order + #out,
				Size = UDim2.fromOffset(200, Theme.Size.MinTouch),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Text = Text.get(use, "profile.ach.all"),
				OnClick = open,
			})
		)
	end
	return out
end

-- AUD-postac2: what the viewer compares with (his own character, live from State).
type Mine = { power: number, vals: ProfileCompare.Vals, level: number, class: string?, equipment: { [string]: any } }

local function mineNow(use: Fusion.Use, derived: any, character: any): Mine
	local d = use(derived)
	local c = use(character)
	local class = if type(c) == "table" and type(c.class) == "string" then Classes.get(c.class) else nil
	local magic = class ~= nil and class.basicAttack.kind == "magic"
	return {
		power = if type(d) == "table" and type(d.power) == "number" then d.power else 0,
		vals = ProfileCompare.vals(if type(d) == "table" then d.values else nil, magic),
		level = if type(c) == "table" and type(c.level) == "number" then c.level else 1,
		class = if class then class.id else nil,
		equipment = if type(c) == "table" and type(c.equipment) == "table" then c.equipment else {},
	}
end

local function arrowText(arrow: string?): string
	if arrow == "up" then
		return `<font color="{Theme.hex(Theme.Paper.Success)}">▲</font>`
	elseif arrow == "down" then
		return `<font color="{Theme.hex(Theme.Paper.Danger)}">▼</font>`
	end
	return ""
end

local function vals(p: any): ProfileCompare.Vals
	local v = if type(p.vals) == "table" then p.vals else {}
	local function n(x: any): number
		return if type(x) == "number" and x == x then x else 0
	end
	return { atk = n(v.atk), armor = n(v.armor), maxHp = n(v.maxHp), crit = n(v.crit), magic = v.magic == true }
end

-- A tile's number as shown ("1 240", "21%").
local function tileText(id: string, value: number, mark: string): string
	if id == "armor" then
		return `{StatInsight.short(value, mark)}%`
	end
	return StatInsight.whole(value)
end

local function box(s: Scope, name: string, order: number, accent: boolean, size: UDim2, children: { any }): Instance
	return s:New("Frame")({
		Name = name,
		LayoutOrder = order,
		Size = size,
		BackgroundColor3 = Theme.Paper.Sunken,
		BackgroundTransparency = 0.35,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if accent then Theme.Paper.Accent else Theme.Paper.Rule,
				Thickness = if accent then 2 else 1,
			}),
			s:New("UIPadding")({
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
			}),
			children :: any,
		},
	})
end

local function small(s: Scope, props: { [string]: any }): Instance
	local base: { [string]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
		RichText = true,
	}
	for key, value in props do
		base[key] = value
	end
	return s:New("TextLabel")(base)
end

-- P6: the power (label against the norm) and the three tiles; while comparing ▲ / ▼ and the own number.
local function powerCard(s: Scope, use: Fusion.Use, p: any, mine: Mine?, order: number): Instance
	local level = if type(p.level) == "number" then p.level else 1
	local power = if type(p.power) == "number" then p.power else 0
	local mark = Text.get(use, "format.decimal")
	local function you(text: string): string
		return Text.get(use, "profile.you", { value = text })
	end
	local powerBox = box(s, "Power", 1, true, UDim2.new(1, 0, 0, POWER_HEIGHT), {
		small(s, {
			Name = "Title",
			Size = UDim2.new(1, -140, 0, 24),
			Text = Text.get(use, "character.power"),
			FontFace = Theme.Fonts.BodyBold,
			TextColor3 = Theme.Paper.Heading,
		}),
		small(s, {
			Name = "Rating",
			Position = UDim2.fromOffset(0, 26),
			Size = UDim2.new(1, -140, 0, 22),
			Text = if mine
				then you(StatInsight.whole(mine.power))
				else Text.get(use, `character.power.{CharacterPower.rating(power, level)}`, { level = level }),
			TextColor3 = Theme.Paper.TextMuted,
		}),
		small(s, {
			Name = "Value",
			AnchorPoint = Vector2.new(1, 0.5),
			Position = UDim2.fromScale(1, 0.5),
			Size = UDim2.new(0, 140, 1, 0),
			Text = `{StatInsight.whole(power)} {if mine then arrowText(ProfileCompare.arrow(power, mine.power)) else ""}`,
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Title,
			TextColor3 = Theme.Paper.Accent,
			TextXAlignment = Enum.TextXAlignment.Right,
		}),
	})
	local titles: { [string]: string } = {
		damage = "character.card.damage",
		armor = "character.card.defense", -- the same word as in the own window
		life = "character.card.life",
	}
	local theirs = ProfileCompare.tiles(vals(p), level)
	local own = if mine then ProfileCompare.tiles(mine.vals, mine.level) else nil
	local tiles: { Instance } = {}
	for i, tile in theirs do
		local other = if own then own[i] else nil
		table.insert(
			tiles,
			box(s, tile.id, i, false, UDim2.new(), {
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
				small(s, {
					Name = "Title",
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 20),
					Text = Text.get(use, titles[tile.id]),
					TextColor3 = Theme.Paper.Label,
				}),
				small(s, {
					Name = "Value",
					LayoutOrder = 2,
					Size = UDim2.new(1, 0, 0, 30),
					Text = `{tileText(tile.id, tile.value, mark)} {if other
						then arrowText(ProfileCompare.arrow(tile.value, other.value))
						else ""}`,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Large,
					TextColor3 = Theme.Paper.Heading,
				}),
				small(s, {
					Name = "Sub",
					LayoutOrder = 3,
					Size = UDim2.new(1, 0, 0, 18),
					Text = if other then you(tileText(tile.id, other.value, mark)) else "",
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.TextMuted,
				}),
			})
		)
	end
	return s:New("Frame")({
		Name = "PowerCard",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
			powerBox,
			s:New("Frame")({
				Name = "Tiles",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, if mine then CARD_HEIGHT_COMPARE else CARD_HEIGHT),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIGridLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						CellPadding = UDim2.fromOffset(8, 0),
						CellSize = UDim2.new(1 / 3, -6, 1, 0),
					}),
					tiles :: any,
				},
			}),
		},
	})
end

-- P6: the equipment as in the own window (GearSlots: left and right columns, the backpack under the emblem); while
-- comparing ▲ / ▼ at a slot's bottom left.
local function equipment(s: Scope, use: Fusion.Use, p: any, mine: Mine?): Instance
	local class = Classes.get(p.class)
	local gear = if type(p.equipment) == "table" then p.equipment else {}
	local width = DOLL_WIDTH
	local height = DOLL_HEIGHT
	local children: { Instance } = {}
	local function slotAt(slotId: string, x: number, y: number)
		local item = gear[slotId]
		local arrow = if mine then ProfileCompare.slotArrow(item, p.class, mine.equipment[slotId], mine.class) else nil
		table.insert(
			children,
			s:New("Frame")({
				Name = slotId,
				Position = UDim2.fromOffset(x, y),
				Size = UDim2.fromOffset(SLOT, SLOT),
				BackgroundTransparency = 1,
				[Children] = {
					ItemSlot(s, {
						SlotId = `view:profile:{slotId}`,
						Item = item,
						Size = SLOT,
						Placeholder = GLYPHS[slotId],
						-- 2026-12-15 (audyt-spolecznosc P8): the empty slot silhouettes of the character window
						PlaceholderArt = UiArt.slot(slotId),
						EmptyTooltip = Text.get(use, `slot.{slotId}`),
					}),
					small(s, {
						Name = "Compare",
						Visible = arrow ~= nil,
						Position = UDim2.new(0, 2, 1, -20),
						Size = UDim2.fromOffset(18, 18),
						Text = arrowText(arrow),
						FontFace = Theme.Fonts.BodyBold,
						TextStrokeTransparency = 0.4,
						ZIndex = 20,
					}),
				},
			})
		)
	end
	for row, slotId in GearSlots.LEFT do
		slotAt(slotId, 0, (row - 1) * (SLOT + SLOT_GAP))
	end
	for row, slotId in GearSlots.RIGHT do
		slotAt(slotId, width - SLOT, (row - 1) * (SLOT + SLOT_GAP))
	end
	if gear[GearSlots.BOTTOM] ~= nil then
		slotAt(GearSlots.BOTTOM, (width - SLOT) / 2, height - SLOT)
	end
	table.insert(
		children,
		PortraitFrame(s, {
			Name = "Portrait",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromOffset(width / 2, height / 2 - SLOT / 2),
			Size = TILE,
			FrameId = if type(p.frame) == "string" then p.frame else nil,
			-- S135: on the dark portrait tile (PortraitFrame), so readable on iron
			ClassColor = if class then Theme.readable(class.color, "iron") else Theme.Iron.Heading,
			Content = ArtIcon(s, {
				Key = if class then UiArt.classEmblem(class.id) else nil,
				Glyph = if class then class.icon else "",
				GlyphColor = if class then Theme.readable(class.color, "iron") else Theme.Iron.Heading,
				ImageScale = 0.8,
				Size = UDim2.fromScale(1, 1),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Title },
			}),
		})
	)
	return s:New("Frame")({
		Name = "Equipment",
		Position = UDim2.fromOffset(Theme.Stroke.Room, Theme.Stroke.Room),
		Size = UDim2.fromOffset(width, height),
		BackgroundTransparency = 1,
		[Children] = children,
	})
end

local function ProfileWindow(scope: Scope, data: Fusion.Value<any>, props: Props?): Fusion.Child
	-- P6: "Compare with me" (off on every new profile)
	local comparing = scope:Value(false)
	scope:Observer(data):onChange(function()
		comparing:set(false)
	end)
	local derived = State.Value({ "derived" })
	local character = State.Value({ "character" })
	local content = scope:Computed(function(use, s: Scope): Instance?
		local p = use(data)
		if type(p) ~= "table" then
			return s:New("TextLabel")({
				Size = UDim2.new(1, 0, 0, 60),
				BackgroundTransparency = 1,
				Text = Text.get(use, "auction.loading"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.TextMuted,
			})
		end
		local class = Classes.get(p.class)
		local pvp = p.pvp or {}
		local own = p.userId == Players.LocalPlayer.UserId
		local mine: Mine? = if not own and use(comparing) then mineNow(use, derived, character) else nil
		local mark = Text.get(use, "format.decimal") -- "K/D 1,50" in Polish
		local ratio = if (pvp.deaths or 0) > 0
			then (string.gsub(string.format("%.2f", (pvp.kills or 0) / pvp.deaths), "%.", mark))
			else tostring(pvp.kills or 0)
		local function line(order: number, text: string, color: Color3?, size: number?): Instance
			return s:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.new(1, 0, 0, (size or Theme.TextSize.Body) + 10),
				BackgroundTransparency = 1,
				Text = text,
				FontFace = if size then Theme.Fonts.Display else Theme.Fonts.BodyMedium,
				TextSize = size or Theme.TextSize.Body,
				TextColor3 = color or Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		end
		local path = if type(p.dir) == "string" then PathData.get(p.dir) else nil
		local dirText = if path
			then Text.get(use, "profile.dir", { dir = Text.get(use, path.nameKey) })
			else Text.get(use, "profile.dir.none")
		-- a player on another server: his last saved state
		local savedText: string? = nil
		if type(p.at) == "number" then
			local stamp = ProfileCompare.stamp(p.at, Clock.now())
			savedText = if stamp.today
				then Text.get(use, "profile.saved", { time = stamp.time })
				else Text.get(use, "profile.savedDay", { day = stamp.day, time = stamp.time })
		end
		-- UI review 2: the guild and the fights stand under the equipment (a phone has no room there), in neutral
		-- colours; the K/D only once there is one
		local compact = use(PhoneLayout.Compact)
		local function recordLines(order: number): Instance
			local lines: { Instance } = {}
			for i, text in
				{
					Text.get(use, "profile.guild", { guild = p.guild or Text.get(use, "profile.noGuild") }),
					Text.get(
						use,
						if (pvp.deaths or 0) > 0 then "profile.pvp" else "profile.pvp.short",
						{ kills = pvp.kills or 0, deaths = pvp.deaths or 0, ratio = ratio }
					),
					Text.get(use, "profile.duels", { won = pvp.duelsWon or 0, lost = pvp.duelsLost or 0 }),
				}
			do
				table.insert(
					lines,
					small(s, {
						Name = `Record{i}`,
						LayoutOrder = i,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						Text = text,
						TextWrapped = true,
						TextTruncate = Enum.TextTruncate.None,
						RichText = false,
					})
				)
			end
			return s:New("Frame")({
				Name = "Record",
				LayoutOrder = order,
				Position = UDim2.fromOffset(Theme.Stroke.Room, DOLL_HEIGHT + Theme.Padding.Large),
				Size = UDim2.new(if compact then 1 else 0, if compact then 0 else DOLL_WIDTH, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
					lines :: any,
				},
			})
		end
		local details = s:New("ScrollingFrame")({
			Name = "Details",
			Position = UDim2.fromOffset(DOLL_WIDTH + COLUMN_GAP, 0),
			Size = UDim2.new(1, -(DOLL_WIDTH + COLUMN_GAP), 1, 0),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				-- the cards' frame lines are drawn outside them and the scroll clips
				s:New("UIPadding")({
					PaddingRight = UDim.new(0, 6 + Theme.Padding.Small), -- the bar and a gap
					PaddingBottom = UDim.new(0, Theme.Stroke.Room),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				s:New("Frame")({
					LayoutOrder = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						s:New("Frame")({
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							[Children] = {
								s:New("UIListLayout")({
									SortOrder = Enum.SortOrder.LayoutOrder,
								}),
								line(1, p.name, Theme.Paper.Heading, Theme.TextSize.Large),
								line(
									2,
									`{Text.get(use, "hud.level", { level = p.level })}  ·  {if class
										then Text.get(use, class.nameKey)
										else p.class}{if p.title and TitleData.get(p.title)
										then "  ·  « " .. TitleText.get(
											use,
											TitleData.get(p.title) :: any,
											p.titleSeason
										) .. " »"
										else ""}`,
									Theme.Paper.Text
								),
							},
						}),
					},
				}),
				line(2, dirText),
				if savedText then line(3, savedText, Theme.Paper.TextMuted) else nil :: any,
				if own
					then nil
					else Button(s, {
						LayoutOrder = 4,
						Size = UDim2.fromOffset(TOGGLE_WIDTH, Theme.Size.MinTouch),
						Variant = if use(comparing) then "primary" else "secondary",
						TextSize = Theme.TextSize.Small,
						Text = `{if use(comparing) then "✓ " else ""}{Text.get(use, "profile.compare")}`,
						OnClick = function()
							comparing:set(not Fusion.peek(comparing))
						end,
					}) :: any,
				powerCard(s, use, p, mine, 5),
				if compact then recordLines(7) else nil :: any,
				achievements(s, use, p, 10, props) :: any,
			},
		})
		return s:New("Frame")({
			Name = "Profile",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = { equipment(s, use, p, mine), details, if compact then nil else recordLines(1) :: any },
		})
	end)
	return content :: any
end

return ProfileWindow
