--!strict
-- The "Match over" card (audit arena_mecz P1 + P2, owner 2026-12-15 "akceptuję wszystkie zmiany"; mock-up
-- zespol/audyt/R01/arena_mecz/makieta_1.png): an iron card in the middle of the screen after every arena match of the
-- player, on this server and on an arena server alike, for Config.ArenaNet.returnDelay s (8):
--   * the outcome ("Victory" / "Defeat" / "Draw"), one dot per round and the score with the rival's name;
--   * the rating before -> after with its change, the tier, the way to the next tier and its bar;
--   * the Arena Tokens of the match with the day's bonus, or the reason there are none;
--   * "Again" (back and straight into the queue of the same mode: ArenaAgain; not after a tournament match) and
--     "Return now · N s" (ArenaReturnNow); the rules of both behind the (i).
-- Everything comes from the match branch `arenaLive.match` (Logic/ArenaEnd.view): the server sends no result or token
-- toasts for a match with this card (one content in one place, UI-ZASADY §1). While it shows, the message band keeps its
-- messages off it and holds what waits (UI/HudCover's middle dialog slot, as for the death screen). The middle of the
-- screen belongs to the fight, and the fight is over: the card goes with the way back.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local ArenaEnd = require(ReplicatedStorage.Shared.Logic.ArenaEnd)
local Button = require(script.Parent.Parent.Parent.Components.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local Scale = require(script.Parent.Parent.Parent.Scale)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TierCrest = require(script.Parent.Parent.Parent.Components.TierCrest)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = { Again: () -> (), ReturnNow: () -> () }

local WIDTH = 460 -- at most; a phone: 92 % of its layer
local SHARE = 0.92
local HEIGHT = 330 -- the tallest card (every row shown), for the scale on a short layer
local EDGE = 8
local PAD = 16
local TITLE = 40
local ROW = 26
local LINE = 20
local BAR = 8

local OUTCOME_KEY: { [string]: string } = { win = "arena.end.win", loss = "arena.end.loss", draw = "arena.end.draw" }

local function tierColor(id: string): Color3
	local hex = (UiPalette.league :: { [string]: string })[id]
	return if hex then Theme.readable(hex, "iron") else Theme.Iron.Text
end

local function hex(c: Color3): string
	return c:ToHex()
end

local function ArenaResult(scope: Scope, props: Props): Instance
	local live = State.Value({ "arenaLive" })
	local now = scope:Value(Workspace:GetServerTimeNow())
	local match = scope:Computed(function(use): any
		local value = use(live)
		return if type(value) == "table" then value.match else nil
	end)
	local view = scope:Computed(function(use): ArenaEnd.View?
		return ArenaEnd.view(use(match))
	end)
	local shown = scope:Computed(function(use): boolean
		return use(view) ~= nil
	end)
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			if Fusion.peek(shown) then
				now:set(Workspace:GetServerTimeNow())
			end
		end)
	)
	-- the way back: the arena server's own time (returnAt), else the match's (backAt)
	local left = scope:Computed(function(use): number
		local value = use(live)
		local m = use(match)
		local at = if type(value) == "table" then tonumber(value.returnAt) else nil
		at = at or (if type(m) == "table" then tonumber(m.backAt) else nil)
		return if at then math.max(0, math.ceil(at - use(now))) else 0
	end)
	local busy = scope:Value(false)
	local function press(fn: () -> ())
		if Fusion.peek(busy) then
			return
		end
		busy:set(true)
		fn()
		task.delay(1, function()
			busy:set(false)
		end)
	end

	local function text(props2: { [string]: any }): Instance
		local base: { [string]: any } = {
			BackgroundTransparency = 1,
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Iron.Text,
			TextTruncate = Enum.TextTruncate.AtEnd,
			RichText = true,
		}
		for k, v in props2 do
			base[k] = v
		end
		return scope:New("TextLabel")(base :: any)
	end
	local function rule(order: number, visible: Fusion.UsedAs<boolean>?): Instance
		return scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 1),
			BackgroundColor3 = Theme.Brass.Line,
			BackgroundTransparency = 0.5,
			BorderSizePixel = 0,
			Visible = visible,
		})
	end
	-- a row: a label on the left, a value on the right
	local function pair(order: number, name: Fusion.UsedAs<string>, value: Fusion.UsedAs<string>, visible: any)
		return scope:New("Frame")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, ROW),
			BackgroundTransparency = 1,
			Visible = visible,
			[Children] = {
				text({ Size = UDim2.fromScale(0.5, 1), Text = name, TextXAlignment = Enum.TextXAlignment.Left }),
				text({
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.fromScale(1, 0),
					Size = UDim2.fromScale(0.62, 1),
					Text = value,
					FontFace = Theme.Fonts.BodyBold,
					TextXAlignment = Enum.TextXAlignment.Right,
				}),
			},
		})
	end

	local rating = scope:Computed(function(use): ArenaEnd.Rating?
		local v = use(view)
		return if v then v.rating else nil
	end)
	local hasRating = scope:Computed(function(use): boolean
		return use(rating) ~= nil
	end)
	local again = scope:Computed(function(use): boolean
		local v = use(view)
		return v ~= nil and v.again
	end)

	local card = scope:New("Frame")({
		Name = "Card",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromScale(SHARE, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.04,
		ZIndex = 40,
		[Children] = {
			scope:New("UISizeConstraint")({ MaxSize = Vector2.new(WIDTH, math.huge) }),
			-- inside a short layer (a phone's ~390): the card shrinks, never under half
			scope:New("UIScale")({
				Scale = scope:Computed(function(use): number
					local size: Vector2 = use(Scale.HudSize)
					return math.clamp((size.Y - 2 * EDGE) / HEIGHT, 0.5, 1)
				end),
			}),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Brass.Frame, Thickness = 2 }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, PAD - 4),
				PaddingBottom = UDim.new(0, PAD),
				PaddingLeft = UDim.new(0, PAD + 4),
				PaddingRight = UDim.new(0, PAD + 4),
			}),
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				Padding = UDim.new(0, 8),
			}),
			-- the outcome, the (i) in the corner
			scope:New("Frame")({
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, TITLE),
				BackgroundTransparency = 1,
				[Children] = {
					text({
						Size = UDim2.new(1, -56, 1, 0),
						Position = UDim2.fromOffset(28, 0),
						Text = scope:Computed(function(use): string
							local v = use(view)
							return if v then TextCase.upper(Text.get(use, OUTCOME_KEY[v.outcome])) else ""
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Title,
						TextColor3 = scope:Computed(function(use): Color3
							local v = use(view)
							local o = if v then v.outcome else "draw"
							return if o == "win"
								then Theme.Brass.Bright
								elseif o == "loss" then Theme.Iron.Danger
								else Theme.Iron.Text
						end),
					}),
					InfoTip.new(scope, {
						Surface = "iron",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.fromScale(1, 0.5),
						Title = Text.T(scope, "arena.phase.done"),
						Text = Text.T(scope, "arena.end.info"),
					}),
				},
			}),
			-- ● ● ●  2 : 1 · Borg
			text({
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, ROW),
				Text = scope:Computed(function(use): string
					local v = use(view)
					if not v then
						return ""
					end
					local dots = {}
					for _, d in v.dots do
						local c = if d == "win"
							then Theme.Iron.Success
							elseif d == "loss" then Theme.Iron.Danger
							else Theme.Iron.TextMuted
						table.insert(dots, `<font color="#{hex(c)}">●</font>`)
					end
					local rival = string.gsub(v.rival, "[<>&]", "")
					local score = `<b>{v.mine} : {v.theirs}</b>`
					local body = if rival ~= "" then `{score} · {rival}` else score
					return if #dots > 0 then `{table.concat(dots, " ")}   {body}` else body
				end),
			}),
			rule(3),
			-- Rating 1 na 1          1200 → 1214 (+14)
			pair(
				4,
				scope:Computed(function(use): string
					local m = use(match)
					local mode = if type(m) == "table" then m.mode else "1v1"
					return Text.get(use, "arena.end.rating", { mode = Text.get(use, `arena.mode.{mode}`) })
				end),
				scope:Computed(function(use): string
					local r = use(rating)
					if not r then
						return ""
					end
					if not r.rated then
						return `{r.after}  <font color="#{hex(Theme.Iron.TextMuted)}">{Text.get(
							use,
							"arena.end.unrated"
						)}</font>`
					end
					local c = if r.delta > 0
						then Theme.Iron.Success
						elseif r.delta < 0 then Theme.Iron.Danger
						else Theme.Iron.TextMuted
					local d = if r.delta > 0 then `+{r.delta}` else tostring(r.delta)
					return `{r.before} → <font color="#{hex(c)}">{r.after} ({d})</font>`
				end),
				hasRating
			),
			-- the tier's crest, Srebro · 86 do progu Złoto
			scope:New("Frame")({
				LayoutOrder = 5,
				Size = UDim2.new(1, 0, 0, LINE),
				BackgroundTransparency = 1,
				Visible = hasRating,
				[Children] = {
					TierCrest(scope, {
						Tier = scope:Computed(function(use): string?
							local r = use(rating)
							return if r then r.tier else nil
						end),
						Height = LINE,
						ZIndex = 41,
					}) :: any,
					text({
						Position = UDim2.fromOffset(LINE + 4, 0),
						Size = UDim2.new(1, -(LINE + 4), 1, 0),
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Iron.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						Text = scope:Computed(function(use): string
							local r = use(rating)
							if not r then
								return ""
							end
							local tier = Text.get(use, `arena.tier.{r.tier}`)
							local way = if r.nextTier
								then Text.get(use, "arena.tier.next", {
									n = r.missing,
									tier = Text.get(use, `arena.tier.{r.nextTier}`),
								})
								else Text.get(use, "arena.tier.top")
							return `<font color="#{hex(tierColor(r.tier))}">{tier}</font> · {way}`
						end),
					}),
				},
			}),
			scope:New("Frame")({
				LayoutOrder = 6,
				Size = UDim2.new(1, 0, 0, BAR),
				BackgroundColor3 = Theme.Iron.Sunken,
				Visible = hasRating,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("Frame")({
						Size = scope:Computed(function(use): UDim2
							local r = use(rating)
							return UDim2.fromScale(if r then r.share else 0, 1)
						end),
						BackgroundColor3 = scope:Computed(function(use): Color3
							local r = use(rating)
							return if r then tierColor(r.tier) else Theme.Iron.Text
						end),
						[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
					}),
				},
			}),
			rule(7, hasRating),
			-- Żetony Areny                 +20 (premia dnia ×2)
			pair(
				8,
				Text.T(scope, "currency.token"),
				scope:Computed(function(use): string
					local v = use(view)
					local n = if v then v.tokens else nil
					if not v or not n then
						return ""
					end
					local c = if n > 0 then Theme.Iron.Success else Theme.Iron.TextMuted
					local out = `<font color="#{hex(c)}">+{n}</font>`
					if v.bonus then
						local bonus = Text.get(use, "arena.end.bonus", { n = v.bonus })
						out ..= `  <font color="#{hex(Theme.Brass.Bright)}" size="{Theme.TextSize.Small}">{bonus}</font>`
					end
					return out
				end),
				scope:Computed(function(use): boolean
					local v = use(view)
					return v ~= nil and v.tokens ~= nil
				end)
			),
			-- why there are none (left, the week's cap, the same opponent)
			text({
				LayoutOrder = 9,
				Size = UDim2.new(1, 0, 0, LINE),
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				Visible = scope:Computed(function(use): boolean
					local v = use(view)
					return v ~= nil and v.reason ~= nil
				end),
				Text = scope:Computed(function(use): string
					local v = use(view)
					return if v and v.reason then Text.get(use, v.reason) else ""
				end),
			}),
			-- ⚔ Again | Return now · 6 s (MinTouch tall at least: 52)
			scope:New("Frame")({
				LayoutOrder = 10,
				Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeight),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						Padding = UDim.new(0, 10),
					}),
					Button(scope, {
						Surface = "iron",
						LayoutOrder = 1,
						Size = UDim2.new(0.5, -5, 1, 0),
						Variant = "primary",
						Visible = again,
						Disabled = busy,
						Text = Text.T(scope, "arena.end.again"),
						OnClick = function()
							press(props.Again)
						end,
					}),
					Button(scope, {
						Surface = "iron",
						LayoutOrder = 2,
						Size = scope:Computed(function(use): UDim2
							return if use(again) then UDim2.new(0.5, -5, 1, 0) else UDim2.fromScale(1, 1)
						end),
						Variant = "secondary",
						Disabled = busy,
						Text = scope:Computed(function(use): string
							return Text.get(use, "arena.end.back", { s = use(left) })
						end),
						OnClick = function()
							press(props.ReturnNow)
						end,
					}),
				},
			}),
		},
	}) :: Frame

	-- the band keeps its messages off the card and holds what waits while it shows (the death screen's slot)
	scope:Observer(shown):onBind(function()
		if Fusion.peek(shown) then
			HudCover.SetDeath(card)
		else
			HudCover.ClearDeath(card)
		end
	end)
	table.insert(scope, function()
		HudCover.ClearDeath(card)
	end)

	return scope:New("Frame")({
		Name = "ArenaResult",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = shown,
		ZIndex = 40,
		[Children] = { card },
	})
end

return ArenaResult
