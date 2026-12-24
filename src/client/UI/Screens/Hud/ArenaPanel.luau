--!strict
-- The arena on the HUD (S126, DESIGN-17 §6), from `arenaLive`:
--   * in the queue (no match): a small pill "1v1 queue · 0:42 · 3 waiting" with × to leave (44 px on a phone); owner
--     2026-10-21: the first of the HUD column (UI/HudSlots), it stood over the PvP toggle and the skill arc;
--   * in a match: a panel at the top centre with the names of the sides and the round score, "Round 2 / 3", the time
--     of the round (server clock), the match potions left and the phase. The countdown and the round results come as
--     BossAnnounce (the panel does not repeat them).
-- S127: on an arena server after the result "Returning in 8 s" with "Return now" (`arenaLive.returnAt`, ArenaReturnNow);
-- while a teleport between servers runs (`arenaLive.transfer`) a full-screen veil "Travelling to the arena…" /
-- "Returning to the world…". The global queue's pill shows the rating window instead of the number waiting.
-- S128: after the match a result line: the team result of a 3v3 match ("Team victory" / "Team defeat" / "Draw") and
-- the Arena Tokens of the match with their reason (`arenaLive.match.tokens` / `tokensReason`). The 3v3 team panel is
-- UI/Screens/Hud/ArenaTeams.
-- Owner 2026-11-10 (UI plan package A, "things covering each other"): on PC and a tablet the match panel and the return
-- panel stand at the zone map's arena place (Logic/HudZones `arenaPanel`, 172..240 at 1080p: under the target frame
-- and its effects, over the message zone; they stood at 70 and 160, over the target frame); while the return panel
-- shows, the match panel steps aside and the return panel carries the match's result. On a phone they join the stack
-- as "arena" (Logic/PhoneHud) with a header line (Hud/PanelHeader: the score and the round's time), folded by default
-- (Section.state "hudArena", Data/Folds/Hud), and the column folds them to that line while it has no room.
-- Owner 2026-11-10 ("too much text"; UI plan package A, a HUD line at most 32 characters): the pill says
-- "⌛ 1 na 1 · 0:42" (the mode's name, final UI review 2026-11-10) and its tooltip the players waiting (or the global
-- queue's rating window); the 3v3 result line reads its three keys by name (the toast and the banner of the result are
-- the message band's).
-- Package A review (owner 2026-11-10, "things covering each other"): on PC and a tablet both panels take the arena
-- place's size (68 tall; the return panel grew to 140 and its button stood in the message zone under the band, where
-- the result's toast shows): after the match the result line stands in the round line's place, and the return panel is
-- one row of short lines beside its button. The tokens' reason (which the server toasts too) is the details of the
-- result's tooltip.
-- HUD R02 kolumna (audit P1, P2): the queue pill is a plate of the column (PanelHeader.plate, Kind "arena") with the
-- arena's medallion instead of the "⌛" glyph; the phone header's score has the medallion instead of "⚔".
-- Audit arena_mecz 2026-12-15 (owner: "akceptuję wszystkie zmiany"): after the match the "Match over" card
-- (Hud/ArenaResult) carries the result, the tokens, "Again" and "Return now" on both kinds of server, so the match panel
-- steps aside for it and the return panel and the result line are gone (a tournament match has no card: its panel
-- stays with "Match over"); the round's time turns red in its last LAST_SECONDS s; from the 30th second of a round's
-- fight a 🏳 at the panel's right edge (the score and round rows' height, MinTouch wide) surrenders after a confirmation
-- (Logic/ArenaEnd); the pill's tooltip says "usually about N min" (Logic/ArenaWait) instead of the rating window.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArenaEnd = require(ReplicatedStorage.Shared.Logic.ArenaEnd)
local ArenaWait = require(ReplicatedStorage.Shared.Logic.ArenaWait)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local PanelHeader = require(script.Parent.PanelHeader)
local PhoneHud = require(ReplicatedStorage.Shared.Logic.PhoneHud)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = { Leave: () -> (), Surrender: () -> () }

local PILL_WIDTH = HudStack.ARENA_PILL
local PILL_MEDALLION = 24 -- HUD R02: the arena's medallion at the start of the queue pill
-- the match panel's rows (on a phone under the header, Hud/PanelHeader); on PC and a tablet with its paddings (6 and
-- 8) and the gap (2) as tall as the zone's arena place (tests/hudzones.spec)
local SCORE = 30
local ROUND = 22
-- audit 2026-12-15: the round's time turns red for its last LAST_SECONDS s; the surrender flag is MinTouch wide
local LAST_SECONDS = 30
local FLAG = 44

-- The queue's mode by its name ("1 na 1", as the arena window says it), never its id ("1v1"; final UI review
-- 2026-11-10, known item 2).
local function modeName(use: Fusion.Use, id: any): string
	return Text.get(use, `arena.mode.{id}`)
end

local function ArenaPanel(scope: Scope, props: Props): Instance
	local live = State.Value({ "arenaLive" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local acc = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc >= 0.5 then
				acc = 0
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)
	local match = scope:Computed(function(use): any
		local value = use(live)
		local m = if type(value) == "table" then value.match else nil
		return if type(m) == "table" then m else nil
	end)
	local queue = scope:Computed(function(use): any
		local value = use(live)
		local q = if type(value) == "table" then value.queue else nil
		return if type(q) == "table" and use(match) == nil then q else nil
	end)

	local pillHeight = scope:Computed(function(use): number
		return if use(Device.Touch) then Theme.Size.MinTouch else 36
	end)
	local queued = scope:Computed(function(use): boolean
		return use(queue) ~= nil
	end)
	-- package A review (owner 2026-11-10): on a phone a line of the stack, PhoneHud.PANEL_WIDTH wide, beside the
	-- stack's '+N' chip (at 280 it met the chip and the stack's edge, and its × went out of reach behind '+N')
	local pillWidth = scope:Computed(function(use): number
		return if use(PhoneLayout.Compact) then PhoneHud.PANEL_WIDTH else PILL_WIDTH
	end)
	local slot = HudSlots.join(
		scope,
		"arena",
		scope:Computed(function(use): HudSlots.Box
			local h = use(pillHeight)
			return { shown = use(queued), w = use(pillWidth), h = h, line = h }
		end)
	)
	local pill = scope:New("Frame")({
		Name = "ArenaQueue",
		AnchorPoint = Vector2.zero,
		Position = HudSlots.position(scope, slot),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(pillWidth), use(pillHeight))
		end),
		BackgroundTransparency = 1,
		-- package A: not while it waits behind the column's '+N' chip
		Visible = HudSlots.visible(scope, slot, queued),
		[Children] = PanelHeader.plate(scope, {
			Kind = "arena",
			Content = scope:New("Frame")({
				Name = "Row",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					PanelHeader.medallion(scope, "arena", PILL_MEDALLION, {
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(0, PanelHeader.PAD_LEFT, 0.5, 0),
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(PanelHeader.PAD_LEFT + PILL_MEDALLION + 6, 0),
						Size = UDim2.new(1, -(PanelHeader.PAD_LEFT + PILL_MEDALLION + 6 + 44), 1, 0),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local q = use(queue)
							if not q then
								return ""
							end
							local t = use(now)
							local time = Time.format(t - (tonumber(q.since) or t))
							return Text.get(
								use,
								"hud.kolumna.arenaQueue",
								{ mode = modeName(use, q.mode), time = time }
							)
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextButton")({
						Name = "Leave",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -2, 0.5, 0),
						Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
						BackgroundTransparency = 1,
						Text = "×",
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Iron.TextMuted,
						[OnEvent("Activated")] = function()
							props.Leave()
						end,
					}),
				},
			}),
		}),
	})

	Tooltip.attach(
		scope,
		pill :: GuiObject,
		scope:Computed(function(use): string
			local q = use(queue)
			if not q then
				return ""
			end
			if q.waiting == nil and tonumber(q.typical) then
				-- audit 2026-12-15 (P5): the global queue: how long it usually takes, not the rating window
				local n = ArenaWait.minutes(tonumber(q.typical) or 0)
				return Text.get(use, "arena.panel.typical", { mode = modeName(use, q.mode), n = n })
			end
			return Text.get(use, "arena.panel.waiting", { mode = modeName(use, q.mode), n = tonumber(q.waiting) or 0 })
		end)
	)

	local compact = PhoneLayout.Compact
	local open = Section.state(scope, "hudArena")
	local forced = HudSlots.forced(scope, "arena")
	local header = PanelHeader.Height(scope)
	-- a phone's panels show their rows while open (the player's choice, and room in the stack)
	local rows = scope:Computed(function(use): boolean
		return not use(compact) or (use(open) and not use(forced))
	end)
	local function toggle()
		if Fusion.peek(forced) then
			HudSlots.bring("arena")
			Section.set("hudArena", true)
			return
		end
		Section.set("hudArena", not Fusion.peek(open))
	end
	-- the round's time left (s) while it is fought, nil otherwise
	local timeLeft = scope:Computed(function(use): number?
		local m = use(match)
		local endsAt = if m then tonumber(m.endsAt) else nil
		if m and m.phase == "fight" and endsAt then
			return math.max(0, endsAt - use(now))
		end
		return nil
	end)
	local function clock(t: number): string
		local text = Time.format(t)
		-- audit 2026-12-15 (P3): the last LAST_SECONDS s in red (a round past its time is decided by % HP)
		return if t <= LAST_SECONDS then `<font color="#{Theme.Iron.Danger:ToHex()}">{text}</font>` else text
	end
	-- the phone header: the score and the round's time
	local scoreLine = scope:Computed(function(use): string
		local m = use(match)
		if not m or type(m.score) ~= "table" then
			return ""
		end
		return `{m.score[1] or 0} : {m.score[2] or 0}`
	end)
	local timeValue = scope:Computed(function(use): string
		local t = use(timeLeft)
		return if t then Time.format(t) else ""
	end)
	-- audit 2026-12-15 (P1): after the match the "Match over" card (Hud/ArenaResult) takes over
	local matchShown = scope:Computed(function(use): boolean
		local m = use(match)
		return m ~= nil and ArenaEnd.view(m) == nil
	end)
	-- audit 2026-12-15 (P4): the surrender flag, from the 30th second of a round's fight (not in a tournament match)
	local canFlag = scope:Computed(function(use): boolean
		local m = use(match)
		if not m or m.again ~= true or (tonumber(m.side) or 0) == 0 then
			return false
		end
		return ArenaEnd.canSurrender(m.phase, tonumber(m.fightAt), use(now), m.quit == true) == nil
	end)
	-- the place: the zone map's arena place on PC and a tablet; a phone's stack ("arena")
	local zone = HudSlots.at(scope, "arenaPanel")
	local zoneSize = HudSlots.sizeOf(scope, "arenaPanel")
	-- package A review (owner 2026-11-10): a box hears the player's own fold only (`open`, not `rows`): the column
	-- folds a box to its line itself, and a box built from its fold fed the column back (a Fusion loop)
	local matchSlot = HudSlots.join(
		scope,
		"arena",
		scope:Computed(function(use): HudSlots.Box
			local line = use(header)
			local h = if use(open) then line + 6 + SCORE + 2 + ROUND + 8 else line
			return { shown = use(compact) and use(matchShown), w = PhoneHud.PANEL_WIDTH, h = h, line = line }
		end)
	)
	local last = HudSlots.position(scope, matchSlot)
	local place = scope:Computed(function(use): UDim2
		return if use(compact) then use(last) else use(zone)
	end)
	local size = scope:Computed(function(use): UDim2
		if not use(compact) then
			return use(zoneSize)
		end
		local at = use(matchSlot)
		return UDim2.fromOffset(PhoneHud.PANEL_WIDTH, if at then at.bottom - at.top else use(header))
	end)
	-- the rows keep clear of the flag on both sides while it shows (the score stays centred)
	local rowSize = function(height: number)
		return scope:Computed(function(use): UDim2
			return UDim2.new(1, if use(canFlag) then -2 * FLAG else 0, 0, height)
		end)
	end

	-- R02b: the white flag is a hudicons picture ("□" until its sheet loads), no colour emoji
	local flagArt = UiArt.hudIcon("surrender")
	local flagShown = ArtIcon.Shown(scope, flagArt)
	local flag = scope:New("TextButton")({
		Name = "Surrender",
		AnchorPoint = Vector2.new(0, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.fromOffset(FLAG, SCORE + 2 + ROUND),
		BackgroundTransparency = 1,
		Visible = canFlag,
		Text = scope:Computed(function(use): string
			return if use(flagShown) or UiArtState.waiting(use, flagArt) then "" else "□"
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Body,
		TextColor3 = Theme.Iron.TextMuted,
		[OnEvent("Activated")] = function()
			props.Surrender()
		end,
		[Children] = ArtIcon.Image(scope, {
			Key = flagArt,
			Size = UDim2.fromOffset(FLAG - 4, FLAG - 4),
			Position = UDim2.fromScale(0.5, 0.5),
			AnchorPoint = Vector2.new(0.5, 0.5),
			ScaleType = Enum.ScaleType.Fit,
		}),
	})
	Tooltip.attach(scope, flag :: GuiObject, Text.T(scope, "arena.surrender.title"))

	local panel = scope:New("Frame")({
		Name = "ArenaMatch",
		Position = place,
		Size = size,
		ClipsDescendants = compact,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Visible = scope:Computed(function(use): boolean
			if not use(matchShown) then
				return false
			end
			return not use(compact) or use(matchSlot) ~= nil
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Brass.Line, Thickness = Theme.Stroke.Thin }),
			scope:New("UIPadding")({
				PaddingTop = PhoneLayout.Pick(scope, UDim.new(0, 0), UDim.new(0, 6)),
				PaddingBottom = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 12),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, 2),
			}),
			PanelHeader.new(scope, {
				LayoutOrder = 0,
				Kind = "arena", -- HUD R02 kolumna: the arena's medallion
				Title = scoreLine,
				Value = timeValue,
				Open = rows,
				OnClick = toggle,
				Visible = compact,
			}),
			-- "Aria  1 : 0  Borg" (own side first in gold); the flag stands at its right edge
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Visible = rows,
				Size = rowSize(SCORE),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local m = use(match)
					if not m or type(m.names) ~= "table" or type(m.score) ~= "table" then
						return ""
					end
					local parts = {}
					for side, names in m.names do
						local text = string.gsub(table.concat(names, ", "), "[<>&]", "")
						if side == m.side then
							text = `<font color="#{Theme.Brass.Bright:ToHex()}">{text}</font>`
						end
						parts[side] = text
					end
					local a, b = parts[1] or "", parts[2] or ""
					return `{a}   <b>{m.score[1] or 0} : {m.score[2] or 0}</b>   {b}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Iron.Text,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[Children] = { flag },
			}),
			scope:New("TextLabel")({
				LayoutOrder = 2,
				Visible = rows,
				Size = rowSize(ROUND),
				BackgroundTransparency = 1,
				RichText = true,
				Text = scope:Computed(function(use): string
					local m = use(match)
					if not m then
						return ""
					end
					local bits = {}
					if m.phase == "waiting" then
						table.insert(bits, Text.get(use, "arena.phase.waiting", { n = tonumber(m.queued) or 1 }))
					else
						if (tonumber(m.round) or 0) > 0 then
							table.insert(bits, Text.get(use, "arena.panel.round", { n = m.round, of = m.maxRounds }))
						end
						local t = use(timeLeft)
						if t then
							-- audit 2026-12-15 (issue 9): the clock says "fight" itself
							table.insert(bits, clock(t))
						else
							table.insert(bits, Text.get(use, `arena.phase.{m.phase}`))
						end
					end
					table.insert(bits, Text.get(use, "arena.panel.potions", { n = tonumber(m.potionsLeft) or 0 }))
					return table.concat(bits, "  ·  ")
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})

	-- S127: the veil of a teleport between servers
	local transfer = scope:Computed(function(use): string?
		local value = use(live)
		local t = if type(value) == "table" then value.transfer else nil
		return if type(t) == "string" then t else nil
	end)
	local veil = scope:New("Frame")({
		Name = "ArenaTransfer",
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.1,
		Active = true,
		ZIndex = 50,
		Visible = scope:Computed(function(use): boolean
			return use(transfer) ~= nil
		end),
		[Children] = {
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, -40, 0, 60),
				BackgroundTransparency = 1,
				ZIndex = 51,
				Text = scope:Computed(function(use): string
					return Text.get(
						use,
						if use(transfer) == "home" then "arena.net.returning" else "arena.net.teleporting"
					)
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Iron.Heading,
				TextWrapped = true,
			}),
		},
	})

	return scope:New("Frame")({
		Name = "ArenaHud",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = { pill, panel, veil },
	})
end

return ArenaPanel
