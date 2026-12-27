--!strict
-- Rankings window (S124, DESIGN-17 §5; powroty/rankingi 2026-12-15, the owner accepted the audit). Five tabs on top
-- (Data/Leaderboards.tabs): Week (first, the window opens on it), Level, Guilds (by the week), Arena (1v1 and 3v3 with
-- a switch) and Fame (the Hall of Fame and the winners of the last weeks). Data comes from LeaderboardGet (the server
-- keeps a 5-minute cache), asked when the board changes and every Config.Leaderboard.clientPoll s while the window is
-- open; "this server only" when the shared stores are unavailable (DESIGN-17 §0.8).
--   * Week: the Diligence Points (Logic/WeekPoints). The card "Your week" (PC and a tablet on the right, a phone one
--     line over the list) reads the account's points live from State (account.weekPts), not from the 60 s poll: the
--     points, "≈ 5 h 47 min of good EXP gain", the place or "top N%", the bar of goals I-III with the green claim
--     button, the top-share title and the points left today. The list: the winners of the week before (a folded
--     Section on top), the podium with each place's reward, then 4..100 with the reward column (PC), the line of the
--     top share after the 10th. The window's title bar button switches "All / Guild" (the guild's members by their
--     week points, LeaderboardGuildWeek).
--   * Every score board pins the own row "You" under the list (the place, or "top N%" / the level outside the top).
--   * Rows: labels left, numbers right in fixed-width columns (owner 2026-12-15: nothing drifts), names truncate.
--   * Arena (2026-12-15 arena_ranking_wdr, audit arena_ranking P2/P3/P4): a "1 na 1 | 3 na 3" switch left of the
--     bracket strip in the filter row, a column of the tier crest of each rating (Components/TierCrest), the own row
--     with its crest and the matches still missing to be on the board, and the title's (i) with the arena's rules
--     (the Hall of Fame, 5 matches, the crest = the rank now).
--   * Fame: the Hall of Fame of a class (the strip) and a folded Section of the last weeks' top 3 (LeaderboardHistory).
-- Narrow state branches only (account.weekPts, character level / class / name), never the whole character.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Arena = require(ReplicatedStorage.Shared.Data.Arena)
local ArenaRules = require(ReplicatedStorage.Shared.Logic.ArenaRules)
local EmptyState = require(script.Parent.Parent.Components.EmptyState)
local Button = require(script.Parent.Parent.Components.Button)
local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Device)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local Leaderboard = require(ReplicatedStorage.Shared.Logic.Leaderboard)
local Leaderboards = require(ReplicatedStorage.Shared.Data.Leaderboards)
local LeadIcon = require(script.Parent.Parent.Components.LeadIcon)
local Lure = require(ReplicatedStorage.Shared.Logic.Lure)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local PhoneLayout = require(script.Parent.Parent.PhoneLayout)
local Section = require(script.Parent.Parent.Components.Section)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local TierCrest = require(script.Parent.Parent.Components.TierCrest)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WeekPoints = require(ReplicatedStorage.Shared.Logic.WeekPoints)
local Window = require(script.Parent.Parent.Components.Window)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children = Fusion.Children
local peek = Fusion.peek

type Scope = Fusion.Scope<typeof(Fusion)>
type Use = Fusion.Use

local INFO = 22
local ALL = "all" -- the filter value of the board without a class
local WEEK_ALL, WEEK_GUILD = "all", "guild"
local GUILD_POLL = 60 -- s between LeaderboardGuildWeek calls while the guild view is open
local HISTORY_POLL = 300

-- A cell of a row: `align` "right" for numbers (fixed width), `medal` draws places 1-3 as an iron plaque (S136).
-- 2026-12-15 arena_ranking_wdr: `crest` draws the cell as the crest of that arena tier.
type Cell = {
	text: string,
	width: number?,
	color: Color3?,
	bold: boolean?,
	rich: boolean?,
	medal: Color3?,
	right: boolean?,
	crest: string?,
}
local BAR_ROOM = 14 -- the scroll bar and a gap, kept free right of every row (the headings and the own row too)
local CREST_COL = 30 -- the arena's crest column
local CREST = 22 -- its crest's height

local function sortedTabs(): { Leaderboards.TabDef }
	local list = table.clone(Leaderboards.tabs)
	table.sort(list, function(a, b)
		return a.order < b.order
	end)
	return list
end

local function tabById(id: string): Leaderboards.TabDef?
	for _, tab in Leaderboards.tabs do
		if tab.id == id then
			return tab
		end
	end
	return nil
end

-- Filter values of a tab: the arena brackets; for a class filter "all" when the tab has a board without a class, then
-- the classes with a board.
local function filterValues(tab: Leaderboards.TabDef): { string }
	local out = {}
	if tab.filter == "arenaBracket" then
		for _, b in Arena.BRACKETS do
			table.insert(out, b.id)
		end
		return out
	end
	if tab.filter ~= "class" then
		return out
	end
	if Leaderboard.boardFor(tab, nil) then
		table.insert(out, ALL)
	end
	for _, class in Classes.order do
		if Leaderboard.boardFor(tab, class) then
			table.insert(out, class)
		end
	end
	return out
end

-- 2026-12-15 arena_ranking_wdr (audit P3): the arena modes of a tab with more than one board (the mode whose
-- Data/Arena board is one of the tab's), in Data/Arena.MODE_ORDER; empty for the other tabs.
local function modesOf(tab: Leaderboards.TabDef?): { string }
	local out = {}
	if not tab or #tab.boards < 2 then
		return out
	end
	for _, id in Arena.MODE_ORDER do
		local mode = Arena.MODES[id]
		if mode and mode.enabled and table.find(tab.boards, mode.board) then
			table.insert(out, id)
		end
	end
	return if #out > 1 then out else {}
end

-- The instance id the window reads: the arena board of the chosen mode (`mode`, a Data/Arena.MODES id) and bracket;
-- boards with parts (week, season) for the current period (the server clock with the /time offset).
local function boardOf(tab: Leaderboards.TabDef, filter: string, now: number, mode: string?): string?
	if tab.filter == "arenaBracket" then
		local def = if mode then Arena.MODES[mode] else nil
		return Leaderboard.boardFor(tab, filter, now, if def then def.board else nil)
	end
	local id = Leaderboard.boardFor(tab, if filter == ALL then nil else filter)
	if not id then
		return nil
	end
	local def = Leaderboards.get(id)
	if def and def.parts then
		return Leaderboard.instanceId(def, Leaderboard.partsAt(def, now))
	end
	return id
end

local function escape(text: string): string
	return (string.gsub(text, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }))
end

local function medalColor(rank: number): Color3?
	if rank == 1 then
		return Theme.Medal.Gold
	elseif rank == 2 then
		return Theme.Medal.Silver
	elseif rank == 3 then
		return Theme.Medal.Bronze
	end
	return nil
end

local function classText(use: Use, key: string?): string
	return if key and string.sub(key, 1, 1) == "@" then Text.get(use, string.sub(key, 2)) else ""
end

local function points(use: Use, score: number): string
	return Text.get(use, "leaderboard.pts", { n = Format.number(WeekPoints.whole(score)) })
end

-- The reward of a place on the week (Data/Leaderboards.WEEK_REWARDS), "" without one.
local function rewardText(use: Use, place: number): string
	local rewards = Leaderboards.WEEK_REWARDS
	local shards = rewards.shards[place]
	if shards then
		return Text.get(use, "leaderboard.reward.top", { n = shards })
	end
	if place >= rewards.band.from and place <= rewards.band.to then
		return Text.get(use, "leaderboard.reward.band", { n = rewards.band.shards })
	end
	return ""
end

-- AUD-postac2 (audyt postac-okno P6): `onClick` makes the row a button (a character row opens its profile).
local function line(
	scope: Scope,
	cells: { Cell },
	height: number,
	order: number,
	background: Color3?,
	onClick: (() -> ())?
): Instance
	local fixed = 0
	for _, cell in cells do
		fixed += cell.width or 0
	end
	local children: { any } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			Padding = UDim.new(0, 0),
		}),
		scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }),
	}
	if background then
		table.insert(children, scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }))
	end
	for i, cell in cells do
		if cell.crest then
			table.insert(
				children,
				scope:New("Frame")({
					LayoutOrder = i,
					Size = UDim2.new(0, cell.width or CREST_COL, 1, 0),
					BackgroundTransparency = 1,
					[Children] = TierCrest(scope, {
						Tier = cell.crest,
						Height = CREST,
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.fromScale(0, 0.5),
					}),
				})
			)
			continue
		end
		if cell.medal then
			table.insert(
				children,
				scope:New("Frame")({
					LayoutOrder = i,
					Size = UDim2.new(0, cell.width or 44, 1, 0),
					BackgroundTransparency = 1,
					[Children] = scope:New("TextLabel")({
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.fromScale(0, 0.5),
						Size = UDim2.fromOffset(36, 26),
						BackgroundColor3 = Theme.Iron.Raised,
						Text = cell.text,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = cell.medal,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Color = cell.medal,
								Thickness = Theme.Stroke.Thin,
							}),
						},
					}),
				})
			)
			continue
		end
		table.insert(
			children,
			scope:New("TextLabel")({
				LayoutOrder = i,
				Size = if cell.width then UDim2.new(0, cell.width, 1, 0) else UDim2.new(1, -(fixed + 16), 1, 0),
				BackgroundTransparency = 1,
				Text = cell.text,
				RichText = cell.rich == true,
				FontFace = if cell.bold then Theme.Fonts.BodyBold else Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = cell.color or Theme.Paper.Text,
				TextXAlignment = if cell.right then Enum.TextXAlignment.Right else Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[Children] = if cell.right then scope:New("UIPadding")({ PaddingRight = UDim.new(0, 6) }) else nil,
			})
		)
	end
	if onClick then
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, height),
			BackgroundColor3 = background or Theme.Paper.Surface,
			BackgroundTransparency = if background then 0 else 1,
			AutoButtonColor = false,
			Text = "",
			[Fusion.OnEvent("Activated")] = onClick,
			[Children] = children,
		})
	end
	return scope:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, height),
		BackgroundColor3 = background or Theme.Paper.Surface,
		BackgroundTransparency = if background then 0 else 1,
		[Children] = children,
	})
end

-- Column widths of one device: every row of a board uses the same, so numbers stand in one column.
type Widths = { rank: number, class: number, guild: number, level: number, score: number, reward: number }
local function widths(touch: boolean): Widths
	return {
		rank = if touch then 44 else 56,
		class = if touch then 0 else 130,
		guild = if touch then 0 else 80,
		level = if touch then 48 else 64,
		score = if touch then 92 else 110,
		reward = if touch then 0 else 96,
	}
end

local function headerCells(use: Use, format: string, touch: boolean, week: boolean): { Cell }
	local w = widths(touch)
	local muted = Theme.Paper.TextMuted
	local cells: { Cell } = { { text = Text.get(use, "leaderboard.col.rank"), width = w.rank, color = muted } }
	if format == "guild" then
		table.insert(cells, { text = Text.get(use, "leaderboard.col.guild"), color = muted })
		table.insert(
			cells,
			{ text = Text.get(use, "leaderboard.col.members"), width = w.level + 30, color = muted, right = true }
		)
		table.insert(
			cells,
			{ text = Text.get(use, "leaderboard.col.points"), width = w.score, color = muted, right = true }
		)
		return cells
	end
	if format == "rating" then
		table.insert(cells, { text = "", width = CREST_COL }) -- 2026-12-15 arena_ranking_wdr: the crest column
	end
	table.insert(cells, { text = Text.get(use, "leaderboard.col.name"), color = muted })
	if format == "date" then
		table.insert(
			cells,
			{ text = Text.get(use, "leaderboard.col.reached"), width = 130, color = muted, right = true }
		)
		return cells
	end
	if w.class > 0 then
		table.insert(cells, { text = Text.get(use, "leaderboard.col.class"), width = w.class, color = muted })
		table.insert(cells, { text = Text.get(use, "leaderboard.col.guild"), width = w.guild, color = muted })
	end
	-- the level board writes "42 (17%)" over the level and the score column: its heading ends where the numbers do
	table.insert(cells, {
		text = Text.get(use, "leaderboard.col.level"),
		width = if format == "level" then w.level + w.score else w.level,
		color = muted,
		right = true,
	})
	if format ~= "level" then
		local key = if format == "rating" then "leaderboard.col.rating" else "leaderboard.col.points"
		table.insert(cells, { text = Text.get(use, key), width = w.score, color = muted, right = true })
	end
	if week and w.reward > 0 then
		table.insert(
			cells,
			{ text = Text.get(use, "leaderboard.col.reward"), width = w.reward, color = muted, right = true }
		)
	end
	return cells
end

local function rowCells(use: Use, row: Leaderboard.Row, format: string, touch: boolean, week: boolean): { Cell }
	local w = widths(touch)
	local top = row.r <= 3
	local name = if row.n == "" then Text.get(use, "leaderboard.unknown") else row.n
	local nameText = escape(name)
	local cells: { Cell } = {
		{ text = tostring(row.r), width = w.rank, bold = top, medal = medalColor(row.r) },
	}
	if format == "guild" then
		local tag = if row.g then `<font color="{Theme.hex(Theme.Paper.TextMuted)}">[{escape(row.g)}]</font> ` else ""
		table.insert(cells, { text = tag .. nameText, bold = top, rich = true })
		table.insert(cells, { text = if row.m then Format.number(row.m) else "", width = w.level + 30, right = true })
		table.insert(cells, { text = points(use, row.s), width = w.score, bold = top, right = true })
		return cells
	end
	if touch and row.g then
		nameText ..= ` <font color="{Theme.hex(Theme.Paper.TextMuted)}">[{escape(row.g)}]</font>`
	end
	if format == "rating" then
		-- 2026-12-15 arena_ranking_wdr (audit P2): the crest of the rating's tier (the rank now)
		table.insert(cells, { text = "", width = CREST_COL, crest = ArenaRules.tierOf(row.s) })
	end
	table.insert(cells, { text = nameText, bold = top or row.mine == true, rich = true })
	if format == "date" then
		local parts = Leaderboard.dateParts(row.at or row.s)
		table.insert(cells, { text = Text.get(use, "leaderboard.date", parts), width = 130, right = true })
		return cells
	end
	if w.class > 0 then
		table.insert(cells, { text = classText(use, row.c), width = w.class })
		table.insert(
			cells,
			{ text = if row.g then `[{row.g}]` else "", width = w.guild, color = Theme.Paper.TextMuted }
		)
	end
	local level = if format == "level" and row.p
		then Text.get(use, "leaderboard.levelPct", { level = row.l or 1, pct = row.p })
		elseif not row.l then ""
		elseif touch then Text.get(use, "hud.level", { level = row.l }) -- a phone has no column headings
		else tostring(row.l)
	table.insert(cells, {
		text = level,
		width = if format == "level" then w.level + w.score else w.level,
		right = true,
		bold = format == "level" and top,
	})
	if format == "rating" then
		table.insert(cells, { text = Format.number(row.s), width = w.score, bold = top, right = true })
	elseif format == "points" then
		table.insert(cells, { text = points(use, row.s), width = w.score, bold = top, right = true })
	end
	if week and w.reward > 0 then
		table.insert(
			cells,
			{ text = rewardText(use, row.r), width = w.reward, color = Theme.Paper.Heading, right = true }
		)
	end
	return cells
end

local function scoreText(use: Use, row: Leaderboard.Row, format: string): string
	if format == "level" then
		return Text.get(use, "leaderboard.podium.level", { level = row.l or row.s })
	elseif format == "rating" then
		return Text.get(use, "leaderboard.podium.rating", { rating = Format.number(row.s) })
	end
	return points(use, row.s)
end

-- The first three as a podium (S156), the winner in the middle and highest; the week adds each place's reward.
local PODIUM = { 2, 1, 3 }
local PODIUM_HEIGHT = { 0.82, 1, 0.7 }
local function podium(
	scope: Scope,
	use: Use,
	rows: { Leaderboard.Row },
	format: string,
	touch: boolean,
	room: number,
	week: boolean
): Instance
	local cards: { any } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			HorizontalAlignment = Enum.HorizontalAlignment.Center,
			VerticalAlignment = Enum.VerticalAlignment.Bottom,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 10),
		}),
	}
	for slot, rank in PODIUM do
		local row = rows[rank]
		if not row then
			continue
		end
		local medal = medalColor(rank) or Theme.Iron.Text
		local name = if row.n == "" then Text.get(use, "leaderboard.unknown") else row.n
		if format == "guild" and row.g then
			name = `[{row.g}] {name}`
		end
		local class = classText(use, row.c)
		local sub = if class ~= "" and not touch
			then `{class}  ·  {scoreText(use, row, format)}`
			else scoreText(use, row, format)
		local reward = if week then rewardText(use, rank) else ""
		table.insert(
			cards,
			scope:New("Frame")({
				LayoutOrder = slot,
				Size = UDim2.new(0.3, 0, PODIUM_HEIGHT[slot], -4),
				BackgroundColor3 = if row.mine then Theme.Iron.Selected else Theme.Iron.Raised,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = medal,
						Thickness = if rank == 1 then Theme.Stroke.Thick else Theme.Stroke.Normal,
					}),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 6),
						PaddingRight = UDim.new(0, 6),
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
					}),
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Vertical,
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					scope:New("TextLabel")({
						LayoutOrder = 1,
						Size = UDim2.new(1, 0, 0, if rank == 1 then 30 else 24),
						BackgroundTransparency = 1,
						Text = tostring(rank),
						FontFace = Theme.Fonts.Display,
						TextSize = if rank == 1 then Theme.TextSize.Title else Theme.TextSize.Large,
						TextColor3 = medal,
					}),
					scope:New("TextLabel")({
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, 22),
						BackgroundTransparency = 1,
						Text = name,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = if touch then Theme.TextSize.Small else Theme.TextSize.Body,
						TextColor3 = Theme.Iron.Text,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						LayoutOrder = 3,
						Size = UDim2.new(1, 0, 0, 18),
						BackgroundTransparency = 1,
						Text = sub,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Iron.TextMuted,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					scope:New("TextLabel")({
						LayoutOrder = 4,
						Size = UDim2.new(1, 0, 0, 18),
						BackgroundTransparency = 1,
						Visible = reward ~= "",
						Text = reward,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = medal,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
				},
			})
		)
	end
	return scope:New("Frame")({
		Name = "Podium",
		LayoutOrder = 0,
		Size = UDim2.new(1, 0, 0, room),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIPadding")({ PaddingBottom = UDim.new(0, 8) }),
			scope:New("Frame")({
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = cards,
			}),
		},
	})
end

local function freeCells(use: Use, rank: number, touch: boolean): { Cell }
	local muted = Theme.Paper.TextMuted
	return {
		{ text = tostring(rank), width = widths(touch).rank, color = muted },
		{ text = Text.get(use, "leaderboard.hof.free"), color = muted },
		{ text = "", width = 130 },
	}
end

local function filterLabel(use: Use, tab: Leaderboards.TabDef, value: string): string
	if tab.filter == "arenaBracket" then
		local b = Arena.bracket(value)
		return if b then `{b.min}–{b.max}` else "?"
	elseif value == ALL then
		return Text.get(use, "leaderboard.filter.all")
	end
	return Text.get(use, `class.{value}.name`)
end

-- The pinned own line of a board other than the week (one text).
local function meText(use: Use, snap: Leaderboard.Snapshot): string
	local me = snap.me
	if not me then
		return ""
	end
	if me.hidden then
		return Text.get(use, "leaderboard.meHidden")
	end
	if snap.format == "date" then
		if me.r then
			return Text.get(use, "leaderboard.hof.mine", { n = me.r })
		end
		return Text.get(use, "leaderboard.hof.left", { n = me.left or 0 })
	end
	if snap.format == "guild" then
		if me.none then
			return Text.get(use, "leaderboard.guild.none")
		end
		if me.r then
			return Text.get(use, "leaderboard.guild.yours", { rank = me.r, score = points(use, me.s or 0) })
		end
		return Text.get(use, "leaderboard.guild.outside", { score = points(use, me.s or 0) })
	end
	if snap.format == "rating" then
		if me.below then
			return Text.get(use, "arena.bracket.none", { level = me.below })
		end
		if me.need then
			-- 2026-12-15 arena_ranking_wdr (audit P4): on the board from the 5th rated match of the mode
			return Text.get(use, "leaderboard.arena.need", { rating = me.s or 0, n = me.need })
		end
		if me.r then
			return Text.get(use, "leaderboard.arena.you", { rank = me.r, rating = me.s or 0 })
		end
		return Text.get(use, "leaderboard.arena.outside", { rating = me.s or 0 })
	end
	if me.below then
		return Text.get(use, "leaderboard.meBelow", { level = me.below })
	end
	if me.r then
		return Text.get(use, "leaderboard.me", { rank = me.r })
	end
	if me.l then
		return Text.get(use, "leaderboard.meOutside", { level = me.l, pct = me.p or 100 })
	end
	return ""
end

-- AUD-postac2 (audyt postac-okno P6): what the window may open (RankingsController).
export type Props = { OpenProfile: ((userId: number, slot: string?) -> ())? }

local function RankingsWindow(scope: Scope, props: Props?): Window.Parts
	local touch = Device.Touch
	-- a character row (not the own one) opens that character's profile
	local function profileOf(row: Leaderboard.Row): (() -> ())?
		local open = props and props.OpenProfile
		local user = row.u
		if not open or type(user) ~= "number" or row.mine then
			return nil
		end
		return function()
			Sounds.play("click")
			open(user, if row.k ~= "w" then row.k else nil)
		end
	end
	local compact = PhoneLayout.Compact
	local tabs = sortedTabs()
	local myClass = State.Value({ "character", "class" })
	local myLevel = State.Value({ "character", "level" })
	local myName = State.Value({ "character", "name" })
	local weekState = State.Value({ "account", "weekPts" })
	local selected = scope:Value(if tabs[1] then tabs[1].id else "")
	local filter = scope:Value(ALL)
	local arenaMode = scope:Value(Arena.MODE_ORDER[1]) -- 2026-12-15 arena_ranking_wdr: the arena tab's mode
	local weekView = scope:Value(WEEK_ALL)
	local snapshots = scope:Value({} :: { [string]: Leaderboard.Snapshot })
	local guildRows = scope:Value(nil :: { Leaderboard.Row }?)
	local guildError = scope:Value(nil :: string?)
	local history = scope:Value({} :: { { week: number, rows: { Leaderboard.Row } } })
	local claiming = scope:Value(false)
	local now = scope:Value(Workspace:GetServerTimeNow())
	local asked: { [string]: number } = {}
	local guildAsked = -math.huge
	local historyAsked = -math.huge
	local alive = true
	table.insert(scope, function()
		alive = false
	end)

	local function resetFilter(tabId: string)
		local tab = tabById(tabId)
		if not tab then
			return
		end
		local values = filterValues(tab)
		if tab.filter == "arenaBracket" then
			local level = peek(myLevel)
			filter:set(ArenaRules.bracketOf(if type(level) == "number" then level else 1) or values[1])
		elseif table.find(values, ALL) then
			filter:set(ALL)
		else
			local class = peek(myClass)
			filter:set(if type(class) == "string" and table.find(values, class) then class else values[1] or ALL)
		end
	end
	resetFilter(peek(selected))

	-- `clock` follows the server clock with the /time offset (the week board changes at Monday 00:00 UTC)
	local clock = scope:Value(Clock.now())
	local current = scope:Computed(function(use): string?
		local tab = tabById(use(selected))
		return if tab then boardOf(tab, use(filter), use(clock), use(arenaMode)) else nil
	end)
	-- 2026-12-15 arena_ranking_wdr: the modes of the chosen tab (the arena: "1v1", "3v3"; else none)
	local modes = scope:Computed(function(use): { string }
		return modesOf(tabById(use(selected)))
	end)
	local hasModes = scope:Computed(function(use): boolean
		return #use(modes) > 0
	end)
	local isWeek = scope:Computed(function(use): boolean
		return use(selected) == "week"
	end)
	local guildView = scope:Computed(function(use): boolean
		return use(isWeek) and use(weekView) == WEEK_GUILD
	end)

	local function load(id: string?, force: boolean?)
		if not id then
			return
		end
		local last = asked[id]
		if not force and last and os.clock() - last < Config.Leaderboard.clientPoll then
			return
		end
		asked[id] = os.clock()
		task.spawn(function()
			local ok, data = Net.Invoke("LeaderboardGet", id)
			if not alive then
				return
			end
			if ok and type(data) == "table" then
				local copy = table.clone(peek(snapshots))
				copy[id] = data :: any
				snapshots:set(copy)
				if data.loading then
					asked[id] = os.clock() - Config.Leaderboard.clientPoll + 5
				end
			else
				asked[id] = nil
				Sounds.play("error")
				Toast.push(Text.now(if type(data) == "string" then data else "error.internal"), "error")
			end
		end)
	end

	-- The "Guild" view of the week: the members by their week points (no toast for "no guild": the view says it).
	local function loadGuild(force: boolean?)
		if not force and os.clock() - guildAsked < GUILD_POLL then
			return
		end
		guildAsked = os.clock()
		task.spawn(function()
			local ok, data = Net.Invoke("LeaderboardGuildWeek")
			if not alive then
				return
			end
			if ok and type(data) == "table" then
				guildRows:set(data :: any)
				guildError:set(nil)
			else
				guildRows:set({})
				guildError:set(if type(data) == "string" then data else "error.internal")
			end
		end)
	end

	local function loadHistory()
		if os.clock() - historyAsked < HISTORY_POLL then
			return
		end
		historyAsked = os.clock()
		task.spawn(function()
			local ok, data = Net.Invoke("LeaderboardHistory")
			if alive and ok and type(data) == "table" then
				history:set(data :: any)
			end
		end)
	end

	scope:Observer(selected):onChange(function()
		resetFilter(peek(selected))
		if peek(selected) == "hof" then
			loadHistory()
		end
	end)
	scope:Observer(current):onBind(function()
		load(peek(current))
	end)
	scope:Observer(guildView):onChange(function()
		if peek(guildView) then
			loadGuild(true)
		end
	end)
	task.spawn(function()
		local elapsed = 0
		while alive do
			task.wait(5)
			if not alive then
				break
			end
			now:set(Workspace:GetServerTimeNow())
			clock:set(Clock.now())
			elapsed += 5
			local id = peek(current)
			if elapsed >= Config.Leaderboard.clientPoll then
				elapsed = 0
				load(id, true)
				if peek(guildView) then
					loadGuild()
				end
			elseif id then
				local snap = peek(snapshots)[id]
				if snap == nil or snap.loading then
					load(id)
				end
			end
		end
	end)

	local snapshot = scope:Computed(function(use): Leaderboard.Snapshot?
		local id = use(current)
		return if id then use(snapshots)[id] else nil
	end)
	local boardDef = scope:Computed(function(use): Leaderboard.BoardDef?
		local id = use(current)
		return if id then (Leaderboard.resolve(id)) else nil
	end)

	-- The account's week, live from State (the card and the pinned row never wait for the 60 s poll).
	local week = scope:Computed(function(use): number
		return Time.weekNumber(use(clock))
	end)
	local myWeek = scope:Computed(function(use): WeekPoints.State
		return WeekPoints.roll(WeekPoints.sanitize(use(weekState)), use(week))
	end)
	local myScore = scope:Computed(function(use): number
		return WeekPoints.score(use(myWeek), use(week))
	end)
	local claimable = scope:Computed(function(use): number?
		return WeekPoints.claimable(use(myWeek), use(week))
	end)

	local function claim()
		local tier = peek(claimable)
		if not tier or peek(claiming) then
			return
		end
		claiming:set(true)
		task.spawn(function()
			local ok, data = Net.Invoke("LeaderboardClaim", tier)
			if not alive then
				return
			end
			claiming:set(false)
			if ok and type(data) == "table" then
				Sounds.play("reward")
				Toast.push(
					Text.now(
						if data.mailed then "leaderboard.week.claimedMail" else "leaderboard.week.claimed",
						{ n = tier }
					),
					"success"
				)
			else
				NetCall.fail(if type(data) == "string" then data else nil)
			end
		end)
	end

	local tabList = {}
	for _, tab in tabs do
		table.insert(tabList, { id = tab.id, label = Text.T(scope, tab.nameKey) })
	end

	local endsIn = scope:Computed(function(use): string
		local def = use(boardDef)
		local left: number? = nil
		if def and def.parts and def.parts[1] == "week" then
			left = Leaderboard.weekEndsIn(use(clock))
		elseif def and def.format == "rating" then
			left = ArenaRules.seasonEndsAt(ArenaRules.seasonOf(use(clock))) - use(clock)
		end
		if not left then
			return ""
		end
		return Text.get(use, "leaderboard.endsIn", { time = Text.get(use, Lure.timeKey(left)) })
	end)
	-- When the board was read, and the warning of a board of this server only (rich text).
	local updated = scope:Computed(function(use): string
		local snap = use(snapshot)
		if not snap or snap.loading then
			return ""
		end
		local age = use(now) - snap.at
		local text = if age < 60
			then Text.get(use, "leaderboard.updatedNow")
			else Text.get(use, "leaderboard.updated", { time = Format.time(age) })
		if snap.mode == "local" then
			local warning = Theme.Paper.Warning:ToHex()
			-- the warning first: its sign stands at the line's start
			return `<font color="#{warning}">{escape(Text.get(use, "leaderboard.local"))}</font>   {escape(text)}`
		end
		return escape(text)
	end)
	-- What the title's (i) explains: the board's rules (the week: points, the daily cap, the rewards, the refresh).
	local info = scope:Computed(function(use): string
		local def = use(boardDef)
		local parts: { string } = {}
		if def and def.id == "week" then
			local r = Leaderboards.WEEK_REWARDS
			table.insert(
				parts,
				escape(Text.get(use, "leaderboard.week.rules", {
					min = Leaderboards.WEEK_POINTS.minLevel,
					cap = Leaderboards.WEEK_POINTS.dayCap,
					first = r.shards[1],
					second = r.shards[2],
					third = r.shards[3],
					band = r.band.shards,
					from = r.band.from,
					to = r.band.to,
					title = Text.get(use, "title." .. r.title),
					pct = r.topPct,
					top = Text.get(use, "title." .. r.topTitle),
					days = r.titleDays,
				}))
			)
		elseif def and def.format == "guild" then
			table.insert(parts, escape(Text.get(use, "leaderboard.guild.hint", { n = Config.Leaderboard.guildTop })))
		elseif def and def.format == "date" then
			table.insert(
				parts,
				escape(Text.get(use, "leaderboard.hof.hint", { n = Leaderboards.HOF_SIZE, level = Config.MaxLevel }))
			)
		elseif def and def.format == "rating" then
			-- 2026-12-15 arena_ranking_wdr (audit P3): the arena board's rules
			table.insert(
				parts,
				escape(
					Text.get(use, "leaderboard.arena.info", { n = Config.Arena.hofSize, min = Arena.seasonMinPlayed })
				)
			)
		end
		if use(updated) ~= "" then
			table.insert(parts, use(updated))
		end
		return table.concat(parts, "\n\n")
	end)
	local hasFilter = scope:Computed(function(use): boolean
		local tab = tabById(use(selected))
		return tab ~= nil and #filterValues(tab) > 1
	end)
	local layout = scope:Computed(function(use): WorldLayout.Rankings
		local device: WorldLayout.Device = WorldLayout.device(use(touch) == true, use(compact))
		return WorldLayout.rankings(WorldLayout.CHROME, device, use(hasFilter), false, use(isWeek), use(hasModes))
	end)

	local filterStrip = scope:Computed(function(use, s: Scope): any
		local tab = tabById(use(selected))
		local values: { string } = if tab then filterValues(tab) else {}
		if #values <= 1 then
			return nil
		end
		local list = {}
		for _, value in values do
			local label = s:Computed(function(use2): string
				return if tab then filterLabel(use2, tab, value) else value
			end)
			list[#list + 1] = { id = value, label = label }
		end
		-- 2026-12-15 arena_ranking_wdr: right of the mode switch when the tab has one
		local shift = if #use(modes) > 0 then WorldLayout.MODE_SWITCH.width + 8 else 0
		return Tabs(s, {
			Tabs = list,
			Selected = filter,
			Scroll = true,
			Size = UDim2.new(1, -shift, 1, 0),
			Position = UDim2.fromOffset(shift, 0),
		})
	end)
	-- 2026-12-15 arena_ranking_wdr (audit P3): "1 na 1 | 3 na 3" of the arena tab, a strip of two tabs left of the
	-- brackets in the filter row (every device: the filter row is on a phone too since powroty/rankingi)
	local modeSwitch = scope:Computed(function(use, s: Scope): any
		local list = {}
		for _, id in use(modes) do
			table.insert(list, { id = id, label = Text.T(s, `arena.mode.{id}`) })
		end
		if #list == 0 then
			return nil
		end
		return Tabs(s, { Tabs = list, Selected = arenaMode, Size = UDim2.fromScale(1, 1) })
	end)
	-- 2026-12-15 arena_ranking_wdr: the crest of the own rating under an arena board (nil elsewhere)
	local myCrest = scope:Computed(function(use): string?
		local snap = use(snapshot)
		local me = if snap and snap.format == "rating" then snap.me else nil
		return if me and me.s and not me.hidden then ArenaRules.tierOf(me.s) else nil
	end)
	-- The title bar button: the week's "All / Guild" (two values: one press switches). The arena's modes are the
	-- switch in the filter row (arena_ranking_wdr).
	local headerAction: Window.HeaderAction = {
		Name = "BoardSwitch",
		Text = scope:Computed(function(use): string
			local tab = use(selected)
			if tab == "week" then
				local name = Text.get(
					use,
					if use(weekView) == WEEK_GUILD then "leaderboard.week.view.guild" else "leaderboard.week.view.all"
				)
				return `{name} ▼`
			end
			return ""
		end),
		Visible = scope:Computed(function(use): boolean
			return use(selected) == "week"
		end),
		OnClick = function()
			if peek(selected) == "week" then
				weekView:set(if peek(weekView) == WEEK_GUILD then WEEK_ALL else WEEK_GUILD)
			end
		end,
	}

	-- The goal bar: the share of the last goal reached, with marks at each goal.
	local function goalBar(s: Scope, height: number): Instance
		local tiers = Leaderboards.WEEK_TIERS
		local full = tiers[#tiers].points * WeekPoints.SCALE
		local marks: { any } = {}
		for i, tier in tiers do
			local x = tier.points * WeekPoints.SCALE / full
			table.insert(
				marks,
				s:New("TextLabel")({
					AnchorPoint = Vector2.new(if i == #tiers then 1 else 0.5, 0.5),
					Position = UDim2.fromScale(x, 0.5),
					Size = UDim2.fromOffset(height + 6, height + 6),
					BackgroundColor3 = s:Computed(function(use): Color3
						return if use(myScore) >= tier.points * WeekPoints.SCALE
							then Theme.Paper.Success
							else Theme.Paper.Sunken
					end),
					Text = ({ "I", "II", "III" })[i] or tostring(i),
					FontFace = Theme.Fonts.BodyBold,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.Paper.Text,
					ZIndex = 3,
					[Children] = {
						s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						s:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
					},
				})
			)
		end
		return s:New("Frame")({
			Name = "GoalBar",
			Size = UDim2.new(1, 0, 0, height),
			BackgroundColor3 = Theme.Resource.Track,
			[Children] = {
				s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				s:New("Frame")({
					Size = s:Computed(function(use): UDim2
						return UDim2.fromScale(math.clamp(use(myScore) / full, 0, 1), 1)
					end),
					BackgroundColor3 = Theme.Resource.Exp,
					[Children] = s:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
				}),
				marks :: any,
			},
		})
	end

	-- The place or the share of the account this week, for the card and the pinned row.
	local function standing(use: Use): string
		local snap = use(snapshot)
		local me = if snap and snap.format == "points" then snap.me else nil
		local level = use(myLevel)
		if type(level) == "number" and level < Leaderboards.WEEK_POINTS.minLevel then
			return Text.get(use, "leaderboard.week.below", { level = Leaderboards.WEEK_POINTS.minLevel })
		end
		if me and me.hidden then
			return Text.get(use, "leaderboard.meHidden")
		end
		if use(myScore) <= 0 then
			return Text.get(use, "leaderboard.week.unranked")
		end
		if me and me.r then
			return Text.get(use, "leaderboard.week.place", { rank = me.r })
		end
		if me and me.pct then
			return Text.get(use, "leaderboard.week.pct", { pct = me.pct })
		end
		return Text.get(use, "leaderboard.week.outside")
	end

	local function hoursText(use: Use): string
		local minutes = WeekPoints.whole(use(myScore))
		return Text.get(use, "leaderboard.week.hours", { h = minutes // 60, m = string.format("%02d", minutes % 60) })
	end

	local function claimButton(s: Scope, size: UDim2, order: number, anchor: Vector2?, position: UDim2?): Instance
		return Button(s, {
			Name = "Claim",
			LayoutOrder = order,
			Size = size,
			AnchorPoint = anchor,
			Position = position,
			Variant = "primary",
			Text = s:Computed(function(use): string
				local tier = use(claimable)
				return if tier
					then Text.get(use, "leaderboard.week.claim", { n = ({ "I", "II", "III" })[tier] or tier })
					else ""
			end),
			Visible = s:Computed(function(use): boolean
				return use(claimable) ~= nil
			end),
			Disabled = claiming,
			OnClick = claim,
		})
	end

	local function small(s: Scope, props: { [string]: any }): Instance
		local base: { [string]: any } = {
			BackgroundTransparency = 1,
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
			Size = UDim2.new(1, 0, 0, INFO),
		}
		for k, v in props do
			base[k] = v
		end
		return s:New("TextLabel")(base)
	end

	-- The goals of the card: "I · 120 pkt · gold and potions" with ✓ when claimed, and the top-share title.
	local function goalRows(s: Scope, startOrder: number): { Instance }
		local out = {}
		for i, tier in Leaderboards.WEEK_TIERS do
			table.insert(
				out,
				s:New("Frame")({
					LayoutOrder = startOrder + i,
					Size = UDim2.new(1, 0, 0, INFO),
					BackgroundTransparency = 1,
					[Children] = {
						small(s, {
							Size = UDim2.new(1, -64, 1, 0),
							Text = s:Computed(function(use): string
								return Text.get(use, "leaderboard.week.goal", {
									n = ({ "I", "II", "III" })[i] or i,
									what = Text.get(use, `leaderboard.week.goal{i}`),
								})
							end),
							TextColor3 = s:Computed(function(use): Color3
								return if use(myWeek).got >= i then Theme.Paper.TextMuted else Theme.Paper.Text
							end),
						}),
						small(s, {
							AnchorPoint = Vector2.new(1, 0),
							Position = UDim2.fromScale(1, 0),
							Size = UDim2.new(0, 64, 1, 0),
							TextXAlignment = Enum.TextXAlignment.Right,
							Text = s:Computed(function(use): string
								if use(myWeek).got >= i then
									return "✓"
								end
								return Text.get(use, "leaderboard.pts", { n = tier.points })
							end),
							FontFace = Theme.Fonts.BodyBold,
							TextColor3 = s:Computed(function(use): Color3
								return if use(myWeek).got >= i then Theme.Paper.Success else Theme.Paper.Text
							end),
						}),
					},
				})
			)
		end
		table.insert(
			out,
			small(s, {
				LayoutOrder = startOrder + #Leaderboards.WEEK_TIERS + 1,
				Text = s:Computed(function(use): string
					local r = Leaderboards.WEEK_REWARDS
					local snap = use(snapshot)
					local me = if snap and snap.format == "points" then snap.me else nil
					local title = Text.get(use, "title." .. r.topTitle)
					if me and me.toTop and me.toTop > 0 then
						return Text.get(use, "leaderboard.week.toTop", {
							pct = r.topPct,
							title = title,
							n = Format.number(math.ceil(me.toTop / WeekPoints.SCALE)),
						})
					end
					return Text.get(use, "leaderboard.week.topGoal", { pct = r.topPct, title = title })
				end),
				TextColor3 = Theme.Paper.Heading,
			})
		)
		return out
	end

	-- PC and a tablet: the winners of the week before, folded at the bottom of the card (a phone: on top of the list).
	local cardLastWeek = scope:Computed(function(use, s: Scope): Instance?
		local snap = use(snapshot)
		local last = if snap then snap.last else nil
		if not last or #last.rows == 0 then
			return nil
		end
		return Section.new(s, {
			Id = "rankLastWeek",
			Title = Text.T(s, "leaderboard.week.lastWinners"),
			Summary = s:Computed(function(): string
				local first = last.rows[1]
				return if first then `1. {first.n}` else ""
			end),
			LayoutOrder = 30,
			Build = function(s2: Scope): any
				local out: { any } = {
					s2:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
				}
				for i, row in last.rows do
					table.insert(
						out,
						s2:New("Frame")({
							LayoutOrder = i,
							Size = UDim2.new(1, 0, 0, INFO),
							BackgroundTransparency = 1,
							[Children] = {
								small(s2, { Size = UDim2.new(1, -84, 1, 0), Text = `{row.r}. {row.n}` }),
								small(s2, {
									AnchorPoint = Vector2.new(1, 0),
									Position = UDim2.fromScale(1, 0),
									Size = UDim2.new(0, 80, 1, 0),
									TextXAlignment = Enum.TextXAlignment.Right,
									Text = s2:Computed(function(use2): string
										return points(use2, row.s)
									end),
								}),
							},
						})
					)
				end
				return out
			end,
		})
	end)

	-- PC and a tablet: the card "Your week" on the right of the week's list (scrolls when the winners are open).
	local card = scope:New("ScrollingFrame")({
		Name = "WeekCard",
		BorderSizePixel = 0,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		ScrollingDirection = Enum.ScrollingDirection.Y,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		AnchorPoint = Vector2.new(1, 0),
		Position = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(layout).headTop)
		end),
		Size = scope:Computed(function(use): UDim2
			local l = use(layout)
			return UDim2.new(0, l.card, 1, -(l.headTop + l.footer))
		end),
		Visible = scope:Computed(function(use): boolean
			return use(layout).card > 0
		end),
		BackgroundTransparency = 1,
		-- UI review 2: the card is as high as its text, the scroll round it takes what does not fit
		[Children] = {
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Stroke.Thin),
				PaddingBottom = UDim.new(0, Theme.Stroke.Thin),
				PaddingLeft = UDim.new(0, Theme.Stroke.Thin),
				PaddingRight = UDim.new(0, Theme.Stroke.Thin),
			}),
			scope:New("Frame")({
				Name = "Card",
				Size = UDim2.fromScale(1, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				BackgroundColor3 = Theme.Paper.Raised,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Medium }),
					scope:New("UIStroke")({ Color = Theme.Paper.Border, Thickness = Theme.Stroke.Thin }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 10),
						PaddingRight = UDim.new(0, 10),
						PaddingTop = UDim.new(0, 8),
						PaddingBottom = UDim.new(0, 8),
					}),
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
					small(scope, {
						LayoutOrder = 1,
						Text = Text.T(scope, "leaderboard.week.card"),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Body,
						TextColor3 = Theme.Paper.Heading,
					}),
					small(scope, {
						LayoutOrder = 2,
						Size = UDim2.new(1, 0, 0, 34),
						Text = scope:Computed(function(use): string
							return points(use, use(myScore))
						end),
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Title,
					}),
					small(scope, {
						LayoutOrder = 3,
						Visible = scope:Computed(function(use): boolean
							return use(myScore) > 0
						end),
						Text = scope:Computed(hoursText),
						TextColor3 = Theme.Paper.TextMuted,
					}),
					small(scope, {
						LayoutOrder = 4,
						-- UI review 2: with no points the "0" above and the list's own row say it already
						Visible = scope:Computed(function(use): boolean
							return standing(use) ~= Text.get(use, "leaderboard.week.unranked")
						end),
						Text = scope:Computed(standing),
						FontFace = Theme.Fonts.BodyBold,
					}),
					scope:New("Frame")({
						LayoutOrder = 5,
						Size = UDim2.new(1, 0, 0, 24),
						BackgroundTransparency = 1,
						[Children] = scope:New("Frame")({
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.new(0, 4, 0.5, 0),
							Size = UDim2.new(1, -8, 0, 10),
							BackgroundTransparency = 1,
							[Children] = goalBar(scope, 10),
						}),
					}),
					goalRows(scope, 10) :: any,
					small(scope, {
						LayoutOrder = 20,
						Text = scope:Computed(function(use): string
							local left = WeekPoints.leftToday(use(myWeek), use(clock))
							return if left > 0
								then Text.get(use, "leaderboard.week.today", { n = left })
								else Text.get(use, "leaderboard.week.todayFull")
						end),
						TextColor3 = Theme.Paper.TextMuted,
					}),
					claimButton(scope, UDim2.new(1, 0, 0, Theme.Size.MinTouch), 6),
					cardLastWeek :: any,
				},
			}),
		},
	})

	-- The rows of the board (the scrolling list).
	local rowsList = scope:Computed(function(use, s: Scope): { any }
		local snap = use(snapshot)
		local isTouch = use(touch)
		local def = use(boardDef)
		local format = if snap then snap.format elseif def then def.format else "level"
		local week = def ~= nil and def.id == "week"
		local items: { any } = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 2) }),
		}
		local l = use(layout)
		local rowHeight = l.list.row
		local function note(key: string, args: { [string]: any }?, order: number)
			table.insert(
				items,
				line(s, { { text = Text.get(use, key, args), color = Theme.Paper.TextMuted } }, rowHeight, order)
			)
		end
		local function nobody(): Instance
			return EmptyState(s, {
				Key = UiArt.hudIcon("rankings"),
				Text = Text.get(use, "leaderboard.empty"),
				Hint = if week then Text.get(use, "leaderboard.week.empty.hint") else nil,
				Size = UDim2.new(1, 0, 0, math.max(120, rowHeight * 3)),
				LayoutOrder = 1,
			})
		end
		-- the week's guild view: the members of the player's guild by their week points
		if week and use(guildView) then
			local rows = use(guildRows)
			local err = use(guildError)
			if err then
				note(err, nil, 1)
			elseif not rows then
				note("leaderboard.loading", nil, 1)
			elseif #rows == 0 then
				table.insert(items, nobody())
			else
				for i, row in rows do
					local background = if row.mine
						then Theme.Paper.Hover
						elseif i % 2 == 0 then Theme.Paper.Raised
						else nil
					table.insert(
						items,
						line(s, rowCells(use, row, "points", isTouch, false), rowHeight, i, background, profileOf(row))
					)
				end
			end
			return items
		end
		if not snap or (snap.loading and #snap.rows == 0) then
			note("leaderboard.loading", nil, 1)
			return items
		end
		-- the winners of the week before, folded on top on a phone (powroty/rankingi: not under a hundred rows; PC and
		-- a tablet show them in the card)
		local last = snap.last
		if week and l.card == 0 and last and #last.rows > 0 then
			table.insert(
				items,
				Section.new(s, {
					Id = "rankLastWeek",
					Title = Text.T(s, "leaderboard.week.lastWinners"),
					Summary = s:Computed(function(use2): string
						local first = last.rows[1]
						return if first then `1. {first.n}  ·  {points(use2, first.s)}` else ""
					end),
					LayoutOrder = -2,
					Build = function(s2: Scope): any
						local out: { any } = {}
						for i, row in last.rows do
							table.insert(
								out,
								line(s2, rowCells(use, row, "points", isTouch, true), rowHeight, i, Theme.Paper.Raised)
							)
						end
						return out
					end,
				})
			)
		end
		-- a phone has no podium (rows 1-3 stay in the table: the short landscape screen keeps two rows)
		local hasPodium = format ~= "date" and #snap.rows > 0 and l.podium > 0
		if hasPodium then
			table.insert(
				items,
				Section.new(s, {
					Id = "rankPodium",
					Title = Text.T(s, "leaderboard.podium"),
					LayoutOrder = 0,
					Children = { podium(s, use, snap.rows, format, isTouch, l.podium, week) },
				})
			)
		end
		-- a folded podium (phone default) hides the cards, so then the table keeps 1-3
		local skipTop = hasPodium and use(Section.Open("rankPodium"))
		local me = snap.me
		local cut = if week and me then me.cut else nil
		local cutShown = false
		for i, row in snap.rows do
			if cut and not cutShown and row.s < cut then
				cutShown = true
				note("leaderboard.week.cut", {
					pct = Leaderboards.WEEK_REWARDS.topPct,
					n = Format.number(WeekPoints.whole(cut)),
				}, i * 2 - 1)
			end
			if skipTop and i <= #PODIUM then
				continue
			end
			local background = if row.mine then Theme.Paper.Hover elseif i % 2 == 0 then Theme.Paper.Raised else nil
			table.insert(
				items,
				line(s, rowCells(use, row, format, isTouch, week), rowHeight, i * 2, background, profileOf(row))
			)
		end
		if format == "date" then
			local max = if def and def.max then def.max else Leaderboards.HOF_SIZE
			for rank = #snap.rows + 1, max do
				table.insert(items, line(s, freeCells(use, rank, isTouch), rowHeight, rank * 2))
			end
			-- the winners of the last weeks (LeaderboardHistory), folded
			local weeks = use(history)
			if #weeks > 0 then
				table.insert(
					items,
					Section.new(s, {
						Id = "rankWeeks",
						Title = Text.T(s, "leaderboard.fame.weeks"),
						LayoutOrder = 1000,
						Build = function(s2: Scope): any
							local out: { any } = {}
							for i, w in weeks do
								local start = Leaderboard.dateParts(Time.weekStart(w.week))
								table.insert(
									out,
									line(s2, {
										{
											text = Text.get(use, "leaderboard.fame.week", {
												date = Text.get(use, "leaderboard.date", start),
											}),
											color = Theme.Paper.Heading,
											bold = true,
										},
									}, rowHeight, i * 10)
								)
								for j, row in w.rows do
									table.insert(
										out,
										line(s2, rowCells(use, row, "points", isTouch, false), rowHeight, i * 10 + j)
									)
								end
							end
							return out
						end,
					})
				)
			end
		elseif #snap.rows == 0 then
			table.insert(items, nobody())
		end
		return items
	end)

	-- The pinned own row "You": the week as a row (the place or top %, the live points); other boards one line.
	local pinned = scope:Computed(function(use, s: Scope): any
		local snap = use(snapshot)
		local def = use(boardDef)
		local isTouch = use(touch)
		local height = use(layout).pinned
		if def and def.id == "week" and not use(guildView) then
			local me = if snap then snap.me else nil
			local rank = if me and me.r then tostring(me.r) else "–"
			local name = use(myName)
			local row: Leaderboard.Row = {
				r = 99,
				n = if type(name) == "string" then name else "",
				c = Leaderboard.classKey(peek(myClass)),
				l = if type(use(myLevel)) == "number" then use(myLevel) else nil,
				s = use(myScore),
				mine = true,
			}
			-- UI review 2: the columns of the list, the reward's too; "Your week" says the standing (no place, "Top 12%",
			-- the level gate), so the row has only "You"
			local w = widths(isTouch)
			local cells = rowCells(use, row, "points", isTouch, false)
			cells[1] = { text = rank, width = w.rank, bold = true }
			cells[2] = { text = Text.get(use, "leaderboard.week.you"), bold = true }
			if w.reward > 0 then
				table.insert(cells, {
					text = if me and me.r then rewardText(use, me.r) else "",
					width = w.reward,
					color = Theme.Paper.Heading,
					right = true,
				})
			end
			return line(s, cells, height, 1, Theme.Paper.Selected)
		end
		local text = if snap then meText(use, snap) else ""
		if text == "" then
			return nil
		end
		-- 2026-12-15 arena_ranking_wdr (audit P2): the own row of an arena board starts with the crest of the own rating
		local crest = use(myCrest)
		local cells: { Cell } = if crest
			then { { text = "", width = CREST_COL, crest = crest }, { text = text, bold = true } }
			else { { text = text, bold = true } }
		return line(s, cells, height, 1, Theme.Paper.Selected)
	end)

	local content = {
		scope:New("Frame")({
			Name = "TabStripHolder",
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, use(layout).strip)
			end),
			BackgroundTransparency = 1,
			[Children] = {
				Tabs(scope, { Tabs = tabList, Selected = selected, Scroll = true, Size = UDim2.fromScale(1, 1) }),
			},
		}),
		scope:New("Frame")({
			Name = "Board",
			Position = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, use(layout).strip + 8)
			end),
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 1, -(use(layout).strip + 8))
			end),
			BackgroundTransparency = 1,
			[Children] = {
				InfoLine.new(scope, {
					Name = "Title",
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(1, 0, 0, use(layout).title)
					end),
					Text = scope:Computed(function(use): string
						local def = use(boardDef)
						local name = if def then Text.get(use, def.nameKey) else ""
						if def and def.id == "week" and use(guildView) then
							name = Text.get(use, "leaderboard.week.guildTitle")
						end
						local left = use(endsIn)
						return if name ~= "" and left ~= "" then `{name} · {left}` else name
					end),
					Info = info,
					InfoVisible = scope:Computed(function(use): boolean
						return use(info) ~= ""
					end),
					Font = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Large,
					Color = Theme.Paper.Heading,
				}),
				-- 2026-12-15 arena_ranking_wdr (audit P3): the arena's mode switch, left in the filter row
				scope:New("Frame")({
					Name = "Modes",
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(0, use(layout).title + 4)
					end),
					Size = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(WorldLayout.MODE_SWITCH.width, use(layout).filter)
					end),
					Visible = scope:Computed(function(use): boolean
						return use(hasModes) and use(layout).filter > 0
					end),
					BackgroundTransparency = 1,
					[Children] = modeSwitch :: any,
				}),
				scope:New("Frame")({
					Name = "Filter",
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(0, use(layout).title + 4)
					end),
					Size = scope:Computed(function(use): UDim2
						return UDim2.new(1, 0, 0, use(layout).filter)
					end),
					Visible = scope:Computed(function(use): boolean
						return use(layout).filter > 0
					end),
					BackgroundTransparency = 1,
					[Children] = filterStrip :: any,
				}),
				card,
				scope:New("Frame")({
					Name = "List",
					Position = scope:Computed(function(use): UDim2
						return UDim2.fromOffset(0, use(layout).headTop)
					end),
					Size = scope:Computed(function(use): UDim2
						local l = use(layout)
						local side = if l.card > 0 then l.card + 12 else 0
						return UDim2.new(1, -side, 1, -(l.headTop + l.footer))
					end),
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("Frame")({
							Name = "Head",
							Size = scope:Computed(function(use): UDim2
								return UDim2.new(1, -BAR_ROOM, 0, use(layout).head)
							end),
							Visible = scope:Computed(function(use): boolean
								return use(layout).head > 0
							end),
							BackgroundTransparency = 1,
							[Children] = scope:Computed(function(use, s: Scope): any
								local snap = use(snapshot)
								local def = use(boardDef)
								local format = if snap then snap.format elseif def then def.format else "level"
								local week = def ~= nil and def.id == "week" and not use(guildView)
								return line(s, headerCells(use, format, use(touch), week), use(layout).head, 1)
							end) :: any,
						}),
						scope:New("ScrollingFrame")({
							Name = "Rows",
							Position = scope:Computed(function(use): UDim2
								return UDim2.fromOffset(0, use(layout).head + 2)
							end),
							Size = scope:Computed(function(use): UDim2
								local l = use(layout)
								return UDim2.new(1, 0, 1, -(l.head + 2 + l.pinned + 4))
							end),
							BackgroundTransparency = 1,
							BorderSizePixel = 0,
							ScrollBarThickness = 6,
							ScrollBarImageColor3 = Theme.Brass.Frame,
							CanvasSize = UDim2.new(),
							AutomaticCanvasSize = Enum.AutomaticSize.Y,
							ScrollingDirection = Enum.ScrollingDirection.Y,
							[Children] = {
								scope:New("UIPadding")({ PaddingRight = UDim.new(0, BAR_ROOM) }),
								rowsList :: any,
							},
						}),
						scope:New("Frame")({
							Name = "Pinned",
							AnchorPoint = Vector2.new(0, 1),
							Position = UDim2.fromScale(0, 1),
							Size = scope:Computed(function(use): UDim2
								return UDim2.new(1, -BAR_ROOM, 0, use(layout).pinned)
							end),
							BackgroundTransparency = 1,
							[Children] = pinned :: any,
						}),
					},
				}),
				LeadIcon(
					scope,
					scope:New("TextLabel")({
						Name = "Footer",
						AnchorPoint = Vector2.new(0, 1),
						Position = UDim2.fromScale(0, 1),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, 0, 0, use(layout).footer)
						end),
						Visible = scope:Computed(function(use): boolean
							return use(layout).footer > 0
						end),
						BackgroundTransparency = 1,
						RichText = true,
						Text = updated,
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
					}),
					{
						-- the warning of a board of this server only
						Key = scope:Computed(function(use): string?
							local snap = use(snapshot)
							return if snap
									and not snap.loading
									and snap.mode == "local"
								then UiArt.hudIcon("st_warn")
								else nil
						end),
						Glyph = "!",
					}
				),
			},
		}),
	}
	return { Content = content, HeaderAction = headerAction }
end

return RankingsWindow
