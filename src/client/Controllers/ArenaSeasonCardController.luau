--!strict
-- 2026-12-15 arena_ranking_wdr (audit arena_ranking P6): the "End of season" card. When the server pays a season's
-- reward it sets character.arena.card = that season (ArenaService.settleSeason, instead of the old toast); the card
-- shows once: one of UI/Notify's reward cards ("Koniec sezonu: Złoto", the new 1 vs 1 rating and the way to its next
-- tier), and its 'Szczegóły' view holds the tier's crest, the rewards as chips (UI/Screens/ArenaWindow/RewardChips),
-- the new rating of each mode after the soft reset with its next tier, "Wear the title" (SetTitle) and "OK". Closing
-- the card (or the view) tells the server (ArenaSeasonCardSeen), which clears `card`: the next entry shows nothing.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local ArenaRules = require(ReplicatedStorage.Shared.Logic.ArenaRules)
local Button = require(script.Parent.Parent.UI.Components.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Notify = require(script.Parent.Parent.UI.Notify)
local RewardChips = require(script.Parent.Parent.UI.Screens.ArenaWindow.RewardChips)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local TierCrest = require(script.Parent.Parent.UI.Components.TierCrest)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

local ArenaSeasonCardController = {
	Name = "ArenaSeasonCardController",
	Deps = { "UIController" },
}

local CARD_SECONDS = 60
local VIEW_WIDTH = 460

local rootScope = Fusion.scoped(Fusion)
local shown: { [string]: boolean } = {} -- seasons whose card this session already showed
local card: Notify.Handle? = nil

local function accentOf(tier: string): Color3
	local hex = (UiPalette.league :: { [string]: string })[tier]
	return if hex then Theme.readable(hex, "iron") else Theme.Brass.Bright
end

local function seasonShort(season: string): string
	local month, year = ArenaRules.seasonLabel(season)
	return Text.now("arena.season.short", { month = month, year = year })
end

-- "1 na 1: 1090 · 10 do progu Srebro" for a mode's rating after the soft reset.
local function goalText(use: Use, mode: Arena.Mode, rating: number): string
	local r = ArenaRules.rankOf(rating)
	local goal = if r.nextTier
		then Text.get(use, "arena.tier.next", { n = r.missing, tier = Text.get(use, `arena.tier.{r.nextTier}`) })
		else Text.get(use, "arena.tier.top")
	return Text.get(use, "arena.seasonCard.mode", {
		mode = Text.get(use, `arena.mode.{mode.id}`),
		rating = rating,
		goal = goal,
	})
end

local function seen(season: string)
	task.spawn(function()
		Net.Invoke("ArenaSeasonCardSeen", season)
	end)
end

-- The full view: the crest and the tier, the rewards, each mode's new rating with its goal, the buttons.
local function view(s: Scope, close: () -> (), sheet: boolean, season: string, tier: string): Instance
	local reward = Arena.SEASON_REWARDS[tier]
	local titleId = if reward then reward.title else nil
	local arena = State.Value({ "character", "arena" })
	local accent = accentOf(tier)
	local function text(order: number, value: Fusion.UsedAs<string>, font: Font, size: number, color: Color3): Instance
		return s:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			Text = value,
			TextWrapped = true,
			FontFace = font,
			TextSize = size,
			TextColor3 = color,
			TextXAlignment = Enum.TextXAlignment.Left,
		})
	end
	local chips = s:Computed(function(use, inner: Scope): any
		if not reward then
			return nil
		end
		local def = if titleId then TitleData.get(titleId) else nil
		local month, year = ArenaRules.seasonLabel(season)
		local titleName = if def
			then Text.get(use, def.nameKey, {
				season = Text.get(use, "arena.season.short", { month = month, year = year }),
			})
			else nil
		return RewardChips.row(
			inner,
			3,
			RewardChips.of(use, {
				title = titleId,
				cosmetics = ArenaRules.rewardCosmetics(reward, season),
				shards = reward.shards,
				tokens = reward.tokens,
			}, titleName)
		)
	end)
	local goals = s:Computed(function(use, inner: Scope): any
		local a = use(arena)
		local out: { any } = {
			inner:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
		}
		for i, mode in ArenaRules.enabledModes() do
			local rating = if type(a) == "table" then tonumber(a[mode.ratingField]) else nil
			table.insert(
				out,
				inner:New("TextLabel")({
					LayoutOrder = i,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = goalText(use, mode, rating or Arena.ELO.start),
					TextWrapped = true,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Iron.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
				})
			)
		end
		return out
	end)
	local buttons: { any } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			HorizontalAlignment = Enum.HorizontalAlignment.Right,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, Theme.Padding.Small),
		}),
		Button(s, {
			Surface = "iron",
			LayoutOrder = 2,
			Text = Text.T(s, "arena.seasonCard.ok"),
			Variant = if titleId then "secondary" else "primary",
			Size = UDim2.fromOffset(104, Theme.Size.MinTouch),
			TextSize = Theme.TextSize.Small,
			OnClick = close,
		}),
	}
	if titleId then
		table.insert(
			buttons,
			Button(s, {
				Surface = "iron",
				LayoutOrder = 1,
				Text = Text.T(s, "arena.seasonCard.wear"),
				Variant = "primary",
				Size = UDim2.fromOffset(150, Theme.Size.MinTouch),
				TextSize = Theme.TextSize.Small,
				OnClick = function()
					task.spawn(function()
						if NetCall.invoke("SetTitle", titleId) then
							close()
						end
					end)
				end,
			})
		)
	end
	return s:New("Frame")({
		Name = "ArenaSeasonCard",
		AnchorPoint = if sheet then Vector2.zero else Vector2.new(0.5, 0.5),
		Position = if sheet then UDim2.new() else UDim2.fromScale(0.5, 0.5),
		Size = if sheet then UDim2.fromScale(1, 0) else UDim2.fromOffset(VIEW_WIDTH, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Iron.Surface,
		Active = true,
		[Children] = {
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
			s:New("Frame")({
				Name = "Head",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 72),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, Theme.Padding.Medium),
					}),
					TierCrest(s, { Tier = tier, Height = 72, LayoutOrder = 1 }),
					s:New("Frame")({
						LayoutOrder = 2,
						Size = UDim2.new(1, -80, 0, 0),
						AutomaticSize = Enum.AutomaticSize.Y,
						BackgroundTransparency = 1,
						[Children] = {
							s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
							text(
								1,
								Text.T(s, "arena.seasonCard.season", { season = seasonShort(season) }),
								Theme.Fonts.Body,
								Theme.TextSize.Small,
								Theme.Iron.TextMuted
							),
							text(2, Text.T(s, `arena.tier.{tier}`), Theme.Fonts.Display, Theme.TextSize.Title, accent),
						},
					}),
				},
			}),
			text(2, Text.T(s, "arena.seasonCard.rewards"), Theme.Fonts.BodyBold, Theme.TextSize.Small, Theme.Iron.Text),
			s:New("Frame")({
				Name = "Rewards",
				LayoutOrder = 3,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = chips :: any,
			}),
			text(4, Text.T(s, "arena.seasonCard.reset"), Theme.Fonts.BodyBold, Theme.TextSize.Small, Theme.Iron.Text),
			s:New("Frame")({
				Name = "Goals",
				LayoutOrder = 5,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				[Children] = goals :: any,
			}),
			s:New("Frame")({
				Name = "Buttons",
				LayoutOrder = 6,
				Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch),
				BackgroundTransparency = 1,
				[Children] = buttons,
			}),
		},
	})
end

local function show(season: string, tier: string)
	if card and card.alive() then
		card.close()
	end
	local accent = accentOf(tier)
	local a = State.Get({ "character", "arena" })
	local first = Arena.MODES[Arena.MODE_ORDER[1]]
	local rating = if type(a) == "table" then tonumber(a[first.ratingField]) or Arena.ELO.start else Arena.ELO.start
	local r = ArenaRules.rankOf(rating)
	local closed = false
	local function done()
		if not closed then
			closed = true
			seen(season)
		end
	end
	card = Notify.card({
		class = "bossReward",
		art = UiArt.hudIcon("md_arena"),
		title = Text.now("arena.seasonCard.title", { tier = Text.now(`arena.tier.{tier}`) }),
		line = if r.nextTier
			then Text.now("arena.seasonCard.line", {
				rating = rating,
				n = r.missing,
				tier = Text.now(`arena.tier.{r.nextTier}`),
			})
			else Text.now("arena.seasonCard.lineTop", { rating = rating }),
		accent = accent,
		seconds = CARD_SECONDS,
		details = function()
			Notify.details(function(s: Scope, close: () -> (), sheet: boolean): Instance
				return view(s, close, sheet, season, tier)
			end, CARD_SECONDS * 3)
		end,
		gone = done, -- shown once: closed, opened or timed out, the server forgets it
	})
end

local function check()
	local a = State.Get({ "character", "arena" })
	if type(a) ~= "table" or type(a.card) ~= "string" or shown[a.card] then
		return
	end
	local season = a.card :: string
	local last = a.last
	local tier = if type(last) == "table" and last.season == season then ArenaRules.lastSeasonTier(last) else nil
	if not tier then
		seen(season) -- nothing to show (an old state): clear it
		return
	end
	shown[season] = true
	show(season, tier)
end

function ArenaSeasonCardController.Init(_registry) end

function ArenaSeasonCardController.Start()
	rootScope:Observer(State.Value({ "character", "arena" })):onChange(check)
	task.defer(check)
	Players.LocalPlayer.CharacterRemoving:Connect(function()
		if card and card.alive() then
			card.close()
		end
	end)
end

return ArenaSeasonCardController
