--!strict
-- The Champion's Tournament on the HUD (S130, DESIGN-17 §8), from the runtime branch `tourney` and the level only:
--   * a world server, the signups open, level 20+: "Champion's Tournament: signups until 18:50" with "Signups" (the
--     arena window's tournament tab), or "Signed up (20–39)"; an invitation: "Tournament invitation: 97 s" with
--     "Show" (the card again); other phases: nothing;
--   * the server of a bracket (`tourney.live`): the title and the bracket, the round, the player's state (waiting,
--     the field of the match, out with the place, champion), "Bracket", and "Return to the world" (a tournament server,
--     or out of a local bracket; while still in the bracket it asks first: a walkover) with "Stay and watch" for the
--     out; after the final "Returning in 52 s".
-- PC: the right column over the quest tracker (under the world event / Blood Moon panel). Touch: the left column
-- under the portrait (under a world event panel); it leaves the match panel (top centre) and the skill buttons free.
-- Owner 2026-10-21: the column's order and places come from UI/HudSlots (Logic/HudStack), round the elements the
-- player moved. Owner 2026-11-10 (UI plan package A): the header is Hud/PanelHeader ("⚜ Champion's Tournament" and
-- one value: the bracket, the signups' close, the invitation's seconds); a click folds the panel to that line on the
-- account (Section.state "hudTourney", Data/Folds/Hud: open on PC, folded on a phone; it replaced the touch screens'
-- own fold), and the column folds it there too while it has no room (UI/HudSlots.forced).
-- 2026-12-15 turniej_wdr (owner: the audit P3-P5 accepted; signups all week, "I'm here" on Saturday): the week's
-- signups live in the timers panel (Hud/TimerPanel); this panel shows from the Saturday confirmation on:
--   * "confirm": signed, not confirmed: "Confirm by 19:55" and "I'm here" (TourneyHere);
--   * "ready": confirmed (also while the organizer works, the gap of the audit): "Present ✓ · start 20:00";
--   * "join": level 20+, not signed, the confirmation runs: "Start 20:00" and "Sign up" (a late signup counts as
--     confirmed at once);
--   * "watch": the tournament runs elsewhere: "● Live · Semifinal 80–100", "Ania × Bartek" (or the winner and the
--     score), "Watch" (TourneyWatch: a seat on the tournament server, only for its own servers) and "×" (hidden until
--     the next tournament);
--   * a spectator on a tournament server (out, champion, from the world): the field camera "1 2 3 4 ×"
--     (Controllers/TourneyWatchController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local ClockText = require(script.Parent.Parent.Parent.ClockText)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudDrag = require(script.Parent.Parent.Parent.HudDrag)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local NetCall = require(script.Parent.Parent.Parent.NetCall)
local PanelHeader = require(script.Parent.PanelHeader)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tourney = require(ReplicatedStorage.Shared.Logic.Tourney)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

export type Props = {
	OpenTab: () -> (),
	ShowInvite: () -> (),
	Leave: () -> (),
	-- 2026-12-15 turniej_wdr: Controllers/TourneyWatchController (Field, SetField)
	Camera: { Field: Fusion.Value<number?>, SetField: (field: number?) -> () }?,
}

local GOLD = Theme.Brass.Bright
local WIDTH_PC = 280
local WIDTH_TOUCH = 240
local PAD = 8
local GAP = 3
local LINE = 20
local BUTTON_PC = 34
local BUTTON_TOUCH = 44

local function TourneyPanel(scope: Scope, props: Props): Instance
	local tourney = State.Value({ "tourney" })
	local level = State.Value({ "character", "level" })
	local touch = Device.Touch
	local now = scope:Value(Clock.now())
	local staying = scope:Value(false)
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 0.5 then
				acc = 0
				now:set(Clock.now())
			end
		end)
	)

	local hiddenLive = scope:Value("") -- the tournament whose live bar the player closed
	-- the live row shown: an open final first, then an open semifinal, else the last result (rows come finals first)
	local liveRow = scope:Computed(function(use): any
		local t = use(tourney)
		local rows = if type(t) == "table" and type(t.watch) == "table" then t.watch else nil
		if rows == nil or #rows == 0 or use(hiddenLive) == t.id then
			return nil
		end
		for _, row in rows do
			if row.w == nil then
				return row
			end
		end
		return rows[1]
	end)

	-- "confirm" | "ready" | "join" | "invite" | "live" | "watch" | nil
	local kind = scope:Computed(function(use): string?
		local t = use(tourney)
		if type(t) ~= "table" then
			return nil
		end
		if type(t.live) == "table" then
			return "live"
		end
		if type(t.invite) == "table" then
			return "invite"
		end
		if t.server ~= "world" then
			return nil
		end
		if t.phase == "running" then
			return if use(liveRow) ~= nil then "watch" else nil
		end
		local signed = if type(t.signed) == "table" then t.signed else nil
		if t.phase == "confirm" then
			if signed then
				return if signed.here then "ready" else "confirm"
			end
			return if Tourney.bracketOf(tonumber(use(level)) or 0) ~= nil then "join" else nil
		elseif t.phase == "inviting" and signed and signed.here then
			return "ready"
		end
		return nil
	end)
	local shown = scope:Computed(function(use): boolean
		return use(kind) ~= nil
	end)
	local live = scope:Computed(function(use): any
		local t = use(tourney)
		return if type(t) == "table" and type(t.live) == "table" then t.live else nil
	end)
	local me = scope:Computed(function(use): any
		local l = use(live)
		return if l and type(l.me) == "table" then l.me else nil
	end)

	local function roundText(use: Use, l: any): string
		local view = l.view
		if type(view) ~= "table" or type(view.matches) ~= "table" then
			return ""
		end
		-- the earliest round with a match still to fight
		local round = view.rounds
		for _, m in view.matches do
			if m.winner == nil and m.round < round then
				round = m.round
			end
		end
		local key = Tourney.roundKey(round, view.rounds)
		if key then
			return Text.get(use, key)
		end
		return Text.get(use, "tourney.round", { r = round, total = view.rounds })
	end

	local headline = scope:Computed(function(use): string
		return `⚜ {Text.get(use, "tourney.title")}`
	end)
	-- the header's one value: the bracket on its server, the time to the end of the confirmation, the bracket of the
	-- confirmed, the invitation's seconds, the live match's range
	local value = scope:Computed(function(use): string
		local k = use(kind)
		local t = use(tourney)
		if type(t) ~= "table" then
			return ""
		end
		local startAt = tonumber(t.startAt) or 0
		if k == "live" then
			local l = use(live)
			return if l and l.range then tostring(l.range) else ""
		elseif k == "confirm" or k == "join" then
			return Time.format(math.max(0, Tourney.times(startAt).organize - use(now)))
		elseif k == "ready" then
			return Tourney.rangeOf(t.signed.bracket)
		elseif k == "invite" then
			return `{math.ceil(math.max(0, (tonumber(t.invite.expiresAt) or 0) - use(now)))} s`
		elseif k == "watch" then
			local row = use(liveRow)
			return if row then tostring(row.g) else ""
		end
		return ""
	end)
	local line1 = scope:Computed(function(use): string
		local k = use(kind)
		local t = use(tourney)
		if type(t) ~= "table" then
			return ""
		end
		local startAt = tonumber(t.startAt) or 0
		if k == "confirm" then
			return Text.get(use, "tourney.hud.confirm", { time = ClockText.hhmm(Tourney.times(startAt).organize) })
		elseif k == "ready" then
			return Text.get(use, "tourney.hud.ready", { time = ClockText.hhmm(startAt) })
		elseif k == "join" then
			return Text.get(use, "tourney.hud.join", { time = ClockText.hhmm(startAt) })
		elseif k == "watch" then
			local row = use(liveRow)
			if not row then
				return ""
			end
			return `● {Text.get(use, "tourney.hud.live", {
				round = Text.get(use, if row.r == "final" then "tourney.round.final" else "tourney.round.semi"),
			})}`
		elseif k == "invite" then
			local left = math.max(0, (tonumber(t.invite.expiresAt) or 0) - use(now))
			return Text.get(use, "tourney.hud.invite", { s = math.ceil(left) })
		elseif k == "live" then
			local l = use(live)
			local ends = tonumber(l.endsAt)
			if ends then
				return Text.get(use, "tourney.ending", { s = math.max(0, math.ceil(ends - use(now))) })
			end
			return roundText(use, l)
		end
		return ""
	end)
	local line2 = scope:Computed(function(use): string
		if use(kind) == "watch" then
			local row = use(liveRow)
			if not row then
				return ""
			end
			if row.w then
				return Text.get(use, "tourney.hud.won", { name = row.w, score = row.sc or "" })
			end
			return `{row.a} × {row.z}`
		end
		if use(kind) ~= "live" then
			return ""
		end
		local m = use(me)
		if not m then
			return ""
		end
		if m.state == "fighting" then
			return Text.get(use, "tourney.called", { field = m.field or 1 })
		elseif m.state == "waiting" then
			return Text.get(use, "tourney.waiting")
		elseif m.state == "out" then
			local key, args = Tourney.placeKey(m.place or 0)
			return Text.get(use, "tourney.out", { place = Text.get(use, key, args) })
		elseif m.state == "champion" then
			return Text.get(use, "tourney.youChampion")
		end
		return Text.get(use, "tourney.spectating")
	end)
	local isOut = scope:Computed(function(use): boolean
		local m = use(me)
		return m ~= nil and (m.state == "out" or m.state == "champion" or m.state == "spectator")
	end)
	local canLeave = scope:Computed(function(use): boolean
		local t = use(tourney)
		if use(kind) ~= "live" or type(t) ~= "table" then
			return false
		end
		if t.server == "tournament" then
			return not use(staying) or not use(isOut)
		end
		-- a local bracket: leaving = withdrawing while still in it
		return not use(isOut)
	end)
	local showStay = scope:Computed(function(use): boolean
		local t = use(tourney)
		return use(kind) == "live"
			and use(isOut)
			and not use(staying)
			and type(t) == "table"
			and t.server == "tournament"
	end)
	-- a spectator on a tournament server: the field camera (TourneyWatchController)
	local camera = props.Camera
	local showCamera = scope:Computed(function(use): boolean
		local t = use(tourney)
		return camera ~= nil
			and use(kind) == "live"
			and use(isOut)
			and type(t) == "table"
			and t.server == "tournament"
			and use(live) ~= nil
	end)
	local canWatch = scope:Computed(function(use): boolean
		local row = use(liveRow)
		return use(kind) == "watch" and row ~= nil and row.watch == true and row.w == nil
	end)
	-- folded by the player (on the account) or by the column (no room)
	local open = Section.state(scope, "hudTourney")
	local forced = HudSlots.forced(scope, "tourney")
	local folded = scope:Computed(function(use): boolean
		return not use(open) or use(forced)
	end)
	local header = PanelHeader.Height(scope)

	local buttonH = scope:Computed(function(use): number
		return if use(touch) then BUTTON_TOUCH else BUTTON_PC
	end)
	-- The panel's height open, or `shut` to the header line. Package A review (owner 2026-11-10): the column hears the
	-- player's own fold only (`open`; it folds a box to its line itself, and a box built from its fold fed the column
	-- back: a Fusion loop that left the column with an old height); what is drawn folds with the column too (`folded`).
	local function heightOf(use: Fusion.Use, shut: boolean): number
		if shut then
			return use(header)
		end
		local k = use(kind)
		local h = use(header) + PAD + LINE + GAP
		if k == "live" then
			h += LINE + GAP + use(buttonH) + GAP
			if use(showStay) then
				h += use(buttonH) + GAP
			end
			if use(showCamera) then
				h += use(buttonH) + GAP
			end
		elseif k == "watch" then
			h += LINE + GAP + use(buttonH) + GAP
		elseif k ~= "ready" then
			h += use(buttonH) + GAP
		end
		return h
	end
	local height = scope:Computed(function(use): number
		return heightOf(use, use(folded))
	end)
	-- package A review (owner 2026-11-10): on a phone a line of the stack, PhoneHud.PANEL_WIDTH wide, so it stands
	-- beside the stack's '+N' chip (wider, it went behind the chip)
	local function widthOf(use: Fusion.Use): number
		return if use(PhoneLayout.Compact) then PhoneHud.PANEL_WIDTH elseif use(touch) then WIDTH_TOUCH else WIDTH_PC
	end
	-- owner 2026-10-21: moved by its tab, scaled by its corner (UI/HudDrag); a moved panel leaves the column
	local handle = HudDrag.new(scope, "tourney", function(use)
		return widthOf(use)
	end, function(use)
		return heightOf(use, not use(open))
	end)
	-- owner 2026-10-21: the built-in place in the HUD column, round the moved elements (UI/HudSlots)
	local slot = HudSlots.join(
		scope,
		"tourney",
		scope:Computed(function(use): HudSlots.Box
			local w, h = widthOf(use), heightOf(use, not use(open))
			return {
				shown = use(shown),
				w = w,
				h = h,
				line = use(header),
				custom = HudSlots.moved(use(handle.corner), w, h, use(handle.scale)),
			}
		end)
	)

	local function label(order: number, h: number, text: any, color: any, size: number, font: Font, visible: any?)
		return scope:New("TextLabel")({
			LayoutOrder = order,
			BackgroundTransparency = 1,
			Size = UDim2.new(1, 0, 0, h),
			Text = text,
			TextColor3 = color,
			TextSize = size,
			FontFace = font,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
			Visible = visible,
		})
	end

	local function button(order: number, key: string, variant: string, visible: any, onClick: () -> ()): Instance
		return Button(scope, {
			Surface = "iron", -- S135: on a dark HUD / overlay surface
			LayoutOrder = order,
			Text = Text.T(scope, key),
			Variant = variant :: any,
			TextSize = Theme.TextSize.Small,
			Visible = visible,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(buttonH))
			end),
			OnClick = onClick,
		})
	end

	local notFolded = scope:Computed(function(use): boolean
		return not use(folded)
	end)

	local body = scope:New("Frame")({
		Name = "Body",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
			scope:New("UIPadding")({
				PaddingBottom = scope:Computed(function(use): UDim
					return UDim.new(0, if use(folded) then 0 else PAD)
				end),
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			PanelHeader.new(scope, {
				LayoutOrder = 1,
				Title = headline,
				Value = value,
				-- package A review: the open body says the sign-up time, the bracket and the invite's seconds in words;
				-- a live tourney's level band only the header says
				KeepValue = scope:Computed(function(use): boolean
					return use(kind) == "live"
				end),
				Color = GOLD,
				Open = notFolded,
				OnClick = function()
					if Fusion.peek(forced) then
						-- the column folded it: it stays open in the column before the others
						HudSlots.bring("tourney")
						Section.set("hudTourney", true)
						return
					end
					Section.set("hudTourney", not Fusion.peek(open))
				end,
			}),
			label(2, LINE, line1, Theme.Iron.Text, Theme.TextSize.Small, Theme.Fonts.BodyMedium, notFolded),
			label(
				3,
				LINE,
				line2,
				Theme.Iron.Text,
				Theme.TextSize.Small,
				Theme.Fonts.Body,
				scope:Computed(function(use): boolean
					local k = use(kind)
					return not use(folded) and (k == "live" or k == "watch")
				end)
			),
			button(
				4,
				"tourney.here",
				"primary",
				scope:Computed(function(use): boolean
					return not use(folded) and use(kind) == "confirm"
				end),
				function()
					task.spawn(NetCall.invoke, "TourneyHere")
				end
			),
			button(
				4,
				"tourney.signup",
				"primary",
				scope:Computed(function(use): boolean
					return not use(folded) and use(kind) == "join"
				end),
				function()
					task.spawn(NetCall.invoke, "TourneySignup", true)
				end
			),
			-- the live bar: "Watch" (a seat on the tournament server) and "×" (hidden until the next tournament)
			scope:New("Frame")({
				Name = "WatchRow",
				LayoutOrder = 4,
				BackgroundTransparency = 1,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(buttonH))
				end),
				Visible = scope:Computed(function(use): boolean
					return not use(folded) and use(kind) == "watch"
				end),
				[Children] = {
					Button(scope, {
						Surface = "iron",
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, -(use(buttonH) + 6), 1, 0)
						end),
						Text = Text.T(scope, "tourney.watch"),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Visible = canWatch,
						OnClick = function()
							local row = Fusion.peek(liveRow)
							if row then
								task.spawn(NetCall.invoke, "TourneyWatch", tostring(row.b))
							end
						end,
					}),
					Button(scope, {
						Surface = "iron",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(0, use(buttonH), 1, 0)
						end),
						Text = "×",
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						OnClick = function()
							local t = Fusion.peek(tourney)
							hiddenLive:set(if type(t) == "table" then tostring(t.id) else "")
						end,
					}),
				},
			}),
			button(
				5,
				"tourney.hud.show",
				"primary",
				scope:Computed(function(use): boolean
					return not use(folded) and use(kind) == "invite"
				end),
				props.ShowInvite
			),
			button(
				6,
				"tourney.bracketView",
				"secondary",
				scope:Computed(function(use): boolean
					return not use(folded) and use(kind) == "live" and not use(canLeave)
				end),
				props.OpenTab
			),
			-- the bracket and the way out side by side when both are offered
			scope:New("Frame")({
				Name = "Row",
				LayoutOrder = 7,
				BackgroundTransparency = 1,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(buttonH))
				end),
				Visible = scope:Computed(function(use): boolean
					return not use(folded) and use(canLeave)
				end),
				[Children] = {
					Button(scope, {
						Surface = "iron", -- S135: on a dark HUD / overlay surface
						Size = UDim2.new(0.5, -3, 1, 0),
						Text = Text.T(scope, "tourney.bracketView"),
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						OnClick = props.OpenTab,
					}),
					Button(scope, {
						Surface = "iron", -- S135: on a dark HUD / overlay surface
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.new(0.5, -3, 1, 0),
						Text = Text.T(scope, "tourney.leave"),
						Variant = "danger",
						TextSize = Theme.TextSize.Small,
						OnClick = props.Leave,
					}),
				},
			}),
			button(8, "tourney.stay", "secondary", showStay, function()
				staying:set(true)
			end),
			-- the field camera of a spectator: fields 1..4 and "×" (the player's own camera)
			scope:New("Frame")({
				Name = "CameraRow",
				LayoutOrder = 9,
				BackgroundTransparency = 1,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(buttonH))
				end),
				Visible = scope:Computed(function(use): boolean
					return not use(folded) and use(showCamera)
				end),
				[Children] = (function(): { any }
					local items: { any } = {
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
							Padding = UDim.new(0, 4),
						}),
					}
					local count = Arena.TOURNEY.fields + 1
					for i = 1, count do
						local field: number? = if i < count then i else nil
						table.insert(
							items,
							Button(scope, {
								Surface = "iron",
								LayoutOrder = i,
								Size = UDim2.new(1 / count, -4, 1, 0),
								Text = if field then tostring(field) else "×",
								TextSize = Theme.TextSize.Small,
								Variant = scope:Computed(function(use): any
									local chosen = if camera then use(camera.Field) else nil
									return if field ~= nil and chosen == field then "primary" else "secondary"
								end),
								OnClick = function()
									if camera then
										camera.SetField(field)
									end
								end,
							})
						)
					end
					return items
				end)(),
			}),
		},
	})
	return HudDrag.frame(scope, handle, {
		Name = "TourneyPanel",
		AnchorPoint = Vector2.zero,
		Position = HudSlots.position(scope, slot),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(widthOf(use), use(height))
		end),
		-- package A: not while it waits behind the column's '+N' chip
		Visible = HudSlots.visible(scope, slot, shown, handle.corner),
		Content = body,
	})
end

return TourneyPanel
