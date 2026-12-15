--!strict
-- Quest journal (L): Main / Side / Daily tabs. Main: the active story quest (or the next one and where to get it),
-- the story so far as a list. Side (S27): the side quests by arc (arc name, "2/5"), every active one with its
-- objectives, "Track" (one tracked quest at a time: the story or a side quest) and "Abandon" (asks first); then the
-- quests on offer within reach of the level and where to get them. Daily: today's three contracts with progress and
-- the time to the reset. S98 (docs/DESIGN-15.md §3.1): one tab per category in Quests.CATEGORIES order on a scrolling
-- strip (six tabs on a phone): Contracts (only once Data/Quests/Contracts has any, S99), Bosses (the four Slayer
-- quests with their entry level, where to take them, progress and "Track", then the week's boss contract) and Weekly
-- (the week's three contracts and the countdown to Monday 00:00 UTC). S99: the hunting contracts tab ("Hunting"):
-- done / 99, the backlog, the active or next contract with "Track" and where to hand it in, the next three. S134k: every
-- active contract grouped by hunting ground ("Track" / "Abandon"), the Hunter's Marks, "Accept all" / "Hand in all" at
-- a giver (UI/NpcPresence) and the Huntmaster's shop, the contracts to take (folded) and the next three.
-- S159: the daily and weekly tabs show the set's progress and (daily) the streak, "Swap" on an open daily contract while
-- today's free reroll is left, and the set bonus under the contracts.
-- S102: the story tab names the chapter over the active or next quest (story.chapter.<n>), lets the player read the
-- offer pages again ("Recall the conversation", variants by earlier answers) and groups the story so far by chapter,
-- one row per quest with "▶" to watch its cutscenes again (only scenes already watched; props.Replay).
-- Owner 2026-10-21 (too many detailed descriptions): a quest card shows its title, objectives and rewards; the story
-- text (and "Recall the conversation") or the progress paragraph of a side / boss quest sit under "More" (Details),
-- rules behind an "i" (InfoTip).
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's tabs: the six tabs
-- are one scrolling Tabs row (WindowFrame.tabFit: less padding, then smaller text, then ‹ / ›), and the window is 680
-- wide (QuestController) so the Polish row fits whole at 1280x720; the list starts under the strip's own height.
-- Review 2026-11-11 ("Track", "Abandon", the pages and the givers' buttons 28-40 high on touch): every button of the
-- journal is a whole touch target on touch (Theme.Size.MinTouch) and ButtonHeightSmall on PC (`small`), its row too.

-- Owner 2026-12-07 ("każdy rodzaj questu inny interfejs, opisy i wgle wszystko nieczytelne"): every quest of every tab
-- is one Components/QuestCard: the category tag and the title, one line of what to do, the objectives as a checklist
-- with their counts, the rewards in one icon row, where to go with "◎ Map" (props.ShowOnMap) and the card's buttons,
-- and the story text (with "Recall the conversation") folded under "Story ›".

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local ContractActions = require(script.Parent.Parent.ContractActions)
local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Cutscenes = require(ReplicatedStorage.Shared.Logic.Cutscenes)
local Dailies = require(ReplicatedStorage.Shared.Logic.Dailies)
local Dialogue = require(ReplicatedStorage.Shared.Logic.Dialogue)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Modal = require(script.Parent.Parent.Components.Modal)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcPresence = require(script.Parent.Parent.NpcPresence)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local QuestCard = require(script.Parent.Parent.Components.QuestCard)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestText = require(script.Parent.Parent.QuestText)
local QuestTrack = require(script.Parent.Parent.QuestTrack)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local Section = require(script.Parent.Parent.Components.Section)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children = Fusion.Children

-- Owner 2026-10-22 (Studio: the 36 px "▶" did not hold its glyph): the story row's replay button, wide enough for
-- its glyph with the button's padding (tests/uifit.spec)
local REPLAY_WIDTH = 44
-- a card button's width (Track / Abandon / Swap)
local CARD_BUTTON = 130

type Scope = Fusion.Scope<typeof(Fusion)>

-- A small button's height: a whole touch target on touch, ButtonHeightSmall on PC (review 2026-11-11).
local small = QuestCard.buttonHeight

export type Props = {
	Tracked: Fusion.Value<boolean>,
	Focus: Fusion.Value<QuestTrack.Focus>,
	Track: (focus: QuestTrack.Focus) -> (),
	ShowModal: (spec: Modal.Spec) -> (),
	Replay: ((sceneId: string) -> ())?, -- S102: watch a story cutscene again (CutsceneController.Play)
	-- S134k: the selected tab (QuestController opens the journal on "contract" at a giver) and the Huntmaster's shop
	Tab: Fusion.Value<string>?,
	OpenShop: (() -> ())?,
	-- owner 2026-12-07: a card's "◎ Map" (the world map centred on the quest's target)
	ShowOnMap: ((target: QuestText.Target) -> ())?,
}

-- S102: whether a page key has text in both languages (page variants of `recall`).
-- Owner 2026-12-10: the quests of a category from the highest level to the lowest (a copy; ties by id).
local function byLevelDesc<T>(list: { T }): { T }
	local out = table.clone(list) :: { any }
	table.sort(out, function(a: any, b: any): boolean
		local la, lb = a.level or 0, b.level or 0
		if la ~= lb then
			return la > lb
		end
		return tostring(a.id) < tostring(b.id)
	end)
	return out :: any
end

local function hasText(key: string): boolean
	return Locale.has(key, "pl") and Locale.has(key, "en")
end

local function label(
	scope: Scope,
	order: number,
	text: Fusion.UsedAs<string>,
	font: Font,
	size: number,
	color: Color3
): Instance
	return scope:New("TextLabel")({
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

-- A group's heading over its cards (an arc, a hunting ground, the board's set): the name and a muted count.
local function heading(s: Scope, text: string, count: string?, done: boolean?): Instance
	local tail = if count then `  <font color="{Theme.hex(Theme.Paper.TextMuted)}">{count}</font>` else ""
	return label(
		s,
		0,
		`{text}{tail}`,
		Theme.Fonts.Display,
		Theme.TextSize.Body,
		if done then Theme.Paper.Success else Theme.Paper.Heading
	)
end

-- Owner 2026-10-21: a line with an "i" on its right that holds the longer text.
local function infoRow(scope: Scope, child: Instance, info: Fusion.UsedAs<string>): Instance
	(child :: any).Size = UDim2.new(1, -32, 0, 0)
	return scope:New("Frame")({
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			child,
			InfoTip.new(scope, {
				Text = info,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
			}),
		},
	})
end

-- S98: the tabs in Quests.CATEGORIES order; the contracts appear once S99 fills Data/Quests/Contracts.
local function tabIds(): { string }
	local ids = {}
	for _, category in Quests.CATEGORIES do
		if category ~= "contract" or #Quests.Contracts.list > 0 then
			table.insert(ids, category)
		end
	end
	return ids
end

-- Where an NPC stands (the target of "◎ Map" for a giver or the board).
local function npcTarget(npcId: string?): QuestText.Target?
	local npc = Npcs.get(npcId or "")
	return if npc then { map = npc.map, x = npc.position.x, z = npc.position.z, npc = npc.id } else nil
end

-- An NPC's name ("?" when unknown).
local function npcName(use: Fusion.Use, npcId: string?): string
	local npc = Npcs.get(npcId or "")
	return if npc then Text.get(use, npc.nameKey) else "?"
end

-- The checklist of one counted objective (the daily, weekly and boss contracts).
local function oneRow(use: Fusion.Use, objective: any, have: number, text: string?): QuestRows.List
	return QuestRows.build({ objective }, { have }, nil, function(o: any, n: number): string
		return text or QuestText.objective(use, o, n)
	end)
end

-- S159: the set bonus under a daily / weekly list: its title, the rewards while not taken (shards only when still due
-- on this account).
local function setBonusCard(
	s: Scope,
	use: Fusion.Use,
	id: string,
	reward: Quests.Reward,
	shardsDue: boolean,
	taken: boolean
): Instance
	local shown = table.clone(reward)
	if not shardsDue then
		shown.shards = nil
	end
	return QuestCard.new(s, use, {
		Id = id,
		Title = Text.get(use, "quest.set.bonus"),
		Status = if taken then Text.get(use, "quest.claimedButton") else nil,
		StatusTone = "muted",
		Muted = taken,
		Reward = if taken then nil else shown,
		LayoutOrder = 100,
	})
end

-- S159: one daily reroll (errors as a toast).
local function rerollDaily(index: number)
	task.spawn(function()
		local ok, err = Net.Invoke("DailyReroll", index)
		if not ok then
			Toast.push(Text.now(err or "error.internal"), "error")
		end
	end)
end

local function QuestJournal(scope: Scope, props: Props): Fusion.Child
	local tab: Fusion.Value<string> = props.Tab or (scope:Value("main") :: any)
	local availableOpen = scope:Value(false) -- S134k: the hunting contracts to take (folded)
	local ids = tabIds()
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local now = scope:Value(Clock.now())
	local accumulator = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator > 1 then
				accumulator = 0
				now:set(Clock.now())
			end
		end)
	)

	-- "◎ Map": the target is found on the click (the live state), nil without a map to show
	local function onMap(find: () -> QuestText.Target?): (() -> ())?
		local show = props.ShowOnMap
		if not show then
			return nil
		end
		return function()
			local target = find()
			if target then
				show(target)
			else
				Toast.push(Text.now("quest.card.noMap"), "info")
			end
		end
	end

	-- "Track" / "Untrack" of a card (`focus` nil = the story quest)
	local function trackButton(s: Scope, use: Fusion.Use, focus: QuestTrack.Focus): Instance
		local tracked = use(props.Tracked)
			and (
				if focus == nil
					then use(props.Focus) == nil
					else (use(props.Focus) ~= nil and (use(props.Focus) :: any).id == focus.id)
			)
		return Button(s, {
			Size = UDim2.fromOffset(CARD_BUTTON, small(use)),
			Variant = "secondary",
			TextSize = Theme.TextSize.Small,
			Text = Text.get(use, if tracked then "quest.untrack" else "quest.track"),
			OnClick = function()
				if tracked then
					if focus == nil then
						props.Tracked:set(false)
					else
						props.Track(nil)
					end
				else
					props.Track(focus)
				end
			end,
		})
	end

	-- "Abandon" of an active side (or boss) quest (asks first).
	local function abandonButton(s: Scope, use: Fusion.Use, id: string): Instance
		return Button(s, {
			Size = UDim2.fromOffset(CARD_BUTTON, small(use)),
			Variant = "ghost",
			TextSize = Theme.TextSize.Small,
			Text = Text.get(use, "quest.abandon"),
			OnClick = function()
				props.ShowModal({
					Title = Text.now("quest.abandonTitle"),
					Message = Text.now("quest.abandonText", { title = Text.now(`quest.{id}.title`) }),
					ConfirmText = Text.now("quest.abandon"),
					CancelText = Text.now("quest.back"),
					Variant = "danger",
					OnConfirm = function(): (boolean, string?)
						local ok, err = Net.Invoke("SideAbandon", id)
						if not ok then
							return false, Text.now(err or "error.internal")
						end
						return true, nil
					end,
				})
			end,
		})
	end

	-- An active side or boss quest's card.
	local function activeSideCard(s: Scope, use: Fusion.Use, q: any, quest: Quests.SideQuest, entry: any): Instance
		local rows = QuestText.rows(use, quest.objectives, entry.progress, quest.turnIn)
		return QuestCard.new(s, use, {
			Id = quest.id,
			Category = Quests.categoryOf(quest.id),
			Title = Text.get(use, `quest.{quest.id}.title`),
			Rows = rows,
			Objectives = quest.objectives,
			Reward = quest.reward,
			Where = if rows.complete then QuestText.returnTo(use, rows) else nil,
			OnMap = onMap(function()
				local live = SideQuests.activeOf(State.Get({ "character", "quests" }))[quest.id]
				return QuestText.sideTarget(quest, live or entry, State.Get({ "character", "level" }), q)
			end),
			Actions = {
				trackButton(s, use, { kind = "side", id = quest.id }),
				abandonButton(s, use, quest.id),
			},
			Story = Text.get(use, `quest.{quest.id}.progress`),
		})
	end

	-- A quest to take at an NPC: muted, where to get it and "◎ Map" to the giver.
	local function offerCard(
		s: Scope,
		use: Fusion.Use,
		id: string,
		category: string,
		where: string,
		giver: string?,
		status: string?
	): Instance
		return QuestCard.new(s, use, {
			Id = `offer:{id}`,
			Category = category,
			Title = Text.get(use, `quest.{id}.title`),
			Status = status,
			Where = where,
			Muted = true,
			OnMap = if giver
				then onMap(function()
					return npcTarget(giver)
				end)
				else nil,
		})
	end

	-- S98: a daily or weekly contract list, one card each.
	local function contractCards(
		s: Scope,
		use: Fusion.Use,
		list: { any },
		prefix: string,
		reward: Quests.Reward,
		into: { Instance },
		reroll: ((index: number) -> ())? -- S159: "Swap" on the daily contracts that may be rerolled
	)
		for i, entry in list do
			local done = entry.progress >= entry.objective.n
			local actions: { Instance } = {}
			if reroll and not done then
				table.insert(
					actions,
					Button(s, {
						Size = UDim2.fromOffset(CARD_BUTTON, small(use)),
						Variant = "ghost",
						TextSize = Theme.TextSize.Small,
						Text = `⇄ {Text.get(use, "quest.reroll")}`,
						OnClick = function()
							reroll(i)
						end,
					})
				)
			end
			table.insert(
				into,
				QuestCard.new(s, use, {
					Id = `{prefix}{i}`,
					LayoutOrder = i,
					Category = prefix,
					Title = Text.get(use, `{prefix}.{entry.template}.title`),
					Status = if entry.claimed
						then Text.get(use, "quest.claimedButton")
						elseif done then Text.get(use, "quest.card.ready")
						else nil,
					StatusTone = if entry.claimed then "muted" else "success",
					Summary = if done and not entry.claimed then Text.get(use, "quest.tracker.collect") else nil,
					SummaryTone = "success",
					Rows = oneRow(use, entry.objective, entry.progress),
					Reward = if entry.claimed then nil else reward,
					Muted = entry.claimed,
					OnMap = if done and not entry.claimed
						then onMap(function()
							return npcTarget(Contracts.BOARD)
						end)
						else nil,
					Actions = actions,
				})
			)
		end
	end

	local content = scope:Computed(function(use, s: Scope): { Instance }
		local q = use(quests)
		local list = {}
		if type(q) ~= "table" then
			return list
		end
		local order = 0
		local function add(item: Instance?)
			if item then
				order += 1
				(item :: any).LayoutOrder = order
				table.insert(list, item)
			end
		end
		local lvl = use(level) or 1
		if use(tab) == "main" then
			local main = q.main
			local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
			-- S102: the chapter of the active or next quest
			local current = quest or QuestLogic.nextMain(q.mainDone or 0, lvl)
			if current then
				add(heading(s, Text.get(use, `story.chapter.{Quests.Main.chapterOf(current.id)}`)))
			end
			if quest and main then
				-- S102: the offer pages again (with the variants of earlier answers), inside the story fold
				local extra: { Instance }? = nil
				local pages = quest.pages
				if pages then
					local storyQuest = quest
					extra = {
						Button(s, {
							Size = UDim2.fromOffset(220, small(use)),
							Variant = "ghost",
							TextSize = Theme.TextSize.Small,
							Text = Text.get(use, "quest.journal.pages"),
							OnClick = function()
								local saved = State.Get({ "character", "quests" })
								local texts: { string } = {}
								for i = 1, pages do
									-- owner 2026-11-10: a page split into parts (Logic/Dialogue.parts) reads whole here
									local key = Dialogue.pageKey(storyQuest, `p{i}`, saved, hasText)
									table.insert(texts, Dialogue.whole(key, nil, Fusion.peek(Text.Lang)))
								end
								props.ShowModal({
									Title = Text.now(`quest.{storyQuest.id}.title`),
									Message = table.concat(texts, "\n\n"),
									ConfirmText = Text.now("quest.back"),
								})
							end,
						}),
					}
				end
				-- S29: every objective stays (finished ones green), then "Return to: <NPC>" (Logic/QuestRows)
				local rows = QuestText.rows(use, quest.objectives, main.progress, quest.turnIn)
				local mainQuest = quest
				add(QuestCard.new(s, use, {
					Id = quest.id,
					Category = "main",
					Title = Text.get(use, `quest.{quest.id}.title`),
					Rows = rows,
					Objectives = quest.objectives,
					Reward = quest.reward,
					Where = if rows.complete
						then QuestText.returnTo(use, rows)
						else Text.get(use, "quest.journal.giver", { npc = npcName(use, quest.giver) }),
					OnMap = onMap(function()
						local live = State.Get({ "character", "quests" })
						local m = if type(live) == "table" then live.main else nil
						if type(m) ~= "table" or m.id ~= mainQuest.id then
							return nil
						end
						return QuestText.target(
							mainQuest,
							m.progress or {},
							State.Get({ "character", "level" }),
							live,
							m.used
						)
					end),
					Actions = { trackButton(s, use, nil) },
					Story = Text.get(use, `quest.{quest.id}.text`),
					StoryExtra = extra,
				}))
			else
				local nextQuest, ready = QuestLogic.nextMain(q.mainDone or 0, lvl)
				if nextQuest then
					add(
						offerCard(
							s,
							use,
							nextQuest.id,
							"main",
							if ready
								then Text.get(use, "quest.getFrom", { npc = npcName(use, nextQuest.giver) })
								else Text.get(
									use,
									"quest.nextAt",
									{ level = nextQuest.level - Quests.Main.LEVEL_SLACK }
								),
							if ready then nextQuest.giver else nil,
							if ready
								then nil
								else Text.get(
									use,
									"quest.card.level",
									{ level = nextQuest.level - Quests.Main.LEVEL_SLACK }
								)
						)
					)
				else
					add(heading(s, Text.get(use, "quest.storyDone")))
				end
			end
			-- Story so far (S102: by chapter, one row per quest, "▶" for its watched cutscenes). Owner 2026-11-10 (UI plan
			-- E, up to 70 rows): a Section folded by default, the choice saved on the account (Data/Folds/World)
			local doneCount = math.min(q.mainDone or 0, #Quests.Main.list)
			local history: { Instance } = {}
			local scenes: { [string]: boolean } = if type(q.scenes) == "table" then q.scenes else {}
			local chapter = 0
			for i = 1, doneCount do
				local finished = Quests.Main.list[i]
				local n = Quests.Main.chapterOf(finished.id)
				if n ~= chapter then
					chapter = n
					table.insert(
						history,
						label(
							s,
							i * 2,
							Text.get(use, `story.chapter.{n}`),
							Theme.Fonts.BodyBold,
							Theme.TextSize.Small,
							Theme.Paper.TextMuted
						)
					)
				end
				local watched: { string } = {}
				for _, id in Cutscenes.ofQuest(finished.id) do
					if scenes[id] == true then
						table.insert(watched, id)
					end
				end
				local replay = props.Replay
				local button = if #watched > 0 and replay
					then Button(s, {
						Name = "Replay",
						Size = UDim2.fromOffset(REPLAY_WIDTH, small(use)),
						Position = UDim2.fromScale(1, 0),
						AnchorPoint = Vector2.new(1, 0),
						Variant = "ghost",
						Text = "▶",
						TextSize = Theme.TextSize.Small,
						OnClick = function()
							-- several scenes of one quest play one after another (the controller queues replays)
							for _, id in watched do
								replay(id)
							end
						end,
					})
					else nil
				if button then
					Tooltip.attach(s, button :: GuiObject, Text.T(s, "quest.journal.replay"))
				end
				table.insert(
					history,
					s:New("Frame")({
						LayoutOrder = 1 + i * 2,
						-- the line, or the button's height when it has "▶"
						Size = UDim2.new(1, 0, 0, if button then small(use) else 28),
						BackgroundTransparency = 1,
						[Children] = {
							s:New("TextLabel")({
								Size = UDim2.new(1, if button then -(REPLAY_WIDTH + 8) else 0, 1, 0),
								BackgroundTransparency = 1,
<<<<<<< HEAD
								Text = `✓ {Text.get(use, `quest.{finished.id}.title`)}`,
=======
								Text = `✔ {Text.get(use, `quest.{finished.id}.title`)}`,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
								TextTruncate = Enum.TextTruncate.AtEnd,
								FontFace = Theme.Fonts.Body,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Paper.TextMuted,
								TextXAlignment = Enum.TextXAlignment.Left,
							}),
							button :: any,
						} :: any,
					})
				)
			end
			if doneCount > 0 then
				add(Section.new(s, {
					Id = "journalHistory",
					Title = Text.T(s, "quest.history"),
					Padding = 2,
					Children = history,
				}))
			end
		elseif use(tab) == "side" then
			local active = SideQuests.activeOf(q)
			local anything = false
			-- owner 2026-11-10 (UI plan E): an arc with every quest done and nothing to take folds with the others
			local finishedArcs: { Instance } = {}
			for _, arc in Quests.Side.ARCS do
				local done, total = SideQuests.arcProgress(q, arc)
				-- owner 2026-12-10: a category's quests from the highest level to the lowest
				local arcQuests: { Quests.SideQuest } = byLevelDesc(Quests.Side.byArc[arc] or {})
				local shown: { Instance } = {}
				for _, quest in arcQuests do
					local entry = active[quest.id]
					if type(entry) == "table" then
						table.insert(shown, activeSideCard(s, use, q, quest, entry))
					end
				end
				-- On offer now: where to get them.
				for _, quest in arcQuests do
					if SideQuests.canAccept(q, lvl, quest) then
						table.insert(
							shown,
							offerCard(
								s,
								use,
								quest.id,
								"side",
								Text.get(use, "quest.getFrom", { npc = npcName(use, quest.giver) }),
								quest.giver
							)
						)
					end
				end
				if #shown > 0 or done > 0 then
					anything = true
					local header = heading(s, Text.get(use, `quest.arc.{arc}`), `{done}/{total}`, done == total)
					if done == total and #shown == 0 then
						local inSection: any = header
						inSection.LayoutOrder = #finishedArcs + 1
						table.insert(finishedArcs, header)
					else
						add(header)
						for _, item in shown do
							add(item)
						end
					end
				end
			end
			if #finishedArcs > 0 then
				add(Section.new(s, {
					Id = "journalArcsDone",
					Title = Text.T(s, "quest.side.arcsDone", { n = #finishedArcs }),
					Padding = 2,
					Children = finishedArcs,
				}))
			end
			if not anything then
				add(
					label(
						s,
						0,
						Text.get(use, "quest.side.none"),
						Theme.Fonts.Body,
						Theme.TextSize.Small,
						Theme.Paper.TextMuted
					)
				)
			end
			local count =
				Text.get(use, "quest.side.count", { n = SideQuests.activeCount(q), max = Config.SideQuest.maxActive })
			add(label(s, 0, count, Theme.Fonts.Body, Theme.TextSize.Small, Theme.Paper.TextMuted))
		elseif use(tab) == "boss" then
			local active = SideQuests.activeOf(q)
			local done = 0
			for _, quest in Quests.Boss.list do
				done += if SideQuests.isDone(q, quest.id) then 1 else 0
			end
			add(heading(s, Text.get(use, "quest.arc.bosses"), `{done}/{#Quests.Boss.list}`, done == #Quests.Boss.list))
			for _, quest in byLevelDesc(Quests.Boss.list) do
				local entry = active[quest.id]
				if SideQuests.isDone(q, quest.id) then
					add(
						label(
							s,
							0,
<<<<<<< HEAD
							`✓ {Text.get(use, `quest.{quest.id}.title`)}`,
=======
							`✔ {Text.get(use, `quest.{quest.id}.title`)}`,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
							Theme.Fonts.BodyMedium,
							Theme.TextSize.Small,
							Theme.Paper.Success
						)
					)
				elseif type(entry) == "table" then
					add(activeSideCard(s, use, q, quest, entry))
				else
					-- to take from the scout of the boss's region (giver = "scout_<region>")
					local map = Maps.get(string.sub(quest.giver, 7))
					add(
						offerCard(
							s,
							use,
							quest.id,
							"boss",
							Text.get(
								use,
								"quest.boss.takeAt",
								{ region = if map then Text.get(use, map.nameKey) else "?" }
							),
							quest.giver,
							Text.get(use, "quest.card.level", { level = SideQuests.minLevel(quest) })
						)
					)
				end
			end
			-- the week's boss contract (none below the first boss's entry level)
			local weekly = q.weekly
			local contract = if type(weekly) == "table" then weekly.boss else nil
			if type(contract) == "table" then
				local n = Quests.Weekly.bossContract.n
				local boss = Bosses.get(contract.boss)
				local bossArgs = { boss = if boss then Text.get(use, boss.nameKey) else "?", n = n }
				local have = math.min(contract.progress, n)
				local finished = contract.progress >= n
				-- owner 2026-10-21: one short line, the captaincy's words behind the "i"
				add(QuestCard.new(s, use, {
					Id = "bossContract",
					Category = "weekly",
					Title = Text.get(use, "quest.bossContract.title"),
					Info = Text.get(use, "quest.bossContract.text", bossArgs),
					Status = if contract.claimed
						then Text.get(use, "quest.claimedButton")
						elseif finished then Text.get(use, "quest.card.ready")
						else nil,
					StatusTone = if contract.claimed then "muted" else "success",
					Summary = if finished and not contract.claimed
						then Text.get(use, "quest.tracker.collect")
						else Text.get(use, "quest.bossContract.text.short", bossArgs),
					SummaryTone = if finished then "success" else "text",
					Rows = oneRow(
						use,
						{ type = "boss", n = n, boss = contract.boss },
						have,
						Text.get(use, "quest.bossContract.progress", { have = have, n = n })
					),
					Reward = if contract.claimed then nil else Quests.Weekly.bossReward(lvl),
					Muted = contract.claimed == true,
				}))
			end
		elseif use(tab) == "weekly" then
			local weekly = q.weekly
			local week = Time.weekNumber(use(now))
			local days, hours = Time.split(Time.weekStart(week + 1) - use(now))
			local p = Dailies.progress(if type(weekly) == "table" then weekly.list else nil)
			add(
				heading(
					s,
					Text.get(use, "quest.set.weekly", { done = p.complete, total = p.total }),
					Text.get(use, "quest.weeklyReset", { days = days, hours = hours })
				)
			)
			local cards: { Instance } = {}
			contractCards(
				s,
				use,
				(if type(weekly) == "table" then weekly.list else {}) or {},
				"weekly",
				Quests.Weekly.reward(lvl),
				cards
			)
			for _, card in cards do
				add(card)
			end
			if p.total > 0 then
				local state = Dailies.sanitize(use(State.Value({ "account", "dailies" })))
				add(
					setBonusCard(
						s,
						use,
						"weeklyBonus",
						Quests.Weekly.bonus(lvl),
						Dailies.weekShardsDue(state, (weekly :: any).week or 0, lvl),
						(weekly :: any).bonus == true
					)
				)
			end
		elseif use(tab) == "contract" then
			-- S99 / S134k: the hunting contracts: done / 99, the Hunter's Marks, the active and finished counts; at a
			-- giver "Accept all" / "Hand in all" (and the Huntmaster's shop), elsewhere where to go; the active contracts
			-- grouped by map, then hunting ground (finished first, "Track" / "Abandon"), the ones to take (folded) and
			-- the next three above the level
			local function lookup(key: string, args: { [string]: any }?): string
				return Text.get(use, key, args)
			end
			local state = Contracts.stateOf(q)
			local npcId = use(NpcPresence.Current)
			local atGiver = npcId ~= nil and Contracts.isAnyGiver(npcId)
			local active = Contracts.activeList(state)
			local ready = Contracts.complete(state)
			add(
				heading(
					s,
					Text.get(
						use,
						"contract.doneCount",
						{ done = Contracts.doneCount(state), max = Quests.Contracts.MAX_LEVEL }
					),
					Text.get(use, "contract.marks", { n = state.marks })
				)
			)
			add(
				label(
					s,
					0,
					Text.get(use, "contract.counts", { active = #active, ready = #ready }),
					Theme.Fonts.BodyMedium,
					Theme.TextSize.Small,
					Theme.Paper.TextMuted
				)
			)
			if Contracts.allDone(state) then
				add(
					label(
						s,
						0,
						Text.get(use, "contract.allDone"),
						Theme.Fonts.Body,
						Theme.TextSize.Small,
						Theme.Paper.Success
					)
				)
			end
			-- the giver's buttons (or where they are)
			if atGiver and npcId then
				local canTake = #Contracts.acceptable(state, lvl, npcId)
				local canHand = #Contracts.ready(state, npcId)
				local buttons: { any } = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						Padding = UDim.new(0, 8),
						Wraps = true,
					}),
					Button(s, {
						Size = UDim2.fromOffset(190, small(use)),
						Variant = "primary",
						Disabled = canTake == 0,
						Text = Text.get(use, "contract.acceptAll", { n = canTake }),
						OnClick = function()
							ContractActions.acceptAll(npcId)
						end,
					}),
					Button(s, {
						Size = UDim2.fromOffset(190, small(use)),
						Variant = "primary",
						Disabled = canHand == 0,
						Text = Text.get(use, "contract.turnInAll", { n = canHand }),
						OnClick = function()
							ContractActions.turnInAll(npcId)
						end,
					}),
				}
				if npcId == Contracts.HUNTMASTER and props.OpenShop then
					local open = props.OpenShop
					table.insert(
						buttons,
						Button(s, {
							Size = UDim2.fromOffset(190, small(use)),
							Variant = "secondary",
							Text = Text.get(use, "huntshop.title"),
							OnClick = function()
								open()
							end,
						})
					)
				end
				add(s:New("Frame")({
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = buttons :: any,
				}))
			else
				add(
					infoRow(
						s,
						label(
							s,
							0,
							Text.get(use, "contract.whereTurnIn.short"),
							Theme.Fonts.BodyBold,
							Theme.TextSize.Small,
							Theme.Paper.Heading
						),
						Text.get(use, "contract.whereTurnIn")
					)
				)
			end
			-- the active contracts by map, then hunting ground (owner 2026-12-10: highest level first, the last map first;
			-- finished first in a ground)
			type Group = { area: string, map: string, list: { Contracts.Taken } }
			local groups: { Group } = {}
			local byArea: { [string]: Group } = {}
			for _, taken in active do
				local g: Group? = byArea[taken.contract.area]
				if not g then
					local made: Group = { area = taken.contract.area, map = taken.contract.map, list = {} }
					byArea[taken.contract.area] = made
					table.insert(groups, made)
					g = made
				end
				table.insert((g :: Group).list, taken)
			end
			local MAP_ORDER = { meadows = 1, duskwood = 2, ashen = 3, frostpeak = 4 }
			table.sort(groups, function(a, b)
				local ma, mb = MAP_ORDER[a.map] or 9, MAP_ORDER[b.map] or 9
				if ma ~= mb then
					return ma > mb
				end
				return a.list[1].contract.level > b.list[1].contract.level
			end)
			for _, g in groups do
				table.sort(g.list, function(a, b)
					local da, db = Contracts.isTakenComplete(a), Contracts.isTakenComplete(b)
					if da ~= db then
						return da
					end
					return a.contract.level > b.contract.level
				end)
				local area = Areas.areaById(g.area)
				add(heading(
					s,
					Text.get(use, "contract.group", {
						area = if area then Text.get(use, area.nameKey) else "?",
						lv = if area then `{area.lv[1]}–{area.lv[2]}` else "?",
					}),
					`({#g.list})`
				))
				for _, taken in g.list do
					local contract = taken.contract
					local done = Contracts.isTakenComplete(taken)
					local actions: { Instance } = {
						trackButton(s, use, { kind = "contract", id = contract.id }),
					}
					if not done then
						table.insert(
							actions,
							Button(s, {
								Size = UDim2.fromOffset(CARD_BUTTON, small(use)),
								Variant = "ghost",
								TextSize = Theme.TextSize.Small,
								Text = Text.get(use, "contract.abandon"),
								OnClick = function()
									props.ShowModal({
										Title = Text.now("contract.abandonTitle"),
										Message = Text.now("contract.abandonText", {
											objective = QuestText.contractObjective(Text.now, contract),
										}),
										ConfirmText = Text.now("contract.abandon"),
										CancelText = Text.now("quest.back"),
										Variant = "danger",
										OnConfirm = function(): (boolean, string?)
											local ok, err = Net.Invoke("ContractAbandon", contract.level)
											if not ok then
												return false, Text.now(err or "error.internal")
											end
											return true, nil
										end,
									})
								end,
							})
						)
					end
					add(QuestCard.new(s, use, {
						Id = contract.id,
						Category = "contract",
						Title = `{contract.level}. {QuestText.contractMonster(lookup, contract)}`,
						Status = if done
							then Text.get(use, "quest.card.ready")
							else Text.get(use, "quest.card.level", { level = contract.level }),
						StatusTone = if done then "success" else "muted",
<<<<<<< HEAD
						Summary = if done then `✓ {Text.get(use, "contract.whereTurnIn.short")}` else nil,
=======
						Summary = if done then `✔ {Text.get(use, "contract.whereTurnIn.short")}` else nil,
>>>>>>> 051b789 (Cleanup: remove 29 functions nothing calls (game, tests, tools), docs/STUDIO-PORZADKI.md (unused place folders for the owner), CLAUDE.md points to MAPA-KODU and NetCall)
						SummaryTone = "success",
						Rows = QuestText.rows(use, contract.objectives, taken.entry.progress),
						Reward = contract.reward,
						OnMap = onMap(function()
							return QuestText.contractTarget(
								contract,
								taken.entry,
								lvl,
								State.Get({ "character", "location", "map" })
							)
						end),
						Actions = actions,
					}))
				end
			end
			-- to take (folded): every contract up to the level not taken yet
			local eligible = Contracts.eligible(state, lvl)
			table.sort(eligible, function(a, b)
				return a.level > b.level
			end)
			if #eligible > 0 then
				local open = use(availableOpen)
				add(Button(s, {
					Size = UDim2.new(1, 0, 0, small(use)),
					Variant = "ghost",
					Text = `{if open then "▼" else "▶"} {Text.get(use, "contract.available", { n = #eligible })}`,
					OnClick = function()
						availableOpen:set(not Fusion.peek(availableOpen))
					end,
				}))
				if open then
					for _, contract in eligible do
						local here = atGiver and npcId ~= nil and Contracts.isGiver(npcId, contract)
						local giver = npcId
						add(s:New("Frame")({
							Size = UDim2.new(1, 0, 0, small(use) + 4),
							BackgroundTransparency = 1,
							[Children] = {
								s:New("TextLabel")({
									Size = UDim2.new(1, if here then -120 else 0, 1, 0),
									BackgroundTransparency = 1,
									Text = `{contract.level}. {QuestText.contractObjective(lookup, contract)}`,
									TextWrapped = true,
									TextTruncate = Enum.TextTruncate.AtEnd,
									FontFace = Theme.Fonts.Body,
									TextSize = Theme.TextSize.Small,
									TextColor3 = Theme.Paper.Text,
									TextXAlignment = Enum.TextXAlignment.Left,
								}),
								(if here and giver
									then Button(s, {
										AnchorPoint = Vector2.new(1, 0.5),
										Position = UDim2.fromScale(1, 0.5),
										Size = UDim2.fromOffset(110, small(use)),
										Variant = "secondary",
										Text = Text.get(use, "contract.accept"),
										OnClick = function()
											ContractActions.acceptOne(giver, contract.level)
										end,
									})
									else nil) :: any,
							} :: any,
						}))
					end
				end
			end
			-- the next three above the level (a mark on every 10th)
			local upcoming = Contracts.upcoming(state, lvl, 3)
			if #upcoming > 0 then
				local lines = { `<b>{Text.get(use, "contract.upcoming")}</b>` }
				for _, c in upcoming do
					local line = `{c.level}. {QuestText.contractObjective(lookup, c)}`
					if c.reward.items then
						line ..= `  <font color="{Theme.hex(Theme.Paper.Heading)}">◆ {Text.get(
							use,
							"contract.milestone"
						)}</font>`
					end
					table.insert(lines, line)
				end
				add(
					label(
						s,
						0,
						table.concat(lines, "\n"),
						Theme.Fonts.Body,
						Theme.TextSize.Small,
						Theme.Paper.TextMuted
					)
				)
			end
		else
			local daily = q.daily
			local today = Time.dayNumber(use(now))
			local state = Dailies.sanitize(use(State.Value({ "account", "dailies" })))
			local p = Dailies.progress(if type(daily) == "table" then daily.list else nil)
			local streak = Dailies.streakNow(state, today)
			-- owner 2026-10-21: the reroll rule behind the "i" of the status line
			local status = heading(
				s,
				Text.get(use, "quest.set.daily", { done = p.complete, total = p.total }),
				Text.get(use, "quest.dailyReset", { time = Time.format((today + 1) * 86400 - use(now)) })
					.. " · "
					.. (
						if streak > 0
							then Text.get(use, "quest.set.streak", { n = streak })
							else Text.get(use, "quest.set.streakNone")
					)
			)
			add(infoRow(s, status, Text.get(use, "quest.reroll.hint")))
			local cards: { Instance } = {}
			contractCards(
				s,
				use,
				(if type(daily) == "table" then daily.list else {}) or {},
				"daily",
				Quests.Daily.reward(lvl),
				cards,
				if type(daily) == "table" and (daily.swaps or 0) < Quests.Daily.REROLLS
					then function(index: number)
						rerollDaily(index)
					end
					else nil
			)
			for _, card in cards do
				add(card)
			end
			if p.total > 0 then
				add(
					setBonusCard(
						s,
						use,
						"dailyBonus",
						Quests.Daily.bonus(lvl, Dailies.nextStreak(state, today)),
						Dailies.dayShardsDue(state, today, lvl),
						(daily :: any).bonus == true
					)
				)
			end
		end
		return list
	end)

	-- S98: a remembered tab that is not shown goes back to the story
	if not table.find(ids, Fusion.peek(tab)) then
		tab:set("main")
	end
	local tabList = {}
	for _, id in ids do
		table.insert(tabList, { id = id, label = Text.T(scope, `quest.tab.{id}`) })
	end

	-- the list under the strip (its scroll bar's room) and the selected tab's frame
	local stripBottom = WindowFrame.tabStrip(true).height + WindowFrame.TAB_EDGE
	return {
		Tabs(scope, {
			Selected = tab,
			Tabs = tabList,
			Scroll = true,
		}),
		scope:New("ScrollingFrame")({
			Position = UDim2.fromOffset(0, stripBottom),
			Size = UDim2.new(1, 0, 1, -stripBottom),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 10),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				content :: any,
			},
		}),
	}
end

return QuestJournal
