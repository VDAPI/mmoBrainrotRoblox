--!strict
-- Quest conversation with an NPC (DESIGN §20; S27 rewrite for the side quests): the NPC's portrait and name, the
-- story on pages (side quests: quest.<id>.p1..pN with "Next"; the story: quest.<id>.text), then the objectives and
-- rewards with "Accept" / "Not now". A quest in progress shows its progress line (quest.<id>.progress); one that
-- is done shows the thanks (quest.<id>.done) and "Hand in" — with three items for the character's class to pick
-- from on an arc's last quest (rolled by the server when the quest was finished, tooltip compares with the
-- equipped item). S98: the quest's category over the title (quest.tab.<category>) and, on an offer far below the
-- character (NpcMarks.isLow, the grey "!"), a note that it pays less than hunting at the character's level. S99: the
-- hunting contract at the scout of its region (title and pages with arguments, ContractAccept / ContractTurnIn).
-- S101b (DESIGN-15 §3.5): a page with 2-3 answers of the player (Logic/Dialogue): "Next" / "Accept" / "Hand in" wait
-- for an answer there, QuestSay saves it, then the NPC's reply shows under the page (and on every later visit); pages
-- may pick a variant by an earlier answer (`recall`). A side quest taken before it was answered shows the page again
-- at its giver while it runs.
-- S102: story quests with `pages` offer them like the side quests (p1..pN, the answers on a page number).
-- owner 2026-11-10 ("bardzo dużo napisów, niektóre rzeczy zasłaniają inne"): a page holds at most 140 characters; a
-- longer one goes on under its continuation keys (Logic/Dialogue.parts: p1 -> p1b, done -> done2), each its own page
-- behind "Dalej ›", and the answers stand under the last part of their page. The portrait, the page, the reward choice
-- and the buttons come from Logic/WorldLayout.questDialog: a phone's portrait is smaller and its reward choice one row
-- (the label at the left, the slots beside it), so the page keeps at least three lines over the pinned buttons.
-- UI package C's window parts (same owner note): the buttons are the window's pinned footer (Window.Parts `Footer`,
-- right-aligned: "Nie teraz" / "Wstecz", then "Dalej" / "Przyjmij" / "Oddaj"), so the page and the reward choice share
-- what is left above it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)
local Device = require(script.Parent.Parent.Device)
local Dialogue = require(ReplicatedStorage.Shared.Logic.Dialogue)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcQuests = require(script.Parent.Parent.NpcQuests)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Preview = require(script.Parent.WorldMap.Preview)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local QuestCard = require(script.Parent.Parent.Components.QuestCard)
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
local Window = require(script.Parent.Parent.Components.Window)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
	Row: Fusion.UsedAs<NpcQuests.Row?>,
	Close: () -> (),
	Back: () -> (),
	-- S27: "Track" after accepting a side quest.
	OnAccepted: ((row: NpcQuests.Row) -> ())?,
	-- Owner 2026-12-10 (the first hour): after a successful accept / hand-in (instead of Close; the controller goes
	-- back to the NPC's window when the NPC has more for the player).
	Done: ((row: NpcQuests.Row) -> ())?,
}

-- What the conversation shows for the selected quest.
type View = {
	row: NpcQuests.Row,
	mode: "offer" | "active" | "turnIn" | "later" | "elsewhere",
	title: string, -- locale key
	titleArgs: { [string]: any }?, -- S99: arguments of the title (the hunting contract)
	pages: { string }, -- locale keys
	pageArgs: { [string]: any }?, -- S99: arguments of every page
	objectives: { Quests.Objective },
	progress: { number },
	reward: Quests.Reward,
	turnIn: string,
	choice: { any }?,
	-- S101b: the page with answers (`say`), its index in `pages` (`sayAt`) and the saved answer (`said`; not `choice`,
	-- which is the rolled reward items)
	say: Quests.ChoicePage?,
	sayAt: number?,
	said: string?,
}

-- S101b: a page key's text, a variant by an earlier answer when the quest recalls one.
local function hasText(key: string): boolean
	return Locale.has(key, "pl") and Locale.has(key, "en")
end

-- The shown pages of `ids` with their continuation parts, and for each id the index of its last part.
local function pageKeys(quest: any, ids: { string }, quests: any): ({ string }, { number })
	local keys: { string } = {}
	for _, id in ids do
		table.insert(keys, Dialogue.pageKey(quest, id, quests, hasText))
	end
	return Dialogue.paged(keys, hasText)
end

-- S101b: where the answers stand among the shown pages (nil = not on this conversation).
local function answersAt(quest: any, ids: { string }, mode: string): (Quests.ChoicePage?, number?)
	local page = Dialogue.choicePage(quest)
	if not page or (mode ~= "offer" and mode ~= "active" and mode ~= "turnIn") then
		return nil, nil
	end
	local name = Dialogue.pageName(page.page)
	if (name == "done") ~= (mode == "turnIn") then
		return nil, nil
	end
	local at = table.find(ids, name)
	return if at then page else nil, at
end

-- `keep` (S101b): a quest answered in this conversation keeps its page with the reply in view.
local function buildView(row: NpcQuests.Row?, quests: any, npcId: string?, keep: string?): View?
	if not row or type(quests) ~= "table" then
		return nil
	end
	if row.kind == "contract" then
		-- S99: the hunting contract (taken and handed in here at the scout of its region)
		local contract = Quests.Contracts.get(row.id)
		if not contract then
			return nil
		end
		-- S134k: this contract's own entry among the active ones
		local entry = Contracts.activeEntry(Contracts.stateOf(quests), contract.level)
		local progress = if entry then entry.progress else QuestLogic.emptyProgress(contract.objectives)
		local mode: any = if entry
			then (if QuestLogic.isComplete(entry.progress, contract.objectives) then "turnIn" else "active")
			else (if row.mode == "later" then "later" else "offer")
		local area = Areas.areaById(contract.area)
		local areaArg = if area then `@{area.nameKey}` else "?"
		local kind = Monsters.get(contract.objectives[1].monster or "")
		local monsterArg = if kind then `@{kind.nameKeys.normal}` else "?"
		return {
			row = row,
			mode = mode,
			title = "contract.title",
			titleArgs = { n = contract.level, monster = monsterArg, area = areaArg },
			pages = {
				if mode == "turnIn"
					then "contract.done"
					elseif mode == "active" then "contract.progress"
					else "contract.text",
			},
			-- S134k: the monster kind of the contract
			pageArgs = { area = areaArg, n = contract.objectives[1].n, monster = monsterArg },
			objectives = contract.objectives,
			progress = progress,
			reward = contract.reward,
			turnIn = npcId or Contracts.BOARD,
		}
	end
	if row.kind == "main" then
		local quest = Quests.Main.get(row.id)
		if not quest then
			return nil
		end
		local main = quests.main
		local active = type(main) == "table" and main.id == quest.id
		local progress = if active then main.progress or {} else QuestLogic.emptyProgress(quest.objectives)
		local mode: any = if active
			then (if QuestLogic.isComplete(progress, quest.objectives) and quest.turnIn == npcId
				then "turnIn"
				else "active")
			else (if row.mode == "later" then "later" else "offer")
		-- S102: an offer of a story quest with pages shows quest.<id>.p1..pN; in progress quest.<id>.text, hand-in .done
		local ids: { string } = {}
		if mode == "offer" and quest.pages then
			for i = 1, quest.pages do
				table.insert(ids, Dialogue.pageOf(quest, "main", "offer", i))
			end
		else
			ids = { if mode == "turnIn" then "done" else "text" }
		end
		local say, sayAt = answersAt(quest, ids, mode)
		local pages, ends = pageKeys(quest, ids, quests)
		return {
			row = row,
			mode = mode,
			title = `quest.{quest.id}.title`,
			pages = pages,
			objectives = quest.objectives,
			progress = progress,
			reward = quest.reward,
			turnIn = quest.turnIn,
			say = say,
			sayAt = if sayAt then ends[sayAt] else nil,
			said = Dialogue.saidOf(quests, quest.id),
		}
	end
	local quest = Quests.npcQuest(row.id)
	if not quest then
		return nil
	end
	local entry = SideQuests.activeOf(quests)[quest.id]
	local mode: any
	local ids: { string } = {}
	if type(entry) == "table" then
		if SideQuests.isComplete(entry, quest) then
			mode = if quest.turnIn == npcId then "turnIn" else "elsewhere"
		else
			mode = "active"
		end
		ids = { if mode == "turnIn" then "done" else "progress" }
		-- S101b: not answered at the offer: the giver shows that page again before the progress
		local page = Dialogue.choicePage(quest)
		if
			mode == "active"
			and page
			and type(page.page) == "number"
			and npcId == quest.giver
			and (Dialogue.saidOf(quests, quest.id) == nil or keep == quest.id)
		then
			table.insert(ids, 1, Dialogue.pageName(page.page))
		end
	else
		mode = if row.mode == "later" then "later" else "offer"
		for i = 1, quest.pages do
			table.insert(ids, Dialogue.pageOf(quest, "side", "offer", i))
		end
	end
	local say, sayAt = answersAt(quest, ids, mode)
	local pages, ends = pageKeys(quest, ids, quests)
	return {
		row = row,
		mode = mode,
		title = `quest.{quest.id}.title`,
		pages = pages,
		say = say,
		sayAt = if sayAt then ends[sayAt] else nil,
		said = Dialogue.saidOf(quests, quest.id),
		objectives = quest.objectives,
		progress = if type(entry) == "table" then entry.progress or {} else QuestLogic.emptyProgress(quest.objectives),
		reward = quest.reward,
		turnIn = quest.turnIn,
		choice = if type(entry) == "table" then entry.choice else nil,
	}
end

-- S99: "@key" arguments of a view (area names) in the player's language.
local function resolveWith(use: any, args: { [string]: any }?): { [string]: any }?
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

local function resolve(args: { [string]: any }?): { [string]: any }?
	if not args then
		return nil
	end
	local out = {}
	for key, value in args do
		out[key] = if type(value) == "string" and string.sub(value, 1, 1) == "@"
			then Text.now(string.sub(value, 2))
			else value
	end
	return out
end

local function QuestDialog(scope: Scope, props: Props): Window.Parts
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local page = scope:Value(1)
	local picked = scope:Value(nil :: number?)
	local busy = scope:Value(false)
	local saying = scope:Value(false) -- S101b: an answer on its way
	local answered = scope:Value(nil :: string?) -- S101b: the quest answered in this conversation

	local view = scope:Computed(function(use): View?
		return buildView(use(props.Row), use(quests), use(props.NpcId), use(answered))
	end)
	-- A new quest starts on its first page with nothing picked.
	scope
		:Observer(scope:Computed(function(use): string
			local row = use(props.Row)
			return if row then `{row.kind}:{row.id}` else ""
		end))
		:onChange(function()
			page:set(1)
			picked:set(nil)
			answered:set(nil)
		end)

	local preview = Preview.new(scope, nil, { portrait = true })
	local function showPortrait()
		local npcId = Fusion.peek(props.NpcId)
		local def = npcId and Npcs.get(npcId)
		preview.show(if def and def.body ~= "board"
			then { kind = "npc", id = def.id, glyph = def.icon }
			else {
				kind = "glyph",
				id = "",
				glyph = if def then def.icon else "?",
				color = Theme.Paper.Text,
			})
	end
	scope:Observer(props.NpcId):onChange(showPortrait)
	task.defer(showPortrait)

	local lastPage = scope:Computed(function(use): boolean
		local v = use(view)
		return v == nil or use(page) >= #v.pages
	end)
	-- S101b: the shown page has answers (and whether one was given)
	local onAnswers = scope:Computed(function(use): boolean
		local v = use(view)
		return v ~= nil and v.say ~= nil and v.sayAt == math.clamp(use(page), 1, #v.pages)
	end)
	local mustAnswer = scope:Computed(function(use): boolean
		local v = use(view)
		return use(onAnswers) and v ~= nil and v.said == nil
	end)

	local function answer(choiceId: string)
		local v = Fusion.peek(view)
		if not v or Fusion.peek(saying) then
			return
		end
		saying:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("QuestSay", v.row.id, choiceId)
			saying:set(false)
			if ok then
				answered:set(v.row.id)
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

	local function act()
		local v = Fusion.peek(view)
		local npcId = Fusion.peek(props.NpcId)
		if not v or not npcId or Fusion.peek(busy) then
			return
		end
		local name: string
		local args: { any }
		if v.row.kind == "main" then
			name = if v.mode == "offer" then "QuestAccept" else "QuestTurnIn"
			args = { npcId }
		elseif v.row.kind == "contract" then
			name = if v.mode == "offer" then "ContractAccept" else "ContractTurnIn"
			args = { npcId }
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
			if ok then
				-- owner 2026-12-08: taking a quest has its own sound (ui.quest.accept); a turn-in is heard from the
				-- server's QuestCompleted (ui.quest, QuestController), so nothing plays twice
				if v.mode == "offer" and not Sounds.key("ui.quest.accept") then
					Sounds.play("levelUp")
				end
				if v.mode == "offer" then
					Toast.push(
						Text.now("quest.accepted", { title = Text.now(v.title, resolve(v.titleArgs)) }),
						"success"
					)
					if props.OnAccepted then
						props.OnAccepted(v.row)
					end
				end
				if props.Done then
					props.Done(v.row)
				else
					props.Close()
				end
			else
				Sounds.play("error")
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	local bodyText = scope:Computed(function(use): string
		local v = use(view)
		if not v then
			return Text.get(use, "quest.nothing")
		end
		if v.mode == "later" then
			return Text.get(use, "quest.nextAt", { level = NpcQuests.minLevel(v.row) })
		end
		if v.mode == "elsewhere" then
			local npc = Npcs.get(v.turnIn)
			return Text.get(use, "quest.handInAt", { npc = if npc then Text.get(use, npc.nameKey) else "?" })
		end
		local key = v.pages[math.clamp(use(page), 1, #v.pages)]
		return Text.get(use, key, resolveWith(use, v.pageArgs))
	end)

	-- Objectives and rewards show on the last page: the same card parts as the journal (owner 2026-12-07,
	-- Components/QuestCard: the open step, the checklist with counts, the quest items, the rewards in one row; "Return
	-- to: <NPC>" while talking to another NPC).
	local card = scope:Computed(function(use, s: Scope): Instance?
		local v = use(view)
		if not v or not use(lastPage) or v.mode == "later" then
			return nil
		end
		local rows = QuestText.rows(use, v.objectives, v.progress, v.turnIn)
		return QuestCard.new(s, use, {
			Id = v.row.id,
			Title = "",
			NoHead = true,
			Plain = true,
			Rows = rows,
			Summary = if rows.complete and v.mode ~= "active" then "" else nil,
			Where = if rows.complete and v.mode == "active" then QuestText.returnTo(use, rows) else nil,
			Objectives = v.objectives,
			Reward = v.reward,
			LayoutOrder = 3,
		})
	end)

	-- S101b: the answers under the page, or the given answer and the NPC's reply
	local answers = scope:Computed(function(use, s: Scope): Instance?
		local v = use(view)
		if not v or not use(onAnswers) or not v.say then
			return nil
		end
		local id = v.row.id
		local children: { Instance } = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }) :: any,
		}
		if v.said == nil then
			table.insert(
				children,
				s:New("TextLabel")({
					LayoutOrder = 0,
					Size = UDim2.new(1, 0, 0, 20),
					BackgroundTransparency = 1,
					Text = Text.get(use, "quest.say.pick"),
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
			for i, option in v.say.options do
				table.insert(
					children,
					Button(s, {
						LayoutOrder = i,
						Size = UDim2.new(1, 0, 0, 44),
						Variant = "secondary",
						Text = Text.get(use, `quest.{id}.say.{option.id}`),
						Disabled = s:Computed(function(use2): boolean
							return use2(saying)
						end),
						OnClick = function()
							answer(option.id)
						end,
					})
				)
			end
		else
			table.insert(
				children,
				s:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					TextWrapped = true,
					Text = Text.get(use, "quest.say.you", { answer = Text.get(use, `quest.{id}.say.{v.said}`) }),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
			table.insert(
				children,
				s:New("TextLabel")({
					LayoutOrder = 2,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					TextWrapped = true,
					RichText = true,
					Text = `<i>{Text.get(use, `quest.{id}.say.{v.said}.reply`)}</i>`,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
		end
		return s:New("Frame")({
			Name = "Answers",
			LayoutOrder = 2,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = children :: any,
		})
	end)

	local hasChoice = scope:Computed(function(use): boolean
		local v = use(view)
		return v ~= nil and v.mode == "turnIn" and v.choice ~= nil and #v.choice > 0
	end)
	-- Logic/WorldLayout: the portrait, the page and the reward choice of this device (above the footer's buttons)
	local layout = scope:Computed(function(use): WorldLayout.QuestDialog
		local device: WorldLayout.Device = WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact))
		return WorldLayout.questDialog(WorldLayout.CHROME, device, use(hasChoice))
	end)
	local function beside(top: number): Fusion.Computed<UDim2>
		return scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(layout).portrait.w + 14, top)
		end)
	end
	local besideSize = scope:Computed(function(use): UDim2
		return UDim2.new(1, -use(layout).portrait.w - 14, 0, 0)
	end)

	local choices = scope:Computed(function(use, s: Scope): { Instance }
		local v = use(view)
		local list: { Instance } = {}
		if not v or v.mode ~= "turnIn" or not v.choice then
			return list
		end
		for i, item in v.choice do
			table.insert(
				list,
				SelectableSlot(s, {
					Id = `sidechoice:{v.row.id}:{i}`,
					Item = item,
					Size = use(layout).slot,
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
		return list
	end)
	local function npcName(use: Fusion.Use): string
		local npcId = use(props.NpcId)
		local def = npcId and Npcs.get(npcId)
		return if def then Text.get(use, def.nameKey) else ""
	end

	local content = {
		scope:New("Frame")({
			Name = "Portrait",
			Size = scope:Computed(function(use): UDim2
				local portrait = use(layout).portrait
				return UDim2.fromOffset(portrait.w, portrait.h)
			end),
			BackgroundColor3 = Theme.Paper.Sunken,
			ClipsDescendants = true,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
				scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = 2 }),
				preview.frame,
			},
		}),
		scope:New("TextLabel")({
			Name = "Category",
			Position = beside(0),
			Size = scope:Computed(function(use): UDim2
				return use(besideSize) + UDim2.fromOffset(0, 18)
			end),
			BackgroundTransparency = 1,
			-- S135: a section label (upper case with the Polish letters, Caption, Label role)
			Text = scope:Computed(function(use): string
				local v = use(view)
				return if v then TextCase.upper(Text.get(use, `quest.tab.{v.row.category}`)) else ""
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Paper.Label,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		scope:New("TextLabel")({
			Name = "Title",
			Position = beside(18),
			Size = scope:Computed(function(use): UDim2
				return use(besideSize) + UDim2.fromOffset(0, 30)
			end),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local v = use(view)
				return if v then Text.get(use, v.title, resolveWith(use, v.titleArgs)) else ""
			end),
			-- owner 2026-12-07: one size (no TextScaled), cut at the end on one line like the journal's cards
			TextTruncate = Enum.TextTruncate.AtEnd,
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		scope:New("TextLabel")({
			Name = "Speaker",
			Position = beside(48),
			Size = scope:Computed(function(use): UDim2
				return use(besideSize) + UDim2.fromOffset(0, 22)
			end),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local v = use(view)
				local pageText = if v and #v.pages > 1
					then `  ·  {Text.get(use, "quest.page", { page = use(page), pages = #v.pages })}`
					else ""
				return `{npcName(use)}{pageText}`
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = Enum.TextXAlignment.Left,
		}),
		scope:New("ScrollingFrame")({
			Name = "Body",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(layout).bodyTop)
			end),
			Size = scope:Computed(function(use): UDim2
				local l = use(layout)
				return UDim2.new(1, 0, 1, -(l.bodyTop + l.choice))
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollBarThickness = 6,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 10) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 8),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				-- S98: an offer far below the character's level (the grey "!")
				scope:New("TextLabel")({
					LayoutOrder = 0,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					TextWrapped = true,
					Text = Text.T(scope, "quest.lowLevel"),
					Visible = scope:Computed(function(use): boolean
						local v = use(view)
						return v ~= nil and v.mode == "offer" and NpcMarks.isLow(v.row.level, use(level) or 1)
					end),
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				scope:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					TextWrapped = true,
					Text = bodyText,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextYAlignment = Enum.TextYAlignment.Top,
				}),
				answers :: any,
				card :: any,
			},
		}),
		scope:New("Frame")({
			Name = "Choice",
			-- at the bottom of the content, right over the footer
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.fromScale(0, 1),
			-- PC: the label over the slots; a phone: the label at the left, the slots beside it
			Size = scope:Computed(function(use): UDim2
				local l = use(layout)
				return UDim2.new(1, 0, 0, if l.choiceLabel > 0 then l.slot + 4 else l.slot + 16)
			end),
			BackgroundTransparency = 1,
			Visible = hasChoice,
			[Children] = {
				scope:New("TextLabel")({
					Size = scope:Computed(function(use): UDim2
						local l = use(layout)
						return if l.choiceLabel > 0 then UDim2.new(0, l.choiceLabel, 1, 0) else UDim2.new(1, 0, 0, 18)
					end),
					BackgroundTransparency = 1,
					Text = Text.T(scope, "quest.choose"),
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Heading,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				scope:New("Frame")({
					Position = scope:Computed(function(use): UDim2
						local l = use(layout)
						return if l.choiceLabel > 0
							then UDim2.fromOffset(l.choiceLabel + 8, 2)
							else UDim2.fromOffset(0, 16)
					end),
					Size = scope:Computed(function(use): UDim2
						local l = use(layout)
						return UDim2.new(1, -(if l.choiceLabel > 0 then l.choiceLabel + 8 else 0), 0, l.slot)
					end),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 14),
						}),
						choices :: any,
					},
				}),
			},
		}),
	}
	-- The footer, right-aligned: [Not now / Back]  [Next | Accept | Hand in]
	local footer = {
		Button(scope, {
			Name = "Back",
			LayoutOrder = 1,
			Size = UDim2.fromOffset(170, Theme.Size.ButtonHeight),
			Variant = "ghost",
			Text = scope:Computed(function(use): string
				local v = use(view)
				return Text.get(use, if v and v.mode == "offer" then "quest.notNow" else "quest.back")
			end),
			OnClick = props.Back,
		}),
		Button(scope, {
			Name = "Primary",
			LayoutOrder = 2,
			Size = UDim2.fromOffset(230, Theme.Size.ButtonHeight),
			Variant = "primary",
			Visible = scope:Computed(function(use): boolean
				local v = use(view)
				return v ~= nil and (not use(lastPage) or v.mode == "offer" or v.mode == "turnIn")
			end),
			Text = scope:Computed(function(use): string
				local v = use(view)
				if not use(lastPage) then
					return Text.get(use, "quest.next")
				end
				return Text.get(use, if v and v.mode == "turnIn" then "quest.turnIn" else "quest.accept")
			end),
			Disabled = scope:Computed(function(use): boolean
				local v = use(view)
				if use(busy) or use(mustAnswer) then
					return true
				end
				return v ~= nil and use(lastPage) and v.mode == "turnIn" and use(hasChoice) and use(picked) == nil
			end),
			OnClick = function()
				if Fusion.peek(mustAnswer) then
					return
				end
				if not Fusion.peek(lastPage) then
					Sounds.play("click")
					page:set(Fusion.peek(page) + 1)
					return
				end
				act()
			end,
		}),
	}
	return { Content = content, Footer = footer }
end

return QuestDialog
