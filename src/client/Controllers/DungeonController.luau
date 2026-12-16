--!strict
-- Dungeons on the client (DESIGN §16): the gate prompt and window (tag "DungeonEntrance"), the boss HP bar at
-- the top of the screen (state `boss`: name, phase, HP, time left, enrage / shield / stagger, S134: the bar of a channel
-- to break under it) and big centred
-- messages of the fight (BossAnnounce: countdown, phases, victory, wipe); the post-fight reward card with the
-- grind progress (S30, ShowReward from the CombatFx "reward" event; S149b: also the world boss's `WorldBossReward`). S103 (FABULA §2.3) / lochy-R01: the player on the
-- story quest `morvane` speaks her true name himself while she falters (the button below the note line).
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): the boss bar stands
-- in the target band (Logic/TopBand.bossBar: 600..1320 x 22..134 at 1920 wide; a phone: a strip 20 tall across the
-- centre column under the target row); the fight's messages (BossAnnounce) are UI/Notify's alert line instead
-- of the big frame in the Toasts layer; the reward card is one of UI/Notify's cards (the PC corner) with the full card
-- behind 'Szczegóły'; the ready check is a prompt (Components/Prompt, Screens/ReadyCheck).
-- Review 2026-11-10: a phone's bar was min(720, W - 16) wide over the portrait, the Auto toggles, the minimap and PvP
-- and 64 tall, which left M 24 px: now the HP fills the strip with the name and the phase on it and the time at its
-- end (the HP numbers are the target frame's), the channel to break covers it while it runs. A new fight message
-- takes the place of the last one at once.
-- Audit lochy-R01 (owner 2026-12-15): after a win the boss bar's place shows "Exit in 0:45 · Leave now" (state
-- `dungeonExit`, LeaveDungeon), the gate window gets "Find a party" (PartyController.OpenFinder with this boss).
-- Audit lochy R01 (P6, Logic/BossClock): the HP bar carries a mark at each phase threshold (70 %, 35 %; a passed one
-- dims) and the clock counts to the enrage ("Enrage in 2:10"), then to the fury, then the limit; a phone's strip is
-- TopBand.PHONE_BOSS_H (20) tall.
-- Audit lochy R01 round 2 (boss świata P1): the world boss stands on the same bar (WorldBossService sets the state
-- `boss` with `world` for a player near him: his HP, phase marks, the enrage clock, the channel and "👥 8" in the title).
-- lochy-R01 (Grimrok / Morvane audit): a note line under the bar (UI-ZASADY: one line, an icon and a few words): the
-- school's hint at a threat's first use (BossHint, Data/Bosses.school), a phase's tip and the story's lines, so a story
-- line never pushes the fight's message off the alert line; while a boss falters after its broken finale, a fighter on
-- its story quest gets "Wypowiedz imię [E]" (BossSpeakName) under it.

local CollectionService = game:GetService("CollectionService")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local BossReward = require(script.Parent.Parent.UI.Screens.BossReward)
local Button = require(script.Parent.Parent.UI.Components.Button)
local Device = require(script.Parent.Parent.UI.Device)
local BossClock = require(ReplicatedStorage.Shared.Logic.BossClock)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local LevelLock = require(ReplicatedStorage.Shared.Logic.LevelLock)
local ChannelBar = require(script.Parent.Parent.UI.Components.ChannelBar)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local DungeonWindow = require(script.Parent.Parent.UI.Screens.DungeonWindow)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local ReadyCheck = require(script.Parent.Parent.UI.Screens.ReadyCheck)
local Scale = require(script.Parent.Parent.UI.Scale)
local FightView = require(script.Parent.Parent.UI.FightView)
local HudGate = require(script.Parent.Parent.UI.HudGate)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Notify = require(script.Parent.Parent.UI.Notify)
local PhoneLayout = require(script.Parent.Parent.UI.PhoneLayout)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
local WorldLabel = require(script.Parent.Parent.UI.WorldLabel)

local Children = Fusion.Children

local DungeonController = {
	Name = "DungeonController",
	Deps = { "WindowManager", "UIController" },
}

local scope = Fusion.scoped(Fusion)
local WindowManager: any
local RegistryRef: any -- S134f: FightLogController ("Details" on the reward card), looked up lazily
local rewardCard: Notify.Handle? = nil
local rewardOpen = false -- the reward's full card ('Szczegóły') is open

local REWARD_SECONDS = 20
local ANNOUNCE_SECONDS = 3
local region = scope:Value(nil :: string?)
local announcement: Notify.Handle? = nil -- the fight's last message on the alert line

local PHONE_TIME = 118 -- a phone's clock at the strip's end ("Szał za m:ss")
local MAX_MARKS = 3 -- phase marks on the HP bar (bosses have 2 thresholds)

-- lochy-R01: the note line under the boss bar and how long a note stays
local note = scope:Value(nil :: string?)
local noteToken = 0
local NOTE_SECONDS = 5
local HINT_SECONDS = 4
-- a phase's tip on the note line (the alert line keeps its short message)
local PHASE_TIP: { [string]: string } = {
	["boss.grimrok.phase2"] = "boss.grimrok.phase2.tip",
	["boss.grimrok.phase3"] = "boss.grimrok.phase3.tip",
	["boss.morvane.phase2"] = "boss.morvane.phase2.tip",
	["boss.morvane.phase3"] = "boss.morvane.phase3.tip",
}
-- the story quest whose holder may speak the faltering boss's name (Data/Bosses ChannelSpec.finale.quest)
local SPEAK_QUEST: { [string]: string } = {}
for _, def in Bosses.list do
	for _, attack in def.attacks do
		local finale = attack.channel and attack.channel.finale
		if finale and finale.quest then
			SPEAK_QUEST[def.id] = finale.quest
		end
	end
end

local function showNote(text: string, seconds: number?)
	noteToken += 1
	local mine = noteToken
	note:set(text)
	task.delay(seconds or NOTE_SECONDS, function()
		if noteToken == mine then
			note:set(nil)
		end
	end)
end

local function speakName()
	task.spawn(function()
		Net.Invoke("BossSpeakName")
	end)
end

local function bossBar(): Instance
	local boss = State.Value({ "boss" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			now:set(Workspace:GetServerTimeNow())
		end)
	)
	local ratio = scope:Computed(function(use): number
		local b = use(boss)
		return if type(b) == "table" then math.clamp(b.hp / math.max(1, b.maxHp), 0, 1) else 0
	end)
	local animated = scope:Tween(ratio, TweenInfo.new(0.25))
	-- S134: the channel to break (`channel` = { id, endsAt, need, done }): its share done of the share needed
	local channel = scope:Computed(function(use): any
		local b = use(boss)
		return if type(b) == "table" and type(b.channel) == "table" then b.channel else nil
	end)
	-- where it stands (the HUD's layer): the target band, or under a phone's target row with its rows folded
	local phone = scope:Computed(function(use): boolean
		return use(PhoneLayout.Compact)
	end)
	local rect = scope:Computed(function(use): TopBand.Rect
		local size: Vector2 = use(Scale.HudSize)
		local device: TopBand.Device = if use(phone) then "phone" elseif use(Device.Touch) then "tablet" else "pc"
		return TopBand.bossBar(device, size.X, size.Y)
	end)
	local function pick<T>(pc: T, strip: T): Fusion.Computed<T>
		return scope:Computed(function(use): T
			return if use(phone) then strip else pc
		end)
	end
	-- audit lochy R01 (P6): the phase thresholds of this boss as marks on the HP bar (a passed one dims)
	local marks = scope:Computed(function(use): { number }
		local b = use(boss)
		local def = if type(b) == "table" and type(b.id) == "string" then Bosses.get(b.id) else nil
		return BossClock.marks(if def then def.phases else nil)
	end)
	local function phaseMarks(): { Instance }
		local out = {}
		for i = 1, MAX_MARKS do
			table.insert(
				out,
				scope:New("Frame")({
					Name = `PhaseMark{i}`,
					AnchorPoint = Vector2.new(0.5, 0),
					BorderSizePixel = 0,
					ZIndex = 3,
					Size = UDim2.new(0, 3, 1, 0),
					BackgroundColor3 = Theme.Brass.Bright,
					Visible = scope:Computed(function(use): boolean
						return use(marks)[i] ~= nil
					end),
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromScale(use(marks)[i] or 0, 0)
					end),
					BackgroundTransparency = scope:Computed(function(use): number
						local share = use(marks)[i]
						return if share and use(ratio) < share then 0.6 else 0
					end),
				})
			)
		end
		return out
	end
	-- lochy-R01: "Wypowiedz imię" while the boss falters, for a fighter on its story quest who has not spoken yet
	local questId = State.Value({ "character", "quests", "main", "id" })
	local interactKey = Keybinds.Label(scope, "interact")
	local canSpeak = scope:Computed(function(use): boolean
		local b = use(boss)
		if type(b) ~= "table" or type(b.falter) ~= "number" or b.spoke then
			return false
		end
		local quest = SPEAK_QUEST[b.id]
		return quest ~= nil and use(questId) == quest and b.falter > use(now)
	end)
	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
			if not processed and Fusion.peek(canSpeak) and Keybinds.is(input.KeyCode, "interact") then
				speakName()
			end
		end)
	)
	return scope:New("Frame")({
		Name = "BossBar",
		Position = scope:Computed(function(use): UDim2
			local r = use(rect)
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(rect)
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return type(use(boss)) == "table"
		end),
		[Children] = {
			-- a phone: on the strip's HP, left of the time
			scope:New("TextLabel")({
				Name = "Title",
				Position = pick(UDim2.new(), UDim2.fromOffset(6, 0)),
				Size = pick(UDim2.new(1, 0, 0, 30), UDim2.new(1, -(6 + PHONE_TIME), 1, 0)),
				TextXAlignment = pick(Enum.TextXAlignment.Center, Enum.TextXAlignment.Left),
				TextTruncate = Enum.TextTruncate.AtEnd,
				BackgroundTransparency = 1,
				ZIndex = 2,
				Text = scope:Computed(function(use): string
					local b = use(boss)
					if type(b) ~= "table" then
						return ""
					end
					local tags = {}
					if b.enraged then
						table.insert(tags, Text.get(use, "boss.enraged"))
					end
					if b.shielded then
						table.insert(tags, Text.get(use, "boss.shielded"))
					end
					if b.staggered then
						table.insert(tags, Text.get(use, "boss.staggered"))
					end
					-- audit lochy R01 P1: the world boss (WorldBossService sets this state near him): the circle's crowd
					if b.world and type(b.crowd) == "number" then
						table.insert(tags, Text.get(use, "boss.crowd", { n = b.crowd }))
					end
					local suffix = if #tags > 0 then `  ·  {table.concat(tags, " · ")}` else ""
					return `{Text.get(use, b.nameKey)}  ·  {Text.get(use, "boss.phase", { phase = b.phase })}{suffix}`
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = pick(Theme.TextSize.Large, Theme.TextSize.Small),
				TextColor3 = Theme.Brass.Bright,
				TextStrokeTransparency = 0.3,
			}),
			scope:New("Frame")({
				Name = "Health",
				Position = pick(UDim2.fromOffset(0, 32), UDim2.new()),
				Size = pick(UDim2.new(1, 0, 0, 22), UDim2.fromScale(1, 1)),
				BackgroundColor3 = Theme.Iron.Sunken,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
					scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = 1.5 }),
					scope:New("Frame")({
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromScale(use(animated), 1)
						end),
						BackgroundColor3 = scope:Computed(function(use): Color3
							local b = use(boss)
							return if type(b) == "table" and b.shielded then Theme.Iron.Link else Theme.Iron.Danger
						end),
						[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
					}),
					scope:New("TextLabel")({
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Visible = pick(true, false),
						Text = scope:Computed(function(use): string
							local b = use(boss)
							return if type(b) == "table" then `{b.hp} / {b.maxHp}` else ""
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						TextStrokeTransparency = 0.3,
						ZIndex = 2,
					}),
					phaseMarks() :: any,
				},
			}),
			-- S134: the channel bar (purple fill = damage dealt of the damage that breaks it, the time left);
			-- S149b: the shared component (also on the world boss panel); a phone: over the whole strip while it runs
			scope:New("Frame")({
				Name = "Channel",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				ZIndex = 3,
				[Children] = ChannelBar(scope, {
					Channel = channel,
					Now = now,
					Position = pick(UDim2.fromOffset(110, 86), UDim2.new()),
					Size = pick(UDim2.new(1, -220, 0, 22), UDim2.fromScale(1, 1)),
				}),
			}),
			-- lochy-R01: the note line just under the bar (a hint, a phase's tip, a story line)
			scope:New("TextLabel")({
				Name = "Note",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 1, 6),
				Size = pick(UDim2.new(1, -120, 0, 30), UDim2.new(1, 0, 0, 22)),
				Visible = scope:Computed(function(use): boolean
					return use(note) ~= nil
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = 0.2,
				Text = scope:Computed(function(use): string
					return use(note) or ""
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = pick(Theme.TextSize.Body, Theme.TextSize.Small),
				TextColor3 = Theme.Brass.Bright,
				TextStrokeTransparency = 0.4,
				ZIndex = 4,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			scope:New("TextButton")({
				Name = "SpeakName",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = pick(UDim2.new(0.5, 0, 1, 42), UDim2.new(0.5, 0, 1, 32)),
				Size = UDim2.fromOffset(280, 36),
				Visible = canSpeak,
				BackgroundColor3 = Theme.Iron.Sunken,
				Text = scope:Computed(function(use): string
					return `⚗ {Text.get(use, "boss.speakName", { key = use(interactKey) })}`
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Brass.Bright,
				ZIndex = 4,
				[Fusion.OnEvent("Activated")] = speakName,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = 1.5 }),
				},
			}),
			-- The fight lasts at most Bosses.timeLimit; the clock counts to the enrage, the fury (red), then the limit;
			-- it turns yellow under 3 min and red under 1 min.
			-- A phone: "⌛ m:ss" at the strip's right end.
			scope:New("TextLabel")({
				Name = "TimeLeft",
				AnchorPoint = pick(Vector2.zero, Vector2.new(1, 0)),
				Position = pick(UDim2.fromOffset(0, 58), UDim2.new(1, -6, 0, 0)),
				Size = pick(UDim2.new(1, 0, 0, 26), UDim2.new(0, PHONE_TIME, 1, 0)),
				TextXAlignment = pick(Enum.TextXAlignment.Center, Enum.TextXAlignment.Right),
				BackgroundTransparency = 1,
				ZIndex = 2,
				Text = scope:Computed(function(use): string
					local b = use(boss)
					if type(b) ~= "table" then
						return ""
					end
					-- audit lochy R01 (P6): the enrage, then the fury, then the limit (Logic/BossClock)
					local kind, seconds = BossClock.next(b, use(now))
					local left = Time.format(seconds)
					if kind == "enrage" then
						return `⌛ {Text.get(use, "boss.enrageIn", { time = left })}`
					elseif kind == "fury" then
						return `⌛ {Text.get(use, "boss.furyIn", { time = left })}`
					elseif use(phone) then
						return `⌛ {left}`
					end
					return `⌛ {Text.get(use, "boss.timeLeft", { time = left })}`
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = pick(Theme.TextSize.Large, Theme.TextSize.Small),
				TextColor3 = scope:Computed(function(use): Color3
					local b = use(boss)
					if type(b) ~= "table" then
						return Theme.Iron.Text
					end
					local kind, left = BossClock.next(b, use(now))
					if kind == "fury" then
						return Theme.Iron.Danger
					end
					return if left <= 60
						then Theme.Iron.Danger
						elseif left <= 180 then Theme.Iron.Warning
						else Theme.Iron.Text
				end),
				TextStrokeTransparency = 0.25,
			}),
		},
	})
end

-- Audit lochy-R01 P2: after a win, where the boss bar stood: "Exit in 0:45" and "Leave now" (state `dungeonExit`).
local function exitBar(): Instance
	local exit = State.Value({ "dungeonExit" })
	local map = State.Value({ "character", "location", "map" }) -- gone through the exit portal: no countdown left
	local now = scope:Value(Workspace:GetServerTimeNow())
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			if Fusion.peek(exit) ~= nil then
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)
	local phone = scope:Computed(function(use): boolean
		return use(PhoneLayout.Compact)
	end)
	local rect = scope:Computed(function(use): TopBand.Rect
		local size: Vector2 = use(Scale.HudSize)
		local device: TopBand.Device = if use(phone) then "phone" elseif use(Device.Touch) then "tablet" else "pc"
		return TopBand.bossBar(device, size.X, size.Y)
	end)
	local leaving = false
	return scope:New("Frame")({
		Name = "DungeonExit",
		Position = scope:Computed(function(use): UDim2
			local r = use(rect)
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(rect)
			return UDim2.fromOffset(r.right - r.left, math.max(36, math.min(52, r.bottom - r.top)))
		end),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			local at = use(map)
			return type(use(exit)) == "table" and type(at) == "string" and string.sub(at, 1, 8) == "dungeon_"
		end),
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 12),
			}),
			scope:New("TextLabel")({
				Name = "Left",
				LayoutOrder = 1,
				AutomaticSize = Enum.AutomaticSize.X,
				Size = UDim2.fromScale(0, 1),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local e = use(exit)
					local at = if type(e) == "table" and type(e.at) == "number" then e.at else 0
					return Text.get(use, "dungeon.exitIn", { time = Time.format(Time.remaining(at, use(now))) })
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = scope:Computed(function(use): number
					return if use(phone) then Theme.TextSize.Small else Theme.TextSize.Large
				end),
				TextColor3 = Theme.Brass.Bright,
				TextStrokeTransparency = 0.3,
			}),
			Button(scope, {
				Name = "LeaveNow",
				LayoutOrder = 2,
				Surface = "iron",
				Variant = "secondary",
				Size = UDim2.new(0, 170, 1, 0),
				TextSize = Theme.TextSize.Small,
				Text = Text.T(scope, "dungeon.leaveNow"),
				OnClick = function()
					if leaving then
						return
					end
					leaving = true
					task.spawn(function()
						NetCall.invoke("LeaveDungeon")
						leaving = false
					end)
				end,
			}),
		},
	})
end

-- The fight's messages (countdown, phases, victory, wipe; S103 the story's line) on UI/Notify's alert line; a new one
-- takes the last one's place at once (the countdown's "3" never comes back after "Walcz!").
local function showAnnouncement(text: string)
	if announcement then
		announcement.close()
	end
	announcement = Notify.alert(text, ANNOUNCE_SECONDS)
end

local function decorate(instance: Instance)
	if not instance:IsA("Model") then
		return
	end
	local model = instance
	local gateRegion = model:GetAttribute("DungeonRegion")
	local anchor = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart")
	if type(gateRegion) ~= "string" or not anchor or anchor:FindFirstChild("VaelthornDungeon") then
		return
	end
	local def = Bosses.forRegion(gateRegion)
	if not def then
		return
	end
	-- W31: the gate's name on the same dark plate as the portals' (UI/WorldLabel), over the horns' caps
	local label = WorldLabel.new(
		anchor,
		"VaelthornDungeon",
		Portals.GATE.height - Portals.GATE.door.y + 2.5,
		90,
		Theme.Iron.Danger,
		Theme.Iron.Text
	)
	local title, sub = label.title, label.sub
	local prompt = Instance.new("ProximityPrompt")
	Keybinds.bindPrompt(prompt, "interact")
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = Portals.PROMPT_RANGE -- W28: the server checks from the same door
	prompt.RequiresLineOfSight = false
	prompt.Parent = anchor
	local function refresh()
		title.Text = Text.now(def.nameKey)
		sub.Text = Text.now("dungeon.levels", {
			level = def.level,
			required = BossScaling.requiredLevel(def.level),
			max = LevelLock.maxLevel(def.level), -- S157
		})
		prompt.ActionText = Text.now("dungeon.open")
		prompt.ObjectText = Text.now(def.nameKey)
	end
	refresh()
	scope:Observer(Text.Lang):onChange(refresh)
	prompt.Triggered:Connect(function()
		region:set(gateRegion)
		WindowManager.Close("dungeon")
		WindowManager.Open("dungeon")
	end)
end

-- Post-fight reward card (S30): one at a time, closes on OK or after REWARD_SECONDS. UI plan package B: the card's
-- summary in UI/Notify's card place, the full card behind its 'Szczegóły'.
function DungeonController.ShowReward(reward: BossReward.Reward)
	if rewardCard then
		rewardCard.close()
		rewardCard = nil
	end
	if reward.gotMyth or reward.gotLeg or reward.mount ~= nil or reward.mountSkin ~= nil then
		Sounds.play("legendary")
	end
	-- S134f: "Details" of the full card opens the fight log (its summary arrives right after the card)
	local function openLog()
		local log = RegistryRef and RegistryRef.Get("FightLogController")
		if log then
			log.Open(1)
		end
	end
	local title, line, accent = BossReward.summary(reward)
	rewardCard = Notify.card({
		class = "bossReward",
		title = title,
		short = string.match(title, "^[^,]+"), -- a phone's line: the boss without its epithet
		line = line,
		accent = accent,
		seconds = REWARD_SECONDS,
		details = function()
			rewardOpen = true
			Notify.details(function(s: Fusion.Scope<typeof(Fusion)>, close: () -> (), sheet: boolean): Instance
				table.insert(s, function()
					rewardOpen = false
				end)
				return BossReward.view(s, { Reward = reward, Close = close, OpenDetails = openLog, Sheet = sheet })
			end, REWARD_SECONDS * 3)
		end,
	})
end

-- S102: for CutsceneController: whether the post-fight reward card is on screen.
function DungeonController.RewardVisible(): boolean
	return rewardOpen or (rewardCard ~= nil and rewardCard.alive())
end

function DungeonController.Init(registry)
	RegistryRef = registry
	WindowManager = registry.Get("WindowManager")
	local UIController = registry.Get("UIController")
	WindowManager.Register({
		id = "dungeon",
		titleKey = "window.dungeon.title",
		size = Vector2.new(560, 520),
		build = function(s)
			return DungeonWindow(s, {
				Region = region,
				Close = function()
					WindowManager.Close("dungeon")
				end,
				-- audit lochy-R01 P3: the party finder with this boss
				FindParty = function()
					local at = Fusion.peek(region)
					if at then
						WindowManager.Close("dungeon")
						RegistryRef.Get("PartyController").OpenFinder("boss", at) -- the finder's boss targets are regions
					end
				end,
			})
		end,
	})
	bossBar().Parent = HudGate.Layer(UIController.GetLayer("Screens")) -- owner 2026-10-21: not over the loading screen
	exitBar().Parent = HudGate.Layer(UIController.GetLayer("Screens")) -- audit lochy-R01 P2
	ReadyCheck.watch(scope) -- S134f: the ready check at the gate (a prompt)
end

function DungeonController.Start()
	for _, instance in CollectionService:GetTagged("DungeonEntrance") do
		task.spawn(decorate, instance)
	end
	CollectionService:GetInstanceAddedSignal("DungeonEntrance"):Connect(function(instance)
		task.defer(decorate, instance)
	end)
	-- S149b: the world boss reward card (WorldBossService): the loot of a winner or the reason he got none
	Net.On("WorldBossReward", function(raw: any)
		if type(raw) ~= "table" or type(raw.boss) ~= "string" or not Bosses.get(raw.boss) then
			return
		end
		local reason = if raw.reason == "level"
				or raw.reason == "share"
				or raw.reason == "claimed"
			then raw.reason :: string
			else nil
		local items = if reason then nil else FightView.drop({ mine = raw.items })
		local best = 0
		if items then
			for _, item in items.mine do
				best = math.max(best, item.r)
			end
		end
		DungeonController.ShowReward({
			boss = raw.boss,
			world = true,
			reason = reason,
			minLevel = tonumber(raw.level),
			exp = tonumber(raw.exp),
			gold = tonumber(raw.gold),
			gotLeg = best == Rarities.LEGENDARY,
			gotMyth = best >= Rarities.MYTHIC,
			drop = items,
			share = tonumber(raw.share), -- S149c
			factor = tonumber(raw.f),
			failPhase = tonumber(raw.failPhase), -- audit lochy R01 P3
		})
	end)
	Net.On("BossAnnounce", function(key: string, args: { [string]: any }?)
		Sounds.play("bossAnnounce")
		showAnnouncement(Text.now(key, args))
		local tip = PHASE_TIP[key]
		if tip then
			showNote(Text.now(tip), NOTE_SECONDS + 3)
		end
	end)
	-- lochy-R01: the note line under the bar: a threat's first use for a fighter who never beat the boss
	-- (Data/Bosses.school, "boss.*") or a story line ("story.*": the queen's name), which leaves the fight's message
	-- on the alert line
	Net.On("BossHint", function(key: string, args: { [string]: any }?)
		if type(key) ~= "string" then
			return
		end
		local safeArgs = if type(args) == "table" then args else nil
		if string.sub(key, 1, 5) == "boss." then
			showNote(`⚠ {Text.now(key)}`, HINT_SECONDS)
		elseif string.sub(key, 1, 6) == "story." then
			showNote(Text.now(key, safeArgs), NOTE_SECONDS + 2)
		end
	end)
end

return DungeonController
