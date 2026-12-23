--!strict
-- 2026-12-09 (owner: "unreadable, lots of text, what are the arena rewards, what do you actually get?"): a reward is a
-- row of chips, an icon and a short text each, wrapping on a narrow card: Dragon Currency and Arena Tokens as their
-- currency icon with the amount, a title as 🎖 with its name (and its days), a cosmetic as its coloured swatch with its
-- name. `place` puts a medal and a bold name above a row. The arena window's reward cards (match tokens, the season's
-- tiers, the Champion's Tournament) and the tournament tab build their rows here, so they read the same everywhere.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local CurrencyIcon = require(script.Parent.Parent.Parent.Components.CurrencyIcon)
local DyeLook = require(script.Parent.Parent.Parent.DyeLook)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local TourneyLogic = require(ReplicatedStorage.Shared.Logic.Tourney)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

-- What a reward gives (the fields of Data/Arena SeasonReward and TourneyReward the chips show).
-- 2026-12-15 arena_ranking_wdr: `tokens` = Arena Tokens (the Bronze season reward).
export type Reward = {
	title: string?,
	titleDays: number?,
	cosmetics: { string }?,
	shards: number?,
	upTo: boolean?,
	tokens: number?,
}

export type Chip = {
	kind: "dragon" | "token" | "title" | "cosmetic" | "text",
	text: string,
	cosmetic: string?, -- kind "cosmetic": the Data/Cosmetics id (its colour and glyph)
}

local RewardChips = {}

-- R02b (owner: no colour emoji): the medals and the title are hudicons pictures; the plain glyphs show while they load.
RewardChips.TITLE = "★"
RewardChips.TITLE_ART = UiArt.hudIcon("title")
RewardChips.MEDALS = table.freeze({ "①", "②", "③" })
RewardChips.MEDAL_ART = table.freeze({ UiArt.hudIcon("medal_1"), UiArt.hudIcon("medal_2"), UiArt.hudIcon("medal_3") })
RewardChips.EVERYONE = "⚔"

-- The sign before a place line: a glyph and the picture drawn over it once loaded.
export type Mark = { glyph: string, art: string? }
local MARK = 22

local ICON = 20
local INDENT = 28 -- the chips under a place line start under its name, past the medal

local function icon(s: Scope, chip: Chip): Instance?
	if chip.kind == "dragon" or chip.kind == "token" then
		return CurrencyIcon(s, {
			Currency = chip.kind :: CurrencyIcon.Currency,
			Size = UDim2.fromOffset(ICON, ICON),
			LayoutOrder = 1,
		})
	elseif chip.kind == "title" then
		return ArtIcon(s, {
			LayoutOrder = 1,
			Size = UDim2.fromOffset(ICON, ICON),
			Key = RewardChips.TITLE_ART,
			Glyph = RewardChips.TITLE,
			GlyphColor = Theme.Paper.Heading,
			Label = { FontFace = Theme.Fonts.Body, TextSize = Theme.TextSize.Small },
		})
	elseif chip.kind == "cosmetic" then
		local def = if chip.cosmetic then Cosmetics.get(chip.cosmetic) else nil
		return s:New("TextLabel")({
			LayoutOrder = 1,
			Size = UDim2.fromOffset(ICON, ICON),
			BackgroundColor3 = if def
				then s:Computed(function(use): Color3
					return Theme.tint(DyeLook.color(use, def)) -- a dye as on the worn outfit
				end)
				else Theme.Paper.Surface,
			Text = if def then def.icon else "",
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Paper.Text,
			[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
		})
	end
	return nil
end

-- One chip: a sunken pill with the icon and the text, as wide as its content.
function RewardChips.chip(s: Scope, order: number, chip: Chip): Instance
	return s:New("Frame")({
		Name = "Chip",
		LayoutOrder = order,
		Size = UDim2.fromOffset(0, ICON + 8),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({ Color = Theme.Paper.Rule, Thickness = 1 }),
			s:New("UIPadding")({
				PaddingLeft = UDim.new(0, if chip.kind == "text" then 8 else 4),
				PaddingRight = UDim.new(0, 8),
			}),
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			icon(s, chip) :: any,
			s:New("TextLabel")({
				LayoutOrder = 2,
				Size = UDim2.fromOffset(0, ICON),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = chip.text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
			}),
		},
	})
end

-- The chips in a row that wraps (the card's width); `indent` starts them under a place line's name.
function RewardChips.row(s: Scope, order: number, chips: { Chip }, indent: boolean?): Instance
	local children: { any } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			Wraps = true,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 6),
		}),
		-- the chips' strokes are drawn outside them: the room of a clipping parent (Theme.Stroke.Room)
		s:New("UIPadding")({
			PaddingLeft = UDim.new(0, (if indent then INDENT else 0) + Theme.Stroke.Room),
			PaddingTop = UDim.new(0, 2),
			PaddingBottom = UDim.new(0, 2),
		}),
	}
	for i, chip in chips do
		table.insert(children, RewardChips.chip(s, i, chip))
	end
	return s:New("Frame")({
		Name = "Chips",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = children,
	})
end

-- A place line (the medal and "Champion", a tier's sign and name) and its chips under it. `head` is RichText; `mark`
-- (R02b) stands before it as a picture with its glyph.
function RewardChips.place(s: Scope, order: number, head: string, chips: { Chip }, mark: Mark?): Instance
	return s:New("Frame")({
		Name = "Place",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			s:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundTransparency = 1,
				Text = head,
				RichText = true,
				TextWrapped = true,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				[Children] = if mark
					then {
						s:New("UIPadding")({ PaddingLeft = UDim.new(0, MARK + 6) }),
						ArtIcon(s, {
							Key = mark.art,
							Glyph = mark.glyph,
							GlyphColor = Theme.Paper.Heading,
							Position = UDim2.new(0, -(MARK + 6), 0.5, 0),
							AnchorPoint = Vector2.new(0, 0.5),
							Size = UDim2.fromOffset(MARK, MARK),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
						}),
					} :: any
					else nil,
			}),
			RewardChips.row(s, 2, chips, true),
		},
	})
end

-- The chips of a season or tournament reward (Data/Arena SeasonReward, TourneyReward): the title (with its days when
-- it lasts), the cosmetics, the Dragon Currency. `titleName` is the title's shown name.
function RewardChips.of(use: Use, reward: Reward, titleName: string?): { Chip }
	local chips: { Chip } = {}
	if reward.title and titleName then
		local text = if (reward.titleDays or 0) > 0
			then Text.get(use, "tourney.rewards.titleDays", { title = titleName, days = reward.titleDays })
			else titleName
		table.insert(chips, { kind = "title", text = text })
	end
	local cosmetics: { string } = reward.cosmetics or {}
	for _, id in cosmetics do
		local def = Cosmetics.get(id)
		table.insert(chips, { kind = "cosmetic", text = if def then Text.get(use, def.nameKey) else id, cosmetic = id })
	end
	if (reward.shards or 0) > 0 then
		local n = Format.number(reward.shards or 0)
		table.insert(
			chips,
			{ kind = "dragon", text = if reward.upTo then Text.get(use, "tourney.rewards.upTo", { n = n }) else n }
		)
	end
	if (reward.tokens or 0) > 0 then
		table.insert(chips, { kind = "token", text = Format.number(reward.tokens or 0) })
	end
	return chips
end

-- The arguments of "tourney.rewards.info" (the "i" of a tournament rewards card): the Champion's title days, the
-- tokens of every fighter.
function RewardChips.tourneyArgs(): { [string]: any }
	local days = 0
	for _, r in Arena.TOURNEY.rewards do
		if r.place == 1 then
			days = r.titleDays or 0
		end
	end
	return {
		days = days,
		tokens = Arena.TOURNEY.participantTokens,
		full = Arena.TOURNEY.fullAt,
		min = math.floor(Arena.TOURNEY.minShare * 100 + 0.5),
	}
end

-- The tournament's place rows (Data/Arena.TOURNEY.rewards) and the line of every fighter, LayoutOrder from `first`.
-- The place shards scale with the players at the start (Logic/Tourney.shardShare, owner 2026-12-11): with `players`
-- known (the count signed in the bracket) the chip shows the share it would pay now, otherwise "up to" the full sum.
function RewardChips.tourney(use: Use, s: Scope, first: number, players: number?): { Instance }
	local rows: { Instance } = {}
	for i, r in Arena.TOURNEY.rewards do
		local title = if r.title then TitleData.get(r.title) else nil
		local name = if r.place == 1
			then Text.get(use, "tourney.place.1")
			elseif r.place == 2 then Text.get(use, "tourney.place.2")
			else Text.get(use, "tourney.rewards.semis")
		local at = math.clamp(r.place, 1, #RewardChips.MEDALS)
		table.insert(
			rows,
			RewardChips.place(
				s,
				first + i - 1,
				name,
				RewardChips.of(use, {
					title = r.title,
					titleDays = r.titleDays,
					cosmetics = r.cosmetics,
					shards = if players
						then math.floor((r.shards or 0) * TourneyLogic.shardShare(players) + 0.5)
						else r.shards,
					upTo = players == nil,
				}, if title then Text.get(use, title.nameKey) else nil),
				{ glyph = RewardChips.MEDALS[at], art = RewardChips.MEDAL_ART[at] }
			)
		)
	end
	table.insert(
		rows,
		RewardChips.place(
			s,
			first + #Arena.TOURNEY.rewards,
			`{RewardChips.EVERYONE} {Text.get(use, "tourney.rewards.everyone")}`,
			{ { kind = "token", text = Format.number(Arena.TOURNEY.participantTokens) } }
		)
	)
	return rows
end

return table.freeze(RewardChips)
