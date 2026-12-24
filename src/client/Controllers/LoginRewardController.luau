--!strict
-- Daily login reward, client side: the Wanderer's Calendar (powroty/logowanie 2026-12-15; S100 had a 7-day streak). The
-- server decides the field and the contents (ClaimLoginReward); the client shows account.login, the account's day
-- streak (account.dayStreak, the flame) and the UTC day of the shared clock (Util/Clock).
--   Status, Badge  the calendar today (the ☆ by the portrait, the game menu's tile "!")
--   Flame          the day streak today and its gold bonus
--   ShowCard       the entry card (Hud/EntryCard through UI/Notify, class "welcome"): today's field, its reward's icons,
--                  "Kalendarz" and "Odbierz" (one click claims; the card shows what came and goes 2.5 s later). It
--                  stands CARD_SECONDS, then folds to the ☆, which keeps its "!" until the claim. On a phone it is a
--                  line of the M zone whose tap opens a sheet with "Odbierz". EntryController decides when (after the
--                  loading screen, a cutscene and the tutorial; once per UTC day and calendar state in this session).
--   the window     "login": the 28 fields (UI/Screens/LoginReward), from the card, the ☆ or the menu tile.
-- start-R02 (audit "start_wow" P6, owner 2026-12-15: "okno nagrody dnia otwiera się samo raz, pierwszego dnia po
-- samouczku"), merged with the entry card: an account that never claimed a field gets the window itself instead of
-- the card, once (saved: account.settings.seen "loginAuto", Logic/FirstTime), at the card's moment (after the tutorial);
-- every later day it is the card.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local DayStreak = require(ReplicatedStorage.Shared.Logic.DayStreak)
local EntryCard = require(script.Parent.Parent.UI.Screens.Hud.EntryCard)
local FirstTimeState = require(script.Parent.Parent.UI.FirstTimeState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LoginReward = require(ReplicatedStorage.Shared.Logic.LoginReward)
local LoginRewardWindow = require(script.Parent.Parent.UI.Screens.LoginReward)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Notify = require(script.Parent.Parent.UI.Notify)
local QuestRewards = require(script.Parent.Parent.UI.Components.QuestRewards)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Types = require(ReplicatedStorage.Shared.Types)

type Scope = Fusion.Scope<typeof(Fusion)>

local LoginRewardController = {
	Name = "LoginRewardController",
	Deps = { "WindowManager" },
}

local WindowManager: any

local DAY_CHECK = 30 -- seconds between checks of the UTC day (the badge lights at midnight)
local CARD_ART = UiArt.hudIcon("login") -- the entry card's picture: the chest
local CARD_SECONDS = 20 -- the entry card's time on the screen, then it folds to the ☆
local DONE_SECONDS = 2.5 -- the card shows what came, then goes
local SLOT = 36

-- What the server answers a claim (LoginRewardService.Result).
export type Result = {
	day: number,
	gold: number,
	items: { Types.ItemInstance },
	mailed: boolean,
	cosmetic: string?,
	flame: number,
}
export type Flame = { count: number, pct: number }

local scope = Fusion.scoped(Fusion)
local login = State.Value({ "account", "login" })
local streak = State.Value({ "account", "dayStreak" })
local today = scope:Value(Time.dayNumber(Clock.now()))

-- The calendar today; nil before the account arrives.
LoginRewardController.Status = scope:Computed(function(use): LoginReward.Status?
	local raw = use(login)
	if raw == nil then
		return nil
	end
	return LoginReward.status(LoginReward.sanitize(raw), use(today))
end)

-- A reward waits today (the "!" on the ☆ and the menu tile).
LoginRewardController.Badge = scope:Computed(function(use): boolean
	local status = use(LoginRewardController.Status)
	return status ~= nil and status.claimable
end)

-- The account's day streak today (0 when it went out) and the flame's gold bonus.
LoginRewardController.Flame = scope:Computed(function(use): Flame
	local count = DayStreak.current(DayStreak.sanitize(use(streak)), use(today))
	return { count = count, pct = LoginReward.flamePct(count) }
end)

local busy = false

-- Claims today's field (the card and the window). Reports a refusal; returns the result on success.
function LoginRewardController.Claim(): Result?
	if busy then
		return nil
	end
	busy = true
	local ok, got = NetCall.invokeExtra("ClaimLoginReward")
	busy = false
	if not ok then
		return nil
	end
	Sounds.play("success")
	return if type(got) == "table" then got :: Result else nil
end

function LoginRewardController.Open()
	WindowManager.Open("login")
end

local shownKey: string? = nil -- "<UTC day>:<last>" of the last entry card

local function keyNow(): string
	local state = LoginReward.sanitize(State.Get({ "account", "login" }))
	return `{Time.dayNumber(Clock.now())}:{state.last}`
end

local function statusNow(): LoginReward.Status?
	local raw = State.Get({ "account", "login" })
	if raw == nil then
		return nil
	end
	return LoginReward.status(LoginReward.sanitize(raw), Time.dayNumber(Clock.now()))
end

-- Whether the entry card waits to show (a reward waits, a world server, not shown for this day and state yet).
function LoginRewardController.CardDue(): boolean
	if not ServerModeView.isWorld() then
		return false -- S127: nothing pops up on an arena server (the reward waits for the world)
	end
	local status = statusNow()
	return status ~= nil and status.claimable and shownKey ~= keyNow()
end

-- The reward row of a result: gold, the items (by kind; the chest item's rolled stats are in the backpack) and the
-- cosmetic as a chip.
local function receivedRow(s: Scope, got: Result): Instance
	local items = {}
	for _, item in got.items do
		table.insert(items, { id = item.id, n = item.n })
	end
	return QuestRewards(s, {
		Id = `logincardgot{got.day}`,
		Reward = { exp = 0, gold = got.gold, items = items, cosmetic = got.cosmetic } :: any,
		SlotSize = SLOT,
		Surface = "iron",
	})
end

-- The entry card (EntryController calls it when the screen is free). Returns the card's handle, nil when nothing
-- waits.
function LoginRewardController.ShowCard(): Notify.Handle?
	local status = statusNow()
	if not status or not status.claimable then
		return nil
	end
	shownKey = keyNow()
	if
		LoginReward.sanitize(State.Get({ "account", "login" })).last == 0
		and type(State.Get({ "account", "settings" })) == "table"
		and not FirstTimeState.Seen.has("loginAuto")
	then
		-- start-R02: the very first reward opens its window once (the goal for tomorrow); EntryController waits for
		-- it to close before the next greeting
		FirstTimeState.Seen.set("loginAuto", true)
		LoginRewardController.Open()
		return nil
	end
	local level = tonumber(State.Get({ "character", "level" })) or 1
	local class = State.Get({ "character", "class" })
	local classId = if type(class) == "string" then class else ""
	local flame = Fusion.peek(LoginRewardController.Flame)
	local contents = LoginReward.contents(status.day, level, classId, flame.pct)
	local cosmetic = LoginReward.cosmeticPlanned(status.day, status.cycle)
	local title = Text.now("login.card.title", { day = status.day, total = LoginReward.FIELDS })
	local flameLine = if flame.pct > 0 then Text.now("login.flame.line", { n = flame.count, pct = flame.pct }) else nil
	local function claimFromSheet()
		local got = LoginRewardController.Claim()
		if got then
			Toast.push(Text.now("login.card.got", { day = got.day }), "success")
		end
	end
	return Notify.card({
		class = "welcome",
		art = CARD_ART,
		title = title,
		short = Text.now("login.card.short", { day = status.day }),
		line = flameLine,
		seconds = CARD_SECONDS,
		wait = math.huge,
		action = { text = Text.now("login.claim"), run = claimFromSheet },
		build = function(s: Scope, live: Notify.Live): Instance
			local result = s:Value(nil :: Result?)
			local pending = s:Value(false)
			local rowHost = s:Computed(function(use, inner: Scope): Instance
				local got = use(result)
				if got then
					return receivedRow(inner, got)
				end
				return QuestRewards(inner, {
					Id = `logincard{status.day}`,
					Reward = { exp = 0, gold = contents.gold, items = contents.items, cosmetic = cosmetic } :: any,
					SlotSize = SLOT,
					Surface = "iron",
				})
			end)
			return EntryCard(s, {
				Title = s:Computed(function(use): string
					local got = use(result)
					return if got then Text.get(use, "login.card.done", { day = got.day }) else title
				end),
				Line = s:Computed(function(use): string
					local got = use(result)
					if got and got.mailed then
						return Text.get(use, "login.card.mailed")
					end
					if contents.chest then
						return Text.get(use, "login.card.chest")
					end
					return flameLine or Text.get(use, "login.keeps")
				end),
				Art = CARD_ART,
				LineArt = s:Computed(function(use): string?
					local got = use(result)
					if contents.chest and not (got and got.mailed) then
						return UiArt.hudIcon("gift")
					end
					return nil
				end),
				Row = rowHost :: any,
				Buttons = {
					{
						Text = Text.T(s, "login.card.calendar"),
						Visible = s:Computed(function(use): boolean
							return use(result) == nil
						end),
						OnClick = function()
							live.close()
							LoginRewardController.Open()
						end,
					},
					{
						Text = Text.T(s, "login.claim"),
						Primary = true,
						Disabled = pending,
						Visible = s:Computed(function(use): boolean
							return use(result) == nil
						end),
						OnClick = function()
							if Fusion.peek(pending) then
								return
							end
							pending:set(true)
							task.spawn(function()
								local got = LoginRewardController.Claim()
								pending:set(false)
								if not got then
									return
								end
								result:set(got)
								task.delay(DONE_SECONDS, live.close)
							end)
						end,
					},
				},
				Close = live.close,
			})
		end,
	})
end

function LoginRewardController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	WindowManager.Register({
		id = "login",
		titleKey = "window.login.title",
		size = WindowManager.Size("L"), -- HUD R02: was 860 x 520; powroty: the 28-day calendar asked 1060 x 660
		build = function(s, close)
			shownKey = keyNow() -- opened by the player: no entry card for this day any more
			return LoginRewardWindow(s, {
				Claim = LoginRewardController.Claim,
				Flame = LoginRewardController.Flame,
				Close = close,
			})
		end,
	})
end

function LoginRewardController.Start()
	task.spawn(function()
		while true do
			task.wait(DAY_CHECK)
			today:set(Time.dayNumber(Clock.now()))
		end
	end)
end

return LoginRewardController
