--!strict
-- Dungeon gate window (DESIGN §16): boss name and level, required level, state (free / taken by X's group
-- with the time left), every party member with ✓ / × and why (level, daily lockout with the time to reset,
-- too far), the own grind progress (S30: "Dziś: 1/3" and the current personal Legendary / Mythic chances) and
-- "Enter" for the leader. S60: the Legendary chance with the group's Fortune (UI/GroupLuck) and its line.
-- Owner 2026-11-10 ("too much text, things covering each other, nothing folds"), UI package C's window parts: the lines
-- and the party scroll in the window (Window.Parts `Scroll`; a phone's short window cut the member list) and "Enter"
-- stands in the window's pinned footer.
-- Audit lochy-R01 (owner 2026-12-15): "For 2-5 players, best 3" with the rules behind its (i) (P3), "Attempts today
-- 1/3" (P7), "Find a party" beside "Enter" (the party finder with this boss), and at a taken gate "Notify me" / "Leave
-- the queue" with the place in line (P5, DungeonQueue).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local Config = require(ReplicatedStorage.Shared.Config)
local Loot = require(ReplicatedStorage.Shared.Logic.Loot)
local NetCall = require(script.Parent.Parent.NetCall)
local State = require(script.Parent.Parent.State)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GroupLuck = require(script.Parent.Parent.GroupLuck)
local InfoLine = require(script.Parent.Parent.Components.InfoLine)
local Net = require(ReplicatedStorage.Shared.Net)
local Sounds = require(script.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local Window = require(script.Parent.Parent.Components.Window)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local STATE_MAX = 420 -- the badge at most (the small window's banner)
local BANNER = 124 -- the banner with the name, the levels and the state's badge
local PARTY_Y = BANNER + 6

export type Props = {
	Region: Fusion.UsedAs<string?>,
	Close: () -> (),
	FindParty: (() -> ())?, -- audit lochy-R01 P3: the party finder with this boss
}

-- S134f: the leader and at least one more member may come along now: the gate asks "Ready?" first.
local function asks(data: any): boolean
	if type(data) ~= "table" or not data.isLeader or type(data.members) ~= "table" then
		return false
	end
	local able = 0
	for _, member in data.members do
		if member.ok then
			able += 1
		end
	end
	return able >= 2
end

local function DungeonWindow(scope: Scope, props: Props): Window.Parts
	local info = scope:Value(nil :: any)
	local now = scope:Value(Workspace:GetServerTimeNow())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	local function load()
		local region = Fusion.peek(props.Region)
		if region then
			local ok, _, data = Net.Invoke("DungeonInfo", region)
			if ok and alive then
				info:set(data)
			end
		end
	end
	task.spawn(function()
		while alive do
			load()
			for _ = 1, 4 do
				if not alive then
					break
				end
				task.wait(0.5)
				now:set(Workspace:GetServerTimeNow())
			end
		end
	end)

	local bossRuns = State.Value({ "character", "bossRuns" })
	local bossPity = State.Value({ "character", "bossPity" }) -- audit lochy-R01 (P2)
	-- UI review 2: a label and its value each, neutral and left-aligned (the group's Fortune keeps its own line)
	local grind = scope:Computed(function(use): { { label: string, value: string } }
		local region = use(props.Region)
		local boss = if region then Bosses.forRegion(region) else nil
		if not boss then
			return {}
		end
		local runs = use(bossRuns)
		local t = use(now)
		local done = BossScaling.runsToday(if type(runs) == "table" then runs else nil, boss.id, t)
		local luck = GroupLuck.use(use)
		local pity = Loot.pityOf(use(bossPity), boss.id)
		local chances = Loot.bossChances(
			boss.id,
			BossScaling.killsToday(if type(runs) == "table" then runs else nil, boss.id, t),
			luck,
			pity
		)
		-- P7: "Attempts today 1/3", after the last one "next attempt tomorrow"
		local limit = Config.Boss.dailyRuns
		local rows = {
			{
				label = Text.get(use, "dungeon.row.runs"),
				value = if done >= limit
					then Text.get(use, "dungeon.row.tomorrow", { n = done, limit = limit })
					else `{done}/{limit}`,
			},
			{
				label = Text.get(use, "dungeon.row.legend"),
				value = `{math.floor(chances.legendary * 100 + 0.5)}%`,
			},
			{ label = Text.get(use, "dungeon.row.myth"), value = `{math.floor(chances.mythic * 100 + 0.5)}%` },
			{
				label = Text.get(use, "dungeon.row.pity"),
				value = Text.get(use, "dungeon.row.pityValue", { n = pity.leg, max = Loot.pityGoal(boss.id).leg }),
			},
		}
		local luckLine = GroupLuck.line(use, luck)
		if luckLine then
			table.insert(rows, { label = luckLine, value = "" })
		end
		return rows
	end)
	local grindRows = scope:Computed(function(use, s: Scope): { Instance }
		local out: { Instance } = {}
		-- UI review 2: a row over the whole width, its value at the right end, every other row on a tint
		local function text(
			name: string,
			size: UDim2,
			align: Enum.TextXAlignment,
			value: string,
			color: Color3
		): Instance
			return s:New("TextLabel")({
				Name = name,
				Position = UDim2.fromOffset(10, 0),
				Size = size,
				BackgroundTransparency = 1,
				Text = value,
				FontFace = if name == "Value" then Theme.Fonts.BodyBold else Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = color,
				TextXAlignment = align,
				TextTruncate = Enum.TextTruncate.AtEnd,
			})
		end
		if not use(info) then
			return out -- nothing filled in while the gate still loads
		end
		for i, row in use(grind) do
			local wide = row.value == ""
			table.insert(
				out,
				s:New("Frame")({
					Name = `Row{i}`,
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, 26),
					BackgroundColor3 = Theme.Paper.Raised,
					BackgroundTransparency = if i % 2 == 1 then 0 else 1,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						text(
							"Label",
							UDim2.new(if wide then 1 else 0.6, -20, 1, 0),
							Enum.TextXAlignment.Left,
							row.label,
							Theme.Paper.TextMuted
						),
						text("Value", UDim2.new(1, -20, 1, 0), Enum.TextXAlignment.Right, row.value, Theme.Paper.Text),
					},
				})
			)
		end
		return out
	end)

	local members = scope:Computed(function(use, s: Scope): { Instance }
		local data = use(info)
		local list = {}
		if not data then
			return list
		end
		for i, member in data.members do
			local reason = ""
			if member.reason then
				reason = Text.get(use, member.reason)
				if member.lockLeft then
					reason ..= ` ({Time.format(member.lockLeft)})`
				end
			end
			table.insert(
				list,
				s:New("TextLabel")({
					LayoutOrder = i,
					Size = UDim2.new(1, 0, 0, 30),
					BackgroundTransparency = 1,
					Text = `{if member.ok then "✓" else "×"}  {member.name} · {Text.get(use, "hud.level", {
						level = member.level,
					})}{if reason ~= "" then ` · {reason}` else ""}`,
					FontFace = Theme.Fonts.BodyMedium,
					TextSize = Theme.TextSize.Body,
					TextColor3 = if member.ok then Theme.Paper.Success else Theme.Paper.Danger,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
				})
			)
		end
		return list
	end)

	-- S119: the dungeon banner behind the header lines (name, levels, state), darkened, once loaded; the layout
	-- does not move, without the banner the window is as before.
	local banner = scope:Computed(function(use): string?
		local region = use(props.Region)
		local boss = if region then Bosses.forRegion(region) else nil
		return if boss then UiArt.dungeon(boss.id) else nil
	end)
	scope:Observer(banner):onBind(function()
		UiArtState.ensureKey(Fusion.peek(banner))
	end)
	local bannerShown = ArtIcon.Shown(scope, banner)
	-- The header lines stand on the darkened banner once it is shown: iron text with a dark stroke there, parchment
	-- ink without it.
	local function onBanner(paper: Color3, iron: Color3)
		return scope:Computed(function(use): Color3
			return if use(bannerShown) then iron else paper
		end)
	end
	local headerStroke = scope:Computed(function(use): number
		return if use(bannerShown) then 0.4 else 1
	end)

	-- P5: a leader at a taken gate queues ("Notify me") or leaves the line instead of entering
	local queueing = scope:Computed(function(use): boolean
		local data = use(info)
		return data ~= nil and data.busy and data.isLeader and data.built and data.queuePlace ~= 0
	end)
	local enter = Button(scope, {
		Name = "Enter",
		LayoutOrder = 2,
		Size = UDim2.fromOffset(240, Theme.Size.ButtonHeight),
		Variant = "primary",
		Text = scope:Computed(function(use): string
			local data = use(info)
			if data and not data.isLeader then
				return Text.get(use, "dungeon.leaderOnly")
			end
			if use(queueing) then
				return Text.get(use, if data.queuePlace then "dungeon.queue.leave" else "dungeon.queue.join")
			end
			-- S134f: a leader with a member able to come along asks "Ready?" first (DungeonService ready check)
			return Text.get(use, if asks(data) then "dungeon.ready.ask" else "dungeon.enter")
		end),
		Disabled = scope:Computed(function(use): boolean
			local data = use(info)
			if use(queueing) then
				return false
			end
			-- 2026-12-28: grey after the day's last attempt (the row above says when the next one comes)
			local region = use(props.Region)
			local boss = if region then Bosses.forRegion(region) else nil
			local runs = use(bossRuns)
			local spent = boss ~= nil
				and BossScaling.runsToday(if type(runs) == "table" then runs else nil, boss.id, use(now))
					>= Config.Boss.dailyRuns
			return not data or (data.busy and data.queuePlace ~= 0) or not data.isLeader or not data.built or spent
		end),
		OnClick = function()
			local region = Fusion.peek(props.Region)
			if not region then
				return
			end
			if Fusion.peek(queueing) then
				local join = Fusion.peek(info).queuePlace == nil
				task.spawn(function()
					if NetCall.invoke("DungeonQueue", region, join) then
						Sounds.play("click")
						load()
					end
				end)
				return
			end
			task.spawn(function()
				local asking = asks(Fusion.peek(info))
				local ok, err = Net.Invoke("EnterDungeon", region)
				if ok then
					Sounds.play(if asking then "click" else "success")
					props.Close()
				else
					NetCall.fail(err)
				end
			end)
		end,
	})

	local loaded = scope:Computed(function(use): boolean
		return use(info) ~= nil
	end)
	local stateText = scope:Computed(function(use): string
		local data = use(info)
		if not data then
			return Text.get(use, "auction.loading")
		end
		if not data.built then
			return Text.get(use, "worldmap.soon")
		end
		-- P5: the place of this party in the gate queue after the state
		local place = data.queuePlace
		if place == 0 then
			return Text.get(use, "dungeon.queue.yours")
		end
		local line
		if data.busy and data.heldUntil then
			local left = Time.format(Time.remaining(data.heldUntil, use(now)))
			line = Text.get(use, "dungeon.heldFor", { name = data.leaderName or "?", time = left })
		elseif data.busy then
			local left = Time.format(Time.remaining(data.endsAt or 0, use(now)))
			line = Text.get(use, "dungeon.busyBy", { name = data.leaderName or "?", time = left })
		else
			return Text.get(use, "dungeon.free")
		end
		if type(place) == "number" and place > 0 then
			line ..= " · " .. Text.get(use, "dungeon.queue.place", { n = place })
		elseif (data.queueLength or 0) > 0 then
			line ..= " · " .. Text.get(use, "dungeon.queue.length", { n = data.queueLength })
		end
		return line
	end)
	local stateColor = scope:Computed(function(use): Color3
		local data = use(info)
		if not data then
			return Theme.Iron.TextMuted -- loading stays quiet
		end
		return if data.busy and data.queuePlace ~= 0 then Theme.Iron.Danger else Theme.Iron.Success
	end)

	local content = {
		ArtIcon.Image(scope, {
			Name = "Banner",
			Key = banner,
			Size = UDim2.new(1, 0, 0, BANNER),
			ScaleType = Enum.ScaleType.Crop,
			Corner = Theme.Corner.Small,
		}) :: any,
		scope:New("Frame")({
			Name = "BannerShade",
			Size = UDim2.new(1, 0, 0, BANNER),
			BackgroundColor3 = Theme.Shade,
			BackgroundTransparency = 0.35,
			Visible = bannerShown,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIGradient")({
					Rotation = 90,
					Transparency = NumberSequence.new(0.6, 0),
				}),
			},
		}),
		scope:New("TextLabel")({
			Name = "Boss",
			Position = UDim2.fromOffset(0, 12),
			Size = UDim2.new(1, 0, 0, 40),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local data = use(info)
				if data then
					return Text.get(use, data.nameKey)
				end
				-- until the server answers: the boss of this gate (no "…" under an empty banner)
				local at = use(props.Region)
				local boss = if at then Bosses.forRegion(at) else nil
				return if boss then Text.get(use, boss.nameKey) else ""
			end),
			FontFace = Theme.Fonts.Display,
			TextSize = Theme.TextSize.Title,
			TextColor3 = onBanner(Theme.Paper.Heading, Theme.Brass.Bright),
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = headerStroke,
		}),
		scope:New("TextLabel")({
			Position = UDim2.fromOffset(0, 52),
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local data = use(info)
				if not data then
					return ""
				end
				return Text.get(
					use,
					"dungeon.levels",
					{ level = data.level, required = data.required, max = data.maxLevel or data.level }
				)
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Body,
			TextColor3 = onBanner(Theme.Paper.Text, Theme.Iron.Text),
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = headerStroke,
		}),
		-- the gate's state as a badge on the banner
		scope:New("TextLabel")({
			Name = "State",
			AnchorPoint = Vector2.new(0.5, 0),
			Position = UDim2.new(0.5, 0, 0, 86),
			Size = scope:Computed(function(use): UDim2
				local width = TextMeasure.width(use, use(stateText), Theme.Fonts.BodyBold, Theme.TextSize.Small)
				return UDim2.fromOffset(math.min(width + 24, STATE_MAX), 26)
			end),
			BackgroundColor3 = Theme.Shade,
			BackgroundTransparency = 0.25,
			Text = stateText,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = stateColor,
			TextTruncate = Enum.TextTruncate.AtEnd,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = stateColor,
					Thickness = Theme.Stroke.Thin,
					Transparency = 0.4,
				}),
			},
		}),
		-- P3: who the boss is for, the rules behind the (i)
		InfoLine.new(scope, {
			Name = "PartySize",
			Position = UDim2.fromOffset(0, PARTY_Y),
			Visible = loaded,
			Size = UDim2.new(1, 0, 0, 26),
			Text = Text.T(scope, "worldmap.card.group.short"),
			Info = Text.T(scope, "worldmap.card.group"),
			Font = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
		}) :: any,
		-- the odds and the party under them: as tall as their rows, the window's scroll takes the rest
		scope:New("Frame")({
			Name = "Members",
			Position = UDim2.fromOffset(0, PARTY_Y + 32),
			Size = UDim2.fromScale(1, 0),
			AutomaticSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
				scope:New("Frame")({
					Name = "Grind",
					LayoutOrder = 0,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					[Children] = {
						scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
						grindRows :: any,
					},
				}),
				members :: any,
				-- air between the party and the footer on a phone
				scope:New("UIPadding")({ PaddingBottom = UDim.new(0, Theme.Padding.Medium) }),
			},
		}),
	}
	-- P3: "Find a party" opens the party finder with this boss
	local find = Button(scope, {
		Name = "FindParty",
		LayoutOrder = 1,
		Size = UDim2.fromOffset(176, Theme.Size.ButtonHeight), -- with "Wejdź" and the gap within the small window's 426
		Variant = "secondary",
		Visible = props.FindParty ~= nil,
		Text = Text.T(scope, "dungeon.findParty"),
		OnClick = function()
			if props.FindParty then
				props.FindParty()
			end
		end,
	})
	return { Content = content, Footer = { find, enter }, Scroll = true }
end

return DungeonWindow
