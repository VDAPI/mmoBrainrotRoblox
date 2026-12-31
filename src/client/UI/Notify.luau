--!strict
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"; UI plan package B): the one door of
-- every message on the client. Toasts, banners (announcements, the achievement, the zone and the area), the boss's
-- alerts, the invitations (Components/Prompt), the cards (better item, fight result, boss reward, legendary loot) and
-- the NPC's barks go into one queue (Logic/NoticeQueue) and stand where Logic/TopBand puts them: the band under the
-- target (owner question 2), a PC card in the empty bottom right corner (question 1), a phone's M zone one message at a
-- time. Only this module draws into the Toasts layer's message host (Toast.mount builds it).
--   combat: 6 s after the character's HP drops or the player attacks (TargetController, read through the check that
--   NotificationController hands over): the quiet messages wait (Logic/NoticeQueue.HOLD);
--   a window open: a message stands over it where it fits, else under its title bar (owner 2026-10-31, question UI 8);
--   the achievement's banner waits for the window to close (docs/UI-ZASADY.md §6);
--   "Szczegóły" of a card opens its full view in the same layer, closed by a tap beside it or after a while.
-- Review 2026-11-10: the band is laid out in the Toasts layer's own size (a phone's safe area, Logic/TopBand.context)
-- with the party, the arena's return panel and an open modal dialog; a full view stands over the band and under
-- Roblox's top bar; a message's frame has room for its outer stroke; an alert goes at its deadline.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local ArtIcon = require(script.Parent.Components.ArtIcon)
local Button = require(script.Parent.Components.Button)
local Device = require(script.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.HudCover)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local NoticeQueue = require(ReplicatedStorage.Shared.Logic.NoticeQueue)
local PhoneLayout = require(script.Parent.PhoneLayout)
local Scale = require(script.Parent.Scale)
local State = require(script.Parent.State)
local Text = require(script.Parent.Text)
local TextCaps = require(ReplicatedStorage.Shared.Logic.TextCaps)
local Theme = require(script.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
local TopBandState = require(script.Parent.TopBandState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type Rect = TopBand.Rect

-- What a message's look gets: its count (×N), whether it stands in a phone's M zone, a way to take it out (an answer,
-- ×) and to ask for a new layout (its height changed).
export type Live = {
	id: number,
	count: Fusion.Value<number>,
	phone: boolean,
	close: () -> (),
	relayout: () -> (),
}

export type Spec = {
	class: NoticeQueue.Class,
	text: string?, -- what it says (two pushes of the same text within 10 s merge, ×N)
	key: string?, -- the localization key (an error's identity, a world boss's banner)
	tone: string?, -- toast: info | success | warning | error; banner: legendary | mythic | worldboss | achievement ...
	seconds: number?,
	deadline: number?,
	crossServer: boolean?,
	windowWaits: boolean?,
	clear: boolean?, -- only where it covers no open window (a window's hint; with no such place it waits and drops)
	wait: number?,
	hold: (number | boolean)?,
	penalty: boolean?, -- a prompt whose silence costs something (the arena's offer): first among the prompts
	w: number?, -- its width in virtual pixels, else its kind's
	h: number?, -- its height, else its kind's
	group: string?, -- one entry for all its pushes while it lives (Logic/NoticeQueue)
	inset: number?, -- a toast: the text's line is this much narrower than the toast (its drawn "i")
	height: ((phone: boolean) -> number)?, -- its height by device (a prompt that opens 'Więcej ›')
	build: (scope: Scope, live: Live) -> Instance, -- its look, filling the place Notify gives it
	shown: (() -> ())?, -- once, when it first comes on the screen (the achievement's sound)
	gone: (() -> ())?, -- once, when it leaves (shown or not)
}

export type Handle = { id: number, close: () -> (), alive: () -> boolean }

local Notify = {}

-- Combat lasts this long after the last hit taken or blow struck.
Notify.COMBAT_SECONDS = 6
-- A small news' paddings left and right (Components/Toast's pill).
Notify.NOTE_PAD = 10 + Theme.Padding.Medium
-- The combat signal is inferred (the client has no combat flag). If it holds too much, set this false: then only the
-- other servers' banners and the better-item card wait in combat (UI plan package B).
Notify.HOLD_ALL = true

local TICK = 0.1
local FADE = 0.18
local MOVE = TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local TOAST_PAD = 10
local LINE = 5 -- a text line is its size plus this
-- Review 2026-11-10: a message's CanvasGroup is this much larger than its place on every side (a UIPadding gives the
-- look its place back): the group clips what it draws outside itself, and the frames' strokes are drawn outside.
local ROOM = 8

local scope = Fusion.scoped(Fusion)
local queue = NoticeQueue.new("pc", os.clock())
local specs: { [number]: Spec } = {}

type View = {
	scope: Scope,
	frame: Instance,
	place: Fusion.Value<UDim2>,
	size: Fusion.Value<UDim2>,
	alpha: Fusion.Value<number>,
	count: Fusion.Value<number>,
	closing: boolean,
}
local views: { [number]: View } = {}
local host: Frame? = nil
local detailsHost: Frame? = nil
local held: { [string]: number } = {}
local combatUntil = -math.huge
local attackCheck: (() -> boolean)? = nil
local wanted = false
local layerSize = scope:Value(Vector2.zero) -- the Toasts layer's root, real pixels (Notify.mount)

-- Combat signal: the character's HP drops (a hit taken).
local hp = State.Value({ "character", "hp" })
local lastHp: number? = nil
scope:Observer(hp):onChange(function()
	local value = Fusion.peek(hp)
	if type(value) == "number" then
		if lastHp and value < lastHp then
			combatUntil = os.clock() + Notify.COMBAT_SECONDS
		end
		lastHp = value
	else
		lastHp = nil
	end
end)

-- NotificationController hands over TargetController.IsAttacking (read only; a UI module cannot require it: the
-- target controller requires the toasts).
function Notify.SetAttackCheck(check: () -> boolean)
	attackCheck = check
end

function Notify.InCombat(): boolean
	return os.clock() < combatUntil
end

local function device(): NoticeQueue.Device
	if Fusion.peek(PhoneLayout.Compact) then
		return "phone"
	end
	return if Fusion.peek(Device.Touch) then "tablet" else "pc"
end

-- The text's lines at `size` in `width` (Logic/TextCaps' model), 1..3.
local function lines(text: string, size: number, width: number): number
	return math.clamp(TextCaps.lines(text, size, width), 1, 3)
end

-- A toast's or a phone line's height for `text` (the views use the same sizes).
function Notify.textHeight(text: string, width: number, phone: boolean): number
	local size = if phone then Theme.TextSize.Small else Theme.TextSize.Body
	local inner = width - 2 * (if phone then Theme.Padding.Small else Theme.Padding.Large)
	-- UI review 2: at most two lines on PC (the "i" holds the rest)
	return 2 * TOAST_PAD + math.min(lines(text, size, inner), if phone then 3 else 2) * (size + LINE)
end

-- Review 2026-11-10: a server announcement's text size, one for its height here and for its look
-- (Components/Announcement): a phone's M line at Small, a mythic drop's and a world boss's banner at Title, the others
-- at Large + 2. (Measured at Small and drawn at Body, a phone's banner lost its second line.)
function Notify.bannerTextSize(tone: string?, phone: boolean): number
	if phone then
		return Theme.TextSize.Small
	end
	return if tone == "mythic" or tone == "worldboss" then Theme.TextSize.Title else Theme.TextSize.Large + 2
end

-- An announcement's height for `text` drawn `width` wide: its frame's own `base`, or more where the text wraps (1..3
-- lines, Logic/TextCaps' model).
local function bannerHeight(text: string, tone: string?, width: number, phone: boolean, base: number): number
	local size = Notify.bannerTextSize(tone, phone)
	return math.max(base, 2 * TOAST_PAD + lines(text, size, width - 2 * Theme.Padding.Small) * (size + LINE))
end

-- An entry's width and height. Review 2026-11-10: a text is measured as wide as it is drawn (its own width, at most
-- the zone's: Logic/TopBand.slots narrows it there), so it never wraps into lines its height has no room for.
local function sizeOf(e: NoticeQueue.Entry, phone: boolean, zoneWidth: number): (number, number)
	local spec = specs[e.id]
	local w = spec and spec.w
	local h = spec and (if spec.height then spec.height(phone) else spec.h)
	local inset = spec and spec.inset or 0
	local text = e.text or ""
	local said = if e.count > 1 then `{text}  ×{e.count}` else text
	if phone then
		-- round 4: a toast is as wide as its line here too, the rest take M's width
		local own = if (e.kind == "toast" or e.kind == "note") and w then math.min(w, zoneWidth) else zoneWidth
		w = own
		if h == nil then
			if e.kind == "banner" then
				h = bannerHeight(said, e.tone, zoneWidth, true, 0)
			elseif e.kind == "toast" or e.kind == "note" or e.kind == "bark" then
				h = Notify.textHeight(text, own - inset, true)
			else
				h = Theme.Size.HudLine
			end
		end
		return w :: number, h :: number
	end
	if e.kind == "alert" then
		return w or TopBand.ALERT_W, h or HudZones.MESSAGE.alert
	elseif e.kind == "banner" then
		local big = e.tone == "mythic" or e.tone == "worldboss"
		local b = if big then TopBand.BANNER_BIG else TopBand.BANNER
		local width = w or b.w
		return width, h or bannerHeight(said, e.tone, math.min(width, zoneWidth), false, b.h)
	elseif e.kind == "prompt" then
		return w or TopBand.PROMPT.w, h or TopBand.PROMPT.h
	elseif e.kind == "card" then
		return w or HudZones.CARD_W, h or HudZones.CARDS.fight
	elseif e.kind == "bark" then
		return w or HudZones.BARK.w, h or HudZones.BARK.h
	end
	local width = w or TopBand.TOAST_WIDTH
	if e.kind == "note" and h == nil then
		-- the small news say it in Small, so most of them are one line; two at most
		local size = Theme.TextSize.Small
		local many = math.min(lines(text, size, math.min(width, zoneWidth) - inset - Notify.NOTE_PAD), 2)
		return width, if many == 1 then TopBand.NOTE.line else TopBand.NOTE.h
	end
	return width, h or Notify.textHeight(text, math.min(width, zoneWidth) - inset, false)
end

local function cardKind(e: NoticeQueue.Entry): HudZones.CardKind
	if e.class == "betterItem" then
		return "betterItem"
	elseif e.class == "bossReward" then
		return "bossReward"
	elseif e.class == "legendary" then
		return "legend"
	end
	return "fight"
end

local function toLayer(r: { left: number, top: number, right: number, bottom: number }, at: Vector2, k: number): Rect
	return {
		left = (r.left - at.X) / k,
		top = (r.top - at.Y) / k,
		right = (r.right - at.X) / k,
		bottom = (r.bottom - at.Y) / k,
	}
end

-- A window, a dialog or the death screen is open.
local function windowOpen(): boolean
	return Fusion.peek(HudCover.Open) or #Fusion.peek(HudCover.Modals) > 0 or Fusion.peek(HudCover.Dead)
end

-- Where each shown entry stands now (by id), and how many of each place got room.
local function layout(shown: { NoticeQueue.Entry }): ({ [number]: Rect }, { [string]: number })
	local out: { [number]: Rect } = {}
	local room: { [string]: number } = {}
	local root = host
	if not root then
		return out, room
	end
	local k = Fusion.peek(Scale.Value)
	local dev: NoticeQueue.Device = queue.device
	local phone = queue.device == "phone"
	local at = root.AbsolutePosition
	local windows: { TopBand.Window } = {}
	for _, r in Fusion.peek(HudCover.Rects) do
		local v = toLayer(r, at, k)
		table.insert(windows, {
			left = v.left,
			top = v.top,
			right = v.right,
			bottom = v.bottom,
			header = if phone then Theme.Size.WindowHeaderCompact else Theme.Size.WindowHeader,
		})
	end
	local keep = Fusion.peek(TopBandState.Keep)
	local modals: { Rect } = {}
	for _, r in Fusion.peek(HudCover.Modals) do
		table.insert(modals, toLayer(r, at, k))
	end
	-- final UI review 2026-11-10: the death screen's content stands like a dialog (UI/HudCover.Death)
	for _, r in Fusion.peek(HudCover.Death) do
		table.insert(modals, toLayer(r, at, k))
	end
	-- the Toasts layer's own size (a phone's safe area), its top bar and what the HUD shows (Logic/TopBand.context)
	local size = root.AbsoluteSize
	local ctx = TopBand.context({
		layerW = size.X,
		layerH = size.Y,
		scale = k,
		topBar = Fusion.peek(Scale.TopBar),
		device = dev,
		boss = type(State.Get({ "boss" })) == "table",
		arena = TopBand.arenaState(State.Get({ "arenaLive" })),
		party = Fusion.peek(PhoneLayout.Others),
		target = Fusion.peek(TopBandState.Target),
	})
	ctx.windows = windows
	ctx.keep = if keep then toLayer(keep, at, k) else nil
	ctx.modals = modals
	ctx.held = held
	local zone = TopBand.zone(ctx)
	local zoneWidth = zone.right - zone.left
	-- the band top down: the alert, the banner, the toasts (a tablet's barks too, older first), the prompt and a
	-- tablet's card; a phone: its line, then its card or prompt
	local ORDER: { [string]: number } = if phone
		then { alert = 1, banner = 1, toast = 1, note = 1, bark = 1, prompt = 2, card = 2 }
		else { alert = 1, banner = 2, toast = 3, note = 3, bark = 3, prompt = 4, card = 5 }
	-- PC's small news stand in their own column at the left; over an open window they are toasts of the band
	local covered = windowOpen()
	local notes: { NoticeQueue.Entry } = {}
	local band: { NoticeQueue.Entry } = {}
	local cardEntry: NoticeQueue.Entry? = nil
	local barkEntry: NoticeQueue.Entry? = nil
	for _, e in shown do
		if dev == "pc" and e.kind == "card" then
			cardEntry = e
		elseif dev == "pc" and e.kind == "bark" then
			barkEntry = e
		elseif NoticeQueue.place(dev, e.kind, covered) == "note" then
			table.insert(notes, e)
		else
			table.insert(band, e)
		end
	end
	table.sort(band, function(a, b)
		local oa, ob = ORDER[a.kind], ORDER[b.kind]
		if oa ~= ob then
			return oa < ob
		end
		-- UI review 2, round 3: an error stands first among the toasts
		local ea, eb = a.tone == "error", b.tone == "error"
		if ea ~= eb then
			return ea
		end
		return a.order < b.order
	end)
	ctx.card = if cardEntry then cardKind(cardEntry) else nil
	if cardEntry then
		local _, h = sizeOf(cardEntry, false, zoneWidth)
		ctx.cardH = h
	end
	ctx.bark = barkEntry ~= nil
	table.sort(notes, function(a, b)
		return a.order < b.order
	end)
	local column: { TopBand.Item } = {}
	for _, e in notes do
		local _, h = sizeOf(e, false, TopBand.NOTE.w)
		table.insert(column, { id = tostring(e.id), w = TopBand.NOTE.w, h = h })
	end
	ctx.notes = column
	-- where the band is too short for all of them, the lowest of them waits (a prompt never waits for a toast)
	local placed: TopBand.Placed
	while true do
		local items: { TopBand.Item } = {}
		for _, e in band do
			local w, h = sizeOf(e, phone, zoneWidth)
			local spec = specs[e.id]
			table.insert(items, {
				id = tostring(e.id),
				w = w,
				h = h,
				toast = e.kind == "toast" or e.kind == "note",
				clear = spec ~= nil and spec.clear == true,
			})
		end
		ctx.items = items
		placed = TopBand.slots(ctx)
		local missing = false
		for _, e in band do
			if placed.rects[tostring(e.id)] == nil then
				missing = true
			end
		end
		if not missing or #band <= 1 then
			break
		end
		local worst = 1
		for i = 2, #band do
			if NoticeQueue.before(band[worst], band[i]) then
				worst = i
			end
		end
		table.remove(band, worst)
	end
	for _, e in band do
		local r = placed.rects[tostring(e.id)]
		if r then
			out[e.id] = r
			local place = NoticeQueue.place(dev, e.kind, covered)
			room[place] = (room[place] or 0) + 1
		end
	end
	for _, e in notes do
		local r = placed.rects[tostring(e.id)]
		if r then
			out[e.id] = r
			room.note = (room.note or 0) + 1
		end
	end
	if cardEntry then
		local r = placed.card
		if r then
			out[cardEntry.id] = r
			room.card = 1
		end
	end
	if barkEntry then
		local r = placed.bark
		if r then
			out[barkEntry.id] = r
			room.bark = 1
		end
	end
	return out, room
end

local function finish(id: number)
	local spec = specs[id]
	specs[id] = nil
	if spec and spec.gone then
		task.spawn(spec.gone)
	end
end

local function hideView(id: number)
	local view = views[id]
	if not view or view.closing then
		return
	end
	view.closing = true
	views[id] = nil
	view.alpha:set(1)
	task.delay(FADE + 0.05, function()
		Fusion.doCleanup(view.scope)
	end)
end

-- A message's frame for its place `r`: ROOM larger on every side (showView pads it back).
local function udims(r: Rect): (UDim2, UDim2)
	return UDim2.fromOffset(r.left - ROOM, r.top - ROOM),
		UDim2.fromOffset(r.right - r.left + 2 * ROOM, r.bottom - r.top + 2 * ROOM)
end

local function showView(e: NoticeQueue.Entry, r: Rect)
	local spec = specs[e.id]
	local root = host
	if not spec or not root then
		return
	end
	local inner = scope:innerScope()
	local position, size = udims(r)
	local place = inner:Value(position)
	local sizeValue = inner:Value(size)
	local alpha = inner:Value(1)
	local count = inner:Value(e.count)
	local live: Live = {
		id = e.id,
		count = count,
		phone = queue.device == "phone",
		close = function()
			Notify.close(e.id)
		end,
		relayout = function()
			wanted = true
		end,
	}
	local frame = inner:New("CanvasGroup")({
		Name = `Notice{e.id}`,
		Parent = root,
		BackgroundTransparency = 1,
		Position = inner:Tween(place, MOVE),
		Size = sizeValue,
		GroupTransparency = inner:Tween(alpha, TweenInfo.new(FADE)),
		ZIndex = if e.kind == "alert" then 3 else 2,
		[Children] = {
			inner:New("UIPadding")({
				PaddingLeft = UDim.new(0, ROOM),
				PaddingRight = UDim.new(0, ROOM),
				PaddingTop = UDim.new(0, ROOM),
				PaddingBottom = UDim.new(0, ROOM),
			}),
			spec.build(inner, live),
		},
	})
	views[e.id] = {
		scope = inner,
		frame = frame,
		place = place,
		size = sizeValue,
		alpha = alpha,
		count = count,
		closing = false,
	}
	task.defer(function()
		alpha:set(0)
	end)
	local first = spec.shown
	if first then
		spec.shown = nil
		task.spawn(first)
	end
end

local function context(now: number, room: { [string]: number }?): NoticeQueue.Context
	return {
		combat = now < combatUntil,
		window = windowOpen(),
		room = room,
		-- final UI review 2026-11-10: while the death screen shows, what waits keeps its time (Logic/NoticeQueue)
		paused = Fusion.peek(HudCover.Dead) or Fusion.peek(HudCover.Scene),
		scene = Fusion.peek(HudCover.Scene) or Fusion.peek(HudCover.Film),
	}
end

local function tick()
	local now = os.clock()
	if attackCheck then
		local ok, attacking = pcall(attackCheck :: () -> boolean)
		if ok and attacking then
			combatUntil = now + Notify.COMBAT_SECONDS
		end
	end
	local dev: NoticeQueue.Device = device()
	if NoticeQueue.setDevice(queue, dev) then
		for id in views do
			hideView(id)
		end
		table.clear(held)
	end
	local shown, gone = NoticeQueue.update(queue, now, context(now))
	local rects, room = layout(shown)
	-- what has no room on the screen waits (it keeps its time): one more pass with the room the layout found
	if #shown > 0 then
		local missing = false
		for _, e in shown do
			if rects[e.id] == nil then
				missing = true
			end
		end
		if missing then
			local cap = table.clone(NoticeQueue.CAPACITY[dev])
			for place in cap do
				cap[place] = room[place] or 0
			end
			local again, more = NoticeQueue.update(queue, now, context(now, cap))
			shown = again
			for _, e in more do
				table.insert(gone, e)
			end
			rects = layout(shown)
		end
	end
	local keepIds: { [number]: boolean } = {}
	table.clear(held)
	for _, e in shown do
		local r = rects[e.id]
		if r then
			keepIds[e.id] = true
			held[tostring(e.id)] = r.top
			local view = views[e.id]
			if view then
				local position, size = udims(r)
				if Fusion.peek(view.place) ~= position then
					view.place:set(position)
				end
				if Fusion.peek(view.size) ~= size then
					view.size:set(size)
				end
				if Fusion.peek(view.count) ~= e.count then
					view.count:set(e.count)
				end
			else
				showView(e, r)
			end
		end
	end
	for id in views do
		if not keepIds[id] then
			hideView(id)
		end
	end
	for _, e in gone do
		finish(e.id)
	end
end

local function schedule()
	wanted = true
end

-- A banner's tone from its key (Logic/NoticeQueue.bannerTone), for Components/Announcement, which soft-requires this.
Notify.bannerTone = NoticeQueue.bannerTone

-- Puts a message in the queue. Returns its handle, or nil when it dropped (the same error within 10 s).
function Notify.push(spec: Spec): Handle?
	local hold = spec.hold
	if
		hold == nil
		and not Notify.HOLD_ALL
		and (spec.class == "toast" or spec.class == "note" or spec.class == "bark")
	then
		hold = false
	end
	local entry = NoticeQueue.push(queue, os.clock(), {
		class = spec.class,
		text = spec.text,
		key = spec.key,
		tone = spec.tone,
		seconds = spec.seconds,
		deadline = spec.deadline,
		crossServer = spec.crossServer,
		windowWaits = spec.windowWaits,
		wait = spec.wait,
		hold = hold,
		penalty = spec.penalty,
		group = spec.group,
	})
	if not entry then
		return nil
	end
	local id = entry.id
	if specs[id] == nil then
		specs[id] = spec
	end
	schedule()
	return {
		id = id,
		close = function()
			Notify.close(id)
		end,
		alive = function(): boolean
			return NoticeQueue.find(queue, id) ~= nil
		end,
	}
end

-- Takes a message out now (an answered prompt, an alert whose cast ended, ×).
function Notify.close(id: number)
	if NoticeQueue.remove(queue, id) then
		hideView(id)
		finish(id)
		schedule()
	end
end

-- The alert line (at most 28 characters): a boss's blow until its cast ends (Vfx/BossCastBar), the fight's countdown,
-- phases and victory (DungeonController). `color`: the blow's colour (danger: first among the alerts), else brass.
-- Review 2026-11-10: its seconds are its deadline too: an alert another one pushed off the line never comes back
-- after its moment (the countdown's "3" after "Walcz!"). Final UI review 2026-11-10 (UI-ZASADY §8: no TextScaled in
-- texts; on a phone's M line the size jumped with the text's length): one size, Title on PC (the size TextScaled drew
-- there: 28 characters fit the 640-px line) and Body on a phone, cut at the end.
-- `art` (a Logic/UiArt key): a picture before the text, `glyph` its plain stand-in (alone: a sign without a picture).
function Notify.alert(text: string, seconds: number?, color: Color3?, glyph: string?, art: string?): Handle?
	local time = seconds or NoticeQueue.SECONDS.alert
	return Notify.push({
		class = "alert",
		text = text,
		tone = if color then "danger" else nil,
		seconds = time,
		deadline = time,
		build = function(s: Scope, live: Live): Instance
			local tint = color or Theme.Brass.Bright
			local side = if live.phone then 24 else 34
			local lead = if glyph then side + 4 else 0 -- as much room on both sides: the text stays in the middle
			local parts: { Instance } = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				s:New("TextLabel")({
					Size = UDim2.new(1, -16 - 2 * lead, 1, 0),
					Position = UDim2.fromOffset(8 + lead, 0),
					BackgroundTransparency = 1,
					Text = text,
					RichText = true,
					TextSize = if live.phone then Theme.TextSize.Body else Theme.TextSize.Title,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.Display,
					TextColor3 = if color then tint:Lerp(Theme.Plain, 0.35) else tint,
					TextStrokeColor3 = Theme.Shade,
					TextStrokeTransparency = 0.2,
				}),
			}
			if glyph then
				table.insert(
					parts,
					ArtIcon(s, {
						Name = "Icon",
						Key = art,
						Glyph = glyph,
						GlyphColor = if color then tint:Lerp(Theme.Plain, 0.35) else tint,
						GlyphStroke = 0.2,
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(0, 8, 0.5, 0),
						Size = UDim2.fromOffset(side, side),
						Label = { FontFace = Theme.Fonts.Display, TextSize = side - 6 },
					})
				)
			end
			if color then
				-- a blow to dodge: on a dark plate with its telegraph's colour round it (Vfx/BossCastBar)
				table.insert(
					parts,
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thick,
						Color = color,
					})
				)
			end
			return s:New("Frame")({
				Name = "Alert",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Sunken,
				BackgroundTransparency = if color then 0.25 else 1,
				[Children] = parts,
			})
		end,
	})
end

-- A card's texts and buttons (Notify.card).
export type Card = {
	class: NoticeQueue.Class, -- bossReward | legendary | fightResult | betterItem
	title: string, -- at most 40; on PC a long one takes a second line
	art: string?, -- 2026-12-24: the picture before the title (a Logic/UiArt key) ...
	glyph: string?, -- ... and its plain stand-in
	short: string?, -- the title on a phone's one line (a boss without its epithet), else `title`
	line: string?, -- one more (at most 40)
	note: string?, -- a phone's card without a full view: one more line in its sheet (the better item's "instead of")
	accent: Color3?,
	seconds: number?,
	wait: number?, -- the longest wait for its place, else the class's (Logic/NoticeQueue.WAIT, LEGENDARY)
	details: (() -> ())?, -- 'Szczegóły': the full view (Notify.details)
	action: { text: string, run: () -> () }?, -- a second button (the better item's "Załóż")
	build: ((s: Scope, live: Live) -> Instance)?, -- its own look on PC (the better item's card with its icon)
	h: number?, -- its height on PC with its own look, else its kind's
	gone: (() -> ())?,
}

local function cardButton(s: Scope, order: number, text: string, primary: boolean, run: () -> ()): Instance
	return Button(s, {
		Surface = "iron",
		LayoutOrder = order,
		Text = text,
		Variant = if primary then "primary" else "secondary",
		Size = UDim2.fromOffset(if primary then 120 else 104, Theme.Size.MinTouch),
		TextSize = Theme.TextSize.Small,
		OnClick = run,
	})
end

local CARD_ICON = 24 -- the picture before a card's title (a phone's line: 18)
local CARD_ICON_PHONE = 18
local CARD_ICON_GAP = 6

-- The card's picture (none without `art`), at the start of its title's first line.
local function cardIcon(s: Scope, card: Card, side: number, position: UDim2): Instance?
	if not card.art then
		return nil
	end
	return ArtIcon(s, {
		Name = "Icon",
		Key = card.art,
		Glyph = card.glyph or "◆",
		GlyphColor = card.accent or Theme.Brass.Bright,
		Position = position,
		Size = UDim2.fromOffset(side, side),
		Label = { FontFace = Theme.Fonts.Display, TextSize = side - 4 },
	})
end

-- A wrapping title with the card's picture before it; without a picture the title itself. `right`: px kept free.
local function cardTitle(s: Scope, card: Card, right: number, accent: Color3): Instance
	local lead = if card.art then CARD_ICON + CARD_ICON_GAP else 0
	return s:New("Frame")({
		Name = "Head",
		LayoutOrder = 1,
		Size = UDim2.new(1, -right, 0, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(lead, 0),
				Size = UDim2.new(1, -lead, 0, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = card.title,
				RichText = true,
				TextWrapped = true,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body,
				TextColor3 = accent,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			cardIcon(s, card, CARD_ICON, UDim2.fromOffset(0, -1)) :: any,
		},
	})
end

-- A phone's sheet of a card that has no full view of its own (the better item): its title, line and note, and its
-- button.
local function cardSheet(card: Card): (Scope, () -> (), boolean) -> Instance
	return function(s: Scope, close: () -> (), sheet: boolean): Instance
		local accent = card.accent or Theme.Brass.Bright
		local function text(order: number, value: string, font: Font, size: number, color: Color3): Instance
			return s:New("TextLabel")({
				LayoutOrder = order,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = value,
				RichText = true,
				TextWrapped = true,
				FontFace = font,
				TextSize = size,
				TextColor3 = color,
				TextXAlignment = Enum.TextXAlignment.Left,
			})
		end
		local parts: { Instance } = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			s:New("UIStroke")({ Color = accent, Thickness = Theme.Stroke.Normal }),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Padding.Medium),
				PaddingBottom = UDim.new(0, Theme.Padding.Medium),
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
			}),
			s:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			cardTitle(s, card, 0, accent),
		}
		if card.line then
			table.insert(parts, text(2, card.line, Theme.Fonts.BodyBold, Theme.TextSize.Small, Theme.Iron.Text))
		end
		if card.note then
			table.insert(parts, text(3, card.note, Theme.Fonts.Body, Theme.TextSize.Small, Theme.Iron.TextMuted))
		end
		if card.action then
			local action = card.action :: { text: string, run: () -> () }
			table.insert(
				parts,
				s:New("Frame")({
					Name = "Buttons",
					LayoutOrder = 4,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							HorizontalAlignment = Enum.HorizontalAlignment.Right,
						}),
						cardButton(s, 1, action.text, true, function()
							close()
							action.run()
						end),
					},
				})
			)
		end
		return s:New("Frame")({
			Name = "CardSheet",
			AnchorPoint = if sheet then Vector2.zero else Vector2.new(0.5, 0.5),
			Position = if sheet then UDim2.new() else UDim2.fromScale(0.5, 0.5),
			Size = if sheet then UDim2.fromScale(1, 0) else UDim2.fromOffset(HudZones.CARD_W, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundColor3 = Theme.Iron.Surface,
			Active = true,
			[Children] = parts,
		})
	end
end

local CLOSE_PC = 28 -- a card's × under a mouse
local OPEN_MARK = 32 -- the drawn button at the end of a phone's line (the whole line opens on a tap)

-- The card summary: on PC the title, a line, 'Szczegóły' and × in HudZones.cardSlot (a tablet: under the toasts); on a
-- phone one line in M that opens with a tap. A card that waits too long drops (it stays in the fight log or the loot
-- log); the legendary card, the only way to the reveal, stands 20 s and waits up to ten minutes (Logic/NoticeQueue
-- .LEGENDARY).
function Notify.card(card: Card): Handle?
	local function look(s: Scope, live: Live): Instance
		local accent = card.accent or Theme.Brass.Bright
		local buttons: { Instance } = {}
		if card.details and not live.phone then
			local open = card.details :: () -> ()
			table.insert(
				buttons,
				cardButton(s, 1, Text.now("fight.details"), card.action == nil, function()
					live.close()
					open()
				end)
			)
		end
		if card.action and not live.phone then
			local action = card.action :: { text: string, run: () -> () }
			table.insert(
				buttons,
				cardButton(s, 2, action.text, true, function()
					live.close()
					action.run()
				end)
			)
		end
		local touch = Fusion.peek(Device.Touch) == true
		local close = Button(s, {
			Name = "Close",
			Surface = "iron", -- on the card's iron
			AnchorPoint = Vector2.new(1, 0),
			-- UI review 2: a mouse's × sits in the card's top corner (over its paddings), a finger's keeps its size
			Position = if touch
				then UDim2.fromScale(1, 0)
				else UDim2.new(1, Theme.Padding.Small - 2, 0, 2 - Theme.Padding.Small),
			Size = if touch
				then UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch)
				else UDim2.fromOffset(CLOSE_PC, CLOSE_PC),
			Variant = "ghost",
			Text = "×",
			TextSize = Theme.TextSize.Large,
			OnClick = live.close,
		})
		if live.phone then
			-- Review 2026-11-10: one line of M: the title over its line (Small: Caption is for capitals only) and ×.
			-- A tap on the text opens the full view, or the card's sheet with its button (the better item's "Załóż"):
			-- with its buttons on the line the text had 92 px of M's 248 on a 667 x 375 phone, with two none.
			local function open()
				live.close()
				if card.details then
					card.details()
				else
					Notify.details(cardSheet(card))
				end
			end
			local titleLead = if card.art then CARD_ICON_PHONE + CARD_ICON_GAP else 0
			-- UI review 2, round 3: a drawn button names what the tap does (it was a thin "›")
			local openText = if card.details or not card.action
				then Text.now("fight.details")
				else (card.action :: { text: string }).text
			local openW = math.ceil(TextCaps.width(openText, Theme.TextSize.Small)) + 2 * Theme.Padding.Small
			local textWidth = -(Theme.Padding.Small * 2 + Theme.Size.MinTouch + openW)
			return s:New("Frame")({
				Name = "Card",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Iron.Surface,
				Active = true,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({ Color = accent, Thickness = Theme.Stroke.Normal }),
					s:New("TextButton")({
						Name = "Open",
						Size = UDim2.new(1, -Theme.Size.MinTouch, 1, 0),
						BackgroundTransparency = 1,
						AutoButtonColor = false,
						Text = "",
						[OnEvent("Activated")] = open,
						[Children] = {
							s:New("TextLabel")({
								Name = "Title",
								Position = UDim2.fromOffset(Theme.Padding.Small + titleLead, 2),
								Size = UDim2.new(1, textWidth - titleLead, if card.line then 0.5 else 1, -2),
								BackgroundTransparency = 1,
								Text = card.short or card.title,
								RichText = true,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Small,
								TextColor3 = accent,
								TextXAlignment = Enum.TextXAlignment.Left,
								TextTruncate = Enum.TextTruncate.AtEnd,
							}),
							s:New("TextLabel")({
								Name = "Line",
								Position = UDim2.new(0, Theme.Padding.Small, 0.5, 0),
								Size = UDim2.new(1, textWidth, 0.5, -2),
								BackgroundTransparency = 1,
								Visible = card.line ~= nil,
								Text = card.line or "",
								RichText = true,
								FontFace = Theme.Fonts.BodyMedium,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Iron.Text,
								TextXAlignment = Enum.TextXAlignment.Left,
								TextTruncate = Enum.TextTruncate.AtEnd,
							}),
							cardIcon(
								s,
								card,
								CARD_ICON_PHONE,
								UDim2.new(
									0,
									Theme.Padding.Small,
									if card.line then 0.25 else 0.5,
									-CARD_ICON_PHONE / 2 + 1
								)
							) :: any,
							s:New("TextLabel")({
								Name = "Mark",
								AnchorPoint = Vector2.new(1, 0.5),
								Position = UDim2.fromScale(1, 0.5),
								Size = UDim2.fromOffset(openW, OPEN_MARK),
								-- the amber of a primary button (PC's card has the real one)
								BackgroundColor3 = Theme.Accent.Top,
								Text = openText,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Accent.Text,
								[Children] = {
									s:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
									s:New("UIStroke")({
										ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
										Color = Theme.Brass.Bright,
									}),
								},
							}),
						},
					}),
					close,
				},
			})
		end
		if card.build then
			return card.build(s, live)
		end
		return s:New("Frame")({
			Name = "Card",
			Size = UDim2.fromScale(1, 1),
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = Theme.HudAlpha,
			Active = true,
			[Children] = {
				s:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
				s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = accent,
					Thickness = Theme.Stroke.Normal,
				}),
				s:New("UIPadding")({
					PaddingTop = UDim.new(0, Theme.Padding.Small),
					PaddingBottom = UDim.new(0, Theme.Padding.Small),
					PaddingLeft = UDim.new(0, Theme.Padding.Medium),
					PaddingRight = UDim.new(0, Theme.Padding.Small),
				}),
				-- owner 2026-12-14: a long boss name goes on in a second line instead of being cut; the line under it
				-- takes the room that is left
				s:New("Frame")({
					Name = "Texts",
					Size = UDim2.new(1, 0, 1, -(if #buttons > 0 then Theme.Size.MinTouch + 6 else 0)),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 4),
						}),
						cardTitle(s, card, Theme.Size.MinTouch, accent),
						s:New("TextLabel")({
							Name = "Line",
							LayoutOrder = 2,
							Size = UDim2.fromScale(1, 0),
							BackgroundTransparency = 1,
							Text = card.line or "",
							RichText = true,
							TextWrapped = true,
							FontFace = Theme.Fonts.BodyMedium,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Iron.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextYAlignment = Enum.TextYAlignment.Top,
							TextTruncate = Enum.TextTruncate.AtEnd,
							[Children] = s:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Fill }),
						}),
					},
				}),
				s:New("Frame")({
					Name = "Buttons",
					AnchorPoint = Vector2.new(0, 1),
					Position = UDim2.fromScale(0, 1),
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							HorizontalAlignment = Enum.HorizontalAlignment.Right,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, Theme.Padding.Small),
						}),
						buttons :: any,
					},
				}),
				close,
			},
		})
	end
	local kind: HudZones.CardKind = if card.class == "betterItem"
		then "betterItem"
		elseif card.class == "bossReward" then "bossReward"
		elseif card.class == "legendary" then "legend"
		else "fight"
	-- UI review 2: a plain card is as tall as its texts and its button row, not its kind's tallest
	local plain = math.huge
	if not card.build then
		local inner = HudZones.CARD_W - Theme.Padding.Medium - Theme.Padding.Small
		local lead = if card.art then CARD_ICON + CARD_ICON_GAP else 0
		local size = Theme.TextSize
		-- a line of at most 34 characters fits the card; the width model is wider than the font
		local lineCount = if (utf8.len(card.line or "") or 99) <= 34
			then 1
			else lines(card.line or "", size.Small, inner)
		plain = 2 * Theme.Padding.Small
			+ lines(card.title, size.Body, inner - Theme.Size.MinTouch - lead) * (size.Body + LINE)
			+ (if card.line then 4 + lineCount * (size.Small + LINE) else 0)
			+ (if card.details or card.action then Theme.Size.MinTouch + 12 else 0)
	end
	return Notify.push({
		class = card.class,
		seconds = card.seconds,
		wait = card.wait,
		w = HudZones.CARD_W,
		height = function(phone: boolean): number
			return if phone then Theme.Size.HudLine else math.min(HudZones.CARDS[kind], card.h or plain)
		end,
		-- UI review 2: a touch screen's windows cover the screen, so its cards wait until they close; the "Nowe!" card
		-- waits everywhere (it is never urgent)
		windowWaits = card.class == "unlock" or Fusion.peek(Device.Touch) == true,
		build = look,
		gone = card.gone,
	})
end

local detailsScope: Scope? = nil

-- Closes the open full view of a card, if any.
function Notify.closeDetails()
	local s = detailsScope
	detailsScope = nil
	if s then
		Fusion.doCleanup(s)
	end
end

-- The veil of a full view: its colour and transparency (the legendary reveal's own, LegendReveal.backdrop).
export type Backdrop = { color: Color3, transparency: number }

-- The full view of a card ('Szczegóły'): `build(scope, close, sheet)` over a dimmed screen in the Toasts layer, closed
-- by a tap beside it or after `seconds` (default 60). One at a time. On a phone (`sheet`) it is a sheet that scrolls:
-- the view fills its width (Size 1, 0 with an automatic height) from its top. Returns the way to close it (a prompt
-- closes its sheet when it leaves the screen).
-- Review 2026-11-10: it stands over the band's messages (it opened under them) and under Roblox's top bar (its top
-- was under the bar's buttons); a phone's sheet is as tall as its view, so a tap under a short one closes it; on PC
-- the view is centred in the screen under the top bar.
function Notify.details(
	build: (s: Scope, close: () -> (), sheet: boolean) -> Instance,
	seconds: number?,
	backdrop: Backdrop?
): () -> ()
	Notify.closeDetails()
	local parent = detailsHost
	if not parent then
		return function() end
	end
	local inner = scope:innerScope()
	detailsScope = inner
	local function close()
		if detailsScope == inner then
			Notify.closeDetails()
		end
	end
	local sheet = queue.device == "phone"
	local content = build(inner, close, sheet)
	local pad = Theme.Padding.Small
	-- the top bar's bottom and the layer's height in the layer's virtual pixels
	local top = inner:Computed(function(use): number
		local k = math.max(use(Scale.Value), 1e-3)
		return use(Scale.TopBar) / k + pad
	end)
	local height = inner:Computed(function(use): number
		return use(layerSize).Y / math.max(use(Scale.Value), 1e-3)
	end)
	local body: Instance
	if sheet then
		local tall = inner:Value(0)
		if content:IsA("GuiObject") then
			local view = content :: GuiObject
			local function measure()
				tall:set(view.AbsoluteSize.Y / math.max(Fusion.peek(Scale.Value), 1e-3))
			end
			table.insert(inner, view:GetPropertyChangedSignal("AbsoluteSize"):Connect(measure))
			task.defer(measure)
		end
		body = inner:New("ScrollingFrame")({
			Name = "Sheet",
			AnchorPoint = Vector2.new(0.5, 0),
			Position = inner:Computed(function(use): UDim2
				return UDim2.new(0.5, 0, 0, use(top))
			end),
			Size = inner:Computed(function(use): UDim2
				local room = math.max(0, use(height) - use(top) - pad)
				return UDim2.new(1, -2 * pad, 0, math.min(use(tall), room))
			end),
			BackgroundTransparency = 1,
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			ScrollingDirection = Enum.ScrollingDirection.Y,
			ScrollBarThickness = 6,
			Active = true,
			[Children] = content,
		})
	else
		body = inner:New("Frame")({
			Name = "Area",
			Position = inner:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(top))
			end),
			Size = inner:Computed(function(use): UDim2
				return UDim2.new(1, 0, 1, -(use(top) + pad))
			end),
			BackgroundTransparency = 1,
			[Children] = content,
		})
	end
	inner:New("TextButton")({
		Name = "Details",
		Parent = parent,
		Size = UDim2.fromScale(1, 1),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = if backdrop then backdrop.color else Theme.Shade,
		BackgroundTransparency = if backdrop then backdrop.transparency elseif sheet then 0.2 else 0.4,
		[OnEvent("Activated")] = close,
		[Children] = body,
	})
	task.delay(seconds or 60, close)
	return close
end

local layer: Instance? = nil

-- A flash of the whole screen over everything (a legendary or mythic drop, Controllers/LootController): `color` at
-- `transparency`, fading out over `seconds`.
function Notify.flash(color: Color3, transparency: number, seconds: number)
	local parent = layer
	if not parent then
		return
	end
	local flash = Instance.new("Frame")
	flash.Name = "Flash"
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundColor3 = color
	flash.BackgroundTransparency = transparency
	flash.ZIndex = 100
	flash.Parent = parent
	TweenService:Create(flash, TweenInfo.new(seconds, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		BackgroundTransparency = 1,
	}):Play()
	task.delay(seconds + 0.1, function()
		flash:Destroy()
	end)
end

-- Builds the message host in the Toasts layer (Components/Toast.mount calls it once, from UIController).
function Notify.mount(s: Scope, parent: Instance)
	layer = parent
	-- review 2026-11-10: a full view over the band's messages (they covered a card's full view)
	detailsHost = s:New("Frame")({
		Name = "NoticeDetails",
		Parent = parent,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		ZIndex = 3,
	}) :: Frame
	local notices = s:New("Frame")({
		Name = "Notices",
		Parent = parent,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		ZIndex = 2,
	}) :: Frame
	host = notices
	local function measure()
		layerSize:set(notices.AbsoluteSize)
		schedule()
	end
	table.insert(s, notices:GetPropertyChangedSignal("AbsoluteSize"):Connect(measure))
	measure()
	local clock = 0
	table.insert(
		s,
		RunService.Heartbeat:Connect(function(dt: number)
			clock += dt
			if clock >= TICK or wanted then
				clock = 0
				wanted = false
				tick()
			end
		end)
	)
	for _, state in
		{
			Scale.VirtualSize,
			Scale.TopBar,
			HudCover.Rects,
			HudCover.Modals,
			HudCover.Death,
			TopBandState.Keep,
			TopBandState.Target,
		} :: { any }
	do
		s:Observer(state):onChange(schedule)
	end
end

return Notify
