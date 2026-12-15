--!strict
-- Quest journal (L). Q-dziennik (audit docs/zespol/questy/R01/dziennik.md, mock-up img/dziennik.png; SPOJNE §3-§8):
-- three columns on PC and a tablet: the stone tabs with their counts on the left, one row per quest in the middle, the
-- chosen quest's details on the right. A phone shows the tabs as icons on top and the list and the details as two
-- screens (a row opens the details, "‹" goes back).
--
-- Tabs (Logic/QuestRows.TABS): "Teraz" (the default: everything under way from every kind, "To hand in" on top, then
-- "Under way", then the quests to take on this map folded), "Fabuła" (the story quest, active or next), "Poboczne"
-- (the active ones n/10, then the offers folded), "Ogłoszenia" (the board's notices, "Dziś" and "Tydzień" with the set
-- bonuses), "Łowy" (the hunting contracts: the counts, a giver's buttons, the active ones, the ones to take folded, the
-- next three), "Bossowie" (the four Slayer quests and the week's boss contract) and "Kronika" (the finished story by
-- chapter with "▶" for the watched cutscenes, the side arcs and the bosses beaten, with the finish dates the server
-- keeps since Q-dziennik in character.quests.chronicle).
--
-- A row (QuestCard.row): the kind's colour stripe (Theme.Mark.*, no category tag), the title, one line (the "Now" goal
-- line, QuestText.goalLine, or "Return to: <NPC>" in green once ready), the count and the land with its distance. One
-- sort rule everywhere (QuestRows.journalSort): ready to hand in, the led quest, the followed ones, the rest by the
-- level nearest the player's, the quests above the level muted at the bottom with their "Lv N" shown once.
-- The details: the chapter / arc over the title, the "TERAZ" box (QuestCard.nowBox: the goal line and where it is with
-- its distance and direction), "◎ Prowadź" (amber, QuestController.Track: the one led quest) and "★ Śledź"
-- (QuestController.Follow, the story plus Config.Quest.followMax), "⋯" with "Idź do", "◎ Mapa", "Zamień" and
-- "Porzuć" (asks first); then the checklist, the rewards and the story folded with "Przypomnij rozmowę".
--
-- Earlier history kept: S27 side quests, S98 categories, S99 / S134k hunting contracts, S102 chapters and replays,
-- S159 sets, rerolls and streaks, owner 2026-12-07 one QuestCard for every kind, review 2026-11-11 touch buttons.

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
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local QuestCard = require(script.Parent.Parent.Components.QuestCard)
local QuestFocus = require(ReplicatedStorage.Shared.Logic.QuestFocus)
local QuestGoal = require(ReplicatedStorage.Shared.Logic.QuestGoal)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local QuestRows = require(ReplicatedStorage.Shared.Logic.QuestRows)
local QuestText = require(script.Parent.Parent.QuestText)
local QuestTrack = require(script.Parent.Parent.QuestTrack)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local Section = require(script.Parent.Parent.Components.Section)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- Owner 2026-10-22 (Studio: the 36 px "▶" did not hold its glyph): the replay button, wide enough for its glyph
local REPLAY_WIDTH = 44
-- the details panel's buttons: "◎ Prowadź", "★ Śledź" and the square "⋯"
local LEAD_WIDTH = 150
local FOLLOW_WIDTH = 140
local MORE_WIDTH = 44
-- a phone's icon tab: the glyph over its count
local TAB_GLYPH: { [string]: string } = {
	now = "◉",
	main = "✦",
	side = "❖",
	notices = "☰",
	contract = "⚔",
	boss = "☠",
	chronicle = "✎",
}

-- A small button's height: a whole touch target on touch, ButtonHeightSmall on PC (review 2026-11-11).
local small = QuestCard.buttonHeight

export type Props = {
	Tracked: Fusion.Value<boolean>,
	Focus: Fusion.Value<QuestTrack.Focus>,
	Track: (focus: QuestTrack.Focus) -> (), -- "◎ Prowadź" (QuestController.Track)
	Follow: ((focus: QuestTrack.Focus, on: boolean) -> boolean)?, -- "★ Śledź" (QuestController.Follow)
	ShowModal: (spec: Modal.Spec) -> (),
	Replay: ((sceneId: string) -> ())?, -- S102: watch a story cutscene again (CutsceneController.Play)
	-- the selected tab (QuestController: "now" on every opening, "contract" at a hunting giver) and the Huntmaster's shop
	Tab: Fusion.Value<string>?,
	OpenShop: (() -> ())?,
	ShowOnMap: ((target: QuestText.Target) -> ())?, -- "◎ Mapa": the world map on the quest's target
	GoTo: ((target: QuestText.Target) -> ())?, -- "Idź do": the walk to the quest's target
}

-- One entry of the "⋯" menu (or the details' main button of a quest that cannot be led).
type Action = { text: string, run: () -> (), danger: boolean? }

-- One quest (or chronicle entry) of the journal: what its row, its sort and its details need.
type Item = {
	key: string, -- unique in the journal (QuestFocus keys for the quests that can be led)
	kind: string, -- "main" | "side" | "boss" | "contract" | "daily" | "weekly" | "chronicle"
	level: number?,
	ready: boolean?,
	active: boolean?,
	led: boolean?,
	followed: boolean?,
	title: string,
	line: string?,
	lineTone: string?,
	progress: string?,
	muted: boolean?,
	caption: string?, -- over the title in the details (the chapter, the arc, the kind)
	status: string?, -- at the title's right in the details ("Lv 24")
	now: string?, -- the "TERAZ" box's line (nil: no box)
	nowCaption: string?,
	target: QuestText.Target?,
	focus: QuestTrack.Focus,
	leadable: boolean,
	rows: QuestRows.List?,
	objectives: { Quests.Objective }?,
	reward: Quests.Reward?,
	where: string?,
	story: string?,
	pages: Quests.MainQuest?, -- "Przypomnij rozmowę" of the active story quest
	menu: { Action },
	primary: Action?,
	body: ((s: Scope, use: Fusion.Use) -> { Instance })?, -- a chronicle entry's own details
}

-- A titled group of rows ("To hand in", "Under way", an arc, "Today").
type Group = {
	id: string,
	title: string?,
	count: string?,
	note: ((use: Fusion.Use) -> string)?, -- a line under the title (a countdown: redrawn on its own)
	info: string?, -- behind an "i" at the note
	items: { Item },
	fold: string?, -- a Section id (Data/Folds/World): the group folds
	head: ((s: Scope, use: Fusion.Use) -> Instance?)?, -- above the rows (a giver's buttons)
	foot: ((s: Scope, use: Fusion.Use) -> Instance?)?, -- under the rows (a set bonus)
}

type Badge = { text: string, ready: boolean }

type Model = {
	tabs: { [string]: { Group } },
	badges: { [string]: Badge },
	byKey: { [string]: Item },
	empty: { [string]: string }, -- the line of an empty tab
}

-- S102: whether a page key has text in both languages (page variants of `recall`).
local function hasText(key: string): boolean
	return Locale.has(key, "pl") and Locale.has(key, "en")
end

-- Where an NPC stands (the target of a giver or the board).
local function npcTarget(npcId: string?): QuestText.Target?
	local npc = Npcs.get(npcId or "")
	return if npc then { map = npc.map, x = npc.position.x, z = npc.position.z, npc = npc.id } else nil
end

-- An NPC's name ("?" when unknown).
local function npcName(use: Fusion.Use, npcId: string?): string
	local npc = Npcs.get(npcId or "")
	return if npc then Text.get(use, npc.nameKey) else "?"
end

-- The land of a target: the named area at its point, else its map (or cave).
local function landOf(use: Fusion.Use, target: QuestText.Target?): string?
	if not target then
		return nil
	end
	if target.x and target.z then
		local area = Areas.areaAt(target.map, target.x, target.z)
		if area then
			return Text.get(use, area.nameKey)
		end
	end
	local map = Maps.get(target.map)
	if map then
		return Text.get(use, map.nameKey)
	end
	local cave = Areas.caves.get(target.map)
	return if cave then Text.get(use, cave.nameKey) else nil
end

-- The checklist of one counted objective (the daily, weekly and boss contracts).
local function oneRow(use: Fusion.Use, objective: any, have: number, text: string?): QuestRows.List
	return QuestRows.build({ objective }, { have }, nil, function(o: any, n: number): string
		return text or QuestText.objective(use, o, n)
	end)
end

-- The row line of a goal line: "Return to: <NPC>" green with a "✓" once ready.
local function lineOf(goal: QuestGoal.Line): (string, string)
	if goal.ready then
		return `✓ {goal.text}`, "success"
	end
	return goal.text, "muted"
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

-- A group's caption over its rows: the upper-case title, the count at the right.
local function groupHead(s: Scope, title: string, count: string?): Instance
	return s:New("Frame")({
		Name = "GroupHead",
		Size = UDim2.new(1, 0, 0, Theme.TextSize.Caption + 10),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("TextLabel")({
				Size = UDim2.new(1, -60, 1, 0),
				BackgroundTransparency = 1,
				Text = TextCase.upper(title),
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.Label,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Bottom,
			}),
			if count
				then s:New("TextLabel")({
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.new(0, 60, 1, 0),
					BackgroundTransparency = 1,
					Text = count,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.Label,
					TextXAlignment = Enum.TextXAlignment.Right,
					TextYAlignment = Enum.TextYAlignment.Bottom,
				}) :: any
				else nil,
		},
	})
end

-- A muted line of text (a note under a group's caption, an empty tab).
local function note(s: Scope, text: Fusion.UsedAs<string>, color: Color3?): Instance
	return s:New("TextLabel")({
		Name = "Note",
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		RichText = true,
		TextWrapped = true,
		Text = text,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.TextMuted,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- The count badge of a tab ("3/10", "II", "2 ✓" in green when something waits to be handed in).
local function badge(s: Scope, b: Fusion.UsedAs<Badge?>, phone: boolean): Instance
	return s:New("TextLabel")({
		Name = "Badge",
		AnchorPoint = if phone then Vector2.new(0.5, 1) else Vector2.new(1, 0.5),
		Position = if phone then UDim2.new(0.5, 0, 1, -3) else UDim2.fromScale(1, 0.5),
		Size = UDim2.fromOffset(0, Theme.TextSize.Caption + 4),
		AutomaticSize = Enum.AutomaticSize.X,
		Visible = s:Computed(function(use): boolean
			local v = use(b)
			return v ~= nil and v.text ~= ""
		end),
		BackgroundColor3 = s:Computed(function(use): Color3
			local v = use(b)
			return if v and v.ready then Theme.Mark.Ready else Theme.Wood.Inset
		end),
		Text = s:Computed(function(use): string
			local v = use(b)
			return if v then v.text else ""
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = s:Computed(function(use): Color3
			local v = use(b)
			return if v and v.ready then Theme.MarkInk else Theme.Stone.Text
		end),
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			s:New("UIPadding")({ PaddingLeft = UDim.new(0, 7), PaddingRight = UDim.new(0, 7) }),
		},
	})
end

local function QuestJournal(scope: Scope, props: Props): Fusion.Child
	local tab: Fusion.Value<string> = props.Tab or (scope:Value("now") :: any)
	if not table.find(QuestRows.TABS, Fusion.peek(tab)) then
		tab:set("now")
	end
	local selected = scope:Value(nil :: string?) -- the chosen row's key
	local phoneDetails = scope:Value(false) -- a phone shows the details screen
	local menuOpen = scope:Value(false) -- the details' "⋯" menu
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local mapNow = State.Value({ "character", "location", "map" })
	local dailies = State.Value({ "account", "dailies" })
	local compact = PhoneLayout.Compact

	-- the clock (countdowns) and the player's place (the rows' distances), once a second
	local now = scope:Value(Clock.now())
	local here = scope:Value(nil :: { map: string, x: number, z: number }?)
	local accumulator = 0
	local function sample()
		now:set(Clock.now())
		local x, z = QuestText.mapPosition()
		local map = State.Get({ "character", "location", "map" })
		local old = Fusion.peek(here)
		if x and z and type(map) == "string" then
			-- a step under 5 studs changes no shown distance
			if not old or old.map ~= map or math.abs(old.x - x) > 5 or math.abs(old.z - z) > 5 then
				here:set({ map = map, x = x, z = z })
			end
		elseif old then
			here:set(nil)
		end
	end
	sample()
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			accumulator += dt
			if accumulator > 1 then
				accumulator = 0
				sample()
			end
		end)
	)
	-- a new tab starts on its list, the menu folded
	table.insert(
		scope,
		scope:Observer(tab):onChange(function()
			phoneDetails:set(false)
			menuOpen:set(false)
		end)
	)

	-- the target's land and, on the player's map, the distance ("Łąki 120 m")
	local function placeText(use: Fusion.Use, target: QuestText.Target?, withDirection: boolean): string
		local land = landOf(use, target)
		if not target or not land then
			return ""
		end
		local pos = use(here)
		if pos and pos.map == target.map and target.x and target.z then
			local dx, dz = target.x - pos.x, target.z - pos.z
			local metres = QuestRows.distance(dx, dz)
			if withDirection then
				return Text.get(use, "quest.journal.whereFar", {
					land = land,
					m = metres,
					dir = Text.get(use, `quest.journal.dir.{QuestRows.bearing(dx, dz)}`),
				})
			end
			return Text.get(use, "quest.journal.placeFar", { land = land, m = metres })
		end
		return land
	end

	-- "Porzuć" of a side or boss quest (asks first)
	local function abandonSide(id: string): Action
		return {
			text = Text.now("quest.abandon"),
			danger = true,
			run = function()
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
		}
	end

	-- the journal's content: every tab's groups and the badges, rebuilt when the quests, the level, the led or followed
	-- quests, the language or the NPC beside the player change (not every second)
	local model = scope:Computed(function(use): Model
		local q = use(quests)
		local lvl = use(level) or 1
		local tabs: { [string]: { Group } } = {}
		local badges: { [string]: Badge } = {}
		local byKey: { [string]: Item } = {}
		local empty: { [string]: string } = {}
		for _, id in QuestRows.TABS do
			tabs[id] = {}
		end
		if type(q) ~= "table" then
			return { tabs = tabs, badges = badges, byKey = byKey, empty = empty }
		end
		local saved = QuestFocus.read(q.focus)
		local ledKey = QuestFocus.fromLegacy(use(props.Focus))
		local map = use(mapNow)
		local function register(item: Item): Item
			byKey[item.key] = item
			return item
		end
		-- the lead / follow state of a quest that can be led
		local function focusState(item: Item)
			local key = QuestFocus.fromLegacy(item.focus)
			item.led = ledKey == key
			item.followed = key ~= QuestFocus.MAIN and QuestFocus.isFollowed(saved, q, key)
		end

		-- the story quest (active, or the next one and where to get it)
		local storyItem: Item? = nil
		do
			local main = q.main
			local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
			if quest and type(main) == "table" then
				local mainQuest = quest
				local goal = QuestText.goalLine(use, quest, main.progress, q)
				local text, tone = lineOf(goal)
				local item: Item = {
					key = QuestFocus.MAIN,
					kind = "main",
					level = quest.level,
					ready = goal.ready,
					active = true,
					title = Text.get(use, `quest.{quest.id}.title`),
					line = text,
					lineTone = tone,
					progress = goal.progress,
					caption = Text.get(use, `story.chapter.{Quests.Main.chapterOf(quest.id)}`),
					now = QuestGoal.format(goal),
					nowCaption = Text.get(use, if goal.ready then "quest.journal.turnIn" else "quest.journal.now"),
					target = QuestText.target(mainQuest, main.progress or {}, lvl, q, main.used),
					focus = nil,
					leadable = true,
					rows = QuestText.rows(use, quest.objectives, main.progress, quest.turnIn),
					objectives = quest.objectives,
					reward = quest.reward,
					story = Text.get(use, `quest.{quest.id}.text`),
					pages = if quest.pages then quest else nil,
					menu = {},
				}
				focusState(item)
				storyItem = register(item)
			else
				local nextQuest, ready = QuestLogic.nextMain(q.mainDone or 0, lvl)
				if nextQuest then
					local at = nextQuest.level - Quests.Main.LEVEL_SLACK
					storyItem = register({
						key = "offer:main",
						kind = "main",
						level = at,
						active = false,
						muted = not ready,
						title = Text.get(use, `quest.{nextQuest.id}.title`),
						line = if ready
							then Text.get(use, "quest.getFrom", { npc = npcName(use, nextQuest.giver) })
							else Text.get(use, "quest.journal.later"),
						lineTone = "muted",
						progress = Text.get(use, "quest.card.level", { level = at }),
						caption = Text.get(use, `story.chapter.{Quests.Main.chapterOf(nextQuest.id)}`),
						status = if ready then nil else Text.get(use, "quest.card.level", { level = at }),
						now = if ready
							then Text.get(use, "quest.getFrom", { npc = npcName(use, nextQuest.giver) })
							else Text.get(use, "quest.nextAt", { level = at }),
						nowCaption = Text.get(use, "quest.journal.take"),
						target = if ready then npcTarget(nextQuest.giver) else nil,
						focus = nil,
						leadable = false,
						reward = nextQuest.reward,
						menu = {},
					})
				end
			end
		end

		-- the side and boss quests: active, on offer, waiting for a level
		local active = SideQuests.activeOf(q)
		local function activeNpcItem(quest: Quests.SideQuest, entry: any, caption: string): Item
			local goal = QuestText.goalLine(use, quest, entry.progress, q)
			local text, tone = lineOf(goal)
			local focus: QuestTrack.Focus = { kind = "side", id = quest.id }
			local item: Item = {
				key = QuestFocus.fromLegacy(focus),
				kind = quest.category or "side",
				level = if quest.category == "boss" then SideQuests.minLevel(quest) else quest.level,
				ready = goal.ready,
				active = true,
				title = Text.get(use, `quest.{quest.id}.title`),
				line = text,
				lineTone = tone,
				progress = goal.progress,
				caption = caption,
				now = QuestGoal.format(goal),
				nowCaption = Text.get(use, if goal.ready then "quest.journal.turnIn" else "quest.journal.now"),
				target = QuestText.sideTarget(quest, entry, lvl, q),
				focus = focus,
				leadable = true,
				rows = QuestText.rows(use, quest.objectives, entry.progress, quest.turnIn),
				objectives = quest.objectives,
				reward = quest.reward,
				story = Text.get(use, `quest.{quest.id}.progress`),
				menu = { abandonSide(quest.id) },
			}
			focusState(item)
			return register(item)
		end
		local function offerNpcItem(quest: Quests.SideQuest, caption: string, available: boolean): Item
			local at = SideQuests.minLevel(quest)
			local from = if quest.category == "boss"
				then Text.get(use, "quest.boss.takeAt", {
					region = (function(): string
						local m = Maps.get(string.sub(quest.giver, 7)) -- giver = "scout_<region>"
						return if m then Text.get(use, m.nameKey) else npcName(use, quest.giver)
					end)(),
				})
				else Text.get(use, "quest.getFrom", { npc = npcName(use, quest.giver) })
			return register({
				key = `offer:{quest.id}`,
				kind = quest.category or "side",
				level = if quest.category == "boss" then at else quest.level,
				active = false,
				muted = true,
				title = Text.get(use, `quest.{quest.id}.title`),
				line = if available then from else Text.get(use, "quest.journal.later"),
				lineTone = "muted",
				progress = Text.get(use, "quest.card.level", { level = at }),
				caption = caption,
				status = if available then nil else Text.get(use, "quest.card.level", { level = at }),
				now = if available then from else Text.get(use, "quest.nextAt", { level = at }),
				nowCaption = Text.get(use, "quest.journal.take"),
				target = npcTarget(quest.giver),
				focus = nil,
				leadable = false,
				objectives = quest.objectives,
				reward = quest.reward,
				menu = {},
			})
		end

		local sideActive: { Item } = {}
		local sideOffers: { Item } = {}
		local nearby: { Item } = {}
		for _, arc in Quests.Side.ARCS do
			local caption = Text.get(use, `quest.arc.{arc}`)
			local arcList: { Quests.SideQuest } = Quests.Side.byArc[arc] or {}
			for _, quest in arcList do
				local entry = active[quest.id]
				if type(entry) == "table" then
					table.insert(sideActive, activeNpcItem(quest, entry, caption))
				elseif SideQuests.canAccept(q, lvl, quest) then
					local offer = offerNpcItem(quest, caption, true)
					table.insert(sideOffers, offer)
					local giver = Npcs.get(quest.giver)
					if giver and giver.map == map then
						table.insert(nearby, offer)
					end
				end
			end
		end
		local bossItems: { Item } = {}
		local bossActive: { Item } = {}
		local bossDone = 0
		local bossCaption = Text.get(use, "quest.arc.bosses")
		for _, quest in Quests.Boss.list do
			local entry = active[quest.id]
			if SideQuests.isDone(q, quest.id) then
				bossDone += 1
			elseif type(entry) == "table" then
				local item = activeNpcItem(quest, entry, bossCaption)
				table.insert(bossItems, item)
				table.insert(bossActive, item)
			else
				local available = SideQuests.canAccept(q, lvl, quest)
				local offer = offerNpcItem(quest, bossCaption, available == true)
				table.insert(bossItems, offer)
				local giver = Npcs.get(quest.giver)
				if available and giver and giver.map == map then
					table.insert(nearby, offer)
				end
			end
		end

		-- the week's boss contract (none below the first boss's entry level)
		local bossContract: Item? = nil
		do
			local weekly = q.weekly
			local contract = if type(weekly) == "table" then weekly.boss else nil
			if type(contract) == "table" and not contract.claimed then
				local n = Quests.Weekly.bossContract.n
				local boss = Bosses.get(contract.boss)
				local bossArgs = { boss = if boss then Text.get(use, boss.nameKey) else "?", n = n }
				local have = math.min(contract.progress, n)
				local finished = contract.progress >= n
				bossContract = register({
					key = "bossContract",
					kind = "weekly",
					ready = finished,
					active = true,
					title = Text.get(use, "quest.bossContract.title"),
					line = if finished
						then `✓ {Text.get(use, "quest.tracker.collect")}`
						else Text.get(use, "quest.bossContract.text.short", bossArgs),
					lineTone = if finished then "success" else "muted",
					progress = `{have}/{n}`,
					caption = Text.get(use, "quest.journal.kind.weekly"),
					now = if finished
						then Text.get(use, "quest.tracker.collect")
						else Text.get(use, "quest.bossContract.text.short", bossArgs),
					nowCaption = Text.get(use, if finished then "quest.journal.turnIn" else "quest.journal.now"),
					target = if finished then npcTarget(Contracts.BOARD) else nil,
					focus = nil,
					leadable = false,
					rows = oneRow(
						use,
						{ type = "boss", n = n, boss = contract.boss },
						have,
						Text.get(use, "quest.bossContract.progress", { have = have, n = n })
					),
					reward = Quests.Weekly.bossReward(lvl),
					story = Text.get(use, "quest.bossContract.text", bossArgs),
					menu = {},
				})
			end
		end

		-- the board's notices of today and of the week
		local function noticeItems(
			list: { any },
			prefix: string,
			rewardOf: (entry: any) -> Quests.Reward,
			canSwap: ((index: number) -> boolean)?
		): { Item }
			local out: { Item } = {}
			for i, entry in list do
				local done = entry.progress >= entry.objective.n
				local rows = oneRow(use, entry.objective, entry.progress)
				local goal = QuestGoal.now(rows, nil, Text.get(use, "quest.tracker.collect"), nil)
				local menu: { Action } = {}
				if canSwap and not done and canSwap(i) then
					table.insert(menu, {
						text = `⇄ {Text.get(use, "quest.reroll")}`,
						run = function()
							rerollDaily(i)
						end,
					})
				end
				table.insert(
					out,
					register({
						key = `{prefix}:{i}`,
						kind = prefix,
						ready = done and not entry.claimed,
						active = not entry.claimed,
						muted = entry.claimed == true,
						title = Text.get(use, `{prefix}.{entry.template}.title`),
						line = if entry.claimed
							then Text.get(use, "quest.claimedButton")
							elseif done then `✓ {Text.get(use, "quest.tracker.collect")}`
							else goal.text,
						lineTone = if done and not entry.claimed then "success" else "muted",
						progress = if entry.claimed then nil else goal.progress,
						caption = Text.get(use, `quest.journal.kind.{prefix}`),
						now = if entry.claimed then nil else QuestGoal.format(goal),
						nowCaption = Text.get(use, if done then "quest.journal.turnIn" else "quest.journal.now"),
						target = if done and not entry.claimed then npcTarget(Contracts.BOARD) else nil,
						focus = nil,
						leadable = false,
						rows = rows,
						reward = if entry.claimed then nil else rewardOf(entry),
						menu = menu,
					})
				)
			end
			return out
		end
		local daily = q.daily
		local dailyList: { any } = if type(daily) == "table" and type(daily.list) == "table" then daily.list else {}
		local weekly = q.weekly
		local weeklyList: { any } = if type(weekly) == "table" and type(weekly.list) == "table" then weekly.list else {}
		-- Q-powtarzalne: a daily notice's reward follows its template's tier; "Zamień" while Dailies.canReroll allows it
		local dailyItems = noticeItems(dailyList, "daily", function(entry: any): Quests.Reward
			return Quests.Daily.reward(lvl, entry.template)
		end, function(index: number): boolean
			return (Dailies.canReroll(daily, index))
		end)
		local weeklyItems = noticeItems(weeklyList, "weekly", function(): Quests.Reward
			return Quests.Weekly.reward(lvl)
		end, nil)

		-- the hunting contracts
		local state = Contracts.stateOf(q)
		local npcId = use(NpcPresence.Current)
		local atGiver = npcId ~= nil and Contracts.isAnyGiver(npcId)
		local function lookup(key: string, args: { [string]: any }?): string
			return Text.get(use, key, args)
		end
		local huntActive: { Item } = {}
		for _, taken in Contracts.activeList(state) do
			local contract = taken.contract
			local done = Contracts.isTakenComplete(taken)
			local goal = QuestText.goalLine(use, contract, taken.entry.progress, nil)
			local focus: QuestTrack.Focus = { kind = "contract", id = contract.id }
			local menu: { Action } = {}
			if not done then
				table.insert(menu, {
					text = Text.get(use, "contract.abandon"),
					danger = true,
					run = function()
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
			end
			local item: Item = {
				key = QuestFocus.fromLegacy(focus),
				kind = "contract",
				level = contract.level,
				ready = done,
				active = true,
				title = `{contract.level}. {QuestText.contractMonster(lookup, contract)}`,
				line = if done then `✓ {Text.get(use, "contract.whereTurnIn.short")}` else goal.text,
				lineTone = if done then "success" else "muted",
				progress = goal.progress,
				caption = Text.get(use, "quest.journal.kind.contract"),
				now = if done then Text.get(use, "contract.whereTurnIn.short") else QuestGoal.format(goal),
				nowCaption = Text.get(use, if done then "quest.journal.turnIn" else "quest.journal.now"),
				target = QuestText.contractTarget(contract, taken.entry, lvl, map),
				focus = focus,
				leadable = true,
				rows = QuestText.rows(use, contract.objectives, taken.entry.progress),
				reward = contract.reward,
				story = if done then Text.get(use, "contract.whereTurnIn") else nil,
				menu = menu,
			}
			focusState(item)
			table.insert(huntActive, register(item))
		end
		local huntOffers: { Item } = {}
		for _, contract in Contracts.eligible(state, lvl) do
			local here = atGiver and npcId ~= nil and Contracts.isGiver(npcId, contract)
			local giver = npcId
			local objective = QuestText.contractObjective(lookup, contract)
			table.insert(
				huntOffers,
				register({
					key = `offer:{contract.id}`,
					kind = "contract",
					level = contract.level,
					active = false,
					muted = true,
					title = `{contract.level}. {QuestText.contractMonster(lookup, contract)}`,
					line = objective,
					lineTone = "muted",
					progress = Text.get(use, "quest.card.level", { level = contract.level }),
					caption = Text.get(use, "quest.journal.kind.contract"),
					now = objective,
					nowCaption = Text.get(use, "quest.journal.take"),
					target = QuestText.contractTarget(contract, nil, lvl, map),
					focus = nil,
					leadable = false,
					rows = QuestText.rows(use, contract.objectives, nil),
					reward = contract.reward,
					where = Text.get(use, "contract.whereTurnIn.short"),
					primary = if here and giver
						then {
							text = Text.get(use, "contract.accept"),
							run = function()
								ContractActions.acceptOne(giver, contract.level)
							end,
						}
						else nil,
					menu = {},
				})
			)
		end
		local huntNext: { Item } = {}
		for _, contract in Contracts.upcoming(state, lvl, 3) do
			local objective = QuestText.contractObjective(lookup, contract)
			local monster = QuestText.contractMonster(lookup, contract)
			table.insert(
				huntNext,
				register({
					key = `next:{contract.id}`,
					kind = "contract",
					level = contract.level,
					active = false,
					muted = true,
					title = `{if contract.reward.items then "◆ " else ""}{contract.level}. {monster}`,
					line = if contract.reward.items then Text.get(use, "contract.milestone") else objective,
					lineTone = "muted",
					progress = Text.get(use, "quest.card.level", { level = contract.level }),
					caption = Text.get(use, "quest.journal.kind.contract"),
					status = Text.get(use, "quest.card.level", { level = contract.level }),
					now = objective,
					nowCaption = Text.get(use, "quest.journal.take"),
					focus = nil,
					leadable = false,
					reward = contract.reward,
					menu = {},
				})
			)
		end

		-- the chronicle: the story by chapter, the side arcs, the bosses, with the finish dates kept since Q-dziennik
		local when: { [string]: number } = if type(q.chronicle) == "table" then q.chronicle else {}
		local function dateOf(id: string): string?
			local t = when[id]
			return if type(t) == "number" then QuestRows.dateText(t) else nil
		end
		local chronicle: { Group } = {}
		local finishedCount = 0
		do
			local doneCount = math.min(q.mainDone or 0, #Quests.Main.list)
			finishedCount += doneCount
			local scenes: { [string]: boolean } = if type(q.scenes) == "table" then q.scenes else {}
			local chapters: { Item } = {}
			local byChapter: { [number]: { Quests.MainQuest } } = {}
			local order: { number } = {}
			for i = 1, doneCount do
				local finished = Quests.Main.list[i]
				local n = Quests.Main.chapterOf(finished.id)
				if not byChapter[n] then
					byChapter[n] = {}
					table.insert(order, n)
				end
				table.insert(byChapter[n], finished)
			end
			local chapterSize: { [number]: number } = {}
			for _, quest in Quests.Main.list do
				local n = Quests.Main.chapterOf(quest.id)
				chapterSize[n] = (chapterSize[n] or 0) + 1
			end
			for _, n in order do
				local list = byChapter[n]
				local total = chapterSize[n] or #list
				local last = list[#list]
				table.insert(
					chapters,
					register({
						key = `done:chapter:{n}`,
						kind = "main",
						title = Text.get(use, `story.chapter.{n}`),
						line = Text.get(use, "quest.journal.chapterCount", { done = #list, total = total }),
						lineTone = if #list >= total then "success" else "muted",
						progress = dateOf(last.id),
						caption = Text.get(use, "quest.journal.tab.main"),
						focus = nil,
						leadable = false,
						menu = {},
						body = function(s: Scope, u: Fusion.Use): { Instance }
							local out: { Instance } = {}
							for i, finished in list do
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
										Size = UDim2.fromOffset(REPLAY_WIDTH, small(u)),
										Position = UDim2.fromScale(1, 0),
										AnchorPoint = Vector2.new(1, 0),
										Variant = "ghost",
										Text = "▶",
										TextSize = Theme.TextSize.Small,
										OnClick = function()
											for _, id in watched do
												replay(id)
											end
										end,
									})
									else nil
								if button then
									Tooltip.attach(s, button :: GuiObject, Text.T(s, "quest.journal.replay"))
								end
								local date = dateOf(finished.id)
								table.insert(
									out,
									s:New("Frame")({
										LayoutOrder = i,
										Size = UDim2.new(1, 0, 0, if button then small(u) else 28),
										BackgroundTransparency = 1,
										[Children] = {
											s:New("TextLabel")({
												Size = UDim2.new(1, if button then -(REPLAY_WIDTH + 8) else 0, 1, 0),
												BackgroundTransparency = 1,
												Text = if date
													then `✓ {Text.get(u, `quest.{finished.id}.title`)}  ·  {date}`
													else `✓ {Text.get(u, `quest.{finished.id}.title`)}`,
												TextTruncate = Enum.TextTruncate.AtEnd,
												FontFace = Theme.Fonts.Body,
												TextSize = Theme.TextSize.Small,
												TextColor3 = Theme.Paper.Text,
												TextXAlignment = Enum.TextXAlignment.Left,
											}),
											button :: any,
										} :: any,
									})
								)
							end
							return out
						end,
					})
				)
			end
			if #chapters > 0 then
				table.insert(chronicle, {
					id = "story",
					title = Text.get(use, "quest.journal.tab.main"),
					count = `{doneCount}/{#Quests.Main.list}`,
					items = chapters,
				})
			end
			-- the side arcs with at least one quest handed in: one row each, its quests in the details
			local arcs: { Item } = {}
			for _, arc in Quests.Side.ARCS do
				local done, total = SideQuests.arcProgress(q, arc)
				if done > 0 then
					finishedCount += done
					local arcQuests: { Quests.SideQuest } = Quests.Side.byArc[arc] or {}
					local latest: number? = nil
					for _, quest in arcQuests do
						local t = when[quest.id]
						if SideQuests.isDone(q, quest.id) and type(t) == "number" and (latest == nil or t > latest) then
							latest = t
						end
					end
					table.insert(
						arcs,
						register({
							key = `done:arc:{arc}`,
							kind = "side",
							title = Text.get(use, `quest.arc.{arc}`),
							line = Text.get(use, "quest.journal.arcCount", { done = done, total = total }),
							lineTone = if done >= total then "success" else "muted",
							progress = if latest then QuestRows.dateText(latest) else nil,
							caption = Text.get(use, "quest.journal.tab.side"),
							focus = nil,
							leadable = false,
							menu = {},
							body = function(s: Scope, u: Fusion.Use): { Instance }
								local out: { Instance } = {}
								for i, quest in arcQuests do
									local finished = SideQuests.isDone(q, quest.id)
									local date = dateOf(quest.id)
									local title = Text.get(u, `quest.{quest.id}.title`)
									local inside: { Instance } = {}
									table.insert(
										inside,
										note(
											s,
											if finished
												then (if date then `✓ {title}  ·  {date}` else `✓ {title}`)
												else `○ {title}`,
											if finished then Theme.Paper.Text else Theme.Paper.TextMuted
										)
									)
									local storyKey = `quest.{quest.id}.progress`
									if finished and Locale.has(storyKey, u(Text.Lang)) then
										table.insert(
											inside,
											QuestCard.new(s, u, {
												Id = `chronicle:{quest.id}`,
												Title = title,
												Summary = "",
												Story = Text.get(u, storyKey),
												Plain = true,
												NoHead = true,
											})
										)
									end
									table.insert(
										out,
										s:New("Frame")({
											LayoutOrder = i,
											Size = UDim2.fromScale(1, 0),
											AutomaticSize = Enum.AutomaticSize.Y,
											BackgroundTransparency = 1,
											[Children] = {
												s:New("UIListLayout")({
													SortOrder = Enum.SortOrder.LayoutOrder,
													Padding = UDim.new(0, 2),
												}),
												inside :: any,
											},
										})
									)
								end
								return out
							end,
						})
					)
				end
			end
			if #arcs > 0 then
				table.insert(chronicle, {
					id = "arcs",
					title = Text.get(use, "quest.journal.tab.side"),
					count = `{#arcs}`,
					items = arcs,
				})
			end
			-- the bosses beaten, with the first kill's date
			local beaten: { Item } = {}
			for _, quest in Quests.Boss.list do
				if SideQuests.isDone(q, quest.id) then
					finishedCount += 1
					local date = dateOf(quest.id)
					table.insert(
						beaten,
						register({
							key = `done:{quest.id}`,
							kind = "boss",
							level = SideQuests.minLevel(quest),
							title = Text.get(use, `quest.{quest.id}.title`),
							line = if date
								then Text.get(use, "quest.journal.beatenOn", { date = date })
								else Text.get(use, "quest.journal.beaten"),
							lineTone = "success",
							progress = Text.get(use, "quest.card.level", { level = SideQuests.minLevel(quest) }),
							caption = bossCaption,
							focus = nil,
							leadable = false,
							reward = quest.reward,
							story = Text.get(use, `quest.{quest.id}.progress`),
							menu = {},
						})
					)
				end
			end
			if #beaten > 0 then
				table.insert(chronicle, {
					id = "bosses",
					title = bossCaption,
					count = `{#beaten}/{#Quests.Boss.list}`,
					items = beaten,
				})
			end
		end

		-- every tab, sorted by the one rule
		local function sorted(list: { Item }): { Item }
			return QuestRows.journalSort(list, lvl)
		end
		local function countReady(list: { Item }): number
			local n = 0
			for _, item in list do
				n += if item.ready then 1 else 0
			end
			return n
		end

		-- "Teraz": everything under way, the ready ones on top, the offers on this map folded
		local under: { Item } = {}
		if storyItem and storyItem.active then
			table.insert(under, storyItem)
		end
		for _, list in { sideActive, bossActive, huntActive, dailyItems, weeklyItems } do
			for _, item in list do
				if item.active then
					table.insert(under, item)
				end
			end
		end
		if bossContract then
			table.insert(under, bossContract)
		end
		under = sorted(under)
		local ready: { Item } = {}
		local going: { Item } = {}
		for _, item in under do
			table.insert(if item.ready then ready else going, item)
		end
		if storyItem and not storyItem.active and not storyItem.muted then
			table.insert(nearby, storyItem)
		end
		if #ready > 0 then
			table.insert(tabs.now, {
				id = "ready",
				title = Text.get(use, "quest.journal.group.ready"),
				count = `{#ready}`,
				items = ready,
			})
		end
		if #going > 0 then
			table.insert(tabs.now, {
				id = "going",
				title = Text.get(use, "quest.journal.group.going"),
				count = `{#going}`,
				items = going,
			})
		end
		if #nearby > 0 then
			table.insert(tabs.now, {
				id = "nearby",
				title = Text.get(use, "quest.journal.group.nearby", { n = #nearby }),
				items = sorted(nearby),
				fold = "journalNearby",
			})
		end
		empty.now = Text.get(use, "quest.journal.emptyNow")
		badges.now = if #ready > 0
			then { text = `{#ready} ✓`, ready = true }
			else { text = `{#under}`, ready = false }

		-- "Fabuła"
		if storyItem then
			table.insert(tabs.main, { id = "story", items = { storyItem } })
			local chapter = Quests.Main.chapterOf(
				if q.main and type(q.main) == "table"
					then q.main.id
					else (QuestLogic.nextMain(q.mainDone or 0, lvl) or Quests.Main.list[#Quests.Main.list]).id
			)
			badges.main = { text = QuestRows.roman(chapter), ready = storyItem.ready == true }
		else
			empty.main = Text.get(use, "quest.storyDone")
			badges.main = { text = "✓", ready = false }
		end

		-- "Poboczne"
		local sideCount = SideQuests.activeCount(q)
		if #sideActive > 0 then
			table.insert(tabs.side, {
				id = "active",
				title = Text.get(use, "quest.journal.group.going"),
				count = `{sideCount}/{Config.SideQuest.maxActive}`,
				items = sorted(sideActive),
			})
		end
		if #sideOffers > 0 then
			table.insert(tabs.side, {
				id = "offers",
				title = Text.get(use, "quest.journal.group.offers", { n = #sideOffers }),
				items = sorted(sideOffers),
				fold = "journalSideOffers",
			})
		end
		empty.side = Text.get(use, "quest.side.none")
		local sideReady = countReady(sideActive)
		badges.side = if sideReady > 0
			then { text = `{sideReady} ✓`, ready = true }
			else { text = `{sideCount}/{Config.SideQuest.maxActive}`, ready = false }

		-- "Ogłoszenia": today and the week, each with its set bonus
		local function bonusFoot(id: string, reward: Quests.Reward, shardsDue: boolean, taken: boolean)
			return function(s: Scope, u: Fusion.Use): Instance?
				local shown = table.clone(reward)
				if not shardsDue then
					shown.shards = nil
				end
				return QuestCard.new(s, u, {
					Id = id,
					Title = Text.get(u, "quest.set.bonus"),
					Status = if taken then Text.get(u, "quest.claimedButton") else nil,
					StatusTone = "muted",
					Muted = taken,
					Reward = if taken then nil else shown,
				})
			end
		end
		local accountDailies = Dailies.sanitize(use(dailies))
		local today = Time.dayNumber(Fusion.peek(now))
		local dp = Dailies.progress(dailyList)
		local wp = Dailies.progress(weeklyList)
		if #dailyItems > 0 then
			table.insert(tabs.notices, {
				id = "daily",
				title = Text.get(use, "quest.journal.group.today"),
				count = `{dp.complete}/{dp.total}`,
				note = function(u: Fusion.Use): string
					local t = u(now)
					local day = Time.dayNumber(t)
					local streak = Dailies.streakNow(accountDailies, day)
					return Text.get(u, "quest.dailyReset", { time = Time.format((day + 1) * 86400 - t) })
						.. " · "
						.. (
							if streak > 0
								then Text.get(u, "quest.set.streak", { n = streak })
								else Text.get(u, "quest.set.streakNone")
						)
				end,
				info = Text.get(use, "quest.reroll.hint"),
				items = sorted(dailyItems),
				foot = if dp.total > 0
					then bonusFoot(
						"dailyBonus",
						Quests.Daily.bonus(lvl, Dailies.nextStreak(accountDailies, today)),
						Dailies.dayShardsDue(accountDailies, today, lvl),
						(daily :: any).bonus == true
					)
					else nil,
			})
		end
		if #weeklyItems > 0 then
			table.insert(tabs.notices, {
				id = "weekly",
				title = Text.get(use, "quest.journal.group.week"),
				count = `{wp.complete}/{wp.total}`,
				note = function(u: Fusion.Use): string
					local t = u(now)
					local days, hours = Time.split(Time.weekStart(Time.weekNumber(t) + 1) - t)
					return Text.get(u, "quest.weeklyReset", { days = days, hours = hours })
				end,
				items = sorted(weeklyItems),
				foot = if wp.total > 0
					then bonusFoot(
						"weeklyBonus",
						Quests.Weekly.bonus(lvl),
						Dailies.weekShardsDue(accountDailies, (weekly :: any).week or 0, lvl),
						(weekly :: any).bonus == true
					)
					else nil,
			})
		end
		empty.notices = Text.get(use, "quest.journal.emptyNotices")
		local noticeReady = countReady(dailyItems) + countReady(weeklyItems)
		badges.notices = if noticeReady > 0
			then { text = `{noticeReady} ✓`, ready = true }
			else { text = `{dp.complete}/{dp.total}`, ready = false }

		-- "Łowy": the counts and a giver's buttons, the active ones, the ones to take (folded), the next three
		local huntReady = countReady(huntActive)
		table.insert(tabs.contract, {
			id = "huntHead",
			items = {},
			head = function(s: Scope, u: Fusion.Use): Instance?
				local parts: { Instance } = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }) :: any,
				}
				local summary = note(
					s,
					`{Text.get(u, "contract.doneCount", {
						done = Contracts.doneCount(state),
						max = Quests.Contracts.MAX_LEVEL,
					})} · {Text.get(u, "contract.marks", { n = state.marks })}`,
					Theme.Paper.Heading
				);
				(summary :: any).LayoutOrder = 1
				table.insert(parts, summary)
				if Contracts.allDone(state) then
					local all = note(s, Text.get(u, "contract.allDone"), Theme.Paper.Success);
					(all :: any).LayoutOrder = 2
					table.insert(parts, all)
				end
				if atGiver and npcId then
					local giver = npcId
					local canTake = #Contracts.acceptable(state, lvl, giver)
					local canHand = #Contracts.ready(state, giver)
					local buttons: { any } = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							Padding = UDim.new(0, 8),
							Wraps = true,
						}),
						QuestCard.primaryButton(s, {
							Name = "AcceptAll",
							Size = UDim2.fromOffset(190, small(u)),
							Text = Text.get(u, "contract.acceptAll", { n = canTake }),
							OnClick = function()
								if canTake > 0 then
									ContractActions.acceptAll(giver)
								end
							end,
						}),
						Button(s, {
							Size = UDim2.fromOffset(190, small(u)),
							Variant = "secondary",
							Disabled = canHand == 0,
							Text = Text.get(u, "contract.turnInAll", { n = canHand }),
							OnClick = function()
								ContractActions.turnInAll(giver)
							end,
						}),
					}
					local openShop = props.OpenShop
					if giver == Contracts.HUNTMASTER and openShop then
						table.insert(
							buttons,
							Button(s, {
								Size = UDim2.fromOffset(190, small(u)),
								Variant = "secondary",
								Text = Text.get(u, "huntshop.title"),
								OnClick = function()
									openShop()
								end,
							})
						)
					end
					table.insert(
						parts,
						s:New("Frame")({
							LayoutOrder = 3,
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							[Children] = buttons :: any,
						})
					)
				else
					local whereLine = s:New("Frame")({
						LayoutOrder = 3,
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = {
							(function(): Instance
								local line = note(s, Text.get(u, "contract.whereTurnIn.short"));
								(line :: any).Size = UDim2.new(1, -32, 0, 0)
								return line
							end)(),
							InfoTip.new(s, {
								Text = Text.get(u, "contract.whereTurnIn"),
								AnchorPoint = Vector2.new(1, 0),
								Position = UDim2.fromScale(1, 0),
							}),
						},
					})
					table.insert(parts, whereLine)
				end
				return s:New("Frame")({
					Name = "HuntHead",
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = parts :: any,
				})
			end,
		})
		if #huntActive > 0 then
			table.insert(tabs.contract, {
				id = "huntActive",
				title = Text.get(use, "quest.journal.group.going"),
				count = Text.get(use, "quest.journal.huntCount", { active = #huntActive, ready = huntReady }),
				items = sorted(huntActive),
			})
		end
		if #huntOffers > 0 then
			table.insert(tabs.contract, {
				id = "huntOffers",
				title = Text.get(use, "contract.available", { n = #huntOffers }),
				items = sorted(huntOffers),
				fold = "journalHuntOffers",
			})
		end
		if #huntNext > 0 then
			table.insert(tabs.contract, {
				id = "huntNext",
				title = Text.get(use, "contract.upcoming"),
				items = huntNext,
			})
		end
		badges.contract = if huntReady > 0
			then { text = `{huntReady} ✓`, ready = true }
			else { text = `{#huntActive}`, ready = false }

		-- "Bossowie": the Slayer quests (the nearest level first, the ones above it at the bottom) and the contract
		local bossList = table.clone(bossItems)
		if bossContract then
			table.insert(bossList, bossContract)
		end
		if #bossList > 0 then
			table.insert(tabs.boss, {
				id = "bosses",
				title = bossCaption,
				count = `{bossDone}/{#Quests.Boss.list}`,
				items = sorted(bossList),
			})
		end
		empty.boss = Text.get(use, "quest.journal.emptyBoss")
		local bossReady = countReady(bossList)
		badges.boss = if bossReady > 0
			then { text = `{bossReady} ✓`, ready = true }
			else { text = `{bossDone}/{#Quests.Boss.list}`, ready = false }

		-- "Kronika"
		tabs.chronicle = chronicle
		empty.chronicle = Text.get(use, "quest.journal.emptyChronicle")
		badges.chronicle = { text = `{finishedCount}`, ready = false }

		return { tabs = tabs, badges = badges, byKey = byKey, empty = empty }
	end)

	-- the keys of the open tab, in order (the first is chosen when nothing of the tab is)
	local tabKeys = scope:Computed(function(use): { string }
		local out: { string } = {}
		local groups: { Group } = use(model).tabs[use(tab)] or {}
		for _, group in groups do
			for _, item in group.items do
				table.insert(out, item.key)
			end
		end
		return out
	end)
	local shown = scope:Computed(function(use): string?
		local key = use(selected)
		local keys = use(tabKeys)
		if key and table.find(keys, key) then
			return key
		end
		return keys[1]
	end)

	-- a row opens its quest (a phone: the details screen)
	local function choose(key: string)
		if Fusion.peek(selected) ~= key then
			menuOpen:set(false)
		end
		selected:set(key)
		phoneDetails:set(true)
	end

	-- the journal's parts, built in the scope of the layout (a device change builds them again)
	local function build(scope: Scope, phone: boolean): { Instance }
		-- the list of the open tab
		local function rowOf(s: Scope, use: Fusion.Use, item: Item, order: number): Instance
			local target = item.target
			return QuestCard.row(s, {
				Title = item.title,
				Line = item.line,
				LineTone = item.lineTone,
				Kind = item.kind,
				Progress = item.progress,
				Place = if target
					then s:Computed(function(u): string
						return placeText(u, target, false)
					end)
					else nil,
				Mark = if item.led and item.active then "◎" elseif item.followed then "★" else nil,
				Selected = s:Computed(function(u): boolean
					return u(shown) == item.key
				end),
				Muted = item.muted,
				OnClick = function()
					choose(item.key)
				end,
				Height = QuestCard.rowHeight(use),
				LayoutOrder = order,
			})
		end

		local listContent = scope:Computed(function(use, s: Scope): { Instance }
			local m = use(model)
			local id = use(tab)
			local groups: { Group } = m.tabs[id] or {}
			local out: { Instance } = {}
			local order = 0
			local function add(item: Instance?)
				if item then
					order += 1
					(item :: any).LayoutOrder = order
					table.insert(out, item)
				end
			end
			local rows = 0
			for _, group in groups do
				rows += #group.items
			end
			for _, group in groups do
				if group.head then
					add(group.head(s, use))
				end
				if group.fold then
					local inside: { Instance } = {}
					for i, item in group.items do
						table.insert(inside, rowOf(s, use, item, i))
					end
					add(Section.new(s, {
						Id = group.fold,
						Title = group.title or "",
						Padding = 6,
						Children = inside,
					}))
				else
					if group.title then
						add(groupHead(s, group.title, group.count))
					end
					if group.note then
						local fn = group.note
						local line = note(
							s,
							s:Computed(function(u): string
								return fn(u)
							end)
						)
						if group.info then
							(line :: any).Size = UDim2.new(1, -32, 0, 0)
							add(s:New("Frame")({
								Size = UDim2.fromScale(1, 0),
								AutomaticSize = Enum.AutomaticSize.Y,
								BackgroundTransparency = 1,
								[Children] = {
									line,
									InfoTip.new(s, {
										Text = group.info,
										AnchorPoint = Vector2.new(1, 0),
										Position = UDim2.fromScale(1, 0),
									}),
								},
							}))
						else
							add(line)
						end
					end
					for _, item in group.items do
						add(rowOf(s, use, item, 0))
					end
				end
				if group.foot then
					add(group.foot(s, use))
				end
			end
			if rows == 0 and m.empty[id] then
				add(note(s, m.empty[id]))
			end
			return out
		end)

		local function list(position: UDim2, size: UDim2, visible: Fusion.UsedAs<boolean>?): Instance
			return scope:New("ScrollingFrame")({
				Name = "List",
				Position = position,
				Size = size,
				Visible = visible,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ScrollBarThickness = 6,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					scope:New("UIPadding")({
						PaddingRight = UDim.new(0, 10),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
						PaddingBottom = UDim.new(0, Theme.Stroke.Room),
					}),
					listContent :: any,
				},
			})
		end

		-- the details of the chosen quest
		local function detailsOf(s: Scope, use: Fusion.Use, item: Item): { Instance }
			local parts: { Instance } = {}
			local function add(part: Instance?)
				if part then
					(part :: any).LayoutOrder = #parts + 1
					table.insert(parts, part)
				end
			end
			-- the chapter / arc and the title (its "Lv N" at the right while out of reach)
			if item.caption then
				add(QuestCard.caption(s, item.caption, QuestCard.kindColor(item.kind)))
			end
			add(s:New("Frame")({
				Name = "Head",
				Size = UDim2.new(1, 0, 0, Theme.TextSize.Large + 8),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("TextLabel")({
						Size = UDim2.new(1, if item.status then -90 else 0, 1, 0),
						BackgroundTransparency = 1,
						Text = item.title,
						TextTruncate = Enum.TextTruncate.AtEnd,
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Large,
						TextColor3 = if item.muted then Theme.Paper.TextMuted else Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					if item.status
						then s:New("TextLabel")({
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
							Size = UDim2.new(0, 86, 1, 0),
							BackgroundTransparency = 1,
							Text = item.status,
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Right,
						}) :: any
						else nil,
				},
			}))
			-- the "TERAZ" box
			local target = item.target
			if item.now and item.now ~= "" then
				add(QuestCard.nowBox(s, {
					Caption = item.nowCaption or Text.get(use, "quest.journal.now"),
					Text = item.now,
					Where = if target
						then s:Computed(function(u): string
							return placeText(u, target, true)
						end)
						else nil,
					Kind = item.kind,
					Ready = item.ready,
				}))
			end

			-- the buttons: "◎ Prowadź" / "★ Śledź" / "⋯" (a quest that cannot be led: its own action, "Idź do", "◎ Mapa")
			local menu: { Action } = {}
			local buttons: { Instance } = {}
			local goTo, showOnMap = props.GoTo, props.ShowOnMap
			local goAction: Action? = if target and goTo
				then {
					text = Text.get(use, "nav.goTo"),
					run = function()
						goTo(target)
					end,
				}
				else nil
			local mapAction: Action? = if target and showOnMap
				then {
					text = Text.get(use, "quest.card.map"),
					run = function()
						showOnMap(target)
					end,
				}
				else nil
			if item.leadable and item.active then
				local led = item.led == true
				table.insert(
					buttons,
					QuestCard.primaryButton(s, {
						Name = "Lead",
						Size = UDim2.fromOffset(LEAD_WIDTH, small(use)),
						Text = Text.get(use, if led then "quest.journal.leading" else "quest.journal.lead"),
						OnClick = function()
							if not led then
								props.Track(item.focus)
							end
						end,
					})
				)
				local follow = props.Follow
				if item.key ~= QuestFocus.MAIN and follow then
					local followed = item.followed == true
					local full = not followed
						and #QuestFocus.followed(
								QuestFocus.read((Fusion.peek(quests) or {}).focus),
								Fusion.peek(quests)
							)
							>= QuestFocus.FOLLOW_MAX
					local followButton = Button(s, {
						Name = "Follow",
						Size = UDim2.fromOffset(FOLLOW_WIDTH, small(use)),
						Variant = "secondary",
						Disabled = full,
						TextSize = Theme.TextSize.Small,
						Text = Text.get(use, if followed then "quest.journal.followed" else "quest.journal.follow"),
						OnClick = function()
							task.spawn(follow, item.focus, not followed) -- the server answers (a refusal shows its toast)
						end,
					})
					if full then
						Tooltip.attach(
							s,
							followButton :: GuiObject,
							Text.T(s, "quest.journal.followFull", { n = QuestFocus.FOLLOW_MAX })
						)
					end
					table.insert(buttons, followButton)
				end
				if goAction then
					table.insert(menu, goAction)
				end
				if mapAction then
					table.insert(menu, mapAction)
				end
			else
				local primary = item.primary or goAction
				if primary then
					local run = primary.run
					table.insert(
						buttons,
						QuestCard.primaryButton(s, {
							Name = "Primary",
							Size = UDim2.fromOffset(LEAD_WIDTH, small(use)),
							Text = primary.text,
							OnClick = function()
								run()
							end,
						})
					)
				end
				if item.primary and goAction then
					table.insert(menu, goAction)
				end
				if mapAction then
					local run = mapAction.run
					table.insert(
						buttons,
						Button(s, {
							Name = "Map",
							Size = UDim2.fromOffset(FOLLOW_WIDTH, small(use)),
							Variant = "secondary",
							TextSize = Theme.TextSize.Small,
							Text = mapAction.text,
							OnClick = function()
								run()
							end,
						})
					)
				end
			end
			for _, action in item.menu do
				table.insert(menu, action)
			end
			if #menu > 0 then
				table.insert(
					buttons,
					Button(s, {
						Name = "More",
						Size = UDim2.fromOffset(MORE_WIDTH, small(use)),
						Variant = "ghost",
						TextSize = Theme.TextSize.Small,
						Text = "⋯",
						OnClick = function()
							menuOpen:set(not Fusion.peek(menuOpen))
						end,
					})
				)
			end
			if #buttons > 0 then
				for i, b in buttons do
					(b :: any).LayoutOrder = i
				end
				add(s:New("Frame")({
					Name = "Buttons",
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
			-- the "⋯" menu, under the buttons while open
			if #menu > 0 then
				local entries: { Instance } = {
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }) :: any,
				}
				for i, action in menu do
					local run = action.run
					table.insert(
						entries,
						Button(s, {
							LayoutOrder = i,
							Size = UDim2.fromOffset(LEAD_WIDTH + 8 + FOLLOW_WIDTH, small(use)),
							Variant = if action.danger then "danger" else "ghost",
							TextSize = Theme.TextSize.Small,
							Text = action.text,
							OnClick = function()
								menuOpen:set(false)
								run()
							end,
						})
					)
				end
				add(s:New("Frame")({
					Name = "Menu",
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Visible = menuOpen,
					[Children] = entries :: any,
				}))
			end

			-- the checklist, the rewards and the story (folded; "Przypomnij rozmowę" inside for the story quest)
			local extra: { Instance }? = nil
			local storyQuest = item.pages
			if storyQuest and storyQuest.pages then
				local pages = storyQuest.pages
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
			local rows = item.rows
			local showRows = rows ~= nil and (#rows.rows > 1 or item.now == nil)
			if showRows or item.reward or item.where or item.story or extra or item.objectives then
				add(QuestCard.new(s, use, {
					Id = item.key,
					Title = item.title,
					Summary = "",
					Rows = if showRows then rows else nil,
					Objectives = item.objectives,
					Reward = item.reward,
					RewardLabel = Text.get(use, "quest.journal.reward"),
					Where = item.where,
					Story = item.story,
					StoryExtra = extra,
					Plain = true,
					NoHead = true,
				}))
			end
			local body = item.body
			if body then
				for _, part in body(s, use) do
					add(part)
				end
			end
			return parts
		end

		local detailContent = scope:Computed(function(use, s: Scope): { Instance }
			local key = use(shown)
			local item = if key then use(model).byKey[key] else nil
			if not item then
				return { note(s, Text.get(use, "quest.journal.pick")) }
			end
			return detailsOf(s, use, item)
		end)

		local function details(position: UDim2, size: UDim2, visible: Fusion.UsedAs<boolean>?, back: boolean): Instance
			return scope:New("ScrollingFrame")({
				Name = "Details",
				Position = position,
				Size = size,
				Visible = visible,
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
						PaddingBottom = UDim.new(0, Theme.Stroke.Room),
					}),
					if back
						then Button(scope, {
							Name = "Back",
							LayoutOrder = -1,
							Size = UDim2.fromOffset(140, Theme.Size.MinTouch),
							Variant = "ghost",
							TextSize = Theme.TextSize.Small,
							Text = Text.T(scope, "quest.journal.back"),
							OnClick = function()
								phoneDetails:set(false)
								menuOpen:set(false)
							end,
						}) :: any
						else nil,
					scope:New("Frame")({
						Name = "Body",
						Size = UDim2.fromScale(1, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 8),
							}),
							detailContent :: any,
						},
					}),
				},
			})
		end

		-- the tabs: stone rows with their counts (PC), icons over their counts (a phone)
		local function tabButton(id: string, i: number, phone: boolean): Instance
			local isSelected = scope:Computed(function(use): boolean
				return use(tab) == id
			end)
			local hovered = scope:Value(false)
			local b = scope:Computed(function(use): Badge?
				return use(model).badges[id]
			end)
			local label = Text.T(scope, `quest.journal.tab.{id}`)
			local button = scope:New("TextButton")({
				Name = id,
				LayoutOrder = i,
				Size = if phone
					then UDim2.new(1 / #QuestRows.TABS, -4, 1, 0)
					else UDim2.new(1, 0, 0, Theme.Size.TabHeight),
				AutoButtonColor = false,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return Wood.stoneFace(use(isSelected), use(hovered))
				end),
				Text = if phone then TAB_GLYPH[id] or "•" else label,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(isSelected) then Theme.Stone.Text else Theme.Stone.TextMuted
				end),
				TextXAlignment = if phone then Enum.TextXAlignment.Center else Enum.TextXAlignment.Left,
				TextYAlignment = if phone then Enum.TextYAlignment.Top else Enum.TextYAlignment.Center,
				TextWrapped = false,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					if Fusion.peek(tab) ~= id then
						Sounds.play("click")
						tab:set(id)
					end
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, if phone then 2 else 14),
						PaddingRight = UDim.new(0, if phone then 2 else Theme.Padding.Small),
						PaddingTop = UDim.new(0, if phone then 4 else 0),
					}),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Stone.Edge,
					}),
					Wood.stoneLight(scope),
					Wood.bevel(scope),
					if phone
						then nil
						else scope:New("Frame")({
							Name = "Bar",
							Position = UDim2.fromOffset(-14, 6),
							Size = UDim2.new(0, 4, 1, -12),
							BackgroundColor3 = Theme.Brass.Bright,
							BorderSizePixel = 0,
							Visible = isSelected,
						}) :: any,
					badge(scope, b, phone),
				},
			})
			if phone then
				Tooltip.attach(scope, button :: GuiObject, label)
			end
			return button
		end

		local function sideTabs(): Instance
			local rows: { Instance } = {}
			for i, id in QuestRows.TABS do
				table.insert(rows, tabButton(id, i, false))
				-- a gap after "Teraz" and before "Kronika" (the mock-up's three groups)
				if id == "now" or id == "boss" then
					table.insert(
						rows,
						scope:New("Frame")({
							LayoutOrder = i,
							Name = "Gap",
							Size = UDim2.new(1, 0, 0, 6),
							BackgroundTransparency = 1,
						})
					)
				end
			end
			return scope:New("ScrollingFrame")({
				Name = "Tabs",
				Size = UDim2.new(0, QuestRows.LAYOUT.side, 1, 0),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollBarThickness = 4,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Stroke.Room),
						PaddingBottom = UDim.new(0, Theme.Stroke.Room),
						PaddingLeft = UDim.new(0, Theme.Stroke.Room),
						PaddingRight = UDim.new(0, Theme.Stroke.Room),
					}),
					rows :: any,
				},
			})
		end

		local function phoneTabs(): Instance
			local rows: { Instance } = {}
			for i, id in QuestRows.TABS do
				table.insert(rows, tabButton(id, i, true))
			end
			return scope:New("Frame")({
				Name = "Tabs",
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch + 10),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 4),
					}),
					rows :: any,
				},
			})
		end

		local L = QuestRows.LAYOUT
		if phone then
			local top = Theme.Size.MinTouch + 10 + L.gap
			local full = UDim2.new(1, 0, 1, -top)
			local at = UDim2.fromOffset(0, top)
			return {
				phoneTabs(),
				list(
					at,
					full,
					scope:Computed(function(u): boolean
						return not u(phoneDetails)
					end)
				),
				details(at, full, phoneDetails, true),
			}
		end
		-- the list and the panel share what the tabs leave (QuestRows.layout; tests/worldlayout: never under their
		-- narrowest on a screen that is not a phone), a seam between them
		local left = L.side + L.gap
		return {
			sideTabs(),
			scope:New("Frame")({
				Name = "Main",
				Position = UDim2.fromOffset(left, 0),
				Size = UDim2.new(1, -left, 1, 0),
				BackgroundTransparency = 1,
				[Children] = {
					list(UDim2.new(), UDim2.new(1 - L.panelShare, -L.gap / 2, 1, 0)),
					scope:New("Frame")({
						Name = "Seam",
						Position = UDim2.fromScale(1 - L.panelShare, 0),
						Size = UDim2.new(0, 1, 1, 0),
						BackgroundColor3 = Theme.Wood.Seam,
						BorderSizePixel = 0,
					}),
					details(
						UDim2.new(1 - L.panelShare, L.gap / 2, 0, 0),
						UDim2.new(L.panelShare, -L.gap / 2, 1, 0),
						nil,
						false
					),
				},
			}),
		}
	end

	-- the layout follows the device: three columns, or (a phone) the icons over the list / the details
	local layout = scope:Computed(function(use, s: Scope): { Instance }
		return build(s, use(compact))
	end)
	return layout :: any
end

return QuestJournal
