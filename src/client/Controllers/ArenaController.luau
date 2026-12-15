--!strict
-- Ranked arena (S126, DESIGN-17 §6), client side: the arena window (UI/Screens/ArenaWindow: the HUD menu entry, the
-- key win_arena = U, the Arena Master's dialog), the match offer prompt (UI/Screens/ArenaOffer) and the queue / match
-- panel on the HUD (UI/Screens/Hud/ArenaPanel). Everything reads the state branches `character.arena` and
-- `arenaLive`; the only question to the server is ArenaStatus (on opening the window and every STATUS_EVERY s while
-- it is open). The server decides everything (ArenaService): these calls only ask.
-- S128: the window's tab and mode (Tab "main" | "shop" | "season", Mode "1v1" | "3v3"), OpenAtMaster (the Arena
-- Master's "arena" / "arenashop"), the shop purchase after a confirmation (ArenaShopBuy), AtMaster (the window opened at the
-- Arena Master: the shop's buttons), the 3v3 team panel on the HUD (UI/Screens/Hud/ArenaTeams).
-- S130: the Champion's Tournament: the window's "tourney" tab (TourneyInfo every TOURNEY_EVERY s while it is open),
-- signups (TourneySignup), the invitation prompt (TourneyRespond; closing it does not decline), leaving a
-- bracket (TourneyLeave, with a confirmation while still in it); QuestController mounts the HUD panel
-- (UI/Screens/Hud/TourneyPanel) with these. The Arena Master opens the tournament tab while the signups are open.
-- State: the runtime branch `tourney`.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local ArenaOffer = require(script.Parent.Parent.UI.Screens.ArenaOffer)
local ArenaPanel = require(script.Parent.Parent.UI.Screens.Hud.ArenaPanel)
local ArenaResult = require(script.Parent.Parent.UI.Screens.Hud.ArenaResult) -- 2026-12-15 arena_mecz_wdr
local ArenaTeams = require(script.Parent.Parent.UI.Screens.Hud.ArenaTeams)
local ArenaWindow = require(script.Parent.Parent.UI.Screens.ArenaWindow)
local Binding = require(ReplicatedStorage.Shared.Logic.Binding)
local NpcWindow = require(script.Parent.Parent.UI.NpcWindow)
local Tourney = require(ReplicatedStorage.Shared.Logic.Tourney)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local WardrobeStart = require(script.Parent.Parent.UI.WardrobeStart)

local ArenaController = {
	Name = "ArenaController",
	Deps = { "WindowManager", "UIController", "SfxController", "CameraController" },
}

local STATUS_EVERY = 10
local TOURNEY_EVERY = 30 -- s between two TourneyInfo calls while the tab is open (Config.Tourney.infoCache)

local scope = Fusion.scoped(Fusion)
local WindowManager: any
local CameraController: any
local UIController: any
local SfxController: any

-- The last ArenaStatus answer ({ scope, waiting, waiting3, busy?, pending }), nil before the first.
ArenaController.Status = scope:Value(nil :: any)
-- S128: the window's tab and mode, and whether it was opened at the Arena Master (NpcController sets it)
ArenaController.Tab = scope:Value("main")
ArenaController.Mode = scope:Value("1v1")
ArenaController.AtMaster = scope:Value(false)
local live = State.Value({ "arenaLive" })
local polling = false
-- S130: the last TourneyInfo answer ({ mode, phase, startAt, id, bracket, count, cap, overflowRating, rating, hall })
ArenaController.TourneyInfo = scope:Value(nil :: any)
-- S130: the invitation card closed without an answer (the HUD's "Show" opens it again)
ArenaController.InviteHidden = scope:Value(false)
local tourney = State.Value({ "tourney" })
local tourneyPolling = false

-- The text of an error key with its arguments (the server returns bare keys).
function ArenaController.ErrorText(key: string): string
	local args: { [string]: any }? = nil
	if key == "arena.error.level" or key == "arena.bracket.none" or key == "tourney.error.level" then
		args = { level = Arena.MIN_LEVEL }
	elseif key == "arena.surrender.early" then
		args = { s = Arena.SURRENDER.after } -- 2026-12-15 arena_mecz_wdr
	elseif key == "arena.error.penalty" then
		local value = Fusion.peek(live)
		local untilAt = if type(value) == "table" then tonumber(value.penaltyUntil) else nil
		args = { time = Time.format(if untilAt then untilAt - Workspace:GetServerTimeNow() else 0) }
	end
	return Text.now(key, args)
end

local function fail(err: any)
	Sounds.play("error")
	Toast.push(ArenaController.ErrorText(if type(err) == "string" then err else "error.internal"), "error")
end

local function call(remote: string, ...: any)
	local args = table.pack(...)
	task.spawn(function()
		local ok, err = Net.Invoke(remote, table.unpack(args, 1, args.n))
		if not ok then
			fail(err)
		end
	end)
end

function ArenaController.Open()
	WindowManager.Open("arena")
end

-- S128: from the Arena Master's dialog ("arena": the arena tab, "arenashop": the shop tab).
-- S130: "main" opens the tournament tab on Saturday's confirmation (2026-12-15 turniej_wdr: the signups run all
-- week, so not then) when the character may sign up.
function ArenaController.OpenAtMaster(tab: string)
	local t = Fusion.peek(tourney)
	local level = tonumber(State.Get({ "character", "level" })) or 0
	if tab == "main" and type(t) == "table" and t.phase == "confirm" and Tourney.bracketOf(level) ~= nil then
		tab = "tourney"
	end
	ArenaController.Tab:set(tab)
	ArenaController.AtMaster:set(true)
	WindowManager.Open("arena")
end

-- S128: buys an arena shop entry after a confirmation (name, price, the balance after, whether the item comes bound:
-- owner 2026-10-31, Data/Binding "currency" binds no stone or blessing).
function ArenaController.Buy(entry: Arena.ArenaShopEntry, name: string)
	local value = State.Get({ "character", "arena" })
	local tokens = if type(value) == "table" then tonumber(value.tokens) or 0 else 0
	local message = Text.now("arena.shop.confirm", { name = name, price = entry.price, left = tokens - entry.price })
	if entry.kind == "item" and Binding.bindsFrom(entry.id, "currency") then
		message ..= "\n" .. Text.now("arena.shop.bound")
	end
	WindowManager.ShowModal({
		Title = Text.now("arena.shop.title"),
		Message = message,
		ConfirmText = Text.now("arena.shop.buy"),
		CancelText = Text.now("common.cancel"),
		OnConfirm = function(): (boolean, string?)
			local ok, err = Net.Invoke("ArenaShopBuy", entry.key)
			if ok then
				Sounds.play("levelUp")
				Toast.push(Text.now("arena.shop.bought", { name = name }), "success")
				return true, nil
			end
			Sounds.play("error")
			return false, ArenaController.ErrorText(if type(err) == "string" then err else "error.internal")
		end,
	})
end

function ArenaController.Join(mode: string)
	call("ArenaJoin", mode)
end

-- S130: the tournament tab (the HUD panel's buttons).
function ArenaController.OpenTourney()
	ArenaController.Tab:set("tourney")
	WindowManager.Open("arena")
end

function ArenaController.RefreshTourney()
	task.spawn(function()
		local ok, data = Net.Invoke("TourneyInfo")
		if ok and type(data) == "table" then
			ArenaController.TourneyInfo:set(data)
		end
	end)
end

-- S130: sign up (true) or withdraw (false); the answer refreshes the count.
function ArenaController.TourneySign(sign: boolean)
	task.spawn(function()
		local ok, err = Net.Invoke("TourneySignup", sign)
		if ok then
			if sign then
				Sounds.play("levelUp")
			end
			ArenaController.RefreshTourney()
		else
			fail(err)
		end
	end)
end

function ArenaController.TourneyRespond(accept: boolean)
	ArenaController.InviteHidden:set(false)
	call("TourneyRespond", accept)
end

-- S130: back to the world (a tournament server) or out of the bracket; while still in it, a walkover: asks first.
function ArenaController.TourneyLeave()
	local t = Fusion.peek(tourney)
	local me = if type(t) == "table" and type(t.live) == "table" then t.live.me else nil
	local stillIn = type(me) == "table" and (me.state == "waiting" or me.state == "fighting")
	if not stillIn then
		call("TourneyLeave")
		return
	end
	WindowManager.ShowModal({
		Title = Text.now("tourney.title"),
		Message = Text.now("tourney.leaveConfirm"),
		ConfirmText = Text.now("tourney.leave"),
		CancelText = Text.now("common.cancel"),
		OnConfirm = function(): (boolean, string?)
			local ok, err = Net.Invoke("TourneyLeave")
			if ok then
				return true, nil
			end
			return false, ArenaController.ErrorText(if type(err) == "string" then err else "error.internal")
		end,
	})
end

function ArenaController.Leave()
	call("ArenaLeave")
end

function ArenaController.Respond(accept: boolean)
	call("ArenaRespond", accept)
end

function ArenaController.Spectate()
	call("ArenaSpectate")
end

-- S127: leave the arena server now (after the result). Audit 2026-12-15: this server's matches too.
function ArenaController.ReturnNow()
	call("ArenaReturnNow")
end

-- Audit 2026-12-15 (P2): back from the finished match and straight into the queue of the same mode.
function ArenaController.Again()
	call("ArenaAgain")
end

-- Audit 2026-12-15 (P4): gives the match up after a confirmation (a loss without tokens, like leaving).
function ArenaController.Surrender()
	WindowManager.ShowModal({
		Title = Text.now("arena.surrender.title"),
		Message = Text.now("arena.surrender.body"),
		ConfirmText = Text.now("arena.surrender.confirm"),
		CancelText = Text.now("common.cancel"),
		OnConfirm = function(): (boolean, string?)
			local ok, err = Net.Invoke("ArenaSurrender")
			if ok then
				return true, nil
			end
			Sounds.play("error")
			return false, ArenaController.ErrorText(if type(err) == "string" then err else "error.internal")
		end,
	})
end

function ArenaController.RefreshStatus()
	task.spawn(function()
		local ok, data = Net.Invoke("ArenaStatus")
		if ok and type(data) == "table" then
			ArenaController.Status:set(data)
		end
	end)
end

-- S130: TourneyInfo now and every TOURNEY_EVERY s while the window is open on the tournament tab.
local function pollTourney()
	ArenaController.RefreshTourney()
	if tourneyPolling then
		return
	end
	tourneyPolling = true
	task.spawn(function()
		local isOpen = WindowManager.IsOpen("arena")
		while true do
			task.wait(TOURNEY_EVERY)
			if not Fusion.peek(isOpen) or Fusion.peek(ArenaController.Tab) ~= "tourney" then
				break
			end
			ArenaController.RefreshTourney()
		end
		tourneyPolling = false
	end)
end

-- Asks for the status now and every STATUS_EVERY s while the window is open.
local function pollWhileOpen()
	ArenaController.RefreshStatus()
	if polling then
		return
	end
	polling = true
	task.spawn(function()
		local isOpen = WindowManager.IsOpen("arena")
		while true do
			task.wait(STATUS_EVERY)
			if not Fusion.peek(isOpen) then
				break
			end
			ArenaController.RefreshStatus()
		end
		polling = false
	end)
end

function ArenaController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	CameraController = registry.Get("CameraController")
	UIController = registry.Get("UIController")
	SfxController = registry.Get("SfxController")
	WindowManager.Register({
		id = "arena",
		titleKey = "window.arena.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		hotkey = Enum.KeyCode.U, -- a fallback: WindowManager follows the win_arena action
		build = function(s: any)
			pollWhileOpen()
			return ArenaWindow(s, {
				Status = ArenaController.Status,
				Join = ArenaController.Join,
				Leave = ArenaController.Leave,
				Spectate = ArenaController.Spectate,
				ErrorText = ArenaController.ErrorText,
				Tab = ArenaController.Tab,
				Mode = ArenaController.Mode,
				AtMaster = ArenaController.AtMaster,
				Buy = ArenaController.Buy,
				-- shop audit 2026-12-15: "Preview" of an arena look = the wardrobe with it tried on
				Preview = function(cosmeticId: string)
					WardrobeStart.try = cosmeticId
					WindowManager.Close("wardrobe")
					WindowManager.Open("wardrobe")
				end,
				-- S130
				Tourney = {
					Info = ArenaController.TourneyInfo,
					Sign = ArenaController.TourneySign,
					Leave = ArenaController.TourneyLeave,
					ErrorText = ArenaController.ErrorText,
				},
			})
		end,
	})
	-- UI plan package B: the offer and the tournament invitation are prompts in UI/Notify's queue (no own card)
	ArenaOffer.watch(scope, {
		Respond = ArenaController.Respond,
		Tourney = { Respond = ArenaController.TourneyRespond, Hidden = ArenaController.InviteHidden },
	})

	ArenaPanel(scope, { Leave = ArenaController.Leave, Surrender = ArenaController.Surrender }).Parent =
		UIController.GetLayer("Screens")
	-- audit 2026-12-15 (P1, P2): the "Match over" card with "Again" and "Return now"
	ArenaResult(scope, { Again = ArenaController.Again, ReturnNow = ArenaController.ReturnNow }).Parent =
		UIController.GetLayer("Screens")
	ArenaTeams(scope, {}).Parent = UIController.GetLayer("Screens") -- S128
end

function ArenaController.Start()
	-- S128: the window closed: the next opening is not at the Arena Master unless the dialog says so
	local isOpen = WindowManager.IsOpen("arena")
	scope:Observer(isOpen):onChange(function()
		if not Fusion.peek(isOpen) then
			ArenaController.AtMaster:set(false)
			ArenaController.Tab:set("main")
		elseif Fusion.peek(ArenaController.Tab) == "tourney" then
			pollTourney()
		end
	end)
	-- S130: the tournament tab asks for the signup count while it is shown
	scope:Observer(ArenaController.Tab):onChange(function()
		if Fusion.peek(ArenaController.Tab) == "tourney" and Fusion.peek(isOpen) then
			pollTourney()
		end
	end)
	-- S130: a new tournament invitation rings like a match offer and shows the card again
	local lastInvite: number? = nil
	scope:Observer(tourney):onChange(function()
		local value = Fusion.peek(tourney)
		local invite = if type(value) == "table" then value.invite else nil
		local at = if type(invite) == "table" then tonumber(invite.expiresAt) else nil
		if at and at ~= lastInvite then
			ArenaController.InviteHidden:set(false)
			SfxController.Ui("ui.quest")
		end
		lastInvite = at
	end)
	-- a new match offer rings (the quest jingle: a short, clear call)
	local lastOffer: string? = nil
	local lastRound: string? = nil
	scope:Observer(live):onChange(function()
		local value = Fusion.peek(live)
		local offer = if type(value) == "table" then value.offer else nil
		local id = if type(offer) == "table" then offer.id else nil
		if id and id ~= lastOffer then
			SfxController.Ui("ui.quest")
		end
		lastOffer = id
		-- Studio test 2026-12-14: a round we fight in begins: the windows (often this one, where the queue was joined)
		-- no longer cover the sand, and the camera turns to the opponent
		local match = if type(value) == "table" then value.match else nil
		local round = if type(match) == "table" and match.side ~= 0 then `{match.id}:{match.round}` else nil
		if round and round ~= lastRound and match.phase == "countdown" then
			WindowManager.CloseAll()
			CameraController.FaceAfterTeleport()
		end
		lastRound = round
	end)
end

return ArenaController
