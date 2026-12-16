--!strict
-- Quests on the client (DESIGN §20): the journal (L), the quest conversation with NPCs (story and, S27, side
-- quests), the contract board, markers above NPCs (gold "!" quest available, S98: grey "!" an offer far below the
-- level, gold "?" ready to hand in, grey "?" in progress; Logic/NpcMarks, style in UI/NpcMarkState), the HUD tracker with the direction arrow and the target on the minimap for the one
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
local QuestDialog = require(script.Parent.Parent.UI.Screens.QuestDialog)
local QuestJournal = require(script.Parent.Parent.UI.Screens.QuestJournal)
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
local BloodMoonPanel = require(script.Parent.Parent.UI.Screens.Hud.BloodMoonPanel)
local TourneyPanel = require(script.Parent.Parent.UI.Screens.Hud.TourneyPanel)
local QuestTracker = require(script.Parent.Parent.UI.Screens.Hud.QuestTracker)
local TimerPanel = require(script.Parent.Parent.UI.Screens.Hud.TimerPanel)
local DailyPanel = require(script.Parent.Parent.UI.Screens.Hud.DailyPanel)
local WorldBossPanel = require(script.Parent.Parent.UI.Screens.Hud.WorldBossPanel)
local WorldEventPanel = require(script.Parent.Parent.UI.Screens.Hud.WorldEventPanel)
local Quests = require(ReplicatedStorage.Shared.Data.Quests)
local SideQuests = require(ReplicatedStorage.Shared.Logic.SideQuests)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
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
local dialogNpc = scope:Value(nil :: string?)
local dialogRow = scope:Value(nil :: NpcQuests.Row?)
local CONTINUE_WAIT = 1.5 -- seconds to wait for the state of an accept / hand-in before giving up on it
local continueAt: (registry: any, npcId: string, handedIn: boolean) -> ()

-- Opens the conversation about one quest of an NPC (a row of UI/NpcQuests).
function QuestController.OpenQuest(npcId: string, row: NpcQuests.Row)
	dialogNpc:set(npcId)
	dialogRow:set(row)
	WindowManager.Close("npc")
	WindowManager.Close("questnpc")
	WindowManager.Open("questnpc")
end

-- Powroty merge 2026-12-15: the board window is the one place of the daily and weekly notices; the HUD line opens it
-- anywhere, the journal shows its Today / Week (the tab is shared between them).
local boardTab = scope:Value("daily")
function QuestController.OpenBoard()
	WindowManager.Open("questboard")
end

-- The board window on its "daily" or "weekly" tab, from anywhere (Hud/DailyPanel).
function QuestController.OpenDailies(tab: string?)
	boardTab:set(if tab == "weekly" then "weekly" else "daily")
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

-- S134k: the journal on the hunting contracts tab (the Huntmaster's and the scouts' contract rows).
local journalTab = scope:Value("main")
function QuestController.OpenContracts()
	journalTab:set("contract")
	WindowManager.Close("npc")
	WindowManager.Open("quests")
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
function QuestController.Track(focus: QuestTrack.Focus)
	QuestTrack.Focus:set(focus)
	QuestTrack.Tracked:set(true)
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

-- Q-fundament (SPOJNE §4): "Śledź": follow (on) or stop following (off) a quest in the tracker, beside the story (at
-- most Config.Quest.followMax others; a refusal shows its toast). `focus` as in Track (nil = the story, always
-- followed). Returns whether the server accepted.
function QuestController.Follow(focus: QuestTrack.Focus, on: boolean): boolean
	return NetCall.invoke("QuestFollow", QuestFocus.fromLegacy(focus), on)
end

-- Whether a quest is followed in the tracker (the story and the led quest always are).
function QuestController.IsFollowed(focus: QuestTrack.Focus): boolean
	return QuestFocus.isFollowed(
		Fusion.peek(QuestTrack.Saved),
		State.Get({ "character", "quests" }),
		QuestFocus.fromLegacy(focus)
	)
end

local function refreshMarkers()
	local world = Workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("Npcs")
	if not folder then
		return
	end
	-- Q-fundament: the marks of every NPC once per refresh, with the character's class (a "talk to your class's
	-- vendor" step marks that vendor here as on the maps; QuestText.marker per NPC left the class out)
	local marks = Fusion.peek(NpcMarkState.Marks)
	for _, model in folder:GetChildren() do
		local npcId = model:GetAttribute("NpcId")
		local plate = model:FindFirstChild("VaelthornPlate")
		if type(npcId) == "string" and plate then
			local label = plate:FindFirstChild("QuestMarker") :: TextLabel?
			if not label then
				local created = Instance.new("TextLabel")
				created.Name = "QuestMarker"
				created.AnchorPoint = Vector2.new(0.5, 1)
				created.Position = UDim2.fromScale(0.5, 0)
				created.Size = UDim2.fromOffset(40, 40)
				created.BackgroundTransparency = 1
				created.FontFace = Theme.Fonts.Display
				created.TextSize = Theme.TextSize.Title + 10
				created.TextStrokeColor3 = Theme.Shade
				created.TextStrokeTransparency = 0.2
				created.Parent = plate;
				(plate :: BillboardGui).ClipsDescendants = false
				label = created
			end
			assert(label, "marker")
			local marker = marks[npcId]
			-- S98: one style for the plates, the world map and the minimap (UI/NpcMarkState)
			local style = NpcMarkState.style(marker :: any)
			label.Visible = style ~= nil
			if style then
				label.Text = style.text
				label.TextColor3 = style.color
			end
		end
	end
end

local function refreshTarget()
	local quests = State.Get({ "character", "quests" })
	local level = State.Get({ "character", "level" }) or 1
	-- S27: a tracked side quest that is no longer active (handed in, abandoned) gives the arrow back to the story.
	local focus = Fusion.peek(QuestTrack.Focus)
	if focus and focus.kind == "contract" then
		-- S99: the active hunting contract; none active (handed in and waiting) gives the arrow back to the story.
		-- S134k: the tracked one (focus.id) while it is active, else the first the tracker shows
		local map = State.Get({ "character", "location", "map" })
		local x, z = QuestText.mapPosition()
		local first = QuestText.contractOrder(Contracts.stateOf(quests), focus.id, map, x, z)[1]
		if first then
			QuestTrack.Target:set(QuestText.contractTarget(first.contract, first.entry, level, map))
			return
		end
		QuestTrack.Focus:set(nil)
	elseif focus then
		local side = Quests.npcQuest(focus.id or "")
		local entry = SideQuests.activeOf(quests)[focus.id or ""]
		if side and type(entry) == "table" then
			QuestTrack.Target:set(QuestText.sideTarget(side, entry, level, quests))
			return
		end
		QuestTrack.Focus:set(nil)
	end
	local main = if type(quests) == "table" then quests.main else nil
	local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
	QuestTrack.Target:set(
		if quest and main then QuestText.target(quest, main.progress or {}, level, quests, main.used) else nil
	)
end

-- Owner 2026-12-10 (the first hour): the story quests 1-10 follow each other at the same NPC (the captain, then
-- Mira), and every accept and hand-in used to close the window, so the player pressed E again for the next one. Now,
-- once the state of the accept / hand-in has arrived (and an arrival scene has played), the NPC's window opens again
-- when the NPC still has something for the player: a quest to take or hand in, or a talk step (Logic/QuestTalk) — and
-- the player still stands by it (NpcPresence, cleared on walking away).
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
	for _, id in { "npc", "questnpc", "questboard", "quests" } do
		if Fusion.peek(WindowManager.IsOpen(id)) then
			return -- the player opened something else meanwhile
		end
	end
	if hasMore(npcId, handedIn) then
		npcs.Talk(npcId)
	end
end

function QuestController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	SfxController = registry.Get("SfxController")
	NotificationController = registry.Get("NotificationController")
	local UIController = registry.Get("UIController")
	WindowManager.Register({
		id = "quests",
		titleKey = "window.quests.title",
		size = Vector2.new(680, 600), -- UI package C: the six tabs fit whole at 1280x720 (QuestJournal)
		hotkey = Enum.KeyCode.L,
		build = function(s)
			return QuestJournal(s, {
				Tracked = QuestTrack.Tracked,
				Focus = QuestTrack.Focus,
				Track = QuestController.Track,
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
	WindowManager.Register({
		id = "questnpc",
		titleKey = "window.questnpc.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s)
			return QuestDialog(s, {
				NpcId = dialogNpc,
				Row = dialogRow,
				Close = function()
					WindowManager.Close("questnpc")
				end,
				Back = function()
					WindowManager.Close("questnpc")
					WindowManager.Open("npc")
				end,
				OnAccepted = function(row: NpcQuests.Row)
					-- A freshly taken side quest gets the arrow (one tracked quest at a time).
					if row.kind == "side" then
						QuestController.Track({ kind = "side", id = row.id })
					end
				end,
				Done = function(row: NpcQuests.Row)
					local npcId = Fusion.peek(dialogNpc)
					WindowManager.Close("questnpc")
					if npcId then
						task.spawn(continueAt, registry, npcId, row.mode ~= "offer")
					end
				end,
			})
		end,
	})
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
		local npc = if target.npc then Npcs.get(target.npc) else nil
		Nav.Walk({
			map = target.map,
			x = target.x or 0,
			z = target.z or 0,
			npc = target.npc,
			kind = if npc then "npc" else nil,
			id = target.npc,
			labelKey = if npc then npc.nameKey else "quest.tracker",
		})
	end
	-- owner 2026-10-21: hidden under the loading / select screen (UI/HudGate)
	local hud = HudGate.Layer(UIController.GetLayer("Screens"))
	-- S101 / S129 / S130 / S149b: the world boss, world event, Blood Moon and tournament panels stand over the tracker;
	-- owner 2026-10-21: in one column with it and the Elite II timers, round whatever the player moved (UI/HudSlots)
	QuestTracker(scope, {
		-- S25 / audit R01 P2 (2026-12-15): the tracker's "Idź do" walks to the quest target like "Idź do" on the map.
		GoTo = walkToQuest,
		-- owner 2026-12-08: an entry's "→" picks the quest the arrow leads to
		Track = QuestController.Track,
		-- S151b: a tracked achievement opens the achievements window on it (from the registry: no Deps cycle)
		OpenAchievement = function(id: string)
			registry.Get("AchievementController").Open(id)
		end,
	}).Parent =
		hud
	-- powroty 2026-12-15: the daily contracts' line of its own (one click opens the window), apart from the timers
	DailyPanel(scope, {
		Open = function()
			QuestController.OpenDailies()
		end,
	}).Parent = hud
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
			if State.Get({ "companion" }) ~= nil then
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
	Net.On("QuestCompleted", function(titleKey: string, args: any)
		-- S111: ui.quest, the old placeholder while it has no sound
		if not SfxController.Ui("ui.quest") then
			Sounds.play("success")
		end
		local title = Text.now(titleKey, NotificationController.ResolveArgs(args))
		Toast.push(Text.now("quest.completed", { title = title }), "success", 5)
	end)
end

return QuestController
