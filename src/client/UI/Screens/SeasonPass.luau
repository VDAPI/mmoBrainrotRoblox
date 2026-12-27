--!strict
-- Season pass window (S152b, docs/DESIGN.md §21b; key win_season, the HUD button next to the login reward, the game
-- menu, the shop's card). powroty/przepustka 2026-12-15 ("Przepustka 2.0", docs/zespol/powroty/audyt/przepustka/
-- makieta.png, Logic/WorldLayout.season):
--   Header   the season and when it ends on the left; on the right the tier in a brass ring, the bar of the tier with
--            "tier n+1 in x pts" and "640 / 1000" (after the last tier: the season stars) and an (i) with the limits.
--            A phone: one line (the season, when it ends, its (i)) and the tier over a thin bar.
--   Toolbar  the tabs Rewards | Challenges n/7 | Points, "Today: x / 1000 pts" on the right.
--   Rewards  PC: the big preview of the chosen reward on the left (track and tier, picture, name, what it is, its
--            state and the one action it has), the strip of tiers (free over premium, 7 or more columns) and the
--            folded challenges of the week under it. Touch: the list of tier rows; a tap opens the preview as a sheet
--            from the bottom. A tap on a cell chooses it for the preview and claims it when it waits.
--   Challenges  the 7 challenges of this week (bar, n/goal in a fixed right column, +300 or ✓), then the open ones
--            of the earlier weeks (they never expire before the season ends).
--   Points   the sources of points (Logic/SeasonView.shownSources), today's monster points against their limit, the
--            stars and the limits under "More".
--   Footer   the goal of the last tier (or the stars), "Unlock premium ◆ 550" with "And VIP?" and "Claim (n)".
-- After a season: its grace days ("claim until") with the same strip, or "the next season soon". Everything shown
-- comes from Logic/SeasonView over the replicated account (UI/SeasonState); the server decides every claim and the
-- purchase. Funnel `season` (S152b): "open" when the window opens, "view" on the first look at the premium track (a
-- premium cell chosen or hovered, a scroll of the strip), both only while the premium track can be bought.
-- Rows of a label and a number keep the number in a fixed right column (TextXAlignment.Right) and the label truncated
-- (owner 2026-12-15: labels left, numbers right, even).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local CurrencyIcon = require(script.Parent.Parent.Components.CurrencyIcon)
local Bar = require(script.Parent.Parent.Components.Bar)
local Button = require(script.Parent.Parent.Components.Button)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Details = require(script.Parent.Parent.Components.Details)
local Device = require(script.Parent.Parent.Device)
local DyeLook = require(script.Parent.Parent.DyeLook)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local ItemIcon = require(script.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local Net = require(ReplicatedStorage.Shared.Net)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Products = require(ReplicatedStorage.Shared.Data.Products)
local Season = require(ReplicatedStorage.Shared.Logic.Season)
local SeasonState = require(script.Parent.Parent.SeasonState)
local SeasonView = require(ReplicatedStorage.Shared.Logic.SeasonView)
local Seasons = require(ReplicatedStorage.Shared.Data.Seasons)
local ScrollFade = require(script.Parent.Parent.Components.ScrollFade)
local SectionLabel = require(script.Parent.Parent.Components.SectionLabel)
local Sounds = require(script.Parent.Parent.Sounds)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local TextCase = require(ReplicatedStorage.Shared.Logic.TextCase)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent, OnChange = Fusion.Children, Fusion.OnEvent, Fusion.OnChange

type Scope = Fusion.Scope<typeof(Fusion)>
type View = SeasonView.View
type SeasonDef = Seasons.SeasonDef
type Reward = Seasons.Reward

export type Props = {
	-- SeasonClaim (tier, "free" | "premium", season id); errors become toasts in the controller
	Claim: (tier: number, track: string, seasonId: string) -> (),
	ClaimAll: () -> (), -- SeasonClaimAll
	Buy: () -> (), -- UI/SeasonPassBuy.ask
}

type Pick = { tier: number, track: Seasons.Track }

local GAP = Theme.Padding.Small
local STRIP = WorldLayout.SEASON_STRIP
local ICON = 48 -- a phone row's picture (WorldLayout.season.icon)
local CELL_ICON = 40 -- a PC cell's picture
local BIG = 120 -- the preview's picture
local RING = 56 -- the tier ring
local NUM_COL = 96 -- the right column of numbers in a row
local PULSE_SPEED = 3 -- rad/s of the glowing frame
local LURE_GLYPH = "◎"

-- "×1,5" in Polish, "×1.5" in English (the catch-up multiplier of Data/Seasons).
local function mulText(use: Fusion.Use): string
	local text = string.format("%g", Seasons.CATCHUP.mul)
	if use(Text.Lang) == "pl" then
		text = (string.gsub(text, "%.", ","))
	end
	return `×{text}`
end

local function date(t: number): string
	local year, month, day = Time.civil(t)
	return string.format("%02d.%02d.%04d", day, month, year)
end

-- The Cloak of Luring's time: "1 h", not "1 h 0 min".
local function lureTime(use: Fusion.Use, seconds: number): string
	if seconds >= 3600 and seconds < 86400 and seconds % 3600 == 0 then
		return Text.get(use, "lure.left.hour", { h = seconds // 3600 })
	end
	return Text.get(use, Lure.timeKey(seconds))
end

-- The reward's name (a cosmetic, n items, Cloak of Luring time).
local function rewardName(use: Fusion.Use, reward: Reward): string
	if reward.kind == "cosmetic" and reward.id then
		local def = Cosmetics.get(reward.id)
		return if def then Text.get(use, def.nameKey) else reward.id
	elseif reward.kind == "item" and reward.id then
		return Text.get(use, "season.reward.item", { item = ItemText.get(use, reward.id), n = reward.n or 1 })
	end
	return Text.get(use, "season.reward.lure", { time = lureTime(use, reward.seconds or 0) })
end

-- The tooltip of a reward (iron): its name, what it is, and the state of the cell.
local function rewardTip(use: Fusion.Use, reward: Reward, def: SeasonDef, cell: string, tier: number): string
	local lines = { rewardName(use, reward) }
	if reward.kind == "cosmetic" and reward.id then
		local cos = Cosmetics.get(reward.id)
		local kind = if cos then Text.get(use, `wardrobe.kind.{cos.kind}`) else ""
		table.insert(lines, Text.get(use, "season.tip.cosmetic", { kind = kind, season = Text.get(use, def.nameKey) }))
	elseif reward.kind == "item" then
		table.insert(lines, Text.get(use, "season.tip.item"))
	else
		table.insert(lines, Text.get(use, "season.tip.lure"))
	end
	if cell == "claimable" then
		table.insert(lines, Text.get(use, "season.cell.claimHint"))
	elseif cell == "noPremium" then
		table.insert(lines, Text.get(use, "season.cell.premiumHint"))
	elseif cell == "locked" then
		table.insert(lines, Text.get(use, "season.cell.lockedHint", { tier = tier }))
	end
	return table.concat(lines, "\n")
end

-- The picture of a reward in an `ICON` square.
local function rewardIcon(scope: Scope, reward: Reward, dim: Fusion.UsedAs<number>, props: { [string]: any }): Instance
	local icon: number = props.Icon or ICON
	if reward.kind == "item" and reward.id then
		return ItemIcon(scope, {
			Def = Items.get(reward.id),
			Size = UDim2.fromOffset(icon, icon),
			Position = props.Position,
			AnchorPoint = props.AnchorPoint,
			Transparency = dim,
		})
	elseif reward.kind == "cosmetic" and reward.id then
		local def = Cosmetics.get(reward.id)
		local id = reward.id
		local key = scope:Computed(function(use): string?
			return if def then DyeLook.art(use, def) else UiArtState.cosmetic(use, id)
		end)
		return scope:New("TextLabel")({
			Position = props.Position,
			AnchorPoint = props.AnchorPoint,
			Size = UDim2.fromOffset(icon, icon),
			-- a dye in the colour it has on the worn outfit (UI/DyeLook)
			BackgroundColor3 = if not def
				then Theme.Paper.Sunken
				elseif def.dye then scope:Computed(function(use): Color3
					return Theme.tint(DyeLook.color(use, def))
				end)
				else Theme.tint(def.color),
			BackgroundTransparency = dim,
			Text = scope:Computed(function(use): string
				if not def or UiArtState.ready(use, use(key)) then
					return ""
				end
				return if def.dye and DyeLook.worn(use) then "" else def.icon
			end),
			TextScaled = true,
			FontFace = Theme.Fonts.BodyBold,
			TextColor3 = Theme.Plain,
			TextStrokeTransparency = 0.4,
			TextTransparency = dim,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIPadding")({
					PaddingTop = UDim.new(0, 6),
					PaddingBottom = UDim.new(0, 6),
					PaddingLeft = UDim.new(0, 6),
					PaddingRight = UDim.new(0, 6),
				}),
				-- S119: the cosmetic's picture on its colour once loaded
				ArtIcon.Image(scope, {
					Key = key,
					Size = UDim2.new(1, 12, 1, 12),
					Position = UDim2.fromOffset(-6, -6),
					Corner = Theme.Corner.Small,
					Transparency = dim,
				}),
			},
		})
	end
	return ArtIcon(scope, {
		Key = UiArt.shop("lure"),
		Glyph = LURE_GLYPH,
		GlyphColor = Theme.Paper.Heading,
		Transparency = dim,
		Size = UDim2.fromOffset(icon, icon),
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Label = { FontFace = Theme.Fonts.BodyBold, TextScaled = true },
	})
end

type Ctx = {
	props: Props,
	view: Fusion.UsedAs<View>,
	pulse: Fusion.Value<number>,
	pick: Fusion.Value<Pick?>,
	markView: () -> (),
	choose: (def: SeasonDef, tier: number, track: Seasons.Track) -> (),
}

-- What a phone row's state line says; a premium reward not unlocked has the padlock instead of words.
local function stateText(use: Fusion.Use, state: SeasonView.Cell): string
	if state == "claimable" then
		return Text.get(use, "season.cell.claim")
	elseif state == "claimed" then
		return Text.get(use, "season.cell.claimed")
	end
	return ""
end

-- The short kind of a reward under its picture (a cosmetic's kind, "×3", the Cloak's time).
local function shortName(use: Fusion.Use, reward: Reward): string
	if reward.kind == "cosmetic" and reward.id then
		local cos = Cosmetics.get(reward.id)
		return if cos then Text.get(use, `wardrobe.kind.{cos.kind}`) else ""
	elseif reward.kind == "item" then
		return `×{reward.n or 1}`
	end
	return lureTime(use, reward.seconds or 0)
end

-- One cell of the strip (PC: the picture over a short name, the state as the edge, a ✓ or a lock in the corner; phone
-- `wide`: the picture left, the name and the state right).
local function cell(
	scope: Scope,
	ctx: Ctx,
	def: SeasonDef,
	tier: number,
	track: Seasons.Track,
	wide: boolean,
	icon: number?
): Instance
	local iconSize = icon or (if wide then ICON else CELL_ICON)
	local reward = Season.rewardOf(def, tier, track)
	local size = if wide then UDim2.new(0.5, -GAP, 1, 0) else UDim2.fromOffset(STRIP.col, STRIP.cell)
	if not reward then
		return scope:New("Frame")({
			Name = `{track}{tier}`,
			LayoutOrder = if track == "free" then 2 else 3,
			Size = size,
			BackgroundTransparency = 1,
		})
	end
	local reward0 = reward :: Reward
	local state = scope:Computed(function(use): SeasonView.Cell
		return SeasonView.cell(use(ctx.view), tier, track)
	end)
	local chosen = scope:Computed(function(use): boolean
		local p = use(ctx.pick)
		return p ~= nil and p.tier == tier and p.track == track
	end)
	local dim = scope:Computed(function(use): number
		return if use(state) == "claimed" then 0.45 else 0
	end)
	local textLeft = iconSize + 16
	local corner: Instance = scope:New("TextLabel")({
		Name = "Corner",
		AnchorPoint = Vector2.new(1, if wide then 0.5 else 0),
		Position = if wide then UDim2.new(1, -10, 0.5, 0) else UDim2.new(1, -3, 0, 3),
		Size = UDim2.fromOffset(20, 20),
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(state) == "claimed" then Theme.Paper.Success else Theme.Paper.Sunken
		end),
		Visible = scope:Computed(function(use): boolean
			local st = use(state)
			return st == "noPremium" or (st == "claimed" and not wide)
		end),
		Text = scope:Computed(function(use): string
			return if use(state) == "claimed" then "✓" else ""
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Plain,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			-- 2026-12-24: the premium cell's padlock
			ArtIcon(scope, {
				Key = UiArt.hudIcon("st_locked"),
				Glyph = "■",
				GlyphColor = Theme.Paper.Label,
				Size = UDim2.fromScale(1, 1),
				Visible = scope:Computed(function(use): boolean
					return use(state) == "noPremium"
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Caption },
			}) :: any,
		},
	})
	local label: Instance = scope:New("TextLabel")({
		Name = "Name",
		AnchorPoint = if wide then Vector2.new(0, 0) else Vector2.new(0.5, 1),
		-- a phone row without a state line has its name in the middle of the row's height
		Position = if wide
			then scope:Computed(function(use): UDim2
				local alone = stateText(use, use(state) :: SeasonView.Cell) == ""
				return UDim2.new(0, textLeft, if alone then 0.5 else 0, if alone then -11 else 4)
			end)
			else UDim2.new(0.5, 0, 1, -4),
		Size = if wide then UDim2.new(1, -(textLeft + 34), 0, 22) else UDim2.new(1, -8, 0, 20),
		BackgroundTransparency = 1,
		Text = scope:Computed(function(use): string
			return if wide then rewardName(use, reward0) else shortName(use, reward0)
		end),
		TextTruncate = Enum.TextTruncate.AtEnd,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = if wide then Theme.TextSize.Small else Theme.TextSize.Caption,
		TextColor3 = scope:Computed(function(use): Color3
			return if use(state) == "claimed" then Theme.Paper.TextMuted else Theme.Paper.Text
		end),
		TextXAlignment = if wide then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center,
	})
	local status: Instance? = if wide
		then scope:New("TextLabel")({
			Name = "Status",
			AnchorPoint = Vector2.new(0, 1),
			Position = UDim2.new(0, textLeft, 1, -2),
			Size = UDim2.new(1, -(textLeft + 6), 0, 22),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				return stateText(use, use(state) :: SeasonView.Cell)
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(state) == "claimable" then Theme.Paper.Success else Theme.Paper.TextMuted
			end),
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		})
		else nil
	local button = scope:New("TextButton")({
		Name = `{track}{tier}`,
		LayoutOrder = if track == "free" then 2 else 3,
		Size = size,
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			local st = use(state)
			if st == "claimable" then
				return Theme.Paper.Selected
			end
			return if st == "claimed" then Theme.Paper.Sunken else Theme.Paper.Raised
		end),
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			ctx.choose(def, tier, track)
			if Fusion.peek(state) == "claimable" then
				ctx.props.Claim(tier, track, def.id)
			end
		end,
		[OnEvent("MouseEnter")] = function()
			if track == "premium" then
				ctx.markView()
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- the informative edge: green on a cell to claim, brass on the chosen one, the plain border otherwise
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = scope:Computed(function(use): Color3
					if use(state) == "claimable" then
						return Theme.Paper.Success
					end
					return if use(chosen) then Theme.Brass.Bright else Theme.Paper.Border
				end),
				Thickness = scope:Computed(function(use): number
					return if use(state) == "claimable" or use(chosen) then Theme.Stroke.Thick else Theme.Stroke.Thin
				end),
			}),
			-- the decorative glow of a cell to claim (brass, pulsing; the edge above carries the information)
			scope:New("Frame")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, 8, 1, 8),
				BackgroundTransparency = 1,
				Active = false,
				Visible = scope:Computed(function(use): boolean
					return use(state) == "claimable"
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Bright,
						Thickness = Theme.Stroke.Thick,
						Transparency = scope:Computed(function(use): number
							return 0.2 + 0.6 * use(ctx.pulse)
						end),
					}),
				},
			}),
			rewardIcon(scope, reward0, dim, {
				Position = if wide then UDim2.new(0, 8, 0.5, 0) else UDim2.new(0.5, 0, 0, 10),
				AnchorPoint = if wide then Vector2.new(0, 0.5) else Vector2.new(0.5, 0),
				Icon = iconSize,
			}),
			label,
			status :: any,
			corner,
		},
	}) :: TextButton
	Tooltip.attach(
		scope,
		button,
		scope:Computed(function(use): string
			return rewardTip(use, reward0, def, use(state), tier)
		end)
	)
	return button
end

local function tierLabel(scope: Scope, ctx: Ctx, tier: number, size: UDim2): Instance
	local current = scope:Computed(function(use): boolean
		local v: View = use(ctx.view)
		return v.tier + 1 == tier
	end)
	return scope:New("TextLabel")({
		Name = "Tier",
		LayoutOrder = 1,
		Size = size,
		BackgroundColor3 = Theme.Brass.Bright,
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(current) then 0 else 1
		end),
		Text = tostring(tier),
		FontFace = Theme.Fonts.Display,
		TextSize = Theme.TextSize.Body,
		TextColor3 = scope:Computed(function(use): Color3
			if use(current) then
				return Theme.Paper.Sunken
			end
			return if tier <= use(ctx.view).tier then Theme.Paper.Heading else Theme.Paper.TextMuted
		end),
		[Children] = { scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) },
	})
end

-- The track names on the left of the PC strip.
local function trackLabel(scope: Scope, ctx: Ctx, track: Seasons.Track, y: number): Instance
	-- the premium track's price, until it is owned
	local priced = scope:Computed(function(use): boolean
		return track ~= "free" and not use(ctx.view).state.premium
	end)
	return scope:New("Frame")({
		Name = `Track_{track}`,
		Position = UDim2.fromOffset(0, y),
		Size = UDim2.fromOffset(STRIP.side - GAP, STRIP.cell),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("TextLabel")({
				Size = UDim2.new(1, 0, 0, 24),
				Position = UDim2.fromOffset(0, STRIP.cell // 2 - 22),
				BackgroundTransparency = 1,
				Text = Text.T(scope, if track == "free" then "season.track.free" else "season.track.premium"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = if track == "free" then Theme.Paper.Heading else Theme.Brass.Bright,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			CurrencyIcon(scope, {
				Currency = "dragon",
				Position = UDim2.fromOffset(0, STRIP.cell // 2 + 3),
				Visible = priced,
			}),
			scope:New("TextLabel")({
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, if use(priced) then -22 else 0, 0, 20)
				end),
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(if use(priced) then 22 else 0, STRIP.cell // 2 + 2)
				end),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					if track == "free" then
						return Text.get(use, "season.track.freeSub")
					end
					if use(ctx.view).state.premium then
						return Text.get(use, "season.track.premiumOwned")
					end
					return Format.number(Products.seasonPass.price)
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- Scrolls `frame` so that `offset` (px along the strip) is near its start, once its size is known.
local function scrollTo(frame: ScrollingFrame, offset: number, horizontal: boolean, done: () -> (), step: number)
	task.defer(function()
		local target = math.max(0, offset - step)
		frame.CanvasPosition = if horizontal then Vector2.new(target, 0) else Vector2.new(0, target)
		task.defer(done)
	end)
end

-- PC: a column per tier (the tier, the free cell, the premium cell) next to the fixed track names.
local function strip(scope: Scope, ctx: Ctx, def: SeasonDef, focus: number): Instance
	local columns: { Instance } = {}
	for tier = 1, def.tiers do
		table.insert(
			columns,
			scope:New("Frame")({
				Name = `Tier{tier}`,
				LayoutOrder = tier,
				Size = UDim2.new(0, STRIP.col, 1, -12),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
					tierLabel(scope, ctx, tier, UDim2.new(1, 0, 0, STRIP.tierRow)),
					cell(scope, ctx, def, tier, "free", false),
					cell(scope, ctx, def, tier, "premium", false),
				},
			})
		)
	end
	local ready = false
	local frame = scope:New("ScrollingFrame")({
		Name = "Strip",
		Position = UDim2.fromOffset(STRIP.side, 0),
		Size = UDim2.new(1, -STRIP.side, 1, 0),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 8,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		ScrollingDirection = Enum.ScrollingDirection.X,
		-- explicit (not AutomaticCanvasSize): scrollTo runs before the first layout pass and would be clamped to 0
		CanvasSize = UDim2.fromOffset(def.tiers * (STRIP.col + GAP) + 4, 0),
		[OnChange("CanvasPosition")] = function()
			if ready then
				ctx.markView()
			end
		end,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 4), PaddingTop = UDim.new(0, 4) }),
			columns :: any,
		},
	}) :: ScrollingFrame
	scrollTo(frame, (focus - 1) * (STRIP.col + GAP), true, function()
		ready = true
	end, 2 * (STRIP.col + GAP))
	return scope:New("Frame")({
		Name = "Tracks",
		Size = UDim2.new(1, 0, 0, WorldLayout.seasonStrip()),
		BackgroundTransparency = 1,
		[Children] = {
			trackLabel(scope, ctx, "free", 4 + STRIP.tierRow + 6),
			trackLabel(scope, ctx, "premium", 4 + STRIP.tierRow + 6 + STRIP.cell + 6),
			frame,
		},
	})
end

-- Phone and tablet: a row per tier (the tier, the free cell, the premium cell) under a header row.
local function list(scope: Scope, ctx: Ctx, def: SeasonDef, focus: number, layout: WorldLayout.Season): Instance
	local rowHeight, tierCol = layout.row, layout.tierCol
	local rows: { Instance } = {}
	for tier = 1, def.tiers do
		table.insert(
			rows,
			scope:New("Frame")({
				Name = `Tier{tier}`,
				LayoutOrder = tier,
				Size = UDim2.new(1, 0, 0, rowHeight),
				BackgroundTransparency = 1,
				[Children] = {
					tierLabel(scope, ctx, tier, UDim2.new(0, tierCol - 8, 1, 0)),
					scope:New("Frame")({
						Name = "Cells",
						Position = UDim2.fromOffset(tierCol, 0),
						Size = UDim2.new(1, -tierCol, 1, 0),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, GAP),
							}),
							cell(scope, ctx, def, tier, "free", true, layout.icon),
							cell(scope, ctx, def, tier, "premium", true, layout.icon),
						},
					}),
				},
			})
		)
	end
	local function head(track: Seasons.Track, right: boolean): Instance
		return scope:New("TextLabel")({
			AnchorPoint = if right then Vector2.new(1, 0) else Vector2.new(0, 0),
			Position = if right then UDim2.fromScale(1, 0) else UDim2.fromOffset(tierCol, 0),
			Size = UDim2.new(0.5, -(tierCol // 2 + GAP), 1, 0),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				if track == "free" then
					return Text.get(use, "season.track.free")
				end
				local owned = use(ctx.view).state.premium
				return Text.get(use, if owned then "season.track.premiumOwned" else "season.track.premium")
			end),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = if track == "free" then Theme.Paper.Heading else Theme.Brass.Bright,
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	end
	local heads = scope:New("Frame")({
		Name = "Heads",
		Size = UDim2.new(1, -12, 0, layout.heads),
		BackgroundTransparency = 1,
		[Children] = { head("free", false), head("premium", true) },
	})
	local ready = false
	local frame = scope:New("ScrollingFrame")({
		Name = "List",
		Position = UDim2.fromOffset(0, layout.heads + 4),
		Size = UDim2.new(1, 0, 1, -(layout.heads + 4)),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		CanvasSize = UDim2.fromOffset(0, def.tiers * (rowHeight + GAP) + 4), -- explicit, as in strip()
		[OnChange("CanvasPosition")] = function()
			if ready then
				ctx.markView()
			end
		end,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingTop = UDim.new(0, 4),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
			}),
			rows :: any,
		},
	}) :: ScrollingFrame
	scrollTo(frame, (focus - 1) * (rowHeight + GAP), false, function()
		ready = true
	end, rowHeight)
	return scope:New("Frame")({
		Name = "Tracks",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			heads,
			frame,
			ScrollFade(scope, frame, {
				Color = Theme.Paper.Surface,
				Position = UDim2.fromScale(0, 1),
				Width = UDim.new(1, -10),
			}),
		},
	})
end

-- What a reward is, one line (a cosmetic's kind for every class, bound stones, the Cloak's comfort).
local function kindLine(use: Fusion.Use, reward: Reward): string
	if reward.kind == "cosmetic" and reward.id then
		local cos = Cosmetics.get(reward.id)
		local kind = if cos then Text.get(use, `wardrobe.kind.{cos.kind}`) else ""
		return Text.get(use, "season.preview.cosmetic", { kind = kind })
	elseif reward.kind == "item" then
		return Text.get(use, "season.tip.item")
	end
	return Text.get(use, "season.tip.lure")
end

-- The state line of the chosen reward.
local function previewState(use: Fusion.Use, v: View, pick: Pick): (string, Color3)
	local st = SeasonView.cell(v, pick.tier, pick.track)
	if st == "claimable" then
		return Text.get(use, "season.preview.claimable"), Theme.Paper.Success
	elseif st == "claimed" then
		return Text.get(use, "season.cell.claimed"), Theme.Paper.TextMuted
	elseif st == "noPremium" then
		return Text.get(use, "season.cell.premiumHint"), Theme.Brass.Bright
	elseif st == "locked" then
		return Text.get(use, "season.preview.locked", { n = pick.tier - v.tier }), Theme.Paper.TextMuted
	end
	return "", Theme.Paper.TextMuted
end

-- The big preview of the chosen reward (PC: the left panel; touch: the sheet from the bottom with its ×).
local function preview(scope: Scope, ctx: Ctx, sheet: boolean): Instance
	local content = scope:Computed(function(use, s: Scope): Instance?
		local v = use(ctx.view)
		local def = v.def
		local pick = use(ctx.pick)
		if not def or not pick then
			return nil
		end
		local p = pick :: Pick
		local reward = Season.rewardOf(def, p.tier, p.track)
		if not reward then
			return nil
		end
		local r = reward :: Reward
		local st = SeasonView.cell(v, p.tier, p.track)
		local state, stateColor = previewState(use, v, p)
		local big = if sheet then 72 else BIG
		local canBuy = st == "noPremium" and SeasonView.canBuy(v, SeasonState.now())
		return s:New("Frame")({
			Name = "Content",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					HorizontalAlignment = Enum.HorizontalAlignment.Center,
					Padding = UDim.new(0, 6),
				}),
				s:New("UIPadding")({
					PaddingTop = UDim.new(0, 12),
					PaddingLeft = UDim.new(0, 10),
					PaddingRight = UDim.new(0, 10),
				}),
				s:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 20),
					BackgroundTransparency = 1,
					Text = TextCase.upper(Text.get(use, `season.preview.{p.track}`, { tier = p.tier })),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = if p.track == "premium" then Theme.Brass.Bright else Theme.Paper.TextMuted,
					TextTruncate = Enum.TextTruncate.AtEnd,
				}),
				s:New("Frame")({
					LayoutOrder = 2,
					Size = UDim2.fromOffset(big + 16, big + 16),
					BackgroundColor3 = Theme.Paper.Sunken,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }), -- the pictures are square
						s:New("UIStroke")({
							Color = if p.track == "premium" then Theme.Brass.Bright else Theme.Paper.Border,
							Thickness = Theme.Stroke.Thick,
						}),
						rewardIcon(s, r, if st == "claimed" then 0.45 else 0, {
							Position = UDim2.fromScale(0.5, 0.5),
							AnchorPoint = Vector2.new(0.5, 0.5),
							Icon = big,
						}),
					},
				}),
				s:New("TextLabel")({
					LayoutOrder = 3,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = rewardName(use, r),
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Heading,
				}),
				s:New("TextLabel")({
					LayoutOrder = 4,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = kindLine(use, r),
					TextWrapped = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
				}),
				s:New("TextLabel")({
					LayoutOrder = 5,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = state,
					TextWrapped = true,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Small,
					TextColor3 = stateColor,
				}),
				Button(s, {
					Name = "Action",
					LayoutOrder = 6,
					Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch), -- the whole 240: the label and its price
					Variant = if st == "claimable" then "primary" else "secondary",
					TextSize = Theme.TextSize.Small,
					Text = Text.get(use, if st == "claimable" then "season.cell.claim" else "season.unlock"),
					Price = if st == "claimable" then nil else Format.number(Products.seasonPass.price),
					PriceCurrency = "dragon",
					-- on PC the footer sells the pass
					Visible = st == "claimable" or (sheet and canBuy),
					OnClick = function()
						if st == "claimable" then
							ctx.props.Claim(p.tier, p.track, def.id)
						else
							ctx.props.Buy()
						end
					end,
				}),
			},
		})
	end)
	local close: Instance? = if sheet
		then Button(scope, {
			Name = "Close",
			AnchorPoint = Vector2.new(1, 0),
			Position = UDim2.new(1, -6, 0, 6),
			Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
			Variant = "danger",
			Text = "×",
			OnClick = function()
				ctx.pick:set(nil)
			end,
		})
		else nil
	return scope:New("Frame")({
		Name = if sheet then "PreviewSheet" else "Preview",
		AnchorPoint = if sheet then Vector2.new(0, 1) else Vector2.new(0, 0),
		Position = if sheet then UDim2.fromScale(0, 1) else UDim2.fromOffset(0, 0),
		Size = if sheet then UDim2.new(1, 0, 0, 300) else UDim2.fromScale(1, 1),
		BackgroundColor3 = Theme.Paper.Surface,
		ZIndex = if sheet then 5 else 1,
		Visible = if sheet
			then scope:Computed(function(use): boolean
				return use(ctx.pick) ~= nil
			end)
			else true,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
			content :: any,
			close :: any,
		},
	})
end

-- One challenge (its name, the bar, n/goal in the right column, +300 or ✓). `rowOf` gives its live row.
local function challengeRow(
	scope: Scope,
	order: number,
	c: Seasons.Challenge,
	rowOf: (use: Fusion.Use) -> Season.ChallengeRow?,
	weekLabel: number?,
	visible: Fusion.UsedAs<boolean>?
): Instance
	local n = scope:Computed(function(use): number
		local r = rowOf(use)
		return if r then r.n else 0
	end)
	local done = scope:Computed(function(use): boolean
		return use(n) >= c.goal
	end)
	return scope:New("Frame")({
		Name = c.id,
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 32),
		BackgroundTransparency = 1,
		Visible = visible,
		[Children] = {
			scope:New("TextLabel")({
				Name = "Label",
				Size = UDim2.new(0.5, -GAP, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local name = Text.get(use, `season.ch.{c.id}`, { n = Format.number(c.goal) })
					return if weekLabel
						then Text.get(use, "season.ch.week", { week = weekLabel, name = name })
						else name
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(done) then Theme.Paper.TextMuted else Theme.Paper.Text
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			Bar(scope, {
				Name = "Bar",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(0.5, -(2 * NUM_COL + GAP), 0, 10),
				Value = n,
				Max = c.goal,
				Color = scope:Computed(function(use): Color3
					return if use(done) then Theme.Paper.Success else Theme.Brass.Bright
				end),
				Surface = "paper",
			}),
			scope:New("TextLabel")({
				Name = "Count",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -NUM_COL, 0, 0),
				Size = UDim2.new(0, NUM_COL - GAP, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return `{Format.number(use(n))}/{Format.number(c.goal)}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "Reward",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0, NUM_COL, 1, 0),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					return if use(done)
						then "✓"
						else Text.get(use, "season.points", { n = Format.number(Seasons.POINTS.challenge) })
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(done) then Theme.Paper.Success else Theme.Brass.Bright
				end),
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
		},
	})
end

-- "3/7 · new in 4 d" of this week.
local function weekLine(use: Fusion.Use, v: View): string
	local total = #v.challenges
	if v.newIn <= 0 then
		return Text.get(use, "season.ch.countLast", { done = v.weekDone, total = total })
	end
	return Text.get(use, "season.ch.count", {
		done = v.weekDone,
		total = total,
		time = Text.get(use, Lure.timeKey(v.newIn)),
	})
end

-- The rows of this week's challenges (rebuilt when the week changes); `limit` = at most so many, the open ones first.
local function weekRows(scope: Scope, ctx: Ctx, week: number, first: number, limit: number?): { Instance }
	local view = Fusion.peek(ctx.view)
	local def = view.def
	if not def or week < 1 then
		return {}
	end
	local list = Season.challenges(def, week)
	local out: { Instance } = {}
	for i, c in list do
		local function rowOf(use: Fusion.Use): Season.ChallengeRow?
			for _, r in use(ctx.view).challenges do
				if r.challenge.id == c.id then
					return r
				end
			end
			return nil
		end
		local visible: Fusion.UsedAs<boolean>? = nil
		if limit then
			-- the folded list: the first `limit` open challenges (all done: the first `limit`)
			local d, w, idx, most = def, week, i, limit
			visible = scope:Computed(function(use): boolean
				local open: { number } = {}
				for j, r in Season.challengeRows(use(ctx.view).state, d, w) do
					if not r.done then
						table.insert(open, j)
					end
				end
				if #open == 0 then
					return idx <= most
				end
				local at = table.find(open, idx)
				return at ~= nil and at <= most
			end)
		end
		local row = challengeRow(scope, first + i, c, rowOf, nil, visible)
		table.insert(out, row)
	end
	return out
end

-- PC: the folded challenges of the week under the strip (2 rows and "More ›" to the tab).
local function challengesFold(scope: Scope, ctx: Ctx, height: number, openTab: () -> ()): Instance
	local week = scope:Computed(function(use): number
		return use(ctx.view).week
	end)
	return scope:New("Frame")({
		Name = "Challenges",
		Size = UDim2.new(1, 0, 0, height),
		BackgroundColor3 = Theme.Paper.Sunken,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.view).mode == "running"
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
			scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, 12),
				PaddingRight = UDim.new(0, 12),
				PaddingTop = UDim.new(0, 6),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
			scope:New("Frame")({
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 30),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Size = UDim2.fromScale(0.5, 1),
						BackgroundTransparency = 1,
						Text = Text.T(scope, "season.ch.title"),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Heading,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextButton")({
						Name = "More",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.fromScale(1, 0),
						Size = UDim2.fromScale(0.5, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return `{weekLine(use, use(ctx.view))} · {Text.get(use, "season.more")}`
						end),
						FontFace = Theme.Fonts.BodyMedium,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Right,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[OnEvent("Activated")] = openTab,
					}),
				},
			}),
			scope:Computed(function(use, s: Scope): { Instance }
				return weekRows(s, ctx, use(week), 10, 2)
			end) :: any,
		},
	})
end

-- The challenges tab: this week's 7, then the open ones of the earlier weeks.
local function challengesTab(scope: Scope, ctx: Ctx): Instance
	local week = scope:Computed(function(use): number
		return use(ctx.view).week
	end)
	local earlier = scope:Computed(function(use, s: Scope): { Instance }
		local w = use(week)
		local view = Fusion.peek(ctx.view)
		local def = view.def
		local out: { Instance } = {}
		if not def then
			return out
		end
		local order = 200
		for ew = 1, w - 1 do
			for _, c in Season.challenges(def, ew) do
				order += 1
				local function rowOf(u: Fusion.Use): Season.ChallengeRow?
					for _, r in u(ctx.view).earlier do
						if r.week == ew and r.challenge.id == c.id then
							return r
						end
					end
					return nil
				end
				local row = challengeRow(
					s,
					order,
					c,
					rowOf,
					ew,
					s:Computed(function(u): boolean
						return rowOf(u) ~= nil
					end)
				)
				table.insert(out, row)
			end
		end
		return out
	end)
	return scope:New("ScrollingFrame")({
		Name = "ChallengesTab",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingTop = UDim.new(0, 4),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
			}),
			InfoLine.new(scope, {
				LayoutOrder = 1,
				Text = scope:Computed(function(use): string
					return `{Text.get(use, "season.ch.title")} · {weekLine(use, use(ctx.view))}`
				end),
				Info = scope:Computed(function(use): string
					return Text.get(use, "season.ch.info", { n = Format.number(Seasons.POINTS.challenge) })
				end),
				Font = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				Color = Theme.Paper.Heading,
			}),
			scope:Computed(function(use, s: Scope): { Instance }
				return weekRows(s, ctx, use(week), 10, nil)
			end) :: any,
			scope:New("Frame")({
				Name = "Earlier",
				LayoutOrder = 100,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return #use(ctx.view).earlier > 0
				end),
				[Children] = SectionLabel(scope, { Text = Text.T(scope, "season.ch.earlier") }),
			}),
			earlier :: any,
		},
	})
end

-- A centred message (no season: "the next season soon").
local function soon(scope: Scope, ctx: Ctx): Instance
	return scope:New("Frame")({
		Name = "Soon",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				SortOrder = Enum.SortOrder.LayoutOrder,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, GAP),
			}),
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.new(1, -40, 0, 36),
				BackgroundTransparency = 1,
				Text = Text.T(scope, "season.soon"),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
			}),
			InfoLine.new(scope, {
				LayoutOrder = 2,
				Size = UDim2.new(1, -40, 0, 0),
				Center = true,
				Text = scope:Computed(function(use): string
					local nextDef = use(ctx.view).next
					if not nextDef then
						return Text.get(use, "season.soon.desc.short")
					end
					return Text.get(use, "season.soon.next", {
						season = Text.get(use, nextDef.nameKey),
						date = date(nextDef.start),
					})
				end),
				Info = Text.T(scope, "season.soon.desc"),
				InfoVisible = scope:Computed(function(use): boolean
					return use(ctx.view).next == nil
				end),
				TextSize = Theme.TextSize.Body,
				Color = Theme.Paper.Text,
			}),
		},
	})
end

local function paragraph(scope: Scope, order: number, text: Fusion.UsedAs<string>, color: Color3?): Instance
	return scope:New("TextLabel")({
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Text = text,
		TextWrapped = true,
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

-- A row of a label (left, truncated) and a number (the fixed right column).
local function numberRow(
	scope: Scope,
	order: number,
	label: Fusion.UsedAs<string>,
	value: Fusion.UsedAs<string>,
	shade: boolean
): Instance
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 30),
		BackgroundColor3 = if shade then Theme.Paper.Sunken else Theme.Paper.Surface,
		[Children] = {
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }),
			scope:New("TextLabel")({
				Size = UDim2.new(1, -(NUM_COL + GAP), 1, 0),
				BackgroundTransparency = 1,
				Text = label,
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0, NUM_COL, 1, 0),
				BackgroundTransparency = 1,
				Text = value,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})
end

-- "Points": the sources, today's monster points against their limit, the stars, the limits under "More".
local function howTab(scope: Scope, ctx: Ctx): Instance
	local rows: { Instance } = {}
	for i, source in SeasonView.shownSources() do
		local points = Seasons.POINTS[source] or 0
		table.insert(
			rows,
			numberRow(
				scope,
				10 + i,
				Text.T(scope, `season.source.{source}`),
				Text.T(scope, "season.points", { n = Format.number(points) }),
				i % 2 == 0
			)
		)
	end
	return scope:New("ScrollingFrame")({
		Name = "How",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
			scope:New("UIPadding")({
				PaddingRight = UDim.new(0, 10),
				PaddingTop = UDim.new(0, 4),
				PaddingLeft = UDim.new(0, Theme.Stroke.Room),
			}),
			SectionLabel(scope, { LayoutOrder = 1, Text = Text.T(scope, "season.how.todayTitle") }),
			numberRow(
				scope,
				2,
				Text.T(scope, "season.how.todayAll"),
				scope:Computed(function(use): string
					return `{Format.number(use(ctx.view).today)} / {Format.number(Seasons.LIMITS.dayGoal)}`
				end),
				false
			),
			numberRow(
				scope,
				3,
				Text.T(scope, "season.how.todayKill"),
				scope:Computed(function(use): string
					return `{Format.number(use(ctx.view).kill)} / {Format.number(Seasons.LIMITS.killPerDay)}`
				end),
				true
			),
			SectionLabel(scope, { LayoutOrder = 9, Text = Text.T(scope, "season.how.sources") }),
			rows :: any,
			SectionLabel(scope, { LayoutOrder = 100, Text = Text.T(scope, "season.how.limitsTitle") }),
			paragraph(
				scope,
				101,
				Text.T(scope, "season.how.limits.short", {
					kill = Format.number(Seasons.LIMITS.killPerDay),
					tier = Format.number(Seasons.TIER_POINTS),
				})
			),
			paragraph(
				scope,
				102,
				Text.T(scope, "season.how.stars", {
					points = Format.number(Seasons.STARS.points),
					n = Seasons.STARS.reward,
				}),
				Theme.Paper.TextMuted
			),
			-- the full limits: the week's cap, the catch-up and the days to claim after the season
			Details.new(scope, {
				Key = "season/limits",
				LayoutOrder = 103,
				Children = {
					paragraph(
						scope,
						1,
						scope:Computed(function(use): string
							return Text.get(use, "season.how.limits", {
								week = Format.number(Seasons.LIMITS.weekCap),
								mul = mulText(use),
								behind = math.floor(Seasons.CATCHUP.behind * 100 + 0.5),
								days = Seasons.GRACE_DAYS,
							})
						end)
					),
				},
			}),
		},
	})
end

-- When the season ends (or its grace days, or "soon").
local function whenText(use: Fusion.Use, v: View): string
	if v.mode == "running" then
		return Text.get(use, "season.endsShort", { time = Text.get(use, Lure.timeKey(v.endsIn)) })
	elseif v.mode == "grace" and v.def then
		return Text.get(use, "season.grace", {
			season = Text.get(use, v.def.nameKey),
			date = date((v.claimUntil :: number) - 1), -- claimUntil is the next day's 00:00 (Season.canClaim)
		})
	end
	return Text.get(use, "season.soon")
end

-- A phone's header line: when the season ends, short ("koniec za 5 d 3 h"), or until when its rewards can be claimed;
-- "" without a season.
local function phoneWhen(use: Fusion.Use, v: View): string
	if v.mode == "running" then
		return Text.get(use, "season.endsShort", { time = Text.get(use, Lure.timeKey(v.endsIn)) })
	elseif v.mode == "grace" and v.def then
		return Text.get(use, "season.graceShort", { date = date((v.claimUntil :: number) - 1) })
	end
	return ""
end

-- The (i) of the header: the week's limit and its state (catch-up, capped, maxed, stars); in the grace days the whole
-- sentence of when the rewards can be claimed.
local function limitsInfo(use: Fusion.Use, v: View): string
	local lines: { string } = if v.mode == "running" then {} else { whenText(use, v) }
	if v.mode == "running" then
		table.insert(
			lines,
			Text.get(use, "season.week", { points = Format.number(v.state.points), cap = Format.number(v.cap) })
		)
		table.insert(
			lines,
			Text.get(use, "season.how.today", {
				kill = Format.number(v.kill),
				max = Format.number(Seasons.LIMITS.killPerDay),
			})
		)
		if v.catchup then
			table.insert(lines, Text.get(use, "season.catchup", { mul = mulText(use) }))
		end
		if v.capped then
			table.insert(lines, Text.get(use, "season.capped"))
		end
		if v.maxed then
			table.insert(lines, Text.get(use, "season.maxed"))
		end
	end
	if v.stars > 0 then
		table.insert(lines, Text.get(use, "season.stars", { n = v.stars }))
	end
	return table.concat(lines, "\n")
end

-- Under the bar: "tier n+1 in x pts", or after the last tier the stars and the points to the next.
local function barLine(use: Fusion.Use, v: View): string
	local def = v.def
	if not def then
		return ""
	end
	if v.maxed then
		return Text.get(use, "season.bar.stars", {
			n = v.stars,
			left = Format.number(Seasons.STARS.points - v.starProgress),
		})
	end
	return Text.get(use, "season.bar.next", {
		tier = v.tier + 1,
		left = Format.number(Seasons.TIER_POINTS - v.progress),
	})
end

local function header(scope: Scope, ctx: Ctx, layout: Fusion.Computed<WorldLayout.Season>): Instance
	local view = ctx.view
	local phone = scope:Computed(function(use): boolean
		return use(layout).header < 60
	end)
	local hasSeason = scope:Computed(function(use): boolean
		return use(view).def ~= nil
	end)
	local seasonName = scope:Computed(function(use): string
		local v = use(view)
		local def = v.def or v.next
		return if def then Text.get(use, def.nameKey) else Text.get(use, "season.window.title")
	end)
	local barValue = scope:Computed(function(use): number
		local v = use(view)
		return if v.maxed then v.starProgress else v.progress
	end)
	local barMax = scope:Computed(function(use): number
		return if use(view).maxed then Seasons.STARS.points else Seasons.TIER_POINTS
	end)
	local pc = scope:Computed(function(use): boolean
		return not use(phone)
	end)
	local right = 460 -- the ring, the bar and its (i) on PC and tablet
	return scope:New("Frame")({
		Name = "Header",
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(layout).header)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			-- PC and tablet: the season and when it ends on the left
			scope:New("TextLabel")({
				Name = "Season",
				Size = UDim2.new(1, -(right + 12), 0, 36),
				BackgroundTransparency = 1,
				Visible = pc,
				Text = seasonName,
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Title,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("TextLabel")({
				Name = "When",
				Position = UDim2.fromOffset(0, 38),
				Size = UDim2.new(1, -(right + 12), 0, 22),
				BackgroundTransparency = 1,
				Visible = pc,
				Text = scope:Computed(function(use): string
					return whenText(use, use(view))
				end),
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			-- the tier in its ring, the bar of the tier (or the stars), its (i)
			scope:New("Frame")({
				Name = "Progress",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(right, 64),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(pc) and use(hasSeason)
				end),
				[Children] = {
					scope:New("Frame")({
						Name = "Ring",
						Size = UDim2.fromOffset(RING, RING),
						Position = UDim2.fromOffset(0, 2),
						BackgroundColor3 = Theme.Paper.Sunken,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
							scope:New("UIStroke")({ Color = Theme.Brass.Bright, Thickness = Theme.Stroke.Thick }),
							scope:New("TextLabel")({
								Name = "Tier",
								Size = UDim2.new(1, 0, 0, 30),
								Position = UDim2.fromOffset(0, 6),
								BackgroundTransparency = 1,
								Text = scope:Computed(function(use): string
									return tostring(use(view).tier)
								end),
								FontFace = Theme.Fonts.Display,
								TextSize = Theme.TextSize.Large,
								TextColor3 = Theme.Paper.Heading,
							}),
							scope:New("TextLabel")({
								Name = "Of",
								Size = UDim2.new(1, 0, 0, 14),
								Position = UDim2.fromOffset(0, 34),
								BackgroundTransparency = 1,
								Text = scope:Computed(function(use): string
									local def = use(view).def
									return `/ {if def then def.tiers else 0}`
								end),
								FontFace = Theme.Fonts.Body,
								TextSize = Theme.TextSize.Caption,
								TextColor3 = Theme.Paper.TextMuted,
							}),
						},
					}),
					Bar(scope, {
						Name = "Points",
						Position = UDim2.fromOffset(RING + 12, 8),
						Size = UDim2.new(1, -(RING + 12 + 34), 0, 18),
						Value = barValue,
						Max = barMax,
						Color = Theme.Brass.Bright,
						Surface = "paper",
					}),
					scope:New("TextLabel")({
						Name = "Next",
						Position = UDim2.fromOffset(RING + 12, 30),
						Size = UDim2.new(1, -(RING + 12 + 34 + 110), 0, 22),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return barLine(use, use(view))
						end),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						Name = "Numbers",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, -34, 0, 30),
						Size = UDim2.fromOffset(110, 22),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return `{Format.number(use(barValue))} / {Format.number(use(barMax))}`
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Right,
					}),
					InfoTip.new(scope, {
						Name = "Limits",
						AnchorPoint = Vector2.new(1, 0),
						Position = UDim2.new(1, 0, 0, 6),
						Title = Text.T(scope, "season.how.limitsTitle"),
						Text = scope:Computed(function(use): string
							return limitsInfo(use, use(view))
						end),
					}),
				},
			}),
			-- a phone: the season and when it ends, with its (i), the tier on the right, a thin bar under them
			InfoLine.new(scope, {
				Name = "SeasonPhone",
				Size = UDim2.new(1, -290, 0, 30),
				Visible = phone,
				Text = scope:Computed(function(use): string
					local name = use(seasonName)
					local left = phoneWhen(use, use(view))
					return if left ~= "" then `{name} · {left}` else name
				end),
				Info = scope:Computed(function(use): string
					return limitsInfo(use, use(view))
				end),
				Font = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				Color = Theme.Paper.Heading,
			}),
			scope:New("TextLabel")({
				Name = "TierPhone",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromOffset(160, 30),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(phone) and use(hasSeason)
				end),
				Text = scope:Computed(function(use): string
					local v = use(view)
					return Text.get(use, "season.tier", { tier = v.tier, tiers = if v.def then v.def.tiers else 0 })
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			scope:New("TextLabel")({
				Name = "NumbersPhone",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -170, 0, 6),
				Size = UDim2.fromOffset(110, 22),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(phone) and use(hasSeason)
				end),
				Text = scope:Computed(function(use): string
					return `{Format.number(use(barValue))}/{Format.number(use(barMax))}`
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Right,
			}),
			Bar(scope, {
				Name = "PointsPhone",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, 0, 0, 32),
				Size = UDim2.fromOffset(160, 6), -- under the tier it fills
				Visible = phone,
				Value = barValue,
				Max = barMax,
				Color = Theme.Brass.Bright,
				Surface = "paper",
			}),
		},
	})
end

-- The footer: the goal of the last tier (after it: the stars), "Unlock premium ◆ 550" with "And VIP?", "Claim (n)".
local function footer(scope: Scope, ctx: Ctx, layout: Fusion.Computed<WorldLayout.Season>): Instance
	local view = ctx.view
	local canBuy = scope:Computed(function(use): boolean
		return SeasonView.canBuy(use(view), use(SeasonState.Now))
	end)
	local claimCount = scope:Computed(function(use): number
		return SeasonView.claimCount(use(view))
	end)
	local phone = scope:Computed(function(use): boolean
		return use(layout).header < 60
	end)
	return scope:New("Frame")({
		Name = "Footer",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Visible = scope:Computed(function(use): boolean
			return not use(phone)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(layout).footer)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Rule",
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = Theme.Paper.Border,
				BorderSizePixel = 0,
			}),
			scope:New("TextLabel")({
				Name = "Goal",
				Position = UDim2.fromOffset(0, 1),
				Size = UDim2.new(1, -480, 1, -1),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local v: View = use(view)
					local maybe = v.def
					if not maybe then
						return ""
					end
					local def: SeasonDef = maybe
					if v.maxed then
						return Text.get(use, "season.goal.stars", { n = v.stars, need = Seasons.STARS.reward })
					end
					local track = if v.state.premium then "premium" else "free"
					local tier = SeasonView.nextLook(v, track) or def.tiers
					local reward = Season.rewardOf(def, def.tiers, "premium")
					if v.state.premium or not reward then
						reward = Season.rewardOf(def, tier, track)
					else
						tier = def.tiers
					end
					if not reward then
						return ""
					end
					return Text.get(use, "season.goal", { tier = tier, name = rewardName(use, reward) })
				end),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			scope:New("Frame")({
				Name = "Buttons",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, 0, 0.5, 1),
				Size = UDim2.fromOffset(480, Theme.Size.MinTouch),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, GAP),
					}),
					-- "And VIP?" next to the button that sells the pass
					InfoTip.new(scope, {
						Name = "VsVip",
						LayoutOrder = 1,
						Title = Text.T(scope, "season.vsVip.title"),
						Text = Text.T(scope, "season.vsVip"),
						Visible = canBuy,
					}),
					Button(scope, {
						Name = "Unlock",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(224, Theme.Size.MinTouch), -- the label and its price, no empty middle
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "season.unlock"),
						Price = Format.number(Products.seasonPass.price),
						PriceCurrency = "dragon",
						Visible = canBuy,
						OnClick = ctx.props.Buy,
					}),
					Button(scope, {
						Name = "ClaimAll",
						LayoutOrder = 3,
						Size = UDim2.fromOffset(200, Theme.Size.MinTouch),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = scope:Computed(function(use): string
							return Text.get(use, "season.claimAll", { n = use(claimCount) })
						end),
						Visible = scope:Computed(function(use): boolean
							return use(claimCount) > 0
						end),
						OnClick = ctx.props.ClaimAll,
					}),
				},
			}),
		},
	})
end

local function SeasonPass(scope: Scope, props: Props): Instance
	local view = SeasonState.View
	local touch = Device.Touch
	local pulse = scope:Value(0)
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function()
			pulse:set((math.sin(os.clock() * PULSE_SPEED) + 1) / 2)
		end)
	)
	-- S152b funnel `season`: opened, then the first look at the premium track (only while it can be bought)
	local function buyable(): boolean
		return SeasonView.canBuy(Fusion.peek(view), SeasonState.now())
	end
	if buyable() then
		Net.Send("PremiumFunnel", "season", "open")
	end
	local viewed = false
	local function markView()
		if not viewed and buyable() then
			viewed = true
			Net.Send("PremiumFunnel", "season", "view")
		end
	end
	-- the reward of the preview: the first to claim, else the next tier's (premium when it is a look)
	local first: Pick? = nil
	do
		local v = Fusion.peek(view)
		if v.def then
			local c = v.claimable[1]
			if c then
				first = { tier = c.tier, track = c.track }
			else
				local tier = SeasonView.previewTier(v)
				local prem = Season.rewardOf(v.def, tier, "premium")
				first = { tier = tier, track = if prem and prem.kind == "cosmetic" then "premium" else "free" }
			end
		end
	end
	local pick: Fusion.Value<Pick?> = scope:Value(nil :: Pick?)
	local ctx: Ctx = {
		props = props,
		view = view,
		pulse = pulse,
		pick = pick,
		markView = markView,
		choose = function(_def: SeasonDef, tier: number, track: Seasons.Track)
			pick:set({ tier = tier, track = track })
			if track == "premium" then
				markView()
			end
		end,
	}

	local selected = scope:Value("rewards")
	-- Logic/WorldLayout.season: the header, the toolbar, the body and the footer of this device
	local layout = scope:Computed(function(use): WorldLayout.Season
		local device: WorldLayout.Device = WorldLayout.device(use(touch) == true, use(PhoneLayout.Compact))
		return WorldLayout.season(WorldLayout.CHROME, device)
	end)
	-- PC opens with the preview filled; touch keeps the sheet closed until a tap
	if not Fusion.peek(touch) then
		pick:set(first)
	end
	local headerHeight = scope:Computed(function(use): number
		return use(layout).header
	end)
	local toolbarHeight = scope:Computed(function(use): number
		return use(layout).toolbar
	end)
	local footerHeight = scope:Computed(function(use): number
		return use(layout).footer
	end)
	local phoneButtons = scope:Computed(function(use): boolean
		local v = use(view)
		return use(layout).footer == 0 and (SeasonView.claimCount(v) > 0 or SeasonView.canBuy(v, use(SeasonState.Now)))
	end)
	local toolbar = scope:New("Frame")({
		Name = "Toolbar",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(headerHeight))
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(toolbarHeight))
		end),
		BackgroundTransparency = 1,
		[Children] = {
			Tabs(scope, {
				Tabs = {
					{ id = "rewards", label = Text.T(scope, "season.tab.rewards") },
					{
						id = "challenges",
						label = scope:Computed(function(use): string
							local v = use(view)
							return `{Text.get(use, "season.tab.challenges")} {v.weekDone}/{#v.challenges}`
						end),
					},
					{ id = "how", label = Text.T(scope, "season.tab.how") },
				},
				Selected = selected,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(layout).tabsWidth, 1, 0)
				end),
			}),
			-- a phone (no footer): "Unlock" and "Claim (n)" here instead of today's points
			scope:New("Frame")({
				Name = "PhoneButtons",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(layout).tabsWidth + 12), 1, 0)
				end),
				BackgroundTransparency = 1,
				Visible = phoneButtons,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = Enum.HorizontalAlignment.Right,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, GAP),
					}),
					Button(scope, {
						Name = "UnlockPhone",
						LayoutOrder = 1,
						Size = UDim2.fromOffset(160, Theme.Size.MinTouch),
						Variant = "secondary",
						TextSize = Theme.TextSize.Small,
						Text = Text.T(scope, "season.unlock.short"),
						Price = Format.number(Products.seasonPass.price),
						PriceCurrency = "dragon",
						Visible = scope:Computed(function(use): boolean
							return SeasonView.canBuy(use(view), use(SeasonState.Now))
						end),
						OnClick = props.Buy,
					}),
					Button(scope, {
						Name = "ClaimPhone",
						LayoutOrder = 2,
						Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
						Variant = "primary",
						TextSize = Theme.TextSize.Small,
						Text = scope:Computed(function(use): string
							return Text.get(use, "season.claimAll", { n = SeasonView.claimCount(use(view)) })
						end),
						Visible = scope:Computed(function(use): boolean
							return SeasonView.claimCount(use(view)) > 0
						end),
						OnClick = props.ClaimAll,
					}),
				},
			}),
			scope:New("TextLabel")({
				Name = "Today",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, -(use(layout).tabsWidth + 12), 1, 0)
				end),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(view).mode == "running" and not use(phoneButtons)
				end),
				Text = scope:Computed(function(use): string
					return Text.get(use, "season.today", {
						n = Format.number(use(view).today),
						goal = Format.number(Seasons.LIMITS.dayGoal),
					})
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})

	-- The body is rebuilt only when the tab, the season shown or the layout changes (the cells follow the view).
	local shownId = scope:Computed(function(use): string
		local v = use(view)
		return if v.def then v.def.id else ""
	end)
	local body = scope:Computed(function(use, s: Scope): Instance
		local tab = use(selected)
		local id = use(shownId)
		local isTouch = use(touch)
		local l = use(layout)
		if tab == "how" then
			return howTab(s, ctx)
		elseif tab == "challenges" then
			return challengesTab(s, ctx)
		end
		local def = Seasons.get(id)
		if not def then
			return soon(s, ctx)
		end
		local focus = SeasonView.focusTier(Fusion.peek(view))
		if isTouch then
			return s:New("Frame")({
				Name = "Rewards",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = { list(s, ctx, def, focus, l), preview(s, ctx, true) },
			})
		end
		return s:New("Frame")({
			Name = "Rewards",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = {
				s:New("Frame")({
					Name = "Left",
					Size = UDim2.new(0, l.preview, 1, 0),
					BackgroundTransparency = 1,
					[Children] = preview(s, ctx, false),
				}),
				s:New("Frame")({
					Name = "Right",
					Position = UDim2.fromOffset(l.preview + l.gap, 0),
					Size = UDim2.new(1, -(l.preview + l.gap), 1, 0),
					BackgroundTransparency = 1,
					[Children] = {
						s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, l.gap) }),
						strip(s, ctx, def, focus),
						challengesFold(s, ctx, l.challenges, function()
							selected:set("challenges")
						end),
					},
				}),
			},
		})
	end)

	return scope:New("Frame")({
		Name = "SeasonPass",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			header(scope, ctx, layout),
			toolbar,
			scope:New("Frame")({
				Name = "Body",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(headerHeight) + use(toolbarHeight) + GAP)
				end),
				Size = scope:Computed(function(use): UDim2
					local foot = use(footerHeight)
					local used = use(headerHeight) + use(toolbarHeight) + GAP + foot + (if foot > 0 then GAP else 0)
					return UDim2.new(1, 0, 1, -used)
				end),
				BackgroundTransparency = 1,
				[Children] = body :: any,
			}),
			footer(scope, ctx, layout),
		},
	})
end

return SeasonPass
