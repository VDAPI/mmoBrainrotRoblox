--!strict
-- The one "Rozmowa" window of an NPC (Q-dialogi, audit docs/zespol/questy/R01/dialogi.md, mock-up img/dialogi.png).
-- History: S27 (3D portrait, the world map's preview in portrait mode), S99 (hunting contracts), S102 (a talk step's
-- line), owner 2026-12-09 (talk steps), owner 2026-11-10 (the line's box holds the longest line).
--   * PC: two columns. At the left the NPC's bust (Logic/WorldLayout.conversation: 200x240 on a tall window) in an iron
--     frame with an amber glow, the name and role under it, then (while a matter is open) the services (shop, forge,
--     ...) and "Inne sprawy" (the NPC's other matters), so a matter opened at once never hides the shop. At the right
--     the matter, or at home the line, the matters and the services as in a phone's one column. A phone: one column under a low head row (a 56-px portrait beside the name), the other matters and the
--     services at the end of the pane.
--   * E opens the most important matter at once (Logic/Dialogue.firstMatter): a quest to hand in, then a talk step,
--     then the story's offer, then a side offer; with none of them the NPC's line and its list (the "home").
--   * A quest is the pane of UI/Screens/QuestDialog (hook, goal and reward, optional questions, "Przyjmij" in the
--     amber footer button). A talk step (Logic/QuestTalk) is one line of the player, or a pick of the tone where the
--     step has one: every line counts the step (remote QuestTalk), then the NPC's reply and "Dalej".
--   * After an accept or a hand-in the next matter shows in the same window (no closing, no blinking): a hand-in shows
--     its reward first (Components/RewardCard, owner 2026-12-29), until "Dalej" (or "Zamknij"); an accept with nothing more
--     to say here closes the window. QuestController (NpcQuests.Hooks) tracks a new side quest and reopens the window
--     after a cutscene that closed it.
--   * The innkeeper's gossip names an NPC with a quest for the character; a talk step's NPC keeps its line after it.
-- Hunting contracts open the board or the journal's hunting tab (OnQuest, NpcController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Components.Button)

local CitySeasonState = require(script.Parent.Parent.CitySeasonState)
local Cutscenes = require(ReplicatedStorage.Shared.Logic.Cutscenes)
local Device = require(script.Parent.Parent.Device)
local Dialogue = require(ReplicatedStorage.Shared.Logic.Dialogue)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcQuests = require(script.Parent.Parent.NpcQuests)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Preview = require(script.Parent.WorldMap.Preview)
local QuestDialog = require(script.Parent.QuestDialog)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local QuestTalk = require(ReplicatedStorage.Shared.Logic.QuestTalk)
local QuestText = require(script.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local RewardCard = require(script.Parent.Parent.Components.RewardCard)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Scale = require(script.Parent.Parent.Scale)
local Section = require(script.Parent.Parent.Components.Section)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local StoryRewards = require(ReplicatedStorage.Shared.Logic.StoryRewards)
local TableUtil = require(ReplicatedStorage.Shared.Util.TableUtil)
local Text = require(script.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Toast = require(script.Parent.Parent.Components.Toast)
local ViewSize = require(script.Parent.Parent.ViewSize)
local Voyages = require(ReplicatedStorage.Shared.Data.Voyages)
local Window = require(script.Parent.Parent.Components.Window)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

-- Both footer buttons: 4 px of wood above and below them in the footer's row (WindowFrame.FOOTER).
local FOOTER_BUTTON = UDim2.fromOffset(200, Theme.Size.ButtonHeight - 8)

local STORY_BUTTON = UDim2.fromOffset(130, 44) -- a phone's "Opowieść" in the head row

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
	OnService: (service: string) -> (),
	OnQuest: (row: NpcQuests.Row) -> (), -- a hunting contract's row (the board, the journal's hunting tab)
	Close: (() -> ())?,
}

-- What the pane shows: a quest (a row of UI/NpcQuests) or a talk step (by its quest); nil = the NPC's line and list.
-- "reward": what the hand-in just gave (`paid`), until "Next".
type Paid = { title: string, category: string, reward: StoryRewards.Summary, level: number }
type Matter = { kind: "quest" | "talk" | "reward", row: NpcQuests.Row?, quest: string?, paid: Paid? }

local GOSSIP_LINES = 3
local SIDE_ROW = 56 -- a matter in the side column: its title on two lines
local NAME_LINE = 26 -- a further line of a long name, and of a long role, under the bust
local ROLE_LINE = 18
local LATER_ORDER = 300 -- "Później" stands under the services
local SERVICE_ROW = 56 -- a service of the home on PC
local HIDDEN_SERVICES: { [string]: boolean } = { story = true, talk = true }
local REWARD_SLOT = 104 -- a reward's picture on PC
local REWARD_SLOT_PHONE = 56
local CONTINUE_WAIT = 1.5 -- seconds to wait for the state of an accept / hand-in before moving on anyway
local SETTLE = 0.25 -- the state of one accept / hand-in may come in several changes

local MARK: { [string]: { glyph: string, color: Color3 } } = {
	turnIn = { glyph = "?", color = Theme.Mark.Ready },
	offer = { glyph = "!", color = Theme.Mark.Available },
	active = { glyph = "…", color = Theme.Paper.TextMuted },
	later = { glyph = "·", color = Theme.Paper.TextMuted },
}

-- S102: the `line` of a talk / deliver objective of an active quest that points at this NPC (story first, then side
-- quests), or nil. Owner 2026-12-09: only once that step is done (before it, the talk step asks for it).
local function questLine(def: Npcs.NpcDef): string?
	local quests = State.Get({ "character", "quests" })
	local class = State.Get({ "character", "class" })
	local function lineOf(quest: SideQuests.QuestLike, progress: { number }): string?
		for i, objective in quest.objectives do
			if
				(objective.type == "talk" or objective.type == "deliver")
				and objective.line
				and (progress[i] or 0) >= objective.n
			then
				local npc = QuestLogic.npcFor(objective.npc, class)
				if objective.type == "deliver" and npc == nil then
					npc = quest.turnIn
				end
				if npc == def.id then
					return objective.line
				end
			end
		end
		return nil
	end
	local story, storyEntry = SideQuests.mainEntry(quests)
	local found = if story and storyEntry then lineOf(story, storyEntry.progress) else nil
	if found then
		return found
	end
	for id, entry in SideQuests.activeOf(quests) do
		local quest = Quests.npcQuest(id)
		local line = if quest and type(entry) == "table"
			then lineOf(quest, if type(entry.progress) == "table" then entry.progress else {})
			else nil
		if line then
			return line
		end
	end
	return nil
end

-- S105: NPCs with a spring greeting (npc.<id>.greetingSpring).
local SPRING_GREETINGS: { [string]: boolean } = { captain = true, brother_anzelm = true, healer = true }

-- Line of an NPC for this visit: [key, args]. Lines rotate at random; the innkeeper's gossip names an NPC with
-- a quest the character can take now.
local function pickLine(def: Npcs.NpcDef): (string, { [string]: any }?)
	local quest = questLine(def)
	if quest then
		return quest, nil
	end
	if def.gossip then
		local quests = State.Get({ "character", "quests" })
		local level = State.Get({ "character", "level" }) or 1
		local givers = SideQuests.giversWithWork(quests, level, def.id)
		if #givers > 0 and math.random() < 0.75 then
			-- mostly the nearest level, sometimes the next one
			local giver = Npcs.get(givers[if #givers > 1 and math.random() < 0.3 then 2 else 1])
			if giver then
				return `npc.{def.id}.gossip{math.random(1, GOSSIP_LINES)}`,
					{ npc = `@{giver.nameKey}`, where = `@npc.{giver.id}.where` }
			end
		end
	end
	-- S105: in the first spring of Vaelthorn (the finale handed in, Logic/CitySeason) the captain, Anzelm and the
	-- healer greet the player with a warmer word
	if SPRING_GREETINGS[def.id] and CitySeasonState.current() == "spring" and math.random() < 0.6 then
		return `npc.{def.id}.greetingSpring`, nil
	end
	local count = def.lines or 0
	if count > 0 and math.random() < 0.8 then
		return `npc.{def.id}.line{math.random(1, count)}`, nil
	end
	return def.greetingKey, nil
end

-- "@key" arguments are localized too (like Toast arguments).
local function lineText(use: Fusion.Use, key: string, args: { [string]: any }?): string
	if not args then
		return Text.get(use, key)
	end
	local resolved = {}
	for name, value in args do
		resolved[name] = if type(value) == "string" and string.sub(value, 1, 1) == "@"
			then Text.get(use, string.sub(value, 2))
			else value
	end
	return Text.get(use, key, resolved)
end

local function sameMatter(a: Matter?, b: Matter?): boolean
	if a == nil or b == nil then
		return a == b
	end
	if a.kind ~= b.kind then
		return false
	end
	if a.kind == "talk" then
		return a.quest == b.quest
	elseif a.kind == "reward" then
		return a.paid == b.paid
	end
	local ra, rb = a.row, b.row
	return ra ~= nil and rb ~= nil and ra.kind == rb.kind and ra.id == rb.id
end

-- One row of the NPC's list (a quest with its mark, or a talk step "»"): the mark, the category and the title (the
-- narrow side column: the title alone, on two lines).
local function listRow(
	s: Scope,
	order: number,
	height: number,
	glyph: string,
	color: Color3,
	tag: string,
	title: string,
	muted: boolean,
	strong: boolean,
	onClick: () -> (),
	count: number? -- several in one row: a pill at the right end
): Instance
	local pill = if count and count > 1 then 38 else 0
	return s:New("TextButton")({
		Name = "Matter",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, height),
		BackgroundColor3 = Theme.Paper.Raised,
		BackgroundTransparency = if muted then 0.5 else 0,
		AutoButtonColor = not muted,
		Text = "",
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			onClick()
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = color,
				Thickness = if strong then Theme.Stroke.Normal else Theme.Stroke.Thin,
				Transparency = if muted then 0.6 else 0.1,
			}),
			s:New("TextLabel")({
				Size = UDim2.new(0, 32, 1, 0),
				BackgroundTransparency = 1,
				Text = glyph,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = color,
			}),
			s:New("TextLabel")({
				Position = UDim2.fromOffset(34, 0),
				Size = UDim2.new(1, -40 - pill, 1, 0),
				TextWrapped = tag == "",
				BackgroundTransparency = 1,
				RichText = true,
				TextTruncate = Enum.TextTruncate.AtEnd,
				Text = if tag ~= ""
					then `<font color="{Theme.hex(Theme.Paper.TextMuted)}">{tag}</font>  {title}`
					else title,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = if tag == "" then Theme.TextSize.Small else Theme.TextSize.Body,
				TextColor3 = if muted then Theme.Paper.TextMuted else Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			if pill > 0
				then s:New("TextLabel")({
					Name = "Count",
					AnchorPoint = Vector2.new(1, 0.5),
					Position = UDim2.new(1, -8, 0.5, 0),
					Size = UDim2.fromOffset(34, 24),
					BackgroundColor3 = Theme.Paper.Sunken,
					Text = tostring(count),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				}) :: any
				else nil,
		},
	})
end

-- The room inside the window above its footer (Components/Window's own sums), before it is on screen.
local function bodyOf(touch: boolean, compact: boolean, screen: Vector2, bar: number): ViewSize.Size
	local w = if touch then screen.X else WindowFrame.NPC.w
	local h = if touch then screen.Y - bar else WindowFrame.NPC.h
	local pad = if compact then WindowFrame.PADDING_COMPACT else WindowFrame.PADDING
	local header = if compact then WindowFrame.HEADER_COMPACT else WindowFrame.HEADER
	local drop = if compact then WindowFrame.FOOTER_DROP_COMPACT else WindowFrame.FOOTER_DROP
	return { w = w - 2 * pad, h = h - header - 2 * pad - (WindowFrame.FOOTER + WindowFrame.FOOTER_GAP - drop) }
end

local function NpcDialog(scope: Scope, props: Props): Window.Parts
	-- owner 2026-12-29: the quests as the talk shows them. After an accept or a hand-in they stand still until the next
	-- matter is up, so the pane goes from one matter to the next without the taken quest's own page in between.
	local liveQuests = State.Value({ "character", "quests" })
	local quests = scope:Value(TableUtil.deepCopy(Fusion.peek(liveQuests)))
	local level = State.Value({ "character", "level" })
	local class = State.Value({ "character", "class" })
	local def = scope:Computed(function(use): Npcs.NpcDef?
		local id = use(props.NpcId)
		return if id then Npcs.get(id) else nil
	end)

	-- Logic/WorldLayout over the measured body (above the footer)
	-- (owner 2026-12-29: ViewSize keeps the size through the window's motion, and until it is measured the window's own
	-- size is known, so the first frame is already the final one)
	local view = ViewSize.new(scope)
	local layout = scope:Computed(function(use): WorldLayout.Conversation
		local touch = use(Device.Touch) == true
		local compact = use(PhoneLayout.Compact)
		local size = use(view.size)
			or bodyOf(touch, compact, use(Scale.VirtualSize), use(Scale.TopBar) / use(Scale.Value))
		return WorldLayout.conversation(size, WorldLayout.device(touch, compact))
	end)
	local phone = scope:Computed(function(use): boolean
		return use(layout).side == 0
	end)

	local matter = scope:Value(nil :: Matter?)
	-- the reply of a talk step said in this visit (the step itself is counted then, so QuestTalk.find forgets it)
	type TalkReply = { quest: string, step: QuestTalk.Step, keys: { string } }
	local talkReply = scope:Value(nil :: TalkReply?)
	local talkBusy = scope:Value(false)

	-- The most important matter now (Logic/Dialogue.firstMatter); `accepted`: right after an accept.
	local function pickMatter(accepted: boolean?): Matter?
		local npcId = Fusion.peek(props.NpcId)
		if not npcId then
			return nil
		end
		local q = State.Get({ "character", "quests" })
		local lvl = tonumber(State.Get({ "character", "level" })) or 1
		local cls = State.Get({ "character", "class" })
		local rows = NpcQuests.rows(q, lvl, npcId)
		local steps = QuestTalk.pending(q, if type(cls) == "string" then cls else nil, npcId)
		local index, talkQuest = Dialogue.firstMatter(rows :: any, steps :: any, accepted)
		if index then
			return { kind = "quest", row = rows[index] }
		elseif talkQuest then
			return { kind = "talk", quest = talkQuest }
		end
		return nil
	end

	local function show(next: Matter?)
		talkReply:set(nil)
		matter:set(next)
	end

	-- A new visit: the matter asked from outside (NpcQuests.Request) or the most important one.
	local function start()
		local request = Fusion.peek(NpcQuests.Request)
		if request and request.npc == Fusion.peek(props.NpcId) then
			NpcQuests.Request:set(nil)
			show({ kind = "quest", row = request.row })
		else
			show(pickMatter(false))
		end
	end
	start()
	scope:Observer(def):onChange(start)
	scope:Observer(NpcQuests.Request):onChange(function()
		local request = Fusion.peek(NpcQuests.Request)
		if request and request.npc == Fusion.peek(props.NpcId) then
			start()
		end
	end)

	local function close()
		if props.Close then
			props.Close()
		end
	end

	-- After an accept / hand-in: the next matter once its state has come (or after CONTINUE_WAIT).
	local waiting: { handedIn: boolean, token: number }? = nil
	local settling = scope:Value(false)
	local levelBefore = 1 -- when the hand-in was sent
	local acting = scope:Value(false) -- the accept / hand-in is on its way to the server
	local arrived = false -- its state came before its answer
	local goOn = false -- "Next" was pressed on the reward before the state came
	local tokens = 0
	local function advance(token: number)
		local w = waiting
		if not w or w.token ~= token then
			return
		end
		waiting = nil
		settling:set(false)
		quests:set(TableUtil.deepCopy(Fusion.peek(liveQuests)))
		local current = Fusion.peek(matter)
		if current and current.kind == "reward" and not goOn then
			return -- the reward stays until the player goes on
		end
		local next = pickMatter(not w.handedIn)
		if next or w.handedIn then
			show(next)
		else
			close()
		end
	end
	scope:Observer(matter):onChange(function()
		local m = Fusion.peek(matter)
		NpcQuests.Rewarding:set(m ~= nil and m.kind == "reward")
	end)
	NpcQuests.Talking:set(true)
	table.insert(scope, function()
		NpcQuests.Talking:set(false)
		NpcQuests.Rewarding:set(false)
	end)
	-- The matter after the reward on show ("Next"); nil: nothing more here, the button closes the window.
	local afterReward = scope:Computed(function(use): Matter?
		local m = use(matter)
		local _ = use(quests)
		return if m and m.kind == "reward" then pickMatter(false) else nil
	end)
	local function leaveReward()
		if waiting then
			goOn = true
			return
		end
		local next = pickMatter(false)
		local npcId = Fusion.peek(props.NpcId)
		if not next then
			close()
			return
		end
		show(next)
		-- a scene of the hand-in waited for the reward: the conversation opens again after it
		local scenes = Cutscenes.pending(State.Get({ "character", "quests", "scenes" }))
		if npcId and #scenes > 0 and NpcQuests.Hooks.acted then
			NpcQuests.Hooks.acted(npcId, true)
		end
	end
	scope:Observer(liveQuests):onChange(function()
		local w = waiting
		if w then
			task.delay(SETTLE, advance, w.token)
		elseif Fusion.peek(acting) then
			arrived = true
		else
			quests:set(TableUtil.deepCopy(Fusion.peek(liveQuests)))
		end
	end)
	scope:Observer(acting):onChange(function()
		if Fusion.peek(acting) then
			arrived = false
			levelBefore = tonumber(Fusion.peek(level)) or 1
		elseif not waiting then
			quests:set(TableUtil.deepCopy(Fusion.peek(liveQuests))) -- refused: the page follows the state again
		end
	end)
	local function onDone(row: NpcQuests.Row, handedIn: boolean, reward: StoryRewards.Summary)
		local npcId = Fusion.peek(props.NpcId)
		if handedIn then
			-- a chapter's end has its own card over the screen (ChapterCardController)
			if not (row.kind == "main" and Quests.Main.chapterEnd(row.id)) then
				show({
					kind = "reward",
					paid = {
						title = Text.now(`quest.{row.id}.title`),
						category = row.category :: string,
						reward = reward,
						level = levelBefore,
					},
				})
			end
		elseif NpcQuests.Hooks.accepted then
			NpcQuests.Hooks.accepted(row)
		end
		local rewarded = Fusion.peek(matter)
		if npcId and NpcQuests.Hooks.acted and not (rewarded and rewarded.kind == "reward") then
			NpcQuests.Hooks.acted(npcId, handedIn)
		end
		tokens += 1
		goOn = false
		local token = tokens
		waiting = { handedIn = handedIn, token = token }
		settling:set(true)
		task.delay(if arrived then SETTLE else CONTINUE_WAIT, advance, token)
	end

	local questRow = scope:Computed(function(use): NpcQuests.Row?
		local m = use(matter)
		return if m and m.kind == "quest" then m.row else nil
	end)
	local questPane = QuestDialog.pane(scope, {
		NpcId = props.NpcId,
		Row = questRow,
		Quests = quests,
		Busy = acting,
		Layout = layout,
		Done = onDone,
	})

	-- The talk step on show (its reply once said in this visit).
	local talkStep = scope:Computed(function(use): QuestTalk.Step?
		local m = use(matter)
		local npcId = use(props.NpcId)
		if not m or m.kind ~= "talk" or not m.quest or not npcId then
			return nil
		end
		local reply = use(talkReply)
		if reply and reply.quest == m.quest then
			return reply.step
		end
		local cls = use(class)
		return QuestTalk.find(use(quests), if type(cls) == "string" then cls else nil, npcId, m.quest)
	end)
	local function sayLine(step: QuestTalk.Step, optionId: string)
		local npcId = Fusion.peek(props.NpcId)
		if not npcId or Fusion.peek(talkBusy) then
			return
		end
		talkBusy:set(true)
		task.spawn(function()
			local ok, err = Net.Invoke("QuestTalk", npcId, step.quest)
			talkBusy:set(false)
			if ok then
				talkReply:set({ quest = step.quest, step = step, keys = QuestTalk.replyOf(step, optionId) })
			else
				Sounds.play("error")
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- The services of this NPC. Shop audit 2026-12-15 (P1, P3): a shop's button names what it sells
	-- (`shop.name.<shop>`); the monk's EXP freeze is one button that opens its own window (NpcController).
	-- Wybrzeże Mgieł: the captain's "voyage" is one button per voyage (Data/Voyages), disabled with "Wkrótce" while closed.
	type ServiceRow = { id: string, key: string, args: { [string]: any }?, soon: boolean? }
	local services = scope:Computed(function(use): { ServiceRow }
		local d = use(def)
		local out: { ServiceRow } = {}
		if not d then
			return out
		end
		for _, service in d.services do
			if HIDDEN_SERVICES[service] then
				continue
			end
			if service == "voyage" then
				for _, voyage in Voyages.list do
					table.insert(out, { id = `voyage:{voyage.id}`, key = voyage.nameKey, soon = not voyage.open })
				end
				continue
			end
			local key = `npc.service.{service}`
			if service == "shop" and d.shop and Locale.has(`shop.name.{d.shop}`, use(Text.Lang)) then
				key = `shop.name.{d.shop}`
			elseif service == "quests" and d.body == "board" then
				key = "quest.journal.tab.notices" -- a notice board opens the notices, the journal's word
			end
			table.insert(out, { id = service, key = key })
		end
		return out
	end)

	-- The NPC's matters as list rows (talk steps, then the quests of UI/NpcQuests), without the one on show.
	-- `side`: the narrow column's rows, without the category. Second: whether any of them can be done now.
	local function matterRows(use: Fusion.Use, s: Scope, first: number, side: boolean?): ({ Instance }, boolean)
		local height = if side then SIDE_ROW else Theme.Size.RowHeight
		local d = use(def)
		local list: { Instance } = {}
		-- owner 2026-12-27: only what can be done here now; what comes later is folded at the end, the lowest level first
		local later: { Instance } = {}
		if not d then
			return list, false
		end
		local lvl = use(level) or 1
		local ready = false
		local current = use(matter)
		local order = first
		local cls = use(class)
		for _, step in QuestTalk.pending(use(quests), if type(cls) == "string" then cls else nil, d.id) do
			local m: Matter = { kind = "talk", quest = step.quest }
			if sameMatter(m, current) then
				continue
			end
			order += 1
			ready = true
			local category = Quests.categoryOf(step.quest) or step.kind
			table.insert(
				list,
				listRow(
					s,
					order,
					height,
					"»",
					Theme.Mark.Primary,
					if side then "" else TextCase.upper(Text.get(use, `quest.tab.{category}`)),
					Text.get(
						use,
						if step.objective.type == "deliver" then "quest.talk.rowDeliver" else "quest.talk.row",
						{ quest = Text.get(use, `quest.{step.quest}.title`) }
					),
					false,
					true,
					function()
						show(m)
					end
				)
			)
		end
		for _, row in NpcQuests.rows(use(quests), lvl, d.id) do
			local m: Matter = { kind = "quest", row = row }
			-- the contracts have their own service button ("Zlecenia")
			local listed = row.kind == "contract" and table.find(d.services, "quests") ~= nil
			if listed or sameMatter(m, current) then
				continue
			end
			order += 1
			ready = ready or row.mode ~= "later"
			local style = MARK[row.mode]
			local contract = if row.kind == "contract" then Quests.Contracts.get(row.id) else nil
			-- S134k: several hunting contracts in one row ("Hunting contracts: 4")
			local title = if contract and (row.count or 1) > 1
				then Text.get(use, "contract.titleGroup")
				elseif contract then QuestText.contractTitle(
					function(key: string, args: { [string]: any }?): string
						return Text.get(use, key, args)
					end,
					contract
				)
				else Text.get(use, `quest.{row.id}.title`)
			local suffix = if row.mode == "later"
				then (if NpcQuests.minLevel(row) > lvl
					then `  ({Text.get(use, "quest.fromLevel", { level = NpcQuests.minLevel(row) })})`
					else `  ({Text.get(use, "quest.later.afterShort")})`)
				elseif row.mode == "turnIn" then `  ({Text.get(use, "quest.readyShort")})`
				else ""
			-- final UI review 2026-11-11: the quest's category, the word its window, the map's card and the journal's tab
			-- use ("GŁÓWNE", never "FABUŁA" here and "GŁÓWNE" one tap later)
			local tag = if side then "" else TextCase.upper(Text.get(use, `quest.tab.{row.category}`))
			-- every row in one text size (UI review 4); a long title wraps in the side column
			local label = `{title}{suffix}`
			table.insert(
				if row.mode == "later" then later else list,
				listRow(
					s,
					order,
					height,
					style.glyph,
					style.color,
					tag,
					label,
					row.mode == "later",
					row.mode == "turnIn" or row.mode == "offer",
					function()
						if row.kind == "contract" then
							props.OnQuest(row)
						else
							show(m)
						end
					end,
					if contract then row.count else nil
				)
			)
		end
		if #later > 0 then
			table.insert(
				list,
				Section.new(s, {
					Id = "npcLater",
					Title = Text.get(use, "quest.later.title", { n = #later }),
					Children = later,
					LayoutOrder = LATER_ORDER,
				})
			)
		end
		return list, ready
	end

	local function serviceButton(s: Scope, service: ServiceRow, order: number, size: UDim2, primary: boolean): Instance
		return Button(s, {
			LayoutOrder = order,
			Text = Text.T(s, service.key, service.args),
			Variant = if primary then "primary" else "secondary",
			Size = size,
			Disabled = service.soon == true,
			Reason = if service.soon then Text.T(s, Voyages.SOON_KEY) else nil,
			OnClick = function()
				if not service.soon then
					props.OnService(service.id)
				end
			end,
		})
	end
	-- The side column's services, one under another.
	local function serviceButtons(use: Fusion.Use, s: Scope, first: number): { Instance }
		local list: { Instance } = {}
		for i, service in use(services) do
			table.insert(list, serviceButton(s, service, first + i, UDim2.new(1, 0, 0, Theme.Size.ButtonHeight), false))
		end
		return list
	end
	-- The pane's services, two in a row (an odd first one the whole width), so a phone shows them all at once.
	local function serviceRows(use: Fusion.Use, s: Scope, first: number, primaryFirst: boolean): { Instance }
		local rows = use(services)
		local list: { Instance } = {}
		local height = if use(phone) then Theme.Size.ButtonHeight else SERVICE_ROW
		local i = 1
		while i <= #rows do
			local pair = (#rows - i) % 2 == 1
			local size = if pair then UDim2.new(0.5, -Theme.Padding.Small / 2, 1, 0) else UDim2.fromScale(1, 1)
			table.insert(
				list,
				s:New("Frame")({
					Name = "Services",
					LayoutOrder = first + i,
					Size = UDim2.new(1, 0, 0, height),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, Theme.Padding.Small),
						}),
						serviceButton(s, rows[i], 1, size, primaryFirst and i == 1),
						if pair then serviceButton(s, rows[i + 1], 2, size, false) else nil :: any,
					},
				})
			)
			i += if pair then 2 else 1
		end
		return list
	end

	-- The home of an NPC with one to three open services has them in the footer, where a quest has its buttons.
	local footerServices = scope:Computed(function(use): boolean
		local list = use(services)
		for _, service in list do
			if service.soon then
				return false
			end
		end
		return #list >= 1 and #list <= 3
	end)

	-- The home: the NPC's line in the bubble ((i) for the rest of a shortened greeting), then its matters and services.
	local visitLine = scope:Computed(function(use): { key: string, args: { [string]: any }? }?
		local d = use(def)
		if not d then
			return nil
		end
		local key, args = pickLine(d)
		return { key = key, args = args }
	end)
	local homeRows = scope:Computed(function(use, s: Scope): { Instance }
		local list: { Instance } = {}
		if use(matter) ~= nil then
			return list
		end
		local l = use(visitLine)
		local bubble = QuestDialog.bubble(s, 10, if l then lineText(use, l.key, l.args) else "")
		-- owner 2026-10-21: a greeting shortened to its first sentence keeps the rest behind an "i" (`<key>.info`)
		if l and Locale.has(`{l.key}.info`, use(Text.Lang)) then
			InfoTip.new(s, {
				Name = "LineInfo",
				Text = Text.get(use, `{l.key}.info`),
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, WorldLayout.BUBBLE_PAD - 4, 0, 4 - WorldLayout.BUBBLE_PAD),
			}).Parent =
				bubble
		end
		table.insert(list, bubble)
		local rows, ready = matterRows(use, s, 20)
		for _, row in rows do
			table.insert(list, row)
		end
		if #rows == 0 and #use(services) == 0 then
			table.insert(
				list,
				s:New("TextLabel")({
					LayoutOrder = 19,
					Size = UDim2.new(1, 0, 0, 30),
					BackgroundTransparency = 1,
					Text = Text.get(use, "quest.nothing"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
		end
		-- up to three services are the footer's buttons
		if not use(footerServices) then
			for _, button in serviceRows(use, s, 200, not ready) do
				table.insert(list, button)
			end
		end
		return list
	end)

	-- A talk step: the NPC's opening (or its reply once said), the player's line or the two tones.
	local talkRows = scope:Computed(function(use, s: Scope): { Instance }
		local list: { Instance } = {}
		local step = use(talkStep)
		if not step then
			return list
		end
		local reply = use(talkReply)
		local said = reply ~= nil and reply.quest == step.quest
		local category = Quests.categoryOf(step.quest) or step.kind
		if not use(phone) then
			table.insert(list, QuestDialog.head(s, use, 10, category, Text.get(use, `quest.{step.quest}.title`), nil))
		end
		local line: string
		if said and reply then
			local texts: { string } = {}
			for _, key in reply.keys do
				table.insert(texts, Text.get(use, key))
			end
			line = table.concat(texts, " ")
		else
			line = Text.get(use, QuestTalk.openOf(step))
		end
		table.insert(list, QuestDialog.bubble(s, 11, line))
		if said then
			return list
		end
		local options = QuestTalk.options(step)
		local tone = #options > 1
		table.insert(
			list,
			QuestDialog.caption(s, 12, Text.get(use, if tone then "quest.dialog.tone" else "quest.dialog.say"))
		)
		local busy = use(talkBusy)
		for i, option in options do
			table.insert(
				list,
				QuestDialog.choiceRow(s, {
					Order = 12 + i,
					Number = if tone then i else nil,
					Text = `» „{lineText(use, option.key, option.args)}”`,
					Muted = busy,
					Strong = true,
					OnClick = function()
						sayLine(step, option.id)
					end,
				})
			)
		end
		return list
	end)

	-- A hand-in's reward, until "Next" (owner 2026-12-29: a green line of 1.6 s over the next offer was easy to miss).
	local rewardRow = scope:Computed(function(use, s: Scope): { Instance }
		local m = use(matter)
		local paid = if m then m.paid else nil
		if not paid then
			return {}
		end
		local small = use(phone)
		local now = tonumber(use(level)) or 1
		local rows: { any } = RewardCard.rows(s, {
			Key = "talk",
			Title = if small then nil else paid.title, -- a phone names it in the head row
			Summary = paid.reward,
			Slot = if small then REWARD_SLOT_PHONE else REWARD_SLOT,
			Big = not small,
			Level = if now > paid.level then now else nil,
		})
		return {
			s:New("Frame")({
				Name = "Reward",
				LayoutOrder = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Paper.Sunken,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					s:New("UIStroke")({ Color = Theme.Mark.Story, Thickness = Theme.Stroke.Thick }),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, if small then 8 else Theme.Padding.Large),
						PaddingBottom = UDim.new(0, if small then 8 else Theme.Padding.Large),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					s:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						Padding = UDim.new(0, if small then 4 else 10),
					}),
					rows :: any,
				},
			}),
		}
	end)

	-- PC: the services, then "Inne sprawy", under the bust while a matter is open (the home lists both in the pane).
	local sideRows = scope:Computed(function(use, s: Scope): { Instance }
		if use(phone) or use(matter) == nil then
			return {}
		end
		local list = serviceButtons(use, s, 0)
		local rows = matterRows(use, s, 101, true)
		if #rows > 0 then
			table.insert(list, QuestDialog.caption(s, 100, Text.get(use, "quest.dialog.others")))
			for _, row in rows do
				table.insert(list, row)
			end
		end
		return list
	end)

	local preview = Preview.new(scope, nil, { portrait = true })
	local function showPortrait()
		local d = Fusion.peek(def)
		preview.show(if d and d.body ~= "board"
			then { kind = "npc", id = d.id, glyph = d.icon, art = UiArt.serviceOfNpc(d) }
			else {
				kind = "glyph",
				id = "",
				glyph = if d then d.icon else "?",
				art = if d then UiArt.serviceOfNpc(d) else nil,
				color = Theme.Paper.Text,
			})
	end
	scope:Observer(def):onChange(showPortrait)
	task.defer(showPortrait)

	local function npcText(use: Fusion.Use, suffix: string?): string
		local d = use(def)
		if not d then
			return ""
		end
		return if suffix then Text.get(use, `npc.{d.id}.{suffix}`) else Text.get(use, d.nameKey)
	end

	-- the matter a phone's head row names in place of the NPC (the pane then starts with the line)
	local phoneMatter = scope:Computed(function(use): { title: string, category: string, level: number?, low: boolean }?
		local m = use(matter)
		if not use(phone) or not m then
			return nil
		end
		local row = m.row
		local paid = m.paid
		if paid then
			return { title = paid.title, category = paid.category, level = nil :: number?, low = false }
		elseif m.kind == "quest" and row then
			return {
				title = Text.get(use, `quest.{row.id}.title`),
				category = row.category :: string,
				level = row.level,
				low = row.mode == "offer" and NpcMarks.isLow(row.level, tonumber(use(level)) or 1),
			}
		end
		local step = use(talkStep)
		return if step
			then {
				title = Text.get(use, `quest.{step.quest}.title`),
				category = (Quests.categoryOf(step.quest) or step.kind) :: string,
				level = nil :: number?,
				low = false,
			}
			else nil
	end)
	-- the role; a phone also says what the NPC sells (shop audit 2026-12-15 P1: "Lekarka · Mikstury"), on PC the
	-- service buttons say it
	local roleText = scope:Computed(function(use): string
		local d = use(def)
		if not d then
			return ""
		end
		-- a phone names the open matter in the head row: its title over the NPC, the category and the level
		local shown = use(phoneMatter)
		if shown then
			local category = `<font color="{Theme.hex(QuestDialog.categoryColor(shown.category))}">{TextCase.upper(
				Text.get(use, `quest.tab.{shown.category}`)
			)}</font>`
			local at = if shown.level then `  {Text.get(use, "quest.dialog.level", { level = shown.level })}` else ""
			return `{category}{at}  ·  {npcText(use)}`
		end
		local role = npcText(use, "role")
		-- "Kowal Dorgan", "Mistrz Areny" and a board say the role already
		local name, low = string.lower(npcText(use)), string.lower(role)
		if d.body == "board" or string.find(name, low, 1, true) or string.find(low, name, 1, true) then
			role = ""
		end
		if d.offer and use(phone) then
			return if role == "" then npcText(use, "offer") else `{role} · {npcText(use, "offer")}`
		end
		return role
	end)
	-- a long name or role under the bust: a size smaller, then more lines that move what stands under it (`name`,
	-- `role`: the room of the lines past the first; an empty role gives its line back)
	local nameFit = scope:Computed(function(use): { size: number, name: number, role: number }
		local room = use(layout).side - 4
		local name = npcText(use)
		local size = Theme.TextSize.Large
		if use(phone) then
			return { size = size, name = 0, role = 0 }
		end
		size = TextMeasure.fitSize(use, name, Theme.Fonts.Display, size, Theme.TextSize.Body + 1, room)
		local lines, line = 1, ""
		for word in string.gmatch(name, "%S+") do
			local longer = if line == "" then word else `{line} {word}`
			if line ~= "" and TextMeasure.width(use, longer, Theme.Fonts.Display, size) > room then
				lines += 1
				line = word
			else
				line = longer
			end
		end
		local role = use(roleText)
		local wide = TextMeasure.width(use, role, Theme.Fonts.BodyMedium, Theme.TextSize.Small) > room
		return {
			size = size,
			name = (lines - 1) * NAME_LINE,
			role = if role == "" then -ROLE_LINE elseif wide then ROLE_LINE else 0,
		}
	end)

	-- a phone's story switch at the right of the head row, left of a low offer's (i)
	local storySwitch = scope:Computed(function(use): boolean
		return use(phoneMatter) ~= nil and use(questPane.HasStory)
	end)
	local headRoom = scope:Computed(function(use): number
		local shown = use(phoneMatter)
		return (if use(storySwitch) then STORY_BUTTON.X.Offset + 12 else 0) + (if shown and shown.low then 40 else 0)
	end)

	local measure = scope:New("Frame")({
		Name = "Measure",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
	})
	view.watch(measure)
	local content = {
		measure,
		view.ruler,
		-- the bust: an iron frame with an amber glow round it
		scope:New("Frame")({
			Name = "PortraitGlow",
			Position = UDim2.fromOffset(Theme.Stroke.Room, Theme.Stroke.Room),
			Size = scope:Computed(function(use): UDim2
				local portrait = use(layout).portrait
				return UDim2.fromOffset(portrait.w - 2 * Theme.Stroke.Room, portrait.h - 2 * Theme.Stroke.Room)
			end),
			BackgroundColor3 = Theme.Paper.Sunken,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
				scope:New("UIStroke")({
					Color = Theme.Mark.Primary,
					Thickness = Theme.Stroke.Room,
					Transparency = 0.65,
				}),
				scope:New("Frame")({
					Name = "Portrait",
					Size = UDim2.fromScale(1, 1),
					BackgroundColor3 = Theme.Paper.Sunken,
					ClipsDescendants = true,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
						scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thick }),
						preview.frame,
					},
				}),
			},
		}),
		scope:New("TextLabel")({
			Name = "Name",
			Position = scope:Computed(function(use): UDim2
				local l = use(layout)
				return if use(phone)
					then UDim2.fromOffset(l.portrait.w + 12, 4)
					else UDim2.fromOffset(0, l.portrait.h + 6)
			end),
			Size = scope:Computed(function(use): UDim2
				local l = use(layout)
				return if use(phone)
					then UDim2.new(1, -(l.portrait.w + 12 + use(headRoom)), 0, 30)
					else UDim2.fromOffset(l.side, 30 + use(nameFit).name)
			end),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local shown = use(phoneMatter)
				return if shown then shown.title else npcText(use)
			end),
			FontFace = Theme.Fonts.Display,
			TextSize = scope:Computed(function(use): number
				return use(nameFit).size
			end),
			TextWrapped = scope:Computed(function(use): boolean
				return use(nameFit).name > 0
			end),
			TextColor3 = Theme.Paper.Heading,
			TextXAlignment = scope:Computed(function(use): Enum.TextXAlignment
				return if use(phone) then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
			end),
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
		scope:New("TextLabel")({
			Name = "Role",
			Position = scope:Computed(function(use): UDim2
				local l = use(layout)
				return if use(phone)
					then UDim2.fromOffset(l.portrait.w + 12, 34)
					else UDim2.fromOffset(0, l.portrait.h + 36 + use(nameFit).name)
			end),
			Size = scope:Computed(function(use): UDim2
				local l = use(layout)
				return if use(phone)
					then UDim2.new(1, -(l.portrait.w + 12 + use(headRoom)), 0, 20)
					else UDim2.fromOffset(l.side, 20 + math.max(0, use(nameFit).role))
			end),
			BackgroundTransparency = 1,
			RichText = true,
			Text = roleText,
			TextWrapped = scope:Computed(function(use): boolean
				return use(nameFit).role > 0
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.TextMuted,
			TextXAlignment = scope:Computed(function(use): Enum.TextXAlignment
				return if use(phone) then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center
			end),
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
		-- S98: an offer far below the character pays less than hunting at its level
		scope:Computed(function(use, s: Scope): Instance?
			local shown = use(phoneMatter)
			return if shown and shown.low
				then InfoTip.new(s, {
					Name = "LowInfo",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -Theme.Padding.Small, 0, Theme.Padding.Small),
					Text = Text.get(use, "quest.lowLevel"),
				})
				else nil
		end) :: any,
		scope:Computed(function(use, s: Scope): Instance?
			if not use(storySwitch) then
				return nil
			end
			local shown = use(phoneMatter)
			return Button(s, {
				Name = "Story",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, if shown and shown.low then -48 else -Theme.Padding.Small, 0, 4),
				Size = STORY_BUTTON,
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Text = Text.get(use, if use(questPane.StoryOpen) then "quest.card.storyOpen" else "quest.card.story"),
				OnClick = function()
					questPane.StoryOpen:set(not Fusion.peek(questPane.StoryOpen))
				end,
			})
		end) :: any,
		scope:New("ScrollingFrame")({
			Name = "Others",
			Visible = scope:Computed(function(use): boolean
				return use(layout).others ~= nil
			end),
			Position = scope:Computed(function(use): UDim2
				local box = use(layout).others
				local fit = use(nameFit)
				return if box then UDim2.fromOffset(box.left, box.top + fit.name + fit.role) else UDim2.new()
			end),
			Size = scope:Computed(function(use): UDim2
				local box = use(layout).others
				local fit = use(nameFit)
				return if box
					then UDim2.fromOffset(box.right - box.left, box.bottom - box.top - fit.name - fit.role)
					else UDim2.new()
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollBarThickness = 4,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, Theme.Padding.Small),
				}),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingRight = UDim.new(0, 10),
				}),
				sideRows :: any,
			},
		}),
		scope:New("ScrollingFrame")({
			Name = "Pane",
			Position = scope:Computed(function(use): UDim2
				local pane = use(layout).pane
				return UDim2.fromOffset(pane.left, pane.top)
			end),
			Size = scope:Computed(function(use): UDim2
				local pane = use(layout).pane
				return UDim2.fromOffset(pane.right - pane.left, pane.bottom - pane.top)
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				scope:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, Theme.Padding.Small),
				}),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 14),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingBottom = UDim.new(0, Theme.Stroke.Room),
				}),
				rewardRow :: any,
				homeRows :: any,
				questPane.Rows :: any,
				talkRows :: any,
			},
		}),
	}

	-- What is left once the matter on show is put aside: the other matters (a later quest is no reason to stay) and the
	-- services. None: "Nie teraz" closes the window.
	local othersLeft = scope:Computed(function(use): number
		local npcId = use(props.NpcId)
		if not npcId then
			return 0
		end
		local q = use(quests)
		local cls = use(class)
		local current = use(matter)
		local count = #use(services)
		for _, step in QuestTalk.pending(q, if type(cls) == "string" then cls else nil, npcId) do
			count += if sameMatter({ kind = "talk", quest = step.quest }, current) then 0 else 1
		end
		for _, row in NpcQuests.rows(q, tonumber(use(level)) or 1, npcId) do
			local shown = row.mode == "later" or sameMatter({ kind = "quest", row = row }, current)
			count += if shown then 0 else 1
		end
		return count
	end)

	local talkSaid = scope:Computed(function(use): boolean
		local step = use(talkStep)
		local reply = use(talkReply)
		return step ~= nil and reply ~= nil and reply.quest == step.quest
	end)

	-- The footer: the home's services, or [Nie teraz / Wróć] [Przyjmij | Oddaj | Dalej]; a phone, which has no side
	-- column, says on the left button how many other matters and services this NPC has. Owner 2026-12-27 ("the buttons don't match, the
	-- left one has no frame until hovered"): one pair of the same Button, size and rim: stone beside amber.
	local primaryText = scope:Computed(function(use): string?
		local m = use(matter)
		if m == nil then
			return nil
		elseif m.kind == "reward" then
			return Text.get(use, if use(afterReward) or use(settling) then "quest.next" else "quest.dialog.close")
		elseif m.kind == "talk" then
			return if use(talkSaid) then Text.get(use, "quest.next") else nil
		end
		return use(questPane.PrimaryText)
	end)
	local footer = scope:New("Frame")({
		Name = "Actions",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Medium),
			}),
			Button(scope, {
				Name = "Back",
				LayoutOrder = 1,
				Size = FOOTER_BUTTON,
				Variant = "secondary",
				Visible = scope:Computed(function(use): boolean
					local m = use(matter)
					if m and m.kind == "reward" then
						return false -- one button goes on; the other matters are the next one, or in the list
					end
					return m ~= nil or not use(footerServices)
				end),
				Text = scope:Computed(function(use): string
					local m = use(matter)
					if m == nil then
						return Text.get(use, "quest.dialog.close")
					elseif use(phone) and use(othersLeft) > 0 then
						-- one matter by its name, more of them as a count ("Ulepszanie +1" read as an upgrade)
						local main = use(services)[1]
						local n = use(othersLeft)
						if n == 1 and main and not main.soon then
							local name = string.gsub(Text.get(use, main.key, main.args), " ›$", "")
							return name
						end
						return Text.get(use, "quest.dialog.othersCount", { n = n })
					end
					return Text.get(
						use,
						if m.kind == "quest" and use(questPane.Offer) then "quest.notNow" else "quest.back"
					)
				end),
				OnClick = function()
					if Fusion.peek(matter) == nil or Fusion.peek(othersLeft) == 0 then
						close()
					else
						show(nil)
					end
				end,
			}),
			Button(scope, {
				Name = "Primary",
				LayoutOrder = 2,
				Size = FOOTER_BUTTON,
				Variant = "primary",
				Visible = scope:Computed(function(use): boolean
					return use(primaryText) ~= nil
				end),
				Text = scope:Computed(function(use): string
					return use(primaryText) or ""
				end),
				Disabled = scope:Computed(function(use): boolean
					local m = use(matter)
					return m ~= nil and m.kind == "quest" and (use(questPane.PrimaryDisabled) or use(settling))
				end),
				OnClick = function()
					local m = Fusion.peek(matter)
					if m and m.kind == "reward" then
						leaveReward()
					elseif m and m.kind == "talk" then
						show(pickMatter(false))
					elseif m then
						questPane.Primary()
					end
				end,
			}),
			scope:Computed(function(use, s: Scope): { Instance }
				local list: { Instance } = {}
				if use(matter) == nil and use(footerServices) then
					local _, ready = matterRows(use, s, 0)
					for i, service in use(services) do
						table.insert(list, serviceButton(s, service, 2 + i, FOOTER_BUTTON, i == 1 and not ready))
					end
				end
				return list
			end) :: any,
		},
	})
	return { Content = content, Footer = footer }
end

return NpcDialog
