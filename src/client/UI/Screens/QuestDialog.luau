--!strict
-- The quest pane of the one "Rozmowa" window (Q-dialogi, audit docs/zespol/questy/R01/dialogi.md; UI/Screens/NpcDialog
-- lays it out beside the NPC's bust). History: DESIGN §20, S27 (side quests), S98 (category, low offers), S101b
-- (answers, Logic/Dialogue), S102 (story pages), owner 2026-11-10 (140 characters a page).
-- One screen per matter, no "Dalej" through pages any more:
--   * the head: the quest's category in its colour (story gold, side amber, UiPalette.mark) with a plain "Lv N" (grey
--     with an (i) on an offer far below the character, NpcMarks.isLow), and the title;
--   * the NPC's line in a bubble: the offer's hook (quest.<id>.hook, else its first part; Dialogue.offerParts), the
--     progress line, or the thanks of the hand-in; the rest of the story folded under "Opowieść ›" in at most
--     Dialogue.STORY_PAGES paragraphs;
--   * the goal card (the `.goal` sentence through QuestText.goalLine, then the steps) beside the reward card
--     (Components/QuestRewards with the EXP as a share of the level). Owner 2026-12-29: at the hand-in the reward comes
--     first, over the pane's width, as large tiles (Components/RewardCard); with items to pick from only those, and the
--     button says "Wybierz nagrodę" until one is picked;
--   * "Zapytaj (nie musisz)": the quest's answers as optional questions, each once, a badge for its effect (◎ map,
--     ▶ first, + gift), the NPC's reply under it; nothing waits for them (QuestSay, Dialogue.canSay).
-- The main action ("Przyjmij" / "Oddaj") is the window's amber footer button (Components/Button "primary");
-- NpcDialog reads it from the pane (`PrimaryText`, `Primary`). After a successful accept / hand-in `Done` tells the
-- conversation, which shows the next matter in the same window.
-- The hunting contracts never open here (the board, the journal's hunting tab: NpcController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ClassItems = require(ReplicatedStorage.Shared.Logic.ClassItems)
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
local RewardCard = require(script.Parent.Parent.Components.RewardCard)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local StoryRewards = require(ReplicatedStorage.Shared.Logic.StoryRewards)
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
	Quests: Fusion.UsedAs<any>, -- the quests as the talk shows them (NpcDialog holds them still between two matters)
	Busy: Fusion.Value<boolean>, -- an accept / hand-in is on its way
	-- after a successful accept (handedIn false) or hand-in (true)
	Done: (row: NpcQuests.Row, handedIn: boolean, reward: StoryRewards.Summary) -> (),
}

export type Pane = {
	Rows: Fusion.Computed<{ Instance }>, -- the pane's rows, LayoutOrder 10 on
	PrimaryText: Fusion.Computed<string?>, -- nil: no main action (a quest in progress)
	PrimaryDisabled: Fusion.Computed<boolean>,
	Primary: () -> (),
	-- the story folded under the line: a phone's switch stands in the head row (NpcDialog), PC's under the cards
	HasStory: Fusion.Computed<boolean>,
	StoryOpen: Fusion.Value<boolean>,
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
		local at = NpcQuests.minLevel(row)
		if at > (tonumber(State.Get({ "character", "level" })) or 1) then
			view.lineText = "quest.nextAt"
			view.lineArgs = { level = at }
		else
			view.lineText = "quest.later.after"
		end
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

-- The NPC's line in a bubble as high as its text (UI review 2026-12-27: no empty line under a short sentence).
function QuestDialog.bubble(s: Scope, order: number, text: string): Instance
	return s:New("Frame")({
		Name = "Bubble",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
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
				BackgroundTransparency = 1,
				Text = Text.get(use, "quest.dialog.level", { level = level }),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = if low then Theme.Paper.TextMuted else Theme.Paper.Text,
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
	local quests = props.Quests
	local level = State.Value({ "character", "level" })
	local picked = scope:Value(nil :: number?)
	local busy = props.Busy
	local saying = scope:Value(nil :: string?) -- the question on its way
	local storyOpen = scope:Value(false)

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
			storyOpen:set(false)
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
		-- what the hand-in pays, with the level it is paid at (the server's QuestCompleted sums it the same way)
		local at = if v.mode == "turnIn" and v.choice then Fusion.peek(picked) else nil
		local reward = StoryRewards.summary(
			ClassItems.reward(v.quest.reward, State.Get({ "character", "class" })),
			tonumber(Fusion.peek(level)),
			if at and v.choice then v.choice[at] else nil
		)
		busy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke(name, table.unpack(args))
			if not ok then
				busy:set(false)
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
			props.Done(v.row, v.mode == "turnIn", reward)
			busy:set(false)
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
		-- a phone names the quest beside the NPC's portrait (NpcDialog), so the goal and the reward stand over the fold
		if layout.side > 0 then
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
		end
		local line = if v.line
			then Text.get(use, v.line)
			elseif v.lineText then Text.get(use, v.lineText, resolveWith(use, v.lineArgs))
			else ""
		table.insert(list, QuestDialog.bubble(s, 11, line))
		-- the goal and the reward, side by side when the pane is wide
		local handIn = v.mode == "turnIn"
		local two = layout.cards == 2 and not handIn
		local cardSize = if two then UDim2.new(0.5, -4, 0, 0) else UDim2.fromScale(1, 0)
		local goal = QuestText.goalLine(use, quest, v.progress, q, true)
		local steps = QuestText.rows(use, quest.objectives, v.progress, quest.turnIn)
		local goalRows: { Instance } = {
			textLine(s, 1, QuestGoal.format(goal), Theme.Fonts.BodyBold, Theme.TextSize.Body, Theme.Paper.Text),
		}
		-- a single objective is the goal sentence itself (2026-12-27)
		if #steps.rows > 1 then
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
		local rewardRows: { Instance } = {}
		local choice = if use(hasChoice) then v.choice else nil
		local tiles = if handIn
			then RewardCard.tiles(s, {
				Key = `{id}:in`,
				Summary = StoryRewards.summary(
					ClassItems.reward(quest.reward, State.Get({ "character", "class" })),
					charLevel
				),
				Slot = if layout.side > 0 then slotSize + 16 else slotSize,
				LayoutOrder = 1, -- over the rest: a phone shows the names of the items to pick from without a scroll
				Exp = true,
				Choice = choice,
				Picked = picked,
			})
			else nil
		-- the hand-in: tiles; with items to pick from (their tooltips compare with the equipped one) the rest is a row
		if not tiles or choice then
			local rest = quest.reward
			if choice then
				rest = table.clone(quest.reward)
				rest.choice = nil
			end
			table.insert(
				rewardRows,
				QuestRewards(s, {
					Id = id,
					Reward = rest,
					SlotSize = if handIn then 28 else 40,
					LayoutOrder = 2,
					Level = charLevel,
				})
			)
		end
		if tiles then
			table.insert(rewardRows, tiles)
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
						-- both cards as high as the higher one
						ItemLineAlignment = if two
							then Enum.ItemLineAlignment.Stretch
							else Enum.ItemLineAlignment.Automatic,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 8),
					}),
					card(s, if handIn then 3 else 1, cardSize, Text.get(use, "quest.dialog.goal"), goalRows),
					card(s, 2, cardSize, Text.get(use, "quest.dialog.reward"), rewardRows),
				},
			})
		)
		-- the rest of the story, folded under what decides (at most Dialogue.STORY_PAGES paragraphs)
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
			if layout.side > 0 then
				table.insert(
					list,
					Details.new(s, {
						Open = storyOpen,
						MoreText = Text.get(use, "quest.card.story"),
						LessText = Text.get(use, "quest.card.storyOpen"),
						Children = inside,
						Padding = 6,
						LayoutOrder = 14,
					})
				)
			elseif use(storyOpen) then
				-- a phone: right under the NPC's line, over the cards (the fold used to cut its header in half)
				for _, instance in inside do
					(instance :: any).LayoutOrder = 12
					table.insert(list, instance)
				end
			end
		end
		-- the questions: optional, each once, the reply under it
		local page = v.say
		if page then
			table.insert(list, QuestDialog.caption(s, 15, Text.get(use, "quest.dialog.ask")))
			local waiting = use(saying)
			for i, option in page.options do
				local said = Dialogue.hasSaid(q, id, option.id)
				table.insert(
					list,
					QuestDialog.choiceRow(s, {
						Order = 15 + i,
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
				return Text.get(
					use,
					if use(hasChoice) and use(picked) == nil then "quest.dialog.pick" else "quest.turnIn"
				)
			end
			return nil
		end),
		PrimaryDisabled = scope:Computed(function(use): boolean
			return use(busy) or (use(hasChoice) and use(picked) == nil)
		end),
		Primary = act,
		HasStory = scope:Computed(function(use): boolean
			local v = use(view)
			return v ~= nil and #v.story > 0
		end),
		StoryOpen = storyOpen,
		Offer = scope:Computed(function(use): boolean
			local v = use(view)
			return v ~= nil and v.mode == "offer"
		end),
	}
end

return QuestDialog
