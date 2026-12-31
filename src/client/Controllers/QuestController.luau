--!strict
-- Quests on the client (DESIGN §20): the journal (L), the quest conversation with NPCs (story and, S27, side
-- quests; Q-dialogi: the quest pane of the NPC's one "Rozmowa" window, UI/Screens/NpcDialog), the contract board, markers
-- above NPCs (gold "!" quest available, S98: grey "!" an offer far below the level, gold "?" ready to hand in, grey "?"
-- in progress; Logic/NpcMarks, style in UI/NpcMarkState; R01 znaczniki: one symbol per NPC, shape by kind,
-- UI/QuestMarkIcon), the HUD tracker with the direction arrow and the target on the minimap for the one
-- tracked quest (the story or a side quest, QuestTrack.Focus), and the completion message. S101b: the saved answers
-- lead the target (QuestText `quests` argument) and a quest companion moves it (refreshed every second meanwhile).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Contracts = require(ReplicatedStorage.Shared.Logic.Contracts)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcWindow = require(script.Parent.Parent.UI.NpcWindow)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local QuestBoard = require(script.Parent.Parent.UI.Screens.QuestBoard)
local QuestJournal = require(script.Parent.Parent.UI.Screens.QuestJournal)
local QuestRewardBanner = require(script.Parent.Parent.UI.QuestRewardBanner)
local QuestAim = require(script.Parent.Parent.UI.QuestAim)
local QuestText = require(script.Parent.Parent.UI.QuestText)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local QuestFocus = require(ReplicatedStorage.Shared.Logic.QuestFocus)
local QuestTrack = require(script.Parent.Parent.UI.QuestTrack)
local HudGate = require(script.Parent.Parent.UI.HudGate)
local NpcPresence = require(script.Parent.Parent.UI.NpcPresence)
local NpcQuests = require(script.Parent.Parent.UI.NpcQuests)
local QuestTalk = require(ReplicatedStorage.Shared.Logic.QuestTalk)
local NpcMarkState = require(script.Parent.Parent.UI.NpcMarkState)
local QuestMarkIcon = require(script.Parent.Parent.UI.QuestMarkIcon)
local BloodMoonPanel = require(script.Parent.Parent.UI.Screens.Hud.BloodMoonPanel)
local TourneyPanel = require(script.Parent.Parent.UI.Screens.Hud.TourneyPanel)
local QuestTracker = require(script.Parent.Parent.UI.Screens.Hud.QuestTracker)
local TimerPanel = require(script.Parent.Parent.UI.Screens.Hud.TimerPanel)
local WorldBossPanel = require(script.Parent.Parent.UI.Screens.Hud.WorldBossPanel)
local WorldEventPanel = require(script.Parent.Parent.UI.Screens.Hud.WorldEventPanel)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)

local QuestController = {
	Name = "QuestController",
	-- S130: ArenaController for the tournament panel (it depends on no quest code)
	Deps = {
		"WindowManager",
		"UIController",
		"NavController",
		"NotificationController",
		"SfxController",
		"ArenaController",
	},
}

local scope = Fusion.scoped(Fusion)
-- Audit R01 P2: "Idź do" to a quest target (set in Start, once NavController is known).
local walkToQuest: (target: QuestText.Target) -> () = function() end
local WindowManager: any
local NotificationController: any
local SfxController: any
local CONTINUE_WAIT = 1.5 -- seconds to wait for the state of an accept / hand-in before giving up on it
local continueAt: (registry: any, npcId: string, handedIn: boolean) -> ()
local Registry: any

-- Opens the conversation about one quest of an NPC (a row of UI/NpcQuests). Q-dialogi: the one "Rozmowa" window
-- (UI/Screens/NpcDialog) shows it in its quest pane.
function QuestController.OpenQuest(npcId: string, row: NpcQuests.Row)
	NpcQuests.Request:set({ npc = npcId, row = row })
	local npcs = Registry and Registry.Get("NpcController")
	if npcs and not Fusion.peek(WindowManager.IsOpen("npc")) then
		npcs.Talk(npcId)
	end
end

-- Powroty merge 2026-12-15: the board window is the one place of the daily and weekly notices; the HUD line opens it
-- anywhere, the journal shows its Today / Week (the tab is shared between them).
local boardTab = scope:Value("daily")
function QuestController.OpenBoard()
	WindowManager.Open("questboard")
end

-- "◎": the world map on a quest's or contract's target (an NPC's card when it is one)
local function showOnMap(target: QuestText.Target)
	NavTarget.MapFocus:set({
		map = target.map,
		x = target.x,
		z = target.z,
		zoom = 3,
		card = if target.npc then { kind = "npc", id = target.npc } else nil,
	})
	WindowManager.Open("map")
end

-- S134k: the journal on the hunting contracts tab (the Huntmaster's and the scouts' contract rows). Q-dziennik: every
-- other opening starts on "Teraz" (`wantTab` is the one opening's tab).
local journalTab = scope:Value("now")
local wantTab: string? = nil
function QuestController.OpenContracts()
	wantTab = "contract"
	journalTab:set("contract")
	WindowManager.Close("npc")
	WindowManager.Open("quests") -- builds at once when closed; an open journal just switched its tab
	wantTab = nil
end

-- Q-fundament: the led quest sent to the server and not answered yet (the saved one is older meanwhile).
local pendingLead: string? = nil
local LEAD_ECHO_WAIT = 3 -- seconds a sent led quest waits for its saved state before the save wins again

-- Q-fundament: the saved led quest becomes the client's focus (on joining, and when the server changes it); the same
-- key is left alone, so a local Track is not undone by its own echo, nor by a save that predates it.
local function syncLead()
	local lead = QuestFocus.lead(Fusion.peek(QuestTrack.Saved), State.Get({ "character", "quests" }))
	if pendingLead ~= nil then
		if lead ~= pendingLead then
			return
		end
		pendingLead = nil
	end
	if QuestFocus.fromLegacy(Fusion.peek(QuestTrack.Focus)) ~= lead then
		QuestTrack.Focus:set(QuestFocus.toLegacy(lead))
	end
end

-- S27: track one quest (nil = the story) and show its arrow. Q-fundament (SPOJNE §4): this is "Prowadź", the one
-- led quest; it applies at once and is kept in character.quests.focus.lead (QuestLead), so it survives a rejoin.
-- `auto`: the game leads there by itself (a quest just taken, the next contract), not a click of the player.
local chosen: string? = nil -- owner 2026-12-29: the quest the player leads to by their own click, until it ends
function QuestController.Track(focus: QuestTrack.Focus, auto: boolean?)
	chosen = if auto then nil else QuestFocus.fromLegacy(focus)
	QuestTrack.Focus:set(focus)
	QuestTrack.Tracked:set(true)
	QuestTrack.Guiding:set(true)
	local key = QuestFocus.fromLegacy(focus)
	if QuestFocus.lead(Fusion.peek(QuestTrack.Saved), State.Get({ "character", "quests" })) ~= key then
		pendingLead = key
		task.spawn(function()
			local ok = Net.Invoke("QuestLead", key)
			if ok then
				task.wait(LEAD_ECHO_WAIT) -- the saved state normally arrives meanwhile (syncLead clears the wait)
			end
			if pendingLead == key then
				pendingLead = nil
				syncLead()
			end
		end)
	end
end

-- Owner 2026-12-29: the way to the led quest off (the second click on its icon in the tracker).
function QuestController.Unguide()
	QuestTrack.Guiding:set(false)
end

-- Owner 2026-12-27: takes a quest off the tracker (`hide`; it stays under way, in the journal) or puts it back.
function QuestController.Hide(focus: QuestTrack.Focus, hide: boolean)
	NetCall.invoke("QuestHide", QuestFocus.fromLegacy(focus), hide)
end

local function refreshMarkers()
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("Npcs")
	if not folder then
		return
	end
	-- Q-fundament: the marks of every NPC once per refresh, with the character's class (a "talk to your class's
	-- vendor" step marks that vendor here as on the maps; QuestText.marker per NPC left the class out)
	-- R01 znaczniki: one symbol per NPC in its own billboard, shape by kind (UI/QuestMarkIcon, UI/NpcMarkState.look)
	local kinds = Fusion.peek(NpcMarkState.Kinds)
	for _, model in folder:GetChildren() do
		local npcId = model:GetAttribute("NpcId")
		local head = model:FindFirstChild("Head")
		if type(npcId) == "string" and model:IsA("Model") and head and head:IsA("BasePart") then
			QuestMarkIcon.apply(model, head, model:FindFirstChild("VaelthornPlate"), kinds[npcId])
		end
	end
end

-- 2026-12-27: the walk / trail "Idź do" started to the led quest's target (the very table given to NavController): while
-- it is still the one going on, it follows the target when a goal is done.
local guided: NavTarget.Target? = nil
local SAME_DIST = 5 -- studs the target moves before the arrow and the maps follow
local REAIM_DIST = 40 -- studs the target moves before the trail is laid again (an escorted NPC moves all the time)
-- the led contract that was unfinished at the last look (its finish passes the lead on)
local openLead: string? = nil

-- The led quest's name (the walk's bar and "you are there" said just "Quests" for every place).
local function ledTitle(): string?
	local quests = State.Get({ "character", "quests" })
	local focus = Fusion.peek(QuestTrack.Focus)
	if focus and focus.kind == "contract" then
		local map = State.Get({ "character", "location", "map" })
		local led = QuestText.contractLed(Contracts.stateOf(quests), focus.id, map)
		return if led then QuestText.contractTitle(Text.now, led.contract) else nil
	end
	local main = if type(quests) == "table" then quests.main else nil
	local id = if focus then focus.id elseif type(main) == "table" then main.id else nil
	return if type(id) == "string" then Text.now(`quest.{id}.title`) else nil
end

local function navTargetOf(target: QuestText.Target): NavTarget.Target
	local npc = if target.npc then Npcs.get(target.npc) else nil
	return {
		map = target.map,
		x = target.x or 0,
		z = target.z or 0,
		npc = target.npc,
		via = target.via,
		kind = if npc then "npc" else nil,
		id = target.npc,
		label = if npc then nil else ledTitle(),
		labelKey = if npc then npc.nameKey else "quest.tracker",
	}
end

local function sameSpot(a: QuestText.Target, b: NavTarget.Target): boolean
	return a.map == b.map
		and a.via == b.via
		and a.npc == b.npc
		and math.abs((a.x or 0) - b.x) < REAIM_DIST
		and math.abs((a.z or 0) - b.z) < REAIM_DIST
end

-- Sets where the led quest points and moves a running "Idź do" of it along.
local function setTarget(to: QuestTrack.Target?)
	local target = if Fusion.peek(QuestTrack.Guiding) then to else nil
	local old = Fusion.peek(QuestTrack.Target)
	if
		old
		and target
		and old.map == target.map
		and old.npc == target.npc
		and old.place == target.place
		and old.via == target.via
		and old.x
		and old.z
		and target.x
		and target.z
		and math.abs(old.x - target.x) < SAME_DIST
		and math.abs(old.z - target.z) < SAME_DIST
	then
		return -- a pack leader or a companion taking a step: nothing to draw anew
	end
	QuestTrack.Target:set(target)
	local going = guided
	if not going then
		return
	end
	local Nav = Registry and Registry.Get("NavController")
	if not Nav or Fusion.peek(NavTarget.Target) ~= going then
		guided = nil -- reached, closed or replaced by the player
	elseif not target or not target.x then
		guided = nil
		Nav.Clear()
	elseif not sameSpot(target, going) then
		local walking = Fusion.peek(NavTarget.Walking)
		local to = navTargetOf(target)
		guided = to
		if walking then
			Nav.Walk(to)
		else
			Nav.Guide(to)
		end
	end
end

-- 2026-12-28: the led quest has a step whose place changes by itself (UI/QuestAim)
local aimMoves = false

local function refreshTarget()
	aimMoves = false
	local quests = State.Get({ "character", "quests" })
	local level = State.Get({ "character", "level" }) or 1
	-- S27: a tracked side quest that is no longer active (handed in, abandoned) gives the arrow back to the story.
	local focus = Fusion.peek(QuestTrack.Focus)
	if focus and focus.kind == "contract" then
		aimMoves = true
		-- S99: the active hunting contract; none active (handed in and waiting) gives the arrow back to the story.
		-- S134k: the tracked one (focus.id) while it is active, else the first the tracker shows
		local map = State.Get({ "character", "location", "map" })
		local state = Contracts.stateOf(quests)
		local first = QuestText.contractLed(state, focus.id, map)
		if first then
			-- the led contract was just finished and another one is not: the marker goes on to that one (a finished
			-- contract the player picks themselves still leads to its hand-in)
			local done = Contracts.isTakenComplete(first)
			local finished = done and openLead == first.contract.id
			openLead = if done then nil else first.contract.id
			local following = if finished then Contracts.firstOpen(QuestText.contractOrder(state, nil), map) else nil
			if following then
				openLead = following.contract.id
				setTarget(QuestText.contractTarget(following.contract, following.entry, level, map))
				QuestController.Track({ kind = "contract", id = following.contract.id }, true)
				return
			end
			setTarget(QuestText.contractTarget(first.contract, first.entry, level, map))
			return
		end
		QuestTrack.Focus:set(nil)
	elseif focus then
		local side = Quests.npcQuest(focus.id or "")
		local entry = SideQuests.activeOf(quests)[focus.id or ""]
		if side and type(entry) == "table" then
			aimMoves = QuestAim.moves(side.objectives)
			setTarget(QuestText.sideTarget(side, entry, level, quests))
			return
		end
		QuestTrack.Focus:set(nil)
	end
	local main = if type(quests) == "table" then quests.main else nil
	local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
	aimMoves = quest ~= nil and QuestAim.moves(quest.objectives)
	setTarget(if quest and main then QuestText.target(quest, main.progress or {}, level, quests, main.used) else nil)
end

-- Owner 2026-12-10 (the first hour): the story quests 1-10 follow each other at the same NPC (the captain, then
-- Mira). Q-dialogi: the conversation itself shows the next matter after an accept / hand-in (UI/Screens/NpcDialog);
-- this only reopens it when a scene queued by the accept (the arrival) closed every window meanwhile, once the scene
-- has played, when the NPC still has something for the player (a quest to take or hand in, a talk step) and the
-- player still stands by it (NpcPresence, cleared on walking away).
-- After an accept only the story, a hand-in or a talk step reopen it (an NPC's side offers would nag after every
-- accept); after a hand-in any offer does (the next quest of an arc).
local function hasMore(npcId: string, handedIn: boolean): boolean
	local quests = State.Get({ "character", "quests" })
	local level = tonumber(State.Get({ "character", "level" })) or 1
	for _, row in NpcQuests.rows(quests, level, npcId) do
		if row.mode == "turnIn" or (row.mode == "offer" and (handedIn or row.kind == "main")) then
			return true
		end
	end
	local class = State.Get({ "character", "class" })
	return #QuestTalk.pending(quests, if type(class) == "string" then class else nil, npcId) > 0
end

continueAt = function(registry: any, npcId: string, handedIn: boolean)
	local arrived = false
	local connection = State.Changed:Connect(function(diffs: { any }?)
		local list: { any } = diffs or {}
		for _, diff in list do
			local path = diff.path
			if type(path) == "table" and path[1] == "character" and (path[2] == "quests" or path[2] == nil) then
				arrived = true
			end
		end
	end)
	local deadline = os.clock() + CONTINUE_WAIT
	while not arrived and os.clock() < deadline do
		task.wait(0.05)
	end
	connection:Disconnect()
	task.wait(0.3) -- a scene queued by the accept starts meanwhile (the arrival)
	local cutscenes = registry.Get("CutsceneController")
	local waited = 0
	while cutscenes and cutscenes.IsPlaying() and waited < 120 do
		waited += task.wait(0.25)
	end
	local npcs = registry.Get("NpcController")
	if not npcs or Fusion.peek(NpcPresence.Current) ~= npcId or WindowManager.HasModal() then
		return
	end
	for _, id in { "npc", "questboard", "quests" } do
		if Fusion.peek(WindowManager.IsOpen(id)) then
			return -- the player opened something else meanwhile
		end
	end
	if hasMore(npcId, handedIn) then
		npcs.Talk(npcId)
	end
end

function QuestController.Init(registry)
	Registry = registry
	WindowManager = registry.Get("WindowManager")
	SfxController = registry.Get("SfxController")
	NotificationController = registry.Get("NotificationController")
	local UIController = registry.Get("UIController")
	WindowManager.Register({
		id = "quests",
		titleKey = "window.quests.title",
		size = WindowManager.Size("L"), -- HUD R02 (was M); Q-dziennik: three columns (QuestRows.LAYOUT, tests/worldlayout)
		hotkey = Enum.KeyCode.L,
		build = function(s)
			journalTab:set(wantTab or "now")
			wantTab = nil
			return QuestJournal(s, {
				Tracked = QuestTrack.Tracked,
				Focus = QuestTrack.Focus,
				Track = QuestController.Track,
				Hide = QuestController.Hide,
				ShowModal = WindowManager.ShowModal,
				Tab = journalTab, -- S134k
				OpenShop = function()
					WindowManager.Open("huntshop") -- S134k: registered by NpcController
				end,
				-- audit R01 P2 (2026-12-15): a quest card's "Idź do" walks there
				GoTo = function(target: QuestText.Target)
					walkToQuest(target)
					WindowManager.Close("quests")
				end,
				-- owner 2026-12-07: a quest card's "◎ Map" opens the world map on the quest's target (an NPC's card)
				ShowOnMap = showOnMap,
				-- powroty merge: the journal's daily tab is the board's Today / Week ("Show on map" of its route)
				OpenMap = function(focus)
					NavTarget.MapFocus:set(focus)
					WindowManager.Open("map")
				end,
				-- S102: watch a story cutscene again (CutsceneController from the registry: no Deps cycle)
				Replay = function(sceneId: string)
					local cutscenes = registry.Get("CutsceneController")
					if cutscenes then
						cutscenes.Play(sceneId)
					end
				end,
			})
		end,
	})
	-- Q-dialogi: what the conversation (UI/Screens/NpcDialog) asks of the quests after an accept / hand-in
	NpcQuests.Hooks.accepted = function(row: NpcQuests.Row)
		-- A freshly taken side quest gets the arrow (one led quest at a time), unless the player leads to one of
		-- their own choice that still goes on.
		if row.kind == "side" and (chosen == nil or chosen ~= Fusion.peek(QuestTrack.Lead)) then
			QuestController.Track({ kind = "side", id = row.id }, true)
		end
	end
	NpcQuests.Hooks.acted = function(npcId: string, handedIn: boolean)
		task.spawn(continueAt, registry, npcId, handedIn)
	end
	WindowManager.Register({
		id = "questboard",
		titleKey = "window.questboard.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return QuestBoard(s, {
				Tracked = QuestTrack.Tracked,
				Focus = QuestTrack.Focus,
				Track = QuestController.Track,
				Tab = boardTab,
				-- owner 2026-12-15: "Show on map" of the board's route
				OpenMap = function(focus)
					NavTarget.MapFocus:set(focus)
					WindowManager.Open("map")
				end,
			})
		end,
	})
	local Nav = registry.Get("NavController")
	-- Audit R01 P2 (2026-12-15): "Idź do" of the tracker and the journal (the walk along the whole route)
	walkToQuest = function(target: QuestText.Target)
		local to = navTargetOf(target)
		local led = Fusion.peek(QuestTrack.Target)
		Nav.Walk(to)
		-- the led quest's own target: the walk follows it (setTarget); another quest's stays where it was sent
		guided = if led and sameSpot(led, to) then to else nil
	end
	-- owner 2026-10-21: hidden under the loading / select screen (UI/HudGate)
	local hud = HudGate.Layer(UIController.GetLayer("Screens"))
	-- S101 / S129 / S130 / S149b: the world boss, world event, Blood Moon and tournament panels stand over the tracker;
	-- owner 2026-10-21: in one column with it and the Elite II timers, round whatever the player moved (UI/HudSlots)
	QuestTracker(scope, {
		-- S25 / audit R01 P2 (2026-12-15): the tracker's "Idź do" walks to the quest target like "Idź do" on the map.
		GoTo = walkToQuest,
		-- owner 2026-12-08 / Q-cele: a click on an entry's name leads to that quest
		Track = QuestController.Track,
		Unguide = QuestController.Unguide,
		OpenList = function()
			WindowManager.Open("quests")
		end,
		-- S151b: a tracked achievement opens the achievements window on it (from the registry: no Deps cycle)
		OpenAchievement = function(id: string)
			registry.Get("AchievementController").Open(id)
		end,
	}).Parent =
		hud
	-- owner 2026-12-10: the Elite II timers (and the feasts) in a panel of their own, apart from the quests
	-- 2026-12-15 turniej_wdr: the tournament's line opens its tab; audit R01 P1 (world events): a calendar line opens
	-- the map at its place, the Blood Moon its window, the tournament its tab
	TimerPanel(scope, {
		OpenTourney = function()
			registry.Get("ArenaController").OpenTourney()
		end,
		OpenEvent = function(target)
			if target.key == "bloodmoon" then
				WindowManager.Open("bloodmoon")
				return
			elseif target.key == "tourney" then
				registry.Get("ArenaController").OpenTourney()
				return
			end
			if target.map and target.x and target.z then
				NavTarget.MapFocus:set({ map = target.map, x = target.x, z = target.z, zoom = 3 })
			end
			WindowManager.Open("map")
		end,
	}).Parent =
		hud
	WorldBossPanel(scope, {
		Guide = function(target)
			Nav.Walk({ map = target.map, x = target.x, z = target.z, labelKey = target.labelKey })
		end,
		Sfx = function(key: string): boolean
			return SfxController.Ui(key)
		end,
		-- S149c: the compact line opens the world map at the barrow (its card)
		OpenMap = function()
			local spot = WorldBoss.spot()
			NavTarget.MapFocus:set({
				map = WorldBoss.Data.map,
				x = spot.x,
				z = spot.z,
				zoom = 3,
				card = { kind = "worldboss", id = spot.id },
			})
			WindowManager.Open("map")
		end,
	}).Parent =
		hud
	WorldEventPanel(scope, {
		Guide = function(target)
			Nav.Walk({ map = target.map, x = target.x, z = target.z, labelKey = target.labelKey })
		end,
	}).Parent =
		hud
	BloodMoonPanel(scope, {
		OpenResults = function()
			WindowManager.Open("bloodmoon")
		end,
	}).Parent = hud
	local Arena = registry.Get("ArenaController")
	TourneyPanel(scope, {
		OpenTab = Arena.OpenTourney,
		ShowInvite = function()
			Arena.InviteHidden:set(false)
		end,
		Leave = Arena.TourneyLeave,
		Camera = registry.Get("TourneyWatchController"), -- 2026-12-15 turniej_wdr: the field camera of a spectator
	}).Parent =
		hud
end

function QuestController.Start()
	scope:Observer(State.Value({ "character", "quests" })):onChange(function()
		refreshMarkers()
		refreshTarget()
	end)
	scope:Observer(State.Value({ "character", "level" })):onChange(function()
		refreshMarkers()
		refreshTarget()
	end)
	scope:Observer(QuestTrack.Focus):onChange(refreshTarget)
	scope:Observer(QuestTrack.Guiding):onChange(refreshTarget)
	scope:Observer(QuestTrack.Saved):onChange(syncLead)
	syncLead()
	-- S99: a done hunting contract points at its scout on the scout's map, else at the board
	scope:Observer(State.Value({ "character", "location", "map" })):onChange(refreshTarget)
	-- S101b: the companion's phase and figure move an escort target
	scope:Observer(State.Value({ "companion" })):onChange(refreshTarget)
	refreshTarget()
	task.spawn(function()
		while true do
			task.wait(1)
			if State.Get({ "companion" }) ~= nil or aimMoves then
				refreshTarget()
			end
		end
	end)
	-- NPC models stream in and out: refresh the markers regularly.
	task.spawn(function()
		while true do
			task.wait(1.5)
			refreshMarkers()
		end
	end)
	-- S99: (titleKey, args?) the hunting contract title has arguments ("@key" values resolved)
	-- Q-nagrody: (titleKey, args?, reward?) with the reward summary (Logic/StoryRewards.Summary)
	Net.On("QuestCompleted", function(titleKey: string, args: any, reward: any)
		-- S111: ui.quest, the old placeholder while it has no sound
		if not SfxController.Ui("ui.quest") then
			Sounds.play("success")
		end
		-- Q-dialogi: a hand-in in the conversation shows its reward there (one message in one place); Q-nagrody: a
		-- notice paid elsewhere while the window is open still shows its banner
		local inWindow = type(reward) ~= "table" or reward.window == true
		if inWindow and Fusion.peek(WindowManager.IsOpen("npc")) then
			return
		end
		local title = Text.now(titleKey, NotificationController.ResolveArgs(args))
		-- Q-nagrody (nagrody.md problem 3): the reward banner instead of the plain toast; the chapter card follows a
		-- chapter's end (ChapterCardController) and shows the reward itself
		if type(reward) == "table" and type(reward.exp) == "number" then
			local storyId = string.match(titleKey, "^quest%.(.+)%.title$")
			if not (storyId and Quests.Main.chapterEnd(storyId)) then
				QuestRewardBanner.show(title, reward)
			end
			return
		end
		Toast.push(Text.now("quest.completed", { title = title }), "success", 5)
	end)
end

return QuestController
