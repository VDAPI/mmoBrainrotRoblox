--!strict
-- The quest pane of the one "Rozmowa" window (Q-dialogi, audit docs/zespol/questy/R01/dialogi.md; UI/Screens/NpcDialog
-- lays it out beside the NPC's bust). History: DESIGN §20, S27 (side quests), S98 (category, low offers), S101b
-- (answers, Logic/Dialogue), S102 (story pages), owner 2026-11-10 (140 characters a page).
-- One screen per matter, no "Dalej" through pages any more:
--   * the head: the quest's category in its colour (story gold, side amber, UiPalette.mark) with a "Lv N" plate (grey
--     with an (i) on an offer far below the character, NpcMarks.isLow), and the title;
--   * the NPC's line in a bubble: the offer's hook (quest.<id>.hook, else its first part; Dialogue.offerParts), the
--     progress line, or the thanks of the hand-in; the rest of the story folded under "Opowieść ›" in at most
--     Dialogue.STORY_PAGES paragraphs;
--   * the goal card (the `.goal` sentence through QuestText.goalLine, then the steps) beside the reward card
--     (Components/QuestRewards with the EXP as a share of the level; on an arc's last hand-in the 3 items to pick from);
--   * "Zapytaj (nie musisz)": the quest's answers as optional questions, each once, a badge for its effect (◎ map,
--     ▶ first, + gift), the NPC's reply under it; nothing waits for them (QuestSay, Dialogue.canSay).
-- The main action ("Przyjmij" / "Oddaj") is the window's amber footer button (QuestDialog.amber, Theme.Mark.Primary);
-- NpcDialog reads it from the pane (`PrimaryText`, `Primary`). After a successful accept / hand-in `Done` tells the
-- conversation, which shows the next matter in the same window.
-- The hunting contracts never open here (the board, the journal's hunting tab: NpcController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Details = require(script.Parent.Parent.Components.Details)
local Dialogue = require(ReplicatedStorage.Shared.Logic.Dialogue)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcQuests = require(script.Parent.Parent.NpcQuests)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local QuestGoal = require(ReplicatedStorage.Shared.Logic.QuestGoal)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local QuestRewards = require(script.Parent.Parent.Components.QuestRewards)
local QuestText = require(script.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SelectableSlot = require(script.Parent.Parent.Components.SelectableSlot)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
	Row: Fusion.UsedAs<NpcQuests.Row?>,
	Layout: Fusion.UsedAs<WorldLayout.Conversation>,
	-- after a successful accept (handedIn false) or hand-in (true)
	Done: (row: NpcQuests.Row, handedIn: boolean, reward: Quests.Reward) -> (),
}

export type Pane = {
	Rows: Fusion.Computed<{ Instance }>, -- the pane's rows, LayoutOrder 10 on
	PrimaryText: Fusion.Computed<string?>, -- nil: no main action (a quest in progress)
	PrimaryDisabled: Fusion.Computed<boolean>,
	Primary: () -> (),
	Offer: Fusion.Computed<boolean>, -- the shown quest is an offer ("Nie teraz" rather than "Wróć")
}

type Mode = "offer" | "active" | "turnIn" | "later" | "elsewhere"

-- What the pane shows for the selected quest.
type View = {
	row: NpcQuests.Row,
	quest: any,
	mode: Mode,
	line: string?, -- the bubble's locale key (nil: `lineText`)
	lineText: string?, -- the notes with arguments ("from level N", "hand it in at ...")
	lineArgs: { [string]: any }?,
	story: { { string } }, -- the folded rest: pages of parts
	progress: { number },
	choice: { any }?, -- the rolled reward items of an arc's last quest
	say: Quests.ChoicePage?, -- the questions shown here
}

local function hasText(key: string): boolean
	return Locale.has(key, "pl") and Locale.has(key, "en")
end

-- The shown parts of the page ids (their recall variants and continuation parts).
local function partsOf(quest: any, ids: { string }, quests: any): { string }
	local keys: { string } = {}
	for _, id in ids do
		table.insert(keys, Dialogue.pageKey(quest, id, quests, hasText))
	end
	return (Dialogue.paged(keys, hasText))
end

-- The questions of a quest shown in this mode at this NPC (nil = none): the offer's page among its pages, the hand-in
-- page at the hand-in, and while it runs the story's text page or (S101b) a side quest's offer page at its giver.
local function questionsOf(quest: any, kind: string, mode: Mode, ids: { string }, npcId: string?): Quests.ChoicePage?
	local page = Dialogue.choicePage(quest)
	if not page then
		return nil
	end
	local name = Dialogue.pageName(page.page)
	if mode == "turnIn" then
		return if name == "done" then page else nil
	elseif mode == "offer" then
		return if table.find(ids, name) then page else nil
	elseif mode == "active" and name ~= "done" then
		if table.find(ids, name) then
			return page
		end
		return if kind == "side" and type(page.page) == "number" and npcId == quest.giver then page else nil
	end
	return nil
end

local function buildView(row: NpcQuests.Row?, quests: any, npcId: string?): View?
	if not row or row.kind == "contract" or type(quests) ~= "table" then
		return nil
	end
	local quest: any
	local mode: Mode
	local ids: { string } = {}
	local progress: { number }
	local choice: { any }? = nil
	if row.kind == "main" then
		quest = Quests.Main.get(row.id)
		if not quest then
			return nil
		end
		local main = quests.main
		local active = type(main) == "table" and main.id == quest.id
		progress = if active then main.progress or {} else QuestLogic.emptyProgress(quest.objectives)
		-- Q-nagrody: the story's gear ladder rolls its items once the quest is complete (QuestService)
		choice = if active and type(main.choice) == "table" then main.choice else nil
		if active then
			mode = if QuestLogic.isComplete(progress, quest.objectives) and quest.turnIn == npcId
				then "turnIn"
				else "active"
		else
			mode = if row.mode == "later" then "later" else "offer"
		end
		if mode == "offer" and quest.pages then
			for i = 1, quest.pages do
				table.insert(ids, Dialogue.pageOf(quest, "main", "offer", i))
			end
		else
			ids = { if mode == "turnIn" then "done" else "text" }
		end
	else
		quest = Quests.npcQuest(row.id)
		if not quest then
			return nil
		end
		local entry = SideQuests.activeOf(quests)[quest.id]
		if type(entry) == "table" then
			if SideQuests.isComplete(entry, quest) then
				mode = if quest.turnIn == npcId then "turnIn" else "elsewhere"
			else
				mode = "active"
			end
			ids = { if mode == "turnIn" then "done" else "progress" }
			progress = entry.progress or {}
			choice = entry.choice
		else
			mode = if row.mode == "later" then "later" else "offer"
			for i = 1, quest.pages do
				table.insert(ids, Dialogue.pageOf(quest, "side", "offer", i))
			end
			progress = QuestLogic.emptyProgress(quest.objectives)
		end
	end
	local view: View = {
		row = row,
		quest = quest,
		mode = mode,
		story = {},
		progress = progress,
		choice = choice,
		say = questionsOf(quest, row.kind, mode, ids, npcId),
	}
	if mode == "later" then
		view.lineText = "quest.nextAt"
		view.lineArgs = { level = NpcQuests.minLevel(row) }
		return view
	elseif mode == "elsewhere" then
		local npc = Npcs.get(quest.turnIn)
		view.lineText = "quest.handInAt"
		view.lineArgs = { npc = if npc then `@{npc.nameKey}` else "?" }
		return view
	end
	local first, story = Dialogue.offerParts(
		partsOf(quest, ids, quests),
		if mode == "offer" then Dialogue.hookKey(quest.id) else nil,
		hasText
	)
	view.line = first
	view.story = story
	return view
end

-- "@key" arguments in the player's language.
local function resolveWith(use: Fusion.Use, args: { [string]: any }?): { [string]: any }?
	if not args then
		return nil
	end
	local out = {}
	for key, value in args do
		out[key] = if type(value) == "string" and string.sub(value, 1, 1) == "@"
			then Text.get(use, string.sub(value, 2))
			else value
	end
	return out
end

local QuestDialog = {}

-- The amber main button of the conversation (SPOJNE §3: the main button is always amber, Theme.Mark.Primary with its
-- ink); `Text` nil hides it.
function QuestDialog.amber(
	scope: Scope,
	props: {
		Text: Fusion.UsedAs<string?>,
		Disabled: Fusion.UsedAs<boolean>?,
		OnClick: () -> (),
		LayoutOrder: number?,
		Width: number?,
	}
): Instance
	local hovered = scope:Value(false)
	local disabled = scope:Computed(function(use): boolean
		return use(props.Disabled) == true
	end)
	return scope:New("TextButton")({
		Name = "Primary",
		LayoutOrder = props.LayoutOrder,
		Size = UDim2.fromOffset(props.Width or 230, Theme.Size.ButtonHeight),
		AutoButtonColor = false,
		Visible = scope:Computed(function(use): boolean
			return use(props.Text) ~= nil
		end),
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(disabled) then
				return Theme.mix(Theme.Mark.Primary, Theme.Paper.Surface, 0.6)
			end
			return if use(hovered) then Theme.mix(Theme.Mark.Primary, Theme.Shade, 0.12) else Theme.Mark.Primary
		end),
		Text = scope:Computed(function(use): string
			return use(props.Text) or ""
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(disabled) then Theme.mix(Theme.MarkInk, Theme.Paper.TextMuted, 0.6) else Theme.MarkInk
		end),
		TextTruncate = Enum.TextTruncate.AtEnd,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if not Fusion.peek(disabled) then
				Sounds.play("click")
				props.OnClick()
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = Theme.Brass.Line,
				Thickness = Theme.Stroke.Normal,
			}),
		},
	})
end

-- The NPC's line in a bubble at least `height` tall (it holds the longest line, so nothing jumps between matters).
function QuestDialog.bubble(s: Scope, order: number, text: string, height: number): Instance
	return s:New("Frame")({
		Name = "Bubble",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, height),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
			s:New("UIPadding")({
				PaddingLeft = UDim.new(0, WorldLayout.BUBBLE_PAD),
				PaddingRight = UDim.new(0, WorldLayout.BUBBLE_PAD),
				PaddingTop = UDim.new(0, WorldLayout.BUBBLE_PAD),
				PaddingBottom = UDim.new(0, WorldLayout.BUBBLE_PAD),
			}),
			s:New("TextLabel")({
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				RichText = true,
				TextWrapped = true,
				Text = if text ~= "" then `<i>„{text}”</i>` else "",
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
			}),
		},
	})
end

-- A caption in upper case (Caption size, Label role).
function QuestDialog.caption(s: Scope, order: number, text: string, color: Color3?): Instance
	return s:New("TextLabel")({
		Name = "Caption",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 18),
		BackgroundTransparency = 1,
		Text = TextCase.upper(text),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = color or Theme.Paper.Label,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	})
end

-- The colour of a quest category (UiPalette.mark: the story gold, side quests amber).
function QuestDialog.categoryColor(category: string): Color3
	return if category == "main" then Theme.Mark.Story else Theme.Mark.Side
end

-- The head of a matter: the category (the word its journal tab, the map's card and the NPC's list use) and "Lv N"
-- over the title.
function QuestDialog.head(
	s: Scope,
	use: Fusion.Use,
	order: number,
	category: string,
	title: string,
	level: number?,
	low: boolean?
): Instance
	local children: { any } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 8),
		}),
		s:New("TextLabel")({
			LayoutOrder = 1,
			Size = UDim2.fromOffset(0, 20),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			Text = TextCase.upper(Text.get(use, `quest.tab.{category}`)),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = QuestDialog.categoryColor(category),
		}),
	}
	if level then
		table.insert(
			children,
			s:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromOffset(0, 20),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundColor3 = Theme.Paper.Sunken,
				Text = Text.get(use, "quest.dialog.level", { level = level }),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = if low then Theme.Mark.Low else Theme.Paper.Heading,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
					s:New("UIPadding")({ PaddingLeft = UDim.new(0, 6), PaddingRight = UDim.new(0, 6) }),
				},
			})
		)
	end
	if low then
		-- S98: an offer far below the character pays less than hunting at its level (the sentence under the "i")
		table.insert(
			children,
			InfoTip.new(s, { Name = "LowInfo", LayoutOrder = 3, Text = Text.get(use, "quest.lowLevel") })
		)
	end
	return s:New("Frame")({
		Name = "Head",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 56),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("Frame")({
				Size = UDim2.new(1, 0, 0, 22),
				BackgroundTransparency = 1,
				[Children] = children,
			}),
			s:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(0, 22),
				Size = UDim2.new(1, 0, 0, 34),
				BackgroundTransparency = 1,
				Text = title,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- A card (goal, reward) with its caption.
local function card(s: Scope, order: number, size: UDim2, caption: string, inside: { Instance }): Instance
	local children: { any } = {
		s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
		s:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = Theme.Stroke.Thin }),
		s:New("UIPadding")({
			PaddingLeft = UDim.new(0, 12),
			PaddingRight = UDim.new(0, 12),
			PaddingTop = UDim.new(0, 8),
			PaddingBottom = UDim.new(0, 10),
		}),
		s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
		QuestDialog.caption(s, 0, caption),
	}
	for _, instance in inside do
		table.insert(children, instance)
	end
	return s:New("Frame")({
		Name = "Card",
		LayoutOrder = order,
		Size = size,
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = children,
	})
end

local function textLine(s: Scope, order: number, text: string, font: Font, size: number, color: Color3): Instance
	return s:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		RichText = true,
		TextWrapped = true,
		Text = text,
		FontFace = font,
		TextSize = size,
		TextColor3 = color,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- The badge of an answer's effect ("◎ na mapie", "▶ najpierw", "+ prezent"), "" without one.
local function badgeText(use: Fusion.Use, option: Quests.DialogueChoice): string
	local kind = Dialogue.badgeOf(option)
	return if kind then Text.get(use, `quest.dialog.badge.{kind}`) else ""
end

-- A line the player may say (a question, a talk step's line): its number, the text, the effect's badge at the right;
-- muted once said (or while another is on its way), the NPC's reply in italics under it.
function QuestDialog.choiceRow(
	s: Scope,
	props: {
		Order: number,
		Number: number?,
		Text: string,
		Badge: string?,
		Muted: boolean,
		Reply: string?,
		Strong: boolean?, -- a talk step's line: the amber edge of the main matter
		OnClick: () -> (),
	}
): Instance
	local badge = props.Badge or ""
	local left = if props.Number then 40 else 12
	local right = if badge ~= "" then 132 else 12
	local button = s:New("TextButton")({
		Name = "Choice",
		LayoutOrder = 1,
		Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if props.Muted then 0.6 else 0,
		AutoButtonColor = not props.Muted,
		Text = "",
		[OnEvent("Activated")] = function()
			if not props.Muted then
				props.OnClick()
			end
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = if props.Strong then Theme.Mark.Primary else Theme.Paper.Rule,
				Thickness = if props.Strong then Theme.Stroke.Normal else Theme.Stroke.Thin,
				Transparency = if props.Muted then 0.5 else 0,
			}),
			if props.Number
				then s:New("TextLabel")({
					Name = "Number",
					Position = UDim2.new(0, 10, 0.5, -11),
					Size = UDim2.fromOffset(22, 22),
					BackgroundColor3 = Theme.Paper.Sunken,
					Text = tostring(props.Number),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Mark.Primary,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						s:New("UIStroke")({ Color = Theme.Mark.Primary, Thickness = Theme.Stroke.Thin }),
					},
				})
				else nil :: any,
			s:New("TextLabel")({
				Name = "Line",
				Position = UDim2.fromOffset(left, 0),
				Size = UDim2.new(1, -(left + right), 0, Theme.Size.MinTouch),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				TextWrapped = true,
				Text = props.Text,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Body,
				TextColor3 = if props.Muted then Theme.Paper.TextMuted else Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = s:New("UIPadding")({
					PaddingTop = UDim.new(0, 10),
					PaddingBottom = UDim.new(0, 10),
				}),
			}),
			if badge ~= ""
				then s:New("TextLabel")({
					Name = "Badge",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -10, 0.5, 0),
					Size = UDim2.fromOffset(right - 18, 24),
					BackgroundColor3 = Theme.Paper.Sunken,
					Text = badge,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Mark.Side,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						s:New("UIStroke")({
							Color = Theme.Mark.Side,
							Thickness = Theme.Stroke.Thin,
							Transparency = 0.4,
						}),
					},
				})
				else nil :: any,
		},
	})
	local children: { any } = {
		s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
		button,
	}
	if props.Reply and props.Reply ~= "" then
		table.insert(
			children,
			s:New("TextLabel")({
				Name = "Reply",
				LayoutOrder = 2,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				RichText = true,
				TextWrapped = true,
				Text = `<i>{props.Reply}</i>`,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = s:New("UIPadding")({ PaddingLeft = UDim.new(0, left) }),
			})
		)
	end
	return s:New("Frame")({
		Name = "ChoiceRow",
		LayoutOrder = props.Order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = children,
	})
end

function QuestDialog.pane(scope: Scope, props: Props): Pane
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local picked = scope:Value(nil :: number?)
	local busy = scope:Value(false)
	local saying = scope:Value(nil :: string?) -- the question on its way

	local view = scope:Computed(function(use): View?
		return buildView(use(props.Row), use(quests), use(props.NpcId))
	end)
	-- a new quest starts with nothing picked
	scope
		:Observer(scope:Computed(function(use): string
			local row = use(props.Row)
			return if row then `{row.kind}:{row.id}` else ""
		end))
		:onChange(function()
			picked:set(nil)
		end)

	local function ask(choiceId: string)
		local v = Fusion.peek(view)
		if not v or Fusion.peek(saying) then
			return
		end
		saying:set(choiceId)
		task.spawn(function()
			local ok, err = Net.Invoke("QuestSay", v.row.id, choiceId)
			saying:set(nil)
			if ok then
				Sounds.play("click")
			else
				Sounds.play("error")
				Toast.push(
					Text.now(if err == "inventory.full" then "quest.say.later" else err or "error.internal"),
					"error"
				)
			end
		end)
	end

	local hasChoice = scope:Computed(function(use): boolean
		local v = use(view)
		return v ~= nil and v.mode == "turnIn" and v.choice ~= nil and #v.choice > 0
	end)

	local function act()
		local v = Fusion.peek(view)
		local npcId = Fusion.peek(props.NpcId)
		if not v or not npcId or Fusion.peek(busy) or (v.mode ~= "offer" and v.mode ~= "turnIn") then
			return
		end
		local name: string
		local args: { any }
		if v.row.kind == "main" then
			name = if v.mode == "offer" then "QuestAccept" else "QuestTurnIn"
			local choice = if v.mode == "turnIn" then Fusion.peek(picked) else nil
			args = if choice then { npcId, choice } else { npcId }
		elseif v.mode == "offer" then
			name, args = "SideAccept", { v.row.id }
		else
			name = "SideTurnIn"
			local choice = Fusion.peek(picked)
			args = if choice then { v.row.id, choice } else { v.row.id }
		end
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke(name, table.unpack(args))
			busy:set(false)
			if not ok then
				NetCall.fail(err)
				return
			end
			-- owner 2026-12-08: taking a quest has its own sound (ui.quest.accept); a hand-in is heard from the
			-- server's QuestCompleted (ui.quest, QuestController), so nothing plays twice
			if v.mode == "offer" then
				if not Sounds.key("ui.quest.accept") then
					Sounds.play("success")
				end
				Toast.push(Text.now("quest.accepted", { title = Text.now(`quest.{v.row.id}.title`) }), "success")
			end
			props.Done(v.row, v.mode == "turnIn", v.quest.reward)
		end)
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local v = use(view)
		local list: { Instance } = {}
		if not v then
			return list
		end
		local layout = use(props.Layout)
		local slotSize: number = layout.slot
		local quest = v.quest
		local id = quest.id
		local charLevel = use(level) or 1
		local q = use(quests)
		table.insert(
			list,
			QuestDialog.head(
				s,
				use,
				10,
				v.row.category,
				Text.get(use, `quest.{id}.title`),
				v.row.level,
				v.mode == "offer" and NpcMarks.isLow(v.row.level, charLevel)
			)
		)
		local line = if v.line
			then Text.get(use, v.line)
			elseif v.lineText then Text.get(use, v.lineText, resolveWith(use, v.lineArgs))
			else ""
		table.insert(list, QuestDialog.bubble(s, 11, line, layout.bubble))
		-- the rest of the story, folded (at most Dialogue.STORY_PAGES paragraphs)
		if #v.story > 0 then
			local inside: { Instance } = {}
			for i, page in v.story do
				local texts: { string } = {}
				for _, key in page do
					table.insert(texts, Text.get(use, key))
				end
				table.insert(
					inside,
					textLine(s, i, table.concat(texts, " "), Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.Text)
				)
			end
			table.insert(
				list,
				Details.new(s, {
					Key = `quest.dialog.story.{id}`,
					MoreText = Text.get(use, "quest.card.story"),
					LessText = Text.get(use, "quest.card.storyOpen"),
					Children = inside,
					Padding = 6,
					LayoutOrder = 12,
				})
			)
		end
		-- the goal and the reward, side by side when the pane is wide
		local two = layout.cards == 2
		local cardSize = if two then UDim2.new(0.5, -4, 0, 0) else UDim2.fromScale(1, 0)
		local goal = QuestText.goalLine(use, quest, v.progress, q)
		local steps = QuestText.rows(use, quest.objectives, v.progress, quest.turnIn)
		local goalRows: { Instance } = {
			textLine(s, 1, QuestGoal.format(goal), Theme.Fonts.BodyBold, Theme.TextSize.Body, Theme.Paper.Text),
		}
		if #steps.rows > 1 or goal.fromGoal then
			local lines = QuestText.richRows(use, steps, false, "paper")
			table.insert(
				goalRows,
				textLine(s, 2, table.concat(lines, "\n"), Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.TextMuted)
			)
		end
		local turnInNpc = Npcs.get(quest.turnIn)
		if turnInNpc and quest.turnIn ~= use(props.NpcId) and v.mode == "offer" then
			table.insert(
				goalRows,
				textLine(
					s,
					3,
					Text.get(use, "quest.dialog.handIn", { npc = Text.get(use, turnInNpc.nameKey) }),
					Theme.Fonts.BodyMedium,
					Theme.TextSize.Small,
					Theme.Paper.TextMuted
				)
			)
		end
		local rewardRows: { Instance } = {
			QuestRewards(s, {
				Id = id,
				Reward = quest.reward,
				SlotSize = 40,
				LayoutOrder = 1,
				Level = charLevel,
			}),
		}
		-- an arc's last quest: pick 1 of the rolled items (their tooltips compare with the equipped one)
		if use(hasChoice) and v.choice then
			table.insert(
				rewardRows,
				textLine(
					s,
					2,
					Text.get(use, "quest.choose"),
					Theme.Fonts.BodyMedium,
					Theme.TextSize.Small,
					Theme.Paper.Heading
				)
			)
			local slots: { any } = {
				s:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 12),
				}),
			}
			for i, item in v.choice do
				table.insert(
					slots,
					SelectableSlot(s, {
						Id = `sidechoice:{id}:{i}`,
						Item = item,
						Size = slotSize,
						LayoutOrder = i,
						Selected = s:Computed(function(use2): boolean
							return use2(picked) == i
						end),
						OnToggle = function()
							picked:set(if Fusion.peek(picked) == i then nil else i)
						end,
					})
				)
			end
			table.insert(
				rewardRows,
				s:New("Frame")({
					LayoutOrder = 3,
					Size = UDim2.new(1, 0, 0, slotSize + Theme.Stroke.Room),
					BackgroundTransparency = 1,
					[Children] = slots,
				})
			)
		end
		table.insert(
			list,
			s:New("Frame")({
				Name = "Cards",
				LayoutOrder = 13,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = if two then Enum.FillDirection.Horizontal else Enum.FillDirection.Vertical,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					card(s, 1, cardSize, Text.get(use, "quest.dialog.goal"), goalRows),
					card(s, 2, cardSize, Text.get(use, "quest.dialog.reward"), rewardRows),
				},
			})
		)
		-- the questions: optional, each once, the reply under it
		local page = v.say
		if page then
			table.insert(list, QuestDialog.caption(s, 14, Text.get(use, "quest.dialog.ask")))
			local waiting = use(saying)
			for i, option in page.options do
				local said = Dialogue.hasSaid(q, id, option.id)
				table.insert(
					list,
					QuestDialog.choiceRow(s, {
						Order = 14 + i,
						Number = i,
						Text = `„{Text.get(use, `quest.{id}.say.{option.id}`)}”`,
						Badge = badgeText(use, option),
						Muted = said or waiting ~= nil,
						Reply = if said then Text.get(use, `quest.{id}.say.{option.id}.reply`) else nil,
						OnClick = function()
							ask(option.id)
						end,
					})
				)
			end
		end
		return list
	end)

	return {
		Rows = rows,
		PrimaryText = scope:Computed(function(use): string?
			local v = use(view)
			if not v then
				return nil
			end
			if v.mode == "offer" then
				return Text.get(use, "quest.accept")
			elseif v.mode == "turnIn" then
				return Text.get(use, "quest.turnIn")
			end
			return nil
		end),
		PrimaryDisabled = scope:Computed(function(use): boolean
			return use(busy) or (use(hasChoice) and use(picked) == nil)
		end),
		Primary = act,
		Offer = scope:Computed(function(use): boolean
			local v = use(view)
			return v ~= nil and v.mode == "offer"
		end),
	}
end

return QuestDialog
