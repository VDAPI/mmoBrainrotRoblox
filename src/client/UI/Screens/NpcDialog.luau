--!strict
-- NPC conversation window: 3D portrait (S27, the world map's preview in portrait mode), name and role, a line
-- (the greeting or one of the NPC's lines; the innkeeper also passes on who has work for you), then the quests
-- this NPC has for you (UI/NpcQuests: ? to hand in, ! new, … in progress, later ones greyed) and the service
-- buttons. A quest opens the quest conversation (QuestController). S99: the hunting contract (at the board it opens
-- the board window instead, NpcController).
-- S102: an NPC of an active quest's `talk` / `deliver` objective with a `line` says that line (the story first).
-- Owner 2026-12-09 ("powinienem klikać konkretne opcje dialogowe"): an open talk / deliver step at this NPC is a row
-- ("»"); it opens a short exchange in this window (Logic/QuestTalk: 3 answers, one right). Only the right one counts
-- the step (remote QuestTalk), and the NPC then says the objective's line; the line stays once the step is done.
-- Owner 2026-11-10 ("niektóre rzeczy zasłaniają inne"; UI plan E): the portrait, the line's box and where the choices
-- start come from Logic/WorldLayout.npcDialog over the measured content, so the longest line (TextCaps dialogPage)
-- never runs into the choices; a phone's portrait is smaller.
-- HUD R02 modal (P1, owner 2026-12-15: "rozmowa w dolnym pasie", art/zespol/hud/modal): the conversation is a band at
-- the bottom of the screen (UI/NpcWindow.frame, Logic/WorldLayout.npcBand / npcDialog), not the 1080 x 700 window: the
-- NPC's portrait in a brass medallion standing out of the band's top-left corner, the name on the plaque of the top edge
-- and the role in capitals beside it; the line in the display serif right of the medallion; under it the answers with
-- their keys 1-4 (one column on PC, 2 x 2 on touch; an answer already given fades), the open talk steps ("»") until one
-- is opened; on the right the "Sprawy" column: the quests (! new, ? to hand in with "Gotowe", … in progress, · later)
-- and the services (the first one amber when nothing else waits). With no answers, keys 1-4 take the matters. The keys
-- hold the number keys while the band shows (ContextActionService, so the action bar does not cast). Logic/QuestTalk
-- is unchanged: only the right answer counts the step.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local ExpFreeze = require(ReplicatedStorage.Shared.Logic.ExpFreeze)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local CitySeasonState = require(script.Parent.Parent.CitySeasonState)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcQuests = require(script.Parent.Parent.NpcQuests)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Preview = require(script.Parent.WorldMap.Preview)
local QuestLogic = require(ReplicatedStorage.Shared.Logic.QuestLogic)
local QuestTalk = require(ReplicatedStorage.Shared.Logic.QuestTalk)
local QuestText = require(script.Parent.Parent.QuestText)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)
local NpcWindow = require(script.Parent.Parent.NpcWindow)
local Wood = require(script.Parent.Parent.Wood)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local ContextActionService = game:GetService("ContextActionService")

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	NpcId: Fusion.UsedAs<string?>,
	OnService: (service: string) -> (),
	OnQuest: (row: NpcQuests.Row) -> (),
}

local GOSSIP_LINES = 3
local HIDDEN_SERVICES: { [string]: boolean } = { story = true, talk = true }

local MARK: { [string]: { glyph: string, color: Color3, disc: boolean } } = {
	turnIn = { glyph = "?", color = Theme.Accent.Top, disc = true },
	offer = { glyph = "!", color = Theme.Accent.Top, disc = true },
	active = { glyph = "…", color = Theme.Paper.TextMuted, disc = false },
	later = { glyph = "·", color = Theme.Paper.TextMuted, disc = false },
}

-- The number keys of the answers (and, with no answers, of the matters).
local KEYS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.One] = 1,
	[Enum.KeyCode.Two] = 2,
	[Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.Four] = 4,
	[Enum.KeyCode.KeypadOne] = 1,
	[Enum.KeyCode.KeypadTwo] = 2,
	[Enum.KeyCode.KeypadThree] = 3,
	[Enum.KeyCode.KeypadFour] = 4,
}
local KEY_CODES: { Enum.KeyCode } = {}
for code in KEYS do
	table.insert(KEY_CODES, code)
end
local KEY_ACTION = "NpcTalkKeys"
-- over the action bar's bindings (ContextActionService priorities start at Enum.ContextActionPriority.Default 2000)
local KEY_PRIORITY = Enum.ContextActionPriority.High.Value + 10
local PLAQUE_PAD = 30 -- UI/Wood.plaque's room beside its title
local PLAQUE_MIN = 140
local ROLE_PAD = 10

-- S102: the `line` of a talk / deliver objective of an active quest that points at this NPC (story first, then side
-- quests), or nil. Owner 2026-12-09: only once that step is done (before it, the talk step's row asks for it).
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

local function NpcDialog(scope: Scope, props: Props): Fusion.Child
	local quests = State.Value({ "character", "quests" })
	local level = State.Value({ "character", "level" })
	local frozenOld = State.Value({ "character", "expFrozen" })
	local frozenUntil = State.Value({ "character", "expFrozenUntil" })
	local def = scope:Computed(function(use): Npcs.NpcDef?
		local id = use(props.NpcId)
		return if id then Npcs.get(id) else nil
	end)
	local class = State.Value({ "character", "class" })
	-- Owner 2026-12-09: the open talk step (Logic/QuestTalk) with the wrong answers already given and the NPC's reply,
	-- and the line the NPC says after the right answer; both end with the visit.
	type TalkView = {
		step: QuestTalk.Step,
		options: { QuestTalk.Option },
		said: { [string]: boolean },
		reply: string?,
		busy: boolean?,
	}
	local talk = scope:Value(nil :: TalkView?)
	local saidLine = scope:Value(nil :: string?)
	scope:Observer(def):onChange(function()
		talk:set(nil)
		saidLine:set(nil)
	end)
	-- The line is picked once per NPC visit (not on every quest state change).
	local visitLine = scope:Computed(function(use): { key: string, args: { [string]: any }? }?
		local d = use(def)
		if not d then
			return nil
		end
		local key, args = pickLine(d)
		return { key = key, args = args }
	end)
	local line = scope:Computed(function(use): { key: string, args: { [string]: any }? }?
		local view = use(talk)
		if view then
			return { key = view.reply or QuestTalk.openOf(view.step), args = nil }
		end
		local said = use(saidLine)
		if said then
			return { key = said, args = nil }
		end
		return use(visitLine)
	end)

	local function answer(npcId: string, option: QuestTalk.Option)
		local view = Fusion.peek(talk)
		if not view or view.busy then
			return
		end
		Sounds.play("click")
		if not option.right then
			local said = table.clone(view.said)
			said[option.id] = true
			talk:set({ step = view.step, options = view.options, said = said, reply = option.reply })
			return
		end
		talk:set({ step = view.step, options = view.options, said = view.said, reply = view.reply, busy = true })
		task.spawn(function()
			local ok, err = Net.Invoke("QuestTalk", npcId, view.step.quest)
			if Fusion.peek(talk) == nil then
				return -- the band moved on meanwhile
			end
			if ok then
				talk:set(nil)
				saidLine:set(QuestTalk.doneOf(view.step))
			else
				talk:set({ step = view.step, options = view.options, said = view.said, reply = view.reply })
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- The band and the board's layout on this screen (UI/NpcWindow reads the same band).
	local band = NpcWindow.band(scope)
	local device = scope:Computed(function(use): WorldLayout.Device
		local found: WorldLayout.Device =
			WorldLayout.device(use(Device.Touch) == true, use(PhoneLayout.Compact) == true)
		return found
	end)
	local layout = scope:Computed(function(use): WorldLayout.NpcDialog
		return WorldLayout.npcDialog(use(band).content, use(device) :: any)
	end)

	-- What the number keys run now: the answers, else the matters (filled by the rows below).
	local keyedAnswers: { [number]: () -> () } = {}
	local keyedMatters: { [number]: () -> () } = {}

	-- The key badge of a row (a dark plate with the number), nil past 4 or on touch.
	local function keyBadge(s: Scope, key: number?): Instance?
		if not key or key > 4 or Fusion.peek(Device.Touch) then
			return nil
		end
		local side = WorldLayout.NPC_KEY
		return s:New("TextLabel")({
			Name = "Key",
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.new(0, 8, 0.5, 0),
			Size = UDim2.fromOffset(side, side),
			BackgroundColor3 = Theme.Paper.Sunken,
			Text = tostring(key),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Paper.Heading,
			[Children] = {
				s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Wood.Tokens.BrassMid,
					Thickness = 1,
					Transparency = 0.3,
				}),
			},
		})
	end

	-- One answer row: the key, an amber "›" and the text (wrapped to 2 lines in a touch cell); muted once said.
	local function answerRow(
		s: Scope,
		order: number,
		key: number?,
		text: string,
		muted: boolean,
		onClick: () -> (),
		mark: string?
	): Instance
		local d = Fusion.peek(layout)
		local touch = Fusion.peek(Device.Touch) == true
		local textLeft = if touch then 12 else 8 + WorldLayout.NPC_KEY + 8
		local run = function()
			if not muted then
				onClick()
			end
		end
		if key and not muted then
			keyedAnswers[key] = run
		end
		return s:New("TextButton")({
			Name = `Answer{order}`,
			LayoutOrder = order,
			BackgroundColor3 = Theme.Paper.Raised,
			BackgroundTransparency = if muted then 0.55 else 0.1,
			AutoButtonColor = not muted,
			Text = "",
			[OnEvent("Activated")] = run,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Wood.Tokens.BrassMid,
					Thickness = 1,
					Transparency = if muted then 0.75 else 0.35,
				}),
				keyBadge(s, key) :: any,
				s:New("TextLabel")({
					Name = "Mark",
					Position = UDim2.fromOffset(textLeft, 0),
					Size = UDim2.new(0, 16, 1, 0),
					BackgroundTransparency = 1,
					Text = mark or "›",
					FontFace = Theme.Fonts.BodyBold,
					TextSize = d.answerText,
					TextColor3 = if muted then Theme.Paper.TextMuted else Theme.Accent.Top,
				}),
				s:New("TextLabel")({
					Name = "Text",
					Position = UDim2.fromOffset(textLeft + 20, 0),
					Size = UDim2.new(1, -(textLeft + 26), 1, 0),
					BackgroundTransparency = 1,
					RichText = true,
					TextWrapped = true,
					Text = text,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = d.answerText,
					TextColor3 = if muted then Theme.Paper.TextMuted else Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
			},
		})
	end

	-- The answers: the open exchange's options and "back", else the open talk steps.
	local answers = scope:Computed(function(use, s: Scope): { Instance }
		use(layout)
		use(Device.Touch)
		table.clear(keyedAnswers)
		local d = use(def)
		local list: { Instance } = {}
		if not d then
			return list
		end
		local view = use(talk)
		if view then
			for i, option in view.options do
				local muted = view.said[option.id] == true or view.busy == true
				table.insert(
					list,
					answerRow(s, i, i, `“{lineText(use, option.key, option.args)}”`, muted, function()
						answer(d.id, option)
					end)
				)
			end
			local back = #view.options + 1
			table.insert(
				list,
				answerRow(s, back, back, Text.get(use, "quest.back"), false, function()
					Sounds.play("click")
					talk:set(nil)
				end, "‹")
			)
			return list
		end
		for i, step in QuestTalk.pending(use(quests), use(class), d.id) do
			local tag = TextCase.upper(Text.get(use, `quest.tab.{Quests.categoryOf(step.quest) or step.kind}`))
			local label = Text.get(
				use,
				if step.objective.type == "deliver" then "quest.talk.rowDeliver" else "quest.talk.row",
				{ quest = Text.get(use, `quest.{step.quest}.title`) }
			)
			table.insert(
				list,
				answerRow(
					s,
					i,
					i,
					`<font color="{Theme.hex(Theme.Paper.TextMuted)}">{tag}</font>  {label}`,
					false,
					function()
						Sounds.play("click")
						saidLine:set(nil)
						talk:set({ step = step, options = QuestTalk.options(step), said = {} })
					end,
					"»"
				)
			)
		end
		return list
	end)
	local hasAnswers = scope:Computed(function(use): boolean
		return #use(answers) > 0
	end)

	-- One matter row: a quest (its mark in an amber disc, the title, "Gotowe" at the right) or a service.
	local function matterRow(
		s: Scope,
		order: number,
		key: number?,
		glyph: string,
		glyphColor: Color3,
		disc: boolean,
		title: string,
		suffix: string?,
		muted: boolean,
		primary: boolean,
		onClick: () -> ()
	): Instance
		local d = Fusion.peek(layout)
		local touch = Fusion.peek(Device.Touch) == true
		if key then
			keyedMatters[key] = onClick
		end
		local glyphLeft = if touch or not key or key > 4 then 6 else 8 + WorldLayout.NPC_KEY + 4
		local glyphSide = d.sideList.row - 12
		local suffixWidth = if suffix then 84 else 0
		local face = if primary then Theme.Accent.Base else Theme.Paper.Raised
		local ink = if primary then Theme.Accent.Text elseif muted then Theme.Paper.TextMuted else Theme.Paper.Text
		return s:New("TextButton")({
			Name = `Matter{order}`,
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, d.sideList.row),
			BackgroundColor3 = face,
			BackgroundTransparency = if muted then 0.55 else 0.1,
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
					Color = if primary then Theme.Accent.EdgeLight else Wood.Tokens.BrassMid,
					Thickness = 1,
					Transparency = if muted then 0.75 elseif primary then 0.2 else 0.35,
				}),
				keyBadge(s, key) :: any,
				s:New("TextLabel")({
					Name = "Glyph",
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.new(0, glyphLeft, 0.5, 0),
					Size = UDim2.fromOffset(glyphSide, glyphSide),
					BackgroundColor3 = glyphColor,
					BackgroundTransparency = if disc then 0 else 1,
					Text = glyph,
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Body,
					TextColor3 = if disc then Theme.Accent.Text elseif primary then Theme.Accent.Text else glyphColor,
					[Children] = s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				}),
				s:New("TextLabel")({
					Name = "Title",
					Position = UDim2.fromOffset(glyphLeft + glyphSide + 8, 0),
					Size = UDim2.new(1, -(glyphLeft + glyphSide + 14 + suffixWidth), 1, 0),
					BackgroundTransparency = 1,
					RichText = true,
					TextWrapped = true,
					Text = title,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = ink,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				(if suffix
					then s:New("TextLabel")({
						Name = "Suffix",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -8, 0, 0),
						Size = UDim2.new(0, suffixWidth, 1, 0),
						BackgroundTransparency = 1,
						Text = suffix,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Paper.Success,
						TextXAlignment = Enum.TextXAlignment.Right,
					})
					else nil) :: any,
			},
		})
	end

	-- The matters: the quests of this NPC (UI/NpcQuests), then its services.
	local matters = scope:Computed(function(use, s: Scope): { Instance }
		use(layout)
		use(Device.Touch)
		table.clear(keyedMatters)
		local d = use(def)
		local list: { Instance } = {}
		if not d then
			return list
		end
		-- the keys go to the matters only while there are no answers
		local numbered = not use(hasAnswers)
		local order = 0
		local function nextKey(): number?
			return if numbered and order <= 4 then order else nil
		end
		local questRows = NpcQuests.rows(use(quests), use(level) or 1, d.id)
		for _, row in questRows do
			order += 1
			local style = MARK[row.mode]
			local contract = if row.kind == "contract" then Quests.Contracts.get(row.id) else nil
			-- S134k: several hunting contracts in one row ("Hunting contracts: 4")
			local title = if contract and (row.count or 1) > 1
				then Text.get(use, "contract.titleMany", { n = row.count })
				elseif contract then QuestText.contractTitle(
					function(key: string, args: { [string]: any }?): string
						return Text.get(use, key, args)
					end,
					contract
				)
				else Text.get(use, `quest.{row.id}.title`)
			-- final UI review 2026-11-11: the quest's category, the word its window, the map's card and the journal's tab
			-- use ("GŁÓWNE", never "FABUŁA" here and "GŁÓWNE" one tap later), small and muted before the title
			local tag = TextCase.upper(Text.get(use, `quest.tab.{row.category}`))
			local later = if row.mode == "later"
				then `  <font color="{Theme.hex(Theme.Paper.TextMuted)}">{Text.get(
					use,
					"quest.fromLevel",
					{ level = NpcQuests.minLevel(row) }
				)}</font>`
				else ""
			table.insert(
				list,
				matterRow(
					s,
					order,
					nextKey(),
					style.glyph,
					style.color,
					style.disc,
					`<font color="{Theme.hex(Theme.Paper.TextMuted)}" size="{Theme.TextSize.Tiny}">{tag}</font>  {title}{later}`,
					if row.mode == "turnIn" then TextCase.upper(Text.get(use, "hud.modal.npc.ready")) else nil,
					row.mode == "later",
					false,
					function()
						props.OnQuest(row)
					end
				)
			)
		end
		-- Owner 2026-12-11: the monk's EXP freeze is one button per time bought (with its price) and, while frozen, one to
		-- unfreeze early ("expfreeze:<option id>" / "expfreeze:off", NpcController.OpenService)
		local services: { { id: string, key: string, args: { [string]: any }? } } = {}
		for _, service in d.services do
			if HIDDEN_SERVICES[service] then
				continue
			end
			if service == "expfreeze" then
				if ExpFreeze.isFrozen(use(frozenOld), use(frozenUntil), Clock.now()) then
					table.insert(services, { id = "expfreeze:off", key = "npc.service.expfreeze.off" })
				end
				for _, option in Config.ExpFreeze.options do
					table.insert(services, {
						id = `expfreeze:{option.id}`,
						key = `npc.service.expfreeze.{option.id}`,
						args = { gold = Format.short(ExpFreeze.freezeCost(use(level) or 1, option.id)) },
					})
				end
				continue
			end
			table.insert(services, { id = service, key = `npc.service.{service}` })
		end
		local alone = #questRows == 0 and not use(hasAnswers)
		for i, service in services do
			order += 1
			table.insert(
				list,
				matterRow(
					s,
					order,
					nextKey(),
					"◆",
					Theme.Paper.Heading,
					false,
					Text.get(use, service.key, service.args),
					nil,
					false,
					i == 1 and alone,
					function()
						props.OnService(service.id)
					end
				)
			)
		end
		if #list == 0 then
			table.insert(
				list,
				s:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 30),
					BackgroundTransparency = 1,
					Text = Text.get(use, "quest.nothing"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextWrapped = true,
				})
			)
		end
		return list
	end)

	-- The number keys 1-4 while the band shows: sunk, so the action bar does not cast under the conversation.
	ContextActionService:BindActionAtPriority(
		KEY_ACTION,
		function(_, inputState: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
			if inputState == Enum.UserInputState.Begin then
				local n = KEYS[input.KeyCode]
				local keyed = if Fusion.peek(hasAnswers) then keyedAnswers else keyedMatters
				local run: (() -> ())? = if n then keyed[n] else nil
				if run then
					run()
				end
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		KEY_PRIORITY,
		table.unpack(KEY_CODES)
	)
	table.insert(scope, function()
		ContextActionService:UnbindAction(KEY_ACTION)
	end)

	-- The portrait: the NPC's 3D head and shoulders (S27) in a brass medallion over the band's corner.
	local preview = Preview.new(scope, nil, { portrait = true })
	local function showPortrait()
		local d = Fusion.peek(def)
		preview.show(
			if d and d.body ~= "board"
				then { kind = "npc", id = d.id, glyph = d.icon }
				else { kind = "glyph", id = "", glyph = if d then d.icon else "?", color = Theme.Paper.Text }
		)
	end
	scope:Observer(def):onChange(showPortrait)
	task.defer(showPortrait)
	preview.frame.Size = UDim2.new(1, -8, 1, -8)
	preview.frame.AnchorPoint = Vector2.new(0.5, 0.5)
	preview.frame.Position = UDim2.fromScale(0.5, 0.5)
	local corner = Instance.new("UICorner")
	corner.CornerRadius = Theme.Corner.Round
	corner.Parent = preview.frame

	local name = scope:Computed(function(use): string
		local d = use(def)
		return if d then Text.get(use, d.nameKey) else ""
	end)
	local role = scope:Computed(function(use): string
		local d = use(def)
		return if d then TextCase.upper(Text.get(use, `npc.{d.id}.role`)) else ""
	end)
	local plaqueText = scope:Computed(function(use): number
		local d: string = use(device)
		return if d == "phone" then Theme.TextSize.Body else Theme.TextSize.Large
	end)
	-- the plaque as wide as its name (UI/Wood.plaque's own rule), so the role can stand right of it
	local plaqueMax = scope:Computed(function(use): number
		local b = use(band)
		return math.max(PLAQUE_MIN, (b.rect.right - b.rect.left) * 0.45)
	end)
	local plaqueWidth = scope:Computed(function(use): number
		local width = TextMeasure.width(use, use(name), Theme.Fonts.Display, use(plaqueText))
		return math.clamp(width + 2 * PLAQUE_PAD, PLAQUE_MIN, use(plaqueMax))
	end)
	local roleWidth = scope:Computed(function(use): number
		return TextMeasure.width(use, use(role), Theme.Fonts.BodyBold, Theme.TextSize.Caption) + 2 * ROLE_PAD
	end)
	-- positions of the parts over the edge, from the content's corner (the band's corner plus the wood)
	local function fromBand(x: number, y: number, b: WorldLayout.NpcBand): UDim2
		return UDim2.fromOffset(x - b.inset, y - b.inset)
	end

	return {
		scope:New("Frame")({
			Name = "Medal",
			Position = scope:Computed(function(use): UDim2
				local b = use(band)
				return fromBand(b.medalAt.x, b.medalAt.y, b)
			end),
			Size = scope:Computed(function(use): UDim2
				local m = use(band).medal
				return UDim2.fromOffset(m, m)
			end),
			BackgroundColor3 = Wood.Tokens.BrassLo,
			ZIndex = 6,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Wood.Tokens.BrassEdge,
					Thickness = 2,
				}),
				scope:New("UIGradient")({
					Rotation = 90,
					Color = ColorSequence.new(Wood.Tokens.BrassHi, Wood.Tokens.BrassLo),
				}),
				preview.frame,
			} :: any,
		}),
		scope:New("Frame")({
			Name = "Plaque",
			Position = scope:Computed(function(use): UDim2
				local b = use(band)
				return fromBand(b.plaqueAt.x, b.plaqueAt.y - WorldLayout.NPC_PLAQUE / 2 - 2, b)
			end),
			Size = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(use(plaqueWidth), WorldLayout.NPC_PLAQUE)
			end),
			BackgroundTransparency = 1,
			ZIndex = 6,
			[Children] = Wood.plaque(scope, {
				Text = name,
				TextSize = plaqueText,
				Height = WorldLayout.NPC_PLAQUE,
				MaxWidth = plaqueMax,
				ZIndex = 6,
			}),
		}),
		-- the role in capitals on a dark plate right of the plaque (13 px+ at 1080p: Caption 15)
		scope:New("TextLabel")({
			Name = "Role",
			Position = scope:Computed(function(use): UDim2
				local b = use(band)
				return fromBand(b.plaqueAt.x + use(plaqueWidth) + 8, b.plaqueAt.y - 13, b)
			end),
			Size = scope:Computed(function(use): UDim2
				local b = use(band)
				local room = b.rect.right - b.rect.left - (b.plaqueAt.x + use(plaqueWidth) + 8) - 60
				return UDim2.fromOffset(math.clamp(use(roleWidth), 0, math.max(0, room)), 26)
			end),
			Visible = scope:Computed(function(use): boolean
				return use(role) ~= ""
			end),
			BackgroundColor3 = Wood.Tokens.Plaque,
			BackgroundTransparency = 0.05,
			Text = role,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Wood.Tokens.Label,
			TextTruncate = Enum.TextTruncate.AtEnd,
			ZIndex = 6,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = Wood.Tokens.BrassMid,
					Thickness = 1,
				}),
				scope:New("UIPadding")({
					PaddingLeft = UDim.new(0, ROLE_PAD),
					PaddingRight = UDim.new(0, ROLE_PAD),
				}),
			},
		}),
		-- owner 2026-10-21: a greeting shortened to its first sentence keeps the rest behind an "i" (`<key>.info`)
		InfoTip.new(scope, {
			Name = "LineInfo",
			Text = scope:Computed(function(use): string
				local l = use(line)
				return if l then Text.get(use, `{l.key}.info`) else ""
			end),
			Visible = scope:Computed(function(use): boolean
				local l = use(line)
				return l ~= nil and Locale.has(`{l.key}.info`, use(Text.Lang))
			end),
			AnchorPoint = Vector2.new(1, 0),
			Position = scope:Computed(function(use): UDim2
				local d = use(layout)
				return UDim2.fromOffset(WorldLayout.npcMain(d), d.line.top)
			end),
		}),
		scope:New("TextLabel")({
			Name = "Line",
			Position = scope:Computed(function(use): UDim2
				local box = use(layout).line
				return UDim2.fromOffset(box.left, box.top)
			end),
			Size = scope:Computed(function(use): UDim2
				local box = use(layout).line
				return UDim2.fromOffset(box.right - box.left - 28, box.bottom - box.top)
			end),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local l = use(line)
				return if l then `“{lineText(use, l.key, l.args)}”` else ""
			end),
			TextWrapped = true,
			FontFace = Theme.Fonts.Display,
			TextSize = scope:Computed(function(use): number
				return use(layout).lineText
			end),
			TextColor3 = Theme.Paper.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Top,
		}),
		scope:New("ScrollingFrame")({
			Name = "Answers",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(layout).choicesTop)
			end),
			Size = scope:Computed(function(use): UDim2
				local d = use(layout)
				return UDim2.fromOffset(WorldLayout.npcMain(d), d.choices.height)
			end),
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollBarThickness = 4,
			ScrollBarImageColor3 = Wood.Tokens.BrassMid,
			VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar,
			[Children] = {
				scope:New("UIGridLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					CellPadding = UDim2.fromOffset(WorldLayout.NPC_GAP, WorldLayout.NPC_GAP),
					CellSize = scope:Computed(function(use): UDim2
						local d = use(layout)
						local cols = d.columns
						return UDim2.new(1 / cols, -(cols - 1) * d.choices.gap / cols, 0, d.choices.row)
					end),
				}),
				answers :: any,
			},
		}),
		scope:New("Frame")({
			Name = "Matters",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(use(layout).side.left, 0)
			end),
			Size = scope:Computed(function(use): UDim2
				local side = use(layout).side
				return UDim2.fromOffset(side.right - side.left, side.bottom - side.top)
			end),
			BackgroundTransparency = 1,
			[Children] = {
				-- the column's engraved caption
				scope:New("TextLabel")({
					Name = "Caption",
					Size = UDim2.new(1, 0, 0, WorldLayout.NPC_SIDE_CAPTION),
					BackgroundTransparency = 1,
					Text = scope:Computed(function(use): string
						return TextCase.upper(Text.get(use, "hud.modal.npc.matters"))
					end),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Wood.Tokens.Label,
					TextXAlignment = Enum.TextXAlignment.Left,
				}),
				scope:New("ScrollingFrame")({
					Name = "List",
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(0, use(layout).sideList.top)
					end),
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(1, 0, 0, use(layout).sideList.height)
					end),
					BackgroundTransparency = 1,
					BorderSizePixel = 0,
					CanvasSize = UDim2.new(),
					AutomaticCanvasSize = Enum.AutomaticSize.Y,
					ScrollBarThickness = 4,
					ScrollBarImageColor3 = Wood.Tokens.BrassMid,
					VerticalScrollBarInset = Enum.ScrollBarInset.ScrollBar,
					[Children] = {
						scope:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, WorldLayout.NPC_GAP),
						}),
						matters :: any,
					},
				}),
			},
		}),
	}
end

return NpcDialog
