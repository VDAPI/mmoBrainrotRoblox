--!strict
-- One quest card for every kind of quest (owner 2026-12-07: "w questach każdy rodzaj questu inny interfejs, opisy i
-- wgle wszystko nieczytelne"). The journal's tabs (story, side, boss, hunting, daily, weekly), the contract board and
-- the NPC's quest conversation draw a quest with the same parts, in this order:
--
--   [CATEGORY]  Title ............................ (i) status
--   one short line of what to do now (the open step, or "Return to: <NPC>" once done)
--   ✓ / ⚔ objective name ................................ 3/8   (a checklist, the count in its own column)
--   quest item pictures (QuestItemIcons, only with pictures)
--   rewards as one compact icon row (QuestRewards)
--   where: "From: <NPC>" and "◎ Map" (shows the target on the world map), then the card's own buttons
--   Story ›  (the long story text, folded; Components/Details)
--
-- Built inside the Computed that draws the quest (it passes its `use`). Every part is optional, so a daily contract
-- (one objective, no story) and a story quest (several objectives, pages of story) share the look. `Plain` draws the
-- parts without the card's background (the NPC conversation puts them under its own page). Sizes, fonts and colours
-- come from Theme only (UI-ZASADY §8).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Button = require(script.Parent.Button)
local Details = require(script.Parent.Details)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.InfoTip)
local LeadIcon = require(script.Parent.LeadIcon)
local QuestItemIcons = require(script.Parent.QuestItemIcons)
local QuestRewards = require(script.Parent.QuestRewards)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Tone = string -- "text" | "muted" | "success" | "heading" (a plain string: literals widen in tables)

export type Spec = {
	Id: string, -- unique per card (the reward slots' ids, the story fold's remembered state)
	Category: string?, -- Quests.CATEGORIES id: the tag reads quest.tab.<category>
	Tag: string?, -- or a tag's own (resolved) text
	Title: string, -- resolved
	TitleTone: Tone?,
	Status: string?, -- a short state at the title's right ("Ready", "✓ Collected", "Lv 12"), resolved
	StatusTone: Tone?,
	Info: string?, -- rules behind an (i) at the title
	Summary: string?, -- the one line of what to do; nil: from Rows (the open step / "Return to"), "" for none
	SummaryTone: Tone?,
	Rows: QuestRows.List?, -- the objectives' checklist (QuestText.rows)
	Objectives: { Quests.Objective }?, -- the quest item pictures
	Reward: Quests.Reward?,
	RewardLabel: string?, -- Q-dziennik: a caption over the rewards ("NAGRODA"), resolved
	Where: string?, -- where to go or whom to see, resolved ("From: <NPC>")
	OnMap: (() -> ())?, -- "◎ Map": the target on the world map
	OnGoTo: (() -> ())?, -- audit R01 P2 (2026-12-15): "Idź do", the walk there (before "◎ Map")
	Actions: { Instance }?, -- the card's own buttons (sized with QuestCard.buttonHeight)
	Story: string?, -- the long story text, folded under "Story ›"
	StoryExtra: { Instance }?, -- more inside the fold ("Recall the conversation")
	Muted: boolean?, -- a finished or waiting quest: a lighter card
	Plain: boolean?, -- no card background or padding
	NoHead: boolean?, -- without the tag and title row (the NPC conversation shows them in its own header)
	LayoutOrder: number?,
}

local QuestCard = {}

-- The checklist row's height, its mark's cell and the reward slots (UI-ZASADY §7: lists, 8 between elements).
QuestCard.ROW = 26
QuestCard.MARK = 22
QuestCard.SLOT = 34
QuestCard.PAD = 12
QuestCard.GAP = 6

-- A small button's height: a whole touch target on touch, ButtonHeightSmall on PC (review 2026-11-11).
function QuestCard.buttonHeight(use: Fusion.Use): number
	return if use(Device.Touch) == true then Theme.Size.MinTouch else Theme.Size.ButtonHeightSmall
end

local function toneColor(tone: Tone?, fallback: Color3): Color3
	if tone == "muted" then
		return Theme.Paper.TextMuted
	elseif tone == "success" then
		return Theme.Paper.Success
	elseif tone == "heading" then
		return Theme.Paper.Heading
	elseif tone == "text" then
		return Theme.Paper.Text
	end
	return fallback
end

-- The picture of an objective's kind in the checklist (a finished one shows "✓"); a kind that is not here keeps the
-- plain mark (UI plan 2026-12-24: no default emoji).
local ART: { [string]: string } = {
	kill = UiArt.hudIcon("hunt"),
	miniboss = UiArt.hudIcon("hunt"),
	packLeader = UiArt.hudIcon("hunt"),
	defend = UiArt.hudIcon("sk_shield"),
	boss = UiArt.hudIcon("md_boss"),
	mechanic = UiArt.hudIcon("md_boss"),
	duel = UiArt.hudIcon("pvp"),
	event = UiArt.hudIcon("md_event"),
	collect = UiArt.hudIcon("inventory"),
	loot = UiArt.hudIcon("inventory"),
	equip = UiArt.hudIcon("inventory"),
	deliver = UiArt.hudIcon("parcel"),
	handin = UiArt.hudIcon("parcel"),
	gather = UiArt.hudIcon("herb"),
	fish = UiArt.hudIcon("fishing"),
	talk = UiArt.hudIcon("npc"),
	reach = UiArt.hudIcon("guide"),
	track = UiArt.hudIcon("walk"),
	escort = UiArt.hudIcon("cue_together"),
	upgrade = UiArt.hudIcon("upgrade"),
	dismantle = UiArt.hudIcon("craft"),
	learn = UiArt.hudIcon("skills"),
	level = UiArt.hudIcon("star"),
	stats = UiArt.hudIcon("stats"),
	potion = UiArt.hudIcon("it_potion_hp"),
}
-- The plain glyph while its sheet is not there.
local GLYPHS: { [string]: string } = {
	kill = "▲",
	boss = "▲",
	duel = "▲",
	event = "▲",
	collect = "◆",
	deliver = "◆",
	loot = "◆",
	handin = "◆",
	gather = "❖",
	fish = "❖",
	talk = "→",
	reach = "→",
	escort = "→",
}
function QuestCard.glyph(objective: Quests.Objective?): string
	return if objective then GLYPHS[objective.type] or QuestRows.OPEN_MARK else QuestRows.OPEN_MARK
end

function QuestCard.art(objective: Quests.Objective?): string?
	return if objective then ART[objective.type] else nil
end

-- One line of text in the card's look (one line cut at the end, or wrapped when `wrap`).
local function line(
	s: Scope,
	order: number,
	text: string,
	font: Font,
	size: number,
	color: Color3,
	wrap: boolean?
): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = if wrap then UDim2.fromScale(1, 0) else UDim2.new(1, 0, 0, size + 6),
		AutomaticSize = if wrap then Enum.AutomaticSize.Y else Enum.AutomaticSize.None,
		BackgroundTransparency = 1,
		RichText = true,
		TextWrapped = wrap == true,
		TextTruncate = if wrap then Enum.TextTruncate.None else Enum.TextTruncate.AtEnd,
		Text = text,
		FontFace = font,
		TextSize = size,
		TextColor3 = color,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- The category tag: a small upper-case label on a sunken chip ("GŁÓWNE", "DZIENNE").
function QuestCard.tag(s: Scope, text: string, order: number?): Instance
	return s:New("TextLabel")({
		Name = "Tag",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, Theme.TextSize.Caption + 8),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Paper.Sunken,
		Text = TextCase.upper(text),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Paper.Label,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = 1, Transparency = 0.5 }),
			s:New("UIPadding")({ PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 6) }),
		},
	})
end

-- One objective of the checklist: its mark (✓ green when done, else the kind's glyph), the name without the count
-- (wrapped, never cut) and the count in a column of its own at the right.
function QuestCard.objectiveRow(s: Scope, row: QuestRows.Row, order: number, current: boolean?): Instance
	local color = if row.done then Theme.Paper.Success else Theme.Paper.Text
	local count = if row.need > 1 or string.find(row.text, `{row.have}/{row.need}`, 1, true)
		then `{row.have}/{row.need}`
		else ""
	local name = if count ~= "" then QuestRows.withoutCount(row.text, row.have, row.need) else row.text
	local countWidth = if count ~= "" then 64 else 0
	return s:New("Frame")({
		Name = "Objective",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			ArtIcon(s, {
				Name = "Mark",
				Key = if row.done then nil else QuestCard.art(row.objective),
				Glyph = if row.done then QuestRows.DONE_MARK else QuestCard.glyph(row.objective),
				GlyphColor = if row.done
					then Theme.Paper.Success
					elseif current then Theme.Paper.Heading
					else Theme.Paper.TextMuted,
				Size = UDim2.fromOffset(QuestCard.MARK, QuestCard.ROW),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
			}) :: any,
			s:New("TextLabel")({
				Name = "Name",
				Position = UDim2.fromOffset(QuestCard.MARK + 4, 0),
				Size = UDim2.new(1, -(QuestCard.MARK + 4 + countWidth), 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				TextWrapped = true,
				Text = name,
				FontFace = if current then Theme.Fonts.BodyBold else Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = s:New("UIPadding")({ PaddingTop = UDim.new(0, 3), PaddingBottom = UDim.new(0, 3) }),
			}),
			if count ~= ""
				then s:New("TextLabel")({
					Name = "Count",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromOffset(countWidth, QuestCard.ROW),
					BackgroundTransparency = 1,
					Text = count,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = color,
					TextXAlignment = Enum.TextXAlignment.Right,
				}) :: any
				else nil,
		},
	})
end

-- The checklist of a quest's objectives (every objective stays; the open step in bold).
function QuestCard.checklist(s: Scope, list: QuestRows.List, order: number?): Instance
	local rows: { Instance } = {}
	for i, row in list.rows do
		table.insert(rows, QuestCard.objectiveRow(s, row, i, list.current == row.index and #list.rows > 1))
	end
	return s:New("Frame")({
		Name = "Checklist",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
			rows :: any,
		},
	})
end

-- The one line of what to do: "Return to: <NPC>" once every objective is done, else the open step when the quest has
-- several (a single objective is its own line in the checklist).
local function summaryOf(list: QuestRows.List?, returnTo: string): (string, Tone)
	if not list then
		return "", "text"
	end
	if list.complete then
		return if returnTo ~= "" then `{QuestRows.DONE_MARK} {returnTo}` else "", "success"
	end
	if #list.rows > 1 and list.current then
		local row = list.rows[list.current]
		return `› {QuestRows.withoutCount(row.text, row.have, row.need)}`, "heading"
	end
	return "", "text"
end

-- Q-dziennik (audit R01 dziennik.md): the colour of a quest kind (SPOJNE §3: the story gold, side and boss quests
-- amber, the repeatable ones blue; green only for "ready to hand in", which the row's line carries).
function QuestCard.kindColor(kind: string?): Color3
	if kind == "main" then
		return Theme.Mark.Story
	elseif kind == "side" or kind == "boss" then
		return Theme.Mark.Side
	end
	return Theme.Mark.Repeat
end

-- A small upper-case caption ("TERAZ", "NAGRODA", a chapter over the title).
function QuestCard.caption(s: Scope, text: string, color: Color3?, order: number?): Instance
	return s:New("TextLabel")({
		Name = "Caption",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, Theme.TextSize.Caption + 6),
		BackgroundTransparency = 1,
		Text = TextCase.upper(text),
		TextTruncate = Enum.TextTruncate.AtEnd,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = color or Theme.Paper.Label,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- The journal's list row height (audit: 54 on PC, 56 on touch: a whole touch target with room for two lines).
function QuestCard.rowHeight(use: Fusion.Use): number
	return if use(Device.Touch) == true then 56 else 54
end

export type RowSpec = {
	Title: string, -- resolved
	Line: string?, -- the second line: the "Now" step, "Return to: <NPC>", where to take it
	LineTone: Tone?,
	Kind: string?, -- the stripe's colour (QuestCard.kindColor)
	Progress: string?, -- the count at the right ("9/15", "Lv 24")
	Place: Fusion.UsedAs<string>?, -- under the count: the land and distance ("Łąki 120 m")
	Mark: string?, -- the picture before the title: "led" | "milestone"
	Selected: Fusion.UsedAs<boolean>?,
	Muted: boolean?, -- on offer or not yet available
	OnClick: () -> (),
	Height: number,
	LayoutOrder: number?,
}

-- A row's mark: the quest the guide leads to, a contract that pays with an item.
local ROW_MARK: { [string]: { art: string, glyph: string } } = {
	led = { art = UiArt.hudIcon("guide"), glyph = "◎" },
	milestone = { art = UiArt.hudIcon("gift"), glyph = "◆" },
}

-- Q-dziennik: one quest on one row of the journal's list (the whole card is the details panel): the kind's stripe,
-- the title and one line under it, the count and the place at the right; the selected row has the brass frame.
function QuestCard.row(s: Scope, spec: RowSpec): Instance
	local hovered = s:Value(false)
	local selected = s:Computed(function(use): boolean
		return use(spec.Selected or false) == true
	end)
	local right = 118
	local hasRight = (spec.Progress ~= nil and spec.Progress ~= "") or spec.Place ~= nil
	local mark = if spec.Mark then ROW_MARK[spec.Mark] else nil
	return s:New("TextButton")({
		Name = "QuestRow",
		LayoutOrder = spec.LayoutOrder,
		Size = UDim2.new(1, 0, 0, spec.Height),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = s:Computed(function(use): Color3
			return if use(selected)
				then Theme.Paper.Selected
				elseif use(hovered) then Theme.Paper.Hover
				else Theme.Paper.Sunken
		end),
		BackgroundTransparency = if spec.Muted then 0.35 else 0,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			spec.OnClick()
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = s:Computed(function(use): Color3
					return if use(selected) then Theme.Brass.Frame else Theme.Wood.Seam
				end),
				Thickness = s:Computed(function(use): number
					return if use(selected) then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
			}),
			s:New("Frame")({
				Name = "Stripe",
				Size = UDim2.new(0, 4, 1, 0),
				BackgroundColor3 = QuestCard.kindColor(spec.Kind),
				BackgroundTransparency = if spec.Muted then 0.5 else 0,
				BorderSizePixel = 0,
			}),
			LeadIcon(
				s,
				s:New("TextLabel")({
					Name = "Title",
					Position = UDim2.fromOffset(QuestCard.PAD + 2, 5),
					Size = UDim2.new(
						1,
						-(QuestCard.PAD + 8 + (if hasRight then right else 0)),
						0,
						Theme.TextSize.Body + 2
					),
					BackgroundTransparency = 1,
					Text = spec.Title,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = if spec.Muted then Theme.Paper.TextMuted else Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				{ Key = if mark then mark.art else nil, Glyph = if mark then mark.glyph else nil }
			),
			if spec.Line and spec.Line ~= ""
				then s:New("TextLabel")({
						Name = "Line",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.new(0, QuestCard.PAD + 2, 1, -5),
						-- the count is on the row above: only a place takes room beside the line
						Size = UDim2.new(
							1,
							-(QuestCard.PAD + 8 + (if spec.Place then right else 0)),
							0,
							Theme.TextSize.Small + 2
						),
						BackgroundTransparency = 1,
						Text = spec.Line,
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = toneColor(spec.LineTone, Theme.Paper.TextMuted),
						TextXAlignment = Enum.TextXAlignment.Left,
					}) :: any
				else nil,
			if spec.Progress and spec.Progress ~= ""
				then s:New("TextLabel")({
					Name = "Progress",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -10, 0, 5),
					Size = UDim2.fromOffset(right - 10, Theme.TextSize.Body + 2),
					BackgroundTransparency = 1,
					Text = spec.Progress,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = if spec.LineTone == "success" then Theme.Paper.Success else Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Right,
				}) :: any
				else nil,
			if spec.Place
				then s:New("TextLabel")({
						Name = "Place",
						AnchorPoint = Vector2.new(1, 1),
						Position = UDim2.new(1, -10, 1, -5),
						-- all the room a short line leaves ("Do ubicia: 13" beside "Wiedźmie Moczary")
						Size = s:Computed(function(use): UDim2
							local line =
								TextMeasure.width(use, spec.Line or "", Theme.Fonts.BodyMedium, Theme.TextSize.Small)
							return UDim2.new(1, -(QuestCard.PAD + 24 + line), 0, Theme.TextSize.Small + 2)
						end),
						[Children] = s:New("UISizeConstraint")({ MinSize = Vector2.new(right - 10, 0) }),
						BackgroundTransparency = 1,
						Text = spec.Place,
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Right,
					}) :: any
				else nil,
		},
	})
end

export type NowSpec = {
	Caption: string, -- "TERAZ" / "DO ODDANIA", resolved
	Text: string, -- the goal line (QuestText.goalLine) or "Return to: <NPC>"
	Where: Fusion.UsedAs<string>?, -- "Mroczny Bór · 340 m na północny zachód"
	Kind: string?,
	Ready: boolean?,
	LayoutOrder: number?,
}

-- Q-dziennik: the details panel's "TERAZ" block: one step in large type and where it is, on a sunken board with the
-- kind's bar at the left (green when ready to hand in).
function QuestCard.nowBox(s: Scope, spec: NowSpec): Instance
	local color = if spec.Ready then Theme.Paper.Success else QuestCard.kindColor(spec.Kind)
	return s:New("Frame")({
		Name = "Now",
		LayoutOrder = spec.LayoutOrder,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("Frame")({
				Name = "Bar",
				Size = UDim2.new(0, 4, 1, 0),
				BackgroundColor3 = color,
				BorderSizePixel = 0,
			}),
			s:New("Frame")({
				Name = "Body",
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIPadding")({
						PaddingLeft = UDim.new(0, QuestCard.PAD + 4),
						PaddingRight = UDim.new(0, QuestCard.PAD),
						PaddingTop = UDim.new(0, 8),
						PaddingBottom = UDim.new(0, 10),
					}),
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
					QuestCard.caption(s, spec.Caption, color, 1),
					line(s, 2, spec.Text, Theme.Fonts.BodyMedium, Theme.TextSize.Body, Theme.Paper.Heading, true),
					if spec.Where
						then s:New("TextLabel")({
							Name = "Where",
							LayoutOrder = 3,
							Size = UDim2.new(1, 0, 0, Theme.TextSize.Small + 6),
							BackgroundTransparency = 1,
							Text = spec.Where,
							TextTruncate = Enum.TextTruncate.AtEnd,
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
						}) :: any
						else nil,
				},
			}),
		},
	})
end

export type PrimarySpec = {
	Text: string,
	OnClick: () -> (),
	Size: UDim2,
	Name: string?,
	LayoutOrder: number?,
}

-- Q-fundament / Q-dziennik (SPOJNE §3): a quest window's main button, amber (Theme.Mark.Primary) with dark ink.
function QuestCard.primaryButton(s: Scope, spec: PrimarySpec): Instance
	local hovered = s:Value(false)
	return s:New("TextButton")({
		Name = spec.Name or "Primary",
		LayoutOrder = spec.LayoutOrder,
		Size = spec.Size,
		AutoButtonColor = false,
		BackgroundColor3 = s:Computed(function(use): Color3
			return if use(hovered) then Theme.mix(Theme.Mark.Primary, Theme.Shade, 0.12) else Theme.Mark.Primary
		end),
		Text = spec.Text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.MarkInk,
		TextTruncate = Enum.TextTruncate.AtEnd,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			spec.OnClick()
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Line,
				Thickness = Theme.Stroke.Thin,
			}),
		},
	})
end

-- The whole card (or its parts without the frame when `Plain`).
function QuestCard.new(s: Scope, use: Fusion.Use, spec: Spec): Instance
	local parts: { Instance } = {}
	local order = 0
	local function add(item: Instance?)
		if item then
			order += 1
			(item :: any).LayoutOrder = order
			table.insert(parts, item)
		end
	end

	-- the header: tag, title, (i), status
	local tagText = spec.Tag or (if spec.Category then Text.get(use, `quest.tab.{spec.Category}`) else nil)
	local headItems: { Instance } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 8),
		}) :: any,
	}
	if tagText and tagText ~= "" then
		table.insert(headItems, QuestCard.tag(s, tagText, 1))
	end
	if spec.Info then
		table.insert(headItems, InfoTip.new(s, { Text = spec.Info, LayoutOrder = 3 }))
	end
	if spec.Status and spec.Status ~= "" then
		table.insert(
			headItems,
			s:New("TextLabel")({
				Name = "Status",
				LayoutOrder = 4,
				Size = UDim2.fromOffset(0, Theme.TextSize.Body + 6),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = spec.Status,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = toneColor(spec.StatusTone, Theme.Paper.TextMuted),
			})
		)
	end
	-- the title takes what the tag, the (i) and the status leave (Flex), cut at the end on one line
	table.insert(
		headItems,
		s:New("TextLabel")({
			Name = "Title",
			LayoutOrder = 2,
			Size = UDim2.fromOffset(0, Theme.TextSize.Body + 8),
			BackgroundTransparency = 1,
			Text = spec.Title,
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Body,
			TextColor3 = toneColor(spec.TitleTone, if spec.Muted then Theme.Paper.TextMuted else Theme.Paper.Heading),
			TextXAlignment = Enum.TextXAlignment.Left,
			[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
		})
	)
	add(if spec.NoHead
		then nil
		else s:New("Frame")({
			Name = "Head",
			Size = UDim2.new(1, 0, 0, Theme.TextSize.Body + 8),
			BackgroundTransparency = 1,
			[Children] = headItems :: any,
		}))

	-- the one line of what to do
	local returnTo = ""
	local list = spec.Rows
	if list and list.complete and spec.Where and spec.Summary == nil then
		returnTo = spec.Where
	end
	local summary, tone = summaryOf(list, returnTo)
	if spec.Summary ~= nil then
		summary, tone = spec.Summary, spec.SummaryTone or "text"
	end
	if summary ~= "" then
		add(line(s, 0, summary, Theme.Fonts.BodyMedium, Theme.TextSize.Small, toneColor(tone, Theme.Paper.Text), true))
	end

	-- the checklist and the quest items' pictures
	if list and #list.rows > 0 then
		add(QuestCard.checklist(s, list))
	end
	if spec.Objectives then
		add(QuestItemIcons(s, use, spec.Objectives))
	end

	-- the rewards in one compact row
	if spec.Reward and spec.RewardLabel then
		add(QuestCard.caption(s, spec.RewardLabel, Theme.Paper.Label))
	end
	if spec.Reward then
		add(QuestRewards(s, { Id = spec.Id, Reward = spec.Reward, SlotSize = QuestCard.SLOT }))
	end

	-- where (unless the summary already says whom to return to), then "◎ Map" and the card's buttons
	if spec.Where and spec.Where ~= "" and returnTo == "" then
		add(line(s, 0, spec.Where, Theme.Fonts.BodyMedium, Theme.TextSize.Small, Theme.Paper.TextMuted, true))
	end
	local buttons: { Instance } = {}
	if spec.OnGoTo then
		local onGoTo = spec.OnGoTo
		table.insert(
			buttons,
			Button(s, {
				Name = "GoTo",
				LayoutOrder = -1,
				Size = UDim2.fromOffset(120, QuestCard.buttonHeight(use)),
				Variant = "primary",
				TextSize = Theme.TextSize.Small,
				Text = Text.get(use, "nav.goTo"),
				OnClick = function()
					onGoTo()
				end,
			})
		)
	end
	if spec.OnMap then
		local onMap = spec.OnMap
		table.insert(
			buttons,
			Button(s, {
				Name = "Map",
				LayoutOrder = 0,
				Size = UDim2.fromOffset(120, QuestCard.buttonHeight(use)),
				Variant = "ghost",
				TextSize = Theme.TextSize.Small,
				Text = Text.get(use, "quest.card.map"),
				OnClick = function()
					onMap()
				end,
			})
		)
	end
	for i, action in (spec.Actions or {}) :: { Instance } do
		local item: any = action
		item.LayoutOrder = i
		table.insert(buttons, item)
	end
	if #buttons > 0 then
		add(s:New("Frame")({
			Name = "Actions",
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Wraps = true,
					Padding = UDim.new(0, 8),
				}),
				buttons :: any,
			},
		}))
	end

	-- the story, folded
	if (spec.Story and spec.Story ~= "") or spec.StoryExtra then
		local inside: { Instance } = {}
		if spec.Story and spec.Story ~= "" then
			table.insert(inside, line(s, 1, spec.Story, Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.Text, true))
		end
		for i, extra in (spec.StoryExtra or {}) :: { Instance } do
			local item: any = extra
			item.LayoutOrder = 1 + i
			table.insert(inside, item)
		end
		add(Details.new(s, {
			Key = `quest.card.{spec.Id}`,
			MoreText = Text.get(use, "quest.card.story"),
			LessText = Text.get(use, "quest.card.storyOpen"),
			Children = inside,
		}))
	end

	local plain = spec.Plain == true
	return s:New("Frame")({
		Name = "QuestCard",
		LayoutOrder = spec.LayoutOrder,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if plain then 1 elseif spec.Muted then 0.7 else 0.35,
		[Children] = {
			if plain then nil else s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
			if plain
				then nil
				else s:New("UIStroke")({
					Color = Theme.Paper.Border,
					Thickness = 1,
					Transparency = if spec.Muted then 0.8 else 0.55,
				}) :: any,
			s:New("UIPadding")({
				PaddingLeft = UDim.new(0, if plain then 0 else QuestCard.PAD),
				PaddingRight = UDim.new(0, if plain then 0 else QuestCard.PAD),
				PaddingTop = UDim.new(0, if plain then 0 else 8),
				PaddingBottom = UDim.new(0, if plain then 0 else 10),
			}),
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, QuestCard.GAP) }),
			parts :: any,
		},
	})
end

return QuestCard
