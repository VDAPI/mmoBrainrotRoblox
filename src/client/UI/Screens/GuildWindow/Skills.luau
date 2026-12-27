--!strict
-- Guild window, "Skills" tab (DESIGN §19). Audit R01 P2/P3 (2026-12-15, owner accepted the card): two views under a
-- "Skills | Feasts" switch (Components/Tabs) with the treasury on its right. The feasts come first when one can be
-- held now by the player's rank (open to the guild level, not running, paid by the treasury), else the skills. Each
-- view is one list: a short head line with its (i), the short cards (GuildWindow/Cards) and the folded guild road
-- (GuildWindow/Road, levels 1-20 and what each opens). A rank without the right reads one muted line under the head.
-- The feast time in the head comes from the data (Cards.feastMinutes), so longer feasts show by themselves.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cards = require(script.Parent.Cards)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Guild = require(ReplicatedStorage.Shared.Logic.Guild)
local GuildSkills = require(ReplicatedStorage.Shared.Data.GuildSkills)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local Road = require(script.Parent.Road)
local State = require(script.Parent.Parent.Parent.State)
local Tabs = require(script.Parent.Parent.Parent.Components.Tabs)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

local STRIP = WindowFrame.tabStrip(false).height -- 44
local SWITCH_WIDTH = 340
local TOP = Theme.Stroke.Room + WindowFrame.TAB_EDGE -- room for the selected card's frame above the switch
local LIST_TOP = TOP + STRIP + WindowFrame.TAB_EDGE + Theme.Padding.Small
local TICK = 10 -- s between the feast clocks' updates

-- The head line of a view ("Uczty · 2 h dla wszystkich") with its (i) right after it.
local function head(scope: Scope, order: number, text: Fusion.UsedAs<string>, infoText: Fusion.UsedAs<string>): Instance
	return scope:New("Frame")({
		Name = "Head",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 30),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 8),
			}),
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.fromOffset(0, 30),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
			}),
			InfoTip.new(scope, { LayoutOrder = 2, Text = infoText }),
		},
	})
end

local function noRightLine(scope: Scope, order: number, guild: Fusion.Value<any>): Instance
	return scope:New("TextLabel")({
		Name = "NoRight",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 22),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			local g = use(guild)
			return type(g) == "table" and not Guild.can(g.myRank, "upgrade", g)
		end),
		Text = Text.T(scope, "guild.skill.noRight"),
		FontFace = Theme.Fonts.Body,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.TextMuted,
		TextXAlignment = Enum.TextXAlignment.Left,
	})
end

local function skillsView(scope: Scope, guild: Fusion.Value<any>): { Instance }
	local rows = {
		head(scope, 1, Text.T(scope, "guild.skills.head"), Text.T(scope, "guild.skills.info")),
		noRightLine(scope, 2, guild),
	}
	for i, def in GuildSkills.list do
		table.insert(rows, Cards.skill(scope, def, 10 + i, guild))
	end
	table.insert(rows, Road.new(scope, guild, 100))
	return rows
end

local function feastsView(scope: Scope, guild: Fusion.Value<any>, now: Fusion.Value<number>): { Instance }
	local rows = {
		head(
			scope,
			1,
			scope:Computed(function(use): string
				local g = use(guild)
				local level = if type(g) == "table" then g.level or 1 else 1
				local first = GuildSkills.feasts[1]
				local minutes = if first then Cards.feastMinutes(first, level) else 0
				return Text.get(use, "guild.feast.head", { time = Cards.duration(use, minutes) })
			end),
			Text.T(scope, "guild.feast.headInfo")
		),
		noRightLine(scope, 2, guild),
	}
	for i, def in GuildSkills.feasts do
		table.insert(rows, Cards.feast(scope, def, 10 + i, guild, now))
	end
	table.insert(rows, Road.new(scope, guild, 100))
	return rows
end

-- The view the tab opens on: the feasts when the player's rank can hold one now.
local function firstView(g: any): string
	if type(g) == "table" and Guild.can(g.myRank, "upgrade", g) then
		local now = os.time()
		for _, def in GuildSkills.feasts do
			if Cards.feastReady(g, def, now) then
				return "feasts"
			end
		end
	end
	return "skills"
end

local function Skills(scope: Scope): Instance
	local guild = State.Value({ "guild" })
	local view = scope:Value(firstView(Fusion.peek(guild)))

	-- the feast clocks tick while the tab is open
	local now = scope:Value(os.time())
	local alive = true
	table.insert(scope, function()
		alive = false
	end)
	task.spawn(function()
		while alive do
			task.wait(TICK)
			if alive then
				now:set(os.time())
			end
		end
	end)

	local list = scope:Computed(function(use, s: Scope): Instance
		local rows = if use(view) == "feasts" then feastsView(s, guild, now) else skillsView(s, guild)
		return s:New("ScrollingFrame")({
			Name = "List",
			Position = UDim2.fromOffset(0, LIST_TOP),
			Size = UDim2.new(1, 0, 1, -LIST_TOP),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			ScrollBarImageColor3 = Theme.Brass.Frame,
			[Children] = {
				s:New("UIListLayout")({
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, Theme.Padding.Small),
				}),
				s:New("UIPadding")({
					PaddingRight = UDim.new(0, 10),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
					PaddingBottom = UDim.new(0, Theme.Padding.Medium),
				}),
				rows :: any,
			},
		})
	end)

	return scope:New("Frame")({
		Name = "GuildSkills",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("Frame")({
				Name = "Switch",
				Position = UDim2.fromOffset(Theme.Stroke.Room, TOP),
				Size = UDim2.fromOffset(SWITCH_WIDTH, STRIP),
				BackgroundTransparency = 1,
				[Children] = Tabs(scope, {
					Selected = view,
					Tabs = {
						{ id = "skills", label = Text.T(scope, "guild.skills.switch.skills") },
						{ id = "feasts", label = Text.T(scope, "guild.skills.switch.feasts") },
					},
				}),
			}),
			scope:New("TextLabel")({
				Name = "Treasury",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.new(1, -10, 0, TOP),
				Size = UDim2.new(1, -(SWITCH_WIDTH + 24), 0, STRIP),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local g = use(guild)
					return Text.get(use, "guild.skill.treasury", {
						gold = Format.number(if type(g) == "table" then g.treasury else 0),
					})
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				TextXAlignment = Enum.TextXAlignment.Right,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			list :: any,
		},
	})
end

return Skills
