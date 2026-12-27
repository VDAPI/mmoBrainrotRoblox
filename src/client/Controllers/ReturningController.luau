--!strict
-- Help for returning players, client side (S153, docs/DESIGN.md §11; powroty/logowanie 2026-12-15).
--   the letter   "What has changed" ("whatsnew"): opens on its own only for a player back after
--                Config.Returning.awayDays+ days (Logic/Returning.letterDue) and only as the last step of the entry queue
--                (EntryController: the day's reward card, then the welcome card, then the letter). Everyone else sees a
--                "!" on its menu tile (Badge) while an entry is unread. The player closing it (the button, the X, Esc,
--                another window) sends ChangelogSeen (the newest id shown); a cutscene's CloseAll does not. From the game
--                menu it shows the latest entries regardless of `seen` (and marks the new ones read too).
--   the welcome  the card of a player back after Config.Returning.welcomeDays+ days (Hud/EntryCard through UI/Notify):
--                "Witaj po 12 dniach!", the returning bonus when it was granted, the gift's icons with "Odbierz"
--                (ClaimWelcome) and "Prowadź" to the tracked quest's target. Once per session.
-- The bonus itself is all server-side (ReturningService); its HUD icon is Hud/BlessingIcon.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Changelog = require(ReplicatedStorage.Shared.Data.Changelog)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local EntryCard = require(script.Parent.Parent.UI.Screens.Hud.EntryCard)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Notify = require(script.Parent.Parent.UI.Notify)
local QuestRewards = require(script.Parent.Parent.UI.Components.QuestRewards)
local QuestTrack = require(script.Parent.Parent.UI.QuestTrack)
local Returning = require(ReplicatedStorage.Shared.Logic.Returning)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WhatsNew = require(script.Parent.Parent.UI.Screens.WhatsNew)

type Scope = Fusion.Scope<typeof(Fusion)>

local ReturningController = {
	Name = "ReturningController",
	Deps = { "WindowManager", "CutsceneController", "NavController" },
}

local WindowManager: any
local CutsceneController: any
local NavController: any

local CARD_ART = UiArt.hudIcon("gift")
local PLAIN_H = 116 -- the card without a gift row (Hud/EntryCard: title, line, buttons)
local CARD_SECONDS = 20
local SLOT = 36

local scope = Fusion.scoped(Fusion)
local returning = State.Value({ "account", "returning" })
local letterNext = false -- the next build shows the letter (new entries) instead of the latest ones
local sentUpTo = 0 -- the highest id sent this session (the server's answer comes with the state)
local serverSeen = 0 -- the last `seen` the server sent (a drop = /returning letter)
local welcomed = false -- the welcome card came this session

local function seenOf(raw: any): number
	return math.max(Returning.sanitize(raw).seen, sentUpTo)
end

local function letterNow(): { Changelog.Entry }
	local raw = State.Get({ "account", "returning" })
	if raw == nil then
		return {}
	end
	return Returning.letter(seenOf(raw), Changelog.ENTRIES, Clock.now())
end

-- An entry of the log is unread (the "!" on the menu tile).
ReturningController.Badge = scope:Computed(function(use): boolean
	local raw = use(returning)
	if raw == nil then
		return false
	end
	return #Returning.letter(seenOf(raw), Changelog.ENTRIES, Clock.now()) > 0
end)

-- Marks the entries up to the newest shown read (only when something new was among them).
local function markRead(entries: { Changelog.Entry })
	local top = 0
	for _, e in entries do
		top = math.max(top, e.id)
	end
	if top > seenOf(State.Get({ "account", "returning" })) then
		sentUpTo = top
		Net.Send("ChangelogSeen", top)
	end
end

-- Whether the letter opens on its own now: a world server, a long break, unread entries.
function ReturningController.LetterDue(): boolean
	if State.Get({ "session", "phase" }) ~= "playing" or not ServerModeView.isWorld() then
		return false
	end
	local raw = State.Get({ "account", "returning" })
	if raw == nil or not Returning.letterDue(Returning.sanitize(raw)) then
		return false
	end
	return #letterNow() > 0
end

-- The letter (its new entries), from the entry queue.
function ReturningController.OpenLetter()
	letterNext = true
	WindowManager.Open("whatsnew")
end

local function stateNow(): Returning.State?
	local raw = State.Get({ "account", "returning" })
	return if raw == nil then nil else Returning.sanitize(raw)
end

-- Whether the welcome card waits: a world server, once a session, a gift waiting or a bonus granted on this return.
function ReturningController.WelcomeDue(): boolean
	if welcomed or not ServerModeView.isWorld() then
		return false
	end
	local s = stateNow()
	if not s then
		return false
	end
	return s.gift or (s.left > 0 and s.away >= Config.Returning.awayDays)
end

local function claimGift(): boolean
	local ok = NetCall.invoke("ClaimWelcome")
	if ok then
		Sounds.play("reward")
	end
	return ok
end

local function guide()
	local target = Fusion.peek(QuestTrack.Target)
	if target and target.x and target.z then
		NavController.Guide({ map = target.map, x = target.x, z = target.z } :: any)
	end
end

-- The welcome card (EntryController calls it when the screen is free); nil when nothing waits.
function ReturningController.ShowWelcome(): Notify.Handle?
	local s = stateNow()
	if not s or not ReturningController.WelcomeDue() then
		return nil
	end
	welcomed = true
	local level = tonumber(State.Get({ "character", "level" })) or 1
	local class = State.Get({ "character", "class" })
	local gift = if s.gift then Returning.gift(level, if type(class) == "string" then class else "") else nil
	local hasTarget = Fusion.peek(QuestTrack.Target) ~= nil
	local title = Text.now("returning.card.title", { n = math.max(s.away, Config.Returning.welcomeDays) })
	local line = if s.left > 0
		then Text.now("returning.card.bonus", { min = Returning.minutes(s) })
		else Text.now("returning.card.gift")
	local action = if gift
		then {
			text = Text.now("login.claim"),
			run = function()
				if claimGift() then
					Toast.push(Text.now("returning.card.got"), "success")
				end
			end,
		}
		elseif hasTarget then { text = Text.now("returning.card.guide"), run = guide }
		else nil
	return Notify.card({
		class = "welcome",
		h = if gift then nil else PLAIN_H,
		art = CARD_ART,
		title = title,
		line = line,
		seconds = CARD_SECONDS,
		wait = math.huge,
		action = action,
		build = function(sc: Scope, live: Notify.Live): Instance
			local claimed = sc:Value(false)
			local pending = sc:Value(false)
			return EntryCard(sc, {
				Art = CARD_ART,
				Title = title,
				Line = line,
				Row = if gift
					then QuestRewards(sc, {
						Id = "welcome",
						Reward = { exp = 0, gold = 0, items = gift } :: any,
						SlotSize = SLOT,
						Surface = "iron",
					})
					else nil,
				Buttons = {
					{
						Text = Text.T(sc, "returning.card.guide"),
						Visible = hasTarget,
						OnClick = function()
							live.close()
							guide()
						end,
					},
					{
						Text = Text.T(sc, "login.claim"),
						Primary = true,
						Visible = sc:Computed(function(use): boolean
							return gift ~= nil and not use(claimed)
						end),
						Disabled = pending,
						OnClick = function()
							if Fusion.peek(pending) then
								return
							end
							pending:set(true)
							task.spawn(function()
								local ok = claimGift()
								pending:set(false)
								if ok then
									claimed:set(true)
									task.delay(1.5, live.close)
								end
							end)
						end,
					},
				},
				Close = live.close,
			})
		end,
	})
end

function ReturningController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	CutsceneController = registry.Get("CutsceneController")
	NavController = registry.Get("NavController")
	WindowManager.Register({
		id = "whatsnew",
		titleKey = "changelog.window.title",
		size = WindowManager.Size("M"), -- HUD R02: was 720 x 620
		build = function(s, close)
			local entries = if letterNext then letterNow() else Returning.recent(Changelog.ENTRIES, Clock.now())
			letterNext = false
			-- the player closing it (the button, the X, Esc, another window) counts as read; a cutscene's CloseAll (it
			-- sets IsPlaying first) does not: the menu tile keeps its "!"
			table.insert(s :: any, function()
				if not CutsceneController.IsPlaying() then
					markRead(entries)
				end
			end)
			return WhatsNew(s, { Entries = entries, Close = close })
		end,
	})
end

function ReturningController.Start()
	scope:Observer(returning):onBind(function()
		local raw = Fusion.peek(returning)
		if raw ~= nil then
			local now = Returning.sanitize(raw).seen
			if now < serverSeen then
				sentUpTo = 0 -- /returning letter: the server set `seen` back
			end
			serverSeen = now
		end
	end)
end

return ReturningController
